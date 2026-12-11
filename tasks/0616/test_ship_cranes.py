"""Task 0616: the prototype's maths against hand calculations.

    ~/venv/bin/python -m pytest -q tasks/0616
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ship_cranes as S  # noqa: E402

DT = 0.02


def sine(amp, period, seconds=120.0, dt=DT):
    t = np.arange(0.0, seconds, dt)
    return t, amp * np.sin(2 * math.pi * t / period)


# ---------------------------------------------------------------------------------------------------------------------
# 1 · the ship and a point on it
# ---------------------------------------------------------------------------------------------------------------------

def test_turn_matrix_is_the_apps():
    """Ry(pitch) · Rx(roll): roll lifts starboard (+y), pitch lowers the stern (+x)."""
    R = S.rot_xy(math.radians(10), 0.0)
    assert R @ np.array([0, 1, 0]) == pytest.approx([0, math.cos(math.radians(10)), math.sin(math.radians(10))])
    R = S.rot_xy(0.0, math.radians(10))
    assert R @ np.array([1, 0, 0]) == pytest.approx([math.cos(math.radians(10)), 0, -math.sin(math.radians(10))])
    R = S.rot_xy(0.3, -0.2)
    assert R @ R.T == pytest.approx(np.eye(3), abs=1e-12)


def test_a_point_on_the_ship_by_hand():
    """Hand: roll 4°, a tip 25 m to starboard and 20 m up rises 25 · sin 4° − 20 · (1 − cos 4°) = 1.695 m."""
    R = S.rot_xy(math.radians(4), 0.0)
    assert (R @ np.array([0, 25.0, 20.0]))[2] - 20.0 == pytest.approx(25 * math.sin(math.radians(4))
                                                                    - 20 * (1 - math.cos(math.radians(4))))
    assert 25 * math.sin(math.radians(4)) - 20 * (1 - math.cos(math.radians(4))) == pytest.approx(1.695, abs=1e-3)
    # pitch 1.5° (stern down), an A-frame sheave 51.5 m aft: it goes DOWN 51.5 · sin 1.5° = 1.348 m
    R = S.rot_xy(0.0, math.radians(1.5))
    assert (R @ np.array([51.5, 0, 0.0]))[2] == pytest.approx(-1.348, abs=1e-3)


@pytest.mark.parametrize("state", ["CALM", "ROUGH"])
def test_small_angle_form_is_close_and_the_ship_moves_as_its_table(state):
    ship = S.Ship(state=state)
    t = np.arange(0.0, 120.0, 0.04)
    h, r, p = ship.channels(t)
    tab = S.VM.TABLE[state]
    assert tab["roll"][0] * 0.8 <= math.degrees(S.peak(r)) <= tab["roll"][1] * 1.2
    assert tab["heave"][0] * 0.8 <= S.peak(h) <= tab["heave"][1] * 1.2
    tip = (18.0, 22.0, 19.0)
    exact = ship.world(tip, t)[:, 2] - tip[2]
    hand = ship.small(tip, t)
    assert np.max(np.abs(exact - hand)) < (0.06 if state == "ROUGH" else 0.006)       # the (1 − cos) part
    # the list of sines says the same as the channels
    terms = sum(a * np.sin(ph - w * (t + S.VM.T0)) for a, w, ph in ship.terms(tip))
    assert terms == pytest.approx(hand, abs=1e-9)


def test_down_in_the_ships_frame():
    ship = S.Ship()
    t = np.arange(0.0, 30.0, 0.5)
    d = ship.gravity(t)
    assert np.linalg.norm(d, axis=1) == pytest.approx(1.0)
    _h, r, p = ship.channels(t)
    assert d[:, 1] == pytest.approx(-np.sin(r) * np.cos(p))      # starboard up: "down" leans to port in her frame
    assert d[:, 0] == pytest.approx(np.sin(p))


# ---------------------------------------------------------------------------------------------------------------------
# 2 · heave compensation
# ---------------------------------------------------------------------------------------------------------------------

def test_what_a_sine_asks_of_the_winch():
    """Hand: ±2.5 m at 8.5 s -> 2π · 2.5 / 8.5 = 1.848 m/s and 4π² · 2.5 / 8.5² = 1.366 m/s²."""
    v, a = S.sine_needs(2.5, 8.5)
    assert v == pytest.approx(1.848, abs=1e-3)
    assert a == pytest.approx(1.366, abs=1e-3)
    assert S.sine_needs(1.0, 8.0)[0] == pytest.approx(0.7854, abs=1e-4)


def test_a_winch_inside_its_limits_takes_it_all_out():
    _t, z = sine(1.0, 8.0)
    r = S.ahc(z, DT, line_speed=2.0, line_accel=3.0)
    assert S.peak(r["hook"]) < 1e-6
    assert r["taken_out"] > 0.999999
    assert np.max(np.abs(r["speed"])) == pytest.approx(0.7854, abs=2e-3)
    assert r["at_limit"] == 0.0


def test_reaction_time_leaves_a_rest_by_hand():
    """Hand: following 0.10 s late leaves 2 a sin(ω τ / 2) = 2 · sin(π · 0.1 / 8) = 0.0785 m of a 1 m, 8 s heave."""
    _t, z = sine(1.0, 8.0)
    r = S.ahc(z, DT, line_speed=5.0, line_accel=50.0, delay=0.10)
    want = 2 * math.sin(math.pi * 0.10 / 8.0)
    assert want == pytest.approx(0.0785, abs=1e-4)
    assert S.peak(r["hook"][500:]) == pytest.approx(want, rel=0.02)
    assert r["taken_out"] == pytest.approx(1 - want, abs=0.01)          # 92 %


def test_a_slow_winch_never_passes_its_speed_and_leaves_more():
    _t, z = sine(1.0, 8.0)                                               # asks 0.785 m/s
    left = []
    for vmax in (1.0, 0.7, 0.5, 0.3):
        r = S.ahc(z, DT, line_speed=vmax, line_accel=5.0)
        assert np.max(np.abs(r["speed"])) <= vmax + 1e-9
        left.append(S.peak(r["hook"][500:]))
    assert left[0] < 1e-6 and left[1] > 0.005
    assert left == sorted(left)                                          # slower -> more is left
    # a winch that can only do 0.3 m/s moves a triangle of at most 0.3 · 8 / 4 = 0.6 m: at least 0.4 m stays
    assert left[3] >= 0.4 - 1e-6


def test_falls_multiply_the_rope():
    """2 falls: the drum moves 2 m of rope per m of hook (the app's ``lifting_reeve.payout``), so the same winch
    follows half as fast."""
    _t, z = sine(1.0, 8.0)
    one = S.ahc(z, DT, line_speed=1.0, line_accel=5.0, falls=1)
    two = S.ahc(z, DT, line_speed=1.0, line_accel=5.0, falls=2)
    assert S.peak(one["hook"]) < 1e-6
    assert S.peak(two["hook"][500:]) > 0.1                               # 0.5 m/s at the hook < 0.785 asked
    assert np.max(np.abs(two["speed"])) <= 1.0 + 1e-9
    assert two["line"] == pytest.approx(2 * two["paid"])
    assert S.REEVE.payout(2, 1.0) == 2.0
    # the drum: 1 m of rope on a 0.6 m radius = 95.5°
    assert one["drum"][100] == pytest.approx(math.degrees(one["line"][100] / 0.6))


def test_gas_spring_by_hand():
    """Hand: 8 t on 200 bar -> A = 8000 · 9.81 / 2e7 = 0.003924 m²; with 0.5 m³ of gas k = 1.4 · 2e7 · A² / 0.5 =
    862 N/m -> T = 2π sqrt(8000 / 862) = 19.1 s. The period depends only on V / A."""
    A = 8000 * S.G / 200e5
    assert A == pytest.approx(0.003924, abs=1e-6)
    k = S.gas_spring(200e5, A, 0.5)
    assert k == pytest.approx(862.3, abs=0.5)
    assert S.gas_period(8000, 200e5, 0.5) == pytest.approx(2 * math.pi * math.sqrt(8000 / k))
    assert S.gas_period(8000, 200e5, 0.5) == pytest.approx(19.14, abs=0.02)
    # twice the load at twice the area and volume: the same period
    assert S.gas_period(16000, 200e5, 1.0) == pytest.approx(S.gas_period(8000, 200e5, 0.5))
    assert S.gas_volume(8000, 200e5, 19.14) == pytest.approx(0.5, abs=0.002)
    # hand: T = 2π sqrt(V / (A n g))
    assert 2 * math.pi * math.sqrt(0.5 / (A * 1.4 * S.G)) == pytest.approx(19.14, abs=0.02)


def test_transmissibility_by_hand():
    assert S.transmissibility(0.0, 0.15) == pytest.approx(1.0)
    assert S.transmissibility(math.sqrt(2), 0.15) == pytest.approx(1.0)         # the crossing point, any damping
    assert S.transmissibility(math.sqrt(2), 0.4) == pytest.approx(1.0)
    assert S.transmissibility(1.0, 0.15) == pytest.approx(math.sqrt(1 + 0.09) / 0.3)   # 3.48: worse than nothing
    # hand, no damping: 1 / (r² − 1) -> r = 2.5 leaves 0.190
    assert S.transmissibility(2.5, 0.0) == pytest.approx(1 / 5.25)


@pytest.mark.parametrize("wave, natural", [(8.0, 20.0), (11.0, 20.0), (8.0, 8.0), (14.0, 10.0)])
def test_passive_unit_follows_the_formula(wave, natural):
    """The time-stepped gas spring gives the formula's share at one wave period (after the start has died out)."""
    t, z = sine(0.8, wave, seconds=400.0)
    r = S.passive(z, DT, natural, zeta=0.15)
    got = S.peak(r["hook"][len(t) // 2:]) / 0.8
    assert got == pytest.approx(S.transmissibility(natural / wave, 0.15), rel=0.03)


def test_passive_unit_on_its_end_stops():
    t, z = sine(2.0, 10.0, seconds=300.0)
    free = S.passive(z, DT, 22.0, zeta=0.15)
    short = S.passive(z, DT, 22.0, zeta=0.15, stroke=1.0)
    assert free["at_end"] == 0.0 and short["at_end"] > 0.05
    assert np.max(np.abs(short["travel"])) <= 0.5 + 1e-9
    assert short["taken_out"] < free["taken_out"]


def test_rope_bounce_period_by_hand():
    """Hand: 10 t on 1,000 m of rope with EA = 60 MN: T = 2π sqrt(10000 · 1000 / 6e7) = 2.57 s; a 100 t load on
    2,000 m with the same water again as added mass: 2π sqrt(2e5 · 2000 / 6e7) = 16.2 s – inside the waves."""
    assert S.rope_period(10_000, 6e7, 1000.0) == pytest.approx(2.565, abs=0.005)
    assert S.rope_period(100_000, 6e7, 2000.0, added=100_000) == pytest.approx(16.22, abs=0.02)


# ---------------------------------------------------------------------------------------------------------------------
# 3 · the rope in the crane's frame
# ---------------------------------------------------------------------------------------------------------------------

def test_off_lead_and_side_lead_by_hand():
    """Ship heeled 5° with starboard DOWN (roll −5°): a boom over starboard sees the load pull outwards by 5°
    (off-lead), a boom pointing aft sees it 5° across (side-lead)."""
    down = -S.rot_xy(math.radians(-5), 0.0)[2, :]
    off, side = S.lead_angles(down, 90.0)
    assert (off, side) == (pytest.approx(5.0), pytest.approx(0.0, abs=1e-9))
    off, side = S.lead_angles(down, 0.0)
    assert (off, side) == (pytest.approx(0.0, abs=1e-9), pytest.approx(5.0))
    # stern down 2° (pitch +2°): a boom over the stern sees 2° off-lead
    down = -S.rot_xy(0.0, math.radians(2))[2, :]
    off, side = S.lead_angles(down, 0.0)
    assert (off, side) == (pytest.approx(2.0), pytest.approx(0.0, abs=1e-9))
    # at 45° the lean is shared: tan²(off) + tan²(side) = tan²(5°)
    down = -S.rot_xy(math.radians(-5), 0.0)[2, :]
    off, side = S.lead_angles(down, 45.0)
    assert math.tan(math.radians(off)) ** 2 + math.tan(math.radians(side)) ** 2 == pytest.approx(
        math.tan(math.radians(5)) ** 2)


def test_lever_arm_by_hand():
    """Hand: radius 14 m, tip 12 m above the bearing, 4° off-lead: 14 cos 4° + 12 sin 4° = 14.80 m (+5.7 %)."""
    assert S.moment_arm(14.0, 12.0, 0.0) == 14.0
    assert S.moment_arm(14.0, 12.0, 4.0) == pytest.approx(14.803, abs=1e-3)


def test_pendulum_by_hand():
    """Hand: 30 m of rope swings every 2π sqrt(30 / 9.81) = 10.99 s – the ship's roll period (11 s)."""
    assert S.pendulum_period(30.0) == pytest.approx(10.99, abs=0.01)
    assert S.pendulum_length(11.0) == pytest.approx(30.07, abs=0.01)
    assert S.pendulum_length(8.0) == pytest.approx(15.90, abs=0.01)
    # at its own period a tip moving ±0.2 m swings the load far wider; well off it, hardly
    t, u = sine(0.2, 11.0, seconds=400.0)
    near = S.peak(S.swing(u, DT, 30.0, zeta=0.02)[len(t) // 2:])
    far = S.peak(S.swing(u, DT, 5.0, zeta=0.02)[len(t) // 2:])
    assert near > 3.0 and far < 0.05
    # steady state at r = ω / ωn, no damping: relative swing = a r² / (1 − r²); 5 m of rope: r = 4.49 s / 11 s
    r = S.pendulum_period(5.0) / 11.0
    assert far == pytest.approx(0.2 * r * r / (1 - r * r), rel=0.05)


# ---------------------------------------------------------------------------------------------------------------------
# 4 · the A-frame and the deck crane
# ---------------------------------------------------------------------------------------------------------------------

def test_a_frame_geometry_by_hand():
    af = S.AFrame()
    assert af.sheave(0.0) == pytest.approx([46.5, 15.0])
    assert af.sheave(30.0) == pytest.approx([51.5, 5 + 10 * math.cos(math.radians(30))])
    assert af.outreach(30.0) == pytest.approx(4.0)                    # 51.5 − 47.5
    assert af.outreach(-20.0) == pytest.approx(46.5 - 10 * math.sin(math.radians(20)) - 47.5)
    # the cylinder at upright: base pin (41.0, 5.4), rod pin (46.5, 9.5) -> sqrt(5.5² + 4.1²) = 6.860 m
    assert af.cyl_length(0.0) == pytest.approx(math.hypot(5.5, 4.1))
    assert af.cyl_length(0.0) == pytest.approx(6.860, abs=1e-3)
    for tilt in (-20.0, 0.0, 17.0, 45.0):
        assert af.tilt_for(af.cyl_length(tilt)) == pytest.approx(tilt, abs=1e-9)
    assert af.cyl_length(45.0) > af.cyl_length(0.0) > af.cyl_length(-20.0)      # it pushes the frame out


def test_a_frame_hook_moves_when_it_tilts():
    """With the winch standing still the hook moves when the frame tilts: the sheave falls and the rope from the
    winch gets longer. Hand (upright -> 30° out): the sheave falls 10 (1 − cos 30°) = 1.340 m; winch (30, 6.2) to
    sheave: 18.700 m -> 22.757 m, +4.057 m of rope taken -> the hook RISES 2.72 m."""
    af = S.AFrame()
    assert af.rope_to_sheave(0.0) == pytest.approx(math.hypot(16.5, 8.8))
    assert af.rope_to_sheave(30.0) == pytest.approx(math.hypot(21.5, 13.660 - 6.2), abs=1e-3)
    assert af.hook_drop(0.0, 30.0) == pytest.approx(1.340 - 4.057, abs=2e-3)


def test_a_frame_cylinder_force_by_hand():
    """Upright, 10 t on the rope, plumb. Pulls at the sheave (46.5, 15): the load 98.1 kN down; the winch side 98.1 kN
    along (−16.5, −8.8) / 18.7 = (−0.8824, −0.4706). About the hinge (arm 10 m up) only the sideways part turns the
    frame: 10 · (−0.8824 · 98.1) = −865.6 kNm (towards the deck). The cylinders' line (5.5, 4.1) / 6.860 acts at the
    rod pin 4.5 m up: arm 4.5 · 0.8017 = 3.608 m -> 865.6 / 3.608 = 239.9 kN, 120.0 kN a cylinder, pushing."""
    af = S.AFrame()
    f = af.cyl_force(0.0, 10_000.0)
    assert f == pytest.approx(119_960, rel=2e-3)
    # twice the load, twice the force; a ship pitching changes it
    assert af.cyl_force(0.0, 20_000.0) == pytest.approx(2 * f)
    lean = af.cyl_force(0.0, 10_000.0, down=(math.sin(math.radians(2)), -math.cos(math.radians(2))))
    assert lean < f                                              # stern down: the load pulls the frame outboard
    # the cylinders' own limits: 210 bar on Ø140 = 323.3 kN pushing, on the ring (rod Ø90) 189.7 kN pulling
    push, pull = af.cyl_capacity()
    assert push == pytest.approx(323_270, rel=1e-3) and pull == pytest.approx(189_670, rel=1e-3)
    # far out the load pulls the frame over the stern: the cylinders hold it back (they pull)
    assert af.cyl_force(45.0, 10_000.0) < 0 < af.cyl_force(30.0, 10_000.0) < f < af.cyl_force(-20.0, 10_000.0)
    # what the rams can move: over the deck (−20°) 157.5 kN a cylinder per 10 t -> 323.3 / 157.5 · 10 = 20.5 t;
    # upright 26.9 t (so the paper 25 t), far out the paper 25 t
    assert af.swl_at(-20.0) == pytest.approx(20_520, rel=5e-3)
    assert af.swl_at(0.0) == af.swl and af.swl_at(45.0) == af.swl


def test_deck_crane_reaches_over_the_side():
    c = S.DeckCrane()
    c.reach((18.0, 22.0), load_kg=8000.0)
    head = c.head()
    assert head[:2] == pytest.approx([18.0, 22.0], abs=0.02)
    assert c.radius() == pytest.approx(14.0, abs=0.02)
    assert c.slew_deg() == pytest.approx(90.0, abs=0.1)
    use = c.use(8000.0)
    assert 0.5 < use < 0.9                                        # SAMPLE chart 12 t at 14 m: (8 + 0.4) / 12 = 70 %
    assert use == pytest.approx(8400.0 / 12000.0, abs=0.01)


# ---------------------------------------------------------------------------------------------------------------------
# 5 · two hooks
# ---------------------------------------------------------------------------------------------------------------------

def test_share_shift_by_hand_and_the_hang_agrees():
    """Hand: lugs 14 m apart, 0.8 m above the centre of gravity, the hook line tilted 4°: the centre of gravity
    swings 0.8 · sin 4° towards the higher hook, which takes 0.8 / 14 · tan 4° = 0.40 % of the weight more."""
    sp = S.Spool()
    assert S.share_shift(0.8, 14.0, 4.0) == pytest.approx(0.003996, abs=1e-5)
    import multi_lift as M
    level = S.two_hooks(sp, (0, 0, 20.0), (14.0, 0, 20.0), M.planar_hang)
    assert level["share"] == pytest.approx((6000.0, 6000.0), abs=1.0)
    g = math.radians(4)
    a = np.array([7 - 7 * math.cos(g), 0.0, 20.0 - 7 * math.sin(g)])
    b = np.array([7 + 7 * math.cos(g), 0.0, 20.0 + 7 * math.sin(g)])
    tilted = S.two_hooks(sp, a, b, M.planar_hang)
    assert tilted["tilt"] == pytest.approx(4.0, abs=0.02)
    assert max(tilted["angle"]) < 0.01                               # a parallelogram: both ropes stay plumb
    assert tilted["share"][1] / 12000.0 - 0.5 == pytest.approx(0.003996, abs=2e-4)     # b is the higher hook
    assert sum(tilted["share"]) == pytest.approx(12000.0, abs=1.0)


def test_a_hook_that_does_not_ride_along_changes_everything():
    """One hook 1.2 m higher than planned (the ship heaved, the quay crane did not): the load tilts by about
    atan(1.2 / 14) = 4.9° – more than a rough sea's roll gives two hooks of one ship – while the share moves only
    by the hand form's 0.8 / 14 · tan 4.9° = 0.5 %: on free-hanging ropes a height difference tilts the load, it
    does not unload a crane."""
    sp = S.Spool()
    import multi_lift as M
    up = S.two_hooks(sp, (0, 0, 21.2), (14.0, 0, 20.0), M.planar_hang)
    assert abs(up["tilt"]) == pytest.approx(math.degrees(math.atan2(1.2, 14.0)), abs=0.05)
    assert max(up["angle"]) < 0.5
    assert up["share"][0] / 12000.0 - 0.5 == pytest.approx(S.share_shift(0.8, 14.0, abs(up["tilt"])), abs=3e-4)
    far = S.two_hooks(sp, (0, 0, 26.0), (14.0, 0, 20.0), M.planar_hang)          # 6 m: ropes lean 6–7°, share 55 %
    assert max(far["angle"]) > 5.0 and far["share"][0] > 6500.0


def test_vertical_factor_by_hand():
    """Hand: ±1.2 m at 8 s -> 1.2 · (2π / 8)² = 0.740 m/s² -> 1 + 0.740 / 9.81 = 1.075."""
    _t, z = sine(1.2, 8.0)
    assert S.vertical_factor(z, DT) == pytest.approx(1.0755, abs=2e-3)
