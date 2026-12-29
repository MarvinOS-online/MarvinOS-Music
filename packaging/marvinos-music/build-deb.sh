#!/usr/bin/env bash
# Build marvinos-music as a local .deb.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PKG_NAME="marvinos-music"
VERSION="${MARVINOS_MUSIC_VERSION:-$(date +%Y.%m.%d.%H%M)}"
ARCH="$(dpkg --print-architecture)"
OUT_DIR="${ROOT}/dist"
STAGE="${OUT_DIR}/stage-${PKG_NAME}"
VENDOR_SRC="${ROOT}/vendor/ACE-Step-1.5"
VENV_SRC="${ROOT}/.venv-acestep"
PREFIX="${STAGE}/opt/${PKG_NAME}"

if [[ ! -d "${VENDOR_SRC}/acestep" ]]; then
  echo "ACE-Step source is missing. Run scripts/setup-acestep.sh first." >&2
  exit 1
fi
if [[ ! -x "${VENV_SRC}/bin/python" ]]; then
  echo "ACE-Step environment is missing. Run scripts/setup-acestep.sh first." >&2
  exit 1
fi

PYTHON_REAL="$(readlink -f "${VENV_SRC}/bin/python")"
PYTHON_HOME="$(dirname "$(dirname "${PYTHON_REAL}")")"
if [[ ! -x "${PYTHON_HOME}/bin/python3.12" ]]; then
  echo "Bundled CPython 3.12 was not found next to ${PYTHON_REAL}" >&2
  exit 1
fi

rm -rf "${STAGE}"
mkdir -p \
  "${PREFIX}/src/marvinos_music" \
  "${PREFIX}/vendor" \
  "${PREFIX}/python" \
  "${STAGE}/usr/bin" \
  "${STAGE}/usr/sbin" \
  "${STAGE}/usr/share/applications" \
  "${STAGE}/usr/share/icons/hicolor/512x512/apps" \
  "${STAGE}/usr/share/doc/${PKG_NAME}" \
  "${STAGE}/DEBIAN" \
  "${OUT_DIR}"
chmod 0755 "${STAGE}"

echo "copying runtime"
cp -a "${ROOT}/src/marvinos_music/." "${PREFIX}/src/marvinos_music/"
find "${PREFIX}/src" -type d -name '__pycache__' -prune -exec rm -rf {} +
cp -a "${PYTHON_HOME}/." "${PREFIX}/python/"

echo "copying ACE-Step source and checkpoints"
mkdir -p "${PREFIX}/vendor/ACE-Step-1.5"
# Keep the model runtime and weights. Leave git metadata and caches behind.
tar -C "${VENDOR_SRC}" \
  --exclude='.git' \
  --exclude='.venv' \
  --exclude='checkpoints' \
  --exclude='**/__pycache__' \
  -cf - . | tar -C "${PREFIX}/vendor/ACE-Step-1.5" -xf -
mkdir -p "${PREFIX}/vendor/ACE-Step-1.5/checkpoints"

echo "copying ACE-Step environment"
cp -a "${VENV_SRC}" "${PREFIX}/.venv-acestep"

echo "relocating interpreter and editable ACE-Step paths"
PREFIX="${PREFIX}" PKG_NAME="${PKG_NAME}" ROOT="${ROOT}" VENV_SRC="${VENV_SRC}" python3 - <<'PY'
import os
from pathlib import Path

prefix = Path(os.environ["PREFIX"])
opt = Path("/opt") / os.environ["PKG_NAME"]
root = Path(os.environ["ROOT"])
venv_src = Path(os.environ["VENV_SRC"])
venv = prefix / ".venv-acestep"
pyvenv = venv / "pyvenv.cfg"
text = pyvenv.read_text(encoding="utf-8")
lines = []
for line in text.splitlines():
    if line.startswith("home ="):
        lines.append(f"home = {opt}/python/bin")
    else:
        lines.append(line)
pyvenv.write_text("\n".join(lines) + "\n", encoding="utf-8")

for name in ("python", "python3", "python3.12"):
    target = venv / "bin" / name
    if target.exists() or target.is_symlink():
        target.unlink()
(venv / "bin" / "python").symlink_to(opt / "python" / "bin" / "python3.12")
(venv / "bin" / "python3").symlink_to("python")
(venv / "bin" / "python3.12").symlink_to("python")

