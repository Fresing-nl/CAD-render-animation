"""Task 0776 (review RV0): links that last and the review folder – the plain-Python half (no Blender).

The id cases of study 0749's independent tester (tasks/0749/proto/tests/test_break.py on the study's branch) that need
no scene are here: two writers on one folder, half lines, a newer line, look-alike writer files, a half project.json,
values that are not plain.
"""

from __future__ import annotations

import json
import math
import multiprocessing
import os

import pytest

from fresing_render.core import review_store as S
from fresing_render.core import review_things as T

ME = {"id": "w-5b21c0de12ab", "name": "Sebastian"}
JAN = {"id": "w-77aa01bc0000", "name": "Jan"}


# ------------------------------------------------------------------------------------------- links

def things(*rows):
    return T.unique([T.Thing(k, i, n, ref=r, order=o) for o, (k, i, n, r) in enumerate(rows)])


def test_found_renamed_and_gone_in_words():
    ts = things(("joint", "aaaaaaaaaaaa", "Jib", 1), ("joint", "bbbbbbbbbbbb", "Trolley", 2))
    r = T.resolve(ts, T.link("joint", "aaaaaaaaaaaa", "Boom"))
    assert r["state"] == T.RENAMED and r["name"] == "Jib" and r["was"] == "Boom" and r["how"] == "id"
    assert T.says(r) == 'The joint "Boom" is now called "Jib"' and T.writable(r)
    r = T.resolve(ts, T.link("joint", "cccccccccccc", "Winch"))
    assert r["state"] == T.GONE and r["thing"] is None and 'joint "Winch" is no longer in the project' in r["says"]
    assert T.words(T.link("step", "x1", "Up", T.link("animation", "a1", "Film"))) == \
        'animation step "Up" in animation "Film"'


def test_a_name_is_enough_to_show_never_to_write():
    """L2b: the id was lost (an older file, a list rebuilt) – found by its name, shown with a word, not writable."""
    ts = things(("lead", "", "Open the doors", 1))
    r = T.resolve(ts, T.link("lead", "aaaaaaaaaaaa", "Open the doors"))
    assert r["state"] == T.FOUND and r["how"] == "name" and not T.writable(r) and not r["write_id"]
    assert "found by its name only" in T.says(r)


def test_a_thing_holding_another_id_is_another_thing_with_the_same_name():
    ts = things(("joint", "bbbbbbbbbbbb", "Boom", 1))
    r = T.resolve(ts, T.link("joint", "aaaaaaaaaaaa", "Boom"))
    assert r["state"] == T.GONE


def test_names_swapped_the_ids_decide():
    """The tester's root case: two joints renamed into each other's names – the link follows its id."""
    ts = things(("joint", "aaaaaaaaaaaa", "Trolley", "rotate"), ("joint", "bbbbbbbbbbbb", "Boom", "slide"))
    r = T.resolve(ts, T.link("joint", "aaaaaaaaaaaa", "Boom"))
    assert r["thing"].ref == "rotate" and r["state"] == T.RENAMED


def test_two_by_one_name_or_one_id_is_never_a_guess():
    ts = things(("camera", "", "Cam", 1), ("camera", "", "Cam", 2))
    r = T.resolve(ts, T.link("camera", "", "Cam"))
    assert r["thing"] is None and "cannot tell" in r["says"]
    raw = [T.Thing("label", "aaaaaaaaaaaa", "A", 1), T.Thing("label", "aaaaaaaaaaaa", "A", 2)]
    r = T.resolve(raw, T.link("label", "aaaaaaaaaaaa", "A"))      # not made unique: honest, never the first
    assert r["thing"] is None and "hold the mark" in r["says"]


def test_a_copy_loses_the_id_the_earlier_one_keeps_it():
    ts = [T.Thing("camera", "aaaaaaaaaaaa", "Cam.001", "copy", order=9),
          T.Thing("camera", "aaaaaaaaaaaa", "Cam", "orig", order=3)]
    T.unique(ts)
    assert [t.id for t in ts] == ["", "aaaaaaaaaaaa"]
    assert T.resolve(ts, T.link("camera", "aaaaaaaaaaaa", "Cam"))["thing"].ref == "orig"


