"""Make the manuscript figures from the result directories. Vector PDF, print and CVD safe.

Usage: .venv/bin/python submission/make_figures.py
Each figure reads only files under results/ and fails if its run is missing.
"""
import glob
import json
from pathlib import Path

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission" / "manuscript" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Validated categorical slots 1-3 (dataviz reference palette, light), gray for references.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GRAY, INK, INK2 = "#8a8a8a", "#191919", "#666666"

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": 0.5, "lines.linewidth": 1.4,
    "pdf.fonttype": 42, "figure.dpi": 300})
W1 = 3.5   # one column (inches)
W2 = 7.16  # two columns


def latest(pattern):
    runs = sorted(p for p in glob.glob(str(ROOT / pattern)) if Path(p, "DONE").exists())
    if not runs:
        raise FileNotFoundError(pattern)
    return Path(runs[-1])


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print("wrote", OUT / f"{name}.pdf")


def fig_r1_transient():
    a = json.loads((latest("results/r1_eviction/2*") / "analysis.json").read_text())
    fig, ax = plt.subplots(figsize=(W1, 2.0))
    for d, color, label in (("lru_to_lfu", BLUE, "LRU→LFU"), ("lfu_to_lru", ORANGE, "LFU→LRU")):
        pw = a["directions"][d]["per_window"]
        x = [p["after_switch_index"] + 1 for p in pw]
        y = [100 * p["excess_vs_warm"]["mean_diff"] for p in pw]
        lo = [100 * p["excess_vs_warm"]["ci_low"] for p in pw]
        hi = [100 * p["excess_vs_warm"]["ci_high"] for p in pw]
        ax.fill_between(x, lo, hi, color=color, alpha=0.18, linewidth=0)
        ax.plot(x, y, color=color, marker="o", markersize=3)
        ax.annotate(label, (x[2], y[2]), xytext=(6, 2 if d == "lru_to_lfu" else -10),
                    textcoords="offset points", color=INK, fontsize=7)
    ax.axhline(0, color=GRAY, linewidth=0.8)
    ax.set_xlabel("10 s window after the switch")
    ax.set_ylabel("Miss-ratio excess over\nstatic target (points)")
    ax.set_xticks(range(1, 11))
    save(fig, "r1_transient")


def fig_r5ab_transient():
    a = json.loads((ROOT / "results/r5/r5ab.json").read_text())["servers"]
    fig, axes = plt.subplots(2, 2, figsize=(W2, 3.9), sharex=True)
    x = list(range(1, 11))
    for row, (srv, name) in zip(axes, (("redis", "Redis 8.0.6"), ("valkey", "Valkey 9.2.2"))):
        for ax, d, title in zip(row, ("lru_to_lfu", "lfu_to_lru"), ("LRU→LFU", "LFU→LRU")):
            v = a[srv]["directions"][d]["per_window_mean"]
            ax.plot(x, [100 * m for m in v["static_warm"]], color=GRAY, linewidth=2.5, label="static target")
            for cond, color, mk, label in (("stock", BLUE, "o", "unmodified"), ("eager", ORANGE, "s", "eager"),
                                           ("lazy", AQUA, "^", "lazy"), ("eager_v3", INK, "x", "eager, frequency kept")):
                if cond in v:
                    ax.plot(x, [100 * m for m in v[cond]], color=color, marker=mk, markersize=3.5, label=label,
                            linestyle="--" if cond in ("lazy", "eager_v3") else "-")
            ax.set_title(f"{name}, {title}", color=INK)
            ax.set_xticks(x)
        row[0].set_ylabel("Miss ratio (%)")
    for ax in axes[1]:
        ax.set_xlabel("10 s window after the switch")
    h, l = axes[0][1].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.02))
    fig.tight_layout()
    save(fig, "r5ab_transient")


def fig_k2_toggle():
    a = json.loads((latest("results/k2/2*") / "analysis.json").read_text())
    fig, ax = plt.subplots(figsize=(W1, 2.0))
    for cond, color, label, dx in (("mglru_to_classic", BLUE, "MGLRU→classic", -0.03),
                                   ("classic_to_mglru", ORANGE, "classic→MGLRU", 0.03)):
        es = sorted((e for e in a if e["condition"] == cond), key=lambda e: e["size_gib"])
        x = [e["size_gib"] * (1 + dx) for e in es]
        y = [e["toggle_s"]["mean"] * 1e3 for e in es]
        err = [[y_ - e["toggle_s"]["ci_low"] * 1e3 for y_, e in zip(y, es)],
               [e["toggle_s"]["ci_high"] * 1e3 - y_ for y_, e in zip(y, es)]]
        ax.errorbar(x, y, yerr=err, color=color, marker="o", markersize=3, capsize=2,
                    elinewidth=0.8, label=label)
    ax.set_xscale("log", base=2)
    ax.set_xticks([0.25, 0.5, 1, 2, 4], ["0.25", "0.5", "1", "2", "4"])
    ax.set_xlabel("Resident page cache (GiB)")
    ax.set_ylabel("lru_gen write time (ms)")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "k2_toggle")


