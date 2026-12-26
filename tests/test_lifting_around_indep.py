"""Task 0852l, the independent tester's keepers: the clearance against distances worked out here from scratch.

``_gap`` is the exact distance from the moving parts' triangles to a (turned) box by branch and bound; nothing of the
app's distance code is used. The second half holds the faults the tester found ("FAULT" in the docstring): each failed
until it was mended in the same task."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Euler  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_zones_app as ZA  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402

registered = ZA.registered
QUADS = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
SIZE, AT = (1.0, 2.0, 2.0), (-3.5, 0.0, 1.7)               # a box about 1 m beside the hanging skid


class Lift:
    def __init__(self):
        self.BL, self.RG, self.LP, self.LZ = ZA._mods()
        self.sc, self.c, self.ld = ZA._skid_on_at40()
        self.made = []
        self.sc.fresing.background = "SKY"
        for o in self.sc.objects:                          # the test model's own container and tank: out of the way
            if o.type == "MESH" and o.name.startswith(("CONTAINER", "PALLET", "IBC", "DOOR LEAF", "CORNER CAST")):
                o.hide_set(True)
        self.pose = dict(self.BL.values(self.sc, self.c))
        self.up()

    def up(self):
        bpy.context.view_layer.update()

    def link(self, ob):
        self.sc.collection.objects.link(ob)
        self.made.append(ob)
        self.up()
        return ob

    def mesh(self, name, verts, faces):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        return bpy.data.objects.new(name, me)

    def box(self, size=SIZE, at=AT, turn=(0.0, 0.0, 0.0), name="CONTAINER T", link=True):
        h = np.asarray(size, float) / 2.0
        ob = self.mesh(name, [(x, y, z) for x in (-h[0], h[0]) for y in (-h[1], h[1]) for z in (-h[2], h[2])], QUADS)
        ob.location, ob.rotation_euler = at, turn
        return self.link(ob) if link else ob

    def ground(self, fn, n=201, half=30.0):
        g = np.linspace(-half, half, n)
        ob = self.mesh("FR terrain indep", [(x, y, fn(x, y)) for y in g for x in g],
                       [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1)
                        for i in range(n - 1)])
        ob["fr_terrain_tile"] = 1
        return self.link(ob)

    def tris(self, kinds=("crane", "load", "rigging")):
        out = []
        for ob, kind, _j in self.LZ.moving_objects(self.sc, self.c, self.ld):
            if kind in kinds:
                ob.data.calc_loop_triangles()
                M = np.array(ob.matrix_world)
                v = np.array([x.co for x in ob.data.vertices]) @ M[:3, :3].T + M[:3, 3]
                out.append(v[np.array([t.vertices for t in ob.data.loop_triangles])])
        return np.concatenate(out)

    def clr(self):
        return self.LZ.clearance_for(self.sc, self.c, self.ld)

    def near(self, values=None):
        return self.clr().nearest(values or self.BL.values(self.sc, self.c))

    def move(self, values):
        self.BL.set_values(self.sc, self.c, values)
        self.up()
        self.up()

    def clean(self):
        from fresing_render.blender import animation
        if animation.has_keys(self.sc):
            animation.clear_keys(self.sc)
        for ob in self.made:
            bpy.data.objects.remove(ob)
        self.made = []
        for col in list(self.sc.collection.children):
            if col.name.startswith("Indep"):
                bpy.data.collections.remove(col)
        self.sc.fresing.background = "SKY"
        self.move(self.pose)
        self.LZ.forget()
        self.LP.forget()


@pytest.fixture(scope="module")
def _lift(registered):
    return Lift()


@pytest.fixture
def lift(_lift):
    yield _lift
    _lift.clean()


def _gap(tris, size, at, turn=(0.0, 0.0, 0.0), tol=5e-4) -> float:
    """The smallest distance (to ``tol``) from triangles to a turned box, 0 inside: triangles halved while the middle's
    distance less their radius can still beat the best."""
    h = np.asarray(size, float) / 2.0
    t = ((tris.reshape(-1, 3) - np.asarray(at, float)) @ np.array(Euler(turn).to_matrix())).reshape(-1, 3, 3)

    def far(p):
        return np.linalg.norm(np.maximum(0.0, np.abs(p) - h), axis=-1)
    best = np.inf
    while len(t):
        mid = t.mean(axis=1)
        r = np.linalg.norm(t - mid[:, None], axis=2).max(axis=1)
        d = far(mid)
        best = min(best, float(d.min()), float(far(t).min()))
        t = t[d - r < best - tol]
        if best <= 0.0 or not len(t):
            break
        k = np.linalg.norm(t - np.roll(t, -1, axis=1), axis=2).argmax(axis=1)
        i = np.arange(len(t))
        a, b, c = t[i, k], t[i, (k + 1) % 3], t[i, (k + 2) % 3]
        m = (a + b) / 2.0
        t = np.concatenate([np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return best


# ---------------------------------------------------------------------------------------------------------------------
# what holds

@pytest.mark.parametrize("background, seed", [("SKY", 101), ("QUAY", 102), ("DECK", 103)])
def test_random_containers_against_the_exact_distance(lift, background, seed):
    rng = np.random.default_rng(seed)
    lift.sc.fresing.background = background
    lift.up()
    base = lift.near().distance
    tris = lift.tris()
    bottom = float(lift.tris(("load",))[..., 2].min())
    seen = 0
    for i in range(8):
        size = rng.uniform((1, 1, 1), (6, 2.5, 2.9))
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, 8)
        at = (1 + r * math.cos(a), 3 + r * math.sin(a), size[2] / 2 + (rng.uniform(0, 9) if i % 2 else 0.0))
        turn = (*(rng.uniform(-0.5, 0.5, 2) if i % 3 == 0 else (0.0, 0.0)), rng.uniform(0, 6.28))
        if i % 2 == 0 and -0.12 < size[2] - bottom < 0.06:         # just under the load: a test of its own below
            continue
        ob = lift.box(size, at, turn, f"CONTAINER R{i}")
        truth, n = _gap(tris, size, at, turn), lift.near()
        want = min(truth, base)
        slack = 0.035 if n.spacing < 0.051 else 0.6 * n.spacing + 0.005
        if want < 4.4:
            assert want - 0.006 <= n.distance <= want + slack, (i, size, at, turn, truth, n)
            if truth < base - 0.2:
                assert n.obstacle == ob.name, (i, truth, base, n)
                seen += 1
        lift.made.remove(ob)
        bpy.data.objects.remove(ob)
        lift.up()
    assert seen >= 2


def test_the_floor_under_the_load_does_not_count_what_stands_on_it_does(lift):
    bottom = float(lift.tris(("load",))[..., 2].min())
    free = lift.near().distance
    lift.box((12, 9, 0.4), (0, -3, bottom - 0.2), name="PLATFORM")
    assert lift.near().distance == pytest.approx(free, abs=1e-3)
    size, at = (1, 2, 2), (-3.5, 0, bottom + 1.0)
    lift.box(size, at, name="CARGO")
    n = lift.near()
    assert n.obstacle == "CARGO" and n.distance == pytest.approx(_gap(lift.tris(), size, at), abs=0.036)
    lift.box((1.0, 1.0, 1.0), (-2.4, 0, bottom + 0.6), name="AGAINST IT")          # touching the load at the pick
    n = lift.near()
    assert n.obstacle == "AGAINST IT" and n.distance <= 0.6 * n.spacing      # touching: 0, or the points' spacing


def test_a_platform_the_load_hangs_above_or_sticks_in_counts(lift):
    bottom = float(lift.tris(("load",))[..., 2].min())
    ob = lift.box((12, 9, 0.4), (0, -3, bottom - 1.2), name="PLATFORM")
    assert lift.near().distance == pytest.approx(1.0, abs=0.01)
    ob.location.z += 1.2
    lift.up()
    assert lift.near().distance == 0.0


def test_moved_or_hidden_by_the_eye_is_seen_at_once(lift):
    ob = lift.box()
    a = lift.near().distance
    ob.location.x -= 0.5
    lift.up()
    assert lift.near().distance == pytest.approx(a + 0.5, abs=0.005)
    ob.hide_set(True)
    lift.up()
    assert lift.near().obstacle != ob.name


# ---------------------------------------------------------------------------------------------------------------------
# FAULTS found by the independent tester

def test_what_stands_by_the_far_end_of_the_path_is_read(lift):
    """FAULT (never green for something not looked at): obstacles are read only within the reach of the parts' boxes at the
    joints' ZERO (boom telescoped in): ``_Read``: ``reach``. With the boom run out a container 0.85 m from the lift is
    not read – along the path and at the pose shown – and nothing says so."""
    at = (-7.6, -15.0, 1.0)
    assert lift.LP.propose(lift.sc, point=(-4.0, -12.5, 0.0)).ok
    lift.box((2, 2, 2), at, name="FAR CONTAINER")
    out = lift.LP.check(lift.sc)
    lift.sc.frame_set(757)
    lift.up()
    truth = _gap(lift.tris(("load", "rigging")), (2, 2, 2), at)
    assert truth < 1.5, truth
    row = next(r for r in out["rows"] if r["id"] == "CLR")
    assert "FAR CONTAINER" in row["words"] and row["status"] == core.RED, row


def test_a_container_the_load_stood_on_counts_when_the_load_goes_into_it(lift):
    """FAULT: anything up to 3 m past the load is a "small thing it stands on" and is left out for the load for the WHOLE
    lift. Picked off a 6 x 2.4 m container and lowered 1 m into it: the load is not reported."""
    bottom = float(lift.tris(("load",))[..., 2].min())
    size, at = (6.0, 2.4, bottom), (0.0, 0.0, bottom / 2)
    lift.box(size, at, name="CONTAINER 20")
    clr = lift.clr()                                                                 # worked out at the pick
    v = dict(lift.pose, Slew=lift.pose["Slew"] + 8.0, Hoist=lift.pose["Hoist"] + 1000.0)
    row = clr.row(v)
    lift.move(v)
    assert _gap(lift.tris(("load",)), size, at) == 0.0
    assert row.status == core.RED, row.words


def test_a_load_hanging_just_above_a_container_does_not_stand_on_it(lift):
    """FAULT: a top up to 10 cm under the load counts as carrying it (``stands``: ``level - DEEP <= z``; standing on is
    ``TOUCH`` 5 cm): a container 8.5 cm under a HANGING load, half beside it, is left out for the load and its slings."""
    bottom = float(lift.tris(("load",))[..., 2].min())
    size, at = (6.0, 2.4, bottom - 0.085), (-3.9, 0.0, (bottom - 0.085) / 2)
    lift.box(size, at)
    truth, n = _gap(lift.tris(), size, at), lift.near()
    assert 0.08 < truth < 0.3 and n.distance == pytest.approx(truth, abs=0.06), (truth, n)


def test_the_side_of_higher_ground_counts_after_a_pick_on_it(lift):
    """FAULT: ``carriers._two`` widens the slack by the difference between the crane's ground and where the load stands: a
    load 0.9 m deep in the side of the bank it was picked from (or is set down on) is green, "nothing within 4.47 m"."""
    bottom = float(lift.tris(("load",))[..., 2].min())
    lift.ground(lambda x, y: bottom if abs(x) < 2.6 and abs(y) < 1.6 else 0.0)
    clr = lift.clr()
    v = dict(lift.pose, Slew=lift.pose["Slew"] + 25.0, Hoist=lift.pose["Hoist"] + 900.0)
    row = clr.row(v)
    lift.move(v)
    assert _gap(lift.tris(("load",)), (5.0, 3.0, bottom), (0.0, 0.0, bottom / 2)) == 0.0
    assert row.status == core.RED, row.words


def test_sloping_ground_under_the_load_is_no_obstacle(lift):
    """FAULT (false red): on a 10 % slope the ground under the hanging load counts, because it lies more than 0.5 m above
    the crane's own ground; flat ground at the same distance does not."""
    free = lift.near().distance
    lift.ground(lambda x, y: 0.1 * (7.6 - y))
    n = lift.near()
    assert n.distance == pytest.approx(free, abs=0.01), n


