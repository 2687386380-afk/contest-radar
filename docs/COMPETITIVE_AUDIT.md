# 竞品对标与真实痛点审计

> 核验日期：2026-12-11。本文件只记录**可核验的事实**与**带出处的真实痛点**，
> 以及本次落地的 2 项克制修复。核验不了的点一律标注「未核验」，不做推测。

## 一、对标对象与事实核验

### 1. CLIST.by

| 维度 | 事实 |
| --- | --- |
| 覆盖范围 | 聚合约 139 个资源，含 Codeforces、AtCoder、LeetCode、CodeChef、ICPC、USACO、Kaggle、CTFtime，以及洛谷、牛客、HDU、华为等中文 OJ（<https://clist.by/resources/>） |
| 能力 | 即将开始赛程日历、按资源排行榜、统一 coder 档案、rating、通知 |
| 日历 | 每个资源行给出 Google Calendar 嵌入链接；「Calendars」设置页需登录（匿名访问 403）；API 文档只列 json/jsonp/yaml/xml/plist 与 Atom/RSS，**未发现 iCal/.ics 导出（未核验）**（<https://clist.by/api/v4/doc/>） |
| API | 需要 key：`Authorization: ApiKey username:api_key`，限流 10 次/分钟 |
| 对中国本科生的缺口 | 纯英文界面、账号门槛（API / 日历 / 筛选都要登录）、没有保研 / 校招 / 科研的含金量判断、没有四年路线图层 |

### 2. Codeforces 官网赛程

| 维度 | 事实 |
| --- | --- |
| 页面能力 | 「Current or upcoming contests」表格给出名称、出题人、开始时间、时长、实时倒计时、报名入口与报名人数，匿名可看（<https://codeforces.com/contests?complete=true>） |
| 时区 | 匿名访问按 MSK（UTC+3）显示；牛客「全网比赛日历」把同一场换算成北京时间（同一场 CF Round 1140：官网 17:35 = 北京 22:35）。**该时区口径为推断，官方文档未写明** |
| 日历导出 | **没有**。`/calendar` 页面没有任何 ics / ical / webcal / export 链接，API 只给 JSON / JSONP |
| API | 公开数据免 key；`contest.list` 返回 `startTimeSeconds` / `durationSeconds` / `phase`；限频约 2 秒 1 次 |
| 缺口 | 不做个人时间冲突预警、不覆盖国内赛事、不做含金量排序 |

### 3. 中文聚合站与高校汇总帖

| 对象 | 提供了什么 | 缺口 |
| --- | --- | --- |
| OI-Wiki 赛事页 | 赛制与规则讲解，只有模糊月份规律（「一般在每年 9 月」「一般举行于每年的 1~4 月」）（<https://oi-wiki.org/contest/oi/>） | 没有带日期的赛历，没有导出 |
| 洛谷比赛列表 | 平台内每场比赛的起止时间、赛制、主办方 | 仅本平台，无 .ics |
| 牛客竞赛 | 报名时间 / 比赛时间 / 时长 / Rated 标记，「全网比赛日历」把 CF 时间换算成北京时间 | 无 .ics，靠公众号「比赛自动姬」推送；报名需登录 |
| 个人爬虫方案 | 博客园 Misaka2298（2025-07-24）从洛谷 / AtCoder / Codeforces 抓取生成 `calendar.ics` | 作者自述「我或许不会维护很久」；多 OJ 拉取与标题标注 Rated 均未实现 |
| 浏览器插件 | CP Calendar（AtCoder / CodeChef / CF / GFG / LeetCode / TopCoder，英文，v0.0.9） | CoderCalendar 已废弃并改名 CoderCalendar-Extensions；英文界面 |
| 高校竞赛汇总帖 | 教务通知、QQ 群公告、公众号推文里的报名与截止信息 | 通知零散、逾期不受理、关键信息被群消息淹没、没有统一日历与提醒 |

**共同缺口**：都没有「个人不可用时段冲突检测」，都没有「值不值得打」的判断层，都没有四年规划层。

## 二、CS 本科生规划竞赛的真实痛点（带出处）

