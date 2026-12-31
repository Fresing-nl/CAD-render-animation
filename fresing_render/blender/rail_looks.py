"""The looks of railway track (task 0904b): rails worn bright on top and rusty beside, concrete, timber, steel, stones, weeds.

One material per thing for every track there is; how a track looks travels with the track:

- on the sleepers and stones (Geometry Nodes instances) as instance attributes: ``AGE`` 0 new … 1 worn out, ``USE`` 0 no train
  for years … 1 many a day, ``DIRT`` 0 … 1 (oil and sand, yards), ``STONE_A`` / ``STONE_B`` the two colours its stones go between,
  ``TONE`` 0 … 1 a number of the sleeper's own, ``ACROSS`` > 0 metres from the track's middle where the thing's own do not say it (in turnouts);
- on the rails and the bed (meshes) as properties of the object with the same names; a point's place is in ``PLACE`` (on a
  rail: where across the running surface, metres along; on the bed: metres to the left, metres along).

A thing's own coordinates are the track's: x along, y to the left, z up from the rails' tops – brake dust lies along the
rails, oil between them. No picture, nothing per frame. Colours are linear."""

from __future__ import annotations

import bpy

from ..core import rail_shapes as S
from ..core.rail_profiles import LIP
from .ground_looks import Nodes

VERSION = 2
KEY = "fr_rail_look"
AGE, USE, DIRT, TONE, ACROSS = "fr_ra_age", "fr_ra_use", "fr_ra_dirt", "fr_ra_tone", "fr_ra_across"
STONE_A, STONE_B = "fr_ra_a", "fr_ra_b"
PLACE = "fr_ra_place"            # points of a rail or a bed
OWN = "fr_ra_u"                  # points: a stone's own number 0 … 1
NAMES = {m: "FR rail " + m.replace("_", " ") for m in S.MATS}
DUST = (0.088, 0.054, 0.036)     # brake dust and rust, washed into everything beside the rails
MOSS = (0.050, 0.062, 0.022)
# what a stone's colour goes between, per kind of rock (REF-track.md 1.7)
STONES = {"grey": ((0.105, 0.102, 0.098), (0.330, 0.315, 0.295)), "basalt": ((0.050, 0.051, 0.054), (0.145, 0.145, 0.148)),
          "red": ((0.098, 0.068, 0.060), (0.275, 0.222, 0.200)), "pale": ((0.170, 0.162, 0.148), (0.430, 0.410, 0.375)),
          "ochre": ((0.120, 0.062, 0.036), (0.330, 0.190, 0.118))}


