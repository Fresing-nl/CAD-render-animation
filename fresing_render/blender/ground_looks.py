"""The ground looks as shader nodes (task 0627b; one shader since task 0800): a look of ``core/ground_looks.py`` -> a
node group giving its colour, roughness, order and relief, and the terrain's one material that mixes its 8 slots' groups
by how high each ground stands (height blending).

- ``group(look_id)`` makes the look's group once ("FR ground grass" …) and reuses it while its numbers are the same
  (``core/ground_looks.key`` on the group); a group whose numbers changed is rebuilt in place. Its outputs (``OUTS``):
  Color, Roughness, **Height** (0 … 1, the look's *order*: how long the spot holds out at a border) and Normal (its own
  relief), and **Far Color** / **Far Height** from the look's small picture.
- **Near and far** (task 0800, round 3): the surface is a Mix Shader of a near shader (colour, order and relief: two
  look-ups a ground) and a far one (one look-up a ground, no relief, matt), chosen at every sample – so its factor is
  exactly 0 or 1 and Cycles works out only the one it takes. Far is: a picture point covers more than about
  ``G.FAR_AT`` on the ground (the scene's ``fr_pixel_angle``, kept by ``cameras.update_pixel_angle``), and every ray
  that does not come from the camera. Wet ground is always near (it shines).
- The pattern reads the **world position** (Geometry > Position), never the object's coordinates: every terrain tile
  is an object of its own standing at its corner, so object coordinates would start the pattern again at each tile's
  border (a seam).
- ``material(t, mat)`` – the slots' **levels** from the tiles' attributes ``fr_tz0`` (slots 0–3) / ``fr_tz1`` (4–7)
  (``core/ground_looks.levels``: spread and frayed there, no noise here), read by Attribute nodes of type GEOMETRY (Cycles
  and EEVEE); each slot's height (``core/ground_looks.heights`` is the same formula in plain Python: change both) and share.
- ``fr_tv`` = ``core/ground_looks.vary``: worn, damp, stony and bare places, per terrain point.
- ``material(t, mat, alone=k)`` – slot k's ground alone, for the faces no other ground comes near (most of a site):
  one look instead of eight, so the borders cost only where they are. Where one ground is alone both materials give the
  same numbers, so nothing shows where they meet.
- The water's wet band (task 0631b) darkens and smooths each ground's colour and roughness before its shader; the
  worker's "FR weather" wrap (snow, wet) goes between the Mix Shader and the Material Output.
- The app's own pictures are **not packed** into the project (a saved project stays small): they are found by their tag
  and their path is set again when the app stands somewhere else (``fresh_paths``, after a load); a project that leaves
  the PC takes them along (``travel_check``).
- A look id that is not one of the app's (a picker material of 0632): ``ground_photo.group``, with the same outputs.
"""

from __future__ import annotations

import contextlib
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
VARY = "fr_tv"                 # on the tiles: worn, damp, stony, bare (``core/ground_looks.vary``)
REAL = "fr_real"               # 1 where the relief is real geometry (``ground_pieces``), none = 0
OUTS = (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Height", "NodeSocketFloat"),
        ("Normal", "NodeSocketVector"))
