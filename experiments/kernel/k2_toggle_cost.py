"""K2: cost of writing /sys/kernel/mm/lru_gen/enabled, as resident page cache grows.

One fresh guest per (size, condition, repetition); see configs/k2.yaml.
Usage: python -m experiments.kernel.k2_toggle_cost [--smoke] [--reps N] [--sizes ...]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results, stats
from .host import vm

CONFIG = Path(__file__).resolve().parent / "configs" / "k2.yaml"
GIB = 1 << 30


def script(size_bytes, cond):
    lines = ["mount_data ro", f"lru_gen {cond['start']}", "snap s0",
             f"wl seq {vm.DATA_FILE} 0 {size_bytes} 1", "snap filled"]
    if cond["toggle"]:
        lines.append(f"lru_gen {cond['toggle']}")
    lines += ["snap toggled", f"wl seq {vm.DATA_FILE} 0 {size_bytes} 1", "snap reread"]
    return "\n".join(lines) + "\n"


def one(cfg, size_gib, cond, rep, run_dir):
    size = int(size_gib * GIB)
    tag = f"{cond['name']}-{size_gib}GiB-rep{rep}"
    parsed, _ = vm.run_job(script(size, cond), cfg["guest"]["mem_mb"], cfg["guest"]["smp"],
                           log_path=run_dir / "console" / f"{tag}.log")
    if parsed["guest_exit"] != 0:
        raise RuntimeError(f"{tag}: guest exit {parsed['guest_exit']}")
    s = parsed["snap"]
    seqs = [r for r in parsed["res"] if r["mode"] == "seq"]
    tog = [r for r in parsed["res"] if r["mode"] == "toggle"]
    # tog[0] is the start-design write on an empty cache; tog[1] (if any) is the measured toggle.
    cached = (s["filled"]["meminfo.Cached_kB"] - s["s0"]["meminfo.Cached_kB"]) * 1024
    row = {"condition": cond["name"], "size_gib": size_gib, "rep": rep,
           "resident_added_bytes": cached, "resident_fraction": cached / size,
           "start_toggle_s": float(tog[0]["elapsed_s"]),
           "toggle_s": float(tog[1]["elapsed_s"]) if len(tog) > 1 else None,
           "lru_gen_before": s["filled"]["lru_gen.enabled"],
           "lru_gen_after": s["toggled"]["lru_gen.enabled"],
           "fill_s": float(seqs[0]["elapsed_s"]), "reread_s": float(seqs[1]["elapsed_s"]),
           "reread_refaults": s["reread"]["vmstat.workingset_refault_file"]
                              - s["toggled"]["vmstat.workingset_refault_file"],
           "reread_pgpgin_kb": s["reread"]["vmstat.pgpgin"] - s["toggled"]["vmstat.pgpgin"],
           "toggle_pgscan": (s["toggled"]["vmstat.pgscan_kswapd"] + s["toggled"]["vmstat.pgscan_direct"])
                            - (s["filled"]["vmstat.pgscan_kswapd"] + s["filled"]["vmstat.pgscan_direct"]),
           "nr_file_pages_filled": s["filled"]["vmstat.nr_file_pages"]}
    row["resident_ok"] = row["resident_fraction"] >= cfg["min_resident_fraction"]
    return row


def analyse(rows, cfg):
    seed = cfg["bootstrap_seed"]
    out = []
    for size in cfg["page_cache_gib"]:
        by = {c["name"]: [r for r in rows if r["size_gib"] == size and r["condition"] == c["name"]]
              for c in cfg["conditions"]}
        for c in cfg["conditions"]:
            rs = by[c["name"]]
            if not rs:
                continue
            entry = {"size_gib": size, "condition": c["name"], "n": len(rs),
                     "all_resident_ok": all(r["resident_ok"] for r in rs),
                     "reread_s": stats.bootstrap_mean_ci([r["reread_s"] for r in rs], seed),
                     "reread_refaults_mean": float(np.mean([r["reread_refaults"] for r in rs]))}
            if c["toggle"]:
                entry["toggle_s"] = stats.bootstrap_mean_ci([r["toggle_s"] for r in rs], seed)
                entry["toggle_s_median"] = float(np.median([r["toggle_s"] for r in rs]))
                ctrl = by["control_mglru" if c["start"] == "y" else "control_classic"]
                if ctrl:
                    entry["reread_excess_vs_control_s"] = stats.unpaired_bootstrap_ci(
                        [r["reread_s"] for r in rs], [r["reread_s"] for r in ctrl], seed)
                    entry["reread_refaults_excess_mean"] = float(
                        np.mean([r["reread_refaults"] for r in rs]) - np.mean([r["reread_refaults"] for r in ctrl]))
            out.append(entry)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--reps", type=int)
    ap.add_argument("--sizes", type=float, nargs="*")
    ap.add_argument("--kernel", choices=["swap-mglrufix", "swap-618"], help="kernel with the upstream fix (R6k); default: unmodified")
    ap.add_argument("--mem", type=int, help="guest memory in MiB (R11 small guest)")
    ap.add_argument("--smp", type=int)
    ap.add_argument("--tag", default="", help="suffix of the result directory")
    args = ap.parse_args(argv)
    if args.kernel:
        vm.BZIMAGE = vm.KDIR / "build/out" / f"bzImage-{args.kernel}"
        vm.BUILD_INFO = vm.KDIR / "build/out" / f"BUILD_INFO-{args.kernel}"
    cfg = yaml.safe_load(CONFIG.read_text())
    cfg["guest"] = {"mem_mb": args.mem or cfg["guest"]["mem_mb"], "smp": args.smp or cfg["guest"]["smp"]}
    reps = args.reps or cfg["repetitions"]
    sizes = args.sizes or cfg["page_cache_gib"]
    cfg["page_cache_gib"] = sizes
    run_dir = results.new_run_dir(("smoke/" if args.smoke else "") + ({None: "k2", "swap-mglrufix": "k2_fix", "swap-618": "k2_618"}[args.kernel] + args.tag))
    (run_dir / "console").mkdir()
    results.save_config(run_dir, CONFIG)
    vm.build_initramfs()
    vm.ensure_data_image(6, cfg["data_file_bytes"], run_dir)
    metadata.write(run_dir / "metadata.json", metadata.collect(
        extra={"testbed": vm.testbed_info(), "reps": reps, "sizes": sizes, "guest": cfg["guest"]}))
    print(f"results -> {run_dir}", flush=True)
    rows = []
    with results.JsonlWriter(run_dir / "runs.jsonl") as w:
        # Interleave conditions and sizes within each repetition so drift affects all equally.
        for rep in range(reps):
            for size in sizes:
                for cond in cfg["conditions"]:
                    row = one(cfg, size, cond, rep, run_dir)
                    w.write(row)
                    rows.append(row)
            print(f"rep {rep} done", flush=True)
    a = analyse(rows, cfg)
    (run_dir / "analysis.json").write_text(json.dumps(a, indent=2) + "\n")
    results.write_csv(run_dir / "runs.csv", rows)
    (run_dir / "DONE").write_text("complete\n")
    for e in a:
        t = e.get("toggle_s")
        print(f"{e['size_gib']:>5} GiB {e['condition']:<17} resident_ok={e['all_resident_ok']} "
              f"toggle={t['mean']*1e3:.2f} ms " if t else
              f"{e['size_gib']:>5} GiB {e['condition']:<17} resident_ok={e['all_resident_ok']} ",
              f"reread={e['reread_s']['mean']:.3f} s refaults={e['reread_refaults_mean']:.0f}")


if __name__ == "__main__":
    main()
