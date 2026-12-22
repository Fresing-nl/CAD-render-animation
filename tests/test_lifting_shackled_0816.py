"""Task 0816: two slings on a ring get the same rating with shackles (or a hook, swivel, link, hoist) on top as without.

By hand, every sling 1 t, the pieces 50 t: two legs at β each pull W / 2 / cos β. EN's uniform load method marks 1.4 × one
leg up to 45° (2 cos 45° = 1.414) and 1.0 × up to 60° (2 cos 60° = 1). By trigonometry: 2 cos β. The piece on top of a leg
pulls what the leg pulls. Before 0816 two shackled legs read 2 t at any angle, one shackled and one not 1 t.
"""

from __future__ import annotations

import copy
import importlib.util
import math
import os
import random

import pytest

from fresing_render.core import lifting_set as LS

BY_HAND = {0: 1.4, 15: 1.4, 30: 1.4, 45: 1.4, 55: 1.0, 60: 1.0}        # t, uniform load method
TOPS = ("crane_hook", "hoist_hook", "master_link", "quad_set")
PIECES = ("shackle", "swivel", "hook", "master_link", "hoist")


def two(top="master_link", pieces=((), ()), slings=(1.0, 1.0), wll=50.0, method="uniform", below=False):
    """Two slings on ``top``; ``pieces``: the kinds on top of each, from above."""
    g = LS.Graph()
    g.method = method
    up = g.add("crane_hook" if top != "hoist_hook" else top)
    if top not in LS.STARTS:
        x = g.add(top, wll=100.0)
        g.link(up, x)
        up = x
    ways = []
    for i in range(2):
        at, port, way = up, i, {"pieces": []}
        for kind in pieces[i]:
            x = g.add(kind, wll=wll)
            g.link(at, x, port)
            at, port = x, None
            way["pieces"].append(x)
        way["sling"] = g.add("round_sling", wll=slings[i], length=2.0)
        g.link(at, way["sling"], port)
        at = way["sling"]
        if below:
            way["below"] = g.add("shackle", wll=wll)
            g.link(at, way["below"])
            at = way["below"]
        g.link(at, g.add("lift_point"))
        ways.append(way)
    return g, ways


@pytest.mark.parametrize("beta", BY_HAND)
@pytest.mark.parametrize("piece", PIECES)
@pytest.mark.parametrize("both", (True, False))
@pytest.mark.parametrize("top", TOPS)
def test_two_legs_by_hand(top, both, piece, beta):
    g, ways = two(top, ((piece,), (piece,) if both else ()), below=True)
    assert LS.problems(g) == []
    r = LS.rate(g, beta, load=1000.0)
    f = BY_HAND[beta]
    assert r.rating == pytest.approx(1000.0 * f)
    for w in ways:                                  # each leg, and everything on top of it and under it: 1 t / f
        assert r.row(w["sling"]).use == pytest.approx(1.0 / f)
        for x in w["pieces"] + [w["below"]]:
            assert r.row(x).use == pytest.approx(1.0 / f / 50.0)
    plain = LS.rate(two(top, below=True)[0], beta, load=1000.0)
    assert r.words == plain.words and "2 legs up to" in r.words
    assert r.limit == plain.limit == "the 2 round slings"


@pytest.mark.parametrize("beta", BY_HAND)
@pytest.mark.parametrize("pieces", ((("shackle",), ("shackle",)), (("shackle",), ()), ((), ("hoist", "hook"))))
def test_trig_two_cos_beta(pieces, beta):
    g, _w = two(pieces=pieces, method="trig")
    assert LS.rate(g, beta).rating == pytest.approx(2000.0 * math.cos(math.radians(beta)))


def test_above_60_degrees_not_rated():
    assert LS.rate(two(pieces=(("shackle",), ("shackle",)))[0], 61.0).rating is None


@pytest.mark.parametrize("beta, tonnes", ((30.0, 1.05), (60.0, 0.75)))
def test_a_weak_shackle_on_top_sets_it(beta, tonnes):
    """Shackles of 0.75 t on 5 t slings: rated as the leg, 1.4 × (1 × at 60°) 0.75 t – before: 1.5 t at any angle."""
    g, ways = two(pieces=(("shackle",), ("shackle",)), slings=(5.0, 5.0), wll=0.75)
    r = LS.rate(g, beta)
    assert r.rating == pytest.approx(1000.0 * tonnes)
    assert r.weakest in [w["pieces"][0] for w in ways]


def test_the_steeper_leg_and_the_smaller_sling_count():
    g, ways = two(pieces=(("shackle",), ()), slings=(3.0, 2.0))
    r = LS.rate(g, {ways[0]["sling"]: 50.0, ways[1]["sling"]: 20.0})
    assert r.rating == pytest.approx(2000.0)        # 1.0 × 2 t: 50° counts for both
    assert any("different WLL" in n for n in r.notes)


@pytest.mark.parametrize("beta", (0.0, 60.0))
def test_two_drops_under_a_spreader_stay_two(beta):
    """They hang straight, each half: 2 × 1 t, as before."""
    g = LS.Graph()
    hook, sp = g.add("crane_hook"), g.add("spreader", wll=100.0, bottom=[[0, 0, 0], [1, 0, 0]])
    g.link(hook, sp)
    for i in range(2):
        s, x, e = g.add("shackle", wll=50.0), g.add("round_sling", wll=1.0, length=2.0), g.add("lift_point")
        g.link(sp, s, i)
        g.link(s, x)
        g.link(x, e)
    assert LS.rate(g, beta).rating == pytest.approx(2000.0)
    assert not LS.two_shackled(g)


