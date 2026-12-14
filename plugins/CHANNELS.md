# Gangtise 多渠道安装指南

这份指南说明如何在不同 AI Agent / 办公平台安装 Gangtise 投研能力（MCP + 可选 research-mcp 技能 / 专家套件）。  
MCP 协议与通用配置字段见 [MCP.md](MCP.md)。

---

**简单概括：**

> **先准备 Access Key / Secret Key，再按你使用的渠道完成安装。**  
> 多数渠道都可以把下文「给 AI 的安装指令」整段复制发给 Agent，让它帮你配好。

---

## 一、前置条件：获取 API 凭证

1. 登录 Gangtise AI 助手
2. 点击右上角 **OpenAPI** 按钮，进入 OpenAPI 主页
3. 点击 **申请开发者账号**，填写名称后立即开通
4. 在开发者后台获取 **Access Key** 和 **Secret Key**

> **安全提示：** 凭证请勿发到公开、共享或会被记录转发的对话里。下文指令里的 Key 请换成你自己的，且建议只在本机可信会话中粘贴。

完整工具 MCP 地址：

```text
https://openapi.gangtise.com/application/mcp/
```

统一下载目录：

```text
https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/
```

research-mcp 技能（整包 / 单包）：

```text
https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip
https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill-name>.zip
```

---

## 二、按渠道安装

每个渠道包含三块：**安装什么**、**怎么装**、**给 AI 的安装指令**（可直接复制发送）。

---

### 1. Cursor / Grok Build

**安装什么**

- 插件包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/cursor-plugin.zip  
  （内含 skills、`mcp.json`、hooks）
- 或仅配 MCP（不装插件也可先用取数能力），配置见 [MCP.md](MCP.md)

**怎么装**

1. 下载并解压 `cursor-plugin.zip`
2. 将插件目录放到 Cursor / Grok Build 可识别的 plugins 路径（例如本机 `~/.cursor/plugins/local/gangtise-research/`），或按平台 Marketplace / 本地插件导入流程安装
3. 配置插件变量或 MCP headers 中的 `accessKey` / `secretKey`
4. 重启或 Reload 插件后验证

**给 AI 的安装指令**

把下面整段发给 Cursor / Grok Build Agent（先换成你的 Key）：

```text
请帮我接入 Gangtise 投研能力：

1. 下载插件：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/cursor-plugin.zip
2. 解压并安装到本机 Cursor 本地插件目录（如 ~/.cursor/plugins/local/gangtise-research/），如目录已存在则覆盖更新。
3. 在 MCP 配置（~/.cursor/mcp.json 或项目 .cursor/mcp.json）中加入或合并：

{
  "mcpServers": {
    "gangtise-mcp": {
      "type": "streamableHttp",
      "url": "https://openapi.gangtise.com/application/mcp/",
      "headers": {
        "accessKey": "你的 Access Key",
        "secretKey": "你的 Secret Key"
      },
      "timeout": 60000
    }
  }
}

4. 配置完成后告诉我如何 Reload；然后用「帮我用 Gangtise 查一下贵州茅台最新行情」验证。
```

---

### 2. Claude Code

**安装什么**

- 插件包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/claude-code-plugin.zip

**怎么装**

1. 下载解压插件包
2. 用 Claude Code 的 `/plugin` 安装本地目录，或按 marketplace 添加本插件目录
3. 确保项目或用户级 `.mcp.json` 已配置 `gangtise-mcp`（插件内通常已带模板）
4. 填入 Access Key / Secret Key 后重启会话

**给 AI 的安装指令**

```text
请帮我安装 Gangtise Claude Code 插件并接入 MCP：

1. 下载：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/claude-code-plugin.zip
2. 解压到本地目录，并用 /plugin 安装该目录（或按 Claude Code 当前推荐的本地插件安装方式完成）。
3. 在用户或项目级 .mcp.json 中写入：

{
  "mcpServers": {
    "gangtise-mcp": {
      "type": "streamableHttp",
      "url": "https://openapi.gangtise.com/application/mcp/",
      "headers": {
        "accessKey": "你的 Access Key",
        "secretKey": "你的 Secret Key"
      },
      "timeout": 60000
    }
  }
}

4. 安装完成后回复「已就绪」，并用「用 Gangtise 搜索新能源汽车相关研报」验证。
```

