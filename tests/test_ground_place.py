"""Standing on the ground (task 0797): core/ground_place.py – feet, wheels, tracks and plates on a plane, a slope, a
step and an edge; the largest gap and the deepest sink in mm, measured here on their own (every corner and a fine grid of
the thing against the ground's own formula), never with the module's own numbers."""

import itertools
import math

import numpy as np
import pytest

from fresing_render.core import ground_place as G


def box(x0, y0, z0, x1, y1, z1):
    c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], dtype=float)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[c[a], c[b], c[d]] for f in q for a, b, d in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])


def wheel(x, y, r, w, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) - np.pi / 2
    p = np.column_stack([x + r * np.cos(a), np.zeros(n), r + r * np.sin(a)])
    out = []
    for i in range(n):
        j = (i + 1) % n
        A, B = p[i] + [0, y - w / 2, 0], p[j] + [0, y - w / 2, 0]
        C, D = p[j] + [0, y + w / 2, 0], p[i] + [0, y + w / 2, 0]
        out += [[A, B, C], [A, C, D]]
    return np.array(out)


THINGS = {
    "plate": lambda: box(-1.0, -0.6, 0, 1.0, 0.6, 0.05),
    "three feet": lambda: np.concatenate([box(-0.8, -0.5, 0, -0.7, -0.4, 0.4), box(0.7, -0.5, 0, 0.8, -0.4, 0.4),
                                          box(-0.05, 0.4, 0, 0.05, 0.5, 0.4), box(-0.9, -0.6, 0.4, 0.9, 0.6, 1.4)]),
    "four wheels": lambda: np.concatenate([wheel(x, y, 0.4, 0.3) for x in (-1.5, 1.5) for y in (-0.9, 0.9)]
                                          + [box(-2.2, -0.8, 0.5, 2.2, 0.8, 1.8)]),
    "tracks": lambda: np.concatenate([box(-1.6, -1.2, 0, 1.6, -0.8, 0.7), box(-1.6, 0.8, 0, 1.6, 1.2, 0.7),
                                      box(-1.8, -1.1, 0.6, 1.8, 1.1, 2.0)]),
}
GROUNDS = {
    "plane": lambda p: np.zeros(len(p)),
    "slope": lambda p: 0.2 * p[:, 0],
    "slope across": lambda p: 0.2 * (0.6 * p[:, 0] + 0.8 * p[:, 1]),
    "step": lambda p: np.where(p[:, 0] > 0.55, 0.12, 0.0),
    "edge": lambda p: np.where(p[:, 0] > 0.9, -3.0, 0.0),
    "waves": lambda p: 0.08 * np.sin(1.7 * p[:, 0]) * np.cos(1.3 * p[:, 1] + 0.4),
}


def dense(tris):
    """Every triangle of a thing as a cloud of its own points."""
    out = []
    for t in tris:                                             # about every 2 cm
        L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1]))
        a = np.linspace(0, 1, max(3, int(L / 0.02)))
        u, v = (m.ravel() for m in np.meshgrid(a, a))
        k = u + v <= 1 + 1e-9
        u, v = u[k][:, None], v[k][:, None]
        out.append(t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0]))
    return np.concatenate(out)


def measured(tris, st, ground, offset=0.0):
    p = dense(tris) @ st.matrix[:3, :3].T + st.matrix[:3, 3]
    clear = p[:, 2] - ground(p[:, :2])
    return max(0.0, float(-clear.min())) * 1000, float(clear.min()) * 1000


