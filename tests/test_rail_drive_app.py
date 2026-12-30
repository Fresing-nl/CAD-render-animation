"""Task 0905e2: trains drive on the tracks in Blender (``blender/rail_drive.py``, ``steps/rail_drive.py``, the way in the view, by hand, the
user's own model). Blender as a Python module (no window: the clicks are ``tools/ui_test_rail_drive.py``).

    ~/venv/bin/python -m pytest -q tests/test_rail_drive_app.py
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import animation, rail_drive as T, rails, vehicles  # noqa: E402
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
    a, res = built(sc)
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
    bpy.context.view_layer.update()
    p = T.ride_of(sc, it).on([0.0]).body(0)[0][0]
    assert np.linalg.norm(np.array(T.cars(sc, it)[0].matrix_world.translation) - p) < 1e-3
    assert not any(o.animation_data and o.animation_data.action and len(animation._channelbag(o, "OBJECT").fcurves) for o in T.cars(sc, it))


def test_the_way_in_the_view(yard):
    from fresing_render.blender import rail_drive_view as TV
    sc, tracks = yard
    it = goods(sc)
    go(sc, it, R.Goal(tracks[0], 150.0))
    T.add_step(sc, it)
    ln = TV.line_of(sc, it)
    assert [d.id[0] for d in ln.dots][:2] == ["at", "goal"] and any(d.id[0] == "node" for d in ln.dots) and len(ln.way) > 50
    assert np.linalg.norm(np.array(ln.dots[1].at) - ln.way[-1]) < 0.3 and TV.line_of(sc, it) is ln

    def edit(fn):
        w = TV.SOURCE.work(type("C", (), {"scene": sc}), TV.line_of(sc, it))
        fn(w)
        w.keep(type("C", (), {"scene": sc}))
        return T.read(it)
    goal = ln.dots[1]
    seconds = T.ride_of(sc, it).seconds
    assert edit(lambda w: w.turn(goal, 5, False)).goals[0].wait == 5.0
    b = animation.active(sc).blocks[0]
    assert abs(b.duration - seconds - 5.0) < 0.05
    # drag the stop: from above onto another track of the yard
    q = rails.worked(sc).tracks[tracks[1]].at(np.array([100.0])).mid[0]
    t = edit(lambda w: (w.ground(q + (0, 0, 80.0), np.array([0, 0, -1.0])), w.move(goal, q)))
    assert t.goals[0].track == tracks[1] and abs(t.goals[0].m - 100.0) < 0.3 and t.goals[0].wait == 5.0
    # a press on the line: a place it passes; the wheel, the stop, X
    ln = TV.line_of(sc, it)
    t = edit(lambda w: w.add(len(ln.way) * 0.3))
    assert len(t.goals) == 2 and t.goals[0].through
    dot = next(d for d in TV.line_of(sc, it).dots if d.id == ("goal", 0))
    assert not edit(lambda w: w.stop(dot, dot.row)).goals[0].through
    assert len(edit(lambda w: w.delete(dot)).goals) == 1
    with pytest.raises(ValueError, match="stand somewhere"):
        edit(lambda w: w.delete(TV.line_of(sc, it).dots[0]))
    # the start, dragged along
    q = rails.worked(sc).tracks["t1"].at(np.array([240.0])).mid[0]
    t = edit(lambda w: (w.ground(q + (0, 0, 80.0), np.array([0, 0, -1.0])), w.move(TV.line_of(sc, it).dots[0], q)))
    assert abs(t.at.m - 240.0) < 0.3 and t.at.way == 1
    bpy.context.view_layer.update()
    assert 225 < T.cars(sc, it)[0].matrix_world.translation.x < 240
    ring = TV.SOURCE.outline(type("C", (), {"scene": sc}), TV.line_of(sc, it), 5.0)
    assert len(ring) > 10 and TV.SOURCE.words(type("C", (), {"scene": sc}), TV.line_of(sc, it), None, 5.0)


def test_the_other_way(yard):
    from fresing_render.blender import rail_drive_view as TV
    sc, _tracks = yard
    n = rails.net(sc)
    n = N.Net("NL", (N.Track("a", ((0, 0), (900, 0)), use="side"), N.Track("b", beside=("a", 4.0))))
    n = M.crossover(n, "a", "b", 300, 1)[0]
    rails.put(sc, M.crossover(n, "b", "a", 600, 1)[0])
    it = goods(sc, track="a")
    go(sc, it, R.Goal("a", 800.0))
    ln = TV.line_of(sc, it)
    dot = next(d for d in ln.dots if d.id[0] == "node")
    w = TV.TripWork(sc, it, ln)
    w.other(dot)
    w.keep(type("C", (), {"scene": sc}))
    assert any(l[0] == "b" for _i, r in T.ride_of(sc, it).routes for l in r.legs) and T.read(it).goals[-1].track == "a"


def test_pointed(yard):
    from fresing_render.blender import rail_drive_view as TV
    sc, _tracks = yard
    w = rails.worked(sc)
    q = w.tracks["t1"].at(np.array([123.0])).mid[0]
    eye = q + (-60.0, -80.0, 30.0)
    got = TV.pointed(w, eye, q - eye, lambda t: 1.2)
    assert got[0] == "t1" and abs(got[1] - 123.0) < 0.5 and np.linalg.norm(np.array(got[2]) - q) < 0.5
    assert TV.pointed(w, eye, q + (0, -12.0, 0) - eye, lambda t: 1.2) is None
    assert TV.pointed(w, eye, np.array([0, 0, 1.0]), lambda t: 1.2) is None


def test_by_hand(yard):
    from fresing_render.blender import drive_live, rail_live
    sc, _tracks = yard
    it = goods(sc)
    bpy.context.view_layer.update()
    was = [np.array(o.matrix_basis) for o in T.cars(sc, it)]
    live = rail_live.Live(sc, it)
    drive_live.drive_with(live, ((12.0, ("UP",)), (0.3, ("LEFT",)), (6.0, ("UP",)), (3.0, ("DOWN",))), 1 / 15)
    assert live.metres > 10 and live.head() and len(live.line()) > 5 and live.caps() and "m:" in live.said()
    x = np.array(T.cars(sc, it)[0].matrix_basis)[0, 3]
    assert x > was[0][0, 3] + 10
    s = live.seconds
    live.back(2.0)
    assert live.seconds < s
    live.put_back()
    assert np.allclose(np.array(T.cars(sc, it)[0].matrix_basis), was[0], atol=1e-5)
    live.again_now()
    item, words = live.keep()
    assert item == it and it.plays == "HAND" and live.ended and "Build" in words
    assert all(np.allclose(np.array(o.matrix_basis), m, atol=1e-5) for o, m in zip(T.cars(sc, it), was))
    ride = T.ride_of(sc, it)
    assert abs(animation.active(sc).blocks[0].duration - ride.seconds) < 0.01
    built(sc)
    end = int(ride.seconds * animation.fps_of(animation.active(sc)))
    worst, _over, turned = off_rails(sc, it, ride, range(1, end, max(end // 20, 1)))
    assert worst < 0.003 and turned < 0.02
    animation.clear_keys(sc)
    it.plays = "TRIP"
    assert T.ride_of(sc, it).seconds == 0.0


def test_values_and_names(yard):
    sc, _tracks = yard
    it = goods(sc)
    go(sc, it, R.Goal("t1", 800.0))
    T.add_step(sc, it)
    fast = T.ride_of(sc, it).seconds
    it.speed = 20.0
    assert abs(T.read(it).speed - 20.0) < 0.01 and T.ride_of(sc, it).seconds > fast + 20
    it.goal = 0
    it.goal_wait = 4.0
    assert T.read(it).goals[0].wait == 4.0 and it.goal_stops
    it.wait = 3.0
    it.sway = 0.0
    b = animation.active(sc).blocks[0]
    assert abs(b.duration - T.ride_of(sc, it).seconds) < 1e-3
    it.name = "Night freight"
    assert b.train == "Night freight" and T.problem(sc, T.get(sc, b.train)) == ""
    rails.put(sc, N.Net("NL", (N.Track("other", ((0, 0), (900, 0))),)))
    assert "track" in T.problem(sc, it)


def test_turn_round_and_two_trains(yard):
    sc, _tracks = yard
    it = goods(sc)
    go(sc, it, R.Goal("t1", 500.0))
    x = [o.matrix_world.translation.x for o in T.cars(sc, it)]
    T.turn_round(sc, it)
    bpy.context.view_layer.update()
    y = [o.matrix_world.translation.x for o in T.cars(sc, it)]
    assert y[0] < y[-1] and abs(min(y) - min(x)) < 25 and T.read(it).at.way == -1
    T.add_step(sc, it)
    other = goods(sc, 1, 480.0)
    T.add_step(sc, other)
    a, info = built(sc)
    assert [b.kind for b in a.blocks] == ["TRAIN", "TRAIN"] and a.blocks[1].start == a.blocks[0].start
    assert any("do not see each other" in t for t in info["warnings"]), info["warnings"]
