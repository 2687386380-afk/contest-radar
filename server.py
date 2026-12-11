# -*- coding: utf-8 -*-
"""Contest Radar 服务端：纯标准库 HTTP 服务 + SQLite + 实时竞赛源聚合。

启动：python server.py   然后访问 http://127.0.0.1:8099
"""

from __future__ import annotations

import argparse
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import catalog
import planner
import radar
import roadmap

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8099
DEFAULT_REFRESH_HOURS = 6.0
LIVE_CACHE_TTL = 300
MAX_BODY = 64 * 1024

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; base-uri 'none'; form-action 'self'; "
    "img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'"
)

STATIC_FILES = {
    "index.html": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "core.js": "application/javascript; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
}

PLAN_ID_RE = re.compile(r"^/api/plans/(\d+)$")
CUSTOM_ID_RE = re.compile(r"^/api/custom/(\d+)$")
SOURCE_ID_RE = re.compile(r"^/api/sources/(\d+)$")


class AutoSync:
    """后台轻量自动同步：按固定间隔刷新 Codeforces 与所有已启用的 RSS 源。"""

    def __init__(self, app, interval_s):
        self.app = app
        self.interval_s = float(interval_s)
        self._stop = threading.Event()
        self._thread = None
        self._next_due = None
        self._lock = threading.Lock()

    def start(self):
        if self.interval_s <= 0 or self._thread is not None:
            return
        with self._lock:
            self._next_due = time.time() + self.interval_s
        self._thread = threading.Thread(target=self._run, name="contest-radar-autosync",
                                        daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(timeout=5)
        with self._lock:
            self._next_due = None

    def next_due(self):
        with self._lock:
            return self._next_due

    def _run(self):
        while not self._stop.wait(self.interval_s):
            with self._lock:
                self._next_due = time.time() + self.interval_s
            self.app.sync_now()


class App:
    def __init__(self, db_path, live_fetcher=None, cache_ttl=LIVE_CACHE_TTL, refresh_hours=0):
        self.db = planner.Database(db_path)
        self.db.seed_sources(radar.BUILTIN_SOURCES)
        self.live_fetcher = live_fetcher or radar.fetch_live
        self.cache_ttl = cache_ttl
        self._cache = {"data": None, "ts": 0.0}
        self._cache_lock = threading.Lock()
        self._sync_lock = threading.Lock()
        self._sync = {"last_sync_ts": None, "last_error": None, "runs": 0}
        self.autosync = AutoSync(self, max(0.0, float(refresh_hours)) * 3600)

    def start_autosync(self):
        self.autosync.start()

    def close(self):
        self.autosync.stop()
        self.db.close()

    def _record_sync(self, error=None):
        with self._sync_lock:
            self._sync["last_sync_ts"] = time.time()
            self._sync["last_error"] = error
            self._sync["runs"] += 1

    def sync_now(self):
        """立即同步一次；后台线程与测试都走这里，异常不外泄。"""
        try:
            self.live(refresh=True)
        except Exception as exc:
            return str(exc)
        return None

    def sync_meta(self):
        with self._sync_lock:
            meta = dict(self._sync)
        interval = self.autosync.interval_s
        meta["auto_enabled"] = interval > 0
        meta["interval_s"] = int(interval)
        meta["next_sync_ts"] = self.autosync.next_due() if interval > 0 else None
        return meta

    def live(self, refresh=False):
        with self._cache_lock:
            cached = self._cache["data"]
            fresh = cached is not None and (time.time() - self._cache["ts"]) < self.cache_ttl
            if cached is not None and fresh and not refresh:
                payload = dict(cached)
                payload["cached"] = True
                return payload
        try:
            data = self.live_fetcher(self.db.list_sources())
        except Exception as exc:
            self._record_sync(error=str(exc))
            raise
        self._record_sync()
        with self._cache_lock:
            self._cache = {"data": data, "ts": time.time()}
        payload = dict(data)
        payload["cached"] = False
        return payload


def build_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = "ContestRadar/1.0"

        def log_message(self, fmt, *args):  # 保持控制台安静
            pass

        # ---------- 基础响应 ----------

        def _send(self, status, body, content_type, extra_headers=None):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, status, payload):
            self._send(status, json.dumps(payload, ensure_ascii=False), "application/json; charset=utf-8")

        def _error(self, status, message):
            self._json(status, {"error": message})

        def _read_json(self):
            length = self.headers.get("Content-Length")
            if length is None:
                raise planner.ValidationError("请求体为空")
            try:
                size = int(length)
            except ValueError:
                raise planner.ValidationError("Content-Length 非法")
            if size < 0 or size > MAX_BODY:
                raise planner.ValidationError("请求体超过 %d 字节上限" % MAX_BODY)
            raw = self.rfile.read(size)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise planner.ValidationError("请求体不是合法 JSON")
            if not isinstance(data, dict):
                raise planner.ValidationError("请求体必须是 JSON 对象")
            return data

        # ---------- 路由 ----------

        def do_GET(self):
            self._dispatch("GET")

        def do_HEAD(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PATCH(self):
            self._dispatch("PATCH")

        def do_DELETE(self):
            self._dispatch("DELETE")

        def _dispatch(self, method):
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)
            try:
                if path in ("/", "/index.html") and method == "GET":
                    return self._serve_static("index.html")
                if path.startswith("/static/") and method == "GET":
                    return self._serve_static(path[len("/static/"):])
                if path == "/api/health" and method == "GET":
                    return self._json(200, {"status": "ok"})
                if path == "/api/sync" and method == "GET":
                    return self._json(200, app.sync_meta())
                if path == "/api/catalog" and method == "GET":
                    return self._catalog(query)
                if path == "/api/live" and method == "GET":
                    refresh = query.get("refresh", ["0"])[0] == "1"
                    return self._json(200, app.live(refresh=refresh))
                if path == "/api/roadmap" and method == "GET":
                    track = query.get("track", [None])[0]
                    return self._json(200, roadmap.build_roadmap(track))
                if path == "/api/plans":
                    if method == "GET":
                        return self._json(200, {"plans": app.db.list_plans(),
                                                "statuses": planner.STATUSES,
                                                "target_years": planner.TARGET_YEARS})
                    if method == "POST":
                        return self._json(201, {"plan": app.db.create_plan(self._read_json())})
                if path == "/api/custom":
                    if method == "GET":
                        return self._json(200, {"custom": app.db.list_custom()})
                    if method == "POST":
                        return self._json(201, {"custom": app.db.create_custom(self._read_json())})
                if path == "/api/sources":
                    if method == "GET":
                        return self._json(200, {"sources": app.db.list_sources()})
                    if method == "POST":
                        return self._json(201, {"source": app.db.add_source(self._read_json())})
                if path == "/api/export/markdown" and method == "GET":
                    names = {c["key"]: c["name"] for c in catalog.CATEGORIES}
                    text = planner.export_markdown(app.db.list_plans(), names)
                    return self._send(200, text, "text/markdown; charset=utf-8", {
                        "Content-Disposition": 'attachment; filename="contest-plan.md"',
                    })

                match = PLAN_ID_RE.match(path)
                if match:
                    plan_id = int(match.group(1))
                    if method == "PATCH":
                        plan = app.db.update_plan(plan_id, self._read_json())
                        if plan is None:
                            return self._error(404, "规划不存在")
                        return self._json(200, {"plan": plan})
                    if method == "DELETE":
                        if not app.db.delete_plan(plan_id):
                            return self._error(404, "规划不存在")
                        return self._json(200, {"deleted": plan_id})

                match = CUSTOM_ID_RE.match(path)
                if match and method == "DELETE":
                    if not app.db.delete_custom(int(match.group(1))):
                        return self._error(404, "自定义赛事不存在")
                    return self._json(200, {"deleted": int(match.group(1))})

                match = SOURCE_ID_RE.match(path)
                if match and method == "DELETE":
                    result = app.db.delete_source(int(match.group(1)))
                    if result is None:
                        return self._error(404, "数据源不存在")
                    return self._json(200, {"deleted": int(match.group(1))})

                return self._error(404, "未找到路由：%s %s" % (method, path))
            except planner.ValidationError as exc:
                return self._error(400, str(exc))
            except Exception as exc:  # 兜底，避免泄露堆栈
                return self._error(500, "服务器内部错误：%s" % exc)

        def _serve_static(self, name):
            if name not in STATIC_FILES:
                return self._error(404, "静态资源不存在")
            target = (STATIC_DIR / name).resolve()
            if target.parent != STATIC_DIR.resolve() or not target.is_file():
                return self._error(404, "静态资源不存在")
            return self._send(200, target.read_bytes(), STATIC_FILES[name])

        def _catalog(self, query):
            def one(key):
                values = query.get(key)
                return values[0] if values else None

            def maybe_int(key):
                raw = one(key)
                if raw in (None, ""):
                    return None
                try:
                    return int(raw)
                except ValueError:
                    raise planner.ValidationError("%s 必须是整数" % key)

            entries = catalog.filter_catalog(
                category=one("category"),
                grade=one("grade"),
                recognition=one("recognition"),
                verdict=one("verdict"),
                query=one("q"),
                max_difficulty=maybe_int("max_difficulty"),
                max_effort=maybe_int("max_effort"),
            )
            return self._json(200, {
                "categories": catalog.CATEGORIES,
                "grades": catalog.GRADES,
                "recognition": catalog.RECOGNITION,
                "verdicts": catalog.VERDICTS,
                "directions": catalog.DIRECTIONS,
                "conflict_window": radar.CONFLICT_LABEL,
                "entries": entries,
            })

    return Handler


