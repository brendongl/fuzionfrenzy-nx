import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tools.pipeline import CONFIG
from tools.xdk.library import (
    HARDWARE_ROW,
    STATUS_TABLE,
    data_referenced,
    hand_named_without_comment,
    read_status_table,
    touches_hardware,
    uses_hardware,
    with_labels,
)
from tools.xdk.unnamed import LIBRARY_SECTIONS, find_unnamed, named_addresses, read_functions, read_listing, ret_bytes

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "out" / "game.candidate.toml"
REFERENCE_SIGNATURES = ROOT / "sdk" / "xdk" / "5659" / "signatures.toml"


@pytest.fixture(scope="module")
def functions(generated):
    return with_labels(read_functions(generated), read_listing(generated), list(read_status_table()))


@pytest.fixture
def candidate_symbols(tools_built):
    result = subprocess.run([sys.executable, "tools/symbols.py"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    symbols = tomllib.loads(CANDIDATE.read_text())["symbols"]
    CANDIDATE.unlink()
    return symbols


def unclassified(generated, image, sections):
    table = read_status_table()
    unnamed = [item for item in find_unnamed(generated, CONFIG, image) if item.section in sections]
    return [hex(item.address) for item in unnamed if table.get(item.address) not in ("original", "needs-hle")]


def test_every_unnamed_d3d_function_is_classified(generated, image):
    assert unclassified(generated, image, ("D3D",)) == []


def test_every_unnamed_library_function_is_classified(generated, image):
    assert unclassified(generated, image, LIBRARY_SECTIONS) == []


def test_input_functions_are_named():
    symbols = tomllib.loads(CONFIG.read_text())["symbols"]
    names = ("XInitDevices", "XInputOpen", "XInputClose", "XInputGetState", "XInputSetState", "XInputGetCapabilities")
    assert [name for name in names if not symbols[name]] == []


def test_original_functions_do_not_touch_hardware(functions):
    named = named_addresses(CONFIG)
    table = read_status_table()
    assert [hex(a) for a, status in table.items() if status == "original" and touches_hardware(functions, named, a)] == []


def test_every_original_address_has_instructions_to_check(functions):
    table = read_status_table()
    assert [hex(a) for a, status in table.items() if status == "original" and not functions.get(a)] == []


def test_table_functions_reached_through_data_that_touch_hardware_are_listed(functions, image):
    named = named_addresses(CONFIG)
    listed = {int(address, 16) for address in HARDWARE_ROW.findall(STATUS_TABLE.read_text())}
    assert {a for a in data_referenced(functions, named, image) if touches_hardware(functions, named, a)} == listed


def test_hardware_check_sees_register_access_and_port_io():
    assert uses_hardware(["mov eax, [0xFD400100]"])
    assert uses_hardware(["out dx, al"])
    assert uses_hardware(["mov [eax+0xFD003200], ecx"])
    assert not uses_hardware(["mov eax, [esi+0x1C]", "push 0xFD", "call 0x00191C10", "push 0xFEEEFEEE"])


def test_hardware_check_follows_unnamed_callees_only():
    functions = {1: ["call 0x00000002"], 2: ["mov eax, [0xFE820000]"], 3: ["call 0x00000004"], 4: ["mov [0xFD003200], eax"]}
    assert touches_hardware(functions, set(), 1)
    assert not touches_hardware(functions, {4}, 3)


def test_hand_named_functions_carry_evidence(candidate_symbols):
    assert hand_named_without_comment(CONFIG.read_text(), candidate_symbols) == []


def test_named_functions_pop_the_declared_argument_bytes(functions):
    signatures = tomllib.loads(REFERENCE_SIGNATURES.read_text())["symbols"]
    symbols = tomllib.loads(CONFIG.read_text())["symbols"]
    mismatched = [
        name
        for name, address in symbols.items()
        if address and "ret" in signatures.get(name, {}) and ret_bytes(functions.get(address, [])) != signatures[name]["ret"]
    ]
    assert mismatched == []
