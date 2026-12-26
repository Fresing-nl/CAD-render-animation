"""The sums of tyres that squash (task 0847e): how deep, the shape, what a wheel looks like, the ride on softer tyres. In Blender:
tests/test_vehicle_tyres_app.py."""

import math

import numpy as np
import pytest

from fresing_render.core import vehicle_ground as VG, vehicle_tyres as T


def tyre(r=0.36, rim=0.24, w=0.235, y=0.0, n=48, strips=9):
    """A plain tyre about the y axis: (points, triangles), its walls in ``strips`` rings."""
    row = [(y - w / 2, q) for q in np.linspace(rim, r, strips)] + [(y + w / 2, q) for q in np.linspace(r, rim, strips)]
    P = [(q * math.sin(a), b, q * math.cos(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) for b, q in row]
    m = len(row)
    F = []
    for i in range(n):
        for j in range(m - 1):
            a, b, c, d = i * m + j, i * m + j + 1, (i + 1) % n * m + j, (i + 1) % n * m + j + 1
            F += [(a, b, d), (a, d, c)]
    return np.array(P, float), np.array(F)


def look_of(parts, r):
    return T.look([(*T.round_of(P, (0, 0, 0), (0, 1, 0)), F) for P, F in parts], r)


def test_what_a_wheel_looks_like():
    one = look_of([tyre()], 0.36)
    assert one.rim == pytest.approx(0.24) and one.apart == 0.0 and one.half == pytest.approx(0.1175) and one.tyre == (0,)
    rim = tyre(r=0.24, rim=0.05)
    twin = look_of([tyre(y=-0.17), rim, tyre(y=0.17)], 0.36)                      # two parts; a rim between them is not a tyre
    assert twin.tyre == (0, 2) and twin.apart == pytest.approx(0.17) and twin.gap == pytest.approx(0.105)
    a, b = tyre(y=-0.17), tyre(y=0.17)
    both = look_of([(np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])]))], 0.36)       # … or in one part
    assert both.apart == pytest.approx(0.17) and both.half == pytest.approx(0.1175)
    whole = look_of([tyre(rim=0.02)], 0.36)                                       # tyre and rim in one part
    assert whole.rim == pytest.approx(T.RIM * 0.36)
    grooved = look_of([tyre(w=0.1, y=-0.052), tyre(w=0.1, y=0.052)], 0.36)        # a groove is no gap between twins' tyres
    assert grooved is not None
    assert look_of([rim], 0.36) is None


def test_the_tyre_is_flat_on_the_ground_round_at_the_top_and_never_in_it():
    P, _F = tyre()
    lk = look_of([tyre()], 0.36)
    for deep in (0.0, 0.01, 0.03, 0.05):
        for tilt in (0.0, 0.03):
            n = np.array([0.0, math.sin(tilt), math.cos(tilt)])
            Q = T.shaped(P, (0, 0, 0), (0, 1, 0), lk, 0.36 - deep, n)
            high = Q @ n + 0.36 - deep
            assert high.min() > -1e-9 - 0.36 * (tilt > 0) * 0.02
            top = P[:, 2] > 0.1
            assert np.abs(Q[top] - P[top]).max() < 1e-9                           # nothing moves up there
            rim = np.linalg.norm(P[:, [0, 2]], axis=1) < 0.2401
            assert np.abs(Q[rim] - P[rim]).max() < 1e-9                           # the rim is steel
            if deep and not tilt:
                on = np.unique(np.round(Q[high < 1e-6][:, 0], 4))
                want = 2 * math.sqrt(0.36 ** 2 - (0.36 - deep) ** 2)
                assert abs(np.ptp(on) - want) < 2 * 2 * math.pi * 0.36 / 48       # as long as the circle's cut
                assert np.ptp(Q[:, 1]) > 0.235 + 2 * 0.35 * T.BULGE * deep        # both walls go out


def test_twins_do_not_touch_and_the_rim_is_never_reached():
    parts = [tyre(y=-0.13), tyre(y=0.13)]
    lk = look_of(parts, 0.36)
    n = np.array([0.0, 0.0, 1.0])
    Q = [T.shaped(P, (0, 0, 0), (0, 1, 0), lk, 0.30, n, T.bulge_of(lk, 0.06)) for P, _F in parts]
    assert Q[1][:, 1].min() - Q[0][:, 1].max() > 0.15 * lk.gap
    flat = T.shaped(parts[0][0], (0, 0, 0), (0, 1, 0), lk, 0.1, n)                # far too deep: it stops before the rim
    assert np.linalg.norm(flat[:, [0, 2]], axis=1).min() > lk.rim - 1e-9


def test_how_far_it_gives_and_the_radius_it_rolls_with():
    assert T.still(0.02, [0.12, 0.12], T.NORMAL) == 0.02
    assert T.still(0.2, [0.12, 0.10], T.SOFT) == pytest.approx(T.SHARE[T.SOFT] * 0.10)
    assert T.rolling(0.36, 0.0) == 0.36
    assert 0.36 - 0.02 < T.rolling(0.36, 0.02) < 0.36
    assert T.rolling(0.36, 0.02) == pytest.approx(0.36 - 0.02 / 3, abs=4e-4)
    assert T.pressure_of({}) == T.pressure_of({"ride": {"tyres": 3}}) == T.ROUND and T.pressure_of({"ride": {"tyres": "SOFT"}}) == T.SOFT


def test_the_ground_under_a_wheel():
    slope = VG.Flat(lambda x, y: 0.1 * x)
    n = 5
    x = np.linspace(0, 4, n)
    zero = np.zeros(n)
    hub = np.stack([x, zero, 0.1 * x + 0.36 * math.hypot(1, 0.1) - 0.02 * math.hypot(1, 0.1)], -1)
    reach, up = T.contact(slope, hub, np.full(n, -0.02 * math.hypot(1, 0.1)), zero, zero, zero, 0.36, 0.235, 0.02, 0.12)
    assert reach == pytest.approx(np.full(n, 0.34), abs=5e-4)
    assert up[:, 0] == pytest.approx(np.full(n, -0.1 / math.hypot(1, 0.1)), abs=1e-3) and np.abs(up[:, 1]).max() < 1e-9


def test_finer_where_a_cad_wall_is_one_strip_and_not_for_a_fine_mesh():
    P, F = tyre(strips=2)
    assert T.level(P, F, (0, 0, 0), (0, 1, 0), look_of([(P, F)], 0.36)) == 2
    P, F = tyre(strips=9, n=200)
    assert T.level(P, F, (0, 0, 0), (0, 1, 0), look_of([(P, F)], 0.36)) == 0
    assert T.level(P, F, (0, 0, 0), (0, 1, 0), look_of([(P, F)], 0.36), most=10) == 0


def test_when_a_rim_seems_to_turn_backwards():
    assert T.backwards_from(0.35, 25) * 3.6 == pytest.approx(19.8, abs=0.1)
    assert T.backwards_from(0.35, 50) == pytest.approx(2 * T.backwards_from(0.35, 25))
