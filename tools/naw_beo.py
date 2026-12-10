"""'Bánh bèo nhào zô' group: pastel kawaii frames, drawn in code.

Every critter here (cats, bunnies, bears, puppies, whales...) is an original chibi
drawn from simple shapes: no licensed characters, no app logos. Every frame carries
the LOCKETGOLDBYNAW signature.
"""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from naw_noel2 import DANCING, INTER, F, drop_shadow, noise, paste_shadowed, sign, text_layer, textured
from naw_le2 import T, heart_poly, star_poly

GROUP = ("group_banh_beo", "Bánh bèo nhào zô 🐽")
INK = (92, 60, 54, 255)
WHITE = (255, 255, 255, 255)


# ------------------------------------------------------------------ windows
def cut(img, mask, outline=None, width=5, outline2=None):
    """Make mask (L, 255 = photo) transparent; optional outline ring(s) around it."""
    if outline2:
        ring = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(4 * width + 1)), mask)
        lay = Image.new("RGBA", img.size, outline2)
        lay.putalpha(ring)
        img.alpha_composite(lay)
    if outline:
        ring = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(2 * width + 1)), mask)
        lay = Image.new("RGBA", img.size, outline)
        lay.putalpha(ring)
        img.alpha_composite(lay)
    a = ImageChops.subtract(img.getchannel("A"), mask)
    img.putalpha(a)


def scallop_mask(size, rect, r, radius=0, m=None):
    """Window whose edges have round cloud bumps poking into the photo."""
    m = m or Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = rect
    sub = Image.new("L", size, 0)
    ImageDraw.Draw(sub).rounded_rectangle(rect, radius, fill=255)
    sd = ImageDraw.Draw(sub)
    for edge in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        (ax, ay), (bx, by) = edge
        n = max(2, int(math.hypot(bx - ax, by - ay) / (2 * r)))
        for i in range(n + 1):
            t = i / n
            cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
            sd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
    return ImageChops.lighter(m, sub)


def rect_mask(size, rects, radius=0, m=None):
    m = m or Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in rects:
        d.rounded_rectangle((x0, y0, x1, y1), radius, fill=255)
    return m


