#!/usr/bin/env python3
"""Overhead microbenchmark (PREREG_ADDENDUM_REALSYSTEM.md A, descriptive). For the median-WSS trace of each
stratum at f = 0.05, unpaced:
  throughput of static allkeys-lru vs a schedule alternating lru/lfu every window (3 repeats each);
  latency of 1,000 unpipelined CONFIG SET maxmemory-policy calls on the loaded cache (median, p99),
  with 1,000 PINGs as the round-trip baseline.
Writes results/redis_study/overhead.csv and overhead_summary.json. Run on an otherwise idle machine."""
from __future__ import annotations

import csv
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redis_lib as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/redis_study"
UNPACED = 1e12


def run_client(path, sock, sched, out):
    subprocess.run([str(R.CLIENT), "--trace", str(path), "--sock", sock, "--schedule", sched, "--out", str(out),
                    "--rate", str(UNPACED), "--batch", str(R.BATCH)], check=True, capture_output=True)
    rows = list(csv.DictReader(open(out)))
    return rows


def rtt(sock_path, cmds):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(sock_path)
    lat = []
    for c in cmds:
        parts = c.split()
        msg = f"*{len(parts)}\r\n" + "".join(f"${len(p)}\r\n{p}\r\n" for p in parts)
        t = time.perf_counter_ns()
        s.sendall(msg.encode())
        buf = b""
        while not buf.endswith(b"\r\n"):
            buf += s.recv(4096)
        lat.append((time.perf_counter_ns() - t) / 1000.0)
        if buf.startswith(b"-"):
            raise RuntimeError(buf)
    s.close()
    return np.array(lat)


def main():
    man = pd.read_csv(ROOT / "results/holdout/manifest.csv")
    picks = []
    for _, g in man.groupby("stratum"):
        g = g.sort_values("wss").reset_index(drop=True)
        picks.append(g.iloc[(len(g) - 1) // 2])
    rows = []
    for r in picks:
        path = ROOT / r.path
        C = max(1, round(0.05 * int(r.wss)))
        mm, _ = R.calibrate_live(path, C)
        warm = min(100000, int(r.refs) // 10)
        nwin = (int(r.refs) - warm) // 50000
        alt = ",".join("allkeys-lru" if w % 2 == 0 else "allkeys-lfu" for w in range(nwin))
        with tempfile.TemporaryDirectory(dir=R.TMPROOT) as td:
            for rep in range(3):
                for name, sched in (("static_lru", "allkeys-lru"), ("alternate_lru_lfu", alt)):
                    s = R.Server(mm, "allkeys-lru")
                    try:
                        out = run_client(path, s.sock, sched, Path(td) / "o.csv")
                        el = float(out[-1]["elapsed_s"])
                        rows.append(dict(trace=r.trace, stratum=r.stratum, C=C, kind=name, rep=rep,
                                         requests=warm + nwin * 50000, elapsed_s=el,
                                         throughput=(warm + nwin * 50000) / el,
                                         miss_ratio=sum(int(x["misses"]) for x in out) / (nwin * 50000)))
                        if rep == 0 and name == "static_lru":
                            ping = rtt(s.sock, ["PING"] * 1000)
                            cfg = rtt(s.sock, [f"CONFIG SET maxmemory-policy {'allkeys-lfu' if i % 2 == 0 else 'allkeys-lru'}"
                                               for i in range(1000)])
                            rows.append(dict(trace=r.trace, stratum=r.stratum, C=C, kind="latency_us", rep=0,
                                             ping_median=float(np.median(ping)), ping_p99=float(np.quantile(ping, .99)),
                                             config_median=float(np.median(cfg)), config_p99=float(np.quantile(cfg, .99))))
                    finally:
                        s.close()
        print("overhead:", r.trace, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "overhead.csv", index=False)
    tp = df[df.kind != "latency_us"].groupby(["trace", "kind"]).throughput.median().unstack()
    lat = df[df.kind == "latency_us"]
    summ = dict(
        n_traces=int(len(tp)),
        throughput_static_median=float(tp["static_lru"].median()),
        throughput_alternate_median=float(tp["alternate_lru_lfu"].median()),
        throughput_ratio_alt_over_static=dict(median=float((tp.alternate_lru_lfu / tp.static_lru).median()),
                                              min=float((tp.alternate_lru_lfu / tp.static_lru).min()),
                                              max=float((tp.alternate_lru_lfu / tp.static_lru).max())),
        config_set_us=dict(median_of_medians=float(lat.config_median.median()), max_p99=float(lat.config_p99.max())),
        ping_us=dict(median_of_medians=float(lat.ping_median.median()), max_p99=float(lat.ping_p99.max())))
    (OUT / "overhead_summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    main()
