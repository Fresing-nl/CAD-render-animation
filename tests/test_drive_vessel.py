"""The ship behind the drive tool (task 0843a, ``core/drive_vessel.py``): the study's checks (``tasks/0597/r1/test_drive_vessel.py``)
on the app's own kinds, and what the study's ship could not: wind, holding within centimetres, a line in a current from
standstill to standstill, astern and sideways, what each propeller does, a take that is edited and driven again."""

import math
import os
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import drive as D, drive_fit as F, drive_models as DM, drive_plan as P, drive_vessel as V
from fresing_render.core import vessel_kinds as VK, vessel_work as VW
from fresing_render.core.drive_controls import Controls

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KN = V.KNOT
DRIVEN = [k.key for k in V.drivable()]
HOLDS = ["PSV", "CLV", "JACKUP"]
SLIDES = ["CTV", "TUG", "MULTICAT", "PSV"]


class Sea(D.Surface):
    def __init__(self, flow=(0.0, 0.0), wind=(0.0, 0.0)):
        self.f, self.w = flow, wind

    def flow(self, x, y, t):
        return self.f(t) if callable(self.f) else self.f

    def wind(self, x, y, t):
        return self.w


def ship(key):
    return V.Vessel(VK.BY_KEY[key])


def run(m, controls, seconds, s=None, sea=None, dt=1 / 30):
    """Every state, the first included."""
    out = [s or m.start(0.0, 0.0, 0.0)]
    for _ in range(int(round(seconds / dt))):
        out.append(D._step(m, out[-1], controls(out[-1]) if callable(controls) else controls, dt, sea))
    return out


def under_way(m, u=None):
    s = m.start(0.0, 0.0, 0.0, m.cruise_speed if u is None else u)
    s.own["new"] = False
    return s


def cruise_lever(m):
    return m._drag(m.cruise_speed) / m.ahead


def far(states, a=None):
    a = a or states[0]
    return max(math.hypot(s.x - a.x, s.y - a.y) for s in states)


def tap(key, *at):
    return [e for t in at for e in ((t, "press", key), (t + 0.001, "release", key))]


def held(key, t0, t1):
    return [(t0, "press", key), (t1, "release", key)]


def course(m, points, cruise, sea=None, fps=10.0, **piece):
    head = piece.pop("heading", None)
    d = D.Drive(m.kind, m.name, [D.Piece(np.array(points, float), **piece)])
    d.heading = head
    return P.plan(d, m, fps, sea, cruise)


def end_off(trk, points):
    return math.hypot(trk.x[-1] - points[-1][0], trk.y[-1] - points[-1][1])


# ---- her numbers are her kind's

@pytest.mark.parametrize("key", DRIVEN)
def test_speeds_and_the_way_she_gathers_them(key):
    m, k = ship(key), VK.BY_KEY[key]
    a = run(m, Controls(go=1.0), 12 * k.accel_s, dt=0.1)
    assert a[-1].u == pytest.approx(k.top * KN, rel=0.01)
    assert run(m, Controls(go=cruise_lever(m)), k.accel_s)[-1].u == pytest.approx(0.9 * k.cruise * KN, rel=0.01)
    back = run(m, Controls(go=-1.0), 12 * k.accel_s, dt=0.1)[-1].u
    assert -0.6 * m.u_top <= back < -0.3 * m.u_top and back == pytest.approx(-m.u_back, rel=0.02)
    if k.side:
        assert run(m, Controls(side=1.0), 60.0)[-1].v == pytest.approx(k.side * KN, rel=0.01)
    if k.spin:
        assert math.degrees(run(m, Controls(spin=1.0), 60.0)[-1].r) * 60 == pytest.approx(k.spin, rel=0.01)


@pytest.mark.parametrize("key", DRIVEN)
def test_crash_stop_and_coasting(key):
    m, k = ship(key), VK.BY_KEY[key]
    s = m.step(under_way(m), Controls(go=0.5, stop=True), 1 / 30)
    a = run(m, Controls(go=0.5), 3 * k.accel_s, s)
    want = k.stop_lengths * k.length
    assert max(q.x for q in a) == pytest.approx(want, rel=0.02)
    assert m.stop_distance(m.cruise_speed) == pytest.approx(want, rel=0.02)
    assert abs(a[-1].u) <= V.STAND and a[-1].own["mode"] == ("hold" if m.dp else "idle")
    assert run(m, Controls(), 20 * k.accel_s, under_way(m), dt=0.1)[-1].x > 2.0 * want
    assert m.step(under_way(m), Controls(go=0.5, stop=True), 0.02).own["applied"][0] == -1.0     # it shows at the propellers


