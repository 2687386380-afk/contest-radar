# -*- coding: utf-8 -*-
"""实时竞赛源抓取与解析。

设计原则：
1. 只抓公开、免 API Key、无反爬冲突的数据源。
2. 单源失败优雅隔离：任何异常只影响该源，不影响其它源，也不编造任何数据。
3. 开赛时间只来自源站原始时间戳；RSS 的 pubDate 是「发布时间」而非「开赛时间」，
   因此 RSS 条目一律不参与倒计时与冲突判断，只作为待人工确认的来源条目展示。
"""

from __future__ import annotations

import http.client
import json
import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, time, timedelta
from email.utils import parsedate_to_datetime
from time import sleep

CODEFORCES_API = "https://codeforces.com/api/contest.list?gym=false"
CODEFORCES_CONTEST_URL = "https://codeforces.com/contest/{cid}"

# 首次请求 + 2 次瞬时错误重试，退避保持很短，避免拖慢界面
RETRY_ATTEMPTS = 3
RETRY_BACKOFF_S = 0.4
TRANSIENT_HTTP_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})

# 周六固定课程时段（本地时间）：10:00–18:00
CONFLICT_WEEKDAY = 5
CONFLICT_START = time(10, 0)
CONFLICT_END = time(18, 0)
CONFLICT_LABEL = "周六 10:00–18:00"

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

USER_AGENT = "ContestRadar/1.0 (+local stdlib client)"
ATOM_NS = "{http://www.w3.org/2005/Atom}"

BUILTIN_SOURCES = [
    {
        "key": "codeforces",
        "name": "Codeforces 公开 API",
        "type": "codeforces",
        "url": CODEFORCES_API,
        "enabled": True,
        "builtin": True,
    },
]


def build_ssl_context():
    """严格校验证书的默认上下文，额外容忍 TLS 意外 EOF（旧版 Python 没有该选项时跳过）。"""
    context = ssl.create_default_context()
    flag = getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0)
    if flag:
        context.options |= flag
    return context


def is_transient_error(exc):
    """只把「重试一次多半能好」的网络类错误判为瞬时错误。"""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in TRANSIENT_HTTP_STATUS
    if isinstance(exc, urllib.error.URLError):
        # reason 通常是 socket / ssl 错误（都是 OSError 子类），也可能是 HTTP 层的连接异常
        return isinstance(exc.reason, (OSError, http.client.HTTPException))
    return isinstance(exc, (http.client.HTTPException, ssl.SSLError, TimeoutError, ConnectionError))


def http_get_text(url, timeout=15):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    context = build_ssl_context() if url.lower().startswith("https://") else None
    attempt = 0
    while True:
        try:
            with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(charset, errors="replace")
        except Exception as exc:
            attempt += 1
            if attempt >= RETRY_ATTEMPTS or not is_transient_error(exc):
                raise
            sleep(RETRY_BACKOFF_S * attempt)


def format_duration(seconds):
    if seconds is None or seconds < 0:
        return "未知"
    seconds = int(seconds)
    if seconds < 60:
        return "%d 秒" % seconds
    minutes, _ = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    parts = []
    if days:
        parts.append("%d 天" % days)
    if hours:
        parts.append("%d 小时" % hours)
    if minutes:
        parts.append("%d 分" % minutes)
    return " ".join(parts)


