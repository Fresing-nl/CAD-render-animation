"""What stands round the machine on the web 3D page (task 0852n): the quay with its ship (with the Sea tick, as the vessel
deck), and by a tick each – all off at the start – the ground, the hall, people and props.

``sources`` finds the objects of each (cheap: the panel asks it at every redraw through ``web3d._kept``), ``estimate``
says what each tick adds, ``left_out`` what stays behind and why, ``Around`` makes the export's own light copies:

* a floor or ground wider than ``core.WIDE_M`` gets ONE picture from above (``core.sheet_uv``) baked from its own look –
  a look of blended grounds has no plain numbers, and 20 cm tiles over 6 km show as a pattern;
* plants stand in their far form, all of a layer in one mesh, the nearest first while the limit lasts;
* everything else goes as it is, with its own looks.

Nothing of the project is changed: the copies are gone after ``close``. On the page these parts carry ``fr_ar`` ("cut" =
left out where it stands between the camera and the machine, "ground" = casts no shadow, "still"): fr_page.js, the lines "[around]"."""

from __future__ import annotations

import os
import zlib

import bpy
import numpy as np

from ..core import surroundings as S
from ..core import web3d_around as core
from ..core.words import plural

NAME = "FR web around"
FAR = 3                              # the plants' far form (``maker_scatter`` sources: detailed, light, view, far)
QUIET = ("photo_dome", "photo_ground", "sea", "root")
GROUND_KIND = "GROUND"
FALL_TRIS = {"rock": 15000, "water": 30000}      # a fall on the page (one 2 m fall in the app is 420,000: over the page's limit)


def _sur():
    from . import surroundings
    return surroundings


def _tris(me) -> int:
    return max(len(me.loops) - 2 * len(me.polygons), 0)


def _fall_tris(ob) -> int:
    from . import maker_falls
    return min(_tris(ob.data), FALL_TRIS.get(str(ob[maker_falls.TAG]).rsplit("/", 1)[1], 10 ** 9))


def _shown(ob) -> bool:
    from . import web3d
    return ob.type == "MESH" and ob.data is not None and not ob.hide_render and web3d._visible(ob)


def _root_kind() -> str:
    root = _sur().root_object()
    return str(root.get("fr_kind", "")) if root is not None else ""


def _background(scene) -> list:
    """The shown objects of the project's background, without the sea and a photo's dome."""
    sur = _sur()
    return [ob for ob in sur._objects(scene) if ob.get(sur.TAG) not in QUIET and _shown(ob) and len(ob.data.polygons)]


def _on_page(scene) -> set:
    """What goes along anyway (a workshop's parts of the maker, a crane's gear)."""
    from . import web3d
    return {ob.name for fn in web3d.hooks("WEB_PARTS") for ob in fn(scene)}


def _people(scene) -> list:
    from . import people, tc_person
    sur = _sur()
    out = [ob for ob in sur.props(scene) if _shown(ob)]
    for ob in scene.objects:
        if (tc_person.TAG in ob or people.ITEM_TAG in ob) and ob not in out and _shown(ob) and len(ob.data.polygons):
            out.append(ob)
    return out


def quay(scene, ch: dict | None) -> list:
    """The quayside's own objects (the quay, the land behind it, the ship) on a page that shows the sea."""
    return _background(scene) if ch and ch.get("sea") and _root_kind() == "QUAY" else []


def sources(scene) -> dict:
    """{"ground": {"objects", "terrain", "roads", "water", "falls", "plants"}, "hall": [...], "people": [...]} as the project has
    them shown now. Plants: [(layer, object)]."""
    from . import maker_extras, maker_falls, maker_roads, maker_scatter, maker_terrain, maker_things, maker_water
    kind = _root_kind()
    back = _background(scene) if kind else []
    have = _on_page(scene) if back else set()
    ground = {"objects": (back if kind == GROUND_KIND else [])
              + [ob for ob in maker_extras.objects(scene) + maker_things.for_web(scene) if _shown(ob) and len(ob.data.polygons)],
              "terrain": [ob for ob in maker_terrain.tiles(scene) if _shown(ob)],
              "roads": [ob for ob in maker_roads.ribbons(scene) if _shown(ob) and len(ob.data.polygons)],
              "water": [ob for ob in maker_water.objects(scene).values() if _shown(ob) and len(ob.data.polygons)],
              "falls": [ob for (_c, part), ob in maker_falls.objects(scene).items()              # task 0850b
                        if part not in maker_falls.PLAYED and _shown(ob) and len(ob.data.polygons)],
              "plants": []}
    obs = maker_scatter.layer_objects(scene)
    if obs and maker_scatter.live(scene) is not None:
        ground["plants"] = [(ly, obs[ly.id]) for ly in maker_scatter.layers(scene) if ly.id in obs and _shown(obs[ly.id])]
    hall = [] if kind in ("", GROUND_KIND) + S.SEA_KINDS else [ob for ob in back if ob.name not in have]
    return {"ground": ground, "hall": hall, "people": _people(scene)}


