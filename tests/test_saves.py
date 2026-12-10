import pytest

from tools.frames import difference, frame_at
from tools.pipeline import ROOT
from tools.run import RUN_DIR, played_to, run_game

SAVE_SCRIPT = ROOT / "tools" / "scripts" / "save.pad"
SETTINGS_SCRIPT = ROOT / "tools" / "scripts" / "sound_settings.pad"
SAVE_SECONDS = 120
SETTINGS_END = 4400
SAVE_END = 6100
SETTINGS_FRAME = 3900
SAVE_FILE = "tmnt.xsv"


def settings_frame(keep_hdd):
    played_to(run_game(SAVE_SECONDS, {"REF": "100"}, SETTINGS_SCRIPT, keep_hdd=keep_hdd, until_frame=SETTINGS_END), SETTINGS_END)
    return frame_at(SETTINGS_FRAME)


@pytest.mark.run
def test_a_save_is_written_and_read_back(headless):
    fresh = settings_frame(False)
    played_to(run_game(SAVE_SECONDS, {"REF": "100"}, SAVE_SCRIPT, until_frame=SAVE_END), SAVE_END)
    saved = [path for path in (RUN_DIR / "hdd").rglob(SAVE_FILE) if path.stat().st_size]
    assert saved != []
    written = saved[0].read_bytes()
    resumed = settings_frame(True)
    assert difference(fresh, resumed) > 0.05
    assert saved[0].read_bytes() == written
    assert difference(fresh, settings_frame(False)) < 0.02
