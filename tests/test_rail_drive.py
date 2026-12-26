"""Trains drive on the tracks (task 0905e): ``core/rail_pose.py`` and ``core/rail_drive.py``. No scene; bpy only for its vector maths."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

import bpy  # noqa: F401  (the vehicles' core takes its mathutils)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import rail_nets as R  # noqa: E402
from fresing_render.core import rail_drive as D  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_pose as P  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402
from fresing_render.core.vehicles import consist as C  # noqa: E402
from fresing_render.core.vehicles import train_frame as F  # noqa: E402

GOODS = C.write(C.new("electric", ("container_60", 4)))
LOCO = C.write(C.new("electric"))
OWN = json.dumps({"axles": [[-2.0, 0.4], [0.0, 0.4], [6.0, 0.4], [8.0, 0.4]], "length": 12.0, "middle": 3.0, "mass": 80, "name": "Rail crane"})


@pytest.fixture(scope="module")
def yard():
    n = N.Net("NL", (N.Track("t1", ((0, 0), (1500, 0)), use="side"),))
    n, tracks = M.yard(n, "t1", 300, 3, 250)[:2]
    return N.work(n), tracks


@pytest.fixture(scope="module")
def pair():
    n = N.Net("NL", (N.Track("a", ((0, 0), (1500, 0)), use="side"), N.Track("b", beside=("a", 4.0))))
    n = M.crossover(n, "a", "b", 300, 1)[0]
    return N.work(M.crossover(n, "b", "a", 700, 1)[0])


def off_the_rails(ride, times):
    """The farthest any wheel stands beside (and over) its rail, m: against the net's own rails, not the lines the trains use."""
    f, worst, over = ride.on(times), 0.0, 0.0
    legs = {(t, d) for q in ride.stretches if q.move is None for t, _a, _b, d in q.line.legs}
    rails = []
    for t, d in legs:
        w = ride.worked.tracks[t]
        at = w.at(np.linspace(0.0, w.length, int(w.length / 0.1) + 2))
        rails.append((at.left_rail, at.right_rail) if d > 0 else (at.right_rail[::-1], at.left_rail[::-1]))
    for k, v in enumerate(ride.train.vehicles):
        for name, (p, A) in f.under(k).items():
            r = next((r for q in all_unders(v) for n, r in zip(q.sets, q.r) if n == name), None)
            if r is None:
                continue
            for side in (0, 1):
                wheel = p - r * A[..., 2] + (1 if side == 0 else -1) * v.way * A[..., 1] * 0.5 * ride.worked.tracks[next(iter(legs))[0]].apart
                near, high = np.full(len(p), np.inf), np.zeros(len(p))
                for rail in rails:
                    q = rail[side]
                    for i0 in range(0, len(p), 64):
                        w = wheel[i0:i0 + 64]
                        i = np.clip(((w[:, None, :2] - q[None, :, :2]) ** 2).sum(2).argmin(1), 1, len(q) - 2)
                        for a, b in ((q[i - 1], q[i]), (q[i], q[i + 1])):
                            e = b - a
                            u = np.clip(((w - a) * e).sum(1) / (e * e).sum(1), 0, 1)
                            away = w - a - u[:, None] * e
                            flat, z = np.hypot(away[:, 0], away[:, 1]), np.abs(away[:, 2])
                            less = flat < near[i0:i0 + 64]
                            near[i0:i0 + 64][less], high[i0:i0 + 64][less] = flat[less], z[less]
                worst, over = max(worst, float(near.max())), max(over, float(high.max()))
    return worst, over


def all_unders(v):
    out = []
    for q in v.unders:
        out += [q, *q.kids]
    return out


