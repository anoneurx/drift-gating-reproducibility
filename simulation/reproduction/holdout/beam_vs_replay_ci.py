"""Exploratory: trace-cluster CI for state-aware beam MR minus independent-replay oracle MR
(held-out corpus, beta=0, beam width 4). Negative = beam beats the replay oracle's value.
Same bootstrap as analyze_holdout.py (B=10,000)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import analyze_holdout as A
out = {}
for pool in ["modern6", "controller6"]:
    d = A.state_aware(pool, 0.0)
    diff = d.stateaware_miss_ratio - d.independent_miss_ratio
    r = A.both(diff, d, [20261210, 77])
    r["counts"] = {"beam_better": int((diff < -1e-12).sum()), "beam_worse": int((diff > 1e-12).sum()),
                   "tied": int((diff.abs() <= 1e-12).sum())}
    r["mean_beam_mr"] = float(d.stateaware_miss_ratio.mean()); r["mean_replay_mr"] = float(d.independent_miss_ratio.mean())
    out[pool] = r
p = Path("results/holdout/exploratory_beam_vs_replay.json")
p.write_text(json.dumps({"label": "exploratory", "quantity": "beam MR minus replay-oracle MR, beta=0, B=4", **out}, indent=1))
print(json.dumps(out, indent=1))
