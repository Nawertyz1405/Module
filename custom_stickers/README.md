# Sticker của bạn

Bỏ ảnh sticker **PNG nền trong suốt** (đã xoá nền) vào thư mục này rồi commit lên `main`.
GitHub Action sẽ tự tạo bộ lọc trong nhóm **Sticker 🔥**: sticker có viền trắng kiểu
sticker dán và bóng đổ, được dán lên ảnh vừa chụp (không dùng AI, ra gần như ngay).

Tuỳ chọn trong `stickers.json`:

```json
{
  "meo_cute.png": { "name": "Mèo Cute", "pos": "bottom-right", "size": 0.4, "angle": 8 }
}
```

- `pos`: `center`, `top-left`, `top-right`, `bottom-left`, `bottom-right`
- `size`: 0.2 – 0.8 (tỉ lệ so với chiều ngang ảnh)
- `angle`: -30 – 30 (độ nghiêng)

Chỉ dùng ảnh bạn tự vẽ, tự tạo hoặc có quyền sử dụng.
