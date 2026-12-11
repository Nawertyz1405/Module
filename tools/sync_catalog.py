#!/usr/bin/env python3
"""Add NawStore's own effects and keep every copy of the catalog in sync.

* Ensures the NawStore-original effects below exist in assets/filters/catalog.json
  (new group "NawStore Mới", listed first in the picker) and draws their icons.
* Writes the catalog arrays into scripts/nawstore-config.js (Remote Config).
* Regenerates two generated blocks in scripts/nawstore-ai-client.js:
  - prompts for the NawStore effects;
  - a prompt-hash -> effect key table, so the backend still gets ``effectId``
    (free local filter) when Locket sends the catalog prompt text instead of an id.

Run:  python3 -I tools/sync_catalog.py      (idempotent)
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from nawstore_frames import DESIGNS, build as build_frame  # noqa: E402
import filter_library as LIB  # noqa: E402
from emoji_icons import emoji_for, make_emoji_icon  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageOps  # noqa: E402
from photobooth_themes import DESIGNS as THEME_DESIGNS  # noqa: E402

from custom_frames import load as load_custom_frames  # noqa: E402

DESIGNS.update(THEME_DESIGNS)  # build_frame() looks designs up in this same dict
DESIGNS.update(load_custom_frames())
from quick_stickers import DESIGNS as STICKER_DESIGNS, GROUP as STICKER_GROUP, ICON_SOURCE as STICKER_ART, icon as sticker_icon  # noqa: E402
DESIGNS.update(STICKER_DESIGNS)
from naw_collections import DESIGNS as COLLECTION_DESIGNS, GROUPS as COLLECTION_GROUPS  # noqa: E402
import naw_vip  # noqa: E402
DESIGNS.update(COLLECTION_DESIGNS)

FILTERS = ROOT / "assets" / "filters"
CATALOG = FILTERS / "catalog.json"
CONFIG = ROOT / "scripts" / "nawstore-config.js"
CLIENT = ROOT / "scripts" / "nawstore-ai-client.js"
BASE = "https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/assets/filters/"
GROUP_ID = "group_nawstore"
GROUP_TITLE = "NawStore Mới ✨"
PRESETS = FILTERS / "render-presets.json"
STATUS = ROOT / "tools" / "filter_status.json"
# Display names that were third-party brand names in the reference catalog.
RENAME = {"stk_minecraft": "Khối Pixel 3D"}
KEEP_ASSETS = os.environ.get("NAWSTORE_KEEP_ASSETS") == "1"
FRAME_RES = 2160  # 4K-square overlay canvas: Locket never has to upscale a frame → sharper on device.


def _to_4k(img, slots, S=FRAME_RES):
    """Upscale a (square) frame overlay to S×S with high-quality LANCZOS and scale its slots.

    Frames are already 1:1, so this never distorts. A no-op when already S×S (idempotent)."""
    w, h = img.size
    if (w, h) == (S, S):
        return img, [list(s) for s in slots]
    kx, ky = S / w, S / h
    img = img.convert("RGBA").resize((S, S), Image.LANCZOS)
    slots = [[round(x * kx), round(y * ky), round(sw * kx), round(sh * ky)] for x, y, sw, sh in slots]
    return img, slots


def _enabled_library() -> list:
    """Library effects shown in the menu: only those with a live PASS result."""
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    return [e for e in LIB.NEW if status.get(e[0], {}).get("status") == "PASS"]
# Removed from the menu: the free provider's moderation blocks them (copyrighted characters).
HIDDEN = {"stk_shrek_ogre", "stk_superhero_cape"}

KEEP = ("Keep the person's face, identity, expression, pose, framing and background unchanged. "
        "Do not add new people. If no person is present, return the image unaltered.")

# id, name, colors, sfSymbol, prompt.  ids starting nws_ and listed in
# backend/filters.py LOCAL_FILTERS run as free local filters.
EXTRAS = [
    ("nws_film_vintage", "Film Cổ Điển", ["#B45309", "#FCD34D"], "film",
     "Give the photo a faded vintage 35mm film look with warm highlights, lifted blacks, soft grain and a light leak."),
    ("nws_bw_noir", "Đen Trắng Điện Ảnh", ["#111827", "#6B7280"], "camera.filters",
     "Turn the photo into a high-contrast cinematic black and white image with deep shadows and film grain."),
    ("nws_pencil_sketch", "Ký Họa Bút Chì", ["#78716C", "#D6D3D1"], "pencil",
     "Redraw the photo as a detailed graphite pencil sketch on warm paper."),
    ("nws_neon_glow", "Viền Neon", ["#EC4899", "#22D3EE"], "sparkles",
     "Outline the people and objects in glowing pink-to-cyan neon lines over a darkened photo."),
    ("nws_snow_fall", "Tuyết Rơi", ["#38BDF8", "#E0F2FE"], "snowflake",
     "Add gently falling snowflakes and a cool winter color grade to the photo."),
    ("nws_ao_dai", "Áo Dài", ["#DC2626", "#FBBF24"], "tshirt",
     "Dress the person in an elegant traditional Vietnamese ao dai: a long silk tunic with a high collar "
     "and side slits over loose trousers, in a rich color with subtle embroidered patterns. " + KEEP),
    ("nws_non_la", "Nón Lá", ["#A16207", "#FDE68A"], "sun.max",
     "Put a traditional Vietnamese conical palm-leaf hat (non la) on the person's head, worn naturally "
     "with a thin chin strap and realistic woven texture and shadows. " + KEEP),
    ("nws_tet_lixi", "Tết Lì Xì", ["#B91C1C", "#F59E0B"], "gift",
     "Make it a Vietnamese Lunar New Year photo: the person holds a red lucky-money envelope with gold "
     "patterns, with yellow apricot blossom branches and a few red lanterns around the edges of the frame. " + KEEP),
    ("nws_christmas_sweater", "Áo Len Noel", ["#15803D", "#DC2626"], "snowflake.circle",
     "Dress the person in a cozy knitted Christmas sweater with a red, green and white reindeer and "
     "snowflake pattern. " + KEEP),
    ("nws_cat_buddy", "Mèo Cưng", ["#F97316", "#FED7AA"], "pawprint",
     "Add one small fluffy orange kitten sitting on the person's shoulder, looking at the camera, with "
     "realistic fur, lighting and shadows that match the photo. " + KEEP),
    ("nws_anime_style", "Anime", ["#8B5CF6", "#F472B6"], "wand.and.stars",
     "Redraw the photo in a polished Japanese anime illustration style with clean line art, cel shading "
     "and vivid colors, keeping the same people, pose, clothing, composition and background."),
]


def djb2(text: str) -> str:
    """Same hash as the client's JS (UTF-16 code units)."""
    h = 5381
    raw = text.strip().encode("utf-16-le")
    for i in range(0, len(raw), 2):
        h = ((h << 5) + h + (raw[i] | raw[i + 1] << 8)) & 0xFFFFFFFF
    return format(h, "08x")


