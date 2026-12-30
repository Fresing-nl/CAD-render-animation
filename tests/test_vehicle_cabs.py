"""Task 0883b: truck cabs – sizes beside the real one's, steps in depth, levels, the place where it meets the frame, the cab moved on its springs and tilted."""
import functools
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit
from fresing_render.core.vehicles.kit import triangles

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import cab_measure  # noqa: E402

ALL = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]
KINDS = list(cab_kit.cabs())


@functools.lru_cache(None)
def cab(kind, size="", level="close"):
    return cab_kit.cab(kind, size, level)


def box(parts, *names):
    V = np.concatenate([p.V for p in parts if not names or p.name.startswith(names)])
    return V.min(0), V.max(0)


def seam_of(kind, size):
    """What the frame is told of this cab: where it ends, how high it is."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_frame as F
    sp, _said = V.change_said(V.new("truck", design="truck_" + kind, dirt=0.0, seed=3), cab={"sleeper_low": "sleeper"}.get(size, size))
    return F.FRAME.layout(sp).seam


def test_types_are_found_by_themselves():
    assert {"long_round", "site", "electric", "old_bonnet"} <= set(KINDS)
    with pytest.raises(ValueError, match="no size"):
        cab_kit.cab("site", "enormous")
    with pytest.raises(ValueError, match="no level"):
        cab_kit.cab("site", "day", "best")


@pytest.mark.parametrize("kind,size", ALL)
def test_close_up(kind, size):
    """Within its triangles and the legal width, sound numbers, ahead of its back wall, over the frame."""
    m = cab(kind, size)
    assert triangles(m.parts) <= cab_kit.CLOSE
    for p in m.parts:
        assert len(p.T) and np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
        assert p.T.max() < len(p.V), p.name
    assert m.width <= 2.55
    lo, hi = box([p for p in m.parts if "MIRROR" not in p.name])
    assert hi[0] <= seam_of(kind, size).front + .05 and lo[2] > .15 and np.abs([lo[1], hi[1]]).max() <= 1.275 + 1e-3
    for n in ("roof_front", "roof_rear", "over_screen", "bumper", "grille", "door_left", "door_right", "back_wall"):
        at, aim = m.mounts[n]
        assert abs(np.linalg.norm(aim) - 1) < 1e-3
    assert m.mounts["back_wall"][1] == (-1.0, 0.0, 0.0) and abs(m.mounts["back_wall"][0][0] - m.back) < .06
    for p in m.cab:                                                                  # the cab leaves room for the rails, 0.86 m over both, up to its underside
        if p.name in ("CAB", "FRONT WALL", "JOINT BACK", "INNER SHELL", "CAB DOOR"):
            q = p.V[(np.abs(p.V[:, 1]) < .55) & (p.V[:, 0] < 1.25)]
            assert not len(q) or q[:, 2].min() > m.under - .06, p.name


@pytest.mark.parametrize("kind", KINDS)
def test_a_block_does_not_fold_over_itself(kind, monkeypatch):
    """A corner that folds shows as a black slit: every triangle of every body looks the way its surface does."""
    seen, init = [], cab_kit.Shell.__init__

    def look(self, c, body, *a, **k):
        init(self, c, body, *a, **k)
        V, T = self.S.Vm, self.S.Tm
        n, at, e = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), V[T].mean(1), 1e-3
        g = np.stack([body.field(at + np.eye(3)[i] * e) - body.field(at - np.eye(3)[i] * e) for i in range(3)], 1)
        seen.append(int((np.einsum("ij,ij->i", n, g) < 0).sum()))
    monkeypatch.setattr(cab_kit.Shell, "__init__", look)
    cab_kit.cab(kind, "", "close")
    assert len(seen) >= 3 and not any(seen), seen


# the real one is from before UN R48 let a dipped lamp end 1.20 m over the road at most, and every vehicle of the app keeps to that: ours stands lower
BY_LAW = {("old_bonnet", "Lamp: middle over the road"): (-65, 0)}


@pytest.mark.parametrize("kind", [*KINDS, "electric/low_entry"])
def test_as_large_as_the_real_one(kind):
    """Task 0883b, step 2: every measured size within 30 mm; and every step in depth is there, the piece in front in front."""
    sizes, steps = cab_measure.tables(kind)
    may = lambda r: BY_LAW.get((kind, r[0]), (-30, 30))                                # noqa: E731
    assert not [r for r in sizes if not may(r)[0] <= r[3] <= may(r)[1]]
    assert not [r for r in steps if r[2] is None or r[2] < 8]


@pytest.mark.parametrize("level,most", [("near", cab_kit.NEAR), ("light", cab_kit.LIGHT), ("distant", cab_kit.DISTANT)])
@pytest.mark.parametrize("kind", KINDS)
def test_levels_are_the_same_cab(kind, level, most):
    a = cab(kind)
    if a:
        b = cab(kind, "", level)
        assert triangles(b.parts) <= most
        assert {q.name for q in b.lamps} == {q.name for q in a.lamps}
        assert set(b.mounts) == set(a.mounts) and b.pivot == a.pivot and b.travel == a.travel
        keep = lambda m: [p for p in m.parts if not any(w in p.name for w in ("ANTENNA", "MIRROR", "GUARD", "TOW"))]
        for u, v in zip(box(keep(a)), box(keep(b))):
            assert np.abs(u - v).max() < (.09 if level == "distant" else .06), (level, u, v)


@pytest.mark.parametrize("kind", KINDS)
def test_it_is_a_part_of_the_truck(kind):
    from fresing_render.core.vehicles import truck_frame as F
    c, m = cab_kit.cabs()[kind], F.module("cab", kind)
    assert m.offered and len(m.sizes) == len(c.sizes)


@pytest.mark.parametrize("kind", KINDS)
def test_it_moves_on_its_springs(kind):
    """The cab goes, bumper and steps stay, springs and dampers reach from the frame to the cab; tilted it clears the bumper's way and the lock lets go."""
    m = cab(kind)
    down, up = m.travel["up"]
    rear = "CAB REAR SPRING" if m.tilt else "CAB REAR MOUNT"                          # behind a bonnet it stands on rubber blocks and does not tilt
    rest = {p.name: box(m.parts, p.name) for p in m.fixed + m.cab}
    for h in (down, up):
        got = m.posed(up=h)
        assert abs(box(got, "CAB DOOR")[0][2] - rest["CAB DOOR"][0][2] - h) < 1e-6
        assert np.allclose(box(got, "BUMPER")[0], rest["BUMPER"][0])
        s0, s1 = box(m.ties, rear), box(got, rear)
        assert abs(s1[0][2] - s0[0][2]) < 1e-6 and abs(s1[1][2] - s0[1][2] - h) < .004
    names = {k.name for k in m.links}
    assert ({"CAB REAR SPRING", "CAB FRONT SPRING", "CAB REAR DAMPER", "CAB FRONT DAMPER", "CAB LOCK", "CAB TILT CYLINDER", "CAB LOOM"} if m.tilt else {"CAB REAR MOUNT", "CAB FRONT MOUNT"}) <= names
    for pose in ({"nod": m.travel["nod"]}, {"lean": m.travel["lean"]}, {"tilt": 1.0, "hatch": 1.0}):
        for p in m.posed(**pose):
            assert np.isfinite(p.V).all(), (pose, p.name)
    if not m.tilt:                                                                    # its bonnet opens instead, and nothing else goes along
        got = m.posed(hatch=1.0)
        assert box(got, "BONNET LID")[1][2] > rest["BONNET LID"][1][2] + .8
        assert np.allclose(box(got, "CAB DOOR"), rest["CAB DOOR"]) and np.allclose(box(got, "WING"), rest["WING"])
        return
    back = box(m.posed(tilt=1.0, hatch=1.0), "CAB DOOR")
    way = max(b[1][2] for n, b in rest.items() if n.startswith("BUMPER"))             # (the town cab's door hangs higher than the others' and is clear of it with less)
    assert back[0][2] > min(rest["CAB DOOR"][0][2] + .15, way + .12) and back[1][0] > rest["CAB DOOR"][1][0] + .5


