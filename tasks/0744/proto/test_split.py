"""Study 0744 – the prototype's tests: the lead's hand sums, each section's own balance, the stiff-spring two-body
model against the rigid cut, the bolt methods, the release against the spring formula, the 3-D hang with the app's
own solver. ``~/venv/bin/python -m pytest -q tasks/0744/proto`` (about 40 s)."""

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split as S  # noqa: E402

t = S.t


def ropes(x1, x2):
    return [S.rope("crane 1", "A", x1), S.rope("crane 2", "B", x2)]


def frame_at(m, F, x_hook=2.0):
    def run(h):
        hs = [S.rope("crane 1", "A", x_hook, hoist=h), S.foot("foot 6", "B", 6.0), S.foot("foot 10", "B", 10.0)]
        return hs, S.vertical(m, hs)
    lo, hi = -1.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        hs, v = run(mid)
        lo, hi = (mid, hi) if v.forces["crane 1"] < F * S.T else (lo, mid)
    return run(0.5 * (lo + hi))


# ---- the lead's three hand sums ---------------------------------------------------------------------------------

def test_hand_sum_1_hooks_over_each_cog():
    m = S.example()
    hs = ropes(2, 8)
    v = S.vertical(m, hs)
    assert t(v.forces["crane 1"]) == pytest.approx(60, abs=1e-6)
    assert t(v.forces["crane 2"]) == pytest.approx(40, abs=1e-6)
    c = S.cut_vertical(m, hs, v)
    assert c.shear_t < 1e-6 and c.bending_tm < 1e-6


def test_hand_sum_2_hook_one_metre_off():
    m = S.example()
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    assert t(v.forces["crane 1"]) == pytest.approx(51.4286, abs=1e-3)      # 100 x 3.6 / 7
    assert t(v.forces["crane 2"]) == pytest.approx(48.5714, abs=1e-3)
    c = S.cut_vertical(m, hs, v)
    assert c.shear_t == pytest.approx(8.5714, abs=1e-3)                      # 48.57 − 40
    assert c.bending_tm == pytest.approx(25.714, abs=1e-3)                   # 8.57 x 3 m
    # the app's own plumb shares (core/lifting_multi, 0609) agree
    from fresing_render.core import lifting_multi as MM
    sh, _ = MM.plumb_shares(100.0, m.cog, [(1, 0), (8, 0)])
    assert sh == pytest.approx([51.4286, 48.5714], abs=1e-3)
    # the spring formula: crane 1 steps from 51.43 to 60 t – undamped it overshoots by the same step
    f = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002, zeta=0.0)
    assert t(f["peak"]) == pytest.approx(68.571, abs=1e-3)


@pytest.mark.parametrize("F, feet, shear, bend", [(60, (20, 20), 0, 0), (50, (40, 10), 10, 30), (40, (60, 0), 20, 60)])
def test_hand_sum_3_crane_and_frame(F, feet, shear, bend):
    m = S.example()
    hs, v = frame_at(m, F)
    assert t(v.forces["foot 6"]) == pytest.approx(feet[0], abs=1e-3)
    assert t(v.forces["foot 10"]) == pytest.approx(feet[1], abs=1e-3)
    c = S.cut_vertical(m, hs, v)
    assert c.shear_t == pytest.approx(shear, abs=1e-3)
    assert c.bending_tm == pytest.approx(bend, abs=1e-3)


def test_below_40_t_the_frame_tips_and_the_crane_keeps_40():
    m = S.example()
    hs = [S.rope("crane 1", "A", 2.0, hoist=0.0), S.foot("foot 6", "B", 6.0), S.foot("foot 10", "B", 10.0)]
    v = S.vertical(m, hs)
    assert not v.active["foot 10"]
    assert t(v.forces["crane 1"]) == pytest.approx(40, abs=1e-6)    # crane + inner foot: the lever rule


# ---- two ropes against a frame: what hoisting does --------------------------------------------------------------

def test_two_ropes_hoisting_does_not_move_the_shares():
    m = S.example()
    a = S.vertical(m, ropes(1, 8))
    b = S.vertical(m, [S.rope("crane 1", "A", 1, hoist=0.05), S.rope("crane 2", "B", 8)])
    assert a.forces["crane 1"] == pytest.approx(b.forces["crane 1"], rel=1e-9)


