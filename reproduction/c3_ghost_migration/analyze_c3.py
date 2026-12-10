"""C3 analysis (exploratory). Trace-cluster bootstrap (B=10,000) of live-minus-replay
under lossy / native-ghost / history-ghost migration, and the share of the lossy gap
each recovers. Cross-checks replay and lossy-live values against the held-out study."""
import csv, glob, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
POOL = sys.argv[1] if len(sys.argv) > 1 else "modern6"
B, SEED = 10_000, 20261210
rows = [next(csv.DictReader(open(p))) for p in sorted(glob.glob(str(ROOT / f"results/c3_ghost_migration/pairs/{POOL}__*.csv")))]
f = lambda r, k: float(r[k])

# Cross-check against the published held-out pair files (modern6, beta=0).
mism = 0; checked = 0
if POOL == "modern6":
    for r in rows:
        pj = ROOT / f"results/holdout/raw/pairs/{r['trace']}__{r['cap_frac']}.json"
        if not pj.exists():
            continue
        sa = [x for x in json.load(open(pj))["state_aware"] if x["pool"] == "modern6" and x["cost_frac"] == "0.00"]
        if not sa:
            continue
        checked += 1
        s = sa[0]
        if abs(float(s["independent_miss_ratio"]) - f(r, "replay_mr")) > 1e-9 or \
           abs(float(s["independent_live_miss_ratio"]) - f(r, "live_lossy_mr")) > 1e-9:
            mism += 1

traces = sorted({r["trace"] for r in rows})
tidx = {t: i for i, t in enumerate(traces)}
T = len(traces)
def per_trace(vals):
    s = np.zeros(T); n = np.zeros(T)
    for r, v in zip(rows, vals):
        s[tidx[r["trace"]]] += v; n[tidx[r["trace"]]] += 1
    return s, n
rng = np.random.default_rng(SEED)
idx = rng.integers(0, T, size=(B, T))
def boot(vals):
    s, n = per_trace(vals)
    m = s.sum() / n.sum()
    bs = s[idx].sum(1) / n[idx].sum(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"mean": m, "ci_low": lo, "ci_high": hi}, bs
def ratio(num, den):
    sn, n = per_trace(num); sd, _ = per_trace(den)
    m = sn.sum() / sd.sum()
    bs = sn[idx].sum(1) / sd[idx].sum(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return {"mean": m, "ci_low": lo, "ci_high": hi}

rep = [f(r, "replay_mr") for r in rows]
out = {"pool": POOL, "status": "exploratory (C3; not pre-specified)", "n_pairs": len(rows), "n_traces": T,
       "bootstrap": {"B": B, "seed": SEED, "cluster": "trace"},
       "crosscheck_vs_holdout": {"pairs_checked": checked, "mismatches": mism}}
lossy = [f(r, "live_lossy_mr") - f(r, "replay_mr") for r in rows]
for v in ("lossy", "native", "history"):
    d = [f(r, f"live_{v}_mr") - f(r, "replay_mr") for r in rows]
    g = [f(r, "best_static_mr") - f(r, f"live_{v}_mr") for r in rows]
    out[f"live_minus_replay_{v}"] = boot(d)[0] | {
        "pairs_live_worse": int(sum(x > 1e-12 for x in d)),
        "pairs_live_better": int(sum(x < -1e-12 for x in d)),
        "pairs_tied": int(sum(abs(x) <= 1e-12 for x in d))}
    out[f"gain_vs_best_static_{v}"] = boot(g)[0]
    if v != "lossy":
        rec = [a - b for a, b in zip(lossy, d)]
        out[f"recovered_{v}"] = boot(rec)[0]
        out[f"share_of_lossy_gap_recovered_{v}"] = ratio(rec, lossy)
# Subset: schedules that switch and use only ghost-capable policies (no LRU, no SIEVE).
sub = [i for i, r in enumerate(rows) if int(r["replay_switches"]) > 0
       and not ({"LRU", "SIEVE"} & set(r["policies_used"].split("|")))]
out["subset_ghost_capable_only"] = {"n_pairs": len(sub)}
if sub:
    for v in ("lossy", "native", "history"):
        out["subset_ghost_capable_only"][f"mean_live_minus_replay_{v}"] = float(np.mean(
            [f(rows[i], f"live_{v}_mr") - f(rows[i], "replay_mr") for i in sub]))
out["pairs_with_switches"] = int(sum(int(r["replay_switches"]) > 0 for r in rows))
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (np.floating, float)): return round(float(o), 6)
    return o
dst = ROOT / f"results/c3_ghost_migration/summary{'' if POOL == 'modern6' else '_' + POOL}.json"
json.dump(clean(out), open(dst, "w"), indent=1)
print(json.dumps(clean(out), indent=1))
