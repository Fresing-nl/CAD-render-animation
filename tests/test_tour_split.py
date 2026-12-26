"""Task 0585d3: the test tour split into one file per set (``blender/tour_sets/<set>.py``) is a pure move.

``tests/data/tour_dump_0585d3.json`` was written from ``main`` BEFORE the move (``python tests/test_tour_split.py
--write``): every set and stop in their order with every field the tour reads, each set's and stop's
``tools/tour_versions.py`` fingerprint, and what the readers that do not import the tour (the CI planner, the PC
check's line list, the precheck, the function list's check, the assets registry) read from the files. The moved code
must give it byte for byte. A later task that adds or changes a set or stop writes the dump again (``--write``) –
the test then only guards that the readers agree with the tour itself.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.path.join(ROOT, "tests", "data", "tour_dump_0585d3.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)


def _name(f):
    if f is None:
        return None
    if isinstance(f, str):
        return f
    return getattr(f, "__name__", repr(f)) + (" +milling" if getattr(f, "milling", False) else "")


def dump() -> dict:
    from fresing_render.blender import tour
    import tour_versions
    import ci_layout
    import ci_pccheck_lines
    from fresing_render.core import functions, assets_registry
    sets = [{"id": k, "title": s.title, "models": [os.path.relpath(m, tour.DATA) for m in s.models],
             "build": s.build.__name__, "added": s.added, "changed": s.changed} for k, s in tour.SETS.items()]
    stops = []
    for st in tour.STOPS:
        stops.append({"number": st.number, "id": st.id, "group": st.group, "set": st.set, "title": st.title,
                      "see": st.see, "where": st.where, "since": st.since, "changed": st.changed, "shot": st.shot,
                      "animation": st.animation, "at": st.at, "play": st.play, "select": list(st.select),
                      "check": _name(st.check), "auto": _name(st.auto), "setup": _name(st.setup), "live": st.live,
                      "makes": st.makes})
    fps = {k: {x: y for x, y in v.items() if x != "file"}       # where it is written: not part of what it is
           for k, v in tour_versions.current(ROOT).items()}
    readers = {
        "ci_layout.tour_stops": [list(x) for x in ci_layout.tour_stops()],
        "ci_pccheck_lines.tour_ids": ci_pccheck_lines.tour_ids(),
        "functions.read_repo.stops": functions.read_repo(ROOT)["stops"],
        "assets_registry.tour_sets": assets_registry.tour_sets(),
    }
    return {"sets": sets, "stops": stops, "fingerprints": fps, "readers": readers}


def _text(d: dict) -> str:
    return json.dumps(d, indent=1, sort_keys=False, ensure_ascii=False) + "\n"


def _no_stamps(x):
    """Task 0584c: the version words are written at merge time (tools/stamps.py --land), not part of a move."""
    if isinstance(x, dict):
        return {k: _no_stamps(v) for k, v in x.items() if k not in ("since", "changed", "added")}
    if isinstance(x, list):
        return [_no_stamps(v) for v in x]
    return x


def test_the_split_tour_is_the_same_as_before():
    want = json.load(open(DUMP, encoding="utf-8"))
    have = json.loads(_text(dump()))
    for key in ("sets", "stops", "fingerprints", "readers"):
        assert _no_stamps(have[key]) == _no_stamps(want[key]), key


def test_the_readers_agree_with_the_tour():
    d = dump()
    ids = [s["id"] for s in d["stops"]]
    r = d["readers"]
    assert [i for i, _ in r["ci_layout.tour_stops"]] == [f"tour.{i}" for i in ids]
    assert [s for _, s in r["ci_layout.tour_stops"]] == [s["set"] for s in d["stops"]]
    assert r["ci_pccheck_lines.tour_ids"] == ["tour.build"] + [f"tour.{i}" for i in ids]
    assert r["functions.read_repo.stops"] == ids
    assert r["assets_registry.tour_sets"] == [s["id"] for s in d["sets"]]
    assert list(d["fingerprints"]) == [s["id"] for s in d["sets"]]


def test_no_test_loads_a_set_file_before_the_tour():
    """A set file imported before ``tour`` registers its stops twice, and every later test of that process that counts
    the tour fails (the merge train sent task 0820a back for it, 23 Dec 2026). Inside a test the app is registered,
    which loads the tour; at the top of a test file the tour must come first."""
    import re
    here, bad = os.path.dirname(os.path.abspath(__file__)), []
    for f in sorted(os.listdir(here)):
        if not f.endswith(".py"):
            continue
        text = open(os.path.join(here, f), encoding="utf-8").read()
        first = re.search(r"^(from|import) fresing_render\.blender\.tour_sets", text, re.M)
        if first and not re.search(r"^from fresing_render\.blender import (.*\W)?tour\b(?!_)", text[:first.start()], re.M):
            bad.append(f)
    assert not bad, f"import fresing_render.blender.tour before a file of tour_sets in: {bad}"


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        with open(DUMP, "w", encoding="utf-8") as fh:
            fh.write(_text(dump()))
        print("written", DUMP)
