"""A typical beach in the scene (task 0873a): ``core/coast.py``'s ground put down as the Outdoor tab's own data – the terrain
(``maker_terrain``), its paint, a road of the kind "track" (``maker_roads``), two plant layers (``maker_scatter``) – and the
app's own sea laid in it (Background "Open sea": only its settings are set, ``surroundings`` is not touched).

**What is kept.** The choices, as JSON on the terrain's collection (``DATA``): the window opens with them, ``set_water`` and
``put_machine`` read them. The ground itself is the terrain's: brushes, paint, roads and plants change it as any other.

**The sea's level.** The sea counts its Water level from the machine's lowest point as it was when the background was last
built, so a machine that has gone into the water would take the sea along at the next change. ``set_water`` therefore always
looks where the sea lies (``surroundings.waterline``) and puts it right.

**Beyond the terrain.** ``FR coast beyond`` = one mesh in the collection ``COLL`` (a child of the terrain's): the same coast
to the left, the right and inland, in the terrain's own materials with the attributes they read. It is worked out from the
choices (emptied in a saved file, filled again after the save and at an open), written in place, and its edge follows the
terrain's edge. A machine does not stand on it: heights are the terrain's.
"""

from __future__ import annotations

import json
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import coast as C
from ..core import ground_looks as G
from ..core import terrain as T
from . import maker_terrain as MT

DATA = "fr_coast"                # on the terrain's collection: the choices (``Coast.to_data``) + what is written with them
COLL = "FR coast"
TAG = "fr_coast_beyond"          # on the collection and its object
NAME = "FR coast beyond"
WAY_ID = "beach_entrance"        # the track's id
FARM_ID = "beach_farm"           # the farm track's behind the dunes
WHERE = {"DRY": "on the dry beach", "WATER_LINE": "at the water line", "IN_WATER": "in about 1 m of water",
         "INLAND": "on the land behind the dunes"}

MOUND = 2.0                      # m: a machine further over or under the beach gets no hill of its own; the words say so

TIMES: dict = {}
_WET: dict = {}                  # "beach" -> (what it was worked out from, how wet the tide left it)
_EDGE: dict = {}                 # terrain collection pointer -> (x, y, z) of the points on its edge as last written


# ---------------------------------------------------------------------------------------------------- the choices

