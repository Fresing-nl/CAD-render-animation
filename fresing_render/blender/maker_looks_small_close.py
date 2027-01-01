"""The Close-up forms of the small things outside a workshop in the scene (task 0860c round 2): their looks and the swap.

- ``material(name)`` – the looks for 0.5 – 5 m, from numbers only (no picture, nothing that repeats): paint with orange peel,
  chips at its edges and dust on top; zinc with its spangle; moulded plastic; brass, copper, rubber, cable, sealant, cast iron,
  concrete; what rain washed down. Edges and corners are found by Cycles' Bevel and Ambient Occlusion nodes; EEVEE has
  neither and shows the same look without the chips along the edges.
- ``show(scene, picks)`` – makes the Close-up objects of the picked things and takes the same things out of the Normal part and
  its lamps (a spare mesh each; the real ones stay untouched). ``hide(scene)`` – everything as before. Never while modelling:
  only for the standalone picture tool. The app uses the fitting source below (0918) and never swaps meshes.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import ral
from ..core import workshop as W
from ..core import workshop_wall_fittings as S

TAG = "fr_ws_close"                 # a Close-up object: its building's part name
WAS = "fr_ws_close_was"             # on an object whose thinned stand-in mesh is shown: its real mesh's name
PREFIX = "FR fitting "
RUNS = ("rust", "dirt", "lime")


# ----------------------------------------------------------------------------------------------------------------------
# looks
# ----------------------------------------------------------------------------------------------------------------------

#: Reference strengths in the approved plates. See condition.workshop_numbers.
WEAR = ("paint", "rust", "faded", "dirt", "dust", "grease")
READY = {"new": dict.fromkeys(WEAR, 0.0),
         "nearly": dict(paint=0.08, rust=0.02, faded=0.05, dirt=0.06, dust=0.10, grease=0.0),
         "used": dict(paint=0.36, rust=0.30, faded=0.30, dirt=0.32, dust=0.38, grease=0.20),
         "worn": dict(paint=0.72, rust=0.72, faded=0.70, dirt=0.72, dust=0.70, grease=0.50)}
FULL = 0.7                                                   # the number at which a look is as worn as it was drawn


def set_wear(ob, numbers) -> None:
    """``numbers`` = {name: 0 … 1} or a name of ``READY``."""
    from ..core import condition as CO
    if isinstance(numbers, str):
        amounts = CO.amounts("THING", {"new": "NEW", "nearly": "NEARLY", "used": "SLIGHT", "worn": "WORN"}[numbers])
    else:
        amounts = dict.fromkeys(CO.KEYS, 0.0)
        for name, sample in READY["used"].items():
            k = {"paint": "edge", "faded": "fade"}.get(name, name)
            amounts[k] = float(np.interp(numbers.get(name, 0.0), [0, sample, FULL],
                                         [0, CO.amounts("THING", "SLIGHT")[k], CO.amounts("THING", "WORN")[k]]))
    for k, v in CO.vectors(amounts).items():
        ob[k] = v


def _w(t, name: str, x=None):
    from . import condition, materials
    if not hasattr(t, "wear"):
        t.wear = condition.workshop_numbers(materials._Nodes(t.nt), READY["used"], FULL)
    had = t.wear
    return had[name] if x is None else t.m("MULTIPLY", x, had[name], clamp=True)


def _starts(t, name: str, noise, a: float, b: float, reach: float = 0.16):
    """What appears in patches where ``noise`` passes a … b: fewer and smaller the lower the number is, none at 0."""
    w = _w(t, name)
    return t.m("MULTIPLY", t.rng(t.m("ADD", noise, t.m("MULTIPLY", t.m("SUBTRACT", w, 1.0), reach)), a, b), t.rng(w, 0.0, 0.05))


def _mask(t, wide: float, crevice: float = 0.03):
    """(0 … 1 at outer edges, 0 … 1 in corners and gaps)."""
    b = t.n("ShaderNodeBevel", _samples=4, Radius=wide)
    g = t.n("ShaderNodeNewGeometry")
    d = t.n("ShaderNodeVectorMath", _operation="DOT_PRODUCT")
    t.put(d.inputs[0], b.outputs["Normal"])
    t.put(d.inputs[1], g.outputs["Normal"])
    ao = t.n("ShaderNodeAmbientOcclusion", _samples=6, _only_local=True, Distance=crevice).outputs["AO"]
    deep = t.rng(ao, 0.95, 0.45)
    edge = t.m("MULTIPLY", t.rng(d.outputs["Value"], 0.995, 0.90), t.m("SUBTRACT", 1.0, deep, clamp=True))
    return edge, deep


def _up(t):
    n = t.n("ShaderNodeSeparateXYZ", Vector=t.n("ShaderNodeNewGeometry").outputs["Normal"])
    return t.rng(n.outputs["Z"], 0.35, 0.95)


def _place(t):
    """Where on the thing, in metres, and its height over the building's floor."""
    o = t.obj()
    return o, t.n("ShaderNodeSeparateXYZ", Vector=o).outputs["Z"]


