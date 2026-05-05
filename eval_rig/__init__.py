"""eval-rig — a small, opinionated harness for running prompt and model evals."""

__version__ = "0.0.1"

from eval_rig.dataset import Example, load_jsonl
from eval_rig.runner import RunResult, run

__all__ = ["Example", "RunResult", "load_jsonl", "run"]
