# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-file/scripts/foreign_opinion.py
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

import os
import sys
from typing import List, Optional, Tuple

import datetime
import requests

from io import TextIOWrapper

script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.append(script_dir)

from .utils import (  # noqa: E402
    parse_bool_flag,
    get_authorization_token,
    get_headers_extra,
    FOREIGN_OPINION_URL,
    INDEPENDENT_OPINION_LIST_URL,
    OVERSEAS_OPINION_LIST_URL,
    OVERSEAS_ACCOUNT_SEARCH_URL,  # noqa: F401  — tool_url_deps 扫描依赖
    FILE_DEFAULT_LIMIT,
    INDUSTRIES_MAP,
    REGIONS_MAP,
    OVERSEAS_OPINION_REGIONS_MAP,
    format_response,
    match_best,
    remove_html_tags,
    DOWNLOAD_DEFAULT,
    DOWNLOAD_TYPE_DEFAULT,

    FILE_DOWNLOAD_DEFAULT_LIMIT,
    resolve_result_limit)
from .get_file import download_files, guard_opinion_detail_download
from gangtise_core.skill_runtime import ValidationError, guard_row_billed_fetch
from .security import batch_security_search
from .search_institution import (
    CATEGORY_FOREIGN_INSTITUTION,
    CATEGORY_FOREIGN_OPINION_INSTITUTION,
    USAGE_API_FOREIGN_OPINION,
    USAGE_PARAM_BROKER_LIST,
    resolve_institution_tokens,
)
from .search_overseas_account import resolve_overseas_account_tokens
from gangtise_core.auth import authorized_request, get_authorization_headers

SOURCE_INSTITUTION = "institution"
SOURCE_INDEPENDENT = "independent"
SOURCE_SOCIAL = "social"
SOURCE_ALIASES = {
    "institution": SOURCE_INSTITUTION,
    "foreign": SOURCE_INSTITUTION,
    "broker": SOURCE_INSTITUTION,
    "外资机构观点": SOURCE_INSTITUTION,
    "机构观点": SOURCE_INSTITUTION,
    "independent": SOURCE_INDEPENDENT,
    "外资独立观点": SOURCE_INDEPENDENT,
    "独立观点": SOURCE_INDEPENDENT,
    "social": SOURCE_SOCIAL,
    "overseas": SOURCE_SOCIAL,
    "social_media": SOURCE_SOCIAL,
    "海外社媒观点": SOURCE_SOCIAL,
    "社媒观点": SOURCE_SOCIAL,
    "海外观点": SOURCE_SOCIAL,
}

SOCIAL_CATEGORY_LABEL = {
    "opinion": "观点分析",
    "news": "新闻资讯",
    "dataAnalysis": "数据分析",
    "promotion": "品牌宣传",
}
SOCIAL_CATEGORY_CODE_MAP = {v: k for k, v in SOCIAL_CATEGORY_LABEL.items()}
SOCIAL_CATEGORY_CODES = frozenset(SOCIAL_CATEGORY_LABEL.keys())


def _normalize_api_time(s: Optional[str], end_of_day: bool) -> Optional[str]:
    """接口 startTime/endTime：yyyy-MM-dd HH:mm:ss，兼容仅传 yyyy-MM-dd。"""
    if not s or not str(s).strip():
        return None
    t = str(s).strip()
    if len(t) <= 10:
        d = t[:10]
        return f"{d} 23:59:59" if end_of_day else f"{d} 00:00:00"
    return t


def _security_display_list(securities: object) -> Tuple[str, List[str]]:
    lines: List[str] = []
    if not isinstance(securities, list):
        return "", lines
    for s in securities:
        if not isinstance(s, dict):
            continue
        code = (s.get("securityCode") or "").strip()
        name = (s.get("securityName") or "").strip()
        rating = (s.get("rating") or "") or ""
        rc = (s.get("ratingChange") or "") or ""
        tp = s.get("targetPrice")
        cur = (s.get("currency") or "").strip()
        extra = []
        if rating:
            extra.append(f"评级:{rating}")
        if rc:
            extra.append(f"变动:{rc}")
        if tp is not None and str(tp) != "":
            extra.append(f"目标价:{tp}{cur}")
        seg = f"{name}({code})" if name and code else (code or name)
        if extra:
            seg += " " + " ".join(extra)
        if seg:
            lines.append(seg)
    return "、".join(lines), lines


