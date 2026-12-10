import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.pipeline import GENERATED, ROOT
from tools.prompts.draw import redraw
from tools.prompts.layout import Move, moves, sideways_moves
from tools.prompts.textures import TARGETS, Target, archive_bytes, load, locate

HEADER = GENERATED / "prompts_data.h"
PREVIEW = ROOT / "out" / "prompts" / "preview.png"
SIDEWAYS_HEADER = GENERATED / "sideways_data.h"
SIDEWAYS_PREVIEW = ROOT / "out" / "prompts" / "preview_sideways.png"
SIDES = (1, 2)
BOTH = 3
LONGEST_RUN = 255
PALETTE_BYTES = 256 * 4
OWN_PALETTE_PIXELS = 128 * 32
SPARE = 16
LINE = 32
ZOOM = 3
BACKDROP = (90, 90, 90, 255)


@dataclass(frozen=True)
class Patch:
    file: str
    offset: int
    size: int
    original_fnv: int
    data: bytes


@dataclass(frozen=True)
class Sideways:
    width: int
    height: int
    key: int
    sides: int
    indices: bytes
    palette: bytes


def fnv1a(data: bytes) -> int:
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value


def read_archive(file: str, offset: int, size: int) -> bytes:
    return archive_bytes(file)[offset : offset + size]


def palette_of(target: Target) -> bytes:
    return read_archive(target.archive, locate(target)[2], PALETTE_BYTES)


