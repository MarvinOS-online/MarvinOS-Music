#!/usr/bin/env python3
"""Tone stub backend. Lets the frontend be exercised without a music model."""

from __future__ import annotations

import math
import struct
import time
import wave
from pathlib import Path

from marvinos_music.paths import OUTPUT_DIR
from marvinos_music.protocol import BackendInfo, FieldSpec, GenerateRequest, GenerateResult, TaskSpec
from marvinos_music.runner import worker_loop


def describe() -> BackendInfo:
    return BackendInfo(
        id="stub",
        title="Tone stub",
        ready=True,
        ready_detail="Writes a short sine tone so the frontend can be tested.",
        license="none",
        notes="UI fixture only. Not a music model.",
        tasks=[
            TaskSpec(id="text2music", label="Lyrics to song"),
            TaskSpec(id="cover", label="Cover / restyle", needs_source=True),
            TaskSpec(id="repaint", label="Repaint / continue", needs_source=True),
        ],
        fields=[
            FieldSpec(
                id="caption",
                label="Style caption",
                kind="multiline",
                placeholder="warm piano ballad",
            ),
            FieldSpec(
                id="lyrics",
                label="Lyrics",
                kind="multiline",
                placeholder="[Verse]\n...",
            ),
            FieldSpec(
                id="duration",
                label="Duration (seconds)",
                kind="number",
                default=4,
                minimum=1,
                maximum=12,
                step=1,
            ),
            FieldSpec(
                id="src_audio",
                label="Source audio",
                kind="file",
                tasks=["cover", "repaint"],
            ),
        ],
    )


def generate(request: GenerateRequest) -> GenerateResult:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    duration = float(request.values.get("duration") or 4)
    duration = max(1.0, min(duration, 12.0))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = OUTPUT_DIR / f"stub-{request.task}-{stamp}.wav"
    path = path.resolve()
    _write_tone(path, duration)
    caption = str(request.values.get("caption") or "").strip()
    detail = f"Stub tone for {request.task}"
    if caption:
        detail += f": {caption}"
    return GenerateResult(
        path=str(path),
        backend="stub",
        task=request.task,
        detail=detail,
        meta={"duration": duration},
    )


def _write_tone(path: Path, duration: float) -> None:
    sample_rate = 44100
    freq = 440.0
    with wave.open(str(path), "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        frames = bytearray()
        for index in range(int(sample_rate * duration)):
            sample = int(12000 * math.sin(2 * math.pi * freq * index / sample_rate))
            frames += struct.pack("<h", sample)
        handle.writeframes(frames)


if __name__ == "__main__":
    worker_loop(describe, generate)
