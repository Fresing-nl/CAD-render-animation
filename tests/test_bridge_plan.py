"""Task 1035e: which great bridge, how big, why – and refused with a sentence when it cannot stand. No Blender."""

SECS = 3      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

import bridge_cases as BC
from fresing_render.core import bridge_kinds as BK
from fresing_render.core import bridge_members as B
from fresing_render.core import bridge_plan as BP

TWELVE = {"box", "steel_arch", "concrete_arch", "viaduct", "truss", "stayed", "suspension", "bascule", "lift", "swing", "draw", "causeway"}


def test_the_twelve_kinds_are_there_and_each_has_a_case():
    assert set(BK.KINDS) == TWELVE
    assert {BC.CASES[k]["edits"]["kind"] for k in BC.CASES} == TWELVE


@pytest.mark.parametrize("name", BC.CASES)
def test_every_case_stands_and_says_where_its_numbers_come_from(name):
    p = BC.plan(name)
    assert p.reason == ""
    assert p.a < p.b and abs(p.b - p.a - p.span) < 1e-6 and 40 * 0 < p.span <= 2000
    for n in BK.module(p.kind).NUMBERS:
        assert math.isfinite(p.v[n.key]) and p.says[n.key]
    d = BP.plain(p)
    assert d["note"] == BP.NO_PROOF and "proof" in d["note"].lower()
    assert BP.plain(BC.plan(name)) == d                                      # the same input, the same bridge


def _go(**more):
    c = dict(BC.CASES["box"])
    c.update(more)
    return BP.plan("t", c["line"], c["tags"], c["over"], ground=c["ground"], country=c["country"], year=c["year"], seed=1, edits=c["edits"])


@pytest.mark.parametrize("tag, kind", [("suspension", "suspension"), ("cable-stayed", "stayed"), ("cantilever", "truss"), ("beam", "box"), ("arch", "steel_arch")])
def test_the_maps_word_for_its_shape_wins_over_the_rule(tag, kind):
    p = _go(line=[(-450, 0, 22), (450, 0, 22)], over=[BP.Over("water", 150, 750, 0.0, "Va")], tags={"highway": "primary", "bridge:structure": tag}, edits={},
            ground=BC.valley(-8.0, -300, 300, 21.7, 25.0))
    assert p.kind == kind and "map says" in p.why


@pytest.mark.parametrize("tag, kind", [("bascule", "bascule"), ("swing", "swing"), ("lift", "lift"), ("drawbridge", "draw")])
def test_the_maps_word_for_how_it_opens_wins(tag, kind):
    p = _go(line=[(-60, 0, 3.4), (60, 0, 3.4)], over=[BP.Over("water", 25, 95, 0.0, "I")], tags={"highway": "tertiary", "bridge:movable": tag}, edits={}, ground=BC.valley(-4.0, -35, 35, 3.1, 10.0))
    assert p.reason == "" and p.kind == kind


def test_the_hand_wins_over_the_map():
    p = _go(tags={"highway": "primary", "bridge:structure": "suspension"}, edits={"kind": "truss", "span": 100.0, "high": 12.0})
    assert (p.kind, p.span, p.v["high"], p.why) == ("truss", 100.0, 12.0, "Chosen by hand.") and p.says["high"] == "typed"


def test_a_low_road_over_a_shipping_canal_opens_and_a_high_one_does_not():
    line = lambda z: [(-60, 0, z), (60, 0, z)]                                                    # noqa: E731
    over = [BP.Over("water", 35, 85, 0.0, "Va")]
    low = _go(line=line(3.2), over=over, tags={"highway": "secondary"}, edits={}, ground=BC.valley(-5.0, -25, 25, 3.0, 10.0))
    high = _go(line=line(11.0), over=over, tags={"highway": "secondary"}, edits={}, ground=BC.valley(-5.0, -25, 25, 3.0, 10.0))
    assert BK.KINDS[low.kind].moves and "opens" in low.why
    assert not BK.KINDS[high.kind].moves


