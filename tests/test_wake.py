"""Task 0838a: the wake's core (core/wake.py) – the track, the passage map, the closed form, the fields, the cache folder.
The sails are the study's (tasks/0597/wake/scenarios.py), its NumPy tests are here on the new module."""

import json
import math
import re
import os

import numpy as np
import pytest

import steady
from fresing_render.core import vessel_work as VW
from fresing_render.core import wake as W

SHIP = W.Hull(length=119.84, hb=13.5, props=((5.5, 6.5, 3.4), (5.5, -6.5, 3.4)), foam_fade=4.0)
RIB = W.Hull(length=9.0, hb=1.3, props=((0.0, 0.0, 0.5),), foam_fade=4.0)
HL = SHIP.length / 2
KN = W.KNOT


def sail(pieces, dt=0.25, x0=0.0, y0=0.0, psi0=0.0, kn0=0.0, **kw):
    """A track from pieces: ("straight", s, knots) · ("turn", degrees to port, radius, knots) · ("speed", s, knots at the
    end) · ("stop", s). Astern: knots < 0."""
    t, u, r = [0.0], [(pieces[0][-1] if pieces[0][0] in ("straight", "turn") else kn0) * KN], [0.0]
    for p in pieces:
        kn = 0.0 if p[0] == "stop" else p[-1]
        long = abs(math.radians(p[1])) * p[2] / abs(kn * KN) if p[0] == "turn" else p[1]
        n = max(int(round(long / dt)), 1)
        f = (np.arange(n) + 1.0) / n
        t += list(t[-1] + dt * (np.arange(n) + 1.0))
        u += list(u[-1] + (kn * KN - u[-1]) * W.smoothstep(0, 1, f)) if p[0] == "speed" else [kn * KN] * n
        w = np.minimum(1.0, np.minimum(np.arange(n) + 1.0, n - np.arange(n)) * dt / 8.0)      # the rudder goes over in 8 s
        r += list(w * math.radians(p[1]) / (w.sum() * dt)) if p[0] == "turn" else [0.0] * n
    t, u, r = np.array(t), np.array(u), np.array(r)
    psi = psi0 + np.cumsum(np.concatenate([[0.0], r[1:] * np.diff(t)]))
    x, y = x0 + W._summed(u * np.cos(psi), t), y0 + W._summed(u * np.sin(psi), t)
    return W.track(t, x, y, psi, u, np.zeros(len(t)), **kw)


def turn():
    return sail([("straight", 90, 10), ("turn", 90, 300, 10), ("straight", 45, 10), ("speed", 45, 0), ("stop", 120)],
                x0=-520.0, y0=-250.0)


def circle():
    return sail([("straight", 60, 10), ("turn", 450, 200, 10), ("straight", 100, 10)])


def made(tr, hull=SHIP, **kw):
    p = W.passages(tr, hull, always_map=True, **kw)
    assert p.kind == W.MAP
    return p


def near(m, n, rng, far=120.0):
    """Places within ``far`` of the way."""
    q = m.line["q"]
    k = rng.integers(0, len(q) - 1, n)
    f = rng.random(n)[:, None]
    return ((q[k, :2] + (q[k + 1, :2] - q[k, :2]) * f) + rng.uniform(-far, far, (n, 2)) * 0.7).T


# ---------------------------------------------------------------------------
# the map
# ---------------------------------------------------------------------------

def test_map_of_a_turn_matches_brute_force():
    m = made(turn()).map
    assert m.texel == 2.0 and m.first is None
    x, y = near(m, 400, np.random.default_rng(3))
    _first, last = W.exact(m, x, y)
    r = m.read(x, y)
    ok = np.isfinite(last[:, 0]) & (np.abs(last[:, 0]) < m.reach - 4)
    assert ok.sum() > 250
    assert np.abs(r.d[ok] - last[ok, 0]).max() < 0.08
    assert np.abs((r.T[ok] - last[ok, 1]) * last[ok, 3]).max() < 0.5
    fast = last[ok, 3] > 4.0
    assert fast.sum() > 150 and np.abs((r.T[ok] - last[ok, 1])[fast]).max() < 0.1
    assert np.abs(r.s[ok] - last[ok, 2]).max() < 0.3
    assert np.abs(r.U[ok] - last[ok, 3]).max() < 0.1


