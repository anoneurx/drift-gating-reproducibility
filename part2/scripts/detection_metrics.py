#!/usr/bin/env python3
"""Detection-quality metrics: precision, recall, delay, false alarms.

Input CSV columns (one row per trace/scenario):
    trace, family, total_refs, drift_refs, alarm_refs
where `drift_refs` and `alarm_refs` are ';'-separated reference indices.

An alarm matches a drift if it falls in [drift, drift + tol]. Unmatched alarms
are false positives; unmatched drifts are misses. Delay = alarm - drift.

Drift onsets are assumed to be placed at arbitrary offsets (NOT epoch-aligned);
the scenario generator must apply random phase jitter so this holds.

Usage:
    python3 detection_metrics.py --events events.csv --tol 20000
    python3 detection_metrics.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import statistics


def parse_positions(s):
    if s is None:
        return []
    s = str(s).strip()
    if not s:
        return []
    return [int(float(x)) for x in s.replace(",", ";").split(";") if x.strip()]


def match(drifts, alarms, tol):
    used = set()
    delays = []
    for d in sorted(drifts):
        cand = [a for a in alarms if a not in used and d <= a <= d + tol]
        if cand:
            a = min(cand)
            used.add(a)
            delays.append(a - d)
        else:
            delays.append(None)
    fp = [a for a in alarms if a not in used]
    return delays, fp


def summarize(rows, tol):
    total_refs = 0
    n_drift = n_matched = n_fp = 0
    all_delays = []
    by_scenario = {}
    for r in rows:
        total_refs += int(float(r.get("total_refs", 0)))
        delays, fp = match(parse_positions(r.get("drift_refs")), parse_positions(r.get("alarm_refs")), tol)
        n_drift += len(delays)
        n_matched += sum(d is not None for d in delays)
        n_fp += len(fp)
        all_delays += [d for d in delays if d is not None]
        sc = r.get("scenario", "all")
        s = by_scenario.setdefault(
            sc, {"drift": 0, "matched": 0, "fp": 0, "delays": [], "refs": 0})
        s["refs"] += int(float(r.get("total_refs", 0)))
        s["drift"] += len(delays)
        s["matched"] += sum(d is not None for d in delays)
        s["fp"] += len(fp)
        s["delays"] += [d for d in delays if d is not None]

    def agg(n_drift, fp, matched, refs, delays):
        recall = matched / n_drift if n_drift else float("nan")
        precision = matched / (matched + fp) if (matched + fp) else float("nan")
        far = 1000.0 * fp / refs if refs else float("nan")
        dmed = statistics.median(delays) if delays else float("nan")
        dmean = statistics.mean(delays) if delays else float("nan")
        return dict(recall=recall, precision=precision, far_per_1k=far,
                    delay_median=dmed, delay_mean=dmean, n_drift=n_drift, n_fp=fp)

    overall = agg(n_drift, n_fp, n_matched, total_refs, all_delays)
    overall["delay_samples"] = all_delays
    scen = {k: agg(v["drift"], v["fp"], v["matched"], v["refs"], v["delays"])
            for k, v in by_scenario.items()}
    return overall, scen


def fmt(m):
    return (f"recall={m['recall']:.3f} precision={m['precision']:.3f} "
            f"delay_med={m['delay_median']} delay_mean={m['delay_mean']:.1f} "
            f"FAR/1k={m['far_per_1k']:.4f} (drift={m['n_drift']} fp={m['n_fp']})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--events")
    ap.add_argument("--tol", type=int, default=20000)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    with open(args.events, newline="") as fh:
        rows = list(csv.DictReader(fh))
    overall, scen = summarize(rows, args.tol)
    print("OVERALL:", fmt(overall))
    for k in sorted(scen):
        if k != "all":
            print(f"  [{k}]", fmt(scen[k]))


def selftest():
    rows = [
        {"trace": "A", "family": "a", "total_refs": "100000",
         "drift_refs": "20000;60000", "alarm_refs": "21000;62000"},
        {"trace": "B", "family": "b", "total_refs": "100000",
         "drift_refs": "30000", "alarm_refs": "10000;31000"},
    ]
    o, _ = summarize(rows, tol=5000)
    assert o["recall"] == 1.0, o["recall"]
    assert abs(o["precision"] - 0.75) < 1e-9, o["precision"]
    assert o["delay_median"] == 1000, o["delay_median"]
    assert abs(o["far_per_1k"] - 0.005) < 1e-12, o["far_per_1k"]
    # a miss case: no alarm near the drift
    o2, _ = summarize([{"trace": "C", "family": "c", "total_refs": "10000",
                        "drift_refs": "5000", "alarm_refs": ""}], tol=1000)
    assert o2["recall"] == 0.0 and o2["n_fp"] == 0, o2
    print("detection_metrics selftest: PASS")


if __name__ == "__main__":
    main()
