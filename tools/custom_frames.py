"""Frames added by the owner: drop PNG files into ``custom_frames/`` at the repo root.

Each PNG is a frame overlay whose photo areas are transparent. The photo slots are
found automatically (transparent rectangles, 1 to 4 of them, ordered top-to-bottom,
then left-to-right). Optional ``custom_frames/frames.json`` gives display names:

    {"my_frame.png": "Tên hiển thị", "strip.png": "Dải 4 ảnh xinh"}

``tools/sync_catalog.py`` (run by the GitHub Action on every push to custom_frames/)
turns each PNG into a render preset ``cf_<file name>`` plus a menu entry in the
Khung 1 ảnh / Photobooth 2 / 3 / 4 ảnh group that matches its slot count.
Only add images you own or have the rights to use.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "custom_frames"
MAX_SIDE = 2400
ID_RE = re.compile(r"cf_[a-z0-9_]{2,60}")


def _slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:60]
    return "cf_" + (s if len(s) >= 2 else s + "_frame")


def detect_slots(img: Image.Image) -> list[list[int]]:
    """Bounding boxes of the large transparent regions (the photo windows)."""
    import cv2

    alpha = np.array(img.getchannel("A"))
    mask = (alpha < 24).astype(np.uint8)
    n, _labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
    w, h = img.size
    slots = []
    for i in range(1, n):
        x, y, sw, sh, area = (int(v) for v in stats[i])
        if area < 0.02 * w * h or sw < 80 or sh < 80:
            continue
        if area < 0.7 * sw * sh:  # not window-like (e.g. a transparent outer background)
            continue
        if x == 0 and y == 0 and sw == w and sh == h:
            continue
        slots.append([x, y, sw, sh])
    slots.sort(key=lambda s: (round(s[1] / 40), s[0]))
    return slots



# These original overlays have non-rectangular or connected photo windows.
# Coordinates describe the actual alpha regions, not a replacement image.
OWNER_SLOT_OVERRIDES = {
    "aesthetic_08_spiderman_2slots.png": ((1000, 1000), [[337, 37, 385, 390], [163, 495, 402, 400]]),
    "meme_06_drake_2slots.png": ((1000, 1000), [[389, 0, 611, 500], [389, 500, 611, 500]]),
    "meme_07_sieu_ba_khi_smoke.png": ((1000, 1000), [[202, 155, 715, 688]]),
}


def slots_for(path: Path, img: Image.Image) -> list[list[int]]:
    override = OWNER_SLOT_OVERRIDES.get(path.name)
    if override is None:
        return detect_slots(img)
    expected, boxes = override
    if img.size != expected:
        raise ValueError("explicit photo slots require the original image dimensions")
    alpha = np.array(img.getchannel("A"))
    for x, y, w, h in boxes:
        if x < 0 or y < 0 or x + w > img.width or y + h > img.height:
            raise ValueError("explicit photo slot out of bounds")
        if np.mean(alpha[y:y+h, x:x+w] < 24) < .50:
            raise ValueError("explicit photo slot lacks transparency")
    return [list(box) for box in boxes]


def _builder(path: Path):
    def build():
        img = Image.open(path).convert("RGBA")
        if max(img.size) > MAX_SIDE:
            img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        slots = slots_for(path, img)
        kind = "frame" if len(slots) == 1 else "photobooth"
        return kind, img.size, slots, img
    return build


def load() -> dict:
    """{preset id: (name, colors, sfSymbol, builder)} for every usable PNG; prints skipped files."""
    if not FOLDER.is_dir():
        return {}
    names = {}
    meta = FOLDER / "frames.json"
    if meta.exists():
        names = json.loads(meta.read_text(encoding="utf-8"))
    out = {}
    for path in sorted(FOLDER.glob("*.png")):
        fid = _slug(path.stem)
        try:
            img = Image.open(path).convert("RGBA")
        except Exception as e:  # noqa: BLE001
            print(f"custom_frames: skip {path.name}: not a PNG ({e})")
            continue
        if max(img.size) > MAX_SIDE:
            img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        try:
            n = len(slots_for(path, img))
        except ValueError as exc:
            print(f"custom_frames: skip {path.name}: {exc}")
            continue
        if not 1 <= n <= 4:
            print(f"custom_frames: skip {path.name}: found {n} transparent photo areas (need 1-4)")
            continue
        if fid in out:
            print(f"custom_frames: skip {path.name}: id {fid} already used")
            continue
        name = str(names.get(path.name) or path.stem.replace("_", " ").strip())[:60]
        out[fid] = (f"{name} · {n} ảnh", ["#F472B6", "#FDE68A"], "photo.on.rectangle", _builder(path))
        print(f"custom_frames: {path.name} -> {fid} ({n} ảnh)")
    return out
