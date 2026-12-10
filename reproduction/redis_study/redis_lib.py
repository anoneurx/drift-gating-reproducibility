"""Helpers for the real-system (redis-server) study: fresh server per run, capacity calibration, replay."""
from __future__ import annotations

import csv
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIENT = HERE / "redis_replay"
REDIS = shutil.which("redis-server") or "/usr/bin/redis-server"
CLI = shutil.which("redis-cli") or "/usr/bin/redis-cli"
TMPROOT = Path(os.environ.get("REDIS_TMP", str(Path(tempfile.gettempdir()) / "hap_redis")))  # no spaces: redis parses argv as config
POLICIES = ("allkeys-lru", "allkeys-lfu", "allkeys-random")
RATE = 100_000   # requests per second (pre-specified)
BATCH = 1000


class Server:
    """A throwaway redis-server: no persistence, unix socket only, defaults otherwise."""

    def __init__(self, maxmemory: int | None = None, policy: str = "allkeys-lru"):
        TMPROOT.mkdir(parents=True, exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(dir=TMPROOT))
        self.sock = str(self.dir / "r.sock")
        args = [REDIS, "--port", "0", "--unixsocket", self.sock, "--unixsocketperm", "700",
                "--save", "", "--appendonly", "no", "--dir", str(self.dir),
                "--maxmemory-policy", policy, "--loglevel", "warning"]
        if maxmemory:
            args += ["--maxmemory", str(maxmemory)]
        self.p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if os.path.exists(self.sock) and self.cli("PING").strip() == "PONG":
                return
            time.sleep(0.02)
        raise RuntimeError("redis-server did not start")

    def cli(self, *a, stdin: bytes | None = None) -> str:
        return subprocess.run([CLI, "-s", self.sock, *a], input=stdin, capture_output=True, check=True).stdout.decode()

    def info(self, field: str) -> int:
        for ln in self.cli("INFO", "memory").splitlines():
            if ln.startswith(field + ":"):
                return int(ln.split(":")[1])
        raise KeyError(field)

    def close(self):
        self.p.terminate()
        try:
            self.p.wait(10)
        except subprocess.TimeoutExpired:
            self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)


def calibrate(C: int) -> int:
    """maxmemory (bytes) at which a fresh server holds C keys of the replay format (8-char key, 1-byte value).
    Measured: used_memory after inserting C such keys (ids outside any trace's dense range)."""
    s = Server()
    try:
        cmds = "".join(f"SET {0xF0000000 + i:08x} x\r\n" for i in range(C)).encode()
        subprocess.run([CLI, "-s", s.sock, "--pipe"], input=cmds, capture_output=True, check=True)
        return s.info("used_memory")
    finally:
        s.close()


def calibrate_live(trace: Path, C: int, tol: float = 0.01, iters: int = 6) -> tuple[int, int]:
    """Iterate maxmemory until a static allkeys-lru replay of the trace's first warm-up + 2 windows (extended,
    if needed, until it holds >= 1.25*C distinct keys) ends
    with DBSIZE within tol of C (client buffers count toward used_memory, so a key-only calibration
    undershoots). Returns (maxmemory, final dbsize). Engineering step only: no miss counts are used."""
    import numpy as np
    refs = np.fromfile(trace, dtype="<u4")
    warm = min(100000, len(refs) // 10)
    TMPROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMPROOT) as td:
        sl = Path(td) / "cal.bin"
        # The prefix must contain >= 1.25*C distinct keys so the cache fills and evicts during calibration;
        # otherwise DBSIZE < C regardless of maxmemory and the iteration overshoots (deviation 2026-12-10c).
        first = np.sort(np.unique(refs, return_index=True)[1])
        k = int(np.ceil(1.25 * C))
        plen = warm + 2 * 50000
        if np.searchsorted(first, plen) < k:
            plen = int(first[k - 1]) + 1 if k <= len(first) else len(refs)
            # the client reports full windows only: round up to a window boundary (deviation 2026-12-10d)
            plen = min(len(refs), warm + -(-(plen - warm) // 50000) * 50000)
        refs[:plen].tofile(sl)
        lo = calibrate(C)
        slope = max(1.0, (calibrate(2 * C) - lo) / C)
        mm = lo
        db = 0
        for _ in range(iters):
            rows = replay(sl, mm, "allkeys-lru", Path(td) / "c.csv", warm=warm)
            db = int(rows[-1]["dbsize"])
            if abs(db - C) <= max(5, tol * C):
                break
            mm = int(mm + (C - db) * slope)
        return mm, db


def replay(trace: Path, maxmemory: int, schedule: list[str] | str, out: Path, warm: int | None = None) -> list[dict]:
    first = schedule if isinstance(schedule, str) else schedule[0]
    s = Server(maxmemory, first)
    try:
        sched = schedule if isinstance(schedule, str) else ",".join(schedule)
        subprocess.run([str(CLIENT), "--trace", str(trace), "--sock", s.sock, "--schedule", sched,
                        "--out", str(out), "--rate", str(RATE), "--batch", str(BATCH),
                        *(["--warm", str(warm)] if warm is not None else [])], check=True,
                       capture_output=True)
    finally:
        s.close()
    with open(out, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise RuntimeError(f"empty replay output {out}")
    return rows