def _industry_display_list(industries: object) -> str:
    parts: List[str] = []
    if not isinstance(industries, list):
        return ""
    for ind in industries:
        if not isinstance(ind, dict):
            continue
        name = (ind.get("industryName") or "").strip()
        iid = (ind.get("industryId") or "").strip()
        rating = (ind.get("rating") or "") or ""
        rc = (ind.get("ratingChange") or "") or ""
        seg = f"{name}({iid})" if name and iid else (name or iid)
        if rating or rc:
            seg += f" 评级:{rating or '-'} 变动:{rc or '-'}"
        if seg:
            parts.append(seg)
    return "、".join(parts)


def _format_foreign_institution_items(rows: List[dict]) -> List[dict]:
    out: List[dict] = []
    for it in rows:
        pub = it.get("publisher") if isinstance(it.get("publisher"), dict) else {}
        broker_name = (pub.get("brokerName") or "").strip()
        author = (pub.get("author") or "").strip()
        region_obj = it.get("region") if isinstance(it.get("region"), dict) else {}
        rn = (region_obj.get("regionName") or "").strip()
        rc = (region_obj.get("regionCode") or "").strip()
        region_display = f"{rn}({rc})" if rn and rc else (rn or rc)
        sec_line, _ = _security_display_list(it.get("securityList"))
        ind_line = _industry_display_list(it.get("industryList"))
        title_tr = remove_html_tags(it.get("titleTranslate", "") or "")
        # 列表接口仅返回 brief / briefTranslate；兼容旧字段 content / contentTranslate
        brief = remove_html_tags(it.get("brief") or "")
        brief_tr = remove_html_tags(it.get("briefTranslate") or "")
        if not brief:
            legacy = remove_html_tags(it.get("content") or "")
            brief = legacy[:200] if legacy else ""
        if not brief_tr:
            legacy_tr = remove_html_tags(it.get("contentTranslate") or "")
            brief_tr = legacy_tr[:200] if legacy_tr else ""
        out.append(
            {
                "标题": remove_html_tags(it.get("title", "") or ""),
                "中文标题": title_tr,
                "文件时间": (it.get("publishTime") or "") or "",
                "作者": author,
                "来源机构": broker_name,
                "所属区域": region_display,
                "所属证券": sec_line,
                "所属板块": ind_line,
                "摘要": brief,
                "中文摘要": brief_tr,
                "类型": "外资机构观点",
                "类型ID": str(it.get("foreignOpinionId", "") or ""),
            }
        )
    return out


def _format_independent_items(rows: List[dict]) -> List[dict]:
    out: List[dict] = []
    for it in rows:
        an = it.get("analyst") if isinstance(it.get("analyst"), dict) else {}
        analyst_name = (an.get("analystName") or "").strip()
        analyst_id = (an.get("analystId") or "").strip()
        analyst_display = f"{analyst_name}({analyst_id})" if analyst_name and analyst_id else (analyst_name or analyst_id)
        sec_line, _ = _security_display_list(it.get("securityList"))
        ind_line = _industry_display_list(it.get("industryList"))
        title_tr = remove_html_tags(it.get("titleTranslate", "") or "")
        brief_tr = remove_html_tags(it.get("briefTranslate", "") or "")
        out.append(
            {
                "标题": remove_html_tags(it.get("title", "") or ""),
                "中文标题": title_tr,
                "文件时间": (it.get("publishTime") or "") or "",
                "分析师": analyst_display,
                "所属证券": sec_line,
                "所属板块": ind_line,
                "摘要": remove_html_tags(it.get("brief", "") or ""),
                "中文摘要": brief_tr,
                "类型": "外资独立观点",
                "类型ID": str(it.get("independentOpinionId", "") or ""),
            }
        )
    return out


def _category_display_list(categories: object) -> str:
    if not isinstance(categories, list):
        return ""
    parts: List[str] = []
    for c in categories:
        code = str(c or "").strip()
        if not code:
            continue
        parts.append(SOCIAL_CATEGORY_LABEL.get(code, code))
    return "、".join(parts)


