"""The looks of the great bridges (task 1035e): asphalt with its wheel tracks, wrapped cables, sheathed stays, lamps that follow the bridge's opening; what stands in
the water has its green band. Concrete, steel, stone, zinc and timber are the railway works' (``rail_work_looks``), with that band on them.

One material per thing for every bridge. What differs travels with the object: ``rail_work_looks.AGE``, ``RUST``, ``PAINT`` and ``WATER`` (the water's height, m), ``OPEN``
(0 … 1), ``LIT`` (0 … 1: the road's lamps burn). No picture, nothing per frame."""

from __future__ import annotations

import bpy

from ..core.bridge_members import MATS
from . import rail_work_looks as WL
from .rail_looks import _B

VERSION = 6
WIDTH = "fr_br_width"
KEY, WHAT = "fr_bridge_look", "fr_bridge_mat"
SHIFT = 2.0                      # OPEN is kept this much higher: a driver's result near 0 is not reliable (joints.BIAS)
WATER, OPEN, LIT, ON = "fr_br_water", "fr_br_open", "fr_br_lit", "fr_br_on"
PAINTS = {**WL.PAINTS, "light": (0.42, 0.45, 0.47), "white": (0.66, 0.67, 0.66), "orange": (0.36, 0.055, 0.020), "blue": (0.060, 0.150, 0.250), "green": (0.045, 0.115, 0.085),
          "dark": (0.050, 0.060, 0.066), "yellow": (0.62, 0.36, 0.015)}


class _Wet(_B):
    """Everything it finishes gets the band where the water washes: green and dark under it, a pale line of salt and lime over it."""

    def done(self, colour, rough, normal=None, metal=0.0):
        g = self.new("ShaderNodeNewGeometry")
        p = g.outputs["Position"]
        over = self.math("SUBTRACT", self.xyz(p)[2], self.own(WATER))
        n = self.noise(p, 1.1, 5.0, 0.65)
        edge = self.math("MULTIPLY_ADD", n, 0.9, 0.05)                                             # m over the water the band ends
        tide = self.noise(WL._vec(self, *self.xyz(p)[:2], self.math("MULTIPLY", over, 4)), 2., 3.)
        edge = self.math("ADD", edge, self.ramp(tide, .3, .7, -.16, .16))
        weed = self.ramp(self.math("SUBTRACT", over, edge), 0.12, -0.16)
        wet = self.ramp(self.math("SUBTRACT", over, self.math("MULTIPLY", edge, 1.7)), 0.25, -0.2)
        fine = self.noise(p, 26.0, 4.0, 0.7)
        slime = self.col(self.ramp(fine, 0.3, 0.7), (0.016, 0.022, 0.010), (0.050, 0.060, 0.022))
        if not isinstance(colour, bpy.types.NodeSocket):
            colour = self.vec("SCALE", colour, scale=1.0)
        dim = self.vec("SCALE", colour, scale=self.math("SUBTRACT", 1.0, self.math("MULTIPLY", wet, 0.42)))
        colour = self.col(self.math("MULTIPLY", weed, 0.90), dim, slime)
        rough = self.math("MULTIPLY", rough, self.math("SUBTRACT", 1.0, self.math("MULTIPLY", wet, 0.35)))
        super().done(colour, rough, normal, metal)


