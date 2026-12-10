"""Task 0609 – the independent tests of the multi-crane lift core (core/lifting_multi.py and the small additions to
core/lifting_hang.py and core/lead_motions.py), written from the brief and from statics worked out by hand by a
tester who did not write the code.

Own loads (all invented): a 12 m beam on two trestles between two AT-100s, a 16 m vessel upended by a CC-300 with an
AT-100 tailing, a module on three hooks, a skid under a spreader beam, a compact gearbox on two hooks 1.5 m apart.

Eight of these tests failed on the core as it was first handed over (marked ``xfail(strict=True)`` by the tester);
the comment above each says what was done, what statics or the brief expect and what came out. The core was fixed
before the merge, so they are plain tests now."""

import json
import math
import os

import numpy as np
import pytest

from fresing_render.core import lead_motions as LM
from fresing_render.core import lifting as L
from fresing_render.core import lifting_hang as LH
from fresing_render.core import lifting_multi as MM

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data", "lifting")
G = 9.80665


# =====================================================================================================================
# helpers
# =====================================================================================================================

def crane(key, item="AT-100", place=(0.0, 0.0), limit=None, by="", heading=0.0):
    return MM.Crane.from_item(key, os.path.join(LIB, item), place=place, heading=heading, limit=limit, limit_by=by)


def beam(cog=(1.0, 0.0, 1.0), mass=8000.0, start=True, end=False, limit=0.75, by="P. Tester", give=None,
         items=("AT-100", "AT-100"), **kw):
    """A 12 m beam along x: lugs at x = -5 and +5 (z 1.4), one 5 m leg each; West and East stand 10 m to the south.
    Trestles under x = -4 and +4. CoG 1 m east of the middle: the lever rule gives West 40 %, East 60 %."""
    sup = []
    if start:
        sup += [MM.Support((-4.0, 0.0, 0.6), "trestle 1"), MM.Support((4.0, 0.0, 0.6), "trestle 2")]
    if end:
        sup += [MM.Support((-4.0, 0.0, 0.6), "stool 1", at="end"), MM.Support((4.0, 0.0, 0.6), "stool 2", at="end")]
    load = MM.Load("Beam B-12", mass, cog, supports=sup, stands_on="trestles")
    if give is not None:
        load.give = give
    cranes = [crane("West", items[0], (-5.0, -10.0), limit, by), crane("East", items[1], (5.0, -10.0), limit, by)]
    holds = [MM.Hold("West", (-5.0, 0.0, 1.4), 5.0, "lug W"), MM.Hold("East", (5.0, 0.0, 1.4), 5.0, "lug E")]
    return MM.Lift("Tandem beam", load, cranes, holds, **kw)


def up_over_down(dy=3.0, up=1.5, down=0.0):
    return [MM.Pose("Lift", MM.shift(0, 0, up), span=20), MM.Pose("Travel", MM.shift(0, dy, up), span=60),
            MM.Pose("Set down", MM.shift(0, dy, down), span=20)]


def hold_hooks(lift, targets):
    """Put every crane's hook on a point by hand (no proposal, no plan) and leave it there."""
    sv = {c.key: c.hook_to(targets[c.key], c.start) for c in lift.cranes}
    lift.set_motions({c.key: {} for c in lift.cranes}, LM.Sequence(lift.name, [], [], 60.0), sv)
    return sv


def at(M, p):
    M = np.asarray(M, float)
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


def statics(lift, m):
    """The tester's own statics on a played moment of a one-body lift: from the hooks and the load's pose the rope
    directions, then the tensions that balance the weight (three forces, three moments about the CoG – more equations
    than tensions, so a pose that is not the hang leaves a rest). Returns ({crane: kg up}, {crane: degrees off plumb},
    the rest as a share of the weight, the most a taut rope differs from its length in m)."""
    W = lift.load.mass
    M = m.poses[0]
    g = at(M, lift.load.cog)
    cols, who, stretch = [], [], 0.0
    for h in lift.holds:
        q = at(M, h.point)
        d = np.asarray(m.hooks[h.crane], float) - q
        Ld = float(np.linalg.norm(d))
        if Ld < h.length - 2e-3:                       # slack: it carries nothing
            continue
        stretch = max(stretch, abs(Ld - h.length))
        u = d / Ld
        cols.append(np.concatenate([u, np.cross(q - g, u)]))
        who.append((h.crane, u))
    A = np.array(cols).T
    rhs = np.array([0.0, 0.0, W, 0.0, 0.0, 0.0])
    T = np.linalg.lstsq(A, rhs, rcond=None)[0]
    rest = float(np.linalg.norm(A @ T - rhs)) / W
    pull = {c.key: np.zeros(3) for c in lift.cranes}
    for (k, u), t in zip(who, T):
        pull[k] += t * u
    share = {k: float(v[2]) for k, v in pull.items()}
    angle = {k: (math.degrees(math.atan2(math.hypot(v[0], v[1]), v[2])) if v[2] > 1e-9 else 0.0)
             for k, v in pull.items()}
    return share, angle, rest, stretch


def sentences_of(lift, moments=(), checked=None, proposal=None):
    out = list(lift.sheet_words())
    for e in lift.events:
        out += [e.name, str(e.data.get("text", ""))]
    for s in lift.stops():
        out.append(s.name)
    for m in moments:
        for rows in m.rows.values():
            for r in rows:
                out += [r.words, r.title, r.value or "", r.limit or ""]
        out += list(m.notes) + list(m.problems)
    if checked is not None:
        for rows in checked.rows.values():
            for r in rows:
                out += [r.words, r.title, r.value or "", r.limit or ""]
        out += list(checked.notes) + list(checked.problems) + [b.words for b in checked.bands]
    if proposal is not None:
        out += list(proposal.notes) + list(proposal.problems)
    return [s for s in out if s]


def forbidden(sentences):
    return [(w, s) for s in sentences for w in L.FORBIDDEN_WORDS if w.lower() in L.without_signoff(s).lower()]


# ---- fixtures: each lift is proposed and checked once ---------------------------------------------------------------

@pytest.fixture(scope="module")
def tandem():
    lift = beam(end=True, plumb_limit=2.0, plumb_by="P. Tester", apart_m=3.0, apart_by="P. Tester")
    pr = MM.propose(lift, up_over_down())
    ck = lift.check()
    sweep = [lift.moment(100.0 * i / 400) for i in range(401)]
    return lift, pr, ck, sweep


def vessel(**kw):
    """A 16 m vessel lying along x on two saddles, its axis 1.5 m up. CoG 7 m from its base, on the axis. Main
    (CC-300) on two trunnions 15 m from the base (on the axis, 1 m either side), Tail (AT-100) on a lug 0.3 m from the
    base and 1.0 m off the axis on the side that faces up. Hand form: a = 8 m (trunnions above the CoG), b = 6.7 m
    (tail lug below it), e = 1.0 m, c = 0 -> tail = W a / (a + b + e tan(tilt)); hand-over at 90 degrees."""
    load = MM.Load("Vessel V-16", 12000.0, (7.0, 0.0, 1.5), stands_on="saddles", supports=[
        MM.Support((3.0, 0.0, 0.3), "saddle A"), MM.Support((12.0, 0.0, 0.3), "saddle B"),
        MM.Support((0.0, 0.0, 0.3), "skirt 1", at="end"), MM.Support((0.0, 0.0, 2.7), "skirt 2", at="end")])
    cranes = [crane("Main", "CC-300", (16.0, -13.0), 0.8, "T. Indep"), crane("Tail", "AT-100", (2.0, -10.0), 0.8,
                                                                            "T. Indep")]
    holds = [MM.Hold("Main", (15.0, 1.0, 1.5), 5.0, "trunnion L"), MM.Hold("Main", (15.0, -1.0, 1.5), 5.0,
                                                                         "trunnion R"),
             MM.Hold("Tail", (0.3, 0.0, 2.5), 3.5, "tail lug")]
    return MM.Lift("Upend V-16", load, cranes, holds, **kw)


def upend(lift):
    return MM.upend_poses(lift, "Main", "Tail", move=-8.0, lift_off=0.5, set_down=1.0, foot=(0.0, 0.0, 1.5))


@pytest.fixture(scope="module")
def upended():
    lift = vessel()
    poses = upend(lift)
    pr = MM.propose(lift, poses)
    ck = lift.check()
    sweep = [lift.moment(100.0 * i / 400) for i in range(401)]
    return lift, pr, ck, sweep, poses


@pytest.fixture(scope="module")
def trapped():
    """The same upending with the tail hook lowered only 0.4 m before the load comes down 1.0 m."""
    lift = vessel()
    pr = MM.propose(lift, upend(lift), lower={"Tail": 0.4})
    return lift, pr


THREE_PTS = ((-3.0, -2.0, 2.0), (3.0, -2.0, 2.0), (0.0, 2.0, 2.0))


def module(cog=(0.4, 0.2, 1.0), pts=THREE_PTS, pads=True, mass=9000.0):
    """A 6 x 4 m module on four pads, three lugs on its roof, one crane on each. By hand (three equations):
    f1 + f2 + f3 = W; 3 (f2 - f1) = 0.4 W; 2 (f3 - f1 - f2) = 0.2 W  ->  1425 / 2625 / 4950 kg of 9000."""
    sup = [MM.Support((x, y, 0.0), f"pad {i + 1}") for i, (x, y) in enumerate(((-3, -2), (3, -2), (3, 2), (-3, 2)))]
    load = MM.Load("Module M", mass, cog, supports=sup if pads else [], stands_on="pads")
    cranes = [crane("A", "AT-100", (-12.0, -8.0), 0.6, "R. Ead"), crane("B", "AT-100", (12.0, -8.0), 0.6, "R. Ead"),
              crane("C", "AT-100", (0.0, 13.0), 0.6, "R. Ead")]
    holds = [MM.Hold(k, p, 4.0, f"lug {k}") for k, p in zip("ABC", pts)]
    return MM.Lift("Three hooks", load, cranes, holds)


@pytest.fixture(scope="module")
def three():
    lift = module()
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.0), 30), MM.Pose("Slide", MM.shift(1.5, 0, 1.0), 40),
                           MM.Pose("Down", MM.shift(1.5, 0, 0.5), 30)])
    return lift, pr


@pytest.fixture(scope="module")
def spreader():
    """A 6 t skid (CoG 1 m east of its middle) under a 1 t spreader beam on two plumb links at x = -3 / +3; the cranes
    hold the beam's ends at x = -5 / +5. By hand: links 2000 / 4000 kg; beam: East = (2000·2 + 1000·5 + 4000·8) / 10 =
    4100 kg, West = 2900 kg."""
    load = MM.Load("Skid", 6000.0, (1.0, 0.0, 2.0), stands_on="sleepers", supports=[
        MM.Support((x, y, 1.0), f"sleeper {i + 1}") for i, (x, y) in enumerate(((-3, -1), (3, -1), (3, 1), (-3, 1)))])
    cranes = [crane("West", "AT-100", (-5.0, -10.0), 0.75, "Q. Uiet"), crane("East", "AT-100", (5.0, -10.0), 0.75,
                                                                            "Q. Uiet")]
    holds = [MM.Hold("West", (-5.0, 0.0, 8.0), 4.0, "beam end W", body=1),
             MM.Hold("East", (5.0, 0.0, 8.0), 4.0, "beam end E", body=1)]
    links = [MM.Link((1, (-3.0, 0.0, 7.8)), (0, (-3.0, 0.0, 3.0)), 4.8, "link W"),
             MM.Link((1, (3.0, 0.0, 7.8)), (0, (3.0, 0.0, 3.0)), 4.8, "link E")]
    lift = MM.Lift("Under a spreader", load, cranes, holds, spreaders=[LH.Body(1000.0, (0.0, 0.0, 8.0), "spreader")],
                   links=links)
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.0), 30), MM.Pose("Over", MM.shift(0, 2.0, 1.0), 70)])
    return lift, pr


def compact(mass=8000.0, apart=None, east_heading=180.0):
    """A gearbox on two hooks only 1.5 m apart, the cranes face to face 24 m apart; CoG 0.15 m east of the middle."""
    load = MM.Load("Gearbox G", mass, (0.15, 0.0, 0.8))
    cranes = [crane("West", "AT-100", (-12.0, 0.0), 0.75, "N. Ame"),
              crane("East", "AT-100", (12.0, 0.0), 0.75, "N. Ame", heading=east_heading)]
    holds = [MM.Hold("West", (-0.75, 0.0, 1.6), 4.0, "eye W"), MM.Hold("East", (0.75, 0.0, 1.6), 4.0, "eye E")]
    return MM.Lift("Compact", load, cranes, holds, apart_m=apart, apart_by="N. Ame")


# =====================================================================================================================
# 1 · plumb shares: 1, 2, 3 hooks, 4 and more refused
# =====================================================================================================================

def test_one_hook_carries_everything_with_or_without_z():
    for pts, cog in (([(2.0, 3.0)], (2.0, 3.0)), ([(2.0, 3.0, 9.0)], (2.0, 3.0, 1.0)), (np.array([[2.0, 3.0, 9.0]]),
                                                                                        np.array([2.0, 3.0]))):
        f, words = MM.plumb_shares(7.5, cog, pts)
        assert f == [7.5] and words == ""
    f, words = MM.plumb_shares(7.5, (2.0, 4.5), [(2.0, 3.0, 9.0)])
    assert f == [7.5] and "1.50 m" in words and "CoG" in words


def test_no_hook_is_said_in_words():
    f, words = MM.plumb_shares(7.5, (0, 0), [])
    assert f is None and words


def test_two_hooks_lever_rule_any_direction_and_height():
    # hooks 13 m apart along (5, 12) / 13, the CoG 4 m from the first: 9/13 and 4/13
    p0, d = np.array([3.0, -7.0]), np.array([5.0, 12.0]) / 13.0
    cog = p0 + 4.0 * d
    f, words = MM.plumb_shares(26.0, cog, [p0, p0 + 13.0 * d])
    assert f == pytest.approx([18.0, 8.0]) and words == ""
    # the hooks' and the CoG's heights do not count
    f2, words2 = MM.plumb_shares(26.0, (*cog, -4.0), [(*p0, 30.0), (*(p0 + 13.0 * d), 11.0)])
    assert f2 == pytest.approx([18.0, 8.0]) and words2 == ""
    # moments about the first hook balance
    assert f[1] * 13.0 == pytest.approx(26.0 * 4.0)


