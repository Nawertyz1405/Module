"""Brand styles for the "Locket Gold by Naw" welcome image and Photobooth progress cards.

Each style draws a 1080x1080 background and gives the text colours. Everything is
drawn in code (gradients, stars, bokeh, hearts, film strips): no third-party art.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 1080
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SERIF_IT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def vgrad(top, bottom, size=(S, S)):
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return col.resize((w, h))


def metallic(stops, size=(S, S)):
    w, h = size
    col = Image.new("RGB", (1, h))
    n = len(stops) - 1
    for y in range(h):
        t = y / max(1, h - 1) * n
        i = min(int(t), n - 1)
        u = t - i
        a, b = stops[i], stops[i + 1]
        col.putpixel((0, y), tuple(round(a[c] + (b[c] - a[c]) * u) for c in range(3)))
    return col.resize((w, h))


def glow_blob(img, box, color, blur, alpha):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=alpha)
    img.paste(Image.new("RGB", img.size, color), (0, 0), m.filter(ImageFilter.GaussianBlur(blur)))


def stars(d, rng, n, color=(255, 255, 255), rmax=1.8):
    for _ in range(n):
        x, y, r = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(0.6, rmax)
        v = rng.randint(140, 255)
        c = tuple(min(255, int(ch * v / 255)) for ch in color)
        d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def sparkle(d, cx, cy, r, fill):
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.22
        a = math.pi / 4 * k - math.pi / 2
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def heart(d, cx, cy, s, fill):
    pts = [(cx + s * 16 * math.sin(t) ** 3 / 16,
            cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
           for t in [i * 2 * math.pi / 60 for i in range(60)]]
    d.polygon(pts, fill=fill)


# ---------------------------------------------------------------- backgrounds
def bg_night(rng):
    img = Image.new("RGB", (S, S), (6, 10, 26))
    glow_blob(img, (-200, -260, 700, 560), (34, 52, 110), 180, 120)
    glow_blob(img, (500, 520, 1400, 1360), (34, 52, 110), 180, 110)
    d = ImageDraw.Draw(img)
    stars(d, rng, 260)
    flare = Image.new("L", (S, S), 0)
    fd = ImageDraw.Draw(flare)
    for cx, cy in ((40, 300), (S - 30, 880)):
        fd.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=255)
        fd.polygon([(cx - 260, cy - 60), (cx + 260, cy + 60), (cx + 260, cy + 70), (cx - 260, cy - 50)], fill=200)
        for k in range(3):
            rr = 120 + 70 * k
            fd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=60, width=3)
    img.paste(Image.new("RGB", (S, S), (235, 240, 255)), (0, 0), flare.filter(ImageFilter.GaussianBlur(10)))
    return img


def bg_luxe(rng):
    img = Image.new("RGB", (S, S), (8, 8, 8))
    glow_blob(img, (140, 260, 940, 820), (70, 50, 18), 140, 130)
    d = ImageDraw.Draw(img)
    for _ in range(120):
        x, y, r = rng.uniform(30, S - 30), rng.uniform(30, S - 30), rng.uniform(0.8, 2.6)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(200, 160, 80))
    d.rectangle((36, 36, S - 37, S - 37), outline=(214, 170, 76), width=5)
    d.rectangle((54, 54, S - 55, S - 55), outline=(150, 112, 40), width=2)
    for cx, cy in ((36, 36), (S - 37, 36), (36, S - 37), (S - 37, S - 37)):
        d.polygon([(cx, cy - 16), (cx + 16, cy), (cx, cy + 16), (cx - 16, cy)], fill=(232, 190, 92))
    return img


def bg_pastel(rng):
    img = vgrad((255, 214, 232), (214, 226, 255))
    glow_blob(img, (-150, 600, 520, 1250), (255, 255, 255), 120, 160)
    glow_blob(img, (620, -200, 1300, 420), (255, 240, 250), 120, 160)
    d = ImageDraw.Draw(img)
    for _ in range(26):
        x, y, s = rng.uniform(40, S - 40), rng.uniform(40, S - 40), rng.uniform(1.2, 3.4)
        if 250 < y < 830 and 120 < x < 960:
            continue
        heart(d, x, y, s * 3.2, rng.choice([(255, 150, 190), (255, 186, 210), (200, 180, 255), (255, 255, 255)]))
    for _ in range(18):
        x, y = rng.uniform(40, S - 40), rng.uniform(40, S - 40)
        if 250 < y < 830 and 120 < x < 960:
            continue
        sparkle(d, x, y, rng.uniform(10, 22), (255, 255, 255))
    # gingham ribbon band at the bottom
    for i in range(0, S, 40):
        d.rectangle((i, S - 70, i + 20, S), fill=(255, 190, 214))
    d.rectangle((0, S - 70, S, S - 66), fill=(255, 255, 255))
    return img


def bg_galaxy(rng):
    img = Image.new("RGB", (S, S), (14, 4, 30))
    for box, col in (((-300, -200, 700, 700), (120, 30, 160)), ((400, 300, 1400, 1300), (30, 60, 170)),
                     ((200, 500, 900, 1200), (200, 40, 130))):
        glow_blob(img, box, col, 200, 150)
    d = ImageDraw.Draw(img)
    stars(d, rng, 380, (255, 240, 255), 2.2)
    for _ in range(14):
        sparkle(d, rng.uniform(40, S - 40), rng.uniform(40, S - 40), rng.uniform(8, 20), (255, 235, 255))
    # planet ring
    ring = Image.new("L", (S, S), 0)
    rd = ImageDraw.Draw(ring)
    rd.ellipse((800, 60, 1000, 260), fill=255)
    img.paste(vgrad((255, 170, 220), (130, 80, 220)), (0, 0), ring.filter(ImageFilter.GaussianBlur(1)))
    d = ImageDraw.Draw(img)
    d.arc((740, 130, 1060, 190), 160, 380, fill=(255, 220, 245), width=5)
    return img


def bg_film(rng):
    img = vgrad((244, 232, 210), (226, 208, 178))
    d = ImageDraw.Draw(img)
    for _ in range(5000):  # paper grain
        x, y = rng.randrange(S), rng.randrange(S)
        v = rng.randint(-18, 10)
        r, g, b = img.getpixel((x, y))
        d.point((x, y), fill=(max(0, r + v), max(0, g + v), max(0, b + v)))
    for y0 in (0, S - 120):  # film strips top and bottom
        d.rectangle((0, y0, S, y0 + 120), fill=(28, 24, 22))
        for x in range(18, S, 62):
            d.rounded_rectangle((x, y0 + 16, x + 34, y0 + 40), 5, fill=(244, 232, 210))
            d.rounded_rectangle((x, y0 + 80, x + 34, y0 + 104), 5, fill=(244, 232, 210))
    d.text((S - 40, 140), "NAW 400", font=font(SANS, 26), fill=(190, 80, 50), anchor="ra")
    d.text((40, S - 160), "35mm  ·  ★", font=font(SANS, 26), fill=(190, 80, 50), anchor="la")
    return img


def bg_gold(rng):
    """Black satin with glowing gold ribbons, sparkles and bokeh (matches the welcome art)."""
    img = Image.new("RGB", (S, S), (6, 5, 4))
    # satin folds: broad soft diagonal sheens
    sheen = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(sheen)
    for k in range(-3, 6):
        off = k * 210
        pts = [(x, 0.55 * x + off + 70 * math.sin(x / 170.0 + k)) for x in range(-40, S + 41, 20)]
        sd.line(pts, fill=46 + 10 * (k % 3), width=120)
    img.paste(Image.new("RGB", (S, S), (58, 44, 26)), (0, 0), sheen.filter(ImageFilter.GaussianBlur(60)))
    # gold ribbons (thin bright line + wide glow), top-left and bottom-right
    for base, amp, phase, y0 in ((-0.42, 90, 0.0, 260), (-0.38, 70, 1.7, 180), (-0.40, 80, 3.1, 1060), (-0.36, 60, 4.2, 1150)):
        pts = [(x, y0 + base * x + amp * math.sin(x / 210.0 + phase)) for x in range(-60, S + 61, 6)]
        glow = Image.new("L", (S, S), 0)
        ImageDraw.Draw(glow).line(pts, fill=200, width=26)
        img.paste(Image.new("RGB", (S, S), (210, 150, 40)), (0, 0), glow.filter(ImageFilter.GaussianBlur(22)))
        line = Image.new("L", (S, S), 0)
        ImageDraw.Draw(line).line(pts, fill=255, width=4)
        img.paste(Image.new("RGB", (S, S), (255, 226, 140)), (0, 0), line.filter(ImageFilter.GaussianBlur(1)))
    # golden oval ring behind the wordmark
    ring = Image.new("L", (S, S), 0)
    ImageDraw.Draw(ring).ellipse((70, 520, S - 70, 860), outline=255, width=3)
    img.paste(Image.new("RGB", (S, S), (230, 180, 70)), (0, 0), ring.filter(ImageFilter.GaussianBlur(6)))
    img.paste(Image.new("RGB", (S, S), (255, 224, 140)), (0, 0), ring)
    # bokeh and sparkles
    bok = Image.new("L", (S, S), 0)
    bd = ImageDraw.Draw(bok)
    for _ in range(26):
        x, y, r = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(4, 16)
        bd.ellipse((x - r, y - r, x + r, y + r), fill=rng.randint(60, 140))
    img.paste(Image.new("RGB", (S, S), (240, 190, 90)), (0, 0), bok.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(img)
    for _ in range(70):
        x, y, r = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(0.7, 2.0)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 220, 140))
    for cx, cy, r in ((170, 560, 34), (930, 520, 42), (880, 880, 24), (220, 860, 22), (840, 180, 20)):
        glowd = Image.new("L", (S, S), 0)
        ImageDraw.Draw(glowd).ellipse((cx - r, cy - r, cx + r, cy + r), fill=170)
        img.paste(Image.new("RGB", (S, S), (255, 210, 110)), (0, 0), glowd.filter(ImageFilter.GaussianBlur(r)))
        sparkle(ImageDraw.Draw(img), cx, cy, r, (255, 240, 190))
    return img


STYLES = {
    "gold": ("Lụa đen vàng", bg_gold, (255, 226, 150), (220, 190, 120),
             [(255, 246, 200), (246, 200, 90), (196, 132, 30)], (250, 214, 120), (246, 200, 90), (150, 120, 60), (240, 170, 50)),
    # name: (label, background, main text, hint text, wordmark metal stops, byline, dot on, dot off, glow)
    "night": ("Trời sao", bg_night, (240, 244, 255), (170, 180, 210),
              [(255, 236, 170), (226, 180, 80), (150, 104, 30)], (232, 222, 200), (226, 186, 92), (200, 205, 225), (230, 180, 70)),
    "luxe": ("Đen vàng", bg_luxe, (246, 230, 190), (190, 160, 110),
             [(255, 240, 190), (230, 186, 90), (160, 110, 36)], (236, 214, 160), (226, 186, 92), (120, 100, 70), (230, 180, 70)),
    "pastel": ("Hồng pastel", bg_pastel, (120, 60, 110), (150, 100, 140),
               [(255, 140, 190), (220, 90, 160), (170, 90, 220)], (150, 80, 160), (240, 110, 170), (200, 160, 200), (255, 255, 255)),
    "galaxy": ("Thiên hà tím", bg_galaxy, (255, 240, 255), (220, 190, 240),
               [(255, 255, 255), (255, 190, 240), (190, 150, 255)], (255, 220, 250), (255, 170, 230), (200, 170, 230), (255, 120, 220)),
    "film": ("Film retro", bg_film, (60, 40, 30), (110, 80, 60),
             [(200, 70, 40), (170, 50, 30), (120, 36, 24)], (90, 60, 40), (190, 80, 50), (170, 140, 110), (255, 240, 220)),
}


def wordmark(img, cy, stops, glow, size=150):
    fnt = font(SERIF_IT, size)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text((S / 2, cy), "Locket Gold", font=fnt, fill=255, anchor="mm")
    img.paste(Image.new("RGB", img.size, glow), (0, 0), mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 0.45))
    img.paste(metallic(stops), (0, 0), mask)


def centered(d, y, text, fnt, fill):
    d.text((S / 2, y), text, font=fnt, fill=fill, anchor="mm")


def card(style, k, n, seed=0):
    """Progress card: 'Đã chụp K/N - ấn X ...' with the Locket Gold by Naw wordmark."""
    _, bg, main, hint, stops, byline, on, off, glow = STYLES[style]
    img = bg(random.Random(1405 + seed))
    d = ImageDraw.Draw(img)
    centered(d, 250, "Đã chụp", font(SANS, 84), main)
    centered(d, 360, "%d/%d" % (k, n), font(SANS, 110), main)
    centered(d, 470, "Ấn X để chụp tấm cuối" if k == n - 1 else "Ấn X để chụp tấm tiếp theo", font(SANS_REG, 54), main)
    wordmark(img, 640, stops, glow)
    d = ImageDraw.Draw(img)
    centered(d, 760, "by Naw", font(SERIF_IT, 64), byline)
    gap, r = 44, 11
    x0 = S / 2 - gap * (n - 1) / 2
    for i in range(n):
        x = x0 + gap * i
        if i < k:
            d.ellipse((x - r, 870 - r, x + r, 870 + r), fill=on)
        else:
            d.ellipse((x - r, 870 - r, x + r, 870 + r), outline=off, width=3)
    centered(d, 930, "Giữ nguyên khung, chụp tiếp để ghép đủ %d ảnh" % n, font(SANS_REG, 30), hint)
    return img


def welcome(style, seed=0):
    """Welcome popup image: big wordmark, 'by Naw', short line."""
    _, bg, main, hint, stops, byline, on, off, glow = STYLES[style]
    img = bg(random.Random(2605 + seed))
    d = ImageDraw.Draw(img)
    centered(d, 330, "WELCOME", font(SANS, 54), main)
    wordmark(img, 500, stops, glow, 170)
    d = ImageDraw.Draw(img)
    centered(d, 640, "by Naw", font(SERIF_IT, 84), byline)
    sparkle(d, 900, 420, 40, on)
    sparkle(d, 180, 600, 28, on)
    centered(d, 790, "60s video  ·  Âm thanh  ·  Photobooth  ·  AI", font(SANS_REG, 34), hint)
    return img
