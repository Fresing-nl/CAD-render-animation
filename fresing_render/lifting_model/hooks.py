"""Hooks and hook blocks of the built-in and made cranes (task 0807a): invented shapes in real sizes.

Three kinds (``Spec.kind``), chosen from the crane's own numbers (``spec_of``):

* ``single`` – a forged single hook with a latch, hung by its nut on a crosshead between two cheek plates;
* ``double`` – a double hook (ramshorn) from ``DOUBLE_FROM`` tonnes on, a hole through its middle for a shackle;
* ``ball``   – one rope fall: a wedge socket, a round weight and a small hook on a swivel.

**The frame**: mm, the origin is the **hook point** (where a sling lies, plumb under the head sheave), z up, the
sheaves turn about y. The block's sheaves stand exactly where the app's reeving wants them
(``core/lifting_reeve.path``: the axle ``axle`` above the hook point, the rope's middle at ``rope_r`` round it, ``pitch``
apart): the drawn rope runs in their grooves. Everything follows from the numbers, so "Make a crane" gets the same.

``light=True``: the same outside, few triangles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Part
from . import common as K
from . import details as D

DOUBLE_FROM = 160.0               # t: from here on a block carries a double hook
PAINT = K.BOOM_YELLOW
SHEAVE = (0.16, 0.17, 0.18)

# the parts of HOOK BLOCK.ASM by name (they hang on the hoist and move against the rest of the crane)
NAMES = ("HOOK BLOCK", "HOOK LATCH", "BLOCK ", "WINCH LINE WEIGHT", "ROPE SOCKET", "ROPE WEDGE", "WIRE ROPE")


def in_block(name: str) -> bool:
    return name.startswith(NAMES)


# The forged single hook in units of its seat's diameter: x, z, heading, depth, width inside, width outside
# (the line runs down the shank, round the back, under the seat and up to the tip).
SINGLE = [(0.0, 1.70, -90, .50, .50, .50), (0.0, 1.56, -92, .50, .50, .50), (-.18, 1.32, -120, .53, .49, .45),
          (-.57, 1.02, -132, .60, .51, .42), (-.83, .5, -90, .66, .56, .40), (-.601, -.101, -45, .70, .59, .40),
          (0.0, -.36, 0, .72, .60, .40), (.587, -.087, 45, .66, .55, .37), (.76, .50, 90, .52, .43, .31),
          (.735, .78, 98, .36, .31, .23), (.700, .97, 102, .23, .20, .15), (.684, 1.045, 102, .11, .10, .08)]
# One horn of the double hook, units of a horn's seat: from inside the shank round its seat (centre .84, .95) to the tip
DOUBLE = [(.02, 1.42, -90, .44, .44, .44), (.06, 1.10, -86, .50, .52, .46), (.13, .72, -76, .58, .56, .50),
          (.36, .33, -42, .66, .57, .46), (.84, .12, 0, .66, .56, .40), (1.32, .47, 45, .56, .48, .35),
          (1.55, .95, 90, .42, .37, .27), (1.535, 1.18, 98, .30, .26, .20), (1.505, 1.36, 101, .18, .16, .12),
          (1.492, 1.43, 101, .09, .08, .06)]

# its middle, from under the hole up to the shank
MIDDLE = [(0.0, -.385, 90, .62, .26, .26), (0.0, -.33, 90, .90, .40, .40), (0.0, -.15, 90, 1.16, .55, .55),
          (0.0, .26, 90, 1.24, .64, .64), (0.0, .70, 90, 1.02, .62, .62), (0.0, 1.10, 90, .74, .585, .585),
          (0.0, 1.40, 90, .578, .578, .578)]


@dataclass(frozen=True)
class Spec:
    """What a hook block is made from (mm, t)."""
    kind: str                     # single | double | ball
    rated: float                  # t: written on its plate
    sheaves: int
    rope_d: float
    rope_r: float                 # the rope's middle round a block sheave
    pitch: float                  # from sheave to sheave
    axle: float                   # the sheaves' axle above the hook point
    height: float                 # the block's height above the hook point
    head_r: float = 0.0           # the head sheaves: the rope's middle, their pitch and number (the fixed point)
    head_pitch: float = 0.0
    heads: int = 0
    dead: float = 0.0             # the rope's fixed end beside the last head sheave (0: one pitch)
    ropes: int = 1                # two ropes: a fixed end on each side, ``sheaves`` and ``heads`` count both ropes'
    forging_r: float = 0.0        # original pitch radius used to size the hook, before a wheel upgrade


def kind_for(rated: float, falls: int) -> str:
    return "ball" if falls < 2 else "double" if rated >= DOUBLE_FROM else "single"


def spec_of(c) -> Spec:
    """The hook block of a crane class (``classes.CLASSES`` or a made one)."""
    from . import classes as C, equipment as E
    from ..core import lifting_reeve as RV
    rv, hb = E.reeving(c), E.hook_blocks(c)[0]
    falls = int(hb["falls"])
    ropes = int(rv["ropes"])
    heads, n, _dead = RV.sheaves_for(falls // ropes)
    # The rigging measures the hook mesh to seat the master link. Keep the
    # original forging and crosshead when fitting larger wheels (1023d).
    forging_r = 0.0
    if C.standard_hoist(c):
        nominal = (10.0 if c.kind == "KB" else 10.5) * rv["rope_d"]
        forging_r = round(C.rope_middle(nominal), 1)
    return Spec(kind_for(float(hb["wll"]), falls), float(hb["wll"]), ropes * int(n), float(rv["rope_d"]),
                float(rv["block_r"]), float(rv["block_pitch"]), float(rv["block_above_hook"]), float(c.block_h),
                float(rv["head_r"]), float(rv["head_pitch"]), ropes * int(heads), float(rv["dead_end"]), ropes, forging_r)


# ---------------------------------------------------------------------------------------------------------------------
# sizes

@dataclass(frozen=True)
class Sizes:
    a: float                      # the seat's diameter (each horn's, on a double hook)
    shank: float                  # the shank's radius
    flange: float                 # a sheave's outside radius
    cheek: float                  # the cheek plates' radius round the axle
    t: float                      # their thickness
    y0: float                     # their inner and outer face
    y1: float
    zc: float                     # the crosshead's middle
    foot: float                   # the cheeks' radius round the crosshead
    axle_r: float
    trunnion: float
    tie: float                    # the guard bars' radius


def sizes(s: Spec) -> Sizes:
    d, R = s.rope_d, s.rope_r
    flange = R + 1.25 * d
    tie = max(4.0, 0.4 * d)
    original_flange = (s.forging_r or R) + 1.25 * d
    room = s.axle - original_flange - 2 * tie - 0.01 * s.height
    k = 0.20 if s.kind == "single" else 0.18
    a = max(min(room / 2.72, k * s.height), 0.05 * s.height)
    shank = 0.25 * a if s.kind == "single" else 0.29 * a
    t = max(6.0, 0.012 * s.height)
    stack = (s.sheaves - 1) / 2 * s.pitch + 0.45 * s.pitch
    y0 = max(stack + max(3.0, 0.08 * s.pitch), 1.75 * shank)
    cheek = flange + 2 * tie + max(8.0, 0.05 * R)
    foot = min(0.52 * a, 0.95 * cheek)
    axle_r = min(max(0.16 * R, 1.1 * d), 0.6 * (R - 0.6 * d))
    return Sizes(a, shank, flange, cheek, t, y0, y0 + t, 2.02 * a, foot, axle_r, 0.20 * a, tie)


# ---------------------------------------------------------------------------------------------------------------------
# hooks

def _scaled(table, a: float) -> list:
    return [(x * a, z * a, h, dp * a, bi * a, bo * a) for x, z, h, dp, bi, bo in table]


def single_hook(a: float, top: float, light: bool = False):
    """The forged single hook (seat Ø ``a``, its bottom at the origin), its shank up to z = ``top``."""
    rows = _scaled(SINGLE, a)
    if light:
        rows = [rows[i] for i in (0, 1, 3, 4, 5, 6, 7, 8, 10, 11)]
    bowl = D.forge(rows, 8 if light else 10, light=light)
    shank = _shank(0.25 * a, 1.62 * a, top)
    return K.one(bowl, shank)


def _shank(r: float, z0: float, z1: float):
    c = min(0.2 * r, 0.3 * (z1 - z0))
    return g.revolve([(0, z0), (r * 0.995, z0), (r * 0.995, z1 - c), (r * 0.995 - c, z1), (0, z1)])


def double_hook(a: float, top: float, light: bool = False):
    """The forged double hook: two horns along y, a hole along x through its middle whose bottom is the origin."""
    # OpenCascade now and then cannot join the four pieces at one exact size and can a hair beside it (one made crane in
    # some hundred, found by the independent tester): the horns and the middle are then made that hair larger or smaller
    for hair in (1.0, 1.0007, 0.9993, 1.002, 0.998, 1.005, 0.995):
        s = _double_hook(a, a * hair, top, light)
        if g.solids(s) == 1 and g.volume(s) > 0:
            return s
    raise ValueError("The double hook cannot be made at this size: change the hook block height a little.")


def _double_hook(a: float, k: float, top: float, light: bool):
    rows = _scaled(DOUBLE, k)
    if light:
        rows = [rows[i] for i in (0, 2, 3, 4, 5, 6, 8, 9)]
    horn = D.forge(rows, 8 if light else 10, plane="yz", light=light)
    other = g.xform(horn, g.Rot((0, 0, 1), 180.0))
    # the middle: a rounded body round the hole, running up into the shank
    c = 0.26 * a
    body = D.forge(_scaled(MIDDLE, k), 8 if light else 10, plane="yz", light=light)
    s = g.fuse(horn, other, body, _shank(0.29 * a, 1.25 * a, top))
    return g.cut(s, g.cyl(c, 2 * a, (-a, 0, c), (1, 0, 0)))


def latch(a: float, light: bool = False):
    """The spring latch of a single hook: two ears on the shank and a tongue down to the tip."""
    p, q = np.array([0.32, 1.43]) * a, np.array([0.565, 0.985]) * a
    return _latch(p, q, (0.0, 1.47 * a), 0.262 * a, a, light)


def _latch(p, q, pivot, clear: float, a: float, light: bool):
    """A latch in the x-z plane from ``p`` (beside the shank) to ``q`` (at the tip), its ears at |y| > ``clear``."""
    u = (q - p) / np.linalg.norm(q - p)
    L, t = float(np.linalg.norm(q - p)), 0.035 * a
    w, e = clear + 0.04 * a, 0.035 * a
    M = g.Frame((p[0], 0, p[1]), (0, 1, 0), (-u[1], 0, u[0]))        # local x = y across, local y along the tongue
    if (M[:3, 1] @ [u[0], 0, u[1]]) < 0:
        M = g.Frame((p[0], 0, p[1]), (0, -1, 0), (-u[1], 0, u[0]))
    tongue = g.polygon_prism([(-w, -0.04 * a), (w, -0.04 * a), (w, 0.10 * a), (0.10 * a, 0.62 * L), (0.10 * a, L),
                              (-0.10 * a, L), (-0.10 * a, 0.62 * L), (-w, 0.10 * a)], t, M @ g.T(0, 0, -t / 2))
    shapes = [tongue]
    for sy in (-1, 1):
        y = sorted((sy * (w - e), sy * w))
        shapes.append(D.across(D.hull(pivot, 0.075 * a, tuple(p), 0.06 * a), y[0], y[1]))
        if not light:
            shapes.append(g.xform(D.bolt_head(0.055 * a), g.Frame((pivot[0], sy * w, pivot[1]), (1, 0, 0), (0, sy, 0))))
    return K.one(*shapes)


def nut(shank: float, z0: float, z1: float, light: bool = False):
    """The hook's round nut on its bearing: slots round its rim, a locking plate on top."""
    bore = shank * 1.004
    h = z1 - z0
    ring = [g.tube(1.62 * shank, bore, 0.24 * h, (0, 0, z0)), g.tube(1.50 * shank, bore, 0.72 * h, (0, 0, z0 + 0.22 * h))]
    s = g.fuse(*ring)
    if not light:
        w = 0.24 * shank
        s = g.cut(s, *[g.xform(g.box(1.32 * shank, -w / 2, z0 + 0.5 * h, shank, w, h), g.Rot((0, 0, 1), 45.0 * k))
                       for k in range(8)])
    return s