def test_a_part_by_late_id_then_by_cad_path_and_place():
    p1 = T.Part("part", "pppppppppppp", "M/Boom", (0, 0, 1), "Boom", "boom")
    p2 = T.Part("part", "", "M/Bolt:1", (1, 0, 0), "Bolt", "bolt1")
    p3 = T.Part("part", "", "M/Bolt:2", (2, 0, 0), "Bolt", "bolt2")
    parts = [p1, p2, p3]
    assert T.resolve_part(parts, T.part_link("part", "x", "pppppppppppp", (9, 9, 9), "Old"))["thing"].ref == "boom"
    lk = T.part_link("part", "M/Bolt:1", "qqqqqqqqqqqq", (1, 0, 0.002), "Bolt")
    r = T.resolve_part(parts, lk)
    assert r["thing"].ref == "bolt1" and r["how"] == "uid" and T.writable(r)
    # a bolt taken out, the copies' CAD paths shifted: Bolt:1 is now the one at x = 2 – never taken for it
    p3.uid, p2.uid = "M/Bolt:1", "gone"
    r = T.resolve_part(parts, lk)
    assert r["thing"] is None and "replaced or moved" in r["says"]
    # a part holding another late id is another part, even under the same CAD path
    p3.pid = "zzzzzzzzzzzz"
    assert T.resolve_part(parts, lk)["thing"] is None
    # by name only (a page without the app): shown, not writable; two by that name: honest
    r = T.resolve_part(parts, T.part_link("part", "", "", None, "Boom"))
    assert r["how"] == "name" and not T.writable(r)
    assert "cannot tell" in T.resolve_part(parts, T.part_link("part", "", "", None, "Bolt"))["says"]


def test_a_part_copy_carrying_the_mark_cannot_be_taken_for_it():
    a = T.Part("part", "pppppppppppp", "M/Wheel", (0, 0, 0), "Wheel", "a", order=1)
    b = T.Part("part", "pppppppppppp", "M/Wheel", (5, 0, 0), "Wheel", "b", order=2)
    raw = T.resolve_part([a, b], T.part_link("part", "M/Wheel", "pppppppppppp", (0, 0, 0), "Wheel"))
    assert raw["thing"] is None and "cannot tell" in raw["says"]
    T.unique([a, b])
    assert T.resolve_part([a, b], T.part_link("part", "M/Wheel", "pppppppppppp", (0, 0, 0), "Wheel"))["thing"].ref \
        == "a"


def test_links_are_checked_before_use_and_addresses_are_separate_items():
    good = T.link("lead_row", "aaaaaaaaaaaa", "Boom", T.link("lead", "bbbbbbbbbbbb", "Open"), "v1")
    assert T.is_link(good)
    assert T.address(good) == {"kind": "lead_row", "id": "aaaaaaaaaaaa", "name": "Boom", "field": "v1",
                               "in": {"kind": "lead", "id": "bbbbbbbbbbbb", "name": "Open"}}
    for bad in ({"kind": "joint"} | {"id": 3, "name": "x"}, {"kind": "nope", "id": "", "name": ""},
                {"kind": "part", "id": "", "name": "x", "cad": [0, float("nan"), 0]},
                {"kind": "step", "id": "", "name": "x", "in": {"kind": "joint", "id": "", "name": "j"}}, "joint:Boom"):
        assert not T.is_link(bad), bad
    with pytest.raises(ValueError):
        T.link("joint|left", "", "x")
    assert T.link("joint", "Boom|left", "x")["id"] == ""              # never a joined text as an id


# ------------------------------------------------------------------------------------------- the folder

def test_written_read_folded_and_owned(tmp_path):
    folder = S.folder_of(str(tmp_path / "crane.blend"))
    assert folder.endswith("crane_review")
    a, b = S.Store(folder, ME), S.Store(folder, JAN)
    head = a.make()
    assert head["owner"]["id"] == ME["id"] and os.path.isdir(os.path.join(folder, "in"))
    assert os.path.isdir(os.path.join(folder, "pictures"))
    a.append("note", "n-1", {"text": "first"})
    b.append("answer", "n-1", {"what": "fix"})                       # b read a's line first: its counter is 2
    a.append("note", "n-2", {"text": "second"})
    got = S.Store(folder, ME).lines()
    assert [(d["e"], d["id"], d["n"], d["w"]) for d in got] == [
        ("note", "n-1", 1, ME["id"]), ("note", "n-2", 1, ME["id"]), ("answer", "n-1", 2, JAN["id"])]
    assert S.by_id(got)["n-1"][-1]["e"] == "answer"
    assert b.owner()["id"] == ME["id"] and a.project_id == b.project_id
    assert sorted(os.listdir(folder)) == ["in", "pictures", "project.json", ME["id"] + ".frreview",
                                          JAN["id"] + ".frreview"]


