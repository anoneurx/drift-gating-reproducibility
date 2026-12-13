"""Figure: direction of the independent-replay error on every corpus (exploratory summary).

Left panel: live execution of the zero-cost replay schedule minus its replay value (P2);
positive = replay overstates. Right panel: state-aware beam minus replay value (P6);
negative = replay understates achievable gain. Means with 95% cluster-bootstrap CIs, read
from the result files listed in ROWS; filled marker = CI excludes 0, hollow = includes 0.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "drift_gating_latex_source" / "figs" / "fig_replay_direction.pdf"


def get(path, *keys):
    d = json.loads((ROOT / path).read_text())
    for k in keys:
        d = d[k]
    return (d["mean"], d["ci_low"], d["ci_high"])


HO = "results/lcs_primary/holdout/summary.json"
IND, CS = "results/lcs_primary/independent/summary.json", "results/reproduced_statistics/casestudy_modern5.json"
ROWS = [  # label, live-minus-replay, beam-minus-replay (None = not computed)
    ("Held-out, modern6 (pre-spec.)",
     get(HO, "HC1_live_vs_replay_modern6", "trace_cluster"),
     get(HO, "modern5", "beam_vs_replay_modern6", "trace_cluster")),
    ("Held-out, modern5 (no CAR)",
     get(HO, "modern5", "HC1", "trace_cluster"),
     get(HO, "modern5", "beam_vs_replay_modern5", "trace_cluster")),
    ("Redis 8 (pre-spec.)",
     get("results/redis_study/summary.json", "RS1_live_minus_replay", "trace_cluster"), None),
    ("Byte capacity (pre-spec.)",
     get("results/bytesim/summary.json", "BH1_live_minus_replay_bmr", "trace_cluster"), None),
    ("UMass SPC, modern5 (pre-spec.)",
     get(IND, "IC1_live_vs_replay_modern5", "trace_cluster"),
     get(IND, "secondary", "beam_vs_replay_modern5", "trace_cluster")),
    ("UMass SPC, modern6",
     get(IND, "secondary", "IC1_modern6", "trace_cluster"),
     get(IND, "secondary", "beam_vs_replay_modern6", "trace_cluster")),
    ("Web + Azure, modern5 (pre-spec.)",
     get("results/lcs_primary/independent2/summary.json", "KC1_live_vs_replay_modern5", "trace_cluster"),
     get("results/lcs_primary/independent2/summary.json", "secondary", "beam_vs_replay_modern5", "trace_cluster")),
    ("Case study, modern5",
     (lambda d: (d["mean"], d["ci_low"], d["ci_high"]))(json.loads((ROOT / CS).read_text())["live_minus_replay"]),
     (lambda d: (d["mean"], d["ci_low"], d["ci_high"]))(json.loads((ROOT / CS).read_text())["beam_minus_replay"])),
]

INK, MUTED, GRID = "#1f2328", "#6e7781", "#d0d7de"
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 7, "font.family": "serif", "axes.edgecolor": MUTED,
                     "axes.linewidth": 0.6, "xtick.color": MUTED, "ytick.color": INK})
fig, axes = plt.subplots(1, 2, figsize=(3.45, 2.2), sharey=True, gridspec_kw={"wspace": 0.08})
ys = list(range(len(ROWS)))[::-1]
titles = ["Live $-$ replay (P2)\n> 0: replay overstates", "Beam $-$ replay (P6)\n< 0: replay understates"]
for col, ax in enumerate(axes):
    ax.axvline(0, color=MUTED, lw=0.8, zorder=1)
    ax.grid(axis="x", color=GRID, lw=0.4, zorder=0)
    for y, row in zip(ys, ROWS):
        v = row[1 + col]
        if v is None:
            ax.text(0.5, y, "not computed", ha="center", va="center", fontsize=5.5, color=MUTED,
                    transform=ax.get_yaxis_transform(), bbox=dict(fc="white", ec="none", pad=0.6))
            continue
        m, lo, hi = v
        sig = lo > 0 or hi < 0
        ax.plot([lo, hi], [y, y], color=INK, lw=1.2, solid_capstyle="round", zorder=2)
        ax.plot(m, y, "o", ms=4.2, mfc=INK if sig else "white", mec=INK, mew=1.0, zorder=3)
    ax.set_title(titles[col], fontsize=6.5, color=INK, pad=3)
    ax.tick_params(axis="x", labelsize=5.5, length=2)
    ax.tick_params(axis="y", length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
axes[0].set_xlim(-0.004, 0.0135)
axes[1].set_xlim(-0.022, 0.006)
axes[0].set_yticks(ys)
axes[0].set_yticklabels([r[0] for r in ROWS])
fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02)
print("wrote", OUT)
