"""'Hài hước' group: meme-style frames, redrawn as cartoons in code.

No photos of real people or animals, no celebrities, no game brands or characters:
every figure here is a flat cartoon drawn from simple shapes. Every frame carries
the LOCKETGOLDBYNAW signature.
"""
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from naw_noel2 import (ANTON, DANCING, INTER, VIBES, F, drop_shadow, noise, paste_shadowed, sign, text_layer,
                       textured, window)
from naw_le2 import T, glow, rotated_poly, star_poly

GROUP = ("group_hai_huoc", "Rạp xiếc trung ương 🤡")
SKIN = (238, 196, 160, 255)
LINE = (40, 30, 26, 255)


def rects(slots):
    return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in slots]


def ellipse_poly(cx, cy, rx, ry, n=120):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def layer(size):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def wall(size, base, seed, light=True):
    img = textured(size, base, seed, 0.05, 2, 1)
    if light:  # warm sunlight band
        m = Image.new("L", size, 0)
        w, h = size
        ImageDraw.Draw(m).polygon([(-100, h * 0.35), (w * 0.55, -100), (w * 0.85, -100), (-100, h * 0.75)], fill=110)
        lay = Image.new("RGBA", size, (255, 236, 190, 255))
        lay.putalpha(m.filter(ImageFilter.GaussianBlur(40)))
        img.alpha_composite(lay)
    return img


def polaroid(img, outer, slot, paper=(250, 250, 248)):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rectangle(outer, fill=255)
    drop_shadow(img, m, (10, 14), 14, 0.45)
    p = textured(img.size, paper, 77, 0.02)
    p.putalpha(m)
    img.alpha_composite(p)


# ------------------------------------------------------------------ cartoons
def mover(flip=False):
    """Cartoon art handler in a black polo, squatting and holding something up (400x900)."""
    im, d = layer((400, 900))
    jeans, dark, boot, glove = (70, 110, 170, 255), (24, 24, 26, 255), (190, 120, 60, 255), (250, 250, 250, 255)
    d.polygon([(150, 520), (250, 520), (300, 690), (250, 830), (190, 830), (225, 700), (170, 600)], fill=jeans)  # front leg
    d.polygon([(130, 520), (200, 540), (150, 690), (110, 840), (55, 840), (95, 690)], fill=(60, 96, 150, 255))   # back leg
    d.rounded_rectangle((180, 815, 300, 860), 16, fill=boot)
    d.rounded_rectangle((40, 825, 150, 870), 16, fill=boot)
    d.polygon([(110, 300), (260, 270), (280, 540), (120, 560)], fill=dark)  # torso, leaning in
    d.polygon([(240, 300), (330, 230), (360, 255), (270, 345)], fill=dark)  # upper arm up
    d.line((345, 245, 385, 150), fill=SKIN, width=26)
    d.ellipse((365, 110, 405, 160), fill=glove)
    d.line((250, 470, 330, 560), fill=dark, width=34)                     # lower arm down
    d.line((330, 560, 370, 640), fill=SKIN, width=24)
    d.ellipse((350, 625, 395, 675), fill=glove)
    d.ellipse((150, 160, 270, 290), fill=SKIN)                             # head
    d.chord((145, 150, 275, 250), 180, 360, fill=(150, 100, 50, 255))      # hair
    d.ellipse((230, 210, 246, 226), fill=LINE)
    d.line((220, 255, 250, 250), fill=LINE, width=4)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


