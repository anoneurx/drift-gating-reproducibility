"""R15: toggle time and request latency on the physical machine (docs/PLAN_R15.md).

Needs root for the MGLRU setting, the cgroup and zram. Standard library only.
Usage: sudo python3 experiments/kernel/laptop.py        (start it again to continue after an interruption)
On exit it restores the MGLRU setting and removes the cgroup and the zram device.
"""
import hashlib
import json
import os
import platform
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(os.environ.get("R15_OUT", ROOT / "results" / "r15"))
DATA = HERE / "images" / "laptop-data.bin"
DATA_BYTES = int(os.environ.get("R15_DATA_BYTES", 4831838208))
BIN = HERE / "build" / "out" / "laptop"
LRU = Path("/sys/kernel/mm/lru_gen/enabled")
CG = Path("/sys/fs/cgroup/wl")
GIB, MIB = 1 << 30, 1 << 20
SIZES = [0.25, 0.5, 1, 2, 4]
LIMITS = [(512, 640), (2048, 2560)]
CONDITIONS = {"mglru_to_classic": ("y", "n"), "classic_to_mglru": ("n", "y"),
              "control_mglru": ("y", None), "control_classic": ("n", None)}
UID, GID = int(os.environ.get("SUDO_UID", os.getuid())), int(os.environ.get("SUDO_GID", os.getgid()))
VMSTAT = ("nr_inactive_anon", "nr_active_anon", "nr_inactive_file", "nr_active_file", "nr_file_pages",
          "workingset_refault_file", "pgpgin")


def own(p):
    os.chown(p, UID, GID)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def append(name, row):
    p = OUT / name
    with open(p, "a") as f:
        f.write(json.dumps(row) + "\n")
        f.flush()
        os.fsync(f.fileno())
    own(p)


def rows(name):
    p = OUT / name
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def lru_on():
    return int(LRU.read_text().strip(), 0) != 0


def fields(path, keys=None):
    d = dict(x.split()[:2] for x in Path(path).read_text().splitlines())
    return {k: int(d[k]) for k in keys or d}


def cached():
    return next(int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("Cached:")) * 1024


def busy():
    """Seconds of processor time used by the whole machine."""
    v = [int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:]]
    return (sum(v[:8]) - v[3] - v[4]) / os.sysconf("SC_CLK_TCK")


def children():
    t = os.times()
    return t.children_user + t.children_system


def on_mains():
    p = [x for x in Path("/sys/class/power_supply").glob("*/online") if (x.parent / "type").read_text().strip() == "Mains"]
    return not p or any(x.read_text().strip() == "1" for x in p)


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, capture_output=True, text=True, **kw).stdout


def fresh(start):
    while not on_mains():
        print("On battery. Plug the laptop in; waiting.", flush=True)
        time.sleep(20)
    os.sync()
    Path("/proc/sys/vm/drop_caches").write_text("1\n")
    LRU.write_text(start)


def res(text):
    return [dict(y.split("=", 1) for y in x.split()[1:]) for x in text.splitlines() if x.startswith("RES ")]


def toggle_run(size, cond, rep):
    start, to = CONDITIONS[cond]
    n = int(size * GIB)
    fresh(start)
    b0, c0, w0 = busy(), children(), time.time()
    m0 = cached()
    fill = res(run(BIN / "wl", "seq", DATA, 0, n, 1))[0]
    filled, m1 = fields("/proc/vmstat", VMSTAT), cached()
    t = res(run(BIN / "wl", "toggle", to))[0] if to else None
    after = fields("/proc/vmstat", VMSTAT)
    if to and lru_on() != (to == "y"):
        raise RuntimeError("the MGLRU setting did not change")
    again = res(run(BIN / "wl", "seq", DATA, 0, n, 1))[0]
    end = fields("/proc/vmstat", VMSTAT)
    return {"condition": cond, "size_gib": size, "rep": rep, "resident_fraction": (m1 - m0) / n,
            "resident_ok": (m1 - m0) / n >= 0.95, "toggle_s": float(t["elapsed_s"]) if t else None,
            "lru_pages": sum(filled[k] for k in VMSTAT[:4]), "filled": filled,
            "fill_s": float(fill["elapsed_s"]), "reread_s": float(again["elapsed_s"]),
            "reread_refaults": end["workingset_refault_file"] - after["workingset_refault_file"],
            "reread_pgpgin_kb": end["pgpgin"] - after["pgpgin"],
            "wall_s": time.time() - w0, "other_cpu_s": busy() - b0 - (children() - c0), "at": w0}


