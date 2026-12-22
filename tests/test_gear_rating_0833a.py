"""Task 0833a, without Blender: the set's rating against forces worked out by hand (``gear_hand_0833a``) – a spreader's
own mass, hitches round a part, shackles pulled sideways –, and what a rating names as not checked."""

from __future__ import annotations

import math
import random

import pytest

import gear_hand_0833a as H
from fresing_render.core import lifting as LC
from fresing_render.core import lifting_gear_list as GL
from fresing_render.core import lifting_set as LS

G = 9.80665


@pytest.mark.parametrize("seed", range(4))
def test_random_sets_are_never_greener_than_the_hand_rules(seed):
    """300 sets a seed (1,200 in all): loaded to the app's rating no piece carries more than it may by hand, and every
    row's use is at least the hand's. Before this task (``tasks/0833/before.py``) 567 of the 1,200 were rated better than
    by hand, most for a spreader's own mass that nobody counted."""
    rng = random.Random(8330 + seed)
    done = spread = side = wrap = rated = 0
    while done < 300:
        d, angle, share, hitch = H.random_set(rng)
        if LS.problems(d):
            continue
        done += 1
        load = rng.uniform(100.0, 3000.0)
        r = LS.rate(d, angle, load=load, derate=share, hitch=hitch)
        hand, wrapped = H.by_hand(d, angle, share, hitch)
        spread += any(n["kind"] == "spreader" for n in d["nodes"])
        side += any(v < 1.0 for v in share.values())
        wrap += wrapped
        if not r.rating:
            assert r.problems and ("own mass" in r.words or "not rated" in r.words)
            continue
        rated += 1
        for x, (pull, own, may) in hand.items():
            assert r.rating * pull + own <= may * 1.0005, (x, r.words, d)
            assert r.row(x).use >= (load * pull + own) / may - 5e-4, (x, r.words, d)
    assert min(spread, side, wrap) > 60 and rated > 150


@pytest.mark.parametrize("ref, use", [("SB-10", 1.05), ("SB-25", 1.20), ("LF-20", 1.26), ("SB-50", 1.50)])
def test_a_spreader_hangs_on_the_leg_above_it(ref, use):
    """4.9 t under a spreader under ONE 5 t leg. By hand: (4900 + the spreader's mass) / 5000 – 350, 1100, 1400, 2600 kg
    in the built-in library –, as the plan's own C4 row works it out. Before: 98 % for each."""
    m = LS.numbers({"kind": "spreader", "ref": "builtin:" + ref}).mass
    g = LS.Graph()
    h, top, s = g.add("crane_hook"), g.add("chain", wll=5.0, length=6.0, diameter=16), g.add("spreader",
                                                                                            ref="builtin:" + ref)
    g.link(h, top)
    g.link(top, s)
    drops = []
    for i in range(2):
        a, e = g.add("round_sling", wll=50.0, length=2.0), g.add("lift_point")
        g.link(s, a, i)
        g.link(a, e)
        drops.append(a)
    r = LS.rate(g, 0.0, load=4900.0)
    assert r.row(top).use == pytest.approx((4900.0 + m) / 5000.0) and round(r.row(top).use, 2) == use
    assert r.rating == pytest.approx(5000.0 - m)
    plan = LC.wll_use((4900.0 + m) * G, 5000.0, item="top leg")
    assert r.row(top).use == pytest.approx(plan.use, abs=1e-9) and plan.status == LC.RED
    assert r.row(drops[0]).use == pytest.approx(0.049)             # what hangs below it does not carry it


def test_a_hoist_hangs_on_what_is_above_it():
    g = LS.Graph()
    h, top, ho, leg, e = (g.add("crane_hook"), g.add("chain", wll=2.0, length=2.0), g.add("hoist", wll=5.0, mass=150.0),
                          g.add("chain", wll=2.0, length=2.0), g.add("lift_point"))
    for a, b in ((h, top), (top, ho), (ho, leg), (leg, e)):
        g.link(a, b)
    r = LS.rate(g, 0.0, load=1000.0)
    assert r.row(top).use == pytest.approx(1150.0 / 2000.0) and r.row(leg).use == pytest.approx(0.5)
    assert r.rating == pytest.approx(1850.0) and r.own == pytest.approx(150.0)


