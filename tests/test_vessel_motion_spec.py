"""Task 0403: the vessel on an ocean type's sea – ``core.vessel_motion.spec_motion`` (from prep 0403's prototype).

One set of hull gains gives today's tables back, the motion grows with Hs, a harbour leaves a big ship still and rocks
a small boat (owner, 11 Dec 2026), a storm's roll stays in reason, a current's Doppler reaches the vessel, the heave
follows the drawn water, and today's Calm / Rough are untouched."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402

from fresing_render.core import sea as S  # noqa: E402
from fresing_render.core import sea_types as T  # noqa: E402
from fresing_render.core import vessel_motion as V  # noqa: E402

REF = V.REFERENCE_SIZE


def _rows_of_legacy(state):
    return [w.as_tuple() for w in V.waves_from_tuples(S.of_state(state)) + V.swell(state, V.REFERENCE_HEADING)]


def _type(tid, from_deg=45.0, **change):
    v = T.type_values(tid)
    v["from_deg"] = from_deg
    v.update(change)
    return T.spec_of(v, T.colours_of(tid))


def _peaks(spec, length=REF[0], beam=REF[1]):
    m, _z = V.spec_motion(S.sines(spec), length, beam)
    return V.measure(m, V.WINDOW, 0.05)


def test_the_gains_are_the_ones_the_reference_sea_gives():
    """Roll and pitch: the reference sea's calibration; heave 1.0 on purpose (the hull rides the drawn water), where
    the table alone would give 0.892."""
    g = V.spec_gains()
    for ch in ("roll", "pitch"):
        assert g[ch] == pytest.approx(V.SPEC_GAINS[ch], abs=0.002)
    assert g["heave"] == pytest.approx(0.892, abs=0.002)
    assert V.SPEC_GAINS["heave"] == 1.0


@pytest.mark.parametrize("state", ["CALM", "ROUGH"])
def test_one_set_of_gains_gives_both_tables(state):
    m, _z = V.spec_motion(_rows_of_legacy(state), *REF)
    got = V.measure(m, V.WINDOW, 0.05)
    tab = V.TABLE[state]
    for ch in ("roll", "pitch", "heave"):
        lo, hi = tab[ch]
        assert lo * 0.95 <= got[ch] <= hi * 1.05, (state, ch, got[ch], tab[ch])


def test_todays_motion_is_untouched():
    """Custom (Calm / Rough / From the wind) keeps its own maths: same terms as before the prototype."""
    st = V.Settings(state="ROUGH")
    m = V.motion(st, V.waves_from_tuples(S.of_state("ROUGH")))
    got = V.measure(m, V.WINDOW, 0.05)
    assert got["roll"] == pytest.approx(V.TARGETS["ROUGH"]["roll"], rel=0.02)


def test_motion_grows_with_the_wave_height():
    heaves = [_peaks(_type("NORTH_SEA", hs=h, swell_hs=h * 0.3))["heave"] for h in (1.0, 2.0, 4.0)]
    assert heaves[0] < heaves[1] < heaves[2]


def test_sheltered_water_barely_moves_the_vessel():
    for tid in ("HARBOUR", "FJORD", "LAKE"):
        p = _peaks(_type(tid))
        assert p["roll"] < 0.2 and p["pitch"] < 0.1 and p["heave"] < 0.05, (tid, p)


def test_a_storm_rolls_in_reason():
    """Growing roll damping: the severe storm's beam sea stays under 25° (34° with today's fixed damping)."""
    p = _peaks(_type("SEVERE_STORM", from_deg=90.0))
    assert 10.0 < p["roll"] < 25.0
    assert p["heave"] > 3.0


def test_a_beam_sea_rolls_more_than_a_head_sea():
    head, beam = _peaks(_type("ATLANTIC", from_deg=0.0)), _peaks(_type("ATLANTIC", from_deg=90.0))
    assert beam["roll"] > 2.0 * head["roll"]
    assert head["pitch"] > 0.0


def test_the_current_reaches_the_vessel_doppler():
    """The rows' own omega is used: a swell running with a current is seen with a shorter period at the hull."""
    still = _type("GLASSY", from_deg=0.0)
    flowing = _type("GLASSY", from_deg=0.0, current=1.5, current_from=0.0)     # current from the bow, with the swell
    a, b = _peaks(still), _peaks(flowing)
    assert b["heave_s"] < a["heave_s"] - 0.3, (a["heave_s"], b["heave_s"])


