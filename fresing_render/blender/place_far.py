"""The far land of a real place in the scene (task 0863d): ``core/place_far.py``'s hills, woods, towns and picture put down behind the
terrain, as objects nobody can pick.

- **Made** with the place (``make_place``: ``with_place`` in its thread, ``put`` when the place stands) or, for a place that stands
  already, by a job of its own (``start``; ``make_now`` waits for it). Both read what ``place_fetch`` kept: no network here.
- **Objects** "FR far land / woods / trees / houses" in the collection ``COLL`` inside the terrain's: not selectable, no shadow, no ``fr_env``, a
  name the clash check, Fit, the lifting checks and Drag over the ground pass over. What was made stands as JSON on the collection.
- **The edge**: ``refresh`` lays the inner rings to the terrain's edge as it is now (after a stroke, a stamp, a river), from numbers
  kept on the mesh; the picture stays. A terrain of another size (Grow): the job runs again from what was kept.
- **Gone** with the terrain, with the tick, and before a new one. While it stands ``surroundings`` makes no open ground of its own.
"""

from __future__ import annotations

import hashlib
import json
import math
import threading
import time
import traceback

import bpy
import numpy as np

from ..core import place_far as L
from . import maker_terrain as MT

COLL = "FR far land"
TAG = "fr_far_land"               # on the collection (its JSON) and its objects (land / woods / trees / houses)
EMPTY = "fr_far_empty"            # on the collection while nothing stands in it
MAT = "fr_far_mat"                # on its materials
PICTURE = "FR far land"
VERSION = 1                       # of the looks
KEYS = {"land": "FR far land", "woods": "FR far woods", "trees": "FR far trees", "houses": "FR far houses"}
SHOWN_COLOURS = {"land": (0.11, 0.15, 0.05), "woods": (0.03, 0.055, 0.017), "water": (0.02, 0.05, 0.07), "fields": (0.15, 0.15, 0.06),
                 "town": (0.18, 0.165, 0.15), "bare": (0.26, 0.23, 0.18), "snow": (0.80, 0.83, 0.87),
                 "haze": (0.36, 0.41, 0.46)}
WORDS = {"read": "Reading the far land", "ground": "The far hills", "picture": "Their colours", "woods": "Far woods and houses"}
TIMES: dict = {}
_JOB: list = [None]
_TRIED: dict = {}                  # scene uid -> what could not be made again by itself (not tried twice)


# ----------------------------------------------------------------------------------------------------- what stands

def collection(scene):
    top = MT.collection(scene)
    return next((c for c in top.children if c.get(TAG) is not None), None) if top is not None else None


def objects(scene) -> dict:
    c = collection(scene)
    return {o[TAG]: o for o in c.objects if isinstance(o.get(TAG), str)} if c is not None else {}


def stands(scene) -> bool:
    return "land" in objects(scene)


def about(scene) -> dict:
    """What it was made from ({} = it does not stand)."""
    c = collection(scene)
    try:
        return json.loads(c[TAG]) if c is not None else {}
    except (TypeError, ValueError):
        return {}


def credit(scene) -> list:
    """The lines a picture with the far land in it carries."""
    c = collection(scene)
    if c is None or c.hide_render or not any(not o.hide_render for o in c.objects):
        return []
    return [str(v) for v in about(scene).get("credit") or ()]


def gap(scene) -> float:
    """The largest step between the terrain's edge and the far land's (m)."""
    edge = border(scene)
    z = _get(objects(scene)["land"].data, "position", 3)[:len(edge.z), 2]
    return float(np.abs(z - edge.z).max()) if len(z) == len(edge.z) else math.inf


def reach(scene) -> float:
    """How far a camera must see to see all of it (m); 0 when it does not stand."""
    return 2.1 * L.REACH if stands(scene) else 0.0


# ------------------------------------------------------------------------------------------------------- the numbers

def border(scene, t=None) -> L.Border:
    """The terrain's edge as it is now (main thread)."""
    from . import maker_water
    t = t or MT.current(scene)
    return L.Border.of(t, [MT._colour(s, scene) for s in t.slots], maker_water.water(scene))


