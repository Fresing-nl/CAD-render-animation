"""The water behind a vessel in the sea's material (task 0838b): ``core/wake.py`` in shader nodes.

The water's material holds ONE group node (``call``, named ``NODE``) with one interface (``INPUTS`` -> ``OUTPUTS``); which
of three trees it shows is all that changes:

* **none** – nothing: a vessel that lies still. Four constants, which Cycles and EEVEE leave out.
* **straight** – one course at one speed: the closed form in the vessel's own frame, read from the live speed channel
  (``fr_vw_ahead``), so the Speed slider changes the water at once and no film has to be built.
* **map** – a film in which her speed changes (or a vessel that sails, task 0839: ``TRACKS``): the pictures of
  ``core/wake.passages`` from the cache folder and a few keyed numbers (``fr_wk_…``: the way sailed, the shift of the
  water, the speed through it, the seconds). Nothing runs in Python while playing or rendering.

So Build and Clear keys swap one small tree and never make the water's ~1,500 nodes again; an ocean type only sets the
group node's numbers (its current, its Foam fade). The pictures are derived: never in the project, made again from the
film's own keys when the cache folder does not have them (another PC, a cleaned cache): ``_on_load``.

``bake`` (called by ``vessel_work.bake``), ``after_clear``, ``sync`` (every surroundings update), ``register``.
"""

from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np

from ..core import finishes as FIN
from ..core import vessel_work as VW
from ..core import wake as W

PREFIX = "fr_wk_"                    # scene custom properties, read as View Layer attributes
KEYED = ("way", "sx", "sy", "kn", "t")        # the film's numbers (map only)
LESS = "less"                        # 1 - Trail: missing (a project not synced yet) = 0 = Trail 100 %
FILM = "fr_wk_film"                  # scene: the built film draws a map; what it was made from (JSON)
NODE = "fr_wake_node"                # the group node in the water's material
GROUP = "FR wake"
VERSION = 3                          # of the trees below: raise it when their nodes change
CACHE = "wake"
KEEP = 20                            # maps kept in the cache folder

INPUTS = ("X", "Y", "Time", "Distance", "Foam fade", "Middle X", "Middle Y", "Sign", "Half length", "Half beam",
          "Current ahead", "Current to port", "Still trail")
OUTPUTS = ("White", "Turquoise", "Calm", "Slope X", "Slope Y")        # (her waves: their slope in the sea object's x and y)

# --- the look (study 0597; by eye)
LACE = (0.22, 6.0, 0.65, 0.12)       # the white caps' own lace: noise scale 1/m, detail, roughness, how fast it changes
LACE_FROM = (0.36, 0.64)
# task 0838c: the two foam lines beside her as loose patches, never a stripe: patches so long and wide (m), how fast they
# change, white where the noise is above a level that falls from … to … as the line grows, how sharp, how white
ARM_LACE = {"cell": (7.0, 2.2), "speed": 0.12, "level": (0.68, 0.45), "edge": (0.03, 0.09), "white": 0.75}
# task 0838d: the white behind a fast boat: streaks so long and wide (x half beam), how fast they change, white where the noise
# is above a level that falls from … to … as the white grows, how sharp, how white; how much of the wake's own foam the bare
# hollow behind the transom has not got yet; her two foam lines begin over this way (x half beam)
FAST_LACE = {"cell": (2.6, 0.55), "speed": 0.5, "level": (0.72, 0.30), "edge": 0.09, "white": 0.95, "bare": 0.85,
             "arms": 4.0}
WOBBLE_CELL = 0.4                    # the edges wander in cells of half beam / this
STREAK = (1.0 / 90.0, 1.0 / 3.5, 0.45)        # streaks along the way: 1/m along, across, how much they take away
PATCH = (0.035, 0.55)                # patches in the turquoise: 1/m, how much they take away
CALM = {"ripples": 0.92, "gloss": 0.55, "tiles": 0.9}   # what the calm lane takes away
CAPS_GONE = (0.08, 0.4)              # … and its white caps: gone where the lane is this strong
DAMP = (6.0, 70.0)                   # m: waves shorter than this lie down in it, longer than that pass untouched
BANDS = 16                           # the sea's rows in this many groups, one damping number each (``damping``)
TURQUOISE = 3.4                      # x the ocean type's light through a crest, added to its deep colour
PALE = (0.55, (0.82, 1.05, 1.02))    # … paled this far towards a grey-green as bright (task 0838c, the owner's pick)
LANE = 0.75                          # … the calm lane's tone
FAR = (700.0, 3500.0, 0.45)          # m from the camera: the lane's streak on the horizon falls to this share


# ---------------------------------------------------------------------------
# node helpers
# ---------------------------------------------------------------------------

def channel(b, name, prefix=PREFIX):
    return b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=prefix + name).outputs["Fac"]


def _up(b, x, lo, hi):
    return b.ramp(x, lo, hi, 0.0, 1.0, smooth=True)


def _down(b, x, lo, hi):
    return b.ramp(x, lo, hi, 1.0, 0.0, smooth=True)


def _mul(b, *v):
    out = v[0]
    for w in v[1:]:
        out = b.math("MULTIPLY", out, w)
    return out


def _lerp(b, p, q, f):
    """p + (q - p) f."""
    return b.math("MULTIPLY_ADD", b.math("SUBTRACT", q, p), f, p)


def _mix(b, p, q, f):
    n = b.new("ShaderNodeMix", data_type="VECTOR")
    for i, v in ((0, f), (4, p), (5, q)):
        b.put(n.inputs[i], v)
    return n.outputs[1]


