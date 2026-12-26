"""A train driven by hand (task 0905e): ``core/rail_hand.py`` with the drive tool's own recorder and keys. No scene."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

import bpy  # noqa: F401  (the vehicles' core takes its mathutils)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fresing_render.core import drive as V  # noqa: E402
from fresing_render.core import rail_hand as H  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402
from fresing_render.core.vehicles import consist as C  # noqa: E402

GOODS = C.write(C.new("electric", ("container_60", 4)))
LOCO = C.write(C.new("electric"))


@pytest.fixture(scope="module")
def yard():
    n = N.Net("NL", (N.Track("t1", ((0, 0), (1500, 0)), use="side"),))
    n, tracks = M.yard(n, "t1", 300, 3, 250)[:2]
    return N.work(n), tracks


def driven(w, train, at, events, seconds, ticks=None):
    """A person at the keys: (the driver, its recorder)."""
    d, keep = H.Driver(w, train, at), []
    ev = []
    for a, b, key in events:
        ev += [(a, "press", key), (b, "release", key)]
    V.play(d, ev, seconds, start=d.begin(), ticks=ticks, on_tick=lambda r, c: keep.append(r))
    return d, keep[0]


def columns(rec):
    st = rec.states
    return np.array([q.t for q in st]), np.array([q.own["s"] for q in st]), np.array([q.u for q in st])


def test_straight_on_left_and_the_take_is_what_was_driven(yard):
    w, ts = yard
    d, rec = driven(w, GOODS, Place("t1", 150.0), [(0, 45, "UP"), (50, 70, "DOWN"), (70, 90, "SPACE")], 92)
    t, s, u = columns(rec)
    assert {g[0] for g in rec.state.own["line"].legs} == {"t1"}
    assert u.max() > 10 and u[-1] == 0 and (np.diff(s) >= 0).all()
    d, rec = driven(w, GOODS, Place("t1", 150.0), [(0, 45, "UP"), (1, 2, "LEFT")], 60)
    t, s, u = columns(rec)
    line = rec.state.own["line"]
    assert "t2" in {g[0] for g in line.legs} and [row[0][3:] for row in rec.state.own["sets"]] == [("w1", 0, 1)]
    text = H.take(d, rec)
    ride = H.ride_of(w, text)
    x, v, _a = ride.motion(t)
    assert np.abs(x - s).max() < 0.004 and np.abs(v - u).max() < 0.1
    p, A = ride.on(t).body(0, sway=False)
    nose = p + A[..., 0] * ride.train.vehicles[0].length / 2
    off = np.hypot(*(nose[:, :2] - np.array([[q.x, q.y] for q in rec.states])).T)
    assert off[s < 140].max() < 0.005 and off.max() < 0.25      # (in the bend its nose hangs over to the outside)
    assert [round(p) for _t, p in ride.blades["w1", 0]][-1] == 1
    assert len(text) < 3000


def test_left_then_right_again_and_too_late(yard):
    w, _ts = yard
    d, rec = driven(w, LOCO, Place("t1", 150.0), [(0, 40, "UP"), (1, 2, "LEFT"), (3, 4, "RIGHT"), (5, 6, "RIGHT")], 40)
    assert {g[0] for g in rec.state.own["line"].cut(0, rec.state.own["s"])} == {"t1"}
    assert len(rec.state.own["sets"]) == 2                 # further to the right there is nothing
    d, rec = driven(w, LOCO, Place("t1", 298.0), [(0, 6, "UP"), (2, 2.5, "LEFT")], 6)
    assert not rec.state.own["sets"]                       # its wheels are on the blades: that one stays as it is


def test_it_stops_by_itself_at_the_end_and_goes_back_the_other_way(yard):
    w, ts = yard
    d, rec = driven(w, GOODS, Place("t1", 150.0),
                    [(0, 130, "UP"), (1, 2, "LEFT"), (133, 175, "DOWN")], 175)
    t, s, u = columns(rec)
    line = rec.state.own["line"]
    assert max(s) < line.last and line.last - max(s) < 1.5      # up to the buffers, not through them
    assert u.min() < -3 and rec.state.own["reverse"]
    f = d.ahead(rec.state)
    ride = H.ride_of(w, H.take(d, rec))
    assert np.abs(ride.motion(t)[0] - s).max() < 0.004
    assert ride.forward([30.0, 170.0]).tolist() == [1, -1]
    assert f is None or f[0].m > 0


def test_back_out_and_into_another_track(yard):
    """Out of the yard backwards, then left into another one: the train follows its own tracks, and is put together again from the text."""
    w, ts = yard
    d = H.Driver(w, LOCO, Place(ts[0], 200.0))
    rec = V.Recorder(d, d.begin())
    c = V.Controls

    def hold(seconds, **k):
        for _ in range(int(seconds * 30)):
            rec.tick(c(**k), 1 / 30)

    for _ in range(4000):
        rec.tick(c(go=-1.0), 1 / 30)
        o = rec.state.own
        if o["line"].place(o["s"]).track == "t1" and o["line"].place(o["s"]).m < 290:
            break
    assert rec.state.u < 0
    hold(60, stop=True)
    assert rec.state.u == 0
    hold(0.7, go=1.0)
    assert not rec.state.own["reverse"]
    f, _m = d.ahead(rec.state)
    assert f.node == "w1"
    hold(0.2, go=0.0)
    hold(0.3, go=0.0, steer=-1.0)                          # to the right: straight on along the line
    hold(60, go=1.0)
    line, s = rec.state.own["line"], rec.state.own["s"]
    assert line.place(s).track == "t1" and line.place(s).m > 320
    ride = H.ride_of(w, H.take(d, rec))
    t, s, u = columns(rec)
    assert np.abs(ride.motion(t)[0] - s).max() < 0.004
    f = ride.on(np.arange(0, ride.seconds, 0.04))
    p, _A = f.body(0)
    assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 0.04 * np.abs(f.v).max() * 1.05 + 0.002
    pos = [v for _t, v in ride.blades["w1", 0]]
    assert 1 in pos and pos[-1] == 0                    # it moved while the train stood clear of it


def test_going_back_five_seconds_and_any_timer(yard):
    w, _ts = yard
    d, rec = driven(w, GOODS, Place("t1", 150.0), [(0, 40, "UP"), (1, 2, "LEFT")], 40)
    keep = columns(rec)[1][:30 * 35 + 1]
    rec.back(5.0)
    assert np.array_equal(columns(rec)[1], keep)
    for _ in range(150):
        rec.tick(V.Controls(go=-1.0), 1 / 30)
    H.ride_of(w, H.take(d, rec))
    a = driven(w, GOODS, Place("t1", 150.0), [(0, 20, "UP")], 20, ticks=[1 / 60])[1].state.own["s"]
    b = driven(w, GOODS, Place("t1", 150.0), [(0, 20, "UP")], 20, ticks=[0.11, 0.003, 0.05])[1].state.own["s"]
    assert a == pytest.approx(b, rel=0.02)


def test_it_slows_down_by_itself_for_a_turnout_and_a_bend():
    n = N.Net("NL", (N.Track("t1", ((0, 0), (1500, 0), (1500, 900)), radii=(200,), use="side"),))
    w = N.work(n)
    d, rec = driven(w, LOCO, Place("t1", 60.0), [(0, 150, "UP")], 150)
    t, s, u = columns(rec)
    line = rec.state.own["line"]
    k = np.abs(line.bend(np.clip(s, 0, None)))
    assert u.max() > 15 and (k > 0.99 / 200).any()
    assert u[k > 0.99 / 200].max() < 16.3                  # 0.65 m/s² to the side and 100 mm of lean at 200 m
    assert (np.diff(u) / np.diff(t)).min() > -1.6 * d.dec - 0.01


def test_no_text_no_drive(yard):
    w, _ts = yard
    d, rec = driven(w, LOCO, Place("t1", 150.0), [(0, 5, "UP"), (0.1, 0.6, "LEFT")], 5)
    text = H.take(d, rec)
    for bad in ("", "[]", "{}", text.replace('"mm":[', '"mm":["x",'), '{"fmt":1}'):
        with pytest.raises(ValueError, match="no drive"):
            H.ride_of(w, bad)
    q = json.loads(text)
    with pytest.raises(ValueError, match="newer version"):
        H.ride_of(w, json.dumps(q | {"fmt": 9}))
    with pytest.raises(ValueError, match="no longer there"):
        H.ride_of(w, text.replace('"w1"', '"w77"'))
    far = json.dumps(q | {"mm": [0, 9_000_000, 0]})
    with pytest.raises(ValueError, match="no longer as they were"):
        H.ride_of(w, far)
