"""The look of the live ground (task 0861c): one material per soil, made of the app's own ground pictures
(``ground_looks``), so a trench and its heaps stand beside the beach and the grounds of the Surroundings maker.

What the material reads (all of it from ``soil_draw``'s tiles, 0 where there is none – the bed, crumbs):

- ``fr_soil``: 0 as it was, 0 … 0.5 a thin layer that runs out (its last grains lie on what was there), 0.5 … 1 dug, more =
  looser. ``fr_mark`` = (metres along, metres across, how clear) of the print a track or a tyre left, ``fr_tread`` which one
  (0 a skid's smear, 1 track, 2 tyre), ``fr_damp`` = how much of what lies there came up from below the water.
- the scene's ``fr_soil_water`` / ``fr_soil_sea`` (``WATER``, ``SEA``: world z; ``levels`` writes them): below them it is wet.
- the world position, as every ground look does: tiles, bed and crumbs show one and the same ground.

On a terrain the material of the soil holds the terrain's own mixing group as well (``over``): where the soil runs out the
terrain shows between its grains, so there is no line.

Near and far, light that bounces: as ``ground_looks`` (its groups), so it costs what the terrain costs."""

from __future__ import annotations

import bpy

from ..core import ground_looks as G
from . import ground_looks as GL
from . import live_made

TAG = "fr_soil_look"
VERSION = 2
WATER, SEA, LIGHT = "fr_soil_water", "fr_soil_sea", "fr_soil_light"
NONE = -1.0e5                      # a level that is not there
SOAK = 0.16                        # m: how far the water climbs in the soil (damp, not shining)

# ``tile`` = whose pictures; ``top`` = the ground as it lay, ``firm`` = freshly cut, ``loose`` = dug and heaped (linear RGB);
# ``wet`` = what water makes of the colour; ``clods`` = (whose pictures, m they span, how strong): the lumps loose soil lies in;
# ``wall`` = how clear a tool's scratches stay in a steep face; ``gloss`` = 1 less how much a fresh cut shines; ``relief`` =
# x the picture's own, as it lay and dug
LOOKS = {
    "Dry sand": dict(tile="sand", top=(0.375, 0.265, 0.151), firm=(0.300, 0.205, 0.112), loose=(0.345, 0.240, 0.135),
                     wet=0.42, clods=None, wall=0.0, gloss=1.0, relief=(1.0, 0.75)),
    "Wet sand": dict(tile="sand", top=(0.180, 0.120, 0.066), firm=(0.098, 0.062, 0.033), loose=(0.128, 0.082, 0.044),
                     wet=0.62, clods=("gravel", 3.4, 0.45), wall=0.55, gloss=0.75, relief=(0.8, 1.3)),
    "Clay": dict(tile="mud", top=(0.205, 0.128, 0.072), firm=(0.122, 0.066, 0.034), loose=(0.158, 0.090, 0.048),
                 wet=0.66, clods=("gravel", 6.0, 1.0), wall=1.0, gloss=0.45, relief=(0.8, 1.2)),
    "Gravel": dict(tile="gravel", top=(0.215, 0.198, 0.172), firm=(0.150, 0.128, 0.102), loose=(0.178, 0.160, 0.134),
                   wet=0.50, clods=None, wall=0.0, gloss=1.0, relief=(1.0, 1.5)),
    "Mud": dict(tile="mud", top=(0.083, 0.056, 0.036), firm=(0.050, 0.033, 0.021), loose=(0.060, 0.040, 0.026),
                wet=0.80, clods=("mud", 7.0, 0.6), wall=0.0, gloss=0.22, relief=(0.8, 0.7)),
}


# task 0879b: what is dug from a beach that looks dry on top – between the two sands above
MORE = {
    "Beach sand": dict(tile="sand", top=(0.340, 0.238, 0.134), firm=(0.196, 0.130, 0.070), loose=(0.245, 0.165, 0.090),
                       wet=0.46, clods=("gravel", 3.4, 0.35), wall=0.45, gloss=0.9, relief=(0.9, 1.1)),
}
ON_SAND: list = []                 # [fn(scene) -> a look's name or ""]: how soil looks where the terrain under it is sand
SHOWS = {**LOOKS, **MORE}


