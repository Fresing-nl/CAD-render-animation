"""Task 0838b: the water's wake nodes (``blender/wake.py``) give ``core/wake.py``'s numbers – worked out on NumPy arrays
(``num_nodes``), then the same group rendered by Cycles in Blender at a few hundred places."""
import math

import numpy as np
import pytest
from num_nodes import Num

from fresing_render.core import vessel_work as VW
from fresing_render.core import wake as W

FIELDS = ("foam", "bubbles", "slick", "arms", "kelvin")
BESIDE = ("outer", "threads", "rows", "bow")            # the white beside her (0838d): a fast boat's, a ship's
SHIP, RIB = (59.92, 13.5), (4.5, 1.25)


def _wk():
    pytest.importorskip("bpy")
    from fresing_render.blender import wake
    return wake


def _ins(x, y, hl, hb, t=0.0, mid=(0.0, 0.0), sign=1.0, cur=(0.0, 0.0), trail=0.0, fade=4.0):
    return {"X": x, "Y": y, "Time": t, "Distance": 0.0, "Foam fade": fade, "Middle X": mid[0], "Middle Y": mid[1],
            "Sign": sign, "Half length": hl, "Half beam": hb, "Current ahead": cur[0], "Current to port": cur[1],
            "Still trail": trail}


def _places(n=6000, seed=3, long=4000.0, beside=170.0):
    rng = np.random.default_rng(seed)
    x = -np.abs(rng.normal(0.0, 0.4 * long, n)) + 60.0
    y = rng.normal(0.0, 40.0, n)
    y[::5] = rng.uniform(-beside, beside, len(y[::5]))
    x[::7] = rng.uniform(-300.0, 100.0, len(x[::7]))
    return x, y


def _close(got, want, tol=2e-5, names=FIELDS):
    for k in names:
        w = np.asarray(want[k], float)
        assert np.abs(np.broadcast_to(got[k], w.shape) - w).max() < tol, k


@pytest.mark.parametrize("size,kn,cur,sign,trail", [
    (SHIP, 10.0, (0.0, 0.0), 1.0, 1.0), (SHIP, 10.0, (0.0, 0.0), -1.0, 1.0), (SHIP, 6.0, (0.3, 0.9), 1.0, 1.0),
    (SHIP, 4.0, (0.0, 1.0), -1.0, 0.4), (RIB, 20.0, (0.0, 0.0), 1.0, 1.0), (RIB, 35.0, (0.0, 0.0), 1.0, 2.0),
    (SHIP, 0.0, (0.0, 0.7), 1.0, 1.0)])
def test_one_speed_is_the_closed_form(size, kn, cur, sign, trail):
    """The live wake of the Speed slider = ``core.passages(ahead(…))``: with a current from the side and from ahead, the
    bow either way, Trail up and down, a planing boat, a vessel that lies still in a current."""
    wk = _wk()
    hl, hb = size
    mid = (3.0, -2.0)
    x, y = _places()
    x, y = mid[0] + sign * x, mid[1] + y
    hull = W.Hull(length=2 * hl, hb=hb, foam_fade=5.0, trail=trail)
    heading = 0.0 if sign > 0 else math.pi
    p = W.passages(W.ahead([0.0], [kn], heading, *mid, current=cur), hull)
    assert p.kind == "STRAIGHT"
    got = wk.wake_nodes(Num({"ahead": kn, "fr_wk_less": 1.0 - trail}),
                        _ins(x, y, hl, hb, 0.0, mid, sign, cur, 1.0, 5.0), plain=True)
    want = W.fields(p, x, y, 0.0, hull)
    _close(got, want, names=FIELDS + BESIDE)
    fast = W.narrow(kn * W.KNOT, hull)
    assert (want["outer"].max() > 0.3) == (fast > 0.5)
    assert (want["threads"].max() > 0.2) == (fast < 0.5 and hull.froude(kn * W.KNOT) > 0.12)
    assert all(np.abs(want[k]).max() > 0.02 for k in FIELDS if kn > 2.0)


