"""Vehicles put down, changed and shuffled in the scene (task 0836g): the work behind ``ops_vehicles.py``, without a window or a mouse.

**One vehicle:** ``put(scene, sp, x, y, heading)`` – its wheels on the ground, leaning with it; ``turn_into`` – another one in its place. **Many:** ``make(scene, wishes)`` -> a set. A set is its wishes (``core/vehicles/many``) as
text in the scene (``SETS``); each of its vehicles says which set and place it belongs to and how it was put there (``BY``), so ``shuffle`` leaves
alone what was changed or moved by hand or carries something of the user's (``by_hand``), and what was deleted stays away. **The plain vehicles of the quay** (task 0815): ``swap_quay``.
"""
from __future__ import annotations

import json
import math
import zlib

import bpy
import numpy as np
from bpy.props import BoolProperty
from mathutils import Matrix, Vector

from ..core import lamps as core_lamps, vehicles as core
from ..core.vehicles import many as M, spec as SP
from ..core.vehicles.page import another                                    # noqa: F401 - used through here
from . import build, lamps, vehicle_ahead, vehicle_loads, vehicles as B, vessel_motion

SETS = "fr_vehicle_sets"            # on the scene: {id: {"ask": text, "gone": [places], "said": words}}
BY = "fr_vehicle_by"                # on a vehicle of a set: [set, place, how it was put there]
CARS = "fr_quay_cars"               # on the surroundings' root: where the quay's plain vehicles stand
SLOPE = 0.2                          # as steep as a road or a ramp gets
STEP = .4                           # m: what a wheel climbs onto when a vehicle is put down
MOVED = .0005                       # m, and …
TURNED = math.radians(.005)         # … this much is a move by hand (a file rounds far less: places are 32-bit numbers)


# ---------------------------------------------------------------------------
# on the ground
# ---------------------------------------------------------------------------

def feet(sp: dict, meta: dict | None = None) -> np.ndarray:
    """Where it stands on the ground, in its own metres: under its first and last wheels; a trailer alone also on its legs."""
    size = SP.design_of(sp).size(sp)
    ax = (meta or {}).get("axles") or []
    xs = sorted({round(float(a["x"]), 3) for a in ax}) or [size.rear * .7, 0.0]
    half = max([float(a["y"]) for a in ax] or [size.width / 2 - .2])
    if SP.trait(sp, "hitch") is not None and size.front > 2.5 and max(xs) - min(xs) < 5:
        xs.append(size.front - 2.6)
    if len(xs) == 1:
        xs = [xs[0] - .5, xs[0] + .5]
    return np.array([(x, y) for x in (min(xs), max(xs)) for y in (-half, half)])


def ground_of(scene):
    """What there is to stand on now (once for many)."""
    from . import ground_drag
    bpy.context.view_layer.update()
    return ground_drag.Ground(scene, skip={o.name for o in B.vehicles(scene)})


def stand(ground, pts: np.ndarray, x: float, y: float, heading: float, start: float) -> Matrix:
    """The place of a vehicle with its ``feet`` on the ground at or below ``start``, as level or slanting as it is there."""
    c, s = math.cos(heading), math.sin(heading)
    q = np.stack([x + c * pts[:, 0] - s * pts[:, 1], y + s * pts[:, 0] + c * pts[:, 1]], 1)
    z, _who = ground.under(q, start + STEP)
    up = SLOPE * np.hypot(*(q - (x, y)).T)                              # up a slope the far wheel's ground lies above that: looked at once more
    for i in np.nonzero(z < start - up - STEP)[0]:
        higher, _w = ground.under(q[i:i + 1], start + STEP + up[i])
        if higher[0] > start - STEP:
            z[i] = higher[0]
    A = np.c_[np.ones(len(q)), q - (x, y)]
    (a, b, d), *_ = np.linalg.lstsq(A, z, rcond=None)
    n = Vector((-b, -d, 1.0)).normalized()
    f = Vector((c, s, 0.0))
    f = (f - n * f.dot(n)).normalized()
    R = Matrix((f, n.cross(f), n)).transposed().to_4x4()
    return Matrix.Translation((x, y, float(a))) @ R


