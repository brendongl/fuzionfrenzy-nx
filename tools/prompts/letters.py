import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.prompts.draw import BUBBLES, CHOICE, GLYPHS, LETTERS, SIDE_GLYPHS, TILE

FONTS = {
    "badge": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "word": "/System/Library/Fonts/Supplemental/Arial Black.ttf",
}
SIZE = 150


def badge_letters() -> list[str]:
    spots = [spot for group in BUBBLES.values() for spot in group] + CHOICE
    return sorted({spot[4] for spot in spots})


def words() -> list[str]:
    plain = {text for text, _, _ in GLYPHS.values()}
    sideways = {text for left, right, _, _ in SIDE_GLYPHS.values() for text in (left, right)}
    return sorted(plain | sideways)


def render(kind: str, text: str) -> Image.Image:
    mask = Image.new("L", (TILE * len(text), TILE), 0)
    font = ImageFont.truetype(FONTS[kind], SIZE)
    ImageDraw.Draw(mask).text((mask.width / 2, TILE / 2), text, font=font, fill=255, anchor="mm")
    return mask


def main() -> None:
    LETTERS.mkdir(parents=True, exist_ok=True)
    for kind, texts in (("badge", badge_letters()), ("word", words())):
        for text in texts:
            render(kind, text).save(LETTERS / f"{kind}_{text}.png")


if __name__ == "__main__":
    main()
