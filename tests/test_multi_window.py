"""Task 0611: the Multi-crane lift window's logic with Blender as a Python module – the draft (recipe -> poses), the
pose handle, Propose from the draft, the strip's curves (played + plan) from 0610's table, Now on the strip moving the
load, the exact numbers at rest, the strip's geometry and its hits, the page's buttons as operators (one undo step
each), the refusals in words (a fourth crane, a crane in another lift)."""

from __future__ import annotations

import math
import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402

from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import lead_strip as S  # noqa: E402

registered = A.registered


def _mods():
    from fresing_render.blender import lifting_multi as ML, lifting_multi_table as T, multi_window as MW
    return ML, T, MW


def _lift():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    MW.W.update(lift="", load="")
    MW.show(it)
    return sc, c1, c2, ld, it


def test_recipe_draft_propose_curves_now_and_exact():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = _lift()
    poses = MW.use_recipe(sc, it, "TANDEM", lift_by=1.5, dx=0.0, dy=3.0, set_down=0.5)
    assert [p.name for p in poses] == ["Lift", "Travel", "Set down"]
    assert [p.name for _i, p in MW.shown_poses(it)] == ["Lift", "Travel", "Set down"]
    assert "up +1.50 m" in MW.pose_words(MW.draft_poses(it)[0])
    assert MW.draft(it)["recipe"] == "TANDEM" and MW.draft(it)["args"]["lift_by"] == 1.5     # saved in the project
    pr = MW.propose(sc, it)
    assert not pr.problems and it.poses

    # the strip's curves: played and plan per crane at every sample (0610's table + the plan share)
    if not T.ready(it):
        T.schedule(sc, it, now=True)
    xs, per = T.curves(it)
    assert set(per) == {"West", "East"} and len(xs) > 100
    total = per["West"][:, 0] + per["East"][:, 0]
    lift = ML.core_lift(sc, it)
    m50 = lift.moment(50.0)
    W_kg = sum(m50.share.values()) + m50.resting
    assert np.all(np.abs(total[xs > 15] - W_kg) < 0.02 * W_kg)                 # off the ground: the shares add up
    plan = per["West"][:, 4] + per["East"][:, 4]
    assert np.isfinite(plan).sum() > 0.8 * len(xs)
    # 0613a's readers still get 4 numbers a crane from the table
    _xs, bars, _key = T._BARS[it.uid][:3]
    assert len(next(iter(bars[0].values()))) == 4

    # Now on the strip = the master slider: the load follows
    MW.set_now(sc, it, 50.0)
    A.T._update()
    off = np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - m50.poses[0][:3, 3])
    assert off < 0.001

    # the exact numbers at rest (pick 4: the 3-D hang when the mouse stops)
    ex = MW.exact_now(sc, it)
    assert abs(ex.share["West"] - m50.share["West"]) < 0.02 * W_kg

    # Check: events for the chips, the user's names kept
    ML.check(sc, it)
    ev = MW.events_of(it)
    assert ev and ev[0][1].startswith("Off the") and ev[0][2] == "off"
    assert MW.lift_off_at(it) == pytest.approx(ev[0][0])
    ML.rename_event(sc, it, "off", "Beam free")
    assert MW.events_of(it)[0][1] == "Beam free"


def test_pose_handle_by_hand():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = _lift()
    h = MW.ghost(sc, it)
    assert h is not None and h.get(T.TAG) == it.uid and h.get("fr_no_clash")
    assert MW.ghost(sc, it) == h                                                # one handle per lift
    assert np.allclose(MW.ghost_pose(sc, it), np.eye(4), atol=1e-6)            # on the CoG at rest = no move
    from mathutils import Matrix
    h.matrix_world = Matrix.Translation((0.0, 0.0, 1.2)) @ h.matrix_world
    MW.add_pose(sc, it, "Up", span=20)
    h.matrix_world = Matrix.Translation((0.0, 2.0, 0.0)) @ h.matrix_world
    h.rotation_euler = (0.0, 0.0, math.radians(8.0))
    A.T._update()
    MW.add_pose(sc, it, "Over", span=60)
    h.matrix_world = Matrix.Translation((0.0, 0.0, -0.8)) @ h.matrix_world
    A.T._update()
    MW.add_pose(sc, it, "Down", span=20)
    ps = MW.draft_poses(it)
    assert [p.name for p in ps] == ["Up", "Over", "Down"]
    assert abs(np.asarray(ps[0].matrix)[2, 3] - 1.2) < 1e-6
    MW.go_pose(sc, it, 0)
    assert np.allclose(MW.ghost_pose(sc, it), np.asarray(ps[0].matrix), atol=1e-5)
    # Set: pose 1 becomes where the handle stands (on pose 0 now) – then put back
    MW.go_pose(sc, it, 2)
    MW.set_pose(sc, it, 1)
    assert np.allclose(np.asarray(MW.draft_poses(it)[1].matrix), np.asarray(ps[2].matrix), atol=1e-5)
    MW.remove_pose(it, 1)
    assert [p.name for p in MW.draft_poses(it)] == ["Up", "Down"]
    pr = MW.propose(sc, it)
    assert not pr.problems, pr.problems
    lift = ML.core_lift(sc, it)
    M = lift.moment(100.0).poses[0]
    want = np.asarray(MW.draft_poses(it)[-1].matrix, float)
    assert np.linalg.norm(M[:3, 3] - want[:3, 3]) < 0.15
    # Delete takes the handle with the lift (it carries the lift's tag)
    ML.remove(sc, it)
    assert not [o for o in bpy.data.objects if o.name.startswith(MW.GHOST)]