def tilted_mask(size, slot, deg, radius=40, m=None):
    """Rounded rectangle rotated by deg that fits inside slot (x, y, w, h)."""
    x, y, w, h = slot
    a = math.radians(abs(deg))
    k = min(w / (w * math.cos(a) + h * math.sin(a)), h / (w * math.sin(a) + h * math.cos(a))) * 0.985
    ww, hh = int(w * k), int(h * k)
    tile = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tile).rounded_rectangle(((w - ww) // 2, (h - hh) // 2, (w + ww) // 2, (h + hh) // 2), radius, fill=255)
    tile = tile.rotate(deg, resample=Image.BICUBIC).point(lambda v: 255 if v > 127 else 0)
    m = m or Image.new("L", size, 0)
    m.paste(tile, (x, y), tile)
    return m


def wavy_mask(size, rect, amp=10, period=60, m=None):
    x0, y0, x1, y1 = rect
    pts = []
    for x in range(x0, x1 + 1, 4):
        pts.append((x, y0 + amp + amp * math.sin((x - x0) / period * 2 * math.pi)))
    for y in range(y0, y1 + 1, 4):
        pts.append((x1 - amp - amp * math.sin((y - y0) / period * 2 * math.pi), y))
    for x in range(x1, x0 - 1, -4):
        pts.append((x, y1 - amp - amp * math.sin((x - x0) / period * 2 * math.pi)))
    for y in range(y1, y0 - 1, -4):
        pts.append((x0 + amp + amp * math.sin((y - y0) / period * 2 * math.pi), y))
    m = m or Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


# ------------------------------------------------------------------ stickers
def sticker(img, layer, xy, border=8, shadow=True):
    """Paste a drawn element with a white die-cut border."""
    full = Image.new("RGBA", img.size, (0, 0, 0, 0))
    full.alpha_composite(layer, (int(xy[0]), int(xy[1])))
    a = full.getchannel("A")
    if border:
        wb = a.filter(ImageFilter.MaxFilter(2 * border + 1))
        if shadow:
            drop_shadow(img, wb, (0, 4), 5, 0.25)
        w = Image.new("RGBA", img.size, WHITE)
        w.putalpha(wb)
        img.alpha_composite(w)
    img.alpha_composite(full)


def canvas(w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def flower(d, cx, cy, r, petal=(255, 255, 255, 255), centre=(250, 200, 60, 255), line=None):
    for k in range(5):
        a = -math.pi / 2 + 2 * math.pi * k / 5
        px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
        d.ellipse((px - r * 0.48, py - r * 0.48, px + r * 0.48, py + r * 0.48), fill=petal, outline=line, width=2 if line else 0)
    d.ellipse((cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3), fill=centre)


def cute_star(d, cx, cy, r, fill=(252, 214, 90, 255), line=None, rot=-math.pi / 2):
    d.polygon(star_poly(cx, cy, r, 0.55, 5, rot), fill=fill, outline=line, width=3 if line else 0)


def sparkle(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r), (cx + r * 0.25, cy - r * 0.25), (cx + r, cy), (cx + r * 0.25, cy + r * 0.25), (cx, cy + r),
               (cx - r * 0.25, cy + r * 0.25), (cx - r, cy), (cx - r * 0.25, cy - r * 0.25)], fill=fill)


def heart(d, cx, cy, s, fill, line=None):
    pts = heart_poly(cx, cy, s)
    d.polygon(pts, fill=fill)
    if line:
        d.line(pts + [pts[0]], fill=line, width=3)


def cloud(d, cx, cy, s, fill=WHITE, line=None):
    for dx, dy, r in ((-0.55, 0.1, 0.42), (0, -0.15, 0.55), (0.55, 0.1, 0.42), (0, 0.25, 0.45)):
        d.ellipse((cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s), fill=fill,
                  outline=line, width=3 if line else 0)
    if line:
        for dx, dy, r in ((-0.55, 0.1, 0.42), (0, -0.15, 0.55), (0.55, 0.1, 0.42), (0, 0.25, 0.45)):
            d.ellipse((cx + (dx - r) * s + 3, cy + (dy - r) * s + 3, cx + (dx + r) * s - 3, cy + (dy + r) * s - 3), fill=fill)


def ribbon(color, size):
    """Small chibi bow, 300x200 scaled to size."""
    im, d = canvas(300, 200)
    dark = tuple(int(c * 0.75) for c in color[:3]) + (255,)
    d.polygon([(150, 100), (40, 30), (20, 100), (40, 170)], fill=color, outline=dark, width=5)
    d.polygon([(150, 100), (260, 30), (280, 100), (260, 170)], fill=color, outline=dark, width=5)
    d.polygon([(140, 110), (100, 195), (130, 185)], fill=color, outline=dark, width=4)
    d.polygon([(160, 110), (200, 195), (170, 185)], fill=color, outline=dark, width=4)
    d.ellipse((120, 70, 180, 130), fill=color, outline=dark, width=5)
    return im.resize(size, Image.LANCZOS)


def critter(kind, face="smile", size=(200, 200), col=(255, 250, 244, 255), ear=(250, 186, 186, 255), bow=None,
            paws=True, line=INK):
    """Chibi head peeking over an edge: cat, bear, bunny, puppy, batcat."""
    im, d = canvas(400, 400)
    if kind == "bunny":
        for x in (120, 230):
            d.ellipse((x, 0, x + 60, 190), fill=col, outline=line, width=6)
            d.ellipse((x + 16, 30, x + 44, 160), fill=ear)
    elif kind == "bear":
        for x in (70, 250):
            d.ellipse((x, 70, x + 80, 150), fill=col, outline=line, width=6)
            d.ellipse((x + 18, 88, x + 62, 132), fill=ear)
    elif kind in ("cat", "batcat"):
        for s in (-1, 1):
            cx = 200 + s * 95
            d.polygon([(cx - 55, 160), (cx + s * 20, 50), (cx + 55, 160)], fill=col, outline=line, width=6)
            d.polygon([(cx - 28, 150), (cx + s * 14, 85), (cx + 28, 150)], fill=ear)
    if kind == "batcat":
        for s in (-1, 1):
            x = 200 + s * 150
            d.polygon([(x, 200), (x + s * 60, 140), (x + s * 50, 190), (x + s * 75, 200), (x + s * 50, 230)],
                      fill=(110, 90, 140, 255), outline=line, width=5)
    d.ellipse((60, 110, 340, 340), fill=col, outline=line, width=6)
    if kind == "puppy":
        for s in (-1, 1):
            x = 200 + s * 135
            d.ellipse((x - 40, 120, x + 40, 280), fill=col, outline=line, width=6)
    if kind == "batcat":
        d.chord((60, 110, 340, 340), 180, 360, fill=(70, 56, 90, 255), outline=line, width=6)
    blush = (250, 170, 180, 255)
    d.ellipse((95, 245, 145, 275), fill=blush)
    d.ellipse((255, 245, 305, 275), fill=blush)
    def dot(x, y):
        d.ellipse((x - 13, y - 15, x + 13, y + 15), fill=line)
        d.ellipse((x - 6, y - 10, x + 2, y - 2), fill=WHITE)
    if face == "smile":
        dot(150, 230); dot(250, 230)
    elif face == "wink":
        dot(150, 230)
        d.line((235, 218, 262, 230, 235, 242), fill=line, width=7)
    elif face == "sleep":
        d.arc((125, 210, 175, 250), 20, 160, fill=line, width=7)
        d.arc((225, 210, 275, 250), 20, 160, fill=line, width=7)
    elif face == "happy":
        d.arc((128, 215, 172, 255), 200, 340, fill=line, width=7)
        d.arc((228, 215, 272, 255), 200, 340, fill=line, width=7)
    elif face == "grump":
        d.line((130, 220, 170, 232), fill=line, width=7)
        d.line((230, 232, 270, 220), fill=line, width=7)
    d.arc((180, 250, 202, 272), 0, 180, fill=line, width=5)
    d.arc((198, 250, 220, 272), 0, 180, fill=line, width=5)
    if bow:
        im.alpha_composite(ribbon(bow, (150, 100)), (230, 80))
    if paws:
        for x in (120, 220):
            d.ellipse((x, 320, x + 64, 372), fill=col, outline=line, width=6)
    return im.resize(size, Image.LANCZOS)


def sleepy_cat(size):
    im, d = canvas(500, 360)
    col, stripe = (255, 250, 248, 255), (170, 160, 170, 255)
    d.ellipse((150, 150, 470, 340), fill=col, outline=INK, width=6)
    for x in (300, 340, 380):
        d.line((x, 160, x - 10, 200), fill=stripe, width=10)
    d.chord((380, 230, 500, 360), 180, 360, fill=col, outline=INK, width=6)
    im.alpha_composite(critter("cat", "sleep", (300, 300), paws=True), (20, 40))
    return im.resize(size, Image.LANCZOS)


def whale(size, spout=False, col=(150, 200, 240, 255)):
    im, d = canvas(520, 340)
    d.polygon([(380, 200), (500, 120), (480, 200), (510, 280)], fill=col, outline=INK, width=6)
    d.ellipse((20, 110, 430, 330), fill=col, outline=INK, width=6)
    d.chord((26, 200, 424, 326), 0, 180, fill=WHITE)
    d.arc((20, 110, 430, 330), 0, 180, fill=INK, width=6)
    d.arc((90, 190, 140, 225), 200, 340, fill=INK, width=7)
    d.ellipse((150, 200, 172, 222), fill=INK)
    d.ellipse((150, 230, 200, 252), fill=(250, 170, 180, 255))
    d.polygon([(230, 260), (300, 300), (240, 310)], fill=col, outline=INK, width=5)
    if spout:
        d.line((220, 110, 220, 50), fill=(120, 190, 240, 255), width=10)
        for s in (-1, 1):
            d.ellipse((220 + s * 30 - 22, 20, 220 + s * 30 + 22, 60), fill=(120, 190, 240, 255))
    return im.resize(size, Image.LANCZOS)


def moon(d, cx, cy, r, fill=(252, 220, 110, 255), bg=None):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=(220, 170, 60, 255), width=3)
    d.ellipse((cx - r * 0.35, cy - r * 1.05, cx + r * 1.35, cy + r * 0.65), fill=bg)


