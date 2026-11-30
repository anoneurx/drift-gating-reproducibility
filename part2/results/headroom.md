# Part-2 real-corpus results (§ auto-generated)

Pairs: **190** across **38** traces / **17** application families.

## Mean miss ratio

| method | mean MR |
|---|---:|
| global_best_static | 0.5683 |
| global_best_static_name | LIRS |
| per_trace_best | 0.5296 |
| per_pair_best | 0.5233 |
| oracle_c0 | 0.5175 |
| oracle_cC | 0.5230 |
| s3fifo | 0.6138 |
| best_static_per_pair | 0.5233 |

## Headroom decomposition (global best -> oracle c=0)

- Gap: **0.0508**
- per-trace selection: 0.0387 (76.2%)
- per-pair selection: 0.0063 (12.4%)
- within-trace switching: 0.0058 (11.4%)

## Attainable gain vs best static

- c=0: mean +0.0058, median +0.0004, max +0.0581, frac>=0.02 **12.1%**
- c=C: mean +0.0002, frac>=0.02 **0.0%**

## Controllers vs best static (`LIRS`)

delta = controller - best static; negative is better.

| controller | mean delta | 95% CI | p_Holm | MUG | switches | evals/1k |
|---|---:|---|---:|---|---:|---:|
| CUSUM-low | +0.0107 | [-0.0133, +0.0391] | 1.000 | False | 0.69 | 0.01 |
| V2-gradual-cost | +0.0111 | [-0.0126, +0.0401] | 1.000 | False | 0.61 | 0.01 |
| CUSUM-med | +0.0117 | [-0.0127, +0.0393] | 1.000 | False | 0.78 | 0.01 |
| Periodic-med | +0.0118 | [-0.0122, +0.0396] | 1.000 | False | 1.13 | 0.02 |
| V2-gradual | +0.0119 | [-0.0127, +0.0405] | 1.000 | False | 0.85 | 0.01 |
| PH-low | +0.0136 | [-0.0101, +0.0405] | 1.000 | False | 0.57 | 0.00 |
| ADWIN-low | +0.0137 | [-0.0096, +0.0412] | 1.000 | False | 0.54 | 0.00 |
| PH-med | +0.0137 | [-0.0102, +0.0413] | 1.000 | False | 0.53 | 0.00 |
| CUSUM-high | +0.0138 | [-0.0112, +0.0415] | 1.000 | False | 0.90 | 0.01 |
| ADWIN-med | +0.0141 | [-0.0094, +0.0416] | 1.000 | False | 0.54 | 0.00 |
| Periodic-low | +0.0148 | [-0.0104, +0.0429] | 1.000 | False | 1.18 | 0.01 |
| Random-med | +0.0151 | [-0.0095, +0.0420] | 1.000 | False | 1.12 | 0.02 |
| ADWIN-high | +0.0152 | [-0.0094, +0.0430] | 1.000 | False | 0.53 | 0.00 |
| OracleTrig | +0.0160 | [-0.0086, +0.0431] | 1.000 | False | 1.10 | 0.01 |
| ContShadow | +0.0160 | [-0.0095, +0.0424] | 1.000 | False | 2.61 | 0.06 |
| Random-low | +0.0161 | [-0.0086, +0.0423] | 1.000 | False | 0.99 | 0.02 |
| PH-high | +0.0163 | [-0.0076, +0.0430] | 1.000 | False | 0.56 | 0.00 |
| Random-high | +0.0175 | [-0.0091, +0.0439] | 1.000 | False | 1.39 | 0.02 |
| Periodic-high | +0.0182 | [-0.0081, +0.0445] | 1.000 | False | 1.27 | 0.02 |
| V2-gradual-cost-persist | +0.0431 | [+0.0184, +0.0724] | 0.225 | False | 0.26 | 0.01 |
| S3-FIFO | +0.0455 | [+0.0194, +0.0768] | 0.203 | False | 0.00 | 0.00 |

## Controller vs Linux-MGLRU-style static baseline

delta = controller - MGLRU-style; negative is better.
MGLRU-style mean miss ratio = 0.6163 (best static LIRS = LIRS).

