"""The terrain in the scene (task 0627b P1; designed in prep 0627, ``tasks/0627_prep/DESIGN.md`` §3.3–3.4). The numbers
live in ``core/terrain.py`` (``tasks/0627/TERRAIN-API.md``); this file makes them into Blender objects and back.

**Tiles.** One object per tile ("FR terrain 3,-2", tag ``TAG`` = (tx, ty)), standing at its tile's corner (its mesh's
points are relative to it: 32-bit numbers stay good far from the origin). The mesh holds the heights as drawn, the
``custom_normal`` from the dense array (a border's normals are its neighbour's, bit for bit: no seams), the shares as
drawn ``fr_tw0`` / ``fr_tw1`` (FLOAT_COLOR, slots 0–3 / 4–7: the plants read them), the **levels** ``fr_tz0`` /
``fr_tz1`` the material mixes the grounds by (task 0800, ``core/ground_looks.levels``: the shares spread a little past
the painted line; a neighbour tile's follow when the paint near their border changed) and the user's work for undo:
``fr_tb`` (base), ``fr_tp0`` / ``fr_tp1`` (the painted shares), ``fr_tc_<name>`` (channels). All tiles are made in a
new collection (tag ``COLL_TAG``) that is linked into the scene ONCE at the end (0551c: one relations change). A brush
rewrites only its dirty tiles **in place** (``foreach_set``, same point count): no new objects, no relations change
(0498). Tiles are unselectable and carry no ``fr_env`` (``surroundings.clear`` removes every ``fr_env`` object), no
``fr_kind`` (so the part walks – clash check, Structure, model updates, the web 3D page – never meet them).

**One terrain per scene**: its collection is found by ``COLL_TAG`` among ``scene.collection.children`` (the name may
get ".001"). The settings (step, tiles, slots, stamps – ``core/terrain.to_data``'s dict) are JSON on the collection
(``META``), kept current after every change of them, so an undo brings them back with the tiles.

**Saving – the project stays small** (owner's rule; DESIGN §3.4): ``save_pre`` packs the work into ONE text
(``core/terrain.store_text``) on the collection (``STORE``) and empties every tile's geometry; ``save_post`` makes the
tiles again from the core in memory and drops the text. A save that fails never sends ``save_post``: a one-shot timer
started in ``save_pre`` makes any tile that is still empty again (``refill_empty``). ``load_post`` reads the store
back into the core and the tiles (or, in a file whose tiles are full – Blender's own autosave writes memory as it is –
reads the tiles). ``undo_post`` / ``redo_post`` drop the cache: the next ``current`` reads the work back from the
tiles' attributes (undo replaced the meshes). A project from a newer app (``compat.blocked``) is never written.

**The machine's pad** (a ``core/terrain.Pad`` stamp): its rect is the models' footprint, measured once from the parts
(``_measure``; never at a redraw) and kept per model root in the root's own frame (``BOXES``), so ``pad_off`` can tell
cheaply – from the roots' places only – whether a model has moved off it; ``fit_pad`` measures again.
"""

from __future__ import annotations

import json
import math
import time
import zlib

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import ground_looks as G
from ..core import ground_wear as GW
from ..core import terrain as T
from ..core import water as _water  # noqa: F401 – task 0631b: its stamp kinds known before a store is read
from ..core import workshop_site as _site  # noqa: F401 – task 0630b: the buildings' and yards' stamps too
from . import ground_view

COLL = "FR terrain"
TAG = "fr_terrain_tile"          # on each tile: (tx, ty)
COLL_TAG = "fr_terrain"          # on the terrain's collection: the scene's name when it was made
META = "fr_terrain_meta"         # on the collection: the settings (``to_data``'s dict) as JSON – undo brings it back
STORE = "fr_terrain_store"       # on the collection, only in a saved file: ``T.store_text``
BOXES = "fr_terrain_boxes"       # on the collection: {model root's name: [local min, local max]} of the last measure
MAT = "FR terrain"
LEVELS = ("fr_tz0", "fr_tz1")    # task 0800: ``ground_looks.LEVELS``
TINT = "fr_tt"                   # … and ``ground_looks.TINT``: what the colours are multiplied by at a point
VARY = "fr_tv"                   # … and ``ground_looks.VARY``: worn, damp, stony, bare places (a tile's never change)
MATS = 2 * T.SLOTS               # a tile's materials: per slot the mixing one in its colour, then per slot its ground alone
PREFIX = "FR terrain "
PAD = "pad"
TILE_POINTS = (T.TILE + 1) ** 2
REFILL_AFTER = 1.0               # s: the safety timer of a save that never finished
PAD_TOL = 1e-3                   # m: a pad this close to the models' footprint has not moved

AFTER_UPDATE: list = []          # hooks fn(scene, tiles): the tiles written (the Map view's refresh; task 0628b: the
#                                  plants; task 0629b: the roads' holes) – also after a read (open, undo) and the tiles
#                                  made again after a save
_FILLED: list = []               # task 0629b: tiles ``_sync_tiles`` made or filled (Grow): told to the AFTER_UPDATE
#                                  hooks once the core is kept (``_flush``); a read / refill tells every tile (``_all``)
TIMES: dict = {}                 # the last operations' times (s) – tests and the PC check read them

_CACHE: dict = {}                # collection pointer -> T.Terrain: ONE core per terrain collection, whichever scene
#                                  asks (a Linked copy of a scene shares the collection; a renamed scene keeps it)
_REFUSED: dict = {}              # collection pointer -> (fingerprint of its store, the refusal in words): read once
_EMPTIED: list = []              # collections save_pre emptied, until save_post / the timer fills them again
_FACES: dict = {}


# ---------------------------------------------------------------------------------------------------- finding things

def collection(scene):
    """The scene's terrain collection, or None."""
    if scene is None:
        return None
    for c in scene.collection.children:
        if c.get(COLL_TAG) is not None:
            return c
    return None


