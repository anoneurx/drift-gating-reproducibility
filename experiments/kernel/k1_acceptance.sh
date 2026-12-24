#!/usr/bin/env bash
# K1 acceptance check. Boots the guest under static classic LRU and static MGLRU and fails (exit 1)
# unless the workload cgroup shows refaults, pgscan and pgsteal in both. See k1_acceptance.py.
set -euo pipefail
cd "$(dirname "$0")/../.."
exec .venv/bin/python -m experiments.kernel.k1_acceptance "$@"