def has(src: dict, tick: str) -> bool:
    v = src[tick]
    return any(v.values()) if isinstance(v, dict) else bool(v)


def ticked(scene) -> tuple:
    """The ticks that are on for a page with surroundings."""
    w = scene.fresing.web3d
    return tuple(t for t in core.TICKS if getattr(w, "env_" + t)) if w.env_mode == "PROJECT" else ()


# ------------------------------------------------------------------------------------------- before Export

def _looks(obs) -> int:
    return len({sl.material.name for ob in obs for sl in ob.material_slots if sl.material is not None})


def _wide(ob) -> bool:
    return max(ob.dimensions) > core.WIDE_M


def _is_floor(ob) -> bool:
    return ob.get(_sur().TAG) == "floor" and _wide(ob)


def _plant_count(scene, plants) -> int:
    from ..core import scatter as SC
    from . import maker_scatter
    n = 0
    sc = maker_scatter.live(scene)
    for ly, ob in plants:
        if not SC.KINDS[ly.kind].dense and sc is not None:
            n += sc.count(ly.id) * 900                 # (a far tree ~1,300 triangles, a bush or stone less)
    return min(n, core.PLANT_TRIANGLES)


def cost_of(scene, src: dict, tick: str) -> dict:
    """What ``tick`` would add to the page, worked out from what is there: {"bytes", "seconds"}."""
    size = int(scene.fresing.web3d.texture_size)
    if tick != "ground":
        obs = src[tick]
        floors = sum(1 for ob in obs if _is_floor(ob))
        return core.cost(sum(_tris(ob.data) for ob in obs), _looks([ob for ob in obs if not _is_floor(ob)]), floors, size)
    g = src["ground"]
    plain = [ob for ob in g["objects"] if not _is_floor(ob)] + g["water"] + g["falls"]
    tiles = len(g["terrain"])
    tris = sum(_tris(ob.data) for ob in g["objects"] + g["water"] + g["roads"]) + _tile_step(tiles)[1] * tiles \
        + sum(_fall_tris(ob) for ob in g["falls"])
    sheets = sum(1 for ob in g["objects"] if _is_floor(ob)) + bool(tiles) + bool(g["roads"])
    plants = _plant_count(scene, g["plants"])
    return core.cost(tris + plants, _looks(plain) + (6 if plants else 0), sheets, size)


def estimate(scene) -> dict:
    """{tick: {"bytes", "seconds"} or None when the project has nothing of it}, kept while nothing changes."""
    from . import web3d

    def work():
        src = sources(scene)
        return {t: cost_of(scene, src, t) if has(src, t) else None for t in core.TICKS}
    return web3d._kept(scene, "around", (scene.fresing.web3d.texture_size,), work)


def seconds(scene, sea: bool, ticks) -> float:
    """What stands round the machine adds to an export's work, in seconds: the ticks, and the quay with its ship."""
    from . import web3d
    est = estimate(scene)

    def work():
        obs = quay(scene, {"sea": True})
        return core.cost(sum(_tris(ob.data) for ob in obs), _looks([ob for ob in obs if not _is_floor(ob)]),
                         sum(1 for ob in obs if _is_floor(ob)), int(scene.fresing.web3d.texture_size))["seconds"]
    own = web3d._kept(scene, "around_quay", (scene.fresing.web3d.texture_size,), work) if sea else 0.0
    return own + sum(est[t]["seconds"] for t in ticks if est[t] is not None)


NAMES = {"ground": "the ground", "hall": "the hall", "people": "people and props"}


def left_out(scene) -> list:
    """What the project shows that the page will not have with the ticks as they are, in words – said before Export."""
    w = scene.fresing.web3d
    if w.env_mode != "PROJECT":
        return []
    est, on = estimate(scene), ticked(scene)
    out = [f"{NAMES[t]} (tick {t.capitalize() if t != 'people' else 'People and props'})"
           for t in core.TICKS if est[t] is not None and t not in on]
    if _root_kind() == "QUAY" and not w.env_sea:
        out.append("the quay and the ship (tick Sea)")
    if "ground" in on and _has_grass(scene):
        out.append("the grass")
    if "ground" in on and _has_falls(scene):
        out.append("the falling drops and mist of the river's drops (their water stands still)")
    return out


def _has_falls(scene) -> bool:
    from . import maker_falls
    return any(part == "water" and _shown(ob) for (_c, part), ob in maker_falls.objects(scene).items())


def _has_grass(scene) -> bool:
    from ..core import scatter as SC
    from . import maker_scatter
    return any(SC.KINDS[ly.kind].dense for ly in maker_scatter.layers(scene))


# ------------------------------------------------------------------------------------------- the export's own copies

def _tile_step(tiles: int) -> tuple[int, int]:
    """(take every n-th point of a terrain tile, its triangles): a big terrain goes at 1 m instead of 0.5 m."""
    return (1, 8192) if tiles <= 16 else (2, 2048) if tiles <= 64 else (4, 512)


def _world(ob, co: np.ndarray) -> np.ndarray:
    m = np.array(ob.matrix_world, np.float64)
    return co @ m[:3, :3].T + m[:3, 3]