@pytest.mark.parametrize("kind", KINDS)
def test_the_wheel_has_its_room(kind):
    """The front wheel stands and turns 5 cm up and down without touching anything of the cab."""
    c, m = cab_kit.cabs()[kind], cab(kind)
    for p in m.cab + m.fixed:
        q = p.V[(np.abs(p.V[:, 1]) > .87) & (np.abs(p.V[:, 1]) < 1.215)]
        assert not len(q) or np.hypot(q[:, 0], q[:, 2] - c.axle).min() > c.tyre + .03, p.name


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_of_the_cab_goes_through_the_frames_parts(kind):
    """On its springs at every end of its travel, and tilted: the large pieces of the cab stay clear of bumper, lamps and steps."""
    from mathutils.bvhtree import BVHTree
    m = cab(kind)
    big, still = ("CAB DOOR", "CAB", "FRONT WALL", "HATCH", "DOOR TRIM", "ARCH FLARE", "CORNER VANE"), ("BUMPER", "HEAD LAMP COVER", "INTAKE FRAME", "STEP", "LOWER LIP", "WHEEL HOUSE", "ARCH REAR", "ARCH FRONT", "AIR PIPE", "AIR BELLOWS")
    tree = lambda p: BVHTree.FromPolygons(p.V.tolist(), p.T.tolist())
    there = [(p.name, tree(p)) for p in m.fixed if p.name.startswith(still)]
    down, up = m.travel["up"]
    for pose in ({}, {"up": down}, {"up": up}, {"nod": m.travel["nod"]}, {"lean": m.travel["lean"]}, {"hatch": 1.0}, {"tilt": .15, "hatch": 1.0}, {"tilt": .5, "hatch": 1.0}, {"tilt": 1.0, "hatch": 1.0}):
        for p in m.posed(**pose)[:len(m.cab)]:
            if p.name in big:
                t = tree(p)
                assert not [n for n, b in there if t.overlap(b)], (pose, p.name)
