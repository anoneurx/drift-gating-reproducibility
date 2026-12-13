# Morning report: 13 December 2026

All runs finished, and every result was checked against the supervisor's five mandatory fixes.
**Four fixes are done. The fifth is done except for the Zenodo DOI, which only you can create.**

## 1. The five fixes

| # | Fix | Status | What the results show |
|---|-----|--------|-----------------------|
| 1 | Lead with the number of pairs, not the average | **Done** | The abstract, introduction, results and conclusion now lead with **24 of 159 pairs (15%)** where live and replay differ by 0.02 or more (largest 0.087). The average, +0.0085, is stated to be small. |
| 2 | Planted control v3 | **Done, all 5 criteria pass** | Replay reported a false gain of 0.030-0.054 on 18 of 18 traces, where the true gain is at most 0.00015. P2 rejected all 18. |
| 3 | Second mechanism, or limit the claim | **Done by limiting the claim** | The paper now says its live results hold for **one** migration mechanism. The "V2" variants only change when to switch, not how state moves. Ghost-list transfer is the only second mechanism and recovers just 4.3% of the gap, so it stays exploratory. |
| 4 | libCacheSim as primary | **Done** | For the held-out and independent studies, our S3-FIFO now makes libCacheSim's choices: **18 of 18** configurations (was 13), and all five `modern5` policies match on 324 of 324 pairs. Everything was rerun. |
| 5 | Submission version | **Done except the DOI** | The cover page is gone and the package is rebuilt at 12 pages. The text still shows `[ZENODO DOI PENDING]`. |

## 2. Please read: things that changed

1. **I found and fixed an error in our simulator.** At a switch, page access counts started at 1 instead of 0, so every
   moved page looked as if it had been used twice. It affected P2, P6, the WAKMan audit and the ghost-transfer test. The
   online controllers, Redis and byte-size studies were not affected. All affected runs were repeated, and the paper and supplement say so.
   Any **40/159 or 49/159** I gave you earlier is superseded; the final number is **24/159**.
2. **The case study no longer shows a replay error on average.** The `controller6` error went from +0.0010 to +0.0001 (not
   significant), and live execution is now slightly better than the best static policy there. Only 2-3 of 264 pairs reach
   0.02. The held-out study, Redis and the byte-size study carry this claim, and the paper says the case study alone would not have shown it.
3. **WAKMan's reversal now holds only on the held-out traces.** On UMass it disappeared, and on both independent sources
   WAKMan just matches S3-FIFO.
4. **An older file was out of date.** The idealized-state results (supplement) came from before an early-December simulator
   fix. I reran them: the gap is 0.0053 (was 0.0059), and the conclusion is the same.

## 3. Old and new numbers

| Result | First run | Final |
|---|---|---|
| Held-out pairs off by 0.02 or more | 29/159 | **24/159** |
| Held-out average replay error | +0.0084 | **+0.0085** |
| Held-out achievable gain (P6) | 0.0039 | **0.0030** |
| Held-out rules met | 5/5 | **5/5** |
| UMass rules met | 4/6 | **6/6** |
| Web + Azure rules met | 5/6 | **5/6** (the P4 rule still fails) |
| Independent pairs off by 0.02 or more | 0/165 | **0/165** |
| WAKMan vs S3-FIFO, held-out | +0.0137 | **+0.0160** (worse) |
| WAKMan vs S3-FIFO, UMass | +0.0152 (worse) | **-0.0017** (no difference) |
| Case study gain (controller6 / modern6 / modern5) | 0.0033 / 0.0031 / 0.0030 | **0.0034 / 0.0034 / 0.0031** |
| Planted v2, gain only P6 finds | 0.079-0.127 | **0.110-0.147** |
| Planted v1 | failed its main criterion (6/24) | **same, still reported as failed** |

The full before/after table is in the supplement, "Two Changes After the Pre-Specified Runs".

## 4. Weak points a reviewer may raise

All of these are stated in the paper.

- Both changes were made **after** the pre-specified runs, so the final numbers are not blind. The held-out decisions are the
  same before and after.
- The rule "count pairs off by 0.02 or more" was added after the studies. The pre-specified test was on the average.
- In planted v3, P2 **cannot** fail by design, because P2's schedule is one of those the exact optimum covers. The real tests
  there are PV1, PV4 and PV5.
- The case study, planted v1/v2 and the byte-size study still use our original S3-FIFO.
- The main held-out pool includes CAR, which matches libCacheSim on only 2 of 18. Without CAR it is 21/159 pairs and all five
  rules still hold.

## 5. What is left for you

1. Read `submission/tpds/HAP_TPDS_manuscript.pdf`, mainly the abstract, Section 6 and Section 10.
2. Check the author names and affiliations in `.zenodo.json`.
3. Update `main` and your other branches from `dev`. I did not touch them.
4. **Only after that**, make a GitHub release from the final version and let Zenodo archive it. Send me the DOI
   (`10.5281/zenodo....`) and I will put it in the paper and rebuild.

Do not submit before step 4: the PDF still says `[ZENODO DOI PENDING]`.

## 6. Final checks

| Check | Result |
|---|---|
| `make test` | pass, 0 failures |
| `make verify` | 15 pass, 0 fail |
| `check_paper_numbers.py` (paper numbers against result files) | OK |
| S3-FIFO against libCacheSim | 18 of 18 |
| Manuscript | 12 pages, abstract 248 words, no broken references |
| Source zip | compiles on its own to the same 12-page paper |
| `tools/check_submission_ready.py` | only the pending Zenodo DOI is left |

Problems during the night: planted control v1 stopped once because `/tmp` was full (it is only 437 MB). I reran it using the
main disk, and it finished normally. `/tmp/planted_wnvi1fpl` (84 MB, from 9 December) and `/tmp/n13_*` (about 150 MB) are old
leftovers. I did not delete them.

For your supervisor: `submission/HAP_TPDS_for_supervisor_review_2026-12-13.pdf` (paper and supplement, no cover page).
