"""Prep 0656: lift points and slings round a part in one set (``core/lifting_mixed``), against hand statics."""

import math
import time

import numpy as np
import pytest

from fresing_render.core import lifting_mixed as X
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN
from fresing_render.core import lifting_wrap as W
from test_lifting_wrap import box_beam
from test_lifting_wrap_spreader import BEAM_TOP, SP_MASS

G = W.G


def _end(name, x, L=3.0, kind=W.web_sling, node=None, hitch="choke"):
    V, T, _m, _c = box_beam()
    return W.End(name, V, T, np.array([x, 0.0, 0.30]), kind(2.0, L), hitch, pads=True, node=node or f"n{name}")


def _point(name, x, y=0.0, L=4.0, pitch=0.03, wll=2000.0, shackle=2.0, port=None, z=0.36):
    p = SN.LiftPoint(name, (x, y, z), (0.0, 1.0, 0.0), 0.022, 0.016)     # a plate along the beam, hole across
    return X.PointLeg("p" + name, p, SN.Shackle.of_wll(shackle) if shackle else None, "l" + name, L, L, pitch, wll,
                      "s" + name if shackle else "", port)


def _up(mx, names):
    return {n: sum(l.force * math.cos(math.radians(l.angle)) for l in mx.wrap.hang.legs if l.name == n) for n in names}


def test_one_padeye_and_one_choke_to_a_hook_hang_level_and_carry_by_the_levers():
    _V, _T, m, cog = box_beam()
    mx = X.solve([_end("A", -0.8)], [_point("1", 1.2)], m, cog, [0.0, 0.0, 5.0])
    assert not mx.problems
    print(mx.rounds, mx.points[0].length, mx.wrap.hang.tilts, mx.words)
    assert mx.wrap.hang.tilts[0] < 0.6                       # level to within a chain link (30 mm over 2 m = 0.9 deg)
    up = _up(mx, "A1")
    assert sum(up.values()) == pytest.approx(m * G, rel=0.005)
    h = mx.wrap.hang                                          # hand statics: moments about each hung support
    a, b, c = mx.leg("A").bottom, mx.leg("1").bottom, h.cogs[0]
    H = h.hook
    assert np.linalg.norm((c - H)[:2]) < 2e-3                 # the CoG hangs under the hook
    ta, tb = math.tan(math.radians(mx.leg("A").angle)), math.tan(math.radians(mx.leg("1").angle))
    assert up["A"] == pytest.approx(m * G * tb / (ta + tb), rel=0.01)
    assert mx.planned == {"A": 1.0, "1": 1.0}                 # two supports: their own force
    assert a[0] < c[0] < b[0]


def test_a_strap_at_the_padeye_is_not_shortened_so_the_load_tilts():
    _V, _T, m, cog = box_beam()
    mx = X.solve([_end("A", -0.8)], [_point("1", 1.2, pitch=0.0)], m, cog, [0.0, 0.0, 5.0])
    assert mx.points[0].length == 4.0 and mx.wrap.hang.tilts[0] > 5.0


def test_three_supports_are_planned_as_two_carrying():
    _V, _T, m, cog = box_beam()
    pts = [_point("1", 1.5, 0.15), _point("2", 1.5, -0.15)]
    mx = X.solve([_end("A", -1.0)], pts, m, cog, [0.0, 0.0, 6.0])
    assert not mx.problems
    up = _up(mx, "A12")
    assert sum(up.values()) == pytest.approx(m * G, rel=0.005)
    assert up["1"] == pytest.approx(up["2"], rel=0.02)
    assert mx.planned["A"] == pytest.approx(1.0, abs=0.03)     # alone at its end: statics give it
    for n in "12":                                             # C3 'rigid': half the load (more than their end's 0.4 W)
        assert mx.planned[n] * up[n] == pytest.approx(m * G / 2, rel=0.01)
    assert any("two carrying" in w for w, _s in mx.words)
    near = X.solve([_end("A", -1.6)], [_point("1", 0.8, 0.15), _point("2", 0.8, -0.15)], m, cog, [0, 0, 6.0])
    up = _up(near, "A12")                                      # the padeyes nearer the CoG: one alone takes 2/3 W
    assert near.planned["1"] * up["1"] == pytest.approx(up["1"] + up["2"], rel=0.05)
    eq = X.solve([_end("A", -1.0)], [_point("1", 1.5, 0.15), _point("2", 1.5, -0.15)], m, cog, [0, 0, 6.0],
                 mode="equalised")
    assert eq.planned["1"] * _up(eq, "1")["1"] == pytest.approx(m * G / 3, rel=0.01)


