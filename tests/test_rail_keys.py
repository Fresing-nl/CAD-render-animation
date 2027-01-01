"""Poses of a train as few keys (task 0905e2)."""

SECS = 3      # until a run has recorded it (task 1022)

import numpy as np

from fresing_render.core import rail_keys as K


def _off(v, keep):
    return float(np.abs(np.interp(np.arange(len(v)), keep, np.asarray(v)[keep]) - v).max())


def test_curves_stay_within():
    rng = np.random.default_rng(1)
    for n in (1, 2, 3, 4, 5, 17, 64, 65, 1000, 4097, 5003):
        t = np.arange(n)
        for v in (np.sin(t / 40.0), t * 0.3, np.where(t > n // 2, 1.0, 0.0), rng.normal(0, 2e-3, n), np.cumsum(rng.normal(0, 1e-3, n))):
            keep = K.curve(v, 1e-3)
            assert keep[0] == 0 and keep[-1] == n - 1 and (np.diff(keep) > 0).all()
            assert _off(v, keep) <= 1e-3 * (1 + 1e-9)


def test_curves_have_few_keys():
    from fresing_render.core import thin_keys
    t = np.arange(5000)
    assert len(K.curve(np.zeros(5000), 1e-3)) == 2
    assert len(K.curve(t * 0.88, 1e-3)) < 9
    assert len(K.curve(np.r_[np.zeros(4999), 1.0], 1e-3)) < 9
    v = 30.0 * np.sin(t / 500.0) + 0.01 * np.sin(t / 4.0)
    assert len(K.curve(v, 1e-3)) < 1.9 * len(thin_keys.thin(t, v, 1e-3))


def test_wheel_angles():
    rng = np.random.default_rng(2)
    a = np.column_stack([rng.uniform(-0.1, 0.1, 50), rng.uniform(-0.1, 0.1, 50), np.linspace(0, 12.0, 50)])
    R = K.as_axes(a)
    roll = np.linspace(0.0, 9000.0, 50)
    got = K.wheel(R, roll)
    assert np.abs(K.as_axes(got) - R @ K.as_axes(np.column_stack([0 * roll, roll, 0 * roll]))).max() < 1e-8
    assert np.abs(got[:, 1] - roll).max() < 0.11
