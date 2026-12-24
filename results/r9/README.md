# R9: throughput and latency around a policy switch under saturating load

Plan: `docs/PLAN_R9.md` (written before the measured runs; results appended at the end).
Runner: `experiments/redis/r9_throughput.py`. Analysis: `python -m experiments.r9_analysis` -> `r9.json`.

- `runs.jsonl.xz`: all 320 runs (xz-compressed). Uncompressed SHA-256:
  `e1ee39ed4fa174770a932c7abe6e39cd33836e8f97596b08639666df02b9654b`.
  The analysis reads the compressed file directly when `runs.jsonl` is absent.
- `metadata.json`: builds, binaries' SHA-256, machine, CPU pinning, seeds.
- `r9.json`: per-condition outcomes and paired bootstrap comparisons against the stock server.
- `smoke/`: the pre-run smoke test (not used in the analysis).
