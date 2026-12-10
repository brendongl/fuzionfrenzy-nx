import pytest

from tools.pipeline import CONFIG
from tools.run import run_game
from tools.xdk.library import entries_without_comment


@pytest.mark.run
def test_game_presents_frames(headless):
    result = run_game(20)
    assert result.returncode is None, result.stop
    assert result.frames >= 60


def test_extra_entry_points_carry_evidence():
    assert entries_without_comment(CONFIG.read_text(), "functions") == []


def test_entry_without_a_comment_is_reported():
    text = '[functions]\n# .text 0x00001000: reached through the pointer at 0x00002000\n0x00001000 = ""\n0x00003000 = ""\n\n[symbols]\n'
    assert entries_without_comment(text, "functions") == ["0x00003000"]
