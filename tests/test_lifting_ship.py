"""Task 0858a: a crane on a ship's deck – the sums of ``core/lifting_ship.py`` and the rows C11 – C16 against hand calculations
and the numbers of study 0616 (its invented vessel CV-95, its crane KB-200's boom head, its winch and passive unit)."""

from __future__ import annotations

import dataclasses
import json
import math
import re

import numpy as np
import pytest

from fresing_render.core import lifting as L, lifting_ship as K, sea, vessel_motion as VM, vessel_track as VT

TIP = (18.0, 22.0, 18.96)            # study 0616: the boom head 11 m outside the side, 14 m from the foot
FOOT = (18.0, 8.0, 8.70)
WINCH = K.Winch(speed=2.0, accel=1.5, delay=0.1, falls=1)
UNIT = K.Unit(stroke=5.0, period=30.0, load_min=2000.0, load_max=10000.0)
CHARTS = [L.Chart([10, 14, 20], [15e3, 12e3, 8e3], {"hs": h}) for h in (1.5,)] + [
    L.Chart([10, 14, 20], [13e3, 10e3, 6e3], {"hs": 3.5})]


def cv95(state="ROUGH", strength=1.0):
    st = VM.Settings(state=state, heading="BOW", strength=strength, length=95.0, beam=22.0)
    return VM.motion(st, VM.waves_from_tuples(sea.of_state(state)))


@pytest.fixture(scope="module")
def rough():
    return K.still(cv95())


def lift(**kw):
    """A lift with everything entered, green on a calm sea."""
    base = dict(tip=TIP, foot=FOOT, load=6000.0, rigging=100.0, hook_block=300.0, rope=60.0, mode=K.ACTIVE, winch=WINCH,
                unit=UNIT, charts=CHARTS, hs=1.0, off_limit=6.0, side_limit=6.0, allowed=0.5, daf=1.3)
    return K.Lift(**{**base, **kw})


def by_id(deck, lf):
    rs = K.rows(deck, lf)
    assert [r.check for r in rs] == ["C11", "C12", "C13", "C14", "C15", "C16"]
    return {r.check: r for r in rs}


def sine(amp, period, seconds=300.0, dt=0.02):
    return amp * np.sin(2 * math.pi * np.arange(0.0, seconds, dt) / period)


def heaving(amp, period, seconds=600.0, lead=600.0, roll=0.0):
    """A deck that only heaves (and rolls, degrees) as one sine."""
    w = 2 * math.pi / period
    ch = lambda a: VM.Channel(0.0, [(a, w, 0.0)] if a else [])
    return K.still(VM.Motion(ch(amp), ch(math.radians(roll)), ch(0.0)), seconds=seconds, lead=lead)


# ---- 0 · the study's numbers ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("state, strength, rise, speed, accel, act, act_share, pas, pas_share", [
    ("CALM", 1.0, 0.68, 0.45, 0.31, 0.045, 0.933, 0.12, 0.821),
    ("ROUGH", 1.0, 2.17, 1.50, 1.11, 0.150, 0.933, 0.38, 0.822),
    ("ROUGH", 1.5, 3.27, 2.26, 1.68, 1.081, 0.916, 4.99, -0.453)])
def test_the_studys_numbers_come_back(state, strength, rise, speed, accel, act, act_share, pas, pas_share):
    """0616 ``data.json``: ten minutes without a lead; its passive numbers leave the first 30 s out."""
    d = K.still(cv95(state, strength), lead=0.0)
    z = d.place(TIP)[:, 2]
    v, a = d.rates(TIP)
    assert K.swing_through(z) == pytest.approx(rise, abs=0.006)
    assert np.abs(v[:, 2]).max() == pytest.approx(speed, abs=0.006)
    assert np.abs(a[5:-5, 2]).max() == pytest.approx(accel, abs=0.01)
    h = K.active(z, d.dt, WINCH)
    assert K.swing_through(h.left) == pytest.approx(act, abs=0.003)
    assert K.taken_out(z, h.left) == pytest.approx(act_share, abs=0.002)
    p = K.passive(z, d.dt, UNIT)
    assert K.swing_through(p.left[1500:]) == pytest.approx(pas, abs=0.01)
    assert K.taken_out(z[1500:], p.left[1500:]) == pytest.approx(pas_share, abs=0.003)
    if strength > 1:                                             # on its end stops 6 % of the time, worse than off
        assert p.at_limit == pytest.approx(0.06, abs=0.005) and pas > rise
        assert h.at_limit == pytest.approx(0.01, abs=0.002)
    else:
        assert p.at_limit == 0.0 and h.at_limit == 0.0


