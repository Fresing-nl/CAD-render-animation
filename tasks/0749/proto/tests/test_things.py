"""Study 0749 – links: ids given late, found after a rename, honest when gone (DESIGN.md section 2)."""
import pytest

import projects
import things_bpy as TB
from review import store as S
from review import things as T


@pytest.fixture(scope="module")
def crane():
    sc, folder = projects.make("crane")
    return sc


def test_a_link_finds_its_joint_part_and_step_after_a_rename(crane):
    sc = crane
    s = sc.fresing
    j = next(x for x in s.joints if x.name == "Boom")
    a = s.animations["Boom and trolley"]
    b = a.blocks[0]
    part = next(o for o in sc.objects if o.type == "MESH" and o.get("fr_uid"))
    cyl = s.cylinders[0]
    lj, ls, lp, lc = (TB.link_to(sc, "joint", j), TB.link_to(sc, "step", b, a), TB.link_to(sc, "part", part),
                      TB.link_to(sc, "cylinder", cyl))
    assert all(x["id"] for x in (lj, ls, lp, lc))
    j.name = "Jib"                       # the app's own rename (steps, poses and couplings follow by name)
    b.name = "Lift the jib"
    part["fr_name"] = "Renamed part"
    cyl.name = "Luff"
    a.name = "Jib and trolley"
    for lk, new in ((lj, "Jib"), (ls, "Lift the jib"), (lp, "Renamed part"), (lc, "Luff")):
        r = TB.resolve(sc, lk)
        assert r["state"] == T.RENAMED and r["name"] == new and r["was"] == lk["name"], (lk, r)
    assert TB.resolve(sc, lj)["thing"].ref == next(x for x in s.joints if x.name == "Jib")
    j.name = "Boom"
    a.name = "Boom and trolley"


def test_a_gone_thing_says_so_and_keeps_its_name(crane):
    sc = crane
    lk = T.link("joint", "ffffffffffff", "Winch")
    r = TB.resolve(sc, lk)
    assert r["state"] == T.GONE and r["name"] == "Winch" and "no longer in the project" in r["says"]
    assert T.words(lk) == 'joint "Winch"'


def test_found_by_name_when_the_id_was_lost_and_the_id_is_written_back(crane):
    sc = crane
    c = sc.fresing.lead_motions[0]
    lk = TB.link_to(sc, "lead", c)
    del c[TB.FR_ID]                      # a function of the app rebuilt the list and dropped the property
    r = TB.resolve(sc, lk)
    assert r["state"] == T.FOUND and c[TB.FR_ID] == lk["id"]


def test_the_store_orders_lines_and_skips_a_half_line(tmp_path):
    a = S.Store(str(tmp_path / "p_review"), {"id": "w-a", "name": "A"})
    b = S.Store(str(tmp_path / "p_review"), {"id": "w-b", "name": "B"})
    a.make()
    a.append("note", "n-1", {"text": "first"})
    b.lines()
    b.append("answer", "n-1", {"what": "fix"})
    with open(b.my_file, "a", encoding="utf-8") as fh:
        fh.write('{"e":"note","id":"n-2","n":1,"t":"x","w":"w-b","text":"half')      # no line end: being written
    got = a.lines()
    assert [(d["e"], d["n"], d["w"]) for d in got] == [("note", 1, "w-a"), ("answer", 2, "w-b")]
    assert a.owner()["id"] == "w-a"
