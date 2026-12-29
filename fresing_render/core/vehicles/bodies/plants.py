"""Trees and plants (task 0893c): low sides, a rest for the crowns; trees lying with their roots in bales, or pots on racks."""
import math

import numpy as np

from ..kit import part
from ..trailer_parts import revolve
from ..truck_frame import Body, Field, Number, Option
from ._open import EMPTY, FILL, GUARDED, HALF, Bed, bed, draped, flat_floor, full, headboard, side_panel

TOP, SIDE = .28, .40


def make(v):
    s, L, w = Bed(v), v.length, 2 * HALF
    bed(s, 0.0, L, w, TOP, "body" if v.look == "paint" else "chassis", "wood", rings=False)
    headboard(s, w, TOP, 1.10, mat="wood" if v.look == "wood" else "body")
    n = 1 if L < 4.0 else 2 if L < 6.6 else 3
    at = np.linspace(.10, L - .05, n + 1)
    mat = "wood" if v.look == "wood" else "body"
    for a, b in zip(at, at[1:]):
        for q in (1, -1):
            side_panel(s, float(a) + .05, float(b) - .05, HALF - .014, TOP + .014, SIDE, mat, side=q)
        s.box("CORNER POST", "chassis", (b - .045, b + .045), (HALF - .085, HALF - .010), (TOP + .014, TOP + SIDE + .06), .010, both=True)
    if v.cargo == "trees":
        end = L - .35
        d = end if full(v) > .6 else end
        for q in (1, -1):                                                                # the rest: a padded beam on two posts
            s.box("CROWN REST POST", "galv", (d - .035, d + .035), (q * 1.12 - .035, q * 1.12 + .035), (TOP + .002, TOP + 1.05), .008)
        s.box("CROWN REST", "black", (d - .05, d + .05), (-1.16, 1.16), (TOP + 1.05, TOP + 1.15), .020)
        trees(s, v, .15, L)
    elif v.cargo in ("pots", "hedge"):
        pots(s, v, .15, L - .12)
    if v.cargo != "empty" and v.net == "net":
        z = TOP + tall(v)
        draped(s, .12, L - .1, HALF - .04, TOP + SIDE + .05, z + .02, "net")
    return s.finish([(0, L, HALF, .10, TOP + SIDE)] + ([(.2, L - .1, 1.1, TOP, TOP + tall(v) * .9)] if v.cargo != "empty" else []))


def ball(s, d, y, z, r, seed):
    """A root ball in sacking, bound with rope."""
    n = 18 if s.close else 10 if s.near else 6
    s.add(revolve("ROOT BALL", "bag", [(0, -.80 * r), (.62 * r, -.76 * r), (.95 * r, -.35 * r), (r, .10 * r), (.86 * r, .55 * r), (.40 * r, .78 * r), (0, .82 * r)], n, "x", 70).moved(t=(s.x(d), y, z)))
    if s.close:
        for k in range(4):
            a = k * math.pi / 4 + seed
            c, q = math.cos(a), math.sin(a)
            s.tube("ROOT ROPE", "straw", [(d - f * r * 1.01, y + c * g * r * 1.015, z + q * g * r * 1.015) for f, g in ((-.78, .45), (-.35, .95), (.10, 1.0), (.55, .86), (.78, .42), (.82, 0), (.78, -.42), (.55, -.86), (.10, -1.0), (-.35, -.95), (-.78, -.45))], .008, 5)


def leaves(s, places, size, mat, seed, name="LEAVES", of=1):
    """Little leaves (two triangles each, both sides seen) round many places [(d, y, z, how far round, how many)]."""
    g = np.random.default_rng(seed)
    many = sum(q[-1] for q in places)                                                       # so many leaves there are: at most 15,000, 1,500 or 90 of two triangles, ``of`` trees together
    share = min(1.0, (15000 if s.close else 1500 if s.near else 90) / of / max(1, many))
    size = size * min(5.0, (1 / share) ** .42)
    V = []
    for d, y, z, (a, b, c), n in places:
        n = max(2, round(n * share))
        u = g.normal(size=(n, 3))
        u /= np.linalg.norm(u, axis=1)[:, None]
        p = u * (g.random((n, 1)) ** .45) * (a, b, c) + (-d, y, z)
        e = g.normal(size=(n, 3))
        e /= np.linalg.norm(e, axis=1)[:, None]
        f = np.cross(e, g.normal(size=(n, 3)))
        f /= np.linalg.norm(f, axis=1)[:, None]
        k = size * (.7 + .6 * g.random((n, 1)))
        V.append(np.stack([p - e * k, p + f * k * .42, p + e * k, p - f * k * .42], 1))
    if not V:
        return
    V = np.concatenate(V)
    V[..., 1] = np.clip(V[..., 1], -HALF, HALF)
    i = np.arange(len(V)) * 4
    T = np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i, i + 2, i + 3], 1)])
    s.add(part(name, mat, V.reshape(-1, 3), T, 5))


