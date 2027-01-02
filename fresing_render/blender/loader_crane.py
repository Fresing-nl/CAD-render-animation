"""A truck crane lifts something, in the project (task 0897b).

The solver is ``core/loader_crane_move.py`` (where the crane, the hook and the thing are at every frame, or a sentence why not), the pieces that move are
``core/vehicles/cranes/moving.py``. This module joins them to the scene:

**The crane's pieces** (``follow``)
    a truck whose crane "Stands" as "Folded, ready to lift something" draws only what stands on its frame; its legs and booms are objects of their own on
    the truck (``BODY``), folded. ``vehicles.change`` / ``add`` call ``follow``: another size makes them anew, another way of standing takes them away.
    Its hoses are lines held by the pieces they lie on (Hook modifiers), drawn as tubes by Geometry Nodes. No joints: nothing to set by hand.
**The heights** (``heights_of``)
    what stands round the truck, looked at from above once per Build (``ground_drag.Ground``); what the crane lifts is put in as its box where it is then.
**Build** (``prepare``, ``bake``, ``cleared``: the hooks of ``steps/truck_crane.py``)
    the truck's steps are worked out one after another – each goes on from where the last one left the crane and the things. Every piece, the thing and its
    slings (``loader_crane_gear.py``) get a key at every frame. Nothing runs in Python while it plays.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from types import SimpleNamespace

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, StringProperty
from mathutils import Matrix

from ..core import loader_crane_move as L
from ..core.vehicles import bake as VB
from ..core.vehicles import truck_frame as F
from ..core.vehicles.cranes import loader
from ..core.vehicles.cranes import moving as M
from . import build, units_fields, vehicles

BODY = "fr_crane_body"              # on a piece of a crane that moves: which one
KEY = "fr_crane_key"                # ... and the choices it was made from
HOME = "fr_crane_home"              # on a thing that is lifted while a Build stands: its own place (JSON)
READY = "moving"                    # the crane's way of standing
HOOK = "FR crane hose"
TUBE = "FR crane hoses"
CELL = .12                          # m of the map of heights
GUESS = 300.0                       # kg per m³ of a thing's box, when nobody typed its weight
SKIP = "fr_crane_gear"              # on the slings (``loader_crane_gear.MARK``)

STEP_PROPS = {
    "crane_job": EnumProperty(name="Does", description="What the truck's crane does in this step", default="LIFT", items=[
        ("LIFT", "Lift something", "Takes one thing to another place. A folded crane puts its legs out and unfolds first", "TRIA_UP", 1),
        ("OPEN", "Set up the crane", "Legs out and down, booms unfolded: ready over the side of the truck", "MOD_SIMPLEDEFORM", 0),
        ("FOLD", "Fold the crane", "The booms back over the truck, the legs in: ready for the road", "FILE_REFRESH", 2)]),
    "crane_truck": StringProperty(name="Truck", description="The truck whose crane works in this step"),
    "crane_thing": StringProperty(name="Lifts", description="What it lifts: a machine or a prop"),
    "crane_to": FloatVectorProperty(name="To", description="Where the thing comes to stand: the middle of its underside", size=3, subtype="TRANSLATION", unit="LENGTH"),
    "crane_turn": FloatProperty(name="Turned by", description="How far the thing is turned on the way, seen from above, + to the left", default=0.0, min=-math.tau, max=math.tau, subtype="ANGLE"),
    "crane_height": units_fields.shown_in(FloatProperty(name="At least so high", description="The thing travels at least so high over where it stood. 0: just over "
                                                        "what stands in between", default=0.0, min=0.0, soft_max=10.0, unit="LENGTH"), "distance"),
    "crane_speed": FloatProperty(name="Speed", description="1 = as a brisk driver works it; 0.5 takes twice as long", default=1.0, min=0.1, max=4.0, step=10),
    "crane_side": EnumProperty(name="Goes round", description="The way round, for a crane that can turn both ways (one at the truck's rear)", default="AUTO", items=[
        ("AUTO", "The shorter way", "The shorter way round, the other one when something stands in it", 0),
        ("LEFT", "To the left", "Seen from above, against the clock", 1), ("RIGHT", "To the right", "Seen from above, with the clock", 2)]),
    "crane_gear": EnumProperty(name="Hangs in", description="What the thing hangs in under the hook", default="AUTO", items=[
        ("AUTO", "As it fits", "Straps for what stands on a pallet or is called a crate, box or bag, chains for the rest", 0),
        ("CHAINS", "Chains", "Four chains to its upper corners", 1), ("STRAPS", "Straps", "Two straps round under it", 2),
        ("FORK", "Pallet fork", "A fork with its tines under the pallet", 3)]),
    "crane_weight": FloatProperty(name="Weight (t)", description="What the thing weighs, in tonnes. 0: guessed from its size", default=0.0, min=0.0, soft_max=20.0, precision=2, step=10),
    "crane_swing": EnumProperty(name="Swings", description="How the load swings on the hook", default="CALM", items=[
        ("NONE", "Not at all", "It hangs straight down at every picture", 0), ("CALM", "A little", "As with a careful driver", 1), ("LIVELY", "More", "As with one in a hurry", 2)]),
}


# ------------------------------------------------------------------------------------------------ the truck and its crane
@dataclass
class Truck:
    root: object
    v: object                       # the crane's choices
    crane: M.Crane
    at: np.ndarray                  # (4, 4): the crane's axes in the truck's


def spec_of(root) -> dict | None:
    try:
        if root is None or not vehicles.is_vehicle(root):
            return None
        sp = vehicles.spec(root)
        if sp.get("kind") == "truck" and F.crane_of(sp) and sp.get("crane_mount") != "off":
            return sp
        return None
    except (ValueError, KeyError):
        return None


def truck_of(ob):
    """The truck with a crane an object belongs to, or None."""
    root = vehicles.of(ob)
    return root if root is not None and spec_of(root) is not None else None


def trucks(scene) -> list:
    return [r for r in vehicles.vehicles(scene) if spec_of(r) is not None]


def of(root) -> Truck:
    sp = vehicles.spec(root)
    lay = F.FRAME.layout(sp)
    c = M.crane_of(lay.crane_v)
    at = np.eye(4)
    at[:3, 3] = lay.crane_x + c.axis[0], c.axis[1], lay.frame_z + lay.crane_z
    return Truck(root, lay.crane_v, c, at)


def is_ready(root) -> bool:
    sp = spec_of(root)
    return sp is not None and sp.get("crane_pose") == READY


def pieces_of(root) -> dict:
    """{body or hose: object} of a truck's crane."""
    return {o[BODY]: o for o in root.children if BODY in o}


