#!/usr/bin/env python3
"""JSA copy of the supplement: same words and numbers; sentence-case headings, italic paragraph labels."""
import re, shutil, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent; SUP = H.parents[2] / "supplement"
t = (SUP / "supplement.tex").read_text()
NAMES = {"Belady", "Zipf", "Redis", "SIEVE", "Redis:", "Pareto", "Viterbi", "Holm"}
def sc(m):
    w = m.group(2).split(" "); out = [w[0] if "\\" in w[0] or re.search(r"\\d|[A-Z].*[A-Z]", w[0]) else w[0]]
    for x in w[1:]:
        core = x.strip("(),:")
        keep = "\\" in x or core in NAMES or re.search(r"\\d", core) or re.fullmatch(r"[A-Z]{2,}s?", core) or re.search(r"[a-z][A-Z]", core)
        out.append(x if keep else "-".join(y if re.search(r"\\d|^[A-Z]{2,}", y) else y.lower() for y in x.split("-")))
    return m.group(1) + "{" + " ".join(out) + "}"
t = re.sub(r"(\\(?:sub)?section)\{((?:[^{}]|\{[^{}]*\})*)\}(?=\n)", sc, t)
def tidy(m):
    x = re.sub(r"\b([hp])(\d)\b", lambda k: k.group(1).upper() + k.group(2), m.group(0)).replace("proofs of propositions", "proofs of Propositions")
    return re.sub(r"(section\{[A-Z][a-z]+-)([A-Z])(?=[a-z])", lambda k: k.group(1) + k.group(2).lower(), x)
t = re.sub(r"(?m)^\\(?:sub)?section\{.*\}$", tidy, t).replace("{Controller/Ablation conf", "{Controller/ablation conf")
for a, b in [("so the separation is a threshold effect, not a monotone drift--gain relation", "so the separation is a threshold effect and shows no monotone drift--gain relation"),
             ("this check guards against coding slips, not against a shared misreading", "this check guards against coding slips but cannot detect a shared misreading"),
             ("is an absence of evidence for a gain, not evidence of equivalence", "is an absence of evidence for a gain and does not show equivalence"),
             ("These timings are environment-specific measurements, not guarantees", "These timings are measurements from one environment and give no guarantees"),
             ("is an idealized counterfactual, not a shared-resident-set migration mechanism", "is an idealized counterfactual; it is no shared-resident-set migration mechanism"),
             ("adaptations of the ideas behind LeCaR/CACHEUS, not the original algorithms", "adaptations of the ideas behind LeCaR/CACHEUS and differ from the original algorithms")]:
    assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
old = "{\\large Muhammad Qasim, Hunain Tahir, Hussain Ahmad, and Mohsin Ghaffar Ghouri\\par}"; assert t.count(old) == 1
t = t.replace(old, "{\\large Muhammad Qasim$^{a}$, Mohsin Ghaffar Ghouri$^{b,*}$, Hunain Tahir$^{a}$, and Hussain Ahmad$^{a}$\\par}\n\\vspace{3pt}\n"
    "{\\small $^{a}$Department of Data Science, School of Artificial Intelligence, University of Management and Technology (UMT), Lahore, Pakistan\\par}\n"
    "{\\small $^{b}$Department of Artificial Intelligence, School of Artificial Intelligence (SAI), University of Management and Technology (UMT), Lahore, Pakistan\\par}\n\\vspace{2pt}\n"
    "{\\small $^{*}$Corresponding author: \\href{mailto:mohsin.ghouri@umt.edu.pk}{mohsin.ghouri@umt.edu.pk}\\par}")
t = t.replace("pdfauthor={M. Qasim, H. Tahir, H. Ahmad, M. G. Ghouri}", "pdfauthor={M. Qasim, M. G. Ghouri, H. Tahir, H. Ahmad}")
t = re.sub(r"(?m)^\\textbf\{((?:[^{}]|\{[^{}]*\})*[.:])\}", r"\\emph{\1}", t)
t = t.replace("\\textbf{0 of 90}", "0 of 90").replace("\\small\\scshape}{\\thesection.}", "\\small\\bfseries}{\\thesection.}")
t = re.sub(r"\\(?:code|path)\{[^{}]*\}", lambda m: m.group(0).replace("\\_", "_"), t)  # \path prints \_ literally
t = re.sub(r"\\textbf\{(P\d|S3-FIFO|CAR|H\d|Effect on the case study and planted v1--v2)\}", r"\\emph{\1}", t)
t = t.replace("\\textbf{0 of 440}", "0 of 440").replace("\\textbf{30 independent workload families}", "30 independent workload families")
for a, b in [("The log shows when commits were pushed, not when runs started", "The log shows when commits were pushed; it cannot show when runs started"),
             ("a model-relative reference for this corpus and replay model, not a universal bound on state-carrying execution", "a model-relative reference for this corpus and replay model that does not bound state-carrying execution"),
             ("describe the implemented candidate pool, not validated implementations of every named policy", "describe the implemented candidate pool; not every named policy in it is a validated implementation"),
             ("on the gain attainable by this search, not universal bounds on switching headroom", "on the gain attainable by this search; they do not bound switching headroom in general"),
             ("these are descriptive independent-replay intervals, not equivalence bounds for tail pairs", "these are descriptive independent-replay intervals and give no equivalence bounds for tail pairs")]:
    assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
(SUP / "supplement_jsa.tex").write_text(t)
for _ in range(3): r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "supplement_jsa.tex"], cwd=SUP, capture_output=True)
shutil.copy(SUP / "supplement_jsa.pdf", H.parent / "JSA_supplementary_material.pdf")
