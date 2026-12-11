<div align="center">

# 🏆 Contest Radar

**计算机本科生高含金量竞赛情报与规划站**

**在线访问 → <https://2687386380-afk.github.io/contest-radar/>**

[![在线访问](https://img.shields.io/badge/在线访问-GitHub%20Pages-FF4D4F?style=for-the-badge)](https://2687386380-afk.github.io/contest-radar/)
[![后端](https://img.shields.io/badge/后端-Python%20标准库-2EC4F1?style=for-the-badge)](https://2687386380-afk.github.io/contest-radar/)
[![前端](https://img.shields.io/badge/前端-零%20CDN%20纯静态-FFD23F?style=for-the-badge)](https://2687386380-afk.github.io/contest-radar/)
[![测试](https://img.shields.io/badge/测试-213%20项全绿-8AE234?style=for-the-badge)](https://2687386380-afk.github.io/contest-radar/)

面向中国顶尖高校计算机方向大一本科生的竞赛情报与规划工具。一站式筛掉水赛，
把精力留给真正被大厂校招、美研科研、国内保研、硬核工程认可的比赛。

</div>

## 30 秒上手（2 步本地运行）

```bash
python server.py          # 1. 起服务（纯标准库，无需 pip / npm / API Key）
```

然后打开 <http://127.0.0.1:8099> —— 2. 完事。

不想一直开着本地服务？直接用上面的公网地址，赛程快照由 GitHub Actions 每 6 小时自动刷新。

## 竞品差异对比

| 能力 | Contest Radar | CLIST.by | Codeforces 官网赛程 | 高校竞赛汇总帖 |
| --- | --- | --- | --- | --- |
| 赛程来源 | Codeforces 公开 API + 自定义公开 RSS | 139+ 平台聚合 | 官方赛程表 | 群公告 / 公众号 |
| 中文界面 | ✅ | ❌ | ❌ | ✅ |
| 免登录可用 | ✅ | 部分功能需登录 | ✅ | ✅ |
| 单场赛程导出 `.ics` 日历 | ✅ | 未核验 | ❌ | ❌ |
| 个人不可用时段冲突预警 | ✅ 可自定义星期与小时 | ❌ | ❌ | ❌ |
| 含金量判断（保研 / 校招 / 科研） | ✅ 23 项权威图谱 | ❌ | ❌ | ❌ |
| 大学四年规划层 | ✅ 三轨路线图 | ❌ | ❌ | ❌ |
| 不虚构未公布 DDL | ✅ 只给官方入口与周期规律 | — | — | ❌ |
| 部署成本 | 纯标准库 + GitHub Pages 零成本 | 需自建服务 | — | — |

完整对标与真实痛点出处见 [`docs/COMPETITIVE_AUDIT.md`](docs/COMPETITIVE_AUDIT.md)。

## 在线访问 / 本地运行与反馈渠道

- **在线访问**：<https://2687386380-afk.github.io/contest-radar/>（GitHub Pages 静态版，仓库 `2687386380-afk/contest-radar`，
  入口页为 [`static/index.html`](static/index.html)），赛程快照由 GitHub Actions 每 6 小时自动更新。
- **本地运行**：`python server.py`，然后访问 <http://127.0.0.1:8099>（参数说明见下文「启动」）。
- **反馈渠道**：GitHub Issues <https://github.com/2687386380-afk/contest-radar/issues>；邮箱 `2687386380@qq.com`。
- 站内顶栏的 **「? 说明 & 反馈」** 按钮可随时打开使用说明、反馈入口，并一键复制邮箱。

## 本次新增：两项克制但高价值的修复

### ① 单场赛程一键导出 `.ics`（RFC 5545）

「实时算法赛程」里每场**即将开始**的比赛卡片上都有 **「加入日历 (.ics)」** 按钮：

- 纯前端生成合法 `.ics`（`BEGIN:VCALENDAR` / `VERSION:2.0` / `PRODID` / `UID` / `DTSTAMP` / `DTSTART` / `DTEND` / `SUMMARY` / `DESCRIPTION` / `URL`），双击即可导入苹果日历、Windows 日历、Google 日历。
- 时间一律写 **UTC（结尾 `Z`）**，不依赖客户端时区；超过 75 字节的逻辑行按规范折叠，不切断 UTF-8 多字节序列。
- 只使用源站原始的 `startTimeSeconds` / `durationSeconds`，**绝不虚构未公布的 DDL**；没有明确起止时间的条目（RSS 待确认条目）不会出现导出按钮。

### ② 可自定义「个人不可用冲突时段」

「实时算法赛程」顶部新增「我的不可用时段（冲突预警）」：

- 默认仍是 **周六 10:00–18:00**（托福课），但星期可多选、起止小时可改，实时重算所有赛程的冲突预警徽章。
- 设置保存在本机浏览器 `localStorage`，不上传任何服务器；实时模式与 GitHub Pages 静态快照模式都能用。
- 判定口径与服务端 `radar.saturday_conflict` 完全一致（半开区间、跨天逐日判断），测试里用同一批时间戳做 JS ↔ Python 交叉校验。

## 启动

```bash
python server.py
```

然后访问 <http://127.0.0.1:8099>。

可选参数：

```bash
python server.py --host 127.0.0.1 --port 8099 --db ./data/contest_radar.db --refresh-hours 6
```

SQLite 文件默认落在 `./data/contest_radar.db`，首次启动自动创建；也可通过环境变量 `CONTEST_RADAR_DB` 指定。

`--refresh-hours` 控制后台自动同步线程：默认每 6 小时自动同步一次 Codeforces 与所有已启用的 RSS 源，设为 `0` 即关闭。顶栏会显示「上次同步时间 + 下次自动同步倒计时」。

## 五个标签页

1. **四年路线图** —— 三轨目标（美研/读博科研轨、大厂/海外科技就业轨、国内顶尖保研轨）一键切换，SVG 时间轴铺开 2026—2030 四个学年，标出每年常规赛期窗口与避坑提醒区（期末考试周 / 托福备考 / 大创中期节点），每个推荐节点都能一键写入规划看板。
2. **实时算法赛程** —— 一键刷新 Codeforces 公开 API，显示开赛本地时间、时长、实时倒计时，自动标记与 **个人不可用时段**（默认周六 10:00–18:00，可自定义）的冲突；24 小时内开赛的比赛会带上「🔥 24h 内开赛」徽章；每场即将开始的比赛可一键导出 `.ics` 日历文件。底部可自行添加公开 RSS 源。
3. **高含金量矩阵** —— 23 项赛事的权威图谱，支持按大类、适用年级、认可路径、务实评价、难度上限、投入上限、关键词多维筛选。
4. **我的参赛规划** —— 本地 SQLite 持久化。记录状态（观望 / 组队中 / 备赛中 / 已报名 / 已完赛）、目标年份（2027/2028/2029）、队友、备注、手动录入的真实官方 DDL，一键导出 Notion Markdown 表格。
5. **自定义赛事** —— 把学院群新发的比赛、某届黑客松、Kaggle 某个具体赛题录进来统一管理，并可一键加入规划看板。

## 四年路线图的设计口径

- 学年按 **9 月—次年 8 月** 计（大一 2026–2027 … 大四 2029–2030），以本校校历为准。
- 每张节点卡片标注角色：**核心 / 加分 / 练手 / 主线**。科研、暑研、实习、申请等非竞赛节点同样可以加入规划，但它们才是主线。
- 赛季窗口只给**月份级周期规律**，一律带「以官网当年通知为准」；路线图里没有任何具体年份的精确日期，节点的 `deadline` 永远为空，需要你自己从官网复制。
- 科研轨的原则写在面板上：**竞赛是科研的加分项，不是科研的替代品**。
- 保研轨按奇偶年对表：大挑 2027 / 2029、小挑 2028，并标注全国赛落在下一学年。

## 数据来源与边界说明

### 实时赛程（真抓，不编造）

- 默认源：Codeforces 公开 API `https://codeforces.com/api/contest.list?gym=false`，免 API Key。
- 只使用源站返回的 `startTimeSeconds` / `durationSeconds` 原始时间戳，本项目不生成、不推断任何开赛或截止时间。
- 每个源独立抓取、独立报错：任一源失败只会在界面上给出该源的失败原因，其余源照常展示。
- **RSS 源只提供「发布时间」，不提供「开赛时间」**，因此 RSS 条目一律进入「待确认条目」，不参与倒计时与课程冲突判断。
- Kaggle 等平台的竞赛列表接口需要 API Key，本项目不预置任何需要鉴权的源；请通过「数据源管理」自行添加公开 RSS。

### 权威图谱（真实官网入口 + 客观周期规律）

收录范围：综合科创类、算法与编程类、AI 与数据科学类、系统底层与安全类、数理建模类，共 23 项，含大挑 / 小挑、中国国际大学生创新大赛、大创、ICPC、CCPC、CCF CSP、天梯赛、蓝桥杯、Kaggle、天池、DataFountain、NeurIPS / ICML / KDD Cup、系统能力大赛（操作系统 / 编译 / 数据库 / CPU 四赛道）、全国大学生信息安全竞赛、CUMCM、MCM/ICM、CMC。

边界约定：

- 每张卡片只给**可核验的官方入口**与**客观周期规律**（如「奇数年」「每年 9 月」）。
- **绝不写入未公布的具体报名截止日期**。年度周期赛事一律标注「常规周期（以官网当年通知为准）」，并给出官方通知入口。
- 「务实评价」是主观建议（强烈建议 / 限时参与 / 入门热身），不是官方结论。
- 难度与投入为 1—5 的经验刻度，用于相对比较，不代表官方评级。

### 用户数据

- 规划看板、自定义赛事、自定义数据源全部保存在本机 SQLite，不上传任何服务器。
- 「官方 DDL」字段必须由你从官网复制真实日期后手动填写，本项目不会自动填充。

## 找队友海报（PNG 一键导出）

「高含金量矩阵」和「我的参赛规划」的每张赛事卡片上都有 **「生成找队友卡」** 按钮：

- 点开后弹出轻量表单，只需填三样：**目标方向 / 分工缺口**（如「找算法 / 前端 / 论文队友」）、**联系方式占位符**（如「微信 / QQ」）、**期望年级或备注**。
- 海报由原生 `<canvas>` 在本机实时渲染成 **1080×1350 杂志风 PNG（温润米灰纸 + 陶土朱红标题块 + 石板蓝战术标尺）**，一键下载即可发年级群 / 课题组群。
- 全程不上传任何信息，也**不会预设任何虚假个人信息**——联系方式只放你自己填的占位符。

## 零成本公网部署（GitHub Pages + GitHub Actions）

不想一直开着本地服务时，可以把站点挂到 GitHub Pages，由 GitHub Actions 每 6 小时自动刷新数据，全程零成本：

1. **生成快照**（本地可先跑一次验证）：

   ```bash
   python scripts/export_snapshot.py            # 写入 static/data/snapshot.json
   python scripts/export_snapshot.py --quiet    # 只写文件，不打印统计
   ```

   快照只包含公开数据：Codeforces 实时赛程、23 项权威图谱、四年三轨路线图。
   **个人规划看板、自定义赛事、自定义数据源一律不进快照**；若所有数据源同时失败，脚本会保留上一份可用快照并以非零状态码退出。

2. **开启自动更新**：仓库已内置 `.github/workflows/update-contest-radar.yml`，推上 GitHub 后自动生效：
   - `schedule: 0 */6 * * *` 每 6 小时跑一次，也可手动 `workflow_dispatch` 触发；
   - 重新导出并提交 `static/data/snapshot.json` 与 `static/llms.txt`，没有变化就跳过提交。

3. **开启 GitHub Pages**：仓库 `Settings → Pages`，`Source` 选 `Deploy from a branch` + `main` 分支 `/ (root)`，
   访问 `https://<你的用户名>.github.io/<仓库名>/static/index.html` 即可。

4. **前端双模式自适应**：`static/app.js` 启动时先探测 `/api/health`：
   - 探测成功 → 走本地服务全功能模式（SQLite 规划看板、自定义赛事、自定义 RSS 源）；
   - 探测失败（纯静态托管）→ 无缝降级读 `./data/snapshot.json` 展示实时赛程、权威图谱、四年路线图与找队友海报，
     个人规划与自定义赛事改存浏览器 `localStorage`，Markdown 导出同样可用。

   页面同时保留 `/static/style.css`、`/static/app.js` 与 `./style.css`、`./app.js` 两套引用，
   本地服务与任意静态托管路径都能加载；`app.js` 带幂等启动守卫，重复加载也只会初始化一次。

## HTTP API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/sync` | 同步元数据：上次同步时间、下次自动同步时间戳、间隔与是否启用 |
| GET | `/api/catalog` | 图谱 + 筛选项；支持 `category` `grade` `recognition` `verdict` `q` `max_difficulty` `max_effort` |
| GET | `/api/roadmap` | 四年三轨路线图；`?track=research\|industry\|baoyan` 只返回一轨 |
| GET | `/api/live` | 实时赛程聚合；`?refresh=1` 跳过 5 分钟缓存 |
| GET / POST | `/api/plans` | 列出 / 新建规划 |
| PATCH / DELETE | `/api/plans/{id}` | 更新 / 删除规划 |
| GET / POST | `/api/custom` | 列出 / 录入自定义赛事 |
| DELETE | `/api/custom/{id}` | 删除自定义赛事 |
| GET / POST | `/api/sources` | 列出 / 添加竞赛源（内置 Codeforces 源不可删除） |
| DELETE | `/api/sources/{id}` | 删除自定义竞赛源 |
| GET | `/api/export/markdown` | 导出 Notion Markdown 表格 |

## AI Agent 直接调用（`SKILL.md` & `llms.txt`）

除了给人用的浏览器界面，站点同时按两个开放标准暴露机器可读入口，任何 Coding Agent 零配置、零 API Key 即可调用：

- **Agent Skill**：[`skills/contest-radar/SKILL.md`](skills/contest-radar/SKILL.md) 遵循 `agentskills/agentskills` 规范（YAML frontmatter `name: contest-radar` + 写清触发场景的 `description`）。正文指导 Agent 直接拉取公开快照 `https://2687386380-afk.github.io/contest-radar/data/snapshot.json`，完成三件事：查近期真实 Codeforces 赛程、按用户自己的课表重算冲突、按保研 / 美研科研 / 大厂就业三条路线推荐高含金量竞赛。
- **站点导读**：[`static/llms.txt`](static/llms.txt) 遵循 `llmstxt.org` 规范（H1 + 引用块摘要 + H2 链接分区），由 `scripts/export_snapshot.py` 在导出快照时**同步原子生成**，包含站点简介、快照 JSON 入口、`SKILL.md` 入口、即将开始的真实赛程摘要与 23 项权威图谱分类索引；`static/index.html` 的 `<head>` 里带 `<link rel="alternate" type="text/markdown" href="./llms.txt">`。

两条红线在机器入口上同样成立：只使用源站原始时间戳与官方入口，**绝不编造未公布的 DDL**；`llms.txt` 与快照都只含公开数据，**个人规划看板、自定义赛事、自定义数据源一律不写入**。

Agent 侧最小调用：

```bash
curl -sS https://2687386380-afk.github.io/contest-radar/data/snapshot.json -o snapshot.json
```

## 键盘快捷键

| 按键 | 作用 |
| --- | --- |
| `/` | 跳到「高含金量矩阵」并聚焦关键词搜索框 |
| `Esc` | 关闭弹窗；弹窗未打开时清空全部筛选条件 |
| `?` | 打开 / 关闭快捷键说明弹窗 |

## 测试

```bash
python -m unittest discover -s tests -v
```

测试完全离线：Codeforces 响应与 RSS 均通过注入的 fetcher 模拟，HTTP 全链路测试使用临时端口与临时 SQLite；后台自动同步在测试模式下默认关闭。

覆盖范围：

- Codeforces 响应解析、相位过滤、异常响应
- 倒计时与时长格式化
- 周六 10:00–18:00 冲突检测（边界、跨天、零时长）
- 单源失败隔离（网络错误 / HTTP 错误 / 非法 JSON / 非法 XML / 未知源类型）
- HTTPS 客户端：严格证书校验、`OP_IGNORE_UNEXPECTED_EOF`、瞬时错误重试 2 次、永久错误不重试
- 后台自动同步：同步元数据、失败记录、守护线程触发与干净退出、`--refresh-hours` 解析
- 权威图谱的字段完整性与「无虚构 DDL」校验、多维筛选
- 四年路线图的三轨四学年完整性、节点与图谱的关联、赛季窗口合法性、「无虚构 DDL」校验、规划载荷可直接入库
- SQLite 规划与自定义赛事增删改查、输入校验、Markdown 导出
- 临时端口 HTTP API 全链路（含 `/api/roadmap`、`/api/sync` 与路线图节点加入规划看板）
- 前端静态契约：零 CDN、零硬编码路径、无 `innerHTML`、JS 引用的 id 与 HTML 一致、括号配对、SVG 由 `<template>` 原型克隆生成
- `.ics` 导出契约：在 Windows Script Host 里**真实执行** `static/core.js`，校验 RFC 5545 结构、UTC 时区、TEXT 转义、75 字节折行与「不虚构 DDL」（非 Windows 环境该组用例自动跳过）
- 自定义不可用时段：规范化与非法输入、边界与跨天计算、与服务端 Python 冲突判定逐条交叉校验
- 极端空赛程降级：源站返回空列表、全源失败、静态快照为空时前后端都安静降级
- Tactical Paper / Night Ops Slate 对比度：两套主题的正文、控件与色块文字全部达到 WCAG AA 4.5:1
- 快照导出脚本（注入 fetcher 模拟 Codeforces）、快照不含任何私人规划数据、源全挂时保留上一份快照
- Agent-Native 双栖入口：`skills/contest-radar/SKILL.md` frontmatter 合规、`static/llms.txt` 结构与零虚构 DDL / 隐私隔离、`<link rel="alternate" type="text/markdown">` 契约
- 陶土朱红内联 SVG Favicon 存在性、配色 / 描边校验，以及图标底色与页面主色 token 同源校验
- 找队友海报契约：弹窗与 1080×1350 canvas、矩阵与规划卡片均有入口、表单不预设任何个人信息、海报色板与主题 token 同源
- 静态托管降级契约：`./data/snapshot.json` 读取、个人规划落 `localStorage`、相对路径兜底
- `.github/workflows/update-contest-radar.yml`：每 6 小时调度、导出并提交快照
- 深色模式契约：双主题 `color-scheme`、表单控件 token、`option`/禁用态/表头/弹窗/滚动条/SVG 文字的对比度规则

## 安全

- 前端全部通过 `document.createElement` + `textContent` 构建 DOM，脚本中不存在 `innerHTML` / `insertAdjacentHTML` / `document.write` / `eval`。
- 路线图的 SVG 时间轴由 `<template id="svg-kit">` 里的原型节点 `cloneNode` 生成，不拼接任何标记字符串。
- 所有外链都经过 `safeUrl()` 白名单校验，只允许 `http://` 与 `https://`，并强制 `rel="noopener noreferrer"`。
- 服务端对入库 URL 同样只接受 `http(s)://`，请求体限制 64KB，静态文件按白名单分发。
- 响应头带 `Content-Security-Policy: default-src 'self'` 与 `X-Content-Type-Options: nosniff`。

## 目录结构

```
contest-radar/
├── index.html     # GitHub Pages 根目录入口，自动跳转到 static/index.html
├── server.py      # HTTP 服务 + 路由 + 实时缓存
├── catalog.py     # 高含金量竞赛权威图谱
├── roadmap.py     # 四年三轨竞赛路线图数据
├── radar.py       # 实时源抓取与解析
├── planner.py     # SQLite 持久化 + Markdown 导出
├── docs/
│   └── COMPETITIVE_AUDIT.md  # 竞品对标与真实痛点审计
├── scripts/
│   └── export_snapshot.py  # 导出纯静态托管用的 static/data/snapshot.json 与 static/llms.txt
├── skills/
│   └── contest-radar/
│       └── SKILL.md  # agentskills 规范技能包，AI Agent 零配置调用入口
├── .github/
│   └── workflows/
│       └── update-contest-radar.yml  # 每 6 小时自动刷新快照
├── static/
│   ├── index.html
│   ├── style.css  # Tactical Paper / Night Ops Slate 双主题
│   ├── core.js    # 纯逻辑：冲突时段计算 + RFC 5545 .ics 生成（无 DOM 依赖）
│   ├── app.js
│   ├── llms.txt   # llmstxt.org 规范站点导读，随快照同步原子生成
│   └── data/
│       └── snapshot.json  # GitHub Actions 自动生成，静态托管降级用
├── tests/
│   ├── test_contest_radar.py
│   └── js/
│       └── core_harness.js  # 交给 Windows Script Host 执行的纯逻辑探针
└── README.md
```
