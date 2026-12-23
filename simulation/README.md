# Simulation part

Trace-driven study of simulated policy switching (Sections on the model of inherited state and on replay in the combined paper).
Imported on 2026-12-23 from `anoneurx/drift-gating-reproducibility`, commit `e5e94f7`, which keeps the full history,
earlier rounds and the larger bundles. Paths inside this folder are as they were there.

- `src/pathA_sim.cpp`: the simulator. `tests/`: its tests.
- `reproduction/frozen/run_frozen.py`: main run on the 53 held-out traces; `PREREG*.md`, `PLAN_FROZEN_RUN.md`: the plans.
- `results/frozen`: main results. `results/independent*`: the two further corpora. `results/c1_*`, `published_adaptive`: published controllers.
- `reproduction/cw_confirm/run_cw.py`: R12, the confirmatory test of the C/W rule (`../docs/PLAN_R10_R13.md`).

Tests: `python -m pytest tests` (needs g++). Left out: the switch-cost calibration of an earlier round and the traces only it used.