---

### 3. Codex（CLI / Agent Plugins）

**安装什么**

- 插件包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/codex-plugin.zip  
  （面向 **Codex CLI / Agent Plugins**，不是 ChatGPT 桌面端连接器）

**怎么装**

1. 下载解压并按 Codex Agent Plugins 方式安装
2. 配置 MCP（`~/.codex/config.toml` 或插件内 `mcp.json`，写法以 Codex 文档为准）
3. 若启用 hooks：在 Codex 中执行 `/hooks` 审查并信任（插件更新 hooks 脚本后需重新审查）

**给 AI 的安装指令**

```text
请帮我安装 Gangtise Codex 插件：

1. 下载并解压：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/codex-plugin.zip
2. 按 Codex Agent Plugins 规范安装该目录。
3. 把 Gangtise MCP 配进 Codex（config.toml 或等价 MCP 配置），服务名 gangtise-mcp，url 为
   https://openapi.gangtise.com/application/mcp/
   headers 使用 accessKey / secretKey（我的 Key：Access Key=…，Secret Key=…）。
4. 如有 hooks，提醒我执行 /hooks 信任。
5. 用「帮我查一下宁德时代最新行情」验证。
```

**给 AI 的更新 / 重装指令**（用户已装过时用这段）

```text
我已经装过 Gangtise Codex 插件。请帮我原地覆盖更新到最新包，不要删掉我现有的 MCP 凭证：

1. 下载最新包：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/codex-plugin.zip
2. 解压到临时目录。
3. 定位本机已安装的 gangtise-research / Gangtise Codex 插件根目录
   （常见在 ~/.codex/ 下的 plugins，或以 PLUGIN_ROOT / 当前启用插件路径为准）。
4. 用新包内容覆盖该目录（至少覆盖 hooks/、skills/、VERSION.json、plugin 清单；
   保留我已配置好的 accessKey / secretKey / config.toml 中的 MCP 配置）。
5. 覆盖完成后，明确提醒我：必须在 Codex 里执行 /hooks，重新 Review 并 Trust
   （hooks 脚本变更后旧信任会失效或仍跑旧逻辑）。
6. 用「帮我查一下宁德时代最新行情」验证：
   - 能返回真实行情；
   - 不应再出现 Hook failed / invalid post-tool-use JSON output。
7. 若找不到旧安装目录，改为按官方 Agent Plugins 流程重新安装新包，并复用我现有 MCP 配置。
```

---

### 4. GitHub Copilot

**安装什么**

- 插件包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/github-copilot-plugin.zip

**怎么装**

1. 按 GitHub Copilot Agent Plugins 1.0 安装本地插件目录
2. 配置插件内 / 工作区 MCP，填入凭证
3. 重新加载 Copilot 会话后验证

**给 AI 的安装指令**

```text
请按 Agent Plugins 1.0 帮我安装 Gangtise：

1. 下载：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/github-copilot-plugin.zip
2. 解压并安装为 Copilot Agent Plugin。
3. 配置 MCP 服务 gangtise-mcp →
   https://openapi.gangtise.com/application/mcp/
   headers：accessKey / secretKey（我的 Key：…）。
4. 安装后告诉我如何确认插件已启用，并用「用 Gangtise 查茅台行情」验证。
```

---

### 5. Gemini CLI

**安装什么**

- 扩展包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/gemini-extension.zip

**怎么装**

1. 下载解压到本地目录
2. 在该目录执行：`gemini extensions link .`
3. 按扩展要求配置 `GTS_ACCESS_KEY` / `GTS_SECRET_KEY`（或扩展声明的等价变量）
4. 重启 Gemini CLI 后验证

**给 AI 的安装指令**

```text
请帮我安装 Gangtise Gemini CLI 扩展：

1. 下载并解压：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/gemini-extension.zip
2. 进入解压目录执行：gemini extensions link .
3. 配置环境变量或扩展所需的 GTS_ACCESS_KEY / GTS_SECRET_KEY（我提供：…）。
4. 完成后用「用 Gangtise 搜索 AI 算力相关研报」验证。
```

