#!/usr/bin/env python3
"""Submission-readiness check for the TPDS package (supervisor review round 5, point 5).

Fails if (1) the Zenodo DOI is still pending in the manuscript sources or the built PDF,
(2) the package folder submission/tpds/ contains internal review documents (round summaries,
responses to the supervisor) or (3) the manuscript or supplement PDF starts with such a page.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "submission/tpds"
problems = []

for f in ("drift_gating_latex_source/main_acmart_template.tex", "drift_gating_latex_source/make_tpds.py"):
    if "ZENODO DOI PENDING" in (ROOT / f).read_text():
        problems.append(f"{f}: Zenodo DOI still pending (set \\codedoi)")

internal = re.compile(r"(response|revision_summary|supervisor|round\d)", re.I)
for p in PKG.iterdir():
    if internal.search(p.name):
        problems.append(f"{p.relative_to(ROOT)}: internal review document in the submission package")

for pdf in ("HAP_TPDS_manuscript.pdf", "HAP_TPDS_supplement.pdf"):
    path = PKG / pdf
    if not path.exists():
        problems.append(f"{pdf}: missing")
        continue
    txt = subprocess.run(["pdftotext", "-l", "1", str(path), "-"], capture_output=True, text=True).stdout
    if re.search(r"revision round|new evidence|for supervisor|point-by-point", txt, re.I):
        problems.append(f"{pdf}: first page looks like a review cover page")
    full = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True).stdout
    if "ZENODO DOI PENDING" in " ".join(full.split()):  # the placeholder can wrap across lines
        problems.append(f"{pdf}: Zenodo DOI still pending in the PDF")

for p in problems:
    print("BLOCKER:", p)
print("submission package READY" if not problems else f"{len(problems)} blocker(s)")
sys.exit(1 if problems else 0)
