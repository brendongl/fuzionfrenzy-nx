import math
import wave
from array import array
from pathlib import Path

FULL_SCALE = 32767


def loudness(path: Path, window: float = 1.0) -> list[float]:
    with wave.open(str(path), "rb") as sound:
        size = int(sound.getframerate() * window) * sound.getnchannels()
        samples = array("h", sound.readframes(sound.getnframes()))
    return [rms(samples[start:start + size]) for start in range(0, len(samples) - size + 1, size)]


def rms(samples: array) -> float:
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / FULL_SCALE
