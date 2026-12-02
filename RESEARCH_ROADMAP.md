# Research Revision Roadmap

Status snapshot: 2026-12-02
Working branch: `dev`

This roadmap records the remaining work for the manuscript, *When Does Policy
Switching Beat the Best Static Policy? A Reproducible Headroom Study*. A phase
is not submission-ready merely because its code runs: its inputs, analysis,
tests, interpretation, and generated paper outputs must agree.

## Completed or substantially implemented

- **Phase 1 — Noise-floor controls:** stationary Zipf and shuffled controls,
  analysis, tests, and manuscript material exist. The within-trace headroom
  split still needs a control correction using policy-level control losses.
- **Phase 2 — Calibrated switch costs:** empirical post-switch divergence and
  calibrated-oracle analyses exist. Treat the observed cost as a descriptive
  proxy, not a causal measurement of metadata-migration cost.
- **Phase 3 — Matched policy pools:** controller, modern six-policy, and
  all-21-policy comparisons exist.
- **Phase 4 — Idealized policy-local state:** parallel full-capacity policy
  states and comparisons exist. This is a counterfactual; candidates do not
  share one physical resident set.
- **Phase 5 — Counterexamples and DP framing:** the C=2 full-trace example is
  6 independent-replay misses versus 5 state-carrying misses. Other requested
  toy cases and the standard offline-DP framing are included. Keep the
  alternate document generator synchronized.
- **Phase 6 — Trace-only drift analysis:** metrics, outputs, tests, and a
  Results fragment exist. Before accepting or integrating them, correct the
  high-versus-low family-cluster bootstrap to jointly resample families that
  occur in both groups, and clarify that subgroup selection values use the
  whole-cohort global-static baseline. Regenerate and revalidate all Phase 6
  outputs after those fixes. The broad drift-predicts-material-gain claim is
  not supported by the current results.

## Next work, in order

1. **Finish Phase 6 review fixes.**
   - Jointly resample overlapping families for high-minus-low contrasts.
   - Add a regression test for a family represented in both groups.
   - Make the subgroup table's signed whole-cohort-baseline components
     unambiguous or omit them from subgroup comparisons.
   - Regenerate CSV, JSON, figure, and Results fragment. Run Phase 6 and
     noise-floor tests; confirm unchanged thresholds, seeds, and cohorts.
2. **Phase 7 — Shadow-ranking regret.**
   - Compute per-window regret for ContShadow-0.2C and FullShadow-1.0C.
   - Compare same-window fidelity separately from next-window prediction.
   - Add matched random, always-S3-FIFO, always-CAR, and previous-window-winner
     baselines where the recorded inputs support them.
   - Report family-level summaries, cluster intervals, and top-1 agreement
     only alongside regret.
3. **Phase 8 — Statistical reporting.**
   - Preserve raw p-values; add one-sided Wilcoxon tests for H2 with Holm
     correction and retain two-sided results as supplementary analysis.
   - Add family medians, a family-level forest plot, and leave-one-family-out
     sensitivity.
   - Regenerate and audit the trigger-count, PDL WSS, and window-size
     inconsistencies against script outputs.
4. **Phase 9 — Trace corpus.**
   - Build the documented long-trace acquisition/conversion workflow when
     source paths and redistribution terms are available.
   - Target at least 40 windows at W=50,000 where source traces permit.
   - Classify the instrumented traces as families and seeds, report the
     trace-level metadata, and keep conclusions limited to observed traces.
5. **Phase 10 — External policy validation.**
   - Run the requested libCacheSim comparisons when the dependency is
     available, using matched traces and capacities.
   - Investigate the S3-FIFO discrepancy with a step-by-step trace comparison;
     fix it or document the exact rule difference with evidence.
   - Keep approximate “-style” policies out of headline claims unless
     independently validated; report before/after results for any fix.
6. **Phase 11 — Final manuscript rewrite.**
   - Rewrite the abstract and contributions only after result tables are
     frozen.
   - Remove unsupported controller, prototype, detection, or generality claims
     unless the complete methods and data are present.
   - Move artifact paths and implementation details out of the main text where
     appropriate. Resolve all reference placeholders only from verified
     DOI/URL details.
7. **Final artifact and submission audit.**
   - Regenerate tables and figures from raw data with one documented command;
     build the manuscript and supplement.
   - Produce a number-to-source consistency report for the abstract,
     introduction, Results, and conclusion.
   - Verify the target journal's double-blind policy and ensure the submitted
     package follows it.
   - Keep the named local submission PDF outside Git unless the authors
     explicitly change that instruction.

## Acceptance rule

For each phase, record the exact reproduction commands, changed files, raw
outputs, tests, material result changes, and limitations. A failed or
inconclusive hypothesis must be reported as such; thresholds, cohorts, and
analysis rules must not be changed merely to obtain a more favorable result.
Do not treat this development roadmap as evidence that pending experiments
have run.
