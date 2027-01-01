"""Task 0930b in Blender (as a Python module): no false green. A hole turned by 90°, an overloaded link and the set's own rating
reach the plan's C4 row; Check says why; an old hang is out of date and never green; a hook between a sling and its point is
drawn."""

import json
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_gear_rating_0833a_app as R  # noqa: E402
import test_lifting_mixed_0926_app as Q  # noqa: E402
import test_lifting_mixed_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as WR  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered, model = T.registered, WR.model


def _c4(sc, c, ld):
    """The plan's C4 row as Check and the sheet have it."""
    from fresing_render.blender import lifting_path as LPA, lifting_plan as LP
    live = next(r for r in LPA.live_rows(sc, c, ld, force=True) if r.id == "C4")
    sheet = next(r for r in LP.sheet_rows(sc, c, ld, LP.units(sc), False) if r.id == "C4")
    assert (live.status, live.use) == (sheet.status, sheet.use)
    return live


# ---- 6: the hole turned by 90° ----------------------------------------------------------------------------------------

def test_a_hole_turned_by_90_degrees_is_out_of_date(registered):
    GW, RG = R._m()[2], R._m()[5]
    s = 0.7071067
    sc, c, ld = R._box(3.6, R._two_slings(shackle=4.75), ((-s, -s), (s, s)), axis=(1.0, -1.0, 0.0))
    GW.put_on(bpy.context, ld)
    R._hang(sc, c, ld)
    before = _c4(sc, c, ld)
    assert not RG.stale(sc, ld) and before.status != core.RED
    for p in ld.points:                                  # the same hole, its axis turned round
        p.axis = (-1.0, 1.0, 0.0)
    assert not RG.stale(sc, ld)
    for p in ld.points:
        p.axis = (1.0, 1.0, 0.0)
    assert RG.stale(sc, ld)
    now = _c4(sc, c, ld)                                 # (54 %, green before)
    assert now.status != core.OK and "Hang on the hook again" in now.words, now.words
    R._hang(sc, c, ld)
    red = _c4(sc, c, ld)
    side = max(x["use"] for ck in RG.result(ld)["checks"] for x in ck["parts"] or [ck] if x["title"].startswith("Shackle"))
    assert not RG.stale(sc, ld) and red.status == core.RED and round(side * 100) == 108 and red.use >= side, red.words


