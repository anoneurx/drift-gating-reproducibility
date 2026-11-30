#!/usr/bin/env python3
"""Capture real-application page traces for Part 2.

Two backends:

1. LD_PRELOAD page-cache tracer (``tracer/pc_trace.c``) on unmodified Linux
   binaries. Only tools that issue ordinary libc ``read``/``mmap`` are used
   (some coreutils now use ``copy_file_range``/direct syscalls and are skipped).
   Families: tar, gzip, grep, awk, openssl, perl, bzip2, zstd, php, ruby.
2. Compiler-instrumented VM load/store tracer (``tracer/real_cpp_apps.cpp`` +
   ``tsan_trace_rt.c``) on four algorithmic applications: bwt, kv, graph, cache.

Combined with the three already-captured families (sqlite, git, python) this
yields 17 independent application families.

The deterministic corpus is generated under ``part2/traces/_work`` (on the
repo filesystem) and deleted afterwards; only dense uint32 trace bins and a
SHA-256 manifest are kept.

Usage:
    python3 part2/scripts/capture_real_apps.py
    python3 part2/scripts/capture_real_apps.py --force
    python3 part2/scripts/capture_real_apps.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PART2 = HERE.parent
ROOT = PART2.parent
WORK = PART2 / "traces" / "_work"
BINS = PART2 / "traces" / "bins"
MANIFEST = PART2 / "traces" / "manifest.csv"
EXISTING_MANIFEST = ROOT / "reproduction" / "app_traces" / "manifest.csv"

PC_C = ROOT / "tracer" / "pc_trace.c"
VM_CPP = ROOT / "tracer" / "real_cpp_apps.cpp"
VM_RT = ROOT / "tracer" / "tsan_trace_rt.c"

# LD_PRELOAD is whitespace-separated; the workspace path contains "Sem 5", so
# stage the loader on a space-free path. Trace *output* paths travel via env
# vars and may contain spaces safely.
_LIB = Path("/tmp/opencode/p2_tracer")
PC_SO = _LIB / "pc_trace.so"
VM_BIN = _LIB / "real_cpp_apps"

MAX_REFS = 350_000


# ── plumbing ────────────────────────────────────────────────────────────────
def compile_tracer():
    _LIB.mkdir(parents=True, exist_ok=True)
    subprocess.run(["gcc", "-shared", "-fPIC", "-O2", str(PC_C), "-o", str(PC_SO),
                    "-ldl", "-lpthread"], check=True)


def compile_vm():
    _LIB.mkdir(parents=True, exist_ok=True)
    obj = _LIB / "real_cpp_apps.o"
    subprocess.run(["clang++", "-O2", "-std=c++17", "-fsanitize=thread", "-c",
                    str(VM_CPP), "-o", str(obj)], check=True)
    subprocess.run(["gcc", "-O2", str(obj), str(VM_RT), "-lstdc++", "-lm",
                    "-o", str(VM_BIN)], check=True)


def sha256_file(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def convert_u64_to_u32(raw_path: Path, bin_path: Path):
    raw = np.fromfile(raw_path, dtype="<u8")
    if raw.size == 0:
        raise RuntimeError(f"empty raw trace: {raw_path}")
    _, first_idx, inv = np.unique(raw, return_index=True, return_inverse=True)
    order = np.argsort(first_idx)
    remap = np.empty_like(order, dtype=np.uint32)
    remap[order] = np.arange(order.size, dtype=np.uint32)
    dense = remap[inv].astype("<u4")
    dense.tofile(bin_path)
    return int(dense.size), int(order.size)


def run_traced(name, family, commands, cwd, max_refs=MAX_REFS):
    raw = WORK / f"{name}.raw"
    raw.unlink(missing_ok=True)
    env = dict(os.environ, LD_PRELOAD=str(PC_SO), PC_TRACE_OUT=str(raw),
               PC_TRACE_MAX=str(max_refs))
    for cmd in commands:
        subprocess.run(cmd, cwd=str(cwd), env=env, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not raw.exists() or raw.stat().st_size == 0:
        raise RuntimeError(f"no trace produced for {name} (commands: {commands[:1]})")
    out_bin = BINS / f"{name}.bin"
    refs, wss = convert_u64_to_u32(raw, out_bin)
    raw.unlink(missing_ok=True)
    return {"trace": name, "family": family, "source": f"real_app_{family}",
            "path": str(out_bin.relative_to(ROOT)), "refs": refs, "wss": wss,
            "sha256": sha256_file(out_bin)}


def capture_vm(app, seed, max_refs=MAX_REFS):
    name = f"vm_{app}_s{seed}"
    raw = WORK / f"{name}.raw"
    raw.unlink(missing_ok=True)
    env = dict(os.environ, VM_TRACE_OUT=str(raw), VM_TRACE_MAX=str(max_refs),
               VM_TRACE_STRIDE="3")
    subprocess.run([str(VM_BIN), app, str(seed)], env=env, check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not raw.exists() or raw.stat().st_size == 0:
        raise RuntimeError(f"no VM trace produced for {name}")
    out_bin = BINS / f"{name}.bin"
    refs, wss = convert_u64_to_u32(raw, out_bin)
    raw.unlink(missing_ok=True)
    return {"trace": name, "family": f"vm_{app}", "source": "instrumented_program",
            "path": str(out_bin.relative_to(ROOT)), "refs": refs, "wss": wss,
            "sha256": sha256_file(out_bin)}


# ── deterministic corpus ────────────────────────────────────────────────────
def build_corpus(seed=7):
    text = WORK / "corpus" / "text"
    binr = WORK / "corpus" / "bin"
    text.mkdir(parents=True, exist_ok=True)
    binr.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    for i in range(300):
        f = text / f"doc_{i:03d}.txt"
        if not f.exists():
            words = rng.integers(0, 20000, size=32000, dtype=np.uint32)  # ~128 KiB
            with open(f, "wb") as fh:
                fh.write(np.char.mod("%u ", words).astype("S").tobytes())
    for i in range(30):
        f = binr / f"blob_{i:02d}.bin"
        if not f.exists():
            rng.integers(0, 2**32, size=524288, dtype=np.uint32).tofile(f)  # 2 MiB
    big = WORK / "corpus" / "big.dat"
    if not big.exists():
        with open(big, "wb") as fh:
            for _ in range(16):  # 16 x 16 MiB = 256 MiB
                rng.integers(0, 2**32, size=4 * 1024 * 1024, dtype="<u4").tofile(fh)
    mid = WORK / "corpus" / "mid.dat"
    if not mid.exists():
        with open(mid, "wb") as fh:
            for _ in range(4):  # 64 MiB
                rng.integers(0, 2**32, size=4 * 1024 * 1024, dtype="<u4").tofile(fh)
    return text, binr, big, mid


def _perl_seek_script():
    p = WORK / "seek.pl"
    if not p.exists():
        p.write_text(
            "my ($path,$n,$seed)=@ARGV; srand($seed);\n"
            "open(my $f,'<:raw',$path) or die; my $sz=-s $path; my $buf;\n"
            "for(my $i=0;$i<$n;$i++){ my $off=int(rand($sz/4096))*4096;\n"
            "  seek($f,$off,0); read($f,$buf,4096); }\n")
    return p


# ── families ────────────────────────────────────────────────────────────────
SHELL_FAMILIES = ["tar", "gzip", "grep", "awk", "openssl", "perl",
                  "bzip2", "zstd", "php", "ruby"]
VM_APPS = ["bwt", "kv", "graph", "cache"]


def capture_new(force=False):
    built = {"tracer": False, "vm": False}

    def ensure_tracer():
        if not built["tracer"]:
            compile_tracer()
            built["tracer"] = True

    def ensure_vm():
        if not built["vm"]:
            compile_vm()
            built["vm"] = True

    def keep(name):
        return force or not (BINS / f"{name}.bin").exists()

    WORK.mkdir(parents=True, exist_ok=True)
    text, binr, big, mid = build_corpus()
    corpus = WORK / "corpus"
    rows = []

    def cap(family, seed, cmds):
        name = f"{family}_s{seed}"
        if keep(name):
            ensure_tracer()
            rows.append(run_traced(name, family, cmds, WORK))

    for seed in (101, 202):
        n = 10 if seed == 101 else 8
        cap("tar", seed, [["tar", "-cf", str(WORK / f"t{seed}.tar"),
                           "-C", str(WORK), "corpus/text", "corpus/bin"]] * n)
        cap("gzip", seed, [["gzip", "-c", str(big)]] * 4)
        cap("grep", seed, [["grep", "-r", "-a", "-n", "1234", str(text)]]
            * (24 if seed == 101 else 28))
        cap("awk", seed, [["awk", "{n+=length($0)} END{print n}",
                           *sorted(str(p) for p in text.glob("*.txt"))]]
            * (22 if seed == 101 else 26))
        cap("openssl", seed, [["openssl", "dgst", "-sha256", str(big)]] * 4)
        cap("bzip2", seed, [["bzip2", "-1", "-c", str(mid)]]
            * (12 if seed == 101 else 14))
        cap("zstd", seed, [["zstd", "-c", "-q", str(big)]] * 4)
        # php: read every text file and every binary blob
        php_text = sorted(str(p) for p in text.glob("*.txt"))
        php_bin = sorted(str(p) for p in binr.glob("*.bin"))
        php_code = ('foreach(array_slice($argv,1) as $p){$n=0;$f=fopen($p,"rb");'
                    'while(!feof($f)){$n+=strlen(fread($f,65536));}}echo $n;')
        cap("php", seed,
            [["php", "-r", php_code, *php_text]] * (8 if seed == 101 else 10)
            + [["php", "-r", php_code, *php_bin]] * (4 if seed == 101 else 5))
        # ruby: read every text file and every binary blob
        rb_text = sorted(str(p) for p in text.glob("*.txt"))
        rb_bin = sorted(str(p) for p in binr.glob("*.bin"))
        rb_code = 'ARGV.each{|p| File.open(p,"rb"){|f| while (b=f.read(65536)); end}}'
        cap("ruby", seed,
            [["ruby", "-e", rb_code, *rb_text]] * (8 if seed == 101 else 10)
            + [["ruby", "-e", rb_code, *rb_bin]] * (4 if seed == 101 else 5))
        # perl: random 4 KiB seeks over the big blob
        cap("perl", seed, [["perl", str(_perl_seek_script()), str(big),
                            str(200000), str(seed)]])
        for p in WORK.glob(f"t{seed}.tar"):
            p.unlink(missing_ok=True)

    for app in VM_APPS:
        for seed in (101, 202):
            name = f"vm_{app}_s{seed}"
            if keep(name):
                ensure_vm()
                rows.append(capture_vm(app, seed))

    return rows


def load_existing():
    rows = []
    if EXISTING_MANIFEST.exists():
        with open(EXISTING_MANIFEST, newline="") as fh:
            for r in csv.DictReader(fh):
                rows.append({"trace": r["trace"], "family": r["family"],
                             "source": r["source"], "path": r["path"],
                             "refs": r["refs"], "wss": r["wss"], "sha256": ""})
    return rows


def _family_from_stem(stem: str) -> str:
    if stem.startswith("vm_"):
        return "_".join(stem.split("_")[:2])
    for p in SHELL_FAMILIES:
        if stem.startswith(p + "_"):
            return p
    return stem.split("_")[0]


def row_from_bin(p: Path):
    ids = np.fromfile(p, dtype="<u4")
    fam = _family_from_stem(p.stem)
    source = "instrumented_program" if fam.startswith("vm_") else f"real_app_{fam}"
    return {"trace": p.stem, "family": fam, "source": source,
            "path": str(p.relative_to(ROOT)), "refs": int(ids.size),
            "wss": int(np.unique(ids).size), "sha256": sha256_file(p)}


def rebuild_from_bins():
    """Synthesize manifest rows for every bin on disk (idempotent)."""
    return [row_from_bin(p) for p in sorted(BINS.glob("*.bin"))]


def write_manifest(rows):
    dedup = {}
    for r in rows:
        dedup[r["trace"]] = r
    rows = sorted(dedup.values(), key=lambda r: (r["family"], r["trace"]))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    fields = ["trace", "family", "source", "path", "refs", "wss", "sha256"]
    with open(MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return rows


def selftest():
    with tempfile.TemporaryDirectory(dir=str(WORK)) as td:
        raw = Path(td) / "r.raw"
        np.array([10, 10, 20, 30, 20], dtype="<u8").tofile(raw)
        b = Path(td) / "b.bin"
        refs, wss = convert_u64_to_u32(raw, b)
        assert refs == 5 and wss == 3, (refs, wss)
        got = np.fromfile(b, dtype="<u4").tolist()
        assert got[0] == got[1] and got[2] == got[4], got
    assert len(SHELL_FAMILIES) >= 10 and len(VM_APPS) == 4
    print("capture_real_apps selftest: PASS")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        WORK.mkdir(parents=True, exist_ok=True)
        return selftest()

    rows = load_existing()
    new = capture_new(force=args.force)
    for r in new:
        print(f"captured {r['trace']}: refs={r['refs']} wss={r['wss']}")
    allrows = write_manifest(rows + new + rebuild_from_bins())
    fams = sorted({r["family"] for r in allrows})
    print(f"\nmanifest: {len(allrows)} traces, {len(fams)} families -> {MANIFEST}")
    print("families:", ", ".join(fams))
    shutil.rmtree(WORK / "corpus", ignore_errors=True)
    for p in WORK.glob("*.tar"):
        p.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
