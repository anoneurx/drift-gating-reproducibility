# JSA submission checklist

Package: `submission/package/` (rebuild with `submission/build.sh`): manuscript PDF, LaTeX source
zip, seven figures, highlights, cover letter and hashes. Updated 2026-12-19.

Done: title, author block, ORCIDs (as a comment in `main.tex`; enter them in the submission system),
CRediT, no funding, no competing interests, acknowledgements section removed.

## To do before submitting

1. All authors read and approve the manuscript. The generative-AI declaration
   (`manuscript/ai_declaration.tex`) says the authors reviewed and edited the content; make sure it
   is accurate. Elsevier requires this declaration.
2. References: all 16 were checked on 2026-12-19 against publisher, conference or project pages
   (title, authors, venue, year). The page range of ARC (115-130) was not shown on the USENIX page;
   check it, and confirm that each paper supports the sentence citing it.
3. Data availability (`manuscript/data_availability.tex`) and cover letter: replace the repository
   URL placeholder with the Zenodo DOI once the release exists.
4. Choose a licence for the repository. The Redis patch stays under Redis's own licence.
5. Cover letter: add the date, and state the relationship to the earlier HAP study, including
   whether and where it is published.
6. Complete Elsevier's competing-interests form and upload the `.docx` it produces.
7. Check the live JSA Guide for Authors.
8. Run `submission/build.sh` again after any edit.

## Where the numbers come from

`results/r1/README.md`, `results/r2/README.md`, `results/r3/README.md`, `results/r4/README.md`,
`results/kernel/README.md`. Recheck against raw data: `python -m experiments.verify_results`. Figures: `submission/make_figures.py`.
