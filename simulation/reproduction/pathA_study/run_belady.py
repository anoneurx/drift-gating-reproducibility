#!/usr/bin/env python3
"""Compute Belady MIN on exactly the evaluation window used by the study.

The study simulator discards a per-trace warmup prefix (the ``warm`` column of
``results/raw/oracle_summary.csv``) and scores every policy on the remaining
references.  Belady must be evaluated on that same window, otherwise the
"optimal" curve is measured on a different (and often harder) phase and can
appear worse than a real policy.

This script reads the warmup, capacity and reference count from
``oracle_summary.csv``, recomputes Belady for each (trace, capacity) pair and
writes ``results/reproduced_statistics/belady_min.csv``.
"""
from __future__ import annotations

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from belady_min import belady_misses, read_trace  # noqa: E402

from run_study import discover  # noqa: E402


def _paths() -> dict[str, Path]:
    return {label: path for label, _family, _source, path in discover()}


def run_one(job):
    label, family, source, cap_frac, cap, wss, warm, refs, eval_refs, path = job
    data = read_trace(str(path))
    if len(data) != refs:
        raise RuntimeError(f"{label}: summary refs={refs} but trace has {len(data)}")
    # The simulator scores [warm, warm + nwin*window); truncate the stream there
    # so Belady optimises over exactly the references the policies are scored on.
    end = warm + eval_refs
    data = data[:end]
    eval_misses, total_misses = belady_misses(data, cap, warmup=warm)
    return {
        "trace": label,
        "family": family,
        "source": source,
        "cap_frac": cap_frac,
        "C": cap,
        "wss": wss,
        "refs": refs,
        "warmup": warm,
        "eval_refs": eval_refs,
        "belady_misses": eval_misses,
        "belady_total_misses": total_misses,
        "belady_miss_ratio": f"{eval_misses / eval_refs:.9f}",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default=str(ROOT / "results" / "raw" / "oracle_summary.csv"))
    ap.add_argument(
        "--out",
        default=str(ROOT / "results" / "reproduced_statistics" / "belady_min.csv"),
    )
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    paths = _paths()
    jobs = []
    seen = set()
    with open(args.summary, newline="") as fh:
        for r in csv.DictReader(fh):
            label = r["trace"]
            key = (label, r["cap_frac"])
            if key in seen:
                continue
            seen.add(key)
            if label not in paths:
                raise RuntimeError(f"no trace file for {label}")
            jobs.append(
                (
                    label,
                    r["family"],
                    r["source"],
                    r["cap_frac"],
                    int(r["C"]),
                    int(r["wss"]),
                    int(r["warm"]),
                    int(r["refs"]),
                    int(r["nwin"]) * int(r["window"]),
                    paths[label],
                )
            )

    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, j) for j in jobs]
        for fut in as_completed(futs):
            rows.append(fut.result())

    rows.sort(key=lambda r: (r["trace"], float(r["cap_frac"])))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
