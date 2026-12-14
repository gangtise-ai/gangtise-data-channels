#!/usr/bin/env python3
"""Build skills/research-mcp/* from skills/research/* (MCP-dependent variants).

Does NOT modify skills/research/. Regenerates research-mcp SKILL.md and copies
references/assets; copies scripts/ but SKILL instructs agents to use MCP for data.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skills" / "research"
DST = ROOT / "skills" / "research-mcp"

# Primary MCP tools + supporting tools for each research skill
MCP_MAP: Dict[str, Dict[str, object]] = {
    "gangtise-one-pager": {
        "primary": ["stock_one_pager", "security"],
        "support": ["quote", "financial", "valuation", "main_business", "shareholder", "earning_forecast", "report", "announcement", "summary", "kb"],
        "summary": "公司一页通：先 MCP `stock_one_pager` 取文，再本地落盘/渲染；增强用 data/file/kb 工具。",
    },
    "gangtise-investment-logic": {
        "primary": ["investment_logic", "security"],
        "support": ["quote", "concept", "report"],
        "summary": "投资逻辑：调用 MCP `investment_logic`，禁止直连 agent OpenAPI。",
    },
    "gangtise-peer-comparison": {
        "primary": ["peer_comparison", "security"],
        "support": ["financial", "valuation", "quote"],
        "summary": "同业对比：调用 MCP `peer_comparison`。",
    },
    "gangtise-research-outline": {
        "primary": ["research_outline", "security"],
        "support": ["report", "summary", "kb"],
        "summary": "调研提纲：调用 MCP `research_outline`。",
    },
    "gangtise-theme-tracking": {
        "primary": ["theme_tracking"],
        "support": ["hot_topic", "concept", "quote", "opinion"],
        "summary": "主题晨晚报：调用 MCP `theme_tracking`，可辅以 hot_topic/concept。",
    },
    "gangtise-management-sentiment": {
        "primary": ["management_sentiment", "security"],
        "support": ["management_discuss", "qa", "report"],
        "summary": "管理层情绪：优先 MCP `management_sentiment`；原文可用 management_discuss/qa。",
    },
    "gangtise-market-review": {
        "primary": ["hot_topic", "quote", "security_clue"],
        "support": ["concept", "valuation", "industry_indicator", "opinion", "report", "summary"],
        "summary": "市场复盘：用 hot_topic/quote/security_clue/opinion 等 MCP 取数后按模块写报告。",
    },
    "gangtise-event-review": {
        "primary": ["hot_topic", "security_clue", "quote"],
        "support": ["opinion", "report", "announcement", "industry_indicator"],
        "summary": "事件点评：MCP 取热点/线索/行情与观点后成稿。",
    },
    "gangtise-investment-note": {
        "primary": ["security", "quote", "report", "kb"],
        "support": ["opinion", "summary", "financial"],
        "summary": "投资笔记：编排 security/quote/report/kb 等 MCP 工具。",
    },
    "gangtise-opinion-summarizer": {
        "primary": ["opinion", "get_chiefs"],
        "support": ["report", "summary", "kb"],
        "summary": "首席观点总结：MCP `opinion` / `get_chiefs`，勿跑原版取数脚本直连。",
    },
    "gangtise-thematic-investment": {
        "primary": ["concept", "hot_topic", "constituents"],
        "support": ["quote", "report", "opinion", "industry_indicator", "kb"],
        "summary": "主题投资深度研究：concept/hot_topic/constituents 等 MCP 编排。",
    },
    "gangtise-etf-analysis": {
        "primary": ["etf_header", "etf_components", "etf_share", "security"],
        "support": ["nav", "profile", "quote", "fund_flow"],
        "summary": "ETF 分析：fund 命名空间 etf_* / nav / profile MCP 工具取数后本地出报告。",
    },
    "gangtise-etf-flow": {
        "primary": ["etf_share", "etf_header", "holder_structure", "top_holders"],
        "support": ["nav", "security", "quote"],
        "summary": "ETF 资金流/持有人：MCP etf_share/holder_structure 等。",
    },
    "gangtise-fund-darkhorse": {
        "primary": ["security", "indicator", "nav", "manager", "portfolio"],
        "support": ["profile", "allocation", "holder_structure"],
        "summary": "黑马基金挖掘：fund 相关 MCP 工具筛选与取数。",
    },
    "gangtise-fund-picker": {
        "primary": ["security", "portfolio", "indicator", "nav"],
        "support": ["profile", "allocation", "stockpool"],
        "summary": "自选股选基：MCP fund 工具 + 可选 stockpool。",
    },
    "gangtise-chip": {
        "primary": ["quote", "security"],
        "support": ["fund_flow", "shareholder"],
        "summary": "筹码分布：MCP 取行情/相关数据后本地计算绘图。",
    },
    "gangtise-kline-chart": {
        "primary": ["quote", "security"],
        "support": ["fund_flow"],
        "summary": "K 线/技术面：MCP `quote` 取数后本地画图。",
    },
    "gangtise-comparable-company": {
        "primary": ["peer_comparison", "security", "valuation", "financial"],
        "support": ["quote", "main_business", "earning_forecast"],
        "summary": "可比公司看板：peer_comparison + valuation/financial MCP。",
    },
    "gangtise-stock-review": {
        "primary": ["security", "quote", "financial", "valuation"],
        "support": ["report", "announcement", "summary", "hot_topic", "security_clue"],
        "summary": "个股复盘：MCP 取数后本地图表与 HTML。",
    },
    "gangtise-stock-pool-barra": {
        "primary": ["stockpool", "quote", "security"],
        "support": ["financial", "valuation"],
        "summary": "自选股 Barra：stockpool + quote 等 MCP，本地归因计算。",
    },
    "gangtise-paper-trade": {
        "primary": ["quote", "security", "nav"],
        "support": ["fx"],
        "summary": "模拟盘：行情/净值走 MCP；账户状态仍用本地脚本逻辑（勿直连鉴权取数）。",
    },
    "gangtise-reverse-dcf": {
        "primary": ["financial", "earning_forecast", "valuation", "security"],
        "support": ["quote", "main_business"],
        "summary": "反向 DCF：MCP 取财务/预测后本地 Excel 模型。",
    },
    "gangtise-valuation-model": {
        "primary": ["financial", "earning_forecast", "valuation", "security", "quote"],
        "support": ["main_business", "report", "get_file"],
        "summary": "估值模型：MCP 取数后本地构建 Excel。",
    },
    "deep-research-report": {
        "primary": ["security", "quote", "financial", "report", "kb"],
        "support": ["opinion", "summary", "announcement", "industry_indicator", "concept", "web_search"],
        "summary": "深度研报：多 MCP 工具编排取数，本地 Word/长文生成。",
    },
    "financial-due-diligence": {
        "primary": ["financial", "valuation", "main_business", "shareholder", "security"],
        "support": ["announcement", "report", "summary", "kb", "earning_forecast"],
        "summary": "财务尽调：data/file/kb MCP 取数后本地分析与 HTML。",
    },
    "merrill-lynch-monitor": {
        "primary": ["industry_indicator", "quote", "fx"],
        "support": ["web_search"],
        "summary": "美林时钟月报：industry_indicator 等 MCP/EDB 取数后本地绘图成稿。",
    },
    "pe-deal-calc": {
        "primary": ["financial", "valuation", "security", "kb"],
        "support": ["report", "web_search", "peer_comparison"],
        "summary": "一级股权测算：MCP 取可比/财务后本地测算与报告。",
    },
}

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)

SKIP_COPY_NAMES = {".authorization", ".env", "__pycache__", ".DS_Store"}


def _parse_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    m = FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    meta: Dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta, text[m.end() :]


def _yaml_quote(s: str) -> str:
    if any(c in s for c in ':#{}[]&*?|>!%@`"\'\n'):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def build_skill_md(name: str, src_text: str) -> str:
    meta, body = _parse_frontmatter(src_text)
    info = MCP_MAP.get(name, {
        "primary": ["security", "quote"],
        "support": ["report", "kb"],
        "summary": "通过 Gangtise MCP 取数后按原流程交付。",
    })
    primary = list(info["primary"])  # type: ignore
    support = list(info["support"])  # type: ignore
    summary = str(info["summary"])

    desc = meta.get("description") or name
    # Soft rewrite description
    desc = re.sub(r"调用\s*Gangtise\s*OpenAPI[^。；]*[。；]?", "通过 Gangtise MCP 取数。", desc)
    desc = re.sub(r"直连\s*OpenAPI[^。；]*[。；]?", "通过 Gangtise MCP。", desc)
    if "MCP" not in desc:
        desc = f"【MCP 版】{desc} 依赖已配置的 Gangtise MCP，禁止直连 OpenAPI。"

    version = meta.get("version") or "1.0.0"
    author = meta.get("author") or "Gangtise"

    tools_primary = ", ".join(f"`{t}`" for t in primary)
    tools_support = ", ".join(f"`{t}`" for t in support)

    header = f"""---
