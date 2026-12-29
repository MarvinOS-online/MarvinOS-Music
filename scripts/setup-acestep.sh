#!/usr/bin/env bash
# Install ACE-Step 1.5 into vendor/ and a dedicated Python 3.12 venv.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="${ROOT}/vendor/ACE-Step-1.5"
VENV="${ROOT}/.venv-acestep"

mkdir -p "${ROOT}/vendor" "${ROOT}/checkpoints" "${ROOT}/outputs"

if [[ ! -d "${VENDOR}/.git" ]]; then
  git clone --depth 1 https://github.com/ACE-Step/ACE-Step-1.5.git "${VENDOR}"
else
  git -C "${VENDOR}" pull --ff-only || true
fi

if [[ ! -x "${VENV}/bin/python" ]]; then
  uv venv --python 3.12 "${VENV}"
fi

# ACE-Step's own project env is the supported install path.
(
  cd "${VENDOR}"
  UV_PROJECT_ENVIRONMENT="${VENV}" uv sync --python 3.12
)

echo "ACE-Step 1.5 is installed in ${VENV}"
echo "Checkpoints download on first generate."
