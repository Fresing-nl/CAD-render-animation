"""The small dumpers' tubs (task 0891f, round 2): one that tips over the front end, one that turns on a ring first, one that a pair of arms lifts high first.

A tub = the room its three outlines leave – from the side, across, from above – bent out of sheets with sharp folds, a flange round its rim. The outlines are
read off the drawings of a 6-tonner that turns and of a 1.5-tonner that tips high (tasks/0891/REF-dumpers.md); a size stretches them to its own wheels.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, solid
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape, hose
from .dumper_beds import shine

# From the side (x from the front axle, z over the ground), across (half its width, z), from above (x, half its width); the tyre's top, the rim's height, the front and
# the waist they were drawn with. Under its floor stand two sheets as deep as the drawing goes: between them lies the cylinder.
TURNING = {"along": [(-.955, 1.140), (-.175, 1.140), (.994, 1.699), (1.091, 1.791), (1.080, 1.914), (.101, 1.912), (-.710, 2.087), (-1.076, 2.088), (-1.222, 1.925), (-1.227, 1.792)], "round": [.07, .22, .02, .02, 0, 0, 0, 0, 0, .05],
           "across": [(.46, 1.140), (.66, 1.220), (1.000, 1.700), (1.050, 1.930)], "bends": [.05, .06, .06, 0], "plan": [(-1.23, .55), (-.86, 1.05), (.86, 1.05), (1.10, .90)], "skirt": 1.052, "tyre": 1.055, "rim": 1.912, "face": 1.091, "waist": -1.091}
FORWARD = {"along": [(-.960, .900), (-.420, .900), (1.020, 1.640), (1.125, 1.735), (1.115, 1.850), (.100, 1.812), (-.640, 1.960), (-1.010, 1.960), (-1.120, 1.850), (-1.130, 1.700)], "round": [.07, .30, .02, .02, 0, 0, 0, 0, 0, .05],
           "across": [(.48, .900), (.655, .990), (.655, 1.090), (1.060, 1.400), (1.110, 1.860)], "bends": [.05, .03, .05, .06, 0], "plan": [(-1.13, .62), (-.84, 1.11), (.90, 1.11), (1.13, .98)], "skirt": .800, "tyre": 1.055, "rim": 1.812, "face": 1.125, "waist": -1.091}
RAISED = {"along": [(-.186, .765), (-.070, .765), (.800, 1.140), (.830, 1.202), (.734, 1.332), (-.460, 1.338), (-.563, 1.378), (-.672, 1.488), (-.682, 1.440), (-.668, 1.227)], "round": [.06, .10, .01, .02, 0, 0, 0, 0, 0, .03],
          "across": [(.30, .765), (.48, .860), (.590, 1.130), (.612, 1.340)], "bends": [.04, .05, .05, 0], "plan": [(-.69, .42), (-.52, .612), (.66, .612), (.84, .52)], "skirt": .735, "tyre": .755, "rim": 1.335, "face": .830, "waist": -.750}
# Two on tracks: a deep box one walks behind (1.2 t), a wide shallow one (2.5 t); x from the track's front wheel.
WALKED = {"along": [(-.795, .551), (-.063, .551), (.300, .802), (.324, .822), (.166, 1.033), (-.400, 1.137), (-.700, 1.192), (-.960, 1.240), (-.987, 1.232), (-.975, 1.190)], "round": [.05, .10, .01, .01, 0, 0, 0, 0, 0, .03],
          "across": [(.265, .551), (.302, .600), (.345, .830), (.352, 1.250)], "bends": [.03, .04, .04, 0], "plan": [(-.99, .30), (-.93, .352), (.18, .352), (.33, .325)], "skirt": .530, "tyre": .450, "rim": 1.240, "face": .324, "waist": -.987, "badge": (-.36, .93, .105)}
TRAYED = {"along": [(-.843, .903), (-.068, .903), (.955, 1.361), (1.008, 1.395), (.887, 1.494), (-.377, 1.494), (-.478, 1.606), (-1.112, 1.606), (-1.144, 1.494), (-1.144, 1.413)], "round": [.06, .20, .02, .02, 0, 0, 0, 0, 0, .05],
          "across": [(.42, .903), (.52, .960), (.735, 1.370), (.766, 1.500)], "bends": [.05, .06, .06, 0], "plan": [(-1.15, .48), (-.86, .766), (.55, .766), (1.02, .66)], "skirt": .872, "tyre": .660, "rim": 1.494, "face": 1.008, "waist": -1.144, "badge": (-.42, 1.20, .150)}
FORMS = (FORWARD, TURNING, RAISED, WALKED, TRAYED)
PLAIN = (RAISED, WALKED, TRAYED)                                              # without ribs down their sides
#            the hinge, the cylinder's foot and its eye, all (x, z) as drawn
PINS = {0: ((.340, 1.075), (-.900, .770), (-.300, .835)), 1: ((.470, 1.345), (-.900, 1.055), (-.250, 1.085))}
RING = -.38                                                           # the turntable's middle, as drawn


class Fit:
    """A drawing stretched to a machine: ``x`` and ``z`` of a drawn place, ``w`` = a drawn half width."""
    def __init__(self, i, k, face, waist, tyre, rim, wide, narrow):
        self.f = FORMS[i]
        self.k, self.face, self.waist, self.tyre, self.rim, self.wide, self.narrow = k, face, waist, tyre, rim, wide, narrow

    def x(self, d):
        f = self.f
        return d * (self.face / f["face"] if d > 0 else self.waist / f["waist"])

    def z(self, d):
        f = self.f
        return self.tyre + (d - f["tyre"]) * ((self.rim - self.tyre) / (f["rim"] - f["tyre"]) if d > f["tyre"] else self.k)

    def w(self, d):
        f = self.f
        q = max(w for w, _z in f["across"])
        low = f["across"][1][0] if f is FORWARD else 0.0              # between the tyres
        if low and d <= low:
            return d / low * self.narrow
        return self.narrow + (d - low) / (q - low) * (self.wide - self.narrow) if low else d / q * self.wide

    def at(self, p):
        return self.x(p[0]), self.z(p[1])


def fit(i, v, k) -> Fit:
    n, W = dict(v.n), v.width / 2
    wide = (W - .02, W - .065 * k, W - .02)[i]
    up = .07 if i == 1 and W - v.tyre_w < .5 * k else 0.0             # narrow between its tyres: what turns goes over them
    return Fit(i, k, v.face, v.waist, 2 * v.tyre_r + up, n["tub"], wide, W - v.tyre_w - .055 * k)


class Tub:
    """``sizes`` = which form, its hinge (x, z), then what ``Fit`` asks. Its outlines, seen from the hinge."""
    def __init__(self, v):
        i, hx, hz, *more = v.sizes
        q = self.q = Fit(int(i), *more)
        f, k = q.f, q.k
        self.k, self.t = k, .016 * max(k, .75)
        self.along = np.array([(q.x(a) - hx, q.z(b) - hz) for a, b in f["along"]])
        self.rl = np.array(f["round"]) * k
        half = [(q.w(a), q.z(b) - hz) for a, b in f["across"]]
        (a, b), (c, d) = half[-2:]
        half[-1] = (c + (c - a) / (d - b) * .8, d + .8)               # drawn on past the rim: the side cuts it off
        self.half = half
        self.across, self.ra = np.array(half + [(-y, z) for y, z in half[::-1]]), np.array([*f["bends"], *f["bends"][::-1]]) * k
        P = [(q.x(a) - hx, q.w(b)) for a, b in f["plan"]]
        P[0], P[-1] = (P[0][0] - .02, P[0][1]), (P[-1][0] + .02, P[-1][1])
        self.plan, self.rp = np.array(P + [(a, -b) for a, b in P[::-1]]), np.array([.05, .10, .30, .04, .04, .30, .10, .05]) * k
        A = self.along
        self.z0, self.lip, self.back, self.top = A[0, 1], A[4], A[8], A[7, 1]
        t = self.t                                                    # inside: the same sheets, open at the top and over the lip
        n1 = np.array([-(A[2] - A[1])[1], (A[2] - A[1])[0]]) / np.linalg.norm(A[2] - A[1])
        d = (A[2] - A[1]) / np.linalg.norm(A[2] - A[1])
        p1 = A[1] + n1 * t
        s = (self.z0 + t - p1[1]) / d[1]
        far = p1 + d * ((A[3, 0] + .4 - p1[0]) / d[0])
        b = A[0] - A[9]
        bn = np.array([-b[1], b[0]]) / np.linalg.norm(b) * t
        bn = bn if bn[0] > 0 else -bn
        u = lambda z: A[9] + bn + b * ((z - A[9, 1] - bn[1]) / b[1])   # noqa: E731    the back sheet's inner side
        self.inside = np.array([u(self.z0 + t), p1 + d * s, far, (far[0], self.top + 1), (A[8, 0] + t, self.top + 1), (A[8, 0] + t, A[9, 1])])
        self.ri = np.array([.05, .20, 0, 0, 0, .05]) * k

    def bent(self, P, r):
        return X.less(rounded(P, r, 9), .002) if K.close() else K.rounded(P, r, 4) if X.near() else np.asarray(P, float)

    @staticmethod
    def in_(o, d):
        return K._ccw(np.asarray(max(cross(o).offset(-d, m3.JoinType.Miter, 4.0).to_polygons(), key=lambda p: abs(cross(p).area()))))

    def lines(self) -> tuple:
        o, a, p, i = (rounded(P, r, 40) for P, r in ((self.across, self.ra), (self.along, self.rl), (self.plan, self.rp), (self.inside, self.ri)))
        return (o, FRONT), (a, SIDE), (p, TOP), (self.in_(o, self.t), FRONT), (i, SIDE), (self.in_(p, self.t), TOP)

    def block(self, side, d=0.0):
        """What lies within the three outlines, ``d`` further in; ``side`` = the outline from the side."""
        o, p = self.bent(self.across, self.ra), self.bent(self.plan, self.rp)
        if d:
            o, p = self.in_(o, d), self.in_(p, d)
        return prism(cross(o), FRONT, -4, 4) ^ prism(cross(p), TOP, -3, 5) ^ prism(cross(side), SIDE, -3, 3)

    def room(self, less=0.0):
        a = self.bent(self.inside, self.ri)
        P = self.bent(self.plan, self.rp)
        long = np.array([(q[0] + (.5 if q[0] > self.along[3, 0] - .10 else 0), q[1]) for q in self.in_(P, self.t + less)])      # (its front stays open over the lip)
        return prism(cross(self.in_(self.bent(self.across, self.ra), self.t + less)), FRONT, -4, 4) ^ prism(cross(long), TOP, -3, 5) ^ prism(cross(self.in_(a, less) if less else a), SIDE, -3, 3)

    def width_at(self, z):
        return float(np.interp(z, [q[1] for q in self.half], [q[0] for q in self.half]))


@drawn
def tub(v):
    """Its sheets, the bright inside, the flange round the rim, the lip's cutting edge, the sheets under its floor."""
    b, f, near = Bench(v), Tub(v), X.near()
    k, A, t = f.k, f.along, f.t
    M = f.block(f.bent(A, f.rl)) - f.room()
    b.add(shine(solid("TUB", "body", M, 28), *(f.lines() if near else ())))
    # ---- the flange: a strip under the top line, standing proud all round but at the lip
    e, deep = .022 * k, .075 * k
    top = np.array([A[4] - [.02, 0], *A[5:9], A[8] - [.10, 0], A[8] - [.10, deep], *(np.array(A[5:9][::-1]) - [0, deep]), A[4] - [.02, deep]])
    band = prism(cross(K._ccw(top + [0, .004])), SIDE, -3, 3)
    ring = prism(cross(f.in_(f.across, -e)), FRONT, -4, 4) ^ prism(cross(f.in_(f.plan, -e)), TOP, -3, 5) ^ band
    if near:
        b.add(solid("TUB RIM", "body", ring - f.block([(-5, -5), (5, -5), (5, 5), (-5, 5)], .0015), 28))
    if near:
        cut = [A[0] - [.5, .5], A[3] + [-.03 * k, -1], A[3] - [.03 * k, .02], A[5] - [0, .10 * k], A[6] - [0, .12 * k], A[8] - [.4, .12 * k]]
        b.add(shine(solid("TUB LINING", "worn", (f.room() - f.room(.003)) ^ prism(cross(K._ccw(np.array(cut))), SIDE, -3, 3), 28), *((f.in_(P, .003), F) for P, F in f.lines()[3:])))
    wl = f.width_at(A[3, 1]) * .5 + .5 * float(np.interp(A[3, 0], f.plan[:4, 0], f.plan[:4, 1]))
    wl = min(wl, float(np.interp(A[3, 0], f.plan[:4, 0], f.plan[:4, 1])))
    n = (A[3] - A[2]) / np.linalg.norm(A[3] - A[2])
    m = np.array([n[1], -n[0]])                                       # out of the lip
    b.add(X.slab("TUB LIP", "worn", [A[2] - n * .05 * k, A[2] - n * .05 * k + m * .016 * k, A[3] + n * .01 + m * .016 * k, A[3] + n * .01], SIDE, -wl + .06 * k, wl - .06 * k, 0))
    # ---- under the floor and the slope: two sheets along, a rib down each side
    zs = f.q.z(f.q.f["skirt"]) - f.q.z(f.q.f["along"][0][1]) + f.z0
    ys = f.half[0][0] * .92
    d = (A[2] - A[1]) / np.linalg.norm(A[2] - A[1])
    P = [(A[0, 0], zs), (A[1, 0] + .02, zs), A[1] + d * .72 * np.linalg.norm(A[2] - A[1]), A[1] + d * .3 + [0, .007], (A[1, 0], f.z0 + .006), (A[0, 0] - .02 * k, f.z0 + .006)]
    if f.q.f is TURNING:                                              # deep under the slope as far as the lip
        h = v.sizes[1:3]
        P[2:4] = [np.array(f.q.at(q)) - h for q in ((.366, 1.270), (.898, 1.588), (.960, 1.678), (-.10, 1.172))]
    for s in BOTH if near else ():
        b.add(X.slab("TUB RIB", "body", K._ccw(np.array(P)), SIDE, s * ys - .009, s * ys + .009, 0))
        if near and f.q.f not in PLAIN:
            for u in (.26, .60):
                x = A[0, 0] + u * (A[2, 0] - A[0, 0])
                z = f.half[-2][1]
                y0, y1 = f.half[-3][0] if f.q.f is FORWARD else f.half[1][0], f.half[-2][0]
                za = f.half[-3][1] if f.q.f is FORWARD else f.half[1][1]
                R = [(s * (y0 + .02), za + .03 * k), (s * (y0 + .06 * k), za + .01 * k), (s * (y1 + .012), z - .07 * k), (s * (y1 - .01), z - .01)]
                under = prism(cross([(A[0, 0], f.z0), (A[1, 0], f.z0), A[2], (A[2, 0], 9), (A[0, 0] - 1, 9)]), SIDE, -3, 3)
                q = prism(cross(R), FRONT, x - .012 * k, x + .012 * k) ^ under
                if not q.is_empty():
                    b.add(solid("TUB RIB", "body", q, 30))
    if near and f.q.f not in PLAIN:                                  # two eyes to lift it by, on its back
        for s in BOTH:
            y = s * (float(np.interp(A[7, 0] + .04 * k, f.plan[:4, 0], f.plan[:4, 1])) - .012 * k)
            b.add(X.slab("LIFTING EYE", "body", rounded([(A[7, 0] - .01, A[7, 1] - .05 * k), (A[7, 0] + .10 * k, A[7, 1] - .05 * k), (A[7, 0] + .10 * k, A[7, 1] + .075 * k), (A[7, 0] - .01, A[7, 1] + .075 * k)], .04 * k, pick(5, 2, 1)), SIDE, y - .009, y + .009, pick(.003, 0, 0), seg=1, holes=[K.circle(A[7, 0] + .045 * k, A[7, 1] + .034 * k, .020 * k, 16)] if K.close() else ()))
    if near and f.q.f is WALKED:                                      # a loose sheet on its back that keeps the load off one's hands
        h = v.sizes[1:3]
        P = np.array([np.array(f.q.at(q)) - h for q in ((-.560, 1.140), (-1.033, 1.440), (-1.018, 1.448), (-.962, 1.200), (-.560, 1.128))])
        w = f.q.w(.352) - .003
        for s in BOTH:
            b.add(X.slab("TUB GUARD", "greypaint", K._ccw(P), SIDE, *sorted((s * (w - .010), s * (w - .014))), 0))
        b.add(X.slab("TUB GUARD", "greypaint", K._ccw(np.array([P[1], P[2], P[3], P[3] - [.012, 0]])), SIDE, -w + .012, w - .012, 0), tube("TUB GUARD", "greypaint", [(P[1][0] + .004, -w + .010, P[1][1]), (P[1][0] + .004, w - .010, P[1][1])], .007, pick(10, 5, 3)))
    if K.close() and v.count:
        z0, z1 = f.half[-2][1], f.q.z(f.q.f["rim"]) - v.sizes[2]
        y0, y1 = f.half[-2][0], f.width_at(z1)
        h, lean = min((z1 - z0) * .46, .15 * k), math.atan2(y1 - y0, z1 - z0)
        zc = z0 + (z1 - deep - z0) * .5 - h / 2
        xm = (A[1, 0] + A[5, 0]) / 2 + .05 * k
        if "badge" in f.q.f:                                          # (its middle and its height as drawn)
            x_, z_, h = f.q.f["badge"]
            (xm, zc), h = f.q.at((x_, z_)), h * k
            xm, zc = xm - v.sizes[1], zc - v.sizes[2] - h / 2
            i = next(i for i, q in enumerate(f.half) if q[1] > zc + h / 2)
            (y0, z0), (y1, z1) = f.half[i - 1], f.half[i]
            lean = math.atan2(y1 - y0, z1 - z0)
        for s in BOTH:
            q = [p.moved(t=(0, 0, 0)) for p in X.badge(f"FR {v.count / 10:g}", xm - .5 * k, xm + .5 * k, 0, h, 0, s, h)]
            R = np.array([[1.0, 0, 0], [0, math.cos(lean), s * math.sin(lean)], [0, -s * math.sin(lean), math.cos(lean)]])
            for p in q:
                p.mat = "blackpaint"
                b.add(p.moved(R, (0, s * (y0 + (zc - z0) * math.tan(lean) + .0010), zc)))
    b.boxes = [((A[3, 0] - A[8, 0] - .2 * k, 2 * f.half[-2][0], (f.top - f.half[-2][1]) * .7), ((A[3, 0] + A[8, 0]) / 2, 0, f.half[-2][1] + (f.top - f.half[-2][1]) * .4)), ((A[1, 0] - A[0, 0] + .3 * k, 2 * f.half[1][0], f.half[-2][1] - f.z0), ((A[0, 0] + A[1, 0]) / 2 + .1 * k, 0, (f.z0 + f.half[-2][1]) / 2))]
    return b.done()


