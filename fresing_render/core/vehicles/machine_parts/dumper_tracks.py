"""The rubber tracks of the dumpers (task 0891f, round 2): three real undercarriages, each a table of its wheels; the belt is the line drawn tight round them.

``GEAR`` = what was read off the drawings (tasks/0891/REF-dumpers.md): metres, x from the front wheel, z over the ground, radii to the outside of the belt's lugs.
A machine says which one (``gear``) and how long it is; the rest follows.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import SIDE, cross, m3, plate, rbox
from ._kit import Bench, Run

GEAR = (
    {"front": (0.0, .241, .130), "rear": (-.832, .278, .175), "low": (-.077, -.9525), "r": .126, "belt": .018, "lug": .022, "step": .058, "drive": "rear"},      # 1.2 t, low between its tracks
    {"front": (0.0, .349, .273), "rear": (-1.923, .349, .273), "low": (-.289, -1.622), "r": .150, "belt": .024, "lug": .034, "step": .080, "drive": "front"},      # 2.5 t
    {"front": (0.0, .660, .400), "rear": (-3.764, .605, .445), "low": (-.545, -3.215), "r": .301, "belt": .062, "lug": .058, "step": .125, "drive": "rear"},       # 10 t
)


def gear(v) -> tuple:
    """(its table, how much it is stretched)."""
    g = GEAR[int(dict(v.n)["gear"])]
    return g, v.wheelbase / -g["rear"][0]


def line(g, k, inside=0.0) -> np.ndarray:
    """The belt's line tight round its wheels, ``inside`` from the lugs' outside, turned as a ring."""
    n = pick(56, 30, 9)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c = [g["front"], g["rear"], *((x, g["r"], g["r"]) for x in g["low"])]
    P = np.concatenate([np.stack([x * k + (r * k - inside) * np.cos(a), z * k + (r * k - inside) * np.sin(a)], 1) for x, z, r in c])
    return K._ccw(np.asarray(m3.CrossSection.hull_points(P).simplify(pick(.0004, .001, .004)).to_polygons()[0]))


def along(P, m):
    """``m`` places at equal steps round a ring: where, and which way is out."""
    Q = np.vstack([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    for q in (np.arange(m) + .5) * d[-1] / m:
        i = min(int(np.searchsorted(d, q)) - 1, len(P) - 1)
        t = (Q[i + 1] - Q[i]) / max(d[i + 1] - d[i], 1e-9)
        o = np.array([t[1], -t[0]])                                   # the ring runs left round: out is on its right
        yield Q[i] + t * (q - d[i]), np.array([[o[1], 0, o[0]], [0, 1.0, 0], [-o[0], 0, o[1]]])


def long(P) -> float:
    return float(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1).sum())


def wheel(name, r, w, web, hub, mat="castiron", n=None):
    """A wheel lying along y: a rim ``w`` to each side, a thinner web, a hub."""
    e = .08 * r
    return X.revolve(name, mat, [(0, -hub), (.26 * r, -hub), (.30 * r, -web), (r - 2.4 * e, -web), (r - 1.8 * e, -w), (r - .5 * e, -w), (r, -w + e), (r, w - e), (r - .5 * e, w), (r - 1.8 * e, w), (r - 2.4 * e, web), (.30 * r, web), (.26 * r, hub), (0, hub)] if X.near() else [(0, -w), (r, -w), (r, w), (0, w)], n or pick(34, 14, 6), "y", 40)


def belt(b, g, k, y0, w):
    """The belt, its bars outside in two rows half a step apart, its guides inside."""
    t, lug = g["belt"] * k, g["lug"] * k
    out, in_ = line(g, k, lug), line(g, k, lug + t)
    b.add(plate("RUBBER TRACK", "rubber", out if X.near() else line(g, k), SIDE, y0 - w / 2 + .004, y0 + w / 2 - .004, 0, holes=[in_[::-1]] if X.near() else ()))
    if not X.near():
        return
    m = max(8, round(long(out) / (g["step"] * k * pick(1, 2, 2))))
    h = g["step"] * k
    if g is GEAR[2]:                                                  # the great one's bars run right across, a little arrow in the middle
        shape = np.array([(-.16 * h, -.48 * w), (-.02 * h, 0), (-.16 * h, .48 * w), (.16 * h, .48 * w), (.30 * h, 0), (.16 * h, -.48 * w)])
        q = X.slab("TRACK LUG", "rubber", K._ccw(shape), K.FLAT, -.004, lug, pick(.10 * h, 0, 0), seg=1)
        b.add(*(q.moved(R, (c[0], y0, c[1])) for c, R in along(out, m)))
        m = 0
    shape = np.array([(-.24 * h, -.30 * w), (.20 * h, -.30 * w), (.30 * h, .27 * w), (.30 * h, .30 * w), (-.14 * h, .30 * w)])
    for i, (c, R) in enumerate(along(out, 2 * m if K.close() else m) if m else ()):
        s = 1 if i % 2 else -1
        q = X.slab("TRACK LUG", "rubber", K._ccw(shape * [1, -s]), K.FLAT, -.004, lug, pick(.10 * h, 0, 0), seg=1)
        b.add(q.moved(R, (c[0], y0 + s * .195 * w, c[1])))
    if K.close():
        for c, R in along(in_, m or round(long(in_) / h)):
            b.add(rbox("TRACK GUIDE", "rubber", (.45 * h, .10 * w, .040 * k), (0, 0, -.016 * k), 0, 0).moved(R, (c[0], y0, c[1])))


def sprocket(b, x, z, r, y0, w, teeth):
    """The toothed ring that drives, the motor in it with its ring of screws."""
    a = np.linspace(0, 2 * math.pi, 4 * teeth, endpoint=False)
    rr = np.where(np.arange(4 * teeth) % 4 < 2, r, r * .88)
    b.add(X.slab("SPROCKET", "castiron", np.stack([x + rr * np.cos(a), z + rr * np.sin(a)], 1), SIDE, y0 - .045 * w, y0 + .045 * w, 0),
          X.revolve("TRACK MOTOR", "greypaint", [(0, -.40 * w), (r * .60, -.40 * w), (r * .60, .20 * w), (r * .74, .20 * w), (r * .74, .30 * w), (r * .66, .33 * w), (r * .60, .33 * w), (r * .57, .40 * w), (r * .50, .43 * w), (0, .43 * w)], pick(40, 16, 6), "y", 40).moved(t=(x, y0, z)))
    b.add(*few([X.screw((x + r * .67 * math.cos(u), y0 + .315 * w, z + r * .67 * math.sin(u)), (0, 1, 0), .055 * r) for u in np.arange(12) * math.pi / 6]))


def hull(circles, n=None) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, n or pick(24, 12, 6), endpoint=False)
    return K._ccw(np.asarray(m3.CrossSection.hull_points(np.concatenate([np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1) for x, z, r in circles])).simplify(pick(.0004, .002, .004)).to_polygons()[0]))


def cap(b, x, y, z, r):
    """A wheel's hub cap with its pin."""
    b.add(X.revolve("HUB CAP", "zinc", [(0, -.02), (r, -.02), (r, .004), (r * .7, .012), (0, .012)], pick(18, 8, 4), "y", 40).moved(t=(x, y, z)))