def fig_r2_transient():
    a = json.loads((latest("results/r2/2*") / "analysis.json").read_text())["A"]
    fig, axes = plt.subplots(1, 2, figsize=(W2, 2.1), sharey=False)
    for ax, d, title in zip(axes, ("lru_to_lfu", "lfu_to_lru"), ("LRU→LFU", "LFU→LRU")):
        v = a[d]
        x = list(range(1, 11))
        ax.fill_between(x, [100 * b for b in v["band"]["low"]], [100 * b for b in v["band"]["high"]],
                        color=GRAY, alpha=0.2, linewidth=0, label="static target (range of 5 runs)")
        for cond, color, label in (("stock", BLUE, "stock"), ("eager", ORANGE, "eager"),
                                   ("lazy", AQUA, "lazy")):
            ax.plot(x, [100 * m for m in v[cond]["per_window_mean"]], color=color, marker="o",
                    markersize=3, label=label)
        ax.set_title(title, color=INK)
        ax.set_xticks(x)
        ax.set_xlabel("10 s window after the switch")
    axes[0].set_ylabel("Miss ratio (%)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper center", ncol=4, bbox_to_anchor=(0.5, -0.02))
    save(fig, "r2_transient")


def fig_r2_blocking():
    b = json.loads((latest("results/r2/2*") / "analysis.json").read_text())["B"]
    fig, ax = plt.subplots(figsize=(W1, 2.1))
    styles = {("eager", "lru_to_lfu"): (BLUE, "-", "eager, LRU→LFU"),
              ("eager", "lfu_to_lru"): (BLUE, "--", "eager, LFU→LRU"),
              ("lazy", "lru_to_lfu"): (ORANGE, "-", "lazy, LRU→LFU"),
              ("lazy", "lfu_to_lru"): (ORANGE, "--", "lazy, LFU→LRU")}
    for (mode, d), (color, ls, label) in styles.items():
        es = sorted((e for e in b if e["mode"] == mode and e["direction"] == d), key=lambda e: e["keys"])
        x = [e["keys"] for e in es]
        y = [max(e["lru_translate_usec"]["mean"], 1) / 1e3 for e in es]
        ax.plot(x, y, color=color, linestyle=ls, marker="o", markersize=3, label=label)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Keys in the database")
    ax.set_ylabel("Server time in policy change (ms)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=6.5)
    save(fig, "r2_blocking")


def fig_r3_decision():
    a = json.loads((ROOT / "results/r3/20261218T224220Z/analysis.json").read_text())["per_workload"]
    names = list(a.keys())
    fig, ax = plt.subplots(figsize=(W1, 0.22 * len(names) + 0.6))
    for i, n in enumerate(names):
        for key, color, off in (("online_patched_minus_best_static", BLUE, -0.15),
                                ("oracle_patched_minus_best_static", ORANGE, 0.15)):
            e = a[n][key]
            y = i + off
            ax.plot([100 * e["ci_low"], 100 * e["ci_high"]], [y, y], color=color, linewidth=1.2)
            ax.plot([100 * e["mean_diff"]], [y], "o", color=color, markersize=3.5)
    ax.axvline(0, color=GRAY, linewidth=0.8)
    ax.set_yticks(range(len(names)), [n.replace("_s101", "").replace("_", " ") for n in names])
    ax.invert_yaxis()
    ax.set_xlabel("Miss ratio minus best static (points)")
    ax.plot([], [], "o-", color=BLUE, label="online, patched")
    ax.plot([], [], "o-", color=ORANGE, label="oracle, patched")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "r3_decision")


def fig_r4a_transient():
    a = json.loads((latest("results/r4a/2*") / "analysis.json").read_text())["A"]["lfu_to_lru"]
    fig, ax = plt.subplots(figsize=(W1, 2.1))
    x = list(range(1, 11))
    ax.fill_between(x, [100 * b for b in a["band"]["low"]], [100 * b for b in a["band"]["high"]],
                    color=GRAY, alpha=0.2, linewidth=0, label="static LRU (range of 5 runs)")
    for cond, color, label in (("stock", BLUE, "stock"), ("eager_v1", ORANGE, "eager v1"),
                               ("eager_v2", AQUA, "eager v2")):
        ax.plot(x, [100 * m for m in a[cond]["per_window_mean"]], color=color, marker="o",
                markersize=3, label=label)
    ax.set_xticks(x)
    ax.set_xlabel("10 s window after the LFU→LRU switch")
    ax.set_ylabel("Miss ratio (%)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=6.5)
    save(fig, "r4a_transient")


def fig_r4b_decision():
    # Synthetic from the first run, traces from the repeat (rule logged in the plan).
    a = json.loads((ROOT / "results" / "r4" / "r4b_combined.json").read_text())["per_workload"]
    names = list(a.keys())
    fig, ax = plt.subplots(figsize=(W1, 0.22 * len(names) + 0.6))
    for i, n in enumerate(names):
        for key, color, off in (("shadow_patched_minus_best_static", BLUE, -0.2),
                                ("online_patched_minus_best_static", GRAY, 0.0),
                                ("oracle_patched_minus_best_static", ORANGE, 0.2)):
            e = a[n][key]
            y = i + off
            ax.plot([100 * e["ci_low"], 100 * e["ci_high"]], [y, y], color=color, linewidth=1.2)
            ax.plot([100 * e["mean_diff"]], [y], "o", color=color, markersize=3.5)
    ax.axvline(0, color=INK2, linewidth=0.8)
    ax.set_yticks(range(len(names)), [n.replace("_s202", "").replace("_", " ") for n in names])
    ax.invert_yaxis()
    ax.set_xlabel("Miss ratio minus best static (points)")
    ax.plot([], [], "o-", color=BLUE, label="shadow controller")
    ax.plot([], [], "o-", color=GRAY, label="window controller")
    ax.plot([], [], "o-", color=ORANGE, label="oracle")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, fontsize=6.5)
    save(fig, "r4b_decision")


if __name__ == "__main__":
    import sys
    todo = sys.argv[1:] or ["r5ab_transient", "k2_toggle", "r2_blocking", "r3_decision",
                            "r4a_transient", "r4b_decision"]
    for name in todo:
        globals()[f"fig_{name}"]()
