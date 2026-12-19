"""R5e and R5f: kernel experiments with anonymous memory, swap on zram, and latency under load.

Usage: python -m experiments.kernel.r5_kernel accept|phases|latency [--smoke]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results
from .host import vm

CONFIG = Path(__file__).resolve().parent / "configs" / "r5e.yaml"
BZ = vm.KDIR / "build" / "out" / "bzImage-swap"


def prologue(cfg, design, cg_mib):
    return [f"echo {cfg['zram_mib']}M > /sys/block/zram0/disksize", "mkswap /dev/zram0 >/dev/null", "swapon /dev/zram0",
            "mount_data ro", f"lru_gen {design}", f"make_cgroup {cg_mib}M"]


def parse(text):
    o = {"cnt": {}, "phase": [], "win": {}, "bins": [], "toggle": None, "switches": 0, "exit": None, "kernel": None}
    for line in text.splitlines():
        f = line.strip().split()
        if "GUEST_BEGIN" in line:
            o["kernel"] = line[line.index("GUEST_BEGIN"):]
        elif line.startswith("FATAL"):
            raise RuntimeError(line)
        elif line.startswith("CNT "):
            o["cnt"].setdefault(f[1], {})[f[2]] = int(f[3])
        elif line.startswith("PHASE "):
            o["phase"].append({"spec": f[2], **{k: float(x) for k, x in (y.split("=") for y in f[3:])}})
        elif line.startswith("WIN "):
            o["win"][f[1]] = {k: float(x) for k, x in (y.split("=") for y in f[2:])}
        elif line.startswith("BIN "):
            o["bins"].append([float(y.split("=")[1]) for y in f[2:]])
        elif line.startswith("TOGGLE "):
            o["toggle"] = dict(y.split("=") for y in f[1:])
        elif line.startswith("CTL ") and " from=" in line:
            o["switches"] += 1
        elif line.startswith("GUEST_EXIT"):
            o["exit"] = int(line.split("status=")[1])
    if o["exit"] != 0:
        raise RuntimeError(f"guest exit {o['exit']}")
    return o


def run_phases(cfg, seed, cond, sched, log):
    p, on = cfg["phases"], cfg["phases"]["online"]
    start = {"static_classic": "n", "static_mglru": "y", "schedule": sched[0] if sched else "y", "online": on["start"]}[cond]
    s = prologue(cfg, start, p["cgroup_mib"])
    if cond == "online":
        s += [f"wl ctl $CG {on['interval_ms']} {on['ewma']} {on['hysteresis']} {on['cooldown_ms']} /tmp/stop &", "CTLPID=$!"]
    s.append(f"in_cg wl5 phases {vm.DATA_FILE} {p['anon_mib']} {seed} {sched if cond == 'schedule' else '-'} " + " ".join(p["specs"]))
    if cond == "online":
        s += ["touch /tmp/stop", "wait $CTLPID"]
    _, text = vm.run_job("\n".join(s) + "\n", p["mem_mb"], cfg["guest"]["smp"], log_path=log, bzimage=BZ)
    o = parse(text)
    last = f"p{len(p['specs']) - 1}"
    row = {"seed": seed, "condition": cond, "switches": o["switches"],
           "runtime_s": sum(x["elapsed_s"] + x["toggle_s"] for x in o["phase"])}
    for n, x in zip(p["names"], o["phase"]):
        row[f"{n}_s"] = x["elapsed_s"]
    for k in o["cnt"]["start"]:
        row[k] = o["cnt"][last][k] - o["cnt"]["start"][k] if k not in ("anon", "file") else o["cnt"][last][k]
    return row, o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["accept", "phases", "latency"])
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text())
    d = results.new_run_dir(("smoke/" if a.smoke else "") + {"accept": "r5e_accept", "phases": "r5e", "latency": "r5f"}[a.what])
    (d / "console").mkdir()
    results.save_config(d, CONFIG)
    vm.build_initramfs()
    vm.ensure_data_image(6, cfg["data_file_bytes"], d)
    info = vm.testbed_info()
    info.update(bzImage_sha256=metadata.sha256_file(BZ), kernel_build_info=(vm.KDIR / "build/out/BUILD_INFO-swap").read_text(),
                wl5_c_sha256=metadata.sha256_file(vm.GUEST / "wl5.c"))
    metadata.write(d / "metadata.json", metadata.collect(seeds=cfg["phases"]["seeds"], extra={"testbed": info}))
    print(f"results -> {d}", flush=True)
    p = cfg["phases"]
    with results.JsonlWriter(d / "runs.jsonl") as w:
        if a.what == "accept":
            ok = True
            for c in ("static_classic", "static_mglru"):
                row, o = run_phases(cfg, 999, c, None, d / "console" / f"{c}.log")
                w.write(row)
                for k in ("workingset_refault_anon", "workingset_refault_file", "pgscan", "pgsteal", "pswpin", "pswpout"):
                    ok &= row[k] > 0
                    print("PASS" if row[k] > 0 else "FAIL", c, k, row[k])
                print(c, {k: v for k, v in row.items() if k.endswith("_s")}, o["kernel"])
            (d / "checks.json").write_text(json.dumps({"passed": bool(ok)}) + "\n")
            if not ok:
                raise SystemExit(1)
        elif a.what == "phases":
            seeds = p["seeds"][:1] if a.smoke else p["seeds"]
            rows = []
            for s in seeds:
                for c in ("static_classic", "static_mglru"):
                    rows.append(run_phases(cfg, s, c, None, d / "console" / f"{c}-{s}.log")[0])
                    w.write(rows[-1])
                    print(rows[-1], flush=True)
            mean = lambda c, n: np.mean([r[f"{n}_s"] for r in rows if r["condition"] == c])  # noqa: E731
            sched = "".join("n" if mean("static_classic", n) <= mean("static_mglru", n) else "y" for n in p["names"])
            (d / "schedule.json").write_text(json.dumps(dict(zip(p["names"], sched))) + "\n")
            for s in seeds:
                for c in ("schedule", "online"):
                    w.write(run_phases(cfg, s, c, sched, d / "console" / f"{c}-{s}.log")[0])
        else:
            q = cfg["latency"]
            for rep in range(1 if a.smoke else q["repetitions"]):
                for z in q["sizes"]:
                    for c, (start, val) in q["conditions"].items():
                        s = prologue(cfg, start, z["cgroup_mib"]) + [
                            f"in_cg wl5 lat {vm.DATA_FILE} {z['anon_mib']} {rep + 101} {q['rps']} {q['seconds']} {q['toggle_at']} {val}"]
                        _, text = vm.run_job("\n".join(s) + "\n", q["mem_mb"], cfg["guest"]["smp"],
                                             log_path=d / "console" / f"{c}-{z['cgroup_mib']}-{rep}.log", bzimage=BZ)
                        o = parse(text)
                        w.write({"rep": rep, "condition": c, "cgroup_mib": z["cgroup_mib"], "toggle_s": float(o["toggle"]["took_s"]),
                                 "win": o["win"], "bins": o["bins"], "io_mib": int(o["toggle"]["io_mib"]),
                                 "counters": {k: o["cnt"]["end"][k] - o["cnt"]["start"][k] for k in o["cnt"]["start"]}})
                        print(rep, c, z["cgroup_mib"], o["toggle"], o["win"]["near"], flush=True)
    (d / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
