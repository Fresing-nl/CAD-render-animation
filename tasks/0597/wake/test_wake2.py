"""Study 0597 W – tests of the wake round 2 prototype.

    ~/venv/bin/python -m pytest tasks/0597/wake/test_wake2.py -q        (about a minute; the last tests need bpy)

* the passage map against brute force: a turn, a stop, a track that crosses itself, the edge of the picture;
* the fields' numbers (lifetimes, widths, the wake angle);
* what the shader's nodes compute against the NumPy reference, point by point: a grid of small squares, each with
  its own inputs as face attributes, rendered by Cycles as plain emission (one sample, box filter) and read back.
"""

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import scenarios  # noqa: E402
import wake2 as W  # noqa: E402

SHIP = W.Hull(length=119.84, hb=13.5, props=((5.5, 6.5, 3.4), (5.5, -6.5, 3.4)), foam_fade=4.0)
RIB = W.Hull(length=9.0, hb=1.3, props=((0.0, 0.0, 0.5),), foam_fade=4.0)
HL = 59.92


def _map(track, texel=1.0, **kw):
    sx, sy = track.stern(HL)
    return W.passage_map(track.t, sx, sy, track.u, texel=texel, **kw), (sx, sy)


def _points_near(m, n, rng, far=120.0):
    """Random points within ``far`` of the polyline."""
    k = rng.integers(0, len(m.s) - 1, n)
    f = rng.random(n)
    x = m.px[k] + (m.px[k + 1] - m.px[k]) * f + rng.uniform(-far, far, n) * 0.7
    y = m.py[k] + (m.py[k + 1] - m.py[k]) * f + rng.uniform(-far, far, n) * 0.7
    return x, y


# ---------------------------------------------------------------------------
# the map
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("texel, tol_d, tol_t, tol_s", [(1.0, 0.03, 0.05, 0.15), (2.0, 0.08, 0.10, 0.30)])
def test_map_of_a_turn_matches_the_exact_distance_and_time(texel, tol_d, tol_t, tol_s):
    tr = scenarios.turn(HL)
    m, _ = _map(tr, texel)
    assert m.first is None                                     # the track never comes back near itself
    rng = np.random.default_rng(3)
    x, y = _points_near(m, 400, rng)
    first, last = W.exact(m.px, m.py, m.s, m.t_in, m.t_out, m.pu, x, y, reach=m.reach, pa=m.pa)
    d, T, s, U = m.read(x, y)
    # where the nearest point jumps (the inside of the turn far from the track: |d| > the radius is not in reach
    # here; the track's two ends) the picture is not smooth: compare where the exact answer is smooth nearby
    ok = np.isfinite(last[:, 0]) & (np.abs(last[:, 0]) < m.reach - 2 * texel)
    assert ok.sum() > 250
    assert np.abs(d[ok] - last[ok, 0]).max() < tol_d
    # the time read off the picture, as metres of travel (where she slows down the time changes fast along the path:
    # 2 s per metre at 1 kn; at a stop it jumps – see the stop test)
    assert np.abs((T[ok] - last[ok, 1]) * last[ok, 3]).max() < 0.35
    fast = last[ok, 3] > 4.0
    assert fast.sum() > 150 and np.abs((T[ok] - last[ok, 1])[fast]).max() < tol_t
    assert np.abs(s[ok] - last[ok, 2]).max() < tol_s
    assert np.abs(U[ok] - last[ok, 3]).max() < 0.05


