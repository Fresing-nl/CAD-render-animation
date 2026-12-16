"""Task 0403 (piece C): a sea cable's hang in a current (fresing_render/core/catenary.py ``hang_current``,
``hang_off(current=)``, ``hang_off_steady(current=)``; fresing_render/blender/paths_sea.py ``current``).

The prep's set-up (tasks/0403_prep/proto/cable_current.py, results/cable_current.json): Ø 200 mm, 38 kg/m in water,
35 m of water, the hang-off 6 m over the water, 60 m layback in still water (the laid cable runs from S at x = −50
along +x to the touch-down, the vessel at +x). Its honest numbers – only the current's part across the cable drags:
0.6 m/s across the lay leans the span 1.7 m sideways and moves the touch-down −0.28 m; with the lay −1.18 m, against
+1.27 m; 1.0 m/s across 4.4 m sideways. A current of nothing is today's hang, bit for bit.
"""

import math
import time

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

from fresing_render.core import catenary as C

W = 38.0 * C.G                          # N/m in water
K = C.drag_k(0.2)                       # Ø 200 mm
TOP = np.array([[60.0, 0.0, 41.0]])     # 35 m of water + 6 m
S = np.array([-50.0, 0.0, 0.0])
AFT = np.array([-1.0, 0.0, 0.0])        # from the vessel towards the cable's end
L = 140.0


def prep(cur, honest=True, top=TOP, **kw):
    return C.hang_current(top, S, AFT, 0.0, L, W, K, cur, honest=honest, **kw)


def dense(res, k=0, n=20001):
    sub = {key: (v[k:k + 1] if isinstance(v, np.ndarray) and v.shape[:1] == res["kind"].shape else v)
           for key, v in res.items()}
    return C.points(sub, np.linspace(0.0, float(res["L"][k]), n)[None])[0]


def same(a: dict, b: dict):
    for key in a:
        if key in b:
            va, vb = np.asarray(a[key]), np.asarray(b[key])
            assert va.shape == vb.shape and np.array_equal(va, vb, equal_nan=True), key


# ---------------------------------------------------------------------------
# the closed form and the drag
# ---------------------------------------------------------------------------

def test_drag_of_a_cable():
    assert C.RHO_SEA == 1025.0 and C.CD_CABLE == 1.2
    assert C.drag_k(0.2) == pytest.approx(0.5 * 1025.0 * 1.2 * 0.2)


def test_lean_shape_without_drag_is_the_catenary():
    a = 23.0
    s = np.linspace(0.0, 60.0, 31)
    p = C.lean_shape([a, 0.0, 0.0], [0.0, 0.0, 1.0], s)
    assert p.shape == (31, 3)
    assert np.allclose(p[:, 0], a * np.arcsinh(s / a), atol=1e-9)
    assert np.allclose(p[:, 2], np.sqrt(a * a + s * s) - a, atol=1e-9)
    assert np.abs(p[:, 1]).max() < 1e-12
    # one point, and F cables at once, give the same
    assert np.allclose(C.lean_shape([a, 0.0, 0.0], [0.0, 0.0, 1.0], 10.0), p[5])
    many = C.lean_shape(np.array([[a, 0.0, 0.0], [a, 0.0, 0.0]]), [0.0, 0.0, 1.0], np.vstack([s, s]))
    assert many.shape == (2, 31, 3) and np.allclose(many[1], p)


def test_lean_shape_leans_with_the_load():
    """Drag along +y: the tension gains −y going up, so seen from the touch-down the cable heads to −y (the bottom is
    swept downstream); arc length = s."""
    q = 44.3 / W
    s = np.linspace(0.0, 47.0, 4001)
    p = C.lean_shape([6.13, 0.0, 0.0], [0.0, -q, 1.0], s)
    assert p[-1, 1] < -0.5
    assert np.linalg.norm(np.diff(p, axis=0), axis=1).sum() == pytest.approx(47.0, abs=1e-4)


# ---------------------------------------------------------------------------
# no current: today's hang, bit for bit
# ---------------------------------------------------------------------------

