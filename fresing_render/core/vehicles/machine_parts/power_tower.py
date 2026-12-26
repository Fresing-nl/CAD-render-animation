"""A light tower on one axle (task 0891g): a cabinet with a small generating set, a mast of five square tubes one in the other, four lamps on a frame that turns and
tips, four stabilisers that slide out and are wound down.

x = 0 is the axle; the mast stands at the front, ``nose`` - .15.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from .. import earth_kit as X
from .. import machines as V
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, solid
from . import power_kit as P
from ._kit import Arm, Bench, Body, Drive, Extra, Legs, Move, Node, Put, Rig, Shape
from .power_sets import diesel, genset
from .site_shell import letters

ASKS = ("rear", "nose", "under", "floor", "deck", "width", "top", "tyre_r", "tyre_w", "n")
TUBES = (.150, .130, .110, .090, .070)                                # the mast's tubes, outside
WALL, STEP = .0048, .042
LAMPS, AHEAD, UNDER, TOP_ = .60, .225, .33, .075                      # the lamps' frame: its height; its axle this far before the mast, under its top; what lies over it
MOVES = (Move("mast", "Mast up", 0.0, 5.7, "m", .05), Move("turn", "Lamps turned", -180.0, 180.0, "°", 5.0), Move("tip", "Lamps tipped down", 0.0, 80.0, "°", 5.0, 15.0))
FOOT, OUT = .30, .50                                                  # how high the feet are carried; how far they slide out
FEET = (Move("feet_out", "Stabilisers out", 0.0, OUT, "m", .01), Move("feet_down", "Feet wound down", 0.0, FOOT, "m", .01))


def cabin(v) -> tuple:
    """The cabinet: x from, x to, its top."""
    return v.rear + .02, v.nose - .34, v.deck


def mast(v) -> tuple:
    """(x, foot z, length of a tube, how far each slides out of the one before)."""
    z0 = v.floor
    return v.nose - .16, z0, v.top - TOP_ - 4 * STEP - z0 - .024, dict(v.n)["way"]


# --------------------------------------------------------------------------------------------- the cabinet
@drawn
def cabinet(v):
    b, (x0, x1, z1), w, zu, zf = Bench(v), cabin(v), v.width / 2, v.under, v.floor
    b.add(X.slab("TRAY", "blackpaint", rounded([(v.rear, zu), (v.nose, zu), (v.nose, zf), (v.rear, zf)], .004, 1), SIDE, -w - .010, w + .010, pick(.003, 0, 0), seg=1))
    if not X.near():
        b.add(P.box("CABINET", "body", x0, x1, -w, w, zf, z1, 0), P.box("LOUVRE", "dark", x0 + .3, x1 - .3, -w - .002, w + .002, zf + .1, zf + .35, 0))
        b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2))]
        return b.done()
    t, h = .030, z1 - zf
    # ---- its roof falls to both sides with a fold in the middle's third
    pts, rr = [(-w, zf), (w, zf), (w, z1 - .075), (w * .62, z1), (-w * .62, z1), (-w, z1 - .075)], [.004, .004, .035, .06, .06, .035]
    M = X.cushion(pts, rr, FRONT, x0, x1, .010, pick(6, 3, 1), pick(4, 2, 1))
    c = X.Curve(pts, rr, FRONT, x0, x1, .010)
    M = M - prism(cross(K.grown(K._ccw(rounded(pts, rr, pick(5, 2, 1))), -t)), FRONT, x0 + t, x1 - t)
    a, d, z, H = opening(v)
    for s in BOTH:
        M = M - prism(cross(P.rect(a, d, z, z + H, .012, pick(5, 2, 1))), SIDE, *sorted((s * (w - .2), s * (w + .1))))
    # ---- behind: the flap's niche, sockets under it; in front the air's way out
    e = flap_at(v)
    M = M - prism(cross(P.rect(e[0], e[1], e[2], e[3], .010, pick(4, 2, 1))), FRONT, x0 - .1, x0 + .1)
    q = .095
    b.add(P.box("PANEL NICHE", "blackpaint", x0 + q, x0 + q + .005, e[0] - .01, e[1] + .01, e[2] - .01, e[3] + .01, 0))
    for i in range(2):
        b.add(P.box("PANEL NICHE", "blackpaint", x0 + t - .002, x0 + q, e[i] - (.004 if not i else 0), e[i] + (.004 if i else 0), e[2] - .004, e[3] + .004, 0), P.box("PANEL NICHE", "blackpaint", x0 + t - .002, x0 + q, e[0], e[1], e[2 + i] - (.004 if not i else 0), e[2 + i] + (.004 if i else 0), 0))
    zm = e[2] + .42 * (e[3] - e[2])
    b.add(*P.panel((x0 + q, 0, (zm + e[3]) / 2), (-1, 0, 0), e[1] - e[0] - .02, e[3] - zm - .02, 2))
    for i, y in enumerate(np.linspace(e[0] + .06, e[1] - .06, 4)):
        b.add(*P.socket((x0 + q, y, e[2] + .085), (-1, 0, 0), .020, "container" if i % 3 else "gasred"))
    gw, g0, g1 = w - .14, zf + .10, z1 - .16
    xg = x1 - .02
    b.add(*[X.slab("GRILLE", "blackpaint", [(x1 - .002, zz), (x1 + .014, zz - .022), (x1 + .017, zz - .019), (x1 - .002, zz + .006)], SIDE, *sorted((s * .115, s * gw)), 0) for s in BOTH for zz in np.linspace(g0, g1, pick(12, 6, 1))])
    del xg
    b.add(X.true(solid("CABINET", "body", M, 32), c))
    # ---- a rain strip over the doors, stickers, the fuel's filler, the exhaust, an eye to lift it by on two posts
    for s in BOTH:
        b.add(X.slab("RAIN STRIP", "blackpaint", [(s * (w - .001), z + H + .030), (s * (w + .016), z + H + .022), (s * (w + .016), z + H + .018), (s * (w - .001), z + H + .024)], FRONT, a - .02, d + .02, 0))
        b.add(*P.sign("warn", .062, ((d + x1) / 2 + .005, s * (w + .0005), z + H - .06), (0, s, 0)))
    xf = (d + x1) / 2
    b.add(P.drum("FUEL CAP", "zinc", .046, 0, .004, (xf, w, zf + .20), (0, 1, 0), 0, pick(28, 10, 6)), P.drum("FUEL CAP", "blackpaint", .038, .003, .024, (xf, w, zf + .20), (0, 1, 0), .004, pick(26, 10, 6)), P.box("FUEL CAP", "blackpaint", xf - .030, xf + .030, w + .022, w + .034, zf + .194, zf + .206, .003))
    b.add(*P.knob((x0 - .0005, w - .070, e[3] - .05), (-1, 0, 0), .7))
    b.add(P.spun("EXHAUST", "steel", [(.019, 0), (.022, 0), (.022, .10), (.019, .10)], (x1 - .16, -w * .40, z1 - .004), (0, 0, 1), pick(20, 8, 5)), P.drum("EXHAUST FOOT", "blackpaint", .040, 0, .010, (x1 - .16, -w * .40, z1 - .002), (0, 0, 1), .003, pick(22, 8, 5)))
    b.add(X.slab("RAIN FLAP", "steel", K.circle(0, 0, .025, pick(18, 8, 5)), K.FLAT, 0, .003, 0).moved(np.array([[.82, 0, .57], [0, 1.0, 0], [-.57, 0, .82]]), (x1 - .165, -w * .40, z1 + .113)))
    # ---- what holds the mast: a foot, two struts to the tray, a clamp to the cabinet's front wall
    xm, z0, L, _way = mast(v)
    r = TUBES[0] / 2
    b.add(P.box("MAST FOOT", "blackpaint", xm - .13, xm + .13, -.17, .17, z0 - .001, z0 + .012, .002), *few(*[X.screw((xm + i * .10, j * .14, z0 + .012), (0, 0, 1), .018) for i in BOTH for j in BOTH]))
    zc = min(z0 + .62 * L, z1 - .14)
    for zz in (zc,):
        b.add(solid("MAST CLAMP POST", "blackpaint", prism(cross(P.rect(xm - r - .012, xm + r + .012, -r - .012, r + .012, .004, 1)) - cross(P.rect(xm - r - .001, xm + r + .001, -r - .001, r + .001, .002, 1)), TOP, zz - .04, zz + .04), 32))
        b.add(P.box("MAST CLAMP POST", "blackpaint", x1 - .002, xm - r - .010, -.05, .05, zz - .04, zz + .04, 0), P.box("MAST CLAMP POST", "blackpaint", x1 - .003, x1 + .005, -.10, .10, zz - .07, zz + .07, 0))
        b.add(*few(*[X.screw((x1 + .005, i * .08, zz + j * .05), (1, 0, 0), .012) for i in BOTH for j in BOTH]))
    for s in BOTH:
        b.add(tube("MAST STRUT POST", "blackpaint", [(xm + .02, s * (w - .06), z0 + .02), (xm, s * (r + .02), zc - .01)], .019, pick(14, 7, 4)), P.box("STRUT FOOT", "blackpaint", xm - .03, xm + .07, s * (w - .06) - .04, s * (w - .06) + .04, z0 - .001, z0 + .010, 0), P.box("MAST CLAMP POST", "blackpaint", xm - .03, xm + .03, *sorted((s * (r + .010), s * (r + .032))), zc - .04, zc + .03, 0))
    # ---- the winch on the mast's front, its rope up over the first tube's wheel
    zw = z0 + .42
    b.add(P.box("WINCH POST", "blackpaint", xm + r + .001, xm + r + .007, -.09, .09, zw - .10, zw + .10, .001), P.spun("WINCH", "zinc", [(0, -.050), (.062, -.050), (.062, -.044), (.036, -.044), (.036, .044), (.062, .044), (.062, .050), (0, .050)], (xm + r + .072, 0, zw), (0, 1, 0), pick(30, 10, 6)), P.drum("WINCH", "blackpaint", .050, .052, .150, (xm + r + .072, 0, zw), (0, 1, 0), .006, pick(26, 10, 6)))
    b.add(*[P.box("WINCH", "blackpaint", xm + r + .005, xm + r + .095, s * .054 - .0025, s * .054 + .0025, zw - .05, zw + .05, .001) for s in BOTH])
    # ---- an eye each side for ropes to lift all of it
    b.add(P.box("LIFTING POST", "blackpaint", -.03, .03, -w * .4, w * .4, z1 - .005, z1 + .010, 0), *P.eye(0, 0, z1 + .075, .070, .016, .024, mat="signal"))
    b.boxes = [((x1 - x0, 2 * w, z1 - zu), ((x0 + x1) / 2, 0, (z1 + zu) / 2))]
    return b.done()


def opening(v) -> tuple:
    """The door's opening: x from, x to, foot, height."""
    x0, x1, z1 = cabin(v)
    return x0 + .17, x1 - .15, v.floor + .030, z1 - .075 - .055 - v.floor - .030


