#!/usr/bin/env python3
"""figs/stale.pdf: miss ratio after one switch on unmodified Redis and Valkey (R5a, R5b)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
R = HERE.parent / "results"
plt.rcParams.update({"font.size": 7.5, "font.family": "serif", "axes.linewidth": 0.6})
fig, axs = plt.subplots(1, 2, figsize=(3.45, 2.1), sharey=True)
for ax, d, t in zip(axs, ("lru_to_lfu", "lfu_to_lru"), (r"LRU$\to$LFU", r"LFU$\to$LRU")):
    for b, name, c in (("r5a", "Redis", "#c0392b"), ("r5b", "Valkey", "#4a6fa5")):
        a = json.loads(next((R / b).glob("*/analysis.json")).read_text())["A"][d]
        x = [10 * i + 5 for i in range(10)]
        ax.plot(x, [100 * v for v in a["stock"]["per_window_mean"]], color=c, lw=1, marker="o", ms=2, label=f"{name}, switched")
        ax.plot(x, [100 * v for v in a["static_warm_per_window_mean"]], color=c, lw=0.8, ls="--", label=f"{name}, never switched")
    ax.set_title(t, fontsize=7.5)
    ax.set_xlabel("seconds after the switch")
axs[0].set_ylabel("miss ratio (%)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, ncol=2, loc="lower center", frameon=False, fontsize=6.5)
fig.tight_layout(pad=0.3, rect=(0, 0.15, 1, 1))
fig.savefig(HERE / "figs/stale.pdf", bbox_inches="tight", pad_inches=0.02)
