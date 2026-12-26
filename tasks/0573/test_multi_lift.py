"""Task 0573: the share maths against hand calculations, and the master slider on 0572's core.

Hand cases (written out so a reader can redo them on paper):

* Two plumb hooks, a 23 m beam, CoG 10 m from hook 1: hook 2 carries W·10/23, hook 1 W·13/23 (lever rule).
* Three plumb hooks at (0, 0), (6, 0), (0, 4) m, CoG at (2, 1): ΣF = W, Σx·F = 2W, Σy·F = W
  -> F3 = W/4, F2 = W/3, F1 = W − W/4 − W/3 = 5W/12.
* Upending (the prototype's Column C-24): W = 20 t, a = 10.5 m (main lug above the CoG along the axis), b = 12 m
  (tail lug below it), e = 0.9 m (tail lug off the axis, up side), c = 0.3 m (CoG off the axis, up side).
  θ = 0°: x_A = 10.5, x_G = 0, x_B = −12 -> tail = 20 · 10.5 / 22.5 = 9.3333 t.
  θ = 60°: x_A = 10.5 · 0.5 = 5.25, x_G = −0.3 · 0.8660 = −0.2598, x_B = −12 · 0.5 − 0.9 · 0.8660 = −6.7794
           -> tail = 20 · (5.25 + 0.2598) / (5.25 + 6.7794) = 9.1606 t.
  Hand-over (tail share 0): a cos θ = −c sin θ -> θ = 90° + atan(0.3 / 10.5) = 91.6366°.
* Two ropes of length L = 5 m from hooks 3 m either side of a point load: cos α = 4/5, each rope pulls
  W / (2 cos α) = 0.625 W.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import multi_lift as M          # noqa: E402
from fresing_render.core import lifting_hang as LH   # noqa: E402

W = 20000.0
C1, C2 = "Crane 1", "Crane 2"


# ---- plumb statics -------------------------------------------------------------------------------------------------

def test_two_hooks_lever_rule():
    sh, words = M.plumb_shares(W, (10.0, 0.0), [(0.0, 0.0), (23.0, 0.0)])
    assert sh == pytest.approx([W * 13 / 23, W * 10 / 23]) and words == ""


def test_two_hooks_cog_beside_the_line_turns_the_load():
    sh, words = M.plumb_shares(W, (10.0, 0.5), [(0.0, 0.0), (23.0, 0.0)])
    assert sh == pytest.approx([W * 13 / 23, W * 10 / 23])
    assert "turns about the line" in words and "0.50 m" in words


def test_two_hooks_cog_outside_tips():
    sh, words = M.plumb_shares(W, (25.0, 0.0), [(0.0, 0.0), (23.0, 0.0)])
    assert sh[0] < 0 and "push" in words


def test_three_hooks_determinate():
    sh, words = M.plumb_shares(W, (2.0, 1.0), [(0.0, 0.0), (6.0, 0.0), (0.0, 4.0)])
    assert sh == pytest.approx([5 * W / 12, W / 3, W / 4]) and words == ""


def test_three_hooks_on_a_line_and_four_hooks_refused():
    assert M.plumb_shares(W, (1, 0), [(0, 0), (1, 0), (2, 0)])[0] is None
    sh, words = M.plumb_shares(W, (1, 1), [(0, 0), (2, 0), (2, 2), (0, 2)])
    assert sh is None and "stiff" in words and "competent person" in words


def test_matches_the_apps_hang_solver_with_two_fixed_tops():
    """lifting_hang (task 0232/0479) with the two hooks as fixed tops = the lever rule (here 40 t, as first tried)."""
    A, B, G = np.array([23.0, 0, 1.5]), np.array([0.0, 0, 2.3]), np.array([10.0, 0, 1.5])
    legs = [LH.Leg("1", LH.fixed(A + [0, 0, 6]), (0, A), 6.0), LH.Leg("2", LH.fixed(B + [0, 0, 6]), (0, B), 6.0)]
    h = LH.solve([LH.Body(40000.0, tuple(G))], legs, hook=A + [0, 0, 6])
    assert h.leg("1").force / M.G == pytest.approx(40000 * 10 / 23, rel=1e-4)
    assert h.leg("2").force / M.G == pytest.approx(40000 * 13 / 23, rel=1e-4)


# ---- upending ------------------------------------------------------------------------------------------------------

def test_upend_hand_numbers():
    m0, t0 = M.upend_shares(W, 10.5, 12.0, 0.9, 0.3, 0.0)
    assert t0 == pytest.approx(9333.333, abs=1e-2) and m0 + t0 == pytest.approx(W)
    _m, t60 = M.upend_shares(W, 10.5, 12.0, 0.9, 0.3, 60.0)
    assert t60 == pytest.approx(9160.55, abs=0.05)
    th = M.handover_angle(10.5, 0.3)
    assert th == pytest.approx(91.6366, abs=1e-4)
    assert M.upend_shares(W, 10.5, 12.0, 0.9, 0.3, th)[1] == pytest.approx(0.0, abs=1e-6)
    assert M.upend_shares(W, 10.5, 12.0, 0.9, 0.0, 90.0)[1] == pytest.approx(0.0, abs=1e-9)   # CoG on the axis


def test_tail_share_falls_monotonically_for_these_lugs():
    ts = [M.upend_shares(W, 10.5, 12.0, 0.9, 0.3, th)[1] for th in np.linspace(0, 91.6, 200)]
    assert all(b <= a + 1e-9 for a, b in zip(ts, ts[1:]))


def test_planar_hang_on_plumb_hooks_is_the_hand_form():
    col = M.Column(mass=W)
    two = lambda p: np.array([p[0], p[2]])     # noqa: E731
    for th in (0.0, 30.0, 60.0, 80.0):
        Rt = M.pose(th, (0.0, 2.0))
        ha = M.world(Rt, (col.trunnions[0][0], 0, 0)) + [0, 0, col.main_drop]
        hb = M.world(Rt, col.tail_lug) + [0, 0, col.tail_leg]
        got = M.planar_hang(W, two(col.cog), two(col.trunnions[0]), col.main_drop, two(ha), two(col.tail_lug),
                            col.tail_leg, two(hb), th + 3.0)
        _m, t = M.upend_shares(W, col.a, col.b, col.tail_lug[2], col.cog[2], th)
        assert got[0] == pytest.approx(th, abs=0.02)
        assert got[3] == pytest.approx(t, rel=2e-3)
        assert got[4] == pytest.approx(0.0, abs=0.05) and got[5] == pytest.approx(0.0, abs=0.05)


def test_planar_hang_inclined_ropes():
    got = M.planar_hang(W, (0.0, 0.0), (0.0, 0.0), 5.0, (-3.0, 4.0), (0.0, 0.0), 5.0, (3.0, 4.0), 0.0)
    assert got[1] == pytest.approx([0.0, 0.0], abs=1e-6)
    assert got[2] == pytest.approx(0.625 * W, rel=1e-6) and got[3] == pytest.approx(0.625 * W, rel=1e-6)
    assert got[4] == pytest.approx(math.degrees(math.acos(0.8)), abs=1e-6)


def test_planar_hang_slack_rope():
    """The tail hook only 3 m above its lug on a 4 m rope, the main lug right over the CoG: the tail rope cannot be
    tight below the main hook's line – the main hook carries all of it."""
    got = M.planar_hang(W, (0.0, 0.0), (0.0, 0.0), 4.0, (0.0, 4.0), (-5.0, 0.0), 4.0, (-5.0, 3.0), 0.0)
    assert got[3] == pytest.approx(0.0, abs=1e-6 * W) and got[2] == pytest.approx(W, rel=1e-6)