def test_two_hooks_cog_beside_the_line_and_outside_the_points():
    f, words = MM.plumb_shares(10.0, (2.0, 0.7), [(0.0, 0.0), (8.0, 0.0)])
    assert f == pytest.approx([7.5, 2.5]) and "0.70 m beside" in words
    f, words = MM.plumb_shares(10.0, (-2.0, 0.0), [(0.0, 0.0), (8.0, 0.0)])
    assert f == pytest.approx([12.5, -2.5]) and sum(f) == pytest.approx(10.0)
    assert "tips" in words and "push" in words


def test_two_hooks_over_one_point_give_words_not_numbers():
    f, words = MM.plumb_shares(10.0, (1.0, 0.0), [(4.0, 4.0, 3.0), (4.0, 4.0, 9.0)])
    assert f is None and "cannot be worked out" in words


def test_three_hooks_by_hand():
    f, words = MM.plumb_shares(9000.0, (0.4, 0.2), [p[:2] for p in THREE_PTS])
    assert f == pytest.approx([1425.0, 2625.0, 4950.0]) and words == ""
    # the same lift somewhere else on the site, heights given: nothing changes
    far = np.array([1250.0, -2400.0, 0.0])
    f2, words2 = MM.plumb_shares(9000.0, np.array([0.4, 0.2, 1.0]) + far, [np.array(p) + far for p in THREE_PTS])
    assert f2 == pytest.approx([1425.0, 2625.0, 4950.0], abs=1e-3) and words2 == ""
    # the order of the hooks only reorders the answer
    f3, _w = MM.plumb_shares(9000.0, (0.4, 0.2), [THREE_PTS[2][:2], THREE_PTS[0][:2], THREE_PTS[1][:2]])
    assert f3 == pytest.approx([4950.0, 1425.0, 2625.0])


def test_three_hooks_cog_outside_the_triangle():
    pts = [(0.0, 0.0), (4.0, 0.0), (0.0, 4.0)]
    f, words = MM.plumb_shares(100.0, (3.0, 3.0), pts)       # beyond the edge x + y = 4
    assert sum(f) == pytest.approx(100.0)
    assert f == pytest.approx([-50.0, 75.0, 75.0])
    assert "outside the three lift points" in words and "tips" in words


@pytest.mark.parametrize("pts", [
    [(-5.0, 0.0), (0.0, 0.0), (5.0, 0.0)],
    [(1000.0, 1000.0), (1003.0, 1004.0), (1006.0, 1008.0)],            # on a line far from the origin
    [(2.0, 1.0, 5.0), (2.0, 1.0, 9.0), (6.0, 3.0, 7.0)],               # two of the three over one point
])
def test_three_hooks_on_one_line_give_words_not_numbers(pts):
    f, words = MM.plumb_shares(30.0, (1.0, 0.5), pts)
    assert f is None
    assert "Three hooks on one line" in words and "statics cannot say" in words


@pytest.mark.parametrize("n", [4, 5, 9])
def test_four_and_more_hooks_get_the_sentence_and_no_share(n):
    pts = [(math.cos(i), math.sin(i), 5.0) for i in range(n)]
    f, words = MM.plumb_shares(40.0, (0.0, 0.0, 1.0), pts)
    assert f is None
    assert words == (f"With {n} hooks the shares depend on how stiff the ropes and the load are – statics cannot say. "
                     "Use a spreader or equaliser, or ask the engineer.")
    assert MM.refused_words(n) == words


def test_the_upending_hand_form_against_the_lever_rule():
    # lying: plain lever rule between the lugs; standing with the CoG on the axis: all on the main hook
    main, tail = MM.upend_shares(12.0, 8.0, 6.7, 1.0, 0.0, 0.0)
    assert (main, tail) == pytest.approx((12.0 * 6.7 / 14.7, 12.0 * 8.0 / 14.7))
    main, tail = MM.upend_shares(12.0, 8.0, 6.7, 1.0, 0.0, 90.0)
    assert (main, tail) == pytest.approx((12.0, 0.0), abs=1e-9)
    # at 45 degrees, by hand: places along the ground x_A = 8 cos, x_G = 0, x_B = -(6.7 + 1.0) cos
    main, tail = MM.upend_shares(12.0, 8.0, 6.7, 1.0, 0.0, 45.0)
    assert tail == pytest.approx(12.0 * 8.0 / 15.7) and main + tail == pytest.approx(12.0)
    # a CoG 0.3 m off the axis towards the tail lug's side: the tail carries until the main hook is over the CoG
    th = MM.handover_angle(8.0, 0.3)
    assert th == pytest.approx(90.0 + math.degrees(math.atan(0.3 / 8.0)))
    assert MM.upend_shares(12.0, 8.0, 6.7, 1.0, 0.3, th)[1] == pytest.approx(0.0, abs=1e-9)


# =====================================================================================================================
# 2 · the planar hang against hand statics
# =====================================================================================================================

def test_planar_point_load_on_two_ropes_three_force_statics():
    # both ropes on one point: it hangs at (0, 6); rope a leans atan(3/4), rope b 45 degrees.
    # sideways: Ta 0.6 = Tb sin 45; up: Ta 0.8 + Tb cos 45 = W  ->  Ta = W / 1.4, Tb = 0.6 Ta sqrt 2
    W = 700.0
    pl = MM.planar_hang(W, (0, 0), (0, 0), 5.0, (-3.0, 10.0), (0, 0), math.sqrt(32.0), (4.0, 10.0), 0.0)
    assert pl.t == pytest.approx((0.0, 6.0), abs=1e-6)
    assert pl.ta == pytest.approx(500.0, rel=1e-6) and pl.tb == pytest.approx(300.0 * math.sqrt(2.0), rel=1e-6)
    assert pl.angle_a == pytest.approx(math.degrees(math.atan(0.75)), abs=1e-5) and pl.angle_b == pytest.approx(45.0,
                                                                                                             abs=1e-5)
    assert pl.share_a == pytest.approx(400.0, rel=1e-6) and pl.share_b == pytest.approx(300.0, rel=1e-6)
    assert pl.taut_a and pl.taut_b and pl.resting == 0.0


def test_planar_bar_between_hooks_that_stand_wider_than_its_lugs():
    # lugs 4 m apart, hooks 6 m apart, ropes 5 m: each leans asin(1/5); T = W / (2 cos); the bar sqrt(24) under them
    W = 10.0
    pl = MM.planar_hang(W, (0, 0), (-2.0, 0.0), 5.0, (-3.0, 10.0), (2.0, 0.0), 5.0, (3.0, 10.0), 3.0)
    a = math.degrees(math.asin(0.2))
    assert pl.theta == pytest.approx(0.0, abs=1e-5)
    assert pl.t == pytest.approx((0.0, 10.0 - math.sqrt(24.0)), abs=1e-6)
    assert (pl.angle_a, pl.angle_b) == pytest.approx((a, a), abs=1e-4)
    assert (pl.ta, pl.tb) == pytest.approx((W / (2 * math.sqrt(24.0) / 5.0),) * 2, rel=1e-5)
    assert (pl.share_a, pl.share_b) == pytest.approx((5.0, 5.0), rel=1e-5)


@pytest.mark.parametrize("hooks, ropes", [
    (((-4.6, 9.0), (4.0, 9.5)), (5.0, 5.0)),          # hooks displaced and at different heights
    (((-3.2, 8.0), (4.9, 12.0)), (4.0, 7.5)),         # unequal ropes
    (((-4.0, 9.0), (4.0, 9.0)), (5.0, 5.0)),          # plumb
])
def test_planar_hang_balances_forces_and_moments(hooks, ropes):
    """The tester's own balance on the answer: the ropes are as long as they are, and their pulls (from the returned
    tensions along the ropes) carry the weight with no moment about the CoG."""
    W = 1000.0
    cog, pa, pb = (0.6, -0.5), (-4.0, 0.0), (4.0, 0.0)
    pl = MM.planar_hang(W, cog, pa, ropes[0], hooks[0], pb, ropes[1], hooks[1], 0.0)
    r = math.radians(pl.theta)
    c, s = math.cos(r), math.sin(r)
    put = lambda q: np.array([c * q[0] - s * q[1] + pl.t[0], s * q[0] + c * q[1] + pl.t[1]])   # noqa: E731
    A, B, Gw = put(pa), put(pb), put(cog)
    da, db = np.array(hooks[0]) - A, np.array(hooks[1]) - B
    assert np.linalg.norm(da) == pytest.approx(ropes[0], abs=1e-5) and np.linalg.norm(db) == pytest.approx(ropes[1],
                                                                                                           abs=1e-5)
    ua, ub = da / np.linalg.norm(da), db / np.linalg.norm(db)
    F = pl.ta * ua + pl.tb * ub
    assert F[0] == pytest.approx(0.0, abs=2e-3 * W) and F[1] == pytest.approx(W, rel=2e-3)
    mom = pl.ta * ((A - Gw)[0] * ua[1] - (A - Gw)[1] * ua[0]) + pl.tb * ((B - Gw)[0] * ub[1] - (B - Gw)[1] * ub[0])
    assert mom == pytest.approx(0.0, abs=2e-3 * W)
    assert pl.angle_a == pytest.approx(math.degrees(math.atan2(abs(ua[0]), ua[1])), abs=1e-6)
    assert pl.share_a + pl.share_b == pytest.approx(W, rel=2e-3)
    # the lowest place: the CoG is lower than at a tilt a little to either side
    for dth in (-0.5, 0.5):
        other = MM.planar_hang(W, cog, pa, ropes[0], hooks[0], pb, ropes[1], hooks[1], pl.theta + dth, span=1e-6, n=3)
        r2 = math.radians(other.theta)
        z2 = math.sin(r2) * cog[0] + math.cos(r2) * cog[1] + other.t[1]
        assert z2 > Gw[1] - 1e-9


def test_planar_unequal_ropes_from_hooks_at_two_heights_plumb_is_the_lever_rule():
    # ropes 3 m and 8 m straight over the lugs: the bar is level, the shares are the lever rule (CoG 1.5 m from a)
    pl = MM.planar_hang(80.0, (1.5, -0.4), (0.0, 0.0), 3.0, (0.0, 3.0), (6.0, 0.0), 8.0, (6.0, 8.0), 0.0)
    assert pl.theta == pytest.approx(0.0, abs=1e-4)
    assert (pl.share_a, pl.share_b) == pytest.approx((60.0, 20.0), rel=1e-4)
    assert (pl.angle_a, pl.angle_b) == pytest.approx((0.0, 0.0), abs=1e-3)


def test_planar_rope_that_is_too_long_goes_slack():
    # rope b is 12 m long: the bar hangs from rope a alone, straight down, its CoG under hook a
    W = 50.0
    pl = MM.planar_hang(W, (0.0, 0.0), (-2.0, 0.0), 5.0, (-2.0, 10.0), (2.0, 0.0), 12.0, (2.0, 10.0), -80.0)
    assert pl.taut_a and not pl.taut_b
    assert pl.tb == 0.0 and pl.share_b == 0.0
    assert pl.ta == pytest.approx(W, rel=1e-6) and pl.angle_a == pytest.approx(0.0, abs=1e-3)
    assert pl.theta == pytest.approx(-90.0, abs=1e-3)
    r = math.radians(pl.theta)                              # the CoG: 2 m under lug a, 7 m under the hook
    assert (pl.t[0], pl.t[1]) == pytest.approx((-2.0, 3.0), abs=1e-4)
    assert math.sin(r) * -2.0 + pl.t[1] == pytest.approx(5.0, abs=1e-4)


def test_planar_supports_only_push_and_share_with_the_ropes():
    W = 100.0
    lugs = ((-2.0, 1.0), (2.0, 1.0))
    sup = [((-2.0, 0.0), 0.0, 10.0), ((2.0, 0.0), 0.0, 10.0)]            # alone the load sinks 1 / 20 = 0.05 m
    # hooks so low that the 5 m ropes hang slack: the supports carry it, half each, 5 cm sunk
    pl = MM.planar_hang(W, (0, 0.5), lugs[0], 5.0, (-2.0, 5.5), lugs[1], 5.0, (2.0, 5.5), 0.0, supports=sup,
                        x_ref=0.0)
    assert pl.reactions == pytest.approx((50.0, 50.0), rel=1e-6) and pl.resting == pytest.approx(W)
    assert (pl.ta, pl.tb) == (0.0, 0.0) and pl.t[1] == pytest.approx(-0.05, abs=1e-7)
    # hooks 3 cm higher than "just tight on the sunk load": the ropes hold it 2 cm into the supports ->
    # each support pushes 10 · 0.02 · W = 20, each rope carries 30
    pl = MM.planar_hang(W, (0, 0.5), lugs[0], 5.0, (-2.0, 5.98), lugs[1], 5.0, (2.0, 5.98), 0.0, supports=sup,
                        x_ref=0.0)
    assert pl.reactions == pytest.approx((20.0, 20.0), rel=1e-5)
    assert (pl.share_a, pl.share_b) == pytest.approx((30.0, 30.0), rel=1e-5)
    assert pl.share_a + pl.share_b + pl.resting == pytest.approx(W, rel=1e-6)
    # hooks 6 cm above tight: clear of the supports, which carry nothing (they never pull)
    pl = MM.planar_hang(W, (0, 0.5), lugs[0], 5.0, (-2.0, 6.06), lugs[1], 5.0, (2.0, 6.06), 0.0, supports=sup,
                        x_ref=0.0)
    assert pl.reactions == (0.0, 0.0) and pl.share_a + pl.share_b == pytest.approx(W, rel=1e-6)


def test_planar_supports_under_an_off_centre_cog_share_by_the_lever_rule():
    # stiff supports at -4 and +4 under a CoG at +1: 3/8 and 5/8; ropes slack
    W = 8000.0
    sup = [((-4.0, 0.0), 0.0, 1.0e4), ((4.0, 0.0), 0.0, 1.0e4)]
    pl = MM.planar_hang(W, (1.0, 0.4), (-5.0, 0.8), 5.0, (-5.0, 5.5), (5.0, 0.8), 5.0, (5.0, 5.5), 0.0, supports=sup,
                        x_ref=1.0)
    assert pl.reactions == pytest.approx((3000.0, 5000.0), rel=2e-3)
    assert pl.share_a == 0.0 and pl.share_b == 0.0


def test_planar_hooks_out_of_the_ropes_reach_is_said_in_words():
    with pytest.raises(MM.LiftError) as e:
        MM.planar_hang(1.0, (0, 0), (-2, 0), 5.0, (-20.0, 10.0), (2, 0), 5.0, (20.0, 10.0), 0.0)
    assert "ropes do not reach" in str(e.value)