def test_a_still_vessel_in_a_weak_current_shows_no_trail():
    """"Trail from current" (task 0403): below it a vessel that lies still has clean water; sailing she has her wake."""
    wk = _wk()
    x, y = _places()
    ins = _ins(x, y, *SHIP, cur=(0.0, 0.9))
    still = wk.wake_nodes(Num({"ahead": 0.0}), ins, plain=True)
    assert all(np.abs(still[k]).max() == 0.0 for k in FIELDS)
    on = wk.wake_nodes(Num({"ahead": 0.0}), dict(ins, **{"Still trail": 1.0}), plain=True)
    assert on["slick"].max() > 0.3
    sails = wk.wake_nodes(Num({"ahead": 6.0}), ins, plain=True)
    flagged = wk.wake_nodes(Num({"ahead": 6.0}), dict(ins, **{"Still trail": 1.0}), plain=True)
    assert np.allclose(sails["foam"], flagged["foam"]) and sails["foam"].max() > 0.4


def _film(stop=True, cur=(0.0, 0.0), kn=(10.0, 0.0)):
    t = np.arange(0.0, 240.0, 1.0)
    return t, W.ahead(t, np.interp(t, [60.0, 120.0], kn), 0.0, 3.0, -2.0, current=cur)


def _circle(turns=1.3, R=220.0, U=5.0):
    t = np.arange(0.0, 2 * math.pi * R * turns / U, 1.0)
    a = U * t / R
    return t, W.track(t, R * np.cos(a), R * np.sin(a), a + math.pi / 2)


def _map_case(tr, hull, tmp, t):
    p = W.passages(tr, hull, folder=str(tmp), always_map=True)
    m = p.map
    assert p.kind == "MAP" and m.files
    meta = {"images": m.pictures(), "x0": m.x0, "y0": m.y0, "texel": m.texel, "angle": m.angle, "w": m.shape[1],
            "h": m.shape[0], "reach": m.reach, "beam": m.beam, "lead": m.lead}
    meta.update(variable=p.variable, until=p.last_motion + W.release.OLD[1] if np.isfinite(p.last_motion) else None)
    if p.groups is not None:
        start, rows = p.groups
        meta["onset"] = p.onset
        meta["groups"] = start, rows.shape[1], rows
    sx, sy = p.shift_at(t)
    ch = {"way": p.way_at(t), "sx": sx, "sy": sy, "kn": p.knots_at(t), "t": t}
    return p, meta, Num({"fr_wk_" + k: float(v) for k, v in ch.items()} | {"fr_wk_less": 1.0 - hull.trail})


@pytest.mark.parametrize("case,t", [("stop", 30.0), ("stop", 100.0), ("stop", 235.0), ("current", 200.0),
                                    ("circle", 340.0), ("swing", 200.0)])
def test_a_film_reads_the_map_as_the_core_does(case, t, tmp_path):
    """Slowing to a stop, in a current from the side, a full circle (two layers), a broad-side drift (the widths' own
    picture): the nodes give ``core.fields`` everywhere, in the hairline where two passages meet too."""
    wk = _wk()
    hull = W.Hull(length=2 * SHIP[0], hb=SHIP[1], foam_fade=4.0, trail=0.7)
    ts, tr = {"stop": lambda: _film(), "current": lambda: _film(cur=(0.2, 0.8)), "circle": _circle,
              "swing": lambda: _film(cur=(0.0, 1.2), kn=(8.0, 0.0))}[case]()
    p, meta, b = _map_case(tr, hull, tmp_path, t)
    assert ("first" in meta["images"]) == (case == "circle")
    if case == "swing":
        assert "wide" in meta["images"]
    rng = np.random.default_rng(2)
    i = rng.integers(0, len(ts), 6000)
    ox, oy = p.shift_at(t)
    x = tr.x[i] - ox + rng.normal(0, 60, 6000)
    y = tr.y[i] - oy + rng.normal(0, 60, 6000)
    x[:50] -= 5e4                                         # … and far outside the picture
    got = wk.wake_nodes(b, _ins(x, y, *SHIP, t=t), meta, plain=True)
    _close(got, W.fields(p, x, y, t, hull), 1e-4, FIELDS + BESIDE)
    assert np.abs(got["slick"]).max() > 0.1


def _behind(p, x, y, t):
    """Where her waves' size changes slowly: behind the start of her stern's waves (nearer is beside the hull), inside the
    wedge's rim (there they fall off within a wave; the slope leaves that step out: no hard stripe along the V)."""
    q = p.read(*(np.add(a, o) for a, o in zip((x, y), p.shift_at(t))))
    xb = W.fields(p, x, y, t, W.Hull(length=2 * SHIP[0], hb=SHIP[1]))["xs"] + p.lead
    aft = xb - W.STERN[0] * 2 * SHIP[0]
    off = [8 * (q.d / np.maximum(at, 1e-3)) ** 2 for at in (xb, aft)]
    return (aft > 0.35 * 2 * SHIP[0]) & (off[0] < 0.8) & ((off[1] < 0.8) | (off[1] > 1.0))