def is_tile(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def tiles(scene) -> list:
    """The scene's tile objects (none: [])."""
    coll = collection(scene)
    return [ob for ob in coll.objects if ob.get(TAG) is not None] if coll is not None else []


def _tile_map(coll) -> dict:
    out = {}
    for ob in coll.objects:
        tid = ob.get(TAG)
        if tid is not None:
            out[(int(tid[0]), int(tid[1]))] = ob
    return out


def tile_name(tx: int, ty: int) -> str:
    return f"{PREFIX}{tx},{ty}"


def _key(scene, coll) -> int:
    """The kept core's key: the terrain's collection alone (never the scene's name: a rename, or a Linked copy of
    the scene that shares the collection, must find the same core)."""
    return coll.as_pointer()


def forget() -> None:
    """Drop every kept terrain (a load, an undo): the next ``current`` reads it from the project."""
    _CACHE.clear()


# ---------------------------------------------------------------------------------------------------- the tile meshes

def _faces() -> np.ndarray:
    if "f" not in _FACES:
        f = np.ascontiguousarray(T.Terrain.tile_faces().reshape(-1), dtype=np.int32)     # a plain dict, not an ID
        _FACES.update(f=f, s=np.arange(0, len(f), 4, dtype=np.int32))
    return _FACES["f"]


def _attr(me, name: str, kind: str):
    a = me.attributes.get(name)
    if a is None or a.data_type != kind or a.domain != "POINT":
        if a is not None:
            me.attributes.remove(a)
        a = me.attributes.new(name, kind, "POINT")
    return a


def _arrays(t: T.Terrain, tx: int, ty: int) -> dict:
    """``Terrain.tile_arrays`` and the levels ``z0`` / ``z1`` the picture mixes the grounds by (task 0800)."""
    arr = t.tile_arrays(tx, ty)
    arr.update(_level_arrays(t, tx, ty))
    return arr


def _points_xy(t: T.Terrain, tx: int, ty: int) -> tuple:
    """The world x and y of a tile's points (rows, columns)."""
    rows, cols = t.tile_window(tx, ty)
    ys, xs = np.mgrid[rows, cols]
    return t.origin[0] + xs * t.step, t.origin[1] + ys * t.step


def _places(t: T.Terrain, tx: int, ty: int) -> tuple:
    """A tile's ``vary`` and ``border`` noise, kept on the terrain: they come from its place in the world alone, and a
    stroke has no time for them."""
    kept = t.__dict__.setdefault("_fr_places", {})
    x, y = _points_xy(t, tx, ty)
    key = (float(x[0, 0]), float(y[0, 0]), x.shape, t.step)
    if key not in kept:
        kept[key] = (G.vary(x, y), G.border(x, y))
    return kept[key]


def swept_ways(scene, t):
    """Update the wheel limits of the swept ways the user has made, at render
    preparation. A changed or removed way leaves no marks on the next picture."""
    from . import combo_room, drive

    items = getattr(getattr(scene, "fresing", None), "drives", ())
    key, old = getattr(t, "_wheel_marks", (None, {}))
    if not items and not old:
        return
    ways = {o[combo_room.TAG]: o.get(combo_room.MADE) for o in scene.objects if combo_room.TAG in o}
    wanted = [it for it in items if it.name in ways and not combo_room.old(scene, it)]
    now = t.origin, t.shape, t.step, tuple((it.name, ways[it.name]) for it in wanted)
    if now == key:
        return
    routes = []
    for item in wanted:
        try:
            if drive.read(item).kind not in drive.SURFACES:
                routes.append(combo_room.sweep(scene, item))
        except (ValueError, RuntimeError) as exc:
            print(f"Fresing Render: the tyre marks of {item.name} are left out ({exc})")
    new = GW.swept_tiles(t, routes)
    t._wheel_marks = now, new
    if not old and not new:
        return
    have = _tile_map(collection(scene))
    for tile in old.keys() | new.keys():
        ob = have.get(tile)
        if ob is not None and _full(ob):
            # Refresh only the marks. A user may have painted individual faces.
            arr = _level_arrays(t, *tile)
            for k, name in (("tt", TINT), ("use", GW.USE)):
                _attr(ob.data, name, "FLOAT_COLOR").data.foreach_set("color", arr[k].ravel())
            ob.data.update()


def _level_arrays(t: T.Terrain, tx: int, ty: int) -> dict:
    """What the picture mixes the grounds by at a tile's points: ``z0`` / ``z1`` = the slots' bases, ``tt`` = the tints, and
    ``one`` = the points that hold one ground alone."""
    kinds = [s.kind for s in t.slots]
    places, noise = _places(t, tx, ty)
    L = G.levels(t.shares, t.tile_window(tx, ty), kinds, t.step, noise=noise)
    wear = getattr(t, "detail_wear", True)
    use = GW.marks(t, (tx, ty), L, getattr(t, "_fr_used", ())) if wear else np.zeros((*L.shape[1:], 4), np.float32)
    Z = G.bases(L, kinds).reshape(T.SLOTS, -1).T
    wheels = getattr(t, "_wheel_marks", (None, {}))[1].get((tx, ty))
    if wheels is not None:
        np.maximum(use[..., 0], wheels, out=use[..., 0])
    tone = G.tints(L, kinds, places)
    tone[..., :3] *= (1.0 - .18 * use[..., 0:1] - .36 * use[..., 3:4])
    return {"use": use.reshape(-1, 4), "edge": (G.contacts(L, kinds, places) if wear else np.zeros_like(use)).reshape(-1, 4),
            "pool": GW.pools(t, t.tile_window(tx, ty)).ravel() if wear else np.zeros(len(Z), np.float32), "z0": np.ascontiguousarray(Z[:, :4]), "z1": np.ascontiguousarray(Z[:, 4:]),
            "tt": tone.reshape(-1, 4), "one": G.alone(L).reshape(-1), "vary": places}


_DRAWN = (("z0", LEVELS[0]), ("z1", LEVELS[1]), ("tt", TINT), ("use", GW.USE), ("edge", GW.EDGE))


def _write_levels(me, t: T.Terrain, tx: int, ty: int) -> bool:
    """A tile's levels (and its faces' materials) written again when they are not the ones it has; True when written."""
    arr = _level_arrays(t, tx, ty)
    same = True
    shares_changed = False
    for key, name in _DRAWN:
        a = me.attributes.get(name)
        if a is None or len(a.data) != len(arr[key]):
            shares_changed = shares_changed or name in LEVELS
            same = False
            break
        have = np.empty(arr[key].size, np.float32)
        a.data.foreach_get("color", have)
        if not np.array_equal(have, arr[key].reshape(-1)):
            same = False
            shares_changed = shares_changed or name in LEVELS
    pool = me.attributes.get(GW.POOL)
    if same and pool is not None:
        have = np.empty_like(arr["pool"])
        pool.data.foreach_get("value", have)
        if np.array_equal(have, arr["pool"]):
            return False
    _attr(me, GW.POOL, "FLOAT").data.foreach_set("value", arr["pool"])
    for key, name in _DRAWN:
        _attr(me, name, "FLOAT_COLOR").data.foreach_set("color", arr[key].reshape(-1))
    if shares_changed or len(me.materials) < MATS:
        win = t.tile_window(tx, ty)
        S = t.shares[:, win[0], win[1]].reshape(T.SLOTS, -1).T
        _face_slots(me, {"w0": S[:, :4], "w1": S[:, 4:], **arr})
    me.update()
    return True


def _sides(t: T.Terrain, tx: int, ty: int) -> tuple:
    """A fingerprint of the drawn shares along each side of a tile (west, east, south, north), as wide as a
    neighbour's levels look over the border."""
    n = max(G.reach_points(t.step), round(2.0 / t.step)) + 1
    win = t.tile_window(tx, ty)
    w, h = t.shares[(slice(None), *win)], t.h[win]
    return tuple(zlib.crc32(a.tobytes(), zlib.crc32(b.tobytes())) for a, b in
                 ((w[:, :, :n], h[:, :n]), (w[:, :, -n:], h[:, -n:]), (w[:, :n], h[:n]), (w[:, -n:], h[-n:])))


def _neighbours(t: T.Terrain, ids) -> set:
    """The tiles beside ``ids`` whose levels may have changed with them (their paint near the border did)."""
    kept = t.__dict__.setdefault("_fr_sides", {})
    out = set()
    for tid in ids:
        now, was = _sides(t, *tid), kept.get(tid)
        kept[tid] = now
        w, e, s, n = (was is None or a != b for a, b in zip(now, was or now))
        for dx, dy, yes in ((-1, 0, w), (1, 0, e), (0, -1, s), (0, 1, n), (-1, -1, w or s), (1, -1, e or s),
                            (-1, 1, w or n), (1, 1, e or n)):
            if yes:
                out.add((tid[0] + dx, tid[1] + dy))
    return out - set(ids)


def _write_attrs(me, arr: dict) -> None:
    _attr(me, "custom_normal", "FLOAT_VECTOR").data.foreach_set("vector", arr["normal"].reshape(-1))
    _attr(me, GW.POOL, "FLOAT").data.foreach_set("value", arr["pool"])
    _attr(me, "fr_tb", "FLOAT").data.foreach_set("value", np.ascontiguousarray(arr["base"], np.float32))
    for key, name in (("w0", "fr_tw0"), ("w1", "fr_tw1"), ("p0", "fr_tp0"), ("p1", "fr_tp1"), *_DRAWN):
        _attr(me, name, "FLOAT_COLOR").data.foreach_set("color", np.ascontiguousarray(arr[key], np.float32).reshape(-1))
    for key, a in arr.items():
        if key.startswith("c_"):
            _attr(me, "fr_tc_" + key[2:], "FLOAT").data.foreach_set("value", np.ascontiguousarray(a, np.float32))


def _write_vary(me, v) -> None:
    _attr(me, VARY, "FLOAT_COLOR").data.foreach_set("color", np.ascontiguousarray(v, np.float32).reshape(-1))


def _fill(me, arr: dict) -> None:
    """An empty mesh made into a tile: points, quads, normals, attributes."""
    f = _faces()
    me.vertices.add(len(arr["co"]))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(arr["co"], np.float32).reshape(-1))
    me.loops.add(len(f))
    me.attributes[".corner_vert"].data.foreach_set("value", f)
    me.polygons.add(len(f) // 4)
    me.polygons.foreach_set("loop_start", _FACES["s"])
    me.update(calc_edges=True)
    _write_vary(me, arr["vary"])
    _write_attrs(me, arr)
    _face_slots(me, arr)


def _write(me, arr: dict) -> None:
    """A tile's mesh rewritten in place (same point count: positions and attributes only)."""
    me.attributes["position"].data.foreach_set("vector", arr["co"].reshape(-1))
    _write_attrs(me, arr)
    _face_slots(me, arr)
    me.update()


def _full(ob) -> bool:
    me = ob.data if ob is not None and ob.type == "MESH" else None
    return me is not None and len(me.vertices) == TILE_POINTS and me.attributes.get("fr_tb") is not None


class _Blank:
    """Task 0701: an empty mesh with the terrain's material slots, copied for each new tile – a slot added to a mesh
    makes Blender look at every object of the file (~7 ms each at 100k objects: 8 slots x 49 tiles took 2.6 s)."""

    def __init__(self, mats):
        self.mats = mats if isinstance(mats, list) else [mats]
        self.me = None

    def mesh(self, name):
        if self.me is None:
            self.me = bpy.data.meshes.new(name + " blank")
            _give_mats(self.me, self.mats)
        me = self.me.copy()
        me.name = name
        return me

    def done(self):
        if self.me is not None:
            bpy.data.meshes.remove(self.me)
            self.me = None


class SlotCopies:
    """Empty mesh templates for one Make. Keep only common slot layouts, never a user's mesh."""

    def __init__(self):
        self.templates = {}

    def mesh(self, name, mats):
        key = tuple(mats)
        if key not in self.templates:
            if len(self.templates) >= 128:
                return bpy.data.meshes.new(name)  # ordinary writer will add the slots
            self.templates[key] = _Blank(list(key))
        return self.templates[key].mesh(name)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for blank in self.templates.values():
            blank.done()


def tile_batch(t):
    """Prepare a bounded window of tiles. Only the main thread touches Blender, in tile order."""
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor
    import os

    tiles = t.tile_ids()
    workers = min(12, max(1, (getattr(os, "process_cpu_count", os.cpu_count)() or 2) - 1))
    if workers == 1 or len(tiles) < 64:
        for tid in tiles:
            yield tid, _arrays(t, *tid)
        return
    # Initialise the shared read-only wear index before independent NumPy jobs.
    if getattr(t, "detail_wear", True):
        GW._index(t)
    pending = deque()
    pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="FR ground")
    try:
        for tid in tiles:
            pending.append((tid, pool.submit(_arrays, t, *tid)))
            if len(pending) >= 2 * workers:
                key, future = pending.popleft()
                yield key, future.result()
        for key, future in pending:
            yield key, future.result()
    finally:
        pool.shutdown(cancel_futures=True)


