"""NawStore Studio (spec section 10): auth, overview, test lab, draft validation."""
import base64
import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("APP_ACCESS_TOKEN", "test-token-abcdefghijklmnop")
os.environ.setdefault("DATA_DIR", "/tmp/nawstore-test-generated")

import app as appmod  # noqa: E402

PW = "studio-secret-0123456789"
ADMIN = {"Authorization": "Bearer " + PW}


def _data_url(color, size=(400, 500), fmt="JPEG"):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, fmt)
    mime = "image/jpeg" if fmt == "JPEG" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(appmod, "STUDIO_TOKEN", PW)
    appmod._studio_fails.clear()
    appmod._times.clear()
    appmod._in_flight = 0
    return TestClient(appmod.app)


def test_studio_disabled_without_token(monkeypatch):
    monkeypatch.setattr(appmod, "STUDIO_TOKEN", "")
    r = TestClient(appmod.app).get("/studio/api/overview", headers=ADMIN)
    assert r.status_code == 503 and r.json()["error"]["code"] == "studio_disabled"


def test_page_has_no_secret_and_strict_headers(client):
    r = client.get("/studio")
    assert r.status_code == 200 and PW not in r.text and "NawStore Studio" in r.text
    assert r.headers["x-frame-options"] == "DENY" and "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_wrong_password_then_lockout(client):
    for _ in range(10):
        assert client.get("/studio/api/overview", headers={"Authorization": "Bearer nope"}).status_code == 401
    r = client.get("/studio/api/overview", headers=ADMIN)
    assert r.status_code == 429 and r.json()["error"]["code"] == "studio_locked"


def test_overview_counts(client):
    ov = client.get("/studio/api/overview", headers=ADMIN).json()
    assert all(ov["photobooth"][n] >= 30 for n in "1234")
    assert ov["photoboothTotal"] >= 120
    assert any(g["id"] == "group_camera" for g in ov["groups"])


def test_lab_compose_three_photos_in_order(client):
    colours = [(230, 20, 20), (20, 200, 20), (20, 20, 230)]
    r = client.post("/studio/api/test", headers=ADMIN,
                    json={"mode": "compose", "presetId": "nws_t_korea_3r", "images": [_data_url(c) for c in colours]})
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    import json
    slots = json.load(open("assets/filters/render-presets.json"))["presets"]["nws_t_korea_3r"]["slots"]
    with Image.open(io.BytesIO(r.content)) as im:
        rgb = im.convert("RGB")
        for (x, y, w, h), c in zip(slots, colours):
            got = rgb.getpixel((x + w // 2, y + h // 2))
            assert max(range(3), key=lambda i: got[i]) == max(range(3), key=lambda i: c[i])


def test_lab_local_camera_filter(client):
    r = client.post("/studio/api/test", headers=ADMIN,
                    json={"mode": "filter", "effectId": "nws_cam_vhs", "images": [_data_url((120, 90, 200))]})
    assert r.status_code == 200 and r.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_lab_rejects_non_image(client):
    r = client.post("/studio/api/test", headers=ADMIN,
                    json={"mode": "filter", "effectId": "nws_cam_vhs", "images": ["data:image/png;base64,aGVsbG8="]})
    assert r.status_code == 415


def _overlay(size, slots, cover_first=False):
    im = Image.new("RGBA", size, (30, 30, 30, 255))
    d = ImageDraw.Draw(im)
    for i, (x, y, w, h) in enumerate(slots):
        if not (cover_first and i == 0):
            d.rectangle((x, y, x + w - 1, y + h - 1), fill=(0, 0, 0, 0))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def test_draft_valid_package(client):
    slots = [[60, 230, 425, 800], [515, 230, 425, 800]]
    r = client.post("/studio/api/draft", headers=ADMIN,
                    json={"id": "nws_draft_test_2s", "name": "Thử 2 ảnh", "slots": slots, "overlay": _overlay((1000, 1250), slots)})
    body = r.json()
    assert r.status_code == 200 and body["ok"], body
    assert body["manifest"]["nws_draft_test_2s"]["kind"] == "photobooth"
    assert body["preview"].startswith("data:image/png;base64,")


def test_draft_catches_opaque_slot_overlap_and_duplicate_id(client):
    slots = [[60, 230, 425, 800], [400, 230, 425, 800]]
    r = client.post("/studio/api/draft", headers=ADMIN,
                    json={"id": "nws_t_korea_2s", "name": "x", "slots": slots, "overlay": _overlay((1000, 1250), slots, cover_first=True)})
    errs = " ".join(r.json()["errors"])
    assert not r.json()["ok"]
    assert "đã tồn tại" in errs and "chồng" in errs and "trong suốt" in errs


def test_delivery_diagnostic_auth_and_real_store(client, monkeypatch, tmp_path):
    from backend.storage import FileImageStore
    monkeypatch.setattr(appmod, "store", FileImageStore(tmp_path))
    appmod._local_times.clear()
    appmod._ai_in_flight = 0
    denied = client.post("/studio/api/delivery-test", json={})
    assert denied.status_code == 401
    response = client.post("/studio/api/delivery-test", headers=ADMIN, json={})
    assert response.status_code == 200, response.text
    body = response.json()
    head = client.head(body["path"])
    result = client.get(body["path"])
    assert head.status_code == result.status_code == 200
    assert int(head.headers["content-length"]) == body["bytes"] == len(result.content)
    with Image.open(io.BytesIO(result.content)) as img:
        assert img.size == (320, 320)
        assert img.getpixel((0, 0)) == (30, 160, 210)
