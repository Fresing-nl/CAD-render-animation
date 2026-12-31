"""The looks of what stands beside and hangs above a railway track (task 0904f): zinc and paint, concrete, porcelain, copper, wire.

One material per stuff for everything there is (``core/rail_beside_shapes.MATS``). "finish" – all steel that is zinc or painted –
takes its colour from the place it stands at (``COLOUR``: red, green, blue, and in the fourth 1 = bare metal); how old it is comes
from the object (``rail_looks.AGE``), a number of its own from ``rail_looks.TONE``. No picture, nothing per frame."""

from __future__ import annotations

import bpy

from ..core import rail_beside_shapes as BS
from .rail_looks import _B, AGE, TONE

VERSION = 3
KEY = "fr_rail_beside_look"
COLOUR = "fr_rb_colour"
RUN = "fr_rb_run"               # on the instancer: z of the ground, z from where on down rust runs (far below = none)
NAMES = {m: "FR line " + m for m in BS.MATS}
RUST = (0.105, 0.052, 0.030)


def _own(b):
    """(the part's own place moved on by its number, world place, age, its number)."""
    tone = b.own(TONE)
    n = b.new("ShaderNodeCombineXYZ")
    b.put(n.inputs[0], b.math("MULTIPLY", tone, 37.0))
    b.put(n.inputs[1], b.math("MULTIPLY", tone, 91.0))
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    return b.vec("ADD", world, n.outputs[0]), world, b.own(AGE), tone


def _streaks(b, at):
    """What rain draws down a post: long thin stripes."""
    return b.ramp(b.noise(at, 1.0, 4.0, 0.6, (26.0, 26.0, 0.9)), 0.45, 0.72)


def _water(b, at, world, age):
    """What rain does to a post, 0 – 1 each: (mud splashed up from the ground, brown stripes below what is bolted on)."""
    n = b.attribute(RUN, "INSTANCER")
    q = b.xyz(n.outputs["Vector"])
    z = b.xyz(world)[2]
    up = b.math("SUBTRACT", z, q[0])
    rag = b.noise(at, 7.0, 5.0, 0.65)
    mud = b.times(b.ramp(b.math("ADD", up, b.math("MULTIPLY", rag, -0.45)), -0.15, 0.55, 1.0, 0.0), b.ramp(up, -200.0, -100.0), b.ramp(age, 0.0, 0.8, 0.12, 0.80))
    thin = b.ramp(b.noise(at, 1.0, 3.0, 0.55, (48.0, 48.0, 1.1)), 0.50, 0.70)
    below = b.math("SUBTRACT", q[1], z)

    def run(d, long):
        """From 0 on down, fading out over ``long``."""
        return b.times(b.ramp(d, 0.0, 0.02), b.ramp(d, 0.05 * long, long, 1.0, 0.0))
    high = b.times(run(below, 2.2), b.ramp(up, -200.0, -100.0))
    signs = b.math("ADD", run(b.math("SUBTRACT", 1.69, up), 0.75), b.times(run(b.math("SUBTRACT", 2.27, up), 0.35), 0.7))
    return mud, b.times(b.math("MINIMUM", b.math("ADD", high, signs), 1.0), thin, b.ramp(age, 0.15, 1.0))


