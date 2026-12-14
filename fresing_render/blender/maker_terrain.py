"""The terrain in the scene (task 0627b P1; designed in prep 0627, ``tasks/0627_prep/DESIGN.md`` §3.3–3.4). The numbers
live in ``core/terrain.py`` (``tasks/0627/TERRAIN-API.md``); this file makes them into Blender objects and back.

**Tiles.** One object per tile ("FR terrain 3,-2", tag ``TAG`` = (tx, ty)), standing at its tile's corner (its mesh's
points are relative to it: 32-bit numbers stay good far from the origin). The mesh holds the heights as drawn, the
``custom_normal`` from the dense array (a border's normals are its neighbour's, bit for bit: no seams), the shares as
drawn ``fr_tw0`` / ``fr_tw1`` (FLOAT_COLOR, slots 0–3 / 4–7: the material reads them) and the user's work for undo:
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

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import ground_looks as G
from ..core import terrain as T

COLL = "FR terrain"
TAG = "fr_terrain_tile"          # on each tile: (tx, ty)
COLL_TAG = "fr_terrain"          # on the terrain's collection: the scene's name when it was made
META = "fr_terrain_meta"         # on the collection: the settings (``to_data``'s dict) as JSON – undo brings it back
STORE = "fr_terrain_store"       # on the collection, only in a saved file: ``T.store_text``
BOXES = "fr_terrain_boxes"       # on the collection: {model root's name: [local min, local max]} of the last measure
MAT = "FR terrain"
PREFIX = "FR terrain "
PAD = "pad"
TILE_POINTS = (T.TILE + 1) ** 2
REFILL_AFTER = 1.0               # s: the safety timer of a save that never finished
PAD_TOL = 1e-3                   # m: a pad this close to the models' footprint has not moved

AFTER_UPDATE: list = []          # hooks fn(scene, tiles): the tiles written (the Map view's refresh)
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


def _write_attrs(me, arr: dict) -> None:
    _attr(me, "custom_normal", "FLOAT_VECTOR").data.foreach_set("vector", arr["normal"].reshape(-1))
    _attr(me, "fr_tb", "FLOAT").data.foreach_set("value", np.ascontiguousarray(arr["base"], np.float32))
    for key, name in (("w0", "fr_tw0"), ("w1", "fr_tw1"), ("p0", "fr_tp0"), ("p1", "fr_tp1")):
        _attr(me, name, "FLOAT_COLOR").data.foreach_set("color", np.ascontiguousarray(arr[key], np.float32).reshape(-1))
    for key, a in arr.items():
        if key.startswith("c_"):
            _attr(me, "fr_tc_" + key[2:], "FLOAT").data.foreach_set("value", np.ascontiguousarray(a, np.float32))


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
    _write_attrs(me, arr)


def _write(me, arr: dict) -> None:
    """A tile's mesh rewritten in place (same point count: positions and attributes only)."""
    me.attributes["position"].data.foreach_set("vector", arr["co"].reshape(-1))
    _write_attrs(me, arr)
    me.update()


def _full(ob) -> bool:
    me = ob.data if ob is not None and ob.type == "MESH" else None
    return me is not None and len(me.vertices) == TILE_POINTS and me.attributes.get("fr_tb") is not None


def _new_tile(coll, t: T.Terrain, tx: int, ty: int, mat):
    arr = t.tile_arrays(tx, ty)
    name = tile_name(tx, ty)
    me = bpy.data.meshes.new(name)
    _fill(me, arr)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = (arr["corner"][0], arr["corner"][1], 0.0)
    ob[TAG] = (tx, ty)
    ob.hide_select = True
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


def _material(coll, t: T.Terrain):
    """The terrain's material (the one on its tiles; a new one when none), brought up to the slots' looks."""
    from . import ground_looks
    mat = None
    for ob in coll.objects:
        if ob.get(TAG) is not None and ob.data is not None and len(ob.data.materials) and ob.data.materials[0]:
            mat = ob.data.materials[0]
            break
    return ground_looks.material(t, mat)


