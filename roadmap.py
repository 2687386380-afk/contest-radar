# -*- coding: utf-8 -*-
"""大学四年三轨竞赛路线图（2026 级入学，四学年 2026—2030）。

设计原则：
1. 只写「学年阶段 + 月份级赛季窗口 + 角色定位」，绝不写任何具体年份的精确报名截止日期。
2. 赛季窗口一律标注「以官网当年通知为准」，与 catalog 的诚实红线保持一致。
3. 竞赛节点通过 catalog 的 id 关联官方入口；科研、暑研、实习、申请等非竞赛节点单独成条，
   同样可以一键写入规划看板，但永远不会填入任何 DDL。

学年按 9 月—次年 8 月计（以本校校历为准）。赛季窗口的 spans 是月份区间，
要求 1 ≤ 起 ≤ 止 ≤ 12，且不允许跨越暑假（起 ≤ 8 且 止 ≥ 9 的区间会横跨学年边界，
在时间轴上无法用一条连续的条带表达），跨学年的赛程请拆成两段。
"""

from __future__ import annotations

import catalog
import planner

MONTH_ORDER = [9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8]

ACADEMIC_YEARS = [
    {"key": "y1", "label": "大一", "span": "2026–2027", "start_year": 2026},
    {"key": "y2", "label": "大二", "span": "2027–2028", "start_year": 2027},
    {"key": "y3", "label": "大三", "span": "2028–2029", "start_year": 2028},
    {"key": "y4", "label": "大四", "span": "2029–2030", "start_year": 2029},
]

ROLES = ["核心", "加分", "练手", "主线"]

CYCLE_HINT = "以官网当年通知为准"


def _n(node_id, role, spans, target_year, why, short,
       contest_id=None, title=None, caution="", official_url=""):
    return {
        "id": node_id,
        "contest_id": contest_id,
        "title": title or "",
        "short": short,
        "role": role,
        "spans": spans,
        "target_year": target_year,
        "why": why,
        "caution": caution,
        "official_url": official_url,
    }


def _band(label, spans, note):
    return {"label": label, "spans": spans, "note": note}


_FINAL_WEEK = [[1, 1], [6, 6]]
_FINAL_NOTE = "多在 1 月与 6 月下旬，以本校教务通知为准"

