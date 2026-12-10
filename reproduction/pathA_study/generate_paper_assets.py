#!/usr/bin/env python3
"""Generate all LaTeX tables, figures, and exploratory H3 stats directly from Path A CSVs."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import numpy as np
import scipy.optimize as opt
import scipy.stats as stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from headroom_bootstrap import cluster_ci, holm

# Match the manuscript's serif body text and embed TrueType (Type 42) glyphs so
# the figures do not introduce Type 3 fonts into the PDF/TAPS pipeline.
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 9,
})

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
# Canonical evidence lives in results/raw. The former default
# (reproduction/pathA_study/results) is a stale mirror and must not be
# used for manuscript assets.
RESULTS = ROOT / "results" / "raw"
TEX_DIR = ROOT / "drift_gating_latex_source"
FIG_DIR = TEX_DIR / "figs"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(name):
    with open(RESULTS / name, newline="") as fh:
        return list(csv.DictReader(fh))


def holm_correction(pvals):
    n = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    corrected = [0.0] * n
    for rank, (orig_i, p) in enumerate(indexed):
        corrected[orig_i] = min(1.0, p * (n - rank))
    order = [i for i, _ in sorted(enumerate(pvals), key=lambda x: x[1])]
    mx = 0.0
    for i in order:
        corrected[i] = max(corrected[i], mx)
        mx = corrected[i]
    return corrected


def tex_esc(s):
    return s.replace("_", r"\_")


def main():
    global RESULTS
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=str(RESULTS))
    ap.add_argument(
        "--figures-only",
        action="store_true",
        help="regenerate only the paper figures; leave all generated .tex tables untouched",
    )
    args = ap.parse_args()
    RESULTS = Path(args.results_dir)
    figures_only = args.figures_only

    def write_tex(name, lines):
        if not figures_only:
            (TEX_DIR / name).write_text("\n".join(lines) + "\n")

    manifest = load_csv("manifest.csv")
    ora = load_csv("oracle_summary.csv")
    w100 = load_csv("oracle_summary_w100000.csv")
    pol = load_csv("oracle_policy.csv")
    ctrl = load_csv("controllers.csv")
    feat = {r["trace"]: r for r in load_csv("features.csv")}
    csweep = load_csv("cost_sweep.csv")
    cdiag = load_csv("ctrl_diag.csv")

    c_rows = [r for r in ora if float(r["switch_cost"]) > 0]
    z_rows = [r for r in ora if float(r["switch_cost"]) == 0]
    w100_c = [r for r in w100 if float(r["switch_cost"]) > 0]
    w100_z = [r for r in w100 if float(r["switch_cost"]) == 0]

    # ── 1. Table: Corpus Summary ───────────────────────────────────────────
    src_labels = {
        "real_app_pageref": "Real-app page traces (SQLite, git, Python)",
        "instrumented_program": "Instrumented programs (15 kernels)",
        "fiu_public": "Public FIU block-I/O traces",
        "pdl_public": "Public PDL cache/storage traces",
    }
    lines = [
        r"\begin{tabular}{lrrrr}",
        r"\toprule",
        r"Source & Families & Traces & Refs (mean) & WSS (median) \\",
        r"\midrule",
    ]
    for src in ("real_app_pageref", "instrumented_program", "fiu_public", "pdl_public"):
        sub = [m for m in manifest if m["source"] == src]
        fams = len(set(m["family"] for m in sub))
        refs_m = np.mean([int(m["refs"]) for m in sub]) / 1e6
        wss_med = np.median([int(m["wss"]) for m in sub])
        lines.append(f"{src_labels[src]} & {fams} & {len(sub)} & {refs_m:.2f}M & {wss_med:,.0f} \\\\")
    lines += [
        r"\midrule",
        f"Total & {len(set(m['family'] for m in manifest))} & {len(manifest)} & "
        f"{np.mean([int(m['refs']) for m in manifest])/1e6:.2f}M & "
        f"{np.median([int(m['wss']) for m in manifest]):,.0f} \\\\",
        r"\bottomrule",
        r"\end{tabular}",
    ]
    write_tex("table_sources.tex", lines)

    # ── 2. Table: H1 Independent-Replay Oracle Gain by Source & Window ─────
    lines = [
        r"\begin{tabular}{lllrrrrr}",
        r"\toprule",
        r"Source & Pool & Cost & $n$ & Mean $g$ & $p_{90}$ $g$ & Max $g$ & $\ge 0.02$ \\",
        r"\midrule",
    ]
    for src, sname in [
        ("real_app_pageref", "Real-app"),
        ("instrumented_program", "Prog."),
        ("fiu_public", "FIU"),
        ("pdl_public", "PDL"),
    ]:
        for tag, pool in [("$c=C$", c_rows), ("$c=0$", z_rows)]:
            vals = np.array([float(r["net_gain_vs_best"]) for r in pool if r["source"] == src])
            cnt = int((vals >= 0.02).sum())
            lines.append(
                f"{sname} & all21 & {tag} & {len(vals)} & {vals.mean():.4f} & "
                f"{np.quantile(vals, 0.9):.4f} & {vals.max():.4f} & {cnt}/{len(vals)} \\\\"
            )
    lines.append(r"\midrule")
    for label, cost_label, pool in [
        ("All ($W=50$k)", "$c=C$", c_rows),
        ("All ($W=100$k)", "$c=C$", w100_c),
        ("All ($W=50$k)", "$c=0$", z_rows),
        ("All ($W=100$k)", "$c=0$", w100_z),
    ]:
        vals = np.array([float(r["net_gain_vs_best"]) for r in pool])
        cnt = int((vals >= 0.02).sum())
        lines.append(
            f"{label} & all21 & {cost_label} & {len(vals)} & {vals.mean():.4f} & "
            f"{np.quantile(vals, 0.9):.4f} & {vals.max():.4f} & {cnt}/{len(vals)} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_h1.tex", lines)

    # ── 3. Table: Static Policies Summary ──────────────────────────────────
    best_counts = Counter(r["best_static"] for r in c_rows)
    pol_mr, pol_ns = {}, {}
    for r in pol:
        pol_mr.setdefault(r["policy"], []).append(float(r["miss_ratio"]))
        pol_ns.setdefault(r["policy"], []).append(float(r["ns_per_ref"]))
    ranked_pols = sorted(pol_mr.keys(), key=lambda p: np.mean(pol_mr[p]))

    lines = [
        r"\begin{tabular}{llrrrr}",
        r"\toprule",
        r"Pool & Policy & Mean MR & Med. MR & Best (\#/264) & ns/ref \\",
        r"\midrule",
    ]
    for p in ranked_pols:
        mr = np.array(pol_mr[p])
        ns = np.mean(pol_ns[p])
        lines.append(f"all21 & {tex_esc(p)} & {mr.mean():.4f} & {np.median(mr):.4f} & {best_counts[p]} & {ns:.1f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_policies.tex", lines)

    # ── 4. Table: H2 Controllers vs S3-FIFO (2-sided Wilcoxon + Cluster CI) ──
    s3_mr = {(r["trace"], r["cap_frac"]): float(r["miss_ratio"]) for r in pol if r["policy"] == "S3-FIFO"}
    s3_ns_mean = np.mean([float(r["ns_per_ref"]) for r in pol if r["policy"] == "S3-FIFO"])
    s3_mr_mean = np.mean(list(s3_mr.values()))

    # Two labelled blocks.  Protocol commit ab5841c (PATH_A_STUDY_PROTOCOL.md)
    # lists 17 controllers (5 triggers x 3 budgets + OracleTrig + ContShadow):
    # these form the primary multiplicity family (Holm over m=17).  The two
    # bandit selectors (added 2026-12-04) and the two expert-weighted variants
    # were added after the protocol commit and are reported post hoc; their
    # Holm values are the sensitivity correction over all m=21.
    PRIMARY_17 = [
        "ADWIN-high", "ADWIN-low", "ADWIN-med",
        "CUSUM-high", "CUSUM-low", "CUSUM-med",
        "ContShadow", "OracleTrig",
        "PH-high", "PH-low", "PH-med",
        "Periodic-high", "Periodic-low", "Periodic-med",
        "Random-high", "Random-low", "Random-med",
    ]
    POSTHOC_4 = ["Bandit-EpsGreedy", "Bandit-UCB", "CACHEUS-EW", "LeCaR-EW"]
    # Bootstrap seed labels are kept from the earlier 19/2 grouping so that
    # every per-controller CI is unchanged by the regrouping (only Holm changes).
    CI_SEED_LABEL = {n: "primary19" for n in PRIMARY_17 + ["Bandit-EpsGreedy", "Bandit-UCB"]}
    CI_SEED_LABEL.update({"CACHEUS-EW": "all21", "LeCaR-EW": "all21"})

    def controller_rows(names, label):
        """Return (rows, raw family p-values) for a block of controllers."""
        rows, raw_p, raw_p_fam = [], [], []
        for cname in names:
            sub = [r for r in ctrl if r["controller"] == cname]
            clusters = {}
            for r in sub:
                clusters.setdefault(r["family"], []).append(
                    float(r["miss_ratio"]) - s3_mr[(r["trace"], r["cap_frac"])]
                )
            point, ci_lo, ci_hi = cluster_ci(clusters, ("h2", CI_SEED_LABEL[cname], cname))
            fam_means = np.array(
                [np.mean(values) for _, values in sorted(clusters.items())]
            )
            try:
                _, p_fam = stats.wilcoxon(
                    fam_means, alternative="two-sided", zero_method="wilcox"
                )
                if not np.isfinite(p_fam):
                    p_fam = 1.0
            except ValueError:
                p_fam = 1.0
            ranks = stats.rankdata(np.abs(fam_means))
            w_pos = ranks[fam_means > 0].sum()
            w_neg = ranks[fam_means < 0].sum()
            rb_fam = (w_pos - w_neg) / max(1e-12, w_pos + w_neg)
            raw_p.append(p_fam)
            raw_p_fam.append(p_fam)
            rows.append({
                "name": cname,
                "dmean": point,
                "ci_lo": ci_lo,
                "ci_hi": ci_hi,
                "rb": rb_fam,
                "sw": float(np.mean([float(r["switches"]) for r in sub])),
                "ev": float(np.mean([float(r["shadow_evals"]) for r in sub])),
                "ns": float(np.mean([float(r["ns_per_ref"]) for r in sub])),
            })
        return rows, raw_p

    primary_rows, primary_p = controller_rows(PRIMARY_17, "primary17")
    post_rows, post_p = controller_rows(POSTHOC_4, "posthoc4")
    primary_holm = holm(primary_p)
    all_holm = holm(primary_p + post_p)
    post_holm = all_holm[len(primary_p):]

    def pstr(cp):
        if cp < 1e-3:
            mant, exp = f"{cp:.1e}".split("e")
            return f"${mant}\\times 10^{{{int(exp)}}}$"
        return f"{cp:.3f}"

    def block_rows(rows, corrections):
        out = []
        for row, cp in sorted(
            zip(rows, corrections), key=lambda item: item[0]["dmean"]
        ):
            out.append(
                f"controller6 & {tex_esc(row['name'])} & "
                f"{row['dmean']:+.4f} [{row['ci_lo']:+.4f}, {row['ci_hi']:+.4f}] & "
                f"{pstr(cp)} & {row['rb']:+.2f} & {row['sw']:.2f} & "
                f"{row['ev']:.1f} & {row['ns']:.1f} \\\\"
            )
        return out

    lines = [
        r"\begin{tabular}{lllrrrrr}",
        r"\toprule",
        r"Pool & Controller & $\Delta$ MR [95\% Cluster CI] & $p_{\text{fam,Holm}}$ & $r_b$ & Sw. & Evals & ns/ref \\",
        r"\midrule",
        f"controller6 & S3-FIFO (static) & 0.0000 [---] & --- & --- & 0.00 & 0.0 & {s3_ns_mean:.1f} \\\\",
        r"\midrule",
        r"\multicolumn{8}{l}{\emph{Pre-specified (protocol commit) primary controllers ($m=17$; Holm over $m=17$)}} \\",
    ]
    lines += block_rows(primary_rows, primary_holm)
    lines += [
        r"\midrule",
        r"\multicolumn{8}{l}{\emph{Post-hoc additions: bandit and expert-weighted (Holm over all $m=21$)}} \\",
    ]
    lines += block_rows(post_rows, post_holm)
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_h2.tex", lines)

    # ── 5. Exploratory H3 LOFO & Cross-Source Rule ─────────────────────────
    z_max = {}
    for r in z_rows:
        t = r["trace"]
        z_max[t] = max(z_max.get(t, 0.0), float(r["net_gain_vs_best"]))

    FEATS = [
        "wss_per_ref", "top1_share", "top10_share", "entropy_bits",
        "reuse_cv", "uniq_window_cv", "window_turnover_mean",
        "window_turnover_max", "window_reuse_cv", "half_unique_diff",
        "prefix20_turnover",
    ]
    traces = sorted(feat.keys())
    X = np.array([[float(feat[t][f]) for f in FEATS] for t in traces])
    y_bin = np.array([1.0 if z_max[t] >= 0.005 else 0.0 for t in traces])
    fams = np.array([feat[t]["family"] for t in traces])
    srcs = np.array([feat[t]["source"] for t in traces])

    def std_fold(Xtr_raw, Xte_raw):
        m, s = Xtr_raw.mean(0), Xtr_raw.std(0)
        s[s < 1e-9] = 1.0
        return (np.hstack([np.ones((len(Xtr_raw), 1)), (Xtr_raw - m) / s]),
                np.hstack([np.ones((len(Xte_raw), 1)), (Xte_raw - m) / s]))

    def sig(z):
        return 1.0 / (1.0 + np.exp(-np.clip(z, -50, 50)))

    def fit_lr(Xtr, ytr, lam=0.5):
        def loss(w):
            p = np.clip(sig(Xtr @ w), 1e-10, 1 - 1e-10)
            return -(ytr * np.log(p) + (1 - ytr) * np.log(1 - p)).mean() + 0.5 * lam * (w[1:] ** 2).sum()
        return opt.minimize(loss, np.zeros(Xtr.shape[1]), method="BFGS").x

    lofo_preds, lofo_true = [], []
    for fam in sorted(set(fams)):
        te = fams == fam
        Xtr_f, Xte_f = std_fold(X[~te], X[te])
        w = fit_lr(Xtr_f, y_bin[~te], lam=0.5)
        lofo_preds.extend(sig(Xte_f @ w).tolist())
        lofo_true.extend(y_bin[te].tolist())
    lofo_preds = np.array(lofo_preds)
    lofo_true = np.array(lofo_true)
    lofo_acc = ((lofo_preds >= 0.5) == lofo_true).mean()
    tp = ((lofo_preds >= 0.5) & (lofo_true == 1)).sum()
    tn = ((lofo_preds < 0.5) & (lofo_true == 0)).sum()
    fp = ((lofo_preds >= 0.5) & (lofo_true == 0)).sum()
    fn = ((lofo_preds < 0.5) & (lofo_true == 1)).sum()
    lofo_bacc = 0.5 * (tp / max(1, tp + fn) + tn / max(1, tn + fp))
    lofo_f1 = (2 * tp) / max(1, 2 * tp + fp + fn)

    def calc_auc(yt, ys):
        pos, neg = ys[yt == 1], ys[yt == 0]
        return sum(1.0 if sp > sn else 0.5 if sp == sn else 0.0 for sp in pos for sn in neg) / (len(pos) * len(neg))

    lofo_auc = calc_auc(lofo_true, lofo_preds)

    cs_rows = []
    for name, te in [("Real-app holdout (train on public)", srcs == "real_app_pageref"),
                     ("Public holdout (train on real-app)", srcs != "real_app_pageref")]:
        Xtr_c, Xte_c = std_fold(X[~te], X[te])
        w = fit_lr(Xtr_c, y_bin[~te], lam=0.5)
        p = sig(Xte_c @ w)
        yt = y_bin[te]
        tp_c = ((p >= 0.5) & (yt == 1)).sum(); tn_c = ((p < 0.5) & (yt == 0)).sum()
        fp_c = ((p >= 0.5) & (yt == 0)).sum(); fn_c = ((p < 0.5) & (yt == 1)).sum()
        bacc_c = 0.5 * (tp_c / max(1, tp_c + fn_c) + tn_c / max(1, tn_c + fp_c))
        cs_rows.append((name, int(te.sum()), int((~te).sum()), bacc_c, calc_auc(yt, p)))

    X_global, _ = std_fold(X, X)
    wg = fit_lr(X_global, y_bin, lam=0.5)
    weights = sorted(zip(FEATS, wg[1:]), key=lambda x: abs(x[1]), reverse=True)

    # Save exploratory CSVs
    if not figures_only:
        with open(RESULTS / "h3_exploratory_weights.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["feature", "weight"])
            for f, val in weights:
                w.writerow([f, f"{val:.4f}"])

    lines = [
        r"\begin{tabular}{lrrrr}",
        r"\toprule",
        r"Evaluation split & $n_{\text{test}}$ & $n_{\text{train}}$ & Bal.\ Acc. & AUC \\",
        r"\midrule",
        r"Primary ($c=C, g \ge 0.02$) & 88 & --- & 0.500 & --- \\",
        f"Expl.\\ LOFO ($c=0, g \\ge 0.005$) & 88 & --- & {lofo_bacc:.3f} & {lofo_auc:.3f} \\\\",
    ]
    for name, nte, ntr, bacc, auc in cs_rows:
        lines.append(f"{name} & {nte} & {ntr} & {bacc:.3f} & {auc:.3f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_h3.tex", lines)
    print(f"H3 LOFO raw_acc={lofo_acc:.3f}, bal_acc={lofo_bacc:.3f}, f1={lofo_f1:.3f}, auc={lofo_auc:.3f}")

    lines = [
        r"\begin{tabular}{lr}",
        r"\toprule",
        r"Standardized feature & Weight \\",
        r"\midrule",
    ]
    for f, val in weights:
        lines.append(f"{tex_esc(f)} & {val:+.4f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_feat_weights.tex", lines)

    # ── 6. Supplement Full 30-Family Table ─────────────────────────────────
    fam_groups = {}
    for r in c_rows:
        fam_groups.setdefault((r["family"], r["cap_frac"]), []).append(float(r["net_gain_vs_best"]))
    fam_z = {}
    for r in z_rows:
        fam_z.setdefault((r["family"], r["cap_frac"]), []).append(float(r["net_gain_vs_best"]))

    lines = [
        r"\begin{tabular}{lcrrrr}",
        r"\toprule",
        r"Family & Cap & $n$ & Mean $g$ ($c=C$) & Mean $g$ ($c=0$) & Frac$\ge 0.02$ ($c=C$) \\",
        r"\midrule",
    ]
    for (fam, cap), vals in sorted(fam_groups.items()):
        arr = np.array(vals)
        zarr = np.array(fam_z[(fam, cap)])
        frac = (arr >= 0.02).mean()
        lines.append(f"{tex_esc(fam)} & {cap} & {len(arr)} & {arr.mean():.4f} & {zarr.mean():.4f} & {frac:.2f} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_all_families.tex", lines)

    # ── 7. Figures ─────────────────────────────────────────────────────────
    # Font family, sizes, and Type 42 embedding are set once at module level.

    # Fig 1: Distribution of per-pair net oracle gain, c=0 vs c=C, by source.
    # Boxplots (not mean bars) so the reader sees the real spread: medians sit
    # at ~0 and only a few c=0 pairs cross the 0.02 "worthwhile" threshold.
    # A mean-bar chart scaled to the largest outlier makes the means invisible
    # and visually overstates the attainable gain.
    fig, ax = plt.subplots(figsize=(4.4, 2.6))
    srcs_order = ["real_app_pageref", "fiu_public", "pdl_public", "instrumented_program"]
    short = ["Real-app", "FIU", "PDL", "Prog."]
    pos = np.arange(len(srcs_order))
    zdata = [[float(r["net_gain_vs_best"]) for r in z_rows if r["source"] == s] for s in srcs_order]
    cdata = [[float(r["net_gain_vs_best"]) for r in c_rows if r["source"] == s] for s in srcs_order]
    common = dict(patch_artist=True, widths=0.32, whis=1.5,
                  medianprops=dict(color="#111111", linewidth=1.0))
    ax.boxplot(zdata, positions=pos - 0.19, **common,
               boxprops=dict(facecolor="#9ecae1", edgecolor="#2b5c8f"),
               whiskerprops=dict(color="#2b5c8f"), capprops=dict(color="#2b5c8f"),
               flierprops=dict(marker="o", markersize=2.2, markerfacecolor="#2b5c8f",
                               markeredgecolor="none", alpha=0.55))
    ax.boxplot(cdata, positions=pos + 0.19, **common,
               boxprops=dict(facecolor="#f4a582", edgecolor="#b22222"),
               whiskerprops=dict(color="#b22222"), capprops=dict(color="#b22222"),
               flierprops=dict(marker="o", markersize=2.2, markerfacecolor="#b22222",
                               markeredgecolor="none", alpha=0.55))
    ax.axhline(0.02, color="#b22222", linestyle="--", linewidth=1.0)
    ax.set_xticks(pos)
    ax.set_xticklabels(short)
    ax.set_ylabel("Net oracle gain vs. best static")
    allvals = [v for d in (zdata + cdata) for v in d]
    ax.set_ylim(-0.004, min(0.12, max(0.03, max(allvals) + 0.008)))
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#9ecae1", edgecolor="#2b5c8f", label="$c=0$"),
                       Patch(facecolor="#f4a582", edgecolor="#b22222", label="$c=C$"),
                       plt.Line2D([0], [0], color="#b22222", linestyle="--", label="0.02 threshold")],
              fontsize=6.5, frameon=False, loc="upper right")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_oracle_ceiling.pdf")
    plt.close(fig)

    # Fig 2: Pareto frontier of miss ratio vs CPU cost. Log-scale x so the
    # tight controller cluster and the cheaper static policies are both
    # legible; label offsets are in points (no manual misplacement) and the
    # S3-FIFO fixed-capacity baseline is drawn as a reference line.
    fig, ax = plt.subplots(figsize=(4.6, 3.05))
    key_pols = ["S3-FIFO", "CAR", "ARC", "2Q", "W-TinyLFU", "LRU", "CLOCK", "SIEVE"]
    px = [np.mean(pol_ns[p]) for p in key_pols]
    py = [np.mean(pol_mr[p]) for p in key_pols]
    ax.scatter(px, py, s=42, color="#1f77b4", marker="s", label="Static policies", zorder=4)
    label_off = {"S3-FIFO": (7, -8), "CAR": (-20, -11), "ARC": (7, 2), "2Q": (7, 4),
                 "W-TinyLFU": (7, 2), "LRU": (7, 3), "CLOCK": (7, 3), "SIEVE": (7, 3)}
    for p, x, y in zip(key_pols, px, py):
        dx, dy = label_off.get(p, (4, 3))
        ax.annotate(p, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=6.3)

    all_ctrl_rows = primary_rows + post_rows
    cx = [s["ns"] for s in all_ctrl_rows]
    cy = [s3_mr_mean + s["dmean"] for s in all_ctrl_rows]
    ax.scatter(cx, cy, s=26, color="#d62728", marker="o", alpha=0.85,
               label="Switching controllers (21)", zorder=3)
    ax.axhline(s3_mr_mean, color="#555555", linestyle="--", linewidth=0.9,
               label=f"S3-FIFO mean MR ({s3_mr_mean:.4f})")
    ci_i = [s["name"] for s in all_ctrl_rows].index("ContShadow")
    ax.annotate("ContShadow", (cx[ci_i], cy[ci_i]), xytext=(6, 6),
                textcoords="offset points", fontsize=6.3, color="#d62728")
    ax.set_xscale("log")
    ax.set_xlim(16, 480)
    ax.set_ylim(0.5128, 0.5348)
    ax.set_xlabel("Simulator CPU cost (ns / reference, log scale)")
    ax.set_ylabel("Mean miss ratio (264 pairs)")
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, fontsize=6.3, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.30), ncol=2)
    ax.grid(True, which="both", linestyle=":", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_controllers_vs_s3fifo.pdf", bbox_inches="tight")
    plt.close(fig)

    # Fig 3: Exploratory LOFO ROC curve
    ths = np.linspace(0, 1, 200)
    tprs, fprs = [], []
    for th in ths:
        tp = ((lofo_preds >= th) & (lofo_true == 1)).sum()
        fp = ((lofo_preds >= th) & (lofo_true == 0)).sum()
        fn = ((lofo_preds < th) & (lofo_true == 1)).sum()
        tn = ((lofo_preds < th) & (lofo_true == 0)).sum()
        tprs.append(tp / max(1, tp + fn))
        fprs.append(fp / max(1, fp + tn))
    fig, ax = plt.subplots(figsize=(4.0, 2.5))
    ax.plot(fprs, tprs, color="#2b5c8f", linewidth=1.8, label=f"LOFO logistic (AUC = {lofo_auc:.3f})")
    ax.plot([0, 1], [0, 1], "k--", linewidth=0.9, label="Chance (AUC = 0.500)")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("Exploratory LOFO ROC (g(0) >= 0.005)", fontsize=8)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_lofo_roc.pdf")
    plt.close(fig)

    print("Generated all figures successfully." if figures_only else "Generated all tables and figures successfully.")
    print(f"LOFO exploratory: acc={lofo_acc:.3f}, auc={lofo_auc:.3f}")


    # ── 8. Table: Fine Switch-Cost x Window Sensitivity (from finesweep.csv) ──
    fsw = load_csv("finesweep.csv")
    fsw_low = [r for r in fsw if float(r["cap_frac"]) <= 0.10]
    lines = [
        r"\begin{tabular}{lllrrrrrrr}",
        r"\toprule",
        r"Pool & $W$ & $c_{\text{sw}}$ & Mean $g$ & Max $g$ & $\ge .005$ & $\ge .01$ & $\ge .02$ & Sw. \\",
        r"\midrule",
    ]
    for w in (5000, 10000, 25000, 50000):
        for cf in ("0.00", "0.02", "0.05", "0.10", "0.25", "0.50", "1.00"):
            sub = [r for r in fsw_low if int(r["window"]) == w and r["cost_frac"] == cf]
            g = np.array([float(r["net_gain_vs_best"]) for r in sub])
            sw = np.mean([float(r["oracle_switches"]) for r in sub])
            clabel = "$0$" if cf == "0.00" else (f"${cf}C$" if cf != "1.00" else "$C$")
            lines.append(
                f"all21 & {w//1000}k & {clabel} & {g.mean():.4f} & {g.max():.5f} & "
                f"{int((g>=0.005).sum())} & {int((g>=0.01).sum())} & {int((g>=0.02).sum())} & {sw:.2f} \\\\"
            )
        if w != 50000:
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_cost_sweep.tex", lines)

    # ── 9. Table: Controller Failure-Mode Time-Shares ──────────────────────
    lines = [
        r"\begin{tabular}{llrrrrrrr}",
        r"\toprule",
        r"Pool & Controller / Source & $\Delta$ MR & S3-FIFO & LRU & 2Q & ARC & LFU-A & MRU \\",
        r"\midrule",
    ]
    for cname in ("ContShadow", "CUSUM-med", "OracleTrig"):
        sub = [r for r in cdiag if r["controller"] == cname]
        dm = np.mean([float(r["miss_ratio"]) - float(r["s3fifo_miss_ratio"]) for r in sub])
        sh = [np.mean([float(r[k]) for r in sub]) for k in ("s3fifo_frac","lru_frac","q2_frac","arc_frac","lfua_frac","mru_frac")]
        lines.append(f"controller6 & {cname} (all) & {dm:+.4f} & " + " & ".join(f"{x:.3f}" for x in sh) + r" \\")
    lines.append(r"\midrule")
    for src, sname in [("real_app_pageref", "Real-app"), ("fiu_public", "FIU"),
                       ("pdl_public", "PDL"), ("instrumented_program", "Prog.")]:
        sub = [r for r in cdiag if r["controller"] == "ContShadow" and r["source"] == src]
        dm = np.mean([float(r["miss_ratio"]) - float(r["s3fifo_miss_ratio"]) for r in sub])
        sh = [np.mean([float(r[k]) for r in sub]) for k in ("s3fifo_frac","lru_frac","q2_frac","arc_frac","lfua_frac","mru_frac")]
        lines.append(f"controller6 & ContShadow ({sname}) & {dm:+.4f} & " + " & ".join(f"{x:.3f}" for x in sh) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    write_tex("table_ctrl_diag.tex", lines)

    # ── 10. Fig 3: Fine Switch-Cost x Window Sensitivity Curve ─────────────
    fig, ax = plt.subplots(figsize=(4.6, 2.5))
    cfs = [0.00, 0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.50, 1.00]
    for w, col, mk in [(5000, "#9467bd", "D"), (10000, "#d62728", "o"), (25000, "#1f77b4", "s"), (50000, "#2ca02c", "^")]:
        pcts = []
        for cf in cfs:
            sub = [r for r in fsw_low if int(r["window"]) == w and abs(float(r["cost_frac"]) - cf) < 1e-4]
            pcts.append(100.0 * np.mean([float(r["net_gain_vs_best"]) >= 0.02 for r in sub]))
        ax.plot(cfs, pcts, marker=mk, ms=3.8, linewidth=1.5, color=col, label=f"W = {w//1000}k refs")
    ax.axvline(0.50, color="#555555", linestyle="--", linewidth=1.0, label="0.50C zero-clearing point")
    ax.set_xlabel("Switch penalty fraction (c_switch / C)", labelpad=4)
    ax.set_ylabel("Pairs clearing >= 0.02 (%)", labelpad=4)
    ax.set_xticks([0.00, 0.10, 0.25, 0.50, 1.00])
    ax.set_xticklabels(["0", "0.10C", "0.25C", "0.50C", "1.00C"], fontsize=7)
    ax.set_ylim(-0.3, 8.6)
    ax.legend(fontsize=6.5, frameon=False, loc="upper right")
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIG_DIR / "fig_cost_sweep.pdf")
    plt.close(fig)

    # ── 11. Fig 4: Shadow Ranking Accuracy (from shadow_ranking.csv) ──────
    sr = load_csv("shadow_ranking.csv")
    modes = ["ContShadow-0.2C", "FullShadow-1.0C"]
    metrics = []
    for m in modes:
        sub = [r for r in sr if r["mode"] == m]
        tot_ev = sum(int(r["evals"]) for r in sub)
        top1 = 100.0 * sum(int(r["top1_agree"]) for r in sub) / tot_ev
        sh_s3 = 100.0 * sum(int(r["shadow_picks_s3"]) for r in sub) / tot_ev
        tr_s3 = 100.0 * sum(int(r["true_best_s3"]) for r in sub) / tot_ev
        metrics.append((top1, sh_s3, tr_s3))

    fig, ax = plt.subplots(figsize=(4.2, 2.3))
    x = np.arange(3)
    w_b = 0.32
    ax.bar(x - w_b/2, metrics[0], w_b, label="ContShadow-0.2C (sampled)", color="#d62728")
    ax.bar(x + w_b/2, metrics[1], w_b, label="FullShadow-1.0C (cold 20k)", color="#1f77b4")
    for i, (v0, v1) in enumerate(zip(metrics[0], metrics[1])):
        ax.text(i - w_b/2, v0 + 1.5, f"{v0:.1f}%", ha="center", fontsize=6.5)
        ax.text(i + w_b/2, v1 + 1.5, f"{v1:.1f}%", ha="center", fontsize=6.5)
    ax.set_xticks(x)
    ax.set_xticklabels(["Top-1 policy\nagreement", "Shadow picks\nS3-FIFO", "True window\nbest is S3-FIFO"], fontsize=7)
    ax.set_ylabel("Share of eval windows (%)")
    ax.set_ylim(0, 84)
    ax.legend(fontsize=6.5, frameon=False, loc="upper right")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_shadow_ranking.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
