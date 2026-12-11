"""Bói Toán (fortune) and Giải Bài Tập (homework answer) stickers for NawStore Locket.

Fortune effects are local and free: a random reading is drawn on a card over the
photo, nothing leaves the server. The homework effect asks a Gemini text model to
read the exercise in the photo and draws the answers on a card; when no exercise
is visible it says so on the card instead of inventing answers.
"""
from __future__ import annotations

import io
import json
import os
import re
import secrets

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "fonts")
ANTON = os.path.join(FONTS, "Anton-Regular.ttf")
OSWALD = os.path.join(FONTS, "Oswald.ttf")
DANCING = os.path.join(FONTS, "DancingScript.ttf")
MAX_SIDE = 1080  # Locket shows ~1080 px; more pixels only cost time
HOMEWORK_ID = "nws_giai_bai"


class FortuneError(Exception):
    pass


def _font(path, size, weight=None):
    f = ImageFont.truetype(path, max(8, int(size)))
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


def _pick(seq):
    return seq[secrets.randbelow(len(seq))]


# ------------------------------------------------------------------ readings
DO_DEN = [
    ("ĐỎ RỰC", "Làm gì cũng thuận, cứ mạnh dạn lên!"),
    ("ĐỎ AU", "Vận may đang tới, nhớ nắm lấy nha"),
    ("ĐỎ NHẸ", "Ổn áp, có tin vui nho nhỏ"),
    ("HỒNG HỒNG", "Bình yên, ai gặp cũng thương"),
    ("XÁM XỊT", "Hơi lận đận, chậm mà chắc"),
    ("HƠI ĐEN", "Cẩn thận lời ăn tiếng nói nha"),
    ("ĐEN THUI", "Ở nhà đắp chăn là thượng sách"),
    ("50 / 50", "Đỏ hay đen là do mình chọn"),
]
NEN = ["Đi cà phê với bạn thân", "Nhắn tin cho crush", "Mặc đồ màu sáng", "Ăn một bữa thật ngon",
       "Ngủ sớm một hôm", "Dọn lại góc học tập", "Gọi điện cho mẹ", "Thử một món mới",
       "Chụp thật nhiều ảnh", "Khen một người bất kỳ", "Uống đủ nước", "Đi dạo buổi tối"]
KY = ["Thức khuya cày phim", "Cãi nhau với người yêu", "Tiêu tiền theo cảm hứng", "Hứa mà không làm",
      "Đi trễ", "Nói xấu sau lưng", "Bỏ bữa sáng", "Lướt điện thoại quá 3 tiếng",
      "Cho mượn tiền", "Đăng story lúc nóng giận", "Quên deadline", "Uống trà sữa quá đà"]
TINH = [
    (96, "Định mệnh đang gõ cửa, mở ra đi!"), (88, "Có người đang nhớ bạn đó nha"),
    (77, "Một tin nhắn bất ngờ sắp tới"), (69, "Tình trong như đã, mặt ngoài còn e"),
    (55, "Mập mờ, cần thêm chút can đảm"), (43, "Lo yêu bản thân trước đã"),
    (31, "Crush đang bận, đừng spam tin nhắn"), (12, "Hôm nay hợp ăn mì một mình"),
]
VU_TRU = ["Mọi chuyện rồi sẽ ổn thôi", "Bạn xứng đáng được nghỉ ngơi", "Điều tốt đẹp đang trên đường tới",
          "Đừng sợ bắt đầu lại", "Hôm nay hãy cười nhiều hơn", "Ai đó đang thầm cảm ơn bạn",
          "Chậm lại một chút cũng không sao", "Tiền sắp về, ví chuẩn bị đi", "Tin vào trực giác của mình",
          "Bạn giỏi hơn bạn nghĩ đó", "Một cánh cửa mới sắp mở", "Buông bỏ thứ làm bạn mệt"]
