"""Task 0846c: changing a drive by hand (``core/drive_edit.py``), without Blender."""
import math

import numpy as np
import pytest

from fresing_render.core import drive as D
from fresing_render.core import drive_edit as E
from fresing_render.core import drive_models, drive_plan

PTS = [(0, 0), (10, 0), (20, 5), (30, 5), (40, 0)]


def _drive(**kw):
    return D.drawn("glide", PTS, **kw)


def _model():
    return drive_models.make("glide")


def _line(d):
    return np.vstack([D.curve_of(p).point(np.linspace(0, D.curve_of(p).length, 200)) for p in d.pieces if p.kind == "drive"])


def test_a_stop_on_the_way_keeps_the_line_and_waits():
    d = _drive()
    e, i, j = E.stop_at(d, 0, 2, 3.0)
    assert (len(e.pieces), i, j) == (2, 0, 2) and E.wait_at(e, 0, 2) == 3.0 and E.wait_at(e, 1, 0) == 3.0
    assert E.wait_at(e, 0, 1) is None
    cv = D.curve_of(d.pieces[0])
    assert max(abs(cv.locate(q)[1]) for q in _line(e)) < 0.10
    a, b = drive_plan.plan(d, _model()), drive_plan.plan(e, _model())
    still = np.hypot(np.diff(b.x), np.diff(b.y)) < 1e-9
    assert still.sum() >= 3 * 25 - 1 and b.seconds > a.seconds + 3.0
    k = np.nonzero(still)[0][5]
    assert math.hypot(b.x[k] - 20, b.y[k] - 5) < 1e-6


def test_no_stop_any_more_gives_the_path_back():
    d = _drive(speed_keys=[(0.5, 1.0), (3.5, 2.0)])
    e, i, j = E.stop_at(d, 0, 2, 3.0)
    for place in ((i, j), (i + 1, 0)):
        f, i2, j2 = E.go_on(e, *place)
        assert (len(f.pieces), i2, j2) == (1, 0, 2)
        assert np.allclose(f.pieces[0].points, PTS) and np.allclose(f.pieces[0].speed_keys, [(0.5, 1.0), (3.5, 2.0)])
    with pytest.raises(ValueError, match="does not stop"):
        E.go_on(d, 0, 1)


def test_waits_at_the_first_and_the_last_point():
    d, _i, _j = E.stop_at(_drive(), 0, 0, 2.0)
    assert d.pieces[0].wait == 2.0 and len(d.pieces) == 1
    d, i, j = E.stop_at(d, 0, 4, 1.5)
    assert [p.kind for p in d.pieces] == ["drive", "wait"] and E.wait_at(d, i, j) == 1.5
    d, i, j = E.stop_at(d, 0, 4, 2.5)
    assert len(d.pieces) == 2 and E.wait_at(d, i, j) == 2.5
    d, _i, _j = E.go_on(d, 0, 4)
    assert len(d.pieces) == 1


def test_a_loop_can_stop_on_the_way():
    d = D.drawn("glide", [(0, 0), (10, 0), (10, 10), (0, 10)], closed=True)
    e, i, j = E.stop_at(d, 0, 2, 1.0)
    assert len(e.pieces) == 2 and not any(p.closed for p in e.pieces)
    assert np.allclose(e.pieces[1].points[-1], (0, 0))
    t = drive_plan.plan(e, _model())
    assert np.abs(t.off).max() < 0.05


def test_half_without_a_dot_keeps_its_speed():
    d = _drive(speed_keys=[(0.5, 1.0), (1.0, 2.0)])
    e = E.split(d, 0, 2)
    assert e.pieces[1].speed_keys[0, 1] == pytest.approx(2.0)


