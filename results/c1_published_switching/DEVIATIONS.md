# C1 deviations log (PREREG_C1_PUBLISHED_SWITCHING.md, commit b5cfdc0)

- 2026-12-10: No deviation from the pre-specified design. Implementation notes, all fixed in the
  pre-specification before any code was written:
  - The paper's T (15 minutes wall time) is replaced by W references; the shadow capacity is C,
    not the paper's "average free block queue".
  - The paper does not specify how resident blocks enter S3-FIFO on an LRU->S3-FIFO switch.
    Our implementation uses HAP's shared `load()` migration: resident pages in recency order
    plus access counts.
  - P6 is reported with the no-switch fallback (Table 1); the raw beam value is kept in
    `pairs.csv` as `p6_gain_raw`.
- 2026-12-10 (after the runs; a diagnosis, not a deviation): on every pair with C >= W, the cold
  shadows never fill during one interval, both policies record identical hits, and the paper's tie
  rule keeps LRU. These pairs are 76 of 159 at W = 50,000 (see
  `summary.json: diagnosis_cold_shadow_ties`). This property belongs to the rule as pre-specified;
  E1 (warm shadows) is the pre-specified alternative reading and is reported alongside.
