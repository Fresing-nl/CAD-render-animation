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
import math
import os

import bpy

from ..core import ground_looks as G
from ..core import terrain as T

GROUP_PREFIX = "FR ground "
KEY = "fr_ground_key"          # on a look's node group: ``G.key`` of what it was made from
LOOK_TAG = "fr_ground_look"    # on a look's node group: its look id
TILE = "fr_ground_tile"        # on a picture: which of the app's tile pictures it is
MAT_KEY = "fr_terrain_key"     # on the terrain's material: the slots' looks it was made from
LEVELS = ("fr_tz0", "fr_tz1")  # on the tiles: the slots' levels (task 0800; the drawn shares stay ``fr_tw0`` / 1)
OUTS = (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Height", "NodeSocketFloat"),
        ("Normal", "NodeSocketVector"))
MIX_GROUP = "FR terrain mix"   # the mixing itself: one group in all the terrain's mixing materials
WET = "fr_wet"                 # task 0631b: the tiles' wetness 0 … 1 by the water (``maker_water``); none = dry
WET_NODE = "FR wet band"       # the wet band's Attribute node in the terrain's material
WET_DARK = 0.5                 # the colour x this where fully wet (wet soil, sand and grass look darker)
WET_ROUGH = 0.2                # … and this smooth (a film of water)
VERSION = 3                    # raise when the terrain's material is built another way: it is made again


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


def _picture(path: str, colour: bool):
    """A tile picture of the app, once in the project and packed into it: the project draws the same on any PC."""
    name = "FR ground " + os.path.splitext(os.path.basename(path))[0]
    im = next((i for i in bpy.data.images if i.get(TILE) == name and i.library is None), None)
    if im is None:
        im = bpy.data.images.load(path)
        im.name, im[TILE] = name, name
        im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        im.pack()
    return im


def _look_up(b, im, at, upright: bool = False):
    tex = b.new("ShaderNodeTexImage")
    tex.image = im
    if upright:                                                 # (rock also stands upright: a flat picture would smear)
        tex.projection, tex.projection_blend = "BOX", 0.3
    b.links.new(at, tex.inputs["Vector"])
    return tex.outputs["Color"]


TWINS = ((0.0, 0.0, 1.0), (1.13, 0.37, 0.87))      # the two ways a tile lies: turned (rad), shifted, how large


def _build_group(ng, look_id: str) -> None:
    """The look's tile pictures by the world position, each read twice – as it lies, and turned and shifted –, one slow
    noise going from one to the other (no repeat to see from a crane) and shading the colour a little."""
    lk = G.look(look_id)
    out = new_outputs(ng)
    out.location = (600, 0)
    b = Nodes(ng)
    geo = b.new("ShaderNodeNewGeometry")
    at = geo.outputs["Position"]
    slow = b.new("ShaderNodeTexNoise")
    slow.noise_dimensions = "2D"
    slow.inputs["Scale"].default_value = 0.55 / lk["tile"]
    slow.inputs["Detail"].default_value = 1.0
    b.links.new(at, slow.inputs["Vector"])
    part = b.math("MULTIPLY_ADD", slow.outputs["Fac"], 7.0, -3.0, clamp=True)
    toss = b.new("ShaderNodeTexWhiteNoise")                     # (one of the two, tossed for at every sample: half the
    toss.noise_dimensions = "3D"                                # look-ups, and the samples add up to the same blend)
    fine = b.new("ShaderNodeVectorMath")
    fine.operation = "SCALE"
    fine.inputs["Scale"].default_value = 1000.0
    b.links.new(at, fine.inputs[0])
    b.links.new(fine.outputs[0], toss.inputs["Vector"])
    pick = b.math("GREATER_THAN", part, toss.outputs["Value"])
    places = []
    for turn, shift, size in TWINS:
        m = b.new("ShaderNodeMapping")
        m.inputs["Scale"].default_value = (1.0 / (lk["tile"] * size),) * 3
        m.inputs["Rotation"].default_value = (0.0, 0.0, turn)
        m.inputs["Location"].default_value = (shift, shift * 1.7, 0.0)
        b.links.new(at, m.inputs["Vector"])
        places.append(m.outputs["Vector"])
    place = b.mix("VECTOR", pick, *places)
    colour, height = _picture(G.picture(look_id, "colour"), True), _picture(G.picture(look_id, "height"), False)
    c = _look_up(b, colour, place, lk["upright"])
    shade = b.new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    b.links.new(c, shade.inputs[0])
    b.put(shade.inputs["Scale"], b.math("MULTIPLY_ADD", slow.outputs["Fac"], 0.7, 0.65))
    b.put(out.inputs["Color"], shade.outputs[0])
    b.put(out.inputs["Roughness"], lk["roughness"])
    sp = b.new("ShaderNodeSeparateColor")
    b.links.new(_look_up(b, height, place, lk["upright"]), sp.inputs[0])
    b.put(out.inputs["Height"], sp.outputs[0])
    leans = []
    for turn, _shift, size in TWINS:                            # the picture's slopes as a lean of the normal, turned back
        k = -2.0 * G.SLOPE * G.TILE_PIXELS * lk["relief"] / (lk["tile"] * size)
        u, v = (b.math("MULTIPLY_ADD", sp.outputs[i], k, -0.5 * k) for i in (1, 2))
        xy = b.new("ShaderNodeCombineXYZ")
        b.put(xy.inputs[0], b.math("MULTIPLY_ADD", u, math.cos(turn), b.math("MULTIPLY", v, math.sin(turn))))
        b.put(xy.inputs[1], b.math("MULTIPLY_ADD", v, math.cos(turn), b.math("MULTIPLY", u, -math.sin(turn))))
        leans.append(xy.outputs[0])
    lean = b.new("ShaderNodeVectorMath")
    lean.operation = "ADD"
    b.links.new(geo.outputs["Normal"], lean.inputs[0])
    b.links.new(b.mix("VECTOR", pick, *leans), lean.inputs[1])
    one = b.new("ShaderNodeVectorMath")
    one.operation = "NORMALIZE"
    b.links.new(lean.outputs[0], one.inputs[0])
    b.put(out.inputs["Normal"], one.outputs[0])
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


