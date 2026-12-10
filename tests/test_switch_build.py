import subprocess

import pytest

from tools.pipeline import ROOT


@pytest.mark.switch
def test_switch_host_compiles():
    assert subprocess.run(["bash", "tools/switch/build.sh", "check"], cwd=ROOT).returncode == 0


@pytest.mark.switch
def test_nro_is_built_without_game_files():
    assert subprocess.run(["bash", "tools/switch/build.sh", "nro"], cwd=ROOT).returncode == 0
    data = (ROOT / "out" / "switch" / "tmnt.nro").read_bytes()
    assert data[0x10:0x14] == b"NRO0"
    assert b"XBEH" not in data
    assert b"AFS\0" not in data
