from pathlib import Path

import tomllib

from tools.pipeline import CONFIG
from tools.xdk.evidence import Claim, operand_values, parse_claims, supports
from tools.xdk.unnamed import instruction_starts

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / "sdk" / "xdk" / "5788" / "layout.toml"
MINIPORT = 0x1C28
MINIPORT_EVIDENCE = 0x0018E039
MINIPORT_KEYS = ("CDevice_VBlankCallback", "CDevice_DisplayFlags", "CDevice_VBlankCount", "CDevice_Field", "CDevice_GammaPending")
STREAM_KEYS = ("Stream_Stride", "Stream_Buffer")


def bases(key):
    if key in MINIPORT_KEYS:
        return frozenset({0, -MINIPORT})
    if key in STREAM_KEYS:
        return frozenset({tomllib.loads(CONFIG.read_text())["data"]["D3D_Streams"]})
    return frozenset({0})


def claims(image):
    return parse_claims(LAYOUT.read_text(), image)


def test_every_layout_value_cites_an_instruction_that_uses_it(image):
    found = claims(image)
    assert len(found) >= 20
    assert [claim.key for claim in found if not claim.addresses] == []
    assert [claim.key for claim in found if not supports(image, claim, bases(claim.key))] == []


def test_miniport_offset_is_proven(image):
    assert MINIPORT in operand_values(image.disassemble(MINIPORT_EVIDENCE, 1)[0])


def test_layout_is_no_longer_a_copy_of_5659():
    text = LAYOUT.read_text()
    assert "Sonic Heroes" not in text
    assert "5345002B" not in text


def test_supports_rejects_an_address_that_does_not_use_the_value(image):
    assert not supports(image, Claim("CDevice_Textures", 0xF88, [0x0018FB60]))
    assert supports(image, Claim("CDevice_Textures", 0xF88, [0x0018FB70]))


def test_known_values(image):
    values = {claim.key: claim.value for claim in claims(image)}
    assert values["CDevice_Textures"] == 0xF88
    assert values["CDevice_Time"] == 0x2C
    assert values["CDevice_BackBuffer"] == 0x1A14


def test_zero_is_supported_only_by_a_memory_operand_without_displacement(image):
    assert not supports(image, Claim("XPP_Current", 0, [0x001CDB7A]))
    assert supports(image, Claim("XPP_Current", 0, [0x001CDB78]))


def test_cited_code_addresses_are_instruction_starts(image, generated):
    starts = instruction_starts(generated)
    data = set(tomllib.loads(CONFIG.read_text())["data"].values())
    cited = {address for claim in claims(image) for address in claim.addresses}
    assert sorted(hex(a) for a in cited if a not in starts and a not in data) == []
