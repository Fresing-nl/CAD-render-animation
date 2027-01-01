"""0890f – ramps, legs, gangways, cranes, hatches and handling a loaded deck."""

SECS = 141      # until a run has recorded it (task 1022)

import math

import bpy
import numpy as np
import pytest
from mathutils import Vector
from test_ship_does import box, look, places, steps
from test_ship_scene import app, scene                                 # noqa: F401  (its set-up)

from fresing_render.blender import animation, boats as BB, ship_example as X, ship_moves as S, ship_ways as W

SPLIT_FROM = "test_ship_scene"


def test_roll_on(scene):
    it = W.put(bpy.context, "car_carrier")
    vans = X.vans(bpy.context, it, many=2)
    W.roll_on(bpy.context, it)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    root = it.top
    ramp = S.parts(root)["ramp_3"]
    look(scene, 1)
    assert box(ramp)[1][2] > 6                                          # folded up
    quay = max(v.co.z for v in bpy.data.objects["Quay"].data.vertices) + bpy.data.objects["Quay"].location.z
    for f in np.linspace(302, got["frames"], 14).astype(int):
        look(scene, f)
        assert abs(box(ramp)[0][2] - quay) < .06, f                     # its end stays on the quay
        dg = bpy.context.evaluated_depsgraph_get()
        for v in vans:
            p = v.matrix_world.translation
            hit, loc, *_ = scene.ray_cast(dg, p + Vector((0, 0, .12)), Vector((0, 0, -1)), distance=3)
            assert hit and abs(p.z - loc.z) < .05, (f, v.name)
    for v in vans:                                                     # inside
        assert box(v, root)[0][0] > S.layout(root).size().stern + 15


def test_no_ship_does_what_she_has_no_part_for(scene):
    it = W.put(bpy.context, "bulk_carrier")
    for fn in (W.legs_down, W.gangway_out, W.pipe_out, W.float_on):
        with pytest.raises(ValueError) as e:
            fn(scene, it)
        assert str(e.value)[0].isupper() and len(str(e.value)) > 15
    with pytest.raises(ValueError, match="ramp"):
        W.roll_on(bpy.context, it)
    assert not scene.fresing.animations or not len(animation.active(scene).blocks)


