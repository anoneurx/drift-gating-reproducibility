# Agent 5 — Bibliographic Reference Verification Results

## Verification Scope

Work performed in worktree `/home/kashie/Sem 5/research-agent5` on branch `agent5/reference-verification`, HEAD `58b8b4760679a7e14ca00f181beb404131c96938`. Enumerated every citation key from:

- `drift_gating_latex_source/build.py` REFS dict (41 keys)
- `drift_gating_latex_source/main_template.tex` `\cite{...}` (41 keys, same set)
- `supplement/supplement.tex` (no `\cite{}` references found)

Each key was checked once against authoritative sources (DOI registration records, publisher pages, arXiv, Linux kernel documentation, CMU PDL website). Access date for all checks: 2026-12-03.

## Counts by Status

| Status | Count |
|--------|-------|
| verified | 19 |
| partially verified | 1 |
| mismatch | 0 |
| unverified | 21 |
| **Total** | **41** |

## Verified References (19)

arc, lirs, twoq, s3fifo, lpr, eaclock, clock2q, lrb, twitter, herbsterwarmuth, wilcoxon, belady, mglru, pdl, sieve, wtinylfu, dip, msched, gpuext.

## Partially Verified (1)

- **s4fifo** — arXiv preprint (10.48550/arxiv.2608.27975) found matching title and authors, but manuscript claims OSDI 2026 publication with pp. 2241--2259 which could not be confirmed from authoritative sources; venue and pages unverified.

## Mismatches (0)

No field-level mismatches identified between manuscript records and authoritative sources.

## Unverified References (21)

No authoritative source located; metadata not cross-checked. Missing evidence recorded per item in the CSV.

car, acme02, page, adwin, gama, shards, mini, hawkeye, lhd, fiu, msr, holm, mts, blumburch, hedge, clockpro, lecar, cacheus, l3cache, eelru, seq.

## Sources Consulted

- https://doi.org (DOI resolution)
- https://api.crossref.org (Crossref API)
- https://www.usenix.org (USENIX conference pages and BibTeX records)
- https://dl.acm.org (ACM Digital Library; 403 for some items)
- https://arxiv.org (arXiv preprint server)
- https://docs.kernel.org (Linux kernel documentation)
- https://pdl.cmu.edu (CMU Parallel Data Laboratory)
- https://api.openalex.org (OpenAlex API)

## Changed Paths

- Created: `reports/reference_verification.csv`
- Created: `agent_results/AGENT_5_RESULTS.md`

No other files created or modified. No `.tex`, bibliography, manuscript text, or build.py files were edited.

## Compliance Confirmation

- Target-journal policy (ACM Transactions on Storage) was **not assessed**; that is Agent 7's responsibility.
- `main` was **not touched**; nothing was committed, pushed, or merged.
- No references were invented; unverified items are recorded explicitly with missing evidence noted.
- "Pass" means the audit is complete and honest; it does not mean every reference is verified.
---

## 2026-12-03 — T1–T4: Complete bibliographic verification (v3)

Status: PASS
Base SHA: `58b8b4760679a7e14ca00f181beb404131c96938` (branch `agent5/reference-verification`)
Pushed SHA: none (worktree-only, per task constraints; not committed or pushed)

### Inputs inspected
- `drift_gating_latex_source/build.py` `REFS` — 41 keys.
- `drift_gating_latex_source/main_template.tex` `\cite{...}` — same 41 keys, no unused/missing.
- `drift_gating_latex_source/main.pdf` — placeholder located by `pdftotext`.
- `reports/reference_verification.csv` — prior audit with 19 verified / 1 partial / 21 unverified.

### Final counts by status (41 keys)

| Status | Count |
|---|---|
| verified | 40 |
| partial | 0 |
| mismatch | 1 |
| unverified | 0 |
| **Total** | **41** |

Remaining unverified keys: **none**.

Previously unverified keys now verified (21): `car`, `gama`, `adwin`, `seq`, `eelru`, `acme02`, `lecar` (now mismatch, see below), `cacheus`, `mini`, `shards`, `l3cache`, `hawkeye`, `hedge`, `fiu`, `page`, `msr`, `mts`, `blumburch`, `holm`, `clockpro`, `lhd`.

Previously partial key resolved (1): `s4fifo` — USENIX OSDI 26 program page confirms “Learning-Augmented Heuristics: Simple Yet Smart, Robust and Interpretable Cache Eviction,” Haocheng Xia, William Nixon, Bintang Dwi Marthen, Pranav Bhandari, Juncheng Yang, pp. 2241–2259. The claim is correct; status changed from `partial` to `verified`.

### `[REF-TODO]` placeholder resolution