def _mul(t, o, s):
    n = t.n("ShaderNodeVectorMath", _operation="MULTIPLY")
    t.put(n.inputs[0], o)
    n.inputs[1].default_value = s
    return n.outputs[0]


def _dust(t, col, rough, o, deep, amount=1.0):
    """Dust on what faces up, dirt in the corners, a slow change of tone, grease that hands and hinges leave."""
    lin = _lin
    n = t.noise(o, 9.0, 4.0, 0.62)
    top = t.m("MULTIPLY", _up(t), _w(t, "dust", t.rng(n, 0.30, 0.72, 0.18, 0.62 * amount)))
    col = t.mix(top, col, lin((0.47, 0.43, 0.37)))
    dirt = t.m("MULTIPLY", deep, _w(t, "dirt", t.rng(t.noise(o, 31.0, 3.0, 0.6), 0.25, 0.65, 0.25, 0.75 * amount)))
    col = t.mix(dirt, col, lin((0.16, 0.145, 0.125)))
    tone = t.rng(t.noise(o, 2.3, 3.0, 0.55), 0.3, 0.7, -0.07, 0.05)
    col = t.scale_col(col, t.m("ADD", 1.0, t.m("MULTIPLY", tone, _w(t, "dirt"))))
    oily = t.m("MAXIMUM", t.m("MULTIPLY", deep, 0.8), t.rng(t.noise(o, 13.0, 5.0, 0.68), 0.60, 0.70))
    oily = _w(t, "grease", t.m("MULTIPLY", oily, 0.55 * amount))
    col = t.mix(oily, col, lin((0.075, 0.062, 0.045)))
    rough = t.m("SUBTRACT", rough, t.m("MULTIPLY", oily, 0.25), clamp=True)
    return col, t.m("ADD", rough, t.m("MULTIPLY", t.m("MAXIMUM", top, dirt), 0.35), clamp=True)


def _lin(c):
    return tuple(ral.srgb_to_linear(x) for x in c)


def _colour(text: str) -> tuple:
    p = ral.parse_colour(text)
    return tuple(p[1]) if p else (0.5, 0.5, 0.5)


def _over(t, f, a, b):
    """A number: a where f = 0, b where f = 1."""
    return t.m("ADD", t.m("MULTIPLY", t.m("SUBTRACT", b, a) if not all(isinstance(q, (int, float)) for q in (a, b)) else b - a, f), a)


