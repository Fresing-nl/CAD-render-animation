"""Task 0403, independent tests (written from the brief / DESIGN, not from the implementation's choices).

Pure Python on ``core`` first (fast), then a few tests inside Blender (bpy as a module)."""

import json
import math
import os
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import sea_types as T
from fresing_render.core import vessel_motion as V
from fresing_render.core import vessel_work as W

KN = W.KNOT
HERE = os.path.dirname(__file__)


def adiff(a, b):
    """Angle difference in degrees, wrapped."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


def spec_rich():
    return S.Spec(hs=2.2, tp=7.0, toward=-30.0, spread=30.0, gamma=3.3,
                  swells=(S.Swell(1.1, 12.0, 80.0), S.Swell(0.4, 9.0, -170.0)),
                  depth=40.0, current=(0.7, 25.0), chop=0.3, seed=5, height_scale=1.2, ripples=0.8, foam=0.5,
                  wind_bft=6.0)


# ---------------------------------------------------------------------------
# sea.turned
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("deg", [0.0, 360.0, -360.0, 720.0])
def test_turned_by_whole_turns_is_the_same_sea(deg):
    s = spec_rich()
    t = S.turned(s, deg)
    assert t == s


def _dirs(s):
    return [s.toward] + [sw.toward for sw in s.swells] + [s.current[1]]


@pytest.mark.parametrize("a,b", [(30.0, 50.0), (170.0, 20.0), (-100.0, -100.0), (200.0, 200.0), (90.0, -90.0)])
def test_turning_by_a_then_b_equals_a_plus_b(a, b):
    s = spec_rich()
    one = S.turned(S.turned(s, a), b)
    two = S.turned(s, a + b)
    for x, y in zip(_dirs(one), _dirs(two)):
        assert adiff(x, y) < 1e-9
    assert one.current[0] == two.current[0]


def test_turning_180_twice_is_the_original_in_numbers():
    s = spec_rich()
    t = S.turned(S.turned(s, 180.0), 180.0)
    for x, y in zip(_dirs(t), _dirs(s)):
        assert adiff(x, y) < 1e-9
    assert np.array(S.sines(t)) == pytest.approx(np.array(S.sines(s)), abs=1e-9)


def test_the_wind_sea_swells_and_current_all_turn_and_nothing_else_changes():
    s = spec_rich()
    t = S.turned(s, 40.0)
    assert adiff(t.toward, s.toward + 40.0) < 1e-9
    for a, b in zip(t.swells, s.swells):
        assert adiff(a.toward, b.toward + 40.0) < 1e-9
        assert (a.hs, a.tp, a.spread, a.gamma) == (b.hs, b.tp, b.spread, b.gamma)
    assert adiff(t.current[1], s.current[1] + 40.0) < 1e-9
    assert t.current[0] == s.current[0]
    for f in ("hs", "tp", "gamma", "spread", "depth", "chop", "seed", "height_scale", "ripples", "foam", "wind_bft",
              "colours", "rogue"):
        assert getattr(t, f) == getattr(s, f), f


def test_the_current_vector_turns_with_the_sea():
    s = spec_rich()
    cx, cy = S.current_vector(s)
    tx, ty = S.current_vector(S.turned(s, 90.0))
    assert (tx, ty) == pytest.approx((-cy, cx), abs=1e-9)
    tx, ty = S.current_vector(S.turned(s, 180.0))
    assert (tx, ty) == pytest.approx((-cx, -cy), abs=1e-9)


def test_a_turned_sea_has_the_same_wave_energy_and_moves_the_vessel_the_same_when_the_hull_turns_too():
    """Turning the sea by 90 degrees = a beam sea on the same hull as a head sea turned: the rows' amplitudes stay."""
    s = spec_rich()
    a = np.array(S.sines(s))[:, 0]
    b = np.array(S.sines(S.turned(s, 90.0)))[:, 0]
    assert np.sort(a) == pytest.approx(np.sort(b))


# ---------------------------------------------------------------------------
# sea.motion_key
# ---------------------------------------------------------------------------

def test_the_key_of_none_is_empty():
    assert S.motion_key(None) == ""


