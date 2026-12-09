"""BST Tết Đinh Mùi (second set) and 'Hồi Ức Xưa' (Vietnamese nostalgia) frames.

Drawn in code with OFL fonts, no third-party artwork. Every frame carries the
LOCKETGOLDBYNAW signature.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from naw_noel2 import (ANTON, HERE, OSWALD, PLAYFAIR, F, drop_shadow, paste_shadowed, sign, spaced, text_layer,
                       textured, velvet, window)

PLAYFAIR_IT = os.path.join(HERE, "PlayfairDisplay-Italic.ttf")
RED = (196, 30, 36)
DEEP = (150, 34, 40)
CREAM = (246, 236, 214)


def rects(slots):
    return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in slots]


def seigaiha(size, bg=(246, 230, 200), line=(222, 190, 130), r=46, width=3):
    """Japanese/Vietnamese wave-scale pattern."""
    img = Image.new("RGBA", size, bg + (255,))
    d = ImageDraw.Draw(img)
    w, h = size
    for row in range(-1, int(h / (r * 0.5)) + 2):
        y = row * r * 0.5
        off = r if row % 2 else 0
        for col in range(-1, int(w / (r * 2)) + 2):
            x = col * r * 2 + off
            for k in range(4, 0, -1):
                rr = r * k / 4
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=bg + (255,), outline=line + (255,), width=width)
    return img


def roof(size, seed, curl=True):
    """Terracotta barrel-tile roof sweeping up to the right, with eave beam and brackets."""
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    def eave(x):
        t = max(0.0, x / w)
        return h * 0.78 - (h * 0.62 * t ** 2.6 if curl else 0)
    ridge = lambda x: eave(x) - h * 0.75
    # dark underside / beam
    top = [(x, eave(x)) for x in range(-20, w + 21, 8)]
    d.polygon(top + [(x, y + h * 0.16) for x, y in reversed(top)], fill=(66, 46, 34, 255))
    for x, y in top[::9]:
        d.rectangle((x - 16, y + h * 0.1, x + 16, y + h * 0.22), fill=(104, 76, 56, 255), outline=(40, 28, 20, 255), width=3)
    d.line(top, fill=(36, 24, 18, 255), width=4)
    # gaps between barrels
    d.polygon([(x, ridge(x)) for x in range(-20, w + 21, 8)] + list(reversed(top)), fill=(92, 30, 24, 255))
    step = 56
    for i in range(-1, int(w / step) + 2):
        x = i * step + step / 2
        y0, y1 = ridge(x), eave(x)
        col = Image.new("RGBA", (step - 6, int(y1 - y0) + 20), (0, 0, 0, 0))
        cd = ImageDraw.Draw(col)
        cw = col.width
        for k in range(cw):  # cylindrical shading
            t = abs(k - cw / 2) / (cw / 2)
            c = (int(190 - 70 * t ** 2), int(70 - 30 * t ** 2), int(54 - 24 * t ** 2), 255)
            cd.line((k, 0, k, col.height), fill=c)
        for yy in range(int(rng.uniform(0, 40)), col.height, 46):  # overlapping tile seams
            cd.arc((0, yy - 10, cw, yy + 14), 0, 180, fill=(70, 22, 18, 255), width=3)
        for _ in range(30):  # ink hatching
            hx, hy = rng.uniform(0, cw * 0.3), rng.uniform(0, col.height)
            cd.line((hx, hy, hx + 3, hy + 10), fill=(90, 26, 20, 255), width=2)
        mask = Image.new("L", col.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, col.height - 1), cw // 2, fill=255)
        col.putalpha(mask)
        img.alpha_composite(col, (int(x - cw / 2), int(y0)))
        d.ellipse((x - cw / 2, y1 - cw / 2 + 6, x + cw / 2, y1 + cw / 2 + 6), fill=(176, 60, 46, 255), outline=(50, 20, 16, 255), width=3)
        d.ellipse((x - cw / 4, y1 - cw / 4 + 6, x + cw / 4, y1 + cw / 4 + 6), outline=(110, 34, 26, 255), width=2)
    d.line([(x, ridge(x)) for x in range(-20, w + 21, 8)], fill=(150, 46, 36, 255), width=18)
    return img


def seal(img, box, text_lines, fill=RED, fg=(250, 236, 214)):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 10, fill=fill + (255,))
    d.rounded_rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), 6, outline=fg + (255,), width=3)
    n = len(text_lines)
    for i, t in enumerate(text_lines):
        d.text(((x0 + x1) / 2, y0 + (y1 - y0) * (i + 0.5) / n), t, font=F(PLAYFAIR_IT, (y1 - y0) / n * 0.55),
               fill=fg + (255,), anchor="mm")


def blossom_branch(img, x0, y0, ang, length, seed, petal=(240, 150, 170), centre=(200, 60, 90), scale=1.0):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    def branch(x, y, a, ln, wd, depth):
        ex, ey = x + ln * math.cos(a), y + ln * math.sin(a)
        d.line((x, y, ex, ey), fill=(84, 52, 40, 255), width=max(2, int(wd)))
        if depth < 3:
            for _ in range(2):
                t = rng.uniform(0.4, 0.9)
                branch(x + (ex - x) * t, y + (ey - y) * t, a + rng.uniform(-0.8, 0.8), ln * 0.55, wd * 0.6, depth + 1)
        for _ in range(int(ln / 30)):
            t = rng.random()
            bx, by = x + (ex - x) * t + rng.uniform(-8, 8), y + (ey - y) * t + rng.uniform(-8, 8)
            r = rng.uniform(9, 15) * scale
            for k in range(5):
                pa = k * 2 * math.pi / 5 + rng.random()
                px, py = bx + r * 0.6 * math.cos(pa), by + r * 0.6 * math.sin(pa)
                d.ellipse((px - r * 0.55, py - r * 0.55, px + r * 0.55, py + r * 0.55), fill=petal + (255,))
            d.ellipse((bx - r * 0.25, by - r * 0.25, bx + r * 0.25, by + r * 0.25), fill=centre + (255,))
    branch(x0, y0, math.radians(ang), length, 8 * scale, 0)


def lantern(img, cx, top, s, body=RED):
    d = ImageDraw.Draw(img)
    gold = (240, 190, 80, 255)
    d.line((cx, 0, cx, top), fill=gold, width=3)
    d.rectangle((cx - s * 0.32, top, cx + s * 0.32, top + s * 0.16), fill=gold)
    d.ellipse((cx - s * 0.7, top + s * 0.1, cx + s * 0.7, top + s * 1.3), fill=body + (255,))
    for k in (-0.45, 0, 0.45):
        d.line((cx + k * s, top + s * 0.18, cx + k * s, top + s * 1.22), fill=(150, 20, 26, 255), width=2)
    d.rectangle((cx - s * 0.32, top + s * 1.26, cx + s * 0.32, top + s * 1.4), fill=gold)
    for i in range(-3, 4):
        d.line((cx + i * s * 0.07, top + s * 1.4, cx + i * s * 0.07, top + s * 1.85), fill=gold, width=2)


def retro_text(img, xy, text, fnt, face, layers=((40, 90, 60), (226, 120, 60)), depth=6):
    """Stacked offset shadows, like an old printed sign."""
    for i, col in enumerate(reversed(layers)):
        off = depth * (len(layers) - i)
        m = text_layer(img.size, (xy[0] + off * 0.6, xy[1] + off), text, fnt)
        lay = Image.new("RGBA", img.size, col + (255,))
        lay.putalpha(m)
        img.alpha_composite(lay)
    m = text_layer(img.size, xy, text, fnt)
    lay = Image.new("RGBA", img.size, face + (255,))
    lay.putalpha(m)
    img.alpha_composite(lay)


def grunge(img, seed, amount=0.18):
    arr = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(seed)
    n = rng.random(arr.shape[:2])
    spots = Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
    s = np.asarray(spots, np.float32) / 255.0
    arr[..., :3] *= (1 - amount * (s > 0.56))[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------------- Tết
def tet_roofart():
    W, H = 1000, 1000
    img = textured((W, H), CREAM, 301, 0.05, 1, 0.5)
    img.alpha_composite(roof((W + 60, 380), 3), (-40, -40))
    d = ImageDraw.Draw(img)
    d.text((540, 330), "2027", font=F(PLAYFAIR_IT, 58), fill=DEEP + (255,), anchor="mm")
    seal(img, (790, 110, 880, 250), ["Đinh", "Mùi"])
    sl = [[290, 370, 670, 480]]
    window(img, rects(sl))
    d = ImageDraw.Draw(img)
    d.text((20, 985), "tết", font=F(PLAYFAIR_IT, 440), fill=DEEP + (255,), anchor="ls")
    d.text((680, 900), "an khang", font=F(PLAYFAIR_IT, 46), fill=DEEP + (255,), anchor="rm")
    d.text((680, 950), "thịnh vượng", font=F(PLAYFAIR_IT, 46), fill=DEEP + (255,), anchor="rm")
    sign(img, (W - 40, H - 30), DEEP + (255,), 16, "rm")
    return "frame", (W, H), sl, img


def tet_dinhmui():
    W, H = 1000, 1000
    img = textured((W, H), (248, 238, 220), 302, 0.04)
    wave = seigaiha((W, 170), (248, 238, 220), (232, 200, 140), 34, 2)
    img.alpha_composite(wave, (0, 840))
    blossom_branch(img, -10, 40, 15, 260, 1)
    blossom_branch(img, 1010, 30, 160, 240, 2, (246, 190, 200), (200, 80, 100))
    d = ImageDraw.Draw(img)
    d.text((500, 95), "CHÚC MỪNG NĂM MỚI", font=F(OSWALD, 46, "Bold"), fill=(214, 24, 30, 255), anchor="mm")
    m = text_layer(img.size, (500, 205), "Tết Đinh Mùi", F(ANTON, 130))
    drop_shadow(img, m, (4, 6), 2, 0.35)
    red = Image.new("RGBA", img.size, (220, 24, 28, 255))
    red.putalpha(m)
    img.alpha_composite(red)
    sl = [[80, 300, 470, 560], [570, 300, 350, 560]]
    for cx, top, s in ((40, 300, 50), (960, 300, 50)):
        lantern(img, cx, top - 60, s)
    sign(img, (W / 2, H - 28), (170, 40, 40, 255), 16)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def lattice_corner(img, x, y, s, flip=False, color=RED):
    """Red Chinese-window lattice corner ornament."""
    d = ImageDraw.Draw(img)
    c = color + (255,)
    wd = max(4, int(s * 0.06))
    pts = [(0, 0), (0, 1), (1, 1)]
    for k in range(4):
        o = k * 0.16
        d.line([(x + (o) * s, y - (1 - o) * s), (x + o * s, y - o * s + 0 * s), (x + (1 - o) * s, y - o * s)],
               fill=c, width=wd)
    for i in range(2):
        for j in range(2):
            bx, by = x + 0.2 * s + i * 0.22 * s, y - 0.42 * s + j * 0.22 * s
            d.rectangle((bx, by, bx + 0.16 * s, by + 0.16 * s), outline=c, width=wd)
    del pts, flip


def goat_emblem(img, cx, cy, r):
    """Round red seal with a stylised goat head (horns + face), drawn with simple shapes."""
    d = ImageDraw.Draw(img)
    gold = (246, 200, 110, 255)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=RED + (255,))
    d.ellipse((cx - r * 0.9, cy - r * 0.9, cx + r * 0.9, cy + r * 0.9), outline=gold, width=max(3, int(r * 0.04)))
    # horns
    for s in (-1, 1):
        d.arc((cx + s * r * 0.12 - r * 0.45, cy - r * 0.62, cx + s * r * 0.12 + r * 0.45, cy + r * 0.2),
              200 if s < 0 else 250, 290 if s < 0 else 340, fill=gold, width=int(r * 0.12))
    # face
    d.polygon([(cx - r * 0.28, cy - r * 0.2), (cx + r * 0.28, cy - r * 0.2), (cx + r * 0.12, cy + r * 0.45),
               (cx - r * 0.12, cy + r * 0.45)], fill=gold)
    for s in (-1, 1):  # ears
        d.polygon([(cx + s * r * 0.26, cy - r * 0.15), (cx + s * r * 0.62, cy - r * 0.05), (cx + s * r * 0.3, cy + r * 0.05)],
                  fill=gold)
        d.ellipse((cx + s * r * 0.13 - r * 0.05, cy - r * 0.05, cx + s * r * 0.13 + r * 0.05, cy + r * 0.05), fill=RED + (255,))
    d.polygon([(cx - r * 0.08, cy + r * 0.45), (cx + r * 0.08, cy + r * 0.45), (cx, cy + r * 0.7)], fill=gold)  # beard
    d.text((cx, cy + r * 0.78), "MÙI", font=F(OSWALD, r * 0.2, "Bold"), fill=gold, anchor="mm")


def tet_goat():
    W, H = 1000, 1000
    img = seigaiha((W, H))
    d = ImageDraw.Draw(img)
    sl = [[110, 130, 780, 320], [110, 470, 440, 430], [570, 470, 320, 430]]
    x, y, w, h = sl[1]
    cut = [(x, y), (x + w, y), (x + w, y + h), (x + 170, y + h), (x, y + h - 170)]  # chamfered corner
    window(img, [rects([sl[0]])[0], cut, rects([sl[2]])[0]])
    d = ImageDraw.Draw(img)
    d.text((70, 10), "2027", font=F(ANTON, 130), fill=(200, 36, 40, 255), anchor="la")
    d.text((930, 50), "HAPPY", font=F(OSWALD, 34, "Bold"), fill=(200, 36, 40, 255), anchor="rm")
    d.text((930, 90), "NEW YEAR", font=F(OSWALD, 34, "Bold"), fill=(200, 36, 40, 255), anchor="rm")
    lattice_corner(img, 50, 975, 230)
    goat_emblem(img, 850, 850, 115)
    sign(img, (W / 2, H - 22), (170, 40, 40, 255), 15)
    return "photobooth", (W, H), sl, img


def tet_roof4():
    W, H = 1000, 1000
    img = textured((W, H), (246, 232, 224), 304, 0.04)
    d = ImageDraw.Draw(img)
    sl = [[100, 110, 395, 395], [505, 110, 395, 395], [100, 515, 395, 395], [505, 515, 395, 395]]
    # soft clouds at the bottom
    for k in range(6):
        d.arc((k * 200 - 100, 920, k * 200 + 140, 1040), 180, 360, fill=(232, 170, 150, 255), width=4)
    window(img, rects(sl))
    img.alpha_composite(roof((W + 100, 230), 7, curl=False), (-50, -100))
    d = ImageDraw.Draw(img)
    # centre emblem
    d.ellipse((410, 430, 590, 610), fill=(250, 240, 230, 255), outline=DEEP + (255,), width=3)
    d.text((500, 470), "TẾT", font=F(PLAYFAIR, 40), fill=DEEP + (255,), anchor="mm")
    d.text((500, 515), "ĐINH MÙI", font=F(PLAYFAIR, 30), fill=DEEP + (255,), anchor="mm")
    d.text((500, 560), "2027", font=F(PLAYFAIR_IT, 28), fill=RED + (255,), anchor="mm")
    seal(img, (30, 860, 160, 970), ["Xuân", "2027"], DEEP)
    sign(img, (W - 40, H - 26), DEEP + (255,), 16, "rm")
    return "photobooth", (W, H), sl, img


# ---------------------------------------------------------------- Hồi Ức Xưa
def peony_fabric(size, seed):
    """Red 'chăn con công' style floral fabric: big peonies, leaves, clouds."""
    w, h = size
    img = textured(size, (200, 28, 36), seed, 0.06)
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for _ in range(int(w * h / 26000)):  # clouds
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        for k in range(3):
            d.arc((x + k * 22 - 30, y - 18, x + k * 22 + 10, y + 18), 180, 360, fill=(250, 214, 200, 255), width=4)
    for _ in range(int(w * h / 9000)):  # leaves
        x, y, a = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, math.pi * 2)
        L = rng.uniform(50, 90)
        pts = [(x, y), (x + L * math.cos(a + 0.35), y + L * math.sin(a + 0.35)), (x + L * 1.6 * math.cos(a), y + L * 1.6 * math.sin(a)),
               (x + L * math.cos(a - 0.35), y + L * math.sin(a - 0.35))]
        d.polygon(pts, fill=rng.choice([(36, 120, 70, 255), (24, 92, 56, 255), (70, 150, 80, 255)]))
    palette = [((246, 200, 200), (220, 90, 110)), ((120, 150, 230), (60, 80, 180)), ((250, 200, 90), (230, 120, 40)),
               ((250, 236, 236), (230, 150, 160))]
    for _ in range(int(w * h / 16000)):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(60, 120)
        light, dark = rng.choice(palette)
        for layer in range(4):
            rr = r * (1 - layer * 0.22)
            for k in range(7):
                a = k * 2 * math.pi / 7 + layer * 0.4
                px, py = x + rr * 0.45 * math.cos(a), y + rr * 0.45 * math.sin(a)
                col = tuple(int(light[i] + (dark[i] - light[i]) * layer / 3) for i in range(3)) + (255,)
                d.ellipse((px - rr * 0.5, py - rr * 0.5, px + rr * 0.5, py + rr * 0.5), fill=col)
        d.ellipse((x - r * 0.12, y - r * 0.12, x + r * 0.12, y + r * 0.12), fill=(250, 220, 90, 255))
    return img


def xua_hoiuc():
    W, H = 1000, 1000
    img = peony_fabric((W, H), 401)
    banner = textured((W, 220), (232, 170, 50), 402, 0.12, 1.5, 0.8)
    banner = grunge(banner, 403, 0.22)
    img.alpha_composite(banner, (0, 0))
    d = ImageDraw.Draw(img)
    for bx in (150, 830):
        d.rectangle((bx, 14, bx + 24, 206), fill=(214, 120, 40, 255))
    retro_text(img, (500, 92), "HỒI ỨC XƯA", F(ANTON, 104), (110, 34, 24))
    retro_text(img, (500, 180), "1900 HỒI ĐÓ", F(ANTON, 56), (110, 34, 24), depth=4)
    sl = [[130, 230, 740, 720]]
    sign(img, (W / 2, H - 22), (255, 236, 220, 255), 16)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def warped_checker(size, seed, a=(170, 20, 30), b=(246, 232, 200), cell=120):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx + 60 * np.sin(yy / 160 + 1.3) + 30 * np.sin((xx + yy) / 230)
    v = yy + 60 * np.sin(xx / 180 + 0.4)
    mask = ((np.floor(u / cell) + np.floor(v / cell)) % 2).astype(bool)
    arr = np.where(mask[..., None], np.array(a, np.uint8), np.array(b, np.uint8))
    shade = 1 + 0.12 * np.sin(u / 40) * np.cos(v / 50)
    return Image.fromarray(np.clip(arr * shade[..., None], 0, 255).astype(np.uint8)).convert("RGBA")


def tape_text(img, box, lines, color, seed):
    """Letters cut from paper tape: condensed caps, each letter slightly rotated."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    lh = (y1 - y0) / len(lines)
    for i, line in enumerate(lines):
        size = min(lh * 0.86, (x1 - x0) / max(1, len(line)) * 1.5)
        fnt = F(OSWALD, size, "Bold")
        total = sum(ImageDraw.Draw(img).textlength(c, font=fnt) for c in line)
        x = (x0 + x1) / 2 - total / 2
        for c in line:
            cw = ImageDraw.Draw(img).textlength(c, font=fnt)
            g = Image.new("RGBA", (int(cw + size), int(size * 1.6)), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((g.width / 2, g.height / 2), c, font=fnt, fill=color + (255,), anchor="mm")
            g = g.rotate(rng.uniform(-9, 9), resample=Image.BICUBIC)
            img.alpha_composite(g, (int(x + cw / 2 - g.width / 2), int(y0 + lh * (i + 0.5) - g.height / 2)))
            x += cw


def xua_chuc():
    W, H = 1000, 1000
    img = warped_checker((W, H), 411)
    sl = [[50, 40, 590, 920]]
    pan1 = textured((340, 500), (40, 100, 200), 412, 0.05)
    d1 = ImageDraw.Draw(pan1)
    for k in range(0, 500, 28):
        d1.line([(x, k + 8 * math.sin(x / 14)) for x in range(0, 341, 6)], fill=(56, 118, 214, 255), width=6)
    pan2 = textured((340, 500), (110, 60, 140), 413, 0.05)
    d2 = ImageDraw.Draw(pan2)
    for k in range(0, 500, 28):
        d2.line([(x, k + 8 * math.sin(x / 14)) for x in range(0, 341, 6)], fill=(124, 74, 156, 255), width=6)
    img.alpha_composite(pan1, (660, 0))
    img.alpha_composite(pan2, (660, 500))
    tape_text(img, (680, 40, 980, 440), ["SỨC", "KHOẺ", "DỒI", "DÀO"], (250, 176, 200), 5)
    tape_text(img, (680, 540, 980, 940), ["NGẬP", "TRÀN", "HẠNH", "PHÚC"], (240, 150, 100), 6)
    d = ImageDraw.Draw(img)
    rng = random.Random(4)
    for bx, by in ((700, 60), (950, 330), (700, 560), (950, 880)):
        for _ in range(3):
            x, y = bx + rng.uniform(-14, 14), by + rng.uniform(-14, 14)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(250, 190, 170, 255))
    sign(img, (345, 985), (250, 240, 220, 255), 14)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def halftone_strip(size, seed, base=(150, 30, 36)):
    w, h = size
    img = textured(size, base, seed, 0.1)
    d = ImageDraw.Draw(img)
    for y in range(0, h, 14):
        for x in range(0, w, 14):
            r = 2 + 4 * (0.5 + 0.5 * math.sin(x / 90 + y / 40))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(110, 20, 26, 255))
    return img


