"""Start a backend worker and speak the JSON-line protocol."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from marvinos_music.paths import REPO_ROOT, SRC_DIR
from marvinos_music.protocol import BackendInfo, GenerateRequest, GenerateResult
from marvinos_music.registry import BackendSpec, get_backend


class BackendError(RuntimeError):
    pass


class BackendProcess:
    def __init__(self, spec: BackendSpec) -> None:
        self.spec = spec
        self._proc: subprocess.Popen[str] | None = None
        self._next_id = 1
        self._stderr_lines: list[str] = []
        self._stderr_thread: threading.Thread | None = None

    def start(self) -> None:
        if self._proc is not None:
            return
        python = self.spec.python
        if not python.exists():
            hint = self.spec.setup_hint or f"Missing interpreter {python}"
            raise BackendError(hint)
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["MARVINOS_MUSIC_ROOT"] = str(REPO_ROOT)
        pythonpath = [str(SRC_DIR)]
        if env.get("PYTHONPATH"):
            pythonpath.append(env["PYTHONPATH"])
        env["PYTHONPATH"] = os.pathsep.join(pythonpath)
        if env.get("CUDA_VISIBLE_DEVICES") == "":
            env.pop("CUDA_VISIBLE_DEVICES", None)
        self._stderr_lines = []
        self._proc = subprocess.Popen(
            [str(python), str(self.spec.worker)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=str(REPO_ROOT),
            env=env,
        )
        self._stderr_thread = threading.Thread(target=self._drain_stderr, daemon=True)
        self._stderr_thread.start()

    def _drain_stderr(self) -> None:
        proc = self._proc
        if proc is None or proc.stderr is None:
            return
        for line in proc.stderr:
            self._stderr_lines.append(line)
            if len(self._stderr_lines) > 200:
                self._stderr_lines = self._stderr_lines[-100:]

    def _stderr_text(self) -> str:
        return "".join(self._stderr_lines).strip()

    def close(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.poll() is None and proc.stdin:
                proc.stdin.write(json.dumps({"id": 0, "op": "shutdown"}) + "\n")
                proc.stdin.flush()
                proc.wait(timeout=5)
        except Exception:
            proc.kill()
            proc.wait(timeout=5)
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                stream.close()

    def describe(self) -> BackendInfo:
        payload = self._call("describe")
        return BackendInfo.from_dict(payload["backend"])

    def generate(self, request: GenerateRequest) -> GenerateResult:
        payload = self._call("generate", {"request": request.to_dict()})
        return GenerateResult.from_dict(payload["result"])

    def _call(self, op: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        self.start()
        assert self._proc is not None
        if self._proc.poll() is not None:
            raise BackendError(self._stderr_text() or f"{self.spec.id} worker exited")
        msg_id = self._next_id
        self._next_id += 1
        message = {"id": msg_id, "op": op}
        if extra:
            message.update(extra)
        assert self._proc.stdin is not None
        assert self._proc.stdout is not None
        self._proc.stdin.write(json.dumps(message) + "\n")
        self._proc.stdin.flush()
        while True:
            line = self._proc.stdout.readline()
            if not line:
                raise BackendError(self._stderr_text() or f"{self.spec.id} worker closed")
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if payload.get("id") != msg_id:
                continue
            if not payload.get("ok"):
                raise BackendError(str(payload.get("error") or "backend error"))
            return payload


def describe_backend(backend_id: str) -> BackendInfo:
    proc = BackendProcess(get_backend(backend_id))
    try:
        return proc.describe()
    finally:
        proc.close()


def generate_with(backend_id: str, request: GenerateRequest) -> GenerateResult:
    proc = BackendProcess(get_backend(backend_id))
    try:
        return proc.generate(request)
    finally:
        proc.close()


def worker_loop(describe, generate) -> None:
    """Shared worker stdin/stdout loop.

    Model runtimes often print to stdout. Keep that off the JSON-line
    protocol by sending library output to stderr.
    """
    protocol_out = sys.stdout
    sys.stdout = sys.stderr
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError as exc:
            _reply(protocol_out, 0, False, error=f"invalid json: {exc}")
            continue
        msg_id = message.get("id", 0)
        op = message.get("op")
        try:
            if op == "shutdown":
                _reply(protocol_out, msg_id, True)
                return
            if op == "describe":
                _reply(protocol_out, msg_id, True, backend=describe().to_dict())
                continue
            if op == "generate":
                request = GenerateRequest.from_dict(message.get("request") or {})
                result = generate(request)
                _reply(protocol_out, msg_id, True, result=result.to_dict())
                continue
            _reply(protocol_out, msg_id, False, error=f"unknown op {op!r}")
        except Exception as exc:
            _reply(protocol_out, msg_id, False, error=str(exc))


def _reply(protocol_out, msg_id: Any, ok: bool, **payload: Any) -> None:
    body = {"id": msg_id, "ok": ok}
    body.update(payload)
    protocol_out.write(json.dumps(body) + "\n")
    protocol_out.flush()
