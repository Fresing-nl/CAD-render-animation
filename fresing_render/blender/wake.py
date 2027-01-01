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
KEYED = ("way", "sx", "sy", "kn", "t", "local")        # the film's numbers (map only)
ALONG = "fr_wk_along"                # the sea's fine water goes along with a driven vessel now
LESS = "less"                        # 1 - Trail: missing (a project not synced yet) = 0 = Trail 100 %
FILM = "fr_wk_film"                  # scene: the built film draws a map; what it was made from (JSON)
NODE = "fr_wake_node"                # the group node in the water's material
GROUP = "FR wake"
VERSION = 7                          # of the trees below: raise it when their nodes change
CACHE = "wake"
KEEP = 20                            # maps kept in the cache folder

INPUTS = ("X", "Y", "Time", "Distance", "Foam fade", "Middle X", "Middle Y", "Sign", "Half length", "Half beam",
          "Current ahead", "Current to port", "Still trail")
OUTPUTS = ("White", "Turquoise", "Calm", "Slope X", "Slope Y")        # (her waves: their slope in the sea object's x and y)

# --- the look (study 0597; by eye)
LACE = (0.22, 6.0, 0.65, 0.12)       # the white caps' own lace: noise scale 1/m, detail, roughness, how fast it changes
LACE_FROM = (0.36, 0.64)
# task 0838c, the 3D page only (here the white is ``Grain``'s): the two foam lines beside her as loose patches, never a stripe: patches so long and wide (m), how fast they
# change, white where the noise is above a level that falls from … to … as the line grows, how sharp, how white
ARM_LACE = {"cell": (7.0, 2.2), "speed": 0.12, "level": (0.68, 0.45), "edge": (0.03, 0.09), "white": 0.75}
# task 0838d, round 2: the white of the wake is grain that lies on the water. Its cells: x the vessel's half beam (never less
# than the first, never more than the last, m); how far they are bent, how much finer the grain is, how soft its edge, how
# white it is where it is thin … closed, how fast it changes. ``bare``: how much of the wake's own foam the hollow behind the
# transom has not got yet. ``gaps``: larger holes that tear a band as it gets older: x the cell, how much they take. ``film``:
# right behind a ship's propellers the water between the foam is whitish too: from … to this cover, how white
# ``big``: a second net of cells so much larger, in places instead of the small one: no two holes alike. ``thin``: round the
# solid white a half clear film: so far below its level, how white
FOAM = {"cell": (0.30, 0.26, 1.2), "bend": 1.15, "fine": 3.1, "edge": 0.10, "white": (0.42, 1.0), "speed": 0.10, "bare": 0.85,
        "gaps": (9.0, 0.60), "crest": 0.12, "level": (0.86, 0.14), "heaps": 0.62, "ship": 0.72,
        "film": (0.10, 0.85, 0.62), "big": 2.9, "thin": (0.24, 0.30), "milk": 0.35}
FILM_KNOTS = (4.0, 9.0)              # … nearly none behind a barge that is towed
# the propellers' water never runs straight: its middle wanders in cells of so many half beams, by so many, grown in over so many; how
# far the gap in it wanders
MEANDER = (5.0, 0.55, 14.0, 1.5)
# right behind a ship's propellers the water is whitest: how white, e-fold x half beam, as wide as x half beam; knots: none … all
STERN_WHITE = (0.95, 5.0, (0.45, 1.0), (3.0, 11.0))
ROWS = (0.72, 0.2)                   # the rows of breaking waves beside a ship: how much they cover, on which part of a crest
# … the threads along a ship's side: their cell along, across (x half beam), how thin, how broken
THREADS = {"cell": (1.3, 0.42), "thin": 0.10, "broken": (0.46, 0.60), "curl": 0.8}
WOBBLE_CELL = 0.4                    # the edges wander in cells of half beam / this
STREAK = (1.0 / 90.0, 1.0 / 3.5, 0.45)        # the 3D page only: streaks along the way: 1/m along, across, how much they take away
MOTTLE = 0.40                        # the milky water and the calm lane are never even: how much that takes away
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
    if getattr(b, "channels", None) is not None:           # (the sea's mesh: ``wake_waves`` hands them in)
        return b.channels[prefix + name]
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


def _sum(b, v):
    out = v[0]
    for q in v[1:]:
        out = b.math("ADD", out, q)
    return out


def _lerp(b, p, q, f):
    """p + (q - p) f."""
    return b.math("MULTIPLY_ADD", b.math("SUBTRACT", q, p), f, p)


def _mix(b, p, q, f):
    n = b.new("ShaderNodeMix", data_type="VECTOR")
    for i, v in ((0, f), (4, p), (5, q)):
        b.put(n.inputs[i], v)
    return n.outputs[1]


def _noise(b, vec, scale, detail, rough, other=None, flat=True):
    """On the water's plane: two dimensions, half the work of three. ``other``: another place of it (a number)."""
    if other is not None:
        vec = b.vec("ADD", vec, (31.7 * other, -17.3 * other, 0.0))
    n = b.new("ShaderNodeTexNoise", noise_dimensions="2D" if flat else "3D")
    b.put(n.inputs["Scale"], scale)
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    b.put(n.inputs["Vector"], vec)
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
                b.ramp(fr, W.FAST_WHITE[0], W.FAST_WHITE[1], W.ARM_FOAM, W.ARM_FOAM * (1.0 + W.FAST_ARMS), smooth=True))
    return {"foam": foam, "late": late, "bubbles": bubbles, "slick": slick, "arms": arms}


def high_nodes(b, U, fr, hull: dict):
    """``core.wave_high`` / 2: half the height, 1 m to the side of her way."""
    m = b.math
    c0, c1, c2, c3 = W.HIGH_BOAT
    boat = _mul(b, m("POWER", U, c1), m("POWER", hull["length"], c2), m("POWER", m("MULTIPLY", hull["hb"], W.DRAUGHT), c3), c0)
    fr0, lo, hi = W.HIGH_SHIP
    over = m("MAXIMUM", m("SUBTRACT", fr, fr0), 0.0)
    ship = _mul(b, b.ramp(hull["length"], *W.BLUNT, lo, hi, smooth=True), over, over, m("POWER", hull["length"], 1.0 / 3.0),
                1.0 / W.G)
    near = b.ramp(fr, *W.NEAR_FR, 0.5 * W.NEAR[0], 0.5 * W.NEAR[1], smooth=True)
    near = _lerp(b, near, 0.5 * W.NEAR[2], _up(b, fr, *W.FAST))
    return _mul(b, m("MINIMUM", _mul(b, U, U, m("MAXIMUM", ship, W.HIGH_LEAST)), boat), near)


