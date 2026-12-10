import pytest

from tools.frames import best_frame, colours, lit_share, load
from tools.run import RUN_DIR, run_game


@pytest.mark.run
def test_first_frame_shows_a_picture(headless):
    result = run_game(30, {"REF": "60"})
    frames = sorted((RUN_DIR / "cap").glob("ref_*.tga"))
    assert result.returncode is None, result.stop
    assert len(frames) >= 2
    assert len({load(frame).tobytes() for frame in frames}) >= 2
    best = load(best_frame(RUN_DIR / "cap"))
    assert lit_share(best) > 0.05
    assert colours(best) > 16
