"""What the independent tester of task 0891d, round 2 found (30 Dec 2026): each fault is a test that fails until it is put right; the last ones hold and are worth keeping.
Measured on its own: every part is cut into its connected solids and two of them are cut with each other wherever a machine can stand, without ``machine_hits``' list of what is meant."""
import functools
import math

import bpy
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

import machine_hits as H
from fresing_render.core.vehicles import machine_frame as F, modular as M

KIND = {"compact": "telehandler_compact", "farm": "telehandler_farm", "farm_old": "telehandler_farm_old", "heavy": "telehandler_heavy", "scissor": "scissor", "scissor_old": "scissor_old",
        "scissor_rough": "scissor_rough", "mast": "mast_lift"}
TELE = ("compact_4m", "compact_6m", "farm_7m", "farm_9m", "farm_old_6m", "heavy_12t", "heavy_23t")
LIFTS = ("scissor_6m", "scissor_10m", "scissor_old_8m", "scissor_rough_13m", "scissor_rough_16m", "mast_6m")
LOCKS = ({"steer": 0.0}, {}, {"steer": .25}, {"steer": 1.0})          # shares of a move's way


@functools.lru_cache(maxsize=None)
def spec(start):
    return F.starts(KIND[start.rsplit("_", 1)[0]])[start][1]


@functools.lru_cache(maxsize=None)
def stood(start, own=(), pose=()):
    """The machine with ``own`` choices, its moves at ``pose`` = shares of their way."""
    sp = {**spec(start), **dict(own)}
    if pose:
        sp |= {f"to_{q.id}": q.lo + (q.hi - q.lo) * dict(pose)[q.id] for q in F.FRAME.layout(sp).rig.moves if q.id in dict(pose)}
    lay = F.FRAME.layout(sp)
    assert not lay.clashes, (start, own, pose, [c.text for c in lay.clashes])
    return lay


_shape = {}


def shape(pc, level):
    k = (pc.key, pc.mirrored, level)
    if k not in _shape:
        _shape[k] = M.model_of(pc, level, False, F.BUDGET)
    return _shape[k]


class Bit:
    """One connected solid of a part, where it stands."""

    def __init__(self, node, name, mat, V, T):
        self.node, self.name, self.mat, self.V, self.T, self.lo, self.hi, self._s = node, name, mat, V, T, V.min(0), V.max(0), None

    @property
    def solid(self):
        if self._s is None:
            self._s = H.solid(self)
        return self._s


def cut(V, T):
    """The connected pieces of a mesh, corners at one place taken as one."""
    u, i = np.unique(V.round(5), axis=0, return_inverse=True)
    T = i.reshape(-1)[T]
    own, E = np.arange(len(u)), np.concatenate([T[:, [0, 1]], T[:, [1, 2]]])
    while True:
        a, b = own[E[:, 0]], own[E[:, 1]]
        new = own.copy()
        np.minimum.at(new, a, np.minimum(a, b))
        np.minimum.at(new, b, np.minimum(a, b))
        new = new[new]
        if (new == own).all():
            break
        own = new
    for k in np.unique(own[T[:, 0]]):
        t = T[own[T[:, 0]] == k]
        q, t = np.unique(t, return_inverse=True)
        yield u[q], t.reshape(-1, 3)


def bits(lay, names, nodes="", level="near", only="", cab=False):
    """The solids of the parts called one of ``names`` on nodes that start with ``nodes`` (``only`` modules whose id starts so; ``cab`` = in the cab: a cab and a body take seconds to draw, so only
    the one that is asked for)."""
    names, nodes = (names,) if isinstance(names, str) else names, (nodes,) if isinstance(nodes, str) else nodes
    out = []
    for pc in lay.pieces():
        if not pc.node.startswith(nodes) or not pc.module.id.startswith(only) or pc.kind == ("body" if cab else "cab"):
            continue
        m = shape(pc, level)
        if any(p.name in names for p in m.parts):
            out += [Bit(pc.node, p.name, p.mat, v, t) for p in M.placed(m, pc).parts if p.name in names and len(p.T) for v, t in cut(p.V, p.T)]
    assert out, (names, nodes, "not drawn any more: look at this test again")
    return out


