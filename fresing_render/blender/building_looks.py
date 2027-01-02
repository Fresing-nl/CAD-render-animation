"""The looks of houses and other buildings in Blender (task 1018b): one material per look, colour and age, drawn by code.

``core/building_looks`` says which looks there are; this module builds their node trees with the workshop looks' node
writer (``maker_looks.T``) and their two rules: the **camera-ray gate** (a bounce sees the look's plain colour, so a wall
costs about what paint costs) and **a material once made stays as it is**.

**The number is in the mesh, not in the material** (``core.HOUSE`` …): ``put`` writes the attributes a face needs. The
patterns use the UVs in metres and that number only, never the object's own coordinates – so a building looks the same
whichever tile of the town it is joined to, and wherever that tile's origin lies.

**A room behind the glass** (``_room``): the eye's ray is followed into a box behind the pane, in the material: walls,
floor, a door, furniture, a lamp, and in front of them curtains, a blind or plants on the sill. By day it is lit by what
falls on the pane; from dusk by its own lamp when its number says so (``core.LIT`` on the scene, ``set_hour``). It sends
no light into the street (``emission_sampling`` NONE): thousands of windows cost no noise.

The whole contract for whoever draws a building: ``tasks/1018/LOOKS-API.md``.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import building_looks as BL
from ..core import weather as weather_core
from .maker_looks import T, far_fade, lin

PREFIX = "FR_house "
VERSION = 1                                  # stored on each material as a record, never a trigger
GATE_NODE = "FR gate"
DIRT = (0.27, 0.245, 0.21)
MOSS = (0.24, 0.27, 0.12)
ALGAE = (0.29, 0.31, 0.22)
SILVER = (0.56, 0.55, 0.52)
MORTAR = (0.60, 0.575, 0.53)


class H(T):
    """The node writer with what a building knows of itself."""

    def __init__(self, mat, close=False):
        self.close = close
        self.surface = ""
        self.varied = True
        super().__init__(mat)
        self._kept: dict = {}

    def once(self, name, make):
        if name not in self._kept:
            self._kept[name] = make()
        return self._kept[name]

    def attr(self, name, kind="GEOMETRY"):
        return self.once(f"attr {kind} {name}",
                         lambda: self.n("ShaderNodeAttribute", _attribute_type=kind, _attribute_name=name))

    def split(self, vec):
        s = self.n("ShaderNodeSeparateXYZ", Vector=vec)
        return s.outputs[0], s.outputs[1], s.outputs[2]

    def three(self, name):
        return self.once(f"three {name}", lambda: self.split(self.attr(name).outputs["Vector"]))

    @property
    def number(self):
        return self.three(BL.HOUSE)[0]

    def draws(self, a, b=0.0, salt=0.0):
        """Three numbers 0 … 1 for the cell (a, b) of this building."""
        w = self.n("ShaderNodeTexWhiteNoise", _noise_dimensions="3D",
                   Vector=self.vec(a, b, self.m("MULTIPLY_ADD", self.number, 977.0, salt)))
        c = self.n("ShaderNodeSeparateColor", Color=w.outputs["Color"])
        return c.outputs[0], c.outputs[1], c.outputs[2]

    def own(self):
        """Three numbers of the building alone."""
        return self.once("own", lambda: self.draws(0.5, 0.5, 3.0))

    def cloud(self, su, sv, detail=2.0, rough=0.55, salt=0.0, u=None, v=None):
        """Noise over the face in metres, elsewhere for every building."""
        u0, v0, _ = self.uv()
        return self.flat_noise(self.m("ADD", self.m("MULTIPLY", u if u is not None else u0, su), self.shift(salt)),
                               self.m("MULTIPLY", v if v is not None else v0, sv), detail, rough)

    def shift(self, salt=0.0):
        """Where in the noise this building lies (whole numbers apart would meet the same lattice: they do not)."""
        offset = self.m("MULTIPLY_ADD", self.number, 1310.7, salt * 37.3)
        if self.close:
            return self.m("MULTIPLY_ADD", self.three(BL.HOUSE)[2], 173.39, offset)
        return offset

    def flat_noise(self, x, y, detail=2.0, rough=0.55):
        """Noise over two axes: about half the work of three."""
        return self.n("ShaderNodeTexNoise", _noise_dimensions="2D", Vector=self.vec(x, y), Scale=1.0, Detail=detail,
                      Roughness=rough).outputs["Fac"]

    def slow(self):
        """The one slow cloud every kind of weathering reads."""
        return self.once("slow", lambda: self.cloud(0.45, 0.6, 2.0, 0.65))

    def dot(self, a, b):
        d = self.n("ShaderNodeVectorMath", _operation="DOT_PRODUCT")
        self.put(d.inputs[0], a)
        self.put(d.inputs[1], b)
        return d.outputs["Value"]

    def vmath(self, op, a, b):
        d = self.n("ShaderNodeVectorMath", _operation=op)
        self.put(d.inputs[0], a)
        if b is not None:
            self.put(d.inputs["Scale" if op == "SCALE" else 1], b)
        return d.outputs[0]

    def geo(self):
        return self.once("geo", lambda: self.n("ShaderNodeNewGeometry"))

    def sun_side(self):
        """0 on the north side … 1 on the south (the app's north is +Y)."""
        return self.once("sun", lambda: self.rng(self.dot(self.geo().outputs["Normal"], (0.0, -1.0, 0.0)), -0.7, 0.8))

    def curve(self, x, pts):
        """A profile through points (x, y), 0 … 1 both ways."""
        nd = self.n("ShaderNodeFloatCurve")
        c = nd.mapping.curves[0]
        c.points[0].location, c.points[1].location = pts[0], pts[-1]
        for p in pts[1:-1]:
            c.points.new(*p)
        nd.mapping.update()
        self.put(nd.inputs["Value"], x)
        return nd.outputs[0]

    def inside(self, x, y, x0, x1, y0, y1):
        """1 inside a rectangle."""
        a = self.m("MULTIPLY", self.m("GREATER_THAN", x, x0), self.m("LESS_THAN", x, x1))
        return self.m("MULTIPLY", a, self.m("MULTIPLY", self.m("GREATER_THAN", y, y0), self.m("LESS_THAN", y, y1)))

    def cells(self, x, size):
        """(the cell's number, 0 … 1 across it)."""
        q = self.m("DIVIDE", x, size)
        return self.m("FLOOR", q), self.m("FRACT", q)

    def tint(self, col, rgb):
        nd = self.n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
        nd.inputs[0].default_value = 1.0
        self.put(nd.inputs[6], col)
        self.put(nd.inputs[7], rgb)
        return nd.outputs[2]

    def near(self, size):
        return self.once(f"near {size}", lambda: self.m("SUBTRACT", 1.0, far_fade(self, size)))


# ----------------------------------------------------------------------------------------------------------------------
# age: what weather and years do, by the building's number
# ----------------------------------------------------------------------------------------------------------------------

def _worn(t: H, a: float):
    """This building's own age round the look's: from 0.7 to 1.3 times."""
    return t.once(f"worn {a}", lambda: t.m("MULTIPLY", t.rng(t.own()[0], 0.0, 1.0, 0.7, 1.3), a))


def _shade(t: H, col, spread=0.07):
    """The building's own shade: lighter or darker, a touch warmer or cooler."""
    _a, b, c = t.own()
    warm = t.rng(c, 0.0, 1.0, -0.035, 0.035)
    k = t.rng(b, 0.0, 1.0, 1.0 - spread, 1.0 + spread * 0.6)
    rgb = t.n("ShaderNodeCombineColor", Red=t.m("MULTIPLY", k, t.m("ADD", 1.0, warm)), Green=k,
              Blue=t.m("MULTIPLY", k, t.m("SUBTRACT", 1.0, warm))).outputs[0]
    return t.tint(col, rgb)


def _bleach(t: H, col, a, amount):
    """The sun's side pales and loses colour."""
    f = t.m("MULTIPLY", t.sun_side(), t.m("MULTIPLY", a, amount))
    hsv = t.n("ShaderNodeHueSaturation", Color=col, Saturation=0.45, Value=1.28)
    return t.mix(f, col, hsv.outputs[0])


def wall_age(t: H, col, age: float, *, streak=1.0, foot=1.0, bleach=0.30, shade=0.07):
    """A wall's years: shade, sun-bleached side, runs under the gutter and the sills, splashes and damp at the foot,
    green on the north side. Returns (colour, dirt 0 … 1)."""
    a = _worn(t, age)
    _u, v, _ = t.uv()
    slow = t.slow()
    col = _shade(t, col, shade)
    col = _bleach(t, col, a, bleach)
    col = t.scale_col(col, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", t.rng(slow, 0.3, 0.72, 0.0, 0.16), a)))
    down = t.m("SUBTRACT", t.three(BL.HOUSE)[1], v)                              # metres below the gutter
    fine = t.cloud(5.5, 0.16, 1.0, 0.6, 7.0)                                     # noise pulled out down the wall
    thin = t.rng(fine, 0.46, 0.70, 0.0, 1.0, smooth=True)
    run = t.m("MULTIPLY", thin, t.m("MULTIPLY", t.rng(down, 0.0, 2.6, 0.75, 0.0, smooth=True),
                                    t.rng(slow, 0.38, 0.60, 0.15, 1.0)))
    s, below, on = t.three(BL.DRIP)                                               # … and under a sill, most at its ends
    ends = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", s, 0.5)), 0.30, 0.49, 0.30, 1.0, smooth=True)
    sill = t.m("MULTIPLY", t.m("MULTIPLY", on, ends), t.m("MULTIPLY", t.rng(below, 0.0, 1.2, 1.0, 0.0, smooth=True),
                                                         t.rng(fine, 0.36, 0.62, 0.25, 1.0)))
    dirt = t.m("MULTIPLY", t.m("ADD", t.m("MULTIPLY", run, 0.7), t.m("MULTIPLY", sill, 0.8)), streak)
    splash = t.m("MULTIPLY", t.rng(v, 0.0, 0.55, 0.65 * foot, 0.0, smooth=True), t.rng(slow, 0.3, 0.6, 0.45, 1.0))
    dirt = t.m("MULTIPLY", t.m("ADD", dirt, splash), a, clamp=True)
    dirt = t.m("MINIMUM", dirt, 0.85)
    col = t.mix(dirt, col, lin(DIRT))
    if age > 0.3:                                                                  # green where the sun never comes
        g = t.m("MULTIPLY", t.rng(slow, 0.50, 0.72), t.m("SUBTRACT", 1.0, t.sun_side()))
        g = t.m("MULTIPLY", g, t.m("MULTIPLY", t.rng(v, 0.2, 3.5, 1.0, 0.25), 0.5))
        col = t.mix(t.m("MULTIPLY", g, a, clamp=True), col, lin(ALGAE))
    if age > 0.6 and foot:                                                         # damp that climbs from the ground
        line = t.m("MULTIPLY_ADD", slow, 1.7, -0.35)
        damp = t.rng(t.m("SUBTRACT", line, v), -0.05, 0.16, 0.0, 1.0, smooth=True)
        col = t.mix(t.m("MULTIPLY", damp, 0.62 * min(age, 1.0)), col, t.scale_col(col, 0.42))
        rim = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", line, v)), 0.0, 0.16, 1.0, 0.0, smooth=True), 0.13 * age)
        col = t.mix(rim, col, lin((0.74, 0.72, 0.67)))                              # the salt at its edge
    return col, dirt


def roof_age(t: H, col, age: float, *, moss=1.0, hollow=None):
    """A roof's years: shade, bleached side, runs down the slope, moss from the eaves and on the north side, lichen."""
    a = _worn(t, age)
    _u, v, _ = t.uv()
    slow = t.slow()
    col = _shade(t, col, 0.10)
    col = _bleach(t, col, a, 0.15)
    fine = t.cloud(3.5, 0.22, 1.0, 0.6, 5.0)
    soot = t.m("MULTIPLY", t.m("ADD", t.rng(fine, 0.42, 0.72, 0.0, 0.55), t.rng(slow, 0.36, 0.7, 0.0, 0.5)), a, clamp=True)
    col = t.mix(t.m("MULTIPLY", soot, 0.75), col, lin((0.17, 0.155, 0.135)))
    if moss and age > 0.3:
        spots = t.cloud(9.0, 9.0, 2.0, 0.7, 11.0)
        north = t.m("SUBTRACT", 1.0, t.m("MULTIPLY", t.sun_side(), 0.75))
        where = t.m("ADD", t.rng(v, 0.0, 2.2, 0.16, 0.0), t.m("MULTIPLY", slow, 0.75))
        m = t.rng(t.m("ADD", where, t.m("MULTIPLY", spots, 0.55)), 0.66, 0.84, 0.0, 1.0, smooth=True)
        m = t.m("MULTIPLY", t.m("MULTIPLY", m, north), t.m("MULTIPLY", t.m("MULTIPLY", a, a), moss), clamp=True)
        if hollow is not None:                                                     # it sits in the hollows and laps
            m = t.m("MULTIPLY", m, t.rng(hollow, 0.0, 1.0, 1.0, 0.35))
        col = t.mix(m, col, t.scale_col(lin(MOSS), t.rng(spots, 0.3, 0.7, 0.7, 1.3)))
        li = t.m("MULTIPLY", t.rng(spots, 0.665, 0.71), t.m("MULTIPLY", a, 0.55 * moss), clamp=True)
        col = t.mix(li, col, lin((0.62, 0.62, 0.53)))
    return col, soot


def _rough(t: H, base, dirt, more=0.25):
    return t.m("MULTIPLY_ADD", dirt, more, base, clamp=True)


# ----------------------------------------------------------------------------------------------------------------------
# roofs
# ----------------------------------------------------------------------------------------------------------------------
WAVES = {      # a tile's section across the slope: its height 0 … 1
    "pan": ((0.0, 0.62), (0.10, 0.30), (0.30, 0.03), (0.50, 0.14), (0.66, 0.55), (0.80, 0.98), (0.92, 0.92), (1.0, 0.62)),
    "barrel": ((0.0, 0.52), (0.05, 0.22), (0.18, 0.02), (0.32, 0.20), (0.38, 0.50), (0.46, 0.80), (0.68, 1.0),
               (0.90, 0.82), (1.0, 0.52)),
    "double": ((0.0, 0.30), (0.10, 0.85), (0.25, 1.0), (0.40, 0.62), (0.50, 0.30), (0.60, 0.85), (0.75, 1.0),
               (0.90, 0.62), (1.0, 0.30)),
}


def _sag(t: H, amount):
    """An old roof's courses are not straight: two slow waves along it, without noise – the relief asks three times."""
    u, _v, _ = t.uv()
    at = t.m("MULTIPLY", t.number, 97.0)
    a = t.m("SINE", t.m("MULTIPLY_ADD", u, 0.83, at))
    return t.m("MULTIPLY", t.m("ADD", a, t.m("SINE", t.m("MULTIPLY_ADD", u, 2.07, at))), amount)


def _mixed_tone(t: H, c, r, r2, mixed, spread):
    """A tile's own tone: ``spread`` round the look's colour; ``mixed`` = pale and burnt ones among them."""
    col = t.scale_col(lin(c), t.rng(r, 0.0, 1.0, 1.0 - spread, 1.0 + spread * 0.8))
    if mixed:
        col = t.mix(t.m("MULTIPLY", t.m("GREATER_THAN", r2, 0.66), 0.55 * mixed), col, lin((0.83, 0.69, 0.50)))
        col = t.mix(t.m("MULTIPLY", t.m("LESS_THAN", r2, 0.22), 0.5 * mixed), col, lin((0.40, 0.21, 0.14)))
    return col


def r_tiles_wave(t: H, lk, c, p, age):
    """Tiles with a wave: the section across, each course lying on the one below, every tile its own shade and seat."""
    u, v, _ = t.uv()
    w, course = p["tile"], p["course"]
    ci, x = t.cells(u, w)
    sag = _sag(t, 0.022 * age)                                   # an old roof's courses are not straight
    seat = t.draws(ci, 0.0, 21.0)[0]
    vv = t.m("ADD", t.m("ADD", v, sag), t.m("MULTIPLY", seat, 0.006 + 0.012 * age))
    ri, y = t.cells(vv, course)
    r, r2, r3 = t.draws(ci, ri, 22.0)
    near = t.near(w)
    wave = t.curve(x, WAVES[p["shape"]])
    concrete = p.get("concrete", 0.0)
    col = _mixed_tone(t, c, t.m("ADD", 0.5, t.m("MULTIPLY", t.m("SUBTRACT", r, 0.5), t.m("MAXIMUM", near, 0.4))), r2,
                      p.get("mixed", 0.0), 0.09 if concrete else 0.17)
    col, soot = roof_age(t, col, age, hollow=wave)
    if age > 1.0:                                                                  # newer tiles put in, a few slipped
        new = t.m("GREATER_THAN", r3, 0.985)
        col = t.mix(new, col, t.scale_col(lin(c), 1.02))
    cover = t.rng(y, 0.86, 0.985, 0.0, 1.0)                                        # in the shade of the course above
    foot = t.rng(y, 0.0, 0.035, 1.0, 0.0)                                         # the tile's own lower edge
    dark = t.m("MAXIMUM", t.m("MULTIPLY", cover, 0.75), t.m("MULTIPLY", foot, 0.45))
    dark = t.m("MAXIMUM", dark, t.rng(wave, 0.0, 0.55, 0.62, 0.0))                  # the hollow sees less sky
    dark = t.m("ADD", t.m("MULTIPLY", dark, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.22))
    col = t.mix(dark, col, t.scale_col(col, 0.16))
    tilt = t.m("MULTIPLY", t.m("SUBTRACT", r3, 0.5), 0.010 * (0.5 + age))
    h = t.m("ADD", t.m("MULTIPLY", wave, p["depth"]), t.m("MULTIPLY_ADD", t.m("SUBTRACT", 1.0, y), p["lift"], tilt))
    return t.bsdf(col, _rough(t, 0.62 if not concrete else 0.72, soot), 0.0, t.bump(h, strength=near))


def r_tiles_flat(t: H, lk, c, p, age):
    """Flat tiles and slates in half bond: a square or a round foot, the shadow under it, a thin joint."""
    u, v, _ = t.uv()
    w, course = p["tile"], p["course"]
    slate, round_ = p.get("slate", 0.0), p["shape"] == "round"
    vv = t.m("ADD", v, _sag(t, 0.011 * age))
    row, y = t.cells(vv, course)
    y = t.m("MULTIPLY", y, course)
    half = t.m("MULTIPLY", t.m("FLOORED_MODULO", row, 2.0), w / 2)
    xi, x = t.cells(t.m("ADD", u, half), w)
    near = t.near(course * 1.5)

    def foot_of(q):                                                                 # how far the foot's edge lies up at q
        d = t.m("MULTIPLY", t.m("SUBTRACT", q, 0.5), 2.0)
        return t.m("MULTIPLY", t.m("SUBTRACT", 1.0, t.m("SQRT", t.m("SUBTRACT", 1.0001, t.m("MULTIPLY", d, d)))), w * 0.40)

    if round_:
        ft = foot_of(x)
        own = t.m("GREATER_THAN", y, ft)                                          # 0: the tile of the course below shows
        other = t.m("FRACT", t.m("ADD", x, 0.5))
        cover = t.m("ADD", t.m("MULTIPLY", own, t.m("SUBTRACT", t.m("ADD", foot_of(other), course), y)),
                    t.m("MULTIPLY", t.m("SUBTRACT", 1.0, own), t.m("SUBTRACT", ft, y)))
        # the tile's own cell: the lower course is shifted by half a tile
        row = t.m("SUBTRACT", row, t.m("SUBTRACT", 1.0, own))
        half = t.m("MULTIPLY", t.m("FLOORED_MODULO", row, 2.0), w / 2)
        xi, x = t.cells(t.m("ADD", u, half), w)
        up = t.m("ADD", y, t.m("MULTIPLY", t.m("SUBTRACT", 1.0, own), course))
        edge = t.m("MULTIPLY", own, t.rng(t.m("SUBTRACT", y, ft), 0.0, 0.008, 1.0, 0.0))
    else:
        cover, up = t.m("SUBTRACT", course, y), y
        edge = t.rng(y, 0.0, 0.006, 1.0, 0.0)
    r, r2, r3 = t.draws(xi, row, 31.0)
    keep = t.m("MAXIMUM", near, 0.4)
    col = _mixed_tone(t, c, t.m("ADD", 0.5, t.m("MULTIPLY", t.m("SUBTRACT", r, 0.5), keep)), r2, 0.0,
                      0.20 if slate else 0.26)
    if slate:                                                                       # split faces: a few browner, a few pale
        col = t.mix(t.m("MULTIPLY", t.m("GREATER_THAN", r2, 0.8), 0.25), col, lin((0.45, 0.40, 0.36)))
    col, soot = roof_age(t, col, age, moss=0.55 if slate else 1.0)
    gap = t.m("PINGPONG", t.m("ADD", x, 0.5), 0.5)                                 # 0.5 at the joint
    joint = t.rng(gap, 0.5 - 2.2 * p["gap"] / w, 0.5 - 0.8 * p["gap"] / w)
    dark = t.m("MAXIMUM", t.rng(cover, 0.0, 0.016 if not slate else 0.009, 0.80, 0.0), t.m("MULTIPLY", joint, 0.8))
    dark = t.m("MAXIMUM", dark, t.m("MULTIPLY", edge, 0.35))
    dark = t.m("ADD", t.m("MULTIPLY", dark, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.13))
    col = t.mix(dark, col, t.scale_col(col, 0.14))
    lean = t.m("MULTIPLY", t.m("SUBTRACT", x, 0.5), t.m("MULTIPLY", t.m("SUBTRACT", r3, 0.5), 0.010))
    h = t.m("ADD", t.m("MULTIPLY", up, -p["lift"] / course), t.m("SUBTRACT", lean, t.m("MULTIPLY", joint, 0.004)))
    rough = t.rng(r2, 0.0, 1.0, 0.36, 0.60) if slate else 0.66
    return t.bsdf(col, _rough(t, rough, soot), 0.0, t.bump(h, strength=near))


def r_reed(t: H, lk, c, p, age):
    """Thatch: cut reed ends in fine strokes down the slope, uneven, darker and mossy with the years."""
    u, v, _ = t.uv()
    near = t.near(0.05)
    fibre = t.cloud(75.0, 9.0, 2.0, 0.7, 1.0)
    lump = t.cloud(2.2, 1.1, 0.0, 0.55, 2.0)
    col = t.scale_col(lin(c), t.rng(fibre, 0.32, 0.68, 0.55, 1.35))
    col = t.scale_col(col, t.rng(lump, 0.3, 0.7, 0.93, 1.05))
    if age < 0.3:
        col = t.mix(0.35, col, lin((0.74, 0.60, 0.38)))
    col, soot = roof_age(t, col, age, moss=1.1)
    if p.get("ridge"):
        _i, x = t.cells(u, 0.32)                                                    # the bindings of the cap
        col = t.mix(t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", x, 0.5)), 0.0, 0.05, 0.6, 0.0), col, lin((0.16, 0.13, 0.10)))
    h = t.m("ADD", t.m("MULTIPLY", t.m("MULTIPLY", fibre, near), 0.016), t.m("MULTIPLY", lump, 0.02))
    return t.bsdf(col, 0.92, 0.0, t.bump(h))


def _patina(t: H, c, age):
    """Bare or coated metal and its film of years: (colour, dirt, roughness)."""
    col, dirt = wall_age(t, lin(c), age * 0.75, foot=0.0, bleach=0.2, shade=0.05)
    f = t.cloud(9.0, 0.8, 1.0, 0.65, 13.0)
    col = t.scale_col(col, t.rng(f, 0.3, 0.7, 1.0 - 0.09 * min(age, 1.0), 1.0 + 0.04 * age))
    return col, dirt, _rough(t, t.rng(f, 0.3, 0.7, 0.34, 0.46 + 0.1 * age), dirt)


def r_sheet_seam(t: H, lk, c, p, age):
    """Metal trays: upright seams, cross welts at uneven heights, a slow waviness that breaks the reflections."""
    u, v, _ = t.uv()
    i, x = t.cells(u, p["pitch"])
    r = t.draws(i, 0.0, 41.0)
    d = t.m("MULTIPLY", t.m("SUBTRACT", 0.5, t.m("ABSOLUTE", t.m("SUBTRACT", x, 0.5))), p["pitch"])
    near = t.near(0.09)
    seam = t.rng(d, p["width"] / 2, p["width"] / 2 + 0.005, 1.0, 0.0, smooth=True)
    _j, y = t.cells(t.m("ADD", v, t.m("MULTIPLY", r[0], p["length"])), p["length"])
    welt = t.rng(y, 0.0, 0.004, 1.0, 0.0)
    j2 = t.draws(i, _j, 42.0)[0]
    col, dirt, rough = _patina(t, c, age)
    col = t.scale_col(col, t.rng(j2, 0.0, 1.0, 0.93, 1.06))
    shade = t.m("MULTIPLY", t.rng(d, 0.0, 0.035, 0.40, 0.0), t.m("MAXIMUM", near, 0.3))
    col = t.mix(t.m("MAXIMUM", shade, t.m("MULTIPLY", welt, 0.4)), col, t.scale_col(col, 0.3))
    wavy = t.m("MULTIPLY", t.cloud(1.6, 0.9, 0.0, 0.5, 14.0), 0.006)
    h = t.m("ADD", t.m("MULTIPLY", t.m("MAXIMUM", seam, t.m("MULTIPLY", welt, 0.25)), t.m("MULTIPLY", near, p["seam"])), wavy)
    if t.close:
        if t.varied:
            # Runoff follows the low side of the folded seam, ending at the cross welt.
            wash = t.rng(d, p["width"]*.5, p["width"]*.5+.015, .35, 0)
            trail = t.m("MULTIPLY", wash, t.rng(y, .0, .8, 1, 0))
            col = t.mix(t.m("MULTIPLY", trail, _worn(t, age)), col, lin(DIRT))
        return _brushed(t, col, rough, 0.55, c == BL.colour_of("zinc", lk), age, h)
    return t.bsdf(col, rough, 0.55, t.bump(h))


def r_bitumen(t: H, lk, c, p, age):
    """Rolls of felt: a lap every metre, mineral grain, dried puddles, patches on an old roof."""
    u, v, _ = t.uv()
    i, y = t.cells(v, p["roll"])
    r, r2, _r = t.draws(i, 0.0, 51.0)
    j, x = t.cells(t.m("ADD", u, t.m("MULTIPLY", r, p["length"])), p["length"])
    k = t.draws(i, j, 52.0)
    grain = t.cloud(160.0, 160.0, 0.0, 0.6, 1.0)
    near = t.near(0.03)
    col = t.scale_col(lin(c), t.rng(k[0], 0.0, 1.0, 0.86, 1.14))
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(grain, 0.3, 0.7, -0.22, 0.22), near)))
    col = _shade(t, col, 0.10)
    a = _worn(t, age)
    slow = t.slow()
    pud = t.m("MULTIPLY", t.rng(slow, 0.50, 0.60, 0.0, 1.0, smooth=True), a, clamp=True)
    col = t.mix(t.m("MULTIPLY", pud, 0.38), col, lin((0.36, 0.34, 0.30)))
    rim = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", slow, 0.52)), 0.0, 0.018, 0.16, 0.0), a, clamp=True)
    col = t.mix(rim, col, lin((0.55, 0.53, 0.47)))
    if age > 0.6:
        pi, px = t.cells(u, 3.1)
        pj, py = t.cells(v, 2.3)
        q = t.draws(pi, pj, 53.0)
        patch = t.m("MULTIPLY", t.m("GREATER_THAN", q[0], 0.88), t.inside(px, py, 0.2, t.m("MULTIPLY_ADD", q[1], 0.4, 0.4),
                                                                      0.25, t.m("MULTIPLY_ADD", q[2], 0.4, 0.45)))
        col = t.mix(patch, col, lin((0.17, 0.17, 0.18)))
    lap = t.m("MAXIMUM", t.rng(y, 0.0, 0.018, 1.0, 0.0), t.rng(x, 0.0, 0.0024, 1.0, 0.0))
    col = t.mix(t.m("MULTIPLY", lap, 0.6), col, lin((0.10, 0.10, 0.105)))
    h = t.m("ADD", t.m("MULTIPLY", t.m("SUBTRACT", 1.0, y), 0.004), t.m("MULTIPLY", t.m("MULTIPLY", grain, near), 0.0016))
    return t.bsdf(col, t.rng(pud, 0.0, 1.0, 0.86, 0.60), 0.0, t.bump(h))