def with_place(kept, photo: bool, place, water, stop, say=None):
    """For ``make_place``'s thread: the ``Land`` round a place just worked out."""
    from ..core import ground_looks
    from ..core import water as W
    t = place.terrain
    colours = [ground_looks.swatch(s.look) for s in t.slots]
    return _work(kept, photo, L.Border.of(t, colours, W.sync(t, water)), place.sea, stop, say)


def _work(kept, photo, edge, sea, stop, say=None):
    t0 = time.perf_counter()
    if say:
        say("read", 0.02)
    source = kept if isinstance(kept, L.Source) else L.Source(kept, photo, stop)
    t1 = time.perf_counter()
    land = L.work_out(source, edge, sea, photo, say)
    land.asked = photo
    TIMES.update(read=round(t1 - t0, 2), work=round(time.perf_counter() - t1, 2), triangles=land.triangles)
    if photo and not land.photo:
        land.notes.append("the satellite photo has nothing here: the far land has the land cover's colours")
    return land


# ------------------------------------------------------------------------------------------------------ putting it down

def _mesh(name: str, p, corner_uv=None):
    me = bpy.data.meshes.new(name)
    n = len(p.xy)
    co = np.column_stack([p.xy, p.z]).astype(np.float32)
    tri = p.face[:, 3] < 0
    loops = p.face.reshape(-1)[(p.face >= 0).reshape(-1)].astype(np.int32)
    me.vertices.add(n)
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(co).reshape(-1))
    me.loops.add(len(loops))
    me.attributes[".corner_vert"].data.foreach_set("value", loops)
    me.polygons.add(len(p.face))
    size = np.where(tri, 3, 4)
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(size)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    for key in ("u", "d", "base", "low", "high"):
        _put(me, "fr_far_" + key, "FLOAT", "POINT", getattr(p, key))
    if p.flat is not None:
        _put(me, "sharp_face", "BOOLEAN", "FACE", p.flat)
    if corner_uv is not None:
        uv = corner_uv.reshape(-1, 2)[(p.face >= 0).reshape(-1)]
        lay = me.uv_layers.new(name="UVMap", do_init=False)
        lay.uv.foreach_set("vector", np.ascontiguousarray(uv, np.float32).reshape(-1))
    return me


def _put(me, name: str, kind: str, domain: str, a) -> None:
    at = me.attributes.get(name) or me.attributes.new(name, kind, domain)
    what = {"FLOAT_COLOR": "color"}.get(kind, "value")
    a = np.ascontiguousarray(a, {"BOOLEAN": bool, "INT": np.int32}.get(kind, np.float32)).reshape(-1)
    at.data.foreach_set(what, a)


def _get(me, name: str, wide: int = 1) -> np.ndarray:
    at = me.attributes[name]
    a = np.empty(len(at.data) * wide, bool if at.data_type == "BOOLEAN" else np.float32)
    at.data.foreach_get("color" if wide == 4 else "vector" if wide == 3 else "value", a)
    return a if wide == 1 else a.reshape(-1, wide)


def _image(pic: np.ndarray):
    img = bpy.data.images.new(PICTURE, pic.shape[1], pic.shape[0], alpha=True)
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set((np.ascontiguousarray(pic).reshape(-1) / np.float32(255.0)).astype(np.float32))
    img.update()
    img.pack()
    return img


def _material(make, name: str, colour, *how):
    from . import outdoor_looks
    from .surroundings import _NT
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:  # noqa: BLE001 – (always on in newer versions)
        pass
    t = _NT(mat)
    out = t.node("ShaderNodeOutputMaterial")
    t.link(make(t, *how), out.inputs["Surface"])
    outdoor_looks.second_output(t)
    mat[MAT] = VERSION
    mat.diffuse_color = (*colour, 1.0)
    return mat


def _uv(land) -> np.ndarray:
    """The picture's rows lie half a row in from its border (over which it would mix the far end into the near one)."""
    high = land.picture.shape[0]
    uv = land.u.copy()
    uv[..., 1] = np.clip(uv[..., 1], 0.5 / high, 1.0 - 0.5 / high)
    return uv


