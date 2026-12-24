"""Host side of the kernel testbed: build the initramfs and data disk, boot one QEMU/KVM guest per job.

A job is a shell script. It is written to a small raw disk (/dev/vdb in the guest), the guest's
/init runs it with the helpers in guest/lib.sh and powers off. The data disk (/dev/vda) is an ext4
image attached with cache=none, so guest page-cache misses reach the host device.
"""
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from ...common.metadata import REPO, sha256_file

KDIR = REPO / "experiments" / "kernel"
GUEST = KDIR / "guest"
IMAGES = KDIR / "images"
BZIMAGE = KDIR / "build" / "out" / "bzImage"
BUILD_INFO = KDIR / "build" / "out" / "BUILD_INFO"
DATA_IMG = IMAGES / "data.img"
INITRAMFS = IMAGES / "initramfs.cpio.gz"
DATA_FILE = "/data/data.bin"


def _ldd_libs(binary):
    out = subprocess.run(["ldd", binary], capture_output=True, text=True, check=True).stdout
    libs = []
    for line in out.splitlines():
        m = re.search(r"(/\S+)\s+\(0x", line)
        if m:
            libs.append(m.group(1))
    return libs


def build_initramfs():
    """busybox (with its shared libs), the static wl tool, /init and /lib.sh."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="rootfs-", dir=IMAGES))
    try:
        for d in ("bin", "proc", "sys", "dev", "tmp", "data"):
            (root / d).mkdir()
        bb = shutil.which("busybox")
        shutil.copy(bb, root / "bin" / "busybox")
        for lib in _ldd_libs(bb):
            dst = root / lib.lstrip("/")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(lib, dst)
        names = subprocess.run([bb, "--list"], capture_output=True, text=True, check=True).stdout.split()
        for n in names:
            if n != "busybox":
                os.symlink("busybox", root / "bin" / n)
        subprocess.run(["gcc", "-O2", "-static", "-Wall", "-o", str(root / "bin" / "wl"),
                        str(GUEST / "wl.c"), "-lm"], check=True)
        subprocess.run(["gcc", "-O2", "-static", "-Wall", "-pthread", "-o", str(root / "bin" / "wl5"),
                        str(GUEST / "wl5.c"), "-lm"], check=True)
        shutil.copy(GUEST / "init", root / "init")
        shutil.copy(GUEST / "lib.sh", root / "lib.sh")
        os.chmod(root / "init", 0o755)
        cmd = f"cd {root} && find . | cpio -o -H newc --quiet | gzip -9 > {INITRAMFS}"
        subprocess.run(cmd, shell=True, check=True)
    finally:
        shutil.rmtree(root)
    return INITRAMFS


def run_job(script, mem_mb, smp=2, data_ro=True, timeout=3600, log_path=None, bzimage=None):
    """Boot a guest, run `script`, return the parsed output dict and the raw console text."""
    with tempfile.TemporaryDirectory(dir=IMAGES) as td:
        job = Path(td) / "job.img"
        data = script.encode()
        job.write_bytes(data + b"\0" * (((len(data) // 4096) + 1) * 4096 - len(data)))
        cmd = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", str(mem_mb),
               "-smp", str(smp), "-nographic", "-no-reboot", "-nodefaults", "-serial", "stdio",
               "-kernel", str(bzimage or BZIMAGE), "-initrd", str(INITRAMFS),
               "-append", "console=ttyS0 panic=-1 loglevel=3",
               "-drive", f"file={DATA_IMG},format=raw,if=virtio,cache=none,aio=threads"
                         + (",readonly=on" if data_ro else ""),
               "-drive", f"file={job},format=raw,if=virtio,readonly=on"]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    text = p.stdout
    if log_path:
        Path(log_path).write_text(text + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))
    return parse(text), text


def parse(text):
    """RES/SNAP/CTL/CGROUP/MARK lines -> dict."""
    out = {"res": [], "snap": {}, "ctl": [], "marks": [], "guest_exit": None, "guest_begin": None}
    for raw in text.splitlines():
        line = raw.strip("\r")
        if line.startswith("RES "):
            out["res"].append(dict(kv.split("=", 1) for kv in line[4:].split()))
        elif line.startswith("SNAP "):
            parts = line.split()
            if len(parts) == 5:
                label, src, key, val = parts[1:]
                try:
                    v = float(val) if "." in val else int(val, 0)
                except ValueError:
                    v = val
                out["snap"].setdefault(label, {})[f"{src}.{key}"] = v
        elif line.startswith("CTL "):
            out["ctl"].append(dict(kv.split("=", 1) for kv in line[4:].split()))
        elif line.startswith("MARK "):
            out["marks"].append(line[5:])
        elif line.startswith("GUEST_EXIT"):
            out["guest_exit"] = int(line.split("status=")[1])
        elif "GUEST_BEGIN" in line:  # may follow firmware escape codes on the same line
            out["guest_begin"] = line[line.index("GUEST_BEGIN"):]
    return out


def delta(parsed, a, b, key):
    return parsed["snap"][b][key] - parsed["snap"][a][key]


def ensure_data_image(size_gib, data_bytes, log_dir):
    """Create the ext4 data disk and fill data.bin once (guest writes it, through cache=none)."""
    marker = IMAGES / f"data.img.ready-{data_bytes}"
    if DATA_IMG.exists() and marker.exists():
        return
    IMAGES.mkdir(parents=True, exist_ok=True)
    if DATA_IMG.exists():
        DATA_IMG.unlink()
    subprocess.run(["truncate", "-s", f"{size_gib}G", str(DATA_IMG)], check=True)
    subprocess.run(["mkfs.ext4", "-q", "-F", "-E", "lazy_itable_init=0,lazy_journal_init=0",
                    str(DATA_IMG)], check=True)
    script = f"mount_data rw\nwl fill {DATA_FILE} {data_bytes}\nls -l /data\n"
    res, text = run_job(script, mem_mb=1024, data_ro=False, log_path=Path(log_dir) / "prepare.log")
    if res["guest_exit"] != 0 or not res["res"]:
        raise RuntimeError("data image preparation failed; see prepare.log")
    marker.write_text(f"{res['res'][0]}\n")


def testbed_info():
    info = {"bzImage_sha256": sha256_file(BZIMAGE),
            "kernel_build_info": BUILD_INFO.read_text() if BUILD_INFO.exists() else None,
            "initramfs_sha256": sha256_file(INITRAMFS) if INITRAMFS.exists() else None,
            "wl_c_sha256": hashlib.sha256((GUEST / "wl.c").read_bytes()).hexdigest(),
            "qemu": subprocess.run(["qemu-system-x86_64", "--version"], capture_output=True,
                                   text=True).stdout.splitlines()[0]}
    return info