def test_frame_the_reading_follows_the_hoist():
    m = S.example()
    hs, v = frame_at(m, 50)
    up = [S.rope("crane 1", "A", 2.0, hoist=hs[0].hoist + 0.001)] + hs[1:]
    d = t(S.vertical(m, up).forces["crane 1"] - v.forces["crane 1"])
    assert 0.3 < d < 0.6                                              # ~0.44 t per mm with a 2 mm/t crane


def test_readings_equal_to_the_weights_do_not_prove_an_empty_flange():
    m = S.example()
    hs = ropes(1, 9.5)
    v = S.vertical(m, hs)
    assert t(v.forces["crane 1"]) == pytest.approx(60, abs=1e-6)
    c = S.cut_vertical(m, hs, v)
    assert c.shear_t < 1e-6 and c.bending_tm == pytest.approx(60, abs=1e-6)


def test_a_section_without_a_hold_hangs_on_the_flange():
    m = S.example()
    hs = [S.rope("crane 1", "A", 1.0), S.rope("crane 2", "A", 4.8)]
    v = S.vertical(m, hs)
    c = S.cut_vertical(m, hs, v)
    assert c.shear_t == pytest.approx(40) and c.bending_tm == pytest.approx(120)
    _, words = S.own_targets(m, hs)
    assert any("no hold of its own" in w for w in words)


# ---- the independent ways -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("x1, x2", [(1, 8), (2, 8), (1.5, 9.5)])
def test_each_section_balances_on_its_own(x1, x2):
    """The cut from B's side and from A's side are equal and opposite (Newton 3) – and each section's own forces
    sum to nothing with it."""
    m = S.example()
    hs = ropes(x1, x2)
    v = S.vertical(m, hs)
    c = S.cut_vertical(m, hs, v)
    fa = np.array([0.0, 0.0, v.forces["crane 1"] - m.A.mass * S.G])
    ma = np.cross(np.array([x1, 0, S.LUG_Z]) - np.array(m.flange.centre), [0, 0, v.forces["crane 1"]]) + \
        np.cross(np.array(m.A.cog) - np.array(m.flange.centre), [0, 0, -m.A.mass * S.G])
    assert np.allclose(fa, c.F, atol=1e-6 * S.T) and np.allclose(ma, c.M, atol=1e-6 * S.T)


@pytest.mark.parametrize("case", ["two ropes", "frame 50"])
def test_two_body_springs_give_the_rigid_answer(case):
    m = S.example()
    if case == "two ropes":
        hs = ropes(1, 8)
        v = S.vertical(m, hs)
    else:
        hs, v = frame_at(m, 50)
    tb = S.two_body(m, hs)
    for h in hs:
        assert tb["holds"][h.name] == pytest.approx(v.forces[h.name], rel=2e-3, abs=1e-3 * S.T)
    c = S.cut_vertical(m, hs, v)
    shear = sum(tb["bolt_shear"].values())
    assert shear == pytest.approx(c.shear_t * S.T, rel=2e-3)
    bf = S.bolt_forces(m.flange, c)
    assert max(tb["bolt_tension"].values()) == pytest.approx(bf.tension.max(), rel=2e-3)


def test_unbolting_hardly_moves_the_load_between_crane_and_frame():
    """Bolts are far stiffer than a crane: even with one bolt left (and 20 x softer), the crane keeps its reading
    within a few %."""
    m = S.example()
    hs, v = frame_at(m, 50)
    one = S.two_body(m, hs, present=[6])                    # a bolt at the top: here the top is in tension
    soft = S.two_body(m, hs, present=[6], bolt_soft=20.0)
    assert t(one["holds"]["crane 1"]) == pytest.approx(50, abs=0.3)
    assert t(soft["holds"]["crane 1"]) == pytest.approx(50, abs=3.0)
    # a lone bolt at the BOTTOM cannot hold this bending: the joint opens at the top, A sags onto the crane
    bottom = S.two_body(m, hs, present=[18])
    assert t(bottom["holds"]["crane 1"]) > 55


# ---- the bolts --------------------------------------------------------------------------------------------------------

def test_bolt_forces_balance_the_flange_force():
    m = S.example()
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    c = S.cut_vertical(m, hs, v)
    for present in (None, [0, 6, 12, 18], [17, 18, 19]):
        bf = S.bolt_forces(m.flange, c, present)
        n = 24 if present is None else len(present)
        if present is None:                                  # round the centre: no twist, equal shares
            assert np.allclose(bf.shear, c.shear_t * S.T / n)
        else:                                                # off the centre: the shear's twist about the bolts too
            assert bf.shear.sum() >= c.shear_t * S.T * (1 - 1e-9)


