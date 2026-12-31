"""1018m – the edge of a café, in metres in the opening's own frame."""
import numpy as np
import pytest

from fresing_render.core import building_pieces as P


def check(pack):
    assert 0 < pack.triangles() <= 40000
    assert np.isfinite(pack.V).all() and np.isfinite(pack.UV).all()
    assert len(pack.V) == len(pack.UV) == pack.N.sum()
    assert (pack.N >= 3).all()


@pytest.mark.parametrize('which', range(4))
def test_parasol(which):
    def make(shut):
        return P.single('life/parasol', 2.4, 2.6, which, shut, level=P.CLOSE)[1].shared
    a, b = make(False), make(True)
    for p in (a, b):
        check(p)
        assert p.V[:, 2].min() == 0
        assert p.V[:, 2].max() == pytest.approx(2.6)
    assert np.ptp(b.V[:, 0]) < .75
    x, y, z = a.V.T
    assert np.ptp(x) == pytest.approx(2.4, abs=.05)
    # A gore bows below the chord joining its tips.
    tips = z[(x > 1.19) & (z > 2.1)]
    middle = z[(abs(x - 1.024) < .01) & (abs(y - .424) < .01)]
    assert middle.min() < tips.max() - .02
    assert not P.single('life/parasol', 2.4, 2.6, which, False, level=P.FULL)[1].shared.triangles()


def test_terrace_stays_on_its_plot():
    for which in range(10):
        p = P.single('life/terrace', 2.45, which, True, level=P.CLOSE)[1]
        assert not p.said
        check(p.shared)
        v = p.shared.V
        assert (v.min(0) >= [0, -4.1, 0]).all()
        assert (v.max(0) <= [2.45, 0, 2.6]).all()
        assert ('plant', 'leaves') in p.shared.looks


@pytest.mark.parametrize('kind', ['folding', 'roller', 'hood', 'drop'])
def test_shade_retracts(kind):
    def make(extension):
        op = P.Op("shop", 2.8, 2.7, P.CLOSE, {"shade": kind, "extension": extension})
        op.draw("over", "awning")
        pack = op.shared.pack()
        check(pack)
        assert pack.V[:, 1].max() <= .001
        cloth = [f == "cloth" for f, _ in pack.looks]
        return pack.V[np.repeat(np.array(cloth)[pack.look], pack.N)].min(0)
    a, b = make(0), make(1)
    assert a[1] > -.35
    if kind == 'roller':
        assert b[2] < a[2] - 1
    else:
        assert b[1] < a[1] - .44


def test_shop_in_a_real_front():
    from fresing_render.core import building_draw as D, building_gen as G
    b = G.make("shop", 2, "nl_thirties")
    b.plot["front"] = 4.5
    def names(level):
        d = D.draw(b, level)
        assert not d.said
        return {p.key[0] for p in d.puts}
    assert {"life/terrace", "life/address"} <= names("close")
    assert not {"life/terrace", "life/address"} & names("full")
    b.plot["front"] = 1.5
    assert "life/terrace" not in names("close")
    p = P.opening('shop', 2.8, 2.55, P.CLOSE, {'opens': 'fixed'})[1]
    assert ('panel', 'glass') in p.body.looks
    assert p.shared.V[:, 1].max() > .48


@pytest.mark.parametrize('name,args', [
    ('flower box', (1.55, 1)), ('aircon', (0,)), ('washing', (2., 1.2, 1)),
    ('dish', (1,)), ('sign', (2., 2)), ('chairs', (2., 1.2, 1)), ('plants', (2., 1.2, 2))])
def test_fittings(name, args):
    def make(level):
        p = P.single('life/'+name, *args, level=level)[1]
        assert not p.said
        return p.shared
    close = make(P.CLOSE)
    check(close)
    assert close.triangles() > make(P.FULL).triangles()
    if name == 'washing':
        cord = close.V[(close.V[:, 1] < -1.25) & (close.V[:, 2] > .94)]
        assert cord[:, 2].max() > 1.05
    if name == 'aircon':
        assert close.V[:, 1].min() < -.40


def test_three_ages_and_the_piece_cache():
    from fresing_render.core import building_draw as D, building_gen as G
    b = G.make("shop", 1, "nl_thirties")
    def shop(care):
        b.care = care
        return next(p for p in D.draw(b, "close").puts if p.key[0] == "shop")
    first = shop('new')
    lived, old = shop('lived in'), shop('old')
    assert len({p.key for p in (first, lived, old)}) == 3
    assert not np.array_equal(first.pack.V, lived.pack.V)
    assert not np.array_equal(lived.pack.V, old.pack.V)
    assert np.array_equal(first.pack.V, shop('new').pack.V)


def test_largest_pieces_have_room_for_their_fittings():
    for seed in range(6):
        words = dict(over="awning", shade="hood", leaves=4, opens="fixed")
        p = P.opening('shop', 8., 3., P.CLOSE, words, number=seed, care='old')[1]
        assert not p.said
        check(p.shared)
        washing = P.single('life/washing', 12., 1.2, seed, level=P.CLOSE)[1]
        assert not washing.said
        check(washing.shared)


def test_one_bell_for_one_door():
    from fresing_render.core import building_draw as D, building_gen as G
    d = D.draw(G.make("shop", 2, "nl_thirties"), "close")
    slot = next(p.tag for p in d.puts if p.key[0] == "life/address")
    rings = [p for p in d.puts if p.tag == slot and (p.pack.tag == P.WHAT["bell"]).any()]
    assert len(rings) == 1


def test_inner_chairs_clear_the_ballast():
    for which in (1, 2):
        mesh = P.single("life/terrace", 4.12, which, False, level=P.CLOSE)[1].shared
        # The top rings of the eight rubber chair feet per table are 16 mm high.
        feet = mesh.V[np.isclose(mesh.V[:, 2], .016), :2] - [2.06, -2.80]
        assert len(feet) >= 16*8
        assert (np.abs(feet).max(axis=1) > .3).all()


def test_shop_leaf_has_a_step_and_no_display_in_the_way():
    leaf = P.opening("shop", 1.15, 2.4, P.CLOSE, {"opens": "leaf", "panel": "half_glazed"}, floor=.18)[1]
    assert not leaf.said
    p = leaf.shared
    check(p)
    tags = np.repeat(p.tag, p.N)
    step = p.V[tags == P.WHAT["step"]]
    # Stone outside meets floor level. The metal threshold at the leaf rises another 9 mm.
    tread = step[step[:, 1] <= 0]
    assert tread[:, 1].min() <= -.3 and tread[:, 2].max() == 0
    assert step[:, 2].max() == pytest.approx(.009)
    assert p.V[:, 1].max() < .4
    assert ("panel", "glass") not in leaf.body.looks


def test_variant_repeat_and_choice_of_stock():
    def stock(number):
        return P.opening("shop", 2.8, 2.55, P.CLOSE, {"opens": "fixed"}, number=number)
    a, b = stock(0), stock(1)
    assert a[0] != b[0]
    assert not np.array_equal(a[1].shared.V, b[1].shared.V)
    assert a[1] is stock(12)[1]
    assert b[1] is stock(13)[1]
