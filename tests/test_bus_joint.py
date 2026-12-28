"""The regional bus and the joint of the articulated one (task 0888c): the step, whole sides, ends that meet; folds that bend without tearing, a turntable that turns freely."""
import math

import bpy  # noqa: F401  (first: it brings mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bus_frame as F, bus_kit as K, modular
from fresing_render.core.vehicles.bus_parts import bellows as B, louvre
from fresing_render.core.vehicles.bus_space import BELLOWS
from fresing_render.core.vehicles.kit import m3

TIP = 10.0                                                      # degrees, the most a joint tips


def bus(design, **more):
    return F.FRAME.layout(V.change(V.new("bus", design="bus_" + design), **more))


def drawn(p, level="near"):
    return modular.model_of(p, level, False, F.BUDGET)


@pytest.fixture(scope="module")
def joint():
    """The three shapes of a joint, Close-up."""
    lay = bus("articulated")
    return lay, {p.module.id: (p, drawn(p, "close")) for p in lay.pieces() if p.kind == "joint"}


# --------------------------------------------------------------------------------------------- the regional bus
@pytest.mark.parametrize("length", ("l1", "l3", "l5"))
def test_the_glass_steps_up_with_the_floor(length):
    """Low at the front; from the second door's rear edge back both the floor and the windows stand higher, on both sides at the same place."""
    lay = bus("regional", length=length)
    door = next(g for g in lay.gaps if g.slot == "middle")
    assert not lay.clashes and lay.x_step == door.x1
    for side in (1, -1):
        for c in lay.cells:
            if c.side == side and c.band == "glass":
                assert (c.x0 > lay.x_step + 1e-6) == (c.z0 < 1.3) and not c.x0 - .01 > lay.x_step > c.x1 + .01, (side, c)
    assert .25 < lay.edges(lay.x_step - 1)[1] - lay.edges(lay.x_step + 1)[1] < .40
    assert lay.floor_at(lay.x_step - .5) - lay.floor_at(lay.x_step + .5) > .3


@pytest.mark.parametrize("floor", ("entry", "high"))
def test_the_regional_ends_meet_roof_and_sides(floor):
    """The painted edge goes on without a step, the rear's lower edge begins where the last bay's ends."""
    lay = bus("regional", floor=floor)
    top = lay.level.roof + lay.level.fairing
    line = K.resample(np.pad(K.shoulder(1.275, top, n=80, inner=0.0), ((0, 0), (0, 1))), 400, False)[:, :2]
    P = {p.kind: p for p in lay.pieces() if p.kind in ("front", "rear")}
    for kind, name in (("front", "ROOF FRONT PANEL"), ("rear", "ROOF REAR PANEL")):
        m = drawn(P[kind])
        assert P[kind].module.id == "regional"
        Q = np.concatenate([p.V for p in m.parts if p.name == name])
        Q = Q[(np.abs(Q[:, 0]) < .004) & (Q[:, 2] > top - .26)]
        d = np.linalg.norm(np.abs(Q[:, None, 1:]) - line[None], axis=2).min(1)
        assert len(Q) > 10 and np.percentile(d, 95) < .010, (kind, np.percentile(d, 95))
    low = np.concatenate([p.V for p in m.parts if p.name in ("REAR BUMPER CORNER", "ROOF REAR PANEL")])
    low = low[np.abs(low[:, 0]) < .02][:, 2].min()
    side = next(p for p in lay.pieces() if p.kind == "side" and p.module.id == "louvre")
    s = np.concatenate([p.V for p in drawn(side).parts if p.name == "SIDE PANEL"])
    end = s[s[:, 0] < s[:, 0].min() + .004][:, 2].min()
    assert abs(low - end) < .025 and end - s[:, 2].min() > .8 * louvre.RISE, (low, end)


@pytest.mark.parametrize("floor,up", (("entry", 0.0), ("high", .28)))
def test_the_regional_panes_mirror_calmly(floor, up):
    """As on the city bus (``test_bus_look``): the shine of neighbours differs only as an even bend does."""
    P = {p.kind: drawn(p) for p in bus("regional", floor=floor).pieces() if p.kind in ("front", "rear")}
    for end, name, low, high in (("front", "WINDSCREEN", 1.30, 2.30), ("front", "SIGN GLASS", 2.45, 2.688), ("rear", "REAR GLASS", 1.85, 2.35)):
        p = next(q for q in P[end].parts if q.name == name)
        on = (np.abs(p.V[:, 1]) < .90) & (p.V[:, 2] > low + up) & (p.V[:, 2] < high + up)
        N, V_ = p.N[on], p.V[on]
        lift = np.degrees(np.arcsin(N[:, 2]))
        A = np.stack([np.ones(len(V_)), V_[:, 1] ** 2, V_[:, 2]], 1)
        rest = lift - A @ np.linalg.lstsq(A, lift, rcond=None)[0]
        assert len(V_) > 12 and np.abs(rest).max() < .5, (name, len(V_), np.abs(rest).max())


