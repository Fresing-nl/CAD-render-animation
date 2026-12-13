"""Task 0532c: a cable held straight by grips (tensioners) along its way – ``core.paths.solve_frames(grips=…)`` and
``solve(grips=…)`` (from the prep's prototype on ``prep/0532c-grip``). Pure NumPy, no Blender."""
import math

import numpy as np
import pytest

from fresing_render.core import paths as P

Y = np.array([0.0, 1.0, 0.0])
X = np.array([1.0, 0.0, 0.0])


def frames(F, *arrs):
    return [np.repeat(np.asarray(a, float)[None], F, axis=0) for a in arrs]


def wheel_set(ws):
    c = np.array([w.centre for w in ws], float).reshape(-1, 3)
    a = np.array([w.axis for w in ws], float).reshape(-1, 3)
    return c, a, np.array([w.radius for w in ws], float), np.array([w.side for w in ws], float)


def dist_to_circle(p, w):
    v = p - w.centre
    h = v @ w.axis
    flat = v - h * w.axis
    return math.hypot(abs(np.linalg.norm(flat) - w.radius), h)


def test_a_grip_on_a_straight_line_changes_nothing_but_adds_its_two_points():
    F = 2
    s, e = frames(F, (0.0, 0.0, 0.0), (10.0, 0.0, 0.0))
    a, b = frames(F, (4.0, 0.0, 0.0), (5.0, 0.0, 0.0))
    got = P.solve_frames(s, np.zeros((F, 0, 3)), np.zeros((F, 0, 3)), [], [], e, grips=[(0, a, b)])
    assert got["ok"].all()
    assert np.allclose(got["length"], 10.0)
    assert np.allclose(got["points"][:, :, 1:], 0.0)
    g = int(got["grip_first"][0])
    assert np.allclose(got["points"][:, g], a) and np.allclose(got["points"][:, g + 1], b)
    assert np.degrees(got["grip_kink"]).max() < 1e-6


def test_wheels_before_and_after_keep_their_numbers_and_places():
    """A sheave above the line before the grip, a chute-like wheel after: each wheel's first point lies on its circle
    and the grip's straight lies on its line."""
    ws = [P.Wheel(np.array([2.0, 0.0, 1.0]), Y, 0.5, -1),        # the cable goes over its top, turning down
          P.Wheel(np.array([9.0, 0.0, -1.0]), Y, 1.0, 1)]        # over its top again, then down
    ws[0] = P.Wheel(ws[0].centre, Y, 0.5, P._side(ws[0].centre + (0, 0, 0.5), ws[0].centre, Y, X) or 1)
    ws[1] = P.Wheel(ws[1].centre, Y, 1.0, P._side(ws[1].centre + (0, 0, 1.0), ws[1].centre, Y, X) or 1)
    F = 1
    c, ax, r, sd = wheel_set(ws)
    s, e = frames(F, (0.0, 0.0, 1.0), (11.0, 0.0, -3.0))
    a, b = frames(F, (4.0, 0.0, 0.0), (6.0, 0.0, 0.0))
    got = P.solve_frames(s, c[None], ax[None], r, sd, e, held=True, grips=[(1, a, b)])
    assert got["ok"].all(), got["problems"]
    for k, w in enumerate(ws):
        p = got["points"][0, int(got["first"][k])]
        assert dist_to_circle(p, w) < 1e-9
    g = int(got["grip_first"][0])
    assert np.allclose(got["points"][0, g], a[0]) and np.allclose(got["points"][0, g + 1], b[0])
    # the cable comes down from the sheave onto the grip's line: a kink where it comes in, none where it goes out
    # (the wheel after it lies with its top on the line)
    assert math.degrees(got["grip_kink"][0, 0, 0]) > 5.0
    assert math.degrees(got["grip_kink"][0, 0, 1]) < 1e-6
    # the same without the grip: the cable does not pass through the grip's points
    free = P.solve_frames(s, c[None], ax[None], r, sd, e, held=True)
    assert free["ok"].all()
    assert got["length"][0] > free["length"][0]


def test_two_grips_in_a_row_with_nothing_between():
    F = 3
    s, e = frames(F, (0.0, 0.0, 0.0), (20.0, 0.0, 0.0))
    g1 = frames(F, (4.0, 0.0, 0.0), (6.0, 0.0, 0.0))
    g2 = frames(F, (10.0, 0.0, 0.0), (12.0, 0.0, 0.0))
    got = P.solve_frames(s, np.zeros((F, 0, 3)), np.zeros((F, 0, 3)), [], [], e, grips=[(0, *g1), (0, *g2)])
    assert got["ok"].all()
    assert np.allclose(got["length"], 20.0)
    assert list(got["grip_first"]) == [1, 3]
    assert np.allclose(got["s"][:, -1], 20.0)
    assert (np.diff(got["s"], axis=1) >= -1e-12).all()


def test_grips_that_move_frame_by_frame():
    """The grip rides on something that moves (a tensioner on a tilting frame): its points per frame."""
    F = 4
    s, e = frames(F, (0.0, 0.0, 0.0), (10.0, 0.0, 0.0))
    lift = np.linspace(0.0, 0.3, F)
    a = np.stack([np.full(F, 4.0), np.zeros(F), lift], axis=1)
    b = np.stack([np.full(F, 6.0), np.zeros(F), lift], axis=1)
    got = P.solve_frames(s, np.zeros((F, 0, 3)), np.zeros((F, 0, 3)), [], [], e, grips=[(0, a, b)])
    g = int(got["grip_first"][0])
    assert np.allclose(got["points"][:, g, 2], lift)
    assert np.allclose(got["points"][:, g + 1, 2], lift)
    assert got["points"].shape[1] == 4                          # start, entry, exit, end on every frame


