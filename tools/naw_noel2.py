"""BST Noel, second set: scrapbook-style Christmas frames for Locket Gold by Naw.

Everything is drawn in code: velvet and felt textures, pine branches, ribbon bows,
torn paper, grid paper, candy stripes. Fonts are OFL (tools/fonts). No third-party
artwork, characters or brands. Every frame carries the LOCKETGOLDBYNAW signature.

Tilted or torn windows are cut inside an axis-aligned slot: the backend fills the
whole slot rectangle with the photo and the frame covers everything but the window.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
VIBES = os.path.join(HERE, "GreatVibes-Regular.ttf")
DANCING = os.path.join(HERE, "DancingScript.ttf")
PLAYFAIR = os.path.join(HERE, "PlayfairDisplay.ttf")
ANTON = os.path.join(HERE, "Anton-Regular.ttf")
OSWALD = os.path.join(HERE, "Oswald.ttf")
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
SIGN = "LOCKETGOLDBYNAW"


def F(path, size, weight=None):
    try:
        f = ImageFont.truetype(path, int(size))
    except OSError:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(size))
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def spaced(d, xy, text, fnt, fill, gap, anchor="mm"):
    widths = [d.textlength(c, font=fnt) for c in text]
    total = sum(widths) + gap * (len(text) - 1)
    x, y = xy
    x = x - total / 2 if anchor == "mm" else x - total if anchor == "rm" else x
    for c, wd in zip(text, widths):
        d.text((x, y), c, font=fnt, fill=fill, anchor="lm")
        x += wd + gap


def sign(img, xy, fill, size=22, anchor="mm"):
    spaced(ImageDraw.Draw(img), xy, SIGN, F(INTER % "SemiBold", size), fill, size * 0.12, anchor)


# ------------------------------------------------------------------ textures
def noise(size, seed, scale=1.0, blur=0):
    rng = np.random.default_rng(seed)
    w, h = size
    a = rng.normal(0, 1, (int(h / scale) + 1, int(w / scale) + 1)).astype(np.float32)
    im = Image.fromarray(np.clip(a * 40 + 128, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def textured(size, base, seed, amount=0.10, scale=1.0, blur=0):
    """Flat colour with fine fabric/paper grain."""
    n = np.asarray(noise(size, seed, scale, blur), np.float32) / 128.0 - 1.0
    arr = np.empty((size[1], size[0], 3), np.float32)
    arr[:] = base
    arr *= (1 + amount * n)[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def velvet(size, centre, edge, seed, light=(0.3, 0.35)):
    """Radial light falloff + soft folds, like the red velvet backdrop of a booth."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx / w - light[0]) * 1.2) ** 2 + (yy / h - light[1]) ** 2)
    t = np.clip(r / 0.95, 0, 1)[..., None]
    arr = np.array(centre, np.float32) * (1 - t) + np.array(edge, np.float32) * t
    folds = np.asarray(noise(size, seed, 60, 30), np.float32) / 128.0 - 1.0
    grain = np.asarray(noise(size, seed + 1, 1), np.float32) / 128.0 - 1.0
    arr *= (1 + 0.22 * folds + 0.04 * grain)[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def gold_fill(mask, top=(255, 236, 170), mid=(222, 172, 84), bottom=(150, 100, 40)):
    w, h = mask.size
    bbox = mask.getbbox() or (0, 0, w, h)
    y0, y1 = bbox[1], max(bbox[3], bbox[1] + 1)
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = min(1, max(0, (y - y0) / (y1 - y0)))
        a, b, tt = (top, mid, t * 2) if t < 0.5 else (mid, bottom, (t - 0.5) * 2)
        col.putpixel((0, y), tuple(round(a[i] + (b[i] - a[i]) * tt) for i in range(3)))
    out = col.resize((w, h)).convert("RGBA")
    out.putalpha(mask)
    return out


def text_layer(size, xy, text, fnt, anchor="mm"):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).text(xy, text, font=fnt, fill=255, anchor=anchor)
    return m


def gold_text(img, xy, text, fnt, anchor="mm", glow=True):
    m = text_layer(img.size, xy, text, fnt, anchor)
    if glow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * 0.55))
        img.alpha_composite(sh, (3, 5))
    img.alpha_composite(gold_fill(m))


def drop_shadow(img, mask, off=(8, 12), blur=12, alpha=0.45):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha))
    img.alpha_composite(sh, off)