def on_sand(scene, terrain) -> tuple:
    """(look, the terrain's sand slots, its kinds) – () = the soil looks the same everywhere."""
    look = next((v for fn in ON_SAND if (v := fn(scene))), "") if terrain is not None else ""
    kinds = [s.kind for s in terrain.slots] if look else []
    sand = tuple(i for i, k in enumerate(kinds) if "sand" in k)
    return (look, sand, tuple(kinds)) if sand and len(sand) < len(kinds) else (look,) * bool(sand)


def swatch(kind: str, dug: bool = False) -> tuple:
    """The plain colour of the solid view."""
    lk = SHOWS[kind]
    a = lk["firm"] if dug else lk["top"]
    return tuple(1.15 * v for v in a) if not dug else a


def _noise(b, at, scale: float, detail: float = 2.0):
    n = b.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    b.put(n.inputs["Vector"], at)
    return n.outputs[0]


def _ramp(b, v, lo: float, hi: float):
    """0 at ``lo``, 1 at ``hi``, softly."""
    n = b.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHSTEP"
    b.put(n.inputs[0], v)
    n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
    return n.outputs[0]


def _part(b, vec, axis: int):
    n = b.new("ShaderNodeSeparateXYZ")
    b.links.new(vec, n.inputs[0])
    return n.outputs[axis]


def _wetness(b, z, wobble):
    """(damp 0 … 1, shining 0 … 1) at height ``z``: below the ground water or the sea. Under the sea itself nothing shines."""
    water = b.attribute(WATER, "VIEW_LAYER").outputs["Fac"]
    sea = b.attribute(SEA, "VIEW_LAYER").outputs["Fac"]
    up = b.math("SUBTRACT", water, z)                           # m under the water
    damp = _ramp(b, b.math("MULTIPLY_ADD", wobble, 0.16, up), -SOAK + 0.08, 0.12)
    film = _ramp(b, b.math("MULTIPLY_ADD", wobble, 0.05, up), 0.0, 0.05)
    out = b.math("LESS_THAN", b.math("SUBTRACT", sea, z), 0.02)
    return damp, b.math("MULTIPLY", film, out)


def _tread(b):
    """(how high, how clear) the print of a track or a tyre stands here: 0 … 1, 0 = the bottom of its deepest groove."""
    sep = b.new("ShaderNodeSeparateXYZ")
    b.links.new(b.attribute("fr_mark").outputs["Vector"], sep.inputs[0])
    along, across, clear = sep.outputs
    which = b.attribute("fr_tread").outputs["Fac"]

    def groove(x, pitch, wide):
        """1 on the ground between, 0 in a groove ``wide`` (of its pitch) that comes back every ``pitch`` metres."""
        d = b.math("ABSOLUTE", b.math("SUBTRACT", b.math("FRACT", b.math("DIVIDE", x, pitch)), 0.5))
        return _ramp(b, d, 0.5 * wide * 0.45, 0.5 * wide)
    # a track: three bars a plate, the joint between two plates stands up a little
    bars = groove(along, 0.0675, 0.42)
    joint = groove(along, 0.2025, 0.10)
    track = b.math("MULTIPLY", bars, b.math("MULTIPLY_ADD", joint, 0.35, 0.65))
    # a tyre: lugs at an angle, left and right by turns
    side = b.math("MULTIPLY", b.math("GREATER_THAN", across, 0.0), 0.11)
    slant = b.math("ADD", b.math("MULTIPLY_ADD", b.math("ABSOLUTE", across), 0.85, along), side)
    tyre = groove(slant, 0.22, 0.62)
    one = b.math("GREATER_THAN", which, 1.5)
    high = b.mix("FLOAT", one, track, tyre)
    any_ = b.math("MULTIPLY", clear, b.math("GREATER_THAN", which, 0.5))
    return b.mix("FLOAT", any_, 1.0, high), clear