@pytest.mark.parametrize("thing", THINGS)
@pytest.mark.parametrize("where", GROUNDS)
@pytest.mark.parametrize("mode", [G.UPRIGHT, G.FOLLOW])
def test_nothing_sinks_in_and_nothing_floats(thing, where, mode):
    tris, ground = THINGS[thing](), GROUNDS[where]
    u = G.underside(tris)
    for turn in (0.0, 37.0):
        st = G.settle(u, 0.1, 0.05, turn, ground, mode, fine=True)
        sink, lowest = measured(tris, st, ground)
        assert sink < 2.0, f"{thing} on {where}, {mode}, {turn}: sinks {sink:.2f} mm"
        assert lowest < 0.5, f"{thing} on {where}, {mode}, {turn}: floats {lowest:.2f} mm"
        if mode == G.UPRIGHT:
            assert st.leans == 0.0
        elif where not in ("edge",) and not st.note:
            p = dense(tris) @ st.matrix[:3, :3].T + st.matrix[:3, 3]
            near = p[p[:, 2] - ground(p[:, :2]) < 4e-3]
            h = G.hull(near[:, :2])
            assert len(h) >= 3, f"{thing} on {where}: touches at {len(h)} places only"


def test_a_slope_of_20_percent():
    tris = THINGS["four wheels"]()
    u = G.underside(tris)
    st = G.settle(u, 0, 0, 0, GROUNDS["slope"], G.FOLLOW, fine=True)
    assert st.leans == pytest.approx(math.degrees(math.atan(0.2)), abs=0.02)
    assert st.gap < 2e-3 and st.sink < 1e-4
    up = G.settle(u, 0, 0, 0, GROUNDS["slope"], G.UPRIGHT, fine=True)
    # upright the wheels of the lower axle hang 3 m x 20 % above the ground (the wheels' lowest lines)
    assert up.gap == pytest.approx(0.6, abs=0.02) and up.leans == 0.0


def test_the_outline_of_many_points():
    """The quick way for a million corners gives the outline of all of them."""
    rng = np.random.default_rng(3)
    for k in range(24):
        n = 30_000
        p = (rng.normal(size=(n, 2)) * (1, 0.2), rng.random((n, 2)) * (30, 0.5), rng.random((n, 2)) * (1e-3, 4),
             np.round(rng.random((n, 2)), 1))[k % 4]
        h = G.hull(p)
        e = np.roll(h, -1, axis=0) - h
        m = np.stack([-e[:, 1], e[:, 0]]) / np.linalg.norm(e, axis=1)
        assert ((p @ m) - (h * m.T).sum(axis=1)).min() > -1e-8 and len(h) >= 4
        assert all((np.abs(p - q).max(axis=1) < 1e-8).any() for q in h)


def test_the_heading_stays_when_it_leans():
    u = G.underside(THINGS["tracks"]())
    for turn in (0, 25, 140, -70):
        st = G.settle(u, 3, -2, turn, GROUNDS["slope across"], G.FOLLOW, fine=True)
        f = st.matrix[:3, :3] @ np.array([1.0, 0, 0])
        assert math.degrees(math.atan2(f[1], f[0])) == pytest.approx((turn + 180) % 360 - 180, abs=1e-6)
        assert np.linalg.det(st.matrix[:3, :3]) == pytest.approx(1.0)


def test_the_middle_of_the_feet_stays_where_it_was_put():
    u = G.underside(THINGS["three feet"]())
    st = G.settle(u, 12.5, -3.25, 60, GROUNDS["waves"], G.FOLLOW, fine=True)
    p = st.matrix @ np.array([*u.centre, u.lo[2], 1.0])
    assert p[:2] == pytest.approx([12.5, -3.25], abs=1e-9)


def test_flat_ground_is_exactly_level_and_the_offset_lifts():
    for make in THINGS.values():
        u = G.underside(make())
        st = G.settle(u, 0, 0, 0, lambda p: np.full(len(p), 1.25), G.FOLLOW, fine=True, offset=0.2)
        assert st.leans == 0.0
        assert st.matrix[2, 3] == pytest.approx(1.45, abs=1e-6)


def test_one_line_or_too_steep_stays_upright_and_says_so():
    bike = np.concatenate([wheel(-0.5, 0, 0.35, 0.01), wheel(0.5, 0, 0.35, 0.01)])
    st = G.settle(G.underside(bike), 0, 0, 0, GROUNDS["slope across"], G.FOLLOW, fine=True)
    assert st.leans == 0.0 and st.note == "line" and "one line" in G.said(st, str)
    u = G.underside(THINGS["plate"]())
    st = G.settle(u, 0, 0, 0, lambda p: 2.0 * p[:, 0], G.FOLLOW, fine=True)
    assert st.leans == 0.0 and st.note == "steep"
    st = G.settle(u, 0, 0, 0, lambda p: 0.4 * p[:, 0], G.FOLLOW, fine=True)
    assert "steep: more than 15°" in G.said(st, str)


