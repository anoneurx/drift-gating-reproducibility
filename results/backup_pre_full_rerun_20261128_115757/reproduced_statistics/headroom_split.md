# Headroom split (existing data, NOT new experiments)

Source: `results/raw/oracle_policy.csv`, `results/raw/oracle_summary.csv` (W=50,000, c_switch=0, 264 pairs, 1–10% WSS). Independent-replay oracle; no state-carrying/live-cache validation.

## Definitions
- **Global best static**: single fixed policy with lowest mean miss ratio over all 264 pairs (CAR, 0.515105).
- **Per-trace best static**: for each trace, pick one fixed policy with lowest mean miss ratio across that trace's capacity points; hold it fixed for all windows in that trace.
- **Per-pair best static**: for each (trace, capacity) pair, pick the fixed policy with lowest miss ratio.
- **Within-trace switching oracle (c=0)**: independent-replay Viterbi DP selecting among policies per window, no switch penalty.
- **Static**: the policy class is fixed for the entire trace/capacity evaluation. Internally adaptive policies (e.g., ARC, CAR, LeCaR, S3-FIFO) are still "static" here because no policy-class switch occurs.

## Results

| Level | Mean MR | Gain vs previous | Gain vs global |
|---|---:|---:|---:|
| Global best static (CAR) | 0.515105 | - | - |
| Per-trace best static | 0.508901 | 0.006203 | 0.006203 |
| Per-pair best static | 0.507848 | 0.001054 | 0.007257 |
| Oracle within-trace switching, c=0 | 0.506167 | 0.001681 | 0.008938 |
| S3-FIFO (reference static) | 0.516655 | - | -0.001550 |

## Interpretation
- Most available headroom above global best static comes from **choosing a better fixed policy per trace** (0.00620), not from within-trace switching (0.00168 over per-pair best).
- Within-trace switching gain over per-pair best static is small (0.00168) and is before any real switch cost/state-carrying penalty.
- **NOT VERIFIED — EVIDENCE REQUIRED**: state-carrying execution, Belady MIN, object-size/byte miss ratio, full production traces, and real-system impact.
