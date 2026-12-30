"""Poses of a train as few keys (task 0905e2)."""

import numpy as np

from fresing_render.core import rail_keys as K


def _between(rows, keep):
    t = np.arange(len(rows))
    return np.column_stack([np.interp(t, keep, rows[keep, c]) for c in range(rows.shape[1])])


def test_blocks_stay_within():
    rng = np.random.default_rng(1)
    for n in (1, 2, 3, 4, 5, 17, 64, 65, 1000, 4097, 5003):
        t = np.arange(n)
        rows = np.column_stack([np.sin(t / 40.0), t * 0.3, np.where(t > n // 2, 1.0, 0.0), rng.normal(0, 2e-4, n)])
        tol = np.array([1e-3, 1e-3, 1e-3, 5e-4])
        keep = K.blocks(rows, tol)
        assert keep[0] == 0 and keep[-1] == n - 1 and (np.diff(keep) > 0).all()
        assert (np.abs(_between(rows, keep) - rows) <= tol * (1 + 1e-9)).all()


def test_blocks_are_few():
    t = np.arange(5000)
    assert len(K.blocks(np.zeros((5000, 7)), 1e-3)) == 2
    assert len(K.blocks(np.column_stack([t * 0.88, t * 0.0]), 1e-3)) < 14
    slow = K.blocks(np.column_stack([1000.0 * np.sin(t / 5000.0)]), 1e-3)
    assert len(slow) < 1700
    assert len(K.blocks(np.r_[np.zeros(4999), 1.0], 1e-3)) < 16


def test_wheel_angles():
    rng = np.random.default_rng(2)
    a = np.column_stack([rng.uniform(-0.1, 0.1, 50), rng.uniform(-0.1, 0.1, 50), np.linspace(0, 12.0, 50)])
    R = K.as_axes(a)
    roll = np.linspace(0.0, 9000.0, 50)
    got = K.wheel(R, roll)
    assert np.abs(K.as_axes(got) - R @ K.as_axes(np.column_stack([0 * roll, roll, 0 * roll]))).max() < 1e-8
    assert np.abs(got[:, 1] - roll).max() < 0.11
