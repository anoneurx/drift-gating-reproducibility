#!/usr/bin/env bash
# =============================================================================
# scripts/run_real_io_bench.sh
# Regenerate results/raw/real_io_bench.csv (OS page-cache pread microbenchmark).
#
# The benchmark runs three policies (static S3-FIFO, ContShadow, PersistentShadow)
# on two traces at 10% WSS.  It measures end-to-end syscall + page-cache-copy
# throughput, NOT NVMe latency or metadata-migration cost.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

BENCH="src/real_io_bench"
[[ -x "$BENCH" ]] || { echo "missing $BENCH; run 'make build'" >&2; exit 1; }

OUT="results/raw/real_io_bench.csv"
mkdir -p "$(dirname "$OUT")"
printf 'trace,controller,miss_ratio,kops_per_s,p50_us,p99_us\n' > "$OUT"

run() {
    local trace="$1" label="$2" C="$3" NP="$4"
    "$BENCH" "$trace" "$label" "$C" "$NP" >> "$OUT"
}

# sqlite_join_agg_s101: WSS=5,568 -> 10% WSS = 557
run "reproduction/app_traces/bins/sqlite_join_agg_s101.bin" "sqlite_join_agg_s101" 557 5568
# fiu_online test split: WSS=158,084 -> 10% WSS = 15,808
run "reproduction/public_split/fiu_online.cs.fiu.edu-110108-113008.oracleGeneral.test.bin" \
    "fiu_online_test" 15808 178325

echo "wrote $OUT"
cat "$OUT"
