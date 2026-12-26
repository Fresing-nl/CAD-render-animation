"""Task 0532c: a tensioner's grip without Blender (``core/grip.py``): straight runs of a loop table, two runs that face
each other, the cable's middle and line through the grip, how far the pads close, whether a cable passes through,
the tension steps."""
import math

import numpy as np
import pytest

from fresing_render.core import grip as G


def oval(z0: float, length: float = 1.0, r: float = 0.2, n_arc: int = 40, step: float = 0.01, up: bool = True):
    """A loop table (A, X, Z) of a stadium in the x-z plane: two straight runs of ``length`` joined by half circles of
    radius ``r`` (the pin line). The loop runs anticlockwise seen from -y (Z points out of the loop)."""
    pts, tans = [], []
    xs = np.arange(0.0, length, step)
    for x in xs:                                        # bottom run, along +x
        pts.append((x, 0.0, z0 - r)), tans.append((1.0, 0.0, 0.0))
    for k in range(n_arc):                              # right end, up
        a = -math.pi / 2 + math.pi * k / n_arc
        pts.append((length + r * math.cos(a), 0.0, z0 + r * math.sin(a))), tans.append((-math.sin(a), 0.0, math.cos(a)))
    for x in xs:                                        # top run, along -x
        pts.append((length - x, 0.0, z0 + r)), tans.append((-1.0, 0.0, 0.0))
    for k in range(n_arc):                              # left end, down
        a = math.pi / 2 + math.pi * k / n_arc
        pts.append((r * math.cos(a), 0.0, z0 + r * math.sin(a))), tans.append((-math.sin(a), 0.0, math.cos(a)))
    A, X = np.array(pts), np.array(tans)
    centre = np.array([length / 2, 0.0, z0])
    Z = np.cross(X, np.array([0.0, 1.0, 0.0]))          # out of the loop (anticlockwise seen from -y)
    Z = Z * np.sign(np.einsum("ij,ij->i", Z, A - centre))[:, None]
    return A, X, Z


def test_straight_runs_of_a_stadium():
    A, X, Z = oval(0.0)
    runs = G.straight_runs(A, X)
    assert len(runs) == 2
    for idx in runs:
        assert len(idx) >= 90
        assert np.allclose(np.diff(A[idx][:, 2]), 0.0)


def test_two_tracks_facing_each_other_make_a_grip():
    """Bottom track (pin line top run at z 0.1 + pad 0.05 → faces at 0.15), top track above it (its bottom run at
    z 0.4 - pad 0.05 → faces at 0.35): gap 0.2."""
    Ab, Xb, Zb = oval(-0.1)
    At, Xt, Zt = oval(0.6, length=0.8)
    At = At + np.array([0.1, 0.0, 0.0])
    rb = G.runs_of("bottom", Ab, Xb, Zb, 0.05)
    rt = G.runs_of("top", At, Xt, Zt, 0.05)
    g = G.best_grip(rb, rt)
    assert g is not None
    assert g.a == "bottom" and g.b == "top"
    assert abs(g.gap - 0.2) < 1e-9
    assert abs(g.length - 0.8) < 0.011                          # the overlap (the top track is shorter)
    assert np.allclose(g.normal, (0.0, 0.0, 1.0))
    assert abs(g.face_a[2] - 0.15) < 1e-9 and abs(g.face_b[2] - 0.35) < 1e-9
    assert abs(g.face_a[0] - 0.5) < 0.011
    # the bottom track's upper run runs along -x, the top track's lower run along +x
    assert g.sign_b == -1.0
    # the reverse pair gives the same grip seen from the top
    h = G.best_grip(rt, rb)
    assert h is not None and abs(h.gap - g.gap) < 1e-12 and np.allclose(h.normal, -g.normal)


