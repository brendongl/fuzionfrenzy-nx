import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.pipeline import CONFIG, ROOT, XBE, XDK, run_tool, verify_xbe

CANDIDATE = ROOT / "out" / "game.candidate.toml"


def main() -> None:
    verify_xbe(XBE)
    target = CANDIDATE if CONFIG.exists() else CONFIG
    target.parent.mkdir(parents=True, exist_ok=True)
    output = run_tool("xbe_symbols", ["assets/default.xbe", str(XDK), "--out", str(target), "--name", "game"], "symbols")
    print(output, end="")
    if target == CANDIDATE:
        print("game/config/game.toml exists; candidate written to out/game.candidate.toml")


if __name__ == "__main__":
    main()