def _new_tile(coll, t: T.Terrain, tx: int, ty: int, mats, blank: _Blank | None = None, view=None, *, arr=None):
    if arr is None:
        arr = _arrays(t, tx, ty)
    name = tile_name(tx, ty)
    own = blank is None
    blank = blank or _Blank(mats)
    me = blank.mesh(name)
    if own:
        blank.done()
    _fill(me, arr)
    ob = bpy.data.objects.new(name, me)
    ob.location = (arr["corner"][0], arr["corner"][1], 0.0)
    ob[TAG] = (tx, ty)
    ob.hide_select = True
    if view is not None:
        ground_view.give(ob, view)
    coll.objects.link(ob)
    return ob


def _read_tile(ob, channels) -> tuple:
    me = ob.data
    base = np.empty(TILE_POINTS, np.float32)
    me.attributes["fr_tb"].data.foreach_get("value", base)
    p = []
    for name in ("fr_tp0", "fr_tp1"):
        a = np.empty(TILE_POINTS * 4, np.float32)
        me.attributes[name].data.foreach_get("color", a)
        p.append(a)
    ch = {}
    for k in channels:
        at = me.attributes.get("fr_tc_" + k)
        a = np.zeros(TILE_POINTS, np.float32)
        if at is not None:
            at.data.foreach_get("value", a)
        ch[k] = a
    return base, p[0], p[1], ch


def _material(coll, t: T.Terrain, new: bool = True):
    """The terrain's materials (the ones on its tiles; new ones when none), brought up to the slots' looks: a list of
    ``MATS`` – the first is THE terrain material, the others are in ``_show_mats``."""
    from . import ground_looks
    have = None
    for ob in coll.objects:
        if ob.get(TAG) is not None and ob.data is not None and len(ob.data.materials) and ob.data.materials[0]:
            have = list(ob.data.materials)
            break
    mat = ground_looks.material(t, have[0] if have else None)
    return _show_mats(t, mat, have or [], new)


SHOW = "fr_terrain_show"         # task 0701: on the terrain material's copies: the slot whose colour it shows


def _pieces(coll, t: T.Terrain) -> None:
    """Task 0800: the terrain has its (empty) object for the small things near the camera. Only with a change the user
    makes – never in a read (CLAUDE.md 8, task 0682)."""
    from . import ground_pieces
    scene = next((sc for sc in bpy.data.scenes if collection(sc) == coll), None)
    if scene is not None:
        ground_pieces.give(scene, t, coll)


def _show_mats(t: T.Terrain, mat, have: list, new: bool = True) -> list:
    """Task 0701 (0665 row 19: painted ground showed only in the Map view): the solid view draws each face in its
    material's own colour, so each slot has a material whose solid-view colour is its swatch – slot 0 the terrain's
    material, slots 1 … 7 copies of it that render exactly the same (the same nodes, made again with it) – and each
    face is given the slot that has most of it (``_face_slots``). Task 0800: then one per slot with its ground alone,
    for the faces no other ground comes near: they cost one look instead of eight. ``new`` False (a read after a load
    or an undo): no new material is made – that comes only with a change the user makes (CLAUDE.md 8, task 0682: a
    datablock made after the last undo step)."""
    from . import ground_looks
    out = [mat]
    try:
        for k in range(1, MATS):
            c = have[k] if k < len(have) and have[k] is not None and have[k].get(SHOW) == k else None
            alone = k - T.SLOTS if k >= T.SLOTS else None
            if c is None and not new:
                break
            if c is None:
                c = mat.copy() if alone is None else bpy.data.materials.new(MAT)
                c.name = f"{MAT} · {k + 1}" if alone is None else f"{MAT} · {alone + 1} alone"
                c[SHOW] = k
            ground_looks.material(t, c, alone=alone, like=mat)     # (made again in place only when the looks changed)
            out.append(c)
        for k, m in enumerate(out):
            want = (*_colour(t.slots[k % T.SLOTS]), 1.0)
            if any(abs(a - b) > 1e-6 for a, b in zip(m.diffuse_color, want)):
                m.diffuse_color = want
    except (AttributeError, RuntimeError):           # "Writing to ID classes in this context is not allowed" (read
        return list(have) if len(have) in (T.SLOTS, MATS) else [mat]     # while the page draws): the next change
    return out                                                           # makes them


def _give_mats(me, mats: list) -> None:
    """The tile's material slots are the terrain's ``mats`` (only what differs is set: a slot write is not free)."""
    try:
        _give_mats_now(me, mats)
    except (AttributeError, RuntimeError):           # (a read while the page draws: the next change gives them)
        pass


def _give_mats_now(me, mats: list) -> None:
    while len(me.materials) > len(mats):
        me.materials.pop()
    for k, m in enumerate(mats):
        if k < len(me.materials):
            if me.materials[k] != m:
                me.materials[k] = m
        else:
            me.materials.append(m)


def _face_slots(me, arr: dict) -> None:
    if (idx := _slot_indices(me, arr)) is not None:
        me.polygons.foreach_set("material_index", idx)


def _slot_indices(me, arr: dict):
    """Each quad's material = the slot with the largest share at its four corners (as drawn: ``w0`` / ``w1``) – its
    ground alone where all four hold no other (``one``), else the one that mixes."""
    if len(me.materials) < 2:
        return
    f = _faces()
    S = np.concatenate([np.asarray(arr["w0"], np.float32), np.asarray(arr["w1"], np.float32)], 1)
    idx = S[f].reshape(-1, 4, S.shape[1]).sum(1).argmax(1).astype(np.int32)
    if len(me.materials) >= MATS:
        # its ground alone where all four corners hold that one and no other (not by the paint: next to a border it can be
        # the other ground that is left there)
        who = np.concatenate([arr["z0"], arr["z1"]], 1).argmax(1).astype(np.int32)[f].reshape(-1, 4)
        one = arr["one"][f].reshape(-1, 4).all(1) & (who == who[:, :1]).all(1)
        idx[one] = who[one, 0] + T.SLOTS
    np.minimum(idx, len(me.materials) - 1, out=idx)
    return idx