def _paint(t, c, scraped=False, tape=False):
    o, z = _place(t)
    edge, deep = _mask(t, 0.0022)
    col = _lin(c)
    fine, mid = t.noise(o, 210.0, 4.0, 0.62), t.noise(o, 38.0, 4.0, 0.6)
    # chips: along the edges, a few on the faces
    spots = t.m("ADD", t.m("MULTIPLY", edge, 0.30), t.m("ADD", t.m("MULTIPLY", fine, 0.45), t.m("MULTIPLY", mid, 0.55)))
    chip = _starts(t, "paint", spots, 0.735, 0.755)
    if scraped:                                              # a bumper's height: long level scrapes down to the steel
        band = t.m("MULTIPLY", t.rng(z, 0.20, 0.34, smooth=True), t.rng(z, 0.72, 0.56, smooth=True))
        s = t.noise(_mul(t, o, (2.2, 2.2, 130.0)), 1.0, 4.0, 0.65)
        where = t.noise(_mul(t, o, (7.0, 7.0, 9.0)), 1.0, 2.0, 0.5)
        rub = t.m("MULTIPLY", band, t.m("MULTIPLY", _starts(t, "paint", where, 0.47, 0.62, 0.13), t.rng(s, 0.50, 0.58)))
        chip = t.m("MAXIMUM", chip, rub)
    orange = t.m("MULTIPLY", t.noise(o, 420.0, 1.5, 0.5), 0.00010 if not tape else 0.00004)
    if tape:
        grid = t.n("ShaderNodeTexVoronoi", Vector=_mul(t, o, (1.0, 1.0, 1.0)), Scale=360.0).outputs["Distance"]
        orange = t.m("MULTIPLY", grid, 0.00012)
    normal = t.bump(t.m("SUBTRACT", orange, t.m("MULTIPLY", chip, 0.00018)))
    pale = _w(t, "faded", t.m("ADD", t.rng(t.noise(o, 5.0, 3.0, 0.55), 0.3, 0.7, 0.02, 0.16), t.m("MULTIPLY", _up(t), 0.08)))
    base = t.mix(pale, col, _lin((0.72, 0.72, 0.70)))        # the sun takes colour and gloss
    rough = t.m("ADD", 0.31, _w(t, "faded", t.rng(t.noise(o, 17.0, 3.0, 0.6), 0.3, 0.7, 0.05, 0.19)))
    base, rough = _dust(t, base, rough, o, deep)
    # what rain left on upright faces: thin runs, thicker here and there
    wet = t.m("MULTIPLY", t.rng(t.noise(_mul(t, o, (70.0, 70.0, 1.6)), 1.0, 4.0, 0.6), 0.50, 0.70),
              t.rng(t.noise(o, 3.1, 3.0, 0.6), 0.36, 0.66, 0.05, 0.34))
    wet = _w(t, "dirt", wet)
    base = t.mix(t.m("MULTIPLY", wet, t.m("SUBTRACT", 1.0, _up(t), clamp=True)), base, _lin((0.27, 0.24, 0.20)))
    rusty = _starts(t, "rust", t.noise(o, 95.0, 3.0, 0.6), 0.40, 0.56, 0.3)
    bare = t.mix(rusty, _lin((0.46, 0.46, 0.45)), _lin((0.33, 0.17, 0.085)))
    halo = t.m("MULTIPLY", _starts(t, "rust", t.m("MINIMUM", spots, t.m("ADD", spots, t.m("MULTIPLY", t.m("SUBTRACT", _w(t, "paint"), 1.0), 0.16))), 0.70, 0.735), 0.35)
    base = t.mix(halo, base, _lin((0.36, 0.25, 0.17)))
    return t.bsdf(t.mix(chip, base, bare), _over(t, chip, rough, 0.62), 0.0, normal)