def _put_meta(coll, t: T.Terrain) -> None:
    meta, _arrays = t.to_data()
    text = json.dumps(meta)
    if coll.get(META) == text:                    # unchanged: no write (a read may run while the page draws)
        return
    try:
        coll[META] = text
    except (AttributeError, RuntimeError):        # "Writing to ID classes in this context is not allowed" (a draw):
        pass                                      # the next save or stroke writes it


def _sync_tiles(coll, t: T.Terrain) -> int:
    """Every tile of ``t`` an object with its geometry (missing ones made, empty ones filled), objects of tiles ``t``
    does not have removed. Returns how many objects were made."""
    mat = _material(coll, t)
    have = _tile_map(coll)
    made = 0
    for tx, ty in t.tile_ids():
        ob = have.pop((tx, ty), None)
        if ob is None:
            _new_tile(coll, t, tx, ty, mat)
            made += 1
        elif not _full(ob):
            ob.data.clear_geometry()
            _fill(ob.data, t.tile_arrays(tx, ty))
            if not len(ob.data.materials):
                ob.data.materials.append(mat)
    if have:
        _remove_objects(list(have.values()))
    return made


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
    _sync_tiles(coll, t)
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
    return t


def problem(scene) -> str:
    """Why the scene's terrain cannot be used, in words ('' when it is fine or there is none) – the page shows it."""
    coll = collection(scene)
    if coll is None or current(scene) is not None:
        return ""
    ref = _REFUSED.get(_key(scene, coll))
    return ref[1] if ref is not None else ""


def _after(scene, ids) -> None:
    for fn in list(AFTER_UPDATE):
        try:
            fn(scene, ids)
        except Exception as e:  # noqa: BLE001 – a hook's fault never stops a stroke
            print(f"Fresing Render: a terrain hook failed ({e})")


def update(scene) -> int:
    """Write the terrain's dirty tiles in place, call the ``AFTER_UPDATE`` hooks with them; returns how many."""
    t = current(scene)
    if t is None:
        return 0
    ids = t.take_dirty()
    if not ids:
        return 0
    have = _tile_map(collection(scene))
    done = []
    for tid in ids:
        ob = have.get(tid)
        if ob is None:
            continue
        if _full(ob):
            _write(ob.data, t.tile_arrays(*tid))
        else:
            ob.data.clear_geometry()
            _fill(ob.data, t.tile_arrays(*tid))
        done.append(tid)
    _after(scene, done)
    return len(done)


# ---------------------------------------------------------------------------------------------------- the models

def _roots(scene) -> list:
    from . import panel_cache
    return list(panel_cache.model_roots(scene))


def _corners(mn, mx) -> np.ndarray:
    return np.array([[mn[0] if i & 1 == 0 else mx[0], mn[1] if i & 2 == 0 else mx[1], mn[2] if i & 4 == 0 else mx[2]]
                     for i in range(8)], float)


def _move_box(M, mn, mx) -> tuple:
    M = np.array(M, float)
    c = _corners(mn, mx) @ M[:3, :3].T + M[:3, 3]
    return c.min(0), c.max(0)


def _measure(scene) -> dict:
    """{model root's name: [local min, local max]}: each model's box in its root's own frame, from its shown parts
    (one pass over the parts – at Make and Fit the pad only, never at a redraw)."""
    from . import build
    roots = build.model_roots(scene)
    if not roots:
        return {}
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
        inv = np.linalg.inv(np.array(r.matrix_world, float))
        lo, hi = _move_box(inv, mn, mx)
        out[r.name] = [[float(v) for v in lo], [float(v) for v in hi]]
    return out


def _boxes_now(scene, local: dict) -> list | None:
    """The models' world boxes now, from their stored local boxes and their roots' places (None: a model has no
    stored box – a new model)."""
    roots = _roots(scene)
    if not roots:
        return []
    out = []
    for r in roots:
        lb = local.get(r.name)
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