def eye_plate(b, name, mat, at, r, foot, y, t):
    """A plate round the pin ``at`` (x, z) that widens to ``foot`` = [(x, z), (x, z)]."""
    x, z = at
    a = np.linspace(0, 2 * math.pi, pick(18, 9, 5), endpoint=False)
    o = K._ccw(m3.CrossSection.hull_points(np.concatenate([np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1), np.asarray(foot, float)])).to_polygons()[0])
    b.add(X.slab(name, mat, o, SIDE, y - t, y + t, pick(.003, 0, 0), seg=1))


@drawn
def feet(v):
    """What is welded under a tub: plates at its hinge, plates for the cylinder's eye. ``sizes`` = half the hinge's width, the cylinder's eye (x, y, z), how thick the
    cylinder is, then the four places where the plates meet the sheets above them: (x, z) twice for the hinge, twice for the eye."""
    b, k, near = Bench(v), v.r, X.near()
    half, ex, ey, ez, e, *f = v.sizes
    F = np.array(f).reshape(4, 2)
    for s in BOTH:
        for q in BOTH if near else (0,):
            eye_plate(b, "TIP EAR", "body", (0, 0), .052 * k, F[:2], s * half + q * .048 * k, .010 * k)
        if near:
            b.add(*X.flat(X.pin("TIP PIN", (0, s * half, 0), .078 * k, .026 * k, s, 60, side=(s,))))
    for q in BOTH if near else (0,):
        eye_plate(b, "CYLINDER EAR", "body", (ex, ez), .036 * k, F[2:], ey + q * (e * 1.35 + .012 * k), .008 * k)
    if near:
        b.add(*X.flat(X.pin("CYLINDER PIN", (ex, ey, ez), e * 1.35 + .040 * k, .020 * k, 1, -90, side=(1,))))
    return b.done()


