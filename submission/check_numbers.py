"""Check the numbers in the abstract, the highlights, the cover letter, the conclusion and the kernel
sections against the result files, and write the list of claims to docs/CLAIMS.md.

Each claim is a piece of the text with its numbers left open. The numbers are computed from the results,
filled in, and the piece must then be found in the text. In the abstract and the conclusion every other
number must be in STATIC with a reason. Exits 1 on any mismatch.

Usage: .venv/bin/python submission/check_numbers.py     (submission/regenerate.sh runs it last)
"""
import json
import re
import statistics as st
import sys

from make_figures import ROOT, latest

M = ROOT / "submission" / "manuscript"


def js(p):
    return json.loads((ROOT / p).read_text())


def flat(s):
    s = re.sub(r"(?<!\\)%.*", "", s)
    return re.sub(r"\s+", " ", s.replace("~", " ").replace("\\%", "%").replace("$", ""))


body = (M / "body.tex").read_text()
TEXT = {"abstract": flat((M / "abstract.tex").read_text()), "conclusion": flat(body[body.index(r"\section{Conclusion}"):]),
        "body": flat(body), "highlights": flat((ROOT / "submission/highlights.txt").read_text()),
        "cover letter": flat((ROOT / "submission/cover_letter.md").read_text())}

R5 = "results/r5/"
ab, c5, d5, e5, f5, g5 = (js(f"{R5}{x}.json") for x in ("r5ab", "r5c", "r5d", "r5e", "r5f", "r5g"))
L = "lru_to_lfu"
stale = {s: 100 * ab["servers"][s]["directions"][L]["minus_static"]["stock"]["mean_diff"] for s in ("redis", "valkey")}


def share(d):  # removed share of the penalty, % for eager and lazy
    return [-100 * d["minus_stock"][m]["mean_diff"] / d["minus_static"]["stock"]["mean_diff"] for m in ("eager", "lazy")]


small = [x for s in ("redis", "valkey") for x in share(ab["servers"][s]["directions"][L])]
large = share(c5["directions"][L])
block = {(b["mode"], b["direction"], b["keys"]): b["lru_translate_usec"]["mean"] / 1e3
         for b in json.loads((latest("results/r2/2*") / "analysis.json").read_text())["B"] if "lru_translate_usec" in b}
eager4, lazy_max = block["eager", L, 4000000] / 1e3, max(v for (m, d, k), v in block.items() if m == "lazy")
P = d5["pooled"]
key = next(k for k in P if "lazy" in k and "stock" in k)
tr = P[key]
tr_ci = sorted(-100 * x for x in tr["t_ci"])
tot = {k.split("|")[1]: 100 * v["mean_diff"] for k, v in P.items() if k.startswith("total|")}
ctrl = {k: v for k, v in tot.items() if not k.startswith("schedule")}
ratios = [t["ratio"] for t in f5["tests"] if t["measure"] == "p99_us"]
T5 = {(t["cgroup_mib"], t["toggle"], t["measure"]): t for t in f5["tests"]}
big = [T5[2048, "classic_to_mglru", m] for m in ("p99_us", "max_us")]
k2 = json.loads((latest("results/k2/2*") / "analysis.json").read_text())
k2ms = {(e["condition"], e["size_gib"]): 1e3 * e["toggle_s"]["mean"] for e in k2 if "toggle_s" in e}
slope = sorted((k2ms[c, 4] - k2ms[c, 0.25]) / 3.75 for c in ("classic_to_mglru", "mglru_to_classic"))
pop = js(R5 + "starting_effect.json")["r3"]["workloads"]["popularity_shift"]["conditions"]
stock, fixed = g5["swap"], g5["swap-mglrufix"]
tog = {k: st.mean(v["toggle_ms"]) for k, v in f5["cells"].items()}
r6, r6e, head = js("results/r6/r6.json"), js("results/r6/r6e.json")["directions"], js("results/r6/headroom.json")
R6, SRC6 = r6["traces"]["pooled"], "results/r6/r6.json"
bb = {k: [100 * x for x in (v["mean_diff"], *v["t_ci"])] for k, v in R6["behind_best"].items()}
wc = {k: 100 * v for k, v in R6["worst_cell_behind_best"].items()}
syn = {(w, c): [100 * x for x in (v["mean_diff"], *v["t_ci"])] for w, e in r6["synthetic"]["workloads"].items()
       for c, v in e["minus_better_static"].items()}
