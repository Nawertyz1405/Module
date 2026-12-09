"""NawStore Photobooth library: 12 themes x layouts (spec section 7).

Every design is drawn in code (no third-party artwork, brands or characters).
Decorations are scattered only outside the photo slots, so they never cover a
face; slot rectangles never overlap. Builders follow tools/nawstore_frames.py:
each returns (kind, size, slots, RGBA overlay with transparent slots).
"""
from __future__ import annotations

import math
import random
import zlib

from PIL import ImageDraw

from nawstore_frames import (_blossom, _bow, _bunny, _gradient, _heart, _kitten, _lantern, _puppy, _punch,
                             _snowflake, _star, _text, _bear, _font)

# ----------------------------------------------------------------- layouts
# name -> (count, canvas size, slots, label)
LAYOUTS = {
    "1": (1, (1000, 1300), [[80, 200, 840, 960]], ""),
    "2s": (2, (1000, 1250), [[60, 230, 425, 800], [515, 230, 425, 800]], "Đôi"),
    "2v": (2, (1000, 1400), [[90, 215, 820, 520], [90, 775, 820, 520]], "Chồng"),
    "2p": (2, (1000, 1400), [[90, 230, 390, 500], [520, 560, 390, 500]], "Polaroid"),
    "3r": (3, (1000, 1500), [[90, 210, 820, 370], [90, 620, 820, 370], [90, 1030, 820, 370]], "Ngang"),
    "3s": (3, (600, 1600), [[70, 150, 460, 410], [70, 600, 460, 410], [70, 1050, 460, 410]], "Dải"),
    "4": (4, (1000, 1400), [[60, 230, 425, 520], [515, 230, 425, 520], [60, 790, 425, 520], [515, 790, 425, 520]], ""),
}


def _free(x, y, slots, pad):
    return not any(sx - pad < x < sx + sw + pad and sy - pad < y < sy + sh + pad for sx, sy, sw, sh in slots)


def _scatter(rng, size, slots, n, pad, draw_one):
    """Call draw_one(x, y, scale) at n random points that are clear of every slot."""
    w, h = size
    placed = tries = 0
    while placed < n and tries < n * 60:
        tries += 1
        x, y = rng.uniform(10, w - 10), rng.uniform(10, h - 10)
        if _free(x, y, slots, pad):
            draw_one(x, y, rng.uniform(0.7, 1.3))
            placed += 1


def _paw(d, cx, cy, s, fill):
    d.ellipse((cx - s * .55, cy - s * .2, cx + s * .55, cy + s * .7), fill=fill)
    for dx, dy in ((-.62, -.45), (-.22, -.8), (.22, -.8), (.62, -.45)):
        d.ellipse((cx + dx * s - s * .2, cy + dy * s - s * .22, cx + dx * s + s * .2, cy + dy * s + s * .22), fill=fill)


def _confetti(d, cx, cy, s, fill, rng):
    a = rng.uniform(0, math.pi)
    dx, dy = math.cos(a) * s, math.sin(a) * s * .4
    d.polygon([(cx - dx, cy - dy - 4), (cx + dx, cy + dy - 4), (cx + dx, cy + dy + 4), (cx - dx, cy - dy + 4)], fill=fill)


