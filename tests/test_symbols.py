import hashlib
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tools.pipeline import CONFIG, XBE_SHA1, verify_xbe

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "out" / "game.candidate.toml"


def test_config_describes_our_game():
    config = tomllib.loads(CONFIG.read_text())
    assert config["xbe"]["title"] == 0x4B4E001B
    assert config["xbe"]["entry"] == 0xF9CB7
    assert config["xbe"]["xdk"] == 5788
    assert config["xbe"]["path"] == "assets/default.xbe"
    assert config["xbe"]["out"] == "generated/game"
    assert config["symbols"]["D3DDevice_Swap"] == 0x18E9B0
    assert sum(1 for address in config["symbols"].values() if address) >= 119


def test_rerun_keeps_manual_edits(tools_built):
    before = CONFIG.read_text()
    result = subprocess.run([sys.executable, "tools/symbols.py"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "candidate written to out/game.candidate.toml" in result.stdout
    assert CONFIG.read_text() == before
    assert CANDIDATE.is_file()
    CANDIDATE.unlink()


def test_wrong_xbe_is_refused(tmp_path):
    fake = tmp_path / "default.xbe"
    fake.write_bytes(b"XBEH" + bytes(4096))
    with pytest.raises(SystemExit) as error:
        verify_xbe(fake)
    assert XBE_SHA1 in str(error.value)
    assert hashlib.sha1(fake.read_bytes()).hexdigest() in str(error.value)


def test_missing_xbe_names_the_symlink(tmp_path):
    with pytest.raises(SystemExit) as error:
        verify_xbe(tmp_path / "default.xbe")
    assert "game/assets" in str(error.value)