def make_ready(scene, root) -> None:
    """The crane of the truck becomes one that moves. ValueError in words when it cannot."""
    if not is_ready(root):
        vehicles.change(scene, root, crane_pose=READY, crane_legs="auto")
    elif not pieces_of(root):
        follow(scene, root)


def follow(scene, root) -> None:
    """The pieces that move as the truck's choices say: made, made anew, painted, or taken away."""
    have = pieces_of(root)
    if not is_ready(root):
        if have:
            _take_away(have.values())
        return
    sp = vehicles.spec(root)
    t = of(root)
    key = M.key_of(t.v)
    if not have or any(o.get(KEY) != key for o in have.values()):
        _take_away(have.values())
        have = _make(scene, t, key)
    vals = vehicles.numbers(sp, vehicles._library(sp, root.type != "MESH"))
    for o in have.values():
        for k, x in vals.items():
            o[k] = x
        o.update_tag()


def _take_away(obs) -> None:
    obs = list(obs)
    meshes = {o.data for o in obs if o.type == "MESH"}
    bpy.data.batch_remove(obs)
    bpy.data.batch_remove([m for m in meshes if m is not None and not m.users])


def _make(scene, t: Truck, key: str) -> dict:
    parts, hoses, rest = M.bodies(t.v, "near")
    col, out = vehicles._collection(scene), {}
    shared = {m[BODY]: m for m in bpy.data.meshes if m.get(KEY) == key and BODY in m and m.library is None}
    for body, ps in parts.items():
        W = t.at @ rest[body]
        me = shared.get(body)
        if me is None:
            where = {id(p): p.V @ W[:3, :3].T + W[:3, 3] for p in ps}
            a, names = VB._arrays(ps, SimpleNamespace(axles=[]), where)
            a["spray"][:] = 0.0
            me = vehicles._mesh(f"FR crane {body}", a, names, [])
            me[KEY], me[BODY] = key, body
        out[body] = _object(col, t, f"{t.root.name} crane {body}", me, body, key, W)
    if t.crane.winch:
        for body in dict.fromkeys(b for h in hoses for b in h.on if b not in out):
            marker = _object(col, t, f"{t.root.name} crane {body}", None, body, key, t.at @ rest[body])
            marker.empty_display_size = .001
            marker.hide_select = True
            out[body] = marker
        out["coil"] = _coil(col, t, key, rest)
    for i, h in enumerate(hoses):
        name = "line" if h.name == "HOIST ROPE" else f"hose{i + 1}"
        out[name] = _hose(col, t, h, name, key, rest)
    return out


def _object(col, t, name, me, body, key, W):
    ob = bpy.data.objects.new(name, me)
    ob[BODY], ob[KEY] = body, key
    ob.parent = t.root
    ob.matrix_basis = Matrix(W.tolist())
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True, True, True)
    col.objects.link(ob)
    return ob


