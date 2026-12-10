#!/usr/bin/env python3
"""EXPLORATORY (not pre-registered): the width-4 beam can prune the best static path, so its value can be worse
than the best static policy. Floors the per-pair beam gain at 0 (staying static is always achievable) and
bootstraps it like BH2 (rng [20261210, 8, 99]). Writes results/bytesim/exploratory_floor.json."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_bytes as A  # noqa: E402

d = pd.read_csv(A.OUT / "rows.csv")
b = d[d.objective == "byte"]
g = (b.static_best - b.beam).to_numpy()
out = dict(label="exploratory", beam_below_static_pairs=int((g < -1e-9).sum()), min_gain=float(g.min()),
           floored_gain=A.boot(np.clip(g, 0, None), b.trace.to_numpy(), [20261210, 8, 99]))
(A.OUT / "exploratory_floor.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