def _region_display_list(regions: object) -> str:
    parts: List[str] = []
    if not isinstance(regions, list):
        return ""
    for reg in regions:
        if not isinstance(reg, dict):
            continue
        rn = (reg.get("regionName") or "").strip()
        rc = (reg.get("regionCode") or "").strip()
        seg = f"{rn}({rc})" if rn and rc else (rn or rc)
        if seg:
            parts.append(seg)
    return "、".join(parts)


def _format_social_items(rows: List[dict]) -> List[dict]:
    out: List[dict] = []
    for it in rows:
        account_name = (it.get("accountName") or "").strip()
        account_id = (it.get("accountId") or "").strip()
        account_display = (
            f"{account_name}({account_id})" if account_name and account_id else (account_name or account_id)
        )
        pub = (it.get("publishTime") or "") or ""
        brief = remove_html_tags(it.get("brief") or "")
        brief_tr = remove_html_tags(it.get("briefTranslate") or "")
        title = brief[:80] if brief else (f"{account_name} {pub}".strip() or account_display)
        title_tr = brief_tr[:80] if brief_tr else ""
        original_flag = it.get("originalFlag")
        if original_flag == 0:
            original_label = "转发"
        elif original_flag == 1:
            original_label = "原创"
        else:
            original_label = ""
        forward = it.get("forwardPost") if isinstance(it.get("forwardPost"), dict) else None
        forward_line = ""
        if forward:
            fa = (forward.get("accountName") or "").strip()
            fb = remove_html_tags(forward.get("brief") or "")
            ft = remove_html_tags(forward.get("briefTranslate") or "")
            bits = [x for x in (fa, fb or ft) if x]
            forward_line = " | ".join(bits)
        sec_line, _ = _security_display_list(it.get("securityList"))
        ind_line = _industry_display_list(it.get("industryList"))
        region_line = _region_display_list(it.get("regionList"))
        out.append(
            {
                "标题": title,
                "中文标题": title_tr,
                "文件时间": pub,
                "账号": account_display,
                "账号简介": (it.get("accountIntroduction") or "") or "",
                "原创标签": original_label,
                "观点类型": _category_display_list(it.get("categoryList")),
                "所属证券": sec_line,
                "所属板块": ind_line,
                "所属区域": region_line,
                "摘要": brief,
                "中文摘要": brief_tr,
                "转发原帖": forward_line,
                "类型": "海外社媒观点",
                "类型ID": str(it.get("overseasOpinionId", "") or ""),
            }
        )
    return out


def _resolve_industries(industries: List[str]) -> List[str]:
    if not industries:
        return []
    all_industries = {}
    for _k, value in INDUSTRIES_MAP.items():
        all_industries.update(value.copy())
    results: List[str] = []
    for industry in industries:
        result = match_best(industry, list(all_industries.keys()))
        if not result:
            continue
        rid = str(all_industries[result])
        if rid not in results:
            results.append(rid)
    return results


def _resolve_regions(regions: List[str], region_map: Optional[dict] = None) -> List[str]:
    if not regions:
        return []
    mapping = region_map or REGIONS_MAP
    valid_ids = set(mapping.values())
    bad: List[str] = []
    results: List[str] = []
    for raw in regions:
        r = str(raw).strip()
        if not r:
            continue
        if r in valid_ids:
            if r not in results:
                results.append(r)
            continue
        result = match_best(r, list(mapping.keys()))
        if not result:
            bad.append(r)
        elif mapping.get(result) not in results:
            results.append(str(mapping[result]))
    if bad:
        raise ValidationError(
            f"无法识别的地区：{'、'.join(bad)}。可选：{'、'.join(mapping.keys())}（或地区 ID）"
        )
    return results