def flap_at(v) -> tuple:
    w = v.width / 2
    return -(w - .13), w - .13, v.floor + .20, v.deck - .15


DOORS = (Move("doors_left", "Door open, left side", 0.0, 90.0, "°", 5.0), Move("doors_right", "Door open, right side", 0.0, 90.0, "°", 5.0), Move("flap", "Flap before the panel open", 0.0, 125.0, "°", 5.0))


def doors(v, base) -> Rig:
    x0, _x1, _z1 = cabin(v)
    a, d, z, H = opening(v)
    w, e = v.width / 2, flap_at(v)
    nodes, puts = [], []
    for s, t in ((1, "left"), (-1, "right")):
        nodes.append(Node(f"door_{t}", f"Door, {t}", base, (a, s * w, z), "z", lambda p, at, m="doors_" + t, k=s: k * p[m]))
        puts.append(Put("power_door", {"long": round(d - a, 3), "high": round(H, 3), "side": s, "bend": 1, "sizes": (.14, .80, .12, .42, .62), "count": 7, "part": dict(v.n)["mark"]}, f"door_{t}", (a, s * w, z)))
    nodes.append(Node("flap", "Flap before the panel", base, (x0, e[1], e[2]), "z", lambda p, at: -p["flap"]))
    puts.append(Put("power_flap", {"long": round(e[1] - e[0], 3), "high": round(e[3] - e[2], 3)}, "flap", (x0, e[1], e[2]), rot=(0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0)))
    puts.append(Put("tower_rest", {k: getattr(v, k) for k in ("rear", "nose", "floor", "deck", "width", "n")}, base, kind="weight"))
    return Rig(DOORS, nodes, puts, marks=[("door_left", (d, w, z)), ("door_right", (d, -w, z)), ("flap", (x0, e[0], e[2]))])