def test_a_half_written_last_line_waits(tmp_path):
    st = S.Store(str(tmp_path / "p_review"), ME)
    st.append("note", "n-1", {"text": "whole"})
    with open(st.my_file, "a", encoding="utf-8") as fh:
        fh.write('{"e":"note","id":"n-2","n":1,"t":"x","w":"%s","text":"half' % ME["id"])
    r = st.read()
    assert [d["id"] for d in r.lines] == ["n-1"] and r.says() == ""
    with open(st.my_file, "a", encoding="utf-8") as fh:
        fh.write('"}\n')
    assert [d["id"] for d in st.lines()] == ["n-1", "n-2"]


@pytest.mark.parametrize("line, why", [
    ('{"e":"record","id":"c-new","n":1,"w":"%s","t":"2027","v":2,"thing":"joint:Boom"}', "of a newer version"),
    ('{"e":"tweak","id":"c-min","n":1,"w":"%s"}', "of an unknown kind"),
    ('{"e":"record","n":1,"w":"%s"}', "missing what it is about"),
    ('{"e":"record","id":"c-x","n":1,"w":"w-000000000000"}', "written for another writer"),
    ('{"e":"record","id":"c-x","n":1,"w":"%s","x":NaN}', "not readable"),
    ('[1, 2]', "not readable"),
    (b'{"e":"record","id":"c-\xff\xfe","n":1,"w":"%s"}', "not readable"),
])
def test_one_foreign_line_is_left_out_and_counted_never_the_list(tmp_path, line, why):
    st = S.Store(str(tmp_path / "p_review"), ME)
    st.append("note", "n-1", {"text": "mine"})
    raw = (line if isinstance(line, bytes) else line.encode()).replace(b"%s", JAN["id"].encode())
    with open(os.path.join(st.folder, JAN["id"] + ".frreview"), "wb") as fh:
        fh.write(raw + b"\n")
    r = S.Store(st.folder, ME).read()
    assert [d["id"] for d in r.lines] == ["n-1"]
    assert r.left_out and r.left_out[0][2] == why and r.says().startswith("1 line left out")


def test_a_too_long_line_is_left_out(tmp_path):
    st = S.Store(str(tmp_path / "p_review"), ME)
    st.append("note", "n-1", {"text": "mine"})
    with open(os.path.join(st.folder, JAN["id"] + ".frreview"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"e": "note", "id": "n-9", "n": 1, "w": JAN["id"], "text": "x" * (S.MAX_LINE + 10)}) + "\n")
    r = st.read()
    assert [d["id"] for d in r.lines] == ["n-1"] and r.left_out[0][2] == "too long"


@pytest.mark.parametrize("evil", [
    "W-5b21c0de12ab.frreview", "w-5b21c0de12ab (conflicted copy).frreview", "w-5b21c0de12ab .frreview",
    "w-5b21c0de12a\uff42.frreview", "w-5b21c0de12ab\u200b.frreview", "w-5b21c0de12a\u0430.frreview",
    "w-5b21c0de12ab.FRREVIEW"])
def test_no_lookalike_file_counts_as_anyones(tmp_path, evil):
    st = S.Store(str(tmp_path / "p_review"), ME)
    st.append("note", "n-1", {"text": "mine"})
    try:
        with open(os.path.join(st.folder, evil), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"e": "note", "id": "n-1", "n": 9, "w": ME["id"], "t": "z", "text": "replaced"}) + "\n")
    except OSError:
        pytest.skip("this file system refuses the name")
    r = st.read()
    assert [d["text"] for d in r.lines] == ["mine"]
    assert any(why == "not a writer file of the app" for _f, _r, why in r.left_out)


def test_a_half_written_project_json_is_survived_and_nobody_owns(tmp_path):
    st = S.Store(str(tmp_path / "p_review"), ME)
    st.make()
    with open(st.head_file, "w", encoding="utf-8") as fh:
        fh.write('{"review": 1, "proj')
    s2 = S.Store(st.folder, ME)
    assert s2.head()["broken"] and s2.owner() == {}
    s2.append("note", "n-1", {"text": "still written"})
    assert [d["id"] for d in s2.lines()] == ["n-1"]