QUE = [
    ("THƯỢNG THƯỢNG", "Đại cát: cầu gì được nấy"), ("THƯỢNG CÁT", "Quý nhân phù trợ, việc lớn thành"),
    ("TRUNG CÁT", "Thuận buồm xuôi gió, giữ đà nhé"), ("TIỂU CÁT", "Có lộc nhỏ, đừng chê ít"),
    ("TRUNG BÌNH", "Nhẫn một chút, trời sẽ sáng"), ("HẠ", "Kiên nhẫn chờ thời, chưa vội"),
]
COLORS = ["Đỏ", "Vàng", "Hồng", "Xanh lá", "Xanh dương", "Tím", "Trắng", "Cam", "Be"]
TAROT = [
    ("THE SUN", "Mặt Trời: niềm vui, mọi thứ sáng sủa"), ("THE STAR", "Ngôi Sao: hy vọng, điều ước sắp thành"),
    ("THE LOVERS", "Tình Nhân: một lựa chọn từ trái tim"), ("THE MAGICIAN", "Nhà Ảo Thuật: bạn có đủ mọi thứ cần"),
    ("THE WORLD", "Thế Giới: một chặng đường trọn vẹn"), ("WHEEL OF FORTUNE", "Bánh Xe Số Phận: vận đổi chiều tốt"),
    ("STRENGTH", "Sức Mạnh: dịu dàng mà kiên cường"), ("THE FOOL", "Chàng Khờ: cứ thử đi, đừng sợ sai"),
    ("THE MOON", "Mặt Trăng: tin trực giác, đừng vội tin lời đồn"), ("THE HERMIT", "Ẩn Sĩ: cần chút thời gian một mình"),
    ("TEMPERANCE", "Tiết Độ: cân bằng là chìa khoá"), ("THE EMPRESS", "Nữ Hoàng: sung túc, được yêu thương"),
]
CUNG = ["Bạch Dương", "Kim Ngưu", "Song Tử", "Cự Giải", "Sư Tử", "Xử Nữ",
        "Thiên Bình", "Bọ Cạp", "Nhân Mã", "Ma Kết", "Bảo Bình", "Song Ngư"]
CUNG_LOI = ["Hợp tác với bạn sẽ ra tiền", "Là người hiểu bạn nhất hôm nay", "Sẽ mang tin vui cho bạn",
            "Hợp để rủ đi ăn", "Có thể là crush tương lai", "Nên tránh tranh cãi cùng"]
TIEN = [
    (99, "Tiền vào như nước, ví sắp chật"), (86, "Có lộc bất ngờ, để ý tin nhắn"),
    (72, "Được bao một bữa ngon"), (60, "Đủ tiêu, nhớ tiết kiệm chút"),
    (45, "Ví hơi gầy, hạn chế chốt đơn"), (23, "Tháng này ăn mì gói nha"),
    (8, "Cất thẻ đi, đừng mở app mua sắm"),
]
KIEP = ["Công chúa ngủ quên trong rừng", "Hoàng tử cưỡi ngựa trắng", "Một chú mèo được cả xóm cưng",
        "Đầu bếp trong cung đình", "Thư sinh đi thi trạng nguyên", "Nữ hiệp giang hồ", "Con cá vàng trong ao làng",
        "Nhà thơ lãng mạn hay buồn", "Thương nhân giàu nhất phố cổ", "Cây xương rồng giữa sa mạc",
        "Ca sĩ hát rong khắp nơi", "Chú chim sẻ hay hóng chuyện"]
TUONG_LAI = ["Có nhà riêng và một con mèo", "Đi du lịch vòng quanh thế giới", "Làm sếp, nhân viên quý lắm",
             "Mở quán cà phê nhỏ xinh", "Nổi tiếng trên mạng", "Cưới được người mình thương",
             "Giàu nhưng vẫn mê trà sữa", "Sống chill ở Đà Lạt", "Thành chuyên gia trong nghề",
             "Có một gia đình thật ấm áp", "Đi học thêm ở nước ngoài", "Có 3 con chó và 1 khu vườn"]
NY_CAO = ["1m60", "1m65", "1m70", "1m75", "1m80", "1m85"]
NY_TINH = ["Hiền như cục bột", "Hài hước, hay chọc bạn cười", "Lạnh lùng nhưng ấm áp", "Cực kỳ chiều chuộng",
           "Mê ăn, mê ngủ", "Giỏi nấu ăn", "Hơi trẻ con nhưng chung thủy", "Thông minh, ít nói"]
