import subprocess
from pathlib import Path

import pytest

from tools import upstream
from tools.upstream import COMMIT, require_reference

ROOT = Path(__file__).resolve().parents[1]
OLD_SKELETON = ("src", "config", "CMakeLists.txt", "tools/analyze.py", "tools/lift.py", "tools/project.py", "sdk/tools/disasm")
IMPORTED_FILES = (
    "sdk/tools/recomp/main.cpp",
    "sdk/tools/symbols/main.cpp",
    "sdk/runtime/xdk/d3d8.cpp",
    "sdk/harness/build.sh",
    "switch/deko.cpp",
    "switch/input.cpp",
)


def git(*args, cwd=ROOT):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def make_clone(path):
    git("init", "-q", cwd=path)
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "Other", cwd=path)


def test_old_skeleton_is_gone():
    assert [path for path in OLD_SKELETON if (ROOT / path).exists()] == []


def test_sdk_is_xbe_recomp():
    assert (ROOT / "sdk/SDK_VERSION").read_text().strip() == "0.1.0"
    assert [path for path in IMPORTED_FILES if not (ROOT / path).is_file()] == []


def test_foreign_game_layer_is_not_imported():
    tracked = git("ls-files").stdout
    assert "shadow" not in (ROOT / "game/src/game/hooks.cpp").read_text().lower()
    assert not (ROOT / "pc").exists()
    assert "docs/sheroes-nx" not in tracked
    assert "docs/brextreme" not in tracked
    assert "switch/icon.jpg" not in tracked


def test_upstream_is_recorded():
    text = (ROOT / "docs/upstream.md").read_text()
    assert COMMIT in text
    assert "GPL-3" in text
    assert "MIT" in text


def test_reference_check_names_both_commits(tmp_path, monkeypatch):
    make_clone(tmp_path)
    monkeypatch.setattr(upstream, "REFERENCE", tmp_path)
    actual = git("rev-parse", "HEAD", cwd=tmp_path).stdout.strip()
    with pytest.raises(SystemExit) as error:
        require_reference()
    assert COMMIT in str(error.value)
    assert actual in str(error.value)


def test_missing_reference_gives_clone_command(tmp_path, monkeypatch):
    monkeypatch.setattr(upstream, "REFERENCE", tmp_path / "absent")
    with pytest.raises(SystemExit) as error:
        require_reference()
    assert "git clone" in str(error.value)