@drawn
def stand(v):
    """What a tub stands on, seen from its hinge: two leaning plates with the hinge's eyes, the cylinder's foot; with ``count`` = 1 on a plate over a ring that
    turns. ``sizes`` = half the hinge's width, the foot (x, y, z), how thick the cylinder is, the plate's top, its front, its rear, the ring's x, the frame's top."""
    b, k, near = Bench(v), v.r, X.near()
    half, fx, fy, fz, e, zp, xa, xb, x0, zf, drop = v.sizes
    for s in BOTH:
        o = [(-.075 * k, .012 * k), (-.030 * k, .058 * k), (.040 * k, .045 * k), (.055 * k, -.020 * k), (.030 * k, -.10 * k), (xa + .16 * k, zp - drop), (xa - .02 * k, zp - drop), (xb if not v.count else xa - .20 * k, zp), (xa - .10 * k, zp + .035 * k)]
        b.add(X.slab("HINGE POST", "greypaint", rounded(o, [.02, .04 * k, .04 * k, .04 * k, .05, .02, .02, 0, .1], pick(6, 2, 1)) if near else o, SIDE, s * half - .030 * k, s * half + .030 * k, pick(.004, 0, 0), seg=1))
    for q in BOTH if near else (0,):
        eye_plate(b, "CYLINDER FOOT", "greypaint", (fx, fz), .036 * k, [(fx - .07 * k, zp), (fx + .07 * k, zp)], fy + q * (e * 1.35 + .012 * k), .009 * k)
    if near:
        b.add(*X.flat(X.pin("CYLINDER PIN", (fx, fy, fz), e * 1.35 + .036 * k, .020 * k, 1, 90, side=(1,))))
    wide = half + .05 * k
    o = [(xb, -wide), (xa, -wide), (xa, wide), (xb, wide)]
    b.add(X.slab("TURNTABLE" if v.count else "TUB SEAT", "greypaint", rounded(o, .05 * k, pick(6, 2, 1)) if near else o, TOP, zp - (.045 if v.count else .020) * k, zp + .002, pick(.004, 0, 0), seg=1))
    if v.count:
        h = zp - .045 * k - zf
        b.add(X.revolve("TURNING RING", "castiron", [(0, 0), (.235 * k, 0), (.235 * k, .32 * h), (.215 * k, .36 * h), (.215 * k, .44 * h), (.245 * k, .48 * h), (.245 * k, h), (0, h)], pick(48, 20, 7), "z", 40).moved(t=(x0, 0, zf)))
        b.add(*X.flat([X.screw((x0 + .225 * k * math.cos(a), .225 * k * math.sin(a), zf + .32 * h), (0, 0, 1), .014 * k, "castiron", washer=False) for a in np.radians(range(0, 360, 30))] if K.close() else []))
    return b.done()


