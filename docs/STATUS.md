# Kiểm tra NawStore

Kiểm tra vùng trong suốt tại `assets/filters/frame-alpha-report.json`. Trạng thái `review` cần đối chiếu với ảnh gốc trước khi thay đổi.

Chạy `python -m pytest tests/python/test_custom_frames.py tests/python/test_composition.py` để kiểm tra ô ảnh và ghép ảnh. Sau khi đồng bộ, kiểm tra bản xem trước và bản ghép trên thiết bị.