def _put_meta(coll, t: T.Terrain) -> None:
    meta, _arrays = t.to_data()
    text = json.dumps(meta)
    if coll.get(META) == text:                    # unchanged: no write (a read may run while the page draws)
        return
    try:
        coll[META] = text
    except (AttributeError, RuntimeError):        # "Writing to ID classes in this context is not allowed" (a draw):
        pass                                      # the next save or stroke writes it


def _sync_tiles(coll, t: T.Terrain, new: bool = True) -> int:
    """Every tile of ``t`` an object with its geometry (missing ones made, empty ones filled), objects of tiles ``t``
    does not have removed. Returns how many objects were made."""
    mats = _material(coll, t, new)
    have = _tile_map(coll)
    view = ground_view.group_of(have.values())
    made = 0
    blank = _Blank(mats)
    for tx, ty in t.tile_ids():
        ob = have.pop((tx, ty), None)
        if ob is None:
            _new_tile(coll, t, tx, ty, mats, blank, view)
            made += 1
            _FILLED.append((tx, ty))
        else:
            fewer = len(ob.data.materials) < len(mats)
            _give_mats(ob.data, mats)
            if not _full(ob):
                ob.data.clear_geometry()
                _fill(ob.data, _arrays(t, tx, ty))
                _FILLED.append((tx, ty))
            elif fewer or ob.data.attributes.get(VARY) is None:     # (a terrain made before 0701 / 0800: its
                _write_old(ob.data, t, tx, ty)                           # faces get their slots, its points their levels)
    blank.done()
    if have:
        _remove_objects(list(have.values()))
    if new:
        _pieces(coll, t)
    return made


def _write_old(me, t: T.Terrain, tx: int, ty: int) -> None:
    try:
        _write_vary(me, G.vary(*_points_xy(t, tx, ty)))
        if not _write_levels(me, t, tx, ty):
            _face_slots(me, _arrays(t, tx, ty))
    except (AttributeError, RuntimeError):           # (a read while the page draws: the next change writes them)
        pass


def _remove_objects(obs) -> None:
    meshes = [ob.data for ob in obs if ob.type == "MESH" and ob.data is not None]
    bpy.data.batch_remove(obs)
    orphans = [m for m in meshes if m.users == 0]
    if orphans:
        bpy.data.batch_remove(orphans)


# ---------------------------------------------------------------------------------------------------- the live core

def _store_mark(store) -> tuple:
    """A cheap fingerprint of a store text (its length and both ends): a refusal stays until the store changes."""
    return (len(store), store[:96], store[-96:]) if isinstance(store, str) else None


class _Refused(Exception):
    pass


def _read(scene, coll) -> T.Terrain | None:
    """The terrain from the project. The settings come from the collection (``META``; else the store's); the work
    from the store where tiles are empty (a saved file) and from every tile that has its points (they are newer:
    after an undo, in an autosave) – a missing or empty tile never throws away the others. Tiles are made again where
    missing or empty. A store that cannot be read while some tile needs it is refused (None; ``problem`` says why,
    the store is kept as it was)."""
    from . import make_place
    text = coll.get(META)
    store = coll.get(STORE)
    try:
        meta = json.loads(text) if isinstance(text, str) else None
    except ValueError:
        meta = None
    have = _tile_map(coll)
    try:
        if meta is not None:
            ids = _ids_of(meta)
            full = [tid for tid in ids if _full(have.get(tid))]
        else:
            ids, full = None, []
        arrays = None
        if isinstance(store, str) and (ids is None or len(full) < len(ids)):
            ts = T.from_store(store)
            smeta, sarr = ts.to_data()
            if meta is None:
                meta, ids = smeta, _ids_of(smeta)
                full = [tid for tid in ids if _full(have.get(tid))]
            if tuple(smeta["tiles"]) == tuple(meta["tiles"]) and float(smeta["step"]) == float(meta["step"]):
                arrays = sarr
        if meta is None:
            return None
        if arrays is not None:
            arrays = {k: a for k, a in arrays.items() if not k.startswith("c_") or k[2:] in meta.get("channels", ())}
        t = T.Terrain.from_data(meta, arrays)
        if make_place.PART in coll:
            # Empty tiles and ribbons are rebuilt on open and after Undo.
            # Use the last Make, never pending ticks. Older places have none.
            active = make_place.made(scene).get("ground_details") or ()
            t.detail_wear = "wear" in active
            t.detail_far = "far" in active
            t.detail_seams = "seams" in active
        chans = meta.get("channels", ())
        for tid in full:
            t.take_tile(tid[0], tid[1], *_read_tile(have[tid], chans))
        t.refresh_all()
    except (T.TerrainError, KeyError, TypeError, ValueError) as e:
        msg = f"The terrain in this project could not be read: {e}"
        print(f"Fresing Render: the terrain could not be read ({e})")
        _REFUSED[_key(scene, coll)] = (_store_mark(store), msg)
        return None
    t.take_dirty()
    # Undo already restored complete real-place tiles, including hand-painted
    # faces. Giving them all the first tile's slots would erase that work.
    if make_place.PART not in coll or set(full) != set(t.tile_ids()) or len(have) != len(full):
        _sync_tiles(coll, t, new=False)
    _put_meta(coll, t)
    return t


def _ids_of(meta: dict) -> list:
    tx0, ty0, tx1, ty1 = (int(v) for v in meta["tiles"])
    return [(tx, ty) for ty in range(ty0, ty1) for tx in range(tx0, tx1)]


def current(scene) -> T.Terrain | None:
    """The scene's live terrain (None: there is none, or it cannot be read – ``problem``). One per terrain collection,
    whichever scene asks; after an undo / redo it is read back from the tiles, after a load from the store."""
    coll = collection(scene)
    if coll is None:
        return None
    key = _key(scene, coll)
    t = _CACHE.get(key)
    if t is None:
        ref = _REFUSED.get(key)
        if ref is not None:
            if ref[0] == _store_mark(coll.get(STORE)):
                return None                          # refused already, and the store has not changed since
            del _REFUSED[key]
        t0 = time.perf_counter()
        t = _read(scene, coll)
        TIMES["read"] = time.perf_counter() - t0
        if t is not None:
            _CACHE[key] = t
            _all(scene, t)                       # task 0628b: tiles read back (open, undo) – the hooks follow
    return t


def problem(scene) -> str:
    """Why the scene's terrain cannot be used, in words ('' when it is fine or there is none) – the page shows it."""
    coll = collection(scene)
    if coll is None or current(scene) is not None:
        return ""
    ref = _REFUSED.get(_key(scene, coll))
    return ref[1] if ref is not None else ""


BEFORE_REMOVE: list = []         # task 0873a: hooks fn(scene, put_back) before the terrain's things go


def _after(scene, ids) -> None:
    for fn in list(AFTER_UPDATE):
        try:
            fn(scene, ids)
        except Exception as e:  # noqa: BLE001 – a hook's fault never stops a stroke
            print(f"Fresing Render: a terrain hook failed ({e})")


def _all(scene, t) -> None:
    """Every tile of ``t`` told to the hooks (a read, a refill): the tiles filled meanwhile are among them."""
    _FILLED.clear()
    _after(scene, t.tile_ids())


def _flush(scene) -> None:
    """Task 0629b: the tiles ``_sync_tiles`` made or filled told to the hooks (their attributes are new: a road's
    holes are written again)."""
    if _FILLED:
        ids = list(dict.fromkeys(_FILLED))
        _FILLED.clear()
        _after(scene, ids)


def _new_grounds(coll, t: T.Terrain, ids) -> None:
    """Task 0800: a ground painted for the first time joins the ones the material mixes."""
    from . import ground_looks
    before = len(ground_looks.used(t))
    for tid in ids:
        if len(ground_looks.used(t, t.tile_window(*tid))) == T.SLOTS:
            break
    if len(ground_looks.used(t)) > before:
        _material(coll, t)


def update(scene) -> int:
    """Write the terrain's dirty tiles in place, call the ``AFTER_UPDATE`` hooks with them; returns how many."""
    t = current(scene)
    if t is None:
        return 0
    ids = t.take_dirty()
    if not ids:
        return 0
    coll = collection(scene)
    have = _tile_map(coll)
    done = []
    _new_grounds(coll, t, ids)
    entries = GW.changed_entries(t)
    for tid in ids:
        ob = have.get(tid)
        if ob is None:
            continue
        if _full(ob):
            _write(ob.data, _arrays(t, *tid))
        else:
            ob.data.clear_geometry()
            _fill(ob.data, _arrays(t, *tid))
        done.append(tid)
    for tid in _neighbours(t, done) | (entries - set(done)):
        ob = have.get(tid)
        if _full(ob):
            _write_levels(ob.data, t, *tid)
    _after(scene, done)
    return len(done)


