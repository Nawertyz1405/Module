# Trạng thái kiểm thử — NawStore Locket

Cập nhật: xem commit cuối. Không mục nào PASS nếu chưa kiểm thử thực tế.

## Kiểm thử tự động
- **Python (`pytest tests/python`)** — 21/21 PASS: contract backend (edit, compose,
  auth, content-type, JSON, rate-limit, các mã lỗi), ghép ảnh Pillow thật (kiểm
  pixel trong từng ô), alias preset, image TTL/404.
- **Node (`npm test`)** — 11/11 PASS: client AI định tuyến đúng `/v1/images/edit`
  vs `/v1/images/compose`, giải alias, không báo thành công khi backend trả lại ảnh
  gốc, bỏ qua URL không phải Locket; toàn vẹn catalog/presets/module.

## Kiểm thử Render thật (live API)
> Điền sau khi deploy — xem phần cuối commit bàn giao.

| Hạng mục | Kết quả |
| --- | --- |
| `GET /health` | _đang kiểm thử_ |
| `GET /v1/diagnostics/models` (model Gemini khả dụng) | _đang kiểm thử_ |
| `POST /v1/images/compose` (ảnh thật, Photobooth) | _đang kiểm thử_ |
| `POST /v1/images/edit` (Gemini thật) | _đang kiểm thử_ |
| Các mã lỗi 400/401/404/415/429/503 | _đang kiểm thử_ |

## Chưa kiểm thử (cần iPhone thật)
- Danh mục 83 mục hiển thị trong Locket sau khi cài module.
- Chụp bằng hiệu ứng AI → ảnh Gemini thay thế và gửi được.
- Chụp bằng khung/Photobooth → ảnh ghép hiển thị đúng.
- Video 60 giây: người nhận xem được và **nghe được âm thanh**.
- Tương thích phiên bản iOS/Locket cụ thể.