# ---------------------------------------------------------------------------------------------------------------------
# the block

def sheave_shape(rope_r: float, rope_d: float, width: float, bore: float, holes: int = 0, light: bool = False,
                 solid: bool = False, tip: float = 0.0):
    """A rope sheave about local z: a groove for the rope (its middle on ``rope_r``), rim, web and hub. ``solid``: a
    plain grooved disc, for sheaves that stand close together between cheek plates (only their rims are seen).
    ``tip``: its outside radius."""
    tip = tip or rope_r + 1.25 * rope_d
    w = width / 2
    if light:
        return g.tube(rope_r + 0.6 * rope_d, bore, width, (0, 0, -w))
    rr = 0.54 * rope_d
    b = math.radians(58.0)
    gx, gz = rope_r - rr * math.cos(b), rr * math.sin(b)
    top = min(gz + (tip - gx) * math.tan(math.radians(24.0)), 0.86 * w)
    lip = [(tip - 0.1 * rope_d, -w), (tip, -0.93 * w), (tip, -top)]
    floor = [(gx, -gz), ("arc", (rope_r - rr, 0.0), (gx, gz))]
    rim = rope_r - rr - max(0.35 * rope_d, 3.0)
    hub = min(max(1.75 * bore, bore + 6.0), 0.92 * rim)
    web = max(0.30 * w, 2.0)
    up = [(x, -z) for x, z in reversed(lip)]
    if solid or rim - hub < 2.0:
        f = 0.45 * rr
        floor = [(rope_r - 0.80 * rr, -f), (rope_r - 0.80 * rr, f)] if solid else floor
        return g.revolve([(bore, -w), *lip, *floor, *up, (bore, w)])
    s = g.revolve([(bore, -w), (hub, -w), (hub, -web), (rim, -web), (rim, -w), *lip, *floor, *up, (rim, w), (rim, web),
                   (hub, web), (hub, w), (bore, w)])
    if holes:
        rc = 0.5 * (rim + hub)
        rh = min(0.36 * (rim - hub), 0.36 * math.pi * rc / holes)
        s = g.cut(s, *[g.cyl(rh, 2 * width, (rc * math.cos(2 * math.pi * k / holes), rc * math.sin(2 * math.pi * k / holes),
                                             -width)) for k in range(holes)])
    return s