# =====================================================================================================================
# 3 · geometry helpers
# =====================================================================================================================

def test_segment_distance_against_a_dense_brute_force():
    rng = np.random.default_rng(609)
    cases = [((0, 0, 0), (4, 0, 0), (1, 3, 0), (9, 3, 0), 3.0),            # parallel, overlapping
             ((0, 0, 0), (4, 0, 0), (6, 0, 0), (9, 0, 0), 2.0),            # on one line, apart
             ((0, 0, 0), (4, 0, 0), (2, -1, 0), (2, 1, 0), 0.0),           # crossing
             ((0, 0, 0), (4, 0, 0), (2, -1, 2.5), (2, 1, 2.5), 2.5),       # skew
             ((1, 1, 1), (1, 1, 1), (1, 1, 4), (1, 1, 4), 3.0),            # two points
             ((1, 1, 1), (1, 1, 1), (0, 0, 5), (4, 0, 5), math.sqrt(17.0))]  # a point and a segment
    for p1, q1, p2, q2, want in cases:
        assert MM.seg_dist(p1, q1, p2, q2) == pytest.approx(want, abs=1e-9)
        assert MM.seg_dist(p2, q2, p1, q1) == pytest.approx(want, abs=1e-9)
    s = np.linspace(0.0, 1.0, 201)
    for _ in range(40):
        p1, q1, p2, q2 = rng.uniform(-5, 5, (4, 3))
        A = p1 + (q1 - p1) * s[:, None]
        B = p2 + (q2 - p2) * s[:, None]
        brute = float(np.min(np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2)))
        got = MM.seg_dist(p1, q1, p2, q2)
        assert got <= brute + 1e-9 and got >= brute - 0.06          # the grid is 5 cm coarse at most


def test_apex_over_one_two_and_three_lift_points():
    assert MM.apex([(1, 2, 3)], [4.0]) == pytest.approx((1, 2, 7))
    # two unequal legs to points at two heights: both tight, and no neighbour that keeps both tight is higher
    P, Ls = [np.array([0.0, 0.0, 1.0]), np.array([3.0, 0.0, 2.0])], [4.0, 2.5]
    H = MM.apex(P, Ls)
    assert [np.linalg.norm(H - p) for p in P] == pytest.approx(Ls)
    assert H[1] == pytest.approx(0.0)
    e = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
    foot = P[0] + e * float((H - P[0]) @ e)
    for ang in (-0.05, 0.05):                                # round the circle both legs allow
        v = H - foot
        k = e
        other = foot + v * math.cos(ang) + np.cross(k, v) * math.sin(ang)
        assert other[2] < H[2]
    # three legs: all tight, above the points
    P3, L3 = [np.array(p, float) for p in ((0, 0, 0), (4, 0, 0.5), (1, 3, 0.2))], [5.0, 4.5, 4.0]
    H = MM.apex(P3, L3)
    assert [np.linalg.norm(H - p) for p in P3] == pytest.approx(L3, abs=1e-8) and H[2] > 1.0
    with pytest.raises(MM.LiftError) as err:
        MM.apex([(0, 0, 0), (9, 0, 0)], [4.0, 4.0])
    assert "cannot meet" in str(err.value)
    with pytest.raises(MM.LiftError):
        MM.apex([], [])


def test_shift_turn_and_the_way_between_two_poses():
    assert at(MM.shift(1, 2, 3), (1, 1, 1)) == pytest.approx((2, 3, 4))
    T = MM.turn((0, 0, 1), 90.0, about=(2.0, 0.0, 0.0))
    assert at(T, (3.0, 0.0, 5.0)) == pytest.approx((2.0, 1.0, 5.0))
    assert at(T, (2.0, 0.0, 0.0)) == pytest.approx((2.0, 0.0, 0.0))
    # half way of "turn 90 degrees about z and go 4 m up": turned 45 degrees, the point "about" half way on a line
    M1 = MM.shift(0, 0, 4) @ MM.turn((0, 0, 1), 90.0, about=(2.0, 0.0, 0.0))
    about = (5.0, 1.0, 0.0)
    half = MM.between(np.eye(4), M1, 0.5, about)
    assert at(half, about) == pytest.approx(0.5 * (np.array(about) + at(M1, about)))
    assert half[:3, :3] == pytest.approx(MM.turn((0, 0, 1), 45.0)[:3, :3])
    assert MM.between(np.eye(4), M1, 0.0, about) == pytest.approx(np.eye(4))
    assert MM.between(np.eye(4), M1, 1.0, about) == pytest.approx(M1)


def test_a_crane_turned_or_placed_by_a_matrix_reaches_the_same_point():
    assert MM.placed((1.0, 2.0), 90.0) == pytest.approx(np.array([[0, -1, 0, 1], [1, 0, 0, 2], [0, 0, 1, 0],
                                                                 [0, 0, 0, 1.0]]), abs=1e-12)
    target = np.array([3.0, 4.0, 7.5])
    base = crane("c", place=(-5.0, -8.0))
    radius = None
    for c in (base, crane("c", place=(-5.0, -8.0), heading=73.0),
              MM.Crane("c", base.data, base.charts, world=MM.placed((-5.0, -8.0, 0.0), -160.0))):
        v = c.hook_to(target, c.start)
        assert c.hook(v) == pytest.approx(target, abs=2e-3)
        assert c.to_world(c.to_model(target)) == pytest.approx(target)
        r = c.readout(v, 2000.0)
        radius = radius or r.radius
        assert r.radius == pytest.approx(radius, abs=2e-3)
    with pytest.raises(MM.LiftError) as err:
        base.hook_to((60.0, 60.0, 5.0), base.start)
    assert str(err.value).startswith("c cannot put its hook at (60.0, 60.0, 5.0) m")


# =====================================================================================================================
# 4 · what a lift refuses, in words
# =====================================================================================================================

def test_four_cranes_are_refused_with_the_briefs_sentence():
    load = MM.Load("Slab", 10000.0, (0, 0, 1))
    cs = [crane(f"K{i}", place=(15.0 * math.cos(i), 15.0 * math.sin(i))) for i in range(5)]
    hs = [MM.Hold(c.key, (math.cos(i), math.sin(i), 2.0), 3.0) for i, c in enumerate(cs)]
    with pytest.raises(MM.LiftError) as e:
        MM.Lift("four", load, cs[:4], hs[:4])
    assert str(e.value) == ("With 4 hooks the shares depend on how stiff the ropes and the load are – statics cannot "
                            "say. Use a spreader or equaliser, or ask the engineer.")
    with pytest.raises(MM.LiftError) as e:
        MM.Lift("five", load, cs, hs)
    assert str(e.value).startswith("With 5 hooks")


def test_lifts_that_cannot_be_are_refused_in_plain_words():
    load = MM.Load("Slab", 10000.0, (0, 0, 1))
    a, b = crane("A", place=(-10, 0)), crane("B", place=(10, 0))
    ha, hb = MM.Hold("A", (-1, 0, 2), 3.0), MM.Hold("B", (1, 0, 2), 3.0)
    said = []
    for args in ((load, [], []),
                 (load, [a, crane("A", place=(3, 3))], [ha]),
                 (load, [a, b], [ha]),
                 (load, [a], [ha, hb]),
                 (MM.Load("Slab", 0.0, (0, 0, 1)), [a, b], [ha, hb]),
                 (MM.Load("Slab", float("nan"), (0, 0, 1)), [a, b], [ha, hb]),
                 (MM.Load("Slab", -5.0, (0, 0, 1)), [a, b], [ha, hb]),
                 (load, [a, b], [ha, MM.Hold("B", (1, 0, 2), 0.0, "sling 2")])):
        with pytest.raises(MM.LiftError) as e:
            MM.Lift("x", *args)
        said.append(str(e.value))
        assert str(e.value).endswith(".") and "Traceback" not in str(e.value)
    assert "same name" in said[1] and "B holds no lift point" in said[2] and "“B”" in said[3]
    assert "no mass" in said[4] and "no mass" in said[5] and "no mass" in said[6] and "no length" in said[7]
    assert not forbidden(said)


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "A leg hooked to a body that does not exist (Hold(..., body=1) with no spreader; a Link to body 3) is taken by "
#   "Lift() and then stops propose / moment with an IndexError; a spreader nothing holds gives lifting_hang's plain "
#   "ValueError. The API doc says a lift that cannot be is refused with LiftError, its text the user's sentence."
def test_a_leg_to_a_body_that_is_not_there_is_refused_in_words():
    load = MM.Load("Slab", 8000.0, (1.0, 0.0, 1.0))
    a, b = crane("West", place=(-5, -10)), crane("East", place=(5, -10))
    good = [MM.Hold("West", (-5, 0, 1.4), 5.0), MM.Hold("East", (5, 0, 1.4), 5.0)]
    for holds, kw in (([MM.Hold("West", (-5, 0, 1.4), 5.0, body=1), good[1]], {}),
                      (good, {"links": [MM.Link((3, (0, 0, 5)), (0, (0, 0, 1.4)), 3.6)]}),
                      (good, {"spreaders": [LH.Body(500.0, (0, 0, 5), "spreader")]})):
        with pytest.raises(MM.LiftError):
            lift = MM.Lift("x", load, [a, b], holds, **kw)
            MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.0))])
            lift.moment(50.0)


# =====================================================================================================================
# 5 · a tandem lift of a beam: shares, the ramp off the trestles, events, rows
# =====================================================================================================================

def test_tandem_shares_are_the_lever_rule_live_and_exact(tandem):
    lift, pr, _ck, _sweep = tandem
    assert pr.rope_deg <= 1.0 and not pr.problems
    for p in (5.0, 20.0, 37.0, 50.0, 80.0, 95.0):
        live, exact = lift.moment(p), lift.moment(p, exact=True)
        assert live.method == "planar" and exact.method == "3-D"
        for m in (live, exact):
            assert m.share["West"] == pytest.approx(3200.0, abs=4.0) and m.share["East"] == pytest.approx(4800.0,
                                                                                                         abs=4.0)
            assert sum(m.share.values()) + m.resting == pytest.approx(8000.0, abs=1.0)
            assert m.resting == pytest.approx(0.0, abs=1e-6)
            assert max(m.angle.values()) < 1.0
        assert live.share["West"] == pytest.approx(exact.share["West"], abs=2.0)
        assert live.plan_share == pytest.approx({"West": 3200.0, "East": 4800.0})
        # the tester's own balance on the played pose
        mine, ang, rest, stretch = statics(lift, exact)
        assert rest < 1e-3 and stretch < 1e-3
        assert mine["West"] == pytest.approx(exact.share["West"], abs=3.0)


def test_the_shares_ramp_up_from_nothing_and_supports_plus_hooks_carry_the_load(tandem):
    lift, _pr, ck, sweep = tandem
    off = next(e for e in ck.events if e.data["id"] == "off")
    m0 = lift.moment(0.0)
    assert max(m0.share.values()) < 0.01 and m0.resting == pytest.approx(8000.0, abs=0.5)      # kg of 8000
    ramp = [m for m in sweep if m.p <= off.at]
    assert len(ramp) >= 8
    for a, b in zip(ramp, ramp[1:]):                         # up, never down, while the hooks rise
        assert b.share["West"] >= a.share["West"] - 1e-6 and b.share["East"] >= a.share["East"] - 1e-6
        assert b.resting <= a.resting + 1e-6
    for m in sweep:                                          # at every step of the slider
        assert sum(m.share.values()) + m.resting == pytest.approx(8000.0, abs=2.0)
        assert min(m.share.values()) >= 0.0 and m.resting >= 0.0
    # past the event: plain statics, nothing left on the trestles
    after = lift.moment(off.at + 0.3)
    assert after.resting == 0.0 and after.share["East"] == pytest.approx(4800.0, abs=1.0)
    # just before it the trestles still carry something
    assert lift.moment(off.at - 0.3).resting > 8000.0 * 1e-4


def test_on_the_ramp_the_exact_hang_balances_about_the_cog_by_hand(tandem):
    lift, _pr, _ck, _sweep = tandem
    m = lift.moment(1.2, exact=True)
    assert 100.0 < m.resting < 7900.0
    assert sum(m.share.values()) + m.resting == pytest.approx(8000.0, abs=1.0)
    # reactions (at their own places) and the two plumb ropes: no moment about the CoG along the beam
    cog = at(m.poses[0], lift.load.cog)
    mom = sum(s.force / G * (s.point[0] - cog[0]) for s in m.hang.supports)
    mom += sum(m.share[h.crane] * (at(m.poses[0], h.point)[0] - cog[0]) for h in lift.holds)
    assert mom == pytest.approx(0.0, abs=8.0)                # kg·m, of 8000 kg on a 10 m span
    assert all(s.force >= 0.0 for s in m.hang.supports)      # a support never pulls
    # as the load stands the trestles carry it by the lever rule: 3/8 and 5/8
    m0 = lift.moment(0.0, exact=True)
    by = {}
    for s in m0.hang.supports:
        by[s.name] = by.get(s.name, 0.0) + s.force / G
    assert by == pytest.approx({"trestle 1": 3000.0, "trestle 2": 5000.0}, abs=2.0)


@pytest.mark.parametrize("give", [0.05, 0.10])
def test_off_the_trestles_is_where_the_hooks_have_risen_the_give(give):
    lift = beam(give=give)
    MM.propose(lift, up_over_down(up=2.0))
    ev = lift.find_events()
    assert [e.data["id"] for e in ev] == ["off"] and ev[0].name == "Off the trestles"
    rise = lift.moment(ev[0].at).hooks["West"][2] - lift.moment(0.0).hooks["West"][2]
    assert rise == pytest.approx(give, abs=0.003)


def test_set_down_is_found_and_the_supports_carry_the_load_again(tandem):
    lift, _pr, ck, _sweep = tandem
    assert [e.data["id"] for e in ck.events] == ["off", "down"]
    off, down = ck.events
    assert off.name == "Off the trestles" and down.name == "Set down"
    assert 0.0 < off.at < 20.0 and 80.0 < down.at < 100.0
    end = lift.moment(100.0)
    assert end.resting == pytest.approx(8000.0, abs=1.0) and max(end.share.values()) < 1.0
    assert lift.moment(down.at - 0.3).resting == 0.0 and lift.moment(down.at + 0.3).resting > 1.0
    # the same 5 cm: the event is where the hooks are 5 cm above where they end
    assert lift.moment(down.at).hooks["East"][2] - end.hooks["East"][2] == pytest.approx(0.05, abs=0.003)
    # the events are the Sequence's and the lift's stops
    assert [(e.at, e.name) for e in lift.seq.events] == [(e.at, e.name) for e in ck.events]
    assert [(s.name, s.at) for s in lift.stops()] == [("Start", 0.0), ("Off the trestles", off.at),
                                                      ("Set down", down.at), ("End", 100.0)]


