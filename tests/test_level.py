import pytest

from tools.frames import difference, frame_at, lit_share
from tools.pipeline import ROOT
from tools.run import played_to, run_game

LEVEL_SCRIPT = ROOT / "tools" / "scripts" / "level1.pad"
IDLE_SCRIPT = ROOT / "tools" / "scripts" / "level1_idle.pad"
LEVEL_SECONDS = 240
LEVEL_START = 13380
LEVEL_FRAMES = range(LEVEL_START + 60, LEVEL_START + 661, 120)
LEVEL_END = LEVEL_FRAMES[-1] + 240


def level_frames(result):
    played_to(result, LEVEL_END)
    return [frame_at(number) for number in LEVEL_FRAMES]


@pytest.mark.run
def test_player_moves_and_attacks_in_the_first_level(headless):
    idle = level_frames(run_game(LEVEL_SECONDS, {"REF": "120"}, IDLE_SCRIPT, until_frame=LEVEL_END))
    played = level_frames(run_game(LEVEL_SECONDS, {"REF": "120"}, LEVEL_SCRIPT, until_frame=LEVEL_END))
    assert max(difference(a, b) for a, b in zip(idle, played)) > 8
    assert all(lit_share(frame) > 0.2 for frame in played)
