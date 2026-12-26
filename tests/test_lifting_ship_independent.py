"""Task 0858a, the independent tester's cases for ``core/lifting_ship.py`` and the rows C11 – C16 of ``core/lifting.py``.

Written from tasks/0858/SHIP-API.md and the physics, by someone who did not write the code and before reading its own tests.
Part A: hand calculations and separate numerical solutions. Part B: tries to get a green row that should not be, a crash
that is no plain sentence, a false red. g = 9.80665 m/s² throughout.
"""
import math
import random

import numpy as np
import pytest

from fresing_render.core import lifting as L, lifting_ship as K, vessel_motion as VM, vessel_track as VT

g = 9.80665
PI2 = 2 * math.pi


def channel(rows, base=0.0, deg=False):
    """rows: (amplitude, period s, phase); value = base + sum a · sin(phase − 2π t / T)."""
    f = math.radians(1.0) if deg else 1.0
    return VM.Channel(base * f, [(a * f, PI2 / T, p) for a, T, p in rows])


def motion(heave=(), roll=(), pitch=(), list_=0.0, trim=0.0):
    """Metres and degrees."""
    return VM.Motion(channel(heave), channel(roll, list_, True), channel(pitch, trim, True))


SEA = dict(heave=[(0.5, 8.0, 0.0)], roll=[(2.0, 11.0, 1.0)], pitch=[(0.5, 7.0, 2.0)])
WIN = K.Winch(speed=3.0, accel=3.0, delay=0.05, falls=1)
GOOD_UNIT = K.Unit(stroke=8.0, period=60.0, load_min=1000.0, load_max=9000.0)


def hs_charts():
    return [L.Chart([10.0, 14.0, 18.0, 24.0], [c * k for k in (20000.0, 16000.0, 12000.0, 8000.0)], dict(hs=h))
            for h, c in ((1.0, 1.0), (2.5, 0.9), (4.0, 0.6))]


def a_lift(**k):
    """A lift whose six rows are all green on ``deck`` (test_the_base_lift_is_green)."""
    base = dict(tip=(4.0, 18.0, 19.0), foot=(4.0, 4.0, 9.0), load=5000.0, rope=80.0, mode=K.ACTIVE, winch=WIN, unit=GOOD_UNIT,
                charts=hs_charts(), hs=2.0, off_limit=20.0, side_limit=20.0, allowed=0.5, daf=1.3)
    base.update(k)
    return K.Lift(**base)


def status(deck, **k):
    return {r.check: r.status for r in K.rows(deck, a_lift(**k))}


@pytest.fixture(scope="module")
def deck():
    return K.still(motion(**SEA))


@pytest.fixture(scope="module")
def boat():
    return K.still(motion(heave=[(0.6, 7.0, 0.4)], roll=[(3.0, 6.0, 1.0)]))


def hand_place(t, p, m, bow_at_plus_x=False):
    """Roll about x lifts starboard (+y), pitch about y lowers the stern (+x), then the heave; plain scalars."""
    x, y, z = p
    if bow_at_plus_x:
        x, y = -x, -y                       # half a turn about the vertical
    r, q, h = (sum(a * math.sin(ph - w * t) for a, w, ph in c.terms) + c.base for c in (m.roll, m.pitch, m.heave))
    y, z = y * math.cos(r) - z * math.sin(r), y * math.sin(r) + z * math.cos(r)
    x, z = x * math.cos(q) + z * math.sin(q), -x * math.sin(q) + z * math.cos(q)
    return np.array([x, y, z + h])


def rk4_pendulum(acc, h, w, zeta):
    """s'' = −2ζw s' − w² s + acc(t), ``acc`` at every half step; from rest."""
    s = v = 0.0
    out = [0.0]
    f = lambda s, v, a: -2 * zeta * w * v - w * w * s + a
    for i in range(0, len(acc) - 2, 2):
        a0, a1, a2 = acc[i], acc[i + 1], acc[i + 2]
        k1v, k1s = f(s, v, a0), v
        k2v, k2s = f(s + h / 2 * k1s, v + h / 2 * k1v, a1), v + h / 2 * k1v
        k3v, k3s = f(s + h / 2 * k2s, v + h / 2 * k2v, a1), v + h / 2 * k2v
        k4v, k4s = f(s + h * k3s, v + h * k3v, a2), v + h * k3v
        s, v = s + h / 6 * (k1s + 2 * k2s + 2 * k3s + k4s), v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        out.append(s)
    return np.array(out)


# =====================================================================================================================
# A · by hand
# =====================================================================================================================

def test_a01_place_heave_roll_pitch_together(deck):
    """Three plane turns written out as scalars; (20, 11, 15): 20 m aft, 11 m to starboard, 15 m up."""
    m, p = motion(**SEA), (20.0, 11.0, 15.0)
    P = deck.place(p)
    for i in (0, 777, 30000, 59999):
        assert np.allclose(P[i], hand_place(deck.t[i], p, m), atol=1e-9)


def test_a02_speed_and_acceleration_together(deck):
    """Derivatives of the scalar formula by Richardson's rule from steps of 0.01 and 0.005 s (error ~h⁴)."""
    m, p = motion(**SEA), (20.0, 11.0, 15.0)
    V, A = deck.rates(p)
    for i in (0, 1, 2, 5000, 45678, len(deck.t) - 1):
        t, f = deck.t[i], lambda s: hand_place(s, p, m)
        d1 = lambda h: (f(t + h) - f(t - h)) / (2 * h)
        d2 = lambda h: (f(t + h) - 2 * f(t) + f(t - h)) / h ** 2
        assert np.allclose(V[i], (4 * d1(.005) - d1(.01)) / 3, atol=2e-5)
        assert np.allclose(A[i], (4 * d2(.005) - d2(.01)) / 3, atol=2e-3)


def test_a03_pure_roll_is_a_circle():
    """Roll φ = 10° sin(…), T = 10 s; the point (0, 12, 16) goes round a circle of 20 m. Largest speed 20 · φ₀ · ω =
    20 · 0.174533 · 0.628319 = 2.19325 m/s; at the end of the roll the acceleration is 20 · φ₀ · ω² = 1.37806 m/s²."""
    d = K.still(motion(roll=[(10.0, 10.0, 0.0)]), seconds=60, lead=0)
    V, A = d.rates((0.0, 12.0, 16.0))
    v = np.linalg.norm(V, axis=1)
    assert v.max() == pytest.approx(2.19325, rel=1e-4)
    still = np.abs(v) < 0.02
    assert np.linalg.norm(A, axis=1)[still].max() == pytest.approx(1.37806, rel=1e-3)


def test_a04_bow_at_plus_x():
    """Bow at +x: her stern is at −x of the world, her starboard at −y. (20, 11, 15) of her own frame lies at world
    (−20, −11, 15) at rest and follows the same world turns."""
    m = motion(**SEA)
    d = K.still(m, seconds=60, lead=0, bow_az=0.0)
    P = d.place((20.0, 11.0, 15.0))
    for i in (0, 1234, 2999):
        assert np.allclose(P[i], hand_place(d.t[i], (20.0, 11.0, 15.0), m, True), atol=1e-9)
    # and a world direction comes back turned over: the world's −x is her +x (level part only)
    flat = K.still(motion(), seconds=10, lead=0, bow_az=0.0)
    assert np.allclose(flat.into(np.tile([-1.0, 0.0, 0.0], (len(flat.t), 1))), [1.0, 0.0, 0.0], atol=1e-12)


@pytest.fixture(scope="module")
def in_a_turn():
    """Speed 6 m/s on a circle of 100 m to port (psi rises): ω = 0.06 rad/s, no waves."""
    t = np.arange(0.0, 1200.0 + 1e-6, 0.1)
    psi = 0.06 * t
    tr = VT.from_places(t, 100 * np.sin(psi), -100 * np.cos(psi), psi)
    z = np.zeros(len(t))
    return K.sailing(tr, VM.Ride(z, z, z, z), counts_from=600.0)


