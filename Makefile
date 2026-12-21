PY := .venv/bin/python

.PHONY: setup redis-build kernel-build test r1 r1-probe r1-eviction r2 r3 k1 k2 k3 r5 r6 r7 r8 paper all

setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt

redis-build:
	experiments/redis/build.sh stock
	experiments/redis/build.sh patched experiments/redis/patches/r2-translation.diff
	experiments/redis/build.sh patched2 experiments/redis/patches/r4-translation-v2.diff
	experiments/redis/build.sh patched3 experiments/redis/patches/r5-redis-translation-v3.diff
	experiments/redis/build.sh patched4 experiments/redis/patches/r8-redis-translation-v4.diff
	experiments/redis/build.sh valkey-stock
	experiments/redis/build.sh valkey-patched experiments/redis/patches/r5-valkey-translation.diff

kernel-build:
	experiments/kernel/build/build_kernel.sh
	experiments/kernel/build/build_kernel.sh swap
	experiments/kernel/build/build_kernel.sh swap-mglrufix

test:
	$(PY) -m pytest -q tests

r1-probe:
	$(PY) -m experiments.redis.r1_probe

r1-eviction:
	$(PY) -m experiments.redis.r1_eviction

r1: r1-probe r1-eviction

r2:
	$(PY) -m experiments.redis.r2_translation

r3:
	$(PY) -m experiments.redis.r3_phases

k1:
	experiments/kernel/k1_acceptance.sh

k2:
	$(PY) -m experiments.kernel.k2_toggle_cost

k3:
	$(PY) -m experiments.kernel.k3_static_vs_switched

# docs/PLAN_R5.md; the paper's runs went through experiments/guarded_run.py, one at a time.
r5:
	$(PY) -m experiments.redis.r2_translation --part A --config experiments/redis/configs/r5a.yaml
	$(PY) -m experiments.redis.r2_translation --part A --config experiments/redis/configs/r5b.yaml
	$(PY) -m experiments.redis.r5cd --config experiments/redis/configs/r5c.yaml
	$(PY) -m experiments.redis.workloads.realtraces
	$(PY) -m experiments.redis.r5cd --config experiments/redis/configs/r5d.yaml
	$(PY) -m experiments.kernel.r5_kernel accept
	$(PY) -m experiments.kernel.r5_kernel kills
	$(PY) -m experiments.kernel.r5_kernel phases
	$(PY) -m experiments.kernel.r5_kernel latency

# docs/PLAN_R6.md. R6e runs on GitHub: .github/workflows/second-machine.yml
r6:
	$(PY) -m experiments.redis.workloads.newtraces
	$(PY) -m experiments.redis.r6 traces
	$(PY) -m experiments.redis.r6 synthetic
	$(PY) -m experiments.redis.r6 app
	$(PY) -m experiments.kernel.k2_toggle_cost --kernel swap-mglrufix
	$(PY) -m experiments.kernel.k3_static_vs_switched --kernel swap-mglrufix

# docs/PLAN_R7.md. R7b runs on GitHub: .github/workflows/other-machines.yml
r7:
	$(PY) -m experiments.redis.workloads.moretraces
	$(PY) -m experiments.redis.r6 replication

# docs/PLAN_R8.md. Design runs: configs/r8_design.yaml
r8:
	$(PY) -m experiments.redis.workloads.r8traces
	$(PY) -m experiments.redis.r2_translation --part A --config experiments/redis/configs/r8b.yaml
	$(PY) -m experiments.redis.r6 fresh

paper:
	submission/build.sh

all: r1 r2 r3 k1 k2 k3 r5 r6 r7 r8
