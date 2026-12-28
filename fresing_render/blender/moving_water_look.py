"""The look of moving water: the river's own with foam over it (task 0862b; ripples, mud, spray and a wet band are 0862c's). It
reads what ``moving_water.LAYERS`` says, two numbers a UV layer: ``fr_df`` = depth (m), foam (0 … 1); ``fr_c1`` / ``fr_c2`` = how far the
water carried the foam's pattern since each of its two phases began (m); ``fr_mix`` = the first phase's share. Raise
``moving_water.LOOK`` when it changes."""

from __future__ import annotations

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


def _two(b, name: str):
    at = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name)
    return at.outputs["Vector"]


def _foam(b, foam, base, k=None):
    """``base`` (a shader) with foam over it. ``foam`` = how much, 0 … 1. The pattern lies on the water and goes where the water
    goes: carried along by two drifts in turn (``fr_c1``, ``fr_c2``), each starts afresh while the other one shows."""
    k = k or FROTH
    P = b.new("ShaderNodeNewGeometry").outputs["Position"]
    one = b.sep(_two(b, "fr_mix"))[0]
    other = b.math("SUBTRACT", 1.0, one)
    p1 = _pattern(b, b.vec("SUBTRACT", P, _two(b, "fr_c1")), 1.0, k)
    p2 = _pattern(b, b.vec("SUBTRACT", P, _two(b, "fr_c2")), 2.0, k)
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
    """The river's own material with foam over it where the water breaks: beside the window nothing changes."""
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
    two = b.sep(_two(b, "fr_df"))
    for n in [n for n in nt.nodes if n.bl_idname == "ShaderNodeAttribute" and n.attribute_name == "fr_depth"]:
        for ln in list(n.outputs["Fac"].links):             # the river's own depth comes from the same layer
            nt.links.new(two[0], ln.to_socket)
    b.put(out.inputs["Surface"], _foam(b, two[1], out.inputs["Surface"].links[0].from_socket))
    return mat


def drops(ob) -> None:
    """The points of ``ob`` as small balls, drawn out along their way as an open shutter sees them (Geometry Nodes)."""
    mat = live_made.made("materials", bpy.data.materials.new("FR moving water drops"))
    mat[TAG] = "spray"
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.90, 0.92, 1.0)
    b.inputs["Roughness"].default_value = 0.2
    b.inputs["Alpha"].default_value = 0.7
    ng = live_made.made("node_groups", bpy.data.node_groups.new("FR moving water drops", "GeometryNodeTree"))
    ng[TAG] = "spray"
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ball = N.new("GeometryNodeMeshIcoSphere")
    ball.inputs["Radius"].default_value, ball.inputs["Subdivisions"].default_value = 1.0, 1
    paint = N.new("GeometryNodeSetMaterial")
    paint.inputs["Material"].default_value = mat
    put = N.new("GeometryNodeInstanceOnPoints")
    # three points a drop (``moving_water._write_spray``): the first third its places, then the speeds, then the sizes
    count, room = N.new("GeometryNodeAttributeDomainSize"), N.new("FunctionNodeIntegerMath")
    room.operation = "DIVIDE"
    room.inputs[1].default_value = 3
    index, place = N.new("GeometryNodeInputIndex"), N.new("GeometryNodeInputPosition")
    L.new(gi.outputs[0], count.inputs["Geometry"])
    L.new(count.outputs["Point Count"], room.inputs[0])

    def third(k: int):
        """The position ``k`` thirds further on."""
        at = N.new("FunctionNodeIntegerMath")
        at.operation = "MULTIPLY_ADD"
        at.inputs[1].default_value = k
        L.new(room.outputs[0], at.inputs[0])
        L.new(index.outputs[0], at.inputs[2])
        got = N.new("GeometryNodeSampleIndex")
        got.data_type = "FLOAT_VECTOR"
        L.new(gi.outputs[0], got.inputs["Geometry"])
        L.new(place.outputs[0], got.inputs["Value"])
        L.new(at.outputs[0], got.inputs["Index"])
        return got.outputs["Value"]

    speed, size3 = third(1), N.new("ShaderNodeSeparateXYZ")
    L.new(third(2), size3.inputs[0])
    size = size3.outputs["X"]
    mine, there = N.new("FunctionNodeCompare"), N.new("FunctionNodeBooleanMath")
    mine.data_type, mine.operation = "INT", "LESS_THAN"
    L.new(index.outputs[0], mine.inputs[0])
    L.new(room.outputs[0], mine.inputs[1])
    some = N.new("FunctionNodeCompare")
    some.data_type, some.operation = "FLOAT", "GREATER_THAN"
    L.new(size, some.inputs[0])
    L.new(mine.outputs[0], there.inputs[0])
    L.new(some.outputs[0], there.inputs[1])
    L.new(there.outputs[0], put.inputs["Selection"])
    turn = N.new("FunctionNodeAlignRotationToVector")
    turn.axis = "Z"
    fast = N.new("ShaderNodeVectorMath")
    fast.operation = "LENGTH"
    long_ = N.new("ShaderNodeMath")
    long_.operation = "MULTIPLY_ADD"
    long_.inputs[1].default_value = 0.006
    xyz = N.new("ShaderNodeCombineXYZ")
    L.new(speed, turn.inputs["Vector"])
    L.new(speed, fast.inputs[0])
    L.new(fast.outputs["Value"], long_.inputs[0])
    L.new(size, long_.inputs[2])
    L.new(size, xyz.inputs[0])
    L.new(size, xyz.inputs[1])
    L.new(long_.outputs[0], xyz.inputs[2])
    L.new(ball.outputs["Mesh"], paint.inputs["Geometry"])
    L.new(paint.outputs["Geometry"], put.inputs["Instance"])
    L.new(gi.outputs[0], put.inputs["Points"])
    L.new(turn.outputs["Rotation"], put.inputs["Rotation"])
    L.new(xyz.outputs["Vector"], put.inputs["Scale"])
    L.new(put.outputs["Instances"], go.inputs[0])
    ob.modifiers.new("FR moving water drops", "NODES").node_group = ng
