# MarvinOS Music

Exploration repository for **local music creation** on MarvinOS hardware.

This tree builds the MarvinOS Music package. It records which models the
project's licensing rules allow, and how to try those models without
disturbing the rest of the AI stack.

MarvinOS-authored code here is **AGPLv3**. Third-party models keep their own
licenses. See [AS-IS.txt](AS-IS.txt).

## Licensing rule used here

MarvinOS already ships only commercially permissible model weights
(Apache 2.0 / equivalent). This exploration uses the same bar:

- Allowed to evaluate for a future product: MIT or Apache-2.0 weights
- Out: non-commercial weights, Qwen Research licenses, and revenue-capped
  community licenses

Full survey: [docs/licensing.md](docs/licensing.md).

## This machine

See [docs/host.md](docs/host.md). Short version: two NVIDIA GPUs, an RTX 3090
with 24 GB for model work, and a GTX 1080 driving the display.

## Frontend and backend

The GTK frontend talks to a backend worker through a small JSON-line
protocol. The form is built from the backend description, so a later model
can be added without rewriting the window. See
[docs/architecture.md](docs/architecture.md).

```bash
./scripts/setup-acestep.sh
./scripts/run-ui.sh
```

CLI:

```bash
PYTHONPATH=src python3 -m marvinos_music backends
PYTHONPATH=src python3 -m marvinos_music describe --backend ace-step-1.5
PYTHONPATH=src python3 -m marvinos_music generate --backend stub --caption "test" --duration 2
PYTHONPATH=src python3 -m marvinos_music generate --backend ace-step-1.5 --caption "warm acoustic folk" --lyrics "[Verse]
..." --duration 10
```
The ACE-Step command needs a supported NVIDIA GPU free of a coding GPU hold.

## Debian package

```bash
./packaging/marvinos-music/build-deb.sh
sudo apt install ./dist/marvinos-music_*_amd64.deb
/usr/bin/marvinos-music ready
```

File API and Chat use the command in [docs/file-api.md](docs/file-api.md).
Install fetches the ACE-Step weights if they are not already present.

## Probe

```bash
./scripts/probe-host.sh
```

## First candidates

| Task | Model | License | Why it fits |
|---|---|---|---|
| Lyrics-to-song, plus cover / repaint / continue | ACE-Step 1.5 | MIT | Caption + lyrics in; songs up to 10 minutes; follow-up edits on the same stack |
| Lyrics-to-song | YuE v1 | Apache-2.0 | Commercial weights; heavier than ACE-Step |
| Lyrics-to-song | HeartMuLa-oss-3B | Apache-2.0 | 3B song model; codec is a separate download |

Do not use MusicGen, YuE2, or Stable Audio weights under the commercial-weight
rule.
