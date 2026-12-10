#!/usr/bin/env python3
"""Diagnosis of the CAR differences vs libCacheSim (paper Sec. 7: CAR passes 2/18 matched configurations).

Unit-size CAR model with one switch per implementation difference:
  t1_ref     : referenced page at the T1 clock head -> 'to_T2' (published CAR, libCacheSim) or 'recirc' (ours: stays in T1)
  select     : evict from T1 if 'car' |T1| >= max(1,p) (published CAR, libCacheSim) or 'ours' |T1|>p or (|T1|==p and |B2|>0)
  reselect   : re-choose the victim list at every clock step (published CAR, libCacheSim) or choose it once (ours)
  trim       : ghost directory -> 'lcs' (after replace: drop B1 LRU if |T1|+|B1| >= c; B2 never trimmed)
               or 'ours' (after insert: while |B1|+|B2| > c drop B1 LRU, else B2 LRU)
  ghost_ref  : reference bit of a page re-inserted after a ghost hit -> 0 (published CAR, libCacheSim) or 1 (ours)
  pdiv       : p adaptation step max(1, |B2|/|B1|) with 'int' (libCacheSim) or 'real' (ours) division
LCS must reproduce libCacheSim's eval-span miss ratio and OURS must reproduce pathA_sim's
(results/raw/libcachesim_matched_validation.csv); then each switch is flipped from LCS towards OURS.
Writes tests/external_validation/car_diff_diagnosis.csv.
"""
from __future__ import annotations

import csv
from collections import OrderedDict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


class CAR:
    def __init__(self, C, t1_ref, select, reselect, trim, ghost_ref, pdiv):
        self.C, self.t1_ref, self.select, self.reselect = C, t1_ref, select, reselect
        self.trim, self.ghost_ref, self.pdiv = trim, ghost_ref, pdiv
        # OrderedDict: first item = oldest (clock head / LRU end), last = newest
        self.T1, self.T2, self.B1, self.B2 = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
        self.ref = {}
        self.p = 0

    def _step(self, a, b):
        if self.pdiv == "int":
            return max(1, a // b) if b else 1
        return max(1.0, a / max(1, b))

    def _choose(self):
        t1, t2 = len(self.T1), len(self.T2)
        if self.select == "car":
            use = t1 >= max(1, self.p)
            if t1 == 0:
                use = False
            elif t2 == 0:
                use = True
            return self.T1 if use else self.T2
        if t1 and (t1 > self.p or (t1 == self.p and len(self.B2) > 0)):
            return self.T1
        return self.T2 if t2 else self.T1

    def _replace(self):
        lst = self._choose()
        while True:
            if self.reselect:
                lst = self._choose()
            if not lst:  # only reachable in hybrid switch settings (choose-once + move-to-T2)
                lst = self.T2 if lst is self.T1 else self.T1
            v = next(iter(lst))
            if not self.ref[v]:
                del lst[v]
                (self.B1 if lst is self.T1 else self.B2)[v] = None
                return
            self.ref[v] = False
            if lst is self.T1 and self.t1_ref == "to_T2":
                del self.T1[v]
                self.T2[v] = None
            else:
                lst.move_to_end(v)

    def _trim_ours(self):
        while len(self.B1) + len(self.B2) > self.C:
            if self.B1:
                self.B1.popitem(last=False)
            elif self.B2:
                self.B2.popitem(last=False)
            else:
                break

    def access(self, x):
        if x in self.T1 or x in self.T2:
            self.ref[x] = True
            return True
        ghost = None
        if x in self.B1:
            self.p = min(self.C, self.p + self._step(len(self.B2), len(self.B1)))
            ghost = self.B1
        elif x in self.B2:
            self.p = max(0, self.p - self._step(len(self.B1), len(self.B2)))
            ghost = self.B2
        if ghost is not None and self.trim == "lcs":   # libCacheSim deletes the ghost entry in find()
            del ghost[x]
        if len(self.T1) + len(self.T2) >= self.C:
            self._replace()
            if self.trim == "lcs" and len(self.T1) + len(self.B1) >= self.C and self.B1:
                self.B1.popitem(last=False)
        if ghost is not None and self.trim != "lcs":   # pathA_sim removes it after repl()
            ghost.pop(x, None)
        if ghost is not None:
            self.T2[x] = None
            self.ref[x] = bool(self.ghost_ref)
        else:
            self.T1[x] = None
            self.ref[x] = False
        if self.trim == "ours":
            self._trim_ours()
        return False


class PaperCAR(CAR):
    """Bansal & Modha (FAST 2004), Fig. 2, line by line: replace() when |T1|+|T2| = c; directory replacement only
    for x not in B1 u B2; p adapted after replace() with real-valued ratios; ghost hits enter the tail of T2 with
    reference bit 0."""
    def __init__(self, C):
        super().__init__(C, "to_T2", "car", True, "paper", 0, "real")

    def access(self, x):
        if x in self.T1 or x in self.T2:
            self.ref[x] = True
            return True
        inB1, inB2 = x in self.B1, x in self.B2
        if len(self.T1) + len(self.T2) == self.C:
            self._replace()
            if not (inB1 or inB2):
                if len(self.T1) + len(self.B1) == self.C and self.B1:
                    self.B1.popitem(last=False)
                elif len(self.T1) + len(self.T2) + len(self.B1) + len(self.B2) == 2 * self.C and self.B2:
                    self.B2.popitem(last=False)
        if inB1:
            self.p = min(self.C, self.p + max(1.0, len(self.B2) / len(self.B1)))
            del self.B1[x]
            self.T2[x] = None
        elif inB2:
            self.p = max(0, self.p - max(1.0, len(self.B1) / len(self.B2)))
            del self.B2[x]
            self.T2[x] = None
        else:
            self.T1[x] = None
        self.ref[x] = False
        return False


LCS = dict(t1_ref="to_T2", select="car", reselect=True, trim="lcs", ghost_ref=0, pdiv="int")
OURS = dict(t1_ref="recirc", select="ours", reselect=False, trim="ours", ghost_ref=1, pdiv="real")


def eval_mr(refs, C, warm, ev, cfg):
    c = PaperCAR(C) if cfg == "paper" else CAR(C, **cfg)
    miss = 0
    for i in range(warm + ev):
        if not c.access(int(refs[i])) and i >= warm:
            miss += 1
    return miss / ev


def main():
    man = {r["trace"]: r for r in csv.DictReader(open(ROOT / "results/raw/manifest.csv"))}
    val = [r for r in csv.DictReader(open(ROOT / "results/raw/libcachesim_matched_validation.csv"))
           if r["policy"] == "CAR" and r["variant"] == "primary"]
    out = []
    for r in val:
        refs = np.fromfile(ROOT / man[r["trace"]]["path"], dtype="<u4")
        C, warm, ev = int(r["C"]), int(r["n_warm"]), int(r["eval_refs"])
        row = dict(trace=r["trace"], cap_frac=r["cap_frac"], C=C, ours_sim=float(r["our_eval_mr"]),
                   lcs_sim=float(r["lcs_eval_mr"]), model_ours=eval_mr(refs, C, warm, ev, OURS),
                   model_lcs=eval_mr(refs, C, warm, ev, LCS))
        row["model_paper"] = eval_mr(refs, C, warm, ev, "paper")
        for k in LCS:
            row[f"ours_with_lcs_{k}"] = eval_mr(refs, C, warm, ev, dict(OURS, **{k: LCS[k]}))
        out.append(row)
        print({k: (round(v, 6) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    with open(Path(__file__).with_name("car_diff_diagnosis.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