def small(v):
    """The generating set's numbers for this cabinet."""
    x0, x1, z1 = cabin(v)
    return SimpleNamespace(rear=x0 - .06, nose=x1 + .06, floor=v.floor, deck=z1, width=v.width, n=(("eng", .52), ("cyl", 3), ("alt", .20), ("blow", .0), ("kva", 8), ("cabin", .2)))


@drawn
def engine(v):
    return diesel(small(v)) if X.near() else Model([])


@drawn
def rest(v):
    return genset(small(v)) if X.near() else Model([])


# --------------------------------------------------------------------------------------------- the mast
@drawn
def tube_(v):
    """One tube of the mast from its foot at 0 to ``long``: its collar on top, the wheels its rope runs over, ``part`` = which one."""
    a, L, i = v.wide / 2, v.long, v.part
    if not X.near():
        return Model([P.box("MAST", "galv", -a, a, -a, a, 0, L, 0)])
    k = pick(4, 1, 1)
    M = prism(cross(P.rect(-a, a, -a, a, .010, k)) - cross(P.rect(-a + WALL, a - WALL, -a + WALL, a - WALL, .007, k)), TOP, 0, L)
    out = [solid("MAST TUBE", "galv", M, 32)]
    ring = cross(P.rect(-a - .010, a + .010, -a - .010, a + .010, .010, k)) - cross(P.rect(-a + .001, a - .001, -a + .001, a - .001, .009, k))
    if i < 4:
        out += [solid("MAST COLLAR", "blackpaint", prism(ring, TOP, L - .030, L - .0005), 32)]
        y = -a - .016
        out += [P.spun("MAST WHEEL", "plastic", [(0, -.007), (.017, -.007), (.014, 0), (.017, .007), (0, .007)], (0, y - .010, L - .015), (0, 1, 0), pick(20, 8, 5)), *few(P.drum("MAST WHEEL", "zinc", .006, -.012, .020, (0, y, L - .015), (0, -1, 0), .001, 10))]
        out += few(*[X.screw((e * (a + .010), q * a * .5, L - .015), (e, 0, 0), .009) for e in BOTH for q in BOTH])
    if not i:
        out += [P.box("MAST LABEL", "white", -.030, .030, -a - .001, -a, L * .55, L * .55 + .11, 0)]
        out += few(*P.sign("warn", .052, (0, -a - .0012, L * .55 + .20), (0, -1, 0)))
    return Model(X.flat(out))


