"""Face-keeping crop: the head stays inside short/wide slots; no face -> old crop."""
from PIL import Image, ImageDraw

from backend.facecrop import FALLBACK, centering, find_faces


def test_no_face_falls_back():
    img = Image.new("RGB", (400, 600), (200, 200, 200))
    assert find_faces(img) is None
    assert centering(img.size, (600, 300), None) == FALLBACK


def test_head_room_kept_in_wide_slot():
    # face box 30-50% down a tall photo, fitted into a very wide slot
    src, slot, face = (400, 600), (800, 300), (0.35, 0.30, 0.65, 0.50)
    cx, cy = centering(src, slot, face)
    s = max(slot[0] / src[0], slot[1] / src[1])
    rh = src[1] * s
    top = cy * (rh - slot[1])
    y0, y1 = face[1] * rh - top, face[3] * rh - top
    assert y0 > 0 and y1 < slot[1]  # whole face inside
    assert cx == 0.5  # no horizontal excess


def test_face_off_centre_moves_crop_sideways():
    cx, _ = centering((900, 400), (300, 400), (0.05, 0.3, 0.2, 0.6))
    assert cx < 0.2


def test_square_slot_square_photo_untouched():
    assert centering((500, 500), (300, 300), (0.4, 0.1, 0.6, 0.3)) == (0.5, FALLBACK[1])
