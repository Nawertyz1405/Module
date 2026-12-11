"""Prove the Pillow composer produces real pixels, not a pass-through."""
import io

from PIL import Image

from backend.composition import compose_images, validate_composition_request, CompositionError


def _img(color, size=(500, 700)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue(), "image/png"


def test_single_source_cannot_fill_multi_slot_frame():
    import pytest
    for preset in ("nws_pb2_film", "nws_pb3_film", "photobooth_4cut"):
        with pytest.raises(CompositionError) as error:
            compose_images([_img((220, 30, 30))], preset)
        assert error.value.code == "invalid_source_count"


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
    assert len([k for k in ids if not k.startswith(("nws_sk_", "nws_c_"))]) == 192  # 27 hand-drawn + 165 theme designs
    assert len([k for k in ids if k.startswith("nws_c_")]) == 105  # Locket Gold by Naw collections + Ngoại lệ
    for pid in ids:
        out, mime, meta = compose_images([_img((20, 40, 230))] * len(pres[pid]["slots"]), pid)
        assert meta["slotCount"] == len(pres[pid]["slots"]), pid
        with Image.open(io.BytesIO(out)) as im:
            rgb = im.convert("RGB")
            assert rgb.size == tuple(pres[pid]["size"]), pid
            if pid.startswith("nws_sk_") or pres[pid]["slots"] == [[0, 0] + pres[pid]["size"]]:
                # quick sticker: photo fills the canvas, the sticker sits on top of it
                assert rgb.getpixel((5, 5))[2] > 180 and rgb.getpixel((5, 5))[0] < 80, pid
                assert any(not (c[2] > 180 and c[0] < 80) for c in rgb.resize((40, 40)).getdata()), pid
                continue
            for (x, y, w, h) in pres[pid]["slots"]:
                r, g, b = rgb.getpixel((x + w // 2, y + h // 2))
                assert b > 180 and r < 80, (pid, (r, g, b))
            # the decorated border is not the source colour
            w0, h0 = pres[pid]["size"]
            outside = [p for p in ((5, h0 // 2), (5, h0 - 5), (w0 // 2, h0 - 5), (w0 - 5, h0 // 2), (5, 5))
                       if not any(x <= p[0] < x + w and y <= p[1] < y + h for x, y, w, h in pres[pid]["slots"])]
            r, g, b = rgb.getpixel(outside[0])
            assert abs(r - 20) + abs(g - 40) + abs(b - 230) > 30, (pid, (r, g, b))


def test_two_sources_fill_two_slot_photobooth_in_order():
    import json
    pres = json.load(open("assets/filters/render-presets.json"))["presets"]
    for pid in ("nws_pb2_couple", "nws_pb2_film", "nws_pb2_sky"):
        out, _, meta = compose_images([_img((230, 20, 20)), _img((20, 20, 230))], pid)
        assert meta == {"sourceImageCount": 2, "slotCount": 2}, pid
        with Image.open(io.BytesIO(out)) as im:
            rgb = im.convert("RGB")
            (x1, y1, w1, h1), (x2, y2, w2, h2) = pres[pid]["slots"]
            assert rgb.getpixel((x1 + w1 // 2, y1 + h1 // 2))[0] > 180, pid
            assert rgb.getpixel((x2 + w2 // 2, y2 + h2 // 2))[2] > 180, pid


def test_wrong_source_count_for_two_slots_rejected():
    import pytest
    with pytest.raises(CompositionError):
        compose_images([_img((1, 1, 1))] * 4, "nws_pb2_couple")


def test_three_sources_fill_three_slot_photobooth_in_order():
    """PB05/PB06: three different photos land in their own slot, in order, none duplicated."""
    import json
    pres = json.load(open("assets/filters/render-presets.json"))["presets"]
    colours = [(230, 20, 20), (20, 200, 20), (20, 20, 230)]
    three = [pid for pid, p in pres.items() if len(p["slots"]) == 3]
    assert len([p for p in three if not p.startswith("cf_")]) == 77  # 58 + 19 collection designs (owner cf_* vary)
    for pid in three:
        out, _, meta = compose_images([_img(c) for c in colours], pid)
        assert meta == {"sourceImageCount": 3, "slotCount": 3}, pid
        with Image.open(io.BytesIO(out)) as im:
            rgb = im.convert("RGB")
            for (x, y, w, h), c in zip(pres[pid]["slots"], colours):
                got = rgb.getpixel((x + w // 2, y + h // 2))
                assert max(range(3), key=lambda i: got[i]) == max(range(3), key=lambda i: c[i]), (pid, got)


def test_two_sources_rejected_for_three_slots():
    """PB07: never silently duplicate photos to fill a multi-photo booth."""
    import pytest
    from backend.composition import CompositionError
    with pytest.raises(CompositionError):
        compose_images([_img((1, 2, 3)), _img((4, 5, 6))], "nws_pb3_film")


def test_thirty_or_more_presets_per_photo_count():
    """Spec section 7: at least 30 designs for each of 1, 2, 3 and 4 photos."""
    import json
    from collections import Counter
    pres = json.load(open("assets/filters/render-presets.json"))["presets"]
    counts = Counter(len(p["slots"]) for p in pres.values())
    assert all(counts[n] >= 30 for n in (1, 2, 3, 4)), counts


def test_slanted_messi_windows_keep_all_four_photos():
    import cv2
    import json
    import numpy as np
    preset_id = "cf_than_tuong_messi"
    preset = json.loads(open("assets/filters/render-presets.json").read())["presets"][preset_id]
    colors = [(210, 20, 15), (25, 200, 20), (15, 20, 190), (200, 200, 20)]
    data, _, _ = compose_images([_img(c) for c in colors], preset_id)
    with Image.open(preset["asset"]) as overlay, Image.open(io.BytesIO(data)) as output:
        alpha = np.asarray(overlay.getchannel("A"))
        pixels = np.asarray(output.convert("RGB"))
        _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha < 128).astype("uint8"), connectivity=4)
        for slot, color in zip(preset["slots"], colors):
            label = next(i for i, stat in enumerate(stats) if list(stat[:4]) == slot)
            assert np.all(pixels[(labels == label) & (alpha == 0)] == color)


def test_ocean_photo_edges_use_the_correct_source():
    import json
    import cv2
    import numpy as np
    preset = json.loads(open("assets/filters/render-presets.json").read())["presets"]["nws_c_beo_ocean"]
    colours = [(210, 20, 15), (25, 200, 20)]
    data, _, _ = compose_images([_img(c) for c in colours], "nws_c_beo_ocean")
    with Image.open(preset["asset"]) as overlay, Image.open(io.BytesIO(data)) as output:
        alpha = np.asarray(overlay.getchannel("A"))
        labels = cv2.connectedComponents((alpha < 128).astype("uint8"), connectivity=4)[1]
        pixels = np.asarray(output.convert("RGB"))
        for (x,y,w,h), colour in zip(preset["slots"], colours):
            label = labels[y+h//2, x+w//2]
            assert label and np.all(pixels[(labels == label) & (alpha == 0)] == colour)
