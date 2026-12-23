#!/usr/bin/env python3
"""F1 frozen clean rerun (PLAN_FROZEN_RUN.md): every HAP simulation step on the modern5 pool only,
recomputed from scratch with one fresh build, for the combined paper.

Usage: run_frozen.py meta | CORPUS (holdout | independent | independent2) | followups
Output: results/frozen/<CORPUS>/pairs/*.json, aggregated CSVs in results/frozen/<CORPUS>/,
results/frozen/{c1,c1_broaden,c3}/, results/frozen/RUN_METADATA.json.
Env: WORKERS (default 8), LCS_RUN_TMP (default ~/.cache/hap_tmp). Resumable.

Per (trace, capacity), compared with reproduction/lcs_primary/run_corpus_lcs.py:
  1. --mode all --modern6 on the modern5 build -> static policies + 17 controllers, modern5 candidates
  2. --mode stateaware modern5, beam 4, beta 0 and 1 -> P1, P2, P6
  3. P3 support-matched Zipf control, stateaware modern5, beam 1, beta 0
  4. WAKMan rule (wak_audit)
Not run: modern6 (CAR), controller6 (LFU-A, MRU), all21. No earlier result is reused.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import importlib.util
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

SRC = ROOT / "src/pathA_sim.cpp"
BUILD = ROOT / ".work/frozen"
SIM5 = BUILD / "pathA_sim_m5"
WAK = BUILD / "wak_audit"
WAK_SRC = ROOT / "reproduction/c1_published_switching/wak_audit.cpp"
OUTROOT = ROOT / "results/frozen"
WAK_COLS = ["trace", "C", "window", "nwin", "mr_lru", "mr_s3fifo", "mr_wak_live", "mr_wak_replay",
            "wak_switches", "wak_windows_s3fifo", "mr_wakwarm_live", "mr_wakwarm_replay",
            "wakwarm_switches", "p1_gain", "p6_gain", "p6_gain_raw", "p6_switches"]
M6_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"};'
M5_LINE = 'static const vector<string> m6 = {"LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"};  // frozen build: modern5'
MANIFEST = {"holdout": "results/holdout/manifest.csv", "independent": "results/independent/manifest.csv",
            "independent2": "results/independent2/manifest.csv"}
W = 50000
CAPS = (0.01, 0.05, 0.10)
ENV = dict(os.environ, HAP_S3FIFO="lcs")
KEYS = {"policy", "controllers_modern5", "state_aware", "p3_control", "wakman"}
HASHED = ["PLAN_FROZEN_RUN.md", "src/pathA_sim.cpp", "src/ghost_migration_study.cpp",
          "reproduction/c1_published_switching/wak_audit.cpp", "reproduction/c1_broaden/wak_broaden.cpp",
          "reproduction/c1_published_switching/run_c1.py", "reproduction/c1_broaden/run_broaden.py",
          "reproduction/c3_ghost_migration/run_c3.py", "reproduction/pathA_study/run_noise_floor.py",
          "reproduction/frozen/run_frozen.py", "reproduction/frozen/run_frozen_all.sh", *MANIFEST.values()]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def meta():
    """Written once before the first job; later starts are appended as resumes."""
    OUTROOT.mkdir(parents=True, exist_ok=True)
    f = OUTROOT / "RUN_METADATA.json"
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    if f.exists():
        m = json.loads(f.read_text())
        changed = [k for k, v in m["sha256"].items() if (ROOT / k).exists() and sha(ROOT / k) != v]
        m.setdefault("resumes", []).append({"time": now, "changed_files": changed})
        f.write_text(json.dumps(m, indent=1))
        if changed:
            print(f"WARNING: files changed since the first start: {changed}", flush=True)
        return
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    m = {"block": "F1 frozen clean rerun", "plan": "PLAN_FROZEN_RUN.md", "started": now,
         "git_head": git("rev-parse", "HEAD"), "git_status_porcelain": git("status", "--porcelain").splitlines(),
         "sha256": {k: sha(ROOT / k) for k in HASHED}, "pool": "modern5", "s3fifo": "lcs",
         "window": W, "caps": CAPS, "workers": int(os.environ.get("WORKERS", "8")),
         "compiler": subprocess.run(["g++", "--version"], capture_output=True, text=True).stdout.splitlines()[0]}
    f.write_text(json.dumps(m, indent=1))
    print(f"metadata written: {f}", flush=True)


def build():
    src = SRC.read_text()
    assert src.count(M6_LINE) == 1, "controller candidate line not found"
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "pathA_sim_m5.cpp").write_text(src.replace(M6_LINE, M5_LINE))
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(SIM5), str(BUILD / "pathA_sim_m5.cpp")], check=True)
    subprocess.run(["g++", "-O2", "-std=c++17", "-o", str(WAK), str(WAK_SRC)], check=True)


def read(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or any(k is None or v is None for r in rows for k, v in r.items()):
        raise RuntimeError(f"incomplete simulator output: {path}")
    return rows


def sim(mode, trace, label, family, source, cap, C, np_sz, pref, extra=()):
    cmd = [str(SIM5), "--mode", mode, "--s3fifo", "lcs", "--mig-count-init", "0", "--trace", str(trace),
           "--label", label, "--family", family, "--source", source, "--cap-frac", f"{cap:.2f}", "--C", str(C),
           "--np", str(np_sz), "--window", str(W), "--out-prefix", str(pref), *extra]
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
    if p.returncode != 0:
        raise RuntimeError(f"{label} {mode} C={C}: {p.stderr.strip()[-300:]}")


def valid(f):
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
        sim("all", path, name, fam, corpus, cap, C, wss, td / "m5", ["--modern6"])
        res["policy"] = read(td / "m5_policy.csv")
        res["controllers_modern5"] = read(td / "m5_controllers.csv")
        sim("stateaware", path, name, fam, corpus, cap, C, wss, td / "sa",
            ["--state-pools", "modern5", "--beam", "4", "--cost-fracs", "0,1"])
        res["state_aware"] = read(td / "sa_stateaware.csv")
        seed = _stable_seed(20261201, name)
        ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
        ctrl.tofile(td / "zipf.bin")
        sim("stateaware", td / "zipf.bin", name, fam, corpus, cap, C, int(ctrl.max()) + 1, td / "p3",
            ["--state-pools", "modern5", "--beam", "1", "--cost-fracs", "0"])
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
        os.fsync(fh.fileno())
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


def run_corpus(corpus):
    dst = OUTROOT / corpus
    pairs_dir = dst / "pairs"
    pairs_dir.mkdir(parents=True, exist_ok=True)
    if not SIM5.exists() or not WAK.exists():
        build()
    manifest = list(csv.DictReader(open(ROOT / MANIFEST[corpus])))
    bad = [r["trace"] for r in manifest
           if not (ROOT / r["path"]).exists() or sha(ROOT / r["path"]) != r["sha256"]]
    if bad:  # traces must be byte-identical to the earlier runs (manifest SHA-256)
        with open(OUTROOT / "DEVIATIONS.md", "a") as fh:
            fh.write(f"- {dt.date.today()} {corpus} not run: {len(bad)} trace files missing or changed\n")
        print(f"{corpus}: NOT RUN, {len(bad)} trace files missing or changed", flush=True)
        return
    jobs = [(r, c) for r in manifest for c in CAPS]
    jobs.sort(key=lambda rc: -int(rc[0]["wss"]) * rc[1])
    failed = []
    for attempt in (1, 2):  # a failed pair is rerun once with the same inputs (plan, Deviations)
        todo = [(r, c) for r, c in jobs if not valid(pairs_dir / f"{r['trace']}__{c:.2f}.json")]
        if not todo:
            break
        failed = []
        with ProcessPoolExecutor(max_workers=int(os.environ.get("WORKERS", "8"))) as ex:
            futs = {ex.submit(job, corpus, r, c, pairs_dir): (r["trace"], c) for r, c in todo}
            for i, f in enumerate(as_completed(futs), 1):
                try:
                    f.result()
                except Exception as exc:
                    failed.append(futs[f])
                    print(f"FAILED (attempt {attempt}) {futs[f]}: {exc}", flush=True)
                    with open(OUTROOT / "DEVIATIONS.md", "a") as fh:
                        fh.write(f"- {dt.date.today()} {corpus} attempt {attempt} failure {futs[f]}: {str(exc)[:300]}\n")
                if i % 10 == 0:
                    print(f"{corpus}: {i}/{len(todo)} pairs (attempt {attempt})", flush=True)
    aggregate(corpus, pairs_dir, dst)
    (dst / "DONE").write_text(f"{dt.datetime.now().isoformat()} missing={failed}\n")
    print(f"{corpus}: done, {len(failed)} missing", flush=True)


def load(path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = m
    spec.loader.exec_module(m)
    return m


def repair(path, cols):
    """Drop rows torn by a power cut before a resume (as in reproduction/lcs_primary/run_followups_lcs.py)."""
    if not path.exists():
        return
    with open(path, newline="", errors="replace") as fh:
        rows = [r for r in csv.DictReader(fh) if None not in r and all(v not in (None, "") for v in r.values())]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def followups():
    os.environ["HAP_S3FIFO"] = "lcs"
    workers = int(os.environ.get("WORKERS", "8"))
    cxx = ["g++", "-O2", "-std=c++17", "-o"]
    for b in ("reproduction/c1_published_switching/wak_audit", "reproduction/c1_broaden/wak_broaden",
              "src/ghost_migration_study"):
        subprocess.run(cxx + [str(ROOT / b), str(ROOT / (b + ".cpp"))], check=True)
    c1 = load(ROOT / "reproduction/c1_published_switching/run_c1.py")
    c1.OUT = OUTROOT / "c1"
    c1.OUT.mkdir(parents=True, exist_ok=True)
    for name, w, light in (("pairs.csv", 50000, False), ("pairs_w10000.csv", 10000, True),
                           ("pairs_w250000.csv", 250000, True)):
        repair(c1.OUT / name, c1.COLS + ["cap_frac", "stratum"])
        c1.run(name, w, light, workers)
    br = load(ROOT / "reproduction/c1_broaden/run_broaden.py")
    br.OUT = OUTROOT / "c1_broaden"
    br.OUT.mkdir(parents=True, exist_ok=True)
    for pool, w in br.CONFIGS:
        repair(br.OUT / f"pairs_{pool}_w{w}.csv", br.cols(pool) + ["cap_frac", "stratum"])
        br.run(pool, w, workers)
    subprocess.run([sys.executable, str(ROOT / "reproduction/c3_ghost_migration/run_c3.py"), "modern5", str(workers)],
                   check=True, env=dict(os.environ, C3_OUT="results/frozen/c3"))
    (OUTROOT / "FOLLOWUPS_DONE").write_text(dt.datetime.now().isoformat() + "\n")
    print("followups: done", flush=True)


if __name__ == "__main__":
    arg = sys.argv[1]
    if arg == "meta":
        meta()
    elif arg == "followups":
        followups()
    else:
        run_corpus(arg)
