"""Plants and rocks on the terrain in the scene (task 0628b; design ``tasks/0628_prep/DESIGN.md`` "Blender", hand-over
note ``tasks/0628/SCATTER-API.md``). The numbers live in ``core/scatter.py``; this file draws them.

**Layers.** The collection "FR plants" (tag ``COLL_TAG`` = the layers as JSON, ``core/scatter.Scatter.to_data`` – the
user's choices, saved) holds one object per layer ("FR plants <name>", tag ``TAG`` = the layer id). Where a layer
grows is the terrain's channel ``s_<id>`` (painted with the terrain's own brush, saved in the terrain's store). The
plants themselves are **worked out**, never stored: the live ``Scatter`` (one per plants collection, ``_LIVE``) is made
from the JSON and the terrain on first use, and the terrain's ``AFTER_UPDATE`` hook (``on_tiles``) works out only the
tiles a stroke wrote and rewrites only the layers whose plants changed.

**A layer's object** is a mesh of points – one vertex per plant with ``fr_yaw``, ``fr_scale``, ``fr_var`` (INT) and
``fr_up`` – rewritten **in place** (``clear_geometry`` + ``vertices.add``: no new datablock after an undo step, 0682;
no relations change, 0498). Its Geometry Nodes modifier "FR scatter" (one shared group ``GROUP``) puts the layer's
shapes on the points:

* **culled to the scene camera** in renders – a point is kept when the thing round it (``Reach`` x its scale) can reach
  into the picture, or it stands within ``Ring`` m of the camera (shadows, reflections), and never beyond ``Far``;
  the detailed version within ``LOD`` m, the light one beyond. No camera: nothing is culled.
* **in the 3D view** every point shows the kind's **view shape** (at most 40 triangles: 100k trees still draw), unless
  "Full plants in the view" (``Full in view``) shows render's shapes there; "Cull in view" culls the view to the scene
  camera too. Both are inputs of every layer's modifier (``view_settings`` / ``set_view``): saved with the project.
* **Which version** (0818a): by the plant's size in the picture – its distance, its height (``fr_tall``), the lens and how
  many points wide the picture is (``Picture``, kept by ``update_picture``): detailed, light, far (≤ 1,500 triangles).
* **Regions** (0818a): with a region picked (``set_region``) a layer shows the plants of its mix
  (``core/plant_regions.mix``) – collections of their own (``mix_sources``), made on first use; each point's own width,
  mirror image, lean and age (``fr_wide``, ``fr_up``, ``fr_age``) make few shapes look like many.
* **Sources:** an app-made kind = four collections (detailed, light, view, far) of shape objects in the excluded
  collection "FR scatter sources" (made once per file, ``fr_scatter_shapes`` = ``SHAPES_VERSION``); a **picker prop**
  (0508's Props tab) = its own "FR lib …" collection (``asset_use.prop_collection``) instanced **as it is** – its
  ``fr_lib`` stamp stays on what renders, so the travel check (0512) lists it; its view shape is the kind's view shape
  scaled to the prop's size.

**Grass** (a dense kind) is no points: its object "FR plants <name>" carries the modifier "FR grass" (``GRASS_GROUP``)
that makes clumps from the terrain's tiles **near the camera only**: the tiles farther than ``Thin to`` are dropped as
instances before anything is made (a 1 km site realizes only the few tiles round the camera – DESIGN R3); each tile's
clumps are made on its own mesh (its own faces, its own numbers: a camera move never makes the grass shimmer), then
thinned with distance (``Thin from`` → ``Thin to``) by a number of the clump's own place, and culled to the picture.

**Saving – the project stays small**: ``save_pre`` empties every layer's points (after the terrain's), ``save_post``
writes them again from the live scatter (a save that never ends: the terrain's own safety timer calls the hook);
``load_post`` comes through the terrain's ``current`` → ``AFTER_UPDATE``: the layers are worked out once (0.3–0.5 s in
the worst project measured) and written. ``undo_post`` drops the live scatter: the next terrain read works it out
again. A layer whose JSON cannot be read (damaged, a newer app's) draws nothing and ``problem`` says why in words.
"""

from __future__ import annotations

import json
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import plant_regions as R
from ..core import plant_sets
from ..core import plant_shapes as P
from ..core import scatter as S
from ..core import scatter_cells as C
from . import live_made, maker_cleanup, maker_terrain

COLL = "FR plants"
COLL_TAG = "fr_scatter"            # on the collection: the layers (``Scatter.to_data``) as JSON – the user's choices
TAG = "fr_scatter_layer"           # on a layer's object: the layer id
SOURCES = "FR scatter sources"
SHAPES_TAG = "fr_scatter_shapes"   # on the sources' collection: the shapes' version (made again when older)
SHAPES_VERSION = 3                 # 2 = task 0814: real plants, more shapes; 3 = 0818a: the far version, 4 shapes a plant
LEAF_ATTR = "fr_leaf"              # on an app-made shape's faces: a leaf's own number 0 … 1 (its shade)
SHAPE_KEY = "fr_scatter_shape"   # on an app-made shape mesh: "kind:LOD:variant" (emptied on save, made again)
GROUP = "FR scatter"
GRASS_GROUP = "FR grass"
GRASS_CLUMPS = "FR grass clumps"
MOD = "FR scatter"
GRASS_MOD = "FR grass"
MIX_TAG = "fr_scatter_mix"         # on a collection of a region's shapes: which plants, which version (kept unique by it)
HEIGHTS: list = []                 # functions scene -> None or heights(x, y) in m (NaN: not known): a canopy height map
LODS = P.LODS                      # detailed, light, view, far
RING = 30.0                        # m round the camera kept in renders (shadows, reflections)
FAR = 2000.0                       # m: nothing beyond
GRASS_DENSITY = 40.0               # clumps per m² where the paint is 1 on full grass
THIN_FROM, THIN_TO = 15.0, 45.0    # m: grass thins out between these distances from the camera
REFILL_AFTER = 1.5                 # s: the safety timer of a save that never finished

TIMES: dict = {}                   # the last operations' times (s) – tests and the PC check read them
_LIVE: dict = {}                   # plants collection pointer -> (S.Scatter, the T.Terrain it was worked out on)
_REFUSED: dict = {}                # plants collection pointer -> (its JSON, the refusal in words)
_SEEN: dict = {}                   # plants collection pointer -> the terrain's version the points were made at
_PENDING: set = set()              # scene names whose layers could not be written (a draw): the timer writes them

# material name -> (what it is, its colour, a second colour its leaves / streaks go to) – linear, as real leaves reflect
MATS = {"bark": ("bark", (0.085, 0.066, 0.048), (0.19, 0.165, 0.13)),
        "bark_red": ("bark", (0.115, 0.045, 0.032), (0.16, 0.10, 0.055)),
        "bark_birch": ("birch", (0.60, 0.57, 0.52), (0.035, 0.030, 0.027)),
        "bark_pine": ("bark", (0.14, 0.085, 0.055), (0.34, 0.155, 0.070)),
        "leaf_oak": ("leaf", (0.051, 0.120, 0.020), (0.095, 0.182, 0.029)),
        "leaf_birch": ("leaf", (0.079, 0.169, 0.028), (0.143, 0.243, 0.038)),
        "leaf_alder": ("leaf", (0.040, 0.105, 0.023), (0.074, 0.160, 0.029)),
        "leaf_hawthorn": ("leaf", (0.046, 0.115, 0.019), (0.097, 0.192, 0.031)),
        "leaf_dogwood": ("leaf", (0.067, 0.151, 0.026), (0.123, 0.220, 0.037)),
        "leaf_willow": ("leaf", (0.084, 0.151, 0.049), (0.138, 0.215, 0.077)),
        "needles_spruce": ("needle", (0.028, 0.072, 0.026), (0.054, 0.118, 0.035)),
        "needles_pine": ("needle", (0.044, 0.095, 0.042), (0.077, 0.146, 0.058)),
        "rock": ("rock", (0.35, 0.33, 0.30), (0.35, 0.33, 0.30)),
        "grass_blade": ("grass", (0.076, 0.177, 0.022), (0.155, 0.270, 0.041))}
DRY_LEAF = (0.21, 0.115, 0.040)
DEAD_LEAF = (0.150, 0.112, 0.074)      # a whole dead frond or leaf (its number is below 0): grey-brown
DRY_BLADE = (0.36, 0.28, 0.125)
MAT_VERSION = 3                    # raise when the plants' nodes change: a file's older ones are made again


# ---------------------------------------------------------------------------------------------- finding things


def collection(scene):
    """The scene's plants collection, or None."""
    if scene is None:
        return None
    for c in scene.collection.children:
        if c.get(COLL_TAG) is not None:
            return c
    return None


def layer_objects(scene) -> dict:
    """{layer id: its object} of the scene's plants."""
    coll = collection(scene)
    if coll is None:
        return {}
    return {ob[TAG]: ob for ob in coll.objects if isinstance(ob.get(TAG), str)}


def layer_object(scene, lid: str):
    return layer_objects(scene).get(lid)


def is_plants(ob) -> bool:
    """A layer's object (the part walks, the web 3D page and the clash check leave it out)."""
    return ob is not None and isinstance(ob.get(TAG), str)


def _key(coll) -> int:
    return coll.as_pointer()


def forget() -> None:
    """Drop every live scatter (a load, an undo): the next use works the plants out again."""
    _LIVE.clear()
    _REFUSED.clear()
    _SEEN.clear()


def _data(coll) -> S.Scatter:
    text = coll.get(COLL_TAG)
    try:
        d = json.loads(text) if isinstance(text, str) else None
    except ValueError:
        d = None
    if d is None:
        raise S.ScatterError("The saved plants are damaged")
    return S.Scatter.from_data(d)


