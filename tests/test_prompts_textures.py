import hashlib

import pytest

from tools.prompts.textures import TARGETS, load, locate


@pytest.mark.game
def test_every_target_is_the_texture_we_looked_at():
    for target in TARGETS:
        image = load(target)
        assert image.size == (target.width, target.height)
        assert hashlib.sha1(image.tobytes()).hexdigest() == target.sha1


@pytest.mark.game
def test_targets_cover_the_screens_found():
    entries = {(target.archive, target.entry) for target in TARGETS}
    platform = {("TMNTE.DAT", f"{name}_xbox.txd") for name in ("menu", "oppad", "pause", "stage_sel", "option", "db_data")}
    assert entries == platform | {("TMNTE.DAT", "chrsel_sl.txd")}


@pytest.mark.game
def test_pixels_and_palette_follow_each_other():
    for target in TARGETS:
        pixels, size, palette = locate(target)
        assert size == target.width * target.height * target.depth // 8
        assert palette == pixels + size