def kelvin_nodes(b, xb, d, U, hull: dict, reach, knots_now, dist, slow: bool = True, quick: bool = True):
    """Her waves (``core.kelvin`` x the map's edge x ``kelvin_now``): (slope aft along her way, slope away from it, height(), crest():
    -1 … 1 on the divergent waves of her bow).
    The slope is exact – each of the two waves of a train a place sees is a crest whose phase k0 √(1 + t²) (xb - y t) is
    stationary in t there, so its gradient is k0 √(1 + t²) (1, -t) – and is worked out once; a Bump node would work the
    height out three times (a film with a map: 20 % of the render). ``height`` makes the nodes of the height (the sea's mesh,
    ``wake_waves``; the tests). ``dist``: metres from the camera – a wave only some pixels long fades out
    (``VW.KELVIN_SEEN``); None: none does. ``slow``: with her stern's train too (a fast boat has none); ``quick``: with
    the ridges of the narrow V (a slow ship has none)."""
    m = b.math
    y = m("ABSOLUTE", d)
    safe = m("MAXIMUM", U, 0.05)
    k0 = m("DIVIDE", W.G, m("MULTIPLY", safe, safe))
    lam = m("DIVIDE", 2.0 * math.pi, k0)
    fr = m("MULTIPLY", safe, hull["fr"])
    narrow = _up(b, fr, *W.FAST)
    tp = _angle(b, fr)
    high = high_nodes(b, safe, fr, hull)
    if "outside" in hull:
        high = m("MULTIPLY", high, hull["outside"])
    sharp = m("MULTIPLY_ADD", narrow, W.SHARP[1] - W.SHARP[0], W.SHARP[0])
    long = m("MULTIPLY_ADD", m("DIVIDE", safe, W.KNOT), -W.WAVE_FADE[1], -W.WAVE_FADE[0])
    rim = m("MULTIPLY_ADD", narrow, W.RIM, VW.KELVIN_EDGE)
    wt0 = m("MULTIPLY_ADD", narrow, -(1.0 - W.DIVERGENT) * (1.0 - W.FAST_TRANSVERSE), 1.0 - W.DIVERGENT)
    on = _mul(b, m("GREATER_THAN", U, 0.05), _up(b, knots_now, *W.KELVIN_NOW), _down(b, y, m("MULTIPLY", reach, W.EDGE), reach),
              high)
    pixel = None
    if dist is not None:
        # task 0804: a wave only some pixels long in the picture fades out – the size of a pixel from the scene's
        # ``fr_pixel_angle`` (picture size and lens, ``cameras.update_pixel_angle``), so a small picture has no moiré either
        pa = b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=FIN.PIXEL_PROP).outputs["Fac"]
        pa = m("MULTIPLY_ADD", m("LESS_THAN", pa, 1e-9), FIN.PIXEL_ANGLE, pa)       # (not set yet)
        px = m("MAXIMUM", m("MULTIPLY", dist, pa), 1e-9)

        def pixel(length):
            return b.ramp(m("DIVIDE", length, px), *VW.KELVIN_SEEN)

    def train(at, share, ridges=False):
        xp = m("MAXIMUM", at, 1e-3)
        ta = m("DIVIDE", y, xp)
        disc = m("MULTIPLY_ADD", m("MULTIPLY", ta, ta), -8.0, 1.0)
        q = m("SQRT", m("MAXIMUM", disc, 0.0))
        tc = m("MAXIMUM", ta, VW.TAN_MIN)
        tt = m("DIVIDE", m("MULTIPLY", tc, 2.0), m("ADD", q, 1.0))
        td = m("DIVIDE", m("ADD", q, 1.0), m("MULTIPLY", tc, 4.0))

        def wave(t):
            k = m("MULTIPLY", k0, m("SQRT", m("MULTIPLY_ADD", t, t, 1.0)))
            return k, m("MULTIPLY", k, m("MULTIPLY_ADD", y, m("MULTIPLY", t, -1.0), xp))
        wd, wt = _mul(b, _up(b, m("MULTIPLY", ta, math.sqrt(8.0)), *VW.DIVERGENT_FROM), W.DIVERGENT, m("SUBTRACT", 1.0, narrow)), wt0
        kinds = []
        if ridges:                                       # ``core.ridge``
            tv, out = m("DIVIDE", 1.0 / W.RIDGE, tp), m("MULTIPLY", tp, xp)
            lv = m("DIVIDE", lam, m("MULTIPLY_ADD", tv, tv, 1.0))
            mid = m("MAXIMUM", m("MULTIPLY_ADD", out, W.RIDGE, m("MULTIPLY", lv, -0.5)), out)
            inner = m("LESS_THAN", y, mid)
            wide = m("MINIMUM", *(m("MULTIPLY", q, m("MULTIPLY_ADD", inner, s[0] - s[1], s[1]))
                                  for q, s in ((out, W.FAST_SIGMA), (lv, W.RIDGE_WIDE))))
            z = m("MINIMUM", m("DIVIDE", m("ABSOLUTE", m("SUBTRACT", y, mid)), wide), 9.0)
            wv = _mul(b, m("EXPONENT", m("MULTIPLY", m("MULTIPLY", z, z), -1.0)), W.FAST_GAIN, narrow)
            if pixel is not None:
                wv = m("MULTIPLY", wv, pixel(lv))
            kinds.append((wv, tv))
        if pixel is not None:
            wt = m("MULTIPLY", wt, pixel(lam))
            wd = m("MULTIPLY", wd, pixel(m("DIVIDE", lam, m("MULTIPLY_ADD", td, td, 1.0))))
        kinds = [(w, t, *wave(t)) for w, t in [(wt, tt), (wd, td)] + kinds]
        pd = kinds[1][3]
        size = _mul(b, on, share, m("POWER", m("MULTIPLY_ADD", tp, xp, hull["hb"]), -1.0 / 3.0), m("EXPONENT", m("DIVIDE", xp, long)),
                    b.ramp(at, 0.0, m("MULTIPLY", hull["length"], W.ONSET), 0.0, 1.0, smooth=True),
                    b.ramp(disc, 0.0, rim, 0.0, 1.0, smooth=True))

        def steep(p):                                    # -d/dp of ``core.crest``: sin p (1 + 4 sharp cos p)
            return m("MULTIPLY", m("SINE", p), m("MULTIPLY_ADD", m("MULTIPLY", sharp, 4.0), m("COSINE", p), 1.0))

        def crest(p):
            return m("MULTIPLY_ADD", m("COSINE", m("MULTIPLY", p, 2.0)), sharp, m("COSINE", p))
        s = [_mul(b, w, k, steep(p)) for w, _t, k, p in kinds]
        return (m("MULTIPLY", _sum(b, s), m("MULTIPLY", size, -1.0)), lambda: m("COSINE", kinds[-1][3] if ridges else pd),
                m("MULTIPLY", _sum(b, [m("MULTIPLY", v, k[1]) for v, k in zip(s, kinds)]), size),
                lambda: m("MULTIPLY", size, _sum(b, [m("MULTIPLY", crest(p), w) for w, _t, _k, p in kinds])))
    got = [train(m("SUBTRACT", xb, _mul(b, narrow, hull["length"], W.FAST_FROM)), 1.0, quick)]
    if slow:
        got.append(train(m("SUBTRACT", xb, m("MULTIPLY", hull["length"], W.STERN[0])),
                         m("MULTIPLY_ADD", narrow, -W.STERN[1], W.STERN[1])))

    def both(v):
        return v[0] if len(v) == 1 else m("ADD", *v)
    return both([g[0] for g in got]), both([g[2] for g in got]), \
        lambda: both([g[3]() for g in got]), got[0][1]


