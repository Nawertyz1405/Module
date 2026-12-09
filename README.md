# NawStore Locket 💛

Module Shadowrocket **NawStore Locket**: Locket Gold + video 60 giây có âm thanh
+ bộ hiệu ứng **AI** (Cloudflare Workers AI miễn phí, Gemini dự phòng) + bộ lọc miễn phí + **Photobooth/khung ảnh** ghép thật bằng
Python. Dùng repo, backend và API key riêng của NawStore. Không phụ thuộc backend
hay API key của bất kỳ nguồn tham chiếu nào.

- **Repo:** https://github.com/nguyenngan1405/Locket-Gold
- **Backend (Render free):** https://naw-locket-photobooth.onrender.com
- **Module:** [`module/nawstore-locket.module`](module/nawstore-locket.module)
  → raw: `https://raw.githubusercontent.com/nguyenngan1405/Locket-Gold/main/module/nawstore-locket.module`

> ⚠️ **Trạng thái kiểm thử.** Backend (AI edit, Photobooth, health, auth, lỗi) đã
> được kiểm thử tự động và trên Render thật. Luồng chụp/gửi trên **iPhone + Locket
> thật chưa được xác nhận** — xem [Kiểm thử trên iPhone](#kiểm-thử-trên-iphone).
> Không có mục nào được đánh dấu PASS nếu chưa kiểm thử thực tế.

---

## Thành phần

| Thành phần | Mô tả |
| --- | --- |
| `app.py` + `backend/` | Backend FastAPI: `/v1/images/edit` (Gemini), `/v1/images/compose` (Pillow), `/images/{name}`, `/health`, `/v1/diagnostics/models` |
| `scripts/nawstore-config.js` | Rewrite Firebase Remote Config: Gold, video 60s + âm thanh, danh mục 83 hiệu ứng, 219 caption |
| `scripts/nawstore-rc.js` | Cấp entitlement Locket Gold qua RevenueCat |
| `scripts/nawstore-ai-client.js` | Bắt `generateFilteredImage`, gọi backend NawStore (URL + token tích hợp sẵn) |
| `scripts/nawstore-status.js` | Trang trạng thái on-device `http://nawstore-locket.invalid/` |
| `assets/filters/` | 82 PNG (27 khung/Photobooth + 55 icon) + `catalog.json` + `render-presets.json` |
| `tools/generate_assets.py` | Sinh toàn bộ tài nguyên clean-room (NawStore) |

## Cài đặt module

1. Thêm module vào Shadowrocket từ URL raw ở trên. Chỉ bật **một** module Locket.
2. Bật **HTTPS Decryption (MITM)** với chứng chỉ CA của bạn.
3. Tải lại script, đóng hẳn rồi mở lại Locket.
4. Kiểm tra trạng thái: mở `http://nawstore-locket.invalid/` trong trình duyệt.
   Trang hiện backend, phiên bản danh mục và lần xử lý ảnh gần nhất.

Người dùng **không cần**: cài web PhotoBooth, nhập Gemini API key, sửa JavaScript,
đổi URL backend hay tự dựng máy chủ. Mọi thứ đã tích hợp sẵn.

## Chức năng

- **Locket Gold** — mở khóa các quyền lợi Gold qua Remote Config + RevenueCat
  (dữ liệu mô phỏng entitlement; không tạo giao dịch thật, không thu thập đăng nhập).
- **Video 60 giây có âm thanh** — đặt `max_duration=60`, bật microphone/audio,
  chất lượng upload. Cờ cấu hình, phụ thuộc app/iOS.
- **Hiệu ứng (56)** — 10 hiệu ứng phong cách chạy **miễn phí** bằng bộ lọc OpenCV trên backend (ghi rõ không phải AI). 46 hiệu ứng còn lại là AI tạo sinh: mỗi hiệu ứng là một prompt chỉnh ảnh. Backend
  tải ảnh Locket → Cloudflare Workers AI (FLUX.2 klein, gói miễn phí theo ngày; Gemini dự phòng nếu có billing) → trả ảnh mới. Lỗi/hết quota giữ nguyên request gốc,
  không trả ảnh giả.
- **Photobooth + khung (27)** — ghép thật bằng Pillow: 9 bố cục 4 ô + 18 khung 1 ô.
  1 ảnh có thể lấp đầy 4 ô (báo trung thực `sourceImageCount:1`).
- **219 caption** tiếng Việt, ảnh giới thiệu NawStore.

Danh sách đầy đủ hiệu ứng/khung: [`docs/CATALOG.md`](docs/CATALOG.md).

## Backend

Chi tiết API: [`docs/API.md`](docs/API.md).

```bash
# Chạy cục bộ
pip install -r requirements.txt
GEMINI_API_KEY=... GEMINI_IMAGE_MODEL=gemini-2.5-flash-image \
  uvicorn app:app --port 8787
```

### Biến môi trường (Render)
`CF_ACCOUNT_ID` + `CF_API_TOKEN` (bí mật, AI miễn phí), `GEMINI_API_KEY` (bí mật, dự phòng), `APP_ACCESS_TOKEN` (gate, không bí mật),
`GEMINI_IMAGE_MODEL`, `PUBLIC_BASE_URL`. Xem [`.env.example`](.env.example).

### Bảo mật
- Cloudflare token và Gemini key chỉ nằm trên Render, không bao giờ trong JS/module/log.
- Chỉ tải ảnh HTTPS từ host Locket được allowlist; chặn IP nội bộ, không theo redirect.
- Giới hạn kích thước, timeout, rate-limit, concurrency. Ảnh kết quả hết hạn sau 15 phút.
- Không lưu ảnh nguồn; không chuyển dữ liệu người dùng sang bên thứ ba ngoài nhà cung cấp AI
  (Cloudflare, hoặc Gemini nếu được bật; chỉ ảnh + prompt, chỉ khi người dùng chọn hiệu ứng AI tạo sinh. 10 bộ lọc miễn phí và khung/Photobooth xử lý hoàn toàn trên Render). Không thu thập token đăng nhập Locket.

## Kiểm thử

```bash
# Python (32 test: contract backend, ghép ảnh, Cloudflare + model dự phòng, 10 bộ lọc miễn phí)
pip install pytest && python -m pytest tests/python -q
# Node (13 test: client AI routing + tính toàn vẹn catalog/module)
npm test
```

Kết quả kiểm thử API trên Render thật: [`docs/STATUS.md`](docs/STATUS.md).

## Kiểm thử trên iPhone

Những phần chỉ xác nhận được trên thiết bị thật (cần bạn thực hiện):
1. Cài module, bật MITM, mở lại Locket → danh mục 83 mục hiển thị.
2. Chọn một **hiệu ứng AI**, chụp → ảnh được thay bằng ảnh AI và gửi được.
3. Chọn một **khung/Photobooth**, chụp → ảnh ghép khung hiển thị đúng.
4. Quay **video 60 giây**, kiểm tra người nhận xem được và **nghe được âm thanh**.
5. Mở `http://nawstore-locket.invalid/` xem mã chẩn đoán nếu lỗi.

## Giới hạn kỹ thuật
- Render free "ngủ" khi không dùng → request đầu có thể chờ ~30–60s (cold start).
- Cloudflare free: 10.000 neurons/ngày dùng chung (ước tính ~70–80 ảnh/ngày), reset 00:00 UTC (7:00 VN); hết lượt trả `provider_rate_limited`.
- FLUX có kiểm duyệt đầu ra: hiệu ứng dùng nhân vật có bản quyền hoặc ảnh người nổi tiếng có thể bị chặn (`generation_blocked`). Danh sách đã thử: [`docs/STATUS.md`](docs/STATUS.md).
- Schema `generateFilteredImage` trên iPhone có thể khác; client cố gắng nhận nhiều
  biến thể trường ảnh/prompt nhưng cần kiểm thử thiết bị.
- `captureCountHint`/`ptbFrameId` chỉ là gợi ý; chưa xác nhận app chụp 4 ảnh riêng.

Nguồn & ghi công: [`SOURCES.md`](SOURCES.md).
