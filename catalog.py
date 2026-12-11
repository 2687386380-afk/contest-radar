# -*- coding: utf-8 -*-
"""高含金量竞赛权威图谱。

只收录可核验的官方入口 + 客观周期规律 + 务实评价。
绝不写入未公布的具体报名截止时间：年度周期赛事一律标注「常规周期（以官网当年通知为准）」。
"""

from __future__ import annotations

CATEGORIES = [
    {"key": "comprehensive", "name": "综合科创类", "desc": "综合学术/创业作品赛，保研综测权重高"},
    {"key": "algo", "name": "算法与编程类", "desc": "硬核算法能力证明，大厂校招最认"},
    {"key": "ai", "name": "AI 与数据科学类", "desc": "数据建模与工程落地，美研科研友好"},
    {"key": "systems", "name": "系统底层与安全类", "desc": "Systems / ML Infra / 安全方向的主战场"},
    {"key": "math", "name": "数理建模类", "desc": "数学基本功与建模写作，性价比高的国奖来源"},
]

GRADES = ["大一可冲", "建议大二", "建议大三大四"]

RECOGNITION = ["大厂校招", "美研科研", "国内保研", "硬核工程"]

VERDICTS = ["强烈建议", "限时参与", "入门热身"]

DIRECTIONS = ["算法", "系统底层", "AI/ML", "数理建模", "科创综合"]

CYCLE_NOTE = "常规周期（以官网当年通知为准）"