@pytest.mark.parametrize("key", DRIVEN)
def test_steady_turn_is_the_kinds_circle(key):
    m, k = ship(key), VK.BY_KEY[key]
    for steer in (1.0, -1.0):
        r = steer * m.cruise_speed / m.radius
        a = run(m, Controls(go=cruise_lever(m), steer=steer), 2 * math.pi / abs(r) + 40.0, under_way(m), dt=0.1)
        p = np.array([(q.x, q.y) for q in a[400:]])
        assert np.ptp(p[:, 0]) == pytest.approx(k.turn_lengths * k.length, rel=0.02)
        assert np.ptp(p[:, 1]) == pytest.approx(k.turn_lengths * k.length, rel=0.02)
        assert abs(a[-1].v) < 0.01 * m.cruise_speed                      # her pivot does not slip


def test_half_the_lever_is_seven_tenths_of_her_top_speed():
    m = ship("PSV")
    assert 0.65 < run(m, Controls(go=0.5), 1500.0, dt=0.1)[-1].u / m.u_top < 0.72


# ---- the keys

def test_the_lever_stays_the_helm_returns_and_no_tap_is_lost():
    m = ship("TUG")
    slow = [0.4]                                                         # two and a half pictures a second
    a = D.play(m, tap("UP", 1.0, 1.1, 1.2, 1.3, 1.4) + held("LEFT", 20.0, 24.0), 60.0, ticks=slow)
    go, steer = a[:, D.COL["go"]], a[:, D.COL["steer"]]
    assert go[-1] == pytest.approx(0.5) and go[60:].min() == pytest.approx(0.5)
    assert steer.max() > 0.9 and abs(steer[-1]) < 1e-6 and a[-1, 3] > 0.3
    assert set(m.axes) == {"go", "steer", "side", "spin"} and set(ship("YACHT").axes) == {"go", "steer"}
    assert m.axes["go"].behaviour == "lever" and m.axes["steer"].behaviour == "return"


def test_space_holds_and_any_control_takes_over():
    m = ship("PSV")
    a = D.play(m, held("UP", 0.5, 2.0) + tap("SPACE", 60.0) + tap("UP", 200.0, 200.5), 260.0)
    flags = a[:, D.COL["flags"]].astype(int)
    t = a[:, 0]
    assert flags[np.searchsorted(t, 195.0)] & D.HOLD and not flags[-1] & D.HOLD
    p = a[(t > 150) & (t < 199), 1:4]
    assert np.ptp(p, axis=0).max() < 0.01
    assert a[-1, 4] > 0.3


def test_the_way_does_not_depend_on_the_timer():
    m = ship("CTV")
    ev = tap("UP", 1.0, 1.5, 2.0, 2.5) + held("RIGHT", 15.0, 25.0) + held("Q", 30.0, 35.0)
    a = D.play(m, ev, 60.0, ticks=[1 / 60])
    b = D.play(m, ev, 60.0, ticks=[0.05])
    assert np.array_equal(a, D.play(m, ev, 60.0, ticks=[1 / 60]))
    assert math.hypot(*(a[-1, 1:3] - b[-1, 1:3])) < 0.02 * math.hypot(*a[-1, 1:3])
    # one long step of the model is many short ones
    s = under_way(m)
    c = Controls(go=0.4, steer=0.5, stop=True)
    q = m.step(s, c, 0.1)
    for i in range(5):
        s = m.step(s, replace(c, stop=i == 0), 0.02)
    assert (q.x, q.y, q.heading, q.u) == pytest.approx((s.x, s.y, s.heading, s.u), abs=1e-9)


def test_controls_out_of_range_and_vessels_without_an_engine():
    m = ship("RIB")
    s = m.step(under_way(m), Controls(go=9.0, steer=-7.0, side=3.0, spin=math.nan), 0.02)
    assert s.own["applied"] == (1.0, -1.0, 0.0, 0.0) and math.isfinite(s.x + s.heading)
    with pytest.raises(ValueError, match="cannot be driven"):
        ship("BARGE")
    with pytest.raises(ValueError, match="usual speed is more"):
        V.Vessel(replace(VK.BY_KEY["TUG"], cruise=30.0))
    assert "BARGE" not in DRIVEN and len(DRIVEN) == 8


