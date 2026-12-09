# Nguồn và phạm vi (Sources & attribution)

Dự án **NawStore Locket** được xây dựng dựa trên việc nghiên cứu mã nguồn tham
chiếu công khai, nhưng backend, tài nguyên và cấu hình đều do NawStore tự triển
khai với repo và API key riêng.

## Tham chiếu
- **Luồng Shadowrocket + cấu trúc Remote Config 60s + Gold + 219 caption**: tham
  khảo module cá nhân `nghhoag05-art/Locket-60s-AI` (bản "Huy Hoàng"). Cấu trúc
  feature-gate, cờ video 60 giây, âm thanh và danh mục caption được tham chiếu;
  toàn bộ URL tài nguyên được trỏ về repo NawStore và branding đổi sang NawStore.
- **Danh mục hiệu ứng (83 mục: 56 AI + 27 khung/Photobooth)**: cấu trúc danh mục
  và các prompt chỉnh ảnh tham khảo `dtuandzxyz/Locket-Filter-Module`
  (`js/locketfix.js`, `js/locket_pb_req.js`) tại commit
  `9c2ea58aaea3f6d9258b60d3cf1621ea6a4ccdce`. Prompt được viết lại thành câu
  lệnh chỉnh ảnh đầy đủ; không nhập UID, hồ sơ, cộng đồng hay `celebrityUid`.
- **Cấu trúc PTB `ptbFrameId`/`captureCountHint`**: tham khảo module công khai
  trong `Hoangbaoneeee/code1`. KHÔNG dùng redirect 307, header `X-PTB-Access`,
  khóa/argument module hay Worker riêng của anhtu4nn. Các trường này chỉ là gợi
  ý native, chưa chứng minh app chụp bốn ảnh độc lập trên iPhone.

## Tự triển khai (NawStore)
- **Backend Python (FastAPI)**: `app.py` + `backend/` — tự viết. Dùng Google
  Gemini (`GEMINI_API_KEY` trên Render) cho chỉnh ảnh AI; Pillow cho ghép
  khung/Photobooth. Không gọi backend/Worker của bất kỳ nguồn tham chiếu nào.
- **Tài nguyên ảnh**: toàn bộ 82 PNG (27 khung/Photobooth + 55 icon hiệu ứng) và
  ảnh giới thiệu được sinh tự động bằng `tools/generate_assets.py` (clean-room,
  không sao chép artwork của nguồn khác). Branding "NawStore".
- **Module Shadowrocket**: `module/nawstore-locket.module` — chỉ dùng URL repo
  NawStore và backend NawStore.

## Thư viện
- [Pillow 13/11](https://pillow.readthedocs.io/) — ghép ảnh, xoay EXIF, xuất PNG
  không mang EXIF/GPS.
- [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/).
- [Google Generative Language API](https://ai.google.dev/api) — `generateContent`
  với `responseModalities: [TEXT, IMAGE]`.
- YouTube/adblock KHÔNG nằm trong phạm vi bản này (nguồn tham chiếu dùng
  `Maasea/sgmodule`, Apache-2.0). Có thể bổ sung riêng nếu cần.

## Ghi chú
Caption, tên hiệu ứng và văn bản giao diện giữ tiếng Việt cho trải nghiệm tương
đương. Mọi tham chiếu tới tác giả gốc đã được thay bằng NawStore; cụm "Nắng Hoàng
Hôn" được giữ vì là tên tiếng Việt của hiệu ứng golden-hour, không phải chữ ký.
