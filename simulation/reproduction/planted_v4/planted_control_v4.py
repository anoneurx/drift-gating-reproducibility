#!/usr/bin/env python3
"""Planted control v4: randomly drawn phase traces with exact ground truth (PLANTED_CONTROL_V4_SPEC.md).

Synthetic; NOT a real-workload result. Usage: planted_control_v4.py [pilot]
Writes results/planted_control_v4/{planted_v4.csv, summary.json} (pilot: pilot.csv only). Resumable per trace.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "src/pathA_sim"
OUT = ROOT / "results/planted_control_v4"
W, NWIN, N, POOL, DELTA = 50_000, 6, 333_334, "modern5", 0.02
SEED, N_TRACES = 20261215, 800
PILOT_SEED, N_PILOT = 20261297, 40


def draw(rng):
    """Two or three persistent phase types with random parameters, and a random phase length."""
    C = int(rng.choice([1000, 2000, 4000, 6000]))
    phases = []
    for _ in range(int(rng.choice([2, 3]))):
        typ = str(rng.choice(["hot", "loop", "zipf"]))
        size = float(np.round(rng.uniform(0.3, 1.6), 3))        # set size in units of C
        scan = float(np.round(rng.choice([0.0, rng.uniform(0.05, 0.4)]), 3))  # share of one-time pages
        phases.append((typ, size, scan))
    return C, phases, int(rng.choice([1, 2, 3]))


def gen(C, phases, plen, rng):
    warm = N // 10
    bounds = [0, warm] + [warm + (k + 1) * W for k in range(NWIN)]
    bounds[-1] = N  # the incomplete tail (1 reference) is not evaluated
    pos, nxt, out = [0] * len(phases), 1 << 40, []
    for w in range(NWIN + 1):  # w = 0 is the warm-up and belongs to the first phase type
        n = bounds[w + 1] - bounds[w]
        i = 0 if w == 0 else ((w - 1) // plen) % len(phases)
        typ, size, scan = phases[i]
        m = max(2, int(round(size * C)))
        if typ == "hot":
            x = rng.integers(0, m, n)
        elif typ == "loop":
            x = (np.arange(n) + pos[i]) % m
            pos[i] += n
        else:
            p = 1.0 / np.arange(1, m + 1) ** 0.8
            x = rng.choice(m, size=n, p=p / p.sum())
        x = x.astype(np.int64) + (i + 1) * 10_000_000
        s = rng.random(n) < scan
        x[s] = np.arange(nxt, nxt + int(s.sum()))
        nxt += int(s.sum())
        out.append(x)
    _, t = np.unique(np.concatenate(out), return_inverse=True)
    return t.astype("<u4")


def sim(args):
    p = subprocess.run([str(SIM), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-300:])


def one(task):
    seed, idx, cache = task
    f = cache / f"{seed}_{idx}.json"
    if f.exists():
        return json.loads(f.read_text())
    rng = np.random.default_rng([seed, idx])
    C, phases, plen = draw(rng)
    t = gen(C, phases, plen, rng)
    assert len(t) == N
    tmp = Path.home() / ".cache/hap_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as td:
        td = Path(td)
        t.tofile(td / "t.bin")
        common = ["--trace", td / "t.bin", "--C", C, "--np", int(t.max()) + 1, "--window", W, "--s3fifo", "lcs",
                  "--label", f"v4_{idx}"]
        sim(["--mode", "stateaware", "--state-pools", POOL, "--beam", 4, "--cost-fracs", 0, *common,
             "--out-prefix", td / "h"])
        sim(["--mode", "exhaustive", "--state-pools", POOL, *common, "--out-prefix", td / "x"])
        sa = pd.read_csv(td / "h_stateaware.csv").iloc[0]
        ex = pd.read_csv(td / "x_exhaustive.csv").iloc[0]
        sim(["--mode", "schedlive", "--schedule", ex.schedule, *common, "--out-prefix", td / "r"])
        rep = int(pd.read_csv(td / "r_schedlive.csv").iloc[0].total_miss)
    if rep != int(ex.exact_best_miss):
        raise RuntimeError(f"trace {idx}: exact schedule replays to {rep}, not {ex.exact_best_miss}")
    b = float(sa.best_static_miss_ratio)
    r = dict(idx=idx, seed=f"[{seed},{idx}]", C=C, phase_windows=plen, phases=json.dumps(phases),
             best_static=sa.best_static_policy, best_static_mr=b,
             p1_gain=b - float(sa.independent_miss_ratio), p2_live_gain=b - float(sa.independent_live_miss_ratio),
             p6_gain=float(sa.stateaware_gain_vs_best_static), g_star=float(ex.exact_gain_vs_best_static),
             exhaustive_nodes=int(ex.nodes), p1_schedule=sa.schedule, exact_schedule=ex.schedule)
    f.with_suffix(".tmp").write_text(json.dumps(r))
    f.with_suffix(".tmp").replace(f)
    return r


def boot(x, k):
    x = np.asarray(x, float)
    b = np.random.default_rng([SEED, 900 + k]).choice(x, (10_000, len(x))).mean(1)
    return [float(x.mean()), *map(float, np.quantile(b, [0.025, 0.975]))]


def rate(mask, ok, rule, k):
    n, h = int(mask.sum()), int((mask & ok).sum())
    return {"n": n, "hits": h, "rule": rule, "ci": boot(ok[mask], k) if n else None,
            "pass": None if n < 10 else bool(h >= rule * n)}


def summarize(d):
    tr, p1, p2, p6 = (d[c] >= DELTA for c in ("g_star", "p1_gain", "p2_live_gain", "p6_gain"))
    s = {"n_traces": len(d), "n_true_headroom": int(tr.sum()),
         "RV3_p2_alone_confirms_real_headroom": rate(p1 & tr, p2, 0.8, 1),
         "RV1_p6_finds_real_headroom": rate(tr, p6, 0.9, 2)}
    diff = (p6 == tr).astype(int) - (p1 == tr).astype(int)
    c = boot(diff, 3)
    s["RV2_hap_more_accurate_than_replay"] = {"p6_accuracy": float((p6 == tr).mean()), "p1_accuracy": float((p1 == tr).mean()),
                                              "difference_ci": c, "pass": bool(c[1] > 0)}
    s["descriptive"] = {"replay_false_headroom": int((p1 & ~tr).sum()), "replay_missed_headroom": int((~p1 & tr).sum()),
                        "p2_rejects_when_false_by_construction": int((p1 & ~tr & ~p2).sum()),
                        "abs_p1_minus_gstar_ge_delta": int(((d.p1_gain - d.g_star).abs() >= DELTA).sum()),
                        "p6_equals_gstar": int(np.isclose(d.p6_gain, d.g_star, atol=1e-12).sum()),
                        "max_p6_shortfall": float((d.g_star - d.p6_gain).max())}
    return s


def main():
    pilot = len(sys.argv) > 1 and sys.argv[1] == "pilot"
    seed, n = (PILOT_SEED, N_PILOT) if pilot else (SEED, N_TRACES)
    cache = OUT / ("pilot_parts" if pilot else "parts")
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "8"))) as ex:
        for i, f in enumerate(as_completed([ex.submit(one, (seed, k, cache)) for k in range(n)]), 1):
            rows.append(f.result())
            if i % 10 == 0:
                print(f"{i}/{n}", flush=True)
    d = pd.DataFrame(rows).sort_values("idx")
    d.to_csv(OUT / ("pilot.csv" if pilot else "planted_v4.csv"), index=False)
    s = summarize(d)
    if not pilot:
        (OUT / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps(s, indent=2))
    print("V4 DONE")


if __name__ == "__main__":
    main()