# ------------------------------------------------------------------ themes
# key: (Vietnamese name, bg top, bg bottom, title colour, sub colour, slot border, radius,
#       title, subtitle, sfSymbol, decor)
THEMES = {
    "korea": ("Seoul Mood", (247, 240, 233), (240, 226, 220), (92, 74, 66), (150, 128, 118), (255, 255, 255),
              8, "seoul day", "today  ·  us  ·  memories", "camera.macro", "korea"),
    "coquette": ("Coquette Nơ Hồng", (255, 234, 242), (252, 214, 228), (212, 82, 132), (226, 120, 160),
                 (255, 255, 255), 24, "coquette", "pink  ·  bows  ·  pearls", "heart", "bows"),
    "matcha": ("Matcha & Chill", (238, 244, 222), (212, 228, 194), (86, 124, 60), (122, 152, 96),
               (255, 252, 240), 22, "matcha & chill", "slow days  ·  green tea", "leaf", "leaves"),
    "y2k": ("Y2K Holo", (255, 196, 236), (186, 222, 255), (120, 60, 220), (90, 110, 230), (255, 255, 255),
            26, "Y2K vibes", "★ 2000s forever ★", "sparkles", "stars"),
    "pet": ("Thú Cưng Đáng Yêu", (255, 247, 232), (250, 236, 214), (176, 112, 62), (196, 146, 100),
            (255, 255, 255), 22, "pet friends", "paws  ·  cuddles  ·  love", "pawprint", "paws"),
    "love": ("Tình Yêu", (255, 222, 230), (255, 186, 204), (214, 40, 92), (230, 96, 138), (255, 255, 255),
             22, "you & me", "a little love story", "heart.fill", "hearts"),
    "bestie": ("Bạn Thân", (232, 222, 255), (210, 232, 255), (110, 70, 200), (130, 110, 210), (255, 255, 255),
               20, "besties", "friends forever", "person.2", "bestie"),
    "birthday": ("Sinh Nhật", (255, 246, 224), (255, 226, 238), (232, 92, 64), (236, 140, 80), (255, 255, 255),
                 18, "happy birthday", "make a wish ✦", "gift", "confetti"),
    "tet": ("Tết Sum Vầy", (196, 22, 32), (150, 12, 22), (255, 214, 110), (255, 230, 170), (250, 210, 120),
            14, "Chúc Mừng Năm Mới", "an khang  ·  thịnh vượng", "sparkle", "tet"),
    "noel": ("Giáng Sinh", (18, 98, 58), (10, 66, 40), (255, 255, 255), (255, 214, 214), (255, 255, 255),
             16, "Merry Christmas", "joy  ·  snow  ·  love", "snowflake", "snow"),
    "film": ("Film Cổ Điển", (26, 24, 22), (16, 15, 14), (245, 238, 225), (250, 170, 60), (240, 232, 214),
             4, "NAWSTORE FILM", "ISO 400  ·  35mm", "film", "film"),
    "gold": ("Gold by Naw", (24, 22, 20), (6, 6, 6), (226, 186, 92), (240, 220, 160), (226, 186, 92),
             2, "Locket Gold", "by Naw", "crown", "gold"),
}


def _decorate(img, key, size, slots, seed):
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    w, h = size
    pad = 26
    if key == "korea":
        _scatter(rng, size, slots, 26, pad, lambda x, y, s: d.ellipse((x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s), fill=(220, 196, 186, 200)))
    elif key == "bows":
        _scatter(rng, size, slots, 14, pad + 20, lambda x, y, s: _bow(d, x, y, 20 * s, (236, 120, 160, 255)))
        _scatter(rng, size, slots, 30, pad, lambda x, y, s: d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 255, 255, 230)))
    elif key == "leaves":
        _scatter(rng, size, slots, 36, pad, lambda x, y, s: d.ellipse((x - 14 * s, y - 6 * s, x + 14 * s, y + 6 * s), fill=(110, 156, 84, 210)))
    elif key == "stars":
        cols = [(255, 255, 255, 240), (255, 120, 210, 230), (120, 200, 255, 230)]
        _scatter(rng, size, slots, 30, pad + 10, lambda x, y, s: _star(d, x, y, 14 * s, rng.choice(cols), points=4, inner=0.3))
    elif key == "paws":
        _scatter(rng, size, slots, 18, pad + 16, lambda x, y, s: _paw(d, x, y, 18 * s, (214, 170, 120, 170)))
    elif key == "hearts":
        _scatter(rng, size, slots, 34, pad + 10, lambda x, y, s: _heart(d, x, y, 16 * s, (255, 255, 255, 170)))
    elif key == "bestie":
        cols = [(255, 214, 90, 255), (255, 150, 200, 255), (130, 200, 255, 255)]
        _scatter(rng, size, slots, 22, pad + 12, lambda x, y, s: _star(d, x, y, 15 * s, rng.choice(cols)))
    elif key == "confetti":
        cols = [(255, 120, 90, 255), (255, 200, 60, 255), (100, 190, 255, 255), (180, 120, 255, 255), (90, 210, 150, 255)]
        _scatter(rng, size, slots, 70, pad, lambda x, y, s: _confetti(d, x, y, 10 * s, rng.choice(cols), rng))
    elif key == "tet":
        _scatter(rng, size, slots, 20, pad + 20, lambda x, y, s: _blossom(d, x, y, 18 * s, (255, 210, 70, 255)))
    elif key == "snow":
        _scatter(rng, size, slots, 28, pad + 14, lambda x, y, s: _snowflake(d, x, y, 14 * s, (255, 255, 255, 220), w=2))
    elif key == "film":
        for y in range(18, h - 10, 56):
            for x in (14, w - 40):
                d.rounded_rectangle((x, y, x + 26, y + 32), 6, fill=(240, 232, 214, 255))
    elif key == "gold":
        gold = (226, 186, 92, 255)
        d.rectangle((22, 22, w - 23, h - 23), outline=gold, width=3)
        d.rectangle((34, 34, w - 35, h - 35), outline=(226, 186, 92, 110), width=1)
        _scatter(rng, size, slots, 40, pad, lambda x, y, s: d.ellipse((x - 1.6 * s, y - 1.6 * s, x + 1.6 * s, y + 1.6 * s), fill=(210, 170, 90, 200)))


