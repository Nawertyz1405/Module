#!/usr/bin/env python3
"""Live-test filter library effects against the real Render backend.

Writes one result per effect to tools/filter_status.json:
  PASS     real output image, different from the source, expected processing
  FAIL     backend answered but the output is wrong
  BLOCKED  provider moderation refused (generation_blocked)
  QUOTA    provider out of free quota (provider_rate_limited) - retry another day
  ERROR    transport/other error

Only PASS effects are put in the Locket menu by tools/sync_catalog.py.
No API key is used here: only the public app gate token baked into the client.

Usage: python3 -I tools/live_test_filters.py [--only camera|ai] [--retest] [--out DIR]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import filter_library as LIB  # noqa: E402

STATUS = ROOT / "tools" / "filter_status.json"
CLIENT = ROOT / "scripts" / "nawstore-ai-client.js"
BACKEND = "https://naw-locket-photobooth.onrender.com"
PERSON = "https://storage.googleapis.com/mediapipe-assets/business-person.png"
SCENE = "https://storage.googleapis.com/mediapipe-assets/cats_and_dogs.jpg"


def _token() -> str:
    m = re.search(r'var APP_TOKEN = "([A-Za-z0-9]+)"', CLIENT.read_text(encoding="utf-8"))
    return m.group(1)


def _post(path, body, token, timeout=90):
    req = urllib.request.Request(BACKEND + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {}


def _get(url, timeout=60):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


def test_one(fid, prompt, local, token, source, source_hash, out_dir):
    t0 = time.monotonic()
    status, body = _post("/v1/images/edit", {"imageUrl": source, "prompt": prompt, "effectId": fid}, token)
    ms = int((time.monotonic() - t0) * 1000)
    res = {"ms": ms, "date": dt.date.today().isoformat(), "engine": "local" if local else "ai"}
    if status != 200:
        code = (body.get("error") or {}).get("code", f"http_{status}")
        res["code"] = code
        res["status"] = {"generation_blocked": "BLOCKED", "provider_rate_limited": "QUOTA"}.get(code, "ERROR")
        return res
    want = "filter" if local else "ai"
    if body.get("processing") != want:
        return {**res, "status": "FAIL", "code": f"processing_{body.get('processing')}"}
    data = _get(body["outputUrl"])
    if hashlib.sha256(data).hexdigest() == source_hash:
        return {**res, "status": "FAIL", "code": "unchanged_output"}
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        if min(im.size) < 256:
            return {**res, "status": "FAIL", "code": "too_small"}
        if out_dir:
            im.convert("RGB").save(Path(out_dir) / f"{fid}.jpg", quality=80)
    return {**res, "status": "PASS"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["camera", "ai"])
    ap.add_argument("--retest", action="store_true", help="test again even if already PASS")
    ap.add_argument("--out", help="directory to save output images for review")
    a = ap.parse_args()
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
    token = _token()
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    camera = {e[0] for e in LIB.CAMERA}
    hashes = {u: hashlib.sha256(_get(u)).hexdigest() for u in (PERSON, SCENE)}
    quota_hits = 0
    for fid, name, _c, _s, prompt in LIB.NEW:
        local = fid in camera
        if a.only == "camera" and not local or a.only == "ai" and local:
            continue
        if not a.retest and status.get(fid, {}).get("status") in ("PASS", "BLOCKED"):
            continue
        source = SCENE if local else PERSON
        for attempt in range(3):
            try:
                res = test_one(fid, prompt, local, token, source, hashes[source], a.out)
            except Exception as e:  # network trouble: record, keep going
                res = {"status": "ERROR", "code": type(e).__name__, "date": dt.date.today().isoformat()}
            if res.get("code") not in ("backend_rate_limited", "backend_busy"):
                break
            time.sleep(65)  # NawStore's own per-minute limit: wait for the window to reset
        status[fid] = {"name": name, **res}
        STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{res['status']:7} {fid:28} {res.get('ms', '-'):>6}ms {res.get('code', '')}", flush=True)
        if res["status"] == "QUOTA":
            quota_hits += 1
            if quota_hits >= 3:  # never retry blindly on 429: stop and try another day
                print("Free AI quota is used up for today; stopping.")
                break
        else:
            quota_hits = 0
        time.sleep(6)
    counts = {}
    for v in status.values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    print("summary:", counts)


if __name__ == "__main__":
    main()