def heading_of(root) -> float:
    f = root.matrix_world.to_3x3().col[0]
    return math.atan2(f[1], f[0])


def start_at(ground, x: float, y: float, z: float | None = None) -> float:
    """The height to look down from: the ground itself where there is a terrain, else ``z`` or the floor."""
    t = ground.terrain
    if t is not None:
        x0, y0, x1, y1 = t.rect
        if x0 <= x <= x1 and y0 <= y <= y1:
            return max(float(t.height(np.array([x]), np.array([y]))[0]), -1e9 if z is None else z)
    return ground.floor if z is None else z


def _meta(root) -> dict:
    return B.meta_of(B._library(B.spec(root), root.type != "MESH"))


def put(scene, sp: dict, x: float, y: float, heading: float = 0.0, z: float | None = None, ground=None, lights: bool = True, parts: bool = False):
    """A vehicle on the ground at (x, y) – its front axle's middle –, ``z`` = about how high that is; ``parts``: with wheels that turn. Returns its top object."""
    ground = ground or ground_of(scene)
    if lights:                                                            # (of many, ``make`` has seen to it)
        vehicle_ahead.ensure([sp], parts=parts)
    root = B.add(scene, sp, (x, y, 0.0), heading, parts=parts, lights=lights)
    root.matrix_world = stand(ground, feet(sp, _meta(root)), x, y, heading, start_at(ground, x, y, z))
    return root


def on_ground(root, ground) -> bool:
    """Does it stand on the ground (it was not lifted onto something, or into the air)?"""
    p = root.matrix_world.translation
    z, _w = ground.under([(p.x, p.y)], p.z + STEP)
    return abs(float(z[0]) - p.z) < .12


def stand_again(root, ground) -> None:
    p = root.matrix_world.translation.copy()
    root.matrix_world = stand(ground, feet(B.spec(root), _meta(root)), p.x, p.y, heading_of(root), p.z)


# ---------------------------------------------------------------------------
# another vehicle in its place
# ---------------------------------------------------------------------------

def turn_into(scene, root, sp: dict, ground=None, last: bool = True, *, change_lamps=False) -> dict:
    """``root`` becomes the vehicle ``sp``: its place, its direction, its lamps (unless chosen) and its number plate stay. A vehicle of another type
    keeps the middle of its place. Refused in words (``ValueError``) when it has joints."""
    old = B.spec(root)
    ground = ground or ground_of(scene)
    was_on = on_ground(root, ground)
    new = _keeping(old, sp, change_lamps)
    k0, k1 = SP.get(old["kind"]), SP.get(new["kind"])
    if not k1.plates:
        new.pop("plate", None)
    elif "plate" not in new:
        new["plate"] = core.paint.plate_text(new["seed"])
    shift = 0.0
    if k0 is None or k0.group != k1.group and SP.design_of(old) is not None:
        a, b = SP.design_of(old), SP.design_of(new).size(new)
        a = a.size(old) if a is not None else b
        shift = (a.front + a.rear) / 2 - (b.front + b.rear) / 2
    auto = root.name.partition(".")[0] == SP.title(old)[:59].partition(".")[0]      # (a name the user gave it stays)
    out = B.become(scene, root, new, last)
    if auto:
        root.name = SP.title(out)
    if shift:
        root.matrix_world = root.matrix_world @ Matrix.Translation((shift, 0, 0))
    if was_on and k1.group != "rail":                                     # (a rail vehicle stands on its track, whatever lies under that)
        stand_again(root, ground)
    return out


def _lights(scene, roots) -> None:
    """The real lights of these vehicles anew; everybody else keeps theirs."""
    from . import tree_maps
    with tree_maps.operation(reads=True):
        got = [o for r in roots for o in lamps.carriers(r)]
    if got:
        lamps.refresh(scene, got)


