# Gangtise 多平台插件

- 渠道安装（用户向）：[CHANNELS.md](CHANNELS.md)
- MCP 接入（开发者向）：[MCP.md](MCP.md)
- 平台能力矩阵：[PLATFORM.md](PLATFORM.md)
- Resources / Prompts：[MCP_RESOURCES_PROMPTS.md](MCP_RESOURCES_PROMPTS.md)

生成与上传：

```bash
python3 scripts/build_research_mcp.py   # 如需刷新 skills/research-mcp
python3 scripts/package_plugins.py
python3 scripts/upload_3rd_plugins.py   # → obs://gts-obs-static/agent-manager/3rd-plugins/ 等
```

obsproxy 入口：https://open.gangtise.com/obsproxy/agent-manager/3rd-plugins/
