"""Task 0866b (review 0865a, finding 2): the ground lies at the machine's real lowest point – not under the box of a part
that is turned – and a background that stands stays where it is until it is picked again or fitted to the model."""

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Euler, Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, surroundings, vehicle_rig, world  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def _step(name):
    return os.path.join(HERE, "data", name)


@pytest.fixture(autouse=True)
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _import(name):
    assert bpy.ops.fresing.import_step(filepath=_step(name), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def _vehicle(name="test_car.step", body="Body"):
    sc = _import(name)
    part = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == body)
    rig = vehicle_rig.pick_body(sc, [part])
    return sc, vehicle_rig.set_up(sc, rig.top, rig=rig)


def _low(parts):
    """The lowest point of the parts, every point asked."""
    bpy.context.view_layer.update()
    low = math.inf
    for ob in parts:
        co = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        M = np.array(ob.matrix_world, float)
        low = min(low, float((co.reshape(-1, 3) @ M[2, :3] + M[2, 3]).min()))
    return low


def _gap(sc):
    return _low(list(build.iter_parts(sc))) - surroundings.root_object().location.z


@pytest.mark.parametrize("name,body", [("test_car.step", "Body"), ("test_truck.step", "Cab")])
def test_no_air_under_the_tyres(name, body):
    sc, rig = _vehicle(name, body)
    for d in (0.0, 0.25, 2.0, 20.0):
        rig.forward = d
        for bg in ("QUAY", "SKY", "FACTORY"):
            sc.fresing.background = bg
            assert abs(_gap(sc)) < 5e-4, (d, bg)


def test_a_setting_never_moves_the_quay_and_the_button_does():
    sc, rig = _vehicle()
    s = sc.fresing
    s.background, s.env_look = "QUAY", "REAL"
    root = surroundings.root_object()
    before = tuple(root.location)
    rig.forward = 20.0
    bpy.context.view_layer.update()
    keys = set()
    for change in (("env_things", 61), ("env_detail", "DETAILED"), ("env_look", "PLAIN"), ("env_things", 0)):
        setattr(s, *change)
        root = surroundings.root_object()
        keys.add(root["fr_key"])
        assert np.allclose(root.location, before, atol=1e-6), change
    assert len(keys) >= 3, "the quay was not made again: nothing tested"
    s.floor_offset = 0.1                                   # the user's own gap still counts
    assert abs(root.location.z - (before[2] - 0.1)) < 1e-6
    s.floor_offset = 0.0
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert abs(root.location.x - before[0] - 20.0) < 0.05 and abs(_gap(sc)) < 5e-4
    s.background = "SKY"
    rig.forward = 0.0
    s.background = "QUAY"                                  # picked again: worked out again
    assert abs(surroundings.root_object().location.x - before[0]) < 0.05


def test_a_model_that_comes_in_with_a_change_leaves_the_hall_and_says_when_it_sticks_out():
    sc = _import("test_crane_a.step")
    s = sc.fresing
    s.background = "WAREHOUSE"
    root = surroundings.root_object()
    before, old = tuple(root.location), root["fr_models"]
    _import("test_car.step")
    new = [r for r in build.model_roots(sc)][-1]
    new.location.x += 200.0
    bpy.context.view_layer.update()
    root["fr_models"] = old                                # as if the setting changed before the import was seen
    s.env_detail = "DETAILED" if s.env_detail == "SIMPLE" else "SIMPLE"
    assert np.allclose(surroundings.root_object().location, before, atol=1e-6)
    assert surroundings.misfit(sc)
    s.env_floor = "CLEAN" if s.env_floor == "USED" else "USED"
    s.env_detail = "DETAILED" if s.env_detail == "SIMPLE" else "SIMPLE"
    assert surroundings.misfit(sc), "the note went although nothing was fitted"
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert not surroundings.misfit(sc)


