#!/usr/bin/env python3
"""Sensitivity reruns of the older studies with the libCacheSim-conformant S3-FIFO (HAP_S3FIFO=lcs).
Usage: run_case_lcs.py controllers6m | planted. The other case-study runs use the original scripts with
HAP_S3FIFO=lcs in the environment (reproduction/lcs_primary/queue_sensitivity.sh)."""
import csv, importlib.util, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
os.environ["HAP_S3FIFO"] = "lcs"
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reproduction/pathA_study"))
OUT = ROOT / "results/lcs_primary/case_study"


def one(job):
    label, fam, src, path, cf, C, np_sz = job
    with tempfile.TemporaryDirectory(dir=Path.home() / ".cache/hap_tmp") as td:
        p = subprocess.run([str(ROOT / "src/pathA_sim"), "--mode", "controllers", "--modern6", "--trace", str(path), "--label", label,
                            "--family", fam, "--source", src, "--cap-frac", cf, "--C", str(C), "--np", str(np_sz),
                            "--window", "50000", "--out-prefix", td + "/o"], capture_output=True, text=True)
        if p.returncode: raise RuntimeError(p.stderr[-200:])
        return list(csv.DictReader(open(td + "/o_controllers.csv")))


def controllers6m():
    from run_study import discover, trace_info, write_csv
    jobs = []
    for label, fam, src, path in discover():
        i = trace_info(path)
        jobs += [(label, fam, src, path, cf, C, i["np"]) for cf, C in i["caps"]]
    with ProcessPoolExecutor(8) as ex:
        rows = [r for x in ex.map(one, jobs) for r in x]
    rows.sort(key=lambda r: (r["trace"], float(r["cap_frac"]), r["controller"]))
    write_csv(OUT / "controllers_modern6.csv", rows)
    print("wrote", len(rows))


def planted():
    for v, f in (("v2", "planted_control_v2.py"), ("v1", "planted_control.py")):
        out = ROOT / f"results/lcs_primary/planted_{v}"
        if list(out.glob("*summary.json")): continue
        spec = importlib.util.spec_from_file_location(Path(f).stem, ROOT / "reproduction/pathA_study" / f)
        m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
        m.OUT = out; out.mkdir(parents=True, exist_ok=True); argv, sys.argv = sys.argv, sys.argv[:1]
        m.main(); sys.argv = argv
        print("planted", v, "done", flush=True)


if __name__ == "__main__":
    (Path.home() / ".cache/hap_tmp").mkdir(parents=True, exist_ok=True)
    {"controllers6m": controllers6m, "planted": planted}[sys.argv[1]]()