def test_speed_dots_are_put_moved_changed_and_taken_out():
    d, k = E.set_key(_drive(), 0, E.SPEED, 1.5, 2.0)
    d, k2 = E.set_key(d, 0, E.SPEED, 3.0, 1.0)
    assert (k, k2) == (0, 1)
    d, k = E.set_key(d, 0, E.SPEED, 3.5, 2.0, k=0)                # dragged past the other one
    assert k == 1 and len(d.pieces[0].speed_keys) == 2
    d, k = E.set_key(d, 0, E.SPEED, 3.0, 2.0, k=1)                # dragged onto it: both stay
    assert len(d.pieces[0].speed_keys) == 2
    assert E.speed_at(d, 0, 1.0, 9.0) == pytest.approx(1.0)
    d = E.delete_key(E.delete_key(d, 0, E.SPEED, 0), 0, E.SPEED, 0)
    assert d.pieces[0].speed_keys is None and E.speed_at(d, 0, 1.0, 9.0) == 9.0
    with pytest.raises(ValueError, match="Stop here"):
        E.set_key(d, 0, E.SPEED, 1.0, 0.0)
    for at in (0.0, 4.0):                                         # two on one end: none lost, none beside the path
        q, _ = E.set_key(d, 0, E.SPEED, at, 1.0)
        q, _ = E.set_key(q, 0, E.SPEED, at, 2.0)
        assert len(q.pieces[0].speed_keys) == 2


def test_more_path_goes_on_and_one_that_sets_off_backwards_backs_up():
    d = E.extend(_drive(), [(50, 0), (60, 5)])
    assert len(d.pieces) == 1 and len(d.pieces[0].points) == 7
    d = E.extend(d, [(52, -4), (45, -6)])
    assert [p.reverse for p in d.pieces] == [False, True]
    t = drive_plan.plan(d, _model())
    back = t.piece == 1
    assert (t.u[back] <= 1e-9).all() and np.abs(np.diff(t.heading)).max() < 0.2
    d = E.extend(d, [(55, -8)])
    assert [p.reverse for p in d.pieces] == [False, True, False]
    assert len(E.drop_piece(d, 1).pieces) == 1
    with pytest.raises(ValueError):
        E.join(d, 0)


def test_off_line_and_length():
    d = D.drawn("glide", [(0, 0), (5, 0), (5.2, 0.3), (0, 0.6)])
    t = drive_plan.plan(d, drive_models.Glide(radius=2.0))
    runs = E.off_line(t, 0.05)
    assert runs and runs[0][2] > 0.05 and t.notes
    assert E.off_line(drive_plan.plan(_drive(), _model()), 0.05) == []
    assert E.metres(drive_plan.plan(_drive(), _model())) == pytest.approx(D.curve_of(_drive().pieces[0]).length, abs=0.01)


def test_lying_on_a_slope():
    h = np.radians([0.0, 90.0, 37.0])
    flat = E.turns(h, np.zeros(3), np.zeros(3))
    for m, a in zip(flat, h):
        assert np.allclose(m, [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], atol=1e-12)
    m = E.turns(h, np.full(3, 0.1), np.full(3, -0.05))
    assert np.allclose(np.einsum("nij,nik->njk", m, m), np.eye(3), atol=1e-12) and np.allclose(np.linalg.det(m), 1.0)
    f, left = m[:, :, 0], m[:, :, 1]
    assert np.allclose(f[:, 2] / np.hypot(f[:, 0], f[:, 1]), 0.1)
    assert np.allclose(np.arctan2(f[:, 1], f[:, 0]), h)
    n = m[:, :, 2]
    for a, l in ((np.array([0.1, 0, 0]), None),):
        assert l is None
    c, s = np.cos(h), np.sin(h)
    up = np.stack([-s, c, np.full(3, -0.05)], -1)                 # straight to its left up the slope: in the ground
    assert np.allclose((up * n).sum(1), 0.0, atol=1e-12) and (left[:, 2] < 0).all()
    z, a, b = E.lie(np.array([[1.2, 1.0, 1.0, 1.2]]), 1.0, 0.5)
    assert z[0] == pytest.approx(1.1) and a[0] == pytest.approx(0.1) and b[0] == pytest.approx(-0.2)


def test_places_along_a_way_that_stands_still():
    xy = np.array([(0, 0), (0, 0), (1, 0), (1, 0), (3, 0)], float)
    p, s, d = E.along(xy, 0.5)
    assert len(p) == 7 and np.allclose(p[:, 0], s) and d[-1] == 3.0
    p, s, d = E.along(xy[:2], 0.5)
    assert len(p) == 1
    z = E.smooth(np.r_[np.zeros(20), np.ones(20)], 0.1, 1.0)
    assert np.abs(np.diff(z)).max() < 0.2 and z[0] == 0.0 and z[-1] == 1.0
    assert np.all(E.smooth(np.full(9, 0.3), 0.1, 1.0) == 0.3)
