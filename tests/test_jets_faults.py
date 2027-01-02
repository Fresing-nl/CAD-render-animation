"""Sprays water (task 0898c): what an independent tester broke, each fault as a test that failed before it was put right.

    ~/venv/bin/python -m pytest -q tests/test_jets_faults.py
"""

SECS = 212      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import test_jets_independent as T  # noqa: E402
from fresing_render.blender import animation, jets as F, joints, logic, machining  # noqa: E402
from fresing_render.core import jets as J  # noqa: E402

addon = T.addon                                                   # (the fixture that registers the app)
SPLIT_FROM = "test_jets_independent"


def data(scene, key, role):
    ob = F._find(scene, key, role)
    return T._data(ob) if ob is not None and len(ob.data.vertices) else None


def water(scene, key):
    """(the jet's own drops, fine, splash), places."""
    d = data(scene, key, "drops")
    if d is None:
        return (np.zeros((0, 3)),) * 3
    P, tone = d["position"], d["fr_tone"]
    live = tone[:, 1] > 0
    return tuple(P[live & (np.abs(tone[:, 0] - c) < 0.5)] for c in range(3))


def nozzle(scene, kind="HOSE", at=(0, 0, 2.0), way=(1, 0, 0.3)):
    x, y, z = at
    n = T._box("NOZ", (x - 0.3, y - 0.05, z - 0.05), (x - 0.01, y + 0.05, z + 0.05))
    return F.add(scene, n, kind, at=at, way=way)


def film(scene, seconds, *steps):
    a = scene.fresing.animations.add()
    a.name, a.tail = "Film", 0.5
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for kind, start, dur, values in steps:
        T.X._block(a, kind, start, dur, **values)
    it = F.items(scene)[0]                                        # (a film is as long as its last step)
    T.X._block(a, "JET", seconds - 0.6, 0.1, jet=it.key, jet_do="SWING", jet_turn=it.turn, jet_rise=it.rise)
    animation.bake(scene, a)
    return a


@pytest.mark.parametrize("kind", ["HOSE", "MONITOR", "CONE"])
def test_a_roof_over_the_water_is_no_ground(kind):
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (90, 60, 0))
    it = nozzle(scene, kind, way=(1, 0, 0.0))
    free = [len(w) for w in water(scene, it.key)]
    T._box("ROOF", (-30, -20, 6), (90, 20, 6.1))
    F.sync(scene)
    under = [len(w) for w in water(scene, it.key)]
    assert min(under[0], under[2]) > 0 and under[0] > 0.9 * free[0] and under[1] > 0.7 * free[1]


def test_a_copied_scene_has_its_own_water():
    scene = T._new()
    it = nozzle(scene)
    name = it.nozzle.name
    n = len(water(scene, it.key)[0])
    bpy.ops.scene.new(type="FULL_COPY")
    copy = bpy.context.scene
    assert copy != scene
    F.sync(copy)
    a, b = F.items(scene)[0], F.items(copy)[0]
    assert a.nozzle is not None and a.nozzle.name == name and b.nozzle is not None and b.nozzle != a.nozzle
    assert not {o.name for o in F._drawn(scene)} & {o.name for o in F._drawn(copy)}
    assert len(water(scene, a.key)[0]) == n > 50 and len(water(copy, b.key)[0]) > 50


def test_two_scenes_do_not_share_their_water():
    one = T._new()
    a = nozzle(one).key
    two = bpy.data.scenes.new("Two")
    bpy.context.window.scene = two
    b = nozzle(two, at=(100, 90, 7.0)).key
    one.frame_set(5)
    two.frame_set(5)
    assert water(one, a)[0][:, 0].max() < 60 and water(two, b)[0][:, 0].min() > 90
    F.remove(two, [F.get(two, b)])
    one.frame_set(6)
    assert len(water(one, a)[0]) > 50 and F.get(one, a).nozzle is not None