class _B(Nodes):
    """Nodes with this file's few words."""

    def __init__(self, tree, made: bool):
        super().__init__(tree)
        self.where = "INSTANCER" if made else "OBJECT"

    def own(self, name: str, colour: bool = False):
        return self.attribute(name, self.where).outputs["Color" if colour else "Fac"]

    def noise(self, at, scale, detail=2.0, rough=0.55, stretch=None):
        n = self.new("ShaderNodeTexNoise")
        if stretch is not None:
            at = self.vec("MULTIPLY", at, stretch)
        self.links.new(at, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        return n.outputs[0]

    def ramp(self, x, lo, hi, a=0.0, b=1.0):
        n = self.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        for k, v in (("Value", x), ("From Min", lo), ("From Max", hi), ("To Min", a), ("To Max", b)):
            self.put(n.inputs[k], v)
        return n.outputs[0]

    def times(self, *v):
        out = v[0]
        for x in v[1:]:
            out = self.math("MULTIPLY", out, x)
        return out

    def col(self, fac, a, b):
        return self.mix("VECTOR", fac, a, b)

    def xyz(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.links.new(v, n.inputs[0])
        return n.outputs

    def bump(self, height, distance, strength=1.0, normal=None):
        n = self.new("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
        self.links.new(height, n.inputs["Height"])
        if normal is not None:
            self.links.new(normal, n.inputs["Normal"])
        return n.outputs[0]

    def hump(self, x, at, wide):
        """1 at ``at``, falling to nothing about ``wide`` further."""
        q = self.math("DIVIDE", self.math("SUBTRACT", x, at), wide)
        return self.math("EXPONENT", self.math("MULTIPLY", self.math("MULTIPLY", q, q), -1.0))

    def up(self):
        """1 on what faces up."""
        return self.ramp(self.xyz(self.new("ShaderNodeNewGeometry").outputs["Normal"])[2], 0.0, 0.8)

    def done(self, colour, rough, normal=None, metal=0.0):
        b = self.new("ShaderNodeBsdfPrincipled")
        self.put(b.inputs["Base Color"], colour if isinstance(colour, bpy.types.NodeSocket) else (*colour, 1.0))
        self.put(b.inputs["Roughness"], rough)
        self.put(b.inputs["Metallic"], metal)
        if normal is not None:
            self.links.new(normal, b.inputs["Normal"])
        self.links.new(b.outputs[0], self.new("ShaderNodeOutputMaterial").inputs[0])
        return b


def _place(b):
    """(the thing's own coordinates moved on by its own number – no two alike –, x, y, z of the track, |y|, world place)."""
    at = b.new("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = b.xyz(at)[:3]
    n = b.new("ShaderNodeCombineXYZ")
    b.put(n.inputs[0], b.math("MULTIPLY", b.own(TONE), 37.0))
    b.put(n.inputs[1], b.math("MULTIPLY", b.own(TONE), 91.0))
    told = b.own(ACROSS)
    ay = b.mix("FLOAT", b.math("GREATER_THAN", told, 0.0), b.math("ABSOLUTE", y), told)
    return b.vec("ADD", at, n.outputs[0]), x, y, z, ay, b.new("ShaderNodeNewGeometry").outputs["Position"]


def _dusty(b, colour, ay, world, much=1.0):
    """Brake dust: a band along each rail that fades outwards, thicker the more trains run and the older it is."""
    band = b.math("ADD", b.hump(ay, 0.75, 0.42), b.math("MULTIPLY", b.math("LESS_THAN", ay, 0.75), 0.30), clamp=True)
    k = b.times(b.ramp(b.own(AGE), -0.05, 0.75), b.math("MULTIPLY_ADD", b.own(USE), 0.70, 0.38), band)
    k = b.times(k, b.ramp(b.noise(world, 1.1, 3.0), 0.25, 0.72, 0.60, 1.30), much)
    return b.col(b.math("MINIMUM", k, 0.93), colour, DUST)


def _oily(b, colour, ay, world):
    """(colour, how oily): dark patches between the rails where engines stand."""
    k = b.times(b.ramp(b.own(DIRT), 0.0, 0.62), b.ramp(b.noise(world, 0.75, 4.0), 0.45, 0.58), b.ramp(ay, 0.95, 0.40))
    return b.col(b.math("MULTIPLY", k, 0.88), colour, (0.012, 0.011, 0.010)), k


def _concrete(b):
    at, _x, _y, z, ay, world = _place(b)
    age, tone = b.own(AGE), b.own(TONE)
    fine, broad = b.noise(at, 260.0, 3.0, 0.7), b.noise(at, 7.0, 5.0, 0.6)
    c = b.col(age, (0.430, 0.420, 0.395), (0.215, 0.200, 0.180))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", tone, 0.30, 0.85))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.80, 1.14))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.88, 1.08))
    pits = b.ramp(b.noise(at, 95.0, 1.0), 0.30, 0.36)                   # small holes the air left
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", pits, 0.35, 0.65))
    rust = b.times(b.hump(ay, 0.75, 0.17), age, b.ramp(b.noise(at, 14.0, 4.0), 0.3, 0.7, 0.35, 1.0))
    c = b.col(b.math("MULTIPLY", rust, 0.70), c, (0.130, 0.068, 0.036))
    moss = b.times(b.ramp(age, 0.6, 1.0), b.ramp(b.noise(at, 5.0, 5.0), 0.50, 0.68), b.ramp(ay, 0.85, 1.2), b.math("SUBTRACT", 1.0, b.own(USE)))
    c = b.col(b.math("MULTIPLY", moss, 0.75), c, MOSS)
    c = _dusty(b, c, ay, world, 0.62)
    c, oil = _oily(b, c, ay, world)
    n = b.bump(b.math("MULTIPLY_ADD", pits, 0.7, b.math("MULTIPLY", fine, 0.6)), 0.0012, 0.8)
    b.done(c, b.math("MULTIPLY_ADD", oil, -0.45, 0.88), n)


def _tarred(b):
    """Wood soaked in tar oil: brown black and a little shiny, dry and dark grey with the years."""
    _timber(b, ((0.020, 0.014, 0.010), (0.062, 0.042, 0.028)), ((0.040, 0.032, 0.026), (0.125, 0.102, 0.082)), ((0.034, 0.029, 0.025), (0.118, 0.103, 0.088)), 0.70)


def _synthetic(b):
    """Foam and glass threads cast to a beam: straw yellow with fine straight threads, greyer and dustier with the years; no cracks."""
    at, _x, _y, _z, ay, world = _place(b)
    age, tone = b.own(AGE), b.own(TONE)
    thread = b.noise(at, 1.0, 3.0, 0.6, (260.0, 2.0, 220.0))
    c = b.col(age, (0.420, 0.330, 0.170), (0.270, 0.232, 0.165))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", tone, 0.18, 0.90))
    c = b.vec("SCALE", c, scale=b.ramp(thread, 0.3, 0.7, 0.84, 1.10))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(at, 4.0, 5.0), 0.25, 0.75, 0.82, 1.10))
    c = _dusty(b, c, ay, world, 0.75)
    c, oil = _oily(b, c, ay, world)
    b.done(c, b.math("MULTIPLY_ADD", oil, -0.3, 0.62), b.bump(thread, 0.0007, 0.6))


def _timber(b, fresh=((0.120, 0.060, 0.030), (0.275, 0.160, 0.088)), grey=((0.115, 0.098, 0.082), (0.290, 0.262, 0.228)),
            dark=((0.045, 0.038, 0.032), (0.165, 0.146, 0.124)), rough=0.86):
    at, _x, _y, _z, ay, world = _place(b)
    age, tone = b.own(AGE), b.own(TONE)
    grain = b.noise(at, 1.0, 6.0, 0.65, (150.0, 3.5, 110.0))
    ring = b.noise(at, 1.0, 2.0, 0.5, (34.0, 1.1, 30.0))
    crack = b.ramp(b.noise(at, 1.0, 2.0, 0.5, (62.0, 1.7, 40.0)), 0.375, 0.335)
    crack = b.times(crack, b.math("MULTIPLY_ADD", age, 0.9, 0.1))
    fresh, grey, dark = b.col(ring, *fresh), b.col(ring, *grey), b.col(ring, *dark)
    c = b.col(b.ramp(age, 0.0, 0.45), fresh, grey)
    c = b.col(b.ramp(b.math("MULTIPLY_ADD", tone, 0.55, b.math("SUBTRACT", age, 0.25)), 0.45, 1.05), c, dark)
    c = b.vec("SCALE", c, scale=b.ramp(grain, 0.28, 0.72, 0.55, 1.35))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", crack, 0.85)))
    rust = b.times(b.hump(ay, 0.75, 0.21), age, b.ramp(b.noise(at, 11.0, 4.0), 0.3, 0.7, 0.3, 1.0))
    c = b.col(b.math("MULTIPLY", rust, 0.60), c, (0.095, 0.047, 0.024))
    moss = b.times(b.ramp(age, 0.7, 1.0), b.ramp(b.noise(at, 4.0, 6.0), 0.52, 0.66), b.ramp(ay, 0.8, 1.25), b.math("SUBTRACT", 1.0, b.own(USE)))
    c = b.col(b.math("MULTIPLY", moss, 0.85), c, MOSS)
    c = _dusty(b, c, ay, world, 0.45)
    c, oil = _oily(b, c, ay, world)
    n = b.bump(b.math("SUBTRACT", b.math("MULTIPLY", grain, 0.45), b.math("MULTIPLY", crack, 1.6)), 0.003, 0.9)
    b.done(c, b.math("MULTIPLY_ADD", oil, -0.45, rough), n)


def _steel(b, sleeper=False):
    at, _x, _y, z, ay, world = _place(b)
    age = b.own(AGE)
    n1, n2 = b.noise(at, 60.0, 5.0, 0.65), b.noise(at, 9.0, 3.0)
    rust = b.col(b.ramp(n1, 0.3, 0.7), (0.052, 0.030, 0.021), (0.150, 0.080, 0.047))
    rust = b.vec("SCALE", rust, scale=b.ramp(n2, 0.25, 0.75, 0.50, 1.20))
    c = b.col(b.ramp(b.math("ADD", age, b.math("MULTIPLY_ADD", n2, 0.5, -0.25)), 0.12, 0.42), (0.36, 0.355, 0.34), rust)
    c = _dusty(b, c, ay, world, 0.45)
    metal = b.ramp(age, 0.35, 0.1)
    b.done(c, b.ramp(age, 0.0, 0.5, 0.42, 0.80), b.bump(n1, 0.0008, 0.6), metal)


def _pad(b):
    at, _x, _y, _z, ay, world = _place(b)
    c = b.vec("SCALE", (0.030, 0.030, 0.031), scale=b.ramp(b.noise(at, 40.0, 3.0), 0.3, 0.7, 0.7, 1.6))
    b.done(_dusty(b, c, ay, world, 0.6), 0.62)


def _stone(b):
    """Broken rock: every stone its own shade, a few much paler or darker, dull and a little rough."""
    at, _x, _y, z, ay, world = _place(b)
    u = b.attribute(OWN).outputs["Fac"]
    v = b.math("FRACT", b.math("MULTIPLY_ADD", u, 17.3, b.math("MULTIPLY", b.own(TONE), 7.0)))
    w = b.math("FRACT", b.math("MULTIPLY", v, 23.7))
    c = b.col(b.math("POWER", v, 1.5), b.own(STONE_A, True), b.own(STONE_B, True))
    warm = b.vec("MULTIPLY", c, (1.16, 0.97, 0.84))
    c = b.col(b.math("MULTIPLY", w, 0.8), c, warm)
    grain = b.noise(at, 210.0, 4.0, 0.7)
    c = b.vec("SCALE", c, scale=b.ramp(grain, 0.3, 0.7, 0.72, 1.22))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", b.own(AGE), -0.22, 1.0))
    c = _dusty(b, c, ay, world)
    c, oil = _oily(b, c, ay, world)
    moss = b.times(b.ramp(b.own(AGE), 0.75, 1.0), b.ramp(b.noise(world, 2.2, 5.0), 0.55, 0.70), b.math("SUBTRACT", 1.0, b.own(USE)), b.up())
    c = b.col(b.math("MULTIPLY", moss, 0.5), c, MOSS)
    b.done(c, b.math("MULTIPLY_ADD", oil, -0.45, 0.80), b.bump(b.noise(at, 120.0, 5.0, 0.75), 0.003, 0.7))


def _fines(b):
    """Sand, dust and crumbled stone between the stones."""
    at, _x, _y, z, ay, world = _place(b)
    c = b.col(b.ramp(b.noise(world, 3.0, 5.0), 0.3, 0.7), (0.062, 0.050, 0.038), (0.150, 0.125, 0.095))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(at, 330.0, 2.0, 0.7), 0.3, 0.7, 0.55, 1.45))
    c = _dusty(b, c, ay, world, 0.7)
    c, oil = _oily(b, c, ay, world)
    moss = b.times(b.ramp(b.own(AGE), 0.6, 1.0), b.ramp(b.noise(world, 1.6, 6.0), 0.48, 0.64), b.math("SUBTRACT", 1.0, b.own(USE)))
    c = b.col(b.math("MULTIPLY", moss, 0.8), c, MOSS)
    b.done(c, b.math("MULTIPLY_ADD", oil, -0.5, 0.95), b.bump(b.noise(at, 300.0, 3.0, 0.7), 0.003, 0.9))