old_roots = [
    str(root / ".venv-acestep" / "bin" / "python"),
    str(venv_src / "bin" / "python"),
]
new_python = f"{opt}/.venv-acestep/bin/python"
for script in (venv / "bin").iterdir():
    if not script.is_file() or script.is_symlink():
        continue
    try:
        data = script.read_bytes()
    except OSError:
        continue
    if not data.startswith(b"#!"):
        continue
    text = data.decode("utf-8", "replace")
    first, _, rest = text.partition("\n")
    changed = first
    for old in old_roots:
        if old in changed:
            changed = "#!" + new_python
            break
    if changed != first:
        script.write_text(changed + "\n" + rest, encoding="utf-8")

pth = venv / "lib" / "python3.12" / "site-packages" / "_editable_impl_ace_step.pth"
if pth.exists():
    pth.write_text(str(opt / "vendor" / "ACE-Step-1.5") + "\n", encoding="utf-8")
direct = venv / "lib" / "python3.12" / "site-packages" / "ace_step-1.5.0.dist-info" / "direct_url.json"
if direct.exists():
    direct.write_text(
        '{"url":"file:///opt/' + os.environ["PKG_NAME"] + '/vendor/ACE-Step-1.5","dir_info":{"editable":true}}\n',
        encoding="utf-8",
    )
PY

install -m 0755 "${ROOT}/packaging/marvinos-music/marvinos-music" "${STAGE}/usr/bin/marvinos-music"
install -m 0755 "${ROOT}/packaging/marvinos-music/marvinos-music-fetch-models" \
  "${STAGE}/usr/sbin/marvinos-music-fetch-models"
install -m 0644 "${ROOT}/packaging/marvinos-music/marvinos-music.desktop" \
  "${STAGE}/usr/share/applications/marvinos-music.desktop"
install -m 0644 "${ROOT}/LICENSE" "${STAGE}/usr/share/doc/${PKG_NAME}/copyright"
install -m 0644 "${ROOT}/AS-IS.txt" "${STAGE}/usr/share/doc/${PKG_NAME}/AS-IS.txt"
install -m 0644 "${ROOT}/README.md" "${STAGE}/usr/share/doc/${PKG_NAME}/README.md"
install -m 0644 "${ROOT}/docs/file-api.md" "${STAGE}/usr/share/doc/${PKG_NAME}/file-api.md"

if command -v convert >/dev/null 2>&1; then
  convert "${ROOT}/artwork/marvinos-music.png" -resize 512x512 -background none -gravity center -extent 512x512 \
    "${STAGE}/usr/share/icons/hicolor/512x512/apps/marvinos-music.png"
else
  install -m 0644 "${ROOT}/artwork/marvinos-music.png" \
    "${STAGE}/usr/share/icons/hicolor/512x512/apps/marvinos-music.png"
fi

INSTALLED_SIZE="$(du -sk "${STAGE}/opt" "${STAGE}/usr" | awk '{sum+=$1} END {print sum}')"
cat > "${STAGE}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: sound
Priority: optional
Architecture: ${ARCH}
Maintainer: MarvinOS <https://github.com/MarvinOS-online>
Homepage: https://github.com/MarvinOS-online/MarvinOS-Music
Installed-Size: ${INSTALLED_SIZE}
Depends: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1
Recommends: mpv | ffmpeg
Description: MarvinOS local music generator
 Create songs from a caption and lyrics with a local ACE-Step model.
 The desktop window and the File API command stay on this computer.
EOF

cat > "${STAGE}/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -q /usr/share/icons/hicolor || true
fi
if [ -x /usr/sbin/marvinos-music-fetch-models ]; then
  /usr/sbin/marvinos-music-fetch-models
fi
exit 0
EOF
chmod 0755 "${STAGE}/DEBIAN/postinst"

find "${STAGE}" -type d -exec chmod 0755 {} \;
DEB="${OUT_DIR}/${PKG_NAME}_${VERSION}_${ARCH}.deb"
echo "building ${DEB}"
# The staged runtime is large. Keep dpkg-deb temp files off a small /tmp.
mkdir -p "${OUT_DIR}/tmp"
TMPDIR="${OUT_DIR}/tmp" dpkg-deb --root-owner-group -Zgzip --build "${STAGE}" "${DEB}"
rm -rf "${STAGE}"
echo "built ${DEB}"