def scatter(d, rng, rect_out, rect_in, n, draw_fn):
    x0, y0, x1, y1 = rect_out
    ix0, iy0, ix1, iy1 = rect_in
    for _ in range(n * 6):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if ix0 - 10 < x < ix1 + 10 and iy0 - 10 < y < iy1 + 10:
            continue
        draw_fn(x, y)
        n -= 1
        if n <= 0:
            break


def dotted_rect(d, rect, fill, step=26, r=4, dash=False):
    x0, y0, x1, y1 = rect
    for x in range(int(x0), int(x1), step):
        for y in (y0, y1):
            if dash:
                d.line((x, y, x + step * 0.5, y), fill=fill, width=3)
            else:
                d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    for y in range(int(y0), int(y1), step):
        for x in (x0, x1):
            if dash:
                d.line((x, y, x, y + step * 0.5), fill=fill, width=3)
            else:
                d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def single_scallop(W, H, base, line, light, rect, seed):
    img = textured((W, H), base, seed, 0.03, 3, 1)
    d = ImageDraw.Draw(img)
    dotted_rect(d, (30, 30, W - 30, H - 30), light, 34, 5)
    return img


# ------------------------------------------------------------------ frames
def beo_moonkitty():
    W = H = 1000
    base, line = (226, 212, 248), (150, 110, 200, 255)
    img = single_scallop(W, H, base, line, (180, 150, 225, 255), None, 1101)
    d = ImageDraw.Draw(img)
    cloud(d, 90, 60, 150, (210, 192, 240, 255))
    cloud(d, 900, 950, 170, WHITE, line)
    cloud(d, 120, 960, 160, (240, 232, 252, 255))
    rect = (75, 95, 925, 915)
    m = scallop_mask((W, H), rect, 26)
    cut(img, m, line, 5, WHITE)
    d = ImageDraw.Draw(img)
    moon(d, 860, 110, 85, bg=base + (255,))
    cloud(d, 900, 170, 90, WHITE, line)
    rng = random.Random(3)
    for x, y in ((420, 45), (560, 970), (40, 300), (965, 420), (960, 780)):
        flower(d, x, y, 28, WHITE, (250, 200, 70, 255), line)
    for x, y in ((300, 50), (690, 40), (40, 520), (960, 600), (460, 970)):
        cute_star(d, x, y, 24, (252, 214, 90, 255), line)
    sticker(img, sleepy_cat((300, 216)), (40, 760), 0, False)
    T(img, (300, 790), "z", F(INTER % "Black", 34), line)
    T(img, (330, 760), "z", F(INTER % "Black", 44), line)
    T(img, (365, 725), "Z", F(INTER % "Black", 56), line)
    sign(img, (W / 2, 990), line, 11)
    return "frame", (W, H), [list(map(int, (rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1])))], img


def beo_whale():
    W = H = 1000
    base, line = (176, 214, 246), (60, 130, 210, 255)
    img = single_scallop(W, H, base, line, (90, 160, 230, 255), None, 1102)
    rect = (75, 80, 930, 925)
    cut(img, scallop_mask((W, H), rect, 24), line, 5)
    d = ImageDraw.Draw(img)
    d.pieslice((860, -80, 1080, 140), 90, 270, fill=(80, 150, 230, 255))
    d.ellipse((880, -60, 1060, 120), fill=(90, 160, 235, 255))
    cute_star(d, 800, 70, 40, (150, 200, 245, 255), line)
    cute_star(d, 950, 210, 34, (150, 200, 245, 255), line)
    for x, y in ((370, 40), (680, 40), (35, 270), (35, 600), (965, 600), (970, 820), (390, 970), (680, 970)):
        flower(d, x, y, 24, WHITE, (250, 200, 70, 255))
    for x, y in ((230, 40), (520, 40), (35, 440), (965, 470)):
        for k in (-1, 0, 1):
            d.line((x + k * 14, y - 12, x + k * 18, y + 6), fill=line, width=5)
    img.alpha_composite(whale((330, 216)), (10, 790))
    sign(img, (W / 2, 990), line, 11)
    return "frame", (W, H), [[75, 80, 855, 845]], img