def _coil(col, t, key, rest):
    """The very path that sets the turn of the drum, trimmed by length."""
    from ..core import spool
    from . import loader_crane_gear as G
    w = t.crane.winch
    line = M.hoist.path(w)
    p, _ = spool.polyline(line, 0, line.total, .0007)
    me = bpy.data.meshes.new("FR winding")
    me.from_pydata(np.stack((p[:, 0], p[:, 2], -p[:, 1]), 1).tolist(), [(i, i+1) for i in range(len(p)-1)], [])
    me.materials.append(vehicles.material("steel"))
    ob = _object(col, t, f"{t.root.name} wound rope", me, "coil", key, t.at @ rest["drum"])
    md = ob.modifiers.new(TUBE, "NODES")
    md.node_group, md.show_expanded = G.hoses(coil=True), False
    G.put(md, "Radius", w.d/2)
    G.put(md, "Material", me.materials[0])
    G.put(md, "Length", float(M.hoist.winding(t.crane, M.folded(t.crane))[0][0]))
    return ob


def _hose(col, t: Truck, h, name, key, rest):
    """Hoses as lines whose points hang on the pieces."""
    m, k = h.lines.shape[:2]
    P = np.concatenate([(rest[b] @ np.c_[h.lines[:, i], np.ones(m)].T).T[None, :, :3] for i, b in enumerate(h.on)]).transpose(1, 0, 2)
    me = bpy.data.meshes.new(f"FR crane {name}")
    me.from_pydata(P.reshape(-1, 3).tolist(), [(q * k + i, q * k + i + 1) for q in range(m) for i in range(k - 1)], [])
    me.materials.append(vehicles.material(h.mat))
    me[KEY] = key
    ob = _object(col, t, f"{t.root.name} crane {name}", me, name, key, t.at)
    pieces = {o[BODY]: o for o in t.root.children if BODY in o}
    for b in dict.fromkeys(h.on):
        g = ob.vertex_groups.new(name=b)
        g.add([q * k + i for q in range(m) for i, x in enumerate(h.on) if x == b], 1.0, "REPLACE")
        md = ob.modifiers.new(f"{HOOK} {b}", "HOOK")
        md.object, md.vertex_group, md.falloff_type, md.strength, md.show_expanded = pieces[b], b, "NONE", 1.0, False
        md.matrix_inverse = Matrix((np.linalg.inv(t.at @ rest[b]) @ t.at).tolist())
    from . import loader_crane_gear as G
    md = ob.modifiers.new(TUBE, "NODES")
    md.node_group, md.show_expanded = G.hoses(), False
    G.put(md, "Radius", h.r)
    G.put(md, "Material", me.materials[0])
    return ob


def pose(root, st: M.State) -> None:
    """The crane as one state of it (the first row)."""
    t, have = of(root), pieces_of(root)
    bodies = M.poses(t.crane, st.row(0))
    if "coil" in have:
        from . import loader_crane_gear as G
        bodies["coil"] = bodies["drum"]
        G.put(have["coil"].modifiers[TUBE], "Length", float(M.hoist.winding(t.crane, st.row(0))[0][0]))
    for b, W in bodies.items():
        if b in have:
            have[b].matrix_basis = Matrix((t.at @ W[0]).tolist())


# ------------------------------------------------------------------------------------------------ what stands round it
def places(scene, t: Truck, W, skip, names_of) -> L.Heights:
    """The heights round the crane in its own axes; ``W`` = the crane's axes in the world, ``skip`` = what does not count (it moves)."""
    from . import ground_drag as GD
    ground = GD.Ground(scene, skip)
    reach = t.crane.reach + 2.5
    h = L.Heights.flat(-t.crane.frame_z, reach, CELL)
    n, m = h.z.shape
    X, Y = np.meshgrid(h.x0 + (np.arange(n) + .5) * h.cell, h.y0 + (np.arange(m) + .5) * h.cell, indexing="ij")
    near = np.hypot(X, Y) <= reach + 1
    xy = np.c_[X[near], Y[near]] @ W[:2, :2].T + W[:2, 3]
    z, who = ground.under(xy, float(W[2, 3]) + 60.0)
    names, index = [], {}
    for w in np.unique(who).tolist():
        nm = names_of(ground, w)
        index[w] = -1 if not nm else names.index(nm) if nm in names else (names.append(nm) or len(names) - 1)
    h.z[near] = z - W[2, 3]
    h.who[near] = [index[w] for w in who.tolist()]
    h.names = names
    h.own = shown(t.root)
    h.ground = ground
    _thin(h, ground, t, W, reach, names_of)
    return h


THIN = 300_000                      # edges: a denser shape is looked at by its surface alone