def monkey(size, face="wink", seed=0):
    """Cartoon monkey head and shoulders (500x500), scaled to size."""
    im, d = layer((500, 500))
    rng = random.Random(seed)
    fur = rng.choice([(150, 110, 70), (170, 130, 80), (130, 100, 60)])
    furc, mask = fur + (255,), (240, 200, 180, 255)
    dark = tuple(int(c * 0.6) for c in fur) + (255,)
    d.ellipse((40, 330, 460, 640), fill=furc)                              # shoulders
    d.ellipse((40, 150, 130, 260), fill=furc)
    d.ellipse((370, 150, 460, 260), fill=furc)
    d.ellipse((62, 175, 110, 235), fill=mask)
    d.ellipse((390, 175, 438, 235), fill=mask)
    d.ellipse((90, 40, 410, 400), fill=furc)                               # head
    d.ellipse((130, 130, 260, 270), fill=mask)                             # eye patches
    d.ellipse((240, 130, 370, 270), fill=mask)
    d.ellipse((160, 210, 340, 380), fill=mask)                             # muzzle
    d.line((150, 125, 240, 140), fill=dark, width=10)
    d.line((260, 140, 350, 125), fill=dark, width=10)
    def eye(cx, cy, open_=True, big=False):
        r = 30 if big else 22
        if open_:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 255), outline=LINE, width=3)
            d.ellipse((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), fill=(70, 40, 20, 255))
            d.ellipse((cx - r * 0.2, cy - r * 0.45, cx + r * 0.05, cy - r * 0.2), fill=(255, 255, 255, 255))
        else:
            d.arc((cx - 24, cy - 14, cx + 24, cy + 18), 200, 340, fill=LINE, width=6)
    if face == "wink":
        eye(195, 200, False); eye(305, 200)
        d.arc((200, 300, 310, 350), 10, 170, fill=LINE, width=6)
    elif face == "shock":
        eye(195, 200, big=True); eye(305, 200, big=True)
        d.ellipse((215, 300, 285, 375), fill=(90, 20, 30, 255))
        d.ellipse((228, 335, 272, 372), fill=(230, 110, 130, 255))
    elif face == "pout":
        eye(195, 205); eye(305, 205)
        d.ellipse((225, 310, 275, 340), fill=(220, 150, 150, 255), outline=LINE, width=3)
    elif face == "tongue":
        eye(195, 200, False); eye(305, 200, False)
        d.chord((195, 285, 305, 355), 0, 180, fill=(90, 20, 30, 255))
        d.rounded_rectangle((225, 320, 275, 420), 24, fill=(240, 120, 150, 255))
        d.line((250, 330, 250, 400), fill=(200, 80, 110, 255), width=3)
    elif face == "laugh":
        eye(195, 200, False); eye(305, 200, False)
        d.chord((185, 270, 315, 380), 0, 180, fill=(90, 20, 30, 255))
        d.rectangle((200, 325, 300, 338), fill=(255, 255, 255, 255))
    d.ellipse((230, 262, 244, 276), fill=LINE)
    d.ellipse((256, 262, 270, 276), fill=LINE)
    return im.resize(size, Image.LANCZOS)


def hand(kind, size, skin=SKIN, sleeve=(240, 90, 30, 255)):
    """Cartoon hand: 'stop' (open palm) or 'point' (index finger), 400x400."""
    im, d = layer((400, 400))
    d.rounded_rectangle((0, 240, 170, 400), 40, fill=sleeve)
    if kind == "stop":
        d.rounded_rectangle((120, 150, 300, 330), 60, fill=skin, outline=LINE, width=5)
        for i, h in enumerate((140, 165, 160, 130)):
            x = 128 + i * 44
            d.rounded_rectangle((x, 200 - h, x + 40, 210), 20, fill=skin, outline=LINE, width=5)
        d.rounded_rectangle((70, 210, 170, 260), 25, fill=skin, outline=LINE, width=5)
    else:
        d.rounded_rectangle((130, 200, 290, 330), 55, fill=skin, outline=LINE, width=5)
        d.rounded_rectangle((250, 215, 390, 260), 22, fill=skin, outline=LINE, width=5)
        d.rounded_rectangle((180, 160, 240, 230), 24, fill=skin, outline=LINE, width=5)
    return im.resize(size, Image.LANCZOS)