MOVERS = {
    "hs": lambda s: replace(s, hs=s.hs + 0.5),
    "tp": lambda s: replace(s, tp=s.tp + 1.0),
    "gamma": lambda s: replace(s, gamma=s.gamma + 1.0),
    "toward": lambda s: replace(s, toward=s.toward + 10.0),
    "spread": lambda s: replace(s, spread=s.spread + 5.0),
    "swells": lambda s: replace(s, swells=s.swells[:1]),
    "swell_hs": lambda s: replace(s, swells=(replace(s.swells[0], hs=s.swells[0].hs + 0.2),) + s.swells[1:]),
    "swell_tp": lambda s: replace(s, swells=(replace(s.swells[0], tp=s.swells[0].tp + 1),) + s.swells[1:]),
    "swell_toward": lambda s: replace(s, swells=(replace(s.swells[0], toward=s.swells[0].toward + 9),) + s.swells[1:]),
    "swell_spread": lambda s: replace(s, swells=(replace(s.swells[0], spread=s.swells[0].spread + 9),) + s.swells[1:]),
    "depth": lambda s: replace(s, depth=s.depth + 20.0),
    "current_speed": lambda s: replace(s, current=(s.current[0] + 0.3, s.current[1])),
    "current_dir": lambda s: replace(s, current=(s.current[0], s.current[1] + 20.0)),
    "seed": lambda s: replace(s, seed=s.seed + 1),
    "height_scale": lambda s: replace(s, height_scale=s.height_scale + 0.3),
}

LOOKS = {
    "ripples": lambda s: replace(s, ripples=0.1),
    "foam": lambda s: replace(s, foam=0.9),
    "wind_bft": lambda s: replace(s, wind_bft=9.0),
    "colours": lambda s: replace(s, colours=((0.1, 0.1, 0.1), (0.2, 0.3, 0.4))),
}


@pytest.mark.parametrize("name", sorted(MOVERS))
def test_the_key_changes_for_everything_that_moves_things(name):
    s = spec_rich()
    assert S.motion_key(MOVERS[name](s)) != S.motion_key(s), name


@pytest.mark.parametrize("name", sorted(LOOKS))
def test_the_key_ignores_the_looks(name):
    s = spec_rich()
    assert S.motion_key(LOOKS[name](s)) == S.motion_key(s), name


def test_the_key_is_stable_for_equal_specs_and_tiny_float_noise():
    s = spec_rich()
    assert S.motion_key(s) == S.motion_key(spec_rich())
    assert S.motion_key(replace(s, hs=s.hs + 1e-9)) == S.motion_key(s)


def test_whatever_changes_the_drawn_sea_changes_the_key():
    """The key is what the rig and the sea cables are re-baked by: a look that changes nothing drawn may leave it,
    but anything that changes the rows, the crest push, the depth or the current must change it."""
    s = replace(T.type_spec("NORTH_SEA"), chop=0.1)
    for name, f in {**MOVERS, **LOOKS, "chop": lambda x: replace(x, chop=0.9)}.items():
        if name.startswith("swell_") or name == "swells":
            continue
        s2 = f(s)
        d1, d2 = S.drawn(s), S.drawn(s2)
        same = (d1.rows == d2.rows and d1.lam == d2.lam and d1.depth == d2.depth and d1.current == d2.current)
        if not same:
            assert S.motion_key(s2) != S.motion_key(s), f"{name} changes the drawn sea but not the key"


# ---------------------------------------------------------------------------
# vessel_motion: heading_of_deg, key
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("h,deg", sorted(V.HEADING_DEG.items()))
def test_every_heading_round_trips_either_side(h, deg):
    assert V.heading_of_deg(deg) == h
    assert V.heading_of_deg(-deg) == h
    assert V.heading_of_deg(deg + 360.0) == h
    assert V.heading_of_deg(deg - 360.0) == h
    assert V.heading_of_deg(-deg - 360.0) == h


def test_heading_tolerance_edges_and_own_angle():
    assert V.heading_of_deg(45.4) == "BOW" and V.heading_of_deg(44.6) == "BOW"
    assert V.heading_of_deg(-45.4) == "BOW" and V.heading_of_deg(-44.6) == "BOW"
    assert V.heading_of_deg(45.7) is None and V.heading_of_deg(-44.2) is None
    assert V.heading_of_deg(20.0) is None and V.heading_of_deg(-110.0) is None
    assert V.heading_of_deg(0.4) == "HEAD" and V.heading_of_deg(-0.4) == "HEAD"
    assert V.heading_of_deg(180.0) == "FOLLOWING" and V.heading_of_deg(-180.0) == "FOLLOWING"
    assert V.heading_of_deg(179.7) == "FOLLOWING" and V.heading_of_deg(-179.7) == "FOLLOWING"
    assert V.heading_of_deg(90.0, tol=0.0) == "BEAM"
    assert V.heading_of_deg(91.0, tol=2.0) == "BEAM"


