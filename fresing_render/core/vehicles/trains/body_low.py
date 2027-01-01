"""The machine room of a six-axle diesel under a low round roof (task 0905c1): ribbed sheets and one smooth one on a black sill, the radiator's black grille beside the rear cab, a barrel roof
of grey sections with the fans under a mesh, hatches, and two dark humps where the engine breathes in and out. x = 0 its middle, z from the rail. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Body
from ..trains_plain.locos import ASKS
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .cab_low import SILL, Size, outline

HALF = 6.70                                      # half its length as drawn
JOINTS = (-4.32, -3.36, 1.33)                    # radiator | smooth sheet | ribs | ribs
GRILLE = (-6.56, -4.40, 1.880, 3.060)
RIBS = (1.920, 3.130)
EAVE = 3.470                                     # painted up to here, grey above
FANS = (-6.05, -3.70)                            # the mesh in the roof
HUMPS = ((.25, 1.75, .70, .045), (2.05, 4.10, .82, .060))        # what stands out of the roof: from, to, half its width, how high
HATCHES = ((-3.20, -1.72), (-1.60, -.12), (4.55, 5.90))


@drawn
def body(v):
    return _body(v)


def _body(v):
    s, c = Look(v, LIMITS["body"], 0), Size(v.wide, v.floor, v.high)
    L, w, z, k = v.length / 2, c.w, c.z, v.length / 2 / HALF
    out = outline(c)
    top, eave = z(3.150), z(EAVE)
    up = _thin(out[out[:, 1] > top], v.pick(22, 11, 5), w, top)
    cut = int(np.argmin(abs(up[:, 1] - eave)))
    side, roof = up[:cut + 1], up[cut:]
    inner = lambda q, d=.020: [(y - d, h - d * .7) for y, h in q[::-1]]                                                     # noqa: E731
    cuts = [-L, *[j * k for j in JOINTS], L] if v.near else [-L, L]
    if not v.near:
        s.both(M.slab("BODY SIDE", "body", [(w - .03, z(SILL)), (w, z(SILL)), (w, top), (w - .03, top)], FRONT, -L, L, 0))
        s.both(M.slab("RADIATOR BLADE", "dark", rect(GRILLE[0] * k, z(GRILLE[2]), GRILLE[1] * k, z(GRILLE[3]), 0), SIDE, w, w + .004, 0))
        s.box("ROOF MESH", "dark", (FANS[0] * k, FANS[1] * k), (-.80 * c.k, .80 * c.k), (z(3.80), v.high + .003), 0, 0)
    else:
        wall(s, v, c, k, L, cuts, top)
    s.both(M.slab("BODY SILL", "chassis", [(w - .055, 1.545 + c.a), (w - .012, 1.545 + c.a), (w - .012, z(SILL)), (w - .055, z(SILL))], FRONT, -L, L, 0))
    s.box("BODY FLOOR", "chassis", (-L, L), (-w + .05, w - .05), (1.540 + c.a, 1.600 + c.a), 0, 0)
    s.box("FRAME DECK", "dark", (-L, L), (-w + .34, w - .34), (1.152 + c.a, 1.545 + c.a), 0, 0)
    # ---- the round roof in sections, a dark line between two of them; the fans' mouth cut out of the last
    bend = [-L, *[q * k for q in (FANS[0], FANS[1], -1.66, HUMPS[0][0] - .10, HUMPS[1][1] + .12)], L] if v.near else [-L, L]
    full = np.concatenate([roof, (roof[::-1] * [-1, 1])[1:]])
    for i, (a, b) in enumerate(zip(bend[:-1], bend[1:])):
        e0, e1 = .005 * (a > -L), .005 * (b < L)
        mouth = v.near and i == 1
        if mouth:                                                 # left and right of the mesh
            low = roof[roof[:, 0] > .80 * c.k]
            s.both(M.slab("ROOF SHEET", "roofgrey", [*low, *inner(low)], FRONT, a + e0, b - e1, 0, angle=30))
        else:
            s.put(M.slab("ROOF SHEET", "roofgrey", [*full, *[(y * .985, h - .022) for y, h in full[::-1]]], FRONT, a + e0, b - e1, 0, angle=30))
    for a, b in zip(cuts[:-1], cuts[1:]):
        s.both(M.slab("BODY SHOULDER", "body", [*side, *inner(side)], FRONT, a + .004 * (a > -L), b - .004 * (b < L), 0, angle=30))
    s.box("BODY CORE", "dark", (-L + .02, L - .02), (-w + .24, w - .24), (z(1.60), z(3.12)), 0, 0)
    s.box("BODY CORE TOP", "dark", (-L + .02, L - .02), (-.80 * c.k, .80 * c.k), (z(3.10), z(3.46)), 0, 0)
    s.boxes += [((2 * L, v.wide, top - z(1.55)), (0, 0, (top + z(1.55)) / 2)), ((2 * L, v.wide * .74, v.high - .04 - top), (0, 0, (v.high - .04 + top) / 2))]
    humps(s, v, c, k, out)
    if v.near:
        tops(s, v, c, k, out)
        below(s, v, c, k)
    s.logo += [(q, (1.33 + 6.7) / 2 * k, z(2.52), min(2.6 * k, L), .74, w + .013) for q in (1, -1)]
    return s.ready()


def _thin(line, n, w, top):
    """The section from the top of the upright side to the middle, ``n`` points, closer together where it bends."""
    P = np.concatenate([[[w, top]], line[line[:, 1] > top + .01]])
    d = np.diff(P, axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    along = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
    turn = np.r_[0, 0, np.cumsum(abs(np.diff(a)))]
    m = along / along[-1] + 1.3 * turn / max(turn[-1], 1e-6)
    return P[np.unique(np.round(np.interp(np.linspace(0, m[-1], n), m, np.arange(len(P)))).astype(int))]


def _at(out, y):
    """How high the roof is ``y`` from the middle."""
    q = out[np.argsort(out[:, 0])]
    q = q[q[:, 1] > q[:, 1].max() - .75]
    return float(np.interp(abs(y), q[:, 0], q[:, 1]))


def wall(s, v, c, k, L, cuts, top):
    z, w = c.z, c.w
    lo = z(SILL)
    ribs(s, v, w, cuts[3], cuts[4], z, top, lo)
    ribs(s, v, w, cuts[2], cuts[3], z, top, lo)
    # the smooth sheet with three upright seams
    a, b = cuts[1] + .004, cuts[2] - .004
    s.both(M.slab("BODY SIDE", "body", [(a, lo), (b, lo), (b, top), (a, top)], SIDE, w - .012, w, 0))
    for q in (.28, .52, .76):
        x = a + (b - a) * q
        s.both(M.slab("SIDE SEAM", "body", [(x - .012, w - .002), (x + .012, w - .002), (x + .005, w + .008), (x - .005, w + .008)], TOP, z(1.90), top - .03, 0))
    # the radiator: a frame, two fields of fine blades with a post between them, darkness behind
    x0, x1, z0, z1 = GRILLE[0] * k, GRILLE[1] * k, z(GRILLE[2]), z(GRILLE[3])
    s.both(M.slab("BODY SIDE", "body", [(cuts[0], lo), (cuts[1] - .004, lo), (cuts[1] - .004, top), (cuts[0], top)], SIDE, w - .012, w, 0, holes=[rounded(rect(x0, z0, x1, z1, 0), .02, v.pick(3, 1, 0))]))
    s.both(M.slab("RADIATOR BACK", "black", rect(x0 - .02, z0 - .02, x1 + .02, z1 + .02, 0), SIDE, w - .075, w - .070, 0))
    m = (x0 + x1) / 2
    for a, b in ((x0, m), (m, x1)):
        s.both(M.slab("RADIATOR FRAME", "blackpaint", rect(a + .003, z0 + .003, b - .003, z1 - .003, .012, v.pick(3, 1, 0)), SIDE, w - .050, w - .006, v.pick(.004, 0, 0), seg=1, holes=[rect(a + .045, z0 + .045, b - .045, z1 - .045, 0)]))
        for h in np.arange(z0 + .060, z1 - .050, v.pick(.036, .072, .3)):
            s.both(M.slab("RADIATOR BLADE", "blackpaint", [(w - .050, h + .020), (w - .018, h - .006), (w - .018, h - .001), (w - .050, h + .025)], FRONT, a + .044, b - .044, 0))
        for x in np.linspace(a + .045, b - .045, v.pick(7, 4, 2))[1:-1]:
            s.both(M.slab("RADIATOR POST", "blackpaint", rect(x - .005, z0 + .04, x + .005, z1 - .04, 0), SIDE, w - .022, w - .014, 0))
    for x in cuts[1:-1]:                                          # a dark joint between two sheets
        s.both(M.slab("BODY JOINT", "rubber", rect(x - .006, lo, x + .006, top, 0), SIDE, w - .02, w - .004, 0))


def ribs(s, v, w, a, b, z, top, lo):
    """A sheet pressed into level ribs, smooth along its edges: one bent profile between two flat posts."""
    a, b = a + .004, b - .004
    r0, r1 = z(RIBS[0]), z(RIBS[1])
    n = 19
    p = (r1 - r0) / n
    prof = [(w, lo)]
    if v.pick(True, False, False):
        for i in range(n):
            h = r0 + p * i
            prof += [(w, h + p * .18), (w + .009, h + p * .32), (w + .013, h + p * .50), (w + .009, h + p * .68), (w, h + p * .82)]
    else:
        for i in range(n):
            h = r0 + p * i
            prof += [(w, h + p * .16), (w + .012, h + p * .40), (w + .012, h + p * .60), (w, h + p * .84)]
    prof += [(w, top), (w - .012, top), (w - .012, lo)]
    e = .075
    q = M.slab("BODY SIDE", "body", prof, FRONT, a + e, b - e, 0, angle=v.pick(50, 24, 24))
    q.even = True                                                 # thinned, its ribs would be the first to go
    s.both(q)
    for x0, x1 in ((a, a + e), (b - e, b)):
        s.both(M.slab("BODY SIDE", "body", [(x0, lo), (x1, lo), (x1, top), (x0, top)], SIDE, w - .012, w, 0))


def humps(s, v, c, k, out):
    """The silencer and the air's way in: two curved covers, wider than high, dark from smoke, on rims in the roof."""
    n = v.pick(18, 9, 4)
    for i, (x0, x1, half, up) in enumerate(HUMPS):
        # Keep the two raised covers on the distant shell as well.
        bottom, high = v.high - .04, v.high + up
        s.boxes.append((((x1 - x0) * k, 2 * half * c.k, high - bottom), ((x0 + x1) * k / 2, 0, (bottom + high) / 2)))
        y = np.linspace(-half * c.k, half * c.k, n)
        q = [(a, _at(out, a) + up * min(1, (1 - abs(a) / (half * c.k)) * 5 + .15)) for a in y]
        base = [(a, _at(out, a) - .05) for a in y[::-1]]
        s.put(M.slab("ENGINE HOOD", "castiron" if i == 0 else "chassis", [*q, *base], FRONT, x0 * k, x1 * k, v.pick(.014, .008, 0), seg=v.pick(3, 1, 1), angle=30))
        if not v.near:
            continue
        rim = [(a, _at(out, a) + .012) for a in np.linspace(-(half + .06) * c.k, (half + .06) * c.k, n)]
        s.put(M.slab("ENGINE HOOD RIM", "chassis", [*rim, *[(a, h - .03) for a, h in rim[::-1]]], FRONT, x0 * k - .06, x1 * k + .06, 0, angle=30))
        if i == 0:                                                # the slot the smoke leaves by
            h = v.high + up
            s.put(M.slab("EXHAUST RIM", "castiron", rect((x0 + .35) * k, -.17, (x1 - .35) * k, .17, .05, 4), TOP, h - .02, h + .022, .004, holes=[rect((x0 + .35) * k + .02, -.15, (x1 - .35) * k - .02, .15, .035, 4)]),
                  M.slab("EXHAUST MOUTH", "black", rect((x0 + .35) * k + .01, -.16, (x1 - .35) * k - .01, .16, 0), TOP, h - .012, h + .004, 0))
        else:                                                     # seams across, clamps along its edge
            for x in np.linspace(x0, x1, 4)[1:-1] * k:
                s.put(M.slab("ENGINE HOOD SEAM", "chassis", [*[(a, h + .006) for a, h in q], *[(a, h - .01) for a, h in q[::-1]]], FRONT, x - .014, x + .014, 0, angle=30))
            for x in np.linspace(x0 + .2, x1 - .2, 5) * k if v.close else ():
                y = (half + .02) * c.k
                s.box("HOOD CLAMP", "steel", (x - .03, x + .03), (y - .02, y + .02), (_at(out, y), _at(out, y) + .04), .004, 1, both=True)


