"""K1 acceptance: the testbed must produce refaults and reclaim in every condition.

Runs the K3 phased workload once (seed 1) under static classic LRU and static MGLRU and checks that
the workload cgroup's workingset_refault_file, pgscan and pgsteal all increase in both. Also checks
that the guest runs the intended kernel with MGLRU built in. Exits 1 if any check fails.

Usage: python -m experiments.kernel.k1_acceptance [--smoke]
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

from ..common import metadata, results
from . import jobs
from .host import vm

CONFIG = Path(__file__).resolve().parent / "configs" / "k3.yaml"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(CONFIG.read_text())
    run_dir = results.new_run_dir("smoke/k1" if args.smoke else "k1")
    results.save_config(run_dir, CONFIG)
    vm.build_initramfs()
    vm.ensure_data_image(6, cfg["data_file_bytes"], run_dir)
    metadata.write(run_dir / "metadata.json", metadata.collect(seeds=[1], extra={"testbed": vm.testbed_info()}))

    checks = []
    build_info = vm.BUILD_INFO.read_text()
    checks.append(("kernel config has CONFIG_LRU_GEN=y", "CONFIG_LRU_GEN=y" in build_info))
    rows = []
    for cond in ("static_classic", "static_mglru"):
        script = jobs.phased_script(cfg, 1, cond)
        parsed, _ = vm.run_job(script, cfg["guest"]["mem_mb"], cfg["guest"]["smp"],
                               log_path=run_dir / f"{cond}.console.log")
        ok_exit = parsed["guest_exit"] == 0
        checks.append((f"{cond}: guest job exit 0", ok_exit))
        if not ok_exit:
            continue
        checks.append((f"{cond}: guest kernel 6.6.165", "kernel=6.6.165" in (parsed["guest_begin"] or "")))
        m = jobs.summarize_phased(parsed, cfg, cond)
        m["seed"] = 1
        rows.append(m)
        want = "0x0000" if cond == "static_classic" else "0x0007"
        checks.append((f"{cond}: lru_gen/enabled = {want} during run",
                       m["lru_gen_at_start"] == int(want, 16) and m["lru_gen_at_end"] == int(want, 16)))
        for k in ("refaults", "pgscan", "pgsteal"):
            checks.append((f"{cond}: cgroup {k} increased ({m[k]})", m[k] > 0))
    results.write_csv(run_dir / "runs.csv", rows)
    passed = all(ok for _, ok in checks)
    (run_dir / "checks.json").write_text(json.dumps(
        {"passed": passed, "checks": [{"check": c, "ok": ok} for c, ok in checks]}, indent=2) + "\n")
    for c, ok in checks:
        print(("PASS " if ok else "FAIL ") + c)
    print(f"K1 acceptance: {'PASSED' if passed else 'FAILED'} -> {run_dir}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
