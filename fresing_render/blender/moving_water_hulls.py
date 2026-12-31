"""Hulls for moving water (task 0862e): which parts are one vessel, her shape and her place, her propellers, and whether the app's sea
moves round her or keeps drawing her wake itself. The rules without Blender: ``core/moving_water_hulls.py``.

A ticked part stands for a whole hull (``whole``) when
* it is a part of a vessel in the vessels' list (``vessel_sail``), a boat of the app (``boats``) or a thing that a drive keeps level
  (what floats), or the user chose "One hull" (``FRMovingWaterPart.body``; the tick chooses it for what floats, ``floats``);
* only parts no joint moves count, and only those that reach down to her water: never cargo on deck, never her crane.

Everything about her shape is worked out from places that do not hang on the frame shown (``_rel``): else a jump would give other water.
Nothing is written here, except the choice at the tick."""

from __future__ import annotations

import hashlib
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion

from ..core import moving_water_hulls as H
from ..core import moving_water_plan as P
from ..core import vessel_work as VWC
from . import build, logic, maker_terrain

MOST = 3000                      # parts of one hull that are looked at (the largest)
DEEPER = 1.0                     # m above her water: parts that reach down to there count (she rolls, or lies deeper later)
LONGEST = 4.0                    # m: shorter things that float are no vessel by themselves


SAME = 1e-4                      # m: a hull whose parts stand as near as this to where they stood is the same hull
_LAST: dict = {}                 # (scene, her key) -> how she was made the last time


def forget() -> None:
    _LAST.clear()


class Whole:
    """One vessel: ``parts`` (the first stands for all of them), ``rel`` = her own frame in the first part's, ``tops`` = the
    names she hangs under."""

    def __init__(self, name, key, parts, rels, home, tops, ship=None):
        self.name, self.key, self.parts, self.rels, self.home, self.tops, self.ship = name, key, parts, rels, home, tops, ship
        self.rel = np.linalg.inv(rels[0]) @ home                     # hull frame -> the first part's coordinates
        self.mark, self.box = "", None                               # box: her (low, high) in her own frame


# ---------------------------------------------------------------------------------------------------- which parts

def _rel(ob, top) -> np.ndarray | None:
    """``ob``'s place in ``top``'s frame by what is written in the project, never by the frame shown; None: hangs elsewhere."""
    M, o, n = Matrix.Identity(4), ob, 0
    while o is not None and o != top and n < 200:
        M = o.matrix_parent_inverse @ o.matrix_basis @ M
        o, n = o.parent, n + 1
    return np.array(M, float) if o == top else None


def _place_in(ob, top, basis) -> np.ndarray:
    got = _rel(ob, top)
    if got is None:                                               # (hung up another way: as it stands, to a tenth of a mm)
        got = np.round(np.linalg.inv(np.array(logic.world(top), float)) @ np.array(logic.world(ob), float), 4)
    return basis @ got


def _boat(ob):
    from . import boats
    n = 0
    while ob is not None and n < 200:
        if ob.get(boats.TEXT):
            return ob
        ob, n = ob.parent, n + 1
    return None


def _entry(scene, node):
    return next((it for it in scene.fresing.moving_water.parts if it.part == node), None)


def _at_start(scene, node) -> np.ndarray:
    """``node``'s place with what is keyed on it and above it as at the first picture: what is up in her must not hang on the frame shown."""
    from . import moving_water as MW
    M, o, n = Matrix.Identity(4), node, 0
    while o is not None and n < 200:
        B, keys = o.matrix_basis, [fc for fc in MW._curves(o) if fc.data_path.startswith(("rotation", "location")) and not fc.mute]
        if keys:
            loc, rot, size = B.decompose()
            for fc in keys:
                if fc.data_path == "location":
                    loc[fc.array_index] = fc.evaluate(scene.frame_start)
            name = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(o.rotation_mode, "rotation_euler")
            r = list(getattr(o, name))
            for fc in keys:
                if fc.data_path == name:
                    r[fc.array_index] = fc.evaluate(scene.frame_start)
            if name == "rotation_euler":
                rot = Euler(r, o.rotation_mode).to_quaternion()
            elif name == "rotation_quaternion":
                rot = Quaternion(r).normalized()
            else:
                rot = Quaternion(r[1:], r[0])
            B = Matrix.LocRotScale(loc, rot, size)
        M = o.matrix_parent_inverse @ B @ M
        o, n = o.parent, n + 1
    return np.array(M, float)