def _paint(b):
    """The paint of a great bridge, sprayed on in a few even coats: new it has hardly a cloud; with age it bleaches where the sun and the rain reach, dirt runs down it in
    thin lines, and rust breaks through at the edges."""
    x, _y, own, p, low = WL._places(b)
    rusty, age = b.own(WL.RUST), b.own(WL.AGE)
    fine, cloud, spot = b.noise(p, 38.0, 5.0, 0.7), b.noise(p, 0.45, 5.0, 0.55), b.noise(p, 7.0, 5.0, 0.62)
    c = b.vec("SCALE", b.own(WL.PAINT, True), scale=b.math("MULTIPLY_ADD", own, 0.07, 0.965))
    c = b.col(b.times(b.ramp(cloud, 0.32, 0.70), b.math("MULTIPLY_ADD", age, 0.24, 0.02)), c, (0.33, 0.34, 0.33))
    line = b.noise(WL._vec(b, b.math("MULTIPLY", x, 7.0), own, b.math("MULTIPLY", low, 0.35)), 1.0, 4.0, 0.6)
    c = b.col(b.times(b.ramp(line, 0.50, 0.74), b.math("MULTIPLY_ADD", age, 0.30, 0.05)), c, (0.085, 0.076, 0.062))
    c = b.col(b.times(b.up(), b.math("MULTIPLY_ADD", age, 0.45, 0.05)), c, (0.085, 0.076, 0.062))                       # dust on what faces up
    edge = b.math("MULTIPLY", b.math("MINIMUM", b.math("SUBTRACT", b.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.5), 0.07), 1.2)
    broken = b.math("ADD", b.math("ADD", b.math("MULTIPLY", spot, 0.72), b.math("MULTIPLY", fine, 0.38)), b.math("MULTIPLY_ADD", rusty, 0.55, edge))
    k = b.ramp(broken, 0.93, 0.97)
    run = b.times(b.ramp(line, 0.60, 0.72), b.ramp(rusty, 0.0, 0.5), 0.72)
    c = b.col(run, c, (0.110, 0.052, 0.026))
    rust = b.vec("SCALE", b.col(b.ramp(fine, 0.28, 0.72), (0.048, 0.024, 0.015), (0.175, 0.080, 0.036)), scale=b.ramp(cloud, 0.25, 0.75, 0.65, 1.12))
    c = b.col(k, c, rust)
    b.done(c, b.mix("FLOAT", k, b.math("MULTIPLY_ADD", age, 0.28, 0.32), 0.88), b.bump(b.math("MULTIPLY", fine, b.math("MULTIPLY_ADD", k, 0.9, 0.07)), 0.0014, 0.6))


def _stone(b):
    """The wall of a stone bridge: big blocks in level courses, a little darker and quieter than the dressed stones round its arches."""
    WL._masonry(b, 1.05, 0.46, 0.017, (0.165, 0.146, 0.119), (0.262, 0.233, 0.190), (0.130, 0.120, 0.104), 1.7, 0.44)


def _ashlar(b):
    """One big dressed stone a piece: its own shade, a rough face, soot and moss where the wall has them."""
    x, _y, own, p, low = WL._places(b)
    age = b.own(WL.AGE)
    grain, cloud, broad = b.noise(p, 60.0, 5.0, 0.72), b.noise(p, 6.0, 5.0, 0.6), b.noise(p, 0.6, 5.0, 0.6)
    q = b.new("ShaderNodeTexWhiteNoise")
    b.links.new(WL._vec(b, b.math("MULTIPLY", own, 97.0), 0.0, 0.0), q.inputs["Vector"])
    c = b.col(q.outputs["Value"], (0.330, 0.297, 0.245), (0.470, 0.430, 0.362))
    c = b.vec("SCALE", c, scale=b.ramp(cloud, 0.25, 0.75, 0.86, 1.10))
    c = b.vec("SCALE", c, scale=b.ramp(grain, 0.3, 0.7, 0.86, 1.08))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.76, 1.08))
    c = b.col(b.times(b.ramp(broad, 0.42, 0.68), age, 0.35), c, (0.050, 0.046, 0.041))
    c = b.col(b.times(WL._runs(b, x, p, low, 1.2), age, 0.5), c, (0.050, 0.046, 0.040))
    c = b.col(b.times(b.up(), b.ramp(b.noise(p, 1.6, 6.0), 0.42, 0.62), age, 0.7), c, WL.MOSS)
    b.done(c, 0.92, b.bump(b.math("ADD", grain, cloud), 0.010, 0.7))


