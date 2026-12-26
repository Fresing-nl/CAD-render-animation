"""Task 0490 (0483 B7 rows 1–4, 7, 8, 10–12, 20): the hung load stays above the ground. Above the load leaves room for
the rigging and is measured from where the load rests; Hang on the hook refuses a load that would hang in the ground
(or in a surface) and a hook that is not over the load; Set down puts the load on what is under it; a load in the
ground is a red row (panel, plan sheet); every Lifting message shows on the row next to its button; the set-down
marker; the words. On the lifting sample (the pump skid), the 20 ft container and a box on a raised surface.
Blender as a Python module."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402

registered = T.registered                     # the module fixture (register once, read_homefile at the end)


def _mods():
    from fresing_render.blender import lifting as BL, lifting_path as LP, lifting_rig as RG
    return BL, RG, LP


def _container(sc, legs=5.0):
    BL, RG, _LP = _mods()
    from fresing_render.blender import build, logic
    part = next(o for o in logic.descendants(build.model_roots(sc)[0])
                if o.get(build.PROP_NAME) == "20 FT CONTAINER.ASM")
    ld = BL.new_load(sc, [part], "Container")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 12.0, "DRAWING"
    assert RG.find_named(sc, ld) == 4
    ld.leg_length = legs
    return ld


def _bed(sc, at=(4.0, -4.5), size=(2.4, 2.0), height=1.2):
    """A raised surface: a plain block (a truck bed) the load stands on."""
    me = bpy.data.meshes.new("Truck bed")
    x, y = size[0] / 2, size[1] / 2
    vs = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, height), (x, -y, height), (x, y, height),
          (-x, y, height)]
    me.from_pydata(vs, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.update()
    ob = bpy.data.objects.new("Truck bed", me)
    ob.location = (at[0], at[1], 0.0)
    sc.collection.objects.link(ob)
    T._update()
    return ob


def _box_on_bed(sc, bed, height=1.2):
    BL, RG, _LP = _mods()
    from mathutils import Vector
    ld = BL.new_box(sc, (1.2, 0.8, 0.6), 1.0, location=(bed.location.x, bed.location.y, height), name="Crate")
    T._update()
    for x, y in ((0.6, 0.4), (-0.6, 0.4), (-0.6, -0.4), (0.6, -0.4)):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, y, 0.6))))
    ld.leg_length = 1.5
    return ld


def _hang_above(sc, c, ld):
    BL, RG, _LP = _mods()
    a = BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True), ld)
    assert a.ok, a.reason
    T._update()
    h = RG.hang(sc, c, ld)
    T._update()
    return h


# ---------------------------------------------------------------------------------------------------------------------
# row 1: Above the load + Hang, the ground and surfaces

def test_the_skid_above_the_load_then_hung_hangs_the_clearance_above_the_ground():
    BL, RG, LP = _mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    assert abs(RG.ground_gap(sc, ld)["gap"]) <= RG.GROUND_TOL          # it stands on the floor
    old = BL.above_load(sc, ld)                                        # the old point: top + clearance only
    assert BL.hook_to(sc, c, old, ld).ok
    with pytest.raises(ValueError, match=r"would hang 1\.\d\d m into the ground: hoist the hook up"):
        RG.hang(sc, c, ld)                                             # B7 row 1 (task 0813: the links count too: 0.28 m lower)
    assert ld.rig_state == "NONE"
    h_rig, how = RG.rigging_height(sc, c, ld)
    assert 1.5 < h_rig < 4.0 and how == "the rigging as it hangs"
    p = BL.above_load(sc, ld, rigging=True)
    assert p[2] == pytest.approx(old[2] + h_rig, abs=1e-6)
    _hang_above(sc, c, ld)
    g = RG.ground_gap(sc, ld)
    assert g["what"] == "the ground"
    assert 0.5 * ld.clearance < g["gap"] <= ld.clearance + 0.05       # the clearance, less the tilt's drop
    assert LP.ground_row(sc, ld, force=True) is None
    # once hung, Above the load still measures from where the skid rests (B7 row 1, H2: the hook only went up)
    assert np.allclose(BL.above_load(sc, ld, rigging=True), p, atol=2e-3)
    # the capacities and forces of 0483 section 3 are as before: the check of the hang still holds
    assert RG.check_hang(sc).startswith("Pump skid on AT-40")


def test_a_hook_not_over_the_load_is_refused_in_words():
    BL, RG, _LP = _mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    p = BL.above_load(sc, ld, rigging=True) + np.array([5.0, 0.0, 0.0])
    assert BL.hook_to(sc, c, p, ld).ok
    with pytest.raises(ValueError, match="move the hook over the load first"):
        RG.hang(sc, c, ld)
    assert ld.rig_state == "NONE"


def test_lowered_into_the_ground_is_a_red_row_and_set_down_puts_it_on_the_ground():
    BL, RG, LP = _mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    _hang_above(sc, c, ld)
    hook = BL.hook_world(sc, c)
    assert BL.hook_to(sc, c, hook - np.array([0.0, 0.0, 3.0]), ld).ok
    T._update()
    row = LP.ground_row(sc, ld, force=True)
    assert row is not None and row.status == "red" and "into the ground" in row.words
    LP.forget()
    rows = LP.live_rows(sc, c, ld, force=True)
    assert any(r.id == LP.GROUND for r in rows)
    # the plan sheet (the pose shown) has the red row
    from fresing_render.blender import lifting_zones as LZ
    html = open(LZ.plan_sheet(sc, path=f"{T.OUT}/ground_sheet.html"), encoding="utf-8").read()
    assert "Load above the ground" in html
    # Set down: the hook goes up until it stands on the floor
    words = RG.set_down(sc, ld)
    T._update()
    assert "went up" in words and ld.rig_state == "DOWN"
    assert abs(RG.ground_gap(sc, ld)["gap"]) <= RG.GROUND_TOL
    assert LP.ground_row(sc, ld, force=True) is None


def test_the_container_short_legs_are_said_next_to_the_hang_button_and_long_legs_hang_it_clear():
    BL, RG, _LP = _mods()
    sc = T._new()
    c = T._crane(sc, "AT-100", (8.5, 12.0, 0.0))
    ld = _container(sc, legs=3.0)
    BL.plan(sc).load_index = list(BL.plan(sc).loads).index(ld)
    assert BL.hook_to(sc, c, BL.above_load(sc, ld, rigging=True), ld).ok
    assert bpy.ops.fresing.lifting_hang() == {"CANCELLED"}
    said = BL.said(sc, "rig")
    assert "too short" in said and BL.said_warns(sc)                  # B7 row 2: next to Hang on the hook
    assert BL.said(sc, "main") == "" and BL.said(sc, "hook") == ""
    ld.leg_length = 5.0
    assert bpy.ops.fresing.lifting_hook_above() == {"FINISHED"}
    assert "Rigging" in BL.said(sc, "hook") and "clearance" in BL.said(sc, "hook")
    assert bpy.ops.fresing.lifting_hang() == {"FINISHED"}
    T._update()
    assert "hangs on the hook" in BL.said(sc, "rig") and "above the ground" in BL.said(sc, "rig")
    g = RG.ground_gap(sc, ld)
    assert g["gap"] > 0.5
    assert bpy.ops.fresing.lifting_set_down() == {"FINISHED"}
    T._update()
    assert "set down on the ground" in BL.said(sc, "rig")
    assert abs(RG.ground_gap(sc, ld)["gap"]) <= RG.GROUND_TOL          # B7 row 1: not left 27 m up


def test_a_box_on_a_raised_surface_hangs_above_it_and_is_set_down_on_it():
    BL, RG, LP = _mods()
    sc = T._new()
    c = T._crane(sc)
    bed = _bed(sc)
    ld = _box_on_bed(sc, bed)
    g0 = RG.ground_gap(sc, ld)
    assert g0["what"] == "Truck bed" and abs(g0["gap"]) <= RG.GROUND_TOL
    # the hook too low: into the bed – refused, naming it
    a = BL.hook_to(sc, c, BL.above_load(sc, ld), ld)
    assert a.ok, a.reason
    ld.leg_length = 2.0                    # (task 0813: under the links)
    with pytest.raises(ValueError, match="into Truck bed|into the part Truck bed"):
        RG.hang(sc, c, ld)
    ld.leg_length = 1.5
    _hang_above(sc, c, ld)
    g = RG.ground_gap(sc, ld)
    assert g["what"] == "Truck bed" and g["gap"] >= 0.5 * ld.clearance       # the lowest point above the surface
    hook = BL.hook_world(sc, c)
    assert BL.hook_to(sc, c, hook - np.array([0.0, 0.0, ld.clearance + 0.3]), ld).ok
    T._update()
    assert RG.ground_gap(sc, ld)["gap"] < -0.2
    assert "Truck bed" in RG.ground_problem(sc, ld)
    RG.set_down(sc, ld)
    T._update()
    g = RG.ground_gap(sc, ld)
    assert g["what"] == "Truck bed" and abs(g["gap"]) <= RG.GROUND_TOL


# ---------------------------------------------------------------------------------------------------------------------
# rows 3, 4: messages on their rows, the set-down marker

def test_each_message_goes_to_the_row_of_its_button():
    BL, _RG, _LP = _mods()
    sc = T._new(None)
    BL.say(sc, "Lift path: something", "path")
    assert BL.said(sc, "path") == "Lift path: something" and BL.said(sc, "rig") == ""
    BL.plan(sc).message = "Checked along 'Lift': worst green"          # written without say: by its words
    assert BL.said(sc, "path").startswith("Checked along")
    BL.plan(sc).message = "Plan sheet: 3 pages"
    assert BL.said(sc, "plan") and not BL.said(sc, "main")
    BL.plan(sc).message = "Placed AT-40."
    assert BL.said(sc, "equip")
    BL.plan(sc).message = "Something else."
    assert BL.said(sc, "main") == "Something else."
    BL.plan(sc).message = ""
    assert not any(BL.said(sc, w) for w in BL.PLACES)


def test_the_set_down_point_has_a_marker():
    BL, _RG, LP = _mods()
    sc = T._new(None)
    assert LP.set_down_marker(sc) is None
    LP.set_point(sc, (3.0, -2.0, 0.0))
    m = LP.set_down_marker(sc)
    assert m["point"] == pytest.approx((3.0, -2.0, 0.0))
    r = [math.hypot(p[0] - 3.0, p[1] + 2.0) for p in m["ring"]]
    assert min(r) == pytest.approx(LP.MARK_R) and max(r) == pytest.approx(LP.MARK_R)
    assert m["post"][1][2] == pytest.approx(1.5)


# ---------------------------------------------------------------------------------------------------------------------
# words: rows 7, 8, 12, 20

def test_the_words():
    BL, RG, _LP = _mods()
    from fresing_render.blender import props, ui_lifting as U
    g = RG.gear("builtin:CH8-4L-13")
    assert U.gear_label(g) == f"Chain 4-leg, {g.wll / 1000:g} t per leg"                          # row 8
    sh = RG.gear("builtin:SH-4.75")
    if sh is not None:
        assert "per leg" not in U.gear_label(sh)
    assert "rigging" in bpy.ops.fresing.lifting_hook_above.get_rna_type().description              # row 1
    assert "in the finished video" in props.FRLifting.bl_rna.properties["data_box"].description     # row 12
    sc = T._new(None)
    c = BL.place(bpy.context, T.os.path.join(T.DATA, "lifting", "AT-40"), (0.0, 0.0, 0.0), 0.0)
    from fresing_render.blender.ops_lifting_rig import FRESING_OT_lifting_reeve
    tip = FRESING_OT_lifting_reeve.description(bpy.context, None)                                  # row 10
    assert f"on the {c.name}" in tip and "AT-100" not in tip
    assert U.sample_words([c.name]).startswith(f"The {c.name} in this plan is a SAMPLE – not for real lifts")  # row 7
