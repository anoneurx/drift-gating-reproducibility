# Legacy scripts (not part of the canonical build)

These files are kept for provenance only. They are not called by the `Makefile`
and are not part of the ACM TOS manuscript build.

Canonical build path:

```bash
make pdf          # drift_gating_latex_source/main_template.tex -> main.tex -> main.pdf
make documents    # PDF/DOCX plus the anonymized blind-review package
```

## `update_ieee_docs.py`

Historical generator for `Drift_Gating_Final_IEEE.docx` / `.pdf`. It was written
for an earlier IEEE-format export and is superseded by
`drift_gating_latex_source/build.py` and `reproduction/make_docx_from_pdf.py`.
It was moved here on 2026-12-05 after the title was fixed to "A Reproducible
Headroom Study" and N1 wording was updated, but it has **not** been fully
re-synchronized with the current manuscript. Do not use it for submission.