def test_runs_that_do_not_face_each_other_make_no_grip():
    Ab, Xb, Zb = oval(-0.1)
    rb = G.runs_of("b", Ab, Xb, Zb, 0.05)
    far = G.runs_of("far", *oval(5.0), 0.05)                    # 4.6 m away: no grip
    assert G.best_grip(rb, far) is None
    turned = [G.Run("t", r.points, r.normal, np.array([0.0, 1.0, 0.0])) for r in G.runs_of("t", *oval(0.6), 0.05)]
    assert G.best_grip(rb, turned) is None                      # across it
    beside = [G.Run("s", r.points + np.array([0.0, 0.5, 0.0]), r.normal, r.direction)
              for r in G.runs_of("s", *oval(0.6), 0.05)]
    assert G.best_grip(rb, beside) is None                      # 0.5 m beside it
    ahead = [G.Run("h", r.points + np.array([3.0, 0.0, 0.0]), r.normal, r.direction)
             for r in G.runs_of("h", *oval(0.6), 0.05)]
    assert G.best_grip(rb, ahead) is None                       # no overlap along the line


def test_the_cable_middle_and_line_by_which_side_closes():
    g = G.Grip("a", "b", np.array([0.5, 0.0, 0.15]), np.array([0.5, 0.0, 0.35]), np.array([0.0, 0.0, 1.0]),
               np.array([1.0, 0.0, 0.0]), 0.2, 0.8)
    assert np.allclose(G.middle(g, 0.1, "b"), (0.5, 0.0, 0.20))
    assert np.allclose(G.middle(g, 0.1, "a"), (0.5, 0.0, 0.30))
    assert np.allclose(G.middle(g, 0.1, "both"), (0.5, 0.0, 0.25))
    a, b = G.line(g, 0.1, "b")
    assert np.allclose(a, (0.1, 0.0, 0.2)) and np.allclose(b, (0.9, 0.0, 0.2))
    a, b = G.line(g, 0.1, "b", forward=(-1.0, 0.0, 0.0))        # the cable runs the other way: entry at +x
    assert np.allclose(a, (0.9, 0.0, 0.2)) and np.allclose(b, (0.1, 0.0, 0.2))
    assert G.closing(g, 0.12, "b") == pytest.approx({"a": 0.0, "b": 0.08})
    assert G.closing(g, 0.12, "both") == pytest.approx({"a": 0.04, "b": 0.04})
    assert G.closing(g, 0.25, "a")["a"] == pytest.approx(-0.05)        # a cable wider than the gap opens it


def test_a_cable_through_the_grip_is_found_one_beside_it_is_not():
    g = G.Grip("a", "b", np.array([0.5, 0.0, 0.15]), np.array([0.5, 0.0, 0.35]), np.array([0.0, 0.0, 1.0]),
               np.array([1.0, 0.0, 0.0]), 0.2, 0.8)
    xs = np.linspace(-2.0, 3.0, 51)
    through = np.stack([xs, np.zeros_like(xs), np.full_like(xs, 0.2)], axis=1)
    k = G.passes(g, through, 0.1)
    assert k >= 0 and abs(np.interp(k, np.arange(len(xs)), xs) - 0.5) <= 1e-9
    two = np.array([[-2.0, 0.0, 0.2], [3.0, 0.0, 0.2]])        # a long straight: two points only (task 0532c)
    assert G.passes(g, two, 0.1) == pytest.approx(0.5)
    under = through - np.array([0.0, 0.0, 0.7])                 # 0.55 m below the bottom pads
    assert G.passes(g, under, 0.1) == -1
    near = through - np.array([0.0, 0.0, 0.3])                  # its skin 0.2 m below the bottom pads: within reach
    assert G.passes(g, near, 0.1) >= 0
    slanted = np.stack([xs, np.zeros_like(xs), 0.2 + 0.2 * (xs - 0.5)], axis=1)    # 11° off the line
    assert G.passes(g, slanted, 0.1) == -1


def test_tension_steps_even_from_the_back_tension_to_the_top():
    def flat(steps):
        return [x for row in steps for x in row]
    assert flat(G.tension_steps(6.12, 2.0, 2)) == pytest.approx([2.0, 4.06, 2.06, 4.06, 6.12, 2.06])
    assert flat(G.tension_steps(6.0, 2.0, 1)) == pytest.approx([2.0, 6.0, 4.0])
    assert flat(G.tension_steps(1.0, 2.0, 2)) == pytest.approx([1.0, 1.0, 0.0, 1.0, 1.0, 0.0])
    assert G.tension_steps(5.0, 2.0, 0) == []
