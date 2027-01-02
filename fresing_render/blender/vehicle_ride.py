"""A vehicle rides over the ground it drives on (task 0847c, study 0598 V5): the body on its springs, every wheel on whatever is
under it. The sums: ``core/vehicle_ride.py``, the ground under the wheels: ``core/vehicle_ground.py``.

It joins two things that know nothing of each other: a **drive** (``drive.py``, task 0846c: a thing on its path, keyed at every
frame) and a **vehicle on its wheels** (``vehicle_rig.py``, task 0847a: joints for steering, rolling and each wheel's height).
At Build, right after a drive keyed its thing, ``ride`` looks whether exactly one vehicle stands on its wheels there and

* keeps where the thing goes and where it looks (whoever keyed that: the drive, or task 0847g's hook before this one),
* puts height and lean of the ride in place of the drive's own,
* keys every ``<wheel>.travel`` joint, and lets the body come to rest after the last frame of the drive.

Steering and rolling are not its work (0847g); how far each wheel rolled over the ground is in ``LAST``. Nothing runs while the
animation plays. Only the vehicle's own joints and the driven object are written.

A kind of its own (a trailer, a crane) appends ``ride`` to ``drive.BAKE_HOOKS[its kind]``.
"""

from __future__ import annotations

import copy
import hashlib
import math
import time

import bpy
import numpy as np
from mathutils import Matrix

from ..core import vehicle_ground as VG
from ..core import vehicle_ride as R
from ..core import vehicle_rig as V
from . import build, drive, joints
from . import vehicle_rig as VR
from . import vehicle_tyres

KINDS = ("glide", "car", "truck", "forklift", "crane")
AFTER: list = []                    # fn(k, scene, rig, ride, f0): after a ride was keyed (tyres that squash: task 0847e)
LAST: dict = {}                     # rig uid -> (first frame, core Ride) of the last Build, this session only
STATS: dict = {}                    # what the last ride cost


# ------------------------------------------------------------------------------------------------ the three settings

def feel(rig) -> R.Feel:
    return R.feel_of(VR.spec(rig))


def _get(rig, what: str) -> float:
    return float(getattr(feel(rig), what))


def _set(rig, what: str, value: float) -> None:
    """Into both texts: it changes nothing of the joints, so no "Set it up again"."""
    for name in ("data", "made"):
        if getattr(rig, name):
            sp = VR._load(getattr(rig, name))
            r = sp.get("ride") if isinstance(sp.get("ride"), dict) else {}
            sp["ride"] = dict(r, **{what: round(float(value), 4)})
            setattr(rig, name, VR._text(sp))
    _changed(rig)


def _changed(rig) -> None:
    """A built animation in which it drives is out of date."""
    from . import animation
    scene = rig.id_data
    for item in drive.items(scene):
        ob = drive.thing_of(scene, item)
        if ob is not None and vehicle_of(scene, ob) == rig:
            for a in scene.fresing.animations:
                for b in a.blocks:
                    if b.kind == "DRIVE" and b.drive == item.name:
                        animation.timing_changed(scene, b)


def words(rig) -> str:
    """"Rides as a truck"."""
    sp = VR.spec(rig)
    return f"Rides as a {R.CLASSES[R.class_of(sp)].title.lower().split(" on ")[0]}" if sp["axles"] else ""


# ------------------------------------------------------------------------------------------------ which vehicle

def vehicle_of(scene, ob):
    """The one vehicle on its wheels that the thing ``ob`` is or carries, or None."""
    hits = vehicles_of(scene, ob)
    return hits[0] if len(hits) == 1 else None


def vehicles_of(scene, ob) -> list:
    hits = []
    for rig in VR.rigs(scene):
        p = rig.top if VR.is_made(rig) else None
        while p is not None and p != ob:
            p = p.parent
        if p is not None:
            hits.append(rig)
    return hits


def limits(js: dict) -> dict:
    """Wheel -> (down, up): what its joint lets it do."""
    out = {}
    for k, j in js.items():
        if k.endswith(".travel") and not k.startswith("a") and j.use_limits:
            out[k[:-7]] = (float(j.slide_min), float(j.slide_max))
    return out


# ------------------------------------------------------------------------------------------------ the ground

