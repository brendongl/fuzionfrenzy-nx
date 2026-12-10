import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(environment=None):
    return subprocess.run(
        ["bash", "tools/build_tools.sh"], cwd=ROOT, capture_output=True, text=True, env={**os.environ, **(environment or {})}
    )


def usage(tool):
    return subprocess.run([ROOT / "build" / "tools" / tool], capture_output=True, text=True).stderr


def test_tools_build_and_print_usage(tools_built):
    assert "usage: xbe_symbols" in usage("xbe_symbols")
    assert "usage: xbe_recomp" in usage("xbe_recomp")


def test_build_without_third_party_says_what_to_run(tmp_path):
    result = build({"THIRD_PARTY": str(tmp_path)})
    assert result.returncode == 1
    assert "tools/upstream.py" in result.stderr
