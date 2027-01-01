"""The close-up form of a plant in Blender (task 0818c): ``mesh(plant id, variant, ground)`` = the shape of
``core/plant_close.py`` as one mesh with its materials ("FR plant close <name>"). Nothing here is saved work: a mesh or a
material is made again from its name. **Who shows it, and when, is task 0918's switch** – this file only draws.

The look reads what the shape carries: ``fr_leaf`` (a face's own number), ``fr_uv`` (where a corner lies: metres on bark, across /
along on a leaf), ``fr_deep`` (0 on a ridge … 1 in a crack) and ``fr_tone``. No picture, no driver.
"""
from __future__ import annotations

import bpy
import numpy as np

from ..core import plant_close as C
from ..core import plant_sets
from . import maker_scatter as MS

VERSION = 1                        # raise when the nodes change
SOIL = (0.150, 0.115, 0.080)
MOSS = (0.050, 0.075, 0.018)
LICHEN = (0.42, 0.44, 0.36)


def _attr(T, name: str, out: str = "Fac"):
    return T.n("ShaderNodeAttribute", attribute_name=name, attribute_type="GEOMETRY").outputs[out]


def _noise(T, at, scale: float, stretch=(1.0, 1.0, 1.0), detail: float = 3.0, rough: float = 0.6):
    v = T.n("ShaderNodeVectorMath", {0: at, 1: stretch}, operation="MULTIPLY").outputs[0]
    return T.n("ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]


def _ramp(T, x, lo: float, hi: float, a: float = 0.0, b: float = 1.0):
    return T.n("ShaderNodeMapRange", {"Value": x, "From Min": lo, "From Max": hi, "To Min": a, "To Max": b}).outputs[0]


def _bump(T, bsdf, height, far: float, strength: float = 0.7):
    n = T.n("ShaderNodeBump", {"Height": height, "Distance": far, "Strength": strength})
    T.L.new(n.outputs[0], bsdf.inputs["Normal"])


def _bark(T, bsdf, c: C.Close, dark, pale) -> None:
    """Pale ridges, dark cracks, each plate its own shade; fine fibres; lichen on the ridges, moss and soil at the foot."""
    uv, at = _attr(T, "fr_uv", "Vector"), T.n("ShaderNodeTexCoord").outputs["Object"]
    deep, tone = _attr(T, "fr_deep"), _attr(T, "fr_tone")
    fibre = _noise(T, uv, 170.0, (1.0, 0.085, 1.0), 5.0, 0.75)
    mid = _noise(T, uv, 45.0, (1.0, 0.22, 1.0), 5.0, 0.7)
    grain = _noise(T, at, 420.0, detail=2.0)
    cloud = _noise(T, at, 5.0, detail=4.0)
    own = T.math("MINIMUM", tone, 1.0)
    if c.bark == "peel" and c.tints:                            # layers, each its own colour – and the rough bark at the foot
        t = c.tints
        col = MS._mix_colour(T, _ramp(T, own, 0.0, 0.33), tuple(0.80 * x for x in pale), t[0])
        col = MS._mix_colour(T, _ramp(T, own, 0.34, 0.62), col, t[1])
        col = MS._mix_colour(T, _ramp(T, own, 0.68, 0.95), col, t[2])
        col = MS._mix_colour(T, _ramp(T, cloud, 0.42, 0.66, 0.0, 0.45), col, t[1])
        old = MS._mix_colour(T, _ramp(T, T.math("SUBTRACT", tone, 2.0), 0.0, 1.0), t[3], tuple(1.9 * x for x in t[3]))
        col = MS._mix_colour(T, T.math("GREATER_THAN", tone, 1.4), col, old)
    else:
        shade = T.math("ADD", T.math("MULTIPLY", own, 0.75), T.math("MULTIPLY", cloud, 0.45))
        col = MS._mix_colour(T, _ramp(T, shade, 0.15, 1.0), tuple(0.55 * (a + b) for a, b in zip(dark, pale)) if c.bark != "furrow" else
                             tuple(0.75 * a + 0.35 * b for a, b in zip(dark, pale)), tuple(1.18 * x for x in pale))
        if c.bark == "boots":                                   # the sawn face: pale, fibrous
            col = MS._mix_colour(T, T.math("GREATER_THAN", tone, 1.4), col, (0.36, 0.27, 0.175))
    if c.bark in ("furrow", "smooth", "scar"):
        spots = _noise(T, at, 15.0, detail=5.0, rough=0.7)
        dry = _ramp(T, spots, 0.60, 0.70, 0.0, 0.40 if c.bark != "scar" else 0.40)
        col = MS._mix_colour(T, T.math("MULTIPLY", dry, _ramp(T, deep, 0.25, 0.6, 1.0, 0.0)), col, LICHEN)
    if c.bark == "smooth":                                      # a green breath on it
        col = MS._mix_colour(T, _ramp(T, _noise(T, at, 2.2, detail=5.0), 0.48, 0.72, 0.0, 0.42), col, (0.135, 0.150, 0.085))
    col = MS._mix_colour(T, _ramp(T, deep, 0.12, 0.95, 0.0, 0.88), col, tuple(0.45 * x for x in dark))
    col = MS._mix_colour(T, _ramp(T, T.math("MULTIPLY", T.math("ADD", fibre, mid), 0.5), 0.38, 0.66, 0.62 if c.bark != "peel" else 0.22, 0.0), col, tuple(0.6 * x for x in dark))
    if c.bark == "peel":                                        # rain streaks
        streak = _noise(T, uv, 14.0, (1.0, 0.05, 1.0), 4.0, 0.65)
        col = MS._mix_colour(T, _ramp(T, streak, 0.50, 0.72, 0.0, 0.50), col, (0.20, 0.165, 0.125))
    z = T.n("ShaderNodeSeparateXYZ", {0: at}).outputs[2]
    low = T.math("ADD", z, T.math("MULTIPLY", T.math("SUBTRACT", cloud, 0.5), 0.55))
    if c.bark in ("smooth",):
        col = MS._mix_colour(T, T.math("MULTIPLY", _ramp(T, low, 0.1, 1.1, 0.75, 0.0), _ramp(T, _noise(T, at, 9.0, detail=5.0), 0.42, 0.58)), col, MOSS)
    col = MS._mix_colour(T, T.math("MULTIPLY", _ramp(T, low, -0.12, 0.22, 0.75, 0.0), _ramp(T, mid, 0.35, 0.60, 0.35, 1.0)), col, SOIL)
    T.L.new(col, bsdf.inputs["Base Color"])
    T.L.new(_ramp(T, deep, 0.0, 1.0, 0.78 if c.bark != "peel" else 0.55, 0.95), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.30
    _bump(T, bsdf, T.math("ADD", T.math("ADD", fibre, mid), T.math("MULTIPLY", grain, 0.30)), 0.0060 if c.bark not in ("peel", "smooth") else 0.0014, 1.0)


def _leaf(T, bsdf, out, what: str, c: C.Close, palm: bool, dark, pale) -> None:
    """A leaf: its own green, a pale midrib, side veins, a worn brown edge, spots; dry ones brown; light shines through all but
    the veins; a waxy upper side, a dull paler one below."""
    u, uv = _attr(T, MS.LEAF_ATTR), _attr(T, "fr_uv", "Vector")
    sep = T.n("ShaderNodeSeparateXYZ", {0: uv})
    x, t = T.math("ABSOLUTE", sep.outputs[0]), sep.outputs[1]
    at = T.n("ShaderNodeTexCoord").outputs["Object"]
    p1, p2 = MS._own_numbers(T)
    mix = MS._mix_colour
    green = mix(T, u, dark, pale)
    young = mix(T, _ramp(T, u, 0.80, 1.0, 0.0, 0.55), green, tuple(a * b for a, b in zip(pale, (1.55, 1.25, 1.0))))
    mott = _noise(T, at, 95.0, detail=3.0)
    col = mix(T, _ramp(T, mott, 0.35, 0.75, 0.0, 0.35), young, dark)
    n_vein = 0.0
    if palm:                                                    # fine lines all along
        lines = T.math("SINE", T.math("MULTIPLY", x, 34.0))
        n_vein = _ramp(T, lines, 0.2, 1.0, 0.0, 0.30)
    elif c.leaf == "feather":                                   # its leaflets in two rows: dark gaps between them
        lines = T.math("SINE", T.math("MULTIPLY", T.math("SUBTRACT", t, T.math("MULTIPLY", x, 0.10)), 70.0))
        col = mix(T, _ramp(T, lines, -1.0, -0.35, 0.75, 0.0), col, tuple(0.30 * a for a in dark))
    else:
        lines = T.math("SINE", T.math("MULTIPLY", T.math("SUBTRACT", t, T.math("MULTIPLY", x, 0.17)), 80.0))
        n_vein = _ramp(T, lines, 0.72, 1.0, 0.0, 0.40)
    rib = _ramp(T, x, 0.03 if not palm else 0.05, 0.11, 1.0, 0.0)
    vein = T.math("MAXIMUM", rib, n_vein) if not isinstance(n_vein, float) else rib
    col = mix(T, T.math("MULTIPLY", vein, 0.75), col, tuple(min(1.9 * v + 0.03, 1.0) for v in pale))
    hsv = T.n("ShaderNodeHueSaturation", {"Hue": MS._between(T, p1, 0.492, 0.516), "Saturation": MS._between(T, p2, 0.92, 1.08),
                                          "Value": MS._between(T, p2, 0.82, 1.18), "Color": col}).outputs[0]
    # worn: the edge and the tip go yellow, then brown – some leaves more than others
    wear = T.math("ADD", T.math("MULTIPLY", T.math("ADD", T.math("POWER", x, 6.0), T.math("POWER", t, 9.0)), 0.55),
                  T.math("ADD", T.math("MULTIPLY", mott, 0.55), T.math("MULTIPLY", T.math("FRACT", T.math("MULTIPLY", u, 61.7)), 0.42)))
    worn = mix(T, _ramp(T, wear, 0.86, 1.02, 0.0, 0.85), hsv, (0.30, 0.225, 0.045))
    worn = mix(T, _ramp(T, wear, 1.02, 1.12, 0.0, 0.95), worn, (0.145, 0.078, 0.032))
    spot = _noise(T, at, 330.0, detail=1.0)
    worn = mix(T, _ramp(T, spot, 0.70, 0.74, 0.0, 0.7), worn, (0.105, 0.060, 0.026))
    v = T.math("MULTIPLY", u, 1.0 / C.DRY)
    brown = mix(T, v, (0.115, 0.066, 0.034), (0.330, 0.225, 0.120))
    brown = mix(T, _ramp(T, mott, 0.35, 0.70, 0.0, 0.55), brown, (0.080, 0.050, 0.030))
    brown = mix(T, T.math("MULTIPLY", vein, 0.45), brown, (0.36, 0.27, 0.17))
    is_dry = T.math("LESS_THAN", u, C.DRY)
    col = mix(T, is_dry, worn, brown)
    back = T.n("ShaderNodeNewGeometry").outputs["Backfacing"]
    sat, val = (0.78, 1.32) if what == "leaf" else (0.40, 2.2)
    under = T.n("ShaderNodeHueSaturation", {"Hue": 0.5, "Saturation": sat, "Value": val, "Color": col}).outputs[0]
    T.L.new(mix(T, back, col, under), bsdf.inputs["Base Color"])
    rough = T.math("MAXIMUM", MS._between(T, back, 0.36, 0.68), T.math("MULTIPLY", is_dry, 0.80))
    T.L.new(T.math("ADD", rough, _ramp(T, mott, 0.3, 0.8, -0.05, 0.14)), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    relief = T.math("SUBTRACT", T.math("MULTIPLY", mott, 0.35), vein)
    _bump(T, bsdf, relief, 0.0006, 0.55)
    thr = T.n("ShaderNodeHueSaturation", {"Hue": 0.488, "Saturation": 1.25, "Value": 2.5, "Color": col}).outputs[0]
    thr = mix(T, T.math("MULTIPLY", vein, 0.55), thr, tuple(0.8 * a for a in dark))
    lit = T.n("ShaderNodeBsdfTranslucent", {"Color": thr})
    m = T.n("ShaderNodeMixShader", {0: _ramp(T, is_dry, 0.0, 1.0, 0.50, 0.24)})
    T.L.new(bsdf.outputs[0], m.inputs[1])
    T.L.new(lit.outputs[0], m.inputs[2])
    T.L.new(m.outputs[0], out.inputs["Surface"])


def _plain(T, bsdf, out, what: str, dark, pale, name: str) -> None:
    """Leaf stalks, nuts, pods, dates, the cloth of fibres."""
    u, uv, at = _attr(T, MS.LEAF_ATTR), _attr(T, "fr_uv", "Vector"), T.n("ShaderNodeTexCoord").outputs["Object"]
    mix = MS._mix_colour
    n = _noise(T, at, 26.0, detail=4.0)
    fine = _noise(T, at, 210.0, detail=3.0)
    col = mix(T, T.math("MULTIPLY", T.math("ADD", u, n), 0.6), dark, pale)
    rough = 0.55
    if what == "stalk":                                         # lines along it, a brown bruise here and there
        lines = _noise(T, uv, 30.0, (1.0, 0.04, 1.0), 3.0)
        col = mix(T, _ramp(T, lines, 0.35, 0.75, 0.0, 0.5), col, dark)
        col = mix(T, _ramp(T, n, 0.62, 0.74, 0.0, 0.6), col, (0.16, 0.095, 0.045))
        rough = 0.45
    elif name == "nut":                                         # green to yellow; the fallen ones brown and stringy
        col = mix(T, _ramp(T, n, 0.55, 0.72, 0.0, 0.55), col, (0.21, 0.135, 0.055))
        col = mix(T, T.math("LESS_THAN", u, C.DRY), col, (0.165, 0.110, 0.065))
        husk = _noise(T, uv, 60.0, (1.0, 0.03, 1.0), 4.0, 0.7)
        col = mix(T, _ramp(T, husk, 0.40, 0.70, 0.0, 0.55), col, (0.085, 0.055, 0.032))
        fine = husk
        rough = 0.60
    elif what == "gauze":
        warp = T.math("SINE", T.math("MULTIPLY", T.n("ShaderNodeSeparateXYZ", {0: uv}).outputs[0], 1500.0))
        weft = T.math("SINE", T.math("MULTIPLY", T.n("ShaderNodeSeparateXYZ", {0: uv}).outputs[1], 1300.0))
        col = mix(T, _ramp(T, T.math("MAXIMUM", warp, weft), -0.2, 0.9), tuple(0.35 * a for a in dark), col)
        rough = 0.9
    else:
        rough = 0.40
    T.L.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    _bump(T, bsdf, T.math("ADD", fine, n), 0.0009 if name != "nut" else 0.004, 0.5)


def _close_of(name: str) -> tuple:
    """(the close-up numbers of the plant a material belongs to, whether that is a palm)."""
    for p in plant_sets.plants().values():
        if name in (p.grow.get("bark"), p.grow.get("bark_top"), p.grow.get("mat"), p.grow.get("mat_b"), p.grow.get("fruit_mat")):
            try:
                c = C.numbers(p.id)
            except C.CloseError:
                continue
            if p.close or p.way != "palm":
                return c, p.way == "palm"
    palm = name in ("bark_palm", "leaf_palm")                    # a way's own colours
    return (C.numbers("coconut_palm") if palm else C.Close()), palm


def material(name: str):
    """The close-up look of a plant's material ``name``."""
    full = "FR plant close " + name
    m = bpy.data.materials.get(full)
    if m is not None and m.get("fr_version") == VERSION:
        return m
    m = m or bpy.data.materials.new(full)
    what, dark, pale = C.MATS.get(name) or MS._colours(name)
    m["fr_version"] = VERSION
    m.diffuse_color = (*(1.35 * (a + b) / 2 for a, b in zip(dark, pale)), 1.0)
    nt = m.node_tree
    nt.nodes.clear()
    T = MS._Tree(nt)
    bsdf, out = T.n("ShaderNodeBsdfPrincipled"), T.n("ShaderNodeOutputMaterial")
    T.L.new(bsdf.outputs[0], out.inputs["Surface"])
    c, palm = _close_of(name)
    if what in ("bark", "birch", "ring"):
        _bark(T, bsdf, c if name != "bark_dead" else C.Close(), dark, pale)
    elif what in ("leaf", "silver", "needle") and name not in C.MATS:
        _leaf(T, bsdf, out, what, c, palm, dark, pale)
    else:
        _plain(T, bsdf, out, what, dark, pale, name)
    return m


def fill(me, b: C.CloseBuf) -> None:
    """Write a close-up shape into a mesh, in place."""
    V, loops, sizes, names, idx, u = b.arrays()
    me.clear_geometry()
    me.vertices.add(len(V))
    me.attributes["position"].data.foreach_set("vector", V.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.attributes[".corner_vert"].data.foreach_set("value", loops.astype(np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    me.materials.clear()
    for n in names:
        me.materials.append(material(n))
    deep, tone = b.points()
    for name, kind, where, key, data in (("material_index", "INT", "FACE", "value", idx.astype(np.int32)),
                                         (MS.LEAF_ATTR, "FLOAT", "FACE", "value", u.astype(np.float32)),
                                         ("fr_uv", "FLOAT2", "CORNER", "vector", b.corners().ravel()),
                                         ("fr_deep", "FLOAT", "POINT", "value", deep), ("fr_tone", "FLOAT", "POINT", "value", tone)):
        a = me.attributes.get(name) or me.attributes.new(name, kind, where)
        a.data.foreach_set(key, data)
    sharp = me.attributes.get("sharp_face")
    if sharp is not None:
        me.attributes.remove(sharp)
    me.update(calc_edges=True)


def mesh(name: str, variant: int = 0, ground=None):
    """A new mesh with the close-up form of a plant."""
    me = bpy.data.meshes.new(f"FR plant close {name} {variant}")
    fill(me, C.shape(name, variant, ground))
    return me
