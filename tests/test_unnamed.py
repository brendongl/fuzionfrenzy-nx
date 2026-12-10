from tools.pipeline import CONFIG
from tools.xdk.unnamed import LIBRARY_SECTIONS, find_unnamed


def test_baseline_unnamed_functions(generated, image):
    found = find_unnamed(generated, CONFIG, image)
    by_address = {item.address: item for item in found}
    assert by_address[0x0018DDF0].section == "D3D"
    assert by_address[0x0018DDF0].ret_bytes == 4
    assert len(by_address[0x0018DDF0].callers) == 12
    assert all(item.section in LIBRARY_SECTIONS for item in found)


def test_functions_reached_only_by_pointer_are_reported(generated, image):
    found = {item.address: item for item in find_unnamed(generated, CONFIG, image)}
    assert found[0x001C6B88].callers == [0x0018D964]
    assert found[0x001CCE18].section == "XPP"
    assert found[0x001AB880].section == "D3DX"
