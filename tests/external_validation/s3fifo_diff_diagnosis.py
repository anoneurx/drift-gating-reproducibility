#!/usr/bin/env python3
"""Diagnosis of the S3-FIFO differences vs libCacheSim (paper Sec. 7: 13/18 configurations pass).

Two unit-size S3-FIFO models in one parameterised class:
  * LCS  - a line-by-line model of libCacheSim S3FIFO.c (commit 9fb64ef), run with the S3-FIFO-paper parameters
           used in the cross-check (small 0.10, ghost 0.90, move-to-main-threshold 1);
  * OURS - the model of src/pathA_sim.cpp's S3FIFO.
Each design difference is a switch, so we can flip them one at a time and see which one explains the gap.
Checks: LCS must reproduce libCacheSim's eval-span miss ratio and OURS must reproduce pathA_sim's
(results/raw/libcachesim_matched_validation.csv). Writes tests/external_validation/s3fifo_diff_diagnosis.csv.
"""
from __future__ import annotations

import csv
import math
from collections import OrderedDict, deque
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


class S3:
    def __init__(self, C, small_round, fill_main_first, evict_rule, ghost_size, promote_evicts_main, refuse_tiny):
        self.C = C
        self.Scap = max(1, int(round(0.10 * C))) if small_round else int(0.10 * C)
        self.Mcap = C - self.Scap
        self.G = max(1, self.Mcap) if ghost_size == "M" else int(0.90 * C)
        self.fill_main_first, self.evict_rule = fill_main_first, evict_rule
        self.promote_evicts_main, self.refuse_tiny = promote_evicts_main, refuse_tiny
        self.S, self.M = deque(), deque()          # head = left (newest), tail = right (oldest)
        self.inS, self.inM = set(), set()
        self.ghost = OrderedDict()
        self.f = {}
        self.has_evicted = False

    def _ghost_add(self, x):
        if x in self.ghost:
            return
        self.ghost[x] = None
        while len(self.ghost) > self.G:
            self.ghost.popitem(last=False)

    def _evict_main(self):
        while self.M:
            t = self.M.pop()
            if self.f[t] >= 1:
                self.f[t] = min(self.f[t], 3) - 1
                self.M.appendleft(t)
            else:
                self.inM.discard(t)
                return

    def _evict_small(self):
        while self.S:
            t = self.S.pop()
            self.inS.discard(t)
            if self.f[t] >= 1:
                if self.promote_evicts_main and len(self.M) >= self.Mcap:
                    self._evict_main()
                self.f[t] = 0
                self.M.appendleft(t)
                self.inM.add(t)
                if self.promote_evicts_main:
                    return  # pathA: loop in evict() re-checks the total
            else:
                self._ghost_add(t)
                return

    def _evict(self):
        self.has_evicted = True
        if self.evict_rule == "lcs":
            if len(self.M) > self.Mcap or not self.S:
                self._evict_main()
            else:
                self._evict_small()
        else:  # ours
            if len(self.S) >= self.Scap or not self.M:
                if not self.S:
                    self._evict_main()
                else:
                    self._evict_small()
            else:
                self._evict_main()

    def access(self, x):
        if x in self.inS or x in self.inM:
            self.f[x] = min(3, self.f[x] + 1) if not self.refuse_tiny else self.f[x] + 1
            return True
        g = x in self.ghost
        if g:
            del self.ghost[x]
        if self.refuse_tiny and not g and self.Scap <= 1:
            return False  # libCacheSim: obj_size >= small fifo size is never inserted
        while len(self.S) + len(self.M) >= self.C:
            self._evict()
        self.f[x] = 0
        if g or (self.fill_main_first and not self.has_evicted and len(self.S) >= self.Scap):
            self.M.appendleft(x)
            self.inM.add(x)
        else:
            self.S.appendleft(x)
            self.inS.add(x)
        return False


LCS = dict(small_round=False, fill_main_first=True, evict_rule="lcs", ghost_size="0.9C",
           promote_evicts_main=False, refuse_tiny=True)
OURS = dict(small_round=True, fill_main_first=False, evict_rule="ours", ghost_size="M",
            promote_evicts_main=True, refuse_tiny=False)


def eval_mr(refs, C, warm, ev, cfg):
    c = S3(C, **cfg)
    miss = 0
    for i, x in enumerate(refs[: warm + ev]):
        h = c.access(int(x))
        if i >= warm and not h:
            miss += 1
    return miss / ev


def main():
    man = {r["trace"]: r for r in csv.DictReader(open(ROOT / "results/raw/manifest.csv"))}
    val = [r for r in csv.DictReader(open(ROOT / "results/raw/libcachesim_matched_validation.csv"))
           if r["policy"] == "S3-FIFO" and r["variant"] == "primary"]
    out = []
    for r in val:
        if r["status"] == "PASS":
            continue
        refs = np.fromfile(ROOT / man[r["trace"]]["path"], dtype="<u4")
        C, warm, ev = int(r["C"]), int(r["n_warm"]), int(r["eval_refs"])
        row = dict(trace=r["trace"], cap_frac=r["cap_frac"], C=C, ours_sim=float(r["our_eval_mr"]),
                   lcs_sim=float(r["lcs_eval_mr"]), model_ours=eval_mr(refs, C, warm, ev, OURS),
                   model_lcs=eval_mr(refs, C, warm, ev, LCS))
        for k in ("small_round", "fill_main_first", "evict_rule", "ghost_size", "promote_evicts_main", "refuse_tiny"):
            cfg = dict(LCS, **{k: OURS[k]})  # flip one switch from libCacheSim towards ours
            row[f"lcs_with_ours_{k}"] = eval_mr(refs, C, warm, ev, cfg)
        out.append(row)
        print({k: (round(v, 6) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    with open(Path(__file__).with_name("s3fifo_diff_diagnosis.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
