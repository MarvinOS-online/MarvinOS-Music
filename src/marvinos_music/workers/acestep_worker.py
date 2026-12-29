#!/usr/bin/env python3
"""ACE-Step 1.5 backend worker.

Runs in .venv-acestep. The GTK frontend never imports ACE-Step.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("MARVINOS_MUSIC_ROOT") or Path(__file__).resolve().parents[3])
SRC = ROOT / "src"
VENDOR = ROOT / "vendor" / "ACE-Step-1.5"
for path in (str(SRC), str(VENDOR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from marvinos_music.gpu import coding_hold_active, prefer_compute_gpu
from marvinos_music.paths import CHECKPOINT_DIR, OUTPUT_DIR, user_cache_dir
from marvinos_music.protocol import BackendInfo, FieldSpec, GenerateRequest, GenerateResult, TaskSpec
from marvinos_music.runner import worker_loop

_DIT = None
_LM = None
_DIT_NAME = os.environ.get("MARVINOS_ACESTEP_DIT", "acestep-v15-turbo")
_LM_NAME = os.environ.get("MARVINOS_ACESTEP_LM", "acestep-5Hz-lm-1.7B")
_CHECKPOINT_DIR = CHECKPOINT_DIR


def _prepare_runtime() -> None:
    prefer_compute_gpu()
    cache = user_cache_dir()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("ACESTEP_PROJECT_ROOT", str(VENDOR))
    os.environ.setdefault("ACESTEP_CHECKPOINTS_DIR", str(_CHECKPOINT_DIR))
    os.environ.setdefault("HF_HOME", str(cache / "huggingface"))
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    marker = _CHECKPOINT_DIR / _DIT_NAME / "model.safetensors"
    if marker.is_file():
        os.environ.setdefault("HF_HUB_OFFLINE", "1")


_prepare_runtime()


def describe() -> BackendInfo:
    ready, detail = _ready_state()
    return BackendInfo(
        id="ace-step-1.5",
        title="ACE-Step 1.5",
        ready=ready,
        ready_detail=detail,
        license="MIT",
        notes="Lyrics-to-song with cover and repaint follow-up. Base DiT is needed for extract/lego/complete.",
        tasks=[
            TaskSpec(
                id="text2music",
                label="Lyrics to song",
                help="Caption plus lyrics. Use [Instrumental] for a section with no vocals.",
            ),
            TaskSpec(
                id="cover",
                label="Cover / restyle",
                needs_source=True,
                help="Restyle a source track. Lyrics may stay or change.",
            ),
            TaskSpec(
                id="repaint",
                label="Repaint / continue",
                needs_source=True,
                help="Rewrite a 3–90 second window, or continue from the edges.",
            ),
        ],
        fields=[
            FieldSpec(
                id="caption",
                label="Style caption",
                kind="multiline",
                placeholder="indie folk, warm female vocal, acoustic guitar",
                help="Overall style, mood, instruments, and vocal character.",
            ),
            FieldSpec(
                id="lyrics",
                label="Lyrics",
                kind="multiline",
                placeholder="[Verse]\n...\n[Chorus]\n...",
                help="Sung words and structure tags. Leave blank to let the planner draft lyrics.",
            ),
            FieldSpec(
                id="duration",
                label="Duration (seconds)",
                kind="number",
                default=30,
                minimum=10,
                maximum=240,
                step=1,
                optional=True,
            ),
            FieldSpec(
                id="bpm",
                label="BPM",
                kind="number",
                optional=True,
                minimum=30,
                maximum=300,
                step=1,
            ),
            FieldSpec(
                id="keyscale",
                label="Key",
                kind="text",
                optional=True,
                placeholder="C Major",
            ),
            FieldSpec(
                id="vocal_language",
                label="Vocal language",
                kind="choice",
                default="en",
                choices=["unknown", "en", "zh", "ja", "ko", "es", "fr", "de", "pt", "it"],
            ),
            FieldSpec(
                id="instrumental",
                label="Instrumental",
                kind="bool",
                default=False,
            ),
            FieldSpec(
                id="thinking",
                label="Planner LM",
                kind="bool",
                default=True,
                tasks=["text2music"],
                help="Use the 5Hz LM to plan metadata and audio codes.",
            ),
            FieldSpec(
                id="seed",
                label="Seed",
                kind="number",
                optional=True,
                minimum=-1,
                maximum=2_147_483_647,
                step=1,
                help="Leave empty or -1 for a random seed.",
            ),
            FieldSpec(
                id="src_audio",
                label="Source audio",
                kind="file",
                tasks=["cover", "repaint"],
            ),
            FieldSpec(
                id="audio_cover_strength",
                label="Cover strength",
                kind="number",
                default=0.8,
                minimum=0.0,
                maximum=1.0,
                step=0.05,
                tasks=["cover"],
            ),
            FieldSpec(
                id="repainting_start",
                label="Repaint start (seconds)",
                kind="number",
                default=0,
                minimum=0,
                maximum=600,
                step=0.5,
                tasks=["repaint"],
            ),
            FieldSpec(
                id="repainting_end",
                label="Repaint end (seconds)",
                kind="number",
                default=-1,
                minimum=-1,
                maximum=600,
                step=0.5,
                tasks=["repaint"],
                help="-1 means the end of the source audio.",
            ),
        ],
    )


def generate(request: GenerateRequest) -> GenerateResult:
    ready, detail = _ready_state()
    if not ready:
        raise RuntimeError(detail)
    _ensure_loaded()

    from acestep.inference import GenerationConfig, GenerationParams, generate_music

    values = request.values
    task = request.task or "text2music"
    src_audio = str(values.get("src_audio") or "").strip() or None
    if task in {"cover", "repaint"} and not src_audio:
        raise RuntimeError("This task needs a source audio file.")

    duration = values.get("duration")
    bpm = values.get("bpm")
    seed = values.get("seed")
    params = GenerationParams(
        task_type=task,
        caption=str(values.get("caption") or ""),
        lyrics=str(values.get("lyrics") or ""),
        instrumental=bool(values.get("instrumental")),
        vocal_language=str(values.get("vocal_language") or "unknown"),
        bpm=int(bpm) if bpm not in (None, "") else None,
        keyscale=str(values.get("keyscale") or ""),
        duration=_clamp_duration(duration),
        thinking=bool(values.get("thinking", True)),
        seed=int(seed) if seed not in (None, "", -1, "-1") else -1,
        src_audio=src_audio,
        audio_cover_strength=float(values.get("audio_cover_strength") or 0.8),
        repainting_start=float(values.get("repainting_start") or 0.0),
        repainting_end=float(values.get("repainting_end") if values.get("repainting_end") not in (None, "") else -1),
        inference_steps=8 if "turbo" in _DIT_NAME else 50,
        shift=3.0 if "turbo" in _DIT_NAME else 1.0,
    )
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    save_dir = OUTPUT_DIR / f"ace-step-{task}-{stamp}"
    save_dir.mkdir(parents=True, exist_ok=True)
    config = GenerationConfig(
        batch_size=1,
        audio_format="wav",
        use_random_seed=params.seed < 0,
        seeds=None if params.seed < 0 else [params.seed],
    )
    result = generate_music(_DIT, _LM, params, config, save_dir=str(save_dir))
    if not result.success:
        raise RuntimeError(result.error or "ACE-Step generation failed")
    if not result.audios:
        raise RuntimeError("ACE-Step returned no audio")
    audio = result.audios[0]
    path = str(Path(audio.get("path") or "").resolve())
    if not path or path == ".":
        raise RuntimeError("ACE-Step result had no output path")
    return GenerateResult(
        path=path,
        backend="ace-step-1.5",
        task=task,
        detail=f"ACE-Step {_DIT_NAME}",
        meta={
            "seed": (audio.get("params") or {}).get("seed"),
            "key": audio.get("key"),
            "dit": _DIT_NAME,
            "lm": _LM_NAME,
        },
    )


def _ready_state() -> tuple[bool, str]:
    if not VENDOR.exists():
        return False, "ACE-Step is not installed."
    try:
        import acestep  # noqa: F401
    except Exception as exc:
        return False, f"ACE-Step import failed: {exc}"
    marker = _CHECKPOINT_DIR / _DIT_NAME / "model.safetensors"
    if not marker.is_file():
        return False, "ACE-Step models are not installed."
    held, detail = coding_hold_active()
    if held:
        return False, detail + ". Wait until the coding session ends."
    return True, f"Ready to load {_DIT_NAME} with {_LM_NAME}."


def _ensure_loaded() -> None:
    global _DIT, _LM
    if _DIT is not None and _LM is not None:
        return
    import torch
    from acestep.handler import AceStepHandler
    from acestep.llm_inference import LLMHandler

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available for ACE-Step.")
    device = "cuda"
    if not _CHECKPOINT_DIR.exists():
        _CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)

    dit = AceStepHandler()
    dit_status, dit_ok = dit.initialize_service(
        project_root=str(VENDOR),
        config_path=_DIT_NAME,
        device=device,
    )
    if not dit_ok:
        raise RuntimeError(dit_status or "ACE-Step DiT failed to load")
    lm = LLMHandler()
    lm_status, lm_ok = lm.initialize(
        checkpoint_dir=str(_CHECKPOINT_DIR),
        lm_model_path=_LM_NAME,
        backend=os.environ.get("MARVINOS_ACESTEP_LM_BACKEND", "pt"),
        device=device,
    )
    if not lm_ok:
        raise RuntimeError(lm_status or "ACE-Step LM failed to load")
    _DIT = dit
    _LM = lm


def _clamp_duration(duration) -> float:
    if duration in (None, ""):
        return -1.0
    seconds = float(duration)
    if seconds < 0:
        return -1.0
    return max(10.0, min(seconds, 240.0))


if __name__ == "__main__":
    worker_loop(describe, generate)
