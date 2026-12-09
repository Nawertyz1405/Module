"""Free, local (non-generative) photo filters for NawStore Locket.

These run entirely on the backend with OpenCV/NumPy/Pillow: no provider call,
no cost, no third party. They restyle or decorate the existing photo; they do
NOT add or transform objects (that needs generative AI). Responses produced
here are labelled ``processing: "filter"`` so they are never passed off as AI.
"""
from __future__ import annotations

import hashlib
import io
import math

import cv2
import numpy as np
from PIL import Image, ImageOps

MAX_SIDE = 1600

# effectId (canonical prompt key used by the client) -> function name
LOCAL_FILTERS = {
    "watercolor_art": "watercolor",
    "golden_hour": "golden_hour",
    "minecraft": "pixel_blocks",
    "fortnite_llama": "cartoon",
    "disco_lights": "disco",
    "ocean_underwater": "underwater",
    "fireworks": "fireworks",
    "cutesy": "cutesy",
    "sweet_hearts": "sweet_hearts",
    "love_bug": "love_bug",
    # NawStore originals (free, unlimited)
    "nws_film_vintage": "film_vintage",
    "nws_bw_noir": "bw_noir",
    "nws_pencil_sketch": "pencil_sketch",
    "nws_neon_glow": "neon_glow",
    "nws_snow_fall": "snow_fall",
}


class FilterError(Exception):
    pass


# ----------------------------------------------------------------- helpers
def _load(data: bytes) -> np.ndarray:
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > 25_000_000:
            raise FilterError("image too large")
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)