def test_custom_key_has_no_sea_part_and_is_the_old_format():
    st = V.Settings(state="ROUGH", heading="BOW", strength=1.0, length=124.0, beam=28.0, roll_period=11.0,
                    centre=(1.0, -2.0))
    old = ("v2|ROUGH|BOW|1.0000|124.000|28.000|11.000|1.000|-2.000")
    assert V.key(st) == old
    assert "sea" not in V.key(replace(st, sea=""))
    assert V.key(replace(st, bow_az=0.0)) == old + "|bow0"
    wind = replace(st, state="WIND", bft=5.0)
    assert V.key(wind) == "v2|WIND|BOW|1.0000|124.000|28.000|11.000|1.000|-2.000|5.000"


def test_a_type_key_differs_from_custom_and_follows_the_sea_key():
    st = V.Settings(state="ROUGH")
    k0 = V.key(st)
    k1 = V.key(replace(st, sea="abcd1234"))
    k2 = V.key(replace(st, sea="abcd1235"))
    assert k1.startswith(k0) and "|sea" in k1 and k1 != k2 != k0


# ---------------------------------------------------------------------------
# vessel_motion.spec_motion
# ---------------------------------------------------------------------------

def wave(amp, lam, dx, dy, phase=0.0):
    k = 2 * math.pi / lam
    return (amp, dx, dy, k, phase)


def peaks(rows, length=124.0, beam=28.0, **kw):
    m, z = V.spec_motion(rows, length, beam, **kw)
    return V.measure(m, 300.0, 0.05), m, z


def test_no_rows_no_motion():
    m, z = V.spec_motion([], 124.0, 28.0)
    for ch in (m.heave, m.roll, m.pitch):
        assert ch.terms == [] and ch.base == 0.0
    r = V.measure(m, 20.0, 0.1)
    assert r["roll"] == 0 and r["pitch"] == 0 and r["heave"] == 0
    m, _ = V.spec_motion([wave(0.0, 80, 1, 0)], 124.0, 28.0)
    assert m.heave.terms == [] and m.roll.terms == [] and m.pitch.terms == []


def test_a_long_wave_lifts_a_short_hull_by_its_own_height():
    p, m, _ = peaks([wave(1.0, 600.0, 0.6, 0.8)], length=20.0, beam=6.0)
    assert p["heave"] == pytest.approx(1.0, rel=0.06)


def test_strength_scales_every_channel_linearly():
    rows = [wave(1.0, 90.0, 0.6, 0.8), wave(0.5, 60.0, 0.0, 1.0, 1.0)]
    p1, *_ = peaks(rows, strength=1.0)
    p2, *_ = peaks(rows, strength=2.0)
    p0, *_ = peaks(rows, strength=0.0)
    for ch in ("roll", "pitch", "heave"):
        assert p2[ch] == pytest.approx(2.0 * p1[ch], rel=1e-6)
        assert p0[ch] == 0.0
    pn, *_ = peaks(rows, strength=-3.0)       # (negative = still)
    assert pn["roll"] == 0.0 and pn["heave"] == 0.0


def test_scaling_the_sea_scales_heave_and_pitch_but_roll_grows_less_than_linearly():
    """Roll damping grows with the roll (Q3): doubling every amplitude gives double heave and pitch (fixed damping)
    but less than double roll."""
    rows1 = [wave(1.0, 120.0, 0.0, 1.0), wave(0.6, 90.0, 0.6, 0.8, 2.0)]
    rows2 = [(2 * r[0],) + r[1:] for r in rows1]
    p1, _, z1 = peaks(rows1)
    p2, _, z2 = peaks(rows2)
    assert p2["heave"] == pytest.approx(2 * p1["heave"], rel=1e-6)
    assert p2["pitch"] == pytest.approx(2 * p1["pitch"], rel=1e-6)
    assert z2 > z1                                        # more damping in the bigger sea
    assert p1["roll"] < p2["roll"] < 2.0 * p1["roll"] * 0.999