def test_the_set_s_own_mass_alone_can_be_too_much():
    g = LS.Graph()
    h, top, s = g.add("crane_hook"), g.add("chain", wll=2.0, length=2.0), g.add("spreader", ref="builtin:SB-50")
    g.link(h, top)
    g.link(top, s)
    for i in range(2):
        a, e = g.add("round_sling", wll=5.0, length=2.0), g.add("lift_point")
        g.link(s, a, i)
        g.link(a, e)
    r = LS.rate(g, 0.0, load=100.0)
    assert r.rating is None and r.words == "The chain leg cannot carry the set's own mass above the load: 2.60 t on 2.00 t."
    assert GL.gear(g, 0.0, 100.0).problem == r.words


def test_an_off_centre_load_pulls_one_leg_harder():
    """Two 5 t legs, the CoG far to one side: legs at 10° and 40°. By hand (sum of forces, moments): the steep leg pulls
    W · sin 40° / sin 50° = 0.839 W, the table's equal legs 1 / 1.4 = 0.714 W – the rating is 5 t / 0.839."""
    g = LS.template("2 legs", shackle=None)
    legs = [n["id"] for n in g.nodes if n["kind"] == "chain"]
    for x in legs:
        g.node(x)["wll"] = 5.0
    g.node(next(n["id"] for n in g.nodes if n["kind"] == "master_link"))["wll"] = 50.0
    a, b = math.radians(10.0), math.radians(40.0)
    steep, flat = math.sin(b) / math.sin(a + b), math.sin(a) / math.sin(a + b)
    assert steep * math.cos(a) + flat * math.cos(b) == pytest.approx(1.0)              # the hand forces carry the load
    r = LS.rate(g, {legs[0]: 10.0, legs[1]: 40.0}, load=5000.0, pull={legs[0]: steep, legs[1]: flat})
    assert r.rating == pytest.approx(5000.0 / steep) and r.row(legs[0]).use == pytest.approx(steep)
    assert LS.weakest_words(r) == "limited by chain leg A"          # that one leg, not "the 2 chain legs"


def test_a_spreader_s_own_top_slings_count():
    """A frame straight on the hook hangs by two slings that are no items of the set: the plan's C2 row takes them as the
    set's own slings. Hand: (4000 + 350) / 2 / cos 40° on 3000 kg = 94.6 %."""
    g = LS.template("spreader", "round_sling", wll=3.0, shackle=None)
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    ratio = 0.5 / math.cos(math.radians(40.0))
    r = LS.rate(g, 0.0, load=4000.0, tops={sp: ratio})
    row = r.row(sp + LS.TOP_SLINGS)
    assert row.use == pytest.approx(4350.0 * ratio / 3000.0) and row.use > 0.94
    assert LS.weakest_words(r) == "limited by the spreader's own top slings"
    x = math.tan(math.radians(40.0))
    assert row.use == pytest.approx(LC.two_leg(4350.0, (-x, 0, 0), (x, 0, 0), (0, 0, 1), leg_wll=3000.0).use, abs=1e-6)


def test_what_is_not_checked_is_named():
    """A spreader without a mass is not taken as weightless, a piece without a WLL not skipped unsaid."""
    g = LS.template("spreader", "round_sling", wll=3.0)
    sp = next(n for n in g.nodes if n["kind"] == "spreader")
    sh = next(n for n in g.nodes if n["kind"] == "shackle")
    assert LS.rate(g, 0.0, load=1000.0).not_checked == []
    del sp["mass"], sh["wll"]
    r = LS.rate(g, 0.0, load=1000.0)
    assert r.not_checked == ["the spreader has no mass", f"the {g.title(sh['id'])} has no WLL"]
    words = LS.not_checked_words(r.not_checked)
    assert words.startswith("Not checked: the spreader has no mass; the ")
    assert words in GL.gear(g, 0.0, 1000.0).summary
    assert LS.not_checked_words([]) == ""
    assert LS.not_checked_words(["a", "b", "c", "d", "e"]) == "Not checked: a; b; c and 2 more"


