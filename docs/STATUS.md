# Trạng thái kiểm thử — NawStore Locket

Không mục nào được ghi PASS nếu chưa kiểm thử thực tế.

## Kiểm thử tự động
- **Python** `pytest tests/python` — **27/27 PASS** (gồm 10 bộ lọc miễn phí) (contract backend, ghép ảnh
  Pillow kiểm pixel từng ô, alias preset, các mã lỗi, chuyển model dự phòng).
- **Node** `npm test` — **13/13 PASS** (client AI định tuyến edit/compose, không báo
  thành công khi backend trả lại ảnh gốc, toàn vẹn catalog/presets/module).

## Kiểm thử trên Render thật — https://naw-locket-photobooth.onrender.com
Ảnh thử: ảnh công khai trên `storage.googleapis.com` (host được allowlist).

| Hạng mục | Kết quả |
| --- | --- |
| `GET /health` | PASS — `configured:true`, `compositionConfigured:true` |
| `GET /v1/diagnostics/models` | PASS — key thấy 68 model, gồm `gemini-2.5-flash-image`, `gemini-3.1-flash-image`, `gemini-3.1-flash-lite-image`, `gemini-3-pro-image` |
| Ghép Photobooth 4 ô (`photobooth_4cut`, 1 ảnh) | PASS — 5,6 s, PNG 1000×1400, 946 KB, `sourceImageCount:1, slotCount:4` |
| Ghép Photobooth 4 ảnh riêng (`pb_holo_4cut`) | PASS — 200 |
| Khung 1 ô (`frame_classic_pb`) | PASS — 200 |
| **Tạo ảnh AI bằng Gemini** (`/v1/images/edit`) | **FAIL — do hạn mức, không phải lỗi code.** Cả 4 model ảnh trả `429 RESOURCE_EXHAUSTED: you exceeded your current quota, please check your plan and billing` ngay từ yêu cầu đầu tiên. Gói Gemini API miễn phí có hạn mức 0 cho tạo ảnh. Backend trả đúng mã `provider_rate_limited`, không trả ảnh giả. |
| 401 thiếu/sai token | PASS |
| 415 sai Content-Type | PASS |
| 400 JSON lỗi / thiếu trường / preset lạ | PASS |
| 400 host không allowlist, http thay vì https (chống SSRF) | PASS |
| 502 ảnh nguồn không tải được | PASS |
| 404 ảnh hết hạn | PASS |
| 405 sai phương thức | PASS |
| 429 vượt 6 yêu cầu/phút | PASS |
| **10 bộ lọc miễn phí** (`effectId`: watercolor_art, golden_hour, minecraft, fortnite_llama, disco_lights, ocean_underwater, fireworks, cutesy, sweet_hearts, love_bug) | PASS — cả 10 trả 200, `processing:"filter"`, 1,0–3,4 s/ảnh, không gọi Gemini |
| Link raw module + 6 scripts + 82 ảnh + catalog trên GitHub | PASS — tất cả 200 |

## Chưa kiểm thử (cần iPhone thật)
- Danh mục 83 mục hiển thị trong Locket sau khi cài module.
- Chọn khung/Photobooth trong Locket → ảnh ghép hiển thị và gửi được.
- Locket Gold hiển thị.
- Video 60 giây: người nhận xem được và **nghe được âm thanh**.
- Tương thích phiên bản iOS/Locket cụ thể.

## Việc còn mở
- **10/56 hiệu ứng** chạy miễn phí bằng bộ lọc. **46 hiệu ứng còn lại** (thêm/biến đổi vật thể) cần AI tạo sinh.
- Đang đánh giá Cloudflare Workers AI (FLUX.2 klein 4B, có hạn mức miễn phí theo ngày) làm nhà cung cấp AI miễn phí; cần tài khoản + API token Cloudflare của chủ dự án.
- **AI tạo sinh qua Gemini** chỉ hoạt động khi bật thanh toán (billing) cho Gemini API key trên
  Google AI Studio. Đây là quyết định chi phí của chủ dự án; dự án không tự nâng cấp.
  Khi bật, không cần sửa code: backend tự dùng danh sách model trong
  `GEMINI_IMAGE_MODEL`.
- Repo `NawStore/Module` chưa cấp quyền cho Claude, nên module được phục vụ từ
  `nguyenngan1405/Locket-Gold`.