def test_a05_sailing_in_a_turn(in_a_turn):
    """The circle's middle lies 100 m to port. A tip 20 m to starboard runs on a circle of 120 m: 7.2 m/s and
    0.06² · 120 = 0.432 m/s² towards the middle. The load hangs outwards (to starboard) by atan(0.432 / g) = 2.522°, plus a
    little: rope 30 m puts the load 1.32 m further out, so tan a = 0.0036 · (120 + 30 tan a) / g → tan a = 0.04454, 2.550°
    (the code's sum leaves out that last 0.03°)."""
    V, A = in_a_turn.rates((0.0, 20.0, 15.0))
    k = slice(in_a_turn.start, None)
    assert np.allclose(np.linalg.norm(V[k], axis=1), 7.2, rtol=1e-6)
    assert np.allclose(np.linalg.norm(A[k], axis=1), 0.432, rtol=1e-5)
    n = K.work_out(in_a_turn, a_lift(tip=(0.0, 20.0, 15.0), foot=(0.0, 8.0, 8.0), rope=30.0, mode=K.OFF))
    assert n.slew == pytest.approx(90.0)
    assert np.mean(n.series["off_lead"]) == pytest.approx(2.522, abs=0.06)      # + = pulls the boom out
    assert n.side_lead < 0.12                                                  # (the swing of the start still dies out)


def test_a06_sailing_pivot_and_heading(in_a_turn):
    """t = 0: heading +x (psi 0), so her stern is at −x and her starboard at −y of the world. Middle at (0, −100)."""
    assert np.allclose(in_a_turn.place((5.0, 3.0, 2.0))[0], [-5.0, -103.0, 2.0], atol=1e-9)


def test_a07_steady_list_and_trim_signs():
    """List 5°, starboard up: a plumb rope swings towards port in her frame. Boom to starboard: the load pulls it IN, off-lead
    −5.000°; boom to the stern: 5° across; left of a boom that points aft is starboard, so −5°. Trim 3° by the stern (stern
    down): boom to the stern off-lead +3°."""
    listed = K.still(motion(list_=5.0))
    n = K.work_out(listed, a_lift(mode=K.OFF))
    assert np.allclose(n.series["off_lead"], -5.0, atol=1e-6) and np.allclose(n.series["side_lead"], 0.0, atol=1e-6)
    aft = dict(tip=(18.0, 0.0, 19.0), foot=(4.0, 0.0, 9.0), mode=K.OFF)
    n = K.work_out(listed, a_lift(**aft))
    assert np.allclose(n.series["off_lead"], 0.0, atol=1e-6) and np.allclose(n.series["side_lead"], -5.0, atol=1e-6)
    n = K.work_out(K.still(motion(trim=3.0)), a_lift(**aft))
    assert np.allclose(n.series["off_lead"], 3.0, atol=1e-6)
    # lever arm: 14 · cos 3° + 10 · sin 3° = 13.98081 + 0.52336 = 14.50417
    assert n.arm == pytest.approx(14.50417, abs=1e-4)


def test_a08_lead_angles_for_a_slewed_boom():
    """Boom at 120° (between starboard and the bow), rope (−0.3, 0.1, −2). Along the boom: −0.3 · cos 120 + 0.1 · sin 120 =
    0.15 + 0.0866025 = 0.2366025 → atan(0.1183013) = 6.7467°; across: 0.3 · sin 120 + 0.1 · cos 120 = 0.2598076 − 0.05 =
    0.2098076 → 5.9884°."""
    off, side = K.lead_angles((-0.3, 0.1, -2.0), 120.0)
    assert float(off) == pytest.approx(6.7467, abs=2e-3)
    assert float(side) == pytest.approx(5.9884, abs=2e-3)


def test_a09_off_lead_of_a_rolling_ship_with_the_swing():
    """Roll φ = 1° at T = 9 s, tip z = 19 m above the pivot, on the middle line in y (y₀ = 14 only lifts). Sideways place
    of the tip ≈ −z φ. The load's swing s against it: s = −z φ · ω² / (ω₀² − ω² + 2iζω₀ω) (from s'' + 2ζω₀s' + ω₀²s = −y'',
    y'' = +ω² z φ). In her frame the rope's lean = s / L − φ (the plumb line itself moves by −φ)."""
    d = K.still(motion(roll=[(1.0, 9.0, 0.3)]))
    for rope in (60.0, 8.0):
        w, w0 = PI2 / 9.0, math.sqrt(g / rope)
        s = -19.0 * w * w / (w0 * w0 - w * w + 2j * 0.02 * w0 * w)
        want = abs(s / rope - 1.0)                                # degrees per degree
        n = K.work_out(d, a_lift(tip=(4.0, 14.0, 19.0), foot=(4.0, 2.0, 9.0), rope=rope, mode=K.OFF))
        assert n.off_lead == pytest.approx(want, rel=0.02)
        assert n.side_lead < 1e-6


def test_a10_swing_against_an_own_rk4():
    """Heave + roll + pitch together, boom at 33.7°: my own RK4 (h = 0.05 s) of the pendulum under my own scalar tip."""
    m, tip, rope, h = motion(**SEA), (12.0, 12.0, 21.0), 22.0, 0.05
    d = K.still(m, dt=h)
    n = K.work_out(d, a_lift(tip=tip, foot=(0.0, 4.0, 9.0), rope=rope, mode=K.OFF))
    ts = d.t[0] + h / 2 * np.arange(-2, 2 * (len(d.t) - 1) + 3)
    pts = np.array([hand_place(t, tip, m)[:2] for t in ts])
    acc = (pts[3:-1] - 2 * pts[2:-2] + pts[1:-3]) / (h / 2) ** 2
    s = np.c_[[rk4_pendulum(-acc[:, k], h, math.sqrt(g / rope), 0.02) for k in (0, 1)]].T
    assert np.allclose(n.series["swing"], s[d.start:], atol=5e-3 * np.abs(s).max())


def test_a11_load_standing_on_a_deck_that_rolls():
    """Our ship lies still; the boat rolls 6° at 7 s about her keel point 0 with the load on her deck 5 m up: it goes
    5 · sin 6° = 0.52264 m sideways. Rope 20 m: atan(0.52264 / 20) = 1.4969° along our starboard boom, 0 across. (600 s are
    85.7 turns: the mean that is taken off is up to 2 · 0.52264 / (ω · 600) = 1.9 mm, 0.006°, beside the middle.)"""
    own = K.still(motion())
    boat = K.still(motion(roll=[(6.0, 7.0, 0.0)]), origin=(4.0, 18.0, 0.0))
    n = K.work_out(own, a_lift(mode=K.TENSION, against=boat, at=(0.0, 0.0, 5.0), rope=20.0, stiffness=1e5))
    assert n.off_lead == pytest.approx(1.4969, abs=6e-3)
    assert n.side_lead < 1e-6


def test_a12_lever_arm_is_the_distance_of_a_line():
    """Independent: the distance from the bearing (0, 0) to the line through the tip (14, 10) along the rope's direction."""
    for a in (-6.0, 0.0, 4.0, 11.0):
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))])
        assert K.moment_arm(14.0, 10.0, a) == pytest.approx(abs(14.0 * d[1] - 10.0 * d[0]), rel=1e-12)


