"""BST Lễ lạt (second set): holiday frames for the 'Lễ lạt đồ đó' group.

Seven layouts in the style of the reference menu plus one frame for each holiday the
owner asked for (14/2, 14/3, 30/4, 1/5, 1/6, Trung thu, 5/9, 20/10, 24/12, 1/1).
Everything is drawn in code with OFL fonts: no third-party artwork, brands,
characters or real people. Every frame carries the LOCKETGOLDBYNAW signature.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from naw_noel2 import (DANCING, gold_text, HERE, INTER, OSWALD, PLAYFAIR, VIBES, ANTON, F, bow, drop_shadow, noise,
                       paste_shadowed, polaroid_tilt, quad, sign, snowflake, spaced, text_layer, textured, window)

PLAYFAIR_IT = os.path.join(HERE, "PlayfairDisplay-Italic.ttf")
YEAR = "2027"


def rects(slots):
    return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in slots]


def to_square(build, S=1200):
    """Render a portrait frame then fit it, undistorted, onto an S×S square so
    Locket's 1:1 crop never cuts it. Side/top margins are filled by stretching the
    frame's own edge pixels, so there are no empty bars — the background runs to the
    edge. Photo slots are remapped by the same scale/offset."""
    def wrapped():
        kind, (W, H), slots, img = build()
        if W == H:
            return kind, (W, H), slots, img
        scale = S / max(W, H)
        nw, nh = round(W * scale), round(H * scale)
        img = img.resize((nw, nh), Image.LANCZOS)
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ox, oy = (S - nw) // 2, (S - nh) // 2
        if ox > 0:  # extend left/right edge columns into the side margins
            canvas.alpha_composite(img.crop((0, 0, 1, nh)).resize((ox, nh)), (0, oy))
            canvas.alpha_composite(img.crop((nw - 1, 0, nw, nh)).resize((S - nw - ox, nh)), (ox + nw, oy))
        if oy > 0:  # extend top/bottom edge rows into the vertical margins
            canvas.alpha_composite(img.crop((0, 0, nw, 1)).resize((nw, oy)), (ox, 0))
            canvas.alpha_composite(img.crop((0, nh - 1, nw, nh)).resize((nw, S - nh - oy)), (ox, oy + nh))
        canvas.alpha_composite(img, (ox, oy))
        nslots = [[round(x * scale) + ox, round(y * scale) + oy, round(w * scale), round(h * scale)]
                  for x, y, w, h in slots]
        return kind, (S, S), nslots, canvas
    return wrapped


def T(img, xy, text, fnt, fill, anchor="mm", stroke=0, sfill=None):
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke,
                             stroke_fill=sfill)


def colour_text(img, xy, text, fnt, fill, anchor="mm"):
    lay = Image.new("RGBA", img.size, fill)
    lay.putalpha(text_layer(img.size, xy, text, fnt, anchor))
    img.alpha_composite(lay)


def shadow_text(img, xy, text, fnt, fill, off=(0, 4), blur=6, alpha=0.6, anchor="mm"):
    m = text_layer(img.size, xy, text, fnt, anchor)
    drop_shadow(img, m, off, blur, alpha)
    lay = Image.new("RGBA", img.size, fill)
    lay.putalpha(m)
    img.alpha_composite(lay)


def retro(img, xy, text, fnt, face, shade, depth=6):
    for k in range(depth, 0, -1):
        colour_text(img, (xy[0] + k * 0.6, xy[1] + k), text, fnt, shade)
    colour_text(img, xy, text, fnt, face)


def arc_text(img, text, fnt, cx, cy, R, fill, shadow=True):
    """Letters along the top of a circle whose highest point is (cx, cy)."""
    d = ImageDraw.Draw(img)
    widths = [d.textlength(c, font=fnt) for c in text]
    total = sum(widths)
    acc = -total / 2
    size = fnt.size
    for c, w in zip(text, widths):
        a = (acc + w / 2) / R
        x, y = cx + R * math.sin(a), cy + R * (1 - math.cos(a))
        g = Image.new("RGBA", (int(size * 2), int(size * 2)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((size, size), c, font=fnt, fill=fill, anchor="mm")
        g = g.rotate(-math.degrees(a), resample=Image.BICUBIC)
        if shadow:
            sh = Image.new("RGBA", g.size, (0, 0, 0, 0))
            sh.putalpha(g.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: v * 0.35))
            img.alpha_composite(sh, (int(x - size + 3), int(y - size + 5)))
        img.alpha_composite(g, (int(x - size), int(y - size)))
        acc += w


def heart_poly(cx, cy, s):
    return [(cx + s * 16 * math.sin(t) ** 3,
             cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
            for t in [i * 2 * math.pi / 90 for i in range(90)]]


def star_poly(cx, cy, r, inner=0.45, points=5, rot=-math.pi / 2):
    return [(cx + (r if k % 2 == 0 else r * inner) * math.cos(rot + math.pi * k / points),
             cy + (r if k % 2 == 0 else r * inner) * math.sin(rot + math.pi * k / points))
            for k in range(points * 2)]


def glow(img, poly_or_box, color, blur, kind="poly"):
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    (md.polygon if kind == "poly" else md.ellipse)(poly_or_box, fill=255)
    lay = Image.new("RGBA", img.size, color)
    lay.putalpha(m.filter(ImageFilter.GaussianBlur(blur)))
    img.alpha_composite(lay)


def rotated_poly(pts, cx, cy, deg, s=1.0):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + s * (x * ca - y * sa), cy + s * (x * sa + y * ca)) for x, y in pts]


def plane(d, cx, cy, deg, s, fill):
    body = [(-30, -4), (26, -4), (34, 0), (26, 4), (-30, 4)]
    wing1 = [(2, -3), (-10, -30), (-3, -30), (12, -3)]
    wing2 = [(x, -y) for x, y in wing1]
    tail = [(-30, -3), (-37, -15), (-32, -15), (-22, -3)]
    tail2 = [(x, -y) for x, y in tail]
    for p in (body, wing1, wing2, tail, tail2):
        d.polygon(rotated_poly(p, cx, cy, deg, s), fill=fill)


def dashed(d, pts, fill, width=2, on=2, off=2):
    for i in range(0, len(pts) - 1, on + off):
        d.line(pts[i:i + on + 1], fill=fill, width=width)


def barcode(img, box, seed, fill):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    x = x0
    while x < x1:
        w = rng.choice((2, 3, 3, 5, 7))
        if rng.random() < 0.62:
            d.rectangle((x, y0, min(x1, x + w), y1 - 22), fill=fill)
        x += w + rng.choice((2, 3, 4))
    f = F(INTER % "Regular", 13)
    for i, t in enumerate(("0", "24563", "84926", "34", "2")):
        d.text((x0 + (x1 - x0) * (0, 0.25, 0.5, 0.82, 0.95)[i], y1 - 8), t, font=f, fill=fill, anchor="lm")


def wood(size, base, seed):
    w, h = size
    rng = np.random.default_rng(seed)
    streak = Image.fromarray(np.clip(rng.normal(0, 1, (h // 3 + 1, 18)) * 40 + 128, 0, 255).astype(np.uint8))
    streak = np.asarray(streak.resize((w, h), Image.BICUBIC), np.float32) / 128 - 1
    grain = np.asarray(noise(size, seed + 1, 1), np.float32) / 128 - 1
    arr = np.empty((h, w, 3), np.float32)
    arr[:] = base
    arr *= (1 + 0.16 * streak + 0.05 * grain)[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def light_rays(img, origin, color=(255, 250, 230), alpha=70, n=4, seed=0):
    rng = random.Random(seed)
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    ox, oy = origin
    for _ in range(n):
        a = rng.uniform(1.9, 2.7)
        da = rng.uniform(0.05, 0.12)
        L = 1600
        d.polygon([(ox, oy), (ox + L * math.cos(a - da), oy + L * math.sin(a - da)),
                   (ox + L * math.cos(a + da), oy + L * math.sin(a + da))], fill=alpha)
    lay = Image.new("RGBA", img.size, color + (255,))
    lay.putalpha(m.filter(ImageFilter.GaussianBlur(28)))
    img.alpha_composite(lay)


def leaf(img, cx, cy, w, h, deg, color, blur=0):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = [(-w / 2 + w * t, (h / 2) * math.sin(math.pi * t)) for t in [i / 30 for i in range(31)]]
    pts += [(-w / 2 + w * t, -(h / 2) * math.sin(math.pi * t)) for t in [i / 30 for i in range(30, -1, -1)]]
    d.polygon(rotated_poly(pts, cx, cy, deg), fill=color + (255,))
    dark = tuple(int(c * 0.7) for c in color) + (255,)
    d.line(rotated_poly([(-w / 2, 0), (w / 2, 0)], cx, cy, deg), fill=dark, width=3)
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(lay)


def rose(img, cx, cy, r, color, seed):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    dark = tuple(int(c * 0.62) for c in color) + (255,)
    light = tuple(min(255, int(c * 1.15 + 18)) for c in color) + (255,)
    for k in range(6):
        a = k * math.pi / 3 + rng.random()
        px, py = cx + r * 0.45 * math.cos(a), cy + r * 0.45 * math.sin(a)
        d.ellipse((px - r * 0.62, py - r * 0.62, px + r * 0.62, py + r * 0.62), fill=color + (255,), outline=dark, width=2)
    d.ellipse((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), fill=light, outline=dark, width=2)
    rr = r * 0.6
    a0 = rng.uniform(0, 360)
    while rr > 4:
        d.arc((cx - rr, cy - rr, cx + rr, cy + rr), a0, a0 + 250, fill=dark, width=3)
        a0 += 110
        rr *= 0.72


def confetti(d, rng, box, n, colours, avoid=()):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(sx - 10 < x < sx + sw + 10 and sy - 10 < y < sy + sh + 10 for sx, sy, sw, sh in avoid):
            continue
        c = rng.choice(colours)
        if rng.random() < 0.5:
            d.polygon(rotated_poly([(-7, -3), (7, -3), (7, 3), (-7, 3)], x, y, rng.uniform(0, 180)), fill=c)
        else:
            r = rng.uniform(3, 6)
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)


# ======================================================= reference layouts
def le_bday4():
    """Denim backdrop, white card, four black windows, 'HAPPY Birthday' and a little plane."""
    W, H = 1000, 1000
    img = textured((W, H), (92, 102, 114), 701, 0.16, 1.0)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        d.line((0, y, W, y), fill=(70, 80, 92, 60))
    for x in range(0, W, 4):
        d.line((x, 0, x, H), fill=(120, 130, 142, 40))
    card = Image.new("L", (W, H), 0)
    ImageDraw.Draw(card).rectangle((105, -10, 895, H + 10), fill=255)
    drop_shadow(img, card, (6, 0), 14, 0.5)
    paper = textured((W, H), (242, 242, 240), 702, 0.02)
    paper.putalpha(card)
    img.alpha_composite(paper)
    sl = [[150, 40, 420, 420], [592, 40, 270, 270], [592, 325, 270, 270], [150, 480, 270, 270]]
    d = ImageDraw.Draw(img)
    plane(d, 465, 520, 30, 0.95, (20, 20, 20, 255))
    loop = [(500 + 40 * t + 26 * math.sin(t * 5.2), 540 + 12 * t - 34 * math.sin(t * 2.6) * (t < 1.3))
            for t in [i / 40 for i in range(0, 90)]]
    dashed(d, loop, (40, 40, 40, 255), 2, 1, 2)
    arc_text(img, "HAPPY", F(PLAYFAIR, 132, "Black"), 690, 690, 900, (18, 18, 18, 255))
    T(img, (690, 820), "Birthday", F(VIBES, 96), (18, 18, 18, 255))
    wish = ["May your journey ahead be filled with", "happiness, new adventures, and beautiful memories.",
            "Wishing you a year full of smiles, success, and", "endless joy"]
    fw = F(DANCING, 27)
    for i, line in enumerate(wish):
        T(img, (480, 885 + i * 27), line, fw, (30, 30, 30, 255))
    sign(img, (790, 985), (90, 90, 90, 255), 12)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def le_nhagiao():
    """Orange wooden desk, sunlight, pinned white card and a fountain pen: Ngày Nhà giáo 20/11."""
    W, H = 1000, 1000
    img = wood((W, H), (206, 122, 42), 711)
    light_rays(img, (900, -60), seed=3, n=5)
    for cx, cy, w, h, deg in ((60, 40, 220, 80, 30), (930, 950, 260, 90, -40), (70, 960, 240, 80, 20)):
        leaf(img, cx, cy, w, h, deg, (110, 170, 60), 10)
    T(img, (300, 75), "CHÀO MỪNG", F(INTER % "ExtraBold", 56), (255, 255, 255, 255), stroke=3, sfill=(150, 80, 30, 255))
    T(img, (290, 170), "Ngày Nhà giáo", F(VIBES, 84), (255, 255, 255, 255), stroke=2, sfill=(150, 80, 30, 255))
    T(img, (310, 250), "VIỆT NAM", F(INTER % "ExtraBold", 54), (255, 255, 255, 255), stroke=3, sfill=(150, 80, 30, 255))
    shadow_text(img, (735, 190), "20/11", F(OSWALD, 180, "Bold"), (255, 255, 255, 255), (4, 6), 6, 0.45)
    d = ImageDraw.Draw(img)
    for k, (a, ln) in enumerate(((-0.5, 46), (-0.15, 56), (0.2, 56), (0.55, 46))):
        x0, y0 = 890 + 20 * math.cos(a), 205 + 70 * math.sin(a)
        d.line((x0, y0, x0 + ln * math.cos(a), y0 + ln * math.sin(a)), fill=(255, 255, 255, 230), width=4)
    T(img, (900, 36), "20 · 11", F(OSWALD, 32, "Bold"), (255, 255, 255, 255))
    card = quad(540, 650, 920, 700, -1.2)
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(card, fill=255)
    drop_shadow(img, m, (6, 14), 16, 0.5)
    paper = textured((W, H), (250, 249, 246), 712, 0.02)
    paper.putalpha(m)
    img.alpha_composite(paper)
    sl = [[115, 345, 845, 445]]
    d = ImageDraw.Draw(img)
    d.rectangle((111, 341, 963, 793), outline=(160, 100, 40, 255), width=4)
    msg = ["Nhân ngày Nhà Giáo Việt Nam 20 tháng 11, xin gửi đến thầy cô lời chúc",
           "sức khỏe, hạnh phúc và luôn thành công trong sự nghiệp trồng người.",
           "Cảm ơn thầy cô vì những cống hiến tận tụy và đầy cảm hứng"]
    for i, line in enumerate(msg):
        T(img, (540, 840 + i * 32), line, F(INTER % "Medium", 21), (150, 84, 30, 255))
    # push pin
    pin = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pin)
    pd.ellipse((60, 270, 150, 350), fill=(60, 150, 40, 255))
    pd.ellipse((78, 262, 140, 318), fill=(110, 200, 70, 255))
    pd.ellipse((92, 270, 112, 288), fill=(200, 240, 170, 255))
    paste_shadowed(img, pin, (0, 0), (-14, 12), 8, 0.45)
    # pen
    pen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pen)
    pd.polygon(rotated_poly([(-200, -16), (170, -16), (170, 16), (-200, 16)], 860, 930, -24), fill=(70, 74, 82, 255))
    pd.polygon(rotated_poly([(-200, -12), (60, -12), (60, -4), (-200, -4)], 860, 930, -24), fill=(200, 205, 214, 255))
    pd.polygon(rotated_poly([(-40, -17), (-20, -17), (-20, 17), (-40, 17)], 860, 930, -24), fill=(220, 222, 228, 255))
    pd.polygon(rotated_poly([(-200, -16), (-262, 0), (-200, 16)], 860, 930, -24), fill=(190, 190, 196, 255))
    paste_shadowed(img, pen, (0, 0), (10, 14), 8, 0.45)
    sign(img, (300, 975), (255, 240, 220, 255), 13)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def script_paper(size, seed, ink=(200, 196, 196)):
    img = textured(size, (238, 236, 234), seed, 0.04, 2, 1)
    rng = random.Random(seed)
    words = ["memories", "forever", "with love", "thank you", "always", "you & me", "today"]
    f = F(VIBES, 64)
    for _ in range(26):
        g = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((210, 60), rng.choice(words), font=f, fill=ink + (110,), anchor="mm")
        g = g.rotate(rng.uniform(-70, 70), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(g, (rng.randrange(-150, size[0] - 100), rng.randrange(-60, size[1] - 60)))
    return img


def le_mensred():
    """Red hand-lettered 'International Men's Day' over a tilted instant photo."""
    W, H = 1000, 1000
    red = (232, 58, 48, 255)
    img = script_paper((W, H), 721)
    f = F(INTER % "Medium", 26)
    T(img, (50, 62), "PHOTOBOOTH", f, red, "lm")
    T(img, (W / 2, 62), YEAR, f, red)
    T(img, (950, 62), "19/11", f, red, "rm")
    win = polaroid_tilt(img, [118, 275, 790, 520], -1.2, side=42, top=42, bottom=130, paper=(244, 246, 248), seed=3)
    window(img, [win])
    T(img, (510, 175), "International", F(DANCING, 140, "Bold"), red)
    T(img, (530, 830), "Men's Day", F(DANCING, 170, "Bold"), red)
    T(img, (520, 945), "NGÀY CỦA CÁC ANH", F(INTER % "Medium", 24), red)
    sign(img, (850, 975), (232, 58, 48, 220), 12)
    return "frame", (W, H), [[118, 275, 790, 520]], img