def _cast(b, new=(0.435, 0.430, 0.412), old=(0.335, 0.325, 0.300)):
    """A tall tower of concrete, poured in lifts of 4 m: a fine level line between two of them, each its own shade, faint streaks from the rain."""
    x, _y, own, p, _low = WL._places(b)
    age = b.own(WL.AGE)
    z = b.xyz(p)[2]
    up = b.math("DIVIDE", z, 4.0)
    lift = b.new("ShaderNodeTexWhiteNoise")
    b.links.new(WL._vec(b, b.math("FLOOR", up), own, 0.0), lift.inputs["Vector"])
    line = b.ramp(b.math("MULTIPLY", b.math("PINGPONG", up, 0.5), 4.0), 0.05, 0.015)
    c = b.col(age, new, old)
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", lift.outputs["Value"], 0.10, 0.94))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(p, 0.16, 5.0, 0.55), 0.3, 0.7, 0.93, 1.05))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(p, 2.4, 4.0, 0.55), 0.3, 0.7, 0.97, 1.02))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", line, 0.22)))
    px, py, pz = b.xyz(p)[:3]
    streak = b.noise(WL._vec(b, b.math("MULTIPLY", px, 0.8), b.math("MULTIPLY", py, 0.8), b.math("MULTIPLY", pz, 0.02)), 1.0, 3.0, 0.5)
    c = b.col(b.times(b.ramp(streak, 0.52, 0.80), b.math("MULTIPLY_ADD", age, 0.30, 0.06)), c, (0.150, 0.143, 0.126))
    # Formwork on the vertical faces. A few old tie holes have been filled.
    u = b.math("PINGPONG", x, 1.2)
    v = b.math("PINGPONG", z, .6)
    seam = b.ramp(b.math("MINIMUM", u, v), .014, .002)
    dist = b.math("ADD", b.math("POWER", b.math("ABSOLUTE", b.math("SUBTRACT", u, .27)), 2),
                  b.math("POWER", b.math("ABSOLUTE", b.math("SUBTRACT", v, .21)), 2))
    plug = b.ramp(dist, .0013, .0007)
    noise = b.noise(p, 19., 4.)
    patch = b.times(age, b.ramp(b.math("ADD", b.noise(p, 1.25, 4.), b.math("MULTIPLY", noise, .19)), .77, .79))
    c = b.col(patch, c, (.27, .256, .224))
    c = b.col(b.math("ADD", b.times(seam, .27), b.times(plug, .63)), c, (.08, .069, .057))
    recess = b.math("ADD", line, b.math("ADD", seam, plug))
    b.done(c, .86, b.bump(b.math("SUBTRACT", b.times(noise, .26), recess), .006, .6))


def _asphalt(b):
    x, y, own, p, _low = WL._places(b)
    grain = b.new("ShaderNodeTexVoronoi")
    b.links.new(p, grain.inputs["Vector"])
    grain.inputs["Scale"].default_value = 95.0
    stone = b.xyz(grain.outputs["Color"])[0]
    broad, cloud = b.noise(p, 0.35, 5.0, 0.6), b.noise(p, 2.6, 5.0, 0.65)
    c = b.col(b.ramp(stone, 0.2, 1.0), (0.030, 0.030, 0.031), (0.105, 0.103, 0.098))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.80, 1.20))
    c = b.vec("SCALE", c, scale=b.ramp(cloud, 0.3, 0.7, 0.92, 1.06))
    track = b.math("PINGPONG", b.math("ADD", y, 0.0), 0.875)                                       # wheels polish two tracks a lane
    c = b.vec("SCALE", c, scale=b.ramp(track, 0.25, 0.70, 0.90, 1.10))
    lay = b.new("ShaderNodeTexWhiteNoise")                                                        # laid in lengths, each its own shade
    b.links.new(WL._vec(b, b.math("FLOOR", b.math("DIVIDE", x, 74.0)), 1.0, own), lay.inputs["Vector"])
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", lay.outputs["Value"], 0.18, 0.91))
    h = b.math("MULTIPLY", grain.outputs["Distance"], -1.0)
    # The sweep starts at the right kerb. Dirt collects in a varying strip
    # on either side. Narrow tar seals in the wheel paths grow with age.
    age = b.own(WL.AGE)
    edge = b.math("MINIMUM", y, b.math("SUBTRACT", b.own(WIDTH), y))
    grit = b.ramp(b.math("ADD", edge, b.times(cloud, .34)), .63, .18)
    c = b.col(b.times(grit, age, stone), c, (.14, .105, .062))
    scar = b.new("ShaderNodeTexVoronoi")
    scar.feature = "DISTANCE_TO_EDGE"
    scar.inputs["Scale"].default_value = .58
    b.links.new(WL._vec(b, b.math("ADD", x, b.times(cloud, .12)), y), scar.inputs["Vector"])
    tar = b.times(b.ramp(scar.outputs["Distance"], .008, .002), b.ramp(broad, .48, .62), age)
    patch = b.times(age, b.ramp(b.math("ADD", broad, b.times(cloud, .13)), .67, .69))
    c = b.col(b.times(patch, .75), c, (.032, .030, .028))
    c = b.col(tar, c, (.012, .011, .010))
    rough = b.math("SUBTRACT", .86, b.times(age, b.ramp(track, .19, .65), .26))
    b.done(c, rough, b.bump(b.math("SUBTRACT", h, tar), .004, .6))


