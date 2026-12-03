#!/usr/bin/env python3
"""reproduction/pathA_study/audit_trace_corpus.py

Deterministic, trace-only audit of the evaluation corpus (Task 3).

Every reported quantity is derived from the manifest row and the actual trace
bytes. The script does not use miss-rate outcomes, so it cannot select a
cohort by outcome. It reports, per trace:

  * references (from bytes) and consistency with the manifest,
  * WSS / distinct pages and max page id (from bytes),
  * compulsory misses and compulsory miss fraction,
  * raw and simulator-warm-up evaluation windows at each configured W,
  * whether the trace supplies the required >= 40 windows at W = 50,000,
  * family/seed/split structure and the trace SHA-256.

Usage:
  python3 reproduction/pathA_study/audit_trace_corpus.py [--check] [--force]

``--check`` recomputes everything and compares against the committed CSV/JSON
without writing. Exit codes: 0 = ok, 1 = check/config failure, 2 = blocked
(missing trace file or malformed input).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "trace_corpus_audit.json"
DEFAULT_CSV = ROOT / "results" / "raw" / "trace_corpus_audit.csv"
DEFAULT_JSON = ROOT / "results" / "reproduced_statistics" / "trace_corpus_audit.json"

MANIFEST_FIELDS = ["trace", "family", "source", "path", "refs", "wss", "max_id", "np", "capacities"]


def _fmt(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.12g}"
    return str(value)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_seed_split(name: str, pattern: re.Pattern):
    seed = ""
    match = pattern.search(name)
    if match:
        seed = match.group(1)
    split = ""
    if name.endswith("_test"):
        split = "test"
    elif name.endswith("_train"):
        split = "train"
    return seed, split


def _load_config() -> dict:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    required = {
        "manifest", "window_sizes", "required_window_size", "required_windows",
        "warmup_refs", "warmup_fraction", "trace_record", "capacity_fractions",
        "compulsory_miss_definition", "seed_pattern", "license_constraints",
    }
    missing = required - set(cfg)
    if missing:
        raise ValueError(f"config missing keys: {sorted(missing)}")
    if cfg["required_window_size"] not in cfg["window_sizes"]:
        raise ValueError("required_window_size must be one of window_sizes")
    if not (0.0 <= cfg["warmup_fraction"] < 1.0):
        raise ValueError("warmup_fraction must be in [0, 1)")
    return cfg


def _read_manifest(path: Path):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != MANIFEST_FIELDS:
            raise ValueError(f"unexpected manifest fields: {reader.fieldnames}")
        return list(reader)


def compute_rows(cfg: dict):
    manifest_path = ROOT / cfg["manifest"]
    manifest = _read_manifest(manifest_path)
    windows = [int(w) for w in cfg["window_sizes"]]
    required_w = int(cfg["required_window_size"])
    required_n = int(cfg["required_windows"])
    warm_refs = int(cfg["warmup_refs"])
    warm_frac = float(cfg["warmup_fraction"])
    pattern = re.compile(cfg["seed_pattern"])

    rows = []
    mismatches = []
    for entry in manifest:
        trace_path = ROOT / entry["path"]
        if not trace_path.is_file():
            raise FileNotFoundError(f"missing trace file: {trace_path}")
        raw = trace_path.read_bytes()
        if len(raw) % 4 != 0:
            raise ValueError(f"{trace_path} length {len(raw)} is not a multiple of 4")
        data = np.frombuffer(raw, dtype="<u4")
        n_refs = int(data.size)
        if n_refs == 0:
            raise ValueError(f"empty trace: {trace_path}")
        distinct = np.unique(data)
        wss = int(distinct.size)
        max_id = int(distinct[-1])
        warm = min(warm_refs, int(n_refs * warm_frac))
        eval_windows = {w: (n_refs - warm) // w for w in windows}
        raw_windows = {w: n_refs // w for w in windows}
        seed, split = _parse_seed_split(entry["trace"], pattern)
        compulsory_fraction = wss / n_refs

        manifest_refs = int(entry["refs"])
        manifest_wss = int(entry["wss"])
        manifest_max_id = int(entry["max_id"])
        manifest_np = int(entry["np"])
        consistent = (
            n_refs == manifest_refs
            and wss == manifest_wss
            and max_id == manifest_max_id
            and manifest_np == max_id + 1
        )
        if not consistent:
            mismatches.append({
                "trace": entry["trace"],
                "refs": [manifest_refs, n_refs],
                "wss": [manifest_wss, wss],
                "max_id": [manifest_max_id, max_id],
                "np": [manifest_np, max_id + 1],
            })

        row = {
            "trace": entry["trace"],
            "family": entry["family"],
            "source": entry["source"],
            "path": entry["path"],
            "refs_manifest": manifest_refs,
            "refs_file": n_refs,
            "wss_manifest": manifest_wss,
            "wss_file": wss,
            "max_id_manifest": manifest_max_id,
            "max_id_file": max_id,
            "manifest_consistent": consistent,
            "seed": seed,
            "split": split,
            "compulsory_misses": wss,
            "compulsory_fraction": compulsory_fraction,
        }
        for w in windows:
            row[f"raw_windows_{w}"] = raw_windows[w]
        for w in windows:
            row[f"eval_windows_{w}"] = eval_windows[w]
        row["eval_windows_at_required"] = eval_windows[required_w]
        row["meets_required_windows"] = eval_windows[required_w] >= required_n
        row["sha256"] = hashlib.sha256(raw).hexdigest()
        rows.append(row)

    if mismatches:
        raise ValueError(f"manifest/file mismatches: {json.dumps(mismatches, indent=2)}")
    summary = _summarize(cfg, rows, manifest_path)
    return rows, summary


def _stats(values):
    values = list(values)
    if not values:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {
        "n": len(values),
        "min": min(values),
        "median": statistics.median(values),
        "max": max(values),
    }


def _summarize(cfg: dict, rows, manifest_path: Path):
    required_w = int(cfg["required_window_size"])
    required_n = int(cfg["required_windows"])
    windows = [int(w) for w in cfg["window_sizes"]]

    source_counts = {}
    for row in rows:
        source_counts[row["source"]] = source_counts.get(row["source"], 0) + 1

    families = {}
    for row in rows:
        fam = families.setdefault(row["family"], {
            "source": row["source"],
            "traces": [],
            "seeds": set(),
            "splits": set(),
        })
        fam["traces"].append(row["trace"])
        if row["seed"]:
            fam["seeds"].add(row["seed"])
        if row["split"]:
            fam["splits"].add(row["split"])
    family_structure = {
        fam: {
            "source": info["source"],
            "trace_count": len(info["traces"]),
            "traces": sorted(info["traces"]),
            "seeds": sorted(info["seeds"]),
            "splits": sorted(info["splits"]),
        }
        for fam, info in sorted(families.items())
    }

    coverage = {"ge_40": 0, "10_39": 0, "5_9": 0, "1_4": 0, "0": 0}
    for row in rows:
        n = row["eval_windows_at_required"]
        if n >= required_n:
            coverage["ge_40"] += 1
        elif n >= 10:
            coverage["10_39"] += 1
        elif n >= 5:
            coverage["5_9"] += 1
        elif n >= 1:
            coverage["1_4"] += 1
        else:
            coverage["0"] += 1

    by_source = {}
    for row in rows:
        by_source.setdefault(row["source"], []).append(row["eval_windows_at_required"])
    eval_by_source = {
        source: {
            "n_traces": len(values),
            "min": min(values),
            "median": statistics.median(values),
            "max": max(values),
            "n_meeting_required": sum(1 for v in values if v >= required_n),
        }
        for source, values in sorted(by_source.items())
    }

    family_max = {}
    for row in rows:
        family_max[row["family"]] = max(
            family_max.get(row["family"], 0), row["eval_windows_at_required"]
        )
    families_meeting = sorted(f for f, v in family_max.items() if v >= required_n)
    family_windows = {
        fam: {
            "max_eval_windows_at_required": family_max[fam],
            "meets_required": family_max[fam] >= required_n,
        }
        for fam in sorted(family_max)
    }

    refs_stats = _stats(row["refs_file"] for row in rows)
    compulsory_stats = _stats(row["compulsory_fraction"] for row in rows)
    window_stats = {
        str(w): _stats(row[f"eval_windows_{w}"] for row in rows) for w in windows
    }

    return {
        "manifest": cfg["manifest"],
        "manifest_sha256": _sha256(manifest_path),
        "config_sha256": _sha256(CONFIG),
        "trace_count": len(rows),
        "family_count": len(families),
        "source_counts": dict(sorted(source_counts.items())),
        "window_sizes": windows,
        "required_window_size": required_w,
        "required_windows": required_n,
        "warmup_rule": cfg["warmup_rule"],
        "trace_record": cfg["trace_record"],
        "compulsory_miss_definition": cfg["compulsory_miss_definition"],
        "reference_count": refs_stats,
        "compulsory_fraction": compulsory_stats,
        "eval_window_count_by_window_size": window_stats,
        "coverage_at_required_window": coverage,
        "eval_windows_at_required_window_by_source": eval_by_source,
        "traces_meeting_required_windows": sorted(
            row["trace"] for row in rows if row["meets_required_windows"]
        ),
        "count_meeting_required_windows": sum(
            1 for row in rows if row["meets_required_windows"]
        ),
        "families_meeting_required_windows": families_meeting,
        "family_coverage_at_required_window": family_windows,
        "family_structure": family_structure,
        "manifest_consistency": {
            "all_rows_match_trace_bytes": all(row["manifest_consistent"] for row in rows),
            "checked_rows": len(rows),
        },
        "license_constraints": cfg["license_constraints"],
        "limitations": [
            "Only traces whose evaluation-window count at the required size reaches the threshold can support that window count; shorter traces are reported as insufficient, not padded or synthesized.",
            "The 60 instrumented-program traces are 15 kernels x 4 seed variants, so family-level conclusions have at most 4 correlated observations per kernel.",
            "The 12 FIU and 6 PDL traces are upstream-only in this worktree and must not be redistributed.",
            "Window counts use the simulator warm-up rule (min(100000, floor(refs/10))); raw windows without warm-up are also recorded per trace.",
        ],
    }


def _csv_fields(cfg: dict):
    windows = [int(w) for w in cfg["window_sizes"]]
    fields = [
        "trace", "family", "source", "path",
        "refs_manifest", "refs_file", "wss_manifest", "wss_file",
        "max_id_manifest", "max_id_file", "manifest_consistent",
        "seed", "split", "compulsory_misses", "compulsory_fraction",
    ]
    fields += [f"raw_windows_{w}" for w in windows]
    fields += [f"eval_windows_{w}" for w in windows]
    fields += ["eval_windows_at_required", "meets_required_windows", "sha256"]
    return fields


def _render_csv(cfg: dict, rows) -> str:
    import io
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_csv_fields(cfg), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _fmt(row[k]) for k in writer.fieldnames})
    return buffer.getvalue()


def _render_json(summary) -> str:
    return json.dumps(summary, indent=2, sort_keys=True) + "\n"


def _check(cfg: dict, rows, summary) -> int:
    expected_csv = _render_csv(cfg, rows)
    expected_json = _render_json(summary)
    problems = []
    if not DEFAULT_CSV.is_file():
        problems.append(f"missing {DEFAULT_CSV}")
    else:
        actual = DEFAULT_CSV.read_text(encoding="utf-8")
        if actual != expected_csv:
            problems.append(f"{DEFAULT_CSV} does not match recomputed bytes")
    if not DEFAULT_JSON.is_file():
        problems.append(f"missing {DEFAULT_JSON}")
    else:
        actual = DEFAULT_JSON.read_text(encoding="utf-8")
        if actual != expected_json:
            problems.append(f"{DEFAULT_JSON} does not match recomputed content")
    if problems:
        print("TRACE CORPUS CHECK FAILED:")
        for problem in problems:
            print("  -", problem)
        return 1
    print(f"TRACE CORPUS OK: {len(rows)} traces, {summary['family_count']} families")
    print(f"  traces meeting >= {summary['required_windows']} windows at "
          f"W={summary['required_window_size']}: "
          f"{summary['count_meeting_required_windows']}")
    print(f"  sources: {summary['source_counts']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="recompute and compare against committed outputs")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing output files")
    args = parser.parse_args()

    try:
        cfg = _load_config()
        rows, summary = compute_rows(cfg)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2

    if args.check:
        return _check(cfg, rows, summary)

    if (DEFAULT_CSV.exists() or DEFAULT_JSON.exists()) and not args.force:
        print(f"refusing to overwrite {DEFAULT_CSV} / {DEFAULT_JSON}; use --force",
              file=sys.stderr)
        return 1
    DEFAULT_CSV.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_CSV.write_text(_render_csv(cfg, rows), encoding="utf-8")
    DEFAULT_JSON.write_text(_render_json(summary), encoding="utf-8")
    print(f"wrote {len(rows)} trace rows to {DEFAULT_CSV.relative_to(ROOT)}")
    print(f"wrote summary to {DEFAULT_JSON.relative_to(ROOT)}")
    print(f"  traces meeting >= {summary['required_windows']} windows at "
          f"W={summary['required_window_size']}: "
          f"{summary['count_meeting_required_windows']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
