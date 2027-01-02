"""Hover highlight while picking (task 0088 axes, task 0089 every other click picker).

While a click picker waits for its click (Add joint, Set axis, a cylinder's pins, the double arm's hub and pot hinge),
the CAD face the click would use lights up under the mouse: the whole hole, shaft or flat face as a see-through magenta
fill with an outline, the axis the click would give (a line through a hole's or shaft's centre, past the part on both
ends, or an arrow square to a flat face) and a short text next to the mouse and in the status bar.

The point pickers (sharp spot, label point, decal, trail point, work zero, nozzles, tool-changer pockets) use the same
helper with ``point=True``: the face under the mouse lights up, a dot sits where the click lands and the note says what
the click does (``note(part, name, face, location, normal)``); no axis is drawn.

Only an overlay: two draw handlers of the 3D view, nothing in ``bpy.data``, never in a render or the saved file. Gone
after Esc, right-click, a finished or refused pick, an error, undo or opening another file.

One helper for every picker::

    hover.start(context, self, "Click a hole or shaft …", refuse=None)        # in invoke
    hover.start(context, self, "Click …", point=True, note=fn, refuse=fn)     # a point picker
    hover.on_event(self, context, event)                                      # first thing in modal (mouse moves)
    hover.prompt(context, "2 of 2: …")                                        # new words for the next click
    res = hover.pick(context, event)        # the click: the same ray, the same part, face and axis as the highlight
    hover.end(self, context)                                                    # every way out

``look(scene, depsgraph, origin, direction)`` is the work of one mouse move without a window (tests, PC check).

Speed: the ray (task 0475) asks only the objects whose world box it goes through (``core/boxes.py``), nearest box
first, each with Blender's own ``Object.ray_cast`` (its BVH tree is kept with the mesh), and stops at the first hit
nearer than the next box: 115 -> ~15 ms a mouse move on a 100k-part model. The boxes are made once per model state
(``_Index``). A change that only moves, hides or shows parts places those again and keeps the rest (``_Index.after``, task
0875b); any other change of the scene (an import, a new or removed object, a changed mesh, undo) makes them stale, and
until they are made again – at the next mouse move once the scene stands still, or when a picker starts – the ray is
Blender's ``scene.ray_cast`` over every object, as before. So is a ray that comes near geometry the boxes cannot ask
one by one (instances: chips, collection instances, curves). Per mesh the CAD face
starts, triangles and points are read once (``foreach_get``); per (mesh, CAD face) the fill and outline once. While the
mouse stays on one face only the axis point and the text are worked out again. Blender hands a modal operator only
the newest mouse position when it lags behind, so moves are never queued up.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass, field

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector

from . import build
from ..core import units

COLOUR = (1.0, 0.10, 0.80)          # the highlight: magenta. Not orange: Blender outlines the selection in orange, and
                                    # machines are often painted yellow or orange; no paint scheme uses magenta
NO = (0.90, 0.12, 0.10)             # a part this picker refuses
FILL_ALPHA = 0.35
DARK = (0.05, 0.05, 0.05, 0.85)     # under the outline and the axis: they read on any paint

# keyed by the mesh's session id, never its name: after a model update a new mesh can get an old one's name back
# (0131 row 16c: an OBJ read in m, then in mm drew the old points 1000x too big)
_MESH: dict = {}                    # mesh session id -> (polygon count, face starts, triangles, points)
_FACE: dict = {}                    # (mesh session id, polygon count, face) -> (fill points, outline points), part coords
_S: dict = {"op": None, "prompt": "", "hover": None, "mouse": None, "area": 0, "handles": [], "batches": {},
            "status": None}


# ---------------------------------------------------------------------------
# the work of one mouse move (no window needed)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# the ray: only the objects whose box it crosses (task 0475)
# ---------------------------------------------------------------------------

TIE = 1e-4                          # m: two hits this close along the ray are a tie (task 0561)
TIE_BUILD_MAX = 5000                # objects: up to this the fallback's tie look makes the boxes at once (task 0707)
_B: dict = {"gen": 0, "index": None, "seen": None, "boxes": 0, "fallback": 0, "builds": 0, "build_s": 0.0,
            "base": None,           # the newest boxes while every object and mesh is still the one they were made from
            "eyes": False,          # since then something may have been hidden or shown
            "moved": 0,             # how often only the moved parts were placed again (tests)
            "piece_s": 0.0}         # the longest piece made in idle time (tools/measure_interface.py)
_MBOX: dict = {}                    # mesh session id -> (vertex count, local lo, local hi)
_SETS: dict = {}                    # mesh session id -> (face-set text, the sets): merged objects' members


class _Index:
    """World boxes of every object ``scene.ray_cast`` would look at, for one model state (``_B["gen"]``).

    ``objs`` / ``boxes``: the visible mesh objects, asked one by one with ``Object.ray_cast`` (modifiers included: the
    evaluated mesh). ``loose``: boxes of what only ``scene.ray_cast`` sees (instances – collection instances, Geometry
    Nodes instances such as chips, curves and text, which come as instances too); a ray that enters one of them before
    its best hit goes to ``scene.ray_cast`` after all.

    Ties (task 0561): two parts' faces at the same distance along the ray (within ``TIE``: a beam under a deck plate, a
    bolt head flush on a plate, two gratings side by side) – Blender's ray takes whichever its tree meets first. This
    ray takes the part with the **smallest box** (its world box's diagonal; the small part is the hard one to point at),
    then the first name in alphabetical order: the same part every time, whatever order the boxes come in."""

    def __init__(self, scene, depsgraph, key):
        for _step in self.fill(scene, depsgraph, key):
            pass

    def fill(self, scene, depsgraph, key, every: int = 2000):
        """Make the boxes; yields after every ``every`` objects so an idle timer can make them in pieces (task 0553d:
        after a load). Whoever drives it checks that the model has not changed in between (``_key``)."""
        t0 = time.perf_counter()
        self.key = key
        coll = scene.objects
        n = len(coll)
        self.n = n
        self.meshes, self.rows, self.shown, self.mods = [], [], [], []
        lo, hi, self.others = [], [], False                     # (others: something here may bring instances or curves)
        for i, ob in enumerate(coll):
            if i and not i % every:
                yield i
            kind = ob.type
            if kind != "MESH":
                self.others = self.others or kind not in _PLAIN
                continue
            mod, see = len(ob.modifiers) > 0, ob.visible_get()
            box = _local(ob, mod, depsgraph) if see else None
            self.meshes.append(ob)
            self.rows.append(i)
            self.mods.append(mod)
            self.shown.append(see)
            lo.append(_NONE if box is None else box[0])
            hi.append(_NONE if box is None else box[1])
        self.others = self.others or any(self.mods) or _instancers(coll, n)
        self.rows = np.array(self.rows, dtype=np.int64)
        self.mods = np.array(self.mods, dtype=bool)
        self.shown = np.array(self.shown, dtype=bool)
        self.lo, self.hi = np.array(lo, dtype=np.float64).reshape(-1, 3), np.array(hi, dtype=np.float64).reshape(-1, 3)
        self.driven = _driven(self.meshes)
        self.known = self.shown.copy()                          # its own box was looked at (NaN: it has none)
        m = len(self.meshes)
        self.at = np.full((m, 16), np.nan, dtype=np.float32)    # where each one stood when its world box was made
        self.wlo, self.whi = np.full((m, 3), np.nan), np.full((m, 3), np.nan)
        self._place(_places(coll, n), self.shown.copy())
        self._choose(scene)
        yield n
        self._loose(depsgraph, self.others)
        self.seconds = time.perf_counter() - t0      # (made in pieces: the time from the first piece to the last)

    def after(self, scene, depsgraph, key, eyes: bool):
        """The boxes after a change that left every object and every mesh in place (task 0875b): only the parts that moved
        are placed again; ``eyes``: something may have been hidden or shown. The answer is what ``fill`` would give
        (tests/test_hover_boxes_0875b.py compares them). None: not to be had this way, make them all."""
        t0 = time.perf_counter()
        coll = scene.objects
        n = len(coll)
        if n != self.n:
            return None
        new = _Index.__new__(_Index)
        new.key, new.n, new.meshes, new.rows, new.mods, new.others = key, n, self.meshes, self.rows, self.mods, self.others
        new.shown, new.known, new.lo, new.hi = self.shown, self.known, self.lo, self.hi
        new.at, new.wlo, new.whi = self.at.copy(), self.wlo.copy(), self.whi.copy()
        if not eyes:                                             # a driver hides without a word about the scene
            eyes = any(self.meshes[i].visible_get() != self.shown[i] for i in self.driven)
        new.driven = _driven(self.meshes) if eyes else self.driven
        if eyes:
            new.shown = np.fromiter((ob.visible_get() for ob in self.meshes), dtype=bool, count=len(self.meshes))
        look = new.shown & (~self.known | self.mods)            # never looked at, or its shape is the modifiers' work
        if look.any():
            new.known, new.lo, new.hi = self.known.copy(), self.lo.copy(), self.hi.copy()
            for i in np.flatnonzero(look).tolist():
                box = _local(self.meshes[i], bool(self.mods[i]), depsgraph)
                new.lo[i], new.hi[i] = (_NONE, _NONE) if box is None else box
            new.known |= look
        new._place(_places(coll, n), look)
        if eyes or self.others:
            new._choose(scene)
        else:
            new.objs, new.pick = self.objs, self.pick
            new._boxes()
            new.copies, new.copy_obs, new.copy_boxes = [], set(), None      # (a pattern's copies are ``others``)
        if self.others:
            new._loose(depsgraph, True)
        else:
            new.loose = self.loose
        new.seconds = time.perf_counter() - t0
        return new

    def _place(self, mats, look) -> None:
        """World boxes of the shown parts that stand somewhere else than when theirs was made (or ``look``)."""
        from ..core import boxes
        now = mats[self.rows]
        do = np.flatnonzero(self.shown & (look | (now != self.at).any(axis=1)))
        self.placed = len(do)
        if len(do):
            self.wlo[do], self.whi[do] = boxes.world_boxes(self.lo[do], self.hi[do],
                                                           now[do].reshape(-1, 4, 4).transpose(0, 2, 1))
            self.at[do] = now[do]

    def _choose(self, scene) -> None:
        """The parts a ray can meet: shown and with a box."""
        self.pick = np.flatnonzero(self.shown & ~np.isnan(self.wlo[:, 0]))
        self.objs = [self.meshes[i] for i in self.pick.tolist()]
        self._boxes()
        self._copies(scene, self.boxes.lo, self.boxes.hi)

    def _boxes(self) -> None:
        from ..core import boxes
        wlo, whi = self.wlo[self.pick], self.whi[self.pick]
        self.boxes = boxes.Boxes(wlo, whi)
        self.size = np.linalg.norm(whi - wlo, axis=1) if len(wlo) else np.zeros(0)

    def _loose(self, depsgraph, any_here: bool) -> None:
        from ..core import boxes
        llo, lhi = [], []
        for inst in depsgraph.object_instances if any_here else ():      # (0875b: plain parts only: nothing to go through)
            if not inst.is_instance:
                continue
            par = inst.parent
            try:
                if self.copies and par is not None and par.original in self.copy_obs:
                    continue                                    # a pattern's light copy: met below (task 0798)
                if par is not None and not par.original.visible_get():
                    continue
                c = np.array([tuple(v) for v in inst.object.bound_box], dtype=np.float64)
                m = np.array(inst.matrix_world, dtype=np.float64)
            except (AttributeError, ReferenceError, RuntimeError):
                continue
            w = c @ m[:3, :3].T + m[:3, 3]
            llo.append(w.min(axis=0))
            lhi.append(w.max(axis=0))
        if llo:
            pad = boxes.PAD_ABS + boxes.PAD_REL * np.abs(np.array(llo + lhi)).max()
            self.loose = boxes.Boxes(np.array(llo) - pad, np.array(lhi) + pad)
        else:
            self.loose = boxes.Boxes(np.zeros((0, 3)), np.zeros((0, 3)))

    def _copies(self, scene, wlo, whi) -> None:
        """Task 0798: a pattern's light copies – per copy its box and how it stands to the original; a ray that enters one
        is turned into the original's place and meets the original's own parts."""
        from ..core import boxes
        self.copies, self.copy_obs, self.copy_boxes = [], set(), None
        from . import pattern
        if not pattern.has_light(scene):
            return
        at = {o.name: i for i, o in enumerate(self.objs)}
        lo, hi = [], []
        for p in pattern.patterns(scene):
            if p.coll is None:
                continue
            rows = [at[n] for n in p.coll.objects.keys() if n in at]
            if not rows:
                continue
            a, b = wlo[rows].min(axis=0), whi[rows].max(axis=0)
            pts = np.array([(x, y, z, 1.0) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
            inside = frozenset(rows)
            for c in p.copies:
                if c.kind != "LIGHT" or c.ob is None or not c.ob.visible_get():
                    continue
                D = pattern.shift(c.ob)
                w = pts @ np.array(D, dtype=float).T
                lo.append(w[:, :3].min(axis=0))
                hi.append(w[:, :3].max(axis=0))
                self.copies.append((c.ob, D, D.inverted(), inside))
                self.copy_obs.add(c.ob)
        if self.copies:
            pad = boxes.PAD_ABS + boxes.PAD_REL * np.abs(np.array(lo + hi)).max()
            self.copy_boxes = boxes.Boxes(np.array(lo) - pad, np.array(hi) + pad)

    def ray(self, depsgraph, origin, direction):
        """``own_ray``; a light copy of a pattern in front of it is met as its empty (task 0798: no part – what looks for
        a part finds none, Blender's own click selects the copy)."""
        res = self.own_ray(depsgraph, origin, direction)
        if res is None or not self.copies:
            return res
        o, d = Vector(origin), Vector(direction).normalized()
        best_t = (res[1] - o).dot(d) if res[0] else float("inf")
        idx, entry = self.copy_boxes.crossing(o, d)
        for i, t_in in zip(idx.tolist(), entry.tolist()):
            if t_in >= best_t:
                break
            ob, D, back, inside = self.copies[i]
            try:
                got = self.own_ray(depsgraph, back @ o, back.to_3x3() @ d, inside)
                if got is None or not got[0]:
                    continue
                p = D @ got[1]
                t = (p - o).dot(d)
                if t < best_t:
                    best_t = t
                    res = (True, p, (D.to_3x3() @ got[2]).normalized(), -1, ob, ob.matrix_world.copy())
            except ReferenceError:
                return None
        return res

    def own_ray(self, depsgraph, origin, direction, only=None):
        """As ``scene.ray_cast``: (hit, location, normal, polygon, object, matrix) in world coordinates, the object the
        ORIGINAL one (``only``: among these rows of ``objs``); or None when this ray must go to ``scene.ray_cast`` (it nears an instance, an object was
        removed)."""
        o = Vector(origin)
        d = Vector(direction)
        if d.length <= 0.0:
            return None
        d = d.normalized()
        idx, entry = self.boxes.crossing(o, d)
        best, best_t = None, float("inf")
        hits = []                                              # (t, box number, result) of every hit
        for i, t_in in zip(idx.tolist(), entry.tolist()):
            if t_in > best_t + TIE:
                break                                          # every box further on starts behind the best hit
            if only is not None and i not in only:
                continue
            ob = self.objs[i]
            try:
                mw = ob.matrix_world.copy()
                mi = mw.inverted()
            except ReferenceError:
                return None                                    # removed since the boxes were made
            except ValueError:
                continue                                       # squashed flat: nothing to hit
            lo_ = mi @ o
            ld = mi.to_3x3() @ d
            if ld.length <= 0.0:
                continue
            hit, loc, nrm, index = ob.ray_cast(lo_, ld.normalized(), depsgraph=depsgraph)
            if not hit:
                continue
            wl = mw @ loc
            t = (wl - o).dot(d)
            if t <= best_t + TIE:
                wn = (mi.to_3x3().transposed() @ nrm).normalized()
                hits.append((t, i, (True, wl, wn, index, ob, mw)))
                if t < best_t:
                    best_t = t
        if len(hits) == 1:
            best = hits[0][2]
        elif hits:                                             # a tie: the smallest part, then the first name
            best = min((h for h in hits if h[0] <= best_t + TIE),
                       key=lambda h: (float(self.size[h[1]]), h[2][4].name))[2]
        if len(self.loose) and only is None:
            t_loose = self.loose.first_entry(o, d)
            if math.isfinite(t_loose) and t_loose <= best_t:
                return None
        if best is None:
            return (False, Vector(), Vector(), -1, None, None)
        return best


_NONE = (float("nan"),) * 3
_PLAIN = {"EMPTY", "CAMERA", "LIGHT", "SPEAKER", "LIGHT_PROBE", "ARMATURE", "LATTICE"}     # drawn as no surface themselves


def _driven(obs) -> list:
    """The rows whose own "hidden" is worked out by a driver (a sticker's; a user's own)."""
    out = []
    for i, ob in enumerate(obs):
        ad = ob.animation_data
        if ad is not None and any(d.data_path == "hide_viewport" for d in ad.drivers):
            out.append(i)
    return out


def _places(coll, n: int):
    """Every object's world matrix as Blender hands it over, (n, 16) float32, column by column."""
    mats = np.empty(n * 16, dtype=np.float32)
    if n:
        coll.foreach_get("matrix_world", mats)
    return mats.reshape(n, 16)


def _instancers(coll, n: int) -> bool:
    """Something here brings instances with it: a collection instance, copies on points or faces, particles."""
    how = np.zeros(n, dtype=np.int32)
    if n:
        coll.foreach_get("instance_type", how)
    return bool(how.any()) or len(bpy.data.particles) > 0


def _local(ob, modified: bool, depsgraph):
    """An object's box in its own coordinates (lo, hi), or None when it has no surface."""
    if modified:                                                # the evaluated mesh (a hose's tube, a track part)
        c = np.array([tuple(v) for v in ob.evaluated_get(depsgraph).bound_box], dtype=np.float64)
        return (c.min(axis=0), c.max(axis=0)) if len(c) else None
    me = ob.data
    if me is None or not len(me.polygons):
        return None
    return _mesh_box(me)


def _mesh_box(me):
    """The box of a mesh's own points (part coordinates), read once per mesh."""
    nv = len(me.vertices)
    got = _MBOX.get(build.mesh_id(me))
    if got is not None and got[0] == nv:
        return got[1], got[2]
    co = np.empty(nv * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    a, b = (co.min(axis=0), co.max(axis=0)) if nv else (np.zeros(3), np.zeros(3))
    _MBOX[build.mesh_id(me)] = (nv, a, b)
    return a, b


def _key(scene, depsgraph):
    try:
        return (_B["gen"], scene.session_uid, depsgraph.as_pointer(), depsgraph.view_layer.name)
    except (AttributeError, ReferenceError):
        return None


def box_index(scene, depsgraph, build_now: bool = False):
    """The boxes for the model as it is now, or None (stale and not made yet). A stale index is made again when the
    scene stood still since the last ray (or ``build_now``): a scene that changes at every mouse move keeps Blender's
    whole-scene ray rather than paying for boxes it would use once."""
    key = _key(scene, depsgraph)
    if key is None:
        return None
    got = _B.get("index")
    if got is not None and got.key == key:
        return got
    got = _moved_on(scene, depsgraph, key, build_now or _B.get("seen") == key)
    if got is not None:
        return got
    if not build_now and _B.get("seen") != key:
        _B["seen"] = key
        return None
    try:
        got = _Index(scene, depsgraph, key)
    except (AttributeError, ReferenceError, RuntimeError, ValueError):
        _B["index"] = None
        return None
    _B.update(index=got, last=got, base=got, eyes=False, seen=key, builds=_B["builds"] + 1, build_s=got.seconds)
    return got


def _moved_on(scene, depsgraph, key, still: bool):
    """The boxes from before, with only the parts that moved placed again (task 0875b), or None: they are made anew. Done
    at once, for the first ray after the change: it costs less than Blender's own ray over every object. Where something
    brings instances (plants, chips: maybe a hundred thousand to look at) only for a scene that stands ``still``, as before."""
    base = _B.get("base")
    if base is None or base.key[1:] != key[1:] or (base.others and not still):
        return None
    try:
        got = base.after(scene, depsgraph, key, _B["eyes"])
    except (AttributeError, ReferenceError, RuntimeError, ValueError):
        got = None
    if got is None:
        _B["base"] = None
        return None
    _B.update(index=got, last=got, base=got, eyes=False, seen=key, moved=_B["moved"] + 1)
    return got


def ray(scene, depsgraph, origin, direction):
    """``scene.ray_cast`` with the same answer, through the boxes when they are up to date. The foam and the wet band of a
    thing that floats, and water that sprays (task 0898c), are looked through."""
    return through_wet(lambda o: _ray(scene, depsgraph, o, direction), origin, direction)


def through_wet(cast_from, origin, direction):
    res = cast_from(origin)
    for k in range(300):
        if not res[0] or res[4] is None or not (res[4].get("fr_jet_draw") or
                k < 6 and (res[4].get("fr_float") or res[4].get("fr_moving_water") == "wet")):
            break
        res = cast_from(Vector(res[1]) + Vector(direction).normalized() * 1e-4)
    return res


def _ray(scene, depsgraph, origin, direction):
    idx = box_index(scene, depsgraph)
    if idx is not None:
        res = idx.ray(depsgraph, origin, direction)
        if res is not None:
            _B["boxes"] += 1
            return res
    _B["fallback"] += 1
    hit, loc, normal, i, ob, m = scene.ray_cast(depsgraph, origin, direction)
    if hit and ob is not None:
        ob = getattr(ob, "original", ob)
        from . import pattern
        light = pattern.copy_hit(scene, ob, m)
        if light is not None:                                # task 0798: a light copy, never the original's part
            return hit, loc, normal, -1, light, light.matrix_world.copy()
        from . import vehicles
        own = vehicles.met(scene, ob, m)
        if own is not None:                                  # task 0884c: one of the app's vehicles, never its library shape
            return hit, loc, normal, -1, own, own.matrix_world.copy()
        return _tie_after(scene, depsgraph, origin, direction, (hit, loc, normal, i, ob, m))
    return hit, loc, normal, i, ob, m


def _local_box(ob, depsgraph):
    """(lo, hi) of what the ray meets of ``ob`` in its own coordinates, as ``_Index.fill`` reads it; None = nothing."""
    if len(ob.modifiers):
        c = np.array([tuple(v) for v in ob.evaluated_get(depsgraph).bound_box], dtype=np.float64)
        return (c.min(axis=0), c.max(axis=0)) if len(c) else None
    me = ob.data
    if me is None or not len(me.polygons):
        return None
    return _mesh_box(me)


def _box_size(ob, depsgraph) -> float:
    """The diagonal of ``ob``'s world box, the same number the boxes' tie rule compares (``_Index.size``)."""
    from ..core import boxes
    got = _local_box(ob, depsgraph)
    if got is None:
        return float("inf")
    m = np.array(ob.matrix_world, dtype=np.float64).reshape(1, 4, 4)
    wlo, whi = boxes.world_boxes(got[0].reshape(1, 3), got[1].reshape(1, 3), m)
    return float(np.linalg.norm(whi[0] - wlo[0]))


def _tie_after(scene, depsgraph, origin, direction, res):
    """Task 0707 (0668 D 3): Blender's whole-scene ray (the first ray after any change) takes whichever of two flush
    parts its tree meets first; the boxes take the smaller part, then the first name (task 0561). Give Blender's hit
    the same rule: the parts whose last boxes – even stale ones, only to find candidates – the ray crosses up to the
    hit are asked one by one with their place NOW (``Object.ray_cast``, exact); those whose face lies within ``TIE`` of
    Blender's hit tie with it. No boxes of this scene yet: they are made now (the next ray would make them anyway) and
    answer – up to ``TIE_BUILD_MAX`` objects (a big model's are made by the warm-up after a load). Anything else stays Blender's answer."""
    hit, loc, _normal, _i, ob, _m = res
    o = Vector(origin)
    d = Vector(direction)
    if d.length <= 0.0:
        return res
    d = d.normalized()
    t_hit = (Vector(loc) - o).dot(d)
    try:
        uid = scene.session_uid
        last = _B.get("last")
        if last is None or last.key[1] != uid:
            if len(scene.objects) > TIE_BUILD_MAX:
                return res                                     # a big model: its boxes are made while it stands still
            idx = box_index(scene, depsgraph, build_now=True)
            got = idx.ray(depsgraph, o, d) if idx is not None else None
            return got if got is not None and got[0] else res
        idx_, entry = last.boxes.crossing(o, d)
        ties = [(t_hit, _box_size(ob, depsgraph), ob.name, res)]
        for i, t_in in zip(idx_.tolist(), entry.tolist()):
            if t_in > t_hit + TIE:
                break
            other = last.objs[i]
            try:
                if other == ob or other.type != "MESH" or not other.visible_get():
                    continue
                mw = other.matrix_world.copy()
                mi = mw.inverted()
            except (ReferenceError, ValueError):
                continue                                       # removed, or squashed flat
            ld = mi.to_3x3() @ d
            if ld.length <= 0.0:
                continue
            h, lloc, nrm, index = other.ray_cast(mi @ o, ld.normalized(), depsgraph=depsgraph)
            if not h:
                continue
            wl = mw @ lloc
            t = (wl - o).dot(d)
            if abs(t - t_hit) <= TIE:
                wn = (mi.to_3x3().transposed() @ nrm).normalized()
                ties.append((t, _box_size(other, depsgraph), other.name, (True, wl, wn, index, other, mw)))
    except (AttributeError, ReferenceError, RuntimeError, ValueError):
        return res
    if len(ties) == 1:
        return res
    return min(ties, key=lambda h: (h[1], h[2]))[3]


def stats() -> dict:
    """How the rays went: through the boxes, Blender's whole-scene ray, how often the boxes were made, the last time."""
    idx = _B.get("index")
    return {"boxes": _B["boxes"], "fallback": _B["fallback"], "builds": _B["builds"], "build_s": _B["build_s"],
            "objects": len(idx.objs) if idx is not None else 0, "loose": len(idx.loose) if idx is not None else 0}


def stale(moved: bool = False, eyes: bool = True) -> None:
    """The model changed: the boxes are made again before they are used. ``moved``: every object and every mesh is still
    there and the same, so only what stands somewhere else – and with ``eyes`` what is hidden or shown – is looked at."""
    _B["gen"] += 1
    _B["index"] = None
    _B["mine"] = None
    if not moved:
        _B["base"] = None
    elif eyes:
        _B["eyes"] = True


MINE_S = 2.0       # how long a click's word "the next update is only my selection" holds (task 0553d)


def own_selection() -> None:
    """The app's click changed only the selection (``pick.select_level``): the next update, when it is a selection
    and nothing else (``handlers._only_selection``), keeps the boxes – a selection moves nothing, so the click after it
    needs no new boxes (task 0553d: every click made them stale, and the next ray went to Blender's whole-scene ray)."""
    _B["mine"] = (_B["gen"], time.monotonic())


def _keep_for_selection(depsgraph) -> bool:
    mine, _B["mine"] = _B.get("mine"), None
    if mine is None or mine[0] != _B["gen"] or time.monotonic() - mine[1] > MINE_S:
        return False
    from . import handlers
    try:
        return (not depsgraph.id_type_updated("COLLECTION") and not depsgraph.id_type_updated("MESH")
                and handlers._only_selection(depsgraph))
    except (AttributeError, ReferenceError, RuntimeError, TypeError):
        return False


WARM_STEP_S = 0.025    # one piece of what is made in idle time (task 0553d; with the longest single pass under 50 ms)
WARM_WAIT_S = 0.1      # between two pieces while the mouse moves (at rest 0.01)


def warm(delay: float = 0.5) -> None:
    """Make the boxes and the part tree (task 0875b) in idle time, in pieces of ~``WARM_STEP_S`` on a timer (as
    ``_prewarm_start``), so the first click after a load, an undo or a big hide does not pay for them (0.85 s on the 100k
    ship, task 0553a). A change of the model while they are made starts them again, at most a few times; never in a
    background Blender."""
    if bpy.app.background:
        return
    bpy.app.timers.register(warm_step(), first_interval=delay)


def _warm_pieces(scene, dg, key):
    """What the next click needs and does not have yet; yields between pieces."""
    from . import logic
    # A click needs the structure immediately. Hover has Blender's ray until its boxes are ready.
    if not logic.tree_kept():
        tree = logic.Tree.__new__(logic.Tree)
        yield from tree.grow(scene)
        logic.keep_tree(scene, tree)
    from . import pick, tree as tree_mod
    yield from tree_mod.warm_rows(scene)
    got = _B.get("index")
    if (got is None or got.key != key) and _moved_on(scene, dg, key, True) is None:
        yield 0
        idx = _Index.__new__(_Index)
        yield from idx.fill(scene, dg, key)
        _B.update(index=idx, last=idx, base=idx, eyes=False, seen=key, builds=_B["builds"] + 1, build_s=idx.seconds,
                  warmed=_B.get("warmed", 0) + 1)
        yield 0
    yield from pick.warm_levels(scene, logic.cached_tree(scene))


def warm_step():
    """The idle timer's function of ``warm`` (a test drives it by hand: call it until it returns None)."""
    _B["warm"] = token = object()
    state = {"work": None, "key": None, "tries": 0}

    def step():
        from . import hide_later, logic
        if _B.get("warm") is not token:
            return None
        try:
            scene = bpy.context.scene
            dg = bpy.context.evaluated_depsgraph_get()
            key = _key(scene, dg)
        except (AttributeError, ReferenceError, RuntimeError):
            return None
        if key is None:
            return None
        if state["key"] != (key, logic._TREE["gen"]):          # the model changed: start again
            state["tries"] += 1
            if state["tries"] > 5:
                return None
            state.update(key=(key, logic._TREE["gen"]), work=_warm_pieces(scene, dg, key))
        t0 = time.perf_counter()
        try:
            while True:                                       # at least one piece a step
                next(state["work"])
                if time.perf_counter() - t0 >= WARM_STEP_S:
                    break
        except StopIteration:
            return None
        except (AttributeError, ReferenceError, RuntimeError, ValueError):
            state["key"] = None                               # an object went away: start again at the next step
        finally:
            _B["piece_s"] = max(_B["piece_s"], time.perf_counter() - t0)
        return 0.01 if hide_later.rested(0.2) else WARM_WAIT_S

    return step


@dataclass
class Hover:
    """What is under the mouse. ``part`` is '' when no part is (``text`` says what is there)."""
    part: str = ""                  # object name
    face: int = -1                  # CAD face number on the part's mesh
    tris: tuple = (0, 0)            # its triangles: first, one past the last
    origin: Vector | None = None    # the axis the click would give (world), as ``joints.axis_from_hit``
    direction: Vector | None = None
    kind: str = ""                  # "hole", "shaft", "round", "flat", or "" (not a part)
    diameter: float = 0.0           # mm, round faces
    text: str = "Not a part"
    refused: str = ""               # why this picker does not take this spot
    ms: float = 0.0                 # time it took
    ends: tuple = field(default_factory=tuple)   # the axis line / arrow to draw: world points in pairs
    point: Vector | None = None     # point pickers: where the click lands (world)
    member: int = -1                # task 0475: a merged object (0341) – the part inside it under the mouse
    member_name: str = ""
    at: tuple = ()                  # task 0851e: where the ray meets the part (world), for words that depend on the place


def member_at(ob, index: int) -> tuple:
    """(member number, its record) of the part under polygon ``index`` of a merged object (task 0341: the polygon's
    ``fr_set`` names its face set, the set its member); (-1, None) for any other object or polygon."""
    from . import faces, merged
    if index < 0 or not merged.is_merged(ob) or ob.data is None:
        return -1, None
    me = ob.data
    attr = me.attributes.get(merged.SET_ATTR)
    if attr is None or attr.domain != "FACE" or not 0 <= index < len(attr.data):
        return -1, None
    s = int(attr.data[index].value) - 1
    text = me.get(faces.PROP_SETS) or ""
    got = _SETS.get(build.mesh_id(me))
    if got is None or got[0] != text:
        got = _SETS[build.mesh_id(me)] = (text, faces.get_sets(me))   # parsed once per mesh, not per mouse move
    sets = got[1]
    if not 0 <= s < len(sets):
        return -1, None
    k = sets[s].get("member")
    recs = merged.members_of(ob)
    if not isinstance(k, int) or not 0 <= k < len(recs):
        return -1, None
    return k, recs[k]


def _name_of(ob, index: int) -> tuple:
    """(the name the picker shows, member number): a merged object's member under the mouse is named as a part."""
    k, rec = member_at(ob, index)
    if rec is not None and rec.get("name"):
        return rec["name"], k
    return ob.get(build.PROP_NAME, ob.name), -1


def cast(scene, depsgraph, origin, direction, also=None):
    """The ray every axis picker uses: (part object, polygon, location, normal) or (hit object or None, -1, None,
    None) when no part is there. A sticker counts as the part under it (``decals.through``); a weld is looked through
    (task 0319). ``also(object)``: what this picker takes besides a machine's parts (task 0884c: the app's own vehicles)."""
    o, d = Vector(origin), Vector(direction)
    for _k in range(6):                                      # task 0319: a weld's bead and heat zone are looked through
        hit, loc, normal, index, ob, _m = ray(scene, depsgraph, o, d)
        if not hit or ob is None:
            return None, -1, None, None
        ob = getattr(ob, "original", ob)
        if ob.get(build.PROP_KIND) not in ("weld", "weld_heat"):
            break
        o = Vector(loc) + d.normalized() * 1e-5
    from . import decals
    ob, index, loc, normal = decals.through(ob, index, loc, normal)
    if (ob.get(build.PROP_KIND) != "part" or index < 0) and not (also is not None and also(ob)):
        return ob, -1, None, None
    return ob, max(index, 0), loc, normal                    # (an object that is drawn, not a mesh of its own, has no polygon)


def _mesh(me):
    """(polygons, CAD face starts, triangles (n, 3), points (m, 3)) of a mesh, read once. Never writes the mesh."""
    from . import faces
    n = len(me.polygons)
    hit = _MESH.get(build.mesh_id(me))
    if hit is not None and hit[0] == n and len(hit[3]) == len(me.vertices):
        return hit
    starts = None
    if faces.PROP_STARTS in me:
        arr = np.asarray(me[faces.PROP_STARTS], dtype=np.int64)
        if len(arr) >= 2 and arr[-1] == n:
            starts = arr
    if starts is None:
        starts = faces._starts_from_shape(me)               # an old mesh: worked out, not stored (only a look)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    hit = (n, starts, faces._triangles(me), co.reshape(-1, 3))
    _MESH[build.mesh_id(me)] = hit
    return hit


def face_shape(me, face: int):
    """Fill (triangle corners) and outline (edge ends) of one CAD face, part coordinates, float32; cached."""
    n, starts, tris, co = _mesh(me)
    key = (build.mesh_id(me), n, face)
    hit = _FACE.get(key)
    if hit is not None:
        return hit
    t = tris[int(starts[face]):int(starts[face + 1])]
    fill = co[t.reshape(-1)]
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1).astype(np.int64)
    m = int(e.max()) + 1 if len(e) else 1
    ek = np.sort(e[:, 0] * m + e[:, 1])                      # (task 0761: one number per edge – a row-wise unique
    first = np.r_[True, ek[1:] != ek[:-1]][:len(ek)]         #  took 0.33 s on a face of 300,000 triangles)
    count = np.diff(np.r_[np.flatnonzero(first), len(ek)])
    uniq = ek[first]
    one = uniq[count == 1]                                   # used by one triangle only: the face's border
    edge = np.stack([one // m, one % m], axis=1)
    outline = co[edge.reshape(-1)]
    if len(_FACE) > 400:
        _FACE.clear()
    _FACE[key] = (fill, outline)
    return fill, outline


def _size_text(mm: float) -> str:
    return f"{mm:.1f}".rstrip("0").rstrip(".")


def _axis_ends(ob, kind: str, o: Vector, d: Vector) -> tuple:
    """World points (in pairs) of the axis to draw: through the part and a little past it, or an arrow."""
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    size = max((corners[0] - c).length for c in corners) or 0.05
    if kind == "flat":
        length = min(max(0.2 * size, 0.03), 0.6)
        tip = o + d * length
        a = d.orthogonal().normalized()
        b = d.cross(a).normalized()
        h = length * 0.22
        pts = [o, tip]
        for side in (a, -a, b, -b):
            pts += [tip, tip - d * h + side * h * 0.45]
        return tuple(pts)
    ts = [(c - o).dot(d) for c in corners]
    extra = 0.12 * (max(ts) - min(ts)) + 0.01
    return (o + d * (min(ts) - extra), o + d * (max(ts) + extra))


def look(scene, depsgraph, origin, direction, refuse=None) -> Hover:
    """What a click along this ray would pick: the part, its CAD face, the axis (``joints.axis_from_hit``) and the text.
    ``refuse(part, origin, direction)`` returns why the picker would not take it ('' = fine)."""
    from . import joints
    t0 = time.perf_counter()
    ob, index, loc, normal = cast(scene, depsgraph, origin, direction)
    if index < 0:
        what = "empty space" if ob is None else "the floor, the surroundings or a helper"
        h = Hover(text=f"Not a part ({what})")
        h.ms = (time.perf_counter() - t0) * 1000.0
        return h
    o, d, desc = joints.axis_from_hit(ob, index, loc, normal)
    name, member = _name_of(ob, index)
    face, tris = -1, (index, index + 1)
    if ob.type == "MESH" and ob.data is not None:
        n, starts, _t, _c = _mesh(ob.data)
        if 0 <= index < n:
            face = int(np.searchsorted(starts, index, side="right") - 1)
            tris = (int(starts[face]), int(starts[face + 1]))
    m = re.search(r"Ø([\d.]+)", desc)
    dia = float(m.group(1)) if m else 0.0
    if desc.startswith("round"):
        radial = Vector(loc) - o
        radial -= d * radial.dot(d)
        if abs(Vector(normal).dot(d)) > 0.99999:
            kind = "shaft"                              # the flat end of a shaft
        elif radial.length < 1e-9:
            kind = "round"
        else:
            kind = "hole" if Vector(normal).dot(radial) < 0 else "shaft"
        word = {"hole": "Hole", "shaft": "Shaft", "round": "Round face"}[kind]
        what = (f"{word} Ø{units.show(dia, 'size', stored='mm', mdec=1, trim=True)}" if dia else word) + " – axis through its centre"
    else:
        kind = "flat"
        what = "Flat face – axis at right angles to it"
    h = Hover(part=ob.name, face=face, tris=tris, origin=o, direction=d, kind=kind, diameter=dia,
              text=f"{name}: {what}", member=member, member_name=name if member >= 0 else "", at=tuple(loc))
    if refuse is not None:
        try:
            why = refuse(ob, o, d) or ""
        except Exception as exc:  # noqa: BLE001 - a check must never break the pick
            why = str(exc)
        if why:
            h.refused = why
            h.text = f"{name}: {why}"
    h.ends = _axis_ends(ob, kind, o, d)
    if face >= 0:
        face_shape(ob.data, face)                            # cached now: the draw only fetches it
    h.ms = (time.perf_counter() - t0) * 1000.0
    return h


def look_point(scene, depsgraph, origin, direction, note=None, refuse=None, also=None) -> Hover:
    """What a click of a point picker would hit along this ray: the part, its CAD face and the spot.
    ``note(part, name, face, location, normal)`` gives the words ("Sharp spot here"); ``refuse(part, location,
    normal)`` returns why this picker would not take the spot ('' = fine)."""
    t0 = time.perf_counter()
    ob, index, loc, normal = cast(scene, depsgraph, origin, direction, also)
    if index < 0:
        what = "empty space" if ob is None else "the floor, the surroundings or a helper"
        h = Hover(text=f"Not a part ({what})")
        h.ms = (time.perf_counter() - t0) * 1000.0
        return h
    name, member = _name_of(ob, index)
    face, tris = -1, (index, index + 1)
    if ob.type == "MESH" and ob.data is not None:
        n, starts, _t, _c = _mesh(ob.data)
        if 0 <= index < n:
            face = int(np.searchsorted(starts, index, side="right") - 1)
            tris = (int(starts[face]), int(starts[face + 1]))
    text = name
    if note is not None:
        try:
            text = note(ob, name, face, Vector(loc), Vector(normal)) or name
        except Exception:  # noqa: BLE001 - words must never break the pick
            text = name
    h = Hover(part=ob.name, face=face, tris=tris, kind="point", point=Vector(loc), text=text, member=member,
              member_name=name if member >= 0 else "")
    if refuse is not None:
        try:
            why = refuse(ob, Vector(loc), Vector(normal)) or ""
        except Exception as exc:  # noqa: BLE001
            why = str(exc)
        if why:
            h.refused = why
            h.text = f"{name}: {why}"
    if face >= 0:
        face_shape(ob.data, face)
    h.ms = (time.perf_counter() - t0) * 1000.0
    return h


# ---------------------------------------------------------------------------
# a running pick
# ---------------------------------------------------------------------------

def enabled() -> bool:
    from . import prefs
    p = prefs.get()
    return True if p is None else bool(getattr(p, "hover_highlight", True))


def _region_ray(context, event):
    """(region, origin, direction) of the 3D view under the mouse, or None (side panel, header, another editor – or a
    view whose numbers cannot be inverted: task 0747, the wheel then heals it in ``view_nav``, never an error box)."""
    from bpy_extras import view3d_utils
    from .ops_motion import _inside, over_panel
    area = context.area
    if area is None or area.type != "VIEW_3D" or over_panel(context, event):
        return None
    region = next((r for r in area.regions if r.type == "WINDOW" and _inside(r, event)), None)
    if region is None or region.data is None:
        return None
    co = (event.mouse_x - region.x, event.mouse_y - region.y)
    try:
        return (region, view3d_utils.region_2d_to_origin_3d(region, region.data, co),
                view3d_utils.region_2d_to_vector_3d(region, region.data, co))
    except ValueError:                      # "matrix does not have an inverse" (task 0747)
        return None


def pick(context, event, also=None):
    """The click: (part, polygon, location, normal) or None – the same ray and part as the highlight (``also``: as ``start``'s)."""
    ray = _region_ray(context, event)
    if ray is None:
        return None
    ob, index, loc, normal = cast(context.scene, context.evaluated_depsgraph_get(), ray[1], ray[2], also)
    if index < 0:
        return None
    return ob, index, loc, normal


def start(context, op, prompt: str, refuse=None, point: bool = False, note=None, also=None) -> None:
    """A pick starts (in its ``invoke``). ``refuse(part, origin, direction)``: '' or why this picker will not take
    that spot (drawn in red with the reason). ``point=True``: a point picker (see ``look_point``; ``refuse`` then gets
    ``(part, location, normal)``). ``also(object)``: a point picker takes this too, though it is no part of a machine."""
    end(None, context)                                       # one pick at a time
    watch(op)                                                # task 0681: Ctrl+Z ends it (``undo_asked``)
    _S.update(op=op, prompt=prompt, hover=None, mouse=None, area=0, batches={}, status=None, refuse=refuse,
              point=point, note=note, also=also)
    _add_handlers()
    _status(context)
    _boxes_start(context)
    _prewarm_start(context.scene)


def _boxes_start(context) -> None:
    """Task 0475: make the boxes when a pick starts, so the first mouse move already uses them."""
    try:
        box_index(context.scene, context.evaluated_depsgraph_get(), build_now=True)
    except (AttributeError, ReferenceError, RuntimeError):
        pass


def _prewarm_start(scene) -> None:
    """Task 0210: read the face tables of the visible parts' meshes while the picker waits for the mouse, in pieces
    of ~40 ms on a timer (the first hover over a big part cost 70-115 ms, later ones ~4 ms)."""
    try:
        meshes, seen = [], set()
        for ob in scene.objects:
            if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part" and not ob.hide_viewport \
                    and ob.visible_get() and ob.data is not None and ob.data.session_uid not in seen:
                seen.add(ob.data.session_uid)
                meshes.append((len(ob.data.polygons), ob.name))
    except (AttributeError, ReferenceError, RuntimeError):
        return
    meshes.sort(reverse=True)                                # the big parts first: they cost most
    names = [n for _c, n in meshes]
    _S["warm"] = token = object()

    def step():
        if _S.get("warm") is not token or _S.get("op") is None:
            return None
        t0 = time.perf_counter()
        while names and time.perf_counter() - t0 < 0.04:
            ob = bpy.data.objects.get(names.pop(0))
            try:
                if ob is not None and ob.data is not None:
                    _mesh(ob.data)
            except (AttributeError, ReferenceError, RuntimeError):
                pass
        return 0.01 if names else None

    _S["warm_step"] = step
    bpy.app.timers.register(step, first_interval=0.01)


def prompt(context, text: str) -> None:
    """New words for the status bar (the next click), the highlight stays."""
    _S["prompt"] = text
    _S["status"] = None
    _status(context)


def _status(context) -> None:
    h = _S.get("hover")
    text = _S.get("prompt") or ""
    if h is not None:
        text = f"{h.text}   ·   {text}"
    if text == _S.get("status"):
        return
    _S["status"] = text
    try:
        context.workspace.status_text_set(text)
    except Exception:  # noqa: BLE001
        pass


def on_event(op, context, event) -> None:
    """Call first in the picker's modal: a mouse move updates the highlight (the event still passes through)."""
    if _S.get("op") is not op or event.type not in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
        return
    move(context, event)


def move(context, event) -> Hover | None:
    """Work out what is under the mouse and redraw when it changed."""
    pos = (event.mouse_x, event.mouse_y)
    previous = _S.get("area")
    area = context.area.as_pointer() if context.area else 0
    if previous == area and pos == _S.get("mouse") and _S.get("hover") is not None:
        return _S["hover"]
    _S["mouse"] = pos
    old = _S.get("hover")
    ray = _region_ray(context, event) if enabled() else None
    if ray is None:
        h = None
    else:
        if _S.get("point"):
            h = look_point(context.scene, context.evaluated_depsgraph_get(), ray[1], ray[2], _S.get("note"),
                           _S.get("refuse"), _S.get("also"))
        else:
            h = look(context.scene, context.evaluated_depsgraph_get(), ray[1], ray[2], _S.get("refuse"))
    _S["area"] = area if h is not None else 0
    _S["hover"] = h
    _status(context)
    if old is not None and previous != _S["area"]:
        _redraw(previous)
    if h is not None:
        from .redraw import regions
        regions(context.area, "WINDOW")
    return h


def current() -> Hover | None:
    """The highlight now (None: nothing drawn)."""
    return _S.get("hover") if _S.get("op") is not None else None


def active() -> bool:
    return _S.get("op") is not None


def end(op, context=None) -> None:
    """The pick is over (or ``op`` None: whatever pick runs): nothing is drawn any more."""
    if op is not None and _S.get("op") is not op:
        return
    previous = _S.get("area")
    _S.update(op=None, hover=None, mouse=None, area=0, batches={}, status=None, refuse=None, point=False, note=None, also=None)
    _remove_handlers()
    _redraw(previous)


def clear() -> None:
    """Forget what is under the mouse (undo: the parts were made again); the next move works it out again."""
    _MESH.clear()
    _FACE.clear()
    _redraw(_S.get("area"))
    _S.update(hover=None, mouse=None, batches={}, area=0)


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def _redraw(previous) -> None:
    """Erase the old highlight even when the mouse is now in another window."""
    if not previous:
        return
    from .redraw import regions
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D" and area.as_pointer() == previous:
                regions(area, "WINDOW")
                return


def _add_handlers() -> None:
    if _S["handles"] or bpy.app.background:
        return
    try:
        _S["handles"] = [bpy.types.SpaceView3D.draw_handler_add(_draw_view, (), "WINDOW", "POST_VIEW"),
                         bpy.types.SpaceView3D.draw_handler_add(_draw_text, (), "WINDOW", "POST_PIXEL")]
    except Exception:  # noqa: BLE001
        _S["handles"] = []


def _remove_handlers() -> None:
    for hnd in _S.get("handles") or []:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(hnd, "WINDOW")
        except Exception:  # noqa: BLE001
            pass
    _S["handles"] = []


def _alive() -> bool:
    """The pick still runs: a finished operator is freed, reading it then raises."""
    op = _S.get("op")
    if op is None:
        return False
    try:
        op.bl_idname
        return True
    except ReferenceError:
        return False


def _end_later():
    if not _alive():
        end(None)
    return None


def _lines(shader, pts, color, width):
    from gpu_extras.batch import batch_for_shader
    import gpu
    vp = gpu.state.viewport_get()
    shader.uniform_float("viewportSize", (vp[2], vp[3]))
    shader.uniform_float("lineWidth", width)
    shader.uniform_float("color", color)
    batch_for_shader(shader, "LINES", {"pos": pts}).draw(shader)


def _draw_view() -> None:
    h = _S.get("hover")
    if h is None or not h.part or not bpy.context.area or bpy.context.area.as_pointer() != _S.get("area"):
        return
    if not _alive():                                         # the pick ended without saying so (an error)
        if not bpy.app.timers.is_registered(_end_later):
            bpy.app.timers.register(_end_later, first_interval=0.0)
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        ob = bpy.data.objects.get(h.part)
        if ob is None:
            return
        col = NO if h.refused else COLOUR
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")                     # on top of the model: the whole hole shows
        if h.face >= 0 and ob.type == "MESH":
            key = (ob.data.name, h.face)
            hit = _S["batches"].get(key)
            if hit is None:
                fill, outline = face_shape(ob.data, h.face)
                flat = gpu.shader.from_builtin("UNIFORM_COLOR")
                hit = (batch_for_shader(flat, "TRIS", {"pos": fill}), outline)
                _S["batches"] = {key: hit}                   # one face at a time
            gpu.matrix.push()
            gpu.matrix.multiply_matrix(ob.matrix_world)
            flat = gpu.shader.from_builtin("UNIFORM_COLOR")
            flat.uniform_float("color", (*col, FILL_ALPHA))
            hit[0].draw(flat)
            if len(hit[1]):
                line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
                _lines(line, hit[1], DARK, 4.0)
                _lines(line, hit[1], (*col, 1.0), 2.0)
            gpu.matrix.pop()
        if h.point is not None:                              # the spot the click lands on: a dot with a dark ring
            flat = gpu.shader.from_builtin("UNIFORM_COLOR")
            dot = [tuple(h.point)]
            for size, c in ((14.0, DARK), (9.0, (*col, 1.0))):
                gpu.state.point_size_set(size)
                flat.uniform_float("color", c)
                batch_for_shader(flat, "POINTS", {"pos": dot}).draw(flat)
        if h.ends:
            pts = [tuple(p) for p in h.ends]
            line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
            _lines(line, pts, DARK, 5.0)
            _lines(line, pts, (*col, 1.0), 2.5)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _draw_text() -> None:
    h = _S.get("hover")
    if h is None or _S.get("mouse") is None:
        return
    try:
        area = bpy.context.area
        region = bpy.context.region
        if area is None or region is None or area.as_pointer() != _S.get("area"):
            return
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        scale = bpy.context.preferences.system.ui_scale or 1.0
        x = _S["mouse"][0] - region.x + int(18 * scale)
        y = _S["mouse"][1] - region.y - int(30 * scale)
        font = 0
        blf.size(font, 13 * scale)
        w, th = blf.dimensions(font, h.text)
        pad = 5 * scale
        x = min(x, region.width - w - 2 * pad)
        box = [(x - pad, y - pad), (x + w + pad, y - pad), (x + w + pad, y + th + pad), (x - pad, y + th + pad)]
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        flat.uniform_float("color", DARK)
        batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
        col = NO if h.refused else (COLOUR if h.part else (0.8, 0.8, 0.8))
        blf.color(font, *col, 1.0)
        blf.position(font, x, y, 0)
        blf.draw(font, h.text)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# a pick ends on undo (task 0681)
# ---------------------------------------------------------------------------
#
# The owner's pick (0670 choice 2): a pick ends itself when Ctrl+Z is pressed – end the pick, then undo, as Blender's
# own tools do. A modal that let Ctrl+Z through kept what its ``invoke`` held (a property group, a part) and read it
# at the next mouse move, after the undo had freed it: Blender stopped (0670's C1, 3 of 3). Every modal of the app's
# picks starts with::
#
#     asked = hover.undo_asked(self, event)
#     if asked:
#         self._end(context)                    # 'done': only the drawing, the cursor, the status bar
#         return hover.passed(asked, changed=<the pick changed the project since its start>)
#
# ``undo_asked`` says "key" for the undo / redo keys of the keymap (Ctrl+Z, Ctrl+Shift+Z, Ctrl+Alt+Z – read from
# the user's keymap, so a changed key counts too): the modal ends, and ``passed`` hands the key on, so Blender's undo
# runs right after the pick ended. A pick that changed the project returns FINISHED with it: its own undo step goes
# in first (its UNDO flag), and the key's undo takes it away again – the project as before the pick, and
# Ctrl+Shift+Z brings the pick's work back. One that changed nothing returns CANCELLED: the key undoes what came
# before, as it would without the pick. "done" is the backstop: an undo or a redo already ran while the modal waited
# (Edit > Undo, a script) – ``_before_undo`` counted it and took the highlight and its callbacks away before Blender
# loaded the step; the modal ends at its next event, touching nothing it kept from before.

_UNDO = [0]                           # undo / redo steps Blender has loaded (counted before each one is loaded)
UNDO_OPS = ("ed.undo", "ed.redo", "ed.undo_history")
_UNDO_KEYS: dict = {}                 # keyconfig name -> the undo / redo keys: (type, ctrl, shift, alt, oskey)
_FALLBACK_KEYS = (("Z", 1, 0, 0, 0), ("Z", 1, 1, 0, 0), ("Z", 1, 0, 1, 0))


def watch(op) -> None:
    """A modal starts that ends when the user undoes (``hover.start`` does it for every hover pick)."""
    try:
        op._fr_undo_at = _UNDO[0]
    except (AttributeError, ReferenceError, TypeError):
        pass


def undo_count() -> int:
    """How many undo / redo steps were loaded since the app started (tests)."""
    return _UNDO[0]


def _undo_keys() -> tuple:
    try:
        kc = bpy.context.window_manager.keyconfigs.user
        name = kc.name
    except (AttributeError, ReferenceError, RuntimeError):
        return _FALLBACK_KEYS
    keys = _UNDO_KEYS.get(name)
    if keys is None:
        found = []
        try:
            for km in kc.keymaps:
                for kmi in km.keymap_items:
                    if kmi.idname in UNDO_OPS and kmi.active and kmi.value in {"PRESS", "ANY"}:
                        found.append((kmi.type, -1 if kmi.any else int(kmi.ctrl), -1 if kmi.any else int(kmi.shift),
                                      -1 if kmi.any else int(kmi.alt), -1 if kmi.any else int(kmi.oskey)))
        except (AttributeError, ReferenceError, RuntimeError):
            found = []
        keys = _UNDO_KEYS[name] = tuple(found) or _FALLBACK_KEYS
    return keys


def undo_key(event) -> bool:
    """The event is a press of a key the keymap gives to undo, redo or the undo history."""
    try:
        if event.value != "PRESS":
            return False
        typ, mods = event.type, (event.ctrl, event.shift, event.alt, event.oskey)
    except (AttributeError, ReferenceError):
        return False
    for k in _undo_keys():
        if k[0] == typ and all(m == -1 or bool(m) == bool(e) for m, e in zip(k[1:], mods)):
            return True
    return False


def undo_asked(op, event) -> str:
    """'' – go on; 'key' – the event is the undo / redo key: end the pick now and return ``passed(...)``; 'done' – an
    undo or redo already ran since the pick started: end now and touch nothing kept from before (a part, a property
    group item: look up names again – or better, nothing)."""
    at = getattr(op, "_fr_undo_at", None)
    if at is None:
        watch(op)
    elif at != _UNDO[0]:
        return "done"
    return "key" if undo_key(event) else ""


def passed(asked: str, changed: bool = False) -> set:
    """What a modal returns once it ended for ``undo_asked``: on the key, FINISHED (``changed``: its undo step goes in
    and the key's undo takes it away) or CANCELLED, both with PASS_THROUGH so the key reaches Blender's undo; after an
    undo that already ran, CANCELLED (a FINISHED step then would wipe what Ctrl+Shift+Z could bring back)."""
    if asked == "key":
        return {"FINISHED", "PASS_THROUGH"} if changed else {"CANCELLED", "PASS_THROUGH"}
    return {"CANCELLED"}


@persistent
def _before_undo(_dummy=None):
    """Before Blender loads an undo / redo step: every watched modal is over (``undo_asked`` says 'done'), and the
    running pick's highlight goes with the callbacks its ``invoke`` gave (they may hold what the undo frees)."""
    _UNDO[0] += 1
    if _S.get("op") is not None or _S.get("hover") is not None:
        end(None)


# ---------------------------------------------------------------------------
# undo, another file
# ---------------------------------------------------------------------------

@persistent
def _after_undo(_dummy=None):
    stale()
    _MBOX.clear()
    if _S.get("op") is not None or _S.get("hover") is not None:
        clear()
    warm()


@persistent
def _after_load(_dummy=None):
    warm()


@persistent
def _before_load(_dummy=None):
    end(None)
    _UNDO_KEYS.clear()                                       # (another project may come with its own keymap)
    stale()
    _MESH.clear()
    _FACE.clear()
    _MBOX.clear()
    _SETS.clear()


@persistent
def _on_update(_scene=None, depsgraph=None):
    """Task 0475: any change the depsgraph saw (a move, a joint, hide / show, an object added or removed, a mesh
    edited) makes the boxes stale; when a mesh changed, the meshes' own boxes are read again. Never looks at the
    single updates' IDs (a model update frees many while this runs). The app's own click's selection keeps them
    (``own_selection``, task 0553d). Task 0875b: an update without collections (nothing came, went, got another parent,
    mesh or modifier) and without meshes only moved, hid or showed parts."""
    if depsgraph is not None and _keep_for_selection(depsgraph):
        return
    _changed_by(depsgraph)


def _changed_by(depsgraph) -> None:
    try:
        mesh = depsgraph is None or depsgraph.id_type_updated("MESH")
        there = not mesh and not depsgraph.id_type_updated("COLLECTION")
        eyes = not there or depsgraph.id_type_updated("SCENE")
    except (AttributeError, ReferenceError, RuntimeError, TypeError):
        mesh, there, eyes = True, False, True
    stale(moved=there, eyes=eyes)
    if mesh:
        _MBOX.clear()


@persistent
def _on_frame(_scene=None, depsgraph=None):
    _changed_by(depsgraph)
    _B["eyes"] = True                                        # a Build's keys hide and show


_HANDLERS = (("undo_pre", _before_undo), ("redo_pre", _before_undo), ("undo_post", _after_undo), ("redo_post", _after_undo), ("load_pre", _before_load), ("load_post", _after_load),
             ("depsgraph_update_post", _on_update), ("frame_change_post", _on_frame))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
    end(None)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the hover highlight's preference (drawn in Settings > General's first section, prefs.draw_general).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty  # noqa: E402

PREFS = {
    "hover_highlight": BoolProperty(
        name="Highlight what is under the mouse when picking", default=True,
        description="While you click on the model to pick something (an axis for a joint, a cylinder's pins, the sharp "
                    "spot, a label's point, a decal, a trail point, the CNC zero, a nozzle, a tool-changer pocket), the "
                    "face a click would use lights up in magenta with a short note, before you click. Switch it off "
                    "if it ever gets in the way; the clicks work the same"),
}