ABOUT_Y = g.Frame((0, 0, 0), (1, 0, 0), (0, 1, 0))                # local z -> y
TURN = g.Rot((0, 0, 1), 180.0)


def _pin(r: float, y0: float, tk: float, z: float):
    """A pin along y through both cheeks (outer faces at ±y0), a slot at each end for its keeper plate (tk thick)."""
    e = 1.8 * tk
    c = min(0.12 * r, 0.4 * tk)
    L = y0 + e
    s = g.xform(g.revolve([(0, -L), (r - c, -L), (r, -L + c), (r, L - c), (r - c, L), (0, L)]), g.T(0, 0, z) @ ABOUT_Y)
    slots = [g.box(-2 * r, y - 0.0, z + 0.60 * r, 4 * r, tk + 0.8, r) for y in (y0 - 0.4, -y0 - tk - 0.4)]
    return g.cut(s, *slots)


def _keeper(r: float, tk: float, light: bool):
    """The keeper plate of a pin of radius r with its two bolts: local x-y = the cheek's outer face, z outwards; the
    pin's middle at the origin."""
    w, h = 3.4 * r, 0.95 * r
    plate = g.prism(D.round_rect(w, h, 0.12 * r, (0, 0.62 * r + h / 2)), tk)
    if light:
        return plate
    b = 0.24 * r
    return K.one(plate, *[g.xform(D.bolt_head(b), g.T(sx * 1.28 * r, 0.62 * r + h / 2, tk)) for sx in (-1, 1)])


