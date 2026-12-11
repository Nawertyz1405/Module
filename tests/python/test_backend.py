"""Backend contract tests for NawStore Locket.

Network and the Gemini provider are mocked so no key is used and no real
request is made. These assert the HTTP contract the Shadowrocket client relies
on: status codes, error codes, output URL shape, and real pixel output.
"""
import importlib
import base64
import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image

os.environ.setdefault("GEMINI_API_KEY", "test-key")
os.environ.setdefault("APP_ACCESS_TOKEN", "test-token-abcdefghijklmnop")
os.environ.setdefault("DATA_DIR", "/tmp/nawstore-test-generated")

import app as appmod  # noqa: E402
from backend import net, gemini  # noqa: E402

AUTH = {"Authorization": "Bearer " + os.environ["APP_ACCESS_TOKEN"]}
IMG = "https://firebasestorage.googleapis.com/v0/b/x/o/photo.jpg?alt=media"


def _png_bytes(color=(200, 120, 80), size=(512, 512)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def _jpeg_bytes(color=(80, 160, 200), size=(600, 800)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):
    def fake_validate(url, hosts, timeout=3):
        return net.validate_input_url.__wrapped__ if False else _FakeUrl(url)

    class _FakeUrl:
        def __init__(self, url):
            self.url, self.host, self.path, self.query, self.addresses = url, "firebasestorage.googleapis.com", "/", "", ("1.1.1.1",)

    monkeypatch.setattr(net, "validate_input_url", lambda url, hosts, timeout=3: _FakeUrl(url))
    monkeypatch.setattr(net, "download_image", lambda url, **k: (_jpeg_bytes(), "image/jpeg"))
    monkeypatch.setattr(gemini, "edit_image", lambda *a, **k: (_png_bytes((10, 220, 90)), "image/png"))
    # Reset shared rate-limit / concurrency state so tests are independent.
    appmod._times.clear()
    appmod._local_times.clear()
    appmod._in_flight = 0
    appmod._ai_in_flight = 0
    return TestClient(appmod.app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] and body["compositionConfigured"] and body["configured"]


def test_edit_happy_path(client):
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "make it a watercolor"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["expiresInSeconds"] > 0
    import re
    m = re.search(r"/images/([A-Za-z0-9_-]{24,128}\.png)$", body["outputUrl"])
    assert m, body["outputUrl"]
    # the generated image is served and is a real PNG
    got = client.get("/images/" + m.group(1))
    assert got.status_code == 200 and got.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(got.content)) as im:
        assert im.format == "PNG" and im.size[0] > 0
    # md5 of the exact served bytes, so callers can keep a moment's md5 field in step
    import base64 as _b64, hashlib as _hl
    assert body["bytes"] == len(got.content)
    assert body["md5Hex"] == _hl.md5(got.content).hexdigest()
    assert body["md5"] == _b64.b64encode(_hl.md5(got.content).digest()).decode("ascii")


