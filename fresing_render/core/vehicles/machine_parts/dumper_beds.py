"""The big dumper's tipping body (task 0891f): sloping sides that widen over the tyres, a tail that rises, ribs outside, a guard over the cab's back; two
cylinders with one stage push it up about the hinge at the frame's end, and two more at the waist steer.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, cross, m3, prism, rbox, solid
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape, hose
from .dumper_bodies import RAIL, foot, steer_z

TIPS = {"25": 74.0, "29": 70.0, "39": 70.0}


def rig(v, base) -> Rig:
    k = v.tyre_r / .81
    x, _y, z = v.arm
    fx, fy, fz = foot(v, k)
    eye = (x + 1.22 * k, fy, z + .055 * k)
    xf, w = v.waist - .42 * k, v.width / 2                            # the body's front, half its width
    zb = z + .07 * k + .108 * k
    sizes = tuple(round(q, 4) for q in (xf - x, v.rear - x, zb - z, 2.70 * k ** .8 - z, w, w - v.tyre_w - .055 * k, 2 * v.tyre_r + .09 * k - z, v.top - .33 - z, eye[0] - x, eye[1], eye[2] - z))
    nodes = [Node("bed", "Tipping body", base, (x, 0.0, z), "y", lambda p, at: p["tip"])]
    puts = [Put(i, {"sizes": sizes, "r": round(k, 4), "wide": round(v.width, 3)}, "bed", (x, 0.0, z), "arm") for i in ("dumper_bed", "dumper_ribs")]
    rams, lines = [], []
    xh, yf = v.waist, min(.42 * k, w - v.tyre_w - .14)
    zs = steer_z(k)
    for q, t in ((1, "left"), (-1, "right")):
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (fx, q * fy, fz)), ("bed", (eye[0], q * eye[1], eye[2])), .088 * k))
        rams.append(Ram(f"steer_{t}", f"Steering cylinder, {t}", (base, (xh - .30 * k - .16 * k - .16 * k, q * (RAIL + .150) * k, zs)), ("body", (xh + .37 * k, q * (yf + .10 * k), zs)), .050 * k, (0.0, 0.0, 1.0)))
    for i in range(3):
        y = (.10 - .10 * i) * k
        lines.append(hose(f"waist_hose_{i + 1}", "Hose over the hinge", base, (base, (xh - .55 * k, y, 1.246 * k)), (1, 0, .4), ("body", (xh + .235 * k, y, 1.36 * k)), (-1, 0, .5), .016 * k, 1.10))
    top = next((TIPS[i] for i in (v.klass,) if i in TIPS), 70.0)
    corners = [("bed", (a, s * w, b)) for s in BOTH for a, b in ((v.rear, zb + .52 * k), (v.rear, z + sizes[3] - .36 * k), (xf, z + sizes[3]), (xf, v.top - .20))]     # its lip, its front, the guard: what is highest, tipped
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
    """Its two outlines: across (y, z) and along (x, z), the hinge at 0. ``sizes`` = front, back, the floor's underside, the sides' top, half the width, half the
    width between the tyres, the tyres' top, the guard's top, the cylinder's eye."""
    def __init__(self, v):
        k = self.k = v.r
        self.xf, self.xr, self.z0, self.z1, self.w, wi, zt, self.zg, *self.eye = v.sizes
        self.t, self.zt = .030 * k, zt                                # the plates, as thick as one sees them at the rims
        w_ = self.w_ = self.w - .075 * k                              # the sheet; the ribs and the rim stand outside it
        z0, z1, xf, xr = self.z0, self.z1, self.xf, self.xr
        fl = self.fl = min(wi, w_) - .05 * k                          # half the floor
        zs = self.zs = zt + .36 * k                                   # over the tyre it goes out to here
        half = [(wi, z0), (wi, zt - .02 * k), (w_ - .07 * k, zs), (w_, z1 + .4)]
        r = [.13 * k, .20 * k, .22 * k, .02]
        self.across, self.ra = np.array(half + [(-y, z) for y, z in half[::-1]]), np.array(r + r[::-1])
        self.xk = -.10 * k                                            # behind the hinge the floor rises
        za, self.zc = z0 + .50 * k, z1 - .36 * k                      # the lip's height, the sides' height there
        lean = .20 * k                                                # the front wall leans forward
        self.along = np.array([(self.xk, z0), (xf - lean - .03 * k, z0), (xf, z1), (xr + 1.7 * k, z1), (xr, self.zc), (xr, za)])
        self.rl = np.array([.8, .24, .0, .8, .02, .02]) * k
        t, up = self.t, (za - z0) / (self.xk - xr)
        self.inside = np.array([(self.xk, z0 + t), (xf - lean - .03 * k - t, z0 + t), (xf - t, z1 + 1), (xr - 1, z1 + 1), (xr - 1, za + t + up)])
        self.ri = np.array([.8, .24, 0, 0, 0]) * k

    def bent(self, P, r):                                            # (near: few steps, the shine makes them round)
        return X.less(rounded(P, r, 12), .003) if K.close() else K.rounded(P, r, 9) if X.near() else np.asarray(P, float)

    def lines(self) -> tuple:
        """The lines its sheets are bent to, fine enough for the shine: outside, inside, the lining's face."""
        o, a, i = (rounded(P, r, 40) for P, r in ((self.across, self.ra), (self.along, self.rl), (self.inside, self.ri)))
        return (o, FRONT), (a, SIDE), (self.in_(o, self.t), FRONT), (i, SIDE)

    def body(self, less=0.0):
        """The room inside the sheets, ``less`` smaller all round."""
        return prism(cross(self.in_(self.bent(self.across, self.ra), self.t + less)), FRONT, self.xr - 1, self.xf + .1) ^ prism(cross(self.in_(self.bent(self.inside, self.ri), less) if less else self.bent(self.inside, self.ri)), SIDE, -self.w, self.w)

    @staticmethod
    def in_(o, d):
        return K._ccw(np.asarray(max(cross(o).offset(-d, m3.JoinType.Miter, 4.0).to_polygons(), key=lambda p: abs(cross(p).area()))))