def deepest(A, B):
    """How deep one of A stands in one of B: (metres, words). The smallest side of what they share, at most three times its volume over its surface."""
    best = (0.0, "")
    for a in A:
        for b in B:
            if a is b or not (np.minimum(a.hi, b.hi) - np.maximum(a.lo, b.lo) > .001).all():
                continue
            c = a.solid ^ b.solid
            if c.volume() < 1e-9:
                continue
            q = np.array(c.bounding_box())
            d = min((q[3:] - q[:3]).min(), 3 * c.volume() / c.surface_area())
            if d > best[0]:
                best = (float(d), f"{a.node} {a.name} in {b.node} {b.name}: {d * 1000:.1f} mm, {c.volume() * 1e6:.0f} cm3 at {((q[:3] + q[3:]) / 2).round(2).tolist()}")
    return best


def clear(start, a, b, poses=({},), most=.002, own=(), level="near", first=None):
    """No solid of ``a`` in one of ``b`` (each: names, nodes) at ``poses``; ``first`` = how fine ``a`` is drawn when not as ``b``."""
    worst = (0.0, "")
    for p in poses:
        lay = stood(start, own, tuple(p.items()))
        got = deepest(bits(lay, *a, level=level if first is None else first), bits(lay, *b, level=level))
        worst = max(worst, (got[0], f"{start} {dict(own)} {p}: {got[1]}"))
    assert worst[0] <= most, worst[1]


def gap(A, B, most=.3):
    """The nearest two of A and B come to each other (0 = they touch), at most ``most``."""
    best = most
    for a in A:
        for b in B:
            if np.linalg.norm(np.maximum(np.maximum(b.lo - a.hi, a.lo - b.hi), 0)) >= best:
                continue
            x, y = a.solid, b.solid
            if not x.is_empty() and not y.is_empty():
                best = min(best, x.min_gap(y, best))
                continue
            for p, q in ((a, b), (b, a)):
                t = BVHTree.FromPolygons(q.V.tolist(), q.T.tolist())
                best = min([best, *(d[3] for d in (t.find_nearest(v.tolist(), best) for v in p.V) if d[0] is not None)])
    return best


def held(start, name, by, most=.003, nodes="body", level="near", pose=()):
    """Every solid of a part touches one of ``by``."""
    lay = stood(start, (), pose)
    A, B = bits(lay, name, nodes, level), bits(lay, by, nodes, level)
    far = [(round(gap([a], [b for b in B if b.name != a.name or np.abs(b.lo - a.lo).max() > 1e-6]) * 1000, 1), ((a.lo + a.hi) / 2).round(2).tolist()) for a in A]
    far = [q for q in far if q[0] > most * 1000]
    assert not far, f"{start}: {name} hangs in the air, mm to {by} and where: {far[:4]}"


# ----------------------------------------------------------------------------------------------------------------------- the steering of the telehandlers
@pytest.mark.parametrize("start", ("compact_6m", "farm_9m", "heavy_23t"))
def test_hub_turns_clear_of_the_yoke(start):
    """The hub carrier, the hub and the disc of a steered wheel stand in the axle's yoke and its pins (32 mm on the largest), at every angle."""
    clear(start, (("HUB CARRIER", "HUB", "DISC"), "wheel_f"), (("AXLE YOKE", "AXLE PIN"), "body"), LOCKS)


@pytest.mark.parametrize("start", ("compact_6m", "heavy_23t"))
def test_tie_rod_clear_of_the_wheel(start):
    clear(start, (("TIE ROD", "TIE ROD NUT", "TIE ROD END", "TIE ROD END NUT"), "steer_link_f"), (("DISC", "RIM"), "wheel_f"), LOCKS)


@pytest.mark.parametrize("start, what", (("compact_4m", "BELLY"), ("compact_6m", "TAIL"), ("farm_9m", "CYLINDER FOOT"), ("heavy_23t", "BELLY"), ("farm_9m", "AXLE HOUSING"), ("heavy_23t", "STEERING CYLINDER FOOT"),
                                         ("heavy_23t", "AXLE YOKE")))
def test_steering_rod_goes_through_nothing(start, what):
    """The rod that slides across: through the belly, the tail and the lift cylinder's foot (only the side plates got holes), the gear's housing, its own cylinder's feet; its end into the yoke at full lock."""
    clear(start, (("STEERING CYLINDER ROD", "STEERING ROD END"), "steer_rod"), (what, "body"), LOCKS)


