# Khung của bạn (tự thêm)

1. Chuẩn bị khung **PNG**: phần đặt ảnh để **trong suốt** (1 đến 4 ô hình chữ nhật, mỗi ô ≥ 80 px),
   phần còn lại không trong suốt. Cạnh dài tối đa 2400 px (lớn hơn sẽ tự thu nhỏ).
2. Tải file PNG lên thư mục này (`custom_frames/`) trên GitHub: **Add file → Upload files → Commit**.
3. GitHub Action `custom-frames` tự chạy (~2 phút): nhận diện số ô, thêm khung vào nhóm
   Khung 1 ảnh / Photobooth 2 / 3 / 4 ảnh và commit. Render tự cập nhật sau đó.
4. Muốn đặt tên hiển thị: sửa `frames.json`, ví dụ `{"khung_hong.png": "Khung Hồng Xinh"}`.
5. Xoá khung: xoá file PNG khỏi thư mục này, khung tự biến mất khỏi menu.

Xem kết quả ở tab **Actions** (dòng `custom_frames: ... -> cf_... (N ảnh)` hoặc lý do bỏ qua).
Chỉ thêm ảnh bạn sở hữu hoặc có quyền sử dụng.

## Kiểm tra nền trong suốt

Mỗi lần đồng bộ, `tools/frame_alpha.py` kiểm tra toàn bộ overlay đã đăng ký, chỉ làm trong suốt vùng đen/trắng gần đồng nhất bên trong tọa độ ô ảnh. Các trường hợp không chắc chắn được giữ nguyên và ghi `review` vào `assets/filters/frame-alpha-report.json`. Ảnh thumbnail, icon và trang trí không được xử lý như overlay.