def _noise(b, vec, scale, detail, rough, w=None):
    n = b.new("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
    b.put(n.inputs["Scale"], scale)
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    b.put(n.inputs["Vector"], vec)
    if w is not None:
        b.put(n.inputs["W"], w)
    return n.outputs["Fac"]


# ---------------------------------------------------------------------------
# the fields of ``core/wake.py`` in nodes (``tests/test_wake_nodes.py`` compares them)
# ---------------------------------------------------------------------------

def _angle(b, fr):
    """tan of ``core.wake_angle``."""
    return b.math("TANGENT", b.math("MINIMUM", b.math("DIVIDE", 1.0 / (2.0 * math.sqrt(2.0 * math.pi)),
                                                      b.math("MAXIMUM", fr, 1e-6)), W.KELVIN))


def field_nodes(b, d, age, xs, U, beam, reach, hull: dict, wob=0.0) -> dict:
    """``foam``, ``late``, ``bubbles``, ``slick``, ``arms`` (the fast boat's in it) of one passage: ``core.of_reading``.
    ``hull``: sockets ``hb``, ``fr`` (1 / sqrt(g length)), ``fade`` (s), ``trail``."""
    hb, trail = hull["hb"], hull["trail"]
    old = b.math("MAXIMUM", age, 0.0)
    ad = b.math("ABSOLUTE", d)
    kn = b.math("DIVIDE", U, W.KNOT)
    xe = b.math("MULTIPLY", U, old)
    wider = b.math("MAXIMUM", b.math("SUBTRACT", beam, hb), 0.0)
    gate = _mul(b, b.math("GREATER_THAN", age, 0.0),
                b.ramp(xe, 0.0, b.math("MULTIPLY_ADD", wider, W.FRONT, 1e-6), 0.0, 1.0, smooth=True), _down(b, ad, b.math("MULTIPLY", reach, W.EDGE), reach),
                _up(b, kn, *W.SPEED_ON))
    wide = b.math("MULTIPLY", beam, b.math("MAXIMUM", 1.0, b.math(
        "MULTIPLY", b.math("POWER", b.math("DIVIDE", b.math("MAXIMUM", xe, 1e-3), beam), W.WIDTH_P), W.WIDTH_C)))
    at = b.math("MAXIMUM", b.math("MULTIPLY_ADD", wob, b.ramp(old, 0.0, W.WOBBLE[1], 0.0, 1.0), ad), 0.0)
    past = b.math("MULTIPLY", old, -1.0)
    tau = _mul(b, b.math("ADD", b.math("DIVIDE", W.FOAM_TAU[1], b.math("MAXIMUM", kn, W.FOAM_TAU[2])), W.FOAM_TAU[0]),
               b.math("DIVIDE", hull["fade"], 4.0), trail)

    def band(share):
        return _down(b, at, b.math("MULTIPLY", wide, share[0]), b.math("MULTIPLY", wide, share[1]))

    def decay(seconds):
        return b.math("EXPONENT", b.math("DIVIDE", past, seconds))

    def lasting(seconds):
        return decay(b.math("MULTIPLY", trail, seconds))
    near = b.ramp(xe, 0.0, b.math("MULTIPLY", hb, W.FOAM_NEAR[1]), W.FOAM_NEAR[0], 1.0, smooth=True)
    thin = _lerp(b, b.math("DIVIDE", hb, b.math("MAXIMUM", beam, hb)), 1.0, _up(b, kn, *W.ASIDE_FAINT))
    foam = _mul(b, band(W.FOAM_BAND), thin, near, decay(tau), gate)
    late = b.ramp(old, 0.0, b.math("MULTIPLY", tau, W.FOAM_LATE[0]), 0.0, W.FOAM_LATE[1])
    life = b.math("MULTIPLY_ADD", lasting(W.BUB_NEAR[1]), W.BUB_NEAR[0],
                  b.math("MULTIPLY", lasting(W.BUB_FAR[1]), W.BUB_FAR[0]))
    bubbles = _mul(b, band(W.BUB_BAND), thin, life, gate)
    end = _down(b, age, b.math("MULTIPLY", trail, W.LIFE[0]), b.math("MULTIPLY", trail, W.LIFE[1]))
    slick = _mul(b, band(W.SLICK_BAND), lasting(W.SLICK_TAU), end, b.math("MULTIPLY", gate, W.SLICK_FULL))
    # the V's two foam lines
    fr = b.math("MULTIPLY", U, hull["fr"])
    xp = b.math("MAXIMUM", xs, 0.0)
    off = b.math("ABSOLUTE", b.math("SUBTRACT", ad, b.math("MULTIPLY_ADD", xp, _angle(b, fr), beam)))
    arms = _mul(b, _down(b, off, 0.0, b.math("MULTIPLY_ADD", xp, W.ARM_WIDTH[1], W.ARM_WIDTH[0])),
                decay(b.math("MULTIPLY", tau, 0.7)), gate, thin, b.math("GREATER_THAN", xs, 0.0),
                b.ramp(fr, W.FAST_MUTE[0], W.FAST_MUTE[1], W.ARM_FOAM, W.ARM_FOAM * (1.0 + W.FAST_ARMS), smooth=True))
    return {"foam": foam, "late": late, "bubbles": bubbles, "slick": slick, "arms": arms}


def kelvin_nodes(b, xb, d, U, hull: dict, reach, knots_now, dist):
    """Her waves (``core.kelvin`` x ``fast_mute`` x the map's edge x ``kelvin_now``): (slope aft along her way, slope away
    from it, height()). The slope is exact – each of the two waves a place sees is a cosine whose phase k0 √(1 + t²) (xb - y t)
    is stationary in t there, so its gradient is k0 √(1 + t²) (1, -t) – and is worked out once; a Bump node would work the
    height out three times (a film with a map: 20 % of the render). ``height`` makes the nodes of the height (the tests).
    ``dist``: metres from the camera – a wave only some pixels long fades out (``VW.KELVIN_SEEN``)."""
    xp = b.math("MAXIMUM", xb, 1e-3)
    y = b.math("ABSOLUTE", d)
    ta = b.math("DIVIDE", y, xp)
    disc = b.math("MULTIPLY_ADD", b.math("MULTIPLY", ta, ta), -8.0, 1.0)
    inside = _up(b, disc, 0.0, VW.KELVIN_EDGE)
    q = b.math("SQRT", b.math("MAXIMUM", disc, 0.0))
    tc = b.math("MAXIMUM", ta, VW.TAN_MIN)
    tt = b.math("DIVIDE", b.math("MULTIPLY", tc, 2.0), b.math("ADD", q, 1.0))
    td = b.math("DIVIDE", b.math("ADD", q, 1.0), b.math("MULTIPLY", tc, 4.0))
    v2 = b.math("MAXIMUM", b.math("MULTIPLY", U, U), 1e-4)
    k0 = b.math("DIVIDE", VW.G, v2)
    lam = b.math("DIVIDE", 2.0 * math.pi, k0)

    def wave(t):
        k = b.math("MULTIPLY", k0, b.math("SQRT", b.math("MULTIPLY_ADD", t, t, 1.0)))
        return k, b.math("MULTIPLY", k, b.math("MULTIPLY_ADD", y, b.math("MULTIPLY", t, -1.0), xp))

    # task 0804: a wave only some pixels long in the picture fades out – the size of a pixel from the scene's
    # ``fr_pixel_angle`` (picture size and lens, ``cameras.update_pixel_angle``), so a small picture has no moiré either
    pa = b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=FIN.PIXEL_PROP).outputs["Fac"]
    pa = b.math("MULTIPLY_ADD", b.math("LESS_THAN", pa, 1e-9), FIN.PIXEL_ANGLE, pa)       # (not set yet)
    px = b.math("MAXIMUM", b.math("MULTIPLY", dist, pa), 1e-9)

    def pixel(length):
        return b.ramp(b.math("DIVIDE", length, px), *VW.KELVIN_SEEN)
    fr = b.math("MULTIPLY", U, hull["fr"])
    narrow = _up(b, fr, *W.FAST)
    tp = _angle(b, fr)
    z = b.math("MINIMUM", b.math("DIVIDE", b.math("ABSOLUTE", b.math("SUBTRACT", ta, tp)),
                                 b.math("MULTIPLY", tp, W.FAST_SIGMA)), 9.0)
    wd = b.math("MULTIPLY", _up(b, b.math("MULTIPLY", ta, math.sqrt(8.0)), *VW.DIVERGENT_FROM), VW.DIVERGENT)
    fast = b.math("MULTIPLY", b.math("EXPONENT", b.math("MULTIPLY", b.math("MULTIPLY", z, z), -1.0)), W.FAST_GAIN)
    wd = _lerp(b, wd, fast, narrow)
    wt = b.math("MULTIPLY_ADD", narrow, -(1.0 - VW.DIVERGENT) * (1.0 - W.FAST_TRANSVERSE), 1.0 - VW.DIVERGENT)
    ld = b.math("DIVIDE", lam, b.math("MULTIPLY_ADD", td, td, 1.0))
    wt, wd = b.math("MULTIPLY", wt, pixel(lam)), b.math("MULTIPLY", wd, pixel(ld))
    (kt, pt), (kd, pd) = wave(tt), wave(td)
    near = b.math("SQRT", b.math("DIVIDE", VW.KELVIN_NEAR, b.math("ADD", xp, VW.KELVIN_NEAR)))
    far = b.math("EXPONENT", b.math("DIVIDE", b.math("MULTIPLY", xp, -1.0),
                                    b.math("MULTIPLY_ADD", b.math("DIVIDE", U, W.KNOT), VW.KELVIN_FADE[1],
                                           VW.KELVIN_FADE[0])))
    amp = b.math("MINIMUM", b.math("MINIMUM", b.math("MULTIPLY", v2, VW.KELVIN_AMP), VW.KELVIN_AMP_MAX),
                 b.math("MULTIPLY", hull["length"], W.AMP_PER_LENGTH))
    on = _mul(b, b.math("GREATER_THAN", xb, 0.0), b.math("GREATER_THAN", U, 0.05), _up(b, knots_now, *W.KELVIN_NOW),
              _down(b, y, b.math("MULTIPLY", reach, W.EDGE), reach),
              b.ramp(fr, W.FAST_MUTE[0], W.FAST_MUTE[1], 1.0, 1.0 - W.FAST_MUTE[2], smooth=True))
    amp = _mul(b, amp, near, far, on, inside)
    st, sd = _mul(b, wt, kt, b.math("SINE", pt)), _mul(b, wd, kd, b.math("SINE", pd))
    aft = b.math("MULTIPLY", b.math("ADD", st, sd), b.math("MULTIPLY", amp, -1.0))
    off = b.math("MULTIPLY", b.math("MULTIPLY_ADD", st, tt, b.math("MULTIPLY", sd, td)), amp)

    def height():
        return b.math("MULTIPLY", amp, b.math("MULTIPLY_ADD", b.math("COSINE", pt), wt,
                                              b.math("MULTIPLY", b.math("COSINE", pd), wd)))
    return aft, off, height