def slope(f, x):
    """The height of a tub's underside at ``x``, both as drawn."""
    A = np.array(f["along"][:4])
    return float(np.interp(x, A[:, 0], A[:, 1]))


def common(v, base):
    k = v.tyre_r / .53
    ys, zs = min(.24 * k, v.width / 2 - v.tyre_w - .08 * k) + .075 * k, .62 * k      # the steering cylinder, on the left of the hinge
    rams = [Ram("steer", "Steering cylinder", ("body", (v.waist - .34 * k, ys, zs)), (base, (v.waist + .30 * k, ys, zs)), .030 * k, (0.0, 0.0, 1.0))]
    z = v.arm[2] - .10 * k
    lines = [hose(f"waist_hose_{i + 1}", "Hose over the hinge", "body", ("body", (v.waist - .22 * k, (.04 - .08 * i) * k, z + .016 * k)), (.8, 0, .6), (base, (v.waist + .30 * k, (.04 - .08 * i) * k, z)), (-.35, 0, .94), .011 * max(k, .8), 1.08) for i in range(2)]
    return k, rams, lines


R4 = lambda *q: tuple(round(float(a), 4) for a in q)                  # noqa: E731


def badge_of(v):
    """Ten times the tonnes: a shape asks whole numbers."""
    return round(10 * float(v.klass)) if str(v.klass).replace(".", "").isdigit() else 0


