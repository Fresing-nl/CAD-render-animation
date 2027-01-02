"""0858h · Geometry, landed pile and yoke, deck motion, two land cranes and the plan PDF."""

SECS = 72      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

from fresing_render.core import lifting_foundation as F

bpy = pytest.importorskip("bpy")

from mathutils import Vector  # noqa: E402
from test_gear_window import registered  # noqa: E402,F401
from fresing_render.blender import (deck_example, lead_motions, lifting, lifting_foundation as B,  # noqa: E402
                                    lifting_plan, lifting_rig, swing, workspaces)


def fresh():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    return sc


def test_shell_and_flange_first_moments():
    p = F.Pile(5, .04, 55, 0, .18)
    tube = math.pi*(2.5**2-2.46**2)*55
    flange = math.pi*(2.46**2-(2.46-.325)**2)*.18
    assert p.weight() == pytest.approx((7850*(tube+flange), (27.5*tube+54.91*flange)/(tube+flange)))
    plain = F.Pile(5, .04, 55, 1, 0)
    assert plain.weight()[1] < 27.5
    with pytest.raises(ValueError, match="flange"):
        F.Move(plain, F.tool("flange", "M"))
    assert F.Move(plain, F.tool("internal", "M")).pose(100) == (0., 12., -25., 0.)


@pytest.mark.parametrize("size,d", [("S", 2.), ("M", 6.), ("L", 10.)])
def test_six_sizes_and_moving_parts(size, d):
    from fresing_render.lifting_model import foundation as model
    p = F.Pile(d, .008*d, d*9, .1*d, .03*d)
    for k in F.KINDS:
        t = F.tool(k, size)
        assert t.mass > 0 and t.capacity > 0 and "sample" in t.line()
    for k in ("internal", "flange", "yoke"):
        move = F.Move(p, F.tool(k, size), 4*d, 2*d)
        g = model.build(move)
        if move.tp:
            assert 0. < move.slide < F.tp_weight(p)[1][0]
            assert g["Slide"].drive["x"](100) == pytest.approx(move.slide)
            assert move.pose(100)[2] == pytest.approx(5*d)
        else:
            assert g["Shoe 0"].drive["x"](0) < g["Shoe 0"].drive["x"](5)
            assert g["Saddle"].drive["Y"](0) == pytest.approx(math.pi/2)
            assert g["Gate 1"].drive["Z"](75) == 0
            tyres = [v for k, v in g.items() if k.startswith("Tyre ")]
            assert len(tyres) == 8 and all(v.drive["Y"](100) < 0 for v in tyres)


def test_seat_at_original_heel_after_cursor_moved():
    sc = fresh()
    sc.cursor.location = (10, 4, 1)
    bpy.ops.fresing.foundation(heading=.65)
    body = lifting.active_load(sc).carrier
    head = body.children[0]
    with pytest.raises(RuntimeError, match="Seabed"):
        bpy.ops.fresing.foundation(kind="yoke", seat=True)
    lead_motions.apply(sc, sc.fresing.lead_motions[0], 100.)
    bpy.context.view_layer.update()
    sc.cursor.location = (0, 0, 0)
    assert bpy.ops.fresing.foundation(kind="yoke", seat=True) == {"FINISHED"}
    assert head.hide_render and head.hide_viewport
    lead_motions.apply(sc, sc.fresing.lead_motions[1], 100.)
    bpy.context.view_layer.update()
    ld = lifting.active_load(sc)
    assert "Slide along" in B.report(sc, ld)
    assert (body.matrix_world @ Vector((0, 0, 50))-ld.carrier.matrix_world.translation).length < .001
    lead_motions.apply(sc, sc.fresing.lead_motions[0], 0.)
    bpy.context.view_layer.update()
    assert not head.hide_render and not head.hide_viewport
    assert ld.carrier.hide_render
    from fresing_render.blender import animation
    animation.bake(sc, sc.fresing.animations[-1])
    sc.frame_set(sc.frame_end)
    assert head.hide_render and not ld.carrier.hide_render
    assert (body.matrix_world @ Vector((0, 0, 50))-ld.carrier.matrix_world.translation).length < .001


