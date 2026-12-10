from PIL import Image

from tools.frames import colours, lit_share


def test_lit_share_counts_pixels_brighter_than_16():
    image = Image.new("RGB", (10, 10))
    image.paste((17, 0, 0), (0, 0, 10, 3))
    image.paste((16, 16, 16), (0, 3, 10, 6))
    image.paste((0, 17, 0), (0, 6, 10, 7))
    image.paste((0, 0, 200), (0, 7, 10, 8))
    assert lit_share(image) == 0.5


def test_colours_counts_distinct_values():
    image = Image.new("RGB", (4, 1))
    image.putdata([(0, 0, 0), (1, 0, 0), (1, 0, 0), (0, 0, 9)])
    assert colours(image) == 3
