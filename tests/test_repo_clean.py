import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PREFIXES = ("game/assets/", "game/generated/", "third_party/", "build/", "out/", "logs/")
FORBIDDEN_SUFFIXES = (".xbe", ".iso", ".dat", ".afs", ".sfd", ".adx", ".log")
SIZE_LIMIT = 5 * 1024 * 1024
GAME_MAGICS = (b"XBEH", b"AFS\x00")
MUST_BE_IGNORED = (
    "game/assets",
    "game/generated/game/x86_recomp.0.cpp",
    "third_party/zydis/README.md",
    "build/tools/xbe_recomp",
    "out/logs/recomp.txt",
    "xbox_kernel.log",
    "tools/switch/credentials.env",
)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def test_no_game_or_generated_files_tracked():
    tracked = git("ls-files").stdout.splitlines()
    offenders = [
        path
        for path in tracked
        if path == "game/assets" or path.startswith(FORBIDDEN_PREFIXES) or path.lower().endswith(FORBIDDEN_SUFFIXES)
    ]
    assert offenders == []


def test_no_large_files_tracked():
    tracked = git("ls-files").stdout.splitlines()
    large = [
        path
        for path in tracked
        if (ROOT / path).is_file() and (ROOT / path).stat().st_size > SIZE_LIMIT
    ]
    assert large == []


def test_no_tracked_file_starts_like_a_game_file():
    tracked = git("ls-files").stdout.splitlines()
    files = [ROOT / path for path in tracked if (ROOT / path).is_file() and not (ROOT / path).is_symlink()]
    assert [str(path) for path in files if path.open("rb").read(4) in GAME_MAGICS] == []


def test_game_pictures_are_not_tracked():
    assert git("ls-files", "*_data.h").stdout == ""


@pytest.mark.parametrize("path", MUST_BE_IGNORED)
def test_output_locations_are_ignored(path):
    assert git("check-ignore", "-q", "--no-index", path).returncode == 0