| controller | mean delta | 95% CI | p_Holm | MUG | switches | evals/1k |
|---|---:|---|---:|---|---:|---:|---:|
| CUSUM-low | -0.0373 | [-0.0681, -0.0143] | 0.078 | False | 0.69 | 0.01 |
| V2-gradual-cost | -0.0369 | [-0.0676, -0.0132] | 0.145 | False | 0.61 | 0.01 |
| CUSUM-med | -0.0363 | [-0.0675, -0.0123] | 0.164 | False | 0.78 | 0.01 |
| Periodic-med | -0.0362 | [-0.0676, -0.0126] | 0.121 | False | 1.13 | 0.02 |
| V2-gradual | -0.0361 | [-0.0678, -0.0120] | 0.145 | False | 0.85 | 0.01 |
| PH-low | -0.0344 | [-0.0653, -0.0108] | 0.279 | False | 0.57 | 0.00 |
| ADWIN-low | -0.0343 | [-0.0653, -0.0103] | 0.279 | False | 0.54 | 0.00 |
| PH-med | -0.0343 | [-0.0661, -0.0110] | 0.279 | False | 0.53 | 0.00 |
| CUSUM-high | -0.0342 | [-0.0673, -0.0091] | 0.240 | False | 0.90 | 0.01 |
| ADWIN-med | -0.0339 | [-0.0653, -0.0103] | 0.279 | False | 0.54 | 0.00 |
| Periodic-low | -0.0332 | [-0.0656, -0.0082] | 0.279 | False | 1.18 | 0.01 |
| Random-med | -0.0329 | [-0.0656, -0.0075] | 0.279 | False | 1.12 | 0.02 |
| ADWIN-high | -0.0328 | [-0.0659, -0.0077] | 0.279 | False | 0.53 | 0.00 |
| OracleTrig | -0.0320 | [-0.0639, -0.0065] | 0.279 | False | 1.10 | 0.01 |
| ContShadow | -0.0319 | [-0.0662, -0.0051] | 0.279 | False | 2.61 | 0.06 |
| Random-low | -0.0319 | [-0.0651, -0.0068] | 0.279 | False | 0.99 | 0.02 |
| PH-high | -0.0317 | [-0.0632, -0.0080] | 0.279 | False | 0.56 | 0.00 |
| Random-high | -0.0305 | [-0.0668, -0.0025] | 0.279 | False | 1.39 | 0.02 |
| Periodic-high | -0.0297 | [-0.0650, -0.0022] | 0.279 | False | 1.27 | 0.02 |
| V2-gradual-cost-persist | -0.0049 | [-0.0113, +0.0020] | 0.544 | False | 0.26 | 0.01 |
| S3-FIFO | -0.0025 | [-0.0129, +0.0082] | 0.875 | False | 0.00 | 0.00 |

## Trigger necessity (matched shadow-eval budget)

| trigger | n | mean budget | drift delta vs S3-FIFO | matched periodic/random | drift better |
|---|---:|---:|---:|---:|---:|
| CUSUM | 570 | 0.01 | -0.0334 | -0.0294 | 23% |
| PH | 570 | 0.00 | -0.0309 | -0.0292 | 16% |

## Controller-component ablation (delta vs FullShadow)

| configuration | mean delta | 95% CI | p_Holm | MUG | mean MR | ns/ref | switches |
|---|---:|---|---:|---|---:|---:|---:|
| PersistentShadow | -0.0265 | [-0.0511, -0.0072] | 0.109 | False | 0.5509 | 3449.3 | 2.77 |
| PersistentShadow-CostAware | -0.0211 | [-0.0412, -0.0052] | 0.220 | False | 0.5563 | 3348.1 | 0.88 |
| FullShadow-CostAware | +0.0022 | [+0.0001, +0.0050] | 0.023 | False | 0.5796 | 835.6 | 0.58 |

Paired component deltas (mean over all trace-capacity pairs):

| component | a - b | ΔMR | Δns/ref | Δswitches | frac improves MR |
|---|---|---:|---:|---:|---:|
| cost_awareness | FullShadow-CostAware - FullShadow | +0.00217 | -8.6 | -0.79 | 6.8% |
| persistent_shadow | PersistentShadow - FullShadow | -0.02647 | +2605.2 | +1.40 | 40.5% |
| both | PersistentShadow-CostAware - FullShadow | -0.02107 | +2504.0 | -0.49 | 22.6% |
| cost_on_persistent | PersistentShadow-CostAware - PersistentShadow | +0.00540 | -101.2 | -1.89 | 12.1% |

## Detection of sustained regime changes (whole-app test split)

| detector | precision | recall | delay (median windows) | FAR / 1k windows |
|---|---:|---:|---:|---:|
| CUSUM | 0.046 | 0.146 | 0.000 | 11.224 |
| PageHinkley | 0.030 | 0.083 | 0.000 | 10.071 |
| TwoWindow | 0.007 | 0.021 | 2.000 | 10.916 |
| Periodic50 | 0.034 | 0.167 | 1.000 | 17.297 |
| Random5pct | 0.007 | 0.125 | 1.000 | 64.883 |
| OracleBoundary | 1.000 | 1.000 | 0.000 | 0.000 |

*CUSUM threshold h=40 calibrated on train families; test pairs=None.*

## Reversal metric (oracle schedule, K=2)

- switches: 5890
- reversal rate (A->B->A): **0.152**
- harmful switches vs best static: 0.000 (0 by construction)
- harmful switches vs S3-FIFO: **0.000**
