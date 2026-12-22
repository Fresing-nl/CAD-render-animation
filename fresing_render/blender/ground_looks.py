"""The ground looks as shader nodes (task 0627b; one shader since task 0800): a look of ``core/ground_looks.py`` -> a
node group giving its colour, roughness and height, and the terrain's one material that mixes its 8 slots' groups by
how high each ground stands (height blending) and feeds ONE Principled BSDF.

- ``group(look_id)`` makes the look's group once ("FR ground grass" …) and reuses it while its numbers are the same
  (``core/ground_looks.key`` on the group); a group whose numbers changed is rebuilt in place. Its outputs (``OUTS``):
  Color, Roughness, **Height** (0 … 1: what decides a border) and Normal (its own bump). Each look bumps itself: one
  bump over the mixed height works the whole mix out three times more (measured: 2.2 x a border's render time, not 1.5).
- The pattern reads the **world position** (Geometry > Position), never the object's coordinates: every terrain tile
  is an object of its own standing at its corner, so object coordinates would start the pattern again at each tile's
  border (a seam).
- ``material(t, mat)`` – the slots' **levels** from the tiles' attributes ``fr_tz0`` (slots 0–3) / ``fr_tz1`` (4–7)
  (``core/ground_looks.levels``), read by Attribute nodes of type GEOMETRY (Cycles and EEVEE); one frayed noise; each
  slot's height (``core/ground_looks.heights`` is the same formula in plain Python: change both) and share.
- ``material(t, mat, alone=k)`` – slot k's ground alone, for the faces no other ground comes near (most of a site):
  one look instead of eight, so the borders cost only where they are. Where one ground is alone both materials give the
  same numbers, so nothing shows where they meet.
- The water's wet band (task 0631b) darkens and smooths the mixed colour and roughness once, before the Principled; the
  worker's "FR weather" wrap (snow, wet) goes between the Principled and the Material Output.
- A look id that is not one of the app's (a picker material of 0632): ``ground_photo.group``, with the same outputs.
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
LEVELS = ("fr_tz0", "fr_tz1")  # on the tiles: the slots' levels (task 0800; the drawn shares stay ``fr_tw0`` / 1)
OUTS = (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Height", "NodeSocketFloat"),
        ("Normal", "NodeSocketVector"))
MIX_GROUP = "FR terrain mix"   # the mixing itself: one group in all the terrain's mixing materials
WET = "fr_wet"                 # task 0631b: the tiles' wetness 0 … 1 by the water (``maker_water``); none = dry
WET_NODE = "FR wet band"       # the wet band's Attribute node in the terrain's material
WET_DARK = 0.5                 # the colour x this where fully wet (wet soil, sand and grass look darker)
WET_ROUGH = 0.2                # … and this smooth (a film of water)
VERSION = 2                    # raise when the terrain's material is built another way: it is made again


class Nodes:
    """Small helpers to write a node tree: every call makes a node and gives its output socket."""

    def __init__(self, tree):
        self.nodes, self.links = tree.nodes, tree.links
        self.x = -1400

    def new(self, kind: str, y: float = 0.0):
        n = self.nodes.new(kind)
        self.x += 24
        n.location = (self.x, y)
        return n

    def put(self, sock, v) -> None:
        if isinstance(v, bpy.types.NodeSocket):
            self.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op: str, a, b=None, c=None, clamp=False):
        n = self.new("ShaderNodeMath", -500)
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, kind: str, fac, a, b, blend: str = "MIX"):
        n = self.new("ShaderNodeMix", 300)
        n.data_type = kind
        i, o = {"FLOAT": (2, 0), "VECTOR": (4, 1), "RGBA": (6, 2)}[kind]
        if kind == "RGBA":
            n.blend_type = blend
        self.put(n.inputs[0], fac)
        self.put(n.inputs[i], a)
        self.put(n.inputs[i + 1], b)
        return n.outputs[o]


def new_outputs(ng):
    """``ng`` cleared, with the outputs every ground's group has; its Group Output node."""
    ng.nodes.clear()
    for item in list(ng.interface.items_tree):
        ng.interface.remove(item)
    for name, kind in OUTS:
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    return ng.nodes.new("NodeGroupOutput")


