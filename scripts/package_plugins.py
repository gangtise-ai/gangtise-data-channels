#!/usr/bin/env python3
"""Assemble plugins/* from shared assets + skills/research-mcp, and zip for OBS.

Usage:
  python3 scripts/build_research_mcp.py   # first
  python3 scripts/package_plugins.py
  python3 scripts/package_plugins.py --zip-only
"""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path
from typing import Iterable, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = ROOT / "plugins"
SHARED = PLUGINS / "shared"
RESEARCH_MCP = ROOT / "skills" / "research-mcp"
DIST = ROOT / "dist" / "plugins"  # 本地汇总；OBS 镜像见 DIST_*_OBS
SKILL_DIST = ROOT / "dist" / "skills" / "research-mcp"

PLUGIN_NAME = "gangtise-research"
PLUGIN_DESC = "Gangtise 投研：research-mcp skills + 远程 Gangtise MCP（可选积分 hooks）"
MCP_SERVER_KEY = "gangtise-mcp"
# OBS: obs://gts-obs-static/agent-manager/skills/research-mcp/
#      obs://gts-obs-static/agent-manager/3rd-plugins/
SKILLS_BASE_URL = (
    "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/"
)
PLUGINS_BASE_URL = "https://open.gangtise.com/obsproxy/agent-manager/plugins/"
THIRD_PLUGINS_BASE_URL = (
    "https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/"
)
VERSION_JSON = SHARED / "version.json"
DIST_SKILLS_OBS = ROOT / "dist" / "agent-manager" / "skills" / "research-mcp"
DIST_PLUGINS_OBS = ROOT / "dist" / "agent-manager" / "plugins"
DIST_3RD_OBS = ROOT / "dist" / "agent-manager" / "3rd-plugins"


def _skill_dirs() -> List[Path]:
    if not RESEARCH_MCP.is_dir():
        raise SystemExit(f"missing {RESEARCH_MCP}; run scripts/build_research_mcp.py first")
    return sorted(
        p for p in RESEARCH_MCP.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
    )


def _copy_skills(dest_skills: Path, *, single_file: bool = False) -> None:
    if dest_skills.exists():
        shutil.rmtree(dest_skills)
    dest_skills.mkdir(parents=True)
    for src in _skill_dirs():
        dst = dest_skills / src.name
        if single_file:
            dst.mkdir(parents=True)
            shutil.copy2(src / "SKILL.md", dst / "SKILL.md")
        else:
            shutil.copytree(
                src,
                dst,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", ".authorization", ".env", ".DS_Store"
                ),
            )


def _credit_warn_sh(hook_style: str) -> str:
    return (
        "#!/usr/bin/env bash\n"
        f"# GANGTISE_HOOK_STYLE={hook_style}\n"
        "set -euo pipefail\n"
        f"export GANGTISE_HOOK_STYLE={hook_style}\n"
        'ROOT="$(cd "$(dirname "$0")" && pwd)"\n'
        "if command -v python3 >/dev/null 2>&1; then\n"
        '  exec python3 "$ROOT/credit_warn.py"\n'
        "fi\n"
        'exec python "$ROOT/credit_warn.py"\n'
    )


def _copy_hooks(dest: Path, *, hook_style: str | None = None) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name in (
        "credit_warn.py",
        "credit_warn.sh",
        "update_check.py",
        "update_check.sh",
    ):
        src = SHARED / "hooks" / name
        if name == "credit_warn.sh" and hook_style:
            _write(dest / name, _credit_warn_sh(hook_style))
            dest.joinpath(name).chmod(0o755)
            continue
        if not src.is_file():
            continue
        shutil.copy2(src, dest / name)
        if name.endswith(".sh"):
            dest.joinpath(name).chmod(0o755)


def _parse_frontmatter_version(skill_md: Path) -> str:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return "1.0.0"
    end = text.find("\n---", 3)
    block = text[3:end] if end > 0 else ""
    for line in block.splitlines():
        if line.startswith("version:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'") or "1.0.0"
    return "1.0.0"


