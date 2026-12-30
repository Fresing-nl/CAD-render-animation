"""The looks of a railway's bridges, tunnels and walls (task 0904g): concrete with the marks of its boards and the rain, painted and rusty steel, brick and
natural stone, tarred timber, zinc.

One material per thing for every work; what differs travels with the object: ``AGE`` 0 … 1, ``RUST`` 0 … 1, ``PAINT`` the steel's colour. A point's
``AT`` = (metres along, metres up, own number: 0 … 1, or 2 … 3 = take the place in the world by the way the face looks), ``LOW`` = metres under the piece's upper
edge. No picture, nothing per frame."""

from __future__ import annotations

import bpy

from ..core.rail_work_mesh import MATS
from .rail_looks import MOSS, _B

VERSION = 1
KEY = "fr_rail_work_look"
AGE, RUST, PAINT = "fr_rw_age", "fr_rw_rust", "fr_rw_paint"
AT, LOW = "fr_rw_at", "fr_rw_low"
PAINTS = {"green": (0.030, 0.085, 0.060), "grey": (0.190, 0.205, 0.215), "blue": (0.055, 0.105, 0.160), "red": (0.130, 0.024, 0.017), "rust": (0.085, 0.040, 0.024),
          "yellow": (0.62, 0.36, 0.015)}
WALLS = ("concrete", "stone", "brick")


def _places(b):
    """(metres along, metres up, own number, world place, metres under the edge)."""
    x, y, own = b.xyz(b.attribute(AT).outputs["Vector"])[:3]
    g = b.new("ShaderNodeNewGeometry")
    p, n = g.outputs["Position"], g.outputs["True Normal"]
    px, py, pz = b.xyz(p)[:3]
    nx, ny, nz = b.xyz(n)[:3]
    flat = b.math("GREATER_THAN", b.math("ABSOLUTE", nz), 0.8)
    s = b.math("SUBTRACT", b.math("MULTIPLY", px, ny), b.math("MULTIPLY", py, nx))
    s, t = b.mix("FLOAT", flat, s, px), b.mix("FLOAT", flat, pz, py)
    world = b.math("GREATER_THAN", own, 1.5)
    return b.mix("FLOAT", world, x, s), b.mix("FLOAT", world, y, t), b.math("FRACT", own), p, b.attribute(LOW).outputs["Fac"]


def _vec(b, x, y, z=0.0):
    n = b.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        b.put(n.inputs[i], v)
    return n.outputs[0]


def _runs(b, x, p, low, long=1.6):
    """Where rain has run down from the edge above: narrow streaks that fade downwards."""
    streak = b.noise(_vec(b, b.math("MULTIPLY", x, 4.6), b.math("MULTIPLY", b.xyz(p)[2], 0.22)), 1.0, 5.0, 0.65)
    broad = b.noise(p, 0.45, 3.0)
    k = b.ramp(streak, 0.46, 0.68)
    fade = b.math("EXPONENT", b.math("DIVIDE", low, b.math("MULTIPLY_ADD", broad, -2.4 * long, -0.25 * long)))
    return b.times(k, fade, b.ramp(broad, 0.25, 0.60, 0.25, 1.0))


