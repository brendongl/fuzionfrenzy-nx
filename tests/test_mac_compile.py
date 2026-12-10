import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tools.pipeline import CONFIG

ROOT = Path(__file__).resolve().parents[1]


def check(environment=None):
    return subprocess.run(
        ["bash", "tools/mac/check.sh"], cwd=ROOT, capture_output=True, text=True, env={**os.environ, **(environment or {})}
    )


@pytest.mark.skipif(sys.platform != "darwin", reason="compiles for macOS on arm64")
def test_generated_code_compiles_for_arm64(generated):
    result = check()
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    files = tomllib.loads(CONFIG.read_text())["xbe"]["partitions"] + 1
    assert result.stdout.strip().splitlines()[-1] == f"generated code compiles: {files} files"
    objects = list((ROOT / "build" / "mac-check").rglob("*.o"))
    assert len(objects) == files
    assert "arm64" in subprocess.run(["file", str(objects[0])], capture_output=True, text=True).stdout


def test_check_without_generated_code_says_what_to_run(tmp_path):
    result = check({"GENERATED": str(tmp_path)})
    assert result.returncode == 1
    assert "tools/recomp.py" in result.stderr
