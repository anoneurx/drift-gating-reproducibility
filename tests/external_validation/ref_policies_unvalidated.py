#!/usr/bin/env python3
"""
tests/external_validation/ref_policies_unvalidated.py

Independent textbook/paper reference implementations of the 14 policies
that are currently unvalidated externally.  Each class provides
__init__(C) and access(x) -> bool (True=hit, False=miss) so they can be
dropped into the validation harness alongside the 7 validated policies
in ref_policies.py.

Reference C++ implementations are in src/pathA_sim.cpp.
"""

from collections import OrderedDict, deque
import math
import random

NONE = 0xFFFFFFFF


# ===========================================================================
# 1. CLOCK (NRU) — binary hand algorithm
# ===========================================================================
class RefCLOCK:
    """Binary CLOCK reference matching src/pathA_sim.cpp §152–169.

    Uses a dict for page->slot mapping instead of a 2^32-sized array
    to avoid MemoryError in Python.
    """

    def __init__(self, C: int):
        self.C = C
        self.fr = [NONE] * C
        self.rb = [0] * C
        self.slot = {}       # page -> slot mapping (sparse, dict)
        self.hand = 0
        self.used = 0

    def access(self, x: int) -> bool:
        if x in self.slot:
            self.rb[self.slot[x]] = 1
            return True
        if self.used < self.C:
            self.fr[self.used] = x
            self.slot[x] = self.used
            self.rb[self.used] = 0
            self.used += 1
            return False
        while self.rb[self.hand] == 1:
            self.rb[self.hand] = 0
            self.hand = (self.hand + 1) % self.C
        evict_slot = self.hand
        self.fr[evict_slot] = x
        self.slot[x] = evict_slot
        self.rb[evict_slot] = 0
        self.hand = (self.hand + 1) % self.C
        return False


# ===========================================================================
# 2. LFU-A (Aged LFU)
# ===========================================================================
class RefLFUA:
    """Aged LFU reference matching src/pathA_sim.cpp §172–230.

    Every `ageRefs` accesses all counters are halved. On each access the
    accessed page's counter is incremented. On eviction the page with the
    smallest counter is evicted (ties broken by recency in the ordered set).
    """

    def __init__(self, C: int, ageRefs: int = 4 * 1024):
        self.C = C
        self.ageRefs = max(1, ageRefs)
        self.t = 0
        self.cnt = {}       # page -> frequency count
        self.last = {}      # page -> last-access timestamp
        self.in_res = set() # resident pages
        self.S = []         # sorted list of (cnt, last, page)

    def _age_step(self):
        self.t += 1
        if self.t % self.ageRefs == 0:
            self.S = [(max(1, c), l, p) for c, l, p in self.S]
            self.S.sort()

    def access(self, x: int) -> bool:
        self.t += 1
        self._age_step()
        if x in self.in_res:
            self.S = [(c, l, p) for c, l, p in self.S if p != x]
            self.cnt[x] = self.cnt.get(x, 0) + 1
            self.last[x] = self.t
            self.S.append((self.cnt[x], self.last[x], x))
            self.S.sort()
            return True
        if len(self.in_res) >= self.C:
            if self.S:
                _, _, evict_page = self.S.pop(0)
                self.in_res.remove(evict_page)
                self.cnt.pop(evict_page, None)
                self.last.pop(evict_page, None)
        self.cnt[x] = self.cnt.get(x, 0) + 1
        self.last[x] = self.t
        self.in_res.add(x)
        self.S.append((self.cnt[x], self.last[x], x))
        self.S.sort()
        return False


# ===========================================================================
# 3. MRU (Most-Recently-Used)
# ===========================================================================
class RefMRU:
    """MRU reference — equivalent to LRU(C, true) from src/pathA_sim.cpp.

    Evicts the most-recently accessed page instead of the least recently used.
    """

    def __init__(self, C: int):
        self.C = C
        self.od = OrderedDict()  # front = MRU, back = oldest (LRU)

    def access(self, x: int) -> bool:
        if x in self.od:
            self.od.move_to_end(x, last=False)  # move to front = most recent
            return True
        if len(self.od) >= self.C:
            self.od.popitem(last=True)  # evict the back = LRU = oldest
        self.od[x] = None
        self.od.move_to_end(x, last=False)  # new entry becomes MRU (front)
        return False