# ---------------------------------------------------------------------------------------------------- the models

def _roots(scene) -> list:
    """The models the pad is for: the machines (task 0746: never the workshop's doors and cranes)."""
    from . import surroundings_first
    return list(surroundings_first.machines(scene))


def _corners(mn, mx) -> np.ndarray:
    return np.array([[mn[0] if i & 1 == 0 else mx[0], mn[1] if i & 2 == 0 else mx[1], mn[2] if i & 4 == 0 else mx[2]]
                     for i in range(8)], float)


def _move_box(M, mn, mx) -> tuple:
    M = np.array(M, float)
    c = _corners(mn, mx) @ M[:3, :3].T + M[:3, 3]
    return c.min(0), c.max(0)


def _local(root, mn, mx) -> list:
    inv = np.linalg.inv(np.array(root.matrix_world, float))
    lo, hi = _move_box(inv, mn, mx)
    return [[float(v) for v in lo], [float(v) for v in hi]]


def _measure(scene) -> dict:
    """{model root's name: [local min, local max]}: each model's box in its root's own frame, from its shown parts.
    Task 0701 (0669 G7: 6.2 s of 9.7 at 100k parts): from the boxes the app keeps for the floor (``logic.cached_bounds``
    and the per-model boxes it keeps with them) – one pass over the parts only when nothing is kept for a project of
    several models (just opened)."""
    from . import build, logic
    roots = _roots(scene)
    if not roots:
        return {}
    alone = len(roots) == len(build.model_roots(scene))     # task 0746: the kept boxes hold the doors and cranes too
    TIMES["measure_walk"] = False
    try:
        mn, mx = logic.cached_bounds(scene)
    except Exception:  # noqa: BLE001 – fall back to the walk below
        mn = mx = None
    if mn is not None and scene.fresing.bounds_valid:
        kept = getattr(logic, "_BOXES", {}).get(scene.name) or {}
        entries = kept.get("roots") or {}
        if kept and kept.get("wrote") == (tuple(scene.fresing.bounds_min), tuple(scene.fresing.bounds_max)) \
                and all(r.name in entries for r in roots) and not kept.get("rest_roots"):
            out = {}
            for r in roots:
                if logic._moved(r, entries[r.name]):
                    return _measure_walk(scene, roots)            # (moved since the floor was measured)
                got = logic._union([entries[r.name]])
                if got is not None:
                    out[r.name] = _local(r, *got)
            if out:
                return out
        if len(roots) == 1 and alone:
            return {roots[0].name: _local(roots[0], mn, mx)}
    return _measure_walk(scene, roots)


def _measure_walk(scene, roots) -> dict:
    """The old way: one pass over every part (several models, nothing kept)."""
    from . import build
    TIMES["measure_walk"] = True
    try:
        bpy.context.view_layer.update()
    except Exception:  # noqa: BLE001
        pass
    names = {r.name for r in roots}
    memo: dict = {}
    groups: dict = {n: [] for n in names}
    hidden: dict = {n: [] for n in names}
    for ob in build.iter_parts(scene):
        if ob.get(build.PROP_EXCLUDED):
            continue
        r = build.model_root_of(ob, memo)
        if r is None or r.name not in names:
            continue
        (groups if ob.visible_get() else hidden)[r.name].append(ob)
    out = {}
    for r in roots:
        parts = groups[r.name] or hidden[r.name]
        if not parts:
            continue
        mn, mx = build.world_bounds(parts)
        out[r.name] = _local(r, mn, mx)
    return out


def _pad_z(scene, now: float | None, keep=None) -> float:
    """Task 0834c: the pad's height = the floor of the building the machine stands in, else the machine's own lowest
    point (``now``, the pad's height, when a machine stands on it already). ``keep``: only these machines count."""
    from . import machine_floor as MF
    from . import maker_site as MS
    try:
        mine = [r for r in MF.roots(scene) if keep is None or r in keep]
        held = {r.name: b for b in MS.buildings(scene) for r in MS.machines_in(scene, b) if r in mine}
        mine = [r for r in mine if r.name not in held]
        if not mine and held:
            return float(next(iter(held.values())).level)
        z = MF.level_for(MF.heights(scene, mine).values(), now)
    except Exception as e:  # noqa: BLE001 – a machine that cannot be measured: the pad stays at its height
        print(f"Fresing Render: the machine's height was not found ({e})")
        z = now
    return float(z) if z is not None else 0.0


def _elsewhere(scene, now: float | None) -> list:
    """Machines a drag stood on other ground (up a hill, on a lorry) or that stand on a building's floor at another
    height, while another one stands on the pad: the pad is not for them."""
    from . import ground_drag
    from . import machine_floor as MF
    from . import maker_site as MS
    mine = MF.roots(scene)
    if len(mine) < 2:
        return []
    zs = MF.heights(scene, mine)
    held = {r.name for b in MS.buildings(scene) for r in MS.machines_in(scene, b)}
    there = held | {r.name for r in mine if ground_drag.stands_there(r)}
    to = MF.level_for([z for n, z in zs.items() if n not in there] or [z for n, z in zs.items() if n not in held]
                      or zs.values(), now)
    out = [r for r in mine if r.name in there and abs(zs.get(r.name, to) - to) > MF.TOL]
    return out if len(out) < len(mine) else []


def _boxes_now(scene, local: dict) -> list | None:
    """The models' world boxes now, from their stored local boxes and their roots' places (None: a model has no
    stored box – a new model). One stored without a box (task 0834c) stands on other ground: not the pad's."""
    roots = _roots(scene)
    if not roots:
        return []
    out = []
    for r in roots:
        lb = local.get(r.name)
        if lb is None and r.name in local:
            continue
        if lb is None:
            return None
        out.append(_move_box(r.matrix_world, lb[0], lb[1]))
    return out


def _stored_boxes(coll) -> dict:
    try:
        return json.loads(coll.get(BOXES, "{}"))
    except (TypeError, ValueError):
        return {}


def _pad_rect(scene, local: dict):
    boxes = _boxes_now(scene, local)
    return T.pad_rect(boxes) if boxes else None


# ---------------------------------------------------------------------------------------------------- make / remove

def make(scene, width: float = 0.0, depth: float = 0.0, step: float = T.STEP, centre=None,
         made: T.Terrain | None = None) -> T.Terrain:
    """A new terrain (any old one is removed): ``width`` x ``depth`` metres in whole tiles round ``centre`` (None: the
    models' middle, else 0, 0), with the machine's pad under the models. Its tiles are made in a new collection that
    is linked into the scene once. ``made`` (task 0873a): a terrain worked out already (a beach) is taken as it is, without
    a pad."""
    t0 = time.perf_counter()
    took = _took(collection(scene))
    remove(scene, put_back=False)
    local = _measure(scene)
    rect = _pad_rect(scene, local) if local else None
    if made is None and centre is None:
        centre = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2) if rect else (0.0, 0.0)
    t = made if made is not None else T.Terrain.new(width, depth, float(step), centre=centre)
    if rect is not None and made is None:
        z = _pad_z(scene, None)                          # task 0834c: the ground starts at the height the machine stands on
        if abs(z) > 1e-6:
            t.base += np.float32(z)
            t.h[...] = t.base
        t.add_stamp(T.Pad(rect=rect, z=z, id=PAD))
    t1 = time.perf_counter()
    coll = bpy.data.collections.new(COLL)
    coll[COLL_TAG] = scene.name
    coll[BOXES] = json.dumps(local)
    if took:
        coll[TOOK] = json.dumps(took)
    _put_meta(coll, t)
    from . import ground_looks
    mats = _show_mats(t, ground_looks.material(t), [])
    view = ground_view.group(t)
    blank = _Blank(mats)
    for tx, ty in t.tile_ids():
        _new_tile(coll, t, tx, ty, mats, blank, view)
    blank.done()
    t.take_dirty()
    scene.collection.children.link(coll)
    _pieces(coll, t)
    _CACHE[_key(scene, coll)] = t
    _REFUSED.pop(_key(scene, coll), None)
    TIMES["make_core"] = t1 - t0
    TIMES["make"] = time.perf_counter() - t0
    _after(scene, t.tile_ids())
    _buildings(scene)
    _see_all(scene)
    return t