def _rail(b):
    """The band the wheels run on is bright steel – mirror-like where many trains run, dull and narrow on a siding, gone
    where none does –, the rest is rust, darker and dustier the older it is."""
    p = b.attribute(PLACE).outputs["Vector"]
    across, m, _side = b.xyz(p)[:3]
    age, use = b.own(AGE), b.own(USE)
    at = b.new("ShaderNodeNewGeometry").outputs["Position"]
    n1, n2 = b.noise(at, 55.0, 5.0, 0.65), b.noise(at, 5.0, 4.0)
    streak = b.noise(at, 700.0, 2.0, 0.6)
    rust = b.col(b.ramp(n1, 0.28, 0.72), (0.050, 0.033, 0.026), (0.124, 0.079, 0.055))
    rust = b.vec("SCALE", rust, scale=b.ramp(n2, 0.25, 0.75, 0.62, 1.12))
    scale_ = b.col(b.ramp(n2, 0.3, 0.7), (0.075, 0.062, 0.055), (0.130, 0.098, 0.080))         # new: the mill's skin
    side = b.col(b.ramp(b.math("ADD", age, b.math("MULTIPLY_ADD", n1, 0.4, -0.2)), 0.05, 0.35), scale_, rust)
    side = b.col(b.times(b.ramp(age, 0.3, 1.0), 0.45), side, b.vec("SCALE", DUST, scale=1.1))
    # the running band: a little to the gauge side, its edges waver
    wave = b.new("ShaderNodeTexNoise")
    wave.noise_dimensions = "1D"
    b.put(wave.inputs["W"], m)
    wave.inputs["Scale"].default_value, wave.inputs["Detail"].default_value = 1.7, 4.0
    half = b.math("MULTIPLY_ADD", b.math("SQRT", use), 0.40, 0.36)
    half = b.math("MULTIPLY_ADD", b.math("SUBTRACT", wave.outputs[0], 0.5), 0.22, half)
    d = b.math("SUBTRACT", b.math("ABSOLUTE", b.math("SUBTRACT", across, 0.08)), half)
    soft = b.math("MULTIPLY_ADD", use, -0.10, 0.16)
    on = b.ramp(d, soft, b.math("MULTIPLY", soft, -1.0))
    on = b.math("MULTIPLY", on, b.ramp(use, 0.0, 0.14))
    bright = b.ramp(use, 0.10, 0.65)
    worn = b.ramp(b.math("MULTIPLY_ADD", n1, 0.6, b.math("MULTIPLY", use, 1.4)), 0.35, 0.75)   # rust specks on a siding's band
    on = b.math("MULTIPLY", on, worn)
    shine = b.col(bright, (0.30, 0.255, 0.215), (0.63, 0.615, 0.595))
    shine = b.vec("SCALE", shine, scale=b.ramp(streak, 0.3, 0.7, 0.93, 1.04))
    halo = b.times(b.ramp(d, 0.30, 0.0), b.ramp(use, 0.1, 0.5), 0.75)               # beside it: dark, smooth, greasy
    halo = b.math("MULTIPLY", halo, b.math("LESS_THAN", b.math("ABSOLUTE", across), 1.5))
    lip = b.math("LESS_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", b.math("ABSOLUTE", across), LIP)), 1.0)      # vans drive over a grooved rail's lip
    halo = b.math("MAXIMUM", halo, b.math("MULTIPLY", lip, b.ramp(n1, 0.3, 0.6, 0.45, 0.95)))
    c = b.col(halo, side, (0.060, 0.052, 0.047))
    c = b.col(on, c, shine)
    r = b.mix("FLOAT", halo, b.ramp(age, 0.0, 0.4, 0.62, 0.84), 0.46)
    r = b.mix("FLOAT", on, r, b.math("MULTIPLY_ADD", bright, -0.24, 0.42))
    h = b.math("MULTIPLY", n1, b.math("SUBTRACT", 1.0, on))
    b.done(c, r, b.bump(h, 0.0010, 0.6), b.math("MULTIPLY", on, b.math("MULTIPLY_ADD", bright, 0.45, 0.5)))


