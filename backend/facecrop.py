"""Face-keeping crop for photo slots.

A photo fitted into a slot of another shape has to be cropped. A fixed crop cuts
heads off in wide or short slots, so the faces in the photo are found first (YuNet,
in memory, on a small copy) and the crop is placed to keep them, with headroom.
Nothing about the faces is stored, logged or sent. Without the detector the crop
falls back to the old top-biased one.
"""
from __future__ import annotations

from pathlib import Path

MODEL = Path(__file__).resolve().parent / "models" / "face_detection_yunet_2023mar.onnx"
FALLBACK = (0.5, 0.22)
DETECT_SIDE = 640


def find_faces(image):
    """Union box of the faces as fractions (x0, y0, x1, y1) of the image, or None."""
    try:
        import cv2
        import numpy as np
        small = image.convert("RGB")
        small.thumbnail((DETECT_SIDE, DETECT_SIDE))
        try:
            arr = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR)
        finally:
            small.close()
        h, w = arr.shape[:2]
        if w < 32 or h < 32:
            return None
        det = cv2.FaceDetectorYN.create(str(MODEL), "", (w, h), 0.75, 0.3, 50)
        _, faces = det.detect(arr)
    except Exception:
        return None
    if faces is None or len(faces) == 0:
        return None
    big = max(f[2] * f[3] for f in faces)
    keep = [f for f in faces if f[2] * f[3] >= big * 0.15]  # ignore tiny background faces
    x0 = max(0.0, min(f[0] for f in keep) / w)
    y0 = max(0.0, min(f[1] for f in keep) / h)
    x1 = min(1.0, max(f[0] + f[2] for f in keep) / w)
    y1 = min(1.0, max(f[1] + f[3] for f in keep) / h)
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def centering(src_size, slot_size, faces):
    """ImageOps.fit centering that keeps the face box (with headroom) in the slot."""
    if not faces:
        return FALLBACK
    sw, sh = src_size
    w, h = slot_size
    s = max(w / sw, h / sh)
    rw, rh = sw * s, sh * s
    ex, ey = rw - w, rh - h
    x0, y0, x1, y1 = (faces[0] * rw, faces[1] * rh, faces[2] * rw, faces[3] * rh)
    fh = y1 - y0
    cx = 0.5
    if ex > 1:
        cx = min(1.0, max(0.0, ((x0 + x1) / 2 - w / 2) / ex))
    cy = FALLBACK[1]
    if ey > 1:
        top = (y0 + y1) / 2 - 0.42 * h          # face centre a little above the middle
        top = min(top, y0 - 0.45 * fh)          # room for hair above the face box
        top = max(top, y1 + 0.15 * fh - h)      # and keep the chin in
        cy = min(1.0, max(0.0, top / ey))
    return (cx, cy)
