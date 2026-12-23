#!/usr/bin/env python3
"""tests/external_validation/test_s3fifo_regression.py

Regression test for the S3-FIFO ghost-hit over-eviction bug.

Before the fix, src/pathA_sim.cpp evicted an extra Main-queue entry on a ghost
hit even when |S|+|M| < C, leaving a free slot. On the validation corpus this
produced +463 eval misses on bfs_s101 at C=11 and +93 on synth_zipf at C=10
(4.6% relative). The fix removes that extra eviction.

This test runs the *actual* C++ S3FIFO via tests/external_validation/dump_policies.cpp
and compares it with the independent Python reference. It also isolates the one
remaining convention difference: C++ lround() vs Python round() for C % 10 == 5
(e.g. C=565 -> S_cap 57 vs 56).

Run:
  PATH_A_TMP=/some/writable/dir python3 -m unittest tests.external_validation.test_s3fifo_regression -v
  # or directly:
  PATH_A_TMP=/some/writable/dir python3 tests/external_validation/test_s3fifo_regression.py
"""
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

from ref_policies import RefS3FIFO  # noqa: E402

TMP = Path(os.environ.get("PATH_A_TMP", tempfile.gettempdir()))
BIN = TMP / "dump_policies_s3reg"


def compile_driver():
    subprocess.run(
        ["g++", "-O2", "-std=c++17", "-o", str(BIN), str(HERE / "dump_policies.cpp")],
        check=True,
    )


def load_trace(path: Path):
    data = path.read_bytes()
    n = len(data) // 4
    return list(struct.unpack(f"<{n}I", data[: n * 4]))


def run_cpp(trace_path: Path, C: int):
    out = subprocess.check_output(
        [str(BIN), str(trace_path), str(C), "S3-FIFO"], text=True
    ).strip()
    _p, _c, _n, _warm, _tot, eval_m, _mr = out.split(",")
    return int(eval_m)


def run_ref(refs, C: int, small_cap_mode: str):
    warm = min(100000, len(refs) // 10)
    pol = RefS3FIFO(C, small_cap_mode=small_cap_mode)
    eval_m = 0
    for i, x in enumerate(refs):
        if not pol.access(x) and i >= warm:
            eval_m += 1
    return eval_m


def cases():
    rng = np.random.default_rng(123)
    zipf = (rng.zipf(1.8, size=20000) % 500).astype(np.uint32).tolist()
    zipf_path = TMP / "synth_zipf_s3reg.bin"
    zipf_path.write_bytes(struct.pack(f"<{len(zipf)}I", *zipf))
    return [
        ("synth_zipf", zipf_path, zipf, 10),
        ("synth_zipf", zipf_path, zipf, 50),
        ("btree_s101", ROOT / "traces_real" / "btree_s101.bin", None, 113),
        ("btree_s101", ROOT / "traces_real" / "btree_s101.bin", None, 565),
        ("btree_s101", ROOT / "traces_real" / "btree_s101.bin", None, 1130),
        ("hashjoin_s101", ROOT / "traces_real" / "hashjoin_s101.bin", None, 10),
        ("hashjoin_s101", ROOT / "traces_real" / "hashjoin_s101.bin", None, 50),
        ("hashjoin_s101", ROOT / "traces_real" / "hashjoin_s101.bin", None, 101),
        ("bfs_s101", ROOT / "traces_real" / "bfs_s101.bin", None, 11),
        ("bfs_s101", ROOT / "traces_real" / "bfs_s101.bin", None, 53),
        ("bfs_s101", ROOT / "traces_real" / "bfs_s101.bin", None, 106),
    ]


class TestS3FIFORegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compile_driver()

    def test_ghost_hit_overeviction_fixed(self):
        for name, path, refs, C in cases():
            if refs is None:
                refs = load_trace(path)
            cpp = run_cpp(path, C)
            ref_round = run_ref(refs, C, "round")
            ref_lround = run_ref(refs, C, "lround")
            # C++ must match the lround-convention reference exactly.
            self.assertEqual(
                cpp, ref_lround,
                f"{name} C={C}: C++={cpp} ref(lround)={ref_lround}",
            )
            if C % 10 == 5:
                # Tie-break-only difference is expected and must stay small.
                self.assertLessEqual(abs(ref_round - ref_lround), 50,
                                     f"{name} C={C}: rounding effect unexpectedly large")
            else:
                self.assertEqual(
                    cpp, ref_round,
                    f"{name} C={C}: C++={cpp} ref(round)={ref_round}",
                )
        # Pin the two headline pre-fix discrepancies as resolved.
        self.assertEqual(run_cpp(ROOT / "traces_real" / "bfs_s101.bin", 11), 62384)
        zipf_path = TMP / "synth_zipf_s3reg.bin"
        self.assertEqual(run_cpp(zipf_path, 10), 2043)


if __name__ == "__main__":
    unittest.main(verbosity=2)
