PY := .venv/bin/python

.PHONY: setup redis-build kernel-build test r1 r1-probe r1-eviction r2 r3 k1 k2 k3 all

setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt

redis-build:
	experiments/redis/build.sh stock
	experiments/redis/build.sh patched experiments/redis/patches/r2-translation.diff

kernel-build:
	experiments/kernel/build/build_kernel.sh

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

all: r1 r2 r3 k1 k2 k3