# ---------------------------------------------------------------------------
# where a place lies on the way: the closed form, the map
# ---------------------------------------------------------------------------

def straight_nodes(b, ins: dict, hull: dict) -> tuple:
    """([one passage], place in the water's frame, knots now): ``core.Passages`` STRAIGHT in the vessel's frame, from the
    live speed channel. ``shown_speed`` = ``core.shown_speed``."""
    sign, hl = ins["Sign"], ins["Half length"]
    u = b.math("MULTIPLY", b.math("SUBTRACT", ins["X"], ins["Middle X"]), sign)
    v = b.math("MULTIPLY", b.math("SUBTRACT", ins["Y"], ins["Middle Y"]), sign)
    V = channel(b, "ahead", VW.PREFIX)
    wu = b.math("SUBTRACT", b.math("MULTIPLY", V, W.KNOT), ins["Current ahead"])
    wv = b.math("MULTIPLY", ins["Current to port"], -1.0)
    speed = b.vec("LENGTH", b.comb(wu, wv, 0.0))
    safe = b.math("MAXIMUM", speed, 1e-4)
    c, s = b.math("DIVIDE", wu, safe), b.math("DIVIDE", wv, safe)
    # the trail point, the trail's width there and how far she reaches ahead of it (``core.seen``)
    side = b.math("ABSOLUTE", s)
    g = _down(b, side, *W.ASIDE)
    ac = b.math("ABSOLUTE", c)
    beam = b.math("MULTIPLY_ADD", hull["hb"], ac, b.math("MULTIPLY", hl, side))
    lead = b.math("ADD", _mul(b, hl, b.math("MULTIPLY_ADD", g, c, ac)),
                  _mul(b, hull["hb"], side, b.math("SUBTRACT", 1.0, g)))
    ru = b.math("MULTIPLY_ADD", g, hl, u)
    xs = b.math("MULTIPLY", b.math("MULTIPLY_ADD", ru, c, b.math("MULTIPLY", v, s)), -1.0)
    d = b.math("SUBTRACT", b.math("MULTIPLY", v, c), b.math("MULTIPLY", ru, s))
    low = b.math("MINIMUM", speed, b.math("MULTIPLY", V, W.KNOT))
    U = _lerp(b, low, speed, b.math("MAXIMUM", _up(b, V, *W.SPEED_ON), ins["Still trail"]))
    reach = b.math("MAXIMUM", b.math("MULTIPLY", beam, W.REACH_BEAMS), W.REACH)
    t = ins["Time"]
    x = b.math("MULTIPLY_ADD", b.math("MULTIPLY", wu, sign), t, ins["X"])
    y = b.math("MULTIPLY_ADD", b.math("MULTIPLY", wv, sign), t, ins["Y"])
    one = {"d": d, "age": b.math("DIVIDE", xs, safe), "xs": xs, "s": b.math("MULTIPLY_ADD", speed, t,
                                                                            b.math("MULTIPLY", xs, -1.0)),
           "U": U, "beam": beam, "lead": lead, "reach": reach,
           "cx": b.math("MULTIPLY", c, sign), "cy": b.math("MULTIPLY", s, sign)}
    return [one], (x, y), b.math("DIVIDE", U, W.KNOT)