def test_an_angle_nobody_worked_out_is_named():
    """Two slings, a ring below each, two legs below each ring: the hang gives only the lowest legs an angle (report 0824,
    open point 1). The upper slings are not taken as upright unsaid; one sling above it all is upright."""
    g = LS.Graph()
    h, low = g.add("crane_hook"), {}
    for i in range(2):
        a, r = g.add("round_sling", wll=1.0, length=2.0), g.add("master_link", wll=10.0)
        g.link(h, a, i)
        g.link(a, r)
        for j in range(2):
            c, e = g.add("chain", wll=1.0, length=2.0), g.add("lift_point")
            g.link(r, c, j)
            g.link(c, e)
            low[c] = 30.0
    r = LS.rate(g, low, load=100.0)
    assert len(r.not_checked) == 2 and all(x.startswith("the angle of the round sling") for x in r.not_checked)
    assert LS.rate(g, 30.0, load=100.0).not_checked == []
    g = LS.Graph()
    h, a, r = g.add("crane_hook"), g.add("chain", wll=5.0, length=2.0), g.add("master_link", wll=10.0)
    g.link(h, a)
    g.link(a, r)
    low = {}
    for j in range(2):
        c, e = g.add("chain", wll=1.0, length=2.0), g.add("lift_point")
        g.link(r, c, j)
        g.link(c, e)
        low[c] = 30.0
    assert LS.rate(g, low, load=100.0).not_checked == []


def test_the_shares_of_a_rigid_load_by_statics():
    """Four points on ±1, ±0.6: in the middle two legs carry half each; halfway to a corner that diagonal 75 : 25;
    outside the points nobody can."""
    at = [(-1.0, -0.6), (-1.0, 0.6), (1.0, 0.6), (1.0, -0.6)]
    assert LS.most_shares(at, (0.0, 0.0)) == pytest.approx([0.5] * 4)
    assert max(LS.most_shares(at, (0.5, 0.3))) == pytest.approx(0.75)
    assert LS.most_shares(at, (0.0, 0.0), even=True) == pytest.approx([0.25] * 4)
    assert LS.most_shares(at, (0.2, 0.0), even=True) == pytest.approx([0.2, 0.2, 0.3, 0.3])
    assert LS.most_shares(at, (1.5, 0.0)) is None
    assert LS.most_shares(at[:3], (0.0, 0.0)) == pytest.approx([0.5, 0.0, 0.5], abs=1e-9)


def test_the_pulls_of_legs_that_meet_at_a_hook():
    """Two legs lean 20° and 40° either way: by the sines, W·sin 40° / sin 60° in the steep one and W·sin 20° / sin 60° in
    the flat one – more together than the weight; a third leg beside them does not take that away."""
    import math
    d = [(math.sin(math.radians(a)), 0.0, math.cos(math.radians(a))) for a in (20.0, -40.0)]
    want = [math.sin(math.radians(a)) / math.sin(math.radians(60.0)) for a in (40.0, 20.0)]
    assert LS.most_pulls(d) == pytest.approx(want)
    assert LS.most_pulls(d + [(0.0, 0.3, 1.0)])[:2] == pytest.approx(want)
    assert max(LS.most_pulls(d + [(0.0, 0.0, 1.0)], even=True)) < max(want)


def test_a_beam_straight_over_its_two_points():
    """The most common beam lift: eyes and points on the x axis, the CoG in the middle. The two orders by angle flipped on
    the ±180° seam and the drops were crossed ("stands 90°, not rated")."""
    from fresing_render.core import lifting_snap as SN
    for y in (0.0, -0.01, 0.01):
        for cy in (0.0, 0.03):
            g = LS.Graph()
            sp = g.add("spreader", wll=10.0, mass=200.0, height=0.3, top=[[0.0, 0.0, 0.15]], cog=[0.0, 0.0, 0.0],
                       bottom=[[-1.0, 0.0, -0.15], [1.0, 0.0, -0.15]], top_length=3.0)
            g.link(g.add("crane_hook"), sp)
            for i in range(2):
                a, e = g.add("round_sling", wll=5.0, length=2.0), g.add("lift_point")
                g.link(sp, a, i)
                g.link(a, e)
            pts = [SN.LiftPoint("", (x, y, 1.0), (0.0, 1.0, 0.0), 0.05, 0.03) for x in (-1.0, 1.0)]
            placed = SN.place_spreader(g, pts, 3000.0, (0.0, cy, 0.5))
            assert max(lg.angle for lg in placed.hang.legs if not lg.at_hook) < 3.0, (y, cy)


def test_the_catalogue_leaves_nothing_unchecked():
    """Every spreader and hoist of the built-in library and catalogue has a mass, every item a WLL."""
    from fresing_render.core import lifting_gear as LGE
    for it in LGE.catalogue():
        kind = {"spreader_beam": "spreader", "lifting_frame": "spreader", "shackle": "shackle", "hoist": "hoist"}.get(
            it.data.get("kind"))
        if kind is None:
            continue
        n = LS.numbers({"kind": kind, "ref": it.path})
        assert n.wll and (kind not in LS.HEAVY or n.weighed), it.path