def flood(m, name, at, w, h) -> None:
    """A flat LED lamp that looks forward: its cast back with ribs, four rows of LEDs in their cups, the bow it hangs on."""
    at = np.asarray(at, float)
    o = P.rect(-w / 2, w / 2, -h / 2, h / 2, .022, pick(5, 2, 1))
    i = P.rect(-w / 2 + .014, w / 2 - .014, -h / 2 + .014, h / 2 - .014, .012, pick(4, 1, 1))
    ps = []
    if not X.near():
        ps += [rbox("FLOOD LAMP", "blackpaint", (.05, w, h), (-.026, 0, 0), 0, 0), K.tagged(rbox("FLOOD LAMP", "lens_white", (.003, w * .9, h * .88), (.001, 0, 0), 0, 0), name, "face")]
    else:
        ps += [X.slab("FLOOD LAMP", "greypaint", o, FRONT, -.022, 0, pick(.004, 0, 0), holes=[i]), X.slab("FLOOD LAMP", "greypaint", K.grown(o, -.003), FRONT, -.048, -.021, pick(.006, 0, 0))]
        ps += few([X.slab("FLOOD LAMP", "greypaint", P.rect(y - .0016, y + .0016, -h / 2 + .012, h / 2 - .012, 0, 1), FRONT, -.074, -.046, 0) for y in np.linspace(-w / 2 + .03, w / 2 - .03, 11)])
        ps.append(X.slab("FLOOD LAMP", "reflector", K.grown(i, .001), FRONT, -.020, -.0195, 0))
        for y in np.linspace(-1, 1, pick(5, 3, 1)) * (w / 2 - .046):
            for z in np.linspace(-1, 1, pick(4, 3, 1)) * (h / 2 - .042):
                ps += few(V.revolve("FLOOD LAMP CUP", "chrome", [(.004, -.0190), (.014, -.0165), (.0215, -.0110), (.027, -.004), (.0282, -.0045), (.027, -.0192)], 8, "x", 60).moved(t=(0, y, z)))
                ps.append(K.tagged(X.slab("FLOOD LAMP", "led", K.circle(y, z, .0065, 7), FRONT, -.0192, -.0165, 0), name, "source"))
        ps.append(K.tagged(X.slab("FLOOD LAMP GLASS", "clear", i, FRONT, -.003, -.0015, 0), name, "lens"))
        ps.append(tube("LAMP BOW", "blackpaint", V.bent([(-.030, -w / 2 - .008, 0), (-.030, -w / 2 - .008, -h / 2 - .014), (-.030, w / 2 + .008, -h / 2 - .014), (-.030, w / 2 + .008, 0)], .012, pick(6, 3, 1)), .006, pick(8, 5, 4)))
        for e in BOTH:
            ps.append(P.drum("LAMP BOW", "zinc", .010, -.012, .012, (-.030, e * (w / 2 + .008), 0), (0, e, 0), .001, pick(12, 6, 4)))
    m.parts += [p.moved(t=at) for p in X.flat(ps)]
    m.lamps.append(V.Lamp(name, "work", tuple(at.tolist()), (1.0, 0.0, 0.0), w * .9, h * .9))