def test_round_a_bend_the_map_reads_the_arc_not_the_chords():
    R, v = 200.0, 6.0
    t = np.arange(0.0, 0.6 * 2 * math.pi * R / v, 0.25)
    a = v * t / R
    # (a hull so short that her stern is on the circle of her middle)
    m = made(W.track(t, R * np.sin(a), R * (1 - np.cos(a)), a, np.full(len(t), v), np.zeros(len(t))),
             W.Hull(length=0.02, hb=2.0)).map
    assert m.first is None and 20 < len(m.line["s"]) < 400
    rng = np.random.default_rng(11)
    ang, r = rng.uniform(0.15, 0.6 * 2 * math.pi - 0.15, 500), R + rng.uniform(-120.0, 120.0, 500)
    g = m.read(r * np.sin(ang), R - r * np.cos(ang))
    before = (ang < 0.9) & (r > R + 20)                         # (outside the bend the lead-in's straight is near too)
    ok = ~before
    assert ok.sum() > 350
    assert np.abs(g.d - (R - r))[ok].max() < 0.04               # port + = the inside of a turn to port
    assert np.abs(g.s - R * ang)[ok].max() < 0.2
    assert np.abs(g.T - R * ang / v)[ok].max() < 0.04


def test_the_trail_ends_at_a_stop_and_keeps_ageing():
    tr = turn()
    p = made(tr)
    w = W._trail_way(tr, SHIP)
    stop, end = tr.t[np.argmax(tr.u < 1e-9)], tr.t[-1]
    assert end - stop > 100.0
    r = p.read(w.x[-1], w.y[-1] - 6.0)                          # (she ends heading +y)
    assert abs(r.d) < 0.3 and r.T < stop + 0.5                  # passed BEFORE the stop, not at the end
    assert p.way_at(stop + 1.0) == pytest.approx(p.way_at(end), abs=1e-6)
    early, late = (W.fields(p, w.x[-1], w.y[-1] - 100.0, stop + s, SHIP) for s in (5.0, 125.0))
    assert late["age"] == pytest.approx(early["age"] + 120.0, abs=1e-3)
    assert 0.3 < late["slick"] < early["slick"] * 0.8 and late["foam"] < 0.02 < early["foam"]
    f = W.fields(p, w.x[-1], w.y[-1] + 2 * HL + 30.0, end, SHIP)
    assert all(f[k] == 0.0 for k in ("foam", "slick", "bubbles", "kelvin"))
    assert abs(W.fields(p, w.x[-1], w.y[-1] - 40.0, end, SHIP)["kelvin"]) == 0.0      # her waves have calmed down


def test_a_stop_in_the_middle_keeps_both_times():
    tr = sail([("straight", 60, 10), ("speed", 30, 0), ("stop", 200), ("speed", 30, 10), ("straight", 100, 10)])
    p = made(tr, W.Hull(length=119.84, hb=13.5, trail=0.5))
    w = W._trail_way(tr, SHIP)
    k = int(np.searchsorted(tr.t, 100.0))
    x = w.x[k]
    r = p.read(np.array([x - 8.0, x + 8.0]), np.zeros(2))
    assert r.T[0] < 90.5 and r.T[1] > 290.0
    i = np.where(np.diff(p.map.line["s"]) > 0)[0]
    pause = p.map.line["out"] - p.map.line["q"][:, W.TIME]
    assert pause.max() == pytest.approx(200.0, abs=1.5) and len(i) > 4


def test_a_way_that_crosses_itself_keeps_both_passages():
    tr = circle()
    p = made(tr)
    m, w = p.map, W._trail_way(tr, SHIP)
    assert p.layers == ("last", "first")
    i = np.arange(0, len(w.x), 8)
    dist = np.hypot(w.x[i][:, None] - w.x[i][None], w.y[i][:, None] - w.y[i][None])
    dist[(i[None] - i[:, None]) <= 400] = np.inf
    a, c = (int(i[k]) for k in np.unravel_index(np.argmin(dist), dist.shape))
    assert dist.min() < 3.0
    x, y, t1, t2 = w.x[a], w.y[a], tr.t[a], tr.t[c]
    f, last = m.read(x, y, "first"), m.read(x, y)
    assert abs(f.d) < 2.5 and abs(last.d) < 2.5
    assert f.T == pytest.approx(t1, abs=1.5) and last.T == pytest.approx(t2, abs=1.5)
    mid = W.fields(p, x, y, (t1 + t2) / 2, SHIP)                # the older wake shows until the younger comes
    assert mid["slick"] > 0.5 and mid["age"] == pytest.approx((t2 - t1) / 2, abs=1.5)
    late = W.fields(p, x, y, t2 + 20.0, SHIP)
    assert late["foam"] > 0.3 and late["age"] == pytest.approx(20.0, abs=1.5)
    px, py = near(m, 300, np.random.default_rng(5), 100.0)
    first, last = W.exact(m, px, py)
    r1, r2 = m.read(px, py, "first"), m.read(px, py)
    two = np.isfinite(first[:, 0]) & (np.abs(first[:, 1] - last[:, 1]) > 30.0) & (np.abs(first[:, 0]) < 100.0) \
        & (np.abs(last[:, 0]) < 100.0)
    assert two.sum() > 20
    for r, e in ((r1, first), (r2, last)):
        good = two & (np.abs(r.d - e[:, 0]) < 0.3)
        assert good.sum() > 0.9 * two.sum() and np.abs((r.T - e[:, 1])[good]).max() < 1.0