def _frame(z: float, y: float):
    """The outer face of the cheek at -y, read from outside: local x = x, local y = z, local z = -y."""
    return np.array([[1.0, 0, 0, 0], [0, 0, -1.0, -y], [0, 1.0, 0, z], [0, 0, 0, 1.0]])


def load_words(rated: float) -> str:
    """The crane's own load as its plate says it, to the kilogram: "40 t", "6.45 t" – never rounded up."""
    return f"{math.floor(rated * 1000.0 + 0.01) / 1000.0:.3f}".rstrip("0").rstrip(".") + " t"


def block(s: Spec, light: bool = False) -> list:
    """The hook block and its hook: (Part, 4 x 4) rows in the hook point's frame."""
    if s.kind == "ball":
        return ball(s, light)
    z = sizes(s)
    a, A = z.a, s.axle
    eye = np.eye(4)
    rows = []
    # crosshead, hook, nut
    hh = 0.30 * a if s.kind == "single" else 0.32 * a
    top = z.zc + hh + 0.36 * a
    beam = g.prism(D.round_rect(3.3 * z.shank, 2 * (z.y0 - 1.5), 0.5 * z.shank), 2 * hh, g.T(0, 0, z.zc - hh))
    tk = max(4.0, 0.55 * z.t)
    cross = g.cut(K.one(beam, _pin(z.trunnion, z.y1, tk, z.zc)), g.cyl(1.02 * z.shank + 0.5, 4 * hh, (0, 0, z.zc - 2 * hh)))
    rows.append((Part("HOOK BLOCK", cross, K.STEEL), eye))
    make = single_hook if s.kind == "single" else double_hook
    rows.append((Part("HOOK BLOCK HOOK", make(a, top, light), K.STEEL), eye))
    rows.append((Part("HOOK BLOCK NUT", nut(z.shank, z.zc + hh + 0.5, top - 0.06 * a, light), K.STEEL), eye))
    if s.kind == "single":
        rows.append((Part("HOOK LATCH", latch(a, light), K.STEEL), eye))
    else:
        # the horns lie along y: the latch is made in x-z and turned
        p, q = np.array([0.37, 1.50]) * a, np.array([1.375, 1.325]) * a
        la = Part("HOOK LATCH", _latch(p, q, (0.13 * a, 1.50 * a), 0.302 * a, a, light), K.STEEL)
        rows += [(la, g.Rot((0, 0, 1), 90.0)), (la, g.Rot((0, 0, 1), -90.0))]
    # cheeks and guard bars
    outline = D.hull((0, 0), z.cheek, (0, z.zc - A), z.foot)
    cheeks = [D.across(outline, y, y + z.t, (0, 0, A)) for y in (-z.y1, z.y0)]
    rg = z.flange + z.tie + 0.25 * z.tie + 1.0
    ties = [(0.0, A + rg)] + [(sx * rg * math.cos(math.radians(38)), A - rg * math.sin(math.radians(38))) for sx in (-1, 1)]
    bars = [g.cyl(z.tie, 2 * z.y0 + 2, (x, -z.y0 - 1, h), (0, 1, 0)) for x, h in ties]
    holes = [g.cyl(z.axle_r + 0.3, 2 * z.y1 + 4, (0, -z.y1 - 2, A), (0, 1, 0)),
             g.cyl(z.trunnion + 0.3, 2 * z.y1 + 4, (0, -z.y1 - 2, z.zc), (0, 1, 0))]
    rows.append((Part("BLOCK SHEAVE CHEEKS", g.cut(K.one(*cheeks, *bars), *holes), PAINT), eye))
    # sheaves on their pin
    sh = Part("BLOCK SHEAVE", sheave_shape(s.rope_r, s.rope_d, 0.90 * s.pitch, z.axle_r + 0.4, 0, light, True), SHEAVE)
    for k in range(s.sheaves):
        rows.append((sh, g.T(0, (k - (s.sheaves - 1) / 2) * s.pitch, A) @ ABOUT_Y))
    rows.append((Part("BLOCK SHEAVE PIN", _pin(z.axle_r, z.y1, tk, A), K.STEEL), eye))
    # on both cheeks: keeper plates, bolts, stripes and the load plate
    keep = [(z.axle_r, A), (z.trunnion, z.zc)]
    for r, zz in keep:
        kp = Part("BLOCK KEEPER PLATE", _keeper(r, tk, light), K.STEEL)
        rows += [(kp, _frame(zz, z.y1)), (kp, TURN @ _frame(zz, z.y1))]
    lo, hi = z.zc + 1.75 * z.trunnion, A - 1.15 * z.axle_r
    ph = min(0.62 * (hi - lo), 0.55 * z.cheek)
    zp = 0.5 * (lo + hi)
    wide = 2 * (z.foot + (z.cheek - z.foot) * (zp - ph / 2 - z.zc) / (A - z.zc))
    pw = min(0.80 * wide, 3.4 * ph)
    plate_t = max(1.2, 0.1 * z.t)
    if ph > 8.0:
        for p in D.load_plate(load_words(s.rated), pw, ph, plate_t, light, "BLOCK"):
            rows += [(p, _frame(zp, z.y1)), (p, TURN @ _frame(zp, z.y1))]
    if not light:
        db = 0.62 * z.tie
        bolt = Part("BLOCK BOLT", D.bolt_head(db), K.STEEL)
        for x, h in ties:
            rows += [(bolt, _frame(h, z.y1) @ g.T(x, 0, 0)), (bolt, TURN @ _frame(h, z.y1) @ g.T(x, 0, 0))]
        free = [D.circle(1.35 * z.axle_r), D.round_rect(3.7 * z.axle_r, 1.25 * z.axle_r, 1.0, (0, 1.1 * z.axle_r)),
                D.circle(1.30 * z.trunnion, (0, z.zc - A)),
                D.round_rect(3.7 * z.trunnion, 1.25 * z.trunnion, 1.0, (0, z.zc - A + 1.1 * z.trunnion))]
        if ph > 8.0:
            free.append(D.round_rect(1.10 * pw, 1.0 * ph + 0.10 * pw, 0.1 * ph, (0, zp - A)))
        free += [D.circle(1.5 * db, (x, h - A)) for x, h in ties]
        black = cheek_stripes(outline, z, z.zc - A, plate_t, free)
        lab = Part("BLOCK WARNING LABEL", black, D.BLACK)
        rows += [(lab, _frame(A, z.y1)), (lab, TURN @ _frame(A, z.y1))]
    return rows


