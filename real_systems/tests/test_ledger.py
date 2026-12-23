import numpy as np

from experiments.redis.ghost import LFU, LRU, Ghost
from experiments.redis.ledger import Ledger


def test_ghost_size_hits_and_switch():
    g = Ghost(100, LRU, 1000, 1)
    assert g.run(np.arange(100), 0, 1000) == (100, 100) and len(g) == 100
    assert g.run(np.arange(100), 1, 1000) == (0, 100)
    assert g.run(np.arange(200, 260), 2, 1000)[0] == 60 and len(g) == 100
    g.switch(LFU, 3)
    g.set_capacity(40, 3)
    assert len(g) == 40


def test_lru_keeps_recent_and_lfu_keeps_frequent():
    hot = np.arange(50)
    scan = np.arange(1000, 6000)
    miss = {}
    for p in (LRU, LFU):
        g = Ghost(200, p, 6000, 1)
        for t in range(50):
            g.run(hot, t, 1000)
        g.run(scan, 50, 1000)
        miss[p] = g.run(hot, 56, 1000)[0]
    assert miss[LFU] < 5 and miss[LRU] > 45


def drive(c, cost, keys=1000, n=20):
    """Windows whose two caches miss `cost[policy]` times; returns the policies chosen."""
    out, rows = [c.decide(0, [])], []
    for w in range(1, n):
        rows.append({"keys": keys, "evicted_keys": 1})
        c.saved, c.now = cost[c.cur] - cost[1 - c.cur], float(w)
        out.append(c.decide(w, rows))
    return out


def test_ledger_waits_for_the_price_and_stays():
    c = Ledger("allkeys-lfu", 5000, 1000, price=0.1)
    p = drive(c, {LRU: 30, LFU: 60})                 # saves 30 a window, price 100: switch after the fourth
    assert p[:4] == ["allkeys-lfu"] * 4 and p[4:] == ["allkeys-lru"] * 16
    assert set(drive(Ledger("allkeys-lfu", 5000, 1000), {LRU: 60, LFU: 30})) == {"allkeys-lfu"}
