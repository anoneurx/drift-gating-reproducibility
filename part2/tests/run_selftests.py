#!/usr/bin/env python3
"""Run every Part-2 analyser self-test and report a single pass/fail.

Usage: python3 part2/tests/run_selftests.py
Exit code is non-zero if any self-test fails.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
TESTS = ["split_holdout", "detection_metrics", "cluster_stats", "reversal_metrics"]


def main() -> int:
    failed = []
    for name in TESTS:
        script = SCRIPTS / f"{name}.py"
        res = subprocess.run([sys.executable, str(script), "--selftest"],
                             capture_output=True, text=True)
        ok = res.returncode == 0
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {name}")
        if not ok:
            failed.append(name)
            sys.stdout.write(res.stdout)
            sys.stderr.write(res.stderr)
    print("=" * 48)
    if failed:
        print(f"OVERALL: FAIL ({len(failed)}/{len(TESTS)}): {', '.join(failed)}")
        return 1
    print(f"OVERALL: PASS ({len(TESTS)}/{len(TESTS)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