_RESEARCH = {
    "key": "research",
    "name": "美研 / 读博科研轨",
    "badge": "科研主线",
    "accent": "violet",
    "goal": "大一打牢算法与数模基础 → 大二把系统能力与大创做出成果 → 大三冲刺科研论文与海外暑研 → 大四完成申请。",
    "principle": "竞赛是科研的加分项，不是科研的替代品：招生委员会看的是论文、暑研与推荐信，"
                 "竞赛只用来证明你的执行力、建模与工程底子。",
    "years": {
        "y1": {
            "focus": "打牢算法与数模基础，拿到科研训练入场券",
            "windows": [
                _band("CSP 认证窗口", [[5, 6], [9, 9], [12, 12]], "每年约 3—5 次，" + CYCLE_HINT),
                _band("CUMCM 赛期", [[9, 9]], "常规 9 月，" + CYCLE_HINT),
                _band("大创立项申报", [[3, 4]], "多在春季，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("大创立项材料期", [[3, 4]], "与期末、竞赛冲刺容易撞车，先把导师和题目定下来"),
            ],
            "nodes": [
                _n("research-y1-cumcm", "核心", [[9, 9]], 2026,
                   "3 人 3 天，编程手是核心。大一先当论文手或编程手跑通一次全流程。",
                   "国赛数模", contest_id="cumcm",
                   caution="数模训练的是建模与写作，它不等于科研。"),
                _n("research-y1-csp", "加分", [[5, 6], [9, 9], [12, 12]], 2026,
                   "5 题 4 小时上机，是算法底子的客观体检报告，科研面试也会问。",
                   "CSP", contest_id="csp"),
                _n("research-y1-dachuang", "核心", [[3, 4]], 2027,
                   "大一最容易拿到的科研训练入场券：有立项经费、有导师绑定。",
                   "大创", contest_id="dachuang",
                   caution="立项只是开始，中期检查与结题才是产出节点。"),
            ],
        },
        "y2": {
            "focus": "系统能力大赛、大创成果沉淀、Kaggle 与顶会 Workshop",
            "windows": [
                _band("系统能力大赛", [[3, 5], [8, 8]], "报名多在 3—5 月、决赛多在 8—9 月，" + CYCLE_HINT),
                _band("顶会竞赛赛道", [[4, 8]], "春季公布、夏季开赛，" + CYCLE_HINT),
                _band("Kaggle 赛题滚动", [[9, 12], [1, 8]], "全年上新，具体截止时间以各赛题页为准"),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("大创中期检查", [[10, 11]], "多在秋季学期中，以本校大创系统通知为准"),
                _band("托福 / 雅思备考", [[4, 6]], "首考窗口建议避开竞赛冲刺期，以官方考试安排为准"),
            ],
            "nodes": [
                _n("research-y2-csc-os", "核心", [[3, 5], [8, 8]], 2027,
                   "Systems 方向最对口的国赛，内核实现直接产出可展示的系统工程能力。",
                   "OS 设计赛", contest_id="csc-os"),
                _n("research-y2-kaggle", "核心", [[9, 12], [1, 8]], 2027,
                   "只打 Featured 与 Research；Playground 纯练手，别写进简历。",
                   "Kaggle", contest_id="kaggle"),
                _n("research-y2-dachuang", "核心", [[9, 11]], 2027,
                   "中期检查与成果沉淀：把立项产出做成论文初稿、软著或可演示系统。",
                   "大创", contest_id="dachuang"),
                _n("research-y2-neurips", "加分", [[6, 8]], 2027,
                   "顶会竞赛赛道，获奖方案常被邀请写 workshop 论文。",
                   "NeurIPS 竞赛", contest_id="neurips-comp",
                   caution="要投入整季算力，别和期末、暑研套磁撞车。"),
                _n("research-y2-icml", "加分", [[4, 7]], 2027,
                   "ICML 官方竞赛少，主要以 workshop 挑战赛出现，数量少但质量高。",
                   "ICML 竞赛", contest_id="icml-comp"),
            ],
        },
        "y3": {
            "focus": "冲刺科研论文与海外暑研",
            "windows": [
                _band("暑研套磁高峰", [[3, 5]], "教授名额先到先得，以目标实验室当年通知为准"),
                _band("KDD Cup 赛期", [[3, 7]], "春季公布、夏季收官，" + CYCLE_HINT),
                _band("美赛赛期", [[1, 2]], "常规 1 月底—2 月初，" + CYCLE_HINT),
                _band("NeurIPS 会议", [[12, 12]], "会议多在 12 月前后，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("托福 / 雅思出分", [[9, 11]], "语言成绩截止以目标院校官网要求为准"),
                _band("大创结题", [[9, 11]], "多在秋季，以本校大创系统通知为准"),
            ],
            "nodes": [
                _n("research-y3-shuyan", "主线", [[3, 5]], 2029,
                   "大三春季是海外暑研套磁高峰，教授名额先到先得。",
                   "暑研申请", title="海外暑研申请（套磁 + 面试）",
                   caution="这是主线，竞赛要让路。"),
                _n("research-y3-paper", "主线", [[9, 12], [1, 8]], 2029,
                   "把大创与竞赛产出收敛成一作或合作论文，按目标会议的截稿时间推进。",
                   "论文投稿", title="顶会论文投稿（一作 / 合作）",
                   caution="截稿时间以目标会议官网为准，别按经验猜。"),
                _n("research-y3-kdd", "加分", [[3, 7]], 2029,
                   "数据挖掘界世界杯，与 KDD 同期，名次可直接写进论文与简历。",
                   "KDD Cup", contest_id="kdd-cup"),
                _n("research-y3-mcm", "加分", [[1, 2]], 2029,
                   "全英文论文 + 4 天高强度，美研 CV 可以写。",
                   "美赛", contest_id="mcm-icm"),
            ],
        },
        "y4": {
            "focus": "申请季收口",
            "windows": [
                _band("申请季首轮", [[9, 12]], "多数海外项目首轮在此窗口，以目标院校当年官网为准"),
                _band("春季面试 / 补录", [[2, 4]], "以目标院校当年官网为准"),
            ],
            "pitfalls": [
                _band("毕业设计 / 答辩", [[3, 6]], "以本校毕业设计安排为准"),
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("语言成绩最后补交", [[1, 3]], "以目标院校官网要求为准"),
            ],
            "nodes": [
                _n("research-y4-apply", "主线", [[9, 12]], 2029,
                   "CV、PS、推荐信是申请季的核心交付物，别等到截止前才写。",
                   "申请材料", title="申请材料（CV / PS / 推荐信）",
                   caution="截止时间以目标院校当年官网为准。"),
                _n("research-y4-rebuttal", "加分", [[1, 6]], 2030,
                   "Rebuttal 与返修是科研训练的一部分，别在申请季放弃。",
                   "论文返修", title="论文返修与再投"),
            ],
        },
    },
}

_INDUSTRY = {
    "key": "industry",
    "name": "大厂 / 海外科技就业轨",
    "badge": "硬通货优先",
    "accent": "cyan",
    "goal": "大一练算法与 CSP → 大二打区域赛与系统能力大赛 → 大三出作品与暑期实习 → 大四秋招春招收口。",
    "principle": "简历只认硬通货：ICPC / CCPC 区域赛牌子、CSP 高分、系统能力大赛作品、Kaggle 名次。"
                 "作品与实习经历的分量高于奖状数量。",
    "years": {
        "y1": {
            "focus": "算法底子与 CSP 首考，找到校队与队友",
            "windows": [
                _band("CSP 认证窗口", [[5, 6], [9, 9], [12, 12]], "每年约 3—5 次，" + CYCLE_HINT),
                _band("ICPC 网络赛 → 区域赛", [[9, 11]], "网络赛多在 8—9 月、区域赛 9 月底—11 月，" + CYCLE_HINT),
                _band("天梯赛 / 蓝桥杯", [[3, 4], [4, 4], [5, 6]],
                      "天梯赛多在 3—4 月，蓝桥杯省赛 4 月、国赛 5—6 月，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("课程项目交付期", [[5, 6]], "多在 5—6 月，以本校课程安排为准"),
            ],
            "nodes": [
                _n("industry-y1-csp", "核心", [[5, 6], [9, 9], [12, 12]], 2026,
                   "大厂笔试与保研机试都认，是性价比最高的能力证明。",
                   "CSP", contest_id="csp"),
                _n("industry-y1-icpc", "核心", [[9, 11]], 2026,
                   "大一先打网络赛与校赛找队友，区域赛拿牌才是简历硬通货。",
                   "ICPC", contest_id="icpc",
                   caution="别大一就 all-in 区域赛，先把训练量堆起来。"),
                _n("industry-y1-gplt", "练手", [[3, 4]], 2027,
                   "团体赛、重基础与协作，适合大一练手和建立校队归属。",
                   "天梯赛", contest_id="gplt"),
                _n("industry-y1-lanqiao", "练手", [[4, 4], [5, 6]], 2027,
                   "入门热身，获奖面宽但区分度低，体验一次即可。",
                   "蓝桥杯", contest_id="lanqiao"),
            ],
        },
        "y2": {
            "focus": "区域赛拿牌，系统能力大赛出作品",
            "windows": [
                _band("ICPC 网络赛 → 区域赛", [[9, 11]], "网络赛多在 8—9 月、区域赛 9 月底—11 月，" + CYCLE_HINT),
                _band("CCPC 网络赛 → 区域赛", [[9, 9], [11, 12]], "多在 9—12 月，" + CYCLE_HINT),
                _band("系统能力大赛", [[3, 5], [7, 8]], "报名多在 3—5 月、决赛多在 7—9 月，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("暑期实习投递", [[3, 5]], "部分大厂开放低年级实习，以各厂官网当年通知为准"),
            ],
            "nodes": [
                _n("industry-y2-icpc", "核心", [[9, 11]], 2027,
                   "区域赛牌子是大厂校招面试里最常被追问的硬通货。",
                   "ICPC", contest_id="icpc"),
                _n("industry-y2-ccpc", "核心", [[9, 9], [11, 12]], 2027,
                   "赛制与 ICPC 同源，名额更友好。",
                   "CCPC", contest_id="ccpc"),
                _n("industry-y2-csc-os", "核心", [[3, 5], [7, 8]], 2027,
                   "Systems 与 ML Infra 方向最对口，内核实现可直接展示。",
                   "OS 设计赛", contest_id="csc-os"),
                _n("industry-y2-csc-db", "加分", [[4, 4], [7, 8]], 2027,
                   "数据库内核赛道，最贴近大厂基础架构岗。",
                   "数据库系统赛", contest_id="csc-db"),
                _n("industry-y2-kaggle", "加分", [[9, 12], [1, 8]], 2027,
                   "Featured 有奖金与正式榜单，名次可写进简历。",
                   "Kaggle", contest_id="kaggle"),
            ],
        },
        "y3": {
            "focus": "作品打磨与暑期实习",
            "windows": [
                _band("系统能力大赛 / 信安赛", [[3, 6], [7, 8]], "报名多在春季、决赛多在 7—9 月，" + CYCLE_HINT),
                _band("暑期实习", [[6, 8]], "以各厂官网当年通知为准"),
                _band("CCPC 赛期", [[9, 9], [11, 12]], "网络赛与区域赛多在 9—12 月，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("暑期实习面试高峰", [[4, 6]], "与竞赛冲刺冲突时优先保证实习"),
            ],
            "nodes": [
                _n("industry-y3-intern", "主线", [[6, 8]], 2028,
                   "暑期实习转正是大厂校招最稳的路径。",
                   "暑期实习", title="暑期实习（研发岗）",
                   caution="实习和竞赛抢时间，优先保证实习。"),
                _n("industry-y3-compiler", "加分", [[4, 4], [9, 10]], 2028,
                   "编译器赛道，对 PL 与系统方向是不可替代的硬核背书。",
                   "编译系统赛", contest_id="csc-compiler"),
                _n("industry-y3-ciscn", "加分", [[4, 6], [7, 8]], 2028,
                   "安全方向国内第一梯队，CTF 队伍可直接打实践能力赛。",
                   "信安赛", contest_id="ciscn"),
                _n("industry-y3-ccpc", "核心", [[9, 9], [11, 12]], 2028,
                   "国赛（CCPC Final）常在 12 月前后。",
                   "CCPC", contest_id="ccpc"),
                _n("industry-y3-hackathon", "加分", [[9, 12], [1, 8]], 2028,
                   "短期高强度工程交付，适合把作品集做厚。",
                   "工程黑客松", title="工程黑客松（自选赛题）",
                   caution="以各黑客松官网当年通知为准，别把奖金当目标。"),
            ],
        },
        "y4": {
            "focus": "秋招春招收口",
            "windows": [
                _band("秋招", [[9, 11]], "大四上主战场，以各厂官网当年通知为准"),
                _band("春招补录", [[2, 4]], "以各厂官网当年通知为准"),
            ],
            "pitfalls": [
                _band("毕业设计 / 答辩", [[3, 6]], "以本校毕业设计安排为准"),
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
            ],
            "nodes": [
                _n("industry-y4-autumn", "主线", [[9, 11]], 2029,
                   "大四上秋招是主战场，算法与系统作品集要提前备好。",
                   "秋招", title="秋招（正式批）"),
                _n("industry-y4-spring", "加分", [[2, 4]], 2030,
                   "春招补录是秋招没上岸时的第二次窗口。",
                   "春招补录", title="春招补录"),
                _n("industry-y4-icpc", "加分", [[9, 11]], 2029,
                   "若还有参赛资格就打收官战，没有就专注秋招。",
                   "ICPC", contest_id="icpc",
                   caution="参赛资格与学籍要求以官网当年通知为准。"),
            ],
        },
    },
}

_BAOYAN = {
    "key": "baoyan",
    "name": "国内顶尖保研轨",
    "badge": "奇偶年对表",
    "accent": "pink",
    "goal": "大一打基础拿综测 → 大二对表挑战杯与创新大赛 → 大三冲刺省赛国赛与夏令营 → 大四预推免收口。",
    "principle": "保研看综测排名与面试表现：挑战杯、创新大赛是综测加分主力，ICPC / CCPC 与数模是面试里的硬牌。"
                 "按奇偶年对表，别把大挑当小挑打。",
    "years": {
        "y1": {
            "focus": "打牢算法与数模基础，先把综测底盘做出来",
            "windows": [
                _band("CUMCM 赛期", [[9, 9]], "常规 9 月，" + CYCLE_HINT),
                _band("CSP 认证窗口", [[5, 6], [9, 9], [12, 12]], "每年约 3—5 次，" + CYCLE_HINT),
                _band("大挑省赛推进", [[3, 5]], "逢奇数年办全国赛，省赛多在春季，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("大创立项材料期", [[3, 4]], "与期末、竞赛冲刺容易撞车，先把导师和题目定下来"),
            ],
            "nodes": [
                _n("baoyan-y1-da", "核心", [[3, 5]], 2027,
                   "逢奇数年办全国赛：2027 年省赛多在春季（大一在读），全国赛在当年秋（进入大二上）。",
                   "大挑", contest_id="tiaozhanbei-da",
                   caution="周期长、需导师支持，大一先跟师兄师姐做子模块攒经验。"),
                _n("baoyan-y1-cumcm", "核心", [[9, 9]], 2026,
                   "CS 同学最容易拿国家级奖的正规赛事，综测加分明确。",
                   "国赛数模", contest_id="cumcm"),
                _n("baoyan-y1-csp", "加分", [[5, 6], [9, 9], [12, 12]], 2026,
                   "保研机试、考研复试都认。",
                   "CSP", contest_id="csp"),
                _n("baoyan-y1-dachuang", "核心", [[3, 4]], 2027,
                   "有立项经费与导师绑定，产出可转论文、软著或竞赛作品。",
                   "大创", contest_id="dachuang"),
            ],
        },
        "y2": {
            "focus": "对表奇偶年：创新大赛与大挑收口，小挑启动",
            "windows": [
                _band("创新大赛推进", [[4, 8], [10, 11]], "校赛省赛在夏秋、全国总决赛多在 10—11 月，" + CYCLE_HINT),
                _band("小挑省赛推进", [[3, 5]], "逢偶数年办全国赛，省赛多在春季，" + CYCLE_HINT),
                _band("大挑全国赛", [[10, 11]], "2027 年秋（进入大二上），" + CYCLE_HINT),
                _band("ICPC / CCPC 赛期", [[9, 9], [10, 12]], "网络赛 8—9 月、区域赛多在 9—12 月，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("大创中期检查", [[10, 11]], "多在秋季学期中，以本校大创系统通知为准"),
            ],
            "nodes": [
                _n("baoyan-y2-xiao", "核心", [[3, 5]], 2028,
                   "逢偶数年办全国赛：2028 年省赛多在春季，全国赛在当年秋（进入大三上）。",
                   "小挑", contest_id="tiaozhanbei-xiao",
                   caution="商业计划书 + 路演，周期长、组队杂；没有可落地产品先别开坑。"),
                _n("baoyan-y2-cicsic", "核心", [[4, 8], [10, 11]], 2027,
                   "覆盖面最大的双创赛事，综测加分明确，但会占用整学期。",
                   "创新大赛", contest_id="cicsic"),
                _n("baoyan-y2-icpc", "加分", [[9, 11]], 2027,
                   "区域赛牌子是保研面试里最常被追问的硬牌之一。",
                   "ICPC", contest_id="icpc"),
                _n("baoyan-y2-ccpc", "加分", [[9, 9], [11, 12]], 2027,
                   "名额比 ICPC 更友好，赛制同源。",
                   "CCPC", contest_id="ccpc"),
            ],
        },
        "y3": {
            "focus": "冲刺省赛国赛与夏令营",
            "windows": [
                _band("大挑省赛推进", [[3, 5]], "2029 年省赛多在春季，" + CYCLE_HINT),
                _band("保研夏令营", [[6, 7]], "以目标院校当年通知为准"),
                _band("预推免", [[9, 9]], "以目标院校当年通知为准"),
                _band("CUMCM / ICPC 赛期", [[9, 9], [10, 11]], "CUMCM 常规 9 月，ICPC 区域赛多在 9—11 月，" + CYCLE_HINT),
            ],
            "pitfalls": [
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
                _band("大创结题", [[9, 11]], "多在秋季，以本校大创系统通知为准"),
            ],
            "nodes": [
                _n("baoyan-y3-da", "核心", [[3, 5]], 2029,
                   "2029 年省赛多在春季；全国赛在当年秋（进入大四上）。",
                   "大挑", contest_id="tiaozhanbei-da",
                   caution="全国赛时间晚于夏令营与预推免，保研加分窗口以本校综测细则为准，别把它当保研主力。"),
                _n("baoyan-y3-camp", "主线", [[6, 7], [9, 9]], 2029,
                   "大三下 6—7 月夏令营、9 月预推免是保研主战场，材料与面试要提前准备。",
                   "夏令营 / 预推免", title="保研夏令营 / 预推免",
                   caution="以目标院校当年通知为准。"),
                _n("baoyan-y3-cumcm", "核心", [[9, 9]], 2028,
                   "最后一次以本科生身份冲国奖数模的机会。",
                   "国赛数模", contest_id="cumcm"),
                _n("baoyan-y3-icpc", "核心", [[9, 11]], 2028,
                   "区域赛牌子在夏令营面试里仍然好用。",
                   "ICPC", contest_id="icpc"),
            ],
        },
        "y4": {
            "focus": "预推免收口与毕业",
            "windows": [
                _band("预推免 / 复试", [[9, 11]], "以目标院校当年通知为准"),
                _band("毕业设计", [[3, 6]], "以本校毕业设计安排为准"),
            ],
            "pitfalls": [
                _band("毕业设计 / 答辩", [[3, 6]], "以本校毕业设计安排为准"),
                _band("期末考试周", _FINAL_WEEK, _FINAL_NOTE),
            ],
            "nodes": [
                _n("baoyan-y4-admit", "主线", [[9, 11]], 2029,
                   "9 月预推免与各校复试是最后窗口，材料要随时能拿出手。",
                   "预推免 / 复试", title="预推免 / 复试"),
                _n("baoyan-y4-thesis", "主线", [[3, 6]], 2030,
                   "毕业设计是本科阶段的收口作品，别敷衍。",
                   "毕业设计", title="毕业设计"),
            ],
        },
    },
}

TRACKS = [_RESEARCH, _INDUSTRY, _BAOYAN]

_YEAR_BY_KEY = {year["key"]: year for year in ACADEMIC_YEARS}


def window_text(spans):
    """把月份区间渲染成「9 月」「3—5 月」这类文本。"""
    parts = []
    for start, end in spans:
        parts.append("%d 月" % start if start == end else "%d—%d 月" % (start, end))
    return "、".join(parts)


def _plan_payload(track_name, year_label, node, entry):
    notes = "路线图 · %s · %s：%s" % (track_name, year_label, node["why"])
    if node["caution"]:
        notes += "（提醒：%s）" % node["caution"]
    return {
        "contest_key": node["contest_id"] or "roadmap:%s" % node["id"],
        "title": entry["name"] if entry else node["title"],
        "category": entry["category"] if entry else "",
        "status": "观望",
        "target_year": node["target_year"],
        "teammates": "",
        "notes": notes[:planner.MAX_NOTES],
        "deadline": "",
        "official_url": entry["official_url"] if entry else node["official_url"],
    }


def _build_node(track, year, node):
    entry = None
    if node["contest_id"]:
        entry = catalog.get_entry(node["contest_id"])
        if entry is None:
            raise ValueError("路线图节点引用了图谱中不存在的赛事：%s" % node["contest_id"])
    return {
        "id": node["id"],
        "contest_id": node["contest_id"],
        "title": entry["name"] if entry else node["title"],
        "short": node["short"],
        "role": node["role"],
        "spans": node["spans"],
        "window_text": window_text(node["spans"]),
        "target_year": node["target_year"],
        "why": node["why"],
        "caution": node["caution"],
        "category": entry["category"] if entry else "",
        "cycle": entry["cycle"] if entry else "",
        "official_url": entry["official_url"] if entry else node["official_url"],
        "plan_payload": _plan_payload(track["name"], year["label"], node, entry),
    }


def _build_year(track, year_key):
    year = _YEAR_BY_KEY[year_key]
    source = track["years"][year_key]
    return {
        "key": year["key"],
        "label": year["label"],
        "span": year["span"],
        "start_year": year["start_year"],
        "focus": source["focus"],
        "windows": source["windows"],
        "pitfalls": source["pitfalls"],
        "nodes": [_build_node(track, year, node) for node in source["nodes"]],
    }


def _build_track(track):
    return {
        "key": track["key"],
        "name": track["name"],
        "badge": track["badge"],
        "accent": track["accent"],
        "goal": track["goal"],
        "principle": track["principle"],
        "years": [_build_year(track, year["key"]) for year in ACADEMIC_YEARS],
    }


def get_track(track_key):
    for track in TRACKS:
        if track["key"] == track_key:
            return track
    return None


def build_roadmap(track_key=None):
    """返回完整路线图；给出 track_key 时只返回该目标轨。"""
    if track_key:
        track = get_track(track_key)
        if track is None:
            raise planner.ValidationError("未知的路线图目标轨：%s" % track_key)
        tracks = [track]
    else:
        tracks = TRACKS
    return {
        "month_order": MONTH_ORDER,
        "years": ACADEMIC_YEARS,
        "roles": ROLES,
        "cycle_hint": CYCLE_HINT,
        "tracks": [_build_track(track) for track in tracks],
    }
