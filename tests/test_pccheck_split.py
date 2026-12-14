"""Task 0585d1: the PC check's lines split into one file per area (``pccheck/lines/<area>.py``) is a pure move.

``tests/data/pccheck_dump_0585d1.json`` was written from ``main`` BEFORE the move (``python tests/test_pccheck_split.py
--write``): every line in its run order with every field (not ``order=``, which only says where it sits), a fingerprint
of its function's code (relative imports counted by name only), the names ``checks`` offers to the rest of the app, and what the readers that do not import
the PC check (CI planner, precheck's declared lines, the function list's check) read from the files. The moved code
must give it byte for byte. A later task that adds or changes a line writes the dump again (``--write``) - the test
then only guards that the readers agree with the PC check itself.
"""

import ast
import hashlib
import inspect
import json
import os
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.path.join(ROOT, "tests", "data", "pccheck_dump_0585d1.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)


def _fingerprint(fn) -> str:
    """The function's code (arguments, body) without its decorators - where it stands and its ``order=`` are not it."""
    node = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
    node.decorator_list = []
    for x in ast.walk(node):
        if isinstance(x, ast.ImportFrom):
            x.level = 0                     # a moved file is one package level deeper: ``..blender`` became ``...blender``
        if isinstance(x, ast.Name) and x.id == "CHECKS_FILE":
            x.id = "__file__"               # a moved line finds the package through checks.CHECKS_FILE
    return hashlib.sha256(ast.dump(node).encode()).hexdigest()[:16]


def dump() -> dict:
    from fresing_render.pccheck import checks
    import ci_layout
    import ci_pccheck_lines
    from fresing_render.core import functions
    lines = [{"id": ln.id, "title": ln.title, "since": ln.since, "modes": list(ln.modes), "requires": list(ln.requires),
              "what": ln.what, "expected": ln.expected, "shows": ln.shows, "not_shown": ln.not_shown,
              "limit": ln.limit, "fn": ln.fn.__name__, "code": _fingerprint(ln.fn)} for ln in checks.LINES]
    names = sorted(n for n in dir(checks) if not n.startswith("__") and not inspect.ismodule(getattr(checks, n)))
    readers = {
        "ci_layout.lines.F": ci_layout.lines("F"),
        "ci_layout.lines.H": ci_layout.lines("H"),
        "ci_layout.requires": ci_layout.requires(),
        "ci_pccheck_lines.declared": ci_pccheck_lines.declared(),
        "functions.read_repo.lines": functions.read_repo(ROOT)["lines"],
    }
    return {"lines": lines, "names": names, "readers": readers}


def _text(d: dict) -> str:
    return json.dumps(d, indent=1, sort_keys=False, ensure_ascii=False) + "\n"


def _no_stamps(x):
    """Task 0584c: the version words are written at merge time (tools/stamps.py --land), not part of a move."""
    if isinstance(x, dict):
        return {k: _no_stamps(v) for k, v in x.items() if k not in ("since", "changed", "added")}
    if isinstance(x, list):
        return [_no_stamps(v) for v in x]
    return x


def test_the_split_pc_check_is_the_same_as_before():
    want = json.load(open(DUMP, encoding="utf-8"))
    have = json.loads(_text(dump()))
    assert _no_stamps(have["lines"]) == _no_stamps(want["lines"])
    assert [n for n in want["names"] if n not in have["names"]] == []      # nothing the app imports from checks is gone
    for key in want["readers"]:
        assert have["readers"][key] == want["readers"][key], key


def test_the_readers_agree_with_the_pc_check():
    d = dump()
    ids = [x["id"] for x in d["lines"]]
    r = d["readers"]
    full = [x["id"] for x in d["lines"] if "full" in x["modes"]]
    heavy = [x["id"] for x in d["lines"] if "heavy" in x["modes"]]
    assert r["ci_layout.lines.F"] == [i for i in full if i in set(r["ci_layout.lines.F"])] == full
    assert r["ci_layout.lines.H"] == heavy
    assert r["functions.read_repo.lines"] == full
    assert r["ci_pccheck_lines.declared"]["full"] == full and r["ci_pccheck_lines.declared"]["heavy"] == heavy
    assert len(ids) == len(set(ids))


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        with open(DUMP, "w", encoding="utf-8") as fh:
            fh.write(_text(dump()))
        print("written", DUMP)
