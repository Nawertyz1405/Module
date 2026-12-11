# NawStore · Cloudflare R2 (lưu trữ overlay + thumbnail)

Phần này đưa **373 overlay (2160×2160)** và **373 thumbnail (480×480)** trong
`assets/filters/` lên **Cloudflare R2**, để phân phối qua CDN của Cloudflare
thay vì chỉ `raw.githubusercontent.com`.

> R2 Free: 10 GB lưu trữ · 1 triệu lượt ghi/tháng · 10 triệu lượt đọc/tháng ·
> **miễn phí băng thông ra (egress)**. Dung lượng `assets/filters` hiện ~450 MB
> → nằm gọn trong mức miễn phí. Cloudflare **bắt buộc có thẻ thanh toán trong hồ
> sơ** để bật R2; **chỉ bị tính tiền nếu vượt mức miễn phí** (không vượt thì 0đ).

---

## Bạn cần làm trước (phía Cloudflare — không dán bí mật vào chat/repo)

1. Đăng nhập **dash.cloudflare.com** → **R2** → bật R2 (thêm thẻ nếu được hỏi).
2. **Create bucket**, tên: `nawstore-assets` (vùng: Automatic/APAC).
3. Lấy **Account ID**: trang R2 → *Account details* (chuỗi hex ~32 ký tự).
4. **Manage R2 API Tokens** → *Create API token*:
   - Quyền: **Object Read & Write**, giới hạn đúng bucket `nawstore-assets`.
   - Lưu lại **Access Key ID** và **Secret Access Key** (Secret chỉ hiện 1 lần).
   - ⚠️ **KHÔNG** gửi các khoá này cho tôi và **KHÔNG** commit vào repo.

## Chạy tải lên (máy của bạn hoặc trong session này qua biến môi trường)

```bash
pip install boto3

export R2_ACCOUNT_ID="…"          # bước 3
export R2_ACCESS_KEY_ID="…"       # bước 4
export R2_SECRET_ACCESS_KEY="…"   # bước 4
export R2_BUCKET="nawstore-assets"

python3 cloudflare/r2/upload_assets.py --dry-run   # xem trước, không tải
python3 cloudflare/r2/upload_assets.py             # tải thật
```

Script **idempotent**: lần sau chỉ tải tệp mới/đổi (so md5 với ETag), không ghi
thừa. Không xoá gì trên R2, không đụng ảnh gốc.

---

## Phục vụ tài nguyên qua tên miền (chọn 1)

- **A. Public bucket (nhanh nhất):** R2 → bucket → *Settings* → *Public access*
  → bật **r2.dev**. Được URL dạng `https://pub-xxxx.r2.dev/assets/filters/<hash>.png`.
- **B. Bind vào Worker (có thương hiệu):** gắn bucket vào Worker route
  `assets.<subdomain>.workers.dev` (hoặc domain riêng). Cách này cho URL đẹp và
  kiểm soát cache header; cần thêm binding trong `wrangler.toml`.

## ⚠️ Chưa đổi URL sản xuất

Catalog/config hiện trỏ `raw.githubusercontent.com/Nawertyz1405/Module/main/…`.
Việc **đổi hàng loạt URL sang R2** là thay đổi diện rộng, **chỉ làm sau khi**:
(1) bucket đã có đủ tài nguyên, (2) đối soát số lượng + SHA-256 khớp GitHub,
(3) bạn xác nhận tên miền phục vụ (A hay B).
GitHub raw vẫn được giữ làm nguồn dự phòng — **không xoá tài nguyên cũ** trước khi
đối soát xong.
