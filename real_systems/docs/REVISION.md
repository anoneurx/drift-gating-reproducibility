# Revision of 19 and 20 December 2026

What was criticised in the first version of the manuscript, and what was done about it.

## Framing

| Concern | Change |
|---|---|
| Reads as a method paper | Reframed as a measurement study with a patch: new title, abstract, introduction, contributions. |
| "All experiments were specified before they were run" is not true for R4 | Removed. Section 5 and Table 2 give the status of each experiment: planned, exploratory, or tagged in public before the run. Deviations are in the plan files. |
| No external time stamp for the plan | R5 plans tagged before the runs (`plan-r5a`, `plan-r5cd`, `plan-r5ef`, `plan-r5g`) and cited. The paper says that R1 to R4 have none. |
| "Oracle" is misleading | Now "per-window best-static schedule", with the statement that it ignores inherited state and is no upper bound. |
| Pooled controller loss mixes two effects | Split into starting-policy effect and switching effect (Section 9.1, Tables 8 and 10). |
| Redis already documents the behaviour | Said in the introduction and in Section 3. The contribution is the measurement and the fix. |
| Cost of the 3-bit type field | Threats section, including that Valkey uses all eight values. |
| Fit to the journal | Introduction places the topic at the system-software level; new Section 10 gives design rules. |

## Experiments

| Concern | Change |
|---|---|
| Traces with 83% to 100% misses say little | R5d: 14 public production traces, chosen by a rule before any replay, two cache sizes. The old replays are no longer used for conclusions (Section 9.3). |
| Controllers never switched on the traces | R5d: window controller from both starting policies, probe controller that always switches, shadow controller. Switch counts in Table 9. |
| Kernel workload without anonymous memory or swap | R5e, with zram swap and a phase designed for MGLRU. That phase turned out to favour classic LRU; reported as found. |
| Toggle timed only in an idle guest | R5f: request latency during the toggle under load. |
| One server only | R5b: the same experiment on Valkey 9.2.2. |
| One small cache | R5c: eight times the memory. |
| Five seeds | 20 seeds in R5a, R5b, R5f and R5g; 10 in R5c and R5e; 14 traces with 5 seeds in R5d. |
| Frequency-keeping LFU to LRU map had a flaw | Redone on the logarithmic scale (R5a). It matches doing nothing. |
| (found during the revision) workload killed during a toggle | Known kernel race. Reported, measured on both kernels (R5g); R5e and R5f run with the upstream fix. |

## Statistics

| Concern | Change |
|---|---|
| Windows treated as independent | The run is the unit; each run is reduced to one number. |
| Seeds of one workload pooled as independent | Whole traces or workloads are the unit of pooled intervals; mixed model as a check. |
| Percentile bootstrap with five seeds | t intervals for R5; the paper says that the older intervals can be too narrow. |
| Many comparisons | Holm's correction within the families named in the plan. |
| Pooled numbers alone | Table 9 lists every trace and size next to the pooled Table 10. |

## Related work, reproducibility

- New related-work section and Table 1. Every reference was looked up.
- `submission/regenerate.sh` makes every table and figure from the raw results.
- `docs/CHECKSUMS.md`, `docs/CLAIMS.md`.

## Numbers in the text that did not match the data and were corrected

- MGLRU toggle in an idle guest: "11 to 12 ms per GiB" is now "10 to 12" (the two directions differ).
- Controllers on the old trace replays: the intervals resampled (workload, seed) pairs; now whole workloads.

## Second round, 20 December 2026 (R6)

| Concern | Change |
|---|---|
| No controller beat the better static policy | Cause examined: switching had little to gain (Section 9.5). New controller, tested on 25 unseen traces with a public plan (Section 9.6). It came closest on average, but the planned tests do not confirm an advantage. Reported as found. |
| One machine | R6e repeats the Redis switch on an Intel machine: same result. |
| Old trace replays missed their rate | R6c repeats all 20 with a client that keeps the rate. |
| K2 and K3 only on the unmodified kernel | R6d repeats both on the fixed kernel. |

## Third round, 21 December 2026 (R7)

| Concern | Change |
|---|---|
| 25 traces too few to settle the controller question | R7a: the unchanged ledger controller on 90 further traces from three sources, with a public plan. Both planned tests pass: it misses 0.60 points less than always LFU and 1.27 less than always LRU. It is still 0.27 points behind the per-cell better static policy, so the margin is missed. Reported beside R6a, not pooled. |
| Only x86 machines | R7b repeats the switch on two ARM cloud machines (Redis, Valkey) and with Valkey on an Intel machine: same sign and size. |

## Fourth round, 21 December 2026 (R8)

| Concern | Change |
|---|---|
| Two parameters set without a search: the controller's switching price and the translated counter limit | R8 chose each on data already used (simulation for the price, three seeds for the limit), fixed them in a public plan, and tested each once on new data. |
| The controller was not within the margin of the per-cell best | R8a, 50 further Tencent and Alibaba traces: with price 0.05 all three planned tests pass (0.08 points better than price 0.10, 1.07 than always LFU, 0.63 than always LRU), and it is 0.13 points behind the better static policy, upper end 0.20, inside the margin of 0.25. Reported beside R6a and R7a, not pooled. |
| Translation left a third of the penalty | R8b, ten new seeds: counter limit 15 removes 81% of the LRU to LFU penalty against 63% with limit 5 (0.46 points, p < 0.001). The limit is a setting of the patch; the rest of the paper uses 5. |
