#!/usr/bin/env python3
"""Rerun of every S3-FIFO-dependent HAP step with the libCacheSim-conformant S3-FIFO
(supervisor review round 5, point 4: libCacheSim as primary reference).

S3-FIFO = `pathA_sim --s3fifo lcs` (tests/external_validation/test_s3fifo_lcs_conformance.py: 18/18
matched configurations; LRU, 2Q, ARC and SIEVE already matched). Everything else is unchanged from the
original runners (reproduction/holdout/run_holdout.py, headline_modern5.py, independent/run_independent.py,
independent2/run_ind2.py): same traces, capacities, W = 50,000, warm-up, beam widths, costs, Zipf-control
seeds (_stable_seed(20261201, trace)) and WAKMan rule (wak_audit, now with HAP_S3FIFO=lcs).

Per (trace, capacity):
  1. --mode all --modern6                  -> static policies, controllers with modern6 candidates
  2. controllers with modern5 candidates   -> build copy whose modern6 candidate list is modern5
  3. --mode controllers                    -> controllers with controller6 candidates
  4. --mode stateaware modern6,modern5,controller6, beam 4, beta 0 and 1 -> P1, P2, P6
  5. P3 support-matched Zipf control, stateaware modern6,modern5, beam 1, beta 0
  6. WAKMan rule (wak_audit)
Usage: run_corpus_lcs.py CORPUS (holdout | independent | independent2). Output:
results/lcs_primary/<CORPUS>/pairs/*.json, then aggregated CSVs in results/lcs_primary/<CORPUS>/.
Env: WORKERS (default 6), LCS_RUN_TMP (default ~/.cache/hap_tmp).
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/pathA_study"))
from run_noise_floor import _stable_seed, generate_support_matched_control  # noqa: E402

SIM = ROOT / "src/pathA_sim"
SRC = ROOT / "src/pathA_sim.cpp"
WORK = ROOT / ".work"
CTRL5 = WORK / "pathA_sim_ctrlm5_lcs"
WAK = ROOT / "reproduction/c1_published_switching/wak_audit"
WAK_COLS = ["trace", "C", "window", "nwin", "mr_lru", "mr_s3fifo", "mr_wak_live", "mr_wak_replay",
            "wak_switches", "wak_windows_s3fifo", "mr_wakwarm_live", "mr_wakwarm_replay",
            "wakwarm_switches", "p1_gain", "p6_gain", "p6_gain_raw", "p6_switches"]
M6_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"};'
M5_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"};  // build copy: modern5'
MANIFEST = {"holdout": "results/holdout/manifest.csv", "independent": "results/independent/manifest.csv",
            "independent2": "results/independent2/manifest.csv"}
W = 50000
CAPS = (0.01, 0.05, 0.10)
ENV = dict(os.environ, HAP_S3FIFO="lcs")


def build():
    src = SRC.read_text()
    assert src.count(M6_LINE) == 1, "controller candidate line not found"
    WORK.mkdir(exist_ok=True)
    (WORK / "pathA_sim_ctrlm5_lcs.cpp").write_text(src.replace(M6_LINE, M5_LINE))
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(CTRL5), str(WORK / "pathA_sim_ctrlm5_lcs.cpp")], check=True)
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(WAK), str(WAK) + ".cpp"], check=True)


def read(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or any(k is None or v is None for r in rows for k, v in r.items()):
        raise RuntimeError(f"incomplete simulator output: {path}")
    return rows


def sim(binary, mode, trace, label, family, source, cap, C, np_sz, pref, extra=()):
    cmd = [str(binary), "--mode", mode, "--s3fifo", "lcs", "--trace", str(trace), "--label", label,
           "--family", family, "--source", source, "--cap-frac", f"{cap:.2f}", "--C", str(C),
           "--np", str(np_sz), "--window", str(W), "--out-prefix", str(pref), *extra]
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
    if p.returncode != 0:
        raise RuntimeError(f"{label} {mode} C={C}: {p.stderr.strip()[-300:]}")


KEYS = {"policy", "controllers_modern6", "controllers_modern5", "controllers_controller6", "state_aware",
        "p3_control", "wakman"}


def valid(f):
    """A stored pair counts as done only if it parses and has every table (resume after interruption)."""
    try:
        d = json.loads(f.read_text())
        return KEYS <= set(d) and all(d[k] for k in KEYS)
    except (OSError, ValueError):
        return False


def job(corpus, row, cap, pairs_dir):
    out_file = pairs_dir / f"{row['trace']}__{cap:.2f}.json"
    if valid(out_file):
        return out_file
    name, path, wss, n = row["trace"], ROOT / row["path"], int(row["wss"]), int(row["refs"])
    fam = row["family"]
    C = max(1, round(cap * wss))
    tmpd = Path(os.environ.get("LCS_RUN_TMP", str(Path.home() / ".cache/hap_tmp")))
    tmpd.mkdir(parents=True, exist_ok=True)
    res = {}
    with tempfile.TemporaryDirectory(dir=tmpd) as td:
        td = Path(td)
        prev = ROOT / "results/lcs_primary_count1" / corpus / "pairs" / out_file.name
        if prev.exists() and valid(prev):
            # static policies and controllers do not use the P2/P6 migration counts (DEVIATIONS.md, 2026-12-12)
            old = json.loads(prev.read_text())
            for k in ("policy", "controllers_modern6", "controllers_modern5", "controllers_controller6"):
                res[k] = old[k]
        else:
            sim(SIM, "all", path, name, fam, corpus, cap, C, wss, td / "m6", ["--modern6"])
            res["policy"] = read(td / "m6_policy.csv")
            res["controllers_modern6"] = read(td / "m6_controllers.csv")
            sim(CTRL5, "controllers", path, name, fam, corpus, cap, C, wss, td / "c5", ["--modern6"])
            res["controllers_modern5"] = read(td / "c5_controllers.csv")
            sim(SIM, "controllers", path, name, fam, corpus, cap, C, wss, td / "c6")
            res["controllers_controller6"] = read(td / "c6_controllers.csv")
        sim(SIM, "stateaware", path, name, fam, corpus, cap, C, wss, td / "sa",
            ["--state-pools", "modern6,modern5,controller6", "--beam", "4", "--cost-fracs", "0,1"])
        res["state_aware"] = read(td / "sa_stateaware.csv")
        seed = _stable_seed(20261201, name)
        ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
        ctrl.tofile(td / "zipf.bin")
        sim(SIM, "stateaware", td / "zipf.bin", name, fam, corpus, cap, C, int(ctrl.max()) + 1, td / "p3",
            ["--state-pools", "modern6,modern5", "--beam", "1", "--cost-fracs", "0"])
        res["p3_control"] = read(td / "p3_stateaware.csv")
        for r in res["p3_control"]:
            r["control"], r["control_seed"] = "support_matched_zipf_a1.1", seed
    p = subprocess.run([str(WAK), "--trace", str(path), "--label", name, "--C", str(C), "--window", str(W)],
                       capture_output=True, text=True, env=ENV)
    if p.returncode != 0:
        raise RuntimeError(f"wak {name} C={C}: {p.stderr[-300:]}")
    vals = p.stdout.strip().split(",")
    assert len(vals) == len(WAK_COLS), p.stdout
    res["wakman"] = [dict(zip(WAK_COLS, vals), cap_frac=f"{cap:.2f}")]
    for v in res.values():
        for r in v:
            r["stratum"] = row["stratum"]
            r["family_group"] = fam
    tmp = out_file.with_suffix(".tmp")
    with open(tmp, "w") as fh:
        fh.write(json.dumps(res))
        fh.flush()
        os.fsync(fh.fileno())  # a power cut on 2026-12-12 left an empty file after an unsynced rename
    tmp.replace(out_file)
    return out_file


def aggregate(corpus, pairs_dir, dst):
    tables = {}
    for f in sorted(pairs_dir.glob("*.json")):
        for k, rows in json.loads(f.read_text()).items():
            tables.setdefault(k, []).extend(rows)
    for k, rows in tables.items():
        keys = list(dict.fromkeys(k2 for r in rows for k2 in r))
        with open(dst / f"{k}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    print(f"{corpus}: aggregated {len(list(pairs_dir.glob('*.json')))} pairs -> {dst}", flush=True)


def main():
    corpus = sys.argv[1]
    dst = ROOT / "results/lcs_primary" / corpus
    pairs_dir = dst / "pairs"
    pairs_dir.mkdir(parents=True, exist_ok=True)
    if not CTRL5.exists() or os.environ.get("REBUILD"):
        build()
    manifest = list(csv.DictReader(open(ROOT / MANIFEST[corpus])))
    jobs = [(r, c) for r in manifest for c in CAPS]
    # largest working sets first so the long jobs do not end up last
    jobs.sort(key=lambda rc: -int(rc[0]["wss"]) * rc[1])
    failed = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "6"))) as ex:
        futs = {ex.submit(job, corpus, r, c, pairs_dir): (r["trace"], c) for r, c in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                f.result()
            except Exception as exc:
                failed += 1
                print(f"FAILED {futs[f]}: {exc}", flush=True)
                with open(dst / "DEVIATIONS.md", "a") as fh:
                    fh.write(f"- run failure {futs[f]}: {str(exc)[:300]}\n")
            if i % 10 == 0:
                print(f"{corpus}: {i}/{len(jobs)} pairs", flush=True)
    aggregate(corpus, pairs_dir, dst)
    print(f"{corpus}: done, {failed} failed", flush=True)


if __name__ == "__main__":
    main()
