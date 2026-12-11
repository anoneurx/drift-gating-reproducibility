#!/usr/bin/env python3
"""Build the claim-vs-HAP-verdict LaTeX table from results/c1_broaden/summary.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S = json.loads((ROOT / "results/c1_broaden/summary.json").read_text())
POOLNAME = {"two": r"\{LRU, S3-FIFO\}", "modern5": r"\texttt{modern5}"}
VARNAME = {"cold": "cold", "warmup": r"warm-up $W/4$", "warm": "warm"}
ROWS = [("two", 50000, "cold"), ("two", 50000, "warmup"), ("two", 50000, "warm"),
        ("two", 10000, "cold"), ("two", 250000, "cold"),
        ("modern5", 50000, "cold"), ("modern5", 50000, "warmup"), ("modern5", 50000, "warm"),
        ("modern5", 250000, "cold"), ("modern5", 250000, "warm")]


def ci(x, sign=True):
    f = "{:+.4f}" if sign else "{:.4f}"
    return (f.format(x["mean"]) + " [" + f.format(x["ci_low"]) + ", " + f.format(x["ci_high"]) + "]").replace("+", "$+$").replace("-", "$-$")


lines = [r"\begin{table*}[t]", r"\centering", r"\scriptsize",
         r"\caption{WAKMan's switching rule (published claim: higher hit rate than LRU and lowest mean regret) under a naive comparison and under HAP, on the 159 held-out pairs (exploratory except the first row, which is the pre-specified C1 audit; ``yes'' = beats LRU naively but is reliably worse than the best static policy, ``no gain'' = indistinguishable from it). Differences are live miss ratio of the rule minus the comparator (negative favours the rule). Naive: pair-level bootstrap CI against LRU. HAP: trace-cluster CI against the pool's global best static policy, and P2 live minus replay. Source: \texttt{results/c1\_broaden/summary.json}.}",
         r"\label{tab:wakman}", r"\setlength{\tabcolsep}{3pt}",
         r"\begin{tabular}{@{}llllllc@{}}", r"\toprule",
         r"Pool & $W$ & Shadows & Naive: vs LRU (pair CI) & HAP: vs best static (cluster CI) & P2: live $-$ replay & Reversal \\", r"\midrule"]
for pool, W, v in ROWS:
    c = S["configs"].get(f"{pool}_w{W}")
    if not c or "incomplete" in c:
        continue
    x = c[v]
    naive = x["delta_vs_LRU"]["naive_pair"]
    hap = x["delta_vs_global_best"]["trace_cluster"]
    lr = x["live_minus_replay"]
    if (pool, W, v) == ("two", 50000, "cold"):  # pre-specified C1 audit: use its own summary
        c1 = json.loads((ROOT / "results/c1_published_switching/summary.json").read_text())["primary_W50000"]
        naive = c1["WK1_delta_vs_LRU"]["naive_pair"]
        hap = c1["WK2_delta_vs_global_best"]["trace_cluster"]
        lr = c1["WK3_live_minus_replay"]["trace_cluster"]
    rev = "yes" if (x["beats_LRU_naive_pair"] and x["worse_than_global_best"]) else (
        "no gain" if x["beats_LRU_naive_pair"] and not x["beats_global_best"] else r"no ($<\delta$)")
    lines.append(f"{POOLNAME[pool]} & {W//1000}k & {VARNAME[v]}{' (C1)' if (pool, W, v) == ('two', 50000, 'cold') else ''} & {ci(naive)} & {ci(hap)} ({c['global_best_static']}) & {ci(lr)} & {rev} \\\\")
lines += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
(ROOT / "reports/c1_broaden_table.tex").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