def _slope(p, x, y, t, hull, e=0.05):
    def high(x, y):
        f = W.fields(p, x, y, t, hull)
        return f["kelvin"] + f["bow"]
    return [(high(x + a, y + c) - high(x - a, y - c)) / (2 * e) for a, c in ((e, 0.0), (0.0, e))]


@pytest.mark.parametrize("sign,cur", [(1.0, (0.0, 0.0)), (-1.0, (0.3, 0.9))])
def test_her_waves_slope_is_the_heights(sign, cur):
    """The slope the water is shaded with = the core's height, from one place to the next (left out: the change of the
    waves' size from place to place, a few per cent of it)."""
    wk = _wk()
    x, y = _places(long=500.0)
    hull = W.Hull(length=2 * SHIP[0], hb=SHIP[1])
    p = W.passages(W.ahead([0.0], [10.0], 0.0 if sign > 0 else math.pi, 3.0, -2.0, current=cur), hull)
    x, y = 3.0 + sign * x, y - 2.0
    got = wk.wake_nodes(Num({"ahead": 10.0}), _ins(x, y, *SHIP, 0.0, (3.0, -2.0), sign, cur, 1.0), plain=True)["slope"]
    want = _slope(p, x, y, 0.0, hull)
    ok = _behind(p, x, y, 0.0)
    size = np.sqrt(np.mean(np.square(want)[:, ok]))
    assert size > 0.005 and ok.mean() > 0.3
    for g, w in zip(got, want):
        assert np.sqrt(np.mean((g - w)[ok] ** 2)) < 0.1 * size and np.corrcoef(g[ok], w[ok])[0, 1] > 0.99


def test_her_waves_slope_in_a_film(tmp_path):
    """… and from the map, where her way is read from the pictures: through a bend, two layers."""
    wk = _wk()
    hull = W.Hull(length=2 * SHIP[0], hb=SHIP[1])
    ts, tr = _circle()
    t = 200.0
    p, meta, b = _map_case(tr, hull, tmp_path, t)
    rng = np.random.default_rng(4)
    i = rng.integers(0, int(t), 5000)
    x, y = tr.x[i] + rng.normal(0, 40, 5000), tr.y[i] + rng.normal(0, 40, 5000)
    got = wk.wake_nodes(b, _ins(x, y, *SHIP, t=t), meta, plain=True)["slope"]
    want = _slope(p, x, y, t, hull)
    ok = _behind(p, x, y, t) & (np.hypot(*want) < 0.3)        # (not where the picture jumps from one passage to another)
    size = np.sqrt(np.mean(np.square(want)[:, ok]))
    assert ok.mean() > 0.2 and size > 0.002
    for g, w in zip(got, want):
        assert np.corrcoef(g[ok], w[ok])[0, 1] > 0.9 and np.median(np.abs(g - w)[ok]) < 0.2 * size


@pytest.mark.parametrize("pixel", [0.0, 1.2 / 2560, 1.2 / 640])
def test_a_wave_only_some_pixels_long_is_not_drawn(pixel):
    """Task 0804's fine lines near a low camera, on the nodes that draw her waves now: 60 m from a 30 mm lens a wave
    shorter than ``KELVIN_SEEN[0]`` pixels is gone, one longer than ``KELVIN_SEEN[1]`` is whole."""
    from fresing_render.core.finishes import PIXEL_ANGLE, PIXEL_PROP
    wk, kn, xb = _wk(), 10.0, 110.0
    hull = W.Hull(length=2 * SHIP[0], hb=SHIP[1])
    ta = np.linspace(0.02, 0.3, 200)
    ins = dict(_ins(SHIP[0] - xb, ta * xb, *SHIP), Distance=60.0)
    got = wk.wake_nodes(Num({"ahead": kn, PIXEL_PROP: pixel}), ins, plain=True)["kelvin"]
    _tt, td = VW.kelvin_roots(ta)
    lam = VW.wavelength(kn)
    lam_d, px = lam / (1.0 + td * td), 60.0 * (pixel or PIXEL_ANGLE)
    every = W.kelvin(xb, ta * xb, kn * W.KNOT, hull)
    (at, _all), _stern = W.trains(xb, kn * W.KNOT, hull)                  # (beside the hull: only the bow's waves yet)
    size, transverse, _divergent, _a, _b = W.kelvin_parts(at, ta * xb, kn * W.KNOT, hull)
    long_only = size * transverse
    short, whole = lam_d < VW.KELVIN_SEEN[0] * px, lam_d > VW.KELVIN_SEEN[1] * px
    assert short.any() and whole.any() and lam > VW.KELVIN_SEEN[1] * px
    assert np.allclose(got[short], long_only[short], atol=1e-6) and np.allclose(got[whole], every[whole], atol=1e-6)