def _characters(img, key, size, slots):
    """A few large cute motifs in clear margins (generic animals, no brands)."""
    d = ImageDraw.Draw(img, "RGBA")
    w, h = size
    top = min(y for _, y, _, _ in slots)
    if top < 130:
        return
    if key == "pet":
        _puppy(d, 95, top - 70, 40)
        _kitten(d, w - 95, top - 60, 36)
    elif key == "love":
        _heart(d, 90, top - 70, 34, (255, 90, 140, 255))
        _heart(d, w - 90, top - 70, 34, (255, 90, 140, 255))
    elif key == "coquette":
        _bow(d, 90, top - 72, 32, (226, 92, 140, 255))
        _bow(d, w - 90, top - 72, 32, (226, 92, 140, 255))
    elif key == "bestie":
        _bunny(d, 90, top - 40, 30)
        _bear(d, w - 90, top - 60, 36)
    elif key == "tet" and w >= 900:
        _lantern(d, 80, 30)
        _lantern(d, w - 80, 30)


def _fit(text, max_w, size, serif):
    """Largest font size (<= size) at which text fits in max_w pixels."""
    while size > 20:
        box = ImageDraw.Draw(_gradient((1, 1), (0, 0, 0), (0, 0, 0))).textbbox((0, 0), text, font=_font(size, serif))
        if box[2] - box[0] <= max_w:
            break
        size -= 2
    return size


def _builder(key, layout):
    name, top, bottom, tcol, scol, border, radius, title, sub, _sym, decor = THEMES[key]
    count, size, slots, _label = LAYOUTS[layout]
    w, h = size

    narrow = w < 800
    top_slot = min(y for _, y, _, _ in slots)
    title_y = max(60, top_slot // 2 - (12 if sub and not narrow else 0))
    bottom_edge = max(y + sh for _, y, _, sh in slots) + (80 if layout == "2p" else 0)
    foot = (bottom_edge + h) / 2
    # Keep decorations off the text, exactly like they are kept off the photos.
    text_zones = [[int(w * .08), int(title_y - 50), int(w * .84), 130 if sub and not narrow else 100],
                  [int(w * .15), int(foot - 26), int(w * .7), 52]]
    title_size = _fit(title, int(w * (0.62 if key in ("tet", "pet", "love", "coquette", "bestie") else 0.8)), 44 if narrow else 66, decor not in ("film", "stars"))

    def build():
        img = _gradient(size, top, bottom)
        _decorate(img, decor, size, slots + text_zones, zlib.crc32(f"{key}:{layout}".encode()))
        if decor == "gold":
            d = ImageDraw.Draw(img, "RGBA")
            for x, y, sw, sh in slots:
                d.rectangle((x - 10, y - 10, x + sw + 10, y + sh + 10), outline=border, width=4)
            _punch(img, slots, radius=radius)
        elif decor == "film":
            _punch(img, slots, radius=radius)
        elif layout == "2p":  # polaroid cards: wide white bottom edge
            d = ImageDraw.Draw(img, "RGBA")
            for x, y, sw, sh in slots:
                d.rectangle((x - 18, y - 18, x + sw + 18, y + sh + 80), fill=(255, 255, 255, 255))
            _punch(img, slots, radius=2, shadow=False)
        else:
            _punch(img, slots, radius=radius, border=border + (255,), pad=10, shadow=True)
        _characters(img, key, size, slots)
        _text(img, (w / 2, title_y), title, title_size, tcol + (255,), serif=decor not in ("film", "stars"))
        if sub and not narrow:
            _text(img, (w / 2, title_y + 58), sub, 26, scol + (255,))
        _text(img, (w / 2, foot), "NawStore  ·  %d ảnh" % count if narrow else "NawStore Locket  ·  %d ảnh" % count,
              24 if narrow else 28, scol + (255,))
        kind = "frame" if count == 1 else "photobooth"
        return kind, size, [list(s) for s in slots], img

    return build


PLAN = {  # which layouts each theme gets
    "1": list(THEMES),
    "2s": list(THEMES),
    "2v": list(THEMES),
    "2p": ["korea", "coquette", "y2k", "love"],
    "3r": list(THEMES),
    "3s": list(THEMES),
    "4": list(THEMES),
}

DESIGNS = {}
for _layout, _keys in PLAN.items():
    for _key in _keys:
        _name, *_rest = THEMES[_key]
        _count, _size, _slots, _label = LAYOUTS[_layout]
        _sym = THEMES[_key][9]
        _title = f"{_name} · {_count} ảnh" + (f" {_label}" if _label else "")
        _colors = ["#%02X%02X%02X" % THEMES[_key][1], "#%02X%02X%02X" % THEMES[_key][3]]
        DESIGNS[f"nws_t_{_key}_{_layout}"] = (_title, _colors, _sym, _builder(_key, _layout))