# ------------------------------------------------------------------ frames
def vui_khung():
    """'Cỡ này mới chịu': a huge gilded frame carried by two cartoon art handlers."""
    W, H = 1000, 1000
    img = textured((W, H), (52, 92, 160), 901, 0.06, 2, 1)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 760, W, 800), fill=(210, 214, 214, 255))
    d.rectangle((0, 800, W, H), fill=(110, 104, 96, 255))
    sl = [[268, 70, 504, 730]]
    fr, fd = layer((W, H))
    fd.rectangle((210, 15, 830, 860), fill=(190, 140, 40, 255))
    for k, c in enumerate(((230, 180, 70), (250, 214, 110), (210, 160, 50), (240, 196, 90))):
        o = 8 + k * 11
        fd.rectangle((210 + o, 15 + o, 830 - o, 860 - o), outline=c + (255,), width=9)
    rng = random.Random(3)
    for x in range(230, 820, 18):  # beading
        for y in (36, 838):
            fd.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 226, 130, 255))
    for y in range(40, 840, 18):
        for x in (232, 808):
            fd.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 226, 130, 255))
    fd.rectangle((480, 812, 560, 832), fill=(220, 220, 210, 255))
    fd.rectangle((300, 860, 360, 930), fill=(40, 40, 40, 255))
    fd.rectangle((680, 860, 740, 930), fill=(40, 40, 40, 255))
    paste_shadowed(img, fr, (0, 0), (14, 16), 14, 0.5)
    window(img, rects(sl))
    img.alpha_composite(mover(False), (-140, 60))
    img.alpha_composite(mover(True), (760, 110))
    sign(img, (W / 2, 975), (240, 240, 240, 220), 13)
    return "frame", (W, H), sl, img


def vui_cobap():
    """'Cái zì zay trời': face-in-hole cartoon bodybuilder in a gym bandana."""
    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (20, 16, 14, 255))
    for x, y, r, c in ((780, 420, 220, (120, 90, 60)), (250, 600, 180, (70, 50, 40))):
        glow(img, (x - r, y - r, x + r, y + r), c + (200,), 60, "ellipse")
    cx, cy, rx, ry = 540, 330, 150, 175
    body, d = layer((W, H))
    tan, shade, hi = (214, 150, 96, 255), (170, 110, 66, 255), (240, 190, 140, 255)
    d.polygon([(470, 470), (610, 470), (630, 580), (450, 580)], fill=shade)               # neck
    d.polygon([(120, 1000), (150, 640), (330, 560), (750, 560), (930, 640), (960, 1000)], fill=tan)
    for x0 in (150, 760):                                                                  # delts
        d.ellipse((x0 - 40, 560, x0 + 170, 800), fill=tan, outline=shade, width=6)
        d.ellipse((x0 + 10, 590, x0 + 90, 660), fill=hi)
    d.ellipse((290, 620, 545, 820), fill=tan, outline=shade, width=8)                     # pecs
    d.ellipse((535, 620, 790, 820), fill=tan, outline=shade, width=8)
    d.ellipse((340, 650, 430, 700), fill=hi)
    d.ellipse((590, 650, 680, 700), fill=hi)
    d.line((540, 640, 540, 1000), fill=shade, width=8)
    for y in (860, 930):
        d.line((440, y, 640, y), fill=shade, width=6)
    d.polygon([(400, 560), (450, 560), (620, 1000), (560, 1000)], fill=(20, 20, 20, 255))  # tank straps
    d.polygon([(640, 560), (690, 560), (520, 1000), (470, 1000)], fill=(20, 20, 20, 255))
    d.ellipse((cx - rx - 22, cy - ry - 10, cx + rx + 22, cy + ry + 30), fill=tan)         # head outline
    d.chord((cx - rx - 30, cy - ry - 120, cx + rx + 30, cy + 10), 180, 360, fill=(22, 22, 26, 255))  # bandana
    d.polygon([(cx + rx + 10, cy - 60), (cx + rx + 80, cy - 10), (cx + rx + 40, cy + 20)], fill=(22, 22, 26, 255))
    img.alpha_composite(body)
    d = ImageDraw.Draw(img)
    T(img, (cx, cy - ry - 52), "NAW GYM CLUB", F(INTER % "Black", 30), (245, 245, 245, 255))
    sl = [[cx - rx, cy - ry, 2 * rx, 2 * ry]]
    window(img, [ellipse_poly(cx, cy, rx - 1, ry - 1)])
    sign(img, (W / 2, 985), (240, 220, 200, 200), 12)
    return "frame", (W, H), sl, img


