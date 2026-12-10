# tmnt-nx

An unofficial native port of Konami's **Teenage Mutant Ninja Turtles** (2003, Xbox) to the Nintendo Switch, made by
static recompilation: the game's x86 code is translated to C++ ahead of time and built into a homebrew application,
and its Direct3D 8 calls are drawn by a deko3d renderer on the Switch GPU. A windowless macOS build exists as the
test host.

No game data and no game code are in this repository. You need your own disc dump, and you build the application
from it yourself.

## Status

- The game starts, plays, saves and loads, with sound and movies.
- **60 frames per second at stock clocks** in the levels, handheld mode; no overclock is needed.
- **Two players on one console**, each with a single Joy-Con held sideways, as in the original game's 2 PLAYERS
  story mode. When the game wants a second controller, the system controller screen opens by itself.
- The button prompts are redrawn for the Switch: letters for a Joy-Con pair, handheld mode and the Pro Controller,
  and a diamond of four buttons with the right one lit when the first player holds a Joy-Con sideways. They change
  on the next frame after the grip changes.
- AUTO SAVE is on by default.
- Tested on a Switch OLED only.

### What has been tested

| Tested | Result |
|---|---|
| Story mode alone: the menus, the first areas, saving from the menu and from the game, loading | Works, 60 fps in the levels |
| Story mode with two players on sideways Joy-Cons, a player dropping out and joining again | Works; the game goes on alone if the second Joy-Con is gone |
| The game's controller settings with letters and with a sideways Joy-Con | The pictures and pointers follow the grip; on that screen they change when you enter it again |

Not tested yet: the rest of the story and its bosses, VS mode, docked mode, and the French, German, Spanish and
Italian text. Reports are welcome.

Known issues: the movies are PAL 25 fps, so their frame pace on a 60 Hz screen is uneven, as on the original
hardware.

## How it works

| Part | Where | What it does |
|---|---|---|
| Recompiled game | `game/generated` (not in git) | C++ made from `default.xbe` by `xbe_recomp`, and the prompt tables redrawn from the game's own pictures |
| Game layer | `game/src`, `game/config` | Hooks into the game (controllers, second player, auto save, saves), the prompt pictures, the function list of the XBE |
| SDK | `sdk` | XboxXBE-Recomp: the recompiler, the XDK function search, the kernel, Direct3D 8, DirectSound and the windowless test host |
| Switch host | `switch` | Start-up, the deko3d renderer, input, audio, the port menu |
| macOS host | `mac` | The test host for the test suite, without a window |
| Tools | `tools` | The build pipeline, the prompt pictures, pad scripts and the console deployment |

Where `sdk/` and `switch/` come from and what changed in them is in [docs/upstream.md](docs/upstream.md); how the
XDK 5788 libraries in the XBE were mapped is in [docs/xdk-5788.md](docs/xdk-5788.md).

## What you need

- The disc dump `Teenage Mutant Ninja Turtles (Europe) (En,Fr,De,Es,It)`. The port is built against one `default.xbe`
  (SHA-1 `282565341e71a65f29c947401b9ccef53ff48075`); other editions are refused.
- A Switch that can run homebrew.
- macOS or Linux with Python 3.11 or newer, CMake, Ninja, a C++20 compiler (clang or GCC) and Docker. On Windows,
  use WSL2 with Docker Desktop: that is the Linux path, and it has not been tried on Windows itself. The NRO is built
  in the pinned `devkitpro/devkita64:20260219` image, which Docker downloads on the first build.

The whole pipeline has been run on macOS (Apple silicon); the steps before the NRO (the recompiler, the generated code,
the prompt tables and the tests) also on Debian 12 (arm64, GCC 12), and the NRO step is the same Docker image on any
system. Both give the same generated code; the prompt tables show the same pixels, though the palette order inside
them can differ between systems. The macOS test host (`mac/`) builds on macOS only, and its tests are skipped elsewhere.

## Build

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tools/data/xdvdfs.py <dump.iso> extract ~/work/tmnt-nx-data/game   # unpack your disc
ln -s ~/work/tmnt-nx-data/game game/assets
git clone https://github.com/FurryLilManChild/Shadow-nx ~/work/tmnt-nx-data/ref/Shadow-nx
git -C ~/work/tmnt-nx-data/ref/Shadow-nx checkout d22e70161e104b62d7399b5060bfeb93a515b921
.venv/bin/python tools/upstream.py      # copies third_party/ from that clone
bash tools/build_tools.sh               # builds the recompiler
.venv/bin/python tools/recomp.py        # writes game/generated from default.xbe and the game's archives
bash tools/switch/build.sh nro          # builds out/switch/tmnt.nro in Docker
```

`bash tools/mac/build.sh` builds the macOS test host.

## Install

Copy to the SD card:

```
sdmc:/switch/tmnt/
  tmnt.nro         out/switch/tmnt.nro
  game/            the unpacked disc (default.xbe, TMNT.DAT, TMNTE.DAT, ...)