def test_a13_winch_reaction_time():
    """a sin(ωt) − a sin(ω(t − τ)) = 2a sin(ωτ/2) cos(…): a 1.5 m, T 9 s, τ 0.3 s → 2 · 1.5 · sin(0.104720) = 0.313586 m."""
    t = np.arange(0, 180.0, 0.02)
    h = K.active(1.5 * np.sin(PI2 / 9 * t), 0.02, K.Winch(9.0, 9.0, 0.3, 1), start=4500)
    assert np.abs(h.left[4500:]).max() == pytest.approx(0.313586, rel=5e-3)


def test_a14_winch_inside_its_limits_leaves_nothing():
    """a 1.5 m, T 9 s: 1.0472 m/s, 0.7311 m/s². Three falls: 3.1416 m/s, 2.1932 m/s² of rope. Just above both: nothing left,
    and three metres of rope for each metre of hook."""
    t = np.arange(0, 90.0, 0.02)
    h = K.active(1.5 * np.sin(PI2 / 9 * t), 0.02, K.Winch(3.15, 2.2, 0.0, 3))
    assert np.abs(h.left).max() < 0.01
    assert h.at_limit == 0.0
    assert np.allclose(h.line, 3 * h.paid)


def test_a15_winch_too_slow_on_a_steady_climb():
    """The tip climbs 1.0 m/s, the hook can go 1.2 m/s of rope ÷ 2 falls = 0.6: the gap grows by 0.4 m every second."""
    t = np.arange(0, 20.0, 0.02)
    h = K.active(1.0 * t, 0.02, K.Winch(1.2, 99.0, 0.0, 2))
    assert (h.left[-1] - h.left[0]) == pytest.approx(0.4 * t[-1], rel=1e-3)
    assert h.at_limit > 0.99


def test_a16_winch_that_cannot_speed_up():
    """The tip starts to climb at once with v = 1 m/s, the hook speeds up with 0.5 m/s²: it reaches 1 m/s after 2 s and is
    then v² / 2A = 1.000 m behind, the most it ever is (it catches up faster after that)."""
    t = np.arange(0, 30.0, 0.02)
    h = K.active(np.maximum(t - 5.0, 0.0), 0.02, K.Winch(50.0, 0.5, 0.0, 1))
    gap = h.left - h.left[0]
    assert gap.max() == pytest.approx(1.0, abs=0.02)
    assert abs(gap[-1]) < 0.02


@pytest.mark.parametrize("winch,bound", [(K.Winch(0.6, 99.0, 0.0, 1), 2.0 - 0.6 * 8 / 4), (K.Winch(9.0, 0.5, 0.0, 1), 2.0 - 0.5 * 64 / 32)])
def test_a17_no_winch_can_beat_its_limits(winch, bound):
    """Tip ±2 m at 8 s (1.571 m/s, 1.234 m/s²). In half a period the tip goes 4 m, a hook with 0.6 m/s at most 2.4 m: at
    least 2 − 0.6 · T / 4 = 0.8 m stays. With 0.5 m/s² the widest swing is ½ A (T/4)² = A T² / 32 = 1.0 m: at least 1.0 m."""
    t = np.arange(0, 160.0, 0.02)
    h = K.active(2.0 * np.sin(PI2 / 8 * t), 0.02, winch, start=4000)
    left = np.abs(h.left[4000:]).max()
    assert bound - 1e-3 <= left
    assert left < 2.0 * 1.5
    assert np.abs(h.speed).max() <= winch.speed + 1e-9
    assert np.abs(h.accel).max() <= winch.accel + 1e-6


def test_a18_passive_unit_inside_its_stroke():
    """x'' + 2ζω(x' − u') + ω²(x − u) = 0, u = sin(2πt/8), own period 30 s, ζ 0.15: r = 3.75. |x/u| = |1 + 2iζr| /
    |1 − r² + 2iζr| = √(1 + 1.265625) / √(13.0625² + 1.265625) = 1.505199 / 13.110855 = 0.114806."""
    assert K.transmissibility(3.75, 0.15) == pytest.approx(0.114806, abs=1e-6)
    t = np.arange(0, 700.0, 0.02)
    h = K.passive(np.sin(PI2 / 8 * t), 0.02, K.Unit(6.0, 30.0), start=20000)
    assert np.abs(h.left[20000:]).max() == pytest.approx(0.114806, rel=0.02)
    # its travel: |x − u| = r² / √(…) = 14.0625 / 13.110855 = 1.07258
    assert np.abs(h.paid[20000:]).max() == pytest.approx(1.07258, rel=0.01)
    assert K.taken_out(np.sin(PI2 / 8 * t[20000:]), h.left[20000:]) == pytest.approx(1 - 0.114806, abs=0.003)


def test_a19_passive_unit_on_its_end_stops():
    """Own integration in steps of 0.5 ms (semi-implicit Euler, clamped at ±0.8 m) of d'' = −u'' − 2ζωd' − ω²d."""
    w, h, W = PI2 / 20.0, 0.0005, PI2 / 9.0
    d = v = 0.0
    ds = []
    for i in range(int(90 / h)):
        if i % 40 == 0:
            ds.append(d)
        f = 1.4 * W * W * math.sin(W * i * h) - 2 * 0.15 * w * v - w * w * d
        v += f * h
        d += v * h
        if abs(d) > 0.8:
            d, v = math.copysign(0.8, d), 0.0
    t = 0.02 * np.arange(len(ds))
    got = K.passive(1.4 * np.sin(W * t), 0.02, K.Unit(1.6, 20.0))
    assert got.at_limit > 0.05
    assert np.abs(got.paid).max() == pytest.approx(0.8)
    assert np.allclose(-got.paid, ds, atol=0.02)


def test_a20_constant_tension_between_two_decks():
    """Tip ±1.0 m, boat ±0.7 m, both 8 s, 90° apart: against each other √(1 + 0.49) = 1.220656 m → 0.958701 m/s,
    0.752962 m/s² (ω = 0.785398)."""
    own = K.still(motion(heave=[(1.0, 8.0, 0.0)]))
    other = K.still(motion(heave=[(0.7, 8.0, math.pi / 2)]))
    n = K.work_out(own, a_lift(mode=K.TENSION, against=other, at=(0.0, 0.0, 0.0), stiffness=1e5))
    assert n.asked_speed == pytest.approx(0.958701, rel=1e-4)
    assert n.asked_accel == pytest.approx(0.752962, rel=1e-4)
    # 0.05 s reaction: 2 · 1.220656 · sin(0.0196350) = 0.047932 m
    assert n.left == pytest.approx(0.047932, rel=0.03)


def test_a21_pick_up_factor_against_a_simulated_spring():
    """6 t, K = 2 MN/m, hook 0.7 m/s: ½Kx² = ½mv² → extra pull v√(Km) = 0.7 · √1.2e10 = 76 681 N on 58 840 N: × 2.3032.
    My simulation: the spring tightens until it carries the weight, then the load comes along."""
    assert K.pick_up_factor(6000.0, 2e6, 0.7) == pytest.approx(2.3032, abs=1e-4)
    m, k, h, x, v, most = 6000.0, 2e6, 1e-5, 0.0, 0.0, 0.0
    for i in range(60000):
        pull = max(k * (0.7 * i * h - x), 0.0)
        most = max(most, pull)
        if pull > m * g or x > 0:
            v += (pull / m - g) * h
            x += v * h
    assert most / (m * g) == pytest.approx(2.3032, rel=2e-3)