def beo_bunnybow():
    W = H = 1000
    base, line, pink = (255, 236, 242), (236, 150, 180, 255), (246, 160, 190, 255)
    img = textured((W, H), base, 1103, 0.02, 3, 1)
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, W - 10, H - 10), outline=pink, width=10)
    rect = (60, 70, 940, 935)
    cut(img, scallop_mask((W, H), rect, 22), line, 4, WHITE)
    d = ImageDraw.Draw(img)
    for x, y in ((50, 50), (950, 50), (40, 500), (960, 500)):
        heart(d, x, y, 2.0, pink, line)
    img.alpha_composite(ribbon(pink, (180, 120)), (410, 0))
    for s in (-1, 1):
        for k in (0, 1):
            d.line((500 + s * (120 + k * 25), 20 + k * 6, 500 + s * (100 + k * 25), 50 + k * 6), fill=pink, width=6)
    img.alpha_composite(critter("bunny", "smile", (250, 250), bow=pink), (20, 760))
    d.line((280, 870, 320, 840), fill=pink, width=7)
    d.line((285, 900, 330, 890), fill=pink, width=7)
    paw, pd = canvas(120, 120)  # paw print
    pd.ellipse((25, 45, 95, 110), fill=WHITE, outline=line, width=4)
    pd.ellipse((40, 60, 80, 100), fill=pink)
    for x, y in ((15, 25), (45, 8), (75, 25)):
        pd.ellipse((x, y, x + 26, y + 30), fill=pink)
    img.alpha_composite(paw, (860, 860))
    heart(d, 920, 840, 1.6, pink, line)
    sign(img, (W / 2, 990), line, 11)
    return "frame", (W, H), [[60, 70, 880, 865]], img


def beo_batwink():
    W = H = 1000
    base, line, lilac = (226, 210, 246), (140, 100, 190, 255), (196, 170, 236, 255)
    img = textured((W, H), base, 1104, 0.05, 6, 3)
    d = ImageDraw.Draw(img)
    rect = (55, 90, 945, 925)
    cut(img, scallop_mask((W, H), rect, 28), line, 4, (240, 232, 252, 255))
    d = ImageDraw.Draw(img)
    img.alpha_composite(ribbon(lilac, (240, 150)), (380, 0))
    img.alpha_composite(ribbon(lilac, (200, 180)), (780, 10))
    heart(d, 500, 70, 1.4, (250, 160, 190, 255), line)
    heart(d, 880, 95, 1.2, (250, 160, 190, 255), line)
    sticker(img, critter("batcat", "smile", (110, 110), col=(90, 76, 110, 255), ear=(250, 170, 190, 255), paws=False), (10, 5), 4)
    for x, y in ((40, 560), (960, 380), (965, 860), (180, 50), (690, 60)):
        sparkle(d, x, y, 18, WHITE)
        sparkle(d, x, y, 12, line)
    for x, y in ((30, 290), (965, 640), (330, 960)):
        heart(d, x, y, 1.5, (250, 150, 180, 255), line)
    for x, y in ((40, 800), (960, 210)):
        cute_star(d, x, y, 28, (244, 236, 255, 255), line)
    cloud(d, 830, 960, 140, (246, 240, 255, 255), line)
    img.alpha_composite(critter("bear", "grump", (170, 170), col=(196, 176, 236, 255), ear=(170, 150, 220, 255)), (760, 820))
    img.alpha_composite(critter("batcat", "wink", (290, 290), col=(255, 250, 250, 255), ear=(250, 170, 190, 255)), (-10, 720))
    d.line((90, 720, 100, 680), fill=(250, 120, 170, 255), width=10)
    d.line((120, 725, 135, 690), fill=(250, 120, 170, 255), width=10)
    sign(img, (W / 2, 992), line, 11)
    return "frame", (W, H), [[55, 90, 890, 835]], img


def beo_whale2():
    W = H = 1000
    base, line = (186, 218, 248), (80, 150, 225, 255)
    img = single_scallop(W, H, base, line, (90, 160, 230, 255), None, 1105)
    r1, r2 = (55, 55, 945, 470), (55, 535, 945, 945)
    m = scallop_mask((W, H), r1, 22)
    m = scallop_mask((W, H), r2, 22, m=m)
    cut(img, m, line, 4, WHITE)
    d = ImageDraw.Draw(img)
    face, fd = canvas(240, 160)
    cloud(fd, 120, 85, 150, WHITE, line)
    fd.ellipse((80, 72, 94, 88), fill=INK)
    fd.line((140, 72, 156, 80, 140, 88), fill=INK, width=4)
    fd.arc((105, 85, 125, 102), 0, 180, fill=INK, width=4)
    fd.ellipse((60, 92, 80, 102), fill=(250, 170, 180, 255))
    fd.ellipse((158, 92, 178, 102), fill=(250, 170, 180, 255))
    img.alpha_composite(face, (380, 422))
    for s in (-1, 1):
        d.line((500 + s * 140, 490, 500 + s * 160, 470), fill=line, width=6)
    for x, y in ((60, 50), (380, 30), (680, 30), (30, 270), (970, 400), (30, 660), (965, 820), (390, 975), (680, 975)):
        flower(d, x, y, 24, WHITE, (250, 200, 70, 255))
    cute_star(d, 900, 70, 48, (160, 205, 245, 255), line)
    cute_star(d, 955, 130, 32, (110, 170, 240, 255), line)
    img.alpha_composite(whale((260, 172), True), (0, 820))
    cute_star(d, 920, 930, 46, (130, 185, 240, 255), line)
    sign(img, (W / 2, 993), line, 10)
    return "photobooth", (W, H), [[55, 55, 890, 415], [55, 535, 890, 410]], img


def waves(img, y, col, amp, seed):
    d = ImageDraw.Draw(img)
    pts = [(x, y + amp * math.sin(x / 70 + seed)) for x in range(0, img.width + 1, 8)]
    d.polygon(pts + [(img.width, img.height), (0, img.height)], fill=col)
    d.line(pts, fill=WHITE, width=6)


