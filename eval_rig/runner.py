"""Provider fan-out + retry/backoff.

Currently supports Anthropic. OpenAI and local Ollama / vLLM adapters are
stubbed but not wired — the shape is settled, the implementations land in
order of demand.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Iterable

from eval_rig.dataset import Example


@dataclass
class RunResult:
    example: Example
    output: str
    model: str
    latency_ms: int
    error: str | None = None


def run(
    examples: Iterable[Example],
    *,
    model: str,
    system_prompt: str,
    max_retries: int = 3,
) -> list[RunResult]:
    """Run a prompt against every example and collect outputs.

    Returns a list (not an iterator) on purpose — eval runs are bounded and
    the scorecard wants the full list anyway.
    """
    if model.startswith("claude"):
        return _run_anthropic(list(examples), model=model, system_prompt=system_prompt, max_retries=max_retries)
    raise NotImplementedError(
        f"Provider for model '{model}' not wired yet. Currently supported: claude-*."
    )


def _run_anthropic(
    examples: list[Example],
    *,
    model: str,
    system_prompt: str,
    max_retries: int,
) -> list[RunResult]:
    try:
        from anthropic import Anthropic
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("anthropic SDK not installed; `pip install anthropic`") from e

    client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    results: list[RunResult] = []
    for ex in examples:
        results.append(_call_with_retry(client, ex, model=model, system_prompt=system_prompt, max_retries=max_retries))
    return results


def _call_with_retry(client, ex: Example, *, model: str, system_prompt: str, max_retries: int) -> RunResult:
    delay = 1.0
    for attempt in range(max_retries + 1):
        t0 = time.monotonic()
        try:
            resp = client.messages.create(
                model=model,
                max_tokens=512,
                system=system_prompt,
                messages=[{"role": "user", "content": ex.input}],
            )
            elapsed = int((time.monotonic() - t0) * 1000)
            text = "".join(block.text for block in resp.content if getattr(block, "type", None) == "text")
            return RunResult(example=ex, output=text, model=model, latency_ms=elapsed)
        except Exception as e:  # noqa: BLE001 — retries are intentionally broad
            if attempt == max_retries:
                elapsed = int((time.monotonic() - t0) * 1000)
                return RunResult(example=ex, output="", model=model, latency_ms=elapsed, error=str(e))
            time.sleep(delay)
            delay *= 2
