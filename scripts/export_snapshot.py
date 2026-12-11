# -*- coding: utf-8 -*-
"""导出纯静态托管用的数据快照：static/data/snapshot.json 与 static/llms.txt。

快照只收录公开数据：Codeforces 实时赛程、权威图谱、四年三轨路线图。
个人规划看板、自定义赛事、自定义数据源一律不写入快照，
纯静态托管（GitHub Pages 等）下由前端降级到 localStorage 保存个人数据。

llms.txt 遵循 llmstxt.org 规范，与快照同批原子生成，供任何 AI Agent 零配置读取：
站点简介、快照 JSON 入口、Agent Skill 入口、真实赛程摘要、权威图谱分类索引。
只使用快照里的真实数据，绝不写入未公布的报名截止日期，也不夹带任何私人规划数据。

用法：python scripts/export_snapshot.py [--output 路径] [--llms-output 路径] [--quiet]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import catalog  # noqa: E402
import planner  # noqa: E402
import radar  # noqa: E402
import roadmap  # noqa: E402

SNAPSHOT_VERSION = 1
DEFAULT_OUTPUT = ROOT / "static" / "data" / "snapshot.json"
DEFAULT_LLMS_OUTPUT = ROOT / "static" / "llms.txt"

SITE_URL = "https://2687386380-afk.github.io/contest-radar/"
SNAPSHOT_URL = SITE_URL + "data/snapshot.json"
REPO_URL = "https://github.com/2687386380-afk/contest-radar"
SKILL_URL = REPO_URL + "/blob/main/skills/contest-radar/SKILL.md"
AUDIT_DOC_URL = REPO_URL + "/blob/main/docs/COMPETITIVE_AUDIT.md"

# llms.txt 只做摘要，赛程过多时截断并指回快照，保证 Agent 一次就能读完
UPCOMING_LIMIT = 10


def build_snapshot(fetcher=None, now_ts=None, sources=None):
    """构建快照字典。fetcher / now_ts 仅供测试注入，线上走真实抓取。"""
    now_ts = int(datetime.now().timestamp()) if now_ts is None else int(now_ts)
    live = radar.fetch_live(
        radar.BUILTIN_SOURCES if sources is None else sources,
        fetcher=fetcher,
        now_ts=now_ts,
    )
    live["cached"] = False
    return {
        "version": SNAPSHOT_VERSION,
        "generated_at": now_ts,
        "catalog": {
            "categories": catalog.CATEGORIES,
            "grades": catalog.GRADES,
            "recognition": catalog.RECOGNITION,
            "verdicts": catalog.VERDICTS,
            "directions": catalog.DIRECTIONS,
            "conflict_window": radar.CONFLICT_LABEL,
            "entries": catalog.filter_catalog(),
        },
        "live": live,
        "roadmap": roadmap.build_roadmap(),
        "meta": {
            "statuses": planner.STATUSES,
            "target_years": planner.TARGET_YEARS,
        },
    }


def _live_has_items(live):
    return bool(live["upcoming"] or live["recent"] or live["undated"])


def _atomic_write_text(path, text):
    """先写同目录临时文件再原子替换，避免中断时留下半截文件。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, target)
    return target


