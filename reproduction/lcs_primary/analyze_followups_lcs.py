#!/usr/bin/env python3
"""Run the original C1, C1-broadening and C3 analyses on results/lcs_primary/{c1,c1_broaden,c3}.
Analysis code is imported/executed unchanged except for its input and output paths."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LCS = ROOT / "results/lcs_primary"


def load(path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_src(path, subs, argv):
    src = path.read_text()
    for a, b in subs:
        assert a in src, (path, a)
        src = src.replace(a, b)
    old = sys.argv
    sys.argv = argv
    exec(compile(src, str(path), "exec"), {"__name__": "__main__", "__file__": str(path)})
    sys.argv = old


c1 = load(ROOT / "reproduction/c1_published_switching/analyze_c1.py")
c1.OUT = LCS / "c1"
c1.main()
print("=" * 30, "BROADEN")
run_src(ROOT / "reproduction/c1_broaden/analyze_broaden.py",
        [('ROOT / "results/c1_broaden"', 'ROOT / "results/lcs_primary/c1_broaden"'),
         ('results/c1_published_switching/pairs.csv', 'results/lcs_primary/c1/pairs.csv')], ["analyze_broaden.py"])
print("=" * 30, "TABLE")
run_src(ROOT / "reproduction/c1_broaden/make_table.py",
        [('ROOT / "results/c1_broaden/summary.json"', 'ROOT / "results/lcs_primary/c1_broaden/summary.json"'),
         ('results/c1_published_switching/summary.json', 'results/lcs_primary/c1/summary.json'),
         (r'\texttt{results/c1\_broaden/summary.json}', r'\texttt{results/lcs\_primary/c1\_broaden/summary.json}'),
         ('reports/c1_broaden_table.tex', 'reports/c1_broaden_table_lcs.tex')], ["make_table.py"])
print("=" * 30, "C3")
run_src(ROOT / "reproduction/c3_ghost_migration/analyze_c3.py",
        [("results/c3_ghost_migration/pairs/", "results/lcs_primary/c3/pairs/"),
         ("results/holdout/raw/pairs/", "results/lcs_primary/holdout/pairs/"),
         ("results/c3_ghost_migration/summary", "results/lcs_primary/c3/summary")], ["analyze_c3.py"])
