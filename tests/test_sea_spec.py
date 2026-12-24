"""Task 0401 (study 0396's S1): the sea's one description – ``core.sea.Spec`` and the rows that carry their own omega.

Without Blender: a Spec's 64 rows give back the typed Hs and Tp within 5 % for every sea the owner picked (and Hs 10,
12 and 20 m), depth and current change wavelength and period as the study found, the crest push never folds the
surface, the height / slope / water speed "as drawn" invert the push exactly, Beaufort ↔ sea state ↔ Hs + Tp both
ways, a steep sea warns and is not refused, the same seed gives the same sea – and today's Calm / Rough / From the
wind are the same numbers as before (frozen values of 0.2.323). Inside Blender (as a Python module): a Spec's sea is
drawn exactly as ``core.sea.Drawn`` says (mesh against core, micrometres), its hull foam sits on the pushed water, its
material reads the rest point, the wake still draws on it, nothing of it is saved, and Calm / Rough have no new nodes.
"""

import json
import math

import numpy as np
import pytest

from fresing_render.core import sea

SEVERE = {
    "SEVERE_10": sea.Spec(hs=10.0, tp=13.0, depth=45.0, current=(0.8, 10.0), chop=0.9,
                          swells=(sea.Swell(2.0, 12.0, -30.0, 40.0),)),
    "SEVERE_12": sea.Spec(hs=12.0, tp=15.0, chop=0.9),
    "PHENOMENAL_20": sea.Spec(hs=20.0, tp=19.0, gamma=1.5, chop=0.9),
}


def _spec(name):
    return SEVERE[name] if name in SEVERE else sea.study_sea(name)


# ---------------------------------------------------------------------------
# 1. the Spec, its ranges and its warnings
# ---------------------------------------------------------------------------

def test_spec_ranges_and_warnings():
    sp = sea.Spec(hs=25.0, tp=40.0, chop=3.0, swells=(sea.Swell(1, 9, 0), sea.Swell(1, 10, 0), sea.Swell(1, 11, 0)))
    assert sp.hs == sea.HS_MAX == 20.0 and sp.tp == sea.TP_RANGE[1] and sp.chop == 1.0 and len(sp.swells) == 2
    lines = sea.warnings(sp, typed_hs=25.0, typed_tp=40.0)
    assert any("higher than the highest sea" in w for w in lines) and any("outside" in w for w in lines)
    # a steep typed sea: a warning the panel can show, never a refusal
    steep = sea.Spec(hs=8.0, tp=6.0)
    assert steep.hs == 8.0 and steep.tp == 6.0
    w = sea.steepness_warning(8.0, 6.0)
    assert w and "steeper than a real sea" in w and w in sea.warnings(steep)
    assert len(sea.sines(steep)) == sea.N_SPEC                          # drawn as typed
    assert sea.steepness_warning(2.0, 8.0) is None
    assert sea.steepness_limit(6.0) == pytest.approx(1 / 15) and sea.steepness_limit(20.0) == pytest.approx(1 / 25)
    assert sea.steepness_limit(11.5) == pytest.approx((1 / 15 + 1 / 25) / 2)
    assert sea.Spec().rogue is None                                     # one bigger wave: task 0406
    hash(sea.study_sea("ATLANTIC"))                                     # a Spec can key a cache


def test_three_ways_of_naming_a_sea():
    """Beaufort ↔ WMO sea state ↔ Hs + Tp, both ways; the wind sea typed back as Hs + Tp + gamma is the same
    spectrum."""
    for b in range(1, 13):
        hs, tp, gamma = sea.wind_sea(b)
        assert sea.beaufort_of(hs) == pytest.approx(b, abs=0.01)
        assert sea.sea_state_of_beaufort(b) == sea.sea_state_code(hs)
        u = sea.bft_to_ms(b)
        wp = 2 * math.pi / tp
        w = np.geomspace(0.5 * wp, 5 * wp, 400)
        typed = sea.jonswap(w, hs, tp, gamma)
        wind = sea.spectrum(w, u)
        assert np.max(np.abs(typed - wind)) < 0.01 * wind.max()
    assert sea.wind_sea(6.0)[0] == pytest.approx(sea.hs(sea.components(6.0)), rel=0.06)  # today's Rough: Hs ~2.4 m
    assert [sea.sea_state_code(h) for h in (0.0, 0.05, 0.3, 1.0, 2.0, 3.0, 5.0, 7.0, 11.0, 17.0, 20.0)] == \
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9]
    assert sea.sea_state_name(9) == "Phenomenal"
    for code in range(10):
        hs, tp = sea.from_sea_state(code)
        lo, hi = sea.WMO[code][1:]
        assert lo <= hs <= hi and (code == 0 or sea.sea_state_code(hs) == code)
        assert tp == pytest.approx(min(max(4.5 * math.sqrt(hs), sea.TP_RANGE[0]), sea.TP_RANGE[1]))
    assert sea.from_sea_state(9) == (17.0, pytest.approx(4.5 * math.sqrt(17.0)))
    assert sea.beaufort_of(20.0) == 12.0 and sea.beaufort_of(0.0) == 0.0
    assert sea.beaufort_of_sea_state(5) == pytest.approx(sea.beaufort_of(3.25))
    s = sea.from_wind(6.0, toward=30.0)
    assert (s.hs, s.tp, s.gamma) == sea.wind_sea(6.0) and s.wind_bft == 6.0 and s.toward == 30.0
    assert sea.spec_bft(s) == 6.0 and sea.spec_bft(sea.Spec(hs=s.hs)) == pytest.approx(6.0, abs=0.01)


