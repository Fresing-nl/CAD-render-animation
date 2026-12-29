"""Cables from the ground, over a driving machine, into the ground (task 0870a, ``core/land_lay.py``): invented machines, no
Blender."""

import math
import re

import numpy as np
import pytest

from fresing_render.core import land_lay as L
from fresing_render.core import paths as P
from tests import steady


# ---- an invented machine: quadrants over it, a guide behind -----------------------------------------------------------


def poses(x, y=0.0, a=0.0, z=0.0, pitch=0.0):
    x, y, a, z, p = np.broadcast_arrays(*(np.asarray(v, float) for v in (x, y, a, z, pitch)))
    M = np.zeros((len(x), 4, 4))
    ca, sa, cp, sp = np.cos(a), np.sin(a), np.cos(p), np.sin(p)
    M[:, 0] = np.stack([ca * cp, -sa, ca * sp, x], axis=1)
    M[:, 1] = np.stack([sa * cp, ca, sa * sp, y], axis=1)
    M[:, 2] = np.stack([-sp, 0 * a, cp, z], axis=1)
    M[:, 3, 3] = 1.0
    return M


def quadrant(y=0.0, x=4.0, z=2.0, r=2.5):
    return P.Wheel(np.array([x, y, z]), np.array([0.0, 1.0, 0.0]), r, -1)


def guide(**kw):
    return L.Guide(**{**dict(mouth=(-4.0, 0.0, 0.0), entry=(-1.2, 0.0, 2.2), width=0.75, radius=2.2), **kw})


FIVE = (0.10, 0.12, 0.06, 0.10, 0.08)


def cables(thick=FIVE, apart=0.6, bend=2.0, **kw):
    n = len(thick)
    return [L.Cable(d, [quadrant((0.5 * (n - 1) - i) * apart)], bend=bend, **kw) for i, d in enumerate(thick)]


def along(points):
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])


def whole(c, frames, tol=0.03):
    """The cable is in one piece, as long as it is, with its metres right; no picture has a kink in it."""
    for f in frames:
        p, m = c.at(f)
        assert np.isfinite(p).all() and (np.diff(m) > -1e-9).all()
        assert abs(m[0]) < 0.005 and abs(m[-1] - c.length) < 1e-6
        assert np.abs(along(p) - m).max() < tol, (c.name, f, np.abs(along(p) - m).max())


def steps(c, every=7.0):
    """How far a mark goes from one picture to the next at most: (metres, picture, mark)."""
    best = (0.0, 0, 0.0)
    for m in np.arange(0.0, c.length, every):
        d = np.linalg.norm(np.diff(c.mark(m), axis=0), axis=1)
        best = max(best, (float(d.max()), int(d.argmax()), float(m)))
    return best


def on_ground(c, m):
    """(F,) which pictures have the mark on the ground before the machine, and which behind it (past what still settles)."""
    lift = c.length - c.lies - c.middle_s[:, -1]
    mouth = c.length - c.lies
    return m < lift - 1e-9, m > mouth + 1e-9


def turned_way(F, speed, radius):
    """20 m straight, a quarter turn, straight on: (x, y, heading)."""
    s = np.arange(F) * speed
    arc = 0.5 * math.pi * radius
    a = np.clip((s - 20.0) / radius, 0.0, 0.5 * math.pi)
    x = np.minimum(s, 20.0) + radius * np.sin(a)
    y = radius * (1.0 - np.cos(a)) + np.maximum(s - 20.0 - arc, 0.0)
    return x, y, a


# ---- 4: a mark lies still --------------------------------------------------------------------------------------------


def test_a_mark_lies_still_over_200_m():
    x = np.linspace(0.0, 200.0, 1000)
    lay = L.lay(poses(x), cables(), guide(), depth=2.0)
    assert not any("drawn" in n or "given" in n for n in lay.notes)
    for c in lay.cables:
        assert np.abs(c.drawn).max() < 1e-6
        whole(c, range(0, 1000, 111))
        for m in np.linspace(1.0, c.length - 1.0, 23):
            before, after = on_ground(c, m)
            p = c.mark(m)
            for g in (before, after):
                if g.any():
                    assert np.ptp(p[g], axis=0).max() < 0.005
            if after.any():                                 # 2 m down, on the bottom
                assert np.abs(p[after, 2] - (-2.0 + c.up)).max() < 1e-6
            if before.any() and after.any():                # and where it lay before: straight below
                assert abs(p[after][0, 0] - p[before][0, 0]) < 12.0


