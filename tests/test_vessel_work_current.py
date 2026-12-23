"""Vessel at work in a current (task 0403, piece D): the wake, the Kelvin waves and the jets drift with the current.

Without Blender: ``core/vessel_work`` – ``water_frame`` (the flow past the hull W = U − V, the speed through the water
and the drift), ``turned_stern``, the trail and the Kelvin waves along W, the jets' boil carried downstream, a still
vessel's faint trail from "Trail from current" on; current 0 gives exactly the numbers of before. The shader nodes of
``blender/vessel_work`` are worked out with a small numeric stand-in for the node writer (``Num`` below: the same Math /
Vector Math / Map Range nodes, on NumPy arrays) and compared with the ``core`` functions. Inside Blender (as a Python
module): ``current_uv`` from an ocean type's current, the layout and the sea's key carry it, the sea's material too.
"""

import math
import os

import numpy as np
import pytest

from fresing_render.core import vessel_work as W
from fresing_render.core.finishes import PIXEL_ANGLE, PIXEL_PROP

KN = W.KNOT


# ---------------------------------------------------------------------------
# water_frame, turned_stern
# ---------------------------------------------------------------------------

def test_no_current_is_the_speed_ahead_and_no_drift():
    for kn in (0.0, 0.3, 8.0, 12.5):
        assert W.water_frame(kn, 0.0, 0.0) == (kn, 0.0)
    assert W.water_frame(-2.0, 0.0, 0.0) == (0.0, 0.0)
    xb, y = np.linspace(-5, 80, 7), np.linspace(-9, 9, 7)
    xt, yt = W.turned_stern(xb, y, 0.0)
    assert np.array_equal(xt, xb) and np.array_equal(yt, y)


def test_with_and_against_the_current_changes_only_the_speed_through_the_water():
    kw, d = W.water_frame(8.0, -1.0, 0.0)            # the water flows aft at 1 m/s: a head current
    assert kw == pytest.approx(8.0 + 1.0 / KN) and d == pytest.approx(0.0)
    kw, d = W.water_frame(8.0, 1.0, 0.0)             # with the vessel
    assert kw == pytest.approx(8.0 - 1.0 / KN) and d == pytest.approx(0.0)
    kw, d = W.water_frame(0.0, 1.0, 0.0)             # lying still, the current from astern: the flow goes to the bow
    assert kw == pytest.approx(1.0 / KN) and abs(d) == pytest.approx(math.pi)
    assert W.water_frame(1.0 / KN, 1.0, 0.0) == (0.0, 0.0)     # sailing with the water: nothing flows past


def test_laying_slowly_in_a_cross_current_drifts_67_to_80_degrees():
    """Laying cable at 0.3 kn in the North Sea's 0.6 m/s across: the trail runs mostly with the current."""
    kw, d = W.water_frame(0.3, 0.0, 0.6)             # current to port
    assert 67.0 <= math.degrees(d) <= 80.0
    assert kw == pytest.approx(math.hypot(0.3 * KN, 0.6) / KN)
    kw2, d2 = W.water_frame(0.3, 0.0, -0.6)          # to starboard: the same angle the other way
    assert d2 == pytest.approx(-d) and kw2 == pytest.approx(kw)
    for kn in (0.2, 0.5):                            # the design's range of laying speeds
        assert 60.0 <= math.degrees(W.water_frame(kn, 0.0, 0.6)[1]) <= 81.0


def test_turned_stern_puts_the_flow_on_the_trail_line():
    kw, d = W.water_frame(3.0, 0.2, 0.9)
    r = 25.0
    xt, yt = W.turned_stern(r * math.cos(d), r * math.sin(d), d)    # a point r downstream of the stern
    assert float(xt) == pytest.approx(r) and float(yt) == pytest.approx(0.0, abs=1e-12)
    xt, yt = W.turned_stern(0.0, 4.0, math.pi / 2)                   # (turning keeps distances)
    assert float(xt) == pytest.approx(4.0) and float(yt) == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------------------
# the trail, the Kelvin waves, the jets
# ---------------------------------------------------------------------------

