"""The user's own model on a trailer, in Blender (task 0884k): put on, over the axles, tied down, turned round, taken off, saved.
Blender as a module (no window). The model: the test machine (tests/data/test_machine.step)."""

SECS = 137      # until a run has recorded it (task 1022)

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, place, on_trailer as VL, vehicles, workspaces  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(name="test_truck.step", turn=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    root = build.model_roots(scene)[0]
    scene.fresing.vehicle_load.tonnes = 8.0                                   # (drawn solid: its shapes weigh 420 t)
    if turn:
        place.move(scene, [root], Matrix.Translation((7, -3, 0.4)) @ Matrix.Rotation(turn, 4, "Z"))
        bpy.context.view_layer.update()
    return scene, root


def world(scene, root):
    bpy.context.view_layer.update()
    return {o.name: np.array(logic.world(o)) for o in [root, *root.children_recursive]}


def far(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def stands(scene, root):
    """The model in its trailer's own axes: (its box there, the layout)."""
    t = VL.on(root)
    lay = VL._layout(vehicles.spec(t))
    got = VL._on_bed(scene, root, t, lay)
    return got, lay


@pytest.mark.parametrize("turn", [0.0, 0.7, math.pi / 2])
def test_put_on_and_taken_off_again(turn):
    scene, root = fresh(turn=turn)
    home = world(scene, root)
    size = VL.reading(scene, root).size
    offers = VL.which(scene, root)
    assert 1 <= len(offers) <= 3 and VL.offers(scene, root)[2] is offers
    text = VL.put_on(scene, root, offers[0])
    assert VL.name_of(root) in text
    now = world(scene, root)
    moved = now[root.name][:3, 3] - home[root.name][:3, 3]
    assert np.abs(moved[:2]).max() < 1e-4 and moved[2] > .2                  # only lifted: the trailer went under it
    got, lay = stands(scene, root)
    assert np.allclose(got.size, size, atol=2e-3) and abs(got.lo[2]) < 2e-3   # its lowest point on the bed
    assert abs(got.lo[1] + got.hi[1]) < 2e-3                                  # in the middle
    assert got.hi[0] < .03 + lay.slack[0] and -got.lo[0] < lay.lies_on().length + lay.behind + .03
    n = lay.L.size(lay.load_v())[0]
    assert abs(got.cog + n / 2) < abs((got.lo[0] + got.hi[0]) / 2 - got.cog) + .03
    t = VL.on(root)
    truck = t[VL.TRUCK]
    assert vehicles.is_vehicle(truck) and len([o for o in t.children if VL.TIES in o]) == 1
    # the trailer moves: the model and its straps go along
    before = world(scene, root)
    D = Matrix.Translation((3, 2, 0)) @ Matrix.Rotation(.4, 4, "Z")
    t.matrix_world = D @ t.matrix_world
    after = world(scene, root)
    assert far({k: np.array(D) @ m for k, m in before.items()}, after) < 1e-4
    VL.take_off(scene, root)
    assert far(home, world(scene, root)) < 1e-4
    assert not vehicles.vehicles(scene) and VL.TEXT not in root and build.held_on(root) is None
    assert not [o for o in bpy.data.objects if VL.TIES in o]


def test_turned_round_and_back():
    scene, root = fresh(turn=.3)
    home = world(scene, root)
    VL.put_on(scene, root, VL.which(scene, root)[0])
    a, _ = stands(scene, root)
    fwd = lambda: np.array(VL.on(root).matrix_world)[:2, 0] @ np.array(root.matrix_world)[:2, 0]      # noqa: E731
    f0 = fwd()
    VL.turn(scene, root)
    b, lay = stands(scene, root)
    assert fwd() == pytest.approx(-f0, abs=1e-4)
    assert np.allclose(a.size, b.size, atol=2e-3) and abs(b.lo[2]) < 2e-3 and abs(b.lo[1] + b.hi[1]) < 2e-3
    assert VL.kept(root)["turned"] and len(vehicles.vehicles(scene)) == 2
    VL.take_off(scene, root)
    assert far(home, world(scene, root)) < 1e-4


def test_on_a_trailer_that_is_there():
    scene, root = fresh()
    home = world(scene, root)
    sp = V.new(V.spec.design("semi_low_ramps").kind, design="semi_low_ramps", load="none")
    t = vehicles.add(scene, sp, at=(20, 5, 0), heading=1.1)
    at = np.array(t.matrix_world)
    text = vehicles.spec(t)
    VL.put_on(scene, root, trailer=t)
    got, lay = stands(scene, root)
    assert np.allclose(at, np.array(t.matrix_world)) and abs(got.lo[2]) < 2e-3 and abs(got.lo[1] + got.hi[1]) < 2e-3
    assert got.hi[0] < .5 and vehicles.spec(t)["load"] == "own"
    with pytest.raises(VL.LoadError, match="trailer"):
        VL.put_on(scene, t, trailer=t)
    VL.take_off(scene, root)
    assert far(home, world(scene, root)) < 1e-4 and vehicles.is_vehicle(t) and vehicles.spec(t)["load"] == text["load"]
    small = vehicles.add(scene, V.new(V.spec.design("trailer_car_flat").kind, design="trailer_car_flat"), at=(-20, 0, 0))
    scene.fresing.vehicle_load.tonnes = 30
    with pytest.raises(VL.LoadError, match="fit"):
        VL.put_on(scene, root, trailer=small)
    assert far(home, world(scene, root)) < 1e-4 and VL.TEXT not in root


@pytest.mark.parametrize("how", ["straps", "chains", "net", "cover"])
def test_tied_down_round_the_real_shape(how):
    scene, root = fresh()
    VL.put_on(scene, root, VL.which(scene, root)[0])
    VL.tie(scene, root, how)
    plan = VL.plan(scene, root)
    got, _lay = stands(scene, root)
    assert plan
    for what, pts in plan:
        if what in ("strap", "chain") and len(pts) > 3:
            S = got.section(-pts[0][0])
            P = np.array(pts)[:, 1:]
            if len(S) >= 3:                                              # nothing of the model stands out through it
                a, b = P[:-1], P[1:]
                for s in S[S[:, 1] > .1]:
                    side = (b - a)[:, 0] * (s[1] - a[:, 1]) - (b - a)[:, 1] * (s[0] - a[:, 0])
                    assert (side > -2e-3).all(), (how, pts[0], s)
    tie = next(o for o in VL.on(root).children if VL.TIES in o)
    assert 100 < len(tie.data.polygons) <= 9000
    VL.tie(scene, root, "none")
    assert not [o for o in VL.on(root).children if VL.TIES in o]


def test_a_machine_drawn_solid_asks_for_its_weight():
    scene, root = fresh()
    scene.fresing.vehicle_load.tonnes = 0
    with pytest.raises(RuntimeError, match="type its real weight"):
        bpy.ops.fresing.load_which(model=root.name)
    assert VL.offers(scene, root)[2] == []


def test_the_choices_are_the_cores_and_the_shapes_are_read_at_first_use():
    from fresing_render.core.vehicles import loads
    assert [i for i, _n in VL.HOWS] == [i for i, *_ in loads.HOWS_SEEN]
    import subprocess
    import sys
    code = ("import sys; sys.path.insert(0, %r); import bpy; from fresing_render.blender import on_trailer, ops_vehicle_loads, ui_vehicle_loads; "
            "print('LOADED', 'fresing_render.core.vehicles' in sys.modules)" % os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert "LOADED False" in out.stdout, out.stdout + out.stderr[-500:]


def test_the_buttons_and_a_save(tmp_path):
    scene, root = fresh()
    bpy.context.view_layer.objects.active = root
    home = world(scene, root)
    assert bpy.ops.fresing.load_which(model=root.name) == {"FINISHED"}
    assert bpy.ops.fresing.load_put(model=root.name, index=0) == {"FINISHED"}
    on = world(scene, root)
    assert bpy.ops.fresing.load_tie(model=root.name, how="straps") == {"FINISHED"}
    path = str(tmp_path / "load.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    root = VL.loaded(scene)[0]
    assert far(on, world(scene, root)) < 1e-5 and VL.kept(root)["how"] == "straps"
    assert bpy.ops.fresing.load_turn(model=root.name) == {"FINISHED"}
    assert bpy.ops.fresing.load_off(model=root.name) == {"FINISHED"}
    assert far(home, world(scene, root)) < 1e-4
    vehicles_left = vehicles.vehicles(scene)
    assert not vehicles_left
    VL.put_on(scene, root, VL.which(scene, root)[0])                      # its trailer deleted by hand: said, and it can come off
    vehicles.remove(scene, VL.on(root))
    assert VL.on(root) is None
    with pytest.raises(VL.LoadError, match="no longer"):
        VL.tie(scene, root)
    VL.take_off(scene, root)
    assert far(home, world(scene, root)) < 1e-4
