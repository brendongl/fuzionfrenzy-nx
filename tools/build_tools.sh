#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
THIRD_PARTY="${THIRD_PARTY:-$ROOT/third_party}"
if [ ! -d "$THIRD_PARTY/zydis" ]; then
    echo "third_party is missing: run .venv/bin/python tools/upstream.py" >&2
    exit 1
fi
cmake -S "$ROOT/tools/host" -B "$ROOT/build/tools" -G Ninja -DCMAKE_BUILD_TYPE=Release -DTHIRD_PARTY="$THIRD_PARTY"
cmake --build "$ROOT/build/tools"