def test_a_longer_hull_heaves_less_in_short_waves():
    rows = [wave(1.0, 30.0, 1.0, 0.0)]
    hs = [peaks(rows, length=L, beam=B)[0]["heave"] for L, B in ((6.0, 2.5), (25.0, 6.0), (124.0, 28.0))]
    assert hs == sorted(hs, reverse=True), hs
    assert hs[-1] < 0.3 * hs[0]


def test_head_seas_do_not_roll_and_beam_seas_do_not_pitch():
    head, *_ = peaks([wave(1.0, 100.0, 1.0, 0.0)])
    beam, *_ = peaks([wave(1.0, 100.0, 0.0, 1.0)])
    assert head["roll"] == pytest.approx(0.0, abs=1e-9) and head["pitch"] > 0.05
    assert beam["pitch"] == pytest.approx(0.0, abs=1e-9) and beam["roll"] > 0.05
    assert beam["roll"] > 1.0 and head["pitch"] < beam["roll"]


def test_bow_plus_x_and_minus_x_give_the_same_motion():
    rows = [wave(1.0, 100.0, 0.6, 0.8, 0.3), wave(0.7, 70.0, 0.8, -0.6, 1.1)]
    mirrored = [(a, -dx, dy, k, ph) for a, dx, dy, k, ph in rows]
    a, *_ = peaks(rows)
    b, *_ = peaks(mirrored)
    for ch in ("roll", "pitch", "heave", "roll_s", "pitch_s", "heave_s"):
        assert a[ch] == pytest.approx(b[ch], rel=1e-3, abs=1e-3), ch
    flipped = [(a_, dx, -dy, k, ph) for a_, dx, dy, k, ph in rows]      # port <-> starboard
    c, *_ = peaks(flipped)
    for ch in ("roll", "pitch", "heave"):
        assert a[ch] == pytest.approx(c[ch], rel=1e-3, abs=1e-3), ch


def test_adding_a_phase_shift_to_all_rows_changes_no_peak_over_a_long_window():
    rows = [wave(1.0, 100.0, 0.6, 0.8, 0.3), wave(0.7, 70.0, 0.8, -0.6, 1.1)]
    shifted = [(a, dx, dy, k, ph + 2.0) for a, dx, dy, k, ph in rows]
    a, *_ = peaks(rows)
    b, *_ = peaks(shifted)
    assert a["roll"] == pytest.approx(b["roll"], rel=0.05)


def test_the_crest_push_lowers_the_mean_level_by_the_formula():
    rows = [wave(1.0, 100.0, 1.0, 0.0), wave(0.5, 40.0, 0.0, 1.0)]
    m0, _ = V.spec_motion(rows, 124.0, 28.0)
    m1, _ = V.spec_motion(rows, 124.0, 28.0, lam=0.5)
    want = -0.5 * sum(r[3] * r[0] ** 2 for r in rows) / 2.0
    assert m0.heave.base == 0.0
    assert m1.heave.base == pytest.approx(want, rel=1e-9) and want < 0
    ms, _ = V.spec_motion(rows, 124.0, 28.0, lam=0.5, strength=0.5)
    assert ms.heave.base == pytest.approx(0.5 * want, rel=1e-9)


def test_hulls_below_the_smallest_are_clamped_not_crashing():
    p_small, *_ = peaks([wave(0.3, 8.0, 0.0, 1.0)], length=0.5, beam=0.1)
    p_min, *_ = peaks([wave(0.3, 8.0, 0.0, 1.0)], length=V.SPEC_MIN[0], beam=V.SPEC_MIN[1])
    assert p_small == p_min
    assert all(math.isfinite(v) for v in p_small.values())


def test_natural_periods_follow_the_hull():
    r0, p0 = V.natural_periods(124.0, 28.0)
    assert r0 == pytest.approx(11.0)
    r1, p1 = V.natural_periods(10.0, 3.5)
    assert r1 < r0 and p1 < p0
    assert r1 == pytest.approx(11.0 * math.sqrt(3.5 / 28.0), rel=1e-6)
    r2, _ = V.natural_periods(124.0, 40.0)           # wider than the reference: not slower
    assert r2 == pytest.approx(11.0)
    ps = [V.natural_periods(L, 10.0)[1] for L in (5, 10, 25, 60, 124, 250)]
    assert ps == sorted(ps)