@pytest.mark.parametrize("start", ("compact_6m", "heavy_23t"))
def test_steering_rod_end_stays_out_of_the_cylinder(start):
    """At full lock the thick end of the rod goes into the barrel's gland: the cylinder is longer than its stroke lets it."""
    for p in LOCKS:
        lay = stood(start, (), tuple(p.items()))
        d, words = deepest(bits(lay, "STEERING ROD END", "steer_rod_f", "close"), bits(lay, "STEERING CYLINDER", "body", "close", "steer_barrel"))
        assert d < .002, f"{start} {p}: {words}"


@pytest.mark.parametrize("start", ("compact_6m", "heavy_23t"))
def test_rear_steering_is_not_cast_in(start):
    """The rear cylinder, its valve and hoses stand inside the solid tail: its hoses end in a casting."""
    lay = stood(start)
    back = [b for b in bits(lay, ("STEERING CYLINDER", "STEERING HOSE", "STEERING HOSE END"), "body", "close", "steer_barrel") if b.hi[0] < -1]
    d, words = deepest(back, bits(lay, "TAIL", "body"))
    assert d < .002, f"{start}: {words}"


@pytest.mark.parametrize("start, what, own", (("compact_6m", "OIL TANK", ()), ("compact_4m", "CYLINDER FOOT", ()), ("farm_old_6m", "COUNTERWEIGHT", ())))
def test_rear_tyres_clear_of_the_body(start, what, own):
    clear(start, (("TYRE", "TYRE BLOCK"), "wheel_r"), (what, "body"), LOCKS if start != "farm_old_6m" else ({},), own=own, first="close")


@pytest.mark.parametrize("start, what, own", (("compact_6m", ("CHASSIS PLATE", "TAIL"), (("width", 1.63), ("wheelbase", 2.13))), ("scissor_rough_13m", ("CHASSIS", "CHASSIS RAIL"), (("width", 2.09), ("wheelbase", 2.6)))))
def test_tyres_clear_of_the_narrowest_frame(start, what, own):
    """The narrowest own size the app takes: at full lock the tyres go into the frame (17 and 25 mm) and nothing is said."""
    clear(start, (("TYRE", "TYRE BLOCK"), "wheel_"), (what, ("body", "raised")), LOCKS, own=own)


def test_steering_rods_go_with_a_machine_that_drives(monkeypatch, tmp_path):
    """Set up to drive on its wheels: the rods, the steering arms follow the wheels' steering and do not go round with their rolling."""
    import fresing_render
    from fresing_render.blender import joints, vehicle_rig, vehicles
    real = M.model_of
    monkeypatch.setattr(M, "model_of", lambda p, level, split, budget: real(p, "near", split, budget))          # (light leaves the rods out)
    monkeypatch.setattr(vehicles, "_folder", lambda: str(tmp_path))                                             # these shapes are for nobody else
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        top = vehicles.add(scene, spec("compact_4m"), parts=True)
        parts = {o.get(vehicles.PART): o for o in vehicles._own_objects(top)}
        rig = vehicle_rig.set_up(scene, top, vehicles.rig(top))
        bpy.context.view_layer.update()
        was = {k: np.array(o.matrix_world) for k, o in parts.items() if k}
        joints.set_value(vehicle_rig.joints_of(scene, rig)["steer"], .4)
        bpy.context.view_layer.update()
        gone = {k for k in was if np.abs(np.array(parts[k].matrix_world) - was[k]).max() > 1e-4}
    finally:
        fresing_render.unregister()
    assert "wheel_fl" in gone
    assert {"steer_rod_f", "steer_link_fl", "steer_link_fr"} <= gone, f"only {sorted(gone)} move when it steers"


@pytest.mark.parametrize("start, module", (("compact_4m", "steer_knuckle"), ("scissor_rough_13m", "scissor_knuckle")))
def test_steering_arm_does_not_roll_with_the_wheel(start, module):
    """A machine in parts rolls all of ``wheel_fl``: a steering arm that is a piece of it goes round like a spoke."""
    assert not [pc.node for pc in stood(start).pieces() if pc.module.id == module and pc.node.startswith("wheel_")]


# ----------------------------------------------------------------------------------------------------------------------- their booms and cylinders
RAISED = ({}, {"raise": .5, "extend": 1.0}, {"raise": 1.0, "extend": .3, "tip": 1.0}, {"raise": 1.0})


