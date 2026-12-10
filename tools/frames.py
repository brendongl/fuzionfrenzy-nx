import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.pipeline import ROOT
from tools.run import RUN_DIR

FIRST_FRAME = ROOT / "out" / "first-frame.png"
BLACK = 16


def load(path: Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def lit_share(image: Image.Image) -> float:
    brightest = image.split()
    lit = Image.eval(brightest[0], threshold)
    for channel in brightest[1:]:
        lit = Image.composite(lit, Image.eval(channel, threshold), lit)
    return lit.histogram()[255] / (image.width * image.height)


def threshold(value: int) -> int:
    return 255 if value > BLACK else 0


def colours(image: Image.Image) -> int:
    return len(image.getcolors(image.width * image.height))


def difference(a: Image.Image, b: Image.Image) -> float:
    means = ImageStat.Stat(ImageChops.difference(a, b)).mean
    return sum(means) / len(means)


def palette(image: Image.Image, box: tuple[int, int, int, int], count: int) -> list[tuple[int, int, int]]:
    area = image.crop(box)
    counted = sorted(area.getcolors(area.width * area.height), reverse=True)
    return [colour for _, colour in counted[:count]]


def frame_at(number: int) -> Image.Image:
    return load(RUN_DIR / "cap" / f"ref_{number:05d}.tga")


def best_frame(folder: Path) -> Path:
    return max(sorted(folder.glob("ref_*.tga")), key=lambda path: lit_share(load(path)))


def main() -> None:
    folder = RUN_DIR / "cap"
    for path in sorted(folder.glob("ref_*.tga")):
        image = load(path)
        print(f"{path.name}  lit {lit_share(image):.3f}  colours {colours(image)}")
    load(best_frame(folder)).save(FIRST_FRAME)
    print(f"best frame saved to {FIRST_FRAME}")


if __name__ == "__main__":
    main()
