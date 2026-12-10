import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image

from afs import entries

IMAGE = 0x18
STRUCT = 0x01


def images(blob):
    out = []
    pos = 0
    while True:
        pos = blob.find(b"\x18\x00\x00\x00", pos)
        if pos < 0 or pos + 40 > len(blob):
            return out
        size, lib = struct.unpack_from("<II", blob, pos + 4)
        st, ss, sl = struct.unpack_from("<III", blob, pos + 12)
        if st != STRUCT or ss != 16 or sl != lib:
            pos += 4
            continue
        w, h, depth, stride = struct.unpack_from("<iiii", blob, pos + 24)
        px = pos + 40
        pixels = blob[px:px + stride * h]
        palette = None
        if depth in (4, 8):
            count = 1 << depth
            palette = blob[px + stride * h: px + stride * h + count * 4]
        out.append((pos, w, h, depth, stride, pixels, palette))
        pos += 12 + size


def to_rgba(w, h, depth, stride, pixels, palette):
    img = Image.new("RGBA", (w, h))
    out = img.load()
    for y in range(h):
        row = pixels[y * stride:(y + 1) * stride]
        for x in range(w):
            if depth == 8:
                i = row[x] * 4
                r, g, b, a = palette[i:i + 4]
            elif depth == 4:
                v = row[x >> 1]
                v = (v >> 4) if x & 1 else (v & 0xF)
                r, g, b, a = palette[v * 4:v * 4 + 4]
            else:
                r, g, b, a = row[x * 4:x * 4 + 4]
            out[x, y] = (r, g, b, a)
    return img


def main():
    path, mode = sys.argv[1], sys.argv[2]
    data = open(path, "rb").read()
    table, names = entries(data)
    picked = []
    total = 0
    for (off, size), name in zip(table, names):
        if not name or not name.lower().endswith(".txd"):
            continue
        imgs = images(data[off:off + size])
        total += len(imgs)
        dims = ", ".join(f"{w}x{h}/{d}" for _, w, h, d, *_ in imgs[:5])
        if mode == "list":
            print(f"{name:<20} {len(imgs):>3} img  {dims}{' ...' if len(imgs) > 5 else ''}")
        for img in imgs:
            picked.append((name, img))
    if mode == "list":
        print("total images", total)
        return
    wanted = set(sys.argv[4].split(","))
    sel = [(n, i) for n, i in picked if n in wanted]
    tiles = []
    for name, (pos, w, h, depth, stride, pixels, palette) in sel:
        im = to_rgba(w, h, depth, stride, pixels, palette)
        bg = Image.new("RGBA", im.size, (40, 40, 60, 255))
        bg.alpha_composite(im)
        tiles.append(bg.convert("RGB"))
    width = 1024
    x = y = row_h = 0
    placed = []
    for t in tiles:
        if t.width > width:
            t = t.resize((width, t.height * width // t.width))
        if x + t.width > width:
            x, y = 0, y + row_h + 4
            row_h = 0
        placed.append((t, x, y))
        x += t.width + 4
        row_h = max(row_h, t.height)
    sheet = Image.new("RGB", (width, y + row_h), (0, 0, 0))
    for t, px, py in placed:
        sheet.paste(t, (px, py))
    sheet.save(sys.argv[3])
    print(f"{len(tiles)} images -> {sys.argv[3]} {sheet.size}")


if __name__ == "__main__":
    main()