def _pieces(land, edge, made: list) -> None:
    """Its meshes with their materials, into ``made`` as (key, mesh)."""
    from . import outdoor_looks as O
    # ---- the ground
    g, n = land.ground, land.edge
    me = _mesh(KEYS["land"], g, _uv(land))
    made.append(("land", me))
    _put(me, "fr_far_wall", "BOOLEAN", "POINT", np.concatenate([np.zeros(n, bool), land.wall, np.zeros(len(g.xy) - 2 * n, bool)]))
    _put(me, O.FAR_EDGE, "FLOAT_COLOR", "POINT", L.edge_colours(edge, g.u[:n], g.u, g.d))
    img = _image(land.picture)
    used = np.unique(land.kinds)
    for k in used:
        name = L.SHOWN[int(k)]
        me.materials.append(_material(O.far_ground, f"FR far {name}", SHOWN_COLOURS[name], img, land.sea))
    me.polygons.foreach_set("material_index", np.searchsorted(used, land.kinds).astype(np.int32))
    if land.woods is not None:
        me = _mesh(KEYS["woods"], land.woods)
        made.append(("woods", me))
        _put(me, O.FAR_SHADE, "FLOAT", "POINT", land.woods.colour)
        me.materials.append(_material(O.far_woods, "FR far woods", SHOWN_COLOURS["woods"]))
    if land.trees is not None:
        me = _mesh(KEYS["trees"], land.trees)
        made.append(("trees", me))
        _put(me, O.FAR_SHADE, "FLOAT_COLOR", "POINT", land.trees.colour)
        me.materials.append(_material(O.far_trees, "FR far trees", SHOWN_COLOURS["woods"]))
    if land.town is not None:
        me = _mesh(KEYS["houses"], land.town)
        made.append(("houses", me))
        c = land.town.colour
        _put(me, O.FAR_SHADE, "FLOAT_COLOR", "FACE", np.column_stack([c, np.ones(len(c))]))
        me.materials.append(_material(O.far_town, "FR far houses", SHOWN_COLOURS["town"]))


def put(scene, land, credit=()) -> None:
    """``land`` in the scene, in place of the one that stands. Main thread; the caller makes the undo step."""
    from . import surroundings
    top = MT.collection(scene)
    if top is None:
        raise L.FarError("There is no ground the far land could join")
    edge = border(scene)
    if any(abs(a - b) > 0.01 for a, b in zip(edge.rect, land_rect(land))):
        raise L.FarError("The ground was made larger or smaller meanwhile: press the button once more")
    t0 = time.perf_counter()
    L.heights_of(land, edge)
    made = []
    try:
        _pieces(land, edge, made)
    except Exception:                                        # (the old one stands as it was)
        _clear([me for _key, me in made])
        for lst in (bpy.data.materials, bpy.data.images):
            for x in [x for x in lst if x.name.startswith("FR far ") and not x.users]:
                lst.remove(x)
        raise
    _drop(scene)
    coll = next((c for c in top.children if c.get(EMPTY) is not None), None)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        top.children.link(coll)
    else:
        del coll[EMPTY]
    for key, me in made:                                     # (the old one had the names until now)
        me.name = KEYS[key]
        for m in me.materials:
            m.name = m.name.split(".")[0]
    for key, me in made:
        ob = bpy.data.objects.new(KEYS[key], me)
        ob[TAG] = key
        ob.hide_select = True
        ob.visible_shadow = False
        coll.objects.link(ob)
    coll[TAG] = json.dumps({"v": VERSION, "photo": land.photo, "zero": round(land.zero, 3), "sea": land.sea, "asked": bool(land.asked), "around": land.around,
                            "edge": land.edge, "rect": [round(v, 3) for v in edge.rect], "key": _key(edge), "credit": [str(v) for v in credit],
                            "triangles": land.triangles, "notes": list(land.notes)})
    from . import place_outline
    if MT.current(scene).outline is not None:
        place_outline.extend(scene, coll)
    s = scene.fresing
    if s.live_update:
        surroundings.ensure(scene, s)                          # (the app's own open ground goes)
    surroundings.fix_clip(scene)
    _weather(scene)
    TIMES["put"] = round(time.perf_counter() - t0, 2)