def _horn(F=1):
    """A horn: radius 3.5 about y through (0, 0, −3.5); the cable arrives on top (test_catenary.py's)."""
    c = np.tile([0.0, 0.0, -3.5], (F, 1))
    ax = np.tile([0.0, 1.0, 0.0], (F, 1))
    arrive = np.tile([0.0, 0.0, 0.0], (F, 1))
    return c, ax, 3.5, -1.0, arrive


ZB = -35.0


def _laying(F, heave=1.0, adv=30.0):
    """F moments of a vessel laying along +x (the cable aft, −x) and heaving: hang_off's arguments."""
    c, ax, r, side, arr = _horn(1)
    an = C.anchor(c, ax, r, side, arr, math.radians(90.0), AFT, ZB, layback=60.0, laid=60.0)
    a = np.linspace(0.0, adv, F) if F > 1 else np.zeros(1)
    t = np.arange(F) / 25.0
    shift = np.outer(a, -AFT) + heave * np.sin(2.0 * math.pi * t / 8.0)[:, None] * np.array([0.0, 0.0, 1.0])
    cF, axF, _r, _s, arrF = _horn(F)
    return (cF + shift, axF, r, side, arrF + shift, math.radians(90.0), an["start"][0], AFT, ZB,
            an["length0"][0] + a)


def test_no_current_is_hang_bit_for_bit():
    still = C.hang(TOP, S, AFT, 0.0, L)
    for cur in ((0.0, 0.0), (0.0, 0.0, 0.0), np.zeros((1, 2))):
        same(still, prep(cur))
    assert not prep((0.0, 0.0))["cur"].any()
    args = _laying(1)
    base = C.hang_off(*args)
    for kw in ({"current": None}, {"current": (0.0, 0.0), "drag_k": K, "weight": W},
               {"current": (0.0, 0.6), "drag_k": 0.0, "weight": W}, {"current": (0.0, 0.6), "drag_k": K, "weight": 0.0}):
        got = C.hang_off(*args, **kw)
        assert set(got) == set(base)
        same(base, got)


def test_no_current_along_an_animation_is_bit_for_bit():
    args = _laying(40)
    for tr in (0.0, 2.0):
        base = C.hang_off_steady(*args, turn_r=tr)
        for kw in ({"current": None}, {"current": (0.0, 0.0), "drag_k": K, "weight": W}):
            got = C.hang_off_steady(*args, turn_r=tr, **kw)
            assert set(got) == set(base)
            same(base, got)


# ---------------------------------------------------------------------------
# the prep's honest numbers
# ---------------------------------------------------------------------------

STILL_TDP = C.hang(TOP, S, AFT, 0.0, L)["tdp"][0]


@pytest.mark.parametrize("cur, side, moved, tol_side, tol_moved", [
    ((0.0, 0.6), 1.7, -0.28, 0.1, 0.1),        # across the lay (North Sea)
    ((0.6, 0.0), 0.0, -1.18, 0.01, 0.1),       # with the lay
    ((-0.6, 0.0), 0.0, 1.27, 0.01, 0.1),       # against it
    ((0.0, 1.0), 4.4, -1.80, 0.2, 0.1),        # 1.0 m/s across (Severe storm)
])
def test_the_prep_numbers(cur, side, moved, tol_side, tol_moved):
    res = prep(cur)
    assert res["cur"][0] and res["kind"][0] == C.NORMAL
    pts = dense(res)
    assert np.linalg.norm(pts[0] - TOP[0]) < 1e-3                   # the span lands on the leave point (1 mm)
    assert np.abs(pts[:, 1]).max() == pytest.approx(side, abs=tol_side)
    assert res["lean"][0] == pytest.approx(side, abs=tol_side)
    assert res["tdp"][0, 0] - STILL_TDP[0] == pytest.approx(moved, abs=tol_moved)
    # its length is the cable's
    assert np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() == pytest.approx(L, abs=2e-3)
    # the touch-down: still on the seabed, the span tangent to it there
    assert res["tdp"][0, 2] == pytest.approx(0.0, abs=1e-12)
    assert abs(res["cur_t"][0, 0, 2]) < 1e-12


