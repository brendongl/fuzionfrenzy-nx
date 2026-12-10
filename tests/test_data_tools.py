import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game" / "assets"
TOOLS = ROOT / "tools" / "data"


def run_tool(script, *args):
    if not (GAME / "default.xbe").is_file():
        pytest.skip("game files are not available")
    return subprocess.run(
        [sys.executable, "-I", str(TOOLS / script), *map(str, args)],
        capture_output=True,
        text=True,
        check=True,
    )


def test_xbe_header_matches_project():
    result = run_tool("xbe.py", GAME / "default.xbe")
    for line in (
        "title id    0x4B4E001B",
        "region      0x00000004",
        "version     2",
        "entry       0x000F9CB7",
        "D3D8      1.0.5788",
    ):
        assert line in result.stdout
    assert "DeprecationWarning" not in result.stderr


def test_language_archive_has_text_and_font():
    result = run_tool("afs.py", GAME / "TMNTE.DAT", "list")
    rows = result.stdout.splitlines()
    names = {row.split()[-1] for row in rows}
    assert len(rows) == 208
    assert {"text.bin", "font.met"} <= names