NY_NGHE = ["Bác sĩ", "Lập trình viên", "Giáo viên", "Đầu bếp", "Nhiếp ảnh gia", "Kinh doanh", "Kỹ sư", "Nghệ sĩ"]
THI = [
    ("10 ĐIỂM", "Học tới đâu trúng tới đó"), ("9 ĐIỂM", "Làm bài cẩn thận là ăn trọn"),
    ("8 ĐIỂM", "Ổn rồi, ôn thêm chút là đẹp"), ("7 ĐIỂM", "Đọc kỹ đề, đừng làm vội"),
    ("QUA MÔN", "Vừa đủ an toàn, đừng chủ quan"), ("CẦU CỨU", "Mở sách ra học ngay đi nè"),
]
AN = ["Bún bò Huế", "Phở bò tái", "Cơm tấm sườn bì", "Bánh mì thịt", "Lẩu Thái", "Bánh tráng trộn",
      "Gà rán", "Mì cay cấp 7", "Bún chả", "Ốc xào me", "Pizza", "Sushi", "Hủ tiếu Nam Vang", "Bánh xèo",
      "Cơm gà Hội An", "Bún đậu mắm tôm", "Trà sữa trân châu", "Chè thập cẩm"]
CON_VAT = [
    ("MÈO LƯỜI", "Chỉ muốn nằm, ai gọi cũng không dậy"), ("CÚN VUI VẺ", "Gặp ai cũng muốn chạy tới chơi"),
    ("GẤU TRÚC", "Ăn xong rồi ngủ, đời thật đẹp"), ("CÁO TINH RANH", "Hôm nay mưu mẹo đầy mình"),
    ("THỎ NGOAN", "Hiền lành, dễ thương hết nấc"), ("SƯ TỬ", "Tự tin, nói là làm"),
    ("CÚ ĐÊM", "Ban ngày buồn ngủ, đêm thì tỉnh"), ("HEO MẬP", "Đói bụng cả ngày luôn"),
    ("CHIM CÁNH CỤT", "Lạch bạch nhưng rất kiên trì"), ("CÁ HEO", "Năng lượng tích cực lan toả"),
]
CRUSH = [
    ("THẦM THÍCH", "Crush đang để ý bạn đó"), ("TÒ MÒ", "Crush muốn biết thêm về bạn"),
    ("NGẠI NGÙNG", "Muốn nhắn mà không dám"), ("BẠN TỐT", "Hiện tại chỉ coi là bạn thôi"),
    ("CHƯA ĐỂ Ý", "Thử xuất hiện nhiều hơn xem"), ("NHỚ NHỚ", "Vừa nghĩ tới bạn xong đó"),
]
CO_KHONG = [
    ("CÓ", "Chắc chắn luôn!"), ("CÓ", "Mọi dấu hiệu đều nói có"), ("CÓ LẼ", "Thử đi rồi biết"),
    ("HỎI LẠI SAU", "Vũ trụ đang bận, hỏi lại nhé"), ("KHÔNG", "Đừng trông chờ vào nó"),
    ("KHÔNG", "Câu trả lời là không, tiếc ghê"), ("CHƯA PHẢI LÚC", "Kiên nhẫn thêm chút nữa"),
]
NANG_LUONG = ["Hãy dành 10 phút cho bản thân", "Ăn gì ngon vào sạc pin", "Ra ngoài hít thở chút đi",
              "Hôm nay quẩy hết mình được", "Ngủ một giấc là ổn", "Tìm bạn thân tâm sự đi"]


