"""'Ngoại lệ': the exclusive Locket Gold by Naw frame.

Only the Locket usernames in ALLOWED can use it; everyone else sees a blurred tile
with a padlock (enforced on the phone by scripts/nawstore-config.js and
scripts/nawstore-ai-client.js). Drawn in code with OFL fonts.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from naw_noel2 import F, PLAYFAIR, VIBES, drop_shadow, gold_fill, gold_text, sign, spaced, text_layer, velvet, window

ALLOWED = ("nawertyz", "hiimi")
GROUP = ("group_ngoai_le", "BST Ngoại lệ 👑")


def crown(d, cx, cy, s, fill):
    pts = [(cx - s, cy + s * 0.55), (cx - s * 1.05, cy - s * 0.45), (cx - s * 0.5, cy + s * 0.05), (cx, cy - s * 0.7),
           (cx + s * 0.5, cy + s * 0.05), (cx + s * 1.05, cy - s * 0.45), (cx + s, cy + s * 0.55)]
    d.polygon(pts, fill=fill)
    d.rectangle((cx - s, cy + s * 0.62, cx + s, cy + s * 0.82), fill=fill)
    for x, y in ((cx - s * 1.05, cy - s * 0.45), (cx, cy - s * 0.7), (cx + s * 1.05, cy - s * 0.45)):
        d.ellipse((x - s * 0.13, y - s * 0.13, x + s * 0.13, y + s * 0.13), fill=fill)


def vip_ngoaile():
    W, H = 1200, 1200
    img = velvet((W, H), (34, 30, 26), (6, 6, 6), 777, (0.35, 0.25))
    rng = random.Random(9)
    d = ImageDraw.Draw(img)
    for _ in range(84):  # gold dust
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 190, 110, rng.randrange(90, 220)))
    sl = [[210, 300, 780, 640]]
    x, y, w, h = sl[0]
    # gold double frame around the photo
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.rectangle((x - 26, y - 26, x + w + 26, y + h + 26), fill=255)
    md.rectangle((x - 14, y - 14, x + w + 14, y + h + 14), fill=0)
    md.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), fill=255)
    md.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), fill=0)
    drop_shadow(img, m, (0, 10), 12, 0.6)
    img.alpha_composite(gold_fill(m, (255, 240, 190), (214, 166, 80), (140, 92, 36)))
    # corner diamonds
    cm = Image.new("L", img.size, 0)
    cd = ImageDraw.Draw(cm)
    for cx, cy in ((x - 20, y - 20), (x + w + 20, y - 20), (x - 20, y + h + 20), (x + w + 20, y + h + 20)):
        cd.polygon([(cx, cy - 24), (cx + 24, cy), (cx, cy + 24), (cx - 24, cy)], fill=255)
    img.alpha_composite(gold_fill(cm))
    # crown + title
    km = Image.new("L", img.size, 0)
    crown(ImageDraw.Draw(km), W / 2, 80, 44, 255)
    img.alpha_composite(gold_fill(km))
    lay = Image.new("L", img.size, 0)
    spaced(ImageDraw.Draw(lay), (W / 2, 150), "LOCKET GOLD BY NAW", F(PLAYFAIR, 26), 255, 10)
    img.alpha_composite(gold_fill(lay))
    gold_text(img, (W / 2, 1030), "Ngoại lệ", F(VIBES, 128))
    d = ImageDraw.Draw(img)
    for sx in (350, 850):
        d.line((sx - 90, 1115, sx + 90, 1115), fill=(200, 156, 80, 255), width=2)
    spaced(d, (W / 2, 1116), "EXCLUSIVE", F(PLAYFAIR, 22), (226, 190, 120, 255), 8)
    sign(img, (W / 2, 1165), (200, 160, 96, 230), 16)
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]])
    return "frame", (W, H), sl, img


# ---------------------------------------------------------------- shared pieces
def black_bg(size, seed):
    img = velvet(size, (34, 30, 26), (6, 6, 6), seed, (0.35, 0.25))
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(int(size[0] * size[1] / 14000)):
        x, y, r = rng.uniform(0, size[0]), rng.uniform(0, size[1]), rng.uniform(1, 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 190, 110, rng.randrange(90, 220)))
    return img


def gold_border(img, box, outer=22, gap=6, inner=5):
    """Double gold rule around a rectangle, with a soft shadow."""
    x0, y0, x1, y1 = box
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    d.rectangle((x0 - outer, y0 - outer, x1 + outer, y1 + outer), fill=255)
    d.rectangle((x0 - outer + inner + 4, y0 - outer + inner + 4, x1 + outer - inner - 4, y1 + outer - inner - 4), fill=0)
    d.rectangle((x0 - gap - inner, y0 - gap - inner, x1 + gap + inner, y1 + gap + inner), fill=255)
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=0)
    drop_shadow(img, m, (0, 8), 10, 0.55)
    img.alpha_composite(gold_fill(m, (255, 240, 190), (214, 166, 80), (140, 92, 36)))


def header(img, y, size=44):
    W = img.size[0]
    ts = 24 if W >= 900 else 17
    km = Image.new("L", img.size, 0)
    crown(ImageDraw.Draw(km), W / 2, y, size, 255)
    img.alpha_composite(gold_fill(km))
    lay = Image.new("L", img.size, 0)
    spaced(ImageDraw.Draw(lay), (W / 2, y + size * 1.6), "LOCKET GOLD BY NAW", F(PLAYFAIR, ts), 255, ts * 0.38)
    img.alpha_composite(gold_fill(lay))


def footer(img, y, title_size=130):
    W = img.size[0]
    gold_text(img, (W / 2, y), "Ngoại lệ", F(VIBES, title_size))
    d = ImageDraw.Draw(img)
    yy = y + title_size * 0.62
    off, half = (250, 90) if W >= 900 else (190, 60)
    for sx in (W / 2 - off, W / 2 + off):
        d.line((sx - half, yy, sx + half, yy), fill=(200, 156, 80, 255), width=2)
    spaced(d, (W / 2, yy), "EXCLUSIVE", F(PLAYFAIR, 20), (226, 190, 120, 255), 8)
    sign(img, (W / 2, yy + 38), (200, 160, 96, 230), 15)


def rects(slots):
    return [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)] for x, y, w, h in slots]


# ---------------------------------------------------------------- more frames
def vip_duo():
    W, H = 1000, 1000
    img = black_bg((W, H), 701)
    header(img, 70)
    sl = [[80, 200, 400, 560], [520, 200, 400, 560]]
    for x, y, w, h in sl:
        gold_border(img, (x, y, x + w, y + h), 16, 5, 4)
    footer(img, 860, 110)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def vip_trio():
    W, H = 1200, 1200
    img = black_bg((W, H), 702)
    header(img, 70)
    sl = [[80, 560, 540, 500], [700, 290, 380, 320], [700, 650, 380, 360]]  # collage (trái lớn)
    for x, y, w, h in sl:
        gold_border(img, (x, y, x + w, y + h), 12, 4, 3)
    footer(img, 1075, 96)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def vip_quad():
    W, H = 1200, 1200
    img = black_bg((W, H), 703)
    header(img, 70)
    sl = [[170, 300, 420, 330], [610, 300, 420, 330], [170, 700, 420, 330], [610, 700, 420, 330]]
    gold_border(img, (150, 280, 1050, 1050), 18, 5, 4)
    d = ImageDraw.Draw(img)
    for x, y, w, h in sl:
        d.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), outline=(214, 166, 80, 255), width=3)
    footer(img, 1088, 78)
    window(img, rects(sl))
    return "photobooth", (W, H), sl, img


def vip_pearl():
    """Ivory satin with an arched window and gold lettering."""
    W, H = 1200, 1200
    img = velvet((W, H), (250, 244, 232), (214, 200, 176), 704, (0.4, 0.3))
    sl = [[270, 290, 660, 610]]
    x, y, w, h = sl[0]
    arch = [(x, y + w / 2)] + [(x + w / 2 - w / 2 * math.cos(t), y + w / 2 - w / 2 * math.sin(t))
                               for t in [i * math.pi / 60 for i in range(61)]] + [(x + w, y + h), (x, y + h)]
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    big = [(px + (px - (x + w / 2)) * 0.05, py - 30 if py < y + w / 2 else py + 30 if py >= y + h else py) for px, py in arch]
    md.polygon([(px + (12 if px > x + w / 2 else -12), py) for px, py in big], fill=255)
    md.polygon(arch, fill=0)
    drop_shadow(img, m, (0, 10), 14, 0.35)
    img.alpha_composite(gold_fill(m, (255, 236, 170), (214, 166, 80), (150, 100, 40)))
    header(img, 62, 38)
    gold_text(img, (W / 2, 1010), "Ngoại lệ", F(VIBES, 116), glow=False)
    sign(img, (W / 2, 1110), (150, 110, 50, 255), 15)
    window(img, [arch])
    return "frame", (W, H), sl, img


def vip_heart():
    """Black satin with a heart-shaped window."""
    W, H = 1200, 1200
    img = black_bg((W, H), 705)
    header(img, 70)
    sl = [[250, 290, 700, 610]]
    x, y, w, h = sl[0]
    cx, top = x + w / 2, y + h * 0.28
    def heart(scale):
        pts = []
        for i in range(120):
            t = i * 2 * math.pi / 120
            hx = 16 * math.sin(t) ** 3
            hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((cx + hx * w / 34 * scale, y + h * 0.40 - hy * h / 34 * scale))
        return pts
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon(heart(1.04), fill=255)
    ImageDraw.Draw(m).polygon(heart(0.97), fill=0)
    drop_shadow(img, m, (0, 8), 10, 0.6)
    img.alpha_composite(gold_fill(m))
    footer(img, 1010, 100)
    window(img, [heart(0.97)])
    return "frame", (W, H), sl, img


VIP = [
    ("ngoaile", "Ngoại lệ", ["#0A0A0A", "#D6A650"], vip_ngoaile),
    ("duo", "Ngoại lệ · Đôi", ["#0A0A0A", "#D6A650"], vip_duo),
    ("trio", "Ngoại lệ · 3 Tấm", ["#0A0A0A", "#D6A650"], vip_trio),
    ("quad", "Ngoại lệ · 4 Tấm", ["#0A0A0A", "#D6A650"], vip_quad),
    ("pearl", "Ngoại lệ · Ngọc Trai", ["#F8F2E6", "#C89A4A"], vip_pearl),
    ("heart", "Ngoại lệ · Trái Tim", ["#0A0A0A", "#D6A650"], vip_heart),
]


def locked_tile(thumb: Image.Image) -> Image.Image:
    """Blurred, darkened copy of a menu tile with a gold padlock in the middle."""
    t = thumb.convert("RGBA")
    w, h = t.size
    out = t.filter(ImageFilter.GaussianBlur(max(6, w // 28)))
    out.alpha_composite(Image.new("RGBA", t.size, (0, 0, 0, 120)))
    s = min(w, h) / 480
    padlock(out, w / 2, h / 2, s)
    ImageDraw.Draw(out).text((w / 2, h / 2 + 140 * s), "Ngoại lệ", font=F(VIBES, 64 * s), fill=(240, 210, 140, 255), anchor="mm")
    return out


def padlock(out, cx, cy, s):
    m = Image.new("L", out.size, 0)
    d = ImageDraw.Draw(m)
    d.arc((cx - 46 * s, cy - 92 * s, cx + 46 * s, cy + 4 * s), 180, 360, fill=255, width=int(16 * s))
    d.line((cx - 46 * s + 8 * s, cy - 44 * s, cx - 46 * s + 8 * s, cy - 6 * s), fill=255, width=int(16 * s))
    d.line((cx + 46 * s - 8 * s, cy - 44 * s, cx + 46 * s - 8 * s, cy - 6 * s), fill=255, width=int(16 * s))
    d.rounded_rectangle((cx - 72 * s, cy - 14 * s, cx + 72 * s, cy + 92 * s), int(16 * s), fill=255)
    drop_shadow(out, m, (0, int(6 * s)), int(8 * s), 0.6)
    out.alpha_composite(gold_fill(m))
    d = ImageDraw.Draw(out)
    d.ellipse((cx - 13 * s, cy + 18 * s, cx + 13 * s, cy + 44 * s), fill=(60, 40, 10, 255))
    d.rectangle((cx - 5 * s, cy + 36 * s, cx + 5 * s, cy + 70 * s), fill=(60, 40, 10, 255))


def locked_card() -> Image.Image:
    """Returned instead of a photo when a non-allowed account uses the frame."""
    W = 1080
    img = velvet((W, W), (34, 30, 26), (6, 6, 6), 778, (0.5, 0.4))
    padlock(img, W / 2, 590, 1.6)
    d = ImageDraw.Draw(img)
    gold_text(img, (W / 2, 220), "Ngoại lệ", F(VIBES, 150))
    d.text((W / 2, 330), "KHUNG ĐỘC QUYỀN", font=F(PLAYFAIR, 40), fill=(226, 190, 120, 255), anchor="mm")
    d.text((W / 2, 860), "Chỉ dành cho thành viên đặc biệt", font=F(PLAYFAIR, 40), fill=(236, 214, 170, 255), anchor="mm")
    d.text((W / 2, 920), "của Locket Gold by Naw", font=F(PLAYFAIR, 40), fill=(236, 214, 170, 255), anchor="mm")
    sign(img, (W / 2, 1020), (200, 160, 96, 230), 20)
    return img.convert("RGB")
