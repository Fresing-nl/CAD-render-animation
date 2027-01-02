"""The look of moving water: the river's own with foam over it (task 0862b), ripples on it and stirred-up soil in it, the drops and
the wet band on the parts (task 0862c). The water reads what ``moving_water.LAYERS`` says, two numbers a UV layer: ``fr_df`` =
depth (m), foam (0 … 1); ``fr_c1`` / ``fr_c2`` = how far the water carried the pattern since each of its two phases began (m);
``fr_mix`` = the first phase's share, how much the water differs from the river (0 … 1: all of it is 0 at the window's border, so
there it is the river's own look); ``fr_uv`` = its speed (m/s); ``fr_sc`` = stirred-up soil (kg/m2), how much of the bed is mud.
Raise ``moving_water.LOOK`` when it changes."""

from __future__ import annotations

import math

import bpy

from . import live_made, maker_water

TAG = "fr_moving_water"          # on what is made here (``moving_water.sweep`` takes it away with the last tick)


# The foam's pattern: bubbles that crowd together leave holes, big ones between small ones; the walls between the holes are the
# foam. More foam = thicker walls, until they close (dense white); less = thin walls that tear. Sizes in m, shares of the pattern.
# (The owner's sheet of 24 Dec, letters A - D: this is B.)
FROTH = dict(thread=(0.30, 0.30), hole=(0.12, 0.34), small=(0.05, 0.26), bubble=(0.020, 0.14),   # holes: how wide, their share
             bend=(0.40, 0.12),              # the pattern bent: over how much water, how far
             spread=(0.55, 0.62),            # thick and thin places: how wide, how much
             need=(1.0, 0.12, 0.60),         # how thick a wall must be to be foam: with none, with much; what "much" is
             rim=0.26, thin=0.42,            # how soft its rim is; how white the single bubbles round it are
             milk=0.75)                      # lighter water under it


def _pattern(b, at, seed: float, k: dict):
    """The foam's pattern at the places ``at`` (m, a vector socket): 0 in the middle of a hole … about 1 on a thick wall."""
    at = b.vec("ADD", at, (seed * 7.31, seed * 3.17, 0.0))
    bend = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
    bend.inputs["Scale"].default_value, bend.inputs["Detail"].default_value = 1.0 / k["bend"][0], 2.0
    b.put(bend.inputs["Vector"], at)
    at = b.vec("ADD", at, b.vec("SCALE", b.vec("SUBTRACT", bend.outputs["Color"], (0.5, 0.5, 0.5)), scale=2 * k["bend"][1]))

    def cells(size, **kw):
        v = b.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", **kw)
        v.inputs["Scale"].default_value = 1.0 / size
        b.put(v.inputs["Vector"], at)
        return v.outputs["Distance"]
    thick = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
    thick.inputs["Scale"].default_value, thick.inputs["Detail"].default_value = 1.0 / k["spread"][0], 4.0
    b.put(thick.inputs["Vector"], at)
    total = b.math("MULTIPLY", b.math("SUBTRACT", thick.outputs["Fac"], 0.5), k["spread"][1])
    for name, a, z, lo, hi, kind in (("thread", 0.0, 0.34, 1.0, 0.0, "DISTANCE_TO_EDGE"), ("hole", 0.12, 0.62, 0.0, 1.0, "F1"),
                                     ("small", 0.12, 0.62, 0.0, 1.0, "F1"), ("bubble", 0.0, 0.8, 1.0, 0.0, "F1")):
        if k[name][1]:
            total = b.acc(total, b.ramp(cells(k[name][0], feature=kind), a, z, lo, hi), k[name][1])
    return total


# Ripples: noise in three fixed directions, each long one way; where the water runs, the one that lies along it shows (a pattern
# turned with the flow from place to place would be torn round and round), where it is thrown about, all three cross.
RIPPLES = dict(size=0.075, long=2.1, high=0.013, ways=3)
MUD = ((0.17, 0.115, 0.060), (0.080, 0.058, 0.036))      # the water's colour over stirred-up sand or silt, over mud (linear)
MUDDY = 7.0                                              # how fast it closes: 1 − e^(−MUDDY x kg/m2)


