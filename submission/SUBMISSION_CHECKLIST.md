# JSA submission checklist

Package: `submission/package/` (rebuild with `submission/build.sh`). Built 2026-12-19.

| File | What it is |
|---|---|
| `manuscript.pdf` | Compiled manuscript, Elsevier `elsarticle` preprint layout, 17 pages |
| `manuscript_source.zip` | Editable LaTeX source, bibliography (`.bib` and `.bbl`), class and style files, figures. Compiles on its own (checked) |
| `figures/*.pdf` | The five figures as separate vector files (fonts embedded) |
| `highlights.txt` | Five highlights, each at most 85 characters |
| `cover_letter.md` | Cover letter draft |
| `SHA256SUMS` | Hashes of the PDF and the source zip |

## Must be done by the authors before submitting

1. Author block in `manuscript/main.tex`: names, affiliations with postal address and country,
   corresponding author and e-mail. It currently holds a placeholder ("Author Name").
2. CRediT statement in `manuscript/credit.tex` (currently a placeholder).
3. Generative-AI declaration in `manuscript/ai_declaration.tex`: a draft is in place; read it and
   make it match how the tools were actually used.
4. Competing interests: complete Elsevier's declarations tool and upload the generated `.docx`.
   The manuscript currently states no competing interests and no funding; change them if wrong.
5. Data availability (`manuscript/data_availability.tex`): deposit the code, patch and results and
   put the repository URL in place of the placeholder. Nothing has been pushed anywhere.
6. Cover letter: fill in date, names and the relationship to the earlier HAP study, and the
   repository URL.
7. Acknowledgements section at the end of `manuscript/body.tex`: fill in or delete.
8. Verify every reference in `manuscript/references.bib` against the original (authors, venue,
   pages, year). They were written from memory of well-known papers; none was checked against a
   publisher page in this session. Update the "Accessed" dates of the web references.
9. Check the live JSA Guide for Authors; `guidance/jsa-author-guidelines.md` summarises the
   version accessed 2026-12-13.
10. Optional: graphical abstract (not prepared).
11. After editing, run `submission/build.sh` again.

## Things a reader of the paper should know (all stated in the manuscript)

- The plan's intermediate review stops were removed at the author's request; the R2 design and
  controller parameters were fixed before their runs but not reviewed first.
- R2 and R3 overlapped in time on one machine. Synthetic Redis workloads kept their target rate in
  every window; 3.2% of trace windows in R3 fell below 95% of the target. R2's latency and
  blocking times were measured under that load.
- The K3 kernel workload had no phase favouring MGLRU, so it could not show a benefit of switching.
- The R3 application traces at 10% capacity have miss ratios of 83% to 100% and leave little room
  for any policy.
- Kernel 6.6.165 was used instead of 6.6.1 (build failure with gcc 16); logged in the plan.

## Where the numbers come from

Every number in the manuscript is taken from the result READMEs, which cite their run directories:
`results/r1/README.md`, `results/r2/README.md`, `results/r3/README.md`,
`results/kernel/README.md`. Figures are made by `submission/make_figures.py` from those runs.