def rig(turns):
    def make(v, base) -> Rig:
        k, rams, lines = common(v, base)
        q = fit(int(turns), v, k)
        f, r = q.f, .046 * k
        pin, foot, eye = (q.at(p) for p in PINS[int(turns)])
        wi, zf = v.width / 2 - v.tyre_w, v.arm[2] - .10 * k
        half = min(.30 * k, wi - .16 * k)
        at = (pin[0], 0.0, pin[1])
        P = lambda a, y, z: (pin[0] + a, y, pin[1] + z)                # noqa: E731
        rel = lambda p: (p[0] - pin[0], p[1] - pin[1])                 # noqa: E731
        on, nodes = base, []
        x0 = q.x(RING)
        if turns:
            nodes.append(Node("turntable", "Turntable", base, (x0, 0.0, zf), "z", lambda p, at_: p["turn"]))
            on = "turntable"
            zp, xa, xb = q.z(1.030) - pin[1] - .02 * k, q.x(-.13) - pin[0], q.x(-.960) - pin[0]
        else:
            zp, xa, xb = zf + .015 * k - pin[1], q.x(.20) - pin[0], q.x(-.96) - pin[0]
        nodes.append(Node("tub", "Tub", on, at, "y", lambda p, at_: -p["tip"]))
        size = R4(int(turns), pin[0], pin[1], q.k, q.face, q.waist, q.tyre, q.rim, q.wide, q.narrow)
        U = lambda x: (q.x(x) - pin[0], q.z(slope(f, x)) - pin[1] + .007)      # noqa: E731    a place on the tub's underside
        px, ex = PINS[int(turns)][0][0], PINS[int(turns)][2][0]
        fe, ff = rel(eye), rel(foot)
        puts = [Put("site_stand", {"sizes": R4(half, ff[0], 0.0, ff[1], r, zp, xa, xb, x0 - pin[0], zf - pin[1], .14 * k if turns and wi > .5 * k else 0.0), "r": round(k, 4), "count": int(turns)}, on, at, "arm"), Put("site_tub", {"sizes": size, "r": round(k, 4), "count": badge_of(v)}, "tub", at, "arm"),
                Put("tub_feet", {"sizes": R4(half, fe[0], 0.0, fe[1], r, *U(px - .02), *U(px + .24), *U(ex - .13), *U(ex + .07)), "r": round(k, 4)}, "tub", at, "arm")]
        rams = [Ram("tip", "Tipping cylinder", (on, P(ff[0], 0.0, ff[1])), ("tub", P(fe[0], 0.0, fe[1])), r), *rams]
        A = Tub(Sizes(size, k))
        w = A.half[-2][0]
        edge = [(a, z) for a, z in A.along[4:9]]
        feels = [("tub", P(a, s * float(np.interp(a, A.plan[:4, 0], A.plan[:4, 1])), z)) for s in BOTH for (a0, z0), (a1, z1) in zip(edge[:-1], edge[1:]) for u in np.arange(8) / 8 for a, z in [(a0 + (a1 - a0) * u, z0 + (z1 - z0) * u)]]
        L = [(y0 + (y1 - y0) * u, z0 + (z1 - z0) * u) for (y0, z0), (y1, z1) in zip(A.half[:-1], A.half[1:]) for u in np.arange(8) / 8]      # its section, a point every few centimetres
        low = [(a, y, z) for a in np.linspace(A.along[0, 0], A.along[2, 0] - .1, 17) for y, z in L]
        feels += [("tub", P(a, s * min(y, float(np.interp(a, A.plan[:4, 0], A.plan[:4, 1]))), z)) for s in BOTH for a, y, z in low if z >= np.interp(a, A.along[:4, 0], A.along[:4, 1]) - .01]
        if turns:                                                     # the nose of its posts
            feels += [("turntable", P(.05 * k, s * (half + .03 * k), z * k)) for s in BOTH for z in (.03, -.10)]
        return Rig([TURN, TIP] if turns else [TIP], nodes, puts, rams, lines, None, [("tub", P(a, s * w * (1 if i else .8), z)) for s in BOTH for i, (a, z) in enumerate((edge[0], edge[1], edge[2], edge[3]))], feels if turns else [])
    return make