def _reading(effect_id: str):
    """(title, headline, lines) for one fortune effect."""
    if effect_id == "nws_boi_dode":
        head, line = _pick(DO_DEN)
        return "Hôm Nay Đỏ Hay Đen?", head, [line, f"May mắn: {35 + secrets.randbelow(65)}%"]
    if effect_id == "nws_boi_nenky":
        return "Nay Nên Hay Kỵ?", "NÊN · KỴ", [f"Nên: {_pick(NEN)}", f"Kỵ: {_pick(KY)}"]
    if effect_id == "nws_boi_tinhduyen":
        pct, line = _pick(TINH)
        return "Đường Tình Duyên Hôm Nay", f"{pct}%", [line]
    if effect_id == "nws_boi_vutru":
        return "Hôm Nay Vũ Trụ Nói Gì?", "THÔNG ĐIỆP", [_pick(VU_TRU)]
    if effect_id == "nws_boi_que":
        head, line = _pick(QUE)
        return "Xem Quẻ Hôm Nay", f"QUẺ {head}", [line, f"Số may: {secrets.randbelow(100):02d} · Màu: {_pick(COLORS)}"]
    if effect_id == "nws_boi_tarot":
        head, line = _pick(TAROT)
        return "Lá Bài Tarot Của Bạn", head, [line]
    if effect_id == "nws_boi_cung":
        return "Cung Hoàng Đạo May Mắn Hôm Nay", _pick(CUNG).upper(), [_pick(CUNG_LOI), f"Màu may mắn: {_pick(COLORS)}"]
    if effect_id == "nws_boi_tienbac":
        pct, line = _pick(TIEN)
        return "Vận Tài Lộc Hôm Nay", f"{pct}%", [line]
    if effect_id == "nws_boi_kieptruoc":
        return "Kiếp Trước Bạn Là", "BẠN LÀ...", [_pick(KIEP)]
    if effect_id == "nws_boi_tuonglai":
        return "10 Năm Nữa Bạn Sẽ", "TƯƠNG LAI", [_pick(TUONG_LAI)]
    if effect_id == "nws_boi_nguoiyeu":
        letter = _pick("ABCDĐGHKLMNPQSTVXY")
        return "Người Yêu Tương Lai", f"TÊN CÓ CHỮ {letter}", [
            f"Cao {_pick(NY_CAO)} · {_pick(NY_NGHE)}", _pick(NY_TINH)]
    if effect_id == "nws_boi_thicu":
        head, line = _pick(THI)
        return "Vận Thi Cử Lần Tới", head, [line]
    if effect_id == "nws_boi_angi":
        return "Hôm Nay Ăn Gì?", _pick(AN).upper(), ["Vũ trụ đã chọn, đi ăn thôi!"]
    if effect_id == "nws_boi_convat":
        head, line = _pick(CON_VAT)
        return "Hôm Nay Bạn Là Con Gì?", head, [line]
    if effect_id == "nws_boi_crush":
        head, line = _pick(CRUSH)
        return "Crush Nghĩ Gì Về Bạn?", head, [line, f"Độ hợp nhau: {40 + secrets.randbelow(60)}%"]
    if effect_id == "nws_boi_cokhong":
        head, line = _pick(CO_KHONG)
        return "Điều Bạn Đang Nghĩ Sẽ...", head, [line]
    if effect_id == "nws_boi_nangluong":
        pct = 5 + secrets.randbelow(96)
        level = "Đầy pin" if pct >= 80 else "Khá ổn" if pct >= 55 else "Hơi yếu" if pct >= 30 else "Sắp sập nguồn"
        return "Pin Năng Lượng Hôm Nay", f"{pct}%", [level, _pick(NANG_LUONG)]
    raise FortuneError("unknown effect")


FORTUNE_EFFECTS = ("nws_boi_dode", "nws_boi_nenky", "nws_boi_tinhduyen", "nws_boi_vutru", "nws_boi_que",
                   "nws_boi_tarot", "nws_boi_cung", "nws_boi_tienbac", "nws_boi_kieptruoc", "nws_boi_tuonglai",
                   "nws_boi_nguoiyeu", "nws_boi_thicu", "nws_boi_angi", "nws_boi_convat", "nws_boi_crush",
                   "nws_boi_cokhong", "nws_boi_nangluong")
# card colours: (top, bottom, edge, title/headline, text)
THEMES = {
    "fortune": ((92, 14, 30), (40, 6, 20), (232, 190, 96), (250, 214, 120), (255, 240, 225)),
    "love": ((190, 40, 100), (110, 14, 60), (255, 200, 220), (255, 225, 236), (255, 244, 248)),
    "cosmic": ((49, 30, 129), (18, 10, 52), (196, 181, 253), (233, 222, 255), (244, 240, 255)),
    "money": ((10, 80, 50), (4, 40, 26), (240, 200, 90), (252, 222, 130), (236, 252, 240)),
    "homework": ((252, 252, 248), (240, 244, 236), (40, 160, 90), (30, 120, 70), (30, 40, 35)),
}
EFFECT_THEME = {"nws_boi_tinhduyen": "love", "nws_boi_nguoiyeu": "love", "nws_boi_crush": "love",
                "nws_boi_vutru": "cosmic", "nws_boi_tarot": "cosmic", "nws_boi_cung": "cosmic",
                "nws_boi_cokhong": "cosmic", "nws_boi_kieptruoc": "cosmic",
                "nws_boi_tienbac": "money", "nws_boi_thicu": "money"}


