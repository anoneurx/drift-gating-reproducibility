# JSA submission checklist

Upload from `submission/package/` (rebuild with `submission/build.sh`). Updated 2026-12-20.

| File | Item type in the submission system |
|---|---|
| `manuscript.pdf` | Manuscript (PDF) |
| `manuscript_source.zip` | LaTeX source files, including figures and tables |
| `highlights.txt` | Highlights |
| `cover_letter.docx` (or `.md`) | Cover letter |
| `figures/*.pdf` | Separate figure files, if asked for |

## Left for the authors

1. Read the manuscript and fill in the "Author" column of `docs/CLAIMS.md`.
2. Check that the declaration on generative AI says what was really done, including what the authors
   verified themselves. Elsevier requires it.
3. Check the live JSA Guide for Authors, its AI policy and scope, and the current quartile.
4. All four authors approve the final version in writing. The cover letter states that they have.
5. Publish a GitHub release. Zenodo is connected to the repository and will make a DOI from it. This
   cannot be deleted later. Then add the DOI to `manuscript/data_availability.tex` and run
   `submission/build.sh`.
6. Submit through the corresponding author's account and enter the ORCIDs listed in `manuscript/main.tex`.
7. Complete Elsevier's declarations tool (no competing interests) and upload the file it makes.

## Where the numbers come from

`docs/CLAIMS.md`, and the README of each block in `results/`. `submission/regenerate.sh` recomputes everything from
the raw results.