@pytest.mark.parametrize("a,T,up,m,k", [(1.5, 8.0, 0.3, 5000.0, 1e6), (1.5, 8.0, 0.0, 5000.0, 1e5), (2.5, 7.0, 0.5, 8000.0, 2e5)])
def test_a21b_pick_up_at_the_worst_moment_of_a_wave(a, T, up, m, k):
    """The factor takes the largest speed alone; the tip also speeds up while the rope tightens. My simulation: the rope
    gets tight at 48 moments of the wave, up to the first peak of the pull. The worst never passes 1 + (aω + up)√(K/m)/g, and
    comes within 1 % of it."""
    w, h, worst = PI2 / T, 1e-3, 0.0
    for i in range(48):
        ph, x, v, off, most, t = PI2 * i / 48, 0.0, 0.0, False, 0.0, 0.0
        while t < 5.0:
            pull = max(k * (a * (math.sin(w * t + ph) - math.sin(ph)) + up * t - x), 0.0)
            most, t = max(most, pull), t + h
            if off and v > 0 and pull < m * g:
                break
            if off or pull > m * g:
                off = True
                v += (pull / m - g) * h
                x += v * h
        worst = max(worst, most / (m * g))
    says = K.pick_up_factor(m, k, a * w + up)
    assert worst <= says * 1.003 and worst > says * 0.99


def test_a22_gas_and_rope_springs():
    """10 t on 150 bar: A = 98 066.5 / 1.5e7 = 0.00653777 m². T = 25 s: V = A · 1.4 · g · (25/2π)² = 0.0897588 · 15.83143 =
    1.42101 m³; and the period comes back. Rope: 10 t, 40 MN, 800 m: 2π√(10⁴ · 800 / 4e7) = 2.80993 s."""
    assert K.gas_volume(10000.0, 1.5e7, 25.0) == pytest.approx(1.42101, rel=1e-4)
    assert K.gas_period(10000.0, 1.5e7, 1.42101) == pytest.approx(25.0, rel=1e-4)
    assert K.gas_spring(1.5e7, 0.00653777, 1.42101) == pytest.approx(10000 * (PI2 / 25) ** 2, rel=1e-4)
    assert K.rope_period(10000.0, 4e7, 800.0) == pytest.approx(2.80993, rel=1e-5)


def test_a23_chart_with_wave_heights():
    """8 t + 0.5 t rigging + 0.4 t block = 8.9 t at 15 m in 2.6 m waves: next column 4.0 m, next radius 18 m → 0.6 · 12 =
    7.2 t → 123.6 %, red; 2.5 m: 0.9 · 12 = 10.8 t → 82.4 %, amber. No factor on top, whatever is typed."""
    r = L.chart_at_sea(8000, 15.0, hs_charts(), 2.6, 500, 400, factor=1.4, daf=1.5)
    assert (r.limit, r.value, r.status) == (pytest.approx(7200), pytest.approx(8900), "red")
    r = L.chart_at_sea(8000, 15.0, hs_charts(), 2.5, 500, 400, factor=1.4, daf=1.5)
    assert r.use == pytest.approx(8900 / 10800) and r.status == "amber"
    assert L.chart_at_sea(1000, 15.0, hs_charts(), 4.1).status == "red"


def test_a24_chart_without_wave_heights():
    """Still-water chart, 6 t at 13.5 m, leaning arm 14.4 m, factor 1.11, DAF 1.3: 6 · 1.3 = 7.8 t on the 18 m row's 12 t =
    65 %, never green; the arm (not the radius) picks the row."""
    c = [L.Chart([10.0, 14.0, 18.0], [20000.0, 16000.0, 12000.0], {})]
    r = L.chart_at_sea(6000, 13.5, c, 1.0, factor=1.11, daf=1.3, arm=14.4)
    assert r.use == pytest.approx(0.65) and r.status == "not_checked"
    r = L.chart_at_sea(6000, 13.5, c, 1.0, factor=1.6, daf=1.3, arm=14.4)
    assert r.use == pytest.approx(0.8)


def test_a25_weight_for_a_moment(deck):
    """Heave ±1 m at 7 s: a = (2π/7)² = 0.805699 → × 1.082158; DAF 1.2 → 0.082158 / 0.2 = 41.08 %. Factor 1.2 of 1.2 =
    100 %, amber; 1.21: red; DAF 1.0 with a factor above 1: red."""
    n = K.work_out(K.still(motion(heave=[(1.0, 7.0, 0.0)])), a_lift(mode=K.OFF))
    assert n.factor == pytest.approx(1.082158, abs=2e-5)
    assert L.moment_weight(n.factor, 1.2).use == pytest.approx(0.41079, abs=2e-4)
    assert [L.moment_weight(f, 1.2).status for f in (1.17, 1.19, 1.2, 1.21)] == ["ok", "amber", "amber", "red"]
    assert L.moment_weight(1.01, 1.0).status == "red" and L.moment_weight(1.0, 1.0).status == "ok"


def test_a26_swing_band():
    """Heave 8 s, roll 12 s, 25 %: 6 … 15 s, ropes g (T/2π)² = 8.943 … 55.891 m. 10 s lies between: amber too."""
    p = dict(heave=8.0, roll=12.0)
    got = [L.swing_in_step(r, p).status for r in (8.8, 9.0, g * (10 / PI2) ** 2, 55.8, 56.0)]
    assert got == ["ok", "amber", "amber", "amber", "ok"]
    assert L.swing_in_step((5.0, 8.0), p).status == "ok" and L.swing_in_step((5.0, 100.0), p).status == "amber"
    assert L.swing_in_step((100.0, 56.0), p).status == "ok"


def test_a27_winch_row():
    """1.2 m/s asked + 0.3 hoisting, 2 falls = 3.0 m/s of rope; exactly 3.0 there = 100 %, amber; 2.99 red. 0.9 m/s² · 2 = 1.8
    of 1.7: red."""
    r = L.winch_speed(1.2, 0.9, 2, 3.0, 9.0, 0.3)
    assert r.parts[0].use == pytest.approx(1.0) and r.status == "amber"
    assert L.winch_speed(1.2, 0.9, 2, 2.99, 9.0, 0.3).status == "red"
    assert L.winch_speed(1.2, 0.9, 2, 9.0, 1.7, 0.3).status == "red"


def test_a28_left_row_with_a_unit():
    """Travel 1.4 of ±2.0 = 70 %, green; 1.6 = 80 %, amber; on a stop red. 5 t in 5 … 9 t: inside (edge); 4.999: red."""
    f = lambda **k: L.left_at_hook(0.1, 0.5, 1.0, **{**dict(travel=1.4, stroke=4.0, passive=True, load=5000, load_range=(5000, 9000)), **k})
    assert f().status == "ok" and f().parts[1].use == pytest.approx(0.7)
    assert f(travel=1.6).status == "amber" and f(at_end=0.001).status == "red"
    assert f(load=4999.0).status == "red" and f(load=9001.0).status == "red" and f(load=9000.0).status == "ok"
    assert f(load_range=(None, 9000)).status == "not_checked"


def test_a29_differences_are_exact_for_a_fourth_power():
    """t⁴/12 − t³: speed t³/3 − 3t², acceleration t² − 6t, at the ends too."""
    t = 0.1 * np.arange(40)
    v, a = K.rates(t ** 4 / 12 - t ** 3, 0.1)
    assert np.allclose(v, t ** 3 / 3 - 3 * t ** 2, atol=1e-9) and np.allclose(a, t ** 2 - 6 * t, atol=1e-8)


def _touched(areas, rng, a, b):
    """Brute force: the boom looked at every half degree, whole degrees given; an edge counts, the range's ends are free."""
    out = []
    way = range(2 * a, 2 * b + 1) if b >= a else range(2 * a, 2 * b - 1, -1)
    for h in way:
        for name, f, l in areas:
            w = (l - f) % 360 or 360
            if (h / 2 - f) % 360 <= w and name not in out:
                out.append(name)
        if rng and "outside the slew range" not in out:
            w = (rng[1] - rng[0]) % 360 or 360
            if w < 360 and (h / 2 - rng[0]) % 360 > w:
                out.append("outside the slew range")
    return out


