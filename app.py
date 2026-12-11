"""NawStore Locket — AI effects, frames and Photobooth backend.

A single FastAPI app (Render start: ``uvicorn app:app``). It implements the
contract the Shadowrocket client scripts expect:

* ``GET  /health``                  configuration status
* ``POST /v1/images/edit``          {imageUrl, prompt}  -> Gemini edit
* ``POST /v1/images/compose``       {presetId, imageUrl|imageUrls} -> Pillow frame/Photobooth
* ``GET  /images/{name}``           short-lived generated image
* ``GET  /v1/diagnostics/models``   (auth) list Gemini models the key can use

Secrets come only from the environment. Generated images are random-named and
expire. Source photos are never written to disk.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
import re
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, suppress
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, HTMLResponse, PlainTextResponse
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from backend import cloudflare, filters, fortune, gemini, looks, net, studio
from backend.composition import CompositionError, compose_images, validate_composition_request
from backend.storage import FileImageStore, image_type

MIB = 1024 * 1024
MAX_PIXELS = 25_000_000

# ----------------------------------------------------------------------- config
def _int_env(name, default, lo, hi):
    v = os.getenv(name, "")
    if not v:
        return default
    try:
        n = int(v)
    except ValueError:
        return default
    return max(lo, min(hi, n))


API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
IMAGE_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image").split(",") if m.strip()]
IMAGE_MODEL = ",".join(IMAGE_MODELS)
# Giải Bài Tập reads the exercise with a text model (tried in order on quota errors).
TEXT_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_TEXT_MODEL", "gemini-3.5-flash-lite,gemini-3.5-flash,gemini-flash-latest").split(",") if m.strip()]
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip().lower()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
CF_IMAGE_MODEL = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-2-klein-4b").strip()
CF_IMAGE_FIELD = os.getenv("CF_IMAGE_FIELD", "input_image_0").strip() or "input_image_0"
ACCESS_TOKEN = os.getenv("APP_ACCESS_TOKEN", "").strip()
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
ALLOWED_HOSTS = tuple(h.strip().lower() for h in os.getenv(
    "INPUT_IMAGE_HOSTS", ",".join(net.DEFAULT_HOSTS)).split(",") if h.strip()) or net.DEFAULT_HOSTS
DATA_DIR = os.getenv("DATA_DIR", "/tmp/nawstore-generated")
IMAGE_TTL = _int_env("IMAGE_TTL_SECONDS", 900, 60, 86400)
RATE_LIMIT = _int_env("RATE_LIMIT_PER_MINUTE", 6, 1, 120)
LOCAL_RATE_LIMIT = _int_env("LOCAL_RATE_LIMIT_PER_MINUTE", 30, 1, 1000)
MAX_CONCURRENT = _int_env("MAX_CONCURRENT", 2, 1, 8)
MAX_BODY_BYTES = 32 * 1024
MAX_IMAGE_BYTES = 10 * MIB
PROVIDER_TIMEOUT = _int_env("PROVIDER_TIMEOUT_MS", 30000, 1000, 110000) / 1000
# Whole-request budget for the AI provider chain. The iPhone client waits 55s,
# so the backend must answer (success or a clear error) well before that.
EDIT_DEADLINE = _int_env("EDIT_DEADLINE_MS", 40000, 5000, 110000) / 1000
DOWNLOAD_TIMEOUT = _int_env("DOWNLOAD_TIMEOUT_MS", 8000, 1000, 15000) / 1000

if os.getenv("IMAGE_STORE", "file") == "r2":
    from backend.r2_storage import R2ImageStore
    store = R2ImageStore.from_env(IMAGE_TTL)
else:
    store = FileImageStore(DATA_DIR, IMAGE_TTL)
_state_lock = threading.Lock()
_times: deque[float] = deque()
_local_times: deque[float] = deque()
_in_flight = 0
_ai_in_flight = 0
_last_cleanup = 0.0
_compose_waiters = deque()
COMPOSE_QUEUE_SIZE = _int_env("COMPOSE_QUEUE_SIZE", 100, 1, 200)
COMPOSE_QUEUE_SECONDS = _int_env("COMPOSE_QUEUE_SECONDS", 8, 1, 15)

@asynccontextmanager
async def lifespan(application):
    async def clean_expired():
        while True:
            await run_in_threadpool(_maybe_cleanup)
            await asyncio.sleep(60)

    task = asyncio.create_task(clean_expired())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="NawStore Locket Backend", docs_url=None, redoc_url=None, lifespan=lifespan)


class ApiError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


log = logging.getLogger("nawstore")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("NAWSTORE %(message)s"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)
    log.propagate = False


def _url_error(value, e):
    """Log only the error code and the image host (never the URL, query or token)."""
    try:
        from urllib.parse import urlsplit
        host = (urlsplit(value).hostname or "?") if isinstance(value, str) else type(value).__name__
    except Exception:
        host = "?"
    log.info("image_url_rejected code=%s host=%s", e.code, host[:80])
    return ApiError(502 if e.code == "image_download_failed" else 400, e.code, str(e))


def _err(status, code, message, extra=None):
    if status >= 400:
        log.info("error status=%s code=%s", status, code)
    body = {"error": {"code": code, "message": message}}
    if extra:
        body.update(extra)
    return JSONResponse(body, status_code=status,
                        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def _origin(request: Request) -> str:
    if PUBLIC_BASE_URL:
        return PUBLIC_BASE_URL
    proto = request.headers.get("x-forwarded-proto", request.url.scheme or "https").split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    host = host.split(",")[0].strip()
    return f"{proto}://{host}"


def _check_auth(request: Request):
    if not ACCESS_TOKEN:
        return
    header = request.headers.get("authorization", "")
    expected = "Bearer " + ACCESS_TOKEN
    if not hmac.compare_digest(header, expected):
        raise ApiError(401, "unauthorized", "A valid access token is required.")


def _rate_gate(*, local=False):
    global _in_flight, _ai_in_flight
    with _state_lock:
        # Preserve a shared hard resource ceiling; when there are at least two
        # slots, AI cannot occupy every slot and starve local image composition.
        if _in_flight >= MAX_CONCURRENT or (not local and _ai_in_flight >= max(1, MAX_CONCURRENT - 1)):
            raise ApiError(429, "backend_busy", "Another image is being processed. Try again shortly.")
        times = _local_times if local else _times
        limit = LOCAL_RATE_LIMIT if local else RATE_LIMIT
        now = time.monotonic()
        while times and now - times[0] >= 60:
            times.popleft()
        if len(times) >= limit:
            raise ApiError(429, "backend_rate_limited", "The per-minute request limit was reached.")
        times.append(now)
        _in_flight += 1
        if not local:
            _ai_in_flight += 1


async def _admit_compose():
    # One FIFO per server process. Keep waiting requests off the worker threads.
    if len(_compose_waiters) >= COMPOSE_QUEUE_SIZE:
        raise ApiError(429, "queue_full", "The composition queue is full.")
    ticket = object()
    _compose_waiters.append(ticket)
    deadline = time.monotonic() + COMPOSE_QUEUE_SECONDS
    try:
        while time.monotonic() < deadline:
            if _compose_waiters[0] is ticket:
                try:
                    _rate_gate(local=True)
                    return
                except ApiError as exc:
                    if exc.code != "backend_busy":
                        raise
            await asyncio.sleep(0.025)
        raise ApiError(429, "queue_timeout", "The composition wait budget expired.")
    finally:
        _compose_waiters.remove(ticket)


def _release(*, local=False):
    global _in_flight, _ai_in_flight
    with _state_lock:
        _in_flight = max(0, _in_flight - 1)
        if not local:
            _ai_in_flight = max(0, _ai_in_flight - 1)


def _maybe_cleanup():
    global _last_cleanup
    now = time.monotonic()
    if now - _last_cleanup >= 60:
        _last_cleanup = now
        try:
            store.cleanup()
        except OSError:
            pass


def _normalize_png(raw: bytes) -> bytes:
    """Decode provider/compose bytes, cap pixels, re-encode as clean PNG (no EXIF/GPS)."""
    try:
        with Image.open(BytesIO(raw)) as im:
            if im.width * im.height > MAX_PIXELS or im.width < 1 or im.height < 1:
                raise ValueError("pixel bound")
            out = BytesIO()
            ImageOps.exif_transpose(im).convert("RGBA").save(out, format="PNG")
    except Exception:
        raise ApiError(502, "invalid_generated_image", "The generated image was not valid.")
    data = out.getvalue()
    if len(data) > MAX_IMAGE_BYTES:
        raise ApiError(502, "invalid_generated_image", "The generated image is too large.")
    return data


async def _read_json(request: Request, limit=MAX_BODY_BYTES) -> dict:
    ctype = request.headers.get("content-type", "")
    if not re.match(r"application/json(?:\s*;|$)", ctype, re.I):
        raise ApiError(415, "invalid_content_type", "Use application/json.")
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > limit:
            raise ApiError(413, "request_too_large", "The request is too large.")
        raw.extend(chunk)
    try:
        body = json.loads(raw)
    except Exception:
        raise ApiError(400, "invalid_json", "The request body must be valid JSON.")
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_input", "A JSON object is required.")
    return body


# ----------------------------------------------------------------------- routes
@app.get("/health")
async def health():
    return JSONResponse({
        "ok": True,
        "service": "nawstore-locket",
        "configured": generative_available(),
        "providers": providers(),
        "localFilters": sorted(filters.LOCAL_FILTERS),
        "compositionConfigured": True,
        "model": IMAGE_MODEL if API_KEY else None,
        "authRequired": bool(ACCESS_TOKEN),
    }, headers={"Cache-Control": "no-store"})


@app.get("/", response_class=HTMLResponse)
async def home():
    return (
        "<!doctype html><meta charset=utf-8><title>NawStore Locket Backend</title>"
        "<style>body{font:16px system-ui;max-width:640px;margin:48px auto;padding:0 20px;"
        "background:#faf7f0;color:#25241f}code{background:#efe9db;padding:2px 6px;border-radius:6px}</style>"
        "<h1>NawStore Locket Backend</h1>"
        "<p>AI effects, frames and Photobooth composition for the NawStore Locket module.</p>"
        "<ul><li><code>GET /health</code></li><li><code>POST /v1/images/edit</code></li>"
        "<li><code>POST /v1/images/compose</code></li><li><code>GET /images/{name}</code></li></ul>"
        "<p>No photos or personal data are stored beyond short-lived generated results.</p>")


@app.api_route("/images/{name}", methods=["GET", "HEAD"])
async def get_image(name: str, request: Request):
    trace = hashlib.sha256(name.encode()).hexdigest()[:16]
    await run_in_threadpool(_maybe_cleanup)
    try:
        result = await run_in_threadpool(store.read, name)
    except Exception:
        return _err(503, "storage_unavailable", "Result storage is temporarily unavailable.")
    if result is None:
        log.info("result_missing trace=%s", trace)
        return _err(404, "image_not_found", "The image does not exist or has expired.")
    data, mime = result
    log.info("result_read trace=%s method=%s bytes=%d", trace, request.method, len(data))
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
               "Content-Length": str(len(data))}
    return Response(b"" if request.method == "HEAD" else data, media_type=mime, headers=headers)


@app.get("/v1/diagnostics/models")
async def diag_models(request: Request):
    try:
        _check_auth(request)
        if not API_KEY:
            raise ApiError(503, "not_configured", "GEMINI_API_KEY is not configured.")
        models = await run_in_threadpool(gemini.list_models, API_KEY)
    except ApiError as e:
        return _err(e.status, e.code, e.message)
    except gemini.ProviderError as e:
        return _err(502, e.code, str(e))
    image_models = [m for m in models if any("image" in n.lower() for n in [m["name"]] + m["methods"])
                    or "image" in m["name"].lower()]
    return JSONResponse({"configuredModel": IMAGE_MODEL, "count": len(models),
                         "imageCapableGuess": [m["name"] for m in image_models],
                         "models": models}, headers={"Cache-Control": "no-store"})


EFFECT_ID_RE = re.compile(r"[a-z0-9_]{1,100}")


@app.post("/v1/images/edit")
async def images_edit(request: Request):
    """AI/filter edit. ``effectId`` (optional) selects a free local filter when one
    exists; otherwise the prompt goes to the generative provider chain."""
    try:
        _check_auth(request)
        body = await _read_json(request)
        image_url = body.get("imageUrl")
        prompt = body.get("prompt")
        effect_id = body.get("effectId")
        if (not isinstance(image_url, str) or not image_url or len(image_url) > 4096
                or not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 16384):
            raise ApiError(400, "invalid_input", "Provide imageUrl and a non-empty prompt (<=16384 chars).")
        prompt = prompt.strip()[:4000]  # Locket's own templates can be long; providers get a bounded prompt
        if effect_id is not None and (not isinstance(effect_id, str) or not EFFECT_ID_RE.fullmatch(effect_id)):
            raise ApiError(400, "invalid_input", "effectId must be a lowercase identifier.")
        local = effect_id in filters.LOCAL_FILTERS or effect_id in fortune.FORTUNE_EFFECTS
        homework = effect_id == fortune.HOMEWORK_ID
        if homework and not API_KEY:
            raise ApiError(503, "not_configured", "Giải Bài Tập needs the Gemini key on the backend.")
        if not local and not homework and not generative_available():
            raise ApiError(503, "not_configured", "No generative provider is configured for this effect.")
        _rate_gate(local=local)
        try:
            text = prompt.strip()
            if not local and not homework and looks.is_custom(text, effect_id):
                text = looks.wrap(text)  # user-typed "Tạo diện mạo" (AI02)
            out, processing = await run_in_threadpool(_do_edit, image_url, text,
                                                      effect_id if local or homework else None)
            filename = await run_in_threadpool(store.save, out, "image/png")
        finally:
            _release(local=local)
        trace = hashlib.sha256(filename.encode()).hexdigest()[:16]
        log.info("edit_ready trace=%s bytes=%d", trace, len(out))
        digest = hashlib.md5(out).digest()
        return JSONResponse({"outputUrl": f"{_origin(request)}/images/{filename}",
                             "expiresInSeconds": IMAGE_TTL,
                             "processing": processing,
                             "effectId": effect_id,
                             # md5 of the exact bytes served at outputUrl, so a caller can
                             # keep an upstream integrity field (e.g. a moment's md5) in step.
                             "md5": base64.b64encode(digest).decode("ascii"),
                             "md5Hex": digest.hex(),
                             "bytes": len(out)},
                            headers={"Cache-Control": "no-store"})
    except ApiError as e:
        return _err(e.status, e.code, e.message)
    except Exception:
        return _err(500, "internal_error", "The image request failed.")


async def _read_body_bytes(request: Request, limit=MAX_IMAGE_BYTES) -> bytes:
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > limit:
            raise ApiError(413, "request_too_large", "The uploaded image is too large.")
        raw.extend(chunk)
    return bytes(raw)


def _to_jpeg(data: bytes) -> bytes:
    """Re-encode processed bytes as a clean JPEG (no EXIF/GPS), sized for Locket upload."""
    try:
        with Image.open(BytesIO(data)) as im:
            if im.width * im.height > MAX_PIXELS or im.width < 1 or im.height < 1:
                raise ValueError("pixel bound")
            out = BytesIO()
            ImageOps.exif_transpose(im).convert("RGB").save(out, format="JPEG", quality=90, optimize=True)
    except Exception:
        raise ApiError(502, "invalid_generated_image", "The processed image was not valid.")
    return out.getvalue()


@app.post("/v1/images/process")
async def images_process(request: Request):
    """Apply-on-send: accept raw image bytes in the body and return the processed
    image bytes directly (no URL, nothing stored). The Shadowrocket upload hook
    swaps the posted photo with this result. Effect selection comes from headers:
      X-Naw-Effect : a local filter / fortune / homework id (optional)
      X-Naw-Prompt : base64 of the AI prompt text (optional, for generative edits)
    Exactly one of the two should drive the result; a local effect wins if both
    are present. Photobooth composition (multiple inputs) is not handled here."""
    try:
        _check_auth(request)
        data = await _read_body_bytes(request)
        if not data:
            raise ApiError(400, "invalid_input", "The request body must contain image bytes.")
        mime = image_type(data)
        if mime is None:
            raise ApiError(415, "invalid_image", "The uploaded bytes are not a supported image.")

        effect_id = (request.headers.get("x-naw-effect") or "").strip() or None
        if effect_id is not None and not EFFECT_ID_RE.fullmatch(effect_id):
            raise ApiError(400, "invalid_input", "X-Naw-Effect must be a lowercase identifier.")
        prompt = ""
        raw_prompt = request.headers.get("x-naw-prompt") or ""
        if raw_prompt:
            try:
                prompt = base64.b64decode(raw_prompt, validate=True).decode("utf-8")[:4000].strip()
            except Exception:
                raise ApiError(400, "invalid_input", "X-Naw-Prompt must be base64 of UTF-8 text.")

        local = effect_id in filters.LOCAL_FILTERS or effect_id in fortune.FORTUNE_EFFECTS
        homework = effect_id == fortune.HOMEWORK_ID
        if not local and not homework and not prompt:
            raise ApiError(400, "invalid_input", "Provide X-Naw-Effect or X-Naw-Prompt.")
        if homework and not API_KEY:
            raise ApiError(503, "not_configured", "Giải Bài Tập needs the Gemini key on the backend.")
        if not local and not homework and not generative_available():
            raise ApiError(503, "not_configured", "No generative provider is configured for this effect.")

        _rate_gate(local=local)
        try:
            text = prompt
            if not local and not homework and looks.is_custom(text, effect_id):
                text = looks.wrap(text)
            out, processing = await run_in_threadpool(
                _edit_bytes, data, mime, text, effect_id if (local or homework) else None)
            jpeg = await run_in_threadpool(_to_jpeg, out)
        finally:
            _release(local=local)
        log.info("process_ready processing=%s in=%d out=%d", processing, len(data), len(jpeg))
        return Response(jpeg, media_type="image/jpeg",
                        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
    except ApiError as e:
        return _err(e.status, e.code, e.message)
    except Exception:
        return _err(500, "internal_error", "The image request failed.")


def providers() -> list[str]:
    """Generative providers in the order they are tried (free first)."""
    out = []
    if CF_ACCOUNT_ID and CF_API_TOKEN and CF_IMAGE_MODEL:
        out.append("cloudflare")
    if API_KEY and IMAGE_MODELS:
        out.append("gemini")
    return out


def generative_available() -> bool:
    return bool(providers())


def _download(image_url: str) -> tuple[bytes, str]:
    try:
        url = net.validate_input_url(image_url, ALLOWED_HOSTS, timeout=min(3, DOWNLOAD_TIMEOUT))
        data, mime = net.download_image(url, max_bytes=MAX_IMAGE_BYTES, timeout=DOWNLOAD_TIMEOUT)
    except net.DownloadError as e:
        raise _url_error(image_url, e)
    if image_type(data) != mime:
        raise ApiError(415, "invalid_image", "The downloaded bytes are not a supported image.")
    return data, mime


def _budget(deadline: float) -> float:
    """Per-attempt timeout: never past the whole-request deadline."""
    return max(1.0, min(PROVIDER_TIMEOUT, deadline - time.monotonic()))


def _homework(data: bytes, mime: str, deadline: float) -> bytes:
    """Read the exercise in the photo with a Gemini text model and draw the answers on it."""
    last, errors = None, []
    for model in TEXT_MODELS:
        try:
            text = gemini.ask_json(API_KEY, model, (data, mime), fortune.HOMEWORK_PROMPT, timeout=_budget(deadline))
            result = fortune.parse_answers(text)
            return fortune.homework_card(data, result)
        except gemini.ProviderError as e:
            last = e
            errors.append(str(e)[:300])  # provider text only; the key is never part of it
            if e.code == "generation_blocked":
                break
        except fortune.FortuneError:
            raise ApiError(502, "invalid_provider_response", "The answer could not be read.")
    code = last.code if last else "provider_unavailable"
    status = {"provider_rate_limited": 429, "generation_blocked": 422}.get(code, 502)
    raise ApiError(status, code, ("Giải Bài Tập is unavailable right now. " + " | ".join(errors))[:900])


def _do_edit(image_url: str, prompt: str, local_effect: str | None) -> tuple[bytes, str]:
    deadline = time.monotonic() + EDIT_DEADLINE
    data, mime = _download(image_url)
    return _edit_bytes(data, mime, prompt, local_effect, deadline)


def _edit_bytes(data: bytes, mime: str, prompt: str, local_effect: str | None,
                deadline: float | None = None) -> tuple[bytes, str]:
    """Apply a local filter or the AI provider chain to already-validated image bytes."""
    deadline = deadline or time.monotonic() + EDIT_DEADLINE
    if local_effect == fortune.HOMEWORK_ID:
        return _homework(data, mime, deadline), "ai"
    if local_effect in fortune.FORTUNE_EFFECTS:
        try:
            return fortune.fortune(local_effect, data), "filter"
        except fortune.FortuneError:
            raise ApiError(415, "invalid_image", "The source photo could not be processed.")
    if local_effect:
        try:
            return filters.apply(local_effect, data), "filter"
        except filters.FilterError:
            raise ApiError(415, "invalid_image", "The source photo could not be processed.")
    # Free Cloudflare first, then each GEMINI_IMAGE_MODEL in order, moving on
    # when one is out of quota or unavailable. A safety block is final.
    attempts = []
    if "cloudflare" in providers():
        attempts.append(lambda: cloudflare.edit_image(
            CF_ACCOUNT_ID, CF_API_TOKEN, CF_IMAGE_MODEL, (data, mime), prompt, image_field=CF_IMAGE_FIELD,
            timeout=_budget(deadline), max_output_bytes=MAX_IMAGE_BYTES + 2 * MIB))
    if "gemini" in providers():
        for model in IMAGE_MODELS:
            attempts.append(lambda model=model: gemini.edit_image(
                API_KEY, model, (data, mime), prompt, timeout=_budget(deadline),
                max_output_bytes=MAX_IMAGE_BYTES + 2 * MIB))
    last = None
    errors = []
    for attempt in attempts:
        if deadline - time.monotonic() < 3:
            errors.append("provider_unavailable: time budget used up")
            last = last or gemini.ProviderError("provider_unavailable", "AI providers did not answer in time.")
            break
        try:
            raw, _ = attempt()
            return _normalize_png(raw), "ai"
        except gemini.ProviderError as e:
            last = e
            errors.append(str(e))
            if e.code == "generation_blocked":
                break
    if last is not None and last.code != "generation_blocked" and len(errors) > 1:
        last = gemini.ProviderError(last.code, " | ".join(errors)[:900])
    status = {"provider_rate_limited": 429, "generation_blocked": 422}.get(last.code, 502)
    raise ApiError(status, last.code, str(last))


@app.post("/v1/images/compose")
async def images_compose(request: Request):
    arrival = time.monotonic()
    try:
        _check_auth(request)
        body = await _read_json(request)
        extra = set(body) - {"imageUrl", "imageUrls", "presetId"}
        preset_id = body.get("presetId")
        if (extra or not isinstance(preset_id, str) or not preset_id or len(preset_id) > 100
                or ("imageUrl" in body) == ("imageUrls" in body)):
            raise ApiError(400, "invalid_input", "Provide presetId and either imageUrl or imageUrls.")
        source_urls = [body["imageUrl"]] if "imageUrl" in body else body["imageUrls"]
        if (not isinstance(source_urls, list) or len(source_urls) not in (1, 2, 3, 4)
                or any(not isinstance(u, str) or not u or len(u) > 4096 for u in source_urls)):
            raise ApiError(400, "invalid_input", "Provide one source photo, or one photo per slot (2, 3 or 4).")
        try:
            validate_composition_request(preset_id, len(source_urls))
        except CompositionError as e:
            raise ApiError(e.status, e.code if e.code in _COMPOSE_CODES else "invalid_composition", e.message)
        await _admit_compose()
        started = time.monotonic()
        try:
            out, meta = await run_in_threadpool(_do_compose, source_urls, preset_id)
            filename = await run_in_threadpool(store.save, out, "image/png")
        finally:
            _release(local=True)
        trace = hashlib.sha256(filename.encode()).hexdigest()[:16]
        log.info("compose_ready trace=%s slots=%d wait_ms=%d work_ms=%d bytes=%d",
                 trace, len(source_urls), (started - arrival) * 1000,
                 (time.monotonic() - started) * 1000, len(out))
        return JSONResponse({"outputUrl": f"{_origin(request)}/images/{filename}",
                             "expiresInSeconds": IMAGE_TTL,
                             "sourceImageCount": meta["sourceImageCount"],
                             "slotCount": meta["slotCount"]},
                            headers={"Cache-Control": "no-store"})
    except ApiError as e:
        return _err(e.status, e.code, e.message)
    except Exception:
        return _err(500, "internal_error", "The composition request failed.")


_COMPOSE_CODES = {"unknown_preset", "invalid_source_count", "composition_unavailable", "composition_too_large", "invalid_image"}


def _do_compose(source_urls, preset_id):
    images = []
    # Only reuse identical URLs within this one authenticated request.
    # No shared cache of user photos or signed URLs.
    def fetch(u):
        try:
            url = net.validate_input_url(u, ALLOWED_HOSTS, timeout=min(3, DOWNLOAD_TIMEOUT))
            data, mime = net.download_image(url, max_bytes=MAX_IMAGE_BYTES, timeout=DOWNLOAD_TIMEOUT)
        except net.DownloadError as e:
            raise _url_error(u, e)
        if image_type(data) != mime:
            raise ApiError(415, "invalid_image", "A source image is not a supported format.")
        return data, mime

    unique = list(dict.fromkeys(source_urls))
    if len(unique) == 1:
        downloaded = {unique[0]: fetch(unique[0])}
    else:  # multi-shot Photobooth: fetch the photos in parallel
        with ThreadPoolExecutor(max_workers=len(unique)) as pool:
            downloaded = dict(zip(unique, pool.map(fetch, unique)))
    for u in source_urls:
        images.append(downloaded[u])
    return _compose_bytes(images, preset_id)


def _compose_bytes(images, preset_id):
    """Compose already-validated (bytes, mime) sources into a preset."""
    try:
        generated, mime, meta = compose_images(images, preset_id)
    except CompositionError as e:
        code = e.code if e.code in _COMPOSE_CODES else "invalid_composition"
        raise ApiError(e.status, code, e.message)
    if mime != "image/png":
        raise ApiError(502, "invalid_generated_image", "Composer returned an unexpected format.")
    return generated, meta  # The composer already emits a bounded, metadata-free PNG.


# ------------------------------------------------- generateFilteredImage (307 target)
# Locket's app calls generateFilteredImage (a Firebase callable) when a filter is used.
# The Shadowrocket client 307-redirects that call here with the ORIGINAL request body,
# which already contains the uploaded photo URL(s) and the chosen filter. We apply the
# effect (local filter / fortune / AI) or compose a frame/Photobooth, host the result,
# and return a Firebase-callable success envelope the app renders as a live preview —
# so the posted photo is the filtered one, with no "cannot apply filter" error.
_GFI_IMG_FIELDS = ("image_url", "imageUrl", "inputUrl", "input_url", "url", "downloadUrl", "download_url")
_GFI_ARR_FIELDS = ("image_urls", "imageUrls", "inputUrls", "input_urls")
_GFI_ID_FIELDS = ("filter_id", "filterId", "effectId", "effect_id")
_GFI_PROMPT_FIELDS = ("prompt", "text_prompt", "instruction")


def _gfi_envelope(url: str) -> dict:
    # Mirror the working reference's success envelope exactly (no "errors" field on
    # success — some clients reject its mere presence): result holds the image URL under
    # several aliases plus a nested data object, with status 200.
    urls = {"outputUrl": url, "output_url": url, "url": url, "imageUrl": url, "image_url": url,
            "filteredImageUrl": url, "filtered_image_url": url, "resultUrl": url, "result_url": url,
            "mediaUrl": url, "media_url": url}
    return {"result": {"status": 200, **urls, "data": dict(urls)}}


# ---- Multi-shot Photobooth sessions ------------------------------------------------
# Locket sends ONE photo per capture. For an N-photo layout the user captures N times:
# shots 1..N-1 return a "Đã chụp k/N — ấn X để chụp tiếp" card, the N-th shot returns the
# composed frame. Picking a different frame mid-session starts over. Keyed by a random
# per-phone id (?d=) chosen by the Shadowrocket client; not tied to any account.
# Only the photo URLs are held, in memory, for at most BOOTH_TTL; never logged or stored.
BOOTH_TTL = 15 * 60
BOOTH_MAX = 2000
BOOTH_CARD_DIR = Path(__file__).resolve().parent / "assets" / "booth"
BOOTH_ID_RE = re.compile(r"[a-f0-9]{16,64}")
_booth_lock = threading.Lock()
_booth: dict = {}   # d -> {"fid", "urls", "ts"}
_booth_done: dict = {}  # d -> {"fid", "last", "url", "ts"}  (re-show the result on swipe-back)


def _booth_prune(now: float) -> None:
    for table in (_booth, _booth_done):
        for k in [k for k, v in table.items() if now - v["ts"] > BOOTH_TTL]:
            del table[k]
        while len(table) > BOOTH_MAX:
            del table[next(iter(table))]


def _booth_step(d: str, fid: str, url: str, slots: int):
    """Return ("card", k) while collecting, ("done", cached_url) for a repeat of the final
    shot, or ("compose", urls) when the N-th distinct photo arrives."""
    now = time.time()
    with _booth_lock:
        _booth_prune(now)
        done = _booth_done.get(d)
        if done and done["fid"] == fid and done["last"] == url:
            return "done", done["url"]
        sess = _booth.get(d)
        if not sess or sess["fid"] != fid:
            sess = {"fid": fid, "urls": [], "ts": now}  # new frame -> start over
            _booth[d] = sess
        if url not in sess["urls"]:
            sess["urls"].append(url)
        sess["ts"] = now
        if len(sess["urls"]) < slots:
            return "card", len(sess["urls"])
        urls = sess["urls"][:slots]
        del _booth[d]
        return "compose", urls


def _booth_finish(d: str, fid: str, last: str, result_url: str) -> None:
    with _booth_lock:
        _booth_done[d] = {"fid": fid, "last": last, "url": result_url, "ts": time.time()}


@app.get("/booth/{name}")
async def booth_card(name: str):
    if not re.fullmatch(r"shot_[1-3]_of_[2-4]\.jpg", name) or not (BOOTH_CARD_DIR / name).is_file():
        return PlainTextResponse("not found", status_code=404)
    return Response((BOOTH_CARD_DIR / name).read_bytes(), media_type="image/jpeg",
                    headers={"Cache-Control": "public, max-age=86400"})


def _gfi_reply(request: Request, url: str):
    if _wants_stream(request):
        return _gfi_sse({"outputUrl": url})
    return JSONResponse(_gfi_envelope(url), headers={"Cache-Control": "no-store"})


def _wants_stream(request: Request) -> bool:
    # Locket calls generateFilteredImage as a STREAMING Firebase callable
    # (Accept: text/event-stream). It then only accepts an SSE body whose final
    # event is {"result": ...}; a plain JSON body makes it show "cannot apply filter".
    return "text/event-stream" in request.headers.get("accept", "").lower()


def _gfi_sse(result: dict) -> Response:
    return Response("data: " + json.dumps({"result": result}) + "\n\n",
                    media_type="text/event-stream; charset=utf-8",
                    headers={"Cache-Control": "no-store"})


@app.post("/generateFilteredImage")
async def generate_filtered_image(request: Request):
    arrival = time.monotonic()
    try:
        # Query-token gate: a cross-origin 307 cannot carry a Bearer header, so the
        # client appends ?k=<token> to the redirect target.
        if ACCESS_TOKEN:
            if not hmac.compare_digest(request.query_params.get("k", ""), ACCESS_TOKEN):
                raise ApiError(401, "unauthorized", "A valid access token is required.")
        body = await _read_json(request, limit=128 * 1024)
        data = body.get("data")
        if not isinstance(data, dict):
            data = body
        arr = None
        for f in _GFI_ARR_FIELDS:
            if isinstance(data.get(f), list):
                arr = data[f]
                break
        single = ""
        for f in _GFI_IMG_FIELDS:
            v = data.get(f)
            if isinstance(v, str) and v.strip():
                single = v.strip()
                break
        effect = ""
        for f in _GFI_ID_FIELDS:
            v = data.get(f)
            if isinstance(v, str) and v.strip():
                effect = v.strip().lower()[:100]
                break
        if effect and not EFFECT_ID_RE.fullmatch(effect):
            effect = ""
        prompt = ""
        for f in _GFI_PROMPT_FIELDS:
            v = data.get(f)
            if isinstance(v, str) and v.strip():
                prompt = v.strip()[:4000]
                break
        if arr is not None:
            if len(arr) not in (1, 2, 3, 4) or any(not isinstance(u, str) or not u or len(u) > 4096 for u in arr):
                raise ApiError(400, "invalid_input", "Provide 1–4 valid image URLs.")
            source_urls = arr
        elif single:
            source_urls = [single]
        else:
            raise ApiError(400, "image_missing", "No input image URL was provided.")
        is_compose = False
        booth_session = None
        if effect:
            try:
                validate_composition_request(effect, len(source_urls))
                is_compose = True
            except CompositionError as e:
                if e.code == "invalid_source_count" and len(source_urls) == 1:
                    slots = 0
                    for n in (2, 3, 4):
                        try:
                            validate_composition_request(effect, n)
                        except CompositionError:
                            continue
                        slots = n
                        break
                    if not slots:
                        raise ApiError(e.status, e.code, e.message)
                    d = (request.query_params.get("d") or "").lower()
                    if BOOTH_ID_RE.fullmatch(d):
                        # Multi-shot capture: one photo per capture, card until the last one.
                        step, value = _booth_step(d, effect, source_urls[0], slots)
                        if step == "card":
                            log.info("booth_progress shot=%d of=%d effect=%s", value, slots, effect[:60])
                            card = f"shot_{value}_of_{slots}.jpg"
                            return _gfi_reply(request, f"{_origin(request)}/booth/{card}")
                        if step == "done":
                            return _gfi_reply(request, value)
                        booth_session = (d, source_urls[0])
                        source_urls = value
                    else:
                        source_urls = source_urls * slots  # old client without a session id
                    is_compose = True
                elif e.code != "unknown_preset":
                    raise ApiError(e.status, e.code if e.code in _COMPOSE_CODES else "invalid_composition", e.message)
        if is_compose:
            await _admit_compose()
            try:
                out, _meta = await run_in_threadpool(_do_compose, source_urls, effect)
                out = await run_in_threadpool(_to_jpeg, out)
                filename = await run_in_threadpool(store.save, out, "image/jpeg")
            finally:
                _release(local=True)
        else:
            if len(source_urls) != 1:
                raise ApiError(400, "invalid_input", "This effect needs a single photo.")
            local = effect in filters.LOCAL_FILTERS or effect in fortune.FORTUNE_EFFECTS
            homework = effect == fortune.HOMEWORK_ID
            text = prompt or effect
            if homework and not API_KEY:
                raise ApiError(503, "not_configured", "Giải Bài Tập needs the Gemini key on the backend.")
            if not local and not homework:
                if not text:
                    raise ApiError(400, "prompt_missing", "No prompt or known effect was provided.")
                if not generative_available():
                    raise ApiError(503, "not_configured", "No generative provider is configured for this effect.")
                if looks.is_custom(text, effect):
                    text = looks.wrap(text)
            _rate_gate(local=local)
            try:
                out, _proc = await run_in_threadpool(_do_edit, source_urls[0], text, effect if (local or homework) else None)
                out = await run_in_threadpool(_to_jpeg, out)
                filename = await run_in_threadpool(store.save, out, "image/jpeg")
            finally:
                _release(local=local)
        url = f"{_origin(request)}/images/{filename}"
        trace = hashlib.sha256(filename.encode()).hexdigest()[:16]
        log.info("gfi_ready trace=%s compose=%s bytes=%d total_ms=%d", trace, is_compose, len(out),
                 (time.monotonic() - arrival) * 1000)
        if booth_session:
            _booth_finish(booth_session[0], effect, booth_session[1], url)
        return _gfi_reply(request, url)
    except ApiError as e:
        # Firebase-callable error envelope (HTTP 200, status inside result) so the app
        # surfaces a clean failure instead of a transport error. Log only the code and
        # the effect id (a catalog id), never URLs, photos or tokens.
        log.info("gfi_error code=%s status=%s effect=%s", e.code, e.status,
                 (locals().get("effect") or "-")[:60])
        return JSONResponse({"result": {"status": e.status, "errors": [e.code]}},
                            headers={"Cache-Control": "no-store"})
    except Exception:
        return JSONResponse({"result": {"status": 500, "errors": ["internal_error"]}},
                            headers={"Cache-Control": "no-store"})


# ----------------------------------------------------------------- NawStore Studio
# Admin-only. Disabled unless STUDIO_ADMIN_TOKEN (>= 16 chars) is set on Render.
STUDIO_TOKEN = os.getenv("STUDIO_ADMIN_TOKEN", "")
STUDIO_MAX_BODY = 24 * MIB
STUDIO_PAGE = Path(__file__).resolve().parent / "static" / "studio.html"
_studio_fails: deque = deque()
STUDIO_HEADERS = {
    "Cache-Control": "no-store",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": ("default-src 'self'; img-src 'self' data: blob: https://raw.githubusercontent.com; "
                                "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                                "connect-src 'self'; frame-ancestors 'none'"),
}


def _studio_auth(request: Request):
    if len(STUDIO_TOKEN) < 16:
        raise ApiError(503, "studio_disabled", "Set STUDIO_ADMIN_TOKEN (16+ characters) on the server to enable the Studio.")
    now = time.time()
    with _state_lock:
        while _studio_fails and now - _studio_fails[0] > 600:
            _studio_fails.popleft()
        if len(_studio_fails) >= 10:
            raise ApiError(429, "studio_locked", "Too many wrong passwords. Try again in 10 minutes.")
    if not hmac.compare_digest(request.headers.get("authorization", ""), "Bearer " + STUDIO_TOKEN):
        with _state_lock:
            _studio_fails.append(now)
        raise ApiError(401, "unauthorized", "Wrong Studio password.")


def _studio_err(e):
    log.info("studio_error status=%s code=%s", e.status, e.code)
    return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=e.status, headers=STUDIO_HEADERS)


@app.get("/studio", response_class=HTMLResponse)
async def studio_page():
    return HTMLResponse(STUDIO_PAGE.read_text(encoding="utf-8"), headers=STUDIO_HEADERS)


@app.get("/studio/api/{what}")
async def studio_get(what: str, request: Request):
    try:
        _studio_auth(request)
        if what == "overview":
            data = {**studio.overview(), "providers": providers(), "localFilters": len(filters.LOCAL_FILTERS)}
        elif what == "presets":
            data = studio.presets_list()
        elif what == "filters":
            data = studio.filters_list(set(filters.LOCAL_FILTERS).union(fortune.FORTUNE_EFFECTS))
        else:
            raise ApiError(404, "not_found", "Unknown Studio resource.")
        return JSONResponse(data, headers=STUDIO_HEADERS)
    except ApiError as e:
        return _studio_err(e)


def _catalog_prompt(effect_id: str) -> str | None:
    try:
        for f in json.loads(studio.CATALOG.read_text(encoding="utf-8"))["filters"]:
            if f["id"] == effect_id and isinstance(f.get("prompt"), str):
                return f["prompt"]
    except (OSError, ValueError, KeyError):
        pass
    return None


def _studio_test(body: dict) -> bytes:
    mode = body.get("mode")
    raw = body.get("images")
    if not isinstance(raw, list) or not 1 <= len(raw) <= 4:
        raise ApiError(400, "invalid_input", "Send 1 to 4 test photos.")
    images = []
    for item in raw:
        try:
            data, mime = studio.decode_image(item, MAX_IMAGE_BYTES)
        except studio.StudioError as e:
            raise ApiError(e.status, e.code, e.message)
        if image_type(data) != mime:
            raise ApiError(415, "invalid_image", "A test photo is not a supported image.")
        images.append((data, mime))
    if mode == "compose":
        out, _meta = _compose_bytes(images, str(body.get("presetId", ""))[:100])
        return out
    if len(images) != 1:
        raise ApiError(400, "invalid_input", "Filters take exactly one photo.")
    effect = body.get("effectId")
    if effect is not None and (not isinstance(effect, str) or not EFFECT_ID_RE.fullmatch(effect)):
        raise ApiError(400, "invalid_input", "effectId must be a lowercase identifier.")
    if effect == fortune.HOMEWORK_ID and not API_KEY:
        raise ApiError(503, "not_configured", "Giải Bài Tập needs the Gemini key on the backend.")
    if effect == fortune.HOMEWORK_ID or effect in filters.LOCAL_FILTERS or effect in fortune.FORTUNE_EFFECTS:
        return _edit_bytes(images[0][0], images[0][1], "", effect)[0]
    prompt = body.get("prompt") if isinstance(body.get("prompt"), str) and body["prompt"].strip() else None
    prompt = prompt or (effect and _catalog_prompt(effect))
    if not prompt or len(prompt) > 4096:
        raise ApiError(400, "invalid_input", "Choose an effect or type a prompt.")
    if not generative_available():
        raise ApiError(503, "not_configured", "No generative provider is configured.")
    if looks.is_custom(prompt, effect):
        prompt = looks.wrap(prompt)
    return _edit_bytes(images[0][0], images[0][1], prompt.strip(), None)[0]


@app.post("/studio/api/test")
async def studio_test(request: Request):
    try:
        _studio_auth(request)
        body = await _read_json(request, STUDIO_MAX_BODY)
        effect = body.get("effectId")
        if effect is not None and (not isinstance(effect, str) or not EFFECT_ID_RE.fullmatch(effect)):
            raise ApiError(400, "invalid_input", "Invalid effect ID.")
        local = body.get("mode") == "compose" or effect in filters.LOCAL_FILTERS or effect in fortune.FORTUNE_EFFECTS
        _rate_gate(local=local)
        try:
            out = await run_in_threadpool(_studio_test, body)
        finally:
            _release(local=local)
        return Response(out, media_type="image/png", headers=STUDIO_HEADERS)  # never stored
    except ApiError as e:
        return _studio_err(e)
    except Exception:
        return _studio_err(ApiError(500, "internal_error", "The Studio test failed."))


@app.post("/studio/api/delivery-test")
async def studio_delivery_test(request: Request):
    """Synthetic image only: check the real result store without user photos or AI."""
    try:
        _studio_auth(request)
        _rate_gate(local=True)
        try:
            buf = BytesIO()
            Image.new("RGB", (320, 320), (30, 160, 210)).save(buf, format="PNG")
            data = buf.getvalue()
            filename = await run_in_threadpool(store.save, data, "image/png")
        finally:
            _release(local=True)
        log.info("studio_delivery_ready trace=%s bytes=%d",
                 hashlib.sha256(filename.encode()).hexdigest()[:16], len(data))
        return JSONResponse({"path": "/images/" + filename, "bytes": len(data),
                             "width": 320, "height": 320}, headers=STUDIO_HEADERS)
    except ApiError as e:
        return _studio_err(e)
    except Exception:
        return _studio_err(ApiError(503, "storage_unavailable", "Synthetic image storage failed."))


@app.post("/studio/api/draft")
async def studio_draft(request: Request):
    try:
        _studio_auth(request)
        body = await _read_json(request, STUDIO_MAX_BODY)
        existing = {p["id"] for p in studio.presets_list()}
        try:
            report = await run_in_threadpool(studio.validate_draft, body, existing)
        except studio.StudioError as e:
            raise ApiError(e.status, e.code, e.message)
        return JSONResponse(report, headers=STUDIO_HEADERS)
    except ApiError as e:
        return _studio_err(e)
    except Exception:
        return _studio_err(ApiError(500, "internal_error", "The draft check failed."))