def le_thayco():
    """Wide photo on top, blue sticker-script 'Nhà giáo Việt Nam' over its lower edge."""
    W, H = 1000, 1000
    blue = (52, 92, 232, 255)
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    sl = [[30, 30, 940, 640]]
    window(img, rects(sl))
    f = F(INTER % "SemiBold", 22)
    for x, t, a in ((62, "PHOTOBOOTH", "lm"), (W / 2, YEAR, "mm"), (938, "20/11", "rm")):
        T(img, (x, 100), t, f, (255, 255, 255, 255), a, 2, (0, 0, 0, 90))
    fs = F(VIBES, 200)
    for txt, xy in (("Nhà giáo", (520, 700)), ("Việt Nam", (500, 850))):
        T(img, xy, txt, fs, (255, 255, 255, 255), stroke=16, sfill=(255, 255, 255, 255))
    for txt, xy in (("Nhà giáo", (520, 700)), ("Việt Nam", (500, 850))):
        T(img, xy, txt, fs, blue)
    fm = F(INTER % "SemiBold", 19)
    T(img, (W / 2, 925), "Nhân ngày 20/11, em xin kính chúc thầy/cô luôn mạnh khỏe, hạnh phúc và thành công", fm, blue)
    T(img, (W / 2, 950), "Cảm ơn thầy/cô đã tận tâm dìu dắt, truyền cảm hứng và kiến thức quý báu cho chúng em", fm, blue)
    sign(img, (W / 2, 982), (52, 92, 232, 200), 12)
    return "frame", (W, H), sl, img


