"""Writes game/generated from default.xbe and game/config/game.toml with xbe_recomp."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import CONFIG, GAME, XBE, XDK, run_tool, verify_xbe


def main() -> None:
    verify_xbe(XBE)
    if not CONFIG.is_file():
        raise SystemExit(f"{CONFIG} is missing")
    print(run_tool("xbe_recomp", [str(CONFIG.relative_to(GAME)), "--xdk", str(XDK)], "recomp"), end="")


if __name__ == "__main__":
    main()
