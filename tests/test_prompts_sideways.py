import subprocess
from collections import Counter

import pytest

from tools.prompts.build import SIDEWAYS_HEADER, guest_indices, histogram_key, picture, render_sideways, runs, sideways_entries, unpack
from tools.prompts.draw import DIAMOND, redraw
from tools.prompts.layout import art_points, moves, sideways_moves, stored
from tools.prompts.textures import TARGETS, load

pytestmark = pytest.mark.game


@pytest.fixture(scope="module")
def entries():
    return sideways_entries()


def test_every_sideways_key_is_our_letters_texture(entries):
    keys = {(target.width, target.height, histogram_key(guest_indices(target))) for target in TARGETS}
    assert all((entry.width, entry.height, entry.key) in keys for entry in entries)


def test_sideways_indices_stay_inside_the_palette(entries):
    for entry in entries:
        assert len(entry.indices) == entry.width * entry.height
        assert max(entry.indices) < len(entry.palette) // 4


def test_one_picture_per_key_and_side(entries):
    seen = Counter((entry.width, entry.height, entry.key, side) for entry in entries for side in (1, 2) if entry.sides & side)
    assert max(seen.values()) == 1


def test_both_sides_cover_every_redrawn_target(entries):
    for target in TARGETS:
        if all(redraw(target, load(target), side).tobytes() == load(target).tobytes() for side in (1, 2)):
            continue
        key = histogram_key(guest_indices(target))
        sides = 0
        for entry in entries:
            if (entry.width, entry.height, entry.key) == (target.width, target.height, key):
                sides |= entry.sides
        assert sides == 3, target


def test_sideways_header_matches_the_tool(entries):
    assert SIDEWAYS_HEADER.read_text() == render_sideways(entries)


def test_sideways_moves_stay_on_the_screen():
    for side in (1, 2):
        for move in sideways_moves(side):
            x, y, width, height = move.now
            assert -256 < x < 256 and -256 < y < 256 and 0 < width <= 32 and 0 < height <= 32


def test_sideways_moves_start_from_what_the_game_holds():
    for side in (1, 2):
        assert [stored(move) for move in sideways_moves(side)] == [move.was for move in sideways_moves(side)]
        assert [move.address for move in sideways_moves(side)] == [move.address for move in moves()]


def test_sideways_console_picture_is_in_the_table(entries):
    console = next(target for target in TARGETS if target.entry == "oppad_xbox.txd" and target.image == 18)
    key = histogram_key(guest_indices(console))
    sides = sorted(entry.sides for entry in entries if (entry.width, entry.height, entry.key) == (512, 512, key))
    assert sides == [1, 2]


def test_sideways_face_buttons_sit_where_a_switch_pad_has_them():
    assert DIAMOND == {"A": (1, 0), "B": (0, 1), "X": (0, -1), "Y": (-1, 0)}
    for side in (1, 2):
        points = art_points(side)
        assert points["A"][0] > points["B"][0] > points["Y"][0]
        assert points["B"][1] > points["A"][1] > points["X"][1]


def test_runs_unpack_to_the_picture(entries):
    for entry in entries:
        assert unpack(runs(entry.indices)) == entry.indices


def test_swap_turns_our_letters_into_the_sideways_picture(entries, headless, tmp_path):
    letter = next(target for target in TARGETS if target.entry == "oppad_xbox.txd" and target.image == 22)
    key = histogram_key(guest_indices(letter))
    entry = next(item for item in entries if (item.width, item.height, item.key) == (16, 16, key) and item.sides & 1)
    (tmp_path / "letters.bin").write_bytes(guest_indices(letter))
    (tmp_path / "expected.bin").write_bytes(bytes(channel for r, g, b, a in picture(entry).get_flattened_data() for channel in (b, g, r, a)))
    result = subprocess.run([str(headless.parent / "tmnt_sideways"), "letters.bin", "expected.bin"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"
