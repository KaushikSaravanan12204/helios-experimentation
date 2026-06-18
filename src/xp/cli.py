from __future__ import annotations

import argparse
import json
import sys

from .config import ExperimentConfig
from .pipeline import evaluate_from_lakehouse, synthetic_demo
from .stats import required_sample_size_per_arm


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="xp", description="Experimentation platform control plane")
    sub = parser.add_subparsers(dest="command", required=True)

    assign = sub.add_parser("assign", help="assign a unit to a variant")
    assign.add_argument("--config", required=True)
    assign.add_argument("--unit", required=True)

    demo = sub.add_parser("demo", help="analyze a synthetic experiment with a known effect")
    demo.add_argument("--config", required=True)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--n", type=int, default=40000)
    demo.add_argument("--base", type=float, default=0.12)
    demo.add_argument("--lift", type=float, default=0.08)
    demo.add_argument("--covariate", type=float, default=0.6)

    analyze = sub.add_parser("analyze", help="analyze an experiment from the lakehouse")
    analyze.add_argument("--config", required=True)
    analyze.add_argument("--warehouse", required=True)

    size = sub.add_parser("sample-size", help="required sample size per arm")
    size.add_argument("--base", type=float, required=True)
    size.add_argument("--mde", type=float, required=True)
    size.add_argument("--alpha", type=float, default=0.05)
    size.add_argument("--power", type=float, default=0.8)

    return parser


def _emit(outcome) -> None:
    payload = {
        "decision": outcome.decision.to_dict(),
        "primary": outcome.report.primary.to_dict(),
        "sequential": outcome.report.sequential.to_dict(),
        "srm": outcome.report.srm.to_dict(),
        "cuped": outcome.report.cuped.to_dict() if outcome.report.cuped else None,
    }
    json.dump(payload, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "assign":
        config = ExperimentConfig.load(args.config)
        sys.stdout.write(config.assign(args.unit) + "\n")
        return 0

    if args.command == "demo":
        config = ExperimentConfig.load(args.config)
        outcome = synthetic_demo(config, seed=args.seed, n=args.n, base_rate=args.base, true_lift=args.lift, covariate_strength=args.covariate)
        _emit(outcome)
        return 0

    if args.command == "analyze":
        config = ExperimentConfig.load(args.config)
        _emit(evaluate_from_lakehouse(args.warehouse, config))
        return 0

    if args.command == "sample-size":
        sys.stdout.write(str(required_sample_size_per_arm(args.base, args.mde, args.alpha, args.power)) + "\n")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