def test_round_a_bend_the_map_reads_the_arc_not_the_chords():
    """A circle of 200 m sailed at 6 m/s: the arc length and the time at a point are the angle's, also 120 m inside
    and outside the path (read off the chords alone they jump by chord x distance / radius from texel to texel)."""
    R, v = 200.0, 6.0
    t = np.arange(0.0, 0.6 * 2 * math.pi * R / v, 0.25)
    a = v * t / R
    m = W.passage_map(t, R * np.sin(a), R * (1.0 - np.cos(a)), np.full(len(t), v), texel=1.0)
    assert m.first is None and 20 < m.info["segments"] < 400
    rng = np.random.default_rng(11)
    ang = rng.uniform(0.15, 0.6 * 2 * math.pi - 0.15, 500)
    r = R + rng.uniform(-120.0, 120.0, 500)
    x, y = r * np.sin(ang), R - r * np.cos(ang)
    d, T, s, U = m.read(x, y)
    assert np.abs(d - (R - r)).max() < 0.04                    # port + = the inside of a turn to port
    assert np.abs(s - R * ang).max() < 0.12
    assert np.abs(T - R * ang / v).max() < 0.02
    # … and smooth from texel to texel: the arc length never jumps
    row = m.last[int((R - m.y0) / m.texel)]
    near = np.abs(row[:, 0]) < 140.0
    step = np.abs(np.diff(row[:, 2]))[near[1:] & near[:-1]]
    assert step.max() < 3.0 * m.texel


def test_the_trail_ends_at_a_stop_and_keeps_ageing():
    tr = scenarios.turn(HL)
    m, (sx, sy) = _map(tr, 1.0)
    t_stop = tr.t[np.argmax(tr.u < 1e-9)]                      # the moment she lies still
    t_end = tr.t[-1]
    assert t_end - t_stop > 100.0
    # a point 3 m behind the stern's last place, on the track
    ex, ey = sx[-1], sy[-1] - 3.0                              # (she ends heading +y)
    d, T, s, U = m.read(ex, ey)
    assert abs(d) < 0.3 and T < t_stop + 0.5                   # the stern passed BEFORE the stop, not at the end
    assert U == pytest.approx(math.sqrt(2 * (10 * 0.514444 / 45.0) * 3.0), abs=0.1)   # … slowly (she slowed evenly)
    # the stern's arc length stands still while she lies, so does everything measured along the path …
    assert m.s_at(t_stop + 1.0) == pytest.approx(m.s_at(t_end), abs=1e-6)
    # … and the trail keeps ageing: 100 m back the slick is weaker 2 min later, the foam is gone
    bx, by = sx[-1], sy[-1] - 100.0
    early = W.all_fields(m, bx, by, t_stop + 5.0, SHIP)
    late = W.all_fields(m, bx, by, t_stop + 125.0, SHIP)
    assert late["age"] == pytest.approx(early["age"] + 120.0, abs=1e-3)
    assert 0.3 < late["slick"] < early["slick"] * 0.8
    assert late["foam"] < 0.02 < early["foam"]
    # ahead of where she stopped nothing ever shows
    ahead = W.all_fields(m, sx[-1] + 0.0, sy[-1] + 2 * HL + 30.0, t_end, SHIP)
    assert ahead["foam"] == 0.0 and ahead["slick"] == 0.0 and ahead["bubbles"] == 0.0


