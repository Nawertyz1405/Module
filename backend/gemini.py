"""Gemini image-editing adapter for NawStore Locket.

Sends the downloaded source photo plus an effect prompt to the Google
Generative Language API and returns real edited image bytes. The API key is
read only from the environment and never logged or returned.
"""
from __future__ import annotations

import base64
import json
import re
import ssl
import urllib.error
import urllib.request

GENAI_HOST = "generativelanguage.googleapis.com"
MODEL_RE = re.compile(r"[A-Za-z0-9._-]{1,100}")


class ProviderError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


def _no_redirect_opener():
    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context()))


def list_models(api_key: str, timeout: float = 20) -> list[dict]:
    """Return models the key can see (names + supported methods). Diagnostics only."""
    req = urllib.request.Request(
        f"https://{GENAI_HOST}/v1beta/models?pageSize=200",
        headers={"x-goog-api-key": api_key}, method="GET")
    try:
        with _no_redirect_opener().open(req, timeout=timeout) as res:
            data = json.loads(res.read(4_000_000))
    except urllib.error.HTTPError as e:
        raise ProviderError("provider_rejected_request", f"models list HTTP {e.code}")
    except Exception as e:
        raise ProviderError("provider_unavailable", str(e))
    out = []
    for m in data.get("models", []):
        name = (m.get("name") or "").split("/")[-1]
        methods = m.get("supportedGenerationMethods", [])
        out.append({"name": name, "methods": methods})
    return out


def edit_image(api_key: str, model: str, image: tuple[bytes, str], prompt: str,
               *, timeout: float = 90, max_output_bytes: int = 12 * 1024 * 1024) -> tuple[bytes, str]:
    data, mime = image
    if not MODEL_RE.fullmatch(model or ""):
        raise ProviderError("provider_rejected_request", "Invalid model name")
    payload = {
        "contents": [{
            "role": "user",
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode("ascii")}},
            ],
        }],
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "temperature": 0.4},
        "safetySettings": [],
    }
    req = urllib.request.Request(
        f"https://{GENAI_HOST}/v1beta/models/{model}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST")
    try:
        with _no_redirect_opener().open(req, timeout=timeout) as res:
            body = res.read(max_output_bytes + 4096)
            result = json.loads(body)
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read(65536)).get("error", {})
            status = err.get("status", "")
            msg = (err.get("message") or "").lower()
        except Exception:
            status, msg = "", ""
        # Google error text never contains the API key; keep a short excerpt for diagnosis.
        detail = f"{model}: HTTP {e.code} {status} {msg[:180]}".strip()
        if e.code == 429 or status == "RESOURCE_EXHAUSTED":
            raise ProviderError("provider_rate_limited", "Gemini quota/rate limit reached. " + detail)
        if "safety" in msg or "blocked" in msg or (status == "PERMISSION_DENIED" and "policy" in msg):
            raise ProviderError("generation_blocked", "Blocked by provider safety policy.")
        raise ProviderError("provider_rejected_request", "Gemini rejected the request. " + detail)
    except Exception as e:
        raise ProviderError("provider_unavailable", str(e))

    # Surface an explicit safety block on an otherwise-200 response.
    feedback = result.get("promptFeedback", {})
    if feedback.get("blockReason"):
        raise ProviderError("generation_blocked", "Blocked by provider safety policy.")
    for cand in result.get("candidates", []):
        if cand.get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
            raise ProviderError("generation_blocked", "Blocked by provider safety policy.")
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inline_data") or part.get("inlineData")
            if inline and inline.get("data"):
                try:
                    raw = base64.b64decode(inline["data"], validate=True)
                except Exception:
                    raise ProviderError("invalid_provider_response", "Bad base64 from provider")
                if not raw or len(raw) > max_output_bytes:
                    raise ProviderError("invalid_generated_image", "Provider image too large/empty")
                out_mime = (inline.get("mime_type") or inline.get("mimeType") or "image/png").split(";")[0].strip().lower()
                if out_mime not in ("image/png", "image/jpeg", "image/webp"):
                    out_mime = "image/png"
                return raw, out_mime
    raise ProviderError("invalid_provider_response", "Provider returned no image")


def ask_json(api_key: str, model: str, image: tuple[bytes, str], prompt: str, *, timeout: float = 40) -> str:
    """Ask a text model about the photo; return its text answer (expected to be JSON)."""
    data, mime = image
    if not MODEL_RE.fullmatch(model or ""):
        raise ProviderError("provider_rejected_request", "Invalid model name")
    payload = {
        "contents": [{"role": "user", "parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode("ascii")}},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1,
                             "maxOutputTokens": 2048},
    }
    req = urllib.request.Request(
        f"https://{GENAI_HOST}/v1beta/models/{model}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST")
    try:
        with _no_redirect_opener().open(req, timeout=timeout) as res:
            result = json.loads(res.read(1024 * 1024))
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read(65536)).get("error", {})
            status, msg = err.get("status", ""), (err.get("message") or "").lower()
        except Exception:
            status, msg = "", ""
        detail = f"{model}: HTTP {e.code} {status} {msg[:180]}".strip()
        if e.code == 429 or status == "RESOURCE_EXHAUSTED":
            raise ProviderError("provider_rate_limited", "Gemini quota/rate limit reached. " + detail)
        raise ProviderError("provider_rejected_request", "Gemini rejected the request. " + detail)
    except Exception as e:
        raise ProviderError("provider_unavailable", str(e))
    if result.get("promptFeedback", {}).get("blockReason"):
        raise ProviderError("generation_blocked", "Blocked by provider safety policy.")
    for cand in result.get("candidates", []):
        if cand.get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
            raise ProviderError("generation_blocked", "Blocked by provider safety policy.")
        text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
        if text.strip():
            return text
    raise ProviderError("invalid_provider_response", "Provider returned no text")
