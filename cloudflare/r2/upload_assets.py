#!/usr/bin/env python3
"""Tải tài nguyên NawStore (overlay, thumbnail, catalog, presets) lên Cloudflare R2.

- Dùng API tương thích S3 của R2 (boto3). KHÔNG hardcode khoá: đọc từ biến môi trường.
- Idempotent: chỉ tải lên tệp MỚI hoặc ĐÃ ĐỔI (so sánh md5 với ETag trên R2),
  nên chạy lại nhiều lần không tốn thao tác ghi thừa.
- KHÔNG xoá gì trên R2. Không đụng ảnh gốc. In rõ số tải / số bỏ qua.

Cần (đặt trong môi trường, không ghi vào repo):
    R2_ACCOUNT_ID         (Cloudflare Account ID)
    R2_ACCESS_KEY_ID      (R2 API token — Access Key ID)
    R2_SECRET_ACCESS_KEY  (R2 API token — Secret Access Key)
    R2_BUCKET             (tên bucket, vd: nawstore-assets)

Chạy thử (không tải):   python3 cloudflare/r2/upload_assets.py --dry-run
Tải thật:               python3 cloudflare/r2/upload_assets.py
    pip install boto3   (nếu chưa có)
"""
from __future__ import annotations

import argparse
import hashlib
import mimetypes
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Chỉ tải những thư mục tài nguyên công khai do NawStore sở hữu.
SOURCES = ["assets/filters"]
# Tiền tố khoá trên R2 (giữ cùng đường dẫn tương đối với repo).
KEY_PREFIX = ""


def md5_hex(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_files():
    for src in SOURCES:
        base = ROOT / src
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and not p.name.startswith("."):
                yield p, (KEY_PREFIX + str(p.relative_to(ROOT))).replace("\\", "/")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="chỉ liệt kê, không tải")
    args = ap.parse_args()

    files = list(iter_files())
    total_bytes = sum(p.stat().st_size for p, _ in files)
    print(f"Tài nguyên: {len(files)} tệp, {total_bytes/1e6:.1f} MB (nguồn: {', '.join(SOURCES)})")

    if args.dry_run and not os.environ.get("R2_ACCOUNT_ID"):
        for _, key in files[:10]:
            print("  sẽ tải:", key)
        print(f"  ... (tổng {len(files)} tệp)  — DRY RUN, chưa có khoá R2.")
        return 0

    need = [k for k in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
            if not os.environ.get(k)]
    if need:
        print("THIẾU biến môi trường:", ", ".join(need), file=sys.stderr)
        print("Đặt chúng rồi chạy lại (xem cloudflare/r2/README.md).", file=sys.stderr)
        return 2

    try:
        import boto3  # type: ignore
        from botocore.config import Config  # type: ignore
    except ImportError:
        print("Cần boto3:  pip install boto3", file=sys.stderr)
        return 2

    acct = os.environ["R2_ACCOUNT_ID"]
    bucket = os.environ["R2_BUCKET"]
    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{acct}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        config=Config(signature_version="s3v4", retries={"max_attempts": 4, "mode": "standard"}),
        region_name="auto",
    )

    # ETag hiện có trên R2 để bỏ qua tệp không đổi.
    existing: dict[str, str] = {}
    token = None
    while True:
        kw = {"Bucket": bucket, "MaxKeys": 1000}
        if token:
            kw["ContinuationToken"] = token
        resp = s3.list_objects_v2(**kw)
        for o in resp.get("Contents", []):
            existing[o["Key"]] = o["ETag"].strip('"')
        if resp.get("IsTruncated"):
            token = resp.get("NextContinuationToken")
        else:
            break

    uploaded = skipped = 0
    for path, key in files:
        digest = md5_hex(path)
        if existing.get(key) == digest:
            skipped += 1
            continue
        if args.dry_run:
            print("  sẽ tải:", key)
            uploaded += 1
            continue
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        s3.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": ctype})
        uploaded += 1
        if uploaded % 50 == 0:
            print(f"  ...đã tải {uploaded}")

    print(f"Xong. Tải {'(dry-run) ' if args.dry_run else ''}{uploaded} · bỏ qua {skipped} (không đổi).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
