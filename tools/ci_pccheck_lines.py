"""Which PC-check lines (Full) run where on GitHub (task 0063; task 0583a).

Since task 0583a the planner (tools/ci_layout.py) cuts the PC check (Full, Heavy) and the test tour into pieces of
lines by their recorded seconds, on Linux and on Windows; its cover check (in the precheck) fails when a line is in no
piece or in two. This file keeps what the planner reads:

- WINDOWS_SKIPS: Full lines the Windows parts p1 … leave out (long renders of the app's own code, the same code as on
  Linux, where they run);
- ``full_ids`` / ``tour_ids``: the ids, read from the source without importing it (no Blender needed).

    python tools/ci_pccheck_lines.py windows     # comma-separated line ids Windows runs (all Full lines minus WINDOWS_SKIPS)
    python tools/ci_pccheck_lines.py             # counts, and a PROBLEM line for a name here that is no line any more

The halves of tasks 0063 / 0108 (``linux1`` / ``linux2``, ``tour1`` / ``tour2``) are gone since task 0583a.
"""

from __future__ import annotations

import ast
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHECKS = os.path.join(ROOT, "fresing_render", "pccheck", "checks.py")
TOUR = os.path.join(ROOT, "fresing_render", "blender", "tour.py")

# Not run on Windows (they run on Linux): long renders of the app's own code. The Windows-specific parts stay: install,
# start, import, a CPU render, the queue's background Blender (queue.frame_shown), the update check, the launch from the
# Tools-folder shortcut and the report.
WINDOWS_SKIPS = ("video.labels", "queue.time_test", "queue.video", "scene.turntable", "tour.make_1",
                 "tour.make_2", "tour.make_3", "tour.make_4", "tour.make_5", "tour.make_6", "looks.materials",
                 "milling.coolant", "milling.toolpath", "motion.fade")     # task 0108: 51 + 33 s of pure app code on the Windows runner


def full_ids(path: str = CHECKS) -> list[str]:
    """Ids of the lines that are in mode Full (`F`), in file order."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    names = {"Q": "quick", "F": "full", "OWN": "own", "H": "heavy"}
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            if not (isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "line" and dec.args
                    and isinstance(dec.args[0], ast.Constant)):
                continue
            modes = ["full"]                          # the default of @line
            node_modes = dec.args[3] if len(dec.args) > 3 else next((k.value for k in dec.keywords if k.arg == "modes"), None)
            if node_modes is not None:
                modes = [names.get(getattr(e, "id", ""), "") for e in getattr(node_modes, "elts", [])]
            if "full" in modes:
                out.append((dec.lineno, dec.args[0].value))
    return [i for _n, i in sorted(out)]


def tour_ids(path: str = TOUR) -> list[str]:
    """The test tour's lines (task 0059): 'tour.build' (Make test tour project) and 'tour.<stop id>' for every
    ``stop(...)`` of ``blender/tour.py``, in order (read without importing it)."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    stops = [n.value.args[0].value for n in tree.body
             if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "stop"
             and n.value.args and isinstance(n.value.args[0], ast.Constant)]
    return ["tour.build"] + [f"tour.{i}" for i in stops]


def ids_for(job: str, full: list[str] | None = None) -> list[str]:
    full = full_ids() if full is None else full
    if job == "windows":
        return [i for i in full if i not in WINDOWS_SKIPS]
    raise SystemExit(f"unknown job {job!r} (windows; the Linux and tour halves are gone since task 0583a)")


def problems(full: list[str] | None = None) -> list[str]:
    full = full_ids() if full is None else full
    gone = [i for i in WINDOWS_SKIPS if i not in full]
    return [f"WINDOWS_SKIPS in tools/ci_pccheck_lines.py names {', '.join(gone)}, which is no PC-check line (Full) any "
            "more"] if gone else []


def main(argv: list[str]) -> int:
    full = full_ids()
    if argv[:1] == ["count"] and len(argv) == 2:
        print(len(ids_for(argv[1], full)))
    elif len(argv) == 1:
        print(",".join(ids_for(argv[0], full)))
    else:
        print(f"Full: {len(full)} lines, Windows: {len(ids_for('windows', full))}, tour: {len(tour_ids())} lines")
        print("skipped on Windows:", ", ".join(WINDOWS_SKIPS))
        for p in problems(full):
            print("PROBLEM:", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
