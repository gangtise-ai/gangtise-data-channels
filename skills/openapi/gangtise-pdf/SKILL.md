---
name: gangtise-pdf
description: 提交 PDF 解析任务并取回结果（OpenAPI file-parse）。
version: 0.1.0
author: Gangtise
metadata:
  category: openapi
---

# PDF 解析

**调用纪律**：具体参数以 **[references/pdf_parse.yaml](./references/pdf_parse.yaml)** 为准——文档已写全，请直接信任并 Read，**不要**用 `python … --help`、空跑试错或并行乱开脚本探路。不确定时先打开 reference，再按文档调用。

一个工具两个 action：`submit`（上传 PDF、拿 taskId）→ `result`（按 taskId 取回 Markdown）。与 MCP 工具 `pdf_parse` 同源。