def _entry(template: dict, fid, name, colors, symbol, prompt) -> dict:
    e = copy.deepcopy(template)
    url = BASE + hashlib.sha256(("nawstore:" + fid).encode()).hexdigest() + ".png"
    e.update({"uid": fid, "id": fid, "name": name, "prompt": prompt,
              "colors": colors, "captureButtonColors": colors})
    e["icon"].update({"url": url, "iconUrl": url, "remoteImage": url, "sfSymbol": symbol, "emoji": ""})
    for k in ("overlayImageUrl", "overlayImageURL", "imageUrl", "iconUrl"):
        e[k] = url
    return e


def _replace_array(src: str, name: str, value) -> str:
    start = src.index(f"var {name} = [") + len(f"var {name} = ")
    end = src.index("\n];", start) + 2
    # One compact entry per line keeps the script small (Shadowrocket downloads it on every launch).
    body = "[\n" + ",\n".join(json.dumps(v, ensure_ascii=False, separators=(",", ":")) for v in value) + "\n]"
    return src[:start] + body + src[end:]


URL_KEYS = ("overlayImageUrl", "overlayImageURL", "imageUrl", "iconUrl")
ICON_URL_KEYS = ("url", "iconUrl", "remoteImage")
NAW_DECODER = r"""    function nawX(d) {
        var o = JSON.parse(NAW_TJ), k;
        for (k in d) if (k !== "u" && k !== "-" && k !== "i" && k !== "a") o[k] = d[k];
        (d["-"] || []).forEach(function (key) { delete o[key]; });
        var u = NAW_B + d.u + ".png";
        o.uid = o.id;
        o.captureButtonColors = o.colors;
        o.icon = Object.assign({}, d.i || NAW_ICON, { url: u, iconUrl: u, remoteImage: u });
        ["overlayImageUrl", "overlayImageURL", "imageUrl"].forEach(function (key) { if (key in o) o[key] = d.a && key !== "imageUrl" ? NAW_B + d.a + ".png" : u; });
        o.iconUrl = u;
        return o;
    }"""