class Sizes:
    """What ``Tub`` reads of a shape's own ``v``."""
    def __init__(self, sizes, r):
        self.sizes, self.r = sizes, r


# ------------------------------------------------------------------------------------------------- up on two arms first
MAST, TOE, KNEE = (-.634, 1.112), (.392, .825), (-.120, .585)         # the arms' pin on the mast, the tub's hinge at their front, the bend under the tub
SHIFT = (.045, -.105)                                                 # the link that keeps the tub level lies this far from them
LIFTED = 60.0


@drawn
def mast(v):
    """Two posts behind the front wheels with the pins of the arms, the link and the lifting cylinders. ``sizes`` = half their distance, their foot below the pin, the link's pin
    (x, z), the lifting cylinder's (x, z), the frame's top."""
    b, k, near = Bench(v), v.r, X.near()
    half, low, lx, lz, cx, cz, zf = v.sizes
    for s in BOTH:
        o = [(-.055 * k, low), (-.065 * k, .02 * k), (-.03 * k, .065 * k), (.05 * k, .065 * k), (.075 * k, .0), (.075 * k, lz - .06 * k), (.13 * k, cz + .06 * k), (.13 * k, low)]
        b.add(X.slab("MAST", "greypaint", rounded(o, [.01, .03, .04 * k, .04 * k, .03, .03, .04, .02], pick(6, 2, 1)) if near else o, SIDE, *sorted((s * (half + .012 * k), s * (half + .050 * k))), pick(.004, 0, 0), seg=1))
        if near:
            b.add(*X.flat(X.pin("ARM PIN", (0, s * (half + .02 * k), 0), .055 * k, .024 * k, s, 60, side=(s,))), *X.flat(X.pin("CYLINDER PIN", (cx, s * (half - .03 * k), cz), .070 * k, .018 * k, s, 60, side=())))
    b.add(tube("MAST PIPE", "greypaint", [(-.02 * k, -half - .02 * k, -.13 * k), (-.02 * k, half + .02 * k, -.13 * k)], .032 * k, pick(18, 8, 4)), tube("LINK PIN", "castiron", [(lx, -half - .02 * k, lz), (lx, half + .02 * k, lz)], .020 * k, pick(14, 7, 4)),
          X.slab("MAST", "greypaint", [(-.055 * k, low), (.13 * k, low), (.13 * k, low + .018 * k), (-.030 * k, low + .018 * k), (-.030 * k, .02 * k + cz), (-.055 * k, .02 * k + cz)], SIDE, -half - .014 * k, half + .014 * k, 0))
    return b.done()


