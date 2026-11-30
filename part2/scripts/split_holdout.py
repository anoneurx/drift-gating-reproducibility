#!/usr/bin/env python3
"""Whole-application holdout splitter.

Splits a trace manifest into train/val/test **by family (= application identity)**
so no application (and therefore no window) leaks across splits. Optionally
stratifies by `source` so each source contributes to each split when possible.

Usage:
    python3 split_holdout.py --manifest manifest.csv --out splits.csv \
        --fractions 0.6,0.2,0.2 --seed 42
    python3 split_holdout.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from collections import defaultdict


def split_families(rows, fractions=(0.6, 0.2, 0.2), seed=42, stratify="source"):
    """Return {family: split}. Families are the atomic unit."""
    fam_src = {}
    for r in rows:
        fam_src.setdefault(r["family"], r.get(stratify, "") if stratify else "")
    by_src = defaultdict(list)
    for fam, src in fam_src.items():
        by_src[src].append(fam)

    rng = random.Random(seed)
    assign = {}
    for src in sorted(by_src):
        fams = sorted(by_src[src])
        rng.shuffle(fams)
        n = len(fams)
        n_tr = int(round(n * fractions[0]))
        n_va = int(round(n * fractions[1]))
        # guarantee at least one val/test family when the source is big enough
        if n >= 3:
            n_tr = max(1, min(n_tr, n - 2))
            n_va = max(1, min(n_va, n - n_tr - 1))
        for i, fam in enumerate(fams):
            assign[fam] = "train" if i < n_tr else ("val" if i < n_tr + n_va else "test")
    return assign


def attach_split(rows, assign):
    out = []
    for r in rows:
        r2 = dict(r)
        r2["split"] = assign[r["family"]]
        out.append(r2)
    return out


def check_no_leakage(split_rows):
    fam_splits = defaultdict(set)
    for r in split_rows:
        fam_splits[r["family"]].add(r["split"])
    leaks = {f: s for f, s in fam_splits.items() if len(s) > 1}
    if leaks:
        raise SystemExit(f"LEAKAGE: families in multiple splits: {leaks}")
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--out", default="splits.csv")
    ap.add_argument("--fractions", default="0.6,0.2,0.2")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stratify", default="source")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    fr = tuple(float(x) for x in args.fractions.split(","))
    with open(args.manifest, newline="") as fh:
        rows = list(csv.DictReader(fh))
    assign = split_families(rows, fr, args.seed, args.stratify)
    out = attach_split(rows, assign)
    check_no_leakage(out)
    fields = list(rows[0].keys())
    if "split" not in fields:
        fields.append("split")
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(out)
    counts = defaultdict(int)
    for r in out:
        counts[r["split"]] += 1
    fams = {s: len({r["family"] for r in out if r["split"] == s}) for s in ("train", "val", "test")}
    print(f"rows: {dict(counts)}")
    print(f"families: {fams}")
    print(f"wrote {args.out}")


def selftest():
    # 12 families over 3 sources -> deterministic, disjoint, roughly 60/20/20.
    rows = []
    for si, src in enumerate(("real_app", "fiu", "pdl")):
        for f in range(4):
            for cap in (0.01, 0.05):
                rows.append({"trace": f"{src}_f{f}_c{cap}", "family": f"{src}_f{f}",
                             "source": src})
    a1 = split_families(rows, (0.6, 0.2, 0.2), seed=7, stratify="source")
    a2 = split_families(rows, (0.6, 0.2, 0.2), seed=7, stratify="source")
    assert a1 == a2, "not deterministic"
    out = attach_split(rows, a1)
    check_no_leakage(out)
    # every source should appear in test (each source has >=3 families)
    for src in ("real_app", "fiu", "pdl"):
        assert any(r["source"] == src and r["split"] == "test" for r in out), src
    fam_splits = {f: a1[f] for f in a1}
    tr = sum(v == "train" for v in fam_splits.values())
    te = sum(v == "test" for v in fam_splits.values())
    assert tr == 6 and te == 3, (tr, te)  # 12 families, 0.6/0.2/0.2
    print("split_holdout selftest: PASS")


if __name__ == "__main__":
    main()
