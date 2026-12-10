import collections
import struct
import sys


def entries(data):
    count = struct.unpack_from("<I", data, 4)[0]
    table = [struct.unpack_from("<II", data, 8 + i * 8) for i in range(count)]
    first = min(off for off, size in table if size)
    names = [None] * count
    name_off, name_size = struct.unpack_from("<II", data, 8 + count * 8)
    if not (name_off and name_size == count * 48):
        for probe in range(8 + count * 8, first - 8, 4):
            o, s = struct.unpack_from("<II", data, probe)
            if s == count * 48 and o + s <= len(data):
                name_off, name_size = o, s
                break
    if name_off and name_size == count * 48 and name_off + name_size <= len(data):
        for i in range(count):
            names[i] = data[name_off + i * 48: name_off + i * 48 + 32].split(b"\0")[0].decode("latin-1")
    return table, names


def magic(blob):
    head = blob[:4]
    if all(32 <= b < 127 for b in head):
        return head.decode()
    return head.hex()


def main():
    path, mode = sys.argv[1], sys.argv[2]
    data = open(path, "rb").read()
    table, names = entries(data)
    if mode == "summary":
        kinds = collections.Counter()
        sizes = collections.Counter()
        for (off, size), name in zip(table, names):
            ext = name.rsplit(".", 1)[-1].lower() if name and "." in name else magic(data[off:off + 4])
            kinds[ext] += 1
            sizes[ext] += size
        print(f"{path}: {len(table)} entries, names {'yes' if names[0] else 'no'}")
        for k, n in kinds.most_common():
            print(f"  {k:<12} {n:>5}  {sizes[k] / 1048576:8.1f} MB")
        return
    for i, ((off, size), name) in enumerate(zip(table, names)):
        print(f"{i:4} 0x{off:08X} {size:>10} {magic(data[off:off + 4]):<10} {name or ''}")


if __name__ == "__main__":
    main()
