"""Custom "Tạo diện mạo" prompts (AI02) and local camera filters."""
import io

import pytest
from PIL import Image

from backend import filters, looks


@pytest.mark.parametrize("vi,en", [
    ("Kính", "eyeglasses"),
    ("kính râm", "dark sunglasses"),
    ("Tóc hồng", "pastel pink hair"),
    ("đội mũ len", "a knitted beanie"),
    ("áo dài đỏ", "a traditional vietnamese ao dai red"),
])
def test_translate(vi, en):
    assert en.lower() in looks.translate(vi).lower()


def test_wrap_keeps_identity_and_original_text():
    out = looks.wrap("Kính")
    assert "eyeglasses" in out and "same face" in out and '"kính"' in out


def test_is_custom():
    assert looks.is_custom("Kính", None)
    assert looks.is_custom("glasses", None)
    assert not looks.is_custom("Kính", "stk_minecraft")
    long_catalog = "Turn the photo into a high quality watercolor painting with soft washes and paper texture."
    assert not looks.is_custom(long_catalog, None)


def _photo():
    im = Image.new("RGB", (320, 240))
    px = im.load()
    for x in range(320):
        for y in range(240):
            px[x, y] = (x % 256, y % 256, (x + y) % 256)
    buf = io.BytesIO()
    im.save(buf, "JPEG")
    return buf.getvalue()


@pytest.mark.parametrize("effect", sorted(k for k in filters.LOCAL_FILTERS if k.startswith("nws_cam_")))
def test_camera_filter_changes_pixels(effect):
    src = _photo()
    out = filters.apply(effect, src)
    with Image.open(io.BytesIO(out)) as a, Image.open(io.BytesIO(src)) as b:
        assert a.size == b.size
        diff = sum(abs(p - q) for p, q in zip(a.convert("RGB").tobytes()[::97], b.convert("RGB").tobytes()[::97]))
        assert diff > 1000, effect


def test_eighteen_camera_filters():
    assert len([k for k in filters.LOCAL_FILTERS if k.startswith("nws_cam_")]) == 18


def test_image_host_allowlist_suffixes():
    from backend import net
    ok = ["firebasestorage.googleapis.com", "locket-img.storage.googleapis.com",
          "locket-4252a.firebasestorage.app", "x.locketcamera.com"]
    bad = ["evil.com", "storage.googleapis.com.evil.com", "googleapis.com", "firebasestorage.app"]
    for h in ok:
        assert net.host_allowed(h, net.DEFAULT_HOSTS), h
    for h in bad:
        assert not net.host_allowed(h, net.DEFAULT_HOSTS), h