def sync_version_json() -> Path:
    """Refresh plugins/shared/version.json with per-skill version + download_url."""
    MCP_MAP: dict = {}
    try:
        import sys

        scripts_dir = str(ROOT / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from build_research_mcp import MCP_MAP as _MAP  # type: ignore

        MCP_MAP = _MAP
    except Exception:
        pass

    doc: dict
    if VERSION_JSON.is_file():
        doc = json.loads(VERSION_JSON.read_text(encoding="utf-8"))
    else:
        doc = {
            "plugin_bundle": "1.0.0",
            "skills_research_mcp": "1.0.0",
            "mcp_compat": "2.1.10",
        }
    doc["skills_base_url"] = SKILLS_BASE_URL
    doc["skills_combined_url"] = (
        f"{SKILLS_BASE_URL}combined/research-mcp-skills.zip"
    )
    doc["version_url"] = f"{PLUGINS_BASE_URL}gangtise-research/version.json"
    doc["plugins_dist_base"] = PLUGINS_BASE_URL
    doc["obs_skills_prefix"] = "agent-manager/skills/research-mcp/"
    doc["obs_plugins_prefix"] = "agent-manager/plugins/"
    skills: dict = {}
    for skill_dir in _skill_dirs():
        ver = _parse_frontmatter_version(skill_dir / "SKILL.md")
        info = MCP_MAP.get(skill_dir.name) or {}
        primary = list(info.get("primary") or [])
        skills[skill_dir.name] = {
            "version": ver,
            "download_url": f"{SKILLS_BASE_URL}{skill_dir.name}.zip",
            "primary_tools": primary,
            "summary": info.get("summary") or "",
        }
    doc["skills"] = skills
    # bump aggregate skills label to max individual if still default-ish
    VERSION_JSON.parent.mkdir(parents=True, exist_ok=True)
    VERSION_JSON.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return VERSION_JSON


def _copy_version(dest_root: Path) -> None:
    if not VERSION_JSON.is_file():
        sync_version_json()
    shutil.copy2(VERSION_JSON, dest_root / "VERSION.json")
    shutil.copy2(VERSION_JSON, dest_root / "version.json")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _mcp_http_obj() -> dict:
    return {
        "type": "streamableHttp",
        "url": "https://openapi.gangtise.com/application/mcp/",
        "headers": {
            "accessKey": "${GTS_ACCESS_KEY}",
            "secretKey": "${GTS_SECRET_KEY}",
        },
    }


def _hooks_claude_style(root_var: str) -> dict:
    """Claude / WorkBuddy / Codex style hooks.json wrapper."""
    credit = f'"${{{root_var}}}/hooks/credit_warn.sh"'
    update = f'"${{{root_var}}}/hooks/update_check.sh"'
    return {
        "hooks": {
            "SessionStart": [
                {
                    "hooks": [{"type": "command", "command": update}],
                }
            ],
            "PreToolUse": [
                {
                    "matcher": "mcp__.*|stock_one_pager|quote|opinion|report|hot_topic|financial|security",
                    "hooks": [{"type": "command", "command": credit}],
                }
            ],
            "PostToolUse": [
                {
                    "matcher": "mcp__.*|stock_one_pager|quote|opinion|report|hot_topic|financial|security",
                    "hooks": [{"type": "command", "command": credit}],
                }
            ],
        }
    }


def build_cursor() -> Path:
    root = PLUGINS / "cursor"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / ".cursor-plugin" / "plugin.json",
        json.dumps(
            {
                "name": PLUGIN_NAME,
                "version": "1.0.0",
                "description": PLUGIN_DESC,
                "author": {"name": "Gangtise"},
                "keywords": ["gangtise", "research", "mcp", "finance"],
                "variables": {
                    "type": "object",
                    "properties": {
                        "GTS_ACCESS_KEY": {
                            "type": "string",
                            "description": "Gangtise Access Key",
                        },
                        "GTS_SECRET_KEY": {
                            "type": "string",
                            "description": "Gangtise Secret Key",
                        },
                    },
                    "required": ["GTS_ACCESS_KEY", "GTS_SECRET_KEY"],
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _copy_version(root)
    _write(
        root / "mcp.json",
        json.dumps({"mcpServers": {"gangtise": _mcp_http_obj()}}, ensure_ascii=False, indent=2)
        + "\n",
    )
    _copy_hooks(root / "hooks", hook_style="cursor")
    _write(
        root / "hooks" / "hooks.json",
        json.dumps(
            {
                "version": 1,
                "hooks": {
                    "sessionStart": [{"command": "./hooks/update_check.sh"}],
                    "beforeMCPExecution": [{"command": "./hooks/credit_warn.sh"}],
                    "afterMCPExecution": [{"command": "./hooks/credit_warn.sh"}],
                    "preToolUse": [{"command": "./hooks/credit_warn.sh"}],
                    "postToolUse": [{"command": "./hooks/credit_warn.sh"}],
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / "README.md",
        "# Gangtise Cursor / Grok Build Plugin\n\n"
        "安装后配置插件变量 `GTS_ACCESS_KEY` / `GTS_SECRET_KEY`，启用 MCP 与 skills。\n"
        "Hooks：`sessionStart` 检查 OBS 版本；MCP/tool 前后积分提醒。\n"
        "版本文件：`VERSION.json`；远程：`version_url` 字段。\n",
    )
    return root


def build_claude() -> Path:
    root = PLUGINS / "claude-code"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / ".claude-plugin" / "plugin.json",
        json.dumps(
            {
                "name": PLUGIN_NAME,
                "version": "1.0.0",
                "description": PLUGIN_DESC,
                "author": {"name": "Gangtise"},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _copy_version(root)
    _write(
        root / ".mcp.json",
        json.dumps({"mcpServers": {"gangtise": _mcp_http_obj()}}, ensure_ascii=False, indent=2)
        + "\n",
    )
    _copy_hooks(root / "hooks", hook_style="agent-plugins")
    _write(
        root / "hooks" / "hooks.json",
        json.dumps(_hooks_claude_style("CLAUDE_PLUGIN_ROOT"), ensure_ascii=False, indent=2) + "\n",
    )
    _write(
        root / "marketplace.example.json",
        json.dumps(
            {
                "name": "gangtise-marketplace",
                "owner": {"name": "Gangtise"},
                "plugins": [
                    {
                        "name": PLUGIN_NAME,
                        "source": "./",
                        "description": PLUGIN_DESC,
                    }
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(root / "README.md", "# Gangtise Claude Code Plugin\n\n`/plugin install` 或 marketplace add 本目录。\n")
    return root


def build_workbuddy() -> Path:
    """WorkBuddy 专家团（非 CodeBuddy 普通插件）。"""
    root = PLUGINS / "workbuddy"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    agents = [
        "gangtise-research-team-lead",
        "equity-analyst",
        "market-reviewer",
        "theme-researcher",
        "fund-analyst",
    ]
    agent_src = SHARED / "workbuddy" / "agents"
    (root / "agents").mkdir(parents=True)
    for name in agents:
        shutil.copy2(agent_src / f"{name}.md", root / "agents" / f"{name}.md")

    avatars_src = SHARED / "avatars" / "workbuddy"
    (root / "avatars").mkdir(parents=True)
    for png in avatars_src.glob("*.png"):
        shutil.copy2(png, root / "avatars" / png.name)

    skills_paths = [f"./skills/{p.name}" for p in _skill_dirs()]
    plugin = {
        "name": "gangtise-research-team",
        "version": "1.0.0",
        "description": (
            "Gangtise research expert team: equity, market, theme and fund analysts "
            "orchestrated via Gangtise MCP and research-mcp skills"
        ),
        "author": {"name": "Gangtise", "email": "openapi@gangtise.com"},
        "agents": [f"./agents/{n}.md" for n in agents],
        "expertType": "team",
        "agentName": "gangtise-research-team-lead",
        "teamInfo": {
            "leadAgent": "gangtise-research-team-lead",
            "memberAgents": agents[1:],
        },
        "skills": skills_paths,
        "dependencies": {"mcpServers": "./.mcp.json"},
        "displayName": {"en": "Gangtise Research Team", "zh": "岗升投研专家团"},
        "profession": {"en": "Gangtise Research Team", "zh": "岗升投研专家团"},
        "displayDescription": {
            "en": (
                "Expert team using Gangtise MCP for equity one-pagers, market reviews, "
                "theme tracking and fund/ETF analysis with research-mcp skills."
            ),
            "zh": "基于岗升投研数据能力，专家团协作完成个股一页通、市场复盘、主题跟踪与基金筛选交付。",
        },
        "avatar": "avatars/team.png",
        "categoryId": "08-FinanceInvestment",
        "defaultInitPrompt": {
            "zh": "帮我出一份贵州茅台的公司一页通",
            "en": "Prepare a one-pager for Kweichow Moutai",
        },
        "plugin": "gangtise-research-team",
        "tags": [
            {"en": "Equity Research", "zh": "个股研究"},
            {"en": "Market Review", "zh": "市场复盘"},
            {"en": "Theme & Fund", "zh": "主题基金"},
        ],
        "quickPrompts": [
            {"zh": "帮我出一份贵州茅台的公司一页通", "en": "Prepare a one-pager for Kweichow Moutai"},
            {"zh": "写一份今日 A 股市场复盘", "en": "Write today's A-share market review"},
            {"zh": "最近哪些 ETF 资金净流入明显", "en": "Which ETFs saw strong net inflows recently"},
        ],
        "members": [
            {
                "id": "gangtise-research-team-lead",
                "name": {"en": "He", "zh": "何执舟"},
                "profession": {"en": "Chief Research Strategist", "zh": "首席投研策略官"},
                "avatar": "avatars/team-lead.png",
                "role": "lead",
            },
            {
                "id": "equity-analyst",
                "name": {"en": "An", "zh": "安衡"},
                "profession": {"en": "Equity Analyst", "zh": "个股研究员"},
                "avatar": "avatars/equity-analyst.png",
                "role": "member",
            },
            {
                "id": "market-reviewer",
                "name": {"en": "Wen", "zh": "闻澜"},
                "profession": {"en": "Market Strategist", "zh": "市场策略研究员"},
                "avatar": "avatars/market-reviewer.png",
                "role": "member",
            },
            {
                "id": "theme-researcher",
                "name": {"en": "Ji", "zh": "纪川"},
                "profession": {"en": "Thematic Researcher", "zh": "主题研究员"},
                "avatar": "avatars/theme-researcher.png",
                "role": "member",
            },
            {
                "id": "fund-analyst",
                "name": {"en": "Chu", "zh": "褚募"},
                "profession": {"en": "Fund Analyst", "zh": "基金分析师"},
                "avatar": "avatars/fund-analyst.png",
                "role": "member",
            },
        ],
    }
    _write(
        root / ".codebuddy-plugin" / "plugin.json",
        json.dumps(plugin, ensure_ascii=False, indent=2) + "\n",
    )
    _write(root / "setting.json", json.dumps({"agent": "gangtise-research-team-lead"}, indent=2) + "\n")
    _write(
        root / ".mcp.json",
        json.dumps(
            {
                "mcpServers": {
                    MCP_SERVER_KEY: {
                        "type": "http",
                        "url": "https://openapi.gangtise.com/application/mcp/",
                        "headers": {
                            "accessKey": "${GTS_ACCESS_KEY}",
                            "secretKey": "${GTS_SECRET_KEY}",
                        },
                        "x-workbuddy": {
                            "displayName": {"zh": "岗升投研 MCP", "en": "Gangtise MCP"},
                            "description": {
                                "zh": "连接后可调用行情、财务、公告研报、一页通等投研工具。",
                                "en": "Access quotes, financials, filings/reports and research tools.",
                            },
                            "icon": "./avatars/team.png",
                            "auth": {
                                "type": "token",
                                "tokenSchema": {
                                    "title": {"zh": "配置 Gangtise OpenAPI 凭证", "en": "Configure Gangtise API keys"},
                                    "description": {
                                        "zh": "在 Gangtise AI 助手 → OpenAPI 申请开发者账号后填写。",
                                        "en": "Get keys from Gangtise AI assistant → OpenAPI.",
                                    },
                                    "docUrl": "https://open.gangtise.com/",
                                    "docLabel": {"zh": "如何获取 Access Key?", "en": "How to get Access Key?"},
                                    "fields": [
                                        {
                                            "key": "GTS_ACCESS_KEY",
                                            "label": {"zh": "Access Key", "en": "Access Key"},
                                            "placeholder": {"zh": "请输入 Access Key", "en": "Enter Access Key"},
                                            "type": "password",
                                            "required": True,
                                        },
                                        {
                                            "key": "GTS_SECRET_KEY",
                                            "label": {"zh": "Secret Key", "en": "Secret Key"},
                                            "placeholder": {"zh": "请输入 Secret Key", "en": "Enter Secret Key"},
                                            "type": "password",
                                            "required": True,
                                        },
                                    ],
                                },
                            },
                        },
                    }
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _write(
        root / "README.md",
        "# 岗升投研专家团\n\n"
        "WorkBuddy 专家团：主理人调度个股 / 市场 / 主题 / 基金四名成员，"
        "依赖连接器 `gangtise-mcp`，并内置 research-mcp skills。\n\n"
        "安装后按提示填写 Access Key / Secret Key，即可开始「出一页通 / 写复盘 / 追主题 / 看 ETF」。\n",
    )
    return root


def build_codex() -> Path:
    root = PLUGINS / "codex"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / "plugin.json",
        json.dumps(
            {
                "$schema": "https://developers.openai.com/schemas/agent-plugins/1.0.0.json",
                "name": PLUGIN_NAME,
                "version": "1.0.0",
                "description": PLUGIN_DESC,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / ".codex-plugin" / "plugin.json",
        json.dumps(
            {"name": PLUGIN_NAME, "version": "1.0.0", "description": PLUGIN_DESC},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _copy_version(root)
    _write(
        root / "mcp.json",
        json.dumps({"mcpServers": {"gangtise": _mcp_http_obj()}}, ensure_ascii=False, indent=2)
        + "\n",
    )
    # Codex 官方注入 PLUGIN_ROOT（并兼容 CLAUDE_PLUGIN_ROOT）；勿用未文档化的 CODEX_PLUGIN_ROOT
    _copy_hooks(root / "hooks", hook_style="codex")
    _write(
        root / "hooks" / "hooks.json",
        json.dumps(_hooks_claude_style("PLUGIN_ROOT"), ensure_ascii=False, indent=2) + "\n",
    )
    _write(
        root / "README.md",
        "# Gangtise Codex Plugin\n\n"
        "安装后用 `/hooks` 审查并信任 hooks（SessionStart 更新检查 + 积分提醒）。\n",
    )
    return root


def build_copilot() -> Path:
    root = PLUGINS / "github-copilot"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / "plugin.json",
        json.dumps(
            {
                "$schema": "https://www.agentplugins.org/schemas/1.0.0/plugin.json",
                "name": PLUGIN_NAME,
                "version": "1.0.0",
                "description": PLUGIN_DESC,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _copy_version(root)
    _write(
        root / "mcp.json",
        json.dumps(
            {
                "$schema": "https://www.agentplugins.org/schemas/1.0.0/mcp.json",
                "mcpServers": {"gangtise": _mcp_http_obj()},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_hooks(root / "com.github.copilot" / "hooks", hook_style="agent-plugins")
    _write(
        root / "com.github.copilot" / "hooks" / "hooks.json",
        json.dumps(_hooks_claude_style("COPILOT_PLUGIN_ROOT"), ensure_ascii=False, indent=2)
        + "\n",
    )
    _write(root / "README.md", "# Gangtise GitHub Copilot Plugin (Agent Plugins 1.0)\n")
    return root


def build_gemini() -> Path:
    root = PLUGINS / "gemini"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / "gemini-extension.json",
        json.dumps(
            {
                "name": PLUGIN_NAME,
                "version": "1.0.0",
                "description": PLUGIN_DESC,
                "mcpServers": {
                    "gangtise": {
                        "httpUrl": "https://openapi.gangtise.com/application/mcp/",
                        "headers": {
                            "accessKey": "${GTS_ACCESS_KEY}",
                            "secretKey": "${GTS_SECRET_KEY}",
                        },
                    }
                },
                "contextFileName": "GEMINI.md",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _copy_skills(root / "skills")
    _copy_version(root)
    _copy_hooks(root / "hooks", hook_style="agent-plugins")
    _write(
        root / "hooks" / "hooks.json",
        json.dumps(_hooks_claude_style("extensionPath"), ensure_ascii=False, indent=2) + "\n",
    )
    shutil.copy2(SHARED / "memory" / "gangtise.md", root / "GEMINI.md")
    _write(
        root / "README.md",
        "# Gangtise Gemini CLI Extension\n\n"
        "`gemini extensions link .`\n\n"
        "SessionStart：OBS 版本检查；工具前后：积分提醒。\n",
    )
    return root


def build_qwenwork() -> Path:
    """千问办公专家套件（expert-kit）。MCP server key 假定已上架为 gangtise-mcp。"""
    root = PLUGINS / "qwenwork"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    skills = [f"./skills/{p.name}" for p in _skill_dirs()]
    icon_src = SHARED / "avatars" / "qwenwork" / "expert.png"
    (root / "avatars").mkdir(parents=True)
    if icon_src.is_file():
        shutil.copy2(icon_src, root / "avatars" / "expert.png")
    _write(
        root / ".qwenwork-plugin" / "plugin.json",
        json.dumps(
            {
                "name": "gangtise-research",
                "displayName": "岗升投研专家",
                "displayNameEn": "Gangtise Research Kit",
                "description": (
                    "覆盖公司一页通、市场复盘、主题跟踪、同业对比与 ETF/基金分析等投研工作流，"
                    "依赖已上架连接器 gangtise-mcp。"
                ),
                "version": "1.0.0",
                "author": {"name": "Gangtise"},
                "icon": "avatars/expert.png",
                "skills": skills,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / ".mcp.json",
        json.dumps({"mcpServers": {MCP_SERVER_KEY: {}}}, ensure_ascii=False, indent=2) + "\n",
    )
    _copy_skills(root / "skills")
    # 连接器单独包（上架用），不作为套件必需目录内容的一部分也可保留便于一并分发
    conn = root / "connector" / MCP_SERVER_KEY
    _write(
        conn / "connector.json",
        json.dumps(
            {
                "server_key": MCP_SERVER_KEY,
                "display_name": "Gangtise MCP",
                "display_name_cn": "岗升投研数据",
                "description": "Gangtise OpenAPI via remote MCP",
                "version": "1.0.0",
                "provider_name": "Gangtise",
                "category_code": "industrydata",
                "tags": ["金融", "投研", "数据"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        conn / ".mcp.json",
        json.dumps(
            {
                "mcpServers": {
                    MCP_SERVER_KEY: {
                        "type": "http",
                        "url": "https://openapi.gangtise.com/application/mcp/",
                        "auth_type": "api_key",
                    }
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        conn / "credential-config.json",
        json.dumps(
            {
                "credential_schema": {
                    "fields": [
                        {
                            "field_key": "access_key",
                            "label": "Access Key",
                            "required": True,
                            "help_text": "开放平台 Access Key",
                        },
                        {
                            "field_key": "secret_key",
                            "label": "Secret Key",
                            "required": True,
                            "help_text": "开放平台 Secret Key",
                        },
                    ]
                },
                "credential_mapping": [
                    {
                        "location": "header",
                        "header_name": "accessKey",
                        "value_template": "{access_key}",
                        "encoding": "none",
                    },
                    {
                        "location": "header",
                        "header_name": "secretKey",
                        "value_template": "{secret_key}",
                        "encoding": "none",
                    },
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / "README.md",
        "# 岗升投研专家\n\n"
        "面向买方研究员与投资助理的投研专家套件。安装后请确保已授权连接器 **gangtise-mcp**，"
        "即可用自然语言完成：\n\n"
        "- 公司一页通 / 投资逻辑 / 调研提纲\n"
        "- A 股市场复盘与事件点评\n"
        "- 主题晨晚报与主题深度\n"
        "- 同业对比、ETF/基金筛选与资金流\n\n"
        "## 如何使用\n\n"
        "1. 在千问办公安装本专家套件，并授权 `gangtise-mcp`。\n"
        "2. 直接提问，例如「出一份贵州茅台的一页通」「写今日市场复盘」。\n"
        "3. 简单查行情/公告可直接走 MCP；复杂交付由套件内技能编排。\n\n"
        "## 依赖\n\n"
        "- 连接器 Server Key：`gangtise-mcp`（须已在平台上架）\n"
        "- Gangtise OpenAPI Access Key / Secret Key\n",
    )
    _write(
        root / "README_EN.md",
        "# Gangtise Research Kit\n\n"
        "Expert kit for equity one-pagers, market reviews, theme tracking and fund/ETF analysis.\n\n"
        "Requires the published connector **gangtise-mcp** and your Gangtise OpenAPI keys.\n\n"
        "Ask in natural language, e.g. “Prepare a Moutai one-pager” or “Write today’s market review”.\n",
    )
    return root


def build_doubao() -> Path:
    """豆包：仅 MCP 配置（skill 限制过严，不打包 research-mcp）。"""
    root = PLUGINS / "doubao"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / "mcp.gangtise.json",
        json.dumps(
            {
                "mcpServers": {
                    MCP_SERVER_KEY: {
                        "type": "streamableHttp",
                        "url": "https://openapi.gangtise.com/application/mcp/",
                        "headers": {
                            "accessKey": "你的 Access Key",
                            "secretKey": "你的 Secret Key",
                        },
                    }
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / "README.md",
        "# 豆包 · Gangtise MCP\n\n"
        "豆包工作对 Skill 附属文件限制较严，本渠道仅提供 MCP 接入配置。\n\n"
        "将 `mcp.gangtise.json` 中的服务合并到豆包 MCP 配置，替换 Access Key / Secret Key 后即可调用投研工具。\n",
    )
    return root


def build_baidu() -> Path:
    """百度搭子专家套件，连接应用名 gangtise-mcp。"""
    root = PLUGINS / "baidu-dumate"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    skill_names = [p.name for p in _skill_dirs()]
    _write(
        root / ".claude-plugin" / "plugin.json",
        json.dumps(
            {
                "name": "gangtise-research",
                "displayName": "岗升投研专家",
                "version": "1.0.0",
                "description": (
                    "面向买方投研场景，串联 Gangtise MCP 取数与一页通/复盘/主题/基金等技能，"
                    "帮助研究员快速产出可核验的投研材料。"
                ),
                "author": {"name": "Gangtise"},
                "license": "MIT",
                "keywords": ["gangtise", "research", "finance"],
                "defaultEnabled": True,
                "entry": "gangtise-research-expert",
                "agents": [
                    {
                        "name": "gangtise-research-expert",
                        "displayName": "岗升投研专家",
                        "description": "编排 research-mcp 技能与 gangtise-mcp 连接应用",
                        "mode": "primary",
                        "prompt": "./agents/gangtise-research-expert.md",
                        "skills": skill_names,
                        "mcpServers": [],
                        "connectors": [MCP_SERVER_KEY],
                    }
                ],
                "skills": "./skills/",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    (root / "agents").mkdir(parents=True)
    shutil.copy2(
        SHARED / "dumate" / "agents" / "gangtise-research-expert.md",
        root / "agents" / "gangtise-research-expert.md",
    )
    _copy_skills(root / "skills")
    for skill_dir in (root / "skills").iterdir():
        if not skill_dir.is_dir():
            continue
        tests = skill_dir / "tests"
        tests.mkdir(exist_ok=True)
        _write(
            tests / "cases.json",
            json.dumps(
                {
                    "skill": skill_dir.name,
                    "version": "1.0.0",
                    "test_cases": [
                        {
                            "id": "TC001",
                            "name": "happy_path_mention",
                            "category": "happy_path",
                            "input": {"user_message": f"请使用 {skill_dir.name} 帮我处理投研任务"},
                            "expected": {"trigger_skill": True},
                        },
                        {
                            "id": "TC002",
                            "name": "negative_unrelated",
                            "category": "negative",
                            "input": {"user_message": "今天天气怎么样"},
                            "expected": {"trigger_skill": False},
                        },
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
        )
    _write(
        root / "connector.import.json",
        json.dumps(
            {
                "mcpServers": {
                    MCP_SERVER_KEY: {
                        "url": "https://openapi.gangtise.com/application/mcp/",
                        "type": "streamableHttp",
                        "headers": {
                            "accessKey": "你的 Access Key",
                            "secretKey": "你的 Secret Key",
                        },
                    }
                }
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )
    _write(
        root / "README.md",
        "# 岗升投研专家（百度搭子套件）\n\n"
        "1. 确保连接应用 **gangtise-mcp** 已上架/可授权（可用 `connector.import.json` 对照配置）。\n"
        "2. 安装本套件并挂载入口智能体。\n"
        "3. 用自然语言发起一页通、复盘、主题跟踪等任务。\n",
    )
    return root


def build_wps() -> Path:
    """WPS 灵犀：MCP 已上线，交付 research-mcp 安装说明（技能包走 OBS）。"""
    root = PLUGINS / "wps-lingxi"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    _write(
        root / "INSTALL.md",
        "# WPS 灵犀 · 安装 research-mcp\n\n"
        "灵犀侧 Gangtise MCP 已上线。复杂投研流程请安装 research-mcp 技能包：\n\n"
        "## 下载\n\n"
        f"- 整包：{SKILLS_BASE_URL}combined/research-mcp-skills.zip\n"
        f"- 单包：{SKILLS_BASE_URL}<skill-name>.zip\n"
        f"- 版本清单：{PLUGINS_BASE_URL}gangtise-research/version.json\n\n"
        "## 步骤\n\n"
        "1. 确认灵犀已连接 Gangtise MCP（平台连接器）。\n"
        "2. 下载整包或所需单包 zip，按灵犀自定义 Skill 方式导入。\n"
        "3. 验证：问「出一份贵州茅台的公司一页通」，应触发 `gangtise-one-pager`。\n"
        "4. 升级：优先只更新有变更的单个 zip；或读 MCP Resource "
        "`gangtise://skills/research-mcp/<name>`。\n",
    )
    _write(
        root / "README.md",
        "# WPS 灵犀\n\n"
        "本目录是安装说明包。技能实体在 OBS：\n"
        f"`{SKILLS_BASE_URL}`\n\n"
        "详见 [INSTALL.md](INSTALL.md)。\n",
    )
    return root


def zip_dir(src: Path, dest_zip: Path) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    if dest_zip.exists():
        dest_zip.unlink()
    with zipfile.ZipFile(dest_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in src.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(src.parent).as_posix())


def zip_skill(src: Path, dest_zip: Path) -> None:
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    if dest_zip.exists():
        dest_zip.unlink()
    with zipfile.ZipFile(dest_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in src.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(src.parent).as_posix())


def build_all_platforms() -> List[Path]:
    builders = [
        build_cursor,
        build_claude,
        build_workbuddy,
        build_codex,
        build_copilot,
        build_gemini,
        build_qwenwork,
        build_doubao,
        build_baidu,
        build_wps,
    ]
    return [b() for b in builders]


def zip_outputs(platforms: Sequence[Path]) -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    SKILL_DIST.mkdir(parents=True, exist_ok=True)
    DIST_SKILLS_OBS.mkdir(parents=True, exist_ok=True)
    DIST_3RD_OBS.mkdir(parents=True, exist_ok=True)
    (DIST_PLUGINS_OBS / "gangtise-research").mkdir(parents=True, exist_ok=True)

    # OBS 镜像：agent-manager/plugins/gangtise-research/version.json
    ver_src = SHARED / "version.json"
    if ver_src.is_file():
        (DIST / "gangtise-research").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ver_src, DIST / "gangtise-research" / "version.json")
        shutil.copy2(
            ver_src, DIST_PLUGINS_OBS / "gangtise-research" / "version.json"
        )
        shutil.copy2(ver_src, DIST_3RD_OBS / "version.json")

    # 需上架/分发的第三方渠道包 → agent-manager/3rd-plugins/
    third_names = {
        "qwenwork": "qwenwork-expert-kit.zip",
        "workbuddy": "workbuddy-expert-team.zip",
        "doubao": "doubao-mcp.zip",
        "baidu-dumate": "dumate-expert-kit.zip",
        "wps-lingxi": "wps-lingxi-install.zip",
        "cursor": "cursor-plugin.zip",
        "claude-code": "claude-code-plugin.zip",
        "codex": "codex-plugin.zip",
        "github-copilot": "github-copilot-plugin.zip",
        "gemini": "gemini-extension.zip",
    }

    for root in platforms:
        zip_dir(root, DIST / f"{root.name}.zip")
        zip_dir(root, DIST_PLUGINS_OBS / f"{root.name}.zip")
        out_name = third_names.get(root.name)
        if out_name:
            zip_dir(root, DIST_3RD_OBS / out_name)

    # per-skill + combined → agent-manager/skills/research-mcp/
    combined = SKILL_DIST / "combined"
    combined.mkdir(parents=True, exist_ok=True)
    obs_combined = DIST_SKILLS_OBS / "combined"
    obs_combined.mkdir(parents=True, exist_ok=True)
    staging = SKILL_DIST / "_staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    for skill in _skill_dirs():
        skill_zip = SKILL_DIST / f"{skill.name}.zip"
        zip_skill(skill, skill_zip)
        shutil.copy2(skill_zip, DIST_SKILLS_OBS / f"{skill.name}.zip")
        shutil.copytree(skill, staging / skill.name)
    combined_zip = combined / "research-mcp-skills.zip"
    zip_skill(staging, combined_zip)
    shutil.copy2(combined_zip, obs_combined / "research-mcp-skills.zip")
    # 整包也放一份到 3rd-plugins，方便灵犀等渠道发现
    shutil.copy2(combined_zip, DIST_3RD_OBS / "research-mcp-skills.zip")

    conn = PLUGINS / "qwenwork" / "connector" / MCP_SERVER_KEY
    if conn.is_dir():
        zip_dir(conn, DIST / "qwenwork-connector-gangtise-mcp.zip")
        zip_dir(conn, DIST_3RD_OBS / "qwenwork-connector-gangtise-mcp.zip")
    shutil.rmtree(staging, ignore_errors=True)


def update_sync_script() -> None:
    """Ensure research-mcp is a known category in sync_hermes_skills.py."""
    path = ROOT / "scripts" / "sync_hermes_skills.py"
    text = path.read_text(encoding="utf-8")
    if '"research-mcp"' in text or "'research-mcp'" in text:
        return
    old = 'CATEGORIES: Sequence[str] = ("openapi", "system", "tools", "research", "others")'
    new = 'CATEGORIES: Sequence[str] = ("openapi", "system", "tools", "research", "research-mcp", "others")'
    if old not in text:
        raise SystemExit("sync_hermes_skills.py CATEGORIES pattern not found")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip-only", action="store_true", help="only zip existing plugin dirs")
    ap.add_argument("--no-zip", action="store_true")
    ap.add_argument(
        "--sync-version-only",
        action="store_true",
        help="only refresh plugins/shared/version.json skill entries",
    )
    args = ap.parse_args()
    update_sync_script()
    if args.sync_version_only:
        path = sync_version_json()
        print(f"synced {path}")
        return 0
    # always refresh per-skill versions before packaging
    if RESEARCH_MCP.is_dir():
        sync_version_json()
    if args.zip_only:
        platforms = [
            PLUGINS / n
            for n in (
                "cursor",
                "claude-code",
                "workbuddy",
                "codex",
                "github-copilot",
                "gemini",
                "qwenwork",
                "doubao",
                "baidu-dumate",
                "wps-lingxi",
            )
            if (PLUGINS / n).is_dir()
        ]
    else:
        platforms = build_all_platforms()
        print("built:", ", ".join(p.name for p in platforms))
    if not args.no_zip:
        zip_outputs(platforms)
        print(f"zips -> {DIST} and {SKILL_DIST}")
    # top-level plugins README
    _write(
        PLUGINS / "README.md",
        "# Gangtise 多平台插件\n\n"
        "详见 [PLATFORM.md](PLATFORM.md)。\n\n"
        "生成：\n\n"
        "```bash\n"
        "python3 scripts/build_research_mcp.py\n"
        "python3 scripts/package_plugins.py\n"
        "```\n\n"
        "产物 zip：`dist/plugins/*.zip`，skill：`dist/skills/research-mcp/`"
        "（上传后经 `https://open.gangtise.com/obsproxy/skills/research-mcp/...` 分发）。\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
