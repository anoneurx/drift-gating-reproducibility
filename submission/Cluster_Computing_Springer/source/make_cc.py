#!/usr/bin/env python3
"""Build the Cluster Computing (Springer Nature, sn-jnl) version of the manuscript and Online Resource 1.

The body text and every number come unchanged from the frozen JSA manuscript
(submission/JSA_Elsevier/source/jsa_manuscript.tex). Only these changes are made:
  * Springer Nature template (sn-jnl, [iicol], sn-mathphys-num numbered references);
  * a 100-150-word abstract (journal limit) instead of the 200-word JSA abstract;
  * one related-work sentence citing three Cluster Computing papers;
  * the supplement is named "Online Resource 1" (Springer rule) at its first citation;
  * 'Statements and Declarations' after the references (Springer rule).
"""
import re, shutil, subprocess
from pathlib import Path

H = Path(__file__).resolve().parent            # .../submission/Cluster_Computing_Springer/source
P = H.parent                                   # .../submission/Cluster_Computing_Springer
R = H.parents[2]                               # repository root
JSA = R / "submission/JSA_Elsevier/source"
SUP = R / "supplement"

src = (JSA / "jsa_manuscript.tex").read_text()
title = re.search(r"\\title\{(.*?)\}\n", src).group(1)
body = src[src.index("\\end{frontmatter}") + len("\\end{frontmatter}"):src.index("\\section*{CRediT authorship contribution statement}")]

def sub1(a, b):
    global body
    assert body.count(a) == 1, (body.count(a), a)
    body = body.replace(a, b)

# --- Abstract: journal limit is 100-150 words.
abstract = r"""Trace replay, the usual evaluation of policy-switching caches, reads a hindsight schedule over separately replayed policies as the gain over the best static policy. The Headroom Audit Protocol (HAP) tells when this estimate is materially wrong. HAP executes the replay schedule live in one state-carrying cache, with noise-floor controls, a headroom decomposition and cluster-level inference with a materiality margin. In a pre-specified study of 53 production traces, live execution missed the replay value by at least 0.02 miss ratio on 24 of 159 trace--capacity pairs (15\%, 95\% confidence interval 9--23\%), a count added after the pre-specified test of the small mean error; no pair from two independent sources reached the margin. Live switching was worse on average than the best static policy, also on Redis. Published gains of a switching rule and an adaptive policy became losses on held-out traces. Live results cover one migration mechanism."""
words = len(re.sub("--", " ", abstract).split())
assert 100 <= words <= 150, words

# --- Related work: recent Cluster Computing papers on replacement policies.
sub1("Outside policy switching, a study of MoE expert caching~\\cite{moereplay} shows that replay semantics alone can invert a policy ranking.",
     "Outside policy switching, a study of MoE expert caching~\\cite{moereplay} shows that replay semantics alone can invert a policy ranking. "
     "New adaptive and learned replacement schemes also continue to appear for cluster and data-intensive systems, for example for scientific "
     "applications~\\cite{apr}, MapReduce execution~\\cite{svmmapreduce} and systems with non-volatile main memory~\\cite{elap}; where such a scheme "
     "switches between policies or reports a gain over a static baseline, HAP applies to its evaluation.")

# --- Supplement = Online Resource 1 (Springer naming), at its first citation.
sub1("(pipeline: Supplement Figure~\\ref{S-fig:hap-pipeline})",
     "(pipeline: Figure~\\ref{S-fig:hap-pipeline} of Online Resource~1, cited below as the Supplement)")

# --- Figure file named Fig1 (Springer rule).
sub1("{figs/fig_replay_direction.pdf}", "{figs/Fig1.pdf}")

# --- Wording: plain statements instead of "X, not Y" contrasts. Meaning unchanged.
sub1("Use it as input to P2--P4, not to rule pairs out:", "Use it as input to P2--P4; do not use it to rule pairs out:")
sub1("report ``none found'', not ``none exists''.", "report ``none found'' rather than ``none exists''.")

# --- Commit hashes: the public history was rewritten on 2026-12-16 (author metadata), which changed every hash on GitHub.
sub1("The protocol file committed locally as \\code{ab5841c} (2026-11-26),",
     "The protocol file committed locally as \\code{ab5841c} (2026-11-26; \\code{646ba1b} in the public repository, Supplement Section~\\ref{S-sec:supp-protocol-record}),")

# --- Tables. sn-jnl wraps single-column `table` in threeparttable, which breaks \resizebox;
# the one such table becomes full width, and full-width tables shrink only if they overflow.
# Two displays are too wide for one column of [iicol]: break them over two lines (layout only).
sub1(r"\min_{q \in \mathcal{P}} \Bigl(\text{dp}[t-1][q] + c_{\text{switch}}",
     r"\min_{q \in \mathcal{P}} \Bigl(\text{dp}[t-1][q] \nonumber\\ &\qquad + c_{\text{switch}}")