FAR = (("Far Color", "NodeSocketColor"), ("Far Height", "NodeSocketFloat"))     # (a photo ground: its near ones)
STAND_KEY = "fr_ground_stand"    # on the small groups that work out how high a kind stands
NEAR_KEY = "fr_ground_near"      # on the node group with the near shader of a ground alone
DIST_KEY = "fr_ground_distance"        # on the node group that says near or far
MIX_GROUP = "FR terrain mix"   # the mixing itself: one group in all the terrain's mixing materials
WET = "fr_wet"                 # task 0631b: the tiles' wetness 0 … 1 by the water (``maker_water``); none = dry
WET_NODE = "FR wet band"       # the wet band's Attribute node in the terrain's material
WET_DARK = 0.5                 # the colour x this where fully wet (wet soil, sand and grass look darker)
WET_ROUGH = 0.2                # … and this smooth (a film of water)
VERSION = 5                    # raise when the terrain's material is built another way: it is made again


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

    def vec(self, op: str, a, b=None, c=None, scale=None):
        """A vector operation (its first output that is one: DOT_PRODUCT gives a number)."""
        n = self.new("ShaderNodeVectorMath", 0)
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs[1 if op in ("DOT_PRODUCT", "LENGTH") else 0]

    def attribute(self, name: str, kind: str = "GEOMETRY"):
        n = self.new("ShaderNodeAttribute", 600)
        n.attribute_type, n.attribute_name = kind, name
        return n

    def split(self, colour) -> list:
        n = self.new("ShaderNodeSeparateColor", 600)
        self.links.new(colour, n.inputs[0])
        return list(n.outputs)[:3]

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
    """``ng`` cleared, with the outputs every ground's group has; its Group Output node.
    (``far_is_near`` links the two far ones for a ground that has no small picture.)"""
    ng.nodes.clear()
    for item in list(ng.interface.items_tree):
        ng.interface.remove(item)
    for name, kind in (*OUTS, *FAR):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    return ng.nodes.new("NodeGroupOutput")


def far_is_near(ng, out) -> None:
    """A ground without a small picture: far away it reads what it reads near by."""
    for far, near in (("Far Color", "Color"), ("Far Height", "Height")):
        src = out.inputs[near]
        if src.is_linked:
            ng.links.new(src.links[0].from_socket, out.inputs[far])
        else:
            out.inputs[far].default_value = src.default_value


def _picture(path: str, colour: bool):
    """A tile picture of the app, once in the project and read from the app's own folder (not packed: ``fresh_paths``)."""
    name = "FR ground " + os.path.splitext(os.path.basename(path))[0]
    im = next((i for i in bpy.data.images if i.get(TILE) == name and i.library is None), None)
    if im is None:
        im = bpy.data.images.load(path)
        im.name, im[TILE] = name, name
        im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"                        # (the alpha is the order, not a transparency)
    return im


def fresh_paths() -> int:
    """After a load: the app's tile pictures a project names are read from where THIS app has them (a project from
    another PC, an app put somewhere else). A packed one – the project travelled – stays as it is. How many changed."""
    n = 0
    for im in bpy.data.images:
        name = im.get(TILE)
        if not name or im.library is not None or im.packed_file is not None:
            continue
        path = os.path.join(G.TILES, name[len("FR ground "):] + ".webp")
        if os.path.isfile(path) and os.path.normpath(bpy.path.abspath(im.filepath)) != os.path.normpath(path):
            im.filepath = path
            n += 1
    return n


@contextlib.contextmanager
def taken_along():
    """The app's tile pictures packed while a copy that leaves this PC is written (then read from the app again)."""
    mine = []
    for im in bpy.data.images:
        if im.get(TILE) and im.library is None and im.packed_file is None and im.users:
            try:
                im.pack()
                mine.append(im)
            except RuntimeError as e:                           # (the file is gone: the copy goes without it)
                print(f"Fresing Render: {im.name} could not go into the copy ({e})")
    try:
        yield len(mine)
    finally:
        for im in mine:
            im.unpack(method="REMOVE")


def _look_up(b, im, at, upright: bool = False):
    tex = b.new("ShaderNodeTexImage")
    tex.image = im
    if upright:                                                 # (rock also stands upright: a flat picture would smear)
        tex.projection, tex.projection_blend = "BOX", 0.3
    b.links.new(at, tex.inputs["Vector"])
    return tex


TWIN = (1.13, 0.37, 0.87)      # the second way a tile lies: turned (rad), shifted, how large


