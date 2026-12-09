"""Cloudflare Workers AI image-editing adapter (free daily allocation).

Uses FLUX.2 [klein] via the Workers AI REST API. The account id and API token
come only from the environment (CF_ACCOUNT_ID / CF_API_TOKEN) and are never
logged or returned. The photo is sent to Cloudflare only for the duration of
the request; nothing is stored there by this backend.
"""
from __future__ import annotations

import base64
import io
import json
import re
import secrets
import urllib.error
import urllib.request

from PIL import Image, ImageOps

from .gemini import ProviderError, _no_redirect_opener

CF_HOST = "api.cloudflare.com"
ACCOUNT_RE = re.compile(r"[a-f0-9]{32}")
MODEL_RE = re.compile(r"@cf/[a-z0-9._/-]{1,100}")
# Neurons are billed per 512x512 tile, so the input is kept small to stretch
# the free daily allocation. Sides are multiples of 16 as the model expects.
MAX_SIDE = 768


def _prepare(data: bytes) -> tuple[bytes, int, int]:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    w, h = max(256, img.width // 16 * 16), max(256, img.height // 16 * 16)
    img = img.resize((w, h), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return buf.getvalue(), w, h


def _multipart(fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> tuple[bytes, str]:
    boundary = "----nawstore" + secrets.token_hex(12)
    out = io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (fname, content, ctype) in files.items():
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\n'
                  f'Content-Type: {ctype}\r\n\r\n'.encode())
        out.write(content)
        out.write(b"\r\n")
    out.write(f"--{boundary}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={boundary}"


def _cf_errors(raw: bytes) -> str:
    try:
        errs = json.loads(raw).get("errors") or []
        return "; ".join(f"{e.get('code', '')} {e.get('message', '')}".strip() for e in errs)[:240]
    except Exception:
        return ""


def edit_image(account_id: str, token: str, model: str, image: tuple[bytes, str], prompt: str,
               *, image_field: str = "input_image_0", timeout: float = 90,
               max_output_bytes: int = 12 * 1024 * 1024) -> tuple[bytes, str]:
    if not ACCOUNT_RE.fullmatch(account_id or ""):
        raise ProviderError("provider_rejected_request", "CF_ACCOUNT_ID has an invalid format.")
    if not MODEL_RE.fullmatch(model or ""):
        raise ProviderError("provider_rejected_request", "Invalid Cloudflare model name.")
    try:
        jpeg, w, h = _prepare(image[0])
    except Exception:
        raise ProviderError("provider_rejected_request", "Source image could not be prepared.")
    body, ctype = _multipart(
        {"prompt": prompt[:2048], "width": str(w), "height": str(h)},
        {image_field: ("input.jpg", jpeg, "image/jpeg")})
    req = urllib.request.Request(
        f"https://{CF_HOST}/client/v4/accounts/{account_id}/ai/run/{model}",
        data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": ctype},
        method="POST")
    try:
        with _no_redirect_opener().open(req, timeout=timeout) as res:
            res_type = (res.headers.get("Content-Type") or "").lower()
            raw = res.read(max_output_bytes + 65536)
    except urllib.error.HTTPError as e:
        detail = f"cloudflare {model}: HTTP {e.code} {_cf_errors(e.read(65536))}".strip()
        low = detail.lower()
        if e.code == 429 or "allocation" in low or "limit" in low or "quota" in low:
            raise ProviderError("provider_rate_limited", "Cloudflare free daily allocation/rate limit reached. " + detail)
        if "nsfw" in low or "safety" in low or "flagged" in low:
            raise ProviderError("generation_blocked", "Blocked by provider safety policy. " + detail)
        raise ProviderError("provider_rejected_request", "Cloudflare rejected the request. " + detail)
    except Exception as e:
        raise ProviderError("provider_unavailable", f"cloudflare: {type(e).__name__}")

    if res_type.startswith("image/"):
        out = raw
    else:
        try:
            result = json.loads(raw)
            b64 = (result.get("result") or {}).get("image") or result.get("image")
            out = base64.b64decode(b64, validate=True) if b64 else b""
        except Exception:
            raise ProviderError("invalid_provider_response", "Unreadable Cloudflare response.")
    if not out or len(out) > max_output_bytes:
        raise ProviderError("invalid_generated_image", "Cloudflare returned no usable image.")
    return out, "image/png"