def bowl(m, name, at, r) -> None:
    """The lamps of before: a spun bowl with its glass, the box of its coil behind."""
    if X.near():
        V.lamp(m, name, "work", at, r, 1, "round", None, 0.0, "alu")
        x, y, z = at
        m.parts += [P.box("LAMP COIL BOX", "greypaint", x - r * 1.95, x - r * 1.05, y - .055, y + .055, z - .055, z + .055, pick(.012, 0, 0)), tube("LAMP BOW", "blackpaint", V.bent([(x - .06, y - r - .012, z), (x - .06, y - r - .012, z - r - .012), (x - .06, y + r + .012, z - r - .012), (x - .06, y + r + .012, z)], .03, pick(6, 4, 1)), .007, pick(8, 3, 4))]
        for e in BOTH:
            m.parts.append(P.drum("LAMP BOW", "zinc", .012, -.016, .010, (x - .06, y + e * (r + .008), z), (0, e, 0), .001, pick(12, 5, 4)))
    else:
        x, y, z = at
        m.parts += [P.drum("FLOOD LAMP", "alu", r, -r * 1.2, 0, at, (1, 0, 0), 0, 6), K.tagged(P.drum("FLOOD LAMP", "lens_white", r * .9, 0, .002, at, (1, 0, 0), 0, 6), name, "face")]
        m.lamps.append(V.Lamp(name, "work", tuple(at), (1.0, 0.0, 0.0), 1.72 * r, 1.72 * r))