# ------------------------------------------------------------------ drawing
def _load(data: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception:
        raise FortuneError("invalid image")
    if max(im.size) > MAX_SIDE:
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    if min(im.size) < 64:
        raise FortuneError("image too small")
    return im


def _wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _card(photo: Image.Image, title: str, headline: str, lines: list[str], *, theme: str) -> bytes:
    W, H = photo.size
    # Compact card: Locket overlays the filter-name pill over the bottom ~13% of the
    # photo, so the card stays smaller and ends above that band (see y0 below).
    s = W / 1000 * 0.78
    cw = int(W * 0.74)
    pad = int(34 * s)
    ft = _font(OSWALD, 40 * s, "Medium")
    fh = _font(ANTON, (96 if len(headline) <= 10 else 70) * s)
    fl = _font(OSWALD, 38 * s, "Regular")
    fn = _font(OSWALD, 22 * s, "Light")
    probe = ImageDraw.Draw(photo)
    body = [ln for line in lines for ln in _wrap(probe, line, fl, cw - 2 * pad)]
    heads = _wrap(probe, headline, fh, cw - 2 * pad)
    lh, hh = int(50 * s), int(fh.size * 1.12)
    ch = pad + int(52 * s) + hh * len(heads) + int(14 * s) + lh * len(body) + int(40 * s) + pad
    ch = min(ch, int(H * 0.7))
    # Bottom edge at 84% of the height: clear of Locket's filter-name pill.
    x0, y0 = (W - cw) // 2, max(int(H * 0.04), int(H * 0.84) - ch)
    top, bot, edge, gold, ink = THEMES.get(theme, THEMES["fortune"])
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    grad = Image.new("RGBA", (1, ch))
    for y in range(ch):
        t = y / max(1, ch - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bot)) + (240,))
    mask = Image.new("L", (cw, ch), 0)
    r = int(36 * s)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), r, fill=255)
    card.paste(grad.resize((cw, ch)), (0, 0), mask)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((4 * s, 4 * s, cw - 4 * s, ch - 4 * s), r, outline=edge + (255,), width=max(2, int(4 * s)))
    if theme != "homework":
        for cx in (pad + 10 * s, cw - pad - 10 * s):  # little coins in the top corners
            rr = 16 * s
            d.ellipse((cx - rr, pad - rr + 8 * s, cx + rr, pad + rr + 8 * s), outline=gold + (255,), width=max(2, int(3 * s)))
            d.rectangle((cx - 5 * s, pad + 3 * s, cx + 5 * s, pad + 13 * s), outline=gold + (255,), width=max(1, int(2 * s)))
    y = pad
    d.text((cw / 2, y + 18 * s), title, font=ft, fill=gold + (255,), anchor="mm")
    y += int(52 * s)
    for hline in heads:
        d.text((cw / 2, y + hh / 2), hline, font=fh, fill=gold + (255,) if theme != "homework" else edge + (255,), anchor="mm")
        y += hh
    y += int(14 * s)
    for line in body:
        if y + lh > ch - pad - int(30 * s):
            break
        d.text((cw / 2, y + lh / 2), line, font=fl, fill=ink + (255,), anchor="mm")
        y += lh
    note = "AI có thể sai, kiểm tra lại nhé" if theme == "homework" else "Chỉ để vui thôi nha · NawStore"
    d.text((cw / 2, ch - pad + 4 * s), note, font=fn, fill=ink + (170,), anchor="mm")
    shadow = Image.new("RGBA", photo.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((x0, y0 + 10 * s, x0 + cw, y0 + ch + 10 * s), r, fill=(0, 0, 0, 110))
    out = photo.convert("RGBA")
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14 * s)))
    out.alpha_composite(card, (x0, y0))
    buf = io.BytesIO()
    out.convert("RGB").save(buf, format="PNG", compress_level=1)  # intermediate; JPEG for Locket
    return buf.getvalue()