def _data(scene) -> dict:
    coll = MT.collection(scene)
    try:
        got = json.loads(coll.get(DATA, "{}")) if coll is not None else {}
    except (TypeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def current(scene) -> C.Coast | None:
    """The choices of the scene's beach, or None (no terrain, or one that is no beach)."""
    d = _data(scene)
    if not d.get("coast"):
        return None
    try:
        return C.Coast.from_data(d["coast"])
    except (C.CoastError, TypeError):
        return None


def shore(scene):
    """What gives the coast beyond the terrain: the beach, or the shore a generated quay stands in (task 0860h)."""
    c = current(scene)
    d = _data(scene).get("shore") if c is None else None
    if not d:
        return c
    from ..core import area_gen
    try:
        return area_gen.Shore(d["data"], tuple(d["at"]))
    except (KeyError, TypeError):
        return None


def take_shore(scene, c, sea_was=None) -> None:
    """Task 0860h: the sea round a generated quay (``area_gen.Shore``) – as a beach's: the background is the open sea at its
    level, the coast goes on beyond the terrain, Remove puts the background back. ``sea_was``: kept from the last one."""
    MT.collection(scene)[DATA] = json.dumps({"shore": {"data": c.data, "at": list(c.at)}, **({"sea_was": sea_was} if sea_was else {})})
    _remember_sea(scene, c)
    _sea(scene, c)
    _wet_again(scene)
    refresh(scene, new=True)


def _keep(scene, c: C.Coast, **more) -> None:
    coll = MT.collection(scene)
    d = {**_data(scene), **more}
    if isinstance(c, C.Coast):
        d["coast"] = c.to_data()
    text = json.dumps(d)
    if coll.get(DATA) != text:
        coll[DATA] = text


# ---------------------------------------------------------------------------------------------------- making it

def make(scene, c: C.Coast) -> list:
    """The beach ``c`` round the machine, with its plants, its way down and the sea. A terrain that is there is replaced.
    Returns what the user should know, in words."""
    t0 = time.perf_counter()
    from . import maker_scatter as MS
    old, was = current(scene), _data(scene)
    notes = list(c.notes)
    rect = MT._pad_rect(scene, MT._measure(scene))
    if old is not None:                              # made again: the beach stays where it is, wherever the machine went
        c.at = old.at
    elif rect is not None:
        c.at = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)
    for lid in was.get("layers", []):                # its own plants of the last time; the user's layers stay
        if any(ly.id == lid for ly in MS.layers(scene)):
            MS.remove_layer(scene, lid)
    t = C.make(c)
    if rect is not None and _on(rect, c.at):         # level under the machine, no paint: it stands where it stood
        z = MT._pad_z(scene, None)                   # (task 0834c: at the height the machine stands on)
        if abs(z) > MOUND:
            notes.append(f"the machine stands {abs(z):.1f} m {'over' if z > 0 else 'under'} the beach: Dry beach puts it on the sand")
            z = 0.0
        t.add_stamp(T.Pad(rect=rect, z=z, margin=1.5, slope=8.0, slot=-1, id=MT.PAD))
    notes += _tracks(t, c)
    want = [("grass", C.GRASS_LAYER, 0), ("bush", C.BUSH_LAYER, 1)] if c.plants else []
    ids = _free_ids(MS, scene, len(want))
    if want:
        X, Y = t.grid(t.whole())
        shares = c.plants_at(X, Y)
        for (_k, _n, i), lid in zip(want, ids):      # painted before the tiles are written: they are written once
            t.channel(MS.S.PREFIX + lid)[...] = T.snap_channel(shares[i])
    TIMES["core"] = time.perf_counter() - t0
    MT.make(scene, made=t)
    kept = {k: was[k] for k in ("sea_was",) if k in was}
    _keep(scene, c, **kept)
    done = []
    try:
        if want:
            MS.set_region(scene, "dunes")
        for kind, name, _i in want:
            done.append(MS.add_layer(scene, kind, name=name, place="shore").id)
    except MS.S.ScatterError as exc:
        notes.append(f"not every plant could be put down ({exc})")
    _keep(scene, c, layers=done)
    _remember_sea(scene, c)
    live, scene.fresing.live_update = scene.fresing.live_update, False
    try:
        MT.take_the_floor(scene)                     # (the world is built once, with the sea)
    finally:
        scene.fresing.live_update = live
    _sea(scene, c)
    if scene.fresing.sea_cutaway and scene.fresing.sea_floor:
        notes.append("the sea's detailed ocean floor lies under this ground and does not show: the beach's own sand is the bed")
    _wet_again(scene)
    refresh(scene, new=True)
    MT._see_all(scene)
    TIMES["make"] = time.perf_counter() - t0
    return notes


def _on(rect, at) -> bool:
    return rect[0] - 1.0 <= at[0] <= rect[2] + 1.0 and rect[1] - 1.0 <= at[1] <= rect[3] + 1.0


def _free_ids(MS, scene, n: int) -> list:
    have = {ly.id for ly in MS.layers(scene)}
    out, k = [], 1
    while len(out) < n:
        if f"l{k}" not in have:
            out.append(f"l{k}")
        k += 1
    return out


def _tracks(t: T.Terrain, c: C.Coast) -> list:
    """The farm track behind the dunes and the hard way down that comes off it: roads of the Roads step's own kinds."""
    from ..core import roads as R
    out = []
    try:
        R.add(t, R.new("farm", c.farm(), id=FARM_ID))
    except (T.TerrainError, ValueError) as exc:
        out.append(f"there is no farm track behind the dunes ({exc})")
    if c.entrance:
        try:
            joins = {"joins": (FARM_ID, "")} if not out else {}
            R.add(t, R.new("track", c.track(), id=WAY_ID, slot=4, width=4.0, **joins))
        except (T.TerrainError, ValueError) as exc:
            out.append(f"the way down has no hard track ({exc})")
    return out


# ---------------------------------------------------------------------------------------------------- the water

def _remember_sea(scene, c: C.Coast) -> None:
    """What the beach takes from the background, kept once: Remove puts it back."""
    s = scene.fresing
    if "sea_was" not in _data(scene):
        _keep(scene, c, sea_was={"background": s.background, "water_level": round(float(s.water_level), 4),
                                 "sea_depth": round(float(s.sea_depth), 4),
                                 "sea_foam": bool(s.sea_foam), "level_set": bool(s.is_property_set("water_level"))})