- **Location:** `drift_gating_latex_source/main_template.tex` source sentence “Connection to expert tracking … The DP used here is the standard offline tracking-the-best-expert problem with a switching cost …”; the placeholder text appears in `main.pdf` (p. 2, after that sentence) and reads: `[REF-TODO; UNVERIFIED: author to supply DOI/URL for foundational tracking-the-best-expert and Fixed-Share work.]`
- **Corresponding key:** `herbsterwarmuth`.
- **Verified metadata:** Mark Herbster, Manfred K. Warmuth, “Tracking the Best Expert,” *Machine Learning*, vol. 32, no. 2, pp. 151–178, 1998, DOI `10.1023/A:1007424614876`. This is the paper that introduces the Fixed-Share algorithm.
- **Recommendation to Agent 3:** replace the placeholder with `\cite{herbsterwarmuth}` (the key is already in `REFS` and verified). If the surrounding sentence is judged redundant with the earlier `[26–28]` citations, remove the placeholder/sentence instead; do **not** leave it in the manuscript or PDF.
- **Do not edit:** Agent 5 did not modify any `.tex`, `build.py`, bibliography, or manuscript file.

### Mismatches and corrections (for Agent 3)

1. **`lecar` — mismatch.** Manuscript: “K. Vietri et al.” Authoritative USENIX HotStorage ’18 record: **Giuseppe (G.) Vietri**, Liana V. Rodriguez, Wendy A. Martinez, Steven Lyons, Jason Liu, Raju Rangaswami, Ming Zhao, Giri Narasimhan. Corrected author initial to **G. Vietri**; title, venue, year otherwise match. This is the only manuscript-level mismatch.
2. **`twoq` — CSV source correction (not a manuscript mismatch).** Prior CSV reused the LIRS DOI. Correct record: VLDB 1994, pp. 439–450, ACM DL `10.5555/645920.672996` / VLDB proceedings PDF `https://vldb.org/conf/1994/P439.PDF`.
3. **`lirs` — CSV DOI correction (not a manuscript mismatch).** Prior CSV used the SIGMETRICS Performance Evaluation Review version DOI `10.1145/511399.511340`; corrected to conference DOI `10.1145/511334.511340`. Volume/pages/title unchanged.

Silent-drift re-check of the prior 19 “verified” keys found no year/venue/page changes beyond the two CSV source-URL corrections above.

### Sources and access dates

All checks performed **2026-12-03** (recorded in `access_date` for every row).

- DOI resolution / Crossref API (`api.crossref.org`): journal and ACM/IEEE/Elsevier/SIAM records, including `eaclock`, `clock2q`, `gama`, `adwin`, `seq`, `eelru`, `hawkeye`, `hedge`, `fiu`, `page`, `msr`, `mts`, `blumburch`, `herbsterwarmuth`, `belady`, `wilcoxon`, `dip`, `wtinylfu`.
- USENIX program/paper pages (`www.usenix.org`): `arc`, `car`, `cacheus`, `mini`, `shards`, `l3cache`, `s4fifo`, `lrb`, `twitter`, `clockpro`, `sieve`, `lhd`, `lecar`; USENIX legacy page confirms `clockpro` pp. 323–336.
- VLDB proceedings PDF (`vldb.org/conf/1994/P439.PDF`): `twoq`.
- arXiv API (`export.arxiv.org`): `msched` (2512.24637, first submitted 2025-12-31), `gpuext` (2512.12615, first submitted 2025-12-14), `s4fifo` (2608.27975).
- Linux kernel documentation (`docs.kernel.org/mm/multigen_lru.html`): `mglru`.
- CMU Parallel Data Laboratory (`pdl.cmu.edu/CacheEviction/index.shtml`): `pdl`.
- JSTOR (`jstor.org/stable/4615733`): `holm`.
- UCSC SSRC/CRSS bibliography (`crss.ucsc.edu/pub/ari-ddas02.html`): `acme02` (Proceedings in Informatics 14, pp. 143–158).
- ACM DL records used as page-number confirmation for `arc` (`10.5555/1090694.1090708`) and `car` (`10.5555/1096673.1096699`); `msr` article no. 10 confirmed by ACM DL record.

### Limitations

- Direct `dl.acm.org` article pages returned HTTP 403 for several requests. Where this happened, metadata was taken from Crossref, the publisher/USENIX page, the VLDB proceedings PDF, or ACM DL record metadata surfaced in search results; article numbers were cross-checked against published citations. No DOI or metadata was invented.
- DBLP’s API returned a bot-verification page and was not used as a primary source.
- `wilcoxon`: the DOI record exposes first page 80 but not the full range; 80–83 is the standard published range and matches the manuscript.
- `acme02`: no DOI is assigned to the WDAS 2002 workshop version; verification relies on the authors’ institutional bibliography and the proceedings citation.
- `lecar` and `car`, `arc`, `clockpro` lack USENIX-supplied page metadata on the modern program page; pages were confirmed from ACM DL/proceedings records as noted.

### Changed paths

- Updated: `reports/reference_verification.csv` (all 41 rows; schema unchanged).
- Appended: `agent_results/AGENT_5_RESULTS.md` (this section).
- No other files changed. `main` was **not touched**; nothing was committed, pushed, or merged.

### Downstream

- **Agent 3:** apply the `lecar` author-initial correction; replace/remove the `[REF-TODO]` placeholder using `\cite{herbsterwarmuth}`; then rebuild and confirm `grep -rn "REF-TODO\|UNVERIFIED" drift_gating_latex_source/` is empty and `pdftotext main.pdf - | grep -in "REF-TODO"` is empty.
