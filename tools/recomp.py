import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.pipeline import CONFIG, GAME, ROOT, XBE, XDK, run_tool, verify_xbe
from tools.prompts import build as prompts

PROMPT_INPUTS = ROOT / "tools" / "prompts"
ARCHIVE = GAME / "assets" / "TMNTE.DAT"


def stale(outputs: list[Path], inputs: list[Path]) -> bool:
    newest = max(path.stat().st_mtime for path in inputs)
    return any(not path.is_file() or path.stat().st_mtime < newest for path in outputs)


def prompt_inputs() -> list[Path]:
    return [ARCHIVE, *(path for path in PROMPT_INPUTS.rglob("*") if path.is_file() and "__pycache__" not in path.parts)]


def main() -> None:
    verify_xbe(XBE)
    if not CONFIG.is_file():
        raise SystemExit(f"{CONFIG} is missing: run .venv/bin/python tools/symbols.py")
    print(run_tool("xbe_recomp", [str(CONFIG.relative_to(GAME)), "--xdk", str(XDK)], "recomp"), end="")
    if stale([prompts.HEADER, prompts.SIDEWAYS_HEADER], prompt_inputs()):
        prompts.main()


if __name__ == "__main__":
    main()
