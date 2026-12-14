# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-fund/scripts/strategy_operation.py
# Regenerate: python3 scripts/generate.py
if __name__ == "__main__" and not __package__:
    import importlib.util
    from pathlib import Path as _P
    _launch = _P(__file__).resolve().parent / "_launch.py"
    _spec = importlib.util.spec_from_file_location("_gts_skill_launch", _launch)
    _mod = importlib.util.module_from_spec(_spec)
    assert _spec and _spec.loader
    _spec.loader.exec_module(_mod)
    raise SystemExit(_mod.relaunch(__file__))

import datetime
import re
import sys
from io import TextIOWrapper
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .security import resolve_or_error
from .utils import (
    FUND_STRATEGY_OPERATION_URL,
    _ERROR_HINTS,
    add_output_arg,
    authorized_request,
    build_headers,
    describe_period,
    describe_securities,
    error_response,
    format_response,
    normalize_securities_arg,
    to_display_df,
)

METHOD_NAME = "strategy_operation"
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
MAX_FUND_CODES = 5000

FIELD_CN = {
    "fundCode": "基金代码",
    "fundName": "基金简称",
    "publishTime": "公告发布时间",
    "reportDate": "报告期末",
    "announcementType": "公告类型",
    "summary": "投资策略与运作总结",
    "pointId": "要点ID",
    "category": "要点类型",
    "title": "要点标题",
    "content": "要点内容",
    "quote": "原文摘录",
    "sourceId": "公告ID",
    "sourceName": "公告标题",
}

_ANNOUNCEMENT_TYPE_ALIASES = {
    "prospectus": "prospectus",
    "招募说明书": "prospectus",
    "招募": "prospectus",
    "periodicreport": "periodicReport",
    "periodic_report": "periodicReport",
    "定期报告": "periodicReport",
    "季报": "periodicReport",
    "中报": "periodicReport",
    "年报": "periodicReport",
}

_DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2})?$"
)