def vui_khi1():
    """'Cosplay khỉ đê': polaroid on a sunny wall, two cartoon monkeys pulling faces."""
    W, H = 1000, 1000
    img = wall((W, H), (226, 214, 196), 911)
    sl = [[260, 80, 540, 560]]
    polaroid(img, (222, 40, 838, 780), sl[0])
    window(img, rects(sl))
    paste_shadowed(img, monkey((440, 440), "wink", 1), (150, 600), (6, 10), 10, 0.4)
    paste_shadowed(img, monkey((420, 420), "shock", 2), (540, 640), (6, 10), 10, 0.4)
    d = ImageDraw.Draw(img)
    from naw_le2 import heart_poly
    d.polygon(heart_poly(860, 50, 2.4), fill=(210, 40, 50, 255))
    d.line(heart_poly(220, 690, 2.2) + [heart_poly(220, 690, 2.2)[0]], fill=(210, 40, 50, 255), width=5)
    sign(img, (W / 2, 985), (90, 70, 60, 200), 12)
    return "frame", (W, H), sl, img


def vui_khi2():
    """'Làm tí khỉ nữa đê': polaroid above two cartoon monkeys cheek to cheek."""
    W, H = 1000, 1000
    img = textured((W, H), (150, 140, 130), 921, 0.05, 3, 2)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 120, 200, 700), fill=(60, 60, 64, 255))
    for i, x in enumerate(range(830, 1000, 34)):
        d.rectangle((x, 160, x + 28, 600), fill=[(40, 60, 110, 255), (120, 30, 40, 255), (60, 60, 64, 255)][i % 3])
    img = img.filter(ImageFilter.GaussianBlur(6))
    sl = [[332, 50, 416, 430]]
    polaroid(img, (292, 10, 788, 610), sl[0])
    window(img, rects(sl))
    paste_shadowed(img, monkey((460, 460), "pout", 3), (150, 560), (6, 10), 10, 0.4)
    paste_shadowed(img, monkey((460, 460), "pout", 4), (420, 560), (6, 10), 10, 0.4)
    sign(img, (W / 2, 985), (250, 250, 250, 220), 12)
    return "frame", (W, H), sl, img


def vui_khi3():
    """'Lỡ rồi thì cho chót': two silly cartoon monkeys behind a little polaroid on a desk."""
    W, H = 1000, 1000
    img = textured((W, H), (200, 190, 170), 931, 0.05, 3, 2)
    d = ImageDraw.Draw(img)
    d.rectangle((140, 0, 1000, 470), fill=(60, 90, 70, 255))
    rng = random.Random(9)
    for row in (20, 250):
        x = 160
        while x < 990:
            w = rng.randint(26, 50)
            d.rectangle((x, row + 30, x + w, row + 200), fill=rng.choice([(240, 240, 236, 255), (80, 130, 190, 255),
                                                                          (120, 120, 126, 255), (230, 230, 220, 255)]))
            x += w + 6
    img = img.filter(ImageFilter.GaussianBlur(5))
    paste_shadowed(img, monkey((560, 560), "tongue", 5), (60, 120), (6, 10), 10, 0.4)
    paste_shadowed(img, monkey((560, 560), "laugh", 6), (430, 200), (6, 10), 10, 0.4)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 940, W, H), fill=(200, 150, 90, 255))
    for k in range(5):  # flower behind the ear
        a = k * 2 * math.pi / 5
        d.ellipse((620 + 22 * math.cos(a) - 18, 330 + 22 * math.sin(a) - 18, 620 + 22 * math.cos(a) + 18,
                   330 + 22 * math.sin(a) + 18), fill=(245, 150, 160, 255))
    d.ellipse((608, 318, 632, 342), fill=(250, 220, 120, 255))
    sl = [[318, 595, 372, 380]]
    polaroid(img, (282, 560, 722, 1010), sl[0])
    window(img, rects(sl))
    sign(img, (870, 985), (60, 40, 20, 220), 12)
    return "frame", (W, H), sl, img


