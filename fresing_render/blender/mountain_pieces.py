"""Mountains in Blender (task 1035a): the rock that stands on the steep ground, boulders, scree stones and ice of
``core/mountain_walls`` as objects, and the looks of rock, scree, soil, turf, snow and ice. Hand-over: ``tasks/1035/a-API.md``.

One material per kind and place ("FR Mountain <kind>"): the values per point (``COVER``, ``WHITE``, ``TONE``) say what lies there and
which colour the rock has, the nodes add what is smaller than a triangle: grains, small cracks, pebbles, tufts, the snow's edge.
The same nodes stand in a group (``group``) with the outputs of ``ground_looks``, for the app's terrain.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import mountain_kinds as MK
from ..core import mountain_walls as MW
from .ground_looks import FAR, OUTS, Nodes, far_is_near, new_outputs

COVER, WHITE, TONE = "fr_mt_cover", "fr_mt_white", "fr_mt_tone"        # rock scree turf soil | snow ice wet crack | rock's colour
TAG, VERSION = "fr_mountain", 1
STONES = "FR Mountain stones"


# ------------------------------------------------------------------------------------------------------------- looks

def _noise(b, at, scale, detail=3.0, rough=0.55, warp=0.0):
    n = b.new("ShaderNodeTexNoise")
    b.links.new(at, n.inputs["Vector"])
    for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", warp)):
        n.inputs[k].default_value = v
    return n.outputs[0]


def _cells(b, at, scale, feature="F1", chance=1.0):
    n = b.new("ShaderNodeTexVoronoi")
    n.feature = feature
    b.links.new(at, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale
    n.inputs["Randomness"].default_value = chance
    return n


def _step(b, v, a, c):
    n = b.new("ShaderNodeMapRange", -500)
    n.interpolation_type = "SMOOTHSTEP"
    b.put(n.inputs[0], v)
    b.put(n.inputs[1], a)
    b.put(n.inputs[2], c)
    return n.outputs[0]


def _up(b, v, k):
    """(0, 0, v x k)"""
    n = b.new("ShaderNodeCombineXYZ")
    b.links.new(b.math("MULTIPLY", v, k), n.inputs[2])
    return n.outputs[0]


def _rgb(c, k=1.0):
    return (*(min(v * k, 1.0) for v in c), 1.0)


def _nodes(b, k, inst: bool = False) -> dict:
    """colour, roughness, relief (m) of kind ``k``; ``inst``: a loose stone (its colour from the instance, no layers over it)."""
    geo = b.new("ShaderNodeNewGeometry")
    at = geo.outputs["Position"]
    if inst:
        co = b.new("ShaderNodeTexCoord")
        own = b.new("ShaderNodeObjectInfo")
        at = b.vec("ADD", co.outputs["Object"], b.vec("SCALE", (37.0, 91.0, 53.0), scale=own.outputs["Random"]))
        tone = b.attribute(TONE, "INSTANCER").outputs["Color"]
        rock = scree = turf = soil = snow = ice = wet = crack = None
    else:
        rock, scree, turf = b.split(b.attribute(COVER).outputs["Color"])
        soil = b.attribute(COVER).outputs["Alpha"]
        snow, ice, wet = b.split(b.attribute(WHITE).outputs["Color"])
        crack = b.attribute(WHITE).outputs["Alpha"]
        tone = b.attribute(TONE).outputs["Color"]
    m = b.math
    up = b.new("ShaderNodeSeparateXYZ")
    b.links.new(geo.outputs["Normal"], up.inputs[0])
    up = up.outputs[2]
    g = k.grain
    # ---- rock: grains, small faces, fine cracks, lichen
    coarse, fine = _noise(b, at, 0.45, 5.0, 0.62, 0.3), _noise(b, at, 7.0, 4.0, 0.7)
    # cracks: long, nearly straight, broken off, across the layers in two directions; and the thin layers themselves
    d, w = math.radians(k.dip[0]), math.radians(k.dip[1])
    ax = (math.sin(d) * math.sin(w), math.sin(d) * math.cos(w), math.cos(d))
    over_ = m("MULTIPLY_ADD", coarse, 0.08, b.vec("DOT_PRODUCT", at, ax))                 # m up through the layers
    thin = 0.0
    for n, way in enumerate(((0.80, 0.55, 0.24), (-0.50, 0.84, 0.20))):
        gap = k.joint[-1] * (1.1 + 0.6 * n)
        v = m("ADD", m("DIVIDE", b.vec("DOT_PRODUCT", at, way), gap), m("MULTIPLY", _noise(b, at, 0.30 / gap, 3.0, 0.5), 0.5))
        v = m("MULTIPLY", m("ABSOLUTE", m("SUBTRACT", m("FRACT", v), 0.5)), gap)
        here = _step(b, _noise(b, b.vec("ADD", at, (0.0, 31.0 + n, 7.0)), 0.5 / gap, 1.0), 0.50, 0.62)
        thin = m("MAXIMUM", thin, m("MULTIPLY", m("SUBTRACT", 1.0, _step(b, v, 0.002, 0.018)), here))
    leaf = _noise(b, b.vec("ADD", b.vec("SCALE", at, scale=0.05), _up(b, over_, 1.7)), 1.0, 3.0, 0.55) if k.plates > 0 and not inst else 0.5
    grit, pit = _noise(b, at, 38.0, 3.0, 0.7), _step(b, _noise(b, at, 13.0, 3.0, 0.6), 0.58, 0.72)            # crystals a finger wide, small hollows
    if inst:
        thin = 0.0                                          # (a loose stone has broken along its cracks already)
    face = _cells(b, b.vec("ADD", at, b.vec("SCALE", (1.0, 0.7, 1.3), scale=m("MULTIPLY", coarse, 1.6))), 1.9 / k.joint[-1]).outputs["Color"]
    f1, f2, _f3 = b.split(face)
    relief = m("ADD", m("MULTIPLY", m("SUBTRACT", coarse, 0.5), 0.10 * g), m("MULTIPLY", m("SUBTRACT", fine, 0.5), 0.034 * g))
    relief = m("ADD", relief, m("MULTIPLY", f1, 0.036 * g * (1.0 - 0.8 * k.smooth)))
    relief = m("SUBTRACT", relief, m("MULTIPLY", thin, 0.05))
    relief = m("ADD", relief, m("SUBTRACT", m("MULTIPLY", grit, 0.007 * g), m("MULTIPLY", pit, 0.010 * g)))
    if k.plates > 0 and not inst:
        relief = m("ADD", relief, m("MULTIPLY", _step(b, leaf, 0.42, 0.58), 0.07 * k.plates))
    c = b.mix("RGBA", 1.0, tone, (1, 1, 1, 1), "MULTIPLY")
    shade = m("ADD", -0.13, m("ADD", m("MULTIPLY", fine, 1.05), m("ADD", m("MULTIPLY", f2, 0.20), m("MULTIPLY", grit, 1.0))))
    shade = m("MULTIPLY", shade, m("SUBTRACT", 1.0, m("MULTIPLY", pit, 0.28)))
    if k.plates > 0 and not inst:
        shade = m("ADD", shade, m("MULTIPLY", m("SUBTRACT", leaf, 0.5), 0.6 * k.plates))
    shade = m("MULTIPLY", shade, m("SUBTRACT", 1.0, m("MULTIPLY", thin, 0.35)))
    c = b.vec("SCALE", c, scale=shade)
    if not inst:                                             # seen from afar: light and dark faces, water that ran down, sharp at any distance
        broad = _noise(b, at, 0.085, 9.0, 0.66, 0.3)
        c = b.vec("SCALE", c, scale=m("ADD", 0.18, m("MULTIPLY", broad, 1.64)))
        run = _noise(b, b.vec("ADD", b.vec("MULTIPLY", at, (1.0, 1.0, 0.05)), b.vec("SCALE", (0.12, 0.12, 0.0), scale=coarse)), 0.30, 6.0, 0.66)
        some = _step(b, _noise(b, at, 0.022, 3.0, 0.55), 0.36, 0.52)
        run = m("MULTIPLY", m("MULTIPLY", _step(b, run, 0.52, 0.59), some), m("SUBTRACT", 1.0, _step(b, up, 0.45, 0.75)))
        c = b.mix("RGBA", m("MULTIPLY", run, min(0.95 * k.streak, 0.85)), c, _rgb(k.rock[2]))
        # the joints between its blocks as thin dark lines, sharp at any distance (the blocks themselves are drawn only near)
        q = b.vec("MULTIPLY", b.vec("ADD", at, b.vec("SCALE", (1.0, 1.3, 0.8), scale=m("MULTIPLY", coarse, 1.2))), (1.0, 1.0, 1.0 / max(k.upright, 0.5)))
        lines = 0.0
        for size, dark in ((k.joint[0], 0.46), (k.joint[1], 0.26)):
            v = _cells(b, q, 1.0 / size, "DISTANCE_TO_EDGE", 0.9).outputs[0]
            lines = m("MAXIMUM", lines, m("MULTIPLY", m("SUBTRACT", 1.0, _step(b, v, 0.010, 0.055)), dark))
        gaps = _step(b, _noise(b, at, 0.09, 3.0), 0.42, 0.60)      # (never a closed net: a joint runs out)
        lines = m("MULTIPLY", lines, gaps)
        away = _step(b, b.new("ShaderNodeCameraData").outputs["View Distance"], 25.0, 140.0)
        c = b.vec("SCALE", c, scale=m("SUBTRACT", 1.0, m("MULTIPLY", m("MULTIPLY", lines, away), (1.0 - 0.6 * k.smooth) * k.joints_far)))
        if k.holes > 0:
            v = _cells(b, b.vec("ADD", at, b.vec("SCALE", (1.0, 1.0, 1.0), scale=m("MULTIPLY", coarse, 0.7))), 1.3)
            r1, _r2, _r3 = b.split(v.outputs["Color"])
            v = m("MULTIPLY", m("MULTIPLY", m("SUBTRACT", 1.0, _step(b, v.outputs[0], 0.12, 0.34)), _step(b, r1, 0.70, 0.74)), k.holes)
            relief = m("SUBTRACT", relief, m("MULTIPLY", v, 0.16))
            c = b.vec("SCALE", c, scale=m("SUBTRACT", 1.0, m("MULTIPLY", v, 0.45)))
    lich, much = k.lichen
    if much > 0:
        at_ = 0.60 - 0.12 * much
        spots = _step(b, m("ADD", m("MULTIPLY", _noise(b, at, 2.6, 7.0, 0.74), 0.72), m("MULTIPLY", coarse, 0.28)), at_, at_ + 0.035)
        c = b.mix("RGBA", m("MULTIPLY", spots, 0.45 + 0.4 * much), c, _rgb(lich))
    if inst and k.ledge > 0.8:                               # moss on what looks up
        moss = _step(b, m("ADD", up, m("MULTIPLY", m("SUBTRACT", m("ADD", m("MULTIPLY", coarse, 0.5), m("MULTIPLY", _noise(b, at, 2.1, 5.0, 0.7), 0.5)), 0.5), 3.2)), 0.72, 0.90)
        c = b.mix("RGBA", m("MULTIPLY", moss, 0.85), c, b.vec("SCALE", _rgb(k.turf[0])[:3], scale=m("ADD", 0.45, m("MULTIPLY", grit, 1.0))))
        relief = m("ADD", relief, m("MULTIPLY", moss, m("ADD", 0.02, m("MULTIPLY", grit, 0.03))))
    rough = m("ADD", 0.72, m("MULTIPLY", fine, 0.25))
    if inst:
        return {"color": c, "rough": rough, "relief": relief}
    edge = m("SUBTRACT", _noise(b, at, 0.55, 6.0, 0.68), 0.5)                     # frays every border
    # ---- scree: stones of two sizes, each with its own shade
    s0, s1 = k.stone
    big = _cells(b, at, 1.0 / max((s0 * s1) ** 0.5, 0.05))
    small = _cells(b, at, 1.0 / max(s0, 0.03))
    b1, b2, _ = b.split(big.outputs["Color"])
    v1, _v2, _ = b.split(small.outputs["Color"])
    stone = b.vec("SCALE", tone, scale=m("ADD", 0.42, m("ADD", m("MULTIPLY", b1, 0.52), m("MULTIPLY", v1, 0.42))))
    dark = m("ADD", m("MULTIPLY", _step(b, big.outputs[0], 0.35, 0.75), 0.42), m("MULTIPLY", _step(b, small.outputs[0], 0.3, 0.8), 0.30))
    stone = b.vec("SCALE", stone, scale=m("SUBTRACT", 1.0, dark))
    lie = m("SUBTRACT", m("MULTIPLY", b2, 0.30 * (s0 * s1) ** 0.5), m("MULTIPLY", big.outputs[0], 0.55 * (s0 * s1) ** 0.5))
    lie = m("SUBTRACT", lie, m("MULTIPLY", small.outputs[0], 0.45 * s0))
    # … seen from afar: tongues of coarse, fine and older, darker stone, and grass that has crept in from its sides
    tongue = _noise(b, b.vec("MULTIPLY", at, (1.0, 1.0, 0.35)), 0.075, 9.0, 0.68, 0.4)
    stone = b.vec("SCALE", stone, scale=m("ADD", 0.10, m("MULTIPLY", tongue, 1.75)))
    scree = m("ADD", scree, m("MULTIPLY", m("MULTIPLY", m("SUBTRACT", tongue, 0.54), 8.0), m("MULTIPLY", scree, m("SUBTRACT", 1.25, scree))))
    # ---- soil and turf
    wide = _noise(b, at, 0.05, 4.0, 0.6)
    tuft = _noise(b, at, 2.4, 5.0, 0.72)
    blade = _noise(b, b.vec("MULTIPLY", at, (1.0, 1.0, 0.25)), 26.0, 2.0, 0.6)
    green, dry = k.turf
    grass = b.mix("RGBA", _step(b, m("ADD", m("MULTIPLY", wide, 0.65), m("MULTIPLY", tuft, 0.35)), 0.38, 0.64), _rgb(green), _rgb(dry))
    clump = _noise(b, at, 0.33, 6.0, 0.74)                                         # what one sees of it from far: clumps, low heath, hollows
    away = _step(b, b.new("ShaderNodeCameraData").outputs["View Distance"], 12.0, 70.0)                    # close by the plants themselves are there: softer
    clump = b.mix("FLOAT", away, _noise(b, at, 0.33, 1.5, 0.5), clump)
    grass = b.mix("RGBA", m("MULTIPLY", _step(b, m("ADD", m("MULTIPLY", clump, 0.6), m("MULTIPLY", wide, 0.4)), 0.49, 0.58), 0.55), grass, _rgb(green, 0.45))
    grass = b.vec("SCALE", grass, scale=m("ADD", 0.45, m("ADD", m("MULTIPLY", tuft, 0.62), m("MULTIPLY", blade, 0.50))))
    lift = m("ADD", m("MULTIPLY", m("SUBTRACT", clump, 0.55), 0.40), m("ADD", m("MULTIPLY", tuft, 0.11), m("MULTIPLY", blade, 0.035)))
    if k.treads > 0:                                         # small steps along the slope, each some metres long
        level = b.new("ShaderNodeSeparateXYZ")
        b.links.new(at, level.inputs[0])
        v = m("ADD", m("MULTIPLY", level.outputs[2], 0.75), m("MULTIPLY", _noise(b, at, 0.07, 5.0, 0.6), 6.0))
        v = _step(b, m("ABSOLUTE", m("SUBTRACT", m("FRACT", v), 0.5)), 0.30, 0.47)
        v = m("MULTIPLY", m("MULTIPLY", v, k.treads), m("MULTIPLY", _step(b, up, 0.96, 0.88), _step(b, _noise(b, at, 0.03, 4.0, 0.6), 0.42, 0.56)))
        grass = b.vec("SCALE", grass, scale=m("SUBTRACT", 1.0, m("MULTIPLY", v, 0.60)))
        lift = m("SUBTRACT", lift, m("MULTIPLY", v, 0.16))
    if k.bush > 0:                                           # shrub against shrub: domes, light on top, dark between
        for size, part in ((k.bush, 0.75), (0.42 * k.bush, 0.45)):
            dome = _cells(b, b.vec("ADD", at, b.vec("SCALE", (1.0, 1.0, 1.0), scale=m("MULTIPLY", tuft, 0.35 * size))), 1.0 / size)
            r1, _r2, _r3 = b.split(dome.outputs["Color"])
            d = m("MULTIPLY", dome.outputs[0], dome.outputs[0])
            grass = b.vec("SCALE", grass, scale=m("MULTIPLY", m("ADD", 1.0 - 0.45 * part, m("MULTIPLY", r1, 0.9 * part)), m("SUBTRACT", 1.15, m("MULTIPLY", d, 1.35 * part))))
            lift = m("ADD", lift, m("MULTIPLY", m("SUBTRACT", 0.6, d), m("MULTIPLY", m("ADD", 0.4, r1), 0.42 * size)))
    earth = b.vec("SCALE", b.mix("RGBA", m("MULTIPLY", b1, 0.35), _rgb(k.soil_col), _rgb(k.scree_col)), scale=m("ADD", 0.55, m("ADD", m("MULTIPLY", fine, 0.5), m("MULTIPLY", coarse, 0.4))))

    def over(share, wide_=0.07):
        """0 … 1 with a sharp but frayed border where ``share`` passes a half."""
        return _step(b, m("ADD", share, m("MULTIPLY", edge, 1.1)), 0.5 - wide_, 0.5 + wide_)
    base, height = c, relief
    for share, col, h in ((scree, stone, lie), (soil, earth, m("MULTIPLY", fine, 0.02)), (turf, grass, lift)):
        first = share is turf
        if share is not soil:                                   # nothing green and no loose stone hangs under a block
            share = m("MULTIPLY", share, _step(b, m("ADD", up, m("MULTIPLY", edge, 0.25)), 0.22, 0.44))
        if first and k.ledge > 0:                       # grass on every small step of the rock that looks up
            grow = m("MULTIPLY", b.attribute(TONE).outputs["Alpha"], _step(b, m("ADD", up, m("MULTIPLY", edge, 0.35)), 0.62, 0.82))
            share = m("ADD", share, m("MULTIPLY", m("MULTIPLY", grow, rock), 1.6 * k.ledge))
        whole = m("DIVIDE", share, m("MAXIMUM", m("ADD", share, rock), 0.02))      # against the rock that is left there
        f = over(whole)
        base = b.mix("RGBA", f, base, col)
        height = b.mix("FLOAT", f, height, h)
        rough = b.mix("FLOAT", f, rough, 0.92)
    # ---- wet, ice, snow
    damp = m("MULTIPLY", wet, m("SUBTRACT", 1.0, ice))
    base = b.vec("SCALE", base, scale=m("SUBTRACT", 1.0, m("MULTIPLY", damp, 0.55)))
    rough = b.mix("FLOAT", damp, rough, 0.35)
    old = b.mix("RGBA", _step(b, _noise(b, at, 0.09, 5.0, 0.65), 0.35, 0.65), (0.50, 0.56, 0.60, 1), (0.36, 0.44, 0.50, 1))
    old = b.mix("RGBA", m("MULTIPLY", crack, 0.92), old, (0.045, 0.16, 0.24, 1))
    dust = _step(b, m("ADD", m("MULTIPLY", _noise(b, at, 0.05, 9.0, 0.7), 0.7), m("MULTIPLY", tuft, 0.3)), 0.44, 0.66)
    old = b.mix("RGBA", m("MULTIPLY", dust, 0.55), old, (0.20, 0.205, 0.20, 1))
    muck = m("MULTIPLY", wet, _step(b, m("ADD", m("MULTIPLY", fine, 0.5), m("MULTIPLY", tuft, 0.5)), 0.16, 0.46))
    old = b.mix("RGBA", m("MULTIPLY", muck, 0.92), old, b.vec("SCALE", _rgb(k.scree_col)[:3], scale=0.40))
    old = b.vec("SCALE", old, scale=m("ADD", 0.72, m("MULTIPLY", _noise(b, at, 0.012, 4.0, 0.6), 0.50)))      # old and fresh ice, from afar
    f = over(ice, 0.10)
    base = b.mix("RGBA", f, base, old)
    height = b.mix("FLOAT", f, height, m("ADD", m("MULTIPLY", tuft, 0.05), m("MULTIPLY", fine, 0.015)))
    rough = b.mix("FLOAT", f, rough, 0.45)
    drift = _noise(b, b.vec("MULTIPLY", at, (1.0, 0.35, 1.0)), 1.4, 3.0, 0.5)
    f = m("MULTIPLY", over(m("ADD", snow, m("MULTIPLY", m("SUBTRACT", up, 0.72), m("MULTIPLY", snow, 0.9))), 0.06), _step(b, up, 0.30, 0.55))
    base = b.mix("RGBA", f, base, b.mix("RGBA", drift, (0.78, 0.81, 0.86, 1), (0.88, 0.89, 0.90, 1)))
    height = b.mix("FLOAT", f, height, m("ADD", 0.03, m("MULTIPLY", drift, 0.03)))
    rough = b.mix("FLOAT", f, rough, 0.55)
    return {"color": base, "rough": rough, "relief": height}


def group(kind) -> bpy.types.ShaderNodeTree:
    """The look of the ground of a kind, with the outputs every ground of the app has (``ground_looks.OUTS`` + ``FAR``)."""
    k = MK.kind(kind)
    name = "FR Mountain ground " + k.id
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get(TAG) == VERSION:
        return ng
    ng = ng or bpy.data.node_groups.new(name, "ShaderNodeTree")
    out = new_outputs(ng)
    b = Nodes(ng)
    got = _nodes(b, k)
    bump = _bump(b, got["relief"])
    for o, v in (("Color", got["color"]), ("Roughness", got["rough"]), ("Height", b.math("MULTIPLY_ADD", got["relief"], 2.0, 0.5, clamp=True)), ("Normal", bump)):
        if o in out.inputs:
            b.links.new(v, out.inputs[o])
    if any(f[0] == "Far Color" for f in FAR):
        far_is_near(ng, out)
    ng[TAG] = VERSION
    return ng


def _bump(b, relief):
    n = b.new("ShaderNodeBump")
    n.inputs["Strength"].default_value = 1.0
    n.inputs["Distance"].default_value = 1.0
    b.links.new(relief, n.inputs["Height"])
    return n.outputs[0]


def _plain(b, k, loose: bool):
    """The ground's colour without any detail (the shares per point only)."""
    col = b.mix("RGBA", 0.35, _rgb(k.rock[0]), _rgb(k.rock[1]))
    if loose:
        return col
    _rock, scree, turf = b.split(b.attribute(COVER).outputs["Color"])
    snow, ice, _wet = b.split(b.attribute(WHITE).outputs["Color"])
    for share, c in ((scree, _rgb(k.scree_col)), (turf, _rgb(k.turf[0])), (b.attribute(COVER).outputs["Alpha"], _rgb(k.soil_col)), (ice, (0.40, 0.46, 0.50, 1)), (snow, (0.82, 0.84, 0.87, 1))):
        col = b.mix("RGBA", share, col, c)
    return col