def _build_group(ng, look_id: str) -> None:
    lk = G.look(look_id)
    out = new_outputs(ng)
    out.location = (600, 0)
    b = Nodes(ng)
    sc = b.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs["Scale"].default_value = 1.0 / lk["scale"]
    b.links.new(b.new("ShaderNodeNewGeometry").outputs["Position"], sc.inputs[0])
    if lk["pattern"] == "voronoi":
        tex = b.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = 1.0
        fac = tex.outputs["Distance"]
        height = b.math("SUBTRACT", 1.0, fac, clamp=True)      # a stone's middle is its top
    else:
        tex = b.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1.0
        tex.inputs["Detail"].default_value = 4.0
        fac = tex.outputs["Fac"]
        height = b.math("MULTIPLY_ADD", fac, 2.0, -0.5, clamp=True)     # (its numbers lie round 0.5 ± 0.1)
    b.links.new(sc.outputs["Vector"], tex.inputs["Vector"])
    ramp = b.new("ShaderNodeValToRGB", 200)
    ramp.color_ramp.elements[0].color = (*lk["a"], 1.0)
    ramp.color_ramp.elements[1].color = (*lk["b"], 1.0)
    b.links.new(fac, ramp.inputs["Fac"])
    relief = height if lk["pattern"] == "voronoi" else fac
    b.put(out.inputs["Color"], ramp.outputs["Color"])
    b.put(out.inputs["Roughness"], lk["roughness"])
    b.put(out.inputs["Height"], height)
    bump = b.new("ShaderNodeBump", -200)
    bump.inputs["Strength"].default_value = lk["bump"]
    bump.inputs["Distance"].default_value = lk["scale"] * 0.05
    b.put(bump.inputs["Height"], relief)
    b.put(out.inputs["Normal"], bump.outputs["Normal"])
    ng[KEY] = G.key(look_id)
    ng[LOOK_TAG] = look_id


def app_look(look_id: str, kind: str) -> str:
    """The app's look that draws ``look_id``: itself when it is one of the app's, else its kind's."""
    return look_id if G.known(look_id) else G.for_kind(kind)


