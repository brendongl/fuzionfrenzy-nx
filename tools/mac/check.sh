#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
GENERATED="${GENERATED:-$ROOT/game/generated/game}"
BUILD="$ROOT/build/mac-check"
if [ ! -f "$GENERATED/x86_func_mapping.cpp" ]; then
    echo "No generated code: run .venv/bin/python tools/recomp.py" >&2
    exit 1
fi
cmake -S "$ROOT/mac" -B "$BUILD" -G Ninja -DCMAKE_BUILD_TYPE=Release -DGENERATED="$GENERATED"
cmake --build "$BUILD" --target tmnt_generated_check
echo "generated code compiles: $(find "$BUILD" -name '*.o' | wc -l | tr -d ' ') files"
