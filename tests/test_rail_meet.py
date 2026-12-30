"""Task 0904d: several trains on the same tracks (``core/rail_meet.py``): blades and bridges never move under any of them, and a turntable turns
with the train on it."""

from __future__ import annotations

import numpy as np
import pytest

import rail_nets as R
from fresing_render.core import rail_drive as D
from fresing_render.core import rail_make as M
from fresing_render.core import rail_meet as RM
from fresing_render.core import rail_net as N
from fresing_render.core import rail_track as T
from fresing_render.core.rail_net import Place
from test_rail_drive import LOCO

FPS = 24.0


def at(first, rate=FPS):
    return lambda s: first + s * rate


def stands(rows, frames):
    """How it stands at these frames, by its keys."""
    f, v = np.array([q[0] for q in rows]), np.array([q[1] for q in rows])
    i = np.clip(np.searchsorted(f, frames, "right") - 1, 0, len(f) - 1)
    k = np.minimum(i + 1, len(f) - 1)
    u = np.clip((frames - f[i]) / np.maximum(f[k] - f[i], 1e-9), 0.0, 1.0)
    how = np.array([q[2] for q in rows])[i]
    u = np.select([how == RM.HOLD, how == RM.SOFT], [0.0, u * u * (3.0 - 2.0 * u)], u)
    return v[i] + u * (v[k] - v[i])


@pytest.fixture(scope="module")
def fork():
    """A track with one branch."""
    net = N.Net("NL", (N.Track("a", ((0, 0), (700, 0)), use="side"),))
    net, node, side = M.branch(net, "a", 200.0, ((350, 20), (600, 20)), use="side")
    return N.work(net), node, side


def under(w, trips, keys):
    """Is every blade still, and as asked, while wheels are on it?"""
    n = 0
    for ride, of in trips:
        for a, b, node, drive, pos in ride.passes:
            np.testing.assert_allclose(stands(keys[node, drive], np.linspace(of(a), of(b), 200)), pos, atol=1e-6)
            n += 1
    return n


def test_the_second_train_does_not_move_the_blades_under_the_first(fork):
    w, node, side = fork
    straight = D.drive(w, D.Trip(LOCO, Place("a", 100.0), (D.Goal("a", 400.0),)))
    branch = D.drive(w, D.Trip(LOCO, Place("a", 100.0), (D.Goal(side, 100.0),)))
    a, b = (next((q[0], q[1]) for q in r.passes) for r in (straight, branch))
    late = a[1] + 1.0 - b[0]                               # the second one is there 1 s after the first has gone
    for one, two in ((straight, branch), (branch, straight)):
        trips = [(one, at(1.0)), (two, at(1.0 + late * FPS))]
        for t in (trips, trips[::-1]):                     # whichever is named first
            keys, words = RM.together(w, t, {})
            assert under(w, trips, keys) == 2 and not words
            assert {round(q[1]) for q in keys[node, 0]} == {0, 1}
        with pytest.raises(AssertionError):                # by itself the second one's blades go over under the first
            under(w, trips, {k: [(trips[1][1](s), v, RM.LINE) for s, v in rows] for k, rows in two.blades.items()})


def test_one_train_alone_gets_its_own_trips_keys(fork):
    w, node, side = fork
    ride = D.drive(w, D.Trip(LOCO, Place("a", 150.0), (D.Goal("a", 600.0), D.Goal("a", 160.0), D.Goal(side, 200.0))))
    for of in (at(1.0), at(-40.0, 3.0)):                   # also in a film that shows it faster
        keys, words = RM.together(w, [(ride, of)], {})
        assert not words and set(keys) == set(ride.blades)
        for k, rows in ride.blades.items():
            np.testing.assert_allclose([q[:2] for q in keys[k]], [(of(s), v) for s, v in rows], atol=1e-6)


