# 多平台插件能力矩阵与交付说明

本文是仓库落地版能力矩阵。异化 research skill 源在 [`skills/research-mcp/`](../skills/research-mcp/)；原版 [`skills/research/`](../skills/research/) 保留不动。远程 MCP：`https://openapi.gangtise.com/application/mcp/`。

## 硬约束

- research **不**收成 MCP tool（链路过长；不用 jobId 异步）。
- 插件挂 **research-mcp skill + Gangtise MCP**；无完整插件面的平台走 OBS skill + 安装语句。
- 积分：MCP 返回「本次积分消耗」；有 hooks 的平台另加 Pre/Post 警告。

## 总览

| 平台 | 官方扩展形态 | Skill | 挂 MCP | Hooks | 本仓库目录 | 程度 |
|------|-------------|-------|--------|-------|------------|------|
| 千问办公 | 技能 + 连接器 + 专家套件 | ZIP 上架 | 远程 HTTP 连接器 | 无 | [`qwenwork/`](qwenwork/) | 高 |
| WorkBuddy | Plugin | 插件内 skills/ | HTTP/stdio | 有 | [`workbuddy/`](workbuddy/) | 最高 |
| 豆包工作 | MCP+Skill+manifest | 单文件 SKILL | 公网 HTTPS | 无 | [`doubao/`](doubao/) | 中高 |
| WPS 灵犀 | 自定义 Skill + 连接器 | .skill | 连接器 UI | 无 | [`wps-lingxi/`](wps-lingxi/) | 中（安装语句包） |
| 百度搭子 | 技能 + 连接应用 + 套件 | 可发布 | HTTP/SSE | 无 | [`baidu-dumate/`](baidu-dumate/) | 高 |
| CodeX | Plugin | skills/ | mcp.json | 有（需信任） | [`codex/`](codex/) | 最高 |
| Claude Code | Plugin + marketplace | skills/ | .mcp.json | 有 | [`claude-code/`](claude-code/) | 最高 |
| Grok Build / Cursor | .cursor-plugin | skills/ | mcp.json | 有（含 MCP hooks） | [`cursor/`](cursor/) | 最高 |
| GitHub Copilot | Agent Plugins 1.0 | skills/ | mcp.json | 有（Copilot 目录） | [`github-copilot/`](github-copilot/) | 高 |
| Gemini CLI | Extensions | skills/ | gemini-extension.json | 有 | [`gemini/`](gemini/) | 高（偏 CLI） |

## 逐平台

### 千问办公