def _drawn_motion(spec, length, beam):
    d = S.drawn(spec)
    m, _z = V.spec_motion([tuple(r) for r in d.rows], length, beam, lam=d.lam)
    return V.measure(m, 600.0, 0.05), m


HULLS = ((10.0, 3.5), (25.0, 7.0), (60.0, 12.0), (124.0, 28.0))


def test_harbour_a_big_ship_lies_still_and_a_small_boat_moves():
    """Owner's Q2: depends on the vessel's size. 124 m: <= ~0.05 deg roll, a few cm heave; 10 m: a few degrees roll,
    ~0.1 m heave."""
    spec = T.type_spec("HARBOUR")
    res = {h: _drawn_motion(spec, *h)[0] for h in HULLS}
    big, boat = res[(124.0, 28.0)], res[(10.0, 3.5)]
    assert big["roll"] <= 0.06, big
    assert big["heave"] <= 0.06, big
    assert 0.5 <= boat["roll"] <= 8.0, boat
    assert 0.03 <= boat["heave"] <= 0.35, boat
    assert boat["roll"] > 10 * big["roll"]
    assert boat["heave"] > 2 * big["heave"]


@pytest.mark.parametrize("tid", ["FJORD", "LAKE", "BALTIC"])
def test_sheltered_types_move_a_small_boat_more_than_a_ship(tid):
    res = {h: _drawn_motion(T.type_spec(tid), *h)[0] for h in HULLS}
    assert res[(10.0, 3.5)]["heave"] > res[(124.0, 28.0)]["heave"]
    assert res[(10.0, 3.5)]["roll"] > res[(124.0, 28.0)]["roll"]


def test_open_sea_motion_is_ordered_by_the_sea():
    def roll(tid, from_deg=None):
        v = T.type_values(tid)
        if from_deg is not None:
            v["from_deg"] = from_deg
        return _drawn_motion(T.spec_of(v, T.colours_of(tid)), 124.0, 28.0)[0]
    storm = roll("STORM", 90.0)
    severe = roll("SEVERE_STORM", 90.0)
    ns = roll("NORTH_SEA", 90.0)
    assert ns["roll"] < storm["roll"] < severe["roll"] <= 25.0
    assert 8.0 <= storm["roll"] <= 14.0, storm
    assert 12.0 <= severe["roll"] <= 22.0, severe
    assert severe["heave"] > storm["heave"] > ns["heave"]
    assert roll("HARBOUR")["roll"] < 0.1 < ns["roll"]


def test_a_turned_type_is_a_different_roll_than_unturned_but_the_same_after_turning_back():
    spec = T.type_spec("ATLANTIC")
    a = _drawn_motion(spec, 124.0, 28.0)[0]
    b = _drawn_motion(S.turned(S.turned(spec, 77.0), -77.0), 124.0, 28.0)[0]
    assert a["roll"] == pytest.approx(b["roll"], rel=1e-6)
    c = _drawn_motion(S.turned(spec, 90.0), 124.0, 28.0)[0]
    assert abs(c["roll"] - a["roll"]) > 0.05 * a["roll"]


# ---------------------------------------------------------------------------
# vessel_work (core)
# ---------------------------------------------------------------------------

def test_water_frame_no_current_is_exact():
    for kn in (0.0, 0.1, 5.0, 12.0):
        assert W.water_frame(kn) == (kn, 0.0)
        assert W.water_frame(kn, 0.0, 0.0) == (kn, 0.0)
    assert W.water_frame(0.0, 0.0, 0.0) == (0.0, 0.0)


def test_pure_head_and_following_currents():
    kw, d = W.water_frame(6.0, -1.5, 0.0)                    # the water runs aft: a head current
    assert kw == pytest.approx(6.0 + 1.5 / KN) and d == pytest.approx(0.0, abs=1e-12)
    kw, d = W.water_frame(6.0, 1.5, 0.0)
    assert kw == pytest.approx(6.0 - 1.5 / KN) and d == pytest.approx(0.0, abs=1e-12)


