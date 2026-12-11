# -*- coding: utf-8 -*-
"""本地 SQLite 持久化：参赛规划看板、自定义赛事、自定义竞赛源。"""

from __future__ import annotations

import hashlib
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

STATUSES = ["观望", "组队中", "备赛中", "已报名", "已完赛"]
TARGET_YEARS = [2027, 2028, 2029]
SOURCE_TYPES = ["codeforces", "rss"]

MAX_TEXT = 500
MAX_NOTES = 2000


class ValidationError(ValueError):
    """入参不合法。"""


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _text(value, field, limit=MAX_TEXT, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValidationError("%s 必须是字符串" % field)
    value = value.strip()
    if required and not value:
        raise ValidationError("%s 不能为空" % field)
    if len(value) > limit:
        raise ValidationError("%s 超过 %d 字符上限" % (field, limit))
    return value


def _status(value):
    value = _text(value, "status", required=True)
    if value not in STATUSES:
        raise ValidationError("status 必须是 %s 之一" % "/".join(STATUSES))
    return value


def _year(value):
    if value in (None, ""):
        return None
    try:
        year = int(value)
    except (TypeError, ValueError):
        raise ValidationError("target_year 必须是整数")
    if not 2000 <= year <= 2100:
        raise ValidationError("target_year 超出合理范围")
    return year


def _deadline(value):
    """只接受用户手填的真实官方 DDL 文本，这里不做任何推断或补全。"""
    return _text(value, "deadline", limit=120)


def _url(value):
    value = _text(value, "official_url", limit=300)
    if value and not (value.startswith("http://") or value.startswith("https://")):
        raise ValidationError("official_url 必须以 http:// 或 https:// 开头")
    return value


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self):
        with self._lock:
            self._conn.close()

    def _init_schema(self):
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contest_key TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT '观望',
                    target_year INTEGER,
                    teammates TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT '',
                    official_url TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS custom_contests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT '',
                    official_url TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT '',
                    cycle TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    url TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    builtin INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    # ---------- 规划看板 ----------

    def list_plans(self):
        with self._lock:
            rows = self._conn.execute("SELECT * FROM plans ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

    def get_plan(self, plan_id):
        with self._lock:
            row = self._conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
        return dict(row) if row else None

    def create_plan(self, data):
        record = {
            "contest_key": _text(data.get("contest_key"), "contest_key", required=True),
            "title": _text(data.get("title"), "title", required=True),
            "category": _text(data.get("category"), "category"),
            "status": _status(data.get("status") or STATUSES[0]),
            "target_year": _year(data.get("target_year")),
            "teammates": _text(data.get("teammates"), "teammates"),
            "notes": _text(data.get("notes"), "notes", limit=MAX_NOTES),
            "deadline": _deadline(data.get("deadline")),
            "official_url": _url(data.get("official_url")),
        }
        stamp = _now()
        with self._lock:
            cursor = self._conn.execute(
                """INSERT INTO plans
                   (contest_key, title, category, status, target_year, teammates, notes,
                    deadline, official_url, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record["contest_key"], record["title"], record["category"], record["status"],
                 record["target_year"], record["teammates"], record["notes"],
                 record["deadline"], record["official_url"], stamp, stamp),
            )
            self._conn.commit()
            plan_id = cursor.lastrowid
        return self.get_plan(plan_id)

    def update_plan(self, plan_id, data):
        current = self.get_plan(plan_id)
        if current is None:
            return None
        updates = {}
        if "title" in data:
            updates["title"] = _text(data["title"], "title", required=True)
        if "category" in data:
            updates["category"] = _text(data["category"], "category")
        if "status" in data:
            updates["status"] = _status(data["status"])
        if "target_year" in data:
            updates["target_year"] = _year(data["target_year"])
        if "teammates" in data:
            updates["teammates"] = _text(data["teammates"], "teammates")
        if "notes" in data:
            updates["notes"] = _text(data["notes"], "notes", limit=MAX_NOTES)
        if "deadline" in data:
            updates["deadline"] = _deadline(data["deadline"])
        if "official_url" in data:
            updates["official_url"] = _url(data["official_url"])
        if not updates:
            return current
        updates["updated_at"] = _now()
        assignments = ", ".join("%s = ?" % key for key in updates)
        values = list(updates.values()) + [plan_id]
        with self._lock:
            self._conn.execute("UPDATE plans SET %s WHERE id = ?" % assignments, values)
            self._conn.commit()
        return self.get_plan(plan_id)

    def delete_plan(self, plan_id):
        with self._lock:
            cursor = self._conn.execute("DELETE FROM plans WHERE id = ?", (plan_id,))
            self._conn.commit()
        return cursor.rowcount > 0

    # ---------- 自定义赛事 ----------

    def list_custom(self):
        with self._lock:
            rows = self._conn.execute("SELECT * FROM custom_contests ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

    def create_custom(self, data):
        record = {
            "title": _text(data.get("title"), "title", required=True),
            "category": _text(data.get("category"), "category"),
            "official_url": _url(data.get("official_url")),
            "deadline": _deadline(data.get("deadline")),
            "cycle": _text(data.get("cycle"), "cycle"),
            "notes": _text(data.get("notes"), "notes", limit=MAX_NOTES),
        }
        with self._lock:
            cursor = self._conn.execute(
                """INSERT INTO custom_contests
                   (title, category, official_url, deadline, cycle, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (record["title"], record["category"], record["official_url"],
                 record["deadline"], record["cycle"], record["notes"], _now()),
            )
            self._conn.commit()
            new_id = cursor.lastrowid
            row = self._conn.execute("SELECT * FROM custom_contests WHERE id = ?", (new_id,)).fetchone()
        return dict(row)

    def delete_custom(self, custom_id):
        with self._lock:
            cursor = self._conn.execute("DELETE FROM custom_contests WHERE id = ?", (custom_id,))
            self._conn.commit()
        return cursor.rowcount > 0

    # ---------- 竞赛源 ----------

    def seed_sources(self, sources):
        with self._lock:
            for source in sources:
                self._conn.execute(
                    """INSERT OR IGNORE INTO sources (key, name, type, url, enabled, builtin, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (source["key"], source["name"], source["type"], source["url"],
                     1 if source.get("enabled", True) else 0,
                     1 if source.get("builtin") else 0, _now()),
                )
            self._conn.commit()

    def list_sources(self):
        with self._lock:
            rows = self._conn.execute("SELECT * FROM sources ORDER BY id ASC").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["enabled"] = bool(item["enabled"])
            item["builtin"] = bool(item["builtin"])
            result.append(item)
        return result

    def add_source(self, data):
        name = _text(data.get("name"), "name", required=True)
        url = _url(data.get("url"))
        if not url:
            raise ValidationError("url 不能为空")
        kind = _text(data.get("type") or "rss", "type", required=True)
        if kind not in SOURCE_TYPES:
            raise ValidationError("type 必须是 %s 之一" % "/".join(SOURCE_TYPES))
        key = _text(data.get("key"), "key")
        if not key:
            digest = hashlib.sha1(("%s|%s" % (name, url)).encode("utf-8")).hexdigest()[:10]
            key = "custom-%s" % digest
        with self._lock:
            try:
                cursor = self._conn.execute(
                    """INSERT INTO sources (key, name, type, url, enabled, builtin, created_at)
                       VALUES (?, ?, ?, ?, 1, 0, ?)""",
                    (key, name, kind, url, _now()),
                )
                self._conn.commit()
            except sqlite3.IntegrityError:
                raise ValidationError("该数据源 key 已存在：%s" % key)
            row = self._conn.execute("SELECT * FROM sources WHERE id = ?", (cursor.lastrowid,)).fetchone()
        item = dict(row)
        item["enabled"] = bool(item["enabled"])
        item["builtin"] = bool(item["builtin"])
        return item

    def delete_source(self, source_id):
        with self._lock:
            row = self._conn.execute("SELECT builtin FROM sources WHERE id = ?", (source_id,)).fetchone()
            if row is None:
                return None
            if row["builtin"]:
                raise ValidationError("内置数据源不可删除")
            self._conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
            self._conn.commit()
        return True


# ---------- Notion Markdown 导出 ----------

def _md_cell(value):
    text = "" if value is None else str(value)
    text = text.replace("\\", "\\\\").replace("|", "\\|")
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")
    text = text.strip()
    return text or "—"


def export_markdown(plans, category_names=None):
    """导出 Notion 兼容的 Markdown 表格。"""
    names = category_names or {}
    lines = [
        "# 我的竞赛规划（Contest Radar 导出）",
        "",
        "| 赛事 | 类别 | 状态 | 目标年份 | 官方 DDL | 队友 | 备注 | 官网 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    if not plans:
        lines.append("| — | — | — | — | — | — | — | — |")
    for plan in plans:
        category = names.get(plan.get("category"), plan.get("category") or "")
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            _md_cell(plan.get("title")),
            _md_cell(category),
            _md_cell(plan.get("status")),
            _md_cell(plan.get("target_year")),
            _md_cell(plan.get("deadline")),
            _md_cell(plan.get("teammates")),
            _md_cell(plan.get("notes")),
            _md_cell(plan.get("official_url")),
        ))
    lines.append("")
    return "\n".join(lines)
