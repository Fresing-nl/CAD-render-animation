"""Task 0609: multi-crane lifts, the core (core/lifting_multi.py) – shares, the hang across hooks, the rows a
multi-crane lift adds, events, the worst moment, propose from the load's poses, the two recipes; and the small
additions to core/lifting_hang.py (start pose, push-only supports, words for several hooks) and core/lead_motions.py
(a Sequence's events kept in data, stops at the events). Study 0573's numbers are the reference: a 20 t, 24 m column
upended by a CC-300 on its trunnions and an AT-100 on its tail lug."""

import math
import os

import numpy as np
import pytest

from fresing_render.core import lead_motions as LM
from fresing_render.core import lifting as L
from fresing_render.core import lifting_hang as LH
from fresing_render.core import lifting_multi as MM

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data", "lifting")


def crane(key, item, place, limit=None, by="", **plan):
    c = MM.Crane.from_item(key, os.path.join(LIB, item), place=place, limit=limit, limit_by=by)
    for k, v in plan.items():
        setattr(c.plan, k, v)
    return c


def column(limit=0.75, by="J. Smit", **kw):
    """Study 0573's upending: Column C-24 on two saddles, Crane 1 (CC-300) on its trunnions, Crane 2 (AT-100) on its
    tail lug; it ends standing on its base."""
    load = MM.Load("Column C-24", 20000.0, (12.0, 0.0, 1.8), stands_on="saddles", supports=[
        MM.Support((4.0, 0.0, 0.3), "saddle 1"), MM.Support((20.0, 0.0, 0.3), "saddle 2"),
        MM.Support((0.0, 0.0, 0.3), "base edge 1", at="end"), MM.Support((0.0, 0.0, 2.7), "base edge 2", at="end")])
    c1 = crane("Crane 1", "CC-300", (24.0, -14.0), limit, by, allowable_pa=400e3)
    c2 = crane("Crane 2", "AT-100", (4.5, -11.0), limit, by, allowable_pa=300e3, mat=(1.5, 1.5))
    holds = [MM.Hold("Crane 1", (22.5, 1.3, 1.5), 6.0, "trunnion L"),
             MM.Hold("Crane 1", (22.5, -1.3, 1.5), 6.0, "trunnion R"),
             MM.Hold("Crane 2", (0.0, 0.0, 2.4), 4.0, "tail lug")]
    return MM.Lift("Upend Column C-24", load, [c1, c2], holds, **kw)


def upend(lift, **kw):
    return MM.upend_poses(lift, "Crane 1", "Crane 2", move=-14.5, lift_off=0.5, set_down=1.2, foot=(0.0, 0.0, 1.5),
                          **kw)


@pytest.fixture(scope="module")
def study():
    """The study's lift as it built it: 16 even keys in the upending, the tail hook lowered 2.0 m."""
    lift = column()
    pr = MM.propose(lift, upend(lift), keys=16, lower={"Crane 2": 2.0})
    return lift, pr, lift.check()


@pytest.fixture(scope="module")
def proposed():
    """The same lift as the app proposes it: keys by the rope's angle, the tail hook's lowering found."""
    lift = column(plumb_limit=2.0, plumb_by="J. Smit", apart_m=3.05, apart_by="J. Smit")
    pr = MM.propose(lift, upend(lift))
    return lift, pr


def tonnes(kg):
    return kg / 1000.0


def all_words(lift, moments=(), checked=None):
    out = list(lift.sheet_words()) + [e.name for e in lift.events] + [e.data.get("text", "") for e in lift.events]
    for m in moments:
        out += [r.words for rows in m.rows.values() for r in rows] + list(m.notes) + list(m.problems)
    if checked is not None:
        out += [r.words for rows in checked.rows.values() for r in rows] + list(checked.notes) + list(checked.problems)
        out += [b.words for b in checked.bands]
    return out


# ---- statics by hand ---------------------------------------------------------------------------------------------

def test_one_hook_takes_all_and_says_when_the_cog_is_not_under_it():
    f, w = MM.plumb_shares(10.0, (0, 0), [(0, 0)])
    assert f == [10.0] and w == ""
    f, w = MM.plumb_shares(10.0, (1.0, 0), [(0, 0)])
    assert f == [10.0] and "turns until its CoG hangs under the hook" in w


def test_two_hooks_follow_the_lever_rule():
    f, w = MM.plumb_shares(20.0, (12.0, 0.0), [(22.5, 0.0), (0.0, 0.0)])
    assert f == pytest.approx([20 * 12 / 22.5, 20 * 10.5 / 22.5]) and w == ""
    assert sum(f) == pytest.approx(20.0)
    # a CoG beside the line: the shares of its foot on the line, and the words say the load turns
    f, w = MM.plumb_shares(20.0, (12.0, 0.4), [(22.5, 0.0), (0.0, 0.0)])
    assert f == pytest.approx([20 * 12 / 22.5, 20 * 10.5 / 22.5]) and "turns about the line" in w
    # outside the two points: one rope would have to push
    f, w = MM.plumb_shares(20.0, (25.0, 0.0), [(22.5, 0.0), (0.0, 0.0)])
    assert min(f) < 0 and "tips" in w


def test_three_hooks_are_three_equations():
    pts = [(-5.0, -2.0), (5.0, -2.0), (1.0, 2.5)]
    f, w = MM.plumb_shares(30.0, (0.0, 0.0), pts)
    assert w == "" and sum(f) == pytest.approx(30.0)
    assert sum(fi * p[0] for fi, p in zip(f, pts)) == pytest.approx(0.0, abs=1e-9)
    assert sum(fi * p[1] for fi, p in zip(f, pts)) == pytest.approx(0.0, abs=1e-9)
    f, w = MM.plumb_shares(30.0, (0.0, 0.0), [(-5, 0), (0, 0), (5, 0)])
    assert f is None and "Three hooks on one line" in w


def test_four_hooks_are_refused_in_words():
    f, w = MM.plumb_shares(40.0, (0, 0), [(-1, -1), (1, -1), (1, 1), (-1, 1)])
    assert f is None
    assert w == ("With 4 hooks the shares depend on how stiff the ropes and the load are – statics cannot say. "
                 "Use a spreader or equaliser, or ask the engineer.")
    assert MM.refused_words(5).startswith("With 5 hooks")