def test_a30_slewing_against_a_brute_force():
    """300 made-up cranes: areas that overlap each other and the range, across 360°, negative angles, several turns; what is
    met and the turn that stays clear."""
    rnd = random.Random(858)
    ways = 0
    for _ in range(300):
        def arc():
            f = rnd.randint(-360, 360)
            return f, f + rnd.randint(1, 200) - (360 if rnd.random() < .3 else 0)
        areas = [(f"A{i}", *arc()) for i in range(rnd.randint(0, 3))]
        r = arc() if rnd.random() < .5 else None
        s = K.Slewing(*(r or (None, None)), areas=[K.Area(*x) for x in areas])
        a, b = rnd.randint(-500, 500), rnd.randint(-500, 500)
        assert set(s.crossed(a, b)) == set(_touched(areas, r, a, b)), (areas, r, a, b)
        assert set(s.blocked(a)) == set(_touched(areas, r, a, a))
        up = (b - a) % 360
        clear = [d for d in ((up, up - 360) if up else (0,)) if not _touched(areas, r, a, a + d)]
        got = s.way(a, b)
        ways += bool(clear)
        assert (got is None) if not clear else abs(got) == min(map(abs, clear)), (areas, r, a, b)
    assert ways > 50


def test_a31_slewing_by_hand():
    s = K.Slewing(areas=[K.Area("House", 150, 210), K.Area("Mast", 350, 20)])
    assert s.crossed(350, 370) == ["Mast"] and s.crossed(100, 30) == []
    assert s.crossed(300, 100) == ["House"] and s.crossed(100, 400) == ["House", "Mast"]
    assert s.crossed(100, -200) == ["Mast", "House"]
    assert s.blocked(-10) == ["Mast"] and s.blocked(149.99) == [] and s.blocked(150) == ["House"]
    assert s.way(300, 100) is None and s.way(30, 140) == pytest.approx(110)
    r = K.Slewing(270, 90)                                   # across the stern
    assert r.blocked(270) == [] == r.blocked(90) and r.blocked(180)
    assert r.way(280, 80) == pytest.approx(160)
    assert r.way(80, -80) == pytest.approx(-160)


def test_a32_area_round():
    """Crane at (10, 4). A house x 0 … 6, y 0 … 8 (towards the bow): nearest corners at (−4, ±4) = 135° and 225°. 5° wider:
    130 … 230. A mast aft across the 0°: x 14 … 16, y 3 … 5: corners (4, ±1) → ∓14.036°."""
    a = K.area_round("House", (10.0, 4.0), [(0, 0), (6, 0), (6, 8), (0, 8)], 5.0)
    assert (a.first, a.last) == (pytest.approx(130.0), pytest.approx(230.0))
    a = K.area_round("Mast", (10.0, 4.0), [(14, 3), (16, 3), (16, 5), (14, 5)])
    assert (a.first, a.last) == (pytest.approx(345.964, abs=1e-3), pytest.approx(374.036, abs=1e-3))
    with pytest.raises(ValueError, match="middle"):
        K.area_round("Deck", (10.0, 4.0), [(0, 0), (20, 0), (20, 8), (0, 8)])


def test_a33_the_ships_periods():
    """A sine's energy lies at its period (within three steps of 11² / 600 = 0.2 s), below 1 mm is no motion."""
    d = K.still(motion(heave=[(0.0009, 5.0, 0.0)], roll=[(3.0, 11.0, 0.0)]))
    assert list(d.periods) == ["roll"] and d.periods["roll"] == pytest.approx((11.0, 11.0), abs=0.6)


# =====================================================================================================================
# B · a green row that should not be, a crash, a false red
# =====================================================================================================================

def test_b01_the_base_lift_is_green(deck):
    assert set(status(deck).values()) == {"ok"}


GONE = [("C11", dict(hs=None)), ("C11", dict(charts=[])), ("C12", dict(off_limit=None)), ("C12", dict(side_limit=None)),
        ("C12", dict(rope=None)), ("C16", dict(rope=None)), ("C13", dict(winch=K.Winch(None, 3.0, .05, 1))),
        ("C13", dict(winch=K.Winch(3.0, None, .05, 1))), ("C13", dict(winch=K.Winch(3.0, 3.0, .05, None))),
        ("C14", dict(winch=K.Winch(3.0, 3.0, None, 1))), ("C14", dict(allowed=None)), ("C15", dict(daf=None)),
        ("C15", dict(winch=K.Winch(3.0, 3.0, None, 1))), ("C13", dict(mode=K.OFF)), ("C13", dict(mode=K.PASSIVE)),
        ("C14", dict(mode=K.PASSIVE, unit=K.Unit(None, 60., 1e3, 9e3))), ("C14", dict(mode=K.PASSIVE, unit=K.Unit(8., None, 1e3, 9e3))),
        ("C14", dict(mode=K.PASSIVE, unit=K.Unit(8., 60., None, 9e3))), ("C14", dict(mode=K.PASSIVE, unit=K.Unit(8., 60., 1e3, None))),
        ("C15", dict(mode=K.PASSIVE, unit=K.Unit()))]


def test_b02_missing_inputs_one_by_one_and_in_pairs(deck):
    """The row that needs it is never green, whatever else is missing too."""
    for i, (row, k) in enumerate(GONE):
        assert status(deck, **k)[row] in ("not_checked", "red"), (row, k)
        row2, k2 = GONE[(i * 7 + 3) % len(GONE)]
        if not set(k) & set(k2):
            s = status(deck, **k, **k2)
            assert s[row] != "ok" and s[row2] != "ok", (k, k2)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -1.0, True, "x"])
def test_b03_bad_numbers_are_refused_in_words(deck, bad):
    for name in ("load", "rope", "hs", "off_limit", "side_limit", "allowed", "daf"):
        with pytest.raises(ValueError, match="must be a number"):
            K.rows(deck, a_lift(**{name: bad}))
    for w in (K.Winch(bad, 3., .05, 1), K.Winch(3., bad, .05, 1), K.Winch(3., 3., bad, 1), K.Winch(3., 3., .05, bad)):
        with pytest.raises(ValueError, match="must be a"):
            K.rows(deck, a_lift(winch=w))


def test_b04_short_shifted_or_coarse_motions():
    m = motion(**SEA)
    for d in (K.still(m, seconds=120), K.still(m, seconds=590)):
        s = {r.check: r.status for r in K.rows(d, a_lift())}
        assert all(s[c] == "not_checked" for c in ("C12", "C13", "C14", "C15", "C16")), s
    d = K.still(m, lead=60.0)
    assert {r.check: r.status for r in K.rows(d, a_lift())}["C12"] == "not_checked"
    assert {r.check: r.status for r in K.rows(d, a_lift(mode=K.PASSIVE))}["C14"] == "not_checked"
    with pytest.raises(ValueError):
        K.still(m, dt=0.2)
    with pytest.raises(ValueError, match="same times"):
        K.work_out(K.still(m), a_lift(against=K.still(m, begin=VM.T0 + 5.0)))


def test_b05_resonance_is_red_and_amber(deck):
    s = status(deck, rope=K.pendulum_length(11.0))
    assert s["C16"] == "amber" and s["C12"] == "red"


def test_b06_the_limits_themselves(deck):
    """A winch with exactly what is asked: amber; a hair less: red. Chart gap, past the chart, closer than the chart: red."""
    n = K.work_out(deck, a_lift())
    assert status(deck, winch=K.Winch(n.asked_speed, 9., .05, 1))["C13"] == "amber"
    assert status(deck, winch=K.Winch(n.asked_speed * .999, 9., .05, 1))["C13"] == "red"
    for c in (L.Chart([10., 14., 18.], [2e4, None, 1.2e4], dict(hs=2.5)), L.Chart([10., 13.], [2e4, 1.9e4], dict(hs=2.5)),
              L.Chart([15., 18.], [2e4, 1.9e4], dict(hs=2.5)), L.Chart([10., 14.], [2e4, math.nan], dict(hs=2.5))):
        assert status(deck, charts=[c])["C11"] == "red"
    two = [L.Chart([10., 14.], [2e4, 1.9e4], dict(hs=2.5, duty=d)) for d in "ab"]
    assert status(deck, charts=two)["C11"] == "not_checked"
    assert status(deck, charts=two, config=dict(duty="a"))["C11"] == "ok"