def material(kind, loose: bool = False) -> bpy.types.Material:
    """The rock's (``loose``: a boulder's) material of a kind; one per kind in the file."""
    k = MK.kind(kind)
    name = f"FR Mountain {k.id}" + (" stone" if loose else "")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get(TAG) == VERSION:
        return mat
    mat = mat or bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    b = Nodes(nt)
    got = _nodes(b, k, loose)
    p = b.new("ShaderNodeBsdfPrincipled")
    b.links.new(got["color"], p.inputs["Base Color"])
    b.links.new(got["rough"], p.inputs["Roughness"])
    p.inputs["Specular IOR Level"].default_value = 0.30
    b.links.new(_bump(b, got["relief"]), p.inputs["Normal"])
    # light that has bounced off something else sees plain colours: all the detail there costs time and shows nowhere
    ray = b.new("ShaderNodeLightPath")
    plain, seen = b.new("ShaderNodeBsdfDiffuse"), b.new("ShaderNodeMixShader")
    b.links.new(_plain(b, k, loose), plain.inputs["Color"])
    b.links.new(b.math("MAXIMUM", ray.outputs["Is Camera Ray"], ray.outputs["Is Glossy Ray"]), seen.inputs[0])
    b.links.new(plain.outputs[0], seen.inputs[1])
    b.links.new(p.outputs[0], seen.inputs[2])
    o = b.new("ShaderNodeOutputMaterial")
    b.links.new(seen.outputs[0], o.inputs["Surface"])
    mat.diffuse_color = _rgb(k.rock[0])
    mat[TAG] = VERSION
    return mat