# ---- holding her place

@pytest.mark.parametrize("key", HOLDS)
@pytest.mark.parametrize("flow,wind", [((0.0, 1.0), (0.0, 0.0)), ((1.0, 0.0), (0.0, 0.0)), ((0.7, -0.7), (0.0, 0.0)),
                                       ((0.0, 0.5), (4.0, 9.0))])
def test_holding_in_one_metre_a_second_drifts_less_than_ten_centimetres(key, flow, wind):
    m = ship(key)
    a = run(m, lambda s: Controls(stop=s.t == 0.0), 300.0, sea=Sea(flow, wind))
    assert far(a) < 0.1 and max(abs(s.heading) for s in a) < math.radians(0.5)
    assert not any(s.own["cannot_hold"] for s in a[1:]) and a[-1].own["hold"]


def test_she_holds_where_she_came_to_a_stop_and_through_a_current_that_turns():
    m = ship("PSV")
    turning = Sea(lambda t: (0.6 * math.cos(t / 300.0), 0.6 * math.sin(t / 300.0)))
    s = m.step(under_way(m, 2.0), Controls(stop=True), 1 / 30)
    a = run(m, Controls(), 900.0, s, turning, dt=1 / 15)
    k = next(i for i, q in enumerate(a) if q.own.get("hold"))
    assert k < 900 * 15 / 3 and far(a[k:]) < 0.1


def test_too_much_current_says_so_and_carries_her_off():
    m = ship("PSV")
    a = run(m, lambda s: Controls(stop=s.t == 0.0), 200.0, sea=Sea((0.0, 1.6)), dt=1 / 15)
    assert a[-1].own["cannot_hold"] and 50.0 < a[-1].y < 200.0
    trk = P.plan(D.Drive(m.kind, m.name, [D.Piece(kind="wait", seconds=60.0)]), m, 25.0, Sea((0.0, 1.6)))
    assert trk.y[-1] > 10.0


def test_without_dp_she_drifts_with_the_current():
    m = ship("TUG")
    a = run(m, lambda s: Controls(stop=s.t == 0.0), 300.0, sea=Sea((0.0, 1.0)), dt=1 / 15)
    assert a[-1].own["mode"] == "idle" and a[-1].y == pytest.approx(300.0, abs=6.0) and not a[-1].own["hold"]


# ---- wind

@pytest.mark.parametrize("key", DRIVEN)
def test_wind_carries_her_a_few_per_cent_of_itself_and_turns_her_across_it(key):
    m = ship(key)
    a = run(m, Controls(), 900.0, sea=Sea(wind=(0.0, 10.0)), dt=0.1)[-1]
    assert 0.2 < a.v < 0.8 and abs(a.u) < 0.01                           # 2 … 8 % of the wind
    b = run(m, Controls(), 3600.0, sea=Sea(wind=(10.0, 0.5)), dt=0.1)[-1]
    assert abs(math.degrees(D.wrap(b.heading))) == pytest.approx(87.0, abs=6.0)
    fast = run(m, Controls(go=1.0), 6 * m.vessel.accel_s, sea=Sea(wind=(0.0, 10.0)), dt=0.1)[-1]
    assert abs(fast.v) < 0.6 * a.v                                       # sailing, her hull holds her


# ---- along a line

@pytest.mark.parametrize("key", DRIVEN)
def test_a_line_in_still_water_is_kept_and_ends_where_it_ends(key):
    m = ship(key)
    g = max(1.6 * m.radius, 1.5 * m.length)
    pts = [(0, 0), (2 * g, 0), (4 * g, g), (6 * g, g)]
    trk = course(m, pts, 0.8 * m.cruise_speed)
    assert np.abs(trk.off).max() < max(0.1 * m.length, 1.6) and end_off(trk, pts) < 0.02 * m.length + 0.1
    assert not [n for n in trk.notes if "keeps within" not in n]