def toss(b, at):
    """A number 0 … 1 that differs at every sample (the same one for every ground: nodes alike are worked out once)."""
    n = b.new("ShaderNodeTexWhiteNoise")
    n.noise_dimensions = "3D"
    b.links.new(b.vec("SCALE", at, scale=1000.0), n.inputs["Vector"])
    return n.outputs["Value"]


def _place(b, at, lk: dict, pick):
    """Where in a look's pictures the point ``at`` (world) lies: as they lie (``pick`` 0), or turned and shifted (1). Also
    the turn's cosine and sine and the two scales. (Shader nodes, and geometry nodes for ``ground_pieces``.)"""
    turn, shift, size = TWIN
    k1, k2 = 1.0 / lk["tile"], 1.0 / (lk["tile"] * size)
    c, s = math.cos(turn), math.sin(turn)
    place = b.new("ShaderNodeCombineXYZ")
    b.put(place.inputs[0], b.vec("DOT_PRODUCT", at, b.mix("VECTOR", pick, (k1, 0, 0), (k2 * c, -k2 * s, 0))))
    b.put(place.inputs[1], b.vec("DOT_PRODUCT", at, b.mix("VECTOR", pick, (0, k1, 0), (k2 * s, k2 * c, 0))))
    if lk["upright"]:
        b.put(place.inputs[2], b.vec("DOT_PRODUCT", at, (0, 0, k1)))
    return b.vec("ADD", place.outputs[0], (shift, shift * 1.7, 0.0)), c, s, (k1, k2)


def _build_group(ng, look_id: str) -> None:
    """The look's pictures by the world position, lying one way here and turned and shifted there (which: ``fr_tv``, tossed for
    at every sample in between – half the look-ups, and no repeat to see from a crane), with worn, damp and bare places."""
    lk = G.look(look_id)
    out = new_outputs(ng)
    out.location = (600, 0)
    b = Nodes(ng)
    geo = b.new("ShaderNodeNewGeometry")
    at = geo.outputs["Position"]
    tv = b.attribute(VARY)
    worn, damp, stony = b.split(tv.outputs["Color"])
    bare = tv.outputs["Alpha"]
    pick = b.math("GREATER_THAN", b.math("MULTIPLY_ADD", stony, 3.0, -1.0), toss(b, at))
    place, c, s, k = _place(b, at, lk, pick)
    tone = b.mix("VECTOR", damp, b.mix("VECTOR", worn, (1.0, 1.0, 1.0), lk["worn"]), lk["damp"])

    def shaded(tex):
        """A picture's colour with the places' tones, and bare soil where the tufts that go first are gone."""
        col = b.vec("MULTIPLY", tex.outputs["Color"], tone)
        if lk["bare"] is None:
            return col
        gone = b.math("MULTIPLY_ADD", b.math("SUBTRACT", bare, tex.outputs["Alpha"]), 8.0, 0.0, clamp=True)
        soil = b.vec("SCALE", lk["bare"], scale=b.math("MULTIPLY_ADD", tex.outputs["Alpha"], 0.9, 0.55))
        return b.mix("VECTOR", gone, col, soil)
    near = _look_up(b, _picture(G.picture(look_id), True), place, lk["upright"])
    far = _look_up(b, _picture(G.picture(look_id, "far"), True), place, lk["upright"])
    b.put(out.inputs["Color"], shaded(near))
    b.put(out.inputs["Far Color"], shaded(far))
    b.put(out.inputs["Height"], near.outputs["Alpha"])
    b.put(out.inputs["Far Height"], far.outputs["Alpha"])
    b.put(out.inputs["Roughness"], b.math("MULTIPLY_ADD", damp, -0.4 * lk["roughness"], lk["roughness"]))
    rel = b.split(_look_up(b, _picture(G.picture(look_id, "relief"), False), place, lk["upright"]).outputs["Color"])
    # the picture's slopes as a lean of the normal, turned back (no Bump node: it works everything before it out 3 x more)
    steep = -2.0 * G.SLOPE * G.TILE_PIXELS * lk["relief"]
    deep = b.math("MULTIPLY", b.mix("FLOAT", pick, steep * k[0], steep * k[1]), b.math("MULTIPLY_ADD", stony, 0.7, 0.65))
    deep = b.math("MULTIPLY", deep, b.math("MULTIPLY_ADD", b.attribute(REAL).outputs["Fac"], -0.5, 1.0))
    uv = b.new("ShaderNodeCombineXYZ")
    for i in (0, 1):
        b.put(uv.inputs[i], b.math("MULTIPLY", b.math("SUBTRACT", rel[i], 0.5), deep))
    lean = b.new("ShaderNodeCombineXYZ")
    b.put(lean.inputs[0], b.vec("DOT_PRODUCT", uv.outputs[0], b.mix("VECTOR", pick, (1, 0, 0), (c, s, 0))))
    b.put(lean.inputs[1], b.vec("DOT_PRODUCT", uv.outputs[0], b.mix("VECTOR", pick, (0, 1, 0), (-s, c, 0))))
    b.put(out.inputs["Normal"], b.vec("NORMALIZE", b.vec("ADD", geo.outputs["Normal"], lean.outputs[0])))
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
        at = b.attribute(name)
        out += [*b.split(at.outputs["Color"]), at.outputs["Alpha"]]
    return out


