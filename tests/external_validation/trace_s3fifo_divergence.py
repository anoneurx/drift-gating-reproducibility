#!/usr/bin/env python3
"""tests/external_validation/trace_s3fifo_divergence.py

Event-level explanation of the S3-FIFO discrepancy between
src/pathA_sim.cpp (pre-fix) and the independent Python reference.

The pre-fix C++ performed an extra Main-queue eviction on a ghost hit even when
|S|+|M| < C, leaving a free slot. The reference only evicts while |S|+|M| >= C.
This script runs both semantics in lockstep and prints:

  * the first state divergence (the ghost hit where the extra eviction happens),
  * the eviction candidate and resulting S/M/G queues,
  * the first miss divergence and the cumulative miss counts,
  * the final eval miss totals, showing each reported pre-fix diff
    (+463, +93, +68) against the default Python reference,
  * a separate C=565 section proving the `lround` vs banker's-rounding
    convention difference (S_cap 57 vs 56; 86853 vs 86811 eval misses).

The C++ model is validated against the actual pre-fix binary totals recorded in
agent_results/AGENT_2_RESULTS.md (bfs_s101 C=11: 62847; synth_zipf C=10: 2136).

Run:
  python3 tests/external_validation/trace_s3fifo_divergence.py
"""
import math
import struct
import sys
from collections import deque
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

from ref_policies import RefS3FIFO  # noqa: E402


def lround(x):
    return int(math.floor(x + 0.5)) if x >= 0 else int(math.ceil(x - 0.5))


def fmt(seq, n=10):
    seq = list(seq)
    if len(seq) <= n:
        return str(seq)
    half = n // 2
    return str(seq[:half])[:-1] + f", ... ({len(seq)} items) ..., " + str(seq[-half:])[1:]


class S3Model:
    """Faithful model of one S3-FIFO rule set.

    ghost_m_check=True reproduces the pre-fix C++ (extra M eviction on ghost hit).
    round_mode='lround' reproduces C lround(); 'round' is Python banker's rounding.
    """

    def __init__(self, C, ghost_m_check, round_mode):
        self.C = C
        self.ghost_m_check = ghost_m_check
        s = lround(0.10 * C) if round_mode == "lround" else round(0.10 * C)
        self.S_cap = max(1, int(s))
        self.M_cap = C - self.S_cap
        if self.M_cap < 1:
            self.M_cap = max(1, C - 1)
            self.S_cap = C - self.M_cap
        self.S = deque()
        self.M = deque()
        self.G = deque()
        self.in_S = set()
        self.in_M = set()
        self.freq = {}
        self.events = []

    def _evict_M(self):
        while self.M:
            t = self.M.pop()
            if self.freq.get(t, 0) > 0:
                self.freq[t] -= 1
                self.M.appendleft(t)
                self.events.append(("M_rotate", t))
            else:
                self.in_M.discard(t)
                self.freq.pop(t, None)
                self.events.append(("M_evict", t))
                return

    def _evict_S(self):
        t = self.S.pop()
        self.in_S.discard(t)
        if self.freq.get(t, 0) > 0 and self.M_cap > 0:
            self.freq[t] = 0
            if len(self.M) >= self.M_cap:
                self._evict_M()
            self.M.appendleft(t)
            self.in_M.add(t)
            self.events.append(("S_promote", t))
            return False
        self.freq.pop(t, None)
        self.G.appendleft(t)
        if len(self.G) > max(1, self.M_cap):
            g = self.G.pop()
            self.events.append(("G_trim", g))
        self.events.append(("S_to_G", t))
        return True

    def _evict(self):
        while len(self.S) + len(self.M) >= self.C:
            if len(self.S) >= self.S_cap or len(self.M) == 0:
                if len(self.S) == 0:
                    self._evict_M()
                    return
                if self._evict_S():
                    return
            else:
                self._evict_M()
                return

    def access(self, x):
        self.events = []
        before = (tuple(self.S), tuple(self.M), tuple(self.G))
        if x in self.in_S or x in self.in_M:
            self.freq[x] = min(3, self.freq.get(x, 0) + 1)
            return True, before, self.events
        in_g = x in self.G
        if in_g:
            self.G.remove(x)
        self._evict()
        self.freq[x] = 0
        if in_g:
            if self.ghost_m_check and len(self.M) >= self.M_cap:
                self.events.append(("EXTRA_M_EVICT_ON_GHOST", x))
                self._evict_M()
            self.M.appendleft(x)
            self.in_M.add(x)
            self.events.append(("G_hit_to_M", x))
        else:
            self.S.appendleft(x)
            self.in_S.add(x)
            self.events.append(("insert_S", x))
        return False, before, self.events


