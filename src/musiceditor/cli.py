"""Command-line entry point."""

import argparse
import json
from pathlib import Path

from .benchmark import benchmark, format_benchmark
from .demo import make_demo
from .lyrics import audit, format_audit
from .session import render


def main():
    parser = argparse.ArgumentParser(description="Edit and evaluate vocal performances.")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Synthesize a demo and render four alternatives")
    demo.add_argument("output", type=Path, help="New directory for inputs and listening session")
    compare = commands.add_parser("compare", help="Render your own takes from a JSON manifest")
    compare.add_argument("manifest", type=Path)
    compare.add_argument("output", type=Path, help="New directory for the listening session")
    lyrics = commands.add_parser("check-lyrics", help="Find lines to review in a transcript")
    lyrics.add_argument("reference", type=Path, help="Intended lyrics, one line per phrase")
    lyrics.add_argument("transcript", type=Path, help="Plain text from a listener or transcriber")
    lyrics.add_argument("--json", action="store_true", help="Emit the report as JSON")
    bench = commands.add_parser("benchmark", help="Measure timing and pitch on synthetic exports")
    bench.add_argument("--json", action="store_true", help="Emit all measurements as JSON")
    args = parser.parse_args()
    try:
        if args.command == "benchmark":
            results = benchmark()
            print(
                json.dumps(results, allow_nan=False, indent=2)
                if args.json
                else format_benchmark(results)
            )
            return
        if args.command == "check-lyrics":
            result = audit(
                args.reference.read_text(encoding="utf-8"),
                args.transcript.read_text(encoding="utf-8"),
            )
            print(
                json.dumps(result, ensure_ascii=False, indent=2)
                if args.json
                else format_audit(result)
            )
            return
        if args.command == "demo":
            manifest = make_demo(args.output)
            page = render(manifest, args.output / "listen")
        else:
            page = render(args.manifest, args.output)
    except KeyError as exc:
        parser.error(f"Missing manifest field {exc}")
    except (OSError, ValueError, RuntimeError, TypeError, OverflowError) as exc:
        parser.error(str(exc))
    print(f"Open {page.resolve().as_uri()}")


if __name__ == "__main__":
    main()
