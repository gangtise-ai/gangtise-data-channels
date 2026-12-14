# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-fund/references/strategy_operation.md
# Regenerate: python3 scripts/generate.py
# 基金投资策略与运作要点（Open API · fund/strategy-operation）

## 简介

从公募基金**招募说明书**与**定期报告**（季报 / 中报 / 年报）中提取投资策略与运作要点：长期怎么投、本期做了什么、管理人怎么看、接下来怎么做；每条要点附原文摘录。一只基金一份公告一条记录，结果按公告发布时间倒序。脚本：`scripts/strategy_operation.py`。

成功返回后按 **5 积分 / 次**计费。试用 / Plan 基础版约前溯 6 个月，正式 / Plan 高级版约前溯 1 年（以开放平台账号权限为准）。

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--securities` | 是 | 基金代码 / 简称 / 拼音，逗号分隔；亦可传 `.csv`。与其他 fund 脚本相同，**自动解析为 `fundCodeList`**；场外基金请直接传 `.OF` |
| `-sd` / `--start-date` | 否 | 公告发布时间起：`yyyy-MM-dd` 或 `yyyy-MM-dd HH:mm:ss` |
| `-ed` / `--end-date` | 否 | 公告发布时间止 |
| `--announcement-type` | 否 | `prospectus`（招募说明书）或 `periodicReport`（定期报告）；亦接受「招募说明书」「定期报告」等中文。不传返回全部 |
| `--from` | 否 | 分页偏移，从 `0` 开始，默认 `0` |
| `--size` | 否 | 单页**公告**条数，最多 `100`，默认 `20` |
| `-od` / `--output-dir` | 否 | 结果保存目录 |

## 字段说明

CSV 按要点展开：同一公告的多条要点各占一行，公告级字段（总结、来源等）重复填入。

| 字段 | 中文列名 | 说明 |
|------|----------|------|
| `fundCode` | 基金代码 | |
| `fundName` | 基金简称 | |
| `publishTime` | 公告发布时间 | 东八区 `yyyy-MM-dd HH:mm:ss` |
| `reportDate` | 报告期末 | `yyyy-MM-dd`；招募说明书为空白 |
| `announcementType` | 公告类型 | 显示为「招募说明书」或「定期报告」 |
| `summary` | 投资策略与运作总结 | 该公告策略/操作/观点/计划的摘要，约 300 字内 |
| `pointId` | 要点ID | |
| `category` | 要点类型 | 投资策略 / 本期操作 / 市场观点 / 后续计划 |
| `title` | 要点标题 | |
| `content` | 要点内容 | |
| `quote` | 原文摘录 | |
| `sourceId` | 公告ID | |
| `sourceName` | 公告标题 | |

## 约束与说明

- `--securities` 与其他 fund 脚本一致：简称 / 拼音会先检索再查；多候选会列出并停止。
- 单次最多 **5000** 只基金；单页公告最多 **100** 条。本脚本不自动翻页；还有后续时增大 `--size` 或调整 `--from`。
- 日期筛的是**公告发布时间**，不是报告期末。招募说明书每次更新单独一条，用 `publishTime` 区分版本。
- 积分：每次成功调用扣 5 分；翻页会再次计费。

## 调用示例

```bash
python3 scripts/strategy_operation.py --securities 016299.OF --announcement-type prospectus --size 3
python3 scripts/strategy_operation.py --securities 易方达蓝筹精选 -sd 2025-01-01 -ed 2026-12-31 --announcement-type 定期报告
python3 scripts/strategy_operation.py --securities 005827.OF --from 0 --size 20
```

## 返回说明

- **成功**：在 `workspace/gangtise/strategy_operation/` 下生成 `strategy_operation_*.csv`。
- **无数据**：提示未找到投资策略与运作要点。