def le_mensgreen():
    """Teal side panel, checker band, retro cream 'International Men's Day', barcode."""
    W, H = 1000, 1000
    teal = (62, 130, 114)
    img = textured((W, H), teal, 731, 0.07, 1.5, 0.8)
    d = ImageDraw.Draw(img)
    cell = 62
    for i, x in enumerate(range(315, W, cell)):
        for j, y in enumerate((0, cell)):
            c = (250, 248, 236, 255) if (i + j) % 2 == 0 else teal + (255,)
            d.rectangle((x, y, x + cell, y + cell), fill=c)
    sl = [[315, 124, 685, 876]]
    window(img, rects(sl))
    T(img, (48, 142), "PHOTOBOOTH", F(INTER % "Regular", 20), (250, 246, 230, 255), "lm")
    cream, shade = (252, 236, 170, 255), (196, 112, 104, 255)
    retro(img, (330, 610), "International", F(DANCING, 78, "Bold"), cream, shade, 5)
    retro(img, (340, 705), "Men's Day", F(DANCING, 118, "Bold"), cream, shade, 6)
    barcode(img, (48, 860, 300, 960), 9, (250, 250, 250, 255))
    sign(img, (160, 985), (240, 240, 230, 220), 11)
    return "frame", (W, H), sl, img


def le_vanhoa():
    """Black strip with huge vertical 'PHOTOBOOTH': Ngày Văn hóa Việt Nam 24/11."""
    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (6, 6, 6, 255))
    sl = [[300, 0, 700, 1000]]
    strip = Image.new("RGBA", (H, 300), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip)
    sd.text((40, 115), "PHOTOBOOTH", font=F(INTER % "Bold", 128), fill=(255, 255, 255, 255), anchor="lm")
    sd.text((40, 232), "NGÀY VĂN HÓA VIỆT NAM", font=F(INTER % "Medium", 26), fill=(255, 255, 255, 255), anchor="lm")
    sd.text((940, 232), "24/11/" + YEAR, font=F(INTER % "Medium", 26), fill=(255, 255, 255, 255), anchor="rm")
    img.alpha_composite(strip.rotate(90, expand=True), (0, 0))
    sign(img, (150, 985), (160, 160, 160, 255), 11)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def mountains(img, seed):
    rng = random.Random(seed)
    W, H = img.size
    layers = [((150, 180, 205), 330, 140), ((110, 160, 150), 380, 160), ((70, 130, 90), 450, 120)]
    for col, base, amp in layers:
        pts = [(0, H)]
        x = -40
        while x < W + 80:
            pts.append((x, base - rng.uniform(0.2, 1) * amp))
            x += rng.uniform(90, 170)
            pts.append((x, base + rng.uniform(-10, 40)))
            x += rng.uniform(40, 90)
        pts.append((W, H))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).polygon(pts, fill=col + (255,))
        img.alpha_composite(lay)
        cloud = Image.new("L", img.size, 0)
        cd = ImageDraw.Draw(cloud)
        for _ in range(16):
            cx, cy = rng.uniform(0, W), base + rng.uniform(-10, 40)
            r = rng.uniform(40, 90)
            cd.ellipse((cx - r * 1.8, cy - r * 0.6, cx + r * 1.8, cy + r * 0.6), fill=220)
        c = Image.new("RGBA", img.size, (255, 255, 255, 255))
        c.putalpha(cloud.filter(ImageFilter.GaussianBlur(18)))
        img.alpha_composite(c)