def test_a_shackled_leg_beside_another_way_is_rated_as_without_its_shackle():
    """One sling, and a shackle straight on a lift point: the sling is rated 1 × 1 t, as if it carried everything
    (its pull, W / 2 / cos β, is never more up to 60°) – before 2 t at 60°, where it pulls all of W."""
    for piece in ((), ("shackle",)):
        g, ways = two(pieces=(piece, ("shackle",)))
        x = ways[1]["sling"]
        up, down = g.ins(x)[0], g.outs(x)[0]
        up["to"] = down["to"]
        g.links.remove(down)
        g.nodes.remove(g.node(x))
        assert LS.problems(g) == []
        assert LS.rate(g, 60.0).rating == pytest.approx(1000.0)


def test_two_shackled_says_which_sets():
    sh = ("shackle",)
    assert [LS.two_shackled(two(pieces=p)[0]) for p in ((sh, sh), (sh, ()), ((), ()))] == [True, True, False]


def test_random_sets_are_rated_as_their_unshackled_twin():
    """1,000 random sets: the pieces on top of the legs of a two-way hook or ring taken out, the rating is the same."""
    path = os.path.join(os.path.dirname(__file__), "..", "tasks", "0816", "compare.py")
    spec = importlib.util.spec_from_file_location("compare_0816", path)
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    rng, seen = random.Random(16), 0
    for _ in range(1000):
        g, angles = C.C.random_set(rng)
        if LS.problems(g):
            continue
        strong, bare = C.twin(copy.deepcopy(g))
        seen += len(strong["nodes"]) > len(bare["nodes"])
        multi = rng.choice(LS.MULTI_MODES)
        assert LS.rate(strong, angles, multi=multi).rating == \
            pytest.approx(LS.rate(bare, angles, multi=multi).rating)
    assert seen > 100


def nested(top_piece, legs=2, method="uniform"):
    """Hook -> way 1: (a shackle and) a 10 t sling; way 2: a 10 t sling, a ring, ``legs`` × [shackle 1 t, sling 2 t]."""
    g = LS.Graph()
    g.method = method
    hook, angles, tops = g.add("crane_hook"), {}, []
    at, port = hook, 0
    if top_piece:
        at, port = g.add("shackle", wll=50.0), None
        g.link(hook, at, 0)
    a, b = (g.add("round_sling", wll=10.0, length=2.0) for _ in range(2))
    g.link(at, a, port)
    g.link(a, g.add("lift_point"))
    g.link(hook, b, 1)
    ring = g.add("master_link" if legs == 2 else "quad_set", wll=100.0)
    g.link(b, ring)
    angles.update({a: 10.0, b: 10.0})
    for i in range(legs):
        s, x = g.add("shackle", wll=1.0), g.add("round_sling", wll=2.0, length=2.0)
        g.link(ring, s, i)
        g.link(s, x)
        g.link(x, g.add("lift_point"))
        angles[x] = 60.0
        tops.append(s)
    return g, angles, tops


@pytest.mark.parametrize("legs", (2, 3))
@pytest.mark.parametrize("top_piece", (True, False))
@pytest.mark.parametrize("method", LS.METHODS)
def test_shackles_on_legs_below_another_sling_keep_the_angle(method, top_piece, legs):
    """The ring hangs in one of two ways: W / 2. Its two (of 3: two carry) legs at 60° pull W / 4 / cos 60° = W / 2 each,
    so shackles of 1 t give 2 t. Found by the independent check: 2.8 t (uniform) and 3.94 t (trig) without this."""
    g, angles, tops = nested(top_piece, legs, method)
    assert LS.problems(g) == []
    r = LS.rate(g, angles)
    assert r.rating == pytest.approx(2000.0) and r.weakest in tops
    assert LS.two_shackled(g)                       # hung before 0816: out of date


@pytest.mark.parametrize("ends_shackled", (False, True))
@pytest.mark.parametrize("others", (1, 2))
def test_a_basket_straight_on_two_padeyes_is_one_drop(others, ends_shackled):
    """Beside it 1 or 2 shackled slings of 1 t in a basket (2 t each): 2 drops share, of 3 two carry – 2 × 2 t = 4 t by
    hand. Hung straight on the padeyes it counted as half a drop: 3 t with one other sling, 5 t with two."""
    g = LS.Graph()
    hook, sp = g.add("crane_hook"), g.add("spreader", wll=50.0, bottom=[[i, 0, 0] for i in range(2 + others)])
    g.link(hook, sp)

    def basket(ups, wll):
        x = g.add("round_sling", wll=wll, length=4.0)
        for k, (up, port) in enumerate(ups):
            g.link(up, x, port)
            if len(ups) > 1:
                g.links[-1]["in"] = k
        g.link(x, g.add("round_part", hitch="basket", part="p", spot=[0, 0, 0]))

    def shackle(port):
        s = g.add("shackle", wll=50.0)
        g.link(sp, s, port)
        return s, None

    basket([shackle(i) if ends_shackled else (sp, i) for i in (0, 1)], 9.0)
    for i in range(others):
        basket([shackle(2 + i)], 1.0)
    assert LS.problems(g) == []
    assert LS.rate(g).rating == pytest.approx(4000.0)
    assert LS.two_shackled(g) is not ends_shackled
