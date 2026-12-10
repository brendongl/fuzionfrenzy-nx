import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE0 = "7f8d220"


def test_headless_builds(headless):
    assert headless.is_file()
    assert "arm64" in subprocess.run(["file", str(headless)], capture_output=True, text=True).stdout


def test_headless_without_a_game_folder_prints_usage(headless, tmp_path):
    result = subprocess.run([str(headless)], cwd=tmp_path, capture_output=True, text=True, env={})
    assert result.returncode == 2
    assert "usage:" in result.stderr


def test_sdk_edits_are_listed():
    changed = subprocess.run(
        ["git", "diff", "--name-only", STAGE0, "--", "sdk/runtime", "sdk/harness", "switch"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.split()
    notes = (ROOT / "docs" / "upstream.md").read_text()
    assert [path for path in changed if path not in notes] == []


def test_neighbour_pages_survive_decommit(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_memory_pages")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_read_patches_overlay_whole_reads_only(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_read_patch")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_a_file_written_on_the_hard_disk_reads_back(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_save_file")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_texture_swap_replaces_only_known_textures(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_texture_swap")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_sideways_prompts_follow_player_one(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_sideways")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_confirming_the_grey_two_player_item_asks_for_a_pad(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_players")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"


def test_a_new_profile_saves_on_its_own(headless, tmp_path):
    result = subprocess.run([str(headless.parent / "tmnt_defaults")], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "ok"