def bow_nodes(b, xb, d, U, hull: dict) -> tuple:
    """``core.bow``: (slope aft along her way, slope away from it, height, shape 0 … 1)."""
    m, L, hb, (high, at, wide, out) = b.math, hull["length"], hull["hb"], W.BOW
    x = m("MAXIMUM", xb, 0.0)
    r = m("DIVIDE", x, m("MULTIPLY", L, at))
    fore = b.ramp(m("DIVIDE", x, L), 0.0, W.HULL_FORE, 1.0, 0.0)
    side = m("MULTIPLY_ADD", m("SUBTRACT", 1.0, m("MULTIPLY", fore, fore)), hb, m("MULTIPLY", x, out))
    q = m("DIVIDE", m("SUBTRACT", m("ABSOLUTE", d), side), m("MULTIPLY", hb, wide))
    q = m("MAXIMUM", m("MINIMUM", q, 5.0), -5.0)
    bell = m("EXPONENT", m("SUBTRACT", m("SUBTRACT", 1.0, r), m("MULTIPLY", q, q)))
    shape = m("MULTIPLY", r, bell)
    size = _mul(b, U, U, b.ramp(L, *W.BLUNT, 0.4, 1.0, smooth=True), high / (2.0 * W.G),
                _down(b, m("MULTIPLY", U, hull["fr"]), *W.FAST))
    if "outside" in hull:
        size = m("MULTIPLY", size, hull["outside"])
    pull = m("DIVIDE", m("MULTIPLY", q, 2.0), m("MULTIPLY", hb, wide))                 # -d/dy of the bell, / itself
    leaves = m("MULTIPLY_ADD", fore, m("DIVIDE", m("MULTIPLY", hb, 2.0 / W.HULL_FORE), L), out)
    aft = m("MULTIPLY_ADD", m("MULTIPLY", shape, pull), leaves,
            _mul(b, bell, m("SUBTRACT", 1.0, r), m("DIVIDE", 1.0 / at, L), m("GREATER_THAN", xb, 0.0)))
    return m("MULTIPLY", size, aft), _mul(b, size, shape, pull, -1.0), m("MULTIPLY", size, shape), shape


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
    reach = b.math("MAXIMUM", b.math("MULTIPLY", hl, 2.0 * W.REACH_LENGTHS),
                   b.math("MAXIMUM", b.math("MULTIPLY", beam, W.REACH_BEAMS), W.REACH))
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
    square to where d grows (no waves in the one point where two passages meet), and how much longer the way is there than
    hers (``core.Reading.bend``)."""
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
        if getattr(b, "channels", None) is not None:
            return [b.picture(img, uv) for uv in at]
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
            q = [b.sep(col)["Z"] for col, _a in p]
            sx = _lerp(b, b.math("SUBTRACT", q[1], q[0]), b.math("SUBTRACT", q[3], q[2]), ay)
            sy = _lerp(b, b.math("SUBTRACT", q[2], q[0]), b.math("SUBTRACT", q[3], q[1]), ax)
            steep = b.math("MAXIMUM", b.vec("LENGTH", b.comb(sx, sy, 0.0)), 0.1 * m["texel"])
            bend = b.math("MINIMUM", b.math("MAXIMUM", b.math("SUBTRACT", b.math("DIVIDE", m["texel"], steep), 1.0),
                                            W.BENT[0]), W.BENT[1])
            course = grow["Y"], b.math("MULTIPLY", grow["X"], -1.0), b.math("MULTIPLY", bend, b.math("SUBTRACT", 1.0, meet))
        rgb = smooth([col for col, _a in p], *weights, lambda q, r, f: _mix(b, q, r, f))
        return rgb, smooth([a for _c, a in p], *weights, lambda q, r, f: _lerp(b, q, r, f)), weights, course
    return read


def map_nodes(b, ins: dict, hull: dict, m: dict) -> tuple:
    """([last passage, first passage], place in the water's frame, knots now) from the map's pictures ``m`` (``meta``)."""
    x, y = b.math("ADD", ins["X"], channel(b, "sx")), b.math("ADD", ins["Y"], channel(b, "sy"))
    # Both Wake waves and the shader read these keys. Leave the true speed and distance alone.
    hull["outside"] = b.math("SUBTRACT", 1.0, channel(b, "local"))
    if m.get("groups"):
        hull["mix"] = _up(b, channel(b, "t"), m["onset"], m["onset"] + W.release.CHANGE)
    if m.get("until") is not None:
        hull["waves"] = _down(b, channel(b, "t"), m["until"] - 5., m["until"])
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
                    "cx": course[0], "cy": course[1], "bend": course[2]})
    return out, (x, y), channel(b, "kn")


# ---------------------------------------------------------------------------
# the whole wake
# ---------------------------------------------------------------------------

def hull_sockets(b, ins: dict) -> dict:
    length = b.math("MULTIPLY", ins["Half length"], 2.0)
    return {"hb": ins["Half beam"], "length": length, "fade": ins["Foam fade"],
            "fr": b.math("INVERSE_SQRT", b.math("MULTIPLY", length, W.G)),
            "trail": b.math("MAXIMUM", b.math("SUBTRACT", 1.0, channel(b, LESS)), 1e-6)}


def outer_nodes(b, f: dict, hull: dict, bend=0.0):
    """``core.outer``, ``core.middle`` in nodes."""
    m, C, hb, L = b.math, W, hull["hb"], hull["length"]
    x = m("MAXIMUM", m("SUBTRACT", m("ADD", f["xs"], f["lead"]), m("MULTIPLY", L, C.LAND)), 0.0)
    xh = m("DIVIDE", x, hb)
    fr = m("MULTIPLY", f["U"], hull["fr"])
    tx = m("MULTIPLY", _angle(b, fr), x)

    def grown(p):
        g = m("SUBTRACT", 1.0, m("EXPONENT", m("DIVIDE", xh, -p[2])))
        return m("MULTIPLY_ADD", tx, p[3], m("MULTIPLY", hb, m("MULTIPLY_ADD", g, p[1], p[0])))
    more = m("MINIMUM", m("MAXIMUM", m("MULTIPLY_ADD", bend, C.BEND, 1.0), 0.5), 1.8)
    q = m("MINIMUM", m("DIVIDE", m("ABSOLUTE", m("SUBTRACT", m("ABSOLUTE", f["d"]), grown(C.BAND))),
                       m("MULTIPLY", grown(C.BAND_WIDE), more)), 9.0)
    old = m("EXPONENT", m("DIVIDE", m("MAXIMUM", f["age"], 0.0), m("MULTIPLY", tau_nodes(b, f["U"], hull), -2.0 * C.BAND_FADE[3])))
    torn = m("EXPONENT", m("DIVIDE", x, m("MULTIPLY", L, -C.BAND_FADE[0])))
    life = m("MULTIPLY", old, m("MULTIPLY_ADD", old, C.BAND_FADE[2], m("MULTIPLY", torn, C.BAND_FADE[1])))
    return _mul(b, m("EXPONENT", m("MULTIPLY", m("MULTIPLY", q, q), -1.0)), life, b.ramp(xh, 0.0, 0.5, 0.0, 1.0),
                m("MINIMUM", more, 1.2), _up(b, fr, *C.FAST))


def middle_nodes(b, f: dict, hull: dict):
    m, hb = b.math, hull["hb"]
    more = m("MULTIPLY", m("MAXIMUM", f["xs"], 0.0), W.MID_WIDER)
    q = m("DIVIDE", f.get("fork", f["d"]), m("MULTIPLY_ADD", hb, W.MID_FORK[0], more))
    gap = m("EXPONENT", m("MULTIPLY", m("MINIMUM", m("MULTIPLY", q, q), 60.0), -1.0))
    gap = m("MULTIPLY", gap, b.ramp(m("DIVIDE", f["xs"], hb), W.MID_FORK[2], W.MID_FORK[3], 0.0, -W.MID_FORK[1], smooth=True))
    old = m("EXPONENT", m("DIVIDE", m("MAXIMUM", f["xs"], 0.0), m("MULTIPLY", hull["length"], -W.MID_FADE[0])))
    return _mul(b, m("ADD", gap, 1.0), m("MULTIPLY_ADD", old, 1.0 - W.MID_FADE[1], W.MID_FADE[1]), _down(b, m("ABSOLUTE", f["d"]), *(m("MULTIPLY_ADD", hb, k, more) for k in W.MID)))


def rows_nodes(b, f: dict, hull: dict):
    """``core.rows`` in nodes."""
    m, C = b.math, W
    x = m("MAXIMUM", m("ADD", f["xs"], f["lead"]), 1e-3)
    q, far = m("DIVIDE", m("ABSOLUTE", f["d"]), m("MULTIPLY", x, math.tan(C.KELVIN))), m("DIVIDE", x, hull["length"])
    fr = m("MULTIPLY", f["U"], hull["fr"])
    return _mul(b, _up(b, q, C.ROWS[0] - 0.14, C.ROWS[0]), _down(b, q, C.ROWS[1], C.ROWS[1] + 0.05),
                m("EXPONENT", m("DIVIDE", far, -C.ROWS[2])), _up(b, far, 0.02, 0.12),
                _down(b, far, 0.8 * C.ROWS[3], 2.0 * C.ROWS[3]), _up(b, fr, *C.ROWS_FROM), _down(b, fr, *C.FAST))


def threads_nodes(b, f: dict, hull: dict):
    """``core.threads`` in nodes."""
    m, C, hb = b.math, W, hull["hb"]
    x = m("DIVIDE", m("MAXIMUM", m("ADD", f["xs"], f["lead"]), 0.0), hull["length"])
    fore = b.ramp(x, 0.0, C.HULL_FORE, 1.0, 0.0)
    off = m("SUBTRACT", m("ABSOLUTE", f["d"]), m("MULTIPLY", hb, m("MULTIPLY_ADD", m("MULTIPLY", fore, fore), -1.0, 1.0)))
    wide = m("MULTIPLY", hb, m("MULTIPLY_ADD", m("SUBTRACT", 1.0, m("EXPONENT", m("DIVIDE", x, -C.THREAD[2]))), C.THREAD[1],
                               C.THREAD[0]))
    q, fr = m("DIVIDE", off, wide), m("MULTIPLY", f["U"], hull["fr"])
    return _mul(b, _up(b, q, -0.3, 0.1), _down(b, q, 0.35, 1.6), _down(b, x, 0.9, 1.0 + C.THREAD_FADE[0]), C.THREAD_FADE[1],
                m("GREATER_THAN", x, 0.0), _up(b, fr, *C.THREAD_FROM), _down(b, fr, *C.FAST))


def tau_nodes(b, U, hull: dict):
    """``core.foam_tau``."""
    kn = b.math("MAXIMUM", b.math("DIVIDE", U, W.KNOT), W.FOAM_TAU[2])
    return _mul(b, b.math("ADD", b.math("DIVIDE", W.FOAM_TAU[1], kn), W.FOAM_TAU[0]), b.math("DIVIDE", hull["fade"], 4.0),
                hull["trail"])


class Grain:
    """White water that lies still on the water (``FOAM``): closed where it covers all, then holes, then a net, then crumbs.
    ``white(cover)`` with ``cover`` 0 … 1. The pattern itself is made once."""

    def __init__(self, b, here, hb, t, seed=0.0):
        F, m = FOAM, b.math
        self.b, self.seed = b, seed
        cell = m("MINIMUM", m("MAXIMUM", m("MULTIPLY", hb, F["cell"][1]), F["cell"][0]), F["cell"][2])
        self.cell = cell
        at = b.vec("SCALE", here, scale=m("DIVIDE", 1.0, cell))
        bent = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
        for k, v in (("Vector", b.vec("ADD", at, b.comb(0.0, 0.0, m("MULTIPLY", t, F["speed"])))), ("Scale", 1.3), ("Detail", 2.0), ("Roughness", 0.65)):
            b.put(bent.inputs[k], v)
        self.bend = b.vec("SUBTRACT", bent.outputs["Color"], (0.5, 0.5, 0.5))
        bent = b.vec("MULTIPLY_ADD", self.bend, (2.0 * F["bend"],) * 3, at)
        net = b.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="DISTANCE_TO_EDGE")
        b.put(net.inputs["Vector"], bent)
        net.inputs["Scale"].default_value = 1.0
        net = b.ramp(net.outputs["Distance"], 0.0, 0.42, 1.0, 0.0)
        big = _noise(b, bent, 1.0 / F["big"], 2.0, 0.6)
        big = b.ramp(m("ABSOLUTE", m("SUBTRACT", big, 0.5)), 0.0, 0.16, 1.0, 0.0)
        self.wide = gaps = _noise(b, at, 1.0 / F["gaps"][0], 3.0, 0.62)
        where = b.ramp(gaps, 0.46, 0.64, 0.0, 1.0, smooth=True)
        net = _lerp(b, net, m("MAXIMUM", big, m("MULTIPLY", net, 0.45)), where)
        fine = _noise(b, bent, F["fine"], 5.0, 0.74)
        self.fine = b.ramp(fine, 0.28, 0.72, 0.0, 1.0)
        self.gaps = b.ramp(gaps, 0.36, 0.60, F["gaps"][1], 0.0)
        self.body = m("MULTIPLY_ADD", net, 0.40, m("MULTIPLY", self.fine, 0.60))
        # the grain of closed white: light and shade of its small heaps
        self.heaps = b.ramp(fine, 0.36, 0.64, 0.0, 1.0)

    def white(self, cover):
        b, F = self.b, FOAM
        cover = b.math("SUBTRACT", cover, b.math("MULTIPLY", self.gaps, b.ramp(cover, 0.35, 0.95, 1.0, 0.0)))
        level = b.math("MULTIPLY_ADD", cover, FOAM["level"][1] - FOAM["level"][0], FOAM["level"][0])
        on = b.ramp(self.body, b.math("SUBTRACT", level, F["edge"]), b.math("ADD", level, F["edge"]), 0.0, 1.0, smooth=True)
        bright = b.math("MULTIPLY_ADD", self.heaps, F["heaps"], b.ramp(cover, 0.1, 0.8, F["white"][0], F["white"][1] - F["heaps"]))
        low, much = F["thin"]
        soft = _mul(b, b.ramp(self.body, b.math("SUBTRACT", level, low), level, 0.0, much, smooth=True), self.heaps)
        return b.math("MULTIPLY", b.math("MAXIMUM", b.math("MULTIPLY", on, bright), soft), b.ramp(cover, 0.02, 0.10, 0.0, 1.0))

    def film(self, cover):
        """The whitish water between a ship's foam right behind her, uneven as smoke."""
        lo, hi, much = FOAM["film"]
        return _mul(self.b, self.b.ramp(cover, lo, hi, 0.0, much, smooth=True), self.b.math("MULTIPLY_ADD", self.heaps, 0.7, 0.3))

    def threads(self, f, much, hb, t):
        """Thin lines along her side, torn: where a bent noise passes its middle."""
        b, T, m = self.b, THREADS, self.b.math
        at = b.comb(m("DIVIDE", f["s"], m("MULTIPLY", hb, T["cell"][0])), m("DIVIDE", f["d"], m("MULTIPLY", hb, T["cell"][1])),
                    m("MULTIPLY_ADD", t, 0.02, self.seed))
        at = b.vec("MULTIPLY_ADD", self.bend, (T["curl"], 2.0 * T["curl"], 0.0), at)          # (they curl up beside her)
        n = _noise(b, at, 1.0, 3.0, 0.55, flat=False)
        line = b.ramp(m("ABSOLUTE", m("SUBTRACT", n, 0.5)), 0.0, T["thin"], 1.0, 0.0)
        some = b.ramp(self.wide, *T["broken"], 1.0, 0.0)
        return self.white(_mul(b, m("MULTIPLY", line, some), b.ramp(much, 0.0, 0.6, 0.0, 1.0), 0.95))


def _packet(b, img, slopes, u, age, x, y, hb, outside):
    """One birth time, shared by every slot in the window."""
    m, R = b.math, W.release
    zs, dx, dy, extent = [], [], [], 0.

    def sample(u, v):
        uv = b.comb(u, v, 0.)
        if getattr(b, "channels", None) is not None:
            rgb, alpha = b.picture(img, uv)
        else:
            n = b.new("ShaderNodeTexImage", interpolation="Closest", extension="EXTEND")
            n.image = img
            b.put(n.inputs["Vector"], uv)
            rgb, alpha = n.outputs["Color"], n.outputs["Alpha"]
        col = b.sep(rgb)
        return col["X"], col["Y"], col["Z"], alpha

    def sq(a):
        return m("MULTIPLY", a, a)

    x0, y0, co, si = sample(u, 1./6)
    c, k, amp, inv = sample(u, .5)
    run = m("MULTIPLY", age, c)
    rx, ry = m("SUBTRACT", x, x0), m("SUBTRACT", y, y0)
    along = m("MULTIPLY_ADD", rx, co, m("MULTIPLY", ry, si))
    v = m("SUBTRACT", m("MULTIPLY", ry, co), m("MULTIPLY", rx, si))
    side = m("SQRT", m("ADD", sq(v), sq(hb)))
    speed, tv, kx, high = sample(u, 5./6)
    apex = m("MULTIPLY", speed, age)
    centre = m("DIVIDE", m("MULTIPLY", .5, apex), m("ADD", 1., sq(tv)))
    r = m("SUBTRACT", m("MULTIPLY_ADD", tv, m("ABSOLUTE", v), along), apex)
    wa, wb = (m("MULTIPLY_ADD", speed, a, hb) for a in (.72, .6))
    da = m("SUBTRACT", along, centre)
    q = m("ADD", sq(m("DIVIDE", da, wa)), sq(m("DIVIDE", r, wb)))
    fade = _mul(b, _up(b, age, 0., R.RISE), _down(b, age, *R.FADE), outside)
    strength = m("DIVIDE", m("MULTIPLY", high, fade), m("MULTIPLY_ADD", .23, age, 1.))
    size = m("MULTIPLY", strength, m("EXPONENT", m("MULTIPLY", q, -1.)))
    phase = m("MULTIPLY", kx, r)
    z = m("MULTIPLY", size, m("COSINE", phase))
    zs.append(z)
    if slopes:
        dr = m("ADD", _mul(b, -2., z, m("DIVIDE", r, sq(wb))), _mul(b, -1., kx, size, m("SINE", phase)))
        du = m("ADD", dr, _mul(b, -2., z, m("DIVIDE", da, sq(wa))))
        dv = _mul(b, dr, tv, m("SIGN", v))
        dx.append(m("SUBTRACT", m("MULTIPLY", co, du), m("MULTIPLY", si, dv)))
        dy.append(m("MULTIPLY_ADD", si, du, m("MULTIPLY", co, dv)))
    else:
        extent = m("MAXIMUM", extent, _mul(b, m("GREATER_THAN", strength, 0.), m("LESS_THAN", q, 15.)))
    along = m("MULTIPLY_ADD", m("SUBTRACT", side, hb), R.FAN, along)
    beam = m("MULTIPLY", hb, 2.)
    wide = m("MULTIPLY_ADD", run, R.SPREAD, beam)
    a = m("MULTIPLY_ADD", run, -.5, along)
    q = m("ADD", sq(m("MULTIPLY", a, inv)), sq(m("DIVIDE", v, wide)))
    env = _mul(b, amp, fade, m("DIVIDE", beam, wide))
    size = m("MULTIPLY", env, m("EXPONENT", m("MULTIPLY", q, -1.)))
    phase = m("MULTIPLY", k, m("SUBTRACT", along, run))
    z = m("MULTIPLY", size, m("COSINE", phase))
    zs.append(z)
    if slopes:
        du = m("ADD", _mul(b, -2., z, a, sq(inv)), _mul(b, -1., k, size, m("SINE", phase)))
        dv = m("ADD", _mul(b, du, R.FAN, m("DIVIDE", v, side)), _mul(b, -2., z, m("DIVIDE", v, sq(wide))))
        dx.append(m("SUBTRACT", m("MULTIPLY", co, du), m("MULTIPLY", si, dv)))
        dy.append(m("MULTIPLY_ADD", si, du, m("MULTIPLY", co, dv)))
    else:
        # At the rim the envelope is below a millionth of the height.
        extent = m("MAXIMUM", extent, _mul(b, m("GREATER_THAN", env, 0.), m("LESS_THAN", q, 15.)))
    return _sum(b, zs), [_sum(b, d) for d in (dx, dy)] if slopes else extent


def _packet_group(img, slopes):
    # Reuse one small group. Inserting a thousand links into the main tree on each
    # Build is very slow in Blender. Both trees use the same persistent image ID.
    from . import surroundings as S, wake_waves
    kind = "Shader" if slopes else "Geometry"
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_wake_packet") == kind), None)
    if ng is None:
        ng = bpy.data.node_groups.new("FR passing wave " + kind, kind + "NodeTree")
        ng["fr_wake_packet"] = kind
        for name in ("Column", "Age", "X", "Y", "Half beam", "Outside"):
            ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat")
        for name in (("Height", "Dx", "Dy") if slopes else ("Height", "Extent")):
            ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
    if ng.get("fr_packet_version") != VERSION or ng.get("fr_packet_image") != img:
        ng.nodes.clear()
        b = S._NB(ng) if slopes else wake_waves._Geo(ng, {})
        ins = b.new("NodeGroupInput").outputs
        out = b.new("NodeGroupOutput").inputs
        z, ds = _packet(b, img, slopes, *list(ins)[:6])
        for i, v in enumerate([z] + (ds if slopes else [ds])):
            b.put(out[i], v)
        ng["fr_packet_version"] = VERSION
        ng["fr_packet_image"] = img
    return ng


def following(b, meta, x, y, hull, slopes):
    """Sample by seconds since the first change. The three texels per slot are independent of position."""
    m = b.math
    start, width, img = meta["groups"]
    t = m("SUBTRACT", channel(b, "t"), start)
    stamp = m("FLOOR", t)
    zs, dx, dy, extent = [], [], [], 0.
    group = _packet_group(img, slopes) if hasattr(b, "nt") else None
    for lag in range(W.release.LIFE):
        u = m("DIVIDE", m("ADD", stamp, .5-lag), float(width))
        age = m("ADD", m("SUBTRACT", t, stamp), float(lag))
        args = (u, age, x, y, hull["hb"], m("MULTIPLY", hull["outside"], hull.get("mix", 1.)))
        if group is None:  # numerical node reader
            z, ds = _packet(b, img, slopes, *args)
        else:
            node = b.new("ShaderNodeGroup" if slopes else "GeometryNodeGroup", node_tree=group)
            for sock, v in zip(node.inputs, args):
                b.put(sock, v)
            z = node.outputs[0]
            ds = [node.outputs[1], node.outputs[2]] if slopes else node.outputs[1]
        zs.append(z)
        if slopes:
            dx.append(ds[0])
            dy.append(ds[1])
        else:
            extent = m("MAXIMUM", extent, ds)
    return _sum(b, zs), [_sum(b, d) for d in (dx, dy)] if slopes else extent


def travel_nodes(b, f, knots, hull, variable):
    """Crest distance, birth speed and lifetime. Keep the pressure wave at the hull separate."""
    m = b.math
    if not variable:
        return m("ADD", f["xs"], f["lead"]), knots, hull
    life = _down(b, f["age"], *W.release.OLD)
    if "mix" in hull:
        life = m("MULTIPLY", life, m("SUBTRACT", 1., hull["mix"]))
    travel = _lerp(b, f["xs"], m("MULTIPLY", f["age"], f["U"]), _up(b, f["age"], 0., W.release.DETACH))
    return (m("ADD", travel, f["lead"]), m("DIVIDE", f["U"], W.KNOT),
            dict(hull, outside=_mul(b, hull["outside"], life, hull.get("waves", 1.))))


def reached(b, layers: list) -> dict:
    """… and of her waves those of the passage she has reached."""
    last = layers[0]
    w = {k: last[k] for k in ("d", "xs", "s", "U", "lead", "reach", "cx", "cy", "age")}
    if len(layers) > 1:
        first = layers[1]
        there = b.math("MULTIPLY", b.math("GREATER_THAN", b.math("ADD", last["xs"], last["lead"]), 0.0),
                       b.math("LESS_THAN", b.math("ABSOLUTE", last["d"]), last["reach"]))
        for k in w:
            if first[k] is not last[k] and not isinstance(last[k], (int, float)):
                w[k] = _lerp(b, first[k], last[k], there)
    return w


def wake_nodes(b, ins: dict, m: dict | None = None, plain: bool = False, fast: bool = False) -> dict:
    """The four outputs as sockets. ``m``: the map (None: the closed form). ``plain`` (the tests): the fields before the
    texture – ``core.fields``' ``foam``, ``bubbles``, ``slick``, ``arms``, ``kelvin``."""
    hull = hull_sockets(b, ins)
    layers, (x, y), knots = straight_nodes(b, ins, hull) if m is None else map_nodes(b, ins, hull, m)
    variable = m and m.get("variable")
    t = ins["Time"]
    here = b.comb(x, y, 0.0)
    wob = 0.0
    if not plain:
        seed = b.math("MULTIPLY", b.math("FRACT", b.math("MULTIPLY", hull["length"], 0.377)), 60.0)      # no two vessels alike
        here = b.vec("ADD", here, b.comb(b.math("MULTIPLY", seed, 7.3), b.math("MULTIPLY", seed, -4.1), 0.0))
        cells = _noise(b, here, b.math("DIVIDE", WOBBLE_CELL, hull["hb"]), 3.0, 0.62)
        wob = _mul(b, b.ramp(cells, 0.3, 0.7, -1.0, 1.0), hull["hb"], W.WOBBLE[0])
        grain = Grain(b, here, hull["hb"], t, seed)
        wander = b.ramp(_noise(b, here, b.math("DIVIDE", 1.0 / MEANDER[0], hull["hb"]), 2.0, 0.5, 3.0), 0.3, 0.7, -MEANDER[1], MEANDER[1])
        wander = b.math("MULTIPLY", wander, hull["hb"])
        fork = b.ramp(_noise(b, here, b.math("DIVIDE", 1.7 / MEANDER[0], hull["hb"]), 3.0, 0.6, 9.0), 0.3, 0.7, -MEANDER[3], MEANDER[3])
        fork = b.math("MULTIPLY", fork, hull["hb"])            # (one of the two tails now thicker, now thinner, now they meet)
    for f in layers:
        f.update(field_nodes(b, f["d"], f["age"], f["xs"], f["U"], f["beam"], f["reach"], hull, wob))
        if variable:
            tail = _up(b, f["xs"], 0., b.math("MULTIPLY", hull["hb"], 1.6))
            for name in ("foam", "bubbles"):
                f[name] = b.math("MULTIPLY", f[name], tail)
        sail = _down(b, b.math("ABSOLUTE", f["d"]), b.math("MULTIPLY", f["reach"], W.EDGE), f["reach"])
        sail = b.math("MULTIPLY", sail, b.ramp(b.math("DIVIDE", f["lead"], hull["length"]), 0.5, 1.0, 0.0, 1.0))
        if fast or plain:
            loose = f if plain else dict(f, d=b.math("MULTIPLY_ADD", wob, 0.7, b.math("ABSOLUTE", f["d"])))
            f["outer"] = b.math("MULTIPLY", outer_nodes(b, loose, hull, f.get("bend", 0.0)), sail)
        if not fast or plain:
            now = b.math("MULTIPLY", sail, _up(b, knots, *W.KELVIN_NOW))
            f["threads"], f["rows"] = (b.math("MULTIPLY", fn(b, f, hull), now) for fn in (threads_nodes, rows_nodes))
        if not plain:
            away = b.ramp(f["xs"], 0.0, b.math("MULTIPLY", hull["hb"], MEANDER[2]), 0.0, 1.0)
            grown = b.math("MULTIPLY_ADD", wander, away, b.math("MULTIPLY", wob, b.math("MULTIPLY_ADD", away, 0.85, 0.15)))
            f["cover"] = b.math("SUBTRACT", b.ramp(f["foam"], 0.0, 0.7, 0.0, 1.0), f["late"])
            if not fast:                           # (a ship's screw: churned, not closed)
                white, long, wide, kn = STERN_WHITE
                ad = b.math("ABSOLUTE", b.math("ADD", f["d"], b.math("MULTIPLY", wob, 0.8)))
                aft = b.math("MAXIMUM", f["xs"], 0.0)
                fresh = _mul(b, b.math("EXPONENT", b.math("DIVIDE", aft, b.math("MULTIPLY", hull["hb"], -long))), white, sail,
                             b.math("GREATER_THAN", f["xs"], 0.0), _up(b, b.math("DIVIDE", f["U"], W.KNOT), *kn),
                             _down(b, ad, *(b.math("MULTIPLY", hull["hb"], q) for q in wide)))
                if variable:
                    fresh = b.math("MULTIPLY", fresh, _down(b, f["age"], 0., 8.))
                f["cover"] = b.math("MAXIMUM", b.math("MULTIPLY", f["cover"], FOAM["ship"]), fresh)
            if fast:                               # her propellers' band between the outer two: dark, smooth water beside it
                mid = middle_nodes(b, dict(f, d=b.math("ADD", f["d"], grown), fork=b.math("ADD", f["d"], b.math("MULTIPLY", fork, away))), hull)
                f["cover"], f["bubbles"] = b.math("MULTIPLY", f["cover"], mid), b.math("MULTIPLY", f["bubbles"], mid)
    last = layers[0]
    out = {k: last[k] for k in ("foam", "bubbles", "slick", "arms", "outer", "rows", "threads", "cover") if k in last}
    if len(layers) > 1:                        # two passages: the larger …
        out = {k: b.math("MAXIMUM", v, layers[1][k]) for k, v in out.items()}
    w = reached(b, layers)
    # The bow stays attached. On a second pass the older waves keep travelling too.
    ahead = _mul(b, b.ramp(b.math("DIVIDE", w["lead"], hull["length"]), 0.5, 1.0, 0.0, 1.0), _up(b, knots, *W.KELVIN_NOW))
    live = b.math("MULTIPLY", knots, W.KNOT) if variable else w["U"]
    bow = bow_nodes(b, b.math("ADD", w["xs"], w["lead"]), w["d"], live, hull)
    slope = [0., 0.]
    heights = []
    for i, f in enumerate(layers if variable else [w]):
        xb, born, h = travel_nodes(b, f, knots, hull, variable)
        aft, off, height, wave = kelvin_nodes(b, xb, f["d"], f["U"], h, f["reach"], born,
                                             ins["Distance"], slow=variable or not fast, quick=fast or plain)
        if plain:
            heights.append(height())
        if not i:
            crest = wave
        off = b.math("MULTIPLY", off, b.math("SIGN", f["d"]))
        slope = [b.math("ADD", old, b.math("SUBTRACT", b.math("MULTIPLY", off, q), b.math("MULTIPLY", aft, f[p])))
                 for old, p, q in zip(slope, ("cx", "cy"), (b.math("MULTIPLY", f["cy"], -1.), f["cx"]))]
    side = b.math("MULTIPLY", bow[1], b.math("SIGN", w["d"]))
    slope = [b.math("MULTIPLY_ADD", ahead, b.math("SUBTRACT", b.math("MULTIPLY", side, q),
                                                b.math("MULTIPLY", bow[0], w[p])), old)
             for old, p, q in zip(slope, ("cx", "cy"), (b.math("MULTIPLY", w["cy"], -1.), w["cx"]))]
    if m and m.get("groups"):
        z, ds = following(b, m, x, y, hull, True)
        heights.append(z)
        slope = [b.math("ADD", a, d) for a, d in zip(slope, ds)]
    if plain:
        return dict(out, kelvin=_sum(b, heights), bow=b.math("MULTIPLY", bow[2], ahead), slope=slope)
    patch = b.ramp(_noise(b, here, PATCH[0], 1.0, 0.6), 0.3, 0.7, 1.0 - PATCH[1], 1.0)
    clouds = b.ramp(cells, 0.32, 0.66, 0.25, 1.0, smooth=True)
    # (its edge is eaten into by the same clouds: never a soft straight stripe)
    # (a fast boat's is young: eaten deeper, by the clouds and by where her foam has its holes)
    ragged = b.math("MULTIPLY_ADD", clouds, 0.75, b.math("SUBTRACT", out["bubbles"], 0.80))
    if fast:
        eaten = b.math("MULTIPLY", b.ramp(grain.wide, 0.36, 0.62, 0.0, 1.0), b.ramp(cells, 0.30, 0.62, 0.35, 1.0))
        ragged = b.math("MULTIPLY_ADD", eaten, 0.95, b.math("SUBTRACT", out["bubbles"], 1.0))
        # (and her calm lane is no straight stripe: its light comes and goes, its edge is eaten into)
        lane = b.math("MULTIPLY_ADD", eaten, 0.95, b.math("SUBTRACT", out["slick"], 1.0))
        out["slick"] = _mul(b, out["slick"], b.ramp(lane, -0.05, 0.65, 0.0, 1.0, smooth=True))
    patch = _mul(b, patch, clouds, b.ramp(ragged, -0.05, 0.30, 0.0, 1.0, smooth=True))
    streak = b.math("MULTIPLY_ADD", clouds, MOTTLE / 0.75, 1.0 - MOTTLE / 0.75)
    far = b.ramp(ins["Distance"], FAR[0], FAR[1], 1.0, FAR[2])
    if fast:
        white, bubbles, slope = fast_nodes(b, out, slope, grain, crest())
    else:                                          # the first of the waves beside her break, in short rows
        rows = b.math("MULTIPLY", b.ramp(out["rows"], 0.0, 0.45, 0.0, ROWS[0]), b.ramp(crest(), ROWS[1], 1.0, 0.0, 1.0))
        breaks = _mul(b, bow[3], ahead, W.BOW_WHITE, _up(b, b.math("MULTIPLY", w["U"], hull["fr"]), *W.THREAD_FROM))
        white, bubbles = grain.white(b.math("MAXIMUM", b.math("MAXIMUM", out["cover"], rows), breaks)), out["bubbles"]
        # (milky water, not grey: most of it the turquoise's, a little white)
        film = b.math("MULTIPLY", grain.film(out["cover"]), _up(b, knots, *FILM_KNOTS))
        white = b.math("MAXIMUM", white, b.math("MULTIPLY", film, FOAM["milk"]))
        white = b.math("MAXIMUM", white, grain.threads(last, out["threads"], hull["hb"], t))
    turquoise = _mul(b, bubbles, patch, b.math("MULTIPLY_ADD", streak, 0.5, 0.5))
    if not fast:
        turquoise = b.math("MAXIMUM", turquoise, b.math("MINIMUM", b.math("MULTIPLY", film, 1.8), 1.0))
    calm = _mul(b, out["slick"], streak, far)
    if "outside" in hull:
        white, turquoise, calm = (b.math("MULTIPLY", v, hull["outside"]) for v in (white, turquoise, calm))
    return {"White": white, "Turquoise": turquoise, "Calm": calm, "Slope X": slope[0], "Slope Y": slope[1]}


def fast_nodes(b, out: dict, slope, grain, crest) -> tuple:
    """The white, the turquoise and the slope behind a fast boat (task 0838d): her outer bands (more of it on the crests of her
    waves), her propellers' band, and the hollow and the rooster tail as the sea's shape wrote them into its points
    (``wake_fast.ATTR``: slope along x and y, white, smooth). In the bare hollow behind the transom neither foam nor bubbles yet."""
    from . import wake_fast
    n = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=wake_fast.ATTR)
    v = b.new("ShaderNodeSeparateColor")
    b.put(v.inputs[0], n.outputs["Color"])
    bare = b.math("MULTIPLY_ADD", n.outputs["Alpha"], -FOAM["bare"], 1.0)
    outer = b.math("MULTIPLY", out["outer"], b.math("MULTIPLY_ADD", crest, FOAM["crest"], 1.0))
    cover = b.math("MAXIMUM", b.math("MAXIMUM", outer, b.math("MULTIPLY", out["cover"], bare)), v.outputs[2])
    return grain.white(cover), b.math("MULTIPLY", out["bubbles"], bare), \
        [b.math("ADD", s, v.outputs[k]) for k, s in enumerate(slope)]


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
    from . import wake_waves                   # (0838d: the same waves in the sea's mesh)
    wake_waves.sync(scene)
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
    _go_along(scene)