def test_across_the_lay_the_span_leans_downstream():
    res = prep((0.0, 0.6))
    assert float(res["lean_side"][0, 1]) > 0.99                    # the current runs to +y: so does the span
    assert math.degrees(res["beta"][0]) == pytest.approx(15.8, abs=0.3)      # the prep's 15.8°
    assert res["tdp_still"][0] == pytest.approx(STILL_TDP)
    # the direction at the top leans downstream too, and the angle below horizontal is the direction's
    d = res["direction"][0]
    assert d[2] < 0.0 and res["angle"][0] == pytest.approx(math.asin(-d[2]))


def test_the_closed_form_across_is_near_the_honest():
    """DESIGN 2b: the closed form (the whole current taken as across) is within 0.1 m across the lay at ≤ 0.6 m/s –
    but overshoots with the lay (it is the start, not the answer)."""
    h, c = prep((0.0, 0.6)), prep((0.0, 0.6), honest=False)
    assert c["lean"][0] == pytest.approx(h["lean"][0], abs=0.1)
    hw, cw = prep((0.6, 0.0)), prep((0.6, 0.0), honest=False)
    assert cw["tdp"][0, 0] < hw["tdp"][0, 0] - 0.2


def test_rk4_in_20_steps_is_400():
    for cur in ((0.0, 0.6), (0.6, 0.0), (0.0, 1.0)):
        res = prep(cur)
        A0 = res["cur_v"][0, 0] * res["hdir"][0:1]
        U = np.array([[cur[0], cur[1], 0.0]])
        ds = np.array([res["suspended"][0]])
        top20 = C._shoot(A0, U, K / W, ds / 20, 20)[0]
        top400 = C._shoot(A0, U, K / W, ds / 400, 400)[0]
        assert np.linalg.norm(top20 - top400) < 1e-3, cur


def test_plain_numbers_and_arrays_give_the_same_span():
    rng = np.random.default_rng(3)
    A0 = np.column_stack([rng.uniform(4.0, 9.0, 12), rng.uniform(-2.0, 2.0, 12), np.zeros(12)])
    U = np.column_stack([rng.uniform(-1.0, 1.0, 12), rng.uniform(-1.0, 1.0, 12), np.zeros(12)])
    ds = rng.uniform(1.0, 3.0, 12)
    big = C._shoot(A0, U, K / W, ds)                   # (12 rows: arrays)
    few = C._shoot_few(A0, U, K / W, ds)               # (plain numbers)
    for x, y in zip(big, few):
        assert np.abs(x - y).max() < 1e-9


