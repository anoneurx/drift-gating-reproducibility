"""Run metadata recorded with every result: code version, software versions, hardware, seeds."""
import datetime
import hashlib
import json
import os
import platform
import shlex
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _run(cmd, cwd=REPO):
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False).stdout.strip()
    except FileNotFoundError:
        return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def _mem_total_kib():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1])
    except OSError:
        pass
    return None


def redis_build_info(build_dir):
    """Version, tarball hash and patch hash of a build made by experiments/redis/build.sh."""
    build_dir = Path(build_dir)
    info = {"build_dir": str(build_dir)}
    server = build_dir / "src" / ("valkey-server" if build_dir.name.startswith("valkey") else "redis-server")
    info["redis_server_version"] = _run([str(server), "--version"])
    for name in ("TARBALL_SHA256", "PATCH_SHA256"):
        p = build_dir / name
        info[name.lower()] = p.read_text().strip() if p.exists() else None
    info["redis_server_binary_sha256"] = sha256_file(server)
    return info


def collect(seeds=None, extra=None):
    meta = {
        "utc_start": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "command_line": " ".join(shlex.quote(a) for a in sys.argv),
        "cwd": os.getcwd(),
        "repo_commit": _run(["git", "rev-parse", "HEAD"]),
        "repo_dirty_stat": _run(["git", "status", "--porcelain"]),
        "python": sys.version,
        "host_kernel": platform.release(),
        "host": platform.node(),
        "cpu_model": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "mem_total_kib": _mem_total_kib(),
        "seeds": seeds,
    }
    try:
        from importlib.metadata import version
        meta["python_packages"] = {p: version(p) for p in ("numpy", "scipy", "redis", "PyYAML")}
    except Exception as e:  # noqa: BLE001
        meta["python_packages"] = f"unavailable: {e}"
    if extra:
        meta.update(extra)
    return meta


def write(path, meta):
    Path(path).write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
