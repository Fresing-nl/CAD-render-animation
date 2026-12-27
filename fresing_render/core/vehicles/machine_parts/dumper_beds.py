"""The big dumper's tipping body (task 0891f, round 2): a floor like a V, sides that go out over the tyres to a band that stands proud, smooth outside, a tail
that rises, a front wall that leans over the cab's back with its guard. A cylinder on each side, outside along the body, pushes it up about the hinge at the
frame's end; two more at the waist steer.

Read off the 29-tonner's drawing (tasks/0891/REF-dumpers.md); lengths from the hinge, which is 0.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from . import dumper_forms as D
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape, hose
from .dumper_bodies import RAIL, foot, steer_z

TIPS = {"25": 74.0, "29": 70.0, "39": 70.0}
UNDER = .085                                                          # the floor's underside below the hinge, x k


def rig(v, base) -> Rig:
    k, n = v.tyre_r / .81, dict(v.n)
    x, _y, z = v.arm
    fx, fy, fz = foot(v, k)
    xf, w = v.waist - .771 * k ** .6, v.arm_wide / 2                  # its front wall's upper edge; half its width
    eye = (x + 1.80 * k, w - .128 * k, n["bed"] - .662 * k)
    sizes = tuple(round(q, 4) for q in (xf - x, v.rear - x, -UNDER * k, n["bed"] - z, n["guard"] - z, w, 2 * v.tyre_r - z, eye[0] - x, eye[1], eye[2] - z))
    nodes = [Node("bed", "Tipping body", base, (x, 0.0, z), "y", lambda p, at: p["tip"])]
    puts = [Put(i, {"sizes": sizes, "r": round(k, 4), "count": int(v.klass) if str(v.klass).isdigit() else 0}, "bed", (x, 0.0, z), "arm") for i in ("dumper_bed", "dumper_ribs")]
    rams, lines = [], []
    xh, yf = v.waist, min(.42 * k, v.width / 2 - v.tyre_w - .14)
    zs = steer_z(k)
    for q, t in ((1, "left"), (-1, "right")):
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (fx, q * fy, fz)), ("bed", (eye[0], q * eye[1], eye[2])), .080 * k))
        rams.append(Ram(f"steer_{t}", f"Steering cylinder, {t}", (base, (xh - .62 * k, q * (RAIL + .150) * k, zs)), ("body", (xh + .37 * k, q * (yf + .10 * k), zs)), .050 * k, (0.0, 0.0, 1.0)))
    for i in range(3):
        y = (.12 - .12 * i) * k
        lines.append(hose(f"waist_hose_{i + 1}", "Hose over the hinge", base, (base, (xh - .44 * k, y, (1.197 + math.sqrt(.285 ** 2 - (y / k) ** 2)) * k)), (.7, 0, .7), ("body", (xh + .245 * k, y, 1.420 * k)), (-.6, 0, .8), .016 * k, 1.10))
    top = next((TIPS[i] for i in (v.klass,) if i in TIPS), 70.0)
    corners = [("bed", (a, s * w, b)) for s in BOTH for a, b in ((v.rear, z + .44 * k), (v.rear + .336 * k, n["bed"]), (xf, n["bed"]), (xf + .28 * k, n["guard"]))]     # its lip, its front, the guard: what is highest, tipped
    return Rig([Move("tip", "Body tipped", 0.0, top, "°", 1.0)], nodes, puts, rams, lines, None, corners)


def ways(P, frame, at):
    """Which way a sheet bent to the closed outline ``P`` faces at the places ``at``, and how far off it they lie. A bend turns evenly, a flat keeps its own way to
    its ends, and at a corner that is not round each side keeps its own."""
    P = K._ccw(np.asarray(P, float))
    d = np.roll(P, -1, 0) - P
    long = np.linalg.norm(d, axis=1)
    P, d, long = P[long > 1e-6], d[long > 1e-6], long[long > 1e-6]
    e, flat = np.stack([d[:, 1], -d[:, 0]], 1) / long[:, None], (long > .02)[:, None]
    b, g = np.roll(e, 1, 0), np.roll(flat, 1, 0)                      # the piece before
    both = np.where(flat & ~g, e, np.where(g & ~flat, b, (e + b) / np.linalg.norm(e + b, axis=1, keepdims=True)))
    round_ = (np.einsum("ij,ij->i", e, b) > .994)[:, None]
    first, last = np.where(round_, both, e), np.roll(np.where(round_, both, b), -1, 0)
    Q = at @ np.linalg.inv(np.asarray(frame, float)).T
    out, off = np.zeros((len(Q), 3)), np.zeros(len(Q))
    for i in range(0, len(Q), 2000):
        q = Q[i:i + 2000, None, :2] - P
        t = np.clip((q * d).sum(2) / long ** 2, 0, 1)
        r = np.linalg.norm(q - t[:, :, None] * d, axis=2)
        k = r.argmin(1)
        j = np.arange(len(k))
        n = first[k] * (1 - t[j, k][:, None]) + last[k] * t[j, k][:, None]
        out[i:i + 2000, :2], off[i:i + 2000] = n / np.linalg.norm(n, axis=1, keepdims=True), r[j, k]
    return out @ np.asarray(frame, float).T, off


def shine(p, *lines):
    """The shine of bent sheets taken from the lines they are bent to: ``lines`` = (closed outline, frame), …; inside and outside alike. Every triangle takes the
    one line it lies on, so where two bends cross neither spoils the other's light."""
    if not X.near() or not lines:
        return p
    V, N = p.V[p.T], p.N[p.T].copy()                                  # each triangle with its own corners
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    c = V.mean(1)[:, None] - V                                        # looked up a hair inside it: at a corner that is not round two ways meet
    at = V + c * np.minimum(1, .0002 / (np.linalg.norm(c, axis=2, keepdims=True) + 1e-9))
    best = np.full(len(V), .85)                                       # (a bend's own facets lean less than this)
    for P, frame in lines:
        g, off = ways(P, frame, at.reshape(-1, 3))
        g, off = g.reshape(-1, 3, 3), off.reshape(-1, 3)
        d = np.einsum("tij,tj->ti", g, n)
        d = np.where((off < .006).all(1), np.abs(d).min(1) * (np.sign(d) == np.sign(d[:, :1])).all(1), 0)
        ok = d > best
        N[ok] = g[ok] * np.sign(np.einsum("tij,tj->ti", g, n))[ok][:, :1, None]
        best[ok] = d[ok]
    rows = np.concatenate([V.reshape(-1, 3), N.reshape(-1, 3)], 1)
    _, i, at = np.unique(np.round(rows, 5), axis=0, return_index=True, return_inverse=True)
    p.V, p.N, p.T = rows[i, :3], rows[i, 3:], at.reshape(-1, 3)
    return p