def _png(bgr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", bgr)
    if not ok:
        raise FilterError("encode failed")
    return buf.tobytes()


def _rng(img: np.ndarray, salt: str) -> np.random.Generator:
    seed = int(hashlib.sha256(img[::37, ::37].tobytes() + salt.encode()).hexdigest()[:12], 16)
    return np.random.default_rng(seed)


def _vignette(img: np.ndarray, strength: float) -> np.ndarray:
    h, w = img.shape[:2]
    y, x = np.ogrid[:h, :w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    mask = np.clip(1 - strength * (d ** 2) / 2, 0, 1)[..., None]
    return np.clip(img * mask, 0, 255).astype(np.uint8)


def _screen(base: np.ndarray, light: np.ndarray) -> np.ndarray:
    b = base.astype(np.float32) / 255
    l = light.astype(np.float32) / 255
    return np.clip((1 - (1 - b) * (1 - l)) * 255, 0, 255).astype(np.uint8)


def _heart_mask(size: int) -> np.ndarray:
    t = np.linspace(-1.5, 1.5, size)
    x, y = np.meshgrid(t, -t)
    m = (x ** 2 + y ** 2 - 1) ** 3 - x ** 2 * y ** 3 <= 0
    return m.astype(np.float32)


def _stamp(img: np.ndarray, mask: np.ndarray, cx: int, cy: int, color, alpha: float):
    h, w = img.shape[:2]
    s = mask.shape[0]
    x0, y0 = cx - s // 2, cy - s // 2
    xs, ys = max(0, x0), max(0, y0)
    xe, ye = min(w, x0 + s), min(h, y0 + s)
    if xs >= xe or ys >= ye:
        return
    m = mask[ys - y0:ye - y0, xs - x0:xe - x0][..., None] * alpha
    region = img[ys:ye, xs:xe].astype(np.float32)
    img[ys:ye, xs:xe] = (region * (1 - m) + np.array(color, np.float32) * m).astype(np.uint8)


def _sparkle(img: np.ndarray, cx: int, cy: int, r: int, color):
    cv2.line(img, (cx - r, cy), (cx + r, cy), color, max(1, r // 6), cv2.LINE_AA)
    cv2.line(img, (cx, cy - r), (cx, cy + r), color, max(1, r // 6), cv2.LINE_AA)
    cv2.circle(img, (cx, cy), max(1, r // 4), (255, 255, 255), -1, cv2.LINE_AA)


def _hearts(img, rng, count, palette, min_frac, max_frac, alpha, edges_only=True):
    h, w = img.shape[:2]
    short = min(h, w)
    for _ in range(count):
        s = int(short * rng.uniform(min_frac, max_frac))
        if edges_only:
            # keep the centre (usually the face) clear
            side = rng.integers(4)
            cx = int(rng.uniform(0, w)) if side < 2 else int(rng.choice([rng.uniform(0, w * .22), rng.uniform(w * .78, w)]))
            cy = int(rng.choice([rng.uniform(0, h * .2), rng.uniform(h * .8, h)])) if side < 2 else int(rng.uniform(0, h))
        else:
            cx, cy = int(rng.uniform(0, w)), int(rng.uniform(0, h))
        color = palette[rng.integers(len(palette))]
        _stamp(img, _heart_mask(max(8, s)), cx, cy, color, alpha)


def _off_centre(rng, w, h, top_only=False):
    """Random point outside the central column, where faces usually are."""
    x = rng.choice([rng.uniform(0, w * .28), rng.uniform(w * .72, w)])
    y = rng.uniform(0, h * .35) if top_only else rng.uniform(0, h)
    return int(x), int(y)


# ----------------------------------------------------------------- filters
def watercolor(img):
    smooth = cv2.bilateralFilter(img, 9, 60, 60)
    styl = cv2.stylization(smooth, sigma_s=60, sigma_r=0.45)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 60, 140)
    edges = cv2.GaussianBlur(edges, (0, 0), 1.5).astype(np.float32) / 255
    out = styl.astype(np.float32) * (1 - 0.25 * edges[..., None])  # faint pigment rims
    hsv = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= 1.15
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    # paper texture
    rng = _rng(img, "paper")
    noise = cv2.GaussianBlur(rng.normal(0, 1, img.shape[:2]).astype(np.float32), (0, 0), 1.2)
    out += noise[..., None] * 6
    out = out * 0.92 + 255 * 0.08  # lighter, washed pigment
    return np.clip(out, 0, 255).astype(np.uint8)


def golden_hour(img):
    f = img.astype(np.float32)
    b, g, r = cv2.split(f)
    r = r * 1.12 + 18
    g = g * 1.04 + 8
    b = b * 0.82
    out = cv2.merge([b, g, r])
    # soft glow from upper side, like low sun
    h, w = img.shape[:2]
    y, x = np.ogrid[:h, :w]
    glow = np.exp(-(((x - w * 0.78) / (w * 0.6)) ** 2 + ((y - h * 0.12) / (h * 0.55)) ** 2))
    out += glow[..., None] * np.array([10, 70, 120], np.float32)
    out = np.clip(out, 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(out, (0, 0), 12)
    out = cv2.addWeighted(out, 0.82, _screen(out, blur), 0.18, 0)
    return _vignette(out, 0.55)


def pixel_blocks(img):
    h, w = img.shape[:2]
    block = max(8, min(h, w) // 48)
    small = cv2.resize(img, (max(1, w // block), max(1, h // block)), interpolation=cv2.INTER_AREA)
    # limited palette like voxel textures
    small = (small // 32) * 32 + 16
    out = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    # bevel each block for a 3D cube feel
    yy, xx = np.mgrid[:h, :w]
    bx, by = xx % block, yy % block
    light = (bx < 2) | (by < 2)
    dark = (bx >= block - 2) | (by >= block - 2)
    o = out.astype(np.int16)
    o[light] += 28
    o[dark] -= 34
    return np.clip(o, 0, 255).astype(np.uint8)


def cartoon(img):
    color = img
    for _ in range(4):
        color = cv2.bilateralFilter(color, 9, 40, 9)
    data = color.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
    cv2.setRNGSeed(7)
    _, labels, centers = cv2.kmeans(data[::4], 10, None, criteria, 2, cv2.KMEANS_PP_CENTERS)
    centers = np.clip(centers * np.array([1.05, 1.08, 1.12]) + 6, 0, 255)  # brighter, saturated "game" colours
    d = ((data[:, None, :] - centers[None]) ** 2).sum(-1)
    quant = centers[d.argmin(1)].reshape(img.shape).astype(np.uint8)
    gray = cv2.medianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 7)
    edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 7)
    return cv2.bitwise_and(quant, quant, mask=edges)


def disco(img):
    rng = _rng(img, "disco")
    h, w = img.shape[:2]
    out = (img.astype(np.float32) * 0.62).astype(np.uint8)  # dim the room
    light = np.zeros_like(img)
    palette = [(255, 60, 60), (60, 255, 90), (255, 90, 60), (200, 70, 255), (60, 200, 255), (255, 255, 80)]
    for i in range(34):
        r = int(min(h, w) * rng.uniform(0.015, 0.05))
        pt = _off_centre(rng, w, h) if i % 4 else (int(rng.uniform(0, w)), int(rng.uniform(0, h)))
        spot = np.zeros_like(img)
        cv2.circle(spot, pt, r, palette[rng.integers(len(palette))], -1, cv2.LINE_AA)
        light = cv2.add(light, (spot * (0.85 if i % 4 else 0.35)).astype(np.uint8))
    for _ in range(5):  # beams from the top
        left = rng.random() < 0.5  # beams sweep down the sides, not across the face
        x0 = int(rng.uniform(0, w * .3) if left else rng.uniform(w * .7, w))
        x1 = int(rng.uniform(-w * .3, w * .1) if left else rng.uniform(w * .9, w * 1.3))
        pts = np.array([[x0 - 6, 0], [x0 + 6, 0], [x1 + 60, h], [x1 - 60, h]], np.int32)
        beam = np.zeros_like(img)
        cv2.fillPoly(beam, [pts], palette[rng.integers(len(palette))], cv2.LINE_AA)
        light = cv2.add(light, (beam * 0.22).astype(np.uint8))
    light = cv2.GaussianBlur(light, (0, 0), min(h, w) / 140)
    out = _screen(out, light)
    return cv2.addWeighted(out, 0.9, img, 0.1, 0)


def underwater(img):
    f = img.astype(np.float32)
    b, g, r = cv2.split(f)
    out = cv2.merge([b * 0.95 + 40, g * 0.95 + 22, r * 0.55])
    h, w = img.shape[:2]
    # gentle wave refraction
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    amp = min(h, w) / 160
    mapx = xx + amp * np.sin(yy / (h / 18))
    mapy = yy + amp * np.cos(xx / (w / 14))
    out = cv2.remap(np.clip(out, 0, 255).astype(np.uint8), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # caustic light ripples from the surface
    rng = _rng(img, "water")
    caustic = np.zeros((h, w), np.float32)
    for _ in range(7):
        fx, fy, ph = rng.uniform(4, 11), rng.uniform(4, 11), rng.uniform(0, 6.28)
        caustic += np.sin(xx / w * fx * 6.28 + ph) * np.sin(yy / h * fy * 6.28 + ph * 1.3)
    caustic = np.clip(caustic / 7, 0, 1) ** 3
    caustic *= np.clip(1.2 - yy / h, 0, 1)  # brighter near the top
    out = np.clip(out + caustic[..., None] * np.array([90, 110, 60], np.float32), 0, 255).astype(np.uint8)
    # floating bubbles
    for _ in range(18):
        r = int(min(h, w) * rng.uniform(0.006, 0.02))
        cv2.circle(out, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), r, (235, 240, 220), 1, cv2.LINE_AA)
    return _vignette(cv2.GaussianBlur(out, (3, 3), 0), 0.7)


def fireworks(img):
    rng = _rng(img, "fireworks")
    h, w = img.shape[:2]
    out = (img.astype(np.float32) * 0.6).astype(np.uint8)  # night-time exposure
    light = np.zeros_like(img)
    palette = [(80, 80, 255), (80, 220, 255), (255, 120, 80), (120, 255, 140), (255, 120, 255), (90, 255, 255)]
    for _ in range(5):
        cx, cy = _off_centre(rng, w, h, top_only=True)
        R = min(h, w) * rng.uniform(0.07, 0.13)
        col = palette[rng.integers(len(palette))]
        for k in range(48):
            a = k / 48 * 6.283 + rng.uniform(-.05, .05)
            rr = R * rng.uniform(0.7, 1.0)
            x1, y1 = int(cx + math.cos(a) * rr), int(cy + math.sin(a) * rr)
            cv2.line(light, (cx, cy), (x1, y1), col, 2, cv2.LINE_AA)
            cv2.circle(light, (x1, y1), 3, (255, 255, 255), -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(light, (0, 0), min(h, w) / 90)
    out = _screen(out, cv2.add(light, glow))
    # colourful reflected light on the subject
    tint = cv2.GaussianBlur(glow, (0, 0), min(h, w) / 12)
    return _screen(out, (tint * 0.6).astype(np.uint8))


def cutesy(img):
    f = img.astype(np.float32)
    pastel = f * 0.85 + np.array([235, 215, 250], np.float32) * 0.15  # soft pink-lavender wash
    out = cv2.addWeighted(np.clip(pastel, 0, 255).astype(np.uint8), 0.85,
                          cv2.GaussianBlur(np.clip(pastel, 0, 255).astype(np.uint8), (0, 0), 6), 0.15, 8)
    rng = _rng(img, "cutesy")
    _hearts(out, rng, 14, [(203, 170, 255), (180, 140, 255), (230, 200, 255)], 0.04, 0.08, 0.85)
    h, w = img.shape[:2]
    for _ in range(22):
        _sparkle(out, int(rng.uniform(0, w)), int(rng.uniform(0, h)), int(min(h, w) * rng.uniform(.008, .02)), (255, 240, 255))
    return out


def sweet_hearts(img):
    out = img.copy()
    rng = _rng(img, "sweet")
    _hearts(out, rng, 22, [(193, 182, 255), (180, 105, 255), (203, 192, 255), (147, 112, 219)], 0.025, 0.06, 0.8)
    h, w = img.shape[:2]
    for _ in range(16):
        _sparkle(out, int(rng.uniform(0, w)), int(rng.uniform(0, h)), int(min(h, w) * .012), (230, 220, 255))
    return out


def love_bug(img):
    f = img.astype(np.float32)
    warm = np.clip(f * np.array([0.95, 0.97, 1.06], np.float32) + np.array([4, 2, 10], np.float32), 0, 255).astype(np.uint8)
    rng = _rng(img, "lovebug")
    _hearts(warm, rng, 10, [(60, 40, 230), (90, 70, 255), (120, 100, 255)], 0.05, 0.1, 0.9)
    _hearts(warm, rng, 20, [(170, 150, 255)], 0.015, 0.03, 0.75)
    return _vignette(warm, 0.25)


def film_vintage(img):
    """Faded 35mm film: lifted blacks, warm highlights, grain, light leak."""
    f = img.astype(np.float32) / 255
    f = 0.08 + f * 0.86  # lifted blacks, softened whites
    b, g, r = cv2.split(f)
    r = np.clip(r * 1.06 + 0.02, 0, 1)
    b = np.clip(b * 0.9 + 0.04, 0, 1)  # teal shadows / warm highlights
    out = cv2.merge([b, g, r]) * 255
    h, w = img.shape[:2]
    y, x = np.ogrid[:h, :w]
    leak = np.exp(-(((x - w * 0.02) / (w * 0.35)) ** 2 + ((y - h * 0.15) / (h * 0.5)) ** 2))
    out += leak[..., None] * np.array([10, 60, 150], np.float32)
    rng = _rng(img, "film")
    grain = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.7)
    out += grain[..., None] * 9
    return _vignette(np.clip(out, 0, 255).astype(np.uint8), 0.45)


def bw_noir(img):
    """High-contrast cinematic black & white."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(8, 8))
    g = clahe.apply(gray).astype(np.float32) / 255
    g = 1 / (1 + np.exp(-(g - 0.5) * 7))  # S-curve
    g = (g - g.min()) / max(1e-6, g.max() - g.min())
    rng = _rng(img, "noir")
    g = g * 255 + cv2.GaussianBlur(rng.normal(0, 1, g.shape).astype(np.float32), (0, 0), 0.6) * 6
    out = cv2.cvtColor(np.clip(g, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    return _vignette(out, 0.8)


def pencil_sketch(img):
    """Graphite pencil drawing on paper."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (0, 0), max(2, min(img.shape[:2]) / 120))
    sketch = cv2.divide(gray, 255 - blur, scale=256)
    sketch = cv2.normalize(sketch, None, 0, 255, cv2.NORM_MINMAX).astype(np.float32)
    sketch = 255 - (255 - sketch) * 1.35  # darker strokes
    rng = _rng(img, "paper")
    paper = cv2.GaussianBlur(rng.normal(0, 1, sketch.shape).astype(np.float32), (0, 0), 1.0) * 5
    out = np.clip(sketch + paper, 0, 255).astype(np.uint8)
    out = cv2.cvtColor(out, cv2.COLOR_GRAY2BGR).astype(np.float32)
    out = out * np.array([0.93, 0.97, 1.0], np.float32)  # warm paper tone
    return np.clip(out, 0, 255).astype(np.uint8)


def neon_glow(img):
    """Glowing neon outlines over a darkened photo."""
    h, w = img.shape[:2]
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.Canny(gray, 50, 130)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8)).astype(np.float32) / 255
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    t = (xx / w + yy / h) / 2  # pink -> cyan gradient across the frame
    color = np.stack([255 * t + 200 * (1 - t), 230 * t + 40 * (1 - t), 40 * t + 255 * (1 - t)], -1)
    lines = (color * edges[..., None]).astype(np.uint8)
    glow = cv2.GaussianBlur(lines, (0, 0), min(h, w) / 120)
    base = (img.astype(np.float32) * 0.22).astype(np.uint8)
    return _screen(_screen(base, cv2.convertScaleAbs(glow, alpha=2.2)), lines)


def snow_fall(img):
    """Cool winter grade with falling snowflakes."""
    f = img.astype(np.float32)
    b, g, r = cv2.split(f)
    out = np.clip(cv2.merge([b * 1.05 + 14, g * 1.0 + 6, r * 0.93]), 0, 255).astype(np.uint8)
    h, w = img.shape[:2]
    rng = _rng(img, "snow")
    layer = np.zeros((h, w), np.float32)
    short = min(h, w)
    for _ in range(int(380 * (h * w) / 1_000_000) + 120):
        r = max(1, int(short * rng.uniform(0.002, 0.009)))
        cv2.circle(layer, (int(rng.uniform(0, w)), int(rng.uniform(0, h))), r, float(rng.uniform(0.5, 1.0)), -1, cv2.LINE_AA)
    blur = cv2.GaussianBlur(layer, (0, 0), 1.2)
    out = out.astype(np.float32)
    out = out * (1 - blur[..., None]) + 250 * blur[..., None]
    haze = np.clip(1 - np.arange(h, dtype=np.float32)[:, None] / h, 0, 1) * 0.08
    out = out * (1 - haze[..., None]) + 235 * haze[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def apply(effect_id: str, data: bytes) -> bytes:
    name = LOCAL_FILTERS.get(effect_id)
    if not name:
        raise FilterError("no local filter")
    try:
        img = _load(data)
    except FilterError:
        raise
    except Exception:
        raise FilterError("invalid image")
    return _png(globals()[name](img))