def _live(scene):
    """(the live scatter, made just now) – (None, False) when there is no plants collection, no terrain or the saved
    layers cannot be read (``problem`` says why)."""
    coll = collection(scene)
    if coll is None:
        return None, False
    t = maker_terrain.current(scene)
    if t is None:
        return None, False
    key = _key(coll)
    got = _LIVE.get(key)
    if got is not None and got[1] is t:
        return got[0], False
    ref = _REFUSED.get(key)
    if ref is not None and ref[0] == coll.get(COLL_TAG):
        return None, False
    try:
        sc = _data(coll)
    except S.ScatterError as e:
        _REFUSED[key] = (coll.get(COLL_TAG), f"The plants in this project could not be read: {e}")
        print(f"Fresing Render: the plants could not be read ({e})")
        return None, False
    _REFUSED.pop(key, None)
    sc.heights = next((h for h in (fn(scene) for fn in list(HEIGHTS)) if h is not None), None)
    t0 = time.perf_counter()
    for ly in sc.layers:
        if ly.channel not in t.channels:            # a terrain made again: the layers keep, their painting is gone
            t.channel(ly.channel)
    sc.update(t)
    TIMES["work_out"] = time.perf_counter() - t0
    _LIVE[key] = (sc, t)
    _SEEN[key] = t.version
    return sc, True


def live(scene) -> S.Scatter | None:
    """The scene's live scatter (None: no plants, no terrain, or it cannot be read)."""
    return _live(scene)[0]


def problem(scene) -> str:
    """Why the scene's plants cannot be used, in words ('' when they are fine or there are none)."""
    coll = collection(scene)
    if coll is None or live(scene) is not None:
        return ""
    ref = _REFUSED.get(_key(coll))
    if ref is not None:
        return ref[1]
    if maker_terrain.collection(scene) is None:
        return "The plants need the ground: make the terrain first"
    return ""


def layers(scene) -> list:
    """The scene's layers in the user's order (from the live scatter, or the saved JSON when there is no ground)."""
    sc = live(scene)
    if sc is not None:
        return list(sc.layers)
    coll = collection(scene)
    if coll is None:
        return []
    try:
        return list(_data(coll).layers)
    except S.ScatterError:
        return []


def count(scene, lid: str) -> int:
    sc = live(scene)
    return sc.count(lid) if sc is not None else 0


def _put_meta(scene, sc: S.Scatter) -> None:
    coll = collection(scene)
    text = json.dumps(sc.to_data())
    if coll.get(COLL_TAG) != text:
        coll[COLL_TAG] = text


# ---------------------------------------------------------------------------------------------- sources


def _attribute(T, name: str, where: str, out: str = "Fac"):
    return T.n("ShaderNodeAttribute", attribute_name=name, attribute_type=where).outputs[out]


def _own_attribute(T, name: str):
    """A plant's own attribute: its copy carries it (INSTANCER) – in the big woods' one mesh every point does (0819)."""
    if not T.woods:
        return _attribute(T, name, "INSTANCER")
    return _attribute(T, name, "GEOMETRY") if name == "fr_yaw" else 0.5


def _own_numbers(T):
    """Two numbers 0 … 1 of the plant itself, from its turn (``fr_yaw``, a point's own chance number that its copy
    carries): the same plant keeps its colour whatever the camera leaves out."""
    yaw = _own_attribute(T, "fr_yaw")
    return (T.math("FRACT", T.math("MULTIPLY", yaw, 5.37)), T.math("FRACT", T.math("MULTIPLY", yaw, 23.71)))


def _between(T, x, lo: float, hi: float):
    return T.math("ADD", T.math("MULTIPLY", x, hi - lo), lo)


def _mix_colour(T, fac, a, b):
    n = T.n("ShaderNodeMix", data_type="RGBA")
    for k, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            T.L.new(v, n.inputs[k])
        else:
            n.inputs[k].default_value = (*v, 1.0) if isinstance(v, tuple) else v
    return n.outputs[2]