def fine(ground, ways, reach: float, climb: float, cells: int = VG.CELLS, shapes: dict | None = None) -> VG.Fine:
    """The ground of ``ground_drag.Ground`` under the ways of the axles, in 5 cm steps. ``cells`` of a tile's side; ``shapes`` keeps what it
    read of each object, sorted by place, for a ground that grows while somebody drives (``vehicle_live.py``)."""
    from . import ground_drag as GD
    out = VG.Fine(ways, reach, climb, cells=cells)
    if ground.terrain is not None:
        from . import vehicle_terrain
        vehicle_terrain.feel(out, ground.terrain)                      # task 0847d: ruts, potholes, how rough the ground is
    if len(ground.lo):
        kept: dict = {}
        for i in np.nonzero(out.touches(ground.lo, ground.hi))[0].tolist():
            shape = shapes.get(i) if shapes is not None else None
            if shape is not None:
                out.triangles(shape.V, shape.near(*out.box()[:2]), shape.out)
                continue
            ob, inst = ground.objs[i]
            me, W = (ob.data, ob.matrix_world) if inst is None else inst
            if inst is None and len(ob.modifiers):
                P, F = GD._mesh_arrays(ob, True)
            else:
                P, F = kept.get(me.name) or (GD._points_of(me), GD._tris_of(me))
                if len(kept) < 40:
                    kept[me.name] = (P, F)
            M = np.array(W, float)
            P = P @ M[:3, :3].T + M[:3, 3]
            if shapes is not None:
                shape = shapes[i] = VG.Shape(P, F)
                out.triangles(P, shape.near(*out.box()[:2]), shape.out)
            else:
                out.triangles(P, F)
    out.floor(ground.floor)
    return out


# ------------------------------------------------------------------------------------------------ keys <-> places

def _from_keyed(ob, rest, delta) -> np.ndarray:
    """The other way round of ``drive._as_keyed``: the object's own place (n, 4, 4) that keys ``delta`` give it."""
    B = np.einsum("ij,njk->nik", rest, delta)
    if drive._as_keyed(ob, rest, delta) is delta:
        return B
    B[:, :3, :3] = np.einsum("ij,njk->nik", np.array(ob.delta_rotation_quaternion.to_matrix(), float), B[:, :3, :3])
    B[:, :3, :3] *= np.sign([a * b or 1.0 for a, b in zip(ob.scale, ob.delta_scale)])[None, None, :]
    B[:, :3, 3] += np.array(ob.delta_location, float)
    return B


# Only numbers from the last few drives. Even an edit to a road mesh under
# one tyre must take effect, so always sample the current ground first.
_RIDES = {}


def _ride_key(way, ground, spec, kind, limits, walls, driven):
    """Everything Fine.height reads, and the inputs to the spring calculation."""
    if type(ground) is not VG.Fine or len(way.x) > 5000 or ground.h.nbytes > 32_000_000:
        return None
    h = hashlib.sha256()
    for a in (way.x, way.y, way.heading, way.z, way.along, way.across,
              ground.first, ground.count, ground.level, ground.h):
        h.update(str((a.shape, a.dtype.str)).encode())
        h.update(np.ascontiguousarray(a))
    return (h.digest(), way.at, way.fps, ground.x0, ground.y0, ground.cell, ground.cells,
            ground.ni, ground.nj, spec, kind, limits, walls, driven)


def _solve(scene, rig, item, sp, way, ground, js, go_on, walls, track):
    kind, bounds = item_kind(item), limits(js)
    stood, driven = _stood(item, track, sp), drive.read(item).as_driven
    # A previous drive can leave the springs moving. Hand steering while
    # stopped is a callback with its own inputs. Solve both cases afresh.
    key = None
    if go_on is None and stood is None:
        key = _ride_key(way, ground, rig.made or rig.data, kind, bounds, walls, driven)
    slot = (scene.session_uid, rig.uid, item.name)
    if key is not None and slot in _RIDES and _RIDES[slot][0] == key:
        return copy.deepcopy(_RIDES[slot][1])
    result = R.solve(sp, way, ground, feel(rig), kind, bounds, go_on, walls=walls, stood=stood, driven=driven)
    if key is not None:
        if len(_RIDES) >= 4 and slot not in _RIDES:
            del _RIDES[next(iter(_RIDES))]
        # LAST and the after-hooks receive their own writable arrays.
        _RIDES[slot] = (key, copy.deepcopy(result))
    return result