def _palette(t, key, colour, build):
    """Share one graph across all the tints in a close palette.

    Keep the colour input and the material itself distinct. UVs, face attributes
    and view distance are evaluated in the calling mesh, including inside the group.
    """
    from types import SimpleNamespace
    name = f"{PREFIX}finish {key} {t.surface} v1"
    tree = bpy.data.node_groups.get(name)
    if tree is None or tree.library or not tree.nodes.get("FR finish"):
        tree = bpy.data.node_groups.new(name, "ShaderNodeTree")
        tree.interface.new_socket(name="Tint", in_out="INPUT", socket_type="NodeSocketColor")
        for label, kind in (("Colour", "Color"), ("Height", "Float"), ("Roughness", "Float")):
            tree.interface.new_socket(name=label, in_out="OUTPUT", socket_type="NodeSocket" + kind)
        writer = H(SimpleNamespace(node_tree=tree), close=True)
        writer.surface = t.surface
        inputs = writer.n("NodeGroupInput")
        values = build(writer, inputs.outputs["Tint"])
        outputs = writer.n("NodeGroupOutput")
        for i, value in enumerate(values):
            writer.put(outputs.inputs[i], value)
        outputs.name = "FR finish"
    node = t.n("ShaderNodeGroup", _node_tree=tree, Tint=lin(colour))
    return node.outputs["Colour"], node.outputs["Height"], node.outputs["Roughness"]


def _tile(t, base):
    # These are physical courses. A ridge joint across them would be a second lap.
    x, y, valid = t.three(BL.LOCAL)
    grain = t.cloud(142, 145, 1, .52, 267)
    repair = t.inside(x, y, -.0475, .0475, .025, .32)
    fresh = t.m("MULTIPLY", valid, repair)
    col = t.scale_col(base, t.rng(grain, .24, .73, .81, 1.16))
    col = t.mix(fresh, col, t.scale_col(col, 1.19))
    return col, t.m("MULTIPLY", grain, .00039), t.m("MULTIPLY_ADD", fresh, -.22, .71)


def r_ridge(t: H, lk, c, p, age):
    """Ridge tiles one over the next, with their mortar (u = along the ridge)."""
    if t.surface == "tile":
        col, h, rough = _palette(t, "ceramic", c, _tile)
        return t.bsdf(col, rough, 0, t.bump(h))
    u, _v, _ = t.uv()
    i, x = t.cells(u, p["length"])
    r, r2, r3 = t.draws(i, 0.0, 61.0)
    col = _mixed_tone(t, c, r, r2, 0.0, 0.22)
    col, soot = roof_age(t, col, age, moss=0.8)
    near = t.near(0.12)
    joint = t.rng(x, 0.0, p["joint"] / p["length"], 1.0, 0.0)
    col = t.mix(t.m("MULTIPLY", joint, 0.8), col, t.scale_col(col, 0.2))
    h = t.m("ADD", t.m("MULTIPLY", t.rng(x, 0.0, 0.16, 1.0, 0.0, smooth=True), 0.014), t.m("MULTIPLY", r3, 0.004))
    return t.bsdf(col, _rough(t, 0.64, soot), 0.0, t.bump(h, strength=near))


def r_metal(t: H, lk, c, p, age):
    """Gutters, down pipes, caps, flashings."""
    col, _dirt, rough = _patina(t, c, age)
    if t.close:
        if t.varied:
            x, y, valid = t.three(BL.LOCAL)
            tail = t.inside(x, y, -.0075, .0075, -.11, .04)
            arc = t.rng(t.m("ABSOLUTE", x), .04, .081, 1, 0)
            run = t.m("MULTIPLY", valid, t.m("MULTIPLY_ADD", tail, .45, t.m("MULTIPLY", arc, .26)))
            col = t.mix(run, col, lin(DIRT))
        return _brushed(t, col, rough, 0.6, c == BL.colour_of("zinc", lk), age)
    return t.bsdf(col, rough, 0.6, None)


# ----------------------------------------------------------------------------------------------------------------------
# walls
# ----------------------------------------------------------------------------------------------------------------------

def _bond(t: H, u, v, p):
    """A brick's cell in its bond: (cell across, course, distance to the nearest joint in m, 1 on a header)."""
    w, h = p["brick"] + p["joint"], p["course"]
    row, y = t.cells(v, h)
    odd = t.m("FLOORED_MODULO", row, 2.0)
    dy = t.m("MULTIPLY", t.m("SUBTRACT", 0.5, t.m("ABSOLUTE", t.m("SUBTRACT", y, 0.5))), h)
    if p["bond"] == "stretcher":
        ci, x = t.cells(t.m("MULTIPLY_ADD", odd, w / 2, u), w)
        dx = t.m("MULTIPLY", t.m("SUBTRACT", 0.5, t.m("ABSOLUTE", t.m("SUBTRACT", x, 0.5))), w)
        head = 0.0
    elif p["bond"] == "english":                                                    # a course of headers, one of stretchers
        size = t.m("MULTIPLY", w, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", odd, 0.5)))
        ci, x = t.cells(t.m("MULTIPLY_ADD", odd, w / 4, u), size)
        dx = t.m("MULTIPLY", t.m("SUBTRACT", 0.5, t.m("ABSOLUTE", t.m("SUBTRACT", x, 0.5))), size)
        head = odd
    else:                                                                           # Flemish: header, stretcher, header …
        ci, x = t.cells(t.m("MULTIPLY_ADD", odd, 0.75 * w, u), 1.5 * w)
        head = t.m("LESS_THAN", x, 1 / 3)
        a = t.m("MINIMUM", x, t.m("SUBTRACT", 1.0, x))
        dx = t.m("MULTIPLY", t.m("MINIMUM", a, t.m("ABSOLUTE", t.m("SUBTRACT", x, 1 / 3))), 1.5 * w)
        ci = t.m("MULTIPLY_ADD", head, 0.5, ci)
    return ci, row, t.m("MINIMUM", dx, dy), head


def _mineral(t, col, h, depth, stretch=1.0):
    """Sand, open pores and the occasional bright grain. Coarser than the subpixel dust."""
    grain = t.cloud(275.0 / stretch, 310.0, 1.0, 0.6, 201.0)
    pit = t.rng(grain, 0.27, 0.12)
    fleck = t.m("SUBTRACT", grain, pit)
    col = t.scale_col(col, t.rng(fleck, -0.5, 0.77, 0.45, 1.15))
    patch = t.rng(t.cloud(4, 6, 2, 0.61, 207), 0.26, 0.72, depth * 0.16, depth * 0.62)
    return col, t.m("MULTIPLY_ADD", fleck, patch, h)


def _arris(t, distance, age, sand=None, clay=None):
    """Irregular clay edge and local spalls. Never move the course or sample another brick's colour."""
    if sand is None:
        sand = t.cloud(210.0, 220.0, 1.0, 0.6, 202.0)
    if clay is None:
        clay = t.cloud(51.0, 67.0, 2.0, 0.65, 203.0)
    bite = t.rng(clay, 0.56, 0.76)
    chip = t.m("MULTIPLY_ADD", bite, 0.001 + 0.006 * age, t.rng(sand, 0.2, 0.8, -0.0014, 0.0014))
    return t.m("SUBTRACT", distance, chip)


def _deposits(t, col, d, age, sand):
    """Water collects in the joints. Salt dries on the shoulders, algae favour the shaded bed."""
    v = t.uv()[1]
    wet = t.m("MAXIMUM", t.rng(v, 0.04, 0.62, 1.0, 0.0), t.three(BL.DRIP)[2])
    patch = t.cloud(8.0, 10.0, 3.0, 0.68, 204.0)
    wet = t.m("MULTIPLY", wet, t.rng(patch, 0.43, 0.65))
    chalk = t.m("MULTIPLY", t.rng(d, 0.006, 0.023, 1.0, 0.0), t.rng(t.slow(), 0.48, 0.64))
    chalk = t.m("MULTIPLY", chalk, t.rng(sand, 0.39, 0.65))
    col = t.mix(t.m("MULTIPLY", wet, t.m("MULTIPLY", chalk, 0.85 * age)), col, lin((0.82, 0.80, 0.75)))
    green = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, t.sun_side()), t.rng(d, 0.005, 0.014, 1.0, 0.0))
    return t.mix(t.m("MULTIPLY", wet, t.m("MULTIPLY", green, 0.78 * age)), col, lin(ALGAE))