def test_the_difference_is_drawn_in_from_the_side_chosen():
    x = np.linspace(0.0, 120.0, 800)
    depth = np.interp(x, [30.0, 50.0], [1.0, 5.0])
    lays = {side: L.lay(poses(x), cables(FIVE[:2]), guide(), depth=depth, draw_from=side) for side in ("ahead", "behind")}
    for side, lay in lays.items():
        for c in lay.cables:
            whole(c, range(0, 800, 50))
            assert c.drawn[-1] > 1.0 and any("drawn in from the end before" in n for n in lay.notes) == (side == "ahead")
            still = 1 if side == "ahead" else 0
            for m in np.linspace(2.0, c.length - 2.0, 15):
                p = c.mark(m)
                for k, g in enumerate(on_ground(c, m)):
                    if g.any():
                        size = np.ptp(p[g], axis=0).max()
                        assert size < 1e-9 if k == still else size < abs(c.drawn).max() + 0.05
    a, b = (lays[s].cables[0].drawn[-1] for s in ("ahead", "behind"))
    assert abs(a - b) < 1e-6                                # the same metres from either side


def test_the_line_before_the_machine_moves_by_what_is_drawn():
    x = np.linspace(0.0, 60.0, 400)
    lay = L.lay(poses(x), cables(FIVE[:1]), guide(), depth=np.interp(x, [10.0, 30.0], [0.5, 3.5]))
    c = lay.cables[0]
    p = c.mark(1.0)
    assert np.abs((p[0, 0] - p[:, 0]) - c.drawn).max() < 1e-9


# ---- 2: before the machine -------------------------------------------------------------------------------------------


def test_it_comes_up_at_the_set_distance_with_a_natural_curve():
    x = np.linspace(0.0, 30.0, 100)
    lay = L.lay(poses(x), cables(FIVE[:1], pickup=9.0), guide())
    c = lay.cables[0]
    first = c.middle[:, :L.SPAN]
    assert np.abs(first[:, 0, 0] - (x + 4.0 + 9.0)).max() < 1e-6
    assert np.abs(first[:, 0, 2] - 0.05).max() < 1e-9
    z = first[0, :, 2]
    assert (np.diff(z) > 0.0).all() and (np.diff(np.diff(z) / -np.diff(first[0, :, 0])) > 0.0).all()     # hollow all the way
    assert abs(first[0, 1, 2] - first[0, 0, 2]) < 0.02      # along the ground at first
    # it meets the rim along it: no corner there
    k = c.where[1][0]
    d = np.diff(c.middle[0], axis=0)[k - 1:k + 1]
    assert np.degrees(np.arccos(np.clip(P._dot(*P._unit(d)), -1, 1))) < 4.0
    r = np.linalg.norm(c.middle[0, k, [0, 2]] - [4.0, 2.0])
    assert abs(r - 2.5) < 1e-6


def hills(x, y):
    return 0.6 * np.sin(0.11 * x + 0.3) + 0.35 * np.sin(0.23 * x - 0.17 * y) + 0.03 * np.sin(2.1 * x) * np.cos(1.7 * y)


def test_on_terrain_it_lies_on_the_ground_and_on_the_slots_bottom():
    x = np.linspace(0.0, 90.0, 600)
    z = hills(x, 0.0 * x)
    pitch = -np.arctan(np.gradient(z, x))
    lay = L.lay(poses(x, z=z, pitch=pitch), cables(), guide(), hills, depth=1.5)
    for c in lay.cables:
        whole(c, range(0, 600, 60))
        assert c.tightest[0] > 1.6
        for f in (0, 250, 599):
            p, m = c.at(f)
            lift, mouth = c.length - c.lies[f] - c.middle_s[f, -1], c.length - c.lies[f]
            g = p[m < lift]
            over = g[:, 2] - 0.5 * c.thickness - hills(g[:, 0], g[:, 1])
            assert over.min() > -0.01 and over.max() < 0.15, (over.min(), over.max())
            g = p[m > mouth + 0.01]
            over = g[:, 2] - c.up - hills(g[:, 0], g[:, 1]) + 1.5
            assert np.abs(over).max() < 0.1
            span = c.middle[f, :L.SPAN]                      # nothing of it under the ground on the way up
            assert (span[:, 2] - hills(span[:, 0], span[:, 1])).min() > -0.01


