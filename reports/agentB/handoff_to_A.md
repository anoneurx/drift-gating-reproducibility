# Task 5 / Task 6 Handoff: main_acmart.tex sentences citing removed phase6 content

The following sentences in `main_acmart.tex` still cite removed content from the old panel (c) "zero-cost headroom components" that included selection and total bars. The regenerated panel (c) now shows "switching headroom only" (low 0.0006 [0.0004, 0.0009]; high 0.0028 [0.0010, 0.0056]). These sentences need review by Agent A to determine whether the analysis results remain valid or need qualification.

---

## Sentences citing removed content (selection / total bars)

**Line 530** (Design implication section):
> "69.4% of the 0.0089 gap is per-trace policy assignment---a hindsight oracle that no evaluated online controller captures---11.8% is per-pair static selection, and only 18.8% is within-trace switching. The remaining component does not survive naive execution: executing the zero-cost DP schedule in one live cache raises the mean miss ratio to 0.5120, above the 0.5078 per-pair best static policy. Optimizing the switch points with cache state carried along the search recovers only 0.0033 over best static at zero cost and 0.0013 at full refill, with 4/90 and 1/90 family--capacity groups clearing 0.02. In the independent-replay DP (results/raw/finesweep.csv), no primary pair clears a 0.02 net gain once the assumed cost reaches 0.50C (W=5k: 18/264 at c=0, 13/264 at 0.10C, 0/264 at 0.50C, max 0.0122; W=10k: 16/264, 12/264, 0/264, max 0.0102; W=50k, 1--10% WSS: 4/264, 1/264, 0/264, max 0.0050). In the state-aware beam search (B=4, controller6), mean gain over best static decays smoothly across intermediate costs: 0.0031 (13/264 pairs >= 0.02) at beta=0.05, 0.0029 (13/264) at beta=0.10, and 0.0026 (11/264) at beta=0.25, before dropping to 0.0013 (5/264) at beta=1 (Table~\ref{tab:state-aware}). Sampled shadow ranking (ContShadow-0.2C) misidentifies the top-1 policy in 54.9% of evaluation windows (2,617/4,770; results/raw/shadow_ranking.csv); cold full shadow (FullShadow-1.0C) misidentifies in 47.2% (2,262/4,794), while heterogeneous switchTo() discards ghost state. The practical implication is that effort is better spent choosing the right static policy per workload class than on online switching, with state-aware search useful mainly as a diagnostic that pair-level headroom exists in a few families."

**Citation concern**: References "per-pair static selection" (11.8%) as a quantified component of the headroom gap that was originally displayed in the old phase6 figure panel (c) "zero-cost headroom components." The regenerated figure shows switching headroom only; selection headroom is uncorrected and reported separately. Agent A should qualify or annotate this sentence.

---

**Line 536** (Threats to validity, limitation (6)):
> "(6) Low statistical power & uncorrected selection component: With n=30 workload families, the minimum detectable effect is MDE ≈ 0.023, so null controller results represent an absence of evidence rather than proof of equivalence; furthermore, the per-trace and per-pair selection components in P4 are not noise-corrected."

**Citation concern**: Directly references "per-trace and per-pair selection components in P4" as uncorrected. These selection components were part of the headroom decomposition displayed in the old phase6 figure. The regenerated figure shows switching headroom only; selection headroom is reported separately. Agent A should annotate whether this remains a valid limitation or has been superseded by the revised figure.

---

**Line 549** (Conclusion section):
> "Across 88 traces at W=50k, the descriptive independent-replay split attributes 69.4% of the 0.0089 gap to per-trace policy choice and 18.8% to within-trace switching; because the split is not noise-corrected, we treat the within-trace share as exploratory. Executing the zero-cost DP schedule in one live state-carrying cache raises the mean miss ratio to 0.5120 and erases that within-trace gain. A state-aware beam search that carries cache state along each candidate path recovers a mean 0.0033 [0.0010,0.0064] over the best static policy at zero cost, with 13/264 pairs and 4/90 family--capacity groups clearing 0.02. At full refill the mean gain is 0.0013 [0.0001,0.0032], with 5/264 pairs and only the matvec 10% group clearing 0.02. These achievable schedules expose pair-level headroom that the independent-replay full-refill maximum of 0.0021 obscures---the largest controller6 pair gain at full refill is 0.0415---but the mean gain remains small and concentrated. At W=50,000 and zero cost, stationary Zipf controls leave family-macro gains of 0.0023 and 0.0022, while shuffle-inclusive corrections leave 0.0012 and 0.0011, showing sensitivity to null construction. At W=5k, stationary controls had no observations above the per-pair 0.02 threshold, while 18/264 real pairs did; the larger shuffle gains are reported separately because they preserve 50k-block structure. Belady's MIN remains substantially better than the best static policy, with a 0.0868 miss-ratio gap across the primary pairs."

**Citation concern**: References the 69.4%/18.8% decomposition that was originally part of the headroom display in the old phase6 figure panel (c). The regenerated figure shows switching headroom only; the decomposition percentages are analysis results, not figure display elements. Agent A should verify whether the conclusion text needs qualification regarding the figure display.

---

## Additional notes for Agent A

- The table in phase6_results.tex (Table~\ref{tab:phase6-drift-headroom}) has been updated: low 0.0006 [0.0004, 0.0009]; high 0.0028 [0.0010, 0.0056]. The caption now states "Selection headroom is uncorrected and reported separately."
- The figure caption in phase6_results.tex has been updated: Panel (c) shows "switching headroom only: low 0.0006 [0.0004, 0.0009]; high 0.0028 [0.0010, 0.0056]. Selection headroom is uncorrected and reported separately in Section~\ref{sec:stats}."
- The JSON source for the plotted CI values: low = 0.0006 [0.0004, 0.0009], high = 0.0028 [0.0010, 0.0056], from the family-cluster bootstrap with 3000 resamples, seed 20261201, 30 families.
- Sentences in *main_acmart.tex* that reference the old "zero-cost headroom components" display format (selection/total bars) should be reviewed by Agent A for qualification or annotation. The analysis results (69.4%/11.8%/18.8% decomposition) are still valid as statistical decompositions, but their relationship to the regenerated figure should be clarified.

---

When Agent A has reviewed these sentences, the handoff is complete. Do not modify main_acmart.tex until Agent A confirms the needed changes.