def _thin(h, ground, t: Truck, W, reach, names_of) -> None:
    """The edges of what stands round: a rail or a mirror between two looks down."""
    inv = np.linalg.inv(np.array(W, float))
    mid = np.array(W, float)[:2, 3]
    if not len(ground.objs):
        return
    d = np.maximum(np.maximum(ground.lo[:, :2] - mid, mid - ground.hi[:, :2]), 0)
    parts: dict = {}
    for i in np.flatnonzero(np.hypot(d[:, 0], d[:, 1]) < reach).tolist():
        ob, inst = ground.objs[i]
        me, M = inst if inst is not None else (ob.data, ob.matrix_world)
        if inst is None and (ob.type != "MESH" or len(ob.modifiers)) or not 0 < len(me.edges) <= THIN:
            continue
        if me.name not in parts:
            co, E = np.empty(3 * len(me.vertices), "f4"), np.empty(2 * len(me.edges), "i4")
            me.vertices.foreach_get("co", co)
            me.edges.foreach_get("vertices", E)
            parts[me.name] = co.reshape(-1, 3), E.reshape(-1, 2)
        co, E = parts[me.name]
        M = inv @ np.array(M, float)
        P = co @ M[:3, :3].T + M[:3, 3]
        h.edges(P[E[:, 0]], P[E[:, 1]], vehicles.of(ob) == t.root, names_of(ground, i))


def shown(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def _names(ground, w: int) -> str:
    from . import world
    if w < 0:
        return ""
    ob = ground.objs[w][0]
    root = vehicles.of(ob)
    if root is not None:
        return shown(root)
    if ob.name == world.FLOOR_NAME or ob.get("fr_env") is not None:
        return ""
    top = build.model_root_of(ob) if ob.get(build.PROP_KIND) in build.MODEL_KINDS else None
    return shown(top or ob)


def points_of(scene, ob) -> tuple:
    """(points, triangles) of a thing's shapes in the world."""
    from . import ground_drag as GD
    out, T, n = [], [], 0
    for c, W, lo, hi, evaluated in GD._shapes(scene, list(GD.members(scene, [ob]).values())):
        W = np.array(W, float)
        if evaluated or len(c.data.vertices) > 200_000:
            p, t = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float), BOX
        else:
            p, t = GD._points_of(c.data), GD._tris_of(c.data)
        out.append(p @ W[:3, :3].T + W[:3, 3])
        T.append(t + n)
        n += len(p)
    if not out:
        raise L.No(f"'{shown(ob)}' shows nothing to lift")
    return np.concatenate(out), np.concatenate(T)


BOX = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
SOFT = ("pallet", "euro", "crate", "box", "bag", "sack", "carton", "ibc", "tote", "bale", "stack")


def gear_of(b, ob) -> str:
    """Chains, straps or the fork: what was picked, or what fits by the thing's name."""
    if b.crane_gear != "AUTO":
        return b.crane_gear
    words = shown(ob).lower()
    return "STRAPS" if any(w in words for w in SOFT) else "CHAINS"


def thing_in(scene, ob, C, world, b, P) -> tuple:
    """(the thing in the crane's axes, its points in its own frame). ``C`` = world -> crane; ``world`` = where it is now (its matrix); ``P`` = its points
    where it stands without a Build."""
    D = C @ np.array(world, float) @ np.linalg.inv(np.array(ob.matrix_world, float))
    Q = P @ D[:3, :3].T + D[:3, 3]
    A = C @ np.array(world, float)
    axes = [A[:2, i] / max(np.linalg.norm(A[:3, i]), 1e-9) for i in range(3)]
    x = max(axes[:2], key=np.linalg.norm) if np.linalg.norm(axes[0]) < .5 else axes[0]
    yaw = math.atan2(x[1], x[0])
    c, s = math.cos(yaw), math.sin(yaw)
    own = np.c_[Q[:, 0] * c + Q[:, 1] * s, Q[:, 1] * c - Q[:, 0] * s, Q[:, 2]]
    lo, hi = own.min(0), own.max(0)
    mid = (lo + hi) / 2
    hx, hy, high = (max(float(q), .02) for q in (hi - lo) / 2 * (1, 1, 2))
    kg = b.crane_weight * 1000 or max(8 * hx * hy * high / 2 * GUESS, 5.0)
    return L.Thing(shown(ob), mid[0] * c - mid[1] * s, mid[0] * s + mid[1] * c, lo[2], hx, hy, high, yaw, kg, not b.crane_weight), own - (mid[0], mid[1], hi[2])