def _upright(W) -> tuple:
    """(which own axis is up, which is the long way's first try): from a matrix, one of the thing's own axes."""
    R = np.asarray(W, float)[:3, :3]
    R = R / np.maximum(np.linalg.norm(R, axis=0), 1e-12)
    up = int(np.argmax(np.abs(R[2])))
    return up, 1.0 if R[2, up] >= 0 else -1.0


def _tops_of(scene, node, body: str, who) -> tuple | None:
    """(name, key, [(top object, its place in the lead's frame)], lead, hull frame in the lead's or None, ship, water level in the hull frame or None)."""
    from . import drive, moving_water as MW, vessel_sail as VS
    if body == "PARTS":
        return None
    sh = VS.ship_of(scene, node, who) if who is not None else None
    if sh is not None:
        tops = VS._members(scene, sh)
        names = {t.name for t in tops}
        h = VS.hull(scene, sh)
        if tops and h is not None and any(x.name in names for x in MW._above(node)):
            lead = VS._roots(scene).get(sh.m_root) or tops[0]
            inv = np.linalg.inv(np.array(lead.matrix_basis, float))
            home = inv @ np.array(Matrix.Translation(h.mid) @ Matrix.Rotation(h.psi, 4, "Z"), float)
            return sh.name, f"ship {sh.uid}", [(t, inv @ np.array(t.matrix_basis, float)) for t in tops], home, sh, 0.0
    boat = _boat(node)
    if boat is not None:
        return MW.shown_name(boat), f"boat {boat.session_uid}", [(boat, np.eye(4))], np.eye(4), None, 0.0
    it = drive.drive_of(scene, node)
    top = drive.thing_of(scene, it) if it is not None else None
    if top is not None and (it.ride == drive.LEVEL or body == "HULL"):
        W = drive.home_world(scene, top)
        x, y, z, a = drive.home_place(scene, it, top)
        level = _level_at(scene, x, y, z)
        if level is not None:
            G = np.array(Matrix.Translation((x, y, level)) @ Matrix.Rotation(a, 4, "Z"), float)
            return MW.shown_name(top), f"drive {top.session_uid}", [(top, np.eye(4))], np.linalg.inv(W) @ G, None, 0.0
    if body == "HULL":
        return MW.shown_name(node), f"part {node.session_uid}", [(node, np.eye(4))], None, None, None
    return None


def _level_at(scene, x, y, z) -> float | None:
    """The water a thing at (x, y) with its keel at ``z`` lies in, or None."""
    from . import wading
    t = maker_terrain.current(scene)
    w = wading.water(scene) if t is not None else None
    for b in P.Waters(t, w).bodies if w is not None else ():
        wet, s, _g = P.Waters(t, w)._at(b, np.array([x]), np.array([y]))
        if wet[0] and z < float(s[0]):
            return float(s[0])
    return None


