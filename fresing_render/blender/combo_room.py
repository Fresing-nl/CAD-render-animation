"""The room a vehicle and its trailers need along a path (task 0884c), shown as a strip on the ground: under the wheels, under what hangs over them,
red where something stands in it. The sums: ``core/drive_swept.py``; what stands in it: ``core/vehicle_combos.Marks``.

One mesh per path, "FR room <path>": it renders, it is no ground, no part of a model and never moves. Made by a button only; when the path is
changed it is taken for old (``old``) and said so."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import drive as D
from ..core import drive_swept
from ..core import vehicle_combos as C
from . import build, drive
from . import vehicle_combos as VC
from .lamps import HELPER_KIND

TAG = "fr_room"                     # the path's name
MADE, SAID, WIDE = "fr_room_of", "fr_room_said", "fr_room_wide"
UP = 0.02                           # m over the ground
STAGE = 0.006                       # … a stretch above the one before it
NO = "This is a picture, no approval: check a real transport with the carrier's own survey"
LOOKS = (("wheels", (0.05, 0.32, 0.75), 0.55), ("overhang", (0.95, 0.62, 0.05), 0.45), ("taken", (0.85, 0.02, 0.02), 0.80))


def of(scene, item):
    return next((o for o in scene.objects if o.get(TAG) == item.name), None) if item is not None else None


def renamed(scene, old: str, new: str) -> None:
    for ob in scene.objects:
        if ob.get(TAG) == old:
            ob[TAG] = new


def remove(scene, item) -> bool:
    ob = of(scene, item)
    if ob is None:
        return False
    me = ob.data
    bpy.data.objects.remove(ob)
    if not me.users:
        bpy.data.meshes.remove(me)
    return True


def _key(scene, item) -> str:
    import hashlib
    cs = VC.chain(scene, item.thing, VC.coupled_at(scene, item)) if item.thing is not None else []
    text = "|".join([item.data, str(item.speed), str(item.radius), *(f"{c.name},{c.steers}" for c in cs), str(VC.start_angles(scene, item))])
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def old(scene, item) -> bool:
    """The path or its trailers were changed since the strip was made."""
    ob = of(scene, item)
    if ob is None:
        return False
    try:
        return ob.get(MADE) != _key(scene, item)
    except ValueError:
        return True


def sweep(scene, item, fps: float = 25.0):
    """``drive_swept.Swept`` of a path with what hangs behind it. A trailer picked up or put down on the way counts while it is coupled."""
    m, t = drive.model_of(item), drive.track_of(scene, item, fps)
    got = VC.stretches(scene, item, fps, t)
    out = [drive_swept.swept(m, VC._cut(t, a, b), B) if len(got) > 1 else drive_swept.swept(m, t, B) for a, b, _cs, B in got]
    if not out:
        return drive_swept.swept(m, t, None)
    s = max(out, key=lambda q: q.width)                             # (its words speak of the widest place)
    s.legs = [leg for q in out for leg in q.legs]
    return s


def goes_along(scene, moving: set) -> set:
    """Follow a chain even when a fixed fitting has children or carries another fitting.
    Only follow from carrier to fitting. A stationary support must still count as an obstacle.
    """
    children = {}
    for ob in scene.objects:
        for parent in (ob.parent, build.logical_parent(ob)):
            if parent is not None:
                children.setdefault(parent.name, set()).add(ob.name)
        for c in ob.constraints:
            if c.type not in {"CHILD_OF", "COPY_TRANSFORMS"} or c.mute or c.influence < 1 or c.target is None:
                continue
            if c.type == "CHILD_OF" and not (c.use_location_x and c.use_location_y and c.use_location_z):
                continue
            children.setdefault(c.target.name, set()).add(ob.name)
    out = set(moving)
    todo = list(out)
    while todo:
        for name in children.get(todo.pop(), ()):
            if name not in out:
                out.add(name)
                todo.append(name)
    return out


def make(scene, item):
    """The strip, made anew. -> (object, [words]). RuntimeError in words."""
    from . import ground_drag as GD
    drive.still(scene)
    try:
        s = sweep(scene, item)
        t = drive.track_of(scene, item)
        G, _notes = drive.places(item, t, drive.surface_of(scene, item))
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc
    names = {it.name for it in drive.items(scene)} - {item.name}
    for ob in [o for o in scene.objects if o.get(TAG) and o.get(TAG) not in names]:      # this path's, and those of paths that are gone
        me = ob.data
        bpy.data.objects.remove(ob)
        if not me.users:
            bpy.data.meshes.remove(me)
    mine = goes_along(scene, VC.moves(scene) | drive.moving(scene)) | {o.name for o in scene.objects if o.get(TAG)}
    ground = GD.Ground(scene, mine)
    high = _height(scene, item)
    V3, F, M = [], [], []
    n, names, marks = 0, {}, []
    way = np.stack([t.x, t.y], -1)
    for k, leg in enumerate(s.legs):
        b = C.band(leg)
        m = len(b["left"])
        if m < 2:
            continue
        mid = 0.5 * (b["left"] + b["right"])
        near = np.array([int(np.argmin(((way - p) ** 2).sum(1))) for p in mid[::8]])
        z0 = np.interp(np.arange(m), np.arange(0, m, 8), G[near, 2, 3])
        lines = [_on(ground, b[q], z0) for q in ("left", "wheel_left", "wheel_right", "right")]
        mk = C.Marks(b["left"], b["right"], z0)
        marks.append((mk, z0))
        for L in lines:
            L[:, 2] += UP + STAGE * k
        V3.append(np.concatenate(lines))
        i = np.arange(m - 1)
        for a, look in ((0, 1), (1, 0), (2, 1)):
            F.append(np.stack([n + a * m + i, n + (a + 1) * m + i, n + (a + 1) * m + i + 1, n + a * m + i + 1], -1))
            M.append((np.full(m - 1, look), len(marks) - 1, i))
        n += 4 * m
    if not V3:
        raise RuntimeError("This path goes nowhere: there is no room to show")
    _meet(scene, mine, marks, high, names)
    P, Q = np.concatenate(V3), np.concatenate(F)
    c = P[Q][..., :2]                                               # every face looks up, also where the strip folds in a tight bend
    down = np.cross(np.pad(c[:, 2] - c[:, 0], ((0, 0), (0, 1))), np.pad(c[:, 3] - c[:, 1], ((0, 0), (0, 1))))[:, 2] < 0.0
    Q[down] = Q[down][:, ::-1]
    look = np.concatenate([np.where(marks[j][0].hit[i] | marks[j][0].hit[i + 1], 2, q) for q, j, i in M])
    me = bpy.data.meshes.new(f"FR room {item.name}")
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(4 * len(Q))
    me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel())
    me.polygons.add(len(Q))
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(Q), 4, dtype=np.int32))
    for name, rgb, alpha in LOOKS:
        me.materials.append(_material(name, rgb, alpha))
    me.polygons.foreach_set("material_index", look.astype(np.int32))
    me.update(calc_edges=True)
    me.shade_flat()
    ob = bpy.data.objects.new(f"FR room {item.name}", me)
    ob[TAG], ob[build.PROP_KIND], ob[MADE] = item.name, HELPER_KIND, _key(scene, item)
    ob.hide_select = True
    ob.visible_shadow = False
    scene.collection.objects.link(ob)
    words = [s.notes[0], *s.notes[1:]]
    if names:
        got = sorted(names, key=names.get, reverse=True)
        words.append("Red: " + ", ".join(f"'{q}'" for q in got[:3]) + (f" and {len(got) - 3} more stand" if len(got) > 3 else " stand" if len(got) > 1 else " stands") + " in its way")
    ob[SAID], ob[WIDE] = "\n".join(words), float(s.width)
    return ob, words


def said(ob) -> list:
    return str(ob.get(SAID, "")).split("\n") if ob is not None else []


def _on(ground, xy, z0) -> np.ndarray:
    z, who = ground.under(xy, z0 + 0.35)
    z = np.where((who == -2) | (np.abs(z - z0) > 0.6), z0, z)
    return np.column_stack([xy, z])


def _height(scene, item) -> float:
    obs = [item.thing] + [c.trailer for c in VC.living(scene)]
    top = 2.0
    for o in obs:
        rig = VC.rig_of(scene, o)
        for me, W in (VC.meshes(rig.top) if rig is not None else ()):
            top = max(top, float((VC.corners(me) @ W.T)[:, 2].max() - o.matrix_world.translation.z))
    return top


def _meet(scene, mine, marks, high: float, names: dict) -> None:
    """What stands in the strip: every shown shape that is not driven itself, its faces between a kerb and the vehicle's height."""
    from . import ground_drag as GD
    lo = np.min([q.lo for q, _z in marks], 0)
    hi = np.max([q.hi for q, _z in marks], 0)
    z0, z1 = min(z.min() for _q, z in marks) + 0.12, max(z.max() for _q, z in marks) + high
    lo, hi = np.array([*lo, z0]), np.array([*hi, z1])
    obs = [o for o in scene.objects if o.name not in mine and o.get(TAG) is None and not GD._only_drawn(o)]
    for ob, W, a, b, ev in GD._shapes(scene, obs):
        W = np.array(W, float)
        c, h = (np.asarray(a) + b) / 2, (np.asarray(b) - a) / 2
        c, h = W[:3, :3] @ c + W[:3, 3], np.abs(W[:3, :3]) @ h
        if (c - h > hi).any() or (c + h < lo).any():
            continue
        co, tri = GD._mesh_arrays(ob, ev)
        if not len(tri):
            continue
        P = np.asarray(co, float) @ W[:3, :3].T + W[:3, 3]
        pts = C.points_on(*C.within(P, np.asarray(tri), lo, hi))
        n0 = sum(int(q.hit.sum()) for q, _z in marks)
        if len(pts) and any([q.add(pts, high) for q, _z in marks]):
            name = _called(scene, ob, W)
            names[name] = names.get(name, 0) + sum(int(q.hit.sum()) for q, _z in marks) - n0 + 1


