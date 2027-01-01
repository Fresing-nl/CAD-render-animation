"""The propellers' streams (task 0838c, ``core/wash.py``): separate behind the stern, sideways where a thruster really
blows, bent over and carried off by the current, no jump from one manoeuvre to another; and the shader's nodes = the
core's formula. The app's side (panel, film, clear): ``test_wash_app.py``."""

import math

import numpy as np
import pytest
from num_nodes import Num

from fresing_render.core import vessel_work as V
from fresing_render.core import wash as W

SHIP = [V.Thruster("AZIMUTH", -54, 6, 3.2, 3.5), V.Thruster("AZIMUTH", -54, -6, 3.2, 3.5),
        V.Thruster("TUNNEL", 48, 0, 2.4, 3.5)]
BEAM = 27.0


def _all(cmd, **at):
    m = W.steady(cmd, **at)
    return [W.points(m, s, [1.0])[0] for s in W.streams(SHIP, BEAM)]


def _cmd(ahead=0.0, loads=(0, 0, 0), jets=(V.AFT, V.AFT, V.PORT)):
    return V.Command(ahead, list(loads), list(jets))


def test_ahead_one_stream_per_propeller_that_run_together_behind_the_stern():
    pts = _all(_cmd(10.0, (1, 1, 0)))
    across = np.linspace(-30, 30, 241)
    near = W.water(np.full(241, -72.0), across, pts)["white"]           # 12 m behind the transom at -60
    mid = near[120]
    assert near[across == 6.0][0] > 0.6 and near[across == -6.0][0] > 0.6 and mid < 0.15        # two, and water between
    far = W.water(np.full(241, -230.0), across, pts)["milky"]
    assert far[120] > 0.5 * far.max() > 0.1                                                       # one trail
    assert np.all(W.water(np.linspace(-30, 60, 50), 0.0, pts)["white"] < 0.05)                    # none under the bow


@pytest.mark.parametrize("load", [0.3, 0.6, 1.0])
def test_more_load_is_whiter_and_longer(load):
    x = np.linspace(-60, -400, 300)
    less = W.water(x, 6.0, _all(_cmd(8.0, (load - 0.2,) * 2 + (0,))))["white"]
    more = W.water(x, 6.0, _all(_cmd(8.0, (load,) * 2 + (0,))))["white"]
    assert more.sum() > 1.05 * less.sum() and np.all(more >= less - 0.03)


def test_each_thruster_blows_where_it_points_with_its_own_load():
    pts = _all(_cmd(0.0, (0.8, 0.2, 0.6), (math.radians(120), math.radians(200), V.PORT)))
    a, b, c = pts
    assert math.degrees(math.atan2(a[2, 1] - a[0, 1], a[2, 0] - a[0, 0])) == pytest.approx(120, abs=0.1)
    assert math.degrees(math.atan2(b[2, 1] - b[0, 1], b[2, 0] - b[0, 0])) == pytest.approx(-160, abs=0.1)
    assert c[2, 0] == pytest.approx(48.0) and c[2, 1] > 8.0
    assert a[:, 3].max() > 1.5 * b[:, 3].max()
    assert np.hypot(*(a[2, :2] - a[0, :2])) > 1.4 * np.hypot(*(b[2, :2] - b[0, :2]))


def test_the_current_bends_it_over_and_carries_it_away():
    still = _all(_cmd(0.0, (0, 0, 0.6)))[2]
    drift = _all(_cmd(0.0, (0, 0, 0.6)), current=(-0.5, 0.0))[2]
    ages = np.asarray(W.AGES)
    assert np.allclose(drift[:, 0] - still[:, 0], -0.5 * ages, atol=1e-6)      # the old water with the current
    assert np.allclose(drift[:, 1], still[:, 1], atol=1e-6)
    assert np.all(np.diff(still[:, 2]) > 0) and still[-1, 3] == 0.0 and still[3, 3] < 0.6 * still[1:3, 3].max()