def test_falls_and_delays_as_in_the_study():
    d = K.still(cv95(), lead=0.0)
    z = d.place(TIP)[:, 2]
    for falls, share in ((2, 0.487), (4, 0.035)):
        h = K.active(z, d.dt, dataclasses.replace(WINCH, falls=falls))
        assert K.taken_out(z, h.left) == pytest.approx(share, abs=0.005)
        assert np.abs(h.speed).max() * falls <= WINCH.speed + 1e-9
        assert h.line == pytest.approx(falls * h.paid)
    for v, share in ((0.5, 0.341), (1.0, 0.82)):
        assert K.taken_out(z, K.active(z, d.dt, dataclasses.replace(WINCH, speed=v)).left) == pytest.approx(share, abs=0.003)
    assert K.taken_out(z, K.active(z, d.dt, K.Winch(10, 50, 0.4, 1)).left) == pytest.approx(0.733, abs=0.003)


# ---- 1 · a point on a ship ------------------------------------------------------------------------------------------

def test_turn_lifts_starboard_and_lowers_the_stern():
    s, c = math.sin(math.radians(10)), math.cos(math.radians(10))
    assert K.turn(math.radians(10), 0.0) @ [0, 1, 0] == pytest.approx([0, c, s])
    assert K.turn(0.0, math.radians(10)) @ [1, 0, 0] == pytest.approx([c, 0, -s])


def test_speed_and_acceleration_of_a_sine_by_hand():
    """±2.5 m every 8.5 s: 2π · 2.5 / 8.5 = 1.848 m/s and 4π² · 2.5 / 8.5² = 1.366 m/s², at the ends of the row as well."""
    for dt in (0.02, 0.1):
        t = np.arange(0.0, 85.0, dt)
        w = 2 * math.pi / 8.5
        v, a = K.rates(2.5 * np.sin(w * t), dt)
        assert v == pytest.approx(2.5 * w * np.cos(w * t), abs=1e-3)
        assert a == pytest.approx(-2.5 * w * w * np.sin(w * t), abs=2e-3)
        assert v.max() == pytest.approx(1.848, abs=1e-3) and a.max() == pytest.approx(1.366, abs=2e-3)


def test_a_bow_the_other_way_is_the_same_ship():
    """The rig turns a ship about the world's axes whatever way she points: starboard of a bow at +x lies at -y."""
    m = cv95()
    a, b = K.still(m, 30, 0), K.still(m, 30, 0, bow_az=0.0)
    q = np.array([18.0, 22.0, 19.0])
    assert b.place(q) == pytest.approx(a.place([-q[0], -q[1], q[2]]))


def test_a_ship_under_way_that_stands_is_the_ship_lying_there():
    spec_rows = [w.as_tuple() for w in VM.waves_from_tuples(sea.of_state("ROUGH"))]
    resp = VM.response(95.0, 22.0)
    t = VM.T0 + 0.04 * np.arange(1501)
    for psi in (math.pi, 0.6):
        tr = VT.from_places(t, np.full(len(t), 5.0), np.full(len(t), -7.0), np.full(len(t), psi))
        ride = VM.ride(spec_rows, tr, resp)
        d = K.sailing(tr, ride, counts_from=VM.T0 + 20.0)
        assert d.lead == pytest.approx(20.0) and d.seconds == pytest.approx(40.0)
        m, _z = VM.steady(spec_rows, resp, 5.0, -7.0, psi, whole=True)
        s = m.sample(t)
        # by hand: a point 40 m aft on the middle line rises by heave - 40 sin(pitch), and lies 40 cos(pitch) astern
        p = d.place((40.0, 0.0, 0.0))
        assert p[:, 2] == pytest.approx(s["heave"] - 40.0 * np.sin(s["pitch"]), abs=1e-4)
        assert p[:, 2] == pytest.approx(ride.heave - 40.0 * np.sin(ride.pitch), abs=1e-9)
        assert p[:, 0] - 5.0 == pytest.approx(-40.0 * np.cos(s["pitch"]) * math.cos(psi), abs=1e-4)


