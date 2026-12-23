# F1 frozen rerun: results (modern5, held-out corpus, 53 traces / 159 pairs)

Analysis: `reproduction/frozen/analyze_frozen.py` (original estimators and seeds; B = 10,000,
trace-cluster bootstrap). Full numbers: `results/frozen/holdout/summary.json`,
`results/frozen/{c1,c1_broaden}/summary.json`, `results/frozen/c3/summary_modern5.json`.
Independent corpora not run (traces missing; see DEVIATIONS.md).

Reproducibility: all 318 modern5 state-aware rows equal the earlier lcs_primary run exactly (max diff 0).

| Test | Result (δ = 0.02) | Outcome |
|---|---|---|
| HC1 live − replay | mean +0.0073 [0.0050, 0.0100]; live worse in 130/159, better 18, tied 11; \|diff\| ≥ δ in 21/159 | supported |
| HC2 state-aware gain over best static | mean +0.0029 [0.0011, 0.0057] < δ; 2/159 pairs ≥ δ | supported |
| HC3 17 controllers vs static S3-FIFO | 17/17 non-superior and equivalent; 0 better, 12 worse; mean Δ 0.0032–0.0110 | supported |
| HC4 decomposition | global best S3-FIFO; shares T 56.9%, P 13.7%, S 29.4%; T − S +0.0026 [0.0003, 0.0050] | supported |
| HC5 P3 Zipf control | 0/159 pairs ≥ δ; max gain 0.0008 | supported |
| β = 1 | live − replay +0.00003 [0, 0.0001]; HC2 +0.0011 [0, 0.0034] | — |

Margin sensitivity (pairs out of 159; HC3 out of 17):

| δ | \|live − replay\| ≥ δ | replay gain ≥ δ | beam gain ≥ δ | HC2 | HC3 non-sup. | HC5 |
|---|---|---|---|---|---|---|
| 0.02 | 21 | 2 | 2 | supported | 17 | 0 pairs, supported |
| 0.01 | 39 | 12 | 8 | supported | 17 | 0 pairs, supported |
| 0.005 | 64 | 27 | 19 | not supported (CI high 0.0057) | 17 | 0 pairs, supported |

Per-source mean live − replay: cloudphysics 0.0201 (max 0.076), msr 0.0081, alibabaBlock 0.0069,
tencentBlock 0.0061, metaStorage 0.0060, metaCDN 0.0037, tencentPhoto 0.0030, twitter 0.0013, wiki 0.0008.

Follow-ups:
- C1 WAKMan (reimplementation), W = 50,000: beats LRU by 0.0047 [0.0018, 0.0092]; worse than static
  S3-FIFO by 0.0160 [0.0089, 0.0233]; worse than per-pair best static in 125/159 pairs.
- C1 broadening: 5 configurations × 159 pairs, see c1_broaden/summary.json.
- C3 ghost transfer (modern5): live − replay +0.0073 lossy, +0.0073 native ghost; native ghosts
  recover 0.4% of the gap [0.19%, 0.65%].

Note for the paper: the old headline "24/159 pairs ≥ δ" was modern6; on modern5 it is 21/159.