def _reader(b, m: dict, x, y):
    """A picture of the map read as ``PassageMap.read``: worked out from its four nearest points (so a close camera sees no
    steps, whatever the graphics card's own smoothing), and the nearest point's own numbers where two passages meet.
    Returns read(image, weights=None) -> (colour vector, alpha, weights, course): ``course`` = the way she went there,
    square to where d grows (no waves in the one point where two passages meet)."""
    c, s = math.cos(m["angle"]), math.sin(m["angle"])
    fx = b.math("DIVIDE", b.math("SUBTRACT", b.math("MULTIPLY_ADD", x, c, b.math("MULTIPLY", y, s)),
                                 m["x0"] + 0.5 * m["texel"]), m["texel"])
    fy = b.math("DIVIDE", b.math("SUBTRACT", b.math("MULTIPLY_ADD", y, c, b.math("MULTIPLY", x, -s)),
                                 m["y0"] + 0.5 * m["texel"]), m["texel"])
    ix, iy = b.math("FLOOR", fx), b.math("FLOOR", fy)
    ax, ay = b.math("SUBTRACT", fx, ix), b.math("SUBTRACT", fy, iy)
    at = [b.comb(b.math("DIVIDE", b.math("ADD", ix, i + 0.5), float(m["w"])),
                 b.math("DIVIDE", b.math("ADD", iy, j + 0.5), float(m["h"])), 0.0) for j in (0, 1) for i in (0, 1)]

    def points(img):
        out = []
        for uv in at:
            n = b.new("ShaderNodeTexImage", interpolation="Closest", extension="EXTEND")
            n.image = img
            b.put(n.inputs["Vector"], uv)
            out.append((n.outputs["Color"], n.outputs["Alpha"]))
        return out

    def smooth(p, wx, wy, mix):
        return mix(mix(p[0], p[1], wx), mix(p[2], p[3], wx), wy)

    def read(img, weights=None):
        p, course = points(img), None
        if weights is None:
            d = [b.sep(col)["X"] for col, _a in p]
            lin = lambda q, r, f: _lerp(b, q, r, f)                 # noqa: E731
            nx, ny = b.math("GREATER_THAN", ax, 0.4999999), b.math("GREATER_THAN", ay, 0.4999999)
            meet = b.math("GREATER_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", smooth(d, ax, ay, lin),
                                                                    smooth(d, nx, ny, lin))), W.GUARD * m["texel"])
            weights = _lerp(b, ax, nx, meet), _lerp(b, ay, ny, meet)
            gx = _lerp(b, b.math("SUBTRACT", d[1], d[0]), b.math("SUBTRACT", d[3], d[2]), ay)
            gy = _lerp(b, b.math("SUBTRACT", d[2], d[0]), b.math("SUBTRACT", d[3], d[1]), ax)
            grow = b.vec("NORMALIZE", b.comb(b.math("MULTIPLY_ADD", gx, c, b.math("MULTIPLY", gy, -s)),
                                             b.math("MULTIPLY_ADD", gx, s, b.math("MULTIPLY", gy, c)), 0.0))
            grow = b.sep(b.vec("SCALE", grow, scale=b.math("SUBTRACT", 1.0, meet)))
            course = grow["Y"], b.math("MULTIPLY", grow["X"], -1.0)
        rgb = smooth([col for col, _a in p], *weights, lambda q, r, f: _mix(b, q, r, f))
        return rgb, smooth([a for _c, a in p], *weights, lambda q, r, f: _lerp(b, q, r, f)), weights, course
    return read