def test_outside_the_picture_and_far_from_the_way_there_is_nothing():
    p = made(turn())
    m = p.map
    h, w = m.shape
    for e in (m.last[0], m.last[-1], m.last[:, 0], m.last[:, -1]):
        assert np.all(e[:, 0] == np.float32(W.SENTINEL * m.reach))
    for x, y in ((1e5, 1e5), (-1e5, 40.0), (3000.0, -3000.0)):
        assert m.read(x, y).d == pytest.approx(W.SENTINEL * m.reach)
        f = W.fields(p, x, y, 300.0, SHIP, load=1.0)
        assert all(f[k] == 0.0 for k in W.FIELDS if k != "late")
    d = np.array([m.reach, m.reach + 1.0, 2 * m.reach])
    for fn in (W.foam, W.bubbles, W.slick):
        assert np.all(fn(d, 10.0, 5.0, SHIP) == 0.0)


def test_no_hairline_of_foam_where_two_passages_or_the_edge_meet():
    """d jumps from −154 to +300 there: the smooth reading alone runs through 0 and draws a line of foam."""
    p = made(circle())
    t = p._t[-1]
    m = p.map
    rng = np.random.default_rng(8)
    n = 120_000
    a, b = rng.uniform(0, m.shape[1] * m.texel, n) + m.x0, rng.uniform(0, m.shape[0] * m.texel, n) + m.y0
    c, s = math.cos(m.angle), math.sin(m.angle)
    x, y = a * c - b * s, a * s + b * c
    far = np.ones(n, bool)                                      # places further than 90 m from every piece of the way
    q = m.line["q"]
    way = np.linspace(m.line["s"][0], m.line["s"][-1], 1200)
    wx, wy = np.interp(way, m.line["s"], q[:, 0]), np.interp(way, m.line["s"], q[:, 1])
    for i in range(0, n, 20_000):
        k = slice(i, i + 20_000)
        far[k] = np.hypot(x[k][:, None] - wx, y[k][:, None] - wy).min(axis=1) > 90.0
    assert far.sum() > 20_000
    f = W.fields(p, x[far], y[far], t, SHIP, water=True)
    assert f["foam"].max() == 0.0 and f["bubbles"].max() == 0.0 and f["slick"].max() == 0.0


def test_the_picture_is_turned_along_a_slanting_course_and_never_too_big():
    a = math.radians(40.0)
    t = np.arange(0.0, 60.0, 0.5)
    v = 10 * KN
    m = made(W.track(t, v * t * math.cos(a), v * t * math.sin(a), a, v, 0.0)).map
    assert m.shape[0] < 250 and m.angle == pytest.approx(a, abs=1e-6)
    r = m.read(50 * math.cos(a) - 7 * math.sin(a), 50 * math.sin(a) + 7 * math.cos(a))
    assert r.d == pytest.approx(7.0, abs=1e-3) and r.s == pytest.approx(50 + HL, abs=1e-2)
    fast = made(W.ahead([0, 60], [45, 45]), W.Hull(length=24.0, hb=3.0, trail=2.0)).map
    assert max(fast.shape) <= W.MAX_SIDE and fast.shape[0] * fast.shape[1] <= W.MAX_TEXELS and fast.texel > 2.0


def test_the_map_is_quick():
    """Limits of the brief on the web machine: 10 min straight 0.2 s, a bend 0.6 s, a loop 3 s."""
    for tr, most in ((W.ahead([0, 600], [10, 10]), 0.2), (turn(), 0.6), (circle(), 3.0)):
        took, yard = steady.best(lambda tr=tr: made(tr), 4)
        assert steady.scaled(took, yard) < most, (took, yard, most)


# ---------------------------------------------------------------------------
# straight at one speed: no map
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("knots, heading, current", [(10.0, 0.0, (0.0, 0.0)), (4.0, 2.2, (0.0, 0.0)),
                                                     (10.0, -0.7, (-0.6, 0.8)), (0.0, 0.5, (-1.0, 0.7)),
                                                     (-3.0, 1.0, (0.0, 0.0))])
def test_the_closed_form_and_the_map_give_the_same_water(knots, heading, current):
    tr = W.ahead([0, 120], [knots, knots], heading, 30.0, -12.0, current)
    a, b = W.passages(tr, SHIP), made(tr)
    assert a.kind == W.STRAIGHT and a.map is None
    m = b.map
    x, y = near(m, 1500, np.random.default_rng(1), 190.0)
    r, e = a.read(x, y), b.read(x, y)
    ok = (np.abs(r.d) < a.reach) & (r.s > -a.lead_s * a.U + 3) & (r.s < a.way_at(120.0) + SHIP.length)
    assert ok.sum() > 600 and a.reach == b.reach
    assert np.abs(r.d - e.d)[ok].max() < 0.02 and np.abs(r.s - e.s)[ok].max() < 0.02
    assert np.abs(r.T - e.T)[ok].max() < 0.1 and np.abs(r.U - e.U)[ok].max() < 0.01
    assert np.abs(r.beam - e.beam)[ok].max() < 0.01 and np.abs(r.lead - e.lead)[ok].max() < 0.01
    for t in (0.0, 47.0, 120.0):
        f, g = (W.fields(p, x[ok], y[ok], t, SHIP, load=0.7, water=True) for p in (a, b))
        edge_on = (np.abs(f["age"]) < 0.2) | (np.abs(f["xs"]) < 0.1)      # (the very moment she passes: on or off)
        for k in W.FIELDS:
            assert np.abs(f[k] - g[k])[~edge_on].max() < 0.02, k