def _points(me) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(np.float64)


def _mesh(co: np.ndarray, faces: np.ndarray, mats: list, slot=None, smooth: bool = True):
    """A mesh of triangles (or quads) in world metres."""
    me = bpy.data.meshes.new(NAME)
    n, k = faces.shape
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(n * k)
    me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * k, k, dtype=np.int32))
    if slot is not None:
        me.polygons.foreach_set("material_index", np.asarray(slot, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(n, smooth))
    for m in mats:
        me.materials.append(m)
    me.update(calc_edges=True)
    return me


def _triangles(me) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(points, triangles, slot per triangle) of a mesh."""
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tri, mi = np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    me.loop_triangles.foreach_get("material_index", mi)
    return _points(me), tri.reshape(-1, 3), mi


def turns(up: np.ndarray, yaw: np.ndarray) -> np.ndarray:
    """(n, 3, 3): the up axis laid along ``up`` the shortest way, after a turn by ``yaw`` – as "FR scatter" does."""
    u = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    x, y, z = u.T
    k = 1.0 / np.maximum(1.0 + z, 1e-6)
    lean = np.stack([np.stack([1 - x * x * k, -x * y * k, x], 1), np.stack([-x * y * k, 1 - y * y * k, y], 1),
                     np.stack([-x, -y, z], 1)], 1)
    c, s, o = np.cos(yaw), np.sin(yaw), np.zeros(len(yaw))
    spin = np.stack([np.stack([c, -s, o], 1), np.stack([s, c, o], 1), np.stack([o, o, o + 1], 1)], 1)
    return lean @ spin


def shines(mat) -> bool:
    """The look is light itself (a stand's light ceiling, its backdrop): it has no colour that light falls on."""
    from . import web3d
    return mat is not None and mat.node_tree is not None and web3d.principled(mat) is None \
        and any(nd.type == "EMISSION" for nd in mat.node_tree.nodes) \
        and not any(nd.type == "BSDF_DIFFUSE" for nd in mat.node_tree.nodes)


def _copy_props(src, ob) -> None:
    """What the looks read from the object they lie on."""
    for key, v in src.items():
        if isinstance(v, (int, float)) or hasattr(v, "to_list") and len(v) <= 16:
            ob[key] = v


def _set_materials(me, mats: list) -> None:
    """``mats`` in the slots of ``me`` (``materials.clear`` would put every face on the first)."""
    while len(me.materials) < len(mats):
        me.materials.append(None)
    for i, m in enumerate(mats):
        me.materials[i] = m


def reads_shape(mat) -> bool:
    """A flat tile cannot show the look: it reads numbers of the shape it lies on (a leaf's own green, the ship's own
    paint) or has no plain colour at all (woods far off)."""
    def tree(nt, done):
        if nt is None or nt.name in done:
            return False
        done.add(nt.name)
        for nd in nt.nodes:
            if nd.type == "ATTRIBUTE" and nd.attribute_type == "GEOMETRY" or nd.type == "VERTEX_COLOR":
                return True
            if nd.type == "GROUP" and tree(nd.node_tree, done):
                return True
        return False
    if mat is None or mat.node_tree is None:
        return False
    from . import outdoor_looks, web3d
    return web3d.principled(mat) is None or mat.get("fr_env") in outdoor_looks.SHIP_COATS or tree(mat.node_tree, set())


class Around:
    """The surroundings of one export: ``items`` = [(object, "cut" | "ground" | "still")], ``people`` go as parts."""

    def __init__(self, scene, ch: dict, centre, size: float):
        self.scene, self.ch = scene, ch
        self.on = tuple(ch.get("around") or ())
        self.centre, self.size = np.asarray(centre, np.float64), float(size)
        self.items: list = []
        self.people: list = []
        self.floor = False                   # something stands under the machine: no floor of the page's own
        self.ids: list = []
        self.block: dict = {}
        self.bytes = 0
        self.far = 0                         # things the limit left out
        self.plants = (0, 0)                 # (on the page, in the project)
        self.src = sources(scene) if self.on else None
        self.quay = quay(scene, ch)
        if self.src is not None and "people" in self.on:
            self.people = self._near(list(self.src["people"]), core.LIMIT_TRIANGLES)

    def __bool__(self) -> bool:
        return bool(self.items or self.people or self.quay or self.on)

    def _cut(self, obs):
        """Bake the made edge into page copies. Never downsample a cut tile as a square."""
        from . import place_outline
        if not any(place_outline.MOD in ob.modifiers for ob in obs):
            return obs
        dg = bpy.context.evaluated_depsgraph_get()
        result = []
        for ob in obs:
            if place_outline.MOD in ob.modifiers:
                ev = ob.evaluated_get(dg)
                if not len(ev.data.polygons):
                    continue
                new = self._object(bpy.data.meshes.new_from_object(ev, depsgraph=dg))
                new.matrix_world = ob.matrix_world
                _copy_props(ob, new)
                # The evaluated vertices no longer have grid ordering.
                if "fr_terrain_tile" in new:
                    del new["fr_terrain_tile"]
                ob = new
            result.append(ob)
        return result

    def steps(self):
        """Makes the copies; yields a line of text before each slow piece."""
        plain, floors = [], []
        for ob in self.quay + (self.src["hall"] if self.src and "hall" in self.on else []):
            (floors if _is_floor(ob) else plain).append(ob)
        terrain = roads = ()
        if self.src and "ground" in self.on:
            g = self.src["ground"]
            for ob in self._cut(g["objects"]):
                (floors if _is_floor(ob) else plain).append(ob)
            plain += self._cut(g["water"])
            if g["falls"]:
                yield "Taking a still of the falling water"
                plain += self._falls(g["falls"])
            terrain, roads = self._cut(g["terrain"]), self._cut(g["roads"])
        role = _sur().TAG
        self.room = core.LIMIT_TRIANGLES - sum(_tris(ob.data) for ob in [*floors, *roads, *self.people]) \
            - len(terrain) * _tile_step(len(terrain))[1]
        plain = self._near(plain, self.room)
        self.room -= sum(_tris(ob.data) for ob in plain)
        own = [ob for ob in plain if any(reads_shape(sl.material) for sl in ob.material_slots)]
        if own:
            yield "Reading the colours of the trees"
            made = self._own_colours(own, [[sl.material for sl in ob.material_slots] for ob in own])
            for ob, mats in zip(own, made):
                me = ob.data.copy()
                _set_materials(me, mats)
                new = self._object(me)
                new.matrix_world = ob.matrix_world
                _copy_props(ob, new)
                new[role] = ob.get(role, "")
                plain[plain.index(ob)] = new
        self.items += [(ob, self._part(ob)) for ob in plain]
        self.floor = bool(floors or terrain or any(ob.get(role) == "floor" for ob in plain))
        for ob in floors:
            yield "Baking the ground's picture"
            self.items.append((self._sheet([ob]), "ground"))
        if terrain:
            yield "Baking the terrain's picture"
            self.items.append((self._sheet(terrain, _tile_step(len(terrain))[0]), "ground"))
        if roads:
            yield "Baking the roads' picture"
            self.items.append((self._sheet(roads, lift=0.02 if _tile_step(len(terrain))[0] > 1 else 0.0), "ground"))
        if self.src and "ground" in self.on and self.src["ground"]["plants"]:
            yield "Placing the plants"
            self.items += [(ob, "still") for ob in self._plants(self.src["ground"]["plants"])]

    def _falls(self, obs: list) -> list:
        """Waterfalls, weirs and rapids as they are at the project's frame (task 0850b): rock, wall and gate as they stand,
        the water's shape at that moment in four looks – the river's own, water with a little and with
        much air in it, foam. Its drops and mist are left out: they only are something while they move. Rock and water in at most ``FALL_TRIS`` triangles."""
        from . import maker_falls, maker_water
        rivers = maker_water.objects(self.scene)
        of = {p.choice.id: rivers.get(p.fall.river) for p in maker_falls.places(self.scene) if p.choice is not None}
        dg = bpy.context.evaluated_depsgraph_get()
        out, whiter = [], []
        for ob in obs:
            cid, part = str(ob[maker_falls.TAG]).rsplit("/", 1)
            river = of.get(cid)
            if part != "water" or river is None or not len(river.data.materials):
                out.append(self._lighter(ob, _fall_tris(ob)))
                continue
            if not whiter:
                whiter = [self._plain_material(c) for c in ((0.09, 0.125, 0.115), (0.24, 0.31, 0.29), (0.78, 0.81, 0.82))]
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
            new = self._object(me)
            new.matrix_world = ob.matrix_world
            n = np.zeros(len(me.vertices) * 3, np.float32)
            at = me.attributes.get("fr_fall_a")
            if at is not None:
                at.data.foreach_get("vector", n)
            f, corner = np.empty(len(me.polygons), np.int32), np.empty(len(me.loops), np.int32)
            me.polygons.foreach_get("loop_start", f)
            me.loops.foreach_get("vertex_index", corner)
            white = np.add.reduceat(n[1::3][corner], f) / np.diff(np.append(f, len(corner))) if len(f) else np.empty(0)
            _set_materials(me, [river.data.materials[0], *whiter])
            me.polygons.foreach_set("material_index", np.digitize(white, (0.15, 0.30, 0.48)).astype(np.int32))
            me.update()
            out.append(self._lighter(new, _fall_tris(ob)))
        return out

    def _lighter(self, ob, most: int):
        """``ob``, or a copy of it with at most about ``most`` triangles."""
        n = _tris(ob.data)
        if n <= most:
            return ob
        tmp = self._object(ob.data)                         # (its mesh stays the project's: only the object is ours)
        self.ids.pop()
        tmp.matrix_world = ob.matrix_world
        m = tmp.modifiers.new("lighter", "DECIMATE")
        m.ratio = most / n
        self.scene.collection.objects.link(tmp)
        try:
            dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
        finally:
            self.scene.collection.objects.unlink(tmp)
        new = self._object(me)
        new.matrix_world = ob.matrix_world
        return new

    def _near(self, obs: list, budget: int) -> list:
        """The things of ``obs`` the page has room for, the nearest first."""
        at = np.array([ob.matrix_world.translation[:2] for ob in obs], float).reshape(-1, 2) - self.centre[:2]
        keep = core.take(np.hypot(*at.T), np.array([_tris(ob.data) for ob in obs], int), max(budget, 0))
        self.far += int((~keep).sum())
        return [ob for ob, k in zip(obs, keep) if k]

    @staticmethod
    def _part(ob) -> str:
        """"cut": the app leaves it out where it stands between the camera and the machine (halls); "still": it casts
        the sun's shadow."""
        if _root_kind() in ("", GROUND_KIND) + S.SEA_KINDS:
            return "still"
        return "cut" if float(ob.get("fr_cut_r", 0.0)) > 0.0 else "ground"

    def _object(self, me):
        ob = bpy.data.objects.new(NAME, me)
        self.ids += [ob, me]
        return ob

    # -- one picture for a wide ground
    def _sheet(self, obs: list, step: int = 1, lift: float = 0.0):
        """``obs`` as one object with one picture from above, baked from their own looks."""
        from . import web3d
        pts = [_world(ob, _points(ob.data)) for ob in obs]
        reach = max(float(np.hypot(*(p[:, :2] - self.centre[:2]).T).max()) for p in pts)
        px = core.SHEET_PX
        baker = web3d.Baker(self.scene)
        try:
            img = baker._image(px, px)
            for k, (ob, p) in enumerate(zip(obs, pts)):
                me = ob.data.copy()
                baker.ids.append(me)
                vert = np.empty(len(me.loops), np.int32)
                me.loops.foreach_get("vertex_index", vert)
                while len(me.uv_layers) > 7:
                    me.uv_layers.remove(me.uv_layers[-1])
                render = next((u.name for u in me.uv_layers if u.active_render), "")
                uv = me.uv_layers.new(name="FR sheet")
                uv.data.foreach_set("uv", core.sheet_uv(p, self.centre, reach)[vert].astype(np.float32).ravel())
                me.uv_layers.active = uv
                if render:
                    me.uv_layers[render].active_render = True
                mats = [self._sheet_material(baker, sl.material, img) for sl in ob.material_slots] or \
                    [self._sheet_material(baker, None, img)]
                _set_materials(me, mats)
                bob = baker._object(me)
                _copy_props(ob, bob)
                bob.matrix_world = ob.matrix_world
                self._bake(baker, bob, clear=k == 0)
                baker.scene.collection.objects.unlink(bob)
            a = np.empty(px * px * 4, np.float32)
            img.pixels.foreach_get(a)
        finally:
            baker.close()
        mat = self._picture_material(a.reshape(px, px, 4), px)
        co, faces, n = [], [], 0
        for ob, p in zip(obs, pts):
            side = int(round(len(p) ** 0.5))
            if step > 1 and "fr_terrain_tile" in ob and side * side == len(p) and (side - 1) % step == 0:
                p = p.reshape(side, side, 3)[::step, ::step].reshape(-1, 3)
                m = (side - 1) // step + 1
                i = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)).ravel()
                f = np.stack([i, i + 1, i + m + 1, i + m], 1)
                f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
                a_, b_, c_ = p[f[0]]
                if np.cross(b_ - a_, c_ - a_)[2] < 0:
                    f = f[:, ::-1]
            else:
                f = _triangles(ob.data)[1]
            co.append(p + (0.0, 0.0, lift))
            faces.append(f + n)
            n += len(p)
        co, f = np.concatenate(co), np.concatenate(faces)
        me = _mesh(co, f, [mat], smooth=len(obs) > 1)
        uv = me.uv_layers.new(name="FR sheet")
        uv.data.foreach_set("uv", core.sheet_uv(co, self.centre, reach)[f.ravel()].astype(np.float32).ravel())
        me.uv_layers.active = uv
        return self._object(me)

    @staticmethod
    def _sheet_material(baker, mat, img):
        """A copy of a look that writes its colour into ``img`` (a bare metal shows its colour too, not black)."""
        m = mat.copy() if mat is not None else bpy.data.materials.new(NAME)
        baker.ids.append(m)
        if m.node_tree is None:
            m.use_nodes = True
        nt = m.node_tree
        for b in [nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"]:
            sock = b.inputs["Metallic"]
            for ln in list(sock.links):
                nt.links.remove(ln)
            sock.default_value = 0.0
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
        return m

    @staticmethod
    def _bake(baker, ob, clear: bool, target: str = "IMAGE_TEXTURES", kind: str = "DIFFUSE") -> None:
        from . import handlers
        sc = baker.scene
        vl = sc.view_layers[0]
        for o in sc.objects:
            o.select_set(o is ob, view_layer=vl)
        vl.objects.active = ob
        with handlers.pause_live(), bpy.context.temp_override(
                scene=sc, view_layer=vl, active_object=ob, object=ob, selected_objects=[ob],
                selected_editable_objects=[ob]):
            res = bpy.ops.object.bake(type=kind, pass_filter={"COLOR"}, margin=4 if clear else 2,
                                      margin_type="EXTEND", use_clear=clear, target=target)
        if res != {"FINISHED"}:
            raise RuntimeError(f"baking the ground's picture failed ({res})")

    def _picture_material(self, a: np.ndarray, px: int):
        """The baked colours as an ordinary picture on the ground's own UVs (``web3d.Look.file_image``)."""
        from ..core import web3d as W
        full = a[..., 3] > 0.5
        rgb = a[..., :3].copy()
        rgb[~full] = rgb[full].mean(axis=0) if full.any() else 0.3
        img = bpy.data.images.new(NAME, px, px, alpha=False)
        self.ids.append(img)
        img.pixels.foreach_set(np.concatenate([W.linear_to_srgb(np.clip(rgb, 0.0, 1.0)), np.ones((px, px, 1))],
                                              axis=2).astype(np.float32).ravel())
        mat = bpy.data.materials.new(NAME)
        self.ids.append(mat)
        mat.use_nodes = True
        mat["fr_file_material"] = 1
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.92
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mat.node_tree.links.new(tex.outputs["Color"], b.inputs["Base Color"])
        return mat

    # -- looks that read their shape's own numbers
    def _own_colours(self, obs: list, slots: list) -> list:
        """The slots of each object with every look of ``reads_shape`` in its middle colour on these objects: read from
        the shapes themselves (a bake to their corners), one plain look each."""
        from . import web3d
        total: dict = {}
        baker = web3d.Baker(self.scene)
        try:
            for src, mats in zip(obs, slots):
                if not any(reads_shape(m) for m in mats):
                    continue
                me = src.data.copy()
                baker.ids.append(me)
                img = baker._image(4, 4)
                _set_materials(me, [self._sheet_material(baker, m, img) for m in mats])
                a = me.color_attributes.new(name="FR own colour", type="FLOAT_COLOR", domain="CORNER")
                me.color_attributes.active_color = a
                ob = baker._object(me)
                _copy_props(src, ob)
                ob.matrix_world = src.matrix_world
                cols = {}
                for kind in {shines(m) for m in mats if reads_shape(m)}:
                    self._bake(baker, ob, clear=True, target="VERTEX_COLORS", kind="EMIT" if kind else "DIFFUSE")
                    col = np.empty(len(me.loops) * 4, np.float32)
                    me.color_attributes["FR own colour"].data.foreach_get("color", col)
                    cols[kind] = col.reshape(-1, 4)[:, :3]
                area, mi, n = (np.empty(len(me.polygons), t) for t in (np.float32, np.int32, np.int32))
                me.polygons.foreach_get("area", area)
                me.polygons.foreach_get("material_index", mi)
                me.polygons.foreach_get("loop_total", n)
                w = np.repeat(area / np.maximum(n, 1), n)
                at = np.repeat(mi, n)
                for i, m in enumerate(mats):
                    if reads_shape(m) and w[at == i].sum() > 0:
                        col = cols[shines(m)]
                        c = total.setdefault(m.name, [np.zeros(3), 0.0, shines(m)])
                        c[0] += (col[at == i] * w[at == i, None]).sum(axis=0)
                        c[1] += float(w[at == i].sum())
                baker.scene.collection.objects.unlink(ob)
        finally:
            baker.close()
        made = {name: self._plain_material(c / a, glow) for name, (c, a, glow) in total.items()}
        return [[made.get(m.name, m) if m is not None else None for m in mats] for mats in slots]

    def _plain_material(self, colour, glow: bool = False):
        mat = bpy.data.materials.new(NAME)
        self.ids.append(mat)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        rgba = (*(float(np.clip(v, 0.0, 1.0)) for v in colour), 1.0)
        b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0) if glow else rgba
        if glow:
            b.inputs["Emission Color"].default_value = rgba
            b.inputs["Emission Strength"].default_value = 1.0
        b.inputs["Roughness"].default_value = 0.8
        return mat

    # -- plants
    def _plants(self, layers: list) -> list:
        """Every plant that fits the limit in its far form, one mesh per layer."""
        from ..core import scatter as SC
        from . import maker_scatter as MS
        live = MS.live(self.scene)
        rows, dist, tris, shapes = [], [], [], {}
        for k, (ly, ob) in enumerate(layers):
            if SC.KINDS[ly.kind].dense:
                continue
            mod = next((m for m in ob.modifiers if m.type == "NODES" and MS.get_input(m, "Far shapes") is not None), None)
            col = MS.get_input(mod, "Far shapes")
            if col is None or not len(col.objects):
                continue
            far = sorted(col.objects, key=lambda o: o.name)
            looks = self._own_colours(far, [[sl.material for sl in o.material_slots] for o in far])
            made = [(_triangles(o.data), mats) for o, mats in zip(far, looks)]
            p = live.layer_points(ly.id)
            if not len(p["x"]):
                continue
            shapes[k] = (made, p, ob)
            n = np.array([len(m[0][1]) for m in made])
            var = np.asarray(p["var"], int) % len(made)
            rows.append(np.stack([np.full(len(var), k), np.arange(len(var)), var], 1))
            dist.append(np.hypot(p["x"] - self.centre[0], p["y"] - self.centre[1]))
            tris.append(n[var])
        if not rows:
            return []
        rows, dist, tris = np.concatenate(rows), np.concatenate(dist), np.concatenate(tris)
        keep = core.take(dist, tris, max(min(core.PLANT_TRIANGLES, self.room), 0))
        self.plants = (int(keep.sum()), len(keep))
        out = []
        for k, (made, p, ob) in shapes.items():
            mine = rows[keep & (rows[:, 0] == k)]
            if not len(mine):
                continue
            co, tri, slot, mats, n = [], [], [], [], 0
            for v, ((pts, f, mi), own) in enumerate(made):
                i = mine[mine[:, 2] == v, 1]
                if not len(i) or not len(f):
                    continue
                up = np.stack([p["nx"][i], p["ny"][i], p["nz"][i]], 1).astype(np.float64)
                scale = np.asarray(p["scale"], np.float64)[i]
                wide = scale * np.asarray(p["wide"], np.float64)[i]
                local = pts[None] * np.stack([wide, np.abs(wide), scale], 1)[:, None]
                at = np.stack([p["x"][i], p["y"][i], p["z"][i]], 1)
                co.append((np.einsum("nij,nkj->nki", turns(up, np.asarray(p["yaw"], np.float64)[i]), local)
                           + at[:, None]).reshape(-1, 3))
                ff = f[None] + (np.arange(len(i)) * len(pts))[:, None, None] + n
                ff[wide < 0] = ff[wide < 0][:, :, ::-1]              # (a mirrored plant's faces turn over)
                tri.append(ff.reshape(-1, 3))
                slot.append(np.tile(mi + len(mats), len(i)))
                n += len(i) * len(pts)
                mats += own or [None]
            if co:
                me = _mesh(_world(ob, np.concatenate(co)), np.concatenate(tri), mats, np.concatenate(slot))
                out.append(self._object(me))
        return out

    # -- the page
    def read(self, job) -> None:
        """What the page needs of the copies, read before they are gone: ``block`` and ``bytes``."""
        names = {ob.name for ob, _how in self.items} | {ob.name for ob in self.people}
        self.block = self._block(job._bounds)
        self.bytes = page_bytes(job.gltf, [n for ob, n in job._nodes if ob.name in names])
        gone = {ob.name for ob in self.ids if isinstance(ob, bpy.types.Object)}
        job._nodes = [(ob, n) for ob, n in job._nodes if ob.name not in gone]

    def _block(self, bounds) -> dict:
        """The page's ``around``."""
        root = _sur().root_object()
        mn, mx = (np.asarray(b, float) for b in bounds)
        out = {"floor": bool(self.floor)}
        if any(kind == "cut" for _ob, kind in self.items):
            roofs = [float(ob.get("fr_roof", 0.0)) for ob, _k in self.items]
            z = float(root.matrix_world.translation.z) if root is not None else 0.0
            out["cut"] = {"c": [float(v) for v in (mn + mx) / 2], "r": float(np.linalg.norm(mx - mn) / 2),
                          "roof": max(roofs) + z if max(roofs) > 0 else None}
        return out

    def words(self) -> list:
        """What is on the page, for the result line."""
        out = ["the quay and the ship"] if self.quay else []
        if self.src:
            out += [NAMES[t] for t in self.on if has(self.src, t)]
        return out

    def notes(self) -> list:
        """What the limit left out."""
        got, all_ = self.plants
        out = [f"the furthest {plural(self.far, 'thing')} round the machine (the page's limit)"] if self.far else []
        return out + ([f"the furthest {all_ - got} of {all_} plants (the page's limit)"] if got < all_ else [])

    def close(self) -> None:
        for idb in self.ids:
            try:
                if isinstance(idb, bpy.types.Object):
                    bpy.data.objects.remove(idb)
                elif isinstance(idb, bpy.types.Mesh):
                    bpy.data.meshes.remove(idb)
                elif isinstance(idb, bpy.types.Material):
                    bpy.data.materials.remove(idb)
                else:
                    bpy.data.images.remove(idb)
            except ReferenceError:
                pass
        self.ids = []