def _go_along(scene) -> None:
    """The sea's fine water goes along with a vessel that is driven."""
    from . import surroundings, vessel_sail, wake_fast
    sh = wake_fast._driven(scene)
    if sh is not None or scene.get(ALONG):
        surroundings.follow_her(scene, vessel_sail._top(sh) if sh is not None else None)
        if sh is not None:
            scene[ALONG] = 1
        else:
            del scene[ALONG]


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
    from . import wake_waves
    h, w = m.shape
    look = {"images": {k: _picture(k, path) for k, path in m.files.items()}, "x0": m.x0, "y0": m.y0,
            "texel": m.texel, "angle": m.angle, "w": w, "h": h, "reach": m.reach, "beam": m.beam, "lead": m.lead}
    look["variable"] = p.variable
    if np.isfinite(p.last_motion):
        look["until"] = p.last_motion + W.release.OLD[1]
    if p.groups is not None:
        start, rows = p.groups
        path = m.files["last"][:-len("last.exr")] + "following.exr"
        W._swap_in(path, W.exr_bytes(rows))
        look["onset"] = p.onset
        look["groups"] = start, rows.shape[1], _picture("following", path)
    _tree("map", look, fast=_is_fast(scene))
    # The map tree is rebuilt in place. A previous film can have fewer inputs.
    for group in bpy.data.node_groups:
        if group.library is None and group.get("fr_waves_tree") == "map" and PREFIX + "local" not in group.interface.items_tree:
            group.interface.new_socket(PREFIX + "local", in_out="INPUT", socket_type="NodeSocketFloat")
    wake_waves.install(look)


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
    _write(scene, "local", 0.0)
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
    from . import wake_fast
    ship = wake_fast._driven(scene)
    if ship is not None:
        f["drive"] = ship.uid
    if p.groups is not None and np.any(p.groups[1][1, :, 2] > 1e-4):
        f["ride"] = True
    f["on"] = _stands_on(scene, f)
    scene[FILM] = json.dumps(f)
    if f.get("ride") and ship is None:
        from . import vessel_motion
        vessel_motion.sync(scene)
    return True


