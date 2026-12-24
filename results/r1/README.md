# R1 results: state left behind at a policy switch (Redis 8.0.6, stock)

Written 2026-12-18 from the run directories below. All numbers come from those files.

- Step 1, source audit: `experiments/redis/r1_source_audit.md`
- Step 2, probe: `results/r1_probe/20261218T210038Z/` (`summary.csv`, `keys.jsonl`)
- Step 3, eviction effect: `results/r1_eviction/20261218T214137Z/` (`analysis.json`, `windows.jsonl`)

Build: official 8.0.6 tarball (SHA-256 `6d0a9913…bd4229`), unpatched (`experiments/redis/build/stock`).
Host: AMD Ryzen 5 3500U, 8 threads, Linux 7.1.5. Metadata in each run's `metadata.json`.
Conditions not in the plan: the guest kernel was built (at nice 19) during the first part of the
probe, and R2/K3 smoke tests ran briefly during the probe and eviction runs. The probe records
real access times, and every eviction window kept at least 95% of the target request rate
(checked per window), so neither should affect the numbers below.

## Step 1 (source)

`CONFIG SET maxmemory-policy` does not convert the per-object `lru` field (`config.c:3155`, no apply
function). Redis's own `OBJECT FREQ/IDLETIME` error text says LRU and LFU data "will take some time
to adjust" after a runtime switch, so the behaviour is known upstream. Any read or write of a key
rewrites its field in the current format (`db.c:177-183`), so stale values persist only on keys not
touched since the switch.

## Step 2 (probe)

3,000 keys per run (1,000 each of string, hash, list), true read counts uniform in 1..40, last
accesses spread over 240 s in an order independent of the counts. 5 seeds, both directions,
no evictions in any run (`evicted_keys` = 0).

| Reading | LRU→LFU (5 seeds) | LFU→LRU (5 seeds) |
|---|---|---|
| Before the switch (source policy's own metric), Spearman vs true idle | IDLETIME: 0.99999 in every seed | FREQ: −0.28 to −0.38 |
| Before, Spearman vs true count | IDLETIME: −0.03 to 0.03 | FREQ: 0.56 to 0.59 |
| After the switch, values reported | FREQ = 0 for all 15,000 key readings | IDLETIME 16,544,637 to 16,552,148 s (about 191 days) |
| After, Spearman vs true idle | undefined (constant output) | 0.946 to 0.954 |
| After, Spearman vs true count | undefined (constant output) | −0.09 to −0.16 |

What this shows, and how it compares with the audit's predictions:

- LRU→LFU: predicted FREQ 0 for every key because the "elapsed minutes" computed from a seconds
  clock was large (881 to 906 at the switch, above the counter maximum 255). Confirmed: all values
  0, for all three types. The stale state carries no information.
- LFU→LRU: predicted meaningless absolute idle times but ordering kept at minute resolution, with
  ties inside a minute broken by the counter. Confirmed: idle times around 1.65×10^7 s, rank
  correlation with true idle 0.95, and among keys whose last access fell in the same minute, a
  higher counter never had a larger reported idle time (0 violations in 3,238,140 pairs).
- The raw `lru` field (read with `DEBUG OBJECT`) was identical before and after the switch for all
  30,000 key readings, i.e. no conversion happens.
- Side result: a server that ran LFU all along reports FREQ with rank correlation only 0.56 to 0.59
  against true access counts (logarithmic counter, factor 10, plus 1-minute decay over the 4-minute
  schedule).

## Step 3 (eviction effect)

Stable hot set (20,000 of 200,000 keys get 80% of requests), 256 B values, `maxmemory` 16 MB
(about 41,000 keys), cache-aside, paced at 5,000 requests/s, 10 s windows, switch after 20 windows,
10 windows recorded after. 5 seeds per condition; references are the target policy run from the
start ("warm") and started empty at the switch point ("empty"). Eviction was active in every
condition after the switch. Excess = switched − warm, paired by seed, 95% bootstrap CI.

LRU→LFU (switched miss ratio vs static LFU):

| Window after switch | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Excess (points) | +4.63 | +4.21 | +8.94 | +4.77 | +1.76 | +0.63 | +0.21 | +0.20 | +0.11 | −0.00 |

- Mean excess over the 10 windows: +2.55 points (CI +2.47 to +2.64).
- Settles (stays inside the static run's min–max band) from window 7, i.e. 70 to 80 s after the
  switch.
- The peak in window 2 fits the source reading: stale hot keys start at counter 0 and need about
  five accesses (at about 0.2 accesses/s per hot key) to reach the counter of 5 that every newly
  inserted cold key gets, so for 20 to 30 s new cold keys outrank old hot keys.
- Against a target-policy cache started empty at the switch, the switched run is better
  (−1.74 points, CI −1.81 to −1.64): stale state hurts, but less than discarding the cache.

LFU→LRU (switched miss ratio vs static LRU):

- Window 0: −1.89 points (CI −1.93 to −1.83), window 1: −0.79; from window 2 within the band.
- Mean over 10 windows: −0.25 points (CI −0.27 to −0.22). The switched server starts with a cache
  filled under LFU, which had a lower steady-state miss ratio on this workload (0.177 vs 0.195 in
  the last window before the switch), and LRU inherits it. No penalty from the stale field was
  observed; that fits step 2, where the stale LRU reading kept recency order at minute resolution.

## Consequence for R2

The problem is confirmed in the LRU→LFU direction (information lost, measurable transient) and is
small in the LFU→LRU direction. R2 proceeds as planned.