def _resolve_social_categories(category_list: Optional[List[str]]) -> List[str]:
    if not category_list:
        return []
    bad: List[str] = []
    results: List[str] = []
    for raw in category_list:
        item = str(raw).strip()
        if not item:
            continue
        if item in SOCIAL_CATEGORY_CODES:
            code = item
        elif item in SOCIAL_CATEGORY_CODE_MAP:
            code = SOCIAL_CATEGORY_CODE_MAP[item]
        else:
            matched = match_best(item, list(SOCIAL_CATEGORY_LABEL.keys()) + list(SOCIAL_CATEGORY_CODE_MAP.keys()))
            if matched in SOCIAL_CATEGORY_CODES:
                code = matched
            elif matched in SOCIAL_CATEGORY_CODE_MAP:
                code = SOCIAL_CATEGORY_CODE_MAP[matched]
            else:
                bad.append(item)
                continue
        if code not in results:
            results.append(code)
    if bad:
        opts = "、".join(f"{v}({k})" for k, v in SOCIAL_CATEGORY_LABEL.items())
        raise ValidationError(f"无法识别的观点类型：{'、'.join(bad)}。可选：{opts}")
    return results


def _normalize_source(source: str) -> str:
    raw = (source or SOURCE_INSTITUTION).strip()
    key = raw.lower() if raw.isascii() else raw
    return SOURCE_ALIASES.get(key) or SOURCE_ALIASES.get(raw) or raw.lower()


def _clean_keyword(keyword: str, securities=None, institutions=None, industries=None, accounts=None) -> str:
    if not keyword:
        return ""
    keyword = (
        keyword.replace("[", "").replace("]", "")
        .replace("、", " ").replace("，", " ")
        .replace(", ", " ").replace(",", " ")
    )
    for token in (
        "外资机构观点", "外资独立观点", "独立观点", "机构观点",
        "海外社媒观点", "社媒观点", "海外观点",
    ):
        keyword = keyword.replace(token, "")
    for items in (securities, institutions, industries, accounts):
        if items:
            for item in items:
                keyword = keyword.replace(str(item), "")
    return keyword.strip()


def _fetch_opinion_pages(
    url: str,
    headers: dict,
    payload_base: dict,
    keyword: str,
    rank_type: int,
    limit: int,
    formatter,
    confirm: bool = False,
) -> Tuple[Optional[List[dict]], Optional[str]]:
    max_page_size = 50
    probe = {**payload_base, "rankType": rank_type}
    if keyword:
        probe["keyword"] = keyword
    guard_row_billed_fetch(url, probe, limit, confirm=confirm)
    all_rows: List[dict] = []
    offset = 0
    remaining = limit
    part_err: Optional[str] = None

    while remaining > 0:
        page_size = min(remaining, max_page_size)
        data = {**payload_base, "from": offset, "size": page_size, "rankType": rank_type}
        if keyword:
            data["keyword"] = keyword

        response = authorized_request("POST", url, headers=headers, json=data, timeout=120)
        if response.status_code != 200:
            text = response.text.replace("\n", " ").replace("\r", " ").strip()
            if not all_rows:
                return None, text
            part_err = text
            break

        result = response.json()
        if str(result.get("code", "")) != "000000" or result.get("status") is not True:
            msg = (result.get("msg") or "请求失败").replace("\n", " ").strip()
            if not all_rows:
                return None, msg
            part_err = msg
            break

        block = result.get("data") or {}
        rows = block.get("list") or []
        if not rows:
            break

        all_rows.extend(formatter(rows))

        if len(rows) < page_size:
            break
        offset += page_size
        remaining -= len(rows)

    if part_err and all_rows:
        return all_rows, part_err
    return all_rows, None


