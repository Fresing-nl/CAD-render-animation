"""The hook of a harbour crane (task 0891e): a cross beam on two pairs of ropes, the turning gear's housing on it, a double hook below on its swivel.

0 = where the ropes are held: the middle between them, z up; the beam lies across the machine (y).
"""
from __future__ import annotations

from .. import port_kit as X
from ..kit import FRONT, SIDE, Model, part, rbox, revolve
from ..port_kit import BOTH, K, drawn, few, math, near, np, pick, rounded, tube
from ._kit import Tool

RED = "gasred"


def size(v):
    n = dict(v.n)
    return n["k"] ** .5, n["fall"], n["gap"]


@drawn
def hook(v):
    k, hy, dy = size(v)
    out = []
    zp, zb = -.20 * k, -.62 * k                                       # the rockers' pins, the beam's
    w = hy + .16 * k
    o = [(-w, zb + .15 * k), (-w, zb - .10 * k), (-w + .34 * k, zb - .46 * k), (w - .34 * k, zb - .46 * k), (w, zb - .10 * k), (w, zb + .15 * k), (w - .34 * k, zb + .26 * k), (-w + .34 * k, zb + .26 * k)]
    r = [.10 * k, .06 * k, .08 * k, .08 * k, .06 * k, .10 * k, .05 * k, .05 * k]
    for s in BOTH:
        out.append(X.slab("HOOK BEAM", RED, rounded(o, r, pick(5, 2, 1)), FRONT, *sorted((s * .17 * k, s * .215 * k)), .006 if K.close() else 0, seg=1))
    out.append(X.slab("HOOK BEAM", RED, K.grown(np.asarray(rounded(o, r, pick(4, 1, 1))), -.03 * k), FRONT, -.18 * k, .18 * k, 0))
    h = [(-.42 * k, zb + .24 * k), (.42 * k, zb + .24 * k), (.33 * k, zb + .74 * k), (-.33 * k, zb + .74 * k)]
    out.append(X.slab("SWIVEL DRIVE", RED, rounded(h, .03 * k, pick(4, 1, 1)) if near() else h, FRONT, -.23 * k, .23 * k, .03 * k if K.close() else 0, seg=1))
    if near():
        out += [rbox("SWIVEL DRIVE", "dark", (.004, .40 * k, .22 * k), (s * .231 * k, 0, zb + .50 * k), 0, 0) for s in BOTH]
        out += [rbox("SWIVEL DRIVE", RED, (.014, .42 * k, .012), (s * .236 * k, 0, zb + .42 * k + .05 * k * i), 0, 0) for s in BOTH for i in range(4)]
        out += [rbox("SWIVEL DRIVE", RED, (.50 * k, .72 * k, .03), (0, 0, zb + .75 * k), .008, 1), rbox("SWIVEL DRIVE", "castiron", (.16 * k, .2 * k, .10 * k), (0, .12 * k, zb + .80 * k), .01, 1)]
    for s in BOTH:                                                    # the links up to the rockers, two ropes on each
        y = s * hy
        for q in BOTH:
            e = rounded([(y - .09 * k, zb - .09 * k), (y + .09 * k, zb - .09 * k), (y + .075 * k, zp + .10 * k), (y - .075 * k, zp + .10 * k)], .07 * k, pick(5, 2, 1))
            out.append(X.slab("HOOK LINK", RED, e, FRONT, *sorted((q * .225 * k, q * .265 * k)), .005 if K.close() else 0, seg=1))
        for z in (zb, zp) if near() else ():
            out.append(tube("HOOK PIN", "castiron", [(-.29 * k, y, z), (.29 * k, y, z)], .048 * k, pick(16, 7, 4)))
        a = dy + .07 * k
        if not near():
            out.append(rbox("ROCKER", RED, (.42 * k, 2 * a, .16 * k), (0, y, zp + .01 * k), 0, 0))
            out += [tube("ROPE SOCKET", "steel", [(0, y + q * dy, zp + .05 * k), (0, y + q * dy, zp + .34 * k)], .05 * k, 3) for q in BOTH]
            continue
        out.append(X.slab("ROCKER", RED, rounded([(y - a, zp - .02 * k), (y, zp - .11 * k), (y + a, zp - .02 * k), (y + a, zp + .09 * k), (y - a, zp + .09 * k)], .04 * k, pick(4, 1, 1)), FRONT, -.21 * k, .21 * k, .01 if K.close() else 0, seg=1))
        for q in BOTH:
            out.append(revolve("ROPE SOCKET", "steel", [(0, zp + .05 * k), (.065 * k, zp + .05 * k), (.060 * k, zp + .14 * k), (.030 * k, zp + .34 * k), (0, zp + .34 * k)], pick(14, 7, 3), "z").moved(t=(0, y + q * dy, 0)))
    z0 = zb - .46 * k                                                 # the swivel, the yoke with its pin, the double hook
    out.append(revolve("SWIVEL", RED, [(0, z0 - .16 * k), (.15 * k, z0 - .16 * k), (.17 * k, z0 - .13 * k), (.17 * k, z0 - .05 * k), (.21 * k, z0 - .03 * k), (.21 * k, z0 + .02 * k), (0, z0 + .02 * k)], pick(28, 12, 5), "z"))
    zy = z0 - .38 * k
    for q in BOTH:
        out.append(X.slab("HOOK YOKE", RED, rounded([(-.15 * k, zy - .13 * k), (.15 * k, zy - .13 * k), (.13 * k, z0 - .10 * k), (-.13 * k, z0 - .10 * k)], .09 * k, pick(5, 2, 1)), FRONT, *sorted((q * .10 * k, q * .145 * k)), .006 if K.close() else 0, seg=1))
    if near():
        out.append(tube("HOOK PIN", "castiron", [(-.18 * k, 0, zy), (.18 * k, 0, zy)], .055 * k, pick(16, 7, 4)))
    out.append(horns(k, zy))
    return Model(X.flat(out), boxes=[((.45 * k, 2 * w, .75 * k), (0, 0, zb - .05 * k))])


