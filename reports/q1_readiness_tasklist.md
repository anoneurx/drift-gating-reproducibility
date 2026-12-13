# HAP paper: Q1 readiness task list (review of 2026-12-10)

Source reviewed: `submission/HAP_paper_with_supplement_for_review.pdf` (51 pp.: main 22, supplement 29).
Rules for every task: no invented numbers, keep every caveat, record OLD->NEW, back up before editing,
re-run `check_paper_numbers.py` after every text change.

## Missing items found (what the paper lacks)

| # | Missing item | Where it shows | Severity |
|---|---|---|---|
| M1 | Target venue is not Q1: Scimago 2025 lists ACM TOS as Q2 (SJR 0.729, Hardware & Architecture) | venue choice | Blocker for "Q1" goal |
| M2 | 2026 work close to HAP is not cited or positioned: SCION (arXiv 2605.01055), WAKMan (arXiv 2610.36355), Merlin (OSDI '26), "Beyond Static Policies" (arXiv 2605.05471), "When Does Trace-Driven Evaluation Mislead MoE Expert Caching?" (arXiv 2608.07911) | Sec. 2, Novelty paragraph | Blocker (novelty) |
| M3 | HAP is never applied to a published *switching* evaluation (Sec. 12 audits static-policy claims only) | Sec. 12 | Blocker for a top paper |
| M4 | The P2 "replay overstates" result depends on lossy migration: Supplement S12 shows full policy-local state reproduces replay exactly (DP-beta0: 0.5062 = replay; lossy is worse by 0.00588 on 151/264). Abstract and intro do not say this. | Abstract, Sec. 1, Sec. 8, Table 10 | High (reviewer will find it) |
| M5 | HC1/HC2 not rerun without CAR (CAR fails libCacheSim; only HC4 was rerun on modern5) | Sec. 6, Sec. 8 | High |
| M6 | Revision leftovers in main and supplement: Sec. 10.3 "Moved to the supplement ... this version"; S27 title "Material Moved from the Main Text" and "previous version"; S27.14 old paragraphs verbatim; S11 "verified in this revision" | main + supplement | High (cheap) |
| M7 | Stale supplement cross-references: S24 points to main sections "Sensitivity Analysis" and "Robustness and Generality", which do not exist; S27.2 says "tables appear in the supplement" while inside the supplement | supplement | Medium (cheap) |
| M8 | Duplicated text: S4 gives the same H3 paragraph twice | supplement | Medium (cheap) |
| M9 | Supplement uses IEEE-style small-caps "TABLE S2.1" headings while the main paper is ACM acmart | supplement | Medium |
| M10 | Abstract leads with numbers before naming HAP | abstract | Medium |
| M11 | Title says "Page Replacement"; confirmatory corpus is block/CDN/KV object caches | title | Medium |
| M12 | Over-hedging ("pre-specified, not pre-registered", "exploratory", "rule met" repeated dozens of times) | whole paper | Medium |
| M13 | No relative effect sizes (e.g. +0.0084 on 0.5422 is about 1.5% relative) | Sec. 8, 9, 13 | Medium |
| M14 | HAP not packaged as a one-command tool | repo | Medium (impact) |
| M15 | Repo name `drift-gating-reproducibility` does not match the paper | Data availability | Low |
| M16 | Pre-specification commit 625925b has timezone +0100; other commits +0500 | provenance | Low (prepare answer) |

Checked and fine: no fabricated or dummy data (all spot-checked numbers trace to results files;
`check_paper_numbers.py` OVERALL OK; manifest has SHA-256 for all 53 held-out traces); synthetic data
only where labelled (planted controls, Zipf noise floor, `synth_zipf` unit test); all five 2025–2026
references verified (3L-Cache, S4-FIFO OSDI '26, LPR Sci. Rep., EACLOCK TKDE, Clock2Q+ PVLDB).

## Task list (do in this order)

### Phase A — decisions (user)
- [ ] A1. Choose the Q1 target. Verify on scimagojr.com (or JCR, if your institution uses JCR) for the
      category that counts for you. Candidates seen as Q1 in Scimago 2025: IEEE TPDS (SJR 1.866),
      Future Generation Computer Systems (SJR 1.484). Not yet checked: IEEE Trans. Computers,
      J. Systems and Software, ACM TOMPECS. Changing publisher means reformatting from acmart.
- [ ] A2. Pick the published switching system for M3 (task C1). Candidates: WAKMan (switches
      LRU/S3-FIFO by asking which policy would have served the last T minutes better — exactly the
      replay estimate HAP audits), Merlin (OSDI '26, switches between base eviction algorithms),
      "Beyond Static Policies" (oracle gains without switching costs). Check that code and traces are public.

### Phase B — text fixes (no new runs, ~1–2 days)
- [ ] B1. M6: delete Sec. 10.3 "Moved to the supplement" paragraph; retitle S27 ("Additional Analyses"),
      drop "previous version"/"this revision" wording; remove S27.14 from the submission (keep in repo).
- [ ] B2. M7: fix S24 and S27.2 cross-references.
- [ ] B3. M8: remove the duplicate H3 paragraph in S4.
- [ ] B4. M4: state in abstract, Sec. 1 and Sec. 8 that the live-vs-replay gap arises because a single
      cache cannot carry every policy's private state; cite S12 (full-state replicas reproduce replay
      but cost ~7,200 ns/ref, about 100x S3-FIFO's 62.7). Add a row to Table 10.
- [ ] B5. M10: rewrite abstract: problem -> HAP -> evidence -> limits.
- [ ] B6. M11: retitle to "Cache Replacement" (or scope the title explicitly).
- [ ] B7. M12: keep qualifiers in Table 10 and one "Status of evidence" paragraph; remove repeats.
- [ ] B8. M13: add relative effect sizes computed from reported numbers only.
- [ ] B9. M2: add a related-work paragraph on the five 2026 papers and say what HAP adds to each
      (read each paper first; do not characterise from abstracts).
- [ ] B10. M9: restyle supplement tables to match acmart.
- [ ] B11. Re-run `check_paper_numbers.py`, rebuild PDFs, record OLD->NEW.

### Phase C — new experiments (real runs only)
- [ ] C1. M3: apply HAP (P1, P2, P5, P6) to the system chosen in A2; report whether its claimed gain
      survives. Pre-specify the hypotheses in a public commit before running.
- [ ] C2. M5: rerun HC1 and HC2 on modern5 (check `results/holdout/raw/exploratory_modern5` first).
- [ ] C3. M4 (optional, strengthens B4): a ghost-list-preserving migration between related policies
      (e.g. ARC<->CAR) to show how much of the P2 gap state transfer recovers.

### Phase D — packaging and submission
- [ ] D1. M14: `hap audit --trace X --pool Y` command that prints Table 1 decisions.
- [ ] D2. M15: rename repo or explain the name in README; update URLs in paper.
- [ ] D3. M16: one-line provenance note ready for the cover letter / response.
- [ ] D4. Reformat for the chosen venue (A1); update cover letter; suggest reviewers.
- [ ] D5. Final pass: `make test`, `make verify`, `check_paper_numbers.py`, clean-clone build.

## Expected effect
Phase B only: ~7/10 (major revision). B + C1 + C2: ~8.5/10. The M2 positioning (B9) and C1 decide
whether a Q1 reviewer sees the work as novel.

## Status (2026-12-11, branch q1-revision-tpds)

| Task | Status | Evidence |
|---|---|---|
| A1 venue | Done: IEEE TPDS | `make pdf-tpds` -> main_tpds.pdf, 15 pp, abstract 249 words |
| A2 C1 target | Done: WAKMan (no public code; rule reimplemented) | PREREG_C1_PUBLISHED_SWITCHING.md, commit b5cfdc0 pushed before any code |
| B1 M6 leftovers | Done | no "previous/this version", "moved" wording in main or supplement |
| B2 M7 cross-refs | Done | S24, S27.2 fixed |
| B3 M8 duplicate | Done | S4 deduplicated |
| B4 M4 lossy migration | Done | Sec. 8 + threats row; S12 replicas + C3 ghost transfer |
| B5 M10 abstract | Done | protocol first |
| B6 M11 title | Done | "Cache Replacement" |
| B7 M12 hedging | Partly: abstract/contributions trimmed; table labels kept (needed) | |
| B8 M13 relative effects | Done | 1.6% (HC1), 0.7% (HC2) |
| B9 M2 related work | Done | 5 papers read in full; P7 credited to SCION |
| B10 M9 table style | Resolved by venue: supplement's IEEE-style tables match TPDS | |
| B11 checks | Done | check_paper_numbers OVERALL OK |
| C1 M3 | Done | Sec. 12 subsection; results/c1_published_switching/summary.json |
| C2 M5 | Done | results/holdout/exploratory_hc12_modern5.json; Sec. 6 |
| C3 | Done (exploratory) | results/c3_ghost_migration/summary.json; Sec. 8 |
| D1 M14 tool | Done | tools/hap_audit.py, tests/test_hap_audit.py, make hap-demo |
| D2 M15 repo name | Done | README note |
| D3 M16 timezone | OPEN: needs the authors' explanation | commit 625925b is +0100 |
| D4 cover letter | Done except author-only slots | AI-use disclosure, suggested reviewers |
| D5 final checks | Done | make test PASS (stale pool test fixed), make verify 15/15 PASS |

## Final status (2026-12-11, commit 0da318a)

- D3 timezone: resolved. 234 of 278 commits carry +0100 and 44 carry +0500; 625925b matches every commit around it, so it reflects the machine's timezone setting at the time, not an edit.
- Page limit: IEEE CS policy covering TPDS sets 12 formatted pages (references included; charged up to 18). Manuscript is now 12 pages. Wide tables (margins, pools, decomposition, threats, sources, published claims, Redis/bytes) moved verbatim to supplement Section "Extended Tables for the Main Paper"; full power and margin paragraphs and SWHIDs moved to the supplement.
- AI disclosure (IEEE policy): in Acknowledgments and cover letter (Draft A, approved by the user).
- Suggested reviewers: methodology-focused list in the cover letter (check conflicts before submitting).
- Package: submission/tpds/ (manuscript, supplement, cover letter, source zip that compiles standalone to 12 pages). make test and make verify pass; check_paper_numbers OVERALL OK.

Left for the authors (cannot be done from here): confirm the page limit on the TPDS author page; check reviewer conflicts and enter contact details; merge q1-revision-tpds, tag the submitted version and request a Software Heritage save; submit via ScholarOne.

## Supervisor feedback round (paused 2026-12-11 ~01:00; resume next session)

Done and pushed (commit 83674af):
- Point 5: beam vs replay CI = -0.0012 [-0.0046, +0.0014] (not significant; beam worse on 117/159). All "beam beats replay" claims corrected (abstract, contributions, Sec. 8, discussion, conclusion, cover letter).
- Point 4 (part): supplement title fixed; "three V2 variants" defined; US spelling; Evaluation Design condensed (noise-floor method -> supplement).

Stopped mid-run (partial outputs, NOT committed; rerun rather than trust):
- Point 1 independent source: pre-spec PREREG_INDEPENDENT_SOURCE.md pushed (commit 833b060, UMass SPC traces) BEFORE download. 5 trace files downloaded and checksummed in traces_independent/ (117 MB); conversion (reproduction/independent/convert_spc.py) was in progress; no results yet. Resume: convert, run holdout pipeline + WAKMan rule, results/independent/.
- Point 2 CAR-free headline: reproduction/holdout/headline_modern5.py written; partial raw in results/holdout/raw/headline_modern5/; HC3 (controllers with modern5 candidates) and HC5 not finished. HC1/HC2/HC4 modern5 already done.
- Point 3 WAKMan broadening: reproduction/c1_broaden/ (wak_broaden.cpp etc.); partial results/c1_broaden/ (two-policy W=50k done; modern5 pool and W=10k/250k incomplete); reports/c1_broaden_table.tex draft.

Still to do after runs: rewrite Sec. 6 and Sec. 8 around the CAR-free headline; promote WAKMan reversal to intro/abstract with claim-vs-verdict table; add independent-source results; shorten intro (1,091 words) and keep TPDS at 12 pages; rerun check_paper_numbers, make test, make verify; rebuild supervisor PDF.

## Supervisor feedback round: completed 2026-12-11 (commit dba05b6)
1 independent source: UMass SPC, pre-spec 833b060; 4/6 rules met, IC1/IC2 failed (replay understates on WebSearch) -> Sec. 9.3, Table 3; reported as failures.
2 CAR-free headline: modern5 reruns, all five held-out rules met (HC4 stratum CI includes 0); case-study live-vs-replay not significant without CAR/LFU-A -> Sec. 8 "Without CAR", Sec. 10.3.
3 WAKMan broadened: 10 configurations, reversal in 6; intro contribution + abstract + Table 5.
4 cuts/cleanup: intro 721 words; supplement title; V2 variants defined; US spelling. 12 pages.
5 beam vs replay CI: -0.0012 [-0.0046, +0.0014], claims corrected.
Not done: a second real system besides Redis (point 1 alternative); CAR not modified to match libCacheSim (removed from headline instead).
Review PDF: submission/HAP_TPDS_for_supervisor_review_2026-12-11_round2.pdf (48 pp). make test, make verify, check_paper_numbers pass.

## Round 4 (2026-12-11): second published audit done; second independent corpus PAUSED
- Done and pushed (ce1b410): LeCaR/CACHEUS audit (pre-spec 8cafaad) in Sec. 12.2 + intro; paper 12 pages.
- PAUSED by the user at ~14:30: second independent corpus (pre-spec 98732a0: WorldCup 40-file sample, NASA/ClarkNet/Saskatchewan/Calgary web logs, Azure Functions 2020). Only 11 of 40 WorldCup files downloaded (server ita.ee.lbl.gov stalled parallel transfers); partial .part files remain; partial runs in results/independent2/raw (not analyzed, not in the paper, uncommitted). Scripts in reproduction/independent2/ (uncommitted). To resume: restart downloads resumably (curl -C -, speed-limit, <=2 connections), fetch Azure from GitHub, then run convert/run/analyze; or decide to proceed with the files obtained (a logged deviation from the pre-specified sample).

## Round 4 complete (2026-12-11, commit 71c8d11)
- Second independent corpus (pre-spec 98732a0; web logs + Azure, 33 traces, 99 pairs): 5/6 rules met, KC4 failed; in Sec. 9.3, Table 3 (two corpora), Figure 2.
- CACHEUS reversal on 2 of 3 corpora; LeCaR claim fails naively on all 3 (Sec. 12.2).
- Review PDF: submission/HAP_TPDS_for_supervisor_review_2026-12-11_round4.pdf (48 pp). 12 pages; make test, make verify, check_paper_numbers pass.
- Disk: traces_independent2/ (~1.4 GB, untracked) can be deleted after archiving checksums; /tmp is near full (old project folders /tmp/n13_suffixes, /tmp/planted_*), left for the user.

## Round 5 (2026-12-12/13): supervisor's five mandatory fixes
- 1 headline: leads with 24/159 pairs at |live - replay| >= 0.02; mean +0.0085 stated as small. 2 planted v3: PV1-PV5 pass. 3 claims limited to one migration mechanism (ghost transfer exploratory). 4 S3-FIFO makes libCacheSim's choices in the held-out and independent studies (18/18; 324/324 pairs). 5 cover page removed; DOI still pending (user mints it from the final version).
- Error found and fixed: access counts handed over at a switch started at 1 instead of 0 (P2, P6, WAKMan, ghost tools). All affected runs repeated, including case study, planted v1/v2, calibration. Superseded files: results/count1_superseded/, results/lcs_primary_count1/.
- Changed conclusions: case-study P2 error is no longer material or significant (controller6 +0.0001); UMass now 6/6; WAKMan reversal only on held-out.
- Idealized-state file was stale (before the Dec 3 S3-FIFO fix); rerun.
- Summary for the user: MORNING_REPORT.md.