def test_after_build_and_after_save_and_open(tmp_path):
    """A built film's ground is laid at its first frame: a tyre of flat faces differs by 0.6 mm from frame to frame."""
    sc, rig = _vehicle()
    s = sc.fresing
    from fresing_render.blender import animation
    a = sc.fresing.animations.add()
    a.name = "Drive"
    rolls = [j.name for k, j in vehicle_rig.joints_of(sc, rig).items() if k.endswith(".roll")]
    for name in rolls:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.speed_rpm = "MOTOR", name, 0.0, 1.0, "LINEAR", 50.0
    animation.bake(sc, a)
    sc.frame_set(9)
    bpy.context.view_layer.update()
    assert len(rolls) == 4 and build.world_bounds(list(build.iter_parts(sc)))[0][2] < _low(build.iter_parts(sc)) - 0.03
    s.background = "QUAY"
    assert abs(_gap(sc)) < 1e-3
    place = tuple(surroundings.root_object().location)
    path = str(tmp_path / "car.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    world.apply(sc, sc.fresing)
    assert np.allclose(surroundings.root_object().location, place, atol=1e-6)
    assert abs(_gap(sc)) < 1e-3
    sc.fresing.background = "FACTORY"
    assert abs(_gap(sc)) < 1e-3


def test_an_older_project_does_not_jump(tmp_path):
    """Its ground was laid 14 cm too low: it opens so and a setting leaves it so; the button puts it right."""
    sc, rig = _vehicle()
    s = sc.fresing
    s.background = "QUAY"
    root = surroundings.root_object()
    mn = list(root["fr_min"])
    root["fr_min"] = [mn[0], mn[1], mn[2] - 0.14]
    root.location.z -= 0.14
    z = root.location.z
    path = str(tmp_path / "old.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    world.apply(sc, sc.fresing)
    assert abs(surroundings.root_object().location.z - z) < 1e-6
    sc.fresing.env_things = 30
    assert abs(surroundings.root_object().location.z - z) < 1e-6
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert abs(_gap(sc)) < 5e-4


def test_a_boom_and_a_drum_lowest_by_their_points():
    sc = _import("test_crane_a.step")
    top = build.model_roots(sc)[0]
    for angle in (0.2, 0.7, 1.3, math.pi / 2):
        top.rotation_mode = "XYZ"
        top.rotation_euler = (angle, 0.3 * angle, 0.4)
        bpy.context.view_layer.update()
        parts = list(build.iter_parts(sc))
        assert abs(surroundings._model_box(sc)[0][2] - _low(parts)) < 2e-5
        assert build.world_bounds(parts)[0][2] < _low(parts) - 1e-3 or angle == math.pi / 2


def _shape(rng, i):
    n = int(rng.integers(4, 60))
    co = rng.normal(size=(n, 3)) * rng.uniform(0.01, 3.0, 3)
    me = bpy.data.meshes.new(f"shape {i}")
    me.from_pydata(co.tolist(), [], [])
    return me


def test_random_parts_against_every_point():
    rng = np.random.default_rng(866)
    col = bpy.context.scene.collection
    meshes = [_shape(rng, i) for i in range(12)]
    obs = []
    for i in range(60):
        ob = bpy.data.objects.new(f"p{i}", meshes[i % 12])
        col.objects.link(ob)
        obs.append(ob)
    for trial in range(60):
        for ob in obs:
            how = rng.integers(0, 4)
            turn = (Euler(rng.uniform(-4, 4, 3)) if how == 0 else Euler((0, 0, float(rng.uniform(-4, 4)))) if how == 1
                    else Euler([float(v) * math.pi / 2 for v in rng.integers(0, 4, 3)]) if how == 2
                    else Euler(rng.uniform(-1e-6, 1e-6, 3))).to_matrix().to_4x4()
            ob.matrix_world = (Matrix.Translation(rng.uniform(-5, 5, 3)) @ turn
                               @ Matrix.Diagonal((*rng.choice([1.0, -1.0, 0.5, 2.0], 3), 1.0)))
        bpy.context.view_layer.update()
        some = [obs[i] for i in rng.permutation(60)[: int(rng.integers(1, 60))]]
        lo, hi = surroundings._box_on_lowest(some)
        lo0, hi0 = build.world_bounds(some)
        assert abs(lo[2] - _low(some)) < 3e-5, trial
        assert np.allclose(hi, hi0, atol=1e-9) and np.allclose(lo[:2], lo0[:2], atol=1e-9), "only the lowest z differs"


def test_a_part_with_a_modifier_is_read_as_drawn():
    me = bpy.data.meshes.new("stick")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new("stick", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("more", "ARRAY")
    m.count = 3
    ob.rotation_euler = (0.0, math.radians(30), 0.0)       # the far end of the third one is the lowest
    bpy.context.view_layer.update()
    assert abs(surroundings._box_on_lowest([ob])[0][2] + 1.5) < 1e-4
    assert build.world_bounds([ob])[0][2] <= -1.5 + 1e-4


def test_only_the_parts_that_could_be_lowest_are_read(monkeypatch):
    """The cost on a big model: a thousand turned parts, and only the few near the ground have their points read."""
    me = _shape(np.random.default_rng(1), 0)
    obs = []
    for i in range(1000):
        ob = bpy.data.objects.new(f"b{i}", me.copy())
        ob.location = (0, 0, 20.0 * i)
        ob.rotation_euler = (0.5, 0.3, 0.1 * i)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    bpy.context.view_layer.update()
    read = []
    real = surroundings._mesh_points
    monkeypatch.setattr(surroundings, "_mesh_points", lambda m: read.append(m.name) or real(m))
    z = surroundings._box_on_lowest(obs)[0][2]
    assert len(read) <= 2 and abs(z - _low(obs)) < 1e-5


def test_the_stamp_of_the_models_decides(monkeypatch):
    sc = _import("test_crane_a.step")
    sc.fresing.background = "SKY"
    root = surroundings.root_object()
    kind, now = root["fr_kind"], root["fr_models"]
    assert surroundings._stands(root, kind, now) is not None
    assert surroundings._stands(root, "QUAY", now) is None                        # another background picked
    assert surroundings._stands(root, kind, json.dumps([])) is None               # the model went
    assert surroundings._stands(root, kind, now.replace("[[\"", "[[\"X")) is None  # another one
    assert surroundings._stands(None, kind, now) is None