# ---------------------------------------------------------------------------
# 2. rows that carry omega; today's sea unchanged
# ---------------------------------------------------------------------------

def test_rows_carry_their_own_omega():
    deep = sea.sines(sea.Spec(hs=2.0, tp=8.0))
    assert len(deep) == sea.N_SPEC == 64 and all(len(r) == 6 for r in deep)
    assert all(r[5] == pytest.approx(math.sqrt(sea.G * r[3]), rel=1e-12) for r in deep)
    shallow = sea.sines(sea.Spec(hs=2.0, tp=8.0, depth=8.0))
    assert all(r[5] ** 2 == pytest.approx(sea.G * r[3] * math.tanh(r[3] * 8.0), rel=1e-9) for r in shallow)
    cur = sea.Spec(hs=2.0, tp=8.0, current=(1.5, 30.0))
    ux, uy = sea.current_vector(cur)
    for r in sea.sines(cur):
        assert r[5] == pytest.approx(math.sqrt(sea.G * r[3]) + r[3] * (r[1] * ux + r[2] * uy), rel=1e-12)
    # the wind sea first, then each swell's SWELL_ROWS
    at = sea.study_sea("ATLANTIC")
    parts = sea.rows_by_system(at)
    assert [len(p) for p in parts] == [64 - 2 * sea.SWELL_ROWS, sea.SWELL_ROWS, sea.SWELL_ROWS]
    assert sum(parts, []) == sea.sines(at)
    swell_only = sea.Spec(hs=0.0, swells=(sea.Swell(1.4, 12.0, 0.0, 75.0),))
    assert len(sea.sines(swell_only)) == 64
    assert sea.hs(sea.sines(sea.Spec(hs=3.0, tp=8.0, height_scale=2.0))) == pytest.approx(
        2 * sea.hs(sea.sines(sea.Spec(hs=3.0, tp=8.0))), rel=1e-9)
    assert sea.row_omega((1.0, 1.0, 0.0, 0.1, 0.0)) == math.sqrt(sea.G * 0.1)
    assert sea.row_omega((1.0, 1.0, 0.0, 0.1, 0.0, 0.7)) == 0.7


# today's sea at 0.2.323 (``core/sea.py`` before task 0401): heights and x slopes at five points and moments
X = np.array([0.0, 13.7, -250.3, 1234.5, 40.0])
Y = np.array([0.0, -8.2, 77.7, 2.5, -600.0])
T = np.array([0.0, 1.3, 37.9, 600.0, 3.3])
BEFORE = {
    "CALM": ([-0.028930846, 0.06921106, -0.08088278, -0.009993204, -0.182062805],
             [-0.042730104, 0.158191745, 0.082126424, -0.149855167, 0.003794421]),
    "ROUGH": ([0.016989193, 0.384655169, -0.372217445, -1.106149042, -0.240825699],
              [-0.060172072, 0.057486582, -0.14118376, -0.058192177, -0.122373222]),
    "WIND": ([0.060889358, 0.712214684, 1.3973693, 0.525024283, -0.18146913],
             [-0.101520929, -0.187933883, -0.150429887, 0.154849202, 0.124159613]),
}