def _see_all(scene) -> None:
    """Task 0630b: every camera sees across the whole terrain (one fitted to a small machine stopped at 100 m)."""
    from . import surroundings
    surroundings.fix_clip(scene)


SAID: dict = {}                  # task 0701: "remove" -> what the last Remove put back, in words


def remove(scene, put_back: bool = True) -> bool:
    """Take the scene's terrain away (tiles, meshes, collection; the material too when nothing else uses it).
    ``put_back`` (task 0701): what Make took from the background comes back (``give_back_the_floor``; ``SAID``) – not
    when Make replaces the terrain (it carries the record over)."""
    coll = collection(scene)
    SAID["remove"] = ""
    if coll is None:
        return False
    for fn in list(BEFORE_REMOVE):
        try:
            fn(scene, put_back)
        except Exception as e:  # noqa: BLE001 – a hook's fault never keeps the terrain
            print(f"Fresing Render: a terrain hook failed ({e})")
    if put_back:
        SAID["remove"] = give_back_the_floor(scene)
    from . import ground_looks, ground_pieces, vehicle_terrain
    obs = [ob for ob in coll.objects if ob.get(TAG) is not None or ob.get(vehicle_terrain.TAG) is not None]
    mats = {m for ob in obs if ob.data is not None for m in ob.data.materials if m is not None}
    ground_pieces.remove(scene)
    view = ground_view.group_of(obs)
    _CACHE.pop(_key(scene, coll), None)
    _REFUSED.pop(_key(scene, coll), None)
    if obs:
        _remove_objects(obs)
    bpy.data.collections.remove(coll)
    gone = [m for m in mats if m.users == 0]
    trees = {ground_looks.mixer(m) for m in gone} | {view}       # task 0800: the mixing group, the solid view's
    if gone:
        bpy.data.batch_remove(gone)
    for ng in trees - {None}:
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)
    _after(scene, [])
    return True


# ---------------------------------------------------------------------------------------------------- the pad

def pad_settings(scene) -> dict:
    """The pad's settings (margin, slope, z, slot, paint_margin, rect); {} when there is no terrain or no pad."""
    t = current(scene)
    st = t.stamp(PAD) if t is not None else None
    if st is None:
        return {}
    return {"margin": st.margin, "slope": st.slope, "z": st.z, "slot": st.slot, "paint_margin": st.paint_margin,
            "rect": tuple(st.rect)}


def set_pad(scene, **settings) -> bool:
    """Change the pad's settings (``core/terrain.Pad``: margin, slope, z, slot, paint_margin, rect) – all or none
    (a refused value raises ``T.TerrainError`` in words) – and write its tiles. False: no terrain or no pad."""
    t = current(scene)
    if t is None or t.stamp(PAD) is None:
        return False
    t.move_stamp(PAD, **settings)
    _put_meta(collection(scene), t)
    update(scene)
    return True


def fit_pad(scene) -> bool:
    """Measure the models again and put the pad under them (made when there was none). False: no terrain or no
    models."""
    t = current(scene)
    if t is None:
        return False
    coll = collection(scene)
    roots = _roots(scene)
    local = _measure_walk(scene, roots) if roots else {}      # (the button: measured afresh, whatever was kept)
    st = t.stamp(PAD)
    away = _elsewhere(scene, st.z if st is not None else None) if roots else []
    for r in away:
        if r.name in local:
            local[r.name] = None
    rect = _pad_rect(scene, local) if local else None
    if rect is None:
        return False
    coll[BOXES] = json.dumps(local)
    z = _pad_z(scene, st.z if st is not None else None, [r for r in roots if r not in away])
    if st is None:
        t.add_stamp(T.Pad(rect=rect, z=z, id=PAD))
    else:
        t.move_stamp(PAD, rect=rect, z=z)
    _put_meta(coll, t)
    update(scene)
    _buildings(scene)                                     # (the machine may stand in another building now)
    return True


def on_pad(scene, held=()) -> list:
    """The world rects (x0, y0, x1, y1) of the machines that stand on the pad in the open (``held``: the names of those
    in a building): there the pad counts, whatever ground a building beside them wants (task 0834c). Nothing is measured."""
    t = current(scene)
    st = t.stamp(PAD) if t is not None else None
    if st is None:
        return []
    local = _stored_boxes(collection(scene))
    out = []
    for r in _roots(scene):
        lb = local.get(r.name)
        if lb is None or r.name in held:
            continue
        lo, hi = _move_box(r.matrix_world, lb[0], lb[1])
        if all(st.rect[i] - 0.01 <= lo[i] and hi[i] <= st.rect[i + 2] + 0.01 for i in (0, 1)):
            out.append((float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])))
    return out


def pad_follows(scene) -> bool:
    """Task 0630b: the machine moved with its building – the pad (when there is one) goes where the models' boxes, as
    measured before, now lie (nothing is measured again), at its building's floor (task 0834c). False: nothing to do."""
    t = current(scene)
    if t is None or t.stamp(PAD) is None or not pad_off(scene):
        return False
    rect = _pad_rect(scene, _stored_boxes(collection(scene)))
    return set_pad(scene, rect=rect, z=_pad_z(scene, t.stamp(PAD).z)) if rect is not None else False


def _buildings(scene) -> None:
    """Task 0630b: the workshop's buildings and yards put on this terrain (``maker_site.sync``)."""
    try:
        from . import maker_site
        maker_site.sync(scene)
    except Exception as e:  # noqa: BLE001 – the terrain stands, whatever the workshop holds
        print(f"Fresing Render: the buildings did not come onto the terrain ({e})")


def pad_off(scene) -> bool:
    """The machine has moved off its pad: a model's box (as measured, moved with its root) no longer gives the pad's
    rect, or a model came that was not measured. Cheap (the roots' places only): the page may ask at every redraw."""
    t = current(scene)
    st = t.stamp(PAD) if t is not None else None
    if st is None:
        return False
    rect = _pad_rect(scene, _stored_boxes(collection(scene)))
    if rect is None:
        return bool(_roots(scene))
    return any(abs(a - b) > PAD_TOL for a, b in zip(rect, st.rect)) or pad_step(scene) != 0.0


def pad_step(scene) -> float:
    """Task 0834c: how far the machine stands over (+) or under its pad, m; 0 = on it, or in a building (whose floor
    counts). From what is kept – the page may ask at every redraw."""
    t = current(scene)
    st = t.stamp(PAD) if t is not None else None
    if st is None:
        return 0.0
    from . import machine_floor as MF
    from . import maker_site as MS
    try:
        local = _stored_boxes(collection(scene))
        mine = [r for r in MF.roots(scene) if local.get(r.name) is not None]
        held = {r.name for b in MS.buildings(scene) for r in MS.machines_in(scene, b)}
        mine = [r for r in mine if r.name not in held]
        if not mine:
            return 0.0
        zs = MF.heights(scene, mine, fresh=False)
    except Exception:  # noqa: BLE001 – a question of the page never breaks it
        return 0.0
    off = min((z - st.z for z in zs.values()), key=abs, default=0.0)
    return off if abs(off) > 5 * MF.TOL else 0.0


# ---------------------------------------------------------------------------------------------------- the slots

def slot_kind(scene, i: int) -> str:
    """The ground kind of slot ``i`` (the default slots' when there is no terrain)."""
    t = current(scene)
    slots = t.slots if t is not None else T.default_slots()
    return slots[int(i)].kind if 0 <= int(i) < T.SLOTS else ""


def set_kind(scene, i: int, kind: str) -> bool:
    """Slot ``i`` becomes ``kind`` (its look and name follow unless they were the user's own); the material is made
    again and the Map hooks told (the paint stays)."""
    t = current(scene)
    if t is None:
        return False
    if t.slots[int(i)].kind == kind:
        return True
    t.set_slot(int(i), kind=kind)
    _slots_changed(scene, t)
    return True


def set_look(scene, i: int, look: str) -> bool:
    """Slot ``i`` gets the look ``look`` (its kind stays); the material is made again."""
    t = current(scene)
    if t is None:
        return False
    t.set_slot(int(i), look=look)
    _slots_changed(scene, t)
    return True