def nearest(colour: tuple[int, int, int, int], palette: bytes) -> int:
    def distance(index: int) -> int:
        return sum((colour[channel] - palette[index * 4 + channel]) ** 2 for channel in range(4))

    return min(range(len(palette) // 4), key=distance)


def colours_of(palette: bytes) -> list[tuple[int, ...]]:
    return [tuple(palette[index * 4 : index * 4 + 4]) for index in range(len(palette) // 4)]


def merges(palette: bytes) -> dict[int, int]:
    colours = colours_of(palette)
    pairs = sorted((sum((a - b) ** 2 for a, b in zip(colours[low], colours[high])), low, high) for low in range(len(colours)) for high in range(low + 1, len(colours)))
    merged: dict[int, int] = {}
    for _, low, high in pairs:
        if len(merged) == SPARE:
            break
        if low not in merged and high not in merged and low not in merged.values() and high not in merged.values():
            merged[high] = low
    return merged


def wanted(pixels: list[tuple[int, int, int, int]]) -> list[tuple[int, ...]]:
    strip = Image.new("RGBA", (len(pixels), 1))
    strip.putdata(pixels)
    reduced = strip.quantize(SPARE, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    return colours_of(bytes(reduced.getpalette("RGBA")))


def kept(target: Target) -> bytes:
    offset, size, _ = locate(target)
    original = read_archive(target.archive, offset, size)
    before = load(target).get_flattened_data()
    after = redraw(target, load(target)).get_flattened_data()
    merged = merges(palette_of(target))
    palette = bytearray(palette_of(target))
    for slot, colour in zip(merged, wanted([new for old, new in zip(before, after) if old != new])):
        palette[slot * 4 : slot * 4 + 4] = bytes(colour)
    index = {colour: nearest(colour, palette) for colour in {new for old, new in zip(before, after) if old != new}}
    return bytes(merged.get(byte, byte) if old == new else index[new] for byte, old, new in zip(original, before, after)) + bytes(palette)


def recoloured(target: Target) -> bytes:
    reduced = redraw(target, load(target)).quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    return reduced.tobytes() + bytes(reduced.getpalette("RGBA")).ljust(PALETTE_BYTES, b"\0")


@cache
def block(target: Target) -> bytes:
    return recoloured(target) if target.width * target.height <= OWN_PALETTE_PIXELS else kept(target)


def patch(target: Target) -> Patch:
    offset, size, _ = locate(target)
    original = read_archive(target.archive, offset, size + PALETTE_BYTES)
    data = block(target)
    changed = [index for index, (old, new) in enumerate(zip(original, data)) if old != new]
    first, last = changed[0], changed[-1] + 1
    return Patch(target.archive, offset + first, last - first, fnv1a(original[first:last]), data[first:last])


@cache
def redrawn() -> list[Target]:
    return [target for target in TARGETS if redraw(target, load(target)).tobytes() != load(target).tobytes()]


def patches() -> list[Patch]:
    return [patch(target) for target in redrawn()]


def array(name: str, data: bytes) -> str:
    lines = [",".join(str(byte) for byte in data[start : start + LINE]) for start in range(0, len(data), LINE)]
    return f"inline constexpr uint8_t {name}[] = {{\n    " + ",\n    ".join(lines) + ",\n};\n"


def colours(name: str, palette: bytes) -> str:
    words = [f"0x{palette[i + 3]:02X}{palette[i]:02X}{palette[i + 1]:02X}{palette[i + 2]:02X}u" for i in range(0, len(palette), 4)]
    lines = [", ".join(words[start : start + 8]) for start in range(0, len(words), 8)]
    return f"inline constexpr uint32_t {name}[] = {{\n    " + ",\n    ".join(lines) + ",\n};\n"


def numbers(values: tuple[int, int, int, int]) -> str:
    return "{" + ", ".join(str(value) for value in values) + "}"


def layout_rows(found: list[Move], indent: str) -> str:
    return "\n".join(f"{indent}{{0x{item.address:X}, {numbers(item.was)}, {numbers(item.now)}}}," for item in found)


def render_layout(found: list[Move]) -> str:
    sides = "\n".join(f"    {{\n{layout_rows(sideways_moves(side), '        ')}\n    }}," for side in SIDES)
    letters_table = f"inline constexpr LayoutMove kLayout[] = {{\n{layout_rows(found, '    ')}\n}};\n"
    sideways_table = f"inline constexpr LayoutMove kLayoutSideways[{len(SIDES)}][{len(found)}] = {{\n{sides}\n}};\n"
    return f"{letters_table}\n{sideways_table}"


def render_header(found: list[Patch]) -> str:
    arrays = "\n".join(array(f"kPrompt{index}", item.data) for index, item in enumerate(found))
    rows = "\n".join(f'    {{"{item.file}", 0x{item.offset:X}, {item.size}, 0x{item.original_fnv:08X}u, kPrompt{index}}},' for index, item in enumerate(found))
    return f'#pragma once\n\n#include <cstdint>\n\n#include "game/prompts.h"\n#include "kernel/read_patch.h"\n\nnamespace game {{\n\n{arrays}\ninline constexpr kernel::ReadPatch kPrompts[] = {{\n{rows}\n}};\n\n{render_layout(moves())}\n}}  // namespace game\n'


@cache
def guest_indices(target: Target) -> bytes:
    offset, size, _ = locate(target)
    return block(target)[:size] if target in redrawn() else read_archive(target.archive, offset, size)


def histogram_key(indices: bytes) -> int:
    counts = [0] * 256
    for index in indices:
        counts[index] += 1
    return fnv1a(b"".join(count.to_bytes(4, "little") for count in counts))


def quantized(image: Image.Image) -> tuple[bytes, bytes]:
    reduced = image.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    return reduced.tobytes(), bytes(reduced.getpalette("RGBA"))


def side_block(target: Target, image: Image.Image) -> tuple[bytes, bytes]:
    if target.width * target.height <= OWN_PALETTE_PIXELS:
        return quantized(image)
    offset, size, palette_at = locate(target)
    palette = block(target)[size:] if target in redrawn() else read_archive(target.archive, palette_at, PALETTE_BYTES)
    before = redraw(target, load(target)).get_flattened_data()
    after = image.get_flattened_data()
    near = {colour: nearest(colour, palette) for colour in {new for old, new in zip(before, after) if old != new}}
    return bytes(index if old == new else near[new] for index, old, new in zip(guest_indices(target), before, after)), palette


def sideways_pictures(target: Target) -> list[tuple[int, Image.Image]]:
    images = {side: redraw(target, load(target), side) for side in SIDES}
    if all(image.tobytes() == load(target).tobytes() for image in images.values()):
        return []
    if images[1].tobytes() == images[2].tobytes():
        return [(BOTH, images[1])]
    return list(images.items())


@cache
def sideways_entries() -> list[Sideways]:
    found: list[Sideways] = []
    for target in TARGETS:
        key = histogram_key(guest_indices(target))
        for sides, image in sideways_pictures(target):
            entry = Sideways(target.width, target.height, key, sides, *side_block(target, image))
            if entry not in found:
                found.append(entry)
    return found


def sideways_arrays(index: int, item: Sideways) -> str:
    return array(f"kSidewaysRuns{index}", runs(item.indices)) + "\n" + colours(f"kSidewaysPalette{index}", item.palette)


def sideways_row(index: int, item: Sideways) -> str:
    size = len(runs(item.indices))
    return f"    {{{item.width}, {item.height}, 0x{item.key:08X}u, {item.sides}, kSidewaysRuns{index}, {size}, kSidewaysPalette{index}}},"


def render_sideways(found: list[Sideways]) -> str:
    arrays = "\n".join(sideways_arrays(index, item) for index, item in enumerate(found))
    rows = "\n".join(sideways_row(index, item) for index, item in enumerate(found))
    body = f"{arrays}\ninline constexpr SidewaysPicture kSideways[] = {{\n{rows}\n}};\n"
    return f'#pragma once\n\n#include <cstdint>\n\n#include "game/sideways.h"\n\nnamespace game {{\n\n{body}\n}}  // namespace game\n'


def runs(indices: bytes) -> bytes:
    packed = bytearray()
    for index in indices:
        if packed and packed[-1] == index and packed[-2] < LONGEST_RUN:
            packed[-2] += 1
        else:
            packed += bytes((1, index))
    return bytes(packed)


def unpack(packed: bytes) -> bytes:
    return b"".join(bytes((packed[at + 1],)) * packed[at] for at in range(0, len(packed), 2))


def picture(item: Sideways) -> Image.Image:
    return Image.frombytes("RGBA", (item.width, item.height), b"".join(item.palette[index * 4 : index * 4 + 4] for index in item.indices))


def shown(target: Target) -> Image.Image:
    data = block(target)
    pixels, palette = data[:-PALETTE_BYTES], data[-PALETTE_BYTES:]
    return Image.frombytes("RGBA", (target.width, target.height), b"".join(palette[index * 4 : index * 4 + 4] for index in pixels))


def preview(path: Path, pairs: list[tuple[Image.Image, Image.Image]]) -> None:
    zoom = [ZOOM if before.width <= 256 else 1 for before, _ in pairs]
    page = Image.new("RGBA", (max(before.width * 2 * k + 8 for (before, _), k in zip(pairs, zoom)), sum(before.height * k + 8 for (before, _), k in zip(pairs, zoom))), BACKDROP)
    top = 0
    for (before, after), k in zip(pairs, zoom):
        for column, picture in enumerate((before, after)):
            page.alpha_composite(picture.resize((picture.width * k, picture.height * k), Image.NEAREST), (column * (before.width * k + 8), top))
        top += before.height * k + 8
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)


def letters(target: Target) -> Image.Image:
    return shown(target) if target in redrawn() else load(target)


def sideways_pairs() -> list[tuple[Image.Image, Image.Image]]:
    pairs = []
    for target in TARGETS:
        key = (target.width, target.height, histogram_key(guest_indices(target)))
        pairs += [(letters(target), picture(item)) for item in sideways_entries() if (item.width, item.height, item.key) == key]
    return pairs


def main() -> None:
    HEADER.parent.mkdir(parents=True, exist_ok=True)
    HEADER.write_text(render_header(patches()))
    preview(PREVIEW, [(load(target), shown(target)) for target in redrawn()])
    SIDEWAYS_HEADER.write_text(render_sideways(sideways_entries()))
    preview(SIDEWAYS_PREVIEW, sideways_pairs())


if __name__ == "__main__":
    main()
