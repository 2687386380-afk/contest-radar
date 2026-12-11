# -*- coding: utf-8 -*-
"""Contest Radar 自动化测试。全部离线运行，不依赖外网。"""

from __future__ import annotations

import email.message
import http.client
import io
import json
import re
import ssl
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import catalog  # noqa: E402
import planner  # noqa: E402
import radar  # noqa: E402
import roadmap  # noqa: E402
import server  # noqa: E402

SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_snapshot  # noqa: E402

STATIC_DIR = ROOT / "static"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "update-contest-radar.yml"

_JS_REGEX_PREFIX = "(,=:[!&|?{};"


def _strip_js(source):
    """去掉注释、字符串与正则字面量，只留下用于括号配对检查的结构字符。"""
    out = []
    index, length = 0, len(source)
    previous = ""
    while index < length:
        char = source[index]
        if char == "/" and index + 1 < length and source[index + 1] == "/":
            while index < length and source[index] != "\n":
                index += 1
            continue
        if char == "/" and index + 1 < length and source[index + 1] == "*":
            index = source.index("*/", index) + 2
            continue
        if char in "\"'":
            quote = char
            index += 1
            while index < length and source[index] != quote:
                index += 2 if source[index] == "\\" else 1
            index += 1
            previous = "S"
            continue
        if char == "/" and previous in _JS_REGEX_PREFIX:
            index += 1
            in_class = False
            while index < length:
                if source[index] == "\\":
                    index += 2
                    continue
                if source[index] == "[":
                    in_class = True
                elif source[index] == "]":
                    in_class = False
                elif source[index] == "/" and not in_class:
                    index += 1
                    break
                index += 1
            previous = "S"
            continue
        if not char.isspace():
            previous = char
        out.append(char)
        index += 1
    return "".join(out)

# 2026 年第一个周六，用作冲突检测的基准日
_REF = datetime(2026, 1, 1)
_FIRST_SATURDAY = _REF + timedelta(days=(5 - _REF.weekday()) % 7)


def sat_ts(week_offset=0, hour=12, minute=0):
    moment = _FIRST_SATURDAY + timedelta(weeks=week_offset, hours=hour, minutes=minute)
    assert moment.weekday() == 5, "基准日必须是周六"
    return int(moment.timestamp())


def day_ts(week_offset=0, day_offset=0, hour=12, minute=0):
    moment = _FIRST_SATURDAY + timedelta(weeks=week_offset, days=day_offset,
                                          hours=hour, minutes=minute)
    return int(moment.timestamp())


CODEFORCES_SOURCE = radar.BUILTIN_SOURCES[0]


def cf_payload(now_ts):
    return {
        "status": "OK",
        "result": [
            {"id": 100, "name": "Old Round", "type": "CF", "phase": "FINISHED",
             "startTimeSeconds": now_ts - 86400 * 5, "durationSeconds": 7200},
            {"id": 101, "name": "Recent Round", "type": "CF", "phase": "FINISHED",
             "startTimeSeconds": now_ts - 3600, "durationSeconds": 7200},
            {"id": 200, "name": "Upcoming Round", "type": "CF", "phase": "BEFORE",
             "startTimeSeconds": now_ts + 7200, "durationSeconds": 7200},
            {"id": 201, "name": "Far Future Round", "type": "CF", "phase": "BEFORE",
             "startTimeSeconds": now_ts + 86400 * 3, "durationSeconds": 10800},
            {"id": 300, "name": "Running Round", "type": "CF", "phase": "CODING",
             "startTimeSeconds": now_ts - 600, "durationSeconds": 7200},
            {"id": 400, "name": "Broken Entry", "type": "CF", "phase": "BEFORE"},
            "not-a-dict",
        ],
    }