def test_the_upending_hand_form_and_the_handover_angle():
    """a = 10.5 m, b = 12 m, tail lug 0.9 m and CoG 0.3 m off the axis: lying 10.67 / 9.33 t; the tail's share is 0
    where the main hook is over the CoG – past 90°."""
    m, t = MM.upend_shares(20.0, 10.5, 12.0, 0.9, 0.3, 0.0)
    assert (m, t) == pytest.approx((10.6667, 9.3333), abs=1e-4)
    th = MM.handover_angle(10.5, 0.3)
    assert th == pytest.approx(91.6366, abs=1e-4)
    assert MM.upend_shares(20.0, 10.5, 12.0, 0.9, 0.3, th)[1] == pytest.approx(0.0, abs=1e-9)
    assert MM.handover_angle(10.5, 0.0) == pytest.approx(90.0)
    for deg in (0.0, 30.0, 60.0, 85.0):                    # the hand form is the lever rule
        r = math.radians(deg)
        xa, xg, xb = 10.5 * math.cos(r), -0.3 * math.sin(r), -12 * math.cos(r) - 0.9 * math.sin(r)
        f, _w = MM.plumb_shares(20.0, (xg, 0.0), [(xa, 0.0), (xb, 0.0)])
        assert MM.upend_shares(20.0, 10.5, 12.0, 0.9, 0.3, deg) == pytest.approx(tuple(f))


def test_the_planar_hang_gives_the_hand_form_with_plumb_ropes():
    for deg in (0.0, 20.0, 45.0, 70.0, 88.0):
        r = math.radians(deg)
        rot = lambda p: (math.cos(r) * p[0] - math.sin(r) * p[1], math.sin(r) * p[0] + math.cos(r) * p[1])  # noqa
        A, B = rot((10.5, -0.3)), rot((-12.0, 0.6))        # the lugs round the CoG, the load turned by deg
        pl = MM.planar_hang(20.0, (0, 0), (10.5, -0.3), 6.0, (A[0], A[1] + 6.0), (-12.0, 0.6), 4.0,
                            (B[0], B[1] + 4.0), guess_deg=deg)
        assert pl.theta == pytest.approx(deg, abs=1e-3)
        want = MM.upend_shares(20.0, 10.5, 12.0, 0.9, 0.3, deg)
        assert (pl.share_a, pl.share_b) == pytest.approx(want, abs=2e-3)
        assert pl.angle_a < 0.01 and pl.angle_b < 0.01 and pl.taut_a and pl.taut_b


def test_the_planar_hang_lets_a_rope_go_slack():
    """Hook b lowered by a metre: the load hangs under hook a alone (its CoG below its lug), rope b slack."""
    pl = MM.planar_hang(20.0, (0, 0), (0.0, 1.0), 6.0, (0.0, 7.0), (-3.0, 0.0), 4.0, (-3.0, 3.0), guess_deg=0.0)
    assert pl.taut_a and not pl.taut_b
    assert pl.share_a == pytest.approx(20.0, abs=1e-3) and pl.share_b == 0.0


def test_the_planar_hang_on_supports_ramps_from_nothing():
    """A beam on two supports that give 5 cm, both hooks rising together: the hooks' share grows evenly from 0 to the
    whole weight over those 5 cm, in the proportion of the lever rule."""
    # the supports' points lie at -0.5 as the beam rests; their free surface is 5 cm higher; the CoG 2 m from one,
    # 3 m from the other: they carry 60 % and 40 %
    sup = [((-2.0, -0.5), -0.45, 0.6 / 0.05), ((3.0, -0.5), -0.45, 0.4 / 0.05)]
    got = []
    for rise in (0.0, 0.01, 0.025, 0.04, 0.05, 0.08):
        pl = MM.planar_hang(10.0, (0, 0), (-4.0, 0.5), 5.0, (-4.0, 5.5 + rise), (4.0, 0.5), 5.0, (4.0, 5.5 + rise),
                            guess_deg=0.0, supports=sup, x_ref=0.0)
        got.append((rise, pl.share_a + pl.share_b, pl.resting))
        assert pl.share_a + pl.share_b + pl.resting == pytest.approx(10.0, abs=1e-3)
        if pl.share_a > 1e-6:
            assert pl.share_a == pytest.approx(pl.share_b, rel=1e-3)                # the CoG in the middle of the hooks
    assert [round(g[1], 2) for g in got] == [0.0, 2.0, 5.0, 8.0, 10.0, 10.0]
    assert got[0][2] == pytest.approx(10.0, abs=1e-6) and got[-1][2] == 0.0


def test_the_distance_between_two_segments():
    assert MM.seg_dist((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)) == pytest.approx(1.0)
    assert MM.seg_dist((0, 0, 0), (2, 0, 0), (1, -1, 1), (1, 1, 1)) == pytest.approx(1.0)     # crossing, 1 m apart
    assert MM.seg_dist((0, 0, 0), (1, 0, 0), (3, 0, 0), (4, 0, 0)) == pytest.approx(2.0)      # end to end
    assert MM.seg_dist((0, 0, 0), (0, 0, 0), (3, 4, 0), (3, 4, 0)) == pytest.approx(5.0)      # two points


def test_the_apex_over_one_two_and_three_lift_points():
    assert MM.apex([(1, 2, 3)], [4.0]) == pytest.approx((1, 2, 7))
    assert MM.apex([(0, 1.3, 0), (0, -1.3, 0)], [6.0, 6.0]) == pytest.approx((0, 0, math.sqrt(36 - 1.69)))
    h = MM.apex([(2, 0, 0), (-1, 1.5, 0), (-1, -1.5, 0)], [5.0, 5.0, 5.0])
    for p in ((2, 0, 0), (-1, 1.5, 0), (-1, -1.5, 0)):
        assert np.linalg.norm(h - np.array(p)) == pytest.approx(5.0, abs=1e-9)
    assert h[2] > 0
    with pytest.raises(MM.LiftError, match="cannot meet"):
        MM.apex([(0, 0, 0), (10, 0, 0)], [2.0, 2.0])


# ---- the additions to the hang solver ---------------------------------------------------------------------------

def test_a_start_pose_gives_the_same_hang_and_one_hook_results_stay():
    pts, lens = [(0, 0, 0), (4, 0, 0)], [math.hypot(1.5, 3.0), math.hypot(2.5, 3.0)]
    a = LH.single(10000.0, (1.5, 0.0, -0.5), pts, lens, (1.5, 0.0, 3.0))
    legs = [LH.Leg("A", None, (0, np.array(pts[0], float)), lens[0]), LH.Leg("B", None, (0, np.array(pts[1], float)),
                                                                            lens[1])]
    start = MM.shift(0.3, 0.1, -0.2) @ MM.turn((0, 1, 0), 8.0)
    b = LH.solve([LH.Body(10000.0, (1.5, 0.0, -0.5), "load")], legs, (1.5, 0.0, 3.0), start=[start])
    for x, y in zip(a.legs, b.legs):
        assert y.force == pytest.approx(x.force, rel=1e-6)
    assert a.residual == 0.0 and not a.supports                       # the old result has nothing new in it
    assert a.notes == b.notes and a.problems == b.problems
    with pytest.raises(ValueError, match="they must be as many"):
        LH.solve([LH.Body(1.0, (0, 0, 0), "load")], legs, start=[])