def _axes(b, geo):
    """(east, north, how steep) of the plane the pictures lie in at this sample: the ground, or – on a steep face – the face
    itself. Which of the two is tossed for, so a sample looks up one picture, not three."""
    flat = geo.outputs["Normal"]
    n = b.new("ShaderNodeSeparateXYZ")
    b.links.new(flat, n.inputs[0])
    steep = _ramp(b, n.outputs[2], 0.80, 0.50)
    side = b.new("ShaderNodeCombineXYZ")
    b.links.new(b.math("MULTIPLY", n.outputs[1], -1.0), side.inputs[0])
    b.links.new(b.math("ADD", n.outputs[0], 1e-6), side.inputs[1])
    # (the world's own axes, whichever is nearer: a direction that turns with the face would turn the picture with it)
    along_y = b.math("GREATER_THAN", b.math("ABSOLUTE", n.outputs[0]), b.math("ABSOLUTE", n.outputs[1]))
    stand = b.math("GREATER_THAN", steep, GL.toss(b, geo.outputs["Position"], True))
    east = b.mix("VECTOR", b.math("MULTIPLY", stand, along_y), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    north = b.mix("VECTOR", stand, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    return east, north, steep, b.vec("NORMALIZE", side.outputs[0])


def _tilt(b, colour, k: float, east, north):
    """A relief picture's slopes (its red and green) as a lean of the normal in the plane it lies in."""
    r, g, _b = b.split(colour)
    return b.vec("ADD", b.vec("SCALE", east, scale=b.math("MULTIPLY_ADD", r, -2.0 * k, k)),
                 b.vec("SCALE", north, scale=b.math("MULTIPLY_ADD", g, -2.0 * k, k)))


def _group(kind: str):
    """The soil's look: Near (its shader close by), Far Color, Plain Color, Order (how long a spot stays covered)."""
    key = f"{VERSION}.{G.VERSION} {kind} {SHOWS[kind]!r}"
    ng = next((g for g in bpy.data.node_groups if g.get(TAG) == key and g.library is None), None)
    if ng is not None:
        return ng
    ng = live_made.made("node_groups", bpy.data.node_groups.new(f"FR soil {kind.lower()}", "ShaderNodeTree"))
    ng[TAG] = key
    for name, sock in (("Near", "Shader"), ("Far Color", "Color"), ("Plain Color", "Color"), ("Order", "Float")):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocket" + sock)
    b = GL.Nodes(ng)
    lk = SHOWS[kind]
    look = G.look(G.PREFIX + lk["tile"])
    geo = b.new("ShaderNodeNewGeometry")
    at, flat = geo.outputs["Position"], geo.outputs["Normal"]
    z = _part(b, at, 2)
    east, north, steep, side = _axes(b, geo)
    lies = b.new("ShaderNodeCombineXYZ")
    b.links.new(b.vec("DOT_PRODUCT", at, east), lies.inputs[0])
    b.links.new(b.vec("DOT_PRODUCT", at, north), lies.inputs[1])
    lies = lies.outputs[0]
    much = b.attribute("fr_soil").outputs["Fac"]
    dug = b.math("MULTIPLY", much, 2.0, clamp=True)
    loose = b.math("MULTIPLY_ADD", much, 2.0, -1.0, clamp=True)
    # The slot footprint survives the backfill. Its banks are loose too, but dry
    # faster. Keep the standing wall distinct even when seen almost from above.
    wall = b.attribute("fr_slot").outputs["Fac"]
    inside = b.math("MAXIMUM", wall, b.attribute("fr_trench").outputs["Fac"])
    bank = b.math("MULTIPLY", loose, b.math("SUBTRACT", 1.0, inside))
    wide = _noise(b, at, 0.9, 2.0)
    dug_soft = _ramp(b, dug, 0.15, 0.85)

    # --- its colour: what lay there, what was cut, what was heaped up
    def tone(c):
        return tuple(a / s for a, s in zip(c, look["swatch"]))
    fresh = b.mix("VECTOR", loose, tone(lk["firm"]), tone(lk["loose"]))
    ratio = b.mix("VECTOR", dug_soft, tone(lk["top"]), fresh)
    ratio = b.vec("SCALE", ratio, scale=b.math("MULTIPLY_ADD", wide, 0.56, 0.72))
    pick = b.math("GREATER_THAN", _ramp(b, wide, 0.46, 0.56), GL.toss(b, at))
    place = GL._place(b, lies, look, pick)
    near = GL._look_up(b, GL._picture(G.picture(look["id"]), True), place)
    far = GL._look_up(b, GL._picture(G.picture(look["id"], "far"), True), GL._place(b, lies, look, pick, True))
    span, dark, lean_fine = G.FINE[lk["tile"]]
    fine = GL._look_up(b, GL._picture(G.fine_picture(), False), b.vec("SCALE", lies, scale=1.0 / span)).outputs["Color"]
    shade = b.math("MULTIPLY_ADD", b.split(fine)[2], 2.0 * dark, 1.0 - dark)

    # --- wet
    damp, film = _wetness(b, z, b.math("SUBTRACT", wide, 0.5))
    damp = b.math("MAXIMUM", damp, b.attribute("fr_damp").outputs["Fac"])
    fresh_cut = b.math("MULTIPLY", inside, b.math("MULTIPLY_ADD", wide, 0.4, 0.55))
    damp = b.math("MAXIMUM", damp, fresh_cut)
    film = b.math("MAXIMUM", film, b.math("MULTIPLY", fresh_cut, 0.42))
    darker = b.math("MULTIPLY_ADD", damp, lk["wet"] - 1.0, 1.0)
    darker = b.math("MULTIPLY", darker, b.math("MULTIPLY_ADD", inside, -0.32, 1.0))
    darker = b.math("MULTIPLY", darker, b.math("MULTIPLY_ADD", bank, 0.18, 1.0))
    light = b.new("ShaderNodeAttribute")                         # (dug in the seabed: as little and as blue light as the seabed has)
    light.attribute_type, light.attribute_name = "VIEW_LAYER", LIGHT
    ratio = b.vec("MULTIPLY", ratio, light.outputs["Vector"])

    # --- its shape between the points: the picture's relief, clods, scratches, the print
    def slope(look_id, span_, relief, at_):
        c = GL._look_up(b, GL._picture(G.picture(look_id, "relief"), False), at_).outputs["Color"]
        return _tilt(b, c, G.SLOPE * G.TILE_PIXELS * relief / span_, east, north)
    print_, clear = _tread(b)
    plain = b.math("MULTIPLY_ADD", clear, -0.75, 1.0)            # (what was pressed is smooth)
    shade = b.math("MULTIPLY", shade, b.math("MULTIPLY_ADD", print_, 0.45, 0.55))
    r0, r1 = lk["relief"]
    lean = b.vec("SCALE", slope(look["id"], look["tile"], look["relief"], place),
                 scale=b.math("MULTIPLY", plain, b.math("MULTIPLY_ADD", dug_soft, r1 - r0, r0)))
    lean = b.vec("ADD", lean, _tilt(b, fine, lean_fine, east, north))
    if lk["clods"]:
        whose, span_, strong = lk["clods"]
        cl = G.look(G.PREFIX + whose)
        at_ = b.vec("SCALE", lies, scale=1.0 / span_)
        on = b.math("MULTIPLY", b.math("MULTIPLY", b.math("MULTIPLY", dug_soft, b.math("MULTIPLY_ADD", loose, 0.8, 0.2)), plain), strong)
        lean = b.vec("ADD", lean, b.vec("SCALE", slope(cl["id"], span_, cl["relief"] * span_ / cl["tile"], at_), scale=on))
        between = GL._look_up(b, GL._picture(G.picture(cl["id"]), True), at_).outputs["Alpha"]       # low = the gaps
        shade = b.math("MULTIPLY", shade, b.math("MULTIPLY_ADD", b.math("MULTIPLY", on, _ramp(b, between, 0.62, 0.15)), -0.6, 1.0))
    if lk["wall"]:
        # a tool's scratches in a steep face run the way it went: along the face, a little down; in a slot the chain comes up
        run = b.vec("DOT_PRODUCT", at, side)
        deep = wall
        over_ = b.math("MULTIPLY_ADD", run, b.mix("FLOAT", deep, 0.15, 2.2), z)
        line = b.new("ShaderNodeCombineXYZ")
        b.links.new(b.math("MULTIPLY", over_, 1.1), line.inputs[0])
        b.links.new(b.math("MULTIPLY", run, 0.035), line.inputs[1])
        cut = b.split(GL._look_up(b, GL._picture(G.fine_picture(), False), line.outputs[0]).outputs["Color"])
        on = b.math("MULTIPLY", b.math("MULTIPLY", steep, dug_soft), b.math("MULTIPLY_ADD", loose, -0.85, lk["wall"]), clamp=True)
        lean = b.vec("ADD", lean, b.vec("SCALE", (0.0, 0.0, 1.0), scale=b.math("MULTIPLY", on, b.math("MULTIPLY_ADD", cut[0], -2.4, 1.2))))
        shade = b.math("MULTIPLY", shade, b.math("MULTIPLY_ADD", b.math("MULTIPLY", on, b.math("SUBTRACT", 0.6, cut[2])), -1.0, 1.0))
    normal = b.vec("NORMALIZE", b.vec("ADD", flat, lean))
    bump = b.new("ShaderNodeBump")                               # (only sums before it: it works them out three times)
    bump.inputs["Strength"].default_value = bump.inputs["Distance"].default_value = 1.0
    # Relief in the normal follows the scene's sun, including a change of sun direction.
    bank_relief = b.math("MULTIPLY", bank, b.math("MULTIPLY_ADD", _noise(b, at, 6.0), 0.055, 0.012))
    relief = b.math("ADD", bank_relief, b.math("MULTIPLY", print_, 0.022))
    b.links.new(relief, bump.inputs["Height"])
    b.links.new(normal, bump.inputs["Normal"])
    normal = bump.outputs[0]

    body = b.vec("SCALE", b.vec("MULTIPLY", near.outputs["Color"], ratio), scale=b.math("MULTIPLY", darker, shade))
    matt = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(body, matt.inputs["Color"])
    b.links.new(normal, matt.inputs["Normal"])
    # the shine of water, of a clean cut in clay, of mud
    shine = film
    if lk["gloss"] < 1.0:
        smear = b.math("MULTIPLY", b.math("MULTIPLY", dug_soft, b.math("MULTIPLY_ADD", loose, -0.9, 1.0)), 1.0 - lk["gloss"])
        if lk["gloss"] < 0.3:                                    # (mud shines wherever it lies)
            smear = b.math("MAXIMUM", smear, b.math("MULTIPLY", _ramp(b, wide, 0.35, 0.60), 0.75))
        shine = b.math("MAXIMUM", film, smear)
    gloss = b.new("ShaderNodeBsdfAnisotropic")
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.put(gloss.inputs["Roughness"], b.math("MULTIPLY_ADD", film, -0.26, 0.46))
    b.links.new(normal, gloss.inputs["Normal"])
    mirror = b.new("ShaderNodeFresnel")
    mirror.inputs["IOR"].default_value = 1.35
    b.links.new(normal, mirror.inputs["Normal"])
    both = b.new("ShaderNodeMixShader")
    b.links.new(b.math("MULTIPLY", shine, mirror.outputs[0]), both.inputs[0])
    b.links.new(matt.outputs[0], both.inputs[1])
    b.links.new(gloss.outputs[0], both.inputs[2])
    go = b.new("NodeGroupOutput")
    b.links.new(both.outputs[0], go.inputs["Near"])
    b.links.new(b.vec("SCALE", b.vec("MULTIPLY", far.outputs["Color"], ratio), scale=darker), go.inputs["Far Color"])
    b.links.new(b.vec("SCALE", b.vec("MULTIPLY", ratio, look["swatch"]), scale=darker), go.inputs["Plain Color"])
    b.links.new(near.outputs["Alpha"], go.inputs["Order"])
    return ng


def _seen(b, near, far, plain):
    """The shader close by, the small pictures far off, a plain colour for light on its way to something else."""
    dist = b.new("ShaderNodeGroup")
    dist.node_tree = GL._distance()
    shader = near
    for name, colour in (("Far", far), ("Bounced", plain)):
        d = b.new("ShaderNodeBsdfDiffuse")
        b.links.new(colour, d.inputs["Color"])
        both = b.new("ShaderNodeMixShader")
        b.links.new(dist.outputs[name], both.inputs[0])
        b.links.new(shader, both.inputs[1])
        b.links.new(d.outputs[0], both.inputs[2])
        shader = both.outputs[0]
    return shader


def _mixed(b, yes, a, c):
    both = b.new("ShaderNodeMixShader")
    b.links.new(yes, both.inputs[0])
    b.links.new(a, both.inputs[1])
    b.links.new(c, both.inputs[2])
    return both.outputs[0]


def _of(ob, name: str) -> tuple:
    if name == "fr_seabed_bump":                               # (its ripples: shaded, the bed itself is flat)
        return 1.0, 1.0, 1.0
    v = ob.get(name, 0.0)
    v = tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else (v,) * 3
    return tuple(float(q) for q in (*v, 0.0, 0.0, 0.0)[:3])


def _as_it_lay(m, ob):
    """``ob``'s material (the seabed) copied into ``m``: what was not dug keeps its look. Returns its shader's socket."""
    src = ob.data.materials[0].node_tree
    nt = m.node_tree
    made = {}
    for n in src.nodes:
        if n.bl_idname == "ShaderNodeOutputMaterial":
            continue
        if n.bl_idname == "ShaderNodeAttribute" and n.attribute_type == "OBJECT":       # (what only the seabed's object knows)
            made[n.name] = q = nt.nodes.new("ShaderNodeCombineXYZ")
            for i, v in enumerate(_of(ob, n.attribute_name)):
                q.inputs[i].default_value = v
            continue
        q = nt.nodes.new(n.bl_idname)
        made[n.name] = q
        for p in n.bl_rna.properties:
            if not p.is_readonly and p.identifier not in ("parent", "select", "location", "location_absolute", "warning_propagation"):
                try:
                    setattr(q, p.identifier, getattr(n, p.identifier))
                except (AttributeError, TypeError, ValueError):
                    pass
        ramp = getattr(n, "color_ramp", None)
        if ramp is not None:
            while len(q.color_ramp.elements) < len(ramp.elements):
                q.color_ramp.elements.new(0.5)
            for a, b in zip(q.color_ramp.elements, ramp.elements):
                a.position, a.color = b.position, b.color
        for a, b in zip(q.inputs, n.inputs):
            if hasattr(b, "default_value"):
                try:
                    a.default_value = b.default_value
                except (AttributeError, TypeError, ValueError):
                    pass
        for a, b in zip(q.outputs, n.outputs):
            if n.bl_idname in ("ShaderNodeValue", "ShaderNodeRGB"):
                a.default_value = b.default_value
        if n.bl_idname == "ShaderNodeTexCoord" and n.object is None:
            q.object = ob
            q["fr_seabed"] = True
    for ln in src.links:
        a, b = made.get(ln.from_node.name), made.get(ln.to_node.name)
        if a is not None and b is not None:
            nt.links.new(a.outputs[0 if a.bl_idname != ln.from_node.bl_idname else list(ln.from_node.outputs).index(ln.from_socket)],
                         b.inputs[list(ln.to_node.inputs).index(ln.to_socket)])
    out = next((n for n in src.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    got = out.inputs["Surface"].links[0] if out is not None and out.inputs["Surface"].is_linked else None
    return made[got.from_node.name].outputs[list(got.from_node.outputs).index(got.from_socket)] if got is not None else None


def _is_sand(b, sand: tuple, kinds: tuple):
    """1 where the terrain's ground is one of its sand slots, 0 elsewhere, with a ragged edge."""
    n = min(len(kinds), 4 * len(GL.LEVELS))
    base = GL._bases(b, list(range(n)))
    high = [GL.level(b, base[i], kinds[i]) for i in range(n)]
    best = [GL._highest(b, [high[i] for i in range(n) if (i in sand) is yes]) for yes in (True, False)]
    at = b.new("ShaderNodeNewGeometry").outputs["Position"]
    any_ = b.math("MULTIPLY_ADD", _noise(b, at, 1.7, 4.0), 0.9, -0.45)
    any_ = b.math("MULTIPLY_ADD", GL.toss(b, at, True), 0.15, any_)
    return b.math("GREATER_THAN", b.math("ADD", b.math("SUBTRACT", *best), any_), 0.0)


def material(kind: str, dug: bool = False, over=None, bed=None, sand: tuple = ()):
    """The soil's material. ``dug``: the same, darker in the solid view, so a trench shows there. ``over``: the material of the
    terrain it lies on (the one that mixes its grounds). ``bed``: the seabed's object it lies in. ``sand``: ``on_sand``."""
    if len(sand) == 1:
        kind, sand = sand[0], ()
    ground = GL.mixer(over) if over is not None else None
    own = bed.data.materials[0] if ground is None and bed is not None and len(bed.data.materials) and bed.data.materials[0] is not None \
        and bed.data.materials[0].node_tree is not None else None
    name = f"FR live ground – {kind.lower()}{' (dug)' if dug else ''}{' on the terrain' if ground is not None else ' in the seabed' if own is not None else ''}"
    ng = _group(kind)
    want = f"{VERSION} {ng[TAG]} {ground.name if ground is not None else ''}"
    other = _group(sand[0]) if sand and ground is not None else None
    if other is not None:
        want += f" {other[TAG]} {sand!r}"
    if own is not None:
        want += f" {own.name} {len(own.node_tree.nodes)} {len(own.node_tree.links)} {own.get('fr_env_version', '')} "
        want += str([[round(v, 3) for v in _of(bed, n.attribute_name)] for n in own.node_tree.nodes
                     if n.bl_idname == "ShaderNodeAttribute" and n.attribute_type == "OBJECT"])
    m = next((m for m in bpy.data.materials if m.get(TAG) == want and m.name.startswith(name) and m.library is None
              and bool(m.get("fr_soil_dug")) == dug), None)
    if m is not None:
        for n in m.node_tree.nodes if own is not None else ():         # (a sea made anew has a new seabed object)
            if n.bl_idname == "ShaderNodeTexCoord" and n.get("fr_seabed") and n.object != bed:
                n.object = bed
        return m
    m = bpy.data.materials.get(name)
    if m is None or m.library is not None:
        m = live_made.made("materials", bpy.data.materials.new(name))
    m[TAG], m["fr_soil_dug"] = want, dug
    m.diffuse_color = (*swatch(kind, dug), 1.0)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    gn = b.new("ShaderNodeGroup")
    gn.node_tree = ng
    o = gn.outputs
    shader = _seen(b, o["Near"], o["Far Color"], o["Plain Color"])
    if other is not None:
        gs = b.new("ShaderNodeGroup")
        gs.node_tree = other
        shader = _mixed(b, _is_sand(b, *sand[1:]), shader, _seen(b, gs.outputs["Near"], gs.outputs["Far Color"], gs.outputs["Plain Color"]))
    cover = b.math("MULTIPLY", b.attribute("fr_soil").outputs["Fac"], 2.0, clamp=True)
    if ground is not None:
        gt = b.new("ShaderNodeGroup")
        gt.node_tree = ground
        there = _seen(b, gt.outputs["Near"], gt.outputs["Far Color"], gt.outputs["Plain Color"])
        shader = _mixed(b, _covers(b, cover, o["Order"]), there, shader)
    elif own is not None and (there := _as_it_lay(m, bed)) is not None:
        shader = _mixed(b, _covers(b, cover, o["Order"]), there, shader)
    else:
        # the bed's foot thins out on the floor under it
        thin = b.attribute("fr_rim").outputs["Fac"]
        clear = b.new("ShaderNodeBsdfTransparent")
        shader = _mixed(b, _covers(b, b.math("SUBTRACT", 1.0, thin), o["Order"]), clear.outputs[0], shader)
    b.links.new(shader, b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def crumb_material(kind: str):
    """A crumb's: the soil's colour and wetness on a rough, plain surface (its shape is its own; a third of the soil's cost)."""
    ng = _group(kind)
    want = f"crumbs {VERSION} {ng[TAG]}"
    m = next((m for m in bpy.data.materials if m.get(TAG) == want and m.library is None), None)
    if m is not None:
        return m
    m = live_made.made("materials", bpy.data.materials.new(f"FR live ground – {kind.lower()} (crumbs)"))
    m[TAG] = want
    m.diffuse_color = (*swatch(kind), 1.0)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    gn = b.new("ShaderNodeGroup")
    gn.node_tree = ng
    d = b.new("ShaderNodeBsdfDiffuse")
    grain = _noise(b, b.new("ShaderNodeNewGeometry").outputs["Position"], 26.0, 3.0)
    b.links.new(b.vec("SCALE", gn.outputs["Far Color"], scale=b.math("MULTIPLY_ADD", grain, 1.5, 0.12)), d.inputs["Color"])
    bump = b.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    b.links.new(b.math("MULTIPLY", grain, 0.03), bump.inputs["Height"])
    bump.inputs["Distance"].default_value = 1.0
    b.links.new(bump.outputs[0], d.inputs["Normal"])
    b.links.new(d.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _covers(b, much, order):
    """1 where soil lies, 0 where what is under it shows: its thin end goes grain by grain (``order``: the hollows first)."""
    at = b.new("ShaderNodeNewGeometry").outputs["Position"]
    any_ = b.math("MULTIPLY", GL.toss(b, at, True), 0.18)
    need = b.math("MULTIPLY_ADD", order, 0.74, any_)
    return b.math("GREATER_THAN", b.math("MULTIPLY", much, 1.0), b.math("ADD", need, 0.01))


def levels(scene, water: float | None, sea: float | None, seabed: bool = False) -> None:
    """The heights the material asks for (world z, m) and the light on a ``seabed``, on the scene; written only when they change."""
    from . import ocean_floor
    light = tuple(round(float(v), 4) for v in ocean_floor.light_of(scene.fresing)) if seabed else (1.0, 1.0, 1.0)
    if LIGHT not in scene or any(abs(a - b) > 1e-4 for a, b in zip(scene[LIGHT], light)):
        scene[LIGHT] = light
    top = max([v for v in (water, sea) if v is not None], default=NONE)
    for name, v in ((WATER, top), (SEA, NONE if sea is None else sea)):
        if abs(float(scene.get(name, 0.0)) - v) > 1e-6:
            scene[name] = float(v)


def water_of(scene) -> tuple:
    """(the ground water, the sea) as world heights; None where there is none."""
    from . import surroundings
    s = scene.fresing.soil
    root = surroundings.root_object()
    sea = surroundings.waterline(scene) if root is not None and root.get("fr_kind") == "SEA" else None
    return (float(s.water) if s.water_on else None), sea