def vui_dungsai():
    """'Đúng sai biết liền': two-row reaction meme, cartoon hands on the left, two photos on the right."""
    W, H = 1000, 1000
    yellow = (246, 206, 70)
    img = Image.new("RGBA", (W, H), (14, 14, 14, 255))
    d = ImageDraw.Draw(img)
    for y0 in (0, 505):
        panel = textured((430, 495), yellow, 940 + y0, 0.05, 2, 1)
        img.alpha_composite(panel, (0, y0))
    img.alpha_composite(hand("stop", (330, 330)), (40, 60))
    img.alpha_composite(hand("point", (330, 330)), (40, 580))
    shadow = (120, 60, 0, 255)
    T(img, (215, 420), "THÔI KHỎI", F(ANTON, 64), (230, 60, 20, 255), stroke=3, sfill=(255, 255, 255, 255))
    T(img, (215, 930), "CHUẨN LUÔN", F(ANTON, 64), (30, 140, 60, 255), stroke=3, sfill=(255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    d.line((340, 30, 400, 90), fill=(230, 40, 30, 255), width=14)
    d.line((400, 30, 340, 90), fill=(230, 40, 30, 255), width=14)
    d.line((340, 560, 365, 590, 410, 530), fill=(30, 150, 60, 255), width=14)
    sl = [[440, 0, 560, 495], [440, 505, 560, 495]]
    window(img, rects(sl))
    sign(img, (215, 985), (90, 60, 10, 220), 11)
    return "photobooth", (W, H), sl, img


def blob(cx, cy, rx, ry, seed, amp=0.16, n=200):
    rng = np.random.default_rng(seed)
    k = rng.normal(0, 1, 8)
    ph = rng.uniform(0, 2 * math.pi, 8)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + amp * sum(k[j] * math.sin((j + 2) * a + ph[j]) for j in range(8)) / 3
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return pts


def vui_baki():
    """'Siêu Bá Khí': violet ink-smoke frame with a lens flare and an irregular window."""
    W, H = 1000, 1000
    n1 = np.asarray(noise((W, H), 951, 60, 20), np.float32) / 255
    n2 = np.asarray(noise((W, H), 952, 18, 4), np.float32) / 255
    arr = np.zeros((H, W, 3), np.float32)
    a, b, c = np.array([150, 70, 220]), np.array([240, 130, 180]), np.array([90, 30, 150])
    t = np.clip((n1 - 0.4) * 3, 0, 1)[..., None]
    arr[:] = a * (1 - t) + b * t
    arr = arr * (0.8 + 0.4 * n2[..., None])
    arr = np.where((n2 > 0.62)[..., None], arr * 0.5 + c * 0.5, arr)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    poly = blob(620, 500, 300, 300, 7)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    sl = [[int(min(xs)) - 2, int(min(ys)) - 2, int(max(xs) - min(xs)) + 4, int(max(ys) - min(ys)) + 4]]
    rim = Image.new("L", (W, H), 0)
    ImageDraw.Draw(rim).polygon(blob(620, 500, 330, 330, 7), fill=255)
    lay = Image.new("RGBA", (W, H), (40, 10, 60, 255))
    lay.putalpha(rim.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.8)))
    img.alpha_composite(lay)
    window(img, [poly])
    for x, y, r in ((170, 130, 1.0),):  # lens flare
        glow(img, (x - 120, y - 120, x + 120, y + 120), (255, 240, 255, 160), 40, "ellipse")
        d = ImageDraw.Draw(img)
        for ang in range(0, 180, 45):
            L = 260 if ang % 90 == 0 else 120
            dx, dy = L * math.cos(math.radians(ang)), L * math.sin(math.radians(ang))
            d.line((x - dx, y - dy, x + dx, y + dy), fill=(255, 255, 255, 230), width=4 if ang % 90 == 0 else 2)
        d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(255, 255, 255, 255))
    for txt, y in (("Siêu", 230), ("Bá", 420), ("Khí", 610)):
        T(img, (190, y), txt, F(VIBES, 150), (60, 20, 80, 255), stroke=2, sfill=(230, 190, 250, 160))
    sign(img, (W / 2, 985), (255, 240, 255, 220), 12)
    return "frame", (W, H), sl, img