def mapped(scene, ship, first, path):
    """Where the *visible sea* can draw this vessel's wave. A shader group called 'none', an
    unrelated ship's map and a speed on a sailing line are not a drive through the scene."""
    from . import animation, drive_sea, vessel_sail, vessel_work, wading, wake_fast, wake_waves
    f = film(scene)
    if not f or ship is None or f.get("drive") != ship.uid:
        return None
    # This map belongs to her. If it cannot be used, mute its remaining outputs too.
    unavailable = np.zeros(len(path), bool)
    if not vessel_sail.is_keyed(ship) or not drive_sea.driven(ship) or not wake_fast.hers(scene, ship):
        return unavailable
    sea = wading.sea_object(scene)
    mod = sea.modifiers.get(wake_waves.MOD) if sea is not None else None
    mat = sea.active_material if sea is not None else None
    node = mat.node_tree.nodes.get(NODE) if mat and mat.node_tree else None
    bag = animation._bag(scene)
    if (not mod or not mod.show_render or not mod.show_viewport or not mod.node_group
            or mod.node_group.get("fr_waves_tree") != "map" or not node or node.mute or not node.node_tree
            or node.node_tree.get("fr_wake_tree") != "map" or "fr_wake" not in sea
            or not vessel_work.stored_layout(scene) or not bag or PREFIX + "local" not in scene):
        return unavailable
    keys = {k: bag.fcurves.find(f'["{PREFIX + k}"]') for k in KEYED if k != "local"}
    if any(fc is None or fc.mute for fc in keys.values()):
        return unavailable
    images = [n.image for n in node.node_tree.nodes if n.type == "TEX_IMAGE"]
    if not images or any(i is None or not (i.packed_file or os.path.isfile(bpy.path.abspath(i.filepath))) for i in images):
        return unavailable
    frames = np.arange(first, first + len(path))
    fps = scene.render.fps / scene.render.fps_base
    track = drive_sea.wake_track(scene, frames, frames / fps)
    if track is None or len(track.t) != len(path) or not math.isclose(fps, f["fps"]):
        return unavailable
    knots = np.array([keys["kn"].evaluate(float(i)) for i in frames])
    moving = np.linalg.norm(np.gradient(path[:, :2, 3], axis=0), axis=1) * fps if len(path) > 1 else np.zeros(len(path))
    return ((frames >= 1) & (frames <= f["end"]) & (moving > 0.2) & (knots * W.KNOT > wake_waves.SLOW)
            & (track.u > 0) & np.isfinite(path).all(axis=(1, 2)))