def test_a_turned_hole_makes_the_checked_path_out_of_date(registered):
    """The stored path check followed the hang's text only: green and current until the load was hung again."""
    from fresing_render.blender import lifting_path as LPA
    GW = R._m()[2]
    sc, c, ld = R._box(3.6, R._two_slings(shackle=4.75), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    R._hang(sc, c, ld)
    a = sc.fresing.animations.add()
    a.name, a.tail = "Up", 5.0
    b = a.blocks.add()
    from fresing_render.blender import lifting as BL
    b.kind, b.joint, b.start, b.duration = "JOINT", BL.prefix(c) + "Hoist", 0, 1.0
    LPA.use_animation(sc, "Up")
    LPA.check(sc)
    assert not LPA.stale(sc)
    was = [tuple(p.axis) for p in ld.points]
    for p in ld.points:
        p.axis = (1.0, 0.0, 0.0)
    assert LPA.stale(sc)
    for p, x in zip(ld.points, was):
        p.axis = x
    assert not LPA.stale(sc)
    a.tail = 1.0                                         # point 7: Hold at end
    assert LPA.stale(sc)
    a.tail = 5.0
    assert not LPA.stale(sc)


def test_go_there_never_jumps_past_the_films_end(registered):
    from fresing_render.blender import animation, lifting as BL, lifting_path as LPA
    sc = T._new()
    c, ld = T._crane(sc), T._skid(sc)
    a = sc.fresing.animations.add()
    a.name, a.tail = "Up", 15.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", BL.prefix(c) + "Hoist", 0, 1.0
    LPA.use_animation(sc, "Up")
    res = LPA.check(sc)
    got = json.loads(BL.plan(sc).path_result)
    row = got["rows"][0]
    row["t"] = res["frames"][1]                          # (as the clearance at sea: its worst wave comes late)
    BL.plan(sc).path_result = json.dumps(got)
    assert LPA.go_to(sc, row["id"]) == res["frames"][1]
    a.tail = 1.0
    animation.bake(sc, a)
    assert sc.frame_end < res["frames"][1]
    assert LPA.go_to(sc, row["id"]) == sc.frame_end == sc.frame_current


# ---- 8, 9: every piece of the set, and the set's own rating ------------------------------------------------------------

def _spool(mass=1.0, link=None):
    """The one-hook example with its load's mass and the link's WLL changed before Put on the load."""
    from fresing_render.blender import gear_nodes as GN, gear_window as GW
    from fresing_render.blender.tour_sets import lifting_mixed as TM
    sc = T._new(A.MIXED_STEP)
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    ld, _put = TM.set_up_example(sc, hang=False)
    GW.take_off(sc, ld)
    ld.mass_t = mass
    if link is not None:
        g = GN.graph(ld)
        next(n for n in g.nodes if n["kind"] == "master_link")["wll"] = link
        GN.set_graph(ld, g, "test")
    GW.put_on(bpy.context, ld)
    A._hang(sc, c, ld)
    return sc, c, ld


def test_an_overloaded_link_is_red_at_check_and_on_the_sheet(registered):
    from fresing_render.blender import lifting_plan as LP
    sc, c, ld = _spool(link=0.80)
    listed = next(i for i in LP.gear_of(ld).items if i.kind == "master_link").use
    row = _c4(sc, c, ld)                                 # (43 %, green, on sling A before)
    assert round(listed * 100) == 125
    assert row.status == core.RED and row.use == pytest.approx(listed, abs=5e-3) and "link" in row.words, row.words


def test_the_sets_own_rating_counts(registered):
    from fresing_render.blender import gear_rating as GRT
    from fresing_render.blender.tour_sets import lifting_mixed as TM
    sc, c, ld = _spool(mass=2.26)
    inp = GRT.of(ld)
    use = inp.kg / inp.rate().rating
    row = _c4(sc, c, ld)                                 # (98 %, amber before)
    assert use > 1.0 and row.status == core.RED and row.use >= use - 1e-6, (use, row.words)
    with pytest.raises(Exception, match="red check|of its rating"):
        TM._check_hung(sc, False)


def test_a_light_load_keeps_its_forces_and_stays_green(registered):
    from fresing_render.blender import lifting_rig as RG
    sc, c, ld = _spool()
    row = _c4(sc, c, ld)
    assert row.status == core.OK and row.use < 0.9, row.words
    whole = next(x for x in RG.result(ld)["checks"] if x["title"] == RG.WHOLE_SET)
    assert {"the whole set", "master link"} <= {x["title"] for x in whole["parts"]}, whole


# ---- 1, 2: an old hang, and the reason in Check -------------------------------------------------------------------------

def test_a_hang_from_before_is_out_of_date_and_never_green(model):
    """A web sling straight on the 18 mm hole, hung before 0926: the row green, no word about the eye."""
    _b, _BL, RG, _LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    sc, c, ld, _beam = A.rig(model, Q._bare(A.both_set(None, 1, 1, web=3.0, strap=1.75)), -1.0, [(1.2, 0.0)])
    GW.set_load(ld)
    GW.put_on(bpy.context, ld)
    GW.take_off(sc, ld)
    A._hang(sc, c, ld)
    row = _c4(sc, c, ld)
    assert row.status == core.RED and "21 mm" in row.words and "18 mm" in row.words, row.words
    assert "does not go through the hole" in row.words and "your limit" not in row.words
    old = json.loads(ld.rig_result)
    old["key"] = [x for x in old["key"] if x != "whole set"]
    old["checks"] = [x for x in old["checks"] if x["title"] != RG.WHOLE_SET]
    for x in old["checks"]:
        x["status"], x["words"] = core.OK, core.STATUS_WORDS[core.OK]
        x.pop("rule", None)
        for p in x["parts"]:
            p["status"], p["message"] = core.OK, ""
            p.pop("why", None)
    ld.rig_result = json.dumps(old)
    assert RG.stale(sc, ld)
    row = _c4(sc, c, ld)
    assert row.status == core.NOT_CHECKED and "Hang on the hook again" in row.words, row.words


def test_check_says_a_slack_sling_carries_nothing(model):
    sc, c, ld, _got, _h, _r = Q._slack(model)
    row = _c4(sc, c, ld)
    assert row.status == core.AMBER and "carries nothing" in row.words and "your limit" not in row.words, row.words


# ---- 5: a hook between the sling and the point --------------------------------------------------------------------------

def _with_hook(g, shackle):
    """``g`` with a hook under the lift point's sling, on the hole itself or in the shackle."""
    g = LS.as_graph(g) if shackle else Q._bare(g)
    for e in [n["id"] for n in g.nodes if n["kind"] == "lift_point"]:
        leg = next(x for x in LS.path_up(g, e) if g.kind(x) in LS.LEGS)
        below = next(k for k in g.links if k["from"] == leg)
        h = g.add("hook", wll=3.15, style="clevis_self_locking", mass=1.5)
        g.link(h, below["to"])
        below["to"] = h
        g.touch()
    return g


@pytest.mark.parametrize("case", ["strap", "beam", "strap, shackle", "beam, shackle"])
def test_a_hook_is_drawn_between_the_sling_and_the_point(model, case):
    _b, _BL, RG, LW, _l = WR._m()
    from fresing_render.blender import gear_window as GW
    from mathutils import Vector
    sh = case.endswith("shackle")
    if case.startswith("strap"):
        g, xr, xp = A.both_set(None, 1, 1, web=3.0, strap=1.75), -1.0, [(1.2, 0.0)]
    else:
        ref, n, xr, xp, _p = A.CASES["beam"]
        g = A.mixed_set(ref, n)
    sc, c, ld, beam = A.rig(model, _with_hook(g, sh), xr, xp)
    GW.set_load(ld)
    if not sh:
        ld.points[0].hole = 0.030
    got = GW.put_on(bpy.context, ld)
    assert not got.blocked, got.words
    T._update()

    def look(leg, hook):
        hole = np.array(beam.matrix_world @ Vector(tuple(ld.points[0].co)))
        L, H = Q._verts(leg), Q._verts(hook)
        d = np.linalg.norm(L - hole, axis=1).min(), np.linalg.norm(H - hole, axis=1).min()
        gap = min(float(np.linalg.norm(H - v, axis=1).min()) for v in L[np.argsort(np.linalg.norm(L - hole, axis=1))[:40]])
        return d, gap
    by = {o.name.split("Beam ", 1)[-1]: o for o in got.spreader}
    assert "Hook 1" in by and ("Shackle 1" in by) == sh, list(by)
    seen = [look(by["Leg 1"], by["Hook 1"])]
    GW.take_off(sc, ld)
    A._hang(sc, c, ld)
    T._update()
    drawn = {x.obj.name: x.obj for x in ld.rig_objects if x.obj is not None}
    seen.append(look(drawn[f"{RG.SLING}Beam 1"], drawn[f"{LW.HOOK}Beam 1"]))
    if os.environ.get("P0930_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ["P0930_BLEND"], case.replace(", ", "_") + ".blend"),
                                    copy=True)
    for (leg, hook), gap in seen:
        assert leg > ld.points[0].hole / 2 + 0.02, seen          # the sling's end is out of the hole …
        assert hook < (0.12 if sh else ld.points[0].hole / 2 + 1e-3), seen      # … the hook in it (or in the shackle) …
        assert gap < 0.03, seen                                  # … and the sling in the hook's eye
    assert seen[0][0] == pytest.approx(seen[1][0], abs=0.02), seen           # Put on and Hang draw the same
    RG.remove(sc, ld)
    assert len(ld.rig_objects) == 0
