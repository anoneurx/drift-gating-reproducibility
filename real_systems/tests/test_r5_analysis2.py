"""The R5c-R5f analysis recovers effects planted in synthetic run files."""
import json
import shutil

import numpy as np
import pytest
import yaml

from experiments import r5_analysis2 as an
from experiments.common import metadata

REDIS = metadata.REPO / "experiments/redis/configs"


def put(d, name, rows):
    (d / name).write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_r5c(tmp_path):
    cfg = yaml.safe_load((REDIS / "r5c.yaml").read_text())
    rng, rows, sw = np.random.default_rng(1), [], []
    eff = {"static_warm": 0, "stock": .02, "eager": .01, "lazy": .01}
    for d in ("lru_to_lfu", "lfu_to_lru"):
        for s in cfg["seeds"]:
            for c in cfg["conditions"]:
                sw.append({"direction": d, "condition": c, "config_set_rtt_s": .001})
                rows += [{"direction": d, "condition": c, "seed": s, "window": w, "after_switch_index": w - 20, "achieved_rps": 40000,
                          "miss_ratio": .2 + eff[c] * (w >= 20) + rng.normal(0, 1e-4)} for w in range(30)]
    put(tmp_path, "windows.jsonl", rows)
    put(tmp_path, "switches.jsonl", sw)
    (tmp_path / "DONE").touch()
    e = an.r5c(cfg, [tmp_path])["directions"]["lru_to_lfu"]
    assert e["minus_stock"]["eager"]["mean_diff"] == pytest.approx(-.01, abs=2e-4) and e["minus_stock"]["eager"]["differs"]


def test_r5d(tmp_path):
    cfg = yaml.safe_load((REDIS / "r5d.yaml").read_text())
    rng, rows, sw = np.random.default_rng(1), [], []
    names = [f"t{i}" for i in range(14)]
    (tmp_path / "selection.json").write_text(json.dumps({"candidates": [{"trace": t, "selected": True} for t in names]}))
    for t in names:
        base = rng.uniform(.1, .5)
        for f in cfg["cache_fractions"]:
            for c in cfg["conditions"]:
                # LFU better by 3 points; probe from LRU gains 2 points; nothing else does anything
                m = base + .03 * (c == "static_lru" or c.endswith("from_lru")) - .02 * (c == "probe_from_lru") + rng.normal(0, 1e-3)
                for s in cfg["seeds"]:
                    sw.append({"trace": t, "cache_fraction": f, "condition": c, "seed": s})
                    rows += [{"trace": t, "cache_fraction": f, "condition": c, "seed": s, "window": w, "achieved_rps": 20000,
                              "miss_ratio": m + rng.normal(0, 1e-3)} for w in range(25)]
    put(tmp_path, "windows.jsonl", rows)
    put(tmp_path, "switches.jsonl", sw)
    (tmp_path / "DONE").touch()
    p = an.r5d(cfg, [tmp_path])["pooled"]
    assert p["switching|probe_from_lru"]["mean_diff"] == pytest.approx(-.02, abs=1.5e-3) and p["switching|probe_from_lru"]["differs"]
    assert p["starting|probe_from_lru"]["mean_diff"] == pytest.approx(.03, abs=1.5e-3)
    assert p["switching|probe_from_lru"]["mixed_model"]["intercept"] == pytest.approx(-.02, abs=1.5e-3)
    assert abs(p["switching|window_from_lfu"]["mean_diff"]) < 1e-3
    # a repeat replaces a run that failed the pacing rule
    k = ("t0", 0.1, "static_lru", 1)
    bad = [dict(r, achieved_rps=100) if tuple(r[x] for x in ("trace", "cache_fraction", "condition", "seed")) == k else r for r in rows]
    put(tmp_path, "windows.jsonl", bad)
    rep = tmp_path / "rep"
    rep.mkdir()
    put(rep, "windows.jsonl", [r for r in rows if tuple(r[x] for x in ("trace", "cache_fraction", "condition", "seed")) == k])
    put(rep, "switches.jsonl", [])
    (rep / "DONE").touch()
    assert an.r5d(cfg, [tmp_path])["pacing"]["still_invalid"] == [list(k)]
    assert an.r5d(cfg, [tmp_path, rep])["pacing"]["still_invalid"] == []
    shutil.rmtree(rep)


def test_r5e_r5f(tmp_path):
    cfg = yaml.safe_load((metadata.REPO / "experiments/kernel/configs/r5e.yaml").read_text())
    rng, p, q = np.random.default_rng(1), cfg["phases"], cfg["latency"]
    rows = []
    for s in p["seeds"]:
        for c in p["conditions"]:
            r = {n + "_s": 20 + rng.normal(0, .1) - 2 * (c == "static_mglru" and n == "anon_zipf") for n in p["names"]}
            rows.append({"seed": s, "condition": c, "switches": 0, **r, "runtime_s": sum(r.values()),
                         **dict.fromkeys(("workingset_refault_anon", "workingset_refault_file", "pgscan", "pgsteal", "pswpin", "pswpout"), 1)})
    put(tmp_path, "runs.jsonl", rows)
    (tmp_path / "schedule.json").write_text("{}")
    (tmp_path / "DONE").touch()
    o = an.r5e(cfg, [tmp_path])
    assert o["better_static"] == "static_mglru" and o["mglru_minus_classic"]["anon_zipf"]["differs"]
    assert o["mglru_minus_classic"]["runtime"]["family_size"] == 7
    rows = []
    for i in range(q["repetitions"]):
        for z in q["sizes"]:
            for c in q["conditions"]:
                w = {k: float(np.exp(rng.normal(5 + 2 * ("_to_" in c), .2))) for k in ("p50_us", "p99_us", "max_us")}
                rows.append({"rep": i, "condition": c, "cgroup_mib": z["cgroup_mib"], "toggle_s": .01,
                             "win": dict.fromkeys(("before", "near", "after"), w), "bins": [[1, 2, 3]] * 200})
    put(tmp_path, "runs.jsonl", rows)
    t = an.r5f(cfg, [tmp_path])["tests"]
    assert len(t) == 8 and all(x["differs"] and 5 < x["ratio"] < 11 for x in t)


def test_r5g_counts_kills(tmp_path):
    from experiments import r5_analysis2 as a
    seeds = list(range(20))
    with open(tmp_path / "runs.jsonl", "w") as f:
        for s in seeds:
            for k, dead in (("swap", s < 15), ("swap-mglrufix", False)):
                f.write(json.dumps({"kernel": k, "seed": s, "oom_kill": int(dead), "toggles": 5, "exit": 137 if dead else 0}) + "\n")
    out = a.r5g({"kills": {"seeds": seeds}}, [tmp_path])
    assert out["swap"]["killed"] == 15 and out["swap-mglrufix"]["killed"] == 0
    assert out["fisher_p"] < 1e-5 and out["swap-mglrufix"]["rate_ci_clopper_pearson"][1] > 0.16