```

Start it from the homebrew menu in application mode (hold R while starting any game), not from the album. Saves go to
`hdd/`, logs to `logs/` and the port's settings to `settings.toml`, all in the same folder.
`tools/switch/deploy.sh nro|game|logs` copies over FTP; it reads the console's address and login from
`tools/switch/credentials.env` (`SWITCH_IP`, `FTP_PORT`, `FTP_USER`, `FTP_PASS`, not in git).

## Controls

With a Joy-Con pair, in handheld mode or with a Pro Controller, the buttons go by letter: Switch A is Xbox A, and the
prompts show the Switch letters. L and R are the Xbox triggers, ZL and ZR the white and black buttons.

A single Joy-Con held sideways is a whole controller for one player:

| Button | Action |
|---|---|
| Right / bottom / top / left face button | Xbox A (light attack, confirm) / B (jump, back) / X (heavy attack) / Y (shuriken) |
| SL | Dash |
| SR | Special attack |
| L or R on the rail | Air attacks |
| ZL or ZR on the rail | Change shuriken |
| Stick | Moves, and works as the D-pad in menus |
| − (left Joy-Con) or + (right Joy-Con) | Start |
| Stick click | Back |

The game's own controller settings can move the actions to other buttons.

**Two players:** choose STORY MODE → 2 PLAYERS. If only one controller is connected, the system controller screen
opens; split the pair there. If the second player's Joy-Con goes away during play, the same screen opens; closing it
lets the first player go on alone.

## Port menu and settings

**+ and − together** (on a sideways Joy-Con: + or − together with a stick click) opens the port menu over the game:
button layout (by letter, by Xbox position or custom), the system controller screen, resolution, texture filtering,
an FPS counter and the music and effects volume. The choices are saved in `settings.toml` next to the NRO; the file
also has settings the menu does not show, each with a comment. `language = "auto"` follows the console's language
when the disc has it (English, French, German, Spanish, Italian); the prompts are redrawn in the English text only.

## Tests

```bash
.venv/bin/python -m pytest                  # needs the game files; on macOS also builds the test host
.venv/bin/python -m pytest -m "not game"    # without the game files
.venv/bin/python -m pytest -m run           # plays the game on the test host with pad scripts; takes minutes
```

## Credits

This port stands on other people's work; the full list with licenses is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

- [Shadow-nx](https://github.com/FurryLilManChild/Shadow-nx) and [sheroes-nx](https://github.com/FurryLilManChild/sheroes-nx)
  by FurryLilManChild: the Switch host, the deko3d renderer and the changes to the SDK this port started from
- [XboxXBE-Recomp](https://github.com/TGP482/XboxXBE-Recomp) by TGP482: the recompiler and the runtime
- [brextreme-nx](https://github.com/xsaja/brextreme-nx) by xsaja and the ports before it
- [deko3d](https://github.com/devkitPro/deko3d) and uam by fincs, [libnx](https://github.com/switchbrew/libnx) by
  switchbrew, devkitPro

## Keeping it clean: rules for forks and downstream releases

This project only works because it **never distributes Konami's or Microsoft's work**. Every player builds their own
copy from their own disc. If you fork this repository, mirror it or share builds with friends, the same rules apply
to you.

### Never distribute any of these

| What | Why it is Konami's / Microsoft's |
|---|---|
| Disc images, the unpacked disc, `default.xbe`, the `.DAT`, `.afs` and `.sfd` files | the game itself |
| Extracted assets: textures, models, sound, movies, text | the game's data |
| **Everything in `game/generated/`**: the generated C++ and the prompt tables (`prompts_data.h`, `sideways_data.h`), which hold the game's own pictures | the game's code and data in another form |
| **The NRO or an NSP**, or any other binary with the game linked in | compiled game code and data |
| Your game folder on the SD card, saves, memory dumps and logs that contain game memory | game data |

### Rules for working on the code

- Work only from your own analysis of your own copy of the game.
- Don't commit anything game-derived, even temporarily. Git history is permanent, and a deleted file stays
  downloadable from old commits.
- Function addresses, sizes, hook names and the XDK signature hashes are our own analysis and are fine. Code copied
  from the game is not, including code pasted from a disassembly or from the generated C++. Redrawn pictures are
  made at build time from the player's own disc; only our drawing (the models in `tools/prompts/art/` and the code
  that draws) is in git.

### Why this matters

- **The GPL can't help you here.** The GNU GPL covers *our* code, and you may share and modify that freely under its
  terms. It gives no rights to Konami's or Microsoft's work, because nobody here owns them. Sharing a build with the
  game inside is copyright infringement by whoever shares it, whatever license file sits next to it.
- **Recompiling isn't a clean room.** The output of the recompiler is the game's code in another form. It is legal
  for you to make it from a copy you own. It isn't legal to hand it to someone else.
- **One bad mirror can end the project for everyone.** A takedown aimed at a build with game content can take this
  repository with it.

If you find game content in this repository or in a fork that links here, please open an issue (without attaching the
content) so it can be removed.

## License and legal

No affiliation with Konami, Paramount, Microsoft or Nintendo. "Teenage Mutant Ninja Turtles" is a trademark of
Viacom International Inc. This repository contains no assets or program code from the original game; you must
provide your own legally obtained copy. Running homebrew requires custom firmware, which is against Nintendo's terms
of service and can get a console banned.

Source code outside `sdk/` and `third_party/` is under GPL-3.0 ([LICENSE](LICENSE)); the XboxXBE-Recomp parts of
`sdk/` are under MIT (`sdk/LICENSE`), with Shadow-nx's and our changes under GPL-3.0. The notices of everything the
NRO carries are in [LICENSES.txt](LICENSES.txt).
