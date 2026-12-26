"""Small open boats (task 0892f): a sloop with a bench all round and a rope fender, an open work boat with an outboard, a rowing boat of clinker planks. Each is one hull with everything in it:
nothing of the frame's fits on boats this small. Sizes: ``_craft.Draft``; ``tasks/0892/REF-boats.md`` (f)."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, hull as H, shared as S
from ..boat_kit import box, by, close, cyl, light
from ..model import Move
from ...vehicles import kit
from ...vehicles.kit import part, tube
from . import _craft as C
from ._craft import Draft, pick

E = np.array
m3 = kit.m3


def sit(b, parts, x, y, seat, turn=0.0, pose="SITTING", height=1.76, look=0, jacket=True, above=None):
    """Someone sitting with the hips on a seat at (x, y, ``seat`` high), whatever the feet do. -> the two hands' places (left, right)."""
    q = C.bones(pose, height, look)
    a = math.radians(turn)
    R = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    hip = q["pelvis"]
    o = E([x, y, seat + .105 * height / 1.78]) - R @ (hip * [1, 1, 1])
    parts += C.folk(tuple(o), turn, pose, height, look, jacket, above=above)
    return o + R @ q["l_hand"], o + R @ q["r_hand"]


def gunwale(b, f0, w, h, mat, out=.02, k=1, dz=.0, end=None):
    """A broad timber edge lying on the hull's rim, mitred round her bow."""
    P = b.rim(f0, end or b.d.lines[k][-1][0], by(46, 26, 10), k, 0, dz)
    return F.both([C.carry("GUNWALE", mat, P, [(-w + out, -.004), (out, -.004), (out, h), (-w + out, h)], angle=30)])


def inner(b, f, t, z):
    """Half the free breadth inside at a place and height."""
    return max(.02, b.side(f, z) - t)


def sheet(b, name, mat, f0, f1, z, t, n=(18, 10, 4), y0=None, thick=.03, soft=.0):
    """A flat piece fitted between her sides at height z: benches, floors, foredecks. ``y0(f)`` = its inner edge (a U-bench), else right across."""
    f = np.linspace(f0, f1, by(*n))
    o = [(b.X(q), inner(b, q, t, z)) for q in f]
    if y0 is None:
        P = o + [(x, -y) for x, y in o[::-1]]
        return [C.slab(name, mat, P, z, z + thick, soft)]
    i = [(b.X(q), y0(q)) for q in f]
    out = []
    for s in (1, -1):
        P = [(x, s * y) for x, y in o] + [(x, s * y) for x, y in i[::-1]]
        out.append(C.slab(name, mat, P, z, z + thick, soft))
    return out


def cowl(at, k):
    """An outboard engine's cover, one soft body with a groove round it and a grille aft, and the smooth housing round its propeller shaft. ``at``: the engine's place, ``k``: its size."""
    c = E(at, float) + [-.33, 0, 0]
    n, m = by(40, 20, 8), by(12, 7, 3)
    a = np.linspace(0, C.TAU, n, endpoint=False)

    def body(low, top, grow=0.0):
        P = []
        for t in np.linspace(0, 1, m):
            q = 1 - max(0.0, (t - .55) / .45) ** 2.6                                                      # full below, its top rounded off
            wide, long = (.205 + .02 * min(1, t * 6)) * (.38 + .62 * q) + grow, (.335 + .03 * min(1, t * 6)) * (.45 + .55 * q) + grow
            e = .62                                                                                      # between a box and an oval
            x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e * long - .05 * t
            y = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e * wide
            P.append(np.column_stack([x, y, np.full(n, low + (top - low) * t)]))
        return m3.Manifold.hull_points(np.concatenate(P) * k)
    out = [C.plain(body(.12, .78).translate(list(c)), "ENGINE COWL", "engine", 50, "engine")]
    if not light():
        base = m3.CrossSection([E([(np.sign(math.cos(q)) * abs(math.cos(q)) ** .62 * .345, np.sign(math.sin(q)) * abs(math.sin(q)) ** .62 * .212) for q in a]) * k])
        out += [C.plain(base.extrude(.03 * k).translate([c[0], c[1], c[2] + .10 * k]), "ENGINE BAND", "alu", 30, "engine")]
        out += [box("ENGINE GRILLE", "black", (.012, .20 * k, .012), (c[0] - (.405 + .012 * i) * k, c[1], c[2] + (.42 + .035 * i) * k), .003, "engine") for i in range(4)] if close() else []
    t = np.linspace(0, 1, by(14, 8, 4))
    prof = [(.073 * math.sin(math.pi / 2 * q) ** .8, .34 - .26 * q) for q in t] + [(.073, -.16), (.062, -.235)]
    got = kit.revolve("ENGINE BULLET", "engine", [(1e-4, .3405), *prof[1:], (1e-4, -.2355)][::-1], by(20, 14, 7), "x", 40)
    return out + F.turned([got.moved(np.eye(3) * k)], t=tuple(c + E([0, 0, -.84 * k])), node="engine")


