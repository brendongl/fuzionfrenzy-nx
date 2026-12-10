import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tools.pipeline import CONFIG

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "out" / "game.candidate.toml"
SIGNATURES = ROOT / "sdk" / "xdk" / "5788" / "signatures.toml"


@pytest.fixture
def candidate(tools_built):
    result = subprocess.run([sys.executable, "tools/symbols.py"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    yield tomllib.loads(CANDIDATE.read_text())
    CANDIDATE.unlink()


def test_signed_set_finds_every_named_function_at_the_same_address(candidate):
    config = tomllib.loads(CONFIG.read_text())
    assert {n: a for n, a in config["symbols"].items() if candidate["symbols"].get(n) != a} == {}
    assert {n: a for n, a in config["data"].items() if candidate["data"].get(n) != a} == {}


def test_signatures_are_ours():
    assert SIGNATURES.read_bytes() != (ROOT / "sdk/xdk/5659/signatures.toml").read_bytes()


def test_manual_entries_survive(candidate):
    before = CONFIG.read_text()
    subprocess.run([sys.executable, "tools/symbols.py"], cwd=ROOT, capture_output=True, text=True, check=True)
    assert CONFIG.read_text() == before
