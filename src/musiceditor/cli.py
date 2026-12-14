"""Command-line entry point."""

import argparse
from pathlib import Path

from .demo import make_demo
from .session import render


def main():
    parser = argparse.ArgumentParser(description="Prepare a blind vocal comparison.")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Synthesize a demo and render four alternatives")
    demo.add_argument("output", type=Path, help="New directory for inputs and listening session")
    compare = commands.add_parser("compare", help="Render your own takes from a JSON manifest")
    compare.add_argument("manifest", type=Path)
    compare.add_argument("output", type=Path, help="New directory for the listening session")
    args = parser.parse_args()
    try:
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
