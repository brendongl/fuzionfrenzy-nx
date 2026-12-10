import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.pipeline import GAME, ROOT

RUN_DIR = ROOT / "out" / "run"
HEADLESS = ROOT / "build" / "mac" / "tmnt_headless"
HDD = "hdd"
POLL = 0.5
FRAME = re.compile(r"renderer: frame (\d+)")
ERROR = re.compile(r"^\[[^\]]*\] error: (.*)$", re.M)


@dataclass
class RunResult:
    returncode: int | None
    frames: int
    log: str
    stop: str | None


def frames_in(log: str) -> int:
    found = FRAME.findall(log)
    return int(found[-1]) if found else 0


def stop_reason(returncode: int | None, log: str) -> str | None:
    if returncode is None:
        return None
    found = ERROR.search(log)
    return found.group(1) if found else f"exit code {returncode}"


def snapshot(folder: Path) -> dict[str, tuple[int, int]]:
    root = folder.resolve()
    return {str(path.relative_to(root)): (path.stat().st_size, path.stat().st_mtime_ns) for path in sorted(root.rglob("*"))}


def changed(before: dict[str, tuple[int, int]], after: dict[str, tuple[int, int]]) -> list[str]:
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))


def read_log() -> str:
    return "".join(path.read_text(errors="replace") for path in sorted((RUN_DIR / "logs").glob("*.log")))


def stop(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def reached(until_frame: int | None) -> bool:
    return until_frame is not None and frames_in(read_log()) >= until_frame


def finish(process: subprocess.Popen, seconds: float, until_frame: int | None = None) -> int | None:
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline and not reached(until_frame):
            try:
                return process.wait(timeout=POLL)
            except subprocess.TimeoutExpired:
                continue
        return None
    finally:
        if process.poll() is None:
            stop(process)


def clean(folder: Path, keep_hdd: bool) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for entry in folder.iterdir():
        if keep_hdd and entry.name == HDD:
            continue
        if entry.is_dir():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def script_env(script: Path | None) -> dict[str, str]:
    return {"SCRIPT": str(script.resolve())} if script else {}


def run_game(seconds: float, env: dict[str, str] | None = None, script: Path | None = None, keep_hdd: bool = False, until_frame: int | None = None) -> RunResult:
    if not HEADLESS.is_file():
        raise SystemExit(f"{HEADLESS} is missing: run bash tools/mac/build.sh")
    clean(RUN_DIR, keep_hdd)
    assets = snapshot(GAME / "assets")
    with open(RUN_DIR / "run.out", "wb") as output:
        process = subprocess.Popen(
            [str(HEADLESS), str(GAME / "assets")], cwd=RUN_DIR, stdout=output, stderr=subprocess.STDOUT, env={**os.environ, **(env or {}), **script_env(script)}
        )
        returncode = finish(process, seconds, until_frame)
    touched = changed(assets, snapshot(GAME / "assets"))
    if touched:
        raise SystemExit(f"the run changed the game files: {touched}")
    log = read_log()
    return RunResult(returncode, frames_in(log), log, stop_reason(returncode, log))


def played_to(result: RunResult, frame: int) -> RunResult:
    if result.stop:
        raise SystemExit(f"the run stopped at frame {result.frames}: {result.stop}")
    if result.frames < frame:
        raise SystemExit(f"the run reached frame {result.frames} of {frame}: give it more seconds")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--ref", type=int)
    parser.add_argument("--script", type=Path)
    arguments = parser.parse_args()
    env = {}
    if arguments.ref:
        env["REF"] = str(arguments.ref)
    result = run_game(arguments.seconds, env, arguments.script)
    print(f"exit: {result.returncode}  frames: {result.frames}  stop: {result.stop}")
    print("\n".join(result.log.splitlines()[-20:]))


if __name__ == "__main__":
    main()