def chamfer(x, y, w, h, c):
    return [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h),
            (x, y + h - c), (x, y + c)]


def vui_game():
    """'Phai Phai': 4-window battle-royale HUD frame, neon orange, airdrop and sparks (no brands)."""
    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (16, 6, 6, 255))
    for x, y, r, c in ((120, 500, 260, (200, 60, 10)), (900, 380, 240, (220, 90, 20)), (500, 120, 260, (160, 40, 20)),
                       (880, 900, 160, (60, 200, 80))):
        glow(img, (x - r, y - r, x + r, y + r), c + (210,), 70, "ellipse")
    d = ImageDraw.Draw(img)
    rng = random.Random(77)
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(1, 3.5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, rng.randint(140, 220), 60, 255))
    sl = [[135, 175, 360, 300], [555, 175, 360, 300], [135, 545, 360, 300], [555, 545, 360, 300]]
    hud, hd = layer((W, H))
    for x, y, w, h in sl:
        hd.polygon(chamfer(x - 22, y - 22, w + 44, h + 44, 40), fill=(250, 130, 30, 255))
        hd.polygon(chamfer(x - 14, y - 14, w + 28, h + 28, 34), fill=(110, 30, 10, 255))
        hd.polygon(chamfer(x - 7, y - 7, w + 14, h + 14, 28), fill=(255, 190, 80, 255))
    hd.rectangle((505, 140, 545, 880), fill=(250, 130, 30, 255))
    hd.rectangle((100, 505, 950, 525), fill=(250, 130, 30, 255))
    glow(img, (90, 130, 960, 890), (255, 120, 20, 90), 30)
    img.alpha_composite(hud)
    d = ImageDraw.Draw(img)
    d.polygon(star_poly(525, 515, 95, 0.55, 6), fill=(255, 150, 40, 255))   # emblem
    d.polygon([(470, 455), (580, 455), (580, 540), (525, 590), (470, 540)], fill=(40, 16, 10, 255),
              outline=(255, 200, 90, 255))
    T(img, (525, 515), "N", F(ANTON, 80), (255, 190, 60, 255))
    # airdrop: plane, crate and two parachutes
    d.polygon(rotated_poly([(-110, -10), (100, -10), (120, 0), (100, 10), (-110, 10)], 525, 40, -6), fill=(200, 200, 200, 255))
    d.polygon(rotated_poly([(-10, -8), (-50, -60), (-30, -60), (20, -8)], 525, 40, -6), fill=(170, 170, 170, 255))
    d.polygon(rotated_poly([(-10, 8), (-50, 60), (-30, 60), (20, 8)], 525, 40, -6), fill=(170, 170, 170, 255))
    for px in (450, 600):
        d.chord((px - 30, 60, px + 30, 110), 180, 360, fill=(60, 70, 50, 255))
        d.line((px - 28, 85, px, 120, px + 28, 85), fill=(200, 200, 200, 255), width=2)
    d.rounded_rectangle((495, 90, 555, 150), 6, fill=(150, 90, 40, 255), outline=(255, 200, 90, 255), width=4)
    d.line((525, 90, 525, 150), fill=(255, 200, 90, 255), width=3)
    window(img, [chamfer(*s, 22) for s in sl])
    m = text_layer((W, H), (525, 905), "SQUAD UP", F(ANTON, 96))
    drop_shadow(img, m, (4, 6), 4, 0.8)
    gradient = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gradient)
    for y in range(850, 960):
        t = (y - 850) / 110
        gd.line((0, y, W, y), fill=(255, int(240 - 120 * t), int(150 - 130 * t), 255))
    gradient.putalpha(m)
    img.alpha_composite(gradient)
    T(img, (525, 962), "chơi hết mình · thắng hết sức", F(DANCING, 36, "Bold"), (255, 210, 120, 255))
    sign(img, (900, 990), (255, 200, 120, 200), 10)
    return "photobooth", (W, H), sl, img