def small(b, g, k, y0, w):
    """One cast frame like a shield over the wheels, a rocker with two rollers let into its foot."""
    S = lambda x, z: (x * k, z * k)                                   # noqa: E731
    d = (g["belt"] + g["lug"]) * k + .002
    ro = g["r"] * k - d
    fx, fz, fr = (q * k for q in g["front"])
    b.add(wheel("IDLER", fr - d, .26 * w, .08 * w, .30 * w).moved(t=(fx, y0, fz)))
    for x in g["low"]:
        b.add(wheel("TRACK ROLLER", ro, .28 * w, .16 * w, .36 * w).moved(t=(x * k, y0, g["r"] * k)))
    rx, rz, rr = (q * k for q in g["rear"])
    sprocket(b, rx, rz, rr - d, y0, w * .84, 11)
    ya, yb = y0 + .36 * w, y0 + .44 * w
    P = [(.050, .285), (-.60, .392), (-.80, .420), (-.92, .385), (-1.000, .150), (-.955, .075), (-.86, .100), (-.70, .200), (-.475, .225), (-.25, .200), (-.16, .085), (-.05, .070), (.040, .180)]
    r = np.array([.04, .2, .10, .10, .06, .03, .06, .08, .2, .08, .05, .04, .10])
    hole = [S(*q) for q in ((-.50, .262), (-.665, .262), (-.665, .328), (-.50, .300))]
    o = np.array([S(*q) for q in P])
    b.add(X.slab("TRACK FRAME", "greypaint", rounded(o, r * k, pick(6, 2, 1)) if X.near() else o, SIDE, ya, yb, pick(.008, .004, 0), seg=pick(2, 1, 1), holes=[rounded(hole, .014 * k, 4)] if K.close() else ()))
    if not X.near():
        return
    b.add(rbox("TRACK FRAME", "greypaint", (.62 * k, .70 * w, .055 * k), (-.40 * k, y0, .285 * k), 0, 0))
    b.add(X.revolve("MOTOR COVER", "greypaint", [(0, 0), (.098 * k, 0), (.098 * k, .008), (.088 * k, .013), (0, .013)], pick(34, 14, 6), "y", 40).moved(t=(rx, yb - .002, rz)), *few([X.screw((rx + .080 * k * math.cos(u), yb + .009, rz + .080 * k * math.sin(u)), (0, 1, 0), .009 * k) for u in np.arange(8) * math.pi / 4]))
    cap(b, fx - .004, yb, fz - .020 * k, .017 * k)
    for x in g["low"]:
        cap(b, x * k + (.015 if x > -.5 else -.012) * k, yb, g["r"] * k, .020 * k)
        b.add(tube("ROLLER PIN", "castiron", [(x * k, y0 - .37 * w, g["r"] * k), (x * k, ya + .002, g["r"] * k)], .024 * k, pick(12, 6, 4)))
    mid, rm = (-.336, -.614), .080 * k
    zm = d + rm
    b.add(X.slab("ROLLER ROCKER", "greypaint", hull([(x * k, zm, .042 * k) for x in mid] + [(-.475 * k, zm + .035 * k, .05 * k)]), SIDE, ya + .018, yb + .006, pick(.005, 0, 0), seg=1))
    for x in mid:
        b.add(wheel("TRACK ROLLER", rm, .28 * w, .15 * w, .30 * w, n=pick(26, 12, 6)).moved(t=(x * k, y0, zm)))
        cap(b, x * k, yb + .006, zm, .020 * k)
        b.add(tube("ROLLER PIN", "castiron", [(x * k, y0 - .31 * w, zm), (x * k, ya + .020, zm)], .020 * k, pick(12, 6, 4)))
    cap(b, -.475 * k, yb + .006, zm + .045 * k, .014 * k)