def _concrete(b):
    x, y, own, p, low = _places(b)
    age = b.own(AGE)
    fine, broad = b.noise(p, 150.0, 3.0, 0.7), b.noise(p, 0.55, 6.0, 0.62)
    cloud = b.noise(p, 3.2, 5.0, 0.6)
    c = b.col(age, (0.440, 0.432, 0.408), (0.300, 0.288, 0.262))
    # poured against boards: sheets of 2.5 x 1.25 m, each its own shade, a fine edge between, the holes of the ties
    u, v = b.math("DIVIDE", x, 2.5), b.math("DIVIDE", y, 1.25)
    sheet = b.new("ShaderNodeTexWhiteNoise")
    b.links.new(_vec(b, b.math("FLOOR", u), b.math("FLOOR", v), own), sheet.inputs["Vector"])
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", sheet.outputs["Value"], 0.15, 0.92))
    fu, fv = b.math("FRACT", u), b.math("FRACT", v)
    eu, ev = b.math("MULTIPLY", b.math("PINGPONG", u, 0.5), 2.5), b.math("MULTIPLY", b.math("PINGPONG", v, 0.5), 1.25)
    seam = b.ramp(b.math("MINIMUM", eu, ev), 0.011, 0.002)
    hu, hv = b.math("SUBTRACT", b.math("PINGPONG", b.math("SUBTRACT", fu, 0.0), 0.5), 0.25), b.math("SUBTRACT", b.math("PINGPONG", fv, 0.5), 0.27)
    d = b.math("SQRT", b.math("ADD", b.math("POWER", b.math("MULTIPLY", hu, 2.5), 2.0), b.math("POWER", b.math("MULTIPLY", hv, 1.25), 2.0)))
    hole = b.ramp(d, 0.017, 0.012)
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.74, 1.12))
    c = b.vec("SCALE", c, scale=b.ramp(cloud, 0.25, 0.75, 0.90, 1.07))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.93, 1.05))
    pits = b.ramp(b.noise(p, 60.0, 1.0), 0.27, 0.31)
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", pits, 0.35, 0.65))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", seam, 0.30)))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", hole, 0.75)))
    runs = b.times(_runs(b, x, p, low), age)
    c = b.col(b.math("MULTIPLY", runs, 0.80), c, (0.060, 0.056, 0.048))
    lime = b.times(b.ramp(b.noise(_vec(b, b.math("MULTIPLY", x, 1.3), 0.0, b.math("MULTIPLY", y, 0.15)), 1.0, 3.0), 0.66, 0.74), b.ramp(low, 0.0, 0.8), age)
    c = b.col(b.math("MULTIPLY", lime, 0.35), c, (0.56, 0.55, 0.52))
    up = b.times(b.up(), age)
    c = b.col(b.times(up, b.ramp(cloud, 0.35, 0.65, 0.35, 0.8)), c, (0.110, 0.104, 0.088))
    moss = b.times(up, b.ramp(b.noise(p, 1.4, 6.0), 0.55, 0.70))
    c = b.col(b.math("MULTIPLY", moss, 0.7), c, MOSS)
    h = b.math("SUBTRACT", b.math("MULTIPLY_ADD", pits, 0.5, b.math("MULTIPLY", fine, 0.25)), b.math("MULTIPLY", b.math("ADD", b.math("MULTIPLY", hole, 6.0), seam), 1.0))
    b.done(c, b.ramp(broad, 0.3, 0.7, 0.80, 0.93), b.bump(h, 0.0025, 0.8))


def _steel(b):
    """Paint, chalky with age; rust where it broke at edges and under the bolts, running down from there."""
    x, _y, own, p, low = _places(b)
    rusty, age = b.own(RUST), b.own(AGE)
    n1, n2, n3 = b.noise(p, 42.0, 5.0, 0.7), b.noise(p, 1.7, 6.0, 0.62), b.noise(p, 9.0, 4.0, 0.6)
    paint = b.vec("SCALE", b.own(PAINT, True), scale=b.ramp(n2, 0.25, 0.75, 0.82, 1.14))
    paint = b.vec("SCALE", paint, scale=b.math("MULTIPLY_ADD", own, 0.12, 0.94))
    paint = b.col(b.times(b.ramp(n3, 0.35, 0.75), age, 0.22), paint, (0.30, 0.31, 0.30))
    paint = b.col(b.times(b.up(), age, 0.55), paint, (0.075, 0.066, 0.054))                        # dust on what faces up
    edge = b.new("ShaderNodeNewGeometry").outputs["Pointiness"]
    worn = b.math("ADD", b.math("MULTIPLY", n3, 0.55), b.math("MULTIPLY", n2, 0.55))
    k = b.ramp(b.math("ADD", worn, b.math("MULTIPLY_ADD", rusty, 0.60, b.math("MULTIPLY", b.math("MINIMUM", b.math("SUBTRACT", edge, 0.5), 0.07), 1.2))), 0.88, 0.93)
    streak = b.noise(_vec(b, b.math("MULTIPLY", x, 6.0), b.math("MULTIPLY", b.xyz(p)[2], 0.5)), 1.0, 4.0)
    run = b.times(b.ramp(streak, 0.56, 0.72), b.ramp(rusty, 0.0, 0.5), b.math("EXPONENT", b.math("MULTIPLY", low, -1.3)), 0.6)
    rust = b.col(b.ramp(n1, 0.28, 0.72), (0.048, 0.024, 0.015), (0.175, 0.080, 0.036))
    rust = b.vec("SCALE", rust, scale=b.ramp(n2, 0.25, 0.75, 0.62, 1.15))
    c = b.col(run, paint, (0.110, 0.052, 0.026))
    c = b.col(k, c, rust)
    b.done(c, b.mix("FLOAT", k, b.math("MULTIPLY_ADD", age, 0.25, 0.36), 0.88), b.bump(b.math("MULTIPLY", n1, b.math("MULTIPLY_ADD", k, 0.85, 0.15)), 0.0014, 0.7))


