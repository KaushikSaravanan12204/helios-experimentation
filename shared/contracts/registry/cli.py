from __future__ import annotations

import argparse
import sys

from .compat import MODES, load_schema


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="contracts-compat", description="schema compatibility checker")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--mode", choices=sorted(MODES), default="backward")
    args = parser.parse_args(argv)

    problems = MODES[args.mode](load_schema(args.old), load_schema(args.new))
    if not problems:
        sys.stdout.write(f"{args.mode} compatible\n")
        return 0
    for problem in problems:
        sys.stdout.write(f"[{problem.kind}] {problem.field}: {problem.detail}\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
