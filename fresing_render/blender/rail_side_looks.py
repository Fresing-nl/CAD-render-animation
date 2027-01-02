"""The looks of a platform (task 0904f2): paving with joints and stains, painted lines worn by feet, studs. The rest – concrete, zinc – is
``rail_work_looks``. A point's place on the platform is ``rail_work_looks.AT`` = (metres along the track, metres from it, own number)."""

from __future__ import annotations

import bpy

from ..core.rail_side_parts import SLOTS
from ..core.rail_work_mesh import MATS
from . import rail_work_looks as WL
from .rail_looks import _B

VERSION = 1
KEY = "fr_rail_side_look"
TILE = 0.30, 0.30


def values(age: float) -> dict:
    """What a platform's object tells its materials."""
    return {WL.AGE: float(age), WL.RUST: 0.12 + 0.35 * age, WL.PAINT: WL.PAINTS["grey"]}


def _at(b):
    x, y, own = b.xyz(b.attribute(WL.AT).outputs["Vector"])[:3]
    return x, y, own, b.new("ShaderNodeNewGeometry").outputs["Position"], b.own(WL.AGE)


def _paving(b):
    x, y, own, p, age = _at(b)
    br = b.new("ShaderNodeTexBrick")
    br.offset, br.offset_frequency, br.squash = 0.5, 2, 1.0
    b.links.new(WL._vec(b, x, y), br.inputs["Vector"])
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.0035), ("Mortar Smooth", 0.3), ("Bias", 0.0), ("Brick Width", TILE[0]), ("Row Height", TILE[1])):
        br.inputs[k].default_value = v
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (0, 0, 0, 1), (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
    tone, gap = b.xyz(br.outputs["Color"])[0], br.outputs["Fac"]
    fine, cloud, broad = b.noise(p, 160.0, 3.0, 0.7), b.noise(p, 5.0, 5.0, 0.6), b.noise(p, 0.42, 5.0, 0.6)
    c = b.col(tone, (0.215, 0.212, 0.203), (0.285, 0.280, 0.265))
    c = b.vec("SCALE", c, scale=b.ramp(fine, 0.25, 0.75, 0.80, 1.18))
    c = b.vec("SCALE", c, scale=b.ramp(cloud, 0.25, 0.75, 0.88, 1.08))
    c = b.vec("SCALE", c, scale=b.ramp(broad, 0.25, 0.75, 0.80, 1.12))
    c = b.vec("SCALE", c, scale=b.ramp(age, 0.0, 1.0, 1.15, 0.86))
    gum = b.ramp(b.noise(p, 9.0, 0.0), 0.785, 0.80)                    # dark spots people leave
    c = b.col(b.times(gum, age, 0.75), c, (0.045, 0.043, 0.040))
    damp = b.times(b.ramp(b.noise(p, 0.9, 6.0, 0.65), 0.58, 0.70), age, 0.45)
    c = b.col(damp, c, (0.095, 0.092, 0.086))
    c = b.col(gap, c, b.col(b.times(b.ramp(cloud, 0.48, 0.62), age), (0.085, 0.080, 0.070), (0.040, 0.050, 0.020)))
    h = b.math("SUBTRACT", b.math("MULTIPLY", fine, 0.12), b.math("MULTIPLY", gap, 1.0))
    b.done(c, b.math("MULTIPLY_ADD", damp, -0.4, 0.86), b.bump(h, 0.003, 0.8))


def _colour(b, own):
    """White, buff or yellow by a piece's own number."""
    c = b.col(b.math("GREATER_THAN", own, 0.35), (0.660, 0.655, 0.630), (0.470, 0.340, 0.185))
    return b.col(b.math("GREATER_THAN", own, 0.65), c, (0.660, 0.420, 0.025))


def _worn(b, c, p, age):
    chip = b.ramp(b.noise(p, 16.0, 6.0, 0.7), 0.56, 0.62)
    c = b.col(b.times(chip, b.ramp(age, 0.15, 1.0), 0.75), c, (0.205, 0.200, 0.190))
    c = b.col(b.times(b.ramp(b.noise(p, 2.2, 5.0), 0.35, 0.75), age, 0.45), c, (0.160, 0.150, 0.135))
    return b.vec("SCALE", c, scale=b.ramp(b.noise(p, 120.0, 3.0), 0.3, 0.7, 0.88, 1.08))


def _line(b):
    x, y, own, p, age = _at(b)
    c = _worn(b, _colour(b, own), p, age)
    joint = b.ramp(b.math("MULTIPLY", b.math("PINGPONG", b.math("DIVIDE", x, 0.30), 0.5), 0.30), 0.0030, 0.0012)
    b.done(b.col(joint, c, (0.07, 0.065, 0.058)), 0.62, b.bump(b.math("MULTIPLY", joint, -1.0), 0.002, 0.6))


def _studs(b):
    """Round studs every 67 mm, tiles of 0.40."""
    x, y, own, p, age = _at(b)
    c = _worn(b, _colour(b, own), p, age)
    q = [b.math("SUBTRACT", b.math("FRACT", b.math("DIVIDE", v, 0.0667)), 0.5) for v in (x, y)]
    d = b.math("SQRT", b.math("ADD", b.math("POWER", q[0], 2.0), b.math("POWER", q[1], 2.0)))
    stud = b.ramp(d, 0.30, 0.18)
    c = b.vec("SCALE", c, scale=b.math("MULTIPLY_ADD", b.ramp(d, 0.24, 0.42), -0.22, 1.0))
    joint = b.ramp(b.math("MULTIPLY", b.math("PINGPONG", b.math("DIVIDE", x, 0.40), 0.5), 0.40), 0.004, 0.0015)
    b.done(b.col(joint, c, (0.07, 0.065, 0.058)), 0.66, b.bump(stud, 0.006, 1.0))


_MAKE = {"paving": _paving, "line": _line, "studs": _studs}
_VIEW = {"paving": (0.36, 0.35, 0.33, 1), "line": (0.80, 0.80, 0.76, 1), "studs": (0.70, 0.60, 0.35, 1)}


def material(what: str):
    m = next((x for x in bpy.data.materials if x.get(KEY) is not None and x.get("fr_rail_side_mat") == what and x.library is None), None)
    if m is not None and m[KEY] == VERSION:
        return m
    m = m or bpy.data.materials.new(f"FR platform {what}")
    m["fr_rail_side_mat"] = what
    m.use_nodes = True
    m.node_tree.nodes.clear()
    _MAKE[what](_B(m.node_tree, False))
    m.diffuse_color = _VIEW[what]
    m[KEY] = VERSION
    return m


def slots() -> list:
    return [material(SLOTS[m]) if m in SLOTS else WL.material("concrete" if m == "wall" else m) for m in MATS]
