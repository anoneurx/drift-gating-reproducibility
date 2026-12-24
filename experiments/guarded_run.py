"""Run one experiment alone and record what else the machine was doing (plan R5, rule 1).

Usage: python -m experiments.guarded_run LOG.jsonl -- python -m experiments.redis.r2_translation ...
Exits 3 without starting when another experiment, build or test suite is running.
"""
import datetime
import json
import os
import subprocess
import sys
import threading
import time

BUSY = ("experiments.redis.", "experiments.kernel.", "qemu-system", "runtest", "pytest", "build.sh",
        "build_kernel.sh", "redis-server", "valkey-server")


def is_busy(args):
    # The compiler is matched by program name: "cc1" also occurs in random ids on command lines.
    return any(b in args for b in BUSY) or os.path.basename(args.split()[0]) in ("cc1", "cc1plus")


def procs():
    out = subprocess.run(["ps", "-eo", "pid,ppid,pcpu,args", "--sort=-pcpu"], capture_output=True, text=True).stdout
    for line in out.splitlines()[1:]:
        pid, ppid, cpu, args = line.split(None, 3)
        yield int(pid), int(ppid), float(cpu), args


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def main():
    i = sys.argv.index("--")
    log, cmd = sys.argv[1], sys.argv[i + 1:]
    mine = {os.getpid(), os.getppid()}
    busy = [(p, a[:120]) for p, _, _, a in procs()
            if p not in mine and "guarded_run" not in a and is_busy(a)
            and not a.startswith(("/usr/bin/zsh", "bash -c", "/bin/bash -c"))]
    if busy:
        print("not starting, machine is busy:", *busy, sep="\n  ")
        return 3
    with open(log, "a") as f:
        def put(**k):
            f.write(json.dumps({"utc": now(), "load": os.getloadavg(), **k}) + "\n")
            f.flush()
        put(event="start", command=cmd)
        child = subprocess.Popen(cmd, start_new_session=True)
        stop = threading.Event()

        def watch():
            while not stop.wait(30):
                other = [(round(c, 1), a[:80]) for p, _, c, a in procs()
                         if not is_busy(a) and c >= 2.0][:5]
                put(event="sample", other_processes=other)
        t = threading.Thread(target=watch, daemon=True)
        t.start()
        rc = child.wait()
        stop.set()
        time.sleep(0.1)
        put(event="end", exit=rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
