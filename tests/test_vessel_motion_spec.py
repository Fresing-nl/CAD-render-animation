"""Prep 0403 (prototype, branch prep/0403-sea-s3 only): the vessel on a Spec's sea – ``core.vessel_motion.spec_motion``.

Written from the prep's design (tasks/0403_prep/DESIGN.md): one set of hull gains gives today's tables back, the motion
grows with Hs, a harbour barely moves the vessel, a storm's roll stays in reason, a current's Doppler reaches the
vessel, and today's Calm / Rough are untouched."""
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
    g = V.spec_gains()
    for ch in ("roll", "pitch", "heave"):
        assert g[ch] == pytest.approx(V.SPEC_GAINS[ch], abs=0.002)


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