def group(look_id: str) -> bpy.types.ShaderNodeTree:
    """The look's node group (outputs ``OUTS``), made once and reused; made again in place when its look's numbers
    changed. A ValueError for an id that is not one of the app's looks (``app_look`` gives one that is)."""
    want = G.key(look_id)
    ng = next((g for g in bpy.data.node_groups if g.get(LOOK_TAG) == look_id and g.bl_idname == "ShaderNodeTree"
               and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + G.name(look_id).lower(), "ShaderNodeTree")
    if ng.get(KEY) != want:
        _build_group(ng, look_id)
    return ng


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
                out.append((s.look, ng, ground_photo.key(scene, s.look)))
                continue
        lk = app_look(s.look, s.kind)
        out.append((lk, None, G.key(lk)))
    return out


def _levels(b: Nodes) -> list:
    """The 8 slots' levels, from the tiles' attributes."""
    out = []
    for name in LEVELS:
        at = b.new("ShaderNodeAttribute", 600)
        at.attribute_type = "GEOMETRY"
        at.attribute_name = name
        sp = b.new("ShaderNodeSeparateColor", 600)
        b.links.new(at.outputs["Color"], sp.inputs["Color"])
        out += [sp.outputs["Red"], sp.outputs["Green"], sp.outputs["Blue"], at.outputs["Alpha"]]
    return out


def stand(b, level, height, chans, slots: list) -> list:
    """How high each of the ``slots`` [(slot number, kind)] stands, as sockets: ``core/ground_looks.heights`` in nodes
    (``b``: shader nodes here, geometry nodes for the solid view – ``ground_view``). ``height`` = the grounds' own
    heights (sockets, or 0.5), ``chans`` = the noise's three channels, each with 0.5 taken off."""
    mids = [b.math("MULTIPLY", b.math("MULTIPLY", v, 4.0), b.math("SUBTRACT", 1.0, v)) for v in level]
    m, made = {}, None
    for i, (_k, kind) in enumerate(slots):
        if G.group_of(kind) == "made":
            worn = b.math("MULTIPLY_ADD", b.math("MULTIPLY", chans[0], G.MADE_FRAY), mids[i], level[i])
            m[i] = b.math("MULTIPLY_ADD", worn, 0.5 / G.MADE_EDGE, (G.MADE_EDGE - 0.5) * 0.5 / G.MADE_EDGE, clamp=True)
            made = m[i] if made is None else b.math("ADD", made, m[i], clamp=True)
    out = []
    for i, (k, kind) in enumerate(slots):
        if i in m:
            out.append(b.math("MULTIPLY_ADD", m[i], 1.0 + G.MADE_LEVEL, -1.0))
            continue
        d = G.fray_direction(k)
        s = b.math("MULTIPLY_ADD", chans[0], G.FRAY * d[0], b.math("MULTIPLY", chans[1], G.FRAY * d[1]))
        s = b.math("MULTIPLY_ADD", chans[2], G.FRAY * d[2], s)
        if isinstance(height[i], bpy.types.NodeSocket):
            s = b.math("MULTIPLY_ADD", b.math("SUBTRACT", height[i], 0.5), G.rise(kind), s)
        if made is not None and G.group_of(kind) == "loose":
            s = b.math("MULTIPLY_ADD", made, b.math("MULTIPLY_ADD", s, -G.MADE_CALM, G.MADE_LIFT), s)
        s = b.math("MULTIPLY_ADD", s, mids[i], level[i])
        s = b.math("SUBTRACT", s, b.math("LESS_THAN", level[i], G.PURE))
        if made is not None and G.group_of(kind) == "firm":
            s = b.math("MULTIPLY_ADD", made, -2.0, s)
        out.append(s)
    return out


def fray(b, position) -> list:
    """The frayed noise's three channels, each with 0.5 taken off (world x and y: it never moves, no seam)."""
    tex = b.new("ShaderNodeTexNoise", 900)
    tex.noise_dimensions = "2D"
    tex.inputs["Roughness"].default_value = G.FRAY_ROUGH
    tex.inputs["Scale"].default_value = 1.0 / G.FRAY_SIZE
    tex.inputs["Detail"].default_value = G.FRAY_DETAIL
    b.links.new(position, tex.inputs["Vector"])
    off = b.new("ShaderNodeVectorMath", 900)
    off.operation = "SUBTRACT"
    off.inputs[1].default_value = (0.5, 0.5, 0.5)
    b.links.new(tex.outputs["Color"], off.inputs[0])
    sep = b.new("ShaderNodeSeparateXYZ", 900)
    b.links.new(off.outputs[0], sep.inputs[0])
    return list(sep.outputs)[:3]


def _mix_group(t: T.Terrain, ng, mix: list):
    """The mixing group ``ng`` (None: a new one), made again when it does not mix every slot of ``mix`` or a kind
    changed: every slot's looks in, the mixed Color, Roughness and Normal out. Only the slots of ``mix`` are used in it
    (Cycles and EEVEE leave out what nothing reads)."""
    kinds = [s.kind for s in t.slots]
    was = _built(ng) if ng is not None else {}
    if was.get("v") == [VERSION, G.VERSION] and was.get("kinds") == kinds and set(mix) <= set(was.get("mix", ())):
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(MIX_GROUP, "ShaderNodeTree")
    ng.nodes.clear()
    if not len(ng.interface.items_tree):                # (kept when there: taking them out cuts the materials' links)
        for k in range(T.SLOTS):
            for name, kind in OUTS:
                ng.interface.new_socket(f"{name} {k + 1}", in_out="INPUT", socket_type=kind)
        for name, kind in OUTS:
            if name != "Height":
                ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    b = Nodes(ng)
    gin = b.new("NodeGroupInput").outputs
    slots = [(k, kinds[k]) for k in mix]
    every = _levels(b)
    chans = fray(b, b.new("ShaderNodeNewGeometry", 900).outputs["Position"])
    high = stand(b, [every[k] for k in mix], [gin[f"Height {k + 1}"] for k in mix], chans, slots)
    top = high[0]
    for h in high[1:]:
        top = b.math("MAXIMUM", top, h)
    floor = b.math("SUBTRACT", top, G.BLEND)
    w = [b.math("MAXIMUM", b.math("SUBTRACT", h, floor), 0.0) for h in high]
    names = {"Color": "RGBA", "Roughness": "FLOAT", "Normal": "VECTOR"}
    out, acc = {n: gin[f"{n} {mix[0] + 1}"] for n in names}, w[0]
    for i, k in enumerate(mix[1:], 1):
        acc = b.math("ADD", acc, w[i])
        f = b.math("DIVIDE", w[i], acc, clamp=True)
        for n, kind in names.items():
            out[n] = b.mix(kind, f, out[n], gin[f"{n} {k + 1}"])
    one = b.new("ShaderNodeVectorMath")
    one.operation = "NORMALIZE"
    b.links.new(out["Normal"], one.inputs[0])
    out["Normal"] = one.outputs[0]
    go = b.new("NodeGroupOutput")
    for n in names:
        b.links.new(out[n], go.inputs[n])
    ng[MAT_KEY] = json.dumps({"v": [VERSION, G.VERSION], "kinds": kinds, "mix": list(mix)})
    return ng


def used(t: T.Terrain, win=None) -> list:
    """The slots the terrain's ground shows anywhere, kept on the terrain: only what changed (``win``) is looked at
    again, and a slot once used stays (``material``)."""
    have = t.__dict__.setdefault("_fr_used", set())
    if win is not None or not have:
        w = win or t.whole()
        for k in range(T.SLOTS):
            if k not in have and t.shares[k][w].max() > 0.0:
                have.add(k)
    return sorted(have)


def _built(mat) -> dict:
    """What the material was made from ({}: not made here, or by an older version)."""
    try:
        d = json.loads(mat.get(MAT_KEY) or "{}")
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def mixer(mat):
    """The mixing group of a terrain material (None: it has none)."""
    if mat is None or mat.node_tree is None:
        return None
    return next((n.node_tree for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"
                 and n.name == MIX_GROUP and n.node_tree is not None), None)


def material(t: T.Terrain, mat=None, slots: int = T.SLOTS, alone: int | None = None,
             like=None) -> bpy.types.Material:
    """The terrain's material, made (``mat`` None: a new one) or made again in place when its slots' looks changed.
    ``alone`` = k: slot k's ground by itself (the faces no other ground comes near); ``like`` = the material whose
    mixing group this one shares. ``slots`` < 8 mixes only the first slots (the render-cost measurement compares 1
    with 8). Every slot's group is in the material, but only the grounds the terrain has (``used``) are mixed: one that
    is painted for the first time makes the mixing group again; one painted over everywhere stays in until then."""
    drawn = _slot_groups(t, T.SLOTS)
    mix = [k for k in used(t) if k < slots] or [0]
    if alone is None and slots == 1:
        alone = 0
    key = json.dumps({"v": [VERSION, G.VERSION], "looks": [d[0] for d in drawn], "keys": [d[2] for d in drawn],
                      "alone": alone})
    if mat is None:
        from . import maker_terrain
        mat = bpy.data.materials.new(maker_terrain.MAT)
    ng = None
    if alone is None:
        ng = _mix_group(t, mixer(like) or mixer(mat), mix)
    if mat.node_tree is not None and mat.get(MAT_KEY) == key and mixer(mat) == ng:
        return mat
    if mat.node_tree is None:                   # (5.2.3 gives a new material its tree; use_nodes goes in 6.0)
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = Nodes(nt)
    groups = []
    for k, (look_id, own, _key) in enumerate(drawn):
        gn = b.nodes.new("ShaderNodeGroup")
        gn.node_tree = own or group(look_id)
        gn.location = (-1800, -k * 200)
        gn.label = t.slots[k].name
        groups.append(gn)
    if ng is None:
        got = groups[alone].outputs
    else:
        gm = b.new("ShaderNodeGroup")
        gm.node_tree, gm.name = ng, MIX_GROUP
        for k, gn in enumerate(groups):
            for name, _kind in OUTS:
                b.links.new(gn.outputs[name], gm.inputs[f"{name} {k + 1}"])
        got = gm.outputs
    wet = b.new("ShaderNodeAttribute", -900)            # task 0631b: dry (0) where the tiles have no such attribute
    wet.name, wet.attribute_type, wet.attribute_name = WET_NODE, "GEOMETRY", WET
    colour = b.mix("RGBA", wet.outputs["Fac"], got["Color"], (WET_DARK, WET_DARK, WET_DARK, 1.0), "MULTIPLY")
    rough = b.mix("FLOAT", wet.outputs["Fac"], got["Roughness"], WET_ROUGH)
    bsdf = b.new("ShaderNodeBsdfPrincipled")
    b.links.new(colour, bsdf.inputs["Base Color"])
    b.links.new(rough, bsdf.inputs["Roughness"])
    b.links.new(got["Normal"], bsdf.inputs["Normal"])
    out = b.new("ShaderNodeOutputMaterial")
    out.location.x += 300
    b.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat[MAT_KEY] = key
    ng0 = drawn[0][1]
    mat.diffuse_color = (*(tuple(ng0["fr_ground_swatch"]) if ng0 is not None else G.swatch(drawn[0][0])), 1.0)
    _weather(mat)
    return mat


def _weather(mat) -> None:
    """The "FR weather" group (snow, wet – ``weather_look.py``) goes after the Principled again whenever the tree was made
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
    return [n.node_tree[LOOK_TAG] for n in gs if LOOK_TAG in n.node_tree]
