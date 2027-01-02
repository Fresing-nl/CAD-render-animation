"""The ground looks as shader nodes (task 0627b; one shader since task 0800): a look of ``core/ground_looks.py`` -> a
node group giving its colour, roughness, order and relief, and the terrain's one material that mixes its 8 slots' groups
by how high each ground stands.

- ``group(look_id)`` makes the look's group once ("FR ground grass" …) and reuses it while its numbers are the same
  (``core/ground_looks.key`` on the group); a group whose numbers changed is rebuilt in place. Its outputs (``OUTS``):
  Color, Roughness, **Height** (0 … 1, the look's *order*: how long the spot holds out at a border) and Normal (its own
  relief), and **Far Color** / **Far Height** from the look's small picture.
- **Work out only what a sample takes** (task 0800): every choice is a Mix Shader whose factor is exactly 0 or 1, so
  Cycles leaves the other side out. Near or far (a picture point covers more than about ``G.FAR_AT`` on the ground, by the
  scene's ``fr_pixel_angle``, kept by ``cameras.update_pixel_angle``): two look-ups a ground and its relief, or one and
  no relief; wet ground is always near (it shines). Light on its way to something else takes a plain colour, no picture. Which
  of two grounds, and which way its picture lies, is a **toss** per sample (``toss``): the samples of a picture point
  average to the mix, and a sample never pays for both.
- The pattern reads the **world position** (Geometry > Position), never the object's coordinates: every terrain tile
  is an object of its own standing at its corner, so object coordinates would start the pattern again at each tile's
  border (a seam).
- ``material(t, mat)`` – the slots' **levels** from the tiles' attributes ``fr_tz0`` (slots 0–3) / ``fr_tz1`` (4–7)
  (``core/ground_looks.bases``: ``levels``, spread and frayed, with every sum a terrain point can do already done), read by
  Attribute nodes of type GEOMETRY (Cycles and EEVEE); a slot's height is that number + rise x order
  (``core/ground_looks.heights`` is the same formula in plain Python: change both), and the highest shows.
- ``fr_tt`` = ``core/ground_looks.tints``: what the colours are multiplied by at a terrain point (worn, damp places).
- ``material(t, mat, alone=k)`` – slot k's ground alone, for the faces no other ground comes near (most of a site):
  one look instead of eight, so the borders cost only where they are. Where one ground is alone both materials give the
  same numbers, so nothing shows where they meet.
- The water's wet band (task 0631b) darkens and smooths each ground's colour and roughness before its shader; the
  worker's "FR weather" wrap (snow, wet) goes between the Mix Shader and the Material Output.
- The app's own pictures are **not packed** into the project (a saved project stays small): they are found by their tag
  and their path is set again when the app stands somewhere else (``fresh_paths``, after a load); a project that leaves
  the PC takes them along (``travel_check``).
- On the sea's own coast (task 0842c) the wetness goes with the waves: the group "FR ground shore" (``shore_sand``; empty
  without a coast) says how damp a spot is and how much water still stands on it, each ground takes it its own way
  (``core/wet_sand.KINDS``).
- A look id that is not one of the app's (a picker material of 0632): ``ground_photo.group``, with the same outputs.
"""

from __future__ import annotations

import contextlib
import json
import math
import os

import bpy

from ..core import ground_looks as G
from ..core import ground_wear as GW
from ..core import terrain as T
from ..core import wet_sand as WS
from . import maker_cleanup

GROUP_PREFIX = "FR ground "
KEY = "fr_ground_key"          # on a look's node group: ``G.key`` of what it was made from
LOOK_TAG = "fr_ground_look"    # on a look's node group: its look id
TILE = "fr_ground_tile"        # on a picture: which of the app's tile pictures it is
MAT_KEY = "fr_terrain_key"     # on the terrain's material: the slots' looks it was made from
LEVELS = ("fr_tz0", "fr_tz1")  # on the tiles: the slots' levels (task 0800; the drawn shares stay ``fr_tw0`` / 1)
VARY = "fr_tv"                 # on the tiles: worn, damp, stony, bare (``core/ground_looks.vary``)
TINT = "fr_tt"                 # on the tiles: ``core/ground_looks.tints``
REAL = "fr_real"               # 1 where the relief is real geometry (``ground_pieces``), none = 0
OUTS = (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"), ("Height", "NodeSocketFloat"),
        ("Normal", "NodeSocketVector"))