# ------------------------------------------------------------------------------------------------ the steps of one Build
@dataclass
class Run:
    """What the steps of one animation leave behind for the next: a truck's crane, the things' places."""
    states: dict = field(default_factory=dict)              # truck -> State
    grounds: dict = field(default_factory=dict)             # truck -> (its place, Heights)
    worlds: dict = field(default_factory=dict)              # thing -> its matrix now
    points: dict = field(default_factory=dict)              # thing -> its points and triangles
    gears: dict = field(default_factory=dict)               # (thing, kind, weight, crane) -> Gear


@dataclass
class Job:
    truck: str
    at: np.ndarray                                          # the crane's axes in the world
    motion: L.Motion
    thing: str = ""
    was: np.ndarray | None = None                           # the thing's matrix before
    box: L.Thing | None = None
    to: L.Place | None = None
    gear_shape: object = None
    mount: np.ndarray | None = None


_RUN: dict = {}                     # animation -> Run
_JOBS: dict = {}                    # step -> Job


def steps_of(anim) -> list:
    return [b for b in anim.blocks if b.kind == "TRUCK_CRANE" and b.enabled]


def label(b) -> str:
    if b.crane_job == "OPEN":
        return "Set up the crane"
    if b.crane_job == "FOLD":
        return "Fold the crane"
    ob = bpy.data.objects.get(b.crane_thing)
    return f"Lift {shown(ob) if ob is not None else b.crane_thing or 'something'}"


def problem(scene, b) -> str:
    """Why a step cannot run, in words, or ""."""
    root = scene.objects.get(b.crane_truck)
    if root is None or spec_of(root) is None:
        return f"the truck '{b.crane_truck}' is gone, or has no crane any more" if b.crane_truck else "pick a truck with a crane"
    if not is_ready(root):
        return f"the crane of '{shown(root)}' was given another way of standing: choose 'Folded, ready to lift something' again"
    if b.crane_job == "LIFT" and scene.objects.get(b.crane_thing) is None:
        return f"'{b.crane_thing}' is gone – pick another thing to lift" if b.crane_thing else "pick what it lifts"
    return ""


def _moving_names(scene, anim, root) -> set:
    """What is no ground for this crane: its own pieces, everything the film's cranes lift, their slings, what drives."""
    from . import drive
    from . import ground_drag as GD
    out = {o.name for o in root.children if BODY in o} | {o.name for o in scene.objects if SKIP in o}
    things = [ob for ob in (scene.objects.get(b.crane_thing) for b in steps_of(anim) if b.crane_job == "LIFT") if ob is not None]
    if things:
        out |= set(GD.members(scene, things))
    out |= drive.moving(scene)
    return out - {root.name} - {o.name for o in vehicles._own_objects(root)}


def _world_of_truck(scene, anim, b, root) -> np.ndarray:
    """Where the truck stands when the step starts: where a Drive before it ends."""
    from . import drive
    W = drive.home_world(scene, root) if root.name in drive.driven_names() else np.array(root.matrix_world, float)
    for x in anim.blocks:
        if x.as_pointer() == b.as_pointer():
            break
        if x.kind == "DRIVE" and x.enabled:
            item = drive.get(scene, x.drive)
            got = drive._READY.get(x.as_pointer())
            if item is not None and item.thing == root and got is not None:
                W = np.asarray(got[2][-1], float) @ drive.standing(item, W)
    n = np.linalg.norm(W[:3, :3], axis=0)
    W = W.copy()
    W[:3, :3] /= n
    return W


def _start(scene, anim, b) -> Run:
    first = next(iter(steps_of(anim)), None)
    key = anim.as_pointer()
    if key not in _RUN or first is None or first.as_pointer() == b.as_pointer():
        _RUN[key] = Run()
    return _RUN[key]