@pytest.mark.parametrize("state", ["CALM", "ROUGH", "WIND"])
def test_calm_rough_and_from_the_wind_are_todays(state):
    rows = sea.components(8.0, 30.0) if state == "WIND" else sea.of_state(state)
    assert len(rows) == sea.N_COMPONENTS == 28 and all(len(r) == 5 for r in rows)
    h, sx = BEFORE[state]
    assert np.allclose(sea.height(X, Y, T, rows), h, atol=1e-6)
    assert np.allclose(sea.slope(X, Y, T, rows)[0], sx, atol=1e-6)
    six = [tuple(r) + (math.sqrt(sea.G * r[3]),) for r in rows]        # the same rows with their omega written out
    assert np.allclose(sea.height(X, Y, T, six), h, atol=1e-6)
    d = sea.as_drawn(rows)
    assert d.lam == 0.0 and np.allclose(d.height(X, Y, T), h, atol=1e-6)
    if state == "ROUGH":
        assert sea.foam_threshold(6.0) == pytest.approx(1.870327695, abs=1e-6)
        f5, f6 = sea.foam_field(rows, 6.0), sea.foam_field(six, 6.0)
        assert f5 == f6


def test_same_seed_same_sea():
    a, b = sea.study_sea("NORTH_SEA"), sea.study_sea("NORTH_SEA")
    assert sea.sines(a) == sea.sines(b) and sea.drawn(a) == sea.drawn(b)
    assert sea.sines(sea.study_sea("NORTH_SEA", seed=sea.SEED + 1)) != sea.sines(a)
    sea._sines.cache_clear()
    sea._drawn.cache_clear()
    assert sea.sines(a) == sea.sines(b)                                  # not only the cache


# ---------------------------------------------------------------------------
# 3. measured back: Hs and Tp within 5 %, depth, current
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", list(sea.STUDY_SEAS) + list(SEVERE))
def test_hs_and_tp_measured_back(name):
    """Hs of the whole sea and Tp of each wave system (wind sea, swells) measured back from the drawn sea by drifting
    buoys (16 points, 30 minutes) within 5 % of what was typed; the typed Tp read the same way stays within 3 % of
    the typed number."""
    sp = _spec(name)
    d = sea.drawn(sp)
    m = sea.measure(d)
    assert m["hs"] == pytest.approx(sea.hs_total(sp), rel=0.05)
    for j, ((_hs, tp, *_r), rows) in enumerate(zip(sea.systems(sp), sea.rows_by_system(sp))):
        want = sea.expected_tp(sp, j)
        assert want == pytest.approx(tp, rel=0.03)
        got = sea.measure(sea.as_drawn(rows, current=d.current))["tp"]
        assert got == pytest.approx(want, rel=0.05), (j, got, want)


def test_depth_and_current_change_wavelength_and_period():
    """0396's numbers: an 8 s wave is ~65 m long in 8 m of water (100 m deep); a 1.5 m/s current turns a 5.5 s wave
    into 4.7 s with it and 6.7 s against it, seen from a fixed point (moored buoys measure it)."""
    assert sea.wavelength(8.0) == pytest.approx(99.9, abs=0.1)
    assert sea.wavelength(8.0, 8.0) == pytest.approx(64.9, abs=0.2)
    assert sea.wavelength(12.0, 8.0) == pytest.approx(102.3, abs=0.3)
    for u, want in ((1.5, 4.68), (0.0, 5.5), (-1.5, 6.66)):
        one = sea.Spec(hs=1.0, tp=5.5, gamma=7.0, spread=150.0, current=(u, 0.0))
        assert sea.seen_period(one, 5.5, 0.0) == pytest.approx(want, abs=0.02)
        moored = sea.measure(sea.drawn(one), drift=False)["tp"]
        assert moored == pytest.approx(sea.expected_tp(one, drift=False), rel=0.05)
        assert moored == pytest.approx(want, rel=0.05)
    # the depth's TMA factor keeps a typed Hs; the rows are shorter and slower in shallow water
    shallow, deep = sea.Spec(hs=1.5, tp=8.0, depth=8.0), sea.Spec(hs=1.5, tp=8.0)
    assert sea.hs(sea.sines(shallow)) == pytest.approx(1.5, rel=0.02)
    peak_s = max(sea.sines(shallow), key=lambda r: r[0])
    peak_d = max(sea.sines(deep), key=lambda r: r[0])
    assert 2 * math.pi / peak_s[3] < 0.75 * 2 * math.pi / peak_d[3]


