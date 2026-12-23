"""Task 0824: a leg of slings in one line (sling – shackle – sling) is rated by its weakest sling at the leg's angle.

By hand: two legs at β each pull W / 2 / cos β, and everything in a leg pulls the same. EN's uniform load method marks
1.4 × one sling up to 45° and 1.0 × up to 60°; by trigonometry 2 cos β. Of 3 or 4 legs on a rigid load two carry: 2 cos β
(never more than EN's 2.1 / 1.5); equalised n cos β; DNV n cos β / 1.25. Before 0824 the lower sling lost the angle: a 1 t
sling below a 50 t one read 2 t at 60° instead of 1 t.
"""

from __future__ import annotations

import math

import pytest

from fresing_render.core import lifting_set as LS

BETAS = (0.0, 15.0, 30.0, 45.0, 55.0, 60.0)


def by_hand(n, beta, method="uniform", multi="rigid"):
    """The legs' pull turned round: what n legs of 1 t lift, in t."""
    c = math.cos(math.radians(beta))
    if method == "trig":
        return 2.0 * c
    if n == 2:
        return 1.4 if beta <= 45.0 else 1.0
    return min(2.1 if beta <= 45.0 else 1.5, {"rigid": 2.0, "equalised": n, "dnv": n / 1.25}[multi] * c)


def legs(n, wlls, top="quad_set", between="shackle", method="uniform", tops=(), wll=50.0):
    """``n`` legs of slings ``wlls`` (t, from above) in line, a piece between them; (graph, [[sling ids per leg]], pieces)."""
    g = LS.Graph()
    g.method = method
    up = g.add("crane_hook")
    if top != "crane_hook":
        x = g.add(top, wll=100.0)
        g.link(up, x)
        up = x
    out, pieces = [], []
    for i in range(n):
        at, port, mine = up, i, []

        def hang(kind, **k):
            nonlocal at, port
            x = g.add(kind, **k)
            g.link(at, x, port)
            at, port = x, None
            return x
        for kind in tops:
            pieces.append(hang(kind, wll=wll))
        for j, w in enumerate(wlls):
            if j:
                pieces.append(hang(between, wll=wll, **({"bottom": [[0, 0, 0]]} if between == "spreader" else {})))
            mine.append(hang("round_sling", wll=w, length=2.0))
        pieces.append(hang("shackle", wll=wll))
        hang("lift_point")
        out.append(mine)
    return g, out, pieces


@pytest.mark.parametrize("beta", BETAS)
@pytest.mark.parametrize("wlls", ((1.0,), (50.0, 1.0), (1.0, 1.0), (1.0, 50.0), (50.0, 50.0, 1.0), (50.0, 1.0, 50.0),
                                  (1.0, 50.0, 50.0)))
@pytest.mark.parametrize("top, n", (("crane_hook", 2), ("master_link", 2), ("quad_set", 2), ("crane_hook", 3),
                                    ("quad_set", 3), ("crane_hook", 4), ("quad_set", 4)))
def test_uniform_by_hand(top, n, wlls, beta):
    g, ids, pieces = legs(n, wlls, top)
    assert LS.problems(g) == []
    for multi in LS.MULTI_MODES:
        want = by_hand(n, beta, multi=multi)
        r = LS.rate(g, beta, load=1000.0, multi=multi)
        assert r.rating == pytest.approx(1000.0 * want)
        for leg in ids:                                     # every sling and piece of the leg pulls the same
            for x, w in zip(leg, wlls):
                assert r.row(x).use == pytest.approx(1.0 / want / w)
        for x in pieces:
            assert r.row(x).use == pytest.approx(1.0 / want / 50.0)
        assert f"{n} legs up to" in r.words and "1 leg up to" not in r.words


@pytest.mark.parametrize("beta", BETAS)
@pytest.mark.parametrize("wlls", ((50.0, 1.0), (1.0, 1.0), (1.0, 50.0), (50.0, 50.0, 1.0)))
@pytest.mark.parametrize("n", (2, 3, 4))
def test_trig_by_hand(n, wlls, beta):
    assert LS.rate(legs(n, wlls, method="trig")[0], beta).rating == pytest.approx(1000.0 * by_hand(n, beta, "trig"))


