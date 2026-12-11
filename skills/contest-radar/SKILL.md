---
name: contest-radar
description: 帮中国高校计算机本科生查近期真实 Codeforces 赛程、核对个人课表冲突，并按保研 / 美研科研 / 大厂就业三条路线推荐高含金量竞赛。零 API Key、零安装，直接拉取公开 JSON 快照即可。用户问「最近有什么算法比赛」「这场和我的课冲突吗」「大一该打什么竞赛」「保研 / 美研 / 大厂认可哪些比赛」时使用。
compatibility: 需要联网（curl 或任意 HTTP 客户端）；无需 API Key、无需安装依赖，纯标准库即可解析。
metadata:
  version: "1.0"
  snapshot: https://2687386380-afk.github.io/contest-radar/data/snapshot.json
---

# Contest Radar（竞赛雷达）

零配置调用一份公开数据快照，回答三类问题：近期真实算法赛程、个人课表冲突核对、三条目标路线（保研 / 美研科研 / 大厂就业）的高含金量竞赛推荐。

## 什么时候用

- 查近期真实 Codeforces 赛程（开赛时间、时长、链接）。
- 核对某场比赛与用户自己的课表 / 不可用时段是否冲突。
- 按保研 / 美研科研 / 大厂就业三条路线推荐值得投入的竞赛。
- 查 23 项权威竞赛的官方入口、周期规律、难度与投入刻度。

不适用：需要具体报名截止日期（DDL）时。本项目只给官方入口与周期规律，绝不提供未公布的 DDL。

## 数据入口（零 API Key、零安装）

主入口（GitHub Pages 公开快照）：

```
https://2687386380-afk.github.io/contest-radar/data/snapshot.json
```

仓库内同一份文件（Pages 不可达时备用）：

```
https://github.com/2687386380-afk/contest-radar/blob/main/static/data/snapshot.json
```

```bash
curl -sS https://2687386380-afk.github.io/contest-radar/data/snapshot.json -o snapshot.json
```

```python
import json
import urllib.request

SNAPSHOT_URL = "https://2687386380-afk.github.io/contest-radar/data/snapshot.json"

with urllib.request.urlopen(SNAPSHOT_URL, timeout=20) as response:
    snap = json.load(response)
```

## 快照结构

| 字段 | 含义 |
| --- | --- |
| `version` / `generated_at` | 快照版本；生成时间（Unix 秒） |
| `live.upcoming[]` | 即将开始的比赛，已按 `start_ts` 升序 |
| `live.recent[]` | 近期已结束的比赛 |
| `live.undated[]` | 只有发布时间、没有开赛时间的条目（RSS），不得推断开赛时间 |
| `live.sources[]` / `live.errors[]` | 各数据源抓取状态与失败原因 |
| `catalog.entries[]` | 23 项权威图谱：`id` `name` `short_name` `category` `official_url` `notice_url` `cycle` `grades` `recognition` `directions` `verdict` `difficulty` `effort` `summary` |
| `catalog.categories` / `grades` / `recognition` / `verdicts` / `directions` / `conflict_window` | 筛选项与默认冲突时段说明 |
| `roadmap.tracks[]` | 三轨路线图：`research`（美研 / 读博科研）、`industry`（大厂 / 海外科技就业）、`baoyan`（国内顶尖保研），每轨 `years[]` → `nodes[]` |
| `meta.statuses` / `meta.target_years` | 规划看板的状态与目标年份枚举 |

赛程条目关键字段：`start_ts`（Unix 秒，源站原始时间戳）、`duration_s`、`start_local`（导出机器本地时间）、`start_weekday`、`end_local`、`duration_text`、`url`、`conflict`（按默认冲突时段算出的布尔值）、`conflict_window`。

## 工作流 A：查近期真实赛程

1. 拉快照，读 `live.upcoming`。
2. 只用 `start_ts` / `duration_s` 原始时间戳换算时间，不改写、不补全、不推断。
3. `countdown_s` / `countdown_text` 相对快照生成时间，会过期；回答前用 `start_ts` 与当前时间重新计算。
4. `live.undated` 一律标注「待确认」，不给开赛时间。
5. `live.errors` 非空时如实说明哪一源失败，不要拿旧数据顶替。

## 工作流 B：核对个人课表冲突

- 快照里的 `conflict` / `conflict_window` 是按默认「周六 10:00–18:00」在导出机器时区下算的，仅供参考。
- 用户给出自己的课表或不可用时段时，按用户时区自己重算，判定口径是半开区间 `[start, start+duration)`：

```python
from datetime import datetime, timedelta


def conflicts(start_ts, duration_s, busy):
    """busy: [(weekday, time_begin, time_end)]，weekday 取 0=周一 … 6=周日。"""
    if duration_s <= 0:
        return False
    start = datetime.fromtimestamp(start_ts)
    end = start + timedelta(seconds=duration_s)
    day = start.date()
    last_day = (end - timedelta(microseconds=1)).date()
    while day <= last_day:
        for weekday, begin, finish in busy:
            if day.weekday() != weekday:
                continue
            if start < datetime.combine(day, finish) and end > datetime.combine(day, begin):
                return True
        day += timedelta(days=1)
    return False
```

- 跨天比赛逐日判断；零时长不算冲突。

## 工作流 C：按三条路线推荐

- 路线到 `recognition` 的映射：保研 → `国内保研`；美研 / 科研 → `美研科研`；大厂 / 就业 → `大厂校招`（`硬核工程` 可作为加分项）。
- 可用过滤维度：`grades`（大一可冲 / 建议大二 / 建议大三大四）、`verdict`（强烈建议 / 限时参与 / 入门热身）、`difficulty` 与 `effort`（1—5 经验刻度，仅用于相对比较）、`directions`、`category`。
- 排序建议：先 `verdict` 为「强烈建议」，再按年级匹配度与投入产出排。
- 每条推荐都要带上 `official_url` 与 `cycle`（周期规律），并注明「实际报名与截止时间以官网当年通知为准」。
- `roadmap.tracks` 可给出学年节奏参考，但节点 `deadline` 恒为空，不要当成日期。

## 红线

1. **绝不编造未公布的 DDL**：图谱只有周期规律，路线图节点 `deadline` 恒为空；用户要具体日期时，只给官方入口让其自行核对。
2. **绝不编造赛程**：只用 `live.upcoming` / `live.recent` 的原始时间戳；`live.undated` 不给开赛时间。
3. **隐私隔离**：快照只含公开数据。用户的课表、规划、队友与联系方式只在当前会话内处理，不写入仓库、公网或任何第三方服务。
4. **零鉴权**：不请求任何需要 API Key 的接口（Kaggle 等），也不伪造来源。

## 输出建议

- 赛程表：标题 ｜ 开赛（用户本地时间 + 星期）｜ 时长 ｜ 链接 ｜ 是否与课表冲突。
- 推荐表：竞赛 ｜ 认可路径 ｜ 适用年级 ｜ 难度/投入 ｜ 务实评价 ｜ 官方入口 ｜ 周期规律。
- 结尾附上数据来源与快照生成时间。

## 自检

- 时间是否都来自 `start_ts` / `duration_s`？
- 是否把周期规律说成了具体日期？
- 每条推荐是否给了官方入口？
- 是否把用户私人数据写出了会话？