# ---------------------------------------------------------------------------
# 4. the crest push and the sea as drawn
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["NORTH_SEA", "STORM", "HARBOUR", "GLASSY", "PHENOMENAL_20"])
def test_no_fold_at_full_chop(name):
    """At full chop the drawn surface never folds: its Jacobian stays above 0.1 on 40,000 points and moments the
    limit never saw (it is set for 0.15), and above 0.15 almost everywhere."""
    from dataclasses import replace
    sp = replace(_spec(name), chop=1.0)
    d = sea.drawn(sp)
    assert d.lam == pytest.approx(sea.chop_limit(d.rows)) and d.lam > 0
    r = np.random.default_rng(99)
    x, y, t = r.uniform(-2000, 2000, 40000), r.uniform(-2000, 2000, 40000), r.uniform(0, 1200, 40000)
    jxx, jxy, jyy = sea._strain(x, y, t, d.rows)
    det = (1 + d.lam * jxx) * (1 + d.lam * jyy) - (d.lam * jxy) ** 2
    assert det.min() > 0.1, det.min()
    assert np.mean(det < 0.15) < 1e-3
    half = sea.drawn(replace(sp, chop=0.5))
    assert half.lam == pytest.approx(0.5 * d.lam)


def test_height_slope_and_speed_as_drawn():
    sp = sea.study_sea("STORM")
    d = sea.drawn(sp)
    assert d.lam > 0
    r = np.random.default_rng(5)
    x0, y0 = r.uniform(-300, 300, 500), r.uniform(-300, 300, 500)
    t = 17.3
    px, py = sea.push(x0, y0, t, d.rows, d.lam)
    xw, yw = x0 + px, y0 + py                                          # where the drawn surface puts them
    assert np.hypot(px, py).max() > 1.0                                 # a storm's crests move metres
    rx, ry = d.rest(xw, yw, t)
    assert np.abs(rx - x0).max() < 1e-6 and np.abs(ry - y0).max() < 1e-6
    assert np.allclose(d.height(xw, yw, t), sea.height(x0, y0, t, d.rows), atol=1e-6)
    # the drawn slope is the height's gradient at a world point
    e = 1e-3
    sx, sy = d.slope(xw, yw, t)
    fx = (d.height(xw + e, yw, t) - d.height(xw - e, yw, t)) / (2 * e)
    fy = (d.height(xw, yw + e, t) - d.height(xw, yw - e, t)) / (2 * e)
    assert np.allclose(sx, fx, atol=2e-5) and np.allclose(sy, fy, atol=2e-5)
    n = d.normal(xw, yw, t)
    assert np.allclose(n[0] ** 2 + n[1] ** 2 + n[2] ** 2, 1.0)
    # no push: the plain formulas
    flat = sea.drawn(sea.study_sea("STORM", chop=0.0))
    assert flat.lam == 0.0
    assert np.allclose(flat.height(x0, y0, t), sea.height(x0, y0, t, flat.rows))
    assert np.allclose(flat.slope(x0, y0, t)[0], sea.slope(x0, y0, t, flat.rows)[0])


def test_water_speed_of_one_wave():
    """Linear orbital velocity: deep water a omega e^(kz); finite depth a omega cosh(k(z+h)) / sinh(kh); a current
    adds itself and its omega is taken out."""
    a, k = 0.5, 0.05
    w = math.sqrt(sea.G * k)
    deep = sea.as_drawn([(a, 1.0, 0.0, k, 0.0, w)])
    x = np.linspace(0, 2 * math.pi / k, 200)
    u, v, ww = deep.velocity(x, 0.0 * x, 0.0)
    assert np.abs(u).max() == pytest.approx(a * w, rel=1e-3) and np.abs(v).max() < 1e-12
    assert np.abs(ww).max() == pytest.approx(a * w, rel=1e-3)
    u2, _v, _w = deep.velocity(x, 0.0 * x, 0.0, z=-10.0)
    assert np.abs(u2).max() == pytest.approx(a * w * math.exp(-k * 10.0), rel=1e-3)
    h = 12.0
    ws = math.sqrt(sea.G * k * math.tanh(k * h))
    shallow = sea.as_drawn([(a, 1.0, 0.0, k, 0.0, ws)], depth=h)
    u3, _v, w3 = shallow.velocity(x, 0.0 * x, 0.0)
    assert np.abs(u3).max() == pytest.approx(a * ws * math.cosh(k * h) / math.sinh(k * h), rel=1e-3)
    assert np.abs(w3).max() == pytest.approx(a * ws, rel=1e-3)
    cur = sea.as_drawn([(a, 1.0, 0.0, k, 0.0, w + k * 1.2)], current=(1.2, 0.0))
    u4, _v, _w = cur.velocity(x, 0.0 * x, 0.0)
    assert (u4 - 1.2).max() == pytest.approx(a * w, rel=1e-3)