def opinion_finder(
    source: str = "institution",
    keyword: str = "",
    securities: Optional[List[str]] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    institutions: Optional[List[str]] = None,
    accounts: Optional[List[str]] = None,
    industries: Optional[List[str]] = None,
    region_list: Optional[List[str]] = None,
    category_list: Optional[List[str]] = None,
    original_flag: Optional[int] = None,
    rating_list: Optional[List[str]] = None,
    rating_change_list: Optional[List[str]] = None,
    rank_type: int = 1,
    limit: Optional[int] = None,
    download: bool = False,
    download_types: Optional[List[str]] = None,
    output_dir: Optional[str] = None,
    confirm: bool = False,
):
    """
    source: institution — 外资机构观点（foreign-opinion/v2/getList + getDetail 下载正文）；
            independent — 外资独立观点（independent-opinion/getList），可配合 download 下载 HTML；
            social — 海外社媒观点（overseasOpinion/getList + getDetail），账号名可自动解析为 accountId。
    """
    source = _normalize_source(source)
    if source not in (SOURCE_INSTITUTION, SOURCE_INDEPENDENT, SOURCE_SOCIAL):
        return format_response(
            {
                "state": "error",
                "message": (
                    "source 仅支持 institution（外资机构观点）、"
                    "independent（外资独立观点）或 social（海外社媒观点）"
                ),
                "data": [],
            },
            "foreign_opinion", output_dir=output_dir)

    if get_authorization_token() is None:
        return format_response(
            {"state": "error", "message": "未配置 gangtise 授权，无法调用 open 接口", "data": []},
            "foreign_opinion", output_dir=output_dir)

    try:
        limit = resolve_result_limit(limit, download, "foreign_opinion")
        if download and source in (SOURCE_INSTITUTION, SOURCE_SOCIAL):
            guard_opinion_detail_download(limit, confirm)
        headers = get_authorization_headers()

        industry_ids = _resolve_industries(industries) if industries else []
        org_ids: List[str] = []
        account_ids: List[str] = []

        if institutions and source == SOURCE_INSTITUTION:
            org_ids, inst_notes, inst_candidates = resolve_institution_tokens(
                institutions,
                headers,
                [CATEGORY_FOREIGN_OPINION_INSTITUTION, CATEGORY_FOREIGN_INSTITUTION],
                USAGE_PARAM_BROKER_LIST,
                USAGE_API_FOREIGN_OPINION,
            )
            if inst_candidates:
                return format_response(
                    {"state": "error", "message": inst_candidates, "data": []},
                    "foreign_opinion", output_dir=output_dir)
            if not org_ids:
                msg = "机构解析失败"
                if inst_notes:
                    msg += "：" + "；".join(inst_notes)
                return format_response(
                    {"state": "error", "message": msg, "data": []},
                    "foreign_opinion", output_dir=output_dir)

        account_tokens: List[str] = []
        if source == SOURCE_SOCIAL:
            # --accounts 优先；未传时兼容用 --institutions 作为账号名
            for token in (accounts or []) + ([] if accounts else (institutions or [])):
                t = str(token).strip()
                if t and t not in account_tokens:
                    account_tokens.append(t)
        if account_tokens:
            account_ids, acct_notes, acct_candidates = resolve_overseas_account_tokens(
                account_tokens, headers
            )
            if acct_candidates:
                return format_response(
                    {"state": "error", "message": acct_candidates, "data": []},
                    "foreign_opinion", output_dir=output_dir)
            if not account_ids:
                msg = "海外社媒账号解析失败"
                if acct_notes:
                    msg += "：" + "；".join(acct_notes)
                return format_response(
                    {"state": "error", "message": msg, "data": []},
                    "foreign_opinion", output_dir=output_dir)

        if region_list and source == SOURCE_INSTITUTION:
            region_ids = _resolve_regions(region_list)
        elif region_list and source == SOURCE_SOCIAL:
            region_ids = _resolve_regions(region_list, OVERSEAS_OPINION_REGIONS_MAP)
        else:
            region_ids = []

        social_categories = (
            _resolve_social_categories(category_list) if source == SOURCE_SOCIAL and category_list else []
        )
        if source == SOURCE_SOCIAL and original_flag is not None and original_flag not in (0, 1):
            raise ValidationError("original_flag 仅支持 0（转发）、1（原创），或不传表示全部")

        securities_input = list(securities) if securities else []
        if securities_input:
            tokens = [str(s).strip() for s in securities_input if str(s).strip()]
            resolved = batch_security_search(
                tokens, category=["stock", "dr"], headers=headers, output_limit=1
            )
            if resolved.get("state") != "success":
                return format_response(
                    {"state": "error", "message": resolved.get("message") or "证券解析失败"},
                    "foreign_opinion", output_dir=output_dir)
            securities_resolved = resolved["codes"]
        else:
            securities_resolved = None

        if securities_resolved and industries:
            industry_ids = []

        st = _normalize_api_time(start_date, end_of_day=False)
        et = _normalize_api_time(end_date, end_of_day=True)

        payload_base: dict = {}
        if st:
            payload_base["startTime"] = st
        if et:
            payload_base["endTime"] = et
        if securities_resolved:
            payload_base["securityList"] = securities_resolved
        if industry_ids:
            payload_base["industryList"] = industry_ids

        if source == SOURCE_INSTITUTION:
            if rating_list:
                payload_base["ratingList"] = rating_list
            if rating_change_list:
                payload_base["ratingChangeList"] = rating_change_list
            if org_ids:
                payload_base["brokerList"] = org_ids
            if region_ids:
                payload_base["regionList"] = region_ids
            url = FOREIGN_OPINION_URL
            formatter = _format_foreign_institution_items
            label = "外资机构观点"
        elif source == SOURCE_SOCIAL:
            if account_ids:
                payload_base["accountIdList"] = account_ids
            if region_ids:
                payload_base["regionList"] = region_ids
            if social_categories:
                payload_base["categoryList"] = social_categories
            if original_flag is not None:
                payload_base["originalFlag"] = int(original_flag)
            url = OVERSEAS_OPINION_LIST_URL
            formatter = _format_social_items
            label = "海外社媒观点"
        else:
            url = INDEPENDENT_OPINION_LIST_URL
            formatter = _format_independent_items
            label = "外资独立观点"

        keyword_str = _clean_keyword(
            keyword,
            securities_input if securities_input else None,
            institutions if source == SOURCE_INSTITUTION else None,
            industries,
            account_tokens if source == SOURCE_SOCIAL else None,
        )

        all_results, err = _fetch_opinion_pages(
            url, headers, payload_base, keyword_str, rank_type, limit, formatter, confirm=confirm
        )
        part_error_message = ""
        if err and not all_results:
            return format_response({"state": "error", "message": err}, "foreign_opinion", output_dir=output_dir)
        if err and all_results:
            part_error_message = f"未完整获取全部结果，错误信息：{err}"

        if not all_results:
            return format_response(
                {"state": "error", "message": f"未找到相关{label}，建议修改查询条件", "data": []},
                "foreign_opinion", output_dir=output_dir)

        all_results = all_results[:limit]

        additional_message = None
        if download:
            if source == SOURCE_INDEPENDENT:
                dts = download_types or ["html"]
            else:
                # 机构/社媒观点：getDetail 正文，默认原文 txt；可用 zh 下载中文翻译
                dts = download_types or ["txt"]
            additional_message = download_files(
                all_results, "foreign_opinion", output_dir, download_types=dts
            ) + ("\n\n" + part_error_message if part_error_message else "")

        if part_error_message and not download:
            additional_message = (additional_message + "\n\n" if additional_message else "") + part_error_message

        response_data = {
            "state": "success",
            "message": f"已找到相关{label}",
            "data": [{"data": all_results, "module": "foreign_opinion", "type": "files"}],
        }
        return format_response(response_data, "foreign_opinion", additional_message=additional_message, output_dir=output_dir)
    except ValidationError:
        raise
    except Exception as e:
        return format_response(
            {"state": "error", "message": str(e), "data": [], "usage": {}},
            "foreign_opinion", output_dir=output_dir)