def test_a_bolt_head_between_the_points_does_not_sink_in():
    """A small pin under a big plate, between two points of the fine grid: found from the ground's own corners."""
    pin = np.array([0.1234, 0.0567])

    def ground(p):
        return np.where(np.abs(p - pin).max(axis=1) <= 0.004, 0.03, 0.0)
    corners = np.array([[pin[0] + a, pin[1] + b, 0.03] for a in (-0.004, 0.004) for b in (-0.004, 0.004)])
    u = G.underside(box(-3, -2, 0, 3, 2, 0.1))
    st = G.settle(u, 0, 0, 0, ground, G.UPRIGHT, fine=True, bumps=corners)
    assert st.matrix[2, 3] == pytest.approx(0.03, abs=1e-6)


def test_facet_is_the_lowest_plane_over_the_points():
    rng = np.random.default_rng(3)
    for _ in range(60):
        n = int(rng.integers(3, 12))
        x, y = rng.uniform(-3, 3, n), rng.uniform(-3, 3, n)
        h = rng.normal(0, 0.3, n)
        a, b, c, tri = G.facet(x, y, h, float(x.mean()), float(y.mean()))
        assert tri is not None
        assert (a + b * (x - x.mean()) + c * (y - y.mean()) - h).min() > -1e-7
        # no plane over all points is lower at the middle: it is held up by three points round the middle
        best = math.inf
        for t in itertools.combinations(range(n), 3):
            M = np.array([[1.0, x[i] - x.mean(), y[i] - y.mean()] for i in t])
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            q = np.linalg.solve(M, h[list(t)])
            if (q[0] + q[1] * (x - x.mean()) + q[2] * (y - y.mean()) - h).min() > -1e-9:
                best = min(best, q[0])
        assert a == pytest.approx(best, abs=1e-6)


@pytest.mark.parametrize("name,rolls", [
    ("WHEEL_1", True), ("Wheel assy v3", True), ("TYRE 385-65", True), ("Track shoe", True), ("RUPSBAND LINKS", True),
    ("Rupsband", True), ("Wiel", True), ("Laufrad", True), ("RAUPENKETTE", True), ("CASTER 100", True), ("wheel3", True),
    ("HANDWHEEL", False), ("Hand wheel", False), ("GEAR WHEEL", False), ("CABLE TRACK", False), ("TANDWIEL", False),
    ("BRACKET", False), ("GRADER", False), ("STEERING WHEEL", False), ("BASE FRAME", False), ("Radius plate", False)])
def test_names_that_roll(name, rolls):
    assert G.rolls_by_name(name) is rolls


def test_stance():
    four = [G.Foot("PART", at=(x, y), axis_height=0.4, radius=0.4) for x in (0, 3) for y in (0, 2)]
    assert G.stance(four) == (G.FOLLOW, "it stands on 4 wheels")
    assert G.stance(four[:2])[0] == G.UPRIGHT
    assert G.stance([G.Foot("BASE PLATE")])[0] == G.UPRIGHT
    assert G.stance([])[0] == G.UPRIGHT
    assert G.stance([G.Foot("LINK", track=True)] * 5) == (G.FOLLOW, "it stands on its tracks")
    assert G.stance([G.Foot("CRAWLER LEFT", at=(0, 1)), G.Foot("CRAWLER RIGHT", at=(0, -1))])[0] == G.FOLLOW
    assert G.stance(four + [G.Foot("OUTRIGGER PAD", at=(1, 1))] * 4)[0] == G.UPRIGHT      # stands on its pads
    lying = [G.Foot("PIPE", at=(x, 0), axis_height=0.4, radius=0.1) for x in range(4)]       # a hole in it
    assert G.stance(lying)[0] == G.UPRIGHT
