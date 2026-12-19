"""Paced cache-aside replay against one Redis server, with a per-window policy controller.

Used by R2 and R3. (R1 step 3 has its own, simpler loop in r1_eviction.py, fixed before its run.)
Each request: GET key; on a miss SET it (one server-side script, as in r1_eviction.py).
"""
import multiprocessing as mp
import time

import numpy as np
import redis

from .server import RedisServer

GET_OR_SET = ("local v = redis.call('GET', KEYS[1]) "
              "if v then return 1 end "
              "redis.call('SET', KEYS[1], ARGV[1]) return 0")


# ---------------------------------------------------------------- controllers
class Static:
    def __init__(self, policy):
        self.policy = policy

    def decide(self, w, history):
        return self.policy


class SwitchAt:
    def __init__(self, before, after, at_window):
        self.before, self.after, self.at = before, after, at_window

    def decide(self, w, history):
        return self.after if w >= self.at else self.before


class Schedule:
    """Oracle: a fixed policy per window."""

    def __init__(self, per_window):
        self.per_window = list(per_window)

    def decide(self, w, history):
        return self.per_window[w]


class Online:
    """Window-level controller, parameters fixed in config before any run.

    After each window (from `warmup` on) it compares the last window's miss ratio under the current
    policy with the most recent window miss ratio observed under the other policy, and switches when
    current > (1 + hysteresis) * other, at most once per `cooldown` windows. Before the other policy
    has been observed, it switches when the miss ratio rose by more than the hysteresis relative to
    the previous window."""

    def __init__(self, start, other, warmup, hysteresis, cooldown):
        self.cur, self.alt = start, other
        self.warmup, self.h, self.cooldown = warmup, hysteresis, cooldown
        self.last_mr = {}
        self.last_switch = -10 ** 9

    def decide(self, w, history):
        if history:
            mr = history[-1]["miss_ratio"]
            self.last_mr[history[-1]["policy"]] = mr
            if w >= self.warmup and w - self.last_switch >= self.cooldown:
                other = self.last_mr.get(self.alt)
                prev = history[-2]["miss_ratio"] if len(history) >= 2 else None
                trigger = (mr > (1 + self.h) * other) if other is not None else \
                          (prev is not None and mr > (1 + self.h) * prev)
                if trigger:
                    self.cur, self.alt = self.alt, self.cur
                    self.last_switch = w
        return self.cur


# ---------------------------------------------------------------- latency prober
def _prober(port, keys, rate, t_start, t_stop, out_q):
    r = redis.Redis(port=port)
    rng = np.random.default_rng(12345)
    samples = []
    while time.time() < t_start:
        time.sleep(0.001)
    nxt = time.time()
    while time.time() < t_stop:
        k = keys[rng.integers(0, len(keys))]
        t0 = time.time()
        r.get(f"k:{k}")
        samples.append((t0, time.time() - t0))
        nxt += 1.0 / rate
        d = nxt - time.time()
        if d > 0:
            time.sleep(d)
    out_q.put(samples)


# ---------------------------------------------------------------- engine
def replay(*, variant, run_dir, name, settings, controller, window_keys, n_windows, rate, batch,
           value_bytes, probe=None):
    """window_keys(w) -> array of key ids for window w.
    probe: None or dict(window=w, rate=r, keys=array, before_s=..., after_s=...): a separate
    process issues single GETs from before_s seconds before window w starts until after_s after.
    Returns (window rows, switch events, probe samples)."""
    value = b"x" * value_bytes
    first = controller.decide(0, [])
    settings = dict(settings, **{"maxmemory-policy": first})
    rows, switches, samples = [], [], []
    with RedisServer(variant, run_dir, settings, name=name) as srv:
        r = srv.client
        sha = r.script_load(GET_OR_SET)
        cur = first
        t_next = time.time()
        proc = q = None
        evicted_prev = 0
        for w in range(n_windows):
            want = controller.decide(w, rows) if w > 0 else first
            if probe and w == probe["window"] - 1:
                q = mp.Queue()
                t_sw_est = time.time() + n_win_seconds(window_keys, w, rate)
                proc = mp.Process(target=_prober, args=(srv.port, list(probe["keys"]), probe["rate"],
                                                        t_sw_est - probe["before_s"],
                                                        t_sw_est + probe["after_s"], q))
                proc.start()
            if want != cur:
                mem0 = r.info("memory")["used_memory"]
                t0 = time.time()
                r.config_set("maxmemory-policy", want)
                t1 = time.time()
                st = r.info("stats")
                switches.append({"window": w, "from": cur, "to": want, "t_unix": t0,
                                 "config_set_rtt_s": t1 - t0,
                                 "lru_translate_usec": int(st.get("lru_translate_usec", -1)),
                                 "lru_translate_objects": int(st.get("lru_translate_objects", -1)),
                                 "used_memory_before": mem0,
                                 "used_memory_after": r.info("memory")["used_memory"]})
                cur = want
            keys = window_keys(w)
            n = len(keys)
            hits = 0
            rtts = []
            t_win = time.time()
            for b in range(0, n, batch):
                now = time.time()
                if t_next > now:
                    time.sleep(t_next - now)
                p = r.pipeline(transaction=False)
                for k in keys[b:b + batch]:
                    p.evalsha(sha, 1, f"k:{k}", value)
                tb = time.time()
                hits += sum(p.execute())
                rtts.append(time.time() - tb)
                t_next += min(batch, n - b) / rate
            elapsed = time.time() - t_win
            st = r.info("stats")
            rows.append({"window": w, "policy": cur, "requests": n, "misses": n - hits,
                         "miss_ratio": (n - hits) / n if n else float("nan"),
                         "elapsed_s": elapsed, "achieved_rps": n / elapsed,
                         "batch_rtt_p50_ms": float(np.percentile(rtts, 50) * 1e3),
                         "batch_rtt_p99_ms": float(np.percentile(rtts, 99) * 1e3),
                         "evicted_keys": st["evicted_keys"] - evicted_prev,
                         "lru_translate_lazy_conversions": int(st.get("lru_translate_lazy_conversions", -1)),
                         "used_memory": r.info("memory")["used_memory"], "t_end_unix": time.time()})
            evicted_prev = st["evicted_keys"]
            if proc is not None and w == probe["window"]:
                samples = q.get(timeout=probe["after_s"] + 60)  # drain before join
                proc.join(timeout=30)
                proc = None
    return rows, switches, samples


def n_win_seconds(window_keys, w, rate):
    return len(window_keys(w)) / rate


def calibrate_maxmemory(variant, run_dir, n_keys, value_bytes, settings):
    """Bytes of maxmemory that hold about n_keys keys of value_bytes on this build: empty
    used_memory plus n_keys times the measured per-key cost (from 20,000 keys)."""
    probe_n = 20000
    with RedisServer(variant, run_dir, dict(settings, **{"maxmemory": 0}), name="calibrate") as srv:
        r = srv.client
        base = r.info("memory")["used_memory"]
        p = r.pipeline(transaction=False)
        for i in range(probe_n):
            p.set(f"k:{i}", b"x" * value_bytes)
            if i % 1000 == 999:
                p.execute()
        p.execute()
        per_key = (r.info("memory")["used_memory"] - base) / probe_n
    return int(base + n_keys * per_key), per_key, base
