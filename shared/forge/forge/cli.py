from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .config import GenerationConfig
from .generators import HeliosGenerator
from .writers import write_all


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="forge", description="Helios Commerce synthetic data engine")
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate", help="generate a deterministic dataset")
    generate.add_argument("--seed", type=int, default=1729)
    generate.add_argument("--scale", default="small")
    generate.add_argument("--out", required=True)
    generate.add_argument("--start", type=_parse_date, default=date(2024, 10, 1))
    generate.add_argument("--end", type=_parse_date, default=date(2024, 12, 31))
    generate.add_argument("--run-date", type=_parse_date, default=date(2025, 1, 1))
    generate.add_argument("--no-faults", action="store_true")
    generate.add_argument("--fault-multiplier", type=float, default=1.0)

    return parser


def run_generate(args: argparse.Namespace) -> dict:
    config = GenerationConfig(
        seed=args.seed,
        scale=args.scale,
        start_date=args.start,
        end_date=args.end,
        run_date=args.run_date,
        inject_faults=not args.no_faults,
        fault_multiplier=args.fault_multiplier,
    )
    datasets = HeliosGenerator(config).generate()
    metadata = {
        "seed": config.seed,
        "scale": config.scale,
        "start_date": config.start_date.isoformat(),
        "end_date": config.end_date.isoformat(),
        "inject_faults": config.inject_faults,
        "fault_multiplier": config.fault_multiplier,
    }
    return write_all(Path(args.out), datasets, config.run_date, metadata)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        manifest = run_generate(args)
        summary = {name: entry["row_count"] for name, entry in manifest["datasets"].items()}
        json.dump({"total_rows": manifest["total_rows"], "datasets": summary}, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