app = {k: 100 * v["mean_diff"] for k, v in r6["app"]["pooled"]["behind_best"].items()}
m2 = {(d, n): sorted(abs(100 * x) for x in (v["mean_diff"], *v["t_ci"])) for d, e in r6e.items() for n, v in e.items()}
assert R6["n_traces"] == 25 and R6["cells"] == 50 and not r6["traces"]["pacing"]["slow_runs"] and not r6["app"]["pacing"]["slow_runs"]
assert not R6["non_inferior"]["holds"] and min(bb, key=lambda k: bb[k][0]) == "ledger_from_lfu"
assert all(R6["ledger_minus"][c]["p_holm"] > 0.05 for c in ("static_lru", "static_lfu", "shadow_from_lru", "shadow_from_lfu"))
k2f = {(e["condition"], e["size_gib"]): 1e3 * e["toggle_s"]["mean"]
       for e in json.loads((latest("results/k2_fix/2*") / "analysis.json").read_text()) if "toggle_s" in e}
slope_f = sorted((k2f[c, 4] - k2f[c, 0.25]) / 3.75 for c in ("classic_to_mglru", "mglru_to_classic"))
k3f = json.loads((latest("results/k3_fix/2*") / "analysis.json").read_text())
assert k3f["best_static"] == "static_classic"
k3d = [k3f["decision"][k]["runtime_s"][c] for k in ("oracle_minus_best_static", "online_minus_best_static") for c in ("mean_diff", "ci_low", "ci_high")]
onl, sch, mvc = e5["online_minus_better_static"], e5["schedule_minus_better_static"], e5["mglru_minus_classic"]
r5f_runs = [json.loads(x) for x in open(latest("results/r5f/2*") / "runs.jsonl")]
io = {c: st.mean(r["io_mib"] for r in r5f_runs if r["cgroup_mib"] == 2048 and r["condition"] == c)
      for c in ("control_classic", "control_mglru")}
assert pop["online_patched"]["total"]["mean_diff"] < 0 < pop["online_stock"]["total"]["mean_diff"]
assert all(x > 0 for x in tot.values()) and e5["better_static"] == "static_classic"
assert onl["seeds_with_same_sign"] == 10
assert lazy_max < 10, lazy_max
r7, r7b = js("results/r7/r7a.json"), js("results/r7/r7b.json")
R7, SRC7 = r7["pooled"], "results/r7/r7a.json"
assert not r7["pacing"]["slow_runs"] and R7["n_traces"] == 90 and R7["better_than_both"] and not R7["non_inferior"]["holds"]
assert all(R7["ledger_minus"][c]["p_holm"] < 0.001 for c in ("static_lfu", "static_lru")) and not any(e["slow_runs"] for e in r7b.values())
bb7 = {k: [100 * x for x in (v["mean_diff"], *v["t_ci"])] for k, v in R7["behind_best"].items()}
lm7 = {k: [-100 * x for x in (v["mean_diff"], v["t_ci"][1], v["t_ci"][0])] for k, v in R7["ledger_minus"].items()}
wc7 = {k: 100 * v for k, v in R7["worst_cell_behind_best"].items()}
src7 = {k: [100 * x for x in (v["ledger_minus"][c]["mean_diff"], *v["ledger_minus"][c]["t_ci"])]
        for k, v, c in ((k, v, "static_lfu" if k == "cloudphysics" else "static_lru") for k, v in r7["by_source"].items()) if k != "alibaba"}