def test_the_slider_works_live_without_a_build():
    """One key, one speed: the water in the scene stands still behind the vessel at any time."""
    for kn in (3.0, 10.0, 14.0):
        p = W.passages(W.ahead([0.0], [kn], 0.0, 5.0, 2.0), SHIP)
        assert p.kind == W.STRAIGHT
        x = np.linspace(-900.0, 60.0, 300)
        a, b = (W.fields(p, x, 9.0, t, SHIP, load=0.5) for t in (0.0, 1234.5))
        for k in W.FIELDS:
            assert np.allclose(a[k], b[k], atol=1e-6), k
        assert np.allclose(a["xs"], 5.0 - HL - x, atol=1e-6)
        want = W.kelvin(5.0 + HL - x, 7.0, kn * W.KNOT, SHIP)
        assert np.abs(a["kelvin"] - want * W.kelvin_now(kn))[np.abs(x) < 1e9].max() < 1e-6


def test_ahead_with_a_changing_speed_needs_a_map_and_stands_still_in_the_scene():
    tr = W.ahead([0, 30, 60, 100], [10, 10, 0, 0], 0.3, 10.0, 20.0)
    p = W.passages(tr, SHIP)
    assert p.kind == W.MAP
    assert p.way_at(100.0) == pytest.approx(10 * KN * 45.0, abs=0.05)        # (the ramp's area)
    for t in (0.0, 40.0, 100.0):
        ox, oy = p.shift_at(t)
        assert math.hypot(ox, oy) == pytest.approx(p.way_at(t), abs=1e-6)     # one keyed number serves both
        bx, by = 10.0 - (HL + 30) * math.cos(0.3), 20.0 - (HL + 30) * math.sin(0.3)
        assert W.fields(p, bx, by, t, SHIP)["xs"] == pytest.approx(30.0, abs=0.05)
    assert W.fields(p, bx, by, 100.0, SHIP)["age"] > 40.0


# ---------------------------------------------------------------------------
# the first frame
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("trail", [0.5, 1.0, 2.0])
def test_a_ship_already_sailing_has_her_whole_trail_at_the_first_frame(trail):
    h = W.Hull(length=119.84, hb=13.5, trail=trail)
    p = made(turn(), h)
    assert p.lead_s >= W.LIFE[1] * trail
    U = 10 * KN
    x = -520.0 - HL - U * np.array([30.0, 0.5 * W.LIFE[0] * trail, 0.98 * W.LIFE[1] * trail, 1.05 * W.LIFE[1] * trail])
    s = W.fields(p, x, -250.0, 0.0, h)["slick"]
    assert s[0] > 0.7 and s[1] > 0.3 and s[2] < 0.01 and s[3] == 0.0
    # … and never a step in the lane where the lead-in ends
    xs = np.linspace(x[3], x[0], 4000)
    s = W.fields(p, xs, -250.0, 0.0, h)["slick"]
    assert np.abs(np.diff(s)).max() < 0.02


def test_a_start_from_standstill_grows_the_trail():
    p = made(sail([("stop", 20), ("speed", 40, 10), ("straight", 60, 10)]))
    assert p.lead_s == 0.0
    x = np.linspace(-2000.0, 300.0, 3000)
    assert max(W.fields(p, x, 0.0, 10.0, SHIP)[k].max() for k in ("foam", "slick", "bubbles", "arms")) == 0.0
    f = W.fields(p, x, 0.0, 120.0, SHIP)
    assert f["slick"].max() > 0.7 and f["slick"][x < -HL - 1.0].max() == 0.0


# ---------------------------------------------------------------------------
# astern, sideways, still, odd tracks
# ---------------------------------------------------------------------------

def test_sailing_astern_the_stern_leaves_the_trail_and_leads():
    tr = sail([("straight", 200, -4)])
    p = made(tr)
    assert p.map.lead == pytest.approx(0.0, abs=1e-9) and p.map.beam == pytest.approx(13.5)
    x_stern = -4 * KN * 200 - HL
    f = W.fields(p, np.array([x_stern - 5.0, x_stern + 5.0, x_stern + SHIP.length + 20.0]), 0.0, 200.0, SHIP, load=1.0)
    assert f["foam"][0] == 0.0 and f["foam"][1] > 0.1 and f["slick"][2] > 0.5       # nothing ahead of the leading end
    assert f["kelvin"][0] == 0.0 and np.all(f["churn"] == 0.0)
    assert f["xs"][2] == pytest.approx(SHIP.length + 20.0, abs=0.05)


