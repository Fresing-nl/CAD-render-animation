"""Task 0904d: what moves on railway tracks (``blender/rail_points.py``) – blades, levers, lanterns, turntables: that they move as keyed, through the
app's own joints too, that nothing gets lost by a save, a load or an undo.

    ~/venv/bin/python -m pytest -q tests/test_rail_points_scene.py
"""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import rail_nets as R  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import joints as J  # noqa: E402
from fresing_render.blender import rail_points as RP  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_strands as ST  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy.context.scene


def simple(stands=(0, 0), type_="nl_main", use="side", long=70.0):
    return N.Net("NL", (N.Track("a", ((0, 0), (long, 0)), use=use, type=type_), N.Track("b", ((60, 9),), start="w1", use=use, type=type_)),
                 (N.Points("w1", "1:9", "a", 20.0, set=stands),))


def points(ob) -> np.ndarray:
    """Where its points are now, in the world."""
    bpy.context.view_layer.update()
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(e.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def attr(ob, name) -> np.ndarray:
    a = ob.data.attributes[name].data
    v = np.empty(len(a) * 3, np.float32)
    a.foreach_get("vector", v)
    return v.reshape(-1, 3)


def test_blades_go_over_as_keyed(scene):
    w = rails.put(scene, simple())
    ob = RP.find(scene, "w1")
    zero = points(ob)
    go = attr(ob, RP.GO)
    assert 0.09 < np.linalg.norm(go, axis=1).max() < 0.20
    RP.set_at(scene, "w1", 0, 1.0)
    np.testing.assert_allclose(points(ob), zero + go, atol=2e-5)
    assert RP.stand(scene) == {("w1", 0): 1.0}
    # its drawn blades are the ones a wheel was tested against (tests/test_rail_strands.py)
    q = ST.strands(w).moving["w1", 0][0]
    tip = q.p[0]
    assert np.linalg.norm(zero - tip, axis=1).min() < 0.03
    assert RP.key(scene, "w1", 0, [(10, 0.0), (20, 1.0)]) == 2
    at = []
    for f in (1, 10, 15, 20, 40):
        scene.frame_set(f)
        k = np.linalg.norm(go, axis=1).argmax()
        at.append(float((points(ob)[k] - zero[k]) @ go[k] / (go[k] @ go[k])))
    np.testing.assert_allclose(at, (0, 0, 0.5, 1, 1), atol=1e-3)
    RP.key(scene, "w1", 0, [(5, 1.0)])                        # other keys take their place
    assert len(RP._curve(ob, RP.AT).keyframe_points) == 1


def test_a_lever_and_a_lantern_turn_with_them(scene):
    rails.put(scene, simple(type_="nl_yard_timber", use="yard"))
    rails.set_points(scene, "w1", drive="machine", lantern=False)
    was = len(RP.find(scene, "w1").data.vertices)
    c = rails.set_points(scene, "w1", drive="hand", lantern=True)
    assert (c.drive, c.lantern) == ("hand", True) and rails.points(scene, "w1") == c
    ob = RP.find(scene, "w1")
    assert len(ob.data.vertices) > was
    turn = np.linalg.norm(attr(ob, RP.TURN), axis=1)
    assert {round(math.degrees(v)) for v in np.unique(turn.round(4))} == {0, 90, 116}
    a = points(ob)
    RP.set_at(scene, "w1", 0, 1.0)
    b = points(ob)
    k = a[:, 2] > 0.75                                       # the lever's grip and the lantern's roof
    lever = turn > 1.8
    assert k.any() and np.linalg.norm(a - b, axis=1)[lever].max() > 1.5          # the grip swings over
    pin = attr(ob, RP.PIN)[lever][0] + np.array(ob.location)
    np.testing.assert_allclose(np.linalg.norm((a - pin)[lever], axis=1), np.linalg.norm((b - pin)[lever], axis=1), atol=1e-4)
    with pytest.raises(ValueError):
        rails.set_points(scene, "w1", drive="magic")
    rails.set_points(scene, "w1", drive=None, lantern=None)
    assert rails.collection(scene)[rails.POINTS] == "{}"


def test_the_apps_own_joint_moves_a_turnout(scene):
    rails.put(scene, simple())
    ob = RP.find(scene, "w1")
    zero, go = points(ob), attr(ob, RP.GO)
    j = RP.joint(scene, "w1")
    assert RP.joint(scene, "w1").name == j.name and j.kind == "SLIDE" and len(scene.fresing.joints) == 1
    assert (j.slide_min, j.slide_max) == (0.0, pytest.approx(RP.FULL))
    np.testing.assert_allclose(points(ob), zero, atol=1e-6)
    J.set_value(j, 0.05)
    np.testing.assert_allclose(points(ob), zero + 0.5 * go, atol=2e-5)
    assert RP.value(scene, "w1") == pytest.approx(0.5)
    RP.set_at(scene, "w1", 0, 1.0)
    assert J.get_value(j) == pytest.approx(RP.FULL)
    RP.key(scene, "w1", 0, [(1, 0.0), (11, 1.0)])
    scene.frame_set(6)
    np.testing.assert_allclose(points(ob), zero + 0.5 * go, atol=2e-5)
    rails.put(scene, None)
    assert not scene.fresing.joints and not [o for o in bpy.data.objects if o.get("fr_joint")]


@pytest.mark.parametrize("row", ("turntable", "traverser"))
def test_a_bridge_takes_along_what_stands_on_it(scene, row):
    w = rails.put(scene, R.table(row, 5))
    ob = RP.find(scene, "d1")
    where = RP.places(ob)
    assert len(where) == 5 and where[0] == 0.0
    mesh = bpy.data.meshes.new("wagon")
    wagon = bpy.data.objects.new("wagon", mesh)
    scene.collection.objects.link(wagon)
    port = lambda k: w.tracks[f"d1/{k}"]                      # noqa: E731

    def place(k, share):
        return port(k).at(np.array([share * port(k).length])).mid[0]
    wagon.location = place(0, 0.25)
    RP.carry(scene, "d1", [wagon])
    bpy.context.view_layer.update()
    np.testing.assert_allclose(wagon.matrix_world.translation, place(0, 0.25), atol=1e-4)
    for joined in (False, True):
        if joined:
            RP.set_at(scene, "d1", 0, where[1])
            j = RP.joint(scene, "d1")
            assert j.kind == ("ROTATE" if row == "turntable" else "SLIDE") and RP.value(scene, "d1") == pytest.approx(where[1], abs=1e-6)
        for k in (2, 0, 4):
            RP.set_at(scene, "d1", 0, where[k])
            bpy.context.view_layer.update()
            here = np.array(wagon.matrix_world.translation)
            assert min(np.linalg.norm(here - place(k, s)) for s in (0.25, 0.75)) < 2e-3, (joined, k)
            tan = port(k).line.at(np.array([1.0]))[1][0]
            assert abs(abs(float(np.array(ob.matrix_world.col[0])[:2] @ tan)) - 1.0) < 1e-5


@pytest.mark.parametrize("joined", [False, True])
def test_two_trains_in_a_row(scene, joined):
    """The second train's way moves the blades after the first one has gone, not under it."""
    from fresing_render.core import rail_drive as D
    from test_rail_drive import LOCO
    w = rails.put(scene, N.Net("NL", (N.Track("a", ((0, 0), (200, 0)), use="side"), N.Track("b", ((130, 9),), start="w1", use="side")), (N.Points("w1", "1:9", "a", 60.0),)))
    straight, branch = (D.drive(w, D.Trip(LOCO, N.Place("a", 22.0), (g,), wait=30.0)) for g in (D.Goal("a", 150.0), D.Goal("b", 38.0)))
    if joined:
        RP.joint(scene, "w1")
    gone = straight.passes[0][1]
    trips = [(straight, lambda s: 1 + 24 * s), (branch, lambda s: 1 + 24 * (s + gone))]
    assert RP.ride_keys(scene, trips) == []
    seen = set()
    for ride, of in trips:
        for a, b, _node, _drive, pos in ride.passes:
            for f in np.linspace(of(a), of(b), 7):
                scene.frame_set(int(f), subframe=float(f % 1.0))
                assert RP.value(scene, "w1") == pytest.approx(pos, abs=1e-4)
            seen.add(pos)
    assert seen == {0, 1}


@pytest.mark.parametrize("kind,joined", [("turntable", False), ("turntable", True), ("traverser", False)])
def test_a_bridge_goes_with_the_train_on_it(scene, kind, joined):
    """The driven train stands still on the turning bridge, at any moment: the same curve, the same way round."""
    from fresing_render.core import rail_drive as D
    from test_rail_drive import LOCO
    w = rails.put(scene, R.table(kind, 5))
    port = dict(w.nodes["d1"].ports)
    far = {t: w.tracks[t].length - 1.0 if port[t] == "start" else 1.0 for t in port}
    ride = D.drive(w, D.Trip(LOCO, N.Place("t0", far["t0"], 1 if port["t0"] == "start" else -1), (D.Goal("t3", far["t3"]),)))
    if joined:
        RP.joint(scene, "d1")
    assert RP.ride_keys(scene, [(ride, lambda s: 1 + 24 * s)]) == []
    move = next(q.move for q in ride.stretches if q.move is not None)
    t = np.linspace(move.t0 + 0.01, move.t1 - 0.01, 9)
    p, A = ride.on(t).body(0)
    on = []
    for k, s in enumerate(t):
        f = 1 + 24 * s
        scene.frame_set(int(f), subframe=float(f % 1.0))
        bpy.context.view_layer.update()
        M = np.array(RP.find(scene, "d1").matrix_world.inverted())
        on.append([*(M[:3, :3] @ p[k] + M[:3, 3])[:2], *(M[:3, :3] @ A[k][:, 0])[:2]])
    assert np.ptp(on, axis=0).max() < 0.01
    scene.frame_set(int(1 + 24 * ride.seconds) + 1)
    where = RP.places(RP.find(scene, "d1"))
    assert where[RP.stand(scene)["d1", 0]] == pytest.approx(where[3])           # (a traverser may lie before two tracks at once)


def test_the_nets_word_counts_when_it_is_new(scene):
    rails.put(scene, simple((1, 0)))
    ob = RP.find(scene, "w1")
    assert ob[RP.AT] == 1.0
    RP.set_at(scene, "w1", 0, 0.25)
    rails.set_look(scene, "a", dirt=0.9)
    assert RP.find(scene, "w1") is ob and ob[RP.AT] == 0.25   # a hand on it stays
    rails.put(scene, simple((0, 0)))
    assert RP.find(scene, "w1") is ob and ob[RP.AT] == 0.0
    rails.put(scene, N.Net("NL", simple().tracks[:1]))
    assert not RP.objects(scene) and not [o for o in bpy.data.objects if str(o.get(rails.TAG, "")).startswith("move")]


def test_a_save_and_an_undo_keep_it(scene, tmp_path):
    rails.put(scene, simple())
    rails.set_points(scene, "w1", lantern=True)
    RP.joint(scene, "w1")
    RP.key(scene, "w1", 0, [(1, 0.0), (11, 1.0)])
    rails.ready(scene)
    scene.frame_set(11)
    want = points(RP.find(scene, "w1"))
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) < 1_500_000
    np.testing.assert_allclose(points(RP.find(scene, "w1")), want, atol=1e-5)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    np.testing.assert_allclose(points(RP.find(sc, "w1")), want, atol=1e-5)
    assert rails.points(sc, "w1").lantern and RP.value(sc, "w1") == pytest.approx(1.0)
    objs = set(bpy.data.objects.keys())
    RP.find(sc, "w1").data.clear_geometry()                   # as an undo step made in a save leaves it
    rails.undo_post()
    np.testing.assert_allclose(points(RP.find(sc, "w1")), want, atol=1e-5)
    assert set(bpy.data.objects.keys()) == objs