def test_many_moments_at_once_give_each_moments_answer():
    rng = np.random.default_rng(7)
    F = 24
    tops = np.column_stack([rng.uniform(52.0, 66.0, F), rng.uniform(-3.0, 3.0, F), rng.uniform(39.0, 43.0, F)])
    cur = np.column_stack([rng.uniform(-0.8, 0.8, F), rng.uniform(-0.8, 0.8, F)])
    lengths = rng.uniform(136.0, 142.0, F)
    all_ = C.hang_current(tops, S, AFT, 0.0, lengths, W, K, cur)
    assert all_["cur"].all()
    for f in range(F):
        one = C.hang_current(tops[f:f + 1], S, AFT, 0.0, lengths[f], W, K, cur[f])
        assert np.linalg.norm(one["tdp"][0] - all_["tdp"][f]) < 1e-4, f
        assert abs(one["lean"][0] - all_["lean"][f]) < 1e-4, f
    # and each lands on its hang-off
    for f in (0, F // 2, F - 1):
        assert np.linalg.norm(dense(all_, f, 201)[0] - tops[f]) < 1e-3


def test_points_go_through_the_rk4_nodes():
    res = prep((0.0, 0.6))
    s = res["suspended"][0]
    n = C.CUR_STEPS
    lam = s - s * np.arange(n + 1) / n                   # the nodes, from T: arc length s − σ
    got = C.points(res, lam[None])[0]
    want = res["tdp"][0] + res["cur_P"][0]
    assert np.abs(got - want).max() < 1e-9
    # the laid part after the touch-down: straight along the lay line to S (no arc without ``turn_r``)
    laid = C.points(res, np.array([[s + 1.0, L]]))[0]
    assert np.allclose(laid[:, 1:], 0.0, atol=1e-9) and laid[1] == pytest.approx(S)


def test_with_the_arc_onto_the_lay_line_no_kink_on_the_seabed():
    """``turn_r``: the cable on the seabed turns on that radius to the tension's direction at the touch-down."""
    res = prep((0.0, 0.6), turn_r=10.0)
    assert res["cur"][0] and res["turn_phi"][0] == pytest.approx(abs(res["beta"][0]))
    pts = dense(res)
    assert np.linalg.norm(pts[0] - TOP[0]) < 1e-3
    assert np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() == pytest.approx(L, abs=2e-3)
    seg = np.diff(pts, axis=0)
    seg = seg / np.linalg.norm(seg, axis=1, keepdims=True)
    turn = np.degrees(np.arccos(np.clip((seg[1:] * seg[:-1]).sum(1), -1.0, 1.0)))
    assert turn.max() < 0.2                                         # (20,000 points: no corner anywhere)


def test_a_warm_start_gives_the_same_answer():
    cold = prep((0.0, 0.6))
    top2 = TOP + np.array([[0.02, 0.01, -0.03]])
    warm = prep((0.0, 0.6), top=top2, guess={"v": cold["cur_v"], "J": cold["cur_J"]})
    again = prep((0.0, 0.6), top=top2)
    assert warm["cur"][0]
    assert np.linalg.norm(warm["tdp"][0] - again["tdp"][0]) < 1e-5
    assert np.linalg.norm(dense(warm, 0, 201)[0] - top2[0]) < 1e-3


def test_piled_lifted_and_stretched_keep_the_still_shape():
    for length in (200.0, 112.0, 60.0):                  # piled up, lifted off its end, too short
        still = C.hang(TOP, S, AFT, 0.0, length)
        got = C.hang_current(TOP, S, AFT, 0.0, length, W, K, (0.0, 0.6))
        assert still["kind"][0] != C.NORMAL
        assert not got["cur"][0] and got["kind"][0] == still["kind"][0]
        assert np.array_equal(got["tdp"], still["tdp"])


# ---------------------------------------------------------------------------
# off its wheel, along an animation
# ---------------------------------------------------------------------------

def test_hang_off_in_a_current_leaves_the_horn_without_a_kink():
    args = _laying(1)
    res = C.hang_off(*args, current=(0.0, 0.6), drag_k=K, weight=W)
    assert res["cur"][0]
    # the catenary starts where the free bend ends: its direction there is the bend's end direction
    t, th, m = res["bend_t"][0], res["bend"][0], res["bend_m"][0]
    end_dir = math.cos(th) * t + math.sin(th) * m
    assert th > math.radians(1.0)                       # (it bends out of the horn's plane: the fleet angle)
    assert float(np.dot(end_dir, res["direction"][0])) == pytest.approx(1.0, abs=1e-6)
    p = C.points(res, np.zeros((1, 1)))[0, 0]
    assert np.linalg.norm(p - res["T"][0]) < 1e-3
    assert float(res["lean_side"][0, 1]) > 0.9


def test_along_an_animation_each_moment_is_its_own_answer():
    F = 60
    args = _laying(F)
    st = C.hang_off_steady(*args, current=(0.0, 0.6), drag_k=K, weight=W)
    assert st["cur"].all()
    for f in (0, 17, F - 1):
        one = C.hang_off(*(x[f:f + 1] if isinstance(x, np.ndarray) and x.ndim and len(x) == F else x for x in args),
                         current=(0.0, 0.6), drag_k=K, weight=W)
        assert np.linalg.norm(one["tdp"][0] - st["tdp"][f]) < 1e-3, f
        assert np.linalg.norm(one["T"][0] - st["T"][f]) < 1e-3, f
    # smooth: the touch-down moves with the payout and the heave, never jumps
    step = np.linalg.norm(np.diff(st["tdp"], axis=0), axis=1)
    assert step.max() < 3.0 * np.median(step) + 1e-3


def test_a_current_too_strong_to_hang_in_is_drawn_at_a_share_of_it():
    """2 m/s against the lay lifts the whole slack cable off the bed: it hangs in the largest share it can (never the
    still shape), still on the top, and the share changes smoothly from moment to moment."""
    F = 30
    top = np.tile(TOP, (F, 1))
    top[:, 0] += np.linspace(0.0, 6.0, F)
    r = C.hang_current(top, S, AFT, 0.0, L, W, K, (-2.0, 0.0))
    assert r["cur"].all()
    assert (r["cur_scale"] > 0.3).all() and (r["cur_scale"] < 1.0).all()
    assert np.linalg.norm(r["T"] - top, axis=1).max() < 1e-3
    assert np.abs(np.diff(r["tdp"][:, 0])).max() < 0.3
    assert np.abs(np.diff(r["cur_scale"])).max() < 0.05


def test_timing_build_and_live(capsys):
    """Printed measure (and a loose bound: GitHub's runners are slower): a Build of 1,500 moments in a current, and
    one moment (live posing). Aim (task 0403): ≤ 1 s extra for 1,500 frames, ≤ 30 ms a moment."""
    F = 1500
    args = _laying(F)
    # task 0745b: processor time, on the yardstick (the long ones once, the moments the best of 3 rounds of 5)
    t0 = steady.start()
    C.hang_off_steady(*args)
    still = steady.since(t0)
    t0 = steady.start()
    res = C.hang_off_steady(*args, current=(0.0, 0.6), drag_k=K, weight=W)
    cur = steady.since(t0)
    assert res["cur"].all()
    one = _laying(1)
    C.hang_off(*one, current=(0.0, 0.6), drag_k=K, weight=W)        # (warm the caches)

    def five(**kw):
        for _ in range(5):
            C.hang_off(*one, **kw)
    took, y = steady.best(lambda: five(current=(0.0, 0.6), drag_k=K, weight=W))
    live = steady.scaled(took, y) / 5
    took, y = steady.best(five)
    live0 = steady.scaled(took, y) / 5
    with capsys.disabled():
        print(f"\n[0403 cable current] 1,500 moments: still {still:.2f} s, in a 0.6 m/s current {cur:.2f} s "
              f"(+{cur - still:.2f} s); one moment: still {1000 * live0:.1f} ms, in the current {1000 * live:.1f} ms")
    assert cur - still < 4.0 and live < 0.15


# ---------------------------------------------------------------------------
# in Blender: where the current comes from
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def bl():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def test_the_scene_current_is_the_ocean_types(bl):
    from fresing_render.blender import paths_sea, sea_settings
    from fresing_render.core import sea as sea_core
    from fresing_render.core import sea_types as T
    sc = bl.context.scene
    assert sc.fresing.sea.type == T.CUSTOM and paths_sea.current(sc) is None        # Custom: still water
    sea_settings.apply_type(sc, "NORTH_SEA")
    got = paths_sea.current(sc)
    want = sea_core.current_vector(T.spec_of(T.type_values("NORTH_SEA")))
    assert got is not None and got == pytest.approx(want, abs=1e-6)      # (float32 settings) bow at −x: the types' frame
    assert math.hypot(*got) == pytest.approx(0.6, abs=0.05)
    sc.fresing.weather.bow = "POS_X"                                                # bow at +x: the sea turned round
    assert paths_sea.current(sc) == pytest.approx((-want[0], -want[1]), abs=1e-6)
    sc.fresing.weather.bow = "AUTO"
    sea_settings.apply_type(sc, T.CUSTOM)
    assert paths_sea.current(sc) is None


def test_the_sea_cable_hangs_in_a_north_sea_current(bl, tmp_path):
    """The public sea test model (test_sea.step, ``paths_sea.set_up_test_model``) on North Sea: Build hangs every frame
    in the type's 0.6 m/s current – the same length of cable, no warning, the words of the cable row; Custom again:
    still water, as before."""
    import os

    from fresing_render.blender import animation, paths, paths_sea, sea_settings
    from fresing_render.core import sea_types as T
    bpy = bl
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    model = os.path.join(os.path.dirname(__file__), "data", "test_sea.step")
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    paths_sea.set_up_test_model(sc)
    a = sc.fresing.animations[paths_sea.TEST_ANIMATION]

    def built():
        r = animation.bake(sc, a)
        assert not r["warnings"], r["warnings"]
        it = paths.find(sc, paths_sea.TEST_CABLE)
        sc.frame_set(sc.frame_start)
        line = paths.shape_now(sc, it)
        got = paths_sea._STATE["sea"][paths._k(sc, it)]
        return it, line, got

    it0, line0, got0 = built()
    assert not got0["cur"].any() and paths_sea.numbers(sc, it0)["current"] == ""
    sea_settings.apply_type(sc, "NORTH_SEA")
    it, line, got = built()
    assert got["cur"].all() and it.problem == ""
    n = paths_sea.numbers(sc, it)
    assert n["current"].startswith("Current 1.2 kn")             # (task 0536f: a sea speed, in knots)
    length = lambda p: float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())     # noqa: E731
    assert length(line) == pytest.approx(length(line0), abs=0.01)                    # the cable keeps its length
    assert (got["lean"] > 0.05).all() and np.degrees(got["fleet"]).max() < 10.0
    # the chute warning: above 10° out of the hang-off wheel's plane (here made up: the test model's is ~2°)
    ok = np.ones(len(got["kind"]), dtype=bool)
    assert not [w for _k, w in paths_sea._notes(it, got, ok) if "side of" in w]
    fleet = got["fleet"].copy()
    fleet[7:] = math.radians(14.2)
    notes = [(k, w) for k, w in paths_sea._notes(it, dict(got, fleet=fleet), ok) if "side of" in w]
    assert notes == [(7, "is pulled off the side of 'HORN' by the current: 14°")]
    sea_settings.apply_type(sc, T.CUSTOM)
    it, line, got = built()
    assert not got["cur"].any() and np.abs(line - line0).max() < 1e-9