def test_slider_positions_beyond_the_ends_are_the_ends(tandem):
    lift = tandem[0]
    lo, hi = lift.moment(-7.0), lift.moment(250.0)
    assert lo.share == lift.moment(0.0).share and lo.resting == pytest.approx(lift.moment(0.0).resting)
    assert hi.hooks["West"] == pytest.approx(lift.moment(100.0).hooks["West"])
    assert hi.resting == pytest.approx(8000.0, abs=1.0)


def test_events_go_into_data_and_come_back_through_json(tandem):
    lift, _pr, ck, _sweep = tandem
    text = json.dumps(LM.to_data(lift.seq))
    back = LM.from_data(json.loads(text))
    assert isinstance(back, LM.Sequence)
    assert [(e.at, e.name, e.data) for e in back.events] == [(e.at, e.name, e.data) for e in ck.events]
    assert back.name == lift.seq.name and len(back.rows) == len(lift.seq.rows)
    for p in (0.0, 13.0, 50.0, 77.7, 100.0):
        assert LM.values(back, p, lift.look) == pytest.approx(LM.values(lift.seq, p, lift.look))
    assert [(s.name, s.at) for s in LM.stops_at_events(back)] == [(s.name, s.at) for s in lift.stops()]
    # and a second trip changes nothing
    assert json.dumps(LM.to_data(back)) == text


def test_a_lift_without_events_saves_as_before_and_still_plays():
    lift = beam(start=False)                                  # hangs from the start: nothing to leave or touch
    pr = MM.propose(lift, up_over_down())
    assert lift.find_events(n=41) == [] and lift.moment(0.0).share == pytest.approx({"West": 3200.0, "East": 4800.0})
    data = json.loads(json.dumps(LM.to_data(lift.seq)))
    assert "events" not in data
    back = LM.from_data(data)
    assert type(back) is LM.LeadMotion                        # "data without events reads as before"
    machines = {k: {n: LM.from_data(json.loads(json.dumps(LM.to_data(lm)))) for n, lm in v.items()}
                for k, v in pr.machines.items()}
    again = beam(start=False)
    again.set_motions(machines, back, pr.start_values)
    for p in (0.0, 40.0, 100.0):
        assert again.moment(p).hooks["East"] == pytest.approx(lift.moment(p).hooks["East"], abs=1e-9)
        assert again.moment(p).share == pytest.approx(lift.moment(p).share)
    assert again.find_events(n=21) == [] and [s.name for s in again.stops()] == ["Start", "End"]


def test_old_data_without_events_reads_as_a_plain_lead_motion():
    old = {"name": "Boom up", "seconds": 8.0, "rows": [{"joint": "Luff", "v0": 0.1, "v1": 0.9, "start": 0.0,
                                                         "end": 100.0, "easing": "SMOOTH", "stage": 1}]}
    lm = LM.from_data(old)
    assert type(lm) is LM.LeadMotion and lm.name == "Boom up" and lm.rows[0].joint == "Luff"
    assert LM.to_data(lm) == LM.to_data(LM.from_data(dict(old, events=[])))
    assert "events" not in LM.to_data(lm)
    seq = LM.from_data(dict(old, events=[{"at": 12.5, "name": "Clear of the stand"},
                                         {"at": 80.0, "name": "Over", "data": {"id": "x", "n": 2}}]))
    assert isinstance(seq, LM.Sequence) and seq.seconds == 8.0
    assert [(e.at, e.name, e.data) for e in seq.events] == [(12.5, "Clear of the stand", {}),
                                                            (80.0, "Over", {"id": "x", "n": 2})]
    assert LM.to_data(seq)["events"] == [{"at": 12.5, "name": "Clear of the stand"},
                                         {"at": 80.0, "name": "Over", "data": {"id": "x", "n": 2}}]


def test_stops_at_events_order_ends_and_names_used_twice():
    seq = LM.Sequence("s", [], [LM.Event(70.0, "Hand-over"), LM.Event(20.0, "Clear"), LM.Event(90.0, "Clear"),
                                LM.Event(99.8, "Down"), LM.Event(45.0, "End")], 10.0)
    got = [(s.name, s.at) for s in LM.stops_at_events(seq)]
    assert got == [("Start", 0.0), ("Clear", 20.0), ("End", 45.0), ("Hand-over", 70.0), ("Clear (2)", 90.0),
                   ("Down", 99.8)]                                     # an event within 0.5 % of the end is the end
    assert [s.name for s in LM.stops_at_events(seq, ends=False)] == ["Clear", "End", "Hand-over", "Clear (2)", "Down"]
    assert len({s.name for s in LM.stops_at_events(seq)}) == len(got)
    plain = LM.LeadMotion("no events", [], 5.0)
    assert [(s.name, s.at) for s in LM.stops_at_events(plain)] == [("Start", 0.0), ("End", 100.0)]
    assert LM.stops_at_events(plain, ends=False) == []
    late = LM.Sequence("s", [], [LM.Event(30.0, "Mid")], 10.0)
    assert [(s.name, s.at) for s in LM.stops_at_events(late)] == [("Start", 0.0), ("Mid", 30.0), ("End", 100.0)]


def test_a_load_lifted_twice_gets_numbered_events_and_names_that_stay():
    lift = beam()
    MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.0), 25), MM.Pose("Back", MM.shift(0, 0, 0.0), 25),
                      MM.Pose("Again", MM.shift(0, 0, 1.0), 25), MM.Pose("Down", MM.shift(0, 0, 0.0), 25)])
    ev = lift.find_events()
    assert [e.data["id"] for e in ev] == ["off", "down", "off#2", "down#2"]
    assert [e.name for e in ev] == ["Off the trestles", "Set down", "Off the trestles", "Set down"]
    assert [e.at for e in ev] == sorted(e.at for e in ev)
    assert ev[0].at + ev[3].at == pytest.approx(100.0, abs=0.05) and ev[1].at + ev[2].at == pytest.approx(100.0,
                                                                                                         abs=0.05)
    assert [s.name for s in lift.stops()] == ["Start", "Off the trestles", "Set down", "Off the trestles (2)",
                                              "Set down (2)", "End"]
    mid = lift.moment(50.0)                                   # back on the trestles in the middle
    assert mid.resting == pytest.approx(8000.0, abs=1.0)
    lift.rename("off#2", "Second pick")
    lift.rename("down", "Touch")
    assert [e.name for e in lift.events] == ["Off the trestles", "Touch", "Second pick", "Set down"]
    assert [e.name for e in lift.seq.events] == [e.name for e in lift.events]
    again = lift.find_events(n=101)                           # found again, coarser: the ids and the names stay
    assert [e.data["id"] for e in again] == ["off", "down", "off#2", "down#2"]
    assert [e.name for e in again] == ["Off the trestles", "Touch", "Second pick", "Set down"]
    assert lift.names == {"off#2": "Second pick", "down": "Touch"}
    data = json.loads(json.dumps(LM.to_data(lift.seq)))
    assert [e["name"] for e in data["events"]] == ["Off the trestles", "Touch", "Second pick", "Set down"]
    assert [s.name for s in LM.stops_at_events(LM.from_data(data), ends=False)] == [
        "Off the trestles", "Touch", "Second pick", "Set down"]


def test_the_checks_worst_rows_are_the_worst_of_a_brute_force_sweep(tandem):
    lift, _pr, ck, sweep = tandem
    assert set(ck.rows) == {"West", "East"} and set(ck.worst) == {"West", "East"}
    for k, rows in ck.rows.items():
        ids = [r.id for r in rows]
        assert ids == [i for i in MM.ORDER if i in ids] + [i for i in ids if i not in MM.ORDER]
        assert {"C1", "TANDEM", "PLUMB", "APART"} <= set(ids)
        for r in rows:
            assert r.t is not None and 0.0 <= r.t <= 100.0
            brute = max((x for m in sweep for x in m.rows[k] if x.id == r.id), key=lambda x: x.key)
            assert L.worst_status([r.status, brute.status]) == r.status      # never milder than the sweep's worst
            if brute.use is not None:
                assert r.use is not None and r.use == pytest.approx(brute.use, abs=0.01)
            elif brute.measure is not None and r.id in ("PLUMB", "APART"):
                assert r.measure == pytest.approx(brute.measure, abs=0.05)
            # the row is the row of its own moment
            there = lift.moment(r.t, exact=True).row(k, r.id)
            assert there.status == r.status and (there.use is None) == (r.use is None)
            if r.use is not None:
                assert there.use == pytest.approx(r.use, abs=1e-6)
    assert ck.problems == [] and ck.bands == []


def test_ten_centimetres_of_hook_place_by_hand(tandem):
    """Lever rule by hand: hooks 10 m apart, the CoG 6 m from West. The most a share moves when one hook goes 10 cm
    along the line: East's hook 10 cm inwards, 8000 (6 / 9.9 - 6 / 10) = 48.5 kg – far below the band's 0.3 t."""
    lift = tandem[0]
    m = lift.moment(20.0)                                    # a key: the hooks stand over the lugs
    assert m.per_10cm == pytest.approx(8000.0 * (6.0 / 9.9 - 0.6), abs=0.5)
    assert lift.moment(0.0).per_10cm == 0.0                  # on its trestles: nothing to move


def test_a_band_where_ten_centimetres_move_more_than_300_kg():
    """Hooks 1.5 m apart, the CoG 0.9 m from West: East's hook 10 cm inwards moves W (0.9 / 1.4 - 0.6) =
    343 kg of 8000 kg (a band) and 296 kg of 6900 kg (none at the keys)."""
    lift = compact(8000.0)
    MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 2.0), 50), MM.Pose("Along", MM.shift(0, 1.0, 2.0), 50)])
    for p in (0.0, 50.0, 100.0):
        assert lift.moment(p).per_10cm == pytest.approx(8000.0 * (0.9 / 1.4 - 0.6), abs=1.0)
    bands = lift.bands(n=51)
    assert len(bands) == 1 and bands[0].start == 0.0 and bands[0].end == 100.0
    assert bands[0].most_kg >= 342.0
    assert bands[0].words.startswith("Between 0 % and 100 % of the slider a few centimetres move tonnes: 10 cm of "
                                     "hook place moves a crane's share by up to 0.")
    light = compact(6900.0)
    MM.propose(light, [MM.Pose("Up", MM.shift(0, 0, 2.0), 50), MM.Pose("Along", MM.shift(0, 1.0, 2.0), 50)])
    for p in (0.0, 50.0, 100.0):
        m = light.moment(p)
        assert m.per_10cm == pytest.approx(6900.0 * (0.9 / 1.4 - 0.6), abs=1.0) and m.per_10cm < MM.BAND_KG
    assert light.bands(moments=[light.moment(p) for p in (0.0, 50.0, 100.0)]) == []


# ---- the rows --------------------------------------------------------------------------------------------------------

def test_tandem_row_words_and_levels(tandem):
    lift = tandem[0]
    m = lift.moment(50.0)
    for k, kg in (("West", "3.20 t"), ("East", "4.80 t")):
        c1, row = m.row(k, "C1"), m.row(k, "TANDEM")
        assert row.title == "Tandem limit" and row.status == L.OK
        assert row.use == pytest.approx(c1.use / 0.75)
        assert row.words == (f"{k} at {c1.use * 100:.0f} % of its chart with its share of {kg} – within the tandem "
                             "limit of 75 % entered by P. Tester – green.")
        assert "P. Tester" in row.limit
    assert m.row("East", "C1").use > m.row("West", "C1").use       # the same crane type with 1.5 x the share
    assert [r.id for r in m.rows["West"]][:4] == ["C1", "TANDEM", "PLUMB", "APART"]
    assert m.row("West", "LETGO") is None and m.row("West", "NOPE") is None
    assert m.status == L.worst_status(r.status for rows in m.rows.values() for r in rows)


def test_no_tandem_limit_is_amber_never_green_and_never_a_default():
    lift = beam(limit=None)
    MM.propose(lift, up_over_down())
    for p in (0.0, 10.0, 50.0, 100.0):
        for k in ("West", "East"):
            row = lift.moment(p).row(k, "TANDEM")
            assert row.status == L.AMBER and row.use is None
            assert "no tandem limit entered" in row.words and row.words.endswith("– amber.")
            assert "75" not in row.words.split("–", 1)[1]           # no limit is made up
    assert lift.sheet_words()[0] == ("Shares from statics with ropes as the plan places them; the limit per crane: "
                                     "no limit entered for West; no limit entered for East.")
    # one crane with a limit, one without: each row says its own
    lift.by["East"].limit, lift.by["East"].limit_by = 0.6, "A. Nother"
    m = lift.moment(50.0)
    assert m.row("West", "TANDEM").status == L.AMBER and m.row("East", "TANDEM").status == L.OK
    assert "of 60 % entered by A. Nother" in m.row("East", "TANDEM").words
    assert "60 % for East, entered by A. Nother" in lift.sheet_words()[0]


def test_above_the_tandem_limit_is_red_at_it_is_green_and_who_entered_it_is_said():
    lift = beam(limit=None)
    MM.propose(lift, up_over_down())
    east = lift.by["East"]
    use = lift.moment(50.0).row("East", "C1").use
    assert 0.05 < use < 0.75
    east.limit, east.limit_by = use, "E. Qual"                # exactly the use: within
    row = lift.moment(50.0).row("East", "TANDEM")
    assert row.status == L.OK and row.use == pytest.approx(1.0) and "within the tandem limit" in row.words
    east.limit = use * 0.98                                   # a hair above the limit: red, no amber zone
    row = lift.moment(50.0).row("East", "TANDEM")
    assert row.status == L.RED and row.use == pytest.approx(1.0 / 0.98)
    assert row.words == (f"East at {use * 100:.0f} % of its chart with its share of 4.80 t – above the tandem limit "
                         f"of {use * 98:.0f} % entered by E. Qual – red.")
    east.limit = use * 1.02                                   # a hair below: green (no amber below an entered limit)
    assert lift.moment(50.0).row("East", "TANDEM").status == L.OK
    east.limit, east.limit_by = 0.5, ""                       # nobody named
    row = lift.moment(50.0).row("East", "TANDEM")
    assert "entered" in row.words and "by" not in row.words.split("entered", 1)[1].split("–")[0].replace("by whom", "")
    assert "____" in lift.sheet_words()[0]


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "A tandem limit of 0 entered by a named person: the TANDEM row says 'no tandem limit entered … – amber' while "
#   "sheet_words() says 'the limit per crane (0 % of its chart) entered by P. Tester'. Brief: entered = red above it; "
#   "the row and the sheet must agree on whether a limit was entered."
def test_a_limit_of_zero_reads_the_same_in_the_row_and_on_the_sheet():
    lift = beam(limit=0.0)
    MM.propose(lift, up_over_down())
    row = lift.moment(50.0).row("West", "TANDEM")
    sheet_says_entered = "entered by P. Tester" in lift.sheet_words()[0]
    row_says_entered = "no tandem limit entered" not in row.words
    assert sheet_says_entered == row_says_entered