def test_a_still_vessel_in_a_cross_current_drifts_ninety_degrees_towards_the_side_the_current_goes():
    kw, d = W.water_frame(0.0, 0.0, 0.8)                     # the current runs to port
    assert d == pytest.approx(math.pi / 2) and kw == pytest.approx(0.8 / KN)
    kw, d = W.water_frame(0.0, 0.0, -0.8)
    assert d == pytest.approx(-math.pi / 2) and kw == pytest.approx(0.8 / KN)


def test_the_drift_grows_with_the_cross_current_and_shrinks_with_speed():
    ds = [W.water_frame(3.0, 0.0, v)[1] for v in (0.1, 0.3, 0.6, 1.0)]
    assert ds == sorted(ds) and ds[0] > 0
    ds = [W.water_frame(k, 0.0, 0.5)[1] for k in (0.0, 1.0, 3.0, 8.0)]
    assert ds == sorted(ds, reverse=True)


def test_sailing_with_the_current_at_its_speed_nothing_flows():
    assert W.water_frame(1.0 / KN, 1.0, 0.0) == (0.0, 0.0)


def test_trail_threshold_is_exactly_trail_from():
    tf = 0.7
    just_below = W.trail_knots(0.0, 0.0, tf - 1e-6, trail_from=tf)
    at = W.trail_knots(0.0, 0.0, tf, trail_from=tf)
    above = W.trail_knots(0.0, 0.0, tf + 0.2, trail_from=tf)
    assert just_below == 0.0                                  # a still vessel: none below
    assert at == pytest.approx(tf / KN)                        # at the threshold it shows (>=)
    assert above == pytest.approx((tf + 0.2) / KN)
    # direction does not matter, only the current's size
    assert W.trail_knots(0.0, 0.5, 0.5, trail_from=tf) == pytest.approx(math.hypot(0.5, 0.5) / KN)
    assert W.trail_knots(0.0, 0.3, 0.3, trail_from=tf) == 0.0


def test_trail_knots_default_threshold_is_half_a_metre_a_second():
    assert W.TRAIL_FROM == 0.5
    assert W.trail_knots(0.0, 0.0, 0.49) == 0.0
    assert W.trail_knots(0.0, 0.0, 0.5) > 0.0


def test_a_moving_vessel_below_the_threshold_is_not_slower_than_over_the_ground_and_no_current_is_plain():
    assert W.trail_knots(8.0) == 8.0
    assert W.trail_knots(8.0, 0.0, 0.0) == 8.0
    k = W.trail_knots(2.0, 0.0, 0.2)                          # below the threshold: never more than over the ground
    assert 0.0 < k <= 2.0 + 1e-12


def test_a_still_vessel_trail_is_never_negative_or_nan():
    for cu in (-2.0, -0.4, 0.0, 0.4, 2.0):
        for cv in (-2.0, 0.0, 1.0):
            for kn in (0.0, 0.2, 5.0):
                v = W.trail_knots(kn, cu, cv)
                assert math.isfinite(v) and v >= 0.0


def test_jet_coords_without_current_is_the_plain_projection():
    rng = np.random.default_rng(3)
    pu, pv = rng.normal(0, 10, 50), rng.normal(0, 10, 50)
    for ang in (0.0, 0.7, math.pi, -2.0):
        du, dv = math.cos(ang), math.sin(ang)
        s, q = W.jet_coords(pu, pv, du, dv)
        assert np.array_equal(s, pu * du + pv * dv)
        assert np.array_equal(q, -pu * dv + pv * du)
        s2, q2 = W.jet_coords(pu, pv, du, dv, (0.0, 0.0))
        assert np.array_equal(s2, s) and np.array_equal(q2, q)


def test_a_current_along_the_jet_stretches_s_and_against_it_squeezes():
    pu, pv = np.array([10.0]), np.array([0.0])
    s0, _ = W.jet_coords(pu, pv, 1.0, 0.0)
    s_with, _ = W.jet_coords(pu, pv, 1.0, 0.0, (2.0, 0.0))    # current along the jet: the boil goes further per s
    s_against, _ = W.jet_coords(pu, pv, 1.0, 0.0, (-2.0, 0.0))
    # a point at a fixed place is a SMALLER s along a jet that the current carries further (s per metre shrinks)
    assert s_with != s0 and s_against != s0
    assert (s_with - s0) * (s_against - s0) < 0               # opposite sides
    assert s_with == pytest.approx(10.0 / (1.0 + 2.0 / W.JET_SPEED))
    # across: no change in s, q shears
    s_x, q_x = W.jet_coords(pu, pv, 1.0, 0.0, (0.0, 1.5))
    assert s_x == pytest.approx(s0)
    assert q_x != pytest.approx(0.0)
    # a strong current against the jet never folds it back (finite, positive stretch)
    s_big, q_big = W.jet_coords(pu, pv, 1.0, 0.0, (-50.0, 0.0))
    assert np.all(np.isfinite(s_big)) and s_big[0] > 0