def test_current_zero_gives_todays_numbers_exactly():
    xb, y = np.meshgrid(np.linspace(-10, 200, 41), np.linspace(-40, 40, 33))
    for kn in (0.0, 1.0, 8.0):
        assert np.array_equal(W.trail_at(xb, y, 6.0, kn), W.trail(xb, y, 6.0, kn))
        assert np.array_equal(W.kelvin_at(xb, y, kn), W.kelvin(xb, y, kn))
        assert W.trail_knots(kn, 0.0, 0.0) == kn
    t = W.Thruster("TUNNEL", 12.0, 0.0)
    a = W.jet_at(xb - 20, y, t, 0.7, W.PORT, 20.0, 6.0, 3.0)
    b = W.jet_at(xb - 20, y, t, 0.7, W.PORT, 20.0, 6.0, 3.0, current=(0.0, 0.0))
    assert np.array_equal(a, b)
    assert W.drift_words(8.0, 0.0, 0.0) == ""


def test_a_cross_current_turns_the_trail_with_it():
    kn, cu, cv = 4.0, 0.0, 1.0                       # current to port
    _kw, d = W.water_frame(kn, cu, cv)
    assert d > 0
    down = W.trail_at(40.0 * math.cos(d), 40.0 * math.sin(d), 6.0, kn, cu, cv)       # along W
    aft = W.trail_at(40.0, 0.0, 6.0, kn, cu, cv)                                       # straight aft (where it was)
    mirror = W.trail_at(40.0 * math.cos(d), -40.0 * math.sin(d), 6.0, kn, cu, cv)      # to starboard
    assert float(down) > 0.5 and float(down) > 3 * float(aft) and float(mirror) == pytest.approx(0.0, abs=1e-6)
    assert float(down) == pytest.approx(float(W.trail(40.0, 0.0, 6.0, W.trail_knots(kn, cu, cv))))
    assert "to port" in W.drift_words(kn, cu, cv)


def test_kelvin_belongs_to_the_speed_through_the_water_and_turns_with_it():
    xb, y = np.meshgrid(np.linspace(1, 150, 60), np.linspace(-50, 50, 41))
    # a head current: the same wedge, the waves of the speed through the water (longer)
    kw, _ = W.water_frame(6.0, -1.0, 0.0)
    assert np.allclose(W.kelvin_at(xb, y, 6.0, -1.0, 0.0), W.kelvin(xb, y, kw), atol=1e-12)
    assert W.wavelength(kw) > W.wavelength(6.0) * 1.5
    # across: the wedge's axis along W
    kw, d = W.water_frame(6.0, 0.0, 1.5)
    xt, yt = W.turned_stern(xb, y, d)
    assert np.allclose(W.kelvin_at(xb, y, 6.0, 0.0, 1.5), W.kelvin(xt, yt, kw), atol=1e-12)
    r = 30.0                                          # on W's line it is waves; across the old track's mirror none
    on_axis = W.kelvin_envelope(r, kw)
    assert on_axis > 0
    far_side = W.kelvin_at(r * math.cos(d), -r * math.sin(d), 6.0, 0.0, 1.5)
    assert float(far_side) == pytest.approx(0.0, abs=1e-9)


def test_jets_boil_is_carried_downstream():
    """A tunnel jet to port, a current flowing aft at 1 m/s: 10 m out, the boil lies 10 / JET_SPEED m further aft."""
    t = W.Thruster("TUNNEL", 12.0, 0.0)
    hl, hb = 20.0, 6.0
    r = W.exit_distance(t.u, t.v, W.PORT, hl, hb)
    ev = t.v + r
    us = np.linspace(0.0, 24.0, 2401)
    s_out = 10.0
    still = W.jet_at(us, ev + s_out, t, 0.8, W.PORT, hl, hb)
    moved = W.jet_at(us, ev + s_out, t, 0.8, W.PORT, hl, hb, current=(-1.0, 0.0))
    def centre(f):                                    # (the band is flat across its middle: its centre of mass)
        return float((us * f).sum() / f.sum())
    assert centre(still) == pytest.approx(12.0, abs=0.01)
    assert centre(moved) == pytest.approx(12.0 - s_out / W.JET_SPEED, abs=0.01)
    assert moved.max() == pytest.approx(still.max(), rel=1e-6)
    # along the jet the current stretches it (its own distance s stays the jet's)
    s, q = W.jet_coords(np.array([0.0]), np.array([12.0]), 0.0, 1.0, current=(0.0, 3.0))
    assert float(s[0]) == pytest.approx(12.0 / 1.5) and float(q[0]) == pytest.approx(0.0)
    s, _q = W.jet_coords(np.array([0.0]), np.array([12.0]), 0.0, 1.0, current=(0.0, -6.0))   # (never folds back)
    assert float(s[0]) == pytest.approx(12.0 / W.JET_STRETCH_MIN)