def test_rope_off_plumb_row_by_hand():
    """Both hooks 0.25 m further out than their lugs, the CoG in the middle: each 5 m rope leans asin(0.25 / 5) =
    2.87 degrees; the up parts stay half the weight each."""
    want = math.degrees(math.asin(0.05))
    z = 1.4 + 2.0 + math.sqrt(25.0 - 0.0625)
    rows = {}
    for limit, who in ((None, ""), (2.0, "P. Tester"), (3.0, "P. Tester"), (want, "")):
        lift = beam(cog=(0.0, 0.0, 1.0), start=False, plumb_limit=limit, plumb_by=who)
        hold_hooks(lift, {"West": (-5.25, 0.0, z), "East": (5.25, 0.0, z)})
        for m in (lift.moment(0.0), lift.moment(0.0, exact=True)):
            assert m.angle["West"] == pytest.approx(want, abs=0.01) and m.angle["East"] == pytest.approx(want, abs=0.01)
            assert m.share["West"] == pytest.approx(4000.0, abs=2.0) and m.share["East"] == pytest.approx(4000.0,
                                                                                                         abs=2.0)
            assert m.tilt == pytest.approx(0.0, abs=0.01)
            assert at(m.poses[0], (0.0, 0.0, 1.4))[2] == pytest.approx(3.4, abs=2e-3)
        rows[limit] = lift.moment(0.0).row("West", "PLUMB")
    none, red, green, at_it = rows[None], rows[2.0], rows[3.0], rows[want]
    assert none.title == "Rope off plumb" and none.status == L.AMBER and none.use is None
    assert none.words == "West's hoist rope pulls 2.9° off plumb – no limit entered for the rope's angle – amber."
    assert red.status == L.RED and red.use == pytest.approx(want / 2.0, abs=0.005)
    assert red.words == "West's hoist rope pulls 2.9° off plumb – above the limit of 2° entered by P. Tester – red."
    assert green.status == L.OK and green.use == pytest.approx(want / 3.0, abs=0.005)
    assert green.words == "West's hoist rope pulls 2.9° off plumb – within the limit of 3° entered by P. Tester – green."
    assert at_it.status != L.AMBER and "entered" in at_it.words


def test_distance_between_the_cranes_row(tandem):
    lift = tandem[0]
    m = lift.moment(20.0)
    # two cranes of one type, 10 m apart, booms square to the line between them: 10.00 m
    ap = m.apart["West"]
    assert ap.m == pytest.approx(10.0, abs=0.01) and m.apart["East"].m == pytest.approx(ap.m)
    row = m.row("West", "APART")
    assert row.title == "Between the cranes" and row.status == L.OK and row.use == pytest.approx(0.3, abs=0.001)
    assert row.words == ("West's boom and East's boom are 10.00 m apart (centre lines) – green: 3.00 m needed, entered "
                         "by P. Tester, amber below 4.00 m.")
    assert m.row("East", "APART").words == row.words
    # the least distance of all pairs of centre lines, by the tester's own dense sampling
    s = np.linspace(0.0, 1.0, 121)[:, None]
    for p in (0.0, 50.0, 100.0):
        mm = lift.moment(p)
        sa, sb = lift.by["West"].segments(mm.values["West"]), lift.by["East"].segments(mm.values["East"])
        assert {n for n, _a, _b in sa} >= {"boom"} and all(len(x) == 3 for x in sa)
        brute = min(float(np.min(np.linalg.norm((a0 + (a1 - a0) * s)[:, None, :] - (b0 + (b1 - b0) * s)[None, :, :],
                                                axis=2))) for _n, a0, a1 in sa for _m, b0, b1 in sb)
        assert mm.apart["West"].m <= brute + 1e-9 and mm.apart["West"].m >= brute - 0.05


def test_distance_row_levels_no_distance_entered_is_amber():
    lift = compact()
    MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 2.0), 100)])
    m = lift.moment(100.0)
    d = m.apart["West"].m
    assert 1.0 < d <= 1.5 + 1e-6                               # the ropes hang 1.50 m apart; nothing is nearer than ~1.4
    row = m.row("West", "APART")
    assert row.status == L.AMBER and row.use is None
    assert row.words.endswith(f"are {d:.2f} m apart (centre lines) – no distance entered that the cranes must keep – "
                              "amber.")
    for need, status in ((0.70 * d, L.OK), (0.76 * d, L.AMBER), (0.99 * d, L.AMBER), (1.02 * d, L.RED),
                         (3.0 * d, L.RED)):
        lift.apart_m = need
        row = lift.moment(100.0).row("East", "APART")
        assert row.status == status and row.use == pytest.approx(need / d, rel=1e-6)
        assert f"{need:.2f} m needed, entered by N. Ame" in row.words
        assert f"– {'green' if status == L.OK else status}: " in row.words
        assert ("amber below" in row.words) == (status != L.RED)


def test_a_crane_turned_where_it_stands_gives_the_same_shares_and_chart_use():
    targets = {"West": (-5.0, 0.0, 7.0), "East": (5.0, 0.0, 7.0)}
    seen = []
    for hd in (0.0, 90.0, 217.0):
        load = MM.Load("Beam", 8000.0, (1.0, 0.0, 1.0))
        a = crane("West", place=(-5.0, -10.0), heading=hd)
        b = MM.Crane("East", a.data, a.charts, world=MM.placed((5.0, -10.0), -hd))
        lift = MM.Lift("turned", load, [a, b], [MM.Hold("West", (-5.0, 0.0, 1.4), 5.0), MM.Hold("East", (5.0, 0.0, 1.4),
                                                                                              5.0)])
        hold_hooks(lift, targets)
        m = lift.moment(0.0)
        assert m.hooks["West"] == pytest.approx(targets["West"], abs=2e-3)
        assert m.hooks["East"] == pytest.approx(targets["East"], abs=2e-3)
        seen.append((m.share["West"], m.share["East"], m.row("West", "C1").use, m.row("East", "C1").use,
                     m.apart["West"].m))
    assert seen[0][:2] == pytest.approx((3200.0, 4800.0), abs=2.0)
    for other in seen[1:]:
        assert other == pytest.approx(seen[0], abs=2e-3)


# ---- lifts that are not two ropes in one plane ---------------------------------------------------------------------------

def test_a_cog_beside_the_line_between_the_lugs_rolls_the_load_and_keeps_the_lever_rule():
    """CoG 0.05 m beside and 0.4 m below the line between the lugs: the beam rolls atan(0.05 / 0.4) = 7.13 degrees
    about that line until the CoG hangs under it; along the line nothing changes: 3200 / 4800 kg."""
    lift = beam(cog=(1.0, 0.05, 1.0), start=False)
    hold_hooks(lift, {"West": (-5.0, 0.0, 6.4), "East": (5.0, 0.0, 6.4)})
    for m in (lift.moment(0.0), lift.moment(0.0, exact=True)):
        assert m.method == "3-D"
        assert m.share["West"] == pytest.approx(3200.0, abs=1.0) and m.share["East"] == pytest.approx(4800.0, abs=1.0)
        assert m.tilt == pytest.approx(math.degrees(math.atan(0.05 / 0.4)), abs=0.02)
        assert at(m.poses[0], lift.load.cog)[1] == pytest.approx(0.0, abs=1e-3)       # under the line
        assert max(m.angle.values()) < 0.01 and not m.problems
        mine, _ang, rest, _st = statics(lift, m)
        assert rest < 1e-3 and mine["East"] == pytest.approx(4800.0, abs=2.0)


def test_a_crane_on_two_unequal_legs_falls_back_to_the_3d_hang_and_is_right():
    """West's hook stands over x = -4.5 on two legs to x = -5 (5.00 m) and x = -3 (sqrt 27 m); East's rope is plumb at
    x = +5. West's two legs meet in its hook, so its pull goes through it; East plumb -> West plumb: lever rule
    between x = -4.5 and x = +5 with the CoG at +1: West 8000 · 4 / 9.5, East 8000 · 5.5 / 9.5."""
    load = MM.Load("Beam", 8000.0, (1.0, 0.0, 1.0))
    a, b = crane("West", place=(-5.0, -10.0)), crane("East", place=(5.0, -10.0))
    z = 1.4 + math.sqrt(25.0 - 0.25)
    holds = [MM.Hold("West", (-5.0, 0.0, 1.4), 5.0, "short"), MM.Hold("West", (-3.0, 0.0, 1.4), math.sqrt(27.0), "long"),
             MM.Hold("East", (5.0, 0.0, 1.4), 5.0, "single")]
    lift = MM.Lift("unequal", load, [a, b], holds, plumb_limit=1.0, plumb_by="U. Neven")
    hold_hooks(lift, {"West": (-4.5, 0.0, z), "East": (5.0, 0.0, 6.4)})
    m = lift.moment(0.0)
    assert m.method == "3-D" and not m.problems
    assert m.share["West"] == pytest.approx(8000.0 * 4.0 / 9.5, abs=3.0)
    assert m.share["East"] == pytest.approx(8000.0 * 5.5 / 9.5, abs=3.0)
    assert m.tilt == pytest.approx(0.0, abs=0.02)
    # the pull of both of West's legs together is plumb, though each leg leans (5.7 and 16.8 degrees)
    assert m.angle["West"] < 0.05 and m.row("West", "PLUMB").status == L.OK
    mine, ang, rest, _st = statics(lift, m)
    assert rest < 1e-3 and mine["West"] == pytest.approx(m.share["West"], abs=3.0) and ang["West"] < 0.05


def test_one_hook_moved_sideways_three_force_statics_live_and_exact():
    """East's hook stands 0.8 m too far east: the ropes lean, the load shifts and tilts. The tester's own balance
    (forces and moments from the played pose) must hold, and give the played shares and angles."""
    lift = beam(start=False)
    hold_hooks(lift, {"West": (-5.0, 0.0, 6.4), "East": (5.8, 0.0, 6.4)})
    live, exact = lift.moment(0.0), lift.moment(0.0, exact=True)
    for m in (live, exact):
        mine, ang, rest, stretch = statics(lift, m)
        assert rest < 2e-3 and stretch < 2e-3
        for k in ("West", "East"):
            assert m.share[k] == pytest.approx(mine[k], abs=8.0) and m.angle[k] == pytest.approx(ang[k], abs=0.02)
        assert sum(m.share.values()) == pytest.approx(8000.0, abs=1.0)
        assert 3.0 < m.angle["East"] < m.angle["West"] < 7.0      # the lighter side's rope leans more
        # sideways the two ropes pull against each other: T sin is the same
        tw = m.share["West"] * math.tan(math.radians(m.angle["West"]))
        te = m.share["East"] * math.tan(math.radians(m.angle["East"]))
        assert tw == pytest.approx(te, rel=0.01)
    assert live.share["West"] == pytest.approx(exact.share["West"], abs=3.0)
    assert live.poses[0] == pytest.approx(exact.poses[0], abs=2e-3)


def test_one_crane_hoisting_alone_tips_the_beam_on_its_far_trestle():
    """Only East hoists, West's rope stays slack: the beam comes off trestle 2 and pivots on trestle 1 (x = -4).
    East's rope is plumb (a support holds nothing sideways); moments about the pivot, tilted about 3.2 degrees:
    East = W (5 cos - 0.4 sin) / (9 cos - 0.8 sin) = 4446 kg, trestle 1 carries the rest."""
    lift = beam(plumb_limit=2.0, plumb_by="P. Tester")
    sv = {c.key: c.hook_to(t, c.start) for c, t in zip(lift.cranes, [(-5.0, 0.0, 6.2), (5.0, 0.0, 6.4)])}
    end = lift.by["East"].hook_to((5.0, 0.0, 6.9), sv["East"])
    rows = [LM.Row(j, sv["East"][j], end[j], 0.0, 100.0, "LINEAR") for j in end if abs(end[j] - sv["East"][j]) > 1e-9]
    seq = LM.Sequence("by hand", [LM.ChildRow(("East", "Hoist alone"), 0.0, 100.0)], [], 10.0)
    lift.set_motions({"West": {}, "East": {"Hoist alone": LM.LeadMotion("Hoist alone", rows, 10.0)}}, seq, sv)
    assert lift.moment(0.0).resting == pytest.approx(8000.0, abs=1.0)
    for m in (lift.moment(100.0), lift.moment(100.0, exact=True)):
        th = math.radians(m.tilt)
        assert 2.5 < m.tilt < 4.0
        want = 8000.0 * (5 * math.cos(th) - 0.4 * math.sin(th)) / (9 * math.cos(th) - 0.8 * math.sin(th))
        assert m.share["East"] == pytest.approx(want, abs=6.0) and m.share["West"] == 0.0
        assert m.resting == pytest.approx(8000.0 - want, abs=6.0)
        assert m.angle["East"] < 0.05
        slack = m.row("West", "PLUMB")
        assert slack.words.startswith("West's rope is slack – ") and slack.status == L.OK
    by = {}
    for s in lift.moment(100.0, exact=True).hang.supports:
        by[s.name] = by.get(s.name, 0.0) + s.force / G
    assert by["trestle 2"] == 0.0 and by["trestle 1"] > 3500.0
    assert lift.plan is None and lift.moment(50.0).plan_share is None
    assert lift.find_events(n=51) == []                       # it never hangs free and nobody hands over