---

### 6. WorkBuddy（专家团）

**安装什么**

- 专家团包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/workbuddy-expert-team.zip  
  （主理人 + 个股/市场/主题/基金，内置 research-mcp skills，依赖 `gangtise-mcp`）

**怎么装**

1. 下载 zip，按 WorkBuddy「专家团」导入 / 上架流程安装（文档：https://open.workbuddy.cn/docs/expert-team）
2. 首次召唤专家团时，按引导卡片填写 Access Key / Secret Key 连接 MCP
3. 也可在「连接器 → 自定义连接器」手动填写与 [MCP.md](MCP.md) 相同的 url / headers

**给 AI 的安装指令**

```text
请帮我在 WorkBuddy 安装「岗升投研专家团」：

1. 下载：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/workbuddy-expert-team.zip
2. 按 WorkBuddy 专家团安装/导入流程完成安装（参考 https://open.workbuddy.cn/docs/expert-team）。
3. 连接 MCP：服务名 gangtise-mcp，url
   https://openapi.gangtise.com/application/mcp/
   headers 的 accessKey / secretKey 使用我提供的凭证（Access Key=…，Secret Key=…）。
   若出现专家团依赖引导卡片，按提示填写即可。
4. 安装后召唤该专家团，问：「帮我出一份贵州茅台的公司一页通」。
```

---

### 7. 千问办公（专家套件）

**安装什么**

- 专家套件：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/qwenwork-expert-kit.zip
- 连接器（若尚未上架）：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/qwenwork-connector-gangtise-mcp.zip  
  Server Key 约定为 **`gangtise-mcp`**

**怎么装**

1. 若连接器未上架：先在千问办公开放平台上传连接器包并完成审核/上架
2. 再上传专家套件；套件 `.mcp.json` 只引用已上架的 `gangtise-mcp`
3. 用户安装套件后授权连接器，填入 OpenAPI 凭证
4. 详情页文案以套件内 `README.md` / `README_EN.md` 为准

**给 AI 的安装指令**

```text
请协助我在千问办公接入岗升投研专家套件（你给出逐步操作清单即可，平台后台上传需我本人完成）：

1. 连接器包（Server Key = gangtise-mcp）：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/qwenwork-connector-gangtise-mcp.zip
2. 专家套件：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/qwenwork-expert-kit.zip
3. 顺序：先上架/启用连接器 gangtise-mcp，再安装专家套件并授权连接器。
4. 凭证：Access Key / Secret Key（我提供：…）。
5. 装好后我应如何验证？请给出一句可直接粘贴的测试提问。
```

---

### 8. 豆包工作（仅 MCP）

**安装什么**

- MCP 配置包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/doubao-mcp.zip  
  （本渠道不附带 research-mcp skill；Skill 附属文件限制过严）

**怎么装**

1. 下载 zip，打开其中的 `mcp.gangtise.json`
2. 把 `mcpServers.gangtise-mcp` 合并进豆包的 MCP 配置
3. 替换 Access Key / Secret Key 后保存并重启 / 重载

配置内容：

```json
{
  "mcpServers": {
    "gangtise-mcp": {
      "type": "streamableHttp",
      "url": "https://openapi.gangtise.com/application/mcp/",
      "headers": {
        "accessKey": "你的 Access Key",
        "secretKey": "你的 Secret Key"
      }
    }
  }
}
```

**给 AI 的安装指令**

```text
请帮我在豆包工作接入 Gangtise MCP（只要 MCP，不要装 skill 包）：

把下面配置合并进当前 MCP 配置，服务名 gangtise-mcp，并替换为我的真实凭证：

{
  "mcpServers": {
    "gangtise-mcp": {
      "type": "streamableHttp",
      "url": "https://openapi.gangtise.com/application/mcp/",
      "headers": {
        "accessKey": "你的 Access Key",
        "secretKey": "你的 Secret Key"
      }
    }
  }
}

配置文件也可参考：
https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/doubao-mcp.zip

完成后用「帮我用 Gangtise 查一下贵州茅台最新行情」验证。
```

