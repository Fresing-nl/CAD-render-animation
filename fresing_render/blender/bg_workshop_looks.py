"""The looks of what stands in and outside the background "Workshop with overhead crane" (task 0639b).

``surroundings._make`` asks here for the keys in ``KEYS``: the welding bays' curtains (welder's red film that lets light
through, in folds), plates and bars with mill scale and a bloom of rust, gas bottles in worn paint with the shoulder's colour,
and the yard's asphalt. Everything is worked out from the object's own coordinates (metres) and noise: no picture, no driver.

Only rays that show the surface pay for the pattern (``floor_looks._only_seen``); the light they carry on gets one plain
colour – the time rule of 0621, at most 1.3 x the plain paint (measured in the task's report).
"""

from __future__ import annotations

from . import floor_looks as F

VERSION = 1
FILM = (0.72, 0.075, 0.018)                 # what one layer of the curtain lets through (linear)
SCALE = ((0.075, 0.085, 0.100), (0.190, 0.200, 0.215))      # mill scale, blue-black … worn grey
RUST = ((0.085, 0.038, 0.020), (0.190, 0.085, 0.042))
# body and shoulder paints of the bottles (EN 1089-3: acetylene maroon, oxygen white, argon dark green)
PAINTS = {"bottle_grey": "RAL 7037", "bottle_red": "RAL 3009", "bottle_white": "RAL 9010", "bottle_green": "RAL 6001"}
KEYS = ("weld_curtain", "steel_plate", "steel_bar", "asphalt", "bottle_brass", "bottle_label") + tuple(PAINTS)


def make(t, key: str):
    """The shader socket of one of ``KEYS`` (``t``: ``surroundings._NT``)."""
    from .surroundings import _ral
    b = F._B(t)
    if key == "weld_curtain":
        return _curtain(t, b)
    if key in ("steel_plate", "steel_bar"):
        return _steel(t, b, bar=key == "steel_bar")
    if key == "asphalt":
        return _asphalt(t, b)
    if key == "bottle_brass":
        return _metal(t, b, (0.62, 0.40, 0.14), 0.3, 1.0)
    if key == "bottle_label":
        return F._principled(t, b, (0.62, 0.61, 0.56), 0.45)
    return _bottle(t, b, _ral(PAINTS[key]))


def _object(t):
    return t.node("ShaderNodeTexCoord").outputs["Object"]