def test_two_trains_in_one_place_are_told(fork):
    w, node, side = fork
    a = D.drive(w, D.Trip(LOCO, Place("a", 100.0), (D.Goal("a", 400.0),)))
    b = D.drive(w, D.Trip(LOCO, Place("a", 100.0), (D.Goal(side, 100.0),)))
    _keys, words = RM.together(w, [(a, at(1.0)), (b, at(1.0))], {})
    assert len(words) == 1 and "same time" in words[0] and w.name(node) in words[0]
    assert RM.together(w, [], {}) == ({}, [])


def table(kind):
    w = N.work(R.table(kind, 5))
    from fresing_render.core import rail_inlay as RI
    where = [float(v) for v in next(q for k, q in RI.Inlay(w, T.usual_look).moving.items() if k[0] == "d1")["where"]]
    return w, dict(w.nodes["d1"].ports), where


def over(w, port, a, b, **more):
    far = w.tracks[b].length - 1.0 if port[b] == "start" else 1.0
    m = w.tracks[a].length - 1.0 if port[a] == "start" else 1.0
    return D.drive(w, D.Trip(LOCO, Place(a, m, 1 if port[a] == "start" else -1), (D.Goal(b, far),), **more))


def rides_with_it(w, where, rows, ride, of):
    """While the bridge turns or slides with the train on it: does the train stand still on it? How often it was looked at."""
    kind, n = w.nodes["d1"].shape, 0
    ahead = lambda k: w.tracks[f"d1/{k}"].at(np.array([1.0])).ahead[0]  # noqa: E731
    turned0 = np.arctan2(*ahead(0)[1::-1])
    for q in ride.stretches:
        if q.move is None:
            continue
        s = np.linspace(q.t0 + 1e-4, q.t1 - 1e-4, 60)
        p, A = ride.on(s).body(0)
        v = stands(rows, of(s))
        if kind == "table":
            rel = np.arctan2(A[:, 1, 0], A[:, 0, 0]) - v - turned0
            rel = np.arctan2(np.sin(rel), np.cos(rel))
            assert np.ptp(np.unwrap(rel)) < 2e-3
            assert min(abs(rel[0]), np.pi - abs(rel[0])) < 2e-3        # … and along the bridge's rails
        else:
            assert np.abs((p - p[0])[:, :2] @ [0.0, 1.0] - (v - v[0])).max() < 5e-3
        n += 1
    return n


@pytest.mark.parametrize("kind", ["turntable", "traverser"])
def test_a_bridge_turns_with_the_train_on_it(kind):
    w, port, where = table(kind)
    n = 0
    for a in port:
        for b in port:
            if a != b:
                ride = over(w, port, a, b)
                keys, words = RM.together(w, [(ride, at(1.0))], {"d1": where})
                assert not words
                n += rides_with_it(w, where, keys["d1", 0], ride, at(1.0))
    assert n >= 14


@pytest.mark.parametrize("kind", ["turntable", "traverser"])
def test_two_trains_share_a_bridge(kind):
    w, port, where = table(kind)
    one, two, three = over(w, port, "t0", "t2"), over(w, port, "t1", "t4"), over(w, port, "t3", "t0")
    trips, f = [], 1.0
    for r in (one, two, three, one, two, three):
        trips.append((r, at(f)))
        f += (r.seconds + 40.0) * FPS                      # time for the bridge to go and fetch the next one
    keys, words = RM.together(w, trips, {"d1": where})
    rows = keys["d1", 0]
    assert not words and [q[0] for q in rows] == sorted(q[0] for q in rows)
    assert sum(rides_with_it(w, where, rows, r, of) for r, of in trips) == 6
    assert np.abs([q[1] for q in rows]).max() < (2 * np.pi if kind == "turntable" else 10.1)                    # it never winds up
    for r, of in trips:                                    # still, and before the right track, whenever a train rolls onto it or off
        for a, b, _node, _drive, pos in RM._turned(r):
            v = stands(rows, np.linspace(of(a) + 0.01, of(b) - 0.01, 50))
            off = v - where[pos]
            assert np.abs(off - np.pi * np.round(off / np.pi) if kind == "turntable" else off).max() < 1e-3