def hand(img, cx, cy, s, kind):
    """Rock / paper / scissors, as simple white mitten shapes."""
    d = ImageDraw.Draw(img)
    c = (250, 246, 236, 255)
    o = (60, 20, 20, 255)
    d.rounded_rectangle((cx - s * 0.5, cy - s * 0.2, cx + s * 0.5, cy + s * 0.6), int(s * 0.25), fill=c, outline=o, width=4)
    if kind == "bao":
        for k in range(4):
            x = cx - s * 0.42 + k * s * 0.28
            d.rounded_rectangle((x - s * 0.11, cy - s * 0.75, x + s * 0.11, cy), int(s * 0.1), fill=c, outline=o, width=4)
    elif kind == "keo":
        for x, a in ((cx - s * 0.15, -0.25), (cx + s * 0.15, 0.25)):
            g = Image.new("RGBA", (int(s * 0.3), int(s * 0.9)), (0, 0, 0, 0))
            ImageDraw.Draw(g).rounded_rectangle((2, 2, g.width - 2, g.height - 2), int(s * 0.12), fill=c, outline=o, width=4)
            g = g.rotate(math.degrees(-a), expand=True, resample=Image.BICUBIC)
            img.alpha_composite(g, (int(x - g.width / 2), int(cy - s * 0.85)))
    d.rounded_rectangle((cx - s * 0.5, cy - s * 0.2, cx + s * 0.5, cy + s * 0.6), int(s * 0.25), fill=c, outline=o, width=4)
    for k in range(3):
        d.arc((cx - s * 0.45 + k * s * 0.3, cy - s * 0.3, cx - s * 0.15 + k * s * 0.3, cy), 0, 180, fill=o, width=3)


