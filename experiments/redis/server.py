"""Start and stop a private redis-server for one run."""
import socket
import subprocess
import time
from pathlib import Path

import redis

from ..common.metadata import REPO

BUILDS = REPO / "experiments" / "redis" / "build"


def binary(variant):
    name = "valkey-server" if variant.startswith("valkey") else "redis-server"
    p = BUILDS / variant / "src" / name
    if not p.exists():
        raise FileNotFoundError(f"{p} missing; run experiments/redis/build.sh {variant}")
    return p


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class RedisServer:
    """A redis-server with persistence off, bound to localhost, logging into run_dir.

    settings: dict of config directives passed on the command line (e.g. maxmemory-policy)."""

    def __init__(self, variant, run_dir, settings, name="server"):
        self.variant = variant
        self.run_dir = Path(run_dir)
        self.settings = dict(settings)
        self.name = name
        self.port = free_port()
        self.proc = None

    def __enter__(self):
        args = [str(binary(self.variant)),
                "--port", str(self.port), "--bind", "127.0.0.1",
                "--save", "", "--appendonly", "no",
                "--dir", str(self.run_dir),
                "--logfile", str(self.run_dir / f"{self.name}.server.log"),
                "--daemonize", "no"]
        for k, v in self.settings.items():
            args += [f"--{k}", str(v)]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.client = redis.Redis(port=self.port, decode_responses=False)
        for _ in range(200):
            try:
                if self.client.ping():
                    break
            except redis.ConnectionError:
                time.sleep(0.05)
        else:
            self.proc.kill()
            raise RuntimeError("redis-server did not start; see server log")
        return self

    def __exit__(self, *exc):
        try:
            self.client.shutdown(nosave=True)
        except Exception:  # noqa: BLE001 - shutdown closes the connection
            pass
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()

    def info(self):
        return {k: (v if isinstance(v, (int, float, str)) else str(v))
                for k, v in self.client.info("all").items()}