def tip_sizes(c, s: Spec) -> tuple:
    """The loader crane's boom head (task 0833e): (half the room between its cheeks, their thickness, the sheaves' axle radius,
    the thickness of the straps of the hook without rope, which hangs on the axle's ends) (mm)."""
    from . import classes as C
    e = C.extension_sizes(c)
    t = max(12.0, 0.035 * c.boom_w)
    gi = max((s.heads - 1) / 2 * s.head_pitch + s.dead + 3.15 * s.rope_d + 4.0, c.boom_w / 2 - e["d"][-1] - 14.0)
    return gi, t, max(1.4 * s.rope_d, 0.16 * s.head_r), max(10.0, 0.025 * s.height)


def fixed_hook_size(s: Spec) -> float:
    """The seat of the hook without rope: its nut stays clear under the tip's sheaves."""
    return min(0.23 * s.height, (s.height - s.head_r - 2.5 * s.rope_d) / 2.8)


def fixed_hook(c, light: bool = False, word: str = "FIXED HOOK") -> list:
    """The loader crane's hook without rope (task 0833e): two straps on the ends of the boom tip's axle, a crosshead and the
    forged hook, whose seat is where the rope's hook stands when it is right up. (Part, 4 x 4) rows in the hook point's
    frame."""
    s = spec_of(c)
    gi, t, r_ax, ts = tip_sizes(c, s)
    top = s.height                                      # the axle over the hook point
    y0 = gi + t + 2.0
    a = fixed_hook_size(s)
    shank, hh, zc = 0.25 * a, 0.30 * a, 2.02 * a
    over = zc + hh + 0.36 * a
    eye = np.eye(4)
    tk = max(4.0, 0.5 * ts)
    tr = 0.24 * a
    beam = g.prism(D.round_rect(3.3 * shank, 2 * (y0 - 1.5), 0.5 * shank), 2 * hh, g.T(0, 0, zc - hh))
    cross = g.cut(K.one(beam, _pin(tr, y0 + ts, tk, zc)), g.cyl(1.02 * shank + 0.5, 4 * hh, (0, 0, zc - 2 * hh)))
    rows = [(Part(f"{word} CROSSHEAD", cross, K.STEEL), eye),
            (Part(word, single_hook(a, over, light), K.STEEL), eye),
            (Part(f"{word} NUT", nut(shank, zc + hh + 0.5, over - 0.06 * a, light), K.STEEL), eye),
            (Part(f"{word} LATCH", latch(a, light), K.STEEL), eye)]
    ro, rl = 2.1 * r_ax, 1.75 * tr
    outline = D.hull((0, 0), ro, (0, zc - top), rl)
    for y in (-y0 - ts, y0):
        strap = g.cut(D.across(outline, y, y + ts, (0, 0, top)), g.cyl(r_ax + 0.4, 4 * ts, (0, y - ts, top), (0, 1, 0)),
                      g.cyl(tr + 0.3, 4 * ts, (0, y - ts, zc), (0, 1, 0)))
        rows.append((Part(f"{word} STRAP", strap, PAINT), eye))
    kp = Part(f"{word} KEEPER PLATE", _keeper(tr, tk, light), K.STEEL)
    rows += [(kp, _frame(zc, y0 + ts)), (kp, TURN @ _frame(zc, y0 + ts))]
    zp = 0.5 * (zc + 2.2 * tr + top - ro)
    pw = 1.7 * min(ro, rl)
    for p in D.load_plate(load_words(float(c.max_cap)), pw, 0.5 * pw, max(1.2, 0.08 * ts), light, word):
        rows += [(p, _frame(zp, y0 + ts)), (p, TURN @ _frame(zp, y0 + ts))]
    return rows