def test_foam_field_reads_each_rows_omega():
    rows = sea.sines(sea.study_sea("SHALLOW"))
    field = sea.foam_field(rows, 5.0)
    assert [tm.wt for tm in field.terms[:len(rows)]] == [-r[5] for r in rows]


# ---------------------------------------------------------------------------
# inside Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _hull(name, L=60.0, B=14.0, depth=6.0):
    me = bpy.data.meshes.new(name)
    x0, x1, y, z = -L / 2, L / 2, B / 2, depth
    v = [(x0, 0, 0), (x0 + 8, -y, 0), (x1, -y, 0), (x1, y, 0), (x0 + 8, y, 0),
         (x0, 0, z), (x0 + 8, -y, z), (x1, -y, z), (x1, y, z), (x0 + 8, y, z)]
    f = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
    me.from_pydata(v, [], f)
    me.update()
    return me


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented hull", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", _hull("Hull"))
    sc.collection.objects.link(ob)
    ob.parent = root
    ob["fr_kind"] = "part"
    ob["fr_uid"] = "hull"
    bpy.context.view_layer.update()
    s = sc.fresing
    s.background = "SEA"
    s.water_level = 3.0
    s.env_detail = "DETAILED"
    s.sea_moving = True
    return sc


def _env(role):
    return [o for o in bpy.data.objects if o.get(surroundings.TAG) == role]


def _apply(sc, spec=None):
    from fresing_render.blender import world
    if spec is None:
        world.apply(sc, sc.fresing)
    else:
        with surroundings.spec_sea(spec):
            world.apply(sc, sc.fresing)
    bpy.context.view_layer.update()