def on_axles(root) -> bool:
    """Is it a machine on its own axles by now (a truck with its trailer, one that is driven, 0847b / 0884c)? Its joints belong to its shape."""
    return root.get(build.PROP_KIND) in build.MODEL_KINDS and any(o.get(build.PROP_KIND) in build.JOINT_KINDS for o in lamps._family(root))


def _keeping(old, sp, change_lamps):
    keep = ("plate",) if change_lamps else ("plate", "state")
    return {**sp, **{k: old[k] for k in keep if k in old}}


def change_all(scene, jobs: list, *, change_lamps=False) -> tuple:
    """Apply [(root, spec)], retaining lamps unless explicitly chosen. Count only real changes."""
    from . import transporter
    changes = []
    for root, sp in jobs:
        old = B.spec(root)
        new = _keeping(old, sp, change_lamps)
        if SP.write(new) != SP.write(old):
            changes.append((root, new))
    if not changes:
        return 0, []
    jobs = changes
    ground, n, words = ground_of(scene), 0, []
    # what the user put on them hangs on them again afterwards (a transporter that drives does that itself: loose, its load would be ground to its wheels)
    with vehicle_loads.aside(*[r for r, _sp in jobs if transporter.of(scene, r) is None]):
        n = _change_all(scene, jobs, ground, words)
    return n, words


def _change_all(scene, jobs: list, ground, words: list) -> int:
    n, relight = 0, []
    fixed = [r for r, sp in jobs if on_axles(r) and SP.shape_key(sp) != SP.shape_key(B.spec(r))]
    if fixed:
        words.append(f"'{fixed[0].name}' is on its axles, with its joints: only its paint, dirt and lamps can be changed. For another "
                     "vehicle, remove it and add a new one")
        jobs = [(r, sp) for r, sp in jobs if r not in fixed]
    for parts in (False, True):                                          # (one on its wheels stays in parts)
        vehicle_ahead.ensure([sp for r, sp in jobs if (r.type != "MESH") == parts], parts=parts)
    for root, sp in jobs:
        try:
            before = SP.shape_key(B.spec(root))
            after = turn_into(scene, root, sp, ground, last=False, change_lamps=True)
            # Only a rebuilt shape needs new lights. Refresh deletes the old
            # objects, including their keys and links to things they carry.
            if SP.shape_key(after) != before:
                relight.append(root)
            n += 1
        except ValueError as exc:
            words.append(f"{root.name}: {exc}")
    B.tidy()
    _lights(scene, relight)
    return n


# ---------------------------------------------------------------------------
# many at once
# ---------------------------------------------------------------------------

def sets(scene) -> dict:
    try:
        d = json.loads(scene.get(SETS) or "{}")
    except (TypeError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}


def _write_sets(scene, d: dict) -> None:
    if d:
        scene[SETS] = json.dumps(d, separators=(",", ":"), ensure_ascii=False)
    elif SETS in scene:
        del scene[SETS]


def _mark(root) -> dict:
    """How it is now: a number of its choices (its lamps' state too), its place, a number of its lamps' switches."""
    lit = sorted((k, [round(float(x), 4) for x in v] if hasattr(v, "__len__") and not isinstance(v, str) else v if isinstance(v, str) else round(float(v), 4))
                 for k, v in root.items() if k.startswith(core_lamps.PREFIX))
    p = root.matrix_basis
    return {"is": zlib.crc32(str(root.get(B.TEXT, "")).encode()), "lit": zlib.crc32(json.dumps(lit).encode()),
            "at": [round(p[i][3], 5) for i in range(3)], "turn": [round(p[i][k], 6) for i in range(3) for k in range(3)]}


