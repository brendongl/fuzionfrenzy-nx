import struct
from dataclasses import dataclass
from pathlib import Path

from capstone import CS_ARCH_X86, CS_MODE_32, Cs, CsInsn

BASE_OFFSET = 0x104
SECTIONS_OFFSET = 0x11C
SECTION_HEADER_SIZE = 56


@dataclass(frozen=True)
class Section:
    name: str
    start: int
    end: int
    raw: int
    raw_size: int


class XbeImage:
    def __init__(self, path: Path) -> None:
        self.data = path.read_bytes()
        self.base = struct.unpack_from("<I", self.data, BASE_OFFSET)[0]
        self.sections = self._read_sections()
        self.decoder = Cs(CS_ARCH_X86, CS_MODE_32)
        self.decoder.detail = True

    def _read_sections(self) -> list[Section]:
        count, headers = struct.unpack_from("<II", self.data, SECTIONS_OFFSET)
        return [self._read_section(headers - self.base + index * SECTION_HEADER_SIZE) for index in range(count)]

    def _read_section(self, offset: int) -> Section:
        _, start, size, raw, raw_size, name_address = struct.unpack_from("<IIIIII", self.data, offset)
        name_offset = name_address - self.base
        name = self.data[name_offset:self.data.index(b"\0", name_offset)].decode()
        return Section(name, start, start + size, raw, raw_size)

    def _section_at(self, address: int) -> Section | None:
        return next((section for section in self.sections if section.start <= address < section.end), None)

    def section_of(self, address: int) -> str | None:
        section = self._section_at(address)
        return section.name if section else None

    def read(self, address: int, size: int) -> bytes:
        section = self._section_at(address)
        position = address - section.start
        stored = self.data[section.raw + position:section.raw + min(position + size, section.raw_size)]
        return stored + bytes(size - len(stored))

    def disassemble(self, address: int, count: int) -> list[CsInsn]:
        return list(self.decoder.disasm(self.read(address, count * 15), address, count))