# ------------------------------------------------------------------------------------------- the time of an export

def times_path() -> str:
    folder = os.environ.get("FRESING_WEB3D_TIMES") or bpy.utils.user_resource("CONFIG", create=True)
    return os.path.join(folder, "fresing_web3d_times.json")


_TIMES: list = [None, None]          # [path, core.Times]


def light_kind(gpu: bool) -> str:
    return "light GPU" if gpu else "light CPU"


def rest_work(parts: int, looks: int, size: int, frames: int, around: float) -> float:
    """Seconds of an export's work apart from the light bake, worked out for the web machine: reading and writing the
    parts, baking their looks, the pass through the animation, and what the surroundings add (``cost``)."""
    return 3.0 + 0.004 * parts + core.LOOK_SECONDS * looks * (size / 1024.0) ** 2 \
        + frames * (0.004 + 4e-6 * parts) + around


def _time_slot(scene):
    """Use the export panel's normal scene/frame/visibility invalidation, plus the inputs to time_of."""
    from . import animation, web3d
    w = web3d.settings(scene)
    key = (scene.session_uid, w.texture_size, w.light, w.light_quality, w.light_texels,
           scene.cycles.device if hasattr(scene, "cycles") else "", w.env_mode, w.env_sea, ticked(scene),
           web3d.include_animation(scene), animation.has_keys(scene), scene.frame_start, scene.frame_end,
           tuple(times().ratio.items()))
    return web3d._kept(scene, "panel_time", key, dict)


