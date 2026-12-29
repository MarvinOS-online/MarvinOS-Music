"""GPU occupancy checks. Leave a live coding hold alone."""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
from pathlib import Path


def coding_hold_active() -> tuple[bool, str]:
    sock_path = Path("/run/marvinos/file-api.sock")
    token_path = Path("/etc/marvinos/local-api.token")
    if not sock_path.exists() or not token_path.exists():
        return False, ""

    class UnixHTTP(http.client.HTTPConnection):
        def __init__(self, path: str) -> None:
            super().__init__("localhost")
            self.path = path

        def connect(self) -> None:
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.connect(self.path)

    try:
        conn = UnixHTTP(str(sock_path))
        conn.request(
            "GET",
            "/gpu/session",
            headers={"x-marvinos-token": token_path.read_text(encoding="utf-8").strip()},
        )
        resp = conn.getresponse()
        payload = json.loads(resp.read().decode("utf-8", "replace") or "{}")
    except OSError:
        return False, ""

    if not payload.get("active"):
        return False, ""
    owner = str(payload.get("owner") or "")
    reason = str(payload.get("reason") or "")
    if owner in {"marvinos-coder", "marvinos-coder-dev"}:
        detail = f"GPU is held by {owner}"
        if reason:
            detail += f" ({reason})"
        return True, detail
    return False, ""


def prefer_compute_gpu() -> None:
    """Pin CUDA to a supported NVIDIA GPU before torch enumerates devices."""
    if os.environ.get("CUDA_VISIBLE_DEVICES") not in (None, ""):
        return
    smi = "/usr/bin/nvidia-smi" if Path("/usr/bin/nvidia-smi").exists() else "nvidia-smi"
    try:
        listing = subprocess.check_output(
            [
                smi,
                "--query-gpu=uuid,memory.free,compute_cap,name",
                "--format=csv,noheader,nounits",
            ],
            text=True,
        )
    except Exception:
        return

    chosen = ""
    chosen_free = -1.0
    fallback = ""
    fallback_free = -1.0
    for line in listing.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 4:
            continue
        uuid, free_raw, cap_raw, _name = parts[0], parts[1], parts[2], ",".join(parts[3:])
        try:
            free = float(free_raw)
        except ValueError:
            continue
        if free > fallback_free:
            fallback = uuid
            fallback_free = free
        try:
            major = int(str(cap_raw).split(".", 1)[0])
        except ValueError:
            major = 0
        if major >= 7 and free > chosen_free:
            chosen = uuid
            chosen_free = free
    target = chosen or fallback
    if target:
        os.environ["CUDA_VISIBLE_DEVICES"] = target
