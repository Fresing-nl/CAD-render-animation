"""Study 0597 T: the travelling vessel's motion (``travel.motion``) against the closed form, 0403's prototype, itself.

Run: ~/venv/bin/python -m pytest -q tasks/0597/travel/test_travel.py"""
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import track as TR  # noqa: E402
import travel  # noqa: E402
import vm0403 as V  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

TOL = 0.01          # 1 % of the channel's peak: time-domain (first-order hold at 25 fps) vs the closed form


def _rows(tid="NORTH_SEA", from_deg=0.0):
    v = T.type_values(tid)
    v["from_deg"] = from_deg
    return S.sines(T.spec_of(v))


def _compare(rows, tr, L=124.0, B=28.0):
    info = {}
    h, r, p = travel.motion(rows, tr, L, B, info=info)
    vx, vy = tr.velocity()
    cf = travel.closed_form(rows, tr.x[0], tr.y[0], tr.psi[0], (vx[0], vy[0]), L, B, zeta=info["zeta"])
    s = cf.sample(tr.t)
    out = {}
    for name, got, want in (("heave", h, s["heave"]), ("roll", r, s["roll"]), ("pitch", p, s["pitch"])):
        out[name] = float(np.max(np.abs(got - want)) / max(np.max(np.abs(want)), 1e-12))
    return out


@pytest.mark.parametrize("knots,heading_deg", [(6.0, 180.0), (12.0, 135.0), (12.0, 90.0), (12.0, 45.0), (12.0, 0.0),
                                               (20.0, 0.0)])
def test_a_straight_run_equals_the_encounter_closed_form(knots, heading_deg):
    """Heading 0 = the bow along +x = waves from astern (the type's waves run towards +x): following seas, where the
    vessel overtakes some rows (ω_e < 0)."""
    rows = _rows("NORTH_SEA")
    tr = TR.straight(knots * TR.KNOT, math.radians(heading_deg), 300.0, 25.0, x0=30.0, y0=-20.0)
    err = _compare(rows, tr)
    assert max(err.values()) < TOL, err


def test_rows_overtaken_are_in_the_following_sea():
    rows = _rows("NORTH_SEA")
    U = 12 * TR.KNOT
    we = [float(r[5]) - float(r[3]) * float(r[1]) * U for r in rows]   # bow along +x
    assert min(we) < 0 < max(we)


def test_at_speed_zero_it_is_0403s_spec_motion():
    """Bow at −x (ψ = π) at the hull's middle (0, 0): exactly the prototype's frame. Against the prototype's terms
    (``raw_rows`` with spec_motion's ζ, times the gains) within 1 % of the peak; against spec_motion itself – which
    leaves out terms below 0.4 % of a channel's sum (``trimmed``) – within 5 %."""
    rows = _rows("ATLANTIC", 45.0)
    m, z = V.spec_motion(rows, 124.0, 28.0)
    full = V.raw_rows(rows, 124.0, 28.0, (0.0, 0.0), 11.0, z)
    tr = TR.straight(0.0, math.pi, 300.0, 25.0)
    h, r, p = travel.motion(rows, tr, 124.0, 28.0, zeta=z)
    s, f = m.sample(tr.t), full.sample(tr.t)
    g = V.SPEC_GAINS
    for got, ch in ((h, "heave"), (r, "roll"), (p, "pitch")):
        want = f[ch] * g[ch]
        assert np.max(np.abs(got - want)) < TOL * np.max(np.abs(want))
        assert np.max(np.abs(got - s[ch])) < 0.05 * np.max(np.abs(s[ch]))


@pytest.mark.parametrize("tid,beta", [("STORM", 90.0), ("NORTH_SEA", 45.0), ("ATLANTIC", 0.0)])
def test_the_sea_damping_is_the_prototypes(tid, beta):
    """ζ "sea" (from the closed form's variance along the track) is the prototype's fixed point at speed 0."""
    rows = _rows(tid, beta)
    _m, z = V.spec_motion(rows, 124.0, 28.0)
    info = {}
    travel.motion(rows, TR.straight(0.0, math.pi, 120.0, 25.0), 124.0, 28.0, info=info)
    assert info["zeta"] == pytest.approx(z, abs=2e-4)


def test_the_sea_damping_does_not_depend_on_the_clip():
    """The same sea and speed give the same ζ for a 60 s clip and a 10 min run ("run" would not)."""
    rows = _rows("ATLANTIC", 0.0)
    a, b = {}, {}
    travel.motion(rows, TR.straight(6.0, 2.0, 60.0, 25.0), 124.0, 28.0, info=a)
    travel.motion(rows, TR.straight(6.0, 2.0, 600.0, 25.0, t0=500.0), 124.0, 28.0, info=b)
    assert a["zeta"] == pytest.approx(b["zeta"], abs=1e-9)


def test_same_inputs_same_numbers():
    rows = _rows("NORTH_SEA", 30.0)
    tr = TR.turn(10 * TR.KNOT, math.pi, math.pi / 2, math.radians(3.0), 30.0, 60.0)
    a = travel.motion(rows, tr, 124.0, 28.0)
    b = travel.motion(rows, tr, 124.0, 28.0)
    for x, y in zip(a, b):
        assert np.array_equal(x, y)


def test_a_turn_gives_no_jump():
    """Head sea → beam sea at 10 kn: no channel changes more from one frame to the next during the turn than it does
    anywhere on the straights before and after it (x 1.5)."""
    rows = _rows("NORTH_SEA")
    before, after = 60.0, 120.0
    tr = TR.turn(10 * TR.KNOT, math.pi, math.pi / 2, math.radians(3.0), before, after)
    h, r, p = travel.motion(rows, tr, 124.0, 28.0)
    t_end_turn = tr.t[-1] - after
    inside = (tr.t > before) & (tr.t < t_end_turn)
    for ch in (h, r, p):
        d = np.abs(np.diff(ch))
        assert d[inside[1:]].max() <= 1.5 * d[~inside[1:]].max()
    assert np.max(np.abs(np.diff(tr.psi))) < math.radians(3.0) / 25 * 1.01


def test_no_start_up_swing():
    """The first 30 s of a run are like any other 30 s: the steady start leaves no decaying swing."""
    rows = _rows("ATLANTIC", 90.0)
    tr = TR.straight(8 * TR.KNOT, math.pi / 4, 300.0, 25.0)
    info = {}
    _h, r, _p = travel.motion(rows, tr, 124.0, 28.0, info=info)
    vx, vy = tr.velocity()
    cf = travel.closed_form(rows, 0, 0, tr.psi[0], (vx[0], vy[0]), 124.0, 28.0, zeta=info["zeta"]).sample(tr.t)
    first = tr.t < 30
    assert np.max(np.abs(r[first] - cf["roll"][first])) < TOL * np.max(np.abs(cf["roll"]))


def test_planing_boats_are_flagged():
    assert not travel.planing(12 * TR.KNOT, 124.0)
    assert travel.planing(25 * TR.KNOT, 12.0)
    trim, _rise = travel.planing_trim(np.array([0.0, 25 * TR.KNOT]), 12.0)
    assert trim[0] == 0.0 and 3.0 <= trim[1] <= 5.0