---

### 9. WPS 灵犀

**安装什么**

- 平台侧：使用已上线的 Gangtise MCP 连接器
- 技能包（复杂投研流程）：  
  https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip  
  单包：`…/skills/research-mcp/<skill-name>.zip`
- 说明包：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/wps-lingxi-install.zip

**怎么装**

1. 在灵犀连接器中启用 / 授权 Gangtise MCP，填入凭证（若平台已托管授权则按平台流程）
2. 下载 research-mcp 整包或所需单包，按灵犀「自定义 Skill」导入
3. 验证一页通等长流程是否触发对应 skill

**给 AI 的安装指令**

```text
请帮我在 WPS 灵犀接好 Gangtise：

1. 确认已连接 Gangtise MCP（平台连接器）；若还要手写配置，url 为
   https://openapi.gangtise.com/application/mcp/
   headers：accessKey / secretKey（我的 Key：…）。
2. 下载并导入 research-mcp 技能整包：
   https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip
   （按灵犀自定义 Skill 的导入方式操作；需要的话也可只装单包，例如 gangtise-one-pager.zip）
3. 安装说明还可参考：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/wps-lingxi-install.zip
4. 完成后问我：「出一份贵州茅台的公司一页通」做验证。
```

---

### 10. 百度搭子 DuMate（专家套件）

**安装什么**

- 套件：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/dumate-expert-kit.zip  
  连接应用名约定为 **`gangtise-mcp`**（平台侧需已上架 / 可授权）

**怎么装**

1. 确认搭子侧连接应用 `gangtise-mcp` 可用（可用套件内 `connector.import.json` 对照）
2. 按 DuMate 套件规范上传 / 安装本 zip
3. 挂载入口智能体并授权连接应用
4. 与搭子侧联调确认技能与连接器是否完整生效

文档：https://cloud.baidu.com/doc/Dumate/s/Mmszjeygh

**给 AI 的安装指令**

```text
请协助我在百度搭子安装「岗升投研专家」套件：

1. 套件下载：
   https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/dumate-expert-kit.zip
2. 依赖连接应用名：gangtise-mcp；MCP url：
   https://openapi.gangtise.com/application/mcp/
   凭证：Access Key / Secret Key（我提供：…）。
3. 请按 DuMate 套件安装步骤列出我需要在控制台完成的操作；安装后入口智能体应能路由到套件内 research-mcp 技能。
4. 验证提问：「帮我出一份宁德时代的一页通」。
说明：若连接应用或套件校验失败，请明确指出可能卡在哪一步，方便我找搭子侧同事联调。
```

---

## 三、装好之后怎么用

| 你想做什么 | 怎么做 |
| :--- | :--- |
| 查行情、财务、公告、研报原文、观点片段 | 直接让 Agent 调 Gangtise MCP tools |
| 一页通、复盘、主题跟踪、ETF/基金分析、估值模型等 | 使用已安装的 research-mcp skill / 专家套件流程 |

验证例句（任意渠道通用）：

> 帮我用 Gangtise 搜索一下新能源汽车相关的研报

> 出一份贵州茅台的公司一页通

能返回真实数据，并看到「本次积分消耗」或等价 usage 信息，即代表打通。

---

## 四、常见问题

**Q：只配了 MCP，没有 skill，能用吗？**

- 可以。取数类问题只靠 MCP 即可。一页通增强、市场复盘成稿等长流程，建议再装 research-mcp 或对应专家套件/专家团。

**Q：给 AI 的安装指令里要不要贴真实 Key？**

- 仅在本机、可信、不会被同步到公开日志的会话里粘贴。否则先让 AI 写好占位配置，Key 由你在本地设置页填写。

**Q：单 skill 如何升级？**

- 下载  
  `https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill-name>.zip`  
  覆盖安装即可；或让已接入的 Agent 读取 MCP Resource `gangtise://skills/research-mcp/<name>`。

**Q：渠道包和 skill 包的总入口在哪？**

- 渠道：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/  
- 技能：https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/  
- 版本：https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json