ali = max(r7["by_source"]["alibaba"]["ledger_minus"][c]["p"] for c in ("static_lfu", "static_lru"))
assert all(r7["by_source"]["alibaba"]["ledger_minus"][c]["mean_diff"] < 0 for c in ("static_lfu", "static_lru")) and ali <= 0.006
r8, r8b = js("results/r8/r8a.json"), js("results/r8/r8b.json")
R8, SRC8, SRC8B = r8["pooled"], "results/r8/r8a.json", "results/r8/r8b.json"
assert not r8["pacing"]["slow_runs"] and R8["n_traces"] == 50 and R8["better_than_both"] and R8["lower_price_helps"] and R8["non_inferior"]["holds"]
assert all(R8["new_minus"][c]["p_holm"] < 0.001 for c in ("ledger_from_lfu", "static_lfu", "static_lru")) and not r8b["slow_runs"] and r8b["new_better"]
bb8 = {k: [100 * x for x in (v["mean_diff"], *v["t_ci"])] for k, v in R8["behind_best"].items()}
nm8 = {k: [-100 * x for x in (v["mean_diff"], v["t_ci"][1], v["t_ci"][0])] for k, v in R8["new_minus"].items()}
om8 = {k: -100 * v["mean_diff"] for k, v in R8["old_minus"].items()}
assert max(v["p"] for v in R8["old_minus"].values()) < 0.01
wc8 = {k: 100 * v for k, v in R8["worst_cell_behind_best"].items()}
s8 = r8["by_source"]
src8 = {k: [100 * x for x in (v["mean_diff"], *v["t_ci"])] for k, v in (("alibaba", s8["alibaba"]["behind_best"]["ledger5_from_lfu"]),
        ("tencent", s8["tencent"]["behind_best"]["ledger5_from_lfu"]), ("tencent_lru", s8["tencent"]["new_minus"]["static_lru"]))}
wil8 = max(R8["new_minus"][c]["wilcoxon_p"] for c in R8["new_minus"])
sh8 = {k: 100 * v for k, v in r8b["share_removed"].items()}
b8 = {k: [100 * x for x in (r8b[k]["mean_diff"], *r8b[k]["t_ci"])] for k in ("stale_minus_static", "lazy_minus_stale", "new_minus_stale", "new_minus_lazy")}
assert r8b["new_minus_lazy"]["seeds_with_same_sign"] == 10 and r8b["new_minus_lazy"]["p"] < 0.001
m7 = {(j, d, n): [100 * x for x in (v["mean_diff"], *v["t_ci"])] for j, e in r7b.items() for d, g in e["directions"].items() for n, v in g.items()}
four = sorted([m2[L, "stale_minus_static"][1]] + [m7[j, L, "stale_minus_static"][0] for j in r7b])
lazy7 = sorted(-m7[j, L, "lazy_minus_stale"][0] for j in r7b)
assert all(m7[j, "lfu_to_lru", "stale_minus_static"][2] < 0 < m7[j, "lfu_to_lru", "lazy_minus_stale"][1] for j in r7b)


def r(x, n=2):
    return f"{x:.{n}f}"