def test_a_support_only_pushes():
    """A load under two fixed hooks, on two supports. Ropes with slack: the supports carry it all; hooks raised until
    the load is clear: the supports carry nothing (they never pull it down)."""
    body = [LH.Body(1000.0, (0.0, 0.0, 0.5), "load")]

    def run(hook_z):
        legs = [LH.Leg("a", LH.fixed((-2, 0, hook_z)), (0, np.array((-2.0, 0, 1.0))), 3.0),
                LH.Leg("b", LH.fixed((2, 0, hook_z)), (0, np.array((2.0, 0, 1.0))), 3.0)]
        sup = [LH.Support(f"s{i}", (0, np.array(p, float)), 0.05, 0.25 / 0.05)
               for i, p in enumerate([(-1, -1, 0), (1, -1, 0), (-1, 1, 0), (1, 1, 0)])]
        return LH.solve(body, legs, hook=(0, 0, hook_z), start=[np.eye(4)], supports=sup, several_hooks=True)
    low = run(3.9)                                                   # 10 cm of slack in each rope
    assert sum(s.force for s in low.supports) == pytest.approx(1000 * L.G, rel=1e-6)
    assert all(not lg.taut for lg in low.legs) and "slack" in " ".join(low.notes)
    assert not low.problems                                          # nothing about steadiness while it rests
    mid = run(4.025)                                                 # the ropes hold it half way up the supports' give
    assert sum(s.force for s in mid.supports) == pytest.approx(500 * L.G, rel=2e-3)
    assert sum(lg.force for lg in mid.legs) == pytest.approx(500 * L.G, rel=2e-3)
    high = run(4.5)
    assert sum(s.force for s in high.supports) == 0.0
    assert sum(lg.force for lg in high.legs) == pytest.approx(1000 * L.G, rel=1e-6)
    assert all(s.sunk == 0.0 for s in high.supports)
    with pytest.raises(ValueError, match="stiffness must be above 0"):
        LH.solve(body, [LH.Leg("a", LH.fixed((0, 0, 4)), (0, np.array((0.0, 0, 1.0))), 3.0)],
                 supports=[LH.Support("s", (0, np.zeros(3)), 0.0, 0.0)])


def test_the_words_for_a_load_between_several_hooks():
    """A beam tilted between two hooks at different heights: nothing about "hangs tilted" or the middle of its lift
    points; a CoG above the line between the lift points is not steady – said for several hooks in its own words."""
    def run(cog_z):
        legs = [LH.Leg("a", LH.fixed((-3, 0, 6.0)), (0, np.array((-3.0, 0, 0.0))), 4.0),
                LH.Leg("b", LH.fixed((3, 0, 4.5)), (0, np.array((3.0, 0, 0.0))), 4.0)]
        return LH.solve([LH.Body(5000.0, (0.0, 0.0, cog_z), "beam")], legs, hook=(0, 0, 5), start=[np.eye(4)],
                        several_hooks=True)
    h = run(-0.4)
    assert h.tilts[0] > 5 and h.stable and not h.problems
    assert not any("tilted" in n or "middle of its lift points" in n for n in h.notes)
    top = run(0.8)
    assert top.problems and "not steady between its hooks" in top.problems[0]


# ---- the additions to lead motions ------------------------------------------------------------------------------

def test_a_sequences_events_are_kept_in_data_both_ways():
    seq = LM.Sequence("Upend", [LM.ChildRow(("Crane 1", "Lift off"), 0.0, 10.0)],
                      [LM.Event(2.0, "Off the saddles", {"id": "off"}), LM.Event(85.0, "Handed over to Crane 1")], 60.0)
    d = LM.to_data(seq)
    assert d["events"] == [{"at": 2.0, "name": "Off the saddles", "data": {"id": "off"}},
                           {"at": 85.0, "name": "Handed over to Crane 1"}]
    back = LM.from_data(d)
    assert isinstance(back, LM.Sequence) and back.seconds == 60.0
    assert [(e.at, e.name, e.data) for e in back.events] == [(2.0, "Off the saddles", {"id": "off"}),
                                                             (85.0, "Handed over to Crane 1", {})]
    assert LM.to_data(back) == d
    import json
    assert json.loads(json.dumps(d)) == d


def test_data_without_events_reads_as_before():
    lm = LM.LeadMotion("Boom up", [LM.Row("Luff", 0.0, 1.0)], 4.0)
    d = LM.to_data(lm)
    assert "events" not in d
    back = LM.from_data(d)
    assert type(back) is LM.LeadMotion and LM.to_data(back) == d
    assert "events" not in LM.to_data(LM.Sequence("Empty", [], [], 10.0))


def test_stops_at_the_events():
    seq = LM.Sequence("Upend", [], [LM.Event(85.0, "Handed over to Crane 1"), LM.Event(2.0, "Off the saddles"),
                                    LM.Event(99.8, "Set down")], 60.0)
    assert [(s.name, s.at) for s in LM.stops_at_events(seq)] == [
        ("Start", 0.0), ("Off the saddles", 2.0), ("Handed over to Crane 1", 85.0), ("Set down", 99.8)]
    assert [s.name for s in LM.stops_at_events(seq, ends=False)] == ["Off the saddles", "Handed over to Crane 1",
                                                                    "Set down"]
    twice = LM.Sequence("x", [], [LM.Event(20.0, "Set down"), LM.Event(60.0, "Set down")], 10.0)
    assert [s.name for s in LM.stops_at_events(twice)] == ["Start", "Set down", "Set down (2)", "End"]
    assert [s.name for s in LM.stops_at_events(LM.LeadMotion("plain", [], 4.0))] == ["Start", "End"]


# ---- the study's numbers on the core ----------------------------------------------------------------------------

def test_the_shares_at_lift_off_are_the_studys(study):
    lift, _pr, _ck = study
    m = lift.moment(10.0)
    assert tonnes(m.share["Crane 1"]) == pytest.approx(10.67, abs=0.005)
    assert tonnes(m.share["Crane 2"]) == pytest.approx(9.33, abs=0.005)
    assert m.resting == 0.0 and m.method == "planar"
    assert m.plan_share["Crane 1"] == pytest.approx(m.share["Crane 1"], rel=1e-3)
    x = lift.moment(10.0, exact=True)                                # the 3-D hang says the same
    assert x.method == "3-D" and not x.problems
    assert x.share["Crane 1"] == pytest.approx(m.share["Crane 1"], rel=1e-4)