def _noise3(t, b, vec, scale, detail=2.0, rough=0.55):
    n = t.node("ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough)
    t.link(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _bump(t, b, height, strength=1.0):
    n = t.node("ShaderNodeBump", Distance=1.0, Strength=strength)
    b.put(n.inputs["Height"], height)
    return n.outputs["Normal"]


def _metal(t, b, color, rough, metal, normal=None):
    out = F._principled(t, b, color, rough, normal)
    b.put(out.node.inputs["Metallic"], metal)
    return out


def _curtain(t, b):
    """A film of soft welder's red: what stands behind it shows dark and red, light falls through it red, and it
    shines along its folds; dusty at the foot."""
    v = _object(t)
    _x, _y, z = b.xyz(v)
    n = _noise3(t, b, v, 3.0, 2.0)
    dust = b.mul(b.step(z, 0.15, 0.9, 1.0, 0.0), b.step(n, 0.35, 0.7, 0.15, 0.55))
    clear = t.node("ShaderNodeBsdfTransparent")
    b.put(clear.inputs["Color"], FILM)
    normal = _bump(t, b, b.mul(_noise3(t, b, v, 9.0, 1.0), 0.004))
    skin = F._principled(t, b, b.mix(dust, (0.23, 0.018, 0.008), (0.21, 0.11, 0.08)), b.lerp(dust, 0.22, 0.6), normal)
    glow = t.node("ShaderNodeBsdfTranslucent")               # lit from behind it glows
    b.put(glow.inputs["Color"], (0.55, 0.055, 0.015))
    body = t.node("ShaderNodeMixShader")
    b.put(body.inputs[0], 0.45)
    t.link(skin, body.inputs[1])
    t.link(glow.outputs[0], body.inputs[2])
    mix = t.node("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.lerp(dust, 0.62, 0.9))
    t.link(clear.outputs[0], mix.inputs[1])
    t.link(body.outputs[0], mix.inputs[2])
    return mix.outputs[0]


def _steel(t, b, bar: bool):
    """Steel as it comes from the mill: blue-black scale, worn grey where it was handled, rust where it lay outside; each
    plate and bar a little other than the next."""
    v = _object(t)
    own = t.node("ShaderNodeNewGeometry").outputs["Random Per Island"]
    at = b.vec("ADD", v, b.combine(b.mul(own, 31.0), b.mul(own, 17.0), b.mul(own, 7.0)))
    if bar:                                                 # drawn out along the bars (x)
        at = b.vec("MULTIPLY", at, (0.9, 2.2, 2.2))
    big = _noise3(t, b, at, 1.8, 3.0, 0.6)
    fine = _noise3(t, b, at, 38.0, 2.0, 0.7)
    col = b.mix(b.step(b.add(b.mul(big, 0.7), b.mul(fine, 0.3)), 0.36, 0.62), *SCALE)
    rust = b.mul(b.step(b.add(b.add(b.mul(big, 0.75), b.mul(fine, 0.25)), b.mul(own, 0.08 if bar else 0.05)), 0.53, 0.70),
                 0.55)
    col = b.mix(rust, col, b.mix(b.step(fine, 0.35, 0.65), *RUST))
    rough = b.lerp(rust, b.step(fine, 0.3, 0.7, 0.34, 0.52), 0.85)
    full = _metal(t, b, col, rough, b.lerp(rust, 0.75, 0.0), _bump(t, b, b.mul(fine, b.lerp(rust, 0.0004, 0.0015))))
    return F._only_seen(t, b, full, _metal(t, b, (0.13, 0.115, 0.105), 0.5, 0.4))


def _bottle(t, b, colour):
    """Bottle paint that has been rolled and banged about: scuffs down to the primer, most at the foot and the belly's
    edges, a dirty foot."""
    v = _object(t)
    _x, _y, z = b.xyz(v)
    n = _noise3(t, b, v, 5.0, 3.0, 0.65)
    fine = _noise3(t, b, b.vec("MULTIPLY", v, (1.0, 1.0, 3.0)), 24.0, 2.0, 0.7)
    foot = b.step(z, 0.0, 0.3, 1.0, 0.0)
    col = b.mix(b.step(n, 0.3, 0.7, 0.0, 0.35), colour, F._scaled(colour, 0.6))
    chip = b.step(b.add(b.mul(n, 0.35), b.add(b.mul(fine, 0.65), b.mul(foot, 0.10))), 0.60, 0.64)
    col = b.mix(chip, col, (0.115, 0.085, 0.070))
    col = b.mix(b.mul(foot, 0.4), col, (0.09, 0.08, 0.07))
    full = F._principled(t, b, col, b.lerp(chip, b.step(n, 0.3, 0.7, 0.28, 0.5), 0.75))
    return F._only_seen(t, b, full, F._principled(t, b, colour, 0.4))


def _asphalt(t, b):
    """A yard lorries turn on: stones in the bitumen near by, paler where it is driven smooth, mended strips and patches with
    a tarred edge, cracks, oil where they stand and wait."""
    v = _object(t)
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    near = b.step(d, 6.0, 40.0, 1.0, 0.0)                    # (stones smaller than a pixel would only sparkle)
    big = b.noise(v, 0.16, 2.0, 0.6)
    mid = b.noise(v, 1.1, 3.0, 0.62)
    stones, (tone, _g, _r) = b.cells(v, 85.0)
    worn = b.step(b.add(b.mul(big, 0.7), b.mul(mid, 0.3)), 0.38, 0.62)
    col = b.mix(worn, (0.033, 0.033, 0.034), (0.064, 0.063, 0.061))
    col = b.mix(b.mul(near, b.step(tone, 0.55, 0.95, 0.0, 0.5)), col, (0.150, 0.146, 0.138))
    x, y, _z = b.xyz(v)
    lean = b.mul(b.sub(mid, 0.5), 0.10)
    strip = b.m("ABSOLUTE", b.sub(b.add(y, lean), 4.3))        # a trench filled up again, across the yard
    patch = b.m("MAXIMUM", b.sub(b.m("ABSOLUTE", b.sub(b.add(x, lean), b.mul(b.m("ROUND", b.m("DIVIDE", x, 17.0)), 17.0))), 1.4),
                b.sub(b.m("ABSOLUTE", b.sub(b.add(y, lean), b.mul(b.m("ROUND", b.m("DIVIDE", y, 13.0)), 13.0))), 0.9))
    out = b.m("MINIMUM", b.sub(strip, 0.45), patch)
    col = b.mix(b.step(out, -0.02, 0.02, 0.55, 0.0), col, (0.030, 0.030, 0.031))
    crack = b.m("ABSOLUTE", b.sub(b.noise(b.vec("ADD", v, (51.0, 13.0, 0.0)), 0.23, 4.0, 0.62), 0.5))
    tar = b.mx(b.mul(b.step(crack, 0.0015, 0.006, 1.0, 0.0), b.step(big, 0.45, 0.55)),
               b.mul(b.step(b.m("ABSOLUTE", out), 0.01, 0.035, 0.7, 0.0), b.step(mid, 0.35, 0.55)))
    col = b.mix(b.mul(tar, 0.85), col, (0.014, 0.014, 0.015))
    spot, _c = b.cells(b.vec("ADD", v, b.combine(b.mul(mid, 0.5), b.mul(big, 0.9))), 0.22)
    oil = b.step(spot, 0.15, 0.5, 0.75, 0.0)
    col = b.mix(oil, col, (0.018, 0.017, 0.016))
    rough = b.lerp(b.mx(oil, b.mul(tar, 0.8)), b.step(worn, 0.0, 1.0, 0.92, 0.80), 0.42)
    normal = _bump(t, b, b.mul(b.mul(stones, near), -0.35))
    return F._only_seen(t, b, F._principled(t, b, col, rough, normal), F._principled(t, b, (0.052, 0.051, 0.050), 0.9))
