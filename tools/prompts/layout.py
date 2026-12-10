import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.pipeline import GAME
from tools.prompts.draw import ART, CONSOLE_FRONT, CONSOLE_TOP, SIDEWAYS_ART, SIDEWAYS_BOX

TABLE = 0x202688
RDATA = (0x1D2FC0, 0x1C4000)
RECORD = 24
ACROSS = (0.996, -254.4)
DOWN = (-0.9725, 235.6)
ART_WIDTH = 1600
FRONT_HEIGHT = 700
TOP_HEIGHT = 370
PER_CM = ART_WIDTH / 25.2
TOP_AIM = 0.585
TOP_TILT = (0.951, 0.309)
CLUSTER = (10.315, 2.15)
STEP = 0.82
SHOULDER = (10.37, -0.1, 5.19)
TRIGGER = (10.415, 0.9, 5.2)
DOT = (10, 10)
BAR = (20, 6)
WORD = (32, 16)
UPRIGHT = (6, 16)
RENDER = (1600, 720)
BUTTONS = ("B", "A", "X", "Y", "bumper", "trigger", "SL", "SR")
SIZES = {"bumper": UPRIGHT, "SL": BAR}


@dataclass(frozen=True)
class Move:
    record: int
    was: tuple[int, int, int, int]
    now: tuple[int, int, int, int]

    @property
    def address(self) -> int:
        return TABLE + self.record * RECORD


def across(box: tuple[int, int, int, int], x: float) -> float:
    return box[0] + (ART_WIDTH / 2 + x * PER_CM) / ART_WIDTH * (box[2] - box[0])


def down(box: tuple[int, int, int, int], height: int, up: float) -> float:
    return box[1] + (height / 2 - up * PER_CM) / height * (box[3] - box[1])


def spot(x: float, y: float) -> tuple[int, int]:
    return round(ACROSS[0] * x + ACROSS[1]), round(DOWN[0] * y + DOWN[1])


def front(x: float, z: float) -> tuple[int, int]:
    return spot(across(CONSOLE_FRONT, x), down(CONSOLE_FRONT, FRONT_HEIGHT, z))


def top(x: float, y: float, z: float) -> tuple[int, int]:
    up = TOP_TILT[0] * y + TOP_TILT[1] * z - TOP_AIM
    return spot(across(CONSOLE_TOP, x), down(CONSOLE_TOP, TOP_HEIGHT, up))


def moves() -> list[Move]:
    x, z = CLUSTER
    return [
        Move(0, (156, 79, 16, 16), (*front(x, z - STEP), *DOT)),
        Move(1, (144, 65, 16, 16), (*front(x + STEP, z), *DOT)),
        Move(2, (132, 80, 16, 16), (*front(x, z + STEP), *DOT)),
        Move(3, (144, 94, 16, 16), (*front(x - STEP, z), *DOT)),
        Move(4, (146, -50, 8, 32), (*top(SHOULDER[0], *SHOULDER[1:]), *BAR)),
        Move(5, (157, 52, 16, 16), (*top(TRIGGER[0], *TRIGGER[1:]), *DOT)),
        Move(6, (54, -51, 8, 32), (*top(-SHOULDER[0], *SHOULDER[1:]), *BAR)),
        Move(7, (146, 40, 16, 16), (*top(-TRIGGER[0], *TRIGGER[1:]), *DOT)),
        Move(13, (0, 0, 16, 32), (0, 0, *WORD)),
        Move(15, (0, 0, 16, 32), (0, 0, *WORD)),
    ]


def art_points(side: int) -> dict[str, tuple[float, float]]:
    found = json.loads((ART / f"{SIDEWAYS_ART[side]}.json").read_text())
    keys = [tuple(point) for name, point in found.items() if name.startswith("key")]
    named = {name: tuple(point) for name, point in found.items() if not name.startswith("key")}
    named["A"] = max(keys, key=lambda point: point[0])
    named["B"] = max(keys, key=lambda point: point[1])
    named["X"] = min(keys, key=lambda point: point[1])
    named["Y"] = min(keys, key=lambda point: point[0])
    return named


def texture_point(x: float, y: float) -> tuple[int, int]:
    left, top, right, bottom = SIDEWAYS_BOX
    return spot(left + x / RENDER[0] * (right - left), top + y / RENDER[1] * (bottom - top))


def sideways_moves(side: int) -> list[Move]:
    points = art_points(side)
    found = [Move(move.record, move.was, (*texture_point(*points[button]), *SIZES.get(button, DOT))) for move, button in zip(moves(), BUTTONS)]
    return found + moves()[len(BUTTONS) :]


def stored(move: Move) -> tuple[int, ...]:
    data = (GAME / "assets" / "default.xbe").read_bytes()
    return struct.unpack_from("<4i", data, move.address - RDATA[0] + RDATA[1])