def test_a_hump_under_the_way_up_holds_it_up():
    def hump(x, y):
        return 1.1 * np.exp(-((x - 30.0) / 1.5) ** 2)
    x = np.linspace(0.0, 40.0, 400)
    lay = L.lay(poses(x), cables(FIVE[:1], pickup=10.0), guide(), hump, depth=1.0)
    c = lay.cables[0]
    s = c.middle[:, :L.SPAN]
    assert (s[..., 2] - hump(s[..., 0], 0.0) - 0.05).min() > -0.02
    far = steps(c, 1.0)
    assert far[0] < 0.4, far


# ---- 3 and 5: behind it, back, stop, begin and end --------------------------------------------------------------------


def test_it_lies_where_the_guide_put_it_and_never_moves():
    x = np.linspace(0.0, 100.0, 900)
    depth = 2.0 + 1.5 * np.sin(x / 9.0)
    lay = L.lay(poses(x), cables(), guide(), depth=depth)
    for c in lay.cables:
        for m in np.linspace(c.length - 100.0, c.length - 5.0, 30):
            _, after = on_ground(c, m)
            if not after.any():
                continue
            p = c.mark(m)[after]
            assert np.ptp(p, axis=0).max() < 1e-9
            if p[0, 0] > -3.5:                              # (what lay there before the film is at its first depth)
                want = np.interp(p[0, 0], x - 4.0, -depth)
                assert abs(p[0, 2] - want - c.up) < 0.05


def test_stop_go_on_back_5_m_and_on_again():
    legs = [(0.0, 40.0, 200), (40.0, 40.0, 50), (40.0, 35.0, 60), (35.0, 35.0, 20), (35.0, 80.0, 250)]
    x = np.concatenate([np.linspace(a, b, n) for a, b, n in legs])
    lay = L.lay(poses(x), cables(), guide(), depth=2.0)
    for c in lay.cables:
        assert len(c.versions) == 1                         # the same line, laid again in the same place
        assert np.abs(c.drawn).max() < 1e-6
        whole(c, range(0, len(x), 40))
        assert abs(np.ptp(c.middle[200:250], axis=0)).max() < 1e-12     # it stands, nothing moves
        assert abs((c.lies[249] - c.lies[315]) - 5.0) < 1e-6    # taken up again
        assert steps(c)[0] < 0.6
        for m in np.linspace(5.0, c.length - 5.0, 30):
            p = c.mark(m)
            for g in on_ground(c, m):
                if g.any():
                    assert np.ptp(p[g], axis=0).max() < 1e-6


def test_back_and_on_another_way_starts_a_new_line_there():
    n = 200
    x = np.concatenate([np.linspace(0, 40, n), np.linspace(40, 32, 80), 32 + 30 * np.sin(np.linspace(0, 1.0, n))])
    a = np.concatenate([np.zeros(n + 80), np.linspace(0, 1.0, n)])
    y = np.concatenate([np.zeros(n + 80), 30 * (1 - np.cos(np.linspace(0, 1.0, n)))])
    lay = L.lay(poses(x, y, a), cables(), guide(), depth=2.0)
    for c in lay.cables:
        assert len(c.versions) == 2
        whole(c, range(0, len(x), 30))
        g = c.version == 1
        k = int(np.argmax(g))
        for m in np.linspace(c.length - c.laid_to[k] + c.laid_from[k] + 1.0, c.length, 12):
            p = c.mark(m)[k - 1:]
            assert np.ptp(p, axis=0).max() < 1e-9
        assert steps(c)[0] < 0.7


def test_it_drives_backwards_over_its_own_cable():
    x = np.concatenate([np.linspace(0, 30, 200), np.linspace(30, -12, 300)])
    lay = L.lay(poses(x), cables(), guide(), depth=1.0, behind=6.0)
    for c in lay.cables:
        whole(c, range(0, 500, 20))
        assert np.abs(c.drawn).max() < 1e-6
        assert c.lies[-1] < 0.0                         # past where the cable began: its end is in the guide again
        p, m = c.at(499)
        assert p[:, 0].min() > -12.0 - 4.0 - 0.5
        end = c.mark(c.length)
        lies = c.lies > 0.0
        assert np.ptp(end[lies], axis=0).max() < 1e-9