def test_b07_unit_out_of_its_range_or_stroke(deck):
    assert status(deck, mode=K.PASSIVE)["C14"] == "ok"
    assert status(deck, mode=K.PASSIVE, load=9500.0)["C14"] == "red"
    s = status(deck, mode=K.PASSIVE, unit=K.Unit(1.0, 60.0, 1e3, 9e3))
    assert s["C14"] == "red" and s["C15"] != "ok"


# ---- faults found: each of these failed when it was written, and says what is right ------------------------------------

@pytest.mark.parametrize("hoisting", [-1.0, math.nan])
def test_f01_lowering_does_not_make_a_pick_up_lighter(deck, boat, hoisting):
    """FAULT. ``hoisting``: "m/s of the hook, up or down". In the mode Off nothing looks at it: a minus sign (lowering) or a
    number that is none takes the lift-off's jerk away and C15 turns from red to green. (With a winch that follows, C13
    refuses both in words.)"""
    k = dict(mode=K.OFF, against=boat, at=(0.0, 3.0, 2.0), stiffness=1e5)
    assert status(deck, hoisting=0.0, **k)["C15"] == "red"
    try:
        got = status(deck, hoisting=hoisting, **k)["C15"]
    except ValueError:
        return
    assert got == "red"


def test_f02_constant_tension_without_its_deck_has_no_winch_speed(deck):
    """FAULT. Constant tension follows the deck the load stands on. Not entered: C14 and C15 say so, but C13 compares the
    winch with the tip's motion against the seabed and is green."""
    s = status(deck, mode=K.TENSION, against=None)
    assert s["C14"] == s["C15"] == "not_checked"
    assert s["C13"] == "not_checked"


@pytest.mark.parametrize("key,a,b", [("boom", 20.0, 40.0), ("duty", "deck", "subsea")])
def test_f03_the_wave_height_does_not_choose_the_boom(deck, key, a, b):
    """FAULT. Two boom lengths (or duties), nothing entered about which. Their columns stand at 1.5 m and 2.0 m; for 1.2 m the
    next higher column of ALL charts is the short boom's, so its 12 t are used: 41.7 %, green. The long boom holds 5.2 t:
    96 %. With equal columns the same lift is "Several charts fit", not checked."""
    charts = [L.Chart([10., 20.], [16000., 12000.], {key: a, "hs": 1.5}), L.Chart([10., 20.], [9000., 5200.], {key: b, "hs": 2.0})]
    assert status(deck, charts=charts, hs=1.2)["C11"] == "not_checked"


@pytest.mark.parametrize("which", ["no winch data", "boom over the stern"])
def test_f04_wave_height_0_on_a_ship_that_moves(deck, which):
    """FAULT. SHIP-API: "only hs = 0 on a ship that moves is caught". It is caught by the factor alone: with a winch number
    missing there is no factor, and a ship that rolls ±5° under a boom over the stern lifts the tip hardly (× 1.0048)."""
    calm = [L.Chart([10., 14., 18.], [20000., 16000., 12000.], dict(hs=h)) for h in (0.0, 2.0)]
    assert status(deck, charts=calm, hs=0.0)["C11"] == "not_checked"                      # as promised
    if which == "no winch data":
        assert status(deck, charts=calm, hs=0.0, winch=K.Winch())["C11"] == "not_checked"
        return
    rolls = K.still(motion(roll=[(5.0, 11.0, 0.0)]))
    assert status(rolls, charts=calm, hs=0.0, tip=(18.0, 0.0, 19.0), foot=(4.0, 0.0, 9.0))["C11"] == "not_checked"


def test_f05_a_load_that_stands_beside_the_tip(deck, boat):
    """FAULT. The load stands 20 m beside the boom's tip on the boat (``at``): the rope leans atan(20 / 80) = 14.0° outwards
    before anything moves. ``work_out`` takes the mean off: 1.5°, green against a limit of 6°, and nothing says so."""
    k = dict(against=boat, at=(4.0, 38.0, 0.0), stiffness=1e5)
    r = K.rows(deck, a_lift(off_limit=6.0, side_limit=6.0, **k))[1]
    assert r.status in ("red", "not_checked"), r.message


def test_f06_a_swing_in_step_with_a_long_swell():
    """FAULT. Wind sea and swell: roll 2° at 6 s with 1° at 16 s. The up-crossings give ONE period, 6.0 s. A rope of 63.6 m
    swings in 16.0 s, exactly the swell: C12's own sum gives 8.8° (3 – 4° at 40 m) – and C16 says nothing is in step."""
    d = K.still(motion(roll=[(2.0, 6.0, 1.0), (1.0, 16.0, 0.0)]))
    lift = a_lift(rope=K.pendulum_length(16.0))
    assert K.work_out(d, lift).off_lead > 2 * K.work_out(d, a_lift(rope=40.0)).off_lead
    assert K.rows(d, lift)[5].status == "amber"


def test_f07_hoisting_takes_speed_from_the_winch(deck):
    """FAULT. A winch of 1.0 m/s that hoists 0.9 m/s has 0.1 m/s left to follow a tip that goes 0.78 m/s: by the bound of a17
    the hook moves by most of the tip's motion. C14 works out the hook as if the whole 1.0 m/s were there: ±0.04 m, green."""
    k = dict(winch=K.Winch(1.0, 3.0, .05, 1), hoisting=0.9)
    r = K.rows(deck, a_lift(**k))
    assert r[2].status == "red"
    slow = K.work_out(deck, a_lift(winch=K.Winch(0.1, 3.0, .05, 1))).left
    assert slow > 0.5
    assert r[3].status != "ok"


def test_f08_numbers_of_another_lift(deck):
    """FAULT. ``Lift`` can be changed after ``work_out``: rows(deck, lift, n) then judges the new lift with the old numbers.
    Rope 80 → 30 m: C12 stays green, worked out again it is red."""
    lift = a_lift()
    n = K.work_out(deck, lift)
    lift.rope = 30.0
    assert K.rows(deck, lift)[1].status == "red"
    try:
        got = K.rows(deck, lift, n)[1].status
    except ValueError:
        return
    assert got != "ok"


def test_f09_a_deck_without_its_periods(deck):
    """FAULT. ``Deck`` made by hand (a recorded motion) has no ``periods``: C16 says "nothing moves the crane", green, with
    the rope in step with the roll."""
    bare = K.Deck(deck.t, deck.o, deck.R, deck.start)
    assert bare.moves
    assert K.rows(bare, a_lift(rope=30.0))[5].status != "ok"


def test_f10_the_lifts_range_without_the_rope_of_now(deck):
    """FAULT (small). rope 30 m is in step with the roll (11 s, amber); ``ropes`` = (100, 120) hides it."""
    assert status(deck, rope=30.0)["C16"] == "amber"
    assert status(deck, rope=30.0, ropes=(100.0, 120.0))["C16"] != "ok"