@pytest.mark.parametrize("start", ("compact_6m", "farm_old_6m", "heavy_23t"))
def test_tip_cylinder_fits_in_the_nose(start):
    """Its holding valve (25 mm), port and pipe go into the cheeks of the boom's nose when it is up and tipped."""
    clear(start, (("CYLINDER", "CYLINDER PORT", "CYLINDER PIPE", "HOLDING VALVE"), "ram_tip"), ("BOOM NOSE", "boom"), RAISED)


@pytest.mark.parametrize("start, what", (("farm_9m", "STEERING VALVE"), ("farm_9m", "STEERING CYLINDER"), ("farm_9m", "AXLE HOUSING"), ("heavy_23t", "COUNTERWEIGHT")))
def test_lift_cylinder_swings_clear(start, what):
    clear(start, ("CYLINDER EYE", "ram_raise"), (what, "body"), RAISED)


@pytest.mark.parametrize("start", ("compact_4m", "heavy_23t"))
def test_pin_keepers_stay_out_of_the_sliding_boom(start):
    for p in ({}, {"raise": 1.0}):
        lay = stood(start, (), tuple(p.items()))
        d, words = deepest([b for b in bits(lay, ("PIN KEEPER", "BOLT"), "boom", "close") if b.node == "boom"], bits(lay, "BOOM", "boom_2", "close"))
        assert d < .002, f"{start} {p}: {words}"


# ----------------------------------------------------------------------------------------------------------------------- scissor and mast lifts
@pytest.mark.parametrize("start", ("scissor_6m", "scissor_10m"))
def test_cable_passes_the_pins(start):
    """The loop between two arms goes through the pin it should go round, half way up."""
    clear(start, ("HOSE", "cable_"), (("LINK PIN", "LINK BOSS"), "scissor_"), ({"lift": .35}, {"lift": .5}), level="close")


@pytest.mark.parametrize("start", ("scissor_6m", "scissor_10m", "scissor_old_8m"))
def test_pin_keepers_pass_deck_and_chassis(start):
    clear(start, ("LINK PIN KEEPER", "scissor_"), (("ROLLER RAIL", "FRONT PLATE", "FLOOR"), ("platform", "body")), ({}, {"lift": .7}, {"lift": 1.0}), level="close")


def test_old_scissor_steers_clear_of_its_link():
    clear("scissor_old_8m", ("TYRE", "wheel_f"), ("STEER LINK", "body"), LOCKS, level="close")


def test_mast_lift_yokes_and_cylinder_have_room():
    clear("mast_6m", ("YOKE POST", "yoke_"), ("BASE SIDE", "body"), LOCKS)
    clear("mast_6m", (("CYLINDER PORT", "CYLINDER PIPE"), "ram_lift"), ("COVER", "body"), level="close")


# ----------------------------------------------------------------------------------------------------------------------- what hangs in the air
@pytest.mark.parametrize("start", ("compact_6m", "farm_9m", "heavy_23t"))
def test_drivers_place_stands_on_something(start):
    """The steering wheel's column ends 60 - 80 mm above the dash (it does not come out of it), each pedal hangs 34 mm over the floor."""
    said = []
    for name, by in (("COLUMN", ("DASH", "CAB", "CAB FLOOR")), ("PEDAL", ("CAB FLOOR", "DASH", "CAB"))):
        g = gap(bits(stood(start), name, "body", cab=True), bits(stood(start), by, "body", cab=True))
        said += [f"{name} {g * 1000:.0f} mm"] if g > .009 else []
    assert not said, f"{start}: off everything: {said}"


@pytest.mark.parametrize("start", ("compact_4m",))
def test_axle_bolts_sit_on_the_housing(start):
    held(start, "AXLE BOLT", ("AXLE HOUSING", "AXLE", "BELLY"), level="close")


@pytest.mark.parametrize("start, name, by, nodes", (
    ("scissor_10m", "MOTOR COVER", ("CHASSIS", "FRONT PLATE", "CHASSIS SIDE"), "body"), ("scissor_10m", "RIM", ("REAR AXLE",), ("wheel_r", "body")), ("scissor_rough_13m", "HOOD", ("CHASSIS", "AXLE"), "raised"), ("mast_6m", "AXLE CHEEK", ("BASE TOP", "BASE SIDE", "BASE TUB", "BASE FRAME"), "body"), ("mast_6m", "PAPER BOX", ("RAILING", "CARRIAGE POST"), "platform")))