def paste_shadowed(img, layer, xy=(0, 0), off=(8, 12), blur=12, alpha=0.45):
    full = Image.new("RGBA", img.size, (0, 0, 0, 0))
    full.alpha_composite(layer, (int(xy[0]), int(xy[1])))
    drop_shadow(img, full.getchannel("A"), off, blur, alpha)
    img.alpha_composite(full)


# ------------------------------------------------------------------ shapes
def quad(cx, cy, w, h, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def torn(box, seed, amp=7, step=9):
    """Polygon of a rectangle with ragged, hand-torn edges."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    pts = []
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(2, int(math.hypot(bx - ax, by - ay) / step))
        nx, ny = (by - ay), -(bx - ax)
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        for i in range(n):
            t = i / n
            j = rng.uniform(-amp, amp)
            pts.append((ax + (bx - ax) * t + nx * j, ay + (by - ay) * t + ny * j))
    return pts


def window(img, slots_poly):
    """Cut photo windows (any polygon inside its slot rectangle)."""
    a = img.getchannel("A")
    d = ImageDraw.Draw(a)
    for poly in slots_poly:
        d.polygon(poly, fill=0)
    img.putalpha(a)


def polaroid_tilt(img, slot, deg, side=22, top=22, bottom=80, paper=(248, 246, 240), seed=0):
    """A polaroid rotated by deg whose photo window fits inside slot (x,y,w,h)."""
    x, y, w, h = slot
    a = math.radians(abs(deg))
    # largest window of the slot's aspect that, rotated, fits the slot
    k = min(w / (w * math.cos(a) + h * math.sin(a)), h / (w * math.sin(a) + h * math.cos(a)))
    ww, hh = w * k - 2, h * k - 2
    cx, cy = x + w / 2, y + h / 2
    ocy = cy + (bottom - top) / 2 * math.cos(math.radians(deg))
    ocx = cx - (bottom - top) / 2 * math.sin(math.radians(deg))
    outer = quad(ocx, ocy, ww + 2 * side, hh + top + bottom, deg)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).polygon(outer, fill=paper + (255,))
    grain = textured(img.size, paper, 900 + seed, 0.04)
    grain.putalpha(layer.getchannel("A"))
    drop_shadow(img, layer.getchannel("A"), (6, 12), 12, 0.45)
    img.alpha_composite(grain)
    return quad(cx, cy, ww, hh, deg)


def bow(size, color=(196, 22, 36), seed=0):
    """Ribbon bow, drawn at 400x300 then scaled to size (w, h)."""
    W, H = 400, 300
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dark = tuple(int(c * 0.62) for c in color) + (255,)
    base = color + (255,)
    light = tuple(min(255, int(c * 1.25 + 20)) for c in color) + (255,)
    # tails
    d.polygon([(190, 150), (120, 290), (150, 280), (165, 298), (205, 160)], fill=dark)
    d.polygon([(210, 150), (285, 288), (255, 280), (240, 298), (195, 160)], fill=base)
    # loops
    d.polygon([(200, 140), (40, 40), (20, 110), (40, 200), (200, 160)], fill=base)
    d.polygon([(200, 140), (360, 40), (380, 110), (360, 200), (200, 160)], fill=base)
    d.polygon([(200, 140), (60, 70), (50, 120), (200, 152)], fill=light)
    d.polygon([(200, 140), (340, 70), (350, 120), (200, 152)], fill=light)
    d.line([(200, 150), (40, 190)], fill=dark, width=8)
    d.line([(200, 150), (360, 190)], fill=dark, width=8)
    d.rounded_rectangle((172, 118, 228, 182), 16, fill=dark)
    d.rounded_rectangle((180, 124, 220, 170), 12, fill=base)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    return im.resize(size, Image.LANCZOS)


def bell(size):
    W = 200
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, 190, 190), fill=(196, 150, 50, 255))
    d.ellipse((24, 18, 170, 160), fill=(232, 192, 90, 255))
    d.ellipse((50, 34, 100, 80), fill=(255, 244, 200, 255))
    d.line((20, 110, 180, 110), fill=(120, 84, 20, 255), width=8)
    d.ellipse((88, 120, 112, 168), fill=(70, 46, 10, 255))
    d.line((100, 140, 100, 186), fill=(70, 46, 10, 255), width=6)
    return im.filter(ImageFilter.GaussianBlur(1)).resize(size, Image.LANCZOS)


def glitter_star(size, color, seed):
    W = 300
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for k in range(10):
        r = 145 if k % 2 == 0 else 62
        a = -math.pi / 2 + math.pi * k / 5
        pts.append((150 + r * math.cos(a), 155 + r * math.sin(a)))
    d.polygon(pts, fill=color + (255,))
    rng = np.random.default_rng(seed)
    sp = rng.random((W, W)) > 0.82
    arr = np.asarray(im).copy()
    on = (arr[..., 3] > 0) & sp
    arr[on, :3] = np.clip(arr[on, :3].astype(int) + 90, 0, 255)
    dk = (arr[..., 3] > 0) & (rng.random((W, W)) > 0.85)
    arr[dk, :3] = (arr[dk, :3] * 0.6).astype(np.uint8)
    return Image.fromarray(arr).resize(size, Image.LANCZOS)


def pine_branch(img, x0, y0, ang, length, seed, scale=1.0, snow=False):
    """One branch: a brown stem with dense needles in three greens."""
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    a = math.radians(ang)
    ex, ey = x0 + length * math.cos(a), y0 + length * math.sin(a)
    d.line((x0, y0, ex, ey), fill=(78, 52, 30, 255), width=int(5 * scale))
    greens = [(14, 52, 30), (22, 74, 40), (34, 96, 52), (52, 118, 66)]
    n = int(length / 3)
    for i in range(n):
        t = i / n
        px, py = x0 + (ex - x0) * t, y0 + (ey - y0) * t
        for side in (-1, 1):
            na = a + side * math.radians(rng.uniform(35, 70))
            nl = (1 - 0.5 * t) * rng.uniform(26, 44) * scale
            col = rng.choice(greens) + (255,)
            d.line((px, py, px + nl * math.cos(na), py + nl * math.sin(na)), fill=col, width=max(2, int(3 * scale)))
    if snow:
        for _ in range(int(length / 12)):
            t = rng.random()
            px, py = x0 + (ex - x0) * t + rng.uniform(-20, 20), y0 + (ey - y0) * t + rng.uniform(-20, 20)
            r = rng.uniform(2, 5) * scale
            d.ellipse((px - r, py - r, px + r, py + r), fill=(250, 250, 255, 230))


def pine_background(size, seed):
    w, h = size
    img = Image.new("RGBA", size, (10, 32, 20, 255))
    rng = random.Random(seed)
    for layer, (count, sc) in enumerate(((60, 1.2), (70, 1.0), (50, 0.8))):
        lay = Image.new("RGBA", size, (0, 0, 0, 0))
        for _ in range(count):
            pine_branch(lay, rng.uniform(-100, w), rng.uniform(-100, h), rng.uniform(0, 360),
                        rng.uniform(180, 380), rng.randrange(1 << 30), sc, snow=layer == 2)
        if layer == 0:
            lay = lay.filter(ImageFilter.GaussianBlur(3))
        img.alpha_composite(lay)
    # warm fairy lights (bokeh) and falling snow
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for _ in range(22):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(14, 30)
        gd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 196, 90, 150))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    for _ in range(22):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(4, 7)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 236, 190, 255))
    for _ in range(160):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1.5, 3.5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 220))
    return img


def mini_tree(size, seed, gifts=False):
    W, H = 400, 460
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rng = random.Random(seed)
    d = ImageDraw.Draw(im)
    for tier in range(7):
        ty = 40 + tier * 50
        half = 40 + tier * 24
        for _ in range(120):
            t = rng.random()
            sx = 200 + rng.uniform(-half * t, half * t)
            sy = ty + 70 * t
            ang = math.radians(90 + rng.uniform(-60, 60))
            ln = rng.uniform(12, 26)
            d.line((sx, sy, sx + ln * math.cos(ang) * (1 if sx > 200 else -1), sy + ln * math.sin(ang) * 0.6),
                   fill=rng.choice([(70, 104, 66), (92, 130, 84), (120, 150, 104), (56, 88, 56)]) + (255,), width=3)
    for _ in range(40):
        y = rng.uniform(60, 400)
        half = 40 + (y - 40) / 50 * 24
        x = 200 + rng.uniform(-half * 0.8, half * 0.8)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 236, 160, 255))
    d.rectangle((188, 400, 212, 440), fill=(96, 64, 36, 255))
    if gifts:
        for gx, gw, gh, col in ((90, 110, 80, (226, 206, 170)), (220, 120, 90, (230, 214, 182)), (160, 90, 60, (214, 190, 150))):
            gy = H - gh - 4
            d.rectangle((gx, gy, gx + gw, gy + gh), fill=col + (255,))
            d.rectangle((gx + gw / 2 - 7, gy, gx + gw / 2 + 7, gy + gh), fill=(190, 30, 40, 255))
            d.rectangle((gx, gy + gh / 2 - 6, gx + gw, gy + gh / 2 + 6), fill=(190, 30, 40, 255))
            d.ellipse((gx + gw / 2 - 22, gy - 16, gx + gw / 2, gy + 4), outline=(190, 30, 40, 255), width=6)
            d.ellipse((gx + gw / 2, gy - 16, gx + gw / 2 + 22, gy + 4), outline=(190, 30, 40, 255), width=6)
    return im.resize(size, Image.LANCZOS)


def candy_cane(size):
    W, H = 120, 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.arc((10, 10, 110, 110), 180, 360, fill=(250, 250, 250, 255), width=22)
    d.line((99, 60, 99, 390), fill=(250, 250, 250, 255), width=22)
    stripes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripes)
    for k in range(-H, H, 36):
        sd.polygon([(0, k), (W, k - 40), (W, k - 26), (0, k + 14)], fill=(206, 30, 44, 255))
    m = ImageChops.multiply(im.getchannel("A"), stripes.getchannel("A"))
    red = Image.new("RGBA", (W, H), (206, 30, 44, 255))
    red.putalpha(m)
    im.alpha_composite(red)
    return im.resize(size, Image.LANCZOS)


def snowflake(d, cx, cy, r, fill, width=3):
    for k in range(6):
        a = math.pi / 3 * k
        d.line((cx, cy, cx + r * math.cos(a), cy + r * math.sin(a)), fill=fill, width=width)
        bx, by = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.pi / 4
            d.line((bx, by, bx + r * 0.3 * math.cos(b), by + r * 0.3 * math.sin(b)), fill=fill, width=width)


def grid_paper(size, seed):
    img = textured(size, (246, 244, 240), seed, 0.03)
    d = ImageDraw.Draw(img)
    for k in range(0, max(size), 54):
        d.line((k, 0, k, size[1]), fill=(196, 196, 200, 255), width=2)
        d.line((0, k, size[0], k), fill=(196, 196, 200, 255), width=2)
    return img


def wavy_ribbon(img, seed, color=(196, 28, 36), width=9):
    """A loose hand-drawn ribbon looping around the edge, with a bow at top left."""
    w, h = img.size
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    pts = []
    perim = [(60, 60), (w - 60, 60), (w - 60, h - 60), (60, h - 60), (60, 60)]
    for (ax, ay), (bx, by) in zip(perim, perim[1:]):
        n = 120
        freq, phase = rng.uniform(4.5, 6.5), rng.uniform(0, math.pi)
        for i in range(n):
            t = i / n
            off = 20 * math.sin(t * math.pi * freq + phase) + 8 * math.sin(t * math.pi * freq * 2.3 + phase * 2)
            nx, ny = (by - ay), -(bx - ax)
            ln = math.hypot(nx, ny)
            pts.append((ax + (bx - ax) * t + nx / ln * off, ay + (by - ay) * t + ny / ln * off))
    d.line(pts, fill=color + (255,), width=width, joint="curve")
    # little bow knot
    for dx in (-1, 1):
        d.ellipse((200 + dx * 46 - 40, 26, 200 + dx * 46 + 40, 80), outline=color + (255,), width=width)
    d.line((200, 54, 170, 130), fill=color + (255,), width=width)
    d.line((200, 54, 236, 120), fill=color + (255,), width=width)


# ------------------------------------------------------------------ designs
def noel_velvet():
    """Red velvet, 2x2 polaroid block, gold 'Mừng đón Giáng Sinh'."""
    W, H = 1000, 1000
    img = velvet((W, H), (150, 14, 20), (52, 4, 8), 31)
    sl = [[205, 115, 266, 268], [529, 115, 266, 268], [205, 437, 266, 268], [529, 437, 266, 268]]
    d = ImageDraw.Draw(img)
    block = (185, 95, 815, 770)
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rectangle(block, fill=255)
    drop_shadow(img, m, (0, 14), 18, 0.5)
    paper = textured(img.size, (244, 241, 234), 5, 0.035)
    paper.putalpha(m)
    img.alpha_composite(paper)
    d = ImageDraw.Draw(img)
    d.line((500, 95, 500, 770), fill=(196, 192, 184, 255), width=2)
    d.line((185, 417, 815, 417), fill=(222, 218, 210, 255), width=2)
    spaced(d, (80, 56), "PHOTOBOOTH", F(OSWALD, 30, "SemiBold"), (255, 255, 255, 255), 2, "lm")
    big, rest = F(VIBES, 160), F(PLAYFAIR, 64)
    dd = ImageDraw.Draw(img)
    wb, wr = dd.textlength("M", font=big), dd.textlength("ừng đón Giáng Sinh", font=rest)
    x0 = 500 - (wb * 0.8 + wr) / 2
    gold_text(img, (x0, 870), "M", big, "ls")
    gold_text(img, (x0 + wb * 0.8, 862), "ừng đón Giáng Sinh", rest, "ls")
    gold_text(img, (520, 930), "An lành & Ấm áp", F(VIBES, 66), "mm")
    sign(img, (W - 40, H - 32), (255, 220, 190, 210), 18, "rm")
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in sl])
    return "photobooth", (W, H), sl, img


def noel_felt():
    """Red felt + green felt band, 3 polaroids, 'Cùng nhau đón Giáng Sinh'."""
    W, H = 1000, 1000
    img = textured((W, H), (176, 26, 34), 41, 0.09, 1.0, 0.6)
    green = textured((W, 160), (30, 92, 56), 42, 0.09, 1.0, 0.6)
    img.alpha_composite(green, (0, 840))
    fold = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(fold).polygon([(380, 840), (470, 560), (520, 560), (440, 840)], fill=(30, 92, 56, 255))
    img.alpha_composite(fold.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img)
    spaced(d, (940, 62), "PHOTOBOOTH", F(OSWALD, 30, "Medium"), (255, 236, 232, 255), 2, "rm")
    d.text((40, 150), "Cùng nhau đón", font=F(VIBES, 120), fill=(252, 240, 232, 255), anchor="lm")
    d.text((930, 270), "Giáng Sinh", font=F(PLAYFAIR, 122), fill=(252, 240, 232, 255), anchor="rm")
    sl = [[96, 380, 254, 238], [96, 640, 254, 238], [430, 400, 440, 440]]
    for box, sh in (((76, 360, 370, 900), True), ((410, 380, 890, 940), True)):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rectangle(box, fill=255)
        drop_shadow(img, m, (8, 12), 12, 0.45)
        p = textured(img.size, (246, 242, 232), 7, 0.035)
        p.putalpha(m)
        img.alpha_composite(p)
    d = ImageDraw.Draw(img)
    for x, y in ((56, 470), (955, 560), (300, 320)):
        snowflake(d, x, y, 16, (255, 255, 255, 230), 3)
    sign(img, (W / 2, H - 30), (232, 244, 236, 230), 18)
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in sl])
    return "photobooth", (W, H), sl, img


def noel_stripes():
    """Burgundy/rose wallpaper stripes, torn paper window, stars, bow, bell, tiny pine."""
    W, H = 1000, 1000
    img = textured((W, H), (196, 120, 120), 51, 0.07)
    d = ImageDraw.Draw(img)
    for k in range(0, W, 68):
        d.rectangle((k, 0, k + 30, H), fill=(120, 18, 32, 255))
    sl = [[226, 132, 548, 696]]
    x, y, w, h = sl[0]
    paper = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(paper).polygon(torn((x - 22, y - 16, x + w + 18, y + h + 24), 3, 6), fill=(248, 248, 246, 255))
    drop_shadow(img, paper.getchannel("A"), (8, 12), 12, 0.5)
    img.alpha_composite(paper)
    tag = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    td = ImageDraw.Draw(tag)
    td.rounded_rectangle((20, 10, 100, 110), 18, fill=(226, 190, 110, 255))
    td.ellipse((52, 22, 68, 38), fill=(120, 18, 32, 255))
    td.text((60, 78), "Naw", font=F(DANCING, 30, "Bold"), fill=(120, 76, 20, 255), anchor="mm")
    paste_shadowed(img, tag, (440, 70), (4, 6), 6, 0.4)
    paste_shadowed(img, glitter_star((220, 220), (110, 40, 60), 1).rotate(-12, expand=True), (150, 55))
    paste_shadowed(img, glitter_star((200, 200), (206, 30, 44), 2).rotate(15, expand=True), (700, 60))
    paste_shadowed(img, bow((240, 180), (150, 20, 34)).rotate(-25, expand=True), (150, 760))
    paste_shadowed(img, bell((100, 100)), (270, 860), (4, 6), 6)
    paste_shadowed(img, mini_tree((260, 300), 9), (640, 700))
    sign(img, (W - 40, H - 30), (255, 236, 236, 230), 18, "rm")
    window(img, [torn((x + 6, y + 6, x + w - 6, y + h - 6), 4, 5)])
    return "frame", (W, H), sl, img


def noel_pine():
    """Pine branches with fairy lights, torn paper window, red bows, candy cane, gift."""
    W, H = 1000, 1000
    img = pine_background((W, H), 61)
    sl = [[220, 150, 560, 700]]
    x, y, w, h = sl[0]
    paper = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(paper).polygon(torn((x - 18, y - 12, x + w + 18, y + h + 20), 5, 6), fill=(246, 246, 244, 255))
    drop_shadow(img, paper.getchannel("A"), (8, 12), 14, 0.6)
    img.alpha_composite(paper)
    paste_shadowed(img, bow((220, 165)).rotate(20, expand=True), (40, 220))
    paste_shadowed(img, bow((200, 150)).rotate(-15, expand=True), (790, 600))
    paste_shadowed(img, candy_cane((70, 230)).rotate(-35, expand=True), (720, 760))
    gift = Image.new("RGBA", (170, 150), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gift)
    gd.rectangle((0, 30, 170, 150), fill=(214, 200, 180, 255))
    for k in range(0, 170, 22):
        gd.line((k, 30, k, 150), fill=(190, 30, 40, 255), width=6)
        gd.line((0, 30 + k * 0.7, 170, 30 + k * 0.7), fill=(30, 80, 50, 255), width=3)
    gd.rectangle((75, 30, 95, 150), fill=(190, 30, 40, 255))
    gift.alpha_composite(bow((120, 70)), (25, 0))
    paste_shadowed(img, gift, (560, 820))
    sign(img, (W - 40, H - 30), (255, 240, 220, 230), 18, "rm")
    window(img, [torn((x + 4, y + 4, x + w - 4, y + h - 4), 6, 5)])
    return "frame", (W, H), sl, img


def grid_header(img):
    d = ImageDraw.Draw(img)
    m = text_layer(img.size, (500, 170), "Christmas", F(ANTON, 190))
    drop_shadow(img, m, (4, 8), 6, 0.35)
    red = Image.new("RGBA", img.size, (140, 14, 22, 255))
    red.putalpha(m)
    img.alpha_composite(red)
    d.text((500, 300), "FRAME", font=F(ANTON, 88), fill=(140, 14, 22, 255), anchor="mm")


def noel_grid2():
    """Grid paper + red ribbon, 'Christmas FRAME', candy-stripe and red panels."""
    W, H = 1000, 1000
    img = grid_paper((W, H), 71)
    wavy_ribbon(img, 2)
    grid_header(img)
    d = ImageDraw.Draw(img)
    p1, p2 = (100, 370, 480, 930), (520, 370, 900, 930)
    for box in (p1, p2):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rectangle(box, fill=255)
        drop_shadow(img, m, (6, 8), 8, 0.3)
    d.rectangle(p1, fill=(252, 250, 246, 255))
    for k in range(p1[0], p1[2], 34):
        d.rectangle((k, p1[1], k + 16, p1[3]), fill=(176, 22, 32, 255))
    d.rectangle(p2, fill=(150, 18, 26, 255))
    sl = [[130, 410, 320, 420], [552, 410, 316, 430]]
    for x, y, w, h in sl:
        d.rectangle((x - 6, y - 6, x + w + 6, y + h + 6), fill=(250, 250, 248, 255))
    for x, yy in ((540, 560), (884, 480), (880, 900), (750, 890)):
        snowflake(d, x, yy, 14, (255, 236, 236, 255), 2)
    d.rounded_rectangle((112, 846, 352, 930), 14, fill=(252, 250, 246, 255))
    d.text((130, 880), "Merry", font=F(VIBES, 70), fill=(150, 18, 26, 255), anchor="lm")
    d.text((180, 912), "Christmas", font=F(VIBES, 54), fill=(150, 18, 26, 255), anchor="lm")
    d.text((880, 905), "Merry Christmas", font=F(VIBES, 40), fill=(255, 236, 220, 255), anchor="rm")
    sign(img, (W - 70, H - 30), (140, 14, 22, 255), 16, "rm")
    window(img, [torn((x, y, x + w, y + h), 11 + i, 3, 7) for i, (x, y, w, h) in enumerate(sl)])
    return "photobooth", (W, H), sl, img


def plaid(size, seed):
    w, h = size
    img = Image.new("RGBA", size, (240, 232, 214, 255))
    ov = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for k in range(0, max(size), 120):
        for off, wd, col in ((0, 40, (176, 26, 36, 150)), (60, 22, (30, 86, 52, 140)), (96, 6, (176, 26, 36, 200))):
            d.rectangle((k + off, 0, k + off + wd, h), fill=col)
            d.rectangle((0, k + off, w, k + off + wd), fill=col)
    img.alpha_composite(ov)
    return img


def noel_grid3():
    """Grid paper + ribbon, plaid panel with two photos, green panel with a snowy tree."""
    W, H = 1000, 1000
    img = grid_paper((W, H), 81)
    wavy_ribbon(img, 4)
    grid_header(img)
    p1, p2 = (100, 360, 490, 920), (520, 360, 910, 920)
    for box in (p1, p2):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).rectangle(box, fill=255)
        drop_shadow(img, m, (6, 8), 8, 0.3)
    img.alpha_composite(plaid((p1[2] - p1[0], p1[3] - p1[1]), 1), p1[:2])
    img.alpha_composite(textured((p2[2] - p2[0], p2[3] - p2[1]), (52, 104, 70), 82, 0.06), p2[:2])
    d = ImageDraw.Draw(img)
    sl = [[130, 390, 340, 270], [250, 690, 220, 210], [560, 410, 310, 460]]
    d.rectangle((550, 400, 880, 880), outline=(220, 236, 224, 255), width=3)
    tree = mini_tree((180, 230), 3)
    snowy = Image.new("RGBA", tree.size, (232, 240, 236, 255))
    snowy.putalpha(tree.getchannel("A").point(lambda v: v * 0.55))
    tree.alpha_composite(snowy)
    img.alpha_composite(tree, (520, 690))
    for x, y in ((610, 385), (700, 375), (890, 520), (890, 760)):
        snowflake(d, x, y, 12, (236, 246, 240, 255), 2)
    d.text((120, 760), "MERRY", font=F(OSWALD, 40, "Bold"), fill=(120, 16, 24, 255), anchor="lm")
    d.text((120, 805), "CHRIST-", font=F(OSWALD, 40, "Bold"), fill=(120, 16, 24, 255), anchor="lm")
    d.text((120, 850), "MAS", font=F(OSWALD, 40, "Bold"), fill=(120, 16, 24, 255), anchor="lm")
    sign(img, (W - 70, H - 30), (140, 14, 22, 255), 16, "rm")
    window(img, [torn((x, y, x + w, y + h), 21 + i, 3, 7) for i, (x, y, w, h) in enumerate(sl)])
    return "photobooth", (W, H), sl, img


def doodles(d, items):
    for kind, x, y, s in items:
        c = (255, 255, 255, 255)
        if kind == "spark":
            d.line((x - s, y, x + s, y), fill=c, width=5)
            d.line((x, y - s, x, y + s), fill=c, width=5)
            d.line((x - s * 0.6, y - s * 0.6, x + s * 0.6, y + s * 0.6), fill=c, width=4)
            d.line((x - s * 0.6, y + s * 0.6, x + s * 0.6, y - s * 0.6), fill=c, width=4)
        elif kind == "heart":
            d.arc((x - s, y - s, x, y), 140, 360, fill=c, width=5)
            d.arc((x, y - s, x + s, y), 180, 40, fill=c, width=5)
            d.line((x - s * 0.95, y - s * 0.3, x, y + s), fill=c, width=5)
            d.line((x + s * 0.95, y - s * 0.3, x, y + s), fill=c, width=5)
        elif kind == "twinkle":
            pts = [(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s * 0.7, y), (x + s * 0.25, y + s * 0.25),
                   (x, y + s * 1.3), (x - s * 0.25, y + s * 0.25), (x - s * 0.7, y), (x - s * 0.25, y - s * 0.25)]
            d.line(pts + [pts[0]], fill=c, width=5, joint="curve")


def noel_merry():
    """Deep red, white script 'merry Christmas', doodles, two tilted polaroids, tree with gifts."""
    W, H = 1000, 1000
    img = velvet((W, H), (122, 8, 14), (74, 2, 6), 91, (0.3, 0.3))
    rng = random.Random(5)
    # cream patterned wrapping-paper panel bottom right
    panel = textured((560, 640), (242, 226, 210), 92, 0.04)
    pd_ = ImageDraw.Draw(panel)
    for _ in range(26):
        x, y = rng.uniform(0, 560), rng.uniform(0, 640)
        snowflake(pd_, x, y, rng.uniform(10, 18), (200, 80, 80, 255), 2)
    pm = Image.new("L", panel.size, 0)
    ImageDraw.Draw(pm).ellipse((0, 0, 900, 1100), fill=255)
    panel.putalpha(pm)
    paste_shadowed(img, panel, (470, 380), (-6, 8), 12, 0.4)
    plaid_back = plaid((430, 500), 2)
    plaid_back = plaid_back.point(lambda v: v * 0.55).rotate(-6, expand=True, fillcolor=(0, 0, 0, 0))
    paste_shadowed(img, plaid_back, (95, 250))
    d = ImageDraw.Draw(img)
    doodles(d, [("spark", 80, 120, 36), ("heart", 720, 90, 34), ("heart", 800, 100, 30), ("heart", 880, 95, 32),
                ("twinkle", 60, 420, 50), ("spark", 650, 440, 34), ("twinkle", 900, 300, 30)])
    sl1, sl2 = [100, 290, 410, 420], [530, 520, 400, 430]
    w1 = polaroid_tilt(img, sl1, -4, seed=1)
    w2 = polaroid_tilt(img, sl2, 4, seed=2)
    d = ImageDraw.Draw(img)
    for txt, xy, size in (("merry", (440, 120), 120), ("Christmas", (430, 240), 150)):
        m = text_layer(img.size, xy, txt, F(VIBES, size))
        drop_shadow(img, m, (3, 5), 4, 0.4)
        white = Image.new("RGBA", img.size, (255, 255, 255, 255))
        white.putalpha(m)
        img.alpha_composite(white)
    paste_shadowed(img, mini_tree((220, 260), 7, gifts=True), (10, 730))
    paste_shadowed(img, bow((240, 180), (150, 20, 34)).rotate(10, expand=True), (760, 790))
    sign(img, (W - 40, 30), (255, 230, 220, 230), 18, "rm")
    window(img, [w1, w2])
    return "photobooth", (W, H), [sl1, sl2], img


def noel_navy():
    """Royal-blue card: wide photo, MERRY in tiles, CHRISTMAS, Vietnamese wish."""
    W, H = 1000, 1000
    img = velvet((W, H), (14, 62, 134), (8, 44, 108), 101, (0.5, 0.4))
    d = ImageDraw.Draw(img)
    rng = random.Random(12)
    for _ in range(46):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(3, 7)
        if 40 < x < 960 and 40 < y < 760:
            continue
        d.polygon([(x, y - r), (x + r * 0.25, y - r * 0.25), (x + r, y), (x + r * 0.25, y + r * 0.25),
                   (x, y + r), (x - r * 0.25, y + r * 0.25), (x - r, y), (x - r * 0.25, y - r * 0.25)],
                  fill=(90, 140, 220, 255))
    sl = [[54, 54, 892, 694]]
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rectangle((50, 50, 950, 752), fill=255)
    drop_shadow(img, m, (0, 18), 14, 0.55)
    d = ImageDraw.Draw(img)
    d.rectangle((50, 50, 950, 752), fill=(236, 230, 214, 255))
    fnt = F(PLAYFAIR, 66)
    for i, ch in enumerate("MERRY"):
        x = 500 + (i - 2) * 58
        d.rectangle((x - 27, 772, x + 27, 840), fill=(10, 52, 120, 255), outline=(20, 72, 150, 255), width=2)
        gold_text(img, (x, 806), ch, fnt, "mm", glow=False)
    lay = Image.new("L", img.size, 0)
    spaced(ImageDraw.Draw(lay), (500, 882), "CHRISTMAS", F(PLAYFAIR, 58), 255, 16)
    img.alpha_composite(gold_fill(lay))
    d = ImageDraw.Draw(img)
    d.text((500, 935), "Chúc một mùa Giáng sinh an lành và hạnh phúc!",
           font=F(os.path.join(HERE, "PlayfairDisplay-Italic.ttf"), 24), fill=(232, 224, 200, 255), anchor="mm")
    sign(img, (500, 974), (150, 180, 230, 230), 15)
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in sl])
    return "frame", (W, H), sl, img


NOEL2 = [
    ("velvet", "Mừng Đón Giáng Sinh", ["#960E14", "#F0C878"], noel_velvet),
    ("felt", "Cùng Nhau Đón Noel", ["#B01A22", "#1E5C38"], noel_felt),
    ("stripes", "Sọc Nhung Đỏ", ["#78121F", "#C47878"], noel_stripes),
    ("pine", "Cành Thông Lấp Lánh", ["#0A2014", "#FFC45A"], noel_pine),
    ("grid2", "Christmas Frame", ["#F6F4F0", "#8C0E16"], noel_grid2),
    ("grid3", "Christmas Frame Caro", ["#346846", "#8C0E16"], noel_grid3),
    ("merry", "Merry Christmas Đỏ", ["#7A080E", "#FFFFFF"], noel_merry),
]