def _bed(b):
    """The ballast from further away, and its floor under the real stones near by. Close to the camera a pattern of stones,
    far off only their mean colour: nothing that could shimmer."""
    p = b.attribute(PLACE).outputs["Vector"]
    y, _m, _k = b.xyz(p)[:3]
    ay = b.math("ABSOLUTE", y)
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    cell = b.new("ShaderNodeTexVoronoi")
    b.links.new(world, cell.inputs["Vector"])
    cell.inputs["Scale"].default_value = 24.0
    u = b.xyz(cell.outputs["Color"])[0]
    far = b.ramp(b.new("ShaderNodeCameraData").outputs["View Distance"], 25.0, 70.0)
    u = b.mix("FLOAT", far, u, 0.40)
    shade = b.mix("FLOAT", far, b.ramp(cell.outputs["Distance"], 0.75, 0.25, 0.25, 1.05), MEAN)
    c = b.col(b.math("POWER", u, 1.5), b.own(STONE_A, True), b.own(STONE_B, True))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", b.own(AGE), -0.22, 1.0))
    c = _dusty(b, c, ay, world)
    c, oil = _oily(b, c, ay, world)
    old = b.times(b.ramp(b.own(AGE), 0.55, 1.0), 0.45)
    c = b.col(old, c, (0.105, 0.087, 0.066))
    c = b.vec("SCALE", c, scale=shade)
    b.done(c, 0.95)


