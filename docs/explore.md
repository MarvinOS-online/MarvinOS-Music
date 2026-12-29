# Exploration plan

This repo is a survey plus a backend-neutral frontend. Current state:

1. GTK frontend and stub backend are in place.
2. ACE-Step 1.5 is installed with `./scripts/setup-acestep.sh`.
3. Open `./scripts/run-ui.sh` or generate from the CLI.
4. Checkpoints are downloaded. The first lyrics-to-song clip waits until
   the coding GPU hold is gone.
5. On that clip, try cover and a short repaint/continue pass.
6. After those ACE-Step smokes, compare YuE v1 or HeartMuLa by adding
   another backend worker.

Keep downloads and outputs out of git (`.gitignore` already covers
`checkpoints/`, `models/`, `outputs/`, and audio files).

Do not add a network service. Command-line generation is enough for this
stage.
