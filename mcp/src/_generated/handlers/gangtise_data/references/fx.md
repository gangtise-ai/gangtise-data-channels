# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-data/references/fx.md
# Regenerate: python3 scripts/generate.py
# 汇率查询 / 折算（`scripts/fx.py`）

## 用途

跨币种市值、营收、估值对比时，**禁止凭记忆汇率**（例如把港元市值 ×7.1 当成人民币——那是把港元误当成美元）。统一用本脚本取汇率并写明报价日与方向。

## 数据源

| 项 | 说明 |
| --- | --- |
| 在线 | [Frankfurter](https://api.frankfurter.dev/)（ECB 等官方参考价），与 `gangtise-paper-trade` 同源 |
| 鉴权 | **无 API key**；响应常见 `Cache-Control: max-age=86400`，**未见 TPM/配额类限制头** |
| 环境变量 | `GTS_FX_URL`（默认 `https://api.frankfurter.dev/v1`）、`GTS_FX_TIMEOUT` |
| 白名单 | 需出站访问 **`api.frankfurter.dev`**。若容器只放行 `openapi.gangtise.com`，在线会失败 |

## 本地 snapshot

路径：`assets/fx_snapshots/`

- `latest.json`：最近一次成功刷新
- `fx_YYYYMMDD.json`：按日历日落盘的副本

在线取数成功时脚本会尝试刷新 snapshot。无网时明确提示「无法访问 api.frankfurter.dev」，并回退 snapshot（输出含 `snapshot_id` 与报价日）。

## 约定

**1 from = rate to**。例如 HKD→CNY ≈ 0.85，表示 1 港元 ≈ 0.85 人民币。

市场默认币种提醒：

- A 股 / 境内：CNY
- 港股：HKD（市值、股价）
- 美股：USD

## 示例

```bash
# 常用货币对 + 网络状态
python3 scripts/fx.py

# 指定方向
python3 scripts/fx.py --from HKD --to CNY

# 多对
python3 scripts/fx.py --pair HKD/CNY,USD/CNY,USD/HKD

# 折算金额（from 币种）
python3 scripts/fx.py --from HKD --to CNY --amount 46700000000

# 指定报价日
python3 scripts/fx.py --pair USD/CNY --date 2026-12-03

# 只探测网络
python3 scripts/fx.py --check-network

# 强制 snapshot / 禁止 snapshot
python3 scripts/fx.py --pair HKD/CNY --snapshot-only
python3 scripts/fx.py --pair HKD/CNY --no-snapshot

# 有网时刷新本地 snapshot
python3 scripts/fx.py --refresh-snapshot
```

## 输出要点

正文引用时至少写清：货币对、汇率、报价日、来源（`frankfurter_live` 或 `local_snapshot` + snapshot_id）。