def dolphin(size):
    im, d = canvas(400, 260)
    col = (120, 180, 235, 255)
    d.polygon([(330, 150), (395, 110), (385, 160), (400, 210)], fill=col, outline=INK, width=5)
    d.ellipse((30, 60, 360, 200), fill=col, outline=INK, width=5)
    d.chord((40, 120, 340, 196), 0, 180, fill=WHITE)
    d.polygon([(0, 140), (60, 110), (60, 150)], fill=col, outline=INK, width=5)
    d.polygon([(180, 70), (230, 10), (240, 80)], fill=col, outline=INK, width=5)
    d.arc((90, 100, 120, 125), 200, 340, fill=INK, width=5)
    d.ellipse((115, 135, 145, 150), fill=(250, 170, 180, 255))
    return im.resize(size, Image.LANCZOS)


def turtle(size):
    im, d = canvas(360, 260)
    g, dg = (140, 200, 110, 255), (90, 160, 80, 255)
    for x, y in ((60, 190), (230, 200)):
        d.ellipse((x, y, x + 80, y + 40), fill=(200, 230, 150, 255), outline=INK, width=4)
    d.chord((60, 60, 290, 250), 180, 360, fill=g, outline=INK, width=5)
    d.line((60, 155, 290, 155), fill=INK, width=5)
    for x in (120, 175, 230):
        d.line((x, 80, x, 155), fill=dg, width=5)
    d.ellipse((250, 70, 350, 170), fill=(200, 230, 150, 255), outline=INK, width=5)
    d.arc((275, 105, 297, 125), 200, 340, fill=INK, width=4)
    d.line((315, 105, 330, 113, 315, 121), fill=INK, width=4)
    d.arc((295, 120, 325, 145), 0, 180, fill=INK, width=4)
    return im.resize(size, Image.LANCZOS)


def beo_ocean():
    W = H = 1000
    img = textured((W, H), (170, 214, 246), 1106, 0.04, 6, 3)
    d = ImageDraw.Draw(img)
    rng = random.Random(6)
    for _ in range(40):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 18)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(235, 248, 255, 255), width=3)
    waves(img, 50, (150, 205, 245, 255), 14, 1)
    img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    waves(img2, 900, (120, 190, 240, 255), 16, 2)
    img.alpha_composite(img2)
    sl = [[30, 110, 470, 590], [500, 300, 470, 610]]
    m = tilted_mask((W, H), sl[0], 2.5)
    m = tilted_mask((W, H), sl[1], -2.5, m=m)
    cut(img, m, (120, 180, 235, 255), 3, WHITE)
    d = ImageDraw.Draw(img)
    for i in range(5):  # palm leaves
        a = math.radians(-10 + i * 22)
        d.polygon([(0, 0), (190 * math.cos(a) - 20 * math.sin(a), 190 * math.sin(a) + 20 * math.cos(a)),
                   (210 * math.cos(a), 210 * math.sin(a))], fill=(110, 190, 80, 255))
    d.ellipse((860, -60, 1060, 140), fill=(245, 120, 120, 255))
    d.ellipse((910, -10, 1010, 90), fill=(170, 214, 246, 255))
    for a0 in (100, 190):
        d.pieslice((860, -60, 1060, 140), a0, a0 + 30, fill=WHITE)
    sticker(img, dolphin((260, 170)), (690, 90), 6)
    sticker(img, turtle((220, 160)), (40, 820), 6)
    shell, sd = canvas(120, 110)
    for k in range(7):
        a = math.radians(200 + k * 20)
        sd.pieslice((5, 5, 115, 115), 200 + k * 20, 220 + k * 20, fill=(250, 180, 190, 255), outline=INK)
    sticker(img, shell, (0, 660), 5)
    for x, y, r in ((520, 125, 30), (620, 210, 26), (60, 1000 - 180, 30), (900, 890, 40), (460, 830, 20)):
        cute_star(d, x, y, r, (252, 214, 90, 255), INK)
    img.alpha_composite(ribbon((150, 200, 245, 255), (130, 90)), (430, 500))
    sign(img, (W / 2, 990), WHITE, 11)
    return "photobooth", (W, H), sl, img


def beo_bunnybear():
    W = H = 1000
    line, pink = (220, 150, 140, 255), (246, 178, 180, 255)
    img = textured((W, H), (253, 240, 228), 1107, 0.02, 3, 1)
    d = ImageDraw.Draw(img)
    dotted_rect(d, (12, 12, W - 12, H - 12), (236, 150, 140, 255), 18, 3)
    d.rounded_rectangle((25, 150, 505, 965), 40, outline=(230, 196, 170, 255), width=8)
    d.rounded_rectangle((540, 95, 975, 965), 30, outline=(230, 196, 170, 255), width=8)
    m = rect_mask((W, H), [(40, 165, 490, 950), (555, 110, 960, 950)], 34)
    cut(img, m, line, 3)
    d = ImageDraw.Draw(img)
    d.chord((300, 20, 1000, 120), 0, 180, fill=(250, 210, 214, 255), outline=pink, width=4)
    cloud(d, 920, 55, 120, (250, 200, 210, 255), pink)
    for x, y in ((250, 50), (300, 60)):
        heart(d, x, y, 1.8, pink, line)
    for x, y in ((450, 40), (700, 40)):
        flower(d, x, y, 22, WHITE, (250, 200, 70, 255))
    img.alpha_composite(critter("bear", "wink", (240, 240), col=(255, 246, 232, 255)), (20, 0))
    bun = critter("bunny", "happy", (200, 200), col=(255, 250, 248, 255))
    img.alpha_composite(bun, (810, 800))
    straw, sd = canvas(110, 120)
    sd.polygon([(10, 30), (100, 30), (55, 115)], fill=(240, 110, 90, 255), outline=INK, width=4)
    sd.polygon([(30, 30), (55, 5), (80, 30), (55, 40)], fill=(110, 180, 80, 255))
    img.alpha_composite(straw, (760, 880))
    for x in (430, 470, 510):
        heart(d, x + 30, 985, 1.0, pink, line)
    d.line((330, 985, 430, 985), fill=line, width=3)
    d.line((580, 985, 680, 985), fill=line, width=3)
    sign(img, (200, 990), line, 10)
    return "photobooth", (W, H), [[40, 165, 450, 785], [555, 110, 405, 840]], img