# ----------------------------------------------------------------------------------------------------------- objects

def _object(name: str, me, scene, kind: str, piece: str):
    ob = bpy.data.objects.get(name)
    if ob is None or ob.get(TAG) is None:
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
    else:
        old, ob.data = ob.data, me
        if old.users == 0:
            bpy.data.meshes.remove(old)
    ob[TAG] = kind
    ob["fr_piece"] = piece
    return ob


def mesh(name: str, m: MW.Mesh, kind, scene=None):
    """An object of one ``mountain_walls.Mesh``."""
    k = MK.kind(kind)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(m.v))
    me.vertices.foreach_set("co", m.v.ravel())
    n = len(m.f)
    me.loops.add(3 * n)
    me.loops.foreach_set("vertex_index", m.f.ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32))
    for key, at in ((COVER, "cover"), (WHITE, "white"), (TONE, "tone")):
        a = me.attributes.new(key, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.asarray(m.a[at], np.float32).ravel())
    me.update(calc_edges=True)
    me.materials.append(material(k))
    return _object(name, me, scene or bpy.context.scene, k.id, name)


def _stone_shapes(kind, near: bool):
    """The collection with the boulders' shapes, not in any scene."""
    name = f"FR Mountain boulders {MK.kind(kind).id}" + (" near" if near else "")
    col = bpy.data.collections.get(name)
    if col is not None and col.get(TAG) == VERSION:
        return col
    col = col or bpy.data.collections.new(name)
    mat = material(kind, loose=True)
    for i in range(MW.SHAPES):
        v, f = MW.boulder(i, 4 if near else 2)
        me = bpy.data.meshes.new(f"{name} {i:02}")
        me.from_pydata(v.tolist(), [], f.tolist())
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.update()
        col.objects.link(bpy.data.objects.new(me.name, me))
    col[TAG] = VERSION
    return col