def test_it_backs_beside_its_line_with_the_tool_up():
    n = 200
    x = np.concatenate([np.linspace(0, 40, n), np.full(60, 40.0), np.linspace(40, 30, 100), np.linspace(30, 60, n)])
    depth = np.concatenate([np.full(n, 3.0), np.linspace(3.0, 0.0, 60), np.zeros(100), np.linspace(0.0, 3.0, 40),
                            np.full(n - 40, 3.0)])
    lay = L.lay(poses(x), cables(FIVE[:2]), guide(), depth=depth)
    for c in lay.cables:
        whole(c, range(0, len(x), 15), 0.06)
        assert steps(c, 2.0)[0] < 0.9


def test_begin_with_the_end_at_the_mouth_and_end_with_the_end_laid():
    x = np.linspace(0.0, 90.0, 900)
    lay = L.lay(poses(x), cables(ahead=40.0), guide(), depth=1.5, behind=0.0)
    for c in lay.cables:
        assert c.lies[0] == 0.0
        p, m = c.at(0)
        assert abs(p[-1, 0] + 4.0) < 1e-6                   # its end is just at the mouth
        whole(c, range(0, 900, 45))
        end = c.mark(0.0)
        assert end[0, 2] == pytest.approx(0.5 * c.thickness)
        p, m = c.at(899)                                    # everything lies in the slot
        assert c.lies[-1] > c.length
        assert np.abs(p[:, 2] + 1.5 - c.up).max() < 1e-6
        assert abs(end[-1, 2] + 1.5 - c.up) < 1e-6
        far = steps(c, 2.0)
        assert far[0] < 0.35, far                           # (the machine goes 0.10 m a picture)
        d = np.linalg.norm(np.diff(end, axis=0), axis=1)
        assert d.max() < 0.35, (d.max(), d.argmax())


# ---- bends in the way ------------------------------------------------------------------------------------------------


def test_a_bend_with_five_cables():
    x, y, a = turned_way(900, 0.1, 15.0)
    lay = L.lay(poses(x, y, a), cables(), guide(), depth=2.0)
    for c in lay.cables:
        whole(c, range(0, 900, 60))
        assert c.tightest[0] > 1.0, c.tightest
        assert steps(c)[0] < 0.4
    outer, inner = lay.cables[-1], lay.cables[0]            # it turns left: the cable on the right has the longer way
    assert outer.versions[0].s[-1] > inner.versions[0].s[-1] + 0.3
    for gap, i, j, f, at in lay.gaps(60):
        assert gap > 0.0, (i, j, f, at)


# ---- 6: bend radius, wheels ------------------------------------------------------------------------------------------


def test_the_bend_radius_is_read_right():
    a = np.linspace(0.0, 2.0, 40)
    p = np.stack([3.0 * np.cos(a), 3.0 * np.sin(a), 0 * a], axis=1)
    r = L.radii(p)
    assert np.isinf(r[[0, -1]]).all() and np.abs(r[1:-1] - 3.0).max() < 0.01
    uneven = np.sort(np.random.default_rng(1).random(60)) * 2.0
    p = np.stack([3.0 * np.cos(uneven), 3.0 * np.sin(uneven), 0 * uneven], axis=1)
    assert np.median(np.abs(L.radii(p)[1:-1] - 3.0)) < 0.05
    corner = L.radii(np.array([[0, 0, 0], [1, 0, 0], [1, 0, 0], [1, 1, 0.0]]))
    assert corner.min() < 1.0


def test_a_bend_drawn_coarse_then_fine_is_not_called_tighter_than_it_is():
    """Task 0976a: points every 27 cm in the guide, every 3 cm behind it, on one bend of 1.5 m. A corner at such a place is still seen."""
    a = np.r_[np.arange(0.0, 1.0, 0.267 / 1.5), 1.0 + np.arange(0.0, 0.3, 0.026 / 1.5)]
    for q in (a, a[::-1]):
        p = np.stack([1.5 * np.cos(q), 1.5 * np.sin(q), 0 * q], axis=1)
        r = L.radii(p)[1:-1]
        assert r.min() > 1.42 and r.max() < 1.55
    straight = np.array([[-0.8, 0, 0], [-0.534, 0, 0], [-0.267, 0, 0], [0, 0, 0]])
    turned = np.array([[math.cos(0.4), math.sin(0.4), 0]]) * np.arange(1, 6)[:, None] * 0.026
    corner = np.concatenate([straight, turned])
    want = 0.5 * 0.5 * (3 * 0.026 + 0.026) / math.tan(0.2)                      # (the long straight counts as three short pieces)
    assert abs(L.radii(corner)[3] - want) < 1e-6 and abs(L.radii(corner[::-1])[-4] - want) < 1e-6
    # an S: the coarse part bends the other way, so all of the turn there belongs to the short piece
    other = corner.copy()
    other[:2, 1] += (0.05, 0.0)
    assert abs(L.radii(other)[3] - want) < 1e-6