name: {name}
description: {_yaml_quote(desc)}
version: {version}
author: {author}
metadata:
  category: research-mcp
  variant: mcp
  sourceSkill: "skills/research/{name}"
  homepage: "https://openapi.gangtise.com/"
  latestVersionUrl: "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/{name}.zip"
---

# {name}（MCP 依赖版）

> 本目录是 [`skills/research/{name}`](../research/{name}/) 的**异化版**：取数一律走 **Gangtise MCP**，不要再运行原版中带 `gts_auth` / OpenAPI 的取数脚本，也不要直连 `openapi.gangtise.com`。
> 原版 skill 仍保留，供 Hermes 等本地脚本路径使用。

## 前置条件

1. 客户端已启用 Gangtise MCP（远程推荐 `https://openapi.gangtise.com/application/mcp/`，headers：`accessKey` / `secretKey`）。
2. 默认 leaf 暴露下，直接按工具名调用（见下表）；若为 skill 暴露模式，则通过对应 `gangtise-*` skill 工具进入同名 function。
3. 工具结果中的「本次积分消耗」必须向用户转述。

## MCP 工具

| 角色 | 工具 |
|------|------|
| 主路径 | {tools_primary} |
| 增强/辅助 | {tools_support} |

{summary}

## 执行原则

1. **解析标的**：需要代码时先调 `security`（或用户已给标准代码则跳过）。
2. **取数**：只通过上表 MCP tools；参数缺失先追问，禁止臆造。
3. **本地加工**：图表、HTML/Excel/Word 渲染若本目录 `scripts/` 中存在**纯本地**脚本且不发起网络鉴权请求，可以运行；否则用宿主写文件/代码能力完成落盘。
4. **禁止**：`python3 …/skills/openapi/.../scripts/*.py`、本 skill 历史直连 OpenAPI 的取数入口、伪造积分或行情。