def test_f11_a_swing_that_heave_alone_builds_up():
    """FAULT (physics that no row names). The rope's pull goes up and down with the tip: θ'' + 2ζωθ' + (g + z'')/L · θ = 0. When
    the heave's period is half the swing's, this grows once z''/g > 4ζ = 0.08 (Mathieu). Heave ±2 m at 7 s: 0.164. Rope 48.7 m
    (14 s). My RK4 of the whole pendulum from 0.5° reaches more than 10° in ten minutes and still grows.
    (An irregular sea does it less; a long regular swell does.)"""
    W, L_ = PI2 / 7.0, K.pendulum_length(14.0)
    w, h, th, v, most = PI2 / 14.0, 0.02, math.radians(0.5), 0.0, 0.0
    f = lambda t, a, b: -(g - 2.0 * W * W * math.sin(W * t)) / L_ * math.sin(a) - 2 * 0.02 * w * b
    for i in range(30000):
        t = i * h
        k1, l1 = v, f(t, th, v)
        k2, l2 = v + h / 2 * l1, f(t + h / 2, th + h / 2 * k1, v + h / 2 * l1)
        k3, l3 = v + h / 2 * l2, f(t + h / 2, th + h / 2 * k2, v + h / 2 * l2)
        k4, l4 = v + h * l3, f(t + h, th + h * k3, v + h * l3)
        th, v = th + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4), v + h / 6 * (l1 + 2 * l2 + 2 * l3 + l4)
        most = max(most, abs(th))
    assert math.degrees(most) > 10.0
    d = K.still(motion(heave=[(2.0, 7.0, 0.0)], roll=[(0.05, 8.0, 0.0)]))
    r = K.rows(d, a_lift(rope=L_, mode=K.OFF))
    assert r[5].status == "amber" or "half" in r[5].leaves_out + r[1].leaves_out + " ".join(r[5].notes + r[1].notes)


def test_f12_picking_up_from_the_seabed_is_said(deck):
    """FAULT. SHIP-API: "picking up from the seabed" is printed as left out – no row says it, and C15 is green with the hook
    hoisting 1 m/s and ``against`` = None = the seabed."""
    r = K.rows(deck, a_lift(mode=K.OFF, hoisting=1.0, stiffness=1e6))[4]
    assert r.status != "ok" or "seabed" in r.leaves_out


def test_f12b_a_swinging_load_pulls_harder(deck):
    """FAULT (words). At the lowest point of a swing of θ the rope carries m g (1 + θ²): 20° = + 12 %. C15 neither counts it
    nor says so."""
    assert "swing" in K.rows(deck, a_lift())[4].leaves_out


def test_f13_the_tips_own_weight_factor_is_known_without_the_winch():
    """FAULT (a red that is hidden). SHIP-API: "a number over its limit is red also when something else is missing" and "the
    factor is never less than the tip's own motion gives". Heave ±2.5 m at 7 s = × 1.205 at least, planned with × 1.05; with the
    winch's reaction time not entered C15 only says "not checked"."""
    d = K.still(motion(heave=[(2.5, 7.0, 0.0)]))
    assert status(d, mode=K.OFF, daf=1.05)["C15"] == "red"
    assert status(d, winch=K.Winch(9.0, 9.0, None, 1), daf=1.05)["C15"] == "red"


@pytest.mark.parametrize("which", ["range", "area"])
def test_f14_an_arc_of_more_than_a_turn(which):
    """FAULT. A crane that turns 200° either way (−200 … 200, 400° in all) reaches everything; it is read as 160 … 200 only.
    The other way round it is a hole: a no-go area typed 0 … 400 blocks 0 … 40 and leaves 100° free."""
    try:
        if which == "range":
            assert K.Slewing(-200, 200).blocked(0) == []
        else:
            assert K.Slewing(areas=[K.Area("All", 0, 400)]).blocked(100) == ["All"]
    except ValueError:
        pass                                                 # (refused in words is right too)


def test_f15_an_area_added_later_counts():
    """FAULT. ``Slewing`` is no frozen thing and ``areas`` a plain list; an area put in after it was made blocks nothing."""
    s = K.Slewing()
    try:
        s.areas.append(K.Area("House", 10, 20))
    except (AttributeError, TypeError):
        return                                               # (a tuple: refused is right too)
    assert s.blocked(15) == ["House"]


@pytest.mark.parametrize("name,value", [("load", None), ("rigging", None), ("hook_block", None), ("hoisting", None), ("charts", None),
                                        ("foot", None), ("foot", (4.0, 4.0)), ("foot", (4.0, 4.0, math.nan)), ("ropes", (None, 50.0)),
                                        ("ropes", (10.0,)), ("ropes", ()), ("config", dict(hs=2.0)), ("boom", "40"), ("load", "5000")])
def test_f16_no_crash_without_a_plain_sentence(deck, boat, name, value):
    """FAULT. ``Lift``: "None = not entered: never guessed". These end in a TypeError / IndexError or Python's own words –
    or (a bearing height that is no number) are quietly left out of the lever arm."""
    try:
        got = K.rows(deck, a_lift(**{"against": boat, "stiffness": 1e5, name: value}))
    except ValueError as e:
        assert not any(w in str(e) for w in ("unpack", "convert", "truth value", "reshape")), str(e)
    else:
        assert any(r.status == "not_checked" for r in got) or (name, value) in (("load", "5000"), ("hoisting", None)), name


def test_f17_area_round_nothing_is_a_sentence():
    """FAULT (small). No corners: "cannot reshape array of size 0 into shape (0)"."""
    with pytest.raises(ValueError, match="Boat"):
        K.area_round("Boat", (0.0, 0.0), [])


# =====================================================================================================================
# Round 2 · the changed parts only
# =====================================================================================================================

def roll_deck(deg, seconds=600.0, lead=600.0, dt=0.05):
    """A ship that only rolls: ``deg(t)`` in degrees, t = 0 where the stretch begins. Plain rotation about x by hand."""
    t = np.arange(round((lead + seconds) / dt) + 1) * dt
    r = np.radians(deg(t - lead))
    R = np.zeros((len(t), 3, 3))
    R[:, 0, 0], R[:, 1, 1], R[:, 2, 2] = 1.0, np.cos(r), np.cos(r)
    R[:, 1, 2], R[:, 2, 1] = -np.sin(r), np.sin(r)
    return K.Deck(t, np.zeros((len(t), 3)), R, round(lead / dt))


def wave(T, t):
    return np.sin(PI2 / T * t)


def seas(t, a, b, at=510.0, over=40.0):
    """Roll ``a`` degrees at 6 s, then ``b`` degrees at 11 s, faded over 40 s round ``at`` (no jump in speed)."""
    k = 0.5 - 0.5 * np.cos(math.pi * np.clip((t - at) / over + 0.5, 0.0, 1.0))
    return a * (1 - k) * wave(6, t) + b * k * wave(11, t)


def test_r2_01_numbers_of_a_deck_that_is_gone():
    """FAULT. ``made_of`` keeps ``id(deck)`` only. Python gives a freed object's address to the next one, so the calm sea's
    numbers were taken for the rough sea's ship. The app makes a new Deck per sea state: exactly this order."""
    l = a_lift(mode=K.OFF, allowed=5.0)
    taken = 0
    for _ in range(12):
        calm = K.still(motion(heave=[(0.05, 8.0, 0.0)]), seconds=600, lead=600, dt=0.1)
        n = K.work_out(calm, l)
        del calm
        rough = K.still(motion(heave=[(2.5, 7.0, 0.0)], roll=[(5.0, 11.0, 0.0)]), seconds=600, lead=600, dt=0.1)
        try:
            K.rows(rough, l, n)
            taken += 1
        except ValueError:
            pass
        del rough
    assert taken == 0


def test_r2_02_a_small_swell_in_step_is_not_hidden_by_a_big_roll():
    """FAULT. Roll 2° at 14 s + 0.4° at 5 s: the second holds 0.16 / 4.16 = 3.8 % of the energy, so it is left out. A rope of
    g (5 / 2π)² = 6.2 m swings in step with it: resonance multiplies by up to 1 / 2ζ = 25, a non-resonant part by ~1.
    Energy says nothing about what the swing does with it: C16 is green, and the rope leans 30°."""
    d = K.still(motion(roll=[(2.0, 14.0, 0.0), (0.4, 5.0, 1.0)]))
    l = a_lift(rope=g * (5 / PI2) ** 2)
    n = K.work_out(d, l)
    assert n.off_lead > 20.0
    assert K.rows(d, l, n)[5].status == "amber"