def bar(P, w) -> np.ndarray:
    """The outline of a bent bar of the width ``w`` along the corners ``P``, its ends round."""
    q = m3.CrossSection()
    a = np.linspace(0, 2 * math.pi, pick(20, 10, 6), endpoint=False)
    disc = [np.stack([x + w / 2 * np.cos(a), z + w / 2 * np.sin(a)], 1) for x, z in P]
    for c, d in zip(disc[:-1], disc[1:]):
        q = q + m3.CrossSection.hull_points(np.concatenate([c, d]))
    return K._ccw(np.asarray(max(q.simplify(.0004).to_polygons(), key=len)))


@drawn
def arms(v):
    """The two bent arms, a pipe between them, the lifting cylinder's eyes. ``sizes`` = half their distance, their knee (x, z), their front pin (x, z), the eye (x, z)."""
    b, k, near = Bench(v), v.r, X.near()
    half, kx, kz, tx, tz, cx, cz = v.sizes
    o = bar([(0, 0), (kx, kz), (tx, tz)], .085 * k)
    for s in BOTH:
        b.add(X.slab("ARM", "greypaint", o, SIDE, *sorted((s * (half - .040 * k), s * (half - .002 * k))), pick(.004, 0, 0), seg=1))
        if near:
            b.add(*X.flat(X.pin("CYLINDER PIN", (cx, s * (half - .06 * k), cz), .060 * k, .018 * k, s, 60, side=())))
    b.add(tube("ARM PIPE", "greypaint", [(kx, -half + .01, kz - .055 * k), (kx, half - .01, kz - .055 * k)], .028 * k, pick(18, 8, 4)))
    return b.done()


@drawn
def link(v):
    """The bent bar that keeps the tub level. ``sizes`` = its knee (x, z), its front pin (x, z)."""
    b, k = Bench(v), v.r
    kx, kz, tx, tz = v.sizes
    b.add(X.slab("LEVEL LINK", "blackpaint", bar([(0, 0), (kx, kz), (tx, tz)], .058 * k), SIDE, -.016 * k, .016 * k, pick(.004, 0, 0), seg=1))
    return b.done()


@drawn
def saddle(v):
    """What the tub is hinged on at the arms' front: two plates, the link's pin, the tipping cylinder's foot. ``sizes`` = half the arms' distance, the link's pin (x, z), the
    cylinder's foot (x, y, z), how thick it is."""
    b, k, near = Bench(v), v.r, X.near()
    half, lx, lz, fx, fy, fz, e = v.sizes
    y = half - .085 * k
    a = np.linspace(0, 2 * math.pi, pick(16, 8, 5), endpoint=False)
    o = K._ccw(m3.CrossSection.hull_points(np.concatenate([np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1) for x, z, r in ((0, 0, .045 * k), (lx, lz, .036 * k), (fx, fz, .034 * k))])).to_polygons()[0])
    for s in BOTH:
        b.add(X.slab("SADDLE", "greypaint", o, SIDE, s * y - .010 * k, s * y + .010 * k, pick(.003, 0, 0), seg=1))
    b.add(tube("TIP PIN", "castiron", [(0, -half, 0), (0, half, 0)], .024 * k, pick(16, 8, 4)), tube("LINK PIN", "castiron", [(lx, -y - .02 * k, lz), (lx, y + .02 * k, lz)], .018 * k, pick(14, 7, 4)), tube("CYLINDER PIN", "castiron", [(fx, -y - .02 * k, fz), (fx, y + .02 * k, fz)], .016 * k, pick(14, 7, 4)))
    return b.done()


@drawn
def lugs(v):
    """Under a tub that is lifted: the plates of its hinge and of the tipping cylinder's eye. ``sizes`` = as ``feet``."""
    b, k, near = Bench(v), v.r, X.near()
    half, ex, ey, ez, e, *f = v.sizes
    F = np.array(f).reshape(4, 2)
    y = half - .058 * k
    for s in BOTH:
        eye_plate(b, "TIP EAR", "body", (0, 0), .040 * k, F[:2], s * y, .008 * k)
    for q in BOTH if near else (0,):
        eye_plate(b, "CYLINDER EAR", "body", (ex, ez), .030 * k, F[2:], ey + q * (e * 1.35 + .012 * k), .007 * k)
    if near:
        b.add(*X.flat(X.pin("CYLINDER PIN", (ex, ey, ez), e * 1.35 + .032 * k, .016 * k, 1, -90, side=())))
    return b.done()


