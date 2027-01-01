"""Task 0905e2: trains drive on the tracks in Blender (``blender/rail_drive.py``, ``steps/rail_drive.py``, the way in the view, by hand, the
user's own model). Blender as a Python module (no window: the clicks are ``tools/ui_test_rail_drive.py``).

    ~/venv/bin/python -m pytest -q tests/test_rail_drive_app.py
"""

from __future__ import annotations

SECS = 121      # until a run has recorded it (task 1022)

import math
from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import animation, rail_drive as T, rails  # noqa: E402
from fresing_render.core import rail_drive as R  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def yard():
    """A scene with one track of 900 m, a yard of three tracks from its 300th metre; (scene, the yard's tracks)."""
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    n = N.Net("NL", (N.Track("t1", ((0, 0), (900, 0)), use="side"),))
    n, tracks = M.yard(n, "t1", 300, 3, 250)[:2]
    rails.put(sc, n)
    return sc, tracks


def goods(sc, wagons=2, m=200.0, track="t1", way=1):
    return T.put(sc, T.ready_cars("GOODS", wagons), Place(track, m, way))


def go(sc, it, *goals, **kw):
    T.write(sc, it, replace(T.read(it), goals=tuple(goals), **kw))
    return T.ride_of(sc, it)


def built(sc):
    a = animation.active(sc)
    r = animation.bake(sc, a)
    return a, r


def world(sc, ob):
    return np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world, float)


def off_rails(sc, it, ride, frames):
    """(worst beside, worst over) of every wheel at ``frames``, m: the scene's objects against the net's own rails."""
    fps, w = animation.fps_of(sc.fresing.animations[0]), rails.worked(sc)
    legs = {(t, d) for q in ride.stretches if q.move is None for t, _a, _b, d in q.line.legs}
    side = {0: [], 1: []}
    for t, d in legs:
        at = w.tracks[t].at(np.linspace(0.0, w.tracks[t].length, int(w.tracks[t].length / 0.05) + 2))
        for s in (0, 1):
            q = (at.left_rail, at.right_rail)[s if d > 0 else 1 - s]
            side[s].append(q)
    nodes, worst, over, turned = T._nodes(sc, T.cars(sc, it)), 0.0, 0.0, 0.0
    for f in frames:
        sc.frame_set(f)
        R_ = ride.on([(f - 1) / fps])
        for k, ob in enumerate(T.cars(sc, it)):
            v = ride.train.vehicles[k]
            for node, roll in R_.roll(k).items():
                W = world(sc, nodes[ob.name][node])
                r = next(r for u in v.unders for n, r in zip(u.sets, u.r) if n == node)
                y = W[:3, 1] / np.linalg.norm(W[:3, 1])
                up = np.array([0, 0, 1.0]) - y * y[2]
                up /= np.linalg.norm(up)
                spin = math.atan2(-W[:3, 0] @ up, np.cross(y, up) @ W[:3, 0])
                turned = max(turned, abs((spin - roll[0] + math.pi) % (2 * math.pi) - math.pi))
                for s in (0, 1):
                    p = W[:3, 3] - r * up + (1 if s == 0 else -1) * v.way * y * 0.5 * w.tracks["t1"].apart
                    best = (9.0, 9.0)
                    for q in side[s]:
                        i = int(((q[:, :2] - p[:2]) ** 2).sum(1).argmin())
                        for a, b in ((q[max(i - 1, 0)], q[i]), (q[i], q[min(i + 1, len(q) - 1)])):
                            e = b - a
                            u = min(max(float((p - a) @ e / max(e @ e, 1e-12)), 0.0), 1.0)
                            c = p - a - u * e
                            best = min(best, (math.hypot(c[0], c[1]), abs(c[2])))
                    worst, over = max(worst, best[0]), max(over, best[1])
    return worst, over, turned


