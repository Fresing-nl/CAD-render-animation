"""Task 0833e in the app: a loader crane's two hooks (which one hangs there follows the load, or the user's pick), the CC-1600's
two ropes, and a crane from an older project that keeps its own rope."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as R  # noqa: E402

registered = R.registered


@pytest.fixture(scope="module")
def loader(registered):
    from fresing_render.blender.tour_sets import lifting_two_hooks as TS
    sc = R._new(None)
    c = TS.place(sc)
    return sc, c, TS, TS.set_up_example(sc, c)


def shown(sc, c, word):
    return sorted({o.get("fr_name", o.name) for o in sc.objects if o.type == "MESH" and word in o.get("fr_name", o.name)
                   and not o.hide_render})


def test_the_hook_follows_the_load(loader):
    from fresing_render.blender import lifting as BL, lifting_hook_choice as HC, lifting_path as LP, lifting_rig as RG
    sc, c, TS, was = loader
    assert "On" not in was[TS.LIGHT] and "rope" in was[TS.LIGHT] and "3.8 t" in was[TS.LIGHT]
    assert "Fixed" in was[TS.HEAVY] and "16 t" in was[TS.HEAVY]
    assert "crane use" in TS.summary(sc)
    assert "FIXED HOOK" in shown(sc, c, "HOOK") and "HOOK BLOCK" not in shown(sc, c, "HOOK") and "STOWED HOOK" not in shown(sc, c, "HOOK")
    ld = BL.active_load(sc)
    RG.check_hang(sc, c, ld)
    # the hoist joint stands still, whatever asks it to move
    h = BL.hook_world(sc, c)
    BL.set_values(sc, c, {"Hoist": 4000.0})
    assert np.allclose(BL.hook_world(sc, c), h, atol=1e-6)
    # a load on the hook: the hook is not changed under it
    c.hook_choice = "ROPE"
    assert HC.in_use(c) and "Set it down first" in BL.plan(sc).message
    c.hook_choice = "AUTO"
    # the lift path: the boom alone, down onto the ground 3 m aside
    pr = LP.propose(sc, point=(h[0] + 3.0, h[1] - 0.5, 0.0))
    assert pr.ok and "no rope" in BL.plan(sc).message
    # the checks along it: the line pull is grey with its reason
    rows = {r.id: r for r in LP.checks_for(sc, c, ld).at(BL.values(sc, c))} if hasattr(LP, "checks_for") else {}
    if rows:
        assert rows["C10"].status == "not_checked" and "not on the rope" in rows["C10"].words
    # set down: the light box gets the rope's hook again
    RG.set_down(sc, ld, c)
    light = next(x for x in BL.plan(sc).loads if x.name == TS.LIGHT)
    assert HC.follow(sc, c, light).startswith("Hook on the rope") and not HC.in_use(c)
    assert "HOOK BLOCK" in shown(sc, c, "HOOK") and "FIXED HOOK" not in shown(sc, c, "HOOK") and "STOWED HOOK" in shown(sc, c, "HOOK")
    from fresing_render.blender import lifting_rope as RP
    assert not RP.rope_object(c).hide_render and "2 falls" in RP.check(sc, c, 0.5)
    # the pick stays, whatever the load
    c.hook_choice = "FIXED"
    assert HC.in_use(c) and HC.follow(sc, c, light) == ""
    c.hook_choice = "ROPE"
    assert not HC.in_use(c)
    c.hook_choice = "AUTO"                              # (by the active load: the 5 t box)
    assert HC.in_use(c)


def test_two_ropes_are_drawn_and_wind(registered):
    from fresing_render.blender import lifting as BL, lifting_rope as RP
    sc = R._new(None)
    c = BL.place(bpy.context, os.path.join(R.DATA, "lifting", "CC-1600"), (0, 0, 0), 0.0)
    ropes = RP.rope_objects(c)
    assert len(ropes) == 2 and RP.falls_drawn(sc, c) == 52
    msg = RP.check(sc, c, 1.0)
    assert "52 falls on 2 ropes" in msg and "26.0" in msg
    # one drum joint turns both winches; every rope hangs on the same joints
    assert len({tuple(sorted(m.object.name for m in o.modifiers if m.type == "HOOK")) for o in ropes}) == 1


def test_a_crane_from_an_older_project_keeps_its_rope(registered):
    from fresing_render.blender import lifting as BL, lifting_rope as RP
    sc = R._new(None)
    c = BL.place(bpy.context, os.path.join(R.DATA, "lifting", "AT-100"), (0, 0, 0), 0.0)
    assert BL.old_rope(c) == ""
    old = next(h for h, kg in BL.OLD_ROPES.items() if kg == 1.0)
    c.rig_hash = old                                     # as it was placed with 0.2.656
    assert BL.rig_changed(c) == "" and "place it again" in BL.old_rope(c)
    ld = BL.new_box(sc, (2, 2, 1), 5.0, location=(9.0, 0.0, 0.0))
    a = BL.hook_to(sc, c, BL.above_load(sc, ld), ld)
    assert a.ok, a.reason
    lp = BL.line_pull(sc, c, 6000.0)
    assert lp.value is None and "fewer falls" in lp.message
    n = len(c.rope_objects)
    with pytest.raises(ValueError, match="place it again"):
        RP.reeve(sc, c)
    assert len(c.rope_objects) == n