def _galv(t, c=None):
    """Hot-dip zinc: flakes 5 – 25 mm across in slightly different greys, dull with age, white bloom in the corners."""
    o, _z = _place(t)
    edge, deep = _mask(t, 0.0016)
    warp = t.n("ShaderNodeVectorMath", _operation="ADD")
    t.put(warp.inputs[0], o)
    t.put(warp.inputs[1], _mul(t, t.n("ShaderNodeTexNoise", Vector=o, Scale=70.0, Detail=3.0).outputs["Color"], (0.012, 0.012, 0.012)))
    v = t.n("ShaderNodeTexVoronoi", Vector=warp.outputs[0], Scale=120.0, Randomness=1.0)
    tone = t.n("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs["Red"]
    col = t.scale_col(_lin((0.655, 0.67, 0.68)), t.rng(tone, 0.0, 1.0, 0.90, 1.05))
    age = _w(t, "faded", t.rng(t.noise(o, 6.0, 4.0, 0.6), 0.35, 0.68, 0.15, 1.0))
    col = t.mix(t.m("MULTIPLY", age, 0.5), col, _lin((0.52, 0.53, 0.53)))
    white = t.m("MULTIPLY", deep, _starts(t, "rust", t.noise(o, 44.0, 4.0, 0.65), 0.42, 0.62))
    white = t.m("MULTIPLY", white, 0.8)
    col = t.mix(white, col, _lin((0.80, 0.80, 0.78)))
    rough = t.m("ADD", t.rng(tone, 0.0, 1.0, 0.30, 0.37), t.m("MULTIPLY", age, 0.20))
    col, rough = _dust(t, col, rough, o, deep, 0.7)
    speck = _starts(t, "rust", t.m("ADD", t.noise(o, 160.0, 3.0, 0.6), t.m("MULTIPLY", edge, 0.10)), 0.735, 0.76)
    col = t.mix(speck, col, _lin((0.36, 0.20, 0.11)))
    p = t.n("ShaderNodeBsdfPrincipled")
    t.put(p.inputs["Base Color"], col)
    t.put(p.inputs["Roughness"], rough)
    t.put(p.inputs["Metallic"], t.m("SUBTRACT", 0.82, t.m("ADD", t.m("MULTIPLY", white, 0.7), speck), clamp=True))
    t.put(p.inputs["Normal"], t.bump(t.m("MULTIPLY", t.noise(o, 150.0, 2.0, 0.5), 0.00006)))
    return p.outputs["BSDF"]


def _metal(t, c, rough, tarnish=None, grain=0.00003):
    o, _z = _place(t)
    _edge, deep = _mask(t, 0.0012, 0.012)
    n = t.noise(o, 60.0, 4.0, 0.62)
    col = t.scale_col(_lin(c), t.m("ADD", 1.0, t.m("MULTIPLY", t.rng(n, 0.3, 0.7, -0.14, 0.06), _w(t, "faded"))))
    r = t.rng(t.noise(o, 130.0, 3.0, 0.6), 0.3, 0.7, rough * 0.70, rough * 0.90)
    r = t.m("ADD", r, _w(t, "faded", 0.25 * rough))
    if tarnish is not None:                                  # age: darker all over, its colour in the corners
        col = t.mix(_w(t, "faded", t.rng(n, 0.42, 0.66, 0.05, 0.60)), col, _lin(tuple(x * 0.62 for x in c)))
        green = t.m("MULTIPLY", t.m("MAXIMUM", deep, t.rng(t.noise(o, 85.0, 4.0, 0.6), 0.60, 0.72)), _starts(t, "rust", n, 0.35, 0.6, 0.2))
        col = t.mix(t.m("MULTIPLY", green, 0.75), col, _lin(tarnish))
        r = t.m("ADD", r, t.m("MULTIPLY", green, 0.4), clamp=True)
    col, r = _dust(t, col, r, o, deep, 0.5)
    return t.bsdf(col, r, 0.92, t.bump(t.m("MULTIPLY", t.noise(o, 700.0, 2.0, 0.5), grain)))


def _plastic(t, c, rough=0.46, grain=0.00007):
    """Moulded: a fine grain, bleached where the sun gets, scuffs that whiten it, dirt from below."""
    o, z = _place(t)
    edge, deep = _mask(t, 0.0030)
    col = t.mix(_w(t, "faded", t.m("MULTIPLY", _up(t), t.rng(t.noise(o, 3.0, 3.0, 0.5), 0.3, 0.7, 0.05, 0.22))), _lin(c), _lin((0.62, 0.62, 0.60)))
    s = t.noise(_mul(t, o, (60.0, 60.0, 9.0)), 1.0, 4.0, 0.68)
    s2 = t.noise(_mul(t, o, (8.0, 8.0, 150.0)), 1.0, 4.0, 0.68)
    where = t.noise(o, 6.0, 2.0, 0.5)
    scuff = t.m("MULTIPLY", t.m("MAXIMUM", t.rng(s, 0.62, 0.68), t.rng(s2, 0.62, 0.68)), t.m("MULTIPLY", _starts(t, "paint", where, 0.40, 0.62, 0.22), 0.42))
    scuff = t.m("MAXIMUM", scuff, t.m("MULTIPLY", edge, t.m("MULTIPLY", _starts(t, "paint", t.noise(o, 80.0, 3.0, 0.6), 0.40, 0.60, 0.25), 0.40)))
    col = t.mix(scuff, col, t.scale_col(t.mix(0.35, _lin(c), _lin((0.75, 0.75, 0.73))), 1.25))
    r = t.m("ADD", t.m("ADD", rough * 0.88, _w(t, "faded", t.rng(t.noise(o, 22.0, 3.0, 0.6), 0.3, 0.7, 0.0, rough * 0.35))), t.m("MULTIPLY", scuff, 0.2), clamp=True)
    col, r = _dust(t, col, r, o, deep)
    foot = t.m("MULTIPLY", t.rng(z, 0.42, 0.02, smooth=True), _w(t, "dirt", t.rng(t.noise(o, 26.0, 4.0, 0.7), 0.35, 0.70, 0.05, 0.55)))
    col = t.mix(foot, col, _lin((0.30, 0.265, 0.22)))
    return t.bsdf(col, r, 0.0, t.bump(t.m("MULTIPLY", t.noise(o, 900.0, 2.0, 0.55), grain)))


def _rubber(t, c=(0.055, 0.055, 0.058), rough=0.62, dusty=0.9):
    o, _z = _place(t)
    _edge, deep = _mask(t, 0.002)
    col = t.scale_col(_lin(c), t.m("ADD", 1.0, _w(t, "faded", t.rng(t.noise(o, 40.0, 4.0, 0.6), 0.3, 0.7, 0.0, 0.7))))
    col, r = _dust(t, col, rough, o, deep, dusty)
    return t.bsdf(col, r, 0.0, t.bump(t.m("MULTIPLY", t.noise(o, 600.0, 3.0, 0.6), 0.00008)))


def _concrete(t):
    o, _z = _place(t)
    edge, deep = _mask(t, 0.006, 0.05)
    n, f = t.noise(o, 14.0, 5.0, 0.65), t.noise(o, 260.0, 3.0, 0.6)
    col = t.scale_col(_lin((0.60, 0.585, 0.55)), t.m("ADD", t.rng(n, 0.3, 0.7, 0.96, 1.08), t.m("MULTIPLY", t.rng(n, 0.3, 0.7, -0.24, 0.04), _w(t, "dirt"))))
    pore = t.n("ShaderNodeTexVoronoi", Vector=o, Scale=95.0).outputs["Distance"]
    hole = t.m("MULTIPLY", t.rng(pore, 0.16, 0.10), t.rng(t.noise(o, 23.0, 2.0, 0.5), 0.46, 0.60))
    col = t.mix(t.m("MULTIPLY", hole, 0.7), col, _lin((0.20, 0.19, 0.17)))
    sand = t.n("ShaderNodeSeparateColor", Color=t.n("ShaderNodeTexVoronoi", Vector=o, Scale=420.0).outputs["Color"]).outputs["Red"]
    col = t.scale_col(col, t.rng(sand, 0.0, 1.0, 0.90, 1.08))
    moss = t.m("MULTIPLY", t.m("MAXIMUM", deep, t.m("MULTIPLY", edge, 0.6)), t.m("MULTIPLY", _starts(t, "dirt", t.noise(o, 38.0, 4.0, 0.65), 0.44, 0.60, 0.22), 0.8))
    col = t.mix(moss, col, _lin((0.21, 0.235, 0.12)))
    h = t.m("ADD", t.m("MULTIPLY", f, 0.0005), t.m("SUBTRACT", t.m("MULTIPLY", n, 0.0015), t.m("MULTIPLY", hole, 0.0012)))
    return t.bsdf(col, t.rng(n, 0.3, 0.7, 0.80, 0.94), 0.0, t.bump(h))


def _iron(t):
    """Cast iron: black paint over sand-cast skin, rust where it is worn."""
    o, z = _place(t)
    edge, deep = _mask(t, 0.0030)
    n, f = t.noise(o, 48.0, 5.0, 0.62), t.noise(o, 420.0, 3.0, 0.6)
    worn = _starts(t, "rust", t.m("ADD", n, t.m("ADD", t.m("MULTIPLY", edge, 0.15), t.m("MULTIPLY", t.rng(z, 0.12, 0.0), 0.10))), 0.60, 0.68, 0.20)
    rust = t.mix(t.rng(f, 0.35, 0.65), _lin((0.24, 0.115, 0.06)), _lin((0.46, 0.25, 0.12)))
    col = t.mix(worn, _lin((0.125, 0.13, 0.135)), rust)
    col, r = _dust(t, col, _over(t, worn, 0.42, 0.88), o, deep, 0.8)
    return t.bsdf(col, r, 0.0, t.bump(t.m("ADD", t.m("MULTIPLY", f, 0.00035), t.m("MULTIPLY", n, 0.0004))))


def _leaf(t):
    o, _z = _place(t)
    n = t.noise(o, 90.0, 3.0, 0.6)
    col = t.mix(t.rng(n, 0.35, 0.65), _lin((0.42, 0.25, 0.11)), _lin((0.30, 0.155, 0.075)))
    lies = t.m("GREATER_THAN", _w(t, "dirt"), 0.4)          # a new gully has no leaves on it
    return t.mix_shader(lies, t.n("ShaderNodeBsdfTransparent").outputs[0], t.bsdf(col, 0.62, 0.0, t.bump(t.m("MULTIPLY", n, 0.0008))))


def _run(t, what: str):
    """Rust, dirt or lime that rain drew down: uv 0 … 1, its source at the top; see-through between the drips."""
    u, v, _ = t.uv()
    o = t.obj()
    long = t.noise(_mul(t, o, (55.0, 55.0, 1.3)), 1.0, 4.0, 0.62)
    side = t.m("PINGPONG", u, 0.5)
    wander = t.m("ADD", side, t.m("MULTIPLY", t.m("SUBTRACT", t.noise(_mul(t, o, (9.0, 9.0, 5.0)), 1.0, 3.0, 0.6), 0.5), 0.30))
    width = t.rng(wander, 0.06, 0.40, smooth=True)
    fade = t.m("POWER", t.m("MAXIMUM", v, 0.0), 1.5 if what != "dirt" else 1.1)
    strong = {"rust": 0.72, "dirt": 0.42, "lime": 0.55}[what]
    a = t.m("MULTIPLY", t.m("MULTIPLY", width, fade), t.rng(long, 0.40, 0.66, 0.06, strong))
    a = _w(t, "rust" if what == "rust" else "dirt", t.m("MULTIPLY", a, t.rng(v, 1.0, 0.985)))
    c = {"rust": (0.42, 0.215, 0.095), "dirt": (0.15, 0.14, 0.125), "lime": (0.80, 0.80, 0.77)}[what]
    col = t.scale_col(_lin(c), t.rng(t.noise(o, 60.0, 3.0, 0.6), 0.3, 0.7, 0.75, 1.2))
    clear = t.n("ShaderNodeBsdfTransparent").outputs[0]
    return t.mix_shader(a, clear, t.bsdf(col, 0.85))


def _dark(t):
    return t.bsdf(_lin((0.045, 0.045, 0.047)), 0.85)


PLAIN = {
    "galv": _galv, "concrete": _concrete, "iron": _iron, "dark": _dark, "leaf": _leaf, "rubber": _rubber,
    "steel": lambda t: _metal(t, (0.70, 0.705, 0.71), 0.30), "alu": lambda t: _metal(t, (0.77, 0.78, 0.79), 0.40),
    "brass": lambda t: _metal(t, (0.74, 0.56, 0.27), 0.30, (0.30, 0.40, 0.33)),
    "copper": lambda t: _metal(t, (0.70, 0.40, 0.26), 0.34, (0.27, 0.45, 0.38)),
    "cable": lambda t: _rubber(t, (0.075, 0.075, 0.08), 0.48, 0.35), "seal": lambda t: _rubber(t, (0.50, 0.50, 0.49), 0.55)}


def material(name: str):
    """The Close-up look ``name`` (``core/workshop_small_close.py`` lists them), made once."""
    from . import maker_looks as ML
    if name == "logo":
        from . import maker_looks_small as MS
        return bpy.data.materials.get(MS.LOGO) or material("paint RAL 9016")
    m = bpy.data.materials.get(PREFIX + name)
    if m is not None and m.library is None:
        return m
    m = bpy.data.materials.new(PREFIX + name)
    t = ML.T(m)
    head, _, rest = name.partition(" ")
    if name in PLAIN:
        sh = PLAIN[name](t)
    elif name in RUNS:
        sh = _run(t, name)
        m.surface_render_method = "BLENDED"
    elif head == "scraped":
        sh = _paint(t, _colour(rest.replace("tape ", "")), True, rest.startswith("tape "))
    elif head == "tape":
        sh = _paint(t, _colour(rest), tape=True)
    elif head == "plastic":
        sh = _plastic(t, _colour(rest))
    else:
        sh = _paint(t, _colour(rest))
    t.out(sh)
    m.diffuse_color = (*(_lin(_colour(rest)) if rest else (0.4, 0.4, 0.4)), 1.0)
    return m


# ----------------------------------------------------------------------------------------------------------------------
# the swap
# ----------------------------------------------------------------------------------------------------------------------

def mesh_of(name: str, parts, lamp=None, number=0):
    """One mesh of ``core.workshop_small_close.shape``'s pieces; ``lamp`` = the ``core.lamps.Lamp`` its glass belongs to."""
    from . import lamps as BL
    n = sum(len(p.V) for p in parts)
    me = bpy.data.meshes.new(name)
    V, N = np.concatenate([p.V for p in parts]), np.concatenate([p.N for p in parts])
    off = np.cumsum([0] + [len(p.V) for p in parts])
    F = np.concatenate([p.T + o for p, o in zip(parts, off)])
    me.vertices.add(n)
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(3 * len(F))
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(F), 3, dtype=np.int32))
    slot = np.repeat(np.arange(len(parts)), [len(p.T) for p in parts])
    for p in parts:
        me.materials.append(BL.material(lamp.kind, p.mat[5:], lamp.fn) if p.mat.startswith("lamp:") else material(p.mat))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    if any(p.uv is not None for p in parts):
        uv = np.concatenate([p.uv if p.uv is not None else np.zeros((len(p.V), 2)) for p in parts])
        me.uv_layers.new(name="run").data.foreach_set("uv", uv[F.ravel()].astype(np.float32).ravel())
    if lamp is not None:
        from ..core import lamps as LC
        for key, row in (("fr_lamp_o", lamp.at), ("fr_lamp_d", LC.frame(lamp.aim)[0]), ("fr_lamp_i", (number, lamp.radius, lamp.strip))):
            me.attributes.new(key, "FLOAT_VECTOR", "FACE").data.foreach_set("vector", np.tile(np.asarray(row, np.float32), len(F)))
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    return me