def _as_put(root, was, waits: str) -> bool:
    """Is it as the set put it there (``was`` = its mark)? ``waits``: the lamps' state its set gives."""
    now = _mark(root)
    if isinstance(was, int):                                           # put there by 0.2.705 or 0.2.706: its place to 0.1 m, nothing of its lamps
        sp, p = B.spec(root), root.matrix_basis
        old = {k: v for k, v in sp.items() if k != "state"}
        f = p.to_3x3().col[0]
        text = f"{SP.write(old)} {[round(p[i][3], 1) for i in range(3)]} {round(math.atan2(f[1], f[0]), 1)}"
        return was == zlib.crc32(text.encode()) and sp.get("state") == waits
    try:
        # Measure distance in units of each coordinate's tolerance. A large X only costs float precision in X.
        distance = math.hypot(*((b - a) / (MOVED + 5e-7 * (1 + abs(b))) for a, b in zip(was["at"], now["at"], strict=True)))
        return was["is"] == now["is"] and was["lit"] == now["lit"] and distance < 1 \
            and math.dist(was["turn"], now["turn"]) < math.sqrt(2) * TURNED
    except (KeyError, TypeError, ValueError):
        return False


def by(root) -> tuple:
    """(set, place, mark) of a vehicle, ("", -1, 0) when it is of none."""
    try:
        s, i, m = json.loads(root.get(BY) or "")
        return str(s), int(i), m
    except (TypeError, ValueError):
        return "", -1, 0


def hands_on(scene, roots) -> set:
    """Those of these vehicles of sets that are the user's by now: changed, turned, moved or lit in another way since their set put them there, with
    something of his on them, or hung on, animated or sent along a path by him. One look through the project for all of them."""
    roots, out = list(roots), set()
    there = sets(scene)
    waits = {}
    for r in roots:
        sid, _i, was = by(r)
        if sid not in waits:
            a = M.read(there[sid]["ask"]) if sid in there else None
            waits[sid] = M.state_of(a) if a else ""
        if r.type != "MESH" or r.parent is not None \
                or any(c.name not in vessel_motion.CONSTRAINTS for c in r.constraints) or not _as_put(r, was, waits[sid]):
            out.add(r)
    out |= {it.thing for it in scene.fresing.drives if it.thing is not None} & set(roots)
    return out | vehicle_loads.carrying([r for r in roots if r not in out])


def by_hand(root) -> bool:
    """Is this vehicle of a set the user's by now (``hands_on``)?"""
    return root in hands_on(bpy.context.scene, [root])


def stood_again(scene, roots) -> None:
    """These stand on changed ground again ("Stand on it again"): no change by hand. ``roots``: those that were as their set put them."""
    for r in roots:
        sid, i, _was = by(r)
        r[BY] = json.dumps([sid, i, _mark(r)])


def members(scene, sid: str) -> list:
    return [o for o in B.vehicles(scene) if BY in o and by(o)[0] == sid]


def roads(scene) -> list:
    from . import maker_roads
    return maker_roads.roads(scene)


