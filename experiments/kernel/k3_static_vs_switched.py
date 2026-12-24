"""K3: phased workload under static classic LRU, static MGLRU, an oracle schedule and an online switcher.

Order: all static runs first; the oracle schedule is then fixed from them (per phase, the design
with the lower mean phase runtime) and written to oracle.json before any oracle run; then oracle and
online runs. Decision (plan, same rule as R3): is the online switcher better than the best static
design, with a 95% bootstrap CI of the paired runtime difference that excludes zero?

Usage: python -m experiments.kernel.k3_static_vs_switched [--smoke] [--seeds ...]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from . import jobs
from .host import vm

CONFIG = Path(__file__).resolve().parent / "configs" / "k3.yaml"
METRICS = ("runtime_s", "refaults", "majfaults")


def run(cfg, seed, cond, run_dir, w, oracle=None):
    script = jobs.phased_script(cfg, seed, cond, oracle)
    parsed, _ = vm.run_job(script, cfg["guest"]["mem_mb"], cfg["guest"]["smp"],
                           log_path=run_dir / "console" / f"{cond}-seed{seed}.log")
    if parsed["guest_exit"] != 0:
        raise RuntimeError(f"{cond} seed {seed}: guest exit {parsed['guest_exit']}")
    m = jobs.summarize_phased(parsed, cfg, cond)
    m["seed"] = seed
    w.write(m)
    print(f"{cond} seed {seed}: runtime {m['runtime_s']:.2f} s refaults {m['refaults']} "
          f"majfaults {m['majfaults']} switches {m['online_switches']}", flush=True)
    if parsed["ctl"]:
        with open(run_dir / f"ctl-seed{seed}.jsonl", "w") as f:
            for c in parsed["ctl"]:
                f.write(json.dumps(c) + "\n")
    return m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--kernel", choices=["swap-mglrufix", "swap-618"], help="kernel with the upstream fix (R6k); default: unmodified")
    ap.add_argument("--tag", default="", help="suffix of the result directory")
    args = ap.parse_args(argv)
    if args.kernel:
        vm.BZIMAGE = vm.KDIR / "build/out" / f"bzImage-{args.kernel}"
        vm.BUILD_INFO = vm.KDIR / "build/out" / f"BUILD_INFO-{args.kernel}"
    cfg = yaml.safe_load(CONFIG.read_text())
    seeds = args.seeds or cfg["seeds"]
    run_dir = results.new_run_dir(("smoke/" if args.smoke else "") + ({None: "k3", "swap-mglrufix": "k3_fix", "swap-618": "k3_618"}[args.kernel] + args.tag))
    (run_dir / "console").mkdir()
    results.save_config(run_dir, CONFIG)
    vm.build_initramfs()
    vm.ensure_data_image(6, cfg["data_file_bytes"], run_dir)
    metadata.write(run_dir / "metadata.json", metadata.collect(
        seeds=seeds, extra={"testbed": vm.testbed_info()}))
    print(f"results -> {run_dir}", flush=True)
    names = [p["name"] for p in cfg["phases"]]

    rows = []
    with results.JsonlWriter(run_dir / "runs.jsonl") as w:
        for seed in seeds:
            for cond in ("static_classic", "static_mglru"):
                rows.append(run(cfg, seed, cond, run_dir, w))
        oracle = {}
        for n in names:
            c = np.mean([r[f"{n}_elapsed_s"] for r in rows if r["condition"] == "static_classic"])
            g = np.mean([r[f"{n}_elapsed_s"] for r in rows if r["condition"] == "static_mglru"])
            oracle[n] = "classic" if c < g else "mglru"
        (run_dir / "oracle.json").write_text(json.dumps(oracle, indent=2) + "\n")
        print(f"oracle schedule: {oracle}", flush=True)
        for seed in seeds:
            rows.append(run(cfg, seed, "oracle", run_dir, w, oracle))
            rows.append(run(cfg, seed, "online", run_dir, w))

    def vals(cond, metric):
        return [next(r[metric] for r in rows if r["condition"] == cond and r["seed"] == s) for s in seeds]

    analysis = {"oracle": oracle, "conditions": {}, "decision": {}}
    for cond in ("static_classic", "static_mglru", "oracle", "online"):
        analysis["conditions"][cond] = {m: stats.bootstrap_mean_ci(vals(cond, m), cfg["bootstrap_seed"])
                                        for m in METRICS}
        analysis["conditions"][cond]["phase_elapsed_mean_s"] = {
            n: float(np.mean(vals(cond, f"{n}_elapsed_s"))) for n in names}
    best = min(("static_classic", "static_mglru"), key=lambda c: np.mean(vals(c, "runtime_s")))
    analysis["best_static"] = best
    for cand in ("online", "oracle"):
        analysis["decision"][f"{cand}_minus_best_static"] = {
            m: stats.paired_bootstrap_ci(vals(cand, m), vals(best, m), cfg["bootstrap_seed"])
            for m in METRICS}
    ci = analysis["decision"]["online_minus_best_static"]["runtime_s"]
    analysis["decision"]["online_better_than_best_static"] = ci["ci_high"] < 0
    (run_dir / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n")
    results.write_csv(run_dir / "runs.csv", rows)
    (run_dir / "DONE").write_text("complete\n")
    print(json.dumps({"best_static": best, "online_minus_best_static_runtime": ci,
                      "online_better": analysis["decision"]["online_better_than_best_static"]}, indent=1))


if __name__ == "__main__":
    main()