def write_snapshot(path, snapshot):
    target = _atomic_write_text(
        path, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    return target


def resolve_llms_path(snapshot_path):
    """llms.txt 与快照配套：快照在 data/ 下时落到它的上一级，否则与快照同级。"""
    parent = Path(snapshot_path).parent
    if parent.name == "data":
        return parent.parent / "llms.txt"
    return parent / "llms.txt"


def _md_text(value):
    """压掉换行并转义会截断 Markdown 链接文本的字符。"""
    text = " ".join(str(value).split())
    for char in ("\\", "[", "]"):
        text = text.replace(char, "\\" + char)
    return text


def _md_link(label, url):
    target = str(url or "").strip()
    if not target.startswith(("http://", "https://")) or ")" in target or " " in target:
        return _md_text(label)
    return "[%s](%s)" % (_md_text(label), target)


def _item_line(label, url, detail):
    return "- %s: %s" % (_md_link(label, url), detail)


def _contest_detail(item):
    return "%s（%s，本地时间）开赛，时长 %s，Unix 起点 %s；与默认冲突时段「%s」%s" % (
        item["start_local"], item["start_weekday"], item["duration_text"],
        item["start_ts"], item.get("conflict_window", ""),
        "冲突" if item.get("conflict") else "不冲突")


def _entry_detail(entry):
    return "认可路径「%s」；适用年级「%s」；难度 %d/5、投入 %d/5；务实评价「%s」。周期规律：%s" % (
        " / ".join(entry.get("recognition", [])),
        " / ".join(entry.get("grades", [])),
        entry["difficulty"], entry["effort"], entry["verdict"], entry["cycle"])


def build_llms_txt(snapshot):
    """按 llmstxt.org 规范生成站点导读：H1 + 引用块摘要 + 若干 H2 链接分区。"""
    live = snapshot["live"]
    catalog_block = snapshot["catalog"]
    entries = catalog_block["entries"]
    generated = datetime.fromtimestamp(int(snapshot["generated_at"])).strftime(
        "%Y-%m-%d %H:%M")

    lines = [
        "# Contest Radar",
        "",
        "> 面向中国高校计算机本科生的竞赛情报与规划站：真实 Codeforces 赛程 + %d 项高含金量竞赛权威图谱"
        " + 四年三轨（美研科研 / 大厂就业 / 国内保研）路线图。只给可核验的官方入口与周期规律，"
        "绝不编造未公布的报名截止日期。" % len(entries),
        "",
        "本文件由 `scripts/export_snapshot.py` 在导出数据快照时同步生成（快照生成时间：%s，本地时间）。"
        "内容全部来自公开数据：Codeforces 公开 API 实时赛程、%d 项权威图谱、四年三轨路线图；"
        "个人规划看板、自定义赛事与自定义数据源一律不写入本文件。" % (generated, len(entries)),
        "",
        "图谱与路线图只提供官方入口与月份级周期规律，年度赛事的实际报名与截止时间一律以官网当年通知为准；"
        "本文件不包含任何具体报名截止日期。",
        "",
        "## 机器可读入口",
        "",
        "- [数据快照 snapshot.json](%s): 零 API Key 的公开 JSON 快照，含 `live.upcoming` 真实赛程、"
        "`catalog.entries` 权威图谱、`roadmap.tracks` 四年三轨路线图；`generated_at` 为快照生成时间戳"
        % SNAPSHOT_URL,
        "- [Agent Skill 入口 SKILL.md](%s): 遵循 agentskills 规范的 `contest-radar` 技能说明，"
        "任何 Coding Agent 零配置加载后即可调用本数据" % SKILL_URL,
        "- [站点首页](%s): 人用的浏览器界面（四年路线图 / 实时算法赛程 / 高含金量矩阵 / "
        "我的参赛规划 / 自定义赛事）" % SITE_URL,
        "",
        "## 即将开始的真实赛程",
        "",
        "开赛时间全部来自源站原始时间戳（`start_ts` 为 Unix 秒，`start_local` 按导出机器本地时区渲染），"
        "未做任何推断或补全。",
        "",
    ]

    upcoming = live.get("upcoming", [])
    if upcoming:
        for item in upcoming[:UPCOMING_LIMIT]:
            lines.append(_item_line(item["title"], item.get("url"), _contest_detail(item)))
        if len(upcoming) > UPCOMING_LIMIT:
            lines.append("")
            lines.append("（共 %d 场即将开始，此处列出前 %d 场；完整列表见快照 `live.upcoming`。）"
                         % (len(upcoming), UPCOMING_LIMIT))
    else:
        lines.append("当前快照没有即将开始的比赛；请以快照 `live.upcoming` 为准。")

    undated = live.get("undated", [])
    if undated:
        lines.append("")
        lines.append("另有 %d 条待确认条目（RSS 只提供发布时间，没有开赛时间），不参与排期，"
                     "明细见快照 `live.undated`。" % len(undated))

    errors = live.get("errors") or []
    if errors:
        lines.append("")
        lines.append("本次抓取存在失败的数据源：%s。其余数据照常展示，未用旧数据顶替。"
                     % "；".join(errors))

    for category in catalog_block["categories"]:
        bucket = [entry for entry in entries if entry["category"] == category["key"]]
        if not bucket:
            continue
        lines.extend([
            "",
            "## 权威竞赛图谱：%s（%d 项）" % (category["name"], len(bucket)),
            "",
            "分类说明：%s。" % category["desc"],
            "",
        ])
        for entry in bucket:
            lines.append(_item_line(entry["name"], entry.get("official_url"),
                                    _entry_detail(entry)))

    lines.extend([
        "",
        "## Optional",
        "",
        "- [README](%s#readme): 项目说明、本地运行、HTTP API 与测试覆盖" % REPO_URL,
        "- [竞品对标与痛点审计](%s): 与 CLIST.by、Codeforces 官网赛程等对标结论" % AUDIT_DOC_URL,
    ])
    return "\n".join(lines) + "\n"


def write_llms(path, snapshot):
    return _atomic_write_text(path, build_llms_txt(snapshot))


def build_parser():
    parser = argparse.ArgumentParser(description="导出纯静态托管用的数据快照与 llms.txt")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="快照输出路径")
    parser.add_argument("--llms-output", default=None,
                        help="llms.txt 输出路径（默认与快照配套）")
    parser.add_argument("--quiet", action="store_true", help="不打印统计信息")
    return parser


def main(argv=None, fetcher=None, now_ts=None):
    args = build_parser().parse_args(argv)
    snapshot = build_snapshot(fetcher=fetcher, now_ts=now_ts)
    live = snapshot["live"]
    if live["errors"] and not _live_has_items(live):
        # 源全挂时不覆盖上一份可用快照，避免把空数据推上公网
        if not args.quiet:
            print("所有数据源都失败，保留上一份快照：%s" % "；".join(live["errors"]))
        return 1
    target = write_snapshot(args.output, snapshot)
    llms_target = write_llms(
        args.llms_output or resolve_llms_path(args.output), snapshot)
    if not args.quiet:
        print("快照已写入 %s（即将开始 %d 场 / 近期结束 %d 场 / 图谱 %d 项）" % (
            target, len(live["upcoming"]), len(live["recent"]),
            len(snapshot["catalog"]["entries"])))
        print("llms.txt 已写入 %s" % llms_target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