def create_server(host=DEFAULT_HOST, port=DEFAULT_PORT, db_path=None, live_fetcher=None,
                  refresh_hours=0):
    if db_path is None:
        db_path = os.environ.get("CONTEST_RADAR_DB") or (ROOT / "data" / "contest_radar.db")
    app = App(db_path, live_fetcher=live_fetcher, refresh_hours=refresh_hours)
    httpd = ThreadingHTTPServer((host, port), build_handler(app))
    httpd.app = app
    app.start_autosync()
    return httpd


def build_parser():
    parser = argparse.ArgumentParser(description="Contest Radar 本地服务")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--db", default=None, help="SQLite 文件路径（默认 ./data/contest_radar.db）")
    parser.add_argument("--refresh-hours", type=float, default=DEFAULT_REFRESH_HOURS,
                        help="后台自动同步间隔（小时），0 表示关闭（默认 6）")
    return parser


def main():
    args = build_parser().parse_args()

    httpd = create_server(args.host, args.port, args.db, refresh_hours=args.refresh_hours)
    actual_port = httpd.server_address[1]
    print("Contest Radar 已启动：http://%s:%d" % (args.host, actual_port))
    if args.refresh_hours > 0:
        print("后台自动同步：每 %g 小时一次" % args.refresh_hours)
    else:
        print("后台自动同步：已关闭")
    print("按 Ctrl+C 停止")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n正在停止…")
    finally:
        httpd.server_close()
        httpd.app.close()


if __name__ == "__main__":
    main()