def test_a_still_vessel_shows_a_faint_trail_from_trail_from():
    cu, cv = 0.0, 0.5                                  # 0.5 m/s across, the vessel lies still
    _kw, d = W.water_frame(0.0, cu, cv)
    assert d == pytest.approx(math.pi / 2)            # straight downstream
    pts = (15.0 * math.cos(d), 15.0 * math.sin(d))
    on = float(W.trail_at(*pts, 6.0, 0.0, cu, cv, trail_from=0.5))
    assert 0.05 < on < 0.8                              # faint: as at ~1 kn ahead
    assert W.trail_knots(0.0, cu, cv, 0.5) == pytest.approx(0.5 / KN)
    assert float(W.trail_at(*pts, 6.0, 0.0, cu, cv, trail_from=1.0)) == 0.0          # a higher value hides it
    assert W.trail_knots(0.0, cu, cv, 1.0) == 0.0
    assert W.trail_at(*pts, 6.0, 0.0, cu, cv) == W.trail_at(*pts, 6.0, 0.0, cu, cv, W.TRAIL_FROM)   # standard 0.5
    assert W.TRAIL_FROM == 0.5
    assert "faint trail" in W.drift_words(0.0, cu, cv, 0.5) and W.drift_words(0.0, cu, cv, 1.0) == ""
    # sailing below "Trail from current": the current turns the trail but adds no speed to it
    assert W.trail_knots(2.0, -0.4, 0.0, 1.0) == 2.0
    assert W.trail_knots(2.0, -0.4, 0.0, 0.3) == pytest.approx(2.0 + 0.4 / KN)


# ---------------------------------------------------------------------------
# the nodes, worked out with numbers (a stand-in for surroundings._NB)
# ---------------------------------------------------------------------------

class _Node:
    def __init__(self, outputs):
        self.outputs = outputs
        self.inputs = {}


class Num:
    """``surroundings._NB``'s calls (math, vec, comb, sep, ramp, new for the channels) on NumPy arrays."""

    def __init__(self, channels: dict, pixel: float = 0.0):
        self.ch, self.pixel = channels, pixel

    def new(self, kind, **props):
        assert kind == "ShaderNodeAttribute", kind
        name = props["attribute_name"]
        if name == PIXEL_PROP:                      # task 0804: the size of a pixel (0 = the scene has none yet)
            assert props["attribute_type"] == "VIEW_LAYER"
            return _Node({"Fac": np.asarray(self.pixel, float)})
        assert name.startswith(W.PREFIX)
        return _Node({"Fac": np.asarray(self.ch[name[len(W.PREFIX):]], float)})

    def math(self, op, a, b=None, c=None):
        a = np.asarray(a, float)
        b = None if b is None else np.asarray(b, float)
        c = None if c is None else np.asarray(c, float)
        with np.errstate(all="ignore"):
            if op == "ADD":
                return a + b
            if op == "SUBTRACT":
                return a - b
            if op == "MULTIPLY":
                return a * b
            if op == "DIVIDE":
                return np.where(b != 0.0, a / np.where(b != 0.0, b, 1.0), 0.0)
            if op == "MULTIPLY_ADD":
                return a * b + c
            if op == "MAXIMUM":
                return np.maximum(a, b)
            if op == "MINIMUM":
                return np.minimum(a, b)
            if op == "ABSOLUTE":
                return np.abs(a)
            if op == "SQRT":
                return np.where(a > 0.0, np.sqrt(np.maximum(a, 0.0)), 0.0)
            if op == "COSINE":
                return np.cos(a)
            if op == "SINE":
                return np.sin(a)
            if op == "EXPONENT":
                return np.exp(a)
            if op == "LESS_THAN":
                return (a < b).astype(float)
            if op == "GREATER_THAN":
                return (a > b).astype(float)
            if op == "SIGN":
                return np.sign(a)
        raise AssertionError(op)

    def comb(self, x, y, z):
        return tuple(np.asarray(v, float) for v in (x, y, z))

    def sep(self, v):
        return {"X": v[0], "Y": v[1], "Z": v[2]}

    def vec(self, op, a, b=None, c=None, scale=None):
        x, y, z = np.broadcast_arrays(*a)
        n = np.sqrt(x * x + y * y + z * z)
        if op == "LENGTH":
            return n
        if op == "NORMALIZE":
            safe = np.where(n > 0.0, n, 1.0)
            return tuple(np.where(n > 0.0, v / safe, 0.0) for v in (x, y, z))
        raise AssertionError(op)

    def ramp(self, x, a, b, lo=0.0, hi=1.0, smooth=False):
        x, a, b = (np.asarray(v, float) for v in (x, a, b))
        with np.errstate(all="ignore"):
            f = np.where(b != a, (x - a) / np.where(b != a, b - a, 1.0), 0.0)
        f = np.clip(f, 0.0, 1.0)
        if smooth:
            f = f * f * (3.0 - 2.0 * f)
        return np.asarray(lo, float) + f * (np.asarray(hi, float) - np.asarray(lo, float))