def _own_frame(scene, node, parts, rels) -> np.ndarray:
    """A frame along the thing's own axes: up the one that points up, x the longer of the other two, in the middle of its box."""
    from . import moving_water as MW
    W = _at_start(scene, node) if any(MW._animated(o) for o in MW._above(node)) else np.array(logic.world(node), float)
    up, sign = _upright(W)
    scale = np.maximum(np.linalg.norm(W[:3, :3], axis=0), 1e-12)
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for ob, M in zip(parts, rels):
        X = np.array(ob.bound_box, float) @ M[:3, :3].T + M[:3, 3]
        lo, hi = np.minimum(lo, X.min(0)), np.maximum(hi, X.max(0))
    a, b = (k for k in range(3) if k != up)
    size = (hi - lo) * scale                                     # (her own axes may be scaled each by itself)
    k = a if size[a] >= size[b] * (1 - 1e-6) else b
    Z, X = np.eye(3)[up] * sign, np.eye(3)[k]
    out = np.eye(4)
    out[:3, :3] = np.stack([X, np.cross(Z, X), Z], 1) / np.round(scale, 9)[:, None]
    out[:3, 3] = np.round((lo + hi) / 2, 6)
    return out


def _turns(ob, top) -> bool:
    """Does it move by itself on her: a rudder, a hatch, with keys or a driver between it and her?"""
    from . import moving_water as MW
    while ob is not None and ob != top:
        if any(p.startswith(("location", "rotation", "scale", "delta")) for p, _i in MW._animated(ob)):
            return True
        ob = ob.parent
    return False


def whole(scene, node, body: str = "AUTO", who=None, made_from=None) -> Whole | None:
    """The hull a ticked ``node`` stands for, or None: it moves the water part by part. ``who`` = ``vessel_sail.assign``."""
    from . import boats, moving_water as MW, tree_maps, vessel_sail as VS
    got = _tops_of(scene, node, body, who)
    if got is None:
        return None
    name, key, tops, home, ship, water = got
    below, seen = tree_maps.Maps(), {}
    for top, basis in tops:
        for ob in MW.meshes_of(scene, top, below):
            if ob.name not in seen and not (ob.hide_render and not MW._shown_curves(ob)) and not boats._helps(ob):
                seen[ob.name] = (ob, top, basis)
    keep = VS._fixed(scene, [ob for ob, _t, _b in seen.values()])
    keep = [ob for ob in keep if not _turns(ob, seen[ob.name][1])] or keep
    rows = [(ob, _place_in(ob, seen[ob.name][1], seen[ob.name][2])) for ob in keep]
    if not rows:
        return None
    def sizes(home):
        inv, out = np.linalg.inv(home), []
        for ob, M in rows:
            X = np.array(ob.bound_box, float) @ (inv @ M)[:3, :3].T + (inv @ M)[:3, 3]
            out.append((X.min(0), X.max(0)))
        return out
    if home is None:                                             # (no path, no vessel: the water she lies in at the first picture)
        home = _own_frame(scene, node, [r[0] for r in rows], [r[1] for r in rows])
        F, size = _at_start(scene, node) @ home, sizes(home)
        level = _level_at(scene, F[0, 3], F[1, 3], F[2, 3] + min(float(lo[2]) for lo, _hi in size))
        rows = [r for r, (lo, _hi) in zip(rows, size) if level is None or lo[2] < level - F[2, 3] + DEEPER] or rows
        home = _own_frame(scene, node, [r[0] for r in rows], [r[1] for r in rows])      # (her length is her hull's, not her boom's)
    inv, size = np.linalg.inv(home), sizes(home)
    deep = [k for k, (lo, _hi) in enumerate(size) if water is None or lo[2] < water + DEEPER]
    if not deep:
        return None
    deep.sort(key=lambda k: (-round(float(np.prod(size[k][1] - size[k][0] + 1e-3)), 3), rows[k][0].name))
    deep = deep[:MOST]
    w = Whole(name, key, [rows[k][0] for k in deep], [rows[k][1] for k in deep], home, {t.name for t, _b in tops}, ship)
    w.top = max(float(size[k][1][2]) for k in deep)
    w.water = water
    w.box = (np.min([size[k][0] for k in deep], 0), np.max([size[k][1] for k in deep], 0))
    made = tuple(made_from(ob) if made_from is not None else ob.data.name for ob in w.parts)
    now = np.array([inv @ M for M in w.rels])
    old = _LAST.get((scene.name, key))
    if old is not None and old[0] == made and old[1].shape == now.shape and np.abs(old[1] - now).max() < SAME:
        w.rels, w.home, w.rel, w.top, w.box, w.mark = old[2:]        # (no number is the same to the last bit at two frames: she is)
        return w
    h = hashlib.blake2b(repr((made, round(w.top, 4), water)).encode() + np.round(now, 5).tobytes(), digest_size=16)
    w.mark = h.hexdigest()
    if made_from is not None:
        _LAST[scene.name, key] = (made, now, w.rels, w.home, w.rel, w.top, w.box, w.mark)
    return w