def stand(b, level, height, chans, slots: list, grain=None) -> list:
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
        if grain is not None and G.group_of(kind) == "loose":
            s = b.math("MULTIPLY_ADD", grain, G.GRAIN, s)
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


def _grains(b, position):
    """Where single grains and small heaps of loose ground lie, and how high (0 … 1)."""
    m = b.new("ShaderNodeVectorMath")
    m.operation = "SCALE"
    m.inputs["Scale"].default_value = 1.0 / G.GRAINS_TILE
    b.links.new(position, m.inputs[0])
    return _look_up(b, _picture(os.path.join(G.TILES, "grains_height.jpg"), False), m.outputs[0])


def _mix_group(t: T.Terrain, ng, mix: list, relief: list):
    """The mixing group ``ng`` (None: a new one), made again when it does not mix every slot of ``mix`` or a kind
    changed: every slot's looks in, the mixed Color, Roughness and Normal out. Only the slots of ``mix`` are used in it
    (Cycles and EEVEE leave out what nothing reads)."""
    kinds = [s.kind for s in t.slots]
    was = _built(ng) if ng is not None else {}
    if was.get("v") == [VERSION, G.VERSION] and was.get("kinds") == kinds \
            and was.get("relief") == relief and set(mix) <= set(was.get("mix", ())):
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
    geo = b.new("ShaderNodeNewGeometry", 900).outputs
    loose = [i for i, k in enumerate(mix) if G.group_of(kinds[k]) == "loose"]
    chans = fray(b, geo["Position"])
    high = stand(b, [every[k] for k in mix], [gin[f"Height {k + 1}"] for k in mix], chans, slots,
                 _grains(b, geo["Position"]) if loose else None)
    top = high[0]
    for h in high[1:]:
        top = b.math("MAXIMUM", top, h)
    floor = b.math("SUBTRACT", top, G.BLEND)
    w = [b.math("MAXIMUM", b.math("SUBTRACT", h, floor), 0.0) for h in high]
    acc = w[0]
    for x in w[1:]:
        acc = b.math("ADD", acc, x)
    w = [b.math("DIVIDE", x, acc) for x in w]                   # how much of each shows: 1 together
    def total(parts):
        """The sum of (weight, socket) as numbers."""
        s = None
        for f, v in parts:
            s = b.math("MULTIPLY", f, v) if s is None else b.math("MULTIPLY_ADD", f, v, s)
        return s

    def vectors(parts):
        """… and as vectors (colours too)."""
        s = None
        for f, v in parts:
            m = b.new("ShaderNodeVectorMath")
            m.operation = "SCALE"
            b.put(m.inputs[0], v)
            b.put(m.inputs["Scale"], f)
            if s is not None:
                a = b.new("ShaderNodeVectorMath")
                a.operation = "ADD"
                b.links.new(s, a.inputs[0])
                b.links.new(m.outputs[0], a.inputs[1])
                m = a
            s = m.outputs[0]
        return s
    lv = [every[k] for k in mix]
    colours = [gin[f"Color {k + 1}"] for k in mix]
    names = ("Color", "Roughness", "Normal")
    out = {"Color": vectors(zip(w, colours)), "Roughness": total((f, gin[f"Roughness {k + 1}"]) for f, k in zip(w, mix))}
    # where they meet each takes on a little of the other's colour (0 where one is alone)
    meet = b.math("SUBTRACT", 1.0, total((x, x) for x in lv), clamp=True)
    out["Color"] = b.mix("RGBA", b.math("MULTIPLY", meet, G.TINT), out["Color"], vectors(zip(lv, colours)))
    # the relief: every ground's own, and the edge of loose ground's thickness – it stands and falls with the heights of
    # the grounds it lies between, whose slopes their normals tell (no Bump node: it does all of this three times more)
    normals = [gin[f"Normal {k + 1}"] for k in mix]
    parts = list(zip(w, normals))
    if loose and len(mix) > 1:
        some = total((w[i], b.math("SUBTRACT", 1.0, w[i])) for i in loose)       # 0 where it is closed or gone
        for i, k in enumerate(mix):
            steep = G.THICK / G.BLEND * G.rise(kinds[k]) / (relief[k] or 0.03)
            f = b.math("MULTIPLY", b.math("MULTIPLY", some, 4.0 * steep if i in loose else -4.0 * steep),
                       b.math("MULTIPLY", lv[i], b.math("SUBTRACT", 1.0, lv[i])))
            d = b.new("ShaderNodeVectorMath")
            d.operation = "SUBTRACT"
            b.links.new(normals[i], d.inputs[0])
            b.links.new(geo["Normal"], d.inputs[1])
            parts.append((f, d.outputs[0]))
    one = b.new("ShaderNodeVectorMath")
    one.operation = "NORMALIZE"
    b.links.new(vectors(parts), one.inputs[0])
    out["Normal"] = one.outputs[0]
    go = b.new("NodeGroupOutput")
    for n in names:
        b.links.new(out[n], go.inputs[n])
    ng[MAT_KEY] = json.dumps({"v": [VERSION, G.VERSION], "kinds": kinds, "mix": list(mix), "relief": relief})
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
        ng = _mix_group(t, mixer(like) or mixer(mat), mix,
                        [None if d[1] is not None else G.look(d[0])["relief"] for d in drawn])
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
