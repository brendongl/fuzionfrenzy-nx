# Where the tree comes from

| Project | Commit | License | What was taken |
|---|---|---|---|
| FurryLilManChild/Shadow-nx | `d22e70161e104b62d7399b5060bfeb93a515b921` (2026-11-19) | GPL-3 (`LICENSE`) | `sdk/` with their changes, `switch/` |
| TGP482/XboxXBE-Recomp | inside Shadow-nx's `sdk/`, version in `sdk/SDK_VERSION` | MIT (`sdk/LICENSE`) | the recompiler, the XDK function search, the runtime, the windowless test host |
| Libraries in `third_party/` | as in Shadow-nx | their own (`LICENSES.txt`) | not in git; `tools/upstream.py` copies them from the reference clone |

Reference clone: `~/work/tmnt-nx-data/ref/Shadow-nx` at the commit above. `tools/upstream.py` checks the commit and copies `third_party/`.

The lineage of Shadow-nx itself (sheroes-nx, brextreme-nx, street-nx, mvp-nx, BLACK-NX-PORT) is described in its own `docs/upstream.md` in the reference clone.

## Not taken

- `pc/` (the Windows host), `game/` (Shadow the Hedgehog's configuration and hooks), `tools/`, `docs/`, `CLAUDE.md`, `README.md`.
- `switch/icon.jpg`.
- `third_party/` in git.

## Our changes in `sdk/` and `switch/`

- `sdk/xdk/5788/layout.toml`: our own layout, every value proved by an instruction of our XBE (`tests/test_layout_evidence.py`).
- `sdk/xdk/5788/signatures.toml`: signed from our XBE through `game/config/game.toml` (`tools/sign.py`); a new search finds the same addresses (`tests/test_signatures.py`).
- `sdk/runtime/kernel/memory.cpp`: `__APPLE__` branches: shared memory through `shm_open` (macOS has no `memfd_create`); `Commit` widens the range to the 16 KB system page; `Decommit` returns a system page to the system and closes it once no guest page on it is in use, and otherwise zeroes the freed guest pages.
- `sdk/runtime/kernel/threads.cpp`: `__APPLE__` branch: `pthread_setname_np` on macOS takes only the name.
- `sdk/harness/reference_renderer.cpp`: `FindImage` takes the colours of P8 textures from the stage palette (`D3DDevice_SetPalette`), as the D3D12 and deko renderers do; before, the palette was not passed and the index was drawn as brightness without transparency.
- `switch/CMakeLists.txt`: option `TMNT_VULKAN` (off by default): without it `vulkan.cpp`, `imgui_impl_vulkan.cpp` and the static NVK link stay out of the build; the only renderer is deko3d.
- `switch/deko_only.cpp`: our file: `gpu::CreateBackend` and `gpu::WaitGpuFrame` for the build without the Vulkan renderer (in the original tree they live in `vulkan.cpp`).
- `switch/main.cpp`, `switch/game_files.cpp`, `switch/menu.cpp`: the SD card folder `sdmc:/switch/tmnt`, the game's name in messages and menus, the title ID `4B4E001B` from our XBE's certificate (with the original tree's ID the host would refuse the game).
- `switch/CMakeLists.txt`: NACP: name `TMNT (Xbox recomp)`, version `0.1.0`; the build target names stay as in the original tree.
- `sdk/runtime/xdk/xapi.cpp`: `xapi::PortsLock()` gives the port lock to the `XGetDevices` hook in `game/src/game/hooks.cpp`.
- `switch/game_files.cpp`: the game is accepted by the title ID and the SHA-1 of our XBE (in the original tree by the ID only).
- `sdk/runtime/kernel/threads.cpp`: `ApplyPriority`: everything below normal (including −16) lands on `0x3B` on the Switch, like normal: the system refuses values above `0x3B`, and the thread would stay at its old priority.
- `switch/main.cpp`: log rotation shifts `tmnt.N.log` (the original tree shifted `shadow.N.log`, and every start overwrote our log).
- `switch/main.cpp`: the by-letter button layout is the default (`g_buttons_by_name = true`) and its settings key is renamed to `buttons_by_letter`, so a `buttons_by_name = false` saved by an older build is not read: the game's prompts are redrawn for the Joy-Con letters.
- `sdk/runtime/kernel/read_patch.h`, `sdk/runtime/kernel/read_patch.cpp`: our files: a table of patches laid over data read from a file (a patch applies when the read covers it whole and the FNV-1a of the original bytes matches); `sdk/runtime/kernel/files.cpp` calls `ApplyReadPatches` in `Transfer` after the read.
- `switch/deko.cpp`: the write-back of a render target into game memory (`SyncLocked`, `RecordLate`) is skipped when the target has not been used for more than 8 frames (like `TargetStale` in `sdk/runtime/gpu/d3d12.cpp`) or when the game's surface for it is not 32-bit: the game draws into a 256×256 R5G6B5 surface, frees it and puts P8 textures at that address, and the 256×256×4-byte write clobbered the vertex buffers next to it, leaving models as a bare outline. For the same reason `BindTexture` takes a render target instead of a texture only when the size and the bit depth match: otherwise a P8 texture at the address of a former target was drawn grey.
- `sdk/runtime/gpu/texture.cpp`: `DecodeLevel`: 32-bit Morton-ordered textures (A8R8G8B8, X8R8G8B8) are moved whole pixels at a time, without decoding the format per pixel; a Sofdec movie frame is such a 1024×512 texture, and on the console its upload took about 14 ms per movie frame (movies ran at 34–38 fps).
- `sdk/runtime/xdk/d3d8.cpp`: `D3DDevice_BlockUntilVerticalBlank` waits until 16 ms after its previous call instead of always 16 ms: the movie loop calls both it and `Swap`, which already waits for the vertical blank on the console, and ran at half the display rate with an uneven pace (the profile showed the main thread asleep 56 % of the time).
- `switch/menu.cpp`: "Reset to defaults" restores the by-letter layout (`kByName`), the port's default; the original tree restored the by-position layout, and the prompts on screen became wrong.
- `switch/deko.cpp`: `EnsureTarget` reuses a target at an address only when the surface has the same bit depth, otherwise it creates a new one.
- `sdk/runtime/kernel/files.cpp`: in a build without the verbose log every write of the game to a file is logged as a `write` line (the game writes only saves), so the console log shows whether the game saved.
- `switch/input.cpp`, `switch/shadow-settings.toml`: the description of the layout follows the by-letter default and the `buttons_by_letter` key.
- `sdk/harness/pad_script.cpp`: a second player on the test host: `PLAYERS=2` connects port 1, and buttons with the `2:` prefix in a script are pressed on it.
- `sdk/runtime/core/input.h`: the `Pad::sideways` field: a single Joy-Con held sideways (1 left, 2 right); the game picks its prompts from it.
- `switch/input.cpp`: `ReadSingle` reports the Joy-Con's side, puts the face buttons where the Switch buttons are (right: Xbox A, bottom: B, top: X, left: Y) and maps the shoulder and rail buttons to TMNT's actions: SL is the left trigger (dash), SR the white button (special), L/R on the rail the right trigger (air attacks), ZL/ZR the black button (shuriken change).
- `sdk/harness/pad_script.cpp`: the `SW`/`SWR` buttons: the first player holds the left or the right Joy-Con sideways.
- `sdk/runtime/gpu/texture.h`, `sdk/runtime/gpu/texture.cpp`: texture replacement by the game: for level 0 `DecodeLevel` first asks the function the game registered (`SetTextureSwap`); `TextureVariant` is the set of pictures the game wants now.
- `switch/deko.cpp`, `switch/vulkan.cpp`, `sdk/harness/reference_renderer.cpp`: the picture variant is part of the key of a translated texture, so a variant change shows on the next frame.
- `sdk/runtime/app/app.h`, `switch/main.cpp`: `app::RequestPlayers`: the game waits for a second player, and on the Switch the system controller screen opens.
- `switch/input.cpp`, `switch/menu.cpp`: `ShowControllers` takes the smallest number of players (1 for the port menu, 2 for the game).
- `switch/menu.cpp`, `switch/input.cpp`: the port menu also opens from a single sideways Joy-Con ("+" or "−" together with a stick click) and from the second player; on a sideways Joy-Con the stick moves through the menu, the right button confirms and the bottom one goes back (`PortButtons`).
- `switch/input.cpp`: the first player is always connected: taking the Joy-Con off the console or splitting the pair does not stop the game on its "connect a controller" screen; `ConnectedPads` is the number of controllers after the system screen.
- `mac/host.cpp`, `sdk/runtime/app/app.h`: `app::RequestPlayers` returns the number of controllers after the screen.