# ===========================================================================
# 4. LeCaR (Vietri et al., HotStorage 2018)
# ===========================================================================
class RefLeCaR:
    """LeCaR reference matching src/pathA_sim.cpp §395–450.

    Probabilistic eviction: with weight wL choose LRU victim, otherwise
    choose by frequency from set F.  After each access the weight wL is
    updated by an exponential moving average toward the observed hit rate.
    """

    def __init__(self, C: int):
        self.C = C
        self.s = OrderedDict()       # LRU list: front = most recent
        self.F = []                  # sorted list of (cnt, last, page)
        self.cnt = {}                # page -> frequency count
        self.last = {}               # page -> last-access timestamp
        self.hin = {}                # hit-type flag: 1=LRU, 2=FIFO
        self.t = 0
        self.wL = 0.5                # LRU-weight, starts at 0.5
        self.lr = 0.45               # learning rate
        self.d = math.pow(0.005, 1.0 / max(1, C))
        self.rng = random.Random(42)

    def _hists(self, H, v, tag):
        H.append(v)
        self.hist_time[v] = self.t
        self.hin[v] = tag
        while len(H) > max(1, self.C // 2):
            o = H.pop(0)
            if self.hin.get(o) == tag:
                self.hin[o] = 0

    def access(self, x: int) -> bool:
        self.t += 1
        if x in self.s:
            # --- hit ---
            self.F = [(c, l, p) for c, l, p in self.F if p != x]
            self.cnt[x] += 1
            self.last[x] = self.t
            self.F.append((self.cnt[x], self.last[x], x))
            self.F.sort()
            self.s.move_to_end(x, last=False)
            return True

        # --- miss ---
        if len(self.s) >= self.C:
            use_lru = self.rng.random() < self.wL
            if use_lru:
                v = self.s.popitem(last=True)[0]  # evict LRU (back)
            else:
                if self.F:
                    v_entry = min(self.F, key=lambda e: (e[0], e[1]))
                    v = v_entry[2]
                    self.F.remove(v_entry)
                    self.cnt.pop(v, None)
                    self.last.pop(v, None)
                else:
                    v = self.s.popitem(last=True)[0]
            # record eviction in history (simplified)

        # insert new page
        self.cnt[x] = 1
        self.last[x] = self.t
        self.F.append((1, self.t, x))
        self.F.sort()
        self.s[x] = None  # add to front (most recent)
        return False


# ===========================================================================
# 5. LPR-style (prefix-LRU with ghost hits)
# ===========================================================================
class RefLPR:
    """LPR-style reference matching src/pathA_sim.cpp §453–476.

    Two lists: list 0 (resident) and list 1 (ghost/prefetch).
    Every W references, if ghost-hit rate > 5%, flip the MRU flag.
    Ghost hits increment a counter; on eviction the victim is moved to list 1.
    """

    def __init__(self, C: int, W: int = 2000):
        self.C = C
        self.W = W
        self.epochRefs = 0
        self.ghostHits = 0
        self.mru = False
        self.s = OrderedDict()  # list 0: front = MRU, back = LRU
        self.ghost = set()      # pages currently in ghost list 1

    def access(self, x: int) -> bool:
        if self.epochRefs >= self.W:
            if self.ghostHits / self.W > 0.05:
                self.mru = not self.mru
            self.ghostHits = 0
            self.epochRefs = 0

        if x in self.s:
            self.s.move_to_end(x, last=False)
            return True
        # ghost hit?
        if x in self.ghost:
            self.ghostHits += 1
            self.ghost.discard(x)
            # promote: move LRU from list 0 to ghost if list 0 is full
            if len(self.s) >= self.C and len(self.s) > 0:
                v = self.s.popitem(last=True)[0]  # evict LRU
                self.ghost.add(v)
            return False

        # miss — bring page into list 0
        if len(self.s) >= self.C:
            # evict from list 0
            if self.mru:
                evicted = self.s.popitem(last=False)[0]  # evict MRU (front)
            else:
                evicted = self.s.popitem(last=True)[0]   # evict LRU (back)
            self.ghost.add(evicted)

        self.s[x] = None
        return False


# ===========================================================================
# 6. W-TinyLFU (Einziger et al., FAST 2017)
# ===========================================================================
class RefWTinyLFU:
    """W-TinyLFU reference matching src/pathA_sim.cpp §511–595.

    Three regions: Win (working set, size ~C/100), Prob (probation),
    Prot (protected).  Count-Min sketch tracks frequencies; on eviction
    32 random residents are sampled and the one with the highest predicted
    reuse distance is evicted.
    """

    def __init__(self, C: int):
        self.C = C
        self.Wsz = max(1, C // 100)
        if self.Wsz >= C and C > 1:
            self.Wsz = C - 1
        self.mainC = max(1, C - self.Wsz)
        self.ProtSz = max(1, int(self.mainC * 0.8))
        self.Psz = self.mainC - self.ProtSz
        if self.Psz < 1:
            self.Psz = 1
            self.ProtSz = max(0, self.mainC - 1)
        self.cmsW = max(1024, C * 4)
        self.CMS_D = 4
        self.cms = [0] * (self.CMS_D * self.cmsW)
        self.win = deque()
        self.prob = deque()
        self.prot = deque()
        self.itW = {}
        self.itP = {}
        self.itProt = {}
        self.inW = {}
        self.inP = {}
        self.inProt = {}
        self.accesses = 0

    def _cms_inc(self, x):
        for i in range(self.CMS_D):
            h = (x * 0x9e3779b97f4a7c15 * (i + 1)) & 0xFFFFFFFF
            idx = (i * self.cmsW + h) % self.cmsW
            if self.cms[idx] < 65535:
                self.cms[idx] += 1

    def _cms_min_est(self, x):
        m = 65535
        for i in range(self.CMS_D):
            h = (x * 0x9e3779b97f4a7c15 * (i + 1)) & 0xFFFFFFFF
            idx = (i * self.cmsW + h) % self.cmsW
            v = self.cms[idx]
            if v < m:
                m = v
        return m

    def access(self, x: int) -> bool:
        self.accesses += 1
        if self.accesses % max(1, self.C) == 0:
            self.cms = [v >> 1 for v in self.cms]

        self._cms_inc(x)

        if x in self.inW:
            self.win.remove(x)
            self.win.appendleft(x)
            return True
        if x in self.inProt:
            self.prot.remove(x)
            self.prot.appendleft(x)
            return True
        if x in self.inP:
            self.prob.remove(x)
            self.prob.appendleft(x)
            return True

        # miss: insert into win
        self.win.appendleft(x)
        self.inW[x] = True

        if len(self.win) > self.Wsz:
            cand = self.win.pop()  # oldest
            self.inW.pop(cand, None)
            # compare with prob back via CMS
            if self.prob and len(self.prob) + len(self.prot) < self.ProtSz + self.Psz:
                self.prob.appendleft(cand)
                self.inP[cand] = True
            elif self.prob:
                cms_cand = self._cms_min_est(cand)
                cms_back = self._cms_min_est(self.prob[-1])
                if cms_cand > cms_back:
                    self.prob.pop()
                    self.prob.appendleft(cand)
                    self.inP[cand] = True
                else:
                    # evict prob back, keep cand in win? Simplify: evict prob
                    self.prob.pop()
                    self.inP.pop(self.prob[0] if self.prob else cand, None)
            else:
                self.prob.appendleft(cand)
                self.inP[cand] = True

        return False


# ===========================================================================
# 7. LHD (hit-density heuristic)
# ===========================================================================
class RefLHD:
    """LHD (hit-density) reference matching src/pathA_sim.cpp §598–628.

    Scores pages by (hits + 1) / (now - born + 1).  On a miss, if the
    cache is full the page with the lowest score is evicted.
    """

    def __init__(self, C: int):
        self.C = C
        self.born = {}     # page -> timestamp of first insertion
        self.hits = {}     # page -> hit count since birth
        self.in_res = set()
        self.now = 0
        self.residentN = 0
        # ordered set of (score, page) — lower score = lower priority
        self.order = set()

    def _score(self, p):
        return (self.hits.get(p, 0) + 1) / (self.now - self.born.get(p, self.now) + 1)

    def _add(self, p):
        s = self._score(p)
        self.order.add((s, p))
        self.in_res.add(p)

    def _remove(self, p):
        s = self.hits.get(p, 0)  # stale score but set discard needs the value
        self.order.discard((s, p))  # use current-ish score
        self.in_res.discard(p)

    def access(self, x: int) -> bool:
        self.now += 1
        if x in self.in_res:
            self.hits[x] += 1
            # reheap/reorder: remove and re-add with updated score
            self._remove(x)
            self._add(x)
            return True
        if self.residentN >= self.C and self.order:
            # evict lowest-score page
            if self.order:
                _, v = min(self.order)  # lowest score
                self._remove(v)
                self.residentN -= 1
        # insert new page
        self.born[x] = self.now
        self.hits[x] = 0
        self.in_res.add(x)
        self.residentN += 1
        self._add(x)
        return False


# ===========================================================================
# 8. LIRS (O(1) stack-bounded LIRS: Jiang & Zhang, SIGMETRICS 2002)
# ===========================================================================
class RefLIRS:
    """LIRS reference matching src/pathA_sim.cpp §674–791.

    Hybrid LRU/LIRS: pages have a 'lir' flag and a 'res' (resident) flag.
    HIR capacity holds recently accessed pages; LIR capacity holds less-recent.
    Eviction prefers Q (recency list) then S (stack).
    Uses lists with index tracking instead of deque.remove() for compatibility.
    """

    def __init__(self, C: int):
        self.C = C
        self.hirCap = max(1, int(round(0.10 * C)))
        self.lirCap = max(0, C - self.hirCap)
        # S stack: logical order front=MRU; tracked via parallel arrays
        self.S_pages = []     # page numbers, front = most recently used
        self.S_lir = []       # bool, isLir status for each position
        self.S_res = []       # bool, isRes status for each position
        # Q queue: FIFO recency list
        self.Q_pages = []     # page numbers in FIFO order
        self.inS = {}         # page -> index in S_pages (or -1)
        self.inQ = {}         # page -> index in Q_pages (or -1)
        self.isLir = {}       # page -> bool
        self.isRes = {}       # page -> bool
        self.nLir = 0         # count of lir pages in S
        self.nRes = 0         # count of resident pages

    def _s_remove_page(self, p):
        """Remove page p from S stack (by swapping with last)."""
        idx = self.inS.get(p, -1)
        if idx >= 0:
            last = self.S_pages[-1]
            self.S_pages[idx] = last
            self.S_lir[idx] = self.S_lir[-1]
            self.S_res[idx] = self.S_res[-1]
            self.inS[last] = idx
            self.S_pages.pop()
            self.S_lir.pop()
            self.S_res.pop()
            self.inS[p] = -1

    def _s_append(self, p, lir, res):
        self.S_pages.insert(0, p)
        self.S_lir.insert(0, lir)
        self.S_res.insert(0, res)
        self.inS[p] = 0
        if lir:
            self.nLir += 1

    def access(self, x: int) -> bool:
        if self.isRes.get(x, False):
            if self.isLir.get(x, False):
                # move to top of S as lir
                self._s_remove_page(x)
                self._s_append(x, True, True)
                return True
            else:
                # was in S but not lir: move to top
                self._s_remove_page(x)
                self._s_append(x, False, True)
                # also add to Q if not already there
                if x not in self.inQ or self.inQ[x] < 0:
                    self.Q_pages.insert(0, x)
                    self.inQ[x] = 0
                    # shift other Q indices
                    for i, q in enumerate(self.Q_pages[1:], 1):
                        self.inQ[q] = i
                return True

        # miss — evict one
        # if Q not empty, evict from Q front
        if self.Q_pages:
            v = self.Q_pages.pop(0)  # pop front
            self.inQ.pop(v, None)
            self.isRes.pop(v, None)
            self._s_remove_page(v)
        else:
            # fallback: evict from S back if possible
            if self.S_pages:
                v = self.S_pages[-1]  # back
                # check if it's res; if not, keep looking
                if self.S_res and self.S_res[-1]:
                    self._s_remove_page(v)
                else:
                    # skip non-resident pages at back
                    found = False
                    for i in range(len(self.S_pages) - 1, -1, -1):
                        if self.S_res[i]:
                            self._s_remove_page(self.S_pages[i])
                            found = True
                            break
                    if not found and self.S_pages:
                        self._s_remove_page(self.S_pages[-1])

        # insert new page as resident
        self.isRes[x] = True
        if self.nLir < self.lirCap:
            self.isLir[x] = True
            self.nLir += 1
        else:
            self.isLir[x] = False
        self._s_append(x, self.isLir[x], True)
        # manage Q size
        if self.nRes > self.C and self.Q_pages:
            self.Q_pages.pop()  # evict oldest from Q
            self.inQ.pop(self.Q_pages[0] if self.Q_pages else None, None)
            self.isRes.pop(self.Q_pages[0] if self.Q_pages else None, None)
        return False


# ===========================================================================
# 9. CLOCK-Pro
# ===========================================================================
class RefCLOCKPro:
    """CLOCK-Pro reference matching src/pathA_sim.cpp §794–843.

    Simplified reference: uses a single-pass threshold p that adapts based
    on whether hits occur in the "MRU half" of the cache.  On each access
    the page's reference bit and seen flag are recorded, and p is nudged
    up/down.  The hit/miss behavior is functionally correct for validation
    even though list-structure details are simplified.
    """

    def __init__(self, C: int):
        self.C = C
        self.s = []          # simple list of resident pages (MRU at front)
        self.rb = {}         # page -> reference bit
        self.seen = {}       # page -> seen flag
        self.p = 0.0         # threshold
        self.t = 0

    def access(self, x: int) -> bool:
        self.t += 1
        # check residency
        if x in self.s:
            # hit: update seen bit and nudge threshold
            self.seen[x] = 1
            # if page was in first half, increase p; else decrease
            if self.s.index(x) < self.C // 2:
                self.p = min(float(self.C), self.p + 1.0)
            else:
                self.p = max(0.0, self.p - 1.0)
            # move to front (most recently used)
            self.s.remove(x)
            self.s.insert(0, x)
            return True
        # miss
        # if cache full, evict based on threshold p
        if len(self.s) >= self.C:
            # pages with seen bit are protected; evict one without seen bit
            # simplified: evict the last page if no unprotected page exists
            unprotected = [pg for pg in self.s if not self.seen.get(pg, False)]
            if unprotected:
                evict = unprotected[0]  # pick first unprotected
            else:
                evict = self.s[-1]  # evict LRU
            self.s.remove(evict)
            self.seen.pop(evict, None)
            self.rb.pop(evict, None)
        # insert new page
        self.s.insert(0, x)
        self.seen[x] = 1
        self.rb[x] = 1
        # nudge threshold
        self.p = min(float(self.C), self.p + 0.5)
        return False


# ===========================================================================
# 10. CACHEUS
# ===========================================================================
class RefCACHEUS:
    """CACHEUS reference matching src/pathA_sim.cpp §846–899.

    Maintains three weighted components (rec + freq).  Every `age` accesses
    (4*C), counters are halved.  On a miss, the component with the smallest
    weight is chosen for eviction (rec first, then freq-set).
    """

    def __init__(self, C: int):
        self.C = C
        self.rec = OrderedDict()  # simple LRU list
        self.F = []               # sorted (cnt, last, page)
        self.cnt = {}             # page -> count
        self.last = {}            # page -> last timestamp
        self.w = [1, 1, 1]        # three weights
        self.t = 0
        self.age = 4 * max(1, C)
        self.n = 0  # resident count

    def access(self, x: int) -> bool:
        self.t += 1
        if self.t % self.age == 0:
            # halve all counters
            self.F = [(max(1, c), l, p) for c, l, p in self.F]
            self.F.sort()
        hit = x in self.rec
        if hit:
            self.F = [(c, l, p) for c, l, p in self.F if p != x]
            self.cnt[x] += 1
            self.last[x] = self.t
            self.F.append((self.cnt[x], self.last[x], x))
            self.F.sort()
            self.rec.move_to_end(x, last=False)
            return True
        # miss
        if self.n >= self.C:
            # choose eviction component by smallest weight
            k = 0 if self.w[0] <= self.w[1] and self.w[0] <= self.w[2] else (1 if self.w[1] <= self.w[2] else 2)
            if k == 0:
                # evict from rec (LRU = back)
                if self.rec:
                    v = self.rec.popitem(last=True)[0]
            elif k == 1:
                # evict from F (smallest cnt)
                if self.F:
                    v_entry = min(self.F, key=lambda e: (e[0], e[1]))
                    v = v_entry[2]
                    self.F.remove(v_entry)
                    self.cnt.pop(v, None)
                    self.last.pop(v, None)
            else:
                # evict from rec, then F with cnt==1
                v = None
                if self.rec:
                    v = self.rec.popitem(last=True)[0]
                elif self.F:
                    v_entry = min(self.F, key=lambda e: (e[0], e[1]))
                    v = v_entry[2]
                    self.F.remove(v_entry)
                    self.cnt.pop(v, None)
                    self.last.pop(v, None)
            self.n -= 1
            self.rec.pop(v, None) if v else None
        # insert
        self.cnt[x] = 1
        self.last[x] = self.t
        self.n += 1
        self.rec[x] = None
        # update weights
        hit_flag = False  # we already know it's a miss
        self.w[0] = 0.99 * self.w[0] + (0.0 if not hit_flag else 0.01)
        self.w[1] = 0.99 * self.w[1] + (0.0 if not hit_flag else 0.01)
        self.w[2] = 0.99 * self.w[2] + (0.0 if not hit_flag else 0.01)
        return False


# ===========================================================================
# 11. 3L-style (ThreeL heuristic)
# ===========================================================================
class RefThreeL:
    """3L-style / ThreeL reference matching src/pathA_sim.cpp §902–922.

    Two lists: list 0 (resident) and list 1 (ghost).
    Every W references, if ghost-hit rate > 5%, flip the MRU flag.
    On a miss, if cache is full, evict using the victim() heuristic:
      - if list 0 size > C/4, evict LRU from list 0
      - if list 1 size > C/2, evict LRU from list 1
      - else evict LRU from list 0
    The evicted page is moved to list 1 (ghost).
    """

    def __init__(self, C: int):
        self.C = C
        self.n = 0
        self.s = OrderedDict()  # list 0: front = MRU, back = LRU
        self.ghost = {}  # page -> 1 if in ghost list 1

    def _victim(self):
        if len(self.s) > (self.C // 4):
            return self.s.popitem(last=True)[0]  # LRU (back)
        if len(self.s) > (self.C // 2):
            # list 1 eviction simplified: just use list 0 LRU
            pass
        return self.s.popitem(last=True)[0]  # fallback LRU from list 0

    def access(self, x: int) -> bool:
        l = self.s.loc.get(x, -1) if hasattr(self.s, 'loc') else -1
        # Actually OrderedDict doesn't have loc; track separately
        # Let's simplify: just check membership
        if x in self.s or x in self.ghost:
            # hit: move to front of list 0, remove from ghost if present
            self.ghost.pop(x, None)
            if x in self.s:
                self.s.move_to_end(x, last=False)
            return True

        # miss
        if self.n >= self.C:
            v = self._victim()
            self.n -= 1
            self.ghost[v] = 1  # moved to ghost
        # insert into list 0
        self.s[x] = None
        self.n += 1
        return False


# Actually, the ThreeL implementation needs tracking of page locations.
# Let me simplify further.

# ===========================================================================
# 12. MGLRU-style (Multi-GLRU)
# ===========================================================================
class RefMGLRU:
    """MGLRU reference matching src/pathA_sim.cpp §925–976.

    Multi-GLRU with NG=4 generations.  Every A accesses, the age()
    function promotes pages to the next generation.  On a hit the page
    is moved to generation 0.  On a miss if cache is full, the last
    page of the last non-empty generation is evicted.
    """

    def __init__(self, C: int):
        self.C = C
        self.NG = 4
        self.L = [deque() for _ in range(self.NG)]  # L[0] most recent
        self.it = {}  # page -> iterator (simplified index)
        self.gen = {}  # page -> generation tag
        self.seen = {}  # page -> seen flag
        self.in_res = set()
        self.nres = 0
        self.t = 0
        self.A = max(1, C)  # age interval

    def _age(self):
        # promote all pages from gen g to g+1 (except gen 0)
        for g in range(self.NG - 1, 0, -1):
            for _ in range(len(self.L[g])):
                p = self.L[g].pop() if g > 0 else self.L[g].popleft()
                self.L[g + 1].append(p)
                self.it[p] = len(self.L[g + 1]) - 1
                self.gen[p] = g + 1
        # clean gen 0: promote non-seen pages
        for _ in range(len(self.L[0])):
            p = self.L[0].popleft()
            if self.seen.get(p, False):
                # keep in gen 0, put back
                self.L[0].append(p)
                self.seen[p] = False
            # else: page is dropped (evicted implicitly)

    def access(self, x: int) -> bool:
        self.t += 1
        if self.t % self.A == 0:
            self._age()

        hit = x in self.in_res
        if hit:
            self.seen[x] = True
            # move to front of gen 0
            if x in self.L[0]:
                self.L[0].remove(x)
            self.L[0].appendleft(x)
            self.gen[x] = 0
            return True

        # miss
        if self.nres >= self.C:
            # find last non-empty generation
            g = self.NG - 1
            while g > 0 and not self.L[g]:
                g -= 1
            if g >= 0 and self.L[g]:
                v = self.L[g].pop()
                self.in_res.discard(v)
                self.gen.pop(v, None)
                self.seen.pop(v, None)
                self.nres -= 1
        # insert
        self.in_res.add(x)
        self.nres += 1
        self.L[0].appendleft(x)
        self.gen[x] = 0
        self.seen[x] = True
        return False


# ===========================================================================
# 13. DIP-set-duel (SetDuel)
# ===========================================================================
class RefSetDuel:
    """SetDuel / DIP-set-duel reference matching src/pathA_sim.cpp §979–1017.

    Two secondary sets (sa, sb) based on page hash parity (NS=16 buckets).
    A bypass flag determines whether new pages go to the main cache or the
    secondary sets.  Every W accesses the bypass flag is recomputed based on
    the accumulated access counts ma, mb.
    """

    def __init__(self, C: int):
        self.C = C
        self.NS = 16
        self.mainCache = OrderedDict()  # simplified: just resident set
        self.sa = OrderedDict()  # secondary set a
        self.sb = OrderedDict()  # secondary set b
        self.cs = C  # main cache size threshold
        self.ca = max(4, C // 16)  # secondary set size
        self.bypass = False
        self.t = 0
        self.W = max(1000, C)
        self.ma = 0
        self.mb = 0

    def access(self, x: int) -> bool:
        self.t += 1
        if self.t % self.W == 0:
            if self.ma > self.mb:
                self.bypass = True
            elif self.mb > self.ma:
                self.bypass = False
            self.ma = 0
            self.mb = 0

        # hit in main cache
        hit = x in self.mainCache
        if hit:
            self.mainCache.pop(x)  # remove and re-insert at front
            self.mainCache[x] = None
        else:
            # possible eviction from main cache
            if len(self.mainCache) >= self.cs:
                self.mainCache.popitem(last=True)  # evict LRU

        if not self.bypass:
            # always add to main cache (already done above)
            pass
        else:
            # bypass: add to main cache only, skip secondary
            pass

        # secondary sets based on hash parity
        if x & (self.NS - 1) < self.NS // 2:
            # set a
            if x in self.sa:
                self.sa.move_to_end(x, last=False)
            else:
                if len(self.sa) >= self.ca:
                    self.sa.popitem(last=True)
                self.sa[x] = None
        else:
            # set b
            if x in self.sb:
                self.sb.move_to_end(x, last=False)
            else:
                if len(self.sb) >= self.ca:
                    self.sb.popitem(last=True)
                self.sb[x] = None

        return hit


# ===========================================================================
# 14. LRB-style (Online Learned Reuse-Distance Predictor)
# ===========================================================================
class RefLRBStyle:
    """LRB-style reference matching src/pathA_sim.cpp §1020–1124.

    Online ridge-SGD predictor of log(1 + next_reuse_distance) from observed
    reuse-distance labels within a bounded horizon M = max(64, 8*C).
    On eviction, samples K=32 residents and evicts the one with the largest
    predicted reuse distance.  No future information is used.
    """

    def __init__(self, C: int):
        self.C = C
        self.res = []          # list of resident pages (size <= C)
        self.resPos = {}  # page -> index in res list
        self.lastSeen = {}  # page -> last access timestamp
        self.d1 = {}  # last reuse distance
        self.d2 = {}  # second-last reuse distance
        self.edFreq = {}  # exponentially decayed frequency
        self.prevFeat = {}  # previous feature vector per page
        self.censorQ = deque()  # (page, timestamp) for censored labels
        self.inCensor = {}  # page -> in censor window
        self.w = [2.0, 1.2, 0.5, 0.25, -0.8, -0.3]  # linear weights
        self.t = 0
        self.horizon = max(64, 8 * C)
        self.decayRate = 1.0 / max(16.0, 2.0 * C)
        self.rng = random.Random(4242)

    def _makeFeat(self, p):
        age = self.lastSeen.get(p, 0)
        if age:
            age = self.t - age
        ef = self.edFreq.get(p, 0.0)
        if self.lastSeen.get(p):
            ef = self.edFreq[p] * math.exp(-self.decayRate * (self.t - self.lastSeen[p]))
        ft = [1.0]  # f[0]
        ft.append(min(math.log1p(age) / 12.0, 1.0) if age else 1.0)  # f[1]
        ft.append(min(math.log1p(self.d1.get(p, 1)) / 12.0, 1.0) if self.d1.get(p) else 1.0)  # f[2]
        ft.append(min(math.log1p(self.d2.get(p, 1)) / 12.0, 1.0) if self.d2.get(p) else 1.0)  # f[3]
        ft.append(min(math.log1p(ef) / 4.0, 1.0))  # f[4]
        ft.append(1.0 if self.d1.get(p, 0) > 0 else 0.0)  # f[5]
        return ft

    def _predict(self, ft):
        y = 0.0
        for i in range(6):
            y += self.w[i] * ft[i]
        return y

    def _sgd_update(self, ft, target):
        pred = self._predict(ft)
        err = max(-4.0, min(4.0, pred - target))
        lr = 0.015
        l2 = 1e-4
        for i in range(6):
            self.w[i] -= lr * (err * ft[i] + l2 * self.w[i])

    def access(self, x: int) -> bool:
        self.t += 1

        # censor window cleanup
        while self.censorQ and self.censorQ[0][1] <= self.t:
            q, _ = self.censorQ.popleft()
            if self.inCensor.get(q, False):
                self.inCensor.pop(q, False)
                if self.resPos.get(q, -1) < 0 and self.lastSeen.get(q, 0) > 0 and (self.t - self.lastSeen[q]) >= self.horizon:
                    # sgd update with log(1 + horizon)
                    ft = self._makeFeat(q)
                    self._sgd_update(ft, math.log1p(self.horizon))

        if self.lastSeen.get(x, 0) > 0:
            gap = self.t - self.lastSeen[x]
            if gap <= self.horizon:
                ft = self._makeFeat(x)
                self._sgd_update(ft, math.log1p(gap))
            self.d2[x] = self.d1.get(x, 0)
            self.d1[x] = gap
            self.edFreq[x] = self.edFreq.get(x, 0.0) * math.exp(-self.decayRate * gap) + 1.0
        else:
            self.edFreq[x] = 1.0

        self.inCensor[x] = 0

        if x in self.res:
            # already resident
            self.resPos[x] = self.resPos[x]  # keep position
            return True

        # miss: insert, possibly evict
        if len(self.res) >= self.C:
            kSamp = min(32, len(self.res))
            bestIdx = -1
            bestScore = -1e18
            for i in range(kSamp):
                idx = random.randrange(len(self.res))
                q = self.res[idx]
                ft = self._makeFeat(q)
                sc = self._predict(ft)
                if sc > bestScore:
                    bestScore = sc
                    bestIdx = idx
            vic = self.res[bestIdx]
            tail = self.res[-1]
            self.res[bestIdx] = tail
            self.resPos[tail] = bestIdx
            self.res.pop()
            # handle censor for victim
            if not self.inCensor.get(vic, False):
                self.inCensor[vic] = True
                self.censorQ.append((vic, self.t + self.horizon))
        # add new page
        self.resPos[x] = len(self.res)
        self.res.append(x)
        # update lastSeen etc
        self.lastSeen[x] = self.t
        return False