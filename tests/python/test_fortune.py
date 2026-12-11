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
        assert out.getpixel((400, 780)) != (90, 140, 200)  # the card sits in the lower part
        assert out.getpixel((400, 950)) == (90, 140, 200)  # Locket's filter-name pill band stays clear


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


def test_latex_answers_become_plain_symbols():
    _plain, parse_answers = fortune._plain, fortune.parse_answers
    cases = {
        r"x + 4\sqrt{3x} + 12": "x + 4√(3x) + 12",
        r"$\frac{1}{2}$": "1/2",
        r"\dfrac{x+1}{3}": "(x+1)/3",
        r"x^2 + y^{10}": "x² + y¹⁰",
        r"a \leq b \cdot c": "a ≤ b · c",
        r"\sqrt{\frac{1}{4}}": "√(1/4)",
        r"\left(x+1\right)^2": "(x+1)²",
        "C": "C",
    }
    for src, want in cases.items():
        assert _plain(src) == want, src
    r = parse_answers('{"found": true, "answers": [{"q": "1", "a": "x + 4\\\\sqrt{3x} + 12"}], "summary": "Rút gọn"}')
    assert r["answers"] == [("1", "x + 4√(3x) + 12")]


def test_menu_fortunes_match_server_fortunes():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("fl", pathlib.Path(__file__).parents[2] / "tools" / "filter_library.py")
    lib = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lib)
    assert [e[0] for e in lib.FORTUNE] == list(fortune.FORTUNE_EFFECTS)
    assert len(fortune.FORTUNE_EFFECTS) == 17