def test_the_shares_ramp_up_from_nothing_while_the_load_leaves_its_saddles(study):
    lift, _pr, ck = study
    m0 = lift.moment(0.0)
    assert m0.share == {"Crane 1": pytest.approx(0.0, abs=1.0), "Crane 2": pytest.approx(0.0, abs=1.0)}
    assert m0.resting == pytest.approx(20000.0, abs=1.0)
    off = next(e for e in ck.events if e.data["id"] == "off")
    assert off.name == "Off the saddles" and 1.0 < off.at < 3.0
    last = -1.0
    for i in range(0, 21):
        p = off.at * i / 20.0
        m = lift.moment(p)
        tot = m.share["Crane 1"] + m.share["Crane 2"]
        assert tot >= last - 1e-6                                    # it only grows
        assert tot + m.resting == pytest.approx(20000.0, abs=2.0)
        if tot > 100.0:                                              # in the lever rule's proportion all the way
            assert m.share["Crane 1"] / tot == pytest.approx(10.6667 / 20.0, abs=2e-3)
        last = tot
    assert last == pytest.approx(20000.0, abs=150.0)                 # the event's place is given to 0.01 %
    assert lift.moment(off.at + 0.5).resting == 0.0
    x = lift.moment(off.at / 2.0, exact=True)                        # the 3-D hang agrees on the ramp
    y = lift.moment(off.at / 2.0)
    assert x.share["Crane 1"] == pytest.approx(y.share["Crane 1"], abs=20.0) and not x.problems


def test_the_handover_is_found_where_the_study_found_it(study):
    lift, _pr, ck = study
    names = [e.name for e in ck.events]
    assert names == ["Off the saddles", "Handed over to Crane 1", "Crane 2's rope slack", "Set down"]
    hand = ck.events[1]
    assert hand.at == pytest.approx(84.99, abs=0.03) and hand.data["id"] == "handover:Crane 2"
    assert lift.seq.events == ck.events                              # the Sequence carries them
    m = lift.moment(88.0)
    assert m.share["Crane 2"] == 0.0 and tonnes(m.share["Crane 1"]) == pytest.approx(20.0, abs=1e-3)
    assert m.tilt == pytest.approx(MM.handover_angle(10.5, 0.3), abs=0.05)
    down = ck.events[3]
    assert 97.0 < down.at < 100.0 and lift.moment(100.0).resting == pytest.approx(20000.0, abs=5.0)


def test_each_cranes_worst_moment_is_the_studys(study):
    lift, _pr, ck = study
    c1 = next(r for r in ck.rows["Crane 1"] if r.id == "C1")
    c2 = next(r for r in ck.rows["Crane 2"] if r.id == "C1")
    # by hand (task 0833e): the study's 58 % was (20 + 3.2) t with the CC-300's old block; its block for 22 falls weighs
    # 4.5 t: 0.58 x (20 + 4.5) / (20 + 3.2) = 0.6125
    assert c1.use == pytest.approx(0.6125, abs=0.006) and 84.9 <= c1.t <= 90.1     # alone, after the hand-over
    assert c2.use == pytest.approx(0.63, abs=0.006) and 10.0 < c2.t < 60.0       # while it follows in
    assert ck.rows["Crane 1"][0].id == "C1" and ck.rows["Crane 1"][1].id == MM.TANDEM
    assert not ck.problems
    assert ck.seconds < 30.0 and ck.moments > 150


def test_the_ropes_stay_within_a_degree(study, proposed):
    for lift, pr, *_ in (study, proposed):
        assert pr.rope_deg <= 1.0
        worst = 0.0
        for i in range(0, 201):
            m = lift.moment(i / 2.0)
            worst = max(worst, max(m.angle.values()))
        assert worst <= 1.0, worst
    assert 0.5 < study[1].rope_deg < 1.0                             # 16 keys: 0.8° in the study


def test_the_proposal_places_keys_by_the_ropes_angle_not_by_a_count(proposed):
    lift, pr = proposed
    ks = pr.keys
    assert list(ks) == ["Lift off", "Upend", "Release the tail", "Set down"]
    assert ks["Lift off"] == [0.0, 10.0] and ks["Release the tail"] == [85.0, 90.0] and ks["Set down"] == [90.0, 100.0]
    assert ks["Upend"][0] == 10.0 and ks["Upend"][-1] == 85.0 and 6 <= len(ks["Upend"]) <= 40
    loose = column()
    few = MM.propose(loose, upend(loose), tol_deg=3.0)
    assert len(few.keys["Upend"]) <= len(ks["Upend"])                # a looser angle never needs more keys …
    tight = column()
    many = MM.propose(tight, upend(tight), tol_deg=0.3)
    assert len(many.keys["Upend"]) > len(ks["Upend"]) and many.rope_deg <= 0.3      # … a tighter one more
    # … and between the keys every hook stays near where the plan has it (a way round something is kept)
    for p in np.linspace(10.0, 85.0, 31):
        m = loose.moment(float(p))
        for k in ("Crane 1", "Crane 2"):
            assert np.linalg.norm(m.hooks[k] - loose.plan.hook(k, float(p))) <= MM.PLACE_TOL + 0.02
    assert pr.lowered["Crane 2"] >= 1.2 + MM.SLACK_MARGIN            # further than the set-down that follows
    # each crane got its own lead motions, one per phase, and the master slider runs them
    assert list(pr.machines["Crane 1"]) == ["Lift off", "Upend", "Set down"]
    assert list(pr.machines["Crane 2"]) == ["Lift off", "Follow in", "Release"]
    assert [(r.child, r.start, r.end) for r in pr.seq.rows] == [
        (("Crane 1", "Lift off"), 0.0, 10.0), (("Crane 2", "Lift off"), 0.0, 10.0),
        (("Crane 1", "Upend"), 10.0, 85.0), (("Crane 2", "Follow in"), 10.0, 85.0),
        (("Crane 2", "Release"), 85.0, 90.0), (("Crane 1", "Set down"), 90.0, 100.0)]
    assert LM.overlaps(pr.seq, lift.look) == []
    # the hooks are where the plan wants them at the keys
    for p in ks["Upend"][::3] + [0.0, 100.0]:
        hooks = lift.hooks(lift.joint_values(p))
        for k in ("Crane 1", "Crane 2"):
            assert hooks[k] == pytest.approx(lift.plan.hook(k, p), abs=2e-3)


def test_the_hand_over_band_and_its_words(study):
    lift, _pr, ck = study
    assert len(ck.bands) == 1
    b = ck.bands[0]
    assert 65.0 < b.start < 78.0 and 83.0 <= b.end <= 85.0 and b.most_kg > 1000.0
    assert b.words.startswith(f"Between {b.start:.0f} % and {b.end:.0f} % of the slider a few centimetres move tonnes")
    assert b.words.endswith("Crane 2 lets go at 85 %.")
    assert b.words in ck.notes
    assert lift.moment(30.0).per_10cm < MM.BAND_KG < lift.moment(80.0).per_10cm
    # the number is real: move the main hook 10 cm towards the tail hook and hang again
    m = lift.moment(80.0)
    hooks = {k: np.array(v) for k, v in m.hooks.items()}
    d = hooks["Crane 2"] - hooks["Crane 1"]
    d[2] = 0.0
    hooks["Crane 1"] = hooks["Crane 1"] + 0.1 * d / np.linalg.norm(d)
    pl, _M, _near = lift.planar(hooks, ref=lift.plan.pose(80.0))
    assert abs(pl.share_a - m.share["Crane 1"]) == pytest.approx(m.per_10cm, rel=0.25)


