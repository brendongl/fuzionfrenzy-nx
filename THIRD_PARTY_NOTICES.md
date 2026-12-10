# Third-party notices

| Project | Used for | License |
|---|---|---|
| [Shadow-nx](https://github.com/FurryLilManChild/Shadow-nx) by FurryLilManChild, commit `d22e701` | `switch/` (the Switch host: deko3d renderer, input, audio, port menu) and the changes in `sdk/`; our own changes are listed in [docs/upstream.md](docs/upstream.md) | GPL-3.0 |
| [sheroes-nx](https://github.com/FurryLilManChild/sheroes-nx), [brextreme-nx](https://github.com/xsaja/brextreme-nx) and the ports before them | the lineage of Shadow-nx; their notices are kept in `LICENSES.txt` | GPL-3.0, MIT |
| [XboxXBE-Recomp](https://github.com/TGP482/XboxXBE-Recomp) by TGP482 | `sdk/`: the recompiler, the XDK function search, the runtime and the windowless test host | MIT (`sdk/LICENSE`) |
| [deko3d](https://github.com/devkitPro/deko3d) and [uam](https://github.com/devkitPro/uam) by fincs | the Switch renderer and its shader compiler | zlib; the Mesa parts of uam MIT |
| [libnx](https://github.com/switchbrew/libnx) by switchbrew, devkitA64 by devkitPro | the Switch runtime the NRO is linked with | ISC; see `LICENSES.txt` |
| Libraries in `third_party/` (not in git, copied by `tools/upstream.py` from the Shadow-nx clone): Zydis, glslang, SPIRV-Cross, Vulkan-Headers, Dear ImGui, toml++, SDL 3, SMAA | the recompiler (Zydis), shaders and the port menu | MIT, BSD-3-Clause, Apache-2.0, zlib; full texts in `LICENSES.txt` |
| [font8x8](https://github.com/dhepper/font8x8) by Daniel Hepper | `switch/font8x8.h` | public domain |

The Switch and Joy-Con pictures in `tools/prompts/art/` are renders of models made with code in Blender
(`tools/prompts/console_art.py`). The button letters in `tools/prompts/art/letters/` were drawn once with Arial on
macOS (`tools/prompts/letters.py`) and are kept as pictures; the font itself is not part of the repository or the NRO.

Everything outside `sdk/` and `third_party/` is GPL-3.0 (`LICENSE`).
