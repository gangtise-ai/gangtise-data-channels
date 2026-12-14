# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-file/scripts/search_overseas_account.py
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

"""海外社媒观点账号 ID 搜索（open-reference overseasAccount/search）。"""
import re
from typing import List, Optional, Tuple

from .utils import OVERSEAS_ACCOUNT_SEARCH_URL
from gangtise_core.auth import authorized_request

MATCH_SCORE_THRESHOLD = 0.6
SEARCH_SIZE_DEFAULT = 20
SEARCH_SIZE_MAX = 50
# 纯数字或 M 开头数字串视为已有 accountId（如 381696140、M000007587）
_ACCOUNT_ID_RE = re.compile(r"^(M\d+|\d+)$", re.IGNORECASE)


def is_overseas_account_id(token: str) -> bool:
    s = (token or "").strip()
    return bool(s) and _ACCOUNT_ID_RE.fullmatch(s) is not None


def _api_error_message(body: dict, fallback: str = "") -> str:
    if isinstance(body, dict):
        return str(body.get("msg") or body.get("message") or fallback)
    return fallback


def _match_score(item: dict) -> float:
    try:
        return float(item.get("matchScore") or 0)
    except (TypeError, ValueError):
        return 0.0


def search_overseas_accounts(
    headers: dict,
    account_name: str,
    size: int = SEARCH_SIZE_DEFAULT,
) -> Tuple[List[dict], Optional[str]]:
    kw = (account_name or "").strip()
    if not kw:
        return [], "账号名称关键词为空"

    req_size = max(1, min(int(size), SEARCH_SIZE_MAX))
    payload = {"accountName": kw, "from": 0, "size": req_size}
    try:
        r = authorized_request(
            "POST", OVERSEAS_ACCOUNT_SEARCH_URL, headers=headers, json=payload, timeout=120
        )
        if r.status_code != 200:
            return [], f"海外账号检索 HTTP {r.status_code}: {r.text[:500]}"
        body = r.json()
    except Exception as e:
        return [], f"海外账号检索请求失败: {e}"

    if str(body.get("code", "")) != "000000" or body.get("status") is not True:
        return [], f"海外账号检索接口错误: {_api_error_message(body)}"

    data = body.get("data") or {}
    items = data.get("list") or []
    if not isinstance(items, list):
        return [], "海外账号检索返回 list 格式异常"
    return items, None


def _filter_strong_candidates(items: List[dict]) -> List[dict]:
    out = [item for item in items if _match_score(item) > MATCH_SCORE_THRESHOLD]
    out.sort(key=_match_score, reverse=True)
    return out


def _name_equals(name: str, keyword: str) -> bool:
    return (name or "").strip().lower() == (keyword or "").strip().lower()


def _name_contains(name: str, keyword: str) -> bool:
    n = (name or "").strip().lower()
    kw = (keyword or "").strip().lower()
    return bool(n and kw and kw in n)


def _pick_auto_candidate(candidates: List[dict], keyword: str) -> Optional[dict]:
    """唯一命中则自动选定：单条 / 精确名 / 唯一子串 / 唯一满分。"""
    if len(candidates) == 1:
        return candidates[0]
    kw = (keyword or "").strip()
    if kw:
        exact = [
            c for c in candidates
            if _name_equals(str(c.get("accountName") or ""), kw)
        ]
        if len(exact) == 1:
            return exact[0]
        substr = [
            c for c in candidates
            if _name_contains(str(c.get("accountName") or ""), kw)
        ]
        if len(substr) == 1:
            return substr[0]
    perfect = [c for c in candidates if _match_score(c) == 1.0]
    if len(perfect) == 1:
        return perfect[0]
    return None


def format_overseas_account_candidates(candidates: List[dict], keyword: str) -> str:
    lines = [
        f"关键词「{keyword}」匹配到 {len(candidates)} 个海外社媒账号，"
        "请确认后使用 accountId 或更精确的名称：\n"
    ]
    for c in candidates:
        aid = c.get("accountId") or ""
        name = c.get("accountName") or ""
        intro = (c.get("accountIntroduction") or "").strip()
        score = _match_score(c)
        line = f"- accountId={aid} | {name} | matchScore={score:.2f}"
        if intro:
            snippet = intro[:60] + ("…" if len(intro) > 60 else "")
            line += f" | {snippet}"
        lines.append(line)
    return "\n".join(lines)


def resolve_overseas_account_keyword(
    headers: dict,
    keyword: str,
    size: int = SEARCH_SIZE_DEFAULT,
) -> Tuple[Optional[str], Optional[str], bool]:
    """
    解析海外社媒账号关键词。
    返回 (account_id, message, is_candidates)：
    - 已唯一确定：(id, None, False)
    - 多候选待确认：(None, 候选列表文本, True)
    - 失败：(None, 错误说明, False)
    """
    kw = (keyword or "").strip()
    if not kw:
        return None, "账号关键词为空", False

    if is_overseas_account_id(kw):
        return kw, None, False

    items, err = search_overseas_accounts(headers, kw, size)
    if err:
        return None, err, False

    candidates = _filter_strong_candidates(items)
    if not candidates and items:
        candidates = list(items)
        candidates.sort(key=_match_score, reverse=True)

    if not candidates:
        return None, f"未找到与「{kw}」匹配的海外社媒账号", False

    picked = _pick_auto_candidate(candidates, kw)
    if picked is None:
        return None, format_overseas_account_candidates(candidates, kw), True

    account_id = str(picked.get("accountId") or "").strip()
    if not account_id:
        return None, "海外账号检索结果缺少 accountId", False
    return account_id, None, False


def resolve_overseas_account_token(
    token: str,
    headers: dict,
    size: int = SEARCH_SIZE_DEFAULT,
) -> Tuple[Optional[str], Optional[str], bool]:
    """将 accountId 或账号名称关键词解析为 accountId。"""
    raw = (token or "").strip()
    if not raw:
        return None, "账号标识为空", False
    if is_overseas_account_id(raw):
        return raw, None, False
    return resolve_overseas_account_keyword(headers, raw, size)


def resolve_overseas_account_tokens(
    tokens: List[str],
    headers: dict,
    size: int = SEARCH_SIZE_DEFAULT,
) -> Tuple[List[str], List[str], Optional[str]]:
    """批量解析账号标识，返回 (account_ids, notes, candidates_message)。"""
    if not tokens:
        return [], [], None

    resolved: List[str] = []
    notes: List[str] = []

    for raw in tokens:
        token = raw.strip()
        if not token:
            continue
        account_id, msg, is_candidates = resolve_overseas_account_token(
            token, headers, size
        )
        if is_candidates:
            return [], [], msg
        if account_id:
            if account_id not in resolved:
                resolved.append(account_id)
        elif msg:
            notes.append(f"账号「{token}」：{msg}")

    return resolved, notes, None
