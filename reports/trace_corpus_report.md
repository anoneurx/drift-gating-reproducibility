# Trace-Corpus Adequacy Audit (Agent 2, Task 3)

**Worktree:** `/home/kashie/Sem 5/research-agent2`
**Branch:** `agent2/validation-corpus`
**Base commit:** `58b8b47`
**Date:** 2026-12-03
**Status: PASS.** All metadata trace back to manifest rows and actual trace
bytes; calculations are tested; missing long-trace coverage is reported as a
limitation, not filled with synthetic estimates.

No manuscript, Phase 6 output, study config, or other agent's file was edited.
`main` was not touched and nothing was committed or pushed.

---

## 1. Method

The audit uses only trace-derived quantities, never miss-rate outcomes, so the
cohort cannot be selected by result:

- trace length = file bytes / 4 (headerless little-endian `uint32` page refs,
  matching `src/pathA_sim.cpp`);
- WSS = number of distinct pages;
- max page id = largest page number;
- compulsory misses = number of distinct pages; compulsory miss fraction =
  distinct / references for any cache smaller than WSS;
- evaluation windows use the simulator rule
  `warm = min(100000, floor(refs * 0.1))`,
  `eval_windows = floor((refs - warm) / W)`;
- raw windows `floor(refs / W)` are also recorded;
- family/seed/split structure is parsed from the manifest and trace names;
- a SHA-256 is recorded for every trace.

Frozen configuration: `configs/trace_corpus_audit.json`.
Runner: `reproduction/pathA_study/audit_trace_corpus.py`.
Raw table: `results/raw/trace_corpus_audit.csv` (88 rows).
Summary: `results/reproduced_statistics/trace_corpus_audit.json`.
Tests: `tests/test_trace_corpus_audit.py` (9/9 pass).

Reproduction:

```bash
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/audit_trace_corpus.py

# recompute and compare byte-for-byte against the committed CSV/JSON:
PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 reproduction/pathA_study/audit_trace_corpus.py --check

PATH_A_TMP=/home/kashie/agent2_scratch \
  python3 tests/test_trace_corpus_audit.py -v
```

---

## 2. Corpus shape

| Source | Traces | Families | Evaluation windows at W=50k (min / median / max) | Redistribution |
|---|---:|---:|---:|---|
| `instrumented_program` | 60 | 15 | 5 / 5 / 5 | CC-BY-4.0, locally generated |
| `real_app_pageref` | 10 | 3 | 5 / 9 / 43 | CC-BY-4.0, locally generated |
| `fiu_public` | 12 | 6 | 7 / 9 / 9 | upstream-only in this worktree |
| `pdl_public` | 6 | 6 | 18 / 18 / 18 | upstream-only in this worktree |
| **Total** | **88** | **30** | **5 / 5 / 43** | |

- Total references: **37,897,896**.
- Per-trace references: min 300,000; median 300,000; max 2,290,995.
- Total per-trace distinct pages: 4,183,588.
- Manifest consistency: **88/88** rows match the actual bytes for references,
  WSS, max page id, and `np = max_id + 1`.

### Family / seed structure

- 15 instrumented-program families x 4 variants (`default`, `s101`, `s202`,
  `s303`): 60 traces. These are correlated seed variants of the same kernel,
  not 60 independent families.
- 6 FIU families x 2 splits (`train`, `test`): 12 traces.
- 6 PDL families x 1 trace: 6 traces.
- 3 real-application families: `git` (2 seeds), `python` (2 seeds), `sqlite`
  (3 workloads x 2 seeds = 6 traces): 10 traces.

---

## 3. Compulsory miss fraction

Computed as distinct pages / references. It is a first-touch fraction for any
cache smaller than WSS.

| Statistic | Value |
|---|---:|
| Minimum | 0.000383 (0.0383%, `prog_stringmatch`) |
| Median | 0.013657 (1.37%) |
| Maximum | 0.731385 (73.14%, `pdl_cloudphysics`) |