def _vw():
    pytest.importorskip("bpy")
    from fresing_render.blender import vessel_work
    return vessel_work


@pytest.mark.parametrize("kn,cur", [(8.0, None), (8.0, (-1.0, 0.0)), (6.0, (0.3, 1.5)), (0.3, (0.0, 0.6)),
                                    (3.0, (0.0, -0.9))])
def test_kelvin_nodes_are_core_kelvin_at(kn, cur):
    vw = _vw()
    b = Num({"ahead": kn})
    hl = 20.0
    u, v = np.meshgrid(np.linspace(-120.0, 19.0, 70), np.linspace(-60.0, 60.0, 61))
    V = b.new("ShaderNodeAttribute", attribute_name=W.prop("ahead")).outputs["Fac"]
    if cur is None:
        h = vw._kelvin_nodes(b, u, v, V, hl, 0.0)
        want = W.kelvin(hl - u, v, kn)
    else:
        Vw, turn = vw._flow_nodes(b, V, cur)
        assert float(Vw) == pytest.approx(W.water_frame(kn, *cur)[0])
        h = vw._kelvin_nodes(b, u, v, Vw, hl, 0.0, turn)
        want = W.kelvin_at(hl - u, v, kn, *cur)
    kw = W.water_frame(kn, *(cur or (0.0, 0.0)))[0]
    on = np.interp(kw, [0.1, 0.6], [0.0, 1.0])        # (the nodes fade in between 0.1 and 0.6 kn)
    xb = hl - u if cur is None else W.turned_stern(hl - u, v, W.water_frame(kn, *cur)[1])[0]
    keep = xb > 1e-3
    assert np.allclose(h[keep], (want * on)[keep], atol=1e-9)


@pytest.mark.parametrize("pixel,width", [(0.0, None), (1.2 / 2560, 2560), (1.2 / 640, 640)])
def test_a_wave_only_some_pixels_long_is_not_drawn(pixel, width):
    """Task 0804: the lines near a low camera. The nodes 60 m from a 30 mm lens, at two picture sizes: a wave shorter
    than ``KELVIN_SEEN[0]`` pixels is gone, one longer than ``KELVIN_SEEN[1]`` is whole."""
    vw = _vw()
    kn, hl, dist = 10.0, 60.0, 60.0
    ta = np.linspace(0.02, 0.3, 200)
    xb = 120.0
    b = Num({"ahead": kn}, pixel)
    V = b.new("ShaderNodeAttribute", attribute_name=W.prop("ahead")).outputs["Fac"]
    got = vw._kelvin_nodes(b, np.full_like(ta, hl - xb), ta * xb, V, hl, dist)
    lam_t = W.wavelength(kn)
    lam_d = lam_t / (1.0 + W.kelvin_roots(ta)[1] ** 2)
    px = dist * (pixel or PIXEL_ANGLE)
    # the transverse waves alone (17 m: whole at every size here), and all of them
    k0 = 9.81 / (kn * W.KNOT) ** 2
    tt = W.kelvin_roots(ta)[0]
    env = W.kelvin_envelope(xb, kn) * W.smoothstep(0.0, W.KELVIN_EDGE, 1.0 - 8.0 * ta * ta)
    long_only = env * (1.0 - W.DIVERGENT) * np.cos(k0 * np.sqrt(1.0 + tt * tt) * xb * (1.0 + ta * tt))
    every = W.kelvin(xb, ta * xb, kn)
    short, whole = lam_d < W.KELVIN_SEEN[0] * px, lam_d > W.KELVIN_SEEN[1] * px
    assert short.any() and whole.any() and lam_t > W.KELVIN_SEEN[1] * px
    assert np.allclose(got[short], long_only[short], atol=1e-6), width
    assert np.allclose(got[whole], every[whole], atol=1e-6), width