## 相对原版的流程说明

下列保留原版业务目标与交付物形态；凡原版写「运行某某脚本取数 / curl OpenAPI」处，均替换为上表 MCP 调用。原版详细板块结构、写作规范若仍需要，可读同级 `references/`（若有）或对照原版 skill（勿执行其鉴权取数脚本）。

---

"""
    # Strip auth / openapi-heavy preamble from body lightly
    cleaned = body
    cleaned = re.sub(
        r"(?ms)^## 前置条件（授权）\n.*?(?=^## )",
        "## 前置条件（授权）\n\n已迁移到上文「前置条件」：使用 MCP 凭据，不再使用 scripts/.authorization。\n\n",
        cleaned,
        count=1,
    )
    cleaned = re.sub(
        r"python3\s+skills/gangtise-[a-z0-9-]+/scripts/[^\s]+",
        "（改为调用对应 Gangtise MCP tool）",
        cleaned,
    )
    cleaned = re.sub(
        r"python3\s+scripts/[^\s]+",
        "（取数步骤改 MCP；仅本地渲染脚本可保留运行）",
        cleaned,
    )
    cleaned = re.sub(
        r"https://openapi\.gangtise\.com/[^\s)`\"]+",
        "`（经 Gangtise MCP，勿直连该 URL）`",
        cleaned,
    )
    return header + cleaned.lstrip()


def copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    def _ignore(dirpath: str, names: List[str]):
        skipped = set()
        for n in names:
            if n in SKIP_COPY_NAMES or n.endswith((".pyc", ".authorization")):
                skipped.add(n)
            if n == "SKILL.md":
                skipped.add(n)  # rewritten
        return skipped
    shutil.copytree(src, dst, ignore=_ignore)


def build_one(name: str) -> Path:
    src = SRC / name
    if not (src / "SKILL.md").is_file():
        raise FileNotFoundError(src / "SKILL.md")
    dst = DST / name
    copy_tree(src, dst)
    text = (src / "SKILL.md").read_text(encoding="utf-8")
    (dst / "SKILL.md").write_text(build_skill_md(name, text), encoding="utf-8")
    # Drop scripts that are clearly API-only auth helpers to reduce misuse
    scripts = dst / "scripts"
    if scripts.is_dir():
        for bad in ("gts_auth.py", "openapi_auth.py", "gts_runtime.py", "_launch.py"):
            p = scripts / bad
            if p.is_file():
                p.unlink()
    return dst


def build_all() -> List[str]:
    DST.mkdir(parents=True, exist_ok=True)
    names = sorted(p.name for p in SRC.iterdir() if p.is_dir() and not p.name.startswith("."))
    done = []
    for name in names:
        build_one(name)
        done.append(name)
    # index
    lines = [
        "# research-mcp",
        "",
        "MCP 依赖版 research skills。原版见 `skills/research/`。",
        "",
        "| Skill | 主 MCP tools |",
        "|-------|--------------|",
    ]
    for name in done:
        info = MCP_MAP.get(name, {})
        primary = ", ".join(f"`{t}`" for t in info.get("primary", ["security"]))  # type: ignore
        lines.append(f"| `{name}` | {primary} |")
    (DST / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return done


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", help="only build one skill")
    args = ap.parse_args()
    if args.skill:
        build_one(args.skill)
        print(f"built {args.skill}")
        return 0
    done = build_all()
    print(f"built {len(done)} research-mcp skills -> {DST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
