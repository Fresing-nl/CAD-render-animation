"""The checks a finished task fails most often, run here before the ``[full run]`` (task 1033a).

    ~/venv/bin/python <this file>             # all checks, four at a time; exit 0 = green, 1 = red (each with its cure)
    ~/venv/bin/python <this file> --only tour_split,fields

28 - 31 Dec 2026: 190 red branch runs, 73 of them with a list, a stored copy or a colour row that was not written again,
22 with a guide question no longer found. Every one of those tests runs on a chat machine without the real app. It
changes nothing: the cure is a command you run yourself and whose ``git diff`` you read.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile
import time

LIMIT_S = 400
PY = sys.executable
PT = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
SPLIT = "~/venv/bin/python tests/test_{}_split.py --write"
WORDS = ("a question lost its place: give your section the words people use (docs/SEARCH-WORDS.md), or make your own new "
         "text less general; never take a question out to get green")
# (key, command, cure), the slowest first
CHECKS = [
    ("guide", PT + ["tests/test_user_guide.py", "-k", "question or twenty or minisearch or picture"], WORDS),
    ("search", PT + ["tests/test_app_search.py"], WORDS),
    ("functions", PT + ["tests/test_functions.py"], "an entry, its guide anchor or its order= number: the message names it"),
    ("idprops", PT + ["tests/test_idprops.py"], "store arrays with idprops.store_array"),
    ("pccheck_split", PT + ["tests/test_pccheck_split.py"], SPLIT.format("pccheck")
     + "  (still 'readers agree' red: order= must be a whole number, the line's words plain text)"),
    ("tour_split", PT + ["tests/test_tour_split.py"], SPLIT.format("tour")),
    ("fields", PT + ["tests/test_compat_fields.py"], "python3 tools/compat_fields.py --record, then mark each new line in "
     "tests/data/compat/fields.json"),
    ("undo", PT + ["tests/test_undo_rule.py"], "the button changes the project: give it an undo step"),
    ("stops", PT + ["tests/test_tour.py", "-k", "every_stop_is_complete or recorded_seconds or take_every_set"],
     "the stop lacks a text, a check or its set's seconds: the message names it"),
    ("jobs", PT + ["tests/test_ci_tools.py", "-k", "full_plan"], "too many jobs for a run: record the times of a green full "
     "run of yours (ci_status.py --run <id> --record) before the last [full run]; red on main too = tell the lead"),
    ("colours", PT + ["tests/test_colour_inventory.py"], "a row for the named file in tools/colour_inventory.py PLACES"),
    ("windows", PT + ["tests/test_client_view_frozen.py", "tests/test_units_tooltips.py", "tests/test_guide_source.py"],
     "a new window or popup: add it to the frozen list in the test; a tooltip: no fixed unit"),
    ("functions_split", PT + ["tests/test_functions_split.py"], SPLIT.format("functions")),
    ("guide_builds", [PY, "tools/build_guide.py"], "a picture the guide names is not in docs/img (git add it?)"),
    ("precheck", [PY, "tools/ci_precheck.py"], "the message says what to change"),
]


def run(check, tmp):
    key, cmd, cure = check
    if "pytest" in cmd:
        cmd = cmd + ["--basetemp", os.path.join(tmp, key)]
    start = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=LIMIT_S)
        code, text = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        code, text = -1, f"FAILED {key}: not done after {LIMIT_S} s"
    return key, code, text, cure, time.time() - start


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    only = [x for x in a.parse_args().only.split(",") if x]
    unknown = set(only) - {c[0] for c in CHECKS}
    if unknown or not os.path.exists("tools/ci_precheck.py"):
        print(f"unknown: {sorted(unknown)}" if unknown else "Start it in the repository's root.")
        return 1
    todo = [c for c in CHECKS if not only or c[0] in only]
    red, start = 0, time.time()
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(4) as pool:
        for f in concurrent.futures.as_completed([pool.submit(run, c, tmp) for c in todo]):
            key, code, text, cure, secs = f.result()
            print(f"{'ok ' if code == 0 else 'RED'} {key} ({secs:.0f} s)", flush=True)
            if code:
                red += 1
                lines = [ln[:220] for ln in text.splitlines() if re.match(r"FAILED |ERROR |E  |::error", ln)]
                print("    " + "\n    ".join(lines[:8] or text.splitlines()[-5:]) + f"\n    -> {cure}", flush=True)
    print(f"{red} red of {len(todo)}, {time.time() - start:.0f} s")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