def beo_sunshine3():
    W = H = 1000
    img = Image.new("RGBA", (W, H), (88, 204, 192, 255))
    d = ImageDraw.Draw(img)
    d.ellipse((-200, -260, 300, 280), fill=(244, 170, 110, 255))
    d.ellipse((760, -250, 1220, 170), fill=(252, 216, 140, 255))
    d.ellipse((-200, 780, 220, 1200), fill=(170, 130, 216, 255))
    d.ellipse((770, 720, 1200, 1180), fill=(252, 216, 140, 255))
    for x in range(20, W, 44):
        for y in range(20, H, 44):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(240, 255, 250, 200))
    rects = [(55, 105, 525, 895), (570, 105, 945, 480), (570, 525, 945, 895)]
    for r in rects:
        d.rounded_rectangle((r[0] - 14, r[1] - 14, r[2] + 14, r[3] + 14), 34, fill=(255, 250, 240, 255))
    cut(img, rect_mask((W, H), rects, 26), (240, 120, 90, 255), 3)
    d = ImageDraw.Draw(img)
    cute_star(d, 50, 40, 32, (252, 226, 120, 255), WHITE)
    flower(d, 955, 50, 34, (255, 240, 220, 255), (250, 190, 60, 255))
    flower(d, 548, 500, 34, (255, 240, 220, 255), (250, 190, 60, 255))
    flower(d, 40, 930, 32, (255, 240, 220, 255), (250, 190, 60, 255))
    d.ellipse((460, 15, 560, 75), fill=(252, 220, 90, 255), outline=WHITE, width=4)
    d.line((480, 45, 540, 45), fill=WHITE, width=3)
    d.line((510, 20, 510, 70), fill=WHITE, width=3)
    d.line((450, 905, 470, 950), fill=(60, 120, 60, 255), width=4)
    d.line((520, 905, 500, 950), fill=(60, 120, 60, 255), width=4)
    for x in (460, 505):
        d.ellipse((x - 18, 940, x + 18, 976), fill=(232, 80, 90, 255))
    cute_star(d, 960, 960, 30, (240, 120, 120, 255), WHITE)
    sign(img, (720, 975), (40, 110, 100, 255), 11)
    return "photobooth", (W, H), [[55, 105, 470, 790], [570, 105, 375, 375], [570, 525, 375, 370]], img


def beo_sweeties4():
    W = H = 1000
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    quads = [((0, 0, 500, 500), (252, 214, 226), (236, 140, 170, 255)),
             ((500, 0, 1000, 500), (204, 226, 250), (100, 150, 220, 255)),
             ((0, 500, 500, 1000), (226, 214, 248), (160, 130, 210, 255)),
             ((500, 500, 1000, 1000), (252, 234, 196), (226, 170, 90, 255))]
    m = Image.new("L", (W, H), 0)
    slots = []
    for i, (q, base, line) in enumerate(quads):
        tile = textured((500, 500), base, 1108 + i, 0.03, 3, 1)
        ImageDraw.Draw(tile).rectangle((0, 0, 499, 499), outline=line, width=4)
        img.alpha_composite(tile, q[:2])
        r = (q[0] + 45, q[1] + 45, q[2] - 45, q[3] - 45)
        slots.append([r[0], r[1], r[2] - r[0], r[3] - r[1]])
        m = scallop_mask((W, H), r, 18, m=m)
    for (q, base, line) in quads:
        qm = Image.new("L", (W, H), 0)
        qm.paste(m.crop(q), q[:2])
        cut(img, qm, line, 3, WHITE)
    d = ImageDraw.Draw(img)
    pink, blue, lil, yel = (q[2] for q in quads)
    img.alpha_composite(critter("bunny", "smile", (120, 120)), (40, 10))
    img.alpha_composite(ribbon((250, 160, 190, 255), (150, 100)), (330, 10))
    img.alpha_composite(critter("cat", "wink", (140, 140), ear=(250, 190, 120, 255)), (20, 370))
    heart(d, 470, 440, 1.8, (250, 150, 180, 255), pink)
    heart(d, 30, 350, 1.4, (250, 150, 180, 255), pink)
    flower(d, 470, 180, 22, WHITE, (250, 200, 70, 255), pink)
    cloud(d, 560, 50, 110, WHITE, blue)
    moon(d, 930, 60, 50, bg=(204, 226, 250, 255))
    img.alpha_composite(critter("bear", "smile", (140, 140)), (520, 365))
    d.ellipse((880, 420, 960, 480), fill=(196, 170, 236, 255), outline=lil, width=3)
    d.arc((850, 435, 990, 465), 160, 380, fill=(250, 220, 120, 255), width=6)
    for x, y in ((535, 200), (965, 200), (535, 380)):
        cute_star(d, x, y, 20, (252, 214, 90, 255), blue)
    img.alpha_composite(ribbon((200, 170, 240, 255), (140, 110)), (10, 510))
    for x in (50, 110):  # tulips
        d.line((x, 980, x, 920), fill=(100, 170, 90, 255), width=6)
        d.ellipse((x - 26, 880, x + 26, 935), fill=(250, 150, 170, 255), outline=lil, width=3)
    img.alpha_composite(critter("puppy", "wink", (140, 140)), (340, 860))
    for x, y in ((470, 750), (470, 880)):
        heart(d, x, y, 1.3, (196, 170, 236, 255), lil)
    for k in (0, 1):  # cherries
        d.ellipse((540 + k * 40, 570, 576 + k * 40, 606), fill=(232, 70, 80, 255))
    d.line((558, 570, 585, 530, 598, 570), fill=(90, 150, 60, 255), width=4)
    img.alpha_composite(critter("bear", "wink", (140, 140), col=(220, 170, 120, 255), ear=(190, 130, 90, 255)), (840, 510))
    pud, pd = canvas(130, 120)
    pd.polygon([(20, 110), (110, 110), (95, 40), (35, 40)], fill=(252, 210, 110, 255), outline=INK, width=4)
    pd.chord((30, 20, 100, 70), 180, 360, fill=(150, 90, 50, 255))
    pd.ellipse((55, 5, 75, 25), fill=(232, 70, 80, 255))
    img.alpha_composite(pud, (530, 860))
    img.alpha_composite(critter("bunny", "happy", (130, 130)), (850, 860))
    sign(img, (750, 993), yel, 9)
    return "photobooth", (W, H), slots, img