def _ripples(b, mix, stir, speed):
    """The ripples' height (about −1 … 1, 0 where the river is as it was)."""
    P = b.new("ShaderNodeNewGeometry").outputs["Position"]
    k = RIPPLES
    fast = b.vec("LENGTH", speed)
    way = b.vec("NORMALIZE", speed)
    cross = b.ramp(stir, 0.25, 0.8, smooth=True)
    total = None
    for drift, share in (("fr_c1", mix), ("fr_c2", b.math("SUBTRACT", 1.0, mix))):
        at = b.vec("SUBTRACT", P, _two(b, drift))
        one = None
        for i in range(k["ways"]):
            a = math.pi * i / k["ways"] + 0.2
            d, e = (math.cos(a), math.sin(a), 0.0), (-math.sin(a), math.cos(a), 0.0)
            n = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 1.0
            b.put(n.inputs["Vector"], b.comb(
                b.math("MULTIPLY_ADD", b.vec("DOT_PRODUCT", at, d), 1 / (k["size"] * k["long"]), 13.7 * i),
                b.math("MULTIPLY", b.vec("DOT_PRODUCT", at, e), 1 / k["size"]), 0.0))
            along = b.math("POWER", b.math("ABSOLUTE", b.vec("DOT_PRODUCT", way, d)), 4.0)
            w = b.math("MAXIMUM", along, b.math("MULTIPLY_ADD", cross, 0.45, 0.22))
            one = b.acc(one, b.math("SUBTRACT", n.outputs["Fac"], 0.5), w)
        total = b.acc(total, one, share)
    much = b.math("MULTIPLY", b.ramp(stir, 0.03, 0.40), b.ramp(fast, 0.15, 1.1, 0.0, 1.0))
    return b.math("MULTIPLY", total, b.math("MULTIPLY", much, 2.0)), fast


def _with_ripples(b, mix, stir, speed):
    """Ripples on every shader of the river's own: its normals go through them; in a part's lee the river's own waves
    lie down too. -> the normal they have now (None: the river's look has none)."""
    nt = b.nt
    ends: dict = {}
    for ln in list(nt.links):
        if ln.to_socket.name == "Normal" and ln.to_node.bl_idname.startswith("ShaderNodeBsdf"):
            ends.setdefault(ln.from_socket, []).append(ln.to_socket)
    if not ends:
        return None
    high, fast = _ripples(b, mix, stir, speed)
    lee = b.math("MULTIPLY", b.ramp(stir, 0.25, 0.6), b.ramp(fast, 0.15, 0.7, 0.85, 0.0))
    flat = b.new("ShaderNodeNewGeometry").outputs["Normal"]
    bump = b.new("ShaderNodeBump")                       # (one for all: it asks for the height three times over)
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, RIPPLES["high"]
    b.put(bump.inputs["Height"], high)
    lean = b.vec("SUBTRACT", bump.outputs["Normal"], flat)
    for src, to in ends.items():
        calm = b.vec("ADD", b.vec("SCALE", src, scale=b.math("SUBTRACT", 1.0, lee)), b.vec("SCALE", flat, scale=lee))
        out = b.vec("NORMALIZE", b.vec("ADD", b.vec("NORMALIZE", calm), lean))
        for s in to:
            nt.links.new(out, s)
    return out


