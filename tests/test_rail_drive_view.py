"""Task 0905e2: the way in the view, by hand and in two steps."""

from __future__ import annotations

SECS = 150      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import animation, rail_drive as T, rails  # noqa: E402,F401
from fresing_render.core import rail_drive as R  # noqa: E402,F401
from fresing_render.core import rail_make as M  # noqa: E402,F401
from fresing_render.core import rail_net as N  # noqa: E402,F401
from test_rail_drive_app import built, go, goods, off_rails, registered, yard  # noqa: E402,F401

SPLIT_FROM = "test_rail_drive_app"


def test_the_way_in_the_view(yard):
    from fresing_render.blender import rail_drive_view as TV
    sc, tracks = yard
    it = goods(sc)
    go(sc, it, R.Goal(tracks[0], 150.0))
    T.add_step(sc, it)
    ln = TV.line_of(sc, it)
    assert [d.id[0] for d in ln.dots][:2] == ["at", "goal"] and len(ln.way) > 50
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
