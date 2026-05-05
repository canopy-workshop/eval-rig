# Quickstart

A 3-minute tour. Assumes you have an `ANTHROPIC_API_KEY` in your environment.

```bash
# 1. Install
pip install -e .

# 2. Run the included sanity dataset against Claude Haiku
eval-rig run \
  --dataset datasets/sanity.jsonl \
  --model claude-haiku-4-5 \
  --prompt "Answer the user's question with a single short fact. No preamble." \
  --out runs/2026-05-05-haiku.json

# 3. Score it with an exact-match check
eval-rig score runs/2026-05-05-haiku.json --check exact

# 4. Run the same dataset against Sonnet, then diff
eval-rig run \
  --dataset datasets/sanity.jsonl \
  --model claude-sonnet-4-6 \
  --prompt "Answer the user's question with a single short fact. No preamble." \
  --out runs/2026-05-05-sonnet.json

eval-rig diff runs/2026-05-05-haiku.json runs/2026-05-05-sonnet.json
```

That's the loop. Every prompt change, every model swap: one `run`, one `score`, one `diff`.
