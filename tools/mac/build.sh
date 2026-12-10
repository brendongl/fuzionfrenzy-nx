#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD="$ROOT/build/mac"
if [ ! -f "$ROOT/game/generated/game/x86_func_mapping.cpp" ]; then
    echo "No generated code: run .venv/bin/python tools/recomp.py" >&2
    exit 1
fi
cmake -S "$ROOT/mac" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD" --target tmnt_headless tmnt_memory_pages tmnt_read_patch tmnt_save_file tmnt_texture_swap tmnt_sideways tmnt_players tmnt_defaults