def test_jet_coords_point_on_the_sheared_line_has_q_zero():
    cur = (0.9, -0.4)
    du, dv = math.cos(0.5), math.sin(0.5)
    nu, nv = -dv, du
    s = 7.0
    pu = s * (du + cur[0] / W.JET_SPEED)
    pv = s * (dv + cur[1] / W.JET_SPEED)
    ss, qq = W.jet_coords(np.array([pu]), np.array([pv]), du, dv, cur)
    assert ss[0] == pytest.approx(s) and qq[0] == pytest.approx(0.0, abs=1e-9)


def test_drift_words():
    assert W.drift_words(5.0, 0.0, 0.0) == ""
    assert W.drift_words(0.0, 0.0, 0.0) == ""
    assert W.drift_words(0.0, 0.0, 0.2) == ""                 # a still vessel, below the threshold: nothing to say
    assert W.drift_words(0.0, 0.0, 0.9) != ""
    assert W.drift_words(0.0, 0.0, 0.3, trail_from=0.2) != ""
    port = W.drift_words(0.3, 0.0, 0.6)
    stbd = W.drift_words(0.3, 0.0, -0.6)
    assert "port" in port and "starboard" in stbd


def test_kelvin_and_trail_with_no_current_are_the_old_functions():
    xb, y = np.meshgrid(np.linspace(0, 150, 31), np.linspace(-30, 30, 25))
    assert np.array_equal(W.kelvin_at(xb, y, 8.0), W.kelvin(xb, y, 8.0))
    assert np.array_equal(W.trail_at(xb, y, 6.0, 8.0), W.trail(xb, y, 6.0, 8.0))
    assert np.array_equal(W.kelvin_at(xb, y, 8.0, 0.0, 0.0), W.kelvin(xb, y, 8.0))


def test_kelvin_runs_along_w_and_the_mirror_current_mirrors_the_picture():
    xb, y = np.meshgrid(np.linspace(0, 120, 41), np.linspace(-40, 40, 41))
    a = W.kelvin_at(xb, y, 6.0, 0.0, 0.5)
    b = W.kelvin_at(xb, -y, 6.0, 0.0, -0.5)
    assert a == pytest.approx(b, abs=1e-9)
    t1 = W.trail_at(xb, y, 6.0, 4.0, 0.0, 0.6)
    t2 = W.trail_at(xb, -y, 6.0, 4.0, 0.0, -0.6)
    assert t1 == pytest.approx(t2, abs=1e-9)