def test_events_can_be_renamed_and_the_name_stays(study):
    lift = column()
    MM.propose(lift, upend(lift), keys=8)
    ev = lift.find_events(exact=False)
    assert [e.data["id"] for e in ev] == ["off", "handover:Crane 2", "slack:Crane 2", "down"]
    lift.rename("handover:Crane 2", "Tail free")
    assert lift.events[1].name == "Tail free"
    again = lift.find_events(exact=False)                            # found again: the user's name is put on
    assert [e.name for e in again] == ["Off the saddles", "Tail free", "Crane 2's rope slack", "Set down"]
    assert [s.name for s in lift.stops()] == ["Start", "Off the saddles", "Tail free", "Crane 2's rope slack",
                                              "Set down"]
    back = LM.from_data(LM.to_data(lift.seq))
    assert [(e.at, e.name, e.data["id"]) for e in back.events] == [(e.at, e.name, e.data["id"]) for e in again]


# ---- the rows of a multi-crane lift --------------------------------------------------------------------------------

def test_no_tandem_limit_is_amber_and_says_so():
    lift = column(limit=None)
    MM.propose(lift, upend(lift), keys=8)
    m = lift.moment(50.0)
    for k in ("Crane 1", "Crane 2"):
        r = m.row(k, MM.TANDEM)
        assert r.status == L.AMBER and r.use is None and r.limit == "no limit entered"
        assert "no tandem limit entered" in r.words and r.words.endswith("– amber.") and r.words.startswith(k)
        assert m.row(k, "C1").status == L.OK                         # the crane's own check is not touched
    assert m.status == L.AMBER
    assert "no limit entered for Crane 1" in lift.sheet_words()[0]


def test_above_the_tandem_limit_is_red_and_within_it_green():
    lift = column()
    lift.by["Crane 2"].limit, lift.by["Crane 2"].limit_by = 0.50, "A. de Vries"
    MM.propose(lift, upend(lift), keys=8)
    m = lift.moment(40.0)
    r1, r2 = m.row("Crane 1", MM.TANDEM), m.row("Crane 2", MM.TANDEM)
    use2 = m.row("Crane 2", "C1").use
    assert use2 > 0.50 and r2.status == L.RED and r2.use == pytest.approx(use2 / 0.50)
    assert "above the tandem limit of 50 % entered by A. de Vries – red." in r2.words
    assert f"{use2 * 100:.0f} % of its chart with its share of" in r2.words
    assert r1.status == L.OK and "within the tandem limit of 75 % entered by J. Smit – green." in r1.words
    assert r1.limit == "75 % of its chart, entered by J. Smit"
    assert m.status == L.RED
    words = lift.sheet_words()
    assert words[0] == ("Shares from statics with ropes as the plan places them; the limit per crane: 75 % for "
                        "Crane 1, entered by J. Smit; 50 % for Crane 2, entered by A. de Vries.")
    ck = lift.check(exact=False)
    assert any("above the tandem limit of 50 %" in p and "of the slider" in p for p in ck.problems)


def test_the_sheet_words(study):
    lift, _pr, _ck = study
    assert lift.sheet_words() == [
        "Shares from statics with ropes as the plan places them; the limit per crane (75 % of its chart) entered by "
        "J. Smit.",
        "A multi-crane lift is a planned, directed lift: name the person who directs it.",
        "Lift directed by: ____"]


def test_the_rope_off_plumb_row():
    lift = column()
    MM.propose(lift, upend(lift), keys=2)                            # two keys only: the ropes go well off plumb
    worst = max((lift.moment(p) for p in range(15, 85, 5)), key=lambda m: max(m.angle.values()))
    k = max(worst.angle, key=worst.angle.get)
    assert worst.angle[k] > 2.0
    r = worst.row(k, MM.PLUMB)
    assert r.status == L.AMBER and "no limit entered for the rope's angle – amber." in r.words
    assert f"{k}'s hoist rope pulls {worst.angle[k]:.1f}° off plumb" in r.words
    lift.plumb_limit, lift.plumb_by = 2.0, "J. Smit"
    r = lift.moment(worst.p).row(k, MM.PLUMB)
    assert r.status == L.RED and r.use == pytest.approx(worst.angle[k] / 2.0, rel=1e-6)
    assert "above the limit of 2° entered by J. Smit – red." in r.words
    r = lift.moment(10.0).row(k, MM.PLUMB)
    assert r.status == L.OK and "within the limit of 2° entered by J. Smit – green." in r.words
    r = lift.moment(95.0).row("Crane 2", MM.PLUMB)
    assert r.status == L.OK and r.words.startswith("Crane 2's rope is slack")


def test_the_distance_between_the_cranes_row(proposed):
    lift, _pr = proposed
    m = lift.moment(50.0)
    ap = m.apart["Crane 1"]
    assert ap is m.apart["Crane 2"] or ap.m == m.apart["Crane 2"].m
    # the number is the least distance over the cranes' centre lines
    segs = {k: lift.by[k].segments(m.values[k]) for k in m.values}
    least = min(MM.seg_dist(a[1], a[2], b[1], b[2]) for a in segs["Crane 1"] for b in segs["Crane 2"])
    assert ap.m == pytest.approx(least) and {ap.part_a, ap.part_b} <= {"boom", "jib", "rope", "hook block"}
    r = m.row("Crane 1", MM.APART)
    assert r.status == L.OK and r.value == f"{ap.m:.2f} m" and "3.05 m needed, entered by J. Smit" in r.words
    old = lift.apart_m
    try:
        lift.apart_m = ap.m + 1.0                                    # they must keep more than they do: red
        r = lift.moment(50.0).row("Crane 2", MM.APART)
        assert r.status == L.RED and r.use > 1.0 and "red" in r.words
        lift.apart_m = ap.m * 0.9                                    # just enough: amber below the amber distance
        r = lift.moment(50.0).row("Crane 2", MM.APART)
        assert r.status == L.AMBER and "amber below" in r.words
        lift.apart_m = None
        r = lift.moment(50.0).row("Crane 2", MM.APART)
        assert r.status == L.AMBER and "no distance entered that the cranes must keep – amber." in r.words
    finally:
        lift.apart_m = old


def test_each_crane_is_checked_with_its_share(study):
    lift, _pr, _ck = study
    m = lift.moment(50.0)
    for k in ("Crane 1", "Crane 2"):
        c = lift.by[k]
        ro = c.readout(m.values[k], m.share[k])
        assert m.row(k, "C1").use == pytest.approx(ro.use, rel=1e-6)
        ids = [r.id for r in m.rows[k]]
        assert ids[:4] == ["C1", MM.TANDEM, MM.PLUMB, MM.APART]
    assert m.row("Crane 1", "C6") is not None and m.row("Crane 2", "C5") is not None      # tracks / outriggers