def stand(b, level, order, kinds: list) -> list:
    """How high each slot stands, as sockets: ``core/ground_looks.heights`` in nodes (``b``: shader nodes here, geometry
    nodes for the solid view – ``ground_view``). ``order`` = the grounds' own (sockets), or None: level against level."""
    out = []
    for i, kind in enumerate(kinds):
        s = b.math("SUBTRACT", level[i], b.math("LESS_THAN", level[i], G.PURE))
        if order is not None:
            full = b.math("MULTIPLY", b.math("MULTIPLY", level[i], 1.0 / (G.FULL * (1.0 - G.FULL))),
                          b.math("SUBTRACT", 1.0, level[i]), clamp=True)
            s = b.math("MULTIPLY_ADD", b.math("MULTIPLY_ADD", order[i], G.rise(kind), -0.5 * G.rise(kind)), full, s)
        out.append(s)
    return out


def _stand(b, level, order, kinds: list) -> list:
    """``stand`` in the material, a small group per kind: Blender looks a whole tree over at every node made, so a big one
    makes the first stroke of a new ground wait."""
    out = []
    for lv, o, kind in zip(level, order, kinds):
        key = f"{VERSION} {G.VERSION} {kind} {G.rise(kind)}"
        ng = next((g for g in bpy.data.node_groups if g.get(STAND_KEY) == key and g.library is None), None)
        if ng is None:
            ng = bpy.data.node_groups.new(f"{GROUP_PREFIX}height {kind}", "ShaderNodeTree")
            for name, way in (("Level", "INPUT"), ("Order", "INPUT"), ("Height", "OUTPUT")):
                ng.interface.new_socket(name, in_out=way, socket_type="NodeSocketFloat")
            c = Nodes(ng)
            gin = c.new("NodeGroupInput").outputs
            c.links.new(stand(c, [gin["Level"]], [gin["Order"]], [kind])[0], c.new("NodeGroupOutput").inputs[0])
            ng[STAND_KEY] = key
        gn = b.new("ShaderNodeGroup")
        gn.node_tree = ng
        b.links.new(lv, gn.inputs["Level"])
        b.put(gn.inputs["Order"], o)
        out.append(gn.outputs[0])
    return out


def _highest(b, socks):
    top = socks[0]
    for h in socks[1:]:
        top = b.math("MAXIMUM", top, h)
    return top