def head(old):
    @drawn
    def make(v):
        """Two of the lamps over (``part`` 1) or under (-1) the tipping axle at 0, which lies across; the upper two bring the axle and the frame."""
        m = Model([])
        first = v.part > 0
        dy, dz = v.wide / 4, LAMPS / 4
        if first:
            m.parts.append(tube("LAMP AXLE", "blackpaint", [(0, -v.wide / 2 + .03, 0), (0, v.wide / 2 - .03, 0)], .024, pick(16, 7, 4)))
        for s in BOTH if X.near() and first else ():
            m.parts += [P.box("LAMP FRAME", "blackpaint", -.018, .018, s * dy - .018, s * dy + .018, -LAMPS / 2 + .012, LAMPS / 2 - .16, .002)]
        i = 0 if first else 2
        for up in (v.part,):
            for s in BOTH:
                i += 1
                y, z = s * dy, up * dz
                if old:
                    bowl(m, f"flood.{i}", (.125, y, z + .012), min(.128, dy - .115))
                    m.parts += [P.box("LAMP FRAME", "blackpaint", -.018, .085, y - .012, y + .012, z - min(.128, dy - .115) - .012, z - min(.128, dy - .115) + .008, 0)] if X.near() else []
                else:
                    w, h = min(.36, 2 * dy - .21), 2 * dz - .046
                    flood(m, f"flood.{i}", (.098, y, z + .010), w, h)
                    m.parts += [P.box("LAMP FRAME", "blackpaint", -.018, .072, y - .014, y + .014, z + .010 - h / 2 - .024, z + .010 - h / 2 - .008, 0)] if X.near() else []
        m.parts += [] if not first else few(K.hose([(.02, dy, dz), (-.05, dy * .5, .10), (-.06, .06, .06), (-.02, .035, -.02)], .007, mat="hose", ends=False), K.hose([(.02, -dy, dz), (-.05, -dy * .5, .10), (-.06, -.06, .07), (-.02, -.035, -.02)], .007, mat="hose", ends=False))
        return m
    return make


@drawn
def swivel(v):
    """What turns on the last tube: a flange, the fork the lamps' axle lies in, a wheel to turn it by."""
    n = pick(28, 10, 6)
    out = [P.drum("LAMP SWIVEL", "blackpaint", .062, 0, .018, (0, 0, 0), (0, 0, 1), .002, n)]
    if X.near():
        out += [P.drum("LAMP SWIVEL", "zinc", .046, .018, .040, (0, 0, 0), (0, 0, 1), .002, n)]
        for s in BOTH:
            o = [(-.045, .036), (-.045, .062), (v.long - .02, .062), (v.long + .040, .020), (v.long + .040, -v.high - .030), (v.long - .040, -v.high - .030), (v.long - .040, -.020), (.09, .036)]
            out.append(X.slab("LAMP FORK EAR", "blackpaint", rounded(o, [.004, .012, .05, .05, .03, .03, .04, .03], pick(5, 2, 1)), SIDE, *sorted((s * .034, s * .042)), pick(.0015, 0, 0), seg=1))
        out += few(*[X.screw((.053 * math.cos(a), .053 * math.sin(a), .018), (0, 0, 1), .010) for a in np.arange(8) * math.pi / 4], *[P.drum("LAMP FORK EAR", "zinc", .036, .042, .050, (v.long, 0, -v.high), (0, s, 0), .002, 20) for s in BOTH])
        out += [P.box("LAMP FORK EAR", "blackpaint", -.045, .10, -.042, .042, .036, .044, 0), P.box("LAMP FORK EAR", "blackpaint", v.long + .030, v.long + .036, -.035, .035, -.24, -.06, 0)]
    else:
        out += [P.box("LAMP FORK EAR", "blackpaint", -.04, v.long + .04, -.04, .04, .02, .06, 0), P.box("LAMP FORK EAR", "blackpaint", v.long - .04, v.long + .04, -.04, .04, -v.high, .02, 0)]
    return Model(X.flat(out))


