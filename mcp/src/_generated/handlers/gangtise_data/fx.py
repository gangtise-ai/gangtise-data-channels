# GENERATED FILE. Do not edit. Source: skills/openapi/gangtise-data/scripts/fx.py
# Regenerate: python3 scripts/generate.py
from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import importlib.util
    from pathlib import Path as _P
    _launch = _P(__file__).resolve().parent / "_launch.py"
    _spec = importlib.util.spec_from_file_location("_gts_skill_launch", _launch)
    _mod = importlib.util.module_from_spec(_spec)
    assert _spec and _spec.loader
    _spec.loader.exec_module(_mod)
    raise SystemExit(_mod.relaunch(__file__))

"""公开汇率查询 / 折算（Frankfurter）。

Gangtise OpenAPI 暂无汇率接口。默认源与 paper-trade 一致：
  https://api.frankfurter.dev/v1/{date}?from=XXX&to=YYY

无 API key；响应常带 Cache-Control: max-age=86400，未见 TPM/配额头。
沙箱若只放行 openapi.gangtise.com，外网会失败——脚本先做网络探测，
失败时明确提示「无法访问 …」，并回退本地 assets/fx_snapshots。

约定：打印与返回值一律为 **1 from = rate to**（勿把金额与汇率对调）。
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime
from io import TextIOWrapper
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

FRANKFURTER_V1 = os.getenv("GTS_FX_URL", "https://api.frankfurter.dev/v1").rstrip("/")
DEFAULT_TIMEOUT = float(os.getenv("GTS_FX_TIMEOUT", "12"))
MAJOR_BASES = ("USD", "CNY", "HKD", "EUR", "JPY", "GBP")
MAJOR_QUOTES = ("USD", "CNY", "HKD", "EUR", "JPY", "GBP", "AUD", "SGD")

def _resolve_skill_root() -> Path:
    """兼容 skill（…/scripts/fx.py）与 MCP/CLI generated（…/<pkg>/fx.py）两种布局。"""
    here = Path(__file__).resolve().parent
    if here.name == "scripts":
        return here.parent
    if (here / "assets").is_dir():
        return here
    # generated 尚未带上 assets 时仍指向包目录，便于首次 --refresh-snapshot 落盘
    return here


_SKILL_ROOT = _resolve_skill_root()
_SNAPSHOT_DIR = _SKILL_ROOT / "assets" / "fx_snapshots"
_LATEST_SNAPSHOT = _SNAPSHOT_DIR / "latest.json"


def normalize_ccy(code: str) -> str:
    return (code or "").strip().upper()


def _snapshot_paths() -> List[Path]:
    """优先 latest，再按文件名倒序的 dated snapshot。"""
    paths: List[Path] = []
    if _LATEST_SNAPSHOT.is_file():
        paths.append(_LATEST_SNAPSHOT)
    if _SNAPSHOT_DIR.is_dir():
        dated = sorted(
            (p for p in _SNAPSHOT_DIR.glob("fx_*.json") if p.is_file()),
            key=lambda p: p.name,
            reverse=True,
        )
        for p in dated:
            if p not in paths:
                paths.append(p)
    return paths


def load_snapshot(path: Optional[Path] = None) -> Tuple[dict, Path]:
    if path is not None:
        if not path.is_file():
            raise FileNotFoundError(f"snapshot 不存在: {path}")
        return json.loads(path.read_text(encoding="utf-8")), path
    for p in _snapshot_paths():
        try:
            return json.loads(p.read_text(encoding="utf-8")), p
        except Exception:
            continue
    raise FileNotFoundError(
        f"未找到本地汇率 snapshot，请检查 {_SNAPSHOT_DIR} 或先在有网环境运行 --refresh-snapshot"
    )


def check_network(*, timeout: float = DEFAULT_TIMEOUT) -> dict:
    """探测 Frankfurter 可达性；不抛异常，返回结构化结果。"""
    url = f"{FRANKFURTER_V1}/latest?from=USD&to=CNY"
    out: dict[str, Any] = {
        "ok": False,
        "url": url,
        "host": "api.frankfurter.dev",
        "error": None,
        "http_status": None,
        "sample": None,
    }
    req = urllib.request.Request(
        url,
        method="GET",
        headers={
            "Accept": "application/json",
            "User-Agent": "gangtise-data-fx/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            out["http_status"] = getattr(resp, "status", None) or resp.getcode()
            payload = json.loads(resp.read().decode("utf-8"))
            out["ok"] = True
            out["sample"] = {
                "date": payload.get("date"),
                "USD_CNY": (payload.get("rates") or {}).get("CNY"),
            }
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:200]
        out["http_status"] = e.code
        out["error"] = f"HTTP {e.code}: {detail}"
    except Exception as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"
    return out


def _get_json(url: str, *, timeout: float = DEFAULT_TIMEOUT) -> dict:
    req = urllib.request.Request(
        url,
        method="GET",
        headers={
            "Accept": "application/json",
            "User-Agent": "gangtise-data-fx/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"汇率 HTTP {e.code}: {detail}") from e
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"无法访问 {FRANKFURTER_V1}（{type(e).__name__}: {e}）。"
            f"若容器只放行 openapi.gangtise.com，需加白名单 api.frankfurter.dev，"
            f"或使用本地 snapshot。"
        ) from e


def fetch_rate_live(
    from_ccy: str,
    to_ccy: str,
    on_date: Optional[str] = None,
) -> Tuple[float, str]:
    """在线取汇率。返回 (rate, 实际报价日)；语义 1 from = rate to。"""
    a = normalize_ccy(from_ccy)
    b = normalize_ccy(to_ccy)
    if a == b:
        return 1.0, (on_date or date.today().isoformat())
    day = (on_date or "latest").strip()
    payload = _get_json(f"{FRANKFURTER_V1}/{day}?from={a}&to={b}")
    rates = payload.get("rates") or {}
    if b not in rates:
        raise RuntimeError(f"无汇率 {a}->{b} @ {day}: {payload}")
    actual = str(payload.get("date") or on_date or "")[:10]
    return float(rates[b]), actual


def _rate_from_snapshot(snap: dict, from_ccy: str, to_ccy: str) -> float:
    a = normalize_ccy(from_ccy)
    b = normalize_ccy(to_ccy)
    if a == b:
        return 1.0
    bases = snap.get("bases") or {}
    if a in bases and b in (bases.get(a) or {}):
        return float(bases[a][b])
    if b in bases and a in (bases.get(b) or {}):
        inv = float(bases[b][a])
        if inv <= 0:
            raise RuntimeError(f"snapshot 汇率无效 {b}->{a}={inv}")
        return 1.0 / inv
    # 尝试经 USD 桥接
    if a != "USD" and b != "USD" and "USD" in bases:
        usd = bases["USD"]
        if a in usd and b in usd and float(usd[a]) > 0:
            # 1 USD = usd[a] A, 1 USD = usd[b] B → 1 A = usd[b]/usd[a] B
            return float(usd[b]) / float(usd[a])
        if a == "USD" and b in usd:
            return float(usd[b])
        if b == "USD" and a in usd and float(usd[a]) > 0:
            return 1.0 / float(usd[a])
    raise RuntimeError(
        f"本地 snapshot 无 {a}->{b}；可用币种 bases={list(bases.keys())}"
    )


def fetch_rate(
    from_ccy: str,
    to_ccy: str,
    on_date: Optional[str] = None,
    *,
    prefer_live: bool = True,
    allow_snapshot: bool = True,
) -> dict:
    """取汇率，优先 live，失败可回退 snapshot。

    返回 dict: rate / quote_date / source / from / to / network_error / snapshot_id / snapshot_path
    """
    a = normalize_ccy(from_ccy)
    b = normalize_ccy(to_ccy)
    out: dict[str, Any] = {
        "from": a,
        "to": b,
        "rate": None,
        "quote_date": None,
        "source": None,
        "convention": "1 from = rate to",
        "network_error": None,
        "snapshot_id": None,
        "snapshot_path": None,
    }
    if a == b:
        out.update(rate=1.0, quote_date=on_date or date.today().isoformat(), source="identity")
        return out

    net_err: Optional[str] = None
    if prefer_live:
        try:
            rate, actual = fetch_rate_live(a, b, on_date)
            out.update(rate=rate, quote_date=actual, source="frankfurter_live")
            return out
        except Exception as e:  # noqa: BLE001
            net_err = str(e)
            out["network_error"] = net_err

    if not allow_snapshot:
        raise RuntimeError(net_err or f"无法取得 {a}->{b}")

    snap, path = load_snapshot()
    rate = _rate_from_snapshot(snap, a, b)
    if net_err:
        fallback_note = (
            f"无法访问 {FRANKFURTER_V1}，已回退本地 snapshot "
            f"{snap.get('snapshot_id') or path.name}"
        )
    else:
        fallback_note = (
            f"按请求使用本地 snapshot {snap.get('snapshot_id') or path.name}"
        )
    out.update(
        rate=rate,
        quote_date=str(snap.get("quote_date") or snap.get("as_of") or "")[:10],
        source="local_snapshot",
        snapshot_id=snap.get("snapshot_id"),
        snapshot_path=str(path),
        network_error=fallback_note,
    )
    return out


def convert_amount(
    amount: float,
    from_ccy: str,
    to_ccy: str,
    on_date: Optional[str] = None,
    **kwargs: Any,
) -> dict:
    info = fetch_rate(from_ccy, to_ccy, on_date, **kwargs)
    rate = float(info["rate"])
    info["amount_from"] = float(amount)
    info["amount_to"] = float(amount) * rate
    return info


def build_snapshot_from_live(
    *,
    bases: Sequence[str] = MAJOR_BASES,
    quotes: Sequence[str] = MAJOR_QUOTES,
    on_date: Optional[str] = None,
) -> dict:
    day = (on_date or "latest").strip()
    bases_out: Dict[str, Dict[str, float]] = {}
    quote_dates: List[str] = []
    for b in bases:
        b = normalize_ccy(b)
        tos = [normalize_ccy(c) for c in quotes if normalize_ccy(c) != b]
        if not tos:
            continue
        payload = _get_json(f"{FRANKFURTER_V1}/{day}?from={b}&to={','.join(tos)}")
        quote_dates.append(str(payload.get("date") or "")[:10])
        bases_out[b] = {k: float(v) for k, v in (payload.get("rates") or {}).items()}
    today = date.today()
    snap_id = today.strftime("%Y%m%d")
    quote_date = sorted(d for d in quote_dates if d)[-1] if any(quote_dates) else today.isoformat()
    return {
        "snapshot_id": snap_id,
        "as_of": today.isoformat(),
        "quote_date": quote_date,
        "source": FRANKFURTER_V1,
        "provider": "Frankfurter (ECB reference)",
        "convention": "1 <base> = rates[ccy] <ccy>",
        "refreshed_at": datetime.now().isoformat(timespec="seconds"),
        "network_note": (
            "Live fetch requires outbound access to api.frankfurter.dev; "
            "containers may only whitelist openapi.gangtise.com."
        ),
        "bases": bases_out,
    }


def save_snapshot(doc: dict) -> Tuple[Path, Path]:
    _SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    snap_id = str(doc.get("snapshot_id") or date.today().strftime("%Y%m%d"))
    dated = _SNAPSHOT_DIR / f"fx_{snap_id}.json"
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    dated.write_text(text, encoding="utf-8")
    _LATEST_SNAPSHOT.write_text(text, encoding="utf-8")
    return dated, _LATEST_SNAPSHOT


def refresh_snapshot(on_date: Optional[str] = None) -> dict:
    doc = build_snapshot_from_live(on_date=on_date)
    dated, latest = save_snapshot(doc)
    return {
        "ok": True,
        "snapshot_id": doc["snapshot_id"],
        "quote_date": doc["quote_date"],
        "dated_path": str(dated),
        "latest_path": str(latest),
        "bases": list((doc.get("bases") or {}).keys()),
    }


def _parse_pairs(raw: str) -> List[Tuple[str, str]]:
    pairs: List[Tuple[str, str]] = []
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if "/" in part:
            a, b = part.split("/", 1)
        elif ">" in part:
            a, b = part.split(">", 1)
        elif "-" in part:
            a, b = part.split("-", 1)
        else:
            raise ValueError(f"无法解析货币对: {part!r}（期望 HKD/CNY）")
        pairs.append((normalize_ccy(a), normalize_ccy(b)))
    return pairs


def _fmt_rate_row(info: dict, amount: Optional[float] = None) -> str:
    a, b = info["from"], info["to"]
    rate = info["rate"]
    src = info.get("source")
    q = info.get("quote_date")
    line = f"| {a}/{b} | {rate:.6g} | {q} | {src} |"
    if amount is not None:
        line = (
            f"| {a}/{b} | {rate:.6g} | {amount:g} {a} → {info['amount_to']:.6g} {b} "
            f"| {q} | {src} |"
        )
    return line


def format_report(
    rows: List[dict],
    *,
    amount: Optional[float] = None,
    network: Optional[dict] = None,
) -> str:
    lines: List[str] = []
    lines.append("## 汇率")
    lines.append("")
    lines.append("约定：**1 from = rate to**（不要把金额与汇率方向弄反）。")
    lines.append(f"在线源：`{FRANKFURTER_V1}`（Frankfurter / ECB 参考价，无 API key；非 LLM TPM 限额）。")
    if network is not None:
        if network.get("ok"):
            lines.append(
                f"网络探测：可达 `{network.get('host')}` "
                f"（样例 USD/CNY={((network.get('sample') or {}).get('USD_CNY'))} @ {(network.get('sample') or {}).get('date')}）。"
            )
        else:
            lines.append(
                f"**无法访问 `{network.get('host') or FRANKFURTER_V1}`**：{network.get('error')}。"
                f" 若环境只放行 `openapi.gangtise.com`，请加白名单 `api.frankfurter.dev`，或使用本地 snapshot。"
            )
    lines.append("")
    if amount is not None:
        lines.append("| 货币对 | 汇率 | 折算 | 报价日 | 来源 |")
        lines.append("| --- | ---: | --- | --- | --- |")
    else:
        lines.append("| 货币对 | 汇率 (1 from = rate to) | 报价日 | 来源 |")
        lines.append("| --- | ---: | --- | --- |")
    for info in rows:
        lines.append(_fmt_rate_row(info, amount=amount if "amount_to" in info else None))
    for info in rows:
        if info.get("network_error") and info.get("source") == "local_snapshot":
            lines.append("")
            lines.append(
                f"> 说明：{info['network_error']}；"
                f"snapshot_id={info.get('snapshot_id')} path=`{info.get('snapshot_path')}`。"
            )
            break
    lines.append("")
    lines.append(
        "**注意**：港股市值/股价默认是 **HKD**，美股是 **USD**，A 股是 **CNY**。"
        "禁止把港元市值乘以 ~7 当成人民币（那是把港元误当成美元）。"
        "港元→人民币应接近 ×0.85–0.92（随报价日变），不要用过时记忆汇率。"
    )
    return "\n".join(lines)


def _normalize_pairs_arg(
    pairs: Optional[Any],
) -> List[Tuple[str, str]]:
    """接受 MCP 扁平字符串（HKD/CNY,USD/CNY）或既有 tuple/list。"""
    if pairs is None or pairs == "":
        return []
    if isinstance(pairs, str):
        return _parse_pairs(pairs)
    out: List[Tuple[str, str]] = []
    for item in pairs:
        if isinstance(item, str):
            out.extend(_parse_pairs(item))
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            out.append((normalize_ccy(str(item[0])), normalize_ccy(str(item[1]))))
        else:
            raise ValueError(f"无法解析货币对: {item!r}（期望 HKD/CNY 或 (HKD, CNY)）")
    return out


def fx_data(
    *,
    pairs: Optional[Any] = None,
    from_ccy: Optional[str] = None,
    to_ccy: Optional[str] = None,
    amount: Optional[float] = None,
    on_date: Optional[str] = None,
    prefer_live: bool = True,
    allow_snapshot: bool = True,
    refresh: bool = False,
    check_only: bool = False,
) -> str:
    """供 tools_registry / CLI 调用；成功取数后可选刷新 snapshot。"""
    net = check_network()
    if check_only:
        return format_report([], network=net) + (
            "\n网络探测结果：\n```json\n"
            + json.dumps(net, ensure_ascii=False, indent=2)
            + "\n```\n"
        )

    refresh_note = ""
    if refresh:
        if not net.get("ok"):
            return (
                format_report([], network=net)
                + f"\n**无法刷新 snapshot**：不能访问 `{net.get('host')}`。\n"
            )
        info = refresh_snapshot(on_date=on_date)
        refresh_note = (
            f"\n已刷新 snapshot `{info['snapshot_id']}` "
            f"（quote_date={info['quote_date']}）→ `{info['dated_path']}`\n"
        )

    try:
        use_pairs: List[Tuple[str, str]] = _normalize_pairs_arg(pairs)
    except ValueError as e:
        return format_report([], network=net) + f"\n**参数错误**：{e}\n"
    if from_ccy and to_ccy:
        use_pairs.append((normalize_ccy(from_ccy), normalize_ccy(to_ccy)))
    if not use_pairs:
        # 默认给投研常用对照
        use_pairs = [
            ("USD", "CNY"),
            ("HKD", "CNY"),
            ("USD", "HKD"),
            ("CNY", "HKD"),
        ]

    rows: List[dict] = []
    for a, b in use_pairs:
        if amount is not None:
            rows.append(
                convert_amount(
                    amount,
                    a,
                    b,
                    on_date,
                    prefer_live=prefer_live,
                    allow_snapshot=allow_snapshot,
                )
            )
        else:
            rows.append(
                fetch_rate(
                    a,
                    b,
                    on_date,
                    prefer_live=prefer_live,
                    allow_snapshot=allow_snapshot,
                )
            )

    # 成功走 live 时顺带刷新 snapshot（静默失败不影响主结果）
    if prefer_live and any(r.get("source") == "frankfurter_live" for r in rows):
        try:
            refresh_snapshot(on_date=on_date)
        except Exception:  # noqa: BLE001
            pass

    return format_report(rows, amount=amount, network=net) + refresh_note


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="汇率查询/折算（Frankfurter；无网回退本地 snapshot）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--from", dest="from_ccy", default=None, help="源币种，如 HKD")
    parser.add_argument("--to", dest="to_ccy", default=None, help="目标币种，如 CNY")
    parser.add_argument(
        "--pair",
        default=None,
        help="货币对，逗号分隔，如 HKD/CNY,USD/CNY（可与 --from/--to 并用）",
    )
    parser.add_argument("--amount", type=float, default=None, help="按汇率折算的金额（from 币种）")
    parser.add_argument(
        "--date",
        default=None,
        help="报价日 YYYY-MM-DD；默认 latest（周末/假日由 API 回退到最近有报价日）",
    )
    parser.add_argument(
        "--snapshot-only",
        action="store_true",
        help="强制只用本地 snapshot，不访问外网",
    )
    parser.add_argument(
        "--no-snapshot",
        action="store_true",
        help="禁止回退 snapshot（外网失败则报错）",
    )
    parser.add_argument(
        "--check-network",
        action="store_true",
        help="只探测 api.frankfurter.dev 是否可达",
    )
    parser.add_argument(
        "--refresh-snapshot",
        action="store_true",
        help="在线拉取主流货币并写入 assets/fx_snapshots/",
    )
    args = parser.parse_args()

    pairs: List[Tuple[str, str]] = []
    if args.pair:
        try:
            pairs.extend(_parse_pairs(args.pair))
        except ValueError as e:
            parser.error(str(e))

    if (
        not args.check_network
        and not args.refresh_snapshot
        and not pairs
        and not (args.from_ccy and args.to_ccy)
    ):
        # 无参数时打印常用对 + 网络状态
        pass

    out = fx_data(
        pairs=pairs or None,
        from_ccy=args.from_ccy,
        to_ccy=args.to_ccy,
        amount=args.amount,
        on_date=args.date,
        prefer_live=not args.snapshot_only,
        allow_snapshot=not args.no_snapshot,
        refresh=args.refresh_snapshot,
        check_only=args.check_network,
    )
    print(out)


if __name__ == "__main__":
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="ignore")
    main()
