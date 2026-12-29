# File API music generator

MarvinOS Chat asks File API to create a song. File API runs this package as
the logged-in user. The generator does not open a listen port.

## Install

Install the Debian package from this tree:

```bash
sudo apt install ./dist/marvinos-music_*_amd64.deb
```

The package installs:

| Path | Purpose |
|---|---|
| `/opt/marvinos-music` | Runtime, ACE-Step source, and private Python 3.12 environment |
| `/opt/marvinos-music/vendor/ACE-Step-1.5/checkpoints` | ACE-Step weights, fetched at install |
| `/opt/marvinos-music/.venv-acestep/bin/python` | ACE-Step interpreter File API readiness looks for |
| `/usr/bin/marvinos-music` | Desktop launcher and non-interactive command |
| `/usr/share/applications/marvinos-music.desktop` | Desktop entry |
| `/usr/share/icons/hicolor/512x512/apps/marvinos-music.png` | Desktop icon |

No `generators.json` file is required. File API finds `/opt/marvinos-music`.
Package install runs `/usr/sbin/marvinos-music-fetch-models` when the
weights are missing. That download needs network access. The Debian archive
itself stays under the 10 GB `ar` member limit by leaving the weights out.

Generated songs are written under `~/Music/MarvinOS/` for the calling user.

## Readiness

```bash
/usr/bin/marvinos-music ready
```

On success the command prints one JSON object on stdout and exits 0:

```json
{"ok":true,"detail":"Ready to load acestep-v15-turbo with acestep-5Hz-lm-1.7B.","backend":"ace-step-1.5"}
```

If the generator cannot run, it exits non-zero. File API currently treats
the package as present when `/opt/marvinos-music/.venv-acestep/bin/python`
exists.

A coding GPU hold makes `ready` report that the GPU is busy. Missing
weights make `ready` report that the models are not installed.

## Command

File API should run this as the logged-in user:

```bash
/usr/bin/marvinos-music generate \
  --backend ace-step-1.5 \
  --caption "warm acoustic folk" \
  --lyrics "" \
  --duration 15 \
  --json
```

The current File API music client also works with the equivalent module
call, using working directory `/opt/marvinos-music`:

```bash
/usr/bin/python3 -m marvinos_music generate \
  --backend ace-step-1.5 \
  --caption "warm acoustic folk" \
  --lyrics "" \
  --duration 15 \
  --json
```

That module call needs `PYTHONPATH=/opt/marvinos-music/src` and
`MARVINOS_MUSIC_ROOT=/opt/marvinos-music`. `/usr/bin/marvinos-music` sets
those itself.

| Argument | Meaning |
|---|---|
| `--backend ace-step-1.5` | Use the installed ACE-Step backend |
| `--caption` | Style caption |
| `--lyrics` | Optional lyrics. Empty lets the planner draft them |
| `--duration` | Length in seconds. Values below 10 become 10. Values above 60 are accepted by this command; File API clamps Chat requests to 5–60 |
| `--json` | Write the machine result on stdout |

## JSON result

On success the command exits 0 and writes one JSON object on stdout, and
nothing else:

```json
{"path":"/home/USER/Music/MarvinOS/ace-step-text2music-YYYYMMDD-HHMMSS/SONG.wav","backend":"ace-step-1.5","task":"text2music","detail":"ACE-Step acestep-v15-turbo","meta":{"seed":1,"key":null,"dit":"acestep-v15-turbo","lm":"acestep-5Hz-lm-1.7B"}}
```

| Field | Meaning |
|---|---|
| `path` | Absolute path of the created audio file. The calling user can read it |
| `backend` | Backend id |
| `task` | Generation task |
| `detail` | Short status text |
| `meta` | Optional seed, key, and model names |

On failure the command exits non-zero, writes a short error on stderr, and
leaves stdout empty.

## Chat

After the package is installed, Chat can ask this computer to compose a
song. File API copies the generated file into `~/Music/MarvinOS/` if the
generator wrote it somewhere else. This package already writes there.