def test_a_tilted_beam_on_plumb_ropes_by_hand_with_the_exact_hang():
    """West's hook 7 m higher (and moved in so both ropes stay plumb): the lug line tilts asin(0.7) = 44.4 degrees;
    the CoG lies 1 m along and 0.4 m below that line: East = W (0.6 - 0.04 tan), West = W (0.4 + 0.04 tan)."""
    lift = beam(start=False, items=("AT-250", "AT-250"))
    hold_hooks(lift, {"West": (-5.0 + 10.0 - math.sqrt(51.0), 0.0, 13.4), "East": (5.0, 0.0, 6.4)})
    m = lift.moment(0.0, exact=True)
    tan = 0.7 / math.sqrt(0.51)
    assert m.tilt == pytest.approx(math.degrees(math.asin(0.7)), abs=0.05)
    assert m.share["East"] == pytest.approx(8000.0 * (0.6 - 0.04 * tan), abs=3.0)
    assert m.share["West"] == pytest.approx(8000.0 * (0.4 + 0.04 * tan), abs=3.0)
    assert max(m.angle.values()) < 0.05 and not m.problems


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "Hooks set by hand (set_motions, no plan), the beam hanging 44 degrees tilted on plumb ropes: the first live "
#   "moment gives West 279 kg / East 0 kg of an 8000 kg load with nothing resting and no word (the planar hang only "
#   "looks 25 degrees round the tilt it last had); the exact hang and a second live call give 3514 / 4486 kg, which "
#   "is the hand value W (0.4 + 0.04 tan) / W (0.6 - 0.04 tan). The live share must not depend on what was called "
#   "before, and hooks + supports must carry the load."
def test_live_moment_of_a_steeply_tilted_load_without_a_plan():
    lift = beam(start=False, items=("AT-250", "AT-250"))
    hold_hooks(lift, {"West": (-5.0 + 10.0 - math.sqrt(51.0), 0.0, 13.4), "East": (5.0, 0.0, 6.4)})
    m = lift.moment(0.0)                                      # the first call on this lift
    assert sum(m.share.values()) + m.resting == pytest.approx(8000.0, abs=5.0)
    assert m.share["East"] == pytest.approx(8000.0 * (0.6 - 0.04 * 0.7 / math.sqrt(0.51)), abs=5.0)


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "A beam whose CoG lies 1 m outside its two lift points (x = 6, lugs at -5 / +5) tips: plumb_shares says so in "
#   "words, but the lift says nothing anywhere – propose().notes / problems, moment().problems / notes and "
#   "check().problems are all empty; the live shares are West 0 / East 5197 kg (2.8 t of the 8 t load carried by "
#   "nothing), plan_share gives East 8800 kg, the exact hang 8132 kg on East with West's rope called slack while it "
#   "pulls its hook upwards with 217 kg."
def test_a_load_that_tips_off_a_hook_is_said_in_words():
    lift = beam(cog=(6.0, 0.0, 1.0), start=False, items=("AT-250", "AT-250"))
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.5))])
    live, exact = lift.moment(50.0), lift.moment(50.0, exact=True)
    said = pr.notes + pr.problems + live.problems + live.notes + exact.problems + exact.notes
    assert said, "nothing is said about a load that tips"
    assert sum(live.share.values()) + live.resting == pytest.approx(8000.0, abs=5.0)


def test_a_cog_above_the_line_between_the_lift_points_is_a_problem_sentence_at_check():
    lift = beam(cog=(1.0, 0.0, 2.0), start=False)             # 0.6 m above its lugs
    MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.0))])
    exact = lift.moment(50.0, exact=True)
    assert any("not steady between its hooks" in w for w in exact.problems)
    assert exact.share["West"] == pytest.approx(3200.0, abs=2.0)
    ck = lift.check(n=21)
    assert any("not steady between its hooks" in w for w in ck.problems)
    assert not forbidden(ck.problems)


# =====================================================================================================================
# 6 · propose: the load's poses -> lead motions
# =====================================================================================================================

def test_the_proposal_is_one_sequence_of_each_cranes_own_lead_motions(tandem):
    lift, pr, _ck, _sweep = tandem
    assert lift.seq is pr.seq and lift.machines == pr.machines and lift.start_values == pr.start_values
    assert set(pr.machines) == {"West", "East"} and set(pr.keys) == {"Lift", "Travel", "Set down"}
    assert pr.keys["Lift"][0] == 0.0 and pr.keys["Lift"][-1] == 20.0 and pr.keys["Set down"][-1] == 100.0
    for k, lms in pr.machines.items():
        assert list(lms) == ["Lift", "Travel", "Set down"]
        joints = set(lift.by[k].start) | {"Slew"}
        for lm in lms.values():
            assert isinstance(lm, LM.LeadMotion) and lm.rows and {r.joint for r in lm.rows} <= joints
    children = [(r.child, r.start, r.end) for r in pr.seq.rows]
    assert sorted(children) == sorted([((k, n), a, b) for k in ("West", "East")
                                       for n, a, b in (("Lift", 0.0, 20.0), ("Travel", 20.0, 80.0),
                                                       ("Set down", 80.0, 100.0))])
    assert pr.seq.name == lift.name
    # at 0 % every hook stands over its lug with the rope just tight
    m0 = lift.moment(0.0)
    assert m0.hooks["West"] == pytest.approx((-5.0, 0.0, 6.4), abs=2e-3)
    assert m0.hooks["East"] == pytest.approx((5.0, 0.0, 6.4), abs=2e-3)
    played = lift.joint_values(0.0)
    for k, vals in pr.start_values.items():
        for j, v in vals.items():
            assert played[k][j] == pytest.approx(v)


def test_at_the_keys_the_hooks_stand_over_their_lift_points_with_my_own_poses():
    """Up, then travel 4 m while the beam turns 25 degrees about the upright line through a point 2 m west of its
    middle, then down a little: at every key each hook is straight above its lug, the rope tight, and the point the
    pose is "about" lies on the straight line between its start and its end."""
    lift = beam(start=False)
    about = (-2.0, 0.0, 1.0)
    M1 = MM.shift(0, 0, 1.2)
    M2 = MM.shift(1.0, 4.0, 1.2) @ MM.turn((0, 0, 1), 25.0, about=about)
    M3 = MM.shift(0, 0, -0.7) @ M2
    pr = MM.propose(lift, [MM.Pose("Up", M1, 20), MM.Pose("Swing", M2, 60, about=about), MM.Pose("Lower", M3, 20)])
    assert pr.rope_deg <= 1.0 and len(pr.keys["Swing"]) >= 3 and not pr.notes
    p0, p1 = at(M1, about), at(M2, about)
    keys = sorted({p for ks in pr.keys.values() for p in ks})
    assert keys[0] == 0.0 and keys[-1] == 100.0
    for p in keys:
        m = lift.moment(p)
        for h in lift.holds:
            lug = at(m.poses[0], h.point)
            assert m.hooks[h.crane][:2] == pytest.approx(lug[:2], abs=3e-3)
            assert m.hooks[h.crane][2] - lug[2] == pytest.approx(h.length, abs=3e-3)
        assert max(m.angle.values()) < 0.05
        assert m.share["West"] == pytest.approx(3200.0, abs=1.0)
        if 20.0 <= p <= 80.0:
            q = at(m.poses[0], about) - p0
            line = (p1 - p0) / np.linalg.norm(p1 - p0)
            assert np.linalg.norm(q - line * float(q @ line)) < 5e-3
    assert lift.moment(20.0).poses[0] == pytest.approx(M1, abs=3e-3)
    assert lift.moment(80.0).poses[0] == pytest.approx(M2, abs=3e-3)
    assert lift.moment(100.0).poses[0] == pytest.approx(M3, abs=3e-3)
    # between the keys, on a fine sweep: every rope within 1 degree
    worst = max(max(lift.moment(100.0 * i / 300).angle.values()) for i in range(301))
    assert worst <= 1.0 + 0.02 and worst == pytest.approx(pr.rope_deg, abs=0.25)


def test_the_tandem_recipe_keeps_every_rope_within_a_degree_on_a_fine_sweep():
    lift = beam(plumb_limit=1.0, plumb_by="P. Tester")
    poses = MM.tandem_poses(lift, lift_by=1.0, travel=(0.5, 2.0), turn_deg=30.0)
    assert [q.name for q in poses] == ["Lift", "Travel", "Set down"]
    pr = MM.propose(lift, poses)
    assert pr.rope_deg <= 1.0
    worst = 0.0
    for i in range(301):
        m = lift.moment(100.0 * i / 300)
        worst = max(worst, *m.angle.values())
        assert m.row("West", "PLUMB").status == L.OK and m.row("East", "PLUMB").status == L.OK
    assert 0.05 < worst <= 1.0 + 0.02
    end = lift.moment(100.0).poses[0]
    want = MM.shift(0.5, 2.0, 0.0) @ MM.turn((0, 0, 1), 30.0, about=lift.load.cog)
    assert end == pytest.approx(want, abs=0.06)              # down on its 5 cm of give
    assert lift.moment(100.0).resting == 0.0                 # no support was given where it comes down


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "tandem_poses(turn_deg=95) – the beam turns 95 degrees about the upright line through its CoG: right after "
#   "propose(), lift.moment(0) gives the load upside down (tilt 180 degrees, CoG 0.8 m too high: above its lift "
#   "points) and check() reports 'The load is not steady between its hooks …' for a beam hanging 0.4 m below its "
#   "lugs on plumb ropes. A fresh lift (or turn_deg=80) gives tilt 0 and no problem: the live hang keeps the hooks' "
#   "direction from the call before (_PlanarForm.dhat), which propose leaves turned by more than 90 degrees."
def test_a_load_turned_more_than_a_quarter_turn_is_not_played_upside_down():
    lift = beam(start=False)
    MM.propose(lift, MM.tandem_poses(lift, lift_by=1.0, travel=(0.0, 2.0), turn_deg=95.0))
    m = lift.moment(0.0)
    assert m.tilt == pytest.approx(0.0, abs=0.5)
    assert at(m.poses[0], lift.load.cog)[2] == pytest.approx(1.0, abs=0.01)
    assert lift.check(n=21).problems == []


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "A via pose ('a point on the way') is not on the played way: Lift 1.5 m, then Travel via (0, 6, 2.5) to "
#   "(3, 1, 1.5). propose() gives Travel two keys only (both hooks move alike, so no rope leaves plumb) and at the "
#   "middle of the phase the played load is at about (1.4, 0.6, 1.5) – 5.5 m from the via pose the plan (and "
#   "plan_share's pose) has there. Pick 2: the plan is made by the load's poses, the cranes follow."
def test_the_played_load_passes_a_via_pose():
    lift = beam(start=False)
    via = MM.shift(0.0, 6.0, 2.5)
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.5), span=10), MM.Pose("Out", via, span=35, via=True),
                           MM.Pose("Travel", MM.shift(3.0, 1.0, 1.5), span=35), MM.Pose("Lower", MM.shift(3.0, 1.0, 0.5),
                                                                                       span=20)])
    assert set(pr.keys) == {"Lift", "Travel", "Lower"}        # no phase ends at the via pose
    mid = lift.moment(45.0)                                   # half of Travel's 10 … 80 %: the via pose
    assert mid.poses[0][:3, 3] == pytest.approx(via[:3, 3], abs=0.3)


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "Two AT-100s face to face (at x = -12 and x = +12, both with heading 0, so East's boom points along its own -x: "
#   "Slew = -180), a gearbox between them lifted 2 m and moved 1 m sideways: propose() raises LiftError 'The ropes do "
#   "not reach the load: the hooks stand too far from its lift points.' East's hook goes from slew -180 to +174.9 "
#   "(lifting_reach.hook_to takes the other side of the ±180 seam) and the lead motion sweeps the boom 355 degrees "
#   "the long way round. With East's heading 180 the same lift is proposed with ropes within 0.7 degrees. Expected: "
#   "the proposal, or words that name the crane and its slew limit."
def test_a_crane_whose_boom_points_along_its_minus_x_can_follow_a_sideways_move():
    lift = compact(east_heading=0.0)
    pr = MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 2.0), 50), MM.Pose("Along", MM.shift(0, 1.0, 2.0), 50)])
    assert pr.rope_deg <= 1.0


# Found by the tester and fixed in the core before the merge (it failed at first):
#   "Two phases of one name ('Move', 'Move'): the lead motions are told apart ('Move', 'Move (2)') but "
#   "Proposal.keys is keyed by the phase's name and keeps only the second phase's keys – the first phase's are lost."
def test_two_phases_of_one_name_keep_their_keys():
    lift = beam()
    pr = MM.propose(lift, [MM.Pose("Move", MM.shift(0, 0, 1.0), 50), MM.Pose("Move", MM.shift(0, 2.0, 1.0), 50)])
    assert list(pr.machines["West"]) == ["Move", "Move (2)"]
    assert sorted(p for ks in pr.keys.values() for p in ks) == [0.0, 50.0, 50.0, 100.0]


def test_a_crane_that_cannot_reach_is_said_in_words_and_the_lift_stays_as_it_was():
    lift = beam(end=True)
    MM.propose(lift, up_over_down())
    before = (lift.plan, lift.seq, lift.machines, dict(lift.let_go), json.dumps(lift.start_values, sort_keys=True))
    played = [(m.share, m.resting, m.hooks["West"].tolist()) for m in (lift.moment(p) for p in (0.0, 1.0, 30.0, 99.0))]
    for poses, phase, word in ((up_over_down(dy=60.0), "Travel", "further out"), (up_over_down(up=80.0), "Lift",
                                                                                 "higher")):
        with pytest.raises(MM.LiftError) as e:
            MM.propose(lift, poses)
        text = str(e.value)
        assert text.startswith(f"In “{phase}” at ") and "% of the slider: " in text and "cannot put its hook at (" in text
        assert ("West" in text or "East" in text) and word in text and text.endswith(".")
        assert not forbidden([text])
        assert lift.plan is before[0] and lift.seq is before[1] and lift.machines is before[2]
        assert lift.let_go == before[3] and json.dumps(lift.start_values, sort_keys=True) == before[4]
        again = [(m.share, m.resting, m.hooks["West"].tolist()) for m in (lift.moment(p) for p in (0.0, 1.0, 30.0,
                                                                                                   99.0))]
        assert again == played
    # a lift that never had a proposal keeps none
    fresh = beam()
    with pytest.raises(MM.LiftError):
        MM.propose(fresh, up_over_down(dy=60.0))
    assert fresh.plan is None and fresh.seq.rows == [] and fresh.machines == {"West": {}, "East": {}}
    # a crane too far away to hook on at all
    far = beam()
    far.cranes[0].world[:3, 3] = (-80.0, -10.0, 0.0)
    far.cranes[0].t = far.cranes[0].world[:3, 3]
    with pytest.raises(MM.LiftError) as e:
        MM.propose(far, up_over_down())
    assert str(e.value).startswith("At the start: West cannot put its hook at")


