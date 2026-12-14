# 无完整插件面时的安装语句模板

适用于 WPS 灵犀等「可装 Skill + 可配连接器/MCP，但无第三方 plugin.zip」的平台。把下方整段交给 Agent 或按步骤手工执行。

OBS 代理根路径（打包后替换 `<skill>`）：

```text
https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill>.zip
```

合并包（可选）：

```text
https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip
```

## 安装语句（可粘贴）

```text
请帮我接入 Gangtise 投研能力，按以下步骤操作：

1) 配置 MCP / 连接器
- 名称：gangtise
- 类型：Streamable HTTP（或平台「HTTP MCP」）
- URL：https://openapi.gangtise.com/application/mcp/
- Headers：accessKey=<开放平台 Access Key>；secretKey=<开放平台 Secret Key>
（密钥在 https://open-platform.gangtise.com/ 账号设置中复制）

2) 安装 research-mcp 技能
- 下载：https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/combined/research-mcp-skills.zip
- 或按需下载单技能：https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill-name>.zip
- 按本平台方式安装自定义技能 / 导入到技能目录，并在当前项目中启用。

3) 自检
- 问：「用 Gangtise 查一下 600519.SH 的证券代码与最新行情」
- 再问：「出一份贵州茅台的公司一页通」（应触发 gangtise-one-pager / stock_one_pager）
- 确认回复里出现「本次积分消耗」或等价 usage 信息。

4) 版本与单 skill 升级
- 打开：https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json（含每个 skill 的 version / download_url）
- 单包：https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/<skill-name>.zip
- 若客户端支持 MCP Resources：读取 gangtise://skills/research-mcp 或 …/<skill>；或使用 Prompt research-skills-guide / upgrade-research-skill。
```
