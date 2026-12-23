#!/usr/bin/env python3
"""EXPLORATORY (added 2026-12-11, supervisor revision point 2): held-out headline results with the
CAR-free pool modern5 = {LRU, 2Q, S3-FIFO, ARC, SIEVE}. The pre-specified (registered) analysis used
modern6, which contains CAR; CAR disagrees with libCacheSim (2/18 configurations), so the headline is
re-reported on modern5 next to the registered modern6 values.

  HC1, HC2 : reused from results/holdout/exploratory_hc12_modern5.json (same per-pair cache below)
  HC4      : reused from results/holdout/exploratory_hc4_modern5.json
  HC3      : 17 pre-specified controllers with modern5 candidates. src/pathA_sim.cpp is NOT modified:
             a build copy (.work/pathA_sim_ctrlm5.cpp) replaces only the modern6 controller candidate
             list by modern5, and is run with --mode controllers --modern6.
  HC5      : P1 gain on the same support-matched Zipf controls as run_holdout.py (same seeds),
             --mode stateaware --state-pools modern5 --beam 1 --cost-fracs 0.
  Beam vs replay: state-aware beam MR minus replay-oracle MR (beta=0, B=4) per pair, trace-cluster CI,
             for modern6 (registered run) and modern5.
Bootstrap: analyze_holdout.cluster_ci (B=10,000; trace clusters, 9-stratum sensitivity), seeds as there.
Output: results/holdout/headline_modern5.json (+ raw caches under results/holdout/raw/headline_modern5/).
Env: WORKERS (default 6), HOLDOUT_TMP."""
import csv
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_holdout as A  # noqa: E402
import run_holdout as H  # noqa: E402
from run_noise_floor import _stable_seed, generate_support_matched_control  # noqa: E402

ROOT = A.ROOT
CACHE = A.RAW / "headline_modern5"
SRC = ROOT / "src/pathA_sim.cpp"
WORK = ROOT / ".work"
CTRL_SRC = WORK / "pathA_sim_ctrlm5.cpp"
CTRL_BIN = WORK / "pathA_sim_ctrlm5"
M6_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"};'
M5_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"};  // build copy: modern5'
DELTA = 0.02
MARGINS = (0.02, 0.01, 0.005)


def build():
    src = SRC.read_text()
    assert src.count(M6_LINE) == 1, "controller candidate line not found in pathA_sim.cpp"
    WORK.mkdir(exist_ok=True)
    CTRL_SRC.write_text(src.replace(M6_LINE, M5_LINE))
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(CTRL_BIN), str(CTRL_SRC)], check=True)


def sim(binary, mode, trace, label, cap, C, np_sz, pref, extra=()):
    cmd = [str(binary), "--mode", mode, "--trace", str(trace), "--label", label, "--family", label,
           "--source", "holdout", "--cap-frac", f"{cap:.2f}", "--C", str(C), "--np", str(np_sz),
           "--window", str(H.W), "--out-prefix", str(pref), *extra]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"{label} {mode} C={C}: {p.stderr.strip()[-300:]}")


def job(row, cap):
    out = CACHE / f"{row['trace']}__{cap:.2f}.json"
    if out.exists():
        return out
    name, wss, n = row["trace"], int(row["wss"]), int(row["refs"])
    C = max(1, round(cap * wss))
    tmpd = Path(os.environ.get("HOLDOUT_TMP", str(ROOT / ".work/holdout_tmp")))
    tmpd.mkdir(parents=True, exist_ok=True)
    res = {}
    with tempfile.TemporaryDirectory(dir=tmpd) as td:
        td = Path(td)
        sim(CTRL_BIN, "controllers", ROOT / row["path"], name, cap, C, wss, td / "c5", ["--modern6"])
        res["controllers"] = H.read(td / "c5_controllers.csv")
        seed = _stable_seed(20261201, name)
        ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
        ctrl.tofile(td / "zipf.bin")
        sim(H.BIN, "stateaware", td / "zipf.bin", name, cap, C, int(ctrl.max()) + 1, td / "p3",
            ["--state-pools", "modern5", "--beam", "1", "--cost-fracs", "0"])
        res["p3"] = H.read(td / "p3_stateaware.csv")
    for v in res.values():
        for r in v:
            r["stratum"] = row["stratum"]
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(res))
    tmp.replace(out)
    return out


