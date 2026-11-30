#!/usr/bin/env python3
"""Reversal / harmful-switch metric for switching controllers.

Input CSV: trace, window, policy [, chosen_miss, incumbent_miss]
(one row per executed window; `policy` = active policy in that window).

Definitions (pre-registered in PROTOCOL.md):
  * switch      : window t where policy[t] != policy[t-1]
  * reversal    : a switch at t that returns to a policy already used within the
                  previous K windows (a flip-flop); default K=2 => strict A->B->A.
  * reversal_rate       = reversals / switches
  * harmful switch      : a switch window where chosen_miss > incumbent_miss
                          (the switch made that window worse than staying).
                          Requires the two miss columns; skipped otherwise.
  * harmful_switch_rate = harmful / switches

Usage:
    python3 reversal_metrics.py --sequence seq.csv --k 2
    python3 reversal_metrics.py --selftest
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict


def per_trace(windows, policies, chosen, incumbent, k):
    order = sorted(range(len(windows)), key=lambda i: windows[i])
    pol = [policies[i] for i in order]
    ch = [chosen[i] for i in order] if chosen is not None else None
    inc = [incumbent[i] for i in order] if incumbent is not None else None

    switches = 0
    reversals = 0
    harmful = 0
    have_miss = ch is not None and inc is not None
    for i in range(1, len(pol)):
        if pol[i] == pol[i - 1]:
            continue
        switches += 1
        recent = set(pol[max(0, i - k):i])
        if pol[i] in recent:
            reversals += 1
        if have_miss and ch[i] > inc[i]:
            harmful += 1
    return dict(switches=switches, reversals=reversals,
                harmful=harmful if have_miss else None, have_miss=have_miss)


def analyze(rows, k=2):
    g = defaultdict(lambda: dict(window=[], policy=[], chosen=[], incumbent=[]))
    has_miss = all("chosen_miss" in r and "incumbent_miss" in r for r in rows) and rows
    for r in rows:
        d = g[r["trace"]]
        d["window"].append(float(r["window"]))
        d["policy"].append(r["policy"])
        if "chosen_miss" in r:
            d["chosen"].append(float(r["chosen_miss"]))
            d["incumbent"].append(float(r["incumbent_miss"]))
    agg = dict(switches=0, reversals=0, harmful=0)
    for t, d in g.items():
        pt = per_trace(d["window"], d["policy"],
                       d["chosen"] if has_miss else None,
                       d["incumbent"] if has_miss else None, k)
        agg["switches"] += pt["switches"]
        agg["reversals"] += pt["reversals"]
        agg["harmful"] += pt["harmful"] or 0
    sw = agg["switches"]
    return dict(
        k=k,
        switches=sw,
        reversals=agg["reversals"],
        reversal_rate=(agg["reversals"] / sw) if sw else float("nan"),
        harmful=agg["harmful"] if has_miss else None,
        harmful_switch_rate=(agg["harmful"] / sw) if (sw and has_miss) else None,
        have_miss=bool(has_miss),
        per_trace_n=len(g),
    )


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sequence")
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    with open(args.sequence, newline="") as fh:
        rows = list(csv.DictReader(fh))
    res = analyze(rows, args.k)
    print(f"traces={res['per_trace_n']} switches={res['switches']} "
          f"reversal_rate={res['reversal_rate']:.3f}")
    if res["have_miss"]:
        print(f"harmful_switch_rate={res['harmful_switch_rate']:.3f} "
              f"(harmful={res['harmful']}/{res['switches']})")
    else:
        print("harmful_switch_rate: n/a (no chosen_miss/incumbent_miss columns)")


def selftest():
    rows = []
    pol = ["A", "A", "B", "A", "B", "B", "A"]
    ch = [10, 10, 12, 9, 12, 10, 8]
    inc = [10, 10, 10, 10, 10, 10, 10]
    for i, (p, c, n) in enumerate(zip(pol, ch, inc)):
        rows.append({"trace": "T", "window": str(i), "policy": p,
                     "chosen_miss": str(c), "incumbent_miss": str(n)})
    r = analyze(rows, k=2)
    assert r["switches"] == 4, r["switches"]          # A->B, B->A, A->B, B->A
    assert r["reversals"] == 2, r["reversals"]        # i=3 (A), i=4 (B)
    assert abs(r["reversal_rate"] - 0.5) < 1e-9, r["reversal_rate"]
    assert r["harmful"] == 2, r["harmful"]            # i=2 (12>10), i=4 (12>10)
    assert abs(r["harmful_switch_rate"] - 0.5) < 1e-9, r["harmful_switch_rate"]
    # without miss columns
    rows2 = [{"trace": "T", "window": str(i), "policy": p} for i, p in enumerate(pol)]
    r2 = analyze(rows2, k=2)
    assert r2["have_miss"] is False and r2["harmful_switch_rate"] is None, r2
    print("reversal_metrics selftest: PASS")


if __name__ == "__main__":
    main()
