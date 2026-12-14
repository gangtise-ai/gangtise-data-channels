"""MCP Resources + Prompts：research-mcp skill 目录、单 skill 版本与下载地址。

Resources（只读）：
  gangtise://skills/research-mcp          总览（含各 skill 版本）
  gangtise://skills/research-mcp/{name}   单 skill：version + download_url + 主工具
  gangtise://plugins/version              插件包版本清单

Prompts：
  research-skills-guide   建议搭配 skill 使用 MCP，并指引用 Resources 查版本/单包升级
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

from mcp.server import Server
from mcp.types import (
    GetPromptResult,
    Prompt,
    PromptArgument,
    PromptMessage,
    Resource,
    TextContent,
)
from pydantic import AnyUrl

from release_meta import release_meta
from skill_prompt_catalog import profile_for

SKILLS_SCHEME_PREFIX = "gangtise://skills/research-mcp"
PLUGINS_VERSION_URI = "gangtise://plugins/version"
DEFAULT_SKILLS_BASE = (
    "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/"
)

_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _version_json_path() -> Path:
    env = os.getenv("GANGTISE_VERSION_JSON")
    if env:
        return Path(env)
    return _repo_root() / "plugins" / "shared" / "version.json"


def _research_mcp_dir() -> Path:
    return _repo_root() / "skills" / "research-mcp"


def _load_version_doc() -> Dict[str, Any]:
    path = _version_json_path()
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except Exception:
        pass
    # fall back to release_meta fields only
    meta = release_meta()
    return {
        "plugin_bundle": meta.get("plugin_bundle"),
        "skills_research_mcp": meta.get("skills_research_mcp"),
        "mcp_compat": meta.get("mcp_version"),
        "version_url": meta.get("version_url"),
        "skills_combined_url": meta.get("skills_combined_url"),
        "skills_base_url": DEFAULT_SKILLS_BASE,
        "skills": {},
    }


def _parse_skill_md(path: Path) -> Dict[str, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except Exception:
        return {}
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}
    out: Dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _skills_from_disk() -> Dict[str, Dict[str, Any]]:
    base = _research_mcp_dir()
    if not base.is_dir():
        return {}
    skills: Dict[str, Dict[str, Any]] = {}
    for d in sorted(base.iterdir()):
        skill_md = d / "SKILL.md"
        if not d.is_dir() or not skill_md.is_file():
            continue
        meta = _parse_skill_md(skill_md)
        skills[d.name] = {
            "version": meta.get("version") or "0.0.0",
            "description": meta.get("description") or d.name,
        }
    return skills


def skills_catalog() -> Dict[str, Dict[str, Any]]:
    """name -> {version, download_url, description?, primary_tools?}"""
    doc = _load_version_doc()
    base = str(doc.get("skills_base_url") or DEFAULT_SKILLS_BASE).rstrip("/") + "/"
    declared = doc.get("skills") if isinstance(doc.get("skills"), dict) else {}
    disk = _skills_from_disk()
    names = sorted(set(declared) | set(disk))
    out: Dict[str, Dict[str, Any]] = {}
    for name in names:
        d_entry = declared.get(name) if isinstance(declared.get(name), dict) else {}
        disk_entry = disk.get(name) or {}
        version = (
            str(d_entry.get("version") or disk_entry.get("version") or doc.get("skills_research_mcp") or "1.0.0")
        )
        download = str(
            d_entry.get("download_url")
            or d_entry.get("download")
            or f"{base}{name}.zip"
        )
        out[name] = {
            "name": name,
            "version": version,
            "download_url": download,
            "description": d_entry.get("description") or disk_entry.get("description") or name,
            "primary_tools": d_entry.get("primary_tools") or disk_entry.get("primary_tools") or [],
        }
    return out


def skills_base_url() -> str:
    doc = _load_version_doc()
    return str(doc.get("skills_base_url") or DEFAULT_SKILLS_BASE).rstrip("/") + "/"


def catalog_overview() -> Dict[str, Any]:
    doc = _load_version_doc()
    skills = skills_catalog()
    return {
        "plugin_bundle": doc.get("plugin_bundle"),
        "skills_research_mcp": doc.get("skills_research_mcp"),
        "mcp_compat": doc.get("mcp_compat") or release_meta().get("mcp_version"),
        "version_url": doc.get("version_url") or release_meta().get("version_url"),
        "skills_combined_url": doc.get("skills_combined_url")
        or release_meta().get("skills_combined_url"),
        "skills_base_url": skills_base_url(),
        "skill_count": len(skills),
        "skills": {
            name: {
                "version": info["version"],
                "download_url": info["download_url"],
            }
            for name, info in skills.items()
        },
        "notes": doc.get("notes") or "",
        "upgrade_hint": (
            "可按 skill 单独下载 zip 升级；也可用 skills_combined_url 整包。"
            "查看单 skill 详情：Resources URI gangtise://skills/research-mcp/<name>"
        ),
    }


def list_skill_resources() -> List[Resource]:
    resources: List[Resource] = [
        Resource(
            uri=AnyUrl(SKILLS_SCHEME_PREFIX),
            name="research-mcp-skills-index",
            description=(
                "Gangtise research-mcp 技能总览：各 skill 版本号与单包下载地址。"
                "投研长流程请装对应 skill，取数走本 MCP tools。"
            ),
            mimeType="application/json",
        ),
        Resource(
            uri=AnyUrl(PLUGINS_VERSION_URI),
            name="plugin-bundle-version",
            description="插件包 / skills 总版本清单（OBS version.json 同源字段）。",
            mimeType="application/json",
        ),
    ]
    for name, info in skills_catalog().items():
        resources.append(
            Resource(
                uri=AnyUrl(f"{SKILLS_SCHEME_PREFIX}/{name}"),
                name=name,
                description=(
                    f"research-mcp/{name} v{info['version']}；"
                    f"单包下载与版本。主工具: {', '.join(info.get('primary_tools') or []) or '见 SKILL'}"
                ),
                mimeType="application/json",
            )
        )
    return resources


def read_skill_resource(uri: str) -> str:
    raw = unquote(str(uri)).rstrip("/")
    if raw == PLUGINS_VERSION_URI or raw == "gangtise://plugins/version":
        doc = _load_version_doc()
        meta = release_meta()
        payload = {
            "plugin_bundle": doc.get("plugin_bundle") or meta.get("plugin_bundle"),
            "skills_research_mcp": doc.get("skills_research_mcp") or meta.get("skills_research_mcp"),
            "mcp_compat": doc.get("mcp_compat") or meta.get("mcp_version"),
            "version_url": doc.get("version_url") or meta.get("version_url"),
            "skills_combined_url": doc.get("skills_combined_url") or meta.get("skills_combined_url"),
            "skills_base_url": skills_base_url(),
            "released_at": doc.get("released_at"),
            "notes": doc.get("notes") or "",
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    if raw == SKILLS_SCHEME_PREFIX or raw == f"{SKILLS_SCHEME_PREFIX}/":
        return json.dumps(catalog_overview(), ensure_ascii=False, indent=2)

    prefix = SKILLS_SCHEME_PREFIX + "/"
    if raw.startswith(prefix):
        name = raw[len(prefix) :].strip("/")
        if "/" in name or not name:
            raise ValueError(f"未知 resource: {uri}")
        skills = skills_catalog()
        if name not in skills:
            raise ValueError(f"未知 skill: {name}")
        return json.dumps(skills[name], ensure_ascii=False, indent=2)

    raise ValueError(f"未知 resource: {uri}")


def list_skill_prompts() -> List[Prompt]:
    return [
        Prompt(
            name="research-skills-guide",
            title="投研任务：Tools 直取 vs Skill 编排",
            description=(
                "Agent 指令：简单取数/取文件直接调 Tools；复杂业务场景按下方 skill 描述选型，"
                "从 Resource 获取该 skill，再按 skill 执行。含场景速查与 27 个 skill 说明。"
            ),
            arguments=[],
        ),
        Prompt(
            name="upgrade-research-skill",
            title="获取 / 升级某个 research skill",
            description=(
                "按 skill 名给出功能与场景、Resource URI、download_url，"
                "用于安装或单包升级后按该 skill 执行任务。"
            ),
            arguments=[
                PromptArgument(
                    name="skill",
                    description="skill 目录名，如 gangtise-one-pager；省略则返回选型总览",
                    required=False,
                )
            ],
        ),
    ]


def _workflow_section() -> List[str]:
    return [
        "## 怎么用（先判任务类型）",
        "",
        "1. **数据和文件获取**（查行情、财务、公告、研报原文、观点片段、证券代码解析等）",
        "   → **直接调用对应 Tools**，不必挂 skill。",
        "",
        "2. **复杂业务场景**（一页通增强、复盘成稿、调研提纲、ETF 分析报告、估值模型、尽调等）",
        "   → 对照下方 skill 描述，**选 1 个合适 skill**",
        f"   → 读 Resource `{SKILLS_SCHEME_PREFIX}/<name>` 拿到版本与 `download_url`",
        "   → 确保该 skill 已安装（没有则按 URL 下载/覆盖安装）",
        "   → **按该 skill 的 SKILL.md 编排**，需要取数时再调 Tools",
        "",
        "约束：禁止编造行情/财务/观点；工具返回的「本次积分消耗」须转述给用户；",
        "不要把整段长研报做成一次 tool 调用——复杂交付走 skill。",
        "",
    ]


def _skill_catalog_section(overview: Dict[str, Any]) -> List[str]:
    lines = [
        "## 场景速查（复杂业务才看）",
        "",
        "| 场景 | skill |",
        "|------|-------|",
        "| 一页通 / 公司速览 | `gangtise-one-pager` |",
        "| 投资逻辑 | `gangtise-investment-logic` |",
        "| 同业对比（文字） | `gangtise-peer-comparison` |",
        "| 可比公司数据看板 | `gangtise-comparable-company` |",
        "| 调研提纲 | `gangtise-research-outline` |",
        "| 主题晨晚报 | `gangtise-theme-tracking` |",
        "| 主题深度长文 | `gangtise-thematic-investment` |",
        "| 市场全景复盘 | `gangtise-market-review` |",
        "| 单事件短评 | `gangtise-event-review` |",
        "| 个股复盘 | `gangtise-stock-review` |",
        "| 首席观点总结 | `gangtise-opinion-summarizer` |",
        "| 管理层交流情绪 | `gangtise-management-sentiment` |",
        "| 投资笔记 / 判断 | `gangtise-investment-note` |",
        "| 指数/ETF 投资分析 | `gangtise-etf-analysis` |",
        "| ETF 资金流 / 持有人 | `gangtise-etf-flow` |",
        "| 黑马 / 绩优基金 | `gangtise-fund-darkhorse` |",
        "| 按股票池选基 | `gangtise-fund-picker` |",
        "| 筹码分布 | `gangtise-chip` |",
        "| K 线技术面 | `gangtise-kline-chart` |",
        "| 自选股 Barra | `gangtise-stock-pool-barra` |",
        "| 模拟盘 | `gangtise-paper-trade` |",
        "| 反向 DCF | `gangtise-reverse-dcf` |",
        "| 估值模型 Excel | `gangtise-valuation-model` |",
        "| 深度研报 | `deep-research-report` |",
        "| 财务尽调 FDD | `financial-due-diligence` |",
        "| 美林时钟月报 | `merrill-lynch-monitor` |",
        "| 一级股权投决 | `pe-deal-calc` |",
        "",
        f"Resource 总览：`{SKILLS_SCHEME_PREFIX}`　"
        f"（skills 包版本 `{overview.get('skills_research_mcp')}`）",
        "",
        "## Skill 说明",
        "",
        "选定 skill 后：`read_resource` → "
        f"`{SKILLS_SCHEME_PREFIX}/<name>` → 安装/加载 → 按 SKILL.md 执行。",
        "",
    ]
    skills = overview.get("skills") or {}
    catalog = skills_catalog()
    for name in sorted(catalog.keys()):
        info = catalog[name]
        prof = profile_for(name)
        ver = info.get("version") or (skills.get(name) or {}).get("version") or "?"
        tools = ", ".join(f"`{t}`" for t in (prof.get("primary") or info.get("primary_tools") or []))
        lines.extend(
            [
                f"### {prof['title']}（`{name}` v{ver}）",
                "",
                f"- 场景：{prof['when']}",
                f"- 能力：{prof['does']}",
                f"- 常用 Tools：{tools or '见 SKILL.md'}",
                f"- 不适用于：{prof['not_for']}",
                f"- Resource：`{SKILLS_SCHEME_PREFIX}/{name}`",
                f"- 下载：{info.get('download_url')}",
                "",
            ]
        )
    return lines


def _guide_text() -> str:
    overview = catalog_overview()
    lines = ["# Gangtise 投研任务指引", ""]
    lines.extend(_workflow_section())
    lines.extend(_skill_catalog_section(overview))
    return "\n".join(lines)


def _upgrade_text(skill: str) -> str:
    skills = skills_catalog()
    if skill not in skills:
        known = ", ".join(sorted(skills))
        return f"未知 skill `{skill}`。已知：{known}\n\n请改用 Prompt `research-skills-guide` 选型。"
    info = skills[skill]
    prof = profile_for(skill)
    tools = ", ".join(f"`{t}`" for t in (prof.get("primary") or info.get("primary_tools") or []))
    return "\n".join(
        [
            f"# `{skill}` — {prof['title']}",
            "",
            f"- 场景：{prof['when']}",
            f"- 能力：{prof['does']}",
            f"- 常用 Tools：{tools or '见 SKILL.md'}",
            f"- 不适用于：{prof['not_for']}",
            "",
            "## 从 Resource 获取 / 升级",
            "",
            f"1. 读 `{SKILLS_SCHEME_PREFIX}/{skill}`",
            f"2. 当前版本：`{info['version']}`",
            f"3. 下载：{info['download_url']}",
            "4. 解压覆盖同名 skill 目录后加载",
            "5. 按该 skill 的 SKILL.md 执行；取数用上面的 Tools；转述积分",
            "",
            "只需更新这一个 skill，不必动其它 skill。",
        ]
    )


def get_skill_prompt(name: str, arguments: Optional[Dict[str, str]] = None) -> GetPromptResult:
    args = arguments or {}
    if name == "research-skills-guide":
        text = _guide_text()
        return GetPromptResult(
            description="简单取数用 Tools；复杂业务选 skill → Resource → 按 skill 执行",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(type="text", text=text),
                )
            ],
        )
    if name == "upgrade-research-skill":
        skill = (args.get("skill") or "").strip()
        if not skill:
            text = (
                "未指定 skill。先对照下面总览选型，"
                f"或读 Resource `{SKILLS_SCHEME_PREFIX}`。\n\n"
                + _guide_text()
            )
        else:
            text = _upgrade_text(skill)
        return GetPromptResult(
            description=f"获取/升级 skill：{skill or 'overview'}",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(type="text", text=text),
                )
            ],
        )
    raise ValueError(f"未知 prompt: {name}")


def register_skill_catalog_surface(server: Server) -> None:
    """在 MCP Server 上注册 Resources + Prompts。"""

    @server.list_resources()
    async def _list_resources() -> List[Resource]:
        return list_skill_resources()

    @server.read_resource()
    async def _read_resource(uri: AnyUrl) -> str:
        return read_skill_resource(str(uri))

    @server.list_prompts()
    async def _list_prompts() -> List[Prompt]:
        return list_skill_prompts()

    @server.get_prompt()
    async def _get_prompt(
        name: str, arguments: Optional[Dict[str, str]] = None
    ) -> GetPromptResult:
        return get_skill_prompt(name, arguments)
