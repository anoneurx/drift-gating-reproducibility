"""The R6 controller. Two small caches without values, one per policy, follow one eighth of the keys
(chosen by hash) at one eighth of the server's size. They behave like Redis: sampled eviction with a
pool, the same clocks. After every window the controller adds the misses that the other policy would
have saved to an account, which cannot fall below zero, and switches when the account exceeds a fixed
share of the number of cached keys, the price of refilling that share after a switch.

The size comes from the server: until it starts evicting the small caches are unlimited, afterwards they
follow its key count. Parameters were chosen on the R5d traces and on the full-length versions of the four
MSR traces in R5d (docs/PLAN_R6.md)."""
from .ghost import LFU, LRU, Ghost

NAMES = {"allkeys-lru": LRU, "allkeys-lfu": LFU}
POLICY = {v: k for k, v in NAMES.items()}


class Ledger:
    def __init__(self, start, n_ids, rate, sample=8, price=0.1, seed=0):
        self.cur, self.rate, self.sample, self.price = NAMES[start], rate, sample, price
        self.g = [Ghost(n_ids, p, n_ids, seed * 2 + p) for p in (LRU, LFU)]
        self.account, self.full, self.saved, self.log = 0.0, False, None, []

    def observe(self, ids, now):
        t0 = now - len(ids) / self.rate
        m = [g.run(ids, t0, self.rate, self.sample)[0] * self.sample for g in self.g]
        self.saved = m[self.cur] - m[1 - self.cur]
        self.log.append(m)
        self.now = now

    def decide(self, w, rows):
        if self.saved is None:
            return POLICY[self.cur]
        keys = rows[-1]["keys"]
        self.full |= rows[-1]["evicted_keys"] > 0
        if self.full:
            for g in self.g:
                g.set_capacity(max(1, round(keys / self.sample)), self.now)
            self.account = max(0.0, self.account + self.saved)
            if self.account > self.price * keys:
                self.cur, self.account = 1 - self.cur, 0.0
        self.saved = None
        return POLICY[self.cur]