MEAN = 0.62                      # how dark a surface of stones is as a whole against one stone: they shade each other


def _paving(b):
    """Concrete slabs: poured in moulds, dirty in broad patches, dark along the rails."""
    p = b.attribute(PLACE).outputs["Vector"]
    y, m, own = b.xyz(p)[:3]
    ay = b.math("ABSOLUTE", y)
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    age = b.own(AGE)
    fine, broad = b.noise(world, 210.0, 3.0, 0.7), b.noise(world, 0.9, 6.0, 0.62)
    c = b.col(age, (0.400, 0.390, 0.365), (0.235, 0.222, 0.200))
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", own, 0.42, 0.62))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.52, 1.10))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.84, 1.08))
    tyres = b.ramp(b.noise(world, 1.0, 4.0, 0.6, (0.10, 1.9, 0.0)), 0.52, 0.74)       # what drives there leaves long dark smears
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", tyres, 0.30)))
    patch = b.ramp(b.noise(world, 5.0, 5.0, 0.65), 0.30, 0.70, 0.15, 1.0)
    # grime gathers in the joints (every 2 m) and beside the rails
    end = b.math("MULTIPLY", b.math("ABSOLUTE", b.math("SUBTRACT", b.math("FRACT", b.math("DIVIDE", m, 2.0)), 0.5)), 2.0)
    grime = b.math("MAXIMUM", b.math("MULTIPLY", b.ramp(end, 0.90, 1.0), 0.85), b.hump(ay, 0.76, 0.16))
    c = b.col(b.times(grime, patch, b.math("MULTIPLY_ADD", age, 0.75, 0.10)), c, (0.055, 0.047, 0.040))
    # and the broken edges at a joint are black with it: the joint reads as a dark line from any side
    c = b.col(b.math("MULTIPLY", b.ramp(end, 0.984, 0.993), b.math("MULTIPLY_ADD", age, 0.45, 0.45)), c, (0.045, 0.040, 0.035))
    rust = b.times(b.hump(ay, 0.76, 0.09), patch, age)
    c = b.col(b.math("MULTIPLY", rust, 0.55), c, (0.105, 0.062, 0.038))
    spill = b.times(b.ramp(b.noise(world, 1.7, 3.0, 0.5), 0.60, 0.66), age)                # drips and spills
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", spill, 0.55)))
    crack = _cracks(b, world, 0.42, 0.004)
    crack = b.times(crack, b.ramp(age, 0.4, 0.9), b.ramp(b.noise(world, 0.22, 2.0), 0.52, 0.60))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", crack, 0.7)))
    c, oil = _oily(b, c, b.math("MULTIPLY", ay, 0.6), world)
    b.done(c, b.math("SUBTRACT", b.ramp(broad, 0.3, 0.7, 0.62, 0.84), b.math("MULTIPLY", oil, 0.3)), b.bump(fine, 0.0012, 0.6))


