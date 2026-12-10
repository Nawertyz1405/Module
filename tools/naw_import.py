"""Frames supplied as finished artwork (the owner has the author's permission).

Each source in tools/frames_src/<folder>/ is an opaque picture whose photo areas are
painted a flat dark placeholder. At build time the placeholders are found, cut out
(transparent), any app badge in `erase` is inpainted away, and the owner's mark is added.
"""
import os

import cv2
import numpy as np
from PIL import Image

from naw_noel2 import sign

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = ("group_khung_goc", "Khung gốc 🖼️")
SIZE = 1000


def _slots(rgb, min_frac=0.03):
    """Placeholders: dark, low-saturation pixels forming big blobs."""
    r, g, b = [rgb[..., i].astype(int) for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    dark = ((mx < 75) & (mx - mn < 28)).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark, 8)
    h, w = dark.shape
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > min_frac * w * h]
    mask = np.isin(lab, keep).astype(np.uint8) * 255
    # fill pinholes and eat the soft dark fringe at the placeholder edge
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    boxes = sorted((st[i, 0], st[i, 1], st[i, 2], st[i, 3]) for i in keep)
    return mask, boxes


def load(name, erase=()):
    def build():
        src = Image.open(os.path.join(HERE, "frames_src", "goc", name)).convert("RGB")
        src = src.resize((SIZE, SIZE), Image.LANCZOS) if src.size != (SIZE, SIZE) else src
        rgb = np.asarray(src).copy()
        if erase:
            m = np.zeros(rgb.shape[:2], np.uint8)
            for x0, y0, x1, y1 in erase:
                m[y0:y1, x0:x1] = 255
            rgb = cv2.inpaint(rgb, m, 9, cv2.INPAINT_TELEA)
        mask, _ = _slots(rgb)
        n, lab, st, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
        slots = sorted([int(v) for v in st[i, :4]] for i in range(1, n))
        img = Image.fromarray(rgb).convert("RGBA")
        img.putalpha(Image.fromarray(255 - mask))
        sign(img, (SIZE / 2, SIZE - 12), (255, 230, 230, 200), 11)
        return ("frame" if len(slots) == 1 else "photobooth"), (SIZE, SIZE), slots, img
    return build


GOC = [
    # the heart-and-sparkles badge bottom right is an app overlay, not part of the frame
    ("polaroiddo", "Polaroid Nơ Đỏ", ["#3C0A0E", "#C83C46"], load("polaroid_do.png", erase=[(865, 865, 990, 975)])),
]