def _mark(b, colour):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    worn = b.ramp(b.math("ADD", b.math("MULTIPLY", b.noise(p, 34.0, 5.0, 0.75), 0.6), b.math("MULTIPLY", b.noise(p, 1.6, 4.0), 0.4)), 0.60, 0.67)
    c = b.col(b.times(worn, b.math("MULTIPLY_ADD", b.own(WL.AGE), .82, .15)), colour, (0.075, 0.074, 0.072))
    b.done(b.vec("SCALE", c, scale=b.ramp(b.noise(p, 5.0, 4.0), 0.3, 0.7, 0.84, 1.03)), 0.62)


def _turned(b, step, deep, strength):
    """The fine thread of a wrapped or twisted rope: rings that climb round it."""
    x, y, _own = b.xyz(b.attribute(WL.AT).outputs["Vector"])[:3]
    return b.bump(b.math("SINE", b.math("MULTIPLY", b.math("ADD", x, b.math("MULTIPLY", y, 0.35)), 6.2832 / step)), deep, strength)


def _cable(b):
    """A main cable: thin wire wound round it and thick paint over that."""
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    n = b.noise(p, 1.3, 5.0)
    c = b.vec("SCALE", (0.46, 0.475, 0.48), scale=b.ramp(n, 0.25, 0.75, 0.78, 1.08))
    c = b.col(b.math("MULTIPLY", b.up(), 0.35), c, (0.20, 0.195, 0.185))
    b.done(c, 0.55, _turned(b, 0.025, 0.002, 0.5))


