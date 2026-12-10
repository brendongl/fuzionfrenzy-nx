import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
XBE = GAME / "assets" / "default.xbe"
CONFIG = GAME / "config" / "game.toml"
GENERATED = GAME / "generated" / "game"
XDK = ROOT / "sdk" / "xdk"
TOOLS = ROOT / "build" / "tools"
LOGS = ROOT / "out" / "logs"
XBE_SHA1 = "282565341e71a65f29c947401b9ccef53ff48075"


def verify_xbe(xbe: Path) -> None:
    if not xbe.is_file():
        raise SystemExit(f"XBE not found: {xbe} (check the game/assets symlink)")
    digest = hashlib.sha1(xbe.read_bytes()).hexdigest()
    if digest != XBE_SHA1:
        raise SystemExit(f"XBE does not match the project: {xbe} has SHA-1 {digest}, expected {XBE_SHA1}")


def run_tool(name: str, args: list[str], log_name: str) -> str:
    tool = TOOLS / name
    if not tool.is_file():
        raise SystemExit(f"{tool} is missing: run bash tools/build_tools.sh")
    LOGS.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(tool), *args], cwd=GAME, capture_output=True, text=True)
    output = result.stdout + result.stderr
    (LOGS / f"{log_name}.txt").write_text(output)
    if result.returncode:
        raise SystemExit(f"{name} failed with code {result.returncode}:\n{output[-4000:]}")
    return output