def test_plans_that_cannot_be_are_refused_in_words():
    lift = beam()
    for poses, word in (([], "at least one pose"),
                        ([MM.Pose("a", MM.shift(0, 0, 1)), MM.Pose("b", MM.shift(0, 1, 1), via=True)], "point on the way"),
                        ([MM.Pose("a", MM.shift(0, 0, 1), span=0.0)], "add up to nothing"),
                        ([MM.Pose("a", MM.shift(0, 0, 1), release=("Nobody",))], "“Nobody”")):
        with pytest.raises(MM.LiftError) as e:
            MM.propose(lift, poses)
        assert word in str(e.value) and not forbidden([str(e.value)])
    assert lift.plan is None


def test_the_plan_goes_through_json_and_proposes_the_same_lift(upended):
    lift, pr, ck, _sweep, poses = upended
    data = json.loads(json.dumps(MM.plan_to_data(poses)))
    assert isinstance(data, list) and all(isinstance(d, dict) for d in data)
    # the recipe's curve is written out as points on the way; phases, spans and who lets go stay
    ends = [d for d in data if not d["via"]]
    assert [d["name"] for d in ends] == [q.name for q in poses] == ["Lift off", "Upend", "Release the tail",
                                                                   "Set down"]
    assert sum(d["span"] for d in data) == pytest.approx(sum(q.span for q in poses))
    assert sum(d["span"] for d in data if d["name"] == "Upend") == pytest.approx(poses[1].span)
    assert len([d for d in data if d["via"]]) >= 10 and ends[2]["release"] == ["Tail"] and ends[2]["matrix"] is None
    assert ends[1]["names"] == {"Tail": "Follow in"}
    back = MM.plan_from_data(data)
    assert all(q.path is None for q in back) and back[-1].matrix == pytest.approx(poses[-1].matrix)
    again = vessel()
    pr2 = MM.propose(again, back)
    assert pr2.rope_deg <= 1.0 and pr2.lowered == pytest.approx(pr.lowered)
    assert list(pr2.machines["Tail"]) == list(pr.machines["Tail"])
    for p in (0.0, 8.0, 10.0, 85.0, 88.0, 95.0, 100.0):       # the keys both plans share
        a, b = lift.moment(p), again.moment(p)
        assert b.share["Main"] == pytest.approx(a.share["Main"], abs=15.0)
        assert b.hooks["Tail"] == pytest.approx(a.hooks["Tail"], abs=0.02)
    for p in (30.0, 55.0, 75.0):                              # on the way: the same upending, a line for the curve
        a, b = lift.moment(p), again.moment(p)
        assert b.tilt == pytest.approx(a.tilt, abs=1.5)
        assert b.share["Tail"] == pytest.approx(a.share["Tail"], abs=250.0)
        assert max(b.angle.values()) <= 1.0 + 0.05
    hand = next(e for e in again.find_events(n=101) if e.data["id"] == "handover:Tail")
    assert hand.at == pytest.approx(next(e for e in ck.events if e.data["id"] == "handover:Tail").at, abs=0.5)
    # a second trip writes the same data
    assert MM.plan_to_data(back) == data


# =====================================================================================================================
# 7 · upending with a tailing crane: shares by hand, the hand-over, the set-down trap
# =====================================================================================================================

def test_upending_shares_by_hand(upended):
    lift, pr, ck, sweep, _poses = upended
    assert lift._pf is not None and pr.rope_deg <= 1.0        # two mirrored legs + one leg: still the planar hang
    W, a, b, e = 12000.0, 8.0, 6.7, 1.0
    off = next(x for x in ck.events if x.data["id"] == "off")
    lying = lift.moment(10.0)                                 # lifted off, still level
    assert lying.share["Tail"] == pytest.approx(W * a / (a + b), abs=2.0)
    assert lying.share["Main"] == pytest.approx(W * b / (a + b), abs=2.0)
    assert lying.plan_share["Tail"] == pytest.approx(W * a / (a + b), abs=1.0)
    for m in sweep:
        assert sum(m.share.values()) + m.resting == pytest.approx(W, abs=3.0)
        if off.at + 0.5 < m.p < 84.0:
            # the hand form at the played tilt with plumb ropes; the ropes are up to 1 degree off, so not exactly
            t = math.tan(math.radians(min(m.tilt, 89.9)))
            want = W * a / (a + b + e * t)
            assert m.share["Tail"] == pytest.approx(want, abs=0.035 * W)
            assert m.plan_share["Tail"] + m.plan_share["Main"] == pytest.approx(W, abs=1.0)
    # the tester's own balance (two trunnion legs and the tail leg from the played pose and hooks) at a few tilts
    for p in (30.0, 50.0, 70.0, 80.0):
        m = lift.moment(p, exact=True)
        mine, ang, rest, stretch = statics(lift, m)
        assert rest < 2e-3 and stretch < 2e-3
        assert m.share["Tail"] == pytest.approx(mine["Tail"], abs=12.0)
        assert m.share["Main"] == pytest.approx(mine["Main"], abs=12.0)
        assert m.angle["Main"] == pytest.approx(ang["Main"], abs=0.03) and m.angle["Tail"] == pytest.approx(
            ang["Tail"], abs=0.03)
        live = lift.moment(p)
        assert live.share["Tail"] == pytest.approx(m.share["Tail"], abs=12.0)
    # the tail's share only falls while the vessel comes up
    up = [m.share["Tail"] for m in sweep if 12.0 < m.p < 84.0]
    assert all(y <= x + 25.0 for x, y in zip(up, up[1:]))


def test_every_rope_stays_within_a_degree_with_the_proposal(upended):
    lift, pr, _ck, sweep, _poses = upended
    assert len(pr.keys["Upend"]) > 4                          # as many keys as the rope's angle needs
    assert pr.keys["Lift off"] == [0.0, 10.0]
    worst = max(max(m.angle.values()) for m in sweep)
    assert worst <= 1.0 + 0.02
    assert worst == pytest.approx(pr.rope_deg, abs=0.3)
    # the keys of the upending: hooks straight over their lift points
    for p in pr.keys["Upend"]:
        m = lift.moment(p)
        if m.share["Tail"] > 200.0:
            assert max(m.angle.values()) < 0.06


def test_the_hand_over_is_found_where_the_main_hook_is_over_the_cog(upended):
    lift, _pr, ck, _sweep, _poses = upended
    ids = [e.data["id"] for e in ck.events]
    assert ids == ["off", "handover:Tail", "slack:Tail", "down"]
    hand = ck.events[1]
    assert hand.name == "Handed over to Main" and hand.data["crane"] == "Tail"
    assert ck.events[2].name == "Tail's rope slack" and ck.events[0].name == "Off the saddles"
    assert lift.moment(hand.at - 0.4, exact=True).share["Tail"] >= 120.0 > lift.moment(hand.at + 0.4, exact=True).share[
        "Tail"]
    m = lift.moment(hand.at, exact=True)
    # 1 % of the load on a lug 1 m beside the trunnions' line: the main hook within ~1 cm of the CoG in plan,
    # the vessel all but upright (tan(tilt) = (a / 0.01 - a - b) / e -> 89.9 degrees)
    cog = at(m.poses[0], lift.load.cog)
    assert np.linalg.norm(m.hooks["Main"][:2] - cog[:2]) < 0.03
    assert m.tilt == pytest.approx(89.93, abs=0.3)
    assert m.share["Main"] == pytest.approx(12000.0, abs=200.0)
    # after it Main carries alone, and the tandem limit still applies to it
    alone = lift.moment(92.0)
    assert alone.share == pytest.approx({"Main": 12000.0, "Tail": 0.0}, abs=1.0)
    row = alone.row("Main", "TANDEM")
    assert row.status == L.OK and "with its share of 12.00 t – within the tandem limit of 80 % entered by T. Indep" \
        in row.words
    assert row.use == pytest.approx(alone.row("Main", "C1").use / 0.8)
    # the band's warning names the hand-over
    assert len(ck.bands) == 1
    band = ck.bands[0]
    assert band.start < hand.at <= band.end + 2.0 and band.most_kg > 300.0
    assert band.words.startswith(f"Between {band.start:.0f} % and {band.end:.0f} % of the slider a few centimetres "
                                 "move tonnes: 10 cm of hook place moves a crane's share by up to ")
    assert band.words.endswith(f"Tail lets go at {hand.at:.0f} %.") and band.words in ck.notes
    # the user's name for it stays, also in the Sequence's data
    lift.rename("handover:Tail", "Tail free")
    try:
        assert [e.name for e in lift.find_events(n=101, exact=False)][1] == "Tail free"
        assert LM.to_data(lift.seq)["events"][1]["name"] == "Tail free"
        assert "Tail free" in [s.name for s in lift.stops()]
    finally:
        del lift.names["handover:Tail"]
        lift.find_events(n=101, exact=False)


def test_the_upending_worst_moments_against_a_brute_force_sweep(upended):
    lift, _pr, ck, sweep, _poses = upended
    for k in ("Main", "Tail"):
        for cid in ("C1", "TANDEM", "PLUMB", "APART"):
            r = next(x for x in ck.rows[k] if x.id == cid)
            brute = max((x for m in sweep for x in m.rows[k] if x.id == cid), key=lambda x: x.key)
            assert 0.0 <= r.t <= 100.0
            if brute.use is not None:
                assert r.use == pytest.approx(brute.use, abs=0.012), (k, cid, r.t)
            else:
                assert r.measure == pytest.approx(brute.measure, abs=0.12), (k, cid, r.t)
    # Main's worst is where it carries alone, Tail's where the vessel has just left its saddles
    assert next(x for x in ck.rows["Main"] if x.id == "C1").t > 80.0
    assert next(x for x in ck.rows["Tail"] if x.id == "C1").t < 12.0
    assert ck.problems == []


def test_the_proposal_lowers_the_tail_hook_further_than_the_set_down(upended):
    lift, pr, ck, sweep, _poses = upended
    assert set(pr.lowered) == {"Tail"} and pr.lowered["Tail"] >= 1.0 + 0.25      # set down 1.0 m, and a margin
    assert lift.moment(50.0).row("Tail", "LETGO") is None and lift.moment(50.0).row("Main", "LETGO") is None
    for m in sweep:
        row = m.row("Tail", "LETGO")
        if m.p >= 90.0:
            assert row is not None and row.status == L.OK and row.title == "After the hand-over"
            assert row.words == "Tail has let go and carries nothing – green."
            assert m.share["Tail"] == 0.0
        assert m.row("Main", "LETGO") is None
    assert next(x for x in ck.rows["Tail"] if x.id == "LETGO").status == L.OK
    # it ends standing on its skirt
    end = lift.moment(100.0)
    assert end.resting == pytest.approx(12000.0, abs=2.0) and end.tilt == pytest.approx(90.0, abs=0.2)
    assert ck.events[-1].name == "Set down" and ck.events[-1].at > 95.0


def test_the_set_down_trap_a_tail_hook_lowered_too_little_catches_the_load_again(trapped):
    """The tail hook hangs straight over its lug, lowered 0.4 m: its 3.5 m leg has 0.4 m of slack. The vessel comes
    down 1.0 m in the last phase, so the leg is tight again once it has come down 0.4 m – from there the tail crane
    carries again, and the load never reaches the ground."""
    lift, pr = trapped
    assert pr.lowered == {"Tail": 0.4}
    top = lift.moment(90.0)
    assert top.share == pytest.approx({"Main": 12000.0, "Tail": 0.0}, abs=1.0)
    assert top.row("Tail", "LETGO").status == L.OK
    caught = None
    for i in range(201):
        m = lift.moment(90.0 + 10.0 * i / 200)
        down = top.hooks["Main"][2] - m.hooks["Main"][2]      # how far Main has lowered the vessel
        row = m.row("Tail", "LETGO")
        if down < 0.4 - 0.02:
            assert m.share["Tail"] == 0.0 and row.status == L.OK
        elif down > 0.4 + 0.04:
            assert m.share["Tail"] > 120.0 and row.status == L.RED
            assert row.words == (f"Tail takes {m.share['Tail'] / 1000.0:.2f} t of the load again after it let go: "
                                 "lower its hook further before the load is set down – red.")
            caught = caught or m
        assert sum(m.share.values()) + m.resting == pytest.approx(12000.0, abs=5.0)
    assert caught is not None
    end = lift.moment(100.0)
    assert end.share["Tail"] > 1000.0 and end.resting < 100.0            # hanging between the hooks, not standing
    exact = lift.moment(100.0, exact=True)
    assert exact.row("Tail", "LETGO").status == L.RED and exact.share["Tail"] > 1000.0
    ck = lift.check()
    red = [w for w in ck.problems if "again after it let go" in w]
    assert len(red) == 1 and red[0].startswith("Tail takes ") and "of the slider)." in red[0]
    assert next(x for x in ck.rows["Tail"] if x.id == "LETGO").status == L.RED
    assert "down" not in [e.data["id"] for e in ck.events]
    assert not forbidden(sentences_of(lift, [caught, end, exact], ck, pr))


# =====================================================================================================================
# 8 · three cranes, a spreader beam, one crane
# =====================================================================================================================

def test_three_cranes_share_by_three_equations_in_one_sequence(three):
    lift, pr = three
    assert lift._pf is None and pr.rope_deg <= 1.0
    assert {r.child[0] for r in pr.seq.rows} == {"A", "B", "C"} and len(pr.seq.rows) == 9
    want = {"A": 1425.0, "B": 2625.0, "C": 4950.0}
    for p in (30.0, 70.0):                                    # keys: every rope plumb
        m = lift.moment(p)
        assert m.method == "3-D" and not m.problems
        assert m.share == pytest.approx(want, abs=2.0) and m.plan_share == pytest.approx(want, abs=0.5)
        assert max(m.angle.values()) < 0.05 and m.resting == 0.0
        assert at(m.poses[0], (0, 0, 0)) == pytest.approx((0.0 if p == 30.0 else 1.5, 0.0, 1.0), abs=3e-3)
    for p in (40.0, 50.0, 60.0):                              # between the keys: within a degree, shares within 1 %
        m = lift.moment(p)
        assert max(m.angle.values()) <= 1.0 + 0.02
        assert m.share == pytest.approx(want, abs=90.0) and sum(m.share.values()) == pytest.approx(9000.0, abs=2.0)
        # the tester's own balance on the three ropes
        mine, ang, rest, _st = statics(lift, m)
        assert rest < 2e-3
        for k in "ABC":
            assert m.share[k] == pytest.approx(mine[k], abs=6.0) and m.angle[k] == pytest.approx(ang[k], abs=0.03)
    # the ramp off its four pads: from nothing, pads + hooks = the load
    last = -1.0
    for p in (0.0, 1.0, 2.0, 3.0, 4.0):
        m = lift.moment(p)
        assert sum(m.share.values()) + m.resting == pytest.approx(9000.0, abs=2.0)
        assert sum(m.share.values()) > last
        last = sum(m.share.values())
    assert lift.moment(0.0).share == pytest.approx({"A": 0.0, "B": 0.0, "C": 0.0}, abs=1e-6)
    # each crane is checked with its own share, against its own entered limit
    m = lift.moment(70.0)
    assert m.row("C", "C1").use > m.row("B", "C1").use > 0.0
    for k in "ABC":
        row = m.row(k, "TANDEM")
        assert f"with its share of {m.share[k] / 1000.0:.2f} t" in row.words and "60 % entered by R. Ead" in row.words
        assert m.row(k, "APART").status == L.AMBER and "no distance entered" in m.row(k, "APART").words
    ev = lift.find_events(n=21, exact=False)
    assert [e.data["id"] for e in ev] == ["off"] and ev[0].name == "Off the pads" and 0.0 < ev[0].at < 10.0
    assert not forbidden(sentences_of(lift, [m], None, pr))