def pine(d, x, base, h, col=(40, 100, 60, 255)):
    d.rectangle((x - 4, base - h * 0.2, x + 4, base), fill=(90, 60, 40, 255))
    for k in range(4):
        y = base - h * 0.15 - k * h * 0.2
        w = h * (0.34 - k * 0.06)
        d.polygon([(x - w, y), (x + w, y), (x, y - h * 0.32)], fill=col)


def le_kyquansan():
    """Trekking badge: mountains, cloud sea, tent and campfire around a dotted photo card."""
    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sky = np.zeros((H, W, 3), np.float32)
    t = np.linspace(0, 1, H)[:, None]
    sky[:] = (np.array([40, 110, 200]) * (1 - t) + np.array([210, 232, 246]) * t)[:, None, :][:, 0][:, None, :]
    img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    mountains(img, 741)
    d = ImageDraw.Draw(img)
    ground = [(0, 840)] + [(x, 800 + 20 * math.sin(x / 90)) for x in range(0, W + 1, 20)] + [(W, H), (0, H)]
    d.polygon(ground, fill=(140, 180, 80, 255))
    d.polygon([(0, 930)] + [(x, 900 + 14 * math.sin(x / 70)) for x in range(0, W + 1, 20)] + [(W, H), (0, H)],
              fill=(226, 206, 160, 255))
    for x, h in ((30, 260), (90, 300), (150, 240), (40, 200)):
        pine(d, x, 640 if h > 210 else 700, h)
    # swing
    d.line((40, 820, 70, 680, 100, 820), fill=(120, 80, 40, 255), width=7)
    d.line((140, 820, 170, 680, 200, 820), fill=(120, 80, 40, 255), width=7)
    d.line((70, 680, 170, 680), fill=(120, 80, 40, 255), width=8)
    d.line((105, 682, 105, 770), fill=(90, 60, 30, 255), width=2)
    d.line((135, 682, 135, 770), fill=(90, 60, 30, 255), width=2)
    d.rectangle((98, 768, 142, 778), fill=(140, 90, 40, 255))
    # tent and campfire
    d.polygon([(840, 520), (990, 520), (930, 400)], fill=(240, 120, 30, 255))
    d.polygon([(900, 520), (930, 400), (950, 520)], fill=(200, 80, 20, 255))
    d.polygon([(910, 520), (930, 450), (940, 520)], fill=(60, 40, 30, 255))
    for k in range(6):
        a = k * math.pi / 3
        d.ellipse((900 + 30 * math.cos(a) - 9, 585 + 10 * math.sin(a) - 6, 900 + 30 * math.cos(a) + 9,
                   585 + 10 * math.sin(a) + 6), fill=(130, 130, 130, 255))
    glow(img, (865, 520, 935, 600), (255, 170, 40, 200), 14, "ellipse")
    d = ImageDraw.Draw(img)
    d.polygon([(880, 590), (900, 520), (920, 590)], fill=(250, 120, 30, 255))
    d.polygon([(890, 590), (900, 545), (910, 590)], fill=(255, 220, 80, 255))
    # rhododendron
    rng = random.Random(4)
    for _ in range(14):
        x, y = rng.uniform(880, 1000), rng.uniform(260, 380)
        d.ellipse((x - 26, y - 22, x + 26, y + 22), fill=(50, 110, 50, 255))
    for _ in range(9):
        x, y = rng.uniform(890, 990), rng.uniform(250, 370)
        for k in range(5):
            a = k * 2 * math.pi / 5
            d.ellipse((x + 9 * math.cos(a) - 8, y + 9 * math.sin(a) - 8, x + 9 * math.cos(a) + 8,
                       y + 9 * math.sin(a) + 8), fill=(220, 50, 60, 255))
    # card
    card = Image.new("L", (W, H), 0)
    ImageDraw.Draw(card).rounded_rectangle((232, 245, 852, 940), 22, fill=255)
    drop_shadow(img, card, (6, 12), 14, 0.5)
    white = Image.new("RGBA", (W, H), (252, 251, 248, 255))
    white.putalpha(card)
    img.alpha_composite(white)
    d = ImageDraw.Draw(img)
    for x in range(250, 836, 14):
        for y in (262, 803):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(110, 60, 30, 255))
    for y in range(262, 804, 14):
        for x in (250, 834):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(110, 60, 30, 255))
    sl = [[270, 280, 546, 506]]
    T(img, (580, 858), "Kỳ Quan San", F(DANCING, 96, "Bold"), (226, 86, 30, 255), stroke=4, sfill=(110, 50, 20, 255))
    T(img, (580, 918), "Biển mây đại ngàn", F(INTER % "Medium", 28), (60, 40, 30, 255))
    # summit marker
    mk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mk)
    md.polygon([(160, 990), (250, 790), (300, 990)], fill=(200, 205, 212, 255))
    md.polygon([(250, 790), (300, 990), (340, 960)], fill=(150, 156, 166, 255))
    md.text((232, 905), "KỲ QUAN SAN", font=F(OSWALD, 20, "Bold"), fill=(40, 40, 40, 255), anchor="mm")
    md.text((232, 930), "3046M", font=F(OSWALD, 20, "Bold"), fill=(40, 40, 40, 255), anchor="mm")
    # backpack, map, compass, bowl
    md.rounded_rectangle((330, 900, 420, 1000), 22, fill=(200, 130, 50, 255))
    md.rounded_rectangle((345, 940, 405, 990), 10, fill=(170, 100, 30, 255))
    md.polygon([(560, 950), (690, 940), (700, 1000), (550, 1000)], fill=(220, 220, 190, 255))
    md.line((570, 970, 620, 960, 660, 985), fill=(90, 160, 90, 255), width=8)
    md.ellipse((710, 950, 760, 1000), fill=(200, 160, 80, 255))
    md.ellipse((717, 957, 753, 993), fill=(250, 250, 240, 255))
    md.line((735, 960, 735, 990), fill=(200, 40, 40, 255), width=3)
    md.chord((780, 860, 960, 980), 0, 180, fill=(250, 250, 250, 255), outline=(120, 120, 120, 255), width=3)
    md.ellipse((780, 900, 960, 940), fill=(170, 110, 60, 255))
    for x in (830, 870, 910):
        md.ellipse((x - 14, 905, x + 14, 925), fill=(200, 70, 50, 255))
    paste_shadowed(img, mk, (0, 0), (4, 8), 6, 0.35)
    # strap
    d = ImageDraw.Draw(img)
    d.rectangle((495, 0, 590, 140), fill=(100, 96, 90, 255))
    d.rectangle((505, 0, 580, 130), fill=(130, 124, 116, 255))
    d.rounded_rectangle((455, 135, 630, 175), 20, fill=(230, 232, 236, 255), outline=(150, 150, 150, 255), width=3)
    fs = F(DANCING, 66, "Bold")
    for txt, y in (("Chinh Phục", 75), ("Kỳ Quan San", 150)):
        T(img, (230, y), txt, fs, (255, 255, 255, 255), stroke=4, sfill=(30, 70, 130, 255))
    T(img, (300, 215), "3046m", F(DANCING, 56, "Bold"), (255, 255, 255, 255), stroke=4, sfill=(30, 70, 130, 255))
    T(img, (840, 50), "Trekking", F(DANCING, 46, "Bold"), (110, 60, 30, 255))
    T(img, (835, 100), "Bạch Mộc Lương Tử", F(DANCING, 36, "Bold"), (110, 60, 30, 255))
    sign(img, (540, 990), (90, 70, 50, 255), 11)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


