#!/usr/bin/env python3
"""Stream >=10M-ref prefixes of public .oracleGeneral.zst traces, convert to dense uint32_t, and run pathA_sim."""

import csv
import os
import struct
import subprocess

TRACES = [
    ("cp_w08_10M", "cloudphysics", "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/cloudphysics/w08.oracleGeneral.bin.zst"),
    ("cp_w09_10M", "cloudphysics", "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/cloudphysics/w09.oracleGeneral.bin.zst"),
    ("cp_w10_10M", "cloudphysics", "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/cloudphysics/w10.oracleGeneral.bin.zst"),
    ("twr_c10_10M", "twitter", "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/twitter/cluster10.oracleGeneral.zst"),
    ("meta_kv_10M", "metaKV", "https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/metaKV/202206_kv_traces_all.csv.oracleGeneral.zst"),
]

N_REFS = 10_000_000
REC_FMT = "<IQqI"  # 24 bytes: clock_time(4), obj_id(8), obj_size(8), next_access_vtime(4)
REC_SIZE = 24
OUT_DIR = "traces_large"
RES_DIR = "results/large_traces"


def stream_and_convert(name, url):
    bin_path = os.path.join(OUT_DIR, f"{name}.bin")
    if os.path.exists(bin_path) and os.path.getsize(bin_path) == N_REFS * 4:
        # Count WSS
        ids = set()
        with open(bin_path, "rb") as f:
            while chunk := f.read(4 * 100000):
                for (x,) in struct.iter_unpack("<I", chunk):
                    ids.add(x)
        return bin_path, len(ids)

    cmd = f"curl -L -s {url} | zstd -dc"
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    id_map = {}
    next_id = 0
    count = 0
    buf = bytearray()
    with open(bin_path, "wb") as fout:
        while count < N_REFS:
            chunk = proc.stdout.read(REC_SIZE * 65536)
            if not chunk:
                break
            buf.extend(chunk)
            n_full = len(buf) // REC_SIZE
            if n_full == 0:
                continue
            take = min(n_full, N_REFS - count)
            out_arr = bytearray(take * 4)
            for i in range(take):
                off = i * REC_SIZE
                obj_id = struct.unpack_from("<Q", buf, off + 4)[0]
                did = id_map.get(obj_id)
                if did is None:
                    did = next_id
                    id_map[obj_id] = did
                    next_id += 1
                struct.pack_into("<I", out_arr, i * 4, did)
            fout.write(out_arr)
            del buf[:take * REC_SIZE]
            count += take
    proc.terminate()
    proc.wait()
    print(f"{name}: {count} refs, wss={next_id}")
    return bin_path, next_id


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(RES_DIR, exist_ok=True)
    summary_rows = []
    for name, family, url in TRACES:
        bin_path, wss = stream_and_convert(name, url)
        for cap_frac in ["0.05", "0.10"]:
            C = max(100, int(round(float(cap_frac) * wss)))
            out_prefix = os.path.join(RES_DIR, f"{name}_{cap_frac}")
            cmd = [
                "./src/pathA_sim", "--mode", "oracle",
                "--trace", bin_path,
                "--label", name,
                "--family", family,
                "--source", "pdl_large_10M",
                "--cap-frac", cap_frac,
                "--C", str(C),
                "--np", str(wss),
                "--window", "50000",
                "--out-prefix", out_prefix,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with open(f"{out_prefix}_policy.csv") as f:
                mrs = {r["policy"]: float(r["miss_ratio"]) for r in csv.DictReader(f)}
            summary_rows.append({
                "trace": name,
                "family": family,
                "refs": N_REFS,
                "wss": wss,
                "cap_frac": cap_frac,
                "C": C,
                "LRU": mrs.get("LRU"),
                "ARC": mrs.get("ARC"),
                "CAR": mrs.get("CAR"),
                "S3-FIFO": mrs.get("S3-FIFO"),
                "SIEVE": mrs.get("SIEVE"),
                "2Q": mrs.get("2Q"),
            })
            print(f"{name} ({cap_frac}, C={C}): S3-FIFO={mrs.get('S3-FIFO'):.4f} CAR={mrs.get('CAR'):.4f} ARC={mrs.get('ARC'):.4f} LRU={mrs.get('LRU'):.4f}")

    out_csv = os.path.join(RES_DIR, "large_traces_summary.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)
    print(f"Wrote {len(summary_rows)} rows to {out_csv}")


if __name__ == "__main__":
    main()