def _masonry(b, wide, high, joint, a, c_, mortar, rough_deep, spread):
    x, y, own, p, low = _places(b)
    age = b.own(AGE)
    br = b.new("ShaderNodeTexBrick")
    br.offset, br.offset_frequency, br.squash = 0.5, 2, 1.0
    wave = b.noise(p, 2.6, 3.0)
    at = _vec(b, x, b.math("MULTIPLY_ADD", b.math("SUBTRACT", wave, 0.5), 0.35 * joint, y))
    b.links.new(at, br.inputs["Vector"])
    for k, v in (("Scale", 1.0), ("Mortar Size", joint), ("Mortar Smooth", 0.25), ("Bias", 0.0), ("Brick Width", wide), ("Row Height", high)):
        br.inputs[k].default_value = v
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    tone, gap = b.xyz(br.outputs["Color"])[0], br.outputs["Fac"]
    second = b.new("ShaderNodeTexWhiteNoise")                                                         # a second number per stone: its hue
    row = b.math("FLOOR", b.math("DIVIDE", y, high))
    shift = b.math("MULTIPLY", b.math("FRACT", b.math("MULTIPLY", row, 0.5)), 2.0)
    b.links.new(_vec(b, b.math("FLOOR", b.math("ADD", b.math("DIVIDE", x, wide), b.math("MULTIPLY", shift, 0.5))), row, 3.0), second.inputs["Vector"])
    q = second.outputs["Value"]
    grain, cloud, broad = b.noise(p, 70.0, 5.0, 0.72), b.noise(p, 9.0, 4.0, 0.6), b.noise(p, 0.6, 5.0, 0.6)
    c = b.col(tone, a, c_)
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", q, spread, 1.0 - 0.5 * spread))
    c = b.vec("SCALE", c, scale=b.ramp(cloud, 0.25, 0.75, 0.80, 1.15))
    c = b.vec("SCALE", c, scale=b.ramp(grain, 0.3, 0.7, 0.84, 1.10))
    m = b.vec("SCALE", mortar, scale=b.ramp(cloud, 0.3, 0.7, 0.70, 1.05))
    c = b.col(gap, c, m)
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.70, 1.10))
    soot = b.times(b.ramp(broad, 0.42, 0.68), age, 0.45)
    c = b.col(soot, c, (0.050, 0.046, 0.041))
    c = b.col(b.times(_runs(b, x, p, low, 1.2), age, 0.72), c, (0.050, 0.046, 0.040))
    lime = b.times(b.ramp(b.noise(_vec(b, b.math("MULTIPLY", x, 1.1), 0.0, b.math("MULTIPLY", y, 0.2)), 1.0, 5.0), 0.62, 0.74), age, 0.30)
    c = b.col(lime, c, (0.50, 0.48, 0.44))
    c = b.col(b.times(b.up(), b.ramp(b.noise(p, 1.6, 6.0), 0.42, 0.62), age, 0.8), c, MOSS)
    h = b.math("SUBTRACT", b.math("MULTIPLY_ADD", q, 0.25, b.math("MULTIPLY_ADD", cloud, 0.7 * rough_deep, b.math("MULTIPLY", grain, 0.25 * rough_deep))), b.math("MULTIPLY", gap, 1.0))
    b.done(c, 0.90, b.bump(h, 0.012, 0.9))


def _brick(b):
    _masonry(b, 0.22, 0.065, 0.008, (0.175, 0.066, 0.042), (0.285, 0.135, 0.085), (0.300, 0.280, 0.245), 0.5, 0.55)


def _stone(b):
    _masonry(b, 0.78, 0.36, 0.013, (0.195, 0.172, 0.140), (0.350, 0.312, 0.255), (0.205, 0.190, 0.165), 1.7, 0.45)


