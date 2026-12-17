#!/usr/bin/env python3
"""Build JSA_cover_letter.pdf from cover_letter.md (plain LaTeX; no pandoc needed)."""
import re, shutil, subprocess, tempfile
from pathlib import Path
J = Path(__file__).resolve().parents[1]
md = (J / "cover_letter.md").read_text().strip()

def inline(s):
    s = s.replace("\\", r"\textbackslash{}")
    for c in "%&_#$":
        s = s.replace(c, "\\" + c)
    s = re.sub(r"\*([^*]+)\*", r"\\emph{\1}", s)
    s = re.sub(r'"([^"]+)"', r"``\1''", s)
    return s

out = []
for block in re.split(r"\n\s*\n", md):
    lines = block.split("\n")
    text = [l for l in lines if not l.startswith("- ")]
    items = [l[2:] for l in lines if l.startswith("- ")]
    if text:  # keep the author's line breaks (signature block)
        out.append("\\\\\n".join(inline(l) for l in text))
    if items:
        out.append("\\begin{itemize}\n" + "\n".join("\\item " + inline(l) for l in items) + "\n\\end{itemize}")
tex = r"""\documentclass[10pt,letterpaper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=1in]{geometry}
\usepackage{parskip}
\usepackage{enumitem}
\setlist[itemize]{itemsep=0pt}
\pagestyle{plain}
\begin{document}
""" + "\n\n".join(out) + "\n\\end{document}\n"
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "cover_letter.tex").write_text(tex)
    for _ in range(2):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "cover_letter.tex"], cwd=d, check=True, capture_output=True)
    shutil.copy(Path(d) / "cover_letter.pdf", J / "JSA_cover_letter.pdf")
print("wrote", J / "JSA_cover_letter.pdf")