def panel_time(scene):
    """Compute after drawing. A new file or settings change gets its own slot and timer."""
    slot = _time_slot(scene)
    if not slot:
        uid = scene.session_uid
        slot["pending"] = True
        bpy.app.timers.register(lambda: _finish_time(uid, slot), first_interval=0.1)
    return slot.get("value")


def _finish_time(uid, slot):
    scene = next((sc for sc in bpy.data.scenes if sc.session_uid == uid), None)
    if scene is None or not hasattr(scene, "fresing") or _time_slot(scene) is not slot:
        return                              # no stale result after an undo, edit or change of project
    slot["value"] = time_of(scene)
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                area.tag_redraw()


def time_of(scene) -> tuple[float, float, bool]:
    """(at least, at most, known) seconds the next export takes with the settings as they are."""
    from . import animation, web3d
    w = web3d.settings(scene)
    est = web3d.light_estimate(scene)
    moves = web3d.include_animation(scene) and animation.has_keys(scene)
    around = seconds(scene, w.env_mode == "PROJECT" and w.env_sea, ticked(scene))

    def count():
        obs = web3d._panel_targets(scene)
        return len(obs), _looks(obs)
    parts, looks = web3d._kept(scene, "around_parts", (), count)
    rest = rest_work(parts, looks, int(w.texture_size), scene.frame_end - scene.frame_start + 1 if moves else 0, around)
    return times().span({light_kind(est["gpu"]): est["seconds"], "rest": rest})