@pytest.mark.parametrize("key,deg", [(k, 90) for k in DRIVEN] + [(k, d) for k in ("RIB", "TUG", "YACHT", "PSV") for d in (0, 180)])
def test_a_line_in_a_current_from_standstill_to_standstill(key, deg):
    m = ship(key)
    c = min(1.0, 0.35 * m.cruise_speed)
    a = math.radians(deg)
    pts = [(0, 0), (6 * m.length, 0)]
    trk = course(m, pts, 0.7 * m.cruise_speed, Sea((c * math.cos(a), c * math.sin(a))))
    n = len(trk)
    assert np.abs(trk.off).max() < 0.36 * m.length and np.abs(trk.off[n // 2:]).max() < 0.15 * m.length
    assert end_off(trk, pts) < 0.12 * m.length
    assert not [t for t in trk.notes if "stops" in t]
    turned = np.abs(np.degrees(trk.heading))
    assert turned.max() < (1.0 if deg != 90 else 88.0)                   # a current from ahead or astern: her bow stays


@pytest.mark.parametrize("key,kn", [("CTV", 10.0), ("PSV", 8.0), ("TUG", 6.0)])
def test_the_crab_angle_is_the_speed_triangles(key, kn):
    m, cur = ship(key), 0.7
    trk = course(m, [(0, 0), (25 * m.length, 0)], kn * KN, Sea((0.0, cur)))
    i = slice(int(0.45 * len(trk)), int(0.55 * len(trk)))
    vx = np.gradient(trk.x, 0.1)[i]
    assert np.median(vx) == pytest.approx(kn * KN, rel=0.01)
    assert np.median(np.degrees(trk.heading[i])) == pytest.approx(-math.degrees(math.atan2(cur, np.median(vx))), abs=0.6)
    assert np.abs(trk.off[i]).max() < 0.1


def test_wind_on_the_beam_is_steered_against():
    m = ship("YACHT")
    trk = course(m, [(0, 0), (20 * m.length, 0)], 2.0, Sea(wind=(0.0, 12.0)))
    i = slice(len(trk) // 3, len(trk) // 2)
    assert np.abs(trk.off[i]).max() < 0.5 and np.median(np.degrees(trk.heading[i])) < -5.0


def test_a_current_stronger_than_she_is():
    with pytest.raises(ValueError, match="as strong as"):
        course(ship("YACHT"), [(0, 0), (100, 0)], 2.0, Sea((0.0, 4.5)))


@pytest.mark.parametrize("key", DRIVEN)
def test_astern_along_a_line(key):
    m = ship(key)
    pts = [(0, 0), (5 * m.length, 0)]
    trk = course(m, pts, 0.3 * m.cruise_speed, Sea((0.0, 0.05 * m.cruise_speed)), reverse=True, heading=math.pi)
    assert end_off(trk, pts) < 0.05 * m.length + 0.3 and np.abs(trk.off).max() < 0.1 * m.length + 0.3
    assert np.median(trk.u) < 0.0 and np.abs(np.degrees(D.wrap(trk.heading - math.pi))).max() < 40.0


@pytest.mark.parametrize("key", SLIDES)
@pytest.mark.parametrize("deg", [90, -90, 30])
def test_sideways_with_her_bow_where_it_was_asked(key, deg):
    m = ship(key)
    pts = [(0, 0), (2 * m.length, 0)]
    a = math.radians(deg)
    trk = course(m, pts, 0.3 * m.cruise_speed, heading_keys=np.array([(0.0, a), (1.0, a)]))
    assert np.abs(np.degrees(trk.heading) - deg).max() < 1.0
    assert end_off(trk, pts) < 0.08 * m.length and np.abs(trk.off).max() < 0.1 * m.length


def test_a_turn_on_the_spot_keeps_her_place_in_a_current():
    m = ship("TUG")
    keys = np.array([(0.0, 0.0), (25.0, math.radians(200))])
    trk = P.plan(D.Drive(m.kind, m.name, [D.Piece(kind="spin", heading_keys=keys)]), m, 25.0, Sea((0.4, 0.4), (5.0, 0.0)))
    assert math.degrees(trk.heading[-1]) == pytest.approx(200.0, abs=4.0)
    assert np.hypot(trk.x, trk.y).max() < 1.5
    loose = P.plan(D.Drive(m.kind, m.name, [D.Piece(kind="spin", heading_keys=keys, hold=False)]), m, 25.0, Sea((0.4, 0.4)))
    assert np.hypot(loose.x[-1], loose.y[-1]) > 8.0


def test_nothing_jumps_from_frame_to_frame():
    m = ship("MULTICAT")
    pieces = [D.Piece(np.array([(0, 0), (150, 0), (250, 60)], float)), D.Piece(kind="wait", seconds=20.0),
              D.Piece(np.array([(250, 60), (350, 160)], float), wait=5.0)]
    trk = P.plan(D.Drive(m.kind, m.name, pieces), m, 25.0, Sea((0.3, 0.4), (6.0, -4.0)))
    v = np.hypot(np.diff(trk.x), np.diff(trk.y)) * 25.0
    assert v.max() < m.u_top + 0.6 and np.abs(np.diff(v)).max() < 0.1
    assert np.abs(np.diff(trk.heading)).max() * 25.0 < 1.5 * m.limits(m.cruise_speed).yaw_max


# ---- a take, edited and driven again

def test_a_take_is_played_as_driven_edited_and_driven_again():
    V.register()
    try:
        m = DM.make("vessel", "Harbour tug")
        assert "Harbour tug" in DM.presets("vessel") and "Barge under tow" not in DM.presets("vessel")
        sea = Sea((0.0, 0.5), (0.0, 6.0))
        a = D.play(m, tap("UP", 1.0, 1.5, 2.0, 2.5, 3.0) + held("LEFT", 40.0, 46.0) + tap("SPACE", 90.0), 130.0, surface=sea)
        d, _ = F.fit(a, m)
        assert (d.kind, d.preset) == ("vessel", "Harbour tug") and DM.make(d.kind, d.preset).name == m.name
        trk = P.plan(d, m, 30.0, sea)
        n = min(len(trk), len(a))
        assert np.hypot(trk.x[:n] - a[:n, 1], trk.y[:n] - a[:n, 2]).max() < 1e-3
        i = next(i for i, p in enumerate(d.pieces) if p.kind == "drive")
        x, y = d.pieces[i].points[1]
        e = D.move_point(d, i, 1, (x + 5.0, y + 5.0))
        t2 = P.plan(e, m, 30.0, sea)
        assert np.hypot(t2.x - x - 5.0, t2.y - y - 5.0).min() < 2.0
        s, c = F.state_at(d, m, i, 1.0)[:2]
        q = D.resume(m, s, c)
        assert q.own["vm"] == pytest.approx(s.v - s.r * m.x_ref) and q.own["lever"] == pytest.approx(c.go)
        assert not q.own["new"]
    finally:
        DM._KINDS.pop("vessel", None)


def test_the_distance_to_the_line_is_said_only_when_it_shows():
    m = V.Vessel(VK.BY_KEY["CTV"])
    assert not [n for n in course(m, [(0, 0), (300, 0)], 4.0).notes if "keeps within" in n]
    corner = course(m, [(0, 0), (60, 0), (60, 60)], 8.0, Sea((1.0, 0.0)))
    assert [n for n in corner.notes if "keeps within" in n], corner.notes


def test_the_core_alone_offers_no_ships():
    """Ships join the kinds when the app starts (``blender/drive_sea.py``), and are offered only at sea (test_drive_sea.py)."""
    import subprocess
    import sys
    code = "from fresing_render.core import drive_models as M; print('vessel' in M.kinds())"
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert out.stdout.strip().endswith("False"), out.stdout + out.stderr


# ---- her propellers

def forces(k, f):
    F_ = sum(t.kw * q for t, q in zip(k.thrusters, f))
    turn = sum(t.kw * (t.ahead * k.length / 2 * q[1] - t.port * k.beam / 2 * q[0]) for t, q in zip(k.thrusters, f))
    return F_, turn, sum(t.kw for t in k.thrusters)


@pytest.mark.parametrize("key", DRIVEN)
def test_every_propeller_pushes_the_way_she_goes(key):
    k = VK.BY_KEY[key]
    for go in (1.0, -1.0):
        f, turn, kw = forces(k, V.pushes(k, go, 0, 0, 0)[0])
        assert f[0] * go > 0.4 * kw and abs(f[1]) < 1e-9 * kw and abs(turn) < 1e-9 * kw * k.length
        _, turn, _ = forces(k, V.pushes(k, go, 1.0, 0, 0)[0])
        steered = any(t.kind in ("AZIMUTH", "JET", "OUTBOARD") for t in k.thrusters)
        assert turn * go > 0.0 if steered else turn == pytest.approx(0.0, abs=1e-6)      # to port ahead, the other way astern
    if k.side:
        for side in (1.0, -1.0):
            f, turn, kw = forces(k, V.pushes(k, 0, 0, side, 0)[0])
            assert f[1] * side > 0.05 * kw and abs(turn) < 1e-6 * kw * k.length and abs(f[0]) < 1e-6 * kw
    if k.spin:
        for spin in (1.0, -1.0):
            _, turn, kw = forces(k, V.pushes(k, 0, 0, 0, spin)[0])
            assert turn * spin > 0.01 * kw * k.length
    r = np.random.default_rng(1).uniform(-1, 1, (200, 4)).T
    f = V.pushes(k, *r)
    assert np.isfinite(f).all() and np.linalg.norm(f, axis=2).max() <= 1.0 + 1e-9


def test_the_loads_of_a_sail_a_crash_stop_and_a_hold():
    m, k = ship("PSV"), VK.BY_KEY["PSV"]
    sea = Sea((0.0, 0.9))
    ev = held("UP", 0.5, 1.6) + tap("SPACE", 120.0)
    rec = D.play(m, ev, 420.0, surface=sea)
    d, _ = F.fit(rec, m)
    trk = P.plan(d, m, 25.0, sea)
    loads, jets = V.propellers(m, trk)
    assert loads.shape == jets.shape == (len(trk), len(k.thrusters)) and 0.0 <= loads.min() and loads.max() <= 1.0
    at = lambda t: int(t * 25)                                            # noqa: E731
    lever = rec[at(100) * 30 // 25, D.COL["go"]]
    assert loads[at(100), 0] == pytest.approx(math.sqrt(lever), abs=0.01) and abs(D.wrap(jets[at(100), 0] - math.pi)) < 0.01
    assert loads[at(100), 2] < 0.01                                       # the bow thrusters rest
    stopping = slice(at(121), at(140))
    assert loads[stopping, 0].max() > 0.95 and np.cos(jets[at(138), 0]) > 0.9          # full astern: the water goes ahead
    # holding against the current: everything pushes her against it, the water goes with it
    psi = trk.heading[-1]
    way = np.array([(math.cos(j + psi), math.sin(j + psi)) for j in jets[-1]])
    assert (loads[-1] > 0.2).all() and (way[:, 1] > 0.5).all()
    assert np.abs(np.diff(loads, axis=0)).max() <= 1 / 25 / V.LOAD_S + 1e-9                # nothing starts at once
    turn = np.abs(D.wrap(np.diff(jets[:, :2], axis=0)))
    assert turn.max() <= V.SWING / 25 + 1e-9


def test_loads_go_on_from_the_frame_before_and_as_commands():
    m = ship("CLV")
    sea = Sea((0.4, 0.3), (0.0, 8.0))
    trk = course(m, [(0, 0), (400, 0), (700, 200)], 2.0, sea, fps=25.0)
    loads, jets = V.propellers(m, trk)
    k = len(trk) // 2
    tail = replace(trk, **{n: getattr(trk, n)[k + 1:] for n in ("ap_go", "ap_steer", "ap_side", "ap_spin")})
    l2, j2 = V.propellers(m, tail, (loads[k], jets[k]))
    assert np.abs(l2 - loads[k + 1:]).max() < 1e-9 and np.abs(D.wrap(j2 - jets[k + 1:])).max() < 1e-9
    c = V.commands(m, trk)
    assert len(c) == len(trk) and isinstance(c[0], VW.Command) and c[k].loads == loads[k].tolist()
    assert c[k].ahead == pytest.approx(max(trk.u[k], 0.0) / KN)
    places = V.places(m.vessel)
    assert [p[0] for p in places] == [t.kind for t in m.vessel.thrusters]
    assert places[0][1] == pytest.approx(-0.9 * 65.0) and places[0][2] == pytest.approx(0.5 * 14.0)


def test_her_middle_for_the_wake_and_the_waves():
    m = ship("TUG")
    flow = (0.3, -0.5)
    trk = course(m, [(0, 0), (150, 0), (220, 90)], 3.0, Sea(flow), fps=25.0)
    s = V.sailed(m, trk)
    x, y = V.pivot(m, s.x, s.y, s.psi)
    assert np.abs(x - trk.x).max() < 1e-9 and np.abs(y - trk.y).max() < 1e-9
    assert np.hypot(s.x - trk.x, s.y - trk.y) == pytest.approx(m.length / 8)
    c, q = np.cos(s.psi), np.sin(s.psi)                                  # over the ground = through the water + the current
    i = slice(5, -5)
    assert np.abs(s.ug - (s.u + flow[0] * c + flow[1] * q))[i].max() < 0.02
    assert np.abs(s.vg - (s.v - flow[0] * q + flow[1] * c))[i].max() < 0.02
