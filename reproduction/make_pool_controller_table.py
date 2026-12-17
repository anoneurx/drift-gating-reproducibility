#!/usr/bin/env python3
"""Table: the 17 pre-specified controllers vs static S3-FIFO in both pools (case study, family-macro, B=10,000)
and in the held-out modern6 study (trace-cluster). Inputs: results/reproduced_statistics/tost_controllers_vs_s3fifo
{,_modern6}.csv, results/lcs_primary/holdout/hc3_controllers.csv. Output: drift_gating_latex_source/table_controllers_pools.tex"""
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[1]
c6 = pd.read_csv(R / "results/reproduced_statistics/tost_controllers_vs_s3fifo.csv")
m6 = pd.read_csv(R / "results/reproduced_statistics/tost_controllers_vs_s3fifo_modern6.csv")
ho = pd.read_csv(R / "results/lcs_primary/holdout/hc3_controllers.csv")
pick = lambda d: d[(d.group == "primary") & (d.stat == "family_macro")].set_index("controller")
c6, m6, ho = pick(c6), pick(m6), ho[ho.group == "primary"].set_index("controller")
cell = lambda m, lo, hi: f"${m:+.4f}$ $[{lo:+.4f}, {hi:+.4f}]$"
rows = []
for k in sorted(ho.index, key=lambda k: m6.loc[k, "delta_mean"]):
    rows.append(f"{k} & {cell(c6.loc[k,'delta_mean'], c6.loc[k,'ci95_low'], c6.loc[k,'ci95_high'])} & "
                f"{cell(m6.loc[k,'delta_mean'], m6.loc[k,'ci95_low'], m6.loc[k,'ci95_high'])} & "
                f"{cell(ho.loc[k,'delta_mean'], ho.loc[k,'ci_low'], ho.loc[k,'ci_high'])} \\\\")
assert len(rows) == 17
tex = ("\\begin{tabular}{@{}lccc@{}}\n\\toprule\n & \\multicolumn{2}{c}{Case study (88 traces, family-macro)} & Held out (53 traces) \\\\\n"
       "\\cmidrule(lr){2-3}\\cmidrule(l){4-4}\nController & \\texttt{controller6} & \\texttt{modern6} & \\texttt{modern6} \\\\\n\\midrule\n"
       + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
(R / "drift_gating_latex_source/table_controllers_pools.tex").write_text(tex)
print(tex)
