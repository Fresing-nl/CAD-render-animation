"""0890f – independent checks of roll-on, legs, deck equipment, sea level and Undo."""

SECS = 143      # until a run has recorded it (task 1022)

import math

import bpy
import numpy as np
import pytest
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from test_ship_does_tester import (
    block, box, changed, hull, largest_jump, look, part_of_step, places, ship, solid, steps, through, whole,
)
from test_ship_scene import app, scene                                 # noqa: F401  (its set-up)

from fresing_render.blender import animation, ship_example as X, ship_moves as S, ship_ways as W

SPLIT_FROM = "test_ship_scene"


def test_two_vans_drive_aboard_a_ship_that_lies_turned(scene):
    it = W.put(bpy.context, "car_carrier", at=(300, -200, 0), heading=math.radians(37))
    vans = X.vans(bpy.context, it, many=2)
    W.roll_on(bpy.context, it)
    got = X.built(bpy.context)
    assert not got["warnings"]
    look(got["frames"])
    deck = S.layout(it.top).size()
    for v in vans:
        lo, hi = box(v, it.top)
        assert lo[0] > deck.stern + 15 and abs(lo[1] + hi[1]) / 2 < S.layout(it.top).beam / 2 - 2


def test_a_transporter_that_rolls_on_stays_in_her(scene):
    """0889's transporter drives from the ramp straight across the car deck, out through her side and ends in the water."""
    from fresing_render.blender import transporter as T
    it = W.put(bpy.context, "car_carrier")
    van = X.vans(bpy.context, it, many=1)[0]
    at = van.matrix_world.translation - Vector((3, 3, 0))
    for o in whole(van):
        bpy.data.objects.remove(o)
    t = T.add(scene, at=tuple(at), heading=math.radians(45), lines=6)
    bpy.context.view_layer.update()
    t.top.select_set(True)
    W.roll_on(bpy.context, it)
    look(X.built(bpy.context)["frames"])
    lo, hi = box(t.top, it.top)
    half = S.layout(it.top).beam / 2
    assert lo[1] > -half and hi[1] < half and lo[2] > 4, (lo.round(1), hi.round(1))


def test_more_cars_than_fit_do_not_end_in_one_another(scene):
    it = W.put(bpy.context, "car_carrier")
    vans = X.vans(bpy.context, it, many=8)
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        return
    got = X.built(bpy.context)
    look(got["frames"])
    B = [box(v, it.top) for v in vans]
    into = [(i, j) for i in range(8) for j in range(i + 1, 8) if (B[i][0] < B[j][1] - .05).all() and (B[j][0] < B[i][1] - .05).all()]
    assert not into or got["warnings"], into


def test_a_refused_roll_on_leaves_the_ramp_as_it_was(scene):
    """A roll-on ship with a stern ramp: refused, and her ramp hangs down in the project without a step to undo."""
    it = W.put(bpy.context, "roro")
    X.vans(bpy.context, it, many=1)
    was = places(scene)
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        assert not changed(was, places(scene))


def test_a_van_with_nothing_under_it_stands_on_the_car_deck_at_the_end_or_it_is_said(scene):
    it = W.put(bpy.context, "car_carrier")
    van = X.vans(bpy.context, it, many=1)[0]
    bpy.data.objects.remove(bpy.data.objects["Quay"])
    bpy.context.view_layer.update()
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        return
    got = X.built(bpy.context)
    look(got["frames"])
    p = van.matrix_world.translation
    hit, at, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), p + Vector((0, 0, 3)), Vector((0, 0, -1)), distance=9)
    low = box(van)[0][2]
    inside = through(van, hull(it), it.top)
    assert not inside or got["warnings"], f"the van ends {low:.1f} m over the water, in the deck: {inside}"


# ------------------------------------------------------------------------------------------------- legs, gangway, parts

def test_legs_down_and_up_again(scene):
    it = ship("wind_installer")
    it.bed = 40
    W.legs_down(scene, it)
    W.legs_down(scene, it, air=0)
    got = X.built(bpy.context)
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    assert not got["warnings"] and largest_jump([it.top, *legs], got["frames"], 3) < .3
    look(part_of_step(scene, 0)[1])
    assert abs(it.top.matrix_world.translation.z - 8) < .02 and all(abs(box(o)[0][2] + 40) < .05 for o in legs)
    look(got["frames"])
    assert abs(it.top.matrix_world.translation.z) < .02


def test_a_ship_that_stands_on_her_legs_does_not_push_them_through_the_seabed(scene):
    it = ship("wind_installer")
    it.bed = 40
    W.legs_down(scene, it)
    W.add_step(scene, it, "SINK", 10.0, down=1.0, heel=5.0)
    got = X.built(bpy.context)
    look(got["frames"])
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    assert got["warnings"] or min(box(o)[0][2] for o in legs) > -40.1