def lanes(road) -> list:
    """[(name, line in its driving direction, is it the outer lane?)]."""
    from ..core import roads as R
    per = max(road.lanes // 2, 1)
    return [(f"{road.id} {k}", R.lane_line(road, k), R.outer_lane(road, k)) for k in ([1] if road.lanes == 1 else [*range(1, per + 1), *range(-1, -per - 1, -1)])]


def near_lane(scene, x: float, y: float, reach: float = 2.5):
    """(line in its driving direction, metres along) of the lane at a place, or None."""
    best = None
    for road in roads(scene):
        for _n, xy, _o in lanes(road):
            line = M.Line(xy)
            s, d = line.nearest((x, y))
            if d < (best[2] if best else reach):
                best = (line, s, d)
    return best[:2] if best else None


def tail_line(scene, gate, tail) -> np.ndarray:
    """The line of a queue, from its tail to the gate: along the lane when both clicks are on the same one, else straight."""
    got = near_lane(scene, *gate)
    if got is not None:
        line, s = got
        st, d = line.nearest(tail)
        if d < 3.0 and st < s:
            keep = (line.s > st) & (line.s < s)
            return np.concatenate([[line.at(st)], line.P[keep], [line.at(s)]])
    return np.array([tail, gate], float)


def quay_place(scene):
    """(the quay's ``Place``, the surroundings' root), or None: no quay as a real place is shown."""
    from ..core.quay_place import Place
    from . import outdoor_looks as OL, surroundings
    root = surroundings.root_object()
    if root is None or root.get("fr_kind") != "QUAY":
        return None
    for ob in scene.objects:
        if ob.get("fr_env") == "floor" and OL.QUAY in ob and OL.QUAY + "_b" in ob:
            (qx, edge, land), (road_x, ditch_y, drain_y) = ob[OL.QUAY], ob[OL.QUAY + "_b"]
            return Place(qx, edge, land, road_x, ditch_y, drain_y), root
    return None


def _ways(scene, a: dict) -> dict:
    if a["way"] == "ROAD":
        return {"lanes": [ln for r in roads(scene) if a["road"] in ("", r.id) for ln in lanes(r)]}
    if a["way"] == "QUEUE":
        return {"line": a["line"]}
    if a["way"] == "BAYS":
        p, q = a["line"]
        return {"bays": M.bays_beside(p, q, a["bay"], a["angle"], a["other_side"], a["deep"])}
    if a["way"] in M.RAILS:
        from ..core.vehicles import rail_stand
        from . import rails
        return {"tracks": rail_stand.beside(*a["line"], a["tracks"], a["apart"], a["other_side"]) if a["way"] == "YARD" else rail_stand.sidings(rails.worked(scene))}
    got = quay_place(scene)
    if got is None:
        return {"bays": []}
    place, root = got
    x, y = root.location.x, root.location.y
    return {"bays": [M.Bay(b.x + x, b.y + y, b.inward, b.deep, b.wide) for b in M.quay_rows(place, a["bay"])]}


def why_not(scene, way: str) -> str:
    """Why vehicles cannot stand like this in this scene ("" = they can)."""
    if way == "ROAD" and not roads(scene):
        return "There is no road yet: draw one in the Outdoor tab of the Surroundings maker"
    if way == "TRACKS":
        from ..core.vehicles import rail_stand
        from . import rails
        w = rails.worked(scene)
        if w is None:
            return "There is no railway track in this project yet"
        if not rail_stand.sidings(w):
            return "No track here is for standing wagons: that takes a yard, a port or a factory track"
    if way == "QUAY" and quay_place(scene) is None:
        return "There is no quay: pick Background 'Quay' with the look Real"
    return ""


def _outline(root) -> np.ndarray | None:
    sp = B.spec(root)
    d = SP.design_of(sp) if sp else None
    if d is None:
        return None
    p = root.matrix_world.translation
    return M.outline(p.x, p.y, heading_of(root), d.size(sp))


def _free(ground, p, z: float) -> bool:
    """Is there nothing on the spot (a pallet, a wall, a tree)?"""
    A = M.outline(p.x, p.y, p.heading, SP.design_of(p.spec).size(p.spec))
    u = np.linspace(0, 1, 6)
    q = np.array([A[0] + (A[1] - A[0]) * a + (A[3] - A[0]) * b for a in u for b in np.linspace(0, 1, 4)])
    high, _w = ground.under(q, z + 6.0)
    low, _w = ground.under(q, z + STEP)
    return bool((high - low).max() < .3)


def plan(scene, a: dict, sid: str = "") -> dict:
    """Which vehicles a set gets and where, before anything changes: for ``make``, and to know whose shapes are still to be made."""
    bpy.context.view_layer.update()
    why = why_not(scene, a["way"]) or M.nothing(a)
    if why:
        raise ValueError(why)
    old = sets(scene).get(sid)
    mine = {o: by(o)[1] for o in B.vehicles(scene) if old is not None and by(o)[0] == sid}
    # Shift+D copies the set mark too. Only the original occupies the numbered
    # place. The copies are ordinary obstacles, never candidates for replacement.
    owners, copies = {}, set()
    for root in sorted(mine, key=lambda r: r.session_uid):
        if mine[root] in owners:
            copies.add(root.session_uid)
            del mine[root]
        else:
            owners[mine[root]] = root
    hands = hands_on(scene, mine)
    kept = {i for o, i in mine.items() if o in hands}
    was = M.read(old["ask"]) if old else None
    gone = set()
    if was is not None and {**was, "seed": 0} == {**a, "seed": 0}:
        gone = (set(old.get("gone", ())) | set(old.get("put", ()))) - set(mine.values()) | set(old.get("gone", ()))
    busy = [q for q in (_outline(o) for o in B.vehicles(scene) if o not in mine or mine[o] in kept) if q is not None]
    puts, words = M.plan(a, _ways(scene, a), busy, {*kept, *gone})
    return {"a": a, "sid": sid, "puts": puts, "words": words, "kept": kept, "gone": gone, "copies": copies}


def make(scene, a: dict, sid: str = "", progress=None, planned: dict | None = None) -> tuple:
    """Put a set of vehicles in the scene, or (``sid``) make that set anew from other wishes: what was changed by hand stays as it is, what
    was deleted stays away as long as the wishes are only shuffled. Returns (set, how many it has, words). ``progress(0 … 1)``; ``planned``: what
    ``plan`` said just now."""
    if planned is None:
        planned = plan(scene, a, sid)
        vehicle_ahead.ensure([p.spec for p in planned["puts"]])
    puts, words, kept, gone = planned["puts"], list(planned["words"]), planned["kept"], planned["gone"]
    all_sets = sets(scene)
    if planned["copies"]:
        for root in members(scene, sid):
            if root.session_uid in planned["copies"]:
                del root[BY]
    B.remove(scene, *[o for o in B.vehicles(scene) if sid in all_sets and by(o)[0] == sid and by(o)[1] not in kept], shapes=False)      # ``tidy`` below
    ground = ground_of(scene)
    if not sid:
        sid = next(f"v{i}" for i in range(1, 10000) if f"v{i}" not in all_sets)
    done, new, blocked = [], [], 0
    z0 = a["z"] if a["way"] in ("QUEUE", "BAYS", "YARD") else None
    with B.apart(scene, sid):
        for n, p in enumerate(puts):
            if progress is not None:
                progress(n / len(puts))
            z = start_at(ground, p.x, p.y, z0)
            if a["way"] in ("BAYS", "QUAY") and not _free(ground, p, z):
                blocked += 1
                continue
            if p.frame is not None:                                      # wagons: on the rails, or level at the height of the click
                root = B.add(scene, p.spec, lights=False)
                root.matrix_world = Matrix.Translation((0.0, 0.0, z0 or 0.0)) @ Matrix(p.frame.tolist())
            else:
                root = put(scene, p.spec, p.x, p.y, p.heading, z, ground, lights=False)
            root[BY] = json.dumps([sid, p.i, _mark(root)])
            done.append(p.i)
            new.append(root)
        _lights(scene, new)
    if blocked:
        words.append(f"{blocked} left out: something stands there already")
    if kept:
        words.append(f"{len(kept)} you changed yourself stayed as they are")
    B.tidy()
    n = len(done) + len(kept)
    if n:
        all_sets[sid] = {"ask": M.write(a), "put": sorted([*done, *kept]), "gone": sorted(gone), "said": ". ".join(words)}
    else:
        all_sets.pop(sid, None)
        words = words or ["There was no room for a vehicle"]
    _write_sets(scene, all_sets)
    return sid, n, words


def next_draw(scene, sid: str) -> dict:
    """The wishes of a set with the next number."""
    a = M.read(sets(scene)[sid]["ask"])
    return {**a, "seed": a["seed"] + 1}


def shuffle(scene, sid: str, progress=None) -> tuple:
    """Other vehicles, standing a little differently: the next number."""
    return make(scene, next_draw(scene, sid), sid, progress)


def wishes(scene, sid: str) -> dict | None:
    got = sets(scene).get(sid)
    return M.read(got["ask"]) if got else None


def title(scene, sid: str, n: int | None = None) -> str:
    a = wishes(scene, sid)
    n = len(members(scene, sid)) if n is None else n
    return f"{M.WAYS.get(a['way'], a['way'])} · {n}" if a else ""


def remove_set(scene, sid: str) -> int:
    from . import transporter
    got = members(scene, sid)
    n, driving = len(got), {it.name: it.top for it in scene.fresing.transporters if it.top in got}
    got = [r for r in got if r not in driving.values()]
    for name in driving:                                                # (with its row in the list, its drives and its table)
        transporter.remove(scene, scene.fresing.transporters[name])
    B.remove(scene, *got)
    d = sets(scene)
    d.pop(sid, None)
    _write_sets(scene, d)
    return n


def set_state(scene, roots, state: str) -> None:
    from . import vehicle_rail
    for r in roots:
        B.set_state(r, state)
    vehicle_rail.light_again(scene, roots)


# ---------------------------------------------------------------------------
# the quay's plain vehicles
# ---------------------------------------------------------------------------

def _quay_changed(self, context):
    from .props import _world_changed
    _world_changed(self, context)


SCENE_PROPS = {
    "quay_cars": BoolProperty(
        name="Plain vehicles", default=True, update=_quay_changed,
        description="Shows the plain vans, pick-ups and flat-beds on the real quay. Off once they were changed into real vehicles; tick it to have "
                    "them back"),
}


def _quay_root(scene):
    from . import surroundings
    root = surroundings.root_object()
    s = scene.fresing
    return root if root is not None and root.get("fr_kind") == "QUAY" and s.env_look == "REAL" else None


def _spots(root) -> list | None:
    try:
        return [(root.location.x + a, root.location.y + b, c, d) for a, b, c, d in json.loads(root[CARS])]
    except (KeyError, TypeError, ValueError):
        return None                                                    # a quay made before task 0836g


def quay_has_cars(scene) -> bool:
    """Do the quay's plain vehicles (task 0815) stand there?"""
    root = _quay_root(scene)
    return root is not None and scene.fresing.quay_cars and scene.fresing.env_things > 0 and _spots(root) != []


def quay_draws(scene, seed: int = 1) -> list:
    """[(place, the vehicle for it or None)] of the quay's plain vehicles."""
    have, out = M.groups(), []
    for i, (x, y, turn, what) in enumerate(_spots(_quay_root(scene)) or []):
        first = {"flatbed": ("truck",), "forklift": ("machine", "van"), "pickup": ("van", "car")}.get(what, ("van", "truck"))
        only = [g for g in first if g in have] or [g for g in have if g != "trailer"]
        out.append(((x, y, turn), M.draw(M.ask(seed=seed, only=tuple(only)), i, M.PARKED, lambda z: z.length <= 9.0)))
    return out


def swap_quay(scene, seed: int = 1) -> tuple:
    """The quay's plain vehicles become vehicles of this app, on their places. Returns (how many, words)."""
    from . import world
    if not quay_has_cars(scene):
        raise ValueError("There are no plain vehicles on the quay")
    a = M.ask(way="BAYS")
    if M.nothing(a):
        raise ValueError(M.nothing(a))
    scene.fresing.quay_cars = False                                    # (its update makes the quay again, with live updates off this does)
    world.apply(scene, scene.fresing)
    spots = quay_draws(scene, seed)
    vehicle_ahead.ensure([sp for _p, sp in spots if sp is not None])
    ground, n, new = ground_of(scene), 0, []
    busy = [q for q in (_outline(o) for o in B.vehicles(scene)) if q is not None]
    for i, ((x, y, turn), sp) in enumerate(spots):
        if sp is None:
            continue
        size = SP.design_of(sp).size(sp)
        m = (size.front + size.rear) / 2
        p = M.Put(i, sp, x - m * math.cos(turn), y - m * math.sin(turn), turn)
        if not M.clear([p], busy)[0]:
            continue
        busy.append(M.outline(p.x, p.y, p.heading, size))
        new.append(put(scene, sp, p.x, p.y, turn, None, ground, lights=False))
        n += 1
    _lights(scene, new)
    return n, [] if n == len(spots) else [f"{len(spots) - n} had no room"]