# ------------------------------------------------------------------------------------------------ standing on the rails
@pytest.mark.parametrize("train", [GOODS, C.write(C.new(("unit", "tram_long")) if "tram_long" in [u.id for u in F.modules("unit")] else C.new("electric")), OWN])
def test_wheels_stay_on_the_rails_in_bends_that_lean_and_climb(train):
    n = N.Net("NL", (N.Track("t1", ((0, 0), (250, 0), (520, 170), (800, 170)), radii=(190, 190), cants=(60, 60),
                             heights=((0, 0.0), (300, 0.0), (500, 2.0), (750, 2.0)), use="side"),))
    w = N.work(n)
    end = w.tracks["t1"].length
    ride = D.drive(w, D.Trip(train, Place("t1", 130.0), (D.Goal("t1", end - 5.0),)))
    side, over = off_the_rails(ride, np.linspace(0, ride.seconds, 150))
    assert side < 0.003 and over < 0.003


@pytest.mark.parametrize("train", [GOODS, LOCO])
def test_wheels_stay_on_the_rails_through_turnouts(yard, train):
    w, ts = yard
    ride = D.drive(w, D.Trip(train, Place("t1", 280), (D.Goal(ts[0], 250.0), D.Goal(ts[1], 250.0))))
    side, over = off_the_rails(ride, np.linspace(0, ride.seconds, 200))
    assert side < 0.003 and over < 0.003


def test_every_vehicle_of_the_app_runs():
    """Each unit and each start, both ways round, over an S-bend: faces and joints stay together."""
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (300, 0), (650, 220), (1100, 220)), use="yard", radii=(200, 200)),)))
    for item in [("unit", u.id) for u in F.modules("unit")] + [(m.id, 2) for m in F.modules("start")]:
        t = C.new(item)
        for t in (t, C.reverse(t)):
            T = P.of_row(C.Row(t))
            st = P.Stood(T, P.Line(w, (("t1", 0.0, 1000.0, 1),)), np.linspace(T.length + 1, 900, 60))
            for i in range(len(T.vehicles) - 1):
                a, b, c = T.vehicles[i], T.vehicles[i + 1], st.coupling(i)
                assert np.isfinite(c["turn_a"]).all()
                kinds = {a.ends["rear"][0], b.ends["front"][0]}
                if kinds == {"own"}:
                    assert np.abs(c["more"]).max() < 0.1, item
                elif not T.notes:                          # one rests on the other: their joints are one point
                    p, q = (st._O[k] + st._X[k] * v.ends[e][1] for k, v, e in ((i, a, "rear"), (i + 1, b, "front")))
                    assert np.abs(p - q).max() < 1e-6, item
            for k, v in enumerate(T.vehicles):
                p, A = st.body(k)
                assert np.allclose(np.swapaxes(A, 1, 2) @ A, np.eye(3), atol=1e-9)
                assert (np.diff(st.s) > 0).all() and np.abs(np.diff(p[:, 2])).max() < 1e-6      # level track


def test_coupled_faces_meet_in_the_middle(yard):
    w, ts = yard
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[2], 200.0),)))
    f = ride.on(np.linspace(0, ride.seconds, 100))
    for i in range(4):
        c = f.coupling(i, sway=False)
        left, right = c["gap"]
        assert np.abs(left + right).max() < 1e-6          # one buffer pressed in as far as the other comes free
        assert np.abs(left).max() < 0.12


def test_wheels_turn_by_their_way(yard):
    w, ts = yard
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[0], 200.0, wait=3), D.Goal("t1", 150.0))))
    f = ride.on(np.arange(0, ride.seconds, 0.02))
    for k in (0, 3):
        v = ride.train.vehicles[k]
        poses, rolls = f.under(k), f.roll(k)
        for q in all_unders(v):
            for n, r in zip(q.sets, q.r):
                p, A = poses[n]
                way = (np.diff(p, axis=0) * v.way * A[1:, :, 0]).sum(1)
                assert np.abs(np.cumsum(way) - v.way * (rolls[n][1:] - rolls[n][0]) * r).max() < 0.03
                assert np.abs(np.diff(rolls[n])).max() * r < 0.02 * np.abs(f.v).max() * 1.01 + 1e-6