# --------------------------------------------------------------------------------------------- the sloop
SLOOP_L = (
    ((0, 0, .65), (3, 0, .59), (5, 0, .70), (6.3, 0, .93), (6.5, 0, .97)),
    ((0, .84, .68), (.8, 1.06, .655), (2.4, 1.20, .62), (4.0, 1.16, .65), (5.2, .88, .76), (6.0, .46, .87), (6.4, .13, .95), (6.5, 0, .97)),
    ((0, .82, .40), (.8, 1.03, .37), (2.4, 1.17, .34), (4.0, 1.11, .36), (5.2, .78, .43), (6.0, .33, .50), (6.35, .05, .53), (6.42, 0, .54)),
    ((0, .68, .10), (.8, .92, .06), (2.4, 1.07, .03), (4.0, .97, .05), (5.2, .57, .10), (5.95, .16, .14), (6.22, 0, .16)),
    ((.15, .34, -.10), (.9, .62, -.16), (2.4, .78, -.19), (4.0, .64, -.17), (5.2, .27, -.12), (5.8, .05, -.08), (5.98, 0, -.06)),
    ((.3, .07, -.20), (1.0, .18, -.29), (2.4, .27, -.32), (4.0, .19, -.31), (5.1, .07, -.25), (5.65, .01, -.18), (5.8, 0, -.16)),
    ((.3, 0, -.22), (1.0, 0, -.33), (2.4, 0, -.37), (4.0, 0, -.35), (5.1, 0, -.28), (5.65, 0, -.19), (5.8, 0, -.17)),
)


def _skeg(b, M):
    P = [(b.X(5.0), -.24), (b.X(1.35), -.50), (b.X(1.05), -.50), (b.X(1.05), -.10), (b.X(5.0), -.10)]
    return M + H.side_prism(P, -.035, .035)


SLOOP = Draft((6.5, 2.42, 1.14, .50), SLOOP_L, (1.8, 4.2), (2.9, 3.1), .95, _skeg, (.78, 0, -.26, .15), stand=.10)


