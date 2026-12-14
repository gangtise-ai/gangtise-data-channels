# Gangtise MCP 接入 AI Agent 指南

这份指南说明如何将 Gangtise MCP（Model Context Protocol）接入 AI Agent，让 Agent 直接获得投研数据工具调用能力。

---

**简单概括：**

> **配置一次 MCP，Agent 就可以按需发现并调用 Gangtise 投研数据工具，无需手动阅读接口文档、编写调用代码。**

---

## 一、MCP 和 Agent 的关系

MCP（Model Context Protocol）是一种标准化协议，它让 AI Agent 以统一的方式发现和调用外部工具。和传统的 OpenAPI 方式相比：

| 方式 | Agent 需要做什么 | 稳定性 |
| :--- | :--- | :--- |
| OpenAPI 文档 | 阅读文档，理解参数，自行组织 HTTP 调用 | 依赖 Agent 对文档的理解 |
| **MCP** | 自动发现工具列表，直接调用 | 标准化协议，稳定可靠 |

完整工具 MCP 接入后，Agent 会自动识别 Gangtise 提供的全部工具；渐进式披露 MCP 则会按任务发现相关工具。两种方式都可以直接用自然语言驱动，不需要关心背后的接口细节。目前 Gangtise MCP 覆盖的能力包括：

| 分类 | 典型能力 |
| :--- | :--- |
| 行情数据 | A股/港股/美股/指数日K、分钟K、实时行情、复权因子 |
| 财务数据 | 三大财务报表、主营构成、盈利预测、数据指标查询 |
| 公告研报 | A股/港股/美股公告、内外资研报、机构观点查询与下载 |
| 知识库检索 | 语义检索研报、观点、纪要内容片段，支持溯源 |
| 会议纪要 | 纪要列表与下载、我的会议、录音速记、路演/调研/策略会 |
| 主题题材 | 题材基本信息、板块成分股 |
| 私域数据 | 自选股股票池、群消息、AI 云盘 |
| 投研分析 | 一页通、投资逻辑、同业对比、业绩点评、观点PK、估值分析 |

不需要逐个记住工具名称，直接用自然语言描述需求，Agent 会自动匹配对应能力。

### 渐进式披露 MCP

如果 Agent 不适合一次加载全部工具，可以使用 **渐进式披露 MCP**。它仍然通过标准 MCP 协议提供 Gangtise 能力，但会根据 Agent 当前的任务按需发现和加载工具，减少初始工具列表的数量和上下文占用。适合希望保留 Gangtise 多领域能力、同时降低工具选择干扰的场景。

渐进式披露 MCP 与完整工具 MCP 使用同一套 Gangtise API 凭证和权限体系，调用方式也相同。主要差异如下：

| 接入方式 | 工具发现方式 | 适用场景 |
| :--- | :--- | :--- |
| 完整工具 MCP | 连接后展示全部可用工具 | 需要频繁跨多个投研领域调用，或希望直接查看完整工具目录 |
| **渐进式披露 MCP** | 根据任务按需发现和加载工具 | 不希望初始加载过多工具，或希望减少 Agent 工具选择干扰 |

使用渐进式披露时，直接向 Agent 描述目标即可，例如“查询英伟达最新行情并分析估值”。Agent 会先发现相关能力，再调用所需工具；无需手动选择工具名称。实际可用工具仍受账号权限、套餐和接口开通情况限制。

---

## 二、前置条件：获取 API 凭证

1. 登录 Gangtise AI 助手
2. 点击右上角 **OpenAPI** 按钮，进入 OpenAPI 主页
3. 点击 **申请开发者账号**，填写名称后立即开通
4. 在开发者后台获取 **Access Key** 和 **Secret Key**

---

## 三、接入方式

接入方式如下，适用于所有支持 MCP 的 Agent 平台（Claude Code、Cursor、Codex、WorkBuddy 等）：

### 配置文件接入

在 AI Agent 的 MCP 配置文件中加入以下内容（以 Claude Code 的 `.mcp.json` 为例）。如果希望使用完整工具 MCP，配置如下：

```json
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
```

服务名建议统一为 **`gangtise-mcp`**（与千问办公 / 百度搭子 / WorkBuddy 等已上架或约定连接器名一致）。部分本地插件历史配置可能仍写 `gangtise`，二者指向同一端点即可，不要混用两套凭证。

**不想手动改配置文件？** 把上面这段 JSON（换成你自己的 Access Key / Secret Key）连同「帮我加到 mcp 配置里」一起发给 AI Agent，Agent 会自动完成写入，无需手动操作。

> **安全提示：** Access Key / Secret Key 是账号凭证，请勿在公开、共享或会被记录转发的对话环境中粘贴。建议仅在本机可信的 Agent 会话中配置。

### 渐进式披露 MCP 配置

将 MCP 服务地址改为渐进式披露端点，并建议使用单独的服务名称，避免与完整工具 MCP 配置混淆：

```json
{
  "mcpServers": {
    "gangtise-mcp-progressive": {
      "type": "streamableHttp",
      "url": "https://openapi.gangtise.com/application/mcp/progressive",
      "headers": {
        "accessKey": "你的 Access Key",
        "secretKey": "你的 Secret Key"
      },
      "timeout": 60000
    }
  }
}
```