def _sheath(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    c = b.vec("SCALE", (0.80, 0.81, 0.80), scale=b.ramp(b.noise(p, 0.9, 4.0), 0.3, 0.7, 0.92, 1.03))
    b.done(c, 0.42, _turned(b, 0.42, 0.002, 0.10))


def _strand(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    c = b.vec("SCALE", (0.115, 0.118, 0.120), scale=b.ramp(b.noise(p, 3.0, 4.0), 0.3, 0.7, 0.8, 1.15))
    b.done(c, 0.55, _turned(b, 0.09, 0.002, 0.25))


def _glass(b):
    s = b.new("ShaderNodeBsdfPrincipled")
    s.inputs["Base Color"].default_value = (0.72, 0.80, 0.82, 1)
    s.inputs["Roughness"].default_value = 0.04
    s.inputs["Alpha"].default_value = 0.28
    s.inputs["IOR"].default_value = 1.5
    b.links.new(s.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _plain(colour, rough=0.45, dirt=0.25):
    def make(b):
        p = b.new("ShaderNodeNewGeometry").outputs["Position"]
        n = b.noise(p, 2.4, 6.0, 0.65)
        c = b.vec("SCALE", colour, scale=b.ramp(n, 0.25, 0.75, 1.0 - dirt, 1.04))
        c = b.col(b.times(b.ramp(b.noise(p, 11.0, 5.0, 0.7), 0.55, 0.75), dirt), c, (0.10, 0.085, 0.07))
        b.done(c, rough)
    return make


def _walk(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    n, f = b.noise(p, 1.2, 6.0, 0.6), b.noise(p, 120.0, 3.0, 0.7)
    c = b.vec("SCALE", (0.185, 0.180, 0.172), scale=b.ramp(n, 0.25, 0.75, 0.78, 1.15))
    x, _, _, _, _ = WL._places(b)
    gap = b.ramp(b.math("PINGPONG", b.math("ADD", x, b.times(f, .009)), 1.25), .012, .004)
    dirty = b.times(b.own(WL.AGE), b.ramp(n, .44, .68))
    c = b.col(b.math("MAXIMUM", gap, b.times(dirty, .55)), c, (.054, .047, .033))
    b.done(b.vec("SCALE", c, scale=b.ramp(f, .3, .7, .8, 1.15)), .88, b.bump(b.math("SUBTRACT", f, gap), .005, .55))


def _canal(b):
    p = b.new("ShaderNodeNewGeometry").outputs["Position"]
    s = b.new("ShaderNodeBsdfPrincipled")
    s.inputs["Base Color"].default_value = (0.020, 0.026, 0.017, 1)
    s.inputs["Roughness"].default_value = 0.05
    b.links.new(b.bump(b.noise(p, 2.2, 4.0), 0.02, 0.5), s.inputs["Normal"])
    b.links.new(s.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _light(b, colour, dark, strength, follows):
    """A lens that burns: always as ``LIT`` says, or between the two parts of the way its points carry."""
    s = b.new("ShaderNodeBsdfPrincipled")
    s.inputs["Base Color"].default_value = (*dark, 1)
    s.inputs["Roughness"].default_value = 0.2
    s.inputs["Emission Color"].default_value = (*colour, 1)
    if follows:
        lo, hi = b.xyz(b.attribute(ON).outputs["Vector"])[:2]
        q = b.math("SUBTRACT", b.own(OPEN), SHIFT)
        k = b.times(b.math("GREATER_THAN", q, b.math("SUBTRACT", lo, 0.001)), b.math("LESS_THAN", q, b.math("ADD", hi, 0.001)))
    else:
        k = b.own(LIT)
    b.links.new(b.math("MULTIPLY", k, strength), s.inputs["Emission Strength"])
    b.links.new(s.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


_MAKE = {"concrete": WL._concrete, "steel": WL._steel, "paint": _paint, "timber": WL._timber, "stone": _stone, "brick": WL._brick, "zinc": WL._zinc, "rubber": WL._rubber, "rail": WL._rail, "dark": WL._dark,
         "asphalt": _asphalt, "mark": lambda b: _mark(b, (0.72, 0.72, 0.70)), "mark2": lambda b: _mark(b, (0.62, 0.36, 0.03)), "cable": _cable, "sheath": _sheath, "strand": _strand,
         "glass": _glass, "sign": _plain((0.70, 0.42, 0.01), 0.35, 0.12), "red": _plain((0.42, 0.018, 0.014), 0.42), "green": _plain((0.02, 0.20, 0.07), 0.42), "white": _plain((0.62, 0.62, 0.60), 0.45),
         "walk": _walk, "ashlar": _ashlar, "cast": _cast, "bright": lambda b: _cast(b, (0.62, 0.62, 0.60), (0.50, 0.49, 0.46)), "water": _canal, "lamp": lambda b: _light(b, (1.0, 0.90, 0.74), (0.60, 0.60, 0.58), 16.0, False),
         "redlamp": lambda b: _light(b, (1.0, 0.02, 0.01), (0.10, 0.006, 0.004), 9.0, True), "greenlamp": lambda b: _light(b, (0.02, 1.0, 0.25), (0.004, 0.07, 0.02), 7.0, True)}
_VIEW = {"concrete": (0.42, 0.41, 0.39, 1), "steel": (0.40, 0.42, 0.44, 1), "paint": (0.30, 0.36, 0.38, 1), "timber": (0.12, 0.10, 0.08, 1), "stone": (0.38, 0.35, 0.30, 1), "brick": (0.36, 0.20, 0.15, 1),
         "zinc": (0.50, 0.51, 0.52, 1), "asphalt": (0.07, 0.07, 0.07, 1), "mark": (0.8, 0.8, 0.8, 1), "mark2": (0.8, 0.5, 0.05, 1), "cable": (0.5, 0.5, 0.5, 1), "sheath": (0.75, 0.75, 0.75, 1),
         "strand": (0.35, 0.35, 0.37, 1), "glass": (0.7, 0.8, 0.8, 0.4), "sign": (0.8, 0.5, 0.02, 1), "red": (0.5, 0.03, 0.02, 1), "green": (0.03, 0.3, 0.1, 1), "white": (0.75, 0.75, 0.73, 1),
         "walk": (0.2, 0.2, 0.19, 1), "ashlar": (0.45, 0.42, 0.36, 1), "cast": (0.45, 0.44, 0.42, 1), "bright": (0.7, 0.7, 0.68, 1), "water": (0.03, 0.05, 0.04, 1), "redlamp": (0.8, 0.02, 0.01, 1), "greenlamp": (0.02, 0.7, 0.2, 1), "lamp": (1, 0.95, 0.85, 1)}


def material(what: str):
    """The material of a thing, made (again) when the project has none or an older one."""
    m = next((x for x in bpy.data.materials if x.get(WHAT) == what and x.library is None), None)
    if m is not None and m.get(KEY) == VERSION:
        return m
    m = m or bpy.data.materials.new(f"FR bridge {what}")
    m[WHAT] = what
    m.use_nodes = True
    m.node_tree.nodes.clear()
    _MAKE[what](_Wet(m.node_tree, False))
    m.diffuse_color = _VIEW.get(what, (0.08, 0.08, 0.08, 1))
    m[KEY] = VERSION
    return m


def materials(wall: str = "stone") -> list:
    """A mesh's materials in the order of ``bridge_members.MATS``; ``wall``: "stone" or "brick"."""
    return [material(wall if m == "wall" else m) for m in MATS]