The highest compulsory fractions are `pdl_cloudphysics` (0.7314),
`fiu_ikki_test` (0.6521), `fiu_ikki_train` (0.5986), `pdl_twitter` (0.5000),
and `fiu_homes_test` (0.4910). The lowest are the small instrumented kernels
(`prog_stringmatch*`, 0.00038-0.00040). High compulsory fractions mean a large
share of misses is not policy-controllable at these capacities; this is a
trace property, not an outcome-based selection.

---

## 4. The >= 40 windows at W = 50,000 requirement

Using the simulator warm-up rule:

| Evaluation windows at W=50k | Traces |
|---|---:|
| >= 40 | 1 |
| 10-39 | 7 |
| 5-9 | 80 |
| 1-4 | 0 |
| 0 | 0 |

**Only `git_repo_s202` meets the requirement**, with
`(2,290,995 - 100,000) / 50,000 = 43` evaluation windows. `git_repo_s101`
provides 35, the six PDL traces provide 18 each, FIU traces 7-9, and the
instrumented traces 5 each. No other trace can support 40 windows at this
size; the audit does not claim otherwise.

Window counts at the other sizes (median across 88 traces):

| W | Median eval windows | Max eval windows |
|---:|---:|---:|
| 5,000 | 54 | 438 |
| 10,000 | 27 | 219 |
| 25,000 | 10 | 87 |
| 50,000 | 5 | 43 |
| 100,000 | 2 | 21 |

---

## 5. Licensing and extension boundary

- `instrumented_program` and `real_app_pageref` traces are locally generated
  and redistributable under CC-BY-4.0.
- `fiu_public` and `pdl_public` traces are upstream-only in this worktree and
  must not be redistributed. They are used locally for analysis only.
- No additional production traces were fetched. The task requires the owner to
  supply source paths or approve exact public sources and licensing. No
  converter was written because no new record format or source could be
  verified; inventing URLs, formats, seeds, or data was explicitly avoided.

---

## 6. Family-weighted limitations and generality boundary

- The corpus is kernel-heavy: 60/88 traces and 15/30 families are
  instrumented kernels, and only 5 evaluation windows at W=50k are available
  per trace. Family-level conclusions have at most four correlated seed
  observations per kernel.
- 80/88 traces provide only 5-9 windows at W=50k. Claims about long-horizon
  switching (>= 40 windows) rest on a single real-application trace
  (`git_repo_s202`) and cannot be generalized to the corpus.
- 18/88 traces (12 FIU + 6 PDL) are public-trace prefixes, not full production
  traces, and are upstream-only for redistribution.
- The audit therefore supports corpus-descriptive statements and
  window-count feasibility, not a claim that the corpus represents production
  storage workloads at large.

---

## 7. Checksums

| Artifact | SHA-256 |
|---|---|
| `configs/trace_corpus_audit.json` | `46dda66cc80a0295324aa51d157038f2dd40f80d8868b998e2e574927cbfb120` |
| `reproduction/pathA_study/audit_trace_corpus.py` | `0478034cb789594fbcca49c9d223d33b55e131adbef9bc8d8d7294313b4989a8` |
| `results/raw/trace_corpus_audit.csv` | `e847e06aaa378007aea71729f8312abbafcdec5604a21e27ecbfee8bce0fc18d` |
| `results/reproduced_statistics/trace_corpus_audit.json` | `2bfcc6690f54e9a41e5cbe5ae7a96bf08ab7871be93f9833f13f0dfecc684814` |
| `tests/test_trace_corpus_audit.py` | `97e702426ce5bd8115f80bc77f6a484ea7ee8e4a7db6352a3b0808de61b52242` |
| `results/raw/manifest.csv` (input) | `411f2a6e4584715b2e902c5dc65f7529c54b00580a8c8ad93f5508ee3abbf435` |

Per-trace SHA-256 values are in the `sha256` column of
`results/raw/trace_corpus_audit.csv`, so every row can be traced to exact
bytes.

---

## 8. Conclusion

Task 3 passes: the metadata is derived from real trace bytes and manifest rows,
the calculations and schemas are tested, licensing is respected, and the
missing long-trace coverage is reported as a limitation. The corpus cannot
support a general >= 40-window claim at W=50k beyond `git_repo_s202`.