def hc3(c):
    s3 = c[c.controller == "S3-FIFO"][["trace", "cap_frac", "miss_ratio"]].rename(columns={"miss_ratio": "s3"})
    rows = []
    for j, name in enumerate(A.PRIMARY):
        m = c[c.controller == name].merge(s3, on=["trace", "cap_frac"], validate="one_to_one")
        d = m.miss_ratio - m.s3
        tc = A.cluster_ci(d, m["trace"], [20261210, 3, j])
        rows.append(dict(controller=name, mean=tc["mean"], ci_low=tc["ci_low"], ci_high=tc["ci_high"],
                         n_pairs=tc["n_pairs"]))
    p = pd.DataFrame(rows)
    out = {"n_primary": int(len(p)), "per_controller": rows,
           "ci_below_zero (controller better)": int((p.ci_high < 0).sum()),
           "ci_above_zero (controller worse)": int((p.ci_low > 0).sum()),
           "largest_compatible_improvement": float(-p.ci_low.min()),
           "delta_range": [float(p["mean"].min()), float(p["mean"].max())]}
    for dm in MARGINS:
        out[f"non_superior_at_{dm}"] = int((p.ci_low > -dm).sum())
        out[f"equivalent_at_{dm}"] = int(((p.ci_low > -dm) & (p.ci_high < dm)).sum())
    return out


def hc5(p3):
    p3 = p3[(p3.pool == "modern5") & np.isclose(p3.cost_frac.astype(float), 0.0)]
    gain = p3.best_static_miss_ratio.astype(float) - p3.independent_miss_ratio.astype(float)
    share = float((gain >= DELTA).mean())
    return {"n_control_pairs": int(len(p3)), "n_ge_delta": int((gain >= DELTA).sum()), "share_ge_delta": share,
            "max_gain": float(gain.max()), "mean_gain": float(gain.mean()), "supported": bool(share <= 0.05)}


def beam_vs_replay(d, seed):
    d = d.copy()
    diff = d.stateaware_miss_ratio.astype(float) - d.independent_miss_ratio.astype(float)
    r = A.both(diff, d, seed)
    r["mean_beam_mr"] = float(d.stateaware_miss_ratio.astype(float).mean())
    r["mean_replay_mr"] = float(d.independent_miss_ratio.astype(float).mean())
    r["counts"] = {"beam_below_replay": int((diff < 0).sum()), "beam_above_replay": int((diff > 0).sum()),
                   "tied": int((diff == 0).sum())}
    r["beam_below_replay_ci_excludes_0"] = bool(r["trace_cluster"]["ci_high"] < 0)
    return r


def main():
    build()
    CACHE.mkdir(parents=True, exist_ok=True)
    man = list(csv.DictReader(open(A.OUT / "manifest.csv")))
    jobs = [(r, c) for r in man for c in H.CAPS]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "6"))) as ex:
        futs = [ex.submit(job, r, c) for r, c in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            f.result()
            if k % 10 == 0:
                print(f"headline modern5: {k}/{len(jobs)}", flush=True)
    ctrl, p3 = [], []
    for f in sorted(CACHE.glob("*.json")):
        d = json.loads(f.read_text())
        ctrl += d["controllers"]
        p3 += d["p3"]
    c = pd.DataFrame(ctrl)
    c["miss_ratio"] = c.miss_ratio.astype(float)
    c["cap_frac"] = c.cap_frac.astype(float)
    p3 = pd.DataFrame(p3)
    strat = pd.read_csv(A.OUT / "manifest.csv")[["trace", "stratum"]]

    sa5 = pd.concat([pd.read_csv(f) for f in sorted((A.RAW / "exploratory_modern5_b4").glob("*.csv"))])
    sa5 = sa5[(sa5.pool == "modern5") & (sa5.beam_width == 4) & (sa5.cost_frac == 0)]
    sa5 = sa5.drop(columns=[x for x in ("stratum",) if x in sa5.columns]).merge(strat, on="trace")
    sa6 = A.state_aware("modern6", 0.0)
    assert len(sa5) == 159 and len(sa6) == 159

    hc12 = json.loads((A.OUT / "exploratory_hc12_modern5.json").read_text())
    hc4 = json.loads((A.OUT / "exploratory_hc4_modern5.json").read_text())
    reg = json.loads((A.OUT / "summary.json").read_text())
    out = {
        "label": "exploratory headline on the CAR-free pool; registered analysis is modern6 (summary.json)",
        "pool": "modern5 (LRU, 2Q, S3-FIFO, ARC, SIEVE)",
        "settings": "held-out corpus, 159 pairs, 53 traces, W=50000, beta=0, beam 4; B=10000 trace-cluster CIs",
        "HC1_modern5": hc12["HC1_live_vs_replay_modern5"],
        "HC2_modern5": hc12["HC2_beam_gain_modern5"],
        "HC3_modern5": hc3(c),
        "HC4_modern5": hc4,
        "HC5_modern5": hc5(p3),
        "beam_minus_replay_modern5": beam_vs_replay(sa5, [20261211, 6]),
        "beam_minus_replay_modern6_registered_run": beam_vs_replay(sa6, [20261211, 6]),
        "registered_modern6": {k: reg[k] for k in reg if k.startswith("HC")},
    }
    (A.OUT / "headline_modern5.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("HC3_modern5", "HC5_modern5", "beam_minus_replay_modern5",
                                           "beam_minus_replay_modern6_registered_run")}, indent=1)[:4000])


if __name__ == "__main__":
    main()