def test_five_number_rows_are_deep_water():
    rows5 = [r[:5] for r in S.sines(_type("NORTH_SEA"))]
    rows6 = [tuple(r[:5]) + (math.sqrt(S.G * r[3]),) for r in rows5]
    a = V.raw_rows(rows5, *REF)
    b = V.raw_rows(rows6, *REF)
    assert [t[1] for t in a.heave.terms] == pytest.approx([t[1] for t in b.heave.terms])


# ---- task 0403 (the build) -----------------------------------------------------------------------------------------

HULLS = ((10.0, 3.5), (25.0, 7.0), (60.0, 15.0), (124.0, 28.0))


def _peaks_hull(spec, length, beam):
    m, _z = V.spec_motion(S.sines(spec), length, beam)
    return V.measure(m, V.WINDOW, 0.05)


def test_natural_periods_follow_the_size():
    assert V.natural_periods(124.0, 28.0, 11.0) == (pytest.approx(11.0), pytest.approx(V.PITCH_PERIOD))
    assert V.natural_periods(200.0, 40.0, 11.0) == (pytest.approx(11.0), pytest.approx(V.PITCH_PERIOD))
    roll, pitch = V.natural_periods(10.0, 3.5, 11.0)
    assert roll == pytest.approx(11.0 * math.sqrt(3.5 / 28.0))          # ~3.9 s: a small boat rolls quickly
    assert pitch == pytest.approx(V.PITCH_PERIOD * math.sqrt(10.0 / 60.0))


def test_in_a_harbour_a_big_ship_lies_still_and_a_small_boat_moves():
    """Owner, 11 Dec 2026 (Q2): 'depending on vessel size'. 124 m: <= ~0.05° roll, a few cm heave; 10 m: a visible,
    calm movement – about a degree of roll in the waves that come into the basin, its heave as high as they are."""
    for frm in (0.0, 45.0, 90.0):
        spec = _type("HARBOUR", from_deg=frm)
        big = _peaks_hull(spec, 124.0, 28.0)
        small = _peaks_hull(spec, 10.0, 3.5)
        assert big["roll"] <= 0.05 and big["heave"] <= 0.03, (frm, big)
        assert 0.5 <= small["roll"] <= 3.0 and 0.03 <= small["heave"] <= 0.12, (frm, small)
        assert small["roll"] > 20 * max(big["roll"], 1e-3)


def test_the_motion_shrinks_with_the_hull_in_sheltered_water():
    for tid in ("HARBOUR", "LAKE", "FJORD"):
        rolls = [_peaks_hull(_type(tid, from_deg=90.0), L, B)["roll"] for L, B in HULLS]
        assert rolls[0] >= rolls[-1], (tid, rolls)
        assert rolls[-1] < 0.05, (tid, rolls)


@pytest.mark.parametrize("tid,frm,lo,hi", [
    ("NORTH_SEA", 45.0, 2.1, 2.1), ("ATLANTIC", 90.0, 5.5, 5.5), ("STORM", 45.0, 10.9, 10.9),
    ("SEVERE_STORM", 90.0, 12.0, 25.0)])
def test_the_types_roll_as_the_prep_measured(tid, frm, lo, hi):
    """Test ranges from the prep's table (124 x 28 m, peaks over 10 minutes) +-15 %; the severe storm's beam sea under
    25° (the brief)."""
    p = _peaks(_type(tid, from_deg=frm))
    assert lo * 0.85 <= p["roll"] <= hi * 1.15, (tid, p["roll"])


