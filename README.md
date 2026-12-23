# Changing the replacement policy of a running system

Code, plans, raw results and manuscript for *Changing the replacement policy of a running system: cost, safety and metadata
translation in Redis, Valkey and Linux* (prepared for the Journal of Systems Architecture; not yet peer reviewed). This is the only
repository of the project. The name `drift-gating-reproducibility` is historical and kept so that archived links stay valid.

## Layout

- `paper/`: source and PDF of the paper and its supplement, with the scripts that make its tables and Figure 3.
- `real_systems/`: experiments on Redis, Valkey and Linux: code, patches, plans (`docs/PLAN_*.md`) and raw results. Start with its README.
- `src/`, `reproduction/`, `results/`, `tests/`: the trace-driven simulator, its runs and results. Start with `README_SIMULATION.md`.
- `reproduction/cw_confirm`, `results/cw_confirm`: R12, the planned test of the C/W rule on 135 new traces.
- `PLAN_FROZEN_RUN.md`, `PREREG*.md`: plans of the simulation study.
- `submission/`, `drift_gating_latex_source/`, `part2/` and other folders: earlier manuscripts and rounds, kept as history.

## Main results

- An LRU to LFU switch in Redis leaves stale metadata that cost 2.4 points of miss ratio on a synthetic workload and 1.35 points
  (95% CI 0.58 to 2.11) on 39 production traces. Translating the metadata removed 63% to 81% of the synthetic cost and, on average, none
  of the production one (-0.01 points, CI -0.90 to 0.88).
- Repeated toggles of Linux MGLRU under memory pressure killed 20 of 20 guests on 6.6.165, 0 of 20 with the upstream fix, and 9 of 20 on 6.18.70.
- Large errors of simulated switching rose from 1.6% of pairs (C/W < 0.1) to 31% (C/W >= 1) in a planned test; one of its three predictions was not met.

## Where the plans were published

`real_systems/` was the repository `anoneurx/runtime-policy-switching` until 2026-12-23. Its commits are part of this history and its tags
(`plan-r5a` to `plan-r10`) were moved here unchanged. `real_systems/docs/github_push_log.jsonl` is GitHub's activity log of that repository,
exported before the move, with the time of every push. Paths in commits before the merge are relative to `real_systems/`.

## Licence

Code: MIT. Results, documentation and manuscript: CC BY 4.0. Patches to Redis, Valkey and Linux: licence of the patched project.
