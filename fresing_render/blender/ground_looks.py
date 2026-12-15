"""The ground looks as shader nodes (task 0627b): a look of ``core/ground_looks.py`` -> a node group with one shader
output "BSDF", and the terrain's one material that mixes its 8 slots' groups by their shares.

- ``group(look_id)`` makes the look's group once ("FR ground grass" …) and reuses it while its numbers are the same
  (``core/ground_looks.key`` on the group); a group whose numbers changed is rebuilt in place.
- The pattern reads the **world position** (Geometry > Position), never the object's coordinates: every terrain tile
  is an object of its own standing at its corner, so object coordinates would start the pattern again at each tile's
  border (a seam).
- ``material(t, mat)`` – per slot its look's group, mixed S_k = mix(S_{k-1}, slot k, w_k / (w_0 + … + w_k)) with the
  weights from the tiles' attributes ``fr_tw0`` (slots 0–3) / ``fr_tw1`` (4–7) read by Attribute nodes of type
  GEOMETRY (Cycles and EEVEE). Where a slot's share is 0 its mix factor is 0 and Cycles skips that slot's whole tree
  (measured: + a few % render time for 7 slots nobody painted). The final shader goes straight into the Material
  Output's Surface; the worker's "FR weather" wrap (snow, wet) goes between them later.
- A look id that is not one of the app's (a picker material of 0632) gets its kind's app look until 0632 builds it.
"""

from __future__ import annotations

import json

import bpy

from ..core import ground_looks as G
from ..core import terrain as T

GROUP_PREFIX = "FR ground "
KEY = "fr_ground_key"          # on a look's node group: ``G.key`` of what it was made from
LOOK_TAG = "fr_ground_look"    # on a look's node group: its look id
MAT_KEY = "fr_terrain_key"     # on the terrain's material: the slots' looks it was made from
WEIGHTS = ("fr_tw0", "fr_tw1")
WET = "fr_wet"                 # task 0631b: the tiles' wetness 0 … 1 by the water (``maker_water``); none = dry
WET_NODE = "FR wet band"       # the wet band's Attribute node in a look's group
WET_DARK = 0.5                 # the colour x this where fully wet (wet soil, sand and grass look darker)
WET_ROUGH = 0.2                # … and this smooth (a film of water)


def _build_group(ng, look_id: str) -> None:
    lk = G.look(look_id)
    ng.nodes.clear()
    for item in list(ng.interface.items_tree):
        ng.interface.remove(item)
    ng.interface.new_socket("BSDF", in_out="OUTPUT", socket_type="NodeSocketShader")
    nodes, links = ng.nodes, ng.links
    out = nodes.new("NodeGroupOutput")
    out.location = (600, 0)
    geo = nodes.new("ShaderNodeNewGeometry")
    geo.location = (-800, 0)
    sc = nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.location = (-620, 0)
    sc.inputs["Scale"].default_value = 1.0 / lk["scale"]
    links.new(geo.outputs["Position"], sc.inputs[0])
    if lk["pattern"] == "voronoi":
        tex = nodes.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = 1.0
        fac = tex.outputs["Distance"]
    else:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1.0
        tex.inputs["Detail"].default_value = 4.0
        fac = tex.outputs["Fac"]
    tex.location = (-440, 0)
    links.new(sc.outputs["Vector"], tex.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-240, 120)
    ramp.color_ramp.elements[0].color = (*lk["a"], 1.0)
    ramp.color_ramp.elements[1].color = (*lk["b"], 1.0)
    links.new(fac, ramp.inputs["Fac"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-240, -160)
    bump.inputs["Strength"].default_value = lk["bump"]
    bump.inputs["Distance"].default_value = lk["scale"] * 0.05
    links.new(fac, bump.inputs["Height"])
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Roughness"].default_value = lk["roughness"]
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["BSDF"])
    ng[KEY] = G.key(look_id)
    ng[LOOK_TAG] = look_id