def format_countdown(delta_seconds):
    """把距离开赛的秒数格式化成倒计时文本。"""
    if delta_seconds is None:
        return "未知"
    delta = int(delta_seconds)
    if delta < 0:
        return "已开赛"
    days, rem = divmod(delta, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    if days:
        return "%d 天 %02d 小时 %02d 分" % (days, hours, minutes)
    if hours:
        return "%d 小时 %02d 分 %02d 秒" % (hours, minutes, seconds)
    return "%02d 分 %02d 秒" % (minutes, seconds)


def saturday_conflict(start_ts, duration_s):
    """判断 [start, start+duration) 是否与周六 10:00–18:00（本地时间）重叠。"""
    start = datetime.fromtimestamp(start_ts)
    duration_s = int(duration_s or 0)
    if duration_s <= 0:
        return False
    end = start + timedelta(seconds=duration_s)
    day = start.date()
    last_day = (end - timedelta(microseconds=1)).date()
    while day <= last_day:
        if day.weekday() == CONFLICT_WEEKDAY:
            window_start = datetime.combine(day, CONFLICT_START)
            window_end = datetime.combine(day, CONFLICT_END)
            if start < window_end and end > window_start:
                return True
        day += timedelta(days=1)
    return False


def _build_item(source, external_id, title, url, start_ts, duration_s, now_ts):
    start_dt = datetime.fromtimestamp(start_ts)
    delta = start_ts - now_ts
    return {
        "key": "%s-%s" % (source["key"], external_id),
        "source": source["key"],
        "source_name": source["name"],
        "external_id": str(external_id),
        "title": title,
        "url": url,
        "start_ts": start_ts,
        "duration_s": duration_s,
        "start_local": start_dt.strftime("%Y-%m-%d %H:%M"),
        "start_weekday": WEEKDAYS[start_dt.weekday()],
        "end_local": datetime.fromtimestamp(start_ts + duration_s).strftime("%Y-%m-%d %H:%M"),
        "duration_text": format_duration(duration_s),
        "countdown_s": delta,
        "countdown_text": format_countdown(delta),
        "conflict": saturday_conflict(start_ts, duration_s),
        "conflict_window": CONFLICT_LABEL,
        "date_known": True,
        "published_local": "",
    }


def parse_codeforces_payload(payload, source, now_ts, recent_limit=8):
    """解析 Codeforces contest.list 响应，返回 (即将开始, 近期已结束)。"""
    if not isinstance(payload, dict):
        raise ValueError("Codeforces 响应不是 JSON 对象")
    if payload.get("status") != "OK":
        raise ValueError("Codeforces 返回状态非 OK：%s" % payload.get("comment", "未知"))
    result = payload.get("result")
    if not isinstance(result, list):
        raise ValueError("Codeforces 响应缺少 result 数组")

    upcoming, finished = [], []
    for raw in result:
        if not isinstance(raw, dict):
            continue
        phase = raw.get("phase")
        if phase not in ("BEFORE", "FINISHED"):
            continue
        start_ts = raw.get("startTimeSeconds")
        duration_s = raw.get("durationSeconds")
        contest_id = raw.get("id")
        if not isinstance(start_ts, int) or not isinstance(duration_s, int):
            continue
        if contest_id is None:
            continue
        item = _build_item(
            source,
            contest_id,
            str(raw.get("name", "未命名比赛")),
            CODEFORCES_CONTEST_URL.format(cid=contest_id),
            start_ts,
            duration_s,
            now_ts,
        )
        item["phase"] = phase
        if phase == "BEFORE":
            upcoming.append(item)
        else:
            finished.append(item)

    upcoming.sort(key=lambda x: x["start_ts"])
    finished.sort(key=lambda x: x["start_ts"], reverse=True)
    return upcoming, finished[:recent_limit]


def _parse_feed_datetime(text):
    if not text:
        return None
    text = text.strip()
    if not text:
        return None
    parsed = None
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        parsed = None
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return int(parsed.timestamp())


def _feed_item(source, index, title, link, published_ts):
    published_local = ""
    if published_ts is not None:
        published_local = datetime.fromtimestamp(published_ts).strftime("%Y-%m-%d %H:%M")
    return {
        "key": "%s-feed-%d" % (source["key"], index),
        "source": source["key"],
        "source_name": source["name"],
        "external_id": title,
        "title": title,
        "url": link,
        "start_ts": None,
        "duration_s": None,
        "start_local": "",
        "start_weekday": "",
        "end_local": "",
        "duration_text": "未知",
        "countdown_s": None,
        "countdown_text": "未知",
        "conflict": False,
        "conflict_window": CONFLICT_LABEL,
        "date_known": False,
        "published_local": published_local,
        "phase": "FEED",
    }


def parse_rss_payload(xml_text, source, limit=12):
    """解析 RSS 2.0 / Atom 条目。RSS 不提供开赛时间，故一律作为待确认条目返回。"""
    root = ET.fromstring(xml_text)
    items = []
    for node in root.findall(".//item"):
        title = (node.findtext("title") or "").strip()
        if not title:
            continue
        link = (node.findtext("link") or "").strip()
        items.append(_feed_item(source, len(items), title, link,
                                _parse_feed_datetime(node.findtext("pubDate"))))

    for node in root.findall(".//%sentry" % ATOM_NS):
        title = (node.findtext("%stitle" % ATOM_NS) or "").strip()
        if not title:
            continue
        link_node = node.find("%slink" % ATOM_NS)
        link = (link_node.get("href") if link_node is not None else "") or ""
        published = _parse_feed_datetime(
            node.findtext("%supdated" % ATOM_NS) or node.findtext("%spublished" % ATOM_NS)
        )
        items.append(_feed_item(source, len(items), title, link.strip(), published))

    return items[:limit]


def fetch_source(source, fetcher=None, now_ts=None, recent_limit=8):
    """抓取单个源，返回 dict(ok/error/...)。异常全部吞掉并降级为错误提示。"""
    getter = fetcher or http_get_text
    now_ts = int(datetime.now().timestamp()) if now_ts is None else int(now_ts)
    result = {
        "key": source.get("key", ""),
        "name": source.get("name", ""),
        "type": source.get("type", ""),
        "url": source.get("url", ""),
        "ok": False,
        "error": None,
        "upcoming": [],
        "recent": [],
        "undated": [],
    }
    try:
        text = getter(source["url"])
        kind = source.get("type")
        if kind == "codeforces":
            upcoming, recent = parse_codeforces_payload(json.loads(text), source, now_ts, recent_limit)
            result["upcoming"] = upcoming
            result["recent"] = recent
        elif kind == "rss":
            result["undated"] = parse_rss_payload(text, source, recent_limit)
        else:
            raise ValueError("不支持的源类型：%s" % kind)
        result["ok"] = True
    except urllib.error.HTTPError as exc:
        result["error"] = "HTTP %s：%s" % (exc.code, exc.reason)
    except urllib.error.URLError as exc:
        result["error"] = "网络不可达：%s" % (exc.reason,)
    except ET.ParseError as exc:
        result["error"] = "RSS 解析失败：%s" % exc
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        result["error"] = "数据解析失败：%s" % exc
    except Exception as exc:  # 单源隔离：任何意外都不能影响其它源
        result["error"] = "未知错误：%s" % exc
    return result


def fetch_live(sources, fetcher=None, now_ts=None, recent_limit=8):
    """抓取全部启用源并汇总，单源失败不影响整体。"""
    now_ts = int(datetime.now().timestamp()) if now_ts is None else int(now_ts)
    reports, errors = [], []
    upcoming, recent, undated = [], [], []

    for source in sources:
        if not source.get("enabled", True):
            continue
        item = fetch_source(source, fetcher=fetcher, now_ts=now_ts, recent_limit=recent_limit)
        reports.append({
            "key": item["key"],
            "name": item["name"],
            "type": item["type"],
            "url": item["url"],
            "ok": item["ok"],
            "error": item["error"],
            "upcoming_count": len(item["upcoming"]),
            "recent_count": len(item["recent"]),
            "undated_count": len(item["undated"]),
        })
        if not item["ok"]:
            errors.append("%s：%s" % (item["name"], item["error"]))
            continue
        upcoming.extend(item["upcoming"])
        recent.extend(item["recent"])
        undated.extend(item["undated"])

    upcoming.sort(key=lambda x: x["start_ts"])
    recent.sort(key=lambda x: x["start_ts"], reverse=True)

    return {
        "generated_at": now_ts,
        "sources": reports,
        "upcoming": upcoming,
        "recent": recent,
        "undated": undated,
        "errors": errors,
    }