def _weather(scene) -> None:
    """Rain and snow on it, when the project shows any."""
    wx = getattr(scene.fresing, "weather", None)
    if wx is None or not getattr(wx, "enabled", False):
        return
    from . import weather_look, weather_sky
    if any(weather_look.needed(scene)):
        weather_look.apply(scene, True)
    ng = getattr(scene, "compositing_node_group", None)
    if ng is not None and ng.name == weather_sky.FOG_GROUP:
        weather_sky.fog_on(scene)                            # (the fog must know how far away it is)
        from . import lamps
        lamps.after_weather(scene)


def land_rect(land) -> tuple:
    """The rectangle a ``Land`` was made round."""
    xy = land.ground.xy[:land.edge]
    return (*xy.min(axis=0), *xy.max(axis=0))


def _key(edge) -> str:
    h = hashlib.md5()
    for a, k in ((edge.z, 1000.0), (edge.colour, 200.0), (np.nan_to_num(edge.water, nan=-1e4), 1000.0)):
        h.update(np.rint(np.asarray(a, np.float64) * k).astype(np.int64).tobytes())
    if edge.rise is not None:
        h.update(np.round(edge.rise, 4).tobytes())
    return h.hexdigest()[:16]


def _drop(scene) -> bool:
    """Its collection stays below the terrain, empty and without its mark. Blender's Undo now and then brought a removed one back
    without its place below the terrain (2 of 14 times): the far land was in the file and could not be seen."""
    c = collection(scene)
    if c is None:
        return False
    if c.users > 1:                                          # (another terrain shows it too: only ours lets go)
        MT.collection(scene).children.unlink(c)
        return True
    obs = list(c.objects)
    del c[TAG]
    c[EMPTY] = True
    meshes = [o.data for o in obs if o.data is not None]
    if obs:
        bpy.data.batch_remove(obs)
    _clear(meshes)
    return True


def _clear(meshes) -> None:
    """Meshes nothing uses any more, with their materials and pictures."""
    mats = {m for me in meshes for m in me.materials if m is not None and m.get(MAT) is not None}
    pics = {n.image for m in mats if m.node_tree is not None for n in m.node_tree.nodes
            if n.bl_idname == "ShaderNodeTexImage" and n.image is not None}
    for group in (meshes, mats, pics):
        gone = [x for x in group if not x.users]
        if gone:
            bpy.data.batch_remove(gone)


def remove(scene) -> bool:
    """Take the far land away; the background's own ground comes back when it had one. True when there was one."""
    from . import surroundings
    if not _drop(scene):
        return False
    from . import place_outline
    place_outline.sea(scene)
    place_outline.clean()
    if scene.fresing.live_update:
        surroundings.ensure(scene, scene.fresing)
    return True


# ------------------------------------------------------------------------------------------------- the edge followed

def refresh(scene, _ids=None) -> bool:
    """The inner rings laid to the terrain's edge as it is now. Nothing while a stroke runs, nothing when the edge is the same.
    (``maker_terrain.AFTER_UPDATE``, ``ops_maker_terrain.STROKE_END``.) True when it moved."""
    from . import maker_water
    from . import outdoor_looks as O
    c = collection(scene)
    if c is None or maker_water._stroking():
        return False
    t = MT.current(scene)
    obs, d = objects(scene), about(scene)
    if t is None or "land" not in obs or not d:
        return False
    sea = maker_water.sea_level(scene)
    if any(abs(a - b) > 0.01 for a, b in zip(t.rect, d["rect"])) or (sea is None) != (d.get("sea") is None):
        _again(scene, [*t.rect, sea is None])
        return False
    edge = border(scene, t)
    key = _key(edge)
    if key == d.get("key") and sea == d.get("sea"):
        return False
    n = int(d["edge"])
    me = obs["land"].data
    if (np.isfinite(edge.water) & (edge.water > edge.z) & ~_get(me, "fr_far_wall")[n:2 * n]).any():
        _again(scene, key)                                     # (water where a long edge has no wall yet)
    if sea != d.get("sea"):
        _sea_moved(obs, sea, sea - d["sea"])
        d["sea"] = sea
    u, dist = _get(me, "fr_far_u"), _get(me, "fr_far_d")
    if n != len(edge.z) or len(u) < 2 * n:
        return False
    top = L.edge_heights(edge, _get(me, "fr_far_wall")[n:2 * n])
    diff = top - _get(me, "fr_far_base")[n:2 * n]
    for name, ob in obs.items():
        me = ob.data
        z = L.lifted(u[:n], diff, float(d["around"]), *(_get(me, "fr_far_" + k) for k in ("u", "d", "base", "low", "high")))
        if name == "land":
            L.join_edge(z, u, edge, top, _get(me, "fr_far_base"))
            _put(me, O.FAR_EDGE, "FLOAT_COLOR", "POINT", L.edge_colours(edge, u[:n], u, dist))
        co = _get(me, "position", 3)
        co[:, 2] = z
        me.attributes["position"].data.foreach_set("vector", co.reshape(-1))
        me.update()
    d["key"] = key
    c[TAG] = json.dumps(d)
    return True