def items(scene) -> dict:
    """{building's part name: [(kind, the middle of its boxes, half its largest size)]} – what a chooser goes by."""
    from . import maker_workshop as MW
    ws = MW.get(scene)
    out: dict = {}
    if ws is None or MW.detail(scene) != "full":
        return out
    T = W._Topo(ws)
    for key, rid in S._wanted(T):
        S.build(T, key)
        rows = []
        for it in S.layout(T, key).items:
            P = np.array([(x, y, z) for ring, z0, z1 in it.solid for x, y in ring for z in (z0, z1)])
            lo, hi = P.min(0), P.max(0)
            rows.append((it.close[0], tuple((lo + hi) / 2), float(np.linalg.norm(hi - lo) / 2)))
        out[f"small {rid}"] = rows
    return out


def show(scene, picks: dict, wear="nearly") -> list:
    """Close-up forms for ``picks`` = {part name: the numbers of its items, as ``items`` lists them}. ``wear`` = a name of
    ``READY`` or six numbers. Returns the objects made."""
    from . import maker_looks_small as MS
    from . import maker_workshop as MW
    from ..core import lamps as LC
    from ..core import workshop_small_close as C
    hide(scene)
    ws, made = MW.get(scene), []
    if ws is None:
        return made
    T, have, lamps = W._Topo(ws), MW.objects(scene), MS.carriers(scene)
    for key, rid in S._wanted(T):
        name = f"small {rid}"
        want = set(picks.get(name, ()))
        if not want or name not in have:
            continue
        S.build(T, key)
        B = S.layout(T, key)
        spare = bpy.data.meshes.new(f"FR {name} rest")       # Normal without them
        MW.write_mesh(spare, S.build(T, key, want))
        _swap(have[name], spare)
        first, gone, carrier = 0, [], lamps.get(name)
        level = T.room_level.get(rid, 0.0)
        for i, it in enumerate(B.items):
            lamp = None
            if i in want:
                if it.lamps:
                    gone.append(first)
                    kind, at, aim, w, h = it.lamps[0]
                    lamp = LC.Lamp("close", kind, (at[0], at[1], at[2] - level), tuple(aim), w, h, round=False)
                parts = [p.moved(t=(0.0, 0.0, -level)) for p in C.shape(T, B, it)]
                for part, tail in (([p for p in parts if p.mat not in RUNS], ""), ([p for p in parts if p.mat in RUNS], " runs")):
                    if not part:
                        continue
                    ob = bpy.data.objects.new(f"FR close {it.close[0]}{tail}", mesh_of(f"FR close {it.close[0]}{tail}", part, None if tail else lamp))
                    ob[TAG] = name
                    set_wear(ob, wear)
                    ob.location = (0.0, 0.0, level)
                    ob.hide_select = True
                    ob.visible_shadow = not tail
                    if lamp is not None and carrier is not None and not tail:
                        for fn in MS.FUNCTIONS:
                            ob[LC.prop(fn)] = carrier.get(LC.prop(fn), LC.OFF)
                    MW.collection(scene).objects.link(ob)
                    made.append(ob)
            first += len(it.lamps)
        if gone and carrier is not None:
            _swap(carrier, _without_lamps(carrier.data, gone))
    return made