def test_a_track_that_crosses_itself_keeps_both_passages():
    tr = scenarios.circle(HL)
    m, (sx, sy) = _map(tr, 1.0)
    assert m.first is not None and m.info["layers"] == 2
    # the crossing: where the stern's path meets itself (the full circle closes on the first leg)
    i = np.arange(len(sx))
    a, c = np.meshgrid(i[::8], i[::8], indexing="ij")
    far = (c - a) > 400
    dist = np.where(far, np.hypot(sx[a] - sx[c], sy[a] - sy[c]), np.inf)
    ia, ic = np.unravel_index(np.argmin(dist), dist.shape)
    ia, ic = int(a[ia, ic]), int(c[ia, ic])
    assert dist.min() < 3.0
    cx, cy = sx[ia], sy[ia]
    t1, t2 = tr.t[ia], tr.t[ic]
    assert t2 - t1 > 100.0
    f = m.read(cx, cy, "first")
    l = m.read(cx, cy, "last")
    assert abs(f[0]) < 2.5 and abs(l[0]) < 2.5
    assert f[1] == pytest.approx(t1, abs=1.5) and l[1] == pytest.approx(t2, abs=1.5)
    # between the two passages the older wake shows (from the first layer), the younger one not yet
    mid = (t1 + t2) / 2
    old = W.all_fields(m, cx, cy, mid, SHIP, layer="first")
    new = W.all_fields(m, cx, cy, mid, SHIP, layer="last")
    assert old["slick"] > 0.5 and old["age"] == pytest.approx(mid - t1, abs=1.5)
    assert new["slick"] == 0.0 and new["foam"] == 0.0 and new["age"] < 0
    # after the second passage both are there; the shader takes the larger
    late_old = W.all_fields(m, cx, cy, t2 + 20.0, SHIP, layer="first")
    late_new = W.all_fields(m, cx, cy, t2 + 20.0, SHIP, layer="last")
    assert late_new["foam"] > 0.3 > late_old["foam"]
    assert late_old["slick"] > 0.3
    # both layers against brute force at random points (texels with one passage: nothing in the older layer)
    rng = np.random.default_rng(5)
    x, y = _points_near(m, 300, rng, far=100.0)
    first, last = W.exact(m.px, m.py, m.s, m.t_in, m.t_out, m.pu, x, y, reach=m.reach + 2 * m.texel, pa=m.pa)
    d1, T1, s1, U1 = m.read(x, y, "first")
    d2, T2, s2, U2 = m.read(x, y, "last")
    two = np.isfinite(first[:, 0]) & np.isfinite(last[:, 0]) & (np.abs(first[:, 1] - last[:, 1]) > 30.0) \
        & (np.abs(first[:, 0]) < 100.0) & (np.abs(last[:, 0]) < 100.0)
    assert two.sum() > 20
    good1 = two & (np.abs(d1 - first[:, 0]) < 0.3)
    good2 = two & (np.abs(d2 - last[:, 0]) < 0.3)
    # (a few points lie where the nearest point of ONE passage jumps – the middle of the circle – and read mixed)
    assert good1.sum() > 0.9 * two.sum() and good2.sum() > 0.9 * two.sum()
    assert np.abs((T1 - first[:, 1])[good1]).max() < 1.0 and np.abs((T2 - last[:, 1])[good2]).max() < 1.0


def test_outside_the_picture_and_far_from_the_track_there_is_nothing():
    tr = scenarios.turn(HL)
    m, _ = _map(tr, 2.0)
    h, w = m.shape
    sent = W.SENTINEL * m.reach
    for edge in (m.last[0], m.last[-1], m.last[:, 0], m.last[:, -1]):
        assert np.all(edge[:, 0] == np.float32(sent))          # a border of "no passage": EXTEND reads it outside
    for (x, y) in ((m.x0 - 500.0, m.y0 - 500.0), (m.x0 + w * m.texel + 40.0, m.y0 + 10.0), (1e5, 1e5)):
        d, T, s, U = m.read(x, y)
        assert d == pytest.approx(sent)
        f = W.all_fields(m, x, y, 300.0, SHIP)
        assert all(f[k] == 0.0 for k in ("foam", "bubbles", "slick", "arms", "kelvin", "churn"))
    # every field is 0 at the reach and beyond
    d = np.array([m.reach, m.reach + 1.0, sent])
    for fn in (W.foam, W.bubbles, W.slick):
        assert np.all(fn(d, 10.0, 5.0, SHIP) == 0.0)


def test_the_map_is_quick_and_a_straight_leg_is_one_segment():
    tr = scenarios.straight(HL, 10.0, 600.0)
    m, _ = _map(tr, 1.0)
    assert m.info["segments"] == 1 and m.info["length_m"] == pytest.approx(3086.7, abs=1.0)
    assert m.seconds < 2.0
    rng = np.random.default_rng(1)
    x = rng.uniform(m.px[0] + 5, m.px[-1] - 5, 200)
    y = rng.uniform(-140, 140, 200)
    d, T, s, U = m.read(x, y)
    assert np.abs(d - y).max() < 1e-3                          # port of a track along +x is +y
    assert np.abs(s - (x - m.px[0])).max() < 2e-3
    assert np.abs(T - (x - m.px[0]) / (10 * W.KNOT)).max() < 2e-3


# ---------------------------------------------------------------------------
# the fields
# ---------------------------------------------------------------------------