def _points(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    e.to_mesh_clear()
    return co.reshape(-1, 3)


def _seconds(sc, frame):
    return frame / (sc.render.fps / sc.render.fps_base)


def test_a_spec_sea_is_drawn_as_the_core_says(scene):
    """The Detailed mesh of a 64-wave sea with depth, current, a swell and the crest push lies where
    ``core.sea.Drawn.height`` puts the water at its (pushed) place – micrometres, at two moments."""
    spec = sea.study_sea("NORTH_SEA")
    _apply(scene, spec)
    sea_ob = _env("sea")[0]
    d = sea.drawn(spec)
    assert d.lam > 0 and len(d.rows) == 64
    drawn = sea.Drawn(tuple(sea.geometry_rows(d.rows)), d.lam)
    moved = 0.0
    for frame in (1, 37):
        scene.frame_set(frame)
        p = _points(sea_ob)
        near = np.hypot(p[:, 0], p[:, 1]) < 5.0                # no wave faded out here (each fades from 5 lengths)
        assert near.sum() > 1000
        want = drawn.height(p[near, 0], p[near, 1], _seconds(scene, frame))
        assert np.abs(p[near, 2] - want).max() < 1e-4
        moved = max(moved, float(np.abs(p[near, 2]).max()))
    assert moved > 0.2
    # every point keeps its rest place for the shader
    me = sea_ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    assert "fr_rest" in me.attributes and "fr_pushed" in me.attributes
    sea_ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()


def test_hull_foam_rides_on_the_pushed_water(scene):
    spec = sea.study_sea("STORM")
    _apply(scene, spec)
    ob, sea_ob = _env("hull_foam")[0], _env("sea")[0]
    d = sea.drawn(spec)
    rows = sea.geometry_rows(d.rows)
    near = max(40.0, 5.0 * 60.0)
    frame = 30
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    p = _points(ob)
    world = np.array(ob.matrix_world) @ np.column_stack([p, np.ones(len(p))]).T
    local = (np.linalg.inv(np.array(sea_ob.matrix_world)) @ world).T[:, :3]
    t = _seconds(scene, frame)

    def fades(x, y):
        r = np.hypot(x, y)
        return [np.clip((8 * (2 * math.pi / w[3]) - r) / (3 * (2 * math.pi / w[3])), 0, 1)
                if 10 * math.pi / w[3] < 1.6 * near else np.ones_like(r) for w in rows]

    x, y = local[:, 0], local[:, 1]
    x0, y0 = x.copy(), y.copy()
    for _ in range(80):                                   # the rest point of the faded push, to convergence
        px, py = np.zeros_like(x), np.zeros_like(x)
        for w, f in zip(rows, fades(x0, y0)):
            a, b = sea.push(x0, y0, t, [w], d.lam)
            px += a * f
            py += b * f
        x0, y0 = x - px, y - py
    want = sum(sea.height(x0, y0, t, [w]) * f for w, f in zip(rows, fades(x0, y0))) + surroundings.HULL_FOAM_LIFT
    err = np.abs(local[:, 2] - want)
    assert err.max() < 0.05 and np.percentile(err, 95) < 0.02, (err.max(), np.percentile(err, 95))


def test_the_water_reads_the_rest_point_and_stays_scripts_off(scene):
    spec = sea.study_sea("BALTIC")
    _apply(scene, spec)
    mat = _env("sea")[0].data.materials[0]
    assert mat["fr_chop"] == pytest.approx(sea.drawn(spec).lam)
    assert len(json.loads(mat["fr_waves"])) == 64 and all(len(r) == 6 for r in json.loads(mat["fr_waves"]))
    names = {n.attribute_name for n in mat.node_tree.nodes if n.type == "ATTRIBUTE" and n.attribute_type == "GEOMETRY"}
    assert {"fr_rest", "fr_pushed"} <= names
    assert any(n.type == "VECT_MATH" and n.operation == "CROSS_PRODUCT" for n in mat.node_tree.nodes)
    owners = list(bpy.data.objects) + [m.node_tree for m in bpy.data.materials if m.node_tree] + \
        list(bpy.data.node_groups)
    for owner in owners:
        ad = getattr(owner, "animation_data", None)
        for fc in (ad.drivers if ad else []):
            assert fc.driver.type != "SCRIPTED" or fc.driver.is_simple_expression, fc.driver.expression
    # Simple: the same material, no geometry: the shader reads the waves where it shades
    scene.fresing.env_detail = "SIMPLE"
    _apply(scene, spec)
    assert [m.name for m in _env("sea")[0].modifiers] == ["Horizon"]     # (task 0405: only the rings' place)
    assert _env("sea")[0].data.materials[0]["fr_chop"] > 0


def test_today_s_sea_has_no_new_nodes(scene):
    s = scene.fresing
    for state in ("CALM", "ROUGH"):
        s.sea_state = state
        _apply(scene)
        sea_ob = _env("sea")[0]
        ng = sea_ob.modifiers["Waves"].node_group
        kinds = {n.bl_idname for n in ng.nodes}
        assert "GeometryNodeStoreNamedAttribute" not in kinds and "GeometryNodeGroup" not in kinds
        mat = sea_ob.data.materials[0]
        assert mat["fr_chop"] == 0.0
        assert not any(n.type == "ATTRIBUTE" and n.attribute_name == "fr_rest" for n in mat.node_tree.nodes)
        assert json.loads(mat["fr_waves"]) == [[round(v, 7) for v in r] for r in sea.of_state(state)]


def test_nothing_of_a_spec_is_saved(scene):
    """Task 0401 adds no saved setting: a Spec's sea is built only inside ``spec_sea``; the next build is today's."""
    _apply(scene, sea.study_sea("LAKE"))
    key = surroundings.root_object()["fr_key"]
    assert '"spec"' in key
    assert surroundings.sea_spec(scene.fresing) is None
    _apply(scene)                                          # outside: the key differs, today's Calm again
    assert '"spec"' not in surroundings.root_object()["fr_key"]
    assert json.loads(_env("sea")[0].data.materials[0]["fr_waves"]) == \
        [[round(v, 7) for v in r] for r in sea.of_state(scene.fresing.sea_state)]


def test_the_wake_draws_on_a_spec_sea(scene):
    """Vessel at work "Ahead" (task 0154): the wake, the Kelvin waves and the bow wave are drawn on a 64-wave sea with
    depth and current as on today's."""
    s = scene.fresing
    s.vessel_work.mode = "AHEAD"
    s.weather.vessel_speed = 8.0
    _apply(scene, sea.study_sea("SHALLOW"))
    mat = _env("sea")[0].data.materials[0]
    assert mat["fr_wake"] and mat["fr_vw"]
    from fresing_render.blender import wake
    assert mat.node_tree.nodes[wake.NODE].node_tree["fr_wake_tree"] == "straight"      # (task 0838b)
    assert _env("hull_foam")