def fortune(effect_id: str, data: bytes) -> bytes:
    title, head, lines = _reading(effect_id)
    return _card(_load(data), title, head, lines, theme=EFFECT_THEME.get(effect_id, "fortune"))


# ------------------------------------------------------------------ homework
HOMEWORK_PROMPT = (
    "Bạn là gia sư. Ảnh có thể chứa một đề bài hoặc bài tập (trắc nghiệm, toán, tiếng Anh, ...). "
    "Hãy đọc đề và giải. Chỉ trả về JSON đúng dạng: "
    '{"found": true|false, "answers": [{"q": "1", "a": "C"}], "summary": "..."} . '
    "found=false nếu ảnh không có đề bài rõ ràng. Với trắc nghiệm, a chỉ là chữ cái đáp án. "
    "Với bài tự luận, a là kết quả cuối ngắn gọn (tối đa 40 ký tự). Tối đa 12 câu, đúng thứ tự trong đề. "
    "summary: một câu tiếng Việt CÓ DẤU đầy đủ, ngắn (tối đa 60 ký tự) về đề. Không bịa câu hỏi không có trong ảnh. "
    "Viết công thức bằng ký tự thường như √, ², ³, ×, ÷, π, ≤, ≥, ≠, a/b; không dùng LaTeX hay dấu $."
)

_SUP = str.maketrans("0123456789n+-", "⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ⁺⁻")
_SYMBOLS = {r"\\left": "", r"\\right": "", r"\\cdot": "·", r"\\times": "×", r"\\div": "÷", r"\\pi": "π",
            r"\\leq?": "≤", r"\\geq?": "≥", r"\\neq?": "≠", r"\\pm": "±", r"\\infty": "∞", r"\\circ": "°"}


def _group(s: str) -> str:
    return s if re.fullmatch(r"[0-9.,]+|[A-Za-z]|√?\(.*\)", s) else f"({s})"


def _plain(text: str) -> str:
    """Turn the bits of LaTeX a model sometimes writes anyway into characters the card font draws."""
    t = text.replace("$", "")
    for _ in range(3):  # nested \sqrt / \frac
        t = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: f"{_group(m[1])}/{_group(m[2])}", t)
        t = re.sub(r"\\sqrt\{([^{}]*)\}", lambda m: "√" + _group(m[1]), t)
    t = re.sub(r"\\sqrt\s*(\w)", r"√\1", t)
    for k, v in _SYMBOLS.items():
        t = re.sub(k + r"(?![a-zA-Z])", v, t)
    t = re.sub(r"\^\{([0-9n+-]+)\}|\^([0-9n])", lambda m: (m[1] or m[2]).translate(_SUP), t)
    t = re.sub(r"\\[a-zA-Z]+", "", t).replace("\\", "").replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", t).strip()


def parse_answers(text: str) -> dict:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise FortuneError("no json")
    try:
        obj = json.loads(m.group(0))
    except Exception:
        raise FortuneError("bad json")
    items = []
    for it in (obj.get("answers") or [])[:12]:
        if isinstance(it, dict):
            q, a = _plain(str(it.get("q", "")))[:6], _plain(str(it.get("a", "")))[:40]
            if a:
                items.append((q, a))
    return {"found": bool(obj.get("found")) and bool(items), "answers": items,
            "summary": _plain(str(obj.get("summary") or ""))[:60]}


def homework_card(data: bytes, result: dict) -> bytes:
    photo = _load(data)
    if not result["found"]:
        return _card(photo, "Giải Bài Tập", "CHƯA THẤY ĐỀ", ["Chụp rõ đề bài rồi thử lại nhé"], theme="homework")
    items = result["answers"]
    short = all(len(a) <= 3 for _, a in items)
    if short:  # multiple choice: "1-C  2-B  3-A" packed in rows of four
        chips = [f"{q}-{a}" if q else a for q, a in items]
        lines = ["   ".join(chips[i:i + 4]) for i in range(0, len(chips), 4)]
    else:
        lines = [f"{q}. {a}" if q else a for q, a in items]
    return _card(photo, result["summary"] or "Giải Bài Tập", "ĐÁP ÁN", lines, theme="homework")