sub1("\\[\n\\Delta M_k=\\sum_{t\\in D_k}\\bigl(m_{t,q_{k-1}}-m_{t,q_k}\\bigr)\\;\\ge\\;c_{\\text{switch}},\\qquad k=2,\\dots,S+1 .\n\\]",
     "\\begin{gather*}\n\\Delta M_k=\\sum_{t\\in D_k}\\bigl(m_{t,q_{k-1}}-m_{t,q_k}\\bigr)\\;\\ge\\;c_{\\text{switch}},\\\\ k=2,\\dots,S+1 .\n\\end{gather*}")
i = body.index("\\label{tab:independent}"); a = body.rindex("\\begin{table}[t]", 0, i); b = body.index("\\end{table}", i)
blk = body[a:b + len("\\end{table}")]
new = blk.replace("\\begin{table}[t]", "\\begin{table*}[t]").replace("\\end{table}", "\\end{table*}")
new = new.replace("\\resizebox{\\columnwidth}{!}{\\begin{tabular}", "\\begin{tabular}").replace("\\end{tabular}}", "\\end{tabular}")
assert new.count("resizebox") == 0
body = body[:a] + new + body[b + len("\\end{table}"):]
def fit(m):
    return re.sub(r"(\\begin\{tabular\}.*?\\end\{tabular\})", r"\\begin{adjustbox}{max width=\\textwidth}\1\\end{adjustbox}", m.group(0), flags=re.S)
body = re.sub(r"\\begin\{table\*\}.*?\\end\{table\*\}", fit, body, flags=re.S)

# --- Theorem setup: sn-jnl provides amsthm styles; \proof comes from amsthm.
pre = r"""%% Cluster Computing (Springer Nature) version. Generated by make_cc.py; do not edit.
\documentclass[pdflatex,sn-mathphys-num,iicol]{sn-jnl}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{graphicx,multirow,amsmath,amssymb,amsfonts,amsthm,textcomp,booktabs,array,enumitem,url,adjustbox}
\usepackage{xr-hyper}
\externaldocument[S-]{supplement_cc}
\setlength{\emergencystretch}{3em}
\theoremstyle{thmstyleone}
\newtheorem{proposition}{Proposition}[section]
\newcommand{\Description}[1]{}
\providecommand{\us}{\ifmmode\,\mathrm{\mu s}\else\,\textmu s\fi}
\newcommand{\Cs}{C_{s}}\newcommand{\Dw}{D_{w}}
\newcommand{\code}[1]{\path{#1}}
\newcommand{\codedoi}{10.5281/zenodo.25062562}
\raggedbottom
\hypersetup{pdftitle={Auditing Policy-Switching Headroom in Cache Replacement: A Reproducible Evaluation Protocol},
            pdfauthor={Muhammad Qasim, Mohsin Ghaffar Ghouri, Hunain Tahir, Hussain Ahmad},
            pdfkeywords={Cache replacement, Page replacement, Policy switching, Trace replay, Evaluation protocol, Storage systems}}
\begin{document}
\title[Auditing Policy-Switching Headroom in Cache Replacement]{TITLE}
\author[1]{\fnm{Muhammad} \sur{Qasim}}\email{F2024332122@umt.edu.pk}
\author*[2]{\fnm{Mohsin Ghaffar} \sur{Ghouri}}\email{mohsin.ghouri@umt.edu.pk}
\author[1]{\fnm{Hunain} \sur{Tahir}}\email{F2024332128@umt.edu.pk}
\author[1]{\fnm{Hussain} \sur{Ahmad}}\email{F2024332173@umt.edu.pk}
\affil[1]{\orgdiv{Department of Data Science, School of Artificial Intelligence}, \orgname{University of Management and Technology (UMT)}, \orgaddress{\street{C-II Johar Town}, \city{Lahore}, \postcode{54770}, \country{Pakistan}}}
\affil*[2]{\orgdiv{Department of Artificial Intelligence, School of Artificial Intelligence (SAI)}, \orgname{University of Management and Technology (UMT)}, \orgaddress{\street{C-II Johar Town}, \city{Lahore}, \postcode{54770}, \country{Pakistan}}}
\abstract{ABSTRACT}
\keywords{Cache replacement, Page replacement, Policy switching, Trace replay, Evaluation protocol, Storage systems}
\maketitle
""".replace("TITLE", title).replace("ABSTRACT", abstract)