def _brickwork(t: H, c, p, salt=0.0, age=0.0):
    """(colour, height 0 … 1, the far fade) of clean brickwork."""
    u, v, _ = t.uv()
    ci, row, d, head = _bond(t, u, v, p)
    r, r2, r3 = t.draws(ci, row, 71.0 + salt)
    near, far = t.near(0.10), t.near(0.16)
    spk = t.cloud(60.0, 60.0, 1.0, 0.65, 15.0)
    base = lin(c)
    keep = t.m("MAXIMUM", near, 0.45)
    # a kiln's shades: most in the middle, some pale, some burnt dark, headers a little darker
    tone = t.m("ADD", t.rng(r, 0.0, 1.0, 0.86, 1.11), t.m("MULTIPLY", head, -0.06))
    tone = t.m("ADD", 1.0, t.m("MULTIPLY", t.m("SUBTRACT", tone, 1.0), keep))
    col = t.scale_col(base, tone)
    col = t.mix(t.m("MULTIPLY", t.rng(r2, 0.80, 1.0), t.m("MULTIPLY", keep, 0.60)), col,
                tuple(x * 0.45 for x in base))
    pale = tuple(min(1.0, x * 0.8 + y * 0.45) for x, y in zip(base, (0.42, 0.26, 0.14)))
    col = t.mix(t.m("MULTIPLY", t.rng(r2, 0.22, 0.0), t.m("MULTIPLY", keep, 0.45)), col, pale)
    col = t.scale_col(col, t.rng(spk, 0.3, 0.7, 0.84, 1.10))
    mortar = t.scale_col(lin(MORTAR), t.m("MULTIPLY", t.rng(t.own()[2], 0.0, 1.0, 0.62, 1.08), t.rng(spk, 0.25, 0.75, 0.8, 1.12)))
    half = p["joint"] / 2
    if t.close:
        # The same grains show in the face, broken lip and salt. Cycles evaluates every
        # input to the bump twice more for the derivatives, so keep that path short.
        sand = t.cloud(240, 260, 1, 0.6, 202)
        if age >= .7:
            # At the foot and under run-off, a few individual bricks spall.
            damp = t.m("MAXIMUM", t.rng(v, .08, .58, 1., 0.), t.three(BL.DRIP)[2])
            exposed = t.m("MULTIPLY", damp, t.rng(r3, .92 - age*.28, .96))
            chipped = _arris(t, d, age, sand, spk)
            d = t.m("MULTIPLY_ADD", exposed, t.m("SUBTRACT", chipped, d), d)
        # A separate lip and a darker bed keep the relief readable under a diffuse sky.
        flush = t.surface == "flush"
        if flush:
            half = .006
            # Close pointing still has a broken, slightly dished edge.
            d = t.m("MULTIPLY_ADD", sand, .003, t.m("SUBTRACT", d, .0015))
            mortar = t.scale_col(mortar, t.rng(sand, .28, .71, .72, 1.14))
        mortar = t.scale_col(mortar, t.rng(d, 0.0, half, .75 if flush else .57, .98 if flush else .90))
        col = t.scale_col(col, t.rng(d, half, half + 0.002, 0.65, 1.0))
    joint = t.rng(d, half * 0.7, half * 1.35, 1.0, 0.0)
    joint = t.m("ADD", t.m("MULTIPLY", joint, far), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, far), 0.22))
    col = t.mix(joint, col, mortar)
    if t.close:
        if age > 0.3:
            col = _deposits(t, col, d, age, sand)
        col = t.scale_col(col, t.rng(sand, 0.26, 0.71, 0.74, 1.18))
        lip = t.rng(d, half * 0.42, half * 1.61)
        relief = .00085 if flush else t.rng(r3, 0, 1, .0018, .0039)
        h = t.m("MULTIPLY_ADD", lip, relief, t.m("MULTIPLY", sand, .00052))
        if t.surface == "struck":
            # A weather-struck bed slopes out towards its lower lip.
            dy = t.m("FLOORED_MODULO", t.m("ADD", v, half), p["course"])
            face = t.rng(dy, 0, 2*half, 1, 0)
            slope = t.m("MULTIPLY", face, joint)
            h = t.m("MULTIPLY_ADD", slope, .0027, h)
            col = t.scale_col(col, t.m("MULTIPLY_ADD", slope, .36, 1))
        if t.varied and age >= .7:
            # One failed joint within the damp area. Use a course-specific
            # source, so fingers cannot line up down a dry wall.
            below = t.m("SUBTRACT", p["course"], t.m("FLOORED_MODULO", v, p["course"]))
            wet = t.m("MULTIPLY", exposed, t.rng(spk, .49, .69))
            tip = t.rng(below, half, t.m("MULTIPLY_ADD", wet, .022, half+.003), 1, 0)
            crust = t.m("MULTIPLY", wet, t.m("MULTIPLY", tip, t.rng(sand, .3, .61)))
            col = t.mix(crust, col, lin((.84, .81, .73)))
            h = t.m("MULTIPLY_ADD", crust, .003, h)
    else:
        h = t.m("MULTIPLY_ADD", t.m("SUBTRACT", 1.0, joint), 0.006, t.m("MULTIPLY", r3, 0.0016))
    return col, h, far


def r_brick(t: H, lk, c, p, age):
    """Brickwork in its bond, every brick a shade of its own; repaired fields and white salt on an old wall."""
    col, h, far = _brickwork(t, c, p, age=age)
    if age > 0.6:                                                                   # repairs: newer bricks in stepped fields
        u, v, _ = t.uv()
        # the field's edge follows the bricks
        us, vs = t.m("SNAP", u, p["brick"] + p["joint"]), t.m("SNAP", v, p["course"] * 2)
        if t.close:
            # Choose the patch once per *bond cell*, including a Flemish header.
            ci, row, _, head = _bond(t, u, v, p)
            w = p["brick"] + p["joint"]
            if p["bond"] == "flemish":
                us = t.m("MULTIPLY", ci, 1.5 * w)
            elif p["bond"] == "english":
                us = t.m("MULTIPLY", ci, t.m("MULTIPLY_ADD", head, -w / 2, w))
            else:
                us = t.m("MULTIPLY", ci, w)
        i, x = t.cells(us, 2.7)
        j, y = t.cells(vs, 1.9)
        q = t.draws(i, j, 73.0)
        field_ = t.m("MULTIPLY", t.m("GREATER_THAN", q[0], 1.0 - 0.10 * age),
                     t.inside(x, y, 0.12, t.m("MULTIPLY_ADD", q[1], 0.5, 0.35), 0.15, t.m("MULTIPLY_ADD", q[2], 0.5, 0.4)))
        col = t.mix(t.m("MULTIPLY", field_, 0.6), col, t.tint(col, (1.45, 1.22, 1.1)))
    col, dirt = wall_age(t, col, age, shade=0.10)
    if age > 0.3 and not t.close:
        salt = t.m("MULTIPLY", t.rng(t.slow(), 0.56, 0.70), t.rng(t.cloud(6.0, 6.0, 1.0, 0.7, 16.0), 0.45, 0.65))
        col = t.mix(t.m("MULTIPLY", salt, t.m("MULTIPLY", _worn(t, age), 0.28), clamp=True), col, lin((0.76, 0.74, 0.70)))
    return t.bsdf(col, _rough(t, 0.84, dirt, 0.1), 0.0, t.bump(h, strength=far))


def r_render(t: H, lk, c, p, age):
    """Painted render: the float's hand or a coarse grain; hair cracks, patches filled in, flakes at a run-down foot."""
    u, v, _ = t.uv()
    rough = p.get("rough", 0.0)
    near = t.near(0.02 if not rough else 0.035)
    grain = t.cloud(130.0 if rough else 24.0, 130.0 if rough else 24.0, 1.0, 0.6, 1.0)
    slow = t.slow()
    col = lin(c)
    if rough:
        col = t.scale_col(col, t.m("ADD", 0.95, t.m("MULTIPLY", t.rng(grain, 0.3, 0.7, -0.22, 0.16), near)))
    h = t.m("MULTIPLY", t.m("MULTIPLY", grain, near), p["grain"])
    if age > 0.6:
        i, x = t.cells(u, 3.7)
        j, y = t.cells(v, 2.6)
        q = t.draws(i, j, 81.0)
        wob = t.m("MULTIPLY", t.m("SUBTRACT", t.cloud(2.5, 2.5, 2.0, 0.6, 3.0), 0.5), 0.25)
        fix = t.m("MULTIPLY", t.m("GREATER_THAN", q[0], 0.90), t.inside(t.m("ADD", x, wob), t.m("ADD", y, wob), 0.2,
                  t.m("MULTIPLY_ADD", q[1], 0.4, 0.4), 0.2, t.m("MULTIPLY_ADD", q[2], 0.4, 0.4)))
        col = t.mix(t.m("MULTIPLY", fix, 0.7), col, t.tint(t.scale_col(lin(c), 0.88), (0.96, 0.98, 1.0)))
        web = t.cloud(1.1, 1.1, 3.0, 0.5, 4.0)
        crack = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", web, 0.5)), 0.0, 0.0022, 1.0, 0.0)
        crack = t.m("MULTIPLY", t.m("MULTIPLY", crack, t.near(0.01)), t.rng(slow, 0.45, 0.6))
        col = t.mix(t.m("MULTIPLY", crack, 0.75), col, lin((0.20, 0.18, 0.16)))
    col, dirt = wall_age(t, col, age, streak=1.15, bleach=0.24)
    if age > 1.0:                                                                    # the coat falls off, low on the wall
        edge = t.cloud(1.7, 1.7, 4.0, 0.62, 17.0)
        off = t.rng(t.m("SUBTRACT", edge, t.rng(v, 0.0, 2.6, 0.0, 0.16)), 0.575, 0.59)
        bare, bh, _f = _brickwork(t, (0.50, 0.29, 0.21), dict(BL._BRICK, bond="stretcher"), 9.0)
        col = t.mix(off, col, bare)
        h = t.m("ADD", t.m("MULTIPLY", h, t.m("SUBTRACT", 1.0, off)), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, off), 0.014))
        h = t.m("ADD", h, t.m("MULTIPLY", bh, off))
    if t.close:
        h = t.m("MULTIPLY", h, t.rng(slow, 0.28, 0.73, 0.32, 0.79))
        col, h = _mineral(t, col, h, p["grain"] * 0.35)
        if t.surface == "combed":
            # 6 mm comb teeth at 10 mm centres. Let each pass wander a little.
            phase = t.m("MULTIPLY_ADD", t.cloud(.9, 3, 1, .55, 262), .006, v)
            tooth = t.rng(t.m("PINGPONG", phase, .005), .0018, .0042)
            ridge = t.m("MULTIPLY", tooth, t.near(.018))
            h = t.m("MULTIPLY_ADD", ridge, .00093, h)
            col = t.scale_col(col, t.rng(ridge, 0, 1, .9, 1.04))
        elif t.surface == "dash":
            cell = t.n("ShaderNodeTexVoronoi", _voronoi_dimensions="2D",
                       Vector=t.vec(t.m("ADD", u, t.shift(255)), v), Scale=111.)
            stone = t.n("ShaderNodeSeparateColor", Color=cell.outputs["Color"]).outputs[0]
            radius = t.rng(stone, 0, 1, .27, .58)
            exposed = t.rng(cell.outputs["Distance"], .19, radius, 1, 0)
            chip = t.m("MULTIPLY", exposed, t.near(.019))
            lift = t.rng(stone, .04, .09, -.002, .0026)
            h = t.m("MULTIPLY_ADD", chip, lift, h)
            col = t.mix(chip, col, t.scale_col(col, t.rng(stone, .04, .93, .38, 1.28)))
        elif t.surface == "trowelled":
            # The curved end of the float leaves a lip on each overlapping pass.
            sweep = t.cloud(8, 5, 1, .54, 256)
            lip = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", sweep, .58)), 0, .041, 1, 0)
            skip = t.m("MULTIPLY", lip, t.rng(slow, .32, .59))
            h = t.m("MULTIPLY_ADD", skip, .002, h)
            col = t.scale_col(col, t.m("MULTIPLY_ADD", skip, -.18, 1))
    return t.bsdf(col, _rough(t, 0.80, dirt, 0.12), 0.0, t.bump(h))


def r_limewash(t: H, lk, c, p, age):
    """Coloured limewash: clouds of thick and thin, older coats and the plaster below where it wore off."""
    _u, v, _ = t.uv()
    slow = t.slow()
    wash = t.cloud(1.4, 0.8, 4.0, 0.68, 2.0)
    base = lin(c)
    col = t.scale_col(base, t.rng(wash, 0.28, 0.72, 0.74, 1.16))
    pale = tuple(x * 0.45 + y * 0.55 for x, y in zip(base, lin((0.90, 0.85, 0.75))))
    col = t.mix(t.rng(slow, 0.42, 0.66, 0.0, 0.55), col, pale)
    a = _worn(t, age)
    torn = t.m("ADD", wash, t.m("MULTIPLY", t.m("SUBTRACT", slow, 0.5), 0.8))
    lim = t.rng(v, 0.0, 3.0, 0.0, 0.06)
    gone = t.rng(t.m("SUBTRACT", t.m("ADD", torn, t.m("MULTIPLY", a, 0.15)), lim), 0.685, 0.71)
    old = t.scale_col(lin((0.70, 0.64, 0.55)), t.rng(wash, 0.3, 0.7, 0.85, 1.1))
    col = t.mix(t.m("MULTIPLY", gone, 0.85), col, old)
    col, dirt = wall_age(t, col, age, streak=1.2, bleach=0.2)
    if t.close:
        # A thin coat follows the float marks. Keep the wash and fine lime grains
        # in colour, outside the two extra evaluations Cycles needs for a bump.
        grit = t.cloud(265, 290, 0, 0.5, 201)
        col = t.scale_col(col, t.rng(grit, 0.23, 0.74, 0.83, 1.13))
        h = t.m("MULTIPLY", t.cloud(16, 20, 0, 0.6, 3.0), 0.0026)
        if t.surface == "laps":
            drift = t.m("MULTIPLY_ADD", wash, .035, v)
            lap = t.rng(t.m("PINGPONG", drift, .09), 0, .028, 1, 0)
            fibre = t.cloud(3, 270, 1, .54, 257)
            col = t.mix(t.m("MULTIPLY", lap, t.rng(fibre, .25, .75, .12, .48)), col, pale)
            h = t.m("MULTIPLY_ADD", lap, .0007, h)
    else:
        grain = t.cloud(14.0, 14.0, 1.0, 0.6, 3.0)
        h = t.m("MULTIPLY", grain, 0.0035)
    return t.bsdf(col, _rough(t, 0.90, dirt, 0.08), 0.0, t.bump(h, strength=t.near(0.05)))


def r_rubble(t: H, lk, c, p, age):
    """Field stones of every size in wide mortar."""
    u, v, _ = t.uv()
    s = 1.0 / p["stone"]
    wob = t.cloud(5.0, 5.0, 1.0, 0.6, 1.0)
    at = t.vec(t.m("ADD", t.m("MULTIPLY_ADD", t.number, 211.0, t.m("MULTIPLY", u, s * 0.8)), t.m("MULTIPLY", wob, 0.7)),
               t.m("MULTIPLY", v, s * 1.35), 0.0)
    cell = t.n("ShaderNodeTexVoronoi", _feature="F1", _voronoi_dimensions="2D", Vector=at, Scale=1.0, Randomness=0.9)
    edge = t.n("ShaderNodeTexVoronoi", _feature="DISTANCE_TO_EDGE", _voronoi_dimensions="2D", Vector=at, Scale=1.0, Randomness=0.9)
    r = t.n("ShaderNodeSeparateColor", Color=cell.outputs["Color"])
    near = t.near(0.22)
    keep = t.m("MAXIMUM", near, 0.45)
    face = t.cloud(22.0, 30.0, 1.0, 0.65, 2.0)
    col = t.scale_col(lin(c), t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(r.outputs[0], 0.0, 1.0, -0.38, 0.26), keep)))
    col = t.mix(t.m("MULTIPLY", t.m("GREATER_THAN", r.outputs[1], 0.78), 0.35), col, lin((0.50, 0.42, 0.35)))
    col = t.scale_col(col, t.rng(face, 0.3, 0.7, 0.78, 1.14))
    d = edge.outputs["Distance"]
    if t.close:
        # Separate warm and cool blocks. Keep a light bed visible between their shoulders.
        cool = t.rng(r.outputs[2], 0.25, 0.85, 0.0, 0.62)
        col = t.mix(cool, col, t.tint(col, (0.62, 0.75, 0.97)))
        d = t.m("MULTIPLY_ADD", t.m("SUBTRACT", face, 0.5), 0.068, d)
        col = t.scale_col(col, t.rng(d, 0.05, 0.095, 0.78, 1.0))
    joint = t.rng(d, 0.03, 0.085, 1.0, 0.0, smooth=True)
    joint = t.m("ADD", t.m("MULTIPLY", joint, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.25))
    col = t.mix(joint, col, t.scale_col(lin((0.66, 0.61, 0.52)), t.rng(face, 0.3, 0.7, 0.75, 1.1)))
    col, dirt = wall_age(t, col, age, bleach=0.18)
    if t.close:
        shoulder = t.rng(d, 0.03, 0.14, 0.0, 1.0, smooth=True)
        h = t.m("MULTIPLY_ADD", shoulder, 0.0058, t.m("MULTIPLY", face, 0.005))
        col, h = _mineral(t, col, h, 0.0016, 1.6)
        if t.surface == "tooled":
            col, h = _tooled(t, col, h, u, v, shoulder)
    else:
        h = t.m("ADD", t.m("MULTIPLY", t.rng(d, 0.02, 0.30, 0.0, 1.0, smooth=True), 0.030), t.m("MULTIPLY", face, 0.010))
    return t.bsdf(col, _rough(t, 0.86, dirt, 0.1), 0.0, t.bump(h, strength=near))


def r_ashlar(t: H, lk, c, p, age):
    """Squared blocks: courses of two heights, blocks of unequal length, thin joints, a sawn or tooled face."""
    u, v, _ = t.uv()
    hh = p["course"]
    pair, y2 = t.cells(v, hh * 2)
    split = t.m("MULTIPLY_ADD", t.draws(pair, 0.0, 91.0)[0], 0.16, 0.42)            # two courses share 2 x the height
    upper = t.m("GREATER_THAN", y2, split)
    row = t.m("MULTIPLY_ADD", pair, 2.0, upper)
    dy = t.m("MINIMUM", t.m("ABSOLUTE", t.m("SUBTRACT", y2, split)), t.m("MINIMUM", y2, t.m("SUBTRACT", 1.0, y2)))
    dy = t.m("MULTIPLY", dy, hh * 2)
    q = t.draws(row, 1.0, 92.0)
    size = t.m("MULTIPLY", p["block"], t.rng(q[0], 0.0, 1.0, 0.82, 1.25))
    ci, x = t.cells(t.m("MULTIPLY_ADD", q[1], p["block"], u), size)
    cut = t.m("MULTIPLY_ADD", t.draws(ci, row, 93.0)[0], 0.3, 0.35)                 # … and two blocks 2 x the length
    dx = t.m("MULTIPLY", t.m("MINIMUM", x, t.m("SUBTRACT", 1.0, x)), size)
    dx = t.m("MINIMUM", dx, t.m("ADD", t.m("MULTIPLY", t.m("ABSOLUTE", t.m("SUBTRACT", x, cut)), size),
                                t.m("MULTIPLY", t.m("LESS_THAN", t.draws(ci, row, 95.0)[0], 0.55), 9.0)))
    right = t.m("GREATER_THAN", x, cut)
    if t.close:
        right = t.m("MULTIPLY", right, t.m("GREATER_THAN", t.draws(ci, row, 95.0)[0], 0.55))
    r, r2, _r3 = t.draws(t.m("ADD", ci, t.m("MULTIPLY", right, 0.5)), row, 94.0)
    near = t.near(0.18)
    face = t.cloud(6.0, 34.0, 2.0, 0.62, 2.0)
    col = t.scale_col(lin(c), t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(r, 0.0, 1.0, -0.15, 0.10), t.m("MAXIMUM", near, 0.5))))
    col = t.scale_col(col, t.rng(face, 0.3, 0.7, 0.90, 1.06))
    j = p["joint"] / 2
    dist = t.m("MINIMUM", dx, dy)
    if t.close:
        dist = _arris(t, dist, age * 0.55)
    joint = t.m("MULTIPLY", t.rng(dist, j, j + 0.004, 1.0, 0.0), near)
    col = t.mix(t.m("MULTIPLY", joint, 0.55), col, t.scale_col(lin(c), 0.42))
    col, dirt = wall_age(t, col, age, bleach=0.15, streak=1.2)
    h = t.m("MULTIPLY", joint, -0.005)
    if t.close:
        col, h = _mineral(t, col, h, 0.0013, 2.2)
        if t.surface == "tooled":
            col, h = _tooled(t, col, h, u, v, t.m("SUBTRACT", 1, joint))
    return t.bsdf(col, _rough(t, t.rng(r2, 0.0, 1.0, 0.68, 0.84), dirt, 0.1), 0.0, t.bump(h, strength=near))


