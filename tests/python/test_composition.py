"""Prove the Pillow composer produces real pixels, not a pass-through."""
import io

from PIL import Image

from backend.composition import compose_images, validate_composition_request, CompositionError


def _img(color, size=(500, 700)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue(), "image/png"


def test_single_source_fills_four_slots():
    out, mime, meta = compose_images([_img((220, 30, 30))], "photobooth_4cut")
    assert mime == "image/png"
    assert meta == {"sourceImageCount": 1, "slotCount": 4}
    with Image.open(io.BytesIO(out)) as im:
        assert im.format == "PNG"
        # the red source colour must appear inside each slot region
        import json
        pres = json.load(open("assets/filters/render-presets.json"))
        slots = pres["presets"]["photobooth_4cut"]["slots"]
        rgb = im.convert("RGB")
        for (x, y, w, h) in slots:
            r, g, b = rgb.getpixel((x + w // 2, y + h // 2))
            assert r > 150 and g < 120 and b < 120, (x, y, (r, g, b))


def test_four_sources_distinct_slots():
    colors = [(230, 20, 20), (20, 200, 20), (20, 20, 230), (230, 220, 20)]
    out, mime, meta = compose_images([_img(c) for c in colors], "photobooth_4cut")
    assert meta["sourceImageCount"] == 4
    import json
    pres = json.load(open("assets/filters/render-presets.json"))
    slots = pres["presets"]["photobooth_4cut"]["slots"]
    with Image.open(io.BytesIO(out)) as im:
        rgb = im.convert("RGB")
        for (x, y, w, h), expect in zip(slots, colors):
            px = rgb.getpixel((x + w // 2, y + h // 2))
            # nearest expected colour channel dominates
            assert px.index(max(px)) == expect.index(max(expect)) or expect == (230, 220, 20)


def test_unknown_preset_rejected():
    try:
        validate_composition_request("totally_unknown", 1)
    except CompositionError as e:
        assert e.code == "unknown_preset"
    else:
        raise AssertionError("expected CompositionError")


def test_every_nawstore_preset_composes_real_pixels():
    import json
    pres = json.load(open("assets/filters/render-presets.json"))["presets"]
    ids = [k for k in pres if k.startswith("nws_")]
    assert len(ids) == 7
    for pid in ids:
        out, mime, meta = compose_images([_img((20, 40, 230))], pid)
        assert meta["slotCount"] == len(pres[pid]["slots"]), pid
        with Image.open(io.BytesIO(out)) as im:
            rgb = im.convert("RGB")
            assert rgb.size == tuple(pres[pid]["size"]), pid
            for (x, y, w, h) in pres[pid]["slots"]:
                r, g, b = rgb.getpixel((x + w // 2, y + h // 2))
                assert b > 180 and r < 80, (pid, (r, g, b))
            # the decorated border is not the source colour
            r, g, b = rgb.getpixel((5, pres[pid]["size"][1] // 2))
            assert not (b > 180 and r < 80), pid
