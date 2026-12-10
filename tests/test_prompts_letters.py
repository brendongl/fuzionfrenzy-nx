from pathlib import Path

import pytest
from PIL import Image, ImageFont

from tools.prompts import draw
from tools.prompts.letters import FONTS, badge_letters, render, words


def test_every_drawn_text_is_stored():
    for text in badge_letters():
        assert draw.lettering("badge", text).size == (draw.TILE, draw.TILE)
    for text in words():
        assert draw.lettering("word", text).size == (draw.TILE * len(text), draw.TILE)


def test_drawing_needs_no_font(monkeypatch):
    def refuse(*args, **kwargs):
        raise OSError("no fonts on this machine")

    monkeypatch.setattr(ImageFont, "truetype", refuse)
    draw.badge("A", (21, 25))
    draw.glyphs(Image.new("RGBA", (64, 16)), "SL", (64, 16), (27, 12))


@pytest.mark.skipif(not all(Path(font).exists() for font in FONTS.values()), reason="needs the macOS fonts")
def test_stored_letters_match_the_fonts():
    for kind, texts in (("badge", badge_letters()), ("word", words())):
        for text in texts:
            assert render(kind, text).tobytes() == draw.lettering(kind, text).tobytes()
