#!/usr/bin/env python3
"""Generate the manuscript counterexample table from asserted raw test output."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "results" / "raw" / "oracle_counterexamples.csv"
CONFIG = ROOT / "configs" / "oracle_counterexamples.json"
OUTPUT = ROOT / "drift_gating_latex_source" / "oracle_counterexamples.tex"

def main():
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite {OUTPUT}")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    specs = {item["id"]: item for item in config["examples"]}
    expected_ids = set(specs)
    with RAW.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if {row["example"] for row in rows} != expected_ids:
        raise ValueError("raw counterexample rows do not match configuration")

    lines = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Hand-checked examples comparing the independent-replay DP with state-carrying execution. Independent replay runs each policy continuously over the complete trace, preserving its own state across the indicated segments or windows.}",
        r"\label{tab:oracle-counterexamples}",
        r"\small",
        r"\begin{tabular}{lrrl}",
        r"\toprule",
        r"Example & Independent replay & State carrying & State-carrying schedule \\",
        r"\midrule",
    ]
    for row in rows:
        spec = specs[row["example"]]
        if "segment_lengths" in spec:
            label = rf"$C={spec['capacity']}$, full trace (segments {','.join(map(str, spec['segment_lengths']))})"
        elif row["example"] == "three_phase_dp_schedule":
            label = rf"Three-phase ($C={spec['capacity']}$, $W={spec['window_length']}$), $\beta=0$"
        else:
            label = (
                rf"$C={spec['capacity']}$, {spec['windows']} windows "
                rf"($W={spec['window_length']}$), $\beta={float(spec['switch_cost']) / spec['capacity']:.0f}$"
            )
        schedule = row["state_carrying_schedule"].replace("->", r"$\to$")
        lines.append(
            f"{label} & {int(row['independent_replay_misses'])} & "
            f"{int(row['state_carrying_misses'])} & {schedule} \\\\"
        )
    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ])
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} verified rows to {OUTPUT}")


if __name__ == "__main__":
    main()