def test_an_edited_mesh_is_seen(lift):
    """FAULT (stale answer): ``_walk`` knows an ordinary mesh by its number of corners only; moved corners are not seen by
    the live row nor by ``lifting_path.stale``."""
    ob = lift.box()
    a = lift.near().distance
    for v in ob.data.vertices:
        v.co.x += 0.4
    ob.data.update()
    lift.up()
    assert lift.near().distance == pytest.approx(a - 0.4, abs=0.01)


def test_an_obstacle_in_a_collection_shown_again_is_seen(lift):
    """FAULT (stale answer, the unsafe way round): a collection's own eye / screen is not in ``_walk``."""
    ob = lift.box(link=False)
    lift.made.append(ob)
    col = bpy.data.collections.new("Indep yard")
    lift.sc.collection.children.link(col)
    col.objects.link(ob)
    col.hide_viewport = True
    lift.up()
    assert lift.near().obstacle != ob.name
    col.hide_viewport = False
    lift.up()
    assert lift.near().obstacle == ob.name


def test_a_placed_collection_moved_is_seen(lift):
    """FAULT (stale answer): ``_walk`` drops an empty with no mesh below it – a prop placed as a collection instance is one."""
    inside = lift.box(at=(0, 0, 0), name="LIB BOX", link=False)
    col = bpy.data.collections.new("IndepLib")
    col.objects.link(inside)
    ob = bpy.data.objects.new("PLACED PROP", None)
    ob.instance_type, ob.instance_collection = "COLLECTION", col
    ob.location = AT
    lift.link(ob)
    a = lift.near().distance
    ob.location.x += 0.4
    lift.up()
    b = lift.near().distance
    bpy.data.objects.remove(inside)
    bpy.data.collections.remove(col)
    assert b == pytest.approx(a - 0.4, abs=0.01)