@pytest.mark.parametrize("cur", [None, (0.0, 0.0), (-1.0, 0.0), (0.4, -1.2)])
def test_jet_nodes_are_core_jet_at(cur):
    vw = _vw()
    t = W.Thruster("AZIMUTH", -18.0, 3.0)
    load, ang, kn, hl, hb = 0.8, 2.4, 2.0, 20.0, 6.0
    b = Num({"ahead": kn, "t0": load, "a0": ang})
    u, v = np.meshgrid(np.linspace(-45.0, 5.0, 81), np.linspace(-10.0, 30.0, 61))
    V = b.new("ShaderNodeAttribute", attribute_name=W.prop("ahead")).outputs["Fac"]
    got = vw._jet_nodes(b, u, v, V, 0, t.u, t.v, hl, hb, cur)
    want = W.jet_at(u, v, t, load, ang, hl, hb, kn, current=cur or (0.0, 0.0))
    assert np.allclose(got, want, atol=1e-9)


def _todays_trail_inputs(b, x, y, t, stern, mid, flip, V):
    """``surroundings._wake_shader``'s lines before task 0403 (xb, |y - mid|, speed, flow)."""
    x = b.math("MULTIPLY", x, b.math("MULTIPLY_ADD", flip, -2.0, 1.0))
    xb = b.math("SUBTRACT", x, stern)
    ay = b.math("ABSOLUTE", b.math("SUBTRACT", y, mid))
    flow = b.comb(b.math("MULTIPLY_ADD", b.math("MULTIPLY", V, KN), b.math("MULTIPLY", t, -1.0), x), y, 0.0)
    return xb, ay, V, flow


@pytest.mark.parametrize("flip", [0.0, 1.0])
def test_drift_nodes_without_a_current_are_todays(flip):
    vw = _vw()
    b = Num({"ahead": 5.0})
    x, y = np.meshgrid(np.linspace(-80, 80, 33), np.linspace(-30, 30, 21))
    V = b.new("ShaderNodeAttribute", attribute_name=W.prop("ahead")).outputs["Fac"]
    for lay in (None, {}, {"sign": 1.0}):
        xb, lat, Vt, flow = vw.drift_nodes(b, x, y, 3.5, 17.0, 1.2, flip, V, lay)
        xb0, ay0, V0, flow0 = _todays_trail_inputs(b, x, y, 3.5, 17.0, 1.2, flip, V)
        # task 0702: the same nodes as with a current, giving today's numbers (the flow to rounding)
        assert np.array_equal(xb, xb0) and np.array_equal(np.abs(lat), ay0) and np.array_equal(Vt, V)
        assert all(np.allclose(f, g, atol=1e-9) for f, g in zip(flow, flow0))


@pytest.mark.parametrize("flip,kn,cur,trail", [(0.0, 4.0, (0.0, 1.0), 1), (1.0, 4.0, (0.0, 1.0), 1),
                                               (1.0, 0.3, (0.2, -0.6), 1), (0.0, 0.0, (0.0, 0.6), 1),
                                               (0.0, 2.0, (-0.4, 0.3), None), (1.0, 0.0, (0.0, 0.6), None)])
def test_drift_nodes_are_core_turned_stern(flip, kn, cur, trail):
    """The trail's coordinates in the sea object's frame: the stern line at ``stern`` (flipped x), the middle at
    ``mid``; to port is -y with the bow at -x (flip 0) and +y with the bow at +x (flip 1)."""
    vw = _vw()
    b = Num({"ahead": kn})
    stern, mid = 17.0, 1.2
    x, y = np.meshgrid(np.linspace(-80, 80, 33), np.linspace(-30, 30, 21))
    V = b.new("ShaderNodeAttribute", attribute_name=W.prop("ahead")).outputs["Fac"]
    lay = {"cur": list(cur)}
    if trail:
        lay["trail"] = 1
    xb, lat, Vt, _flow = vw.drift_nodes(b, x, y, 3.5, stern, mid, flip, V, lay)
    aft = x * (1.0 - 2.0 * flip) - stern
    port = (y - mid) * (2.0 * flip - 1.0)
    _kw, d = W.water_frame(kn, *cur)
    xt, yt = W.turned_stern(aft, port, d)
    assert np.allclose(xb, xt, atol=1e-9) and np.allclose(lat, yt, atol=1e-9)
    tf = 0.5 if trail else 10.0                       # (the layout's flag stands for the current >= Trail from current)
    assert float(Vt) == pytest.approx(W.trail_knots(kn, *cur, trail_from=tf), abs=1e-9)