def sloop(v, b, parts, moves, lamps):
    X = b.X
    floor = .10
    got, V, T, tree = C.hull_parts(b, [(C.well(b, .075, floor, .25, 6.05), "gel_house", "teak")], hull="gel", deck="gel_house", z=.5, angle=34)
    parts += got + gunwale(b, .02, .135, .026, "teak", .028)
    parts += [C.slab("GUNWALE", "teak", [(X(-.03), -b.Y(.85)), (X(.13), -b.Y(.88)), (X(.13), b.Y(.88)), (X(-.03), b.Y(.85))], .70, .727)]
    parts += C.rope_round(b, .02, .052, -.055)
    parts += F.both([tube("ROPE FENDER", "rope", [(X(.0), 0, .625), (X(-.03), b.Y(.5), .625), (X(.0), b.Y(.82), .625)], .05, by(12, 8, 5))])
    # the bench all round, its cushions, the small deck ahead
    zs = .42
    z0 = lambda f: float(np.interp(f, [.2, .85, 1.0, 4.7, 5.35], [0.0, .02, b.Y(.62), b.Y(.58), .02]))                                       # noqa: E731
    parts += sheet(b, "BENCH", "teak", .16, 5.35, zs - .03, .078, (26, 16, 7), z0)
    front_ = [(X(q), z0(q) + .01) for q in np.linspace(.86, 5.34, by(24, 13, 5))]
    for s in (1, -1):
        P = E([(x, s * y, floor) for x, y in front_])
        Q = P + [0, 0, zs - floor - .03]
        parts.append(part("BENCH FRONT", "gel_house", np.concatenate([P, Q]), np.concatenate([[(i, i + 1, len(P) + i + 1), (i, len(P) + i + 1, len(P) + i)] if s < 0 else [(i + 1, i, len(P) + i + 1), (len(P) + i + 1, i, len(P) + i)] for i in range(len(P) - 1)]), 40))
    parts += cushions(b, 1.0, 4.95, zs, .10, lambda f: z0(f) + .02, 3)
    parts += [C.slab("CUSHION", "cushion", kit.rounded([(X(.22), -.80), (X(.86), -.90), (X(.86), .90), (X(.22), .80)], .05, by(4, 3, 1)), zs, zs + .07, .02)]
    if not light():                                                                                   # back rests lie against her side
        for s in (1, -1):
            for f0, f1 in ((1.1, 2.28), (2.31, 3.48), (3.51, 4.7)):
                P = E([(X(q), s * (inner(b, q, .085, .58) - .03), .575) for q in np.linspace(f0, f1, by(9, 6, 2))])
                parts.append(C.carry("BACK REST", "cushion", P, [(-.035, -.085), (.03, -.085), (.03, .085), (-.035, .085)], np.tile([0, float(s), 0], (len(P), 1)), angle=60))
        parts += sheet(b, "FOREDECK", "teak", 5.28, 6.18, .66, .07, (9, 6, 3), None, .025)
    # the column with the wheel; engine box; table
    x, y = X(2.05), .30
    parts += [box("CONSOLE", "gel_house", (.30, .50, .74), (x, y, floor + .37), .05), box("CONSOLE", "teak", (.36, .56, .025), (x, y, floor + .75), .01)]
    parts += F.turned(F.wheel((0, 0, 0), .21, 20), t=(x - .22, y, floor + .66))
    if not light():
        parts += [box("INSTRUMENT", "screen", (.02, .16, .09), (x - .155, y + .10, floor + .60), .004), cyl("COMPASS", "chrome", (x + .02, y, floor + .76), (x + .02, y, floor + .80), .05, 16), tube("THROTTLE", "chrome", [(x - .02, y - .25, floor + .62), (x - .02, y - .30, floor + .62), (x - .02, y - .30, floor + .76)], .012, 8)]
        parts += [cyl("TABLE", "chrome", (X(3.6), 0, floor), (X(3.6), 0, .62), .028, 12)] + [C.slab("TABLE", "teak", kit.rounded([(X(3.15), -.27), (X(4.05), -.22), (X(4.05), .22), (X(3.15), .27)], .08, 4), .62, .65, .008)]
        for f, s in ((5.35, 1), (5.35, -1), (.45, 1), (.45, -1)):
            parts += F.cleat((X(f), s * (b.on(1, f)[0] - .045), b.on(1, f)[1] + .025), 0, "chrome")
        parts += C.flag((X(.05), -.42, .72), .80, -22) + K.coil((X(5.72), 0, .69), .13, 4, .015, "rope_new", 5, False)
        for f in (1.5, 3.6):
            parts += C.ball_fender((X(f), -(b.side(f, .3) + .13), .28), .09, .42, "canvas", .20)
    if v.hood == "up":
        z1 = 1.62
        hh = [C.hoop(X(5.15), inner(b, 5.15, .05, .7), .74, 1.02), C.hoop(X(4.75), inner(b, 4.75, .03, .7), .70, 1.42), C.hoop(X(4.25), inner(b, 4.25, .02, .65), .66, z1), C.hoop(X(3.55), inner(b, 3.55, .02, .63), .63, z1 + .04)]
        parts += C.arch("SPRAYHOOD", "canvas", hh, .008, angle=60) + [tube("SPRAYHOOD BOW", "chrome", hh[3] + [0, 0, .008], .011, by(8, 6, 4))]
        m = len(hh[0])
        w = [q[int(m * .25):int(m * .75) + 1] for q in (hh[0] * .25 + hh[1] * .75, hh[1] * .30 + hh[2] * .70)]
        parts += C.arch("SPRAYHOOD WINDOW", "frit", [w[0] + [.014, 0, .010], w[1] + [.012, 0, .012]], .003)
    got, mv = F.rudder((X(.56), 0, -.02), .46, .34, .05, "rudder", "gel")
    parts += got
    moves.update(mv)
    parts += F.turned(F.propeller((0, 0, 0), .15, 3, "prop")[0], t=(X(.83), 0, -.27)) if not light() else []
    if not light():
        moves["prop"] = Move((X(.83), 0, -.27), (1, 0, 0), free=True, title="Propeller")
        parts.append(cyl("SHAFT", "steel", (X(.80), 0, -.27), (X(1.12), 0, -.26), .018, 8))
    if v.people != "none" and not light():
        parts.extend(C.folk((x - .42, y, floor), 0, "OPERATOR", 1.80, 1))
        for i, (f, s) in enumerate(((3.0, 1), (3.4, -1), (4.35, 1), (4.45, -1), (2.5, -1), (1.55, -1))[:3 if v.people == "some" else 6]):
            sit(b, parts, X(f), s * (z0(f) + inner(b, f, .1, zs)) / 2, zs + .06, -90 * s, "SITTING", 1.62 + .045 * ((i * 3) % 5), i + 2, False)
    C.marks(b, v, parts, tree, (5.0, .46), .33, .12, .06)
    if not light():
        parts.append(tube("LAMP STAFF", "chrome", [(X(.10), .35, .70), (X(.10), .35, 1.62)], .011, 8))
    with kit.at_level("close" if close() else "light"):
        lamps += [F.nav(parts, "side.L", "side_red", (X(6.0), .12, .93), d=.05, h=.06), F.nav(parts, "side.R", "side_green", (X(6.0), -.12, .93), d=.05, h=.06), F.nav(parts, "white", "round_white", (X(.10), .35, 1.66), function="mast", d=.05, h=.07)]
    return V, T