def cheek_stripes(outline, z: Sizes, low: float, t: float, free):
    """The black stripes on a cheek plate (outline round the axle, the crosshead ``low`` under it): bands at 45 degrees
    held by a thin border, clear of the pins, bolts and the load plate."""
    e = 0.045 * z.cheek
    inner = D.hull((0, 0), z.cheek - e, (0, low), z.foot - e)
    ring = g.cut(g.prism(outline, t), g.prism(inner, t + 2, g.T(0, 0, -1)))
    x0, y0, x1, y1 = -z.cheek, low - z.foot, z.cheek, z.cheek
    h = y1 - y0
    pitch = 0.62 * z.cheek
    bands = []
    for k in range(-1, int((x1 - x0 + h) / pitch) + 1):
        q = x0 - h + k * pitch
        bands.append(g.polygon_prism([(q, y0), (q + pitch / 2, y0), (q + pitch / 2 + h, y1), (q + h, y1)], t))
    s = g.common(g.fuse(ring, *bands), g.prism(outline, t))
    return K.largest(g.cut(s, *[g.prism(p, t + 2, g.T(0, 0, -1)) for p in free]))


# ---------------------------------------------------------------------------------------------------------------------
# the rope's end

def socket(d: float, pin, light: bool = False, reach: float = 1.7) -> list:
    """A wedge socket on a rope of Ø d: the origin is where the drawn rope ends, coming from +z. Its pin lies along y
    at ``pin`` (x, z below 0). Rows: the socket, its wedge, the rope's dead end round the wedge, a clip, the pin
    (its head sticks out ``reach`` x d on the -y side)."""
    px, pz = float(pin[0]), float(pin[1])
    rl = 1.75 * d                                                  # the rope's middle round the wedge
    zl = max(-2.6 * d, pz + rl + 2.0 * d) if pz < -(rl + 2.2 * d) else -0.4 * d
    xm = -rl
    eye = np.eye(4)
    half = 1.45 * d
    mouth = zl + 4.4 * d
    ro = rl + 1.35 * d
    rp = 1.5 * d
    basket = D.across(D.hull((xm, mouth - ro), ro, (xm, zl), ro), -half, half)
    basket = g.common(basket, g.box(xm - 2 * ro, -half, zl - 3 * ro, 4 * ro, 2 * half, mouth - 0.45 * ro - zl + 3 * ro))
    arm = D.across(D.hull((xm, zl), 0.92 * ro, (px, pz), rp), -half, half)
    way = [g.box(xm - rl - 0.6 * d, -0.6 * d, zl, 2 * rl + 1.2 * d, 1.2 * d, 8 * d),
           g.cyl(rl + 0.6 * d, 1.2 * d, (xm, -0.6 * d, zl), (0, 1, 0))]
    body = g.cut(K.one(basket, arm), *way, g.cyl(0.72 * d + 0.3, 4 * half, (px, -2 * half, pz), (0, 1, 0)))
    rows = [(Part("ROPE WEDGE SOCKET", K.largest(body), K.STEEL), eye),
            (Part("ROPE SOCKET PIN", g.fuse(g.cyl(0.72 * d, 2 * half + (1.7 + reach) * d, (px, -half - reach * d, pz), (0, 1, 0)),
                                            g.cyl(1.1 * d, min(0.5, 0.9 * reach) * d, (px, -half - reach * d, pz), (0, 1, 0))), K.STEEL), eye)]
    out = mouth + 3.2 * d
    if light:
        return rows + [(Part("WIRE ROPE END", g.cyl(0.5 * d, out - mouth, (2 * xm, 0, mouth)), K.ROPE), eye)]
    wedge = D.across(D.hull((xm, zl), rl - 0.55 * d, (xm, mouth + 0.2 * d), 0.42 * d), -0.5 * d, 0.5 * d)
    rows.append((Part("ROPE SOCKET WEDGE", wedge, K.STEEL), eye))
    route = K._Route([K._Seg("line", (0, 0, 0.02 * d), (0, 0, zl)), K._Seg("arc", (0, 0, zl), (xm, 0, zl - rl), (xm, 0, zl)),
                      K._Seg("arc", (xm, 0, zl - rl), (2 * xm, 0, zl), (xm, 0, zl)),
                      K._Seg("line", (2 * xm, 0, zl), (2 * xm, 0, out))])
    rows.append((Part("WIRE ROPE END", g.route_solid(route, 0.5 * d), K.ROPE), eye))
    clip = g.cut(g.prism(D.round_rect(1.9 * d, 1.9 * d, 0.5 * d, (2 * xm, 0)), 0.9 * d, g.T(0, 0, mouth + 1.4 * d)),
                 g.cyl(0.51 * d, 3 * d, (2 * xm, 0, mouth)))
    rows.append((Part("WIRE ROPE CLIP", clip, K.STEEL), eye))
    return rows


