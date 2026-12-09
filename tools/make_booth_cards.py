"""Draw the multi-shot Photobooth progress cards (assets/booth/shot_K_of_N.png).

When a frame has N photo slots, shots 1..N-1 return one of these cards instead of a
finished frame: "Đã chụp K/N - ấn X để chụp tấm tiếp theo". The last shot composes
all N photos into the frame. Drawn entirely in code (night sky, sparkles, wordmark).
"""
from pathlib import Path
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from make_intro import SANS, font, gold_text, sparkle

SERIF_IT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "booth"
S = 1080
SANS_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def background(seed):
    img = Image.new("RGB", (S, S), (6, 10, 26))
    glow = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-200, -260, 700, 560), fill=120)
    gd.ellipse((500, 520, 1400, 1360), fill=110)
    img.paste(Image.new("RGB", (S, S), (34, 52, 110)), (0, 0), glow.filter(ImageFilter.GaussianBlur(180)))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for _ in range(260):
        x, y, r = rng.uniform(0, S), rng.uniform(0, S), rng.choice((0.7, 1.0, 1.3, 1.8))
        v = rng.randint(150, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(v, v, min(255, v + 20)))
    # lens flares in two corners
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


def centered(d, y, text, fnt, fill):
    d.text((S / 2, y), text, font=fnt, fill=fill, anchor="mm")


def card(k, n):
    img = background(1405 + 10 * n + k)
    d = ImageDraw.Draw(img)
    white = (240, 244, 255)
    centered(d, 250, "Đã chụp", font(SANS, 84), white)
    centered(d, 360, "%d/%d" % (k, n), font(SANS, 110), white)
    hint = "Ấn X để chụp tấm cuối" if k == n - 1 else "Ấn X để chụp tấm tiếp theo"
    centered(d, 470, hint, font(SANS_REG, 54), white)
    gold_text(img, (S / 2, 640), "Locket Gold", font(SERIF_IT, 150))
    d = ImageDraw.Draw(img)
    centered(d, 760, "by Naw", font(SERIF_IT, 64), (232, 222, 200))
    sparkle(d, 880, 560, 46, (245, 245, 255))
    sparkle(d, 200, 730, 34, (245, 245, 255))
    # progress dots
    gap, r = 44, 11
    x0 = S / 2 - gap * (n - 1) / 2
    for i in range(n):
        x = x0 + gap * i
        if i < k:
            d.ellipse((x - r, 880 - r, x + r, 880 + r), fill=(226, 186, 92))
        else:
            d.ellipse((x - r, 880 - r, x + r, 880 + r), outline=(200, 205, 225), width=3)
    centered(d, 950, "Giữ nguyên khung, chụp tiếp để ghép đủ %d ảnh" % n, font(SANS_REG, 30), (170, 180, 210))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for n in (2, 3, 4):
        for k in range(1, n):
            path = OUT / ("shot_%d_of_%d.png" % (k, n))
            card(k, n).save(path, optimize=True)
            print(path.relative_to(ROOT), path.stat().st_size)


if __name__ == "__main__":
    main()