def _weights(b, high) -> list:
    """How much of each shows (1 together): ``core/ground_looks.shown`` in nodes."""
    if len(high) == 1:
        return [1.0]
    if len(high) == 2:                                          # (the same numbers with less work)
        one = b.math("MULTIPLY_ADD", b.math("SUBTRACT", high[0], high[1]), 0.5 / G.BLEND, 0.5, clamp=True)
        return [one, b.math("SUBTRACT", 1.0, one)]
    floor = b.math("SUBTRACT", _highest(b, high), G.BLEND)
    w = [b.math("MAXIMUM", b.math("SUBTRACT", h, floor), 0.0) for h in high]
    acc = w[0]
    for x in w[1:]:
        acc = b.math("ADD", acc, x)
    return [b.math("DIVIDE", x, acc) for x in w]


def _sum(b, parts):
    """The sum of weight x colour."""
    s = None
    for f, v in parts:
        m = b.vec("SCALE", v, scale=f) if isinstance(f, bpy.types.NodeSocket) or f != 1.0 else v
        s = m if s is None else b.vec("ADD", s, m)
    return s


def _edge(b, high, colours, kinds, dusts) -> list:
    """Where loose ground ends on something firm or grown: the colours changed for it – dust just outside, a small shadow
    where one stands over the other (``dusts`` = each kind's plain colour)."""
    loose = [i for i, k in enumerate(kinds) if G.group_of(k) == "loose"]
    rest = [i for i in range(len(kinds)) if i not in loose]
    if not loose or not rest:
        return colours
    d = b.math("SUBTRACT", _highest(b, [high[i] for i in loose]), _highest(b, [high[i] for i in rest]))
    dust = b.math("MULTIPLY_ADD", d, 1.0 / G.DUST_REACH, 1.0, clamp=True)        # 1 at the edge, 0 DUST_REACH away
    dust = b.math("MULTIPLY", b.math("MULTIPLY", dust, dust), G.DUST)
    rim = b.math("MULTIPLY_ADD", b.math("ABSOLUTE", d), -1.0 / G.EDGE, 1.0, clamp=True)
    dark = b.math("MULTIPLY_ADD", b.math("MULTIPLY", rim, rim), -G.EDGE_DARK, 1.0)
    grown = all(G.group_of(kinds[i]) == "grown" for i in rest)
    out = list(colours)
    for i in rest:
        if not grown:
            out[i] = b.vec("SCALE", b.mix("VECTOR", dust, out[i], dusts[loose[0]]), scale=dark)
    for i in loose:
        if grown:                                               # (a tuft stands over the stones: they lie in its shadow)
            out[i] = b.vec("SCALE", out[i], scale=dark)
    return out


def _near(b, wet, colour, rough, normal):
    """The shader of ground near by, the water's wet band in it (task 0631b)."""
    bsdf = b.new("ShaderNodeBsdfPrincipled")
    dark = (WET_DARK, WET_DARK, WET_DARK, 1.0)
    b.links.new(b.mix("RGBA", wet, colour, dark, "MULTIPLY"), bsdf.inputs["Base Color"])
    b.links.new(b.mix("FLOAT", wet, rough, WET_ROUGH), bsdf.inputs["Roughness"])
    b.put(bsdf.inputs["Specular IOR Level"], b.math("MULTIPLY", wet, 0.5))       # (dry ground does not shine: richer
    b.links.new(normal, bsdf.inputs["Normal"])                                  # colours, and quicker)
    return bsdf.outputs["BSDF"]