@pytest.mark.parametrize("name, corners", [
    ("down", [(0, 0, 0), (20, 0, 0), (32, 0, -8), (60, 0, -8)]), ("up", [(0, 0, -8), (20, 0, -8), (30, 0, -3), (60, 0, -3)]),
    ("a wall down", [(0, 0, 0), (20, 0, 0), (20, 0, -3), (60, 0, -3)]), ("a wall up", [(0, 0, -3), (20, 0, -3), (20, 0, 0), (60, 0, 0)])])
def test_a_stiff_cable_on_a_corner(name, corners):
    c = np.array(corners, float)
    s = along(c)
    e = np.arange(0.0, s[-1], 1.0 / 6.0)
    raw = np.stack([np.interp(e, s, c[:, k]) for k in range(3)], axis=1)
    out = L.stiff_line(raw, 2.0, 0.1)
    assert L.radii(out).min() > 1.95
    assert (out - raw)[:, 2].min() > -0.03                  # never into the bottom
    assert np.abs(out - raw)[:30].max() < 1e-3 and np.abs(out - raw)[-30:].max() < 1e-3


def test_cables_settle_over_a_longer_way_where_their_line_bends_itself():
    """Task 0976a: the foot stands 15 cm over the line just where that goes over a crest as tight as the cable may."""
    a = np.linspace(0.0, 0.35, 15)
    up = np.stack([1.4 * np.sin(a), 0 * a, 1.4 * np.cos(a) - 1.4], axis=1)
    flat = np.stack([-np.arange(10.0, 0.0, -0.035), np.zeros(286), np.zeros(286)], axis=1)
    line = L.Line(np.concatenate([up[::-1] * [-1, 1, 1] - [10.0, 0, 0], flat[1:], up[1:]]))
    s = np.full(60, line.s[-1] - 0.2)
    pull = np.zeros((60, 3))
    pull[20:40, 2] = 0.15
    settle = np.where(pull[:, 2] > 0, 1.8, 0.0)
    g = np.flatnonzero(settle)

    def tightest(far):
        x = np.linspace(1.0, 0.0, 25)
        return L.radii(line.at(s[0] - far * (1.0 - x)) + pull[25] * L._smooth(x)[:, None]).min()
    got = L._gently(line, s[g], pull[g], settle[g], 1.35, g)
    assert tightest(1.8) < 1.2 < tightest(got[10]) and got[10] > 2.4 and got.max() <= 4.0 * 1.8 + 1e-9
    assert np.abs(np.diff(got)).max() < 0.8                                    # no jump from one picture to the next
    easy = L._gently(line, np.full(20, 5.0), pull[g], np.full(20, 3.0), 1.35, g)
    assert (easy == 3.0).all()                                                 # nothing to do on a straight line


def test_the_tightest_bend_is_said_with_its_place():
    x = np.linspace(0.0, 40.0, 300)
    wheels = [quadrant(0.0), P.Wheel(np.array([-0.5, 0.0, 3.6]), np.array([0.0, 1.0, 0.0]), 0.4, -1)]
    lay = L.lay(poses(x), [L.Cable(0.1, wheels, bend=1.5, name="Red")], guide(), depth=2.0)
    r, f, m, at, words = lay.cables[0].tightest
    assert abs(r - 0.4) < 0.05 and words == "on wheel 2"
    assert any(n.startswith("Red bends to a radius of 0.4") for n in lay.notes)
    assert np.linalg.norm(np.array(at) - lay.cables[0].mark(m)[f]) < 1e-9
    assert lay.cables[0].smallest.shape == (300,) and lay.cables[0].smallest.min() == r