def make(scene, width: float, depth: float, step: float = T.STEP, centre=None) -> T.Terrain:
    """A new terrain (any old one is removed): ``width`` x ``depth`` metres in whole tiles round ``centre`` (None: the
    models' middle, else 0, 0), with the machine's pad under the models. Its tiles are made in a new collection that
    is linked into the scene once."""
    t0 = time.perf_counter()
    remove(scene)
    local = _measure(scene)
    rect = _pad_rect(scene, local) if local else None
    if centre is None:
        centre = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2) if rect else (0.0, 0.0)
    t = T.Terrain.new(width, depth, float(step), centre=centre)
    if rect is not None:
        t.add_stamp(T.Pad(rect=rect, z=0.0, id=PAD))
    t1 = time.perf_counter()
    coll = bpy.data.collections.new(COLL)
    coll[COLL_TAG] = scene.name
    coll[BOXES] = json.dumps(local)
    _put_meta(coll, t)
    from . import ground_looks
    mat = ground_looks.material(t)
    for tx, ty in t.tile_ids():
        _new_tile(coll, t, tx, ty, mat)
    t.take_dirty()
    scene.collection.children.link(coll)
    _CACHE[_key(scene, coll)] = t
    _REFUSED.pop(_key(scene, coll), None)
    TIMES["make_core"] = t1 - t0
    TIMES["make"] = time.perf_counter() - t0
    _after(scene, t.tile_ids())
    return t


def remove(scene) -> bool:
    """Take the scene's terrain away (tiles, meshes, collection; the material too when nothing else uses it)."""
    coll = collection(scene)
    if coll is None:
        return False
    obs = [ob for ob in coll.objects if ob.get(TAG) is not None]
    mats = {ob.data.materials[0] for ob in obs if ob.data is not None and len(ob.data.materials)
            and ob.data.materials[0] is not None}
    _CACHE.pop(_key(scene, coll), None)
    _REFUSED.pop(_key(scene, coll), None)
    if obs:
        _remove_objects(obs)
    bpy.data.collections.remove(coll)
    gone = [m for m in mats if m.users == 0]
    if gone:
        bpy.data.batch_remove(gone)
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
    local = _measure(scene)
    rect = _pad_rect(scene, local) if local else None
    if rect is None:
        return False
    coll[BOXES] = json.dumps(local)
    if t.stamp(PAD) is None:
        t.add_stamp(T.Pad(rect=rect, z=0.0, id=PAD))
    else:
        t.move_stamp(PAD, rect=rect)
    _put_meta(coll, t)
    update(scene)
    return True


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
    return any(abs(a - b) > PAD_TOL for a, b in zip(rect, st.rect))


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
    _material(coll, t)
    _put_meta(coll, t)
    _after(scene, t.tile_ids())


def set_photo(scene, i: int, entry) -> bool:
    """Prep 0632: slot ``i`` takes a material of the Assets window (an entry of 0273's ``material_picker``): the project
    keeps its copy (``remember``), the slot's look becomes the entry's key, its kind stays."""
    from . import material_picker as MP
    if current(scene) is None:
        return False
    MP.remember(scene, entry)
    return set_look(scene, i, entry.key)


def slot_colour(scene, i: int) -> tuple:
    """Slot ``i``'s swatch colour (linear RGB) – its look's."""
    t = current(scene)
    s = (t.slots if t is not None else T.default_slots())[int(i)]
    from ..core import ground_photo as GP
    if GP.is_photo(s.look):
        from . import ground_photo
        sw = ground_photo.swatch(scene, s.look)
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
    update(scene)
    return made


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

def take_the_floor(scene) -> str:
    """The terrain is the floor now: the background's own floor (an invisible shadow floor or a solid one at the
    machine's floor level) would cut through every hill and hollow, so it is switched off, and a studio background
    (a plain colour, see-through) becomes the open sky. Other backgrounds (360° photo, sea, halls) are the user's
    choice and stay. Returns what was changed, in words ('' when nothing)."""
    s = scene.fresing
    said = []
    if s.floor != "NONE":
        s.floor = "NONE"
        said.append("the background's floor is off (the terrain is the floor now)")
    if s.background in ("COLOR", "TRANSPARENT"):
        s.background = "SKY"
        said.append("the background is the open sky")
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
        coll[STORE] = T.store_text(t)
        _put_meta(coll, t)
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
            _sync_tiles(coll, t)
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
                _sync_tiles(coll, t)
    return None


@persistent
def load_post(*_args) -> None:
    """Every scene's terrain read from its store (the tiles are empty in the file) and its tiles made."""
    t0 = time.perf_counter()
    forget()
    _REFUSED.clear()
    _EMPTIED.clear()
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
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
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