def test_what_grows_out_of_nothing_does_not_stop_the_build():
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (60, 60, 0))
    it = nozzle(scene, way=(1, 0, 0.1))
    g = T._box("GROW", (8, -3, 0), (12, 3, 5))
    for f, s in ((40, 0.0), (41, 1.0)):
        g.scale = (s,) * 3
        g.keyframe_insert("scale", frame=f)
    film(scene, 4)
    scene.frame_set(30)
    before = water(scene, it.key)[0][:, 0].max()
    scene.frame_set(100)
    assert before > 14 and water(scene, it.key)[0][:, 0].max() < 8.6
    animation.clear_keys(scene)
    g.animation_data_clear()
    g.scale = (0, 0, 0)
    bpy.context.view_layer.update()
    with pytest.raises(ValueError, match="no size"):
        F.add(scene, g, "HOSE")


@pytest.mark.parametrize("kind,high", [("MONITOR", 40), ("HOSE", 30), ("BAR", 40), ("CURTAIN", 20), ("WASH", 30), ("FOAM", 2)])
def test_water_from_high_up_comes_down(kind, high):
    scene = T._new()
    T._box("FLOOR", (-150, -150, -0.2), (150, 150, 0))
    e = np.radians(J.KINDS[kind].height if high > 2 else 75)
    it = nozzle(scene, kind, at=(0, 0, float(high)), way=(np.cos(e), 0, np.sin(e)))
    assert (F.run_of(scene, it.key).hits.age < J.NONE / 2).mean() > 0.95


def test_beyond_a_small_floor_the_water_lands_too():
    scene = T._new()
    T._box("FLOOR", (-12, -12, -0.2), (12, 12, 0))
    it = nozzle(scene, "MONITOR", way=(1, 0, 0.5))
    scene.frame_set(3)
    far = F.lands(scene, it)
    assert far is not None and far[0] > 40 and len(water(scene, it.key)[2]) > 100


@pytest.mark.parametrize("kind", ["HOSE", "MONITOR", "CONE", "MIST", "DUST", "FOAM"])
def test_the_widest_angle_is_still_water(kind):
    p = J.Paths(J.Spec(kind, 400, 6, 180.0), J.Way(np.eye(4)[None]))
    p.need(0, 0)
    assert np.isfinite(p.P).all() and np.abs(p.P).max() < 200 and p.r.wide.max() < 5


@pytest.mark.parametrize("kind", ["CONE", "MIST", "MONITOR", "DUST", "HOSE", "FOAM"])
def test_nothing_gets_through_a_wall(kind):
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (60, 60, 0))
    T._box("WALL", (5, -40, 0), (5.01, 40, 30))
    it = nozzle(scene, kind, way=(1, 0, 0.15))
    d = data(scene, it.key, "puffs")
    puffs = d["position"][d["fr_puff"][:, 1] > 0] if d is not None else np.zeros((0, 3))
    behind = [int((P[:, 0] > 5.05).sum()) for P in (*water(scene, it.key), puffs)]
    assert sum(behind) <= 2, behind


def test_in_a_small_box_the_water_stays_in_it():
    scene = T._new()
    n = T._box("NOZ", (-0.02, -0.02, 0.98), (0.02, 0.02, 1.02))
    T._box("TANK", (-0.2, -0.2, 0.8), (0.2, 0.2, 1.2))
    it = F.add(scene, n, "HOSE", at=(0.03, 0, 1.0), way=(1, 0, 0))
    jet = water(scene, it.key)[0]
    assert not len(jet) or jet[:, 0].max() < 0.5


def test_a_new_nozzle_does_not_take_over_an_old_ones_steps():
    scene = T._new()
    old = nozzle(scene).key
    film(scene, 2, ("JET", 1, 0, {"jet": old, "jet_do": "ON"}))
    animation.clear_keys(scene)
    F.remove(scene, [F.get(scene, old)])
    assert nozzle(scene, "CURTAIN").key != old


