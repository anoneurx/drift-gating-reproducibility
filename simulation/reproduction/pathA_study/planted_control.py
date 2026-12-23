#!/usr/bin/env python3
"""Planted positive / negative control for HAP (synthetic, known ground truth).

NOT a real-workload result. Design and pass criteria are pre-stated in
PLANTED_CONTROL_SPEC.md (committed before this script was first run).

Usage:  python3 reproduction/pathA_study/planted_control.py
Needs:  src/pathA_sim (make build)
Writes: results/planted_control/{planted_oracle.csv, planted_live.csv, planted_summary.json}
"""
from __future__ import annotations

import json
import platform
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "src" / "pathA_sim"
OUT = ROOT / "results" / "planted_control"
BASE_SEED = 20261209
N_TOTAL = 1_100_000
WARM = 100_000  # simulator rule: min(100000, 0.1 N)
CAPS = [1000, 4000]
SEEDS = 3
WINDOWS = [5000, 10000, 50000]
THRESH = 0.02

# (layout, list of (phase, eval_length)); the warm-up is prepended to the first phase.
LAYOUTS = {
    "AB_aligned": [("A", 500_000), ("B", 500_000)],
    "BA_aligned": [("B", 500_000), ("A", 500_000)],
    "AB_misaligned": [("A", 525_000), ("B", 475_000)],
    "ABAB": [("A", 250_000), ("B", 250_000), ("A", 250_000), ("B", 250_000)],
    "A_only": [("A", 1_000_000)],
    "B_only": [("B", 1_000_000)],
}
PLANTED = ["AB_aligned", "BA_aligned", "AB_misaligned", "ABAB"]
NEGATIVE = ["A_only", "B_only"]


class Gen:
    """Stateful generator so a phase that recurs continues its loop/hot set."""

    def __init__(self, C: int, rng: np.random.Generator):
        self.L = int(1.5 * C)
        self.H = int(0.5 * C)
        self.rng = rng
        self.loop_pos = 0
        self.loop_base = 0
        self.hot_base = self.L
        self.next_cold = self.L + self.H

    def phase_a(self, n: int) -> np.ndarray:
        idx = (self.loop_pos + np.arange(n)) % self.L
        self.loop_pos = (self.loop_pos + n) % self.L
        return (self.loop_base + idx).astype(np.uint32)

    def phase_b(self, n: int) -> np.ndarray:
        hot = self.rng.random(n) < 0.8
        out = np.empty(n, dtype=np.uint32)
        out[hot] = self.hot_base + self.rng.integers(0, self.H, size=int(hot.sum()))
        n_cold = int((~hot).sum())
        out[~hot] = np.arange(self.next_cold, self.next_cold + n_cold, dtype=np.uint32)
        self.next_cold += n_cold
        return out


def make_trace(layout: str, C: int, seed_idx: int):
    gen = Gen(C, np.random.default_rng([BASE_SEED, seed_idx]))
    parts, bounds, pos = [], [], 0
    for k, (phase, n) in enumerate(LAYOUTS[layout]):
        n_ref = n + (WARM if k == 0 else 0)
        parts.append(gen.phase_a(n_ref) if phase == "A" else gen.phase_b(n_ref))
        if k > 0:
            bounds.append(pos)
        pos += n
    refs = np.concatenate(parts)
    assert len(refs) == N_TOTAL, (layout, len(refs))
    return refs, bounds