# ======================================================= holiday frames
def gingham(size, base, line, step=40):
    img = Image.new("RGBA", size, base + (255,))
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x in range(0, size[0], step * 2):
        d.rectangle((x, 0, x + step, size[1]), fill=line + (70,))
    for y in range(0, size[1], step * 2):
        d.rectangle((0, y, size[0], y + step), fill=line + (70,))
    img.alpha_composite(lay)
    return img


def le_val142():
    """14/2: pink gingham, two tilted instant photos, hearts and a red bow."""
    W, H = 1000, 1000
    red = (210, 30, 60, 255)
    img = gingham((W, H), (252, 226, 232), (240, 150, 170), 36)
    sl = [[70, 230, 400, 470], [530, 330, 400, 470]]
    w1 = polaroid_tilt(img, sl[0], -5, seed=1)
    w2 = polaroid_tilt(img, sl[1], 4, seed=2)
    d = ImageDraw.Draw(img)
    rng = random.Random(14)
    for x, y, s in ((120, 880, 3.2), (260, 940, 2.2), (880, 200, 2.6), (950, 110, 1.8), (430, 880, 1.6)):
        d.polygon(heart_poly(x, y, s), fill=red)
    for _ in range(18):
        x, y = rng.uniform(0, W), rng.uniform(180, H)
        if any(sx - 30 < x < sx + sw + 30 and sy - 30 < y < sy + sh + 110 for sx, sy, sw, sh in sl):
            continue
        d.polygon(heart_poly(x, y, rng.uniform(0.6, 1.2)), fill=(255, 255, 255, 230))
    window(img, [w1, w2])
    shadow_text(img, (W / 2, 105), "Happy Valentine's Day", F(VIBES, 104), red, (2, 4), 4, 0.3)
    T(img, (W / 2, 185), "14 · 02 · " + YEAR, F(INTER % "SemiBold", 28), red)
    img.alpha_composite(bow((150, 112), (210, 30, 60), 1), (420, 220))
    T(img, (300, 763), "you", F(DANCING, 44, "Bold"), red)
    T(img, (700, 867), "& me", F(DANCING, 44, "Bold"), red)
    sign(img, (W / 2, 980), (210, 30, 60, 220), 13)
    return "photobooth", (W, H), sl, img


def candy(d, cx, cy, s, deg, col):
    d.polygon(rotated_poly([(-s, 0), (-s * 1.9, -s * 0.7), (-s * 1.9, s * 0.7)], cx, cy, deg), fill=col)
    d.polygon(rotated_poly([(s, 0), (s * 1.9, -s * 0.7), (s * 1.9, s * 0.7)], cx, cy, deg), fill=col)
    d.ellipse((cx - s, cy - s * 0.8, cx + s, cy + s * 0.8), fill=col)
    d.arc((cx - s * 0.6, cy - s * 0.5, cx + s * 0.6, cy + s * 0.5), 200, 320, fill=(255, 255, 255, 220), width=3)


def le_white143():
    """14/3 White Day: snowy-white and baby blue, candies and a satin bow."""
    W, H = 1000, 1100
    navy = (34, 58, 110, 255)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bg = np.zeros((H, W, 3), np.float32)
    t = np.linspace(0, 1, H)[:, None, None]
    bg[:] = np.array([250, 252, 255]) * (1 - t) + np.array([206, 226, 246]) * t
    img = Image.fromarray(bg.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = random.Random(143)
    for _ in range(60):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(2, 6)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 220))
    sl = [[110, 270, 780, 640]]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((90, 250, 910, 930), 40, fill=255)
    drop_shadow(img, m, (0, 10), 16, 0.3)
    white = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    white.putalpha(m)
    img.alpha_composite(white)
    d = ImageDraw.Draw(img)
    cols = [(150, 200, 240, 255), (250, 190, 210, 255), (200, 180, 240, 255), (250, 230, 150, 255)]
    for i, (x, y, deg) in enumerate(((90, 1000, 20), (250, 1040, -15), (760, 1010, 10), (920, 1050, -30), (930, 140, 25), (70, 150, -20))):
        candy(d, x, y, 26, deg, cols[i % 4])
    for _ in range(8):  # marshmallows
        x, y = rng.uniform(380, 640), rng.uniform(990, 1060)
        d.rounded_rectangle((x - 22, y - 18, x + 22, y + 18), 12, fill=(255, 250, 252, 255), outline=(230, 220, 230, 255), width=2)
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in sl])
    a = img.getchannel("A")
    ImageDraw.Draw(a).rounded_rectangle((110, 270, 889, 909), 26, fill=0)
    img.putalpha(a)
    T(img, (W / 2, 105), "White Day", F(PLAYFAIR_IT, 120, "Bold Italic"), navy)
    T(img, (W / 2, 200), "14 · 03  —  ngọt ngào đáp lễ", F(INTER % "Medium", 28), navy)
    img.alpha_composite(bow((180, 135), (120, 170, 220), 2), (410, 870))
    sign(img, (W / 2, 1080), (34, 58, 110, 200), 13)
    return "frame", (W, H), sl, img


def sunburst(size, centre, a, b, n=28):
    img = Image.new("RGBA", size, a + (255,))
    d = ImageDraw.Draw(img)
    cx, cy = centre
    L = 2000
    for k in range(n):
        if k % 2:
            continue
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        d.polygon([(cx, cy), (cx + L * math.cos(a0), cy + L * math.sin(a0)), (cx + L * math.cos(a1), cy + L * math.sin(a1))],
                  fill=b + (255,))
    return img


def dove(d, cx, cy, s, fill):
    d.ellipse((cx - 30 * s, cy - 12 * s, cx + 26 * s, cy + 12 * s), fill=fill)
    d.ellipse((cx + 14 * s, cy - 20 * s, cx + 36 * s, cy + 2 * s), fill=fill)
    d.polygon([(cx + 34 * s, cy - 10 * s), (cx + 46 * s, cy - 6 * s), (cx + 34 * s, cy - 2 * s)], fill=(240, 180, 60, 255))
    d.polygon([(cx - 10 * s, cy - 4 * s), (cx - 40 * s, cy - 56 * s), (cx + 12 * s, cy - 8 * s)], fill=fill)
    d.polygon([(cx - 28 * s, cy), (cx - 56 * s, cy - 14 * s), (cx - 52 * s, cy + 10 * s)], fill=fill)


def le_tn304():
    """30/4: retro poster, red sunburst, gold star and doves."""
    W, H = 1000, 1150
    gold = (252, 208, 70, 255)
    img = sunburst((W, H), (W / 2, 160), (196, 28, 34), (214, 44, 44))
    d = ImageDraw.Draw(img)
    glow(img, star_poly(150, 150, 110), (255, 230, 120, 160), 22)
    d = ImageDraw.Draw(img)
    d.polygon(star_poly(150, 150, 100), fill=gold)
    shadow_text(img, (620, 120), "30 · 4", F(ANTON, 170), gold, (5, 7), 2, 0.5)
    T(img, (W / 2, 250), "MỪNG NGÀY THỐNG NHẤT ĐẤT NƯỚC", F(OSWALD, 46, "Bold"), (255, 244, 220, 255))
    sl = [[90, 310, 820, 640]]
    d.rectangle((70, 290, 930, 970), fill=(250, 240, 214, 255))
    for k, (x, y) in enumerate(((820, 1010), (900, 1060), (120, 1030))):
        dove(d, x, y, 1.1 - k * 0.15, (255, 255, 255, 255))
    T(img, (W / 2, 1020), "Non sông liền một dải", F(PLAYFAIR_IT, 46, "Italic"), (255, 244, 220, 255))
    T(img, (W / 2, 1075), "30 · 04 · " + YEAR, F(INTER % "SemiBold", 24), gold)
    sign(img, (W / 2, 1125), (255, 230, 200, 230), 13)
    window(img, rects(sl))
    return "frame", (W, H), sl, img


