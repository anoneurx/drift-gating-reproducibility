#!/usr/bin/env python3
"""Figure 1 of the combined paper.
(a) live minus replay per held-out pair against C/W (results/frozen/holdout/state_aware.csv, modern5, beta=0).
(b) Redis throughput around a policy switch, R9 (runtime-policy-switching/results/r9/runs.jsonl).
Writes figs/fig1.pdf and figs/fig1_numbers.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent if (HERE.parent / "simulation").exists() else Path.home() / "Projects/runtime-policy-switching"
ROOT = REPO / "simulation"
R9 = REPO / "results/r9/runs.jsonl"   # unpack runs.jsonl.xz first
plt.rcParams.update({"font.size": 7.5, "font.family": "serif", "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6})


def panel_a(ax, nums):
    d = pd.read_csv(ROOT / "results/frozen/holdout/state_aware.csv")
    d = d[(d.pool == "modern5") & (d.beam_width == 4) & np.isclose(d.cost_frac, 0)].copy()
    d["err"] = d.independent_live_miss_ratio - d.independent_miss_ratio
    d["cw"] = d.C / d.window
    mat = d.err.abs() >= 0.02
    ax.axhspan(-0.02, 0.02, color="0.92", lw=0)
    ax.scatter(d.cw[~mat], d.err[~mat], s=6, c="#4a6fa5", lw=0, label=r"$|d|<\delta$")
    ax.scatter(d.cw[mat], d.err[mat], s=9, c="#c0392b", lw=0, label=r"$|d|\geq\delta$")
    ax.axvline(1, color="0.4", lw=0.6, ls="--")
    ax.set_xscale("log")
    ax.set_xlabel(r"capacity / window, $C/W$")
    ax.set_ylabel(r"live $-$ replay, $d$")
    ax.set_title("(a) Replay error, 159 held-out pairs", fontsize=7.5)
    ax.legend(frameon=False, loc="upper left", handletextpad=0.2)
    bins = [(0, 0.1), (0.1, 1), (1, 1e9)]
    nums["by_cw"] = {f"{lo}-{hi}": {"n": int(((d.cw >= lo) & (d.cw < hi)).sum()),
                                    "mean_err": float(d.err[(d.cw >= lo) & (d.cw < hi)].mean()),
                                    "material": int((mat & (d.cw >= lo) & (d.cw < hi)).sum())}
                     for lo, hi in bins}


def rates(o):
    s = np.array(o["samples"], float)
    t, c = s[:, 0] - o["switch"]["t"], s[:, 1]
    r = np.diff(c) / np.diff(t)
    tm = (t[1:] + t[:-1]) / 2
    base = r[(tm >= -6) & (tm < -1)].mean()
    return tm, r / base


def panel_b(ax, nums):
    if not R9.exists():
        ax.text(0.5, 0.5, "R9 pending", ha="center", transform=ax.transAxes)
        return
    runs = [json.loads(l) for l in R9.read_text().splitlines() if l.strip()]
    sel = [o for o in runs if o["system"] == "redis" and o["scenario"] == "read" and o["direction"] == "lru_to_lfu"]
    grid = np.arange(-6, 12, 0.1)
    for mode, col in (("stock", "0.3"), ("eager", "#c0392b"), ("lazy", "#4a6fa5")):
        ys = [np.interp(grid, *rates(o)) for o in sel if o["mode"] == mode]
        if ys:
            ax.plot(grid, np.mean(ys, 0), color=col, lw=0.9, label=f"{mode} (n={len(ys)})")
    ax.axvline(0, color="0.4", lw=0.6, ls="--")
    ax.set_xlim(-3, 6)
    ax.set_ylim(0, 1.15)
    ax.set_xlabel("seconds from the switch")
    ax.set_ylabel("throughput / baseline")
    ax.set_title(r"(b) Redis, LRU$\to$LFU, 2M keys, saturating load", fontsize=7.5)
    ax.legend(frameon=False, loc="lower right", handletextpad=0.3)


def main():
    nums = {}
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.2))
    panel_a(axs[0], nums)
    panel_b(axs[1], nums)
    fig.tight_layout(pad=0.3, w_pad=1.2)
    (HERE / "figs").mkdir(exist_ok=True)
    fig.savefig(HERE / "figs/fig1.pdf")
    (HERE / "figs/fig1_numbers.json").write_text(json.dumps(nums, indent=1) + "\n")
    print(json.dumps(nums, indent=1))


if __name__ == "__main__":
    main()
