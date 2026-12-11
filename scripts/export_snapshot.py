# -*- coding: utf-8 -*-
"""导出纯静态托管用的数据快照：static/data/snapshot.json。

快照只收录公开数据：Codeforces 实时赛程、权威图谱、四年三轨路线图。
个人规划看板、自定义赛事、自定义数据源一律不写入快照，
纯静态托管（GitHub Pages 等）下由前端降级到 localStorage 保存个人数据。

用法：python scripts/export_snapshot.py [--output 路径] [--quiet]
"""

from __future__ import annotations

import argparse
import json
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


def write_snapshot(path, snapshot):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    return target


def build_parser():
    parser = argparse.ArgumentParser(description="导出纯静态托管用的数据快照")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="快照输出路径")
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
    if not args.quiet:
        print("快照已写入 %s（即将开始 %d 场 / 近期结束 %d 场 / 图谱 %d 项）" % (
            target, len(live["upcoming"]), len(live["recent"]),
            len(snapshot["catalog"]["entries"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
