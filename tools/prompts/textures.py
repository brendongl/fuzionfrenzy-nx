import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.data.afs import entries
from tools.data.pitxd import images, to_rgba
from tools.pipeline import GAME

HEADER = 40
GAP = 4
BACKDROP = (60, 60, 60, 255)


@dataclass(frozen=True)
class Target:
    archive: str
    entry: str
    image: int
    width: int
    height: int
    depth: int
    sha1: str


TARGETS: tuple[Target, ...] = (
    Target("TMNTE.DAT", "menu_xbox.txd", 15, 512, 512, 8, "2675f4fedbdaa9f666f86da24dcefa1efa78b14b"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 0, 256, 256, 8, "52ec8bc7c78886490fe9c4612cc605aba262eb08"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 1, 64, 16, 8, "08e3630d4cedbd7c46b604cd2fda255f25411090"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 2, 16, 16, 8, "b3d94b5f1d424a6557bc55f072e2a284c96d29d6"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 3, 16, 16, 8, "754137b4c1a0a011174a1440f8880fb43a56149a"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 4, 16, 16, 8, "1cf74024885f9c37a11c6a4b4a3240c3e27ce36f"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 5, 16, 16, 8, "63de260cfff4066e252522307f60377688b97be1"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 6, 16, 16, 8, "98b2ae0f6072d5353cf337733bfe89b0d3fee075"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 7, 16, 32, 8, "32d32e97f3c2d6a7ddbd70b35ca44d2ae43a42a9"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 8, 8, 32, 8, "db504ad319422dc1f6fb96117fb8f8bca5231204"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 9, 64, 16, 8, "d31fd262b4964bffd7ffb7e2b40deb1a1b620d98"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 13, 8, 32, 8, "6db3eb6fc1b2c1927bf167d04c520d32282e16bf"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 14, 64, 16, 8, "db4024f0dafe5ce8e1491fd44fbd59aec36f5ed3"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 16, 16, 16, 8, "d63c67bbe45804f970993b688bcf76ddcfc030b8"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 17, 16, 32, 8, "49d29c8995681cce05199b12f024175cccf84640"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 18, 512, 512, 8, "156112d49db3b8fd5dfc51f2fd682f6322d88714"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 19, 16, 16, 8, "35be22b3db72600841004b2fb58c6d4e41ae399c"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 20, 16, 16, 8, "78a201f01f138613bc30274fb2b7c1f7a5d596ec"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 21, 16, 16, 8, "fbfcaaed90abbfb56b16fed77d52570d41a87e35"),
    Target("TMNTE.DAT", "oppad_xbox.txd", 22, 16, 16, 8, "8e8d921865f7df9789f7961faba8768d4d3d4bbc"),
    Target("TMNTE.DAT", "pause_xbox.txd", 4, 256, 256, 8, "52ec8bc7c78886490fe9c4612cc605aba262eb08"),
    Target("TMNTE.DAT", "stage_sel_xbox.txd", 17, 512, 512, 8, "65879e7f0dcffd674b1121a897473f9cae1aa470"),
    Target("TMNTE.DAT", "option_xbox.txd", 0, 256, 256, 8, "52ec8bc7c78886490fe9c4612cc605aba262eb08"),
    Target("TMNTE.DAT", "option_xbox.txd", 14, 128, 32, 8, "bf8bb0294a2a5740fa3f8d041bba4d74070b0182"),
    Target("TMNTE.DAT", "db_data_xbox.txd", 1, 128, 32, 8, "ba848dba2697725fbcf5517c187100a3f5e3f6d1"),
    Target("TMNTE.DAT", "chrsel_sl.txd", 10, 256, 256, 8, "5601f048c69c3dea30ab9e0a0c2a98b36be99091"),
    Target("TMNTE.DAT", "chrsel_sl.txd", 12, 256, 256, 8, "70daf2ab59ba656d60a4d6052b766565046d286e"),
)


@cache
def archive_bytes(archive: str) -> bytes:
    return (GAME / "assets" / archive).read_bytes()


@cache
def directory(archive: str) -> dict[str, tuple[int, int]]:
    table, names = entries(archive_bytes(archive))
    return {str(name): tuple(row[:2]) for row, name in zip(table, names)}


def entry_images(archive: str, entry: str) -> list[tuple]:
    offset, size = directory(archive)[entry]
    return [(offset + position, *rest) for position, *rest in images(archive_bytes(archive)[offset : offset + size])]


def locate(target: Target) -> tuple[int, int, int]:
    position, _, height, _, stride, _, _ = entry_images(target.archive, target.entry)[target.image]
    pixels = position + HEADER
    return pixels, stride * height, pixels + stride * height


def load(target: Target) -> Image.Image:
    _, width, height, depth, stride, pixels, palette = entry_images(target.archive, target.entry)[target.image]
    return to_rgba(width, height, depth, stride, pixels, palette)


def sheet(archive: str, entry: str, path: Path) -> None:
    pictures = [to_rgba(*image[1:]) for image in entry_images(archive, entry)]
    width = sum(picture.width + GAP for picture in pictures)
    page = Image.new("RGBA", (width, max(picture.height for picture in pictures)), BACKDROP)
    left = 0
    for picture in pictures:
        page.alpha_composite(picture, (left, 0))
        left += picture.width + GAP
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)