def map_nodes(b, ins: dict, hull: dict, m: dict) -> tuple:
    """([last passage, first passage], place in the water's frame, knots now) from the map's pictures ``m`` (``meta``)."""
    x, y = b.math("ADD", ins["X"], channel(b, "sx")), b.math("ADD", ins["Y"], channel(b, "sy"))
    way, now = channel(b, "way"), channel(b, "t")
    read = _reader(b, m, x, y)
    out = []
    for i, layer in enumerate(("last", "first")):
        img = m["images"].get(layer)
        if img is None:
            continue
        rgb, U, weights, course = read(img)
        c = b.sep(rgb)
        beam, lead = m["beam"], m["lead"]
        if m["images"].get("wide") is not None:
            wide, alpha, _w, _c = read(m["images"]["wide"], weights)
            wide = b.sep(wide)
            beam, lead = (wide["X"], wide["Y"]) if i == 0 else (wide["Z"], alpha)
        out.append({"d": c["X"], "age": b.math("SUBTRACT", now, c["Y"]), "xs": b.math("SUBTRACT", way, c["Z"]),
                    "s": c["Z"], "U": U, "beam": beam, "lead": lead, "reach": m["reach"],
                    "cx": course[0], "cy": course[1]})
    return out, (x, y), channel(b, "kn")


# ---------------------------------------------------------------------------
# the whole wake
# ---------------------------------------------------------------------------

def hull_sockets(b, ins: dict) -> dict:
    length = b.math("MULTIPLY", ins["Half length"], 2.0)
    return {"hb": ins["Half beam"], "length": length, "fade": ins["Foam fade"],
            "fr": b.math("INVERSE_SQRT", b.math("MULTIPLY", length, W.G)),
            "trail": b.math("MAXIMUM", b.math("SUBTRACT", 1.0, channel(b, LESS)), 1e-6)}


def arm_patches(b, f: dict, t):
    """The foam lines beside her as patches lying along them (``ARM_LACE``; the page's twin: web/fr_wake.js)."""
    A = ARM_LACE
    n = _noise(b, b.comb(b.math("DIVIDE", f["s"], A["cell"][0]), b.math("DIVIDE", f["d"], A["cell"][1]), 0.0), 1.0, 5.0,
               0.62, b.math("MULTIPLY", t, A["speed"]))
    level = b.ramp(f["arms"], 0.0, W.ARM_FOAM, *A["level"])
    return b.math("MULTIPLY", b.ramp(f["arms"], 0.0, 0.5 * W.ARM_FOAM, 0.0, A["white"]),
                  b.ramp(n, b.math("SUBTRACT", level, A["edge"][0]), b.math("ADD", level, A["edge"][1]), 0.0, 1.0))


def wake_nodes(b, ins: dict, m: dict | None = None, plain: bool = False, fast: bool = False) -> dict:
    """The four outputs as sockets. ``m``: the map (None: the closed form). ``plain`` (the tests): the fields before the
    texture – ``core.fields``' ``foam``, ``bubbles``, ``slick``, ``arms``, ``kelvin``."""
    hull = hull_sockets(b, ins)
    layers, (x, y), knots = straight_nodes(b, ins, hull) if m is None else map_nodes(b, ins, hull, m)
    t = ins["Time"]
    here = b.comb(x, y, 0.0)
    wob = 0.0
    if not plain:
        cells = _noise(b, here, b.math("DIVIDE", WOBBLE_CELL, hull["hb"]), 2.0, 0.6)
        wob = _mul(b, b.ramp(cells, 0.3, 0.7, -1.0, 1.0), hull["hb"], W.WOBBLE[0])
        lace = _noise(b, here, *LACE[:3], b.math("MULTIPLY", t, LACE[3]))
    for f in layers:
        f.update(field_nodes(b, f["d"], f["age"], f["xs"], f["U"], f["beam"], f["reach"], hull, wob))
        if not plain:
            f["white"] = _mul(b, b.ramp(f["foam"], 0.0, 0.8, 0.0, 1.0),
                              b.ramp(lace, b.math("ADD", f["late"], LACE_FROM[0]), b.math("ADD", f["late"], LACE_FROM[1]),
                                     0.0, 1.0))
            lines = arm_patches(b, f, t)
            if fast:                            # (they grow out of the white water beside her)
                lines = b.math("MULTIPLY", lines, b.ramp(f["xs"], 0.0, b.math("MULTIPLY", hull["hb"], FAST_LACE["arms"]),
                                                         0.0, 1.0, smooth=True))
            f["white"] = b.math("MAXIMUM", f["white"], lines)
    last = layers[0]
    out = {k: last[k] for k in ("foam", "bubbles", "slick", "arms", "white") if k in last}
    w = {k: last[k] for k in ("d", "xs", "s", "U", "lead", "reach", "cx", "cy")}
    if len(layers) > 1:                        # two passages: the larger … and the waves of the one she has reached
        first = layers[1]
        out = {k: b.math("MAXIMUM", v, first[k]) for k, v in out.items()}
        there = b.math("MULTIPLY", b.math("GREATER_THAN", b.math("ADD", last["xs"], last["lead"]), 0.0),
                       b.math("LESS_THAN", b.math("ABSOLUTE", last["d"]), last["reach"]))
        for k in ("d", "xs", "s", "U", "cx", "cy") + (("lead",) if m["images"].get("wide") is not None else ()):
            w[k] = _lerp(b, first[k], last[k], there)
    aft, off, height = kelvin_nodes(b, b.math("ADD", w["xs"], w["lead"]), w["d"], w["U"], hull, w["reach"], knots,
                                    ins["Distance"])
    off = b.math("MULTIPLY", off, b.math("SIGN", w["d"]))          # aft = against her course, off = square to it
    slope = [b.math("MULTIPLY_ADD", b.math("MULTIPLY", aft, w[p]), -1.0, b.math("MULTIPLY", off, q))
             for p, q in (("cx", b.math("MULTIPLY", w["cy"], -1.0)), ("cy", w["cx"]))]
    if plain:
        return dict(out, kelvin=height(), slope=slope)
    streak = _noise(b, b.comb(b.math("MULTIPLY", w["s"], STREAK[0]), b.math("MULTIPLY", w["d"], STREAK[1]), 0.0), 1.0,
                    1.0, 0.55)
    streak = b.ramp(streak, 0.3, 0.7, 1.0 - STREAK[2], 1.0)
    patch = b.ramp(_noise(b, here, PATCH[0], 1.0, 0.6), 0.3, 0.7, 1.0 - PATCH[1], 1.0)
    far = b.ramp(ins["Distance"], FAR[0], FAR[1], 1.0, FAR[2])
    if fast:
        out, slope = fast_nodes(b, out, slope, last, hull["hb"], t)
    return {"White": out["white"], "Turquoise": _mul(b, out["bubbles"], patch, b.math("MULTIPLY_ADD", streak, 0.5, 0.5)),
            "Calm": _mul(b, out["slick"], streak, far), "Slope X": slope[0], "Slope Y": slope[1]}