def shape(w: Whole, dg) -> tuple:
    """(points, triangles) of all her parts in her own frame."""
    from . import moving_water as MW
    inv, V, T, n = np.linalg.inv(w.home), [], [], 0
    for ob, M in zip(w.parts, w.rels):
        if dg is not None:                                       # (with her mirror and her smoothing, as drawn)
            v, t = MW._shape(ob, dg)
        else:
            ob.data.calc_loop_triangles()
            v, t = MW._raw(ob.data)
        if not len(t):
            continue
        A = inv @ M
        v = np.asarray(v, float) @ A[:3, :3].T + A[:3, 3]
        V.append(v)
        T.append(np.asarray(t, np.int64) + n)
        n += len(v)
    if not V:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    return np.round(np.concatenate(V), 5).astype(np.float32), np.concatenate(T).astype(np.int32)


def thing(w: Whole, V, T) -> H.Hull:
    return H.Hull(V, T, max(w.top, 0.5) if w.water is not None else w.top, w.name)


def find(scene, rt, nodes, made_from) -> tuple:
    """({ticked object's name: its ``Whole``}, {object name: why its tick moves nothing}); two ticks on one vessel are one."""
    from . import vessel_motion as VM, vessel_sail as VS
    who = VS.assign(scene) if nodes and len(VM.settings(scene).ships) else None
    out, said, have = {}, {}, {}
    for node in nodes:
        it = _entry(scene, node)
        body = it.body if it is not None else "AUTO"
        w = whole(scene, node, body, who, made_from)
        if w is None:
            sh = VS.ship_of(scene, node, who) if who is not None and body != "PARTS" else None
            if sh is not None:
                said[node.name] = sh.name
            continue
        out[node.name] = have.setdefault(w.key, w)
    return out, said


def same(scene, a, b) -> bool:
    """Do two objects belong to one vessel (a second tick on her adds nothing)?"""
    from . import vessel_motion as VM, vessel_sail as VS
    who = VS.assign(scene) if len(VM.settings(scene).ships) else None
    ka, kb = _tops_of(scene, a, "AUTO", who), _tops_of(scene, b, "AUTO", who)
    return ka is not None and kb is not None and ka[1] == kb[1]


def carrier(scene, node):
    """The floating thing ``node`` hangs under and stands on or in (not one that reaches out of her into the water: a leg, a pole),
    or ``node`` itself."""
    from . import moving_water as MW
    up = list(MW._above(node))[1:]
    top = next((x for x in reversed(up) if MW.may(x) and floats(scene, x)), None)
    if top is None:
        return node
    a, b = MW._box_now(scene, node), MW._box_now(scene, top)
    inside = a is not None and all(a[k] > b[k] - 0.05 for k in range(3)) and all(a[k] < b[k] + 0.05 for k in (3, 4))
    # (her own bottom is the box of all she carries: what is as deep as that may be a pole; then she has to be broader)
    return top if inside and (a[2] > b[2] + 0.05 or (a[3] - a[0]) * (a[4] - a[1]) > 0.3 * (b[3] - b[0]) * (b[4] - b[1])) else node


