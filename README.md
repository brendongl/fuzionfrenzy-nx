# fuzionfrenzy-nx

An unofficial native port of **Fuzion Frenzy** (2001, original Xbox, USA) to the Nintendo Switch, made by static
recompilation: the game's x86 code is translated to C++ ahead of time and built into a homebrew application, and its
Direct3D 8 calls are drawn by a deko3d renderer on the Switch GPU.

No game data and no game code are in this repository. You need your own disc dump, and you build the application
from it yourself.

## Status

Tested on one console so far: a Switch on firmware 23.5.0 with Atmosphère 1.12.2, in handheld mode.

| Tested | Result |
|---|---|
| Boot, intro movie, title, story text, character select | Works |
| All 45 minigames against three CPU players, played back to back several times | Play with correct 3D, HUD and timers; no crashes |
| Frame rate in minigames | 44-60 fps, most of the time 50-60; menus 55-60 fps |
| Sound | Music and effects play (checked from a 30 s capture of the console's output) |
| Controller | Input reaches the game on the pad the console assigns (handheld Joy-Cons are player 1) |
| HOME, suspend and close from the HOME menu | Works |

Not tested yet: docked mode, four real controllers at once, a whole tournament, saving. Reports are
welcome.

Known issues: none at the moment. All 45 minigames' instruction screens, arenas and effects were checked on the
console. The main menu's "game demos" opens Microsoft's demo launcher from the disc, which is not part of this port:
it shows PLEASE WAIT for a moment and returns to the menu.

Fixed here: arenas whose floors and walls shaded flat white or chrome (the PC port this one is built from has the
same fault). The game leaves a second texture stage switched on in two ways the renderer drew wrongly: with no texture
in it (read as white, now zero), and with its alpha operation disabled, a combination Direct3D leaves undefined, in
the additive passes of Knockout and two ice arenas (the stage is now taken as off). Sumo's arena rim was a chrome
swirl: the game's Xbox SDK (XDK 3925) numbers the texture blending modes as Direct3D 8 on the PC does, so its 12.5%
reflection pass was drawn at full strength. Those modes are now read in that order.

## How it works

| Part | Where | What it does |
|---|---|---|
| Recompiled game | `game/generated` (not in git) | C++ made from `default.xbe` by `xbe_recomp` |
| Game layer | `game/src`, `game/config` | The game's description, and the function list of the XBE (`game/config/game.toml`) |
| SDK | `sdk` | XboxXBE-Recomp: the recompiler, the XDK function search, the kernel, Direct3D 8 and DirectSound, with Fuzion Frenzy's XDK 3925 support merged in |
| Switch host | `switch` | Start-up, the deko3d renderer, input, audio, the port menu |
| Tools | `tools` | The build pipeline and the console deployment |

Fuzion Frenzy was an Xbox launch title, built with XDK 3925, older than anything the Switch ports before it used. The
work to name its library functions and to make the SDK handle that XDK was done by abilliontokens for the PC port
(see Credits); this repository merges that work onto the Switch SDK of tmnt-nx. What was merged and what was changed
is in [docs/upstream.md](docs/upstream.md).

The one Switch-specific change that matters for speed: the game draws thousands of tiny triangle strips a frame
(about 6,500 in a minigame, 90% with the same state as the draw before). The renderer gathers consecutive ones into
a single indexed draw, which took minigames from 22-27 fps to 50-60 fps on the console.

## Easy install (Windows or Linux)

The release page has a builder for each system: `fuzionfrenzy-nx-builder-<version>-windows.zip` and
`fuzionfrenzy-nx-builder-<version>-linux.tar.xz`. It has everything the build needs except your disc and devkitPro's
Switch compiler, which it downloads from devkitPro the first time (no Docker, no installer, no administrator rights).
On Linux, devkitPro's compiler needs glibc 2.36 or newer (Ubuntu 23.04+, Debian 12+, Fedora 37+, Arch, SteamOS 3.5+).

1. Unpack it and start `Build Fuzion Frenzy for Switch.cmd` (Windows) or `build-fuzionfrenzy.sh` (Linux). A page
   opens in your browser; it is served by the builder on your own computer.
2. Choose your disc: the `.iso`, a `.7z` with the `.iso` in it, or the unpacked folder. Only the USA disc is
   accepted (the builder checks `default.xbe`).
3. Press **Build**. Allow 15 to 45 minutes and about 8 GB of free space. You can stop and carry on later.
4. Copy the result (the program and your compressed disc image) to your SD card from the page, or send it over Wi-Fi to an
   FTP server running on the Switch. It goes to `switch/fuzionfrenzy/` on the card.

There is no ready-made NRO to download: it is compiled from the game's own code, so it can't be shared. You build it
once; after that it works like other recompilation ports: the NRO and your `.iso` or `.cci` in a folder on the card
(see [Install](#install)). Keep a copy of the NRO and you won't need the builder again for this version.

The builder comes from [nx-recomp-builder](https://github.com/brendongl/nx-recomp-builder) and lives in `builder/`
here; `builder/game.toml` describes this game to it. The manual build below gives the same result.

## What you need

- The disc dump `Fuzion Frenzy (USA)`. The port is built against one `default.xbe` (SHA-1
  `c6fb6082900532cde5fa8dbb7de8dfa202f0fdad`); other editions are refused.
- A Switch that can run homebrew.
- Linux (or WSL2) with Python 3.11 or newer, CMake, Ninja, a C++20 compiler (clang or GCC) and Docker. The NRO is
  built in the pinned `devkitpro/devkita64:20260219` image, which Docker downloads on the first build.

## Build

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p ~/work/fuzionfrenzy-nx-data
# unpack your disc (any XDVDFS extractor works; extract-xiso, or the PC port's tools/xiso_extract.py)
ln -s ~/work/fuzionfrenzy-nx-data/game game/assets
git clone https://github.com/FurryLilManChild/Shadow-nx ~/work/fuzionfrenzy-nx-data/ref/Shadow-nx
git -C ~/work/fuzionfrenzy-nx-data/ref/Shadow-nx checkout d22e70161e104b62d7399b5060bfeb93a515b921
.venv/bin/python tools/upstream.py      # copies third_party/ from that clone (SHADOW_NX_REF overrides the path)
bash tools/build_tools.sh               # builds the recompiler
.venv/bin/python tools/recomp.py        # writes game/generated from default.xbe (10,589 functions)
bash tools/switch/build.sh nro          # builds out/switch/fuzionfrenzy.nro in Docker
```

## Install

Copy to the SD card:

```
sdmc:/switch/fuzionfrenzy/
  fuzionfrenzy.nro         out/switch/fuzionfrenzy.nro
  game/Fuzion Frenzy.cci   your disc as a compressed image, about 790 MB
```

Neither the folder nor the file names are fixed: the port works from the folder its NRO was started from, so
`sdmc:/switch/anything/` works as well. The image can sit in `game/` or right beside the NRO, under any name.

The game folder takes any one of these:
- a **CCI** compressed image (`.cci`, or a split `.1.cci`, `.2.cci`): the smallest. The builder makes it; by hand,
  `build/tools/xiso_cci "Fuzion Frenzy (USA).iso" "Fuzion Frenzy.cci"` (from `bash tools/build_tools.sh`), or any
  CCI tool such as Repackinator or XGDTool.
- the disc image as it is (`.iso`, a full dump or a trimmed XISO), about 2.1 GB;
- the unpacked disc (`default.xbe` with its folders).

An image loads faster on the Switch than the disc's thousands of files. `game/` is searched before the NRO's own
folder; in each, an image comes before unpacked files, and the first one that is this game's disc is used.

Start it from the homebrew menu in application mode (hold R while starting any game), not from the album; or make a
forwarder NSP that points at the NRO for a HOME menu icon. Saves go to `hdd/`, logs
to `logs/` and the port's settings to `settings.toml`, all in the same folder.

## Controls

The buttons go by letter: Switch A is Xbox A. L and R are the Xbox triggers, ZL and ZR the white and black buttons,
+ is Start and − is Back. The input layer comes from tmnt-nx: up to four controllers, each one player in the order of
the system's controller screen, and a single Joy-Con held sideways as a controller of its own. With this game only one
remote pad next to the handheld Joy-Cons has been tested so far.

## Port menu and settings

**+ and − together** opens the port menu over the game: button layout, the system controller screen, resolution,
texture filtering, an FPS counter, the music and effects volume and **performance clocks**. The choices are saved in
`settings.toml` next to the NRO; the file also has settings the menu does not show, among them `ff_batch`
(default `true`), which turns the draw gathering off when set to `false`.

Performance clocks are on by default: CPU 1785 MHz, RAM 1600 MHz and GPU 460 MHz in handheld (docked keeps the GPU at
its usual 768 MHz or more). These are the console's own top rates, set by the port while the game runs and put back
when it closes; no overclocking sysmodule is needed. The game is limited by the CPU, so this is what lifts the heavy
minigames toward 60 fps. Turn it off in the menu, or set `cpu_mhz`, `gpu_mhz` and `mem_mhz` to `0`, to save battery.

With an empty file named `capture_audio` beside the NRO, the port writes 30 seconds of its sound
output to `logs/capture.wav`, starting a minute after launch. The log has the output level every 10 seconds and the
frame rate, the draw counts and the render timings every 10 seconds.

## Roadmap

- PS5 and PS4 versions in this same repository, from the same recompiled code and the PC port's Vulkan renderer,
  each with its own easy installer.
- Docked mode, four controllers and a full tournament still need testing; reports are welcome.

## Credits

This port stands on other people's work.

- [fuzionfrenzy-recomp](https://github.com/abilliontokens/fuzionfrenzy-recomp) by abilliontokens: the PC port of
  this game, whose function list (`game/config/game.toml`) and XDK 3925 analysis this port uses. That repository
  has no license file; this port is published with credit and will follow the author's wishes.
- [XboxXBERecomp, fuzion-frenzy-port branch](https://github.com/abilliontokens/XboxXBERecomp) by abilliontokens
  (MIT, a fork of TGP482's): the XDK 3925 support merged into `sdk/`
- [tmnt-nx](https://github.com/LoLrD/tmnt-nx) by LoLrD (GPL-3.0): the tree this port started from
- [Shadow-nx](https://github.com/FurryLilManChild/Shadow-nx) and [sheroes-nx](https://github.com/FurryLilManChild/sheroes-nx)
  by FurryLilManChild (GPL-3.0): the Switch host, the deko3d renderer and the SDK changes tmnt-nx is built on
- [XboxXBE-Recomp](https://github.com/TGP482/XboxXBE-Recomp) by TGP482 (MIT): the recompiler and the runtime
- [brextreme-nx](https://github.com/xsaja/brextreme-nx) by xsaja and the ports before it
- [deko3d](https://github.com/devkitPro/deko3d) and uam by fincs, [libnx](https://github.com/switchbrew/libnx) by
  switchbrew, devkitPro

## License and legal

No affiliation with Microsoft, Hudson Soft, Blitz Games or Nintendo. Fuzion Frenzy is © Microsoft. This repository
contains no assets or program code from the original game; you must provide your own legally obtained copy. Running
homebrew requires custom firmware, which is against Nintendo's terms of service and can get a console banned.
Don't share disc files, the generated C++ in `game/generated/` or built NROs; if you spot game content in this
repository, open an issue (without attaching it).

Source code outside `sdk/` and `third_party/` is under GPL-3.0 ([LICENSE](LICENSE)); the XboxXBE-Recomp parts of
`sdk/` are under MIT (`sdk/LICENSE`), with Shadow-nx's, tmnt-nx's and this port's changes under GPL-3.0. The notices
of everything the NRO carries are in [LICENSES.txt](LICENSES.txt).