def _finish(b):
    at, world, age, tone = _own(b)
    n = b.attribute(COLOUR, "INSTANCER")
    colour, bare = n.outputs["Color"], n.outputs["Alpha"]
    cell = b.new("ShaderNodeTexVoronoi")                               # zinc: a flower pattern, dull with the years
    b.links.new(at, cell.inputs["Vector"])
    cell.inputs["Scale"].default_value = 55.0
    flower = b.xyz(cell.outputs["Color"])[0]
    broad = b.noise(at, 2.3, 5.0, 0.6)
    zinc = b.vec("SCALE", colour, scale=b.math("MULTIPLY_ADD", flower, b.ramp(age, 0.0, 0.7, 0.34, 0.12), 0.84))
    zinc = b.vec("SCALE", zinc, scale=b.ramp(age, 0.0, 1.0, 1.10, 0.68))
    paint = b.col(b.math("MULTIPLY", age, 0.30), colour, (0.24, 0.25, 0.235))                       # chalks in the sun
    c = b.col(bare, paint, zinc)
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.84, 1.12))
    dirt = b.times(_streaks(b, at), b.math("MULTIPLY_ADD", age, 0.55, 0.08))
    c = b.col(dirt, c, (0.075, 0.066, 0.056))
    fine = b.noise(at, 38.0, 5.0, 0.7)
    spot = b.ramp(b.math("ADD", b.math("MULTIPLY", fine, 0.6), b.math("MULTIPLY", broad, 0.4)), 0.60, 0.68)
    rust = b.times(spot, b.ramp(age, 0.35, 1.0, 0.0, 0.85), b.math("MULTIPLY_ADD", bare, -0.45, 1.0))
    c = b.col(rust, c, RUST)
    mud, run = _water(b, at, world, age)
    c = b.col(b.math("MULTIPLY", run, 0.62), c, (0.155, 0.070, 0.032))
    c = b.col(mud, c, (0.088, 0.070, 0.052))
    rust = b.math("MAXIMUM", rust, b.math("MAXIMUM", b.math("MULTIPLY", run, 0.6), mud))
    rough = b.mix("FLOAT", rust, b.ramp(age, 0.0, 0.8, 0.40, 0.66), 0.88)
    metal = b.times(bare, b.ramp(age, 0.0, 1.0, 0.75, 0.30), b.math("SUBTRACT", 1.0, rust))
    b.done(c, rough, b.bump(fine, 0.0006, 0.5), metal)


def _concrete(b):
    at, world, age, tone = _own(b)
    fine, broad = b.noise(at, 190.0, 3.0, 0.7), b.noise(at, 3.1, 5.0, 0.6)
    c = b.col(age, (0.440, 0.430, 0.405), (0.250, 0.238, 0.215))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", tone, 0.22, 0.89))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.80, 1.14))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.88, 1.08))
    c = b.col(b.times(_streaks(b, at), b.math("MULTIPLY_ADD", age, 0.5, 0.1)), c, (0.105, 0.097, 0.085))
    mud, run = _water(b, at, world, age)
    c = b.col(b.math("MULTIPLY", run, 0.45), c, (0.150, 0.082, 0.045))
    c = b.col(b.math("MULTIPLY", mud, 0.8), c, (0.092, 0.078, 0.058))
    moss = b.times(b.ramp(age, 0.5, 1.0), b.ramp(b.noise(at, 6.0, 5.0), 0.52, 0.68), b.up())
    c = b.col(b.math("MULTIPLY", moss, 0.7), c, (0.050, 0.062, 0.022))
    b.done(c, 0.88, b.bump(fine, 0.0012, 0.7))


def _plain(colour, rough, metal=0.0, dirty=0.5, old=None):
    """One colour that gets dirty (and turns into ``old``) with age."""
    def make(b):
        at, world, age, tone = _own(b)
        broad = b.noise(at, 9.0, 4.0, 0.6)
        c = b.col(b.ramp(age, 0.05, 0.7), colour, old) if old is not None else colour
        c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.82, 1.12))
        c = b.col(b.times(b.ramp(broad, 0.40, 0.75), age, dirty), c, (0.070, 0.058, 0.046))
        b.done(c, b.ramp(age, 0.0, 1.0, rough, min(rough + 0.25, 0.95)), None, b.ramp(age, 0.0, 0.8, metal, 0.6 * metal) if metal else 0.0)
    return make


