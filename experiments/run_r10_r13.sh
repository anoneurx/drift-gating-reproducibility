#!/usr/bin/env bash
# Runs R12, R10, then the kernel blocks one after the other (docs/PLAN_R10_R13.md). A failed block does not stop the next one.
cd "$(dirname "$0")/.." || exit 1
PY=.venv/bin/python; L=results/r11_r13_load; mkdir -p $L
g() { n=$1; shift; echo "== $n $(date -u +%FT%TZ)"; $PY -m experiments.guarded_run $L/$n.jsonl -- $PY -m "$@" || echo "FAILED $n"; }
echo "== r12 $(date -u +%FT%TZ)"; $PY simulation/reproduction/cw_confirm/run_cw.py || echo "FAILED r12"
g r10 experiments.redis.r10_trace_switch
g k2_fix_idle experiments.kernel.k2_toggle_cost --kernel swap-mglrufix --tag _idle
g k3_fix_idle experiments.kernel.k3_static_vs_switched --kernel swap-mglrufix --tag _idle
g k2_618 experiments.kernel.k2_toggle_cost --kernel swap-618
g k3_618 experiments.kernel.k3_static_vs_switched --kernel swap-618
g k2_618_small experiments.kernel.k2_toggle_cost --kernel swap-618 --tag _small --mem 512 --smp 1 --sizes 0.0625 0.125 0.25
g r5g_618 experiments.kernel.r5_kernel kills --kernel swap-618
g r5f_618 experiments.kernel.r5_kernel latency --kernel swap-618 --reps 10
echo "== end $(date -u +%FT%TZ)"