def test_her_heading_turns_all_of_it():
    cmd = _cmd(4.0, (0.8, 0.5, 0.6))
    for a, b in zip(_all(cmd, current=(0.3, 0.0)), _all(cmd, mid=(5.0, -3.0), heading=math.pi, current=(-0.3, 0.0))):
        assert np.allclose(b[:, 0], 5.0 - a[:, 0], atol=1e-6) and np.allclose(b[:, 1], -3.0 - a[:, 1], atol=1e-6)
        assert np.allclose(a[:, 2:], b[:, 2:])


def test_at_rest_there_is_nothing():
    assert W.water(*np.meshgrid(np.linspace(-200, 200, 80), np.linspace(-90, 90, 50)), _all(_cmd()))["white"].max() == 0


def _manoeuvres():
    """10 kn ahead → slow down → hold the place → turn on the spot → push to starboard, then to port → stop."""
    stops = [(0, _cmd(10.0, (0.8, 0.8, 0))), (20, _cmd(0.0, (0.3, 0.3, 0.3), (2.4, -2.4, V.PORT))),
             (45, _cmd(0.0, (0.3, 0.3, 0.3), (2.4, -2.4, V.PORT))), (55, _cmd(0.0, (0.7, 0.7, 0.7), (V.PORT, V.PORT, V.STBD))),
             (80, _cmd(0.0, (0.7, 0.7, 0.7), (V.STBD, V.STBD, V.STBD))), (100, _cmd(0.0, (0.7, 0.7, 0.7), (V.PORT,) * 3)),
             (110, _cmd())]
    t = np.arange(1, 130 * 25) / 25.0
    out = []
    for s in t:
        k = max(i for i, (at, _c) in enumerate(stops) if at <= s)
        k = min(k, len(stops) - 2)
        f = min(max((s - stops[k][0]) / (stops[k + 1][0] - stops[k][0]), 0.0), 1.0)
        out.append(V.mix(stops[k][1], stops[k + 1][1], f, [s.kind for s in SHIP]))
    return t, out


def test_no_jump_from_one_manoeuvre_to_the_next():
    """Between two frames no place of the water changes by more than a moving edge does."""
    t, cmds = _manoeuvres()
    m = W.moves(t, cmds, current=(0.0, 0.5))
    x, y = np.meshgrid(np.arange(-260, 90, 5.0), np.arange(-70, 90, 5.0))
    x, y = x[..., None], y[..., None]
    for s in W.streams(SHIP, BEAM, [2]):
        p = W.points(m, s, t)
        assert np.isfinite(p).all() and np.all(p[..., 2] > 0.5) and p[..., 3].min() >= 0.0 and p[..., 3].max() <= 1.0
        cols = [p[:, k].T for k in range(W.POINTS)]
        seen = W.chain(x[::2, ::2], y[::2, ::2], cols)[0]
        jump = np.abs(np.diff(seen, axis=-1)).max(axis=(0, 1))
        assert jump.max() < 0.12, (s, float(t[np.argmax(jump)]))
        assert np.quantile(jump, 0.99) < 0.09


def test_a_thruster_that_stops_leaves_its_water_to_fade():
    t = np.arange(0, 80, 0.04)
    m = W.moves(t, [_cmd(0.0, (0, 0, 0.8 if s < 30 else 0.0)) for s in t], current=(-0.4, 0.0))
    s = W.streams(SHIP, BEAM)[2]
    before, after, long = W.points(m, s, [29.0, 38.0, 79.0])
    assert before[1, 3] > 0.5 and after[1, 3] == 0.0 and after[3, 3] > 0.5 * before[3, 3]
    assert after[0, 1] > 8.0                                              # … it lies where it was blown to, not at the hull
    assert long[:, 3].max() < 0.06