def ball(s: Spec, light: bool = False) -> list:
    """One rope fall: hook on a swivel, a round weight, two lugs, the wedge socket the rope ends in."""
    u, d = s.height, s.rope_d
    eye = np.eye(4)
    a = 0.165 * u
    rb = 0.128 * u
    neck = 1.82 * a
    zb = neck + 0.045 * u + 0.96 * rb
    zp = zb + rb + 0.055 * u                                       # the socket's pin
    d_s = min(d, (s.axle - zp) / 6.0, 0.045 * u)                   # the socket's own size: it fits what there is
    rows = [(Part("HOOK BLOCK HOOK", single_hook(a, neck + 0.02 * u, light), K.STEEL), eye),
            (Part("HOOK LATCH", latch(a, light), K.STEEL), eye)]
    # the swivel: a collar round the shank under the weight
    collar = g.revolve([(0.26 * a, neck - 0.012 * u), (0.40 * a, neck - 0.012 * u), (0.46 * a, neck + 0.005 * u),
                        (0.46 * a, neck + 0.045 * u), (0, neck + 0.045 * u), (0, neck + 0.022 * u),
                        (0.26 * a, neck + 0.022 * u)])
    rows.append((Part("HOOK BLOCK", collar, K.STEEL), eye))
    # the weight: a ball flattened under and above, flats for the load plates, two lugs for the socket's pin
    half = 1.45 * d_s
    rp = 1.45 * d_s
    t = 0.9 * d_s
    weight = g.common(g.sphere(rb, (0, 0, zb)), g.box(-rb, -0.93 * rb, zb - 0.955 * rb, 2 * rb, 1.86 * rb, 1.91 * rb))
    lugs = []
    for sy in (-1, 1):
        y = sorted((sy * (half + 0.3 * d_s), sy * (half + 0.3 * d_s + t)))
        lugs.append(D.across(D.hull((0, zp), rp, (0, zb + 0.55 * rb), 1.25 * rp), y[0], y[1]))
    lugs = [g.common(q, g.box(-rb, -rb, zb, 2 * rb, 2 * rb, 3 * rb)) for q in lugs]
    pin_hole = g.cyl(0.72 * d_s + 0.3, 6 * half, (0, -3 * half, zp), (0, 1, 0))
    rows.append((Part("WINCH LINE WEIGHT", g.cut(K.one(weight, *lugs), pin_hole), PAINT), eye))
    rows += [(p, g.T(s.rope_r, 0, s.axle)) for p, _m in socket(d_s, (-s.rope_r, zp - s.axle), light)]
    pw = 0.62 * rb
    for p in D.load_plate(load_words(s.rated), pw, 0.55 * pw, max(1.0, 0.02 * rb), light, "BLOCK"):
        rows += [(p, _frame(zb, 0.93 * rb)), (p, TURN @ _frame(zb, 0.93 * rb))]
    if not light:
        # two black bands round the weight, lying on it
        th = 0.012 * rb
        for w0, w1 in ((26.0, 44.0), (-44.0, -26.0)):
            q = [math.radians(v) for v in (w0, w1)]
            P = lambda r, v: (r * math.cos(v), r * math.sin(v))                                    # noqa: E731
            m = 0.5 * (q[0] + q[1])
            band = g.revolve([P(rb, q[0]), P(rb + th, q[0]), ("arc", P(rb + th, m), P(rb + th, q[1])), P(rb, q[1]),
                              ("arc", P(rb, m), P(rb, q[0]))], (0, 0, zb))
            rows.append((Part("BLOCK WARNING LABEL", band, D.BLACK), eye))
    return rows