def ride(k, b, item, ob, track, f0: int) -> None:
    """The hook of a drive (``drive.BAKE_HOOKS``)."""
    from . import animation, vessel_motion
    scene = k.scene
    rigs = vehicles_of(scene, ob)
    if not rigs or item.ride != "LEAN" or not len(track):
        return
    t0 = time.perf_counter()
    label = animation.block_label(b)
    rig = rigs[0]
    if len(rigs) > 1:
        k.warnings.append(f"'{label}': {len(rigs)} vehicles go along in one: they drive without their springs. Give each a path of "
                          "its own")
        return
    if R.why_not(VR.spec(rig)):
        k.warnings.append(f"'{label}': '{rig.name}' {R.why_not(VR.spec(rig))}: it drives without its springs")
        return
    n = len(track)
    last = f0 + n - 1
    keys = k.okeys[ob.name]
    mine = [q for q in keys if f0 <= q[0] <= last]
    if len(mine) != n:
        return
    sp = VR.spec(rig)
    js = VR.joints_of(scene, rig)
    with vessel_motion.at_rest(scene):
        P = drive._parent_world(ob)
        C = np.array(ob.matrix_world.inverted_safe() @ rig.top.matrix_world @ VR.frame(rig), float)
        rest = np.array(build.rest_basis(ob), float)
        G = P @ _from_keyed(ob, rest, np.array([q[1] for q in mine], float)) @ C       # the vehicle's frame, as driven
        size = np.linalg.norm(G[0, :3, :3], axis=0)
        if np.abs(size - 1.0).max() > 2e-3 or np.linalg.det(G[0, :3, :3]) < 0.0:
            k.warnings.append(f"'{label}': '{rig.name}' is {'mirrored' if np.linalg.det(G[0, :3, :3]) < 0 else 'scaled'} in the "
                              "scene: it drives without its springs")
            return
        # the point that follows the way: the thing's own, on the ground
        on = np.linalg.inv(G[0]) @ np.array([track.x[0], track.y[0], G[0, 2, 3], 1.0])
        at = float(on[0]) if abs(on[0]) < 50.0 else 0.0
        way = R.way_of(track, *(G @ np.array([at, 0.0, 0.0, 1.0]))[:, :2].T, np.arctan2(G[:, 1, 0], G[:, 0, 0]),
                       (G @ np.array([at, 0.0, 0.0, 1.0]))[:, 2], at, animation.fps_of(k.anim))
        body = R.Body(sp, feel(rig), item_kind(item), limits(js))
        ways = []
        for a in sorted({w.axle for w in body.wheels}):
            x = next(w.x for w in body.wheels if w.axle == a)
            q = G @ np.array([x, 0.0, 0.0, 1.0])
            ways.append((q[:, :2], q[:, 2]))
        reach = max(abs(w.y) + w.w / 2 + w.r for w in body.wheels) + 0.1
        below = drive._ground(scene, item)
        ground = fine(below, ways, reach, drive._climb(float(drive.measured(item)["size"][2])))
        ground.terrain = below.terrain
    t1 = time.perf_counter()
    before = k.__dict__.setdefault("rides", {}).get(ob.name)
    go_on = None                                                       # the drive before this one: it may swing still
    if before is not None and 0 <= f0 - before[0] < len(before[1][1]):
        go_on = (before[1][0], before[1][1][f0 - before[0]])
    walls = vehicle_tyres.before(k, scene, rig, sp, label)              # task 0847e: its tyres squash
    r = _solve(scene, rig, item, sp, way, ground, js, go_on, walls, track)
    t2 = time.perf_counter()
    k.rides[ob.name] = (last, r.state)
    more = max(min(r.tail, _film_end(k) - last), 0)
    B = np.linalg.inv(P) @ r.place[:n + more] @ np.linalg.inv(C)
    rows = [Matrix(m) for m in drive._as_keyed(ob, rest, np.linalg.inv(rest) @ B).tolist()]
    keys[:] = [q for q in keys if q[0] < f0]
    if keys and len(keys) == 1 and keys[0][0] == 1 and len(k.driven.get(ob.name, ())) == 1:
        keys[0] = (1, rows[0], "CONSTANT", "AUTO")
    keys += [(f0 + i, m, "LINEAR", "AUTO") for i, m in enumerate(rows)]
    keys[-1] = (keys[-1][0], rows[-1], "CONSTANT", "AUTO")
    if dict.__contains__(k.ostate, ob.name):
        k.ostate[ob.name] = rows[-1]
    for w in body.wheels:
        j = js.get(f"{w.key}.travel")
        if j is not None:
            _travel_keys(k, j, label, f0, r.travel[w.key], n, more)
    k.warnings += [f"'{label}': {text}" for text in r.notes]
    if ground.terrain is not None:
        _on_terrain(k, scene, label, ground, body, r, n)
    LAST[rig.uid] = (f0, r)
    for fn in AFTER:
        fn(k, scene, rig, r, f0)
    STATS.update(ground=t1 - t0, solve=t2 - t1, keys=time.perf_counter() - t2, frames=n, tail=more, tiles=len(ground),
                 cell=ground.cell)


