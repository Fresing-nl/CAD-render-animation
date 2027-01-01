"""Task 0905e2: overlapping journeys, track edits and steps."""

from __future__ import annotations

SECS = 128      # until a run has recorded it (task 1022)

from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import animation, drive, rail_drive as T, rail_drive_view as TV, rails  # noqa: E402,F401
from fresing_render.core import rail_drive as R  # noqa: E402,F401
from fresing_render.core import rail_make as M  # noqa: E402,F401
from fresing_render.core import rail_net as N  # noqa: E402,F401
from fresing_render.core.rail_net import Place  # noqa: E402,F401
from test_rail_drive_own import fresh, registered  # noqa: E402,F401
from test_rail_drive_faults import build_, goods, lines, send  # noqa: E402,F401

SPLIT_FROM = "test_rail_drive_faults"


def test_trains_that_meet_at_a_turnout_or_a_crossing_are_said():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    n, tracks = M.yard(N.Net("NL", (N.Track("t1", ((0, 0), (900, 0)), use="side"),)), "t1", 300, 3, 250)[:2]
    rails.put(sc, n)
    w = rails.worked(sc)
    side = next(t for t in w.tracks if "/" not in t and t != "t1" and abs(float(w.tracks[t].at(np.array([0.5])).mid[0][1])) < 2.5)
    laid = w.tracks[side]
    ms = np.linspace(0.0, laid.length, 400)
    beside = np.abs(laid.at(ms).mid[:, 1])
    near = float(ms[np.argmax(beside > 1.5)])
    it = goods(sc)
    send(sc, it, "t1", 700.0)
    loco = goods(sc, track=side, m=near + 19.5, way=1, kind="LOCO")
    assert any("each other's way" in q for q in build_(sc))
    animation.clear_keys(sc)
    T.remove(sc, loco, vehicles_too=True)
    goods(sc, track=side, m=laid.length - 5.0, way=1, kind="LOCO")
    assert build_(sc) == [] or abs(beside[-1]) < T.WIDE
    animation.clear_keys(sc)


def test_tracks_beside_and_behind_each_other_are_no_meeting():
    a = np.c_[np.arange(0, 60, 4.0), np.zeros(15), np.zeros(15)]
    assert T._near(a, a[:, [1, 0, 2]] + [30.0, -20.0, 0.0])                    # across
    assert not T._near(a, a + [0.0, 4.0, 0.0]) and not T._near(a, a + [0.0, 0.0, 6.0])
    assert T._near(a, a + [0.0, 2.0, 0.0]) and not T._near(a, a + [59.0, 0.0, 0.0])


def test_a_new_start_while_the_film_is_built():
    sc, root = fresh("test_car")
    it = T.take(sc, root, Place("t1", 100.0, 1))
    send(sc, it, "t1", 300.0)
    build_(sc)
    T.write(sc, it, replace(T.read(it), at=Place("t1", 200.0, 1)))
    animation.clear_keys(sc)
    bpy.context.view_layer.update()
    assert T._at_start(sc, it)
    want = rails.worked(sc).tracks["t1"].at(np.array([200.0])).mid[0]
    assert np.linalg.norm(np.array(root.matrix_world.translation)[:2] - want[:2]) < 10.0


def test_changed_tracks_take_their_trains_along():
    sc = lines(((0, 0), (450, 0), (900, 0)))
    it = goods(sc)
    a, b = send(sc, it, "t1", 700.0)
    build_(sc)
    assert not sc.get(animation.STALE)
    rails.put(sc, N.Net("NL", (N.Track("t1", ((0, 0), (450, 60), (900, 0)), use="side"),)))
    assert sc.get(animation.STALE) and b.duration == pytest.approx(T.ride_of(sc, it).seconds, abs=1e-3)
    animation.clear_keys(sc)
    rails.put(sc, N.Net("NL", (N.Track("t1", ((0, 0), (300, 60), (900, 0)), use="side"),)))
    bpy.context.view_layer.update()
    w = rails.worked(sc)
    for o in T.cars(sc, it):
        x, y = o.matrix_world.translation[:2]
        assert T.hit(sc, x, y, 0.3) is not None, (o.name, x, y, w.name("t1"))
    rails.remove(sc)                                       # (no tracks: it stays where it is, and says so)
    assert T.problem(sc, it, it.name)


def test_one_line_for_a_train_that_two_steps_drive_at_once():
    sc = lines(((0, 0), (900, 0)))
    it = goods(sc)
    a, b = send(sc, it, "t1", 400.0)
    b2 = a.blocks.add()
    b2.kind, b2.train, b2.start_rule, b2.start = "TRAIN", it.name, "AT", 5.0
    T.retime(sc, a, b2)
    both = [w for w in build_(sc) if "same time" in w]
    assert len(both) == 1 and it.name in both[0]
    animation.clear_keys(sc)
    b2.start_rule = "AFTER"
    animation.resolve_times(a)
    assert not [w for w in build_(sc) if "same time" in w]
    animation.clear_keys(sc)


def test_another_train_in_a_step_gives_it_its_length():
    sc = lines(((0, 0), (900, 0)), ((0, 30), (900, 30)))
    one, two = goods(sc), goods(sc, track="t2")
    a, b = send(sc, one, "t1", 400.0)
    T.write(sc, two, replace(T.read(two), goals=(R.Goal("t2", 800.0),)))
    b.train = two.name
    assert b.duration == pytest.approx(T.ride_of(sc, two).seconds, abs=1e-3)


def test_a_train_is_not_given_a_path_as_well():
    sc, root = fresh("test_car")
    T.take(sc, root, Place("t1", 100.0, 1))
    with pytest.raises(RuntimeError, match="is a train"):
        drive.add(sc, root, [(0, 0), (50, 0)])


def test_yellow_dots_only_where_there_is_another_way():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    n = N.Net("NL", (N.Track("t1", ((0, 0), (900, 0)), use="side"),))
    n, tracks = M.yard(n, "t1", 560, 3, 200)[:2]
    n, w1, w2, loop = M.passing(n, "t1", 250, 520)
    rails.put(sc, n)
    it, w = goods(sc), rails.worked(sc)
    a, _b = send(sc, it, "t1", 545.0)
    dots = [d.id[1] for d in TV.line_of(sc, it).dots if d.id[0] == "node"]
    assert dots == [w1]                                    # the loop: another way to the same place
    T.write(sc, it, R.other_way(w, T.read(it), w1, T.train_of(sc, it)))
    assert loop in {tid for _n, r in T.ride_of(sc, it).routes for tid, *_x in r.legs}
    T.write(sc, it, replace(T.read(it), goals=(R.Goal(tracks[0], 150.0),)))
    nodes = {q for _n, r in T.ride_of(sc, it).routes for _m, q, *_x in r.sets}
    dots = {d.id[1] for d in TV.line_of(sc, it, True).dots if d.id[0] == "node"}
    assert dots == {w1} and len(nodes) > 2                 # the yard's own turnouts have only one way there
