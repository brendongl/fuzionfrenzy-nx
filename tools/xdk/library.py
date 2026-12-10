import re
import struct
from pathlib import Path

from tools.xdk.image import XbeImage
from tools.xdk.unnamed import LIBRARY_SECTIONS, call_targets

ROOT = Path(__file__).resolve().parents[2]
STATUS_TABLE = ROOT / "docs" / "xdk-5788.md"
ROW = re.compile(r"^\| `0x([0-9A-F]{8})` \| \w+ \| (named|original|needs-hle) \|")
HARDWARE_ROW = re.compile(r"^\| `0x([0-9A-F]{8})` \| \w+ \| (?:hardware|needs-hle) \|", re.M)
DATA_SECTIONS = (".rdata", ".data")
END = re.compile(r"^(?:ret|jmp)\b")
MMIO = re.compile(r"\[[^\]]*0xF[DE][0-9A-F]{6}\b[^\]]*\]")
PORT_IO = re.compile(r"^(?:in|out|insb|insd|outsb|outsd)\b")
SYMBOL = re.compile(r"^(\w+)\s*=\s*0x([0-9A-Fa-f]+)")
ENTRY = re.compile(r"^(0x[0-9A-Fa-f]+)\s*=")
COMMENT_ADDRESS = re.compile(r"0x[0-9A-Fa-f]{5,8}")


def read_status_table() -> dict[int, str]:
    rows = [ROW.match(line) for line in STATUS_TABLE.read_text().splitlines()]
    return {int(row.group(1), 16): row.group(2) for row in rows if row}


def uses_hardware(instructions: list[str]) -> bool:
    return any(MMIO.search(text) or PORT_IO.match(text) for text in instructions)


def label_body(listing: dict[int, str], address: int) -> list[str]:
    body = []
    for current in sorted(a for a in listing if a >= address):
        body.append(listing[current])
        if END.match(listing[current]):
            break
    return body


def with_labels(functions: dict[int, list[str]], listing: dict[int, str], addresses: list[int]) -> dict[int, list[str]]:
    labels = {a: label_body(listing, a) for a in addresses if a not in functions and a in listing}
    return {**functions, **labels}


def data_referenced(functions: dict[int, list[str]], named: set[int], image: XbeImage) -> set[int]:
    found = set()
    for section in image.sections:
        if section.name in DATA_SECTIONS:
            words = image.read(section.start, (section.end - section.start) & ~3)
            found.update(value for (value,) in struct.iter_unpack("<I", words) if value in functions)
    return {a for a in found if a not in named and image.section_of(a) in LIBRARY_SECTIONS}


def touches_hardware(functions: dict[int, list[str]], named: set[int], address: int) -> bool:
    pending, seen = [address], set()
    while pending:
        current = pending.pop()
        if current in seen or current in named or current not in functions:
            continue
        seen.add(current)
        if uses_hardware(functions[current]):
            return True
        pending.extend(call_targets(functions[current]))
    return False


def section_lines(config_text: str, section: str) -> list[str]:
    lines = config_text.splitlines()
    start = lines.index(f"[{section}]") + 1
    end = next(index for index in range(start, len(lines)) if lines[index].startswith("["))
    return lines[start:end]


def symbols_section(config_text: str) -> list[str]:
    return section_lines(config_text, "symbols")


def entries_without_comment(config_text: str, section: str) -> list[str]:
    missing, comment = [], ""
    for line in section_lines(config_text, section):
        entry = ENTRY.match(line)
        if entry and not COMMENT_ADDRESS.search(comment):
            missing.append(entry.group(1))
        comment = comment + line if line.startswith("#") else ""
    return missing


def hand_named_without_comment(config_text: str, found_by_signatures: dict[str, int]) -> list[str]:
    missing, previous = [], ""
    for line in symbols_section(config_text):
        symbol = SYMBOL.match(line)
        if symbol and int(symbol.group(2), 16) and found_by_signatures.get(symbol.group(1)) != int(symbol.group(2), 16):
            if not (previous.startswith("#") and COMMENT_ADDRESS.search(previous)):
                missing.append(symbol.group(1))
        previous = line
    return missing
