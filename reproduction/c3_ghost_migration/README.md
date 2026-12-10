# C3: ghost-preserving migration (exploratory)

Question: how much of the P2 gap (live execution of the beta = 0 independent-replay
schedule minus its replay value) is recovered if migration also carries ghost/history state?

Not pre-specified. It was added during the Q1 revision (2026-12-10) after the held-out
results were known, so it is exploratory.

- `src/ghost_migration_study.cpp` includes `src/pathA_sim.cpp` unchanged, with its `main`
  renamed. For each pair it recomputes the modern6 beta = 0 DP schedule exactly as
  `--mode stateaware` does. It then executes that schedule under three migrations:
  - **lossy**: the paper's `switchTo()`/`load()` path. The program aborts if this differs
    from `executeScheduleLive`.
  - **native**: lossy, plus the outgoing policy's own ghost lists, plus ARC/CAR `p`.
  - **history**: lossy, plus the C most recently accessed non-resident pages as ghosts,
    plus ARC/CAR `p`.
- `run_c3.py [pool] [workers]` runs the 159 held-out pairs and caches one CSV per pair in
  `results/c3_ghost_migration/pairs/`.
- `analyze_c3.py [pool]` writes `results/c3_ghost_migration/summary.json`. It uses a
  trace-cluster bootstrap with B = 10,000 and seed 20261210. It also cross-checks the replay
  and lossy-live values against `results/holdout/raw/pairs/*.json`.

Build: `g++ -O2 -std=c++17 -w -o src/ghost_migration_study src/ghost_migration_study.cpp`

Limits:
- LRU and SIEVE have no ghost structure, so switches into them gain nothing from ghost
  transfer.
- Ghost entries carry no per-policy metadata beyond the B1/B2 class. S3-FIFO frequency bits
  and CAR reference bits are not carried.
- Neither variant reproduces the full private state of every policy. Only the idealized
  parallel-state run (Supplement S12) does that.
