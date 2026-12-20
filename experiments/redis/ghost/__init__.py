"""ctypes wrapper of ghost.c; compiled on first use."""
import ctypes
import subprocess
from pathlib import Path

import numpy as np

SRC = Path(__file__).with_name("ghost.c")
LIB = SRC.with_name("ghost.so")
if not LIB.exists() or LIB.stat().st_mtime < SRC.stat().st_mtime:
    subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(LIB), str(SRC), "-lm"], check=True)
_l = ctypes.CDLL(str(LIB))
_l.ghost_new.restype = ctypes.c_void_p
_l.ghost_new.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint64]
_l.ghost_free.argtypes = _l.ghost_size.argtypes = [ctypes.c_void_p]
_l.ghost_switch.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_double]
_l.ghost_setcap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_double]
_l.ghost_run.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_int,
                         ctypes.POINTER(ctypes.c_int)]
LRU, LFU = 0, 1


class Ghost:
    def __init__(self, cap, policy, n_ids, seed):
        self.h = _l.ghost_new(int(cap), policy, int(n_ids), int(seed) + 1)

    def run(self, ids, t0, rate, sample=1):
        """(misses, requests counted) for one window."""
        ids = np.ascontiguousarray(ids, dtype=np.int32)
        seen = ctypes.c_int()
        m = _l.ghost_run(self.h, ids.ctypes.data, len(ids), t0, rate, sample, ctypes.byref(seen))
        return m, seen.value

    def set_capacity(self, cap, now):
        _l.ghost_setcap(self.h, int(cap), now)

    def switch(self, policy, now):
        _l.ghost_switch(self.h, policy, now)

    def __len__(self):
        return _l.ghost_size(self.h)

    def __del__(self):
        if getattr(self, "h", None):
            _l.ghost_free(self.h)
            self.h = None
