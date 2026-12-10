#!/usr/bin/env python3
"""Analysis for PREREG_ADDENDUM_REALSYSTEM.md section A (RS1-RS4 + descriptive).
Reads results/redis_study/pairs/*.json; writes results/redis_study/pairs.csv and summary.json."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/redis_study"
POL = ("allkeys-lru", "allkeys-lfu", "allkeys-random")
DELTA = 0.02
B = 10_000
RATE = 100_000


def boot(v, clusters, seed):
    df = pd.DataFrame({"v": v, "c": clusters})
    g = df.groupby("c").v.agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(g), size=(B, len(g)))
    bs = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(bs, [0.025, 0.975])
    return dict(mean=float(np.mean(v)), ci_low=float(lo), ci_high=float(hi), n_pairs=len(v), n_clusters=len(g))


def per_pair(d):
    W = d["window"]
    m = {k: np.array(v["misses"], dtype=float) for k, v in d["static"].items()}
    nwin = len(m[f"{POL[0]}|A"])
    N = nwin * W
    A = np.vstack([m[f"{p}|A"] for p in POL])
    Bm = np.vstack([m[f"{p}|B"] for p in POL])
    sched_idx = np.array([POL.index(p) for p in d["live"]["schedule"]])
    assert (sched_idx == np.argmin(A, axis=0)).all()  # argmin keeps first on ties = order of POL
    R_A = A.min(0).sum() / N
    R_B = Bm[sched_idx, np.arange(nwin)].sum() / N
    L = np.sum(d["live"]["misses"]) / N
    mrA = A.sum(1) / N
    mrB = Bm.sum(1) / N
    ph = int(np.argmin(mrA))
    S_A, S_B = float(mrA[ph]), float(mrB[ph])
    la, lb = m["allkeys-lru|A"], m["allkeys-lru|B"]
    noise_gain = min(la.sum(), lb.sum()) / N - np.minimum(la, lb).sum() / N
    db = [x for v in d["static"].values() for x in v["dbsize"]] + d["live"]["dbsize"]
    el = [v["elapsed_s"][-1] for v in d["static"].values() if "elapsed_s" in v]
    if "elapsed_s" in d["live"]:
        el.append(d["live"]["elapsed_s"][-1])
    row = dict(trace=d["trace"], stratum=d["stratum"], cap_frac=d["cap_frac"], C=d["C"], n_win=nwin,
               R_A=R_A, R_B=R_B, L=L, S_A=S_A, S_B=S_B, best_static=POL[ph],
               live_minus_RA=L - R_A, live_minus_RB=L - R_B, selection_bias=R_B - R_A,
               gain_SB_minus_L=S_B - L, oracle_gain_G=S_A - R_A, noise_gain=noise_gain,
               switches=int(np.sum(sched_idx[1:] != sched_idx[:-1])),
               dbsize_over_C=float(np.mean(db)) / d["C"],
               max_elapsed_s=max(el) if el else np.nan, eval_refs=N,
               **{f"mr_{p}_A": float(mrA[i]) for i, p in enumerate(POL)},
               **{f"mr_{p}_B": float(mrB[i]) for i, p in enumerate(POL)})
    return row


def main():
    rows = [per_pair(json.loads(f.read_text())) for f in sorted((OUT / "pairs").glob("*.json"))]
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "pairs.csv", index=False)
    tr, st = df.trace.to_numpy(), df.stratum.to_numpy()
    out = {"n_pairs": len(df), "n_traces": int(df.trace.nunique())}

    def h(col, k):
        return {"trace_cluster": boot(df[col].to_numpy(), tr, [20261210, 7, k]),
                "stratum_cluster_sensitivity": boot(df[col].to_numpy(), st, [20261210, 7, k, 1])}

    r1 = h("live_minus_RA", 1)
    r1["counts"] = dict(live_worse=int((df.live_minus_RA > 0).sum()), live_better=int((df.live_minus_RA < 0).sum()),
                        tied=int((df.live_minus_RA == 0).sum()))
    r1["supported"] = bool(r1["trace_cluster"]["ci_low"] > 0 or r1["trace_cluster"]["ci_high"] < 0)
    r2 = h("live_minus_RB", 2)
    r2["counts"] = dict(live_worse=int((df.live_minus_RB > 0).sum()), live_better=int((df.live_minus_RB < 0).sum()))
    r2["supported"] = bool(r2["trace_cluster"]["ci_low"] > 0 or r2["trace_cluster"]["ci_high"] < 0)
    r2["selection_bias_RB_minus_RA"] = h("selection_bias", 21)["trace_cluster"]
    r3 = h("gain_SB_minus_L", 3)
    r3["pairs_ge_delta"] = int((df.gain_SB_minus_L >= DELTA).sum())
    r3["supported"] = bool(r3["trace_cluster"]["ci_high"] < DELTA)
    share = float((df.noise_gain >= DELTA).mean())
    r4 = dict(noise_gain=h("noise_gain", 4)["trace_cluster"], share_pairs_noise_ge_delta=share,
              noise_gain_max=float(df.noise_gain.max()), noise_gain_p95=float(df.noise_gain.quantile(0.95)),
              oracle_gain_G=h("oracle_gain_G", 41)["trace_cluster"],
              share_pairs_G_ge_delta=float((df.oracle_gain_G >= DELTA).mean()),
              supported=bool(share <= 0.05))
    out.update(RS1_live_minus_replay=r1, RS2_live_minus_replay_on_B=r2, RS3_gain_best_static_minus_live=r3,
               RS4_noise_floor=r4)
    # descriptive
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")[["trace", "refs"]]
    df = df.merge(man, on="trace")
    exp_s = (np.minimum(100000, df.refs // 10) + df.eval_refs) / RATE  # nominal paced duration
    out["descriptive"] = dict(
        dbsize_over_C=dict(mean=float(df.dbsize_over_C.mean()), min=float(df.dbsize_over_C.min()),
                           max=float(df.dbsize_over_C.max())),
        best_static_counts=df.best_static.value_counts().to_dict(),
        switches_median=float(df.switches.median()),
        max_elapsed_over_nominal_median=float((df.max_elapsed_s / exp_s).median()),
        max_elapsed_over_nominal_max=float((df.max_elapsed_s / exp_s).max()),
        mean_mr={p: float(df[f"mr_{p}_A"].mean()) for p in POL})
    sim = pd.read_csv(ROOT / "results/holdout/raw/policy.csv")
    sim = sim[sim.policy == "LRU"][["trace", "cap_frac", "miss_ratio"]]
    mg = df.merge(sim, on=["trace", "cap_frac"])
    dd = (mg["mr_allkeys-lru_A"] - mg.miss_ratio).to_numpy()
    out["descriptive"]["redis_lru_minus_sim_lru"] = dict(mean=float(dd.mean()), median=float(np.median(dd)),
                                                        p5=float(np.quantile(dd, .05)), p95=float(np.quantile(dd, .95)),
                                                        n=int(len(dd)))
    (OUT / "summary.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: (v.get("supported") if isinstance(v, dict) and "supported" in v else None)
                      for k, v in out.items() if k.startswith("RS")}, indent=1))


if __name__ == "__main__":
    main()