def horns(k, zy) -> list:
    """A forged double hook in the plane y – z, its eye on the pin at ``zy``: the shank, and two horns that swell towards their bottom and end in a nose."""
    n = pick(24, 12, 6)
    zc = zy - .56 * k                                                 # the mouths' middles, .24 to both sides
    eye = [(.125 * k * math.cos(t), zy + .125 * k * math.sin(t)) for t in np.radians(np.linspace(-25, 205, n))]
    out = [X.slab("DOUBLE HOOK", RED, K._ccw(np.array([*eye, (-.092 * k, zy - .16 * k), (-.092 * k, zc - .02 * k), (.092 * k, zc - .02 * k), (.092 * k, zy - .16 * k)])), FRONT, -.085 * k, .085 * k, .035 * k if K.close() else 0, seg=pick(3, 1, 1))]
    A = np.linspace(172, 394, pick(26, 12, 6))
    h = np.interp(A, (172, 200, 265, 330, 372, 394), (.078, .090, .135, .105, .062, .022)) * k      # half as wide as it is there, and half as thick
    g = np.interp(A, (172, 200, 265, 330, 372, 394), (.080, .088, .105, .085, .055, .022)) * k
    m = pick(14, 10, 4)
    T = np.radians(np.arange(m) * 360 / m + 180 / m)
    c, d = np.sign(np.cos(T)) * np.abs(np.cos(T)) ** .75, np.sign(np.sin(T)) * np.abs(np.sin(T)) ** .75      # a section between a circle and a square
    for s in BOTH:
        V = []
        for a, hh, gg in zip(np.radians(A), h, g):
            u = np.array([0, s * math.cos(a), math.sin(a)])
            q = np.array([0, s * .24 * k, zc]) + u * (.148 * k + hh)
            V.append(q + np.outer(c * hh, u) + np.outer(d * gg, (1.0, 0, 0)))
        N = len(V)
        i, j = np.arange(m), (np.arange(m) + 1) % m
        F = [np.concatenate([np.stack([r * m + i, r * m + j, (r + 1) * m + j], 1), np.stack([r * m + i, (r + 1) * m + j, (r + 1) * m + i], 1)]) for r in range(N - 1)]
        F += [np.stack([np.zeros(m - 2, int), i[2:], i[1:-1]], 1), np.stack([np.zeros(m - 2, int), i[1:-1], i[2:]], 1) + (N - 1) * m]
        F = np.concatenate(F)
        V = np.concatenate(V)
        if np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() < 0:
            F = F[:, ::-1]
        out.append(part("DOUBLE HOOK", RED, V, F, 40))
        if near():                                                    # the flap that keeps a sling in
            e = np.array([(s * .10 * k, zc + .20 * k), (s * .12 * k, zc + .24 * k), (s * .385 * k, zc + .125 * k), (s * .375 * k, zc + .09 * k)])
            out.append(X.slab("HOOK FLAP", "zinc", K._ccw(e), FRONT, -.035 * k, .035 * k, 0))
            out.append(tube("HOOK FLAP", "castiron", [(-.10 * k, s * .10 * k, zc + .215 * k), (.10 * k, s * .10 * k, zc + .215 * k)], .022 * k, pick(10, 5, 3)))
    return out


def box(v):
    k, hy, _ = size(v)
    return (-.25 * k, -hy - .2 * k, -2.32 * k), (.25 * k, hy + .2 * k, .10)


MODULE = Tool("port_hook", "Double hook on a cross beam", hook, asks=("n",), heads=("hook",), box=box, mass=lambda v: 6.0 * dict(v.n)["k"] ** 3, budget=(12000, 3000, 260), weight=5)