def test_propose_refuses_in_words():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = _lift()
    with pytest.raises(MM.LiftError, match="pose"):
        MW.propose(sc, it)                                                      # no way yet
    MW.use_recipe(sc, it, "TANDEM", lift_by=1.0, dx=0.0, dy=2.0)
    # a crane that is in another lift too (finding 7): refused, with the other lift's name
    L = ML.lifts(sc)
    other = L.add()
    other.name, other.uid, other.load = "Other lift", "x-other", "Other load"
    r = other.cranes.add()
    r.crane = it.cranes[0].crane
    try:
        assert "Other lift" in MW.shared_words(sc, it)
        with pytest.raises(MM.LiftError, match="Other lift"):
            MW.propose(sc, it)
    finally:
        L.remove(len(L) - 1)
    assert MW.shared_words(sc, it) == ""
    with pytest.raises(MM.LiftError, match="two different"):
        MW.use_recipe(sc, it, "UPEND", main="West", tail="West")


def test_strip_geometry_and_hits():
    from fresing_render.blender import multi_strip as MS
    bars = {"West": [S.Bar(0, 0.0, 40.0, "West · Lift", child=True)],
            "East": [S.Bar(1, 0.0, 40.0, "East · Lift", child=True), S.Bar(2, 40.0, 100.0, "East · Travel", True)]}
    h = MS.height_for(2)
    lay = MS.layout(1600, h, 1.0, ["West", "East"], bars, events=[(12.0, "Off the ground", "off")])
    assert lay.left == MS.GUTTER and lay.right <= 1600
    assert abs(lay.pct_of(lay.x_of(37.0)) - 37.0) < 1e-9
    r0, r1 = lay.ruler
    ev = [(12.0, "Off the ground", "off")]
    assert MS.hit(lay, lay.x_of(12.0) + 2, (r0 + r1) / 2, ev) == ("chip", 0)     # an event's tick
    assert MS.hit(lay, lay.x_of(60.0), (r0 + r1) / 2, ev) == ("ruler",)          # Now
    assert MS.hit(lay, lay.x_of(50.0), sum(lay.curve) / 2, ev) == ("curve",)
    y0, y1 = lay.lanes["East"]
    got = MS.hit(lay, lay.x_of(70.0), (y0 + y1) / 2, ev)
    assert got[0] == "bar" and got[1].bar.label == "East · Travel" and got[2] == S.BODY
    assert MS.hit(lay, 20, sum(lay.curve) / 2, ev) is None                       # the gutter
    segs = MS.dashed([(0, 0), (100, 0)])
    assert 8 <= len(segs) <= 11 and all(abs(b[0] - a[0]) <= 6.0 + 1e-9 for a, b in segs)
    assert MS.height_for(3) > MS.height_for(2)


def test_page_buttons_and_refusals():
    """The page's buttons as a user presses them: New on three cranes, a fourth refused in words; Nearest crane; a
    hold changed; Use the recipe; Propose; Check; the offered limits with the user's name; Close takes the handle."""
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = _lift()
    ctx = bpy.context
    ML.remove(sc, it)
    MW.W.update(lift="", load=ld.name)
    assert bpy.ops.fresing.multi_new() == {"FINISHED"}
    it = MW.the_lift(sc)
    assert it is not None and [r.crane for r in it.cranes] == ["West", "East"]
    assert {h.crane for h in it.holds} == {"West", "East"}                      # each point on its nearest crane
    p0 = it.holds[0].point
    other = next(r.crane for r in it.cranes if r.crane != it.holds[0].crane)
    assert bpy.ops.fresing.multi_hold(point=p0, crane=other) == {"FINISHED"}
    assert it.holds[0].crane == other
    assert bpy.ops.fresing.multi_holds_auto() == {"FINISHED"}
    assert it.holds[0].crane != other
    f = ctx.window_manager.fresing_multi_window
    f.recipe, f.lift_by, f.dx, f.dy, f.set_down = "TANDEM", 1.5, 0.0, 3.0, 0.5
    assert bpy.ops.fresing.multi_recipe() == {"FINISHED"}
    assert [p.name for _i, p in MW.shown_poses(it)] == ["Lift", "Travel", "Set down"]
    t0 = time.perf_counter()
    assert bpy.ops.fresing.multi_window_propose() == {"FINISHED"}
    print(f"\nPropose from the page: {time.perf_counter() - t0:.2f} s")
    assert ML.master_of(sc, it) is not None and MW.events_of(it)
    assert bpy.ops.fresing.multi_offer(by="A. Planner") == {"FINISHED"}
    assert all(r.limit == 75.0 and r.limit_by == "A. Planner" for r in it.cranes)
    assert it.plumb_limit == 2.0 and it.plumb_by == "A. Planner"
    with pytest.raises(RuntimeError, match="never by the app"):                # never entered by nobody
        bpy.ops.fresing.multi_offer(by=" ")
    # a fourth crane: refused in words (three are enough, the lead's answer to Q6)
    from fresing_render.blender import lifting
    plan = lifting.plan(sc)
    names = [c.name for c in plan.cranes]
    with pytest.raises(Exception) as e:
        ML.add(sc, ld, list(plan.cranes) * 2)
    assert "4 hooks" in str(e.value) and "statics cannot say" in str(e.value)
    assert [c.name for c in plan.cranes] == names
    # Close: the handle goes (the lift stays)
    MW.ghost(sc, it)
    assert bpy.ops.fresing.multi_window_close() == {"FINISHED"}
    assert not [o for o in bpy.data.objects if o.name.startswith(MW.GHOST)]
    assert MW.the_lift(sc) is not None