def _cracks(b, world, scale, wide):
    v = b.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v.inputs["Scale"].default_value = scale
    n = b.new("ShaderNodeTexNoise")
    b.links.new(world, n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.8, 5.0
    b.links.new(b.vec("ADD", b.vec("MULTIPLY", world, (1, 1, 0)), b.vec("SCALE", n.outputs["Color"], scale=0.7)), v.inputs["Vector"])
    return b.ramp(v.outputs["Distance"], wide, 0.25 * wide)


def _asphalt(b):
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    age = b.own(AGE)
    fine, broad = b.noise(world, 170.0, 3.0, 0.75), b.noise(world, 0.7, 6.0, 0.6)
    c = b.col(age, (0.028, 0.028, 0.029), (0.082, 0.078, 0.073))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.75, 1.25))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.55, 1.6))
    crack = b.times(_cracks(b, world, 0.5, 0.005), b.ramp(age, 0.4, 0.9), b.ramp(b.noise(world, 0.2, 2.0), 0.50, 0.58))
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", crack, 0.7)))
    b.done(c, 0.86, b.bump(fine, 0.003, 0.7))


def _rubber(b):
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    c = b.col(b.ramp(b.noise(world, 2.5, 6.0), 0.35, 0.7), (0.020, 0.019, 0.018), (0.085, 0.072, 0.056))        # sand lies in it
    b.done(c, 0.85, b.bump(b.noise(world, 160.0, 3.0), 0.002, 0.6))