def gear(d, cx, cy, r, fill, teeth=10, hole=None):
    pts = []
    for k in range(teeth * 4):
        a = 2 * math.pi * k / (teeth * 4)
        rr = r if (k % 4) in (0, 1) else r * 0.8
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)
    d.ellipse((cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35), fill=hole)


def le_ld15():
    """1/5: blue-and-mustard retro ticket, gears, 'nghỉ lễ là chân ái'."""
    W, H = 1000, 1150
    blue, mustard, cream = (30, 64, 140), (246, 194, 60), (250, 244, 228)
    img = textured((W, H), mustard, 15, 0.06, 2, 1)
    d = ImageDraw.Draw(img)
    gear(d, 900, 110, 90, blue + (255,), 12, mustard + (255,))
    gear(d, 800, 60, 50, (230, 120, 50, 255), 9, mustard + (255,))
    T(img, (70, 110), "1 · 5", F(ANTON, 160), blue + (255,), "lm")
    T(img, (72, 230), "NGÀY QUỐC TẾ LAO ĐỘNG", F(OSWALD, 44, "Bold"), blue + (255,), "lm")
    sl = [[70, 300, 420, 620], [510, 300, 420, 620]]
    for x, y, w, h in sl:
        d.rounded_rectangle((x - 14, y - 14, x + w + 14, y + h + 60), 18, fill=cream + (255,))
        for yy in range(y - 4, y + h + 50, 24):
            d.ellipse((x - 22, yy, x - 10, yy + 12), fill=mustard + (255,))
            d.ellipse((x + w + 10, yy, x + w + 22, yy + 12), fill=mustard + (255,))
    T(img, (280, 950), "CA SÁNG", F(OSWALD, 30, "Bold"), blue + (255,))
    T(img, (720, 950), "CA NGHỈ LỄ", F(OSWALD, 30, "Bold"), blue + (255,))
    d.rectangle((0, 1010, W, H), fill=blue + (255,))
    T(img, (W / 2, 1060), "Lao động là vinh quang, nghỉ lễ là chân ái", F(PLAYFAIR_IT, 38, "Italic"), cream + (255,))
    sign(img, (W / 2, 1120), cream + (230,), 13)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def balloon(d, cx, cy, r, col):
    d.line((cx, cy + r * 1.2, cx + 10, cy + r * 3.2), fill=(120, 120, 120, 255), width=2)
    d.ellipse((cx - r, cy - r * 1.2, cx + r, cy + r * 1.2), fill=col)
    d.polygon([(cx - 8, cy + r * 1.3), (cx + 8, cy + r * 1.3), (cx, cy + r * 1.15)], fill=col)
    d.ellipse((cx - r * 0.55, cy - r * 0.85, cx - r * 0.2, cy - r * 0.35), fill=(255, 255, 255, 140))


def le_tn16():
    """1/6: crayon colours, balloons, a smiling sun and kid doodles; three photos."""
    W, H = 1000, 1250
    img = textured((W, H), (255, 250, 236), 16, 0.04, 2)
    d = ImageDraw.Draw(img)
    cols = [(240, 80, 80, 255), (250, 170, 40, 255), (80, 180, 90, 255), (60, 140, 230, 255), (170, 90, 210, 255)]
    d.ellipse((40, 40, 160, 160), fill=(255, 210, 60, 255))
    for k in range(12):
        a = k * math.pi / 6
        d.line((100 + 72 * math.cos(a), 100 + 72 * math.sin(a), 100 + 100 * math.cos(a), 100 + 100 * math.sin(a)),
               fill=(255, 190, 40, 255), width=6)
    d.arc((72, 85, 128, 135), 20, 160, fill=(120, 70, 20, 255), width=4)
    d.ellipse((80, 80, 90, 92), fill=(120, 70, 20, 255))
    d.ellipse((110, 80, 120, 92), fill=(120, 70, 20, 255))
    for i, (x, y) in enumerate(((870, 90), (930, 150), (810, 160))):
        balloon(d, x, y, 34, cols[(i + 2) % 5])
    f = F(DANCING, 100, "Bold")
    title = "Tết Thiếu Nhi"
    widths = [d.textlength(c, font=f) for c in title]
    x = W / 2 - sum(widths) / 2
    for i, (c, w) in enumerate(zip(title, widths)):
        T(img, (x + w / 2, 120), c, f, cols[i % 5], stroke=3, sfill=(255, 255, 255, 255))
        x += w
    T(img, (W / 2, 205), "1 · 6 — ai rồi cũng từng là em bé", F(INTER % "SemiBold", 28), (80, 80, 80, 255))
    sl = [[70, 260, 420, 420], [510, 260, 420, 420], [70, 720, 860, 420]]
    for i, (sx, sy, sw, sh) in enumerate(sl):
        d.rounded_rectangle((sx - 10, sy - 10, sx + sw + 10, sy + sh + 10), 16, fill=cols[(i * 2) % 5])
    rng = random.Random(16)
    for _ in range(40):
        x, y = rng.uniform(0, W), rng.uniform(240, H)
        if any(sx - 20 < x < sx + sw + 20 and sy - 20 < y < sy + sh + 20 for sx, sy, sw, sh in sl):
            continue
        d.polygon(star_poly(x, y, rng.uniform(8, 14)), fill=rng.choice(cols))
    window(img, rects(sl))
    d = ImageDraw.Draw(img)
    for i, (x, y) in enumerate(((480, 690), (520, 700))):
        d.polygon(star_poly(x, y, 22), fill=cols[i + 1])
    sign(img, (W / 2, 1200), (90, 90, 90, 255), 13)
    return "photobooth", (W, H), sl, img


def star_lantern(img, cx, cy, r, col):
    d = ImageDraw.Draw(img)
    d.line((cx, 0, cx, cy - r), fill=(230, 190, 90, 255), width=2)
    glow(img, star_poly(cx, cy, r * 1.25), (255, 200, 90, 150), r * 0.4)
    d = ImageDraw.Draw(img)
    d.polygon(star_poly(cx, cy, r), fill=col)
    d.polygon(star_poly(cx, cy, r * 0.55), fill=(255, 230, 130, 255))
    for k in range(-2, 3):
        d.line((cx + k * 4, cy + r * 0.45, cx + k * 6, cy + r * 1.4), fill=(240, 200, 80, 255), width=2)


def mooncake(d, cx, cy, r):
    for k in range(16):
        a = 2 * math.pi * k / 16
        d.ellipse((cx + r * math.cos(a) - r * 0.22, cy + r * math.sin(a) * 0.6 - r * 0.18,
                   cx + r * math.cos(a) + r * 0.22, cy + r * math.sin(a) * 0.6 + r * 0.18), fill=(180, 110, 40, 255))
    d.ellipse((cx - r, cy - r * 0.6, cx + r, cy + r * 0.6), fill=(206, 140, 60, 255))
    d.ellipse((cx - r * 0.7, cy - r * 0.42, cx + r * 0.7, cy + r * 0.42), outline=(160, 90, 30, 255), width=3)
    for k in range(4):
        a = k * math.pi / 4
        d.line((cx - r * 0.5 * math.cos(a), cy - r * 0.3 * math.sin(a), cx + r * 0.5 * math.cos(a),
                cy + r * 0.3 * math.sin(a)), fill=(160, 90, 30, 255), width=2)


