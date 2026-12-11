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

from PIL import Image, ImageDraw, ImageFilter

from emoji_icons import render as _emoji

from nawstore_frames import (_blossom, _bow, _bunny, _gradient, _heart, _kitten, _lantern, _puppy, _punch,
                             _snowflake, _star, _text, _bear, _font)

# ----------------------------------------------------------------- layouts
# name -> (count, canvas size, slots, label)
# Square 1200x1200 so every frame fits Locket's 1:1 photo without being cropped.
# Top ~250px is kept for the title, bottom ~120px for the footer; slots live between.
LAYOUTS = {
    "1": (1, (1200, 1200), [[170, 250, 860, 800]], ""),
    "2s": (2, (1200, 1200), [[120, 320, 450, 680], [630, 320, 450, 680]], "Đôi"),
    "2v": (2, (1200, 1200), [[170, 250, 860, 370], [170, 680, 860, 370]], "Chồng"),
    "2p": (2, (1200, 1200), [[130, 270, 460, 540], [610, 430, 460, 540]], "Polaroid"),
    "3r": (3, (1200, 1200), [[190, 250, 820, 230], [190, 510, 820, 230], [190, 770, 820, 230]], "Hàng"),
    "3s": (3, (1200, 1200), [[95, 360, 315, 500], [445, 360, 315, 500], [795, 360, 315, 500]], "Bộ 3"),
    # Collage layouts: photos of different sizes, staggered. Six distinct arrangements
    # so 3-photo frames never all look the same.
    "3a": (3, (1200, 1200), [[80, 275, 540, 430], [660, 460, 430, 360], [160, 740, 410, 330]], "So le"),
    "3b": (3, (1200, 1200), [[85, 275, 360, 300], [560, 520, 530, 530], [85, 640, 400, 335]], "Lệch"),
    "3c": (3, (1200, 1200), [[90, 275, 470, 380], [640, 275, 470, 380], [90, 710, 1020, 360]], "2 trên 1 dưới"),
    "3d": (3, (1200, 1200), [[90, 275, 1020, 360], [90, 710, 470, 370], [640, 710, 470, 370]], "1 trên 2 dưới"),
    "3e": (3, (1200, 1200), [[75, 290, 420, 360], [545, 275, 480, 400], [300, 710, 560, 350]], "Giữa"),
    "3f": (3, (1200, 1200), [[80, 560, 540, 500], [700, 290, 380, 320], [700, 650, 380, 360]], "Trái lớn"),
    "4": (4, (1200, 1200), [[150, 280, 440, 380], [620, 280, 440, 380], [150, 700, 440, 380], [620, 700, 440, 380]], ""),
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
             4, "LOCKET GOLD FILM", "ISO 400  ·  35mm", "film", "film"),
    "fan": ("Fan Idol · Bias Của Tôi", (58, 20, 104), (196, 60, 160), (255, 236, 252), (255, 196, 236), (255, 255, 255),
            22, "with my bias", "me  ·  my idol  ·  forever fan", "star.fill", "stars"),
    "concert": ("Concert Night", (14, 10, 40), (60, 24, 110), (255, 255, 255), (190, 170, 255), (210, 190, 255),
                16, "CONCERT NIGHT", "★ live  ·  fan meeting  ·  2026 ★", "music.mic", "stars"),
    "beach": ("Biển Hè", (180, 230, 250), (255, 230, 190), (0, 110, 160), (40, 140, 180), (255, 255, 255),
              22, "summer vibes", "sun  ·  sea  ·  us", "sun.max", "korea"),
    "sakura": ("Hoa Anh Đào", (255, 236, 242), (250, 214, 230), (200, 80, 120), (220, 120, 150), (255, 255, 255),
               24, "sakura days", "spring  ·  bloom  ·  you", "leaf", "korea"),
    "galaxy": ("Dải Ngân Hà", (20, 16, 60), (70, 30, 120), (255, 255, 255), (200, 180, 255), (220, 210, 255),
               20, "lost in space", "stars  ·  moon  ·  dreams", "moon.stars", "stars"),
    "news": ("Báo Cũ Retro", (240, 232, 214), (226, 214, 190), (40, 34, 28), (110, 96, 80), (255, 252, 244),
             4, "THE DAILY US", "special edition  ·  vol. 26", "newspaper", "korea"),
    "strawberry": ("Sữa Dâu", (255, 240, 244), (255, 214, 226), (230, 70, 110), (240, 120, 150), (255, 255, 255),
                   26, "strawberry milk", "sweet  ·  pink  ·  yummy", "heart", "bows"),
    "cafe": ("Cà Phê Chiều", (246, 236, 222), (226, 204, 178), (110, 72, 44), (150, 110, 80), (255, 250, 240),
             16, "coffee date", "slow afternoon  ·  latte", "cup.and.saucer", "korea"),
    "school": ("Kỷ Yếu", (236, 244, 255), (214, 228, 250), (40, 70, 140), (80, 110, 170), (255, 255, 255),
               12, "class of 2026", "friends  ·  memories  ·  youth", "graduationcap", "bestie"),
    "halloween": ("Halloween", (40, 20, 50), (90, 40, 20), (255, 150, 40), (255, 200, 120), (255, 170, 60),
                  14, "spooky night", "trick or treat", "moon", "stars"),
    "valentine": ("Valentine", (255, 210, 220), (220, 40, 80), (255, 255, 255), (255, 230, 236), (255, 255, 255),
                  24, "be my valentine", "14 · 02  ·  love", "heart.fill", "hearts"),
    "travel": ("Du Lịch", (220, 240, 250), (250, 240, 220), (30, 90, 130), (90, 130, 150), (255, 255, 255),
               18, "travel diary", "boarding pass  ·  2026", "airplane", "korea"),
    "ocean": ("Đại Dương", (150, 220, 240), (40, 110, 180), (255, 255, 255), (220, 245, 255), (255, 255, 255),
              22, "under the sea", "blue  ·  bubbles  ·  calm", "drop", "korea"),
    "bear": ("Gấu Pastel", (240, 230, 255), (255, 236, 244), (150, 110, 200), (180, 140, 210), (255, 255, 255),
             28, "beary cute", "soft  ·  cozy  ·  cute", "teddybear", "bestie"),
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