# ------------------------------------------------------------------------------------------------ the trip
def test_it_stops_where_it_was_sent_and_the_same_moment_is_the_same_everywhere(yard):
    w, ts = yard
    trip = D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[0], 300.0, wait=4), D.Goal("t1", 120.0)))
    ride = D.drive(w, trip)
    f = ride.on([ride.stretches[0].t1])
    p, _A = f.body(0, sway=False)
    nose = p[0] + _A[0][:, 0] * ride.train.vehicles[0].length / 2
    assert np.abs(nose[:2] - w.tracks[ts[0]].at(np.array([300.0])).mid[0, :2]).max() < 0.02
    p, _A = ride.on([ride.seconds]).body(4, sway=False)    # pushed back: its rear stops at the second place
    v = ride.train.vehicles[4]
    tail = p[0] - v.way * _A[0][:, 0] * v.length / 2
    assert abs(tail[0] - 120.0) < 0.02
    t = np.linspace(0, ride.seconds, 60)
    whole = ride.on(t)
    again = D.drive(w, D.from_text(D.to_text(trip)))
    for i in (59, 3, 31):
        one = again.on([t[i]])
        for k in (0, 2):
            assert np.allclose(one.body(k)[0][0], whole.body(k)[0][i], atol=1e-7)
            assert np.allclose(one.body(k)[1][0], whole.body(k)[1][i], atol=1e-7)
            for n, x in one.roll(k).items():
                assert x[0] == pytest.approx(whole.roll(k)[n][i], abs=1e-6)


def test_nothing_jumps_and_speeds_are_kept(yard):
    w, ts = yard
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[0], 300.0), D.Goal(ts[2], 200.0, speed=20), D.Goal("t1", 1300.0))))
    t = np.arange(0, ride.seconds, 0.04)
    f = ride.on(t)
    v = np.abs(f.v)
    for k in range(5):
        p, _A = f.body(k)
        step = np.linalg.norm(np.diff(p, axis=0), axis=1)
        assert (step < 0.04 * np.maximum(v[1:], v[:-1]) * 1.1 + 0.004).all()
    assert v.max() <= 80 / 3.6 + 1e-6
    assert np.abs(f.a).max() < 0.6
    for a, b in ride.over(ts[2], 20.0, 200.0):             # in the yard not over its 40 km/h
        inside = (t > a) & (t < b)
        assert v[inside].max() < 40 / 3.6 + 0.2
    assert np.abs(np.diff(f.v)).max() < 0.03               # it pulls and brakes softly


def test_blades_never_move_under_a_wheel(yard, pair):
    w, ts = yard
    rides = [D.drive(w, D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[0], 300.0), D.Goal(ts[1], 250.0), D.Goal(ts[2], 200.0), D.Goal("t1", 1200.0)))),
             D.drive(pair, D.Trip(GOODS, Place("a", 200), (D.Goal("b", 1200.0), D.Goal("a", 1200.0))))]
    for ride in rides:
        moved = 0
        for (node, drive), keys in ride.blades.items():
            assert all(b[0] >= a[0] for a, b in zip(keys, keys[1:]))
            tips = D._zone(ride.worked, node, drive)
            for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
                if p0 == p1:
                    continue
                moved += 1
                f = ride.on(np.linspace(t0, t1, 12))
                for k, v in enumerate(ride.train.vehicles):
                    poses = f.under(k)
                    for q in all_unders(v):
                        for n in q.sets:
                            for tip in tips:
                                assert np.hypot(*(poses[n][0][:, :2] - tip).T).min() > 1.2
        assert moved >= 2
        # and each stands right when a wheel is on it
        for a, b, node, drive, pos in ride.passes:
            for t in np.linspace(a, b, 5):
                assert ride.stand(t)[node, drive] == pytest.approx(pos, abs=1e-9)


