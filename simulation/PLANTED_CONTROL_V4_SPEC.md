# Planted control v4 (randomly drawn traces, exact ground truth): specification

Status: **written and pushed (branch `dev`) before any v4 trace was generated**, 2026-12-13. v1-v3 stay reported as they are.

## Why
In v3 the overstatement traces were designed by hand, and P2 could not fail on them, because the executed replay
schedule is one of the schedules the exact optimum covers. v4 draws trace parameters at random and asks questions that
P2 and P6 can fail: do they find headroom that really exists?

## Disclosure: pilots
Round 1 (seed 20261298, 8 windows) was stopped after 7 traces because the exact search was too slow. Round 2 (seed
20261297, 6 windows, 40 traces; `results/planted_control_v4/pilot.csv`) showed real headroom on 5 of 40 traces. P6 found
it on 5 of 5; the one trace on which replay also reported headroom was not confirmed by P2. The generator and the
rules were not changed after round 2; only the number of traces was raised from 240 to 800, so that enough traces
have real headroom. Pilot seeds are not reused. We therefore expect RV1 and RV2 to be met and RV3 may well fail.

## Generator (`reproduction/planted_v4/planted_control_v4.py`)
800 traces, seeds `default_rng([20261215, i])`. Each trace: C uniform in {1000, 2000, 4000, 6000}; 2 or 3 persistent
phase types in rotation, each uniform in {hot set, cyclic loop, Zipf 0.8}, set size U(0.3, 1.6) x C, and with probability
1/2 a share U(0.05, 0.4) of one-time pages; phase length 1, 2 or 3 windows. 6 windows of 50,000 references after a
warm-up of 33,333. Pool modern5, `--s3fifo lcs`, access counts from 0, beta = 0, delta = 0.02.

## Ground truth
g* = exact best gain over all 5^6 window-boundary schedules under HAP's migration (`--mode exhaustive`); every optimal
schedule is re-executed and must reproduce its miss count. g* is specific to this migration mechanism.

## Criteria (95% bootstrap over traces, 10,000 resamples)
"Real headroom" means g* >= 0.02. A criterion with fewer than 10 traces in its denominator is "not evaluable".
- **RV1 (HAP's verdict is sensitive).** P6 >= 0.02 on at least 90% of traces with real headroom.
- **RV2 (HAP is more accurate than replay).** Accuracy of "gain >= 0.02" for P6 minus that for P1, against g*: the lower
  95% bound lies above 0.
- **RV3 (does P2 alone suffice?).** Among traces where replay reports >= 0.02 and headroom is real, live execution of
  the replay schedule keeps >= 0.02 on at least 80%. If not met, P2 alone must not be used to deny headroom and P6 is
  needed; this is reported either way.
- **By construction, not tested:** P2 <= g* and P6 <= g*, so neither can report headroom that does not exist.
- **Descriptive:** replay's false and missed headroom, |P1 - g*| >= 0.02, traces where P6 = g*, largest P6 shortfall.
The rates describe this generator, not real workloads.