def test_after_a_stop_the_waves_lie_down_and_the_trail_stays(tmp_path):
    wk = _wk()
    hull = W.Hull(length=2 * SHIP[0], hb=SHIP[1])
    _ts, tr = _film()
    x, y = _places(long=800.0)
    seen = {}
    for t in (50.0, 125.0, 235.0):
        _p, meta, b = _map_case(tr, hull, tmp_path, t)
        f = wk.wake_nodes(b, _ins(x + 3.0, y - 2.0, *SHIP, t=t), meta, plain=True)
        seen[t] = {k: float(np.abs(f[k]).max()) for k in FIELDS}
    assert seen[50.0]["kelvin"] > 0.05 and seen[235.0]["kelvin"] == 0.0
    assert seen[50.0]["foam"] > 0.5 > 0.1 > seen[235.0]["foam"]                      # the white is gone …
    assert seen[235.0]["bubbles"] > 0.08 and seen[235.0]["slick"] > 0.5              # … turquoise and lane are not


def test_the_calm_lane_damps_the_short_waves_and_the_groups_are_the_same_for_every_type():
    from fresing_render.core import sea_types as T
    wk = _wk()
    from fresing_render.core import sea
    groups = set()
    for tid in T.TYPES:
        rows = sea.sines(T.type_spec(tid))
        d = wk.damping(rows)
        groups.add(tuple(g for g, _w in d))
        for (_g, w), r in zip(d, rows):
            lam = 2 * math.pi / r[3]
            assert 0.0 <= w <= 1.0
            if lam > 90.0:
                assert w < 0.35, (tid, lam, w)
    assert len(groups) == 1 and len(set(next(iter(groups)))) == wk.BANDS


def test_shown_speed_keeps_the_old_rule_and_a_track_carries_it():
    assert W.shown_speed(0.4, 0.0) == 0.0 and W.shown_speed(0.4, 0.0, True) == 0.4
    assert W.shown_speed(5.0, 9.0) == pytest.approx(5.0)
    t = np.arange(0.0, 60.0)
    tr = W.ahead(t, np.zeros(60), current=(0.0, 0.9))
    assert W.passages(tr, W.Hull()).kind == "STRAIGHT"
    assert W.passages(W.shown(tr, np.zeros(len(tr.t))), W.Hull()).kind == "STILL"
    assert VW.trail_knots(0.0, 0.0, 0.4, 0.5) == 0.0


def test_the_bow_waves_slope_is_its_height():
    """``bow_nodes``: height and slope of a ship's bow wave = the core's, from one place to the next."""
    wk, hull, U = _wk(), W.Hull(length=2 * SHIP[0], hb=SHIP[1]), 10.0 * W.KNOT
    rng = np.random.default_rng(5)
    x, y = rng.uniform(0.5, hull.length, 3000), rng.uniform(-4, 4, 3000) * hull.hb
    b, e = Num({}), 0.01
    at = {"hb": hull.hb, "length": hull.length, "fr": 1 / math.sqrt(W.G * hull.length)}
    aft, off, high, shape = wk.bow_nodes(b, x, y, U, at)
    z, sh = W.bow(x, y, U, hull)
    assert np.allclose(high, z, atol=1e-4) and np.allclose(shape, sh, atol=1e-3) and 0.05 < z.max() < 1.0
    inside = np.abs(x - W.HULL_FORE * hull.length) > 0.1
    dx = (W.bow(x + e, y, U, hull)[0] - W.bow(x - e, y, U, hull)[0]) / (2 * e)
    dy = (W.bow(x, np.abs(y) + e, U, hull)[0] - W.bow(x, np.abs(y) - e, U, hull)[0]) / (2 * e)
    assert np.abs(aft - dx)[inside].max() < 5e-3 and np.abs(off - dy)[inside].max() < 5e-3
    assert W.bow(20.0, hull.hb, 30.0, W.Hull(length=9.0, hb=1.4))[0] == 0.0            # none before a fast boat
