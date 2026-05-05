"""Deterministic + LLM-judge scoring.

The deterministic checks land first (regex, exact match, JSON schema). The
LLM-judge rubric is a thin wrapper around a structured prompt; we keep its
output to {pass, fail, partial} so it shows up cleanly in the diff.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Literal

from eval_rig.runner import RunResult

Verdict = Literal["pass", "fail", "partial"]


@dataclass
class Score:
    result: RunResult
    verdict: Verdict
    detail: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["result"] = {
            "input": self.result.example.input,
            "expected": self.result.example.expected,
            "meta": self.result.example.meta,
            "output": self.result.output,
            "model": self.result.model,
            "latency_ms": self.result.latency_ms,
            "error": self.result.error,
        }
        return d


def exact_match(results: list[RunResult]) -> list[Score]:
    return [
        Score(result=r, verdict="pass" if r.output.strip() == r.example.expected.strip() else "fail")
        for r in results
    ]


def regex_match(results: list[RunResult], pattern: str) -> list[Score]:
    rx = re.compile(pattern)
    out: list[Score] = []
    for r in results:
        ok = bool(rx.search(r.output))
        out.append(Score(result=r, verdict="pass" if ok else "fail", detail=f"pattern={pattern!r}"))
    return out


def json_schema_valid(results: list[RunResult]) -> list[Score]:
    """Pass iff the output parses as JSON. Real schema validation is a TODO."""
    out: list[Score] = []
    for r in results:
        try:
            json.loads(r.output)
            out.append(Score(result=r, verdict="pass"))
        except json.JSONDecodeError as e:
            out.append(Score(result=r, verdict="fail", detail=f"not json: {e.msg}"))
    return out


def summarize(scores: list[Score]) -> dict:
    """Bucket counts + pass rate. The diff tool consumes this."""
    buckets = {"pass": 0, "fail": 0, "partial": 0}
    for s in scores:
        buckets[s.verdict] += 1
    total = len(scores) or 1
    return {
        "total": len(scores),
        "buckets": buckets,
        "pass_rate": buckets["pass"] / total,
    }