def run(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{res.stderr}")


def main():
    if not SIM.exists():
        sys.exit("build the simulator first: make build")
    OUT.mkdir(parents=True, exist_ok=True)
    oracle_rows, live_rows, idx = [], [], 0
    with tempfile.TemporaryDirectory(prefix="planted_") as td:
        td = Path(td)
        for layout in PLANTED + NEGATIVE:
            for C in CAPS:
                for s in range(SEEDS):
                    refs, bounds = make_trace(layout, C, idx)
                    label = f"planted_{layout}_C{C}_s{s}"
                    tr = td / f"{label}.bin"
                    refs.astype("<u4").tofile(tr)
                    np_size = 1 << int(np.ceil(np.log2(int(refs.max()) + 2)))
                    common = ["--trace", str(tr), "--label", label, "--family", layout,
                              "--source", "synthetic_planted", "--cap-frac", "planted",
                              "--C", str(C), "--np", str(np_size)]
                    run([str(SIM), "--mode", "multifinesweep", "--windows",
                         ",".join(map(str, WINDOWS)), *common, "--out-prefix", str(td / "o")])
                    o = pd.read_csv(td / "o_finesweep.csv")
                    run([str(SIM), "--mode", "live", "--window", "50000", *common,
                         "--out-prefix", str(td / "l")])
                    lv = pd.read_csv(td / "l_live.csv")
                    meta = dict(layout=layout, kind="planted" if layout in PLANTED else "negative",
                                C_target=C, seed_index=idx, seed=f"[{BASE_SEED},{idx}]",
                                boundaries_eval_offset=";".join(map(str, bounds)))
                    for k, v in meta.items():
                        o[k] = v
                        lv[k] = v
                    oracle_rows.append(o)
                    live_rows.append(lv)
                    print(f"done {label}", flush=True)
                    idx += 1
    oracle = pd.concat(oracle_rows, ignore_index=True)
    live = pd.concat(live_rows, ignore_index=True)
    oracle.to_csv(OUT / "planted_oracle.csv", index=False)
    live.to_csv(OUT / "planted_live.csv", index=False)

    # ---- pre-stated criteria ----
    s = {}
    pl, ng = oracle[oracle.kind == "planted"], oracle[oracle.kind == "negative"]
    for W in WINDOWS:
        p0 = pl[(pl.window == W) & (pl.cost_frac == 0)]
        n0 = ng[(ng.window == W) & (ng.cost_frac == 0)]
        s[f"W{W}"] = {
            "planted_gain_gt_0.02": f"{int((p0.net_gain_vs_best > THRESH).sum())}/{len(p0)}",
            "planted_mean_gain_beta0": float(p0.net_gain_vs_best.mean()),
            "planted_min_gain_beta0": float(p0.net_gain_vs_best.min()),
            "negative_gain_gt_0.02": f"{int((n0.net_gain_vs_best > THRESH).sum())}/{len(n0)}",
            "negative_max_gain_beta0": float(n0.net_gain_vs_best.max()),
            "planted_mean_gain_by_beta": {
                str(c): float(g.net_gain_vs_best.mean())
                for c, g in pl[pl.window == W].groupby("cost_frac")},
            "planted_best_static_policies_beta0": p0.best_static.value_counts().to_dict(),
        }
    p50 = pl[(pl.window == 50000) & (pl.cost_frac == 0)]
    pc1_count = int((p50.net_gain_vs_best > THRESH).sum())
    monotone = all(
        (g.sort_values("cost_frac").net_gain_vs_best.diff().dropna() <= 1e-12).all()
        for _, g in pl.groupby(["trace", "window"]))
    m0 = pl[pl.cost_frac == 0].net_gain_vs_best.mean()
    m1 = pl[pl.cost_frac == 1.0].net_gain_vs_best.mean()
    n50 = ng[(ng.window == 50000) & (ng.cost_frac == 0)]

    # live audit (descriptive)
    best = pl[(pl.window == 50000) & (pl.cost_frac == 0)][["trace", "best_static_miss_ratio"]]
    lp = live[(live.kind == "planted") & (live.cost_frac == 0)].merge(best, on="trace")
    lp["live_gain"] = lp.best_static_miss_ratio - lp.live_miss_ratio

    # NC2 from existing noise-floor data
    nf = pd.read_csv(ROOT / "results/raw/noise_floor.csv", low_memory=False)
    nf = nf[(nf.record_type == "observation") &
            nf.control_type.isin(["iid_zipf", "support_matched_zipf"]) & (nf.cost_frac == 0)]
    nc2 = {}
    for W in (50000, 5000):
        g = nf[nf.window == W]
        nc2[f"W{W}"] = {"ge_0.02": int((g.net_gain_vs_best >= THRESH).sum()), "n": int(len(g)),
                        "rate": float((g.net_gain_vs_best >= THRESH).mean())}

    summary = {
        "label": "synthetic positive control (known ground truth), not a real-workload result",
        "spec": "PLANTED_CONTROL_SPEC.md",
        "PC1": {"rule": ">= 16/24 planted traces with gain > 0.02 at beta=0, W=50k",
                "result": f"{pc1_count}/{len(p50)}", "pass": pc1_count >= 16},
        "PC2": {"rule": "gain non-increasing in beta for every planted trace and W; mean(beta=1) < mean(beta=0)",
                "monotone": bool(monotone), "mean_beta0": float(m0), "mean_beta1": float(m1),
                "pass": bool(monotone and m1 < m0)},
        "NC1": {"rule": "all 12 negative traces gain <= 0.02 at beta=0, W=50k",
                "result": f"{int((n50.net_gain_vs_best <= THRESH).sum())}/{len(n50)} <= 0.02",
                "max_gain": float(n50.net_gain_vs_best.max()),
                "pass": bool((n50.net_gain_vs_best <= THRESH).all())},
        "NC2_existing_zipf_false_positive": nc2,
        "P2_live_descriptive_W50k_beta0": {
            "live_gain_gt_0.02": f"{int((lp.live_gain > THRESH).sum())}/{len(lp)}",
            "mean_live_gain": float(lp.live_gain.mean()),
            "mean_independent_gain": float((lp.best_static_miss_ratio - lp.independent_miss_ratio).mean()),
        },
        "by_window": s,
        "provenance": {
            "command": "python3 reproduction/pathA_study/planted_control.py",
            "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                     capture_output=True, text=True).stdout.strip(),
            "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "machine": f"{platform.node()} {platform.machine()} {platform.system()} {platform.release()}",
            "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "base_seed": BASE_SEED,
        },
    }
    (OUT / "planted_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in ("PC1", "PC2", "NC1", "NC2_existing_zipf_false_positive",
                                              "P2_live_descriptive_W50k_beta0")}, indent=1))


if __name__ == "__main__":
    main()
