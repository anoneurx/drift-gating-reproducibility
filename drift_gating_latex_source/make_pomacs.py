#!/usr/bin/env python3
"""Anonymous ACM SIGMETRICS/POMACS layout from main_tos.tex (run make_tos.py first) and an anonymous supplement.
Format and anonymization only (CFP 2027: acmsmall+screen+review, double-anonymous, 20 pages + references, AI use disclosed
in the methods section, data/code release and ethics statements)."""
import re, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent; SUP = H.parent / "supplement"
t = (H / "main_tos.tex").read_text()
def r(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:80]); t = t.replace(a, b)
HID = r"\\(?:code|path|texttt)\{(?:swh:1:rev:)?(?!9fb64ef)(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\}"
r("\\documentclass[acmsmall]{acmart}", "\\documentclass[acmsmall, screen, review, anonymous]{acmart}")
r("\\acmJournal{TOS}", "\\acmJournal{POMACS}"); r("{../supplement/supplement}", "{../supplement/supplement_anon}")
t = re.sub(r"% Zenodo DOI.*?\n% by the DOI only.*?\n", "", t); t = re.sub(r"\\newcommand\{\\codedoi\}\{.*\}\n", "", t)
i, j = t.index("\\author{"), t.index("\\begin{abstract}")
t = t[:i] + "\\author{Anonymous Author(s)}\n\\affiliation{\\institution{Anonymous}\\country{Anonymous}}\n\n" + t[j:]
ai = ""
t = re.sub(r"\\begin\{acks\}.*?\\end\{acks\}\n", "", t, flags=re.S)
t, n = re.subn(HID, "[commit hidden for review]", t); print("hashes hidden, main:", n)
m = re.search(r"publicly available under the MIT license at \\url\{[^}]*\}; all releases are archived on Zenodo \(DOI \\codedoi\)", t); assert m
t = t.replace(m.group(0), "available to reviewers in an anonymized archive and will be released publicly under the MIT license, with a Zenodo archive, on publication. External production traces are not redistributed; their public sources and checksums are listed")
r("\n% =====================================================================\n\\section{Simulator and Oracle Validation}", "\n\\textbf{Use of AI tools.} " + ai + "\n\n\\textbf{Ethics.} The study uses existing trace collections and traces of our own programs; it recruited no human participants.\n\n% =====================================================================\n\\section{Simulator and Oracle Validation}")
(H / "main_pomacs.tex").write_text(t)
s = (SUP / "supplement.tex").read_text()
s, n = re.subn(HID, "[commit hidden for review]", s); print("hashes hidden, supplement:", n)
s, n = re.subn(r"\bM\. Qasim, H\. Tahir, H\. Ahmad, M\. G\. Ghouri", "Anonymous", s); assert n == 1
s, n = re.subn(r"Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri", "Anonymous Author(s)", s); assert n == 1
s = s.replace("{../drift_gating_latex_source/main_acmart}", "{../drift_gating_latex_source/main_pomacs}")
(SUP / "supplement_anon.tex").write_text(s)
def run(d, *c):
    p = subprocess.run(c, cwd=d, capture_output=True, text=True, errors="replace"); return p
for _ in range(2): run(H, "pdflatex", "-interaction=nonstopmode", "main_pomacs.tex"); run(H, "bibtex", "main_pomacs"); run(SUP, "pdflatex", "-interaction=nonstopmode", "supplement_anon.tex")
for _ in range(2): run(H, "pdflatex", "-interaction=nonstopmode", "main_pomacs.tex")
bad = re.compile(r"Qasim|Tahir|Hussain|Ghouri|UMT|[Aa]noneurx|kashie|25141199|drift-gating-repro|0009-000|umt\.edu|625925b|b5cfdc0|d541f67|ab5841c", re.I)
for f in (H / "main_pomacs.pdf", SUP / "supplement_anon.pdf"):
    x = subprocess.run(["pdftotext", f, "-"], capture_output=True, text=True).stdout + subprocess.run(["pdfinfo", f], capture_output=True, text=True).stdout + subprocess.run(["pdfinfo", "-url", f], capture_output=True, text=True).stdout
    print(f.name, "identity leaks:", sorted(set(bad.findall(x))))