def cushions(b, f0, f1, z, t, y0, n, h=.07, mat="cushion"):
    """A bench's cushions: ``n`` on each side."""
    out = []
    F_ = np.linspace(f0, f1, n + 1)
    for a, c in zip(F_, F_[1:]):
        f = np.linspace(a + .012, c - .012, by(9, 5, 2))
        for s in (1, -1):
            P = [(b.X(q), s * inner(b, q, t, z)) for q in f] + [(b.X(q), s * y0(q)) for q in f[::-1]]
            out.append(C.slab("CUSHION", mat, P, z, z + h, .02))
    return out


# --------------------------------------------------------------------------------------------- the open boat
OPEN_L = (
    ((0, 0, .50), (2, 0, .49), (4, 0, .61), (5.2, 0, .80), (5.4, 0, .84)),
    ((0, .92, .52), (1.5, 1.01, .52), (3.2, .98, .58), (4.4, .68, .70), (5.1, .30, .80), (5.35, .08, .835), (5.4, 0, .84)),
    ((0, .88, .20), (1.5, .97, .20), (3.2, .91, .25), (4.4, .54, .36), (5.05, .17, .45), (5.22, .03, .48), (5.27, 0, .49)),
    ((0, .83, .06), (1.5, .91, .05), (3.2, .82, .10), (4.4, .43, .22), (5.0, .11, .31), (5.18, 0, .34)),
    ((0, .78, .02), (1.5, .85, .01), (3.2, .75, .05), (4.4, .36, .17), (4.95, .08, .26), (5.12, 0, .29)),
    ((0, .38, -.14), (1.5, .42, -.15), (3.2, .35, -.12), (4.4, .15, .01), (4.9, .03, .11), (5.05, 0, .15)),
    ((0, 0, -.26), (1.5, 0, -.27), (3.2, 0, -.25), (4.4, 0, -.12), (4.9, 0, .03), (5.05, 0, .10)),
)
OPEN = Draft((5.4, 2.05, .79, .27), OPEN_L, (1.5, 3.4), (2.6, 2.8), .55, None, None, stand=.08)


