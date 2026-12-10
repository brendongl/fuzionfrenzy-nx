import os
import subprocess
import tomllib
from pathlib import Path

from tools.pipeline import CONFIG, GENERATED
from tools.prompts.build import HEADER, SIDEWAYS_HEADER
from tools.recomp import stale

ROOT = Path(__file__).resolve().parents[1]
KNOWN_ENTRIES = (0x000F9CB7, 0x000F9C43, 0x00184FF0, 0x001CCE18, 0x00124C60)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def test_every_partition_is_written(generated):
    partitions = tomllib.loads(CONFIG.read_text())["xbe"]["partitions"]
    assert [i for i in range(partitions) if not (generated / f"x86_recomp.{i}.cpp").is_file()] == []
    assert (generated / "x86_recomp_shared.h").is_file()
    assert (generated / "image_symbols.h").is_file()


def test_known_entry_points_are_functions(generated):
    mapping = (generated / "x86_func_mapping.cpp").read_text().upper()
    assert [hex(address) for address in KNOWN_ENTRIES if f"{address:08X}" not in mapping] == []


def test_function_count_is_plausible(generated):
    assert (generated / "x86_func_mapping.cpp").read_text().count("sub_") >= 10000


def test_generated_code_is_not_tracked(generated):
    assert git("ls-files", "game/generated").stdout == ""
    assert git("status", "--porcelain", "game/generated").stdout == ""


def test_prompt_tables_are_generated_next_to_the_code():
    assert HEADER.parent == GENERATED
    assert SIDEWAYS_HEADER.parent == GENERATED


def test_tables_are_stale_without_output(tmp_path):
    source = tmp_path / "draw.py"
    source.write_text("")
    assert stale([tmp_path / "prompts_data.h"], [source])


def test_tables_are_stale_after_a_newer_input(tmp_path):
    output = tmp_path / "prompts_data.h"
    source = tmp_path / "draw.py"
    output.write_text("")
    source.write_text("")
    os.utime(output, (1, 1))
    assert stale([output], [source])


def test_tables_are_fresh_when_newer_than_every_input(tmp_path):
    output = tmp_path / "prompts_data.h"
    source = tmp_path / "draw.py"
    output.write_text("")
    source.write_text("")
    os.utime(source, (1, 1))
    assert not stale([output], [source])