@pytest.mark.parametrize("beta", (30.0, 60.0))
@pytest.mark.parametrize("tops", ((), ("shackle",), ("swivel", "hoist")))
@pytest.mark.parametrize("between", ("shackle", "hook", "swivel", "master_link", "hoist", "spreader"))
def test_any_piece_between_and_on_top(between, tops, beta):
    """A spreader with ONE drop, hung by one sling, is a piece in the leg like a link."""
    g, _ids, _p = legs(2, (50.0, 1.0), between=between, tops=tops)
    assert LS.problems(g) == []
    assert LS.rate(g, beta).rating == pytest.approx(1000.0 * by_hand(2, beta))


def test_the_angle_of_any_sling_of_the_leg_counts():
    """The hang gives only the sling at the load its angle (``lifting_snap.place``): the ones above stand the same."""
    for wlls in ((50.0, 1.0), (1.0, 50.0)):
        g, ids, _p = legs(2, wlls)
        for at in (0, 1):
            assert LS.rate(g, {leg[at]: 60.0 for leg in ids}).rating == pytest.approx(1000.0)
            assert LS.rate(g, {leg[at]: 61.0 for leg in ids}).rating is None


def test_a_weak_piece_between_the_slings_sets_it():
    g, _ids, pieces = legs(2, (5.0, 5.0), wll=1.0)
    r = LS.rate(g, 60.0)
    assert r.rating == pytest.approx(1000.0) and r.weakest in pieces


def test_the_words_name_the_lower_slings():
    say = lambda n, *w: LS.weakest_words(LS.rate(legs(n, w)[0], 60.0))      # noqa: E731
    assert say(2, 50.0, 1.0) == "limited by the 2 lower round slings"
    assert say(3, 50.0, 1.0) == "limited by the 3 lower round slings, two carry"
    assert say(2, 50.0, 1.0, 50.0) == "limited by the 2 middle round slings"
    assert say(2, 1.0, 1.0) == say(2, 1.0) == "limited by the 2 round slings"


@pytest.mark.parametrize("beta", (0.0, 60.0))
def test_two_drops_under_a_spreader_stay_two(beta):
    """They hang straight: each half, 2 × 1 t, whichever sling is the weaker one."""
    for wlls in ((50.0, 1.0), (1.0, 50.0)):
        g, _ids, _p = legs(2, wlls)
        top = next(n for n in g.nodes if n["kind"] == "quad_set")
        top.update(kind="spreader", bottom=[[0, 0, 0], [1, 0, 0]])
        assert LS.rate(g, beta).rating == pytest.approx(2000.0)
        assert not LS.two_shackled(g)


def test_a_lower_sling_under_one_of_three_drops_carries_half():
    """A spreader with a leg (3 t, below it 1 t) and two shackles straight on lift points: two drops carry, W / 2 each – the
    1 t sling gives 2 t, as before."""
    g, _ids, _p = legs(1, (3.0, 1.0))
    top = next(n for n in g.nodes if n["kind"] == "quad_set")
    top.update(kind="spreader", bottom=[[i, 0, 0] for i in range(3)])
    for i in (1, 2):
        s = g.add("shackle", wll=50.0)
        g.link(top["id"], s, i)
        g.link(s, g.add("lift_point"))
    assert LS.rate(g, 45.0).rating == pytest.approx(2000.0)


def test_a_ring_with_legs_of_its_own_keeps_its_own_angles():
    """Two 50 t slings at 60°, below each a ring with two 1 t legs at 20°: a ring carries W / 2, 1.4 × 1 t → 2.8 t."""
    g, ids, _p = legs(2, (50.0,))
    angles = {leg[0]: 60.0 for leg in ids}
    for leg in ids:
        sh = g.children(leg[0])[0]
        end = g.children(sh)[0]
        g.remove(end)
        ring = g.add("master_link", wll=100.0)
        g.link(sh, ring)
        for i in range(2):
            x = g.add("round_sling", wll=1.0, length=2.0)
            g.link(ring, x, i)
            g.link(x, g.add("lift_point"))
            angles[x] = 20.0
    assert LS.problems(g) == []
    assert LS.rate(g, angles).rating == pytest.approx(2800.0)
    assert not LS.two_shackled(g)