@drawn
def bed(v):
    """The sheets, bright inside where the load rubs, the box round the rim, the guard over the cab."""
    b, f, near = Bench(v), Bed(v), X.near()
    k, xf, xr, z0, z1, w = f.k, f.xf, f.xr, f.z0, f.z1, f.w
    outer = prism(cross(f.bent(f.across, f.ra)), FRONT, xr - .5, xf + .1) ^ prism(cross(f.bent(f.along, f.rl)), SIDE, -w, w)
    b.add(shine(solid("BED", "body", outer - f.body(), 32), *f.lines()) if near else solid("BED", "body", outer - f.body(), 32))
    if near:
        rub = [(xr + .02, z0 - .5), (xf - .02, z0 - .5), (xf - .02, z1 - .26 * k), (xr + 1.7 * k, z1 - .30 * k), (xr + .02, f.zc - .12 * k)]
        in_ = f.lines()[2:]                                           # (its face lies 4 mm inside the sheets' own)
        b.add(shine(solid("BED LINING", "worn", (f.body() - f.body(.004)) ^ prism(cross(rub), SIDE, -w, w), 32), *((f.in_(P, .004), F) for P, F in in_)))
    q, w_ = .085 * k, f.w_
    top = np.array([(xf, z1), (xr + 1.7 * k, z1), (xr + .01, f.zc)])
    band = np.concatenate([top + [0, .02 * k], (top - [0, q])[::-1]])
    for s in BOTH:
        b.add(X.slab("BED RIM", "body", rounded(band, [0, .5 * k, 0, 0, .5 * k, 0], pick(8, 2, 1)) if near else band, SIDE, *sorted((s * (w_ - .035 * k), s * w)), pick(.012, .006, 0), seg=pick(2, 1, 1)))
    b.add(rbox("BED RIM", "body", (.10 * k, 2 * w - .01, q + .012 * k), (xf - .04 * k, 0, z1 - q / 2 + .004 * k), .012 if K.close() else 0, 1))
    # ---- the guard: it leans forward over the cab's back, posts behind it
    gw, a, h = w * .74, .32, f.zg - z1
    R = np.stack([(0, 1.0, 0), (math.sin(a), 0, math.cos(a)), (math.cos(a), 0, -math.sin(a))], 1)
    b.add(X.slab("CAB GUARD", "body", rounded([(-gw, -.02), (gw, -.02), (gw - .12 * k, h), (-gw + .12 * k, h)], [.0, .0, .16 * k, .16 * k], pick(8, 3, 1)), K.FLAT, -.012 * k, .012 * k, pick(.004, 0, 0), seg=1).moved(R, (xf - .02 * k, 0, z1)))
    if near:
        lean = np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
        b.add(*(X.slab("CAB GUARD", "body", [(-.010 * k, -.01), (-.14 * k, -.01), (-.045 * k, h * .92), (-.010 * k, h * .92)], SIDE, y - .010 * k, y + .010 * k, 0).moved(lean, (xf - .02 * k, 0, z1)) for y in np.linspace(-gw * .82, gw * .82, pick(6, 4, 2))))
        b.add(*few([rbox("REFLECTOR", "lens_amber", (.12, .006, .05), (x, s * (w + .003), z1 - .035 * k), 0, 0) for s in BOTH for x in (xf - .9 * k, xf - 3.0 * k)], [X.slab("REFLECTOR", "lens_red", rounded([(s * (w_ - .16 * k) - .05, f.zc - .30 * k), (s * (w_ - .16 * k) + .05, f.zc - .30 * k), (s * (w_ - .16 * k) + .05, f.zc - .20 * k), (s * (w_ - .16 * k) - .05, f.zc - .20 * k)], .01, 2), FRONT, xr - .006, xr + .02, .002) for s in ()]))
    b.boxes = [((xf - xr - .5, 2 * w, z1 - f.zt), ((xf + xr) / 2, 0, (z1 + f.zt) / 2)), ((xf - f.xk - .3, 2 * f.fl, f.zt - z0), ((xf + f.xk) / 2, 0, (f.zt + z0) / 2))]
    return b.done()


