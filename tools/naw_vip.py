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
GROUP = ("group_ngoai_le", "Ngoại lệ 👑")


def crown(d, cx, cy, s, fill):
    pts = [(cx - s, cy + s * 0.55), (cx - s * 1.05, cy - s * 0.45), (cx - s * 0.5, cy + s * 0.05), (cx, cy - s * 0.7),
           (cx + s * 0.5, cy + s * 0.05), (cx + s * 1.05, cy - s * 0.45), (cx + s, cy + s * 0.55)]
    d.polygon(pts, fill=fill)
    d.rectangle((cx - s, cy + s * 0.62, cx + s, cy + s * 0.82), fill=fill)
    for x, y in ((cx - s * 1.05, cy - s * 0.45), (cx, cy - s * 0.7), (cx + s * 1.05, cy - s * 0.45)):
        d.ellipse((x - s * 0.13, y - s * 0.13, x + s * 0.13, y + s * 0.13), fill=fill)


def vip_ngoaile():
    W, H = 1000, 1250
    img = velvet((W, H), (34, 30, 26), (6, 6, 6), 777, (0.35, 0.25))
    rng = random.Random(9)
    d = ImageDraw.Draw(img)
    for _ in range(70):  # gold dust
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 190, 110, rng.randrange(90, 220)))
    sl = [[110, 220, 780, 770]]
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
    gold_text(img, (W / 2, 1098), "Ngoại lệ", F(VIBES, 150))
    d = ImageDraw.Draw(img)
    for sx in (250, 750):
        d.line((sx - 90, 1185, sx + 90, 1185), fill=(200, 156, 80, 255), width=2)
    spaced(d, (W / 2, 1186), "EXCLUSIVE", F(PLAYFAIR, 22), (226, 190, 120, 255), 8)
    sign(img, (W / 2, 1228), (200, 160, 96, 230), 16)
    window(img, [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]])
    return "frame", (W, H), sl, img


VIP = [("ngoaile", "Ngoại lệ", ["#0A0A0A", "#D6A650"], vip_ngoaile)]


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
