"""research-mcp skill 目录：给 MCP Prompts 用的能力说明与触发场景。"""
from __future__ import annotations

from typing import Dict, List, TypedDict


class SkillProfile(TypedDict):
    title: str
    when: str
    does: str
    primary: List[str]
    not_for: str


# name -> profile（与 skills/research-mcp 对齐）
SKILL_PROFILES: Dict[str, SkillProfile] = {
    "gangtise-one-pager": {
        "title": "公司一页通",
        "when": "用户要「一页通 / 公司速览 / one-pager / 单票速览」、快速覆盖陌生标的基本面与逻辑。",
        "does": "调 MCP `stock_one_pager` 取结构化一页通，落盘 md/html；可再调 quote/financial/report 等增强。",
        "primary": ["stock_one_pager", "security"],
        "not_for": "不要用来做完整万字研报或一级投决测算。",
    },
    "gangtise-investment-logic": {
        "title": "投资逻辑",
        "when": "用户要「投资逻辑 / 核心逻辑 / 投资价值分析」、梳理个股或题材投资故事。",
        "does": "调 MCP `investment_logic` 取逻辑文本，必要时用 quote/concept/report 补充。",
        "primary": ["investment_logic", "security"],
        "not_for": "不做完整财务模型或一页通十板块全量交付。",
    },
    "gangtise-peer-comparison": {
        "title": "同业对比",
        "when": "用户要「同业对比 / 竞对 / 可比公司 / 赛道对标」。",
        "does": "调 MCP `peer_comparison`，辅以 valuation/financial/quote。",
        "primary": ["peer_comparison", "security"],
        "not_for": "不做一级股权条款测算（用 pe-deal-calc）。",
    },
    "gangtise-research-outline": {
        "title": "调研提纲",
        "when": "用户要「调研提纲 / 调研问题 / 路演提问清单」。",
        "does": "调 MCP `research_outline`；可用 report/summary/kb 增强问题深度。",
        "primary": ["research_outline", "security"],
        "not_for": "不是调研纪要本身（纪要用投资笔记或纪要类 file 工具）。",
    },
    "gangtise-theme-tracking": {
        "title": "主题跟踪（晨晚报）",
        "when": "用户跟踪某个**题材/主题**的晨报晚报、主题催化与标的池变化。",
        "does": "调 MCP `theme_tracking`（题材先解析 themeId），可辅 hot_topic/concept/opinion。",
        "primary": ["theme_tracking"],
        "not_for": "不是个股一页通；主题深度长文用 thematic-investment。",
    },
    "gangtise-management-sentiment": {
        "title": "管理层情绪",
        "when": "用户关注业绩会/路演/调研中管理层回应是否积极、确定、有无风险信号。",
        "does": "优先 `management_sentiment`；原文可用 management_discuss/qa/report。",
        "primary": ["management_sentiment", "security"],
        "not_for": "不做全市场复盘。",
    },
    "gangtise-market-review": {
        "title": "A 股市场全景复盘",
        "when": "用户要「今日/某日收盘复盘、市场晚报、热点+资金+机构声音」结构化日报。",
        "does": "编排 hot_topic/quote/security_clue/opinion/report 等，按 8 模块出 md/html。",
        "primary": ["hot_topic", "quote", "security_clue"],
        "not_for": "单票深度复盘用 stock-review；单事件短评用 event-review。",
    },
    "gangtise-event-review": {
        "title": "事件点评",
        "when": "用户要对热点事件、政策、公告做 800–1000 字投研短评/复盘。",
        "does": "用 hot_topic/security_clue/quote/opinion/announcement 取证后成稿。",
        "primary": ["hot_topic", "security_clue", "quote"],
        "not_for": "不做全市场八大模块晚报。",
    },
    "gangtise-investment-note": {
        "title": "投资笔记",
        "when": "用户要基于已有材料写客观纪要，或进一步要「非共识判断 / 情景概率 / 可证伪条件」。",
        "does": "编排 security/quote/report/kb；默认忠实材料，用户要求时再做深度判断。",
        "primary": ["security", "quote", "report", "kb"],
        "not_for": "不是自动出完整估值模型 Excel。",
    },
    "gangtise-opinion-summarizer": {
        "title": "首席观点总结",
        "when": "用户要总结/提炼首席分析师观点、某公司或主题的最新观点合集。",
        "does": "调 `opinion` / `get_chiefs`，可辅 report/summary/kb。",
        "primary": ["opinion", "get_chiefs"],
        "not_for": "不编造未取到的观点。",
    },
    "gangtise-thematic-investment": {
        "title": "主题投资深度研究",
        "when": "用户要 1–3 年中期主题机会：政策/技术/产业/资金多维深度报告。",
        "does": "concept/hot_topic/constituents + report/opinion/industry_indicator 等长编排。",
        "primary": ["concept", "hot_topic", "constituents"],
        "not_for": "日度主题晨晚报用 theme-tracking。",
    },
    "gangtise-etf-analysis": {
        "title": "指数/ETF 投资分析",
        "when": "用户给宽基/风格/行业主题指数，要投资亮点、逻辑、风险与跟踪 ETF 对比（HTML）。",
        "does": "etf_header/etf_components/etf_share/nav/profile 等取数后成报告。",
        "primary": ["etf_header", "etf_components", "etf_share", "security"],
        "not_for": "只看资金流用 etf-flow。",
    },
    "gangtise-etf-flow": {
        "title": "ETF 资金流与持有人",
        "when": "用户看某区间 ETF 净流入/流出、按跟踪指数汇总、持有人结构。",
        "does": "etf_share/etf_header/holder_structure/top_holders 等。",
        "primary": ["etf_share", "etf_header", "holder_structure", "top_holders"],
        "not_for": "完整指数投资叙事用 etf-analysis。",
    },
    "gangtise-fund-darkhorse": {
        "title": "黑马/绩优基金挖掘",
        "when": "用户要在主动权益/固收+/纯债/指增同类组里找排名跃升或持续绩优基金。",
        "does": "fund：security/indicator/nav/manager/portfolio 等筛选。",
        "primary": ["security", "indicator", "nav", "manager", "portfolio"],
        "not_for": "给定股票池选持仓重合基金用 fund-picker。",
    },
    "gangtise-fund-picker": {
        "title": "自选股一键选基",
        "when": "用户给股票池/题材/行业，要找出重仓这些股票的基金（主被动分列）。",
        "does": "portfolio/indicator/nav + 可选 stockpool。",
        "primary": ["security", "portfolio", "indicator", "nav"],
        "not_for": "不做全市场黑马挖掘。",
    },
    "gangtise-chip": {
        "title": "筹码分布",
        "when": "用户要 A 股筹码成本、获利盘/套牢盘、集中度、筹码峰等。",
        "does": "MCP 取行情相关数据后本地计算绘图。",
        "primary": ["quote", "security"],
        "not_for": "港股/未上市标的能力以 skill 说明为准。",
    },
    "gangtise-kline-chart": {
        "title": "K 线/技术面",
        "when": "用户指定股票要技术面、走势、画 K 线（约 1 月–2 年）。",
        "does": "`quote` 取数后本地画图与技术分析。",
        "primary": ["quote", "security"],
        "not_for": "不做基本面一页通。",
    },
    "gangtise-comparable-company": {
        "title": "可比公司数据看板",
        "when": "用户要自动找同业可比并出估值/财务 HTML 看板。",
        "does": "peer_comparison + valuation/financial 等，输出分组 HTML。",
        "primary": ["peer_comparison", "security", "valuation", "financial"],
        "not_for": "纯文字同业综述可先用 peer-comparison。",
    },
    "gangtise-stock-review": {
        "title": "个股快速复盘",
        "when": "用户要个股近期涨跌归因、催化、是否继续跟踪（HTML+图表）。",
        "does": "security/quote/financial/valuation + report/announcement/hot_topic 等。",
        "primary": ["security", "quote", "financial", "valuation"],
        "not_for": "全市场复盘用 market-review。",
    },
    "gangtise-stock-pool-barra": {
        "title": "自选股 Barra 归因",
        "when": "用户要对自选股池做 Barra 多因子归因（默认约 240 日）。",
        "does": "stockpool + quote 等取池与行情，本地归因。",
        "primary": ["stockpool", "quote", "security"],
        "not_for": "单票技术面用 kline-chart。",
    },
    "gangtise-paper-trade": {
        "title": "多资产模拟盘",
        "when": "用户要模拟买卖、多币种、基金净值/债券全价撮合（非实盘）。",
        "does": "行情/净值走 quote/security/nav；账户逻辑在 skill 本地脚本。",
        "primary": ["quote", "security", "nav"],
        "not_for": "禁止当作实盘交易通道。",
    },
    "gangtise-reverse-dcf": {
        "title": "反向 DCF",
        "when": "用户要从现价反推隐含增长/假设，做反向 DCF Excel。",
        "does": "financial/earning_forecast/valuation 取数后本地建模。",
        "primary": ["financial", "earning_forecast", "valuation", "security"],
        "not_for": "完整三表机构模型用 valuation-model。",
    },
    "gangtise-valuation-model": {
        "title": "机构级估值模型",
        "when": "用户要三表闭环 + DCF/相对估值/情景与敏感性的机构级 Excel。",
        "does": "financial/earning_forecast/valuation/quote 等取数后生成模型。",
        "primary": ["financial", "earning_forecast", "valuation", "security", "quote"],
        "not_for": "只要一页通或口头逻辑时不要上完整模型。",
    },
    "deep-research-report": {
        "title": "深度研报",
        "when": "用户要长篇/万字级深度研究报告（Word/长文）。",
        "does": "多工具编排 security/quote/financial/report/kb/opinion 等后本地成稿。",
        "primary": ["security", "quote", "financial", "report", "kb"],
        "not_for": "短平快一页通用 one-pager；注意积分与耗时。",
    },
    "financial-due-diligence": {
        "title": "上市公司财务尽调 (FDD)",
        "when": "用户要对上市公司做买方 FDD：盈利质量、杜邦、风险信号、综合评分与 HTML。",
        "does": "financial/valuation/main_business/shareholder 等全维取数后分析。",
        "primary": ["financial", "valuation", "main_business", "shareholder", "security"],
        "not_for": "一级交易条款测算用 pe-deal-calc。",
    },
    "merrill-lynch-monitor": {
        "title": "美林时钟月报",
        "when": "用户要中国经济美林投资时钟月度监测、宏观图与时钟定位。",
        "does": "industry_indicator/quote/fx 等 EDB 取数，绘图 + 框架成稿。",
        "primary": ["industry_indicator", "quote", "fx"],
        "not_for": "个股复盘场景。",
    },
    "pe-deal-calc": {
        "title": "一级股权投决测算",
        "when": "用户要一级增资/老股/多轮股权表、投前投后估值、价格体检与投决报告。",
        "does": "financial/valuation/security/kb + 可比，本地测算。",
        "primary": ["financial", "valuation", "security", "kb"],
        "not_for": "二级市场一页通或日度复盘。",
    },
}


def profile_for(name: str) -> SkillProfile:
    return SKILL_PROFILES.get(
        name,
        {
            "title": name,
            "when": "用户意图与该 research-mcp skill 名称/描述匹配时。",
            "does": "按该 skill 的 SKILL.md 编排 Gangtise MCP tools。",
            "primary": [],
            "not_for": "禁止直连 OpenAPI；禁止编造数据。",
        },
    )
