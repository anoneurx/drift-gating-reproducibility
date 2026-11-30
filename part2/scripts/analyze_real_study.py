#!/usr/bin/env python3
"""Analyze the Part-2 real-application study.

Consumes ``part2/results/{oracle_summary,policy,controllers,windows}.csv`` and
writes:

  headroom.json / headroom.md   attainable-gain decomposition + threshold counts
  controller_stats.csv          app-clustered CIs, Holm, MUG vs S3-FIFO
  trigger_budget.csv            equal-shadow-budget trigger comparison
  reversal.csv                  reversal + harmful-switch rates (oracle schedule)
  detection.csv                 precision/recall/delay/FAR, whole-app split
  figs/*.pdf                    four summary figures

All statistics treat the *application family* as the independent unit.

Usage: python3 part2/scripts/analyze_real_study.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
RES = PART2 / "results"
FIGS = RES / "figs"
sys.path.insert(0, str(HERE))

import cluster_stats  # noqa: E402
import reversal_metrics  # noqa: E402
import split_holdout  # noqa: E402

MUG = 0.02


def load(name):
    p = RES / name
    if not p.exists():
        return []
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def fnum(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


# ── 1. headroom decomposition ────────────────────────────────────────────────
def headroom(oracle, policy):
    pairs = sorted({(r["trace"], r["cap_frac"]) for r in policy})
    pols = sorted({r["policy"] for r in policy})
    mr = {}
    for r in policy:
        mr[(r["trace"], r["cap_frac"], r["policy"])] = fnum(r["miss_ratio"])
    # keep only policies present for every pair
    complete = [p for p in pols if all((t, c, p) in mr for t, c in pairs)]
    mr = {k: v for k, v in mr.items() if k[2] in complete}

    global_best = min(complete, key=lambda p: np.mean([mr[(t, c, p)] for t, c in pairs]))
    per_trace = {}
    fam_of = {r["trace"]: r["family"] for r in policy}
    for t in {t for t, _ in pairs}:
        caps = [c for tt, c in pairs if tt == t]
        per_trace[t] = min(complete, key=lambda p: np.mean([mr[(t, c, p)] for c in caps]))
    per_pair = {(t, c): min(complete, key=lambda p: mr[(t, c, p)]) for t, c in pairs}

    mean_global = float(np.mean([mr[(t, c, global_best)] for t, c in pairs]))
    mean_trace = float(np.mean([mr[(t, c, per_trace[t])] for t, c in pairs]))
    mean_pair = float(np.mean([mr[(t, c, per_pair[(t, c)])] for t, c in pairs]))

    o0 = {(r["trace"], r["cap_frac"]): r for r in oracle if fnum(r["switch_cost"]) == 0.0}
    oC = {(r["trace"], r["cap_frac"]): r for r in oracle
          if abs(fnum(r["switch_cost"]) - fnum(r["C"])) < 1e-9}
    keys = [k for k in o0 if k in oC and k in per_pair]
    mean_o0 = float(np.mean([fnum(o0[k]["oracle_miss_ratio"]) for k in keys]))
    mean_oC = float(np.mean([fnum(oC[k]["oracle_miss_ratio"]) for k in keys]))
    mean_s3 = float(np.mean([fnum(o0[k]["s3fifo_miss_ratio"]) for k in keys]))
    mean_best_pair = float(np.mean([fnum(o0[k]["best_static_miss_ratio"]) for k in keys]))

    total = mean_global - mean_o0
    sel_trace = mean_global - mean_trace
    sel_pair = mean_trace - mean_pair
    switch = mean_pair - mean_o0

    def pct(x):
        return 0.0 if abs(total) < 1e-12 else 100.0 * x / total

    # attainable-gain thresholds
    def gains(field):
        v = np.array([fnum(o0[k][field]) for k in keys])
        return {"mean": float(v.mean()), "median": float(np.median(v)),
                "max": float(v.max()), "min": float(v.min()),
                "frac_ge_0.02": float((v >= MUG).mean()),
                "frac_ge_0.01": float((v >= 0.01).mean()),
                "frac_gt_0": float((v > 0).mean()), "n": int(v.size)}

    res = {
        "n_pairs": len(keys),
        "n_traces": len({k[0] for k in keys}),
        "n_families": len(set(fam_of.values())),
        "mean_miss_ratio": {
            "global_best_static": mean_global, "global_best_static_name": global_best,
            "per_trace_best": mean_trace, "per_pair_best": mean_pair,
            "oracle_c0": mean_o0, "oracle_cC": mean_oC, "s3fifo": mean_s3,
            "best_static_per_pair": mean_best_pair,
        },
        "gap_global_to_oracle0": total,
        "decomposition": {
            "per_trace_selection": sel_trace, "per_trace_selection_pct": pct(sel_trace),
            "per_pair_selection": sel_pair, "per_pair_selection_pct": pct(sel_pair),
            "within_trace_switching": switch, "within_trace_switching_pct": pct(switch),
        },
        "gain_vs_best_c0": gains("net_gain_vs_best"),
        "gain_vs_best_cC": {k: float(v) for k, v in
                            {kk: np.mean([fnum(oC[x][kk]) for x in keys])
                             for kk in ("net_gain_vs_best", "net_gain_vs_s3fifo")}.items()},
        "cC_net_gain_frac_ge_0.02": float(np.mean(
            [fnum(oC[k]["net_gain_vs_best"]) >= MUG for k in keys])),
        "c0_net_gain_frac_ge_0.02": float(np.mean(
            [fnum(o0[k]["net_gain_vs_best"]) >= MUG for k in keys])),
    }
    return res


# ── 2. controller comparison (app-clustered) ─────────────────────────────────
def _global_best(policy):
    pairs = sorted({(r["trace"], r["cap_frac"]) for r in policy})
    pols = sorted({r["policy"] for r in policy})
    mr = {(r["trace"], r["cap_frac"], r["policy"]): fnum(r["miss_ratio"]) for r in policy}
    complete = [p for p in pols if all((t, c, p) in mr for t, c in pairs)]
    best = min(complete, key=lambda p: np.mean([mr[(t, c, p)] for t, c in pairs]))
    return best, mr, pairs


def controller_stats(ctrl, policy):
    best, mr, pairs = _global_best(policy)
    rows = [{"trace": f"{r['trace']}@{r['cap_frac']}", "family": r["family"],
             "method": r["controller"], "miss_ratio": r["miss_ratio"]} for r in ctrl]
    # reference 1: S3-FIFO (strong published baseline present in the controller set)
    out_s3 = cluster_stats.analyze(rows, reference="S3-FIFO", mug=MUG)
    # reference 2: the best static policy overall (LIRS on this corpus)
    best_rows = [{"trace": f"{r['trace']}@{r['cap_frac']}", "family": r["family"],
                  "method": "BEST_STATIC", "miss_ratio": r["miss_ratio"]}
                 for r in policy if r["policy"] == best]
    out_best = cluster_stats.analyze(rows + best_rows, reference="BEST_STATIC", mug=MUG)
    # reference 3: strong real-corpus baseline (Linux-MGLRU-style static policy)
    mglru_rows = [{"trace": f"{r['trace']}@{r['cap_frac']}", "family": r["family"],
                   "method": "MGLRU-style", "miss_ratio": r["miss_ratio"]}
                  for r in policy if r["policy"] == "MGLRU-style"]
    out_mglru = cluster_stats.analyze(rows + mglru_rows, reference="MGLRU-style", mug=MUG)

    agg = defaultdict(lambda: defaultdict(list))
    for r in ctrl:
        a = agg[r["controller"]]
        a["mr"].append(fnum(r["miss_ratio"]))
        a["switches"].append(fnum(r["switches"]))
        a["budget"].append(1000.0 * fnum(r["shadow_evals"]) / max(1.0, fnum(r["eval_refs"])))
        a["ns"].append(fnum(r["ns_per_ref"]))
    for out in (out_s3, out_best, out_mglru):
        for rec in out:
            a = agg[rec["method"]]
            rec["mean_switches"] = float(np.mean(a["switches"])) if a["switches"] else 0.0
            rec["shadow_evals_per_1k_ref"] = float(np.mean(a["budget"])) if a["budget"] else 0.0
            rec["ns_per_ref"] = float(np.mean(a["ns"])) if a["ns"] else 0.0
    mglru_mr = float(np.mean([fnum(r["miss_ratio"])
        for r in policy if r["policy"] == "MGLRU-style"]))
    return out_s3, out_best, out_mglru, best, mglru_mr


# ── 2b. controller-component ablation ───────────────────────────────────────
def ablation_components(abl):
    """Attribute miss-ratio / cost changes to cost-awareness and shadow state."""
    if not abl:
        return [], {}
    rows = [{"trace": f"{r['trace']}@{r['cap_frac']}", "family": r["family"],
             "method": r["controller"], "miss_ratio": r["miss_ratio"]} for r in abl]
    stats_out = cluster_stats.analyze(rows, reference="FullShadow", mug=MUG)
    agg = defaultdict(lambda: defaultdict(list))
    for r in abl:
        a = agg[r["controller"]]
        a["mr"].append(fnum(r["miss_ratio"]))
        a["sw"].append(fnum(r["switches"]))
        a["ev"].append(fnum(r["shadow_evals"]))
        a["ns"].append(fnum(r["ns_per_ref"]))
    by_name = {rec["method"]: rec for rec in stats_out}
    for name, a in agg.items():
        rec = by_name.get(name)
        if rec is None:
            continue
        rec["mean_ns_per_ref"] = float(np.mean(a["ns"]))
        rec["mean_switches"] = float(np.mean(a["sw"]))
        rec["mean_shadow_evals"] = float(np.mean(a["ev"]))
    # paired component deltas (both directions of the design)
    pairs = defaultdict(dict)
    for r in abl:
        pairs[(r["trace"], r["cap_frac"])][r["controller"]] = r
    comps = {}
    for a, b, desc in (
        ("FullShadow-CostAware", "FullShadow", "cost_awareness"),
        ("PersistentShadow", "FullShadow", "persistent_shadow"),
        ("PersistentShadow-CostAware", "FullShadow", "both"),
        ("PersistentShadow-CostAware", "PersistentShadow", "cost_on_persistent"),
    ):
        dmr, dns, dsw = [], [], []
        for v in pairs.values():
            if a in v and b in v:
                dmr.append(fnum(v[a]["miss_ratio"]) - fnum(v[b]["miss_ratio"]))
                dns.append(fnum(v[a]["ns_per_ref"]) - fnum(v[b]["ns_per_ref"]))
                dsw.append(fnum(v[a]["switches"]) - fnum(v[b]["switches"]))
        if dmr:
            comps[desc] = {"a": a, "b": b, "n": len(dmr),
                           "dmr_mean": float(np.mean(dmr)),
                           "dmr_median": float(np.median(dmr)),
                           "dmr_frac_better": float(np.mean(np.asarray(dmr) < 0)),
                           "dns_mean": float(np.mean(dns)),
                           "dsw_mean": float(np.mean(dsw))}
    return stats_out, comps


# ── 3. equal-budget trigger comparison ───────────────────────────────────────
def trigger_budget(ctrl):
    def fam(name):
        for p in ("ADWIN", "CUSUM", "PH-", "Periodic", "Random"):
            if name.startswith(p.rstrip("-")):
                return p.rstrip("-")
        return name
    # per (trace,cap): budgets and MR by controller
    by_pair = defaultdict(dict)
    for r in ctrl:
        b = 1000.0 * fnum(r["shadow_evals"]) / max(1.0, fnum(r["eval_refs"]))
        by_pair[(r["trace"], r["cap_frac"])][r["controller"]] = (b, fnum(r["miss_ratio"]))
    drift = [c for c in {r["controller"] for r in ctrl} if c.startswith(("CUSUM", "PH-"))]
    others = [c for c in {r["controller"] for r in ctrl}
              if c.startswith(("Periodic", "Random"))]
    deltas = []
    for pair, d in by_pair.items():
        if "S3-FIFO" not in d:
            continue
        base = d["S3-FIFO"][1]
        for dc in drift:
            if dc not in d:
                continue
            db = d[dc][0]
            # nearest-budget periodic/random controller
            cand = [(abs(d[oc][0] - db), oc) for oc in others if oc in d]
            if not cand:
                continue
            _, oc = min(cand)
            deltas.append({"pair": pair, "drift": dc, "other": oc,
                           "drift_budget": db, "other_budget": d[oc][0],
                           "drift_delta": d[dc][1] - base,
                           "other_delta": d[oc][1] - base})
    # aggregate by drift family
    out = []
    for famname in sorted({x["drift"].split("-")[0] for x in deltas}):
        sub = [x for x in deltas if x["drift"].startswith(famname)]
        if not sub:
            continue
        dd = np.array([x["drift_delta"] for x in sub])
        od = np.array([x["other_delta"] for x in sub])
        out.append({"trigger": famname, "n_matched": len(sub),
                    "mean_budget": float(np.mean([x["drift_budget"] for x in sub])),
                    "drift_mean_delta_vs_s3": float(dd.mean()),
                    "matched_periodic_random_mean_delta": float(od.mean()),
                    "drift_better_frac": float((dd < od).mean())})
    return out, deltas


# ── 4. detection on real per-window series ───────────────────────────────────
def _cusum(x, d, h, min_gap=2):
    mu = float(np.median(x[: max(5, len(x) // 5)]))
    sp = sn = 0.0
    alarms, last = [], -10
    for i, v in enumerate(x):
        sp = max(0.0, sp + (v - mu) - d)
        sn = max(0.0, sn + (mu - v) - d)
        if (sp > h or sn > h) and i - last >= min_gap:
            alarms.append(i)
            last = i
            sp = sn = 0.0
    return alarms


def _ph(x, delta, lam, min_gap=2):
    mean = float(np.median(x[: max(5, len(x) // 5)]))
    m = 0.0
    mn = 0.0
    alarms, last = [], -10
    for i, v in enumerate(x):
        m += v - mean - delta
        mn = min(mn, m)
        if m - mn > lam and i - last >= min_gap:
            alarms.append(i)
            last = i
            m = mn = 0.0
    return alarms


def _periodic(n, k):
    return list(range(k, n, k))


def _random(n, p, seed):
    rng = np.random.default_rng(seed)
    return [i for i in range(n) if rng.random() < p]


def _twowindow(x, thresh, k=3, min_gap=2):
    alarms, last = [], -10
    for i in range(2 * k, len(x)):
        a = float(np.mean(x[i - 2 * k:i - k]))
        b = float(np.mean(x[i - k:i]))
        if abs(b - a) > thresh and i - last >= min_gap:
            alarms.append(i)
            last = i
    return alarms


def detection(windows):
    # group per (trace, cap); W_SERIES rows only
    g = defaultdict(list)
    for r in windows:
        g[(r["trace"], r["cap_frac"])].append(r)
    series = {}
    fam_of = {}
    for k, rows in g.items():
        rows.sort(key=lambda r: int(r["window_idx"]))
        x = np.array([fnum(r["s3fifo_mr"]) for r in rows])
        # Ground truth = sustained WORKLOAD-regime change: the best static policy
        # changes and the new regime persists for >= 3 windows. (Oracle policy
        # switches are a poor detection target: the optimal policy can change
        # without the *current* policy's miss ratio moving.)
        base = [r["best_static_name"] for r in rows]
        raw = [i for i in range(1, len(base)) if base[i] != base[i - 1]]
        changes = [i for i in raw
                   if i + 2 < len(base) and base[i] == base[i + 1] == base[i + 2]]
        if len(x) < 8:
            continue
        series[k] = (x, changes)
        fam_of[k[0]] = rows[0]["family"]
    if not series:
        return [], {}

    # whole-application holdout for calibration
    fam_rows = [{"family": fam_of[t], "source": "s"} for t in fam_of]
    assign = split_holdout.split_families(fam_rows, (0.6, 0.2, 0.2), seed=42,
                                          stratify="source")
    train = {k for k in series if assign[fam_of[k[0]]] == "train"}
    test = {k for k in series if assign[fam_of[k[0]]] == "test"}

    def eval_det(fn, keys):
        import detection_metrics as dm
        rows = []
        for k in keys:
            x, ch = series[k]
            rows.append({"trace": k[0], "family": fam_of[k[0]],
                         "total_refs": str(len(x)),
                         "drift_refs": ";".join(map(str, ch)),
                         "alarm_refs": ";".join(map(str, fn(x)))})
        return dm.summarize(rows, tol=2)

    # calibrate CUSUM threshold on train to ~10 false alarms / 1000 windows
    grid = [0.005, 0.01, 0.02, 0.035, 0.05, 0.08, 0.12, 0.18, 0.25]
    best_h, best_err = 0.12, 1e9
    for h in grid:
        o, _ = eval_det(lambda x, h=h: _cusum(x, 0.01, h), train)
        far = o["far_per_1k"] if np.isfinite(o["far_per_1k"]) else 1e9
        if abs(far - 10.0) < best_err:
            best_err, best_h = abs(far - 10.0), h

    sigma = float(np.median([np.std(series[k][0]) for k in train])) if train else 0.01
    tw = max(0.01, 0.5 * sigma)

    results = {}
    import detection_metrics as dm
    dets = [
        ("CUSUM", lambda x: _cusum(x, 0.01, best_h)),
        ("PageHinkley", lambda x: _ph(x, 0.005, 0.05)),
        ("TwoWindow", lambda x: _twowindow(x, tw)),
        ("Periodic50", lambda x: _periodic(len(x), 50)),
        ("Random5pct", lambda x: _random(len(x), 0.05, 7)),
    ]
    for name, fn in dets:
        o, _ = eval_det(fn, test)
        results[name] = {k: (float(v) if isinstance(v, (int, float)) and np.isfinite(v)
                             else None) for k, v in o.items() if k != "delay_samples"}
    # Oracle boundary: alarm exactly at the true changes (upper bound, not online)
    rows = []
    for k in test:
        x, ch = series[k]
        rows.append({"trace": k[0], "family": fam_of[k[0]],
                     "total_refs": str(len(x)),
                     "drift_refs": ";".join(map(str, ch)),
                     "alarm_refs": ";".join(map(str, ch))})
    o, _ = dm.summarize(rows, tol=2)
    results["OracleBoundary"] = {k: (float(v) if isinstance(v, (int, float)) and np.isfinite(v)
                                     else None) for k, v in o.items() if k != "delay_samples"}
    info = {"cusum_h": best_h, "twowindow_thresh": tw, "n_train_pairs": len(train),
            "n_test_pairs": len(test), "n_families": len(set(fam_of.values()))}
    return results, info


# ── 5. reversal / harmful switches (oracle schedule) ─────────────────────────
def reversal(windows):
    rows_best, rows_s3 = [], []
    for r in windows:
        t = f"{r['trace']}@{r['cap_frac']}"
        rows_best.append({"trace": t, "window": r["window_idx"],
                          "policy": r["oracle0_policy"],
                          "chosen_miss": r["oracle0_mr"],
                          "incumbent_miss": r["best_static_mr"]})
        rows_s3.append({"trace": t, "window": r["window_idx"],
                        "policy": r["oracle0_policy"],
                        "chosen_miss": r["oracle0_mr"],
                        "incumbent_miss": r["s3fifo_mr"]})
    res = reversal_metrics.analyze(rows_best, k=2)
    res_s3 = reversal_metrics.analyze(rows_s3, k=2)
    # The oracle never switches to a worse-than-best-static window, so the
    # best-static harm rate is 0 by construction. The S3-FIFO comparison is the
    # informative one: how often did the chosen policy lose to always-S3-FIFO?
    res["harmful_vs_s3fifo"] = res_s3["harmful"]
    res["harmful_switch_rate_vs_s3fifo"] = res_s3["harmful_switch_rate"]
    return res


# ── 6. figures ───────────────────────────────────────────────────────────────
def figures(oracle, policy, ctrl, det):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIGS.mkdir(parents=True, exist_ok=True)
    pairs = sorted({(r["trace"], r["cap_frac"]) for r in policy})
    o0 = {(r["trace"], r["cap_frac"]): r for r in oracle if fnum(r["switch_cost"]) == 0.0}
    oC = {(r["trace"], r["cap_frac"]): r for r in oracle
          if abs(fnum(r["switch_cost"]) - fnum(r["C"])) < 1e-9}
    keys = [k for k in o0 if k in oC]

    # Fig P1: mean MR by method
    mr = {(r["trace"], r["cap_frac"], r["policy"]): fnum(r["miss_ratio"]) for r in policy}
    pols = sorted({r["policy"] for r in policy})
    complete = [p for p in pols if all((t, c, p) in mr for t, c in pairs)]
    gm = {p: float(np.mean([mr[(t, c, p)] for t, c in pairs])) for p in complete}
    methods = ["best_static_per_pair", "per_trace", "oracle_c0", "oracle_cC", "S3-FIFO", "CAR"]
    per_trace_best = {}
    for t in {t for t, c in pairs}:
        caps = [c for tt, c in pairs if tt == t]
        per_trace_best[t] = min(complete, key=lambda p: float(np.mean([mr[(t, c, p)] for c in caps])))
    vals = [
        float(np.mean([fnum(o0[k]["best_static_miss_ratio"]) for k in keys])),
        float(np.mean([mr[(t, c, per_trace_best[t])] for t, c in pairs])),
        float(np.mean([fnum(o0[k]["oracle_miss_ratio"]) for k in keys])),
        float(np.mean([fnum(oC[k]["oracle_miss_ratio"]) for k in keys])),
        gm.get("S3-FIFO", np.mean([fnum(o0[k]["s3fifo_miss_ratio"]) for k in keys])),
        gm.get("CAR", np.nan),
    ]
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    labels = ["pair-best\nstatic", "best static\n(per trace)", "oracle\nc=0", "oracle\nc=C", "S3-FIFO", "CAR"]
    ax.bar(range(len(vals)), vals, color=["#9ecae1", "#6baed6", "#2b8cbe", "#b22222", "#777777", "#cccccc"])
    ax.set_xticks(range(len(vals)), labels, fontsize=7)
    ax.set_ylabel("Mean miss ratio")
    ax.set_ylim(min(v for v in vals if np.isfinite(v)) * 0.98, max(v for v in vals if np.isfinite(v)) * 1.02)
    for i, v in enumerate(vals):
        if np.isfinite(v):
            ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=6.5)
    ax.grid(axis="y", ls=":", alpha=.5)
    fig.tight_layout(); fig.savefig(FIGS / "fig_gain_summary.pdf"); plt.close(fig)

    # Fig P2: net gain vs best, c=0 vs c=C, by source
    src_of = {r["trace"]: r["source"] for r in policy}
    srcs = sorted(set(src_of.values()))
    z = [[fnum(o0[k]["net_gain_vs_best"]) for k in keys if src_of[k[0]] == s] for s in srcs]
    cZ = [[fnum(oC[k]["net_gain_vs_best"]) for k in keys if src_of[k[0]] == s] for s in srcs]
    fig, ax = plt.subplots(figsize=(5.0, 2.6))
    pos = np.arange(len(srcs))
    ax.boxplot(z, positions=pos - .18, widths=.3, patch_artist=True,
               boxprops=dict(facecolor="#9ecae1"), medianprops=dict(color="#111"), flierprops=dict(markersize=2))
    ax.boxplot(cZ, positions=pos + .18, widths=.3, patch_artist=True,
               boxprops=dict(facecolor="#f4a582"), medianprops=dict(color="#111"), flierprops=dict(markersize=2))
    ax.axhline(MUG, color="#b22222", ls="--", lw=1)
    ax.set_xticks(pos, [s.replace("real_app_", "app:").replace("instrumented_program", "instr:prog") for s in srcs], fontsize=7)
    ax.set_ylabel("Net oracle gain vs best static")
    ax.grid(axis="y", ls=":", alpha=.5)
    fig.tight_layout(); fig.savefig(FIGS / "fig_gain_box.pdf"); plt.close(fig)

    # Fig P3: controller MR vs shadow-eval budget
    agg = defaultdict(lambda: [[], []])
    for r in ctrl:
        b = 1000.0 * fnum(r["shadow_evals"]) / max(1.0, fnum(r["eval_refs"]))
        agg[r["controller"]][0].append(b)
        agg[r["controller"]][1].append(fnum(r["miss_ratio"]))
    fig, ax = plt.subplots(figsize=(5.0, 2.9))
    s3 = gm.get("S3-FIFO")
    for name, (bs, ms) in agg.items():
        x, y = float(np.mean(bs)), float(np.mean(ms))
        col = "#d62728" if name.startswith(("CUSUM", "PH-", "ADWIN")) else "#1f77b4"
        ax.scatter(max(x, 0.1), y, c=col, s=18)
    ax.axhline(s3, color="#555", ls="--", lw=.9, label=f"S3-FIFO {s3:.4f}")
    ax.set_xscale("log")
    ax.set_xlabel("Shadow evaluations per 1k refs (log)")
    ax.set_ylabel("Mean miss ratio")
    ax.legend(fontsize=7, frameon=False)
    ax.grid(True, which="both", ls=":", alpha=.4)
    fig.tight_layout(); fig.savefig(FIGS / "fig_controllers_budget.pdf"); plt.close(fig)

    # Fig P4: detection precision/recall
    names = [n for n in det if n != "OracleBoundary"]
    rec = [det[n]["recall"] or 0 for n in names]
    prec = [det[n]["precision"] or 0 for n in names]
    fig, ax = plt.subplots(figsize=(4.6, 2.5))
    pos = np.arange(len(names))
    ax.bar(pos - .18, prec, .34, label="precision", color="#6baed6")
    ax.bar(pos + .18, rec, .34, label="recall", color="#f4a582")
    ax.set_xticks(pos, names, fontsize=7)
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=7, frameon=False)
    ax.grid(axis="y", ls=":", alpha=.5)
    fig.tight_layout(); fig.savefig(FIGS / "fig_detection.pdf"); plt.close(fig)


def main():
    oracle = load("oracle_summary.csv")
    policy = load("policy.csv")
    ctrl = load("controllers.csv")
    windows = load("windows.csv")
    if not (oracle and policy and ctrl):
        print("missing result CSVs; run run_real_study.py first", file=sys.stderr)
        return 2
    RES.mkdir(parents=True, exist_ok=True)

    hr = headroom(oracle, policy)
    (RES / "headroom.json").write_text(json.dumps(hr, indent=2))
    lines = [f"# Part-2 real-corpus results (§ auto-generated)", "",
             f"Pairs: **{hr['n_pairs']}** across **{hr['n_traces']}** traces / "
             f"**{hr['n_families']}** application families.", "",
             "## Mean miss ratio", "",
             "| method | mean MR |", "|---|---:|"]
    for k, v in hr["mean_miss_ratio"].items():
        if isinstance(v, float):
            lines.append(f"| {k} | {v:.4f} |")
        else:
            lines.append(f"| {k} | {v} |")
    d = hr["decomposition"]
    lines += ["", "## Headroom decomposition (global best -> oracle c=0)", "",
              f"- Gap: **{hr['gap_global_to_oracle0']:.4f}**",
              f"- per-trace selection: {d['per_trace_selection']:.4f} ({d['per_trace_selection_pct']:.1f}%)",
              f"- per-pair selection: {d['per_pair_selection']:.4f} ({d['per_pair_selection_pct']:.1f}%)",
              f"- within-trace switching: {d['within_trace_switching']:.4f} ({d['within_trace_switching_pct']:.1f}%)",
              "", "## Attainable gain vs best static", "",
              f"- c=0: mean {hr['gain_vs_best_c0']['mean']:+.4f}, median {hr['gain_vs_best_c0']['median']:+.4f}, "
              f"max {hr['gain_vs_best_c0']['max']:+.4f}, frac>=0.02 **{hr['gain_vs_best_c0']['frac_ge_0.02']*100:.1f}%**",
              f"- c=C: mean {hr['gain_vs_best_cC']['net_gain_vs_best']:+.4f}, "
              f"frac>=0.02 **{hr['cC_net_gain_frac_ge_0.02']*100:.1f}%**"]

    stats_s3, stats_best, stats_mglru, best_name, mglru_mr = controller_stats(ctrl, policy)
    for fname, st in (("controller_stats_vs_s3fifo.csv", stats_s3),
                      ("controller_stats_vs_best.csv", stats_best),
                      ("controller_stats_vs_mglru.csv", stats_mglru)):
        with open(RES / fname, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(st[0].keys()))
            w.writeheader(); w.writerows(st)
    # keep convenience copies under the short names
    with open(RES / "controller_stats.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(stats_s3[0].keys()))
        w.writeheader(); w.writerows(stats_s3)

    lines += ["", f"## Controllers vs best static (`{best_name}`)", "",
              "delta = controller - best static; negative is better.", "",
              "| controller | mean delta | 95% CI | p_Holm | MUG | switches | evals/1k |",
              "|---|---:|---|---:|---|---:|---:|"]
    for rec in sorted(stats_best, key=lambda x: x["mean_delta"]):
        ci = f"[{rec['ci_lo']:+.4f}, {rec['ci_hi']:+.4f}]"
        lines.append(f"| {rec['method']} | {rec['mean_delta']:+.4f} | {ci} | "
                     f"{rec['p_holm']:.3f} | {rec['captures_mug']} | "
                     f"{rec['mean_switches']:.2f} | {rec['shadow_evals_per_1k_ref']:.2f} |")
    lines += ["", "## Controller vs Linux-MGLRU-style static baseline", "",
              "delta = controller - MGLRU-style; negative is better.",
              f"MGLRU-style mean miss ratio = {mglru_mr:.4f} "
              f"(best static {best_name} = {best_name}).", "",
              "| controller | mean delta | 95% CI | p_Holm | MUG | switches | evals/1k |",
              "|---|---:|---|---:|---|---:|---:|---:|"]
    for rec in sorted(stats_mglru, key=lambda x: x["mean_delta"]):
        if rec["method"] == "MGLRU-style":
            continue
        ci = f"[{rec['ci_lo']:+.4f}, {rec['ci_hi']:+.4f}]"
        lines.append(f"| {rec['method']} | {rec['mean_delta']:+.4f} | {ci} | "
                     f"{rec['p_holm']:.3f} | {rec['captures_mug']} | "
                     f"{rec['mean_switches']:.2f} | {rec['shadow_evals_per_1k_ref']:.2f} |")

    trig, deltas = trigger_budget(ctrl)
    with open(RES / "trigger_budget.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(trig[0].keys()))
        w.writeheader(); w.writerows(trig)
    lines += ["", "## Trigger necessity (matched shadow-eval budget)", "",
              "| trigger | n | mean budget | drift delta vs S3-FIFO | matched periodic/random | drift better |",
              "|---|---:|---:|---:|---:|---:|"]
    for t in trig:
        lines.append(f"| {t['trigger']} | {t['n_matched']} | {t['mean_budget']:.2f} | "
                     f"{t['drift_mean_delta_vs_s3']:+.4f} | "
                     f"{t['matched_periodic_random_mean_delta']:+.4f} | "
                     f"{t['drift_better_frac']*100:.0f}% |")

    abl = load("ablation.csv")
    abl_stats, abl_comps = ablation_components(abl)
    if abl_stats:
        with open(RES / "ablation_components.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(abl_stats[0].keys()))
            w.writeheader(); w.writerows(abl_stats)
        lines += ["", "## Controller-component ablation (delta vs FullShadow)", "",
                  "| configuration | mean delta | 95% CI | p_Holm | MUG | mean MR | ns/ref | switches |",
                  "|---|---:|---|---:|---|---:|---:|---:|"]
        for rec in sorted(abl_stats, key=lambda x: x["mean_delta"]):
            ci = f"[{rec['ci_lo']:+.4f}, {rec['ci_hi']:+.4f}]"
            lines.append(f"| {rec['method']} | {rec['mean_delta']:+.4f} | {ci} | "
                         f"{rec['p_holm']:.3f} | {rec['captures_mug']} | "
                         f"{rec['mean_mr']:.4f} | {rec['mean_ns_per_ref']:.1f} | "
                         f"{rec['mean_switches']:.2f} |")
        lines += ["", "Paired component deltas (mean over all trace-capacity pairs):", "",
                  "| component | a - b | ΔMR | Δns/ref | Δswitches | frac improves MR |",
                  "|---|---|---:|---:|---:|---:|"]
        for desc, c in abl_comps.items():
            lines.append(f"| {desc} | {c['a']} - {c['b']} | {c['dmr_mean']:+.5f} | "
                         f"{c['dns_mean']:+.1f} | {c['dsw_mean']:+.2f} | "
                         f"{c['dmr_frac_better']*100:.1f}% |")

    detpath = RES / "detection.csv"
    info_path = RES / "detection_composite.json"
    if detpath.exists() and info_path.exists():
        det = {}
        with open(detpath, newline="") as fh:
            for row in csv.DictReader(fh):
                far = row.get("far_per_1k", row.get("far_per_1k_windows", ""))
                det[row["detector"]] = {
                    "precision": None if row["precision"] == "" else float(row["precision"]),
                    "recall": None if row["recall"] in ("", "nan") else float(row["recall"]),
                    "delay_median": None if row["delay_median"] in ("", "nan") else float(row["delay_median"]),
                    "delay_mean": None if row["delay_mean"] in ("", "nan") else float(row["delay_mean"]),
                    "far_per_1k": None if far in ("", "nan") else float(far),
                }
        detinfo = json.loads(info_path.read_text())
    else:
        det, detinfo = detection(windows) if windows else ({}, {})
        with open(detpath, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["detector", "precision", "recall", "delay_median", "delay_mean",
                        "far_per_1k_windows", "n_drift", "n_fp"])
            for name, m in det.items():
                w.writerow([name, m["precision"], m["recall"], m["delay_median"],
                            m["delay_mean"], m["far_per_1k"], m["n_drift"], m["n_fp"]])
        (RES / "detection_info.json").write_text(json.dumps(detinfo, indent=2))
    lines += ["", "## Detection of sustained regime changes (whole-app test split)", "",
              "| detector | precision | recall | delay (median windows) | FAR / 1k windows |",
              "|---|---:|---:|---:|---:|"]
    for name in ("CUSUM", "PageHinkley", "TwoWindow", "Periodic50", "Random5pct", "OracleBoundary"):
        if name not in det:
            continue
        m = det[name]
        def f(v):
            return "—" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
        lines.append(f"| {name} | {f(m.get('precision'))} | {f(m.get('recall'))} | "
                     f"{f(m.get('delay_median'))} | {f(m.get('far_per_1k'))} |")
    lines += ["", f"*CUSUM threshold h={detinfo.get('cusum_h')} calibrated on train "
              f"families; test pairs={detinfo.get('n_test_pairs')}.*"]

    rev = reversal(windows) if windows else {}
    (RES / "reversal.json").write_text(json.dumps(rev, indent=2))
    lines += ["", "## Reversal metric (oracle schedule, K=2)", "",
              f"- switches: {rev.get('switches')}",
              f"- reversal rate (A->B->A): **{rev.get('reversal_rate'):.3f}**",
              f"- harmful switches vs best static: {rev.get('harmful_switch_rate'):.3f} (0 by construction)",
              f"- harmful switches vs S3-FIFO: **{rev.get('harmful_switch_rate_vs_s3fifo'):.3f}**"]
    (RES / "headroom.md").write_text("\n".join(lines) + "\n")

    try:
        figures(oracle, policy, ctrl, det)
    except Exception as e:  # figures are optional; never hide the numbers
        print(f"figure warning: {e}", file=sys.stderr)

    print(json.dumps({"headroom": hr["decomposition"],
                      "gain_c0": hr["gain_vs_best_c0"],
                      "cC_frac_ge_0.02": hr["cC_net_gain_frac_ge_0.02"],
                      "reversal": {k: rev.get(k) for k in ("switches", "reversal_rate", "harmful_switch_rate")},
                      "v2_controllers": {r["method"]: {"mean_delta_vs_best": r["mean_delta"],
                                                        "p_holm": r["p_holm"],
                                                        "mug": r["captures_mug"]}
                                         for r in stats_best
                                         if r["method"].startswith("V2-")},
                      "ablation_components": abl_comps,
                      "detection_info": detinfo}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
