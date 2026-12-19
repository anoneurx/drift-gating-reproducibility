# JSA submission checklist

Upload from `submission/package/` (rebuild with `submission/build.sh`). Updated 2026-12-19.

| File | Item type in the submission system |
|---|---|
| `manuscript.pdf` | Manuscript (PDF) |
| `manuscript_source.zip` | LaTeX source files, including the figures |
| `highlights.txt` | Highlights |
| `cover_letter.docx` (or `.md`) | Cover letter |
| `figures/*.pdf` | Separate figure files, if asked for |

Done: title, authors, CRediT, funding, competing interests, data availability, cover letter,
licences, public repository, references checked (all but the page range of ARC, 115-130).

## Left for the authors

1. All four authors read and approve the manuscript. The cover letter states that they have.
2. Confirm that the generative-AI declaration is accurate. Elsevier requires it.
3. Submit through the corresponding author's account (Mohsin Ghaffar Ghouri) and enter the ORCIDs
   listed in `manuscript/main.tex`.
4. Complete Elsevier's declarations tool (no competing interests) and upload the `.docx` it makes.
5. Optional before submitting: archive a release on Zenodo and add its DOI to
   `manuscript/data_availability.tex`, then run `submission/build.sh`.
6. Check the live JSA Guide for Authors.

## Where the numbers come from

`results/r1/README.md`, `results/r2/README.md`, `results/r3/README.md`, `results/r4/README.md`,
`results/kernel/README.md`. Recheck against raw data: `python -m experiments.verify_results`.
Figures: `submission/make_figures.py`.