def fixed_point(s: Spec, light: bool = False) -> list:
    """The rope's fixed end at the head (an even number of falls): the wedge socket upside down where the drawn rope
    ends, and the link that carries it on the head's axle. Rows in the frame of the head axle's middle (plumb: it
    belongs in the hook's swing, not on the boom); empty when the rope ends on the block."""
    if s.kind == "ball" or not s.heads:
        return []
    d = s.rope_d
    away = (s.heads - 1) / 2 * s.head_pitch + (s.dead or s.head_pitch)
    up = 8.2 * d
    r_ax = max(1.4 * d, 0.16 * s.head_r)
    rows = []
    for side in (1, -1)[:s.ropes]:                                 # (two ropes: one end on each side)
        y = side * away
        if 0.86 * s.head_r < 4.9 * d + 3.0:                        # a thick rope on small sheaves: no room for a socket
            plate = D.across(D.hull((0, 0), 1.9 * r_ax, (-s.head_r, 0), 1.1 * d), y - 0.6 * d, y + 0.6 * d)      # beside the
            plate = g.cut(plate, g.cyl(r_ax + 0.5, 8 * d, (0, y - 4 * d, 0), (0, 1, 0)))           # axle – a plate the rope ends on
            rows.append((Part("ROPE ANCHOR PLATE", plate, K.BOOM_YELLOW), np.eye(4)))
            continue
        M = g.T(-s.head_r, y, 0) @ g.Rot((0, 1, 0), 180.0)         # the rope comes from below
        rows += [(p, M) for p, _m in socket(d, (0.0, -up), light, reach=0.1)]      # (a flat head: the last sheave runs beside it)
        t = 0.7 * d
        y0 = y + side * 1.65 * d - (t if side < 0 else 0.0)
        link = D.across(D.hull((0, 0), 1.9 * r_ax, (-s.head_r, up), 1.6 * d), y0, y0 + t)
        link = g.cut(link, g.cyl(r_ax + 0.5, 8 * d, (0, y - 4 * d, 0), (0, 1, 0)),
                     g.cyl(0.72 * d + 0.3, 8 * d, (-s.head_r, y - 4 * d, up), (0, 1, 0)))
        rows.append((Part("ROPE ANCHOR PLATE", link, K.BOOM_YELLOW), np.eye(4)))
    return rows