def floats(scene, node) -> bool:
    """Does this thing, as it stands now, float in a river, a lake or the sea: long, out of the water above, clear of the ground?
    Never what drives over the bed: on tracks, or along a path that follows the ground."""
    from . import drive, moving_water as MW, tracks, wading
    if node.get(MW.TAG) is not None:
        return False
    it = drive.drive_of(scene, node)
    if it is not None and it.ride != drive.LEVEL:
        return False
    t = maker_terrain.current(scene)
    w = wading.water(scene) if t is not None else None
    box = MW._box_now(scene, node) if w is not None else None
    if box is None or max(box[3] - box[0], box[4] - box[1]) < LONGEST or (box[5] - box[2]) > max(box[3] - box[0], box[4] - box[1]):
        return False
    waters = P.Waters(t, w)
    b = waters.stands_in(box)
    if b is None:
        return False
    wet, s, ground = waters._at(b, np.array([(box[0] + box[3]) / 2]), np.array([(box[1] + box[4]) / 2]))
    return bool(wet[0] and box[2] < s[0] < box[5] and box[2] > ground[0] + 0.15) \
        and not any(o.get(tracks.TAG) for o in MW.meshes_of(scene, node))


# ---------------------------------------------------------------------------------------------------- her propellers

def _rows(scene, w: Whole) -> list:
    """[(thruster number, its place in the hull frame, x to the bow)] of the vessel "Vessel at work" is about, when this is she: its
    propellers stand under her."""
    from . import drive_sea, surroundings, vessel_work as VW
    root = surroundings.root_object()
    if root is None or not w.parts or not VW.rows(scene):
        return []
    lay = VW.stored_layout(scene) or VW.layout(scene)
    inv = np.linalg.inv(_rel(w.parts[0], None) @ w.rel)              # (as she lies at rest: "Vessel at work" measures there too)
    mid, at, hers = lay["mid"], root.location, drive_sea.frame(scene)
    psi = hers[2] if hers is not None else 0.0 if float(lay["sign"]) > 0 else math.pi     # (one that is driven lies as she was put)
    c, s = math.cos(psi), math.sin(psi)
    out = []
    for i, t in enumerate(VW.thrusters(scene, lay)):
        M = np.array(Matrix.Translation((at.x + mid[0] + c * t.u - s * t.v, at.y + mid[1] + s * t.u + c * t.v, 0.0))
                     @ Matrix.Rotation(psi, 4, "Z"), float)
        M = inv @ M
        M[2, 3] = 0.0
        if w.box is not None and np.all(np.abs(M[:2, 3] - (w.box[0] + w.box[1])[:2] / 2) < (w.box[1] - w.box[0])[:2] / 2 + 1.0):
            out.append((i, M))
    return out


def pushes(scene, w: Whole) -> list:
    """[(``core Push``, thruster number, its place in the hull frame)]."""
    return [(H.Push(name=f"{w.name}: thruster {i + 1}"), i, M) for i, M in _rows(scene, w)]


def jets(scene, i: int, frames=None) -> np.ndarray:
    """(n, 2): the speed of thruster ``i``'s water (m/s) and its way in the vessel's frame, at ``frames`` or now."""
    from . import vessel_work as VW
    if frames is None:
        c = VWC.channels(VW.command_now(scene))
        return np.array([[c[f"t{i}"] * H.JET_SPEED, c[f"a{i}"]]])
    have = {fc.data_path: fc for fc in VW._scene_curves(scene) if not fc.mute}
    now = VWC.channels(VW.command_now(scene))
    out = np.empty((len(frames), 2))
    for k, (name, by) in enumerate(((f"t{i}", H.JET_SPEED), (f"a{i}", 1.0))):
        fc = have.get(f'["{VWC.prop(name)}"]')
        out[:, k] = [fc.evaluate(f) * by for f in frames] if fc is not None else now[name] * by
    return out