def test_land_pair_and_plan(tmp_path):
    sc = fresh()
    for x, y in ((-.75, -7.78), (1.5, -6.02)):
        lifting.place(bpy.context, deck_example.item("pedestal"), (x, y, 0), math.pi/2)
        bpy.context.view_layer.update()
    pair = list(lifting.plan(sc).cranes)
    move = F.Move(F.Pile(1.4, .011, 6., .1, .055), F.tool("flange", "S"), 5., 4.)
    with pytest.raises(ValueError, match="two different"):
        B.create(sc, move, [pair[0], pair[0]])
    for c in pair:
        swing.crane_hoist(sc, c).swing = "CALM"
    with pytest.raises(ValueError, match="Load swings"):
        B.create(sc, move, pair)
    for c in pair:
        swing.crane_hoist(sc, c).swing = "NONE"
    lead, parts = B.create(sc, move, pair)
    ld = lifting.active_load(sc)
    assert lifting.load_parts(ld) == [parts["Load"]]
    assert lifting_rig.rigging_mass(ld) == 9000
    for pct in (0, 21.3, 44, 49.6, 66, 75, 88, 100):
        lead_motions.apply(sc, lead, pct)
        bpy.context.view_layer.update()
        for crane, y in zip(pair, (-.78, .78)):
            assert np.linalg.norm(lifting.hook_world(sc, crane)-move.hook(pct)-[0, y, .442]) < .002
    sheet = lifting_plan.info(sc, pair[0], ld, "end")
    assert sheet.sample and any("55489.091 N each" in line for line in sheet.notes)
    extra = [r for r in sheet.rows if r.id.startswith("foundation_")]
    assert len(extra) == 4 and all(r.status == F.C.NOT_CHECKED for r in extra)
    path = tmp_path / "lift.pdf"
    lifting_plan.write_pdf(sc, str(path), with_picture=False)
    assert path.read_bytes().startswith(b"%PDF")
    ld.mass_t = 3
    assert "Hook " not in B.report(sc, ld)


def test_tour_pile_and_tool_on_the_big_crane():
    from fresing_render.blender import animation
    from fresing_render.blender.tour_sets import foundation
    sc = fresh()
    foundation.example(sc)
    load = lifting.active_load(sc)
    move = B.job(load)
    assert move.pile.length == 30
    crane, = lifting.plan(sc).cranes
    assert "CC-1600" in lifting.path_of(crane)
    assert load.mass_t == pytest.approx(84.511956, abs=.00001)
    assert lifting_rig.rigging_mass(load) == 9000
    animation.bake(sc, sc.fresing.animations[-1])
    for frame in range(sc.frame_start, sc.frame_end+1):
        sc.frame_set(frame)
        pct = 100*(frame-sc.frame_start)/(sc.frame_end-sc.frame_start)
        assert np.linalg.norm(lifting.hook_world(sc, crane)-move.hook(pct)) < .002, frame
    assert "Hook 917039.026 N · hinge 0.000 N" in foundation.check_foundation(sc)
    assert load.carrier.matrix_world.translation.z == pytest.approx(-18.)


def test_deck_animation():
    from fresing_render.pccheck.lines.lifting import lifting_foundation
    assert "hinge 0.000 N" in lifting_foundation(None)
    # The tour's typed values go through single-precision operator fields on the way back in.
    from fresing_render.blender import animation
    sc = bpy.context.scene
    animation.clear_keys(sc)
    lead_motions.apply(sc, sc.fresing.lead_motions[0], 100.)
    bpy.context.view_layer.update()
    body = lifting.active_load(sc).carrier
    assert bpy.ops.fresing.foundation(kind="yoke", hooks="ONE", seat=True, size="S", diameter=1.4, wall=.011,
                                      length=6, taper=.1, flange=.055, depth=5, reach=4) == {"FINISHED"}
    lead_motions.apply(sc, sc.fresing.lead_motions[-1], 100.)
    bpy.context.view_layer.update()
    piece = lifting.active_load(sc)
    assert (body.matrix_world @ Vector((0, 0, 6))-piece.carrier.matrix_world.translation).length < .001
    assert "sea and winch" in B.report(sc, piece)


def test_forms_and_planning_notice(monkeypatch):
    from test_form_window import Rec, seed
    from fresing_render.blender import form_window
    fresh()
    bpy.ops.fresing.foundation()
    for name in ("fresing.foundation", "fresing.foundation_sheet"):
        seed(form_window, name)
        rec = Rec()
        assert form_window.draw_form(rec, bpy.context, name)
        if name == "fresing.foundation":
            assert any("own weight counts on the hook" in kw.get("text", "")
                       for fn, _, kw in rec.log if fn == "label")
    monkeypatch.setattr(lifting, "understood", lambda: False)
    assert not bpy.ops.fresing.foundation.poll()
    assert not bpy.ops.fresing.foundation_sheet.poll()
