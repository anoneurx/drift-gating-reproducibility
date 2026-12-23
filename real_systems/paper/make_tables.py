#!/usr/bin/env python3
"""Supplement tables generated from result files (no numbers typed by hand).
S-WAKMan: results/frozen/c1_broaden/summary.json. S-CW: frozen held-out + lcs_primary independent corpora.
Writes tables/*.tex."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent if (HERE.parent / "simulation").exists() else Path.home() / "Projects/runtime-policy-switching"
ROOT = REPO / "simulation"
OUT = HERE / "tables"
OUT.mkdir(exist_ok=True)


def ci(d, k="trace_cluster"):
    x = d[k] if k in d else d
    return f"${x['mean']:+.4f}$ $[{x['ci_low']:+.4f}, {x['ci_high']:+.4f}]$"


def wakman():
    b = json.loads((ROOT / "results/frozen/c1_broaden/summary.json").read_text())["configs"]
    rows = []
    order = sorted(b, key=lambda k: (0 if k.startswith("two") else 1, b[k]["window"]))
    for k in order:
        v = b[k]
        pool = r"\{LRU, S3-FIFO\}" if k.startswith("two") else "five-policy"
        for est in ("cold", "warmup", "warm"):
            if est not in v:
                continue
            e = v[est]
            rows.append(f"{pool} & {v['window'] // 1000}k & {est} & {ci(e['delta_vs_LRU'], 'naive_pair')} & "
                        f"{ci(e['delta_vs_global_best'])} & {ci(e['live_minus_replay'])} \\\\")
    (OUT / "wakman.tex").write_text(
        "\\begin{tabular}{@{}llllll@{}}\n\\toprule\nPool & $W$ & Shadows & vs.\\ LRU (pair CI) & "
        "vs.\\ S3-FIFO (trace CI) & live $-$ replay \\\\\n\\midrule\n" + "\n".join(rows) +
        "\n\\bottomrule\n\\end{tabular}\n")


def cw():
    frames = []
    for name, path in (("Held-out", "results/frozen/holdout/state_aware.csv"),
                       ("UMass SPC", "results/lcs_primary/independent/state_aware.csv"),
                       ("Web + Azure", "results/lcs_primary/independent2/state_aware.csv")):
        d = pd.read_csv(ROOT / path)
        d = d[(d.pool == "modern5") & (d.beam_width == 4) & np.isclose(d.cost_frac, 0)].copy()
        d["err"] = d.independent_live_miss_ratio - d.independent_miss_ratio
        d["cw"] = d.C / d.window
        d["corpus"] = name
        frames.append(d)
    a = pd.concat(frames)
    rows = []
    bins = [(0, 0.1, r"$C/W<0.1$"), (0.1, 1, r"$0.1\le C/W<1$"), (1, np.inf, r"$C/W\ge 1$")]
    for name in ["Held-out", "UMass SPC", "Web + Azure", "All"]:
        d = a if name == "All" else a[a.corpus == name]
        cells = []
        for lo, hi, _ in bins:
            s = d[(d.cw >= lo) & (d.cw < hi)]
            cells.append(f"{len(s)} / {int((s.err.abs() >= 0.02).sum())} / "
                         + (f"${s.err.mean():+.4f}$" if len(s) else "---"))
        rows.append(f"{name} & {np.median(d.cw):.3f} & " + " & ".join(cells) + " \\\\")
    (OUT / "cw.tex").write_text(
        "\\begin{tabular}{@{}lllll@{}}\n\\toprule\nCorpus & median $C/W$ & " +
        " & ".join(b[2] for b in bins) + " \\\\\n\\midrule\n" + "\n".join(rows) +
        "\n\\bottomrule\n\\end{tabular}\n")


if __name__ == "__main__":
    wakman()
    cw()
    for p in sorted(OUT.glob("*.tex")):
        print(p.name)
        print(p.read_text())