def test_never_a_forbidden_word(study, proposed):
    lift, _pr, ck = study
    words = all_words(lift, [lift.moment(p) for p in (0, 1, 10, 50, 84, 88, 95, 100)], ck)
    words += all_words(proposed[0], [proposed[0].moment(p, exact=True) for p in (0, 50, 100)])
    words += [MM.refused_words(4), MM.NO_TANDEM_LIMIT, MM.NO_PLUMB_LIMIT, MM.NO_APART_LIMIT]
    assert len(words) > 150
    for w in words:
        low = w.lower()
        for bad in L.FORBIDDEN_WORDS:
            assert bad.lower() not in low.replace("unsafe", ""), (bad, w)


# ---- refusals ----------------------------------------------------------------------------------------------------

def test_four_cranes_are_refused_with_the_sentence():
    load = MM.Load("Slab", 40000.0, (0.0, 0.0, 0.5))
    cs = [crane(f"Crane {i + 1}", "AT-100", p) for i, p in enumerate([(-12, -12), (12, -12), (12, 12), (-12, 12)])]
    holds = [MM.Hold(c.key, p, 5.0) for c, p in zip(cs, [(-3, -3, 1), (3, -3, 1), (3, 3, 1), (-3, 3, 1)])]
    with pytest.raises(MM.LiftError) as e:
        MM.Lift("Four cranes", load, cs, holds)
    assert str(e.value) == ("With 4 hooks the shares depend on how stiff the ropes and the load are – statics cannot "
                            "say. Use a spreader or equaliser, or ask the engineer.")


def test_a_lift_that_cannot_be_is_refused_in_words():
    load = MM.Load("Beam", 5000.0, (0.0, 0.0, 0.5))
    a, b = crane("Crane 1", "AT-100", (-8, -10)), crane("Crane 2", "AT-100", (8, -10))
    with pytest.raises(MM.LiftError, match="holds no lift point"):
        MM.Lift("x", load, [a, b], [MM.Hold("Crane 1", (-3, 0, 1), 4.0)])
    with pytest.raises(MM.LiftError, match="not a crane of this lift"):
        MM.Lift("x", load, [a], [MM.Hold("Crane 9", (-3, 0, 1), 4.0)])
    with pytest.raises(MM.LiftError, match="has no mass"):
        MM.Lift("x", MM.Load("Beam", 0.0, (0, 0, 0)), [a], [MM.Hold("Crane 1", (0, 0, 1), 4.0)])
    with pytest.raises(MM.LiftError, match="the same name"):
        MM.Lift("x", load, [a, crane("Crane 1", "AT-100", (8, -10))], [MM.Hold("Crane 1", (0, 0, 1), 4.0)])
    far = MM.Lift("Far", load, [a, b], [MM.Hold("Crane 1", (-3, 0, 1), 4.0), MM.Hold("Crane 2", (3, 0, 1), 4.0)])
    with pytest.raises(MM.LiftError) as e:                           # 200 m away: no crane reaches
        MM.propose(far, [MM.Pose("Lift", MM.shift(0, 0, 1.0)), MM.Pose("Travel", MM.shift(0, 200.0, 1.0))])
    assert "cannot put its hook at" in str(e.value) and "In “Travel”" in str(e.value)
    assert far.plan is None and far.seq.rows == []                   # nothing half taken over


# ---- the set-down trap -------------------------------------------------------------------------------------------

def test_a_tail_crane_that_catches_the_load_again_is_a_red_row():
    """The tail hook lowered only 0.5 m, then the main crane sets the column down 1.2 m: the tail rope comes tight
    again and takes most of the load – a red row in words. The proposal lowers it further than the set-down."""
    lift = column()
    pr = MM.propose(lift, upend(lift), keys=8, lower={"Crane 2": 0.5})
    assert pr.lowered == {"Crane 2": 0.5}
    ck = lift.check(exact=False)
    assert lift.moment(89.0).row("Crane 2", MM.LETGO) is None        # not yet let go
    assert lift.moment(91.0).row("Crane 2", MM.LETGO).status == L.OK
    m = lift.moment(97.0)
    r = m.row("Crane 2", MM.LETGO)
    assert m.share["Crane 2"] > 5000.0 and r.status == L.RED
    assert r.words == (f"Crane 2 takes {m.share['Crane 2'] / 1000:.2f} t of the load again after it let go: lower its "
                       "hook further before the load is set down – red.")
    assert any("takes" in p and "again after it let go" in p for p in ck.problems)
    worst = next(x for x in ck.rows["Crane 2"] if x.id == MM.LETGO)
    assert worst.status == L.RED and worst.t > 90.0
    good = column()
    pr2 = MM.propose(good, upend(good), keys=8)
    assert pr2.lowered["Crane 2"] > 1.2
    for p in (91.0, 95.0, 97.0, 100.0):
        r = good.moment(p).row("Crane 2", MM.LETGO)
        assert r.status == L.OK and r.words == "Crane 2 has let go and carries nothing – green."


# ---- three cranes ---------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def three():
    corners = [(x, y, 0.0) for x in (-5, 5) for y in (-2.5, 2.5)]
    load = MM.Load("Deck module", 30000.0, (0.0, 0.0, 1.0),
                   supports=[MM.Support(c) for c in corners] + [MM.Support(c, at="end") for c in corners])
    cs = [crane("Crane A", "CC-300", (-6.0, -16.0), 0.75, "J. Smit"), crane("Crane B", "AT-100", (9.0, -11.0), 0.75,
                                                                             "J. Smit"),
          crane("Crane C", "AT-100", (2.0, 13.0), 0.75, "J. Smit")]
    holds = [MM.Hold("Crane A", (-5.0, -2.0, 2.0), 6.0), MM.Hold("Crane B", (5.0, -2.0, 2.0), 6.0),
             MM.Hold("Crane C", (1.0, 2.5, 2.0), 6.0)]
    lift = MM.Lift("Module on three cranes", load, cs, holds)
    pr = MM.propose(lift, MM.tandem_poses(lift, lift_by=1.0, travel=(2.0, 1.0), turn_deg=10.0))
    return lift, pr


