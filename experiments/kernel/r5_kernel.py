"""R5e, R5f and R5g: anonymous memory with swap on zram, latency under load, kills during toggles.

Usage: python -m experiments.kernel.r5_kernel accept|phases|latency|kills [--smoke] [--kernel NAME]
NAME is swap-mglrufix (default; Linux 6.6.165 with the backported upstream fix) or swap (unmodified).
`kills` always runs both kernels.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import yaml

from ..common import metadata, results
from .host import vm

CONFIG = Path(__file__).resolve().parent / "configs" / "r5e.yaml"
KERNELS = {n: vm.KDIR / "build" / "out" / f"bzImage-{n}" for n in ("swap", "swap-mglrufix", "swap-618")
           if (vm.KDIR / "build" / "out" / f"bzImage-{n}").exists()}


class GuestKilled(RuntimeError):
    """The workload was killed (exit status 137). Recorded in kills.jsonl, never repeated."""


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
    if o["exit"] == 137:
        raise GuestKilled(text)
    if o["exit"] != 0:
        raise RuntimeError(f"guest exit {o['exit']}")
    return o


def run_phases(cfg, seed, cond, sched, log, bz):
    p, on = cfg["phases"], cfg["phases"]["online"]
    start = {"static_classic": "n", "static_mglru": "y", "schedule": sched[0] if sched else "y", "online": on["start"]}[cond]
    s = prologue(cfg, start, p["cgroup_mib"])
    if cond == "online":
        s += [f"wl ctl $CG {on['interval_ms']} {on['ewma']} {on['hysteresis']} {on['cooldown_ms']} /tmp/stop &", "CTLPID=$!"]
    s.append(f"in_cg wl5 phases {vm.DATA_FILE} {p['anon_mib']} {seed} {sched if cond == 'schedule' else '-'} " + " ".join(p["specs"]))
    if cond == "online":
        s += ["touch /tmp/stop", "wait $CTLPID"]
    _, text = vm.run_job("\n".join(s) + "\n", p["mem_mb"], cfg["guest"]["smp"], log_path=log, bzimage=bz)
    o = parse(text)
    last = f"p{len(p['specs']) - 1}"
    row = {"seed": seed, "condition": cond, "switches": o["switches"],
           "runtime_s": sum(x["elapsed_s"] + x["toggle_s"] for x in o["phase"])}
    for n, x in zip(p["names"], o["phase"]):
        row[f"{n}_s"] = x["elapsed_s"]
    for k in o["cnt"]["start"]:
        row[k] = o["cnt"][last][k] - o["cnt"]["start"][k] if k not in ("anon", "file") else o["cnt"][last][k]
    return row, o


def run_kill_test(cfg, seed, bz, log):
    """Zipf touches with swapping while the setting is flipped all the time. Outcome: killed or not."""
    k = cfg["kills"]
    s = prologue(cfg, "y", k["cgroup_mib"]) + [
        "trap 'grep oom_kill $CG/memory.events; echo TOGGLES_DONE $(cat /tmp/n); dmesg | grep -i \"out of memory\" || true' EXIT",
        "echo 0 > /tmp/n",
        f"(n=0; while [ ! -e /tmp/stop ]; do for v in n y; do echo $v > /sys/kernel/mm/lru_gen/enabled; n=$((n+1)); "
        f"echo $n > /tmp/n; sleep {k['toggle_every_s']}; done; done) &",
        f"in_cg wl5 phases {vm.DATA_FILE} {k['anon_mib']} {seed} - {k['spec']}", "touch /tmp/stop"]
    _, text = vm.run_job("\n".join(s) + "\n", k["mem_mb"], cfg["guest"]["smp"], log_path=log, bzimage=bz)
    f = {x.split()[0]: x.split()[1] for x in text.splitlines() if x.startswith(("oom_kill ", "TOGGLES_DONE ", "GUEST_EXIT "))}
    return {"seed": seed, "oom_kill": int(f["oom_kill"]), "toggles": int(f["TOGGLES_DONE"]),
            "exit": int(f["GUEST_EXIT"].split("=")[1])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["accept", "phases", "latency", "kills"])
    ap.add_argument("--kernel", choices=list(KERNELS), default="swap-mglrufix")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--reps", type=int, help="latency: repetitions (R11; default from the config)")
    a = ap.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text())
    bz = KERNELS[a.kernel]
    d = results.new_run_dir(("smoke/" if a.smoke else "") + {"accept": "r5e_accept", "phases": "r5e", "latency": "r5f", "kills": "r5g"}[a.what]
                            + ("_618" if a.kernel == "swap-618" else ""))
    (d / "console").mkdir()
    results.save_config(d, CONFIG)
    vm.build_initramfs()
    vm.ensure_data_image(6, cfg["data_file_bytes"], d)
    info = vm.testbed_info()
    info.update(kernel=a.kernel if a.what != "kills" else "both", bzImage_sha256=metadata.sha256_file(bz),
                kernel_build_info={n: (vm.KDIR / f"build/out/BUILD_INFO-{n}").read_text() for n in KERNELS},
                wl5_c_sha256=metadata.sha256_file(vm.GUEST / "wl5.c"))
    metadata.write(d / "metadata.json", metadata.collect(seeds=cfg["phases"]["seeds"], extra={"testbed": info}))
    print(f"results -> {d}", flush=True)
    p = cfg["phases"]
    kills = []

    def attempt(what, fn):
        try:
            return fn()
        except GuestKilled:
            kills.append(what)
            (d / "kills.json").write_text(json.dumps(kills) + "\n")
            print("KILLED", what, flush=True)

    with results.JsonlWriter(d / "runs.jsonl") as w:
        if a.what == "accept":
            ok = True
            for c in ("static_classic", "static_mglru"):
                row, o = run_phases(cfg, 999, c, None, d / "console" / f"{c}.log", bz)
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
            # First pass: only chooses the schedule. Second pass: all four conditions side by side.
            with results.JsonlWriter(d / "schedule_pass.jsonl") as w1:
                for s in seeds:
                    for c in ("static_classic", "static_mglru"):
                        rows.append(run_phases(cfg, s, c, None, d / "console" / f"pass1-{c}-{s}.log", bz)[0])
                        w1.write(rows[-1])
                        print("pass 1", rows[-1], flush=True)
            mean = lambda c, n: np.mean([r[f"{n}_s"] for r in rows if r["condition"] == c])  # noqa: E731
            sched = "".join("n" if mean("static_classic", n) <= mean("static_mglru", n) else "y" for n in p["names"])
            (d / "schedule.json").write_text(json.dumps(dict(zip(p["names"], sched))) + "\n")
            for i, s in enumerate(seeds):
                k = i % len(p["conditions"])
                for c in p["conditions"][k:] + p["conditions"][:k]:
                    r = attempt({"seed": s, "condition": c},
                                lambda: run_phases(cfg, s, c, sched, d / "console" / f"{c}-{s}.log", bz)[0])
                    if r:
                        w.write(r)
                        print(r, flush=True)
        elif a.what == "kills":
            for s in cfg["kills"]["seeds"][:1] if a.smoke else cfg["kills"]["seeds"]:
                for n, b in KERNELS.items():
                    if (n == "swap-618") != (a.kernel == "swap-618"):
                        continue
                    r = {"kernel": n, **run_kill_test(cfg, s, b, d / "console" / f"{n}-{s}.log")}
                    w.write(r)
                    print(r, flush=True)
        else:
            q = cfg["latency"]
            for rep in range(1 if a.smoke else a.reps or q["repetitions"]):
                for z in q["sizes"]:
                    for c, (start, val) in q["conditions"].items():
                        s = prologue(cfg, start, z["cgroup_mib"]) + [
                            f"in_cg wl5 lat {vm.DATA_FILE} {z['anon_mib']} {rep + 101} {q['rps']} {q['seconds']} {q['toggle_at']} {val}"]
                        _, text = vm.run_job("\n".join(s) + "\n", q["mem_mb"], cfg["guest"]["smp"],
                                             log_path=d / "console" / f"{c}-{z['cgroup_mib']}-{rep}.log", bzimage=bz)
                        o = attempt({"rep": rep, "condition": c, "cgroup_mib": z["cgroup_mib"]}, lambda: parse(text))
                        if o is None:
                            continue
                        w.write({"rep": rep, "condition": c, "cgroup_mib": z["cgroup_mib"], "toggle_s": float(o["toggle"]["took_s"]),
                                 "win": o["win"], "bins": o["bins"], "io_mib": int(o["toggle"]["io_mib"]),
                                 "counters": {k: o["cnt"]["end"][k] - o["cnt"]["start"][k] for k in o["cnt"]["start"]}})
                        print(rep, c, z["cgroup_mib"], o["toggle"], o["win"]["near"], flush=True)
    (d / "DONE").write_text("complete\n")


if __name__ == "__main__":
    main()