def _weed(b):
    """Leaves: greener below, some dry; the light shines through."""
    u = b.attribute(OWN).outputs["Fac"]
    tone = b.own(TONE)
    at = b.new("ShaderNodeTexCoord").outputs["Object"]
    v = b.math("FRACT", b.math("MULTIPLY_ADD", u, 9.1, b.math("MULTIPLY", tone, 5.0)))
    c = b.col(v, (0.085, 0.140, 0.032), (0.215, 0.255, 0.075))
    c = b.col(b.ramp(v, 0.80, 0.86), c, (0.360, 0.280, 0.150))
    c = b.vec("SCALE", c, scale=b.ramp(b.noise(at, 30.0), 0.3, 0.7, 0.8, 1.2))
    d, t, m = b.new("ShaderNodeBsdfDiffuse"), b.new("ShaderNodeBsdfTranslucent"), b.new("ShaderNodeMixShader")
    b.links.new(c, d.inputs[0])
    b.links.new(c, t.inputs[0])
    m.inputs[0].default_value = 0.38
    b.links.new(d.outputs[0], m.inputs[1])
    b.links.new(t.outputs[0], m.inputs[2])
    b.links.new(m.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])


def _paint(b, new, old, rough=0.42):
    """Painted steel: dust on what faces up, streaks and chips of rust as it gets older."""
    at, _x, _y, _z, _ay, world = _place(b)
    age = b.own(AGE)
    n1, n2 = b.noise(world, 6.0, 5.0, 0.62), b.noise(world, 45.0, 4.0, 0.65)
    c = b.col(age, new, old)
    c = b.vec("SCALE", c, scale=b.ramp(n1, 0.25, 0.75, 0.84, 1.08))
    drip = b.times(b.noise(world, 1.0, 3.0, 0.6, (38.0, 38.0, 2.0)), age)
    c = b.vec("SCALE", c, scale=b.math("SUBTRACT", 1.0, b.math("MULTIPLY", b.ramp(drip, 0.20, 0.55), 0.35)))
    dust = b.times(b.up(), b.math("MULTIPLY_ADD", age, 0.45, 0.10), b.ramp(n1, 0.3, 0.7, 0.5, 1.0))
    c = b.col(dust, c, (0.125, 0.100, 0.075))
    chip = b.math("MULTIPLY", b.ramp(b.math("ADD", n2, b.math("MULTIPLY", n1, 0.6)), 0.98, 1.05), b.ramp(age, 0.35, 0.9))
    c = b.col(chip, c, (0.095, 0.045, 0.025))
    return b.done(c, b.math("MULTIPLY_ADD", b.math("MAXIMUM", dust, chip), 0.45, rough), b.bump(b.math("MULTIPLY", chip, -1.0), 0.0006, 0.5))