@pytest.mark.parametrize("how", ["constraint", "joint"])
def test_an_obstacle_carried_by_a_constraint_or_a_joint_is_seen(lift, how):
    """FAULT (stale answer): ``_walk`` reads ``matrix_basis`` and leaves joint empties out: another machine's part moved by
    its joint (or a constraint) keeps its old place in the clearance."""
    from fresing_render.blender import build
    ob = lift.box()
    e = lift.link(bpy.data.objects.new("INDEP CARRIER", None))
    if how == "joint":
        e[build.PROP_KIND] = "joint"
        ob.parent = e
    else:
        k = ob.constraints.new("COPY_LOCATION")
        k.target, k.use_offset = e, True
    lift.up()
    a = lift.near().distance
    e.location.x = 0.4
    lift.up()
    assert lift.near().distance == pytest.approx(a - 0.4, abs=0.01)


def test_a_mirrored_obstacle_has_its_outside_outside(lift):
    """FAULT (false 0 m): an object mirrored by its scale has its faces the other way round; ``_placed`` does not turn them
    back, so every point in front of a face counts as inside it."""
    ob = lift.box()
    a = lift.near().distance
    ob.scale.x = -1.0
    lift.up()
    assert lift.near().distance == pytest.approx(a, abs=0.01)


def test_a_sheet_seen_from_behind_is_not_the_inside(lift):
    """FAULT (false 0 m): a one-sided sheet that is not the app's own (a fence, a wall drawn as a plane) counts as a solid:
    ``lifting_around.solid`` says yes to every part."""
    lift.link(lift.mesh("SHEET", [(-3, -2, 0), (-3, 2, 0), (-3, 2, 3), (-3, -2, 3)], [(3, 2, 1, 0)]))
    assert lift.near().distance == pytest.approx(1.013, abs=0.04)


