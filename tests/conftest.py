import subprocess
import sys
from pathlib import Path

import pytest

from tools.pipeline import GENERATED, XBE
from tools.xdk.image import XbeImage

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]


@pytest.fixture(scope="session")
def tools_built():
    run(["bash", "tools/build_tools.sh"])


@pytest.fixture(scope="session")
def generated(tools_built):
    run([sys.executable, "tools/recomp.py"])
    return GENERATED


@pytest.fixture(scope="session")
def headless(generated):
    if sys.platform != "darwin":
        pytest.skip("the test host builds on macOS only")
    run(["bash", "tools/mac/build.sh"])
    return ROOT / "build" / "mac" / "tmnt_headless"


@pytest.fixture(scope="session")
def image():
    return XbeImage(XBE)