def _normalize_announcement_type(raw: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    text = (raw or "").strip()
    if not text:
        return None, None
    key = text.replace(" ", "")
    mapped = _ANNOUNCEMENT_TYPE_ALIASES.get(key) or _ANNOUNCEMENT_TYPE_ALIASES.get(key.lower())
    if not mapped:
        return None, (
            "announcementType 仅支持 prospectus（招募说明书）或 periodicReport（定期报告）；"
            f"收到：{raw}"
        )
    return mapped, None


def _check_time_range(start: Optional[str], end: Optional[str]) -> Optional[str]:
    for name, value in (("开始时间", start), ("结束时间", end)):
        if not value:
            continue
        text = str(value).strip()
        if not _DATETIME_RE.match(text):
            return f"{name}须为 yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss，收到：{value}"
        try:
            if len(text) == 10:
                datetime.date.fromisoformat(text)
            else:
                datetime.datetime.strptime(text.replace("T", " "), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return f"{name}非法：{value}"
    if start and end and str(start) > str(end):
        return "开始时间不能晚于结束时间"
    return None


def _flatten_records(items: List[dict]) -> List[dict]:
    rows: List[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        base = {
            "fundCode": item.get("fundCode"),
            "fundName": item.get("fundName"),
            "publishTime": item.get("publishTime"),
            "reportDate": item.get("reportDate"),
            "announcementType": item.get("announcementType"),
            "summary": item.get("summary"),
            "sourceId": source.get("sourceId"),
            "sourceName": source.get("sourceName"),
        }
        points = item.get("pointList") or []
        if not points:
            rows.append({
                **base,
                "pointId": None,
                "category": None,
                "title": None,
                "content": None,
                "quote": None,
            })
            continue
        for point in points:
            if not isinstance(point, dict):
                continue
            rows.append({
                **base,
                "pointId": point.get("pointId"),
                "category": point.get("category"),
                "title": point.get("title"),
                "content": point.get("content"),
                "quote": point.get("quote"),
            })
    return rows


def _post_strategy(
    payload: dict,
    headers: dict,
    timeout: int = 120,
) -> Tuple[List[dict], int, Optional[str]]:
    try:
        r = authorized_request(
            "POST",
            FUND_STRATEGY_OPERATION_URL,
            headers=headers,
            json=payload,
            timeout=timeout,
        )
    except Exception as e:
        return [], 0, f"请求失败: {e}"
    try:
        body = r.json()
    except Exception:
        return [], 0, f"HTTP {r.status_code}: {r.text[:300]}"

    code = str(body.get("code", ""))
    if code != "000000" or body.get("status") is False:
        if code == "130001":
            return [], 0, None
        error_type = body.get("errorType")
        msg = body.get("msg") or body.get("message") or r.text[:300]
        tag = f"{code}/{error_type}" if error_type else code
        hint = _ERROR_HINTS.get(code)
        return [], 0, f"[{tag}] {msg}" + (f"（{hint}）" if hint else "")

    data = body.get("data") or {}
    if not isinstance(data, dict):
        return [], 0, "接口返回 data 结构异常"
    items = data.get("list") or []
    if not isinstance(items, list):
        return [], 0, "接口返回 list 结构异常"
    try:
        total = int(data.get("total") or 0)
    except (TypeError, ValueError):
        total = len(items)
    return items, total, None


def fund_strategy_operation(
    securities: List[str],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    announcement_type: Optional[str] = None,
    page_from: int = 0,
    page_size: int = DEFAULT_PAGE_SIZE,
    output_dir: Optional[str] = None,
) -> str:
    """按基金提取公告中的投资策略与运作要点（招募说明书 / 定期报告）。"""
    headers = build_headers()
    if not headers:
        return error_response(METHOD_NAME, "未配置 gangtise 授权，无法调用 open 接口", output_dir)

    time_err = _check_time_range(start_date, end_date)
    if time_err:
        return error_response(METHOD_NAME, time_err, output_dir)

    ann_type, ann_err = _normalize_announcement_type(announcement_type)
    if ann_err:
        return error_response(METHOD_NAME, ann_err, output_dir)

    try:
        page_from = int(page_from)
        page_size = int(page_size)
    except (TypeError, ValueError):
        return error_response(METHOD_NAME, "from/size 须为整数", output_dir)
    if page_from < 0:
        return error_response(METHOD_NAME, "from 不能为负数", output_dir)
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        return error_response(METHOD_NAME, f"size 须在 1～{MAX_PAGE_SIZE} 之间", output_dir)

    codes, abbrs, notes, err_out = resolve_or_error(securities, headers, METHOD_NAME, output_dir)
    if err_out:
        return err_out
    if len(codes) > MAX_FUND_CODES:
        return error_response(
            METHOD_NAME,
            f"单次最多查询 {MAX_FUND_CODES} 只基金，当前 {len(codes)} 只，请分批",
            output_dir,
        )

    payload: Dict[str, Any] = {
        "from": page_from,
        "size": page_size,
        "fundCodeList": codes,
    }
    if start_date:
        payload["startTime"] = start_date
    if end_date:
        payload["endTime"] = end_date
    if ann_type:
        payload["announcementType"] = ann_type

    items, total, err = _post_strategy(payload, headers)
    if err:
        return error_response(METHOD_NAME, f"投资策略与运作要点查询失败：{err}", output_dir)

    rows = _flatten_records(items)
    subject = describe_securities(codes, abbrs)
    period = describe_period(start_date, end_date)
    type_note = {
        "prospectus": "招募说明书",
        "periodicReport": "定期报告",
    }.get(ann_type or "", "全部公告类型")

    if not rows:
        return error_response(
            METHOD_NAME,
            f"未找到{subject}{period}的投资策略与运作要点（{type_note}）",
            output_dir,
        )

    df = to_display_df(pd.DataFrame(rows), FIELD_CN)
    message = (
        f"已找到{subject}{period}的投资策略与运作要点（{type_note}）；"
        f"匹配公告 {total} 条，本页 from={page_from} size={page_size}，展开要点 {len(df)} 行。"
        f"成功返回按 5 积分/次计费。"
    )
    if total > page_from + page_size:
        message += f"\n还有后续公告，可增大 --size（最多 {MAX_PAGE_SIZE}）或调整 --from 翻页。"
    for note in notes or []:
        if note:
            message += f"\n{note}"

    return format_response(
        {
            "state": "success",
            "message": message,
            "data": [{
                "data": df.to_dict(orient="records"),
                "module": "strategy_operation",
                "type": "data",
            }],
        },
        METHOD_NAME,
        output_dir=output_dir,
    )


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="基金投资策略与运作要点（open-ai / fund/strategy-operation）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--securities",
        required=True,
        help="基金代码/简称/拼音，逗号分隔；亦可传 .csv 路径（自动解析为 fundCodeList）",
    )
    parser.add_argument(
        "-sd",
        "--start-date",
        default=None,
        help="公告发布时间起：yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss",
    )
    parser.add_argument(
        "-ed",
        "--end-date",
        default=None,
        help="公告发布时间止：yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss",
    )
    parser.add_argument(
        "--announcement-type",
        default=None,
        help="公告类型：prospectus/招募说明书 或 periodicReport/定期报告；不传返回全部",
    )
    parser.add_argument(
        "--from",
        dest="page_from",
        type=int,
        default=0,
        help="分页偏移，从 0 开始",
    )
    parser.add_argument(
        "--size",
        dest="page_size",
        type=int,
        default=DEFAULT_PAGE_SIZE,
        help=f"单页条数，最多 {MAX_PAGE_SIZE}",
    )
    add_output_arg(parser)
    args = parser.parse_args()

    try:
        securities = normalize_securities_arg(args.securities)
    except Exception as e:
        print(f"解析 --securities 失败: {e}")
        sys.exit(1)
    if not securities:
        parser.error("请指定 --securities")

    print(
        fund_strategy_operation(
            securities,
            start_date=args.start_date,
            end_date=args.end_date,
            announcement_type=args.announcement_type,
            page_from=args.page_from,
            page_size=args.page_size,
            output_dir=args.output_dir or None,
        )
    )


if __name__ == "__main__":
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="ignore")
    main()
