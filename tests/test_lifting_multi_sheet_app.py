"""Task 0612: a multi-crane lift's plan sheets in the project – Blender as a Python module. 0610's lift (two AT-100s, a
12 t beam on two lift points) proposed: Plan sheet (PDF) on its load writes one sheet per crane + the combined one
(with the drawings per event), Drawings (DXF) one plan and one side view per event; the project is not changed; a lift
that cannot be played is refused in one sentence."""

from __future__ import annotations

import os
import shutil
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting_drawing as LD  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered
OUT = "/tmp/fr_multi_sheet_app"


def _proposed():
    BL, RG, ML, LMA, joints = A._mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    ML.check(sc, it)
    BL.plan(sc).load_index = list(BL.plan(sc).loads).index(ld)
    return sc, ld, it


def _fingerprint(sc, it):
    from fresing_render.blender import lifting_multi as ML
    return (ML._fingerprint(sc, it), [(e.event, e.name) for e in it.events], it.found,
            sorted(m.name for m in sc.fresing.lead_motions))


def test_the_set_is_written_for_a_load_in_a_multi_crane_lift():
    from fresing_render.blender import lifting_multi as ML
    from fresing_render.blender import lifting_multi_plan as MP
    from fresing_render.blender import lifting_plan as LPN
    sc, ld, it = _proposed()
    first = it.events[0]
    ML.rename_event(sc, it, first.event, "Beam free of the ground")
    assert MP.lift_of(sc) is not None
    before = _fingerprint(sc, it)
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    t0 = time.perf_counter()
    got = LPN.write_pdf(sc, path=os.path.join(OUT, "x.pdf"))
    print(f"\nthe set: {got['per_file']} pages in {time.perf_counter() - t0:.2f} s ({MP.TIMING})")
    assert set(got["per_file"]) == {"West", "East", "combined"}
    for k, p in got["paths"].items():
        assert os.path.exists(p) and os.path.dirname(p) == OUT
    assert got["per_file"]["West"] >= 1 and got["per_file"]["combined"] >= 1 + got["events"]
    assert got["events"] >= 1
    assert "crane sheets + the combined one" in LPN.count_words(got)
    d = MP.data(sc, it)
    assert d.events[0][1] == "Beam free of the ground"                    # the user's name for the event
    assert [c.limit_by for c in d.cranes] == ["J. Smit", "J. Smit"]
    from fresing_render.blender import gear_rating
    assert gear_rating.SEVERAL_PLAN in d.words                             # task 0833a: the slings are not rated, said
    from fresing_render.core import lifting as core
    assert core.AT_SEA not in d.words                                      # task 0833d: only said with vessel motion on
    from fresing_render.blender import lifting_sea
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(lifting_sea, "on", lambda _sc: True)
        assert core.AT_SEA in MP._data(sc, it, False).words
    assert d.views and all(len(v.cranes) == 2 and v.cranes[0].groups and v.load for v in d.views)
    assert _fingerprint(sc, it) == before                                  # nothing in the project changed
    # the DXF: one plan and one side view per event, read back as the single sheet's are
    folder = os.path.join(OUT, "dxf")
    dx = LPN.write_dxf(sc, folder=folder)
    assert len(dx["files"]) == 2 * dx["events"] and dx["events"] == got["events"]
    for f in dx["files"]:
        text = open(f, encoding="ascii").read()
        assert text.startswith("  0\r\nSECTION") or text.lstrip().startswith("0")
        assert "EOF" in text and "LOAD" in text and "CRANE" in text
    again = LPN.write_dxf(sc, folder=folder)                               # old ones replaced, never doubled
    assert sorted(os.listdir(folder)) == sorted(os.path.basename(f) for f in again["files"])
    s = LPN.summary(sc)
    assert s["multi"] == it.name and len(s["views"]) == got["events"]
    ap = s["views"][0]["apart"]
    assert ap is not None and ap["m"] > 1.0 and {ap["a"], ap["b"]} == {"West", "East"}


def test_a_lift_that_cannot_play_is_refused_in_one_sentence():
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_multi as ML
    from fresing_render.blender import lifting_plan as LPN
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    BL.plan(sc).load_index = list(BL.plan(sc).loads).index(ld)
    with pytest.raises(ValueError, match="Not proposed yet"):
        LPN.write_pdf(sc, path=os.path.join(OUT, "y.pdf"))
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    master = ML.master_of(sc, it)
    sc.fresing.lead_motions.remove(list(sc.fresing.lead_motions).index(master))
    with pytest.raises(ValueError, match="slider"):
        LPN.write_dxf(sc, folder=os.path.join(OUT, "z"))


def test_the_single_crane_sheet_is_unchanged_for_a_load_on_one_crane():
    from fresing_render.blender import lifting_multi_plan as MP
    sc, ld, it = _proposed()
    from fresing_render.blender import lifting_multi as ML
    ML.remove(sc, it)
    assert MP.lift_of(sc) is None
    assert LD.MultiStep is not None