def test_the_words_of_the_cable_row(bl, monkeypatch):
    from fresing_render.blender import paths_sea

    class Item:
        sea_dir = (-1.0, 0.0, 0.0)                      # laid aft along −x: the vessel lays towards +x

    got = {"cur": np.array([True]), "lean": np.array([1.67]), "lean_side": np.array([[0.0, 1.0, 0.0]]),
           "td_moved": np.array([-1.18])}
    for cur, want in (((0.0, 0.6), "Current 1.2 kn across the lay: the span leans 1.7 m to port"),
                      ((0.0, -0.6), "Current 1.2 kn across the lay: the span leans 1.7 m to port"),
                      ((0.6, 0.0), "Current 1.2 kn with the lay: the touch-down lies 1.2 m further from the vessel"),
                      ((-0.6, 0.0), "Current 1.2 kn against the lay: the touch-down lies 1.2 m further from the "
                                    "vessel")):
        monkeypatch.setattr(paths_sea, "current", lambda scene, c=cur: c)
        assert paths_sea.current_words(None, Item(), got, 0) == want
    monkeypatch.setattr(paths_sea, "current", lambda scene: (0.0, 0.6))
    right = dict(got, lean_side=np.array([[0.0, -1.0, 0.0]]))
    assert paths_sea.current_words(None, Item(), right, 0).endswith("to starboard")
    assert paths_sea.current_words(None, Item(), dict(got, lean=np.array([0.01])), 0).endswith("hardly leans")
    assert paths_sea.current_words(None, Item()) == "Current 1.2 kn across the lay"
    assert paths_sea.current_words(None, Item(), dict(got, share=np.array([0.5])), 0) == (
        "Current 1.2 kn across the lay: too strong for this cable to touch down – drawn in 50 % of it")
    monkeypatch.setattr(paths_sea, "current", lambda scene: None)
    assert paths_sea.current_words(None, Item(), got, 0) == ""