def trees(s, v, d0, L):
    """Lying: the balls at the front, the trunks over the rest at the rear, the crowns bound together."""
    n = max(1, round(5 * full(v)))
    long = min(v.tree_long or 5.0, L + 1.0 - d0 - .35)
    kind = v.plant
    g = np.random.default_rng(97)
    for k in range(n):
        y = ((k % 3) - 1) * .78 if k < 3 else ((k - 3) - .5) * .80
        r = .38 if k < 3 else .34
        z0 = TOP + r * .97 + (0 if k < 3 else .62)
        d = d0 + r * .85 + (0 if k < 3 else .30)
        rest = TOP + 1.16 + (.10 if k < 3 else .30)
        end = d + long - .1 * k
        ball(s, d, y, z0, r, k)
        at = lambda f: (d + (end - d) * f, y * (1 - .15 * f), z0 + (rest - z0) * f)              # noqa: E731,B023
        s.tube("TREE TRUNK", "bark", [at(.03), at(.45), at(1.0)], .050 - .006 * (k > 2), 9 if s.close else 5)
        lo = .42 if kind != "conifer" else .16
        P = []
        for f in np.linspace(lo, 1.02, 9 if s.near else 3):
            a = at(f)
            w = (.36 * math.sin(math.pi * min(1, (f - lo) / (1.10 - lo)) ** .8) + .10) if kind != "conifer" else .40 * (1.06 - f) / (1.06 - lo) + .05
            P.append((*a, (long * .055, w * .72, w * .62), 330 if s.close else 330))
            for q in range(5 if s.close else 0):                                          # twigs, bound towards the crown's end
                t = q * 2 * math.pi / 5 + f * 9
                s.tube("TWIG", "bark", [a, (a[0] + long * .11, a[1] + .62 * w * math.cos(t), a[2] + .5 * w * math.sin(t))], .007, 4)
        leaves(s, P, .055 if kind != "conifer" else .045, "leaf" if kind != "conifer" else "needle", 101 + k + int(g.integers(9)), "LEAVES" if kind != "conifer" else "NEEDLES", n)
        if s.near:
            for f in (.55, .75, .92):                                                      # rope round the crown
                a = at(f)
                w = .33 if kind != "conifer" else .40 * (1.06 - f) / .9 + .05
                s.tube("CROWN ROPE", "straw", [(a[0], a[1] + w * .80 * math.cos(t), a[2] + w * .70 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)], .006, 4)


def pots(s, v, d0, d1):
    """Rows of pots; or box hedges in long tubs."""
    end = d0 + max(1.0, (d1 - d0) * full(v))
    step = .50 if v.cargo == "pots" else .56
    P, g = [], np.random.default_rng(103)
    con = v.plant == "conifer"
    for i in range(max(1, int((end - d0) / step))):
        d = d0 + step * (i + .5)
        for y in np.arange(-.96, 1.0, .48) if v.cargo == "pots" else (-.62, .62):
            if v.cargo == "pots":
                r, h = .19, .32
                s.add(revolve("PLANT POT", "pot", [(0, 0), (r * .78, 0), (r, h), (r * 1.06, h), (r * 1.06, h + .03), (r * .92, h + .03), (r * .90, h - .02), (0, h - .02)], 18 if s.close else 6 if s.near else 4, "z", 40).moved(t=(s.x(d), float(y), TOP + .002)))
                up = (.85 if con else .62) * (.8 + .35 * g.random())
                s.tube("STEM", "bark", [(d, float(y), TOP + h - .02), (d, float(y), TOP + h + up * .8)], .012, 5) if s.near else None
                for f in (.15, .45, .75) if con else (.55,):
                    q = .25 * (1.15 - f) if con else .24
                    P.append((d, float(y), TOP + h + up * f + (.05 if not con else 0), (q, q, up * (.24 if con else .46)), 130 if con else 330))
            else:
                s.box("PLANT TUB", "pot", (d - .27, d + .27), (y - .50, y + .50), (TOP + .002, TOP + .30), .02)
                P.append((d, float(y), TOP + .72, (.30, .56, .46), 900))
    leaves(s, P, .045 if not con else .036, "needle" if con else "leaf", 107, "NEEDLES" if con else "LEAVES")


def tall(v):
    return {"empty": 0, "trees": 2.02, "pots": 1.55, "hedge": 1.40}[v.cargo]


def behind(v):
    if v.cargo != "trees":
        return 0.0
    long = min(v.tree_long or 5.0, v.length + 1.0 - .15 - .35)
    return max(0.0, .15 + .33 + long * 1.10 + .15 - v.length)


MODULE = Body("plants", "Trees and plants", make, weight=.4, length=(3.2, 8.2, .05, 5.8), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden sides", 2), Option("paint", "Painted sides", 1))), Field("cargo", "On it", (EMPTY, Option("trees", "Trees, lying", 2), Option("pots", "Plants in pots", 2), Option("hedge", "Hedges in tubs", 1))),
                      Field("plant", "Plants", (Option("leaf", "With leaves", 2), Option("conifer", "Conifers", 1))), Number("tree_long", "Length of the trees", 3.0, 7.0, .50), FILL,
                      Field("net", "Over the load", (Option("none", "Nothing", 3), Option("net", "Net", 1)))),
              says=lambda v: {"fill": 100, "tree_long": 5.0}, floor=flat_floor(TOP), reach=behind, high=lambda v: TOP + max(1.13, tall(v) + .06), mass=lambda v: .5 + .20 * v.bed)