@pytest.mark.parametrize("beta", BETAS)
def test_a_frame_hung_by_two_legs_in_line(beta):
    """Hook – 2 × (50 t sling, shackle, 1 t sling) – a frame with two drops of 50 t: the lower slings are legs at β."""
    g = LS.Graph()
    hook, sp = g.add("crane_hook"), g.add("spreader", wll=100.0, top=[[0, 0, 0], [1, 0, 0]],
                                           bottom=[[0, 0, 0], [1, 0, 0]])
    low = []
    for i in range(2):
        a, s, b = g.add("chain", wll=50.0, length=2.0), g.add("shackle", wll=50.0), g.add("chain", wll=1.0, length=2.0)
        g.link(hook, a, i)
        g.link(a, s)
        g.link(s, b)
        g.link(b, sp)
        g.links[-1]["in"] = i
        low.append(b)
        x = g.add("chain", wll=50.0, length=2.0)
        g.link(sp, x, i)
        g.link(x, g.add("lift_point"))
    assert LS.problems(g) == []
    assert LS.rate(g, {x: beta for x in low}).rating == pytest.approx(1000.0 * by_hand(2, beta))


def basket(above, beta_wll=1.0):
    """A spreader ``above``: 'hook' straight on the hook, 'sling' below a 50 t sling, 'two' hung by two 50 t legs; under
    it one 50 t sling in a basket across two padeyes, a shackle at each end."""
    g = LS.Graph()
    hook = g.add("crane_hook")
    sp = g.add("spreader", wll=100.0, top=[[0, 0, 0], [1, 0, 0]], bottom=[[0, 0, 0], [1, 0, 0]])
    if above == "hook":
        g.link(hook, sp)
    for i in range({"hook": 0, "sling": 1, "two": 2}[above]):
        u = g.add("chain", wll=50.0, length=2.0)
        g.link(hook, u, i)
        g.link(u, sp)
        if above == "two":
            g.links[-1]["in"] = i
    sling, ends = g.add("round_sling", wll=50.0, length=4.0), []
    for i in range(2):
        ends.append(g.add("shackle", wll=beta_wll))
        g.link(sp, ends[-1], i)
        g.link(ends[-1], sling)
        g.links[-1]["in"] = i
    g.link(sling, g.add("round_part", hitch="basket", part="p", spot=[0, 0, 0]))
    return g, sling, ends


@pytest.mark.parametrize("beta", BETAS)
@pytest.mark.parametrize("above", ("hook", "sling", "two"))
def test_shackles_of_a_basket_on_two_padeyes_pull_with_its_angle(above, beta):
    """Each end of the basket pulls W / 2 / cos β: 1 t shackles carry 2 cos β t – 1 t at 60° – whatever the spreader hangs
    from. Before 0824 it read 2 t at any angle below a sling or two."""
    g, sling, ends = basket(above)
    assert LS.problems(g) == []
    r = LS.rate(g, {sling: beta})
    assert r.rating == pytest.approx(2000.0 * math.cos(math.radians(beta))) and r.weakest in ends
    assert LS.two_shackled(g) is (above != "hook")


def test_two_shackled_says_which_sets():
    """Hung before 0824: a leg of two slings in line where ways part. One leg by itself hangs straight: as before."""
    assert LS.two_shackled(legs(2, (50.0, 1.0))[0]) and LS.two_shackled(legs(4, (1.0, 1.0))[0])
    assert LS.two_shackled(legs(3, (1.0, 1.0), top="crane_hook")[0])
    assert not LS.two_shackled(legs(2, (1.0,))[0])
    assert not LS.two_shackled(legs(1, (50.0, 1.0))[0])


@pytest.mark.parametrize("multi", LS.MULTI_MODES)
@pytest.mark.parametrize("n", (2, 3))
def test_a_spreader_with_one_drop_on_top_of_a_leg(n, multi):
    """Hook - n x (a spreader with one drop, a 1 t sling): the pull goes straight through it. Before 0824 it lost the angle;
    the load is to be hung again (found by the independent check)."""
    g, _ids, _p = legs(n, (1.0,), top="crane_hook", tops=("spreader",))
    for x in g.nodes:
        if x["kind"] == "spreader":
            x["bottom"] = [[0, 0, 0]]
    assert LS.problems(g) == []
    assert LS.rate(g, 60.0, multi=multi).rating == pytest.approx(1000.0 * by_hand(n, 60.0, multi=multi))
    assert LS.two_shackled(g)
