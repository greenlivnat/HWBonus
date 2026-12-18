# /// script
# requires-python = ">=3.10"
# ///
"""noise.py - letter noise and word noise with a fixed seed (standard library only).

  uv run noise.py FILE --type char|word --level 0.2 --seed 42
  uv run noise.py --demo            # char 20%, char 40%, word 20%, word 40% on texts/t4.txt

The noise is injected ONLY into the input of the first translator, so the
result is reproducible: the same seed gives the same output.
"""
import argparse
import random
import string
import sys
from pathlib import Path

KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm",
                 "קראטוןםפ", "שדגכעיחלךף", "זסבהנמצתץ"]          # + the Hebrew keyboard (bonus: t6)
RANDOM_WORDS = ["banana", "spaceship", "violin", "pillow", "cactus", "rocket", "teapot",
                "giraffe", "umbrella", "volcano", "pickle", "lantern", "noodle", "tornado"]
RANDOM_WORDS_HE = ["בננה", "חללית", "כינור", "כרית", "קקטוס", "טיל", "קומקום", "ג'ירפה",
                   "מטרייה", "הר געש", "מלפפון", "פנס", "אטריה", "סופה"]


def _is_hebrew(text: str) -> bool:
    return any("\u0590" <= c <= "\u05ff" for c in text)


def _neighbours() -> dict[str, str]:
    """Letters next to each letter on a QWERTY keyboard (same row, left and right)."""
    near = {}
    for row in KEYBOARD_ROWS:
        for i, ch in enumerate(row):
            near[ch] = row[max(0, i - 1)] + row[i + 1:i + 2]
    return near


NEAR = _neighbours()


def char_noise(text: str, level: float, seed: int = 42) -> str:
    """For a fraction `level` of the letters: keyboard neighbour, delete, or swap with the next letter."""
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, c in enumerate(chars) if c.isalpha()]
    picked = sorted(rng.sample(letters, round(len(letters) * level)))
    deleted: set[int] = set()
    for i in picked:
        if i in deleted:
            continue
        op = rng.choice(["neighbour", "delete", "swap"])
        low = chars[i].lower()
        if op == "neighbour" and low in NEAR:
            new = rng.choice(NEAR[low])
            chars[i] = new.upper() if chars[i].isupper() else new
        elif op == "delete":
            deleted.add(i)
        elif op == "swap" and i + 1 < len(chars) and chars[i + 1].isalpha():
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
    return "".join(c for i, c in enumerate(chars) if i not in deleted)


def word_noise(text: str, level: float, seed: int = 42) -> str:
    """Replace a fraction `level` of the words with random unrelated English words; keep punctuation."""
    rng = random.Random(seed)
    tokens = text.split(" ")
    words = [i for i, t in enumerate(tokens) if any(c.isalpha() for c in t)]
    pool = RANDOM_WORDS_HE if _is_hebrew(text) else RANDOM_WORDS
    for i in rng.sample(words, round(len(words) * level)):
        tok = tokens[i]
        start = len(tok) - len(tok.lstrip(string.punctuation))
        end = len(tok.rstrip(string.punctuation))
        tokens[i] = tok[:start] + rng.choice(pool) + tok[end:]
    return " ".join(tokens)


def apply(text: str, kind: str, level: float, seed: int = 42) -> str:
    if kind == "none" or level == 0:
        return text
    return (char_noise if kind == "char" else word_noise)(text, level, seed)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--type", choices=["char", "word"], default="char")
    ap.add_argument("--level", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.demo:
        text = Path("texts/t4.txt").read_text(encoding="utf-8").strip()
        for kind in ("char", "word"):
            for level in (0.2, 0.4):
                print(f"{kind} {int(level * 100)}%: {apply(text, kind, level, a.seed)[:70]}...")
        return 0
    if not a.file:
        ap.print_help()
        return 2
    print(apply(Path(a.file).read_text(encoding="utf-8").strip(), a.type, a.level, a.seed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