A, C, B, H, V = "abstract", "conclusion", "body", "highlights", "cover letter"
CLAIMS = [  # places, text, numbers, source, how
    ([A], "missed {} and {} percentage points", [r(stale["redis"]), r(stale["valkey"])], R5 + "r5ab.json",
     "unmodified minus static LFU, mean of 10 windows, 20 seeds"),
    ([C], "missed {} and {} points", [r(stale["redis"]), r(stale["valkey"])], R5 + "r5ab.json", "as above"),
    ([H, B], "2.4 to 2.5 points", [], R5 + "r5ab.json", "the same two values, rounded"),
    ([A, C], "removed {}% to {}% of the", [r(min(small), 0), r(max(small), 0)], R5 + "r5ab.json",
     "eager and lazy, both servers: saved / penalty"),
    ([C], "{}% to {}% with a cache eight times", [r(min(large), 0), r(max(large), 0)], R5 + "r5c.json", "the same for R5c"),
    ([A], "under 10 ms at four million keys, the eager one {} s", [r(eager4)], "results/r2/ (repeat on the idle machine)",
     f"handler time at 4 million keys; slowest lazy mean {lazy_max:.1f} ms"),
    ([C], "pause below 10 ms at four million keys and no per-object memory; the eager variant pauses the server for {} s",
     [r(eager4)], "results/r2/", "as above"),
    ([A], "by {} points,", [r(-100 * tr["mean_diff"])], R5 + "r5d.json",
     "schedule, lazy minus unmodified, 14 trace means"),
    ([C], "ratio of a switching schedule by {} points", [r(-100 * tr["mean_diff"])], R5 + "r5d.json", "as above"),
    ([C], "by {} to {} points. For controllers", [r(min(ctrl.values())), r(max(ctrl.values()))], R5 + "r5d.json",
     f"five controllers minus better static; lazy schedule {tot['schedule_lazy']:.2f} lies between"),
    ([C], "into a gain of {} points", [r(-100 * pop["online_patched"]["total"]["mean_diff"])], R5 + "starting_effect.json",
     "window controller on popularity_shift, R3"),
    ([A], "raised p99 latency by a factor of {} to {}.", [r(min(ratios), 0), r(max(ratios), 0)], R5 + "r5f.json", "p99 ratios of Table 7"),
    ([C], "by a factor of {} to {},", [r(min(ratios), 0), r(max(ratios), 0)], R5 + "r5f.json", "p99 ratios of Table 7"),
    ([H], "p99 latency {} to {} times", [r(min(ratios), 0), r(max(ratios), 0)], R5 + "r5f.json", "p99 ratios of Table 7"),
    ([A, C], "out-of-memory kill in {} of {} guests", [stock["killed"], stock["guests"]], R5 + "r5g.json",
     f"fixed kernel: {fixed['killed']} of {fixed['guests']}"),
    ([C], "at {} to {} ms per GiB", [r(slope[0], 0), r(slope[1], 0)], "results/k2/", "(4 GiB - 0.25 GiB) / 3.75, both directions"),
    ([B], "after {} to {} flips", [min(stock["toggles"]), max(stock["toggles"])], R5 + "r5g.json", "toggles before the kill"),
    ([B], "over {} to {} flips each", [min(fixed["toggles"]), max(fixed["toggles"])], R5 + "r5g.json", "toggles, all survived"),
    ([B], "MGLRU took {} s longer than classic", [r(mvc["runtime"]["mean_diff"])], R5 + "r5e.json", "total run time"),
    ([B], "(p = {}, the first p = {})", [r(mvc["anon_zipf_again"]["p_holm"]), r(mvc["anon_zipf"]["p_holm"])], R5 + "r5e.json", "Holm"),
    ([B], "took {} s longer than static classic in the file loop, and ended level with it (+{} s, CI {} to {})",
     [r(e5["mean_s"]["schedule"]["file_loop"] - e5["mean_s"]["static_classic"]["file_loop"]), r(sch["mean_diff"]),
      r(sch["t_ci"][0]), r(sch["t_ci"][1])], R5 + "r5e.json", "schedule minus static classic"),
    ([B], "by {} s on average (CI {} to {}, Holm-adjusted p = {})", [r(onl["mean_diff"]), *(r(x) for x in onl["t_ci"]),
     r(onl["p_holm"], 3)], R5 + "r5e.json", "online minus static classic"),
    ([B], "raised the p99 latency from {} to {} ms and the slowest request from {} to {} ms",
     [r(v / 1e3) for t in big for v in (t["geomean_control_us"], t["geomean_us"])], R5 + "r5f.json", "geometric means, 2 GiB"),
    ([B], "took {} ms (classic to MGLRU) and {} ms (MGLRU to classic) at 2 GiB, and {} and {} ms at 512 MiB",
     [r(tog[f"{z}|{c}"], 1) for z in (2048, 512) for c in ("classic_to_mglru", "mglru_to_classic")], R5 + "r5f.json", "mean write time"),
    ([B], "about {} times as much data", [r(io["control_classic"] / io["control_mglru"], 0)], "results/r5f/", "file reader, control guests"),
    ([A], "four other machines, two ARM, gave {} to {}", [r(four[0]), r(four[-1])], "results/r6/r6e.json, results/r7/r7b.json", "R6e and R7b, 8 seeds each"),
    ([V], "gave {} to {} points", [r(four[0]), r(four[-1])], "results/r7/r7b.json", "as above"),
    ([B], "cost {} points for Redis on the Neoverse-V3, {} for Valkey on the Neoverse-N2 and {} for Valkey on the Xeon, and lazy translation saved {} to {} points",
     [*(r(m7[j, L, "stale_minus_static"][0]) for j in ("arm_redis", "arm_valkey", "x86_valkey")), r(lazy7[0]), r(lazy7[-1])], "results/r7/r7b.json", "8 seeds each"),
    ([B], "All {} runs kept their rate", [sum(e["runs"] for e in r7b.values())], "results/r7/r7b.json", "48 runs x 3 jobs"),
    ([A], "In planned tests on {} unseen traces, a controller built from these results beat always-LFU and always-LRU (Holm-adjusted p < 0.001); with a lower switching price it came within {} points",
     [R7["n_traces"] + R8["n_traces"], r(bb8["ledger5_from_lfu"][0])], SRC7 + ", " + SRC8, "R7a and R8a: all primary tests against static LFU and LRU p_Holm < 0.001; R8a price 0.05 behind best"),
    ([A], "penalty, {}% with a larger counter limit", [r(sh8["lazy_new"], 0)], SRC8B, "R8b, share of the stale penalty removed, limit 15"),
    ([C], "seeds, removed {}%", [r(sh8["lazy_new"], 0)], SRC8B, "as above"),
    ([C], "On {} further traces, with a lower switching price chosen by simulation, it missed {} points less than always LFU and {} less than always LRU, and came within {} points of the better static policy, inside the margin of 0.25",
     [R8["n_traces"], r(nm8["static_lfu"][0]), r(nm8["static_lru"][0]), r(bb8["ledger5_from_lfu"][0])], SRC8, "R8a, 50 trace means, three primary tests; margin fixed in PLAN_R6"),
    ([V], "On {} more traces, with a lower switching price fixed in advance, it again beat both and came within {} points", [R8["n_traces"], r(bb8["ledger5_from_lfu"][0])], SRC8, "as above"),
    ([B], "removed {}%, {}%, {}%, {}% and {}% of the penalty", [r(100 * x, 0) for x in (0.629, 0.763, 0.807, 0.767, 0.466)], "docs/PLAN_R8.md, results/r8_design/", "design run, 3 seeds; values as recorded in the plan"),
    ([B], "the stale state cost {} points (CI {} to {}); lazy translation with limit 5 saved {} of them ({}%) and with limit 15 {} ({}%)",
     [*map(r, b8["stale_minus_static"]), r(-b8["lazy_minus_stale"][0]), r(sh8["lazy"], 0), r(-b8["new_minus_stale"][0]), r(sh8["lazy_new"], 0)], SRC8B, "R8b, 10 seeds"),
    ([B], "is {} points (CI {} to {}, p < 0.001), in favour of 15 on all ten seeds", [r(-b8["new_minus_lazy"][0]), r(-b8["new_minus_lazy"][2]), r(-b8["new_minus_lazy"][1])], SRC8B, "primary test"),
    ([B], "All {} runs kept their rate. The limit", [r8b["runs"]], SRC8B, "count"),
    ([B], "All {} runs kept their rate, and LRU was the better static policy in {} of the {} cells", [r8["pacing"]["runs"], R8["cells_lru_better"], R8["cells"]], SRC8, "count"),
    ([B], "missed {} points less than with price 0.10 (CI {} to {}, Holm-adjusted p < 0.001, ahead on {} of 50 traces), {} less than always LFU (CI {} to {}, p < 0.001, ahead on {}) and {} less than always LRU (CI {} to {}, p < 0.001, ahead on {})",
     [x for c in ("ledger_from_lfu", "static_lfu", "static_lru") for x in (*map(r, nm8[c]), R8["new_minus"][c]["traces_better"])], SRC8, "primary tests"),
    ([B], "the Wilcoxon test agrees (p \\le {})", [r(0.01) if wil8 <= 0.01 else r(wil8)], SRC8, f"largest Wilcoxon p {wil8:.4f}"),
    ([B], "It was {} points behind the better static policy of each cell (CI {} to {}), and its worst cell {} points, against {} for LFU and {} for LRU",
     [*map(r, bb8["ledger5_from_lfu"]), *(r(wc8[c]) for c in ("ledger5_from_lfu", "static_lfu", "static_lru"))], SRC8, "distance to better static"),
    ([B], "the upper end of the interval, {}, is below the margin of 0.25", [r(bb8["ledger5_from_lfu"][2])], SRC8, "margin met"),
    ([B], "It closed {}% of the distance between always LFU and the better static policy, and {}% of that of always LRU",
     [r(100 * R8["gap_closed"]["static_lfu"], 0), r(100 * R8["gap_closed"]["static_lru"], 0)], SRC8, "gap closed"),
    ([B], "(by {} and {} points, unadjusted p < 0.01), but its interval, {} to {}, does not clear", [r(om8["static_lfu"]), r(om8["static_lru"]), r(bb8["ledger_from_lfu"][1]), r(bb8["ledger_from_lfu"][2])], SRC8, "old price"),
    ([B], "level with the better static policy ({} points, CI -{} to {})", [r(src8["alibaba"][0]), r(-src8["alibaba"][1]), r(src8["alibaba"][2])], SRC8, "Alibaba, 25 traces"),
    ([B], "LRU was better in {} of 50 cells, it was again level with always LRU (-{} points, CI -{} to {}) and {} points behind the better static policy (CI {} to {})",
     [s8["tencent"]["cells_lru_better"], r(-src8["tencent_lru"][0]), r(-src8["tencent_lru"][1]), r(src8["tencent_lru"][2]), *map(r, src8["tencent"])], SRC8, "Tencent, 25 traces"),
    ([V], "missed {} points less than always using LFU and {} less than always using LRU", [r(lm7["static_lfu"][0]), r(lm7["static_lru"][0])], SRC7, "as above"),
    ([C], "missed {} points less than always LFU and {} less than always LRU", [r(lm7["static_lfu"][0]), r(lm7["static_lru"][0])], SRC7, "as above"),
    ([C], "stayed {} points behind the better static policy", [r(bb7["ledger_from_lfu"][0])], SRC7, "as above"),
    ([B], "All {} runs kept their rate. LRU was the better static policy in {} of the {} cells", [f'{r7["pacing"]["runs"]:,}', R7["cells_lru_better"], R7["cells"]], SRC7, "count"),
    ([B], "missed {} points less than always using LFU (CI {} to {}, Holm-adjusted p < 0.001) and was ahead on {} of the 90 traces",
     [*map(r, lm7["static_lfu"]), R7["ledger_minus"]["static_lfu"]["traces_better"]], SRC7, "primary test"),
    ([B], "it missed {} points less than always using LRU (CI {} to {}, p < 0.001) and was ahead on {}",
     [*map(r, lm7["static_lru"]), R7["ledger_minus"]["static_lru"]["traces_better"]], SRC7, "primary test"),
    ([B], "better static policy of each cell (CI {} to {}), and its worst cell {} points, against {} for LFU and {} for LRU",
     [r(bb7["ledger_from_lfu"][1]), r(bb7["ledger_from_lfu"][2]), *(r(wc7[c]) for c in ("ledger_from_lfu", "static_lfu", "static_lru"))], SRC7, "worst cell"),
    ([B], "the upper end of {} is above 0.25", [r(bb7["ledger_from_lfu"][2])], SRC7, "margin missed"),
    ([B], "it was {} points ahead of the shadow controller started in LFU (CI {} to {}, unadjusted p = {})",
     [*map(r, lm7["shadow_from_lfu"]), r(R7["ledger_minus"]["shadow_from_lfu"]["p"], 3)], SRC7, "secondary"),
    ([B], "it was level with always LFU (-{} points, CI -{} to {})", [r(-src7["cloudphysics"][0]), r(-src7["cloudphysics"][1]), r(src7["cloudphysics"][2])], SRC7, "CloudPhysics, 30 traces"),
    ([B], "it was level with always LRU (-{} points, CI -{} to {})", [r(-src7["tencent"][0]), r(-src7["tencent"][1]), r(src7["tencent"][2])], SRC7, "Tencent, 30 traces"),
    ([B], "where LFU was better in {} of 60 cells", [60 - r7["by_source"]["cloudphysics"]["cells_lru_better"]], SRC7, "count"),
    ([B], "where LRU was better in {} of 60 cells", [r7["by_source"]["tencent"]["cells_lru_better"]], SRC7, "count"),
    ([B], "cost {} points there (CI {} to {}), and lazy translation saved {} (CI {} to {})",
     [r(m2[L, n][i]) for n in ("stale_minus_static", "lazy_minus_stale") for i in (1, 0, 2)], "results/r6/r6e.json", "8 seeds"),
    ([B], "by {} points (CI {} to {}), and lazy translation was {} points worse than none (CI {} to {})",
     [r(m2["lfu_to_lru", n][i]) for n in ("stale_minus_static", "lazy_minus_stale") for i in (1, 0, 2)], "results/r6/r6e.json", "8 seeds"),
    ([C], "came within {} points of the better static policy, which no operator knows in advance. It was closer than always using LFU ({}) or always using LRU ({})",
     [r(bb[c][0]) for c in ("ledger_from_lfu", "static_lfu", "static_lru")], SRC6, "distance to the better static policy, 25 trace means; no primary test significant"),
    ([V], "came within {} points", [r(bb["ledger_from_lfu"][0])], SRC6, "as above"),
    ([B], "{} points behind on average (CI {} to {}). Always using LFU was {} points behind and always using LRU {}.",
     [*(r(x) for x in bb["ledger_from_lfu"]), r(bb["static_lfu"][0]), r(bb["static_lru"][0])], SRC6, "as above"),
    ([B], "{} points behind, against {} for LFU and {} for LRU", [r(wc[c]) for c in ("ledger_from_lfu", "static_lfu", "static_lru")], SRC6, "worst cell"),
    ([B], "LFU was the better static policy in {} of the 50 cells and LRU in {}", [50 - R6["cells_lru_better"], R6["cells_lru_better"]], SRC6, "count"),
    ([B], "with an upper end of {} against 0.25", [r(bb["ledger_from_lfu"][2])], SRC6, "margin missed"),
    ([B], "was {} points behind, and the ledger controller's lead over it, {} points, is indistinguishable from zero (p = {})",
     [r(bb["shadow_from_lfu"][0]), r(-100 * R6["ledger_minus"]["shadow_from_lfu"]["mean_diff"]), r(R6["ledger_minus"]["shadow_from_lfu"]["p"])], SRC6, "primary test"),
    ([B], "only {} points on average over the 28 cells, and less than 0.05 points in {} of them",
     [r(100 * head["r5d"]["mean"]), head["r5d"]["cells_below_0.05_points"]], "results/r6/headroom.json", "per-window best of the static servers"),
    ([B], "{} points on average, and less than 0.05 in {} of 50 cells", [r(100 * head["r6a"]["mean"]), head["r6a"]["cells_below_0.05_points"]],
     "results/r6/headroom.json", "the same for R6a"),
    ([B], "static LFU was {} points (CI {} to {})", [r(x) for x in syn["scan_bursts", "ledger_from_lfu"]], SRC6, "R6b, 10 seeds"),
    ([B], "ended {} points behind static LRU (CI {} to {}", [r(x) for x in syn["popularity_shift", "ledger_from_lfu"]], SRC6, "R6b, 10 seeds"),
    ([B], "again gained there, {} points (CI {} to {}), and again lost on \\emph{{scan\\_bursts}}, {} points",
     [r(-syn["popularity_shift", "window_from_lru"][0]), r(-syn["popularity_shift", "window_from_lru"][2]), r(-syn["popularity_shift", "window_from_lru"][1]), r(syn["scan_bursts", "window_from_lru"][0])], SRC6, "R6b"),
    ([B], "static LRU was {} points behind the better policy on average, and the controllers that started in LRU remained {} to {} points behind",
     [r(app["static_lru"]), r(min(app[c] for c in app if "from_lru" in c)), r(max(app[c] for c in app if "from_lru" in c))], SRC6, "R6c, 20 traces"),
    ([B], "to {} ms (MGLRU to classic) and {} ms (classic to MGLRU) at 4 GiB, or {} to {} ms per GiB",
     [r(k2f["mglru_to_classic", 4], 1), r(k2f["classic_to_mglru", 4], 1), r(slope_f[0], 0), r(slope_f[1], 0)], "results/k2_fix/", "repeat, fixed kernel"),
    ([B], "again the fastest, at {} s. The schedule took {} s longer (CI {} to {}) and the online switcher {} s longer (CI {} to {})",
     [r(k3f["conditions"]["static_classic"]["runtime_s"]["mean"]), *map(r, k3d)], "results/k3_fix/", "repeat, fixed kernel"),
    ([V], "{} of {} guests", [stock["killed"], stock["guests"]], R5 + "r5g.json", "unmodified kernel"),
]
STATIC = {  # numbers that are not results
    "8.0.6": "Redis version", "9.2.2": "Valkey version", "6.6.165": "kernel version", "6.6": "kernel series",
    "100": "ten 10 s windows after the switch", "14": "number of traces in R5d", "25": "number of traces in R6a", "90": "number of traces in R7a", "50": "number of traces in R8a", "0.25": "margin fixed in PLAN_R6", "5": "counter limit of the paper's patch", "15": "counter limit fixed in PLAN_R8", "0.10": "R6 price", "0.001": "p-value threshold", "95": "confidence level", "99": "percentile",
}