def test_ahead_then_astern_keeps_the_older_wake_below_the_younger():
    tr = sail([("straight", 60, 10), ("speed", 30, 0), ("speed", 30, -6), ("straight", 60, -6)])
    p = made(tr)
    assert p.layers == ("last", "first") and p.map.wide is not None                # (lead: her length, then 0)
    assert p.map.wide.min(axis=(0, 1))[0] > 0.0 and p.map.wide.min(axis=(0, 1))[2] > 0.0     # (a width to divide by)
    w = W._trail_way(tr, SHIP)
    x = w.x[int(np.searchsorted(tr.t, 60.0))]
    first, last = p.read(x, 0.0, "first"), p.read(x, 0.0)
    assert first.T == pytest.approx(60.0, abs=1.0) and last.T > 100.0
    assert first.lead == pytest.approx(SHIP.length, abs=0.5) and last.lead == pytest.approx(0.0, abs=0.5)
    turn_back = w.x.max()                                       # nothing past the place where she turned back
    f = W.fields(p, turn_back + np.array([2.0, 10.0, 30.0]), 0.0, tr.t[-1], SHIP, load=1.0)
    assert max(f[k].max() for k in ("foam", "bubbles", "slick", "churn")) < 0.02
    assert W.fields(p, x, 0.0, last.T - 5.0, SHIP)["age"] == pytest.approx(last.T - 65.0, abs=1.0)


@pytest.mark.parametrize("deg", [0.0, 20.0, 45.0, 90.0, 135.0, 180.0, -60.0])
def test_a_hull_going_sideways_leaves_a_band_as_wide_as_she_is_seen(deg):
    a = math.radians(deg)
    v = 3 * KN
    t = np.arange(0.0, 400.0, 1.0)
    # she goes along +x, her bow turned by ``deg`` from the way she goes
    tr = W.track(t, v * t, 0.0 * t, -a, v * math.cos(a), v * math.sin(a))
    p = made(tr)
    seen = SHIP.hb * abs(math.cos(a)) + HL * abs(math.sin(a))
    assert p.map.wide is None and p.map.beam == pytest.approx(seen, rel=1e-6) and p.reach >= 1.8 * seen
    # young and in the middle of her way when she goes square to it
    f = W.half_width(1e-6, v, SHIP, p.map.beam)
    assert f == pytest.approx(seen)
    if deg == 90.0:
        assert p.map.lead == pytest.approx(SHIP.hb)
        assert abs(p.read(100.0, 0.0).d) < 1e-3
        s = W.fields(p, 100.0, np.array([0.8 * seen, -0.8 * seen, 1.9 * seen]), 250.0, SHIP)["slick"]
        assert s[0] > 0.2 and s[1] == pytest.approx(s[0]) and s[2] == 0.0


def test_lying_still_and_one_frame():
    t = np.arange(0.0, 10.0, 0.04)
    for tr in (W.track(t, 0 * t + 5, 0 * t, 0.0, 0 * t, 0 * t), W.track(0.0, 1.0, 2.0, 0.3), W.ahead([0], [0.0]),
               W.track(t, 5 + 1e-5 * np.sin(99 * t), 0 * t, 0.0, 0 * t, 0 * t)):
        p = W.passages(tr, SHIP)
        assert p.kind == W.STILL and p.way_at(5.0) == pytest.approx(0.0, abs=1e-6)
        f = W.fields(p, np.linspace(-300, 300, 50), 3.0, 4.0, SHIP, load=1.0)
        assert all(np.all(f[k] == 0.0) for k in W.FIELDS if k != "late")
    one = W.passages(W.track(7.0, 1.0, 2.0, 0.3, 5.0, 0.0), SHIP)
    assert one.kind == W.STRAIGHT and one.lead_s >= 900.0
    m = made(W.track(7.0, 1.0, 2.0, 0.3, 5.0, 0.0))
    x, y = 1.0 - (HL + 50) * math.cos(0.3), 2.0 - (HL + 50) * math.sin(0.3)
    for p in (one, m):
        f = W.fields(p, x, y, 7.0, SHIP)
        assert f["xs"] == pytest.approx(50.0, abs=0.02) and f["age"] == pytest.approx(10.0, abs=0.02)