FAR = (("Far Color", "NodeSocketColor"), ("Far Height", "NodeSocketFloat"))     # (a photo ground: its near ones)
NEAR_KEY = "fr_ground_near"      # on the node group with the near shader of a ground alone
DIST_KEY = "fr_ground_distance"        # on the node group that says near or far
MIX_GROUP = "FR terrain mix"   # the mixing itself: one group in all the terrain's mixing materials
WET = "fr_wet"                 # task 0631b: the tiles' wetness 0 … 1 by the water (``maker_water``); none = dry
WET_NODE = "FR wet band"       # the wet band's Attribute node in the terrain's material
WET_DARK = 0.5                 # the colour x this where fully wet (wet soil, sand and grass look darker)
WET_ROUGH = 0.2                # … and this smooth (a film of water)
FILM_ROUGH = 0.04              # water that still stands on the beach (task 0842c)
WET_IOR = 1.45                 # … which mirrors the sky at a low angle
VERSION = 10                    # raise when the terrain's material is built another way: it is made again
OWN = (VERSION * 100 + G.VERSION) * 100 + WS.VERSION        # … as one number (Blender gives a list back as an array: never equal)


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
        maker_cleanup.made(im, "ground")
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


TWIN = (0.37, 0.63, 0.0)       # the second way a tile lies: shifted by so much of itself (not turned: a relief picture
                               # turned must have its slopes turned back at every sample)


def toss(b, at, other: bool = False):
    """A number 0 … 1 that differs at every sample (the same one for every ground: nodes alike are worked out once).
    ``other``: a second one that has nothing to do with it."""
    n = b.new("ShaderNodeTexWhiteNoise")
    n.noise_dimensions = "3D"
    b.links.new(b.vec("SCALE", at, scale=1000.0), n.inputs["Vector"])
    u = n.outputs["Value"]
    return b.math("FRACT", b.math("MULTIPLY", u, 61.7)) if other else u


def _place(b, at, lk: dict, pick, far: bool = False):
    """Where in a look's pictures the point ``at`` (world) lies: as they lie (``pick`` 0), or shifted (1). (Shader nodes, and
    geometry nodes for ``ground_pieces``.) ``far``: in its coarse picture."""
    k = 1.0 / (lk["tile"] * (G.FAR_TILES if far else 1))
    return b.vec("MULTIPLY_ADD", at, (k, k, k), b.vec("SCALE", TWIN, scale=pick))


