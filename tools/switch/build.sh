#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MODE="${1:?check or nro}"
case "$MODE" in
    check) TARGET=shadow_host_check ;;
    nro) TARGET=shadow_nro; bash "$ROOT/tools/build_tools.sh" > /dev/null; "$ROOT/.venv/bin/python" "$ROOT/tools/recomp.py" > /dev/null ;;
    *) echo "usage: build.sh check|nro" >&2; exit 2 ;;
esac
bash "$ROOT/tools/switch/docker.sh" env BUILD_DIR=/work/build/switch TARGET="$TARGET" JOBS="${JOBS:-4}" bash switch/build.sh
if [ "$MODE" = nro ]; then
    mkdir -p "$ROOT/out/switch"
    cp "$ROOT/build/switch/shadow.nro" "$ROOT/out/switch/fuzionfrenzy.nro"
fi