def test_r2_03_a_sea_that_changes_at_the_end_of_the_stretch():
    """FAULT. The Hann window weighs the ends of the stretch with almost nothing. Roll 1° at 6 s, the last ~90 s 3° at 11 s
    (more than half of all the energy: 9 · 90 / (510 + 810) = 61 %): deck.periods says 6 s only."""
    d = roll_deck(lambda t: seas(t, 1.0, 3.0))
    assert max(d.periods["roll"]) > 10.0


def test_r2_04_six_green_rows_with_resonance_on_the_way():
    """FAULT, what r2_03 leads to. The rope is 80 m now and passes 25 – 80 m over the lift; 30 m swings in 11 s, the period
    of the roll in the last 90 s. C12 only sees the 80 m: C16 is the one row that can warn, and it is green too."""
    d = roll_deck(lambda t: seas(t, 1.0, 3.0))
    assert K.work_out(d, a_lift(rope=30.0)).off_lead > 20.0
    got = {r.check: r.status for r in K.rows(d, a_lift(ropes=(25.0, 80.0)))}
    assert set(got.values()) != {"ok"} and got["C16"] == "amber"


def test_r2_05_everything_else_may_be_none(deck):
    """FAULT. SHIP-API: "Everything else may be None". winch, unit and config None: AttributeError / TypeError."""
    for name in ("winch", "unit", "config"):
        for mode in (K.ACTIVE, K.PASSIVE):
            try:
                K.rows(deck, a_lift(**{"mode": mode, name: None}))
            except ValueError:
                pass


def test_r2_06_rows_with_numbers_checks_the_masses_in_words(deck):
    """FAULT (small). ``load`` set to None after ``work_out``: float(None) comes before the check of ``made_of``."""
    l = a_lift()
    n = K.work_out(deck, l)
    l.load = None
    with pytest.raises(ValueError):
        K.rows(deck, l, n)


@pytest.mark.parametrize("key", ["arm", "load", "limits", "moving", "why", "factor"])
def test_r2_07_a_chart_key_with_the_name_of_an_argument(deck, key):
    """FAULT (small). ``config`` is spread into ``chart_at_sea``'s own arguments: a chart set-up called "arm" (a real word
    for a crane's arm) ends in "got multiple values for keyword argument"."""
    charts = [L.Chart([10.0, 20.0], [20000.0, 12000.0], {"hs": 2.5, key: 5})]
    try:
        K.rows(deck, a_lift(charts=charts, config={key: 5}))
    except ValueError:
        pass


def test_r2_08_the_rope_is_the_long_side(deck):
    """FAULT (small, on the unsafe side). ``rope`` = metres from the tip to the load's centre of gravity: the long side of
    the triangle. 28.2 m beside a rope of 80 m leans asin(28.2 / 80) = 20.64°, over a limit of 20°; atan gives 19.4°."""
    flat = K.still(motion(), seconds=600, lead=600, dt=0.1)
    n = K.work_out(flat, a_lift(against=K.fixed(flat), at=(4.0, 18.0 + 28.2, 0.0), stiffness=1e5))
    assert n.off_lead == pytest.approx(math.degrees(math.asin(28.2 / 80.0)), abs=0.05)


def test_r2_09_hoisting_takes_its_part_by_hand(deck):
    """Winch 3 m/s of rope on 2 falls, hoisting 0.5 m/s of hook = 1 m/s of rope: 1 m/s of hook is left to follow with.
    C13 asks (v + 0.5) · 2 / 3. Against a winch of 2 m/s that does not hoist the hook does the same."""
    a = K.work_out(deck, a_lift(winch=K.Winch(3.0, 3.0, 0.05, 2), hoisting=0.5))
    b = K.work_out(deck, a_lift(winch=K.Winch(2.0, 3.0, 0.05, 2)))
    assert a.left == pytest.approx(b.left, rel=1e-12)
    r = K.rows(deck, a_lift(winch=K.Winch(3.0, 3.0, 0.05, 2), hoisting=0.5), a)[2]
    assert r.use == pytest.approx((a.asked_speed + 0.5) * 2 / 3, rel=1e-6)


@pytest.mark.parametrize("hoisting", [3.0, 3.0 - 1e-10, 5.0, 100.0])
def test_r2_10_nothing_left_to_follow_with(deck, boat, hoisting):
    """All rope speed goes into hoisting: the hook goes with the tip – all of its movement, never green."""
    for more in (dict(), dict(against=boat, at=(4.0, 18.0, 0.0), stiffness=1e5, mode=K.TENSION)):
        l = a_lift(hoisting=hoisting, **more)
        n = K.work_out(deck, l)
        s = n.series["asked"]
        assert n.held is None and n.left == pytest.approx(max(abs(s - s.mean())), rel=0.05)
        assert [r.status for r in K.rows(deck, l, n)][2:4] == ["red", "red"]


def test_r2_11_at_not_given_is_never_green(deck, boat):
    """Where the load stands is not known: lean, winch, what is left and the weight wait for it, in every mode."""
    for mode in K.MODES:
        got = status(deck, mode=mode, against=boat, at=None, stiffness=1e5, allowed=50.0)
        assert "ok" not in (got["C12"], got["C13"], got["C14"], got["C15"]), mode


def test_r2_12_one_set_up_only(deck):
    """Two duties on one boom, each with other columns: none picked = not checked; picked = that duty's own next column."""
    chart = lambda cap, **c: L.Chart([10.0, 20.0], [cap * 1.3, cap], c)
    charts = [chart(12000.0, boom=30.0, duty="deck", hs=2.0), chart(5200.0, boom=30.0, duty="subsea", hs=3.0)]
    assert status(deck, charts=charts, boom=25.0)["C11"] == "not_checked"
    use = {d: K.rows(deck, a_lift(charts=charts, boom=25.0, config=dict(duty=d)))[0].use for d in ("deck", "subsea")}
    assert use == dict(deck=pytest.approx(5 / 12), subsea=pytest.approx(5 / 5.2))


def test_r2_13_the_least_factor(deck):
    """No unit data: the factor is the tip's own 1 + a / g ("at least"), never green; red once it is over the DAF."""
    l = a_lift(mode=K.PASSIVE, unit=K.Unit())
    n = K.work_out(deck, l)
    assert n.factor == pytest.approx(1 + n.accel / g, rel=1e-9) and n.missing
    assert status(deck, mode=K.PASSIVE, unit=K.Unit())["C15"] == "not_checked"
    assert status(deck, mode=K.PASSIVE, unit=K.Unit(), daf=1.0 + 0.5 * n.accel / g)["C15"] == "red"


def test_r2_14_slewing_more_than_a_turn_and_frozen():
    """350° → 10° + 720° is all round; a list changed afterwards changes nothing; an area of a whole turn blocks all."""
    areas = [K.Area("House", 150.0, 210.0)]
    s = K.Slewing(areas=areas)
    areas.append(K.Area("Mast", 0.0, 20.0))
    assert s.blocked(10.0) == [] and s.blocked(180.0) == ["House"]
    with pytest.raises(Exception):
        s.areas = ()
    for a, b in ((350.0, 730.0), (-200.0, 200.0), (0.0, 360.0)):
        assert not any(K.Slewing(a, b).blocked(x) for x in range(-720, 721, 7))
        assert all(K.Slewing(areas=[K.Area("All", a, b)]).blocked(x) for x in range(-720, 721, 7))