def fast_nodes(b, out: dict, slope, f: dict, hb, t) -> tuple:
    """The hollow and the rooster tail of a fast boat (task 0838d), as the sea's shape wrote them into its points
    (``wake_fast.ATTR``: slope along x and y, white, smooth): (the outputs, slope) with them. White water in streaks along
    her way, as fine as she is small; in the bare hollow behind the transom neither foam nor bubbles yet."""
    from . import wake_fast
    n = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=wake_fast.ATTR)
    v = b.new("ShaderNodeSeparateColor")
    b.put(v.inputs[0], n.outputs["Color"])
    F = FAST_LACE
    at = b.comb(b.math("DIVIDE", f["s"], b.math("MULTIPLY", hb, F["cell"][0])),
                b.math("DIVIDE", f["d"], b.math("MULTIPLY", hb, F["cell"][1])), 0.0)
    lace = _noise(b, at, 1.0, 7.0, 0.68, b.math("MULTIPLY", t, F["speed"]))
    level = b.ramp(v.outputs[2], 0.0, 1.0, *F["level"])
    more = b.math("MULTIPLY", b.ramp(v.outputs[2], 0.02, 0.25, 0.0, F["white"]),
                  b.ramp(lace, b.math("SUBTRACT", level, F["edge"]), b.math("ADD", level, F["edge"]), 0.0, 1.0))
    bare = b.math("MULTIPLY_ADD", n.outputs["Alpha"], -F["bare"], 1.0)
    out = {"white": b.math("MAXIMUM", b.math("MULTIPLY", out["white"], bare), more),
           "bubbles": b.math("MULTIPLY", out["bubbles"], bare), "slick": out["slick"]}
    return out, [b.math("ADD", s, v.outputs[k]) for k, s in enumerate(slope)]


# ---------------------------------------------------------------------------
# the group node in the water's material
# ---------------------------------------------------------------------------

def _tree(kind: str, m: dict | None = None, fast: bool = False) -> bpy.types.NodeTree:
    """The node group of ``kind`` ("none", "straight", "map"): made once; the map's gets its new numbers in place.
    ``fast``: with what the sea's shape says of a fast boat (``fast_nodes``) – "straight" has a tree without and one with."""
    from . import surroundings as S
    name = f"{GROUP} {kind}{' fast' if fast and kind != 'map' else ''}"
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_wake_tree") == kind
               and (kind == "map" or bool(g.get("fr_wake_fast")) == fast)), None)
    if ng is not None and ng.get("fr_wake_v") == VERSION and m is None:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng["fr_wake_tree"] = kind
        ng["fr_wake_fast"] = fast
        for sock in INPUTS:
            ng.interface.new_socket(sock, in_out="INPUT", socket_type="NodeSocketFloat")
        for sock in OUTPUTS:
            ng.interface.new_socket(sock, in_out="OUTPUT", socket_type="NodeSocketFloat")

    def build(nt):
        b = S._NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        ins = {k: gin.outputs[i] for i, k in enumerate(INPUTS)}
        got = {k: 0.0 for k in OUTPUTS} if kind == "none" else wake_nodes(b, ins, m, fast=fast)
        for i, k in enumerate(OUTPUTS):
            b.put(gout.inputs[i], got[k])
    S._build_tree(ng, ng, build)
    ng["fr_wake_v"] = VERSION
    return ng


def call(b, x, y, time, dist, lay: dict | None, fade: float) -> dict:
    """The group node in the water's shader: its four outputs. ``lay``: Vessel at work's layout as the sea was built. Which
    tree it shows is ``show``'s: a new node starts with "none", a kept one keeps what it has."""
    lay = lay or {}
    n = b.new("ShaderNodeGroup")
    if n.node_tree is None:
        n.node_tree = _tree("none")
    n.name = NODE if n.name != NODE else n.name
    mid, cur = lay.get("mid") or (0.0, 0.0), lay.get("cur") or (0.0, 0.0)
    vals = (x, y, time, dist, float(fade), float(mid[0]), float(mid[1]), float(lay.get("sign", 1.0)),
            float(lay.get("hl", 1.0)), float(lay.get("hb", 1.0)), float(cur[0]), float(cur[1]),
            1.0 if lay.get("trail") else 0.0)
    for i, v in enumerate(vals):
        b.put(n.inputs[i], v)
    return {k: n.outputs[i] for i, k in enumerate(OUTPUTS)}


