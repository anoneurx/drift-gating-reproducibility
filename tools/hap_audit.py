#!/usr/bin/env python3
"""hap_audit.py -- one-command Headroom Audit Protocol (HAP, steps P1-P6).

Two ways to run it:

  1. On a trace (runs the simulator src/pathA_sim; no policy is reimplemented here):
       python3 tools/hap_audit.py --trace T.bin --pool modern6 \
           --capacities 0.01,0.05,0.10 --window 50000 --delta 0.02 [--out DIR]
     The trace is raw little-endian uint32 page/object IDs (the format of traces_holdout/*.bin).
     IDs are remapped to dense first-touch order. For every capacity the tool runs
       --mode all (or oracle with --skip-controllers)  -> static policies (P4) and controllers (P5)
       --mode stateaware --beam 4 --cost-fracs 0,1      -> P1 replay DP, P2 live audit, P6 beam
       a support-matched Zipf control (alpha 1.1), --mode stateaware --beam 1 --cost-fracs 0 -> P3
     exactly as reproduction/holdout/run_holdout.py does, then audits the results.

  2. On existing per-pair results (no simulation):
       python3 tools/hap_audit.py --pairs-dir results/lcs_primary/holdout/pairs --pool modern6

Output: one line per Table 1 step (value, 95% cluster-bootstrap CI, validity condition, decision)
and a JSON summary. Intervals resample clusters (trace by default, or families from --families,
a CSV with columns trace,family). Bootstrap seeds follow reproduction/holdout/analyze_holdout.py,
so on the held-out pairs the tool reproduces HC1-HC5 of results/lcs_primary/holdout/summary.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "src/pathA_sim"
B = 10_000
POOL_POLICIES = {"modern6": ["LRU", "2Q", "S3-FIFO", "ARC", "CAR", "SIEVE"],
                 "modern5": ["LRU", "2Q", "S3-FIFO", "ARC", "SIEVE"],
                 "controller6": ["LRU", "LFU-A", "2Q", "MRU", "S3-FIFO", "ARC"]}
# The 17 controllers pre-specified in the paper (sorted; P5 Holm family).
PRESPECIFIED = ["ADWIN-high", "ADWIN-low", "ADWIN-med", "CUSUM-high", "CUSUM-low", "CUSUM-med",
                "ContShadow", "OracleTrig", "PH-high", "PH-low", "PH-med", "Periodic-high",
                "Periodic-low", "Periodic-med", "Random-high", "Random-low", "Random-med"]
MIN_CLUSTERS = 20  # P5 validity: about 20-30 independent clusters


# ----------------------------------------------------------------------------- statistics
def cluster_boot(values, clusters, seed):
    """Pair-weighted mean, percentile 95% CI and bootstrap draws, resampling clusters."""
    df = pd.DataFrame({"v": np.asarray(values, float), "c": np.asarray(clusters)})
    g = df.groupby("c").v.agg(["sum", "count"])
    sums, cnts = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(B, len(g)))
    boot = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return dict(mean=float(df.v.mean()), ci_low=float(lo), ci_high=float(hi),
                n_pairs=int(len(df)), n_clusters=int(len(g))), boot


def cluster_ci(values, clusters, seed):
    return cluster_boot(values, clusters, seed)[0]


def holm(pvals):
    order = np.argsort(pvals)
    m, adj, run = len(pvals), np.empty(len(pvals)), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


# ----------------------------------------------------------------------------- loading
def load_pairs_dir(d: Path):
    """Per-pair JSON files ({'policy': [...], 'state_aware': [...], ...}) or aggregated CSVs."""
    acc: dict[str, list] = {}
    files = sorted(d.glob("*.json"))
    if files:
        for f in files:
            for k, v in json.loads(f.read_text()).items():
                acc.setdefault(k, []).extend(v)
        return {k: pd.DataFrame(v) for k, v in acc.items()}
    out = {}
    for name in ("policy", "state_aware", "p3_control", "controllers_modern6", "controllers"):
        p = d / f"{name}.csv"
        if p.exists():
            out[name] = pd.read_csv(p)
    if not out:
        sys.exit(f"no per-pair JSON or aggregated CSV files in {d}")
    return out


def numeric(df):
    for c in df.columns:
        if c not in ("trace", "family", "source", "pool", "policy", "controller", "trigger",
                     "budget", "best_static_policy", "final_source", "schedule", "stratum", "control"):
            try:
                df[c] = pd.to_numeric(df[c])
            except (ValueError, TypeError):
                pass
    return df


# ----------------------------------------------------------------------------- audit
def audit(tables, pool, delta, families=None):
    sa_all = numeric(tables["state_aware"].copy())
    clus_of = (lambda t: families.get(t, t)) if families else (lambda t: t)
    sa_all["cluster"] = sa_all.trace.map(clus_of)
    sa = lambda beta: sa_all[(sa_all.pool == pool) & (sa_all.beam_width == 4)
                             & np.isclose(sa_all.cost_frac, beta)].copy()
    d0, d1 = sa(0.0), sa(1.0)
    if d0.empty:
        sys.exit(f"no state-aware rows for pool {pool} at beam 4, cost 0")
    res, lines = {}, []
    ncl = d0.cluster.nunique()
    few = ncl < MIN_CLUSTERS
    cl_note = f"{ncl} clusters" + (f" (< {MIN_CLUSTERS}: intervals not reliable)" if few else "")

    # P1: independent-replay oracle gain over the per-pair best static policy
    g1 = d0.best_static_miss_ratio - d0.independent_miss_ratio
    p1 = cluster_ci(g1, d0.cluster, [20261210, 11])
    p1["pairs_ge_delta"] = int((g1 >= delta).sum())
    if not d1.empty:
        p1["beta1_mean"] = float((d1.best_static_miss_ratio - d1.independent_miss_ratio).mean())
    res["P1"] = p1
    lines.append(("P1 independent-replay oracle", p1, "model-relative; bounds live execution in neither direction",
                  f"screen only: never report as achievable or as a ceiling ({p1['pairs_ge_delta']} pairs >= delta)"))

    # P2: live audit of the P1 schedule
    dlt = d0.independent_live_miss_ratio - d0.independent_miss_ratio
    p2 = cluster_ci(dlt, d0.cluster, [20261210, 1])
    p2["counts"] = {"live_worse": int((dlt > 0).sum()), "live_better": int((dlt < 0).sum()),
                    "tied": int((dlt == 0).sum())}
    p2["pairs_abs_ge_delta"] = int((dlt.abs() >= delta).sum())
    excl = p2["ci_low"] > 0 or p2["ci_high"] < 0
    p2["ci_excludes_zero"] = bool(excl) if ncl >= 2 else None
    res["P2"] = p2
    c = p2["counts"]
    lines.append(("P2 live audit (live - replay)", p2,
                  "needed whenever switching cannot carry all policy state; " + cl_note,
                  f"|live - replay| >= delta on {p2['pairs_abs_ge_delta']}/{len(d0)} pairs; "
                  + ("no CI decision: one cluster" if ncl < 2 else
                   "CI excludes 0: P1 values must NOT be quoted as switching gains" if excl
                   else "CI includes 0: live and replay not distinguishable")
                  + f" (worse {c['live_worse']}, better {c['live_better']}, tied {c['tied']})"))

    # P3: noise floor on support-matched Zipf controls
    if "p3_control" in tables and not tables["p3_control"].empty:
        p3t = numeric(tables["p3_control"].copy())
        p3t = p3t[(p3t.pool == pool) & np.isclose(p3t.cost_frac, 0.0)]
        cg = p3t.best_static_miss_ratio - p3t.independent_miss_ratio
        share = float((cg >= delta).mean())
        corrected = float(g1.mean() - cg.mean())
        p3 = dict(n_control_pairs=int(len(cg)), n_ge_delta=int((cg >= delta).sum()), share_ge_delta=share,
                  max_gain=float(cg.max()), mean_gain=float(cg.mean()), corrected_gain=corrected,
                  mean=corrected)
        noise = corrected < delta or share > 0.05
        res["P3"] = p3
        lines.append(("P3 noise floor (Zipf controls)", p3, "controls lack phase structure",
                      ("treat P1 headroom as selection noise" if noise else "P1 headroom exceeds the noise floor")
                      + f" (corrected {corrected:.4f}; {p3['n_ge_delta']}/{p3['n_control_pairs']} control pairs >= delta)"))
    else:
        res["P3"] = None
        lines.append(("P3 noise floor (Zipf controls)", None, "-", "not run (no control results)"))

    # P4: headroom decomposition (global static -> per-trace static -> per-pair static -> oracle)
    if "policy" in tables:
        pol = numeric(tables["policy"].copy())
        pol = pol[pol.policy.isin(POOL_POLICIES.get(pool, pol.policy.unique()))]
        piv = pol.pivot_table(index=["trace", "cap_frac"], columns="policy", values="miss_ratio")
        glob = piv.mean().idxmin()
        ptp = piv.groupby(level="trace").mean().idxmin(axis=1)
        dd = d0.set_index(["trace", "cap_frac"])
        rows = []
        for (t, cf), r in piv.iterrows():
            if (t, cf) not in dd.index:
                continue
            oracle = float(dd.loc[(t, cf), "independent_miss_ratio"])
            g_mr, t_mr, p_mr = r[glob], r[ptp[t]], r.min()
            rows.append(dict(trace=t, cluster=clus_of(t), T=g_mr - t_mr, P=t_mr - p_mr,
                             S=p_mr - oracle, total=g_mr - oracle))
        f = pd.DataFrame(rows)
        p4 = {"global_best_static": glob}
        for comp in ("total", "T", "P", "S"):
            p4[comp] = cluster_ci(f[comp], f.cluster, [20261210, 4, ord(comp[0])])
        p4["T_minus_S"] = cluster_ci(f["T"] - f["S"], f.cluster, [20261210, 4])
        tot = p4["total"]["mean"]
        p4["shares_pct"] = {k: (100 * p4[k]["mean"] / tot if tot else None) for k in ("T", "P", "S")}
        rec = p4["T_minus_S"]["ci_low"] > 0 and ncl >= 2
        if abs(tot) < 1e-4:  # shares of a near-zero gap are not meaningful
            p4["shares_pct"] = {k: None for k in ("T", "P", "S")}
        res["P4"] = p4
        sh = p4["shares_pct"]
        fmt = lambda x: "n/a" if x is None else f"{x:.1f}%"
        lines.append(("P4 decomposition (per-trace static - switching)", p4["T_minus_S"],
                      "descriptive; components not noise-corrected",
                      ("recommend per-workload static selection before switching" if rec
                       else "per-trace static share not shown to exceed switching share")
                      + f" (gap {tot:.4f} over {glob}: per-trace {fmt(sh['T'])}, per-pair {fmt(sh['P'])},"
                        f" switching {fmt(sh['S'])})"))
    else:
        res["P4"] = None
        lines.append(("P4 decomposition", None, "-", "not run (no static policy results)"))

    # P5: controllers vs static S3-FIFO, cluster CIs, Holm, non-superiority / equivalence at delta
    ck = "controllers_modern6" if "controllers_modern6" in tables else ("controllers" if "controllers" in tables else None)
    if ck:
        cdf = numeric(tables[ck].copy())
        s3 = cdf[cdf.controller == "S3-FIFO"][["trace", "cap_frac", "miss_ratio"]].rename(columns={"miss_ratio": "s3"})
        names = [n for n in PRESPECIFIED if n in set(cdf.controller)] or \
            sorted(set(cdf.controller) - {"S3-FIFO"})
        rows, pv = [], []
        for j, name in enumerate(names):
            m = cdf[cdf.controller == name].merge(s3, on=["trace", "cap_frac"], validate="one_to_one")
            ci, boot = cluster_boot(m.miss_ratio - m.s3, m.trace.map(clus_of), [20261210, 3, j])
            pv.append(min(1.0, 2 * min((boot <= 0).mean(), (boot >= 0).mean())))
            rows.append(dict(controller=name, **ci))
        adj = holm(np.array(pv))
        for r, p in zip(rows, adj):
            r["p_holm"] = float(p)
            r["gain_claimed"] = bool(p < 0.05 and r["ci_high"] < 0)
            r["non_superior"] = bool(r["ci_low"] > -delta)
            r["equivalent"] = bool(r["ci_low"] > -delta and r["ci_high"] < delta)
        p5 = dict(n=len(rows), gain_claimed=sum(r["gain_claimed"] for r in rows),
                  non_superior=sum(r["non_superior"] for r in rows),
                  equivalent=sum(r["equivalent"] for r in rows),
                  largest_compatible_improvement=float(-min(r["ci_low"] for r in rows)),
                  controllers=rows, mean=float(np.mean([r["mean"] for r in rows])))
        res["P5"] = p5
        lines.append(("P5 controllers vs static S3-FIFO", None, f"at least about 20-30 independent clusters; {cl_note}",
                      f"gain claimed {p5['gain_claimed']}/{p5['n']}; non-superior {p5['non_superior']}/{p5['n']};"
                      f" equivalent within +-delta {p5['equivalent']}/{p5['n']};"
                      f" largest compatible improvement {p5['largest_compatible_improvement']:.4f}"))
    else:
        res["P5"] = None
        lines.append(("P5 controllers", None, "-", "not run (no controller results)"))

    # P6: state-aware beam search (achievable lower bound)
    g6 = d0.stateaware_gain_vs_best_static
    p6 = cluster_ci(g6, d0.cluster, [20261210, 2])
    p6["pairs_ge_delta"] = int((g6 >= delta).sum())
    p6["max_gain"] = float(g6.max())
    res["P6"] = p6
    lines.append(("P6 state-aware beam gain", p6, "achievable lower bound for this migration; not an upper bound",
                  ("one cluster: report pairs only; " if ncl < 2 else "")
                  + (f"material switching headroom on {p6['pairs_ge_delta']} pair(s) (schedule is the witness)"
                   if p6["pairs_ge_delta"] else "none found (not 'none exists')")
                  + f"; upper CI bound {'<' if p6['ci_high'] < delta else '>='} delta"))
    res["meta"] = dict(pool=pool, delta=delta, n_pairs=int(len(d0)), n_clusters=int(ncl))
    return res, lines


def print_report(lines, meta):
    print(f"HAP audit: pool={meta['pool']} delta={meta['delta']} pairs={meta['n_pairs']} clusters={meta['n_clusters']}")
    for step, v, validity, decision in lines:
        if v is not None and "ci_low" in v:
            val = f"{v['mean']:+.4f} [{v['ci_low']:+.4f}, {v['ci_high']:+.4f}]"
        elif v is not None:
            val = f"{v['mean']:+.4f}"
        else:
            val = "-"
        print(f"{step:<48} {val:<28} | valid: {validity} | decision: {decision}")


# ----------------------------------------------------------------------------- simulation
def run_trace(a, out: Path):
    if not BIN.exists():
        sys.exit(f"simulator not built: {BIN} (run make)")
    sys.path.insert(0, str(ROOT / "reproduction/pathA_study"))
    from run_noise_floor import _stable_seed, generate_support_matched_control

    raw = np.fromfile(a.trace, dtype="<u4")
    if a.max_refs:
        raw = raw[: a.max_refs]
    _, first, inv = np.unique(raw, return_index=True, return_inverse=True)
    rank = np.empty(len(first), dtype=np.uint32)
    rank[np.argsort(first)] = np.arange(len(first), dtype=np.uint32)
    dense = rank[inv].astype("<u4")
    wss, n = int(len(first)), int(len(dense))
    name = a.label or Path(a.trace).stem
    out.mkdir(parents=True, exist_ok=True)
    pairs = out / "pairs"
    pairs.mkdir(exist_ok=True)
    print(f"trace {name}: {n} refs, WSS {wss}", flush=True)

    def sim(mode, trace, cap, C, np_sz, pref, extra=()):
        cmd = [str(BIN), "--mode", mode, "--trace", str(trace), "--label", name, "--family", name,
               "--source", "hap_audit", "--cap-frac", f"{cap:.2f}", "--C", str(C), "--np", str(np_sz),
               "--window", str(a.window), "--out-prefix", str(pref), *extra]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            raise RuntimeError(f"{mode} C={C}: {p.stderr.strip()[-300:]}")

    def read(p):
        with open(p, newline="") as fh:
            return list(csv.DictReader(fh))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        tpath = td / "dense.bin"
        dense.tofile(tpath)
        for cap in a.capacities:
            C = max(1, round(cap * wss))
            rec = {}
            if a.skip_controllers:
                sim("oracle", tpath, cap, C, wss, td / "m")
            else:
                sim("all", tpath, cap, C, wss, td / "m", ["--modern6"] if a.pool in ("modern6", "modern5") else [])
                rec["controllers_modern6"] = read(td / "m_controllers.csv")
            rec["policy"] = read(td / "m_policy.csv")
            sim("stateaware", tpath, cap, C, wss, td / "sa",
                ["--state-pools", a.pool, "--beam", "4", "--cost-fracs", "0,1"])
            rec["state_aware"] = read(td / "sa_stateaware.csv")
            if not a.skip_p3 and n >= wss:
                seed = _stable_seed(20261201, name)
                ctrl = generate_support_matched_control(n, wss, 1.1, seed).astype("<u4")
                ctrl.tofile(td / "zipf.bin")
                sim("stateaware", td / "zipf.bin", cap, C, int(ctrl.max()) + 1, td / "p3",
                    ["--state-pools", a.pool, "--beam", "1", "--cost-fracs", "0"])
                rec["p3_control"] = read(td / "p3_stateaware.csv")
            (pairs / f"{name}__{cap:.2f}.json").write_text(json.dumps(rec))
            print(f"  capacity {cap:.2f} (C={C}) done", flush=True)
    return pairs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--trace", help="raw little-endian uint32 trace")
    src.add_argument("--pairs-dir", help="directory of per-pair JSON results (or aggregated CSVs)")
    ap.add_argument("--pool", default="modern6", choices=sorted(POOL_POLICIES))
    ap.add_argument("--capacities", default="0.01,0.05,0.10",
                    type=lambda s: [float(x) for x in s.split(",")])
    ap.add_argument("--window", type=int, default=50000)
    ap.add_argument("--delta", type=float, default=0.02)
    ap.add_argument("--families", help="CSV with columns trace,family (cluster = family)")
    ap.add_argument("--out", default="hap_audit_out")
    ap.add_argument("--label", help="trace name (default: file stem)")
    ap.add_argument("--max-refs", type=int, help="use only the first N references (demo)")
    ap.add_argument("--skip-controllers", action="store_true", help="skip P5 (faster)")
    ap.add_argument("--skip-p3", action="store_true", help="skip the Zipf noise-floor control")
    ap.add_argument("--json", help="write the summary JSON here (default OUT/hap_summary.json)")
    a = ap.parse_args(argv)

    out = Path(a.out)
    pairs = run_trace(a, out) if a.trace else Path(a.pairs_dir)
    fam = None
    if a.families:
        with open(a.families, newline="") as fh:
            fam = {r["trace"]: r["family"] for r in csv.DictReader(fh)}
    res, lines = audit(load_pairs_dir(pairs), a.pool, a.delta, fam)
    print_report(lines, res["meta"])
    jpath = Path(a.json) if a.json else out / "hap_summary.json"
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(res, indent=1))
    print(f"summary: {jpath}")
    return res


if __name__ == "__main__":
    main()