def test_edit_requires_auth(monkeypatch, client):
    r = client.post("/v1/images/edit", json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_edit_invalid_input(client):
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_input"


def test_edit_invalid_content_type(client):
    r = client.post("/v1/images/edit", headers={**AUTH, "Content-Type": "text/plain"}, data="hello")
    assert r.status_code == 415 and r.json()["error"]["code"] == "invalid_content_type"


def test_edit_invalid_json(client):
    r = client.post("/v1/images/edit", headers={**AUTH, "Content-Type": "application/json"}, data="{bad")
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_json"


def test_edit_provider_blocked(client, monkeypatch):
    def blocked(*a, **k):
        raise gemini.ProviderError("generation_blocked", "nope")
    monkeypatch.setattr(gemini, "edit_image", blocked)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "generation_blocked"


def test_edit_provider_rate_limited(client, monkeypatch):
    def limited(*a, **k):
        raise gemini.ProviderError("provider_rate_limited", "429")
    monkeypatch.setattr(gemini, "edit_image", limited)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "provider_rate_limited"


def test_edit_download_failed(client, monkeypatch):
    def fail(url, **k):
        raise net.DownloadError("image_download_failed", "boom")
    monkeypatch.setattr(net, "download_image", fail)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 502 and r.json()["error"]["code"] == "image_download_failed"


def test_compose_single_source_four_slots(client):
    r = client.post("/v1/images/compose", headers=AUTH, json={"presetId": "photobooth_4cut", "imageUrl": IMG})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_source_count"


def test_compose_four_sources(client):
    r = client.post("/v1/images/compose", headers=AUTH,
                    json={"presetId": "photobooth_4cut", "imageUrls": [IMG, IMG, IMG, IMG]})
    assert r.status_code == 200, r.text
    assert r.json()["sourceImageCount"] == 4 and r.json()["slotCount"] == 4


def test_compose_single_frame(client):
    r = client.post("/v1/images/compose", headers=AUTH, json={"presetId": "frame_classic_pb", "imageUrl": IMG})
    assert r.status_code == 200, r.text
    assert r.json()["slotCount"] == 1


def test_compose_alias(client):
    r = client.post("/v1/images/compose", headers=AUTH, json={"presetId": "pb_strawberry", "imageUrls": [IMG] * 4})
    assert r.status_code == 200, r.text
    assert r.json()["slotCount"] == 4


def test_compose_unknown_preset(client):
    r = client.post("/v1/images/compose", headers=AUTH, json={"presetId": "does_not_exist", "imageUrl": IMG})
    assert r.status_code == 400 and r.json()["error"]["code"] in ("unknown_preset", "invalid_composition")


def test_compose_bad_count(client):
    r = client.post("/v1/images/compose", headers=AUTH,
                    json={"presetId": "photobooth_4cut", "imageUrls": [IMG, IMG]})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_source_count"
    r = client.post("/v1/images/compose", headers=AUTH,
                    json={"presetId": "photobooth_4cut", "imageUrls": [IMG, IMG, IMG]})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_source_count"
    r = client.post("/v1/images/compose", headers=AUTH,
                    json={"presetId": "photobooth_4cut", "imageUrls": [IMG] * 5})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_input"


def test_compose_both_fields(client):
    r = client.post("/v1/images/compose", headers=AUTH,
                    json={"presetId": "photobooth_4cut", "imageUrl": IMG, "imageUrls": [IMG]})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_input"


def test_image_not_found(client):
    r = client.get("/images/" + "a" * 48 + ".png")
    assert r.status_code == 404 and r.json()["error"]["code"] == "image_not_found"


def test_method_not_allowed(client):
    r = client.get("/v1/images/edit")
    assert r.status_code == 405


# --------------------------------------------- /generateFilteredImage (307 target)
# Locket re-POSTs its own generateFilteredImage body here after the client's 307.
# Success is a Firebase-callable envelope: HTTP 200, status 200 inside result, with
# the output URL under many aliases. Failure is HTTP 200 with an error status inside.
GFI = "/generateFilteredImage?k=" + os.environ["APP_ACCESS_TOKEN"]


def _gfi_ok(r):
    assert r.status_code == 200, r.text
    res = r.json()["result"]
    assert res["status"] == 200 and "errors" not in res
    import re
    for f in ("outputUrl", "url", "imageUrl", "image_url", "mediaUrl"):
        assert re.search(r"/images/[A-Za-z0-9_-]{24,128}\.jpg$", res[f]), (f, res[f])
    # every alias points at the same hosted image, and data mirrors it
    assert len({res[f] for f in ("outputUrl", "url", "imageUrl")}) == 1
    assert res["data"]["url"] == res["url"]
    return res["url"].rsplit("/", 1)[-1]


def test_gfi_requires_token(client):
    r = client.post("/generateFilteredImage?k=wrong", json={"data": {"image_url": IMG, "filter_id": "golden_hour"}})
    assert r.status_code == 200, r.text
    assert r.json()["result"]["status"] == 401 and r.json()["result"]["errors"] == ["unauthorized"]


def test_gfi_missing_token(client):
    r = client.post("/generateFilteredImage", json={"data": {"image_url": IMG, "filter_id": "golden_hour"}})
    assert r.json()["result"]["status"] == 401


def test_gfi_local_filter(client):
    # data-wrapped body, snake_case fields — exactly what Locket's callable sends.
    r = client.post(GFI, json={"data": {"image_url": IMG, "filter_id": "golden_hour"}})
    name = _gfi_ok(r)
    got = client.get("/images/" + name)
    assert got.status_code == 200 and got.headers["content-type"] == "image/jpeg"


def test_gfi_streaming_callable_gets_sse(client):
    # Locket calls the callable with Accept: text/event-stream; answer with one SSE result event.
    r = client.post(GFI, json={"data": {"image_url": IMG, "filter_id": "golden_hour"}},
                    headers={"Accept": "text/event-stream"})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.text.startswith("data: ") and r.text.endswith("\n\n")
    import json as _json, re
    evt = _json.loads(r.text[6:].strip())
    assert re.search(r"/images/[a-f0-9]{48}\.jpg$", evt["result"]["outputUrl"])


def test_gfi_fortune(client):
    r = client.post(GFI, json={"data": {"image_url": IMG, "filter_id": "nws_boi_tarot"}})
    _gfi_ok(r)


def test_gfi_ai_effect_via_prompt(client):
    # No local id: a free-form prompt drives the (mocked) generative provider.
    r = client.post(GFI, json={"data": {"image_url": IMG, "prompt": "make it a watercolor painting"}})
    _gfi_ok(r)


def test_gfi_unwrapped_body(client):
    # Some callers send the fields at the top level, not under "data".
    r = client.post(GFI, json={"imageUrl": IMG, "filterId": "nws_bw_noir"})
    _gfi_ok(r)


def test_gfi_photobooth_four_sources(client):
    r = client.post(GFI, json={"data": {"image_urls": [IMG, IMG, IMG, IMG], "filter_id": "photobooth_4cut"}})
    res = _gfi_ok(r)  # noqa: F841


def test_gfi_photobooth_single_photo_fills_every_slot(client):
    # Locket's camera sends ONE image_url even for a Photobooth layout (Locket's data.image_url).
    for preset in ("photobooth_4cut", "nws_pb2_couple"):
        r = client.post(GFI, json={"data": {"image_url": IMG, "filter_id": preset, "prompt": preset}})
        _gfi_ok(r)


BOOTH = GFI + "&d=" + "ab" * 16


def _shot(client, n, fid="photobooth_4cut", d=BOOTH):
    url = IMG.replace("photo.jpg", f"shot{n}.jpg")
    r = client.post(d, json={"data": {"image_url": url, "filter_id": fid, "prompt": fid}})
    assert r.status_code == 200, r.text
    res = r.json()["result"]
    assert res["status"] == 200 and "errors" not in res
    return res["outputUrl"]


def test_booth_multi_shot_cards_then_composed_frame(client):
    # 4-photo layout: one photo per capture. Shots 1-3 get the "Đã chụp k/4" card,
    # the 4th returns the composed frame.
    for k in (1, 2, 3):
        out = _shot(client, k)
        assert out.endswith(f"/booth/shot_{k}_of_4.jpg"), out
        card = client.get("/booth/" + out.rsplit("/", 1)[-1])
        assert card.status_code == 200 and card.headers["content-type"] == "image/jpeg"
    final = _shot(client, 4)
    assert "/images/" in final and final.endswith(".jpg")
    # swiping back to the frame on the same last photo re-shows that result
    assert _shot(client, 4) == final
    # the next capture starts a new session
    assert _shot(client, 5).endswith("/booth/shot_1_of_4.jpg")


def test_booth_same_photo_again_does_not_count_twice(client):
    d = GFI + "&d=" + "cd" * 16
    assert _shot(client, 1, d=d).endswith("shot_1_of_4.jpg")
    assert _shot(client, 1, d=d).endswith("shot_1_of_4.jpg")  # swipe over filters on the same photo
    assert _shot(client, 2, d=d).endswith("shot_2_of_4.jpg")


def test_booth_switching_frame_restarts(client):
    d = GFI + "&d=" + "ef" * 16
    assert _shot(client, 1, d=d).endswith("shot_1_of_4.jpg")
    assert _shot(client, 2, d=d).endswith("shot_2_of_4.jpg")
    # picked another frame mid-session: start over from 1
    assert _shot(client, 3, fid="nws_pb2_couple", d=d).endswith("shot_1_of_2.jpg")
    assert "/images/" in _shot(client, 4, fid="nws_pb2_couple", d=d)


def test_booth_sessions_are_per_phone(client):
    a, b = GFI + "&d=" + "11" * 16, GFI + "&d=" + "22" * 16
    assert _shot(client, 1, d=a).endswith("shot_1_of_4.jpg")
    assert _shot(client, 1, d=b).endswith("shot_1_of_4.jpg")
    assert _shot(client, 2, d=a).endswith("shot_2_of_4.jpg")


def test_booth_card_route_rejects_other_names(client):
    assert client.get("/booth/locked.jpg").status_code == 404
    assert client.get("/booth/..%2Fapp.py").status_code == 404


def test_gfi_compose_single_frame(client):
    r = client.post(GFI, json={"data": {"image_url": IMG, "filter_id": "frame_classic_pb"}})
    _gfi_ok(r)


def test_gfi_image_missing(client):
    r = client.post(GFI, json={"data": {"filter_id": "golden_hour"}})
    assert r.json()["result"]["status"] == 400 and r.json()["result"]["errors"] == ["image_missing"]


def test_gfi_invalid_image_array(client):
    r = client.post(GFI, json={"data": {"image_urls": [IMG] * 5, "filter_id": "photobooth_4cut"}})
    assert r.json()["result"]["status"] == 400


def test_gfi_photobooth_wrong_count(client):
    r = client.post(GFI, json={"data": {"image_urls": [IMG, IMG], "filter_id": "photobooth_4cut"}})
    assert r.json()["result"]["status"] == 400
    assert r.json()["result"]["errors"] == ["invalid_source_count"]


def test_gfi_download_failure_is_enveloped(client, monkeypatch):
    def fail(url, **k):
        raise net.DownloadError("image_download_failed", "boom")
    monkeypatch.setattr(net, "download_image", fail)
    r = client.post(GFI, json={"data": {"image_url": IMG, "prompt": "x"}})
    assert r.status_code == 200
    assert r.json()["result"]["status"] == 502 and r.json()["result"]["errors"] == ["image_download_failed"]


def test_edit_falls_back_to_next_model(client, monkeypatch):
    calls = []

    def flaky(key, model, *a, **k):
        calls.append(model)
        if model == "first-model":
            raise gemini.ProviderError("provider_rate_limited", "quota")
        return _png_bytes((5, 5, 250)), "image/png"
    monkeypatch.setattr(appmod, "IMAGE_MODELS", ["first-model", "second-model"])
    monkeypatch.setattr(gemini, "edit_image", flaky)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 200, r.text
    assert calls == ["first-model", "second-model"]


def test_edit_safety_block_does_not_fall_back(client, monkeypatch):
    calls = []

    def blocked(key, model, *a, **k):
        calls.append(model)
        raise gemini.ProviderError("generation_blocked", "no")
    monkeypatch.setattr(appmod, "IMAGE_MODELS", ["first-model", "second-model"])
    monkeypatch.setattr(gemini, "edit_image", blocked)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "x"})
    assert r.status_code == 422 and calls == ["first-model"]