1. **手动逐个 OJ 翻网页，漏比赛。**「需要自己手动打开各 OJ 的网页，有时忘看了还会错过比赛。」（<https://www.cnblogs.com/Misaka2298/p/19002942>）
2. **报名截止被忽略。**「我以为『挑战杯』是下半年的事，结果三月份报名就截止了。」以及高频私信「学长，XX 比赛是不是已经截止了？」（<https://bbs.csdn.net/weixin_31102231/article/details/100756077>）
3. **通知只在群内发布，逾期不受理。**「逾期不再受理，报名结束后无法增补」「后续有关竞赛信息将在群内发布」（西安理工大学 2024-02-26 官方通知，<https://rwxy.xaut.edu.cn/info/1062/4904.htm>）
4. **通知被群消息淹没。**「通知信息往往都被淹没在收到的海洋里。」（<https://m.sohu.com/a/431730664_659816/>）
5. **旺季撞车 + 手工建提醒。**「每年 5 月和 9 月是竞赛最密集的两个月……时间撞车是大概率事件」「在手机日历里给每一个想参加的比赛设置两个提醒。」（<https://www.csdn.net/detail/webblog_80413107/70169>，该文为 AI 生成内容，仅作现象参考）
6. **奖项认可度不确定。**「等到去申请学校的时候才发现目标院校根本就不承认这个奖项……只能给 0.5 分。」（<https://www.baoyan.com/jy/141.html>）
7. **本项目自测出的痛点：默认冲突时段是我个人的课表。** 默认「周六 10:00–18:00」是作者自己的托福课时段；对公网版的其他同学来说，他们的固定课可能在周日、可能在周二晚上、也可能是实验室值班。固定写死等于对所有人误报。

## 三、本次落地的 2 项修复（实时模式与静态快照模式都可用）

### 修复 ① 单场赛程一键导出 `.ics`（RFC 5545）

- **对应痛点**：1、5。CLIST.by 与 Codeforces 官网都不给 `.ics`，只能手抄时间。
- **口径**：只用源站返回的 `startTimeSeconds` + `durationSeconds`；只有**即将开始且起止时间明确**的赛程才出现「加入日历 (.ics)」按钮。**不虚构未公布的 DDL**，不生成 `DUE` / `RRULE` / `VALARM`。
- **格式契约**（对照 <https://www.rfc-editor.org/rfc/rfc5545.txt>）：
  - §3.1 行结束符 CRLF；逻辑行超过 75 字节必须折叠，续行以单个空格开头；折行不切断 UTF-8 多字节序列。
  - §3.6 `VCALENDAR` 必须有 `PRODID` 与 `VERSION`。
  - §3.6.1 `VEVENT` 必须有 `UID` 与 `DTSTAMP`；`DTSTART` / `DTEND` 用源站时间戳换算。
  - §3.3.5 时间一律写 UTC（结尾 `Z`），不附加 `TZID`。
  - §3.3.11 TEXT 转义：`\\`、`\;`、`\,`、`\n`；冒号不转义。
- **实现**：`static/core.js` 的 `buildIcs()` 纯函数生成，`static/app.js` 用 `Blob` 触发下载，零后端、零外链。

### 修复 ② 可自定义「个人不可用冲突时段」

- **对应痛点**：7。默认时段对公网版的其他同学不成立。
- **口径**：星期多选 + 起止小时，默认仍是**周六 10:00–18:00**；改动落 `localStorage`（键 `contest-radar-conflict-window`），前端立即重算全部赛程的冲突徽章。
- **边界**：半开区间 `[start, start+duration)`，跨天按日逐个判断，与服务端 `radar.saturday_conflict` 口径完全一致；测试里用同一批时间戳做 JS ↔ Python 交叉校验。
- **实现**：`static/core.js` 的 `normalizeWindow()` / `hasConflict()` / `applyConflictWindow()`；`static/app.js` 只负责表单与重绘。

## 四、明确不做（克制清单）

- 不做账号与登录，不做整站日历订阅源（webcal），不做提醒推送。
- 不做需要 API Key 的数据源，不预置任何需要鉴权的平台。
- 不对任何未公布的报名截止时间做推断，不给年度赛事编造精确日期。
- 不把英文站点的评级体系直接搬过来充当「含金量」结论。

## 五、参考来源

- <https://clist.by/resources/>
- <https://clist.by/api/v4/doc/>
- <https://codeforces.com/contests?complete=true>
- <https://codeforces.com/apiHelp>
- <https://oi-wiki.org/contest/oi/>
- <https://www.luogu.com.cn/contest/list>
- <https://ac.nowcoder.com/acm/contest/vip-index>
- <https://www.cnblogs.com/Misaka2298/p/19002942>
- <https://chromewebstore.google.com/detail/cp-calendar/nahdeimiheknmpknkenfkmhonnlboeim>
- <https://bbs.csdn.net/weixin_31102231/article/details/100756077>
- <https://rwxy.xaut.edu.cn/info/1062/4904.htm>
- <https://m.sohu.com/a/431730664_659816/>
- <https://www.baoyan.com/jy/141.html>
- <https://www.rfc-editor.org/rfc/rfc5545.txt>