def rig(old):
    def make(v, base) -> Rig:
        x, z0, L, way = mast(v)
        nodes, puts, on = [], [], base
        z = z0 + .012
        for i, a in enumerate(TUBES):
            at = (x, 0.0, round(z + (i and .004), 4))
            if i:
                nodes.append(Node(f"mast_{i}", f"Mast, tube {i + 1}", on, at, "slide", lambda p, at_, w=.25: p["mast"] * w, (0.0, 0.0, 1.0)))
                on = f"mast_{i}"
            puts.append(Put("tower_tube", {"long": round(L + i * STEP, 4), "wide": a, "part": i}, on, at, "arm" if i else "weight"))
            z = at[2]
        top = (x, 0.0, round(z + L + 4 * STEP, 4))
        axle = (round(x + AHEAD, 4), 0.0, round(top[2] - UNDER, 4))
        nodes += [Node("lamps_turn", "Lamps, turning", on, top, "z", lambda p, at_: p["turn"]), Node("lamps_tip", "Lamps, tipping", "lamps_turn", axle, "y", lambda p, at_: -p["tip"])]
        puts += [Put("tower_swivel", {"high": UNDER, "long": AHEAD}, "lamps_turn", top, "arm"), *[Put("tower_lamps_old" if old else "tower_lamps", {"wide": round(min(1.12, v.width + .32), 3), "part": q}, "lamps_tip", axle, "arm") for q in (1, -1)]]
        return Rig((Move("mast", "Mast up", 0.0, round(4 * way, 2), "m", .05), *MOVES[1:]), nodes, puts, marks=[("lamps_turn", (x, 0.0, top[2] + TOP_)), ("lamps_tip", (axle[0], .5, axle[2])), ("lamps_tip", (axle[0], -.5, axle[2]))])
    return make


# --------------------------------------------------------------------------------------------- the stabilisers
def feet(v, base) -> Rig:
    w = v.width / 2
    zb = v.under - .09 - .032                                         # under the chassis' rails
    yj = w + .058
    nodes, puts, marks = [], [], []
    for e, xc in (("front", v.nose - .20), ("rear", v.rear + .120)):
        puts.append(Put("tower_box", {"wide": round(2 * w - .04, 3)}, base, (xc, 0.0, zb), "leg"))
        for s, t in ((1, "left"), (-1, "right")):
            i, x = f"{e[0]}{t[0]}", xc + .033 * s
            nodes += [Node(f"beam_{i}", f"Stabiliser, {e} {t}", base, (x, s * yj, zb), "slide", lambda p, at: p["feet_out"], (0.0, float(s), 0.0)), Node(f"foot_{i}", f"Foot, {e} {t}", f"beam_{i}", (x, s * yj, FOOT), "slide", lambda p, at: -p["feet_down"], (0.0, 0.0, 1.0))]
            puts += [Put("tower_beam", {"long": round(2 * w - .06, 3), "high": round(zb - FOOT, 3)}, f"beam_{i}", (x, s * yj, zb), "leg", (1, s)), Put("tower_foot", {"high": round(zb - FOOT, 3)}, f"foot_{i}", (x, s * yj, FOOT), "leg", (1, s))]
            marks += [(f"foot_{i}", (x, s * (yj + .06), FOOT))]
    return Rig(FEET, nodes, puts, marks=marks)


@drawn
def box_(v):
    """The two square tubes across, side by side, the beams slide in."""
    h, out = v.wide / 2, []
    for s in BOTH:
        c = s * .033
        if X.near():
            out.append(solid("STABILISER BOX", "blackpaint", prism(cross(P.rect(c - .032, c + .032, -.032, .032, .005, pick(3, 1, 1))) - cross(P.rect(c - .0265, c + .0265, -.0265, .0265, .003, 1)), SIDE, -h, h), 32))
            out += [P.box("STABILISER LUG", "blackpaint", c - .032, c + .032, *sorted((s * h, s * (h - .012))), .030, .040, 0)]
            out += few(tube("LOCKING PIN", "zinc", [(c, s * (h - .05), .030), (c, s * (h - .05), .062)], .007, 10), K.hose([(c, s * (h - .05), .060), (c + .016, s * (h - .05), .074), (c, s * (h - .05), .088), (c - .016, s * (h - .05), .074), (c, s * (h - .05), .060)], .0025, mat="zinc", ends=False))
        else:
            out.append(P.box("STABILISER BOX", "blackpaint", c - .032, c + .032, -h, h, -.032, .032, 0))
    return Model(X.flat(out))