def test_local_filter_runs_without_provider(client, monkeypatch):
    def must_not_call(*a, **k):
        raise AssertionError("Gemini must not be called for a local filter")
    monkeypatch.setattr(gemini, "edit_image", must_not_call)
    monkeypatch.setattr(appmod, "API_KEY", "")  # works even with no AI key
    r = client.post("/v1/images/edit", headers=AUTH,
                    json={"imageUrl": IMG, "prompt": "watercolor", "effectId": "watercolor_art"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["processing"] == "filter" and body["effectId"] == "watercolor_art"


def test_every_local_filter_produces_a_new_png():
    from backend import filters
    src = _jpeg_bytes((120, 90, 60), (640, 480))
    for effect in filters.LOCAL_FILTERS:
        out = filters.apply(effect, src)
        with Image.open(io.BytesIO(out)) as im:
            assert im.format == "PNG" and im.size == (640, 480), effect


def test_generative_effect_without_key_is_not_configured(client, monkeypatch):
    monkeypatch.setattr(appmod, "API_KEY", "")
    r = client.post("/v1/images/edit", headers=AUTH,
                    json={"imageUrl": IMG, "prompt": "add a pirate hat", "effectId": "pirate_hat"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "not_configured"


def test_invalid_effect_id_rejected(client):
    r = client.post("/v1/images/edit", headers=AUTH,
                    json={"imageUrl": IMG, "prompt": "x", "effectId": "../etc"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_input"


# ---------------------------------------------------------------- Cloudflare
from backend import cloudflare  # noqa: E402

CF_ACC = "0123456789abcdef0123456789abcdef"


def _enable_cf(monkeypatch):
    monkeypatch.setattr(appmod, "CF_ACCOUNT_ID", CF_ACC)
    monkeypatch.setattr(appmod, "CF_API_TOKEN", "cf-test-token")


def test_cloudflare_is_tried_first(client, monkeypatch):
    _enable_cf(monkeypatch)
    calls = []
    monkeypatch.setattr(cloudflare, "edit_image", lambda *a, **k: calls.append("cf") or (_png_bytes((1, 2, 3)), "image/png"))
    monkeypatch.setattr(gemini, "edit_image", lambda *a, **k: calls.append("gemini") or (_png_bytes(), "image/png"))
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "add a hat", "effectId": "stk_hat"})
    assert r.status_code == 200 and r.json()["processing"] == "ai"
    assert calls == ["cf"]
    assert client.get("/health").json()["providers"][0] == "cloudflare"


def test_cloudflare_quota_falls_back_to_gemini(client, monkeypatch):
    _enable_cf(monkeypatch)
    calls = []

    def cf_limited(*a, **k):
        calls.append("cf")
        raise gemini.ProviderError("provider_rate_limited", "daily allocation")
    monkeypatch.setattr(cloudflare, "edit_image", cf_limited)
    monkeypatch.setattr(gemini, "edit_image", lambda *a, **k: calls.append("gemini") or (_png_bytes(), "image/png"))
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "add a hat"})
    assert r.status_code == 200 and calls[:2] == ["cf", "gemini"]


def test_all_providers_exhausted_reports_429(client, monkeypatch):
    _enable_cf(monkeypatch)

    def limited(*a, **k):
        raise gemini.ProviderError("provider_rate_limited", "quota")
    monkeypatch.setattr(cloudflare, "edit_image", limited)
    monkeypatch.setattr(gemini, "edit_image", limited)
    r = client.post("/v1/images/edit", headers=AUTH, json={"imageUrl": IMG, "prompt": "add a hat"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "provider_rate_limited"


def test_cloudflare_adapter_builds_multipart_and_decodes(monkeypatch):
    import base64 as b64
    seen = {}

    class _Res:
        headers = {"Content-Type": "application/json"}
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return ('{"success":true,"result":{"image":"%s"}}' % b64.b64encode(_png_bytes()).decode()).encode()

    class _Opener:
        def open(self, req, timeout):
            seen["url"], seen["body"], seen["ctype"] = req.full_url, req.data, req.headers["Content-type"]
            seen["auth"] = req.headers["Authorization"]
            return _Res()
    monkeypatch.setattr(cloudflare, "_no_redirect_opener", lambda: _Opener())
    out, mime = cloudflare.edit_image(CF_ACC, "tok", "@cf/black-forest-labs/flux-2-klein-4b",
                                      (_jpeg_bytes(size=(1200, 1600)), "image/jpeg"), "add a hat")
    assert Image.open(io.BytesIO(out)).format == "PNG"
    assert seen["url"].endswith(f"/accounts/{CF_ACC}/ai/run/@cf/black-forest-labs/flux-2-klein-4b")
    assert seen["auth"] == "Bearer tok" and seen["ctype"].startswith("multipart/form-data; boundary=")
    assert b'name="input_image_0"; filename="input.jpg"' in seen["body"]
    assert b'name="width"\r\n\r\n576' in seen["body"] and b'name="height"\r\n\r\n768' in seen["body"]


def test_cloudflare_adapter_rejects_bad_account():
    with pytest.raises(gemini.ProviderError):
        cloudflare.edit_image("not-an-id", "tok", "@cf/x/y", (_jpeg_bytes(), "image/jpeg"), "p")


def test_edit_chain_respects_deadline(monkeypatch):
    """AI05: the provider chain stops within the whole-request budget instead of
    trying every Gemini model for 90s each while the iPhone has already given up."""
    import time as _t
    import app as appmod
    from backend import gemini
    calls = []

    def slow(*a, timeout=None, **k):
        calls.append(timeout)
        raise gemini.ProviderError("provider_unavailable", "slow")
    monkeypatch.setattr(appmod, "EDIT_DEADLINE", 4)
    monkeypatch.setattr(appmod, "_download", lambda url: (b"x", "image/png"))
    monkeypatch.setattr(appmod, "providers", lambda: ["gemini"])
    monkeypatch.setattr(appmod, "IMAGE_MODELS", ["m1", "m2", "m3", "m4"])
    monkeypatch.setattr(gemini, "edit_image", lambda *a, timeout=None, **k: (_t.sleep(1.2), slow(timeout=timeout))[1])
    t0 = _t.monotonic()
    try:
        appmod._do_edit("https://firebasestorage.googleapis.com/x.png", "glasses", None)
    except appmod.ApiError as e:
        assert e.code == "provider_unavailable"
    assert _t.monotonic() - t0 < 4.5
    assert all(t is None or t <= 4 for t in calls)
    assert len(calls) < 4


def test_local_filter_has_separate_budget(client, monkeypatch):
    monkeypatch.setattr(appmod, "RATE_LIMIT", 1)
    monkeypatch.setattr(appmod, "LOCAL_RATE_LIMIT", 2)
    appmod._rate_gate()
    appmod._release()
    payload = {"imageUrl": IMG, "prompt": "watercolor", "effectId": "watercolor_art"}
    for _ in range(2):
        response = client.post("/v1/images/edit", headers=AUTH, json=payload)
        assert response.status_code == 200, response.text
    response = client.post("/v1/images/edit", headers=AUTH, json=payload)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "backend_rate_limited"


def test_local_slot_reserved_and_shared_capacity_preserved(client, monkeypatch):
    monkeypatch.setattr(appmod, "MAX_CONCURRENT", 2)
    appmod._rate_gate()
    try:
        with pytest.raises(appmod.ApiError) as error:
            appmod._rate_gate()
        assert error.value.code == "backend_busy"
        appmod._rate_gate(local=True)
        try:
            with pytest.raises(appmod.ApiError) as error:
                appmod._rate_gate(local=True)
            assert error.value.code == "backend_busy"
        finally:
            appmod._release(local=True)
    finally:
        appmod._release()
    assert appmod._in_flight == appmod._ai_in_flight == 0


def test_local_budget_does_not_consume_ai_budget(client, monkeypatch):
    monkeypatch.setattr(appmod, "RATE_LIMIT", 1)
    monkeypatch.setattr(appmod, "LOCAL_RATE_LIMIT", 1)
    appmod._rate_gate(local=True)
    appmod._release(local=True)
    appmod._rate_gate()
    appmod._release()
    with pytest.raises(appmod.ApiError) as error:
        appmod._rate_gate()
    assert error.value.code == "backend_rate_limited"


def test_photobooth_still_available_when_ai_budget_exhausted(client, monkeypatch):
    monkeypatch.setattr(appmod, "RATE_LIMIT", 1)
    monkeypatch.setattr(appmod, "LOCAL_RATE_LIMIT", 2)
    appmod._rate_gate()
    appmod._release()
    for _ in range(2):
        response = client.post("/v1/images/compose", headers=AUTH,
                               json={"presetId": "photobooth_4cut", "imageUrls": [IMG] * 4})
        assert response.status_code == 200, response.text
        assert response.json()["slotCount"] == 4
    response = client.post("/v1/images/compose", headers=AUTH,
                           json={"presetId": "photobooth_4cut", "imageUrls": [IMG] * 4})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "backend_rate_limited"


def test_compose_reuses_download_only_within_request(client, monkeypatch):
    calls = []
    def download(url, **kwargs):
        calls.append(url.url)
        return _jpeg_bytes(), "image/jpeg"
    monkeypatch.setattr(net, "download_image", download)
    payload = {"presetId": "photobooth_4cut", "imageUrls": [IMG] * 4}
    for _ in range(2):
        response = client.post("/v1/images/compose", headers=AUTH, json=payload)
        assert response.status_code == 200, response.text
        assert response.json()["sourceImageCount"] == 4
    assert calls == [IMG, IMG]


@pytest.mark.parametrize("limit", [500, 1000])
def test_high_local_rate_budget_can_be_configured(client, monkeypatch, limit):
    monkeypatch.setenv("LOCAL_RATE_LIMIT_PER_MINUTE", str(limit))
    assert appmod._int_env("LOCAL_RATE_LIMIT_PER_MINUTE", 30, 1, 1000) == limit
    monkeypatch.setattr(appmod, "LOCAL_RATE_LIMIT", limit)
    monkeypatch.setattr(appmod.time, "monotonic", lambda: 100.0)
    # This exercises only admission accounting, not image-processing throughput.
    for _ in range(limit):
        appmod._rate_gate(local=True)
        appmod._release(local=True)
    with pytest.raises(appmod.ApiError) as error:
        appmod._rate_gate(local=True)
    assert error.value.code == "backend_rate_limited"
    assert appmod._in_flight == 0
    assert len(appmod._times) == 0


def test_compose_queue_cancellation_frees_place_and_fifo_resumes(client, monkeypatch):
    import asyncio

    async def scenario():
        monkeypatch.setattr(appmod, "MAX_CONCURRENT", 1)
        monkeypatch.setattr(appmod, "COMPOSE_QUEUE_SIZE", 2)
        appmod._rate_gate(local=True)
        first = asyncio.create_task(appmod._admit_compose())
        second = asyncio.create_task(appmod._admit_compose())
        await asyncio.sleep(0)
        with pytest.raises(appmod.ApiError) as exc:
            await appmod._admit_compose()
        assert exc.value.code == "queue_full"
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        appmod._release(local=True)
        await asyncio.wait_for(second, 1)
        assert not appmod._compose_waiters
        assert appmod._in_flight == 1
        appmod._release(local=True)

    asyncio.run(scenario())


def test_result_head_matches_get(client):
    from urllib.parse import urlsplit
    response = client.post("/v1/images/edit", headers=AUTH,
                           json={"imageUrl": IMG, "prompt": "make it a watercolor"})
    assert response.status_code == 200, response.text
    path = urlsplit(response.json()["outputUrl"]).path
    head = client.head(path)
    got = client.get(path)
    assert head.status_code == got.status_code == 200
    assert head.content == b""
    assert head.headers["content-type"] == got.headers["content-type"] == "image/png"
    assert int(head.headers["content-length"]) == len(got.content)
    assert head.headers["cache-control"] == "no-store"
    assert client.head("/images/" + "z" * 48 + ".png").status_code == 404


# --- POST /v1/images/process (apply-on-send, Plan B) ---------------------------

def test_process_local_filter_returns_jpeg(client):
    r = client.post("/v1/images/process", headers={**AUTH, "X-Naw-Effect": "golden_hour"},
                    content=_jpeg_bytes())
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "image/jpeg"
    assert r.headers["cache-control"] == "no-store"
    with Image.open(io.BytesIO(r.content)) as im:
        assert im.format == "JPEG" and im.width > 0


def test_process_ai_prompt_returns_jpeg(client):
    prompt = base64.b64encode("biến thành tranh anime".encode("utf-8")).decode()
    r = client.post("/v1/images/process", headers={**AUTH, "X-Naw-Prompt": prompt},
                    content=_jpeg_bytes())
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "image/jpeg"


def test_process_requires_effect_or_prompt(client):
    r = client.post("/v1/images/process", headers=AUTH, content=_jpeg_bytes())
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_input"


def test_process_requires_auth(client):
    r = client.post("/v1/images/process", headers={"X-Naw-Effect": "golden_hour"}, content=_jpeg_bytes())
    assert r.status_code == 401


def test_process_rejects_non_image(client):
    r = client.post("/v1/images/process", headers={**AUTH, "X-Naw-Effect": "golden_hour"},
                    content=b"this is not an image")
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "invalid_image"