def damping(rows) -> list[tuple[int, float]]:
    """Per row of the sea (its group 0 … BANDS - 1, how much the calm lane damps that group 0 … 1). The groups go by the
    row's place in the list, never by its length: every ocean type has the same nodes and only sets their numbers. A
    group's number: its rows' own (nothing above ``DAMP`` [1] metres, all below [0]), by their share of the slope."""
    n = len(rows)
    band = [min(i * BANDS // max(n, 1), BANDS - 1) for i in range(n)]
    num, den = [0.0] * BANDS, [0.0] * BANDS
    for g, r in zip(band, rows):
        lam = 2.0 * math.pi / max(float(r[3]), 1e-9)
        own = 1.0 - float(W.smoothstep(math.log(DAMP[0]), math.log(DAMP[1]), math.log(lam)))
        slope = (float(r[0]) * float(r[3])) ** 2 + 1e-12
        num[g] += own * slope
        den[g] += slope
    return [(g, num[g] / den[g]) for g in band]


def lane_colours(deep, scatter) -> tuple:
    """(turquoise, the calm lane's tone): the water's own light, more of it comes back from the bubbles – so a tropical
    lagoon's trail is a tropical one, a grey sea's a grey-green one. The turquoise is paled (``PALE``), as bright as before."""
    milky, lane = (tuple(min(d + k * s, 0.6) for d, s in zip(deep, scatter)) for k in (TURQUOISE, LANE))
    light = 0.25 * milky[0] + 0.65 * milky[1] + 0.10 * milky[2]
    return tuple((1.0 - PALE[0]) * v + PALE[0] * g * light for v, g in zip(milky, PALE[1])), lane


# ---------------------------------------------------------------------------
# which tree, the channels
# ---------------------------------------------------------------------------

def _sea_nodes():
    """The wake's group nodes in the water that something shows."""
    for mat in bpy.data.materials:
        if mat.get("fr_env") == "water" and mat.get("fr_wake") and mat.users and mat.library is None \
                and mat.node_tree is not None:
            n = mat.node_tree.nodes.get(NODE)
            if n is not None:
                yield n


def film(scene) -> dict | None:
    """What the built film's map was made from; None: no map (not built, or one speed throughout)."""
    try:
        return json.loads(scene[FILM]) if scene.get(FILM) else None
    except (TypeError, ValueError):
        return None


def kind_now(scene) -> str:
    from . import vessel_work
    if film(scene) is not None:
        return "map"
    lay = vessel_work.stored_layout(scene) or {}
    if (lay.get("ahead") and vessel_work.speed_now(scene) > 0.0) or lay.get("trail"):
        return "straight"
    return "none"


def show(scene) -> str:
    """The water shows the right one of the three trees (nothing is written when it does already)."""
    kind = kind_now(scene)
    fast = kind == "straight" and _is_fast(scene)
    for n in _sea_nodes():
        has = n.node_tree
        if has is None or has.get("fr_wake_tree") != kind or has.get("fr_wake_v") != VERSION \
                or kind == "straight" and bool(has.get("fr_wake_fast")) != fast:
            n.node_tree = _tree(kind, fast=fast) if kind != "map" else _map_tree() or _tree("none")
    return kind


def _is_fast(scene) -> bool:
    from . import wake_fast
    return wake_fast.boat(scene) is not None


def shown(scene) -> str:
    """The tree the water shows now ("" = a sea without a wake's node, or no sea)."""
    return next((str(n.node_tree.get("fr_wake_tree", "")) for n in _sea_nodes() if n.node_tree is not None), "")


def _map_tree():
    return next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_wake_tree") == "map"), None)


def trail(scene) -> float:
    """The slider Trail as a factor (1 = 100 %)."""
    return float(getattr(scene.fresing.vessel_work, "trail", 100.0)) / 100.0


def _write(scene, name: str, v: float) -> None:
    key = PREFIX + name
    if scene.get(key) != float(v):
        scene[key] = float(v)
        try:                     # wide limits: Blender clamps keyed values to a property's min / max
            scene.id_properties_ui(key).update(min=-1.0e7, max=1.0e7)
        except (TypeError, KeyError):
            pass


def sync(scene) -> None:
    """After a change of the sea, the vessel or Trail (cheap when nothing changed): the Trail channel, the film's map when
    what it stands on changed (an ocean type's current, a longer trail), the right tree."""
    _write(scene, LESS, 1.0 - trail(scene))
    f = film(scene)
    if f is not None and f.get("on") != _stands_on(scene, f):
        make(scene, int(f["end"]), float(f["fps"]))
    show(scene)
    from . import wake_fast                    # task 0838d: how a fast boat lies, the hollow behind her
    if wake_fast.sync(scene):
        show(scene)


# ---------------------------------------------------------------------------
# the film's map
# ---------------------------------------------------------------------------

TRACKS: list = []        # fn(scene, frames, seconds) -> a ``core.wake.Track`` in the sea object's coordinates, or None:
#                          a vessel that sails through the scene (task 0839) puts itself in; the first that answers counts


def cache_dir() -> str:
    from .ops_import import cache_root
    return os.path.join(cache_root(), CACHE)


def _hull(scene, lay: dict, long: float) -> W.Hull:
    return W.Hull(length=2.0 * float(lay["hl"]), hb=float(lay["hb"]), trail=long)


def _long(scene) -> float:
    """The Trail the map is made for: 100 %, or 200 % once the slider is above it (so a slider that moves makes it at most
    once more)."""
    return 1.0 if trail(scene) <= 1.0 else 2.0


def _stands_on(scene, f: dict) -> list:
    """What the map depends on besides the film's own keys (as text, kept with the project)."""
    from . import vessel_work
    lay = vessel_work.stored_layout(scene) or {}
    return [W.VERSION, VERSION, _long(scene), [lay.get(k) for k in ("mid", "sign", "hl", "hb", "cur", "trail")],
            _is_fast(scene)]


def _ahead_curve(scene):
    path = f'["{VW.prop("ahead")}"]'
    from . import vessel_work
    return next((fc for fc in vessel_work._scene_curves(scene) if fc.data_path == path), None)


def sailed(scene, frames, seconds):
    """The track of a vessel that sails through the scene (the first of ``TRACKS`` that answers), or None."""
    return next((tr for tr in (fn(scene, frames, seconds) for fn in TRACKS) if tr is not None), None)


def track_of(scene, end: int, fps: float):
    """(track, moves) of the built film in the sea object's coordinates: a vessel that sails (``TRACKS``), or "Ahead" at
    the speeds keyed in the film. (None, False): one speed throughout."""
    from . import vessel_work
    frames = np.arange(1, max(int(end), 1) + 1)
    seconds = frames / float(fps)                      # (the water's own clock: ``surroundings._time_driver``)
    tr = sailed(scene, frames, seconds)
    if tr is not None:
        return tr, True
    fc = _ahead_curve(scene)
    lay = vessel_work.stored_layout(scene)
    if fc is None or not lay:
        return None, False
    knots = np.array([fc.evaluate(float(f)) for f in frames])
    knots = np.where(np.abs(knots) < 1e-6, 0.0, knots)
    cur = lay.get("cur") or (0.0, 0.0)
    tr = W.ahead(seconds, knots, heading=0.0 if float(lay["sign"]) > 0 else math.pi, x=float(lay["mid"][0]),
                 y=float(lay["mid"][1]), current=cur)
    if any(cur) and not lay.get("trail"):
        tr = W.shown(tr, np.interp(tr.t, seconds, knots))
    return tr, False


def _picture(layer: str, path: str) -> bpy.types.Image:
    """The image datablock of one picture of the map: the same three datablocks for every film (its path says which)."""
    im = next((i for i in bpy.data.images if i.library is None and i.get("fr_wake_map") == layer), None)
    if im is None:
        im = bpy.data.images.load(path, check_existing=False)
        im["fr_wake_map"] = layer
        im.name = f"FR wake map {layer}"
    elif os.path.normcase(bpy.path.abspath(im.filepath)) != os.path.normcase(path):
        im.filepath = path
        im.reload()
    elif not im.has_data:
        im.reload()
    for k, v in (("colorspace_settings.name", "Non-Color"), ("alpha_mode", "CHANNEL_PACKED"),
                 ("use_half_precision", False)):
        owner = im.colorspace_settings if k.startswith("colorspace") else im
        k = k.rsplit(".", 1)[-1]
        if getattr(owner, k) != v:
            setattr(owner, k, v)
    return im


def _install(scene, p: W.Passages) -> None:
    m = p.map
    h, w = m.shape
    _tree("map", {"images": {k: _picture(k, path) for k, path in m.files.items()}, "x0": m.x0, "y0": m.y0,
                  "texel": m.texel, "angle": m.angle, "w": w, "h": h, "reach": m.reach, "beam": m.beam,
                  "lead": m.lead}, fast=_is_fast(scene))


def _passages(scene, end: int, fps: float):
    """The film's passages when they need a map (its files whole on this PC), else None."""
    from . import vessel_work
    tr, moves = track_of(scene, end, fps)
    if tr is None:
        return None
    lay = vessel_work.stored_layout(scene)
    hull = _hull(scene, lay, _long(scene))
    p = W.passages(tr, hull, folder=cache_dir(), always_map=moves)
    if p.kind != "MAP":
        return None
    if not p.map.files:                      # the cache folder cannot be written: this session's own folder
        folder = os.path.join(bpy.app.tempdir, CACHE)
        W.write_map(p.map, folder, W.fingerprint(tr, hull))
    if not p.map.files:
        raise OSError("no folder to keep the picture of the wake in")
    W.tidy(cache_dir(), KEEP)
    return p


def make(scene, end: int, fps: float) -> bool:
    """The built film's map, its numbers keyed. False: the film needs none (one speed throughout)."""
    from . import animation, vessel_work
    p = _passages(scene, end, fps)
    if p is None:
        if FILM in scene:
            del scene[FILM]
        return False
    _install(scene, p)
    frames = np.arange(1, max(int(end), 1) + 1)
    t = frames / float(fps)
    sx, sy = p.shift_at(t)
    cb = animation._channelbag(scene, "SCENE")
    for name, vals in (("way", p.way_at(t)), ("sx", sx), ("sy", sy), ("kn", p.knots_at(t)), ("t", t)):
        vals = np.broadcast_to(np.asarray(vals, float), t.shape)
        _write(scene, name, float(vals[0]))
        keys = [(int(frames[i]), float(vals[i]), "LINEAR", "AUTO") for i in VW.thin(vals, 1e-7)]
        animation._write(cb, f'["{PREFIX + name}"]', 0, keys)
    scene[vessel_work.STEP_TAG] = True
    f = {"end": int(end), "fps": float(fps)}
    f["on"] = _stands_on(scene, f)
    scene[FILM] = json.dumps(f)
    return True


def bake(scene, end: int, fps: float) -> list[str]:
    """Build: the map of a film in which her speed changes, or her way. Returns warnings."""
    from . import vessel_work
    if FILM in scene:
        del scene[FILM]
    out = []
    if vessel_work.stored_layout(scene) is not None:
        try:
            make(scene, end, fps)
        except (W.WakeError, OSError, MemoryError) as exc:
            out.append(f"Vessel at work: the wake is drawn for one speed only ({exc})")
    show(scene)
    return out


def after_clear(scene) -> None:
    """'Clear keys': the live wake of the panel's speed again."""
    if FILM in scene:
        del scene[FILM]
    for name in KEYED:
        if PREFIX + name in scene:
            del scene[PREFIX + name]


def refresh(scene) -> bool:
    """A project just opened: the pictures of its film's map, made again when this PC does not have them. True when it
    made or found them somewhere else. No new datablock when the project has its own (an undo keeps them)."""
    f = film(scene)
    if f is None:
        return False
    have = [i for i in bpy.data.images if i.get("fr_wake_map") and i.users]
    if have and all(os.path.isfile(bpy.path.abspath(i.filepath)) for i in have) and f.get("on") == _stands_on(scene, f):
        return False
    p = _passages(scene, int(f["end"]), float(f["fps"]))
    if p is not None:
        _install(scene, p)
    return True


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    for scene in bpy.data.scenes:
        if FILM not in scene or not hasattr(scene, "fresing"):
            continue
        try:
            refresh(scene)
        except Exception as exc:                  # noqa: BLE001 - never in the way of opening a project
            print("Fresing Render: the wake's map could not be made again:", exc)


def register():
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