def test_lifts_hold_together(start, name, by, nodes):
    held(start, name, by, nodes=nodes, level="close")


def test_steering_cylinders_of_the_rough_one_hang_on_the_axle():
    """The ears its two steering cylinders push against stand 6 mm off the axle."""
    lay = stood("scissor_rough_13m")
    g = gap(bits(lay, "AXLE EAR", "raised", "close"), bits(lay, ("AXLE", "DIFFERENTIAL", "CHASSIS"), "raised", "close"))
    assert g < .003, f"{g * 1000:.1f} mm"


# ----------------------------------------------------------------------------------------------------------------------- inside out
@pytest.mark.parametrize("start", ("farm_old_6m",))
def test_no_part_is_inside_out(start):
    """A closed solid has its faces outside: the steering knob, the lever's boot, the old one's pre-cleaner and lamp glasses are turned inside out."""
    bad = {}
    for pc in stood(start).pieces():
        for p in M.placed(shape(pc, "near"), pc).parts:
            for v, t in cut(p.V, p.T) if len(p.T) else ():
                k, e = len(v), np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
                if np.array_equal(np.unique(e[:, 0] * k + e[:, 1]), np.unique(e[:, 1] * k + e[:, 0])):
                    B = v[t] - v.mean(0)
                    vol = float(np.einsum("ij,ij->i", np.cross(B[:, 0], B[:, 1]), B[:, 2]).sum() / 6)
                    if vol < -1e-9:
                        bad[p.name] = round(vol * 1e6, 1)
    assert not bad, f"{start}: cm3 {bad}"


# ----------------------------------------------------------------------------------------------------------------------- these hold: keep them
def ends(start):
    """A machine's sizes, each with its own sizes at the ends of what the app lets a user type."""
    m = F.module("machine", KIND[start.rsplit("_", 1)[0]])
    for k in m.sizes:
        base = {**{a: b for a, b in spec(start).items() if a not in ("arm_height", "arm_sections")}, "size": k.id}
        yield base
        for a in (.885, 1.115):
            for b in (.885, 1.115):
                yield {**base, "wheelbase": round(k.n["wheelbase"] * a, 2), "width": round(k.n["width"] * b, 2)}


@pytest.mark.parametrize("start", ("compact_4m", "farm_7m", "farm_old_6m", "heavy_12t", "scissor_6m", "scissor_old_8m", "scissor_rough_13m", "mast_6m"))
def test_cylinders_and_hoses_at_every_size(start):
    """Every size at the ends of its range, seven poses each: a cylinder stays between its shortest and longest, a hose, cable or chain keeps its length, a wheel's angles are sound."""
    rnd = np.random.default_rng(891)
    for sp in ends(start):
        lay = F.FRAME.layout(sp)
        assert not lay.clashes, [c.text for c in lay.clashes]
        rig, arm, long = lay.rig, lay.has.get("arm"), {}
        size = rig.sizes()
        for _ in range(7):
            p = {q.id: float(rnd.choice([q.lo, q.hi, rnd.uniform(q.lo, q.hi)])) for q in rig.moves}
            if arm and arm.poses(lay.v("arm"), rig.pose(p)):
                continue
            s = rig.solve(p)
            for c in rig.rams:
                d = np.linalg.norm(s.at(*c.b) - s.at(*c.a))
                assert size[c.id][0] - .001 < d < size[c.id][1] + .001, (sp["size"], c.id, d, size[c.id])
            for q in rig.lines:
                long.setdefault(q.id, []).append(np.linalg.norm(np.diff(np.asarray(q.path(s.at, s.p)), axis=0), axis=1).sum())
            if lay.plan.link:
                a, b = abs(s.value["wheel_fl"]), abs(s.value["wheel_fr"])
                assert max(a, b) < 55 and (max(a, b) < 3 or max(a, b) > min(a, b))
        for k, d in long.items():
            assert max(d) < min(d) * 1.02 + .002, (sp["size"], k, min(d), max(d))


@pytest.mark.parametrize("start", ("scissor_10m",))
def test_triangles_of_the_whole_machine(start):
    lay = stood(start)
    for level, most in (("close", 200000), ("near", 60000), ("light", 6000)):
        assert sum(len(p.T) for pc in lay.pieces() for p in shape(pc, level).parts) <= most, level
