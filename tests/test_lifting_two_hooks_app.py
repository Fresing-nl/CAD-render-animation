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
    assert c.hook_choice == "FIXED"                      # the row shows the hook that hangs there, not the refused one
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


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester found (task 0833e)

@pytest.fixture()
def alone(registered):
    from fresing_render.blender import lifting as BL
    sc = R._new(None)
    return sc, BL.place(bpy.context, os.path.join(R.DATA, "lifting", "KB-50"), (0, 0, 0), 0.0)


def test_a_refused_move_changes_no_hook(alone):
    from fresing_render.blender import lifting as BL, lifting_hook_choice as HC
    sc, c = alone
    heavy = BL.new_box(sc, (1.5, 1.5, 1.0), 5.0, location=(0.0, 6.8, 0.0), name="Heavy")
    a = BL.hook_to(sc, c, BL.above_load(sc, heavy), heavy)
    assert a.ok and HC.in_use(c)
    # a light load out of reach: refused, and the hook that hung there still does
    far = BL.new_box(sc, (1, 1, 1), 1.0, location=(70.0, 0.0, 0.0), name="Far")
    b = BL.hook_to(sc, c, BL.above_load(sc, far), far)
    assert not b.ok and HC.in_use(c)
    # … the same with the button
    BL.plan(sc).load_index = [ld.name for ld in BL.plan(sc).loads].index("Far")
    try:
        said = bpy.ops.fresing.lifting_hook_above()
    except RuntimeError:
        said = {"CANCELLED"}
    assert said == {"CANCELLED"} and HC.in_use(c)


def test_a_load_just_under_the_plate_counts_its_gear(alone):
    from fresing_render.blender import lifting as BL, lifting_hook_choice as HC
    sc, c = alone
    most = HC.wll_kg(c, HC.blocks(c)[0]) / 1000.0
    under = BL.new_box(sc, (1, 1, 1), 0.997 * most, location=(0.0, 6.8, 0.0), name="Just under")
    assert HC.wanted(sc, c, under)
    light = BL.new_box(sc, (1, 1, 1), 0.93 * most, location=(3.0, 6.8, 0.0), name="Lighter")
    assert not HC.wanted(sc, c, light)


def test_restore_removed_parts_leaves_one_hook(alone):
    from fresing_render.blender import lifting_hook_choice as HC, lifting_path as LP
    sc, c = alone
    c.hook_choice = "FIXED"
    assert HC.in_use(c)
    bpy.ops.fresing.restore_excluded()
    assert "FIXED HOOK" in shown(sc, c, "HOOK")
    assert not [n for n in shown(sc, c, "HOOK") if n.startswith(("HOOK BLOCK", "STOWED"))]
    # the lift's live numbers hang on the hook in use
    assert str(LP._hook_part(sc, c).get("fr_name", "")).startswith("FIXED HOOK")


def test_with_no_clearance_the_fixed_hook_never_dips():
    """KB-100, pick and set-down on the ground, clearance 0: the way in pieces went 86 mm under both."""
    import json

    from fresing_render.core import lifting_path as P, lifting_reach as LR
    with open(os.path.join(R.DATA, "lifting", "KB-100", "KB-100.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    b = data["hook_blocks"][1]
    for j in data["rig"]["joints"]:
        if j["name"] == "Hoist":
            j["limits"] = [b["hoist"], b["hoist"]]
    rig = LR.Rig(data)
    start = dict(next(p["values"] for p in data["rig"]["poses"] if p["name"] == "Working"), Hoist=b["hoist"])
    A, B = np.array([-489.0, -18471.0, 0.0]), np.array([-1123.0, 7553.0, 0.0])
    a = LR.hook_to(rig, A, start)
    assert a.ok, a.reason
    pr = P.propose(rig, data, dict(start, **a.values), B, clearance_mm=0.0)
    assert pr.ok, pr.reason
    q, low = dict(start, **a.values), 1e9
    for st in pr.steps:
        old = dict(q)
        q.update(st.values)
        for f in np.linspace(0.0, 1.0, 9):
            low = min(low, rig.hook({k: old.get(k, 0.0) + (q[k] - old.get(k, 0.0)) * f for k in q})[2])
    assert low > -5.0 and np.allclose(rig.hook(q), B, atol=2.0)


def test_a_lift_with_several_cranes_knows_the_fixed_hook(registered):
    """The plan's hook is the one that hangs there; a share too big for the hook on the rope is said at Propose."""
    import math

    from fresing_render.blender import lifting as BL, lifting_hook_choice as HC, lifting_multi as ML, lifting_rig as RG
    from fresing_render.core import lifting_multi as MM
    from mathutils import Vector
    sc = R._new(None)
    BL.place(bpy.context, os.path.join(R.DATA, "lifting", "KB-200"), (-5, -9, 0), math.radians(90), "West")
    BL.place(bpy.context, os.path.join(R.DATA, "lifting", "AT-100"), (6, -10, 0), 0.0, "East")
    a, b = BL.plan(sc).cranes[0], BL.plan(sc).cranes[1]
    for c in (a, b):
        BL.apply_pose(sc, c, "Set up")
    ld = BL.new_box(sc, (9, 0.6, 1.0), 50.0, location=(0, 0, 0), name="Beam")
    bpy.context.view_layer.update()
    for x in (-4.0, 4.0):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = ML.add(sc, ld, [a, b], "Tandem")
    ML.hold(it, ld.points[0].name, "West")
    ML.hold(it, ld.points[1].name, "East")
    gaps = {}
    for pick in ("ROPE", "FIXED"):
        a.hook_choice = pick
        assert HC.in_use(a) == (pick == "FIXED")
        lift = ML.core_lift(sc, it, with_motions=False)
        pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0, 2.0), set_down=0.5))
        said = [w for w in pr.notes if "pick Fixed" in w]
        assert (len(said) == 1 and "19 t" in said[0]) if pick == "ROPE" else not said
        lift = ML.core_lift(sc, it)
        ML.lead_motions.find(sc, it.master).position = 50.0
        for _ in range(2):
            bpy.context.view_layer.update()
        gaps[pick] = BL.hook_world(sc, a)[2] - lift.moment(50.0).hooks["West"][2]
    assert abs(gaps["FIXED"] - gaps["ROPE"]) < 0.01, gaps             # (0.55 m apart before)
