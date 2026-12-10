import datetime
import struct
import sys

ENTRY_RETAIL = 0xA8FC57AB
ENTRY_DEBUG = 0x94859D4B
THUNK_RETAIL = 0x5B6D40B6


def cstr(data, off):
    end = data.index(b"\0", off)
    return data[off:end].decode("latin-1")


def wstr(data, off, count):
    return data[off:off + count * 2].decode("utf-16-le").split("\0")[0]


def main():
    data = open(sys.argv[1], "rb").read()
    base = struct.unpack_from("<I", data, 0x104)[0]

    def at(addr):
        return addr - base

    cert = at(struct.unpack_from("<I", data, 0x118)[0])
    nsec, sec_addr = struct.unpack_from("<II", data, 0x11C)
    entry = struct.unpack_from("<I", data, 0x128)[0] ^ ENTRY_RETAIL
    timestamp = struct.unpack_from("<I", data, 0x114)[0]
    dbg_path = cstr(data, at(struct.unpack_from("<I", data, 0x14C)[0]))
    nlib, lib_addr = struct.unpack_from("<II", data, 0x160)
    tls = struct.unpack_from("<I", data, 0x12C)[0]
    heap_reserve, heap_commit = struct.unpack_from("<II", data, 0x134)
    stack_commit = struct.unpack_from("<I", data, 0x130)[0]

    title_id, = struct.unpack_from("<I", data, cert + 8)
    title = wstr(data, cert + 0xC, 40)
    media, region, ratings, disk, version = struct.unpack_from("<IIIII", data, cert + 0x9C)

    print(f"base        0x{base:08X}")
    print(f"built       {datetime.datetime.fromtimestamp(timestamp, datetime.UTC):%Y-%m-%d %H:%M:%S} UTC")
    print(f"entry       0x{entry:08X}")
    print(f"tls         0x{tls:08X}")
    print(f"stack       0x{stack_commit:X}  heap reserve 0x{heap_reserve:X} commit 0x{heap_commit:X}")
    print(f"debug path  {dbg_path}")
    print(f"title id    0x{title_id:08X} ({chr(title_id >> 24)}{chr((title_id >> 16) & 0xFF)}-{title_id & 0xFFFF:03d})")
    print(f"title       {title}")
    print(f"media       0x{media:08X}")
    print(f"region      0x{region:08X}")
    print(f"ratings     0x{ratings:08X}")
    print(f"disk        {disk}")
    print(f"version     {version}")
    print("libraries:")
    for i in range(nlib):
        off = at(lib_addr) + i * 16
        name = data[off:off + 8].split(b"\0")[0].decode()
        major, minor, build, flags = struct.unpack_from("<HHHH", data, off + 8)
        print(f"  {name:<9} {major}.{minor}.{build}  flags 0x{flags:04X}")
    print("sections:")
    for i in range(nsec):
        off = at(sec_addr) + i * 56
        flags, vaddr, vsize, raddr, rsize, name_addr = struct.unpack_from("<IIIIII", data, off)
        name = cstr(data, at(name_addr))
        print(f"  {name:<10} va 0x{vaddr:08X} vsize 0x{vsize:07X} raw 0x{raddr:07X} rsize 0x{rsize:07X} flags 0x{flags:02X}")


main()
