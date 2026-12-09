"""Draw the multi-shot Photobooth progress cards (assets/booth/shot_K_of_N.png)
and the welcome image (assets/nawstore-intro.png) in one brand style.

When a frame has N photo slots, shots 1..N-1 return one of these cards instead of a
finished frame: "Đã chụp K/N - ấn X để chụp tiếp". The last shot composes all N
photos into the frame. Styles live in tools/naw_styles.py.

Usage: python3 tools/make_booth_cards.py [night|luxe|pastel|galaxy|film] [--welcome]
"""
from pathlib import Path
import sys

from naw_styles import STYLES, card, welcome

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "booth"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    style = args[0] if args else "night"
    if style not in STYLES:
        raise SystemExit("style must be one of: " + ", ".join(STYLES))
    OUT.mkdir(parents=True, exist_ok=True)
    for n in (2, 3, 4):
        for k in range(1, n):
            path = OUT / ("shot_%d_of_%d.png" % (k, n))
            card(style, k, n, seed=10 * n + k).save(path, optimize=True)
            print(path.relative_to(ROOT), path.stat().st_size)
    if "--welcome" in sys.argv:
        path = ROOT / "assets" / "nawstore-intro.png"
        welcome(style).save(path, optimize=True)
        print(path.relative_to(ROOT), path.stat().st_size)


if __name__ == "__main__":
    main()
