"""The inside of a bed, bucket, hopper, drum or tank, found from its shape (task 0898a, ``core/carried_shape.py``)."""

import math

import numpy as np
import pytest

from fresing_render.core import carried_shape as cs


def solid_box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    v = np.array([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], float) * (hi - lo) + lo
    f = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    return v, np.array(f)


def join(*parts):
    v, t, n = [], [], 0
    for a, b in parts:
        v.append(a)
        t.append(b + n)
        n += len(a)
    return np.concatenate(v), np.concatenate(t)


def walls(length=4.0, width=2.0, high=1.0, t=0.06, floor=True):
    """A bed of solid plates, as a CAD part has them; inside ``length`` x ``width`` x ``high``."""
    w = width / 2
    p = [solid_box((-t, s * w - (t if s < 0 else 0), 0), (length + t, s * w + (t if s > 0 else 0), high)) for s in (-1, 1)]
    p += [solid_box((-t, -w, 0), (0, w, high)), solid_box((length, -w, 0), (length + t, w, high))]
    if floor:
        p.append(solid_box((-t, -w - t, -t), (length + t, w + t, 0)))
    return join(*p)


def test_the_makers_hold_what_they_should():
    assert cs.bed(5.4, 2.3, 1.2).level == pytest.approx(5.4 * 2.3 * 1.2, rel=0.005)
    s = cs.hopper((2, 2), (0.5, 0.5), 1.2)
    assert s.level == pytest.approx(1.2 / 3 * (4 + 0.25 + 1.0), rel=0.03)
    r = 0.95
    n = 40
    round_ = n / 2 * math.sin(2 * math.pi / n) * r * r
    assert cs.turned([(0, r), (5, r)]).level == pytest.approx(5 * round_, rel=0.02)
    q = cs.trough([(0.6, 1.0), (-0.6, 1.0), (-0.6, 0.0), (0.6, 0.0)], 1.5, up=None)
    assert q.level == pytest.approx(1.2 * 1.0 * 1.5, rel=0.03)                 # its open side (+x) was found


def test_a_bed_of_solid_plates_holds_its_inside():
    s = cs.Shape(*walls())
    assert s.level == pytest.approx(8.0, rel=0.02)
    assert 8.0 < s.heaped < 8.0 + 2.0 * 4.0 * 0.5 / 2                          # sides 1 : 2 over the edge
    assert np.allclose(s.mouth, (0, 0, 1), atol=0.05)


def test_faces_turned_the_wrong_way_do_not_matter():
    v, t = walls()
    t = t.copy()
    t[::3] = t[::3, ::-1]
    assert cs.Shape(v, t).level == pytest.approx(8.0, rel=0.02)


def test_turned_and_far_away_it_holds_the_same():
    v, t = walls()
    a = math.radians(30)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    assert cs.Shape(v @ R.T + (400, -250, 30), t).level == pytest.approx(8.0, rel=0.03)


@pytest.mark.parametrize("t", [0.02, 0.06, 0.15, 0.4])
def test_a_bed_without_a_floor_is_refused_in_words(t):
    with pytest.raises(cs.NoInside, match="nothing would stay in it"):
        cs.Shape(*walls(t=t, floor=False), name="The bed")


@pytest.mark.parametrize("size", [(4, 2, 0.05), (0.05, 3, 2)])
def test_a_plate_is_no_tank(size):
    with pytest.raises(cs.NoInside):
        cs.Shape(*solid_box((0, 0, 0), size))


def test_a_closed_body_is_a_tank():
    assert cs.Shape(*solid_box((0, 0, 0), (3, 1, 1.5))).level == pytest.approx(4.5, rel=0.02)
    v, t = join(solid_box((0, 0, 0), (3, 1, 1.5)), solid_box((0.05, 0.05, 0.05), (2.95, 0.95, 1.45)))   # with its wall's thickness
    t = np.concatenate([t[:12], t[12:, ::-1]])
    assert cs.Shape(v, t).level == pytest.approx(2.9 * 0.9 * 1.4, rel=0.03)


@pytest.mark.parametrize("v, t", [([], []), ([(0, 0, 0)] * 3, [(0, 1, 2)]), ([(0, 0, 0), (1, 0, 0), (0, 1, math.nan)], [(0, 1, 2)])])
def test_what_is_no_shape_is_refused(v, t):
    with pytest.raises(ValueError):
        cs.Shape(v, t)


def test_a_lid_shuts_an_open_end():
    v, t = cs.bed(5.4, 2.3, 1.2).own                                           # its rear is open
    with pytest.raises(cs.NoInside):
        cs.Shape(v, t)
    gate = (np.array([(0, -1.15, 0), (0, 1.15, 0), (0, 1.15, 1.2), (0, -1.15, 1.2)]), np.array([(0, 1, 2), (0, 2, 3)]))
    assert cs.Shape(v, t, lids=[gate]).level == pytest.approx(14.9, rel=0.01)


@pytest.mark.parametrize("n", range(12))
def test_a_tank_or_a_bed_in_any_pose_never_has_a_hole(n):
    """One line of the grid that slipped between two faces made a leaning tank "open" (the independent tester, 25 Dec 2026)."""
    rng = np.random.default_rng(n)
    q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    v, t = cs.turned([(0, 1), (10, 1)]).own
    assert cs.Shape(v @ q.T, t).level == pytest.approx(31.24, rel=0.03)
    v, t = walls()
    assert cs.Shape(v @ q.T, t, up=q[:, 2]).level == pytest.approx(8.0, rel=0.03)
