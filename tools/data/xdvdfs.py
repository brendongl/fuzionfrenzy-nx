import os
import struct
import sys

SECTOR = 2048
MAGIC = b"MICROSOFT*XBOX*MEDIA"


def find_base(f):
    for base in (0, 0x18300000, 0xFD90000, 0x89D80000, 0x2080000):
        f.seek(base + 0x10000)
        if f.read(20) == MAGIC:
            return base
    raise SystemExit("no XDVDFS volume")


def read_dir(f, base, sector, size, prefix, out):
    f.seek(base + sector * SECTOR)
    data = f.read(size)
    seen = set()
    stack = [0]
    while stack:
        off = stack.pop()
        if off in seen or off + 14 > len(data):
            continue
        seen.add(off)
        left, right, start, length, attr, nlen = struct.unpack_from("<HHIIBB", data, off)
        if left == 0xFFFF and right == 0xFFFF:
            continue
        name = data[off + 14: off + 14 + nlen].decode("latin-1")
        path = f"{prefix}/{name}"
        if attr & 0x10:
            out.append((path, start, length, True))
            if length:
                read_dir(f, base, start, length, path, out)
        else:
            out.append((path, start, length, False))
        if left:
            stack.append(left * 4)
        if right:
            stack.append(right * 4)


def main():
    iso = sys.argv[1]
    mode = sys.argv[2]
    with open(iso, "rb") as f:
        base = find_base(f)
        f.seek(base + 0x10000 + 20)
        root_sector, root_size = struct.unpack("<II", f.read(8))
        entries = []
        read_dir(f, base, root_sector, root_size, "", entries)
        entries.sort()
        if mode == "list":
            for path, start, length, is_dir in entries:
                print(f"{'D' if is_dir else 'F'} {length:>11} {path}")
            return
        dest = sys.argv[3]
        for path, start, length, is_dir in entries:
            target = os.path.join(dest, path.lstrip("/"))
            if is_dir:
                os.makedirs(target, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            f.seek(base + start * SECTOR)
            with open(target, "wb") as o:
                remaining = length
                while remaining:
                    chunk = f.read(min(remaining, 1 << 22))
                    o.write(chunk)
                    remaining -= len(chunk)


main()
