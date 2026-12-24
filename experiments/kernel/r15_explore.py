"""Exploratory, not in PLAN_R15.md, written after the results of R15a were seen: why did the toggle on the laptop take about
190 ms at every page-cache size? Boots the laptop's own kernel as a guest (no root needed) and varies the number of memory
cgroups, the memory on the lists (tmpfs) and the page size (4 KiB pages or huge pages). Usage: python3 experiments/kernel/r15_explore.py -> results/r15/explore.jsonl"""
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "results" / "r15" / "explore.jsonl"
INIT = """#!/bin/busybox sh
/bin/busybox --install -s /bin
export PATH=/bin
mount -t proc p /proc; mount -t sysfs s /sys; mount -t devtmpfs d /dev; mount -t cgroup2 c /sys/fs/cgroup
mount -t tmpfs -o size=5g,huge=HUGE t /mnt
echo +memory > /sys/fs/cgroup/cgroup.subtree_control
i=0; while [ $i -lt NCG ]; do mkdir /sys/fs/cgroup/g$i; sh -c "echo \\$\\$ > /sys/fs/cgroup/g$i/cgroup.procs; dd if=/dev/zero of=/mnt/g$i bs=4k count=1 2>/dev/null"; i=$((i+1)); done
[ MIB -gt 0 ] && dd if=/dev/zero of=/mnt/f bs=1M count=MIB 2>/dev/null
echo "KERNEL $(uname -r) $(cat /sys/kernel/mm/lru_gen/enabled)"
for r in 1 2 3 4 5 6 7 8 9 10; do wl toggle n; wl toggle y; done
grep -E "ShmemHuge|^Shmem:" /proc/meminfo; echo ALLDONE
poweroff -f
"""


def main():
    kernel = f"/boot/vmlinuz-{platform.release()}"
    rows = []
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for huge, ncg, mib in [("never", n, m) for n in (0, 60, 120) for m in (0, 1024, 4096)] + [("always", 0, m) for m in (1024, 4096)]:
            root = t / "r"
            shutil.rmtree(root, ignore_errors=True)
            for d in ("bin", "proc", "sys", "dev", "mnt"):
                (root / d).mkdir(parents=True)
            shutil.copy(shutil.which("busybox"), root / "bin/busybox")
            for lib in re.findall(r"(/\S+)\s+\(0x", subprocess.run(["ldd", shutil.which("busybox")], capture_output=True, text=True).stdout):
                (root / lib[1:]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(lib, root / lib[1:])
            shutil.copy(HERE / "build/out/laptop/wl", root / "bin/wl")
            (root / "init").write_text(INIT.replace("NCG", str(ncg)).replace("MIB", str(mib)).replace("HUGE", huge))
            os.chmod(root / "init", 0o755)
            subprocess.run(f"cd '{root}' && find . | cpio -o -H newc --quiet > ../i.cpio", shell=True, check=True)
            p = subprocess.run(["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-m", "6144", "-smp", "4", "-nographic", "-no-reboot",
                                "-nodefaults", "-serial", "stdio", "-kernel", kernel, "-initrd", str(t / "i.cpio"), "-append",
                                "console=ttyS0 panic=-1 loglevel=3"], capture_output=True, text=True, timeout=100)
            if "ALLDONE" not in p.stdout:
                raise SystemExit(p.stdout[-1500:] + p.stderr[-500:])
            k = re.search(r"KERNEL (.*)", p.stdout)[1].strip()
            for v, s in re.findall(r"RES mode=toggle value=(\w) .*?elapsed_s=([\d.]+)", p.stdout):
                rows.append({"kernel": k, "cgroups": ncg, "tmpfs_mib": mib, "huge": huge, "to": v, "toggle_s": float(s)})
            x = [1e3 * r["toggle_s"] for r in rows if (r["huge"], r["cgroups"], r["tmpfs_mib"]) == (huge, ncg, mib)]
            print(k, "huge=" + huge, ncg, "cgroups", mib, "MiB:", " ".join(f"{sum(x[i::2]) / len(x[i::2]):.1f} ms to {'ny'[i]}" for i in (0, 1)), f"n={len(x)}", flush=True)
    OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))


if __name__ == "__main__":
    main()