def _grain(t: H, along, across, r, salt=0.0, fine=46.0):
    return t.flat_noise(t.m("ADD", t.m("MULTIPLY_ADD", along, 1.2, t.m("MULTIPLY", r, 57.0)), t.shift(salt)),
                        t.m("MULTIPLY_ADD", across, fine, t.m("MULTIPLY", r, 91.0)), 2.0, 0.62)


def _wood(t: H, c, along, across, r, age, salt=0.0, silver=0.6):
    """Stained or oiled wood: grain, a tone per piece, silver where sun and rain come."""
    g = _grain(t, along, across, r, salt)
    near = t.m("MAXIMUM", t.near(0.05), 0.35)
    col = t.scale_col(lin(c), t.rng(r, 0.0, 1.0, 0.82, 1.14))
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(g, 0.3, 0.7, -0.30, 0.16), near)))
    f = t.m("MULTIPLY", t.rng(t.sun_side(), 0.0, 1.0, 0.45, 1.0), t.rng(t.m("ADD", g, t.m("MULTIPLY", r, 0.2)), 0.35, 0.75, 0.3, 1.0))
    col = t.mix(t.m("MULTIPLY", f, silver * min(age, 1.0) ** 1.5), col, t.scale_col(lin(SILVER), t.rng(g, 0.3, 0.7, 0.7, 1.1)))
    return col, g


def r_boards(t: H, lk, c, p, age):
    """Boards, upright with open joints or lying one over the next; every board its own tone, butts at uneven places."""
    u, v, _ = t.uv()
    along, across = (v, u) if p.get("upright") else (u, v)
    i, y = t.cells(across, p["board"])
    k = t.draws(i, 0.0, 101.0)
    j, x = t.cells(t.m("MULTIPLY_ADD", k[0], p["length"], along), p["length"])
    r = t.draws(i, j, 102.0)
    col, _g = _wood(t, c, along, across, r[0], age, 1.0)
    near = t.near(p["board"] * 0.6)
    butt = t.rng(t.m("MULTIPLY", x, p["length"]), 0.002, 0.005, 1.0, 0.0)
    lap = p.get("lap", 0.0)
    if lap:                                                                          # the board above throws its shadow
        dark = t.m("MAXIMUM", t.rng(y, 0.90, 0.985, 0.0, 0.85), t.m("MULTIPLY", butt, 0.7))
        rel = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, y), lap)
    else:
        d = t.m("MULTIPLY", t.m("MINIMUM", y, t.m("SUBTRACT", 1.0, y)), p["board"])
        dark = t.m("MAXIMUM", t.rng(d, p["gap"] / 2, p["gap"] / 2 + 0.003, 0.92, 0.0), t.m("MULTIPLY", butt, 0.7))
        rel = t.m("MULTIPLY", t.rng(d, p["gap"] / 2, p["gap"] / 2 + 0.004), 0.012)
    col, dirt = wall_age(t, col, age * 0.8, bleach=0.2)
    dark = t.m("ADD", t.m("MULTIPLY", dark, near), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.08))
    col = t.mix(dark, col, t.scale_col(col, 0.12))
    cup = t.m("MULTIPLY", t.m("SUBTRACT", r[1], 0.5), 0.004 * (0.4 + age))
    h = t.m("ADD", rel, cup)
    if t.close:
        # Saw marks run with each board. Water darkens both cut ends at a butt.
        fibres = _grain(t, along, across, r[0], 218.0, 378.0)
        col = t.scale_col(col, t.rng(fibres, 0.3, 0.7, 0.78, 1.12))
        dist = t.m("MULTIPLY", _from_edge(t, x, 1.0), p["length"])
        end = t.m("MULTIPLY", t.rng(dist, 0.0, 0.026, 1.0, 0.0), t.rng(fibres, 0.32, 0.68))
        col = t.mix(t.m("MULTIPLY", end, 0.48 * age), col, t.scale_col(col, 0.23))
        h = t.m("MULTIPLY_ADD", fibres, 0.00055, h)
    return t.bsdf(col, _rough(t, 0.66, dirt, 0.2), 0.0, t.bump(h, strength=near))


def r_wood_piece(t: H, lk, c, p, age):
    """A beam or a board of its own (u = along it): hewn, checked, silver on the sun's side."""
    u, v, _ = t.uv()
    r = t.three(BL.HOUSE)[2]
    col, g = _wood(t, c, u, v, r, age, 2.0, silver=0.45)
    split = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", g, 0.5)), 0.0, 0.012, 0.6 * min(age, 1.0), 0.0)
    col = t.mix(t.m("MULTIPLY", split, t.near(0.02)), col, t.scale_col(col, 0.2))
    hew = t.m("MULTIPLY", t.cloud(3.5, 14.0, 1.0, 0.6, 5.0), 0.009)
    if t.close:
        rings = _rings(t, t.three(BL.SECTION)[2], g)
        col = t.scale_col(col, t.m("SUBTRACT", 1, rings))
        if t.varied:
            # One small plugged knot inside a short rectangular scarf, clear of the end grain.
            x, y, _ = t.three(BL.LOCAL)
            w, h, end = t.three(BL.SECTION)
            a = t.m("SUBTRACT", x, t.m("MULTIPLY", w, .46))
            b = t.m("SUBTRACT", y, t.m("MULTIPLY", h, .55))
            along, across = t.m("ABSOLUTE", a), t.m("ABSOLUTE", b)
            splice = t.inside(along, across, -.001, .04, -.001, .021)
            fit = t.m("MULTIPLY", t.m("GREATER_THAN", w, .16), t.m("GREATER_THAN", h, .052))
            repair = t.m("MULTIPLY", fit, t.m("LESS_THAN", t.draws(r, t.attr(BL.MEMBER).outputs['Fac'], 264)[0], .32))
            splice = t.m("MULTIPLY", splice, t.m("MULTIPLY", repair, t.m("SUBTRACT", 1, end)))
            radius = t.m("MULTIPLY_ADD", a, a, t.m("MULTIPLY", b, b))
            knot = t.rng(t.m("MULTIPLY", radius, t.rng(g, .2, .8, .72, 1.24)), .00018, .00026, 1, 0)
            plug = t.rng(knot, 0, 1, 1.09, .54)
            col = t.mix(splice, col, t.scale_col(col, plug))
            hew = t.m("MULTIPLY_ADD", splice, .00055, hew)
        hew = t.m("MULTIPLY_ADD", rings, -0.0008, hew)
    return t.bsdf(col, 0.74, 0.0, t.bump(hew))


def r_half_timber(t: H, lk, c, p, age):
    """A half-timbered wall drawn flat: posts, rails at the floors and half way, braces in some fields."""
    u, v, _ = t.uv()
    b, s, w = p["bay"], p["storey"], p["post"]
    j, y = t.cells(v, s)
    i, x = t.cells(u, b)
    r = t.draws(i, j, 111.0)
    dx = t.m("MULTIPLY", t.m("MINIMUM", x, t.m("SUBTRACT", 1.0, x)), b)
    ym = t.m("MULTIPLY", y, s)
    rail = t.m("MINIMUM", t.m("MULTIPLY", t.m("MINIMUM", y, t.m("SUBTRACT", 1.0, y)), s), t.m("ABSOLUTE", t.m("SUBTRACT", ym, s * 0.46)))
    flip = t.m("ABSOLUTE", t.m("SUBTRACT", x, t.m("GREATER_THAN", r[1], 0.5)))
    brace = t.m("MULTIPLY", t.m("ABSOLUTE", t.m("SUBTRACT", ym, t.m("MULTIPLY", flip, s))), b / (b * b + s * s) ** 0.5)
    brace = t.m("ADD", brace, t.m("MULTIPLY", t.m("LESS_THAN", r[0], 0.68), 9.0))
    wob = t.m("MULTIPLY", t.m("SUBTRACT", t.cloud(3.0, 3.0, 1.0, 0.6, 6.0), 0.5), 0.05)
    d = t.m("ADD", t.m("MINIMUM", t.m("MINIMUM", dx, rail), brace), wob)
    wood = t.rng(d, w / 2 - 0.004, w / 2 + 0.004, 1.0, 0.0)
    post = t.m("LESS_THAN", dx, w / 2)
    along = t.m("ADD", t.m("MULTIPLY", post, v), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, post), u))
    across = t.m("ADD", t.m("MULTIPLY", post, u), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, post), v))
    oak, _g = _wood(t, (0.24, 0.18, 0.14), along, across, r[2], age, 3.0, silver=0.3)
    plaster = t.scale_col(lin(c), t.rng(t.cloud(2.0, 2.0, 1.0, 0.6, 2.0), 0.3, 0.7, 0.90, 1.05))
    col = t.mix(wood, plaster, oak)
    gap = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", d, w / 2)), 0.0, 0.010, 0.7, 0.0), t.near(0.03))
    col = t.mix(gap, col, lin((0.12, 0.10, 0.08)))
    col, dirt = wall_age(t, col, age, bleach=0.15)
    h = t.m("MULTIPLY", wood, 0.012)
    return t.bsdf(col, _rough(t, 0.80, dirt, 0.1), 0.0, t.bump(h))


def _tooled(t, col, h, x, y, face):
    """Pecked high spots and short mineral veins, never another course of joints."""
    pits = t.cloud(238, 210, 0, .5, 258, x, y)
    cuts = t.m("MULTIPLY", t.rng(pits, .49, .72), face)
    h = t.m("MULTIPLY_ADD", cuts, -.0021, h)
    vein = t.cloud(3.2, 13, 2, .5, 259, x, y)
    line = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", vein, .54)), 0, .028, .23, 0)
    col = t.mix(t.m("MULTIPLY", face, line), col, lin((.72, .62, .46)))
    return t.scale_col(col, t.m("MULTIPLY_ADD", cuts, -.28, 1)), h


def r_cast(t: H, lk, c, p, age):
    """Stone or concrete in one piece: sills, steps, copings, plinths, lintels."""
    if t.close and t.varied and t.surface:
        col, h, rough = _palette(t, f"{lk.id} {age}", c, lambda g, base: _cast(g, base, p, age))
    else:
        col, h, rough = _cast(t, lin(c), p, age)
    return t.bsdf(col, rough, 0.0, t.bump(h, strength=t.near(0.05)))


def _cast(t, base, p, age):
    n = t.cloud(7.0, 7.0, 2.0, 0.65, 2.0)
    col = t.scale_col(base, t.rng(n, 0.3, 0.7, 0.84, 1.10))
    if t.close:
        if t.surface == "sill":
            # Honed stone. No dark aggregate on the polished surface.
            h = t.m("MULTIPLY", t.cloud(12, 185, 1, .6, 39), .00018)
        elif t.surface == "step":
            grain = t.cloud(105, 118, 2, .5, 37)
            h = t.m("MULTIPLY", grain, .0008)
            col = t.scale_col(col, t.rng(grain, .24, .75, .88, 1.07))
        else:
            col, h = _mineral(t, col, 0., .0011, 1.25 if p.get("concrete") else 2.4)
            if t.surface == "tooled":
                x, y, _ = t.three(BL.LOCAL)
                col, h = _tooled(t, col, h, x, y, t.three(BL.SECTION)[2])
            elif t.surface == "formwork":
                u, v, _ = t.uv()
                board, _ = t.cells(v, .14)
                seam = t.rng(t.m("PINGPONG", v, .07), .0005, .0025, 1, 0)
                offset = t.m("MULTIPLY_ADD", board, 1.83, u)
                fibres = t.cloud(3, 166, 1, .55, 260, offset, v)
                h = t.m("MULTIPLY_ADD", fibres, .0014, t.m("MULTIPLY_ADD", seam, .002, h))
                col = t.scale_col(col, t.rng(fibres, .26, .71, .8, 1.14))
    else:
        pores = t.cloud(70.0, 70.0, 0.0, 0.6, 3.0)
        col = t.mix(t.m("MULTIPLY", t.rng(pores, 0.66, 0.74), 0.35), col, t.scale_col(base, 0.4))
        h = t.m("MULTIPLY", t.rng(pores, 0.55, 0.74), -0.002 if p.get("concrete") else -0.001)
    col, dirt = wall_age(t, col, age, bleach=0.1, shade=0.06)
    return col, h, _rough(t, 0.74, dirt, 0.12)


# ----------------------------------------------------------------------------------------------------------------------
# frames, doors, shutters
# ----------------------------------------------------------------------------------------------------------------------

def _member(t):
    x, y, z = t.three(BL.LOCAL)
    w, h, end = t.three(BL.SECTION)
    d = t.m("MINIMUM", _from_edge(t, x, w), _from_edge(t, y, h))
    # A caller supplying only the old attributes must not get an entirely bare face.
    valid = t.m("GREATER_THAN", t.m("MINIMUM", w, h), 0.0001)
    rim = t.m("MULTIPLY", valid, t.rng(d, 0.0004, 0.006, 1.0, 0.0))
    # A horizontal glazing bar is not a whole window foot. Restrict its weathering to its top.
    foot = t.m("MULTIPLY", valid, t.rng(t.m("ABSOLUTE", z) if t.varied else z, 0.0, 0.072, 1.0, 0.0))
    top = t.rng(t.split(t.geo().outputs["Normal"])[2], 0.1, 0.9)
    wet = t.m("MAXIMUM", foot, top)
    if not t.varied:
        return rim, wet, end
    # Negative codes identify door panels registered to a handle.
    return t.m("MULTIPLY", rim, t.m("GREATER_THAN", end, -.5)), wet, t.m("MODULO", t.m("MAXIMUM", end, 0), 2)


def _rings(t, end, grain):
    """Saw cuts expose nested annual rings. Vary heart position and latewood width by piece."""
    x, y, _ = t.three(BL.LOCAL)
    a, b, c = t.draws(t.three(BL.HOUSE)[2], 0.0, 209.0)
    dx = t.m("SUBTRACT", x, t.rng(a, 0, 1, -0.02, 0.08))
    dy = t.m("SUBTRACT", y, t.rng(b, 0, 1, -0.04, 0.06))
    r = t.m("SQRT", t.m("MULTIPLY_ADD", dx, dx, t.m("MULTIPLY", dy, dy)))
    # Slow and fast years. Perturb the radius once across an entire growth band.
    growth = t.flat_noise(t.m("MULTIPLY", r, 46), a, 1, 0.45)
    phase = t.m("MULTIPLY_ADD", r, t.rng(c, 0, 1, 185, 285), grain)
    drift = t.flat_noise(t.m("MULTIPLY", dx, 9), t.m("MULTIPLY", dy, 13), 1.0, 0.48)
    phase = t.m("MULTIPLY_ADD", growth, 2.7, phase)
    phase = t.m("MULTIPLY_ADD", drift, 3.1, phase)
    rings = t.m("SINE", t.m("MULTIPLY", phase, 6.283185))
    return t.m("MULTIPLY", end, t.rng(rings, -0.3, 0.92, 0.10, 0.55))


def _coat(t, base, age, grain, salt, low):
    rim, wet, end = _member(t)
    if low is not None:
        wet = t.m("MAXIMUM", wet, t.rng(low, 0, 0.095, 1, 0))
    seed = t.three(BL.HOUSE)[2]
    # The drawing repeats local UVs on each louvre of the same shutter.
    member = t.attr(BL.MEMBER).outputs["Fac"]
    u = t.m("MULTIPLY_ADD", member, 3.298, t.uv()[0])
    film = t.cloud(7, 6, 2, 0.6, 8 + salt, u)
    repair = t.rng(t.draws(seed, member, 211.0)[0], 0.85, 0.91, 1, 0.16)
    # A whole replaced leaf retains its grain and has a fresh coat.
    if t.varied:
        repair = t.m("MULTIPLY", repair, t.rng(t.three(BL.SECTION)[2], 1, 2, 1, .12))
    a = t.m("MULTIPLY", _worn(t, age), repair)
    col = _bleach(t, base, a, 0.64)
    brush = t.cloud(9, 420, 1.0, 0.55, 222.0)
    height = t.m("MULTIPLY", brush, 0.00014)
    rough = t.rng(brush, 0.25, 0.75, 0.24 + 0.14 * age, 0.36 + 0.2 * age)
    if age < 0.3:
        return col, height, rough
    stain = t.m("MULTIPLY", wet, t.rng(t.sun_side(), 0, 1, 0.52, 0.19))
    stain = t.m("MULTIPLY", stain, t.rng(film, 0.29, 0.64))
    col = t.mix(t.m("MULTIPLY", stain, a), col, lin(DIRT))
    # Fine, broken wear at a real edge or on a sill. A protected panel cannot flake in its middle.
    stress = t.m("MAXIMUM", rim, t.m("MULTIPLY", wet, 0.74))
    # Some stretches keep their coat even at an edge. Failure spreads along the grain.
    patch = t.rng(film, 0.43, 0.62, 0.18, 1.0)
    stress = t.m("MULTIPLY", stress, t.m("MULTIPLY", patch, a))
    flakes = t.cloud(96, 142, 2.0, 0.68, 210.0, u)
    loss = t.m("MULTIPLY_ADD", stress, 0.55, t.m("MULTIPLY", flakes, 0.65))
    loss = t.m("MULTIPLY_ADD", grain, 0.15, loss)
    primer = t.m("MULTIPLY", t.rng(loss, 0.55, 0.69), t.rng(stress, 0.07, 0.25))
    col = t.mix(primer, col, lin((0.63, 0.60, 0.52)))
    if age > 0.6:
        bare = t.m("MULTIPLY", t.rng(loss, 0.66, 0.73), t.rng(stress, 0.08, 0.27))
        wood = t.scale_col(lin((0.48, 0.35, 0.24)), t.rng(grain, 0.28, 0.71, 0.45, 1.25))
        col = t.mix(bare, col, t.scale_col(wood, t.m("SUBTRACT", 1, _rings(t, end, flakes))))
        height = t.m("MULTIPLY_ADD", bare, -0.00045, height)
    if t.varied and salt in (0, 2, 3):
        # Putty scraped back beside glazing and abrasion about a real handle.
        x, y, _ = t.three(BL.LOCAL)
        w, h, end = t.three(BL.SECTION)
        narrow = t.m("MINIMUM", w, h)
        long = t.m("MAXIMUM", w, h)
        edge = t.m("MINIMUM", _from_edge(t, x, w), _from_edge(t, y, h))
        strip = t.m("MULTIPLY", t.inside(narrow, long, .036, .107, .24, 4.), t.m("GREATER_THAN", end, -.5))
        scrape = t.m("MULTIPLY", strip, t.rng(edge, .017, .022, 1, 0))
        scrape = t.m("MULTIPLY", scrape, t.rng(brush, .46, .71, 0, .39))
        col = t.mix(t.m("MULTIPLY", a, scrape), col, lin((.72, .68, .59)))
        dist = t.m("SQRT", t.m("MULTIPLY_ADD", x, x, t.m("MULTIPLY", y, y)))
        arc = t.m("MULTIPLY", t.rng(dist, .046, .063), t.rng(dist, .063, .083, 1, 0))
        rub = t.m("MULTIPLY", t.m("LESS_THAN", end, 0), t.rng(y, -.021, .023))
        rub = t.m("MULTIPLY", t.m("MULTIPLY", rub, arc), t.rng(brush, .36, .69, .03, .81))
        rub = t.m("MULTIPLY", rub, t.rng(flakes, .31, .65, .34, 1))
        col = t.mix(t.m("MULTIPLY", rub, a), col, lin((.55, .4, .26)))
        rough = t.m("MULTIPLY_ADD", rub, -.18, rough)
    return col, height, t.m("MULTIPLY_ADD", primer, 0.28, rough)