def test_sailing_a_circle_pushes_outwards():
    """5 m/s on a circle of 100 m: v² / r = 0.25 m/s² towards the middle."""
    t = 0.05 * np.arange(1000)
    a = 5.0 * t / 100.0
    tr = VT.from_places(t, 100 * np.cos(a), 100 * np.sin(a), a + math.pi / 2)
    z = np.zeros(len(t))
    acc = K.sailing(tr, VM.Ride(z, z, z, z)).rates((0, 0, 0))[1]
    assert np.hypot(acc[:, 0], acc[:, 1]) == pytest.approx(0.25, abs=1e-5)


@pytest.mark.parametrize("break_it, words", [
    (dict(t=lambda t: t * 6.0), "at least every"), (dict(t=lambda t: t ** 2), "equal steps"),
    (dict(o=lambda o: o * np.nan), "not a number"), (dict(o=lambda o: o[:-1]), "one place")])
def test_a_motion_that_cannot_be_judged_is_refused(break_it, words):
    d = K.still(cv95(), 10, 0)
    parts = {k: break_it.get(k, lambda v: v)(getattr(d, k)) for k in ("t", "o", "R")}
    with pytest.raises(ValueError, match=words):
        K.Deck(**parts)


# ---- 2 · compensation -----------------------------------------------------------------------------------------------

def test_a_winch_inside_its_limits_leaves_nothing():
    h = K.active(sine(1.0, 8.0), 0.02, K.Winch(2.0, 3.0, 0.0, 1), 500)
    assert np.abs(h.left[500:]).max() < 1e-4 and h.at_limit == 0.0