def local_water(scene, first=1, share=None):
    """Key the complement on the existing map action, once at planning time. No scene action
    is created here. Removing the tick gives the whole wave back to the mapped wake."""
    from . import animation
    if PREFIX + "local" not in scene:
        return
    bag = animation._bag(scene)
    if bag is None or not scene.animation_data.action.get(animation.TAG):
        return
    path = f'["{PREFIX}local"]'
    fc = bag.fcurves.find(path)
    if share is None or not np.any(share):
        if fc is not None:
            bag.fcurves.remove(fc)
        _write(scene, "local", 0.0)
        return
    keys = [(int(first + k), float(share[k]), "LINEAR", "AUTO") for k in VW.thin(share, 1e-7)]
    if fc is not None and len(fc.keyframe_points) == len(keys) and all(
            pt.co.x == x and abs(pt.co.y - y) < 1e-6 for pt, (x, y, _, _) in zip(fc.keyframe_points, keys)):
        return
    animation._write(bag, path, 0, keys)
    _write(scene, "local", share[min(max(scene.frame_current - first, 0), len(share) - 1)])
    scene.update_tag()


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
    timed = (film(scene) or {}).get("ride")
    if FILM in scene:
        del scene[FILM]
    if timed:
        from . import vessel_motion
        vessel_motion.sync(scene)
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