def test_the_heave_rides_the_drawn_water():
    """The rig's heave against the drawn sea (its crest push in) averaged over the waterline rectangle: within 10 %
    rms over 2 minutes, North Sea and Storm (the brief's check; with the table's heave gain 0.892 it was 12–13 %)."""
    import numpy as np
    L, B = REF
    xs, ys = np.meshgrid(np.linspace(-L / 2, L / 2, 97), np.linspace(-B / 2, B / 2, 23))
    t = np.arange(0.0, 120.0, 0.5)
    for tid in ("NORTH_SEA", "STORM"):
        d = S.drawn(_type(tid))
        m, _z = V.spec_motion(list(d.rows), L, B, lam=d.lam)
        avg = np.array([float(np.mean(d.height(xs, ys, ti))) for ti in t])
        rig = m.heave.value(t)
        err = float(np.sqrt(np.mean((rig - avg) ** 2)) / np.sqrt(np.mean((avg - avg.mean()) ** 2)))
        print(tid, round(err, 3))
        assert err < 0.10, (tid, err)


def test_set_down_is_the_drawn_seas_mean():
    import numpy as np
    d = S.drawn(_type("STORM"))
    rng = np.random.default_rng(1)
    x, y = rng.uniform(-2000, 2000, 8000), rng.uniform(-2000, 2000, 8000)
    m = np.mean([np.mean(d.height(x, y, t)) for t in (0.0, 40.0)])
    assert V.set_down(d.rows, d.lam) == pytest.approx(m, abs=0.02)
    assert V.set_down(d.rows, 0.0) == 0.0


def test_the_rig_key_of_custom_is_unchanged():
    st = V.Settings(state="ROUGH", heading="BEAM", bow_az=0.0)
    assert V.key(st) == ("v2|ROUGH|BEAM|1.0000|124.000|28.000|11.000|0.000|0.000|bow0")
    st2 = V.Settings(state="ROUGH", heading="BEAM", bow_az=0.0, sea="abcd1234")
    assert V.key(st2) == V.key(st) + "|seaabcd1234|v3"


def test_heading_and_waves_from():
    assert V.heading_of_deg(45.0) == "BOW" and V.heading_of_deg(-45.0) == "BOW"
    assert V.heading_of_deg(180.0) == "FOLLOWING" and V.heading_of_deg(-180.0) == "FOLLOWING"
    assert V.heading_of_deg(30.0) is None
    for h, deg in V.HEADING_DEG.items():
        assert V.heading_of_deg(deg) == h


def test_turned_turns_every_direction():
    spec = _type("NORTH_SEA")
    assert S.turned(spec, 0.0) is spec and S.turned(spec, 360.0) is spec
    t = S.turned(spec, 180.0)
    assert t.toward == pytest.approx(S._wrap_deg(spec.toward + 180.0))
    assert t.current[1] == pytest.approx(S._wrap_deg(spec.current[1] + 180.0)) and t.current[0] == spec.current[0]
    for a, b in zip(spec.swells, t.swells):
        assert b.toward == pytest.approx(S._wrap_deg(a.toward + 180.0)) and b.hs == a.hs
    # turned there and back: the same sea
    back = S.turned(t, -180.0)
    assert S.motion_key(back) == S.motion_key(spec)


def test_bow_either_way_gives_the_same_motion_seen_from_the_vessel():
    """Bow at -x (types' own frame) and at +x (the Spec turned by 180°): the same motion, the hull turned too."""
    spec = _type("NORTH_SEA", from_deg=60.0)
    a = V.measure(V.spec_motion(S.sines(spec), *REF)[0], 300.0, 0.05)
    b = V.measure(V.spec_motion(S.sines(S.turned(spec, 180.0)), *REF)[0], 300.0, 0.05)
    for ch in ("roll", "pitch", "heave"):
        assert b[ch] == pytest.approx(a[ch], rel=1e-6, abs=1e-9)


def test_motion_key_ignores_the_looks():
    spec = _type("NORTH_SEA")
    from dataclasses import replace
    k = S.motion_key(spec)
    assert S.motion_key(None) == ""
    for look in (dict(chop=0.1), dict(ripples=0.3), dict(foam=0.2), dict(wind_bft=8.0),
                 dict(colours=((0.1, 0.1, 0.1), (0.2, 0.2, 0.2)))):
        assert S.motion_key(replace(spec, **look)) == k, look
    for moves in (dict(hs=3.0), dict(tp=8.0), dict(toward=10.0), dict(current=(1.0, 20.0)), dict(height_scale=2.0),
                  dict(depth=20.0), dict(seed=5)):
        assert S.motion_key(replace(spec, **moves)) != k, moves
