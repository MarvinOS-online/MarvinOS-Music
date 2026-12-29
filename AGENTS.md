# Notes for coding agents (MarvinOS Music)

MarvinOS Music is an exploration tree for local music creation. Do **not**
fold it into `marvinos-desktop`. Do **not** add a LAN or TCP port. Do **not**
change File API, Whisper, or TTS contracts from this tree.

## Next step

Keep the Debian installer in this tree. Do not rebuild the ISO from this
repo, and do not ask ISO to stage the package until the owner asks.

## Desktop icon

The desktop app icon is [`artwork/marvinos-music.png`](artwork/marvinos-music.png).
The Debian installer must install that file as
`/usr/share/icons/hicolor/512x512/apps/marvinos-music.png`. The desktop
launcher `Icon=` must be `marvinos-music`.

Work on branch **`nextgen`** unless the owner asks otherwise.

## Cross-repo rule

When another MarvinOS repo must change, append a dated note to that repo's
working-tree `AGENTS.md` and tell the owner. Do not edit AIFS, ISO, umbrella,
or other sibling sources from this tree.

New sibling repos are linked from the public umbrella README only when the
project owner says so.

## Licensing — AGPLv3 + commercially permissible weights

**MarvinOS-authored** software in this tree is licensed under the **GNU Affero
General Public License v3 (AGPLv3)**. Selling support is allowed; commercial
use without a support contract is allowed.

The same model rule AIFS already uses applies here:

- Only commercially permissible weights (**Apache 2.0 / MIT / equivalent**)
- No Qwen Research / non-commercial weights
- No CC-BY-NC weights, including MusicGen and YuE2
- Revenue-capped community licenses (Stability AI Community License and
  similar) stay out of any future ship list

Keep a model card license check in [`docs/licensing.md`](docs/licensing.md)
before downloading or recommending a checkpoint.

## Runtime

- Local generation only. No cloud music APIs.
- Prefer the RTX-class GPU with the most free VRAM. Leave a live coding GPU
  hold alone.
- ACE-Step 1.5 wants Python 3.11 or 3.12. This host's system Python is 3.13;
  use `uv` and CPython 3.12 for that stack.
- Ollama on this host is the MarvinOS text/vision/embedding runtime. It does
  not generate music.
- The GTK frontend stays backend-neutral. Add a model by registering a
  worker in `src/marvinos_music/registry.py`. Do not teach the window
  ACE-Step-only fields.
- Workers speak JSON lines on stdin/stdout. Do not add a TCP or LAN port.

## Run

```bash
./scripts/setup-acestep.sh
./scripts/run-ui.sh
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Package

Build the Debian installer with `./packaging/marvinos-music/build-deb.sh`.
Keep the `.deb` in this tree. File API looks for `/opt/marvinos-music`.
The non-interactive command is documented in [`docs/file-api.md`](docs/file-api.md).

## Out of scope until the owner asks

- ISO staging, apt publishing
- New listen ports
- Shipping a model that fails the commercial-weight rule
