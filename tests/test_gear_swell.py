"""Task 0858g: the passive heave unit as gear – the made-up sizes, the hand sums for three loads, the words when the
load is outside the range or the stroke ends, where it may hang in a set, and what it weighs and rates."""

from __future__ import annotations

import math

import pytest

from fresing_render.core import gear_layout as GL
from fresing_render.core import gear_points as GP
from fresing_render.core import gear_swell as SW
from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_set as LS


def _unit(cls, **extra):
    return SW.unit_of({"ref": f"builtin:{cls}", **extra})


def _set(ref="builtin:HU-30"):
    g = LS.Graph()
    hook = g.add("crane_hook", wll=50.0)
    unit = g.add("heave_unit", ref=ref)
    sling = g.add("chain", grade=8, diameter=16, length=3.0)
    point = g.add("lift_point", name="A")
    for a, b in ((hook, unit), (unit, sling), (sling, point)):
        g.link(a, b)
    return g, unit


def test_three_made_up_sizes():
    items = [i for i in LG.catalogue() if i.kind == "heave_unit"]
    assert [i.path for i in items] == ["builtin:HU-10", "builtin:HU-30", "builtin:HU-80"]
    assert all(not i.problems and "sample" in i.data.get("source", "") for i in items)
    for it in items:
        u = SW.unit_of({"ref": it.path})
        assert u.load_min < u.load_max and u.stroke > 0 and u.mass > 0 and u.period > 1


def test_hand_sums_for_three_loads():
    """HU-10: piston 125 mm (A = pi x 0.0625^2 = 0.012272 m2), gas 150 l = 0.15 m3, gas exponent 1.4.
    V / A = 12.223 m; own period 2 pi sqrt(12.223 / (1.4 x 9.81)) = 5.93 s; stroke 1.5 m between 3.0 and 4.5 m."""
    u = _unit("HU-10")
    assert u.va == pytest.approx(12.223, abs=0.001)
    assert u.period == pytest.approx(2 * math.pi * math.sqrt(12.2231 / (1.4 * 9.80665)), abs=0.005)
    assert u.period == pytest.approx(5.93, abs=0.01)
    # 1. the gas charged for this load: it sits in the middle of the stroke
    p = SW.position(u, 10000.0)
    assert (p.length, p.out, p.end) == (pytest.approx(3.75), pytest.approx(0.0), "")
    # 2. 10.5 t on a unit charged for 10 t: x = V/A x (1 - 10 / 10.5) = 12.223 x 0.047619 = 0.582 m out
    charged = _unit("HU-10", charged=10.0)
    p = SW.position(charged, 10500.0)
    assert p.length == pytest.approx(3.75 + 12.2231 * (1 - 10 / 10.5), abs=0.002) and p.end == ""
    # 3. 12 t on it: 12.223 x (1 - 10/12) = 2.04 m, past the half stroke of 0.75: fully out
    p = SW.position(charged, 12000.0)
    assert p.end == "out" and p.length == pytest.approx(4.5)
    # and 2 t on a unit charged for 3 t (the smallest it takes): x = 12.223 x (1 - 3/2) < -0.75: fully in
    p = SW.position(_unit("HU-10", charged=3.0), 2000.0)
    assert p.end == "in" and p.length == pytest.approx(3.0)


def test_the_words():
    u = _unit("HU-30")
    assert SW.words(u, 20000.0) == []
    heavy = SW.words(u, 45000.0)
    assert heavy[0][1] == "bad" and "choose a bigger one" in heavy[0][0]
    assert any("fully out" in w for w, _s in heavy)
    light = SW.words(u, 8000.0)
    assert any("at least 10 t" in w for w, _s in light) and any("fully in" in w for w, _s in light)
    assert all("safe" not in w.lower() for w, _s in heavy + light)


def test_own_numbers():
    g, nid = _set()
    node = g.node(nid)
    node.update(period=9.0, mass=4000.0, length_in=2.0, length_out=5.0)
    u = SW.unit_of(node)
    assert u.period == pytest.approx(9.0, abs=1e-6) and u.mass == 4000.0 and u.stroke == pytest.approx(3.0)
    node.update(length_in=5.0, length_out=4.0)
    assert "rod out" in SW.unit_of(node).problems[0]


def test_in_a_set_it_hangs_under_the_hook_and_weighs():
    g, nid = _set()
    assert LS.problems(g, 1, solving=True) == []
    u = SW.unit_of(g.node(nid))
    assert LS.mass(g) >= u.mass
    assert GP.as_gear(g)[0].master_link == pytest.approx(u.mass, rel=0.05)
    r = LS.rate(g, angles=0.0, load=8000.0)
    assert r.rating is not None and r.rating <= u.load_max
    # under a sling: refused in words; two of them: refused
    bad = LS.Graph()
    hook = bad.add("crane_hook", wll=50.0)
    s = bad.add("chain", grade=8, diameter=16, length=3.0)
    unit = bad.add("heave_unit", ref="builtin:HU-30")
    bad.link(hook, s)
    bad.link(s, unit)
    assert any(LS.UNIT_PLACE in p for p in LS.problems(bad, 1))
    two, first = _set()
    second = two.add("heave_unit", ref="builtin:HU-10")
    two.link(two.parents(first)[0] if hasattr(two, "parents") else GL.parents(two, first)[0], second)
    assert any(LS.UNIT_ONE in p for p in LS.problems(two, 1))


def test_the_strip_offers_it():
    groups = dict(GL.strip_items())
    assert [i[1] for i in groups["Heave units"]] == ["Heave unit 10 t", "Heave unit 30 t", "Heave unit 80 t"]


def test_dropped_on_a_hook_that_holds_gear_it_goes_into_the_line():
    g = LS.Graph()
    hook = g.add("crane_hook", wll=50.0)
    link = g.add("master_link", wll=30.0)
    g.link(hook, link)
    d = GL.decide(g, hook, "heave_unit")
    assert (d.ok, d.how, d.child) == (True, "between", link)
    nid = GL.apply(g, d, "heave_unit")
    assert GL.kids(g, hook) == [nid] and GL.kids(g, nid) == [link]
    two = LS.Graph()
    hook = two.add("crane_hook", wll=50.0)
    for _ in range(2):
        two.link(hook, two.add("shackle", wll=30.0))
    d = GL.decide(two, hook, "heave_unit")
    assert not d.ok and "master link" in d.message
