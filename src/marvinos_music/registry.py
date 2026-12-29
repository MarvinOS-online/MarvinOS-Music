"""Registered music backends.

Add a backend by appending one record here and providing a worker that
speaks the JSON-line protocol in runner.py. The frontend reads the worker
description and does not hard-code model fields.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from marvinos_music.paths import ACESTEP_VENV_PYTHON, PACKAGE_DIR


@dataclass(frozen=True)
class BackendSpec:
    id: str
    title: str
    python: Path
    worker: Path
    setup_hint: str = ""


def backends() -> list[BackendSpec]:
    workers = PACKAGE_DIR / "workers"
    return [
        BackendSpec(
            id="stub",
            title="Tone stub",
            python=Path(sys.executable),
            worker=workers / "stub_worker.py",
        ),
        BackendSpec(
            id="ace-step-1.5",
            title="ACE-Step 1.5",
            python=ACESTEP_VENV_PYTHON if ACESTEP_VENV_PYTHON.exists() else Path(sys.executable),
            worker=workers / "acestep_worker.py",
            setup_hint="ACE-Step environment is missing.",
        ),
    ]


def get_backend(backend_id: str) -> BackendSpec:
    for spec in backends():
        if spec.id == backend_id:
            return spec
    known = ", ".join(spec.id for spec in backends())
    raise KeyError(f"Unknown backend {backend_id!r}. Known: {known}")
