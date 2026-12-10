import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.pipeline import CONFIG, GAME, XBE, XDK, run_tool, verify_xbe

SIGNATURES = XDK / "5788" / "signatures.toml"


def main() -> None:
    verify_xbe(XBE)
    if not CONFIG.is_file():
        raise SystemExit(f"{CONFIG} is missing: run .venv/bin/python tools/symbols.py")
    print(run_tool("xbe_symbols", ["--sign", str(CONFIG.relative_to(GAME)), "--out", str(SIGNATURES)], "sign"), end="")


if __name__ == "__main__":
    main()