def _sea(scene, c: C.Coast) -> None:
    s = scene.fresing
    values = {"sea_depth": max(1.0, c.edge_depth + c.sea_level)}
    if s.background != "SEA":
        values["background"] = "SEA"
        if not s.is_property_set("sea_state"):
            values["sea_state"] = "CALM"
        if not isinstance(c, C.Coast):               # a harbour's water: no white caps before the quay
            values["sea_foam"] = False
    _level(scene, c, values)


def _sea_z(scene) -> float | None:
    from . import surroundings as SU
    bpy.context.view_layer.update()                  # (a sea built just now has no place yet)
    return SU.waterline(scene) if scene.fresing.background == "SEA" else None


def _level(scene, c: C.Coast, values: dict) -> None:
    s = scene.fresing
    want = c.world()
    now = _sea_z(scene)
    values["water_level"] = float(s.water_level) + want - now if now is not None else want - _base(scene)
    MT._set_world(scene, values)
    now = _sea_z(scene)
    if now is not None and abs(now - want) > 1e-3:   # it was measured again, with the machine somewhere else now
        MT._set_world(scene, {"water_level": float(s.water_level) + want - now})
        bpy.context.view_layer.update()


def _base(scene) -> float:
    """The z the sea's Water level counts from when the background is built now."""
    from . import build, surroundings as SU
    if not build.model_roots(scene):
        return 0.0
    return float(SU._model_box(scene)[0][2]) - float(scene.fresing.floor_offset)


def set_water(scene, tide: str, level: float = 0.0) -> float:
    """Another water level on the beach that is there (nothing else changes); returns the sea's z."""
    c = current(scene)
    if c is None:
        raise C.CoastError("There is no beach yet: make one first")
    d = c.to_data()
    d.update(tide=tide, level=float(level) if tide == "TYPED" else c.level)
    c = C.Coast.from_data(d)
    _keep(scene, c)
    _sea(scene, c)
    _wet_again(scene)
    refresh(scene, new=True)
    return c.world()


def _wet_again(scene) -> None:
    """The terrain's wet band after the sea came or moved."""
    from . import maker_water as MW
    MW.refresh(scene)


def _put_back(scene, put_back: bool) -> None:
    """``maker_terrain.BEFORE_REMOVE``: what is beyond the terrain goes with it; with Remove the background comes back
    too, where the beach's sea is still the background."""
    was = _data(scene).get("sea_was") if put_back else None
    _drop(scene)
    s = scene.fresing
    if not was or s.background != "SEA":
        return
    MT._set_world(scene, {k: was[k] for k in ("background", "sea_depth", "water_level", "sea_foam") if k in was})
    if not was.get("level_set", True):
        s.property_unset("water_level")


# ---------------------------------------------------------------------------------------------------- the machine

def put_machine(scene, where: str, objs=None) -> str:
    """The machine (``objs``, else every model) put on the beach by Drag over the ground's own way: dry, at the water line or
    in about 1 m of water – leaning with the ground. In words."""
    from . import build, ground_drag
    c = current(scene)
    if c is None:
        raise C.CoastError("There is no beach yet: make one first")
    objs = list(objs or build.model_roots(scene))
    if not objs:
        raise C.CoastError("There is no machine: import a STEP model first")
    x, y = c.place(where)
    t = MT.current(scene)
    if t.stamp(MT.PAD) is not None and t.stamp(MT.PAD).slot < 0:       # the level spot it was given: the beach again
        t.remove_stamp(MT.PAD)
        MT._put_meta(MT.collection(scene), t)
        MT.update(scene)
    ground_drag.drag_to(scene, objs, x, y, ground_drag.G.FOLLOW)
    bpy.context.view_layer.update()
    _level(scene, c, {})                              # the sea stays where it is, whatever it is measured from now
    return f"It stands {WHERE[where]} now"


# ---------------------------------------------------------------------------------------------------- beyond the terrain

def _collection(scene, make_it: bool = False):
    tc = MT.collection(scene)
    if tc is None:
        return None
    c = next((c for c in tc.children if c.get(TAG)), None)
    if c is None and make_it:
        c = bpy.data.collections.new(COLL)
        c[TAG] = True
        tc.children.link(c)
    return c


