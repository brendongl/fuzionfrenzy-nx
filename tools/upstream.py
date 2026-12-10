import shutil
import subprocess
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path(os.environ.get("SHADOW_NX_REF", Path.home() / "work" / "fuzionfrenzy-nx-data" / "ref" / "Shadow-nx"))
REPOSITORY = "https://github.com/FurryLilManChild/Shadow-nx"
COMMIT = "d22e70161e104b62d7399b5060bfeb93a515b921"
THIRD_PARTY = ROOT / "third_party"


def require_reference() -> None:
    if not (REFERENCE / ".git").exists():
        raise SystemExit(f"Reference clone not found: {REFERENCE} (git clone {REPOSITORY} and check out {COMMIT})")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REFERENCE, capture_output=True, text=True, check=True
    ).stdout.strip()
    if head != COMMIT:
        raise SystemExit(f"Reference clone {REFERENCE} is at {head}, expected {COMMIT}")


def fetch_third_party() -> None:
    if THIRD_PARTY.exists():
        return
    shutil.copytree(REFERENCE / "third_party", THIRD_PARTY, symlinks=True)


if __name__ == "__main__":
    require_reference()
    fetch_third_party()
