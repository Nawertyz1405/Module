"""NawStore-original Photobooth and frame overlays, drawn entirely in code.

Each design returns (kind, size, slots, RGBA overlay). Photo slots are fully
transparent; decorations drawn afterwards may overlap slot corners like stickers.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def _font(size, serif=False):
    try:
        return ImageFont.truetype(FONT_SERIF if serif else FONT, size)
    except OSError:
        return ImageFont.load_default()


def _gradient(size, top, bottom):
    w, h = size
    col = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    return col.resize((w, h))


def _punch(img, slots, radius=18, border=None, border_w=0, pad=0, shadow=False):
    d = ImageDraw.Draw(img, "RGBA")
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for x, y, w, h in slots:
            sd.rounded_rectangle((x - pad + 6, y - pad + 10, x + w + pad + 6, y + h + pad + 10), radius + pad, fill=(0, 0, 0, 70))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(img, "RGBA")
    for x, y, w, h in slots:
        if border:
            d.rounded_rectangle((x - pad, y - pad, x + w + pad, y + h + pad), radius + pad, fill=border)
    mask = Image.new("L", img.size, 255)
    md = ImageDraw.Draw(mask)
    for x, y, w, h in slots:
        md.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius, fill=0)
    img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", img.size, 0), mask))


def _text(img, xy, text, size, fill, serif=False, stroke=0, stroke_fill=None, anchor="mm"):
    d = ImageDraw.Draw(img, "RGBA")
    d.text(xy, text, font=_font(size, serif), fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=stroke_fill)


def _heart(d, cx, cy, s, fill):
    pts = []
    for k in range(60):
        t = k / 60 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 32, cy - y * s / 32))
    d.polygon(pts, fill=fill)


def _star(d, cx, cy, r, fill, points=5, inner=0.45, rot=-90):
    pts = []
    for k in range(points * 2):
        rr = r if k % 2 == 0 else r * inner
        a = math.radians(rot + k * 180 / points)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def _snowflake(d, cx, cy, r, fill, w=3):
    for k in range(6):
        a = math.radians(k * 60)
        x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line((cx, cy, x1, y1), fill=fill, width=w)
        for f in (0.55,):
            bx, by = cx + r * f * math.cos(a), cy + r * f * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.radians(40)
                d.line((bx, by, bx + r * .3 * math.cos(b), by + r * .3 * math.sin(b)), fill=fill, width=w)


def _blossom(d, cx, cy, r, petal, centre=(200, 60, 20, 255)):
    for k in range(5):
        a = math.radians(k * 72 - 90)
        px, py = cx + r * .55 * math.cos(a), cy + r * .55 * math.sin(a)
        d.ellipse((px - r * .5, py - r * .5, px + r * .5, py + r * .5), fill=petal)
    d.ellipse((cx - r * .22, cy - r * .22, cx + r * .22, cy + r * .22), fill=centre)


def _branch(d, x0, y0, x1, y1, rng, flowers=7, r=26):
    d.line((x0, y0, x1, y1), fill=(92, 52, 30, 255), width=9)
    for k in range(flowers):
        t = (k + .5) / flowers
        bx, by = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        off = rng.uniform(-38, 38)
        fx, fy = bx + off * .6, by + off
        d.line((bx, by, fx, fy), fill=(92, 52, 30, 255), width=4)
        _blossom(d, fx, fy, r * rng.uniform(.75, 1.1), (255, 205, 40, 255))


def _lantern(d, cx, top, w=70, h=90):
    d.line((cx, 0, cx, top), fill=(210, 160, 40, 255), width=3)
    d.rounded_rectangle((cx - w * .35, top - 6, cx + w * .35, top + 6), 4, fill=(220, 170, 40, 255))
    d.ellipse((cx - w / 2, top, cx + w / 2, top + h), fill=(214, 30, 40, 255))
    for k in (-.25, 0, .25):
        d.arc((cx - w * abs(k) * 2 - 4, top, cx + w * abs(k) * 2 + 4, top + h), 270, 90, fill=(255, 120, 90, 180), width=2)
    d.rounded_rectangle((cx - w * .35, top + h - 6, cx + w * .35, top + h + 6), 4, fill=(220, 170, 40, 255))
    for k in range(5):
        x = cx - 12 + k * 6
        d.line((x, top + h + 6, x, top + h + 40), fill=(240, 190, 50, 255), width=2)


# ------------------------------------------------------------------ designs
# Square 1200x1200 layouts so frames fit Locket's 1:1 photo (no crop).
# Title lives in the top ~260px, footer in the bottom ~90px; slots sit between.
SQ = 1200
SQ4 = [[150, 300, 440, 370], [620, 300, 440, 370], [150, 710, 440, 370], [620, 710, 440, 370]]
SQ2 = [[130, 320, 460, 640], [620, 320, 460, 640]]
SQ3 = [[80, 275, 540, 430], [660, 460, 430, 360], [160, 740, 410, 330]]  # staggered collage (not plain rows)
SQ1 = [[130, 300, 940, 800]]


def film_strip():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = Image.new("RGBA", (W, H), (18, 18, 20, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(20, H - 10, 56):
        for x in (14, W - 40):
            d.rounded_rectangle((x, y, x + 26, y + 32), 6, fill=(235, 230, 220, 255))
    _punch(img, slots, radius=6)
    _text(img, (W / 2, H - 45), "LOCKETGOLDBYNAW  •  4 CUT", 34, (245, 240, 230, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in (70, W - 70):
        d.text((x, H - 45), "★", font=_font(30), fill=(250, 200, 60, 255), anchor="mm")
    return "photobooth", (W, H), slots, img


def tet_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (196, 20, 32), (130, 8, 20))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((18, 18, W - 18, H - 18), outline=(240, 190, 60, 255), width=6)
    d.rectangle((32, 32, W - 32, H - 32), outline=(240, 190, 60, 160), width=2)
    _punch(img, slots, radius=14, border=(250, 215, 120, 255), pad=8)
    d = ImageDraw.Draw(img, "RGBA")
    for cx in (75, W - 75):
        _lantern(d, cx, 60, 52, 66)
    _text(img, (W / 2, 105), "Chúc Mừng Năm Mới", 60, (255, 214, 90, 255), serif=True, stroke=3, stroke_fill=(110, 10, 10, 255))
    _text(img, (W / 2, 180), "An Khang  •  Thịnh Vượng", 34, (255, 235, 180, 255))
    rng = random.Random(7)
    _branch(d, -10, H - 20, 230, H - 220, rng)
    _branch(d, W + 10, H - 20, W - 230, H - 220, rng)
    _text(img, (W / 2, H - 70), "LOCKETGOLDBYNAW", 34, (255, 220, 120, 255))
    return "photobooth", (W, H), slots, img


def noel_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (16, 92, 52), (8, 52, 30))
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(0, 2 * (W + H), 40):  # candy-cane border
        col = (220, 30, 40, 255) if (k // 40) % 2 else (255, 255, 255, 255)
        if k < W:
            d.rectangle((k, 0, k + 40, 16), fill=col); d.rectangle((k, H - 16, k + 40, H), fill=col)
        elif k < W + H:
            y = k - W
            d.rectangle((0, y, 16, y + 40), fill=col); d.rectangle((W - 16, y, W, y + 40), fill=col)
    _punch(img, slots, radius=16, border=(255, 255, 255, 255), pad=8)
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(12)
    for _ in range(70):
        x, y = rng.uniform(20, W - 20), rng.uniform(20, H - 20)
        if any(sx - 4 < x < sx + sw + 4 and sy - 4 < y < sy + sh + 4 for sx, sy, sw, sh in slots):
            continue
        if (y < 200 or y > H - 110) and 150 < x < W - 150:  # keep titles clean
            continue
        _snowflake(d, x, y, rng.uniform(7, 16), (255, 255, 255, int(rng.uniform(150, 255))), 2)
    _star(d, 90, 95, 40, (255, 210, 60, 255))
    _star(d, W - 90, 95, 40, (255, 210, 60, 255))
    _text(img, (W / 2, 95), "Merry Christmas", 64, (255, 255, 255, 255), serif=True, stroke=3, stroke_fill=(150, 20, 30, 255))
    _text(img, (W / 2, 160), "& Happy New Year", 34, (255, 225, 150, 255))
    _text(img, (W / 2, H - 60), "LOCKETGOLDBYNAW", 34, (255, 255, 255, 255))
    return "photobooth", (W, H), slots, img


def pastel_hearts_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (255, 214, 231), (226, 214, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 50):  # soft polka dots
        for y in range(0, H, 50):
            if (x // 50 + y // 50) % 2 == 0:
                d.ellipse((x + 20, y + 20, x + 28, y + 28), fill=(255, 255, 255, 120))
    sh = [[x - 20, y - 20, w + 40, h + 90] for x, y, w, h in slots]
    for x, y, w, h in sh:  # polaroid cards with shadow
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((x + 8, y + 12, x + w + 8, y + h + 12), 10, fill=(120, 60, 120, 60))
        img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
        ImageDraw.Draw(img, "RGBA").rounded_rectangle((x, y, x + w, y + h), 10, fill=(255, 255, 255, 255))
    _punch(img, slots, radius=6)
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, w, h), cap in zip(slots, ("you", "me", "us", "forever")):
        d.text((x + w / 2, y + h + 38), cap + " ♡", font=_font(30), fill=(236, 100, 150, 255), anchor="mm")
    rng = random.Random(3)
    for _ in range(16):
        x, y = rng.choice([rng.uniform(10, 70), rng.uniform(W - 70, W - 10)]), rng.uniform(150, H - 60)
        _heart(d, x, y, rng.uniform(22, 40), (255, rng.randint(90, 150), rng.randint(150, 200), 230))
    _text(img, (W / 2, 85), "best friends", 70, (236, 72, 153, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _heart(d, W / 2 - 270, 85, 44, (255, 110, 160, 255))
    _heart(d, W / 2 + 270, 85, 44, (255, 110, 160, 255))
    _text(img, (W / 2, H - 50), "LOCKETGOLDBYNAW", 30, (170, 90, 200, 255))
    return "photobooth", (W, H), slots, img


def polaroid_frame():
    W, H = SQ, SQ
    slots = [[120, 110, 960, 830]]  # big photo, wide caption border below (polaroid look)
    img = _gradient((W, H), (253, 251, 245), (244, 240, 230))
    _punch(img, slots, radius=4)
    _text(img, (W / 2, H - 150), "LOCKETGOLDBYNAW ♡", 58, (60, 60, 70, 255), serif=True)
    _text(img, (W / 2, H - 75), "a little moment • 2026", 30, (140, 135, 125, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(W / 2 - 100, 18), (W / 2 + 100, 18), (W / 2 + 110, 96), (W / 2 - 110, 96)], fill=(250, 230, 150, 190))  # washi tape
    return "frame", (W, H), slots, img


def tet_frame():
    W, H = SQ, SQ
    slots = [[130, 280, 940, 760]]
    img = _gradient((W, H), (200, 22, 34), (140, 10, 22))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((20, 20, W - 20, H - 20), outline=(240, 190, 60, 255), width=6)
    _punch(img, slots, radius=12, border=(250, 215, 120, 255), pad=10)
    d = ImageDraw.Draw(img, "RGBA")
    _text(img, (W / 2, 105), "Chúc Mừng Năm Mới", 60, (255, 214, 90, 255), serif=True, stroke=3, stroke_fill=(110, 10, 10, 255))
    _text(img, (W / 2, 180), "Vạn Sự Như Ý", 36, (255, 235, 180, 255))
    rng = random.Random(21)
    _branch(d, -10, 300, 250, 160, rng, 6, 28)
    _branch(d, W + 10, H - 40, W - 250, H - 210, rng, 6, 28)
    _lantern(d, W - 75, 50, 52, 66)
    _lantern(d, 75, 50, 52, 66)
    _text(img, (W / 2, H - 70), "LOCKETGOLDBYNAW", 36, (255, 220, 120, 255))
    return "frame", (W, H), slots, img


def noel_frame():
    W, H = SQ, SQ
    slots = [[130, 285, 940, 755]]
    img = _gradient((W, H), (18, 96, 56), (8, 54, 32))
    _punch(img, slots, radius=16, border=(255, 255, 255, 255), pad=10)
    d = ImageDraw.Draw(img, "RGBA")
    sx0, sy0, sw0, sh0 = slots[0]
    rng = random.Random(5)
    for _ in range(60):
        x, y = rng.uniform(15, W - 15), rng.uniform(15, H - 15)
        if sx0 - 20 < x < sx0 + sw0 + 20 and sy0 - 20 < y < sy0 + sh0 + 20:
            continue
        if (y < sy0 - 10 or y > H - 120) and 160 < x < W - 160:
            continue
        _snowflake(d, x, y, rng.uniform(8, 18), (255, 255, 255, int(rng.uniform(160, 255))), 2)
    for k, x in enumerate(range(sx0 + 40, sx0 + sw0 - 20, 130)):  # string of lights over the photo edge
        col = [(255, 80, 80, 255), (255, 215, 60, 255), (90, 200, 255, 255)][k % 3]
        d.ellipse((x - 14, sy0 - 10, x + 14, sy0 + 20), fill=col)
    d.line((sx0 - 10, sy0 - 3, sx0 + sw0 + 10, sy0 - 3), fill=(30, 30, 30, 255), width=3)
    _text(img, (W / 2, 110), "Merry Christmas", 64, (255, 255, 255, 255), serif=True, stroke=3, stroke_fill=(150, 20, 30, 255))
    _star(d, 120, 110, 38, (255, 210, 60, 255))
    _star(d, W - 120, 110, 38, (255, 210, 60, 255))
    _text(img, (W / 2, H - 65), "LOCKETGOLDBYNAW", 36, (255, 255, 255, 255))
    return "frame", (W, H), slots, img


def couple_2cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ2]
    img = _gradient((W, H), (255, 222, 233), (255, 196, 214))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(9)
    for _ in range(40):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        _heart(d, x, y, rng.uniform(10, 22), (255, 255, 255, 110))
    _punch(img, slots, radius=22, border=(255, 255, 255, 255), pad=12, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _text(img, (W / 2, 110), "you & me", 84, (225, 60, 120, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, 190), "a love story in 2 cuts", 30, (200, 90, 140, 255))
    _heart(d, W / 2, H - 120, 56, (240, 70, 130, 255))
    _heart(d, W / 2 - 180, 150, 34, (255, 140, 180, 255))
    _heart(d, W / 2 + 180, 150, 34, (255, 140, 180, 255))
    _text(img, (W / 2, H - 55), "♡ forever ♡ LOCKETGOLDBYNAW", 30, (200, 90, 140, 255))
    return "photobooth", (W, H), slots, img


def film_2cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ2]
    img = Image.new("RGBA", (W, H), (24, 22, 20, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(18, H - 10, 56):
        for x in (14, W - 40):
            d.rounded_rectangle((x, y, x + 26, y + 32), 6, fill=(240, 232, 214, 255))
    _punch(img, slots, radius=6)
    d = ImageDraw.Draw(img, "RGBA")
    for i, (x, y, w, h) in enumerate(slots):
        d.text((x + 8, y + h + 6), f"NS-{i + 1:02d}A", font=_font(18), fill=(250, 170, 60, 255))
    _text(img, (W / 2, 150), "LOCKETGOLDBYNAW  •  2 CUT", 34, (245, 238, 225, 255))
    return "photobooth", (W, H), slots, img


def sky_2cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ2]
    img = _gradient((W, H), (186, 224, 255), (232, 222, 255))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(4)
    for cx, cy, sc in ((150, 1150, 1.1), (600, 1170, 1.3), (1050, 1150, 1.1), (1020, 130, .7)):
        for dx, dy, r in ((-60, 10, 45), (0, -10, 60), (60, 10, 45), (0, 25, 50)):
            d.ellipse((cx + dx * sc - r * sc, cy + dy * sc - r * sc, cx + dx * sc + r * sc, cy + dy * sc + r * sc), fill=(255, 255, 255, 235))
    for _ in range(26):
        x, y = rng.uniform(20, W - 20), rng.uniform(20, H - 20)
        if any(sx - 20 < x < sx + sw + 20 and sy - 20 < y < sy + sh + 20 for sx, sy, sw, sh in slots):
            continue
        if y < 190 and 200 < x < W - 200:
            continue
        if y > H - 120:
            continue
        _star(d, x, y, rng.uniform(8, 16), (255, 236, 140, 255))
    _punch(img, slots, radius=26, border=(255, 255, 255, 255), pad=12, shadow=True)
    _text(img, (W / 2, 120), "sky diary", 80, (95, 120, 210, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, 205), "☁  today was a good day  ☁", 26, (110, 120, 190, 255))
    _text(img, (W / 2, H - 45), "LOCKETGOLDBYNAW", 28, (100, 110, 180, 255))
    return "photobooth", (W, H), slots, img


def _dots(d, size, step, color, r=4):
    for x in range(0, size[0], step):
        for y in range(0, size[1], step):
            if (x // step + y // step) % 2 == 0:
                d.ellipse((x - r, y - r, x + r, y + r), fill=color)


def _lace(d, size, color, teeth=28, depth=22):
    w, h = size
    for i in range(teeth + 1):
        cx = w * i / teeth
        d.ellipse((cx - depth, -depth, cx + depth, depth), fill=color)
        d.ellipse((cx - depth, h - depth, cx + depth, h + depth), fill=color)
    for i in range(int(h / (2 * depth)) + 1):
        cy = 2 * depth * i
        d.ellipse((-depth, cy - depth, depth, cy + depth), fill=color)
        d.ellipse((w - depth, cy - depth, w + depth, cy + depth), fill=color)


def _bow(d, cx, cy, s, color, knot=None):
    knot = knot or color
    d.polygon([(cx, cy), (cx - s, cy - s * .7), (cx - s, cy + s * .7)], fill=color)
    d.polygon([(cx, cy), (cx + s, cy - s * .7), (cx + s, cy + s * .7)], fill=color)
    d.ellipse((cx - s * .28, cy - s * .28, cx + s * .28, cy + s * .28), fill=knot)


def _kitten(d, cx, cy, s, body=(255, 240, 245, 255), line=(120, 90, 110, 255)):
    d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=body, outline=line, width=3)
    for sx in (-1, 1):
        d.polygon([(cx + sx * s * .6, cy - s * .7), (cx + sx * s * 1.05, cy - s * 1.4),
                   (cx + sx * s * .2, cy - s * 1.05)], fill=body, outline=line)
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .5 - s * .12, cy - s * .1, cx + sx * s * .5 + s * .12, cy + s * .14), fill=line)
    d.ellipse((cx - s * .1, cy + s * .25, cx + s * .1, cy + s * .42), fill=(255, 150, 170, 255))
    for sx in (-1, 1):
        for k in range(3):
            d.line((cx + sx * s * .18, cy + s * .34 + k * 4, cx + sx * s, cy + s * .2 + k * 8), fill=line, width=2)


def lace_pastel_frame():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ1]
    img = _gradient((W, H), (255, 232, 240), (248, 226, 255))
    d = ImageDraw.Draw(img, "RGBA")
    _lace(d, (W, H), (255, 255, 255, 255))
    _dots(d, (W, H), 54, (255, 255, 255, 120), 4)
    _punch(img, slots, radius=20, border=(255, 255, 255, 255), pad=14, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _bow(d, W / 2, 255, 46, (255, 150, 185, 255), (236, 100, 150, 255))
    for cx in (170, W - 170):
        _bow(d, cx, 255, 30, (255, 180, 205, 255))
    _text(img, (W / 2, 130), "sweet day", 72, (236, 72, 140, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 32, (200, 90, 150, 255))
    return "frame", (W, H), slots, img


def y2k_holo_frame():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ1]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base = Image.new("RGB", (1, W + H))
    cols = [(255, 180, 230), (180, 220, 255), (200, 255, 230), (255, 240, 180), (220, 200, 255)]
    for y in range(W + H):
        t = y / (W + H - 1) * (len(cols) - 1)
        i = int(t); f = t - i; a = cols[i]; b = cols[min(i + 1, len(cols) - 1)]
        base.putpixel((0, y), tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3)))
    base = base.resize((W + H, W + H)).rotate(45).crop((H // 2, H // 2, H // 2 + W, H // 2 + H))
    img.paste(base, (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(60):
        import random as _r
        rng = _r.Random(_)
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        _star(d, x, y, rng.uniform(5, 13), (255, 255, 255, 180))
    _punch(img, slots, radius=28, border=(255, 255, 255, 255), pad=12, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _star(d, 170, 150, 46, (255, 255, 255, 255))
    _star(d, W - 170, 150, 46, (255, 255, 255, 255))
    _text(img, (W / 2, 150), "Y2K", 90, (255, 255, 255, 255), stroke=5, stroke_fill=(220, 120, 200, 255))
    _text(img, (W / 2, H - 60), "LOCKETGOLDBYNAW", 32, (120, 80, 140, 255))
    return "frame", (W, H), slots, img


def scrapbook_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (244, 236, 222), (232, 222, 204))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(8)
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        d.ellipse((x, y, x + 2, y + 2), fill=(180, 165, 140, 90))
    for (x, y, w, h) in slots:  # taped ripped-paper cards, slightly rotated
        card = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rectangle((20, 20, w + 40, h + 40), fill=(255, 253, 248, 255))
        card = card.rotate(rng.uniform(-5, 5), expand=False, resample=Image.BICUBIC)
        img.alpha_composite(card, (x - 30, y - 30))
    _punch(img, slots, radius=4)
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, w, h) in slots:
        tp = Image.new("RGBA", (120, 48), (250, 230, 150, 150))
        tp = tp.rotate(rng.uniform(-18, 18), expand=True)
        img.alpha_composite(tp, (int(x + w / 2 - 60), y - 34))
    _text(img, (W / 2, 150), "memories", 74, (150, 110, 70, 255), serif=True)
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW  •  scrapbook", 30, (150, 120, 85, 255))
    return "photobooth", (W, H), slots, img


def star_rainbow_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (255, 228, 240), (224, 236, 255))
    d = ImageDraw.Draw(img, "RGBA")
    bands = [(255, 190, 200), (255, 222, 180), (255, 250, 190), (200, 240, 205), (190, 220, 255), (215, 200, 255)]
    for i, col in enumerate(bands):
        d.rectangle((0, 150 + i * 14, W, 164 + i * 14), fill=col + (120,))
        d.rectangle((0, H - 150 - i * 14, W, H - 136 - i * 14), fill=col + (120,))
    rng = random.Random(2)
    for _ in range(40):
        x, y = rng.uniform(10, W - 10), rng.uniform(220, H - 220)
        if any(sx - 10 < x < sx + sw + 10 and sy - 10 < y < sy + sh + 10 for sx, sy, sw, sh in slots):
            continue
        _star(d, x, y, rng.uniform(9, 18), bands[rng.randint(0, 5)] + (255,))
    _punch(img, slots, radius=20, border=(255, 255, 255, 255), pad=10, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _star(d, 160, 150, 42, (255, 210, 90, 255))
    _star(d, W - 160, 150, 42, (255, 210, 90, 255))
    _text(img, (W / 2, 150), "super star", 70, (120, 110, 220, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (130, 120, 200, 255))
    return "photobooth", (W, H), slots, img


def kitty_pastel_2cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ2]
    img = _gradient((W, H), (255, 236, 244), (255, 224, 236))
    d = ImageDraw.Draw(img, "RGBA")
    _dots(d, (W, H), 58, (255, 255, 255, 120), 5)
    _punch(img, slots, radius=24, border=(255, 255, 255, 255), pad=12, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    # kittens sit in the top margin, fully clear of the photo slots
    _kitten(d, 180, 258, 50)
    _kitten(d, W - 180, 258, 50, (255, 235, 220, 255))
    for cx in (W / 2 - 40, W / 2 + 40):
        _bow(d, cx, 275, 22, (255, 150, 185, 255))
    _text(img, (W / 2, 150), "meow ♡ day", 64, (236, 100, 150, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (210, 110, 155, 255))
    return "photobooth", (W, H), slots, img


def floral_spring_frame():
    W, H = SQ, SQ
    slots = [[120, 300, 960, 740]]
    img = _gradient((W, H), (236, 255, 238), (248, 240, 255))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(6)
    _punch(img, slots, radius=18, border=(255, 255, 255, 255), pad=14, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    corners = [(80, 250, 1, 1), (W - 80, 250, -1, 1), (80, H - 70, 1, -1), (W - 80, H - 70, -1, -1)]
    palette = [(255, 182, 193), (255, 214, 165), (221, 190, 255), (255, 240, 170)]
    for cxc, cyc, sx, syc in corners:
        for k in range(5):
            fx = cxc + sx * rng.uniform(0, 130)
            fy = cyc + syc * rng.uniform(0, 110)
            _blossom(d, fx, fy, rng.uniform(22, 38), palette[rng.randint(0, 3)] + (255,), (255, 230, 120, 255))
    _text(img, (W / 2, 150), "in bloom", 74, (120, 180, 130, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 50), "LOCKETGOLDBYNAW", 30, (140, 170, 140, 255))
    return "frame", (W, H), slots, img


def galaxy_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (34, 18, 64), (12, 10, 36))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(11)
    for _ in range(220):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(0.5, 2.2)
        d.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, int(rng.uniform(120, 255))))
    for _ in range(5):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        _star(d, x, y, rng.uniform(10, 20), (190, 200, 255, 220))
    _punch(img, slots, radius=20, border=(255, 255, 255, 255), pad=10, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _star(d, 150, 150, 40, (255, 240, 150, 255))
    d.ellipse((W - 190, 110, W - 110, 190), outline=(255, 230, 160, 255), width=5)
    _text(img, (W / 2, 150), "to the moon", 64, (255, 255, 255, 255), serif=True, stroke=3, stroke_fill=(60, 40, 120, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (210, 210, 255, 255))
    return "photobooth", (W, H), slots, img


def birthday_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (255, 244, 224), (255, 228, 240))
    d = ImageDraw.Draw(img, "RGBA")
    pal = [(255, 120, 140), (120, 200, 255), (255, 210, 90), (150, 230, 160), (200, 160, 255)]
    rng = random.Random(14)
    for _ in range(70):
        x, y = rng.uniform(0, W), rng.uniform(250, H - 80)
        if any(sx - 8 < x < sx + sw + 8 and sy - 8 < y < sy + sh + 8 for sx, sy, sw, sh in slots):
            continue
        a = rng.uniform(0, 6.28)
        d.line((x, y, x + 14 * math.cos(a), y + 14 * math.sin(a)), fill=pal[rng.randint(0, 4)] + (255,), width=5)
    for i, x in enumerate(range(150, W - 120, 150)):  # bunting flags along the top
        col = pal[i % 5]
        d.polygon([(x - 45, 220), (x + 45, 220), (x, 280)], fill=col + (255,))
    d.line((90, 223, W - 90, 223), fill=(150, 120, 90, 255), width=3)
    _punch(img, slots, radius=18, border=(255, 255, 255, 255), pad=10, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    _text(img, (W / 2, 150), "happy birthday", 60, (236, 90, 120, 255), serif=True, stroke=3, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 50), "LOCKETGOLDBYNAW", 30, (200, 110, 130, 255))
    return "photobooth", (W, H), slots, img


def _bear(d, cx, cy, s, body=(198, 150, 100, 255), line=(120, 85, 50, 255)):
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .7 - s * .35, cy - s * .95, cx + sx * s * .7 + s * .35, cy - s * .25), fill=body, outline=line, width=3)
        d.ellipse((cx + sx * s * .7 - s * .16, cy - s * .72, cx + sx * s * .7 + s * .16, cy - s * .42), fill=line)
    d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=body, outline=line, width=3)
    d.ellipse((cx - s * .55, cy - s * .05, cx + s * .55, cy + s * .7), fill=(245, 225, 200, 255))
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .38 - s * .1, cy - s * .28, cx + sx * s * .38 + s * .1, cy - s * .08), fill=line)
    d.ellipse((cx - s * .14, cy + s * .08, cx + s * .14, cy + s * .3), fill=line)


def _bunny(d, cx, cy, s, body=(255, 250, 252, 255), line=(190, 150, 170, 255), ear=(255, 205, 220, 255)):
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .42 - s * .22, cy - s * 2.0, cx + sx * s * .42 + s * .22, cy - s * .5), fill=body, outline=line, width=3)
        d.ellipse((cx + sx * s * .42 - s * .1, cy - s * 1.8, cx + sx * s * .42 + s * .1, cy - s * .7), fill=ear)
    d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=body, outline=line, width=3)
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .4 - s * .1, cy - s * .2, cx + sx * s * .4 + s * .1, cy), fill=line)
    d.ellipse((cx - s * .12, cy + s * .05, cx + s * .12, cy + s * .22), fill=(255, 150, 175, 255))
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .55 - s * .16, cy + s * .1, cx + sx * s * .55 + s * .16, cy + s * .34), fill=(255, 200, 210, 150))


def _puppy(d, cx, cy, s, body=(240, 220, 195, 255), line=(140, 100, 70, 255), ear=(180, 130, 90, 255)):
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .85 - s * .3, cy - s * .55, cx + sx * s * .85 + s * .3, cy + s * .55), fill=ear, outline=line, width=3)
    d.ellipse((cx - s, cy - s * .85, cx + s, cy + s), fill=body, outline=line, width=3)
    for sx in (-1, 1):
        d.ellipse((cx + sx * s * .38 - s * .11, cy - s * .25, cx + sx * s * .38 + s * .11, cy - s * .02), fill=line)
    d.ellipse((cx - s * .17, cy + s * .12, cx + s * .17, cy + s * .36), fill=line)
    d.arc((cx - s * .3, cy + s * .2, cx + s * .3, cy + s * .62), 20, 160, fill=line, width=3)


def teddy_4cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ4]
    img = _gradient((W, H), (255, 240, 222), (250, 228, 206))
    d = ImageDraw.Draw(img, "RGBA")
    _dots(d, (W, H), 58, (255, 255, 255, 110), 5)
    _punch(img, slots, radius=20, border=(255, 255, 255, 255), pad=10, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    # bears sit in the top margin and in the gap between the two rows, clear of photos
    _bear(d, 180, 258, 48)
    _bear(d, W - 180, 258, 48, (225, 180, 140, 255))
    _bear(d, W / 2, 690, 34, (210, 165, 120, 255))
    _text(img, (W / 2, 150), "teddy day", 68, (150, 100, 60, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (160, 115, 75, 255))
    return "photobooth", (W, H), slots, img


def bunny_frame():
    W, H = SQ, SQ
    slots = [[130, 345, 940, 700]]
    img = _gradient((W, H), (255, 240, 246), (240, 246, 255))
    d = ImageDraw.Draw(img, "RGBA")
    _dots(d, (W, H), 56, (255, 255, 255, 120), 5)
    _punch(img, slots, radius=20, border=(255, 255, 255, 255), pad=14, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    # bunnies peek in the top margin, above the photo
    _bunny(d, 230, 285, 52)
    _bunny(d, W - 230, 285, 52, (255, 248, 240, 255), (180, 160, 190, 255), (210, 220, 255, 255))
    for cx in (175, W - 175):
        _bow(d, cx, H - 55, 26, (255, 160, 190, 255))
    _text(img, (W / 2, 150), "hop hop ♡", 70, (236, 120, 160, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (200, 120, 160, 255))
    return "frame", (W, H), slots, img


def puppy_2cut():
    W, H = SQ, SQ
    slots = [list(s) for s in SQ2]
    img = _gradient((W, H), (255, 246, 230), (250, 238, 220))
    d = ImageDraw.Draw(img, "RGBA")
    _dots(d, (W, H), 58, (255, 255, 255, 110), 5)
    _punch(img, slots, radius=24, border=(255, 255, 255, 255), pad=12, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    # puppies sit in the top margin, fully clear of the photo slots
    _puppy(d, 180, 258, 48)
    _puppy(d, W - 180, 258, 48, (225, 200, 170, 255))
    for cx in (W / 2 - 40, W / 2 + 40):
        d.ellipse((cx - 8, 266, cx + 8, 282), fill=(255, 180, 120, 255))
    _text(img, (W / 2, 150), "woof ♡ day", 62, (180, 120, 70, 255), serif=True, stroke=4, stroke_fill=(255, 255, 255, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (175, 125, 80, 255))
    return "photobooth", (W, H), slots, img


# ---------------------------------------------------------------- 3-photo booths
# Square 1200x1200: title in the top margin, 3 wide strips, footer at the bottom.
_ROWS3 = [list(r) for r in SQ3]
# Six distinct 3-photo collage arrangements (shared with photobooth_themes) so no two 3-cut
# frames share a layout. Each builder below picks a different one.
COLL3 = [
    [[80, 275, 540, 430], [660, 460, 430, 360], [160, 740, 410, 330]],
    [[85, 275, 360, 300], [560, 520, 530, 530], [85, 640, 400, 335]],
    [[90, 275, 470, 380], [640, 275, 470, 380], [90, 710, 1020, 360]],
    [[90, 275, 1020, 360], [90, 710, 470, 370], [640, 710, 470, 370]],
    [[75, 290, 420, 360], [545, 275, 480, 400], [300, 710, 560, 350]],
    [[80, 560, 540, 500], [700, 290, 380, 320], [700, 650, 380, 360]],
]


def film_3cut():
    W, H = SQ, SQ
    slots = [list(r) for r in COLL3[0]]
    img = Image.new("RGBA", (W, H), (24, 22, 20, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(18, H - 10, 56):
        for x in (14, W - 40):
            d.rounded_rectangle((x, y, x + 26, y + 32), 6, fill=(240, 232, 214, 255))
    _punch(img, slots, radius=6)
    d = ImageDraw.Draw(img, "RGBA")
    for i, (x, y, w, h) in enumerate(slots):
        d.text((x + 8, y + h + 6), f"NS-{i + 1:02d}B", font=_font(18), fill=(250, 170, 60, 255))
    _text(img, (W / 2, 150), "LOCKETGOLDBYNAW  •  3 CUT", 34, (245, 238, 225, 255))
    return "photobooth", (W, H), [list(r) for r in slots], img


def cyber_3cut():
    W, H = SQ, SQ
    rows = [list(r) for r in COLL3[1]]
    img = _gradient((W, H), (14, 10, 40), (40, 8, 60))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 50):
        d.line((x, 0, x, H), fill=(0, 240, 255, 28), width=1)
    for y in range(0, H, 50):
        d.line((0, y, W, y), fill=(255, 0, 200, 22), width=1)
    for x, y, w, h in rows:  # neon double outline
        d.rounded_rectangle((x - 16, y - 16, x + w + 16, y + h + 16), 18, outline=(255, 40, 210, 255), width=4)
        d.rounded_rectangle((x - 8, y - 8, x + w + 8, y + h + 8), 12, outline=(0, 240, 255, 255), width=4)
    _punch(img, rows, radius=8)
    _text(img, (W / 2, 150), "CYBER BOOTH", 72, (0, 240, 255, 255), stroke=3, stroke_fill=(255, 40, 210, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW  //  3 CUT", 30, (255, 120, 230, 255))
    return "photobooth", (W, H), [list(r) for r in rows], img


def matcha_3cut():
    W, H = SQ, SQ
    rows = [list(r) for r in COLL3[2]]
    img = _gradient((W, H), (238, 244, 222), (214, 230, 196))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(33)
    for _ in range(26):  # little leaves in the margins
        x, y = rng.choice([rng.uniform(10, 70), rng.uniform(W - 70, W - 10)]), rng.uniform(300, H - 80)
        r = rng.uniform(10, 18)
        d.ellipse((x - r, y - r / 2, x + r, y + r / 2), fill=(120, 160, 90, 200))
    _punch(img, rows, radius=24, border=(255, 252, 240, 255), pad=12, shadow=True)
    _text(img, (W / 2, 130), "matcha & chill", 74, (86, 124, 60, 255), serif=True)
    _text(img, (W / 2, 200), "slow days  •  green tea  •  good vibes", 26, (120, 150, 96, 255))
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW", 30, (86, 124, 60, 255))
    return "photobooth", (W, H), [list(r) for r in rows], img


def coquette_3cut():
    W, H = SQ, SQ
    rows = [list(r) for r in COLL3[3]]
    img = _gradient((W, H), (255, 232, 240), (252, 214, 228))
    d = ImageDraw.Draw(img, "RGBA")
    _dots(d, (W, H), 44, (255, 255, 255, 150), r=4)
    _punch(img, rows, radius=26, border=(255, 255, 255, 255), pad=12, shadow=True)
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, w, h in rows:  # bows sit in the gap above each photo
        _bow(d, x + w / 2, y - 24, 22, (236, 110, 150, 255))
    _text(img, (W / 2, 150), "coquette", 80, (214, 84, 132, 255), serif=True)
    _text(img, (W / 2, H - 55), "♡  LOCKETGOLDBYNAW  ♡", 30, (214, 84, 132, 255))
    return "photobooth", (W, H), [list(r) for r in rows], img


def seoul_3cut():
    W, H = SQ, SQ
    rows = [list(r) for r in COLL3[4]]
    img = Image.new("RGBA", (W, H), (246, 241, 233, 255))
    _punch(img, rows, radius=4)
    d = ImageDraw.Draw(img, "RGBA")
    _text(img, (190, 150), "seoul mood", 60, (70, 62, 56, 255), anchor="lm")
    _text(img, (W - 190, 158), "3 cuts", 30, (150, 140, 130, 255), anchor="rm")
    d.line((190, 200, W - 190, 200), fill=(70, 62, 56, 255), width=2)
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW  ·  PHOTOBOOTH", 26, (120, 110, 100, 255))
    return "photobooth", (W, H), [list(r) for r in rows], img


def gold_naw_3cut():
    W, H = SQ, SQ
    rows = [list(r) for r in COLL3[5]]
    img = _gradient((W, H), (22, 20, 18), (6, 6, 6))
    d = ImageDraw.Draw(img, "RGBA")
    gold = (226, 186, 92, 255)
    d.rectangle((24, 24, W - 25, H - 25), outline=gold, width=3)
    d.rectangle((36, 36, W - 37, H - 37), outline=(226, 186, 92, 120), width=1)
    for x, y, w, h in rows:
        d.rectangle((x - 10, y - 10, x + w + 10, y + h + 10), outline=gold, width=4)
    _punch(img, rows, radius=2)
    _text(img, (W / 2, 140), "Locket Gold", 70, gold, serif=True)
    _text(img, (W / 2, 210), "by  Naw", 34, (240, 220, 160, 255), serif=True)
    _text(img, (W / 2, H - 55), "LOCKETGOLDBYNAW  ·  EST. 14.05.2026", 26, gold)
    return "photobooth", (W, H), [list(r) for r in rows], img


# id -> (catalog name, colors, sfSymbol, builder)
DESIGNS = {
    "nws_pb_film_strip": ("Film 4 Cut", ["#18181B", "#F5F0E6"], "film.stack", film_strip),
    "nws_pb_tet": ("Photobooth Tết", ["#C41420", "#F0BE3C"], "square.grid.2x2", tet_4cut),
    "nws_pb_noel": ("Photobooth Noel", ["#105C34", "#DC1E28"], "square.grid.2x2", noel_4cut),
    "nws_pb_bestie": ("Best Friends 4 Cut", ["#FFD6E7", "#E2D6FF"], "heart.square", pastel_hearts_4cut),
    "nws_pb2_couple": ("Couple 2 Cut", ["#FFDEE9", "#E13C78"], "heart.rectangle", couple_2cut),
    "nws_pb2_film": ("Film 2 Cut", ["#181614", "#F0E8D6"], "film", film_2cut),
    "nws_pb2_sky": ("Sky Diary 2 Cut", ["#BAE0FF", "#E8DEFF"], "cloud", sky_2cut),
    "nws_frame_lace": ("Khung Ren Pastel", ["#FFE8F0", "#F8E2FF"], "heart", lace_pastel_frame),
    "nws_frame_y2k": ("Khung Y2K Holo", ["#FFB4E6", "#B4DCFF"], "sparkles", y2k_holo_frame),
    "nws_frame_floral": ("Khung Hoa Xuân", ["#ECFFEE", "#F8F0FF"], "leaf", floral_spring_frame),
    "nws_pb_scrapbook": ("Scrapbook 4 Cut", ["#F4ECDE", "#E8DECC"], "square.grid.2x2", scrapbook_4cut),
    "nws_pb_starrainbow": ("Super Star 4 Cut", ["#FFE4F0", "#E0ECFF"], "star", star_rainbow_4cut),
    "nws_pb_galaxy": ("Galaxy 4 Cut", ["#221240", "#0C0A24"], "moon.stars", galaxy_4cut),
    "nws_pb_birthday": ("Birthday 4 Cut", ["#FFF4E0", "#FFE4F0"], "gift", birthday_4cut),
    "nws_pb2_kitty": ("Kitty 2 Cut", ["#FFECF4", "#FFE0EC"], "pawprint", kitty_pastel_2cut),
    "nws_pb_teddy": ("Teddy 4 Cut", ["#FFF0DE", "#FAE4CE"], "pawprint", teddy_4cut),
    "nws_frame_bunny": ("Khung Thỏ Bông", ["#FFF0F6", "#F0F6FF"], "hare", bunny_frame),
    "nws_pb2_puppy": ("Puppy 2 Cut", ["#FFF6E6", "#FAEEDC"], "pawprint", puppy_2cut),
    "nws_pb3_film": ("Film 3 Cut", ["#181614", "#F0E8D6"], "film", film_3cut),
    "nws_pb3_cyber": ("Cyber Neon 3 Cut", ["#0E0A28", "#FF28D2"], "bolt", cyber_3cut),
    "nws_pb3_matcha": ("Matcha 3 Cut", ["#EEF4DE", "#56783C"], "leaf", matcha_3cut),
    "nws_pb3_coquette": ("Coquette 3 Cut", ["#FFE8F0", "#D65484"], "heart", coquette_3cut),
    "nws_pb3_seoul": ("Seoul Mood 3 Cut", ["#F6F1E9", "#463E38"], "square.split.1x2", seoul_3cut),
    "nws_pb3_gold": ("Gold by Naw 3 Cut", ["#161412", "#E2BA5C"], "crown", gold_naw_3cut),
    "nws_frame_polaroid": ("Khung Polaroid", ["#FDFBF5", "#F4F0E6"], "photo", polaroid_frame),
    "nws_frame_tet": ("Khung Tết", ["#C81622", "#F0BE3C"], "photo", tet_frame),
    "nws_frame_noel": ("Khung Noel", ["#126038", "#FFFFFF"], "photo", noel_frame),
}


def build(fid):
    """Render a design and make everything outside the photo slots fully opaque,
    so semi-transparent decorations never let the photo show through."""
    kind, size, slots, img = DESIGNS[fid][3]()
    outside = Image.new("L", size, 255)
    d = ImageDraw.Draw(outside)
    for x, y, w, h in slots:
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=0)
    img.putalpha(Image.composite(Image.new("L", size, 255), img.getchannel("A"), outside))
    return kind, size, slots, img