def _timber(b):
    """Bridge timbers: soaked in tar, grey where feet and weather are."""
    x, _y, own, p, low = _places(b)
    at = b.vec("ADD", b.new("ShaderNodeTexCoord").outputs["Object"], _vec(b, b.math("MULTIPLY", own, 7.0), 0.0, b.math("MULTIPLY", own, 3.0)))
    n = b.new("ShaderNodeTexNoise")
    b.links.new(_vec(b, b.math("MULTIPLY", x, 0.0), b.math("MULTIPLY", b.xyz(at)[2], 60.0), b.math("MULTIPLY", own, 50.0)), n.inputs["Vector"])
    grain = b.noise(at, 38.0, 5.0, 0.7)
    c = b.col(b.ramp(grain, 0.3, 0.7), (0.026, 0.020, 0.016), (0.092, 0.074, 0.058))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", own, 0.7, 0.65))
    c = b.col(b.times(b.up(), b.math("MULTIPLY_ADD", b.own(AGE), 0.5, 0.1)), c, (0.165, 0.148, 0.128))
    b.done(c, 0.82, b.bump(grain, 0.004, 0.8))


def _zinc(b):
    _x, _y, own, p, _low = _places(b)
    n = b.new("ShaderNodeTexVoronoi")
    b.links.new(p, n.inputs["Vector"])
    n.inputs["Scale"].default_value = 55.0
    c = b.vec("SCALE", (0.40, 0.415, 0.42), scale=b.math("MULTIPLY_ADD", b.xyz(n.outputs["Color"])[0], 0.16, 0.84))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", own, 0.14, 0.90))
    dull = b.ramp(b.noise(p, 2.5, 5.0), 0.3, 0.7)
    c = b.col(b.times(dull, b.own(AGE), 0.5), c, (0.21, 0.205, 0.19))
    b.done(c, b.math("MULTIPLY_ADD", dull, 0.18, 0.46), None, 0.55)


def _rubber(b):
    b.done((0.018, 0.018, 0.019), 0.7)


def _rail(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    n = b.noise(p, 50.0, 5.0, 0.65)
    c = b.col(b.ramp(n, 0.3, 0.7), (0.050, 0.031, 0.024), (0.135, 0.078, 0.050))
    b.done(c, 0.84, b.bump(n, 0.001, 0.6))


def _lamp(b):
    e = b.new("ShaderNodeEmission")
    e.inputs[0].default_value, e.inputs[1].default_value = (1.0, 0.93, 0.82, 1), 14.0
    b.links.new(e.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _paint(b):
    x, _y, own, p, _low = _places(b)
    n = b.noise(p, 24.0, 5.0, 0.7)
    chip = b.times(b.ramp(b.math("ADD", n, b.math("MULTIPLY", b.math("SUBTRACT", b.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.5), 2.0)), 0.63, 0.67), b.own(AGE))
    c = b.vec("SCALE", b.own(PAINT, True), scale=b.ramp(b.noise(p, 2.0, 4.0), 0.3, 0.7, 0.85, 1.08))
    b.done(b.col(chip, c, (0.075, 0.050, 0.038)), b.math("MULTIPLY_ADD", chip, 0.4, 0.42))


def _dark(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    b.done(b.vec("SCALE", (0.030, 0.027, 0.023), scale=b.ramp(b.noise(p, 3.0, 5.0), 0.3, 0.7, 0.6, 1.5)), 0.75)


_MAKE = {"concrete": _concrete, "steel": _steel, "timber": _timber, "stone": _stone, "brick": _brick, "zinc": _zinc, "rubber": _rubber, "rail": _rail,
         "lamp": _lamp, "paint": _paint, "dark": _dark}
_VIEW = {"concrete": (0.42, 0.41, 0.39, 1), "steel": (0.20, 0.24, 0.24, 1), "timber": (0.12, 0.10, 0.08, 1), "stone": (0.38, 0.35, 0.30, 1), "brick": (0.36, 0.20, 0.15, 1),
         "zinc": (0.50, 0.51, 0.52, 1), "rail": (0.22, 0.14, 0.10, 1), "lamp": (1, 0.95, 0.85, 1), "paint": (0.80, 0.60, 0.10, 1)}


def material(what: str):
    """The material of a thing, made (again) when the project has none or an older one."""
    m = next((x for x in bpy.data.materials if x.get(KEY) is not None and x.get("fr_rail_work_mat") == what and x.library is None), None)
    if m is not None and m[KEY] == VERSION:
        return m
    m = m or bpy.data.materials.new(f"FR rail bridge {what}")
    m["fr_rail_work_mat"] = what
    m.use_nodes = True
    m.node_tree.nodes.clear()
    _MAKE[what](_B(m.node_tree, False))
    m.diffuse_color = _VIEW.get(what, (0.08, 0.08, 0.08, 1))
    m[KEY] = VERSION
    return m


def slots(wall: str) -> list:
    """The materials of a work's mesh; ``wall``: what its walls are made of."""
    return [material(wall if m == "wall" else m) for m in MATS]