def test_three_hooks_on_one_line_are_said_in_words():
    lift = module(cog=(0.5, 0.0, 1.0), pts=((-3.0, 0.0, 2.0), (3.0, 0.0, 2.0), (0.0, 0.0, 2.0)), pads=False)
    hold_hooks(lift, {"A": (-3.0, 0.0, 6.0), "B": (3.0, 0.0, 6.0), "C": (0.0, 0.0, 6.0)})
    m = lift.moment(0.0)
    assert any("Three hooks on one line" in w and "statics cannot say" in w for w in m.problems)
    assert sum(m.share.values()) == pytest.approx(9000.0, abs=2.0)


def test_a_skid_under_a_spreader_beam_between_two_cranes(spreader):
    lift, pr = spreader
    assert lift.mass == 7000.0 and len(lift.bodies) == 2 and pr.rope_deg <= 1.0
    # as it stands: the skid on its sleepers, the links slack – but the cranes already carry the beam, half each
    m0 = lift.moment(0.0)
    assert m0.method == "3-D" and len(m0.poses) == 2
    assert m0.share == pytest.approx({"West": 500.0, "East": 500.0}, abs=2.0)
    assert m0.resting == pytest.approx(6000.0, abs=2.0)
    # hanging: by hand West 2900 kg, East 4100 kg – the beam's own tonne in it
    for p in (30.0, 100.0):
        m = lift.moment(p)
        assert m.share == pytest.approx({"West": 2900.0, "East": 4100.0}, abs=3.0)
        assert m.plan_share == pytest.approx({"West": 2900.0, "East": 4100.0}, abs=1.0)
        assert m.resting == 0.0 and max(m.angle.values()) < 0.05 and not m.problems
        assert "with its share of 4.10 t" in m.row("East", "TANDEM").words
        # the links by hand: 2000 / 4000 kg, plumb
        links = {lg.name: lg for lg in m.hang.legs if lg.name.startswith("link")}
        assert links["link W"].force / G == pytest.approx(2000.0, abs=3.0)
        assert links["link E"].force / G == pytest.approx(4000.0, abs=3.0)
        # both bodies went up (and over) as one piece
        assert m.poses[0][:3, 3] == pytest.approx(m.poses[1][:3, 3], abs=3e-3)
    assert lift.moment(100.0).poses[0][:3, 3] == pytest.approx((0.0, 2.0, 1.0), abs=3e-3)
    # on the ramp everything is carried by something
    m = lift.moment(1.0)
    assert sum(m.share.values()) + m.resting == pytest.approx(7000.0, abs=3.0)
    assert 1000.0 < sum(m.share.values()) < 7000.0
    assert not forbidden(sentences_of(lift, [m0, m], None, pr))


def test_one_crane_alone_is_a_lift_too():
    load = MM.Load("Crate", 3000.0, (0.0, 0.0, 1.0), supports=[MM.Support((0.0, 0.0, 0.0), "plinth")])
    lift = MM.Lift("Solo", load, [crane("Solo", place=(0.0, -10.0), limit=0.9, by="S. Ingle")],
                   [MM.Hold("Solo", (0.0, 0.0, 2.0), 3.0, "eye")])
    MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 1.0), 50), MM.Pose("Side", MM.shift(2.0, 0, 1.0), 50)])
    m0, m = lift.moment(0.0), lift.moment(60.0)
    assert m0.share["Solo"] == pytest.approx(0.0, abs=1e-6) and m0.resting == pytest.approx(3000.0, abs=1.0)
    assert m.share["Solo"] == pytest.approx(3000.0, abs=1.0) and m.resting == 0.0 and m.per_10cm == 0.0
    assert m.row("Solo", "APART").status == L.NOT_CHECKED and "one crane" in m.row("Solo", "APART").words
    assert m.row("Solo", "TANDEM").status == L.OK
    ev = lift.find_events(n=51)
    assert [e.name for e in ev] == ["Off the ground"]          # the default word for what it stands on
    rise = lift.moment(ev[0].at).hooks["Solo"][2] - m0.hooks["Solo"][2]
    assert rise == pytest.approx(0.05, abs=0.004)


# =====================================================================================================================
# 9 · weird but legal
# =====================================================================================================================

@pytest.mark.parametrize("mass", [1.0, 60000.0, 400000.0])
def test_very_light_and_far_too_heavy_loads_give_rows_not_a_crash(mass):
    lift = beam(mass=mass, end=True, plumb_limit=2.0, plumb_by="P. Tester")
    pr = MM.propose(lift, up_over_down())
    m = lift.moment(50.0)
    assert m.share["West"] == pytest.approx(0.4 * mass, rel=1e-3) and m.share["East"] == pytest.approx(0.6 * mass,
                                                                                                      rel=1e-3)
    ev = lift.find_events(n=101, exact=False)
    assert [e.data["id"] for e in ev] == ["off", "down"]       # the same events whatever it weighs
    assert lift.moment(0.0).resting == pytest.approx(mass, rel=1e-3)
    heavy = mass > 10000.0
    for k in ("West", "East"):
        c1, tandem_row = m.row(k, "C1"), m.row(k, "TANDEM")
        assert (c1.status == L.RED) == heavy and (tandem_row.status == L.RED) == heavy
        assert tandem_row.use == pytest.approx(c1.use / 0.75)
        if heavy:
            assert c1.use > 1.0 and "above the tandem limit of 75 % entered by P. Tester – red." in tandem_row.words
    assert not forbidden(sentences_of(lift, [m, lift.moment(1.0)], None, pr))


def test_names_with_odd_characters_come_out_as_they_went_in():
    a_name, b_name, who = "Kraan №1 «Ø» {a} %d: #2", "handover:x", "Zoë O'Brien-Ünal {b} 100%"
    load = MM.Load("Tank {0} %s", 8000.0, (1.0, 0.0, 1.0), stands_on="sleepers {x} 100%",
                   supports=[MM.Support((-4.0, 0.0, 0.6)), MM.Support((4.0, 0.0, 0.6))])
    lift = MM.Lift("Odd “names”", load, [crane(a_name, place=(-5.0, -10.0), limit=0.5, by=who),
                                         crane(b_name, place=(5.0, -10.0), limit=0.5, by=who)],
                   [MM.Hold(a_name, (-5.0, 0.0, 1.4), 5.0), MM.Hold(b_name, (5.0, 0.0, 1.4), 5.0)],
                   plumb_limit=2.0, plumb_by=who, apart_m=3.0, apart_by=who)
    MM.propose(lift, up_over_down())
    m = lift.moment(40.0)
    assert m.share[a_name] == pytest.approx(3200.0, abs=2.0)
    assert m.row(a_name, "TANDEM").words.startswith(f"{a_name} at ") and f"entered by {who} – green." in m.row(
        a_name, "TANDEM").words
    assert m.row(b_name, "PLUMB").words == (f"{b_name}'s hoist rope pulls 0.0° off plumb – within the limit of 2° "
                                            f"entered by {who} – green.")
    assert m.row(b_name, "APART").words.startswith(f"{a_name}'s boom and {b_name}'s boom are 10.00 m apart")
    ev = lift.find_events(n=101)
    assert [e.name for e in ev] == ["Off the sleepers {x} 100%"]
    assert lift.sheet_words()[0] == (f"Shares from statics with ropes as the plan places them; the limit per crane "
                                     f"(50 % of its chart) entered by {who}.")
    back = LM.from_data(json.loads(json.dumps(LM.to_data(lift.seq))))
    assert back.events[0].name == "Off the sleepers {x} 100%" and {r.child[0] for r in back.rows} == {a_name, b_name}
    assert LM.values(back, 40.0, lift.look) == pytest.approx(LM.values(lift.seq, 40.0, lift.look))


def test_a_moment_before_any_proposal_plays_the_cranes_as_they_stand():
    lift = beam(start=False)
    assert lift.plan is None and lift.events == [] and lift.stops()[0].name == "Start"
    m = lift.moment(0.0)                                      # the hooks where the files' "Working" pose has them
    for c in lift.cranes:
        assert m.hooks[c.key] == pytest.approx(c.hook(c.start))
    assert m.plan_share is None
    assert sum(m.share.values()) == pytest.approx(8000.0, abs=2.0)        # the load hangs under its hooks, 10 m apart
    assert m.share["West"] == pytest.approx(3200.0, abs=3.0)
    assert lift.moment(64.0).share == pytest.approx(m.share)              # nothing moves: the same at every position


def test_the_sheet_words(tandem, upended):
    lift = tandem[0]
    assert lift.sheet_words() == [
        "Shares from statics with ropes as the plan places them; the limit per crane (75 % of its chart) entered by "
        "P. Tester.",
        "A multi-crane lift is a planned, directed lift: name the person who directs it.",
        "Lift directed by: ____"]
    two = beam(limit=0.75, by="J. Smit")
    two.by["East"].limit, two.by["East"].limit_by = 0.5, "A. de Vries"
    assert two.sheet_words()[0] == ("Shares from statics with ropes as the plan places them; the limit per crane: "
                                    "75 % for West, entered by J. Smit; 50 % for East, entered by A. de Vries.")
    assert upended[0].sheet_words()[0].endswith("(80 % of its chart) entered by T. Indep.")


def test_never_a_forbidden_word_in_anything_the_core_says(tandem, upended, three, spreader):
    said = []
    lift, pr, ck, sweep = tandem
    said += sentences_of(lift, sweep[::10] + [lift.moment(p, exact=True) for p in (0.0, 1.0, 50.0, 100.0)], ck, pr)
    lift, pr, ck, sweep, _poses = upended
    said += sentences_of(lift, sweep[::10] + [lift.moment(p, exact=True) for p in (0.0, 1.0, 84.0, 100.0)], ck, pr)
    lift, pr = three
    said += sentences_of(lift, [lift.moment(p) for p in (0.0, 2.0, 50.0)], None, pr)
    lift, pr = spreader
    said += sentences_of(lift, [lift.moment(p) for p in (0.0, 100.0)], None, pr)
    # red rows of every kind: an overloaded crane, limits entered too tight, hooks pulled apart, cranes too near
    red = beam(mass=90000.0, limit=0.1, by="R. Ed", plumb_limit=0.5, plumb_by="R. Ed", apart_m=40.0, apart_by="R. Ed",
               start=False)
    hold_hooks(red, {"West": (-5.6, 0.0, 6.3), "East": (5.6, 0.0, 6.3)})
    mr = red.moment(0.0)
    assert {mr.row("West", i).status for i in ("C1", "TANDEM", "PLUMB", "APART")} == {L.RED}
    said += sentences_of(red, [mr, red.moment(0.0, exact=True)])
    # no limit anywhere
    none = beam(limit=None)
    said += sentences_of(none, [none.moment(0.0)])
    # the words of the share by hand, and the refusals
    for cog, pts in (((1.0, 0.5), [(0, 0)]), ((9.0, 0.5), [(0, 0), (4, 0)]), ((0, 0), [(1, 1), (1, 1)]),
                     ((9, 9), [(0, 0), (4, 0), (0, 4)]), ((0, 0), [(0, 0), (1, 0), (2, 0)]), ((0, 0), []),
                     ((0, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])):
        said.append(MM.plumb_shares(10.0, cog, pts)[1])
    said += [MM.refused_words(n) for n in (4, 6)]
    said += list(MM.TITLES.values()) + [MM.SHEET_STATICS, MM.SHEET_DIRECTED, MM.SHEET_DIRECTOR_LINE,
                                        MM.NO_TANDEM_LIMIT, MM.NO_PLUMB_LIMIT, MM.NO_APART_LIMIT]
    load = MM.Load("Slab", 10000.0, (0, 0, 1))
    a, b = crane("A", place=(-10, 0)), crane("B", place=(10, 0))
    for make in (lambda: MM.Lift("x", load, [a, b], [MM.Hold("A", (-1, 0, 2), 3.0)]),
                 lambda: MM.Lift("x", load, [a, a], [MM.Hold("A", (-1, 0, 2), 3.0)]),
                 lambda: MM.Lift("x", load, [a], [MM.Hold("Z", (-1, 0, 2), 3.0)]),
                 lambda: MM.Lift("x", MM.Load("Slab", 0.0, (0, 0, 1)), [a], [MM.Hold("A", (-1, 0, 2), 3.0)]),
                 lambda: MM.Lift("x", load, [a], [MM.Hold("A", (-1, 0, 2), 0.0)]),
                 lambda: MM.propose(beam(), up_over_down(dy=70.0)),
                 lambda: MM.propose(beam(), []),
                 lambda: MM.upend_poses(beam(), "West", "West"),
                 lambda: MM.apex([(0, 0, 0), (9, 0, 0)], [1.0, 1.0]),
                 lambda: a.hook_to((90.0, 0.0, 3.0), a.start),
                 lambda: MM.planar_hang(1.0, (0, 0), (-2, 0), 5.0, (-20.0, 10.0), (2, 0), 5.0, (20.0, 10.0), 0.0)):
        with pytest.raises(MM.LiftError) as e:
            make()
        said.append(str(e.value))
    said = [s for s in said if s]
    assert len(said) > 400
    assert forbidden(said) == []
    assert forbidden(["This lift is SAFE."]) and forbidden(["ok to lift"])      # the check itself bites