_ENTRIES = [
    {
        "id": "tiaozhanbei-da",
        "name": "“挑战杯”全国大学生课外学术科技作品竞赛（大挑）",
        "short_name": "大挑",
        "category": "comprehensive",
        "official_url": "https://www.tiaozhanbei.net/",
        "notice_url": "https://www.tiaozhanbei.net/",
        "cycle": "每两年一届，逢奇数年办全国赛；校赛常在赛前一年秋季启动。" + CYCLE_NOTE,
        "grades": ["大一可冲", "建议大二"],
        "recognition": ["国内保研", "美研科研"],
        "directions": ["科创综合", "AI/ML", "系统底层"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "偏学术/工程作品，需要长期打磨与导师支持。大一先跟师兄师姐做子模块攒经验，独立主创建议大二起。",
    },
    {
        "id": "tiaozhanbei-xiao",
        "name": "“挑战杯”中国大学生创业计划竞赛（小挑）",
        "short_name": "小挑",
        "category": "comprehensive",
        "official_url": "https://www.tiaozhanbei.net/",
        "notice_url": "https://www.tiaozhanbei.net/",
        "cycle": "每两年一届，逢偶数年办全国赛，与大挑交叉轮流。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["国内保研", "大厂校招"],
        "directions": ["科创综合"],
        "verdict": "限时参与",
        "difficulty": 4,
        "effort": 5,
        "summary": "商业计划书 + 路演，周期长、组队杂。已有可落地产品才值得冲，否则优先把精力给大挑或硬核技术赛。",
    },
    {
        "id": "cicsic",
        "name": "中国国际大学生创新大赛（原“互联网+”）",
        "short_name": "创新大赛",
        "category": "comprehensive",
        "official_url": "https://cy.ncss.cn/",
        "notice_url": "https://cy.ncss.cn/",
        "cycle": "每年一届，常规 4—10 月推进：校赛/省赛在夏秋，全国总决赛多在 10—11 月。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["国内保研", "大厂校招"],
        "directions": ["科创综合", "AI/ML"],
        "verdict": "限时参与",
        "difficulty": 4,
        "effort": 5,
        "summary": "覆盖面最大的双创赛事。CS 团队的关键是把技术项目讲成商业故事，保研/综测加分明确但占用整学期。",
    },
    {
        "id": "dachuang",
        "name": "大学生创新创业训练计划（大创）",
        "short_name": "大创",
        "category": "comprehensive",
        "official_url": "https://cy.ncss.cn/",
        "notice_url": "https://cy.ncss.cn/",
        "cycle": "每年申报一次，常规春季立项、秋季结题；各校时间差异大，以本校教务/大创系统当年通知为准。",
        "grades": ["大一可冲", "建议大二"],
        "recognition": ["国内保研", "美研科研", "硬核工程"],
        "directions": ["科创综合", "AI/ML", "系统底层"],
        "verdict": "强烈建议",
        "difficulty": 3,
        "effort": 4,
        "summary": "大一最容易拿到科研训练入场券的正规渠道：有立项经费、有导师绑定，产出可转论文、软著或竞赛作品。",
    },
    {
        "id": "icpc",
        "name": "ICPC 国际大学生程序设计竞赛",
        "short_name": "ICPC",
        "category": "algo",
        "official_url": "https://icpc.global/",
        "notice_url": "https://icpc.pku.edu.cn/",
        "links": [
            {"label": "ICPC 全球官网", "url": "https://icpc.global/"},
            {"label": "亚洲区中国区官网", "url": "https://icpc.pku.edu.cn/"},
        ],
        "cycle": "每年一届：网络赛 8—9 月 → 亚洲区域赛 9 月底—11 月 → EC Final 12 月 → World Finals 次年 4—6 月。" + CYCLE_NOTE,
        "grades": ["大一可冲", "建议大二", "建议大三大四"],
        "recognition": ["大厂校招", "国内保研", "硬核工程"],
        "directions": ["算法"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "算法竞赛天花板，3 人 1 机 5 小时。大一先打网络赛/校赛找队友，区域赛拿牌才是简历上的硬通货。",
    },
    {
        "id": "ccpc",
        "name": "CCPC 中国大学生程序设计竞赛",
        "short_name": "CCPC",
        "category": "algo",
        "official_url": "https://ccpc.io/",
        "notice_url": "https://ccpc.io/",
        "cycle": "每年一届：网络赛与区域赛多在 9—12 月，国赛（CCPC Final）常在 12 月前后。" + CYCLE_NOTE,
        "grades": ["大一可冲", "建议大二", "建议大三大四"],
        "recognition": ["大厂校招", "国内保研"],
        "directions": ["算法"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 4,
        "summary": "赛制与 ICPC 同源，名额比 ICPC 更友好，是国内校招与保研面试最常被追问的硬牌之一。",
    },
    {
        "id": "csp",
        "name": "CCF CSP 软件能力认证",
        "short_name": "CSP",
        "category": "algo",
        "official_url": "https://cspro.org/",
        "notice_url": "https://cspro.org/",
        "cycle": "每年约 3—5 次（近年多见于 5/6/9/12 月前后），以官网当期报名通知为准。",
        "grades": ["大一可冲", "建议大二"],
        "recognition": ["大厂校招", "国内保研"],
        "directions": ["算法"],
        "verdict": "强烈建议",
        "difficulty": 3,
        "effort": 2,
        "summary": "5 题 4 小时上机、满分 500。保研机试、考研复试、大厂笔试都认，是性价比极高的能力证明，建议大一暑假后首考。",
    },
    {
        "id": "gplt",
        "name": "中国高校计算机大赛 · 团体程序设计天梯赛（GPLT）",
        "short_name": "天梯赛",
        "category": "algo",
        "official_url": "https://gplt.patest.cn/",
        "notice_url": "https://gplt.patest.cn/regulation",
        "links": [
            {"label": "竞赛规程", "url": "https://gplt.patest.cn/regulation"},
            {"label": "拼题 A 练习集", "url": "https://pintia.cn/"},
        ],
        "cycle": "每年一届，常规春季（3—4 月）由各校组织选拔与参赛。" + CYCLE_NOTE,
        "grades": ["大一可冲"],
        "recognition": ["国内保研"],
        "directions": ["算法"],
        "verdict": "限时参与",
        "difficulty": 2,
        "effort": 2,
        "summary": "团体赛、重基础与协作，适合大一练手和建立校队归属。含金量低于 ICPC/CSP，别当主战场。",
    },
    {
        "id": "lanqiao",
        "name": "蓝桥杯全国软件和信息技术专业人才大赛",
        "short_name": "蓝桥杯",
        "category": "algo",
        "official_url": "https://dasai.lanqiao.cn/",
        "notice_url": "https://dasai.lanqiao.cn/",
        "cycle": "每年一届：省赛多在 4 月，国赛多在 5—6 月。" + CYCLE_NOTE,
        "grades": ["大一可冲"],
        "recognition": ["国内保研"],
        "directions": ["算法"],
        "verdict": "入门热身",
        "difficulty": 2,
        "effort": 2,
        "summary": "入门热身，高阶应转 ICPC/CSP。获奖面宽但区分度低，简历加成有限，体验一次即可。",
    },
    {
        "id": "kaggle",
        "name": "Kaggle Competitions",
        "short_name": "Kaggle",
        "category": "ai",
        "official_url": "https://www.kaggle.com/competitions",
        "notice_url": "https://www.kaggle.com/competitions",
        "cycle": "全年滚动上新；Featured / Research / Playground 三类并行，具体赛题截止时间以各赛题页为准。",
        "grades": ["大一可冲", "建议大二", "建议大三大四"],
        "recognition": ["美研科研", "大厂校招"],
        "directions": ["AI/ML"],
        "verdict": "强烈建议",
        "difficulty": 4,
        "effort": 4,
        "summary": "Featured（有奖金与正式榜单）≈ 硬通货；Research 学术导向、常与顶会合作，最适合美研；Playground 纯练手，别写进简历。",
    },
    {
        "id": "tianchi",
        "name": "阿里云天池竞赛",
        "short_name": "天池",
        "category": "ai",
        "official_url": "https://tianchi.aliyun.com/competition",
        "notice_url": "https://tianchi.aliyun.com/competition",
        "cycle": "全年滚动上新，具体赛题截止时间以赛题页为准。",
        "grades": ["大一可冲", "建议大二", "建议大三大四"],
        "recognition": ["大厂校招", "硬核工程"],
        "directions": ["AI/ML"],
        "verdict": "限时参与",
        "difficulty": 3,
        "effort": 4,
        "summary": "真实业务数据 + 中文生态，适合做工程化项目背书。按赛题价值挑一到两个打透，别贪多。",
    },
    {
        "id": "datafountain",
        "name": "DataFountain 数据科学竞赛平台",
        "short_name": "DataFountain",
        "category": "ai",
        "official_url": "https://www.datafountain.cn/",
        "notice_url": "https://www.datafountain.cn/",
        "cycle": "全年滚动上新（常年承接 CCF 大数据与计算智能大赛等赛事），具体以赛题页为准。",
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["国内保研", "大厂校招"],
        "directions": ["AI/ML"],
        "verdict": "限时参与",
        "difficulty": 3,
        "effort": 3,
        "summary": "国内数据科学赛事主阵地，CCF BDCI 等国家级赛题在此托管，适合保研加分与项目背书。",
    },
    {
        "id": "neurips-comp",
        "name": "NeurIPS Competition Track",
        "short_name": "NeurIPS 竞赛",
        "category": "ai",
        "official_url": "https://neurips.cc/",
        "notice_url": "https://neurips.cc/",
        "cycle": "每年一届：竞赛征集多在上半年，赛题多在夏秋开赛，会议在 12 月前后。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["美研科研"],
        "directions": ["AI/ML"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "顶会竞赛赛道，获奖方案常被邀请写 workshop 论文。美研/科研导向首选，但要投入整季算力与时间。",
    },
    {
        "id": "icml-comp",
        "name": "ICML Workshop Competitions",
        "short_name": "ICML 竞赛",
        "category": "ai",
        "official_url": "https://icml.cc/",
        "notice_url": "https://icml.cc/",
        "cycle": "每年一届：workshop 与竞赛多在春季公布、夏季开赛，会议在 7—8 月。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["美研科研"],
        "directions": ["AI/ML"],
        "verdict": "限时参与",
        "difficulty": 4,
        "effort": 4,
        "summary": "ICML 官方竞赛较少，主要以 workshop 挑战赛形式出现。关注当年官网征集，数量少但质量高。",
    },
    {
        "id": "kdd-cup",
        "name": "KDD Cup（ACM SIGKDD）",
        "short_name": "KDD Cup",
        "category": "ai",
        "official_url": "https://kdd.org/kdd-cup",
        "notice_url": "https://kdd.org/kdd-cup",
        "cycle": "每年一届，赛题多在春季公布、夏季收官，与 KDD 会议同期。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["美研科研", "大厂校招"],
        "directions": ["AI/ML"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "数据挖掘界“世界杯”，与顶会同期。拿到名次可直接写进论文与简历，团队需同时具备工程与建模能力。",
    },
    {
        "id": "csc-os",
        "name": "全国大学生计算机系统能力大赛 · 操作系统设计赛",
        "short_name": "OS 设计赛",
        "category": "systems",
        "official_url": "https://os.educg.net/",
        "notice_url": "https://cscc.educg.net/",
        "links": [
            {"label": "大赛总站", "url": "https://cscc.educg.net/"},
            {"label": "操作系统赛", "url": "https://os.educg.net/"},
        ],
        "cycle": "每年一届：报名多在 3—5 月，决赛多在 8—9 月。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["硬核工程", "国内保研", "美研科研"],
        "directions": ["系统底层"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "Systems / ML Infra 方向最对口的国赛。内核实现与功能挑战赛道直接产出可展示的系统工程能力。",
    },
    {
        "id": "csc-compiler",
        "name": "全国大学生计算机系统能力大赛 · 编译系统设计赛",
        "short_name": "编译系统赛",
        "category": "systems",
        "official_url": "https://compiler.educg.net/",
        "notice_url": "https://cscc.educg.net/",
        "links": [
            {"label": "大赛总站", "url": "https://cscc.educg.net/"},
            {"label": "编译系统赛", "url": "https://compiler.educg.net/"},
        ],
        "cycle": "每年一届：多在 4 月启动、9—10 月收官。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["硬核工程", "国内保研", "美研科研"],
        "directions": ["系统底层"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "编译器赛道，与系统能力大赛同源。难度高但对 PL / 系统方向是不可替代的硬核背书。",
    },
    {
        "id": "csc-db",
        "name": "全国大学生计算机系统能力大赛 · 数据库管理系统设计赛",
        "short_name": "数据库系统赛",
        "category": "systems",
        "official_url": "https://db.educg.net/",
        "notice_url": "https://cscc.educg.net/",
        "links": [
            {"label": "大赛总站", "url": "https://cscc.educg.net/"},
            {"label": "数据库系统赛", "url": "https://db.educg.net/"},
        ],
        "cycle": "每年一届：多在 4 月启动、7—9 月收官。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["硬核工程", "国内保研", "大厂校招"],
        "directions": ["系统底层"],
        "verdict": "强烈建议",
        "difficulty": 5,
        "effort": 5,
        "summary": "数据库内核赛道，最贴近大厂基础架构岗。想走存储 / 引擎方向的同学优先考虑。",
    },
    {
        "id": "csc-cpu",
        "name": "全国大学生计算机系统能力大赛 · CPU 设计赛（龙芯杯）",
        "short_name": "龙芯杯",
        "category": "systems",
        "official_url": "https://cpu.xtnl.org.cn/",
        "notice_url": "https://cscc.educg.net/",
        "links": [
            {"label": "大赛总站", "url": "https://cscc.educg.net/"},
            {"label": "CPU 设计赛", "url": "https://cpu.xtnl.org.cn/"},
        ],
        "cycle": "每年一届：报名多在 3—6 月，决赛多在 8 月。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["硬核工程", "国内保研"],
        "directions": ["系统底层"],
        "verdict": "限时参与",
        "difficulty": 5,
        "effort": 5,
        "summary": "体系结构方向最硬的赛道，需要数字电路与 Verilog 基础。投入巨大，但对芯片方向不可替代。",
    },
    {
        "id": "ciscn",
        "name": "全国大学生信息安全竞赛",
        "short_name": "信安赛",
        "category": "systems",
        "official_url": "http://www.ciscn.cn/",
        "notice_url": "http://www.ciscn.cn/",
        "cycle": "每年一届：作品赛报名多在 4—6 月、决赛多在 7—8 月；创新实践能力赛另有独立赛程。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["国内保研", "硬核工程", "大厂校招"],
        "directions": ["系统底层"],
        "verdict": "强烈建议",
        "difficulty": 4,
        "effort": 4,
        "summary": "分作品赛与创新实践能力赛两条线。安全方向国内第一梯队赛事，CTF 队伍可直接打实践能力赛。",
    },
    {
        "id": "cumcm",
        "name": "全国大学生数学建模竞赛（CUMCM）",
        "short_name": "国赛数模",
        "category": "math",
        "official_url": "https://www.mcm.edu.cn/",
        "notice_url": "https://www.mcm.edu.cn/",
        "links": [
            {"label": "竞赛官网", "url": "https://www.mcm.edu.cn/"},
            {"label": "报名管理系统", "url": "https://cumcm.cnki.net"},
        ],
        "cycle": "每年一届，固定 9 月（多为 9 月第二个周四 18:00 起连续 72 小时）；报名经学校教务统一报赛区。" + CYCLE_NOTE,
        "grades": ["大一可冲", "建议大二"],
        "recognition": ["国内保研", "美研科研"],
        "directions": ["数理建模", "AI/ML"],
        "verdict": "强烈建议",
        "difficulty": 3,
        "effort": 3,
        "summary": "CS 同学最容易拿国家级奖的正规赛事：3 人 3 天，编程手是核心。大一可先当论文手或编程手打一次。",
    },
    {
        "id": "mcm-icm",
        "name": "美国大学生数学建模竞赛（MCM/ICM）",
        "short_name": "美赛",
        "category": "math",
        "official_url": "https://www.contest.comap.org/undergraduate/contests/",
        "notice_url": "https://www.contest.comap.org/undergraduate/contests/",
        "links": [
            {"label": "COMAP 官方赛页", "url": "https://www.contest.comap.org/undergraduate/contests/"},
            {"label": "中文信息站", "url": "https://mcmicm.org.cn/"},
        ],
        "cycle": "每年一届，常规 1 月底—2 月初开赛，赛程约 96 小时。" + CYCLE_NOTE,
        "grades": ["大一可冲", "建议大二"],
        "recognition": ["美研科研", "国内保研"],
        "directions": ["数理建模", "AI/ML"],
        "verdict": "强烈建议",
        "difficulty": 3,
        "effort": 4,
        "summary": "全英文论文 + 4 天高强度，美研申请可写进 CV。报名涉及国际卡支付，建议走学校统一组织或可靠代报。",
    },
    {
        "id": "cmc",
        "name": "全国大学生数学竞赛（CMC）",
        "short_name": "CMC",
        "category": "math",
        "official_url": "https://www.cmathc.org.cn/",
        "notice_url": "https://www.cmathc.org.cn/",
        "links": [
            {"label": "竞赛官网", "url": "https://www.cmathc.org.cn/"},
            {"label": "中国数学会", "url": "https://www.cms.org.cn/"},
        ],
        "cycle": "每年一届：初赛（赛区赛）多在 10 月底—11 月初，决赛在次年 3—4 月。" + CYCLE_NOTE,
        "grades": ["建议大二", "建议大三大四"],
        "recognition": ["国内保研", "美研科研"],
        "directions": ["数理建模"],
        "verdict": "限时参与",
        "difficulty": 4,
        "effort": 3,
        "summary": "参赛对象为本科二年级及以上。纯数学基本功较量，对算法与 AI 方向是长线能力投资，大一先打牢高数线代。",
    },
]

CATALOG = _ENTRIES

_CATEGORY_NAMES = {c["key"]: c["name"] for c in CATEGORIES}


def category_name(key):
    return _CATEGORY_NAMES.get(key, key)


def get_entry(entry_id):
    for item in CATALOG:
        if item["id"] == entry_id:
            return item
    return None


def filter_catalog(entries=None, category=None, grade=None, recognition=None,
                   verdict=None, query=None, max_difficulty=None, max_effort=None):
    """按多维条件筛选图谱。空值表示不过滤。"""
    source = CATALOG if entries is None else entries
    keyword = query.strip().lower() if isinstance(query, str) and query.strip() else None
    result = []
    for item in source:
        if category and item["category"] != category:
            continue
        if grade and grade not in item["grades"]:
            continue
        if recognition and recognition not in item["recognition"]:
            continue
        if verdict and item["verdict"] != verdict:
            continue
        if max_difficulty is not None and item["difficulty"] > max_difficulty:
            continue
        if max_effort is not None and item["effort"] > max_effort:
            continue
        if keyword:
            haystack = " ".join([
                item["name"], item.get("short_name", ""), item.get("summary", ""),
                item.get("cycle", ""), " ".join(item.get("directions", [])),
            ]).lower()
            if keyword not in haystack:
                continue
        result.append(item)
    return result