def vui_baki2():
    """'Bá Khí V2': black canvas, violet flame border, sticker-style 'Siêu Bá Khí' in the corner."""
    W, H = 1000, 1000
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    n1 = np.asarray(noise((W, H), 961, 30, 8), np.float32) / 255
    n2 = np.asarray(noise((W, H), 962, 8, 2), np.float32) / 255
    # flames reach further in at the bottom right, where the lettering sits
    reach = 70 + 90 * n1 + 40 * np.clip((xx + yy - 1200) / 600, 0, 1) * 3
    flame = np.clip((reach - edge) / 40, 0, 1)
    t = np.clip(n2 * 1.4 - 0.2, 0, 1)[..., None]
    col = np.array([120, 40, 220]) * (1 - t) + np.array([250, 140, 250]) * t
    streak = (np.sin((xx * 0.7 + yy * 0.5) / 9 + n1 * 12) > 0.6)[..., None]
    col = np.where(streak, col * 0.45, col)
    arr = np.zeros((H, W, 4), np.float32)
    arr[..., :3] = col
    arr[..., 3] = 255
    img = Image.fromarray(arr.astype(np.uint8))
    fl = Image.fromarray((flame * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    black = Image.new("RGBA", (W, H), (6, 2, 10, 255))
    black.alpha_composite(Image.merge("RGBA", (*img.split()[:3], fl)))
    img = black
    glow(img, (700, 520, 1050, 1050), (220, 120, 255, 150), 50, "ellipse")
    m = Image.new("L", (W, H), 0)
    m.paste(Image.fromarray(((flame < 0.05) * 255).astype(np.uint8)), (0, 0))
    m = m.filter(ImageFilter.MinFilter(9))
    k = Image.new("L", (W, H), 0)
    ImageDraw.Draw(k).ellipse((660, 560, 1100, 1100), fill=255)
    m = ImageChops.subtract(m, k)
    window(img, [])
    img.putalpha(ImageChops.subtract(img.getchannel("A"), m))
    box = m.getbbox()
    fs = F(DANCING, 96, "Bold")
    for txt, y in (("Siêu", 680), ("Bá", 780), ("Khí", 880)):
        T(img, (840, y), txt, fs, (20, 10, 20, 255), stroke=12, sfill=(255, 255, 255, 255))
        T(img, (840, y), txt, fs, (20, 10, 20, 255), stroke=3, sfill=(200, 120, 255, 255))
    sign(img, (W / 2, 990), (240, 210, 255, 220), 11)
    return "frame", (W, H), [[box[0], box[1], box[2] - box[0], box[3] - box[1]]], img


VUI = [
    ("khung", "Cỡ này mới chịu", ["#345CA0", "#E6B446"], vui_khung),
    ("cobap", "Cái zì zay trời", ["#141010", "#D6965F"], vui_cobap),
    ("khi1", "Cosplay khỉ đê", ["#E2D6C4", "#966E46"], vui_khi1),
    ("khi2", "Làm tí khỉ nữa đê", ["#968C82", "#F0C8B4"], vui_khi2),
    ("khi3", "Lỡ rồi thì cho chót", ["#3C5A46", "#F078A0"], vui_khi3),
    ("dungsai", "Đúng sai biết liền", ["#F6CE46", "#E63C14"], vui_dungsai),
    ("baki", "Siêu Bá Khí", ["#9646DC", "#F082B4"], vui_baki),
    ("game", "Phai Phai", ["#100606", "#FA821E"], vui_game),
    ("baki2", "Bá Khí V2", ["#06020A", "#B45AF0"], vui_baki2),
]