def beyond_object(scene):
    c = _collection(scene)
    return next((ob for ob in c.objects if ob.get(TAG)), None) if c is not None else None


def goes_on(scene):
    """The heights (x, y) of the coast beyond the terrain, or None when it does not go on (``shore.write`` asks)."""
    c = current(scene)
    return c.height if c is not None and c.beyond and beyond_object(scene) is not None else None


def _drop(scene) -> None:
    c = _collection(scene)
    if c is None:
        return
    for ob in list(c.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(c)


def refresh(scene, new: bool = False) -> bool:
    """What lies beyond the terrain written again (``new``: its object may be made – only with a change the user makes)."""
    t0 = time.perf_counter()
    c, t = shore(scene), MT.current(scene)
    if c is None or t is None or not c.beyond:
        if new:
            _drop(scene)
        return False
    ob = beyond_object(scene)
    if ob is None:
        if not new:
            return False
        ob = bpy.data.objects.new(NAME, bpy.data.meshes.new(NAME))
        ob[TAG] = True
        ob.hide_select = True
        _collection(scene, True).objects.link(ob)
    tile = next(iter(MT.tiles(scene)), None)
    if tile is not None:
        MT._give_mats(ob.data, list(tile.data.materials))
    _write(scene, ob.data, c, t)
    TIMES["beyond"] = time.perf_counter() - t0
    return True


def _write(scene, me, c: C.Coast, t: T.Terrain) -> None:
    b = C.beyond(c, t.rect)
    ny, nx = b.z.shape
    z = b.z.ravel().copy()
    ex, ey = b.xs[b.rim % nx], b.ys[b.rim // nx]
    z[b.rim] = t.height(ex, ey)                       # the terrain's own heights on its edge
    kinds = [s.kind for s in t.slots]
    X, Y = np.meshgrid(b.xs, b.ys)
    used = np.zeros(ny * nx, bool)                    # the points inside the hole belong to no face: left out
    used[b.quads.ravel()] = True
    used = used.reshape(ny, nx)

    def on_used(a):
        a = np.asarray(a)
        out = np.ones((ny, nx) + a.shape[1:], a.dtype)
        out[used] = a
        return out
    noise = tuple(on_used(a) for a in G.border(X[used], Y[used]))
    L = G.levels(b.shares.astype(np.float32), (slice(0, ny), slice(0, nx)), kinds, t.step, noise=noise)
    V = on_used(G.vary(X[used], Y[used]))
    Z = np.ascontiguousarray(G.bases(L, kinds).reshape(T.SLOTS, -1).T, np.float32)
    tint = np.ascontiguousarray(G.tints(L, kinds, V).reshape(-1, 4), np.float32)
    alone = G.alone(L).ravel()
    S = np.ascontiguousarray(b.shares.reshape(T.SLOTS, -1).T, np.float32)
    # as ``maker_terrain._face_slots``: the ground alone where all four corners hold that one and no other
    q = b.quads
    idx = S[q].sum(1).argmax(1).astype(np.int32)
    who = Z.argmax(1).astype(np.int32)[q]
    one = alone[q].all(1) & (who == who[:, :1]).all(1)
    idx[one] = who[one, 0] + T.SLOTS
    used = used.ravel()
    num = np.cumsum(used) - 1
    f = np.ascontiguousarray(num[q].ravel(), np.int32)
    co = np.ascontiguousarray(np.stack([X.ravel(), Y.ravel(), z], 1)[used], np.float32)
    me.clear_geometry()
    me.vertices.add(len(co))
    me.attributes["position"].data.foreach_set("vector", co.ravel())
    me.loops.add(len(f))
    me.attributes[".corner_vert"].data.foreach_set("value", f)
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, len(f), 4, dtype=np.int32))
    me.polygons.foreach_set("material_index", np.minimum(idx, max(len(me.materials) - 1, 0)))
    me.update(calc_edges=True)
    me.shade_smooth()
    for name, a in ((MT.LEVELS[0], Z[used, :4]), (MT.LEVELS[1], Z[used, 4:]), (MT.TINT, tint[used]),
                    (MT.VARY, V.reshape(-1, 4)[used])):
        MT._attr(me, name, "FLOAT_COLOR").data.foreach_set("color", np.ascontiguousarray(a, np.float32).ravel())
    _write_wet(scene, me, c, t)
    _EDGE[MT.collection(scene).as_pointer()] = (ex, ey, z[b.rim])