def _on_terrain(k, scene, label: str, ground, body, r, n: int) -> None:
    """Task 0847d: the fine ground under the wheels drawn, and how deep the water is that they go through."""
    from . import vehicle_terrain
    try:
        vehicle_terrain.write(scene)
        xy, z = [], []
        for w in body.wheels:
            q = r.place[:n] @ np.array([w.x, w.y, 0.0, 1.0])
            xy.append(q[:, :2])
            z.append(ground.height(q[:, 0], q[:, 1], q[:, 2]))
        got = vehicle_terrain.ford(ground.terrain, np.concatenate(xy), np.concatenate(z))
    except (ValueError, RuntimeError) as exc:
        k.warnings.append(f"'{label}': the fine ground under its wheels was not drawn ({exc})")
        return
    if got is not None:
        from ..core import units
        k.notes.append(f"'{label}': goes through water up to {units.show(round(got[0], 2), 'size')} deep")


def _stood(item, track, sp):
    """The stops in which its wheels were turned over by hand (``core/vehicle_live.py``), for ``solve``; None without any."""
    from ..core import vehicle_live as LV
    extra = drive.read(item).extra
    if not LV.stands_of(extra):
        return None
    t, most = np.asarray(track.t, float), max(abs(V.curve_of(sp, V.largest_steer(sp))), 1e-6)
    return lambda rows, speed, bend: LV.stood(extra, np.interp(rows, np.arange(len(t)), t), speed, bend, None, most)[0]


def item_kind(item) -> str:
    return drive.read(item).kind


def _film_end(k) -> int:
    """The film's last frame ("Hold at end" shows it settle)."""
    return max(int(math.ceil(k.last_key)), k.scene.frame_end)


def _travel_keys(k, j, label: str, f0: int, values, n: int, more: int) -> None:
    """The drive's own frames as any hook keys a joint; what comes after them (the body settles) gives way to the next step."""
    first = j.name not in k.jkeys
    if not drive.joint_keys(k, j, label, f0, values[:n]):
        return
    keys = k.jkeys[j.name]
    if first and keys[0][0] < f0:
        keys[0] = (keys[0][0], float(values[0]), "CONSTANT", "AUTO")       # it stands on its springs from the start
    if more:
        last = f0 + n - 1
        keys[-1] = (last, float(values[n - 1]), "LINEAR", "AUTO")
        keys += [(last + i, float(values[n - 1 + i]), "LINEAR", "AUTO") for i in range(1, more + 1)]
        keys[-1] = (last + more, float(values[n - 1 + more]), "CONSTANT", "AUTO")
        k.jstate[j.name] = float(values[n - 1 + more])


def _hook(kind: str) -> None:
    fns = drive.BAKE_HOOKS.setdefault(kind, [])
    if ride not in fns:
        fns.append(ride)


def register() -> None:
    for kind in KINDS:
        _hook(kind)


def unregister() -> None:
    for kind in KINDS:
        if ride in drive.BAKE_HOOKS.get(kind, ()):
            drive.BAKE_HOOKS[kind].remove(ride)
    LAST.clear()
    _RIDES.clear()


for _what in ("load", "firm", "lean"):
    globals()[f"get_{_what}"] = lambda rig, w=_what: _get(rig, w)
    globals()[f"set_{_what}"] = lambda rig, v, w=_what: _set(rig, w, v)