# ---------------------------------------------------------------- stickers
# Die-cut emoji stickers (Noto Color Emoji, OFL): white outline + soft shadow.
STICKERS = {
    "korea": "🎀📷🫧☁️🌷✨💌",
    "coquette": "🎀🍓💗🦢🌸🍰💌",
    "matcha": "🍵🌿🍃🍡🌱🐸🧋",
    "y2k": "💿⭐🦋💖📱🌈✨",
    "pet": "🐶🐱🐾🦴🐰🐹🧶",
    "love": "💖💘💌🌹💞🧸💋",
    "bestie": "🌈🍭🫶🎈✌️💫🍦",
    "birthday": "🎂🎈🎁🥳🎉🍰🧁",
    "tet": "🧧🏮🌼🍊🎆🌸🐉",
    "noel": "🎄🎅⛄🎁❄️🦌🍪",
    "film": "🎞️📸🎬⭐",
    "gold": "👑✨💎🥂",
    "beach": "🏖️🌊🐚🍉🕶️🌴🍹",
    "sakura": "🌸🌷🍡🎐🦋💮🍓",
    "galaxy": "🌙🪐⭐🚀🌌☄️👽",
    "news": "📰☕✂️📌🖋️⭐📎",
    "strawberry": "🍓🥛🍰🎀💗🧁🍒",
    "cafe": "☕🥐🍰🍪📖🧇🌿",
    "school": "🎓📚✏️🏫🎒📏⭐",
    "halloween": "🎃👻🦇🕸️🍬🌙🧙",
    "valentine": "💘🌹🍫💌💝🧸💋",
    "travel": "✈️🧳🗺️📍🏝️📸🎫",
    "ocean": "🐠🐳🐚🫧🐙🪸🌊",
    "bear": "🧸🍼🌈☁️🍭💜🎀",
    "fan": "💜🎤🎫💖⭐🪄💌",
    "concert": "🎤🎶🎫💜✨🎆🪩",
}
_sticker_cache = {}