def remove_cgroup():
    for _ in range(50):
        try:
            if CG.exists():
                CG.rmdir()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("cannot remove the test cgroup")


def latency_run(limit, anon, cond, rep, seconds=20, at=10):
    start, to = CONDITIONS[cond]
    remove_cgroup()
    fresh(start)
    CG.mkdir()
    (CG / "memory.max").write_text(f"{limit}M")
    b0, c0, w0 = busy(), children(), time.time()
    p = subprocess.run(["sh", "-c", f'echo $$ > {CG}/cgroup.procs; exec "$@"', "sh", str(BIN / "wl5"), "lat", str(DATA), str(anon),
                        str(rep + 101), "2000", str(seconds), str(at), to or "-"], capture_output=True, text=True)
    text = p.stdout
    log = OUT / "console" / f"{cond}-{limit}-{rep}.log"
    log.write_text(text + p.stderr)
    own(log)
    events = fields(CG / "memory.events")
    base = {"condition": cond, "cgroup_mib": limit, "rep": rep, "events": events, "at": w0, "wall_s": time.time() - w0,
            "other_cpu_s": busy() - b0 - (children() - c0)}
    remove_cgroup()
    if events["oom_kill"] or p.returncode in (-9, 137):
        return {**base, "killed": True}
    if p.returncode or "FATAL" in text:
        raise RuntimeError(f"workload failed ({p.returncode}): {text[-500:]}{p.stderr[-500:]}")
    if to and lru_on() != (to == "y"):
        raise RuntimeError("the MGLRU setting did not change")
    cnt, win, bins, tog = {}, {}, [], None
    for line in text.splitlines():
        f = line.split()
        kv = {k: v for k, v in (x.split("=") for x in f if "=" in x)}
        if f[0] == "CNT":
            cnt.setdefault(f[1], {})[f[2]] = int(f[3])
        elif f[0] == "WIN":
            win[f[1]] = {k: float(v) for k, v in kv.items()}
        elif f[0] == "BIN":
            bins.append([float(v) for v in kv.values()])
        elif f[0] == "TOGGLE":
            tog = kv
    return {**base, "toggle_s": float(tog["took_s"]), "io_mib": int(tog["io_mib"]), "win": win, "bins": bins,
            "counters": {k: cnt["end"][k] - cnt["start"][k] for k in cnt["start"]}}


def zram_on():
    had = Path("/sys/class/zram-control").exists()
    if not had:
        run("modprobe", "zram")
    n = Path("/sys/class/zram-control/hot_add").read_text().strip()
    ZRAM.update(n=n, unload=not had)
    Path(f"/sys/block/zram{n}/disksize").write_text("3072M")
    ZRAM["algorithm"] = Path(f"/sys/block/zram{n}/comp_algorithm").read_text().strip()
    run("mkswap", f"/dev/zram{n}")
    run("swapon", "-p", "100", f"/dev/zram{n}")


def zram_off():
    if not ZRAM:
        return
    n = ZRAM["n"]
    subprocess.run(["swapoff", f"/dev/zram{n}"])
    Path(f"/sys/block/zram{n}/reset").write_text("1")
    Path("/sys/class/zram-control/hot_remove").write_text(n)
    if ZRAM["unload"]:
        subprocess.run(["modprobe", "-r", "zram"])


ZRAM = {}


def checks():
    t = toggle_run(SIZES[2], "classic_to_mglru", 99)
    append("smoke.jsonl", t)
    r = latency_run(*LIMITS[0], "mglru_to_classic", 99)
    append("smoke.jsonl", r)
    ok = {"file range resident": t["resident_ok"], "toggle timed": t["toggle_s"] > 0, "not killed": "killed" not in r}
    if ok["not killed"]:
        c = r["counters"]
        ok.update({f"{k} > 0": c[k] > 0 for k in ("pgscan", "pgsteal", "pswpin", "pswpout", "workingset_refault_anon", "workingset_refault_file")})
    for k, v in ok.items():
        print("PASS" if v else "FAIL", k)
    if not all(ok.values()):
        raise SystemExit("A check failed. Nothing was measured. Tell Claude; the details are in smoke.jsonl.")