# ---- the scenario: master slider, events, checks --------------------------------------------------------------------

@pytest.fixture(scope="module")
def lift():
    L = M.Lift()
    L.build()
    return L


def test_two_cranes_never_share_a_joint(lift):
    got = M.LC.values(lift.seq, 50.0, lift.look)
    machines = {k[0] for k in got}
    assert machines == {C1, C2}
    both = {j for (m, j) in got if m == C1} & {j for (m, j) in got if m == C2}
    assert "Luff" in both                       # the same joint name on both cranes, kept apart by the key
    assert not M.LC.overlaps(lift.seq, lift.look) and not M.LC.jumps(lift.seq, lift.look)


def test_hooks_follow_the_plan_at_the_keys(lift):
    for p in (0.0, 10.0, 10.0 + 75.0 * 5 / 16, 47.5, 85.0, 90.0):
        v = lift.joint_values(p)
        _th, _b, mh, th_ = lift.planned(p)
        assert np.linalg.norm(lift.main.hook(v[C1]) - mh) < 2e-3
        assert np.linalg.norm(lift.tail.hook(v[C2]) - th_) < 2e-3


def test_played_shares_add_up_and_match_the_3d_solver(lift):
    for p in (12.0, 33.3, 61.0, 79.0, 86.0, 95.0):
        m = lift.moment(p)
        assert sum(m["share"].values()) == pytest.approx(W, rel=2e-3)
        for k in (C1, C2):
            assert m["planar"]["share"][k] == pytest.approx(m["share"][k], abs=0.01 * W)


def test_handover_found_and_crossed_both_ways(lift):
    ms = lift.play(np.linspace(80.0, 90.0, 41))
    ev = M.find_events(lift, ms)
    hand = next(e for e in ev if e.name.startswith("Handed over"))
    assert 83.0 < hand.at < 86.0
    assert [e.name for e in M.LC.crossed(ev, 0.0, 100.0)][:2] == ["Off the saddles", hand.name]
    # backwards from 100 %: an event exactly at the start of a drag is not "passed" (0572's crossed)
    assert [e.name for e in M.LC.crossed(ev, 100.0, 50.0)] == [hand.name]
    assert [e.name for e in M.LC.crossed(ev, 100.1, 50.0)] == ["Set down", hand.name]
    assert M.LC.state_at(ev, 50.0) == {"Off the saddles": True}


def test_each_crane_is_checked_with_its_own_share(lift):
    m = lift.moment(40.0)
    for k, cr in ((C1, lift.main), (C2, lift.tail)):
        c1 = next(r for r in m["rows"][k] if r.id == "C1")
        assert c1.use == pytest.approx(cr.readout(m["values"][k], m["share"][k]).use, rel=1e-9)
    after = lift.moment(95.0)
    t = next(r for r in after["rows"][C2] if r.id == "C1")
    assert after["share"][C2] == pytest.approx(0.0, abs=1.0) and t.use < 0.1   # only its hook block


def test_tail_rope_must_go_lower_than_the_set_down():
    """The trap the prototype found: a tailing hook lowered less than crane 1 then sets down catches the load again."""
    L = M.Lift(tail_drop=0.6)
    L.build()
    m = L.moment(100.0)
    assert m["planar"]["share"][C2] > 0.3 * W


def test_fewer_keys_more_off_plumb():
    worst = []
    for n in (4, 16):
        L = M.Lift(keys=n)
        L.build()
        worst.append(max(max(L.moment(p)["planar"]["angle"].values()) for p in np.linspace(12, 82, 36)))
    assert worst[0] > 3 * worst[1]