@pytest.mark.parametrize("dt", [0.02, 0.04, 0.1])
@pytest.mark.parametrize("delay", [0.03, 0.10, 0.25])
def test_the_reaction_time_by_hand_whatever_the_step(dt, delay):
    """1 m, 8 s, followed τ late leaves 2 · sin(π τ / 8): 0.0785 m at 0.10 s – also when τ is no whole number of steps."""
    z = sine(1.0, 8.0, dt=dt)
    h = K.active(z, dt, K.Winch(5.0, 50.0, delay, 1), len(z) // 3)
    assert np.abs(h.left[len(z) // 3:]).max() == pytest.approx(2 * math.sin(math.pi * delay / 8.0), rel=0.01)


def test_a_slow_winch_leaves_at_least_what_a_triangle_leaves():
    """0.3 m/s moves at most 0.3 · 8 / 4 = 0.6 m either way in 8 s: 0.4 m of 1 m stays at least."""
    z = sine(1.0, 8.0)
    left = [K.swing_through(K.active(z, 0.02, K.Winch(v, 5.0, 0.0, 1), 1000).left[1000:]) for v in (1.0, 0.7, 0.5, 0.3)]
    assert left == sorted(left) and left[0] < 1e-3 and left[-1] >= 0.4


@pytest.mark.parametrize("wave, own", [(8.0, 20.0), (11.0, 20.0), (8.0, 8.0), (14.0, 10.0), (8.0, 30.0)])
def test_a_passive_unit_follows_the_formula(wave, own):
    z = sine(0.8, wave, 1200.0)
    h = K.passive(z, 0.02, K.Unit(1e6, own), len(z) // 2)
    want = K.transmissibility(own / wave, K.UNIT_DAMPING)
    assert np.abs(h.left[len(z) // 2:]).max() / 0.8 == pytest.approx(want, rel=0.01)
    a = np.abs(h.accel[len(z) // 2:]).max()                       # the load's own: (2π / T)² of what is left
    assert a == pytest.approx(0.8 * want * (2 * math.pi / wave) ** 2, rel=0.01)


def test_transmissibility_by_hand():
    assert K.transmissibility(0.0, 0.15) == 1.0
    assert K.transmissibility(math.sqrt(2), 0.4) == pytest.approx(1.0)
    assert K.transmissibility(1.0, 0.15) == pytest.approx(math.sqrt(1.09) / 0.3)
    assert K.transmissibility(2.5, 0.0) == pytest.approx(1 / 5.25)


def test_the_end_stops_hold():
    h = K.passive(sine(2.0, 10.0), 0.02, K.Unit(1.0, 22.0))
    assert np.abs(h.paid).max() == pytest.approx(0.5) and h.at_limit > 0.05


def test_gas_spring_by_hand():
    """8 t on 200 bar: A = 8000 · 9.80665 / 2e7 = 0.0039227 m²; 0.5 m³: k = 1.4 · 2e7 · A² / 0.5 = 861.7 N/m, T = 19.14 s."""
    A = 8000 * L.G / 200e5
    assert K.gas_spring(200e5, A, 0.5) == pytest.approx(861.7, abs=0.2)
    assert K.gas_period(8000, 200e5, 0.5) == pytest.approx(19.14, abs=0.01)
    assert K.gas_volume(8000, 200e5, 30.0) == pytest.approx(1.23, abs=0.005)            # the study's
    assert K.gas_volume(8000, 200e5, K.gas_period(8000, 200e5, 0.5)) == pytest.approx(0.5)


def test_rope_bounce_and_picking_up_by_hand():
    """100 t + as much water on 2,000 m, EA 60 MN: 2π √(2e5 · 2000 / 6e7) = 16.2 s. 10 t lifted at 1 m/s on 1 MN/m:
    √(1e6 · 1e4) = 100 kN on 98.07 kN: × 2.02."""
    assert K.rope_period(1e5, 6e7, 2000.0, 1e5) == pytest.approx(16.22, abs=0.01)
    assert K.pick_up_factor(1e4, 1e6, 1.0) == pytest.approx(2.0197, abs=1e-4)
    assert K.pick_up_factor(1e4, 1e6, 0.0) == 1.0


# ---- 3 · leads ------------------------------------------------------------------------------------------------------

def test_leads_by_hand():
    """Starboard 5° down: a boom to starboard sees 5° off-lead, one to the stern 5° side-lead (to its left)."""
    down = -K.turn(math.radians(-5), 0.0)[2, :]
    assert K.lead_angles(down, 90.0) == (pytest.approx(5.0), pytest.approx(0.0, abs=1e-9))
    assert K.lead_angles(down, 0.0) == (pytest.approx(0.0, abs=1e-9), pytest.approx(5.0))
    assert K.lead_angles(down, 270.0)[0] == pytest.approx(-5.0)            # to port: the load leans to the crane
    assert K.moment_arm(14.0, 12.0, 4.0) == pytest.approx(14.803, abs=1e-3)
    assert K.pendulum_period(30.0) == pytest.approx(10.99, abs=0.01)
    assert K.pendulum_length(K.pendulum_period(30.0)) == pytest.approx(30.0)


def test_the_studys_leads(rough):
    """0616: 4.0° / 1.5° over the side, plumb rope; lever arm 14.66 m."""
    d = rough.into(np.tile([0.0, 0.0, -1.0], (len(rough.t), 1)))
    off, side = K.lead_angles(d, 90.0)
    assert np.abs(off).max() == pytest.approx(4.0, abs=0.02) and np.abs(side).max() == pytest.approx(1.5, abs=0.02)
    assert K.moment_arm(14.0, 10.26, off).max() == pytest.approx(14.66, abs=0.02)


def test_the_swing_by_hand():
    """±0.2 m sideways every 11 s, 5 m of rope: q = 4.487 / 11; 0.2 q² / (1 − q²) = 0.040 m. In step: a / (2 ζ) = 5 m."""
    t = np.arange(0.0, 1200.0, 0.02)
    u = np.c_[0.2 * np.sin(2 * math.pi * t / 11.0), np.zeros(len(t))]
    q = K.pendulum_period(5.0) / 11.0
    s = K.swing(u, 0.02, 5.0)[len(t) // 2:]
    assert np.abs(s[:, 0]).max() == pytest.approx(0.2 * q * q / (1 - q * q), rel=0.02) and not s[:, 1].any()
    s = K.swing(u, 0.02, K.pendulum_length(11.0))[len(t) // 2:]
    assert np.abs(s[:, 0]).max() == pytest.approx(0.2 / (2 * K.SWING_DAMPING), rel=0.02)


# ---- 4 · slewing ----------------------------------------------------------------------------------------------------

def test_no_go_areas_across_the_stern():
    s = K.Slewing(areas=[K.Area("House", 150, 210), K.Area("Mast", 350, 20)])
    assert s.blocked(0) == ["Mast"] and s.blocked(360) == ["Mast"] and s.blocked(-10) == ["Mast"]
    assert s.blocked(20) == ["Mast"] and s.blocked(350) == ["Mast"] and s.blocked(180) == s.blocked(-180) == ["House"]
    assert s.blocked(21) == [] == s.blocked(349) and s.blocked(379.9) == ["Mast"]
    assert s.crossed(300, 400) == ["Mast"] and s.crossed(340, 30) == ["House"] and s.crossed(30, 140) == []
    assert s.crossed(140, -40) == ["Mast"] and s.crossed(30, 400) == ["House", "Mast"]
    assert s.way(30, 140) == pytest.approx(110) and s.way(30, 340) is None and s.way(30, 180) is None


def test_the_slew_range():
    s = K.Slewing(300, 60)                                       # 120 degrees across the stern
    assert s.blocked(0) == s.blocked(300) == s.blocked(60) == s.blocked(-60) == []
    assert s.blocked(61) == s.blocked(180) == s.blocked(299) == ["outside the slew range"]
    assert s.way(310, 50) == pytest.approx(100) and s.way(50, 310) == pytest.approx(-100)
    assert s.crossed(310, 50) == ["outside the slew range"]      # straight on in numbers: back round the bow
    assert K.Slewing(0, 360).crossed(0, 720) == [] and K.Slewing().crossed(-500, 500) == []
    assert K.Slewing(areas=[K.Area("All", 0, 360)]).blocked(77) == ["All"]
    for bad in (dict(first=10), dict(first=10, last=10), dict(first=0, last=math.nan)):
        with pytest.raises(ValueError):
            K.Slewing(**bad)


def test_an_area_round_something_across_the_stern():
    a = K.area_round("Winch", (0, 0), [(10, -2), (10, 2), (14, 2), (14, -2)], margin=5.0)
    half = math.degrees(math.atan2(2, 10)) + 5
    assert a.first == pytest.approx(360 - half) and a.last == pytest.approx(360 + half)
    assert K.Slewing(areas=[a]).blocked(0) == ["Winch"] and K.Slewing(areas=[a]).blocked(half + 0.1) == []
    with pytest.raises(ValueError, match="in the middle"):
        K.area_round("House", (0, 0), [(5, 5), (-5, 5), (-5, -5), (5, -5)])


# ---- 5 · the rows ---------------------------------------------------------------------------------------------------

def test_everything_entered_on_a_calm_sea_is_green():
    r = by_id(K.still(cv95("CALM")), lift(rope=100.0))
    assert {k: v.status for k, v in r.items()} == dict.fromkeys(r, L.OK), [v.message for v in r.values()]
    assert r["C11"].use == pytest.approx(6400 / 12000)


MISSING = [("C11", dict(hs=None)), ("C11", dict(charts=[])), ("C11", dict(charts=[L.Chart([10, 40], [50e3, 40e3])])),
           ("C12", dict(off_limit=None)), ("C12", dict(side_limit=None)), ("C12", dict(rope=None)),
           *[(c, dict(winch=dataclasses.replace(WINCH, **{f: None}))) for f, cs in (
               ("speed", ("C13", "C14", "C15")), ("accel", ("C13", "C14", "C15")), ("falls", ("C13", "C14", "C15")),
               ("delay", ("C14", "C15"))) for c in cs],
           ("C13", dict(mode=K.OFF)), ("C13", dict(mode=K.PASSIVE)),
           ("C14", dict(allowed=None)), ("C14", dict(mode=K.TENSION)),
           *[("C14", dict(mode=K.PASSIVE, unit=dataclasses.replace(UNIT, **{f: None}))) for f in
             ("stroke", "period", "load_min", "load_max")],
           ("C15", dict(daf=None)), ("C16", dict(rope=None))]


@pytest.mark.parametrize("row, change", MISSING)
def test_a_missing_input_is_never_green(row, change):
    r = by_id(K.still(cv95("CALM"), lead=900.0), lift(**{"rope": 100.0, **change}))[row]
    assert r.status == L.NOT_CHECKED, r.message


def test_a_limit_that_is_passed_is_red_though_something_is_missing(rough):
    r = by_id(rough, lift(off_limit=2.0, side_limit=None, rope=None, winch=K.Winch(0.5), allowed=0.1, mode=K.ACTIVE))
    assert r["C12"].status == L.RED and r["C13"].status == L.RED         # too slow on one fall: slower still on more
    assert r["C14"].status == L.NOT_CHECKED
    assert by_id(rough, lift(winch=K.Winch(5.0, 9.0)))["C13"].status == L.NOT_CHECKED


def test_a_winch_at_its_limit_is_red_not_100_percent(rough):
    """Two falls: 2 · 1.50 = 3.0 m/s asked of 2.0. It runs at 2.0 all the same: the row shows what is asked."""
    r = by_id(rough, lift(winch=dataclasses.replace(WINCH, falls=2)))
    assert r["C13"].status == L.RED and r["C13"].use == pytest.approx(1.50, abs=0.02)
    assert r["C14"].status == L.RED and r["C14"].value > 2.0


def test_a_unit_on_its_end_stops_is_red_and_the_jerk_is_said():
    r = by_id(K.still(cv95("ROUGH", 1.5)), lift(mode=K.PASSIVE, allowed=50.0, daf=9.0))
    assert r["C14"].status == L.RED and "end stops" in r["C14"].message
    assert any("more than with the compensation off" in x for x in r["C14"].notes)
    assert r["C15"].status != L.OK and any("jerk" in x for x in r["C15"].notes)
    r = by_id(K.still(cv95("CALM")), lift(mode=K.PASSIVE, load=20000.0, allowed=50.0))
    assert r["C14"].status == L.RED                              # too heavy for the unit


def test_the_chart_for_the_wave_height_is_not_counted_twice(rough):
    r = by_id(rough, lift(hs=3.5, daf=2.0))["C11"]
    assert r.use == pytest.approx(6400 / 10000) and r.details["hs_column"] == 3.5 and "not counted again" in r.notes[0]
    assert by_id(rough, lift(hs=2.0))["C11"].use == r.use        # the next higher column
    assert by_id(rough, lift(hs=3.6))["C11"].status == L.RED     # no column for such waves
    plain = [L.Chart([10, 14, 20], [15e3, 12e3, 8e3])]
    r = by_id(rough, lift(charts=plain))["C11"]                  # still water: factor, the leaning arm's row, never green
    assert r.status in (L.NOT_CHECKED, L.AMBER, L.RED) and r.limit == 8e3 and r.value == pytest.approx(6400 * 1.3)
    assert L.chart_at_sea(1000, 14, plain, 1.0, factor=1.1, daf=1.0, arm=14.0).status == L.NOT_CHECKED
    assert by_id(rough, lift(hs=0.0))["C11"].status == L.NOT_CHECKED        # wave height 0, but the ship moves


def test_weight_for_a_moment_by_hand():
    """±1 m every 8 s: (2π / 8)² = 0.617 m/s² -> × 1.063; of a DAF of 1.10: 63 %."""
    r = by_id(heaving(1.0, 8.0), lift(mode=K.OFF, daf=1.10))["C15"]
    assert r.value == pytest.approx(1.0629, abs=1e-3) and r.use == pytest.approx(0.629, abs=0.01) and r.status == L.OK
    assert by_id(heaving(1.0, 8.0), lift(mode=K.OFF, daf=1.0))["C15"].status == L.RED
    assert by_id(heaving(1.0, 8.0), lift(mode=K.ACTIVE, daf=1.10))["C15"].value == pytest.approx(1.0629, abs=1e-3)


def test_a_short_stretch_is_never_green():
    r = by_id(K.still(cv95("CALM"), seconds=60.0), lift(rope=100.0))
    assert all(r[k].status == L.NOT_CHECKED for k in ("C12", "C13", "C14", "C15", "C16"))
    assert by_id(K.still(cv95("CALM"), lead=20.0), lift(rope=100.0))["C12"].status == L.NOT_CHECKED


def test_the_swing_warns_in_step():
    d = heaving(0.0, 11.0, roll=1.0)
    for rope, status in ((30.0, L.AMBER), (17.0, L.AMBER), (46.0, L.AMBER), (100.0, L.OK), (5.0, L.OK), ((5.0, 100.0), L.AMBER)):
        r = L.swing_in_step(rope, d.periods)
        assert r.status == status, r.message
    assert list(d.periods) == ["roll"] and d.periods["roll"] == pytest.approx((11.0, 11.0), abs=0.6)


def test_a_deck_of_her_own_does_not_move_against_the_hook(rough):
    """Lifting off the crane's own deck right under the tip: the ship's heave drops out."""
    on_deck = (TIP[0], TIP[1], 5.0)
    n = K.work_out(rough, lift(mode=K.OFF, against=rough, at=on_deck, stiffness=2e6))
    assert n.rise == pytest.approx(2.17, abs=0.01) and n.asked_speed < 0.03


def test_a_boat_alongside_and_constant_tension(rough):
    """0616: a supply boat alongside: ±2.5 m and 1.77 m/s against the tip, 0.18 m not followed."""
    st = VM.Settings(state="ROUGH", heading="BOW", length=60.0, beam=14.0, roll_period=8.0, centre=(18.0, 33.0))
    boat = K.still(VM.motion(st, VM.waves_from_tuples(sea.of_state("ROUGH"))), origin=(18.0, 33.0, 0.0))
    lf = lift(mode=K.TENSION, against=boat, at=(0.0, -3.0, 2.5), allowed=0.3)
    n = K.work_out(rough, lf)
    assert K.swing_through(n.series["asked"]) == pytest.approx(2.50, abs=0.03) and n.asked_speed == pytest.approx(1.77, abs=0.03)
    assert n.left == pytest.approx(0.18, abs=0.01)
    r = by_id(rough, lf)
    assert r["C14"].status == L.OK and r["C15"].status == L.NOT_CHECKED and "stiffness" in r["C15"].message
    # with the stiffness the jerk counts: following eases it, compensation off makes it large
    soft = K.work_out(rough, dataclasses.replace(lf, stiffness=1e6)).pick_up
    hard = K.work_out(rough, dataclasses.replace(lf, stiffness=1e6, mode=K.OFF)).pick_up
    assert 1.0 < soft < 1.4 and hard == pytest.approx(K.pick_up_factor(6400, 1e6, n.asked_speed))


def test_a_passive_unit_hangs_from_the_tip_whatever_is_below(rough):
    quay = K.fixed(rough)
    world = K.work_out(rough, lift(mode=K.PASSIVE))
    on_quay = lift(mode=K.PASSIVE, against=quay, at=(TIP[0], TIP[1], 0.0), stiffness=1e6)
    assert K.work_out(rough, on_quay).left == pytest.approx(world.left)
    on_own = K.work_out(rough, lift(mode=K.PASSIVE, against=rough, at=(TIP[0], TIP[1], 5.0), stiffness=1e6))
    assert on_own.left > 1.5                                     # the load hangs still, the deck under it does not


@pytest.mark.parametrize("bad", [dict(load=-1.0), dict(load=math.nan), dict(off_limit=0.0), dict(allowed=-0.5), dict(rope=0.0),
                                 dict(daf=0.9), dict(tip=(18.0, 8.0, 19.0)), dict(mode="auto"), dict(hs=math.inf),
                                 dict(winch=K.Winch(2.0, 1.5, 0.1, 1.5)), dict(winch=K.Winch(0.0, 1.5, 0.1, 1)),
                                 dict(winch=K.Winch(2.0, 1.5, -0.1, 1)), dict(tip=(18.0, math.nan, 19.0))])
def test_a_number_that_cannot_be_is_refused(rough, bad):
    with pytest.raises(ValueError):
        K.rows(rough, lift(**bad))


def test_words_and_json(rough):
    def texts(r):
        yield from (r.title, r.message, r.words, r.formula, r.leaves_out, *r.notes)
        for p in r.parts:
            yield from texts(p)
    boat = K.fixed(rough)
    for lf in (lift(), lift(mode=K.PASSIVE), lift(mode=K.TENSION, against=boat), lift(rope=30.0, charts=[], winch=K.Winch())):
        for r in K.rows(rough, lf):
            json.dumps(r.to_dict(), allow_nan=False)
            assert r.leaves_out
            for t in texts(r):
                assert not any(re.search(rf"\b{re.escape(w)}\b", t, re.I) for w in L.FORBIDDEN_WORDS), t


# ---- 8 · after the independent tester (its own cases: test_lifting_ship_independent.py) ------------------------------------

def test_the_place_on_the_other_deck_is_never_guessed(rough):
    """A load on another deck without its place there: every row that follows it says so, the tip's own numbers stay."""
    boat = K.still(cv95("CALM"))
    r = by_id(rough, lift(against=boat, stiffness=1e6))
    for c in ("C12", "C13", "C14", "C15"):
        assert r[c].status in (L.NOT_CHECKED, L.RED), r[c].message
        assert "where on the other deck" in r[c].message + " ".join(r[c].notes)
    n = K.work_out(rough, lift(against=boat, stiffness=1e6))
    assert n.left is None and n.factor == pytest.approx(1 + n.accel / L.G)


def test_hoisting_takes_its_part_of_the_rope_speed():
    """Hook speed asked 2π · 1 / 8 = 0.785 m/s. Two falls, rope 3 m/s: 1.5 at the hook; hoisting at 0.5 leaves 1.0 (enough), at
    1.2 leaves 0.3 (not), at 1.5 nothing: the hook goes with the tip."""
    d = heaving(1.0, 8.0)
    left = [K.work_out(d, lift(winch=K.Winch(3.0, 9.0, 0.0, 2), hoisting=h)).left for h in (0.0, 0.5, 1.2, 1.5, 9.0)]
    assert left[0] < 0.01 and left[1] < 0.01
    assert left[2] >= 1.0 - 0.3 * 8 / 4 - 1e-3               # (what a triangle of 0.3 m/s cannot take away)
    assert left[3] == left[4] == pytest.approx(1.0, abs=1e-3)


def test_a_change_of_a_limit_needs_no_new_numbers(rough):
    lf = lift()
    n = K.work_out(rough, lf)
    lf.off_limit, lf.daf, lf.charts = 1.0, 1.5, []
    assert K.rows(rough, lf, n)[1].status == L.RED
    with pytest.raises(ValueError, match="another ship or lift"):
        K.rows(K.still(cv95("CALM")), lf, n)


def test_periods_show_a_swell_under_the_wind_sea():
    t = np.arange(0.0, 600.0, 0.02)
    short, long = K.energy_periods(2 * np.sin(2 * math.pi * t / 6) + np.sin(2 * math.pi * t / 16), 0.02)
    assert short == pytest.approx(6.0, abs=0.2) and long == pytest.approx(16.0, abs=1.3)


def test_one_set_up_only_for_the_wave_height_column():
    col = lambda cap, **c: L.Chart([10, 20], [cap, cap], c)
    charts = [col(9e3, boom=20.0, hs=1.5), col(5e3, boom=40.0, hs=2.0), col(8e3, boom=40.0)]
    row = lambda **k: L.chart_at_sea(4000, 12, charts, 1.0, **k)
    assert row().status == L.NOT_CHECKED and "Several charts fit" in row().message
    assert row(boom=20).limit == 9e3 and row(boom=30).limit == 5e3
    assert row(boom=50).status == L.RED                      # no boom that long
    assert L.chart_at_sea(4000, 12, charts[:1] + [col(8e3, boom=40.0)], 1.0, boom=40).status == L.NOT_CHECKED   # still water only


def test_the_worst_swing_over_the_ropes_is_the_swing_worked_out_step_by_step(rough):
    """The Fourier way for a row of ropes against ``swing`` for one: the same lean; the found length is the worst of all."""
    xy = rough.place(TIP)[:, :2]
    for rope in (6.0, 30.0, 90.0):
        s = K.swing(xy, rough.dt, rope)[rough.start:]
        w = K.worst_swing(xy, rough.dt, rough.start, rope, rope)
        assert w["lean"] == pytest.approx(math.degrees(np.hypot(*s.T).max() / rope), rel=0.01)
    d = heaving(0.0, 11.0, roll=2.0)
    w = K.worst_swing(d.place(TIP)[:, :2], d.dt, d.start, 5.0, 200.0)
    assert w["rope"] == pytest.approx(K.pendulum_length(11.0), rel=0.05) and w["grows"] > 20
    r = by_id(d, lift(rope=100.0, ropes=(25.0, 100.0)))["C16"]
    assert r.status == L.AMBER and "Worked out" in " ".join(r.notes)


def test_a_swing_well_out_of_step_does_not_grow():
    """One sine, no damping to speak of: 1 / |1 − r²| times. A quarter of the period apart that is 2.3 and 2.8."""
    d = heaving(0.0, 10.0, roll=2.0)
    xy = d.place((0.0, 10.0, 30.0))[:, :2]
    for period, grows in ((7.5, 1 / (1 - 0.75 ** 2)), (12.5, 1 / (1 - 0.8 ** 2)), (20.0, 1 / (1 - 0.5 ** 2))):
        n = K.pendulum_length(period)
        assert K.worst_swing(xy, d.dt, d.start, n, n)["grows"] == pytest.approx(grows, rel=0.05)