def test_mirrors_hold_on_to_a_leaning_front():
    """The root of the mirror's arm lies in or on the front's corner, not before it."""
    ps = bus("regional").pieces()
    face, arm = (modular.placed(drawn(p), p) for p in (next(p for p in ps if p.kind == "front"), next(p for p in ps if p.module.role == "mirror")))
    F_ = np.concatenate([p.V for p in face.parts])
    A = np.concatenate([p.V for p in arm.parts if p.name == "MIRROR ARM"])
    root = A[A[:, 0] < A[:, 0].min() + .02].mean(0) * [1, 0, 1] + [0, np.abs(A[A[:, 0] < A[:, 0].min() + .02][:, 1]).mean(), 0]
    near = F_[(np.abs(np.abs(F_[:, 1]) - root[1]) < .10) & (np.abs(F_[:, 2] - root[2]) < .15)]
    assert near[:, 0].max() > root[0] - .03, (root, near[:, 0].max())


def test_the_regional_sides_reach_down_in_one_piece():
    """No skirt in the second colour on this type; the city bus keeps its."""
    for design, floor, has in (("regional", "entry", False), ("regional", "high", False), ("city", "low", True)):
        lay = bus(design, floor=floor)
        p = [p for p in lay.pieces() if p.kind == "side" and p.module.id in ("panel", "flap", "arch", "driver_side")]
        assert p and any(q.mat == K.SKIRT for k in p for q in drawn(k, "light").parts) is has, (design, floor)
    lay = bus("regional", floor="high")
    assert any(c.what == "panel" and c.more["what"] == "flap" for c in lay.cells)                 # luggage flaps below, a painted strip between them and the glass
    assert {c.band for c in lay.cells} - {""} == {"lower", "side", "glass"} and not any(c.what == "post" and c.band == "side" for c in lay.cells)


# --------------------------------------------------------------------------------------------- the joint
def body(P, bend, tip, level):
    """The rear body's own turn about the joint."""
    x, y, z = np.asarray(P, float).T
    x, z = x + tip * (z - level), z - tip * x
    return np.stack([x * math.cos(bend) - y * math.sin(bend), x * math.sin(bend) + y * math.cos(bend), z], 1)


@pytest.mark.parametrize("bend,tip", ((0, 0), (F.BEND, 0), (-F.BEND, 0), (0, TIP), (F.BEND, 3), (-30, -TIP)))
def test_the_folds_stay_on_both_bodies(joint, bend, tip):
    """Bent and tipped: the front end does not move, the rear end goes with the rear body, and no fold is turned inside out."""
    lay, m = joint
    a, t, level = math.radians(bend), math.radians(tip), lay.level.floor
    V0 = np.concatenate([p.V for p in m["bellows"][1].parts])
    Q = B.bent(V0, a, t, level, BELLOWS)
    front, rear = np.abs(V0[:, 0] - BELLOWS / 2) < 1e-6, np.abs(V0[:, 0] + BELLOWS / 2) < 1e-6
    assert front.sum() > 20 and rear.sum() > 20
    assert np.abs(Q[front] - V0[front]).max() < 1e-6 and np.abs(Q[rear] - body(V0[rear], a, t, level)).max() < 1e-6
    e = 1e-4
    J = np.stack([(B.bent(V0 + d, a, t, level, BELLOWS) - B.bent(V0 - d, a, t, level, BELLOWS)) / (2 * e) for d in np.eye(3) * e], 2)
    assert np.linalg.det(J).min() > .005                         # (bent to its end it tips no more than 3 degrees: the bodies themselves are in the way)
    P, N = B.bent_way(np.array([(.1, 1.2, 1.0)]), np.array([(0, 1.0, 0)]), a, t, level, BELLOWS)
    assert abs(np.linalg.norm(N) - 1) < 1e-9 and N[0, 1] > .4


def test_the_folds_close_the_bus(joint):
    """As high and as wide as the bus, a rib on every fold; its frame reaches from the bus's skin to the passage inside."""
    lay, m = joint
    P = {}
    for p in m["bellows"][1].parts:
        P.setdefault(p.name, []).append(p.V)
    rib, cloth = np.concatenate(P["BELLOWS RIB"]), np.concatenate(P["BELLOWS"])
    top = lay.level.roof + lay.level.fairing
    assert .002 < 1.275 - np.abs(rib[:, 1]).max() < .025 and abs(rib[:, 2].max() - top) < .02 and rib[:, 2].min() < lay.level.skirt + .08
    x = np.unique(np.round(rib[rib[:, 1] > 1.2][:, 0], 3))
    assert 16 <= 1 + (np.diff(x) > .03).sum() + 1 <= 22
    assert np.abs(rib[:, 1]).max() - np.abs(cloth[np.abs(cloth[:, 2] - .7) < .3][:, 1]).min() > .05
    f = np.concatenate(P["BELLOWS FRAME"])
    assert np.abs(f[:, 1]).max() > 1.25 and np.abs(f[np.abs(f[:, 2] - 1.6) < 1.0][:, 1]).min() < 1.0


def shape(q):
    c = m3.CrossSection([np.asarray(q, float)], m3.FillRule.NonZero)
    assert c.area() > .1
    return c