def test_wheels_turn_by_the_cable_over_them():
    x = np.concatenate([np.linspace(0.0, 30.0, 300), np.linspace(30.0, 20.0, 100)])
    under = P.Wheel(np.array([1.0, 0.0, 5.2]), np.array([0.0, 1.0, 0.0]), 0.5, 1)
    c = L.Cable(0.1, [quadrant(), under], bend=0.5, rims=[2.45, 0.45])
    t = L.lay(poses(x), [c], guide(), depth=1.0).cables[0].turn
    assert np.abs(t[:, 0] + x / 2.45).max() < 1e-6          # over the top to the back: against +y
    assert np.abs(t[:, 1] - x / 0.45).max() < 1e-6


def test_a_wheel_stops_when_the_cable_has_gone():
    x = np.linspace(0.0, 90.0, 600)
    t = L.lay(poses(x), cables(FIVE[:1], ahead=30.0), guide()).cables[0].turn[:, 0]
    assert t[-1] == t[-60] and t[100] != t[99]


# ---- 7: several in one guide -----------------------------------------------------------------------------------------


def apart(place, d):
    n = len(d)
    return min((math.dist(place[i], place[j]) - 0.5 * (d[i] + d[j]) for i in range(n) for j in range(i)), default=1.0)


def test_places_in_the_guide():
    rng = np.random.default_rng(870)
    for _ in range(300):
        n = int(rng.integers(1, 9))
        d = rng.uniform(0.03, 0.2, n)
        width = rng.uniform(d.max(), 1.0)
        order = [int(i) for i in rng.permutation(n)]
        for how in ("beside", "over"):
            at, rows = L.lanes(d, width, how, order)
            assert (np.abs(at[:, 0]) + 0.5 * d <= 0.5 * width + 1e-9).all() and (at[:, 1] >= 0.5 * d - 1e-12).all()
            assert apart(at, d) > 0.01 - 1e-9
            if how == "over":
                assert rows == n and (np.diff(at[order, 1]) > 0).all()
            elif rows == 1:
                assert (np.diff(at[order, 0]) < 0).all()    # left to right


@pytest.mark.parametrize("how, width", [("beside", 0.75), ("beside", 0.28), ("over", 0.2)])
def test_never_through_each_other(how, width):
    x, y, a = turned_way(300, 0.3, 14.0)
    depth = np.interp(np.arange(300), [0, 60, 140, 299], [0.5, 0.5, 4.0, 2.0])
    # over each other: the outer quadrant's cable lies lowest, so none has to cross another
    order = [0, 1, 2, 3, 4]
    lay = L.lay(poses(x, y, a), cables(apart=0.5), guide(width=width, arrange=how, order=order), depth=depth)
    assert (lay.layers > 1) == (width < 0.5)
    assert any("layers" in n for n in lay.notes) == (how == "beside" and width < 0.5)
    for gap, i, j, f, at in lay.gaps(15):
        assert gap > 0.0, (i, j, gap, f, at)
    # in the slot, all the way along: the lines themselves
    for i in range(5):
        for j in range(i):
            p, q = (lay.cables[k].versions[0].points for k in (i, j))
            r = 0.5 * (FIVE[i] + FIVE[j])
            for k in range(0, len(p) - 60, 40):
                assert L._near(p[k:k + 50], q[max(k - 10, 0):k + 60])[0] > r - 1e-3


def test_eight_cables():
    x = np.linspace(0.0, 40.0, 100)
    lay = L.lay(poses(x), cables((0.1,) * 8, apart=0.45), guide(width=0.9), depth=2.0)
    assert len(lay.cables) == 8 and min(g[0] for g in lay.gaps(20)) > 0.0
    with pytest.raises(L.LayError, match="1 to 8"):
        L.lay(poses(x), cables((0.1,) * 9), guide(width=2.0))


def test_a_swing_on_the_spot_pulls_the_cables_along_and_lays_nothing():
    x = np.concatenate([np.linspace(0, 20, 150), np.full(60, 20.0), np.linspace(20, 40, 150)])
    a = np.concatenate([np.zeros(150), 0.3 * np.sin(np.linspace(0, 2 * math.pi, 60)), np.zeros(150)])
    c = L.lay(poses(x, 0.0, a), cables(FIVE[:1]), guide(), depth=1.5).cables[0]
    whole(c, range(0, 360, 20))
    assert len(c.versions) == 1 and c.tightest[0] > 1.8
    p, _ = c.at(359)
    assert np.abs(p[(p[:, 0] > 5.0) & (p[:, 0] < 34.0), 1]).max() < 0.05


