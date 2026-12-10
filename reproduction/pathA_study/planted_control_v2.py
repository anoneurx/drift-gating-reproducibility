#!/usr/bin/env python3
"""Planted control v2: HAP detection rate vs phase changes and ground-truth gain.

Synthetic, known ground truth; NOT a real-workload result. Design and criteria are
pre-stated in PLANTED_CONTROL_V2_SPEC.md (committed and pushed before first run).

Writes results/planted_control_v2/{planted_v2.csv, summary.json}.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "src" / "pathA_sim"
OUT = ROOT / "results" / "planted_control_v2"
BASE_SEED = 20261211
WARM = 100_000
EVAL = 1_600_000
CAPS = [1000, 4000]
SEEDS = 3
KS = [1, 3, 7, 15]
PAIRS = [("A", "B"), ("A", "D"), ("B", "D")]
SINGLES = ["A", "B", "D"]
WINDOWS = [10_000, 50_000]
POOLS = {
    "modern6": ["LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"],
    "all21": None,  # every simulated policy
}
THRESH = 0.02


class Gen:
    """Phase generators; every phase instance uses fresh, disjoint page IDs."""

    def __init__(self, C: int, rng: np.random.Generator):
        self.C, self.rng, self.next_id = C, rng, 0

    def fresh(self, n):
        ids = np.arange(self.next_id, self.next_id + n, dtype=np.uint32)
        self.next_id += n
        return ids

    def A(self, n):  # cyclic loop over 1.5 C pages
        pages = self.fresh(int(1.5 * self.C))
        return pages[np.arange(n) % len(pages)]

    def B(self, n):  # 80% uniform over 0.5 C hot pages, 20% never-reused cold pages
        hot_pages = self.fresh(int(0.5 * self.C))
        hot = self.rng.random(n) < 0.8
        out = np.empty(n, dtype=np.uint32)
        out[hot] = hot_pages[self.rng.integers(0, len(hot_pages), size=int(hot.sum()))]
        out[~hot] = self.fresh(int((~hot).sum()))
        return out

    def D(self, n):  # each new page referenced twice, second reference 0.5 C later
        g = int(0.5 * self.C)
        out = np.empty(n, dtype=np.uint32)
        pos = 0
        while pos < n:
            blk = self.fresh(g)
            seq = np.concatenate([blk, blk])
            take = min(len(seq), n - pos)
            out[pos:pos + take] = seq[:take]
            pos += take
        return out


def make_trace(types, K, C, seed_idx):
    gen = Gen(C, np.random.default_rng([BASE_SEED, seed_idx]))
    nphase = K + 1
    plen = EVAL // nphase
    parts, phase_of = [], []
    for k in range(nphase):
        t = types[k % len(types)]
        parts.append(getattr(gen, t)(plen + (WARM if k == 0 else 0)))
        phase_of.append(t)
    refs = np.concatenate(parts)
    assert len(refs) == WARM + EVAL
    return refs, phase_of, plen


def sim(args):
    p = subprocess.run([str(SIM), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-400:])


def one(task):
    kind, types, K, C, s, idx = task
    refs, phase_of, plen = make_trace(types, K, C, idx)
    label = f"v2_{''.join(types)}_K{K}_C{C}_s{s}"
    rows = []
    with tempfile.TemporaryDirectory(prefix="pv2_", dir=os.environ.get("PV2_TMP")) as td:
        td = Path(td)
        tr = td / "t.bin"
        refs.astype("<u4").tofile(tr)
        common = ["--trace", tr, "--label", label, "--family", kind, "--source", "synthetic_planted_v2",
                  "--cap-frac", "planted", "--C", C, "--np", int(refs.max()) + 1]
        # ---- ground truth (W = 50,000; no HAP search) ----
        sim(["--mode", "winmatrix", "--window", 50000, *common, "--out-prefix", td / "g"])
        wm = pd.read_csv(td / "g_winmatrix.csv")
        nwin = int(wm.window_idx.max()) + 1
        win_type = [phase_of[min((w * 50000) // plen, len(phase_of) - 1)] for w in range(nwin)]
        gt = {}
        for pool, members in POOLS.items():
            sub = wm if members is None else wm[wm.policy.isin(members)]
            tot = sub.groupby("policy").misses.sum()
            best_static = tot.idxmin()
            wm_t = sub.assign(ptype=sub.window_idx.map(dict(enumerate(win_type))))
            per_type = wm_t.groupby(["ptype", "policy"]).misses.sum()
            choice = {t: per_type.loc[t].idxmin() for t in set(win_type)}
            sched = "|".join(choice[t] for t in win_type)
            sim(["--mode", "schedlive", "--schedule", sched, "--window", 50000, *common,
                 "--out-prefix", td / "s"])
            sl = pd.read_csv(td / "s_schedlive.csv").iloc[0]
            ev = float(sl.eval_refs)
            replay = sum(per_type.loc[(t, choice[t])] for t in set(win_type))
            gt[pool] = dict(gt_best_static=best_static, gt_best_static_mr=tot.min() / ev,
                            gt_schedule_policies=";".join(f"{t}:{choice[t]}" for t in sorted(choice)),
                            g_true=(tot.min() - sl.total_miss) / ev,
                            g_true_replay=(tot.min() - replay) / ev)
        # ---- HAP P1 / P2 / P6 ----
        for W in WINDOWS:
            sim(["--mode", "stateaware", "--window", W, "--state-pools", "modern6,all21",
                 "--beam", 4, "--cost-fracs", 0, *common, "--out-prefix", td / "h"])
            sa = pd.read_csv(td / "h_stateaware.csv")
            for _, r in sa.iterrows():
                pool = r["pool"]
                rows.append(dict(
                    trace=label, kind=kind, types="".join(types), K=K, C=C, seed_index=idx,
                    seed=f"[{BASE_SEED},{idx}]", window=W, pool=pool,
                    p1_gain=r.best_static_miss_ratio - r.independent_miss_ratio,
                    p2_live_gain=r.best_static_miss_ratio - r.independent_live_miss_ratio,
                    p6_gain=r.stateaware_gain_vs_best_static,
                    best_static_hap=r.best_static_policy,
                    **gt[pool]))
    print("done", label, flush=True)
    return rows


def tasks():
    out, idx = [], 0
    for types in PAIRS:
        for K in KS:
            for C in CAPS:
                for s in range(SEEDS):
                    out.append(("planted", types, K, C, s, idx))
                    idx += 1
    for t in SINGLES:
        for C in CAPS:
            for s in range(SEEDS):
                out.append(("negative", (t,), 0, C, s, idx))
                idx += 1
    return out


def rate(mask_df, col):
    n = len(mask_df)
    return {"n": n, "detected": int((mask_df[col] >= THRESH).sum())}


def summarize(df):
    s = {}
    m = df[(df.pool == "modern6") & (df.window == 50000)]
    pl, ng = m[m.kind == "planted"], m[m.kind == "negative"]
    q = pl[pl.g_true >= 0.04]
    pv1 = rate(q, "p6_gain")
    pv1["pass"] = None if pv1["n"] == 0 else pv1["detected"] >= 0.8 * pv1["n"]
    s["PV1_sensitivity_gtrue_ge_0.04"] = pv1
    q2 = pl[(pl.p1_gain >= THRESH) & (pl.g_true < THRESH)]
    pv2 = {"n": len(q2), "p2_below_0.02": int((q2.p2_live_gain < THRESH).sum())}
    pv2["pass"] = None if pv2["n"] == 0 else pv2["p2_below_0.02"] >= 0.8 * pv2["n"]
    s["PV2_p2_catches_overstatement"] = pv2
    s["PV3_specificity_negatives"] = {
        "n": len(ng), "p6_ge_0.02": int((ng.p6_gain >= THRESH).sum()),
        "p1_ge_0.02": int((ng.p1_gain >= THRESH).sum()),
        "pass": bool(((ng.p6_gain < THRESH) & (ng.p1_gain < THRESH)).all())}
    curve = []
    bins = [(0, 0.02), (0.02, 0.04), (0.04, 0.1), (0.1, 9)]
    for pool in POOLS:
        for W in WINDOWS:
            d = df[(df.pool == pool) & (df.window == W) & (df.kind == "planted")]
            for K in KS:
                dk = d[d.K == K]
                curve.append(dict(pool=pool, window=W, by="K", level=K, n=len(dk),
                                  **{f"{c}_rate": float((dk[c] >= THRESH).mean()) for c in
                                     ("p1_gain", "p2_live_gain", "p6_gain", "g_true")}))
            for lo, hi in bins:
                db = d[(d.g_true >= lo) & (d.g_true < hi)]
                curve.append(dict(pool=pool, window=W, by="g_true_bin", level=f"[{lo},{hi})", n=len(db),
                                  **{f"{c}_rate": (float((db[c] >= THRESH).mean()) if len(db) else None)
                                     for c in ("p1_gain", "p2_live_gain", "p6_gain")}))
    s["power_curve"] = curve
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        rows = [r for rs in ex.map(one, tasks()) for r in rs]
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "planted_v2.csv", index=False)
    summ = summarize(df)
    (OUT / "summary.json").write_text(json.dumps(summ, indent=2, default=str) + "\n")
    print(json.dumps({k: v for k, v in summ.items() if k != "power_curve"}, indent=2, default=str))


if __name__ == "__main__":
    main()
