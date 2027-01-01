"""Task 0812: three or more drops, with or without a shackle above and below each sling – two carry, as the words say.

Hand cases (every sling 1 t, shackles 50 t so that the slings set the rating): from a spreader's padeyes two vertical
drops carry a rigid load: 2 × 1 t = 2 t, with 2, 3 or 4 drops. From one ring, legs at β: rigid 2 cos β × 1 t; equalised
the smaller of n cos β and the marking (2.1 up to 45°, 1.5 above); dnv the smaller of n cos β / 1.25 and the marking. A
shackle adds nothing. Before 0812 a shackled drop counted a third (3 t) or a quarter (4 t) – from a ring at any angle.
"""

from __future__ import annotations

import math

import pytest

from fresing_render.core import lifting as core
from fresing_render.core import lifting_hang as H
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_wrap as LW

G = 9.80665
SHACKLES = [(a, b) for a in (False, True) for b in (False, True)]


def make(n, above=(), below=(), frame=True, sling=1.0, shackle=50.0, method="uniform", bare=()):
    """``n`` ways from a spreader (or a ring) – ``above`` / ``below``: the ways with a shackle there; ``bare``: the ways
    without a sling (a shackle straight on the lift point)."""
    g = LS.Graph()
    g.method = method
    hook = g.add("crane_hook")
    top = (g.add("spreader", wll=100.0, bottom=[[i, 0, 0] for i in range(n)]) if frame else
           g.add("quad_set" if n > 2 else "master_link", wll=100.0))
    g.link(hook, top)
    out = []
    for i in range(n):
        way = {}
        up, port = top, i
        for key, on, kw in (("above", i in above or i in bare, {"kind": "shackle", "wll": shackle}),
                            ("sling", i not in bare, {"kind": "round_sling", "wll": sling, "length": 2.0}),
                            ("below", i in below and i not in bare, {"kind": "shackle", "wll": shackle}),
                            ("end", True, {"kind": "lift_point"})):
            if on:
                x = g.add(**kw)
                g.link(up, x, port)
                up, port, way[key] = x, None, x
        out.append(way)
    return g, top, out


@pytest.mark.parametrize("above, below", SHACKLES)
@pytest.mark.parametrize("n", (2, 3, 4))
@pytest.mark.parametrize("multi", LS.MULTI_MODES)
def test_drops_from_a_spreader_two_carry(n, above, below, multi):
    every = range(n)
    g, top, ways = make(n, every if above else (), every if below else ())
    r = LS.rate(g, 0.0, multi=multi, load=1000.0)
    assert r.rating == pytest.approx(2000.0)                     # by hand: two drops × 1 t
    assert r.row(top).use == pytest.approx(1000.0 / 100000.0)     # the spreader carries it all
    for w in ways:                                               # 1 t on the set: half of it in each planned way
        assert r.row(w["sling"]).use == pytest.approx(0.5)
        for k in ("above", "below"):
            if k in w:
                assert r.row(w[k]).use == pytest.approx(500.0 / 50000.0)
    if n > 2:
        assert "two of them carry (rigid load)" in r.words


def by_hand(n, beta, multi):
    c = math.cos(math.radians(beta))
    if n == 2:
        return 1.4
    leg = {"rigid": 2 * c, "equalised": n * c, "dnv": n * c / 1.25}[multi]
    return min(leg, 2.1 if beta <= 45 else 1.5)


@pytest.mark.parametrize("above, below", SHACKLES)
@pytest.mark.parametrize("n", (3, 4))
@pytest.mark.parametrize("beta", (0.0, 30.0, 45.0, 55.0))
@pytest.mark.parametrize("multi", LS.MULTI_MODES)
def test_legs_from_a_ring(n, above, below, beta, multi):
    every = range(n)
    g, _top, ways = make(n, every if above else (), every if below else (), frame=False)
    r = LS.rate(g, beta, multi=multi, load=1000.0)
    f = by_hand(n, beta, multi)
    assert r.rating == pytest.approx(1000.0 * f)
    for w in ways:                                               # everything in the way has the sling's pull
        assert r.row(w["sling"]).use == pytest.approx(1.0 / f)
        for k in ("above", "below"):
            if k in w:
                assert r.row(w[k]).use == pytest.approx(1000.0 / f / 50000.0)
    assert f"{n} legs up to" in r.words


@pytest.mark.parametrize("below", (False, True))
def test_two_legs_from_a_ring_as_before(below):
    g, _t, _w = make(2, below=range(2) if below else (), frame=False)
    assert LS.rate(g, 45.0).rating == pytest.approx(1400.0)


@pytest.mark.parametrize("frame", (True, False))
def test_a_weak_shackle_on_top_carries_half(frame):
    """Shackles of 0.75 t over 5 t slings: two carry, so 1.5 t × cos β (before: 3 × or 4 × 0.75 t)."""
    beta = 0.0 if frame else 40.0
    for n in (3, 4):
        g, _t, ways = make(n, above=range(n), frame=frame, sling=5.0, shackle=0.75)
        r = LS.rate(g, beta)
        assert r.rating == pytest.approx(1500.0 * math.cos(math.radians(beta)))
        assert r.weakest in {w["above"] for w in ways}


def test_drops_without_a_sling_two_carry():
    """A frame straight on 4 lift points with shackles of 2 t: 4 t, not 8 t."""
    g, _t, _w = make(4, bare=range(4), shackle=2.0)
    assert LS.rate(g).rating == pytest.approx(4000.0)