def _strip(f):
    f = copy.deepcopy(f)
    u = f["icon"]["url"]
    assert u.startswith(BASE) and u.endswith(".png"), f["id"]
    assert all(f["icon"].get(k) == u for k in ICON_URL_KEYS), f["id"]
    assert all(f.get(k, u) == u for k in ("imageUrl", "iconUrl")) and "iconUrl" in f, f["id"]
    overlay = f.get("overlayImageUrl", f.get("overlayImageURL", u))
    assert overlay.startswith(BASE) and overlay.endswith(".png"), f["id"]
    assert all(f.get(k, overlay) == overlay for k in ("overlayImageUrl", "overlayImageURL")), f["id"]
    assert f.get("uid") == f["id"] and f.get("captureButtonColors") == f.get("colors"), f["id"]
    icon = {k: v for k, v in f["icon"].items() if k not in ICON_URL_KEYS}
    for k in URL_KEYS + ("uid", "captureButtonColors", "icon"):
        f.pop(k, None)
    return f, icon, u[len(BASE):-4], overlay[len(BASE):-4]


def _encode_filters(filters):
    """Compact Remote Config catalog: a shared template + per-filter differences.
    Decoded in the script by nawX(); _decode() mirrors it and every entry is round-tripped."""
    stripped = [_strip(f) for f in filters]
    from collections import Counter
    votes = Counter()
    for f, _icon, _u, _a in stripped:
        for k, v in f.items():
            votes[(k, json.dumps(v, sort_keys=True, ensure_ascii=False))] += 1
    template = {}
    for (k, v), n in votes.most_common():
        if k not in template and n > len(filters) // 3 and k not in ("id", "name"):
            template[k] = json.loads(v)
    template["uid"] = ""
    template["captureButtonColors"] = []
    for k in ("overlayImageUrl", "overlayImageURL", "imageUrl"):
        template[k] = ""
    icon_votes = Counter(json.dumps(i, sort_keys=True, ensure_ascii=False) for _f, i, _u, _a in stripped)
    base_icon = json.loads(icon_votes.most_common(1)[0][0])
    rows = []
    for orig, (f, icon, u, a) in zip(filters, stripped):
        d = {k: v for k, v in f.items() if k not in template or template[k] != v}
        missing = [k for k in template if k not in orig and k != "iconUrl"]
        if missing:
            d["-"] = missing
        if icon != base_icon:
            d["i"] = icon
        d["u"] = u
        if a != u:
            d["a"] = a
        rows.append(d)
        assert _decode(d, template, base_icon) == orig, orig["id"]
    return template, base_icon, rows


def _decode(d, template, base_icon):
    o = copy.deepcopy(template)
    o.update({k: v for k, v in d.items() if k not in ("u", "-", "i", "a")})
    for k in d.get("-", []):
        o.pop(k, None)
    u = BASE + d["u"] + ".png"
    o["uid"] = o["id"]
    o["captureButtonColors"] = o["colors"]
    o["icon"] = dict(d.get("i", base_icon), url=u, iconUrl=u, remoteImage=u)
    for k in ("overlayImageUrl", "overlayImageURL", "imageUrl"):
        if k in o:
            o[k] = BASE + d["a"] + ".png" if "a" in d and k != "imageUrl" else u
    o["iconUrl"] = u
    return o


def _write_filters(src, filters):
    template, base_icon, rows = _encode_filters(filters)
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    block = ("    // naw-filters:begin (generated by tools/sync_catalog.py)\n"
             f"    var NAW_B = {j(BASE)};\n"
             f"    var NAW_TJ = {j(j(template))};\n"
             f"    var NAW_ICON = {j(base_icon)};\n"
             + NAW_DECODER + "\n"
             "    var locketAIFilters = [\n" + ",\n".join(j(r) for r in rows) + "\n].map(nawX);\n"
             "    // naw-filters:end")
    if "// naw-filters:begin" in src:
        a = src.index("    // naw-filters:begin")
        b = src.index("// naw-filters:end", a) + len("// naw-filters:end")
    else:
        a = src.index("    var locketAIFilters = [")
        b = src.index("\n];", a) + 3
    return src[:a] + block + src[b:]


def _replace_block(src: str, tag: str, body: str) -> str:
    begin, end = f"// <{tag}>", f"// </{tag}>"
    pat = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.S)
    if not pat.search(src):
        raise SystemExit(f"marker {tag} missing in client")
    return pat.sub(lambda _: begin + "\n" + body + "\n    " + end, src)


def _client_tables(src: str) -> tuple[dict, dict]:
    def obj(var, stop):
        i = src.index(f"var {var} = ") + len(f"var {var} = ")
        j = src.index(stop, i)
        text = src[i:j].strip().rstrip(";")
        text = re.sub(r"(?m)^\s*//[^\n]*$", "", text)
        text = re.sub(r",(\s*})", r"\1", text)
        return json.loads(text)
    return obj("prompts", "// Generated by tools/sync_catalog.py"), obj("promptAliases", "// Number of transparent")


