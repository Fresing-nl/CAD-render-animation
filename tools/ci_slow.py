"""1012: per-project and Heavy checks use only comparable measurements from green GitHub runs.

Tour builds report scaled CPU seconds through pytest's JUnit properties. Heavy uses the installed
Linux PC check's elapsed seconds, the same measurements as historical PCC_LINE_SECS records.
"""
import json
from pathlib import Path
from statistics import median

HISTORY = Path(__file__).with_suffix(".json")
COUNT = 5
MIN_SECONDS = 1.0  # Subsecond samples can vary by several multiples on shared runners.


def read():
    return json.loads(HISTORY.read_text(encoding="utf-8"))


def record(run_id, samples):
    """Called by ci_status --record after its green full-run checks. One vote per run, even on replay."""
    data = read()
    for key, seconds in samples.items():
        runs = data.setdefault(key, {})
        runs[str(run_id)] = seconds
        data[key] = dict(sorted(runs.items(), key=lambda item: int(item[0]))[-COUNT:])
    HISTORY.write_text(json.dumps(data, sort_keys=True, indent=1) + "\n", encoding="utf-8")


def compare(samples):
    """Summary lines and failures. Missing observations never become zero or a planner estimate."""
    data = read()
    notes, failures = [], []
    for key, seconds in samples.items():
        runs = data.get(key, {})
        if seconds < MIN_SECONDS or len(runs) != COUNT:
            continue
        middle = median(runs.values())
        if middle <= 0 or seconds < round(1.5 * middle, 9):
            continue
        message = f"{key} took {seconds:g} s ({seconds / middle:.2f}× the five-run GitHub median of {middle:g} s)"
        notes.append(message)
        if seconds > round(3 * middle, 9):
            failures.append(message)
    return notes, failures