def tops(s, v, c, k, out):
    """The fans under their mesh, hatches with hinges, eyes to lift by, lines of rivets."""
    x0, x1, y = FANS[0] * k, FANS[1] * k, .80 * c.k
    lie = lambda q, d=0.0: [(a, _at(out, a) + d) for a in q]                                                              # noqa: E731
    line = np.linspace(-y, y, v.pick(17, 9, 5))
    s.box("FAN WELL", "black", (x0 + .01, x1 - .01), (-y, y), (c.z(3.44), c.z(3.46)), 0, 0)
    for i in range(3):
        m = x0 + (x1 - x0) * (i + .5) / 3
        r = min((x1 - x0) / 6 - .03, .37)
        s.put(revolve("FAN RING", "galv", [(r, 0), (r + .02, 0), (r + .02, .14), (r, .14)], v.pick(40, 20, 8), "z").moved(t=(m, 0, c.z(3.54))),
              revolve("FAN HUB", "blackpaint", [(0, 0), (.09, 0), (.09, .10), (.05, .13), (0, .13)], v.pick(24, 12, 6), "z").moved(t=(m, 0, c.z(3.54))))
        for q in range(v.pick(8, 6, 0)):
            t = np.radians(q * 360 / v.pick(8, 6, 1))
            R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1.0]])
            s.put(M.slab("FAN BLADE", "greypaint", [(.045, .02), (.060, .02), (-.045, .085), (-.060, .085)], SIDE, .08, r - .008, 0).moved(R, (m, 0, c.z(3.54))))
    p = v.pick(.052, .11, .5)
    for x in np.linspace(x0 + .01, x1 - .01, max(2, int((x1 - x0) / p))):                                                  # bars across that follow the roof, bars along
        s.put(M.slab("ROOF MESH", "blackpaint", [*lie(line, .001), *lie(line[::-1], -.022)], FRONT, x - .003, x + .003, 0))
    for a in np.arange(-y + .02, y, p * 1.5):
        s.box("ROOF MESH", "blackpaint", (x0, x1), (a - .003, a + .003), (_at(out, a) - .016, _at(out, a) - .008), 0, 0)
    for a in (-y, y):
        s.box("FAN RIM", "roofgrey", (x0, x1), (a - .02, a + .02), (_at(out, a) - .03, _at(out, a) + .012), 0, 0)
    for a, b in HATCHES:
        a, b, h = a * k, b * k, .66 * c.k
        q = np.linspace(-h, h, v.pick(13, 7, 3))
        for e0, e1 in ((a, (a + b) / 2 - .006), ((a + b) / 2 + .006, b)):
            s.put(M.slab("ROOF HATCH", "roofgrey", [*lie(q, .016), *lie(q[::-1], -.01)], FRONT, e0, e1, v.pick(.005, 0, 0), seg=1, angle=30))
            for x in np.linspace(e0 + .12, e1 - .12, 3) if v.close else ():
                for g in (h, -h):
                    s.box("HATCH HINGE", "steel", (x - .035, x + .035), (g - .02, g + .02), (_at(out, g) + .002, _at(out, g) + .026), .003, 1)
    for x in (-6.45, -3.45, 1.90, 6.35):
        for g in (.92, -.92):
            h = _at(out, g * c.k)
            s.put(tube("LIFTING EYE", "roofgrey", [(x * k - .04, g * c.k, h - .01), (x * k - .04, g * c.k, h + .05), (x * k, g * c.k, h + .078), (x * k + .04, g * c.k, h + .05), (x * k + .04, g * c.k, h - .01)], .010, v.pick(10, 6, 4), spline=v.pick(4, 2, 0)))