def test_three_cranes_share_by_statics_in_one_sequence(three):
    lift, pr = three
    want, _w = MM.plumb_shares(30000.0, (0.0, 0.0), [(-5.0, -2.0), (5.0, -2.0), (1.0, 2.5)])
    for p in (15.0, 40.0, 85.0):
        m = lift.moment(p)
        assert m.method == "3-D" and not m.problems
        assert [m.share[k] for k in ("Crane A", "Crane B", "Crane C")] == pytest.approx(want, rel=2e-3)
        assert max(m.angle.values()) <= 1.0
        assert m.plan_share["Crane C"] == pytest.approx(want[2], rel=1e-3)
    assert set(pr.machines) == {"Crane A", "Crane B", "Crane C"}
    assert {r.child[0] for r in pr.seq.rows} == {"Crane A", "Crane B", "Crane C"}        # one master slider
    assert list(pr.keys) == ["Lift", "Travel", "Set down"]
    m0, m1 = lift.moment(0.0), lift.moment(100.0)
    assert m0.resting == pytest.approx(30000.0, abs=30.0) and m1.resting == pytest.approx(30000.0, abs=150.0)
    ev = lift.find_events(n=51)
    assert [e.name for e in ev] == ["Off the ground", "Set down"]
    # the load went where the tandem recipe sent it: 2 m, 1 m and turned 10°
    mid = lift.moment(85.0)
    g = mid.poses[0][:3, :3] @ np.array([0.0, 0.0, 1.0]) + mid.poses[0][:3, 3]
    assert g == pytest.approx((2.0, 1.0, 2.0), abs=0.02)
    R = mid.poses[0][:3, :3]
    assert math.degrees(math.atan2(R[1, 0], R[0, 0])) == pytest.approx(10.0, abs=0.2)     # turned in plan …
    assert mid.tilt == pytest.approx(0.0, abs=0.2)                                        # … and hanging level
    apart = mid.apart
    assert set(apart) == {"Crane A", "Crane B", "Crane C"} and all(a.m > 0 for a in apart.values())


# ---- a spreader beam between two cranes -------------------------------------------------------------------------

def test_a_spreader_beam_between_two_cranes():
    """Each crane holds one end of a 2 t beam, a 16 t tank hangs under it on two slings: before the lift each hook
    carries half the beam, once the tank hangs each carries 9 t."""
    feet = [(x, y, 0.0) for x in (-3, 3) for y in (-1, 1)]
    load = MM.Load("Tank", 16000.0, (0.0, 0.0, 1.0), supports=[MM.Support(c) for c in feet])
    beam = LH.Body(2000.0, (0.0, 0.0, 6.0), "spreader beam")
    cs = [crane("Crane 1", "AT-100", (-6.0, -11.0), 0.75, "J. Smit"), crane("Crane 2", "AT-100", (6.0, -11.0), 0.75,
                                                                           "J. Smit")]
    holds = [MM.Hold("Crane 1", (-4.0, 0.0, 6.2), 4.0, body=1), MM.Hold("Crane 2", (4.0, 0.0, 6.2), 4.0, body=1)]
    links = [MM.Link((1, (-3.0, 0.0, 5.8)), (0, (-3.0, 0.0, 2.0)), 3.8, "sling 1"),
             MM.Link((1, (3.0, 0.0, 5.8)), (0, (3.0, 0.0, 2.0)), 3.8, "sling 2")]
    lift = MM.Lift("Tank under a spreader", load, cs, holds, spreaders=[beam], links=links)
    pr = MM.propose(lift, MM.tandem_poses(lift, lift_by=1.0, travel=(0.0, 3.0)))
    assert pr.rope_deg <= 1.0 and not pr.problems
    m = lift.moment(0.0)
    assert m.method == "3-D"
    assert m.share["Crane 1"] == pytest.approx(1000.0, abs=5.0) and m.share["Crane 2"] == pytest.approx(1000.0, abs=5.0)
    assert m.resting == pytest.approx(16000.0, abs=10.0)
    for p in (15.0, 50.0, 85.0):
        m = lift.moment(p)
        assert not m.problems and m.resting == 0.0
        assert m.share["Crane 1"] == pytest.approx(9000.0, rel=2e-3)
        assert m.share["Crane 2"] == pytest.approx(9000.0, rel=2e-3)
        slings = [lg for lg in m.hang.legs if lg.name.startswith("sling")]
        assert [lg.force / L.G for lg in slings] == pytest.approx([8000.0, 8000.0], rel=2e-3)
        assert len(m.poses) == 2                                     # the tank and the beam
    assert lift.moment(50.0).poses[0][1, 3] == pytest.approx(1.5, abs=0.05)      # half of the 3 m travelled


# ---- the plan as data, the recipes ------------------------------------------------------------------------------

def test_the_plan_goes_to_data_and_back(proposed):
    lift, pr = proposed
    data = MM.plan_to_data(upend(lift), steps=40)
    import json
    poses = MM.plan_from_data(json.loads(json.dumps(data)))
    assert sum(1 for q in poses if not q.via) == 4 and all(q.path is None for q in poses)
    assert sum(q.span for q in poses) == pytest.approx(100.0)
    twin = column(plumb_limit=2.0, plumb_by="J. Smit", apart_m=3.05, apart_by="J. Smit")
    MM.propose(twin, poses)
    for p in (0.0, 10.0, 40.0, 70.0, 85.0, 95.0, 100.0):
        for k in ("Crane 1", "Crane 2"):
            assert twin.plan.hook(k, p) == pytest.approx(lift.plan.hook(k, p), abs=0.03)
    assert twin.moment(88.0).share["Crane 1"] == pytest.approx(20000.0, abs=1.0)


def test_the_upending_recipe_finds_the_handover_tilt_itself(proposed):
    lift, _pr = proposed
    poses = upend(lift)
    assert [q.name for q in poses] == ["Lift off", "Upend", "Release the tail", "Set down"]
    assert poses[2].release == ("Crane 2",) and poses[2].matrix is None
    assert poses[1].names == {"Crane 2": "Follow in"}
    R = np.asarray(poses[1].matrix)[:3, :3]
    tilt = math.degrees(math.acos((np.trace(R) - 1) / 2))
    assert tilt == pytest.approx(MM.handover_angle(10.5, 0.3), abs=1e-6)       # past 90°: the CoG is off the axis
    # the trunnions end 14.5 m nearer the tail, the foot kept its height through the turn
    top = MM._apply(poses[1].matrix, (22.5, 0.0, 1.5))
    assert top[0] == pytest.approx(8.0, abs=1e-9) and top[1] == pytest.approx(0.0, abs=1e-9)
    for u in (0.0, 0.3, 0.7, 1.0):
        assert MM._apply(poses[1].path(u), (0.0, 0.0, 1.5))[2] == pytest.approx(2.0, abs=1e-9)
    assert len(MM.upend_poses(lift, "Crane 1", "Crane 2")) == 3                # no set-down asked: none made
    with pytest.raises(MM.LiftError, match="main crane and a tailing crane"):
        MM.upend_poses(lift, "Crane 1", "Crane 1")


def test_the_tandem_recipe():
    load = MM.Load("Beam", 12000.0, (1.0, 0.0, 0.5), supports=[MM.Support((-4, 0, 0)), MM.Support((4, 0, 0))])
    cs = [crane("Crane 1", "AT-100", (-6.0, -10.0), 0.75, "J. Smit"), crane("Crane 2", "AT-100", (6.0, -10.0), 0.75,
                                                                           "J. Smit")]
    lift = MM.Lift("Beam in tandem", load, cs, [MM.Hold("Crane 1", (-4, 0, 1.0), 5.0), MM.Hold("Crane 2", (4, 0, 1.0),
                                                                                             5.0)])
    poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 4.0), set_down=0.5)
    assert [q.name for q in poses] == ["Lift", "Travel", "Set down"]
    assert MM._apply(poses[2].matrix, (1.0, 0.0, 0.5)) == pytest.approx((1.0, 4.0, 1.5))
    pr = MM.propose(lift, poses)
    assert pr.rope_deg <= 1.0
    m = lift.moment(50.0)
    assert m.method == "planar"                                      # two ropes in one plane: the fast hang
    assert (m.share["Crane 1"], m.share["Crane 2"]) == pytest.approx((12000 * 3 / 8, 12000 * 5 / 8), rel=2e-3)
    x = lift.moment(50.0, exact=True)
    assert x.share["Crane 2"] == pytest.approx(m.share["Crane 2"], rel=2e-3) and not x.problems
    assert [e.name for e in lift.find_events()] == ["Off the ground"]            # it ends hanging: never set down