@drawn
def beam(v):
    """The left beam: lies inwards from the wound foot's tube at 0; the tube, its crank on top."""
    r, up = .030, .34
    out = [P.box("STABILISER BEAM", "galv", -.0255, .0255, -v.long, -r + .004, -.0255, .0255, pick(.004, 0, 0))]
    out.append(P.spun("STABILISER TUBE", "galv", [(.0245, -.055), (r, -.055), (r, up), (.0245, up)] if X.near() else [(0, -.055), (r, -.055), (r, up), (0, up)], (0, 0, 0), (0, 0, 1), pick(24, 9, 5)))
    if X.near():
        out += [P.drum("CRANK", "blackpaint", r + .003, up - .010, up + .016, (0, 0, 0), (0, 0, 1), .004, pick(24, 9, 5)), tube("CRANK", "zinc", V.bent([(0, 0, up + .01), (0, 0, up + .045), (-.13, 0, up + .045), (-.13, 0, up + .11)], .02, pick(6, 5, 1)), .007, pick(10, 5, 4)), P.drum("CRANK GRIP", "plastic", .014, up + .055, up + .13, (-.13, 0, 0), (0, 0, 1), .004, pick(14, 7, 4))]
        out += [P.box("REFLECTOR STRIP", "reflex_amber", -.016, .016, r - .002, r + .002, .08, .20, 0)]
    return Model(X.flat(out))


@drawn
def foot(v):
    """The inner tube, wound out of the beam's end, a plate that gives on its ball."""
    n = pick(28, 10, 6)
    out = [P.drum("STABILISER FOOT", "zinc", .0235, .02, v.high + .27, (0, 0, 0), (0, 0, 1), .001, pick(20, 8, 5))]
    out += [P.spun("STABILISER FOOT", "zinc", [(0, 0), (.085, 0), (.085, .005), (.050, .012), (.034, .030), (0, .036)], (0, 0, 0), (0, 0, 1), n)]
    return Model(out)


WIDE = ("wide", "high")
MODULES = (
    Body("tower_cabinet", "Cabinet with two doors", cabinet, asks=ASKS), Drive("tower_set", "Small generating set", engine, asks=ASKS), Shape("tower_rest", "Alternator, cooler, filter", rest, asks=("rear", "nose", "floor", "deck", "width", "n")),
    Extra("tower_doors", "Doors and a flap", None, asks=ASKS, rig=doors, moves=DOORS),
    Arm("tower_mast", "Mast with four LED lamps", None, weight=3, asks=ASKS, rig=rig(False), moves=MOVES, head="lamps", stands={"half": {"mast": .5}}),
    Arm("tower_mast_old", "Mast with four round lamps", None, weight=1, asks=ASKS, rig=rig(True), moves=MOVES, head="lamps", stands={"half": {"mast": .5}}),
    Legs("tower_feet", "Four stabilisers", None, asks=ASKS, rig=feet, moves=FEET),
    Shape("tower_tube", "Tube of the mast", tube_, asks=("long", "wide", "part")), Shape("tower_swivel", "Lamps' swivel", swivel, asks=("high", "long")), Shape("tower_lamps", "Two LED lamps", head(False), asks=("wide", "part")),
    Shape("tower_lamps_old", "Two round lamps", head(True), asks=("wide", "part")), Shape("tower_box", "Stabilisers' tubes", box_, asks=("wide",)), Shape("tower_beam", "Stabiliser", beam, asks=("long", "high")), Shape("tower_foot", "Wound foot", foot, asks=("high",)))

del letters, WIDE