post = r"""
\backmatter

\bmhead{Supplementary information}
Online Resource~1 (\texttt{ESM\_1.pdf}) contains the protocol record, proofs, additional tables and figures, the before-and-after results of the two changes described in Section~\ref{sec:validation}, the designs and results of the three planted controls, and the setups of the Redis, object-size and independent-source studies. Its items are numbered S1, S2 and so on, and are cited in the text as ``Supplement''.

\bibliography{references}

\section*{Statements and Declarations}

\bmhead{Funding}
The authors declare that no funds, grants, or other support were received during the preparation of this manuscript.

\bmhead{Competing interests}
The authors have no relevant financial or non-financial interests to disclose.

\bmhead{Ethics approval and consent to participate}
Not applicable. The study uses publicly available, anonymized system traces and involves no human participants or animals.

\bmhead{Consent for publication}
Not applicable.

\bmhead{Data availability}
The data generated and analysed during the current study are available in the GitHub repository \url{https://github.com/anoneurx/drift-gating-reproducibility}, archived on Zenodo (\url{https://doi.org/10.5281/zenodo.25062562})~\cite{hapdata}. External production traces are not redistributed; their public sources and checksums are listed in the corpus manifests.

\bmhead{Code availability}
All simulator, analysis and audit code is available under the MIT license in the same repository and Zenodo archive.

\bmhead{Author contributions}
Muhammad Qasim: conceptualization, methodology, software, writing -- original draft. Mohsin Ghaffar Ghouri: supervision, writing -- review and editing. Hunain Tahir: investigation, validation. Hussain Ahmad: formal analysis, validation. All authors read and approved the final manuscript.

\end{document}
"""
(H / "cc_manuscript.tex").write_text(pre + body + post)

# --- Bibliography: the JSA file plus three Cluster Computing papers.
bib = (JSA / "references.bib").read_text()
bib = bib.replace("{{[dataset] Auditing", "{{Auditing")
# sn-mathphys-num prints "???" for a publisher without an address, and drops the colons of article-style pages.
n = bib.count("  publisher = {USENIX Association},\n"); assert n >= 10, n
bib = bib.replace("  publisher = {USENIX Association},\n", "  publisher = {USENIX Association},\n  address = {Berkeley, CA, USA},\n")
assert bib.count("pages = {60:1--60:17}") == 1
bib = bib.replace("pages = {60:1--60:17}", "series = {LIPIcs},\n  volume = {176},\n  note = {Article 60},\n  doi = {10.4230/LIPIcs.APPROX/RANDOM.2020.60}")
bib += r"""
@article{apr,
  author = {Lee, Yunjae and Yeom, Heon Y. and Han, Hyuck},
  title = {{APR}: adaptive page replacement scheme for scientific applications},
  journal = {Cluster Computing},
  volume = {26},
  number = {5},
  pages = {2551--2562},
  year = {2023},
  doi = {10.1007/s10586-021-03296-2},
}

@article{elap,
  author = {Alzoubi, Shefaa and Rassas, Amal and AlYamani, Mohammad and Alshboul, Mohammad},
  title = {An efficient low aggressiveness portion ({ELAP}) cache replacement policy for systems with non-volatile main memory},
  journal = {Cluster Computing},
  volume = {28},
  number = {6},
  pages = {414},
  year = {2025},
  doi = {10.1007/s10586-025-05130-5},
}

@article{svmmapreduce,
  author = {Ghazali, Rana and Rezaee, Ali and Adabi, Sahar and Down, Douglas G. and Movaghar, Ali},
  title = {A support vector machine-based cache replacement method for efficient {MapReduce} execution},
  journal = {Cluster Computing},
  volume = {30},
  number = {1},
  pages = {37},
  year = {2027},
  doi = {10.1007/s10586-026-06773-8},
}
"""
(H / "references.bib").write_text(bib)

# --- Template files, figure.
# sn-jnl.cls and sn-mathphys-num.bst come from the Springer Nature LaTeX template (version of Dec 2024), kept in this folder.
assert (H / "sn-jnl.cls").exists() and (H / "sn-mathphys-num.bst").exists()
(H / "figs").mkdir(exist_ok=True)
shutil.copy(JSA / "figs/fig_replay_direction.pdf", H / "figs/Fig1.pdf")

# --- Online Resource 1: the JSA supplement with the Springer header.
t = (SUP / "supplement_jsa.tex").read_text()
def s1(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a)
    t = t.replace(a, b)