def open_boat(v, b, parts, moves, lamps):
    X = b.X
    fl = .08
    notch = S.box((X(-.5), X(.30)), (-.36, .36), (.43, 9))
    got, V, T, tree = C.hull_parts(b, [(C.well(b, .07, fl, .36, 4.75) + notch, "gel_house", "gel_house")], hull="gel", deck="gel_house", z=.3, angle=30)
    parts += got
    parts += sheet(b, "FLOOR", "grit", .85, 4.0, fl + .010, .17, (20, 12, 5), None, .012)
    parts += C.rope_round(b, .02, .055, -.05, "fender", stern=False, name="GUNWALE FENDER")
    z = .52
    eng = {"30": .72, "60": .90}[v.engine]
    got, mv = F.outboard((X(-.02), 0, .46), "engine", eng)
    got = [p for p in got if p.name not in ("ENGINE COWL", "ENGINE BAND", "ENGINE BULLET")] + cowl((X(-.02), 0, .46), eng)
    parts += got
    moves.update(mv)
    # seats across, a small foredeck, fuel tank, oars along the side
    parts += [box("AFTER BENCH", "gel_house", (.42, 1.45, .32), (X(.62), 0, fl + .16), .03)]
    parts += sheet(b, "THWART", "gel_house", 3.05, 3.42, .40, .06, (5, 4, 3), None, .05, .01) + sheet(b, "FOREDECK", "gel_house", 4.30, 5.02, .60, .05, (9, 6, 3), None, .03)
    if v.helm == "console":
        x, y = X(1.95), -.34
        parts += [box("CONSOLE", "gel_house", (.38, .56, .72), (x, y, fl + .36), .06)] + F.turned(F.wheel((0, 0, 0), .17, 25), t=(x - .25, y, fl + .62)) + [box("CONSOLE SCREEN", "clear", (.012, .54, .26), (x + .14, y, fl + .84), .02)]
        parts += [box("HELM SEAT", "gel_house", (.36, .62, .42), (x - .80, y, fl + .21), .04), C.cushion((x - .98, x - .62), (y - .30, y + .30), fl + .42, "canvas", .07, .02)]
        parts += [tube("GRAB RAIL", "chrome", F._soft([(x + .17, y + .30, fl + .1), (x + .17, y + .30, fl + 1.02), (x + .17, y - .30, fl + 1.02), (x + .17, y - .30, fl + .1)], .10), .014, by(8, 6, 4))]
    if not light():
        parts += [box("FUEL TANK", "red", (.44, .30, .22), (X(1.12), .52, fl + .11), .05), tube("FUEL HOSE", "rubber", F._soft([(X(1.0), .5, fl + .24), (X(.7), .62, fl + .30), (X(.35), .30, .50), (X(.0), .10, .62)], .15), .011, 6)]
        parts += oar((X(2.6), .62 * b.k, .47), (X(4.2), .42 * b.k, .57), 2.1, "body") + K.coil((X(4.62), 0, .635), .12, 4, .014, "rope_new", 2, False)
        parts += [box("BAILER", "yellow", (.16, .12, .14), (X(.98), -.62, fl + .07), .03)] + F.anchor((X(3.75), -.18, fl + .06), 160, .20, "steel")
        for f, s in ((4.75, 1), (4.75, -1), (.28, 1), (.28, -1)):
            parts += F.cleat((X(f), s * (b.on(1, f)[0] - .12), b.on(1, f)[1] + (.0 if f < 1 else .01)), 0, "steel")
        parts += [tube("TOWING EYE", "chrome", [(X(5.22), 0, .40), (X(5.30), 0, .43), (X(5.27), 0, .50)], .012, 7)]
        if v.load == "crates":
            for i, (f, y, q) in enumerate(((2.55, .25, 8), (2.60, -.20, -4), (3.75, .15, 12))):
                parts += K.crate((X(f), y, fl + .01), .56, .38, .28, ("crate_blue", "crate", "crate_tan")[i], ("crate_blue", "crate", "crate_tan")[i], q)
    if v.people != "none" and not light():
        if v.helm == "console":
            sit(b, parts, X(1.95) - .80, -.34, fl + .47, 0, "SITTING", 1.80, 1)
        else:
            sit(b, parts, X(.62), .36, fl + .34, -4, C.STEERING, 1.80, 1)
        if v.people == "two":
            sit(b, parts, X(3.22), .22, .45, 175, "SITTING", 1.70, 4)
    C.marks(b, v, parts, tree, (4.0, .36), None, .13)
    if v.helm == "tiller" and not light():
        q = E([X(-.02) - .33 + .12, 0, .46 + .30])
        parts += [tube("TILLER", "engine", [q, q + [.36, .02, .10], q + [.56, .04, .13]], [.022, .020, .024], 9, "engine")]
    with kit.at_level("close" if close() else "light"):
        parts.append(tube("LAMP STAFF", "chrome", [(X(.30), .62, .5), (X(.30), .62, 1.42)], .011, 7))
        lamps += [F.nav(parts, "side.L", "side_red", (X(4.72), .10, .68), d=.05, h=.06), F.nav(parts, "side.R", "side_green", (X(4.72), -.10, .68), d=.05, h=.06), F.nav(parts, "white", "round_white", (X(.30), .62, 1.46), function="mast", d=.05, h=.07)]
    return V, T