def _build_group(ng, look_id: str) -> None:
    """The look's pictures by the world position, lying one way here and shifted there (which: ``fr_tt``'s
    alpha, tossed for at every sample in between – half the look-ups), with worn, damp and bare places."""
    lk = G.look(look_id)
    out = new_outputs(ng)
    out.location = (600, 0)
    b = Nodes(ng)
    geo = b.new("ShaderNodeNewGeometry")
    at = geo.outputs["Position"]
    tint = b.attribute(TINT)
    pick = b.math("GREATER_THAN", tint.outputs["Alpha"], toss(b, at))
    place = _place(b, at, lk, pick)

    def shaded(tex):
        """A picture's colour with the places' tones, and bare soil where the tufts that go first are gone."""
        col = b.vec("MULTIPLY", tex.outputs["Color"], tint.outputs["Color"])
        if lk["bare"] is None:
            return col
        bare = b.attribute(VARY).outputs["Alpha"]
        gone = b.math("MULTIPLY_ADD", b.math("SUBTRACT", bare, tex.outputs["Alpha"]), 5.0, 0.2, clamp=True)
        return b.mix("VECTOR", b.math("MULTIPLY", gone, 0.85), col, lk["bare"])
    near = _look_up(b, _picture(G.picture(look_id), True), place, lk["upright"])
    far = _look_up(b, _picture(G.picture(look_id, "far"), True), _place(b, at, lk, pick, True), lk["upright"])
    span, dark, steep = G.FINE[G.kind_of(look_id)]
    fine = _look_up(b, _picture(G.fine_picture(), False), b.vec("SCALE", at, scale=1.0 / span), lk["upright"])
    fine = fine.outputs["Color"]
    colour = b.vec("SCALE", shaded(near), scale=b.math("MULTIPLY_ADD", b.split(fine)[2], 2.0 * dark, 1.0 - dark))
    if G.kind_of(look_id) == "mud":
        # Broken, drying clay. Fractures close under the rain film and below the waterline.
        cells = b.new("ShaderNodeTexVoronoi")
        cells.voronoi_dimensions, cells.feature = "2D", "DISTANCE_TO_EDGE"
        b.put(cells.inputs["Vector"], at)
        cells.inputs["Scale"].default_value = 5.5
        seam = b.math("MULTIPLY_ADD", cells.outputs["Distance"], -58., 1.3, clamp=True)
        wet = b.math("MAXIMUM", b.attribute("fr_wx_wet", "VIEW_LAYER").outputs["Fac"], b.attribute(WET).outputs["Fac"])
        dry = b.math("MULTIPLY_ADD", wet, -1.6, 1., clamp=True)
        broken = b.math("MULTIPLY", dry, b.math("MULTIPLY_ADD", near.outputs["Alpha"], 4., -1.25, clamp=True))
        colour = b.vec("SCALE", colour, scale=b.math("MULTIPLY_ADD", broken, b.math("MULTIPLY_ADD", seam, -1.16, .42), 1.))
    b.put(out.inputs["Color"], colour)
    # The pair is still visible when the small stones can no longer be seen.
    _, offset, pressure = b.split(b.attribute(GW.USE).outputs["Color"])
    wheel = _tyres(b, offset, pressure)
    b.put(out.inputs["Far Color"], b.vec("SCALE", shaded(far), scale=b.math("MULTIPLY_ADD", wheel, -.5, 1.)))
    b.put(out.inputs["Height"], near.outputs["Alpha"])
    b.put(out.inputs["Far Height"], far.outputs["Alpha"])
    b.put(out.inputs["Roughness"], lk["roughness"])
    rel = _look_up(b, _picture(G.picture(look_id, "relief"), False), place, lk["upright"]).outputs["Color"]
    # the picture's slopes as a lean of the normal (no Bump node: it works everything before it out 3 x more)
    m = -2.0 * G.SLOPE * G.TILE_PIXELS * lk["relief"] / lk["tile"]
    lean = b.vec("MULTIPLY_ADD", rel, (m, m, 0.0), (-0.5 * m, -0.5 * m, 0.0))
    lean = b.vec("SCALE", lean, scale=b.math("MULTIPLY_ADD", b.attribute(REAL).outputs["Fac"], -0.5, 1.0))
    lean = b.vec("ADD", lean, b.vec("MULTIPLY_ADD", fine, (-2 * steep, -2 * steep, 0.0), (steep, steep, 0.0)))
    b.put(out.inputs["Normal"], b.vec("NORMALIZE", b.vec("ADD", geo.outputs["Normal"], lean)))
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
    new = ng is None
    if new:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + G.name(look_id).lower(), "ShaderNodeTree")
    if ng.get(KEY) != want:
        _build_group(ng, look_id)
        if new:
            maker_cleanup.made(ng, "ground")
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