def test_foam_fades_as_the_apps_wake_and_the_others_last_minutes():
    kn = 10.0
    U = kn * W.KNOT
    # the app's wake: exp(-x / (12 kn + 20 m)) on the middle line = an e-fold of 27.2 s at 10 kn (Foam fade 4 s)
    assert W.foam_tau(U, SHIP) == pytest.approx((12 * kn + 20) / U, rel=1e-3)
    assert W.foam_tau(U, W.Hull(foam_fade=8.0)) == pytest.approx(2 * (12 * kn + 20) / U, rel=1e-3)
    a = np.array([0.0, 30.0, 60.0, 180.0, 600.0])
    f, b, s = (fn(0.0, np.maximum(a, 1e-6), U, SHIP) for fn in (W.foam, W.bubbles, W.slick))
    assert f[1] == pytest.approx(math.exp(-30 / 27.22), rel=2e-2) and f[3] < 0.002
    assert b[0] == pytest.approx(1.0, abs=1e-3) and 0.2 < b[2] < 0.4 and 0.05 < b[3] < 0.2 and b[4] < 0.01
    assert s[0] == pytest.approx(W.SLICK_FULL, rel=1e-3) and s[3] > 0.5 and 0.15 < s[4] < 0.3
    # the band widens as (distance)^(1/5): 10 x further = 1.58 x wider
    w = W.half_width(np.array([60.0, 600.0]), U, SHIP)
    assert w[1] / w[0] == pytest.approx(10 ** 0.2, rel=1e-6) and 20.0 < w[0] < 30.0


def test_wake_angle_by_froude_number():
    assert math.degrees(W.wake_angle(0.15)) == pytest.approx(19.47, abs=1e-6)          # the ship at 10 kn
    fr_rib = 25 * W.KNOT / math.sqrt(W.G * 9.0)
    fr_ctv = 25 * W.KNOT / math.sqrt(W.G * 24.0)
    assert fr_rib == pytest.approx(1.369, abs=2e-3) and fr_ctv == pytest.approx(0.838, abs=2e-3)
    assert math.degrees(W.wake_angle(fr_rib)) == pytest.approx(8.35, abs=0.05)
    assert math.degrees(W.wake_angle(fr_ctv)) == pytest.approx(13.63, abs=0.05)
    # below FAST[0] the waves are exactly the app's Kelvin pattern
    sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
    from fresing_render.core import vessel_work as VW
    rng = np.random.default_rng(2)
    xb, y = rng.uniform(1, 600, 500), rng.uniform(-200, 200, 500)
    assert np.abs(W.kelvin2(xb, y, 10 * W.KNOT, SHIP) - VW.kelvin(xb, y, 10.0)).max() < 1e-9
    # a fast boat: the tallest waves lie near the V's angle, not at Kelvin's 19.47°
    xs = 60.0
    ys = np.linspace(0.5, xs * math.tan(W.KELVIN), 400)
    env = np.array([np.abs(W.kelvin2(xs + np.linspace(0, 8, 60), yy, 25 * W.KNOT, RIB)).max() for yy in ys])
    assert math.degrees(math.atan(ys[np.argmax(env)] / xs)) == pytest.approx(8.35, abs=2.5)


def test_churn_two_streams_run_into_one():
    beam = 2 * SHIP.hb
    near = W.churn(np.array([6.5, 0.0, -6.5]), 8.0, 1.0, SHIP)
    assert near[0] > 0.5 and near[2] > 0.5 and near[1] < 0.05            # two streams behind the two propellers
    dd = np.linspace(-30.0, 30.0, 61)
    far = W.churn(dd, 4.2 * beam, 1.0, SHIP)                             # … one in the middle a few beams aft
    assert far[30] == far.max() > 0.2 and np.allclose(far, far[::-1])
    assert np.all(np.diff(far[30:]) <= 1e-12)                            # (falling from the middle outwards)
    assert W.churn(0.0, -1.0, 1.0, SHIP) == 0.0 and np.all(W.churn(np.array([6.5]), 8.0, 0.0, SHIP) == 0.0)


def test_trough_and_rooster_tail_only_when_planing():
    U = 25 * W.KNOT
    h, white = W.trough(0.0, np.array([1.0, 6.0, 12.5, 40.0]), U, RIB)
    assert h[0] < -0.3 and h[2] > 0.4 and abs(h[3]) < 0.01             # the hollow, the tail, nothing far behind
    assert white[2] > 0.8
    h2, w2 = W.trough(0.0, np.array([1.0, 60.0]), 10 * W.KNOT, SHIP)
    assert np.all(h2 == 0.0) and np.all(w2 == 0.0)