- 文档：[专家套件打包](https://docs.open.qwenwork.cn/zh/expert-kits/packaging)
- 交付：expert-kit（`.qwenwork-plugin` + skills + README/README_EN + icon）；`.mcp.json` 引用 Server Key **`gangtise-mcp`**；连接器单独 zip。
- 限制：套件只引用已上架 Server Key；MCP 上线前可先按该名联调。

### WorkBuddy

- 文档：[专家团](https://open.workbuddy.cn/docs/expert-team)
- 交付：专家团（agents + avatars 512² + skills + `.mcp.json` token 引导）；非 CodeBuddy 普通插件。

### 豆包工作

- 文档：https://open.doubao.com/apps-plugin/docs/overview/quick-start
- 交付：**仅 MCP 配置**（skill 附属文件限制过严，不发 research-mcp）。

### WPS 灵犀

- 文档：https://lingxi.wps.cn/official/docs · [Skill 封装](https://forum.wps.cn/topic/89113)
- 交付：MCP 已上线；research-mcp 技能包走 OBS；本目录仅为安装说明。

### 百度搭子

- 文档：https://cloud.baidu.com/doc/Dumate/s/fmtv6kp0x · [套件](https://cloud.baidu.cn/doc/Dumate/s/Mmszjeygh)
- 交付：专家套件 + connectors=`gangtise-mcp`；能否完整使用需与搭子侧联调。

### CodeX

- 文档：https://developers.openai.com/plugins/concepts/plugins · [Hooks](https://learn.chatgpt.com/docs/hooks)
- 交付：完整插件；hooks 需 `/hooks` 信任。

### Claude Code

- 文档：https://code.claude.com/docs/en/plugins/create
- 交付：完整插件 + marketplace 条目示例。

### Grok Build / Cursor

- 文档：Cursor/Grok plugins · hooks（含 before/afterMCPExecution）
- 交付：`.cursor-plugin` 完整包 + 积分 hooks；AK/SK 用 variables。

### GitHub Copilot

- 文档：https://docs.github.com/en/copilot/concepts/customizations/plugins
- 交付：Agent Plugins 1.0 + `com.github.copilot/hooks`；不做 JS Extensions。

### Gemini CLI

- 文档：https://geminicli.com/docs/extensions/writing-extensions/
- 交付：extension 目录，本地 `gemini extensions link`。

## 共用资产

| 路径 | 用途 |
|------|------|
| [`shared/mcp/gangtise.http.json`](shared/mcp/gangtise.http.json) | 远程 MCP 模板 |
| [`shared/hooks/`](shared/hooks/) | 积分警告 + **OBS 版本自检** |
| [`shared/version.json`](shared/version.json) | 插件/skills 版本清单（发布源） |
| [`shared/install/snippets.md`](shared/install/snippets.md) | 无插件平台安装语句 |

## 自更新 / 版本检查（支持单 skill 升级）

1. **OBS 清单**：`version.json` 含 `plugin_bundle`、`skills_research_mcp`，以及 **`skills.<name>.version` + `download_url`**（单包）。  
   URL：`https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json`  
   单包：`https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<name>.zip`
2. **MCP Resources**（推荐）：  
   - `gangtise://skills/research-mcp` — 总览  
   - `gangtise://skills/research-mcp/<name>` — 单 skill 版本与下载地址  
   - `gangtise://plugins/version` — 插件包版本  
3. **MCP Prompts**：`research-skills-guide`（搭配说明 + skill 列表）、`upgrade-research-skill`（按名给单包升级信息）。  
   样例与「为什么有 29 条 Resource」见 [MCP_RESOURCES_PROMPTS.md](MCP_RESOURCES_PROMPTS.md)。  
4. **SessionStart hook**：对比本地/远程 `VERSION.json`，列出**可单独升级**的 skill 及 download_url。  
5. HTTP `/health` 仍带总版本字段；**不再**往 `get_job_result` 塞版本。

发版：`package_plugins.py` 会从 research-mcp 的 SKILL.md 刷新 `skills` 表 → 上传 `version.json` + 各 `<skill>.zip`。

## OBS / obsproxy

OBS 对象前缀（桶 `gts-obs-static`）：

```text
obs://gts-obs-static/agent-manager/skills/research-mcp/<skill-name>.zip
obs://gts-obs-static/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip
obs://gts-obs-static/agent-manager/plugins/gangtise-research/version.json
obs://gts-obs-static/agent-manager/3rd-plugins/<channel-zip>
```

obsproxy：

```text
https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill-name>.zip
https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json
https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/
```

本地：`dist/agent-manager/{skills/research-mcp,plugins,3rd-plugins}/`。  
`python3 scripts/package_plugins.py && python3 scripts/upload_3rd_plugins.py`。  
用户安装说明：[CHANNELS.md](CHANNELS.md)。

## MCP leaf 工具速查（research-mcp 编排用）

默认 `MCP_TOOL_EXPOSURE=leaf`，工具名为下方 key（无 skill 前缀）。

| 命名空间 | 工具 |
|----------|------|
| data | security, quote, financial, valuation, fund_flow, concept, constituents, company_indicator, industry_indicator, main_business, shareholder, earning_forecast, fx |
| agent | stock_one_pager, investment_logic, peer_comparison, earnings_review, viewpoint_debate, theme_tracking, research_outline, stock_one_line_summary, hot_topic, security_clue, management_sentiment, expert_intel |
| file | report, summary, pamirs_summary, opinion, announcement, foreign_report, foreign_opinion, official_account, management_discuss, qa, report_image, investment_calendar, get_file, get_chiefs, get_institutions, get_industries, get_regions, get_announcement_types |
| fund | security, profile, allocation, portfolio, asset_size, holder_structure, top_holders, indicator, nav, manager, etf_header, etf_components, etf_share |
| bond | security, basic_info, quote, valuation, cash_flow, announcement, issuance, rating, … |
| kb | kb |
| private | private_record, private_meeting, private_cloud, stockpool, wechat_message |
| screener | screener |
| web | web_search |
| pdf | pdf_parse |