def _called(scene, ob, W) -> str:
    """The thing this shape belongs to, by the name the user knows: the vehicle, the machine, the prop."""
    from . import vehicles
    o = vehicles.met(scene, ob, W) or ob
    while o is not None:
        if vehicles.is_vehicle(o) or VC.rig_of(scene, o) is not None:
            return drive.shown_name(o)
        o = o.parent
    who = build.model_root_of(ob)
    return drive.shown_name(who if who is not None else ob)


def _material(name: str, rgb, alpha: float):
    m = bpy.data.materials.get(f"FR room {name}")
    if m is None:
        m = bpy.data.materials.new(f"FR room {name}")
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (*rgb, 1.0)
        p.inputs["Roughness"].default_value = 0.9
        p.inputs["Alpha"].default_value = alpha
        m.diffuse_color = (*rgb, 1.0)
    return m


def moves(scene) -> set:
    """For ``drive.MOVES``: the strip is no ground."""
    return {o.name for o in scene.objects if o.get(TAG)}


def words_wide(ob) -> str:
    return D.length_text(float(ob.get(WIDE, 0.0)))


def register() -> None:
    if moves not in drive.MOVES:
        drive.MOVES.append(moves)
    if remove not in drive.GONE:
        drive.GONE.append(remove)


def unregister() -> None:
    if moves in drive.MOVES:
        drive.MOVES.remove(moves)
    if remove in drive.GONE:
        drive.GONE.remove(remove)