# ---------------------------------------------------------------------------
# the shader's nodes against the reference (Blender)
# ---------------------------------------------------------------------------

NX, NY, PX = 48, 27, 4
OFFSET = 8.0


@pytest.fixture(scope="module")
def blender():
    bpy = pytest.importorskip("bpy")
    sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    return bpy


def _grid(bpy, attrs: dict):
    """A grid of NX x NY squares seen from above, each PX x PX pixels; ``attrs``: name -> (N, 3) per square."""
    sc = bpy.context.scene
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob)
    verts, faces = [], []
    for j in range(NY):
        for i in range(NX):
            k = len(verts)
            verts += [(i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0)]
            faces.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("grid")
    me.from_pydata(verts, [], faces)
    for name, v in attrs.items():
        a = me.attributes.new(name, "FLOAT_VECTOR", "FACE")
        a.data.foreach_set("vector", np.ascontiguousarray(v, np.float32).ravel())
    ob = bpy.data.objects.new("grid", me)
    sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = NX
    cam.location = (NX / 2, NY / 2, 10.0)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.pixel_filter_type = "BOX"
    sc.cycles.filter_width = 1.0
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = NX * PX, NY * PX, 100
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.exr_codec = "OPEN_EXR", "RGB", "32", "ZIP"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = False
    sc.world.color = (0, 0, 0)
    return ob


