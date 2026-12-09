"""Draw the Locket Gold welcome image (assets/nawstore-intro.png)."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(size, bold=True):
    try:
        return ImageFont.truetype(F if bold else R, size)
    except OSError:
        return ImageFont.load_default()


def main():
    W, H = 1000, 560
    img = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        img.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in
                     zip((198, 148, 32), (247, 240, 224))))
    img = img.resize((W, H)).convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((W / 2, 95), "Chào mừng đến Locket Gold", font=font(50), fill=(255, 255, 255),
           anchor="mm", stroke_width=3, stroke_fill=(150, 110, 20))
    d.text((W / 2, 165), "của NawStore", font=font(50), fill=(255, 255, 255),
           anchor="mm", stroke_width=3, stroke_fill=(150, 110, 20))
    # gold heart after the text
    tw = d.textlength("của NawStore", font=font(50))
    hx, hy = W / 2 + tw / 2 + 48, 165
    pts = []
    for k in range(60):
        a = k / 60 * 2 * math.pi
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((hx + x * 1.5, hy - y * 1.5))
    d.polygon(pts, fill=(255, 210, 70), outline=(150, 110, 20))
    d.text((W / 2, 270), "Kích hoạt ngày 14/05/2026", font=font(40), fill=(90, 60, 10), anchor="mm")
    d.text((W / 2, 370), "AI Filters · Photobooth · Video 60s", font=font(34, False),
           fill=(70, 50, 15), anchor="mm")
    d.text((W / 2, 470), "NawStore Locket", font=font(30), fill=(120, 85, 20), anchor="mm")
    img.save(ROOT / "assets" / "nawstore-intro.png")
    print("wrote assets/nawstore-intro.png")


if __name__ == "__main__":
    main()