def oar(a, c, long, node="body", mat="varnish", blade=.62, wide=.15, beyond=0.0, grip=True):
    """An oar whose shaft runs from ``a`` (its handle) through ``c``, ``long`` metres in all, the blade at the far end standing on edge."""
    a, c = E(a, float), E(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    n = by(9, 7, 4)
    s = np.cross(d, [0, 0, 1.0])
    s /= np.linalg.norm(s)
    u = np.cross(s, d)
    out = [tube("OAR", mat, [a, a + d * .16, a + d * .20, a + d * (long - blade), a + d * long], [.015, .015, .023, .019, .012], n, node)]
    t = np.linspace(0, 1, by(9, 6, 3))
    w = wide / 2 * np.clip(np.minimum(t * 3.2 + .16, (1 - t) * 6 + .72), 0, 1)
    up = [a + d * (long - blade * (1 - q)) + u * k + s * .006 for q, k in zip(t, w)]
    lo = [a + d * (long - blade * (1 - q)) - u * k + s * .006 for q, k in zip(t, w)]
    V = E(up + lo + [p - s * .012 for p in up] + [p - s * .012 for p in lo])
    m = len(t)
    T = []
    for i in range(m - 1):
        T += [(i, i + 1, m + i + 1), (i, m + i + 1, m + i), (2 * m + i + 1, 2 * m + i, 3 * m + i + 1), (3 * m + i + 1, 2 * m + i, 3 * m + i), (i + 1, i, 2 * m + i), (i + 1, 2 * m + i, 2 * m + i + 1), (m + i, m + i + 1, 3 * m + i), (3 * m + i, m + i + 1, 3 * m + i + 1)]
    T += [(m - 1, 3 * m - 1, 4 * m - 1), (m - 1, 4 * m - 1, 2 * m - 1), (0, m, 3 * m), (0, 3 * m, 2 * m)]
    p = part("OAR BLADE", mat, V, T, 30, node)
    if (p.N[p.T[0]].mean(0) @ s) < 0:
        p = part("OAR BLADE", mat, V, E(T)[:, ::-1], 30, node)
    return out + [p]


# --------------------------------------------------------------------------------------------- the rowing boat
ROW_L = (
    ((0, 0, .52), (2, 0, .41), (3.4, 0, .50), (4.05, 0, .64), (4.2, 0, .68)),
    ((0, .50, .54), (.8, .65, .475), (2.0, .73, .44), (3.0, .62, .49), (3.7, .34, .59), (4.1, .09, .665), (4.2, 0, .68)),
    ((.02, .46, .36), (.8, .62, .29), (2.0, .70, .26), (3.0, .57, .30), (3.7, .27, .39), (4.05, .05, .45), (4.14, 0, .47)),
    ((.05, .38, .18), (.8, .55, .11), (2.0, .63, .08), (3.0, .48, .12), (3.7, .18, .20), (3.96, .02, .26), (4.03, 0, .28)),
    ((.08, .24, .02), (.8, .40, -.05), (2.0, .47, -.07), (3.0, .32, -.04), (3.65, .09, .04), (3.85, 0, .09)),
    ((.10, .08, -.06), (.8, .16, -.13), (2.0, .19, -.15), (3.0, .12, -.12), (3.55, .03, -.04), (3.72, 0, .0)),
    ((.10, 0, -.08), (.8, 0, -.15), (2.0, 0, -.17), (3.0, 0, -.14), (3.55, 0, -.05), (3.70, 0, -.01)),
)
ROW = Draft((4.2, 1.52, .61, .17), ROW_L, (1.3, 2.6), (1.0, 1.2), .11, None, None, stand=.06)


def rowing_boat(v, b, parts, moves, lamps):
    X = b.X
    wood = v.finish == "varnish"
    skin, inside = ("varnish", "varnish") if wood else ("gel", "gel_house")
    got, V, T, tree = C.hull_parts(b, [(C.well(b, .022, .045, .06, 3.95), inside, "plank")], hull=skin, deck=skin, z=.36, angle=30)
    parts += got + gunwale(b, .0, .045, .022, "varnish", .020)
    if not light():                                                                                   # clinker: each plank's lower edge stands proud
        for k, z in ((1, .105), (1, .205), (2, .125), (2, .215)):
            P = b.rim(.04, {.105: 4.165, .205: 4.13, .125: 4.055, .215: 4.0}[z], by(34, 20, 8), k, 0, -z)       # every plank runs into the stem
            P = E([(x, b.side(b.f(x), q) + .001, q) for x, _y, q in P])
            parts += F.both([C.carry("PLANK EDGE", skin, P, [(-.012, -.006), (.009, -.006), (.002, .030), (-.012, .030)], np.tile([0, 1.0, 0], (len(P), 1)))])
        for f in np.linspace(.45, 3.45, by(11, 7, 0)):                                                # ribs
            q = [(X(f), s * inner(b, f, .026, z_), z_) for s, zs in ((1, (.42, .30, .18, .07)), (-1, (.07, .18, .30, .42))) for z_ in zs]
            parts.append(tube("RIB", inside if not wood else "plank", q, .011, 6, flat=.7))
    P = [(X(q[-1][0]) - (.004 if k else -.004), 0, q[-1][2]) for k, q in enumerate(b.d.lines[1:])]
    parts.append(tube("STEM", skin, F._soft(P, .06), .017, by(10, 7, 4)))
    for f in (.55, 1.62, 2.85):                                                                       # thwarts
        parts += sheet(b, "THWART", "varnish", f - .12, f + .12, .27, .022, (3, 3, 2), None, .026)
    parts += [C.slab("TRANSOM CAP", "varnish", [(X(-.02), -b.Y(.50)), (X(.05), -b.Y(.52)), (X(.05), b.Y(.52)), (X(-.02), b.Y(.50))], .54, .565)]
    if not light():
        parts += sheet(b, "FOREDECK", "teak" if wood else "varnish", 3.62, 4.0, .50, .02, (6, 4, 2), None, .02)
        parts += [tube("PAINTER RING", "chrome", [(X(4.10) + .03 * math.cos(t), 0, .50 + .03 * math.sin(t)) for t in np.linspace(0, C.TAU, 12, endpoint=False)], .006, 6, closed=True)] + K.coil((X(3.35), .10, .055), .10, 4, .011, "rope", 1, False)
    # rowlocks and oars
    f = 1.95
    row = v.oars == "out"
    if row and not light():
        zl = b.on(1, 1.30)[1] + .075
        L_, R_ = sit(b, parts, X(1.62) + .02, 0, .295, 180, C._reach("ROWING", 1.78, 1, round(zl + (zl + .06) * .40 - .40, 2)), 1.78, 1, True)
    else:
        L_, R_ = E([X(1.95) - .75, -.16, .56]), E([X(1.95) - .75, .16, .56])
    x = (L_[0] + R_[0]) / 2
    for s, n, h in ((1, "oar_p", R_), (-1, "oar_s", L_)):
        yk = b.on(1, 1.30)[0]
        lock = E([X(1.30), s * (yk + .01), b.on(1, 1.30)[1] + .075])
        if not light():
            parts += [cyl("ROWLOCK", "bronze", lock - [0, 0, .06], lock - [0, 0, .03], .010, 8, n), tube("ROWLOCK", "bronze", [lock + [.030, 0, .03], lock + [.026, 0, -.015], lock + [0, 0, -.032], lock + [-.026, 0, -.015], lock + [-.030, 0, .03]], .007, 7, n), box("ROWLOCK PAD", "varnish", (.20, .05, .02), (lock[0], s * (yk - .005), lock[2] - .062), .005)]
        moves[n] = Move(tuple(lock), (0, 0, 1), "turn", -55, 55, title="Oar, port" if s > 0 else "Oar, starboard")
        if row:
            hand = E([h[0], s * abs(h[1]), h[2]]) + E([0, -s * .05, 0])
            parts += oar(hand, lock, 2.35, n)
        else:
            parts += oar((X(.75), s * .22, .325), (X(2.9), s * .16, .335), 2.35, "body")
    if v.people == "two" and not light():
        sit(b, parts, X(.52), 0, .295, 0, C.LOW_SEAT, 1.66, 4, True)
    C.marks(b, v, parts, tree, None, .40, .10, .042)
    return V, T


MODULES = (
    C.hull("sloop_hull", "Sloop: a bench all round, a rope fender", SLOOP, sloop, (.15, .08, .12, 2.1, .03), ((.2, 5.4, -1.05, 1.05, .1, 1.7),), (("BENCH", "cushion", .3, 5.0, .9, .44, .5), ("CONSOLE", "gel_house", 1.9, 2.2, .3, .3, .85)), ships=(4.8, 9.5), limits=(45900, 18100, 1900),
           fields=(pick("people", "People", (("some", "Some"), ("full", "Six", .5), ("none", "Nobody", .6))), pick("hood", "Sprayhood", (("none", "None"), ("up", "Up", .7))))),
    C.hull("open_boat_hull", "Open boat with an outboard", OPEN, open_boat, (.95, .1, .1, 1.95, .55), ((.4, 4.8, -.9, .9, .08, 1.6),), (("ENGINE", "engine", -.6, -.1, .2, .4, 1.1), ("FOREDECK", "gel_house", 4.3, 5.0, .3, .55, .64)), ships=(4.0, 7.5), limits=(28300, 11900, 1600),
           fields=(pick("people", "People", (("one", "One"), ("two", "Two"), ("none", "Nobody", .6))), pick("helm", "Steering", (("tiller", "A tiller on the engine"), ("console", "A console with a wheel"))), pick("engine", "Engine", (("30", "Small"), ("60", "Bigger", .7))),
                   pick("load", "On board", (("none", "Nothing"), ("crates", "Crates", .7))))),
    C.hull("rowing_boat_hull", "Rowing boat of clinker planks", ROW, rowing_boat, (.1, .06, 1.75, 1.5, .02), ((.2, 3.6, -.6, .6, .05, 1.4),), (("THWART", "varnish", 1.5, 1.75, .6, .27, .3),), ships=(3.0, 6.0), limits=(20600, 9800, 1000),
           fields=(pick("oars", "Oars", (("out", "Out, someone rows"), ("in", "Laid in the boat", .7))), pick("people", "Someone in the stern", (("none", "Nobody"), ("two", "Yes", .7))), pick("finish", "Finish", (("varnish", "Varnish"), ("paint", "Paint"))))),
)