def test_a_refusal_after_the_grip_names_the_contact_by_its_number_along_the_whole_cable():
    ws = [P.Wheel(np.array([2.0, 0.0, -0.5]), Y, 0.5, 1),
          P.Wheel(np.array([8.0, 0.0, 0.0]), Y, 0.5, 1)]
    F = 1
    c, ax, r, sd = wheel_set(ws)
    s, e = frames(F, (0.0, 0.0, 0.0), (8.2, 0.0, 0.0))            # the end lies inside wheel 2's circle
    a, b = frames(F, (4.0, 0.0, 0.0), (5.0, 0.0, 0.0))
    got = P.solve_frames(s, c[None], ax[None], r, sd, e, held=True, grips=[(1, a, b)])
    assert not got["ok"][0]
    assert "contact 2" in got["problems"][0], got["problems"]
    assert int(got["bad"][0]) == 1


def test_a_roller_in_line_after_the_grip_is_lifted_as_without_grips():
    """Study 0532 F2 on the outlet side: the tensioner's own outlet roller lies with its top on the grip's line."""
    rr = 0.16
    w = P.Wheel(np.array([8.0, 0.0, -rr]), Y, rr, P._side(np.array([8.0, 0.0, 0.0]), np.array([8.0, 0.0, -rr]), Y, X) or 1)
    F = 1
    c, ax, r, sd = wheel_set([w])
    s, e = frames(F, (0.0, 0.0, 0.0), (12.0, 0.0, 0.0))
    a, b = frames(F, (4.0, 0.0, 0.0), (6.0, 0.0, 0.0))
    got = P.solve_frames(s, c[None], ax[None], r, sd, e, held=True, wraps0=[0.0], grips=[(0, a, b)])
    assert got["ok"].all(), got["problems"]
    assert np.allclose(got["points"][0, :, 2], 0.0, atol=1e-9)


def test_grips_out_of_order_are_refused():
    F = 1
    s, e = frames(F, (0.0, 0.0, 0.0), (10.0, 0.0, 0.0))
    a, b = frames(F, (4.0, 0.0, 0.0), (5.0, 0.0, 0.0))
    with pytest.raises(ValueError):
        P.solve_frames(s, np.zeros((F, 0, 3)), np.zeros((F, 0, 3)), [], [], e, grips=[(1, a, b)])


def test_one_frame_solve_with_a_grip_matches_solve_frames():
    """``solve`` (a drawn route) and ``solve_frames`` give the same path through a grip."""
    ws = [P.Wheel(np.array([2.0, 0.0, 1.0]), Y, 0.5, 0), P.Wheel(np.array([9.0, 0.0, -1.0]), Y, 1.0, 0)]
    ws = [P.Wheel(w.centre, Y, w.radius, P._side(w.centre + (0, 0, w.radius), w.centre, Y, X) or 1) for w in ws]
    start, end = np.array([0.0, 0.0, 1.0]), np.array([11.0, 0.0, -3.0])
    a, b = np.array([4.0, 0.0, 0.0]), np.array([6.0, 0.0, 0.0])
    one = P.solve(start, ws, end, held=True, grips=[(1, a, b)])
    assert one.ok, one.problem
    c, ax, r, sd = wheel_set(ws)
    many = P.solve_frames(start[None], c[None], ax[None], r, sd, end[None], held=True, grips=[(1, a[None], b[None])])
    assert one.points.shape == many["points"][0].shape
    assert np.allclose(one.points, many["points"][0])
    assert np.allclose(one.s, many["s"][0])
    assert list(one.first) == list(many["first"])
    assert list(one.grip_first) == list(many["grip_first"])
    assert np.allclose(one.grip_kink, many["grip_kink"][0])
    g = int(one.grip_first[0])
    assert np.allclose(one.points[g], a) and np.allclose(one.points[g + 1], b)


def test_one_frame_solve_lifts_a_roller_in_line_after_the_grip():
    """``lift_near`` works per section: the tensioner's outlet roller lies with its top on the grip's line."""
    rr = 0.16
    centre = np.array([8.0, 0.0, -rr - 0.001])            # its top a hair below the line: lifted, not refused
    w = P.Wheel(centre, Y, rr, P._side(np.array([8.0, 0.0, 0.0]), centre, Y, X) or 1)
    got = P.solve(np.zeros(3), [w], np.array([12.0, 0.0, 0.0]), held=True, lift_near=True,
                  grips=[(0, np.array([4.0, 0.0, 0.0]), np.array([6.0, 0.0, 0.0]))])
    assert got.ok, got.problem
    assert list(got.lifted) == [0]
    assert np.allclose(got.points[:, 2], 0.0, atol=1e-9)


def test_one_frame_refusal_names_the_grip_and_the_contact_number():
    ws = [P.Wheel(np.array([2.0, 0.0, -0.5]), Y, 0.5, 1), P.Wheel(np.array([8.0, 0.0, 0.0]), Y, 0.5, 1)]
    got = P.solve(np.zeros(3), ws, np.array([8.2, 0.0, 0.0]), held=True,
                  grips=[(1, np.array([4.0, 0.0, 0.0]), np.array([5.0, 0.0, 0.0]))])
    assert not got.ok
    assert "contact 2" in got.problem and got.bad == 1
    bad = P.solve(np.zeros(3), ws, np.array([12.0, 0.0, 0.0]), grips=[(3, np.zeros(3), np.ones(3))])
    assert not bad.ok and "grips" in bad.problem