@drawn
def ribs(v):
    """What stands outside the sheets: ribs up the sides, a belt along them, two beams under the floor, the plates of the hinge and of the cylinders."""
    b, f, near = Bench(v), Bed(v), X.near()
    k, xf, xr, z0, z1, w = f.k, f.xf, f.xr, f.z0, f.z1, f.w
    if near:
        o = f.bent(f.across, f.ra) if K.close() else f.across
        big = f.in_(o, -.065 * k)
        ring = (cross(big) - cross(f.in_(o, .004))) ^ m3.CrossSection([[(-w, f.zt + .03 * k), (w, f.zt + .03 * k), (w, z1 - .04), (-w, z1 - .04)]])
        ring = ring.simplify(pick(.0008, .006, .02))
        hx = .038 * k
        for x in np.linspace(xf - .34 * k, xr + 1.25 * k, 7):
            b.add(solid("BED RIB", "body", prism(ring, FRONT, x - hx, x + hx), 30))
        b.add(solid("BED RIB", "body", prism(ring, FRONT, xr + .03, xr + .11 * k) ^ prism(cross([(xr - 1, -1), (xr + 1, -1), (xr + 1, f.zc - .05 * k), (xr - 1, f.zc - .05 * k)]), SIDE, -w, w), 30))
        for s in BOTH:                                                # a belt along the side where the slope meets the steep part
            b.add(X.slab("BED RIB", "body", [(xf - .10 * k, f.zs + .02 * k), (xf - .10 * k, f.zs + .10 * k), (xr + .10 * k, f.zs + .10 * k), (xr + .10 * k, f.zs + .02 * k)], SIDE, *sorted((s * (f.w_ - .09 * k), s * (f.w_ + .035 * k))), pick(.006, 0, 0), seg=1))
    yf, (ex, ey, ez) = RAIL * k, f.eye
    for s in BOTH:
        b.add(X.slab("BED BEAM", "body", [(.16 * k, z0 - .052 * k), (xf - .55 * k, z0 - .052 * k), (xf - .45 * k, z0 + .02 * k), (.16 * k, z0 + .02 * k)], SIDE, s * yf - .05 * k, s * yf + .05 * k, 0))
        for q in BOTH:
            y = s * yf + q * .105 * k
            b.add(X.slab("TIP EAR", "body", rounded([(-.11 * k, -.11 * k), (.11 * k, -.11 * k), (.36 * k, z0 + .02 * k), (-.24 * k, z0 + .02 * k)], [.105 * k, .105 * k, .0, .0], pick(7, 3, 1)), SIDE, y - .018 * k, y + .018 * k, pick(.004, 0, 0), seg=1))
            y = s * ey + q * .115 * k
            b.add(X.slab("CYLINDER EAR", "body", rounded([(ex - .10 * k, ez - .10 * k), (ex + .10 * k, ez - .10 * k), (ex + .20 * k, z0 + .02 * k), (ex - .20 * k, z0 + .02 * k)], [.09 * k, .09 * k, .0, .0], pick(7, 3, 1)), SIDE, y - .014 * k, y + .014 * k, pick(.004, 0, 0), seg=1))
        b.add(*X.flat([] if not near else [X.pin("TIP PIN", (0, s * yf, 0), .150 * k, .055 * k, s, 60, side=(s,)), X.pin("CYLINDER PIN", (ex, s * ey, ez), .150 * k, .042 * k, s, -90, side=(s,))]))
    if near:
        for x in np.linspace(xf - .8 * k, .55 * k, 5):                # plates across under the floor
            b.add(X.slab("BED RIB", "body", [(-.50 * k, z0 + .01), (-.47 * k, z0 - .045 * k), (.47 * k, z0 - .045 * k), (.50 * k, z0 + .01)], FRONT, x - .012 * k, x + .012 * k, 0))
    return b.done()


SIZED = ("sizes", "r", "wide")
MODULES = (
    Arm("dumper_bed", "Tipping body", None, asks=("arm", "arm_wide", "klass", "width", "tyre_r", "tyre_w", "waist", "rear", "top"), rig=rig, moves=(Move("tip", "Body tipped", 0.0, 74.0, "°", 1.0),), head=""),
    Shape("dumper_bed", "Dumper's body", bed, asks=SIZED), Shape("dumper_ribs", "The body's ribs and eyes", ribs, asks=SIZED))