def _eval(bpy, ob, tmp, build, n_out: int):
    """``build(b, attr)`` -> a list of sockets; returns their values per square (N, n_out)."""
    from fresing_render.blender import surroundings as S
    sc = bpy.context.scene
    out = np.zeros((NX * NY, n_out))
    mat = bpy.data.materials.new("eval")
    mat.use_nodes = True
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    nt = mat.node_tree
    nt.nodes.clear()
    b = S._NB(nt)

    def attr(name):
        return b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs["Vector"])
    socks = build(b, attr)
    assert len(socks) == n_out
    em = nt.nodes.new("ShaderNodeEmission")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], o.inputs["Surface"])
    for k in range(0, n_out, 3):
        trio = socks[k:k + 3]
        comb = b.comb(*[b.math("ADD", s, OFFSET) for s in trio] + [OFFSET] * (3 - len(trio)))
        for link in list(em.inputs["Color"].links):
            nt.links.remove(link)
        nt.links.new(comb, em.inputs["Color"])
        path = os.path.join(str(tmp), f"eval_{k}.exr")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        px = np.array(img.pixels[:], np.float64).reshape(NY * PX, NX * PX, 4)
        bpy.data.images.remove(img)
        centre = px[PX // 2::PX, PX // 2::PX, :3].reshape(-1, 3) - OFFSET
        out[:, k:k + len(trio)] = centre[:, :len(trio)]
    bpy.data.materials.remove(mat)
    return out


def test_the_nodes_compute_what_the_reference_computes(blender, tmp_path):
    bpy = blender
    import shader2
    rng = np.random.default_rng(11)
    n = NX * NY
    for hull, kn_hi, fast in ((SHIP, 14.0, False), (RIB, 35.0, True)):
        t_now, s_now, load = 400.0, 2000.0, 0.8
        U = rng.uniform(0.0, kn_hi, n) * W.KNOT
        U[:20] = rng.uniform(0.0, 2.5, 20) * W.KNOT             # the slow end, where everything switches on
        age = np.concatenate([rng.uniform(-5, 60, n // 2), rng.uniform(0, 700, n - n // 2)])
        d = rng.normal(0.0, 4.0 * hull.hb, n)
        d[::7] = rng.uniform(-160, 160, len(d[::7]))            # … out to the reach and beyond
        xs = np.where(rng.random(n) < 0.5, U * age, rng.uniform(-10, 40 * hull.hb, n))
        wob = rng.uniform(-1, 1, n) * W.WOBBLE[0] * hull.hb
        T, s = t_now - age, s_now - xs
        ob = _grid(bpy, {"a0": np.stack([d, T, s], 1), "a1": np.stack([U, wob, np.zeros(n)], 1)})
        names = ["foam", "late", "bubbles", "slick", "arms", "kelvin", "churn", "trough", "rooster"]

        def build(b, attr):
            a0, a1 = attr("a0"), attr("a1")
            dd, TT, ss, UU, ww = a0["X"], a0["Y"], a0["Z"], a1["X"], a1["Y"]
            f = shader2.field_nodes(b, dd, TT, ss, UU, t_now, s_now, hull, W.REACH, ww)
            kel = shader2.kelvin2_nodes(b, b.math("ADD", f["xs"], hull.length), dd, UU, hull, None, fast=fast)
            ch = shader2.churn_nodes(b, dd, f["xs"], load, hull)
            th, tw = shader2.trough_nodes(b, dd, f["xs"], UU, hull)
            return [f["foam"], f["late"], f["bubbles"], f["slick"], f["arms"], kel, ch, th, tw]
        got = _eval(bpy, ob, tmp_path, build, len(names))
        d32, T32, s32, U32, w32 = (np.float32(v).astype(float) for v in (d, T, s, U, wob))
        age32, xs32 = t_now - T32, s_now - s32
        hull_f = hull if fast else hull
        th, tw = W.trough(d32, xs32, U32, hull)
        kel = W.kelvin2(xs32 + hull.length, d32, U32, hull)
        if not fast:                                            # (the ship's nodes leave the fast branch out)
            import fresing_render.core.vessel_work as VW  # noqa: F401
            assert hull.froude(kn_hi * W.KNOT) < W.FAST[0]
        want = {"foam": W.foam(d32, age32, U32, hull_f, w32), "late": W.foam_late(age32, U32, hull),
                "bubbles": W.bubbles(d32, age32, U32, hull, w32), "slick": W.slick(d32, age32, U32, hull, w32),
                "arms": W.arms(d32, xs32, age32, U32, hull), "kelvin": kel,
                "churn": W.churn(d32, xs32, load, hull), "trough": th, "rooster": tw}
        for k, name in enumerate(names):
            err = np.abs(got[:, k] - want[name])
            # the Kelvin phase is ~k0 * x: float32 in the nodes against float64 here, on a cosine of up to 1e4 rad
            tol = 2e-2 if name == "kelvin" else 2e-4
            bad = err > tol
            assert bad.mean() < (0.02 if name == "kelvin" else 0.002), (hull.length, name, float(err.max()),
                                                                         int(bad.sum()))
            if fast or name not in ("trough", "rooster"):       # (a ship never planes: no trough to see)
                assert np.abs(want[name]).max() > 0.05, name   # (the test really saw the field)


def test_the_map_is_read_as_the_reference_reads_it(blender, tmp_path):
    bpy = blender
    import shader2
    tr = scenarios.circle(HL)
    m, _ = _map(tr, 2.0)
    paths = shader2.write_map(m, str(tmp_path), "t")
    assert len(paths) == 2
    imgs = shader2.load_images(paths)
    rng = np.random.default_rng(4)
    n = NX * NY
    x, y = _points_near(m, n, rng, far=170.0)
    x[:10], y[:10] = m.x0 - rng.uniform(1, 300, 10), m.y0 - rng.uniform(1, 300, 10)      # outside the picture
    ob = _grid(bpy, {"a0": np.stack([x, y, np.zeros(n)], 1)})
    meta = shader2.map_meta(m)
    for img, layer in zip(imgs, ("last", "first")):
        def build(b, attr):
            a0 = attr("a0")
            return list(shader2.read_map(b, img, a0["X"], a0["Y"], meta))
        got = _eval(bpy, ob, tmp_path, build, 4)
        x32, y32 = np.float32(x).astype(float), np.float32(y).astype(float)
        want = np.stack(m.read(x32, y32, layer), 1)
        err = np.abs(got - want)
        # (bilinear weights in float32 on values up to ~2,500 m / 500 s; a texel edge can fall either way)
        smooth = err.max(axis=1) < 0.05
        assert smooth.mean() > 0.97, (layer, float(np.sort(err.max(axis=1))[-30]))
        assert np.all(np.abs(got[:10, 0] - W.SENTINEL * m.reach) < 1e-3)
