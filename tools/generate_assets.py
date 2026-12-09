#!/usr/bin/env python3
"""Generate all NawStore filter assets (clean-room, no third-party artwork).

Produces, under ``assets/filters``:

* 27 frame / Photobooth overlay PNGs with fully transparent photo windows,
  sized and positioned to match ``render-presets.json``.
* Branded gradient preview icons for every AI effect.

Run:  python3 -I tools/generate_assets.py
Everything drawn here is generated from code and the project's own palette;
no reference bitmaps are read or copied.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FILTERS = ROOT / "assets" / "filters"
MANIFEST = FILTERS / "render-presets.json"
CATALOG = FILTERS / "catalog.json"

BRAND = "NawStore"


def _font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _hex(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")[:6].ljust(6, "0")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _vertical_gradient(size, top, bottom):
    w, h = size
    base = Image.new("RGB", (1, h))
    px = base.load()
    for y in range(h):
        px[0, y] = _mix(top, bottom, y / max(1, h - 1))
    return base.resize((w, h))


def _diagonal_gradient(size, colors):
    w, h = size
    img = Image.new("RGB", size)
    px = img.load()
    stops = [_hex(c) for c in colors] or [(189, 139, 35)]
    if len(stops) == 1:
        stops = [stops[0], _mix(stops[0], (255, 255, 255), 0.45)]
    n = len(stops) - 1
    for y in range(h):
        for x in range(w):
            t = (x / max(1, w - 1) + y / max(1, h - 1)) / 2
            seg = min(n - 1, int(t * n))
            lt = (t * n) - seg
            px[x, y] = _mix(stops[seg], stops[seg + 1], lt)
    return img


# --------------------------------------------------------------------------- icons
def make_icon(path: Path, name: str, colors: list[str]) -> None:
    size = (240, 240)
    img = _diagonal_gradient(size, colors).convert("RGBA")
    draw = ImageDraw.Draw(img)
    # soft vignette
    glow = Image.new("L", size, 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((40, 30, 200, 190), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    white = Image.new("RGBA", size, (255, 255, 255, 0))
    white.putalpha(glow)
    img = Image.alpha_composite(img, white)
    draw = ImageDraw.Draw(img)
    # initials from the effect name
    letters = "".join(w[0] for w in name.split()[:2] if w[:1].isalpha()).upper() or "AI"
    f = _font(104, bold=True)
    tb = draw.textbbox((0, 0), letters, font=f)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text(((size[0] - tw) / 2 - tb[0], (size[1] - th) / 2 - tb[1] - 14),
              letters, font=f, fill=(255, 255, 255, 235),
              stroke_width=3, stroke_fill=(0, 0, 0, 70))
    bf = _font(22, bold=True)
    bb = draw.textbbox((0, 0), BRAND, font=bf)
    draw.text(((size[0] - (bb[2] - bb[0])) / 2, 196), BRAND, font=bf,
              fill=(255, 255, 255, 210), stroke_width=2, stroke_fill=(0, 0, 0, 80))
    img.save(path, format="PNG")


# --------------------------------------------------------------------------- frames
def make_frame(path: Path, preset_id: str, size, slots, colors: list[str]) -> None:
    w, h = size
    seed = int(hashlib.sha256(preset_id.encode()).hexdigest(), 16)
    palette = colors if colors else [
        ["#F7C9D9", "#FCE7EF"], ["#CDE7F0", "#EAF6FB"], ["#F3E6C4", "#FBF4DF"],
        ["#D9CDF0", "#F0EAFB"], ["#CDEFD8", "#EAFBEF"],
    ][seed % 5]
    top, bottom = _hex(palette[0]), _hex(palette[-1])
    board = _vertical_gradient((w, h), top, bottom).convert("RGBA")
    # subtle paper texture lines
    tex = ImageDraw.Draw(board)
    for i in range(0, h, 26):
        tex.line([(0, i), (w, i)], fill=(255, 255, 255, 16), width=1)
    draw = ImageDraw.Draw(board)
    accent = _mix(top, (40, 40, 40), 0.35)
    # punch transparent photo windows and draw a frame border around each
    for (x, y, sw, sh) in slots:
        pad = 10
        draw.rounded_rectangle((x - pad, y - pad, x + sw + pad, y + sh + pad),
                               radius=26, fill=(255, 255, 255, 235))
        # clear the slot to full transparency
        for yy in range(y, y + sh):
            for xx in range(x, x + sw):
                board.putpixel((xx, yy), (0, 0, 0, 0))
        draw.rounded_rectangle((x - pad, y - pad, x + sw + pad, y + sh + pad),
                               radius=26, outline=accent + (255,), width=4)
    # title band
    label = preset_id.replace("_", " ").title()
    tf = _font(40, bold=True)
    bf = _font(30, bold=True)
    draw.text((w / 2, 30), BRAND + " Locket", font=tf, anchor="ma",
              fill=accent + (255,))
    footer_y = h - 52
    draw.text((w / 2, footer_y), label[:34], font=bf, anchor="ma",
              fill=accent + (235,))
    board.save(path, format="PNG")


def main() -> None:
    FILTERS.mkdir(parents=True, exist_ok=True)
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    presets = json.loads(MANIFEST.read_text(encoding="utf-8"))

    frame_assets = {}
    for pid, p in presets["presets"].items():
        fn = p["asset"].split("/")[-1]
        frame_assets[fn] = (pid, p["size"], [tuple(s) for s in p["slots"]])

    # colors per asset filename, pulled from the catalog entries
    colors_by_file: dict[str, list[str]] = {}
    name_by_file: dict[str, str] = {}
    for f in catalog["filters"]:
        url = f.get("iconUrl") or f.get("imageUrl") or ""
        fn = url.split("/")[-1]
        if fn:
            colors_by_file[fn] = f.get("colors") or ["#BD8B23", "#E0B84D"]
            name_by_file[fn] = f.get("name", "AI")

    made_frames = made_icons = 0
    for fn, (pid, size, slots) in frame_assets.items():
        make_frame(FILTERS / fn, pid, size, slots, colors_by_file.get(fn, []))
        made_frames += 1
    for fn, colors in colors_by_file.items():
        if fn in frame_assets:
            continue
        make_icon(FILTERS / fn, name_by_file.get(fn, "AI"), colors)
        made_icons += 1
    print(f"Generated {made_frames} frame overlays and {made_icons} effect icons.")


if __name__ == "__main__":
    main()