其中，`url` 使用完整工具同域下的 progressive 路径：`https://openapi.gangtise.com/application/mcp/progressive`（若网关另有对外域名，以开放平台当期公告为准）。`accessKey` / `secretKey` 请替换为自己的开发者账号凭证，不要将真实凭证提交到代码仓库或写入公开文档。若同时配置完整工具 MCP 和渐进式披露 MCP，请使用不同的服务名称；日常使用时选择一种即可。

不同平台的配置文件位置可能不同，常见的有：

- **Claude Code**：用户级 MCP 配置或项目根目录 `.mcp.json`（以官方文档为准）
- **Cursor / Grok Build**：`~/.cursor/mcp.json`（全局）或项目 `.cursor/mcp.json`；也可安装本仓库 Cursor 插件
- **VS Code**：`.vscode/mcp.json`
- **Codex**：`~/.codex/config.toml`（TOML 格式，写法参考 Codex 文档）
- **WorkBuddy**：自定义连接器，或专家团包内 `.mcp.json` 引导填写凭证（见 [CHANNELS.md](CHANNELS.md)）
- **其他 Agent 平台**：参考对应平台的 MCP 配置文档；各渠道安装包见 [CHANNELS.md](CHANNELS.md)

#### 核心字段说明

| 字段 | 说明 |
| :--- | :--- |
| `type` | 一般为 `streamableHttp`（部分客户端写作 `http`） |
| `url` | 完整工具 MCP：`https://openapi.gangtise.com/application/mcp/`；渐进式：`…/mcp/progressive` |
| `headers.accessKey` | API 凭证中的 Access Key |
| `headers.secretKey` | API 凭证中的 Secret Key |
| `timeout` | 请求超时（毫秒），长研报类任务可酌情加大 |

### WorkBuddy 自定义连接器接入

如果你使用 WorkBuddy，也可以在「连接器」页面点击右上角 **「自定义连接器」**，按上文配置文件接入中的 `url` 和 `headers` 字段手动填写；或直接安装「岗升投研专家团」按引导授权。

完成后，WorkBuddy 内的 AI Agent 即可按配置调用 Gangtise 的完整或渐进式披露投研数据工具，验证方式见第四章。

---

## 四、验证是否接入成功

配置完成后，直接让 Agent 执行一个简单任务即可验证：

> 帮我用 Gangtise 搜索一下新能源汽车相关的研报

也可以针对第一节列出的能力分类逐个测试，例如：

- 「帮我查一下贵州茅台的最新行情」（行情数据）
- 「用 Gangtise 知识库搜索 AI 算力」（知识库检索）
- 「帮我生成一份宁德时代的一页通」（投研分析）

如果 Agent 能直接返回数据结果，即代表 MCP 接入成功。使用渐进式披露 MCP 时，首次调用可能先进行工具发现，再返回最终结果；这是正常的按需加载过程。

---

## 五、和 Gangtise Skill 的关系

Gangtise 同时提供 **MCP** 和 **Skill** 两种接入方式，它们的定位不同：

| | MCP | Skill |
| :--- | :--- | :--- |
| 协议 | 标准 MCP 协议 | 本地脚本 + SKILL.md |
| 安装 | 配置文件加几行 JSON | 下载 Skill 包 + 配置鉴权 |
| 适用场景 | 任何支持 MCP 的 Agent；渐进式披露适合不希望一次加载过多工具的场景 | Claude Code、WorkBuddy 等支持 Skill 的平台 |
| 优势 | 标准化，跨平台通用 | 封装更完善，支持文件下载等 |

两种方式可以同时使用，互不冲突。

---

## 六、常见问题

**Q：配置后 Agent 找不到工具？**

- 确认 JSON 格式正确（注意逗号、引号）
- 重启 Agent 或重新加载配置
- 确认 Access Key / Secret Key 没有过期

**Q：调用报鉴权错误？**

- 检查 `headers` 中的 `accessKey` 和 `secretKey` 是否正确
- 确认开发者账号状态正常

**Q：渐进式披露 MCP 和完整工具 MCP 应该选哪个？**

- 需要一次查看并跨多个投研领域调用工具时，选择完整工具 MCP
- 不希望 Agent 初始加载过多工具，或希望减少工具选择干扰时，选择渐进式披露 MCP
- 两种方式使用相同的 API 凭证和权限体系，通常配置其中一种即可

**Q：渐进式披露 MCP 首次调用时没有立即显示工具，是否异常？**

- 渐进式披露 MCP 会先根据任务发现相关工具，再执行调用；首次请求可能比后续请求多一个工具发现步骤
- 如果最终仍无法返回结果，请检查端点是否为 `https://openapi.gangtise.com/application/mcp/progressive`（或开放平台公告的现行 progressive 地址），并重新加载 Agent 的 MCP 配置

---

## 七、各渠道安装包

Cursor / Claude Code / WorkBuddy 专家团 / 千问办公套件 / 豆包 MCP / 灵犀 / 百度搭子等下载与安装步骤，见 **[CHANNELS.md](CHANNELS.md)**。
