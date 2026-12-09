"""Booth progress cards from the owner's artwork (tools/art/booth_card_base.png = "Đã chụp 1/2").

The 1/2 card is the artwork itself. For the other counts, the count lines are removed
(inpainted) and redrawn in the same cream-gold colour with Inter.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "tools" / "art" / "booth_card_base.png"
OUT = ROOT / "assets" / "booth"
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
SIZE = 1080


def font(weight, size):
    return ImageFont.truetype(INTER % weight, size)


def gold_text(img, xy, text, fnt, top=(255, 240, 190), bottom=(246, 214, 110)):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor="mm")
    glow = mask.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.5))
    img.paste(Image.new("RGB", (w, h), (235, 170, 60)), (0, 0), glow)
    box = mask.getbbox()
    grad = Image.new("RGB", (w, h), top)
    if box:
        gd = ImageDraw.Draw(grad)
        for y in range(box[1], box[3] + 1):
            t = (y - box[1]) / max(1, box[3] - box[1])
            gd.line([(0, y), (w, y)], fill=tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    img.paste(grad, (0, 0), mask)


def clean(base):
    """Remove the three count lines and the footer line (original 1254px coordinates)."""
    a = cv2.cvtColor(np.array(base), cv2.COLOR_RGB2BGR)
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    mask = np.zeros(g.shape, np.uint8)
    for x0, y0, x1, y1 in ((250, 112, 1000, 428), (180, 990, 1080, 1060)):
        sub = (g[y0:y1, x0:x1] > 95).astype(np.uint8) * 255
        mask[y0:y1, x0:x1] = sub
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
    out = cv2.inpaint(a, mask, 9, cv2.INPAINT_TELEA)
    return Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))


def main():
    base = Image.open(BASE).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    blank = clean(base)
    for n in (2, 3, 4):
        for k in range(1, n):
            path = OUT / ("shot_%d_of_%d.jpg" % (k, n))
            if (k, n) == (1, 2):
                img = base.copy()
            else:
                img = blank.copy()
                gold_text(img, (627, 168), "Đã chụp", font("Bold", 96))
                gold_text(img, (627, 288), "%d/%d" % (k, n), font("Bold", 120), (255, 236, 150), (240, 196, 70))
                hint = "Ấn X để chụp tấm cuối" if k == n - 1 else "Ấn X để chụp tấm tiếp theo"
                gold_text(img, (627, 388), hint, font("Medium", 60 if k == n - 1 else 54))
                gold_text(img, (627, 1024), "Giữ nguyên khung, chụp tiếp để ghép đủ %d ảnh" % n, font("SemiBold", 38))
            img.resize((SIZE, SIZE), Image.LANCZOS).save(path, quality=90, optimize=True, progressive=True)
            print(path.relative_to(ROOT), path.stat().st_size)


if __name__ == "__main__":
    main()