def _plan(bottom):
    return {"mass": SP_MASS, "cog": [0, 0, 0], "top": BEAM_TOP, "bottom": bottom, "top_lengths": 2.0,
            "ports": {"nA": 0}, "extra": {}, "between": {}}


def test_one_padeye_and_one_choke_under_a_beam_hang_plumb_and_level():
    _V, _T, m, cog = box_beam()
    bottom = [[-1.2, 0.0, 0.0], [1.2, 0.0, 0.0]]
    mx = X.solve([_end("A", -1.2)], [_point("1", 1.2, port=1)], m, cog, [0.0, 0.0, 8.0], plan=_plan(bottom))
    assert not mx.problems and not mx.blocked, (mx.problems, mx.words)
    h = mx.wrap.hang
    assert h.tilts[0] < 0.6 and h.tilts[1] < 0.6
    assert mx.leg("A").angle < 1.5 and mx.leg("1").angle < 1.5
    up = _up(mx, "A1")
    assert up["A"] == pytest.approx(m * G / 2, rel=0.02) and up["1"] == pytest.approx(m * G / 2, rel=0.02)
    tops = sum(_up(mx, mx.wrap.spreader.top_legs).values())
    assert tops == pytest.approx((m + SP_MASS) * G, rel=0.005)


def test_what_does_not_go_is_said():
    _V, _T, m, cog = box_beam()
    small = X.solve([_end("A", -0.8)], [_point("1", 1.2, shackle=8.5)], m, cog, [0.0, 0.0, 5.0])
    assert small.blocked and any("does not go through the hole" in w for w, s in small.words if s == "bad")
    weak = X.solve([_end("A", -0.8)], [_point("1", 1.2, wll=300.0)], m, cog, [0.0, 0.0, 5.0])
    assert weak.blocked
    with pytest.raises(W.WrapError, match="or none of them"):
        X.solve([_end("A", -1.2)], [_point("1", 1.2)], m, cog, [0, 0, 8.0], plan=_plan([[-1.2, 0, 0], [1.2, 0, 0]]))


def test_a_basket_is_one_support():
    _V, _T, m, cog = box_beam()
    mx = X.solve([_end("A", -0.8, 5.0, hitch="basket")], [_point("1", 1.0)], m, cog, [0.0, 0.0, 5.0])
    assert not mx.problems and mx.planned == {"A": 1.0, "1": 1.0}


def test_the_sets_ends_are_read_for_the_solve():
    g = LS.Graph()
    hook = g.add("crane_hook")
    ml = g.add("master_link", wll=3.0, mass=2.0)
    g.link(hook, ml)
    c = g.add("chain", grade=8, diameter=10, length=4.0)
    s = g.add("shackle", wll=2.0, style="bow")
    p = g.add("lift_point", name="A")
    g.link(ml, c, 0), g.link(c, s), g.link(s, p)
    w = g.add("web_sling", wll=2.0, length=3.0)
    r = g.add(LS.ROUND_PART, name="A", hitch="choke")
    g.link(ml, w, 1), g.link(w, r)
    pt = SN.LiftPoint("1", (1.2, 0, 0.36), (0, 1, 0), 0.022, 0.016)
    [pl] = X.point_legs(g, {p: pt})
    assert pl.length == 4.0 and pl.pitch == pytest.approx(0.03) and pl.shackle.wll == 2000.0 and pl.port is None


def test_time():
    _V, _T, m, cog = box_beam()
    out = {}
    for nm, kw in (("hook", {}), ("beam", {"plan": _plan([[-1.2, 0.0, 0.0], [1.2, 0.0, 0.0]])})):
        ms = []
        for _ in range(3):
            pt = _point("1", 1.2, port=1 if kw else None)
            t = time.perf_counter()
            mx = X.solve([_end("A", -1.2)], [pt], m, cog, [0, 0, 8.0 if kw else 5.0], **kw)
            ms.append((time.perf_counter() - t) * 1000)
        out[nm] = (round(min(ms)), mx.rounds)
    print("ms, rounds", out)
    assert out["hook"][0] < 2000