def load_trace(path):
    data = path.read_bytes()
    n = len(data) // 4
    return list(struct.unpack(f"<{n}I", data[: n * 4]))


def find(name, refs, C, expected_old, expected_new, expected_round):
    old = S3Model(C, ghost_m_check=True, round_mode="lround")
    new = S3Model(C, ghost_m_check=False, round_mode="lround")
    ref = RefS3FIFO(C, small_cap_mode="lround")
    ref_round = RefS3FIFO(C, small_cap_mode="round")
    warm = min(100000, len(refs) // 10)
    old_m = new_m = ref_m = ref_round_m = 0
    old_eval = new_eval = ref_eval = ref_round_eval = 0
    first_state = first_miss = None
    for i, x in enumerate(refs):
        ho, bo, eo = old.access(x)
        hn, bn, en = new.access(x)
        hr = ref.access(x)
        hrr = ref_round.access(x)
        if not ho:
            old_m += 1
            if i >= warm:
                old_eval += 1
        if not hn:
            new_m += 1
            if i >= warm:
                new_eval += 1
        if not hr:
            ref_m += 1
            if i >= warm:
                ref_eval += 1
        if not hrr:
            ref_round_m += 1
            if i >= warm:
                ref_round_eval += 1
        so = (tuple(old.S), tuple(old.M), tuple(old.G))
        sn = (tuple(new.S), tuple(new.M), tuple(new.G))
        sr = (tuple(ref.S), tuple(ref.M), tuple(ref.G))
        if first_state is None and so != sn:
            first_state = (i, x, bo, so, sn, eo, en)
        if first_miss is None and ho != hn:
            first_miss = (i, x, ho, hn, old_m, new_m, bo, so, sn, eo, en)
        if first_state is not None and first_miss is not None:
            break
    # finish totals on full stream for validation
    if first_miss is not None and first_miss[0] + 1 < len(refs):
        # restart and run to completion for exact totals
        old = S3Model(C, ghost_m_check=True, round_mode="lround")
        new = S3Model(C, ghost_m_check=False, round_mode="lround")
        ref = RefS3FIFO(C, small_cap_mode="lround")
        ref_round = RefS3FIFO(C, small_cap_mode="round")
        old_eval = new_eval = ref_eval = ref_round_eval = 0
        for i, x in enumerate(refs):
            if not old.access(x)[0] and i >= warm:
                old_eval += 1
            if not new.access(x)[0] and i >= warm:
                new_eval += 1
            if not ref.access(x) and i >= warm:
                ref_eval += 1
            if not ref_round.access(x) and i >= warm:
                ref_round_eval += 1
    print(f"\n=== {name}, C={C} (S_cap={old.S_cap}, M_cap={old.M_cap}) ===")
    print(f"eval region: refs[{warm}:{len(refs)}], n={len(refs)-warm}")
    if first_state:
        i, x, before, so, sn, eo, en = first_state
        print(f"FIRST STATE DIVERGENCE at index {i}, page {x} (ghost hit; both miss)")
        print(f"  before: |S|={len(before[0])} |M|={len(before[1])} |G|={len(before[2])}  S={fmt(before[0])}")
        print(f"  old C++ events: {eo}")
        print(f"  new/fixed events: {en}")
        print(f"  old after: |S|={len(so[0])} |M|={len(so[1])} total={len(so[0])+len(so[1])} "
              f"M={fmt(so[1])}")
        print(f"  new after: |S|={len(sn[0])} |M|={len(sn[1])} total={len(sn[0])+len(sn[1])} "
              f"M={fmt(sn[1])}")
    if first_miss:
        i, x, ho, hn, om, nm, before, so, sn, eo, en = first_miss
        print(f"FIRST MISS DIVERGENCE at index {i}, page {x}: old_hit={ho} new_hit={hn}")
        print(f"  cumulative misses before: old={om} new={nm}")
        print(f"  page {x} was evicted by the old extra M eviction but retained by the fix")
    print(f"FINAL eval misses: old={old_eval} new={new_eval} "
          f"ref(lround)={ref_eval} ref(round)={ref_round_eval}")
    print(f"  reported pre-fix diff vs default Python round: "
          f"{old_eval - ref_round_eval:+d} "
          f"(ghost {old_eval - ref_eval:+d}, rounding {ref_eval - ref_round_eval:+d})")
    assert old_eval == expected_old, (old_eval, expected_old)
    assert new_eval == expected_new, (new_eval, expected_new)
    assert ref_eval == expected_new, (ref_eval, expected_new)
    assert ref_round_eval == expected_round, (ref_round_eval, expected_round)


def rounding_case(name, refs, C, expected_lround, expected_round):
    """Prove the second, independent cause: the S_cap tie-break at C % 10 == 5.

    Both runs use the *fixed* ghost-hit rule. The only difference is
    lround(0.10*C) (C++) vs Python round(0.10*C) (banker's).
    """
    warm = min(100000, len(refs) // 10)
    out = {}
    for mode in ("lround", "round"):
        model = S3Model(C, ghost_m_check=False, round_mode=mode)
        eval_misses = 0
        for i, x in enumerate(refs):
            if not model.access(x)[0] and i >= warm:
                eval_misses += 1
        out[mode] = (model.S_cap, model.M_cap, eval_misses)
    l_s, l_m, l_eval = out["lround"]
    r_s, r_m, r_eval = out["round"]
    print(f"\n=== {name}, C={C} rounding convention (fixed ghost rule) ===")
    print(f"  lround(0.10*C) -> S_cap={l_s}, M_cap={l_m}, eval misses={l_eval}")
    print(f"  round(0.10*C)  -> S_cap={r_s}, M_cap={r_m}, eval misses={r_eval}")
    print(f"  convention delta: S_cap {l_s - r_s:+d}, eval misses {l_eval - r_eval:+d}")
    assert (l_s, l_eval) == (expected_lround[0], expected_lround[1])
    assert (r_s, r_eval) == (expected_round[0], expected_round[1])


def main():
    rng = np.random.default_rng(123)
    zipf = (rng.zipf(1.8, size=20000) % 500).astype(np.uint32).tolist()
    find("synth_zipf", zipf, 10, expected_old=2136, expected_new=2043,
         expected_round=2043)
    find("bfs_s101", load_trace(ROOT / "traces_real/bfs_s101.bin"), 11,
         expected_old=62847, expected_new=62384, expected_round=62384)
    find("btree_s101", load_trace(ROOT / "traces_real/btree_s101.bin"), 565,
         expected_old=86879, expected_new=86853, expected_round=86811)

    # C=565 is the only validation capacity with C % 10 == 5. Both rounding
    # modes agree at C=10 and C=11, so those diffs are purely the ghost bug.
    rounding_case("synth_zipf", zipf, 10,
                  expected_lround=(1, 2043), expected_round=(1, 2043))
    rounding_case("bfs_s101", load_trace(ROOT / "traces_real/bfs_s101.bin"), 11,
                  expected_lround=(1, 62384), expected_round=(1, 62384))
    rounding_case("btree_s101", load_trace(ROOT / "traces_real/btree_s101.bin"), 565,
                  expected_lround=(57, 86853), expected_round=(56, 86811))


if __name__ == "__main__":
    main()
