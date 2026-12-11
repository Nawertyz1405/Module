"""Locket Gold by Naw collections: themed Photobooth frames grouped like a magazine menu.

BST Noel, BST Tết Đinh Mùi 2027, Lễ lạt, Đọc To Lên. Everything is drawn in code
(no third-party artwork, brands, characters or real people). Every frame carries the
LOCKETGOLDBYNAW signature. Ids: nws_c_<collection>_<name>.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from naw_noel2 import NOEL2, noel_navy as noel_navy2
from naw_vip import GROUP as VIP_GROUP, VIP
from naw_tet2 import TET2
from naw_le2 import LE2
from naw_vui import GROUP as VUI_GROUP, VUI
from naw_beo import GROUP as BEO_GROUP, BEO
from naw_import import AES, AES_GROUP, REPLACE, VIN, VIN_GROUP

SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SCRIPT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
SIGN = "LOCKETGOLDBYNAW"


def F(path, size):
    try:
        return ImageFont.truetype(path, int(size))
    except OSError:
        return ImageFont.truetype(SANS, int(size))


def grad(size, top, bottom):
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return col.resize((w, h)).convert("RGBA")


def spaced(d, xy, text, fnt, fill, gap, anchor="mm"):
    """Letter-spaced text centred (anchor mm) or right-aligned (rm) on xy."""
    widths = [d.textlength(c, font=fnt) for c in text]
    total = sum(widths) + gap * (len(text) - 1)
    x, y = xy
    x = x - total / 2 if anchor == "mm" else x - total if anchor == "rm" else x
    for c, wd in zip(text, widths):
        d.text((x, y), c, font=fnt, fill=fill, anchor="lm")
        x += wd + gap


def sign(img, xy, fill, size=24, anchor="mm"):
    spaced(ImageDraw.Draw(img), xy, SIGN, F(INTER % "SemiBold", size), fill, size * 0.12, anchor)


def shadow_rect(img, box, radius=6, blur=14, alpha=110, off=(8, 12)):
    m = Image.new("L", img.size, 0)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(m).rounded_rectangle((x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]), radius, fill=alpha)
    img.paste(Image.new("RGBA", img.size, (0, 0, 0, 255)), (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))


def polaroid(img, slot, color=(255, 255, 255), side=18, bottom=70, shadow=True):
    x, y, w, h = slot
    box = (x - side, y - side, x + w + side, y + h + bottom)
    if shadow:
        shadow_rect(img, box, 3)
    ImageDraw.Draw(img).rectangle(box, fill=color + (255,))


def punch(img, slots, radius=0):
    a = img.getchannel("A")
    d = ImageDraw.Draw(a)
    for x, y, w, h in slots:
        d.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius, fill=0)
    img.putalpha(a)


def star(d, cx, cy, r, fill, points=5, inner=0.45, rot=-math.pi / 2):
    pts = []
    for k in range(points * 2):
        rr = r if k % 2 == 0 else r * inner
        a = rot + math.pi * k / points
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def heart(d, cx, cy, s, fill):
    pts = [(cx + s * 16 * math.sin(t) ** 3 / 16,
            cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
           for t in [i * 2 * math.pi / 72 for i in range(72)]]
    d.polygon(pts, fill=fill)


def snowflake(d, cx, cy, r, fill, width=3):
    for k in range(6):
        a = math.pi / 3 * k
        ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line((cx, cy, ex, ey), fill=fill, width=width)
        for t in (0.55,):
            bx, by = cx + r * t * math.cos(a), cy + r * t * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.pi / 4
                d.line((bx, by, bx + r * 0.3 * math.cos(b), by + r * 0.3 * math.sin(b)), fill=fill, width=width)


def blossom(d, cx, cy, r, petal, center):
    for k in range(5):
        a = -math.pi / 2 + 2 * math.pi * k / 5
        px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
        d.ellipse((px - r * 0.5, py - r * 0.5, px + r * 0.5, py + r * 0.5), fill=petal)
    d.ellipse((cx - r * 0.25, cy - r * 0.25, cx + r * 0.25, cy + r * 0.25), fill=center)


def lantern(d, cx, top, s, body=(214, 30, 36, 255), gold=(250, 200, 90, 255)):
    d.line((cx, 0, cx, top), fill=gold, width=3)
    d.rectangle((cx - s * 0.35, top, cx + s * 0.35, top + s * 0.18), fill=gold)
    d.ellipse((cx - s * 0.75, top + s * 0.12, cx + s * 0.75, top + s * 1.35), fill=body)
    for k in (-0.4, 0, 0.4):
        d.arc((cx - s * 0.75 * (1 - abs(k)) - 4, top + s * 0.12, cx + s * 0.75 * (1 - abs(k)) + 4, top + s * 1.35),
              -90, 90 if k >= 0 else 270, fill=(170, 16, 24, 255), width=2)
    d.rectangle((cx - s * 0.35, top + s * 1.3, cx + s * 0.35, top + s * 1.46), fill=gold)
    for i in range(-3, 4):
        d.line((cx + i * s * 0.08, top + s * 1.46, cx + i * s * 0.08, top + s * 1.95), fill=gold, width=2)


def ornament(d, cx, cy, r, body, gold=(240, 200, 90, 255)):
    d.line((cx, cy - r * 2.2, cx, cy - r), fill=gold, width=2)
    d.rectangle((cx - r * 0.3, cy - r * 1.15, cx + r * 0.3, cy - r * 0.85), fill=gold)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=body)
    d.ellipse((cx - r * 0.55, cy - r * 0.6, cx - r * 0.15, cy - r * 0.2), fill=(255, 255, 255, 120))


def wrap(d, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


# ----------------------------------------------------------------- BST Noel
def noel_argyle():
    W, H = 1000, 1000
    slots = [[450, 170, 470, 330], [420, 560, 470, 330]]
    img = Image.new("RGBA", (W, H), (22, 96, 52, 255))
    d = ImageDraw.Draw(img)
    s = 90
    for j in range(-1, H // s + 2):
        for i in range(-1, W // s + 2):
            cx, cy = i * s + (s / 2 if j % 2 else 0), j * s * 0.85
            d.polygon([(cx, cy - s * 0.5), (cx + s * 0.5, cy), (cx, cy + s * 0.5), (cx - s * 0.5, cy)],
                      fill=(18, 84, 44, 255) if (i + j) % 2 else (28, 110, 60, 255))
    spaced(d, (620, 105), "PHOTOBOOTH", F(INTER % "SemiBold", 34), (255, 255, 255, 255), 9)
    polaroid(img, slots[0], bottom=40)
    polaroid(img, slots[1], bottom=40)
    # felt Christmas-tree tag
    tag = Image.new("RGBA", (360, 520), (0, 0, 0, 0))
    td = ImageDraw.Draw(tag)
    tiers = [(180, 30, 110, 150), (180, 120, 150, 260), (180, 230, 175, 400)]
    for cx, ty, hw, by in tiers:
        td.polygon([(cx, ty), (cx + hw, by), (cx - hw, by)], fill=(214, 28, 36, 255))
    td.rectangle((150, 400, 210, 450), fill=(214, 28, 36, 255))
    td.ellipse((168, 36, 192, 60), fill=(120, 14, 18, 255))
    td.text((180, 250), "MERRY", font=F(SANS, 42), fill=(255, 255, 255, 255), anchor="mm")
    td.text((180, 300), "CHRISTMAS", font=F(SANS, 38), fill=(255, 255, 255, 255), anchor="mm")
    for i, line in enumerate(("Chúc một mùa", "Giáng Sinh an lành", "và hạnh phúc!")):
        td.text((180, 345 + i * 24), line, font=F(SANS_REG, 18), fill=(255, 220, 220, 255), anchor="mm")
    tag = tag.rotate(14, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", tag.size, (0, 0, 0, 0))
    sh.putalpha(tag.getchannel("A").point(lambda v: v * 0.4).filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(sh, (-28, 330))
    img.alpha_composite(tag, (-40, 315))
    d = ImageDraw.Draw(img)
    d.line((90, 0, 150, 330), fill=(160, 90, 50, 255), width=6)
    d.ellipse((70, 40, 112, 82), fill=(240, 236, 226, 255))
    sign(img, (W - 40, H - 40), (255, 255, 255, 230), 22, "rm")
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def noel_navy():
    W, H = 1000, 1000
    slots = [[50, 50, 900, 700]]
    img = grad((W, H), (12, 48, 120), (6, 30, 84))
    d = ImageDraw.Draw(img)
    rng = random.Random(25)
    for _ in range(120):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 2.6)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(170, 200, 255, 200))
    d.rectangle((44, 44, 956, 756), outline=(214, 222, 240, 255), width=3)
    fnt = F(SERIF_REG, 70)
    for i, ch in enumerate("MERRY"):
        x = 330 + i * 85
        d.rectangle((x - 38, 790, x + 38, 880), outline=(30, 70, 150, 255), width=2)
        d.text((x, 836), ch, font=fnt, fill=(220, 196, 130, 255), anchor="mm")
    spaced(d, (W / 2, 925), "CHRISTMAS", F(SERIF_REG, 44), (220, 196, 130, 255), 22)
    sign(img, (W / 2, 975), (170, 190, 230, 220), 18)
    punch(img, slots)
    return "frame", (W, H), slots, img


def noel_candy():
    W, H = 1200, 1200
    slots = [[170, 330, 860, 620]]
    img = Image.new("RGBA", (W, H), (250, 246, 240, 255))
    d = ImageDraw.Draw(img)
    for i in range(-H, W + H, 70):
        d.polygon([(i, 0), (i + 35, 0), (i + 35 - H * 0.35, H), (i - H * 0.35, H)], fill=(200, 26, 40, 255))
    d.rounded_rectangle((130, 300, 1070, 990), 30, fill=(255, 255, 255, 255))
    # garland of ornaments
    d.arc((40, -140, 1160, 260), 20, 160, fill=(30, 110, 60, 255), width=14)
    for k, col in enumerate([(214, 30, 40, 255), (240, 190, 60, 255), (30, 120, 70, 255), (60, 110, 200, 255),
                             (214, 30, 40, 255), (240, 190, 60, 255), (30, 120, 70, 255)]):
        a = math.radians(30 + k * 20)
        ornament(d, 600 - 540 * math.cos(a), 70 + 190 * math.sin(a) + 20, 26, col)
    d.rounded_rectangle((350, 1000, 850, 1120), 24, fill=(255, 255, 255, 255))
    d.text((W / 2, 1052), "Merry Christmas", font=F(SCRIPT, 54), fill=(200, 26, 40, 255), anchor="mm")
    sign(img, (W / 2, 1160), (150, 40, 50, 255), 18)
    punch(img, slots, 18)
    return "frame", (W, H), slots, img


def noel_snow():
    W, H = 1200, 1200
    slots = [[80, 275, 540, 430], [660, 460, 430, 360], [160, 740, 410, 330]]  # staggered collage
    img = grad((W, H), (14, 26, 70), (40, 70, 130))
    d = ImageDraw.Draw(img)
    rng = random.Random(7)
    for _ in range(60):
        snowflake(d, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 14), (230, 240, 255, 200), 2)
    d.ellipse((-300, 1070, 1500, 1500), fill=(240, 246, 255, 255))
    d.text((W / 2, 150), "Đêm Tuyết", font=F(SCRIPT, 72), fill=(255, 255, 255, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rounded_rectangle((x - 10, y - 10, x + w + 10, y + h + 10), 14, fill=(255, 255, 255, 255))
    sign(img, (W / 2, H - 55), (60, 90, 150, 255), 20)
    punch(img, slots, 8)
    return "photobooth", (W, H), slots, img


def noel_card():
    W, H = 1000, 1000
    slots = [[90, 190, 400, 310], [510, 190, 400, 310], [90, 520, 400, 310], [510, 520, 400, 310]]
    img = grad((W, H), (150, 14, 24), (96, 6, 14))
    d = ImageDraw.Draw(img)
    spaced(d, (W / 2, 70), "PHOTOBOOTH", F(INTER % "SemiBold", 22), (255, 220, 200, 255), 8)
    d.text((W / 2, 130), "Cùng nhau đón Giáng Sinh", font=F(SCRIPT, 60), fill=(250, 214, 140, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), fill=(255, 255, 255, 255))
    rng = random.Random(3)
    for _ in range(26):
        x, y = rng.uniform(20, W - 20), rng.choice([rng.uniform(850, 980), rng.uniform(10, 40)])
        star(d, x, y, rng.uniform(5, 10), (250, 214, 140, 220), 4, 0.35)
    d.text((W / 2, 900), "an lành  ·  ấm áp  ·  yêu thương", font=F(ITALIC, 34), fill=(255, 226, 200, 255), anchor="mm")
    sign(img, (W / 2, 955), (250, 214, 140, 255), 20)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def noel_kraft():
    W, H = 1200, 1200
    slots = [[160, 310, 880, 350], [160, 740, 880, 350]]
    img = grad((W, H), (196, 150, 104), (176, 128, 84))
    d = ImageDraw.Draw(img)
    rng = random.Random(11)
    for _ in range(3200):
        x, y = rng.randrange(W), rng.randrange(H)
        d.point((x, y), fill=(150, 104, 66, 120))
    for s in slots:
        x, y, w, h = s
        d.rounded_rectangle((x - 22, y - 22, x + w + 22, y + h + 22), 26, fill=(120, 70, 36, 255))
        for k in range(0, w + 40, 26):  # icing dots
            for yy in (y - 11, y + h + 11):
                d.ellipse((x - 10 + k - 5, yy - 5, x - 10 + k + 5, yy + 5), fill=(255, 255, 255, 255))
    d.text((W / 2, 150), "Ginger Christmas", font=F(SCRIPT, 68), fill=(255, 255, 255, 255), anchor="mm")
    for cx in (90, 1110):
        star(d, cx, 150, 26, (255, 255, 255, 255), 5)
    sign(img, (W / 2, H - 50), (255, 255, 255, 230), 22)
    punch(img, slots, 20)
    return "photobooth", (W, H), slots, img


# ------------------------------------------------------- BST Tết Đinh Mùi 2027
def tet_roof():
    W, H = 1000, 1000
    slots = [[300, 330, 620, 460]]
    img = Image.new("RGBA", (W, H), (248, 236, 214, 255))
    d = ImageDraw.Draw(img)
    for row in range(5):  # roof tiles
        y = 40 + row * 34
        for i in range(-1, 22):
            x = i * 52 + (26 if row % 2 else 0)
            d.ellipse((x, y, x + 56, y + 60), fill=(176, 60, 40, 255), outline=(120, 36, 24, 255), width=3)
    d.rectangle((0, 210, W, 236), fill=(120, 36, 24, 255))
    d.text((150, 790), "tết", font=F(SCRIPT, 260), fill=(200, 30, 36, 255), anchor="mm")
    d.text((150, 905), "an khang  ·  thịnh vượng", font=F(ITALIC, 28), fill=(140, 40, 30, 255), anchor="mm")
    d.rounded_rectangle((830, 260, 940, 320), 10, fill=(200, 30, 36, 255))
    d.text((885, 290), "2027", font=F(SANS, 34), fill=(250, 220, 150, 255), anchor="mm")
    d.rectangle((292, 322, 928, 798), outline=(200, 30, 36, 255), width=4)
    sign(img, (W - 40, H - 36), (140, 40, 30, 255), 20, "rm")
    punch(img, slots)
    return "frame", (W, H), slots, img


def tet_lantern():
    W, H = 1200, 1200
    slots = [[150, 340, 440, 640], [620, 340, 440, 640]]
    img = grad((W, H), (196, 20, 30), (140, 10, 20))
    d = ImageDraw.Draw(img)
    for cx, top, s in ((95, 40, 70), (300, 10, 56), (900, 10, 56), (1105, 40, 70)):
        lantern(d, cx, top, s)
    d.text((W / 2, 110), "Chúc Mừng Năm Mới", font=F(SERIF, 40), fill=(255, 226, 150, 255), anchor="mm")
    d.text((W / 2, 230), "Tết Đinh Mùi", font=F(SCRIPT, 96), fill=(255, 214, 110, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 10, y - 10, x + w + 10, y + h + 10), outline=(250, 200, 90, 255), width=6)
    d.text((W / 2, 1050), "vạn sự như ý  ·  2027", font=F(ITALIC, 36), fill=(255, 226, 170, 255), anchor="mm")
    sign(img, (W / 2, 1150), (255, 214, 110, 255), 22)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def tet_2027():
    W, H = 1200, 1200
    slots = [[75, 290, 420, 360], [545, 275, 480, 400], [300, 710, 560, 350]]  # collage (giữa)
    img = Image.new("RGBA", (W, H), (250, 240, 222, 255))
    d = ImageDraw.Draw(img)
    d.text((70, 150), "2027", font=F(SERIF, 120), fill=(200, 30, 36, 255), anchor="lm")
    d.text((W - 70, 125), "HAPPY", font=F(SANS, 30), fill=(200, 30, 36, 255), anchor="rm")
    d.text((W - 70, 165), "NEW YEAR", font=F(SANS, 30), fill=(200, 30, 36, 255), anchor="rm")
    for cx, cy, sx, sy in ((0, H, 1, -1), (W, H, -1, -1)):  # stepped corner motifs
        for k in range(4):
            d.rectangle(sorted((cx, cx + sx * (40 + k * 28)))[:1] + sorted((cy, cy + sy * (140 - k * 28)))[:1] +
                        sorted((cx, cx + sx * (40 + k * 28)))[1:] + sorted((cy, cy + sy * (140 - k * 28)))[1:],
                        outline=(200, 30, 36, 255), width=4)
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), outline=(200, 30, 36, 255), width=5)
    sign(img, (W / 2, H - 50), (200, 30, 36, 255), 22)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def tet_blossom():
    W, H = 1200, 1200
    slots = [[150, 310, 440, 360], [620, 310, 440, 360], [150, 710, 440, 360], [620, 710, 440, 360]]
    img = grad((W, H), (255, 240, 236), (252, 222, 222))
    d = ImageDraw.Draw(img)
    for path in (((0, 120), (180, 80), (330, 140), (470, 60)), ((W, 120), (1020, 80), (870, 140), (730, 60))):
        d.line(path, fill=(110, 60, 40, 255), width=10, joint="curve")
    rng = random.Random(5)
    for x, y in [(60, 115), (160, 70), (260, 110), (360, 130), (460, 70), (1140, 100), (1040, 60), (940, 120),
                 (840, 120), (740, 60), (120, 170), (1080, 170)]:
        blossom(d, x + rng.uniform(-8, 8), y + rng.uniform(-8, 8), rng.uniform(20, 30), (246, 140, 170, 255), (220, 60, 90, 255))
    d.text((W / 2, 225), "Xuân Sum Vầy", font=F(SCRIPT, 62), fill=(200, 40, 70, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rounded_rectangle((x - 10, y - 10, x + w + 10, y + h + 10), 16, fill=(255, 255, 255, 255))
    sign(img, (W / 2, H - 50), (200, 40, 70, 255), 22)
    punch(img, slots, 10)
    return "photobooth", (W, H), slots, img


def tet_lixi():
    W, H = 1200, 1200
    slots = [[190, 340, 820, 610]]
    img = Image.new("RGBA", (W, H), (210, 24, 34, 255))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 0), (W, 0), (W / 2, 260)], fill=(186, 16, 26, 255))
    d.ellipse((W / 2 - 90, 100, W / 2 + 90, 280), fill=(250, 200, 90, 255))
    d.text((W / 2, 192), "LỘC", font=F(SERIF, 54), fill=(190, 20, 30, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 14, y - 14, x + w + 14, y + h + 14), outline=(250, 200, 90, 255), width=6)
    d.text((W / 2, 1030), "Lì Xì May Mắn", font=F(SCRIPT, 64), fill=(255, 220, 140, 255), anchor="mm")
    sign(img, (W / 2, 1130), (255, 220, 140, 255), 22)
    punch(img, slots)
    return "frame", (W, H), slots, img


def tet_firecracker():
    W, H = 1200, 1200
    slots = [[200, 310, 800, 350], [200, 740, 800, 350]]
    img = grad((W, H), (250, 232, 200), (246, 214, 170))
    d = ImageDraw.Draw(img)
    for cx in (80, W - 80):
        d.line((cx, 0, cx, H - 90), fill=(120, 60, 30, 255), width=4)
        for k in range(11):
            y = 70 + k * 100
            d.rounded_rectangle((cx - 26 + (12 if k % 2 else -12), y, cx + 26 + (12 if k % 2 else -12), y + 80), 8, fill=(210, 30, 36, 255))
            d.rectangle((cx - 26 + (12 if k % 2 else -12), y + 34, cx + 26 + (12 if k % 2 else -12), y + 46), fill=(250, 200, 90, 255))
    d.text((W / 2, 150), "Pháo Hồng Đón Tết", font=F(SERIF, 54), fill=(190, 24, 30, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 10, y - 10, x + w + 10, y + h + 10), fill=(255, 255, 255, 255))
    sign(img, (W / 2, H - 50), (190, 24, 30, 255), 22)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


# ------------------------------------------------------------------ Lễ lạt
def le_teacher():
    W, H = 1200, 1200
    slots = [[180, 330, 840, 600]]
    img = Image.new("RGBA", (W, H), (34, 72, 54, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(9)
    for _ in range(1800):
        x, y = rng.randrange(W), rng.randrange(H)
        d.point((x, y), fill=(70, 110, 90, 160))
    d.rectangle((20, 20, W - 21, H - 21), outline=(150, 100, 60, 255), width=22)
    d.text((W / 2, 150), "Tri Ân Thầy Cô", font=F(SCRIPT, 86), fill=(255, 255, 255, 255), anchor="mm")
    d.text((W / 2, 245), "20 · 11", font=F(SANS, 54), fill=(250, 230, 140, 255), anchor="mm")
    d.rectangle((170, 320, 1030, 940), outline=(255, 255, 255, 255), width=4)
    d.text((W / 2, 1020), "một chữ cũng là thầy, nửa chữ cũng là thầy", font=F(ITALIC, 30), fill=(220, 236, 220, 255), anchor="mm")
    sign(img, (W / 2, 1130), (250, 230, 140, 255), 22)
    punch(img, slots)
    return "frame", (W, H), slots, img


def le_women():
    W, H = 1200, 1200
    slots = [[150, 310, 900, 350], [150, 740, 900, 350]]
    img = grad((W, H), (255, 232, 240), (250, 206, 222))
    d = ImageDraw.Draw(img)
    rng = random.Random(4)
    for _ in range(28):
        x, y = rng.uniform(0, W), rng.choice([rng.uniform(0, 240), rng.uniform(1120, H), rng.uniform(0, H)])
        if any(sx - 20 < x < sx + sw + 20 and sy - 20 < y < sy + sh + 20 for sx, sy, sw, sh in slots):
            continue
        blossom(d, x, y, rng.uniform(16, 30), (255, 170, 200, 255), (250, 210, 90, 255))
    d.text((W / 2, 140), "Happy Women's Day", font=F(SCRIPT, 72), fill=(210, 60, 110, 255), anchor="mm")
    d.text((W / 2, 210), "8 · 3  &  20 · 10", font=F(SANS, 30), fill=(210, 60, 110, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rounded_rectangle((x - 10, y - 10, x + w + 10, y + h + 10), 20, fill=(255, 255, 255, 255))
    sign(img, (W / 2, H - 50), (210, 60, 110, 255), 22)
    punch(img, slots, 12)
    return "photobooth", (W, H), slots, img


def le_birthday():
    W, H = 1200, 1200
    slots = [[150, 310, 440, 360], [620, 310, 440, 360], [150, 710, 440, 360], [620, 710, 440, 360]]
    img = Image.new("RGBA", (W, H), (255, 250, 240, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(8)
    cols = [(255, 120, 140, 255), (120, 190, 255, 255), (255, 210, 90, 255), (150, 220, 150, 255), (200, 150, 255, 255)]
    for x in (70, 170, 1030, 1130):
        c = rng.choice(cols)
        d.line((x, 240, x + rng.uniform(-20, 20), 150), fill=(160, 160, 160, 255), width=2)
        d.ellipse((x - 34, 60, x + 34, 150), fill=c)
    for _ in range(80):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        if any(sx - 15 < x < sx + sw + 15 and sy - 15 < y < sy + sh + 15 for sx, sy, sw, sh in slots):
            continue
        d.rectangle((x, y, x + 10, y + 5), fill=rng.choice(cols))
    d.text((W / 2, 140), "HAPPY", font=F(SANS, 60), fill=(40, 40, 40, 255), anchor="mm")
    d.text((W / 2, 215), "Birthday", font=F(SCRIPT, 66), fill=(230, 80, 110, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), fill=(40, 40, 40, 255))
    sign(img, (W / 2, H - 50), (40, 40, 40, 255), 22)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def le_valentine():
    W, H = 1200, 1200
    slots = [[150, 330, 440, 640], [620, 330, 440, 640]]
    img = grad((W, H), (190, 20, 50), (130, 10, 36))
    d = ImageDraw.Draw(img)
    rng = random.Random(14)
    for _ in range(34):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        if any(sx - 20 < x < sx + sw + 20 and sy - 20 < y < sy + sh + 20 for sx, sy, sw, sh in slots):
            continue
        heart(d, x, y, rng.uniform(1.2, 2.6), (255, 180, 200, 200))
    d.text((W / 2, 140), "Be My Valentine", font=F(SCRIPT, 84), fill=(255, 236, 240, 255), anchor="mm")
    d.text((W / 2, 225), "14 · 02", font=F(SANS, 34), fill=(255, 200, 214, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 10, y - 10, x + w + 10, y + h + 10), fill=(255, 255, 255, 255))
    sign(img, (W / 2, H - 50), (255, 220, 230, 255), 24)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


def le_midautumn():
    W, H = 1200, 1200
    slots = [[180, 340, 840, 600]]
    img = grad((W, H), (14, 24, 64), (30, 40, 100))
    d = ImageDraw.Draw(img)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((820, 20, 1140, 340), fill=200)
    img.paste(Image.new("RGBA", (W, H), (255, 220, 120, 255)), (0, 0), glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    d.ellipse((860, 60, 1100, 300), fill=(255, 226, 140, 255))
    star(d, 170, 180, 60, (230, 40, 40, 255), 5, 0.45)  # star lantern
    d.line((170, 0, 170, 120), fill=(250, 200, 90, 255), width=3)
    lantern(d, 350, 30, 46, (250, 140, 40, 255))
    d.text((W / 2 - 40, 290), "Trung Thu Đoàn Viên", font=F(SCRIPT, 56), fill=(255, 226, 150, 255), anchor="mm")
    d.rectangle((170, 330, 1030, 950), outline=(255, 226, 150, 255), width=4)
    sign(img, (W / 2, 1130), (255, 226, 150, 255), 22)
    punch(img, slots)
    return "frame", (W, H), slots, img


def le_graduation():
    W, H = 1200, 1200
    slots = [[90, 275, 470, 380], [640, 275, 470, 380], [90, 710, 1020, 360]]  # collage (2 trên 1 dưới)
    img = Image.new("RGBA", (W, H), (20, 30, 60, 255))
    d = ImageDraw.Draw(img)
    d.polygon([(600, 60), (740, 110), (600, 160), (460, 110)], fill=(250, 210, 90, 255))
    d.rectangle((540, 130, 660, 170), fill=(250, 210, 90, 255))
    d.line((740, 110, 760, 190), fill=(250, 210, 90, 255), width=4)
    d.text((W / 2, 235), "Graduation Day", font=F(SCRIPT, 50), fill=(255, 255, 255, 255), anchor="mm")
    for s in slots:
        x, y, w, h = s
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), outline=(250, 210, 90, 255), width=5)
    sign(img, (W / 2, H - 50), (250, 210, 90, 255), 22)
    punch(img, slots)
    return "photobooth", (W, H), slots, img


# ----------------------------------------------------------------- Đọc To Lên
QUOTES = [
    ("Hôm nay cũng phải thật xinh.", "light"),
    ("Vui là chính, xinh là phụ.", "dark"),
    ("Độc thân nhưng không độc hại.", "light"),
    ("Bình yên là khi có nhau.", "dark"),
    ("Sống chậm lại, thương nhiều hơn.", "light"),
    ("Cười lên, đời vẫn đẹp mà.", "dark"),
    ("Đi đâu cũng được, miễn là cùng nhau.", "light"),
    ("Tuổi trẻ là để trải nghiệm.", "dark"),
    ("Không cần hoàn hảo, chỉ cần là mình.", "light"),
    ("Mỗi ngày một niềm vui nhỏ.", "dark"),
]


def quote(i):
    text, tone = QUOTES[i]

    def build():
        W, H = 1200, 1200
        slots = [[120, 320, 960, 700]]
        bg, fg, sub = ((250, 248, 244), (24, 24, 24), (120, 120, 120)) if tone == "light" else ((14, 14, 14), (245, 245, 245), (150, 150, 150))
        img = Image.new("RGBA", (W, H), bg + (255,))
        d = ImageDraw.Draw(img)
        fnt = F(SERIF_REG, 56)
        lines = wrap(d, text, fnt, 980)
        y0 = 175 - (len(lines) - 1) * 32
        for k, line in enumerate(lines):
            d.text((W / 2, y0 + k * 62), line, font=fnt, fill=fg + (255,), anchor="mm")
        d.text((W / 2, 1150), "Đọc To Lên  ·  " + SIGN, font=F(INTER % "SemiBold", 22), fill=sub + (255,), anchor="mm")
        punch(img, slots)
        return "frame", (W, H), slots, img
    return build


COLLECTIONS = [
    (VIP_GROUP[0], VIP_GROUP[1], "vip", VIP),
    ("group_bst_noel", "BST Noel 🎄", "noel", NOEL2 + [
        ("argyle", "Thẻ Thông Noel", ["#165E34", "#D61C24"], noel_argyle),
        ("navy", "Đêm Xanh Giáng Sinh", ["#0E3E86", "#E8D08C"], noel_navy2),
        ("candy", "Kẹo Gậy Sọc Đỏ", ["#C81A28", "#F5F0E8"], noel_candy),
        ("snow", "Đêm Tuyết", ["#0E1A46", "#E6F0FF"], noel_snow),
        ("card", "Cùng Đón Giáng Sinh", ["#960E18", "#FAD68C"], noel_card),
        ("kraft", "Bánh Gừng Kraft", ["#784624", "#C49668"], noel_kraft),
    ]),
    ("group_bst_tet", "BST Tết Đinh Mùi 🐐", "tet", TET2 + [
        ("roof", "Tết Mái Ngói", ["#B03C28", "#F8ECD6"], tet_roof),
        ("lantern", "Đèn Lồng Đỏ", ["#C4141E", "#FFD66E"], tet_lantern),
        ("2027", "Đón Xuân 2027", ["#C81E24", "#FAF0DE"], tet_2027),
        ("blossom", "Xuân Sum Vầy", ["#C82846", "#F68CAA"], tet_blossom),
        ("lixi", "Lì Xì May Mắn", ["#D21822", "#FAC85A"], tet_lixi),
        ("firecracker", "Pháo Hồng Đón Tết", ["#BE181E", "#FAE8C8"], tet_firecracker),
    ]),
    ("group_le_lat", "Lễ lạt đồ đó 🎉", "le", LE2 + [
        ("teacher", "Tri Ân Thầy Cô 20/11", ["#224836", "#FAE68C"], le_teacher),
        ("women", "Ngày Của Nàng 8/3", ["#D23C6E", "#FFAAC8"], le_women),
        ("birthday", "Happy Birthday", ["#282828", "#E6506E"], le_birthday),
        ("valentine", "Be My Valentine", ["#BE1432", "#FFDCE6"], le_valentine),
        ("midautumn", "Trung Thu Đoàn Viên", ["#0E1840", "#FFE28C"], le_midautumn),
        ("graduation", "Ngày Tốt Nghiệp", ["#141E3C", "#FAD25A"], le_graduation),
    ]),
    (VUI_GROUP[0], VUI_GROUP[1], "vui", VUI),
    (BEO_GROUP[0], BEO_GROUP[1], "beo", BEO),
    (AES_GROUP[0], AES_GROUP[1], "aes", AES),
    (VIN_GROUP[0], VIN_GROUP[1], "vin", VIN),
    ("group_doc_to_len", "Đọc To Lên 🔊", "quote", [
        (str(i + 1), "Đọc To Lên", ["#181818", "#F5F5F5"] if QUOTES[i][1] == "dark" else ["#FAF8F4", "#181818"], quote(i))
        for i in range(len(QUOTES))
    ]),
]

# the owner's original artwork replaces the redrawn version, keeping its id
COLLECTIONS = [
    (_g, _t, _k, [(n, l, c, REPLACE.get(_k, {}).get(n, b)) for n, l, c, b in _items])
    for _g, _t, _k, _items in COLLECTIONS
]
assert all(n in {i[0] for g in COLLECTIONS if g[2] == k for i in g[3]} for k, d in REPLACE.items() for n in d)

DESIGNS = {}
GROUPS = []
for _gid, _title, _key, _items in COLLECTIONS:
    _ids = []
    for _name, _label, _colors, _build in _items:
        _fid = f"nws_c_{_key}_{_name}"
        DESIGNS[_fid] = (_label, _colors, "photo.on.rectangle", _build)
        _ids.append(_fid)
    GROUPS.append((_gid, _title, _ids))
