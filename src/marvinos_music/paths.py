"""Repo and runtime paths."""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
SRC_DIR = PACKAGE_DIR.parent
_CHECKOUT_ROOT = SRC_DIR.parent
INSTALLED_ROOT = Path("/opt/marvinos-music")


def _detect_root() -> Path:
    configured = (os.environ.get("MARVINOS_MUSIC_ROOT") or "").strip()
    if configured:
        return Path(configured)
    if PACKAGE_DIR == INSTALLED_ROOT / "src" / "marvinos_music":
        return INSTALLED_ROOT
    return _CHECKOUT_ROOT


REPO_ROOT = _detect_root()
VENDOR_DIR = REPO_ROOT / "vendor"
ACESTEP_ROOT = VENDOR_DIR / "ACE-Step-1.5"
ACESTEP_VENV_PYTHON = REPO_ROOT / ".venv-acestep" / "bin" / "python"
CHECKPOINT_DIR = ACESTEP_ROOT / "checkpoints"


def output_dir() -> Path:
    configured = (os.environ.get("MARVINOS_MUSIC_OUTPUT") or "").strip()
    if configured:
        return Path(configured)
    if REPO_ROOT == INSTALLED_ROOT:
        return Path.home() / "Music" / "MarvinOS"
    return REPO_ROOT / "outputs"


OUTPUT_DIR = output_dir()


def user_cache_dir() -> Path:
    return Path.home() / ".cache" / "marvinos-music"