def xua_oantuxi():
    W, H = 1000, 1000
    img = textured((W, H), (146, 36, 38), 421, 0.05)
    img.alpha_composite(halftone_strip((W, 110), 422), (0, 0))
    sl = [[56, 110, 888, 610]]
    retro_text(img, (500, 800), "OẲN TÙ XÌ", F(OSWALD, 120, "Bold"), (252, 248, 240), ((60, 20, 20),), 6)
    d = ImageDraw.Draw(img)
    for i, word in enumerate(("BÚA", "BAO", "KÉO")):
        cx = 260 + i * 240
        d.ellipse((cx - 70, 860, cx + 70, 960), fill=(252, 248, 240, 255), outline=(60, 20, 20, 255), width=5)
        d.text((cx, 910), word, font=F(OSWALD, 44, "Bold"), fill=(146, 36, 38, 255), anchor="mm")
    sign(img, (W - 30, H - 20), (250, 220, 210, 230), 14, "rm")
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def xua_zo():
    """Retro poster 'Một hai ba zô!' (a toast; no drinking or smoking slogans)."""
    W, H = 1000, 1000
    img = textured((W, H), (246, 240, 200), 431, 0.04)
    sl = [[440, 0, 560, 1000]]
    p = Image.new("RGBA", (380, 600), (0, 0, 0, 0))
    pd = ImageDraw.Draw(p)
    pd.rectangle((0, 0, 380, 600), fill=(232, 160, 80, 255))
    for k in range(18):  # sunburst
        a0, a1 = k * 20, k * 20 + 10
        pd.pieslice((-400, -100, 780, 1080), a0, a1, fill=(244, 184, 100, 255))
    pd.rounded_rectangle((24, 140, 356, 470), 30, fill=(44, 110, 120, 255))
    for x, tilt in ((120, -14), (250, 12)):
        mug = Image.new("RGBA", (130, 170), (0, 0, 0, 0))
        md = ImageDraw.Draw(mug)
        md.rounded_rectangle((10, 30, 100, 160), 12, fill=(246, 190, 50, 255), outline=(150, 90, 20, 255), width=4)
        md.arc((80, 60, 126, 130), 270, 90, fill=(150, 90, 20, 255), width=10)
        for k in range(3):
            md.line((30 + k * 25, 50, 30 + k * 25, 140), fill=(255, 226, 140, 255), width=8)
        md.ellipse((0, 4, 110, 56), fill=(252, 250, 240, 255))
        mug = mug.rotate(tilt, expand=True, resample=Image.BICUBIC)
        p.alpha_composite(mug, (x - mug.width // 2, 190))
    pd = ImageDraw.Draw(p)
    pd.text((190, 60), "MỘT HAI BA", font=F(ANTON, 62), fill=(110, 34, 24, 255), anchor="mm")
    pd.text((190, 420), "vui là chính, say là phụ", font=F(PLAYFAIR_IT, 26), fill=(252, 246, 230, 255), anchor="mm")
    pd.rectangle((0, 500, 380, 580), fill=(190, 60, 60, 255))
    pd.text((190, 540), "ZÔ!", font=F(ANTON, 70), fill=(252, 240, 220, 255), anchor="mm")
    p = grunge(p, 432, 0.2)
    paste_shadowed(img, p, (30, 200), (6, 10), 10, 0.35)
    sign(img, (220, 960), (150, 90, 50, 255), 15)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


TET2 = [
    ("roofart", "Tết Đinh Mùi An Khang", ["#962228", "#F6ECD6"], tet_roofart),
    ("dinhmui", "Chúc Mừng Năm Mới", ["#DC181C", "#F8EEDC"], tet_dinhmui),
    ("goat", "Linh Dê Đón Xuân", ["#C82428", "#F6E6C8"], tet_goat),
    ("roof4", "Xuân Sum Vầy Mái Ngói", ["#962228", "#F6E8E0"], tet_roof4),
]

XUA_GROUP = ("group_hoi_uc_xua", "Hồi Ức Xưa 📻")
XUA = [
    ("hoiuc", "Một ngàn chín trăm hồi đó", ["#C81C24", "#E8AA32"], xua_hoiuc),
    ("chuc", "Xuân Phúc Lộc Đầy Nhà", ["#2864C8", "#6E3C8C"], xua_chuc),
    ("oantuxi", "Oẳn tù xì", ["#922426", "#FAF6EC"], xua_oantuxi),
    ("zo", "Một hai ba zô", ["#E8A050", "#2C6E78"], xua_zo),
]


# ------------------------------------------------------------- more Tết fun
def band(img, box, color, seed):
    b = textured((box[2] - box[0], box[3] - box[1]), color, seed, 0.08, 1.2, 0.6)
    img.alpha_composite(grunge(b, seed + 1, 0.15), box[:2])


def fit_text(d, text, font_path, box, weight=None, max_size=200):
    """Largest font size whose text fits inside the box."""
    w, h = box[2] - box[0], box[3] - box[1]
    size = max_size
    while size > 10:
        f = F(font_path, size, weight)
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        if r - l <= w and b - t <= h:
            return f
        size -= 2
    return F(font_path, size, weight)


def tet_happy():
    """Retro type poster 'Tết này anh không thèm đốt pháo…' with two photos on the right."""
    W, H = 1000, 1000
    img = textured((W, H), (214, 180, 120), 441, 0.1, 2, 1.2)
    sl = [[445, 0, 555, 485], [445, 515, 555, 485]]
    rows = [
        ((40, 200, 410, 300), (90, 160, 160), "TẾT NÀY", ANTON, (236, 184, 100), None),
        ((40, 300, 410, 390), (130, 80, 50), "ANH KHÔNG THÈM", ANTON, (200, 50, 60), None),
        ((40, 390, 410, 470), (170, 210, 200), "ĐỐT PHÁO", ANTON, (236, 204, 170), None),
        ((40, 470, 410, 560), (232, 130, 50), "Vì cái miệng em", PLAYFAIR_IT, (120, 170, 150), None),
        ((40, 560, 410, 690), (236, 150, 110), "ĐÃ ĐỦ", ANTON, (100, 140, 100), None),
        ((40, 690, 410, 800), (240, 170, 50), "ỒN ÀO", ANTON, (246, 232, 200), None),
    ]
    d = ImageDraw.Draw(img)
    d.rectangle((26, 186, 424, 814), fill=(226, 196, 140, 255))
    for i, (box, bg, text, font, fg, _w) in enumerate(rows):
        band(img, box, bg, 450 + i)
        d = ImageDraw.Draw(img)
        pad = (box[0] + 14, box[1] + 8, box[2] - 14, box[3] - 8)
        fnt = fit_text(d, text, font, pad)
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        retro_text(img, (cx, cy), text, fnt, fg, ((70, 40, 30),), 3)
    d = ImageDraw.Draw(img)
    d.rectangle((445, 485, 1000, 515), fill=(220, 186, 126, 255))
    sign(img, (225, 960), (110, 70, 40, 255), 15)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def meditating_cow(size):
    """Cartoon cow sitting cross-legged, palms up: drawn from simple shapes."""
    W, H = 400, 420
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white, brown, pink, line = (250, 248, 244, 255), (150, 84, 44, 255), (236, 170, 170, 255), (80, 50, 30, 255)
    d.ellipse((60, 300, 340, 410), fill=white, outline=line, width=4)  # crossed legs
    d.arc((90, 320, 210, 400), 200, 340, fill=line, width=4)
    d.arc((190, 320, 310, 400), 200, 340, fill=line, width=4)
    d.rounded_rectangle((120, 150, 280, 350), 60, fill=white, outline=line, width=4)  # body
    d.ellipse((130, 170, 190, 240), fill=brown)
    d.ellipse((220, 250, 270, 300), fill=brown)
    for s in (-1, 1):  # arms resting on knees, palms up
        x0 = 200 + s * 80
        d.line((x0, 190, x0 + s * 70, 300), fill=line, width=26)
        d.line((x0, 190, x0 + s * 70, 300), fill=white, width=18)
        d.ellipse((x0 + s * 70 - 18, 292, x0 + s * 70 + 18, 318), fill=white, outline=line, width=4)
    d.ellipse((140, 30, 260, 170), fill=white, outline=line, width=4)  # head
    d.ellipse((150, 40, 200, 100), fill=brown)
    for s in (-1, 1):
        d.ellipse((200 + s * 85 - 34, 70, 200 + s * 85 + 34, 100), fill=brown, outline=line, width=3)  # ears
        d.arc((200 + s * 40 - 22, 8, 200 + s * 40 + 22, 52), 180 if s < 0 else 270, 270 if s < 0 else 360, fill=(230, 220, 200, 255), width=8)
        d.line((200 + s * 22, 98, 200 + s * 38, 98), fill=line, width=4)  # calm closed eyes
    d.ellipse((165, 120, 235, 165), fill=pink, outline=line, width=3)
    d.ellipse((185, 135, 193, 145), fill=line)
    d.ellipse((207, 135, 215, 145), fill=line)
    return im.resize(size, Image.LANCZOS)


def tet_giausang():
    """'Giàu sang sung túc ập đến với tôi': full-photo overlay with grass hills and a zen cow."""
    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sl = [[0, 0, W, H]]
    window(img, rects(sl))
    grass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grass)
    pts = [(x, 790 + 22 * math.sin(x / 160) + 10 * math.sin(x / 47)) for x in range(0, W + 1, 5)]
    gd.polygon(pts + [(W, H), (0, H)], fill=(110, 190, 40, 255))
    arr = np.asarray(grass).astype(np.float32)
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    shade = 1.15 - 0.35 * np.clip((yy - 780) / 220, 0, 1)
    arr[..., :3] *= shade[..., None]
    grass = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    img.alpha_composite(grass)
    paste_shadowed(img, meditating_cow((300, 315)), (350, 600), (0, 8), 10, 0.4)
    for txt, y, size in (("GIÀU SANG", 150, 140), ("SUNG TÚC", 290, 140)):
        m = text_layer(img.size, (W / 2, y), txt, F(ANTON, size))
        drop_shadow(img, m, (0, 4), 8, 0.7)
        white = Image.new("RGBA", img.size, (250, 250, 250, 255))
        white.putalpha(m)
        img.alpha_composite(white)
    d = ImageDraw.Draw(img)
    d.text((320, 385), "ập đến với tôi", font=F(PLAYFAIR_IT, 32), fill=(250, 250, 250, 255), anchor="lm",
           stroke_width=2, stroke_fill=(0, 0, 0, 160))
    d.text((W / 2, 960), "xin cảm ơn", font=F(PLAYFAIR_IT, 36), fill=(250, 250, 250, 255), anchor="mm")
    sign(img, (W - 30, H - 16), (240, 250, 230, 230), 13, "rm")
    return "frame", (W, H), sl, img


TET2 = TET2 + [
    ("chuc", "Xuân Phúc Lộc Đầy Nhà", ["#2864C8", "#6E3C8C"], xua_chuc),
    ("hoiuc", "Một ngàn chín trăm hồi đó", ["#C81C24", "#E8AA32"], xua_hoiuc),
    ("oantuxi", "Oẳn tù xì", ["#922426", "#FAF6EC"], xua_oantuxi),
    ("zo", "Một hai ba zô", ["#E8A050", "#2C6E78"], xua_zo),
    ("happy", "Háp pi liu dia", ["#D6B478", "#5AA0A0"], tet_happy),
    ("giausang", "Giàu sang sung túc", ["#6EBE28", "#111111"], tet_giausang),
]