def middle(b, g, k, y0, w):
    """A rail with two straight legs at its ends, two rockers between them, the fork of the idler behind."""
    d = (g["belt"] + g["lug"]) * k + .002
    ro = g["r"] * k - d
    (fx, fz, fr), (rx, rz, rr) = ([q * k for q in g[w_]] for w_ in ("front", "rear"))
    sprocket(b, fx, fz, fr - d, y0, w * .86, 13)
    b.add(wheel("IDLER", rr - d, .22 * w, .06 * w, .30 * w).moved(t=(rx, y0, rz)))
    x0, x1 = g["low"][1] * k - .09 * k, g["low"][0] * k + .09 * k
    b.add(X.pressed("TRACK FRAME", "greypaint", [(x0, .300 * k), (x1, .300 * k), (x1, .470 * k), (x0, .470 * k)], .03 * k, SIDE, y0 - .20 * w, y0 + .20 * w, .015 * k, pick(5, 2, 1), pick(3, 1, 1)))
    b.add(rbox("TRACK FRAME", "greypaint", (x1 - x0 - .06 * k, .50 * w, .030 * k), ((x0 + x1) / 2, y0, .470 * k), 0, 0))
    for x in g["low"]:
        for s in BOTH if X.near() else (1,):
            b.add(X.slab("TRACK LEG", "greypaint", rounded([(x * k - .045 * k, .110 * k), (x * k + .045 * k, .110 * k), (x * k + .045 * k, .480 * k), (x * k - .045 * k, .480 * k)], .025 * k, pick(5, 2, 1)), SIDE, *sorted((y0 + s * .30 * w, y0 + s * .36 * w)), pick(.004, 0, 0), seg=1))
            b.add(rbox("TRACK LEG", "greypaint", (.08 * k, .20 * w, .10 * k), (x * k, y0 + s * .24 * w, .40 * k), 0, 0))
        b.add(wheel("TRACK ROLLER", ro, .26 * w, .12 * w, .30 * w).moved(t=(x * k, y0, g["r"] * k)))
        if X.near():
            cap(b, x * k, y0 + .36 * w, g["r"] * k, .024 * k)
    if not X.near():
        return
    # the yoke that pushes the idler back, its spring in the rail
    for s in BOTH:
        b.add(X.slab("IDLER FORK", "zinc", rounded([(rx - .06 * k, rz - .055 * k), (x0 + .05 * k, rz - .055 * k), (x0 + .05 * k, rz + .055 * k), (rx - .06 * k, rz + .055 * k)], .035 * k, pick(5, 2, 1)), SIDE, *sorted((y0 + s * .295 * w, y0 + s * .335 * w)), pick(.004, 0, 0), seg=1), rbox("IDLER FORK", "greypaint", (.08 * k, .16 * w, .10 * k), (x0 + .06 * k, y0 + s * .235 * w, rz), 0, 0))
    b.add(tube("IDLER PIN", "castiron", [(rx, y0 - .34 * w, rz), (rx, y0 + .34 * w, rz)], .034 * k, pick(18, 8, 4)))
    rm = .088 * k
    zm = d + rm
    for c in (-.690, -1.212):
        b.add(X.slab("ROLLER ROCKER", "greypaint", hull([((c + q * .128) * k, zm, .038 * k) for q in BOTH] + [(c * k, zm + .135 * k, .05 * k)]), SIDE, y0 + .30 * w, y0 + .345 * w, pick(.004, 0, 0), seg=1))
        b.add(X.slab("ROLLER ROCKER", "greypaint", hull([((c + q * .128) * k, zm, .038 * k) for q in BOTH] + [(c * k, zm + .135 * k, .05 * k)]), SIDE, y0 - .345 * w, y0 - .30 * w, 0), tube("ROCKER PIN", "greypaint", [(c * k, y0 - .35 * w, zm + .135 * k), (c * k, y0 + .35 * w, zm + .135 * k)], .036 * k, pick(18, 8, 4)))
        for q in BOTH:
            b.add(wheel("TRACK ROLLER", rm, .26 * w, .12 * w, .31 * w, n=pick(26, 12, 6)).moved(t=((c + q * .128) * k, y0, zm)))
            cap(b, (c + q * .128) * k, y0 + .345 * w, zm, .020 * k)
    top = line(g, k, d)[:, 1].max()
    b.add(X.revolve("TRACK ROLLER", "castiron", [(0, -.18 * w), (.045 * k, -.18 * w), (.045 * k, .18 * w), (0, .18 * w)], pick(18, 9, 5), "y", 40).moved(t=(-.96 * k, y0, top - .047 * k)), rbox("ROLLER POST", "greypaint", (.05 * k, .06 * w, top - .047 * k - .47 * k + .01), (-.96 * k, y0 + .22 * w, (top + .423 * k) / 2), 0, 0), rbox("ROLLER POST", "greypaint", (.05 * k, .10 * w, .05 * k), (-.96 * k, y0 + .20 * w, top - .047 * k), 0, 0))