BOOTH_GROUPS = [  # (group id, title, slot count) - Photobooth split by number of photos
    ("group_frames", "Khung 1 ảnh 🖼️", 1),
    ("group_photobooth_2", "Photobooth 2 ảnh 📸", 2),
    ("group_photobooth_3", "Photobooth 3 ảnh 📸", 3),
    ("group_photobooth", "Photobooth 4 ảnh 📸", 4),
]


def _slot_counts(presets: dict) -> dict:
    """Slot count of every composition id: NawStore presets + the client's reference table."""
    src = CLIENT.read_text(encoding="utf-8")
    i = src.index("var compositions = {")
    j = src.index("};", i)
    counts = {k: int(v) for k, v in re.findall(r'"([a-z0-9_]+)":\s*(\d)', src[i:j])}
    counts.update({k: len(v["slots"]) for k, v in presets["presets"].items()})
    return counts


def _split_booth_groups(groups: list, presets: dict, by_id: dict) -> list:
    counts = _slot_counts(presets)
    ids = {g[0] for g in BOOTH_GROUPS}
    booth = [g for g in groups if g["id"] in ids]
    if not booth:
        return groups
    seen, members = set(), []
    for g in booth:  # keep the existing order, compositions only (no AI effects)
        for x in g.get("filterIds", []):
            if x in counts and x in by_id and x not in seen:
                seen.add(x)
                members.append(x)
    template = next(g for g in booth if g["id"] == "group_photobooth") if any(
        g["id"] == "group_photobooth" for g in booth) else booth[0]
    out = []
    for gid, title, n in BOOTH_GROUPS:
        g = copy.deepcopy(template)
        g["id"] = gid
        chosen = [x for x in members if counts[x] == n]
        for k, v in list(g.items()):
            if k in ("title", "name"):
                g[k] = {"en": title, "vi": title} if isinstance(v, dict) else title
            elif isinstance(v, list) and all(isinstance(x, str) for x in v):
                g[k] = list(chosen)
        if chosen:
            out.append(g)
    first = groups.index(booth[0])
    rest = [g for g in groups if g["id"] not in ids]
    return rest[:first] + out + rest[first:]