def _print(b):
    """Flat paint in the colour of its place: digits, signs."""
    at, world, age, tone = _own(b)
    c = b.attribute(COLOUR, "INSTANCER").outputs["Color"]
    broad = b.noise(at, 9.0, 4.0, 0.6)
    c = b.col(b.times(b.ramp(broad, 0.45, 0.75), age, 0.35), c, (0.100, 0.090, 0.078))
    b.done(c, b.ramp(age, 0.0, 1.0, 0.40, 0.65))


def _timber(b):
    at, world, age, tone = _own(b)
    grain = b.noise(at, 1.0, 5.0, 0.65, (6.0, 60.0, 60.0))
    c = b.col(age, (0.33, 0.22, 0.13), (0.20, 0.185, 0.165))
    c = b.vec("SCALE", c, scale=b.ramp(grain, 0.28, 0.72, 0.6, 1.3))
    b.done(c, 0.82, b.bump(grain, 0.002, 0.7))


def _glass(b):
    """Clear glass with rain's dust on it: light goes straight through (no bent rays, no dark shadow)."""
    at, world, age, tone = _own(b)
    dust = b.math("MULTIPLY_ADD", b.times(b.ramp(b.noise(at, 5.0, 5.0, 0.6), 0.35, 0.75), age), 0.22, 0.035)
    clear, shiny, dull, a, c = (b.new(n) for n in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    clear.inputs["Color"].default_value = (0.90, 0.94, 0.925, 1)
    shiny.inputs["Roughness"].default_value = 0.03
    dull.inputs["Color"].default_value = (0.42, 0.40, 0.36, 1)
    f = b.new("ShaderNodeFresnel")
    f.inputs["IOR"].default_value = 1.5
    b.links.new(f.outputs[0], a.inputs[0])
    b.links.new(clear.outputs[0], a.inputs[1])
    b.links.new(shiny.outputs[0], a.inputs[2])
    b.links.new(dust, c.inputs[0])
    b.links.new(a.outputs[0], c.inputs[1])
    b.links.new(dull.outputs[0], c.inputs[2])
    b.links.new(c.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _mesh(b):
    """A fence's wires from further away: a veil in the fence's colour."""
    c = b.attribute(COLOUR, "INSTANCER").outputs["Color"]
    mix, clear, dull = b.new("ShaderNodeMixShader"), b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeBsdfDiffuse")
    b.links.new(c, dull.inputs["Color"])
    mix.inputs[0].default_value = 0.20
    b.links.new(clear.outputs[0], mix.inputs[1])
    b.links.new(dull.outputs[0], mix.inputs[2])
    b.links.new(mix.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _lamp(b):
    """A signal's light: in the colour of its place, brightest in the middle of the glass."""
    c = b.attribute(COLOUR, "INSTANCER").outputs["Color"]
    e = b.new("ShaderNodeEmission")
    b.links.new(c, e.inputs["Color"])
    e.inputs["Strength"].default_value = LIT
    b.links.new(e.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _stone(b):
    at, world, age, tone = _own(b)
    rand = b.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    c = b.col(rand, (0.205, 0.190, 0.170), (0.365, 0.345, 0.315))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(at, 28.0, 5.0, 0.7), 0.25, 0.75, 0.70, 1.20))
    c = b.col(b.times(b.up(), age, b.ramp(b.noise(at, 5.0, 5.0), 0.45, 0.65), 0.6), c, (0.060, 0.070, 0.030))
    b.done(c, 0.9, b.bump(b.noise(at, 60.0, 4.0, 0.7), 0.004, 0.7))


LIT = 2.6                       # how bright a signal's lamp is beside a sunny day
_MAKE = {"finish": _finish, "concrete": _concrete,
         "porcelain": _plain((0.085, 0.036, 0.022), 0.16, 0.0, 0.35),
         "composite": _plain((0.150, 0.152, 0.155), 0.45, 0.0, 0.45, (0.115, 0.100, 0.090)),
         "copper": _plain((0.62, 0.30, 0.18), 0.35, 1.0, 0.5, (0.090, 0.052, 0.036)),
         "wire": _plain((0.30, 0.20, 0.14), 0.5, 0.6, 0.4, (0.042, 0.040, 0.034)),
         "iron": _plain((0.150, 0.085, 0.055), 0.85, 0.0, 0.5, (0.095, 0.054, 0.036)),
         "alu": _plain((0.62, 0.63, 0.63), 0.36, 0.9, 0.5, (0.36, 0.36, 0.35)),
         "steel": _plain((0.34, 0.345, 0.35), 0.45, 0.7, 0.6, (0.150, 0.135, 0.120)),
         "yellow": _plain((0.720, 0.430, 0.030), 0.42, 0.0, 0.40, (0.580, 0.370, 0.070)),
         "white": _plain((0.700, 0.700, 0.680), 0.38, 0.0, 0.45),
         "black": _plain((0.020, 0.020, 0.021), 0.45),
         "red": _plain((0.480, 0.022, 0.018), 0.40, 0.0, 0.40, (0.340, 0.040, 0.030)),
         "timber": _timber, "print": _print, "glass": _glass, "mesh": _mesh, "lamp": _lamp, "stone": _stone}
VIEW = {"finish": (0.52, 0.54, 0.54, 1), "concrete": (0.55, 0.54, 0.51, 1), "porcelain": (0.20, 0.09, 0.06, 1), "copper": (0.20, 0.12, 0.08, 1),
        "alu": (0.65, 0.66, 0.66, 1), "steel": (0.35, 0.35, 0.35, 1), "yellow": (0.75, 0.50, 0.08, 1), "white": (0.75, 0.75, 0.73, 1),
        "red": (0.50, 0.05, 0.04, 1), "timber": (0.30, 0.22, 0.15, 1), "glass": (0.60, 0.68, 0.70, 0.35), "mesh": (0.35, 0.38, 0.35, 0.25), "lamp": (0.9, 0.7, 0.4, 1), "stone": (0.35, 0.33, 0.30, 1)}


def material(what: str):
    """The material of a stuff, made (again) when the project has none or an older one."""
    m = next((x for x in bpy.data.materials if x.get(KEY) is not None and x.get("fr_rail_mat") == what and x.library is None), None)
    if m is not None and m[KEY] == VERSION:
        return m
    m = m or bpy.data.materials.new(NAMES[what])
    m["fr_rail_mat"] = what
    m.use_nodes = True
    m.node_tree.nodes.clear()
    _MAKE[what](_B(m.node_tree, True))
    m.diffuse_color = VIEW.get(what, (0.10, 0.09, 0.08, 1))
    m[KEY] = VERSION
    return m


def wire_material(what: str):
    """The same stuff on a wire: a mesh of its own, its age on the object."""
    name = "wire of " + what
    m = next((x for x in bpy.data.materials if x.get(KEY) is not None and x.get("fr_rail_mat") == name and x.library is None), None)
    if m is not None and m[KEY] == VERSION:
        return m
    m = m or bpy.data.materials.new("FR line " + name)
    m["fr_rail_mat"] = name
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = _B(m.node_tree, False)
    new, old, metal = {"copper": ((0.62, 0.30, 0.18), (0.075, 0.045, 0.032), 1.0), "wire": ((0.26, 0.17, 0.12), (0.036, 0.036, 0.030), 0.6),
                       "steel": ((0.34, 0.345, 0.35), (0.120, 0.108, 0.098), 0.7)}[what]
    age = b.own(AGE)
    b.done(b.col(b.ramp(age, 0.02, 0.45), new, old), b.ramp(age, 0.0, 0.6, 0.32, 0.62), None, b.ramp(age, 0.0, 0.6, metal, 0.35 * metal))
    m.diffuse_color = {"copper": (0.16, 0.10, 0.07, 1)}.get(what, (0.08, 0.08, 0.08, 1))
    m[KEY] = VERSION
    return m