def _bases(b: Nodes, slots: list) -> list:
    """The bases (``core/ground_looks.bases``) of ``slots``, from the tiles' attributes."""
    out = []
    for i, name in enumerate(LEVELS):
        if any(k // 4 == i for k in slots):
            at = b.attribute(name)
            out += [*b.split(at.outputs["Color"]), at.outputs["Alpha"]]
        else:
            out += [None] * 4
    return [out[k] for k in slots]


def stand(b, base, order, kinds: list) -> list:
    """How high each slot stands, as sockets: ``core/ground_looks.heights`` in nodes (``b``: shader nodes here, geometry
    nodes for the solid view – ``ground_view``). ``order`` = the grounds' own (sockets), or None: level against level."""
    return [b.math("MULTIPLY_ADD", 0.5 if order is None else order[i], G.rise(kind), base[i])
            for i, kind in enumerate(kinds)]


def level(b, base, kind: str):
    """A slot's level (0 … 1) back from its base."""
    return b.math("MULTIPLY_ADD", base, 1.0 / G.STRETCH, 0.5 * G.rise(kind) / G.STRETCH, clamp=True)


def _highest(b, socks):
    top = socks[0]
    for h in socks[1:]:
        top = b.math("MAXIMUM", top, h)
    return top


def _chosen(b, high, kinds: list, any_) -> list:
    """For every ground but the first: 1 where it stands over all before it, else 0 (``core/ground_looks.shown``; ``any_`` =
    a toss, already x itself twice). The last one that says 1 is the ground of this sample."""
    high = [b.math("MULTIPLY_ADD", any_, G.soft(k), h) if G.soft(k) else h for h, k in zip(high, kinds)]
    out, top = [], high[0]
    for i, h in enumerate(high[1:], 1):
        out.append(b.math("GREATER_THAN", h, top))
        if i < len(high) - 1:
            top = b.math("MAXIMUM", top, h)
    return out


SHORE_IN = (("Order", "NodeSocketFloat"), ("Dark", "NodeSocketColor"), ("Sand A", "NodeSocketVector"),
            ("Sand B", "NodeSocketVector"), ("Pools", "NodeSocketFloat"))       # ``core/wet_sand.Kind`` as sockets


def _tyres(b, offset, pressure):
    track = b.math("ABSOLUTE", b.math("SUBTRACT", b.math("ABSOLUTE", offset), .88))
    return b.math("MULTIPLY", pressure, b.math("MULTIPLY_ADD", track, -4.4, 1.33, clamp=True))


def _worn(b, colour, order, wet):
    """One local treatment after the slot choice. Order breaks up the marks
    with the actual grain of the surface underneath them."""
    m = b.math
    use, edge = b.attribute(GW.USE), b.attribute(GW.EDGE)
    foot, offset, pressure = b.split(use.outputs["Color"])
    grass, gravel, sand = b.split(edge.outputs["Color"])
    hard = edge.outputs["Alpha"]
    # A soil lip along paving, scattered pale stones against turf, sand on pavement.
    def contact(a, c, scale):
        raw = m("MULTIPLY", a, c)
        return m("MULTIPLY_ADD", raw, scale, m("MULTIPLY_ADD", order, -1.25, -.24), clamp=True)

    def stain(col, fac, rgb):
        return b.mix("RGBA", fac, col, (*rgb, 1.), "MULTIPLY")

    colour = stain(colour, contact(grass, hard, 8.), (.81, .54, .33))
    colour = stain(colour, contact(gravel, grass, 7.), (1.42, 1.04, .68))
    colour = b.mix("RGBA", contact(sand, hard, 7.5), colour, (.39, .275, .145, 1.))
    # Two distinct tracks, even between grid lines. The tops of clods last longest.
    tyre = _tyres(b, offset, pressure)
    traffic = m("MAXIMUM", foot, tyre)
    worn = m("MULTIPLY", traffic, m("MULTIPLY_ADD", order, -.78, 1.42, clamp=True))
    colour = stain(colour, worn, (.58, .48, .39))
    colour = b.mix("RGBA", m("MULTIPLY", grass, worn), colour, (.151, .099, .052, 1.))
    # Dark toe and a broken line of drops out from the wall.
    toe = use.outputs["Alpha"]
    drip = m("ABSOLUTE", m("SUBTRACT", toe, .52))
    line = m("MULTIPLY_ADD", drip, -8., 1., clamp=True)
    colour = stain(colour, m("MULTIPLY", line, order), (.52, .48, .41))
    # Algae on the exposed damp band, following the actual water mesh.
    algae = m("MULTIPLY", wet, m("MULTIPLY_ADD", order, -2.7, 1.85, clamp=True))
    # A tint shared by the dry and wet ground, separate from the water film.
    tint = b.vec("MULTIPLY_ADD", algae, (-.52, -.23, -.69), (1., 1., 1.))
    colour = b.vec("MULTIPLY", colour, tint)
    return colour, m("MAXIMUM", wet, m("MULTIPLY", toe, .44))


def _near(b, wet, gin):
    """The shader of ground near by: matt, and where the water wets it (task 0631b) dark and shining. Only one of the two is
    worked out: the shining one costs a third more."""
    from . import shore_sand
    colour, rough, normal = gin["Color"], gin["Roughness"], gin["Normal"]
    colour, wet = _worn(b, colour, gin["Order"], wet)
    dry = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(colour, dry.inputs["Color"])
    b.links.new(normal, dry.inputs["Normal"])
    # the sea's coast (task 0842c): what the last waves left, instead of the still band
    one, two = b.new("ShaderNodeSeparateXYZ"), b.new("ShaderNodeSeparateXYZ")
    b.links.new(gin["Sand A"], one.inputs[0])
    b.links.new(gin["Sand B"], two.inputs[0])
    (drain, strong, flat), (matt, glint, tops) = one.outputs, two.outputs
    sea = b.new("ShaderNodeGroup")
    sea.node_tree = shore_sand.group()
    for name, v in (("Drain", drain), ("Tops", tops), ("Order", gin["Order"])):
        b.links.new(v, sea.inputs[name])
    here, damp = sea.outputs["Here"], sea.outputs["Damp"]
    at = b.new("ShaderNodeNewGeometry").outputs["Normal"]
    up = b.new("ShaderNodeSeparateXYZ")
    b.links.new(at, up.inputs[0])
    pool = b.math("MULTIPLY_ADD", gin["Order"], -6.0, 2.4, clamp=True)                      # the hollows of level rock …
    pool = b.math("MULTIPLY", pool, b.math("MULTIPLY_ADD", up.outputs[2], 20.0, -18.6, clamp=True))
    pool = b.math("MULTIPLY", b.math("MULTIPLY", pool, damp), gin["Pools"])                 # … keep their water
    film = b.math("MAXIMUM", b.math("MULTIPLY", sea.outputs["Film"], strong), pool)
    level = b.math("MAXIMUM", b.math("MULTIPLY", film, flat), pool)
    lies = b.vec("NORMALIZE", b.mix("VECTOR", b.math("MULTIPLY", level, here), normal, at))
    wet = b.mix("FLOAT", here, wet, damp)
    shine = b.mix("FLOAT", here, wet, b.math("MAXIMUM", film, b.math("MULTIPLY", damp, glint)))
    # (a matt and a mirroring shader, not a Principled BSDF: Cycles counts all of its parts for every ground, and eight
    # grounds came past its limit)
    soil = b.new("ShaderNodeBsdfDiffuse")
    dark = b.mix("RGBA", here, (WET_DARK, WET_DARK, WET_DARK, 1.0), gin["Dark"])
    b.links.new(b.mix("RGBA", wet, colour, dark, "MULTIPLY"), soil.inputs["Color"])
    b.links.new(lies, soil.inputs["Normal"])
    gloss = b.new("ShaderNodeBsdfAnisotropic")
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.links.new(b.mix("FLOAT", here, b.mix("FLOAT", wet, rough, WET_ROUGH), b.mix("FLOAT", film, matt, FILM_ROUGH)),
                gloss.inputs["Roughness"])
    b.links.new(lies, gloss.inputs["Normal"])
    mirror = b.new("ShaderNodeFresnel")
    mirror.inputs["IOR"].default_value = WET_IOR
    b.links.new(lies, mirror.inputs["Normal"])
    bsdf = b.new("ShaderNodeMixShader")
    b.links.new(b.math("MULTIPLY", shine, mirror.outputs[0]), bsdf.inputs[0])
    b.links.new(soil.outputs[0], bsdf.inputs[1])
    b.links.new(gloss.outputs[0], bsdf.inputs[2])
    both = b.new("ShaderNodeMixShader")
    b.links.new(b.math("GREATER_THAN", wet, 0.0), both.inputs[0])
    b.links.new(dry.outputs[0], both.inputs[1])
    b.links.new(bsdf.outputs[0], both.inputs[2])
    return both.outputs[0]


def _one_near(b, got, kind: str):
    """``_near`` from one group all grounds share. ``got``: the ground's group's outputs; ``kind``: what it is."""
    ng = next((g for g in bpy.data.node_groups if g.get(NEAR_KEY) == OWN and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + "near", "ShaderNodeTree")
        for name, sort in (*OUTS, *SHORE_IN):
            if name != "Height":
                ng.interface.new_socket(name, in_out="INPUT", socket_type=sort)
        ng.interface.new_socket("Near", in_out="OUTPUT", socket_type="NodeSocketShader")
        c = Nodes(ng)
        gin = c.new("NodeGroupInput").outputs
        c.links.new(_near(c, _wet(c), gin), c.new("NodeGroupOutput").inputs[0])
        ng[NEAR_KEY] = OWN
        maker_cleanup.made(ng, "ground")
    gn = b.new("ShaderNodeGroup")
    gn.node_tree = ng
    for name, v in (("Color", "Color"), ("Roughness", "Roughness"), ("Normal", "Normal"), ("Order", "Height")):
        b.links.new(got[v], gn.inputs[name])
    k = WS.of(kind)
    for name, v in (("Dark", (*k.dark, 1.0)), ("Sand A", (k.drain, k.film, k.flat)), ("Sand B", (k.rough, k.glint, k.tops)),
                    ("Pools", k.pools)):
        gn.inputs[name].default_value = v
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


def _swatch(d) -> tuple:
    """The plain colour of a drawn slot (``_slot_groups``): its picker material's, or its look's."""
    look_id, own, _key = d
    return tuple(own["fr_ground_swatch"]) if own is not None else G.swatch(look_id)


def _mix_group(t: T.Terrain, ng, mix: list, drawn: list, trim=False):
    """The mixing group ``ng`` (None: a new one), made again when it does not mix every slot of ``mix`` or a kind or a look
    changed. In it the looks of the grounds of ``mix``; out the shader near by – **a shader per ground, one Mix Shader
    after the other**: a ground that does not show at a sample costs one look-up (its order), not its relief – and the
    mixed Far Color. All of it stands here once: the terrain's materials only hold this group (their nodes would be
    3.6 MB of a saved project)."""
    kinds = [s.kind for s in t.slots]
    want = {"v": [VERSION, G.VERSION, WS.VERSION], "kinds": kinds, "keys": [d[2] for d in drawn]}
    was = _built(ng) if ng is not None else {}
    if not trim and all(was.get(k) == v for k, v in want.items()) and set(mix) <= set(was.get("mix", ())):
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(MIX_GROUP, "ShaderNodeTree")
    ng.nodes.clear()
    if not len(ng.interface.items_tree):                # (kept when there: taking them out cuts the materials' links)
        ng.interface.new_socket("Near", in_out="OUTPUT", socket_type="NodeSocketShader")
        ng.interface.new_socket("Far Color", in_out="OUTPUT", socket_type="NodeSocketColor")
        ng.interface.new_socket("Plain Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    b = Nodes(ng)
    looks = [_look_node(b, t, drawn, k) for k in mix]
    kin = [kinds[k] for k in mix]
    base = _bases(b, mix)
    any_ = toss(b, b.new("ShaderNodeNewGeometry").outputs["Position"], True)
    any_ = b.math("MULTIPLY", b.math("MULTIPLY", any_, any_), any_)
    # one ground at each sample, the others cost their order alone (no colour, no relief, no light)
    near = [_one_near(b, o, kind) for o, kind in zip(looks, kin)]
    shader = near[0]
    for yes, one in zip(_chosen(b, stand(b, base, [o["Height"] for o in looks], kin), kin, any_), near[1:]):
        both = b.new("ShaderNodeMixShader")
        b.links.new(yes, both.inputs[0])
        b.links.new(shader, both.inputs[1])
        b.links.new(one, both.inputs[2])
        shader = both.outputs[0]
    go = b.new("NodeGroupOutput")
    b.links.new(shader, go.inputs["Near"])
    far = looks[0]["Far Color"]
    for yes, o in zip(_chosen(b, stand(b, base, [o["Far Height"] for o in looks], kin), kin, any_), looks[1:]):
        far = b.mix("VECTOR", yes, far, o["Far Color"])
    b.links.new(far, go.inputs["Far Color"])
    plain = None
    for z, k in zip(base, mix):
        c = b.vec("SCALE", _swatch(drawn[k]), scale=level(b, z, kinds[k]))
        plain = c if plain is None else b.vec("ADD", plain, c)
    b.links.new(plain, go.inputs["Plain Color"])
    ng[MAT_KEY] = json.dumps({**want, "mix": list(mix)})
    maker_cleanup.made(ng, "mix")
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


def trim_site(t, tiles, slots):
    """Undo the extra lookups a stamp introduced, only when no paint or other stamp needs them.
    Brush strokes still use the incremental cache. Never clear a shared or hand-edited tree."""
    if not slots or not tiles:
        return
    mats = tiles[0].data.materials
    if len(mats) < 2 * T.SLOTS:
        return
    ng = mixer(mats[0])
    if ng is None:
        return
    full = set(_built(ng).get("mix", ()))
    gone = {k for k in slots & full if not t.shares[k].any()}
    if not gone or not maker_cleanup.unchanged(ng, "mix"):
        return
    if ng.users > T.SLOTS or any(mixer(m) != ng for m in list(mats)[:T.SLOTS]):
        return
    if any(list(tile.data.materials) != list(mats) for tile in tiles):
        return
    if any(m.users != len(tiles) for m in list(mats)[:T.SLOTS]):
        return
    keep = sorted(full - gone)
    if not keep:
        return
    t._fr_used = set(keep)
    _mix_group(t, ng, keep, _slot_groups(t, T.SLOTS), trim=True)
    for k in gone:
        mat = mats[k + T.SLOTS]
        if mat and mat.users == len(tiles) and maker_cleanup.unchanged(mat, "single"):
            colour = tuple(mat.diffuse_color)
            material(t, mat, alone=k, trim=True)
            mat.diffuse_color = colour
    maker_cleanup.release("ground")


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
             like=None, trim=False) -> bpy.types.Material:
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
    if not trim and not full and mat is not None and _built(mat).get("full") and _built(mat).get("keys") == [d[2] for d in drawn]:
        return mat                                              # (painted over everywhere: it stays until the next change)
    key = json.dumps({"v": [VERSION, G.VERSION, WS.VERSION], "looks": [d[0] for d in drawn], "keys": [d[2] for d in drawn],
                      "alone": alone, "full": full, "kind": None if alone is None else t.slots[alone].kind})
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
        near = _one_near(b, got, t.slots[alone].kind)
    else:
        gm = b.new("ShaderNodeGroup")
        gm.node_tree, gm.name = ng, MIX_GROUP
        got = gm.outputs
        near = got["Near"]
    dist = b.new("ShaderNodeGroup")
    dist.node_tree = _distance()
    shader = near
    for name, colour in (("Far", got["Far Color"]),
                         ("Bounced", got["Plain Color"] if ng is not None else _swatch(drawn[alone]))):
        flat = b.new("ShaderNodeBsdfDiffuse")
        b.put(flat.inputs["Color"], colour if isinstance(colour, bpy.types.NodeSocket) else (*colour, 1.0))
        both = b.new("ShaderNodeMixShader")
        b.links.new(dist.outputs[name], both.inputs[0])
        b.links.new(shader, both.inputs[1])
        b.links.new(flat.outputs["BSDF"], both.inputs[2])
        shader = both.outputs[0]
    out = b.new("ShaderNodeOutputMaterial")
    out.location.x += 300
    b.links.new(shader, out.inputs["Surface"])
    mat[MAT_KEY] = key
    mat.diffuse_color = (*_swatch(drawn[alone or 0]), 1.0)
    from . import place_photo
    place_photo.again(mat, like)                # (task 0863f: a real place's photo from above, when it lies there)
    if "season_plot" in t.channels:
        from . import place_seasons
        place_seasons.wrap(mat, "ground")
    _weather(mat)
    if alone is not None:
        maker_cleanup.made(mat, "single")
    return mat


def _distance():
    """The node group that says what is seen, 0 or 1 and never in between (then Cycles works out only one): Far = the small
    pictures are all one can see; Bounced = light on its way from the ground to something else – its plain colour does."""
    ng = next((g for g in bpy.data.node_groups if g.get(DIST_KEY) == OWN and g.library is None), None)
    if ng is not None:
        return ng
    from . import shore_sand
    ng = bpy.data.node_groups.new(GROUP_PREFIX + "distance", "ShaderNodeTree")
    for name in ("Far", "Bounced"):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
    b = Nodes(ng)
    wet = _wet(b)
    path = b.new("ShaderNodeLightPath")
    cam = b.new("ShaderNodeCameraData")
    covers = b.math("MULTIPLY", cam.outputs["View Distance"], b.attribute("fr_pixel_angle", "VIEW_LAYER").outputs["Fac"])
    any_ = toss(b, b.new("ShaderNodeNewGeometry").outputs["Position"])
    at = b.math("MULTIPLY_ADD", any_, 0.7 * G.FAR_AT, 0.65 * G.FAR_AT)
    far = b.math("MAXIMUM", b.math("GREATER_THAN", covers, at), b.math("SUBTRACT", 1.0, path.outputs["Is Camera Ray"]))
    sea = b.new("ShaderNodeGroup")
    sea.node_tree = shore_sand.group("near")
    dry = b.math("LESS_THAN", b.math("MAXIMUM", wet, sea.outputs["Near"]), 0.02)
    go = b.new("NodeGroupOutput")
    b.links.new(b.math("MULTIPLY", far, dry), go.inputs["Far"])
    b.links.new(b.math("MULTIPLY", path.outputs["Is Diffuse Ray"], dry), go.inputs["Bounced"])
    ng[DIST_KEY] = OWN
    maker_cleanup.made(ng, "ground")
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