def test_legs_gangway_cranes_and_hatches(scene):
    it = W.put(bpy.context, "wind_installer")
    W.legs_down(scene, it, air=8.0)
    got = X.built(bpy.context)
    assert not got["warnings"]
    look(scene, got["frames"])
    legs = [o for n, o in S.parts(it.top).items() if n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    assert abs(it.top.matrix_world.translation.z - 8) < .01 and len(legs) == 4
    assert all(abs(box(o)[0][2] + 35) < .05 for o in legs)               # on a seabed 35 m deep
    BB.remove(scene, it.top)
    scene.fresing.big_ships.clear()
    scene.fresing.animations.clear()

    it = W.put(bpy.context, "service_ship")
    W.gangway_out(scene, it)
    it.top.rotation_euler.z = .1
    bpy.context.view_layer.update()
    b = W.add_step(scene, it, "SINK", 12, start=10.0, down=.8, heel=2.0)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    nodes = list(next(w for w in S.works(it.top) if w.kind == "gangway").values)
    tip = np.array(S.gangway_tip(it.top, nodes)) - np.array(S.moves(it.top)[nodes[2]][0])
    goal, moved = np.array(it.gangway_to.matrix_world.translation), []
    for f in range(260, 540, 20):
        look(scene, f)
        moved.append(it.top.matrix_world.translation.z)
        assert np.abs(np.array(S.parts(it.top)[nodes[2]].matrix_world @ Vector(tip)) - goal).max() < .02, f
    assert np.ptp(moved) > .2 and b == 2


def test_a_ship_on_the_waves_and_the_sums_when_it_is_saved_and_opened(scene, tmp_path):
    it, load = X.float_on(bpy.context, sea=True)
    got = X.built(bpy.context)
    assert not got["warnings"], got["warnings"]
    n = got["frames"]
    seen = []
    for f in range(n - 200, n, 10):
        look(scene, f)
        seen.append((it.top.matrix_world.to_euler().x, load.matrix_world.translation.z))
    look(scene, n // 2)
    was = places(scene)
    file = str(tmp_path / "ship.blend")
    bpy.ops.wm.save_as_mainfile(filepath=file)
    bpy.ops.wm.open_mainfile(filepath=file)
    sc = bpy.context.scene
    look(sc, n // 2)
    now = places(sc)
    for name in ("Pontoon", "Tug 1", "Tug 4"):
        assert np.abs(now[name] - was[name]).max() < 1e-3
    assert S.active(sc).load.name == "Pontoon"
    animation.clear_keys(sc)
    look(sc, 1)
    assert abs(S.active(sc).top.matrix_world.translation.z) < 1e-4 and math.isfinite(sum(a for a, _b in seen))


def test_remove_takes_all_that_is_hers(scene):
    it, load = X.float_on(bpy.context)
    before = {o.name for o in scene.objects}
    X.built(bpy.context)
    W.remove(scene, it)
    left = {o.name for o in scene.objects} - {"FR lamp eye"}               # (shared by all lamps of the project)
    assert left == {load.name, *(o.name for o in load.children_recursive)} and len(before) > len(left)
    assert not len(scene.fresing.big_ships)


def test_another_name_goes_on_to_her_steps(scene):
    it, _load = X.float_on(bpy.context)
    it.name = "Atlas"
    assert {b.ship_of for b in steps(scene)} == {"Atlas"}


def test_a_load_that_lies_too_close_for_the_tugs_is_said(scene):
    it, load = X.float_on(bpy.context, aboard=False)
    load.location.y = -(S.layout(it.top).beam / 2 + 15)
    animation.active(scene).blocks.clear()
    bpy.context.view_layer.update()
    W.float_on(scene, it)
    got = X.built(bpy.context)
    assert any("no room" in w for w in got["warnings"]), got["warnings"]


def test_a_refused_roll_on_leaves_the_ship_her_ramp_and_the_animation_as_they_were(scene):
    """Eight vans are selected and five fit: her choices, her ramp and the steps are the old ones."""
    from fresing_render.blender import boats as BB
    it = W.put(bpy.context, "car_carrier")
    X.film(scene, "Roll on")
    X.vans(bpy.context, it, many=8)
    was = BB.spec(it.top), {n: np.array(o.matrix_world) for n, o in S.parts(it.top).items()}, len(steps(scene)), len(scene.fresing.drives)
    with pytest.raises(ValueError, match="Only . of the 8 fit"):
        W.roll_on(bpy.context, it)
    bpy.context.view_layer.update()
    now = {n: np.array(o.matrix_world) for n, o in S.parts(it.top).items()}
    assert BB.spec(it.top) == was[0] and now.keys() == was[1].keys() and (len(steps(scene)), len(scene.fresing.drives)) == was[2:]
    assert max(np.abs(now[n] - was[1][n]).max() for n in now) < 1e-4


def test_timber_typed_higher_lifts_a_load_that_stands_on_it_with_what_stands_on_the_load(scene):
    it, load = X.float_on(bpy.context, tugs=0)
    crate = X._box(scene, "Crate", (2, 2, 2), tuple(load.matrix_world.translation + Vector((0, 0, 7.0))), (1, 1, 1, 1))
    bpy.context.view_layer.update()
    z = load.matrix_world.translation.z
    it.crib = 1.5
    X.built(bpy.context)
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert load.matrix_world.translation.z == pytest.approx(z + .9, abs=.01) and crate.matrix_world.translation.z == pytest.approx(z + 7.9, abs=.01)


def test_feet_that_hang_deeper_than_the_seabed_are_said(scene):
    it = W.put(bpy.context, "wind_installer")
    it.bed = 5.0
    W.legs_down(scene, it)
    assert any("feet hang" in w for w in X.built(bpy.context)["warnings"])
