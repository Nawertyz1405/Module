"""Offline, bounded photo composition with repository-owned PNG overlays.

Only the caller downloads source photos. This module never opens URLs, makes
provider calls, or writes source images to disk.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import warnings

from .facecrop import centering, find_faces

try:
    from PIL import Image, ImageOps
except ImportError:  # Keep health and the independent AI route available.
    Image = ImageOps = None


MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 25_000_000
REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ASSET_ROOT = REPOSITORY_ROOT / "assets" / "filters"
DEFAULT_MANIFEST_PATH = DEFAULT_ASSET_ROOT / "render-presets.json"
CANONICAL_PRESET_IDS = frozenset((
    "frame_berry_days", "frame_happy_snap", "frame_sky_diary",
    "photobooth_4cut", "photobooth_cute", "pb_holo_4cut",
    "pb_scrapbook_ripped_4cut", "pb_ripped_paper_4cut", "pb_denim_ripped_2x2",
    "frame_classic_pb", "sticker_b_nh_lu_n_minh_tu", "cmt_locket",
    "khung_hello_kitty_pastel_ng_t_ng_o", "khung_hello_kitty_h_ng_pastel",
    "khung_nh_n_pastel_vi_n_ren", "khung_nh_hoa_pastel_vi_n_xanh_m_nh",
    "khung_nh_vu_ng_m_ng_nh_n_b_c", "khung_kh_ng_gian_xanh_pastel",
    "khung_vu_ng_ng_i_sao_h_ng_pastel", "khung_nh_pastel_vi_n_s_h_i_c_u",
    "khung_nh_shin_chan_vi_n_m_nh", "khung_anh_o_kitty_v_sao",
    "khung_xanh_v_tay_sao_v_ng", "sinh_nh_t_hello_kitty_ho_i_c",
    "pb_single_y2k_silver_holo", "pb_single_denim_ripped", "pb_single_film_nostalgia",
    # NawStore originals (tools/nawstore_frames.py)
    "nws_pb_film_strip", "nws_pb_tet", "nws_pb_noel", "nws_pb_bestie",
    "nws_frame_polaroid", "nws_frame_tet", "nws_frame_noel",
    "nws_pb2_couple", "nws_pb2_film", "nws_pb2_sky",
    "nws_frame_lace", "nws_frame_y2k", "nws_frame_floral",
    "nws_pb_scrapbook", "nws_pb_starrainbow", "nws_pb_galaxy",
    "nws_pb_birthday", "nws_pb2_kitty",
    "nws_pb_teddy", "nws_frame_bunny", "nws_pb2_puppy", "nws_pb3_film", "nws_pb3_cyber", "nws_pb3_matcha",
    "nws_pb3_coquette", "nws_pb3_seoul", "nws_pb3_gold",
))
# NawStore theme library (tools/themes.py): nws_t_<theme>_<layout>
# plus owner-added frames from custom_frames/ (tools/custom_frames.py): cf_<name>
THEME_PRESET_ID = re.compile(r"nws_t_[a-z0-9]{2,12}_(?:1|2s|2v|2p|3r|3s|3[a-f]|4)|cf_[a-z0-9_]{2,60}|nws_sk_[a-z0-9]{2,20}|nws_c_[a-z]{2,8}_[a-z0-9]{1,20}")
ASSET_PATH = re.compile(r"assets/filters/[a-f0-9]{64}\.png\Z")
MIME_FORMAT = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}


class CompositionError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _fail(status, code, message):
    raise CompositionError(status, code, message)


@dataclass(frozen=True)
class Preset:
    asset: Path
    size: tuple[int, int]
    slots: tuple[tuple[int, int, int, int], ...]
    overlapping_bounds: bool


def _dimensions(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(part) is int and part > 0 for part in value)
            and value[0] * value[1] <= MAX_PIXELS)


def _load_preset(preset_id, manifest_path=None, asset_root=None):
    if not isinstance(preset_id, str) or not re.fullmatch(r"[a-z0-9_]{1,100}", preset_id):
        _fail(400, "unknown_preset", "Choose a supported frame or Photobooth preset.")
    try:
        manifest_file = Path(manifest_path or DEFAULT_MANIFEST_PATH)
        if manifest_file.stat().st_size > 256 * 1024:
            raise ValueError()
        manifest = json.loads(manifest_file.read_bytes())
        if not isinstance(manifest, dict) or manifest.get("version") != 1:
            raise ValueError()
        presets = manifest["presets"]
        aliases = manifest.get("aliases", {})
        if not isinstance(presets, dict) or not isinstance(aliases, dict):
            raise ValueError()
        canonical = aliases.get(preset_id, preset_id)
        if canonical not in CANONICAL_PRESET_IDS and not THEME_PRESET_ID.fullmatch(canonical):
            _fail(400, "unknown_preset", "Choose a supported frame or Photobooth preset.")
        if canonical not in presets:
            raise ValueError()
        entry = presets[canonical]
        if not isinstance(entry, dict) or entry.get("kind") not in ("frame", "photobooth"):
            raise ValueError()
        size, slots, asset = entry.get("size"), entry.get("slots"), entry.get("asset")
        if not _dimensions(size) or not isinstance(slots, list) or len(slots) not in (1, 2, 3, 4):
            raise ValueError()
        if (entry["kind"] == "frame" and len(slots) != 1
                or entry["kind"] == "photobooth" and len(slots) not in (2, 3, 4)):
            raise ValueError()
        if not isinstance(asset, str) or not ASSET_PATH.fullmatch(asset):
            raise ValueError()
        checked_slots = []
        overlapping_bounds = False
        for slot in slots:
            if (not isinstance(slot, list) or len(slot) != 4
                    or any(type(part) is not int for part in slot)):
                raise ValueError()
            x, y, width, height = slot
            if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > size[0] or y + height > size[1]:
                raise ValueError()
            # Slanted photo windows may have intersecting bounding boxes.
            if any(x < bx + bw and bx < x + width and y < by + bh and by < y + height
                   for bx, by, bw, bh in checked_slots):
                overlapping_bounds = True
            checked_slots.append(tuple(slot))
        root = Path(asset_root or DEFAULT_ASSET_ROOT).resolve()
        asset_path = (root / Path(asset).name).resolve()
        if not asset_path.is_relative_to(root) or not asset_path.is_file():
            raise ValueError()
        if asset_path.stat().st_size > MAX_IMAGE_BYTES:
            raise ValueError()
        return Preset(asset_path, tuple(size), tuple(checked_slots), overlapping_bounds)
    except CompositionError:
        raise
    except (ValueError, TypeError, KeyError, OSError, OverflowError):
        _fail(503, "composition_unavailable", "The local composition preset is unavailable.")


def validate_composition_request(preset_id, source_count, *, manifest_path=None, asset_root=None):
    """Validate local preset/count before any source DNS lookup or download."""
    preset = _load_preset(preset_id, manifest_path, asset_root)
    if type(source_count) is not int or source_count != len(preset.slots):
        _fail(400, "invalid_source_count", "Provide exactly one source photo per slot.")
    return preset


def _decode(data, mime, *, overlay=False):
    if (not isinstance(data, bytes) or not data or len(data) > MAX_IMAGE_BYTES
            or mime not in MIME_FORMAT):
        raise ValueError()
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(data), formats=(MIME_FORMAT[mime],)) as check:
            if (check.format != MIME_FORMAT[mime] or check.width * check.height > MAX_PIXELS
                    or check.width < 1 or check.height < 1 or getattr(check, "n_frames", 1) != 1):
                raise ValueError()
            if overlay and "A" not in check.getbands() and "transparency" not in check.info:
                raise ValueError()
            check.verify()
        with Image.open(io.BytesIO(data), formats=(MIME_FORMAT[mime],)) as source:
            source.load()  # Signature checks alone cannot establish valid pixels.
            oriented = ImageOps.exif_transpose(source)
            try:
                return oriented.convert("RGBA")
            finally:
                if oriented is not source:
                    oriented.close()


def _window_masks(alpha, slots):
    import cv2
    import numpy as np

    # Use half opacity to ignore the faint halo left by Lanczos resizing.
    _, labels, stats, _ = cv2.connectedComponentsWithStats(
        (np.asarray(alpha) < 128).astype("uint8"), connectivity=4)
    windows, masks, used = [], [], set()
    for x, y, w, h in slots:
        label = int(labels[y+h//2, x+w//2])
        if not label or label in used:
            raise ValueError("Expected a distinct window at each slot centre")
        used.add(label)
        left, top, width, height, area = map(int, stats[label])
        if (area < w*h*.4 or abs(left-x) > .15*w or abs(top-y) > .15*h
                or abs(width-w) > .15*w or abs(height-h) > .15*h):
            raise ValueError("Window is inconsistent with the preset")
        # Preserve the entire slanted window even if the saved box was trimmed.
        windows.append((left, top, width, height))
        region = labels[top:top+height, left:left+width]
        mask = (region == label).astype("uint8") * 255
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
        mask[(region != 0) & (region != label)] = 0
        masks.append(Image.fromarray(mask))
    return tuple(windows), masks


class _BoundedOutput(io.BytesIO):
    def write(self, value):
        if self.tell() + len(value) > MAX_IMAGE_BYTES:
            raise ValueError()
        return super().write(value)


def compose_images(images, preset_id, *, manifest_path=None, asset_root=None):
    """Compose the submitted photos in slot order without filling missing captures."""
    if Image is None:
        _fail(503, "composition_unavailable", "The local image composer is unavailable.")
    if not isinstance(images, list) or not 1 <= len(images) <= 4:
        _fail(400, "invalid_source_count", "Provide exactly one source photo per slot.")
    preset = validate_composition_request(preset_id, len(images), manifest_path=manifest_path, asset_root=asset_root)
    overlay = None
    masks = []
    try:
        overlay = _decode(preset.asset.read_bytes(), "image/png", overlay=True)
        if overlay.size != preset.size:
            raise ValueError()
        alpha = overlay.getchannel("A")
        try:
            if preset.overlapping_bounds:
                windows, masks = _window_masks(alpha, preset.slots)
                preset = Preset(preset.asset, preset.size, windows, True)
            if any(alpha.crop((x, y, x + w, y + h)).getextrema()[0] == 255 for x, y, w, h in preset.slots):
                raise ValueError()
        finally:
            alpha.close()
    except Exception:
        if overlay is not None:
            overlay.close()
        _fail(503, "composition_unavailable", "The local composition preset is unavailable.")
    canvas = Image.new("RGBA", preset.size, (255, 255, 255, 255))
    try:
        for source_index, image in enumerate(images):
            try:
                if not isinstance(image, tuple) or len(image) != 2:
                    raise ValueError()
                source = _decode(*image)
            except Exception:
                _fail(415, "invalid_image", "The source must be a valid PNG, JPEG or WebP image.")
            try:
                x, y, width, height = preset.slots[source_index]
                faces = find_faces(source)
                # Place the crop so the faces (with headroom) stay inside the slot;
                # without a face, bias it toward the top as before.
                fitted = ImageOps.fit(source, (width, height), method=Image.Resampling.LANCZOS,
                                      centering=centering(source.size, (width, height), faces))
                try:
                    if masks:
                        fitted.putalpha(Image.composite(fitted.getchannel("A"), Image.new("L", fitted.size), masks[source_index]))
                    canvas.alpha_composite(fitted, (x, y))
                finally:
                    fitted.close()
            finally:
                source.close()
        canvas.alpha_composite(overlay)
        try:
            with _BoundedOutput() as output:
                # New canvas and explicit options exclude input EXIF, ICC, text,
                # GPS and orientation metadata from the public output.
                canvas.save(output, format="PNG", compress_level=1)
                generated = output.getvalue()
        except Exception:
            _fail(413, "composition_too_large", "The composed image exceeds the output size limit.")
        return generated, "image/png", {"sourceImageCount": len(images), "slotCount": len(preset.slots)}
    finally:
        for mask in masks:
            mask.close()
        canvas.close()
        overlay.close()