def _one_near(b, got):
    """``_near`` for a ground alone, from one group shared by all of them (its Principled BSDF is 20 kB of a project)."""
    ng = next((g for g in bpy.data.node_groups if g.get(NEAR_KEY) == VERSION and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + "near", "ShaderNodeTree")
        for name, kind in OUTS:
            if name != "Height":
                ng.interface.new_socket(name, in_out="INPUT", socket_type=kind)
        ng.interface.new_socket("Near", in_out="OUTPUT", socket_type="NodeSocketShader")
        c = Nodes(ng)
        gin = c.new("NodeGroupInput").outputs
        c.links.new(_near(c, _wet(c), gin["Color"], gin["Roughness"], gin["Normal"]), c.new("NodeGroupOutput").inputs[0])
        ng[NEAR_KEY] = VERSION
    gn = b.new("ShaderNodeGroup")
    gn.node_tree = ng
    for name in ("Color", "Roughness", "Normal"):
        b.links.new(got[name], gn.inputs[name])
    return gn.outputs[0]


def _wet(b):
    n = b.attribute(WET)                                        # dry (0) where the tiles have no such attribute
    n.name = WET_NODE
    return n.outputs["Fac"]


def _look_node(b, t: T.Terrain, drawn: list, k: int):
    look_id, own, _key = drawn[k]
    gn = b.new("ShaderNodeGroup")
    gn.node_tree, gn.label = own or group(look_id), t.slots[k].name
    return gn.outputs


def _mix_group(t: T.Terrain, ng, mix: list, drawn: list):
    """The mixing group ``ng`` (None: a new one), made again when it does not mix every slot of ``mix`` or a kind or a look
    changed. In it the looks of the grounds of ``mix``; out the shader near by – **a shader per ground, one Mix Shader
    after the other**: a ground that does not show at a sample costs one look-up (its order), not its relief – and the
    mixed Far Color. All of it stands here once: the terrain's materials only hold this group (their nodes would be
    3.6 MB of a saved project)."""
    kinds = [s.kind for s in t.slots]
    want = {"v": [VERSION, G.VERSION], "kinds": kinds, "keys": [d[2] for d in drawn]}
    was = _built(ng) if ng is not None else {}
    if all(was.get(k) == v for k, v in want.items()) and set(mix) <= set(was.get("mix", ())):
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(MIX_GROUP, "ShaderNodeTree")
    ng.nodes.clear()
    if not len(ng.interface.items_tree):                # (kept when there: taking them out cuts the materials' links)
        ng.interface.new_socket("Near", in_out="OUTPUT", socket_type="NodeSocketShader")
        ng.interface.new_socket("Far Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    b = Nodes(ng)
    looks = [_look_node(b, t, drawn, k) for k in mix]
    kin = [kinds[k] for k in mix]
    every = _levels(b)
    level = [every[k] for k in mix]

    def get(name):
        return [o[name] for o in looks]
    high = _stand(b, level, get("Height"), kin)
    w = _weights(b, high)
    colours = _edge(b, high, get("Color"), kin, [G.look(G.for_kind(k))["swatch"] for k in kin])
    wet = _wet(b)
    near = left = None
    for f, c, r, n in zip(w, colours, get("Roughness"), get("Normal")):
        one = _near(b, wet, c, r, n)
        if near is None:
            near, left = one, f                                 # ``left`` = the weights of the ones before, together
            continue
        both = b.new("ShaderNodeMixShader")
        left = b.math("ADD", left, f)
        b.put(both.inputs[0], b.math("DIVIDE", f, b.math("MAXIMUM", left, 1e-6)) if len(mix) > 2 else f)
        b.links.new(near, both.inputs[1])
        b.links.new(one, both.inputs[2])
        near = both.outputs[0]
    go = b.new("NodeGroupOutput")
    b.links.new(near, go.inputs["Near"])
    far = _weights(b, _stand(b, level, get("Far Height"), kin))
    b.links.new(_sum(b, zip(far, get("Far Color"))), go.inputs["Far Color"])
    ng[MAT_KEY] = json.dumps({**want, "mix": list(mix)})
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
    with 8). Only the grounds the terrain has (``used``) are mixed: one that is painted for the first time makes the
    mixing group again; one painted over everywhere stays in until then."""
    drawn = _slot_groups(t, T.SLOTS)
    mix = [k for k in used(t) if k < slots] or [0]
    if alone is None and slots == 1:
        alone = 0
    # a ground nobody painted yet has no face: only its colour in the solid view, no look (each is 170 kB of a project)
    full = alone is None or alone in used(t) or drawn[alone][1] is not None
    if not full and mat is not None and _built(mat).get("full") and _built(mat).get("keys") == [d[2] for d in drawn]:
        return mat                                              # (painted over everywhere: it stays until the next change)
    key = json.dumps({"v": [VERSION, G.VERSION], "looks": [d[0] for d in drawn], "keys": [d[2] for d in drawn],
                      "alone": alone, "full": full})
    if mat is None:
        from . import maker_terrain
        mat = bpy.data.materials.new(maker_terrain.MAT)
    ng = None
    if alone is None:
        ng = _mix_group(t, mixer(like) or mixer(mat), mix, drawn)
    if mat.node_tree is not None and mat.get(MAT_KEY) == key and mixer(mat) == ng:
        return mat
    if mat.node_tree is None:                   # (5.2.3 gives a new material its tree; use_nodes goes in 6.0)
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = Nodes(nt)
    if not full:
        sh = b.new("ShaderNodeBsdfDiffuse")
        sh.inputs[0].default_value = (*G.swatch(drawn[alone][0]), 1.0)
        b.links.new(sh.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
        mat[MAT_KEY] = key
        mat.diffuse_color = sh.inputs[0].default_value
        return mat
    if ng is None:
        got = _look_node(b, t, drawn, alone)
        near = _one_near(b, got)
    else:
        gm = b.new("ShaderNodeGroup")
        gm.node_tree, gm.name = ng, MIX_GROUP
        got = gm.outputs
        near = got["Near"]
    far = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(got["Far Color"], far.inputs["Color"])
    both = b.new("ShaderNodeMixShader")
    dist = b.new("ShaderNodeGroup")
    dist.node_tree = _distance()
    b.links.new(dist.outputs[0], both.inputs[0])
    b.links.new(near, both.inputs[1])
    b.links.new(far.outputs["BSDF"], both.inputs[2])
    out = b.new("ShaderNodeOutputMaterial")
    out.location.x += 300
    b.links.new(both.outputs[0], out.inputs["Surface"])
    mat[MAT_KEY] = key
    ng0 = drawn[0][1]
    mat.diffuse_color = (*(tuple(ng0["fr_ground_swatch"]) if ng0 is not None else G.swatch(drawn[0][0])), 1.0)
    _weather(mat)
    return mat


def _distance():
    """The node group whose one output is 1 where the small pictures are all one can see, else 0 – never in between (then
    Cycles works out only one)."""
    ng = next((g for g in bpy.data.node_groups if g.get(DIST_KEY) == [VERSION, G.VERSION] and g.library is None), None)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(GROUP_PREFIX + "distance", "ShaderNodeTree")
    ng.interface.new_socket("Far", in_out="OUTPUT", socket_type="NodeSocketFloat")
    b = Nodes(ng)
    wet = _wet(b)
    path = b.new("ShaderNodeLightPath")
    cam = b.new("ShaderNodeCameraData")
    covers = b.math("MULTIPLY", cam.outputs["View Distance"], b.attribute("fr_pixel_angle", "VIEW_LAYER").outputs["Fac"])
    any_ = toss(b, b.new("ShaderNodeNewGeometry").outputs["Position"])
    at = b.math("MULTIPLY_ADD", any_, 0.7 * G.FAR_AT, 0.65 * G.FAR_AT)
    far = b.math("MAXIMUM", b.math("GREATER_THAN", covers, at), b.math("SUBTRACT", 1.0, path.outputs["Is Camera Ray"]))
    b.links.new(b.math("MULTIPLY", far, b.math("LESS_THAN", wet, 0.02)), b.new("NodeGroupOutput").inputs[0])
    ng[DIST_KEY] = [VERSION, G.VERSION]
    return ng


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
    """The look ids a terrain material was made from, in slot order ([]: not one of the terrain's)."""
    return list(_built(mat).get("looks") or ()) if mat is not None else []