def le_trungthu():
    """Rằm tháng Tám: photo inside a full moon, star lanterns, golden clouds, mooncakes."""
    W, H = 1000, 1150
    sky = np.zeros((H, W, 3), np.float32)
    t = np.linspace(0, 1, H)[:, None, None]
    sky[:] = np.array([10, 18, 54]) * (1 - t) + np.array([40, 30, 90]) * t
    img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = random.Random(158)
    for _ in range(90):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        d.point((x, y), fill=(255, 255, 230, 200))
    cx, cy, R = 500, 560, 340
    glow(img, (cx - R - 60, cy - R - 60, cx + R + 60, cy + R + 60), (255, 220, 130, 190), 40, "ellipse")
    d = ImageDraw.Draw(img)
    d.ellipse((cx - R - 16, cy - R - 16, cx + R + 16, cy + R + 16), fill=(255, 226, 150, 255))
    sl = [[cx - R, cy - R, 2 * R, 2 * R]]
    circle = [(cx + (R - 1) * math.cos(a), cy + (R - 1) * math.sin(a)) for a in [i * 2 * math.pi / 180 for i in range(180)]]
    for i, (x, r, col) in enumerate(((110, 60, (230, 50, 40, 255)), (880, 50, (250, 150, 40, 255)), (200, 34, (240, 200, 60, 255)), (800, 30, (230, 60, 90, 255)))):
        star_lantern(img, x, (150, 120, 80, 90)[i] + r, r, col)
    d = ImageDraw.Draw(img)
    for x0, y0 in ((40, 900), (760, 930)):  # golden clouds
        for k in range(3):
            d.arc((x0 + k * 60, y0, x0 + k * 60 + 80, y0 + 70), 180, 360, fill=(240, 200, 90, 255), width=6)
        d.line((x0, y0 + 35, x0 + 200, y0 + 35), fill=(240, 200, 90, 255), width=6)
    mooncake(d, 200, 1040, 80)
    mooncake(d, 800, 1050, 70)
    mooncake(d, 500, 1075, 50)
    window(img, [circle])
    shadow_text(img, (W / 2, 90), "Trung Thu", F(VIBES, 130), (255, 222, 140, 255), (0, 4), 8, 0.6)
    T(img, (W / 2, 175), "Rằm tháng Tám · Đoàn viên", F(INTER % "Medium", 28), (255, 236, 190, 255))
    sign(img, (W / 2, 1130), (255, 226, 160, 220), 12)
    return "frame", (W, H), sl, img


def le_kg59():
    """5/9 Khai giảng: notebook paper, taped photo, pencil, ruler and paper plane."""
    W, H = 1000, 1150
    img = textured((W, H), (252, 251, 246), 59, 0.03, 2)
    d = ImageDraw.Draw(img)
    for y in range(60, H, 38):
        d.line((0, y, W, y), fill=(160, 196, 230, 255), width=2)
    d.line((90, 0, 90, H), fill=(230, 110, 110, 255), width=3)
    for y in range(80, H, 150):
        d.ellipse((30, y, 58, y + 28), fill=(220, 220, 214, 255))
    blue = (36, 70, 170, 255)
    T(img, (540, 95), "Chào năm học mới!", F(DANCING, 86, "Bold"), blue)
    T(img, (540, 175), "Ngày khai giảng · 5/9/" + YEAR, F(INTER % "SemiBold", 28), (220, 70, 70, 255))
    sl = [[150, 250, 760, 600]]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(quad(530, 580, 800, 700, -1), fill=255)
    drop_shadow(img, m, (6, 10), 12, 0.4)
    wh = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    wh.putalpha(m)
    img.alpha_composite(wh)
    window(img, rects(sl))
    d = ImageDraw.Draw(img)
    for cx, cy, deg in ((170, 250, -35), (890, 250, 35)):
        tape = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(tape).polygon(quad(cx, cy, 150, 44, deg), fill=(240, 220, 140, 170))
        img.alpha_composite(tape)
    d = ImageDraw.Draw(img)
    # pencil
    pen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pen)
    pd.polygon(rotated_poly([(-220, -18), (160, -18), (160, 18), (-220, 18)], 380, 990, -8), fill=(250, 196, 40, 255))
    pd.polygon(rotated_poly([(-220, -18), (-260, -18), (-260, 18), (-220, 18)], 380, 990, -8), fill=(240, 130, 140, 255))
    pd.polygon(rotated_poly([(160, -18), (215, 0), (160, 18)], 380, 990, -8), fill=(240, 210, 170, 255))
    pd.polygon(rotated_poly([(198, -6), (215, 0), (198, 6)], 380, 990, -8), fill=(50, 50, 50, 255))
    paste_shadowed(img, pen, (0, 0), (4, 8), 5, 0.35)
    ruler = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ruler)
    rd.polygon(rotated_poly([(-180, -30), (180, -30), (180, 30), (-180, 30)], 790, 1060, 6), fill=(180, 220, 240, 220))
    for k in range(-17, 18):
        p = rotated_poly([(k * 10, -30), (k * 10, -30 + (16 if k % 5 == 0 else 8))], 790, 1060, 6)
        rd.line(p, fill=(40, 80, 120, 255), width=2)
    img.alpha_composite(ruler)
    d = ImageDraw.Draw(img)
    d.polygon([(800, 920), (960, 880), (850, 960)], fill=(255, 255, 255, 255), outline=(120, 140, 180, 255))
    d.line((850, 960, 860, 925, 960, 880), fill=(120, 140, 180, 255), width=2)
    sign(img, (300, 1130), (36, 70, 170, 200), 12)
    return "frame", (W, H), sl, img


def arch(x, y, w, h):
    r = w / 2
    pts = [(x + r + r * math.cos(a), y + r - r * math.sin(a)) for a in [i * math.pi / 60 for i in range(61)]]
    return pts + [(x, y + h), (x + w, y + h)]


def le_pn2010():
    """20/10: cream card, two arch windows framed by roses."""
    W, H = 1000, 1150
    wine = (170, 30, 60, 255)
    img = textured((W, H), (252, 240, 232), 2010, 0.04, 2)
    sl = [[90, 290, 390, 600], [520, 290, 390, 600]]
    d = ImageDraw.Draw(img)
    for x, y, w, h in sl:
        d.polygon([(px + (-12 if px < x + w / 2 else 12), py - 12) for px, py in arch(x, y, w, h)[:61]]
                  + [(x - 12, y + h + 12), (x + w + 12, y + h + 12)], fill=(255, 255, 255, 255))
    rng = random.Random(20)
    for cx, cy in ((80, 280), (920, 280), (470, 920), (530, 940), (120, 930), (880, 930)):
        for _ in range(3):
            leaf(img, cx + rng.uniform(-50, 50), cy + rng.uniform(-30, 30), 90, 34, rng.uniform(0, 180), (70, 130, 70))
        for _ in range(3):
            rose(img, cx + rng.uniform(-40, 40), cy + rng.uniform(-30, 30), rng.uniform(30, 44),
                 rng.choice([(210, 50, 80), (240, 130, 160), (200, 40, 60)]), rng.randrange(999))
    window(img, [arch(*s) for s in sl])
    T(img, (W / 2, 110), "Phụ Nữ Việt Nam", F(VIBES, 118), wine)
    T(img, (W / 2, 205), "20 · 10 · " + YEAR, F(INTER % "SemiBold", 30), wine)
    T(img, (W / 2, 1040), "Gửi những bông hoa đẹp nhất", F(PLAYFAIR_IT, 40, "Italic"), wine)
    sign(img, (W / 2, 1110), (170, 30, 60, 220), 13)
    return "photobooth", (W, H), sl, img


