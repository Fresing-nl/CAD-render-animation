"""The terrain in the scene (task 0627 – PREP PROTOTYPE on ``prep/0627-terrain``; the real task takes from it what it
wants). The numbers live in ``core/terrain.py``; this file makes them into Blender objects and back.

- **One object per tile** ("FR terrain 3,-2"), in the collection "FR terrain", standing at the tile's corner (its
  mesh's points are relative to it: 32-bit numbers stay fine far from the origin). A dab rewrites only its dirty tiles'
  meshes in place (``write_tile``): no new objects, no relations change (0498: a new object costs ~1.7 s at 25k
  objects). All tiles are made once, in a new collection that is linked into the scene at the end (0551c).
- **The project keeps the user's work in the tile meshes** (point attributes – saved with the project, undo works the
  way it works for any mesh): ``fr_tb`` = base height (FLOAT), ``fr_tp0`` / ``fr_tp1`` = the painted shares of slots
  0–3 / 4–7 (FLOAT_COLOR), ``fr_tc_<name>`` = a channel. Derived, and also in the mesh because Blender draws it:
  positions (heights as drawn), ``custom_normal`` (from the dense array: no seams), ``fr_tw0`` / ``fr_tw1`` = the
  shares as drawn (the material reads them). The settings (step, tiles, slots, stamps) are one JSON text on the
  collection (``fr_terrain``) in this prototype – the real task stores them in a property group (fields.json).
- **One material** "FR terrain" for every tile: per slot a Principled BSDF fed by its own small node tree (the slot's
  look), mixed by the shares; a slot with share 0 at a point costs nothing there (Cycles skips a closure whose mix
  weight is 0 – measured in ``tasks/0627_prep``).
"""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import terrain as T

COLL = "FR terrain"
MAT = "FR terrain"
PROP = "fr_terrain"
_FACES: dict = {}


def tile_name(tx: int, ty: int) -> str:
    return f"FR terrain {tx},{ty}"


def _faces():
    if "f" not in _FACES:
        _FACES["f"] = T.Terrain.tile_faces().reshape(-1)
    return _FACES["f"]


def _attr(me, name, kind, domain="POINT"):
    a = me.attributes.get(name)
    if a is None or a.data_type != kind or a.domain != domain:
        if a is not None:
            me.attributes.remove(a)
        a = me.attributes.new(name, kind, domain)
    return a


def _new_tile_mesh(name: str, arrays: dict) -> bpy.types.Mesh:
    me = bpy.data.meshes.new(name)
    n = len(arrays["co"])
    f = _faces()
    me.vertices.add(n)
    me.attributes["position"].data.foreach_set("vector", arrays["co"].reshape(-1))
    me.loops.add(len(f))
    me.attributes[".corner_vert"].data.foreach_set("value", f)
    nf = len(f) // 4
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(0, len(f), 4, dtype=np.int32))
    me.update(calc_edges=True)
    _write_attrs(me, arrays)
    return me


def _write_attrs(me, arrays: dict) -> None:
    _attr(me, "custom_normal", "FLOAT_VECTOR").data.foreach_set("vector", arrays["normal"].reshape(-1))
    _attr(me, "fr_tb", "FLOAT").data.foreach_set("value", arrays["base"].astype(np.float32))
    for key, name in (("w0", "fr_tw0"), ("w1", "fr_tw1"), ("p0", "fr_tp0"), ("p1", "fr_tp1")):
        _attr(me, name, "FLOAT_COLOR").data.foreach_set("color", arrays[key].astype(np.float32).reshape(-1))
    for key, a in arrays.items():
        if key.startswith("c_"):
            _attr(me, "fr_tc_" + key[2:], "FLOAT").data.foreach_set("value", a.astype(np.float32))


def write_tile(me, arrays: dict) -> None:
    """A dirty tile's mesh rewritten in place (same point count: positions and attributes only)."""
    me.attributes["position"].data.foreach_set("vector", arrays["co"].reshape(-1))
    _write_attrs(me, arrays)
    me.update()


def build(scene, terrain: T.Terrain, material=None):
    """Make every tile's object (first time) – in a new collection linked into the scene once at the end."""
    coll = bpy.data.collections.get(COLL)
    fresh = coll is None
    if fresh:
        coll = bpy.data.collections.new(COLL)
    mat = material if material is not None else ground_material(terrain)
    for tx, ty in terrain.tile_ids():
        name = tile_name(tx, ty)
        ob = bpy.data.objects.get(name)
        arr = terrain.tile_arrays(tx, ty)
        if ob is None:
            me = _new_tile_mesh(name, arr)
            me.materials.append(mat)
            ob = bpy.data.objects.new(name, me)
            ob.location = (arr["corner"][0], arr["corner"][1], 0.0)
            ob["fr_tile"] = (tx, ty)
            coll.objects.link(ob)
        else:
            write_tile(ob.data, arr)
    terrain.take_dirty()
    store_settings(coll, terrain)
    if fresh:
        scene.collection.children.link(coll)
    return coll


def update(terrain: T.Terrain) -> int:
    """Write the dirty tiles; returns how many."""
    done = 0
    for tx, ty in terrain.take_dirty():
        ob = bpy.data.objects.get(tile_name(tx, ty))
        if ob is not None:
            write_tile(ob.data, terrain.tile_arrays(tx, ty))
            done += 1
    return done


def store_settings(coll, terrain: T.Terrain) -> None:
    meta, _arrays = terrain.to_data()
    coll[PROP] = json.dumps(meta)


