"""Result directories: results/<experiment>/<run-id>/ with metadata.json, config copy and data files."""
import csv
import datetime
import json
import shutil
from pathlib import Path

from . import metadata

RESULTS = metadata.REPO / "results"


def new_run_dir(experiment, label=None):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = stamp if not label else f"{stamp}-{label}"
    d = RESULTS / experiment / run_id
    d.mkdir(parents=True, exist_ok=False)
    return d


def save_config(run_dir, config_path):
    shutil.copy(config_path, Path(run_dir) / "config.yaml")


class JsonlWriter:
    """Append one JSON object per line; flushed after each record so partial runs are kept."""

    def __init__(self, path):
        self.f = open(path, "a", encoding="utf-8")

    def write(self, record):
        self.f.write(json.dumps(record, sort_keys=True) + "\n")
        self.f.flush()

    def close(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_csv(path, rows, fieldnames=None):
    rows = list(rows)
    if not rows:
        Path(path).write_text("")
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
