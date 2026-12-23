"""Paced cache-aside replay for R5c and R5d: as replay.py, but one script call handles up to
`per_call` keys in order, which cuts the client's cost enough to hold higher request rates. Redis
evicts before each call, so the memory limit can be exceeded by at most per_call inserts."""
import time

import numpy as np

from .replay import Online, Schedule, Shadow, Static, SwitchAt  # noqa: F401 (controllers)
from .server import RedisServer

BATCH = ("local h = 0 for i = 1, #KEYS do "
         "if redis.call('GET', KEYS[i]) then h = h + 1 else redis.call('SET', KEYS[i], ARGV[1]) end "
         "end return h")


class Probe:
    """Scheduled probing (hill climbing between two policies). Every `period` windows it runs the
    other policy for `probe` windows, then keeps the policy whose last `probe` windows had the lower
    mean miss ratio. It therefore switches on every workload."""

    def __init__(self, start, other, warmup=5, period=10, probe=2):
        self.cur, self.alt, self.warmup, self.period, self.probe = start, other, warmup, period, probe
        self.phase_end = None
        self.before = None
        self.next_probe = warmup + period

    def decide(self, w, history):
        if self.phase_end is not None and w == self.phase_end:
            trial = np.mean([r["miss_ratio"] for r in history[-self.probe:]])
            if trial >= self.before:
                self.cur, self.alt = self.alt, self.cur  # go back
            self.phase_end = None
            self.next_probe = w + self.period
        elif self.phase_end is None and w >= self.next_probe:
            self.before = np.mean([r["miss_ratio"] for r in history[-self.probe:]])
            self.cur, self.alt = self.alt, self.cur
            self.phase_end = w + self.probe
        return self.cur


def replay(*, variant, run_dir, name, settings, controller, window_keys, n_windows, rate, batch, per_call,
           value_bytes):
    value = b"x" * value_bytes
    cur = controller.decide(0, [])
    rows, switches = [], []
    with RedisServer(variant, run_dir, dict(settings, **{"maxmemory-policy": cur}), name=name) as srv:
        r = srv.client
        sha = r.script_load(BATCH)
        t_next = time.time()
        evicted = 0
        for w in range(n_windows):
            want = controller.decide(w, rows) if w else cur
            if want != cur:
                t0 = time.time()
                r.config_set("maxmemory-policy", want)
                rtt = time.time() - t0
                st = r.info("stats")
                switches.append({"window": w, "from": cur, "to": want, "t_unix": t0, "config_set_rtt_s": rtt,
                                 "lru_translate_usec": int(st.get("lru_translate_usec", -1)),
                                 "lru_translate_objects": int(st.get("lru_translate_objects", -1))})
                cur = want
            ids = window_keys(w)
            keys = [b"k:%d" % k for k in ids.tolist()]
            n, hits, rtts, t_win = len(keys), 0, [], time.time()
            for b in range(0, n, batch):
                now = time.time()
                if t_next > now:
                    time.sleep(t_next - now)
                p = r.pipeline(transaction=False)
                for c in range(b, min(b + batch, n), per_call):
                    ks = keys[c:min(c + per_call, b + batch, n)]
                    p.evalsha(sha, len(ks), *ks, value)
                tb = time.time()
                hits += sum(p.execute())
                rtts.append(time.time() - tb)
                t_next += min(batch, n - b) / rate
            el = time.time() - t_win
            ev = r.info("stats")["evicted_keys"]
            rows.append({"window": w, "policy": cur, "requests": n, "misses": n - hits, "miss_ratio": (n - hits) / n,
                         "elapsed_s": el, "achieved_rps": n / el, "batch_rtt_p99_ms": float(np.percentile(rtts, 99) * 1e3),
                         "evicted_keys": ev - evicted, "keys": r.dbsize(),
                         "used_memory": r.info("memory")["used_memory"], "t_end_unix": time.time()})
            evicted = ev
            if hasattr(controller, "observe"):
                controller.observe(ids, time.time())
    return rows, switches
