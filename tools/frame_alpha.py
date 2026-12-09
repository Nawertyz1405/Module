"""Conservative alpha audit and repair for registered PhotoBooth overlays.

Never touch previews/icons. Repair only a dominant connected black/white
placeholder inside a known photo slot, preserving all other pixels.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def normalize_image(image, slots):
    rgba = np.array(image.convert("RGBA"))
    h, w = rgba.shape[:2]
    original = rgba.copy()
    details = []
    for x, y, sw, sh in slots:
        if min(x, y) < 0 or min(sw, sh) <= 0 or x + sw > w or y + sh > h:
            raise ValueError("slot outside image")
        roi = rgba[y:y+sh, x:x+sw]
        alpha = roi[:, :, 3]
        before = float(np.mean(alpha < 24))
        status = "already_transparent" if before >= .50 else "review"
        if before < .50:
            rgb = roi[:, :, :3]
            # Do not erase detailed artwork or arbitrary dark pixels.
            # Only repair a nearly solid placeholder covering most of its slot.
            masks = [(rgb.max(axis=2) <= 24), (rgb.min(axis=2) >= 245)]
            for mask in masks:
                if float(mask.mean()) < .80:
                    continue
                n, labels, stats, _ = cv2.connectedComponentsWithStats(
                    mask.astype(np.uint8), connectivity=4)
                if n <= 1:
                    continue
                idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
                region = labels == idx
                if float(region.mean()) < .80 or not region[sh//2, sw//2]:
                    continue
                alpha[region] = 0
                status = "repaired"
                break
        after = float(np.mean(alpha < 24))
        details.append({"slot": [x, y, sw, sh], "status": status,
                        "alpha_before": round(before, 4), "alpha_after": round(after, 4)})
    # Only alpha can change. Existing artwork outside the slots is untouched.
    assert np.array_equal(original[:, :, :3], rgba[:, :, :3])
    return Image.fromarray(rgba, "RGBA"), details, not np.array_equal(original, rgba)


def self_test():
    from PIL import ImageDraw
    im = Image.new("RGBA", (100, 100), (20, 30, 40, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((20, 20, 79, 79), fill=(0, 0, 0, 255))
    out, info, changed = normalize_image(im, [[20, 20, 60, 60]])
    assert changed and info[0]["status"] == "repaired"
    assert out.getpixel((50, 50))[3] == 0
    assert out.getpixel((0, 0)) == im.getpixel((0, 0))
    _, info, changed = normalize_image(out, [[20, 20, 60, 60]])
    assert not changed and info[0]["status"] == "already_transparent"
    colored = Image.new("RGBA", (100, 100), (120, 40, 80, 255))
    _, info, changed = normalize_image(colored, [[20, 20, 60, 60]])
    assert not changed and info[0]["status"] == "review"
    # Preserve a black decorative border outside a white placeholder.
    im = Image.new("RGBA", (100, 100), (0, 0, 0, 255))
    ImageDraw.Draw(im).rectangle((20, 20, 79, 79), fill=(255,255,255,255))
    out, info, changed = normalize_image(im, [[20, 20, 60, 60]])
    assert changed and out.getpixel((50, 50))[3] == 0 and out.getpixel((5,5))[3] == 255


def normalize_catalog(root: Path, presets: dict):
    self_test()
    records = []
    for fid, p in sorted(presets["presets"].items()):
        record = {"id": fid, "asset": p["asset"]}
        try:
            path = (root / p["asset"]).resolve()
            assert path.is_relative_to((root / "assets" / "filters").resolve())
            with Image.open(path) as src:
                assert src.size == tuple(p["size"]), "size mismatch"
                out, slots, changed = normalize_image(src, p["slots"])
            if changed:
                out.save(path, format="PNG", optimize=True)
            record.update({"status": "review" if any(s["status"] == "review" for s in slots)
                           else "repaired" if changed else "already_transparent",
                           "slots": slots})
        except Exception as exc:
            record.update({"status": "error", "reason": str(exc)})
        records.append(record)
    counts = {s: sum(r["status"] == s for r in records)
              for s in ("already_transparent", "repaired", "review", "error")}
    report = {"total": len(records), "counts": counts, "frames": records,
              "method": "known-slot alpha; conservative black/white placeholder repair"}
    path = root / "assets" / "filters" / "frame-alpha-report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("frame alpha audit:", json.dumps(counts), "total:", len(records))
    return report