def _write_wet(scene, me, c: C.Coast, t: T.Terrain) -> None:
    """The wet band of the sea's run-up, as the terrain's own (``maker_water.wetness``)."""
    from . import maker_water as MW
    level = MW.sea_level(scene)
    wet = np.zeros(len(me.vertices), np.float32)
    if level is not None:
        sh = MW.shore(scene, t)
        band = max(MW.W.STILL_BAND, float(sh.setup + sh.r2) if sh is not None and sh.sea.any() else 0.0)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.attributes["position"].data.foreach_get("vector", co)
        wet = np.clip((band + MW.FADE - (co[2::3] - level)) / MW.FADE, 0.0, 1.0)
        wet = np.maximum(wet, c.wet_at(co[0::3], co[1::3], co[2::3])).astype(np.float32)
    MT._attr(me, MW.WET, "FLOAT").data.foreach_set("value", wet)
    write_shore(scene, me, c)
    me.update()


def write_shore(scene, me=None, c=None) -> None:
    """Where the last waves were, beyond the terrain (task 0842c; ``shore_sand.write``)."""
    from . import shore, shore_sand
    ob = beyond_object(scene) if me is None else None
    me = ob.data if ob is not None else me
    if me is None or not len(me.vertices):
        return
    info = None if shore_sand.OPENING[0] else shore.INFO.get(scene.name)
    a = None
    if info is not None:
        c = c or current(scene)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.attributes["position"].data.foreach_get("vector", co)
        x, y, z = co[0::3], co[1::3], co[2::3]
        a = shore_sand.WS.values(info["atlas"], x - info["at"][0], y - info["at"][1], z - info["maps"].level,
                                  c.wet_at(x, y, z) if c is not None else 0.0)
    if a is None or not a.any():
        at = me.attributes.get(shore_sand.ATTR)
        if at is None:
            return
        me.attributes.remove(at)
    else:
        MT._attr(me, shore_sand.ATTR, "FLOAT_COLOR").data.foreach_set("color", a.ravel())
    me.update()


def wet_also(scene, t: T.Terrain):
    """``maker_water.WET_ALSO``: the beach the falling tide has left is still wet."""
    from . import maker_water as MW
    c = current(scene)
    if c is None or MW.sea_level(scene) is None:
        return None
    kept = _WET.get("beach")
    key = (id(t), t.version, json.dumps(c.to_data()))
    if kept is None or kept[0] != key:
        X, Y = t.grid(t.whole())
        kept = _WET["beach"] = (key, c.wet_at(X, Y, t.h))
    return kept[1]


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain's edge was changed by hand – what lies beyond follows it there."""
    ob = beyond_object(scene) if ids else None
    if ob is None or not len(ob.data.vertices):
        return
    c, t = shore(scene), MT.current(scene)
    if c is None or t is None:
        return
    tx0, ty0, tx1, _ty1 = t.tiles
    if not any(tx in (tx0, tx1 - 1) or ty == ty0 for tx, ty in ids):
        return
    was = _EDGE.get(MT.collection(scene).as_pointer())
    if was is not None and np.allclose(t.height(was[0], was[1]), was[2], atol=1e-4):
        return
    _write(scene, ob.data, c, t)


# ---------------------------------------------------------------------------------------------------- saving

@persistent
def save_pre(*_args) -> None:
    """What lies beyond is worked out from the choices: a saved file holds an empty mesh."""
    found = MT._terrains()
    if not found or MT._blocked():
        return
    for sc, _tc in found:
        ob = beyond_object(sc)
        if ob is not None and len(ob.data.vertices):
            ob.data.clear_geometry()


@persistent
def save_post(*_args) -> None:
    for sc, _tc in MT._terrains():
        ob = beyond_object(sc)
        if ob is not None and not len(ob.data.vertices):
            refresh(sc)


load_post = save_post


@persistent
def undo_post(*_args) -> None:
    _EDGE.clear()
    _WET.clear()


redo_post = undo_post
_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("save_post_fail", save_post), ("load_post", load_post),
             ("undo_post", undo_post), ("redo_post", redo_post))