# ---------------------------------------------------------------------------
# inside Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon():
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def test_the_vessel_heading_round_trips_through_the_sea_and_custom_restores_the_key(addon):
    from fresing_render.blender import sea_settings, surroundings, vessel_motion as VM
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_crane_a.step"),
                                      quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    s.env_detail = "DETAILED"
    s.background = "SEA"
    s.vessel.enabled = True
    bpy.context.view_layer.update()

    def rkey():
        return str(VM.rig("vessel").get("fr_key", ""))

    # Custom first: the old key format
    sea_settings.apply_type(sc, "CUSTOM")
    s.sea_state = "ROUGH"
    bpy.context.view_layer.update()
    custom_key = rkey()
    assert "|sea" not in custom_key and json.loads(custom_key)["m"].startswith("v2|ROUGH|")
    assert VM.waves_from  # (exists)

    sea_settings.apply_type(sc, "NORTH_SEA")
    bpy.context.view_layer.update()
    type_key = rkey()
    assert "|sea" in type_key and type_key != custom_key
    for h, deg in V.HEADING_DEG.items():
        VM.set_waves_from(sc, h)
        assert float(s.sea.from_deg) == pytest.approx(deg)
        got, d = VM.waves_from(sc)
        assert got == h and d == pytest.approx(deg)
    s.sea.from_deg = -45.0
    VM.set_waves_from(sc, "BEAM")
    assert float(s.sea.from_deg) == pytest.approx(-90.0)         # stays on port
    VM.set_waves_from(sc, "HEAD")
    assert float(s.sea.from_deg) == pytest.approx(0.0)
    VM.set_waves_from(sc, "FOLLOWING")
    assert abs(float(s.sea.from_deg)) == pytest.approx(180.0)

    # the vessel moves differently for different headings, equally for either bow
    s.weather.bow = "NEG_X"
    s.sea.from_deg = 90.0
    bpy.context.view_layer.update()
    a = V.measure(VM.motion(sc), 120.0, 0.1)
    s.weather.bow = "POS_X"
    bpy.context.view_layer.update()
    b = V.measure(VM.motion(sc), 120.0, 0.1)
    s.weather.bow = "NEG_X"
    for ch in ("roll", "pitch", "heave"):
        assert a[ch] == pytest.approx(b[ch], rel=1e-3, abs=1e-4), ch
    s.sea.from_deg = 0.0
    head = V.measure(VM.motion(sc), 120.0, 0.1)
    assert a["roll"] > head["roll"] and head["pitch"] > a["pitch"]

    # the look of the sea changes nothing of the rig's key; back to Custom: the first key again
    k = VM.motion_key(sc)
    s.sea.foam_amount = 0.2
    s.sea.ripples = 0.3
    assert VM.motion_key(sc) == k
    sea_settings.apply_type(sc, "CUSTOM")
    s.sea_state = "ROUGH"
    bpy.context.view_layer.update()
    assert rkey() == custom_key
    assert surroundings.sea_spec(s) is None


def test_the_wake_current_in_the_vessel_frame_and_trail_from(addon):
    from fresing_render.blender import sea_settings, surroundings, world
    from fresing_render.blender import vessel_work as vw
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_thrusters.step"),
                                      quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    vw.set_up_test_model(sc)
    bpy.context.view_layer.update()
    s = sc.fresing

    sea_settings.apply_type(sc, "CUSTOM")
    assert vw.current_uv(sc) == (0.0, 0.0)
    assert "cur" not in vw.layout(sc) and "cur" not in vw.sea_key(sc)

    sea_settings.apply_type(sc, "NORTH_SEA")
    s.sea.current = 0.8
    s.sea.current_from = 90.0
    s.weather.bow = "NEG_X"
    u1, v1 = vw.current_uv(sc)
    assert math.hypot(u1, v1) == pytest.approx(0.8, abs=1e-6)
    # the same sea seen from the vessel whichever way the bow points
    s.weather.bow = "POS_X"
    u2, v2 = vw.current_uv(sc)
    assert (u2, v2) == pytest.approx((u1, v1), abs=1e-6)
    # turning the current's direction by 90 degrees rotates (u, v) by 90 degrees
    s.sea.current_from = 0.0
    u3, v3 = vw.current_uv(sc)
    assert (u3, v3) == pytest.approx((-v2, u2), abs=1e-6) or (u3, v3) == pytest.approx((v2, -u2), abs=1e-6)
    # a current "from 0" runs against the bow: it flows aft, u < 0 (types' frame: from the bow)
    assert u3 < 0 and abs(v3) < 1e-6
    s.sea.current = 0.0
    assert vw.current_uv(sc) == (0.0, 0.0)

    # trail_from: a still vessel's trail in the layout / key goes away when above the current
    s.sea.current = 0.6
    s.sea.current_from = 90.0
    s.vessel_work.mode = "STILL"
    world.apply_sea(sc, s)
    assert vw.trail_from(sc) == pytest.approx(0.5)
    assert vw.layout(sc).get("trail") == 1 and vw.sea_key(sc).get("trail") == 1
    s.vessel_work.trail_from = 0.7
    assert "trail" not in vw.layout(sc) and "trail" not in vw.sea_key(sc)
    assert vw.sea_key(sc) == {}
    s.vessel_work.trail_from = 0.59                   # just under the current: it shows
    assert vw.layout(sc).get("trail") == 1
    s.vessel_work.trail_from = 0.5
    assert "faint trail" in vw.words(sc)
    s.vessel_work.trail_from = 0.7
    assert "faint trail" not in vw.words(sc)