def jets_mark(scene, w: Whole) -> str:
    from . import machining as M, vessel_work as VW
    rows = _rows(scene, w)
    if not rows:
        return ""
    h = hashlib.blake2b(repr([(i, np.round(M, 4).tolist()) for i, M in rows]).encode(), digest_size=8)
    h.update(repr(sorted((k, round(v, 6)) for k, v in VWC.channels(VW.command_now(scene)).items())).encode())
    for fc in VW._scene_curves(scene):
        if fc.data_path.startswith(f'["{VWC.PREFIX}'):
            h.update(fc.data_path.encode())
            M._hash_fcurve(h, fc)
    return h.hexdigest()


def push_place(hull_at, spot, jet) -> np.ndarray:
    """What a ``Push`` takes for its place: x along the jet, its speed in the last row."""
    c, s = math.cos(jet[1]), math.sin(jet[1])
    R = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
    M = np.asarray(hull_at, float) @ spot @ R
    M[3, 0] = jet[0]
    return M


# ---------------------------------------------------------------------------------------------------- harbour or open sea

def place(scene, th: H.Hull, path) -> list[H.Place]:
    """The half-second speed, depth, draught and distance to land *here*, at each picture."""
    from . import maker_water
    t, level = maker_terrain.current(scene), maker_water.sea_level(scene)
    X = path[:, :3, 3]
    valid = np.isfinite(X).all(axis=1)
    fps = scene.render.fps / scene.render.fps_base
    half = max(round(fps / 4), 1)
    i = np.arange(len(X))
    lo, hi = np.maximum(0, i - half), np.minimum(len(X) - 1, i + half)
    speed = np.linalg.norm(X[hi, :2] - X[lo, :2], axis=1) * fps / np.maximum(hi - lo, 1)
    # Sample each ground cell once, even on a long stop. Do not join the ends of hidden stretches.
    h, origin = t.h, np.array(t.rect[:2])
    cells, index = np.unique(np.rint((np.where(valid[:, None], X[:, :2], origin) - origin) / t.step).astype(int),
                             axis=0, return_inverse=True)
    k = np.clip(cells, 0, (h.shape[1] - 1, h.shape[0] - 1))
    depth = level - h[k[:, 1], k[:, 0]]
    # Only land within the harbour limit can change the decision. Bound the search by that
    # distance instead of comparing every picture with every dry cell of a large terrain.
    radius = int(math.ceil((max(th.length, 10.0) + th.beam / 2) / t.step))
    wall = np.full(len(cells), math.inf)
    if h.max() > level:
        for j, (x, y) in enumerate(cells):
            x0, y0 = max(x - radius, 0), max(y - radius, 0)
            dry = np.argwhere(h[y0:max(y + radius + 1, 0), x0:max(x + radius + 1, 0)] > level)
            if len(dry):
                dist = np.hypot(dry[:, 0] + y0 - y, dry[:, 1] + x0 - x).min() * t.step
                wall[j] = max(dist - th.beam / 2, 0.0)
    return [H.Place(th.length, max(level - X[f, 2] - th.keel, 0.1), speed[f], depth[j], wall[j])
            if valid[f] and np.isfinite(speed[f]) else H.Place(th.length, 0.1, 0.0, math.inf, math.inf)
            for f, j in enumerate(index.ravel())]


def outside(scene, th, path, available):
    """Per-frame weight of a real wake for this hull. Without one the harbour keeps her throughout."""
    if not np.any(available):
        return np.zeros(len(path))
    fps = scene.render.fps / scene.render.fps_base
    return H.wake_share(place(scene, th, path), available, fps)


def open_sea(scene) -> bool:
    """A vessel on a sea without ground under it: nothing here can move round her."""
    return getattr(scene.fresing, "background", None) == "SEA" and maker_terrain.collection(scene) is None


__all__ = ["Whole", "whole", "find", "same", "floats", "carrier", "shape", "thing", "pushes", "jets", "place", "outside", "open_sea"]
