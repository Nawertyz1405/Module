"""Draw the Locket Gold by Naw welcome image (assets/nawstore-intro.png).

Black and gold, drawn entirely in code: no third-party artwork or emoji glyphs.
"""
from pathlib import Path
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_IT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W = H = 1000
GOLD_TOP, GOLD_MID, GOLD_BOT = (255, 236, 170), (226, 180, 80), (150, 104, 30)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def gold_fill(size):
    """Vertical metallic gold gradient."""
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        a, b, u = (GOLD_TOP, GOLD_MID, t / 0.5) if t < 0.5 else (GOLD_MID, GOLD_BOT, (t - 0.5) / 0.5)
        col.putpixel((0, y), tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    return col.resize((w, h))


def gold_text(img, xy, text, fnt, glow=True):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor="mm")
    if glow:
        halo = Image.new("RGB", img.size, (230, 180, 70))
        img.paste(halo, (0, 0), mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 0.45))
    img.paste(gold_fill(img.size), (0, 0), mask)


def sparkle(d, cx, cy, r, fill):
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.22
        a = math.pi / 4 * k - math.pi / 2
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def main():
    img = Image.new("RGB", (W, H), (8, 8, 8))
    # soft radial light behind the wordmark
    light = Image.new("L", (W, H), 0)
    ImageDraw.Draw(light).ellipse((150, 230, 850, 760), fill=110)
    img.paste(Image.new("RGB", (W, H), (60, 44, 16)), (0, 0), light.filter(ImageFilter.GaussianBlur(120)))
    d = ImageDraw.Draw(img)
    rng = random.Random(14052026)
    for _ in range(90):  # gold dust
        x, y, r = rng.uniform(30, W - 30), rng.uniform(30, H - 30), rng.uniform(0.8, 2.4)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(200, 160, 80))
    # double gold frame
    d.rectangle((34, 34, W - 35, H - 35), outline=(214, 170, 76), width=4)
    d.rectangle((50, 50, W - 51, H - 51), outline=(150, 112, 40), width=1)
    for cx, cy in ((34, 34), (W - 35, 34), (34, H - 35), (W - 35, H - 35)):
        d.rectangle((cx - 9, cy - 9, cx + 9, cy + 9), fill=(226, 180, 80))

    # crown-like heart mark
    cx, cy = W / 2, 250
    heart = [(cx + 62 * 16 * math.sin(t) ** 3 / 16,
              cy - 62 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
             for t in [i * 2 * math.pi / 120 for i in range(120)]]
    hm = Image.new("L", (W, H), 0)
    ImageDraw.Draw(hm).polygon(heart, fill=255)
    img.paste(Image.new("RGB", (W, H), (230, 180, 70)), (0, 0), hm.filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.4))
    img.paste(gold_fill((W, H)), (0, 0), hm)

    gold_text(img, (W / 2, 470), "Locket Gold", font(SERIF, 128))
    gold_text(img, (W / 2, 600), "by Naw", font(SERIF, 80))
    d = ImageDraw.Draw(img)
    d.line((300, 690, 700, 690), fill=(190, 148, 60), width=2)
    sparkle(d, W / 2, 690, 14, (255, 230, 150))
    d.text((W / 2, 750), "EST.  14 · 05 · 2026", font=font(SANS, 34), fill=(222, 182, 96), anchor="mm")
    d.text((W / 2, 880), "locketgoldbynaw", font=font(SANS, 30), fill=(160, 128, 64), anchor="mm")
    for x, y, r in ((170, 170, 26), (830, 220, 18), (800, 820, 30), (190, 800, 16)):
        sparkle(d, x, y, r, (255, 226, 140))

    out = ROOT / "assets" / "nawstore-intro.png"
    img.save(out, format="PNG", optimize=True)
    print("wrote", out, img.size)


if __name__ == "__main__":
    main()