def main():
    bad, rows, seen = [], [], {A: [], C: []}
    for places, text, nums, src, how in CLAIMS:
        want = text.strip().format(*nums)
        for p in places:
            i = TEXT[p].find(want)
            if i < 0:
                bad.append(f"{p}: not found: {want}")
            elif p in seen:
                seen[p].append((i, i + len(want)))
        rows.append(f"| {', '.join(places)} | {want} | `{src}` | {how} | {'matches' if not any(want in b for b in bad) else 'MISMATCH'} |")
    for p, spans in seen.items():
        for m in re.finditer(r"(?<![\w-])\d[\d.]*\d|(?<![\w-])\d(?!\w)", TEXT[p]):
            if not any(a <= m.start() < b for a, b in spans) and m[0] not in STATIC and not (m[0] == "p99"):
                bad.append(f"{p}: number without a claim: {m[0]} in '{TEXT[p][max(0, m.start() - 40):m.end() + 20]}'")
    (ROOT / "docs/CLAIMS.md").write_text("\n".join([
        "# Claims and their sources", "",
        "Written by `submission/check_numbers.py`. Each number is computed from the result files and searched for in the",
        "text. The analyses themselves are recomputed from the raw runs by `experiments.verify_results` (R1-R4, K1-K3) and",
        "`experiments.verify_r5` (R5) and `experiments.verify_r6` (R6) and `experiments.verify_r7` (R7). Tables and figures are generated and need no entry here. \"Matches\" means checked by",
        "program. The authors still have to read and confirm each claim (column \"Author\").", "",
        "| Where | Text | Source | How | Program check | Author |", "|---|---|---|---|---|---|",
        *(x + " |" for x in rows), "", "Numbers in the abstract and the conclusion that are not results: "
        + "; ".join(f"{k} ({v})" for k, v in STATIC.items()) + ".", ""]))
    print(f"{len(CLAIMS)} claims checked, {len(bad)} problems")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
