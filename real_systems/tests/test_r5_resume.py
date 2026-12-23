"""Resuming an interrupted R5c/R5d directory keeps finished runs only."""
import json

from experiments.redis.r5cd import LFU, LRU, load_finished, run_key


def rows(seed, n, switch_at=None):
    return [{"seed": seed, "direction": "d", "condition": "c", "window": i,
             "policy": LFU if switch_at is not None and i >= switch_at else LRU} for i in range(n)]


def sw(seed):
    return {"seed": seed, "direction": "d", "condition": "c", "window": 2}


def put(d, windows, switches, tail=""):
    (d / "windows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in windows) + tail)
    (d / "switches.jsonl").write_text("".join(json.dumps(r) + "\n" for r in switches))


def test_complete_runs_are_kept_and_files_untouched(tmp_path):
    put(tmp_path, rows(1, 4, 2) + rows(2, 4), [sw(1)])
    before = (tmp_path / "windows.jsonl").read_bytes()
    assert set(load_finished(tmp_path, lambda r: 4)) == {run_key(sw(1)), run_key(sw(2))}
    assert (tmp_path / "windows.jsonl").read_bytes() == before
    assert not list(tmp_path.glob("*.interrupted"))


def test_cut_run_missing_switch_and_damaged_line(tmp_path):
    # seed 1 complete, 2 without its switch record, 3 cut short with a damaged last line
    put(tmp_path, rows(1, 4, 2) + rows(2, 4, 2) + rows(3, 3), [sw(1)], tail='{"seed": 3, "win\0')
    assert set(load_finished(tmp_path, lambda r: 4)) == {run_key(sw(1))}
    assert len((tmp_path / "windows.jsonl").read_text().splitlines()) == 4
    assert len(list(tmp_path.glob("*.interrupted"))) == 2
