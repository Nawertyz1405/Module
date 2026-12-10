import io
import json

from PIL import Image

from backend import fortune


def _photo():
    buf = io.BytesIO()
    Image.new("RGB", (800, 1000), (90, 140, 200)).save(buf, format="PNG")
    return buf.getvalue()


def test_every_fortune_draws_a_card_on_the_photo():
    for eid in fortune.FORTUNE_EFFECTS:
        out = Image.open(io.BytesIO(fortune.fortune(eid, _photo()))).convert("RGB")
        assert out.size == (800, 1000)
        assert out.getpixel((400, 100)) == (90, 140, 200)  # top of the photo untouched
        assert out.getpixel((400, 880)) != (90, 140, 200)  # the card sits at the bottom


def test_homework_answers_are_parsed_and_capped():
    raw = json.dumps({"found": True, "answers": [{"q": str(i), "a": "A"} for i in range(1, 20)], "summary": "x" * 99})
    r = fortune.parse_answers("```json\n" + raw + "\n```")
    assert r["found"] and len(r["answers"]) == 12 and len(r["summary"]) == 60


def test_homework_without_exercise_says_so_instead_of_inventing():
    r = fortune.parse_answers('{"found": true, "answers": []}')
    assert not r["found"]
    out = Image.open(io.BytesIO(fortune.homework_card(_photo(), r)))
    assert out.size == (800, 1000)


def test_bad_model_text_is_an_error():
    try:
        fortune.parse_answers("sorry, I cannot")
    except fortune.FortuneError:
        return
    raise AssertionError("expected FortuneError")