def bubbly(img, xy, text, size, face, rim, white=10):
    f = F(INTER % "Black", size)
    T(img, xy, text, f, WHITE, stroke=white, sfill=WHITE)
    T(img, xy, text, f, face, stroke=3, sfill=rim)


def chophat(theme):
    W = H = 1000
    if theme == "yellow":
        a, b, face, rim, frame = (250, 196, 40), (246, 180, 20), (246, 170, 40, 255), (120, 70, 20, 255), (255, 240, 200, 255)
    elif theme == "pink":
        a, b, face, rim, frame = (248, 170, 210), (236, 150, 200), (240, 90, 160, 255), (110, 30, 70, 255), (255, 220, 240, 255)
    else:
        a, b, face, rim, frame = (60, 220, 200), (110, 120, 240), (240, 80, 220, 255), (70, 20, 120, 255), (70, 40, 130, 255)
    img = Image.new("RGBA", (W, H), a + (255,))
    d = ImageDraw.Draw(img)
    if theme == "neon":
        arr = np.zeros((H, W, 3), np.float32)
        t = np.linspace(0, 1, H)[:, None, None]
        arr[:] = np.array(a) * (1 - t) + np.array(b) * t
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in range(0, W, 16):
            for y in range(0, 160, 16):
                d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 255, 60))
    else:
        for x in range(0, W, 40):
            d.rectangle((x, 0, x + 20, H), fill=b + (255,))
        for i, x in enumerate(range(0, W, 30)):
            for j, y in enumerate((0, 30)):
                d.rectangle((x, y, x + 30, y + 30), fill=WHITE if (i + j) % 2 == 0 else b + (255,))
    if theme == "neon":
        rects = [(60, 150, 520, 530), (560, 150, 1020 - 60, 530)]
        m = rect_mask((W, H), rects, 40)
        cc = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cc).ellipse((65, 570, 525, 1000 - 30), fill=255)
        m = ImageChops.lighter(m, cc)
        m = wavy_mask((W, H), (570, 580, 1020 - 50, 960), 10, 70, m=m)
        slots = [[60, 150, 460, 380], [560, 150, 400, 380], [65, 570, 460, 400], [570, 580, 400, 380]]
        cut(img, m, (70, 30, 140, 255), 4)
    else:
        rects = [(70, 145, 525, 535), (555, 145, 1000 - 70, 535), (65, 570, 525, 990 - 15), (555, 570, 1000 - 70, 975)]
        for r in rects:
            d.rounded_rectangle((r[0] - 10, r[1] - 10, r[2] + 10, r[3] + 10), 70, fill=frame)
        cut(img, rect_mask((W, H), rects, 60), rim, 2)
        slots = [[r[0], r[1], r[2] - r[0], r[3] - r[1]] for r in rects]
    d = ImageDraw.Draw(img)
    bubbly(img, (W / 2, 50), "Photo", 66, face, rim, 12)
    bubbly(img, (W / 2, 110), "booth", 66, face, rim, 12)
    for x in (330, 670):
        heart(d, x, 55, 2.0, face, rim)
    st, sd = canvas(260, 170)  # center sticker
    sd.rounded_rectangle((10, 10, 250, 160), 60, fill=(60, 30, 30, 255))
    st_img = st
    T(st_img, (110, 45), "Cho", F(INTER % "Black", 40), WHITE)
    T(st_img, (130, 92), "tui", F(INTER % "Black", 58), face)
    T(st_img, (160, 138), "phát!", F(INTER % "Black", 40), WHITE)
    sticker(img, st_img, (395, 470), 8)
    d = ImageDraw.Draw(img)
    pill, pdd = canvas(130, 56)
    pdd.rounded_rectangle((0, 0, 129, 55), 28, fill=face)
    T(pill, (65, 28), "+ Add", F(INTER % "Bold", 26), WHITE)
    sticker(img, pill, (395, 175), 5)
    if theme == "neon":
        img2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(img2)
        dd.ellipse((40, 30, 150, 90), fill=(200, 150, 240, 255), outline=rim, width=4)
        dd.arc((20, 45, 170, 80), 160, 380, fill=(250, 220, 120, 255), width=7)
        dd.ellipse((160, 20, 230, 100), fill=(140, 220, 110, 255), outline=rim, width=4)
        dd.ellipse((175, 50, 190, 70), fill=INK)
        dd.ellipse((200, 50, 215, 70), fill=INK)
        dd.ellipse((40, 130, 160, 170), fill=(160, 120, 230, 255), outline=rim, width=4)
        dd.chord((70, 110, 130, 160), 180, 360, fill=(130, 220, 240, 255))
        heart(dd, 900, 80, 3.0, (250, 80, 160, 255), rim)
        T(img2, (900, 70), "Luv", F(INTER % "Black", 28), WHITE)
        T(img2, (900, 102), "you", F(INTER % "Black", 28), (250, 200, 60, 255))
        dd.ellipse((990 - 70, 680, 990, 750), fill=(252, 224, 60, 255), outline=rim, width=4)
        dd.arc((935, 695, 975, 735), 20, 160, fill=INK, width=4)
        flower(dd, 60, 640, 40, (130, 230, 110, 255), (250, 220, 60, 255))
        dd.ellipse((30, 690, 110, 740), fill=(240, 80, 170, 255))
        dd.polygon([(30, 715), (5, 695), (5, 735)], fill=(240, 80, 170, 255))
        dd.polygon([(110, 715), (135, 695), (135, 735)], fill=(240, 80, 170, 255))
        dd.rounded_rectangle((25, 830, 125, 990), 12, fill=(240, 120, 230, 255), outline=rim, width=4)
        dd.rectangle((42, 850, 108, 905), fill=(120, 230, 140, 255))
        dd.ellipse((90, 930, 110, 950), fill=rim)
        dd.line((40, 940, 70, 940), fill=rim, width=6)
        dd.line((55, 925, 55, 955), fill=rim, width=6)
        heart(dd, 420, 940, 3.0, (250, 60, 170, 255), rim)
        for k in range(8):
            dd.ellipse((540 + k * 32, 965 + 8 * math.sin(k), 566 + k * 32, 991 + 8 * math.sin(k)),
                       fill=[(250, 90, 90), (250, 200, 60), (120, 220, 110), (110, 170, 250), (200, 120, 240)][k % 5] + (255,))
        for x, y in ((30, 330), (980, 320), (940, 470)):
            dd.polygon(star_poly(x, y, 30, 0.5), fill=(200, 110, 250, 255), outline=rim)
        img.alpha_composite(img2)
        d = ImageDraw.Draw(img)
        for r, w in ((120, 10), (85, 7), (50, 5)):
            d.polygon(star_poly(920, 940, r, 0.5), outline=(240, 120, 250, 255), width=w)
        for x, y in ((280, 60), (740, 60), (490, 1000 - 50)):
            sparkle(d, x, y, 24, (252, 230, 80, 255))
    else:
        for x, y, s in ((90, 140, 30), (130, 120, 22)):
            d.polygon(star_poly(x, y, s, 0.5), fill=(230, 230, 236, 255), outline=(150, 150, 160, 255), width=3)
        badge, bd = canvas(110, 110)
        bd.rounded_rectangle((0, 0, 109, 109), 20, fill=(70, 40, 30, 255))
        T(badge, (32, 45), "I", F(INTER % "Black", 50), face)
        heart(bd, 72, 50, 1.4, face)
        T(badge, (55, 92), "PHOTO", F(INTER % "Black", 18), WHITE)
        sticker(img, badge, (880, 105), 5)
        img.alpha_composite(ribbon((250, 220, 120, 255) if theme == "yellow" else (200, 170, 240, 255), (110, 80)), (880, 520))
        heart(d, 960, 840, 1.6, face, rim)
        d.polygon(star_poly(540, 800, 34, 0.35, 4), fill=frame, outline=rim, width=3)
        if theme == "pink":
            rad, rd = canvas(120, 100)
            rd.rounded_rectangle((0, 20, 119, 99), 18, fill=(250, 190, 210, 255), outline=rim, width=4)
            rd.ellipse((12, 35, 60, 83), fill=(230, 120, 160, 255))
            rd.rectangle((70, 40, 108, 60), fill=WHITE)
            rd.line((30, 20, 60, 0), fill=rim, width=4)
            sticker(img, rad, (20, 560), 5)
            d.line((45, 800, 80, 760), fill=(200, 200, 200, 255), width=8)
            d.ellipse((60, 720, 110, 770), fill=(240, 110, 170, 255), outline=rim, width=3)
        else:
            mega, md = canvas(110, 80)
            md.polygon([(10, 30), (70, 5), (70, 75), (10, 50)], fill=(252, 190, 60, 255), outline=rim)
            sticker(img, mega, (20, 760), 5)
    sign(img, (230, 990), rim, 10)
    return "photobooth", (W, H), slots, img