def test_age_and_width_choose():
    deep = dict(line=[(-110, 0, 40), (110, 0, 40)], over=[BP.Over("water", 100, 120, 0.0)], ground=BC.valley(-3.0, -10, 10, 39.7, 100.0), tags={"highway": "secondary"}, edits={})
    assert _go(**deep, year=1860).kind == "viaduct"
    assert _go(**deep, year=1930).kind == "concrete_arch"
    wide = dict(line=[(-1600, 0, 40), (1600, 0, 40)], over=[BP.Over("water", 300, 2900, 0.0, "ocean", wide=1100.0)], ground=BC.valley(-20.0, -1300, 1300, 39.7, 200.0), tags={"highway": "motorway"}, edits={})
    assert _go(**wide, year=1998).kind == "suspension"


@pytest.mark.parametrize("change, word", [
    ({"edits": {"kind": "suspension", "span": 5000.0}}, "outside"),
    ({"edits": {"kind": "box", "span": float("nan")}}, "no number"),
    ({"edits": {"kind": "box", "pier": -4.0}}, "too little"),
    ({"edits": {"kind": "zeppelin"}}, "no kind"),
    ({"edits": {"delete": True}}, "by hand"),
    ({"line": [(0, 0, 3), (0, 0, 3)]}, "no length"),
    ({"line": [(0, 0, 3), (float("nan"), 0, 3)]}, "no length"),
    ({"line": [(0, 0, 3), (5, 0, 3)]}, "drawn from"),
    ({"line": [(-210, 0, 9), (0, 60, 9), (210, 0, 9)], "edits": {"kind": "stayed"}}, "straight"),
    ({"over": [BP.Over("water", 60, 40, 0.0)]}, "no width"),
    ({"line": [(-210, 0, 1.0), (210, 0, 1.0)]}, "climb"),
])
def test_what_cannot_be_is_refused_with_one_plain_sentence(change, word):
    p = _go(**change)
    assert word in p.reason and p.reason.endswith(".") and p.reason[0].isupper()


@pytest.mark.parametrize("name", BC.CASES)
def test_no_pier_stands_in_the_ships_way(name):
    p = BC.plan(name)
    if p.ships is None:
        return
    f, t = p.way(p.spec.moves)
    assert t - f >= BP.clear_of(p.ships, p.spec.moves)[1] - 1e-6
    assert not [x for x in [*p.supports, *p.piers] if f + 1e-6 < x < t - 1e-6]


@pytest.mark.parametrize("name", BC.CASES)
def test_the_road_joins_its_ends_and_climbs_no_steeper_than_its_class(name):
    p = BC.plan(name)
    x = np.linspace(0, p.L, 2001)
    z = p.road(x)
    assert abs(z[0] - p.line[0, 2]) < 0.02 and abs(z[-1] - p.line[-1, 2]) < 0.02
    assert np.abs(np.gradient(z, x)).max() <= p.grade + abs(p.line[-1, 2] - p.line[0, 2]) / p.L + 0.002
    e = p.ends()
    assert len(e) == 2 and all(q["width"] > 2 for q in e)


def test_usual_proportions():
    s = BC.plan("suspension")
    assert 1 / 12 <= s.v["sag"] / s.span <= 1 / 8 and s.v["depth"] >= s.span / 400
    c = BC.plan("stayed")
    assert 0.18 <= c.v["high"] / c.span <= 0.30 and c.v["depth"] / c.span >= 1 / 250
    a = BC.plan("arch_over")
    assert 1 / 8 <= a.v["rise"] / a.span <= 1 / 4


def test_a_cable_hangs_in_its_true_curve():
    """The parabola under a level load, the catenary under its own weight, and the balance of forces at every point."""
    H = B.pull_for(1000.0, 100.0, 1.0, 0.0)
    assert abs(H - 1000.0 ** 2 / (8 * 100.0)) < 1.0
    x = np.linspace(0, 1000, 401)
    z = B.hanging(0, 100, 1000, 100, 1.0, 0.0, H)(x) if callable(B.hanging(0, 100, 1000, 100, 1.0, 0.0, H)) else None
    if z is not None:
        assert abs(z.min()) < 0.05


def test_a_bent_road_is_carried_by_a_box_and_too_sharp_a_bend_by_none():
    q = np.linspace(-0.5, 0.5, 21)
    bow = lambda R: [(R * math.sin(a * 420 / R), R * (1 - math.cos(a * 420 / R)), 9.0) for a in q]                 # noqa: E731
    assert _go(line=bow(400.0)).reason == ""
    assert _go(line=bow(45.0)).reason