def read(scene=None) -> T.Terrain | None:
    """The terrain back from the project: settings from the collection, the user's work from the tiles' attributes."""
    coll = bpy.data.collections.get(COLL)
    if coll is None or PROP not in coll:
        return None
    meta = json.loads(coll[PROP])
    t = T.Terrain.from_data(meta)
    n = (T.TILE + 1) ** 2
    for ob in coll.objects:
        tile = ob.get("fr_tile")
        if tile is None:
            continue
        me = ob.data
        base = np.empty(n, np.float32)
        me.attributes["fr_tb"].data.foreach_get("value", base)
        p = []
        for name in ("fr_tp0", "fr_tp1"):
            a = np.empty(n * 4, np.float32)
            me.attributes[name].data.foreach_get("color", a)
            p.append(a)
        ch = {}
        for k in meta.get("channels", ()):
            a = np.empty(n, np.float32)
            me.attributes["fr_tc_" + k].data.foreach_get("value", a)
            ch[k] = a
        t.take_tile(int(tile[0]), int(tile[1]), base, p[0], p[1], ch)
    t._refresh(t._all())
    t.take_dirty()
    return t


# --------------------------------------------------------------------------------------------------------------------
# the ground material: 8 slots mixed by their shares
# --------------------------------------------------------------------------------------------------------------------

# The prototype's code looks per kind: (colour a, colour b, roughness, noise scale m, bump strength, voronoi?) –
# deliberately simple (realism is 0633's); what matters here is the mixing and its cost.
LOOKS = {
    "grass": ((0.08, 0.16, 0.035), (0.16, 0.22, 0.06), 0.85, 1.5, 0.25, False),
    "gravel": ((0.30, 0.28, 0.25), (0.45, 0.43, 0.40), 0.9, 0.08, 0.5, True),
    "sand": ((0.55, 0.47, 0.33), (0.66, 0.58, 0.42), 0.9, 0.6, 0.15, False),
    "asphalt": ((0.045, 0.047, 0.05), (0.09, 0.09, 0.095), 0.75, 0.05, 0.15, False),
    "concrete": ((0.42, 0.41, 0.39), (0.55, 0.54, 0.51), 0.85, 0.8, 0.08, False),
    "rock": ((0.22, 0.20, 0.18), (0.38, 0.35, 0.32), 0.8, 0.5, 0.6, True),
    "mud": ((0.10, 0.07, 0.045), (0.17, 0.12, 0.08), 0.45, 0.7, 0.3, False),
    "snow": ((0.80, 0.82, 0.86), (0.92, 0.93, 0.95), 0.6, 1.0, 0.1, False),
}


def _look(nodes, links, kind: str, x: float, y: float):
    a, b, rough, scale, bump, vor = LOOKS[kind]
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (x - 900, y)
    mp = nodes.new("ShaderNodeMapping")
    mp.location = (x - 750, y)
    mp.inputs["Scale"].default_value = (1.0 / scale,) * 3
    links.new(tc.outputs["Object"], mp.inputs["Vector"])
    if vor:
        tex = nodes.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = 1.0
        fac = tex.outputs["Distance"]
    else:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1.0
        tex.inputs["Detail"].default_value = 6.0
        fac = tex.outputs["Fac"]
    tex.location = (x - 600, y)
    links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (x - 420, y)
    ramp.color_ramp.elements[0].color = (*a, 1.0)
    ramp.color_ramp.elements[1].color = (*b, 1.0)
    links.new(fac, ramp.inputs["Fac"])
    bp = nodes.new("ShaderNodeBump")
    bp.location = (x - 420, y - 220)
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = scale * 0.05
    links.new(fac, bp.inputs["Height"])
    bs = nodes.new("ShaderNodeBsdfPrincipled")
    bs.location = (x - 200, y)
    bs.inputs["Roughness"].default_value = rough
    links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return bs.outputs["BSDF"]


def ground_material(terrain: T.Terrain, slots_used: int = T.SLOTS):
    """One material for the whole terrain: S_k = mix(S_{k-1}, slot k, w_k / (w_0 + … + w_k)); at a point where a slot's
    share is 0 its mix factor is 0 and Cycles skips that slot's whole node tree."""
    mat = bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1400, 0)
    weights = []
    for name, x in (("fr_tw0", -1400), ("fr_tw1", -1400)):
        at = nodes.new("ShaderNodeAttribute")
        at.attribute_type = "GEOMETRY"
        at.attribute_name = name
        at.location = (x, 400 if name.endswith("0") else 200)
        sp = nodes.new("ShaderNodeSeparateColor")
        sp.location = (x + 180, 400 if name.endswith("0") else 200)
        links.new(at.outputs["Color"], sp.inputs["Color"])
        weights += [sp.outputs["Red"], sp.outputs["Green"], sp.outputs["Blue"]]
        at2 = at.outputs["Alpha"]
        weights.append(at2)
    shader = None
    acc = None
    for k in range(min(slots_used, T.SLOTS)):
        kind = terrain.slots[k].kind
        bs = _look(nodes, links, kind, 0, -k * 500)
        if shader is None:
            shader, acc = bs, weights[0]
            continue
        add = nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.location = (900, -k * 500 + 120)
        links.new(acc, add.inputs[0])
        links.new(weights[k], add.inputs[1])
        div = nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.use_clamp = True
        div.location = (1050, -k * 500 + 120)
        links.new(weights[k], div.inputs[0])
        links.new(add.outputs[0], div.inputs[1])
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (1200, -k * 500)
        links.new(div.outputs[0], mix.inputs["Fac"])
        links.new(shader, mix.inputs[1])
        links.new(bs, mix.inputs[2])
        shader, acc = mix.outputs["Shader"], add.outputs[0]
    links.new(shader, out.inputs["Surface"])
    return mat