BEO = [
    ("moonkitty", "Moonlit Kitty", ["#E2D4F8", "#9670C8"], beo_moonkitty),
    ("whale", "Sleepy Whale", ["#B0D6F6", "#3C82D2"], beo_whale),
    ("bunnybow", "Bunny's Pink Bow", ["#FFECF2", "#F6A0BE"], beo_bunnybow),
    ("batwink", "Bat Kitty Wink", ["#E2D2F6", "#8C64BE"], beo_batwink),
    ("whale2", "Whale of Love", ["#BADAF8", "#5096E1"], beo_whale2),
    ("ocean", "Ocean Playdate", ["#AAD6F6", "#FCD65A"], beo_ocean),
    ("bunnybear", "Bunny & Bear", ["#FDF0E4", "#F6B2B4"], beo_bunnybear),
    ("sunshine", "Little Sunshine", ["#58CCC0", "#F4AA6E"], beo_sunshine3),
    ("sweeties", "Pastel Sweeties", ["#FCD6E2", "#CCE2FA"], beo_sweeties4),
    ("phat1", "Cho Tui Phát", ["#FAC428", "#784614"], lambda: chophat("yellow")),
    ("phat2", "Cho Tui Phát", ["#F8AAD2", "#F05AA0"], lambda: chophat("pink")),
    ("phat3", "Cho Tui Phát", ["#3CDCC8", "#F050DC"], lambda: chophat("neon")),
]
