#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
docker run --rm -v "$ROOT":/work -w /work "${FF_IMAGE:-devkitpro/devkita64:20260219}" "$@"