@pytest.mark.parametrize("above", ((0,), (0, 1), (0, 1, 2)))
def test_a_mixed_set_is_never_milder_than_an_unshackled_one(above):
    for frame, beta in ((True, 0.0), (False, 45.0)):
        plain = LS.rate(make(4, frame=frame)[0], beta).rating
        assert LS.rate(make(4, above=above, frame=frame)[0], beta).rating <= plain + 1e-6


def test_a_ring_in_a_drop_hands_on_what_the_drop_carries():
    """A frame with 3 drops; the first ends in a ring with two 1 t slings. The drop carries half, so each of the two legs
    gets a quarter (/ 0.7: the 2-leg rating 1.4): the set 2.8 t – not 4.2 t (a third in the drop)."""
    g, _top, ways = make(3, above=range(3), sling=50.0)
    (link,) = g.outs(ways[0]["sling"])
    g.links.remove(link)
    g.nodes.remove(g.node(ways[0]["end"]))
    ring = g.add("master_link", wll=100.0)
    g.link(ways[0]["sling"], ring)
    legs = []
    for i in range(2):
        x, e = g.add("round_sling", wll=1.0, length=2.0), g.add("lift_point")
        g.link(ring, x, i)
        g.link(x, e)
        legs.append(x)
    r = LS.rate(g, 0.0)
    assert r.rating == pytest.approx(2 * 1.4 * 1000.0)
    assert r.weakest in legs


def test_a_frame_below_four_legs_still_carries_the_load_once():
    """Two legs each from three-way parting would add up to more than the load: where ways meet again, no more comes
    together than was above them."""
    g = LS.Graph()
    hook, q = g.add("crane_hook"), g.add("quad_set", wll=100.0)
    sp = g.add("spreader", wll=3.0, top=[[i, 0, 0] for i in range(4)], bottom=[[0, 0, 0], [1, 0, 0]])
    g.link(hook, q)
    for i in range(4):
        x = g.add("round_sling", wll=50.0, length=2.0)
        g.link(q, x, i)
        g.link(x, sp)
        g.links[-1]["in"] = i
    for i in range(2):
        x, e = g.add("round_sling", wll=50.0, length=2.0), g.add("lift_point")
        g.link(sp, x, i)
        g.link(x, e)
    r = LS.rate(g, 0.0)
    assert r.rating == pytest.approx(3000.0) and r.weakest == sp


def test_trig_method_two_carry_through_shackles():
    g, _t, _w = make(4, above=range(4), frame=False, method="trig")
    assert LS.rate(g, 30.0).rating == pytest.approx(2000.0 * math.cos(math.radians(30.0)))


@pytest.mark.parametrize("mode", LS.MULTI_MODES)
def test_the_plan_s_c4_rows_of_four_drops_say_the_same(mode):
    """4 t under a 4-point frame on 4 vertical 3 t slings with 2.5 t shackles: by hand 2 t in each planned drop –
    sling 67 %, shackle 80 %, in the plan's C4 rows as in the set's rating (before: 33 % and 40 %)."""
    pts = [(2.0, 1.0, 0.0), (-2.0, 1.0, 0.0), (-2.0, -1.0, 0.0), (2.0, -1.0, 0.0)]
    h = H.with_spreader(4000.0, (0.0, 0.0, -0.5), pts, [2.0] * 4, 500.0, (0.0, 0.0, 2.1),
                        [(-1.0, 0.0, 2.2), (1.0, 0.0, 2.2)], [(x, y, 2.0) for x, y, _z in pts], [2.0, 2.0],
                        (0.0, 0.0, 4.0))
    rows = H.checks(h, 4000.0, leg_wll=3000.0, shackle_wll=2500.0, mode=mode, spreader_wll=10000.0, spreader_mass=500.0)
    slings = [r.use for r in rows if "sling leg" in r.message.lower()]
    shackles = [r.use for r in rows if "shackle" in r.message.lower()]
    assert len(slings) == 4 and len(shackles) == 4
    g, _t, ways = make(4, above=range(4), sling=3.0, shackle=2.5)
    r = LS.rate(g, 0.0, load=4000.0, multi=mode)
    assert r.row(ways[0]["sling"]).use == pytest.approx(2 / 3) and r.row(ways[0]["above"]).use == pytest.approx(0.8)
    assert slings == pytest.approx([2 / 3] * 4, rel=1e-3) and shackles == pytest.approx([0.8] * 4, rel=1e-3)
    assert core.tonnes(H.design_force(h, next(x for x in h.legs if not x.at_hook), 4000.0, mode) / G) == \
        pytest.approx(2.0, rel=1e-3)


def test_slings_round_a_part_are_planned_as_the_set_counts_them():
    assert LW.planned_by(500.0, "choke", 1000.0, 2) == 500.0                       # two slings: what each carries
    assert LW.planned_by(250.0, "choke", 1000.0, 4, spreader=True, mode="dnv") == pytest.approx(500.0)
    assert LW.planned_by(300.0, "choke", 1000.0, 4, 60.0) == pytest.approx(1000.0)
    assert LW.planned_by(250.0, "basket", 1000.0, 4, 30.0) == pytest.approx(500.0)
    # task 0852m: never less than the set's marked rating leaves (2.1 x one sling), as the gear window has it
    assert LW.planned_by(250.0, "basket", 1000.0, 4, 30.0, mode="equalised") == pytest.approx(1000.0 / 2.1)
    assert LW.planned_by(250.0, "basket", 1000.0, 4, 30.0, mode="dnv") == pytest.approx(1000.0 / 2.1)
    assert LW.planned_by(250.0, "choke", 1000.0, 4, 20.0, mode="equalised", steepest=50.0) == pytest.approx(1000.0 / 1.5)
    assert LW.planned_by(700.0, "basket", 1000.0, 3, spreader=True) == 700.0       # never below its own