def _slots_changed(scene, t: T.Terrain) -> None:
    coll = collection(scene)
    mats = _material(coll, t)
    obs = tiles(scene)
    view = ground_view.group(t, ground_view.group_of(obs))
    for ob in obs:                                       # (a terrain made before 0800 gets its solid view)
        ground_view.give(ob, view)
    for ob in coll.objects:
        if ob.get(TAG) is None or ob.data is None:
            continue
        fewer = len(ob.data.materials) < len(mats)       # (a terrain made before 0701 / 0800 gets its materials)
        if fewer:
            _give_mats(ob.data, mats)
        if _full(ob):                                    # task 0800: a kind's levels are its own (made ground …)
            tid = tuple(ob[TAG])
            if not _write_levels(ob.data, t, *tid) and fewer:
                _face_slots(ob.data, _arrays(t, *tid))
    _pieces(coll, t)
    _put_meta(coll, t)
    _after(scene, t.tile_ids())


def set_photo(scene, i: int, entry) -> bool:
    """Task 0632: slot ``i`` takes a material of the Assets window (an entry of 0273's ``material_picker``): the project
    keeps its copy (``remember``), the slot's look becomes the entry's key and its name the photo's (owner, Q4); its
    kind stays (Q1). A part look is refused in words (Q3, ``ValueError``)."""
    from . import material_picker as MP
    from ..core import ground_photo as GP
    t = current(scene)
    if t is None:
        return False
    no = GP.takes(entry.key, entry.is_blend)
    if no:
        raise ValueError(no)
    MP.remember(scene, entry)
    from . import ground_photo
    ground_photo.refresh(scene, entry.key)
    t.set_slot(int(i), look=entry.key, name=GP.swatch_name(entry.name) or None)
    _slots_changed(scene, t)
    return True


def app_look(scene, i: int) -> bool:
    """Task 0632: slot ``i`` gets its kind's own look and name back (App look); the project's copy of the photo stays
    (another slot, or Ctrl+Z, may want it)."""
    t = current(scene)
    if t is None:
        return False
    k = t.slots[int(i)].kind
    t.set_slot(int(i), look=f"ground:{k}", name=T.KINDS[k].words)
    _slots_changed(scene, t)
    return True


def look_info(scene, i: int) -> dict:
    """What the page's Look row says for slot ``i`` (task 0632): ``name`` (the look's), ``photo`` (a picker material),
    ``problem`` (its copy is gone, or what of it was left out), ``note`` (its size line), ``offer`` (a kind its name suggests, Q1)."""
    from ..core import ground_photo as GP
    t = current(scene)
    s = (t.slots if t is not None else T.default_slots())[int(i)]
    out = {"name": "the app's", "photo": False, "problem": "", "note": "", "offer": ""}
    if not GP.is_photo(s.look):
        return out
    from . import ground_photo
    pm = scene.fresing.project_materials.get(s.look)
    title = (pm.title if pm is not None and pm.title else s.name) or "a photo"
    out.update(name=title, photo=True, problem=ground_photo.problem(scene, s.look))
    mat = ground_photo.material_of(scene, s.look)
    if mat is not None:
        has = dict(mat.get("fr_texture", {}) or {}).get("size_m")
        out["note"] = GP.size_note(ground_photo.size_of(mat) if has else None)
    out["offer"] = GP.offer_kind(title, s.kind)
    return out


def photo_keys(scene) -> set:
    """The picker materials the terrain's slots use (their project copies must stay: ``material_picker``)."""
    from ..core import ground_photo as GP
    try:
        t = current(scene)
    except Exception:  # noqa: BLE001 – a broken terrain never stops the materials' list
        return set()
    return {s.look for s in (t.slots if t is not None else ()) if GP.is_photo(s.look)}


def slot_colour(scene, i: int) -> tuple:
    """Slot ``i``'s swatch colour (linear RGB) – its look's."""
    t = current(scene)
    return _colour((t.slots if t is not None else T.default_slots())[int(i)], scene)


def _colour(s, scene=None) -> tuple:
    from ..core import ground_photo as GP
    if GP.is_photo(s.look):
        from . import ground_photo
        sw = ground_photo.swatch(scene or bpy.context.scene, s.look)
        if sw is not None:
            return sw
    from .ground_looks import app_look
    return G.swatch(app_look(s.look, s.kind))


# ------------------------------------------------------------------------------------------ whole-terrain work

def _middle(t: T.Terrain) -> tuple:
    st = t.stamp(PAD)
    if st is not None:
        x0, y0, x1, y1 = st.rect
    else:
        x0, y0, x1, y1 = t.rect
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def hills(scene, amp: float = 6.0, scale: float = 70.0, seed: int = 3, keep_flat: float = 25.0) -> int:
    """Hills over the whole terrain, none within ``keep_flat`` of the machine's middle (core ``hills``); returns the
    tiles written."""
    t = current(scene)
    if t is None:
        return 0
    t.hills(amp=amp, scale=scale, seed=int(seed), keep_flat=keep_flat, centre=_middle(t))
    return update(scene)


def grow(scene, metres: float) -> int:
    """Grow every side by whole tiles covering ``metres``; returns how many tiles were added (new objects)."""
    t = current(scene)
    if t is None or not metres > 0:
        return 0
    n = int(math.ceil(float(metres) / (T.TILE * t.step) - 1e-9))
    tx0, ty0, tx1, ty1 = t.tiles
    t.grow((tx0 - n, ty0 - n, tx1 + n, ty1 + n))
    coll = collection(scene)
    made = _sync_tiles(coll, t)
    _put_meta(coll, t)
    _flush(scene)
    update(scene)
    _see_all(scene)
    return made


def make_room(scene, rect, step: float = 1.0) -> str:
    """Task 0629e: the ground made to cover ``rect`` (x0, y0, x1, y1), with a point every ``step`` m where it is finer now.
    What was painted, dug and put on it stays. Returns what was done in words ('' = it was there already)."""
    t = current(scene)
    if t is None:
        return ""
    x0, y0, x1, y1 = t.rect
    if rect[0] >= x0 and rect[1] >= y0 and rect[2] <= x1 and rect[3] <= y1:
        return ""
    coll = collection(scene)
    less = t.step < step
    if less:
        t = t.coarser(step)
    k = t.step * T.TILE
    t.grow((math.floor(rect[0] / k), math.floor(rect[1] / k), math.ceil(rect[2] / k), math.ceil(rect[3] / k)))
    if less:                                         # the same tile numbers lie elsewhere now: every tile written again
        for (tx, ty), ob in _tile_map(coll).items():
            if ob.data is not None:
                ob.data.clear_geometry()
            ob.location = (tx * k, ty * k, 0.0)
        _CACHE[_key(scene, coll)] = t
    _sync_tiles(coll, t)
    _put_meta(coll, t)
    _flush(scene)
    update(scene)
    _see_all(scene)
    return f"The ground is {summary(scene)} detail now, to make room"


def summary(scene) -> str:
    """"256 × 256 m · 0.5 m" (numbers in the user's units), or "" without a terrain."""
    t = current(scene)
    if t is None:
        return ""
    from ..core import units
    x0, y0, x1, y1 = t.rect

    def show(v, word=True):
        return units.show(v, "distance", trim=True, word=word)
    return f"{show(x1 - x0, False)} × {show(y1 - y0)} · {show(t.step)}"


# ------------------------------------------------------------------------------------------ tour / PC check

TOOK = "fr_terrain_took"          # task 0701: on the collection: what Make took from the background (JSON {name: was})


def _look_name(s) -> str:
    """The light look the settings show now (its button's label), or ''."""
    from ..core import studio
    for k, v in studio.LOOKS.items():
        if studio.look_matches(k, s):
            return v[0]
    return ""


def _set_world(scene, values: dict) -> None:
    """Background settings set with ONE rebuild of the world (each has an update of its own)."""
    from . import world
    s = scene.fresing
    live = s.live_update
    s.live_update = False
    try:
        for k, v in values.items():
            setattr(s, k, v)
    finally:
        s.live_update = live
    if live:
        try:
            world.apply(scene, s)
        except Exception as exc:  # noqa: BLE001 – never break Make / Remove over the preview
            print("Fresing Render: background update failed:", exc)


