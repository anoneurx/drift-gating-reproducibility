#!/usr/bin/env python3
"""Planted controls v1/v2/v3 rerun after the 2026-12-12 migration-count correction (counts passed to
Policy::load() start at 0, not 1). Original designs, seeds and criteria, imported unchanged; only the
output directory differs: results/count_fix/planted_{v1,v2,v3}. Usage: run_planted_count0.py v3 [v2 v1]"""
import importlib.util, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SRC = {"v1": "reproduction/pathA_study/planted_control.py", "v2": "reproduction/pathA_study/planted_control_v2.py",
       "v3": "reproduction/planted_v3/planted_control_v3.py"}
if __name__ == "__main__":
    which = sys.argv[1:]
    sys.argv = sys.argv[:1]
    for v in which:
        p = ROOT / SRC[v]
        sys.path.insert(0, str(p.parent))
        spec = importlib.util.spec_from_file_location(p.stem, p)
        m = importlib.util.module_from_spec(spec); sys.modules[p.stem] = m; spec.loader.exec_module(m)
        m.OUT = ROOT / f"results/count_fix/planted_{v}"
        m.OUT.mkdir(parents=True, exist_ok=True)
        m.main()
        print(f"planted {v}: done", flush=True)
