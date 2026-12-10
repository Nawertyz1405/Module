"""Frames supplied by the owner as finished, already-transparent artwork.

The owner has the original author's permission for these. Each source lives in
tools/frames_src/<folder>/ as a 1000x1000 RGBA PNG whose photo windows are transparent.
At build time:
  * the app's heart-and-sparkles badge (bottom right of every screenshot) is removed,
  * the transparent windows become slots (thin bridges between windows are ignored),
  * overlapping slot rectangles (tilted polaroids) are split along the cheapest line,
    and any window pixels left outside every slot are filled in, so no slot is hidden,
  * the owner's mark is added.
The author's own signature has been replaced with LOCKETGOLDBYNAW in the source
files themselves (vintage_01, vintage_03, tet_04, christmas_4), as agreed with the author.
Frames with licensed characters, brands or real people are not imported.
"""
import os
import re

import cv2
import numpy as np
from PIL import Image

from naw_noel2 import sign

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "frames_src")
SIZE = 1000
_BADGE = None


def _badge():
    """Mask of the app badge, taken from a frame where it sits over an empty window."""
    global _BADGE
    if _BADGE is None:
        a = np.asarray(Image.open(os.path.join(SRC, "extra", "frame_06_van_hoa_vn_24_11.png")))[..., 3]
        m = np.zeros((SIZE, SIZE), np.uint8)
        m[870:985, 870:985] = (a[870:985, 870:985] > 40) * 255
        _BADGE = cv2.dilate(m, np.ones((7, 7), np.uint8))
    return _BADGE


def _remove_badge(rgba):
    t = _badge()
    ring = cv2.dilate(t, np.ones((25, 25), np.uint8)) - t
    rgb = np.ascontiguousarray(rgba[..., :3])
    alpha = np.ascontiguousarray(rgba[..., 3])
    if alpha[ring > 0].mean() < 128:
        alpha[t > 0] = 0
    else:
        rgb = cv2.inpaint(rgb, t, 7, cv2.INPAINT_TELEA)
        alpha = cv2.inpaint(alpha, t, 7, cv2.INPAINT_TELEA)
    return np.dstack([rgb, alpha])