def test_back_and_on_another_way_the_ground_line_is_the_later_one():
    x = np.concatenate([np.linspace(0, 40, 250), np.linspace(40, 20, 120), np.linspace(20, 50, 200)])
    off = np.concatenate([np.zeros(370), np.linspace(0, 30, 200)])
    lay = L.lay(poses(x, off ** 2 / 60.0, np.arctan(off / 30.0)), cables(FIVE[:1]), guide(), depth=2.0)
    c = lay.cables[0]
    whole(c, range(0, 570, 30))
    assert c.tightest[0] > 1.9 and any("beside the way of its first wheel" in n for n in lay.notes)
    assert L.radii(c.ahead.points).min() > 1.9


# ---- refusals, and the same film twice -------------------------------------------------------------------------------


@pytest.mark.parametrize("change, words", [
    (dict(cables=[]), "1 to 8"), (dict(guide=guide(width=0.05)), "wide inside"), (dict(guide=guide(order=[0, 0])), "every cable once"),
    (dict(cables=[L.Cable(0.1, [])]), "no wheel"), (dict(cables=[L.Cable(-1.0, [quadrant()])]), "thickness"),
    (dict(depth=[1.0, 2.0]), "do not fit"), (dict(depth=math.nan), "no number"), (dict(behind=-1.0), "less than nothing"),
    (dict(draw_from="left"), "drawn in"), (dict(ground=lambda x, y: x * np.nan), "hole"), (dict(forward=(0, 0, 1)), "up or down"),
    (dict(cables=[L.Cable(0.1, [P.Wheel(np.array([4.0, 0, 2]), np.array([0, 0, 1.0]), 2.0, 1)])]), "lies flat"),
    (dict(cables=[L.Cable(0.1, [quadrant()], line=[(1.0, 2.0)])]), "two points"), (dict(poses=np.eye(4)), "matrix per picture")])
def test_what_cannot_be_is_refused_in_words(change, words):
    kw = {**dict(poses=poses(np.linspace(0, 10, 30)), cables=cables(FIVE[:2]), guide=guide(), depth=1.0), **change}
    with pytest.raises(L.LayError, match=words) as e:
        L.lay(kw.pop("poses"), kw.pop("cables"), kw.pop("guide"), **kw)
    assert re.match(r"^[A-Z].*\.$", str(e.value))


def test_one_picture_and_a_machine_that_stands():
    for F in (1, 2, 50):
        lay = L.lay(poses(np.zeros(F)), cables(FIVE[:2]), guide(), depth=1.0)
        for c in lay.cables:
            whole(c, [0, F - 1])
            assert np.abs(c.turn).max() == 0.0


def test_a_line_of_its_own():
    x = np.linspace(0.0, 60.0, 300)
    line = [(90.0, 1.5), (60.0, 1.0), (30.0, -0.5), (0.0, 0.0)]                      # drawn from the far end: turned round
    c = L.lay(poses(x), cables(FIVE[:1], line=line), guide(), depth=1.0).cables[0]
    whole(c, range(0, 300, 30))
    p, m = c.at(0)
    g = p[(p[:, 0] > 20.0) & (p[:, 0] < 85.0)]
    assert np.abs(g[:, 1] - np.interp(g[:, 0], [0, 30, 60, 90], [0, -0.5, 1.0, 1.5])).max() < 0.35


def test_the_same_film_twice():
    x, y, a = turned_way(120, 0.6, 12.0)
    one, two = (L.lay(poses(x, y, a), cables(), guide(), hills, depth=1.0) for _ in range(2))
    for c, d in zip(one.cables, two.cables):
        assert (c.middle == d.middle).all() and (c.turn == d.turn).all()
        assert all((p == q).all() for p, q in zip(c.at(77), d.at(77)))


def test_five_cables_1500_pictures_under_15_s():
    x = np.linspace(0.0, 200.0, 1500)
    depth = np.interp(x, [20, 40, 100, 115], [0.0, 8.0, 8.0, 3.0])

    def film():
        lay = L.lay(poses(x), cables(), guide(), hills, depth=depth)
        for c in lay.cables:
            for f in range(1500):
                c.at(f)
    mark = steady.start()
    film()
    assert steady.since(mark) < 15.0