def test_never_written_through_a_link_or_into_a_file(tmp_path):
    real = tmp_path / "elsewhere"
    real.mkdir()
    os.symlink(real, tmp_path / "p_review")
    st = S.Store(str(tmp_path / "p_review"), ME)
    with pytest.raises(S.Refused, match="link to another place"):
        st.append("note", "n-1", {"text": "x"})
    assert os.listdir(real) == []
    (tmp_path / "q_review").write_text("a file")
    with pytest.raises(S.Refused, match="taken by a file"):
        S.Store(str(tmp_path / "q_review"), ME).append("note", "n-1", {"text": "x"})


def _writer(folder, wid, n):
    st = S.Store(folder, {"id": wid, "name": wid})
    for i in range(n):
        st.append("note", f"n-{wid}-{i}", {"text": f"line {i} " + "x" * (i % 50)})


def test_two_writers_on_one_folder_never_overwrite_each_other(tmp_path):
    """Three processes appending at once (two writers, and one writer from two processes): every line whole."""
    folder = str(tmp_path / "p_review")
    S.Store(folder, ME).make()
    ctx = multiprocessing.get_context("spawn")
    procs = [ctx.Process(target=_writer, args=(folder, w, 600)) for w in (ME["id"], JAN["id"], JAN["id"])]
    for p in procs:
        p.start()
    for p in procs:
        p.join(60)
        assert p.exitcode == 0
    r = S.Store(folder, ME).read()
    assert r.left_out == [] and len(r.lines) == 1800
    assert sum(1 for d in r.lines if d["w"] == JAN["id"]) == 1200


def test_values_that_are_not_plain_are_refused_in_words_and_nothing_is_written(tmp_path):
    st = S.Store(str(tmp_path / "p_review"), ME)
    boom = T.link("joint", "aaaaaaaaaaaa", "Boom")
    for bad in (math.nan, math.inf, object()):
        with pytest.raises(S.Refused):
            S.record_body("r-1", 1, "Boom: 75°", boom, field="rot_max", proposed=bad)
    with pytest.raises(S.Refused, match="must be a number"):
        S.number("75")
    with pytest.raises(S.Refused, match="no kind of change"):
        S.record_body("r-1", 1, "x", boom, op="tweak", field="rot_max")
    with pytest.raises(S.Refused, match="not a link"):
        S.record_body("r-1", 1, "x", {"kind": "joint", "id": 1}, field="rot_max")
    with pytest.raises(S.Refused):
        st.append("record", "c-1", {"x": float("nan")})
    assert not os.path.exists(st.my_file)


def test_a_record_line_has_the_shape_of_design_section_3(tmp_path):
    st = S.Store(str(tmp_path / "p_review"), ME)
    run = st.append("run", "r-1", S.run_body("boom up 30°", "rules"))
    rec = st.append("record", "c-1", S.record_body(
        run["id"], 1, "Boom: highest angle 75°", T.link("joint", "aaaaaaaaaaaa", "Boom"), field="rot_max",
        system="motion", function="motion.joint_limits", unit="deg", axis="about the boom pin, + lifts",
        proposed=1.309, why="the cylinder ends there", parts={"n": 14, "uids": [f"u{i}" for i in range(9)]}))
    st.append("record.set", "c-1", S.set_body(1.3090000152, "Sebastian", "applied"))
    got = S.by_id(S.Store(st.folder, JAN).lines())
    assert got["c-1"][0]["thing"]["name"] == "Boom" and len(got["c-1"][0]["parts"]["uids"]) == S.MAX_UIDS
    assert got["c-1"][1]["n"] == 2 and got["c-1"][1]["state"] == "applied"
    assert rec["v"] == S.FORMAT and got["r-1"][0]["ask"] == "boom up 30°"
    with pytest.raises(S.Refused):
        S.run_body("x", "someone")


def test_a_writer_id_has_the_apps_form():
    for bad in ({"id": "W-5B21C0DE"}, {"id": "../x"}, {"id": "w-5b21"}, {}):
        with pytest.raises(S.Refused):
            S.Store("/tmp/nowhere_review", bad)
    assert S.is_writer(S.new_writer())