@pytest.mark.parametrize("row", ["double slip 1:9", "single slip 1:9", "diamond 1:9"])
def test_slips_and_a_crossing(row):
    w = N.work(R.crossed(row))
    done = 0
    for a in "ab":
        for b in "ab":
            for d in (1, -1):
                m, g = (25.0, w.tracks[b].length - 5.0) if d > 0 else (w.tracks[a].length - 25.0, 5.0)
                try:
                    ride = D.drive(w, D.Trip(LOCO, Place(a, m, d), (D.Goal(b, g, d),)))
                except ValueError:
                    assert row.startswith("diamond") and a != b
                    continue
                side, _over = off_the_rails(ride, np.linspace(0, ride.seconds, 40))
                assert side < 0.003
                done += 1
    assert done == (4 if row.startswith("diamond") else 8)


@pytest.mark.parametrize("kind", ["turntable", "traverser"])
def test_a_bridge_takes_it_round_and_stays_under_it(kind):
    w = N.work(R.table(kind, 5))
    port = dict(w.nodes["d1"].ports)
    seen = 0
    for a in port:
        for b in port:
            if a == b:
                continue
            far = w.tracks[b].length - 1.0 if port[b] == "start" else 1.0
            at = w.tracks[a].length - 1.0 if port[a] == "start" else 1.0
            ride = D.drive(w, D.Trip(LOCO, Place(a, at, 1 if port[a] == "start" else -1), (D.Goal(b, far),)))
            f = ride.on(np.arange(0, ride.seconds, 0.05))
            p, A = f.body(0)
            assert np.linalg.norm(np.diff(p, axis=0), axis=1).max() < 0.05 * 5.5
            turn = np.arccos(np.clip((A[1:, :, 0] * A[:-1, :, 0]).sum(1), -1, 1))
            assert turn.max() < 0.02
            end = w.tracks[b].at(np.array([far])).mid[0]
            v = ride.train.vehicles[0]
            ends = [p[-1] + s * A[-1][:, 0] * v.length / 2 for s in (1, -1)]
            assert min(np.hypot(*(q - end)[:2]) for q in ends) < 0.03
            for t0, t1, node, was, now in ride.bridges:
                assert node == "d1" and was != now and t1 - t0 >= 7.9
                seen += 1
    assert seen


def test_a_bridge_is_fetched_when_there_is_time():
    w = N.work(R.table("turntable", 5))
    ride = D.drive(w, D.Trip(LOCO, Place("t2", 49.0, 1), (D.Goal("t3", 49.0),), wait=60.0))
    assert [q[3:] for q in ride.bridges][0] == (0, 2)      # it goes to fetch it at first
    assert ride.bridges[0][1] < ride.stretches[1].t1


def test_too_long_for_the_turntable_too_short_a_track_and_other_words(yard):
    w = N.work(R.table("turntable", 5))
    with pytest.raises(ValueError, match="takes 20 m|There is no way"):
        D.drive(w, D.Trip(C.write(C.new(("diesel" if any(m.id == "diesel" for m in F.modules("start")) else "electric", 2))),
                          Place("t0", 45.0, 1), (D.Goal("t2", 40.0),)))
    w, ts = yard
    for trip, words in ((D.Trip(GOODS, Place("t1", 30.0), (D.Goal("t1", 500.0),)), "m long, from its front there are"),
                        (D.Trip(GOODS, Place("zz", 30.0)), "There is no track"),
                        (D.Trip(GOODS, Place("t1", 200.0), (D.Goal("t1", 170.0),)), "lies under the train"),
                        (D.Trip(GOODS, Place("t1", 200.0), (D.Goal("t1", 1e6),)), "There is no way for this train to place 1"),
                        (D.Trip(GOODS, Place("t1", 200.0), (D.Goal("t1", 600.0, through=True),)), "last place of a trip"),
                        (D.Trip("{}", Place("t1", 200.0)), "This is no train"),
                        (D.Trip(GOODS, Place("t1", 200.0), (D.Goal("t1", float("nan")),)), "needs a metre")):
        with pytest.raises(ValueError, match=words):
            D.drive(w, trip)
    with pytest.raises(ValueError, match="no trip"):
        D.from_text("[1]")
    with pytest.raises(ValueError, match="newer version"):
        D.from_text(D.to_text(D.Trip(at=Place("t1", 1.0))).replace('"fmt":1', '"fmt":99'))