def _sea_moved(obs, sea: float, by: float) -> None:
    """The far shores and the ground under the far sea stand to the new level as they did to the old one."""
    from . import outdoor_looks as O
    for ob in obs.values():
        for k in ("low", "high"):
            a = _get(ob.data, "fr_far_" + k)
            _put(ob.data, "fr_far_" + k, "FLOAT", "POINT", np.where(np.abs(a) < 9e5, a + by, a))
        for m in ob.data.materials:
            node = m.node_tree.nodes.get(O.FAR_SEA) if m is not None and m.node_tree is not None else None
            if node is not None:
                node.outputs[0].default_value = sea


def after_surroundings(scene) -> None:
    """``surroundings.ensure``: another level of the sea, a sea that came or went. Nothing while a place is made."""
    from . import maker_water, make_place
    if not make_place.busy() and MT.collection(scene) and make_place.PART in MT.collection(scene):
        from . import place_outline
        place_outline.sea(scene)
    if collection(scene) is None or busy() or make_place.busy():
        return
    d = about(scene)
    if d and maker_water.sea_level(scene) != d.get("sea"):
        refresh(scene)


def _again(scene, why) -> None:
    """The terrain has another size: made again from what was kept (a moment later: this may be inside another change)."""
    from . import make_place
    uid = scene.session_uid
    if bpy.app.background or busy() or make_place.busy() or _TRIED.get(uid) == why:
        return

    def go():
        sc = next((s for s in bpy.data.scenes if s.session_uid == uid), None)
        if sc is not None and stands(sc) and not busy():
            from . import ops_real_place
            try:
                start(sc, bool(about(sc).get("asked")))
            except L.FarError as ex:
                _TRIED[uid] = why
                ops_real_place.state(sc)["far_error"] = f"The far land does not fit the ground any more. {ex}"
        return None
    if not bpy.app.timers.is_registered(go):
        bpy.app.timers.register(go, first_interval=0.3)


def _gone(scene, _put_back) -> None:
    """``maker_terrain.BEFORE_REMOVE``."""
    j = _JOB[0]
    if j is not None and j.running and j.scene_uid == scene.session_uid:
        j.cancel()
    _drop(scene)
    top = MT.collection(scene)
    for c in [c for c in top.children if c.get(EMPTY) is not None] if top is not None else ():
        bpy.data.collections.remove(c)                       # (the whole terrain goes: its empty one with it)


# ------------------------------------------------------------------------------------------------------------ the job