def work_out(scene, anim, b, fps: float, run: Run | None = None) -> Job:
    """One step from where the ones before it left things. ``L.No`` with a sentence when it cannot be."""
    from . import loader_crane_gear as G
    run = _start(scene, anim, b) if run is None else run
    why = problem(scene, b)
    if why:
        raise L.No(why[0].upper() + why[1:])
    root = scene.objects.get(b.crane_truck)
    t = of(root)
    if not pieces_of(root):
        follow(scene, root)
    W = _world_of_truck(scene, anim, b, root) @ t.at
    lean = math.degrees(math.acos(min(1.0, W[2, 2])))
    if lean > L.TILT:
        raise L.No(f"'{shown(root)}' stands {lean:.0f}° aslant: a truck crane works from level ground")
    W = W.copy()
    head = math.atan2(W[1, 0], W[0, 0])
    level = np.eye(4)
    level[:2, :2] = [[math.cos(head), -math.sin(head)], [math.sin(head), math.cos(head)]]
    level[:3, 3] = W[:3, 3]
    # The legs level the working assembly. Leave the chassis where Drive put it.
    mount = t.at @ np.linalg.inv(W) @ level if t.crane.winch else t.at
    if t.crane.winch:
        W = level
    got = run.grounds.get(root.name)
    if got is None or not np.allclose(got[0], W, atol=1e-4):
        got = run.grounds[root.name] = (W, places(scene, t, level, _moving_names(scene, anim, root), _names))
    C = np.linalg.inv(level)
    base = got[1].copy()
    # everything the film lifts stands where it is now
    boxes = {}
    for x in steps_of(anim):
        ob = scene.objects.get(x.crane_thing) if x.crane_job == "LIFT" else None
        if ob is None or ob.name in boxes:
            continue
        if ob.name not in run.points:
            run.points[ob.name] = points_of(scene, ob)
        boxes[ob.name] = thing_in(scene, ob, C, run.worlds.get(ob.name, np.array(ob.matrix_world, float)), x if ob.name != b.crane_thing else b, run.points[ob.name][0])
    me = b.crane_thing if b.crane_job == "LIFT" else ""
    for name, (q, _own) in boxes.items():
        if name != me:
            base.box(q.x, q.y, q.hx, q.hy, q.yaw, q.top, q.name)
    start = run.states.get(root.name)
    if start is None:
        start = L.ready_row(t.crane)
    way = L.Way(b.crane_speed, b.crane_height, b.crane_side, "" if b.crane_swing == "NONE" else b.crane_swing)
    if b.crane_job == "OPEN":
        if not L.is_folded(t.crane, start):
            m = L.Motion(L.still(start, .2, fps))
        else:
            m = L.setup(t.crane, base, way, fps)
        job = Job(root.name, W, m)
    elif b.crane_job == "FOLD":
        job = Job(root.name, W, L.fold(t.crane, base, start, way, fps))
    else:
        ob = scene.objects.get(b.crane_thing)
        q, own = boxes[ob.name]
        kind = gear_of(b, ob)
        key = ob.name, kind, round(q.kg, 1), round(t.crane.k, 3)
        if key not in run.gears:
            run.gears[key] = G.make(kind, q, own, run.points[ob.name][1], t.crane.k)
        q = G.with_gear(q, kind, run.gears[key])
        p = C @ np.array([*b.crane_to, 1.0])
        to = L.Place(float(p[0]), float(p[1]), float(p[2]), q.yaw + b.crane_turn)
        m = L.lift(t.crane, base, start, q, to, way, fps)
        if t.crane.winch and b == next((x for x in reversed(steps_of(anim)) if x.crane_truck == root.name), None):
            # One click pair, one step. A further pickup takes over this return
            # to the road pose, so the legs stay out between loads.
            room = L._with(t.crane, base, q, to)
            back = L.fold(t.crane, room.h, m.last, way, fps)
            m.finish_with(back)
        was = run.worlds.get(ob.name, np.array(ob.matrix_world, float))
        job = Job(root.name, W, m, ob.name, was, q, to, run.gears[key])
        run.worlds[ob.name] = W @ m.load[-1] @ np.linalg.inv(W) @ was
    job.mount = mount
    run.states[root.name] = job.motion.last
    return job


def read(scene, b, before) -> None:
    """Its length, put on the time line after the steps ``before``: the way is worked out from where they leave the crane and the things."""
    from . import animation, vessel_motion
    anim = animation.anim_of_block(scene, b)
    fps = animation.fps_of(anim)
    run, seconds = Run(), .1
    with vessel_motion.at_rest(scene):
        for x in [x for x in before if x.kind == b.kind and x.enabled] + [b]:
            try:
                seconds = max((len(work_out(scene, anim, x, fps, run).motion) - 1) / fps, .04)
            except L.No:
                seconds = .1                                            # (as Build does; Build says why)
    b.duration = seconds


def prepare(scene, anim, b, warnings) -> None:
    """Before the steps are timed: how long it takes comes from the way."""
    from . import animation, vessel_motion
    _JOBS.pop(b.as_pointer(), None)
    fps = animation.fps_of(anim)
    try:
        with vessel_motion.at_rest(scene):
            job = work_out(scene, anim, b, fps)
    except L.No as exc:
        warnings.append(f"'{animation.block_label(b)}': {exc}")
        b.duration = .1
        return
    _JOBS[b.as_pointer()] = job
    b.duration = max((len(job.motion) - 1) / fps, .04)