def _thumbnail(asset: Path, slots, out: Path) -> None:
    """Menu tile for a frame: the frame over grey photo placeholders (slots are see-through)."""
    frame = Image.open(asset).convert("RGBA")
    base = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    for x, y, w, h in slots:
        d.rectangle((x, y, x + w, y + h), fill=(209, 209, 214, 255))
        r = min(w, h) * 0.16
        cx, cy = x + w / 2, y + h * 0.45
        d.ellipse((cx - r, cy - r * 1.1, cx + r, cy + r * 0.9), fill=(235, 235, 240, 255))
        d.pieslice((cx - r * 2.1, cy + r * 1.1, cx + r * 2.1, cy + r * 4.6), 180, 360, fill=(235, 235, 240, 255))
        d.rectangle((x, y, x + w, y + h), outline=None)
    # keep the placeholder inside the slot only
    clip = Image.new("L", frame.size, 0)
    ImageDraw.Draw(clip).rectangle((0, 0) + frame.size, fill=0)
    for x, y, w, h in slots:
        ImageDraw.Draw(clip).rectangle((x, y, x + w, y + h), fill=255)
    base.putalpha(Image.composite(base.getchannel("A"), clip, clip))
    base.alpha_composite(frame)
    # Uniform square tile: shrink the whole frame to fit a 480x480 cell (nothing cropped,
    # so titles stay readable) over a soft blurred fill of itself, keeping the menu grid
    # even regardless of the frame's native aspect ratio. Preview only; capture is untouched.
    sq = 480
    flat = Image.new("RGBA", base.size, (255, 255, 255, 255))
    flat.alpha_composite(base)
    bg = ImageOps.fit(flat.convert("RGB"), (sq, sq), method=Image.LANCZOS, centering=(0.5, 0.5))
    bg = bg.filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
    fg = base.copy()
    fg.thumbnail((sq, sq), Image.LANCZOS)
    bg.alpha_composite(fg, ((sq - fg.width) // 2, (sq - fg.height) // 2))
    bg.save(out, format="PNG", optimize=True)


def _icons_and_groups(cat: dict, presets: dict) -> None:
    """Emoji icons for effects, placeholder thumbnails for frames; one group per filter
    (Locket shows a filter only in the first group that lists it)."""
    for f in cat["filters"]:
        preset = presets["presets"].get(f["id"])
        if preset and f["id"] in STICKER_DESIGNS:
            fn = hashlib.sha256(b"nawstore-sticker-icon:" + (ROOT / preset["asset"]).read_bytes()).hexdigest() + ".png"
            if not (FILTERS / fn).exists():
                sticker_icon(STICKER_ART[f["id"]]).save(FILTERS / fn, format="PNG", optimize=True)
        elif preset:
            fn = hashlib.sha256(b"nawstore-thumb:" + (ROOT / preset["asset"]).read_bytes()).hexdigest() + ".png"
            if not (FILTERS / fn).exists():
                _thumbnail(ROOT / preset["asset"], preset["slots"], FILTERS / fn)
        else:
            emoji = emoji_for(f["id"], f.get("name", ""))
            fn = hashlib.sha256(("nawstore-emoji:" + f["id"] + emoji).encode()).hexdigest() + ".png"
            if not (FILTERS / fn).exists():
                make_emoji_icon(FILTERS / fn, emoji)
        url = BASE + fn
        if isinstance(f.get("icon"), dict):
            f["icon"].update({"url": url, "iconUrl": url, "remoteImage": url})
        for k in ("overlayImageUrl", "overlayImageURL", "imageUrl", "iconUrl"):
            if k in f or k == "iconUrl":
                f[k] = BASE + Path(preset["asset"]).name if preset and k in ("overlayImageUrl", "overlayImageURL") else url
    seen, groups = set(), []
    for g in cat["groups"]:
        known = {f["id"] for f in cat["filters"]}
        ids = [x for x in g.get("filter_ids", g.get("filterIds", [])) if x not in seen and x in known]
        seen.update(ids)
        if not ids:
            continue
        for k in ("filter_ids", "filterIds"):
            if k in g:
                g[k] = list(ids)
        groups.append(g)
    cat["groups"] = groups


def _locked_tiles(cat: dict) -> dict:
    """'Ngoại lệ' frames: a blurred padlock tile per frame (shown to accounts that are
    not allowed) and the card returned if such an account still shoots with it."""
    locked = {}
    for f in cat["filters"]:
        if not f["id"].startswith("nws_c_vip_"):
            continue
        thumb = FILTERS / Path(f["iconUrl"]).name
        fn = hashlib.sha256(b"nawstore-lock:" + thumb.read_bytes()).hexdigest() + ".png"
        if not (FILTERS / fn).exists():
            naw_vip.locked_tile(Image.open(thumb)).save(FILTERS / fn, format="PNG", optimize=True)
        locked[f["id"]] = fn[:-4]
    card = ROOT / "assets" / "booth" / "locked.jpg"
    if not card.exists():
        naw_vip.locked_card().save(card, format="JPEG", quality=90)
    return locked


def _locked_js(locked: dict) -> str:
    return ("    var NAW_LOCKED = " + json.dumps(locked) + ";\n"
            "    var NAW_ALLOWED = " + json.dumps(list(naw_vip.ALLOWED)) + ";")


def _group_childhood(cat: dict, presets: dict) -> None:
    """Group only actual imported childhood frames, without duplicate menu entries."""
    members = [f["id"] for f in cat["filters"]
               if f["id"].startswith("cf_tuoi_tho_") and f["id"] in presets["presets"]]
    ids = set(members)
    template = next((g for g in cat["groups"] if g["id"] == "group_photobooth"), None)
    if not members or template is None:
        return
    groups = [g for g in cat["groups"] if g["id"] != "group_tuoi_tho"]
    for g in groups:
        for k in ("filterIds", "filter_ids"):
            if k in g:
                g[k] = [x for x in g[k] if x not in ids]
    title = "BST Tuổi thơ 📺"
    g = copy.deepcopy(template)
    g.update({"id": "group_tuoi_tho", "title": {"en": title, "vi": title},
              "filterIds": members, "filter_ids": members})
    groups = [x for x in groups if x.get("filterIds")]
    at = next((i + 1 for i, x in enumerate(groups) if x["id"] == "group_le_lat"), len(groups))
    groups.insert(at, g)
    cat["groups"] = groups
    cat["pickerIds"] = [x for x in cat["pickerIds"] if x not in ids]
    cat["pickerIds"] = members + cat["pickerIds"]



def _group_idols(cat: dict, presets: dict) -> None:
    """Keep imported idol frames in their own collection."""
    prefix = "cf_than_tuong_"
    order = ("bts", "rm", "jin", "suga", "jhope", "jimin", "v", "jungkook",
             "blackpink", "jisoo", "jennie", "rose", "lisa",
             "ronaldo", "messi", "neymar", "sonk", "hieuthuhai", "sontung", "j97")
    present = {f["id"] for f in cat["filters"]
               if f["id"].startswith(prefix) and f["id"] in presets["presets"]}
    members = [prefix + key for key in order if prefix + key in present]
    members += sorted(present - set(members))
    groups = [g for g in cat["groups"] if g["id"] != "group_than_tuong"]
    template = next((g for g in groups if g["id"] == "group_photobooth"), None)
    if not members or template is None:
        cat["groups"] = groups
        return
    ids = set(members)
    for g in groups:
        for k in ("filterIds", "filter_ids"):
            if k in g:
                g[k] = [x for x in g[k] if x not in ids]
    g = copy.deepcopy(template)
    title = "BST Thần tượng ⭐"
    g.update({"id": "group_than_tuong", "title": {"en": title, "vi": title},
              "filterIds": members, "filter_ids": members})
    at = next((i + 1 for i, item in enumerate(groups) if item["id"] == "group_tuoi_tho"),
              next((i + 1 for i, item in enumerate(groups) if item["id"] == "group_le_lat"), len(groups)))
    groups.insert(at, g)
    cat["groups"] = groups
    cat["pickerIds"] = members + [x for x in cat["pickerIds"] if x not in ids]



# Explicit groups for original frames supplied by the owner.
OWNER_FRAME_GROUPS = (
    ("group_banh_beo", "Bánh bèo nhào zô 🐽",
     ("cute_03_hello_kitty", "cute_04_kuromi_purple", "cute_10_locket_yellow_4slots")),
    ("group_locket", "Locket 💛",
     ("locket_01_pink_purple_4slots", "locket_02_y2k_neon_4slots")),
    ("group_aesthetic", "Aesthetic ✨",
     ("aesthetic_03_red_tv_3slots", "aesthetic_07_snoopy_navy_2slots",
      "aesthetic_08_spiderman_2slots")),
    ("group_hai_huoc", "Rạp xiếc trung ương 🤡",
     ("meme_01_museum_frame", "meme_02_bodybuilder_face", "meme_06_drake_2slots",
      "meme_07_sieu_ba_khi_smoke", "meme_08_free_fire_4slots",
      "meme_09_sieu_ba_khi_flame")),
)


def _group_owner_frames(cat: dict, presets: dict) -> None:
    """Route available imported originals without changing other frame entries."""
    groups = cat["groups"]
    template = next((g for g in groups if g["id"] == "group_photobooth"), None)
    if template is None:
        return
    present = {f["id"] for f in cat["filters"] if f["id"] in presets["presets"]}
    for gid, title, filenames in OWNER_FRAME_GROUPS:
        members = ["cf_" + name for name in filenames if "cf_" + name in present]
        if not members:
            continue
        ids = set(members)
        target = next((g for g in groups if g["id"] == gid), None)
        for g in groups:
            for k in ("filterIds", "filter_ids"):
                if k in g:
                    g[k] = [x for x in g[k] if x not in ids]
        if target is None:
            target = copy.deepcopy(template)
            target.update({"id": gid, "title": {"en": title, "vi": title},
                           "filterIds": [], "filter_ids": []})
            at = next((i + 1 for i, g in enumerate(groups) if g["id"] == "group_banh_beo"), len(groups))
            groups.insert(at, target)
        merged = list(dict.fromkeys(target.get("filterIds", target.get("filter_ids", [])) + members))
        target["filterIds"] = merged
        target["filter_ids"] = list(merged)
        cat["pickerIds"] = list(dict.fromkeys(cat["pickerIds"] + members))


def main() -> None:
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    template = next(f for f in cat["filters"] if f["id"] == "stk_golden_hour")
    by_id = {f["id"]: i for i, f in enumerate(cat["filters"])}
    ids = []
    for fid, name, colors, symbol, prompt in EXTRAS:
        e = _entry(template, fid, name, colors, symbol, prompt)
        if fid in by_id:
            cat["filters"][by_id[fid]] = e
        else:
            cat["filters"].append(e)
        ids.append(fid)

    # Filter library (spec section 6): only live-tested effects enter the menu.
    lib = _enabled_library()
    lib_ids = {e[0] for e in LIB.NEW}
    cat["filters"] = [f for f in cat["filters"] if f["id"] not in lib_ids]
    for fid, name, colors, symbol, prompt in lib:
        e = _entry(template, fid, name, colors, symbol, prompt)
        cat["filters"].append(e)
    for f in cat["filters"]:
        if f["id"] in RENAME:
            f["name"] = RENAME[f["id"]]

    # NawStore Photobooth/frame designs: overlay PNG + render preset + catalog entry.
    presets = json.loads(PRESETS.read_text(encoding="utf-8"))
    # Owner frames whose PNG was removed from custom_frames/ leave the menu too.
    gone = {k for k in presets["presets"] if k.startswith(("cf_", "nws_sk_", "nws_c_", "nws_t_")) and k not in DESIGNS}
    for k in gone:
        presets["presets"].pop(k)
    cat["filters"] = [f for f in cat["filters"] if f["id"] not in gone]
    cat["pickerIds"] = [p for p in cat["pickerIds"] if p not in gone]
    frame_ids = {"photobooth": [], "frame": [], "sticker": [], "collection": []}
    for fid, (name, colors, symbol, build) in DESIGNS.items():
        kind, size, slots, img = build_frame(fid)
        img, slots = _to_4k(img, slots)
        size = (FRAME_RES, FRAME_RES)
        fn = hashlib.sha256(("nawstore-frame:" + fid).encode()).hexdigest() + ".png"
        # In CI (custom_frames workflow) keep the committed artwork byte-for-byte; only new/owner files are written.
        if not (KEEP_ASSETS and (FILTERS / fn).exists() and not fid.startswith(("cf_", "nws_sk_"))):
            img.save(FILTERS / fn, format="PNG", optimize=True)
        presets["presets"][fid] = {"kind": kind, "asset": "assets/filters/" + fn,
                                   "size": list(size), "slots": slots}
        tpl = next(f for f in cat["filters"] if f["id"] == ("photobooth_4cut" if kind == "photobooth" else "pb_single_film_nostalgia"))
        e = copy.deepcopy(tpl)
        url = BASE + fn
        e.update({"uid": fid, "id": fid, "name": name, "prompt": fid, "ptbFrameId": fid,
                  "captureCountHint": len(slots), "colors": colors, "captureButtonColors": colors,
                  "tintColor": colors[0]})
        e["icon"].update({"url": url, "iconUrl": url, "remoteImage": url, "sfSymbol": symbol})
        if "symbol" in e["icon"]:
            e["icon"]["symbol"] = symbol
        for k in ("overlayImageUrl", "overlayImageURL", "imageUrl", "iconUrl"):
            e[k] = url
        by_id = {f["id"]: i for i, f in enumerate(cat["filters"])}
        if fid in by_id:
            cat["filters"][by_id[fid]] = e
        else:
            cat["filters"].append(e)
        frame_ids["sticker" if fid in STICKER_DESIGNS else "collection" if fid in COLLECTION_DESIGNS else kind].append(fid)
    # Imported/static frames that are not rebuilt above: upscale their PNGs to 4K too.
    for fid, p in presets["presets"].items():
        if fid in DESIGNS or tuple(p["size"]) == (FRAME_RES, FRAME_RES):
            continue
        with Image.open(ROOT / p["asset"]) as im:
            img4, slots4 = _to_4k(im, p["slots"])
        fn = hashlib.sha256(("nawstore-4k:" + fid).encode()).hexdigest() + ".png"
        if not (FILTERS / fn).exists():
            img4.save(FILTERS / fn, format="PNG", optimize=True)
        p.update({"asset": "assets/filters/" + fn, "size": [FRAME_RES, FRAME_RES], "slots": slots4})
    from frame_alpha import normalize_catalog
    normalize_catalog(ROOT, presets)
    PRESETS.write_text(json.dumps(presets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for g in cat["groups"]:
        add = frame_ids["photobooth"] if g["id"] == "group_photobooth" else frame_ids["frame"] if g["id"] == "group_frames" else []
        for k, v in g.items():
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                g[k] = add + [x for x in v if x not in add and x not in HIDDEN]
    cat["filters"] = [f for f in cat["filters"] if f["id"] not in HIDDEN]
    by_id = {f["id"]: i for i, f in enumerate(cat["filters"])}

    gtemplate = copy.deepcopy(next(g for g in cat["groups"] if g["id"] == "group_hot_ai_3d"))
    group = gtemplate
    group["id"] = GROUP_ID
    for k, v in list(group.items()):
        if k in ("title", "name") and isinstance(v, dict):
            group[k] = {"en": GROUP_TITLE, "vi": GROUP_TITLE}
        elif k in ("title", "name"):
            group[k] = GROUP_TITLE
        elif isinstance(v, list) and v and all(isinstance(x, str) and x in by_id or x in ids for x in v):
            group[k] = list(ids)
    cat["groups"] = [group] + [g for g in cat["groups"] if g["id"] != GROUP_ID]
    cat["groups"] = _split_booth_groups(cat["groups"], presets, by_id)
    lib_groups = []
    library_group_ids = {g[0] for g in LIB.GROUPS}
    for gid, title, members in LIB.GROUPS:
        g = copy.deepcopy(gtemplate)
        g["id"] = gid
        chosen = [x for x in members if x in by_id]
        for k, v in list(g.items()):
            if k in ("title", "name"):
                g[k] = {"en": title, "vi": title} if isinstance(v, dict) else title
            elif isinstance(v, list) and all(isinstance(x, str) for x in v):
                g[k] = list(chosen)
        if chosen:
            lib_groups.append(g)
    cat["groups"] = lib_groups + [g for g in cat["groups"] if g["id"] not in library_group_ids]
    # Quick stickers (no AI): their own group, first in the menu.
    sg = copy.deepcopy(gtemplate)
    sg["id"] = STICKER_GROUP[0]
    for k, v in list(sg.items()):
        if k in ("title", "name"):
            sg[k] = {"en": STICKER_GROUP[1], "vi": STICKER_GROUP[1]} if isinstance(v, dict) else STICKER_GROUP[1]
        elif isinstance(v, list) and all(isinstance(x, str) for x in v):
            sg[k] = list(frame_ids["sticker"])
    rest = [g for g in cat["groups"] if g["id"] != STICKER_GROUP[0]]
    at = 1 if rest and rest[0]["id"] == "group_studio_ai" else 0  # right after "Tạo diện mạo" Studio
    # Locket Gold by Naw collections (BST Noel, BST Tết, Lễ lạt, Đọc To Lên): one group each.
    coll = []
    for cid, ctitle, members in COLLECTION_GROUPS:
        cg = copy.deepcopy(gtemplate)
        cg["id"] = cid
        for k, v in list(cg.items()):
            if k in ("title", "name"):
                cg[k] = {"en": ctitle, "vi": ctitle} if isinstance(v, dict) else ctitle
            elif isinstance(v, list) and all(isinstance(x, str) for x in v):
                cg[k] = list(members)
        coll.append(cg)
    cids = {c["id"] for c in coll}
    rest = [g for g in rest if g["id"] not in cids]
    cat["groups"] = rest[:at] + [sg] + coll + rest[at:]
    new = frame_ids["sticker"] + frame_ids["collection"] + [x for _, _, m in LIB.GROUPS for x in m if x in by_id] + ids + frame_ids["photobooth"] + frame_ids["frame"]
    new = list(dict.fromkeys(new))
    cat["pickerIds"] = new + [p for p in cat["pickerIds"] if p not in new and p not in HIDDEN]
    _icons_and_groups(cat, presets)
    _group_childhood(cat, presets)
    _group_idols(cat, presets)
    _group_owner_frames(cat, presets)
    locked = _locked_tiles(cat)
    CATALOG.write_text(json.dumps(cat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    cfg = CONFIG.read_text(encoding="utf-8")
    cfg = _write_filters(cfg, cat["filters"])
    cfg = _replace_array(cfg, "locketAIGroups", cat["groups"])
    cfg = _replace_array(cfg, "locketAIPickerIds", cat["pickerIds"])
    cfg = _replace_block(cfg, "nawstore-locked", _locked_js(locked))
    CONFIG.write_text(cfg, encoding="utf-8")

    client = CLIENT.read_text(encoding="utf-8")
    extra_prompts = ",\n".join(f"        {json.dumps(fid)}: {json.dumps(p, ensure_ascii=False)}"
                               for fid, _, _, _, p in EXTRAS + LIB.NEW)
    client = _replace_block(client, "nawstore-extra-prompts", extra_prompts + ",")
    comps = ",\n".join(f"        {json.dumps(fid)}: {len(presets['presets'][fid]['slots'])}" for fid in DESIGNS)
    client = _replace_block(client, "nawstore-compositions", comps + ",")
    client = _replace_block(client, "nawstore-locked", _locked_js(locked))
    prompts, aliases = _client_tables(client)
    table = {}
    for f in cat["filters"]:
        key = f["id"] if f["id"] in prompts else aliases.get(f["id"])
        if f.get("prompt") and key:
            table[djb2(f["prompt"])] = key
    for key, p in prompts.items():
        table.setdefault(djb2(p), key)
    rows = ",\n".join(f'        "{h}": {json.dumps(k)}' for h, k in sorted(table.items()))
    client = _replace_block(client, "nawstore-prompt-hashes", rows)
    CLIENT.write_text(client, encoding="utf-8")
    print(f"catalog: {len(cat['filters'])} filters, {len(cat['groups'])} groups; "
          f"{len(EXTRAS)} NawStore effects; {len(table)} prompt hashes")


if __name__ == "__main__":
    main()
