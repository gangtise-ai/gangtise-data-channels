#!/usr/bin/env python3
"""Generate WorkBuddy / QwenWork avatars via Doubao Seedream; resize & compress.

Env:
  DOUBAO_API_KEY, DOUBAO_BASE_URL, MODEL_DOUBAO_SEEDREAM
"""
from __future__ import annotations

import base64
import io
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WB_AVATARS = ROOT / "plugins" / "workbuddy" / "avatars"
QWEN_AVATARS = ROOT / "plugins" / "qwenwork" / "avatars"

API_KEY = os.environ.get("DOUBAO_API_KEY", "")
BASE_URL = os.environ.get("DOUBAO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
MODEL = os.environ.get("MODEL_DOUBAO_SEEDREAM", "doubao-seedream-5-5-261028")

STYLE = (
    "unified professional flat illustration, soft finance theme, teal and navy palette, "
    "clean vector portrait avatar, centered character bust, no text, no watermark, "
    "square composition, friendly but serious research analyst look"
)

WB_PROMPTS = {
    "team.png": f"{STYLE}, abstract emblem of a research team: stylized building and chart motif with four small analyst silhouettes around a central shield",
    "team-lead.png": f"{STYLE}, middle-aged Chinese chief strategist, short neat hair, navy blazer, calm confident expression",
    "equity-analyst.png": f"{STYLE}, young Chinese equity analyst woman, glasses, light blue blouse, holding a tablet with a simple stock chart",
    "market-reviewer.png": f"{STYLE}, Chinese market strategist man, dark suit, looking at a candlestick chart hologram",
    "theme-researcher.png": f"{STYLE}, Chinese thematic researcher woman, blazer, notebook, industry icons subtly in background",
    "fund-analyst.png": f"{STYLE}, Chinese fund analyst man, cardigan over shirt, pie chart and ETF symbols subtly nearby",
}

QWEN_PROMPT = (
    f"{STYLE}, circular app icon for Gangtise research expert kit, stylized letter G "
    "merged with upward chart line, 200x200 ready, flat logo mark"
)


def _post_images(prompt: str, size: str = "2048x2048") -> bytes:
    import json

    body = json.dumps(
        {
            "model": MODEL,
            "prompt": prompt,
            "size": size,
            "response_format": "url",
            "watermark": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/images/generations",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    data = payload.get("data") or []
    if not data:
        raise RuntimeError(f"empty image response: {payload}")
    item = data[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    url = item.get("url")
    if not url:
        raise RuntimeError(f"no url/b64 in response: {payload}")
    with urllib.request.urlopen(url, timeout=120) as img_resp:
        return img_resp.read()


def _save_square(raw: bytes, dest: Path, edge: int, max_kb: int = 500) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    w, h = im.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    im = im.crop((left, top, left + side, top + side)).resize((edge, edge), Image.Resampling.LANCZOS)

    limit = max_kb * 1024
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    data = buf.getvalue()
    if len(data) > limit:
        pal = im.convert("P", palette=Image.ADAPTIVE, colors=128)
        buf = io.BytesIO()
        pal.save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
    if len(data) > limit:
        # WorkBuddy/Qwen accept JPG; keep stem, switch suffix
        dest = dest.with_suffix(".jpg")
        rgb = Image.new("RGB", im.size, (255, 255, 255))
        rgb.paste(im, mask=im.split()[-1])
        for q in (85, 75, 65, 55, 45):
            jbuf = io.BytesIO()
            rgb.save(jbuf, format="JPEG", quality=q, optimize=True)
            if jbuf.tell() <= limit:
                dest.write_bytes(jbuf.getvalue())
                print(f"  wrote {dest} ({dest.stat().st_size} bytes, jpeg q={q})")
                return
        raise SystemExit(f"cannot compress under {max_kb}KB: {dest}")
    dest.write_bytes(data)
    print(f"  wrote {dest} ({len(data)} bytes)")


def main() -> int:
    if not API_KEY:
        raise SystemExit("DOUBAO_API_KEY required")
    print("==> WorkBuddy avatars 512x512")
    for name, prompt in WB_PROMPTS.items():
        print(f"generating {name} ...")
        raw = _post_images(prompt)
        _save_square(raw, WB_AVATARS / name, 512)
    print("==> QwenWork icon 200x200")
    raw = _post_images(QWEN_PROMPT)
    _save_square(raw, QWEN_AVATARS / "expert.png", 200)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
