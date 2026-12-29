# Frontend and backend split

The exploration app has two parts.

## Frontend

`scripts/run-ui.sh` opens a GTK window. The window never imports ACE-Step or
any other model runtime. It:

1. Lists backends from `marvinos_music.registry`
2. Starts that backend's worker
3. Asks the worker to `describe` itself
4. Builds the form from the returned tasks and fields
5. Sends a `generate` request and plays the returned audio file

A new backend only needs a registry row and a worker that implements
`describe` and `generate`. The form changes with the description.

## Worker protocol

Workers read JSON lines on stdin and write JSON lines on stdout:

```json
{"id": 1, "op": "describe"}
{"id": 1, "ok": true, "backend": {"id": "ace-step-1.5", "tasks": [], "fields": []}}
```

```json
{"id": 2, "op": "generate", "request": {"task": "text2music", "values": {"caption": "...", "lyrics": "..."}}}
{"id": 2, "ok": true, "result": {"path": "outputs/....wav"}}
```

No TCP or LAN port is used.

## First backends

| Id | Role |
|---|---|
| `stub` | Tone fixture so the UI can be tested without a GPU model |
| `ace-step-1.5` | First real backend. MIT lyrics-to-song, cover, and repaint |

Install ACE-Step with `./scripts/setup-acestep.sh` in a development tree,
or install the Debian package. The worker refuses to load while a coding
GPU hold is active. It pins CUDA to a supported NVIDIA GPU by UUID before
torch starts. File API uses the command in [`file-api.md`](file-api.md).