def bake(k, b, f0, _f1) -> None:
    """The keys of the crane, of the thing and of its slings."""
    job = _JOBS.pop(b.as_pointer(), None)
    if job is None:
        return
    root = k.scene.objects.get(job.truck)
    t = of(root)
    m = job.motion
    have = pieces_of(root)
    bodies = M.poses(t.crane, m.st)
    if "coil" in have:
        from . import animation, loader_crane_gear as G
        bodies["coil"] = bodies["drum"]
        coil = have["coil"]
        slot = vehicles._slot(coil.modifiers[TUBE], "Length")
        if not hasattr(k, "winding"):
            k.winding = {}
        rows = k.winding.setdefault(coil.name, [])
        rows[:] = [r for r in rows if r[0] < f0]
        rows.extend(G._few(f0, M.hoist.winding(t.crane, m.st)[0]))
        animation._write(animation._channelbag(coil, "OBJECT"), slot.path_from_id("value"), 0, rows)
    for body, P in bodies.items():
        if body in have:
            _keys(k, have[body], f0, job.mount @ P)
    if job.thing:
        ob = k.scene.objects.get(job.thing)
        if HOME not in ob:
            ob[HOME] = json.dumps([v for row in ob.matrix_basis for v in row] + [ob.rotation_mode])
        up = np.array(ob.matrix_world @ ob.matrix_basis.inverted_safe(), float)
        way = job.at @ m.load @ np.linalg.inv(job.at) @ job.was
        keys = _keys(k, ob, f0, np.linalg.inv(up) @ way, m.marks["leaves"], m.marks["stands"])
        if ob.get(build.PROP_KIND) in build.MODEL_KINDS and not ob.get(build.PROP_ROOT):
            k.ostate[ob.name] = keys[-1][1]
        from . import loader_crane_gear as G
        if not hasattr(k, "crane_sets"):
            k.crane_sets = []
        G.bake(k, b, job, t, f0, len(k.crane_sets))
        G.shown(k.crane_sets)
    k.last_key = max(k.last_key, f0 + len(m) - 1)


def _keys(k, ob, f0: int, B, first: int = 0, last: int | None = None) -> list:
    """Its place at every frame (``B`` = its own matrices); where it stands still only at the ends."""
    from .drive import _as_keyed
    last = len(B) - 1 if last is None else min(last, len(B) - 1)
    rest = np.array(build.rest_basis(ob), float)
    D = _as_keyed(ob, rest, np.linalg.inv(rest) @ B)
    same = np.r_[False, np.abs(np.diff(D, axis=0)).max((1, 2)) < 1e-7] if len(D) > 1 else np.zeros(1, bool)
    keep = ~(same & np.r_[same[1:], False])
    keep[[first, last]] = True
    keep[:first] = keep[last + 1:] = False
    keys = k.okeys.setdefault(ob.name, [])
    keys[:] = [q for q in keys if q[0] < f0 + first]
    rows = np.nonzero(keep)[0].tolist()
    if not keys and f0 + first > 1:
        keys.append((1, Matrix(D[first].tolist()), "CONSTANT", "AUTO"))
    keys += [(f0 + i, Matrix(D[i].tolist()), "LINEAR", "AUTO") for i in rows]
    keys[-1] = (*keys[-1][:2], "CONSTANT", "AUTO")
    return keys


def cleared(scene) -> None:
    """Stop, or Build's own clear: the crane folded, the things where they stood, no slings."""
    _RUN.clear()
    from . import loader_crane_gear as G
    for root in trucks(scene):
        if is_ready(root) and pieces_of(root):
            pose(root, M.folded(of(root).crane))
    for ob in [o for o in scene.objects if HOME in o]:
        try:
            m = json.loads(ob[HOME])
            ob.rotation_mode = m[16]
            ob.matrix_basis = Matrix([m[i:i + 4] for i in (0, 4, 8, 12)])
        except (ValueError, IndexError, TypeError):
            pass
        del ob[HOME]
    G.remove(scene)


# ------------------------------------------------------------------------------------------------ what the buttons do
def under(scene, ob, x: float, y: float, z: float, turn: float = 0.0, skip=()) -> float:
    """What the thing comes to stand on at a place: the highest under its underside, looked at from a little above ``z``."""
    from . import ground_drag as GD
    P = points_of(scene, ob)[0]
    M4 = np.array(ob.matrix_world, float)
    head = math.atan2(M4[1, 0], M4[0, 0])
    c, s = math.cos(head), math.sin(head)
    u, w = P[:, 0] * c + P[:, 1] * s, P[:, 1] * c - P[:, 0] * s
    hx, hy = max(float(np.ptp(u)) / 2 - .02, .01), max(float(np.ptp(w)) / 2 - .02, .01)
    X, Y = np.meshgrid(np.linspace(-hx, hx, 7), np.linspace(-hy, hy, 7))
    a = head + turn
    xy = np.c_[X.ravel() * math.cos(a) - Y.ravel() * math.sin(a) + x, X.ravel() * math.sin(a) + Y.ravel() * math.cos(a) + y]
    got, _who = GD.Ground(scene, set(GD.members(scene, [ob])) | set(skip)).under(xy, z + .25)
    return float(got.max())