def light_time(scene, est: dict) -> tuple[float, float, bool]:
    """(at least, at most, known) seconds of the light bake ``est`` (``web3d.light_estimate``) on this PC."""
    return times().span({light_kind(est["gpu"]): est["seconds"]})


def words(est: dict) -> str:
    """The light bake's time in words: 'about 14 min' as this PC's last one went, else '2 – 20 min'."""
    return core.span_words(*light_time(None, est))


def bake_seconds(est: dict) -> float:
    """The bake's time for the "a long bake" question: as this PC's last one went, else as worked out."""
    lo, _hi, known = light_time(None, est)
    return lo if known else est["seconds"]


def note_times(light: dict | None, light_took: float, rest: float, rest_took: float) -> None:
    """An export from the window is done: how long its pieces took against what was worked out."""
    t = times()
    a = light is not None and t.note(light_kind(light["gpu"]), light["seconds"], light_took)
    if t.note("rest", rest, rest_took) or a:
        t.save()


def page_bytes(gltf, nodes: list) -> int:
    """The bytes of the page (packed, then written as text: a third more) that only ``nodes`` of the model need."""
    doc = gltf.doc
    mine = {c for n in nodes for c in [n, *doc["nodes"][n].get("children", ())]}      # (``place_mesh``'s own child)
    others = set(range(len(doc["nodes"]))) - mine

    def views(which) -> set:
        meshes = {doc["nodes"][n]["mesh"] for n in which if "mesh" in doc["nodes"][n]}
        prims = [p for m in meshes for p in doc["meshes"][m]["primitives"]]
        accs = {a for p in prims for a in [*p["attributes"].values(), p["indices"]]}
        found: set = set()

        def textures(d):
            for k, v in d.items():
                if isinstance(v, dict):
                    if k.endswith("Texture") and "index" in v:
                        found.add(v["index"])
                    textures(v)
        for m in {p.get("material", -1) for p in prims} - {-1}:
            textures(doc["materials"][m])
        from ..core import web3d as W
        return {doc["accessors"][a]["bufferView"] for a in accs} | \
            {doc["images"][W.texture_image(doc, t)]["bufferView"] for t in found}

    pack, total = zlib.compressobj(6), 0
    for v in sorted(views(mine) - views(others)):
        view = doc["bufferViews"][v]
        view = next(iter(view.get("extensions", {}).values()), view)
        total += len(pack.compress(memoryview(gltf._bin)[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]))
    return (total + len(pack.flush())) * 4 // 3


def times() -> core.Times:
    path = times_path()
    if _TIMES[0] != path or _TIMES[1] is None:
        _TIMES[:] = [path, core.Times(path)]
    return _TIMES[1]