def _swap(ob, spare) -> None:
    ob[WAS] = ob.data.name
    ob.data = spare


def _without_lamps(me, gone):
    """A copy of a lamps' mesh without the bodies of the lamps ``gone`` (their lights are objects of their own and stay)."""
    import bmesh
    n = len(me.polygons)
    row = np.empty(3 * n, np.float32)
    me.attributes["fr_lamp_i"].data.foreach_get("vector", row)
    out = np.isin(np.rint(row.reshape(-1, 3)[:, 0]).astype(int), gone)
    new = me.copy()
    bm = bmesh.new()
    bm.from_mesh(new)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(out)[0]], context="FACES")
    bm.to_mesh(new)
    bm.free()
    return new


def hide(scene) -> None:
    """Every Close-up form gone, Normal whole again."""
    from . import maker_looks_small as MS
    from . import maker_workshop as MW
    coll = MW.collection(scene, make=False)
    if coll is None:
        return
    for ob in [o for o in coll.objects if TAG in o]:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for ob in [*MW.objects(scene).values(), *MS.carriers(scene).values()]:
        real = bpy.data.meshes.get(ob.get(WAS, ""))
        if real is not None:
            spare, ob.data = ob.data, real
            if spare.users == 0:
                bpy.data.meshes.remove(spare)
        if WAS in ob:
            del ob[WAS]