def test_hidden_things():
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (90, 60, 0))
    it = nozzle(scene, "HOSE", way=(1, 0, 0.1))
    key = it.key
    wall = T._box("WALL", (6, -3, 0), (6.2, 3, 5))
    late = T._box("LATE", (3, -3, 0), (3.2, 3, 5))
    # as the Hide and Show steps key them
    for ob, rows in ((wall, ((1, 0), (60, 1))), (late, ((1, 1), (120, 0))), (it.part, ((1, 0), (180, 1)))):
        for f, h in rows:
            ob.hide_render = ob.hide_viewport = bool(h)
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)
        for fc in machining._fcurves(ob):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    scene.frame_set(1)
    film(scene, 9)
    far = {}
    for f in (50, 110, 170, 220):
        scene.frame_set(f)
        jet = water(scene, key)[0]
        far[f] = jet[:, 0].max() if len(jet) else 0.0
    assert 5.4 < far[50] < 6.5 and far[110] > 15 and 2.5 < far[170] < 3.5 and far[220] == 0.0, far


def test_a_new_name_does_not_lose_the_wet_side():
    scene = T._model()
    cont = T.X.named(scene, "CONTAINER")
    joints.create(scene, "SLIDE", [cont], cont.matrix_world.translation.copy(), Vector((0, 1, 0)), name="Cont")
    nozzle(scene, "MONITOR", at=(24.45, 6, 1.45), way=(1, 0, 0.12))
    film(scene, 1, ("JOINT", 1, 3, {"joint": "Cont", "use_from": True, "to_dist": 2.0, "name": "c"}))

    def side():
        scene.frame_set(scene.frame_end)
        return sorted((o.name, tuple(np.round(o.matrix_world.translation, 3))) for o in F._drawn(scene) if o.parent and len(o.data.vertices))
    before = side()
    assert before
    scene.fresing.joints[0].name = "Container slides"
    scene.frame_set(20)
    assert side() == before


def test_wet_ground_comes_back_after_the_project_is_opened(tmp_path):
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (60, 60, 0))
    nozzle(scene)
    film(scene, 3)
    scene.fresing.jets.wet = False
    path = str(tmp_path / "wet.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    scene.frame_set(60)

    def wet():
        return sum(len(o.data.vertices) for o in F._drawn(scene) if o[F.DRAW].startswith("wet"))
    assert wet() == 0
    scene.fresing.jets.wet = True
    assert wet() > 100


def test_the_marks_refuse_what_is_no_number():
    for bad in ({"flow": float("inf")}, {"across": (0, 0, 0)}):
        with pytest.raises(ValueError):
            J.mark("HOSE", (0, 0, 0), (1, 0, 0), **bad)


def test_hidden_without_a_film_it_does_not_spray():
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (60, 60, 0))
    it = nozzle(scene, way=(1, 0, 0.1))
    wall = T._box("WALL", (6, -3, 0), (6.2, 3, 5))
    F.sync(scene)
    assert water(scene, it.key)[0][:, 0].max() < 6.6
    logic.set_visible_flags(wall, True)
    F.sync(scene)
    assert water(scene, it.key)[0][:, 0].max() > 15
    logic.set_visible_flags(it.part, True)
    F.sync(scene)
    assert not len(water(scene, it.key)[0])


def test_the_apps_own_vehicles_stop_the_water_and_carry_a_nozzle():
    """They are drawn as copies of shared shapes: the object itself holds next to nothing (found on 0883i's water truck)."""
    from fresing_render.blender import jets_world, vehicles
    from fresing_render.core.vehicles import spec as SP
    scene = T._new()
    T._box("FLOOR", (-60, -60, -0.2), (60, 60, 0))
    root = vehicles.add(scene, SP.new("truck"), lights=False)
    bpy.context.view_layer.update()
    got = jets_world.pieces(scene)[root]
    lo, hi = (np.array([jets_world._box(*p)[i] for p in got]) for i in (0, 1))
    assert hi.max(0)[2] - lo.min(0)[2] > 2.0
    at, way, _across, _w = F.place_on(root, "MONITOR")
    assert (at > lo.min(0) - 0.1).all() and (at < hi.max(0) + 0.1).all() and np.linalg.norm(way) == pytest.approx(1.0)
    side = float(hi.max(0)[1])
    it = nozzle(scene, "HOSE", at=(-1.0, side + 6.0, 1.0), way=(0, -1, 0.02))
    run = F.run_of(scene, it.key)
    assert np.median(run.hits.at[0][:, 1]) > 0.3                 # (a wheel, or the rail between two)
