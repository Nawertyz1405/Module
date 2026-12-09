"""Quick stickers from the owner's own artwork in custom_stickers/ (no AI, ~1 s).

Put a transparent PNG (the sticker drawing, background removed) in custom_stickers/.
Each one becomes a filter "nws_sk_<name>": a single-slot frame whose photo slot is the
whole 1080x1080 canvas, with the sticker (white die-cut outline + soft shadow) on top.
Optional custom_stickers/stickers.json: {"file.png": {"name": "Tên", "pos": "center"|"top-left"|
"top-right"|"bottom-left"|"bottom-right", "size": 0.2-0.8, "angle": -30..30}}
"""
import json
import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "custom_stickers"
S = 1080
POS = {"center": (0.5, 0.55), "top-left": (0.27, 0.27), "top-right": (0.73, 0.27),
       "bottom-left": (0.27, 0.73), "bottom-right": (0.73, 0.73)}


def _slug(stem):
    t = unicodedata.normalize("NFKD", stem.replace("đ", "d").replace("Đ", "D"))
    t = re.sub(r"[^a-z0-9]+", "", t.encode("ascii", "ignore").decode().lower())
    return t[:20] or "sticker"


def _settings():
    try:
        return json.loads((FOLDER / "stickers.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _load(path):
    g = Image.open(path).convert("RGBA")
    box = g.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
    if not box or g.getchannel("A").getextrema()[0] == 255:
        raise ValueError("needs a transparent background")
    return g.crop(box)


def die_cut(g, px):
    scale = px / max(g.size)
    g = g.resize((max(1, round(g.width * scale)), max(1, round(g.height * scale))), Image.LANCZOS)
    pad = max(10, px // 22)
    a = Image.new("L", (g.width + pad * 2, g.height + pad * 2), 0)
    a.paste(g.getchannel("A"), (pad, pad))
    outline = a.filter(ImageFilter.MaxFilter(2 * pad - 1)).filter(ImageFilter.GaussianBlur(1.2))
    outline = outline.point(lambda v: 255 if v > 90 else int(v * 255 / 90))
    st = Image.new("RGBA", a.size, (255, 255, 255, 0))
    st.putalpha(outline)
    st.alpha_composite(g, (pad, pad))
    return st


def draw(g, pos="center", size=0.55, angle=0):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    st = die_cut(g, int(S * max(0.2, min(0.8, size)))).rotate(max(-30, min(30, angle)), resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", st.size, (0, 0, 0, 0))
    sh.putalpha(st.getchannel("A").point(lambda v: v * 0.35).filter(ImageFilter.GaussianBlur(10)))
    fx, fy = POS.get(pos, POS["center"])
    x = int(min(max(0, S * fx - st.width / 2), S - st.width))
    y = int(min(max(0, S * fy - st.height / 2), S - st.height))
    img.alpha_composite(sh, (min(S - st.width, x + 6), min(S - st.height, y + 12)))
    img.alpha_composite(st, (x, y))
    return img


def icon(g, size=240):
    st = die_cut(g, 200)
    st.thumbnail((size - 8, size - 8), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(st, ((size - st.width) // 2, (size - st.height) // 2))
    return out


def load():
    """{id: (name, colours, symbol, builder)} for every usable PNG in custom_stickers/."""
    out, cfg = {}, _settings()
    for path in sorted(FOLDER.glob("*.png")) if FOLDER.is_dir() else []:
        try:
            g = _load(path)
        except (OSError, ValueError) as e:
            print(f"custom_stickers: skip {path.name}: {e}")
            continue
        c = cfg.get(path.name, {}) if isinstance(cfg.get(path.name), dict) else {}
        fid = "nws_sk_" + _slug(path.stem)
        while fid in out:
            fid += "x"
        name = str(c.get("name") or path.stem.replace("_", " ").title())[:40]
        small = g.copy()
        small.thumbnail((64, 64))
        r, gg, b = [int(v) for v in small.convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0))]
        colors = ["#%02X%02X%02X" % (r // 3, gg // 3, b // 3), "#%02X%02X%02X" % (r, gg, b)]
        opts = (str(c.get("pos", "center")), float(c.get("size", 0.55)), float(c.get("angle", 0)))
        out[fid] = (name, colors, "face.smiling",
                    (lambda g=g, o=opts: ("frame", (S, S), [[0, 0, S, S]], draw(g, *o))), g)
    return out


_ALL = load()
DESIGNS = {k: v[:4] for k, v in _ALL.items()}
ICON_SOURCE = {k: v[4] for k, v in _ALL.items()}
GROUP = ("group_quick_stickers", "Sticker 🔥", list(DESIGNS))