def test_one_corner_that_is_no_number_does_not_blind_the_check(lift):
    """FAULT (green for nothing): one mesh with a NaN corner anywhere near, and the row says "nothing within 4.47 m" although
    a box stands 1 m away (the tree's origin becomes NaN)."""
    lift.box()
    lift.link(lift.mesh("BROKEN", [(-6, -2, 0), (float("nan"), 2, 0), (-6, 2, 3)], [(0, 1, 2)]))
    assert lift.near().distance < 1.1


@pytest.mark.parametrize("what", ["curve", "array", "hidden prop"])
def test_what_is_not_looked_at_is_named(lift, what):
    """FAULT (not named): a pipe drawn as a curve, the copies an Array modifier makes, a hidden object that is no model part:
    neither measured nor named."""
    before = set(lift.clr().unseen)
    a = lift.near().distance
    if what == "curve":
        cu = bpy.data.curves.new("PIPE", "CURVE")
        cu.dimensions, cu.bevel_depth = "3D", 0.1
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co, sp.points[1].co = (-2.6, -2, 1.7, 1), (-2.6, 2, 1.7, 1)
        lift.link(bpy.data.objects.new("PIPELINE", cu))
        near = 0.6
    else:
        ob = lift.box(at=(-5.0, 0.0, 1.7) if what == "array" else AT)
        near = 2.1 if what == "array" else 1.05
        if what == "array":
            m = ob.modifiers.new("Array", "ARRAY")
            m.count, m.relative_offset_displace = 2, (1.5, 0, 0)
        else:
            before.discard("hidden parts")
            ob.hide_viewport = True
    lift.up()
    if what == "hidden prop":                      # the lift's own hidden parts are named already: take them away first
        from fresing_render.blender import lifting_around as AR
        hidden: list = []
        LZ = lift.LZ
        LZ.obstacle_objects(lift.sc, lift.c, lift.ld, LZ.moving_objects(lift.sc, lift.c, lift.ld), hidden)
        assert lift.made[-1] in hidden, AR.HIDDEN
        return
    assert lift.near().distance <= near or set(lift.clr().unseen) - before, (a, lift.near(), lift.clr().unseen)
