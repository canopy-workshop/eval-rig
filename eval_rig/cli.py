"""eval-rig CLI.

Three commands:

    eval-rig run    --dataset X.jsonl --model claude-haiku-4-5 --prompt "..." --out runs/foo.json
    eval-rig score  runs/foo.json --check exact
    eval-rig diff   runs/baseline.json runs/foo.json
"""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from eval_rig import dataset as ds_mod
from eval_rig import runner as run_mod
from eval_rig import scorecard as score_mod

console = Console()


@click.group()
def main() -> None:
    """eval-rig — bench gear for prompt and model evals."""


@main.command("run")
@click.option("--dataset", "dataset_path", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--model", required=True, help="Model id, e.g. claude-haiku-4-5")
@click.option("--prompt", "system_prompt", required=True, help="System prompt to evaluate")
@click.option("--out", "out_path", required=True, type=click.Path(dir_okay=False))
@click.option("--max-retries", type=int, default=3, show_default=True)
def run_cmd(dataset_path: str, model: str, system_prompt: str, out_path: str, max_retries: int) -> None:
    """Run a prompt against a dataset and write results."""
    examples = list(ds_mod.load_jsonl(dataset_path))
    console.print(f"[bold]Loaded[/] {len(examples)} examples from {dataset_path}")
    results = run_mod.run(examples, model=model, system_prompt=system_prompt, max_retries=max_retries)
    payload = [
        {
            "input": r.example.input,
            "expected": r.example.expected,
            "meta": r.example.meta,
            "output": r.output,
            "model": r.model,
            "latency_ms": r.latency_ms,
            "error": r.error,
        }
        for r in results
    ]
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": model, "prompt": system_prompt, "results": payload}, indent=2))
    console.print(f"[green]Wrote[/] {out_path}")


@main.command("score")
@click.argument("run_path", type=click.Path(exists=True, dir_okay=False))
@click.option("--check", type=click.Choice(["exact", "json"]), default="exact", show_default=True)
def score_cmd(run_path: str, check: str) -> None:
    """Score a run with a deterministic check."""
    raw = json.loads(Path(run_path).read_text())
    results = [
        run_mod.RunResult(
            example=ds_mod.Example(input=r["input"], expected=r["expected"], meta=r.get("meta", {})),
            output=r["output"],
            model=r["model"],
            latency_ms=r["latency_ms"],
            error=r.get("error"),
        )
        for r in raw["results"]
    ]
    if check == "exact":
        scores = score_mod.exact_match(results)
    else:
        scores = score_mod.json_schema_valid(results)
    summary = score_mod.summarize(scores)

    table = Table(title=f"{run_path} — {check} check")
    table.add_column("verdict")
    table.add_column("count", justify="right")
    for k, v in summary["buckets"].items():
        table.add_row(k, str(v))
    console.print(table)
    console.print(f"pass rate: [bold]{summary['pass_rate']:.0%}[/]")


@main.command("diff")
@click.argument("baseline", type=click.Path(exists=True, dir_okay=False))
@click.argument("candidate", type=click.Path(exists=True, dir_okay=False))
def diff_cmd(baseline: str, candidate: str) -> None:
    """Diff two runs by example input. Prints regressions and improvements."""
    base = {r["input"]: r for r in json.loads(Path(baseline).read_text())["results"]}
    cand = {r["input"]: r for r in json.loads(Path(candidate).read_text())["results"]}
    shared = sorted(set(base) & set(cand))
    table = Table(title=f"{baseline} → {candidate}")
    table.add_column("input", overflow="fold", max_width=48)
    table.add_column("baseline", overflow="fold", max_width=24)
    table.add_column("candidate", overflow="fold", max_width=24)
    for k in shared:
        b, c = base[k]["output"], cand[k]["output"]
        if b != c:
            table.add_row(k, b, c)
    console.print(table)


if __name__ == "__main__":
    main()