def _lamp(b):
    """White glass, a little light behind it."""
    s = _paint(b, (0.80, 0.79, 0.74), (0.62, 0.59, 0.50), 0.25)
    s.inputs["Emission Color"].default_value = (1.0, 0.86, 0.62, 1.0)
    s.inputs["Emission Strength"].default_value = 0.35


def _glass(b):
    s = b.done((0.020, 0.026, 0.030), 0.06)
    s.inputs["Specular IOR Level"].default_value = 0.8


def _sand(b):
    world = b.new("ShaderNodeNewGeometry").outputs["Position"]
    c = b.col(b.ramp(b.noise(world, 1.6, 6.0), 0.3, 0.7), (0.300, 0.225, 0.135), (0.480, 0.385, 0.255))
    fine = b.noise(world, 260.0, 3.0, 0.75)
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.3, 0.7, 0.72, 1.18))
    b.done(c, 0.95, b.bump(fine, 0.004, 0.9))


_MAKE = {"rail": _rail, "concrete": _concrete, "timber": _timber, "steel": _steel, "pad": _pad, "stone": _stone, "fines": _fines,
         "paving": _paving, "rubber": _rubber, "weed": _weed, "steel_sleeper": _steel, "bed": _bed, "asphalt": _asphalt,
         "box": lambda b: _paint(b, (0.270, 0.285, 0.280), (0.205, 0.205, 0.190)), "yellow": lambda b: _paint(b, (0.700, 0.390, 0.020), (0.470, 0.265, 0.040)),
         "red": lambda b: _paint(b, (0.420, 0.020, 0.014), (0.270, 0.040, 0.028)), "white": lambda b: _paint(b, (0.720, 0.710, 0.680), (0.500, 0.480, 0.420)),
         "black": lambda b: _paint(b, (0.016, 0.016, 0.017), (0.036, 0.033, 0.030)), "lamp": _lamp, "glass": _glass, "sand": _sand,
         "timber_dark": _tarred, "synthetic": _synthetic, "green": lambda b: _paint(b, (0.012, 0.190, 0.060), (0.045, 0.150, 0.075)),
         "blue": lambda b: _paint(b, (0.012, 0.065, 0.330), (0.045, 0.085, 0.240))}
ON_MESH = ("rail", "bed", "paving", "rubber", "asphalt")      # drawn by objects of their own; the rest are instances


def material(what: str):
    """The material of a thing, made (again) when the project has none or an older one."""
    m = next((x for x in bpy.data.materials if x.get(KEY) is not None and x.get("fr_rail_mat") == what and x.library is None), None)
    if m is not None and m[KEY] == VERSION:
        return m
    m = m or bpy.data.materials.new(NAMES[what])
    m["fr_rail_mat"] = what
    m.use_nodes = True
    m.node_tree.nodes.clear()
    _MAKE[what](_B(m.node_tree, what not in ON_MESH))
    m.diffuse_color = {"rail": (0.30, 0.22, 0.18, 1), "concrete": (0.40, 0.39, 0.37, 1), "timber": (0.17, 0.14, 0.11, 1), "steel": (0.18, 0.11, 0.08, 1),
                       "stone": (0.27, 0.25, 0.23, 1), "bed": (0.22, 0.20, 0.18, 1), "paving": (0.42, 0.41, 0.39, 1), "weed": (0.10, 0.17, 0.05, 1),
                       "steel_sleeper": (0.16, 0.10, 0.07, 1), "asphalt": (0.10, 0.10, 0.10, 1), "box": (0.52, 0.54, 0.53, 1), "yellow": (0.85, 0.62, 0.10, 1), "red": (0.65, 0.10, 0.08, 1),
                       "white": (0.85, 0.84, 0.82, 1), "lamp": (0.9, 0.88, 0.8, 1), "sand": (0.68, 0.60, 0.48, 1),
                       "timber_dark": (0.09, 0.07, 0.055, 1), "synthetic": (0.42, 0.35, 0.22, 1), "green": (0.05, 0.40, 0.15, 1), "blue": (0.05, 0.18, 0.55, 1)}.get(what, (0.10, 0.09, 0.08, 1))
    m[KEY] = VERSION
    return m