class Bed:
    """Its outlines: across (y, z), along (x, z), and the front wall's and the guard's from above. ``sizes`` = the front wall's upper edge, the tail's end, the floor's underside, the
    sides' top, the guard's, half its width, the tyres' top, the cylinder's eye."""
    def __init__(self, v):
        k = self.k = v.r
        self.xf, self.xr, self.z0, self.z1, self.zg, self.w, self.zt, *self.eye = v.sizes
        self.t = .026 * k                                             # the sheets, as thick as one sees them at the rims
        z0, z1, xf, xr, w = self.z0, self.z1, self.xf, self.xr, self.w
        self.zb = z1 - .525 * k                                       # where the band begins
        self.fl = .37 * w                                             # half the floor
        half = [(self.fl, z0), (w - .205 * k, self.zb - .055 * k), (w - .022 * k, self.zb), (w, z1 + .4)]
        r = [.12 * k, .05 * k, .05 * k, .02]
        self.across, self.ra = np.array(half + [(-y, z) for y, z in half[::-1]]), np.array(r + r[::-1])
        self.xk = .55 * k                                             # before the hinge the floor begins to rise
        self.lip = z0 + .555 * k                                      # its underside at the end
        self.along = np.array([(self.xk, z0), (xf - .262 * k, z0), (xf - .264 * k, z0 + .38 * k), (xf - .128 * k, z1 - .53 * k), (xf, z1 + .010), (xr + .336 * k, z1 + .010), (xr + .012 * k, self.lip + .05 * k), (xr + .05 * k, self.lip)])
        self.rl = np.array([.9, .10, .35, .5, .0, .03, .03, .0]) * k
        t = self.t
        up = (self.lip - z0) / (self.xk - xr - .03 * k)
        self.inside = np.array([(self.xk, z0 + t), (xf - .262 * k - .16 * k, z0 + t), (xf - .125 * k - t, z1 - .53 * k), (xf - t - .012, z1 + .010), (xf + 1, z1 + 5), (xr - 1, z1 + 5), (xr - 1, self.lip + t + up * 1.0 - .03 * k * up)])
        self.ri = np.array([.9, .12, .4, 0, 0, 0, 0]) * k

    def bent(self, P, r):                                             # (near: few steps, the shine makes them round)
        return X.less(rounded(P, r, 12), .003) if K.close() else K.rounded(P, r, 9) if X.near() else np.asarray(P, float)

    def lines(self) -> tuple:
        """The lines its sheets are bent to, fine enough for the shine: outside, inside."""
        o, a, i = (rounded(P, r, 40) for P, r in ((self.across, self.ra), (self.along, self.rl), (self.inside, self.ri)))
        return (o, FRONT), (a, SIDE), (self.in_(o, self.t), FRONT), (i, SIDE)

    def body(self, less=0.0):
        """The room inside the sheets, ``less`` smaller all round."""
        return prism(cross(self.in_(self.bent(self.across, self.ra), self.t + less)), FRONT, self.xr - 1, self.xf + 2) ^ prism(cross(self.in_(self.bent(self.inside, self.ri), less) if less else self.bent(self.inside, self.ri)), SIDE, -self.w, self.w)

    @staticmethod
    def in_(o, d):
        return K._ccw(np.asarray(max(cross(o).offset(-d, m3.JoinType.Miter, 4.0).to_polygons(), key=lambda p: abs(cross(p).area()))))