def _paint(t: H, c, age, along, across, salt=0.0, low=None):
    """Paint on wood: (colour, height, roughness). Old paint pales, crazes and falls off, first at the foot."""
    r = t.three(BL.HOUSE)[2]
    g = _grain(t, along, across, r, salt, 60.0)
    if t.close:
        return _coat(t, lin(c), age, g, salt, low)
    a = _worn(t, age)
    col = _bleach(t, t.scale_col(lin(c), t.rng(r, 0.0, 1.0, 0.94, 1.05)), a, 0.32)
    film = t.cloud(6.0, 6.0, 2.0, 0.65, 8.0 + salt)
    col = t.mix(t.m("MULTIPLY", t.rng(film, 0.35, 0.7), t.m("MULTIPLY", a, 0.22), clamp=True), col, lin(DIRT))
    h = 0.0
    if age > 0.6:
        lim = 0.80 - 0.16 * age
        if low is not None:
            lim = t.m("ADD", lim, t.rng(low, 0.0, 0.7, -0.07, 0.03))
        off = t.rng(t.m("SUBTRACT", t.m("MULTIPLY_ADD", g, 0.45, t.m("MULTIPLY", film, 0.62)), lim), -0.012, 0.008)
        bare = t.scale_col(lin((0.52, 0.47, 0.40)), t.rng(g, 0.3, 0.7, 0.65, 1.15))
        col = t.mix(off, col, bare)
        h = t.m("MULTIPLY", off, -0.0007)
        return col, h, t.rng(off, 0.0, 1.0, 0.42, 0.85)
    return col, h, t.rng(film, 0.3, 0.7, 0.26 + 0.2 * age, 0.36 + 0.3 * age)


def r_painted_wood(t: H, lk, c, p, age):
    if t.close and t.varied:
        def finish(g, base):
            u, v, _ = g.uv()
            grain = _grain(g, u, v, g.three(BL.HOUSE)[2], 0, 60.)
            return _coat(g, base, age, grain, 0, None)

        col, h, rough = _palette(t, f"paint {age}", c, finish)
    else:
        u, v, _ = t.uv()
        col, h, rough = _paint(t, c, age, u, v)
    return t.bsdf(col, rough, 0.0, t.bump(h) if t.close or age > 0.6 else None)


def r_plastic(t: H, lk, c, p, age):
    """Smooth plastic: gloss when new, then a yellow, dull film."""
    a = _worn(t, age)
    film = t.cloud(5.0, 5.0, 2.0, 0.6, 8.0)
    col = t.mix(t.m("MULTIPLY", a, 0.20, clamp=True), lin(c), t.tint(lin(c), (0.97, 0.90, 0.72)))
    col = t.mix(t.m("MULTIPLY", t.rng(film, 0.4, 0.7), t.m("MULTIPLY", a, 0.3), clamp=True), col, lin(DIRT))
    rough = t.rng(film, .3, .7, .20 + .2 * age, .28 + .3 * age)
    if t.close:
        lines = t.cloud(8, 950, 1, .52, 261)
        cluster = t.m("MULTIPLY", t.rng(film, .52, .66), t.rng(lines, .54, .7))
        scratch = t.m("MULTIPLY", cluster, t.m("MULTIPLY", a, t.near(.007)))
        return t.bsdf(col, t.m("MULTIPLY_ADD", scratch, .32, rough), 0, t.bump(t.m("MULTIPLY", scratch, -.00018)))
    return t.bsdf(col, rough, 0.0)


def r_steel(t: H, lk, c, p, age):
    """Painted steel; rust breaks through an old coat."""
    a = _worn(t, age)
    n = t.cloud(8.0, 8.0, 2.0, 0.68, 8.0)
    col = _bleach(t, lin(c), a, 0.2)
    rust = t.rng(t.m("ADD", n, t.m("MULTIPLY", a, 0.12)), 0.69, 0.74) if age > 0.6 else 0.0
    if t.close:
        rim, wet, _ = _member(t)
        rust = t.m("MULTIPLY", t.m("MAXIMUM", rim, wet), t.rng(t.cloud(47, 42, 2, 0.68, 208), 0.43, 0.66)) if age > 0.6 else 0
        col = t.scale_col(col, t.rng(n, .3, .7, .87, 1.08))
        if t.varied:
            contact = t.three(BL.LOCAL)[2]
            rub = t.rng(contact, -.022, -.001, 0, 1)  # negative only on touched fittings
            rub = t.m("MULTIPLY", rub, t.m("LESS_THAN", contact, 0))
            rust = t.m("MULTIPLY", rust, t.m("SUBTRACT", 1, rub))
            col = t.mix(rub, col, t.scale_col(col, 1.6))
            if c == BL.colour_of(BL.BRASS, lk):
                rust = 0  # brass furniture shares the steel slot
    col = t.mix(rust, col, t.scale_col(lin((0.42, 0.22, 0.12)), t.rng(n, 0.55, 0.8, 1.2, 0.6)))
    gloss = t.m("MULTIPLY_ADD", rub, -.21, .36) if t.close and t.varied else .36
    return t.bsdf(col, t.m("MULTIPLY_ADD", rust, .45, gloss), Metallic=rub if t.close and t.varied else 0.)


def r_alu(t: H, lk, c, p, age):
    film = t.cloud(4.0, 4.0, 2.0, 0.6, 8.0)
    a = _worn(t, age)
    col = t.mix(t.m("MULTIPLY", t.rng(film, 0.4, 0.7), t.m("MULTIPLY", a, 0.25), clamp=True), lin(c), lin(DIRT))
    bare = c == BL.colour_of("silver", lk) or c == BL.colour_of("bronze", lk)
    if t.close:
        return _brushed(t, col, t.rng(film, 0.3, 0.7, 0.28, 0.38 + 0.19 * age), 0.75 if bare else 0)
    return t.bsdf(col, t.rng(film, 0.3, 0.7, 0.30, 0.40 + 0.15 * age), 0.75 if bare else 0.0)


def _leaf(t: H):
    """(x, y, width, height) in a leaf: a door, a shutter."""
    x, y, _ = t.three(BL.PANE)
    w, h, _n = t.three(BL.WINDOW)
    return x, y, w, h


def _from_edge(t: H, q, size):
    return t.m("MINIMUM", q, t.m("SUBTRACT", size, q))


def r_louvre(t: H, lk, c, p, age):
    """A louvred shutter: stiles and rails round slats that lean, a rail half way."""
    x, y, w, h = _leaf(t)
    frame = t.m("MINIMUM", t.m("SUBTRACT", _from_edge(t, x, w), p["stile"]), t.m("SUBTRACT", _from_edge(t, y, h), p["rail"]))
    mid = t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", y, t.m("MULTIPLY", h, 0.45))), p["rail"] / 2)
    field_ = t.rng(t.m("MINIMUM", frame, mid), 0.0, 0.002)
    _i, s = t.cells(y, p["slat"])
    col, ph, rough = _paint(t, c, age, x, y, 1.0, low=y)
    near = t.near(p["slat"])
    dark = t.m("MULTIPLY", field_, t.m("ADD", t.m("MULTIPLY", t.rng(s, 0.45, 0.95, 0.12, 0.92), near),
                                       t.m("MULTIPLY", t.m("SUBTRACT", 1.0, near), 0.30)))
    col = t.mix(dark, col, t.scale_col(col, 0.10))
    slat = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, s), 0.009)
    hh = t.m("MULTIPLY", field_, t.m("SUBTRACT", slat, 0.014))
    return t.bsdf(col, t.m("MAXIMUM", rough, t.m("MULTIPLY", field_, 0.62)), 0.0, t.bump(t.m("ADD", hh, ph), strength=near))


def r_board_leaf(t: H, lk, c, p, age):
    """A leaf of upright boards; a shutter has two ledges."""
    x, y, w, h = _leaf(t)
    i, s = t.cells(x, p["board"])
    r = t.draws(i, 0.0, 121.0)
    col, ph, rough = _paint(t, c, age, y, x, 2.0, low=y)
    col = t.scale_col(col, t.rng(r[0], 0.0, 1.0, 0.90, 1.07))
    d = t.m("MULTIPLY", t.m("MINIMUM", s, t.m("SUBTRACT", 1.0, s)), p["board"])
    gap = t.rng(d, p["gap"] / 2, p["gap"] / 2 + 0.002, 1.0, 0.0)
    hh = t.m("MULTIPLY", gap, -0.008)
    if p.get("ledge"):
        q = t.m("ABSOLUTE", t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", y, t.m("MULTIPLY", h, 0.5))), t.m("MULTIPLY", h, 0.31)))
        ledge = t.rng(q, p["ledge"] / 2, p["ledge"] / 2 + 0.002, 1.0, 0.0)
        gap = t.m("MULTIPLY", gap, t.m("SUBTRACT", 1.0, ledge))
        hh = t.m("ADD", t.m("MULTIPLY", hh, t.m("SUBTRACT", 1.0, ledge)), t.m("MULTIPLY", ledge, 0.02))
        rim = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", q, p["ledge"] / 2 + 0.005)), 0.0, 0.006, 1.0, 0.0), 0.5)
        gap = t.m("MAXIMUM", gap, rim)
    col = t.mix(t.m("MULTIPLY", gap, 0.85), col, t.scale_col(col, 0.12))
    return t.bsdf(col, rough, 0.0, t.bump(t.m("ADD", hh, ph)))


def r_door_panel(t: H, lk, c, p, age):
    """A framed door: panels set back between stiles and rails, two across."""
    x, y, w, h = _leaf(t)
    st = p["stile"]
    _i, qx = t.cells(t.m("DIVIDE", t.m("SUBTRACT", x, st * 0.5), t.m("SUBTRACT", w, st)), 0.5)
    _j, qy = t.cells(t.m("DIVIDE", t.m("SUBTRACT", y, st * 0.5), t.m("SUBTRACT", h, st)), 1.0 / p["rows"])
    dx = t.m("MULTIPLY", t.m("MINIMUM", qx, t.m("SUBTRACT", 1.0, qx)), t.m("MULTIPLY", t.m("SUBTRACT", w, st), 0.5))
    dy = t.m("MULTIPLY", t.m("MINIMUM", qy, t.m("SUBTRACT", 1.0, qy)), t.m("DIVIDE", t.m("SUBTRACT", h, st), p["rows"]))
    d = t.m("SUBTRACT", t.m("MINIMUM", dx, dy), st / 2)
    col, ph, rough = _paint(t, c, age, y, x, 3.0, low=y)
    line = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", d, 0.004)), 0.0, 0.007, 0.65, 0.0)
    col = t.mix(line, col, t.scale_col(col, 0.2))
    hh = t.m("ADD", t.m("MULTIPLY", t.rng(d, 0.0, 0.010), -0.014), t.m("MULTIPLY", t.rng(d, 0.035, 0.06), 0.008))
    return t.bsdf(col, rough, 0.0, t.bump(t.m("ADD", hh, ph)))


def r_door_ribs(t: H, lk, c, p, age):
    _x, y, _w, _h = _leaf(t)
    _i, s = t.cells(y, p["panel"])
    _j, q = t.cells(y, p["rib"])
    joint = t.rng(t.m("MULTIPLY", s, p["panel"]), 0.004, 0.008, 1.0, 0.0)
    rib = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", q, 0.5)), 0.03, 0.10, 1.0, 0.0, smooth=True)
    a = _worn(t, age)
    film = t.cloud(3.0, 0.8, 3.0, 0.6, 8.0)
    col = _bleach(t, lin(c), a, 0.25)
    grime = t.m("MULTIPLY", t.m("ADD", t.rng(film, 0.42, 0.7, 0.0, 0.3), t.rng(y, 0.0, 0.35, 0.4, 0.0)), a, clamp=True)
    col = t.mix(grime, col, lin(DIRT))
    col = t.mix(t.m("MAXIMUM", t.m("MULTIPLY", joint, 0.8), t.m("MULTIPLY", rib, 0.22)), col, t.scale_col(col, 0.2))
    hh = t.m("ADD", t.m("MULTIPLY", joint, -0.008), t.m("MULTIPLY", rib, -0.004))
    return t.bsdf(col, t.rng(film, 0.3, 0.7, 0.34, 0.5), 0.0, t.bump(hh))


# ----------------------------------------------------------------------------------------------------------------------
# glass, and the room behind it
# ----------------------------------------------------------------------------------------------------------------------
CLOTH = ((0.80, 0.78, 0.73), (0.62, 0.60, 0.56), (0.72, 0.62, 0.45), (0.38, 0.43, 0.48), (0.55, 0.30, 0.24), (0.86, 0.85, 0.82))
WALLS = ((0.80, 0.77, 0.70), (0.74, 0.70, 0.62), (0.66, 0.70, 0.68), (0.80, 0.70, 0.58), (0.60, 0.62, 0.66), (0.84, 0.82, 0.78))
ROOMS = {        # least width, depth from … to, lamp's strength, the lamps' colour from … to
    "home": (3.4, 3.0, 5.2, 1.0, (1.0, 0.58, 0.26), (1.0, 0.76, 0.50)),
    "office": (5.4, 5.0, 8.0, 1.15, (1.0, 0.86, 0.68), (0.90, 0.95, 1.0)),
    "shop": (5.0, 5.0, 8.0, 1.7, (1.0, 0.80, 0.56), (1.0, 0.93, 0.82)),
}


def _pick(t: H, r, colours):
    """One of a handful of colours by a number 0 … 1."""
    nd = t.n("ShaderNodeValToRGB", Fac=r)
    ramp = nd.color_ramp
    ramp.interpolation = "CONSTANT"
    for i, c in enumerate(colours):
        e = ramp.elements[i] if i < 1 else ramp.elements.new(i / len(colours)) if i < len(colours) - 1 else ramp.elements[-1]
        e.position = i / len(colours)
        e.color = (*lin(c), 1.0)
    return nd.outputs[0]


def _dusk(t: H):
    """0 by day … 1 from dusk (the app's weather; without it: day)."""
    el = t.attr(weather_core.prop("sun_el"), "VIEW_LAYER")
    return t.once("dusk", lambda: t.m("MULTIPLY", el.outputs["Alpha"],
                                      t.rng(el.outputs["Fac"], BL.DUSK[0], BL.DUSK[1], 1.0, 0.0, smooth=True)))


def _lamp_on(t: H, use, r):
    """1 when this window's lamp burns: its number against the share of lit windows (``core.LIT``; without a clock the
    evening's share from dusk)."""
    a = t.attr(BL.LIT, "VIEW_LAYER")
    known = t.m("GREATER_THAN", a.outputs["Alpha"], 0.5)
    share = t.split(a.outputs["Vector"])[BL.USES.index(use)]
    std = t.m("MULTIPLY", _dusk(t), BL.NO_CLOCK[BL.USES.index(use)])
    share = t.m("ADD", t.m("MULTIPLY", known, share), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, known), std))
    return t.m("LESS_THAN", r, share)


def _eye(t: H):
    """How the eye's ray runs behind the pane: (sideways per metre of depth, up per metre of depth, right, up)."""
    g = t.geo()
    n = g.outputs["True Normal"]
    right = t.vmath("NORMALIZE", t.vmath("CROSS_PRODUCT", (0.0, 0.0, 1.0), n), None)
    up = t.vmath("CROSS_PRODUCT", n, right)
    inc = g.outputs["Incoming"]                       # from the pane to the eye: the ray goes the other way
    dz = t.m("MAXIMUM", t.dot(inc, n), 0.04)
    sx = t.m("DIVIDE", t.m("MULTIPLY", t.dot(inc, right), -1.0), dz)
    sy = t.m("DIVIDE", t.m("MULTIPLY", t.dot(inc, up), -1.0), dz)
    return sx, sy, right, up