def high_rig(v, base) -> Rig:
    k, rams, lines = common(v, base)
    q = fit(2, v, v.tyre_r / .3775)
    c, f = q.k, q.f
    P0, C, N = (q.at(p) for p in (MAST, TOE, KNEE))
    d = (SHIFT[0] * c, SHIFT[1] * c)
    zf = v.arm[2] - .10 * k
    half = min(.27 * c, v.width / 2 - v.tyre_w - .055 * c)
    at0, at1, at2 = (P0[0], 0.0, P0[1]), (C[0], 0.0, C[1]), (P0[0] + d[0], 0.0, P0[1] + d[1])
    rel = lambda p, o: (p[0] - o[0], p[1] - o[1])                      # noqa: E731
    nodes = [Node("boom", "Lifting arms", base, at0, "y", lambda p, at_: p["lift"]), Node("level", "Levelling link", base, at2, "y", lambda p, at_: p["lift"]), Node("saddle", "Tub's saddle", "boom", at1, "y", lambda p, at_: -p["lift"]),
             Node("tub", "Tub", "saddle", at1, "y", lambda p, at_: -p["tip"])]
    size = R4(2, C[0], C[1], q.k, q.face, q.waist, q.tyre, q.rim, q.wide, q.narrow)
    U = lambda x: (q.x(x) - C[0], q.z(slope(f, x)) - C[1] + .006)      # noqa: E731
    foot, eye = rel(q.at((.270, .660)), C), rel(q.at((-.170, .700)), C)
    low, up = (-.610, .570), (-.420, .893)                            # the lifting cylinders, on the mast and on the arms
    L, E = rel(q.at(low), P0), rel(q.at(up), P0)
    r, e = .030 * c, .026 * c
    puts = [Put("site_mast", {"sizes": R4(half, zf - .002 - P0[1], *d, *L, zf - P0[1]), "r": round(c, 4)}, base, at0, "arm"), Put("site_arms", {"sizes": R4(half, *rel(N, P0), *rel(C, P0), *E), "r": round(c, 4)}, "boom", at0, "arm"),
            Put("site_link", {"sizes": R4(*rel((N[0], N[1] + .035 * c), at2[::2]), *rel(C, P0)), "r": round(c, 4)}, "level", at2, "arm"), Put("site_saddle", {"sizes": R4(half, *d, foot[0], 0.0, foot[1], e), "r": round(c, 4)}, "saddle", at1, "arm"),
            Put("site_tub", {"sizes": size, "r": round(c, 4), "count": badge_of(v)}, "tub", at1, "arm"),
            Put("tub_lugs", {"sizes": R4(half, eye[0], .070 * c, eye[1], e, *U(.32), *U(.56), *U(-.20), *U(-.09)), "r": round(c, 4)}, "tub", at1, "arm")]
    yc = half - .102 * c
    for s, t in ((1, "left"), (-1, "right")):
        rams.append(Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (P0[0] + L[0], s * yc, P0[1] + L[1])), ("boom", (P0[0] + E[0], s * yc, P0[1] + E[1])), r))
    rams.append(Ram("tip", "Tipping cylinder", ("saddle", (C[0] + foot[0], .070 * c, C[1] + foot[1])), ("tub", (C[0] + eye[0], .070 * c, C[1] + eye[1])), e))
    A = Tub(Sizes(size, c))
    w = A.half[-1][0]
    P = lambda a, y, z: (C[0] + a, y, C[1] + z)                        # noqa: E731
    return Rig([Move("lift", "Tub lifted", 0.0, LIFTED, "°", 1.0), TIP], nodes, puts, rams, lines, None, [("tub", P(a, s * q.wide * .9, z)) for s in BOTH for a, z in A.along[4:8]])


TIP, TURN = Move("tip", "Tub tipped", 0.0, 60.0, "°", 1.0), Move("turn", "Tub turned", -90.0, 90.0, "°", 1.0)
ASKS = ("arm", "face", "width", "tyre_r", "tyre_w", "waist", "n", "klass")
SIZED = ("sizes", "r", "count")
MODULES = (
    Arm("site_tub", "Tub tips forward", None, weight=5, asks=ASKS, rig=rig(False), moves=(TIP,), head=""), Arm("site_turntable", "Tub on a turntable", None, weight=3, asks=ASKS, rig=rig(True), moves=(TURN, TIP), head=""),
    Arm("site_high", "Tub goes up on two arms, then tips", None, weight=2, asks=ASKS, rig=high_rig, moves=(Move("lift", "Tub lifted", 0.0, LIFTED, "°", 1.0), TIP), head=""),
    Shape("site_tub", "Tub", tub, asks=SIZED), Shape("tub_feet", "The tub's eyes", feet, asks=("sizes", "r")), Shape("site_stand", "What the tub stands on", stand, asks=SIZED),
    Shape("site_mast", "Posts of the lifting arms", mast, asks=("sizes", "r")), Shape("site_arms", "Lifting arms", arms, asks=("sizes", "r")), Shape("site_link", "Levelling link", link, asks=("sizes", "r")),
    Shape("site_saddle", "Tub's saddle", saddle, asks=("sizes", "r")), Shape("tub_lugs", "The lifted tub's eyes", lugs, asks=("sizes", "r")))