class Job:
    """The far land for a place that stands: ``state`` ("running", "done", "failed", "stopped"), ``words``, ``share``, ``error``."""

    def __init__(self, scene, folder: str, square, photo: bool, on_done=None):
        from . import maker_water
        self.scene_uid, self.photo, self.on_done = scene.session_uid, photo, on_done
        self.state, self.words, self.share, self.error = "running", WORDS["read"], 0.0, ""
        self.land, self.credit, self.damaged = None, [], False
        self._folder, self._square = folder, square
        self._edge, self._sea = border(scene), maker_water.sea_level(scene)
        self._stop, self._end = False, ""
        self._thread = threading.Thread(target=self._run, name="Fresing far land", daemon=True)

    @property
    def running(self) -> bool:
        return self.state == "running"

    def cancel(self) -> bool:
        if not self.running:
            return False
        self._stop, self.state, self.words = True, "stopped", "Stopped"
        return True

    def _say(self, key, share) -> None:
        self.words, self.share = WORDS.get(key, self.words), share

    def _run(self) -> None:
        from ..core import place_store
        end = "failed"
        try:
            kept = place_store.far_of(self._folder, self._square)
            self.land = _work(kept, self.photo, self._edge, self._sea, lambda: self._stop, self._say)
            self.credit = kept.far_credits(self.land.photo)
            end = "ready"
        except L.Stopped:
            end = "stopped"
        except MemoryError:
            self.error = "There is not enough memory for the far land"
        except Exception as ex:  # noqa: BLE001 – said in words, the console has the rest
            self.error, self.damaged = sentence(ex), isinstance(ex, (L.DamagedError, place_store.PlaceStoreError))
        self._end = end

    def finish(self) -> None:
        """The main thread's part."""
        if not self.running or not self._end:
            return
        scene = next((s for s in bpy.data.scenes if s.session_uid == self.scene_uid), None)
        if self._end != "ready" or scene is None:
            self.state = self._end if self._end != "ready" else "stopped"
            return
        from . import compat, maker_workshop
        if maker_workshop.locked(scene) or compat.blocked(scene):
            self.state, self.error = "failed", "Stopped: nothing in this project can be changed now"
            return
        try:
            put(scene, self.land, self.credit)
            self.state, self.words, self.share = "done", "Done", 1.0
        except Exception as ex:  # noqa: BLE001
            self.state, self.error = "failed", sentence(ex)
        self.land = None
        if self.state == "done" and not bpy.app.background:
            from . import ops_panels
            ops_panels.undo_step("The far land")
        if self.state == "done" and self.on_done:
            self.on_done(self)


def sentence(ex) -> str:
    from ..core import geotiff, place_store
    if isinstance(ex, (L.FarError, geotiff.HeightFileError, place_store.PlaceStoreError)):
        return str(ex)
    traceback.print_exception(ex)
    return f"The far land could not be made ({type(ex).__name__}: {ex}). Nothing in the project changed"


def job() -> Job | None:
    return _JOB[0]


def busy() -> bool:
    return _JOB[0] is not None and _JOB[0].running


def start(scene, photo: bool = False, on_done=None) -> Job:
    """Made from what was kept, in the background; ``FarError`` in words when it may not start."""
    from . import compat, make_place, maker_workshop
    from . import place_fetch as F
    if busy() or make_place.busy():
        raise L.FarError("A place is being made already: wait for it or press Cancel")
    if why := compat.blocked(scene):
        raise L.FarError(why)
    if maker_workshop.locked(scene):
        raise L.FarError("This is the Client view: nothing in the project can be changed")
    if not make_place.stands(scene):
        raise L.FarError("Make the place first")
    said, folder = F.said(scene), F.folder(scene)
    if not said or not folder:
        raise L.FarError(F.missing_words(scene) or "Get the map first")
    if said["square"].to_data() != make_place.made(scene).get("square"):
        raise L.FarError("The place that stands is another square than the one that was fetched: make it again first")
    j = _JOB[0] = Job(scene, folder, said["square"], photo, on_done)
    j._thread.start()
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=0.1)
    return j


def make_now(scene, photo: bool = False) -> Job:
    j = start(scene, photo)
    j._thread.join()
    j.finish()
    if j.state != "done":
        raise L.FarError(j.error or "Stopped: nothing was changed")
    return j


def tick():
    from . import make_place
    j = _JOB[0]
    if j is None:
        return None
    j.finish()
    make_place.redraw()
    return 0.1 if j.running else None


def cancel() -> bool:
    return _JOB[0] is not None and _JOB[0].cancel()


# ------------------------------------------------------------------------------------------------------------- hooks

def _hooks():
    from . import ops_maker_terrain
    return ((MT.AFTER_UPDATE, refresh), (ops_maker_terrain.STROKE_END, refresh), (MT.BEFORE_REMOVE, _gone))


@bpy.app.handlers.persistent
def _on_load(*_args) -> None:
    cancel()
    _TRIED.clear()
    _JOB[0] = None


def register() -> None:
    for lst, fn in _hooks():
        if fn not in lst:
            lst.append(fn)
    if _on_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_on_load)


def unregister() -> None:
    cancel()
    for lst, fn in _hooks():
        while fn in lst:
            lst.remove(fn)
    while _on_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_on_load)