@drawn
def bed(v):
    """The sheets, bright inside where the load rubs, the box round the rim, the guard over the cab."""
    b, f, near = Bench(v), Bed(v), X.near()
    k, xf, xr, z0, z1, w = f.k, f.xf, f.xr, f.z0, f.z1, f.w
    high = prism(cross([(xr - 1, z0 - 1), (xf + 1, z0 - 1), (xf + 1, z1), (xr - 1, z1)]), SIDE, -w - 1, w + 1)
    outer = prism(cross(f.bent(f.across, f.ra)), FRONT, xr - .5, xf + .4) ^ prism(cross(f.bent(f.along, f.rl)), SIDE, -w, w) ^ high
    b.add(D_shine(solid("BED", "body", outer - f.body(), 32), f.lines() if near else ()))
    if near:
        rub = [(xr + .06 * k, z0 - .5), (xf - .10 * k, z0 - .5), (xf - .10 * k, z1 - .30 * k), (xr + .36 * k, z1 - .30 * k)]
        in_ = f.lines()[2:]                                           # (its face lies 4 mm inside the sheets' own)
        b.add(shine(solid("BED LINING", "worn", (f.body() - f.body(.004)) ^ prism(cross(rub), SIDE, -w, w), 32), *((f.in_(P, .004), F) for P, F in in_)))
    # ---- the box round the rim: along both sides, across the front; a stiff edge up the tail's ends
    ri, zr = .143 * k, z1 - .085 * k
    for s in BOTH:
        b.add(X.slab("BED RIM", "body", [(xf - .06 * k, zr), (xf - .06 * k, z1 + .004), (xr + .345 * k, z1 + .004), (xr + .378 * k, zr)], SIDE, *sorted((s * (w - ri), s * (w - .004))), pick(.010, .005, 0), seg=pick(2, 1, 1)))
        if near:
            e = lambda z: xr + .336 * k - .412 * (z1 - z) - .004       # noqa: E731    the tail's sloping end
            zz = f.zb - .08 * k
            o = [(e(z1), z1 - .001), (e(z1) + .13 * k, z1 - .001), (e(zz) + .11 * k, zz), (e(zz), zz)]
            b.add(X.slab("BED RIM", "body", o, SIDE, *sorted((s * (w - .10 * k), s * (w + .012))), pick(.006, 0, 0), seg=1))
    b.add(rbox("BED RIM", "body", (.10 * k, 2 * w - .20 * k, .085 * k), (xf - .075 * k, 0, z1 - .040 * k), .010 if K.close() else 0, 1))
    # ---- the guard: it leans forward over the cab's back, its middle further than its sides, a roll along its upper edge
    g, z2 = .28 * k, f.zg
    face = [(xf - .165 * k, z1 - .004), (xf + .002, z1 - .004), (xf + g, z2 - .070 * k), (xf + g, z2), (xf + .025 * k, z2 - .040 * k), (xf - .010 * k, z2 - .115 * k), (xf - .122 * k, z2 - .120 * k)]
    wide = lambda d: [(xf - 1, -w * .83 + d), (xf - .04 * k, -w * .792 + d), (xf + g + .003 - d, -w * .465 + d * .5), (xf + g + .003 - d, w * .465 - d * .5), (xf - .04 * k, w * .792 - d), (xf - 1, w * .83 - d)]      # noqa: E731
    G = prism(cross(face), SIDE, -w, w) ^ prism(cross(wide(0)), TOP, z1 - 1, z2 + 1)
    if near:
        t = .016 * k
        G = G - (prism(cross([(xf - 1, z1 - 1), (xf - t, z1 - 1), (xf - t, z1), (xf + g - t, z2 - .070 * k), (xf + g - t, z2 - .045 * k), (xf + .02 * k, z2 - .075 * k), (xf - .02 * k, z2 - .150 * k), (xf - 1, z2 - .150 * k)]), SIDE, -w, w) ^ prism(cross(wide(t)), TOP, z1 - 2, z2 + 1))
    b.add(solid("CAB GUARD", "body", G, 25))
    if near:
        for s in BOTH:                                                # its ribs, and the machine's name on a dark field on the band
            for y in ((.36, .72) if K.close() else (.5,)):
                y *= s * w * .62
                b.add(X.slab("CAB GUARD", "body", [(xf - .10 * k, z1 - .005), (xf - .012, z1 - .005), (xf + g * .80, z2 - .125 * k), (xf + .02 * k, z2 - .160 * k), (xf - .06 * k, z2 - .22 * k)], SIDE, y - .007 * k, y + .007 * k, 0))
            x1, za, zc = xf - .13 * k, f.zb + .085 * k, z1 - .055 * k
            o = [(x1 - 1.16 * k, za), (x1 - .075 * k, za), (x1, zc), (x1 - 1.36 * k, zc)]
            y = lambda z: w - .022 * k + .022 * k * (z - f.zb) / (z1 + .4 - f.zb)      # noqa: E731    how the band leans
            lean = math.atan2(y(zc) - y(za), zc - za)
            R = np.array([[1.0, 0, 0], [0, math.cos(lean), s * math.sin(lean)], [0, -s * math.sin(lean), math.cos(lean)]])
            q = [X.slab("PANEL", "gloss", [(a, c - za) for a, c in rounded(o, .02, pick(3, 1, 1))], SIDE, *sorted((-s * .002, s * .003)), 0)]
            if v.count:
                for p in X.badge(f"FR {v.count}", x1 - 1.10 * k, x1 - .16 * k, .055 * k, zc - za - .055 * k, s * .0032, s):
                    p.mat = "white"
                    q.append(p)
            b.add(*[p.moved(R, (0, s * (y(za) + .0005), za)) for p in q])
            b.add(*few([rbox("REFLECTOR", "lens_amber", (.12, .006, .05), (x, s * (y(f.zb + .06) + .003), f.zb + .06), 0, 0) for x in (xf - 2.6 * k, xf - 4.4 * k)]))
    b.boxes = [((xf - xr - .4, 2 * w, z1 - f.zb), ((xf + xr) / 2 + .1, 0, (z1 + f.zb) / 2)), ((xf - f.xk - .3, 2 * f.fl + .6 * k, f.zb - z0), ((xf + f.xk) / 2 - .1, 0, (f.zb + z0) / 2))]
    return b.done()