def measure(jobs, done, name, fn, left):
    for i, j in enumerate(jobs):
        if j in done:
            continue
        r = fn(*j)
        if r.get("killed"):
            append("kills.jsonl", r)
            print("KILLED", j, flush=True)
            if len(rows("kills.jsonl")) >= 3:
                print("Three kills: this part stops, as planned.")
                return
            continue
        append(name, r)
        print(f"{left} {i + 1}/{len(jobs)}  {j}  toggle {1e3 * (r['toggle_s'] or 0):.1f} ms", flush=True)


def shuffled(jobs, seed):
    jobs = list(jobs)
    random.Random(seed).shuffle(jobs)
    return jobs


def main():
    if os.geteuid():
        raise SystemExit("Start it with sudo.")
    if not LRU.exists() or not lru_on():
        raise SystemExit("MGLRU is not available or not on.")
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: sys.exit(1))
    for p in (OUT, OUT / "console", BIN.parent, BIN, DATA.parent):
        p.mkdir(parents=True, exist_ok=True)
        own(p)
    original = LRU.read_text().strip()
    for n in ("wl", "wl5"):
        run("gcc", "-O2", "-static", "-Wall", "-pthread", "-o", BIN / n, HERE / "guest" / f"{n}.c", "-lm")
        own(BIN / n)
    if not DATA.exists() or DATA.stat().st_size != DATA_BYTES:
        print("Writing the data file (once).", flush=True)
        run(BIN / "wl", "fill", DATA, DATA_BYTES)
        own(DATA)
    try:
        zram_on()
        gov = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
        append("metadata.jsonl", {"started": time.time(), "uname": list(platform.uname()), "lru_gen": original, "zram": dict(ZRAM),
                                  "governor": gov.read_text().strip() if gov.exists() else None,
                                  "cpu": next(x.split(":")[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if "model name" in x),
                                  "meminfo": Path("/proc/meminfo").read_text().splitlines()[:3], "swaps": Path("/proc/swaps").read_text(),
                                  "sha256": {str(p.relative_to(ROOT)): sha(p) for p in (Path(__file__).resolve(), ROOT / "docs/PLAN_R15.md",
                                                                                         HERE / "guest/wl.c", HERE / "guest/wl5.c")}})
        checks()
        print("Checks passed. Measuring; please leave the laptop alone.", flush=True)
        jobs = [j for rep in range(10) for j in shuffled(((s, c, rep) for s in SIZES for c in CONDITIONS), 20261225 + rep)]
        measure(jobs, {(r["size_gib"], r["condition"], r["rep"]) for r in rows("toggle.jsonl")}, "toggle.jsonl", toggle_run, "part 1 of 2:")
        jobs = [j for rep in range(20) for j in shuffled(((*z, c, rep) for z in LIMITS for c in CONDITIONS), 20262225 + rep)]
        anon = dict(LIMITS)
        done = {(r["cgroup_mib"], anon[r["cgroup_mib"]], r["condition"], r["rep"]) for r in rows("latency.jsonl") + rows("kills.jsonl")}
        measure(jobs, done, "latency.jsonl", latency_run, "part 2 of 2:")
        (OUT / "DONE").write_text("complete\n")
        own(OUT / "DONE")
        print("\nFINISHED. Tell Claude it is done.")
    finally:
        for f in (lambda: LRU.write_text(original), remove_cgroup, zram_off):
            try:
                f()
            except Exception as e:  # keep cleaning up
                print("cleanup:", e)
        print("MGLRU setting restored:", LRU.read_text().strip())


if __name__ == "__main__":
    if os.geteuid() == 0 and not os.environ.get("R15_INHIBIT"):
        # No sleep while it runs, also with the lid closed.
        os.execvp("systemd-inhibit", ["systemd-inhibit", "--what=idle:sleep:handle-lid-switch", "--who=R15", "--why=measurement",
                                      "env", "R15_INHIBIT=1", sys.executable, *sys.argv])
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped. The same command continues where it stopped.")