def _muddy(b, base, cloud, mud, mix, normal):
    """``base`` with stirred-up soil in it: brown, in billows that go with the water, as shiny as the water beside it."""
    P = b.new("ShaderNodeNewGeometry").outputs["Position"]
    billow = None
    for drift, share in (("fr_c1", mix), ("fr_c2", b.math("SUBTRACT", 1.0, mix))):
        n = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.7, 4.0
        b.put(n.inputs["Vector"], b.vec("SUBTRACT", P, _two(b, drift)))
        billow = b.acc(billow, n.outputs["Fac"], share)
    thick = b.math("MULTIPLY", cloud, b.ramp(billow, 0.30, 0.68, 0.35, 1.65))
    fac = b.math("SUBTRACT", 1.0, b.math("EXPONENT", b.math("MULTIPLY", thick, -MUDDY)))
    brown = b.new("ShaderNodeBsdfPrincipled")
    tone = b.new("ShaderNodeMix", data_type="RGBA")
    tone.inputs[6].default_value, tone.inputs[7].default_value = (*MUD[0], 1.0), (*MUD[1], 1.0)
    b.put(tone.inputs[0], mud)
    b.put(brown.inputs["Base Color"], tone.outputs[2])
    brown.inputs["Roughness"].default_value, brown.inputs["IOR"].default_value = 0.06, 1.333
    if normal is not None:
        b.put(brown.inputs["Normal"], normal)
    m = b.new("ShaderNodeMixShader")
    b.put(m.inputs[0], b.math("MULTIPLY", fac, 0.93))
    b.put(m.inputs[1], base)
    b.put(m.inputs[2], brown.outputs["BSDF"])
    return m.outputs[0]


def _two(b, name: str):
    at = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name)
    return at.outputs["Vector"]


def _foam(b, foam, base, k=None, names=("fr_mix", "fr_c1", "fr_c2")):
    """``base`` (a shader) with foam over it. ``foam`` = how much, 0 … 1. The pattern lies on the water and goes where the water
    goes: carried along by two drifts in turn (``fr_c1``, ``fr_c2``), each starts afresh while the other one shows."""
    k = k or FROTH
    P = b.new("ShaderNodeNewGeometry").outputs["Position"]
    one = b.sep(_two(b, names[0]))[0]
    other = b.math("SUBTRACT", 1.0, one)
    p1 = _pattern(b, b.vec("SUBTRACT", P, _two(b, names[1])), 1.0, k)
    p2 = _pattern(b, b.vec("SUBTRACT", P, _two(b, names[2])), 2.0, k)
    mean = 0.45
    both = b.acc(b.math("MULTIPLY", b.math("SUBTRACT", p1, mean), one), b.math("SUBTRACT", p2, mean), other)
    # (the middle of two patterns is flatter than either: stretched back, or the foam would pulse)
    size = b.math("SQRT", b.math("MULTIPLY_ADD", one, one, b.math("MULTIPLY", other, other)))
    wall = b.math("ADD", b.math("DIVIDE", both, size), mean)
    need = b.ramp(foam, 0.02, k["need"][2], k["need"][0], k["need"][1])                       # how thick a wall must be to be foam
    over = b.math("SUBTRACT", wall, need)
    here = b.ramp(foam, 0.015, 0.10)
    thin = b.math("MULTIPLY", b.ramp(over, -k["rim"], 0.06, smooth=True), k["thin"])         # its rim: single bubbles, half clear
    lace = b.math("MULTIPLY", b.math("MAXIMUM", thin, b.ramp(over, 0.0, k["rim"], smooth=True)), here)
    white = b.new("ShaderNodeBsdfPrincipled")
    tone = b.new("ShaderNodeMix", data_type="RGBA")                 # thin foam lets some of the water through
    tone.inputs[6].default_value, tone.inputs[7].default_value = (0.55, 0.63, 0.64, 1.0), (0.83, 0.86, 0.86, 1.0)
    b.put(tone.inputs[0], b.ramp(over, 0.0, 0.7))
    b.put(white.inputs["Base Color"], tone.outputs[2])
    white.inputs["Roughness"].default_value = 0.5
    bump = b.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value, bump.inputs["Strength"].default_value = 0.02, 0.6
    # (rounded, and thick foam keeps its bubbles: never one flat white)
    b.put(bump.inputs["Height"], b.math("SMOOTH_MIN", over, 0.9, 0.5))
    b.put(white.inputs["Normal"], bump.outputs["Normal"])
    # small bubbles under the water round the foam: lighter, greener water
    milk = b.new("ShaderNodeBsdfDiffuse")
    milk.inputs["Color"].default_value = (0.20, 0.34, 0.33, 1.0)
    under = b.new("ShaderNodeMixShader")
    b.put(under.inputs[0], b.ramp(foam, 0.03, 0.6, 0.0, k["milk"], smooth=True))
    b.put(under.inputs[1], base)
    b.put(under.inputs[2], milk.outputs[0])
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.math("MULTIPLY", lace, 0.94))
    b.put(mix.inputs[1], under.outputs[0])
    b.put(mix.inputs[2], white.outputs["BSDF"])
    return mix.outputs[0]