def _room(t: H, x, y, w, h, num, use):
    """What is seen through a window: (colour lit from outside, light from inside, right, up). ``x`` ``y`` = metres from
    the window's left foot, ``w`` ``h`` its size, ``num`` its number."""
    least, d0, d1, power, warm, cool = ROOMS[use]
    sx, sy, right, up = _eye(t)

    def draw(salt):
        nd = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="2D", Vector=t.vec(t.m("MULTIPLY", num, 613.0), salt))
        c = t.n("ShaderNodeSeparateColor", Color=nd.outputs["Color"])
        return c.outputs[0], c.outputs[1], c.outputs[2]

    a1, a2, a3 = draw(1.5)
    b1, b2, b3 = draw(2.5)
    c1, c2, c3 = draw(3.5)
    # -- the box ------------------------------------------------------------------------------------------------------
    W = t.m("MAXIMUM", t.m("ADD", w, 1.0), least)
    foot = t.m("MAXIMUM", t.m("SUBTRACT", 2.35, h), 0.05)
    Hh = t.m("MAXIMUM", t.m("ADD", t.m("ADD", h, foot), 0.15), 2.6)
    D = t.m("MULTIPLY_ADD", a2, d1 - d0, d0)
    X = t.m("ADD", x, t.m("MULTIPLY", t.m("SUBTRACT", W, w), t.m("MULTIPLY_ADD", a1, 0.6, 0.2)))
    Y = t.m("ADD", y, foot)

    def way(p, s, size):                                # the depth at which the ray meets the side it runs to
        s = t.m("ADD", s, t.m("MULTIPLY", t.m("LESS_THAN", t.m("ABSOLUTE", s), 1e-4), 1e-3))
        return t.m("DIVIDE", t.m("SUBTRACT", t.m("MULTIPLY", t.m("GREATER_THAN", s, 0.0), size), p), s)

    zx, zy = way(X, sx, W), way(Y, sy, Hh)
    z = t.m("MINIMUM", D, t.m("MINIMUM", zx, zy))
    z = t.m("MAXIMUM", z, 0.0)
    back = t.m("GREATER_THAN", z, t.m("SUBTRACT", D, 0.001))
    level = t.m("LESS_THAN", zy, t.m("MINIMUM", D, zx))
    px, py = t.m("MULTIPLY_ADD", sx, z, X), t.m("MULTIPLY_ADD", sy, z, Y)
    floor = t.m("MULTIPLY", level, t.m("LESS_THAN", sy, 0.0))
    # -- its surfaces ---------------------------------------------------------------------------------------------------
    wall = _pick(t, a3, WALLS)
    col = t.mix(level, wall, lin((0.86, 0.86, 0.84)))
    col = t.mix(floor, col, _pick(t, b1, ((0.45, 0.30, 0.19), (0.60, 0.46, 0.32), (0.40, 0.39, 0.38))))
    if use != "shop":                                                              # a door and a picture on the back wall
        door = t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", b2, 0.6, 0.05))
        m = t.m("MULTIPLY", back, t.inside(px, py, door, t.m("ADD", door, 0.88), 0.0, 2.08))
        col = t.mix(m, col, _pick(t, b3, ((0.80, 0.79, 0.76), (0.36, 0.25, 0.17), (0.11, 0.10, 0.10))))
        pic = t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", c1, 0.55, 0.1))
        m = t.m("MULTIPLY", back, t.inside(px, py, pic, t.m("MULTIPLY_ADD", c2, 0.7, t.m("ADD", pic, 0.4)), 1.25,
                                           t.m("MULTIPLY_ADD", c3, 0.6, 1.55)))
        col = t.mix(m, col, _pick(t, c2, ((0.16, 0.20, 0.25), (0.62, 0.50, 0.30), (0.45, 0.20, 0.15), (0.75, 0.74, 0.70))))
    # -- the lamp's light on them ---------------------------------------------------------------------------------------
    lx, ly, lz = t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", b2, 0.4, 0.3)), t.m("SUBTRACT", Hh, 0.75 if use == "home" else 0.12), \
        t.m("MULTIPLY", D, 0.45)

    def from_lamp(qx, qy, qz):
        parts = [t.m("SUBTRACT", a, b) for a, b in ((qx, lx), (qy, ly), (qz, lz))]
        d2 = t.m("ADD", t.m("ADD", t.m("MULTIPLY", parts[0], parts[0]), t.m("MULTIPLY", parts[1], parts[1])),
                 t.m("MULTIPLY", parts[2], parts[2]))
        return t.m("DIVIDE", 1.0, t.m("MULTIPLY_ADD", d2, 0.42, 0.75))

    glow = from_lamp(px, py, z)
    # -- things standing in the room: cards that stand upright at their depth --------------------------------------------
    depth = z

    def card(zc, x0, x1, y0, y1, colour, light):
        nonlocal col, glow, depth
        qx, qy = t.m("MULTIPLY_ADD", sx, zc, X), t.m("MULTIPLY_ADD", sy, zc, Y)
        m = t.m("MULTIPLY", t.inside(qx, qy, x0, x1, y0, y1), t.m("LESS_THAN", zc, z))
        col = t.mix(m, col, colour)
        glow = t.m("ADD", t.m("MULTIPLY", glow, t.m("SUBTRACT", 1.0, m)), t.m("MULTIPLY", m, light))
        depth = t.m("ADD", t.m("MULTIPLY", depth, t.m("SUBTRACT", 1.0, m)), t.m("MULTIPLY", m, zc))

    dark = _pick(t, c3, ((0.22, 0.17, 0.13), (0.48, 0.44, 0.38), (0.20, 0.24, 0.27), (0.42, 0.28, 0.18)))
    if use == "shop":                                                               # shelves with things on them
        i, qx = t.cells(t.m("ADD", t.m("MULTIPLY", back, px), t.m("MULTIPLY", t.m("SUBTRACT", 1.0, back), t.m("ADD", z, 40.0))), 0.17)
        j, qy = t.cells(py, 0.38)
        g = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="3D", Vector=t.vec(i, j, t.m("MULTIPLY", num, 71.0)))
        gc = t.n("ShaderNodeSeparateColor", Color=g.outputs["Color"])
        goods = t.m("MULTIPLY", t.m("LESS_THAN", qy, t.m("MULTIPLY_ADD", gc.outputs[0], 0.6, 0.25)), t.m("LESS_THAN", qx, 0.86))
        shelf = t.mix(goods, t.mix(t.m("GREATER_THAN", qy, 0.93), lin((0.30, 0.28, 0.26)), lin((0.7, 0.68, 0.64))),
                      t.mix(0.72, g.outputs["Color"], lin((0.62, 0.58, 0.52))))
        on_wall = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, level), t.m("LESS_THAN", py, 2.1))
        col = t.mix(on_wall, col, shelf)
        card(t.m("MULTIPLY", D, 0.4), t.m("MULTIPLY", W, 0.2), t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", b3, 0.3, 0.5)), 0.0, 0.95, dark, 0.5)
    else:
        at = t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", c1, 0.55, 0.0))                    # a cupboard, then a sofa or a table
        card(t.m("MULTIPLY", D, 0.86), at, t.m("ADD", at, 1.05), 0.0, t.m("MULTIPLY_ADD", c2, 1.1, 0.95), dark, 0.35)
        at2 = t.m("MULTIPLY", W, t.m("MULTIPLY_ADD", b3, 0.4, 0.1))
        card(t.m("MULTIPLY", D, 0.55), at2, t.m("ADD", at2, 1.7), 0.0, 0.80, _pick(t, a1, CLOTH[1:5]), 0.42)
    # -- the lamp itself --------------------------------------------------------------------------------------------------
    qx, qy = t.m("SUBTRACT", t.m("MULTIPLY_ADD", sx, lz, X), lx), t.m("SUBTRACT", t.m("MULTIPLY_ADD", sy, lz, Y), ly)
    if use == "home":
        r2 = t.m("ADD", t.m("MULTIPLY", qx, qx), t.m("MULTIPLY", t.m("MULTIPLY", qy, qy), 1.8))
        bulb = t.m("MULTIPLY", t.rng(r2, 0.024, 0.030, 1.0, 0.0), t.m("LESS_THAN", lz, z))
    else:                                                                            # panels in the ceiling
        _i, gx = t.cells(px, 1.5)
        _j, gz = t.cells(z, 1.6)
        bulb = t.m("MULTIPLY", t.m("MULTIPLY", level, t.m("GREATER_THAN", sy, 0.0)), t.inside(gx, gz, 0.2, 0.6, 0.25, 0.42))
    # -- daylight falls off with the depth -------------------------------------------------------------------------------
    day = t.m("DIVIDE", 0.34, t.m("MULTIPLY_ADD", t.m("MULTIPLY", depth, depth), 0.55, 1.0))
    ceiling = t.m("MULTIPLY", level, t.m("GREATER_THAN", sy, 0.0))                       # the daylight comes in downwards
    seen = t.scale_col(col, t.m("MULTIPLY", day, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", ceiling, 0.55))))
    on = _lamp_on(t, use, t.m("FRACT", t.m("MULTIPLY", num, 7.13)))
    tone = t.mix(a2, warm, cool)
    ray = t.tint(t.scale_col(col, t.m("MULTIPLY", glow, 1.25)), tone)
    ray = t.mix(bulb, ray, t.scale_col(tone, 3.2))
    # -- curtains, a blind, plants: just behind the pane -------------------------------------------------------------------
    cx, cy = t.m("MULTIPLY_ADD", sx, 0.11, x), t.m("MULTIPLY_ADD", sy, 0.11, y)
    cloth = _pick(t, c2, CLOTH)
    through = t.tint(t.scale_col(cloth, 0.40), tone)
    if use == "home":
        style = b1
        wide = t.m("MULTIPLY", w, t.m("MULTIPLY_ADD", b2, 0.12, 0.13))
        shut = t.m("MULTIPLY", t.m("MULTIPLY", t.m("LESS_THAN", b3, 0.45), _dusk(t)), t.m("LESS_THAN", style, 0.62))
        wide = t.m("ADD", t.m("MULTIPLY", wide, t.m("SUBTRACT", 1.0, shut)), t.m("MULTIPLY", shut, w))
        fold = t.m("SINE", t.m("ADD", t.m("MULTIPLY", cx, 62.0), t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", cx, 17.0)), 2.4)))
        side = t.m("MULTIPLY", t.m("LESS_THAN", _from_edge(t, cx, w), wide), t.m("LESS_THAN", style, 0.62))
        roll = t.m("MULTIPLY", t.m("GREATER_THAN", cy, t.m("MULTIPLY", h, t.m("MULTIPLY_ADD", c1, 0.85, 0.1))),
                   t.inside(style, 0.5, 0.62, 0.80, 0.0, 1.0))
        net = t.m("MULTIPLY", t.m("LESS_THAN", cy, t.m("MULTIPLY", h, t.m("MULTIPLY_ADD", c3, 0.6, 0.45))),
                  t.m("GREATER_THAN", style, 0.86))
        cover = t.m("MAXIMUM", side, roll)
        folds = t.m("ADD", 1.0, t.m("MULTIPLY", t.m("SUBTRACT", 1.0, roll), t.m("MULTIPLY_ADD", fold, 0.22, -0.12)))
        cl_day = t.scale_col(cloth, t.m("MULTIPLY", folds, 0.55))
        seen = t.mix(cover, seen, cl_day)
        ray = t.mix(cover, ray, t.scale_col(through, folds))
        n2 = t.m("MULTIPLY", net, t.m("MULTIPLY_ADD", fold, 0.12, 0.62))
        seen = t.mix(n2, seen, lin((0.72, 0.72, 0.71)))
        ray = t.scale_col(ray, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", n2, 0.55)))
        # plants and a vase on the sill
        leaf = t.flat_noise(t.m("MULTIPLY_ADD", num, 50.0, t.m("MULTIPLY", cx, 26.0)), t.m("MULTIPLY", cy, 26.0), 1.0, 0.6)
        at = t.m("MULTIPLY", w, t.m("MULTIPLY_ADD", a3, 0.6, 0.2))
        dx, dy = t.m("SUBTRACT", cx, at), t.m("SUBTRACT", cy, t.m("MULTIPLY_ADD", a1, 0.10, 0.32))
        rr = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", dx, dx), t.m("MULTIPLY", dy, dy)))
        green = t.m("LESS_THAN", t.m("ADD", rr, t.m("MULTIPLY", leaf, 0.26)), 0.245)
        pot = t.inside(t.m("ABSOLUTE", dx), cy, -1.0, 0.07, 0.0, 0.20)
        there = t.m("MULTIPLY", t.m("LESS_THAN", c1, 0.36), t.m("SUBTRACT", 1.0, cover))
        seen = t.mix(t.m("MULTIPLY", green, there), seen, t.scale_col(lin((0.22, 0.34, 0.14)), t.rng(leaf, 0.2, 0.6, 1.0, 0.3)))
        seen = t.mix(t.m("MULTIPLY", pot, there), seen, t.scale_col(_pick(t, b3, ((0.80, 0.78, 0.74), (0.58, 0.30, 0.20), (0.18, 0.18, 0.19))), 0.6))
        ray = t.scale_col(ray, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", t.m("MULTIPLY", t.m("MAXIMUM", green, pot), there), 0.92)))
    elif use == "office":                                                           # slatted blinds, let down some way
        _i, s = t.cells(cy, 0.05)
        _b, bay = t.cells(cx, 1.35)
        let = t.m("MULTIPLY", h, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", t.m("GREATER_THAN", b1, 0.35), t.m("MULTIPLY_ADD", b2, 0.8, 0.1))))
        bl = t.m("MULTIPLY", t.m("GREATER_THAN", cy, let), t.m("LESS_THAN", bay, 0.985))
        open_ = t.m("MULTIPLY", bl, t.m("GREATER_THAN", s, t.m("MULTIPLY_ADD", b3, 0.5, 0.1)))
        seen = t.mix(open_, seen, t.scale_col(lin((0.78, 0.78, 0.76)), t.rng(s, 0.0, 1.0, 0.25, 0.60)))
        ray = t.scale_col(ray, t.m("SUBTRACT", 1.0, t.m("MULTIPLY", open_, 0.72)))
    # a lamp by day is weak against the daylight; at night the camera opens up (``fr_wx_exposure``)
    ev = t.attr(weather_core.prop("exposure"), "VIEW_LAYER").outputs["Fac"]
    power_now = t.m("MULTIPLY", t.rng(_dusk(t), 0.0, 1.0, 0.25, power), t.m("POWER", 2.0, t.m("MULTIPLY", ev, -1.0)))
    light = t.scale_col(ray, t.m("MULTIPLY", on, power_now))
    flat = t.scale_col(tone, t.m("MULTIPLY", t.m("MULTIPLY", on, power_now), 0.22))
    return seen, light, flat, right, up


def _tilted(t: H, x, y, w, h, num, right, up, amount=1.0):
    """No two panes hang quite alike, and a double pane is a little hollow: the reflections break from pane to pane."""
    nd = t.n("ShaderNodeTexWhiteNoise", _noise_dimensions="2D", Vector=t.vec(t.m("MULTIPLY", num, 419.0), t.m("FLOOR", t.m("MULTIPLY", x, 1.2))))
    r = t.n("ShaderNodeSeparateColor", Color=nd.outputs["Color"])
    hollow = t.rng(r.outputs[2], 0.0, 1.0, -0.010, 0.016)
    out = t.geo().outputs["Normal"]
    for q, size, vec, rr in ((x, w, right, r.outputs[0]), (y, h, up, r.outputs[1])):
        bend = t.m("MULTIPLY", t.m("SUBTRACT", t.m("DIVIDE", q, t.m("MAXIMUM", size, 0.1)), 0.5), hollow)
        lean = t.m("MULTIPLY_ADD", t.m("SUBTRACT", rr, 0.5), 0.016 * amount, bend)
        out = t.vmath("ADD", out, t.vmath("SCALE", vec, lean))
    if t.close:
        ripple = t.cloud(3.2, 1.8, 2, 0.6, 239, x, y)
        out = t.bump(t.m("MULTIPLY", ripple, 0.0019), normal=out)
    return t.vmath("NORMALIZE", out, None)


def _pane_dirt(t: H, col, y, age):
    """Dust on the glass, most at its foot; old rain marks: (colour, roughness)."""
    a = _worn(t, age)
    film = t.cloud(7.0, 1.6, 1.0, 0.6, 19.0)
    f = t.m("MULTIPLY", t.m("ADD", t.rng(film, 0.40, 0.75, 0.0, 0.10), t.rng(y, 0.0, 0.14, 0.12, 0.0)), a, clamp=True)
    if t.close:
        x, _, _ = t.three(BL.PANE)
        w, _, seed = t.three(BL.WINDOW)
        xx = t.m("MULTIPLY_ADD", seed, 13.77, x)
        dust = t.cloud(465, 440, 0, 0.5, 241, xx, y)
        trail = t.cloud(158, 3.4, 1, 0.63, 242, xx, y)
        edge = t.rng(t.m("MINIMUM", y, _from_edge(t, x, w)), 0, 0.022, 1, 0)
        flecks = t.m("MULTIPLY", t.rng(dust, 0.63, 0.78), t.rng(y, 0.0, 0.12, 0.54, 0.15))
        mark = t.m("MULTIPLY_ADD", t.rng(trail, 0.57, 0.69), 0.105, flecks)
        f = t.m("MULTIPLY_ADD", t.m("MULTIPLY_ADD", edge, 0.13, mark), a, f, clamp=True)
    return t.mix(f, col, lin((0.55, 0.53, 0.49))), t.m("MULTIPLY", f, 0.7)


def _glass_out(t: H, seen, light, flat, normal, rough):
    """The pane in front of its room: a sharp reflection of double glazing over what is behind it. A bounce sees a dark
    pane that gives its lamp's mean light."""
    p = t.n("ShaderNodeBsdfPrincipled", IOR=1.52)
    t.put(p.inputs["Base Color"], seen)
    t.put(p.inputs["Roughness"], rough)
    t.put(p.inputs["Normal"], normal)
    t.put(p.inputs["Specular IOR Level"], 1.0)
    if t.close:
        # A second, clearer air/glass interface above the dusty or obscured inner pane.
        t.put(p.inputs["Coat Weight"], 0.85)
        t.put(p.inputs["Coat Roughness"], t.m("MULTIPLY_ADD", rough, 0.34, 0.017))
        t.put(p.inputs["Coat Normal"], normal)
    t.put(p.inputs["Emission Color"], light)
    p.inputs["Emission Strength"].default_value = 1.0
    b = t.n("ShaderNodeBsdfPrincipled", Roughness=0.1)
    t.put(b.inputs["Base Color"], (0.03, 0.033, 0.036))
    t.put(b.inputs["Emission Color"], flat)
    b.inputs["Emission Strength"].default_value = 1.0
    cam = t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
    out = t.mix_shader(cam, b.outputs[0], p.outputs[0])
    out.node.name = out.node.label = GATE_NODE
    return out


def _clear(t, age):
    """The actual glass in front of stock or a furnished recess. No room image or extra bow."""
    x, y, _ = t.three(BL.LOCAL)
    w, h, _ = t.three(BL.SECTION)
    foot = t.rng(y, .004, .09, 1, 0)
    d = t.m("MINIMUM", _from_edge(t, x, w), _from_edge(t, y, h))
    film = t.cloud(9, 3, 1, .6, 250, x, y)
    if t.surface == "guard":
        # Open edges, splashes concentrated near the deck.
        dirt = t.m("MULTIPLY", foot, t.rng(film, .3, .7, .04, .23))
    else:
        edge = t.m("MAXIMUM", t.rng(d, .002, .018, 1, 0), foot)
        dirt = t.m("MULTIPLY_ADD", edge, .16, t.rng(film, .39, .75, .0, .055))
        # Residual adhesive on an occasional large pane, registered to one light.
        key = t.attr(BL.MEMBER).outputs['Fac']
        q, a, b = t.draws(key, t.three(BL.HOUSE)[2], 252)
        valid = t.m("GREATER_THAN", t.m("MINIMUM", w, h), .55)
        dx = t.m("ABSOLUTE", t.m("SUBTRACT", x, t.m("MULTIPLY", w, t.rng(a, 0, 1, .21, .71))))
        dy = t.m("ABSOLUTE", t.m("SUBTRACT", y, t.m("MULTIPLY", h, t.rng(b, 0, 1, .37, .7))))
        dist = t.m("MAXIMUM", t.m("SUBTRACT", dx, .0475), t.m("SUBTRACT", dy, .075))
        patch = t.m("MULTIPLY", valid, t.m("LESS_THAN", q, .18))
        glue = t.rng(t.m("ABSOLUTE", dist), .001, .002, .43, 0)
        clean = t.m("MULTIPLY", t.rng(dist, -.001, 0, 1, 0), -.8)
        dirt = t.m("MULTIPLY_ADD", patch, t.m("MULTIPLY_ADD", clean, dirt, glue), dirt)
    trail = t.cloud(168, 4, 1, .63, 251, x, y)
    dust = t.cloud(490, 460, 0, .5, 253, x, y)
    dirt = t.m("MULTIPLY_ADD", t.rng(trail, .56, .73), .09, dirt)
    dirt = t.m("MULTIPLY_ADD", t.rng(dust, .65, .78), .23, dirt)
    dirt = t.m("MULTIPLY", dirt, _worn(t, age), clamp=True)
    through = t.mix(dirt, (.82, .9, .88), (.52, .47, .39))
    clear = t.n("ShaderNodeBsdfTransparent", Color=through).outputs[0]
    gloss = t.n("ShaderNodeBsdfGlossy", Color=(.9, .95, .95, 1), Roughness=t.m("MULTIPLY_ADD", dirt, .76, .03))
    return t.mix_shader(t.n("ShaderNodeFresnel", IOR=1.45).outputs[0], clear, gloss.outputs[0])


def r_glass_room(t: H, lk, c, p, age):
    x, y, _ = t.three(BL.PANE)
    w, h, num = t.three(BL.WINDOW)
    num = t.m("FRACT", t.m("ADD", num, t.m("MULTIPLY", t.number, 3.7)))
    seen, light, flat, right, up = _room(t, x, y, w, h, num, p["use"])
    if t.surface == 'interior':
        # The clear pane already has the glint and the rain. This is the back of the recess.
        diffuse = t.bsdf(seen, .88, Specular_IOR_Level=0, Emission_Color=light, Emission_Strength=1.)
        gate = t.mix_shader(t.n("ShaderNodeLightPath").outputs["Is Camera Ray"], t.bsdf(flat, .9), diffuse)
        gate.node.name = GATE_NODE
        return gate
    seen, rough = _pane_dirt(t, seen, y, age)
    return _glass_out(t, seen, light, flat, _tilted(t, x, y, w, h, num, right, up), rough)


def r_curtain(t: H, lk, c, p, age):
    """A curtain wall drawn on one face: panes, panels at the floors, metal posts – and offices behind, three bays each."""
    u, v, _ = t.uv()
    b, s = p["bay"], p["storey"]
    j, y = t.cells(v, s)
    i, x = t.cells(u, b)
    k, xr = t.cells(u, 3 * b)
    r = t.draws(k, j, 131.0)
    ym = t.m("SUBTRACT", t.m("MULTIPLY", y, s), p["spandrel"])
    xm = t.m("MULTIPLY", xr, 3 * b)
    seen, light, flat, right, up = _room(t, xm, ym, 3 * b, s - p["spandrel"], r[0], "office")
    panel = t.m("LESS_THAN", ym, 0.0)
    pane = t.draws(i, j, 132.0)
    seen = t.mix(panel, seen, t.scale_col(lin((0.11, 0.135, 0.15)), t.rng(pane[1], 0.0, 1.0, 0.8, 1.25)))
    clear = t.m("SUBTRACT", 1.0, panel)
    light, flat = t.scale_col(light, clear), t.scale_col(flat, clear)
    glass = _glass_out(t, seen, light, flat, _tilted(t, t.m("MULTIPLY", x, b), ym, b, s, pane[0], right, up, 1.4), 0.02 * age)
    dx = t.m("MULTIPLY", t.m("MINIMUM", x, t.m("SUBTRACT", 1.0, x)), b)
    dy = t.m("MINIMUM", t.m("ABSOLUTE", ym), t.m("MULTIPLY", t.m("MINIMUM", y, t.m("SUBTRACT", 1.0, y)), s))
    m = t.m("MAXIMUM", t.m("LESS_THAN", dx, p["mullion"] / 2), t.m("LESS_THAN", dy, p["mullion"] / 2))
    metal = t.bsdf(_shade(t, lin(c), 0.05), 0.35, 0.6)
    return t.mix_shader(m, glass, metal)


def r_glass_frosted(t: H, lk, c, p, age):
    """Pattern glass: a soft glow of its room, no view."""
    x, y, _ = t.three(BL.PANE)
    _w, _h, num = t.three(BL.WINDOW)
    num = t.m("FRACT", t.m("ADD", num, t.m("MULTIPLY", t.number, 3.7)))
    on = _lamp_on(t, "home", t.m("FRACT", t.m("MULTIPLY", num, 7.13)))
    ev = t.attr(weather_core.prop("exposure"), "VIEW_LAYER").outputs["Fac"]
    k = t.m("MULTIPLY", t.m("MULTIPLY", on, t.rng(_dusk(t), 0.0, 1.0, 0.10, 0.7)), t.m("POWER", 2.0, t.m("MULTIPLY", ev, -1.0)))
    light = t.scale_col((1.0, 0.78, 0.52), t.m("MULTIPLY", k, t.rng(y, 0.0, 1.6, 0.55, 1.0)))
    if t.close:
        fine = t.cloud(245, 245, 1, 0.55, 243, x, y)
        seen = t.scale_col(lin((0.42, 0.45, 0.45)), t.rng(fine, 0.3, 0.7, 0.88, 1.07))
        seen, haze = _pane_dirt(t, seen, y, age)
        normal = t.bump(t.m("MULTIPLY", t.cloud(3, 2, 2, 0.61, 244, x, y), 0.002))
        return _glass_out(t, seen, light, light, normal, t.m("ADD", 0.19, haze))
    dots = t.flat_noise(t.m("MULTIPLY", x, 70.0), t.m("MULTIPLY", y, 70.0), 0.0, 0.5)
    seen = t.scale_col(lin((0.42, 0.45, 0.45)), t.rng(dots, 0.3, 0.7, 0.85, 1.1))
    return _glass_out(t, seen, light, light, t.bump(t.m("MULTIPLY", dots, 0.0015)), 0.22)


def r_glass_dark(t: H, lk, c, p, age):
    x, y, _ = t.three(BL.PANE)
    w, h, num = t.three(BL.WINDOW)
    _sx, _sy, right, up = _eye(t)
    seen = t.scale_col((0.020, 0.023, 0.026), t.rng(y, 0.0, 1.5, 0.6, 1.3))
    seen, rough = _pane_dirt(t, seen, y, age)
    return _glass_out(t, seen, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), _tilted(t, x, y, w, h, num, right, up), rough)


def r_canvas(t, lk, c, p, age):
    """Woven cloth. The stripe follows the cut, the fading follows the crease, not the stripe."""
    u, v, _ = t.uv()
    col = lin(c)
    if p["striped"]:
        stripe = t.m("GREATER_THAN", t.m("FRACT", t.m("MULTIPLY", u, 3.6)), 0.5)
        col = t.mix(stripe, col, lin(BL.colour_of("cream", lk)))
    bow = t.cloud(6.7, 0.72, 2.0, 0.57, 224.0)
    crest = t.rng(bow, 0.32, 0.66)
    if t.surface == "awning":
        edge, drop, fold = t.three(BL.LOCAL)
        width, depth, _ = t.three(BL.SECTION)
        crest = t.m("MULTIPLY_ADD", fold, .7, t.m("MULTIPLY", crest, .3))
        # One patch on the slope, clipped away from sleeves and tiny scraps.
        a, b, q = t.draws(t.three(BL.HOUSE)[2], 0, 265)
        x = t.m("SUBTRACT", edge, t.m("MULTIPLY", width, t.rng(a, 0, 1, .24, .76)))
        y = t.m("SUBTRACT", drop, t.rng(b, 0, 1, .17, .32))
        dx = t.m("SUBTRACT", .09, t.m("ABSOLUTE", x))
        dy = t.m("SUBTRACT", .115, t.m("ABSOLUTE", y))
        d = t.m("MINIMUM", dx, dy)
        sewn = t.m("MULTIPLY", t.m("GREATER_THAN", d, 0), t.m("LESS_THAN", q, .55 if age > .6 else 0))
        sewn = t.m("MULTIPLY", sewn, t.m("GREATER_THAN", depth, .45))
        seam = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", d, .007)), .0006, .002, 1, 0)
        thread = t.m("GREATER_THAN", t.m("PINGPONG", t.m("ADD", x, y), .004), .0015)
        fresh = t.mix(t.m("MULTIPLY", seam, thread), lin(c), lin((.85, .79, .63)))
        col = t.mix(sewn, col, fresh)
        border = _from_edge(t, edge, width)
        bound = t.m("MULTIPLY", t.m("GREATER_THAN", width, .42), t.rng(border, .007, .009, .7, 0))
        col = t.mix(bound, col, lin((.91, .84, .71)))
    col = t.scale_col(col, t.rng(crest, 0, 1, 0.73, 1.07))
    if age > 0.3:
        faded = t.n("ShaderNodeHueSaturation", Color=col, Saturation=0.46, Value=1.38)
        col = t.mix(t.m("MULTIPLY", crest, _worn(t, age)), col, faded.outputs[0])
    # Irregular bundles of threads stay visible where individual yarns are unresolved.
    bundles = t.m("ADD", t.cloud(325, 29, 1, 0.5, 226), t.cloud(24, 301, 1, 0.5, 227))
    bundles = t.m("MULTIPLY", t.m("SUBTRACT", bundles, 1), t.near(0.008))
    col = t.scale_col(col, t.m("MULTIPLY_ADD", bundles, 0.51, 1.0))
    # Over one, under one. Suppress unresolved yarns before they alias.
    warp = t.m("SINE", t.m("MULTIPLY", u, 3.141593 / p["warp"]))
    weft = t.m("SINE", t.m("MULTIPLY", v, 3.141593 / p["weft"]))
    weave = t.m("MULTIPLY", t.m("MULTIPLY", warp, weft), t.near(0.0021))
    col = t.scale_col(col, t.m("MULTIPLY_ADD", weave, 0.22, 1.0))
    h = t.m("MULTIPLY_ADD", weave, 0.00015, t.m("MULTIPLY", bow, 0.011))
    h = t.m("MULTIPLY_ADD", bundles, 0.00023, h)
    if t.surface == "awning":
        h = t.m("MULTIPLY_ADD", sewn, .00085, h)
        h = t.m("MULTIPLY_ADD", t.m("MULTIPLY", sewn, seam), -.00052, h)
    fabric = t.bsdf(col, 0.86, 0.0, t.bump(h), Sheen_Weight=0.22)
    return t.mix_shader(0.3, fabric, t.n("ShaderNodeBsdfTranslucent", Color=col).outputs[0])


def _brushed(t, col, rough, metallic, zinc=False, age=0.0, height=0.0):
    # Narrow scratches parallel to the rolling direction, wider bands on oxidised zinc.
    if t.varied:
        u, v, _ = t.uv()
        w, h, _ = t.three(BL.SECTION)
        turned = t.m("MULTIPLY", t.m("GREATER_THAN", h, w), t.m("LESS_THAN", w, .021))
        turn = t.m("MULTIPLY", turned, t.m("SUBTRACT", v, u))
        brush = t.cloud(9, 570, 1, .58, 232., t.m("ADD", u, turn), t.m("SUBTRACT", v, turn))
    else:
        brush = t.cloud(9, 570, 1, .58, 232.)
    col = t.scale_col(col, t.rng(brush, 0.25, 0.75, 0.94, 1.05))
    rough = t.m("ADD", rough, t.rng(brush, 0.25, 0.75, -0.023, 0.023), clamp=True)
    if zinc and age > 0.3:
        u, v, _ = t.uv()
        xy = t.vec(t.m("ADD", u, t.shift(234)), v)
        cells = t.n("ShaderNodeTexVoronoi", _voronoi_dimensions="2D", Vector=xy, Scale=108.0)
        facet = t.n("ShaderNodeSeparateColor", Color=cells.outputs["Color"]).outputs[0]
        col = t.scale_col(col, t.rng(facet, 0, 1, 0.91, 1.08))
        cloud = t.m("MULTIPLY_ADD", facet, 0.18, t.cloud(24, 16, 3, 0.7, 233.0))
        bloom = t.m("MULTIPLY", t.rng(cloud, .62, .81), _worn(t, age), clamp=True)
        if t.varied:
            wipe = t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", u, .13)), .012, .018, 1, 0)
            bloom = t.m("MULTIPLY", bloom, t.m("SUBTRACT", 1, wipe))
            col = t.mix(wipe, col, t.scale_col(lin(BL.colour_of("zinc", BL.LOOK["gutter"])), 1.07))
        col = t.mix(bloom, col, lin((0.71, 0.75, 0.76)))
        rough = t.m("MULTIPLY_ADD", bloom, 0.26, rough, clamp=True)
    height = t.m("MULTIPLY_ADD", brush, 0.000018, height)
    return t.bsdf(col, rough, metallic, t.bump(height), Anisotropic=0.46)


def r_azulejo(t: H, lk, c, p, age):
    """Four petals in a diamond, printed under a continuous glaze."""
    u, v, _ = t.uv()
    x, y = [t.m("ABSOLUTE", t.m("SUBTRACT", t.cells(a, p["tile"])[1], .5)) for a in (u, v)]
    edge = t.m("MAXIMUM", x, y)
    joint = t.rng(edge, .5-p["gap"]/p["tile"], .5)
    diamond = t.m("ADD", x, y)
    band = t.m("ABSOLUTE", t.m("SUBTRACT", diamond, .48))
    petal = t.m("ADD", t.m("MULTIPLY", t.m("SUBTRACT", edge, .23), t.m("SUBTRACT", edge, .23)),
                t.m("MULTIPLY", 2.8, t.m("MULTIPLY", t.m("MINIMUM", x, y), t.m("MINIMUM", x, y))))
    ink = t.m("MAXIMUM", t.m("LESS_THAN", band, .035), t.m("LESS_THAN", petal, .026))
    near = t.near(p["tile"])
    enamel = t.mix(ink, lin((.93, .9, .8)), t.scale_col(lin(c), .45))
    col = t.mix(near, lin(c), t.mix(joint, enamel, lin((.43, .41, .37))))
    return t.bsdf(col, t.m("MULTIPLY_ADD", joint, .43, .23), 0., t.bump(t.m("MULTIPLY", joint, -.002), strength=near))


RECIPES = {
    "azulejo": r_azulejo,
    "tiles_wave": r_tiles_wave, "tiles_flat": r_tiles_flat, "reed": r_reed, "sheet_seam": r_sheet_seam,
    "bitumen": r_bitumen, "ridge": r_ridge, "metal": r_metal, "brick": r_brick, "render": r_render,
    "limewash": r_limewash, "rubble": r_rubble, "ashlar": r_ashlar, "half_timber": r_half_timber, "boards": r_boards,
    "wood_piece": r_wood_piece, "cast": r_cast, "painted_wood": r_painted_wood, "plastic": r_plastic, "steel": r_steel,
    "alu": r_alu, "louvre": r_louvre, "board_leaf": r_board_leaf, "door_panel": r_door_panel, "door_ribs": r_door_ribs,
    "glass_room": r_glass_room, "curtain": r_curtain, "glass_frosted": r_glass_frosted, "glass_dark": r_glass_dark,
}
LIT_RECIPES = ("glass_room", "curtain", "glass_frosted", "glass_dark")       # they carry their own gate


# ----------------------------------------------------------------------------------------------------------------------
# materials and what a mesh carries
# ----------------------------------------------------------------------------------------------------------------------

def distant(field_name, choice, age):
    """Same resolved colour. At a distance sub-pixel wear and bumps can share one finish across ages."""
    res = BL.resolve(field_name, choice)
    if res.recipe == "glass_room":
        # At street distance the dust on a pane can share one age. Keep the
        # whole room shader, including its per-window seed and night lights.
        return material(field_name, choice, "lived")
    if not res.colour or res.recipe in LIT_RECIPES:
        return material(field_name, choice, age)
    name = f"{PREFIX}{res.key} distant"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None:
        return mat
    mat = bpy.data.materials.new(name)
    colour = lin(res.colour)
    t = H(mat)
    t.out(t.bsdf(colour, .7))
    mat.diffuse_color = (*colour, 1.)
    mat["fr_house_key"] = res.key
    mat["fr_porous"] = res.look.porous
    return mat


def material(field_name: str, choice: str = "", age: str = "lived", *, close=False, surface="", varied=True):
    """The material of a look, made once per look, colour and age and then kept as it is."""
    if close and field_name == "panel" and choice == "glass":
        res = BL.Resolved(BL.CLEAR, (), "clear")
    else:
        res = BL.canvas(choice) if close and field_name == "cloth" else BL.resolve(field_name, choice)
    if age not in BL.AGES:
        age = "lived"
    close = close and (res.recipe in BL.CLOSE_RECIPES or surface == "tile")
    name = f"{PREFIX}{res.key} {age}"
    if close:
        # Keep the original cache names for unmarked houses, even in a mixed street.
        name += " numbered close" if varied else " close"
    if close and surface:
        name += " " + surface
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None:
        return mat
    mat = bpy.data.materials.new(name)
    t = H(mat, close)
    t.surface = surface
    t.varied = varied
    if res.recipe == "clear":
        shader = _clear(t, BL.AGES[age])
    elif res.recipe == "canvas":
        shader = r_canvas(t, res.look, res.colour, dict(res.look.numbers, striped=res.key.startswith("striped")), BL.AGES[age])
    else:
        shader = RECIPES[res.recipe](t, res.look, res.colour, dict(res.look.numbers), BL.AGES[age])
    if res.recipe not in LIT_RECIPES and res.recipe != "clear":
        flat = t.bsdf(lin(res.colour), 0.7)
        shader = t.mix_shader(t.n("ShaderNodeLightPath").outputs["Is Camera Ray"], flat, shader)
        shader.node.name = shader.node.label = GATE_NODE
    t.out(shader)
    if res.recipe in LIT_RECIPES:
        for owner in (mat, getattr(mat, "cycles", None)):
            if owner is not None and hasattr(owner, "emission_sampling"):
                owner.emission_sampling = "NONE"
                break
    mat.diffuse_color = (*(lin(res.colour) if res.colour else (0.10, 0.12, 0.14)), 1.0)
    if close:
        mat["fr_house_close"] = True
    mat["fr_house_key"] = res.key
    mat["fr_house_age"] = age
    mat["fr_house_version"] = VERSION
    mat["fr_porous"] = res.look.porous                      # the app's wet look (weather_look.porous) reads it
    return mat


def _write(me, name, domain, values, n):
    a = me.attributes.get(name)
    if a is not None and (a.domain != domain or a.data_type != "FLOAT_VECTOR"):
        me.attributes.remove(a)
        a = None
    if a is None:
        a = me.attributes.new(name, "FLOAT_VECTOR", domain)
    v = np.broadcast_to(np.asarray(values, np.float32), (n, 3))
    a.data.foreach_set("vector", np.ascontiguousarray(v).ravel())


def put(me, house, drip=None, pane=None, window=None) -> None:
    """The attributes the looks read, on a mesh: ``house`` (one row or one per face), ``window`` per face, ``drip`` and
    ``pane`` per corner – what a mesh has no use for is left out (it reads as 0)."""
    _write(me, BL.HOUSE, "FACE", house, len(me.polygons))
    if window is not None:
        _write(me, BL.WINDOW, "FACE", window, len(me.polygons))
    if drip is not None:
        _write(me, BL.DRIP, "CORNER", drip, len(me.loops))
    if pane is not None:
        _write(me, BL.PANE, "CORNER", pane, len(me.loops))


def _sections(me, members, *, varied=True):
    """Distances inside real quadrilateral faces. A saw cut shares short edges with long sides.
    Non-quads get no invented square outline. All measurements are in local metres before placement.
    """
    n = len(me.loops)
    if not n:
        return
    # Reading MeshLoop.edge_index through RNA visits each loop. Blender also exposes
    # these same values as contiguous attribute arrays, including on joined meshes.
    def read(name, data, field, out):
        attr = me.attributes.get(name)
        if attr is None:
            data.foreach_get(field, out.ravel())
        else:
            attr.data.foreach_get("vector" if field == "co" else "value", out.ravel())
        return out

    xyz = read("position", me.vertices, "co", np.empty((len(me.vertices), 3), np.float32))
    vi = read(".corner_vert", me.loops, "vertex_index", np.empty(n, np.int32))
    ei = read(".corner_edge", me.loops, "edge_index", np.empty(n, np.int32))
    counts = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", counts)
    slots = read("material_index", me.polygons, "material_index", np.empty_like(counts))
    quad = (counts == 4) & members[slots]
    idx = (counts.cumsum() - counts)[quad, None] + np.arange(4)
    q = xyz[vi[idx]]
    sides = np.linalg.norm(np.roll(q, -1, axis=1) - q, axis=2)
    size = (sides[:, :2] + sides[:, 2:]) * 0.5
    local = np.zeros((n, 3), np.float32)
    local[idx, :2] = size[:, None] * np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    rise = q[:, :, 2] - q[:, :, 2].min(axis=1, keepdims=True)
    local[idx, 2] = np.where(rise.max(axis=1, keepdims=True) > 0.14, rise, 1.0)
    section = np.zeros((len(counts), 3), np.float32)
    section[quad, :2] = size
    longest = size.max(axis=1, keepdims=True)
    shared = np.zeros(len(me.edges), np.float32)
    np.maximum.at(shared, ei[idx], longest)
    section[quad, 2] = (shared[ei[idx]] > 1.5 * longest).sum(axis=1) >= 2
    # Break up repeated rails inside one opening without depending on polygon order.
    anchors = np.zeros(len(counts), np.float32)
    anchors[quad] = q.min(axis=1) @ np.array((0.79, 0.41, 1), np.float32)
    if varied:
        _register(me, xyz, vi, counts, slots, local, section, anchors)
    attr = me.attributes.get(BL.MEMBER) or me.attributes.new(BL.MEMBER, "FLOAT", "FACE")
    attr.data.foreach_set("value", anchors)
    _write(me, BL.LOCAL, "CORNER", local, n)
    _write(me, BL.SECTION, "FACE", section, len(counts))


def _panes(me, faces, starts, counts, xyz, vi, local, section, slots, tags, anchors):
    """Project onto each light. A bowed sheet is a connected fan of triangles.
    Match paired sheets by projection along the outward normal, never by order.
    """
    groups, vertices = [], {}
    remaining = set()
    for f in faces:
        if counts[f] != 3:
            groups.append([f])
            continue
        remaining.add(f)
        for v in vi[starts[f]:starts[f]+3]:
            vertices.setdefault((tags[f], v), []).append(f)
    while remaining:
        group = [remaining.pop()]
        for f in group:
            for v in vi[starts[f]:starts[f]+3]:
                for neighbour in vertices.pop((tags[f], v), ()):
                    if neighbour in remaining:
                        group.append(neighbour)
                        remaining.remove(neighbour)
        groups.append(sorted(group))
    centres, sheets = {}, []
    for group in groups:
        f = group[0]
        corners = np.concatenate([np.arange(starts[g], starts[g]+counts[g]) for g in group])
        p = xyz[vi[corners]]
        if len(group) == 1:
            normal = np.asarray(me.polygons[int(f)].normal)
        else:
            triangles = p.reshape(-1, 3, 3)
            a, b, c = triangles.transpose(1, 0, 2)
            normal = np.cross(b-a, c-a).sum(0)
            normal /= max(np.linalg.norm(normal), 1.e-10)
        along = np.cross((0, 0, 1), normal)
        if np.linalg.norm(along) < .001:
            along = np.array((1., 0., 0.))
        along /= np.linalg.norm(along)
        uv = p @ np.array([along, np.cross(normal, along)]).T
        local[corners, :2] = uv - uv.min(0)
        section[group, :2] = np.ptp(uv, axis=0)
        centre = p.mean(0)
        anchors[group] = centre @ (.79, .41, 1)
        centres[tags[f], *np.round(centre*1000).astype(int)] = group
        sheets.append((f, centre, normal))
    clean = me.materials.find('FR building panel glass')
    for f, centre, normal in sheets:
        behind = centres.get((tags[f], *np.round((centre-.020*normal)*1000).astype(int)))
        if behind and clean >= 0:
            slots[behind] = clean
    me.polygons.foreach_set('material_index', slots)


def _recipe(mat):
    """Read the existing look key. Special glass and cloth have no joinery sections."""
    if mat and mat.get("fr_house_close"):
        look = BL.LOOK.get(mat.get("fr_house_key", "").partition(":")[0])
        if look:
            return look.recipe
    return ""


def _surface(mat):
    """The variant is already part of the cache name, after the close marker."""
    if mat and mat.get("fr_house_close"):
        return mat.name.partition(" close ")[2].partition(".")[0]
    return ""


def _register(me, xyz, vi, counts, slots, local, section, anchors):
    """Use the existing close fields for each trade's own measurements, in object metres."""
    from .buildings import SLOT
    from ..core.building_pieces import STEP, WHAT
    if SLOT not in me.attributes:
        return
    tags = np.empty_like(counts)
    me.attributes[SLOT].data.foreach_get('value', tags)
    what, place = tags % STEP, tags // STEP
    starts = counts.cumsum() - counts
    surfaces = [_surface(mat) for mat in me.materials]
    panes = np.flatnonzero(np.isin(slots, [i for i, s in enumerate(surfaces) if s in ('pane', 'guard')]))
    if len(panes):
        _panes(me, panes, starts, counts, xyz, vi, local, section, slots, tags, anchors)

    def loops(faces):
        return np.repeat(starts[faces] - np.cumsum(counts[faces]) + counts[faces],
                         counts[faces]) + np.arange(counts[faces].sum())

    metal = [i for i, mat in enumerate(me.materials) if _recipe(mat) == 'metal']
    local[loops(np.isin(slots, metal)), 2] = 0
    _drainage(what, place, loops, xyz, vi, local)
    _fittings(what, place, loops, xyz, vi, local, section, starts, counts)
    _awnings(me, what, place, loops, counts, slots, surfaces, local, section)
    _replacement(me, what, place, loops, xyz, vi, counts, section)

    # One physical block, one mineral face. No second procedural bond across it.
    dressed = np.isin(slots, [i for i, s in enumerate(surfaces) if s == 'tooled'])
    blocks = dressed & np.isin(what, [WHAT['wall'], WHAT['plinth']])
    if blocks.any():
        ids = loops(blocks)
        p = xyz[vi[ids]]
        # Continue across the facets of a fractured face and around its bevel.
        local[ids, 0] = p[:, 0] + p[:, 1]
        local[ids, 1] = p[:, 2]
        section[blocks, 2] = 1


def _drainage(what, place, loops, xyz, vi, local):
    from ..core.building_pieces import WHAT
    # The upper ring of a pipe marks the outlet. Project one replacement
    # strip and its tail in the same frame on both sides of the gap.
    drained = np.isin(what, [WHAT['tiles'], WHAT['gutter'], WHAT['downpipe']])
    if drained.any():
        ids = loops(drained)
        p = xyz[vi[ids]]
        local[ids] = 0
        for slot in np.unique(place[what == WHAT['downpipe']]):
            pipe = xyz[vi[loops((what == WHAT['downpipe']) & (place == slot))]]
            z = pipe[:, 2].max()
            centre = pipe[pipe[:, 2] > z-.001, :2].mean(axis=0)
            below = pipe[pipe[:, 2] < z-.6, :2]
            if not len(below):
                continue
            outward = centre - below.mean(axis=0)
            length = np.linalg.norm(outward)
            if length < .03:
                continue
            dx, dy = outward/length
            delta = p[:, :2] - centre
            across = delta @ (dy, -dx)
            inside = delta @ (dx, dy)
            height = p[:, 2] - z
            hit = (np.abs(across) < 1.) & (np.abs(inside) < .75) & (height > -.55) & (height < .8)
            local[ids[hit]] = np.column_stack((across[hit], height[hit], np.ones(hit.sum())))


def _fittings(what, place, loops, xyz, vi, local, section, starts, counts):
    from ..core.building_pieces import WHAT
    # Anchor the rub to the outside of the actual 40 x 202 mm lock plate.
    # A missing plate (e.g. a sliding leaf) means no rub.
    grips = (what == WHAT['handle']) & (counts == 4)
    plate = np.flatnonzero(grips)
    corners = starts[plate, None] + np.arange(4)
    tall = np.ptp(xyz[vi[corners], 2], axis=1)
    for f in plate[(tall > .18) & (tall < .22)]:
        p = xyz[vi[starts[f]:starts[f]+4]]
        side = p[np.argmax(np.linalg.norm(p[:, :2]-p[0, :2], axis=1)), :2] - p[0, :2]
        if not .035 < np.linalg.norm(side) < .045:
            continue
        sel = (place == place[f]) & (what == WHAT['door']) & (counts == 4)
        ids = loops(sel)
        rel = xyz[vi[ids]] - p.mean(0)
        local[ids, 0] = rel[:, :2] @ (side/np.linalg.norm(side))
        local[ids, 1] = rel[:, 2] - .037
        # The bottom of a raised panel is not the bottom of the leaf.
        local[ids, 2] = np.maximum(0, rel[:, 2] + 1.011)
        section[sel, 2] = -1
        ids = loops((place == place[f]) & (what == WHAT['handle']))
        # The lever is 1048 mm above threshold. A kick plate remains untouched.
        centre = p[:, 2].mean() + .037
        tz = np.abs(xyz[vi[ids], 2] - centre)
        local[ids, 2] = -np.minimum(.1, tz + .001)
    ids = loops(what == WHAT['bell'])
    if len(ids):
        local[ids, 2] = -.007


def _awnings(me, what, place, loops, counts, slots, surfaces, local, section):
    from ..core.building_pieces import WHAT
    # A continuous cut across the hanging skirt. The skin uses nine rows,
    # eight spans per panel. A hood uses seventeen rows and 1.35 times u.
    canvas = (what == WHAT['awning']) & np.isin(slots, [i for i, s in enumerate(surfaces) if s == 'awning'])
    if canvas.any() and me.uv_layers.active:
        uv = np.empty((len(local), 2), np.float32)
        me.uv_layers.active.uv.foreach_get('vector', uv.ravel())
        for slot in np.unique(place[canvas]):
            faces = canvas & (place == slot) & (counts == 4)
            ids = loops(faces)
            if not len(ids):
                continue
            coords = uv[ids].reshape(-1, 4, 2)
            spans = np.ptp(coords, axis=1)
            cloth = (spans[:, 0] > .01) & (spans[:, 1] > .006)
            if not cloth.any():
                continue
            faces = np.flatnonzero(faces)[cloth]
            ids = ids.reshape(-1, 4)[cloth].ravel()
            u, v = uv[ids].T
            width = np.ptp(u)
            if width < .42:
                continue
            # The skirt is mapped with vertical height, unlike the slope.
            hood = np.isclose(v, 1.28).sum() >= 16
            pitch = .32 if hood else width / max(1, round(width/1.16))
            phase = v if hood else u-u.min()
            local[ids, 0] = u-u.min()
            local[ids, 1] = v
            local[ids, 2] = .5+.5*np.cos(2*np.pi*phase/pitch)
            section[faces, 0] = width
            section[faces, 1] = v.max()


def _replacement(me, what, place, loops, xyz, vi, counts, section):
    from ..core.building_pieces import WHAT
    # Do not halve a single leaf. Use a real gap between two banks of
    # boards. Keep the per-member anchor for grain and local paint loss.
    shutters = what == WHAT["shutter"]
    house = me.attributes.get(BL.HOUSE)
    for slot in np.unique(place[shutters]):
        faces = shutters & (place == slot)
        f = int(np.argmax(faces))
        if house is None or house.data[f].vector[2] > .18:
            continue
        ids = loops(faces)
        p = xyz[vi[ids], :2]
        axis = np.ptp(p, axis=0).argmax()
        u = np.sort(p[:, axis])
        split = np.diff(u).argmax()
        if u[split+1]-u[split] < .009 or min(u[split]-u[0], u[-1]-u[split+1]) < .16:
            continue
        mid = np.maximum.reduceat(p[:, axis], counts[faces].cumsum()-counts[faces])
        section[np.flatnonzero(faces)[mid <= u[split]], 2] += 2
        break


def close_mesh(me, age="lived", *, varied=True):
    """Dress a joined close copy, never the shared library or a saved material."""
    from .buildings import SLOT
    from ..core.building_pieces import STEP, WHAT
    if not len(me.polygons) or not len(me.materials):
        return
    house = me.attributes.get(BL.HOUSE)
    number = house.data[0].vector[0] if house else 0
    slots = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", slots)
    what = np.full_like(slots, -1)
    if SLOT in me.attributes:
        me.attributes[SLOT].data.foreach_get("value", what)
        what %= STEP
    # Resolve each used combination once. Reuse the old index where possible.
    # The unmodified clear material stays available for the inward sheet.
    for i, old in enumerate(list(me.materials)):
        if old is None or old.get("fr_house_close"):
            continue
        lid, _, rgb = old.get("fr_house_key", "").partition(":")
        look = BL.LOOK.get(lid)
        surface = BL.finish(lid, number) if varied else ""
        by_tag = {}
        clear = old.name == "FR building panel glass"
        if not varied and (clear or look and look.recipe == "plastic"):
            continue
        if clear:
            field, choice = "panel", "glass"
            surface = "pane"
            by_tag = {WHAT["rail"]: "guard", WHAT["balcony"]: "guard"}
        elif old.name.startswith("FR building cloth "):
            field, choice = "cloth", old.name.removeprefix("FR building cloth ")
            if varied:
                by_tag = {WHAT["awning"]: "awning"}
        elif varied and lid == "ridge_tiles":
            field, choice = "ridge", lid + (" #" + rgb if rgb else "")
            by_tag = {WHAT["tiles"]: "tile"}
        elif look and look.recipe in BL.CLOSE_RECIPES:
            field, choice = look.fits[0], lid + (" #" + rgb if rgb else "")
            if look.recipe == "cast":
                by_tag = {WHAT["step"]: "step", WHAT["ledge"]: "sill"}
                if varied and lid == "sill_stone":
                    # The exposed bed stays granular. The blocks share their
                    # shading graph even though the cutter supplied six tints.
                    surface = "block" if rgb == "797268" else surface or "block"
            elif varied and look.recipe == "glass_room":
                by_tag = {WHAT['box']: 'interior'}
        else:
            continue
        indices = np.flatnonzero(slots == i)
        first = not clear
        if not varied and by_tag:
            # 1018u kept this slot even if every face was a step or sill.
            me.materials[i] = material(field, choice, old.get("fr_house_age", age), close=True, varied=False)
            first = False
        for tag, finish in [*by_tag.items(), (None, surface)]:
            hit = indices[what[indices] == tag] if tag is not None else indices
            if tag is not None:
                indices = indices[what[indices] != tag]
            # Older callers supply a palette, including spare slots.
            if not len(hit) and (not first or tag is not None):
                continue
            replacement = material(field, choice, old.get("fr_house_age", age), close=True, surface=finish, varied=varied)
            if first:
                me.materials[i] = replacement
                first = False
            else:
                k = me.materials.find(replacement.name)
                if k < 0:
                    k = len(me.materials)
                    me.materials.append(replacement)
                slots[hit] = k
    me.polygons.foreach_set("material_index", slots)
    recipes = {"wood_piece", "painted_wood", "louvre", "door_panel", "board_leaf", "steel", "plastic", "alu", "metal"}
    if not varied:
        recipes -= {"plastic", "alu", "metal"}
    members = np.array([_recipe(m) in recipes for m in me.materials])
    measured = {"pane", "guard", "tile", "awning", "tooled"}
    if members.any() or any(_surface(m) in measured for m in me.materials):
        _sections(me, members, varied=varied)


def set_hour(scene, hour: float, sun_el: float | None = None) -> tuple:
    """How many windows are lit at a clock time: written on the scene. ``sun_el`` = the sun's height (None: the app's
    weather, without it 6 o'clock to 18 o'clock is day)."""
    if sun_el is None:
        sun_el = scene.get(weather_core.prop("sun_el"))
    if sun_el is None:
        sun_el = 30.0 if 6.0 < float(hour) % 24.0 < 18.0 else -30.0
    share = BL.lit(hour, float(sun_el))
    scene[BL.LIT] = share
    return share


def add_close(b, name="", collection=None):
    """1018c's nearest house, with its own close surfaces on a joined copy.

    Only the caller chooses distance. The regular building library may still be in use
    by a full house in the very same shot, so none of its meshes can be edited in place.
    """
    from . import buildings
    obs = buildings._add(b, "close", name, collection, joined=True)
    close_mesh(obs[0].data, buildings.AGE.get(b.care, "lived"), varied=b.made.get("varied", False))
    return obs