def below(s, v, c, k):
    """Along the sill: lifting points, a cable trunk, hoses that hang in loops; two air tanks before the front bogie."""
    a, w = c.a, c.w
    m, h = (v.front_x + v.rear_x) / 2, v.low / 2 - .10
    if h < .8:
        return
    for y, zz, r, mat in ((w - .10, 1.500, .014, "galv"), (w - .14, 1.500, .010, "copper"), (w - .18, 1.495, .016, "galv")):
        s.both(tube("PIPE", mat, [(m - h, y, zz + a), (m + h, y, zz + a)], r, v.pick(10, 6, 4)))
    for x in np.arange(m - h + .2, m + h, 1.05):
        s.both(M.slab("PIPE CLIP", "zinc", [(w - .21, 1.472 + a), (w - .07, 1.472 + a), (w - .07, 1.486 + a), (w - .21, 1.486 + a)], FRONT, x - .015, x + .015, .001, seg=1))
        s.both(M.slab("SILL RIB", "chassis", [(x + .45, 1.545 + a), (x + .53, 1.545 + a), (x + .53, 1.42 + a), (x + .47, 1.42 + a)], SIDE, w - .24, w - .06, .002, seg=1))
    s.box("FRAME", "chassis", (m - h - .3, m + h + .3), (.42, .60), (1.20 + a, 1.56 + a), .01, 1, both=True)
    if v.close:
        for x, d in ((m - h + .15, .24), (m - h + .55, .16), (m + h - .62, .20), (m + h - .30, .28)):
            s.both(*M.hose([(x - .16, w - .12, 1.50 + a), (x - .10, w - .06, 1.38 + a), (x, w - .05, 1.42 + a - d), (x + .10, w - .06, 1.36 + a), (x + .15, w - .13, 1.50 + a)], .013, ends=False))
    for x0, x1 in ((-6.5 * k, m - h - .1), (m + h + .1, 6.5 * k)):          # over each bogie: the blowers' ducts, boxes, a pipe with its taps
        n = x1 - x0
        for q, d, hi in ((.10, .60, .22), (.34, .34, .16), (.55, .80, .24), (.86, .30, .18)):
            s.both(M.slab("DUCT", "chassis", rounded(rect(x0 + n * q, 1.545 + a - hi, x0 + n * q + d, 1.545 + a, 0), .03, 2), SIDE, w - .42, w - .14 - .04 * (d > .5), .010, seg=1))
        s.both(tube("PIPE", "galv", [(x0, w - .10, 1.500 + a), (x1, w - .10, 1.500 + a)], .013, v.pick(8, 5, 4)))
    for sgn in (1, -1):
        s.put(words.strip("number", .070, .95, (6.0, sgn * w, c.z(1.785)), (0, sgn, 0), name="BODY NUMBER", lift=.0025))


MODULES = (
    Body("loco_low", "One long box under a low round roof", body, version=1, says=("number", "mark"), weight=2, kinds=("rail_loco",), length=(14.0, 25.0, .01, 21.35), over=7.1, clear=lambda v: v.bed - .1, belly=lambda v: v.bed + .10, waist=lambda v: v.bed + .5, gives=("box",),
         roof=lambda v: ((-.05, -v.length / 2 + 3.4),), stand=lambda v: v.top + .02, mass=lambda v: 3.2 * v.length,
         usual={"body_across": 2.64, "body_bed": 1.3, "body_top": 3.905, "gear": "six", "head": "loco_low", "tail": "loco_low"}, **{**sized(ASKS), "close": True}),
)