def water(river, name: str):
    """The river's own material with ripples, stirred-up soil and foam where the water moves: beside the window, and wherever
    the parts change nothing, it is the river's."""
    from .surroundings import _NB
    mat = river.copy()
    for k in (maker_water.MAT_TAG, maker_water.MAT_KEY):
        if k in mat:
            del mat[k]                                   # (it is no body's own material: ``maker_water`` leaves it alone)
    mat.name, mat[TAG] = name, "look"
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    if out is None or not out.inputs["Surface"].links:
        return mat
    b = _NB(nt)
    outs = [o for o in nt.nodes if o.bl_idname == "ShaderNodeOutputMaterial" and o.inputs["Surface"].links]    # a picked water
    two = b.sep(_two(b, "fr_df"))                                              # (task 1035i) has one more, for Cycles
    for n in [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fr_depth"]:
        for ln in list(n.outputs["Fac"].links):             # the river's own depth comes from the same layer
            nt.links.new(two[0], ln.to_socket)
    mix, stir = b.sep(_two(b, "fr_mix"))[:2]
    normal = _with_ripples(b, mix, stir, _two(b, "fr_uv"))
    soil = b.sep(_two(b, "fr_sc"))
    for o in outs:
        base = _muddy(b, o.inputs["Surface"].links[0].from_socket, soil[0], soil[1], mix, normal)
        b.put(o.inputs["Surface"], _foam(b, two[1], base))
    return mat


def _made(kind: str, name: str, key: str, *more):
    got = live_made.made(kind, getattr(bpy.data, kind).new(name, *more))
    got[TAG] = key
    return got


# The spray: each drop of the water's own is a small lump drawn out along its way, with finer drops round it – most of them very
# fine, a few larger –, all flying with it. What is by chance is taken from the drop's own size: it stays the same drop in every
# picture, whatever its number in the list is then.
FINER = 16                      # finer drops round each one
LUMP = 0.62                      # the solver's drop drawn as one lump of so much of its size, the rest in the finer ones
SPREAD = (0.060, 0.030)         # m round it, s before and behind it on its way


def drops(ob) -> None:
    """The points of ``ob`` as spray (Geometry Nodes). ``velocity`` on it is what Blender's motion blur goes by: the drops of one
    picture are other ones than those of the next, places alone would draw lines from one to the other."""
    mats = []
    for name, tone, clear in (("", (0.86, 0.90, 0.92, 1.0), 0.55), (" fine", (0.90, 0.93, 0.95, 1.0), 0.50)):
        mat = _made("materials", f"FR moving water drops{name}", "spray")
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = tone
        b.inputs["Roughness"].default_value = 0.2
        b.inputs["Alpha"].default_value = clear
        mats.append(mat)
    ng = _made("node_groups", "FR moving water drops", "spray", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links

    def node(kind, props=None, **puts):
        n = N.new(kind)
        for k, v in (props or {}).items():
            setattr(n, k, v)
        for k, v in puts.items():
            put(n.inputs[k.replace("_", " ")] if not k.startswith("i") or not k[1:].isdigit() else n.inputs[int(k[1:])], v)
        return n

    def put(sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            L.new(v, sock)
        else:
            sock.default_value = v

    def store(geo, name, kind, v):
        n = node("GeometryNodeStoreNamedAttribute", dict(data_type=kind, domain="POINT"), Geometry=geo, Name=name)
        put(next(s for s in n.inputs if s.name == "Value" and s.enabled), v)
        return n.outputs["Geometry"]

    def named(name, kind):
        n = node("GeometryNodeInputNamedAttribute", dict(data_type=kind), Name=name)
        return next(s for s in n.outputs if s.name == "Attribute" and s.enabled)

    def math_(op, a, b_=None, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b_, c)):
            if v is not None:
                put(n.inputs[i], v)
        return n.outputs[0]

    def vec(op, a, b_=None, scale=None):
        n = N.new("ShaderNodeVectorMath")
        n.operation = op
        put(n.inputs[0], a)
        if b_ is not None:
            put(n.inputs[1], b_)
        if scale is not None:
            put(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op == "LENGTH" else n.outputs["Vector"]
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    # three points a drop (``moving_water._write_spray``): the first third its places, then the speeds, then size and shutter
    count = node("GeometryNodeAttributeDomainSize", Geometry=gi.outputs[0])
    room = node("FunctionNodeIntegerMath", dict(operation="DIVIDE"), i0=count.outputs["Point Count"], i1=3).outputs[0]
    index, place = N.new("GeometryNodeInputIndex").outputs[0], N.new("GeometryNodeInputPosition").outputs[0]

    def third(k: int):
        """The position ``k`` thirds further on."""
        at = node("FunctionNodeIntegerMath", dict(operation="MULTIPLY_ADD"), i0=room, i1=k, i2=index).outputs[0]
        return node("GeometryNodeSampleIndex", dict(data_type="FLOAT_VECTOR"), Geometry=gi.outputs[0], Value=place,
                    Index=at).outputs["Value"]
    size3 = N.new("ShaderNodeSeparateXYZ")
    L.new(third(2), size3.inputs[0])
    geo = store(gi.outputs[0], "velocity", "FLOAT_VECTOR", third(1))
    geo = store(geo, "fr_s", "FLOAT", size3.outputs["X"])
    geo = store(geo, "fr_t", "FLOAT", size3.outputs["Y"])
    mine = node("FunctionNodeCompare", dict(data_type="INT", operation="LESS_THAN"))
    ints = [s for s in mine.inputs if s.enabled]
    put(ints[0], index)
    put(ints[1], room)
    some = node("FunctionNodeCompare", dict(data_type="FLOAT", operation="GREATER_THAN"))
    put(some.inputs[0], size3.outputs["X"])
    there = node("FunctionNodeBooleanMath", i0=mine.outputs[0], i1=some.outputs[0]).outputs[0]
    geo = node("GeometryNodeSeparateGeometry", dict(domain="POINT"), Geometry=geo, Selection=there).outputs["Selection"]
    speed, size, shut = named("velocity", "FLOAT_VECTOR"), named("fr_s", "FLOAT"), named("fr_t", "FLOAT")
    size = math_("MULTIPLY", size, LUMP)
    who = math_("FRACT", math_("MULTIPLY", size, 91357.0))      # by chance, but always the same for the same drop
    who = node("FunctionNodeFloatToInt", i0=math_("MULTIPLY", who, 1.0e6)).outputs[0]

    def chance(kind, seed, lo, hi):
        n = node("FunctionNodeRandomValue", dict(data_type=kind), ID=who, Seed=seed)
        a, b_ = [s for s in n.inputs if s.enabled and s.name in ("Min", "Max")]
        a.default_value, b_.default_value = lo, hi
        return next(s for s in n.outputs if s.enabled)

    # the lumps
    ball = node("GeometryNodeMeshIcoSphere", Radius=1.0, Subdivisions=2)
    turn = node("FunctionNodeAlignRotationToVector", dict(axis="Z"), Vector=speed)
    long_ = math_("MULTIPLY_ADD", vec("LENGTH", speed), shut, size)
    xyz = N.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((size, math_("MULTIPLY", size, chance("FLOAT", 3, 0.55, 1.0)), long_)):
        put(xyz.inputs[i], v)
    lumps = node("GeometryNodeInstanceOnPoints", Points=geo, Instance=ball.outputs["Mesh"], Rotation=turn.outputs["Rotation"],
                 Scale=xyz.outputs[0])
    lumps = node("GeometryNodeRealizeInstances", Geometry=lumps.outputs["Instances"])
    lumps = node("GeometryNodeSetMaterial", Geometry=lumps.outputs[0], Material=mats[0])
    # the finer ones round them
    many = node("GeometryNodeDuplicateElements", dict(domain="POINT"), Geometry=geo, Amount=FINER)
    k = many.outputs["Duplicate Index"]
    seed = node("FunctionNodeIntegerMath", dict(operation="MULTIPLY_ADD"), i0=k, i1=17, i2=5).outputs[0]
    seed2 = node("FunctionNodeIntegerMath", dict(operation="ADD"), i0=seed, i1=1).outputs[0]
    seed3 = node("FunctionNodeIntegerMath", dict(operation="ADD"), i0=seed, i1=2).outputs[0]
    off = vec("ADD", vec("SCALE", chance("FLOAT_VECTOR", seed, (-1, -1, -1), (1, 1, 1)), scale=SPREAD[0]),
              vec("SCALE", speed, scale=chance("FLOAT", seed2, -SPREAD[1], SPREAD[1])))
    moved = node("GeometryNodeSetPosition", Geometry=many.outputs["Geometry"], Offset=off)
    small = math_("MULTIPLY", size, math_("MULTIPLY_ADD", math_("POWER", chance("FLOAT", seed3, 0.0, 1.0), 4.0), 0.62, 0.13))
    fine = node("GeometryNodeMeshToPoints", Mesh=moved.outputs[0], Radius=small)
    fine = node("GeometryNodeSetMaterial", Geometry=fine.outputs[0], Material=mats[1])
    both = N.new("GeometryNodeJoinGeometry")
    L.new(fine.outputs[0], both.inputs[0])
    L.new(lumps.outputs[0], both.inputs[0])
    L.new(both.outputs[0], go.inputs[0])
    ob.modifiers.new("FR moving water drops", "NODES").node_group = ng


def wet(ob) -> None:
    """The wet band: what lies under it shows through, darker, with a film of water over it. ``fr_wet`` = how far under
    the wet line, how far under the water (m, + under); ``fr_at``, ``fr_up`` = the place on the part (its own coordinates, m): the patches stay on it."""
    from .surroundings import _NB
    mat = _made("materials", "FR moving water wet band", "wet")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    two = b.sep(_two(b, "fr_wet"))
    n = b.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 9.0, 4.0
    b.put(n.inputs["Vector"], b.vec("ADD", _two(b, "fr_at"), b.comb(0.0, 0.0, b.sep(_two(b, "fr_up"))[0])))
    rag = b.math("SUBTRACT", n.outputs["Fac"], 0.5)
    # up to the water's line and a little over it (it climbs and splashes); where the water was before, drying in patches
    now = b.ramp(b.math("MULTIPLY_ADD", rag, 0.10, two[1]), -0.050, -0.020, smooth=True)
    was = b.ramp(b.math("MULTIPLY_ADD", rag, 0.22, two[0]), -0.045, 0.045, 0.0, 0.85, smooth=True)
    front = b.math("SUBTRACT", 1.0, b.new("ShaderNodeNewGeometry").outputs["Backfacing"])
    much = b.math("MULTIPLY", b.math("MAXIMUM", now, was), front)
    tint = b.new("ShaderNodeMix", data_type="RGBA")
    tint.inputs[6].default_value, tint.inputs[7].default_value = (1.0, 1.0, 1.0, 1.0), (0.42, 0.40, 0.37, 1.0)
    b.put(tint.inputs[0], much)
    clear = b.new("ShaderNodeBsdfTransparent")
    b.put(clear.inputs[0], tint.outputs[2])
    film = b.new("ShaderNodeBsdfGlossy")
    film.inputs["Roughness"].default_value = 0.12
    look = b.new("ShaderNodeFresnel")
    look.inputs["IOR"].default_value = 1.33
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.math("MULTIPLY", look.outputs[0], much))
    b.put(mix.inputs[1], clear.outputs[0])
    b.put(mix.inputs[2], film.outputs[0])
    out = b.new("ShaderNodeOutputMaterial")
    b.put(out.inputs["Surface"], mix.outputs[0])
    ob.data.materials.append(mat)
    for a in ("visible_shadow", "visible_diffuse", "visible_transmission"):
        setattr(ob, a, False)


def prints(ob, sand=False):
    """Dark wet rubber tracks. The ground shows through the film, also on painted roads."""
    from .surroundings import _NB
    mat = _made("materials", "FR water on the ground", "prints")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    amount, across, _ = b.sep(_two(b, "fr_water_out"))
    grooves = b.math("ABSOLUTE", b.math("SINE", b.math("MULTIPLY", across, 15.708)))
    n = b.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 31
    b.put(n.inputs["Vector"], b.new("ShaderNodeNewGeometry").outputs["Position"])
    tread = b.math("MULTIPLY_ADD", b.ramp(grooves, .06, .25), .6, .4)
    edge = b.math("MINIMUM", across, b.math("SUBTRACT", 1., across))
    torn = b.ramp(b.math("MULTIPLY_ADD", n.outputs["Fac"], .12, edge), .045, .18)
    wet = b.math("MULTIPLY", b.math("MULTIPLY", amount, tread),
                 b.math("MULTIPLY", torn, b.math("MULTIPLY_ADD", n.outputs["Fac"], .65, .42)))
    clear = b.new("ShaderNodeBsdfTransparent")
    b.put(clear.inputs[0], b.math("MULTIPLY_ADD", wet, -.72, 1.))
    glossy = b.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Roughness"].default_value = .18
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.math("MULTIPLY", wet, .16))
    b.put(mix.inputs[1], clear.outputs[0])
    b.put(mix.inputs[2], glossy.outputs[0])
    if sand:
        from . import soil_look
        group = b.new("ShaderNodeGroup")
        group.name = "Wet sand"
        group.node_tree = soil_look._group("Wet sand")
        b.put(mix.inputs[0], wet)
        b.put(mix.inputs[1], b.new("ShaderNodeBsdfTransparent").outputs[0])
        b.put(mix.inputs[2], group.outputs["Near"])
    b.put(b.new("ShaderNodeOutputMaterial").inputs["Surface"], mix.outputs[0])
    ob.data.materials.append(mat)
    ob.visible_shadow = False


def runoff(ob):
    """Reflections on the lip of a ring, broken water and strings."""
    from .surroundings import _NB
    mat = _made("materials", "FR water leaving a part", "runoff")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = _NB(nt)
    amount, across, _ = b.sep(_two(b, "fr_water_out"))
    noise = b.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.
    b.put(noise.inputs["Vector"], b.new("ShaderNodeNewGeometry").outputs["Position"])
    white = b.new("ShaderNodeBsdfPrincipled")
    white.inputs["Roughness"].default_value = .14
    b.put(white.inputs["Base Color"], b.math("MULTIPLY_ADD", across, .46, .22))
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.math("MULTIPLY", amount, b.math("MULTIPLY_ADD", noise.outputs["Fac"], 1.65, -.19)))
    b.put(mix.inputs[1], b.new("ShaderNodeBsdfTransparent").outputs[0])
    b.put(mix.inputs[2], white.outputs[0])
    b.put(b.new("ShaderNodeOutputMaterial").inputs["Surface"], mix.outputs[0])
    ob.data.materials.append(mat)
    ob.visible_shadow = False