# ---- found by the independent tester (tests/test_lifting_multi_indep.py) and fixed: the words that came with it ------

def pair(cog=(0.15, 0.0, 0.8), east_heading=0.0):
    """Two AT-100s face to face 24 m apart, a gearbox between them on two hooks 1.5 m apart."""
    load = MM.Load("Gearbox G", 8000.0, cog)
    c2 = MM.Crane.from_item("East", os.path.join(LIB, "AT-100"), place=(12.0, 0.0), heading=east_heading, limit=0.75,
                            limit_by="J. Smit")
    holds = [MM.Hold("West", (-0.75, 0.0, 1.6), 4.0, "eye W"), MM.Hold("East", (0.75, 0.0, 1.6), 4.0, "eye E")]
    return MM.Lift("Gearbox", load, [crane("West", "AT-100", (-12.0, 0.0), 0.75, "J. Smit"), c2], holds)


def test_a_boom_at_the_end_of_its_slew_range_starts_at_the_other_end_when_that_is_the_short_way():
    """East's boom points along its own -x: slew -180 = +180. The load goes to its +y side: from +180 that is 5°,
    from -180 it is 355° the long way round."""
    lift = pair()
    pr = MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 2.0), 50), MM.Pose("Along", MM.shift(0, 1.0, 2.0), 50)])
    assert pr.start_values["East"]["Slew"] == pytest.approx(180.0)
    assert pr.rope_deg <= 1.0 and not pr.problems
    slews = [lift.joint_values(p)["East"]["Slew"] for p in np.linspace(0.0, 100.0, 21)]
    assert max(slews) - min(slews) < 10.0


def test_a_crane_that_meets_its_slew_stop_is_said_in_words():
    """The load passes behind East on both sides: whichever end its slew starts at, it meets its stop."""
    lift = pair()
    with pytest.raises(MM.LiftError) as e:
        MM.propose(lift, [MM.Pose("Up", MM.shift(0, 0, 2.0), 30), MM.Pose("Left", MM.shift(0, 1.0, 2.0), 30),
                          MM.Pose("Right", MM.shift(0, -1.0, 2.0), 40)])
    text = str(e.value)
    assert text.startswith("In “Right” at ") and "East would have to slew through its stop" in text
    assert "from −180° to 180°" in text and "its heading" in text
    assert lift.plan is None and lift.machines == {"West": {}, "East": {}}        # the lift stays as it was
    # turned to face the load, the same lift is proposed
    faced = pair(east_heading=180.0)
    assert MM.propose(faced, [MM.Pose("Up", MM.shift(0, 0, 2.0), 30), MM.Pose("Left", MM.shift(0, 1.0, 2.0), 30),
                              MM.Pose("Right", MM.shift(0, -1.0, 2.0), 40)]).rope_deg <= 1.0


def test_a_load_that_tips_as_planned_is_said_once_and_its_shares_add_up():
    lift = pair(cog=(1.5, 0.0, 0.8))                                  # 0.75 m outside the eyes
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.5))])
    assert pr.problems == ["In “Lift”: " + MM.PLAN_TIPS] and pr.notes == []
    assert pr.keys == {"Lift": [0.0, 100.0]}                          # no keys can help: none are tried
    for m in (lift.moment(50.0), lift.moment(50.0, exact=True)):
        assert sum(m.share.values()) + m.resting == pytest.approx(8000.0, abs=5.0)
        assert MM.PLAN_TIPS in m.problems
        assert any("does not hang as planned" in w for w in m.problems)
    assert not [w for w in all_words(lift, [m]) + pr.problems for bad in L.FORBIDDEN_WORDS if bad in w]


def test_three_hooks_on_one_line_are_not_given_a_tandem_verdict():
    load = MM.Load("Beam", 9000.0, (0.5, 0.0, 1.0))
    cranes = [crane(k, "AT-100", (x, -10.0), 0.75, "J. Smit") for k, x in (("A", -5.0), ("B", 0.0), ("C", 5.0))]
    holds = [MM.Hold(k, (x, 0.0, 1.4), 5.0) for k, x in (("A", -5.0), ("B", 0.0), ("C", 5.0))]
    lift = MM.Lift("Three in line", load, cranes, holds)
    pr = MM.propose(lift, [MM.Pose("Lift", MM.shift(0, 0, 1.5))])
    assert len(pr.problems) == 1 and "Three hooks on one line" in pr.problems[0]
    m = lift.moment(50.0)
    assert m.problems.count("Three hooks on one line: the shares depend on how stiff the ropes and the load are – "
                            "statics cannot say.") == 1
    for k in "ABC":
        row = m.row(k, "TANDEM")
        assert row.status == L.NOT_CHECKED and row.words.startswith("Tandem limit: not checked – three hooks on one")


def test_two_phases_of_one_name_keep_their_own_keys():
    lift = pair()
    pr = MM.propose(lift, [MM.Pose("Move", MM.shift(0, 0, 1.0), 50), MM.Pose("Move", MM.shift(0, 0, 2.0), 50)])
    assert pr.keys == {"Move": [0.0, 50.0], "Move (2)": [50.0, 100.0]}


def test_set_plan_gives_a_reopened_lift_the_same_moments_as_the_proposal():
    """Task 0610: a project reopened reads the lead motions back (``set_motions``) and its saved poses with the public
    ``set_plan`` – no Propose; the played moments and the planned shares are those of the proposal."""
    lift = column(plumb_limit=2.0, plumb_by="J. Smit")
    poses = upend(lift)
    pr = MM.propose(lift, poses, keys=8)
    again = column(plumb_limit=2.0, plumb_by="J. Smit")
    again.set_motions(pr.machines, pr.seq, pr.start_values)
    again.set_plan(MM.plan_from_data(MM.plan_to_data(poses)), pr.lowered)
    for p in (0.0, 30.0, 70.0, 100.0):
        a, b = lift.moment(p), again.moment(p)
        for k in a.share:
            assert b.share[k] == pytest.approx(a.share[k], abs=1.0)
            assert b.plan_share[k] == pytest.approx(a.plan_share[k], abs=1.0)
    with pytest.raises(MM.LiftError):
        again.set_plan([])
