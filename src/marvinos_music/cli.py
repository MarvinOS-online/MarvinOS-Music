"""Command-line entry for the frontend and one-shot generation."""

from __future__ import annotations

import argparse
import json
import sys

from marvinos_music.protocol import GenerateRequest
from marvinos_music.registry import backends
from marvinos_music.runner import BackendError, describe_backend, generate_with


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="marvinos-music")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("ui", help="Open the GTK frontend")
    sub.add_parser("backends", help="List registered backends")
    sub.add_parser("ready", help="Print ACE-Step readiness as JSON")

    describe = sub.add_parser("describe", help="Print a backend description")
    describe.add_argument("--backend", default="ace-step-1.5")

    generate = sub.add_parser("generate", help="Run one generation")
    generate.add_argument("--backend", default="stub")
    generate.add_argument("--task", default="text2music")
    generate.add_argument("--caption", default="")
    generate.add_argument("--lyrics", default="")
    generate.add_argument("--duration", type=float)
    generate.add_argument("--src-audio", default="")
    generate.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    command = args.command or "ui"

    if command == "ui":
        from marvinos_music.frontend.app import main as ui_main

        return ui_main(["marvinos-music"])
    if command == "backends":
        for spec in backends():
            print(f"{spec.id}\t{spec.title}")
        return 0
    if command == "ready":
        return _ready()
    if command == "describe":
        try:
            info = describe_backend(args.backend)
        except (BackendError, KeyError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps(info.to_dict(), indent=2))
        return 0
    if command == "generate":
        values = {"caption": args.caption, "lyrics": args.lyrics}
        if args.duration is not None:
            values["duration"] = args.duration
        if args.src_audio:
            values["src_audio"] = args.src_audio
        try:
            result = generate_with(args.backend, GenerateRequest(task=args.task, values=values))
        except (BackendError, KeyError) as exc:
            print(str(exc).strip() or "Music generation failed", file=sys.stderr)
            return 1
        if args.json:
            payload = result.to_dict()
            payload["path"] = str(result.path)
            print(json.dumps(payload, separators=(",", ":")))
        else:
            print(result.path)
        return 0
    parser.print_help()
    return 2


def _ready() -> int:
    try:
        info = describe_backend("ace-step-1.5")
    except (BackendError, KeyError) as exc:
        print(json.dumps({"ok": False, "detail": str(exc)}, separators=(",", ":")), file=sys.stderr)
        return 1
    payload = {"ok": bool(info.ready), "detail": info.ready_detail, "backend": info.id}
    print(json.dumps(payload, separators=(",", ":")))
    return 0 if info.ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