def app_look(look_id: str, kind: str) -> str:
    """The app's look that draws ``look_id``: itself when it is one of the app's, else its kind's."""
    return look_id if G.known(look_id) else G.for_kind(kind)


def group(look_id: str) -> bpy.types.ShaderNodeTree:
    """The look's node group (one output "BSDF"), made once and reused; made again in place when its look's numbers
    changed. A ValueError for an id that is not one of the app's looks (``app_look`` gives one that is)."""
    want = G.key(look_id)
    ng = next((g for g in bpy.data.node_groups if g.get(LOOK_TAG) == look_id and g.bl_idname == "ShaderNodeTree"
               and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + G.name(look_id).lower(), "ShaderNodeTree")
    if ng.get(KEY) != want:
        _build_group(ng, look_id)
    wet_band(ng)
    return ng


def wet_band(ng) -> bool:
    """Task 0631b: the water's wet band INSIDE a look's group – the tiles' ``fr_wet`` darkens its colour and smooths
    it (``WET_DARK``, ``WET_ROUGH``) on the group's own Principled: no extra closure in the terrain's material (an
    extra wet shader mixed after the slots took Cycles' closures from 96 to 108 and the render 1.4 x, prep 0631).
    Where the attribute is missing (no water near) it reads 0: the look as before. Once per group (True when added);
    a group whose output is not a Principled BSDF is left as it is."""
    nodes, links = ng.nodes, ng.links
    if nodes.get(WET_NODE) is not None:
        return False
    out = next((n for n in nodes if n.bl_idname == "NodeGroupOutput"), None)
    sock = (out.inputs.get("BSDF") or (out.inputs[0] if len(out.inputs) else None)) if out is not None else None
    if sock is None or not sock.links or sock.links[0].from_node.bl_idname != "ShaderNodeBsdfPrincipled":
        return False
    bsdf = sock.links[0].from_node
    at = nodes.new("ShaderNodeAttribute")
    at.name = WET_NODE
    at.attribute_type = "GEOMETRY"
    at.attribute_name = WET
    at.location = (bsdf.location.x - 520, bsdf.location.y - 420)
    for name, kind, wet_value, dy in (("Base Color", "RGBA", (WET_DARK, WET_DARK, WET_DARK, 1.0), 0),
                                      ("Roughness", "FLOAT", WET_ROUGH, -160)):
        inp = bsdf.inputs[name]
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = kind
        mix.location = (bsdf.location.x - 260, bsdf.location.y - 300 + dy)
        a, b, res = ((mix.inputs[6], mix.inputs[7], mix.outputs[2]) if kind == "RGBA"
                     else (mix.inputs[2], mix.inputs[3], mix.outputs[0]))
        if kind == "RGBA":
            mix.blend_type = "MULTIPLY"
        if inp.links:
            links.new(inp.links[0].from_socket, a)
        else:
            a.default_value = inp.default_value
        b.default_value = wet_value
        links.new(at.outputs["Fac"], mix.inputs["Factor"])
        links.new(res, inp)
    return True


def wet_groups(mat) -> int:
    """The wet band in every look group of the terrain's material ``mat`` (a terrain made before 0631b); returns how
    many groups got it."""
    if mat is None or mat.node_tree is None:
        return 0
    return sum(wet_band(n.node_tree) for n in mat.node_tree.nodes
               if n.bl_idname == "ShaderNodeGroup" and n.node_tree is not None and n.node_tree.library is None)


def _looks(t: T.Terrain) -> list:
    return [app_look(s.look, s.kind) for s in t.slots]


def _slot_groups(t: T.Terrain, n: int) -> list:
    """Per slot (look id drawn, its group, its key): a picker material's own group when it can be made (task 0632,
    ``ground_photo.group``), else the app's look of the slot (its own, or its kind's)."""
    from . import ground_photo
    from ..core import ground_photo as GP
    scene = getattr(bpy.context, "scene", None)
    out = []
    for s in t.slots[:n]:
        if GP.is_photo(s.look):
            ng = ground_photo.group(scene, s.look)
            if ng is not None:
                wet_band(ng)                            # task 0631b
                out.append((s.look, ng, ground_photo.key(scene, s.look)))
                continue
        lk = app_look(s.look, s.kind)
        out.append((lk, None, G.key(lk)))
    return out


def material(t: T.Terrain, mat=None, slots: int = T.SLOTS) -> bpy.types.Material:
    """The terrain's material, made (``mat`` None: a new one) or made again in place when its slots' looks changed.
    ``slots`` < 8 builds only the first slots (the render-cost measurement compares 1 with 8)."""
    drawn = _slot_groups(t, slots)
    looks = [d[0] for d in drawn]
    key = json.dumps([looks, [d[2] for d in drawn]])
    if mat is None:
        from . import maker_terrain
        mat = bpy.data.materials.new(maker_terrain.MAT)
    if mat.get(MAT_KEY) == key and mat.node_tree is not None:
        return mat
    if mat.node_tree is None:                   # (5.2.3 gives a new material its tree; use_nodes goes in 6.0)
        mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1600, 0)
    weights = []
    for i, name in enumerate(WEIGHTS):
        at = nodes.new("ShaderNodeAttribute")
        at.attribute_type = "GEOMETRY"
        at.attribute_name = name
        at.location = (-600, 300 - i * 250)
        sp = nodes.new("ShaderNodeSeparateColor")
        sp.location = (-400, 300 - i * 250)
        links.new(at.outputs["Color"], sp.inputs["Color"])
        weights += [sp.outputs["Red"], sp.outputs["Green"], sp.outputs["Blue"], at.outputs["Alpha"]]
    shader = acc = None
    for k, look_id in enumerate(looks):
        gn = nodes.new("ShaderNodeGroup")
        gn.node_tree = drawn[k][1] or group(look_id)
        gn.location = (0, -k * 200)
        gn.label = t.slots[k].name
        if shader is None:
            shader, acc = gn.outputs["BSDF"], weights[0]
            continue
        add = nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.location = (900, -k * 200 + 80)
        links.new(acc, add.inputs[0])
        links.new(weights[k], add.inputs[1])
        div = nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.use_clamp = True
        div.location = (1080, -k * 200 + 80)
        links.new(weights[k], div.inputs[0])
        links.new(add.outputs[0], div.inputs[1])
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (1260, -k * 200)
        links.new(div.outputs[0], mix.inputs["Fac"])
        links.new(shader, mix.inputs[1])
        links.new(gn.outputs["BSDF"], mix.inputs[2])
        shader, acc = mix.outputs["Shader"], add.outputs[0]
    links.new(shader, out.inputs["Surface"])
    mat[MAT_KEY] = key
    ng0 = drawn[0][1]
    mat.diffuse_color = (*(tuple(ng0["fr_ground_swatch"]) if ng0 is not None else G.swatch(looks[0])), 1.0)
    _weather(mat)
    return mat


def _weather(mat) -> None:
    """The "FR weather" group (snow, wet – ``weather_look.py``) goes after the mix again whenever the tree was made
    again, while the weather is on (otherwise its next ``apply`` wraps it): soil darkens a lot when wet."""
    from . import weather_look as WL
    mat[WL.TERRAIN_MAT] = True
    scene = getattr(bpy.context, "scene", None)
    if scene is not None and WL._active(scene) and WL.wanted(mat) and not WL.is_wrapped(mat):
        WL.node_group(*WL.needed(scene))
        WL.wrap(mat)


def slot_groups(mat) -> list:
    """The look ids of a terrain material's slot groups, in slot order (tests)."""
    if mat is None or mat.node_tree is None:
        return []
    gs = sorted((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree is not None),
                key=lambda n: -n.location.y)
    return [n.node_tree.get(LOOK_TAG) for n in gs]