def test_the_shortest_way_is_taken_and_a_click_on_a_turnout_changes_it(pair):
    trip = D.Trip(GOODS, Place("a", 150), (D.Goal("a", 1300),))
    ride = D.drive(pair, trip)
    assert len(ride.stretches) == 1 and {t for t, *_g in ride.stretches[0].line.legs} == {"a"}
    other = D.other_way(pair, trip, "w1")
    ride = D.drive(pair, other)
    assert len(ride.stretches) == 1                        # it does not stop on the way
    assert ride.over("b", 400.0, 600.0) and not ride.over("a", 400.0, 600.0)
    assert D.other_way(pair, other, "w1") == trip          # and back
    with pytest.raises(ValueError, match="from behind"):
        D.other_way(pair, trip, "w4")
    with pytest.raises(ValueError, match="does not come through"):
        D.other_way(pair, trip, "w2")


def test_a_heavy_train_is_slow_and_says_when_it_cannot():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (4000, 0)), use="main"),)))
    heavy = C.write(C.new("electric", ("container_60", 30)))
    light = C.write(C.new("electric", ("container_60", 2)))
    a, b = (D.drive(w, D.Trip(t, Place("t1", 700.0), (D.Goal("t1", 3900.0),))) for t in (heavy, light))
    assert a.train.mass > 4 * b.train.mass and a.seconds > 1.1 * b.seconds
    t = np.arange(0, 60, 0.5)
    assert a.on(t).v[60] < b.on(t).v[60]
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (4000, 0)), use="main", heights=((0, 0), (800, 0), (3800, 150))),)))
    ride = D.drive(w, D.Trip(heavy, Place("t1", 700.0), (D.Goal("t1", 3000.0),)))
    assert any("too heavy" in s.lower() for s in ride.notes)


def test_what_does_not_suit_the_track_is_said():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (300, 0), (300, 300)), radii=(40,), use="industry"),)))
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 120.0), (D.Goal("t1", w.tracks["t1"].length - 5.0),)))
    assert any("bend" in s for s in ride.notes)


# ------------------------------------------------------------------------------------------------ swaying, lamps, crossings
def test_it_sways_a_little_and_not_at_all_when_told_so(yard):
    w, ts = yard
    trip = D.Trip(GOODS, Place("t1", 200), (D.Goal("t1", 1300.0),))
    t = np.arange(0, 60, 0.04)
    a = D.drive(w, trip).on(t)
    still = D.drive(w, D.Trip(GOODS, trip.at, trip.goals, sway=0.0)).on(t)
    for k in (0, 2):
        lean = np.degrees(np.arcsin(np.clip((a.body(k)[1][..., 2] * still.body(k)[1][..., 1]).sum(1), -1, 1)))
        lift = (a.body(k)[0] - still.body(k)[0])[:, 2]
        assert 0.05 < np.abs(lean).max() < 1.5
        assert 0.0005 < np.abs(lift).max() < 0.03
        for n, (p, _A) in a.under(k).items():              # only the body: bogies and wheels stay on the rails
            assert np.array_equal(p, still.under(k)[n][0])
        rel = a.within(k)
        p, A = a.body(k)
        for n, (q, B) in rel.items():
            assert np.allclose(p + np.einsum("nij,nj->ni", A, q), a.under(k)[n][0], atol=1e-9)


