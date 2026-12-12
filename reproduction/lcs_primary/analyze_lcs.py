#!/usr/bin/env python3
"""Run the ORIGINAL pre-specified analyses on the libCacheSim-conformant reruns (round 5, point 4).

Estimators, bootstrap, seeds and decision rules are the imported originals (analyze_holdout.py,
independent/analyze_independent.py, independent2/analyze_ind2.py); only the input/output directories change.
Usage: analyze_lcs.py CORPUS ; writes results/lcs_primary/<CORPUS>/summary.json and compare_old_new.json.
"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LCS = ROOT / "results/lcs_primary"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def holdout_extra(A):
    """modern5 versions of HC1-HC5 and beam-vs-replay (same definitions as headline_modern5.py)."""
    A.POOL_POLICIES["modern5"] = ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"]
    out = {"HC1": A.hc1("modern5", 0.0), "HC2": A.hc2("modern5", 0.0), "HC4": A.hc4("modern5")}
    df, out["HC3"] = A.hc3("controllers_modern5.csv")
    df.to_csv(A.OUT / "hc3_controllers_modern5.csv", index=False)
    p = df[df.group == "primary"]
    out["HC3"]["delta_range"] = [float(p.delta_mean.min()), float(p.delta_mean.max())]
    for m in (0.01, 0.005):
        out["HC3"][f"non_superior_at_{m}"] = int((p.ci_low > -m).sum())
    p3 = A.pd.read_csv(A.RAW / "p3_control.csv")
    p3 = p3[(p3.pool == "modern5") & np.isclose(p3.cost_frac, 0.0)]
    g = p3.best_static_miss_ratio - p3.independent_miss_ratio
    out["HC5"] = {"n_control_pairs": int(len(p3)), "n_ge_delta": int((g >= 0.02).sum()), "max_gain": float(g.max()),
                  "supported": bool((g >= 0.02).mean() <= 0.05)}
    for pool in ("modern6", "modern5"):
        d = A.state_aware(pool, 0.0)
        diff = d.stateaware_miss_ratio - d.independent_miss_ratio
        out[f"beam_vs_replay_{pool}"] = {**A.both(diff, d, [20261210, 6]), "better": int((diff < 0).sum()),
                                         "worse": int((diff > 0).sum())}
        out[f"live_vs_best_static_{pool}"] = A.both(d.independent_live_miss_ratio - d.best_static_miss_ratio, d,
                                                     [20261210, 7])
        out[f"means_{pool}"] = {c: float(d[c].mean()) for c in ("best_static_miss_ratio", "independent_miss_ratio",
                                "independent_live_miss_ratio", "stateaware_miss_ratio")}
        out[f"max_beam_gain_{pool}"] = d.loc[d.stateaware_gain_vs_best_static.idxmax(),
                                             ["trace", "cap_frac", "stateaware_gain_vs_best_static"]].astype(str).to_dict()
        out[f"replay_pairs_ge_delta_{pool}"] = int((d.best_static_miss_ratio - d.independent_miss_ratio >= 0.02).sum())
    return out


def flat(d, pre=""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from flat(v, f"{pre}{k}.")
        elif isinstance(v, (int, float, bool, str)) or v is None:
            yield pre + k, v


def main():
    corpus = sys.argv[1]
    dst = LCS / corpus
    shutil.copy(ROOT / f"results/{corpus}/manifest.csv", dst / "manifest.csv")
    if corpus == "holdout":
        M = load(ROOT / "reproduction/holdout/analyze_holdout.py")
        M.RAW = M.OUT = dst
    else:
        M = load(ROOT / ("reproduction/independent/analyze_independent.py" if corpus == "independent"
                         else "reproduction/independent2/analyze_ind2.py"))
        M.RAW = M.RES = dst
        if corpus == "independent2":  # libCacheSim's own LeCaR/CACHEUS runs: unaffected by our S3-FIFO
            shutil.copy(ROOT / "results/independent2/raw/libcachesim_pa.csv", dst / "libcachesim_pa.csv")
    M.main()
    new = json.loads((dst / "summary.json").read_text())
    if corpus == "holdout":
        new["modern5"] = holdout_extra(M)
        (dst / "summary.json").write_text(json.dumps(new, indent=2) + "\n")
    old = dict(flat(json.loads((ROOT / f"results/{corpus}/summary.json").read_text())))
    cmp = {k: {"old": old.get(k), "new": v} for k, v in flat(new) if old.get(k) != v}
    (dst / "compare_old_new.json").write_text(json.dumps(cmp, indent=1) + "\n")
    for k, v in cmp.items():
        if any(t in k for t in ("supported", "trace_cluster.", "counts", "pairs_ge", "shares", "global_best", "largest",
                                "delta_range", "ci_above", "ci_below", "mean_mr", "never")):
            print(k, v["old"] if not isinstance(v["old"], float) else round(v["old"], 5), "->",
                  v["new"] if not isinstance(v["new"], float) else round(v["new"], 5))


if __name__ == "__main__":
    main()