def _fittings(ob, _near):
    """The individual fittings on one wall/roof mesh. Only the selected ones are built."""
    from . import close_up, maker_looks_small as MS, maker_workshop as MW
    name = ob.get(MW.TAG, "")
    if not name.startswith("small ") or MW.hand_materials(ob.data) or close_up.PIECE not in ob.data.attributes:
        return []
    scene = next((sc for sc in ob.users_scene if MW.objects(sc).get(name) == ob), None)
    if scene is None or MW.detail(scene) != "full":
        return []
    T = W._Topo(MW.get(scene))
    rid = name.partition(" ")[2]
    key = next((k for k, r in S._wanted(T) if r == rid), None)
    if key is None:
        return []
    part = S.build(T, key)
    if not close_up.same_print(close_up.print_of_points(part.V), close_up.print_of(ob.data)):
        return []
    building = S.layout(T, key)
    lamps = MS.carriers(scene).get(name)
    rows, first = [], 0
    for i, it in enumerate(building.items):
        v = np.array([(x, y, z) for ring, z0, z1 in it.solid for x, y in ring for z in (z0, z1)])
        box = np.stack([v.min(0), v.max(0)])
        recipe = {"part": name, "item": i, "shape": it.close[0], "mesh": ob.data.session_uid}
        # A lamp has two pieces on two objects. Cut its ordinary housing only
        # when its replacement succeeded. The real light keeps its switches.
        other = (lamps, first + 1) if it.lamps and lamps is not None else None
        rows.append(close_up.Thing("fitting", recipe, box=box, piece=i + 1, slots=[],
                                   context=(T, building, it, first), other=other))
        first += len(it.lamps)
    return rows


def _fine(recipe, _have):
    from ..core import lamps as LC, workshop_small_close as C
    T, building, it, first = recipe["context"]
    lamp = None
    if it.lamps:
        kind, at, aim, w, h = it.lamps[0]
        lamp = LC.Lamp("close", kind, tuple(at), tuple(aim), w, h, round=False)
    return mesh_of("FR close " + recipe["shape"], C.shape(T, building, it), lamp, first)


from . import close_up, maker_workshop  # noqa: E402

CLOSE_UP = (close_up.Source("fitting", _fine, tag=maker_workshop.TAG, things=_fittings),)