# ---------------------------------------------------------------------------
# inside Blender: the current of an ocean type, the layout, the sea's key
# ---------------------------------------------------------------------------

HERE = os.path.dirname(__file__)
MODEL = os.path.join(HERE, "data", "test_thrusters.step")


@pytest.fixture(scope="module")
def addon():
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def _type(scene, type_id, **vals):
    from fresing_render.blender import sea_settings
    from fresing_render.core import sea_types as T
    with sea_settings.quiet():
        scene.fresing.sea.type = type_id
        if type_id != T.CUSTOM:
            sea_settings.set_values(scene, T.type_values(type_id))
        for k, v in vals.items():
            setattr(scene.fresing.sea, k, v)


def test_current_uv_from_the_ocean_type(addon):
    bpy = addon
    from fresing_render.blender import surroundings
    from fresing_render.blender import vessel_work as vw
    from fresing_render.core import sea as sea_core
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    assert vw.current_uv(sc) == (0.0, 0.0)                         # Custom (Calm): none
    _type(sc, "NORTH_SEA", current=0.6, current_from=90.0)
    spec = surroundings.sea_spec(sc.fresing)
    cx, cy = sea_core.current_vector(spec)
    assert math.hypot(cx, cy) == pytest.approx(0.6)
    assert vw.current_uv(sc, 1.0) == pytest.approx((cx, cy))
    assert vw.current_uv(sc, -1.0) == pytest.approx((-cx, -cy))
    _type(sc, "NORTH_SEA", current=0.0)
    assert vw.current_uv(sc, 1.0) == (0.0, 0.0)
    assert vw.trail_from(sc) == pytest.approx(getattr(sc.fresing.vessel_work, "trail_from", 0.5))


def test_the_layout_and_the_sea_carry_the_current(addon):
    bpy = addon
    from fresing_render.blender import surroundings, world
    from fresing_render.blender import vessel_work as vw
    from fresing_render.core import sea_types as T
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils = __import__("addon_utils")
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    vw.set_up_test_model(sc)
    bpy.context.view_layer.update()
    lay0 = vw.layout(sc)
    key0 = vw.sea_key(sc)
    assert "cur" not in lay0 and "cur" not in key0                 # Custom: as before
    _type(sc, "NORTH_SEA", current=0.6, current_from=90.0)
    world.apply_sea(sc, sc.fresing)
    lay = vw.layout(sc)
    cu, cv = vw.current_uv(sc)
    assert lay["cur"] == pytest.approx([cu, cv], abs=1e-3) and math.hypot(*lay["cur"]) == pytest.approx(0.6, abs=2e-3)
    assert {k: lay[k] for k in lay0} == lay0                         # the rest of the layout unchanged
    assert vw.sea_key(sc)["cur"] == lay["cur"]
    sea = next(o for o in bpy.data.objects if o.get("fr_env") == "sea")
    mat = sea.active_material
    assert '"cur"' in mat.get("fr_vw", "")
    ops = {n.operation for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeVectorMath"}
    assert "NORMALIZE" in ops                                      # W's direction worked out in the nodes
    # a still vessel: the trail from 0.5 m/s (standard), none when "Trail from current" is above the current
    sc.fresing.vessel_work.mode = "STILL"
    assert vw.sea_key(sc).get("trail") == 1
    if hasattr(sc.fresing.vessel_work, "trail_from"):
        sc.fresing.vessel_work.trail_from = 1.0
        assert vw.sea_key(sc) == {}
        sc.fresing.vessel_work.trail_from = 0.5
    assert "faint trail" in vw.words(sc)
    _type(sc, T.CUSTOM)
    assert vw.sea_key(sc) == {}
