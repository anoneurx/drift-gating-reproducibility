"""Two helpers of the trace experiments."""
import numpy as np

from .server import RedisServer

LRU = "allkeys-lru"


def dense(x):
    return np.unique(x, return_inverse=True)[1].astype(np.int64)


def fit_memory(cap, cfg, run_dir, name, base, per_key):
    """maxmemory for which the server holds cap keys (within 1%): fill it with twice as many, count, correct."""
    mm = int(base + cap * per_key)
    for _ in range(6):
        with RedisServer("stock", run_dir, dict(cfg["server"], **{"maxmemory": mm, "maxmemory-policy": LRU}), name=name) as srv:
            for i in range(0, 2 * cap + 2000, 1000):
                p = srv.client.pipeline(transaction=False)
                for k in range(i, i + 1000):
                    p.set(b"k:%d" % k, b"x" * cfg["value_bytes"])
                p.execute()
            got = srv.client.dbsize()
        if abs(got - cap) <= 0.01 * cap:
            break
        mm += int((cap - got) * per_key)
    return mm, got