def test_the_turntable_turns_freely(joint):
    """The plates of the two bodies slide past each other at every bend, and what they leave open is closed below."""
    front, rear = shape(B.lap(1, 24)), shape(B.lap(-1, 24))
    disc = m3.CrossSection.circle(B.DISC, 64)
    assert (front ^ disc).area() < 1e-4 and (rear ^ disc).area() < 1e-4
    for a in np.linspace(-F.BEND, F.BEND, 25):
        assert (front ^ rear.rotate(float(a))).area() < 1e-4, a
    p, m = joint[1]["bellows"]
    z = joint[0].level.floor                                      # and no fold comes up through the plate one stands on: what runs across, from corner to corner
    for q in m.parts:
        across = [t for t in q.V[q.T] if np.ptp(t[:, 1]) > 1.5 and t[:, 2].min() < 1.0]
        if q.name != "BELLOWS FRAME" and across:
            assert np.max(across, axis=(0, 1))[2] < z - .009, q.name
    low = np.concatenate([q.V for q in m.parts if q.name.startswith("BELLOWS INSIDE")])                          # below the plates the folds go on from side to side: nobody sees the road
    low = low[(np.abs(low[:, 2] - z) < .08) & (np.abs(low[:, 1]) < B.INNER - .045)]
    assert low[:, 2].max() < z - .005 and np.ptp(low[:, 1]) > 1.7


def test_the_turntables_halves_move_with_their_bodies(joint):
    lay, m = joint
    assert m["turntable"][0].node == lay.bodies[0].node and m["turntable_rear"][0].node == lay.bodies[1].node and m["turntable_rear"][0].hinge is not None
    three = bus("articulated", length="l3")
    at = [(p.module.id, p.node, p.at[0]) for p in three.pieces() if p.kind == "joint"]
    assert len(at) == 6 and {n for i, n, _x in at if i == "turntable_rear"} == {"body_2", "body_3"}


@pytest.mark.parametrize("floor", ("entry", "high"))
def test_words_stand_behind_the_glass_and_on_the_paint(floor):
    from mathutils.bvhtree import BVHTree
    lay = bus("regional", length="l2", floor=floor, sign="12 Centrum", number="4711")
    skin, words = {}, []
    for p in lay.pieces():
        for q in drawn(p).parts if p.kind in ("front", "rear", "sign") else ():
            P = q.V * [1, p.turn[1], 1] + np.array(p.at)
            if p.kind == "sign":
                words.append((q.name, P))
            elif q.name in ("SIGN GLASS", "REAR GLASS EDGE", "FRONT FIELD"):
                skin[q.name] = BVHTree.FromPolygons(P.tolist(), q.T.tolist())
    lamps, paint = ([P for n, P in words if n == w] for w in ("SIGN LAMPS", "BUS NUMBER"))
    ends = lambda some: (max(some, key=lambda P: P[:, 0].mean()), min(some, key=lambda P: P[:, 0].mean()))         # noqa: E731
    for P, on, k, lo, hi in ((ends(lamps)[0], "SIGN GLASS", 1, -.09, -.02), (ends(paint)[0], "FRONT FIELD", 1, .0003, .010), (ends(lamps)[1], "REAR GLASS EDGE", -1, .0003, .010), (ends(paint)[1], "REAR GLASS EDGE", -1, .0003, .010)):
        for x, y, z in P[::max(1, len(P) // 40)]:
            hit = skin[on].ray_cast((k * 30, y, z), (-k, 0, 0))[0]
            assert hit is not None and lo < k * (x - hit.x) < hi, (on, x, y, z, hit)


def test_no_daylight_falls_through_the_floor_at_the_second_door():
    """Where the floor steps up there is a wall as wide as the bus, and the step inside a door meets the floor on both sides (seen on a picture: a bright patch in the bus's shadow)."""
    from mathutils.bvhtree import BVHTree
    lay = bus("regional", length="l3")
    V_, T_, n = [], [], 0
    for p in lay.pieces():
        for q in drawn(p).parts if p.kind in ("floor", "side", "door") else ():
            if "GLASS" not in q.name:
                P = q.V * [*p.turn, 1] + np.array(p.at)
                V_.append(P), T_.append((q.T if p.turn[0] * p.turn[1] > 0 else q.T[:, ::-1]) + n)
                n += len(P)
    tree = BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(T_).tolist())
    low, high = lay.level.floor, lay.level.floor_rear
    for y in (-1.15, -.9, -.65, 0, .65, .9, 1.15):
        for z in np.linspace(low + .02, high - .02, 5):
            hit = tree.ray_cast((lay.x_step + .10, y, z), (-1, 0, 0))[0]
            assert hit is not None and abs(hit.x - lay.x_step) < .07, (y, z, hit)
    g = next(g for g in lay.gaps if g.slot == "middle")
    for x in np.arange(g.x1 - .05, g.x0 + .05, .004):
        hit = tree.ray_cast((float(x), lay.s * .9, .02), (0, 0, 1))[0]
        assert hit is not None and hit.z < high + .01, (x, hit)