def test_twist_alone_shares_by_distance():
    fl = S.example().flange
    Tq = 100e3
    c = S.Cut(np.zeros(3), np.array([Tq, 0, 0]), 0.0, np.zeros(2), Tq, np.zeros(2))
    bf = S.bolt_forces(fl, c)
    assert np.allclose(bf.shear, Tq / (24 * fl.bolt_radius))
    assert bf.tension.max() < 1e-6


def test_one_bolt_left_carries_the_bending_over_the_flange():
    """One bolt at the bottom, the faces pressing at the top: its tension x the lever = the bending."""
    m = S.example()
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    c = S.cut_vertical(m, hs, v)
    bf = S.bolt_forces(m.flange, c, [18])                    # bolt 18 = 273.75°, near the bottom
    assert bf.tension[0] * bf.lever == pytest.approx(c.bending_tm * S.T, rel=0.03)


def test_the_best_order_beats_round_the_circle():
    for bolt, over in (("M30", None), ("M20", 1)):
        m = S.example(bolt=bolt)
        hs = ropes(1, 8)
        v = S.vertical(m, hs)
        c = S.cut_vertical(m, hs, v)
        best = S.sequence(m.flange, c, "best")
        rnd = S.sequence(m.flange, c, "round")
        assert best[-1]["use"] < rnd[-1]["use"] / 5
        assert next((s["left"] for s in best if s["use"] > 1), None) == over


# ---- the release ----------------------------------------------------------------------------------------------------

def test_release_lug_over_cog_matches_the_spring_formula():
    m = S.example()
    hs, v = frame_at(m, 50)
    r = S.release(m, hs, v.forces, t_end=1.5, every=25, dt=1e-4)
    f = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002)
    assert t(r["peak1"]["crane 1"]) == pytest.approx(t(f["peak"]), rel=0.01)
    assert r["hit"] < 0.001                                  # B rocks a fraction of a mm on its feet


def test_release_keeps_its_energy_without_damping():
    m = S.example()
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    r = S.release(m, hs, v.forces, zeta=0.0, t_end=2.0, every=100, dt=4e-4)
    E = np.array(r["hist"]["energy"])
    assert (E.max() - E.min()) / (m.mass * S.G) < 1e-6         # less than a micrometre of the whole weight


def test_a_lug_beside_the_cog_swings_past_the_spring_formula():
    m = S.example()
    hs = ropes(1, 8)
    v = S.vertical(m, hs)
    r = S.release(m, hs, v.forces, t_end=2.0, every=100, dt=4e-4)
    f = S.spring_formula(v.forces["crane 1"], 60 * S.T, 0.002)
    assert t(r["peak1"]["crane 1"]) > t(f["peak"]) + 20
    assert abs(r["th_max"]["A"]) > 2 * math.degrees(math.atan(1 / 1.7)) * 0.85   # swings ~twice its rest tilt


# ---- 3-D with the app's own hang ------------------------------------------------------------------------------------

def test_3d_cog_off_the_line_rolls_and_twists_the_flange():
    m = S.example(cog_a=(2.0, 0.25, 1.5))
    lugs = [("A", (2.0, 0.0, S.LUG_Z)), ("B", (8.0, 0.0, S.LUG_Z))]
    h = S.hang_3d(m, lugs)
    phi = math.atan2(0.6 * 0.25, 1.7)
    assert abs(h["roll"]) == pytest.approx(math.degrees(phi), abs=0.01)
    twist = 60 * (0.25 * math.cos(phi) - 1.7 * math.sin(phi))
    assert t(abs(h["cut"].torsion)) == pytest.approx(twist, rel=1e-3)
    assert h["cut"].shear_t < 1e-3
    a = S.hang_3d(m, lugs, alone=True)
    assert abs(a["A"]["roll"]) == pytest.approx(math.degrees(math.atan(0.25 / 1.7)), abs=0.01)
    assert abs(a["B"]["roll"]) < 0.01


def test_no_word_safe_in_the_prototype_sentences():
    m = S.example()
    hs = [S.rope("crane 1", "A", 1.0), S.rope("crane 2", "A", 4.8)]
    _, words = S.own_targets(m, hs)
    v = S.vertical(m, [S.rope("crane 1", "A", 1.0)])
    for w in words + v.words:
        assert "safe" not in w.lower()