def test_legs_that_are_too_short_go_down_as_far_as_it_says(scene):
    it = ship("wind_installer")
    it.bed = 90
    W.legs_down(scene, it)
    got = X.built(bpy.context)
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    look(1)
    was = box(legs[0])[0][2]
    look(got["frames"])
    assert any("end over the seabed" in w for w in got["warnings"]) and box(legs[0])[0][2] < was - 40


def test_a_gangway_follows_a_spot_that_moves_or_says_so(scene):
    it = ship("service_ship")
    W.gangway_out(scene, it)
    spot = it.gangway_to
    for f, up in ((1, 0.0), (400, 4.0)):
        spot.location.z += up
        spot.keyframe_insert("location", frame=f)
    look(1)
    got = X.built(bpy.context)
    nodes = list(next(w for w in S.works(it.top) if w.kind == "gangway").values)
    tip = Vector(S.gangway_tip(it.top, nodes)) - Vector(S.moves(it.top)[nodes[2]][0])
    look(500)
    off = (S.parts(it.top)[nodes[2]].matrix_world @ tip - spot.matrix_world.translation).length
    assert off < .1 or got["warnings"], f"{off:.1f} m from the spot, and nothing is said"


def test_every_part_goes_to_work_and_back(scene):
    it = ship("bulk_carrier")
    for w in S.works(it.top):
        if w.kind in ("legs", "gangway"):
            continue
        a = animation.active(scene)
        if a is not None:
            a.blocks.clear()
        for share in (50, 100, 0):
            W.add_step(scene, it, "PART", 4.0, part=w.title, share=share)
        got = X.built(bpy.context)
        mine = [S.parts(it.top)[n] for n in w.values]
        look(1)
        was = [np.array(o.matrix_world) for o in mine]
        look(200)
        assert max(np.abs(np.array(o.matrix_world) - m).max() for o, m in zip(mine, was)) > .3, w.title
        look(got["frames"])
        assert max(np.abs(np.array(o.matrix_world) - m).max() for o, m in zip(mine, was)) < 1e-3 and not got["warnings"], w.title


def test_folding_hatch_covers_do_not_open_through_the_booms_that_lie_over_them(scene):
    from fresing_render.blender import boats as BB
    it = ship("heavy_lift")
    BB.change(scene, it.top, deck_cover="lift")
    W.hatches_open(scene, it)
    got = X.built(bpy.context)
    look(got["frames"])
    P = S.parts(it.top)
    booms = [o for n, o in P.items() if "crane_boom" in n]
    root = np.linalg.inv(np.array(it.top.matrix_world))
    into = []
    for n, o in P.items():
        if n.startswith("hatch_") and len(o.data.vertices):
            V, F = solid([o], root)
            tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
            into += [(n, b.name) for b in booms if tree.overlap(BVHTree.FromPolygons(*(q.tolist() for q in solid([b], root))))]
    assert booms and (not into or got["warnings"]), into


# ------------------------------------------------------------------------------------------------- the sea, and many objects

def test_a_ship_that_does_not_lie_at_the_level_of_the_sea_is_said(scene):
    from fresing_render.blender import float_example
    it, _load = X.float_on(bpy.context, aboard=False, tugs=0)
    float_example.sea(scene, 3.0, level=4.0, still=True)
    bpy.context.view_layer.update()
    got = X.built(bpy.context)
    look(1)
    assert got["warnings"] or abs(it.top.matrix_world.translation.z - 4) < .5


def test_build_goes_over_a_project_with_many_objects_once_not_once_for_each(scene):
    """3,000 loose things: 2 s, 6,000: 9 s on the 4-core test machine."""
    from fresing_render.blender import tree_maps
    X.float_on(bpy.context, tugs=0)
    made = []
    for many in (0, 200):
        for i in range(many):
            o = bpy.data.objects.new(f"Loose {i}", bpy.data.meshes["Pontoon post"])
            o.location = (300 + i, 0, 5)
            scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        was = tree_maps.SCANS[0]
        X.built(bpy.context)
        made.append(tree_maps.SCANS[0] - was)
    assert made[1] < made[0] + 20, made


def test_undo_takes_a_ready_move_back(scene):
    bpy.ops.fresing.big_ship_add(design="heavy_transport")
    load = block(scene, (20, 10, 10), (0, -90, -3))
    for o in bpy.context.selected_objects:
        o.select_set(False)
    load.select_set(True)
    bpy.context.view_layer.objects.active = load
    assert bpy.ops.fresing.big_ship_load() == {"FINISHED"}
    bpy.ops.ed.undo_push(message="before")
    was = places(bpy.context.scene)
    assert bpy.ops.fresing.big_ship_way(what="ON") == {"FINISHED"}
    bpy.ops.ed.undo_push(message="float on")
    assert len(steps(bpy.context.scene)) == 3
    bpy.ops.ed.undo()
    assert not changed(was, places(bpy.context.scene)) and not steps(bpy.context.scene)
    assert Matrix(bpy.data.objects["Block"].matrix_world).translation.y == pytest.approx(-90)