def _stone_group():
    ng = bpy.data.node_groups.get(STONES)
    if ng is not None and ng.get(TAG) == VERSION:
        return ng
    ng = ng or bpy.data.node_groups.new(STONES, "GeometryNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    for n, way, kind in (("Geometry", "INPUT", "NodeSocketGeometry"), ("Shapes", "INPUT", "NodeSocketCollection"), ("Geometry", "OUTPUT", "NodeSocketGeometry")):
        ng.interface.new_socket(n, in_out=way, socket_type=kind)
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    pts, inst, info = N.new("GeometryNodeMeshToPoints"), N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeCollectionInfo")
    info.inputs["Separate Children"].default_value = True
    info.inputs["Reset Children"].default_value = True
    L.new(gi.outputs[0], pts.inputs[0])
    L.new(gi.outputs[1], info.inputs[0])
    L.new(pts.outputs[0], inst.inputs["Points"])
    L.new(info.outputs[0], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True

    def named(key, kind):
        n = N.new("GeometryNodeInputNamedAttribute")
        n.data_type = kind
        n.inputs[0].default_value = key
        return n.outputs[0]
    L.new(named("fr_shape", "INT"), inst.inputs["Instance Index"])
    rot = N.new("FunctionNodeEulerToRotation")
    L.new(named("fr_turn", "FLOAT_VECTOR"), rot.inputs[0])
    L.new(rot.outputs[0], inst.inputs["Rotation"])
    L.new(named("fr_size", "FLOAT"), inst.inputs["Scale"])
    L.new(inst.outputs[0], go.inputs[0])
    ng[TAG] = VERSION
    return ng


def stones(name: str, s: MW.Stones, kind, scene=None, near: bool = False):
    """One object that puts every stone of ``s`` (as copies of ``MW.SHAPES`` shapes: they cost no memory); None: no stones."""
    if not len(s):
        return None
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(s))
    me.vertices.foreach_set("co", s.at.astype(np.float32).ravel())
    for key, kind_, field, v in (("fr_turn", "FLOAT_VECTOR", "vector", s.turn.astype(np.float32)), ("fr_size", "FLOAT", "value", s.size.astype(np.float32)),
                                 ("fr_shape", "INT", "value", s.shape.astype(np.int32)),
                                 (TONE, "FLOAT_COLOR", "color", np.column_stack([s.tone, np.ones(len(s))]).astype(np.float32))):
        me.attributes.new(key, kind_, "POINT").data.foreach_set(field, v.ravel())
    ob = _object(name, me, scene or bpy.context.scene, MK.kind(kind).id, name)
    mod = ob.modifiers.get(STONES) or ob.modifiers.new(STONES, "NODES")
    mod.node_group = _stone_group()
    from .maker_scatter import set_input
    set_input(mod, "Shapes", _stone_shapes(kind, near))
    return ob