def test_the_film_at_a_steady_setting_is_the_panels():
    t = np.arange(1, 500) / 25.0
    cmd = _cmd(6.0, (0.7, 0.4, 0.2), (3.0, 2.0, V.PORT))
    m = W.moves(t, [cmd] * len(t), current=(0.2, 0.4))
    for s, now in zip(W.streams(SHIP, BEAM), _all(cmd, current=(0.2, 0.4))):
        assert np.allclose(W.points(m, s, t), now, atol=1e-6)


def test_a_vessel_that_sails_leaves_it_behind_as_one_that_stands_in_running_water():
    t = np.arange(0, 60, 0.04)
    cmd = _cmd(0.0, (0.8, 0.8, 0.3))
    v = 8.0 * V.KNOT
    sails = W.moves(t, [cmd] * len(t), pose=(v * t, 0 * t, 0 * t))
    stands = W.moves(t, [_cmd(8.0, (0.8, 0.8, 0.3))] * len(t))
    for s in W.streams(SHIP, BEAM):
        a, b = W.points(sails, s, [40.0])[0], W.points(stands, s, [40.0])[0]
        assert np.allclose(a[:, 0] - v * 40.0, b[:, 0], atol=1e-6) and np.allclose(a[:, 1:], b[:, 1:], atol=1e-6)


# ---- the nodes

def test_the_nodes_draw_the_cores_streams():
    pytest.importorskip("bpy")
    from fresing_render.blender import vessel_work as vw
    rng = np.random.default_rng(1)
    x, y, wob = rng.uniform(-260, 60, 4000), rng.uniform(-60, 60, 4000), rng.uniform(-1, 1, 4000)
    x[:400], y[:400] = rng.uniform(-90, -50, 400), rng.uniform(-14, 14, 400)
    pts = _all(_cmd(3.0, (0.8, 0.5, 0.6), (2.6, 3.3, V.PORT)), current=(0.2, 0.5))
    b = Num({vw.stream_name(n, k): p[k] for n, p in enumerate(pts) for k in range(W.POINTS)})
    best = 0.0
    for n, p in enumerate(pts):
        s, age = vw.chain_nodes(b, x, y, vw.stream_points(b, n), wob * W.WOBBLE)
        want, old = W.chain(x, y, p, wob)
        assert np.allclose(s, want, atol=1e-9) and np.allclose(age[want > 1e-6], old[want > 1e-6], atol=1e-6)
        best = np.maximum(best, want)
    assert (best > 0.3).sum() > 100
    lay = {"thrusters": [[t.kind, t.u, t.v, t.dia, t.depth] for t in SHIP], "hb": BEAM / 2}
    white, _boil, _much, milky = vw.water_nodes(b, x, y, np.asarray(7.0), lay)
    calm = W.water(x, y, pts)["strength"]                                  # (the stand-in's noise: its middle, no wobble)
    assert np.all((white >= 0) & (white <= 1)) and np.all(white[calm > 0.5] > 0.2) and np.all(milky[calm == 0] == 0)
    assert vw.water_nodes(b, x, y, 0.0, {"thrusters": []}) == (None,) * 4


def test_water_thrown_out_while_she_planed_is_not_drawn_as_a_stream():
    """Task 0838d: a fast boat's own band behind her shows it; what she threw out slowly stays."""
    t = np.arange(0.0, 60.0, 0.5)
    shaft = V.Thruster("SHAFT", -4.0, 0.0, 0.6, 0.6)
    (st,) = W.streams([shaft], 2.5)
    c = V.Command(10.0, [1.0], [math.pi])
    m = W.moves(t, [c] * len(t))
    whole = W.points(m, st, [40.0])[0]
    m.seen = np.where(t < 30.0, 1.0, 0.0)
    part = W.points(m, st, [40.0])[0]
    assert np.array_equal(whole[:, :3], part[:, :3])                       # (the same places)
    young = np.array(W.AGES) < 9.5
    assert (part[young, 3] == 0.0).all() and whole[1, 3] > 0.3
    assert np.array_equal(part[~young, 3], whole[~young, 3])
