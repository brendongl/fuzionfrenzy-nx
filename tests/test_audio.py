import wave
from array import array

import pytest

from tools.audio import loudness
from tools.run import RUN_DIR, run_game


def write_wav(path, samples):
    with wave.open(str(path), "wb") as sound:
        sound.setnchannels(2)
        sound.setsampwidth(2)
        sound.setframerate(48000)
        sound.writeframes(array("h", samples).tobytes())
    return path


def test_loudness_of_silence_is_zero(tmp_path):
    assert loudness(write_wav(tmp_path / "s.wav", [0] * 96000)) == [0.0]


def test_loudness_of_a_full_scale_square_wave_is_one(tmp_path):
    assert loudness(write_wav(tmp_path / "q.wav", [32767, -32767] * 48000)) == [pytest.approx(1.0, abs=0.001)]


def test_loudness_is_counted_per_window(tmp_path):
    assert loudness(write_wav(tmp_path / "h.wav", [0] * 96000 + [32767] * 96000), 1.0) == [0.0, pytest.approx(1.0, abs=0.001)]


@pytest.mark.run
def test_the_intro_has_sound(headless):
    run_game(40, {"AUDIO": "sound.wav"})
    levels = loudness(RUN_DIR / "sound.wav")
    assert len(levels) >= 30
    assert len({round(level, 3) for level in levels}) >= 10
    assert max(levels) > 0.02
