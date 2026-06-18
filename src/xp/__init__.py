from __future__ import annotations

from .analysis import analyze
from .config import ExperimentConfig, Registry
from .datasets import ExperimentDataset, synthesize
from .decision import Decision, DecisionResult, decide
from .pipeline import ExperimentOutcome, evaluate, evaluate_from_lakehouse, synthetic_demo

__all__ = [
    "analyze",
    "ExperimentConfig",
    "Registry",
    "ExperimentDataset",
    "synthesize",
    "Decision",
    "DecisionResult",
    "decide",
    "ExperimentOutcome",
    "evaluate",
    "evaluate_from_lakehouse",
    "synthetic_demo",
]

__version__ = "0.1.0"