def _took(coll) -> dict:
    try:
        got = json.loads(coll.get(TOOK, "{}")) if coll is not None else {}
    except (TypeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def take_the_floor(scene) -> str:
    """The terrain is the floor now: the background's own floor (an invisible shadow floor or a solid one at the
    machine's floor level) would cut through every hill and hollow, so it is switched off, and a studio background
    (a plain colour, see-through) becomes the open sky. Other backgrounds (360° photo, sea, halls) are the user's
    choice and stay. What it changed is kept on the terrain (``TOOK``): Remove puts it back (task 0701). Returns what
    was changed, in words ('' when nothing) – a light look that changed by it is named."""
    s = scene.fresing
    coll = collection(scene)
    took = _took(coll)
    look_was = _look_name(s)
    said, values = [], {}
    if s.floor != "NONE":
        took.setdefault("floor", s.floor)
        values["floor"] = "NONE"
        said.append("the background's floor is off (the terrain is the floor now)")
    if s.background in ("COLOR", "TRANSPARENT"):
        took.setdefault("background", s.background)
        values["background"] = "SKY"
        said.append("the background is the open sky")
    if not values:
        return ""
    _set_world(scene, values)
    look_now = _look_name(s)
    if look_was and look_now != look_was:
        said.append(f"so the light look is {look_now or 'the sky'} now, not {look_was} – Remove the terrain to "
                    f"have {look_was} back")
    if coll is not None:
        coll[TOOK] = json.dumps(took)
    return "; ".join(said)


def give_back_the_floor(scene) -> str:
    """Task 0701: what Make took from the background put back – the floor, and a studio background instead of the
    sky – where it still is as Make left it (a background picked since is the user's and stays). In words, or ''."""
    s = scene.fresing
    took = _took(collection(scene))
    values, said = {}, []
    if "floor" in took and s.floor == "NONE":
        values["floor"] = took["floor"]
        said.append("the background's floor is back")
    if "background" in took and (s.background == "SKY" or s.background == "SEA" and took.get("sea")):
        values["background"] = took["background"]
        said.append("the background is as it was" if took.get("place") else "the studio background is back")
    if not values:
        return ""
    look_was = _look_name(s)
    _set_world(scene, values)
    look_now = _look_name(s)
    if look_now and look_now != look_was:
        said.append(f"the light look is {look_now} again")
    return "; ".join(said)


def set_up_test(scene) -> T.Terrain:
    """The tour's / PC check's terrain: 120 m at 0.5 m round the model, hills kept flat round the machine, the pad,
    painted gravel, grass and sand patches and one raise stroke."""
    t = make(scene, 120.0, 120.0, 0.5)
    take_the_floor(scene)
    cx, cy = _middle(t)
    st = t.stamp(PAD)
    reach = 0.0
    if st is not None:
        x0, y0, x1, y1 = st.rect
        reach = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) / 2 + st.margin + st.slope
    t.hills(amp=3.0, scale=35.0, seed=5, keep_flat=reach + 6.0, centre=(cx, cy))
    t.paint_dab(2, cx - 28.0, cy - 18.0, 10.0, amount=1.0)               # sand
    t.paint_dab(1, cx + 24.0, cy + 14.0, 9.0, amount=1.0)                # gravel
    t.paint_dab(0, cx + 26.0, cy + 15.0, 3.0, amount=1.0)                # grass inside the gravel
    s = T.Stroke(lambda x, y, p: t.dab("raise", x, y, 6.0, 0.25 * p), 6.0)
    for k in range(13):
        s.to(cx - 30.0 + 5.0 * k, cy + 36.0, 1.0)
    update(scene)
    return t


def check_test(scene) -> tuple:
    """Plain numbers of the test terrain (the same build gives the same numbers): points, three heights as drawn
    (mm), each slot's painted share summed (to 0.01)."""
    t = current(scene)
    if t is None:
        return ()
    cx, cy = _middle(t)
    hs = t.height(np.array([cx, cx - 40.0, cx]), np.array([cy, cy - 40.0, cy + 36.0]))
    sums = tuple(round(float(t.paint[k].sum(dtype=np.float64)), 2) for k in range(T.SLOTS))
    return (t.points,) + tuple(int(round(float(h) * 1000)) for h in hs) + sums


def check_text(scene) -> str:
    """``check_test`` in words, for the tour stop and the PC check; raises when there is no terrain."""
    got = check_test(scene)
    if not got:
        raise RuntimeError("there is no terrain round the model")
    t = current(scene)
    painted = ", ".join(f"{t.slots[k].kind} {v:g}" for k, v in enumerate(got[4:]) if v)
    return (f"{got[0]:,} points; heights {got[1]} / {got[2]} / {got[3]} mm; painted (points' shares): {painted}")


# ---------------------------------------------------------------------------------------------------- saving

def _blocked() -> bool:
    try:
        from . import compat
        return bool(compat.blocked())
    except Exception:  # noqa: BLE001
        return False


def _keep_full():
    from . import backups
    return backups.keeping_place()


def _terrains() -> list:
    """(scene, collection) of every scene's terrain, each collection once."""
    out, seen = [], set()
    for sc in bpy.data.scenes:
        coll = collection(sc)
        if coll is not None and coll.as_pointer() not in seen and coll.library is None:
            seen.add(coll.as_pointer())
            out.append((sc, coll))
    return out


@persistent
def save_pre(*_args) -> None:
    """The work into one text on the collection, every tile emptied (the file stays small)."""
    found = _terrains()
    if not found or _blocked():                   # no terrain: ask nothing (blocked() takes a newer stamp in memory
        return                                    # as look-only – the newer app's own save in compat's tests)
    t0 = time.perf_counter()
    for sc, coll in found:
        t = current(sc)
        if t is None:
            continue
        if STORE in coll:
            del coll[STORE]
        _put_meta(coll, t)
        if _keep_full():
            continue
        coll[STORE] = T.store_text(t)
        for ob in coll.objects:
            if ob.get(TAG) is not None and ob.data is not None:
                ob.data.clear_geometry()
        _EMPTIED.append((sc.name, coll.name))
    if _EMPTIED:
        try:
            if not bpy.app.timers.is_registered(refill_empty):
                bpy.app.timers.register(refill_empty, first_interval=REFILL_AFTER)
        except Exception:  # noqa: BLE001
            pass
    TIMES["save_pre"] = time.perf_counter() - t0


def _refill() -> int:
    done = 0
    while _EMPTIED:
        scene_name, coll_name = _EMPTIED.pop()
        sc = bpy.data.scenes.get(scene_name)
        coll = collection(sc)
        if coll is None:
            continue
        t = current(sc)
        if t is not None:
            _sync_tiles(coll, t, new=False)
            _all(sc, t)                          # task 0628b: the tiles made again after a save – the hooks follow
            done += 1
        if STORE in coll:
            del coll[STORE]
    return done


@persistent
def save_post(*_args) -> None:
    """The tiles made again from the core in memory; the store text dropped."""
    t0 = time.perf_counter()
    _refill()
    TIMES["save_post"] = time.perf_counter() - t0


def refill_empty():
    """The safety timer of a save that never sent ``save_post``: any terrain tile still empty is made again."""
    _refill()
    for sc, coll in _terrains():
        if any(not _full(ob) for ob in coll.objects if ob.get(TAG) is not None):
            t = current(sc)
            if t is not None:
                _sync_tiles(coll, t, new=False)
                _all(sc, t)                      # task 0628b
    return None


@persistent
def load_post(*_args) -> None:
    """Every scene's terrain read from its store (the tiles are empty in the file) and its tiles made."""
    from . import ground_looks
    t0 = time.perf_counter()
    forget()
    _REFUSED.clear()
    _EMPTIED.clear()
    ground_looks.fresh_paths()                   # task 0800: the app's ground pictures are not packed in a project
    for sc, coll in _terrains():
        t = current(sc)
        if t is not None and STORE in coll:
            del coll[STORE]
    TIMES["load_post"] = time.perf_counter() - t0


@persistent
def undo_post(*_args) -> None:
    """Undo replaced the meshes: the next ``current`` reads the work back from the tiles."""
    forget()


redo_post = undo_post

_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post), ("undo_post", undo_post),
             ("redo_post", redo_post))


def register():
    from . import ground_pieces
    ground_pieces.register()
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
    from . import ground_pieces
    ground_pieces.unregister()
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    try:
        if bpy.app.timers.is_registered(refill_empty):
            bpy.app.timers.unregister(refill_empty)
    except Exception:  # noqa: BLE001
        pass
    forget()