s1("{\\LARGE Supplementary Material:\\\\\\medskip\n", "{\\large Online Resource 1 \\quad (\\emph{Cluster Computing})\\par\\medskip\n{\\LARGE ")
s1("A Reproducible Evaluation Protocol\\par}", "A Reproducible Evaluation Protocol\\par}\\par}")
s1("The IEEE TPDS manuscript is built by \\path{make pdf-tpds} (which also builds the ACM layout and the supplement).", "\\path{make pdf-tpds} also builds the supplement.")
s1("pdftitle={Supplementary Material: ", "pdftitle={Online Resource 1: ")
s1("\\externaldocument[M-]{../drift_gating_latex_source/main_acmart}", "\\externaldocument[M-]{../submission/Cluster_Computing_Springer/source/cc_manuscript}")
# Wording: plain statements instead of "X, not Y" contrasts. Meaning unchanged.
for a, b in [("Replication of observed effects, not new predictions", "Replication of observed effects; no new predictions"),
             ("Pre-specification, not pre-registration &", "Pre-specification without external registration &"),
             ("$7$ effective units, not $17$)", "$7$ effective units rather than $17$)"),
             ("they change when to switch, not how state migrates)", "they change when to switch and leave state migration unchanged)"),
             ("they also use controller6, not the \\code{modern6} pool, and are evaluated as post-hoc sensitivity rows, not as pre-specified primary controllers.",
              "they also use controller6 instead of the \\code{modern6} pool, and are evaluated as post-hoc sensitivity rows rather than as pre-specified primary controllers."),
             ("it keeps the original \\code{S3-FIFO}, not the \\code{libCacheSim}-conformant one.", "it keeps the original \\code{S3-FIFO} instead of the \\code{libCacheSim}-conformant one."),
             ("(the adaptive policy has a lower miss ratio than the baseline), not its magnitude, and we report", "(the adaptive policy has a lower miss ratio than the baseline) and leave its magnitude untested; we also report")]:
    s1(a, b)
s1("\\section{Local protocol record (post hoc status)}", "\\section{Local protocol record (post hoc status)}\\label{sec:supp-protocol-record}")
s1("The log shows when commits were pushed; it cannot show when runs started.",
   "The log shows when commits were pushed; it cannot show when runs started. "
   "On 2026-12-16 the author metadata in the repository history was rewritten, which changed every commit hash on GitHub; "
   "the hashes cited in the paper and this supplement are the original ones, which Software Heritage and the push log record. "
   "On GitHub the same commits are now \\code{9e89e25} (\\code{625925b}), \\code{591b0d1} (\\code{827ccc0}), \\code{5231a1d} (\\code{b5cfdc0}), "
   "\\code{646ba1b} (\\code{ab5841c}) and \\code{b132f68} (\\code{42920dd}), with the same file contents and dates.")
s1("End-to-end \\code{switchTo()} additionally allocates", "End-to-end \\code{switchTo()} also allocates")
s1("We additionally derive an empirical proxy", "We also derive an empirical proxy")
# Two shared input files carry the same pattern: inline them here (the shared files stay unchanged).
L = R / "drift_gating_latex_source"
for name, reps in [("phase6_results", [
        ("as a conservative materiality threshold, not as a claim that every pair above it is practically important.",
         "as a conservative materiality threshold; it does not claim that every pair above it is practically important."),
        ("the high/low separation is therefore a threshold effect, not a monotone drift-gain relation. This is a descriptive association, not a causal result.",
         "the high/low separation is therefore a threshold effect without a monotone drift-gain relation. The association is descriptive and does not show causation.")]),
    ("noise_floor_results", [
        ("which is a threshold on individual pair gains, not on the family-macro means plotted here.",
         "which is a threshold on individual pair gains; it does not apply to the family-macro means plotted here.")]),
    ("noise_floor_method", [("we additionally report", "we also report")])]:
    x = (L / (name + ".tex")).read_text()
    for a, b in reps:
        assert x.count(a) == 1, a; x = x.replace(a, b)
    s1("\\input{../drift_gating_latex_source/" + name + "}", x.rstrip("\n"))
(SUP / "supplement_cc.tex").write_text(t)

def latex(cwd, name):
    return subprocess.run(["pdflatex", "-interaction=nonstopmode", name], cwd=cwd, capture_output=True)

# Two documents refer to each other: build both twice, then finish.
for _ in range(2):
    latex(SUP, "supplement_cc.tex")
    shutil.copy(SUP / "supplement_cc.aux", H / "supplement_cc.aux")
    latex(H, "cc_manuscript.tex")
    subprocess.run(["bibtex", "cc_manuscript"], cwd=H, capture_output=True)
    latex(H, "cc_manuscript.tex")
latex(H, "cc_manuscript.tex")
for _ in range(2):
    latex(SUP, "supplement_cc.tex")

shutil.copy(H / "cc_manuscript.pdf", P / "CC_manuscript.pdf")
shutil.copy(SUP / "supplement_cc.pdf", P / "ESM_1.pdf")
shutil.copy(H / "figs/Fig1.pdf", P / "Fig1.pdf")
print("abstract words", words)
