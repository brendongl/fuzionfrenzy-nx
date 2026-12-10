def test_sections_and_reads(image):
    assert image.section_of(0x000F9CB7) == ".text"
    assert image.section_of(0x0018FB60) == "D3D"
    assert image.section_of(0x7FFFFFFF) is None
    assert image.read(0x0018FB60, 3) == bytes.fromhex("83ec08")


def test_disassemble_decodes_the_set_texture_prologue(image):
    first = image.disassemble(0x0018FB60, 4)
    assert [instruction.mnemonic for instruction in first] == ["sub", "push", "push", "mov"]
    assert first[3].operands[1].mem.disp == 0x19EA08


def test_uninitialised_tail_of_a_section_reads_as_zeros(image):
    assert image.read(0x0019E568, 4) == bytes(4)
