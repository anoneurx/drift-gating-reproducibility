# Plan R6: a better controller, unseen traces, a second machine, the fixed kernel

Written on 2026-12-20, after R5 was analysed and before any run below (tag `plan-r6`). The rules of
`docs/PLAN_R5.md` apply: raw files are never edited, every run and result is reported, deviations are
logged here before a rerun, a run with more than 5% of its windows below 95% of the target rate is
invalid and is repeated once.

## Why

In R5d no controller beat the better static policy on average. Two causes were found afterwards in the
R5d data:

1. Switching had little to gain. Taking, in every window, the better of the two static servers would have
   saved only 0.14 points on average over the 28 cells, and nothing in about half of them.
2. The shadow controller judged the policies with a bias: exact LRU against approximated LFU without
   Redis's eviction pool, and a nominal cache size larger than the real one. It also started in LRU.

Hence the question that a controller can answer usefully: an operator does not know in advance which
policy is better. Does a controller do better than fixing either policy for all workloads, and how far is
it from the policy that turns out to be better?

## The ledger controller (`experiments/redis/ledger.py`)

Two small caches without values, one per policy, follow one eighth of the keys and reproduce Redis's
eviction (`experiments/redis/ghost/ghost.c`). After every window the misses that the other policy would
have saved are added to an account that cannot fall below zero. The controller switches when the account
exceeds 10% of the number of cached keys and then starts again from zero. It starts in LFU. Translation is
lazy with the frequency-keeping map of R5a.

Design data: the 14 traces of R5d and the full-length versions of its four MSR traces, in simulation only.
Tried there: sampling 1/4, 1/8, 1/16; price 0.02, 0.05, 0.1, 0.2, 0.5, 1; start in LRU and LFU. In the
simulation the chosen version ended 0.10 points behind the better policy on the R5d traces (always LFU 0.37,
always LRU 2.23). These are design results, not evidence.

## R6a: unseen traces (main test)

- Candidates in order: Twitter clusters 17 to 54 (none was downloaded before for this project), the first 20 that
  pass the R5d rule; the ten MSR volumes not replayed in R5d, the first 5 with at least 2,000,000
  requests and at most 0.4 distinct keys per request among the first 3,000,000; CloudPhysics w01 to w20, the first 5 under the
  same rule. The rule looks at no cache result. Three of the MSR volumes were candidates in R5d (prn_1, proj_4) or
  named there (usr_2, web_2) but were never replayed.
- Cache for 10% and 30% of the distinct keys. The memory limit is now fitted by filling the server, so
  that the size is within 1% (R5d left out some memory of the server).
- 20,000 requests/s, windows of 20,000 requests, 3 seeds, five runs in parallel.
- Conditions: static LRU, static LFU, ledger from LFU (main), ledger from LRU, shadow controller of R4b from LRU and from LFU.
- Outcome: miss ratio over windows 5 to the end, mean over seeds, then over the two sizes of a trace. The
  trace is the unit. t intervals and t tests, Wilcoxon as a check.
- Four primary tests, Holm: ledger from LFU minus static LRU, static LFU, shadow from LRU, shadow from LFU.
- Non-inferiority to the static policy that turns out better for each cell: holds if the upper 95% bound
  of the mean difference is below 0.25 points. The better static policy is picked with hindsight, so no
  real operator has this choice.
- Secondary, without tests: ledger from LRU; Twitter and block traces apart; worst cell of every condition.

## R6b: synthetic workloads with new seeds

`popularity_shift` and `scan_bursts` as in R3, seeds 31 to 40. Ledger from LFU minus better static policy,
t test per workload, Holm over 2. Also static, ledger from LRU, window and shadow controllers from LRU.

## R6c: the application traces of R3 and R4b again

Many runs of these 20 traces failed the pacing rule. They are repeated with the batching client of R5, which keeps the
rate, 3 seeds, 10% of the distinct keys, with the controllers of R3 and R4b and the ledger controller. Descriptive. Their
miss ratios are 83% to 100% under both policies, so little can be learned about switching from them.

## R6d: K2 and K3 on the fixed kernel

Both blocks again, unchanged, on Linux 6.6.165 with the upstream fix, so that every kernel result exists on
one kernel. Compared descriptively with the old blocks.

## R6e: a second machine

The main conditions of R5a (Redis, one switch in each direction: static, unmodified, lazy) with seeds 1001 to
1008 on a GitHub-hosted Linux runner (`.github/workflows/second-machine.yml`), another processor and a virtual
machine shared with others. Same outcome and intervals as R5a. The pacing rule applies. The question is
whether the sign and rough size of the effects hold, not whether the numbers are equal.

## Deviations

- 2026-12-20, R6a, selection: only 18 Twitter, 2 MSR and 5 CloudPhysics traces pass the rule (planned: up to 20, 5 and
  5), because the other candidates repeat too few keys. The rule was not changed. 25 traces.
- 2026-12-20, R6a: a power cut stopped directory `20261220T101119Z` after 635 of 900 runs, between about 14:16 and
  15:27 local time (CET). Each finished run is one complete line; all 635 lines are intact and are kept. The other 265 runs, including those
  in progress, run in the same directory with the same memory limits (`--resume`). Logged before they started and before
  any difference between conditions was computed.
- 2026-12-20, R6c: 22 of the 360 runs (all seed 2, traces bzip2_s101, bzip2_s202, grep_s101, grep_s202 and gzip_s101, which
  ran next to each other in time) have more than 5% of their windows below 95% of the rate. They are invalid under the pacing rule and are repeated once,
  in their own directory with the same memory limits (`--repeat-slow`). The invalid runs stay in the repository.
  Logged before the repeat; R6 had already been analysed once with them, and its pooled result was known.
- 2026-12-20, R6d: while both blocks ran, unrelated programs on the same machine (web builds, type checks, a headless browser) used
  more than one processor in 16 of 28 (K2) and 15 of 31 (K3) load samples, see `results/r6/k2_fix.environment.jsonl` and
  `k3_fix.environment.jsonl`. Both blocks measure time, so both are repeated in full, whatever they show, once these programs use less than
  half a processor for five minutes. The first blocks stay in the repository and are reported as disturbed. Logged before the repeat, after the
  first blocks had been read. In R6b and R6c the same programs ran; these blocks measure miss ratios, and all runs used (after the
  repeat in R6c) pass the pacing rule.
- 2026-12-20, R6d, after the repeat: other programs still used more than one processor in 4 of 26 (K2) and 4 of 27 (K3) samples. Not
  repeated again; the paper states it.