def D_shine(p, lines):
    return shine(p, *lines) if lines else p


@drawn
def ribs(v):
    """What stands on the sheets outside: two beams under the floor, the plates of the hinge, the ears of the cylinders under the band, the rubber sheets' bar."""
    b, f, near = Bench(v), Bed(v), X.near()
    k, xf, xr, z0, w = f.k, f.xf, f.xr, f.z0, f.w
    yf, (ex, ey, ez) = RAIL * k, f.eye
    slope = lambda z: float(np.interp(z, f.across[:4, 1], f.across[:4, 0]))      # noqa: E731    half the body's width at a height
    for s in BOTH:
        b.add(X.slab("BED BEAM", "body", [(f.xk + .2 * k, z0 - .035 * k), (xf - .30 * k, z0 - .035 * k), (xf - .30 * k, z0 + .02 * k), (f.xk + .2 * k, z0 + .02 * k)], SIDE, s * yf - .05 * k, s * yf + .05 * k, 0))
        for q in BOTH:
            y = s * yf + q * .105 * k
            rise = (f.lip - z0) / (f.xk - xr)
            at = lambda x: z0 + max(f.xk - x, 0) * rise + .02 * k      # noqa: E731
            b.add(X.slab("TIP EAR", "body", rounded([(-.070 * k, -.09 * k), (.105 * k, -.09 * k), (.42 * k, at(.42 * k)), (-.44 * k, at(-.44 * k)), (-.42 * k, .245 * k), (-.145 * k, .135 * k), (-.070 * k, .0)], [.065 * k, .095 * k, .0, .0, .03 * k, .04 * k, .02], pick(7, 3, 1)), SIDE, y - .018 * k, y + .018 * k, pick(.004, 0, 0), seg=1))
        # the ear of the cylinder: two plates out of the slope, a box over them against the band
        for q in BOTH:
            y = ey + q * .100 * k
            o = rounded([(ex - .085 * k, ez - .085 * k), (ex + .085 * k, ez - .085 * k), (ex + .19 * k, f.zb - .02 * k), (ex - .19 * k, f.zb - .02 * k)], [.08 * k, .08 * k, 0, 0], pick(7, 3, 1))
            if not near and y > ey:                                   # (traffic sees one)
                continue
            b.add(X.slab("CYLINDER EAR", "body", o, SIDE, *sorted((s * (y - .013 * k), s * (y + .013 * k))), pick(.004, 0, 0), seg=1))
        y0 = slope(f.zb - .075 * k) - .03 * k
        b.add(X.slab("CYLINDER EAR", "body", [(ex - .24 * k, f.zb - .055 * k), (ex + .24 * k, f.zb - .055 * k), (ex + .20 * k, f.zb + .004), (ex - .20 * k, f.zb + .004)], SIDE, *sorted((s * y0, s * (ey + .113 * k))), pick(.005, 0, 0), seg=1))
        b.add(*X.flat([] if not near else [X.pin("TIP PIN", (0, s * yf, 0), .150 * k, .055 * k, s, 60, side=(s,)), X.pin("CYLINDER PIN", (ex, s * ey, ez), .128 * k, .042 * k, s, -90, side=(s,))]))
        if near:                                                      # an eye to lift it by, the lamp's plate at the tail
            b.add(X.slab("LIFTING EYE", "body", rounded([(ex - 1.35 * k - .07 * k, f.zb + .01), (ex - 1.35 * k + .07 * k, f.zb + .01), (ex - 1.35 * k + .07 * k, f.zb + .15 * k), (ex - 1.35 * k - .07 * k, f.zb + .15 * k)], .05 * k, pick(6, 2, 1)), SIDE, *sorted((s * (w - .03 * k), s * (w + .008 * k))), pick(.005, 0, 0), seg=1, holes=[K.circle(ex - 1.35 * k, f.zb + .085 * k, .034 * k, 20)] if K.close() else ()))
    rise = (f.lip - z0) / (f.xk - xr)
    under = lambda x: z0 + max(f.xk - x, 0) * rise + .012              # noqa: E731
    for s in BOTH if near else ():                                    # plates under the tail behind the frame
        o = [(-.10 * k, .100 * k), (-.150 * k, .125 * k), (-.44 * k, .245 * k), (-.62 * k, .262 * k), (-.70 * k, .235 * k), (-.77 * k, .265 * k), (-.80 * k, under(-.80 * k)), (-.10 * k, under(-.10 * k))]
        b.add(X.slab("TAIL PLATE", "body", K._ccw(np.array(o)), SIDE, s * .60 * k - .012, s * .60 * k + .012, 0))
    if near:
        for x in np.linspace(xf - .55 * k, f.xk + .35 * k, 4):        # plates across under the floor
            b.add(X.slab("BED RIB", "body", [(-.50 * k, z0 + .01), (-.47 * k, z0 - .030 * k), (.47 * k, z0 - .030 * k), (.50 * k, z0 + .01)], FRONT, x - .012 * k, x + .012 * k, 0))
        b.add(rbox("BED RIB", "body", (.12 * k, .90 * k, .10 * k), (xr + .30 * k, 0, f.lip - .28 * k * (f.lip - z0) / (f.xk - xr) + .025 * k), 0, 0))
    return b.done()


SIZED = ("sizes", "r", "count")
MODULES = (
    Arm("dumper_bed", "Tipping body", None, asks=("arm", "arm_wide", "klass", "width", "tyre_r", "tyre_w", "waist", "rear", "top", "n"), rig=rig, moves=(Move("tip", "Body tipped", 0.0, 74.0, "°", 1.0),), head=""),
    Shape("dumper_bed", "Dumper's body", bed, asks=SIZED), Shape("dumper_ribs", "The body's hinges and eyes", ribs, asks=SIZED))