def check_thing(scene, root, ob) -> str:
    """Why the crane cannot take this, or ""."""
    from . import drive
    if ob is None:
        return "Click the thing to lift: a machine or a prop"
    if vehicles.of(ob) == root:
        return "That is the truck itself: click what it lifts"
    return drive.check_thing(scene, ob) if vehicles.of(ob) is None else ""


def add_lift(scene, root, ob, to, turn: float = 0.0):
    """The steps for one more thing: one Lift, with a separate Fold for a plain hook. (animation, step)"""
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    mine = [i for i, b in enumerate(a.blocks) if b.kind == "TRUCK_CRANE" and b.crane_truck == root.name]
    folds = bool(mine) and a.blocks[mine[-1]].crane_job == "FOLD"
    last = mine[-2 if folds and len(mine) > 1 else -1] if mine else None
    b = _new(a, root, "LIFT")
    if last is not None:                                                 # (the list grew: look it up again)
        q = a.blocks[last]
        b.crane_speed, b.crane_swing = q.crane_speed, q.crane_swing
    b.crane_thing, b.crane_to, b.crane_turn = ob.name, to, turn
    i = len(a.blocks) - 1
    if folds:
        a.blocks.move(i, mine[-1])
        i = mine[-1]
    elif not of(root).crane.winch:
        _new(a, root, "FOLD")
    a.blocks_index = i
    animation.resolve_times(a)
    return a, a.blocks[i]


def _new(a, root, job: str):
    from . import animation
    end = max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    b.kind, b.crane_job, b.crane_truck = "TRUCK_CRANE", job, root.name
    b.start, b.start_rule = round(end, 2), "AFTER"
    return b


def drop_lift(scene, a, b, was: dict, new: bool) -> None:
    """Takes back what ``add_lift`` did, and the way the crane stood before."""
    root = scene.objects.get(b.crane_truck)
    i = next(i for i, x in enumerate(a.blocks) if x.as_pointer() == b.as_pointer())
    a.blocks.remove(i)
    if not any(x.crane_job != "FOLD" for x in steps_of(a) if x.crane_truck == root.name):
        for k in reversed([k for k, x in enumerate(a.blocks) if x.kind == "TRUCK_CRANE" and x.crane_truck == root.name]):
            a.blocks.remove(k)
        if was.get("crane_pose") != READY:
            vehicles.change(scene, root, **{k: was[k] for k in ("crane_pose", "crane_legs") if k in was})
    if new and not len(a.blocks):
        scene.fresing.animations.remove(len(scene.fresing.animations) - 1)
        scene.fresing.animations_index = max(0, len(scene.fresing.animations) - 1)
    else:
        a.blocks_index = max(0, min(a.blocks_index, len(a.blocks) - 1))


def class_words(root) -> str:
    """"A crane of 18 tm, up to 9.7 m from its column" for the panel."""
    c = of(root).crane
    return f"A crane of {c.tonne_m:g} tm. It reaches about {c.reach:.1f} m from its column. No lifting plan: an estimate from its class."


def after(scene, a, before=None):
    """What the steps of a film leave behind (``Run``), up to the step ``before``; a step that cannot run changes nothing."""
    from . import animation, vessel_motion
    fps = animation.fps_of(a)
    _RUN.pop(a.as_pointer(), None)
    with vessel_motion.at_rest(scene):
        for b in steps_of(a):
            if before is not None and b.as_pointer() == before.as_pointer():
                break
            try:
                work_out(scene, a, b, fps)
            except L.No:
                pass
    return _RUN.pop(a.as_pointer(), None)


_SAID: dict = {}                    # {what a step asks: the estimate of its weight and reach}


def _asked(b) -> tuple:
    return b.crane_truck, b.crane_thing, tuple(round(v, 3) for v in b.crane_to), round(b.crane_weight, 3)


def estimate(b) -> str:
    """What the last try said of the weight and the reach of this lift; "" before it was tried as it stands now."""
    return _SAID.get(_asked(b), "")


def try_out(scene, a, upto) -> str:
    """Works the truck's steps out as Build will: the sentence why ``upto`` cannot be, or "". Every step gets its length."""
    from . import animation, vessel_motion
    fps = animation.fps_of(a)
    _RUN.pop(a.as_pointer(), None)
    out = ""
    with vessel_motion.at_rest(scene):
        for b in steps_of(a):
            try:
                job = work_out(scene, a, b, fps)
                b.duration = max((len(job.motion) - 1) / fps, .04)
                if job.thing:
                    _SAID[_asked(b)] = " ".join(job.motion.said)
            except L.No as exc:
                if b.as_pointer() == upto.as_pointer():
                    out = str(exc)
                    break
    _RUN.pop(a.as_pointer(), None)
    animation.resolve_times(a)
    return out