def _leaf_nodes(T, bsdf, out, what: str, dark, pale) -> None:
    """Leaves, needles, blades: each its own shade between two greens, some dry; every plant its own hue and
    brightness; the underside paler and duller; light shines through."""
    u = _attribute(T, LEAF_ATTR, "GEOMETRY")
    p1, p2 = _own_numbers(T)
    col = _mix_colour(T, u, dark, pale)
    hsv = T.n("ShaderNodeHueSaturation", {"Hue": _between(T, p1, 0.492, 0.520), "Saturation": _between(T, p2, 0.92, 1.10),
                                          "Value": _between(T, p2, 0.72, 1.28), "Color": col})
    if what != "grass":                                     # the old ones darker and duller than the young
        age = _own_attribute(T, "fr_age")
        T.L.new(T.math("SUBTRACT", hsv.inputs["Value"].links[0].from_socket, T.math("MULTIPLY", T.math(
            "SUBTRACT", age, 0.5), 0.22)), hsv.inputs["Value"])
        T.L.new(T.math("SUBTRACT", hsv.inputs["Saturation"].links[0].from_socket, T.math("MULTIPLY", T.math(
            "SUBTRACT", age, 0.5), 0.14)), hsv.inputs["Saturation"])
    col = hsv.outputs[0]
    if what == "grass":
        spot = _attribute(T, "fr_dry", "INSTANCER")          # dry patches in the field
        dry = T.math("LESS_THAN", u, T.math("MULTIPLY", _between(T, spot, 0.2, 2.4), P.DRY_GRASS))
        col = _mix_colour(T, dry, col, DRY_BLADE)
    elif what in ("leaf", "silver"):
        col = _mix_colour(T, T.math("LESS_THAN", u, P.DRY), col, DRY_LEAF)
        col = _mix_colour(T, T.math("LESS_THAN", u, 0.0), col, DEAD_LEAF)
    back = T.n("ShaderNodeNewGeometry").outputs["Backfacing"]
    if what in ("leaf", "silver"):                          # (an olive's underside is nearly white)
        sat, val = (0.80, 1.30) if what == "leaf" else (0.40, 2.30)
        under = T.n("ShaderNodeHueSaturation", {"Hue": 0.5, "Saturation": sat, "Value": val, "Color": col}).outputs[0]
        T.L.new(_mix_colour(T, back, col, under), bsdf.inputs["Base Color"])
        T.L.new(_between(T, back, 0.42, 0.75), bsdf.inputs["Roughness"])
    else:
        T.L.new(col, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    if what == "needle":                                    # too thick to shine through
        T.L.new(bsdf.outputs[0], out.inputs["Surface"])
        return
    thr = T.n("ShaderNodeHueSaturation", {"Hue": 0.492, "Saturation": 1.12, "Value": 1.75, "Color": col}).outputs[0]
    lit = T.n("ShaderNodeBsdfTranslucent", {"Color": thr})
    mix = T.n("ShaderNodeMixShader", {0: 0.40})
    T.L.new(bsdf.outputs[0], mix.inputs[1])
    T.L.new(lit.outputs[0], mix.inputs[2])
    T.L.new(mix.outputs[0], out.inputs["Surface"])


def _bark_nodes(T, bsdf, what: str, dark, pale) -> None:
    """Bark in the plant's own coordinates: upright furrows, a birch's white with dark bands and a dark foot, or a
    palm's and a bamboo's rings."""
    at = T.n("ShaderNodeTexCoord").outputs["Object"]
    stretch = {"bark": (9.0, 9.0, 1.6), "birch": (2.2, 2.2, 11.0), "ring": (1.3, 1.3, 9.0)}[what]
    v = T.n("ShaderNodeVectorMath", {0: at, 1: stretch}, operation="MULTIPLY").outputs[0]
    n = T.n("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.6, "Detail": 3.0, "Roughness": 0.65}).outputs[0]
    if what != "birch":
        ramp = T.n("ShaderNodeMapRange", {"Value": n, "From Min": 0.32, "From Max": 0.70}).outputs[0]
        T.L.new(_mix_colour(T, ramp, dark, pale), bsdf.inputs["Base Color"])
    else:
        z = T.n("ShaderNodeSeparateXYZ", {0: at}).outputs[2]
        foot = T.n("ShaderNodeMapRange", {"Value": z, "From Min": 0.2, "From Max": 2.2, "To Min": 0.12, "To Max": 0.0})
        band = T.n("ShaderNodeMapRange", {"Value": T.math("ADD", n, foot.outputs[0]), "From Min": 0.58,
                                          "From Max": 0.66}).outputs[0]
        T.L.new(_mix_colour(T, band, dark, pale), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9


def _skin_nodes(T, bsdf, dark, pale) -> None:
    """A cactus, an agave: a waxy skin, paler on its ribs (each face's own number), each plant a little different."""
    p1, p2 = _own_numbers(T)
    col = _mix_colour(T, _attribute(T, LEAF_ATTR, "GEOMETRY"), dark, pale)
    col = T.n("ShaderNodeHueSaturation", {"Hue": _between(T, p1, 0.490, 0.515), "Saturation": _between(T, p2, 0.85, 1.1),
                                          "Value": _between(T, p2, 0.82, 1.18), "Color": col}).outputs[0]
    T.L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.50
    bsdf.inputs["Specular IOR Level"].default_value = 0.35


def _colours(name: str) -> tuple:
    """(what, dark, pale) of a material: 0814's own, else a set's."""
    return MATS.get(name) or plant_sets.mats().get(name) or ("rock", (0.5, 0.5, 0.5), (0.5, 0.5, 0.5))


WOODS_MAT = "FR woods "                # the same materials for the big woods in the 3D view (task 0819), never saved


def _material(name: str, woods: bool = False, season=None):
    full = (WOODS_MAT if woods else "FR plant ") + name
    what, c, c2 = _colours(name)
    if season and what in ("leaf", "silver", "grass"):
        c, c2 = map(tuple, season)
        full += " " + "".join(f"{round(v*255):02x}" for v in c+c2)
    m = bpy.data.materials.get(full)
    if m is not None and m.get("fr_version") == MAT_VERSION:
        return m
    new = m is None
    if new:
        m = live_made.made("materials", bpy.data.materials.new(full))
        m.is_runtime_data = woods
    m["fr_version"] = MAT_VERSION
    shown = c if what in ("rock", "birch") else tuple(1.35 * (a + b) / 2 for a, b in zip(c, c2))    # the Solid view
    m.diffuse_color = (*shown, 1.0)
    nt = m.node_tree
    if nt is None:
        return m
    nt.nodes.clear()
    T = _Tree(nt)
    T.woods = woods
    bsdf, out = T.n("ShaderNodeBsdfPrincipled"), T.n("ShaderNodeOutputMaterial")
    T.L.new(bsdf.outputs[0], out.inputs["Surface"])
    if what == "rock":
        bsdf.inputs["Base Color"].default_value = (*c, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    elif what in ("bark", "birch", "ring"):
        _bark_nodes(T, bsdf, what, c, c2)
    elif what == "skin":
        _skin_nodes(T, bsdf, c, c2)
    else:
        _leaf_nodes(T, bsdf, out, what, c, c2)
    return maker_cleanup.made(m, "plants") if new and not woods else m


def _fill(me, buf: P.MeshBuf, woods: bool = False, season=None, keep_slots=False) -> None:
    """Write a ``plant_shapes.MeshBuf`` into a mesh in place (``foreach_set``: fast); its material slots are set and
    each face's own number stored (``LEAF_ATTR``)."""
    V, loops, sizes, names, idx, u = buf.arrays()
    me.clear_geometry()
    me.vertices.add(len(V))
    me.attributes["position"].data.foreach_set("vector", V.astype(np.float32).ravel())   # (attributes: copied whole,
    me.loops.add(len(loops))                                                             # 5 x as fast as by element)
    me.attributes[".corner_vert"].data.foreach_set("value", loops.astype(np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    # Current generated shape slots survived the save. In particular a render
    # starting during the timer must not create materials in render_init.
    if keep_slots:
        mats = [bpy.data.materials.get("FR plant " + n) for n in names]
        if None in mats:
            mats = list(me.materials)
    else:
        mats = [_material(n, woods, season) for n in names]
    if list(me.materials) != mats:
        me.materials.clear()
        for m in mats:
            me.materials.append(m)
    a = me.attributes.get("material_index") or me.attributes.new("material_index", "INT", "FACE")
    a.data.foreach_set("value", idx.astype(np.int32))
    if any(_colours(n)[0] in ("leaf", "silver", "needle", "grass", "skin") for n in names):
        a = me.attributes.get(LEAF_ATTR) or me.attributes.new(LEAF_ATTR, "FLOAT", "FACE")
        a.data.foreach_set("value", u.astype(np.float32))
    sharp = me.attributes.get("sharp_face")                  # smooth all over
    if sharp is not None:
        me.attributes.remove(sharp)
    me.update(calc_edges=True)


def mesh_from(name: str, buf: P.MeshBuf):
    """A Blender mesh of a ``plant_shapes.MeshBuf``, one material slot per material name."""
    me = bpy.data.meshes.new(name)
    _fill(me, buf)
    return me


_BUFS: dict = {}                    # (kind, variant, lod) -> MeshBuf, made once a session


def _buf(kind: str, variant: int, lod: str) -> P.MeshBuf:
    key = (kind, int(variant), lod)
    if key not in _BUFS:
        _BUFS[key] = plant_sets.shape(kind, int(variant), lod)
    return _BUFS[key]


def _shape_meshes() -> list:
    """The app-made shape meshes of this file (tag ``fr_scatter_shape`` = "kind:LOD:variant")."""
    return [me for me in bpy.data.meshes if me.library is None and me.get(SHAPE_KEY)]


def fill_shapes(meshes=None, *, keep_slots=False) -> int:
    """Every app-made shape mesh emptied on save (or read empty from a file) made again in place; returns how many."""
    done = 0
    for me in _shape_meshes() if meshes is None else meshes:
        if len(me.vertices):
            continue
        try:
            key = str(me[SHAPE_KEY])
            if key.startswith("green:"):
                from ..core import green_plan
                row = green_plan.from_key(key)
                _fill(me, green_plan.shape(row), season=row["colours"])
                done += 1
                continue
            kind, lod, v = key.split(":")
            if (kind in S.KINDS or kind in plant_sets.plants()) and lod in LODS:
                _fill(me, _buf(kind, int(v), lod), keep_slots=keep_slots)
                done += 1
        except (ValueError, TypeError):
            continue
    return done


def _exclude(scene, coll) -> None:
    top = scene.view_layers[0].layer_collection if scene.view_layers else None      # (None: a scene made just now)
    for lc in top.children if top is not None else ():
        if lc.collection == coll and not lc.exclude:
            lc.exclude = True


def _sources_root(scene):
    root = next((c for c in bpy.data.collections if c.get(SHAPES_TAG) is not None and c.library is None), None)
    if root is None:
        root = bpy.data.collections.new(SOURCES)
        root[SHAPES_TAG] = SHAPES_VERSION
        maker_cleanup.made(root, "plants")
    if root.name not in scene.collection.children:
        scene.collection.children.link(root)
    _exclude(scene, root)
    return root


def _source_name(kind: str, lod: str) -> str:
    return f"FR {kind} {lod.lower()}"


def _new_shape(name: str, kind: str, v: int, lod: str, key: str):
    me = mesh_from(f"{kind} {lod.lower()} {v}", _buf(kind, v, lod))
    me[SHAPE_KEY] = key
    return bpy.data.objects.new(name, me)


def _put_shapes(col, kind: str, lod: str, name: str) -> None:
    """Every shape of a kind in one version as objects of ``col`` (those missing are made; older files have fewer)."""
    have = {str(ob.data.get(SHAPE_KEY, "")): ob for ob in col.objects if ob.data is not None}
    for v in range(S.KINDS[kind].variants):
        key = f"{kind}:{lod}:{v}"
        if key in have:
            continue
        col.objects.link(_new_shape(f"{name} {v:02d}", kind, v, lod, key))


GRASS_SLOTS = 12                   # clumps in a region's grass: each plant has its share of them


def _slots(mix: R.Mix) -> list:
    """[(plant id, shape number)] in the order the points (or the grass) number them."""
    if not S.KINDS[mix.kind].dense:
        return list(mix.shapes)
    return [(p.id, v % p.shapes) for p, s in zip(mix.plants, mix.shares) for v in range(max(int(round(s * GRASS_SLOTS)), 1))]


def _mix_tag(lod: str, slots) -> str:
    return f"{lod}|" + ",".join(f"{p}:{v}" for p, v in slots)


def mix_sources(scene, mix: R.Mix, lods=LODS) -> tuple:
    """The collections of a region's plants, one per version: the shapes in the order the points number them. Layers that
    show the same plants share them, two mixes with the same plant share its meshes."""
    root = _sources_root(scene)
    slots = _slots(mix)
    out = []
    if any(not len(me.vertices) for me in _shape_meshes()):
        fill_shapes()
    have = {me[SHAPE_KEY]: me for me in _shape_meshes()}
    for lod in lods:
        tag = _mix_tag(lod, slots)
        col = next((c for c in root.children if c.get(MIX_TAG) == tag and len(c.objects) == len(slots)), None)
        if col is None:
            name = f"FR {mix.kind} {'+'.join(p.id for p in mix.plants)}"[:48] + f" {lod.lower()}"
            col = bpy.data.collections.new(name)
            col[MIX_TAG] = tag
            root.children.link(col)
            for n, (pid, v) in enumerate(slots):
                key = f"{pid}:{lod}:{v}"
                if key in have:
                    ob = bpy.data.objects.new(f"{name} {n:03d}", have[key])
                else:
                    ob = _new_shape(f"{name} {n:03d}", pid, v, lod, key)
                    have[key] = ob.data
                col.objects.link(ob)
        out.append(col)
    return tuple(out)


def _drop_unused() -> int:
    """The shapes no layer of this file shows any more taken out (another region was picked)."""
    root = next((c for c in bpy.data.collections if c.get(SHAPES_TAG) is not None and c.library is None), None)
    if root is None:
        return 0
    used = set()
    for sc in bpy.data.scenes:
        for ob in layer_objects(sc).values():
            for mod in ob.modifiers:
                if mod.type == "NODES" and mod.node_group is not None:
                    used |= {get_input(mod, n) for n in ("Detailed", "Light", "View", "Far shapes", "Clumps")}
    cols = [c for c in root.children if c not in used and c.get("fr_scatter_view_of") is None]
    if cols:                                              # (in one go: one after the other took 1.1 s in a big project, task 0860h)
        meshes = {ob.data for c in cols for ob in c.objects if ob.data is not None}
        gone = {ob for c in cols for ob in c.objects} | set(cols)
        bpy.data.batch_remove(gone)
        bpy.data.batch_remove([me for me in meshes if me.users == 0])
    return len(cols)


def kind_sources(scene, kind: str) -> tuple:
    """(detailed, light, view, far) collections of an app-made kind's own shapes – made once per file."""
    root = _sources_root(scene)
    out = []
    for lod in LODS:
        name = _source_name(kind, lod)
        col = next((c for c in root.children if c.name.rsplit(".", 1)[0] == name), None)
        if col is not None and any(ob.data is not None and not len(ob.data.vertices) for ob in col.objects):
            fill_shapes()
        if col is None:
            col = bpy.data.collections.new(name)
            root.children.link(col)
        if len(col.objects) < S.KINDS[kind].variants:       # (a file from before a kind got more shapes)
            _put_shapes(col, kind, lod, name)
        out.append(col)
    return tuple(out)


def renew_shapes() -> int:
    """A file from before the shapes' version now: its plants keep their places and get today's shapes, materials and
    node groups (the shapes are the app's own and never saved). Returns how many shapes were made again."""
    root = next((c for c in bpy.data.collections if c.get(SHAPES_TAG) is not None and c.library is None), None)
    if root is None or not isinstance(root[SHAPES_TAG], int) or root[SHAPES_TAG] >= SHAPES_VERSION:
        return 0
    done = 0
    for me in _shape_meshes():
        me.clear_geometry()
    for kind in S.KINDS:
        for lod in LODS:
            name = _source_name(kind, lod)
            col = next((c for c in root.children if c.name.rsplit(".", 1)[0] == name), None)
            if col is not None:
                _put_shapes(col, kind, lod, name)
    clumps = next((c for c in root.children if c.name.rsplit(".", 1)[0] == GRASS_CLUMPS), None)
    if clumps is not None:
        for ob in list(clumps.objects):
            me = ob.data
            bpy.data.objects.remove(ob)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        _put_shapes(clumps, "grass", "DETAILED", "FR grass")
    done = fill_shapes()
    for name, make in ((GROUP, node_group), (GRASS_GROUP, grass_group)):
        if bpy.data.node_groups.get(name) is not None:
            make()
    for sc in bpy.data.scenes:
        obs = layer_objects(sc)
        for ly in layers(sc):
            if ly.id in obs and obs[ly.id].modifiers.get(MOD) is not None:
                _set_sources(sc, obs[ly.id], ly, source_collection(sc, ly.id), live(sc))
    root[SHAPES_TAG] = SHAPES_VERSION
    return done


def _prop_view(scene, coll, kind: str):
    """The view shape of a picker prop: the kind's view shapes scaled to the prop's own size."""
    name = f"FR view {coll.name}"[:63]
    root = _sources_root(scene)
    col = next((c for c in root.children if c.get("fr_scatter_view_of") == coll.name), None)
    if col is not None:
        return col
    size = [float(v) for v in coll.get("fr_size", (1.0, 1.0, 1.0))]
    col = bpy.data.collections.new(name)
    col["fr_scatter_view_of"] = coll.name
    root.children.link(col)
    view = kind_sources(scene, kind)[2]
    for ob in sorted(view.objects, key=lambda o: o.name):
        V = np.zeros(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", V)
        V = V.reshape(-1, 3)
        ext = np.maximum(V.max(0) - V.min(0), 1e-6)
        cp = bpy.data.objects.new(f"{name} {ob.name[-2:]}", ob.data)
        cp.scale = (size[0] / ext[0], size[1] / ext[1], size[2] / ext[2])
        col.objects.link(cp)
    return col


# ---------------------------------------------------------------------------------------------- the node groups


def _sock(ng, name, io, kind, default=None):
    s = next((i for i in ng.interface.items_tree if getattr(i, "in_out", "") == io and i.name == name), None)
    if s is None:                               # (kept when the group is made again: the modifiers' values hang on it)
        s = ng.interface.new_socket(name, in_out=io, socket_type=kind)
    if default is not None:
        s.default_value = default
    return s


class _Tree:
    """A small helper to write a node tree in a few lines (sockets by name among the enabled ones)."""

    def __init__(self, ng):
        self.ng, self.N, self.L = ng, ng.nodes, ng.links
        self.woods = False                      # a material of the big woods in the 3D view (``_own_attribute``)

    @staticmethod
    def _socket(sockets, key):
        if isinstance(key, int):
            return sockets[key]
        found = [s for s in sockets if s.name == key and s.enabled]
        return found[0] if found else sockets[key]

    def n(self, kind, inputs=None, **props):
        node = self.N.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            sock = self._socket(node.inputs, k)
            if isinstance(v, bpy.types.NodeSocket):
                self.L.new(v, sock)
            else:
                sock.default_value = v
        return node

    def out(self, node, key=0):
        return self._socket(node.outputs, key)

    def math(self, op, a, b=None):
        ins = {0: a} if b is None else {0: a, 1: b}
        return self.n("ShaderNodeMath", ins, operation=op).outputs[0]

    def boolean(self, op, a, b=None):
        ins = {0: a} if b is None else {0: a, 1: b}
        return self.n("FunctionNodeBooleanMath", ins, operation=op).outputs[0]

    def attr(self, name, kind):
        return self.out(self.n("GeometryNodeInputNamedAttribute", {"Name": name}, data_type=kind), "Attribute")

    def camera(self, pos):
        """(depth in front > 0, ndc x, ndc y, projection matrix's x and y scale, distance, has a camera)."""
        cam = self.out(self.n("GeometryNodeInputActiveCamera"))
        info = self.n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="ORIGINAL")
        cinfo = self.n("GeometryNodeCameraInfo", {"Camera": cam})
        inv = self.n("FunctionNodeInvertMatrix", {0: self.out(info, "Transform")}).outputs[0]
        pc = self.out(self.n("FunctionNodeTransformPoint", {"Vector": pos, "Transform": inv}))
        depth = self.math("MULTIPLY", self.n("ShaderNodeSeparateXYZ", {0: pc}).outputs[2], -1.0)
        proj = self.out(cinfo, "Projection Matrix")
        ndc = self.n("ShaderNodeSeparateXYZ", {0: self.out(self.n("FunctionNodeProjectPoint",
                                                                  {"Vector": pc, "Transform": proj}))})
        pm = self.n("FunctionNodeSeparateMatrix", {0: proj})
        dist = self.out(self.n("ShaderNodeVectorMath", {0: pos, 1: self.out(info, "Location")}, operation="DISTANCE"),
                        "Value")
        has = self.math("GREATER_THAN", self.out(cinfo, "Clip End"), 0.0)
        return depth, ndc.outputs[0], ndc.outputs[1], pm.outputs[0], pm.outputs[5], dist, has

    def seen(self, cam, reach):
        """1 where a thing ``reach`` m round the point can reach into the camera's picture."""
        depth, nx, ny, px, py, _dist, _has = cam
        safe = self.math("MAXIMUM", depth, 0.01)

        def inside(coord, p):                    # |ndc| < 1 + reach in ndc units at that depth
            lim = self.math("ADD", self.math("DIVIDE", self.math("MULTIPLY", reach, self.math("ABSOLUTE", p)), safe),
                            1.0)
            return self.math("LESS_THAN", self.math("ABSOLUTE", coord), lim)
        front = self.math("GREATER_THAN", depth, self.math("MULTIPLY", reach, -1.0))
        return self.boolean("AND", self.boolean("AND", inside(nx, px), inside(ny, py)), front)


def _rebuild(name: str):
    """The node group ``name`` empty again (kept datablock: every modifier keeps pointing at it)."""
    ng = bpy.data.node_groups.get(name)
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    else:
        ng.nodes.clear()
    return ng


GROUP_VERSION = 4                  # 4 = task 0819: big woods (``Big``, ``Hide in view``)
GRASS_VERSION = 4
PICTURE = 1280.0                   # points: the picture's width ``Kind.lod`` and ``Kind.far`` are meant for
LENS_35 = 2 * 35.0 / 36.0          # the projection's x scale of a 35 mm lens: what ``Kind.lod`` is meant for
VIEW_LOD = 0.35                    # "Full plants in the view": the detailed version that share of the distance


def thinner(T, meant):
    """(stays?, times as wide, times as large) of a plant ``meant`` m away: few stand for many (``scatter_cells.shown``)."""
    begin = T.math("MAXIMUM", T.attr("fr_begin", "FLOAT"), 1e-3)
    gone = T.math("MAXIMUM", T.attr("fr_gone", "FLOAT"), 1e-3)
    left = T.n("ShaderNodeClamp", {0: T.math("DIVIDE", T.math("SUBTRACT", gone, meant),
                                             T.math("MULTIPLY", gone, C.LEAVE))}).outputs[0]
    left = T.math("MAXIMUM", left, T.math("LESS_THAN", meant, begin))       # (one that never thinned out is whole)
    return T.math("LESS_THAN", meant, gone), T.math("MAXIMUM", T.math("DIVIDE", meant, begin), 1.0), left


def node_group():
    """"FR scatter": a layer's points → its shapes, culled to the camera (see the module's docstring)."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    new = ng is None
    ng = _rebuild(GROUP)
    ng["fr_version"] = GROUP_VERSION
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None),
                                ("Detailed", "NodeSocketCollection", None), ("Light", "NodeSocketCollection", None),
                                ("View", "NodeSocketCollection", None), ("Far shapes", "NodeSocketCollection", None),
                                ("Far LOD", "NodeSocketFloat", 1e9), ("Picture", "NodeSocketFloat", PICTURE),
                                ("Whole collection", "NodeSocketBool", False),
                                ("LOD", "NodeSocketFloat", 70.0), ("Reach", "NodeSocketFloat", 6.0),
                                ("Ring", "NodeSocketFloat", RING), ("Far", "NodeSocketFloat", FAR),
                                ("Cull", "NodeSocketBool", True), ("Cull in view", "NodeSocketBool", False),
                                ("Full in view", "NodeSocketBool", False), ("Big", "NodeSocketBool", False),
                                ("Hide in view", "NodeSocketBool", False)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = _Tree(ng)
    G = T.n("NodeGroupInput").outputs
    out = T.n("NodeGroupOutput")
    pos = T.out(T.n("GeometryNodeInputPosition"))
    cam = T.camera(pos)
    dist, has = cam[5], cam[6]
    scale = T.attr("fr_scale", "FLOAT")
    wide = T.math("MULTIPLY", scale, T.attr("fr_wide", "FLOAT"))            # below 0: mirrored
    size = T.out(T.n("ShaderNodeCombineXYZ", {"X": wide, "Y": T.math("ABSOLUTE", wide), "Z": scale}))
    tall = T.attr("fr_tall", "FLOAT")
    seen = T.seen(cam, T.math("MULTIPLY", G["Reach"], tall))
    near = T.math("LESS_THAN", dist, G["Ring"])
    within = T.math("LESS_THAN", dist, G["Far"])
    view = T.out(T.n("GeometryNodeIsViewport"))
    cull_here = T.boolean("AND", T.boolean("AND", G["Cull"], has),
                          T.boolean("IMPLY", view, G["Cull in view"]))     # renders: always; the view: if asked
    keep = T.boolean("OR", T.boolean("NOT", cull_here), T.boolean("AND", T.boolean("OR", seen, near), within))
    # big woods (0819): nothing ends at ``Far``, far plants thin out; what the camera does not see thins out much sooner
    unseen = T.boolean("AND", cull_here, T.boolean("NOT", T.boolean("OR", seen, near)))
    meant = T.math("DIVIDE", T.math("MULTIPLY", dist, LENS_35 * PICTURE), T.math("MULTIPLY", T.math(
        "MAXIMUM", T.math("ABSOLUTE", cam[3]), 0.1), T.math("MINIMUM", T.math("MAXIMUM", G["Picture"], 16.0), C.WIDEST)))
    stays, wider, left = thinner(T, T.math("MULTIPLY", meant, T.math("ADD", 1.0, T.math("MULTIPLY", unseen, C.AWAY - 1.0))))

    def if_big(kind, yes, no):                               # a single yes or no: only the side that is used is worked out
        return T.out(T.n("GeometryNodeSwitch", {"Switch": G["Big"], "False": no, "True": yes}, input_type=kind))
    keep = if_big("BOOLEAN", T.boolean("OR", T.boolean("NOT", cull_here), stays), keep)
    side = T.math("MULTIPLY", wider, left)
    broad = T.out(T.n("ShaderNodeVectorMath", {0: size, 1: T.out(T.n("ShaderNodeCombineXYZ", {
        "X": side, "Y": side, "Z": left}))}, operation="MULTIPLY"), "Vector")
    size = if_big("VECTOR", T.out(T.n("GeometryNodeSwitch", {"Switch": cull_here, "False": size, "True": broad},
                                      input_type="VECTOR")), size)
    pts = T.out(T.n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": T.boolean("NOT", keep)},
                    domain="POINT"))
    up = T.attr("fr_up", "FLOAT_VECTOR")
    yaw = T.attr("fr_yaw", "FLOAT")
    var = T.attr("fr_var", "INT")
    al = T.out(T.n("FunctionNodeAlignRotationToVector", {"Vector": up}, axis="Z"))
    spin = T.out(T.n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": yaw}))
    rot = T.out(T.n("FunctionNodeRotateRotation", {"Rotation": al, "Rotate By": spin}, rotation_space="LOCAL"))
    # near, light or far = by its size in the picture: its own height, the lens (a long one brings it nearer) and how many
    # points wide the picture is; each plant switches at a distance of its own
    zoomed = T.math("DIVIDE", T.math("MULTIPLY", dist, LENS_35 * PICTURE), T.math("MULTIPLY", T.math(
        "MULTIPLY", T.math("MAXIMUM", T.math("ABSOLUTE", cam[3]), 0.1), T.math("MAXIMUM", G["Picture"], 16.0)),
        T.math("MAXIMUM", tall, 0.01)))
    own = T.math("ADD", 0.85, T.math("MULTIPLY", T.math("FRACT", T.math("MULTIPLY", yaw, 11.3)), 0.3))
    own = T.math("MULTIPLY", own, T.math("SUBTRACT", 1.0, T.math("MULTIPLY", view, 1.0 - VIEW_LOD)))
    lod_near = T.boolean("OR", T.math("LESS_THAN", zoomed, T.math("MULTIPLY", G["LOD"], own)), T.boolean("NOT", has))
    lod_near = if_big("BOOLEAN", T.boolean("AND", lod_near, T.boolean("NOT", unseen)), lod_near)
    lod_far = T.math("GREATER_THAN", zoomed, T.math("MULTIPLY", G["Far LOD"], own))
    lod_far = T.boolean("AND", if_big("BOOLEAN", T.boolean("OR", lod_far, unseen), lod_far), T.boolean("NOT", lod_near))
    simple = T.boolean("AND", view, T.boolean("NOT", G["Full in view"]))   # the view: the view shape
    detailed = T.boolean("AND", lod_near, T.boolean("NOT", simple))
    light = T.boolean("AND", T.boolean("NOT", T.boolean("OR", lod_near, lod_far)), T.boolean("NOT", simple))
    small = T.boolean("AND", lod_far, T.boolean("NOT", simple))
    pick = T.boolean("NOT", G["Whole collection"])
    join = T.n("GeometryNodeJoinGeometry")
    for coll, sel, whole in ((G["Detailed"], detailed, pick), (G["Light"], light, pick), (G["Far shapes"], small, pick),
                             (G["View"], simple, True)):
        if whole is True:                        # the view shapes are always picked by variant (a prop's too)
            sep = True
        else:
            sep = whole
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": coll, "Separate Children": sep, "Reset Children": True},
                 transform_space="ORIGINAL")
        iop = T.n("GeometryNodeInstanceOnPoints", {"Points": pts, "Selection": sel, "Instance": ci.outputs[0],
                                                   "Pick Instance": sep, "Instance Index": var, "Rotation": rot,
                                                   "Scale": size})
        if whole is True:
            shown = T.n("GeometryNodeSwitch", {"Switch": simple, "True": iop.outputs[0]}, input_type="GEOMETRY")
        else:
            T.L.new(iop.outputs[0], join.inputs[0])
    T.L.new(join.outputs[0], shown.inputs["False"])          # only the side that is shown is worked out
    here = T.n("GeometryNodeSwitch", {"Switch": T.boolean("AND", view, G["Hide in view"]), "False": shown.outputs[0]},
               input_type="GEOMETRY")                         # (hidden: the squares of maker_scatter_view are there)
    T.L.new(T.out(here), out.inputs[0])
    return maker_cleanup.made(ng, "plants") if new else ng


def grass_group():
    """"FR grass": clumps made near the camera from the terrain's tiles (see the module's docstring)."""
    ng = bpy.data.node_groups.get(GRASS_GROUP)
    if ng is not None and ng.get("fr_version") == GRASS_VERSION:
        return ng
    new = ng is None
    ng = _rebuild(GRASS_GROUP)
    ng["fr_version"] = GRASS_VERSION
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None), ("Terrain", "NodeSocketCollection", None),
                                ("Clumps", "NodeSocketCollection", None), ("Channel", "NodeSocketString", ""),
                                ("Density", "NodeSocketFloat", GRASS_DENSITY), ("W0", "NodeSocketColor", (1, 0, 0, 0)),
                                ("W1", "NodeSocketColor", (0, 0, 0, 0)), ("Thin from", "NodeSocketFloat", THIN_FROM),
                                ("Thin to", "NodeSocketFloat", THIN_TO), ("Seed", "NodeSocketInt", 1),
                                ("Tile", "NodeSocketFloat", 32.0), ("Size min", "NodeSocketFloat", 0.7),
                                ("Size max", "NodeSocketFloat", 1.3),
                                ("Shapes", "NodeSocketInt", S.KINDS["grass"].variants)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = _Tree(ng)
    G = T.n("NodeGroupInput").outputs
    out = T.n("NodeGroupOutput")
    # the tiles near the camera, as instances (each tile its own mesh: its own faces, its own numbers)
    ci = T.n("GeometryNodeCollectionInfo", {"Collection": G["Terrain"], "Separate Children": True,
                                            "Reset Children": False}, transform_space="RELATIVE")
    half = T.math("MULTIPLY", G["Tile"], 0.5)
    ipos = T.out(T.n("GeometryNodeInputPosition"))
    centre = T.out(T.n("ShaderNodeVectorMath", {0: ipos, 1: T.out(T.n("ShaderNodeCombineXYZ",
                                                                      {"X": half, "Y": half}))}, operation="ADD"),
                   "Vector")
    tcam = T.camera(centre)
    radius = T.math("MULTIPLY", G["Tile"], 0.75)
    t_near = T.math("LESS_THAN", tcam[5], T.math("ADD", G["Thin to"], radius))
    t_keep = T.boolean("AND", T.boolean("AND", t_near, T.seen(tcam, T.math("ADD", radius, 3.0))), tcam[6])
    tiles = T.out(T.n("GeometryNodeDeleteGeometry", {"Geometry": ci.outputs[0], "Selection": T.boolean("NOT", t_keep)},
                      domain="INSTANCE"))
    # where it grows on each tile (the tile's own attributes: no world place needed)
    ch = T.out(T.n("GeometryNodeInputNamedAttribute", {"Name": G["Channel"]}, data_type="FLOAT"), "Attribute")
    grows = None
    for attr, w in (("fr_tw0", G["W0"]), ("fr_tw1", G["W1"])):
        sa = T.n("FunctionNodeSeparateColor", {0: T.attr(attr, "FLOAT_COLOR")}).outputs
        sw = T.n("FunctionNodeSeparateColor", {0: w}).outputs
        for k in range(4):
            term = T.math("MULTIPLY", sa[k], sw[k])
            grows = term if grows is None else T.math("ADD", grows, term)
    from ..core import ground_wear
    used = T.n("FunctionNodeSeparateColor", {0: T.attr(ground_wear.USE, "FLOAT_COLOR")}).outputs
    # Keep a thin, uneven fringe. No clumps in the middle of a beaten shortcut.
    free = T.math("MAXIMUM", 0., T.math("SUBTRACT", 1., T.math("MULTIPLY", 1.65, used[0])))
    grows = T.math("MULTIPLY", grows, free)
    dens = T.math("MULTIPLY", T.math("MULTIPLY", ch, grows), G["Density"])
    dist_pts = T.n("GeometryNodeDistributePointsOnFaces", {"Mesh": tiles, "Density": dens, "Seed": G["Seed"]},
                   distribute_method="RANDOM")
    pts = T.out(T.n("GeometryNodeRealizeInstances", {"Geometry": dist_pts.outputs["Points"]}))
    # each clump's own number: a hash of its place (the same clump keeps it, whatever else is made)
    ppos = T.out(T.n("GeometryNodeInputPosition"))
    hid = T.out(T.n("FunctionNodeHashValue", {"Value": ppos}, data_type="VECTOR"))

    def rand(lo, hi, seed, kind="FLOAT"):
        node = T.n("FunctionNodeRandomValue", data_type=kind)
        for k, v in (("Min", lo), ("Max", hi), ("Seed", seed)):
            sock = T._socket(node.inputs, k)
            if isinstance(v, bpy.types.NodeSocket):
                T.L.new(v, sock)
            else:
                sock.default_value = v
        T.L.new(hid, T._socket(node.inputs, "ID"))
        return T.out(node, "Value")
    pcam = T.camera(ppos)
    fall = T.out(T.n("ShaderNodeMapRange", {"Value": pcam[5], "From Min": G["Thin from"], "From Max": G["Thin to"],
                                            "To Min": 1.0, "To Max": 0.0}))
    thin = T.math("LESS_THAN", rand(0.0, 1.0, 7), fall)
    near = T.boolean("OR", T.seen(pcam, 1.0), T.math("LESS_THAN", pcam[5], 3.0))
    keep = T.boolean("AND", thin, near)
    kept = T.out(T.n("GeometryNodeDeleteGeometry", {"Geometry": pts, "Selection": T.boolean("NOT", keep)},
                     domain="POINT"))

    def store(points, name, value):
        return T.out(T.n("GeometryNodeStoreNamedAttribute", {"Geometry": points, "Name": name, "Value": value},
                         data_type="FLOAT", domain="POINT"))

    def patches(size, w):                            # slow noise over the field, 0 … 1
        v = T.n("ShaderNodeVectorMath", {0: ppos, 1: (1.0, 1.0, 0.0)}, operation="MULTIPLY").outputs[0]
        n = T.n("ShaderNodeTexNoise", {"Vector": v, "W": w, "Scale": 1.0 / size, "Detail": 2.0}, noise_dimensions="4D")
        return T.out(T.n("ShaderNodeMapRange", {"Value": n.outputs[0], "From Min": 0.32, "From Max": 0.68}))
    yaw = rand(0.0, 6.2832, 3)
    kept = store(store(kept, "fr_yaw", yaw), "fr_dry", patches(4.5, 7.0))       # what the blades' colour reads
    tall = T.math("ADD", 0.62, T.math("MULTIPLY", patches(2.6, 1.0), 0.78))     # taller and shorter patches
    rot = T.out(T.n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": yaw}))
    cc = T.n("GeometryNodeCollectionInfo", {"Collection": G["Clumps"], "Separate Children": True,
                                            "Reset Children": True}, transform_space="ORIGINAL")
    last = T.out(T.n("FunctionNodeIntegerMath", {0: G["Shapes"], 1: 1}, operation="SUBTRACT"))
    iop = T.n("GeometryNodeInstanceOnPoints", {"Points": kept, "Instance": cc.outputs[0], "Pick Instance": True,
                                               "Rotation": rot, "Instance Index": rand(0, last, 11, "INT"),
                                               "Scale": T.math("MULTIPLY", rand(G["Size min"], G["Size max"], 5), tall)})
    T.L.new(iop.outputs[0], out.inputs[0])
    return maker_cleanup.made(ng, "plants") if new else ng


def _input_id(mod, name):
    item = next((i for i in mod.node_group.interface.items_tree
                 if getattr(i, "in_out", "") == "INPUT" and i.name == name), None)
    return None if item is None else item.identifier


def set_input(mod, name, value) -> None:
    ident = _input_id(mod, name)
    if ident is None:
        return
    sock = getattr(mod.properties.inputs, ident)
    if sock.value != value:
        sock.value = value
        try:
            mod.id_data.update_tag(refresh={"DATA"})    # a value set from Python is not seen until tagged
        except (AttributeError, TypeError):
            pass


def get_input(mod, name, default=None):
    ident = _input_id(mod, name) if mod is not None and mod.node_group is not None else None
    if ident is None:
        return default
    return getattr(mod.properties.inputs, ident).value


# ---------------------------------------------------------------------------------------------- writing points


def _write_mesh(me, p, thin: tuple | None = None) -> int:
    """The points into the mesh. ``thin``: (begin, gone) per plant on a site with big woods (``scatter_cells``)."""
    n = len(p["x"])
    if len(me.vertices) != n:
        me.clear_geometry()
        me.vertices.add(n)
    if n:
        def three(*keys):
            return np.stack([p[k].astype(np.float32) for k in keys], 1)
        me.attributes["position"].data.foreach_set("vector", three("x", "y", "z").ravel())
        for name, kind, val, key in (("fr_yaw", "FLOAT", lambda k="yaw": p[k], "value"),
                                     ("fr_scale", "FLOAT", lambda k="scale": p[k], "value"),
                                     ("fr_wide", "FLOAT", lambda k="wide": p[k], "value"),
                                     ("fr_age", "FLOAT", lambda k="age": p[k], "value"),
                                     ("fr_tall", "FLOAT", lambda k="tall": p[k], "value"),
                                     ("fr_var", "INT", lambda k="var": p[k], "value"),
                                     ("fr_up", "FLOAT_VECTOR", lambda: three("nx", "ny", "nz"), "vector"),
                                     *((("fr_begin", "FLOAT", lambda: thin[0], "value"), ("fr_gone", "FLOAT", lambda: thin[1], "value"))
                                       if thin is not None else ())):
            a = me.attributes.get(name)
            if a is None:
                a = me.attributes.new(name, kind, "POINT")
            a.data.foreach_set(key, np.ascontiguousarray(val(), np.int32 if kind == "INT" else np.float32).ravel())
    me.update()
    return n


def write(scene, lid: str) -> int:
    """The layer's points into its object's mesh (in place). Returns how many points (0 for grass: no points)."""
    ob = layer_object(scene, lid)
    sc = live(scene)
    if ob is None or sc is None or ob.data is None:
        return 0
    ly = sc.layer(lid)
    if ly is None or S.KINDS[ly.kind].dense:
        return 0
    from . import maker_scatter_view as V
    if not V.big(scene):
        return _write_mesh(ob.data, sc.layer_points(lid))
    per = sc.tiles.get(lid, {})
    return _write_mesh(ob.data, C.Columns(per), V.thin_all(scene, sc, ly, [per[k] for k in sorted(per)]))


def _big(scene) -> None:
    """Many plants on a wide site are drawn another way (``maker_scatter_view``, task 0819)."""
    from . import maker_scatter_view as V
    V.sync(scene)


def _write_all(scene, lids) -> int:
    n = 0
    try:
        for lid in lids:
            n += write(scene, lid)
        _big(scene)
    except (AttributeError, RuntimeError) as e:     # "Writing to ID classes in this context is not allowed" (a draw)
        print(f"Fresing Render: the plants are written a moment later ({e})")
        _PENDING.add(scene.name)
        try:
            if not bpy.app.timers.is_registered(_write_pending):
                bpy.app.timers.register(_write_pending, first_interval=0.05)
        except Exception:  # noqa: BLE001
            pass
    return n


def _write_pending():
    while _PENDING:
        sc = bpy.data.scenes.get(_PENDING.pop())
        if sc is not None and collection(sc) is not None:
            _write_all(sc, [ly.id for ly in layers(sc)])
    return None


def _stale(scene, sc: S.Scatter) -> list:
    """Layers whose object does not hold its points (emptied by a save, a new object) – written again."""
    obs = layer_objects(scene)
    out = []
    for ly in sc.layers:
        ob = obs.get(ly.id)
        if ob is not None and ob.data is not None and not S.KINDS[ly.kind].dense \
                and len(ob.data.vertices) != sc.count(ly.id):
            out.append(ly.id)
    return out


def on_tiles(scene, tiles) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain wrote ``tiles`` (a stroke, a stamp, a read after open / undo, the
    tiles made again after a save) – their plants worked out again, the changed layers' meshes rewritten."""
    if collection(scene) is None:
        return
    t0 = time.perf_counter()
    t = maker_terrain.current(scene)
    if t is None:                                   # the ground was taken away: the plants have nothing to stand on
        for ob in layer_objects(scene).values():
            if ob.data is not None and len(ob.data.vertices):
                ob.data.clear_geometry()
        _LIVE.pop(_key(collection(scene)), None)
        _big(scene)
        return
    sc, fresh = _live(scene)
    if sc is None:
        return
    key = _key(collection(scene))
    if fresh:
        changed = {ly.id for ly in sc.layers}
    elif _SEEN.get(key) == t.version and tiles:
        changed = set()                             # the ground did not change (tiles made again after a save)
    else:
        changed = sc.update(t, list(tiles) if tiles else None)
        _SEEN[key] = t.version
    t1 = time.perf_counter()
    _write_all(scene, sorted(changed | set(_stale(scene, sc))))
    TIMES["core"] = t1 - t0
    TIMES["write"] = time.perf_counter() - t1


# ---------------------------------------------------------------------------------------------- layers


def _ensure_collection(scene):
    coll = collection(scene)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        coll[COLL_TAG] = json.dumps(S.Scatter().to_data())
        maker_cleanup.made(coll, "plants")
        scene.collection.children.link(coll)
    return coll


def _grass_weights(t, mix: R.Mix | None = None) -> tuple:
    k = S.KINDS["grass"]
    also: dict = {}
    for p in mix.plants if mix is not None else ():
        for g, v in p.ground.items():
            also[g] = max(also.get(g, 0.0), v)
    w = [max(float(k.grows.get(s.kind, 0.0)), float(also.get(s.kind, 0.0))) for s in t.slots]
    return tuple(w[:4]), tuple(w[4:8])


def _reach(kind: str, prop_size=None, mix: R.Mix | None = None) -> float:
    """m round a point its thing can reach when it is as tall as the kind (``fr_tall`` = 1) – the culling margin."""
    k = S.KINDS[kind]
    if prop_size is not None:
        return max(float(v) for v in prop_size)
    if mix is not None:
        return max(max(p.spread * (1.0 + k.slim) + 0.5, p.height * 1.3) * k.height / p.height for p in mix.plants)
    return max(k.reach + 0.5, k.height * 1.3)


def picture_width(scene) -> float:
    """How many points wide the scene's pictures are."""
    r = scene.render
    return float(max(r.resolution_x * r.resolution_percentage / 100.0, 16.0))


def _set_sources(scene, ob, ly: S.Layer, source_collection=None, sc: S.Scatter | None = None) -> None:
    """The layer's modifier inputs for its source (its region's plants, an app-made kind's own or a picker prop's
    collection) and its kind."""
    k = S.KINDS[ly.kind]
    if k.dense:
        _set_grass(scene, ob, ly, sc)
        return
    mod = ob.modifiers.get(MOD)
    mix, far = None, float(k.far)
    if source_collection is None:
        mix = sc.mix_of(ly) if sc is not None else None
        det, lig, view, small = mix_sources(scene, mix) if mix is not None else kind_sources(scene, ly.kind)
        whole, size = False, None
    else:
        det = lig = small = source_collection
        view = _prop_view(scene, source_collection, ly.kind)
        whole, size, far = True, source_collection.get("fr_size"), 1e9
    for name, v in (("Detailed", det), ("Light", lig), ("View", view), ("Far shapes", small), ("Whole collection", whole),
                    ("LOD", float(k.lod)), ("Far LOD", far), ("Picture", picture_width(scene)),
                    ("Reach", float(_reach(ly.kind, size, mix)))):
        set_input(mod, name, v)


def _set_grass(scene, ob, ly: S.Layer, sc: S.Scatter | None) -> None:
    """A grass layer's modifier inputs."""
    t = maker_terrain.current(scene)
    mod = ob.modifiers.get(GRASS_MOD)
    if t is None or mod is None:
        return
    mix = sc.mix_of(ly) if sc is not None else None
    clumps = grass_clumps(scene) if mix is None else mix_sources(scene, mix, ("DETAILED",))[0]
    w0, w1 = _grass_weights(t, mix)
    lo, hi = ly.sizes
    bare = sc is not None and sc.bare(ly)
    for name, v in (("Terrain", maker_terrain.collection(scene)), ("Clumps", clumps), ("Shapes", len(clumps.objects)),
                    ("Channel", "fr_tc_" + ly.channel), ("Density", 0.0 if bare else GRASS_DENSITY * ly.density),
                    ("W0", (*w0,)), ("W1", (*w1,)), ("Seed", int(ly.seed) % 2 ** 31),
                    ("Tile", float(maker_terrain.T.TILE * t.step)), ("Size min", float(lo)), ("Size max", float(hi))):
        set_input(mod, name, v)


@persistent
def update_picture(scene, *_args) -> None:
    """The picture's width told to the layers (the switch between the versions goes by the size in the picture)."""
    if not isinstance(scene, bpy.types.Scene) or collection(scene) is None:
        return
    wide = picture_width(scene)
    for ob in layer_objects(scene).values():
        mod = ob.modifiers.get(MOD)
        if mod is not None and mod.node_group is not None and get_input(mod, "Picture", wide) != wide:
            set_input(mod, "Picture", wide)


@persistent
def _scene_changed(scene, depsgraph=None) -> None:
    if depsgraph is None or depsgraph.id_type_updated("SCENE"):
        update_picture(scene)


def source_collection(scene, lid: str):
    """The picker prop's collection a layer instances (None: an app-made kind)."""
    ob = layer_object(scene, lid)
    mod = ob.modifiers.get(MOD) if ob is not None else None
    if mod is None or not get_input(mod, "Whole collection", False):
        return None
    return get_input(mod, "Detailed")


def _new_object(scene, coll, ly: S.Layer, source_collection=None, sc: S.Scatter | None = None):
    me = bpy.data.meshes.new(f"FR plants {ly.name}"[:63])
    ob = bpy.data.objects.new(f"FR plants {ly.name}"[:63], me)
    ob[TAG] = ly.id
    ob.hide_select = True
    coll.objects.link(ob)
    k = S.KINDS[ly.kind]
    if k.dense:
        mod = ob.modifiers.new(GRASS_MOD, "NODES")
        mod.node_group = grass_group()
        _set_grass(scene, ob, ly, sc)
    else:
        mod = ob.modifiers.new(MOD, "NODES")
        mod.node_group = node_group()
        view = view_settings(scene)
        set_input(mod, "Cull in view", view["cull_in_view"])
        set_input(mod, "Full in view", view["full_in_view"])
        _set_sources(scene, ob, ly, source_collection, sc)
    return ob


def grass_clumps(scene):
    """The grass clumps' collection (every shape of the kind) in the sources."""
    root = _sources_root(scene)
    col = next((c for c in root.children if c.name.rsplit(".", 1)[0] == GRASS_CLUMPS), None)
    if col is None:
        col = bpy.data.collections.new(GRASS_CLUMPS)
        root.children.link(col)
        _put_shapes(col, "grass", "DETAILED", "FR grass")
    elif any(ob.data is not None and not len(ob.data.vertices) for ob in col.objects):
        fill_shapes()
    return col


def add_layer(scene, kind: str, source_collection=None, **settings) -> S.Layer:
    """A new layer of ``kind`` (its channel empty: nothing grows until it is painted) – its object and modifier.
    ``source_collection``: a picker prop's collection (``asset_use.prop_collection``) to scatter instead of the kind's
    own shapes (the kind still decides where it grows). Refused in words (``ScatterError``): no ground, 8 layers, a
    wrong setting."""
    t = maker_terrain.current(scene)
    if t is None:
        raise S.ScatterError(problem(scene) or maker_terrain.problem(scene) or
                             "The plants need the ground: make the terrain first")
    coll = _ensure_collection(scene)
    sc = live(scene)
    if sc is None:
        raise S.ScatterError(problem(scene) or "The plants in this project could not be read")
    if source_collection is not None:
        from . import asset_use
        settings.setdefault("source", f"lib:{source_collection.get(asset_use.KEY, source_collection.name)}")
        settings.setdefault("name", str(source_collection.name).removeprefix("FR lib ")[:S.NAME_MAX])
    ly = sc.add(t, S.Layer(sc.new_id(), kind, **settings))
    _SEEN[_key(coll)] = t.version                   # the other layers' plants did not move: no work-out below
    _put_meta(scene, sc)
    maker_terrain._put_meta(maker_terrain.collection(scene), t)    # the terrain's settings name the new channel:
    #                                                                an undo's read-back keeps its painting
    _new_object(scene, coll, ly, source_collection, sc)
    write(scene, ly.id)
    maker_terrain.update(scene)                     # the tiles gain the channel's attribute (grass reads it)
    _big(scene)
    return ly


def add_prop_layer(scene, item, kind: str = "boulder", **settings) -> S.Layer:
    """A layer that scatters a picker prop (an ``asset_picker.Item`` of kind prop): its collection appended once
    (``asset_use.prop_collection``, stamped ``fr_lib``) and instanced as it is."""
    from . import asset_use
    return add_layer(scene, kind, source_collection=asset_use.prop_collection(item), **settings)


def remove_layer(scene, lid: str) -> bool:
    """Take a layer off: its painting (the terrain's channel), its object and mesh. False when there is none."""
    sc = live(scene)
    if sc is None or sc.layer(lid) is None:
        return False
    t = maker_terrain.current(scene)
    sc.remove(t, lid)
    _SEEN[_key(collection(scene))] = t.version
    _put_meta(scene, sc)
    maker_terrain._put_meta(maker_terrain.collection(scene), t)
    ob = layer_object(scene, lid)
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    maker_terrain.update(scene)
    _drop_unused()
    _big(scene)
    if not sc.layers:
        for col in list(scene.collection.children):
            if col.users == 1 and not col.objects and not col.children and maker_cleanup.unchanged(col, "plants"):
                key = _key(col)
                _LIVE.pop(key, None)
                _SEEN.pop(key, None)
                bpy.data.collections.remove(col)
        maker_cleanup.release("plants")
    return True


def change_layer(scene, lid: str, **settings) -> bool:
    """New settings for a layer (density, size, seed – "shuffle" –, kind, source, name): refused in words when wrong
    (nothing changes). True when its plants moved (its points rewritten)."""
    sc = live(scene)
    if sc is None:
        raise S.ScatterError(problem(scene) or "There are no plants here")
    t = maker_terrain.current(scene)
    src = source_collection(scene, lid)
    old = sc.layer(lid)
    new_kind = settings.get("kind")
    if old is not None and new_kind in S.KINDS and S.KINDS[new_kind].dense != S.KINDS[old.kind].dense:
        raise S.ScatterError("Grass and the other kinds are drawn differently: add a new layer instead")
    moved = sc.change(t, lid, **settings)
    _put_meta(scene, sc)
    ly = sc.layer(lid)
    ob = layer_object(scene, lid)
    if ob is not None:
        if ob.name != f"FR plants {ly.name}"[:63]:
            ob.name = ob.data.name = f"FR plants {ly.name}"[:63]
        _set_sources(scene, ob, ly, src if not ly.source.startswith("kind:") else None, sc)
        if not S.KINDS[ly.kind].dense:
            write(scene, lid)
        if {"place", "mix", "kind"} & set(settings):
            _drop_unused()
        _big(scene)
    return moved


def region(scene) -> str:
    """The scene's region (``core/plant_regions.REGIONS``; "" = none picked)."""
    sc = live(scene)
    return sc.region if sc is not None else ""


def set_region(scene, name: str) -> bool:
    """Another region of the earth ("" = none: the plants as they were before there were regions): every layer keeps where
    it was painted and its plants' places, the plants become the region's. Refused in words when there is no such region
    or no plants yet. True when something changed."""
    if name and name not in R.REGIONS:
        raise S.ScatterError(f"There is no region '{name}'")
    if collection(scene) is None and maker_terrain.current(scene) is not None:
        _ensure_collection(scene)                   # picked before the first layer: the layers to come take it
    sc = live(scene)
    if sc is None:
        raise S.ScatterError(problem(scene) or "The plants need the ground: make the terrain first")
    if sc.region == name:
        return False
    sc.set_region(maker_terrain.current(scene), name)
    _put_meta(scene, sc)
    obs = layer_objects(scene)
    for ly in sc.layers:
        if ly.id in obs:
            _set_sources(scene, obs[ly.id], ly, source_collection(scene, ly.id), sc)
            write(scene, ly.id)
    _drop_unused()
    _big(scene)
    return True


def paint(scene, lid: str, x: float, y: float, radius: float, value: float = 1.0, erase: bool = False) -> int:
    """One dab of the layer's painting (the terrain's ``channel_dab``) and its plants; returns the tiles written."""
    t = maker_terrain.current(scene)
    if t is None:
        return 0
    t.channel_dab(S.PREFIX + lid, x, y, radius, value, erase)
    return maker_terrain.update(scene)


def view_settings(scene) -> dict:
    """{"cull_in_view", "full_in_view"} – read from the layers' modifiers (the first layer's; defaults when none)."""
    for ob in layer_objects(scene).values():
        mod = ob.modifiers.get(MOD)
        if mod is not None and mod.node_group is not None:
            return {"cull_in_view": bool(get_input(mod, "Cull in view", False)),
                    "full_in_view": bool(get_input(mod, "Full in view", False))}
    return {"cull_in_view": False, "full_in_view": False}


def set_view(scene, cull_in_view: bool | None = None, full_in_view: bool | None = None) -> None:
    """The 3D view's choices on every layer: "Cull in view" (the view culled to the scene camera) and "Full plants in
    the view" (render's shapes in the view instead of the simple view shapes)."""
    for ob in layer_objects(scene).values():
        mod = ob.modifiers.get(MOD)
        if mod is None:
            continue
        if cull_in_view is not None:
            set_input(mod, "Cull in view", bool(cull_in_view))
        if full_in_view is not None:
            set_input(mod, "Full in view", bool(full_in_view))
    _big(scene)


def layer_points(scene, lid: str) -> dict:
    sc = live(scene)
    return sc.layer_points(lid) if sc is not None else dict(S.EMPTY)


# ---------------------------------------------------------------------------------------------- the travel check


def grey_hook(a, scene, target: str, it, mat, idb) -> bool:
    """``travel_check.GREY_HOOKS``: a listed picker prop that a layer scatters. Grey box: the layer scatters a grey box
    of the prop's size for the moment; Leave out: an empty collection – both put back by ``Applied.restore()``. The
    prop's own objects (also listed) only leave the copy, with no box where the hidden source stands. True = done."""
    if idb is None:
        return False
    from . import travel_check
    if it.kind == "collection":
        users = [(ob, ob.modifiers.get(MOD)) for sc in bpy.data.scenes for ob in layer_objects(sc).values()]
        users = [(ob, mod) for ob, mod in users if mod is not None and get_input(mod, "Detailed") == idb]
        if not users:
            return False
        stand = bpy.data.collections.new(travel_check.STAND_IN)
        a._temp.append((bpy.data.collections, stand))
        if mat is not None:
            sx, sy, sz = (float(v) for v in idb.get("fr_size", (1.0, 1.0, 1.0)))
            v = [(x, y, z) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (0.0, sz)]
            me = bpy.data.meshes.new(f"{travel_check.STAND_IN} {idb.name}")
            me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            me.materials.append(mat)
            box = bpy.data.objects.new(f"{travel_check.STAND_IN} {idb.name}", me)
            stand.objects.link(box)
            a._temp.append((bpy.data.meshes, me))
            a._temp.append((bpy.data.objects, box))
        for ob, mod in users:
            was = {n: get_input(mod, n) for n in ("Detailed", "Light", "View", "Far shapes")}
            for n in was:
                set_input(mod, n, stand)
            a._undo.append(lambda m=mod, w=was: [set_input(m, n, v) for n, v in w.items()])
        return True
    if it.kind == "object":
        scattered = {get_input(ob.modifiers.get(MOD), "Detailed") for sc in bpy.data.scenes
                     for ob in layer_objects(sc).values() if ob.modifiers.get(MOD) is not None
                     and get_input(ob.modifiers.get(MOD), "Whole collection", False)}
        scattered.discard(None)
        owners = list(idb.users_collection)
        if owners and all(c in scattered for c in owners):
            if target == "project":
                travel_check._unlink(a, idb)
            return True
    return False


# ---------------------------------------------------------------------------------------------- saving


def _blocked() -> bool:
    return maker_terrain._blocked()


def _all_plants() -> list:
    out, seen = [], set()
    for sc in bpy.data.scenes:
        coll = collection(sc)
        if coll is not None and coll.library is None and coll.as_pointer() not in seen:
            seen.add(coll.as_pointer())
            out.append((sc, coll))
    return out


_EMPTIED: list = []


@persistent
def save_pre(*_args) -> None:
    """Every layer's points emptied (the file stays small; they are worked out again when it opens)."""
    found = _all_plants()
    if (not found and not _shape_meshes()) or _blocked():
        return
    t0 = time.perf_counter()
    for sc, coll in found:
        live(sc)                                    # the points are known before they leave the meshes
        for ob in coll.objects:
            if is_plants(ob) and ob.data is not None and len(ob.data.vertices):
                ob.data.clear_geometry()
        _EMPTIED.append(sc.name)
    for me in _shape_meshes():                      # the app's own tree / rock shapes: made again after the save
        if len(me.vertices):
            me.clear_geometry()
    try:
        if not bpy.app.timers.is_registered(refill_empty):
            bpy.app.timers.register(refill_empty, first_interval=REFILL_AFTER)
    except Exception:  # noqa: BLE001
        pass
    TIMES["save_pre"] = time.perf_counter() - t0


def _refill() -> int:
    done = 0
    fill_shapes()
    while _EMPTIED:
        sc = bpy.data.scenes.get(_EMPTIED.pop())
        s = live(sc) if sc is not None else None
        if s is not None:
            _write_all(sc, _stale(sc, s))
            done += 1
    return done


@persistent
def save_post(*_args) -> None:
    t0 = time.perf_counter()
    _refill()
    TIMES["save_post"] = time.perf_counter() - t0


def refill_empty():
    _refill()
    return None


@persistent
def load_pre(*_args) -> None:
    forget()
    _EMPTIED.clear()
    _PENDING.clear()


def _check_sources(scene, sc: S.Scatter) -> None:
    """A region's mix may have changed since the project was saved (a newer app with more plants): its layers get the
    shapes their points now number."""
    obs = layer_objects(scene)
    for ly in sc.layers:
        mix = sc.mix_of(ly)
        if mix is None or ly.id not in obs:
            continue
        mod = obs[ly.id].modifiers.get(GRASS_MOD if S.KINDS[ly.kind].dense else MOD)
        col = get_input(mod, "Clumps" if S.KINDS[ly.kind].dense else "Detailed") if mod is not None else None
        if col is None or col.get(MIX_TAG) != _mix_tag("DETAILED", _slots(mix)):
            _set_sources(scene, obs[ly.id], ly, None, sc)
    _drop_unused()


@persistent
def load_post(*_args) -> None:
    """Every scene's plants worked out and written (the terrain's own ``load_post`` ran first and called the hook –
    this catches a scene whose terrain was read before the plants' collection was there)."""
    t0 = time.perf_counter()
    from . import place_open
    renew_shapes()
    if (place_open.interactive() and not _blocked()
            and any(c.get(SHAPES_TAG) == SHAPES_VERSION for c in bpy.data.collections)
            and not any(view_settings(sc)["full_in_view"] for sc, _ in _all_plants())):
        now, later = [], []
        for me in _shape_meshes():
            if len(me.vertices):
                continue
            key = str(me[SHAPE_KEY]).split(":")
            if (len(key) == 3 and key[1] in ("LIGHT", "FAR", "DETAILED") and key[0] != "grass"
                    and me.materials and all(m and m.name.startswith("FR plant ") and m.get("fr_version") == MAT_VERSION
                                             for m in me.materials)):
                later.append(me)
            else:
                now.append(me)
        fill_shapes(now)
        place_open.plants(sorted(later, key=lambda me: str(me[SHAPE_KEY]).split(":")[::2]))
    else:
        fill_shapes()
    for sc, _coll in _all_plants():
        s = live(sc)
        if s is not None:
            _write_all(sc, _stale(sc, s))
            _check_sources(sc, s)
        update_picture(sc)
    TIMES["load_post"] = time.perf_counter() - t0


@persistent
def undo_post(*_args) -> None:
    """Undo may restore a step taken while the detail was still pending."""
    from . import place_open
    forget()
    if place_open.had_deferred_plants():
        fill_shapes()


redo_post = undo_post

_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_pre", load_pre), ("load_post", load_post),
             ("undo_post", undo_post), ("redo_post", redo_post),
             ("render_init", update_picture), ("depsgraph_update_post", _scene_changed))


def register():
    """After ``maker_terrain.register`` (its handlers run first: the ground is read before the plants)."""
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    if on_tiles not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(on_tiles)
    from . import travel_check
    if grey_hook not in travel_check.GREY_HOOKS:
        travel_check.GREY_HOOKS.append(grey_hook)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    while on_tiles in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.remove(on_tiles)
    from . import travel_check
    while grey_hook in travel_check.GREY_HOOKS:
        travel_check.GREY_HOOKS.remove(grey_hook)
    for fn in (refill_empty, _write_pending):
        try:
            if bpy.app.timers.is_registered(fn):
                bpy.app.timers.unregister(fn)
        except Exception:  # noqa: BLE001
            pass
    forget()


# ---------------------------------------------------------------------------------------------- the test area


def set_up_test(scene) -> dict:
    """The tour's / PC check's plants: the test terrain round the crane (``maker_terrain.set_up_test``) with four
    layers painted where a user would – broadleaf trees and conifers on the far hills, bushes along the edge of the
    pad, boulders and stones on the gravel, grass round the crane. Returns {kind: layer id}."""
    t = maker_terrain.current(scene) or maker_terrain.set_up_test(scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    ids = {}
    for kind in ("broadleaf", "conifer", "bush", "boulder", "stones", "grass"):
        ids[kind] = add_layer(scene, kind).id
    for x, y, r in ((cx - 40.0, cy + 40.0, 16.0), (cx - 20.0, cy + 46.0, 12.0), (cx + 44.0, cy - 30.0, 12.0)):
        paint(scene, ids["broadleaf"], x, y, r)
    for x, y, r in ((cx + 40.0, cy + 40.0, 15.0), (cx + 46.0, cy + 18.0, 10.0)):
        paint(scene, ids["conifer"], x, y, r)
    for k in range(9):
        paint(scene, ids["bush"], cx - 24.0 + 6.0 * k, cy - 24.0, 4.0)
    paint(scene, ids["boulder"], cx + 24.0, cy + 14.0, 9.0)
    paint(scene, ids["stones"], cx + 24.0, cy + 14.0, 10.0)
    paint(scene, ids["stones"], cx - 28.0, cy - 18.0, 8.0, value=0.6)
    paint(scene, ids["grass"], cx, cy, 40.0)
    return ids


def check_test(scene) -> tuple:
    """Plain numbers of the test plants (the same build gives the same numbers): points per layer in the user's order,
    and the first tree's place in mm."""
    sc = live(scene)
    if sc is None:
        return ()
    counts = tuple(sc.count(ly.id) for ly in sc.layers)
    first = next((ly for ly in sc.layers if sc.count(ly.id)), None)
    if first is None:
        return counts
    p = sc.layer_points(first.id)
    return counts + (int(round(float(p["x"][0]) * 1000)), int(round(float(p["y"][0]) * 1000)))


def check_text(scene) -> str:
    """``check_test`` in words, for the tour stop and the PC check; raises when there are no plants."""
    got = check_test(scene)
    if not got:
        raise RuntimeError("there are no plants on the ground")
    sc = live(scene)
    parts = [f"{ly.name} {got[i]:,}" for i, ly in enumerate(sc.layers) if not S.KINDS[ly.kind].dense]
    grass = [ly.name for ly in sc.layers if S.KINDS[ly.kind].dense]
    out = "; ".join(parts)
    if grass:
        out += "; " + ", ".join(grass) + " near the camera"
    return out