def test_it_leans_out_of_a_bend_taken_fast():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (900, 0), (1500, 600), (1500, 1500)), radii=(500, 500), cants=(0, 0), use="side"),)))
    coaches = C.write(C.new("electric"))
    ride = D.drive(w, D.Trip(coaches, Place("t1", 100.0), (D.Goal("t1", w.tracks["t1"].length - 20),)))
    t = np.arange(0, ride.seconds, 0.1)
    f = ride.on(t)
    line = ride.stretches[0].line
    bend = line.bend(f.s - 10.0) > 0.9 / 500
    top = f.body(0)[1][..., 2]
    left = f.body(0, sway=False)[1][..., 1]
    assert bend.any() and ((top * left).sum(1)[bend]).mean() < -0.001      # a bend to the left: its top to the right


def test_lamps_and_level_crossings(yard):
    w, ts = yard
    ride = D.drive(w, D.Trip(GOODS, Place("t1", 200), (D.Goal(ts[0], 300.0, wait=5), D.Goal("t1", 120.0))))
    q = ride.stretches
    assert ride.forward([0.0, q[0].t1 - 1])[0] == 1
    assert ride.forward([q[1].t1 - 0.5])[0] == -1          # standing: as it leaves
    assert ride.forward([ride.seconds + 5])[0] == -1
    rows = ride.over("t1", 250.0, 256.0)
    assert len(rows) == 2                                  # there and back
    f = ride.on([rows[0][0], rows[0][1]])
    assert f.s[0] == pytest.approx(50.0, abs=0.01) and f.s[1] == pytest.approx(56.0 + ride.train.length, abs=0.01)


def test_the_own_model_finds_its_bogies():
    T = D.train_of(OWN)
    v = T.vehicles[0]
    assert [len(q.axles) for q in v.unders] == [2, 2] and T.mass == 80
    assert [round(q.u, 3) for q in v.unders] == [4.0, -4.0]
    with pytest.raises(ValueError, match="needs the place"):
        D.train_of(json.dumps({"axles": []}))
    with pytest.raises(ValueError, match="beyond its ends"):
        D.train_of(json.dumps({"axles": [[9, 0.4], [-9, 0.4]], "length": 5}))


def test_the_finders_wheels_make_a_train():
    side = lambda x, y: {"wheel": {"parts": ["p"], "at": [x, y, 0.4], "r": 0.448, "w": 0.13}}      # noqa: E731
    spec = {"name": "Crane", "axles": [{"sides": {"L": side(x, 0.75), "R": side(x, -0.75)}} for x in (0.0, -1.8, -9.0, -10.8)]}
    text = D.own(spec, 13.0, -5.4, mass=90.0)
    T = D.train_of(text)
    assert [q.sets for q in T.vehicles[0].unders] == [("axle_1", "axle_2"), ("axle_3", "axle_4")]
    assert T.vehicles[0].unders[0].r == pytest.approx((0.42, 0.42)) and T.vehicles[0].name == "Crane"
    with pytest.raises(ValueError, match="No wheels"):
        D.own({"axles": []}, 5.0)


def test_the_nets_own_way_finder_gives_the_shortest(pair):
    """(It took any later one it found: fixed in 0905e.)"""
    for back in (None, 100.0):
        r = pair.route(Place("a", 150, 1), Place("a", 1300, 0), turn_back=back)
        assert r.length == pytest.approx(1150.0) and not r.turns


def test_a_run_is_exact():
    """The softened curve against a plain sum of small steps."""
    run = D.Run([0, 10, 60, 100], [0, 5, 5, 0], 3.0)
    t = np.linspace(0, run.seconds, 200001)
    x, v, a = run.at(t)
    assert x[-1] == 100.0 and v[-1] == pytest.approx(0, abs=1e-6)
    assert np.abs(np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t)) - x[1:]).max() < 1e-4
    assert np.abs(np.diff(v) / np.diff(t) - a[1:]).max() < 0.05
    m = np.array([0.5, 33.0, 99.5])
    assert np.allclose(run.at(run.when(m))[0], m, atol=1e-6)
    assert math.isclose(run.metres, 100.0)
