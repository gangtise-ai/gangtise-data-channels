# MCP Resources / Prompts 长什么样

本地验证命令（需本机 `gangtise-mcp` 已起，且配置了 AK/SK）：

```bash
# health 里也能看到总版本
curl -sS http://127.0.0.1:8000/health | jq .
```

下文样例来自实现 [`mcp/src/skill_catalog_surface.py`](../mcp/src/skill_catalog_surface.py) + [`mcp/src/skill_prompt_catalog.py`](../mcp/src/skill_prompt_catalog.py)。

按 [MCP 官方定义](https://modelcontextprotocol.io)：**Prompts** = 预置指令模板，告诉模型如何配合特定 Tools / Resources 工作（由 User/客户端选用）。本服务的 Prompt 面向 Agent：安装联动、选型、单包升级。

---

## 为什么 Resource 这么多？

`resources/list` 当前约 **29** 条，不是 29 套重复能力，而是：

| 数量 | URI | 作用 |
|------|-----|------|
| 1 | `gangtise://skills/research-mcp` | **总览**：所有 skill 的版本 + 单包 URL |
| 1 | `gangtise://plugins/version` | **插件包**总版本（与 OBS `version.json` 同源字段） |
| 27 | `gangtise://skills/research-mcp/<name>` | **每个 research-mcp skill 一条**，方便「只升级某一个」 |

设计取舍：

- 支持**单 skill 升级**时，客户端/Agent 需要能直接点开某一个 URI 拿到 `download_url`，所以每个 skill 单独挂一条 Resource。
- 若只保留总览 1 条，也能在 JSON 里带齐 27 个，但 list 里不可发现、也不利于「按名读资源」。
- 这些 Resource 都是 **JSON 元数据**（版本/下载地址），**不是**把 skill 正文或 zip 塞进 MCP。

日常用法建议：

1. 先读总览 `gangtise://skills/research-mcp`；
2. 需要升级某个时再读 `…/<name>`；
3. 或走 Prompt `upgrade-research-skill` / `research-skills-guide`。

---

## Resources：list 长什么样

每条大致字段：`uri` / `name` / `mimeType=application/json` / `description`。

示例（节选）：

```text
gangtise://skills/research-mcp
  name=research-mcp-skills-index
  desc=Gangtise research-mcp 技能总览：各 skill 版本号与单包下载地址…

gangtise://plugins/version
  name=plugin-bundle-version
  desc=插件包 / skills 总版本清单…

gangtise://skills/research-mcp/gangtise-one-pager
  name=gangtise-one-pager
  desc=research-mcp/gangtise-one-pager v1.9.22；单包下载与版本。主工具: stock_one_pager, security

…（其余 26 个 skill 同结构）
```

---

## Resources：read 正文

### 1) 总览 `gangtise://skills/research-mcp`

```json
{
  "plugin_bundle": "1.0.0",
  "skills_research_mcp": "1.0.0",
  "mcp_compat": "0.1.0",
  "version_url": "https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json",
  "skills_combined_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip",
  "skills_base_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/",
  "skill_count": 27,
  "skills": {
    "gangtise-one-pager": {
      "version": "1.9.22",
      "download_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/gangtise-one-pager.zip"
    }
  },
  "notes": "…",
  "upgrade_hint": "可按 skill 单独下载 zip 升级；… Resource URI gangtise://skills/research-mcp/<name>"
}
```

（真实响应里 `skills` 含全部 27 个。）

### 2) 单 skill `gangtise://skills/research-mcp/gangtise-one-pager`

```json
{
  "name": "gangtise-one-pager",
  "version": "1.9.22",
  "download_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/gangtise-one-pager.zip",
  "description": "…",
  "primary_tools": ["stock_one_pager", "security"]
}
```

### 3) 插件版本 `gangtise://plugins/version`

```json
{
  "plugin_bundle": "1.0.0",
  "skills_research_mcp": "1.0.0",
  "mcp_compat": "0.1.0",
  "version_url": "https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json",
  "skills_combined_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip",
  "skills_base_url": "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/",
  "released_at": "2026-04-09",
  "notes": "…"
}
```

OBS 对象前缀：`obs://gts-obs-static/agent-manager/skills/research-mcp/`（不要裸 `skills/`）。

---

## Prompts：有哪些（对齐官方「instruction templates」）

| name | title | 参数 | 何时用 |
|------|-------|------|--------|
| `research-skills-guide` | 投研任务：Tools 直取 vs Skill 编排 | 无 | 选怎么干活：直调 Tools 还是挂 skill |
| `upgrade-research-skill` | 获取 / 升级某个 research skill | `skill`（可选） | 按名取某个 skill 的 Resource/下载；省略则回落总览 |

能读到 Prompt，说明 MCP 已接上——正文**不再**讲如何配置 MCP。

核心分流：

1. **数据和文件获取** → 直接调对应 Tools  
2. **复杂业务场景** → 对照 skill 描述选型 → 读 Resource 获取该 skill → 按 skill 执行（取数仍用 Tools）

---

## Prompt 结构：`research-skills-guide`

```markdown
# Gangtise 投研任务指引

## 怎么用（先判任务类型）
1. 数据和文件获取 → 直接调用对应 Tools
2. 复杂业务场景 → 选 skill → 读 Resource → 安装/加载 → 按 SKILL.md 执行

## 场景速查（复杂业务才看）
| 场景 | skill |
| 一页通 / 公司速览 | gangtise-one-pager |
| … | … |

## Skill 说明
### 公司一页通（`gangtise-one-pager` v…）
- 场景 / 能力 / 常用 Tools / 不适用于
- Resource / 下载
```

以运行时 `prompts/get` 为准。

---

## Prompt：`upgrade-research-skill`（`skill=gangtise-one-pager`）

```markdown
# `gangtise-one-pager` — 公司一页通
- 场景 / 能力 / 常用 Tools / 不适用于

## 从 Resource 获取 / 升级
1. 读 gangtise://skills/research-mcp/gangtise-one-pager
2. 版本 + download_url
3. 解压覆盖同名目录 → 按 SKILL.md 执行
```

未传 `skill` 时附上与 `research-skills-guide` 相同的总览。

---

## 和 Tools 的关系（别混）

| 表面 | 数量级 | 干什么 |
|------|--------|--------|
| **Tools** | ~80+ leaf | 取数 / 取文件 |
| **Resources** | ~29 | skill 版本与下载元数据 |
| **Prompts** | 2 | 分流：直用 Tools vs 选 skill→Resource→执行 |

版本数据源：[`plugins/shared/version.json`](shared/version.json)。  
Skill 场景文案：[`mcp/src/skill_prompt_catalog.py`](../mcp/src/skill_prompt_catalog.py)。