def _parse_str_list(raw: str) -> Optional[List[str]]:
    if not raw:
        return None
    items = [x.strip() for x in raw.replace("，", ",").split(",") if x.strip()]
    return items or None


def _parse_download_types(raw: str) -> List[str]:
    """独立观点 HTML：html / zh 等，逗号分隔。"""
    if not raw or not str(raw).strip():
        return ["html"]
    return [x.strip().lower() for x in raw.replace("，", ",").split(",") if x.strip()]


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "外资机构观点 / 外资独立观点 / 海外社媒观点 检索（open-insight）；"
            "机构与社媒观点 -d 走 getDetail 正文，独立观点 -d 下载 HTML。"
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--source",
        default="institution",
        help=(
            "institution=外资机构观点；independent=外资独立观点；"
            "social=海外社媒观点（也可用 overseas / 海外社媒观点）"
        ),
    )
    parser.add_argument("-k", "--keyword", default="", help="关键词，可为空")
    parser.add_argument("-sd", "--start-date", default="", help="开始日期 YYYY-MM-DD 或 yyyy-MM-dd HH:mm:ss")
    parser.add_argument("-ed", "--end-date", default="", help="结束日期 YYYY-MM-DD 或 yyyy-MM-dd HH:mm:ss")
    parser.add_argument(
        "-l",
        "--limit",
        type=int,
        default=None,
        help="返回条数上限；不传时检索默认见 FILE_DEFAULT_LIMIT，开启 -d 下载时默认 10",
    )
    parser.add_argument("--securities", default="", help="证券代码列表，逗号分隔，境外如 APP.O")
    parser.add_argument(
        "--institutions",
        default="",
        help="券商列表（逗号分隔，仅 institution 提交 brokerList）；social 未传 --accounts 时也可作账号名",
    )
    parser.add_argument(
        "--accounts",
        default="",
        help="海外社媒账号名称或 accountId（逗号分隔，仅 social；唯一匹配自动串联）",
    )
    parser.add_argument("--industries", default="", help="行业关键词列表，逗号分隔")
    parser.add_argument(
        "--region-list",
        default="",
        help="区域列表（逗号分隔；institution / social），可为区域代码或中文名",
    )
    parser.add_argument(
        "--category-list",
        default="",
        help="观点类型（仅 social）：opinion/news/dataAnalysis/promotion 或中文名，逗号分隔",
    )
    parser.add_argument(
        "--original-flag",
        type=int,
        default=None,
        help="原创筛选（仅 social）：0=仅转发，1=仅原创；不传=全部",
    )
    parser.add_argument(
        "--rating-list",
        default="",
        help="评级（仅 institution）：buy,overweight,neutral,underweight,sell",
    )
    parser.add_argument(
        "--rating-change-list",
        default="",
        help="评级变动（仅 institution）：upgrade,maintain,downgrade,initiate",
    )
    parser.add_argument("--rank-type", type=int, default=1, help="1 综合排序 2 时间倒序")
    parser.add_argument(
        "-d",
        "--download",
        default=DOWNLOAD_DEFAULT,
        type=parse_bool_flag,
        nargs="?",
        const=True,
        help="检索后下载：institution/social 走 getDetail 正文（txt/zh）；independent 下载 HTML",
    )
    parser.add_argument("-od", "--output-dir", default=None, help="结果与下载文件保存目录路径，建议使用绝对路径")
    parser.add_argument(
        "-dt",
        "--download-types",
        default=None,
        help=(
            "下载类型。institution/social：txt（原文）、zh（中文翻译）；"
            "independent：html、html_zh。不传时 institution/social 默认 txt，independent 默认 html"
        ),
    )

    parser.add_argument("--yes", "--confirm", dest="confirm", action="store_true", help="确认积分消耗较大的拉取或下载（须先征得用户同意）")

    args = parser.parse_args()

    keyword = args.keyword or ""
    securities = _parse_str_list(args.securities)
    institutions = _parse_str_list(args.institutions)
    accounts = _parse_str_list(args.accounts)
    industries = _parse_str_list(args.industries)
    region_list = _parse_str_list(args.region_list)
    category_list = _parse_str_list(args.category_list)
    rating_list = _parse_str_list(args.rating_list)
    rating_change_list = _parse_str_list(args.rating_change_list)
    start_date = args.start_date or None
    end_date = args.end_date or None
    limit = resolve_result_limit(args.limit, bool(args.download), "foreign_opinion")
    rank_type = int(args.rank_type or 1)
    output_dir = args.output_dir or None
    source = _normalize_source(args.source)
    if args.download_types:
        download_types = _parse_download_types(args.download_types)
    elif source in (SOURCE_INSTITUTION, SOURCE_SOCIAL):
        download_types = ["txt"]
    else:
        download_types = _parse_download_types(
            DOWNLOAD_TYPE_DEFAULT.get("foreign_opinion", "html") or "html"
        )

    out = opinion_finder(
        source=source,
        keyword=keyword,
        securities=securities,
        start_date=start_date,
        end_date=end_date,
        institutions=institutions,
        accounts=accounts,
        industries=industries,
        region_list=region_list,
        category_list=category_list,
        original_flag=args.original_flag,
        rating_list=rating_list,
        rating_change_list=rating_change_list,
        rank_type=rank_type,
        limit=limit,
        download=args.download,
        download_types=download_types,
        output_dir=output_dir,
        confirm=bool(args.confirm),
    )
    print(out)


if __name__ == "__main__":
    encoding = "utf-8"
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding=encoding, errors="ignore")
    main()
