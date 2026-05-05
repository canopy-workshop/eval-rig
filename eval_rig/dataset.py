"""JSONL dataset loader.

Examples are dead simple: an ``input`` and an ``expected``, plus an open
``meta`` bag that the runner ignores and the scorecard can use for grouping.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

from pydantic import BaseModel, Field


class Example(BaseModel):
    input: str
    expected: str
    meta: dict[str, Any] = Field(default_factory=dict)


def load_jsonl(path: str | Path) -> Iterator[Example]:
    """Yield Examples from a JSONL file. Skips blank lines."""
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{p}:{lineno}: invalid JSON ({e})") from e
            yield Example.model_validate(payload)
