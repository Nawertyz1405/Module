import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import custom_frames as C  # noqa: E402
from backend import composition  # noqa: E402


def _frame(slots, size=(1000, 1400)):
    img = Image.new("RGBA", size, (250, 220, 230, 255))
    d = ImageDraw.Draw(img)
    for x, y, w, h in slots:
        d.rounded_rectangle((x, y, x + w, y + h), 20, fill=(0, 0, 0, 0))
    return img


def test_detects_four_slots_in_reading_order():
    want = [[60, 230, 425, 520], [515, 230, 425, 520], [60, 790, 425, 520], [515, 790, 425, 520]]
    got = C.detect_slots(_frame(want))
    assert len(got) == 4
    for g, w in zip(got, want):
        assert abs(g[0] - w[0]) <= 2 and abs(g[1] - w[1]) <= 2


def test_ignores_small_holes_and_slugs_ids():
    img = _frame([[80, 200, 840, 960]])
    ImageDraw.Draw(img).ellipse((10, 10, 40, 40), fill=(0, 0, 0, 0))
    assert len(C.detect_slots(img)) == 1
    assert C._slug("Khung Hồng Xinh!") == "cf_khung_hong_xinh"
    assert composition.THEME_PRESET_ID.fullmatch("cf_khung_hong_xinh")


def test_load_reads_folder(tmp_path, monkeypatch):
    _frame([[60, 230, 425, 800], [515, 230, 425, 800]]).save(tmp_path / "doi ban.png")
    Image.new("RGBA", (500, 500), (255, 255, 255, 255)).save(tmp_path / "no_slots.png")
    (tmp_path / "frames.json").write_text('{"doi ban.png": "Đôi Bạn"}', encoding="utf-8")
    monkeypatch.setattr(C, "FOLDER", tmp_path)
    got = C.load()
    assert list(got) == ["cf_doi_ban"]
    name, _colors, _sym, build = got["cf_doi_ban"]
    assert name == "Đôi Bạn · 2 ảnh"
    kind, size, slots, img = build()
    assert kind == "photobooth" and len(slots) == 2


def test_edge_fill_preserves_photo_windows():
    from frame_edges import BANDS, finish_edges
    for key, (width, *_) in BANDS.items():
        name = "tuoi_tho_" + key
        source = Image.open(C.FOLDER / (name + ".png")).convert("RGBA")
        slots = C.slots_for(C.FOLDER / (name + ".png"), source)
        result = finish_edges(name, source, slots)
        assert result.size == source.size
        assert result.getchannel("A").tobytes() == source.getchannel("A").tobytes()
        box = (0,0,1080,width) if key == "pororo_3" else (0,0,width,1080)
        assert result.crop(box).getcolors(1) is None
        assert finish_edges(name, result, slots) is result


def test_finished_frame_is_left_alone():
    from frame_edges import finish_edges
    im = _frame([[64, 55, 925, 980]], size=(1080, 1080))
    assert finish_edges("tuoi_tho_oggy_3", im, []) is im