def le_gs2412():
    """24/12: a frosty wooden window with four panes, garland and lights."""
    W, H = 1000, 1100
    img = wood((W, H), (120, 72, 40), 2412)
    sl = [[110, 230, 370, 340], [520, 230, 370, 340], [110, 610, 370, 340], [520, 610, 370, 340]]
    d = ImageDraw.Draw(img)
    for x, y, w, h in sl:
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), fill=(80, 46, 24, 255))
    window(img, rects(sl))
    d = ImageDraw.Draw(img)
    rng = random.Random(1224)
    for x, y, w, h in sl:  # snow on the sills
        pts = [(x - 10, y + h + 10)]
        for k in range(0, w + 21, 15):
            pts.append((x - 10 + k, y + h - rng.uniform(6, 20)))
        pts.append((x + w + 10, y + h + 10))
        d.polygon(pts, fill=(250, 252, 255, 255))
        for cx, cy in ((x + 22, y + 22), (x + w - 22, y + 22)):
            snowflake(d, cx, cy, 16, (240, 246, 255, 220), 2)
    for k in range(-2, 52):  # garland
        x = k * 20
        y = 196 + 22 * math.sin(k / 3)
        for j in range(4):
            a = rng.uniform(0, 2 * math.pi)
            d.line((x, y, x + 22 * math.cos(a), y + 22 * math.sin(a)), fill=(40, 110, 60, 255), width=5)
    for k in range(0, 50, 3):
        x = k * 20
        y = 204 + 22 * math.sin(k / 3)
        c = [(255, 80, 80), (255, 220, 90), (120, 200, 255), (140, 230, 120)][k % 4]
        glow(img, (x - 14, y - 14, x + 14, y + 14), c + (200,), 6, "ellipse")
        ImageDraw.Draw(img).ellipse((x - 6, y - 6, x + 6, y + 6), fill=c + (255,))
    shadow_text(img, (W / 2, 62), "Đêm Giáng Sinh", F(VIBES, 120), (255, 246, 226, 255), (0, 4), 6, 0.6)
    T(img, (W / 2, 152), "24 · 12 · 2026", F(INTER % "SemiBold", 28), (255, 220, 140, 255))
    T(img, (W / 2, 1010), "Ấm áp bên nhau", F(PLAYFAIR_IT, 46, "Italic"), (255, 240, 220, 255))
    sign(img, (W / 2, 1070), (255, 230, 200, 220), 13)
    return "photobooth", (W, H), sl, img


def firework(img, cx, cy, r, col, seed):
    rng = random.Random(seed)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(36):
        a = 2 * math.pi * k / 36 + rng.uniform(-0.03, 0.03)
        r0, r1 = r * rng.uniform(0.25, 0.4), r * rng.uniform(0.8, 1.0)
        d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)), fill=col, width=3)
        d.ellipse((cx + r1 * math.cos(a) - 3, cy + r1 * math.sin(a) - 3, cx + r1 * math.cos(a) + 3,
                   cy + r1 * math.sin(a) + 3), fill=col)
    g = lay.filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(g)
    img.alpha_composite(lay)


def le_ny11():
    """1/1: midnight blue, gold fireworks and confetti, 'Happy New Year 2027'."""
    W, H = 1000, 1150
    sky = np.zeros((H, W, 3), np.float32)
    t = np.linspace(0, 1, H)[:, None, None]
    sky[:] = np.array([8, 10, 30]) * (1 - t) + np.array([22, 22, 60]) * t
    img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    for i, (x, y, r, c) in enumerate(((140, 130, 120, (255, 214, 110, 255)), (880, 110, 100, (255, 150, 180, 255)),
                                      (720, 250, 60, (170, 220, 255, 255)), (60, 1050, 90, (255, 214, 110, 255)),
                                      (950, 1020, 80, (255, 214, 110, 255)))):
        firework(img, x, y, r, c, i)
    sl = [[90, 400, 820, 560]]
    d = ImageDraw.Draw(img)
    confetti(d, random.Random(11), (0, 0, W, H), 160,
             [(255, 214, 110, 255), (255, 255, 255, 255), (255, 150, 180, 255), (170, 220, 255, 255)], sl)
    d.rectangle((80, 390, 920, 970), outline=(255, 214, 110, 255), width=4)
    window(img, rects(sl))
    T(img, (W / 2, 150), "Happy New Year", F(VIBES, 120), (255, 236, 190, 255))
    gold_text(img, (W / 2, 300), YEAR, F(PLAYFAIR, 190, "Black"))
    T(img, (W / 2, 1035), "01 · 01 · " + YEAR + " — năm mới rực rỡ", F(INTER % "SemiBold", 30), (255, 226, 160, 255))
    sign(img, (W / 2, 1110), (255, 214, 110, 220), 13)
    return "frame", (W, H), sl, img


_LE2 = [
    ("bday4", "Happy Birthday", ["#5C6672", "#F2F2F0"], le_bday4),
    ("nhagiao", "Nhà giáo Việt Nam", ["#CE7A2A", "#FFFFFF"], le_nhagiao),
    ("mensred", "Quốc tế Nam giới", ["#E83A30", "#EEECEA"], le_mensred),
    ("thayco", "Ngày của thầy cô", ["#345CE8", "#FFFFFF"], le_thayco),
    ("mensgreen", "International Men's Day", ["#3E8272", "#FCECAA"], le_mensgreen),
    ("vanhoa", "Ngày lễ mới nè", ["#060606", "#FFFFFF"], le_vanhoa),
    ("kyquansan", "Kỳ Quan San", ["#286EC8", "#E2561E"], le_kyquansan),
    ("val142", "Valentine 14/2", ["#D21E3C", "#FCE2E8"], le_val142),
    ("white143", "White Day 14/3", ["#223A6E", "#CEE2F6"], le_white143),
    ("tn304", "Thống Nhất 30/4", ["#C41C22", "#FCD046"], le_tn304),
    ("ld15", "Lao Động 1/5", ["#1E408C", "#F6C23C"], le_ld15),
    ("tn16", "Thiếu Nhi 1/6", ["#3C8CE6", "#FAAA28"], le_tn16),
    ("trungthu", "Trung Thu Rằm Tháng Tám", ["#0A1236", "#FFE296"], le_trungthu),
    ("kg59", "Khai Giảng 5/9", ["#2446AA", "#FCFBF6"], le_kg59),
    ("pn2010", "Phụ Nữ Việt Nam 20/10", ["#AA1E3C", "#FCF0E8"], le_pn2010),
    ("gs2412", "Đêm Giáng Sinh 24/12", ["#784828", "#FFF6E2"], le_gs2412),
    ("ny11", "Năm Mới 1/1", ["#080A1E", "#FFD66E"], le_ny11),
]

# every Lễ lạt frame is squared 1:1 so Locket's 1:1 crop never clips it
LE2 = [(n, l, c, to_square(b)) for n, l, c, b in _LE2]
