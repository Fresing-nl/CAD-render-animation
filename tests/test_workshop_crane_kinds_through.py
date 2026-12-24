"""Task 0626a: no part of a jib or gantry crane runs through another over the whole travel – 200 random cranes of every
kind (``test_workshop_crane_kinds.cranes``). A file of its own: it is the longest of these checks."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")                                       # (mathutils' BVH trees)
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane_kinds as wk  # noqa: E402
from test_workshop_crane_kinds import KINDS, cranes, first, moved, second, solid  # noqa: E402


class Body:
    """Pieces as one mesh with ONE search tree, in its own coordinates."""

    def __init__(self, pieces):
        self.v, self.t = solid(pieces)
        if len(self.t):
            c = self.v[self.t]
            self.lo, self.hi = c.min(axis=1), c.max(axis=1)
            self.box = np.array(np.meshgrid(*zip(self.lo.min(axis=0), self.hi.max(axis=0)))).reshape(3, -1).T
            self.tree = tree(self.v, self.t)

    def at(self, m):
        return (self, np.asarray(m, dtype=float)) if len(self.t) else None

    def near(self, corners):
        """Its triangles whose box reaches the box round these points."""
        lo, hi = corners.min(axis=0) - 1e-5, corners.max(axis=0) + 1e-5
        return self.t[((self.lo <= hi) & (self.hi >= lo)).all(axis=1)]


def tree(v, t):
    used, t = np.unique(t, return_inverse=True)
    return BVHTree.FromPolygons(v[used].tolist(), t.reshape(-1, 3).tolist(), epsilon=0.0)


def cuts(a, b):
    """How many triangle pairs of two bodies at their places cut each other (a wheel stands 0.4 mm over its rail: 0). The
    trees are made once a crane: of the body with fewer triangles near the other one those go into the other's coordinates."""
    if a is None or b is None:
        return 0
    (A, ma), (B, mb) = a, b
    to_a = np.linalg.inv(ma) @ mb                                # B's coordinates -> A's
    to_b = np.linalg.inv(to_a)
    ta, tb = A.near(moved(B.box, to_a)), B.near(moved(A.box, to_b))
    if not len(ta) or not len(tb):
        return 0
    if len(tb) <= len(ta):
        return len(A.tree.overlap(tree(moved(B.v, to_a), tb)))
    return len(B.tree.overlap(tree(moved(A.v, to_b), ta)))


def between_the_legs(c, t):
    """Whether the hook at this trolley value is clear of the legs' and sills' own width."""
    s = wc.sizes(c)
    r, half = wk._block_half(s), c.span / 2.0
    return abs(t) <= half - s.inner - r or abs(t) >= half + s.inner + r


def through(c, n=9):
    """[(what, where)]: the moving groups that cut another one, at places along the whole travel."""
    ps = wc.parts(c)
    s = wc.sizes(c)
    (b0, b1), (t0, t1), (_h0, h1) = (s.limits[k] for k in ("bridge", "trolley", "hoist"))
    one = np.eye(4)
    still = [("runway", Body(ps.get("runway", [])).at(one)), ("remote", Body(ps.get("remote", [])).at(one))]
    arm = Body(ps["bridge"] + ps.get("pendant", []))
    car, hook = Body(ps["trolley"]), Body(ps["hook"])
    a0, bad = arm.at(one), []
    jib = c.kind in wk.JIBS
    if cuts(hook.at(one), car.at(one)):
        bad.append(("hook in trolley",))
    for t in np.linspace(t0, t1, 5):
        T2 = second(c, t)
        if cuts(car.at(T2), a0):
            bad.append(("trolley in bridge", t))
        low = h1 if jib or between_the_legs(c, t) else max(0.0, min(h1, s.hook_high - wc.hook_clear(c)))
        for h in (0.0, low):
            if cuts(hook.at(T2 @ wc.T(0.0, 0.0, -h)), a0):
                bad.append(("hook in bridge", t, h))
    if wc.hook_clear(c):                                         # over the sill, from one end to the other
        up = wc.T(0.0, 0.0, -max(0.0, min(h1, s.hook_high - wc.hook_clear(c))))
        for t in np.linspace(t0, t1, 24):
            if cuts(hook.at(second(c, t) @ up), a0):
                bad.append(("hook over the sill", t))
    for b in np.linspace(b0, b1, n if jib else 3):
        B = first(c, b)
        moving = [("bridge", arm.at(B))]
        for t in (t0, t1):
            M = B @ second(c, t)
            moving += [("trolley", car.at(M))] + [("hook", hook.at(M @ wc.T(0.0, 0.0, -h))) for h in (0.0, 0.5 * h1, h1)]
        for what, tree in moving:
            for name, other in still:
                if cuts(tree, other):
                    bad.append((f"{what} in {name}", b))
    return bad


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("part", range(4))
def test_no_part_runs_through_another(kind, part):
    """200 random cranes of every kind (50 a piece): the arm or gantry, the trolley and the hook at both limits and
    between them, against the parts that stand still and against each other."""
    for c in cranes(kind, 200, 2)[part::4]:
        assert through(c) == [], c
