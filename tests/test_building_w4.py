"""1018w4 · Geometry and placement of numbered shop fronts."""

SECS = 30      # until a run has recorded it (task 1022)
import json

import numpy as np
import pytest

from fresing_render.core import building as B, building_draw as D, building_gen as G, building_pieces as P
from fresing_render.core.building_pieces import life, shops


def test_new_number_survives_storage_without_changing_old_front():
    b = G.make("shop", 1003, "nl_thirties")
    b.plot = {"front": 4.5, "fence": "none"}
    old = B.to_data(b)
    def draw(h):
        d = D.draw(h, "close")
        assert not d.said
        return d.whole().V
    first = draw(b)
    new = life.numbered(b, 23)
    assert old == B.to_data(b)
    assert not np.array_equal(draw(new), first)
    assert np.array_equal(draw(B.from_data(json.loads(json.dumps(B.to_data(new))))), draw(new))
    assert np.array_equal(draw(B.from_data(old)), first)


def test_no_tables_in_low_segmental_door():
    b = G.make("shop", 1003, "nl_thirties")
    b.plot = {"front": 4.5, "fence": "none"}
    b.openings["S"].sill = 0
    b.openings["S"].words.update(head="segment", opens="fixed")
    d = D.draw(b, "close")
    assert not any(p.key[0] == "life/terrace" for p in d.puts)


def check(p):
    assert not p.said
    m = p.shared
    assert np.isfinite(m.V).all() and np.isfinite(m.UV).all()
    assert 0 < m.triangles() <= 36000
    assert sum(getattr(m, k).nbytes for k in m.KEYS if getattr(m, k) is not None) <= 6.6 * 2**20
    return m


@pytest.mark.parametrize("plan", range(1, 7))
def test_plans_fit(plan):
    for w in (2.4, 4.5):
        for shut in (True, False):
            m = check(P.single("life/terrace", w, 2, False, plan, plan % 4, plan % 3, shut, level=P.CLOSE)[1])
            assert (m.V.min(0) >= [-.001, -4.1, -.001]).all()
            assert (m.V.max(0) <= [w, 0, 2.6]).all()
            assert (("frame", "plastic cream") in m.looks) == (not shut)


@pytest.mark.parametrize("front", ["centre", "lobby", "riser", "clerestory", "pilasters", "hatch"])
def test_sections(front):
    words = dict(opens="fixed", shopfront=front, stock="clothes", over="awning", shade="cassette")
    for level in (P.LIGHT, P.FULL, P.CLOSE):
        p = P.opening("shop", 2.8, 2.65, level, words)[1]
        m = check(p)
        if front in ("centre", "lobby"):
            assert m.V[:, 1].max() >= .85
            assert P.WHAT["door"] in m.tag
        if level == P.CLOSE:
            assert ("panel", "glass") in p.body.looks


@pytest.mark.parametrize("stock", shops.STOCK)
def test_wide_shop_including_hood_and_shutter(stock):
    words = dict(opens="fixed", stock=stock, leaves=4, over="awning", shade="hood",
                 shopfront="centre", security=True, closed=True)
    pack = check(P.opening("shop", 8., 3., P.CLOSE, words)[1])
    assert P.WHAT["shutter"] in pack.tag
    assert P.WHAT["awning"] in pack.tag


@pytest.mark.parametrize("shade", ["apron", "slot", "cassette", "spring"])
def test_shade_pulls_back(shade):
    def extent(reach):
        op = P.Op("shop", 2.8, 2.7, P.CLOSE, {"shade": shade, "extension": reach})
        op.draw("over", "awning")
        m = op.shared.pack()
        assert np.isfinite(m.V).all()
        if shade == "slot":
            return -m.V[m.tag.repeat(m.N) == P.WHAT["awning"], 2].mean()
        return -m.V[:, 1].min()
    assert extent(0) < extent(1/3) < extent(1)


@pytest.mark.parametrize("fitting", ["meter", "mail", "loop", "pot", "basket"])
def test_pier_fitting_is_held(fitting):
    m = check(P.single("life/address", 7, True, 1, False, fitting, level=P.CLOSE)[1])
    assert m.V[:, 1].max() == 0
    assert np.abs(m.V[:, 0]).max() <= .22
    assert m.V[:, 2].min() > .2


def test_forecourt_is_never_created_or_taken_from_a_fence():
    b = G.make("shop", 1003, "nl_thirties")
    for plot in ({"front": 0}, {"front": 4.5, "fence": "bars"}):
        b.plot = plot
        new = life.numbered(b, 0)
        assert new.plot == plot
        assert not any(p.key[0] == "life/terrace" for p in D.draw(new, "close").puts)


def test_again_selects_from_the_new_house_and_repeats_after_reload():
    first = life.numbered(G.make("shop", 1013, "it_old_town"), 1013)
    saved = B.from_data(json.loads(json.dumps(B.to_data(first))))
    second = G.again(saved)
    new = life.numbered(second, B.number_of(second))
    assert B.number_of(new) == 1014
    assert B.to_data(new) == B.to_data(life.numbered(G.again(first), 1014))
    with pytest.raises(ValueError):
        life.numbered(saved, -1)


@pytest.mark.parametrize("kind,w,d", [("washing", 1.6, 1.1), ("aircon", .95, 0),
                                     ("dish", 1., 1.), ("flower box", 1.4, 0)])
def test_carrier_fittings_stay_close_only(kind, w, d):
    check(P.single("life/service", kind, w, d, level=P.CLOSE)[1])
    assert not P.single("life/service", kind, w, d, level=P.FULL)[1].shared.triangles()


def test_numbered_entrance_never_gets_a_terrace():
    b = G.make("shop", 1003, "nl_thirties")
    b.plot = {"front": 4.5, "fence": "none"}
    b = life.numbered(b, 1003)
    b.openings["S"].sill = 0
    for form in ("centre", "lobby"):
        b.openings["S"].words.update(shopfront=form, head="flat", opens="fixed")
        d = D.draw(b, "close")
        assert any(p.key[0] == "shop" and P.WHAT["door"] in p.pack.tag for p in d.puts)
        assert not any(p.key[0] == "life/terrace" for p in d.puts)


def test_counter_avoids_security_track_and_parasol_avoids_long_blind():
    b = G.make("shop", 1173, "gb_thirties")
    b.plot = {"front": 4.5, "fence": "none"}
    d = D.draw(life.numbered(b, 1173), "close")
    assert [p.key[5] for p in d.puts if p.key[0] == "life/terrace"] == [4]