def _split(comp, vertical):
    """Cut one window in two along the most opaque line through its middle third."""
    ys, xs = np.nonzero(comp)
    if vertical:
        lo, hi = xs.min(), xs.max()
        cols = range(lo + (hi - lo) // 3, hi - (hi - lo) // 3)
        cut = min(cols, key=lambda c: comp[:, c].sum())
        a, b = comp.copy(), comp.copy()
        a[:, cut:] = 0
        b[:, :cut + 1] = 0
    else:
        lo, hi = ys.min(), ys.max()
        rows = range(lo + (hi - lo) // 3, hi - (hi - lo) // 3)
        cut = min(rows, key=lambda r: comp[r, :].sum())
        a, b = comp.copy(), comp.copy()
        a[cut:, :] = 0
        b[:cut + 1, :] = 0
    return [a, b]


def _box(comp):
    ys, xs = np.nonzero(comp)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _separate(boxes, comps):
    """Shrink overlapping boxes along the cut that loses the fewest window pixels."""
    for _ in range(12):
        pair = next(((i, j) for i in range(len(boxes)) for j in range(i + 1, len(boxes))
                     if _overlap(boxes[i], boxes[j])), None)
        if pair is None:
            return boxes
        i, j = pair
        best = None
        for axis in (0, 1):  # 0: vertical cut (x), 1: horizontal cut (y)
            lo, hi = max(boxes[i][axis], boxes[j][axis]), min(boxes[i][axis + 2], boxes[j][axis + 2])
            first, second = (i, j) if boxes[i][axis] <= boxes[j][axis] else (j, i)
            for c in range(lo, hi + 1):
                if axis == 0:
                    lost = comps[first][:, c:].sum() + comps[second][:, :c].sum()
                else:
                    lost = comps[first][c:, :].sum() + comps[second][:c, :].sum()
                if best is None or lost < best[0]:
                    best = (lost, axis, c, first, second)
        _, axis, c, first, second = best
        boxes[first][axis + 2] = c
        boxes[second][axis] = c
    raise ValueError("slots still overlap")


def load(folder, name, split=None, min_frac=0.015, signed=False, badge=True):
    def build():
        im = Image.open(os.path.join(SRC, folder, name)).convert("RGBA")
        if im.size != (SIZE, SIZE):
            im = im.resize((SIZE, SIZE), Image.LANCZOS)
        rgba = np.asarray(im).copy()
        if badge:
            rgba = _remove_badge(rgba)
        hole = (rgba[..., 3] < 128).astype(np.uint8)
        core = cv2.morphologyEx(hole, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(core, 8)
        comps = [(lab == k) for k in range(1, n) if st[k, cv2.CC_STAT_AREA] > min_frac * SIZE * SIZE]
        comps.sort(key=lambda c: -c.sum())
        want = re.search(r"(\d)(?:slots|_o)", name)
        want = int(want.group(1)) if want else (1 if "single" in name else None)
        if want and not split:
            comps = comps[:want]  # anything else transparent is a stray hole, filled below
        if split:
            comps = _split(comps[0], split == "v") + comps[1:]
        comps = [c.astype(np.uint8) for c in comps]
        boxes = _separate([_box(c) for c in comps], comps)
        # window pixels outside every slot would show nothing: fill them with the frame around
        inside = np.zeros((SIZE, SIZE), bool)
        for x0, y0, x1, y1 in boxes:
            inside[y0:y1, x0:x1] = True
        stray = ((rgba[..., 3] < 255) & ~inside).astype(np.uint8) * 255
        if stray.any():
            rgb = cv2.inpaint(np.ascontiguousarray(rgba[..., :3]), stray, 5, cv2.INPAINT_TELEA)
            rgba = np.dstack([rgb, np.where(stray > 0, 255, rgba[..., 3]).astype(np.uint8)])
        img = Image.fromarray(rgba.astype(np.uint8), "RGBA")
        strip = np.asarray(img.convert("L").crop((380, 975, 620, 1000)), np.float32).mean()
        if not signed:  # frames whose artwork already carries LOCKETGOLDBYNAW at the bottom
            sign(img, (SIZE / 2, SIZE - 12), (40, 20, 20, 190) if strip > 150 else (255, 245, 240, 200), 11)
        slots = sorted([[b[0], b[1], b[2] - b[0], b[3] - b[1]] for b in boxes], key=lambda s: (s[1] // 60, s[0]))
        return ("frame" if len(slots) == 1 else "photobooth"), (SIZE, SIZE), slots, img
    return build


def F(folder, name, **kw):
    return load(folder, name, **kw)


# originals that replace a redrawn frame keep that frame's id
NOEL = {
    "merry": F("christmas", "christmas_frame_1_polaroid_red.png"),
    "grid2": F("christmas", "christmas_frame_2_stripe_red.png"),
    "stripes": F("christmas", "christmas_frame_3_stripe_single.png"),
    "argyle": F("christmas", "christmas_frame_4_green_tree.png", signed=True),
    "grid3": F("christmas", "christmas_frame_5_reindeer_green.png"),
    "velvet": F("christmas", "christmas_frame_6_4slots_red.png"),
    "pine": F("christmas", "christmas_frame_7_pine_single.png"),
    "navy": F("christmas", "christmas_frame_8_blue_single.png"),
}
TET = {
    "roofart": F("tet", "tet_frame_01_dinh_mui_mai_ngoi.png"),
    "dinhmui": F("tet", "tet_frame_02_tet_dinh_mui_mua_lan.png"),
    "goat": F("tet", "tet_frame_03_2027_de_vang.png"),
    "roof4": F("tet", "tet_frame_04_tet_dinh_mui_4_o.png"),
    "chuc": F("tet", "tet_frame_05_suc_khoe_doi_dao.png"),
    "hoiuc": F("tet", "tet_frame_06_hoi_uc_xua_1900.png"),
    "oantuxi": F("tet", "tet_frame_07_oan_tu_xi.png"),
    "zo": F("tet", "tet_frame_08_o_day_co_ban.png"),
    "happy": F("tet", "tet_frame_09_tet_nay_dot_phao.png"),
    "giausang": F("tet", "tet_frame_10_giau_sang_sung_tuc.png"),
}
LE = {
    "bday4": F("extra", "frame_01_happy_birthday.png"),
    "nhagiao": F("extra", "frame_02_nha_giao_20_11.png"),
    "mensred": F("extra", "frame_03_mens_day_19_11.png"),
    "thayco": F("extra", "frame_04_nha_giao_20_11_blue.png", badge=False),
    "mensgreen": F("extra", "frame_05_mens_day_teal.png"),
    "vanhoa": F("extra", "frame_06_van_hoa_vn_24_11.png"),
    "kyquansan": F("extra", "frame_07_ky_quan_san_3046m.png"),
}
VUI = {
    "khi1": F("meme", "meme_03_monkey_shocked.png"),
    "khi2": F("meme", "meme_04_monkey_cute.png"),
    "khi3": F("meme", "meme_05_monkey_tongue.png"),
}
BEO = {
    "moonkitty": F("cute", "cute_01_purple_cat.png"),
    "whale": F("cute", "cute_02_blue_whale.png"),
    "whale2": F("cute", "cute_05_blue_cloud_2slots.png"),
    "ocean": F("cute", "cute_06_ocean_dolphin_2slots.png"),
    "bunnybear": F("cute", "cute_07_pastel_bear_2slots.png"),
    "sunshine": F("cute", "cute_08_teal_fruit_3slots.png"),
    "sweeties": F("cute", "cute_09_kawaii_4slots.png"),
}
REPLACE = {"noel": NOEL, "tet": TET, "le": LE, "vui": VUI, "beo": BEO}

AES_GROUP = ("group_aesthetic", "Aesthetic ✨")
AES = [
    ("phone", "Blue Phone Diary", ["#1E3A6E", "#DCE6F5"], F("aesthetic", "aesthetic_01_blue_phone_3slots.png")),
    ("navystar", "Navy Stars", ["#12204A", "#F0F0F0"], F("aesthetic", "aesthetic_02_navy_stars_3slots.png")),
    ("catgrass", "Mèo Nằm Cỏ", ["#4A7A2A", "#F2C27A"], F("aesthetic", "aesthetic_04_cat_grass_3slots.png")),
    ("bw1975", "Since 1975", ["#1A1A1A", "#F2F2F2"], F("aesthetic", "aesthetic_05_bw_1975_2slots.png")),
    ("selflove", "Self Love", ["#EDE6DC", "#111111"], F("aesthetic", "aesthetic_06_self_love_2slots.png")),
    ("butterfly", "Polaroid Nơ Đỏ", ["#3C0A0E", "#C83C46"], F("aesthetic", "aesthetic_09_burgundy_butterfly_2slots.png")),
    ("denim", "Denim Polka", ["#14234A", "#F0E6C8"], F("aesthetic", "aesthetic_10_denim_polka_2slots.png")),
]
VIN_GROUP = ("group_vintage", "Vintage 📼")
VIN = [
    ("lips", "Locket Gold Lips", ["#7A0E18", "#F2D6C8"], F("vintage", "vintage_01_locket_gold_lips_4slots.png")),
    ("happy", "Polaroid Happy", ["#F4F4F2", "#222222"], F("vintage", "vintage_02_polaroid_happy_4slots.png")),
    ("memory", "Memory", ["#1E3A2A", "#F0EEE6"], F("vintage", "vintage_03_memory_green_3slots.png", signed=True)),
    ("saigon", "Saigon Memory Wall", ["#C8A878", "#2A4A6A"], F("vintage", "vintage_04_saigon_memory_3slots.png")),
    ("plaid", "Blue Plaid", ["#14234A", "#B01A22"], F("vintage", "vintage_05_blue_plaid_3slots.png")),
    ("stars", "Red Stars", ["#5A0A12", "#F2E2B8"], F("vintage", "vintage_06_red_stars_3slots.png")),
    ("cowboy", "Cowboy Vibes", ["#E6DCCB", "#7A1A1A"], F("vintage", "vintage_07_cowboy_vibes_3slots.png")),
    ("babygirl", "Babygirl Strip", ["#1E2A4A", "#C81E28"], F("vintage", "vintage_08_babygirl_strip_3slots.png")),
    ("vinyl", "Red Vinyl", ["#5A0A10", "#E6C8A8"], F("vintage", "vintage_09_red_vinyl_3slots.png")),
]
