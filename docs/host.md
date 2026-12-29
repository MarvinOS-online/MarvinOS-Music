# Host capability

Probed 2026-12-28 on the MarvinOS development machine used for this
exploration. Re-run `./scripts/probe-host.sh` for a fresh snapshot.

## Hardware

| Item | Value |
|---|---|
| CPU | 32 threads |
| RAM | 62 GiB system memory, 31 GiB swap |
| Disk | Hundreds of GiB free on the root filesystem |
| GPU 0 | NVIDIA GeForce GTX 1080, 8 GiB, compute capability 6.1, drives the display |
| GPU 1 | NVIDIA GeForce RTX 3090, 24 GiB, compute capability 8.6 |
| Driver | NVIDIA 580.196.11, CUDA reported as 13.0 |

The RTX 3090 is the card that can run current music models.
The GTX 1080 is Pascal: no bfloat16, 8 GiB, and already used by the desktop.

At the first probe the 3090 held `ornith-1.5:9b` with about 16 GiB free.
A later check during a coding evaluation showed `qwen3.8:27b` resident and
only about 4 GiB free. A File API GPU lease owned by `marvinos-coder-dev`
was active then. The hold later lifted long enough to install ACE-Step 1.5
and download its checkpoints, then returned before a clip was generated.
Music GPU experiments should wait until that hold ends.

## Software already present

| Tool | Status |
|---|---|
| Python | 3.13.5 system; `uv` can provide 3.12 (ACE-Step wants 3.11–3.12) |
| Ollama | 0.40.23 |
| Installed Ollama models | `qwen2.5:1.5b`, `qwen2.5:7b`, `qwen3-embedding:0.6b`, `qwen3-vl:4b`, plus coder/eval models |
| FFmpeg | Installed |
| PyTorch | Installed in this repo's `.venv` as `2.11.0+cu128` for exploration |
| FluidSynth / DAWs | Not installed; Debian packages exist |
| Hugging Face CLI | `hf` is on PATH and logged in |

Ollama here is the MarvinOS language/vision/embedding runtime. It does not
generate music on this install.

## What can run

**Music.** ACE-Step 1.5 is the first model to try. It takes a style caption
and lyrics, and the authors report a full song in under 10 seconds on an
RTX 3090. DiT-only mode is under 4 GB VRAM. The 3090 can also hold the
larger ACE-Step LM and XL DiT combinations when the card is otherwise free.
YuE v1 and HeartMuLa are Apache-2.0 follow-ups with heavier runtimes.

**The GTX 1080.** Current PyTorch CUDA 12.8 wheels do not support compute
capability 6.1. This card cannot run the exploration venv. It remains the
display GPU.

**PyTorch device order.** `nvidia-smi` lists the 1080 as GPU 0 and the 3090
as GPU 1. This PyTorch build enumerates the 3090 first. Always select the
3090 by name or by `CUDA_VISIBLE_DEVICES` after checking
`torch.cuda.get_device_name`.

## Constraints

- Do not unload a live coding GPU hold to make room for a music test.
- System RAM was under pressure at probe time; large model loads should
  wait until swap is healthier.
- A one-second WAV probe confirmed this host can write playable audio with
  the Python standard library and FFmpeg.
- ACE-Step 1.5 checkpoints are in `vendor/ACE-Step-1.5/checkpoints`.
  First generate still needs the 3090 free of the coding hold.
- This tree must not add a listen port or call cloud generation APIs.