def great(b, g, k, y0, w):
    """A deep beam, four rockers of two rubber rollers hung under it, two rollers on top, a spoked idler on its sliding fork."""
    d = (g["belt"] + g["lug"]) * k + .002
    (fx, fz, fr), (rx, rz, rr) = ([q * k for q in g[w_]] for w_ in ("front", "rear"))
    near = X.near()
    r = fr - d
    b.add(wheel("IDLER", r, .15 * w, .03 * w, .20 * w))
    b.out[-1] = b.out[-1].moved(t=(fx, y0, fz))
    if K.close():
        b.add(*(X.revolve("IDLER HOLE", "dark", [(0, 0), (.15 * r, 0), (.15 * r, .003), (0, .003)], 20, "y", 40).moved(t=(fx + .60 * r * math.cos(a), y0 + .03 * w, fz + .60 * r * math.sin(a))) for a in np.arange(8) * math.pi / 4 + .39))
    sprocket(b, rx, rz, rr - d, y0, w * .80, 17)
    q = lambda *P: [(x * k, z * k) for x, z in P]                     # noqa: E731
    b.add(X.slab("TRACK FRAME", "greypaint", q((-3.242, .538), (-.552, .538), (-.552, .800), (-.60, .870), (-3.20, .870), (-3.242, .800)), SIDE, y0 - .24 * w, y0 + .24 * w, pick(.012 * k, 0, 0), seg=1))
    if near:
        b.add(X.slab("TRACK FRAME", "greypaint", q((-3.24, .775), (-.56, .775), (-.56, .800), (-3.24, .800)), SIDE, y0 + .24 * w - .004, y0 + .27 * w, 0))
    b.add(rbox("IDLER FORK", "greypaint", (.36 * k, .40 * w, .22 * k), (-.44 * k, y0, .655 * k), 0, 0))
    for s in BOTH if near else (1,):
        b.add(X.slab("IDLER FORK", "greypaint", rounded(q((-.36, .530), (.095, .580), (.095, .745), (-.36, .775)), .02 * k, pick(4, 1, 1)), SIDE, *sorted((y0 + s * .205 * w, y0 + s * .245 * w)), pick(.004, 0, 0), seg=1), rbox("IDLER FORK", "greypaint", (.12 * k, .07 * w, .16 * k), (-.33 * k, y0 + s * .19 * w, .655 * k), 0, 0))
        if near:
            b.add(rbox("IDLER SEAT", "blackpaint", (.15 * k, .03 * w, .14 * k), (0, y0 + s * .255 * w, .660 * k), .01 * k, 1))
    b.add(tube("IDLER PIN", "castiron", [(fx, y0 - .28 * w, fz), (fx, y0 + .28 * w, fz)], .050 * k, pick(20, 8, 4)))
    ro, zo = (g["r"] * k - d), g["r"] * k
    for c in (-.727, -1.497, -2.265, -3.034):
        for u in BOTH:
            x = (c + u * .182) * k
            for s in BOTH if near else (1,):
                b.add(X.revolve("TRACK ROLLER", "rubber", [(0, 0), (ro - .012 * k, 0), (ro, .012 * k), (ro, .15 * w - .012 * k), (ro - .012 * k, .15 * w), (ro * .72, .15 * w), (ro * .68, .13 * w), (0, .13 * w)] if K.close() else [(0, 0), (ro, 0), (ro, .15 * w), (0, .15 * w)], pick(32, 10, 6), "y", 40).moved(t=(x, y0 + (.085 * w if s > 0 else -.235 * w), zo)))
            if near:
                b.add(tube("ROLLER PIN", "castiron", [(x, y0 - .30 * w, zo), (x, y0 + .30 * w, zo)], .036 * k, pick(16, 5, 4)))
                b.add(*few(X.revolve("HUB CAP", "zinc", [(0, -.02), (.030 * k, -.02), (.030 * k, .004), (0, .012)], 16, "y", 40).moved(t=(x, y0 + .315 * w, zo))))
        if near:
            o = q((c - .27, .235), (c + .27, .235), (c + .27, .345), (c + .068, .535), (c - .068, .535), (c - .27, .345))
            b.add(X.slab("ROLLER ROCKER", "greypaint", rounded(o, [.03 * k, .03 * k, .04 * k, .04 * k, .04 * k, .04 * k], pick(4, 1, 1)), SIDE, y0 + .25 * w, y0 + .305 * w, pick(.004, 0, 0), seg=1), X.slab("ROLLER ROCKER", "greypaint", o, SIDE, y0 - .305 * w, y0 - .25 * w, 0))
            b.add(tube("ROCKER PIN", "greypaint", [(c * k, y0 - .32 * w, .455 * k), (c * k, y0 + .33 * w, .455 * k)], .050 * k, pick(20, 8, 4)))
            for s in BOTH:                                            # what it hangs from
                b.add(X.slab("ROCKER HOLDER", "greypaint", rounded(q((c - .085, .40), (c + .085, .40), (c + .095, .79), (c - .095, .79)), [.05 * k, .05 * k, 0, 0], pick(5, 2, 1)), SIDE, *sorted((y0 + s * .235 * w, y0 + s * .250 * w)), 0))
            if K.close():
                b.add(X.slab("BUFFER", "blackpaint", rounded(q((c - .05, .60), (c + .05, .60), (c + .05, .74), (c - .05, .74)), .02 * k, 3), SIDE, y0 + .248 * w, y0 + .268 * w, .004, seg=1), *X.flat([X.screw(((c + a) * k, y0 + .250 * w, z * k), (0, 1, 0), .014 * k) for a in (-.068, .068) for z in (.62, .72)]))
    if near:
        top = line(g, k, d)
        for x in (-1.239, -2.517):
            z = float(np.interp(x * k, *top[top[:, 1] > .7 * k][np.argsort(top[top[:, 1] > .7 * k][:, 0])].T)) - .108 * k
            b.add(wheel("TRACK ROLLER", .104 * k, .22 * w, .20 * w, .25 * w, n=pick(26, 12, 6)).moved(t=(x * k, y0, z)))
            cap(b, x * k, y0 + .25 * w, z, .034 * k)
            b.add(X.slab("ROLLER POST", "greypaint", q((x - .12, .85), (x + .12, .85), (x + .05, z / k + .03), (x - .05, z / k + .03)), SIDE, y0 - .275 * w, y0 - .245 * w, 0), rbox("ROLLER POST", "greypaint", (.24 * k, .10 * w, .03 * k), (x * k, y0 - .22 * w, .872 * k), 0, 0))


@drawn
def rubber_tracks(v):
    b = Bench(v)
    g, k = gear(v)
    w = v.tyre_w
    y0 = (v.width - w) / 2
    belt(b, g, k, y0, w)
    (small, middle, great)[int(dict(v.n)["gear"])](b, g, k, y0, w)
    if not X.near():                                                  # from far: the frame a little proud of the belt
        for p in b.out[1:]:
            p.V[:, 1] = np.where(p.V[:, 1] > y0, y0 + w / 2 + .002, y0 + w / 2 - .02)
        b.out = [b.out[0], *(p for p in b.out[1:] if p.name in ("TRACK FRAME", "SPROCKET", "IDLER"))]
    b.out += [p.mirrored() for p in b.out]
    P = line(g, k)
    b.boxes = [((float(np.ptp(P[:, 0])), w, float(np.ptp(P[:, 1])) * .95), (float(P[:, 0].min() + P[:, 0].max()) / 2, s * y0, float(P[:, 1].max()) / 2)) for s in BOTH]
    return b.done()


MODULES = (Run("rubber_tracks", "Rubber tracks", rubber_tracks, weight=5, asks=("wheelbase", "width", "tyre_r", "tyre_w", "n"), tracks=True, steers=("skid",)),)