class TestCodeforcesParsing(unittest.TestCase):
    def setUp(self):
        self.now = sat_ts(week_offset=10, hour=8)

    def test_parse_splits_upcoming_and_recent(self):
        upcoming, recent = radar.parse_codeforces_payload(
            cf_payload(self.now), CODEFORCES_SOURCE, self.now)

        self.assertEqual([item["external_id"] for item in upcoming], ["200", "201"])
        self.assertEqual([item["external_id"] for item in recent], ["101", "100"])

    def test_upcoming_item_fields_are_real(self):
        upcoming, _ = radar.parse_codeforces_payload(
            cf_payload(self.now), CODEFORCES_SOURCE, self.now)
        item = upcoming[0]

        self.assertEqual(item["key"], "codeforces-200")
        self.assertEqual(item["title"], "Upcoming Round")
        self.assertEqual(item["url"], "https://codeforces.com/contest/200")
        self.assertEqual(item["start_ts"], self.now + 7200)
        self.assertEqual(item["duration_s"], 7200)
        self.assertEqual(item["countdown_s"], 7200)
        self.assertEqual(item["countdown_text"], "2 小时 00 分 00 秒")
        self.assertEqual(item["duration_text"], "2 小时")
        self.assertTrue(item["date_known"])
        self.assertRegex(item["start_local"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")

    def test_non_contest_phases_and_broken_rows_are_ignored(self):
        upcoming, recent = radar.parse_codeforces_payload(
            cf_payload(self.now), CODEFORCES_SOURCE, self.now)
        ids = {item["external_id"] for item in upcoming + recent}
        self.assertNotIn("300", ids)
        self.assertNotIn("400", ids)

    def test_recent_limit_keeps_newest(self):
        payload = {
            "status": "OK",
            "result": [
                {"id": i, "name": "R%d" % i, "phase": "FINISHED",
                 "startTimeSeconds": self.now - i * 3600, "durationSeconds": 3600}
                for i in range(1, 11)
            ],
        }
        _, recent = radar.parse_codeforces_payload(payload, CODEFORCES_SOURCE, self.now, recent_limit=3)
        self.assertEqual(len(recent), 3)
        self.assertEqual([item["external_id"] for item in recent], ["1", "2", "3"])

    def test_invalid_payloads_raise(self):
        with self.assertRaises(ValueError):
            radar.parse_codeforces_payload({"status": "FAILED", "comment": "boom"},
                                           CODEFORCES_SOURCE, self.now)
        with self.assertRaises(ValueError):
            radar.parse_codeforces_payload({"status": "OK"}, CODEFORCES_SOURCE, self.now)
        with self.assertRaises(ValueError):
            radar.parse_codeforces_payload(["not", "an", "object"], CODEFORCES_SOURCE, self.now)


class TestCountdown(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(radar.format_countdown(None), "未知")
        self.assertEqual(radar.format_countdown(-5), "已开赛")
        self.assertEqual(radar.format_countdown(0), "00 分 00 秒")
        self.assertEqual(radar.format_countdown(59), "00 分 59 秒")
        self.assertEqual(radar.format_countdown(3661), "1 小时 01 分 01 秒")
        self.assertEqual(radar.format_countdown(90000), "1 天 01 小时 00 分")

    def test_duration_formats(self):
        self.assertEqual(radar.format_duration(0), "0 秒")
        self.assertEqual(radar.format_duration(45), "45 秒")
        self.assertEqual(radar.format_duration(3600), "1 小时")
        self.assertEqual(radar.format_duration(9000), "2 小时 30 分")
        self.assertEqual(radar.format_duration(None), "未知")


class TestSaturdayConflict(unittest.TestCase):
    def test_inside_window(self):
        self.assertTrue(radar.saturday_conflict(sat_ts(hour=11), 7200))

    def test_window_boundaries(self):
        self.assertTrue(radar.saturday_conflict(sat_ts(hour=10), 3600))
        self.assertTrue(radar.saturday_conflict(sat_ts(hour=17), 7200))
        self.assertFalse(radar.saturday_conflict(sat_ts(hour=9), 3600))
        self.assertFalse(radar.saturday_conflict(sat_ts(hour=18), 3600))

    def test_full_day_span(self):
        self.assertTrue(radar.saturday_conflict(sat_ts(hour=10), 8 * 3600))

    def test_other_days_do_not_conflict(self):
        self.assertFalse(radar.saturday_conflict(day_ts(day_offset=1, hour=11), 7200))
        self.assertFalse(radar.saturday_conflict(day_ts(day_offset=-1, hour=11), 7200))

    def test_multi_day_span_reaching_saturday(self):
        friday_evening = day_ts(day_offset=-1, hour=20)
        self.assertTrue(radar.saturday_conflict(friday_evening, 20 * 3600))

    def test_multi_day_span_ending_before_window(self):
        friday_evening = day_ts(day_offset=-1, hour=20)
        self.assertFalse(radar.saturday_conflict(friday_evening, 3 * 3600))

    def test_zero_duration(self):
        self.assertFalse(radar.saturday_conflict(sat_ts(hour=11), 0))

    def test_conflict_flag_flows_into_parsed_item(self):
        start = sat_ts(hour=11)
        payload = {"status": "OK", "result": [
            {"id": 1, "name": "Saturday Round", "phase": "BEFORE",
             "startTimeSeconds": start, "durationSeconds": 7200},
        ]}
        upcoming, _ = radar.parse_codeforces_payload(payload, CODEFORCES_SOURCE, start - 3600)
        self.assertTrue(upcoming[0]["conflict"])
        self.assertEqual(upcoming[0]["conflict_window"], "周六 10:00–18:00")


class TestSourceIsolation(unittest.TestCase):
    def setUp(self):
        self.now = sat_ts(week_offset=10, hour=8)

    def test_fetch_source_success(self):
        result = radar.fetch_source(
            CODEFORCES_SOURCE,
            fetcher=lambda url: json.dumps(cf_payload(self.now)),
            now_ts=self.now,
        )
        self.assertTrue(result["ok"])
        self.assertIsNone(result["error"])
        self.assertEqual(len(result["upcoming"]), 2)

    def test_network_failure_is_reported_not_raised(self):
        def boom(url):
            raise urllib.error.URLError("name resolution failed")

        result = radar.fetch_source(CODEFORCES_SOURCE, fetcher=boom, now_ts=self.now)
        self.assertFalse(result["ok"])
        self.assertIn("网络不可达", result["error"])
        self.assertEqual(result["upcoming"], [])

    def test_http_error_is_reported(self):
        def boom(url):
            error = urllib.error.HTTPError(url, 503, "Service Unavailable", None, io.BytesIO(b""))
            try:
                raise error
            finally:
                error.close()

        result = radar.fetch_source(CODEFORCES_SOURCE, fetcher=boom, now_ts=self.now)
        self.assertFalse(result["ok"])
        self.assertIn("503", result["error"])

    def test_bad_json_is_reported(self):
        result = radar.fetch_source(CODEFORCES_SOURCE, fetcher=lambda url: "not json",
                                    now_ts=self.now)
        self.assertFalse(result["ok"])
        self.assertIn("数据解析失败", result["error"])

    def test_one_bad_source_does_not_break_others(self):
        sources = [
            CODEFORCES_SOURCE,
            {"key": "broken", "name": "坏掉的源", "type": "rss",
             "url": "https://example.invalid/feed.xml", "enabled": True, "builtin": False},
        ]

        def fetcher(url):
            if "codeforces" in url:
                return json.dumps(cf_payload(self.now))
            raise urllib.error.URLError("offline")

        payload = radar.fetch_live(sources, fetcher=fetcher, now_ts=self.now)
        self.assertEqual(len(payload["upcoming"]), 2)
        self.assertEqual(len(payload["errors"]), 1)
        self.assertIn("坏掉的源", payload["errors"][0])
        self.assertEqual([s["ok"] for s in payload["sources"]], [True, False])

    def test_disabled_source_is_skipped(self):
        sources = [dict(CODEFORCES_SOURCE, enabled=False)]
        payload = radar.fetch_live(sources, fetcher=lambda url: "{}", now_ts=self.now)
        self.assertEqual(payload["sources"], [])
        self.assertEqual(payload["upcoming"], [])

    def test_unsupported_source_type(self):
        source = {"key": "x", "name": "未知源", "type": "weird", "url": "https://x", "enabled": True}
        result = radar.fetch_source(source, fetcher=lambda url: "{}", now_ts=self.now)
        self.assertFalse(result["ok"])
        self.assertIn("不支持的源类型", result["error"])


class TestRssParsing(unittest.TestCase):
    RSS = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel>
      <title>Contest Feed</title>
      <item>
        <title>Spring Hackathon 2027</title>
        <link>https://example.org/hackathon</link>
        <pubDate>Mon, 01 Mar 2027 09:00:00 +0800</pubDate>
      </item>
      <item><title>No Date Item</title><link>https://example.org/no-date</link></item>
    </channel></rss>"""

    ATOM = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>Atom Contest</title>
        <link href="https://example.org/atom"/>
        <updated>2027-04-01T10:00:00Z</updated>
      </entry>
    </feed>"""

    def setUp(self):
        self.source = {"key": "feed", "name": "测试 RSS", "type": "rss",
                       "url": "https://example.org/feed.xml", "enabled": True}

    def test_rss_items_never_claim_a_start_time(self):
        items = radar.parse_rss_payload(self.RSS, self.source)
        self.assertEqual(len(items), 2)
        for item in items:
            self.assertFalse(item["date_known"])
            self.assertIsNone(item["start_ts"])
            self.assertEqual(item["countdown_text"], "未知")
            self.assertFalse(item["conflict"])
        self.assertEqual(items[0]["title"], "Spring Hackathon 2027")
        self.assertTrue(items[0]["published_local"])
        self.assertEqual(items[1]["published_local"], "")

    def test_atom_entries(self):
        items = radar.parse_rss_payload(self.ATOM, self.source)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["url"], "https://example.org/atom")
        self.assertFalse(items[0]["date_known"])

    def test_malformed_xml_is_isolated(self):
        result = radar.fetch_source(self.source, fetcher=lambda url: "<rss><broken>",
                                    now_ts=int(datetime.now().timestamp()))
        self.assertFalse(result["ok"])
        self.assertIn("RSS 解析失败", result["error"])


class TestCatalog(unittest.TestCase):
    REQUIRED_IDS = {
        "tiaozhanbei-da", "tiaozhanbei-xiao", "cicsic", "dachuang",
        "icpc", "ccpc", "csp", "gplt", "lanqiao",
        "kaggle", "tianchi", "datafountain", "neurips-comp", "icml-comp", "kdd-cup",
        "csc-os", "csc-compiler", "csc-db", "csc-cpu", "ciscn",
        "cumcm", "mcm-icm", "cmc",
    }

    def test_all_required_contests_present(self):
        ids = {entry["id"] for entry in catalog.CATALOG}
        self.assertEqual(self.REQUIRED_IDS - ids, set())

    def test_every_entry_is_well_formed(self):
        category_keys = {c["key"] for c in catalog.CATEGORIES}
        for entry in catalog.CATALOG:
            with self.subTest(entry=entry["id"]):
                self.assertTrue(entry["official_url"].startswith(("http://", "https://")))
                self.assertIn(entry["category"], category_keys)
                self.assertTrue(entry["grades"])
                self.assertTrue(set(entry["grades"]) <= set(catalog.GRADES))
                self.assertTrue(entry["recognition"])
                self.assertTrue(set(entry["recognition"]) <= set(catalog.RECOGNITION))
                self.assertIn(entry["verdict"], catalog.VERDICTS)
                self.assertIn(entry["difficulty"], range(1, 6))
                self.assertIn(entry["effort"], range(1, 6))
                self.assertTrue(entry["summary"].strip())
                self.assertTrue(entry["cycle"].strip())

    def test_no_fabricated_deadlines(self):
        precise_date = re.compile(r"\d{4}-\d{2}-\d{2}")
        for entry in catalog.CATALOG:
            with self.subTest(entry=entry["id"]):
                self.assertNotIn("deadline", entry)
                self.assertNotIn("ddl", entry)
                blob = " ".join([entry["cycle"], entry["summary"]])
                self.assertIsNone(precise_date.search(blob),
                                  "图谱不得写入具体报名截止日期")

    def test_cycle_claims_are_honest(self):
        yearly = [e for e in catalog.CATALOG if "以官网当年通知为准" not in e["cycle"]]
        for entry in yearly:
            with self.subTest(entry=entry["id"]):
                self.assertIn("以", entry["cycle"])

    def test_filter_by_category(self):
        result = catalog.filter_catalog(category="systems")
        self.assertTrue(result)
        self.assertTrue(all(e["category"] == "systems" for e in result))

    def test_filter_by_grade(self):
        result = catalog.filter_catalog(grade="大一可冲")
        self.assertTrue(result)
        self.assertTrue(all("大一可冲" in e["grades"] for e in result))

    def test_filter_by_recognition(self):
        result = catalog.filter_catalog(recognition="美研科研")
        self.assertTrue(result)
        self.assertTrue(all("美研科研" in e["recognition"] for e in result))

    def test_filter_by_verdict(self):
        result = catalog.filter_catalog(verdict="入门热身")
        self.assertEqual([e["id"] for e in result], ["lanqiao"])

    def test_filter_by_difficulty_and_effort(self):
        result = catalog.filter_catalog(max_difficulty=2, max_effort=2)
        self.assertTrue(result)
        for entry in result:
            self.assertLessEqual(entry["difficulty"], 2)
            self.assertLessEqual(entry["effort"], 2)

    def test_filter_by_query(self):
        result = catalog.filter_catalog(query="ICPC")
        ids = [e["id"] for e in result]
        self.assertIn("icpc", ids)
        for entry in result:
            blob = " ".join([entry["name"], entry["short_name"], entry["summary"],
                             entry["cycle"]]).lower()
            self.assertIn("icpc", blob)
        result = catalog.filter_catalog(query="操作系统")
        self.assertEqual([e["id"] for e in result], ["csc-os"])
        result = catalog.filter_catalog(query="不存在的关键词")
        self.assertEqual(result, [])

    def test_combined_filters(self):
        result = catalog.filter_catalog(category="algo", grade="大一可冲",
                                        recognition="大厂校招")
        self.assertTrue(result)
        for entry in result:
            self.assertEqual(entry["category"], "algo")
            self.assertIn("大一可冲", entry["grades"])
            self.assertIn("大厂校招", entry["recognition"])

    def test_get_entry(self):
        self.assertEqual(catalog.get_entry("icpc")["short_name"], "ICPC")
        self.assertIsNone(catalog.get_entry("nope"))


class TestRoadmapData(unittest.TestCase):
    TRACK_KEYS = {"research", "industry", "baoyan"}
    YEAR_KEYS = ["y1", "y2", "y3", "y4"]
    YEAR_SPANS = ["2026–2027", "2027–2028", "2028–2029", "2029–2030"]

    def setUp(self):
        self.data = roadmap.build_roadmap()
        self.tracks = {track["key"]: track for track in self.data["tracks"]}

    def iter_items(self):
        """产出 (track, year, kind, item)。"""
        for track in self.data["tracks"]:
            for year in track["years"]:
                for kind, key in (("window", "windows"), ("pitfall", "pitfalls"), ("node", "nodes")):
                    for item in year[key]:
                        yield track, year, kind, item

    def test_three_tracks_cover_four_academic_years(self):
        self.assertEqual(set(self.tracks), self.TRACK_KEYS)
        self.assertEqual(self.data["month_order"], [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8])
        for track in self.data["tracks"]:
            with self.subTest(track=track["key"]):
                self.assertEqual([year["key"] for year in track["years"]], self.YEAR_KEYS)
                self.assertEqual([year["span"] for year in track["years"]], self.YEAR_SPANS)
                self.assertTrue(track["name"].strip())
                self.assertTrue(track["goal"].strip())
                self.assertTrue(track["principle"].strip())
                for year in track["years"]:
                    self.assertTrue(year["focus"].strip())
                    self.assertTrue(year["nodes"])
                    self.assertTrue(year["windows"])
                    self.assertTrue(year["pitfalls"])

    def test_node_ids_are_unique(self):
        ids = [node["id"] for _, _, kind, node in self.iter_items() if kind == "node"]
        self.assertEqual(len(ids), len(set(ids)))

    def test_contest_nodes_reference_the_catalog(self):
        for track, year, kind, node in self.iter_items():
            if kind != "node" or not node["contest_id"]:
                continue
            with self.subTest(node=node["id"]):
                entry = catalog.get_entry(node["contest_id"])
                self.assertIsNotNone(entry, "路线图引用了图谱中不存在的赛事")
                self.assertEqual(node["title"], entry["name"])
                self.assertEqual(node["official_url"], entry["official_url"])
                self.assertEqual(node["category"], entry["category"])

    def test_non_contest_nodes_are_self_contained(self):
        for track, year, kind, node in self.iter_items():
            if kind != "node" or node["contest_id"]:
                continue
            with self.subTest(node=node["id"]):
                self.assertTrue(node["title"].strip())
                self.assertEqual(node["category"], "")
                self.assertEqual(node["cycle"], "")

    def test_roles_and_spans_are_valid(self):
        for track, year, kind, item in self.iter_items():
            with self.subTest(item=item.get("id") or item["label"]):
                if kind == "node":
                    self.assertIn(item["role"], roadmap.ROLES)
                    self.assertIn(item["target_year"], range(2026, 2031))
                    self.assertGreaterEqual(item["target_year"], year["start_year"])
                    self.assertLessEqual(item["target_year"], year["start_year"] + 1)
                else:
                    self.assertTrue(item["label"].strip())
                    self.assertTrue(item["note"].strip())
                self.assertTrue(item["spans"])
                for start, end in item["spans"]:
                    self.assertGreaterEqual(start, 1)
                    self.assertLessEqual(end, 12)
                    self.assertLessEqual(start, end)
                    self.assertFalse(start <= 8 and end >= 9,
                                     "赛季窗口不得横跨学年边界：%s" % item["spans"])

    def test_no_fabricated_deadlines(self):
        """路线图只给月份级周期规律，绝不出现具体年份的精确日期。"""
        precise = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}\s*月\s*\d{1,2}\s*[日号]")
        fields = ("label", "note", "title", "short", "why", "caution", "focus",
                  "goal", "principle", "window_text", "cycle")
        for track, year, kind, item in self.iter_items():
            texts = [item.get(field, "") for field in fields if isinstance(item.get(field), str)]
            texts += [track["goal"], track["principle"], year["focus"], year["span"]]
            with self.subTest(item=item.get("id") or item["label"]):
                self.assertIsNone(precise.search(" ".join(texts)),
                                  "路线图不得写入具体日期：%s" % " ".join(texts))
                self.assertNotIn("deadline", item)
                self.assertNotIn("ddl", item)

    def test_plan_payload_never_carries_a_deadline(self):
        for track, year, kind, node in self.iter_items():
            if kind != "node":
                continue
            payload = node["plan_payload"]
            with self.subTest(node=node["id"]):
                self.assertEqual(payload["deadline"], "")
                self.assertIn(payload["status"], planner.STATUSES)
                self.assertEqual(payload["target_year"], node["target_year"])
                self.assertTrue(payload["notes"].startswith("路线图 · "))
                self.assertLessEqual(len(payload["notes"]), planner.MAX_NOTES)
                if node["contest_id"]:
                    self.assertEqual(payload["contest_key"], node["contest_id"])
                    self.assertEqual(payload["title"], node["title"])
                else:
                    self.assertEqual(payload["contest_key"], "roadmap:%s" % node["id"])
                    self.assertTrue(payload["title"].strip())

    def test_plan_payload_is_accepted_by_the_planner(self):
        node = self.tracks["research"]["years"][0]["nodes"][0]
        with tempfile.TemporaryDirectory() as tmp:
            db = planner.Database(Path(tmp) / "roadmap.db")
            try:
                plan = db.create_plan(node["plan_payload"])
                self.assertEqual(plan["contest_key"], node["contest_id"])
                self.assertEqual(plan["deadline"], "")
                self.assertEqual(plan["target_year"], node["target_year"])
            finally:
                db.close()

    def test_research_track_marks_contests_as_a_bonus(self):
        track = self.tracks["research"]
        self.assertIn("加分项", track["principle"])
        self.assertIn("替代品", track["principle"])
        mainline = [node for year in track["years"] for node in year["nodes"]
                    if node["role"] == "主线"]
        self.assertTrue(mainline)
        self.assertTrue(all(node["contest_id"] is None for node in mainline))

    def test_industry_track_covers_the_hard_currency_contests(self):
        ids = {node["contest_id"] for year in self.tracks["industry"]["years"]
               for node in year["nodes"] if node["contest_id"]}
        for expected in ("icpc", "ccpc", "csp", "csc-os", "csc-compiler", "csc-db", "kaggle"):
            self.assertIn(expected, ids)

    def test_baoyan_track_matches_the_odd_even_cycle(self):
        years = {}
        for year in self.tracks["baoyan"]["years"]:
            for node in year["nodes"]:
                if node["contest_id"]:
                    years.setdefault(node["contest_id"], set()).add(node["target_year"])
        self.assertEqual(years["tiaozhanbei-da"], {2027, 2029})
        self.assertEqual(years["tiaozhanbei-xiao"], {2028})
        self.assertIn("cicsic", years)
        self.assertIn("cumcm", years)

    def test_every_year_has_an_exam_week_pitfall(self):
        for track in self.data["tracks"]:
            for year in track["years"]:
                with self.subTest(track=track["key"], year=year["key"]):
                    labels = [item["label"] for item in year["pitfalls"]]
                    self.assertIn("期末考试周", labels)

    def test_pitfalls_cover_toefl_and_dachuang_midterm(self):
        labels = {item["label"] for _, _, kind, item in self.iter_items() if kind == "pitfall"}
        self.assertTrue(any("托福" in label for label in labels))
        self.assertTrue(any("大创中期" in label for label in labels))

    def test_window_text(self):
        self.assertEqual(roadmap.window_text([[9, 9]]), "9 月")
        self.assertEqual(roadmap.window_text([[3, 5]]), "3—5 月")
        self.assertEqual(roadmap.window_text([[9, 12], [1, 8]]), "9—12 月、1—8 月")

    def test_build_roadmap_filters_by_track(self):
        only = roadmap.build_roadmap("baoyan")
        self.assertEqual([track["key"] for track in only["tracks"]], ["baoyan"])
        self.assertEqual(only["tracks"][0]["years"][0]["label"], "大一")
        with self.assertRaises(planner.ValidationError):
            roadmap.build_roadmap("nope")

    def test_get_track(self):
        self.assertEqual(roadmap.get_track("industry")["name"], "大厂 / 海外科技就业轨")
        self.assertIsNone(roadmap.get_track("nope"))


class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = planner.Database(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def make_plan(self, **overrides):
        data = {
            "contest_key": "icpc",
            "title": "ICPC 国际大学生程序设计竞赛",
            "category": "algo",
            "status": "观望",
            "target_year": 2027,
            "teammates": "张三、李四",
            "notes": "每周两次训练",
            "deadline": "2027-09-01 20:00",
            "official_url": "https://icpc.global/",
        }
        data.update(overrides)
        return self.db.create_plan(data)

    def test_create_and_list(self):
        plan = self.make_plan()
        self.assertEqual(plan["title"], "ICPC 国际大学生程序设计竞赛")
        self.assertEqual(plan["status"], "观望")
        self.assertEqual(plan["target_year"], 2027)
        plans = self.db.list_plans()
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0]["id"], plan["id"])

    def test_defaults(self):
        plan = self.db.create_plan({"contest_key": "x", "title": "最小记录"})
        self.assertEqual(plan["status"], "观望")
        self.assertIsNone(plan["target_year"])
        self.assertEqual(plan["deadline"], "")
        self.assertEqual(plan["official_url"], "")

    def test_update(self):
        plan = self.make_plan()
        updated = self.db.update_plan(plan["id"], {"status": "备赛中", "target_year": 2028,
                                                   "notes": "换队友"})
        self.assertEqual(updated["status"], "备赛中")
        self.assertEqual(updated["target_year"], 2028)
        self.assertEqual(updated["notes"], "换队友")
        self.assertEqual(updated["title"], plan["title"])

    def test_update_missing_returns_none(self):
        self.assertIsNone(self.db.update_plan(999, {"status": "备赛中"}))

    def test_delete(self):
        plan = self.make_plan()
        self.assertTrue(self.db.delete_plan(plan["id"]))
        self.assertFalse(self.db.delete_plan(plan["id"]))
        self.assertEqual(self.db.list_plans(), [])

    def test_validation(self):
        with self.assertRaises(planner.ValidationError):
            self.db.create_plan({"contest_key": "x", "title": "  "})
        with self.assertRaises(planner.ValidationError):
            self.make_plan(status="随便写")
        with self.assertRaises(planner.ValidationError):
            self.make_plan(target_year="abc")
        with self.assertRaises(planner.ValidationError):
            self.make_plan(target_year=9999)
        with self.assertRaises(planner.ValidationError):
            self.make_plan(official_url="javascript:alert(1)")
        with self.assertRaises(planner.ValidationError):
            self.make_plan(notes="x" * 5000)

    def test_custom_contests(self):
        item = self.db.create_custom({
            "title": "学院春季黑客松",
            "category": "comprehensive",
            "official_url": "https://example.org/hackathon",
            "deadline": "2027-03-15 23:59",
            "cycle": "每学期一次",
            "notes": "3 人组队",
        })
        self.assertEqual(item["title"], "学院春季黑客松")
        self.assertEqual(len(self.db.list_custom()), 1)
        self.assertTrue(self.db.delete_custom(item["id"]))
        self.assertFalse(self.db.delete_custom(item["id"]))

    def test_custom_requires_title(self):
        with self.assertRaises(planner.ValidationError):
            self.db.create_custom({"title": ""})

    def test_sources_seed_and_guard(self):
        self.db.seed_sources(radar.BUILTIN_SOURCES)
        sources = self.db.list_sources()
        self.assertEqual(len(sources), 1)
        self.assertTrue(sources[0]["builtin"])
        with self.assertRaises(planner.ValidationError):
            self.db.delete_source(sources[0]["id"])

        added = self.db.add_source({"name": "我的 RSS", "type": "rss",
                                    "url": "https://example.org/feed.xml"})
        self.assertFalse(added["builtin"])
        self.assertTrue(added["key"].startswith("custom-"))
        self.assertTrue(self.db.delete_source(added["id"]))

    def test_source_validation(self):
        with self.assertRaises(planner.ValidationError):
            self.db.add_source({"name": "x", "type": "rss", "url": "not-a-url"})
        with self.assertRaises(planner.ValidationError):
            self.db.add_source({"name": "x", "type": "bogus", "url": "https://a.example"})

    def test_markdown_export(self):
        self.make_plan(notes="含 | 竖线\n和换行")
        text = planner.export_markdown(self.db.list_plans(),
                                       {c["key"]: c["name"] for c in catalog.CATEGORIES})
        self.assertIn("| 赛事 | 类别 | 状态 | 目标年份 | 官方 DDL | 队友 | 备注 | 官网 |", text)
        self.assertIn("| --- | --- | --- | --- | --- | --- | --- | --- |", text)
        self.assertIn("算法与编程类", text)
        self.assertIn("2027-09-01 20:00", text)
        self.assertIn("含 \\| 竖线<br>和换行", text)
        self.assertTrue(text.endswith("\n"))

    def test_markdown_export_empty(self):
        text = planner.export_markdown([])
        self.assertIn("| — | — | — | — | — | — | — | — |", text)


class TestHttpApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "api.db"
        cls.now = sat_ts(week_offset=10, hour=8)

        def fake_live(sources):
            payload = radar.fetch_live(
                sources,
                fetcher=lambda url: json.dumps(cf_payload(cls.now)),
                now_ts=cls.now,
            )
            payload["generated_at"] = cls.now
            return payload

        cls.httpd = server.create_server("127.0.0.1", 0, cls.db_path, live_fetcher=fake_live)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.httpd.app.close()
        cls.tmp.cleanup()

    def call(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            headers = {}
            payload = None
            if body is not None:
                payload = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            conn.request(method, path, body=payload, headers=headers)
            response = conn.getresponse()
            raw = response.read().decode("utf-8")
            return response.status, dict(response.getheaders()), raw
        finally:
            conn.close()

    def json_call(self, method, path, body=None):
        status, headers, raw = self.call(method, path, body)
        return status, headers, (json.loads(raw) if raw else None)

    # ---------- 基础 ----------

    def test_health(self):
        status, _, data = self.json_call("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_index_and_security_headers(self):
        status, headers, raw = self.call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("Contest Radar", raw)

    def test_static_assets(self):
        for path, expected in (("/static/style.css", "text/css"),
                               ("/static/app.js", "javascript")):
            status, headers, _ = self.call("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn(expected, headers["Content-Type"])

    def test_unknown_routes(self):
        status, _, _ = self.call("GET", "/static/../server.py")
        self.assertEqual(status, 404)
        status, _, _ = self.call("GET", "/static/nope.js")
        self.assertEqual(status, 404)
        status, _, _ = self.call("GET", "/api/nope")
        self.assertEqual(status, 404)

    # ---------- 图谱 ----------

    def test_catalog_full(self):
        status, _, data = self.json_call("GET", "/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(len(data["entries"]), len(catalog.CATALOG))
        self.assertEqual(data["conflict_window"], "周六 10:00–18:00")
        self.assertEqual([c["key"] for c in data["categories"]],
                         [c["key"] for c in catalog.CATEGORIES])

    def test_catalog_filters(self):
        status, _, data = self.json_call("GET", "/api/catalog?category=systems&max_difficulty=5")
        self.assertEqual(status, 200)
        self.assertTrue(data["entries"])
        self.assertTrue(all(e["category"] == "systems" for e in data["entries"]))

        status, _, data = self.json_call(
            "GET", "/api/catalog?q=" + urllib.parse.quote("操作系统"))
        self.assertEqual([e["id"] for e in data["entries"]], ["csc-os"])

    def test_catalog_bad_filter(self):
        status, _, data = self.json_call("GET", "/api/catalog?max_difficulty=abc")
        self.assertEqual(status, 400)
        self.assertIn("max_difficulty", data["error"])

    # ---------- 实时赛程 ----------

    def test_live_endpoint(self):
        status, _, data = self.json_call("GET", "/api/live?refresh=1")
        self.assertEqual(status, 200)
        self.assertFalse(data["cached"])
        self.assertEqual(len(data["upcoming"]), 2)
        self.assertTrue(data["sources"][0]["ok"])
        self.assertEqual(data["errors"], [])
        first = data["upcoming"][0]
        self.assertEqual(first["url"], "https://codeforces.com/contest/200")
        self.assertIn("start_local", first)

    def test_live_cache(self):
        self.json_call("GET", "/api/live?refresh=1")
        status, _, data = self.json_call("GET", "/api/live")
        self.assertEqual(status, 200)
        self.assertTrue(data["cached"])

    def test_sync_endpoint_reports_metadata(self):
        self.json_call("GET", "/api/live?refresh=1")
        status, _, data = self.json_call("GET", "/api/sync")
        self.assertEqual(status, 200)
        self.assertFalse(data["auto_enabled"], "测试模式默认关闭后台自动同步")
        self.assertEqual(data["interval_s"], 0)
        self.assertIsNone(data["next_sync_ts"])
        self.assertIsNotNone(data["last_sync_ts"])
        self.assertGreaterEqual(data["runs"], 1)

    # ---------- 四年路线图 ----------

    def test_roadmap_endpoint(self):
        status, _, data = self.json_call("GET", "/api/roadmap")
        self.assertEqual(status, 200)
        self.assertEqual({track["key"] for track in data["tracks"]},
                         {"research", "industry", "baoyan"})
        self.assertEqual(data["month_order"], [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8])
        for track in data["tracks"]:
            self.assertEqual(len(track["years"]), 4)
            for year in track["years"]:
                self.assertTrue(year["nodes"])
                for node in year["nodes"]:
                    self.assertEqual(node["plan_payload"]["deadline"], "")

    def test_roadmap_track_filter(self):
        status, _, data = self.json_call("GET", "/api/roadmap?track=research")
        self.assertEqual(status, 200)
        self.assertEqual([track["key"] for track in data["tracks"]], ["research"])

        status, _, data = self.json_call("GET", "/api/roadmap?track=nope")
        self.assertEqual(status, 400)
        self.assertIn("nope", data["error"])

    def test_roadmap_node_joins_the_plan_board(self):
        _, _, data = self.json_call("GET", "/api/roadmap?track=industry")
        node = data["tracks"][0]["years"][0]["nodes"][0]
        status, _, created = self.json_call("POST", "/api/plans", node["plan_payload"])
        self.assertEqual(status, 201)
        self.assertEqual(created["plan"]["contest_key"], node["plan_payload"]["contest_key"])
        self.assertEqual(created["plan"]["deadline"], "")
        self.assertIn("路线图", created["plan"]["notes"])

        status, _, _ = self.json_call("DELETE", "/api/plans/%d" % created["plan"]["id"])
        self.assertEqual(status, 200)

    # ---------- 规划看板 ----------

    def test_plan_crud_cycle(self):
        status, _, data = self.json_call("POST", "/api/plans", {
            "contest_key": "icpc",
            "title": "ICPC 国际大学生程序设计竞赛",
            "category": "algo",
            "status": "组队中",
            "target_year": 2027,
            "teammates": "张三、李四",
            "deadline": "2027-09-01 20:00",
            "official_url": "https://icpc.global/",
        })
        self.assertEqual(status, 201)
        plan_id = data["plan"]["id"]
        self.assertEqual(data["plan"]["status"], "组队中")

        status, _, data = self.json_call("GET", "/api/plans")
        self.assertEqual(status, 200)
        self.assertIn("观望", data["statuses"])
        self.assertEqual(data["target_years"], [2027, 2028, 2029])
        self.assertTrue(any(p["id"] == plan_id for p in data["plans"]))

        status, _, data = self.json_call("PATCH", "/api/plans/%d" % plan_id,
                                         {"status": "已报名", "notes": "已缴费"})
        self.assertEqual(status, 200)
        self.assertEqual(data["plan"]["status"], "已报名")
        self.assertEqual(data["plan"]["notes"], "已缴费")

        status, _, _ = self.json_call("DELETE", "/api/plans/%d" % plan_id)
        self.assertEqual(status, 200)
        status, _, _ = self.json_call("DELETE", "/api/plans/%d" % plan_id)
        self.assertEqual(status, 404)

    def test_plan_validation_errors(self):
        status, _, data = self.json_call("POST", "/api/plans", {"contest_key": "x", "title": ""})
        self.assertEqual(status, 400)
        self.assertIn("title", data["error"])

        status, _, data = self.json_call("POST", "/api/plans", {
            "contest_key": "x", "title": "y", "status": "不存在的状态"})
        self.assertEqual(status, 400)

        status, _, data = self.json_call("POST", "/api/plans", {
            "contest_key": "x", "title": "y", "official_url": "javascript:alert(1)"})
        self.assertEqual(status, 400)

    def test_plan_patch_missing(self):
        status, _, _ = self.json_call("PATCH", "/api/plans/424242", {"status": "观望"})
        self.assertEqual(status, 404)

    def test_malformed_json_body(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("POST", "/api/plans", body=b"{not json",
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
        finally:
            conn.close()

    # ---------- 自定义赛事与导出 ----------

    def test_custom_contest_cycle(self):
        status, _, data = self.json_call("POST", "/api/custom", {
            "title": "2027 春季校内黑客松",
            "category": "comprehensive",
            "official_url": "https://example.org/hackathon",
            "deadline": "2027-03-15 23:59",
            "cycle": "每学期一次",
            "notes": "3 人组队",
        })
        self.assertEqual(status, 201)
        custom_id = data["custom"]["id"]

        status, _, data = self.json_call("GET", "/api/custom")
        self.assertEqual(status, 200)
        self.assertTrue(any(c["id"] == custom_id for c in data["custom"]))

        status, _, _ = self.json_call("DELETE", "/api/custom/%d" % custom_id)
        self.assertEqual(status, 200)
        status, _, _ = self.json_call("DELETE", "/api/custom/%d" % custom_id)
        self.assertEqual(status, 404)

    def test_export_markdown(self):
        self.json_call("POST", "/api/plans", {
            "contest_key": "cumcm", "title": "全国大学生数学建模竞赛",
            "category": "math", "status": "备赛中", "target_year": 2027,
            "deadline": "2027-09-01 20:00", "official_url": "https://www.mcm.edu.cn/",
        })
        status, headers, raw = self.call("GET", "/api/export/markdown")
        self.assertEqual(status, 200)
        self.assertIn("text/markdown", headers["Content-Type"])
        self.assertIn("attachment", headers["Content-Disposition"])
        self.assertIn("| 赛事 | 类别 | 状态 | 目标年份 | 官方 DDL | 队友 | 备注 | 官网 |", raw)
        self.assertIn("全国大学生数学建模竞赛", raw)
        self.assertIn("数理建模类", raw)

    def test_sources_endpoint(self):
        status, _, data = self.json_call("GET", "/api/sources")
        self.assertEqual(status, 200)
        self.assertTrue(any(s["key"] == "codeforces" and s["builtin"] for s in data["sources"]))

        status, _, data = self.json_call("POST", "/api/sources", {
            "name": "测试 RSS", "type": "rss", "url": "https://example.org/feed.xml"})
        self.assertEqual(status, 201)
        source_id = data["source"]["id"]

        status, _, _ = self.json_call("DELETE", "/api/sources/%d" % source_id)
        self.assertEqual(status, 200)


class TestFrontendContract(unittest.TestCase):
    # 静态文件里唯一允许出现的外链：说明弹窗的反馈入口（纯超链接，不加载任何外部资源）
    FEEDBACK_URLS = {
        "https://github.com/2687386380-afk/contest-radar/issues",
        "https://zhuoyixie.com",
    }
    EXTERNAL_RESOURCE_PATTERNS = (
        r'<script[^>]+src=["\']https?://',
        r'<link[^>]+href=["\']https?://',
        r'<img[^>]+src=["\']https?://',
        r'@import\s',
        r'url\(\s*["\']?(?:https?:)?//',
        r'fetch\(\s*["\']https?://',
        r'src=["\']//',
    )

    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        cls.js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        cls.css = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
        cls.html_ids = set(re.findall(r'id="([^"]+)"', cls.html))

    def test_static_files_exist(self):
        for name in ("index.html", "style.css", "app.js"):
            self.assertTrue((STATIC_DIR / name).is_file(), name)

    def test_zero_cdn(self):
        for name, content in (("index.html", self.html), ("style.css", self.css), ("app.js", self.js)):
            with self.subTest(file=name):
                self.assertNotIn("http://", content)
                self.assertNotIn("//cdn", content)
                for pattern in self.EXTERNAL_RESOURCE_PATTERNS:
                    self.assertIsNone(re.search(pattern, content),
                                      "静态文件不得加载外部资源：%s" % pattern)
                urls = set(re.findall(r'https://[^\s"\'<>)]+', content))
                self.assertLessEqual(urls, self.FEEDBACK_URLS,
                                     "静态文件只允许出现反馈入口外链：%s" % (urls - self.FEEDBACK_URLS))
        self.assertIn('href="/static/style.css"', self.html)
        self.assertIn('src="/static/app.js"', self.html)

    def test_zero_hardcoded_user_paths(self):
        pattern = re.compile(r"\b[A-Za-z]:[\\/]|/Users/|\\\\Users\\\\")
        for name, content in (("index.html", self.html), ("style.css", self.css), ("app.js", self.js)):
            with self.subTest(file=name):
                self.assertIsNone(pattern.search(content))

    def test_no_unsafe_dom_writes(self):
        for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML",
                          "document.write", "eval("):
            with self.subTest(token=forbidden):
                self.assertNotIn(forbidden, self.js)

    def test_js_brackets_are_balanced(self):
        """防止出现会让整个脚本解析失败的括号错误。"""
        code = _strip_js(self.js)
        pairs = {")": "(", "]": "[", "}": "{"}
        stack = []
        for char in code:
            if char in "([{":
                stack.append(char)
            elif char in ")]}":
                self.assertTrue(stack, "多余的闭合符号 %r" % char)
                self.assertEqual(stack[-1], pairs[char], "括号类型不匹配：%r" % char)
                stack.pop()
        self.assertEqual(stack, [], "存在未闭合的括号：%r" % stack)

    def test_external_links_are_scheme_checked(self):
        self.assertIn("function safeUrl", self.js)
        self.assertIn("^https?:\\/\\/", self.js)
        self.assertIn('rel: "noopener noreferrer"', self.js)

    def test_js_ids_exist_in_html(self):
        referenced = set(re.findall(r'\$\(\s*["\']([^"\']+)["\']\s*\)', self.js))
        self.assertTrue(referenced)
        missing = referenced - self.html_ids
        self.assertEqual(missing, set(), "JS 引用了 HTML 中不存在的 id：%s" % missing)

    def test_core_ids_present(self):
        required = {
            "theme-toggle",
            "tab-btn-live", "tab-btn-matrix", "tab-btn-plan", "tab-btn-custom",
            "panel-live", "panel-matrix", "panel-plan", "panel-custom",
            "btn-refresh-live", "live-status", "live-sources",
            "live-upcoming", "live-upcoming-count",
            "live-recent", "live-recent-count",
            "live-undated", "live-undated-count",
            "filter-category", "filter-grade", "filter-recognition", "filter-verdict",
            "filter-difficulty", "filter-effort", "filter-search", "btn-reset-filters",
            "matrix-list", "matrix-count",
            "plan-list", "plan-count", "btn-export-md",
            "custom-form", "custom-title", "custom-category", "custom-url",
            "custom-deadline", "custom-cycle", "custom-notes",
            "custom-list", "custom-count",
            "source-form", "source-name", "source-url", "source-list",
            "toast",
            "tab-btn-roadmap", "panel-roadmap", "roadmap-tracks", "roadmap-principle",
            "roadmap-legend", "roadmap-svg-wrap", "roadmap-nodes", "roadmap-count", "svg-kit",
        }
        self.assertEqual(required - self.html_ids, set())

    def test_tab_buttons_match_panels(self):
        tabs = set(re.findall(r'data-tab="([^"]+)"', self.html))
        self.assertEqual(tabs, {"live", "matrix", "plan", "custom", "roadmap"})
        for tab in tabs:
            self.assertIn("panel-" + tab, self.html_ids)

    def test_roadmap_tab_is_prominent(self):
        self.assertIn("四年路线图", self.html)
        self.assertIn("tab-btn-hot", self.html)
        self.assertIn(".tab-btn-hot", self.css)

    def test_roadmap_svg_is_built_from_the_kit(self):
        """SVG 用 template 原型克隆生成，静态文件里不出现命名空间 URI。"""
        self.assertIn('id="svg-kit"', self.html)
        self.assertIn("cloneNode", self.js)
        self.assertIn('/api/roadmap', self.js)
        self.assertIn("addPlan(node.plan_payload)", self.js)
        for cls in ("rm-head", "rm-month", "rm-window", "rm-pitfall", "rm-dot"):
            self.assertIn(cls, self.css)

    def test_no_inline_script_or_style(self):
        self.assertIsNone(re.search(r"<script(?![^>]*\bsrc=)", self.html))
        self.assertIsNone(re.search(r"<style", self.html))
        self.assertIsNone(re.search(r"\son\w+\s*=", self.html))

    def test_themes_defined(self):
        self.assertIn('[data-theme="sun"]', self.css)
        self.assertIn('[data-theme="night"]', self.css)
        self.assertIn("@media (max-width: 720px)", self.css)

    def test_sync_box_is_wired(self):
        for element_id in ("sync-box", "sync-last", "sync-next"):
            self.assertIn('id="%s"' % element_id, self.html)
        self.assertIn("/api/sync", self.js)

    def test_keyboard_shortcuts_are_wired(self):
        self.assertIn("initShortcuts", self.js)
        self.assertIn('event.key === "/"', self.js)
        self.assertIn('event.key === "Escape"', self.js)
        self.assertIn('event.key === "?"', self.js)
        for element_id in ("shortcuts-modal", "shortcuts-backdrop",
                           "btn-shortcuts", "btn-close-shortcuts"):
            self.assertIn('id="%s"' % element_id, self.html)
        self.assertIn("<kbd>", self.html)

    def test_24h_badge_is_wired(self):
        self.assertIn("24h 内开赛", self.js)
        self.assertIn("SOON_WINDOW_S = 86400", self.js)
        self.assertIn("soonTs", self.js)
        self.assertIn("hidden: !isSoon(item.start_ts)", self.js)

    def test_notes_field_is_a_textarea(self):
        self.assertRegex(self.html, r'<textarea id="custom-notes"')


class TestHttpClient(unittest.TestCase):
    """HTTPS 抓取：严格证书校验 + 容忍意外 EOF + 瞬时错误短退避重试。"""

    URL = "https://example.invalid/api"

    def fake_response(self, text):
        response = mock.Mock()
        response.headers = email.message.Message()
        response.read.return_value = text.encode("utf-8")
        response.__enter__ = lambda inner: inner
        response.__exit__ = lambda inner, *exc: False
        return response

    def http_error(self, code, msg):
        error = urllib.error.HTTPError(self.URL, code, msg, None, None)
        self.addCleanup(error.close)
        return error

    def test_ssl_context_keeps_strict_certificate_verification(self):
        context = radar.build_ssl_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_ssl_context_ignores_unexpected_eof_when_available(self):
        flag = getattr(ssl, "OP_IGNORE_UNEXPECTED_EOF", 0)
        context = radar.build_ssl_context()
        if flag:
            self.assertTrue(context.options & flag)
        else:  # 旧版 Python 没有该选项时仍必须保持严格校验
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_https_request_passes_the_ssl_context(self):
        seen = {}

        def capture(request, timeout=None, context=None):
            seen["context"] = context
            seen["timeout"] = timeout
            return self.fake_response("ok")

        with mock.patch.object(radar.urllib.request, "urlopen", capture):
            text = radar.http_get_text(self.URL, timeout=7)

        self.assertEqual(text, "ok")
        self.assertIsNotNone(seen["context"])
        self.assertEqual(seen["timeout"], 7)

    def test_transient_error_is_retried_twice_then_raised(self):
        calls = []

        def boom(request, timeout=None, context=None):
            calls.append(1)
            raise urllib.error.URLError(ssl.SSLEOFError("unexpected eof"))

        with mock.patch.object(radar.urllib.request, "urlopen", boom), \
                mock.patch.object(radar, "sleep", lambda seconds: None):
            with self.assertRaises(urllib.error.URLError):
                radar.http_get_text(self.URL)

        self.assertEqual(len(calls), 3, "首次请求 + 2 次重试")
        self.assertEqual(radar.RETRY_ATTEMPTS, 3)

    def test_retry_recovers_after_a_transient_failure(self):
        calls = []

        def flaky(request, timeout=None, context=None):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.URLError(ConnectionResetError("reset by peer"))
            return self.fake_response('{"status": "OK"}')

        with mock.patch.object(radar.urllib.request, "urlopen", flaky), \
                mock.patch.object(radar, "sleep", lambda seconds: None):
            text = radar.http_get_text(self.URL)

        self.assertEqual(text, '{"status": "OK"}')
        self.assertEqual(len(calls), 2)

    def test_transient_http_status_is_retried(self):
        calls = []
        error = self.http_error(503, "Service Unavailable")

        def boom(request, timeout=None, context=None):
            calls.append(1)
            raise error

        with mock.patch.object(radar.urllib.request, "urlopen", boom), \
                mock.patch.object(radar, "sleep", lambda seconds: None):
            with self.assertRaises(urllib.error.HTTPError):
                radar.http_get_text(self.URL)

        self.assertEqual(len(calls), 3)

    def test_permanent_error_is_not_retried(self):
        calls = []
        error = self.http_error(404, "Not Found")

        def boom(request, timeout=None, context=None):
            calls.append(1)
            raise error

        with mock.patch.object(radar.urllib.request, "urlopen", boom), \
                mock.patch.object(radar, "sleep", lambda seconds: None):
            with self.assertRaises(urllib.error.HTTPError):
                radar.http_get_text(self.URL)

        self.assertEqual(len(calls), 1)

    def test_transient_classification(self):
        self.assertTrue(radar.is_transient_error(
            urllib.error.URLError(ConnectionResetError("reset"))))
        self.assertTrue(radar.is_transient_error(self.http_error(429, "Too Many Requests")))
        self.assertFalse(radar.is_transient_error(self.http_error(404, "Not Found")))
        self.assertFalse(radar.is_transient_error(ValueError("数据解析失败")))


class TestAutoSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "sync.db"
        self.now = sat_ts(week_offset=10, hour=8)
        self.calls = []
        self.apps = []

    def tearDown(self):
        for app in self.apps:
            app.close()
        self.tmp.cleanup()

    def fake_live(self, sources):
        self.calls.append([source["key"] for source in sources])
        payload = radar.fetch_live(
            sources,
            fetcher=lambda url: json.dumps(cf_payload(self.now)),
            now_ts=self.now,
        )
        payload["generated_at"] = self.now
        return payload

    def make_app(self, refresh_hours=0, fetcher=None):
        app = server.App(self.db_path, live_fetcher=fetcher or self.fake_live,
                         refresh_hours=refresh_hours)
        self.apps.append(app)
        return app

    def test_metadata_before_any_sync(self):
        meta = self.make_app().sync_meta()
        self.assertFalse(meta["auto_enabled"])
        self.assertEqual(meta["interval_s"], 0)
        self.assertIsNone(meta["last_sync_ts"])
        self.assertIsNone(meta["next_sync_ts"])
        self.assertEqual(meta["runs"], 0)

    def test_manual_sync_updates_metadata(self):
        app = self.make_app()
        self.assertIsNone(app.sync_now())
        meta = app.sync_meta()
        self.assertEqual(meta["runs"], 1)
        self.assertIsNotNone(meta["last_sync_ts"])
        self.assertIsNone(meta["last_error"])
        self.assertEqual(self.calls, [["codeforces"]])

    def test_sync_failure_is_recorded_not_raised(self):
        def boom(sources):
            raise RuntimeError("源全挂")

        app = self.make_app(fetcher=boom)
        self.assertEqual(app.sync_now(), "源全挂")
        meta = app.sync_meta()
        self.assertEqual(meta["last_error"], "源全挂")
        self.assertEqual(meta["runs"], 1)

    def test_refresh_hours_turns_on_the_next_sync_countdown(self):
        app = self.make_app(refresh_hours=6)
        app.start_autosync()
        meta = app.sync_meta()
        self.assertTrue(meta["auto_enabled"])
        self.assertEqual(meta["interval_s"], 6 * 3600)
        self.assertIsNotNone(meta["next_sync_ts"])
        self.assertGreater(meta["next_sync_ts"], time.time())
        app.autosync.stop()
        self.assertIsNone(app.sync_meta()["next_sync_ts"])

    def test_background_thread_syncs_then_stops_cleanly(self):
        app = self.make_app()
        sync = server.AutoSync(app, interval_s=0.05)
        sync.start()
        thread = sync._thread

        deadline = time.time() + 5
        while len(self.calls) < 2 and time.time() < deadline:
            time.sleep(0.02)
        self.assertGreaterEqual(len(self.calls), 2, "后台线程应在间隔到达后自动同步")

        sync.stop()
        self.assertFalse(thread.is_alive(), "守护线程必须退出")
        self.assertIsNone(sync.next_due())
        settled = len(self.calls)
        time.sleep(0.2)
        self.assertEqual(len(self.calls), settled, "停止后不应再触发同步")

    def test_zero_interval_never_starts_a_thread(self):
        app = self.make_app(refresh_hours=0)
        app.start_autosync()
        self.assertIsNone(app.autosync._thread)


class TestCliArguments(unittest.TestCase):
    def test_refresh_hours_default_and_override(self):
        parser = server.build_parser()
        self.assertEqual(parser.parse_args([]).refresh_hours, server.DEFAULT_REFRESH_HOURS)
        self.assertEqual(server.DEFAULT_REFRESH_HOURS, 6.0)
        self.assertEqual(parser.parse_args(["--refresh-hours", "0.5"]).refresh_hours, 0.5)
        self.assertEqual(parser.parse_args(["--refresh-hours", "0"]).refresh_hours, 0)


class TestDarkModeContract(unittest.TestCase):
    """Night Pop 深色模式契约：color-scheme、控件 token、禁用态、表头、SVG、弹窗、滚动条。"""

    CONTROL_TOKENS = ("--control-bg", "--control-ink", "--control-border",
                      "--control-placeholder", "--control-disabled-bg",
                      "--control-disabled-ink")

    @classmethod
    def setUpClass(cls):
        cls.css = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
        cls.sun = cls.block(r'\[data-theme="sun"\]')
        cls.night = cls.block(r'\[data-theme="night"\]')

    @classmethod
    def block(cls, selector):
        match = re.search(selector + r"\s*\{([^}]*)\}", cls.css)
        if match is None:
            raise AssertionError("样式表缺少 %s 块" % selector)
        return match.group(1)

    def rule(self, selector):
        match = re.search(selector + r"\s*\{([^}]*)\}", self.css)
        self.assertIsNotNone(match, "样式表缺少规则：%s" % selector)
        return match.group(1)

    def token(self, block, name):
        match = re.search(re.escape(name) + r"\s*:\s*([^;]+);", block)
        return match.group(1).strip() if match else None

    def test_color_scheme_is_declared_for_both_themes(self):
        self.assertIn("color-scheme: dark", self.night)
        self.assertIn("color-scheme: light", self.sun)

    def test_control_tokens_exist_in_both_themes_and_differ(self):
        for name in self.CONTROL_TOKENS:
            with self.subTest(token=name):
                sun = self.token(self.sun, name)
                night = self.token(self.night, name)
                self.assertTrue(sun, "Sun Pop 缺少 %s" % name)
                self.assertTrue(night, "Night Pop 缺少 %s" % name)
                self.assertNotEqual(sun, night, "%s 必须随主题变化" % name)

    def test_night_text_on_vivid_blocks_stays_dark(self):
        ink = self.token(self.night, "--ink")
        self.assertNotEqual(self.token(self.night, "--on-vivid"), ink)
        self.assertNotEqual(self.token(self.night, "--on-strong"), ink)

    def test_form_controls_use_control_tokens(self):
        body = self.rule(r"input,\s*select,\s*textarea")
        self.assertIn("color: var(--control-ink)", body)
        self.assertIn("background-color: var(--control-bg)", body)
        self.assertIn("border: 2px solid var(--control-border)", body)

    def test_option_elements_are_explicitly_themed(self):
        body = self.rule(r"select option,\s*select optgroup")
        self.assertIn("color: var(--control-ink)", body)
        self.assertIn("background-color: var(--control-bg)", body)

    def test_placeholder_and_disabled_controls_are_themed(self):
        placeholder = self.rule(r"input::placeholder,\s*textarea::placeholder")
        self.assertIn("color: var(--control-placeholder)", placeholder)
        disabled = self.rule(r"input:disabled,\s*select:disabled,\s*textarea:disabled")
        self.assertIn("color: var(--control-disabled-ink)", disabled)
        self.assertIn("background-color: var(--control-disabled-bg)", disabled)

    def test_disabled_buttons_are_themed(self):
        body = self.rule(r"\.btn:disabled,\s*\.btn:disabled:hover,\s*\.btn:disabled:active")
        self.assertIn("color: var(--control-disabled-ink)", body)
        self.assertIn("background: var(--control-disabled-bg)", body)
        self.assertIn("cursor: not-allowed", body)

    def test_table_headers_are_themed(self):
        body = self.rule(r"\.shortcut-table thead th")
        self.assertIn("color: var(--table-head-ink)", body)
        self.assertIn("background: var(--table-head-bg)", body)
        self.assertNotEqual(self.token(self.sun, "--table-head-bg"),
                            self.token(self.night, "--table-head-bg"))

    def test_modal_background_and_backdrop_are_themed(self):
        panel = self.rule(r"\.modal-panel")
        self.assertIn("background: var(--card)", panel)
        self.assertIn("overflow-y: auto", panel)
        self.assertIn("background: var(--modal-backdrop)", self.rule(r"\.modal-backdrop"))
        self.assertIn("display: none", self.rule(r"\.modal\[hidden\]"))

    def test_scrollbars_are_themed(self):
        self.assertIn("scrollbar-color: var(--scroll-thumb) var(--scroll-track)", self.css)
        self.assertIn("background: var(--scroll-thumb)", self.rule(r"::-webkit-scrollbar-thumb"))
        self.assertIn("background: var(--scroll-track)", self.rule(r"::-webkit-scrollbar-track"))
        self.assertNotEqual(self.token(self.sun, "--scroll-track"),
                            self.token(self.night, "--scroll-track"))

    def test_svg_timeline_text_uses_contrast_tokens(self):
        for name in ("rm-head-label", "rm-head-span", "rm-head-focus"):
            with self.subTest(cls=name):
                self.assertIn("fill: var(--on-vivid)", self.rule(r"\.%s" % name))
        self.assertIn("fill: var(--muted)", self.rule(r"\.rm-month-text"))
        self.assertIn("fill: var(--ink)", self.rule(r"\.rm-row-text"))

    def test_24h_badge_is_styled(self):
        body = self.rule(r"\.badge-soon")
        self.assertIn("color: var(--on-vivid)", body)
        self.assertIn("display: none", self.rule(r"\.badge-soon\[hidden\]"))


class TestSnapshotExport(unittest.TestCase):
    """静态托管快照：公开数据齐全、绝不夹带私人规划、源全挂时不覆盖好数据。"""

    def setUp(self):
        self.now = sat_ts(week_offset=10, hour=8)
        self.fetcher = lambda url: json.dumps(cf_payload(self.now))

    def test_snapshot_carries_catalog_live_and_roadmap(self):
        snapshot = export_snapshot.build_snapshot(fetcher=self.fetcher, now_ts=self.now)

        self.assertEqual(snapshot["version"], export_snapshot.SNAPSHOT_VERSION)
        self.assertEqual(snapshot["generated_at"], self.now)
        self.assertEqual(len(snapshot["catalog"]["entries"]), len(catalog.CATALOG))
        self.assertEqual(snapshot["catalog"]["conflict_window"], radar.CONFLICT_LABEL)
        self.assertEqual([track["key"] for track in snapshot["roadmap"]["tracks"]],
                         ["research", "industry", "baoyan"])
        self.assertEqual(snapshot["meta"]["statuses"], planner.STATUSES)
        self.assertEqual(snapshot["meta"]["target_years"], planner.TARGET_YEARS)
        self.assertEqual([item["external_id"] for item in snapshot["live"]["upcoming"]],
                         ["200", "201"])
        self.assertTrue(snapshot["live"]["sources"][0]["ok"])
        self.assertFalse(snapshot["live"]["cached"])

    def test_snapshot_never_carries_private_planning_data(self):
        snapshot = export_snapshot.build_snapshot(fetcher=self.fetcher, now_ts=self.now)

        self.assertEqual(set(snapshot),
                         {"version", "generated_at", "catalog", "live", "roadmap", "meta"})
        for forbidden in ("plans", "custom", "teammates", "sources_db"):
            self.assertNotIn(forbidden, snapshot)
        for track in snapshot["roadmap"]["tracks"]:
            for year in track["years"]:
                for node in year["nodes"]:
                    self.assertEqual(node["plan_payload"]["deadline"], "")

    def test_snapshot_does_not_touch_the_personal_database(self):
        with mock.patch.object(planner, "Database",
                               side_effect=AssertionError("快照不得读取个人数据库")):
            snapshot = export_snapshot.build_snapshot(fetcher=self.fetcher, now_ts=self.now)
        self.assertTrue(snapshot["catalog"]["entries"])

    def test_source_failure_is_recorded_without_fabricating_data(self):
        def boom(url):
            raise urllib.error.URLError("offline")

        snapshot = export_snapshot.build_snapshot(fetcher=boom, now_ts=self.now)
        self.assertEqual(snapshot["live"]["upcoming"], [])
        self.assertEqual(snapshot["live"]["recent"], [])
        self.assertEqual(len(snapshot["live"]["errors"]), 1)
        self.assertIn("网络不可达", snapshot["live"]["errors"][0])

    def test_write_snapshot_round_trip(self):
        snapshot = export_snapshot.build_snapshot(fetcher=self.fetcher, now_ts=self.now)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "data" / "snapshot.json"
            export_snapshot.write_snapshot(target, snapshot)
            self.assertTrue(target.is_file())
            raw = target.read_text(encoding="utf-8")
            self.assertIn("挑战杯", raw)
            self.assertEqual(json.loads(raw)["catalog"]["entries"], snapshot["catalog"]["entries"])

    def test_default_output_is_the_static_data_snapshot(self):
        self.assertEqual(export_snapshot.DEFAULT_OUTPUT,
                         ROOT / "static" / "data" / "snapshot.json")

    def test_main_writes_the_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "snapshot.json"
            code = export_snapshot.main(["--output", str(target), "--quiet"],
                                        fetcher=self.fetcher, now_ts=self.now)
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(target.read_text(encoding="utf-8"))["catalog"]["entries"])

    def test_main_keeps_the_previous_snapshot_when_every_source_fails(self):
        def boom(url):
            raise urllib.error.URLError("offline")

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "snapshot.json"
            target.write_text("{}", encoding="utf-8")
            code = export_snapshot.main(["--output", str(target), "--quiet"],
                                        fetcher=boom, now_ts=self.now)
            self.assertEqual(code, 1)
            self.assertEqual(target.read_text(encoding="utf-8"), "{}")


class TestFavicon(unittest.TestCase):
    """珊瑚朱红奖杯专属内联 SVG Favicon。"""

    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        match = re.search(r'<link rel="icon"[^>]*href="([^"]+)"', cls.html)
        if match is None:
            raise AssertionError("index.html 缺少 <link rel=\"icon\">")
        cls.href = match.group(1)
        cls.svg = urllib.parse.unquote(cls.href)

    def test_favicon_is_an_inline_svg_data_uri(self):
        self.assertTrue(self.href.startswith("data:image/svg+xml"))
        self.assertIn("<svg", self.svg)
        self.assertIn("</svg>", self.svg)
        self.assertNotIn("http://", self.href, "命名空间 URI 必须编码，不能出现在 HTML 里")

    def test_favicon_uses_coral_base_with_thick_ink_outline(self):
        upper = self.svg.upper()
        self.assertIn("#FF4D4F", upper)
        self.assertIn("#17130F", upper)
        self.assertRegex(self.svg, r"rx=['\"]\d+['\"]")
        self.assertRegex(self.svg, r"stroke-width=['\"]2['\"]")

    def test_favicon_carries_a_lemon_trophy_symbol(self):
        self.assertIn("#FFE14D", self.svg.upper())
        self.assertGreaterEqual(self.svg.count("<path"), 3)

    def test_brand_mark_shows_the_same_icon(self):
        self.assertIn('class="brand-icon"', self.html)
        self.assertIn("#FF4D4F", self.html)


class TestTeammatePoster(unittest.TestCase):
    """波普「竞赛找队友海报」PNG 导出契约。"""

    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        cls.js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        cls.html_ids = set(re.findall(r'id="([^"]+)"', cls.html))

    def test_poster_modal_exists(self):
        required = {"poster-modal", "poster-backdrop", "btn-poster-close", "poster-form",
                    "poster-contest", "poster-gap", "poster-contact", "poster-note",
                    "poster-canvas"}
        self.assertEqual(required - self.html_ids, set())

    def test_canvas_is_1080x1350(self):
        self.assertRegex(self.html,
                         r'<canvas id="poster-canvas"[^>]*width="1080"[^>]*height="1350"')

    def test_form_never_presets_personal_information(self):
        for field in ("poster-gap", "poster-contact", "poster-note"):
            match = re.search(r'<input id="%s"[^>]*>' % field, self.html)
            self.assertIsNotNone(match, field)
            self.assertNotIn("value=", match.group(0))
        self.assertIn("微信 / QQ", self.html)

    def test_js_renders_and_downloads_a_png(self):
        for token in ('getContext("2d")', "toBlob", "POSTER_WIDTH = 1080",
                      "POSTER_HEIGHT = 1350", "找队友", "downloadBlob", "drawPoster"):
            self.assertIn(token, self.js)

    def test_matrix_and_plan_cards_both_offer_the_button(self):
        self.assertIn('text: "生成找队友卡"', self.js)
        self.assertIn("posterButton(entry.name)", self.js)
        self.assertIn("posterButton(plan.title)", self.js)

    def test_escape_closes_the_poster_modal(self):
        self.assertIn("closePoster()", self.js)


class TestStaticSnapshotFallback(unittest.TestCase):
    """纯静态托管降级契约：优先 /api，失败后读 ./data/snapshot.json。"""

    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        cls.js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")

    def test_api_is_probed_first_then_snapshot(self):
        self.assertIn('api("GET", "/api/health")', self.js)
        self.assertIn('SNAPSHOT_URL = "./data/snapshot.json"', self.js)
        self.assertIn('state.mode = mode;', self.js)

    def test_personal_planning_degrades_to_local_storage(self):
        self.assertIn("contest-radar-plans", self.js)
        self.assertIn("contest-radar-custom", self.js)
        self.assertIn("window.localStorage", self.js)

    def test_markdown_export_works_without_the_api(self):
        self.assertIn("function buildMarkdown", self.js)
        self.assertIn("new Blob(", self.js)

    def test_relative_asset_fallbacks_exist(self):
        self.assertIn('href="./style.css"', self.html)
        self.assertIn('src="./app.js"', self.html)
        self.assertIn("__contestRadarBooted", self.js)


class TestSnapshotWorkflow(unittest.TestCase):
    """GitHub Actions 每 6 小时自动刷新快照。"""

    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW_PATH.read_text(encoding="utf-8")

    def test_workflow_file_exists(self):
        self.assertTrue(WORKFLOW_PATH.is_file())

    def test_runs_every_six_hours(self):
        self.assertIn("schedule:", self.text)
        self.assertRegex(self.text, r"""cron:\s*["']0 \*/6 \* \* \*["']""")
        self.assertIn("workflow_dispatch", self.text)

    def test_exports_and_commits_the_snapshot(self):
        self.assertIn("actions/checkout", self.text)
        self.assertIn("scripts/export_snapshot.py", self.text)
        self.assertIn("static/data/snapshot.json", self.text)
        self.assertIn("git commit", self.text)
        self.assertIn("git push", self.text)

    def test_workflow_has_write_permission(self):
        self.assertIn("contents: write", self.text)


class TestHelpAndFeedbackModal(unittest.TestCase):
    """顶栏「? 说明 & 反馈」弹窗与反馈入口契约：实时模式与静态快照模式通用。"""

    ISSUES_URL = "https://github.com/2687386380-afk/contest-radar/issues"
    EMAIL = "2687386380@qq.com"
    HOME_URL = "https://zhuoyixie.com"

    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        cls.js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        cls.css = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
        cls.html_ids = set(re.findall(r'id="([^"]+)"', cls.html))

    def test_topbar_button_is_lightweight_and_labelled(self):
        topbar = re.search(r'<header class="topbar">(.*?)</header>', self.html, re.S)
        self.assertIsNotNone(topbar, "缺少顶栏")
        self.assertRegex(topbar.group(1),
                         r'<button id="btn-help" class="btn btn-ghost" type="button">\? 说明 &amp; 反馈</button>')

    def test_modal_shell_is_a_hidden_dialog(self):
        self.assertEqual({"help-modal", "help-backdrop", "btn-close-help", "help-body",
                          "help-title"} - self.html_ids, set())
        self.assertRegex(self.html,
                         r'<div id="help-modal" class="modal" role="dialog" aria-modal="true"\s+'
                         r'aria-labelledby="help-title" hidden>')
        self.assertIn('<div id="help-backdrop" class="modal-backdrop"></div>', self.html)

    def test_escape_and_backdrop_close_it(self):
        self.assertIn("function openHelp", self.js)
        self.assertIn("function closeHelp", self.js)
        self.assertIn('$("btn-help").addEventListener("click", openHelp);', self.js)
        self.assertIn('$("btn-close-help").addEventListener("click", closeHelp);', self.js)
        self.assertIn('$("help-backdrop").addEventListener("click", closeHelp);', self.js)
        self.assertIn("if (!closeHelp() && !closeShortcuts() && !closePoster())", self.js)

    def test_body_is_built_with_dom_apis_only(self):
        self.assertIn("function renderHelpBody", self.js)
        self.assertIn('$("help-body")', self.js)
        self.assertIn("initHelp();", self.js)
        for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            with self.subTest(token=forbidden):
                self.assertNotIn(forbidden, self.js)

    def test_three_sections_are_present(self):
        for token in ("30 秒上手", "开源与定位", "反馈与探讨"):
            with self.subTest(token=token):
                self.assertIn(token, self.js)

    def test_quick_start_copy(self):
        for token in ("Codeforces", "周六 10:00–18:00", "23 项", "四年三轨",
                      "1080×1350", "找队友海报", "每 6 小时"):
            with self.subTest(token=token):
                self.assertIn(token, self.js)

    def test_open_source_positioning(self):
        for token in ("Zhuoyi Xie", "多 Agent", "实测核验", "绝不编造未公布的 DDL"):
            with self.subTest(token=token):
                self.assertIn(token, self.js)

    def test_feedback_channels_are_linked(self):
        self.assertIn(self.ISSUES_URL, self.js)
        self.assertIn("mailto:" + self.EMAIL, self.js)
        self.assertIn(self.HOME_URL, self.js)
        self.assertIn("externalLink(", self.js)
        self.assertIn('rel: "noopener noreferrer"', self.js)

    def test_email_is_shown_with_a_copy_button(self):
        self.assertIn("function copyText", self.js)
        self.assertIn("navigator.clipboard", self.js)
        self.assertIn('document.execCommand("copy")', self.js)
        self.assertIn("复制邮箱", self.js)
        self.assertIn("onclick: copyEmail", self.js)

    def test_modal_never_touches_the_api_or_the_snapshot(self):
        block = self.js[self.js.index("function renderHelpBody"):self.js.index("function openHelp")]
        for forbidden in ("api(", "fetch(", "isStatic()", "snapshot"):
            with self.subTest(token=forbidden):
                self.assertNotIn(forbidden, block)

    def test_modal_styles_are_themed(self):
        for cls in ("help-body", "help-section", "help-steps", "help-text",
                    "help-contact", "help-contact-label"):
            with self.subTest(cls=cls):
                self.assertIn(".%s" % cls, self.css)
        self.assertNotIn("#", re.search(r"\.help-body\s*\{([^}]*)\}", self.css).group(1),
                         "弹窗样式必须走主题 token，不得写死颜色")


class TestReadmeFeedbackGuide(unittest.TestCase):
    """README 顶部的在线访问 / 本地运行与反馈渠道指引。"""

    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_channels_are_listed(self):
        self.assertIn("在线访问", self.text)
        self.assertIn("本地运行", self.text)
        self.assertIn("https://github.com/2687386380-afk/contest-radar/issues", self.text)
        self.assertIn("2687386380@qq.com", self.text)

    def test_guide_sits_above_the_start_section(self):
        head, _, _ = self.text.partition("## 启动")
        self.assertIn("反馈渠道", head)
        self.assertIn("? 说明 & 反馈", head)


if __name__ == "__main__":
    unittest.main()
