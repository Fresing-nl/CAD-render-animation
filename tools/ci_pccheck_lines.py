"""Which PC-check lines (Full) run where on GitHub (task 0063; task 0583a).

Since task 0583a the planner (tools/ci_layout.py) cuts the PC check (Full, Heavy) and the test tour into pieces of
lines by their recorded seconds, on Linux and on Windows; its cover check (in the precheck) fails when a line is in no
piece or in two. This file keeps what the planner reads:

- WINDOWS_SKIPS: Full lines the Windows parts p1 … leave out (long renders of the app's own code, the same code as on
  Linux, where they run);
- ``full_ids`` / ``tour_ids``: the ids, read from the source without importing it (no Blender needed);
- ``declared`` (task 0585a): every line id the code declares – Full, Heavy and the tour – in the working tree or at a
  git commit; the judge wants each of them in the report and the precheck refuses one that vanished from where the
  branch left ``main`` unless ``tools/pccheck_removed.txt`` names it. No count to raise any more.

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
# task 0585a: where @line(...) lines are declared (relative to ROOT); a folder takes every .py in it (task 0585d1 puts
# one file per area into pccheck/lines/)
LINE_SOURCES = ("fresing_render/pccheck/checks.py", "fresing_render/pccheck/heavy.py", "fresing_render/pccheck/lines/")
TOUR_DIR = "fresing_render/blender/"
REMOVED = os.path.join(ROOT, "tools", "pccheck_removed.txt")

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


def _git(*args: str) -> str | None:
    import subprocess
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else None


def _texts(rels: tuple[str, ...], ref: str | None = None) -> list[tuple[str, str]]:
    """[(path relative to ROOT, text)] of the files and folders (ending in '/') named, in the working tree or at a git
    commit; files that are not there are left out."""
    out = []
    for rel in rels:
        if rel.endswith("/"):
            if ref is None:
                d = os.path.join(ROOT, rel)
                names = sorted(f for f in os.listdir(d) if f.endswith(".py")) if os.path.isdir(d) else []
            else:
                names = sorted(os.path.basename(n) for n in (_git("ls-tree", "--name-only", f"{ref}:{rel}") or
                                                             "").split() if n.endswith(".py"))
            files = [rel + n for n in names if not n.startswith("_")]
        else:
            files = [rel]
        for f in files:
            if ref is None:
                path = os.path.join(ROOT, f)
                if os.path.isfile(path):
                    with open(path, encoding="utf-8") as fh:
                        out.append((f, fh.read()))
            else:
                text = _git("show", f"{ref}:{f}")
                if text is not None:
                    out.append((f, text))
    return out


def line_ids(texts, mode: str) -> list[str]:
    """Ids of the ``@line(...)`` lines in mode ``mode`` ("F" Full – the default of @line –, "H" Heavy, "Q" quick) in
    the given [(name, source text)], in file order."""
    out = []
    for _name, src in texts:
        found = []
        for node in ast.walk(ast.parse(src)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not (isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "line" and dec.args
                        and isinstance(dec.args[0], ast.Constant)):
                    continue
                modes = dec.args[3] if len(dec.args) > 3 else next((k.value for k in dec.keywords
                                                                     if k.arg == "modes"), None)
                names = {n.id for n in ast.walk(modes) if isinstance(n, ast.Name)} if modes is not None else {"F"}
                if mode in names:
                    found.append((dec.lineno, dec.args[0].value))
        out += [i for _n, i in sorted(found)]
    return out


def declared(ref: str | None = None) -> dict[str, list[str]]:
    """Task 0585a: {"full": ids, "heavy": ids, "tour": ids} the code declares – in the working tree, or at git commit
    ``ref`` (None when that commit cannot be read)."""
    texts = _texts(LINE_SOURCES, ref)
    if ref is not None and not texts:
        return {}
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from fresing_render.core import tour_files
    if ref is None:
        tour_srcs = tour_files.sources(TOUR)
    else:
        n = len(TOUR_DIR)
        tour_srcs = [(f[n:], t) for f, t in _texts((TOUR_DIR + tour_files.TOUR, TOUR_DIR + tour_files.SETS_DIR + "/"),
                                                    ref)]
    stops = [s["id"] for s in tour_files.read(tour_srcs)["stops"]] if tour_srcs else []
    return {"full": line_ids(texts, "F"), "heavy": line_ids(texts, "H"),
            "tour": (["tour.build"] + [f"tour.{i}" for i in stops]) if tour_srcs else []}


def removed(path: str = REMOVED) -> set[str]:
    """Line ids taken out on purpose (tools/pccheck_removed.txt: one id per line, '#' starts a comment)."""
    try:
        with open(path, encoding="utf-8") as fh:
            return {ln.split("#", 1)[0].strip() for ln in fh} - {""}
    except OSError:
        return set()


def dropped(before: dict[str, list[str]], now: dict[str, list[str]], gone_ok: set[str]) -> list[str]:
    """Line ids declared ``before`` that are no line now and are not in ``gone_ok`` (pccheck_removed.txt)."""
    have = {i for ids in now.values() for i in ids}
    return sorted({i for ids in before.values() for i in ids} - have - gone_ok)


def tour_ids(path: str = TOUR) -> list[str]:
    """The test tour's lines (task 0059): 'tour.build' (Make test tour project) and 'tour.<stop id>' for every
    ``stop(...)`` of ``blender/tour.py`` and its set files ``blender/tour_sets/`` (task 0585d3), in tour order (read
    without importing them)."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from fresing_render.core import tour_files
    return ["tour.build"] + [f"tour.{i}" for i, _s in tour_files.stops(path)]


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