def test_put_and_stand(yard):
    sc, _tracks = yard
    it = goods(sc)
    assert it.name == "Goods train" and len(T.cars(sc, it)) == 3 and T.active(sc) == it
    tops = T.cars(sc, it)
    bpy.context.view_layer.update()
    assert [T.mark(o)[1] for o in tops] == [0, 1, 2] and all(T.is_rail(o) for o in tops)
    x = [o.matrix_world.translation.x for o in tops]
    assert x[0] > x[1] > x[2] and x[0] < 200 and "stands" in T.summary(sc, it)
    assert T.of_object(sc, next(iter(T._nodes(sc, tops)[tops[1].name].values()))) == it
    assert tops[0].name in T.names(sc) and not T.driven()
    second = goods(sc, 1, 700.0)
    assert second.name == "Goods train 2" and T.mark(T.cars(sc, second)[0])[0] != T.mark(tops[0])[0]
    T.remove(sc, second, vehicles_too=True)
    assert len(sc.fresing.trains) == 1 and all(o.name in sc.objects for o in tops)


def test_no_room(yard):
    sc, _t = yard
    it = goods(sc, 4, 30.0)                                # its rear would stand before the track's beginning
    at = T.read(it).at
    assert at.m > 30.0 and T.ride_of(sc, it).seconds == 0.0
    before = len(sc.objects)
    with pytest.raises(ValueError, match="long"):
        goods(sc, 60, 100.0)
    assert len(sc.objects) == before and len(sc.fresing.trains) == 1


def test_drives_through_the_yard(yard):
    sc, tracks = yard
    it = goods(sc)
    ride = go(sc, it, R.Goal(tracks[-1], 150.0, wait=3.0), R.Goal("t1", 60.0))
    a, b = T.add_step(sc, it)
    assert b.kind == "TRAIN" and abs(b.duration - ride.seconds) < 1e-3 and T.add_step(sc, it)[1] == b
    from fresing_render.blender import rail_points as RP

    point, which = next((node, drive) for _, _, node, drive, pos in ride.passes if pos == 1)
    RP.key(sc, point, which, [(1, 0.25), (100, 0.25)])
    blade = RP.find(sc, point, which)
    original = blade.animation_data.action
    sc.frame_set(1)
    a, res = built(sc)
    for begin, end_s, node, drive, pos in ride.passes:
        sc.frame_set(round(1 + (begin + end_s) * animation.fps_of(a) / 2))
        assert RP.value(sc, node, drive) == pytest.approx(pos, abs=1e-4)
    assert T.STATS["keys"] > 0 and T.driven() == {o.name for o in T.cars(sc, it)}
    end = int(ride.seconds * animation.fps_of(a))
    worst, over, turned = off_rails(sc, it, ride, range(1, end, max(end // 60, 1)))
    print("beside", worst, "over", over, "turned", turned, T.STATS)
    assert worst < 0.003 and over < 0.003 and turned < 0.02
    for f in np.linspace(1, end, 25).astype(int):          # the bodies and bogies are where the ride has them
        sc.frame_set(int(f))
        q = ride.on([(f - 1) / animation.fps_of(a)])
        for k, ob in enumerate(T.cars(sc, it)):
            p, A = q.body(k)
            W = world(sc, ob)
            assert np.linalg.norm(W[:3, 3] - p[0]) < 0.002 and np.abs(W[:3, :3] - A[0]).max() < 3e-4
    animation.clear_keys(sc)
    assert not T.driven()
    assert blade.animation_data.action == original
    assert RP.value(sc, point, which) == pytest.approx(0.25)
    bpy.context.view_layer.update()
    p = T.ride_of(sc, it).on([0.0]).body(0)[0][0]
    assert np.linalg.norm(np.array(T.cars(sc, it)[0].matrix_world.translation) - p) < 1e-3
    assert not any(o.animation_data and o.animation_data.action and len(animation._channelbag(o, "OBJECT").fcurves) for o in T.cars(sc, it))
