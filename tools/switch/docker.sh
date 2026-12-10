#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
docker run --rm -v "$ROOT":/work -w /work "${TMNT_IMAGE:-devkitpro/devkita64:20260219}" "$@"