def register():
    from . import maker_water
    if wet_also not in maker_water.WET_ALSO:
        maker_water.WET_ALSO.append(wet_also)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    for lst, fn in ((MT.AFTER_UPDATE, on_tiles), (MT.BEFORE_REMOVE, _put_back)):
        if fn not in lst:
            lst.append(fn)


def unregister():
    from . import maker_water
    while wet_also in maker_water.WET_ALSO:
        maker_water.WET_ALSO.remove(wet_also)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    for lst, fn in ((MT.AFTER_UPDATE, on_tiles), (MT.BEFORE_REMOVE, _put_back)):
        while fn in lst:
            lst.remove(fn)


# ---------------------------------------------------------------------------------------------------- tour / PC check

TEST = {"dunes": "LOW", "along": 200.0, "bars": 2, "seed": 3}


def set_up_test(scene) -> C.Coast:
    """The tour's and the PC check's beach: low dunes, two sand bars, middle tide, the test crane driven into the sea."""
    make(scene, C.Coast(**TEST))
    put_machine(scene, "IN_WATER")
    return current(scene)


def test_camera(scene, name: str):
    """A camera over the water, looking past the machine at the beach and its dunes."""
    from mathutils import Matrix, Vector

    from . import cameras
    c = current(scene)
    x, y = c.place("IN_WATER")
    z = c.world()
    at, look = Vector((x - 13.0, y + 17.0, z + 5.2)), Vector((x + 3.0, y - 12.0, z + 0.6))
    cam = cameras.add_camera(scene, "FRONT", 32.0, name)
    cam.matrix_world = Matrix.LocRotScale(at, (look - at).to_track_quat("-Z", "Y"), None)
    return cam


def check_test(scene) -> str:
    """What must be true of ``set_up_test``'s beach, in words; raises with a plain reason."""
    from . import build, ground_drag, maker_scatter as MS, surroundings as SU
    c, t = current(scene), MT.current(scene)
    if c is None or t is None:
        raise RuntimeError("there is no beach")
    bpy.context.view_layer.update()
    water, bed = SU.waterline(scene), SU.seabed_z(scene)
    if water is None or abs(water - c.world()) > 0.002:
        raise RuntimeError(f"the sea lies at {water}, not at {c.world():.3f} m")
    edge = t.h[-1]
    if bed is None or abs(float(edge.min()) - bed) > 0.02 or abs(float(edge.max()) - bed) > 0.02:
        raise RuntimeError(f"the sea bed ({bed}) does not join the beach's outer edge ({edge.min():.3f} … {edge.max():.3f})")
    if t.stamp(WAY_ID) is None:
        raise RuntimeError("the way down has no track")
    if t.stamp(FARM_ID) is None or t.stamp(WAY_ID).joins[0] != FARM_ID:
        raise RuntimeError("the way down does not come off a farm track behind the dunes")
    (ix, iy), _mid, (wx, wy) = c.line(1.0)
    n = np.linspace(0.0, 1.0, 600)
    zs = t.height(ix + (wx - ix) * n, iy + (wy - iy) * n)
    steep = float(np.abs(np.diff(zs)).max() / (np.hypot(wx - ix, wy - iy) / 599))
    if steep > 0.12:
        raise RuntimeError(f"the straight line from the field through the gap into the sea is as steep as 1 in {1 / steep:.0f}")
    names = [ly.name for ly in MS.layers(scene)]
    if C.GRASS_LAYER not in names or C.BUSH_LAYER not in names:
        raise RuntimeError(f"the dunes' plants are missing (there are: {names})")
    ob = beyond_object(scene)
    if ob is None or not len(ob.data.polygons):
        raise RuntimeError("the coast does not go on beyond the ground")
    root = build.model_roots(scene)[0]
    sink, gap = ground_drag.stands(scene, root)
    if sink > 0.01 or abs(gap) > 0.01:
        raise RuntimeError(f"the machine sinks {sink * 1000:.0f} mm in the sand or floats {gap * 1000:.0f} mm over it")
    x, y = c.place("IN_WATER")
    deep = water - float(t.height(x, y))
    if not 0.8 < deep < 1.2:
        raise RuntimeError(f"the machine stands in {deep:.2f} m of water, not about 1 m")
    x0, y0, x1, y1 = t.rect
    return f"{x1 - x0:.0f} x {y1 - y0:.0f} m of beach; the machine in {deep:.2f} m of water; bed and sea bed join"