def _sticker(e, px):
    key = (e, px)
    if key not in _sticker_cache:
        g = _emoji(e, px)
        pad = max(6, px // 10)
        a = Image.new("L", (g.width + pad * 2, g.height + pad * 2), 0)
        a.paste(g.getchannel("A"), (pad, pad))
        outline = a.filter(ImageFilter.MaxFilter(2 * (pad // 2) + 1)).point(lambda v: 255 if v > 40 else 0)
        st = Image.new("RGBA", a.size, (255, 255, 255, 0))
        st.putalpha(outline)
        st.alpha_composite(g, (pad, pad))
        _sticker_cache[key] = st
    return _sticker_cache[key]


def _place(img, e, cx, cy, px, angle):
    st = _sticker(e, px).rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", st.size, (0, 0, 0, 0))
    sh.putalpha(st.getchannel("A").point(lambda v: v * 0.28).filter(ImageFilter.GaussianBlur(5)))
    x, y = int(cx - st.width / 2), int(cy - st.height / 2)
    img.alpha_composite(sh, (max(0, x + 4), max(0, y + 6)))
    img.alpha_composite(st, (max(0, x), max(0, y)))


def _pattern(img, key, size, zones=(), backing=None):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    _pattern_on(layer, key, size)
    if backing is not None:  # calm, solid label areas so titles stay readable
        m = ImageDraw.Draw(layer)
        for x, y, zw, zh in zones:
            m.rounded_rectangle((x, y, x + zw, y + zh), 28, fill=(0, 0, 0, 0))
    img.alpha_composite(layer)
    if backing is not None:
        d = ImageDraw.Draw(img)
        for x, y, zw, zh in zones:
            d.rounded_rectangle((x, y, x + zw, y + zh), 28, fill=backing)


PATTERN_ALIAS = {"beach": "bestie", "sakura": "love", "news": "korea", "strawberry": "coquette", "cafe": "pet",
                 "school": "korea", "valentine": "love", "travel": "korea", "ocean": "bestie", "bear": "y2k"}


def _pattern_on(img, key, size):
    key = PATTERN_ALIAS.get(key, key)
    d = ImageDraw.Draw(img)
    w, h = size
    if key in ("coquette", "matcha"):  # gingham
        col = (255, 255, 255, 70) if key == "coquette" else (255, 255, 255, 80)
        for x in range(0, w, 60):
            d.rectangle((x, 0, x + 29, h), fill=col)
        for y in range(0, h, 60):
            d.rectangle((0, y, w, y + 29), fill=col)
    elif key == "korea":  # grid paper
        for x in range(0, w, 40):
            d.line((x, 0, x, h), fill=(200, 180, 170, 60), width=1)
        for y in range(0, h, 40):
            d.line((0, y, w, y), fill=(200, 180, 170, 60), width=1)
    elif key == "y2k":  # checker
        for y in range(0, h, 80):
            for x in range(0, w, 80):
                if (x // 80 + y // 80) % 2:
                    d.rectangle((x, y, x + 79, y + 79), fill=(255, 255, 255, 45))
    elif key in ("pet", "birthday", "bestie"):  # polka dots
        col = {"pet": (214, 170, 120, 50), "birthday": (255, 170, 120, 60), "bestie": (255, 255, 255, 90)}[key]
        for j, y in enumerate(range(20, h, 70)):
            for x in range(20 + (35 if j % 2 else 0), w, 70):
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=col)
    elif key == "noel":  # candy stripes
        for x in range(-h, w, 90):
            d.polygon([(x, 0), (x + 30, 0), (x + 30 + h, h), (x + h, h)], fill=(255, 255, 255, 18))
    elif key == "love":
        for j, y in enumerate(range(30, h, 90)):
            for x in range(30 + (45 if j % 2 else 0), w, 90):
                _heart(d, x, y, 9, (255, 255, 255, 70))


def _stickers(img, key, size, slots, zones, seed):
    """Corner stickers on the photo edges plus a few in the margins (never over the
    slot centre, never on the text)."""
    rng = random.Random(seed ^ 0x5EED)
    pack = list(STICKERS[key])
    pack = [c for c in pack if c not in "\ufe0f"]
    w, h = size
    placed = []
    sparse = key in ("film", "gold")
    # corner stickers: alternate top-left / bottom-right corners of the slots
    for i, (x, y, sw, sh) in enumerate(slots):
        if sparse and i % 2:
            continue
        px = int(max(72, min(150, min(sw, sh) * 0.26)))
        corners = [(x + 8, y + 8), (x + sw - 8, y + sh - 8), (x + sw - 8, y + 8), (x + 8, y + sh - 8)]
        corners = corners[i % 4:] + corners[:i % 4]
        r = px * .6
        corner = next((c for c in corners if not any(zx - r < c[0] < zx + zw + r and zy - r < c[1] < zy + zh + r
                                                     for zx, zy, zw, zh in zones)), corners[0])
        _place(img, pack[i % len(pack)], corner[0], corner[1], px, rng.uniform(-18, 18))
        placed.append((corner[0], corner[1], px))
    # margin stickers
    n = 3 if sparse else (6 if w < 800 else 9)
    tries = 0
    while n and tries < 400:
        tries += 1
        px = rng.randint(90, 140) if w >= 800 else rng.randint(64, 96)
        cx, cy = rng.uniform(px * .6, w - px * .6), rng.uniform(px * .6, h - px * .6)
        r = px * .55
        if any(sx - r < cx < sx + sw + r and sy - r < cy < sy + sh + r for sx, sy, sw, sh in slots + zones):
            continue
        if any(math.hypot(cx - a, cy - b) < (px + q) * .6 for a, b, q in placed):
            continue
        _place(img, rng.choice(pack), cx, cy, px, rng.uniform(-22, 22))
        placed.append((cx, cy, px))
        n -= 1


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
        _pattern(img, key, size, text_zones, (top + (235,)) if PATTERN_ALIAS.get(key, key) in ("coquette", "matcha", "y2k", "korea", "love", "bestie", "birthday", "pet")
                 and sum(tcol) < 560 else None)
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
        _stickers(img, key, size, slots, text_zones, zlib.crc32(f"{key}:{layout}".encode()))
        _text(img, (w / 2, title_y), title, title_size, tcol + (255,), serif=decor not in ("film", "stars"))
        if sub and not narrow:
            _text(img, (w / 2, title_y + 58), sub, 26, scol + (255,))
        _text(img, (w / 2, foot), "LOCKETGOLDBYNAW" if narrow else "LOCKETGOLDBYNAW  ·  %d ảnh" % count,
              24 if narrow else 28, scol + (255,))
        kind = "frame" if count == 1 else "photobooth"
        return kind, size, [list(s) for s in slots], img

    return build


PLAN = {  # which layouts each theme gets
    "1": list(THEMES),
    "2s": list(THEMES),
    "2v": list(THEMES),
    "2p": ["korea", "coquette", "y2k", "love", "fan", "beach", "travel", "cafe", "sakura"],
    "4": list(THEMES),
}
# Every 3-photo frame is a staggered collage. Each theme gets two DIFFERENT arrangements,
# and the pair rotates across themes, so all six layouts appear and no two 3-frames match.
_V3 = ["3a", "3b", "3c", "3d", "3e", "3f"]
for _i, _k in enumerate(THEMES):
    for _v in dict.fromkeys([_V3[_i % 6], _V3[(_i + 3) % 6]]):
        PLAN.setdefault(_v, []).append(_k)

DESIGNS = {}
for _layout, _keys in PLAN.items():
    for _key in _keys:
        _name, *_rest = THEMES[_key]
        _count, _size, _slots, _label = LAYOUTS[_layout]
        _sym = THEMES[_key][9]
        _title = f"{_name} · {_count} ảnh" + (f" {_label}" if _label else "")
        _colors = ["#%02X%02X%02X" % THEMES[_key][1], "#%02X%02X%02X" % THEMES[_key][3]]
        DESIGNS[f"nws_t_{_key}_{_layout}"] = (_title, _colors, _sym, _builder(_key, _layout))
