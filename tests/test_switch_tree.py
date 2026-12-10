import re

from tools.pipeline import ROOT, XBE_SHA1

SWITCH = ROOT / "switch"


def host_sources() -> str:
    return "".join(path.read_text() for path in sorted(SWITCH.glob("*.cpp")))


def test_host_uses_our_folder_on_the_card():
    sources = host_sources()
    assert "sdmc:/switch/shadow" not in sources
    assert "sdmc:/switch/tmnt" in sources


def test_nacp_carries_our_name():
    cmake = (SWITCH / "CMakeLists.txt").read_text()
    assert 'NAME "TMNT (Xbox recomp)"' in cmake
    assert "Shadow the Hedgehog" not in cmake


def test_host_accepts_only_our_image():
    assert f'kSha1 = "{XBE_SHA1}"' in host_sources()


def test_device_hook_holds_the_ports_lock():
    hook = (ROOT / "game" / "src" / "game" / "hooks.cpp").read_text()
    assert "lock(xapi::PortsLock())" in hook


def test_log_rotation_keeps_our_log():
    assert '{"tmnt", "prof"}' in host_sources()


def test_no_guest_priority_leaves_the_allowed_range():
    threads = (ROOT / "sdk" / "runtime" / "kernel" / "threads.cpp").read_text()
    assert "0x3F" not in threads[threads.index("void ApplyPriority") :]


def test_buttons_follow_their_letters_by_default():
    assert "bool g_buttons_by_name = true;" in (SWITCH / "main.cpp").read_text()


def test_deploy_can_drop_the_saved_settings():
    deploy = (ROOT / "tools" / "switch" / "deploy.sh").read_text()
    assert 'reset-settings) ftp_curl -Q "DELE $SD_DIR/settings.toml" "$FTP_BASE/" > /dev/null ;;' in deploy


def test_menu_defaults_keep_the_letters():
    menu = (SWITCH / "menu.cpp").read_text()
    assert "std::memcpy(g_map, kByName, 8);\n    MapToSettings();" in menu[menu.index("void Defaults()") :]


def test_a_target_is_reused_only_with_its_own_pixel_size():
    deko = (SWITCH / "deko.cpp").read_text()
    assert "it->second.gw == gw && it->second.gh == gh && it->second.bits == bits" in deko


def test_markers_move_only_over_the_english_picture():
    prompts = (ROOT / "game" / "src" / "game" / "prompts.cpp").read_text()
    assert "if (!English()) return;" in prompts[prompts.index("void SetLayout(") :]


def test_a_saved_layout_by_position_is_not_read_as_ours():
    main = (SWITCH / "main.cpp").read_text()
    assert 't["buttons_by_letter"]' in main
    assert '"buttons_by_name"' not in main


def test_a_texture_left_at_a_freed_target_is_logged():
    deko = (SWITCH / "deko.cpp").read_text()
    assert 'LOG_FIRSTR(16, "deko3d: texture %08X' in deko


def sideways_map(name):
    source = (SWITCH / "input.cpp").read_text()
    body = source[source.index(f"constexpr u64 {name}[8] = {{") :]
    return re.findall(r"HidNpadButton_(\w+)", body[: body.index("};")])


def test_a_lone_joycon_reports_its_side():
    assert "p.sideways = right ? 2 : 1;" in (SWITCH / "input.cpp").read_text()


def test_sideways_shoulders_follow_the_actions():
    assert sideways_map("kLeft") == ["Down", "Left", "Right", "Up", "ZL", "LeftSR", "LeftSL", "L"]
    assert sideways_map("kRight") == ["X", "A", "Y", "B", "ZR", "RightSR", "RightSL", "R"]


def test_the_stand_holds_a_sideways_joycon():
    script = (ROOT / "sdk" / "harness" / "pad_script.cpp").read_text()
    assert 'b == "SW"' in script and 'b == "SWR"' in script


def test_controllers_screen_takes_a_player_count():
    source = (SWITCH / "input.cpp").read_text()
    assert "void ShowControllers(int min_players) {" in source
    assert "arg.hdr.player_count_min = min_players;" in source


def test_the_game_asks_for_a_second_player():
    hooks = (ROOT / "game" / "src" / "game" / "hooks.cpp").read_text()
    assert "X86_FUNC(sub_000DF890)" in hooks and "game::OnPlayersScreen(R32(ctx.esp + 4));" in hooks
    main = (SWITCH / "main.cpp").read_text()
    assert "    input::ShowControllers(count);\n    return input::ConnectedPads();" in main


def test_port_menu_opens_from_one_sideways_joycon():
    menu = (SWITCH / "menu.cpp").read_text()
    assert "(start && (b & (HidNpadButton_StickL | HidNpadButton_StickR)))" in menu
    assert "uint64_t b = input::PortButtons(port);" in menu


def test_port_menu_confirms_and_cancels_on_a_sideways_joycon():
    menu = (SWITCH / "menu.cpp").read_text()
    assert "if (side ? p.analog[0] : (b & HidNpadButton_A)) k |= K_A;" in menu
    assert "if (side ? p.analog[1] : (b & HidNpadButton_B)) k |= K_B;" in menu


def test_both_players_can_open_the_port_menu():
    assert "constexpr int kMenuPorts = 2;" in (SWITCH / "menu.cpp").read_text()


def test_the_port_menu_keeps_the_grip_it_hides():
    menu = (SWITCH / "menu.cpp").read_text()
    quiet = menu[menu.index("if (g_open || quiet[port]) {") :]
    assert "p.sideways = sideways;" in quiet[: quiet.index("return;")]


def test_player_one_never_unplugs():
    source = (SWITCH / "input.cpp").read_text()
    poll = source[source.index("Pad Poll(int port) {") :]
    assert "if (port == 0) p.connected = true;" in poll[: poll.index("menu::OnPad")]


def test_every_renderer_keeps_a_texture_under_the_prompt_variant():
    for renderer in ("deko.cpp", "vulkan.cpp"):
        assert "TextureVariantKey(d)" in (SWITCH / renderer).read_text(), renderer
