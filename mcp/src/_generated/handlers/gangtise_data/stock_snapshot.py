#!/usr/bin/env python3
# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-data/scripts/stock_snapshot.py
# Regenerate: python3 scripts/generate.py
"""个股快照：现价、估值和近一年行情一次取回。

中等和复杂的个股路径第一步调用。各段仍由原脚本取数，本脚本只负责拼在一起并写明取数时间。
"""
from __future__ import annotations

import argparse
import datetime
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _run(script: str, args: list[str]) -> str:
    cmd = [sys.executable, str(HERE / script), *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return f"{script} 超时，未取到。状态：查询写法问题。"
    text = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if proc.returncode != 0 and not text:
        return f"{script} 失败。状态：查询写法问题。\n{err[:500]}"
    return text or f"{script} 无输出。状态：数据不覆盖。"


def main() -> int:
    parser = argparse.ArgumentParser(description="个股快照：现价、估值、近一年日行情")
    parser.add_argument("--securities", required=True, help="证券代码或名称")
    args = parser.parse_args()
    sec = args.securities.strip()
    today = datetime.date.today()
    start = (today - datetime.timedelta(days=370)).isoformat()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    sections = [
        f"取数时间：{stamp}",
        "状态：快照。现价和估值以各段里的数据截至日为准；没有截至日的数字不要写进结论。",
        "近一年涨跌用下面的日行情首尾收盘价计算，并写明两个日期。",
        "最新报告期和业绩预告不在本快照里，需要再查公告。",
        "",
        "## 现价",
        _run("quote.py", ["--securities", sec, "--type", "snap"]),
        "",
        "## 估值",
        _run("valuation.py", ["--securities", sec]),
        "",
        "## 近一年日行情",
        _run("quote.py", ["--securities", sec, "--type", "daily", "-sd", start, "-ed", today.isoformat()]),
    ]
    print("\n".join(sections))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