def test_uneven_times_and_a_point_given_twice():
    rng = np.random.default_rng(2)
    a = turn()
    k = np.sort(np.unique(np.concatenate([[0, len(a.t) - 1], rng.integers(0, len(a.t), len(a.t) // 2)])))
    k = np.sort(np.concatenate([k, k[5:40], k[-3:]]))
    b = W.track(a.t[k], a.x[k], a.y[k], a.psi[k], a.u[k], a.v[k])
    assert len(b.t) == len(np.unique(k))
    p, q = made(a), made(b)
    x, y = near(p.map, 400, np.random.default_rng(6), 60.0)
    r, e = p.read(x, y), q.read(x, y)
    ok = (np.abs(r.d) < 100) & (r.U > 1.0)
    assert np.abs(r.d - e.d)[ok].max() < 0.25 and np.abs(r.T - e.T)[ok].max() < 0.3


def test_what_cannot_be_read_is_refused_in_words():
    t = np.arange(5.0)
    x = 5.0 * t
    ok = dict(t=t, x=x, y=0 * t, psi=0 * t, u=0 * t + 5, v=0 * t)
    W.track(**ok)
    for name in ok:
        for bad in (np.nan, np.inf):
            v = np.array(ok[name], float)
            v[3] = bad
            with pytest.raises(W.WakeError, match="not a number at point 4 of 5"):
                W.track(**{**ok, name: v})
    for change, words in ((dict(t=[0, 1, 3, 2, 4]), "times go back at point 4"),
                          (dict(t=[0, 1, 1, 3, 4]), "two places at once"),
                          (dict(x=x[:4]), "5 values of times but 4 of x"), (dict(v=None), "one of the two speeds"),
                          (dict(x="ship"), "not a list of numbers"), (dict(current=(2.0, 0.0)), "current missing"),
                          (dict(t=[], x=[], y=[], psi=[], u=[], v=[]), "no points")):
        with pytest.raises(W.WakeError, match=words):
            W.track(**{**ok, **change})
    for hull in (W.Hull(length=0.0), W.Hull(hb=float("nan")), W.Hull(foam_fade=0.0), W.Hull(trail=-1.0)):
        with pytest.raises(W.WakeError):
            W.passages(W.ahead([0], [5]), hull)


def test_the_current_carries_the_trail():
    """Bow into a 1 m/s current, holding her place: the water goes by at 1 m/s; a trail left at a place drifts off."""
    t = np.arange(0.0, 300.0, 0.5)
    tr = W.track(t, 0 * t, 0 * t, 0.0, 1.0, 0.0, current=(-1.0, 0.0))
    p = W.passages(tr, SHIP)
    assert p.kind == W.STRAIGHT and p.U == pytest.approx(1.0)
    for s in (0.0, 200.0):
        f = W.fields(p, -HL - 40.0, 0.0, s, SHIP)
        assert f["xs"] == pytest.approx(40.0, abs=1e-6) and f["age"] == pytest.approx(40.0, abs=1e-6)
    q = W.passages(W.ahead([0], [0.0], current=(-1.0, 0.0)), SHIP)                 # "Ahead" says the same
    g = W.fields(q, -HL - 40.0, 3.0, 11.0, SHIP)
    f = W.fields(p, -HL - 40.0, 3.0, 11.0, SHIP)
    assert all(f[k] == pytest.approx(g[k], abs=1e-9) for k in W.FIELDS)
    kw, drift = VW.water_frame(6.0, -0.4, 0.7)                                     # … and so does today's drift
    r = W.passages(W.ahead([0], [6.0], current=(-0.4, 0.7)), SHIP)
    assert r.U == pytest.approx(kw * KN) and r.course == pytest.approx(-drift)


# ---------------------------------------------------------------------------
# the fields
# ---------------------------------------------------------------------------

def test_foam_fades_as_the_apps_wake_and_the_others_last_minutes():
    kn, U = 10.0, 10.0 * KN
    assert W.foam_tau(U, SHIP) == pytest.approx((12 * kn + 20) / U, rel=1e-3)
    assert W.foam_tau(U, W.Hull(foam_fade=8.0)) == pytest.approx(2 * (12 * kn + 20) / U, rel=1e-3)
    a = np.array([1e-6, 30.0, 60.0, 180.0, 600.0, 900.0])
    f, b, s = (fn(0.0, a, U, SHIP) for fn in (W.foam, W.bubbles, W.slick))
    assert f[1] == pytest.approx(math.exp(-30 / 27.22), rel=2e-2) and f[3] < 0.002
    assert b[0] == pytest.approx(1.0, abs=1e-3) and 0.2 < b[2] < 0.4 and 0.05 < b[3] < 0.2 and b[4] < 0.01
    assert s[0] == pytest.approx(W.SLICK_FULL, rel=1e-3) and s[3] > 0.5 and 0.15 < s[4] < 0.3 and s[5] == 0.0
    w = W.half_width(np.array([60.0, 600.0]), U, SHIP)
    assert w[1] / w[0] == pytest.approx(10 ** 0.2, rel=1e-6) and 20.0 < w[0] < 30.0


def test_trail_scales_the_lifetimes_never_the_strength_at_the_stern():
    U, age = 10 * KN, np.linspace(0.5, 500, 200)
    long = W.Hull(length=SHIP.length, hb=SHIP.hb, props=SHIP.props, trail=2.0)
    none = W.Hull(length=SHIP.length, hb=SHIP.hb, props=SHIP.props, trail=0.0)
    for fn in (W.foam, W.bubbles, W.slick):
        # the same life at twice the age (compared far enough behind that the band is at its full white)
        far = age > 40
        assert np.allclose(fn(0.0, age, U, SHIP)[far], fn(0.0, 2 * age, U, long)[far], rtol=1e-6), fn.__name__
        assert fn(0.0, 1e-9, U, long) == pytest.approx(fn(0.0, 1e-9, U, SHIP), rel=1e-6)
        assert fn(0.0, 5.0, U, none) == 0.0
    x = np.linspace(1, 300, 50)
    assert np.array_equal(W.churn(6.5, x, 1.0, long), W.churn(6.5, x, 1.0, none))


def test_the_waves_start_at_bow_and_stern_below_froude_045_and_are_narrow_above():
    rng = np.random.default_rng(2)
    xb, y = rng.uniform(-20, 900, 3000), rng.uniform(-200, 200, 3000)
    L, tan = SHIP.length, math.tan(W.KELVIN)
    for kn in (3.0, 8.0, 14.0):
        z = np.abs(W.kelvin(xb, y, kn * KN, SHIP))
        assert z[(xb < 0.0) | (np.abs(y) > xb * tan + 1e-6)].max() == 0.0, kn
        (a, one), (b, two) = W.trains(xb, kn * KN, SHIP)
        assert np.allclose(a - b, W.STERN[0] * L) and one == 1.0 and two == W.STERN[1]
    # how high (``core.wave_high``): a RIB of 9 m at 30 knots some 0.2 … 0.6 m ten lengths behind, a bulk carrier's 0.2 … 1 m
    rib, bulk = W.Hull(9.0, 1.4), W.Hull(230.0, 16.0)
    for h, kn, back, lo, hi in ((rib, 30.0, 90.0, 0.2, 0.6), (bulk, 16.0, 1150.0, 0.1, 0.6)):
        X, Y = np.meshgrid(np.linspace(0.8 * back, 1.2 * back, 400), np.linspace(0.0, 0.35 * back, 500))
        Z = W.kelvin(X, Y, kn * KN, h)
        assert lo < np.ptp(Z) < hi, (h, np.ptp(Z))
    assert math.degrees(W.wake_angle(0.15)) == pytest.approx(math.degrees(W.KELVIN), abs=1e-6)
    for length, fr, deg in ((9.0, 1.369, 8.35), (24.0, 0.838, 13.63)):
        f = 25 * KN / math.sqrt(W.G * length)
        assert f == pytest.approx(fr, abs=2e-3) and math.degrees(W.wake_angle(f)) == pytest.approx(deg, abs=0.05)
    xs, ys = 60.0, np.linspace(0.5, 60.0 * math.tan(W.KELVIN), 400)
    env = np.array([np.abs(W.kelvin(xs + np.linspace(0, 8, 60), yy, 25 * KN, RIB)).max() for yy in ys])
    assert math.degrees(math.atan(ys[np.argmax(env)] / xs)) == pytest.approx(
        math.degrees(math.atan(W.RIDGE * math.tan(math.radians(8.35)))), abs=2.5)          # (the ridge's crest)


def test_churn_two_streams_run_into_one():
    beam = 2 * SHIP.hb
    a = W.churn(np.array([6.5, 0.0, -6.5]), 8.0, 1.0, SHIP)
    assert a[0] > 0.5 and a[2] > 0.5 and a[1] < 0.05
    far = W.churn(np.linspace(-30.0, 30.0, 61), 4.2 * beam, 1.0, SHIP)
    assert far[30] == far.max() > 0.2 and np.allclose(far, far[::-1]) and np.all(np.diff(far[30:]) <= 1e-12)
    assert W.churn(0.0, -1.0, 1.0, SHIP) == 0.0 and np.all(W.churn(np.array([6.5]), 8.0, 0.0, SHIP) == 0.0)


def test_trough_and_rooster_tail_only_when_planing():
    h, white = W.trough(0.0, np.array([1.0, 6.0, 12.5, 40.0]), 25 * KN, RIB)
    assert h[0] < -0.3 and h[2] > 0.4 and abs(h[3]) < 0.01 and white[2] > 0.8
    h, white = W.trough(0.0, np.array([1.0, 60.0]), 10 * KN, SHIP)
    assert np.all(h == 0.0) and np.all(white == 0.0)


# ---------------------------------------------------------------------------
# the cache folder
# ---------------------------------------------------------------------------

def test_the_map_is_kept_in_the_cache_folder(tmp_path, monkeypatch):
    folder = str(tmp_path / "wäke maps")
    tr = sail([("straight", 60, 10), ("speed", 30, 0), ("speed", 30, -6), ("straight", 60, -6)])
    a = made(tr, folder=folder)
    assert set(a.map.files) == {"last", "first", "wide"} and all(os.path.isfile(f) for f in a.map.files.values())
    assert not [n for n in os.listdir(folder) if n.endswith(".part")]
    real = W._make_map
    monkeypatch.setattr(W, "_make_map", lambda *k, **kw: pytest.fail("made again"))
    b = made(tr, folder=folder)
    for k, v in a.map.pictures().items():
        assert np.array_equal(v, b.map.pictures()[k]), k
    x, y = np.linspace(-900, 400, 200), np.linspace(-60, 60, 200)
    f, g = W.fields(a, x, y, 150.0, SHIP), W.fields(b, x, y, 150.0, SHIP)
    assert all(np.array_equal(f[k], g[k]) for k in f)
    # another track, hull or Trail: another map; Foam fade is not in it
    keys = {W.fingerprint(tr, SHIP), W.fingerprint(turn(), SHIP), W.fingerprint(tr, RIB),
            W.fingerprint(tr, W.Hull(119.84, 13.5, trail=0.5))}
    assert len(keys) == 4 and W.fingerprint(tr, W.Hull(119.84, 13.5, foam_fade=9.0)) in keys
    # damaged or half there: made again, the same
    monkeypatch.setattr(W, "_make_map", real)
    info = next(os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(".json"))
    head = json.load(open(info))

    def cut(path):
        data = open(path, "rb").read()
        open(path, "wb").write(data[:len(data) // 2] + bytes(len(data) - len(data) // 2))

    for harm in (lambda: cut(a.map.files["last"]), lambda: os.remove(a.map.files["wide"]), lambda: cut(info),
                 lambda: json.dump({**head, "version": 0}, open(info, "w")), lambda: open(info, "w").write("[]")):
        harm()
        assert W.read_map(folder, W.fingerprint(tr, SHIP)) is None
        assert np.array_equal(made(tr, folder=folder).map.last, a.map.last)
    made(turn(), folder=folder)
    assert W.tidy(folder, keep=1) == 1 and len([n for n in os.listdir(folder) if n.endswith(".json")]) == 1


def test_a_folder_that_cannot_be_written_costs_nothing(tmp_path):
    (tmp_path / "file").write_text("x")
    p = made(turn(), folder=str(tmp_path / "file"))
    assert p.map.files == {} and p.map.last.shape[2] == 4 and W.tidy(str(tmp_path / "none")) == 0


def test_blender_reads_the_pictures_as_they_are(tmp_path):
    bpy = pytest.importorskip("bpy")
    p = made(turn(), folder=str(tmp_path))
    for name, path in p.map.files.items():
        im = bpy.data.images.load(path)
        im.colorspace_settings.is_data = True
        im.alpha_mode = "CHANNEL_PACKED"
        w, h = im.size
        got = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(got)
        bpy.data.images.remove(im)
        assert np.array_equal(got.reshape(h, w, 4), p.map.pictures()[name]), name


def test_tidy_takes_old_left_overs_and_a_bad_head_is_made_anew(tmp_path):
    tr = W.ahead([0.0, 20.0], [4.0, 9.0])
    m = W.passages(tr, SHIP, folder=str(tmp_path)).map
    head = next(tmp_path.glob("*.json"))
    for name, days in (("wake_aa_last.exr.1.part", 2), ("wake_bb_last.exr", 2), ("wake_cc_last.exr", 0), ("other.exr", 2)):
        (tmp_path / name).write_bytes(b"x")
        os.utime(tmp_path / name, (os.path.getmtime(head) - days * 86400 - 60,) * 2)
    assert W.tidy(str(tmp_path)) == 0
    assert {f.name for f in tmp_path.iterdir()} == {head.name, "wake_cc_last.exr", "other.exr"} | {
        os.path.basename(f) for f in m.files.values()}
    text = head.read_text()
    reach = re.search(r'"reach": [\d.]+', text).group(0)
    for a, b in (('"texel": 2.0', '"texel": 0.0'), (reach, '"reach": NaN')):
        assert a in text
        head.write_text(text.replace(a, b))
        assert W.read_map(str(tmp_path), W.fingerprint(tr, SHIP)) is None


@pytest.mark.parametrize("make", [
    lambda: W.ahead([0], [5], current=None), lambda: W.ahead([0, 9], [5, 6], dt=0.0),
    lambda: W.passages(W.ahead([0], [5]), W.Hull("long", 3.0)),
    lambda: W.passages(W.ahead([0], [5]), W.Hull(24.0, None)),
    lambda: W.passages(W.ahead([0], [5]), W.Hull(24.0, 3.0, ((0.0, 1.0),)))])
def test_a_wrong_vessel_or_speed_is_refused_in_words(make):
    with pytest.raises(W.WakeError):
        make()
