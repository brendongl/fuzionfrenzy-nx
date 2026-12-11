# Where the tree comes from

| Project | Commit | License | What was taken |
|---|---|---|---|
| LoLrD/tmnt-nx | `5a129ff` | GPL-3 (`LICENSE`) | the whole tree: `sdk/`, `switch/`, `tools/`, the build scripts |
| FurryLilManChild/Shadow-nx | `d22e70161e104b62d7399b5060bfeb93a515b921` (inside tmnt-nx) | GPL-3 | tmnt-nx's `sdk/` and `switch/` came from here; `third_party/` is copied from a clone at this commit by `tools/upstream.py` |
| abilliontokens/XboxXBERecomp, branch `fuzion-frenzy-port` | `58757ab` (2026-10-20) | MIT | the 37 commits since TGP482 `65e959d`, merged into `sdk/` (see below) |
| abilliontokens/fuzionfrenzy-recomp | v0.1.0 (2026-10-20) | none published | `config/game.toml` as `game/config/game.toml`: the function and data addresses named in Fuzion Frenzy's `default.xbe` |
| TGP482/XboxXBE-Recomp | as carried in the trees above | MIT (`sdk/LICENSE`) | the recompiler, the XDK function search, the runtime |

The commit history starts with tmnt-nx imported unchanged, so `git diff <first commit>` shows every change made here.

## The SDK merge

`sdk/` is tmnt-nx's SDK (Switch-proven: `__SWITCH__` branches, Shadow-nx's render-thread performance work, the
multi-XDK support) with the Fuzion Frenzy fork merged in by a three-way merge (base TGP482 `65e959d`, ours tmnt-nx,
theirs `fuzion-frenzy-port` `58757ab`). Taken from the fork:

- XDK 3925: per-build D3D8 render-state numbering written back to the title's own tables, the 3925 API shape
  (`Present`, `GetBackBuffer`, `GetDepthStencilSurface`), `DebugService`, `sdk/xdk/3925/` layout and signatures
- DirectSound: the three 3925 entries the title calls, `PlayEx`, `Pause`, the fork's `SetAllParameters` offsets
- the recompiler's 32-bit segment push
- NV2A: the vertex-constant load register followed across push-buffer packets, inline-pushed vertex constants,
  draining the inline push buffer before each draw (with a reentrancy guard added here: `EndPrimitive` calls
  `DrawUp` from inside a walk)
- `D3DDevice_Reset`, the push-buffer callback, UV clamp
- SuperSampleScale and the c-38/c-37 viewport constants, per-surface fold constants
- the surface byte size passed with read-backs
- `kernel/iocp.cpp`

Not taken: the Windows, HDR, Vulkan and SDL presentation, ultrawide Hor+, capture probes and the fork's own
state-change tracking (tmnt-nx's tracking does the same job and is proven on the Switch). tmnt-nx's `gpu::Backend`
interface is kept as it was.

## Changes in `switch/` and the render thread

- `switch/gfx_common.h`, `switch/deko.cpp`: a vertex program's viewport scale follows SuperSampleScale (the title
  renders into a 2x2 supersampled back buffer), as the fork's Vulkan and D3D12 backends do.
- `switch/deko.cpp`, `sdk/runtime/gpu/render_thread.cpp`, `sdk/runtime/gpu/backend.h`: consecutive unindexed
  triangle strips and lists of up to 256 vertices drawn with the same state are gathered and drawn as one indexed
  triangle list (`FlushBatch`). The render thread flushes before any command but a draw, and before a state change
  that touches anything but the vertex streams; the backend also flushes before its own clears, copies, presents and
  read-backs. Draw statistics are logged with the perf lines. `ff_batch = false` in `settings.toml` turns it off.
- `sdk/runtime/gpu/shaders.cpp`: a fixed-function texture stage with no texture reads zero instead of white, as the
  console's disabled texture unit does. Fuzion Frenzy leaves stage 1 blending by an absent texture's alpha in some
  arenas, which made their floors flat white.
- `sdk/runtime/gpu/shaders.cpp`: a fixed-function stage past the first whose colour op is on but whose alpha op is
  DISABLE is taken as off, with the stages after it. Fuzion Frenzy leaves such a stage 1 (BLENDTEXTUREALPHA over a
  1-bit-alpha texture) in additive passes in Knockout and two ice arenas, which shaded them white.
- `sdk/runtime/gpu/shaders.h`, `shaders.cpp`: fixed-function D3DTEXTUREOP values are read in XDK 3925's order, which
  is Direct3D 8 on the PC's (13 BLENDTEXTUREALPHA, 14 BLENDFACTORALPHA, 15 BLENDTEXTUREALPHAPM, 16 BLENDCURRENTALPHA,
  22-26 BUMPENVMAP, BUMPENVMAPLUMINANCE, DOTPRODUCT3, MULTIPLYADD, LERP; `gpu::g_top_dx8_order`). The game uses op 14
  with the texture factor's alpha as the amount: 0x20 for Sumo's camera-space reflection pass over its rim, which read
  as BLENDTEXTUREALPHA over an opaque environment map drew a full chrome swirl. And a BLEND*ALPHA stage blending toward
  a texture when none is bound leaves the colour as it was: Energy Ball and Victim leave stage 1 on op 14 with no
  texture over their glow passes, which blended toward the absent texture's zero lose their floor fog and lamp beams.
  (A first attempt at this order, e337b76, lacked that second rule and was reverted for that reason.)
- `sdk/runtime/kernel/disc.cpp`, `switch/game_files.cpp`: CCI compressed disc images (`.cci`, split `.1.cci`...;
  the Team Resurgent/Cerbios format: 2048-byte sectors stored raw or as one LZ4 block each, with an index), read
  through the same disc layer as an `.iso` with an LZ4 block decoder written here. `tools/host/xiso_cci.cpp` makes them
  (LZ4 1.10.0 in `tools/host/lz4`, BSD-2-Clause). Checked: every file of the Fuzion Frenzy image reads back the same
  from the `.iso` and the `.cci`, whole and in odd-sized pieces, single and split.
- `switch/audio.cpp`: the output level in the log every 10 s, and an optional 30 s WAV capture (`capture_audio`).
- `sdk/runtime/xdk/xapi.cpp`, `sdk/runtime/kernel/xboxkrnl.cpp`: after a refused `XLaunchNewImage` (an image that is
  not recompiled), the calling thread's next delay of 10 s or more ends at once. Fuzion Frenzy's "game demos" launches
  `D:\XDemos\XDemos.xbe` and then sleeps 100 s waiting for the reboot, which left it on PLEASE WAIT for 100 s. The
  refusal is now logged at release level.
- `switch/main.cpp`, `switch/game_files.cpp`, `switch/audio.cpp`: the port's folder is the one its NRO was started
  from (argv[0]; `sdmc:/switch/fuzionfrenzy` when that is missing), and a disc image may sit beside the NRO as well
  as in `game/`.
- `switch/main.cpp`, `switch/game_files.cpp`, `switch/menu.cpp`, `switch/CMakeLists.txt`: the default SD card folder
  `sdmc:/switch/fuzionfrenzy`, title ID `4D530002` and the XBE's SHA-1, the game's name, the NACP.

## Removed from tmnt-nx

TMNT's hooks, its prompt redrawing (`tools/prompts`, `game/src/game/prompts*`, `sideways*`, `players*`), its pad
scripts, its tests and the macOS test host.
