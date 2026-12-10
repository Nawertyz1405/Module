"""NawStore Studio: admin overview, test lab and draft validation (spec section 10).

The Studio is disabled unless STUDIO_ADMIN_TOKEN is set on the server. It never
returns API keys or tokens. Test images are processed in memory and never stored.
Drafts are validated and exported as a package (manifest entry + PNG); they are
not written to the live catalog from here: publishing still goes through GitHub.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

from PIL import Image

from .facecrop import centering, find_faces

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "assets" / "filters" / "catalog.json"
PRESETS = ROOT / "assets" / "filters" / "render-presets.json"
STATUS = ROOT / "tools" / "filter_status.json"
ASSET_BASE = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/"
DRAFT_ID = re.compile(r"nws_[a-z0-9_]{3,60}")
DATA_URL = re.compile(r"data:(image/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=\s]+)\Z")
MAX_DRAFT_SIDE = 2400


class StudioError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def overview() -> dict:
    cat = _load(CATALOG, {"filters": [], "groups": []})
    presets = _load(PRESETS, {"presets": {}})["presets"]
    status = _load(STATUS, {})
    by_count = Counter(len(p["slots"]) for p in presets.values())
    return {
        "filtersInMenu": len(cat["filters"]),
        "groups": [{"id": g["id"], "title": (g.get("title") or {}).get("vi", g["id"]),
                    "count": len(g.get("filterIds", []))} for g in cat["groups"]],
        "photobooth": {str(n): by_count.get(n, 0) for n in (1, 2, 3, 4)},
        "photoboothTotal": len(presets),
        "libraryStatus": dict(Counter(v.get("status", "UNTESTED") for v in status.values())),
    }


def presets_list() -> list:
    cat = {f["id"]: f for f in _load(CATALOG, {"filters": []})["filters"]}
    out = []
    for pid, p in _load(PRESETS, {"presets": {}})["presets"].items():
        out.append({"id": pid, "name": cat.get(pid, {}).get("name", pid), "kind": p["kind"],
                    "slots": len(p["slots"]), "size": p["size"], "preview": ASSET_BASE + p["asset"],
                    "inMenu": pid in cat})
    return sorted(out, key=lambda x: (x["slots"], x["id"]))


def filters_list(local_ids) -> list:
    cat = _load(CATALOG, {"filters": [], "groups": []})
    names = {f["id"]: f.get("name", f["id"]) for f in cat["filters"]}
    status = _load(STATUS, {})
    frames = set(_load(PRESETS, {"presets": {}})["presets"])
    out = []
    for g in cat["groups"]:
        for fid in g.get("filterIds", []):
            if fid in frames:
                continue
            st = status.get(fid, {})
            out.append({"id": fid, "name": names.get(fid, st.get("name", fid)),
                        "group": (g.get("title") or {}).get("vi", g["id"]),
                        "engine": "local" if fid in local_ids else "ai",
                        "status": st.get("status", "BASE"), "ms": st.get("ms"), "date": st.get("date")})
    for fid, st in status.items():  # library effects not in the menu yet (not PASS)
        if fid not in names:
            out.append({"id": fid, "name": st.get("name", fid), "group": "Chưa bật (chưa PASS)",
                        "engine": st.get("engine", "ai"), "status": st.get("status"), "ms": st.get("ms"),
                        "date": st.get("date")})
    return out


def decode_image(value, max_bytes: int) -> tuple[bytes, str]:
    if not isinstance(value, str):
        raise StudioError(400, "invalid_input", "Each image must be a data: URL.")
    m = DATA_URL.match(value.strip())
    if not m:
        raise StudioError(415, "unsupported_image", "Use a PNG, JPEG or WebP data: URL.")
    try:
        data = base64.b64decode(re.sub(r"\s+", "", m.group(2)), validate=True)
    except (binascii.Error, ValueError):
        raise StudioError(400, "invalid_input", "The image data is not valid base64.")
    if not data or len(data) > max_bytes:
        raise StudioError(413, "request_too_large", "The image is too large.")
    return data, m.group(1)


def render_draft(png: bytes, entry: dict) -> bytes:
    """Preview a draft: numbered sample photos in each slot, overlay on top (same
    face-keeping crop as the live composer)."""
    from PIL import ImageOps
    with Image.open(io.BytesIO(png)) as ov:
        overlay = ov.convert("RGBA")
    canvas = Image.new("RGBA", overlay.size, (255, 255, 255, 255))
    for (data, _), (x, y, w, h) in zip(sample_photos(len(entry["slots"])), entry["slots"]):
        with Image.open(io.BytesIO(data)) as src:
            rgba = src.convert("RGBA")
            fitted = ImageOps.fit(rgba, (w, h), method=Image.Resampling.LANCZOS,
                                  centering=centering(rgba.size, (w, h), find_faces(rgba)))
        canvas.alpha_composite(fitted, (x, y))
    canvas.alpha_composite(overlay)
    buf = io.BytesIO()
    canvas.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def validate_draft(body: dict, existing_ids) -> dict:
    """Check a new frame/Photobooth draft. Returns a report, a preview and a manifest entry."""
    errors, warnings = [], []
    did = body.get("id")
    name = body.get("name")
    slots = body.get("slots")
    if not isinstance(did, str) or not DRAFT_ID.fullmatch(did):
        errors.append("ID phải dạng nws_… (chữ thường, số, gạch dưới, 3–60 ký tự).")
    elif did in existing_ids:
        errors.append(f"ID {did} đã tồn tại.")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 40:
        errors.append("Tên hiển thị 1–40 ký tự.")
    if not isinstance(slots, list) or not 1 <= len(slots) <= 4:
        errors.append("Cần 1–4 ô ảnh.")
        slots = []
    png, _mime = decode_image(body.get("overlay"), 8 * 1024 * 1024)
    try:
        with Image.open(io.BytesIO(png)) as im:
            if im.format != "PNG":
                errors.append("Khung phải là PNG.")
            im = im.convert("RGBA")
    except Exception:
        raise StudioError(415, "invalid_image", "The overlay is not a valid image.")
    w, h = im.size
    if not (300 <= w <= MAX_DRAFT_SIDE and 300 <= h <= MAX_DRAFT_SIDE):
        errors.append(f"Kích thước {w}×{h} phải trong khoảng 300–{MAX_DRAFT_SIDE}px mỗi cạnh.")
    alpha = im.getchannel("A")
    checked = []
    for i, s in enumerate(slots, 1):
        if not (isinstance(s, list) and len(s) == 4 and all(isinstance(v, int) for v in s)):
            errors.append(f"Ô {i}: cần [x, y, rộng, cao] là số nguyên.")
            continue
        x, y, sw, sh = s
        if x < 0 or y < 0 or sw < 80 or sh < 80 or x + sw > w or y + sh > h:
            errors.append(f"Ô {i} nằm ngoài khung hoặc quá nhỏ (tối thiểu 80px).")
            continue
        if any(x < bx + bw and bx < x + sw and y < by + bh and by < y + sh for bx, by, bw, bh in checked):
            errors.append(f"Ô {i} chồng lên ô khác.")
        checked.append((x, y, sw, sh))
        inner = alpha.crop((x + sw // 10, y + sh // 10, x + sw - sw // 10, y + sh - sh // 10))
        opaque = sum(1 for v in inner.getdata() if v > 32) / max(1, inner.width * inner.height)
        if opaque > 0.02:
            errors.append(f"Ô {i} chưa trong suốt ({opaque:.0%} điểm ảnh bị che): ảnh người dùng sẽ bị khung che.")
    outside = 1 - sum(sw * sh for _, _, sw, sh in checked) / max(1, w * h)
    if checked and outside < 0.05:
        warnings.append("Khung gần như không có viền trang trí.")
    report = {"ok": not errors, "errors": errors, "warnings": warnings, "size": [w, h], "slotCount": len(checked)}
    if errors:
        return report
    fname = hashlib.sha256(("nawstore-frame:" + did).encode()).hexdigest() + ".png"
    entry = {"kind": "frame" if len(checked) == 1 else "photobooth",
             "asset": "assets/filters/" + fname, "size": [w, h], "slots": [list(s) for s in checked]}
    preview = render_draft(png, entry)
    report.update({
        "manifest": {did: entry},
        "catalog": {"id": did, "name": name.strip(), "captureCountHint": len(checked)},
        "assetFile": fname,
        "preview": "data:image/png;base64," + base64.b64encode(preview).decode(),
        "checksum": hashlib.sha256(png).hexdigest(),
    })
    return report


def sample_photos(n: int) -> list:
    """Distinct solid-colour sample photos with a number, to verify slot order."""
    from PIL import ImageDraw
    colours = [(230, 70, 70), (60, 170, 90), (60, 110, 230), (240, 180, 40)]
    out = []
    for i in range(n):
        im = Image.new("RGB", (600, 800), colours[i])
        d = ImageDraw.Draw(im)
        d.ellipse((200, 160, 400, 360), fill=(255, 255, 255))
        d.text((285, 230), str(i + 1), fill=colours[i])
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90)
        out.append((buf.getvalue(), "image/jpeg"))
    return out
