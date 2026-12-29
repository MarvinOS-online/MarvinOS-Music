#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"
unset CUDA_VISIBLE_DEVICES || true
exec python3 -m marvinos_music ui "$@"
