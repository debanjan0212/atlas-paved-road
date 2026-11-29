"""The `atlas` command."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .road import Refused, check, new


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atlas", description="The paved road for Aegis services.")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("new", help="write a new service: sign-in, tests, image and pipeline included")
    start.add_argument("name", help="the repository name, for example aegis-notifier")
    start.add_argument("--port", type=int, required=True, help="the port it listens on. Pick one no other service uses")
    start.add_argument("--about", required=True, help="one plain line that says what the service is for")
    start.add_argument("--into", help="the folder to write into. It must be empty or not exist. Default: ./<name>")
    look = commands.add_parser("check", help="say where repositories have left the road; exits 1 when any has")
    look.add_argument("repo", nargs="+", help="one or more folders, each a checked-out repository")
    args = parser.parse_args(argv)

    try:
        if args.command == "new":
            into = Path(args.into or args.name)
            written = new(args.name, args.port, args.about, into)
            print(f"{args.name}: {len(written)} files written to {into}. Next: cd {into}, then follow its README.")
            return 0
        left = False
        for repo in map(Path, args.repo):
            looked, off = check(repo)
            left = left or bool(off)
            print(
                f"{repo.resolve().name}: "
                + (f"{len(off)} of {looked} checks are off the road" if off else f"on the road ({looked} checks)")
            )
            for problem in off:
                print(f"  - {problem}")
        return 1 if left else 0
    except Refused as why:
        print(f"atlas: {why}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
