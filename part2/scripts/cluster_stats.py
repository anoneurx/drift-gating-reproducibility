#!/usr/bin/env python3
"""App-clustered statistics with Holm correction and a MUG (minimum useful gain) test.

The independent unit is the APPLICATION (family), not (trace x capacity).

Input CSV: trace, family, method, miss_ratio
(repeat per trace; multiple rows per trace are averaged to one pair.)

For each method vs. a reference method:
  - paired per-trace delta = miss_ratio(method) - miss_ratio(reference)
  - family-level mean deltas (n_families clusters)
  - cluster bootstrap 95% CI (resample families)
  - two-sided Wilcoxon signed-rank on family means
  - Holm correction across all tested methods
  - rank-biserial correlation
  - MUG test: counts as a real improvement only if mean_delta <= -MUG AND the
    CI upper bound <= -MUG (so the whole CI clears the useful-gain bar)

Usage:
    python3 cluster_stats.py --results results.csv --reference S3-FIFO --mug 0.02
    python3 cluster_stats.py --selftest
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict

import numpy as np
import scipy.stats as stats


def load_pairs(rows):
    # mean miss_ratio per (method, trace)
    acc = defaultdict(list)
    fam_of = {}
    for r in rows:
        acc[(r["method"], r["trace"])].append(float(r["miss_ratio"]))
        fam_of[r["trace"]] = r["family"]
    mr = {k: float(np.mean(v)) for k, v in acc.items()}
    return mr, fam_of


def holm(pvals):
    n = len(pvals)
    order = sorted(range(n), key=lambda i: pvals[i])
    adj = [0.0] * n
    prev = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, pvals[i] * (n - rank))
        prev = max(prev, val)
        adj[i] = prev
    return adj


def analyze(rows, reference, mug, B=10000, seed=20261130, alpha=0.05):
    mr, fam_of = load_pairs(rows)
    methods = sorted({m for (m, _t) in mr})
    ref = {(t): v for (m, t), v in mr.items() if m == reference}
    traces = sorted(ref)
    rng = np.random.default_rng(seed)

    out = []
    p_raws = []
    for m in methods:
        if m == reference:
            continue
        deltas = []
        fams = []
        for t in traces:
            if (m, t) in mr:
                deltas.append(mr[(m, t)] - ref[t])
                fams.append(fam_of[t])
        deltas = np.asarray(deltas)
        fams = np.asarray(fams)
        fam_uniq = sorted(set(fams))
        fam_means = np.array([deltas[fams == f].mean() for f in fam_uniq])
        # cluster bootstrap over families
        boot = []
        for _ in range(B):
            pick = rng.integers(0, len(fam_uniq), size=len(fam_uniq))
            vals = np.concatenate([deltas[fams == fam_uniq[i]] for i in pick])
            boot.append(vals.mean())
        ci_lo, ci_hi = np.quantile(boot, [0.025, 0.975])
        if np.allclose(fam_means, 0.0):
            # Degenerate: identical traces -> no rank signal, scipy warns.
            p = 1.0
        else:
            try:
                _, p = stats.wilcoxon(fam_means, alternative="two-sided")
                if np.isnan(p):
                    p = 1.0
            except ValueError:
                p = 1.0
        ranks = stats.rankdata(np.abs(fam_means))
        w_pos = ranks[fam_means > 0].sum()
        w_neg = ranks[fam_means < 0].sum()
        rb = (w_pos - w_neg) / max(1e-12, w_pos + w_neg)
        mean_mr = np.mean([mr[(m, t)] for t in traces if (m, t) in mr])
        out.append(dict(method=m, n_pairs=len(deltas), n_fam=len(fam_uniq),
                        mean_delta=float(deltas.mean()), ci_lo=float(ci_lo),
                        ci_hi=float(ci_hi), p_raw=float(p), rb=float(rb),
                        mean_mr=float(mean_mr)))
        p_raws.append(float(p))

    adj = holm(p_raws) if p_raws else []
    for rec, pa in zip(out, adj):
        rec["p_holm"] = pa
        rec["captures_mug"] = bool(rec["mean_delta"] <= -mug and rec["ci_hi"] <= -mug
                                   and rec["p_holm"] < alpha)
    return out


def print_table(out, reference):
    print(f"reference = {reference}  (delta = method - reference; negative = better)")
    hdr = f"{'method':16s} {'nPair':>5s} {'nFam':>4s} {'mean_d':>8s} {'95% CI':>20s} {'p_raw':>7s} {'p_holm':>7s} {'rb':>6s} {'MUG':>4s}"
    print(hdr)
    for r in sorted(out, key=lambda x: x["mean_delta"]):
        ci = f"[{r['ci_lo']:+.4f},{r['ci_hi']:+.4f}]"
        print(f"{r['method']:16s} {r['n_pairs']:5d} {r['n_fam']:4d} {r['mean_delta']:+8.4f} "
              f"{ci:>20s} {r['p_raw']:7.4f} {r['p_holm']:7.4f} {r['rb']:+6.2f} {str(r['captures_mug']):>4s}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results")
    ap.add_argument("--reference", default="S3-FIFO")
    ap.add_argument("--mug", type=float, default=0.02)
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    with open(args.results, newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = analyze(rows, args.reference, args.mug)
    print_table(out, args.reference)
    if args.out:
        fields = list(out[0].keys())
        with open(args.out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(out)


def _mk(method, fam_mr, traces_per_fam=3):
    rows = []
    for fam, base in fam_mr.items():
        for k in range(traces_per_fam):
            rows.append({"trace": f"{fam}_t{k}", "family": fam, "method": method,
                         "miss_ratio": base})
    return rows


def selftest():
    import random
    rnd = random.Random(1)
    fams = [f"app{i}" for i in range(20)]
    ref_rows, good, same, bad = [], [], [], []
    for f in fams:
        r = 0.50 + rnd.uniform(-0.05, 0.05)
        ref_rows += _mk("S3-FIFO", {f: r})
        good += _mk("good", {f: r - 0.05})      # 5 pp better
        same += _mk("same", {f: r})              # identical
        bad += _mk("bad", {f: r + 0.03})         # worse
    rows = ref_rows + good + same + bad
    out = analyze(rows, "S3-FIFO", mug=0.02, B=2000)
    by = {r["method"]: r for r in out}
    assert by["good"]["p_holm"] < 0.05 and by["good"]["captures_mug"], by["good"]
    assert by["bad"]["mean_delta"] > 0, by["bad"]
    assert by["same"]["p_raw"] > 0.5, by["same"]
    print("cluster_stats selftest: PASS")


if __name__ == "__main__":
    main()
