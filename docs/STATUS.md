# Trạng thái kiểm thử — NawStore Locket

Không mục nào được ghi PASS nếu chưa kiểm thử thực tế.

## Kiểm thử tự động
- **Python** `pytest tests/python` — **35/35 PASS** (gồm 10 bộ lọc miễn phí, Cloudflare + thứ tự dự phòng) (contract backend, ghép ảnh
  Pillow kiểm pixel từng ô, alias preset, các mã lỗi, chuyển model dự phòng).
- **Node** `npm test` — **19/19 PASS** (gồm nhận diện bộ lọc miễn phí từ filterId hoặc nguyên văn prompt, config.js khớp catalog) (client AI định tuyến edit/compose, không báo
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
| **AI tạo sinh qua Cloudflare Workers AI** (FLUX.2 klein 4B, gói miễn phí) | **PASS 44/46** — ảnh thử: ảnh stock người không nổi tiếng. 44 hiệu ứng trả 200 `processing:"ai"`, 5–10 s/ảnh, ảnh đầu ra khác ảnh gốc và có thay đổi đúng hướng prompt (đã xem từng ảnh). |
| Hiệu ứng bị Cloudflare chặn | `stk_shrek_ogre`, `stk_superhero_cape` → 422 `generation_blocked` ("Your output has been flagged"), kiểm duyệt đầu ra của FLUX (nhân vật có bản quyền). Backend trả lỗi rõ, không trả ảnh giả. |
| Hiệu ứng ra ảnh nhưng thay đổi yếu/lệch | `stk_dio_elf`, `stk_dio_toothless`, `stk_dio_pm2`, `stk_dio_braces`, `stk_dio_bowling_ball`: thay đổi nhỏ. `stk_rain_storm`: đổi trang phục thay vì thêm mưa. Model đôi khi thêm kính vì ảnh thử cầm kính. |
| Ảnh người nổi tiếng | FLUX có thể chặn biến đổi ảnh người nổi tiếng (thử với ảnh Grace Hopper bị chặn). |
| **11 hiệu ứng NawStore mới** (nhóm "NawStore Mới ✨") | PASS 11/11 — 5 bộ lọc miễn phí (Film Cổ Điển, Đen Trắng Điện Ảnh, Ký Họa Bút Chì, Viền Neon, Tuyết Rơi: `processing:"filter"`, 3,6–5 s) + 6 AI (Áo Dài, Nón Lá, Tết Lì Xì, Áo Len Noel, Mèo Cưng, Anime: `processing:"ai"`, 6–8 s). Đã xem từng ảnh. Anime có thể làm gương mặt khác đi (đặc trưng phong cách vẽ). |
| **3 khung nhân vật dễ thương** (Teddy 4 Cut, Khung Thỏ Bông, Puppy 2 Cut) | PASS 3/3 ghép thật, 5,2–7,1 s. Nhân vật (gấu/thỏ/cún) tự vẽ, không dùng nhân vật thương hiệu. |
| **8 khung NawStore thêm** (Ren Pastel, Y2K Holo, Hoa Xuân, Scrapbook 4 Cut, Super Star 4 Cut, Galaxy 4 Cut, Birthday 4 Cut, Kitty 2 Cut) | PASS 8/8 ghép thật trên Render, 5,4–7,5 s. Khung tự vẽ, không dùng nhân vật bản quyền. |
| **10 mẫu Photobooth/khung NawStore mới** (Film 4 Cut, Photobooth Tết, Photobooth Noel, Best Friends 4 Cut, Couple 2 Cut, Film 2 Cut, Sky Diary 2 Cut, Khung Polaroid, Khung Tết, Khung Noel) | PASS 12/12 trên Render: mỗi mẫu ghép từ 1 ảnh, thêm 2 lần ghép 2 ảnh khác nhau (Couple, Sky Diary) đúng thứ tự ô; 5,7–7,4 s. Đã xem từng ảnh. |
| Ẩn hiệu ứng bị kiểm duyệt | `stk_shrek_ogre`, `stk_superhero_cape` đã gỡ khỏi menu, nhóm và picker (test tự động). |
| Link raw module + 6 scripts + 82 ảnh + catalog trên GitHub | PASS — tất cả 200 |

## Chưa kiểm thử (cần iPhone thật)
- Danh mục 83 mục hiển thị trong Locket sau khi cài module.
- Chọn khung/Photobooth trong Locket → ảnh ghép hiển thị và gửi được.
- Locket có gửi riêng 2 hoặc 4 ảnh cho Photobooth hay không (`captureCountHint` chỉ là gợi ý). Nếu chỉ gửi 1 ảnh, ảnh đó lặp lại ở mọi ô.
- Locket Gold hiển thị.
- Video 60 giây: người nhận xem được và **nghe được âm thanh**.
- Tương thích phiên bản iOS/Locket cụ thể.

## Việc còn mở
- **10/56 hiệu ứng** chạy bằng bộ lọc miễn phí; **44/46** hiệu ứng AI chạy qua Cloudflare miễn phí.
- Hạn mức Cloudflare: 10.000 neurons/ngày dùng chung cho mọi người dùng (ước tính ~70–80 ảnh), reset 00:00 UTC (7:00 VN). Hết lượt → `provider_rate_limited`, thử Gemini dự phòng.
- **AI tạo sinh qua Gemini** chỉ hoạt động khi bật thanh toán (billing) cho Gemini API key trên
  Google AI Studio. Đây là quyết định chi phí của chủ dự án; dự án không tự nâng cấp.
  Khi bật, không cần sửa code: backend tự dùng danh sách model trong
  `GEMINI_IMAGE_MODEL`.
- Repo `NawStore/Module` chưa cấp quyền cho Claude, nên module được phục vụ từ
  `nguyenngan1405/Locket-Gold`.
