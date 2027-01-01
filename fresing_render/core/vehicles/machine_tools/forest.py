"""Excavators' tools for the forest (task 0908e): finger grab, tree shear, harvester head, stump cutter, stump shear, cone splitter. Timber grab:
``digger_tools.py``; mulcher, mowers and hedge cutters: ``green.py``. How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import OUT_FRONT
from ._dig import (BOTH, FRONT, SIDE, T, TOP, TURN, WEAR, Bench, Field, Move, Node, Number, Option, Ram, Rig, about, bits, boxed, bright, by, cheeks, dig_scale, fed, frame, front, hanger, hanging, lugs, math, mid, motor,     # noqa: F401
                   np, nut, pieces, pinned, plain, plate, plus, put, rbox, revolve, rounded, spin, spun, tube, turner, turning)

OPENS = ((1.5, 1.07), (3, 1.30), (6, 1.44), (10, 1.63), (16, 1.83), (22, 2.03), (33, 2.40))
OPEN = Move("open", "Tool opened", 0.0, 60.0, "°", 1.0, 20.0)


def claw(P, w):
    """The outline of a curved claw along ``P``, ``w`` = [half its width at every point]."""
    P, w = np.asarray(P, float), np.asarray(w, float)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    return np.concatenate([P + n * w[:, None], (P - n * w[:, None])[::-1]])


def arc(c, r, a0, a1, n):
    q = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r * np.cos(q), c[1] + r * np.sin(q)], 1)


# --------------------------------------------------------------------------------------------- finger grab
def fingers(v):
    """(its own scale: 1 = opens 2.03 m, the pins' scale)"""
    return round(by(v, *OPENS) / 2.03, 3), dig_scale(v)


def d_fingerbody(v):
    """0 = the head plate's front: two cheeks with the pins of both sides, ears for the cylinders."""
    b, (s, g) = Bench(v), v.sizes
    w = .235 * g
    b.add(rbox("GRAB BODY", "body", (.05 * g, 2 * w + .06 * g, max(.70 * g, .46 * s)), (.025 * g, 0, 0), .010 * g, 1))
    o = rounded([(.03 * g, -.36 * g), (.16 * g, -.36 * g), (.34 * g, -.32 * g), (.47 * g, -.24 * g), (.42 * g, -.15 * g), (.30 * g, 0), (.42 * g, .15 * g), (.47 * g, .24 * g), (.34 * g, .32 * g), (.16 * g, .36 * g), (.03 * g, .36 * g)], .05 * g, v.pick(5, 3, 1))
    cheeks(b, "GRAB CHEEK", "body", o, w + .035 * g, .035 * g, .004 * g)
    b.add(*(tube("GRAB PIN", "castiron", [(.40 * g, -w - .06 * g, q * .22 * g), (.40 * g, w + .06 * g, q * .22 * g)], .042 * g, v.pick(18, 10, 5)) for q in BOTH), *(tube("CYLINDER PIN", "castiron", [(.125 * g, -w - .05 * g, q * .29 * g), (.125 * g, w + .05 * g, q * .29 * g)], .026 * g, v.pick(16, 9, 5)) for q in BOTH))
    if v.near:
        b.add(*(plate("CHEEK RIB", "body", rounded([(.06 * g, -.02 * g), (.27 * g, -.02 * g), (.27 * g, .02 * g), (.06 * g, .02 * g)], .008 * g, 2), SIDE, *sorted((q * (w + .034 * g), q * (w + .060 * g))), 0) for q in BOTH))
    if v.close:
        b.add(*(nut((.40 * g, q * (w + .06 * g) - (.014 * g if q < 0 else 0), e * .22 * g), .022 * g, "y") for q in BOTH for e in BOTH))
    b.boxes.append(((.42 * g, 2 * w, .7 * g), (.21 * g, 0, 0)))
    return b.done()


def d_fingers(v):
    """One side of the grab (+z), 0 = its pin, closed: ``n`` curved fingers on a tube, cross bars between them."""
    b, (g, n, wear) = Bench(v), v.sizes
    n, m = int(n), v.pick(16, 9, 5)
    P = np.concatenate([[(-.03 * g, .03 * g), (.10 * g, .13 * g)], arc((.42 * g, -.24 * g), .52 * g, 122, -28, m)])
    w = np.concatenate([[.060, .070], np.interp(np.linspace(0, 1, m), [0, .3, .8, 1], [.070, .062, .040, .006])]) * g
    ys = [0] if n == 1 else (np.linspace(-.150, .150, 3) if n == 3 else np.array([-.075, .075])) * g
    o = claw(P, w)
    b.add(*(plate("GRAB FINGER", "body" if wear != "worn" else "castiron", o, SIDE, y - .019 * g, y + .019 * g, .004 * g if v.near else 0) for y in ys))
    ear = [(-.10 * g, .16 * g), (-.15 * g, .22 * g), (-.10 * g, .275 * g), (.02 * g, .24 * g), (.17 * g, .20 * g), (.10 * g, .06 * g), (-.04 * g, .02 * g)]
    y = .075 * g * (1 if n == 3 else -1)                              # its own cylinder, beside the other one's
    b.add(*(plate("CYLINDER EAR", "body", rounded(ear, .03 * g, v.pick(4, 2, 1)), SIDE, y + q * .040 * g - .011 * g, y + q * .040 * g + .011 * g, 0) for q in BOTH), tube("CYLINDER PIN", "castiron", [(-.10 * g, y - .062 * g, .22 * g), (-.10 * g, y + .062 * g, .22 * g)], .024 * g, v.pick(14, 9, 5)))
    b.add(tube("FINGER TUBE", "body", [(0, -.20 * g, 0), (0, .20 * g, 0)], .068 * g, v.pick(22, 12, 6)))
    if v.near:
        for k in (3, m - 3):
            b.add(tube("FINGER BAR", "body", [(P[k][0], ys[0], P[k][1]), (P[k][0], ys[-1], P[k][1])], .026 * g, v.pick(12, 8, 4)))
        b.add(*(plate("FINGER TIP", bright(v, wear), claw(P[-4:], w[-4:] + .008 * g), SIDE, q - .024 * g, q + .024 * g, 0) for q in ys))
    b.boxes.append(((.8 * g, .34 * g, .3 * g), (.4 * g, 0, .15 * g)))
    return b.done()


def r_fingers(v, base, at):
    g, s = fingers(v)
    C = front(at, s)
    N, Q, rams = [], [plain(s, base, at), put("forest", "fingerbody", (s, g), base, C)], []
    from ._kit import Put
    for q, name, n in ((1, "front", 3), (-1, "rear", 2)):
        P = plus(C, .40 * g, 0, q * .22 * g)
        N.append(Node(f"fingers_{name}", f"Grab's {name} fingers", base, P, "y", lambda p, _a, q=q: q * p["open"]))
        pt = put("forest", "fingers", (g, n, v.wear), f"fingers_{name}", P)
        Q.append(pt if q > 0 else Put(pt.shape, pt.v, pt.on, pt.at, pt.kind, (1, -1), (1.0, 0, 0, 0, -1.0, 0, 0, 0, -1.0)))
        y = (.075 if n == 3 else -.075) * g
        rams.append(Ram(f"grab_{name}", f"Grab's cylinder, {name}", (base, plus(C, .125 * g, y, -q * .29 * g)), (f"fingers_{name}", plus(P, -.10 * g, y, q * .22 * g)), .040 * g))
    return Rig([OPEN], N, Q, rams)


# --------------------------------------------------------------------------------------------- tree shear
def shear_size(v):
    """(its scale: 1 = cuts 450 mm, the pins' scale)"""
    return by(v, (4, .42), (7, .50), (14, .78), (22, 1.0), (33, 1.15)), dig_scale(v)


def d_treebody(v):
    """The tree stands along z in front of it (its middle at x = .62 g); 0 = the head plate's front. The knife's level is z = ``lo``."""
    b, (g, s) = Bench(v), v.sizes
    lo, hi = -.30 * g, .62 * g
    b.add(rbox("SHEAR BACK", "body", (.09 * g, .50 * g, hi - lo + .04 * g), (.045 * g, 0, (lo + hi) / 2), .012 * g, 1))
    for z, t in ((lo, .05), (lo + .22 * g, .03), (.30 * g, .03), (hi, .03)):
        w = .36 if z < 0 else .30
        b.add(plate("SHEAR DECK", "body", rounded([(.03 * g, -w * g), (.26 * g, -w * g - .04 * g), (.34 * g, -.20 * g), (.36 * g, 0), (.34 * g, .20 * g), (.26 * g, w * g + .04 * g), (.03 * g, w * g)], .05 * g, v.pick(5, 3, 1)), TOP, z - t * g / 2, z + t * g / 2, 0))
    # the anvil that stands still, on the left
    a = claw(np.concatenate([[(.16 * g, .30 * g), (.34 * g, .36 * g)], arc((.62 * g, .10 * g), .36 * g, 118, 30, v.pick(12, 7, 4))]), np.concatenate([[.09 * g, .08 * g], np.linspace(.075, .045, v.pick(12, 7, 4)) * g]))
    b.add(plate("SHEAR ANVIL", "steel", a, TOP, lo + .028 * g, lo + .075 * g, .004 if v.near else 0))
    for q in BOTH:
        y = q * .30 * g
        b.add(tube("SHEAR PIN", "castiron", [(.20 * g, y, lo - .05 * g), (.20 * g, y, lo + .27 * g)], .055 * g, v.pick(20, 12, 6)), tube("ARM PIN", "castiron", [(.20 * g, y, .26 * g), (.20 * g, y, hi + .045 * g)], .038 * g, v.pick(18, 10, 5)))
    b.add(tube("CYLINDER PIN", "castiron", [(.14 * g, .16 * g, lo - .02 * g), (.14 * g, .16 * g, lo + .24 * g)], .030 * g, v.pick(14, 9, 5)))
    if v.near:
        b.add(*(plate("BACK RIB", "body", [(.03 * g, z0), (.24 * g, z0 + .03 * g), (.24 * g, z1 - .03 * g), (.03 * g, z1)], SIDE, y - .012 * g, y + .012 * g, 0) for z0, z1 in ((lo + .23 * g, .28 * g),) for y in (-.12 * g, .12 * g)))
        b.add(*(plate("TREE REST", "steel", [(.30 * g, z0), (.385 * g, z0 + .015 * g), (.385 * g, z0 + .06 * g), (.30 * g, z0 + .075 * g)], SIDE, y - .03 * g, y + .03 * g, 0) for z0 in (lo + .228 * g, hi - .083 * g) for y in (-.12 * g, .12 * g)))
    b.boxes += [((.35 * g, .7 * g, hi - lo), (.17 * g, 0, (lo + hi) / 2))]
    return b.done()


def d_knife(v):
    """The knife, 0 = its pin on the right (z along the tree); closed it lies across the trunk's place."""
    b, (g,) = Bench(v), v.sizes
    o = rounded([(-.07 * g, -.05 * g), (.05 * g, -.10 * g), (.30 * g, -.09 * g), (.60 * g, .02 * g), (.70 * g, .16 * g), (.66 * g, .24 * g), (.44 * g, .20 * g), (.16 * g, .19 * g), (.03 * g, .205 * g), (-.07 * g, .205 * g), (-.12 * g, .06 * g)], [.05 * g, .06 * g, .12 * g, .1 * g, .03 * g, .02 * g, .1 * g, .06 * g, .04 * g, .04 * g, .04 * g], v.pick(6, 3, 1))
    b.add(plate("SHEAR KNIFE", "steel", o, TOP, .046 * g, .088 * g, .010 * g if v.near else 0), tube("KNIFE BOSS", "castiron", [(0, 0, .035 * g), (0, 0, .205 * g)], .085 * g, v.pick(22, 12, 6)), tube("CYLINDER PIN", "castiron", [(-.02 * g, .15 * g, .02 * g), (-.02 * g, .15 * g, .20 * g)], .026 * g, v.pick(14, 9, 5)))
    return b.done()


def d_holdarm(v):
    """An arm that holds the tree, 0 = its pin; ``z`` levels."""
    b, (g, up) = Bench(v), v.sizes
    m = v.pick(12, 7, 4)
    P = np.concatenate([[(-.03 * g, -.03 * g), (.12 * g, -.08 * g)], arc((.36 * g, .30 * g), .42 * g, 262, 362, m)])
    o = claw(P, np.concatenate([[.06 * g, .062 * g], np.linspace(.058, .018, m) * g]))
    b.add(*(plate("HOLDING ARM", "body", o, TOP, z * g, (z + .03) * g, .003 if v.near else 0) for z in (.06 + up, .22 + up)))
    if v.near:
        for k in (4, m - 2):
            b.add(tube("ARM BAR", "body", [(P[k][0], P[k][1], (.06 + up) * g), (P[k][0], P[k][1], (.25 + up) * g)], .020 * g, v.pick(10, 7, 4)))
    b.add(tube("ARM BOSS", "castiron", [(0, 0, .05 * g), (0, 0, .26 * g)], .055 * g, v.pick(18, 10, 5)), plate("CYLINDER EAR", "body", rounded([(-.05 * g, .0), (-.035 * g, .165 * g), (.035 * g, .165 * g), (.05 * g, .0)], .03 * g, 3), TOP, .062 * g, .088 * g, 0), plate("CYLINDER EAR", "body", rounded([(-.05 * g, .0), (-.035 * g, .165 * g), (.035 * g, .165 * g), (.05 * g, .0)], .03 * g, 3), TOP, .222 * g, .248 * g, 0), tube("CYLINDER PIN", "castiron", [(0, .13 * g, .055 * g), (0, .13 * g, .255 * g)], .018 * g, v.pick(12, 8, 5)))
    b.boxes.append(((.7 * g, .3 * g, .2 * g), (.35 * g, 0, .15 * g)))
    return b.done()


def r_treeshear(v, base, at):
    from ._kit import Put
    g, s = shear_size(v)
    C = front(at, s)
    lo = -.30 * g
    K = plus(C, .20 * g, -.30 * g, lo)
    N = [Node("knife", "Knife", base, K, "z", lambda p, _a: -p["open"])]
    Q = [plain(s, base, at), put("forest", "treebody", (g, s), base, C), put("forest", "knife", (g,), "knife", K)]
    rams = [Ram("knife", "Knife's cylinder", (base, plus(C, .14 * g, .16 * g, lo + .145 * g)), ("knife", plus(K, -.02 * g, .15 * g, .145 * g)), .034 * g, (0.0, 0.0, 1.0)),
            Ram("hold", "Holding arms' cylinder", ("hold_left", plus(C, .20 * g, .17 * g, .455 * g)), ("hold_right", plus(C, .20 * g, -.17 * g, .455 * g)), .030 * g, (0.0, 0.0, 1.0))]
    for q, name in ((1, "left"), (-1, "right")):
        A = plus(C, .20 * g, q * .30 * g, .30 * g)
        N.append(Node(f"hold_{name}", f"Holding arm, {name}", base, A, "z", lambda p, _a, q=q: q * p["open"]))
        a = put("forest", "holdarm", (g, .038 if q > 0 else 0.0), f"hold_{name}", A)
        Q.append(a if q < 0 else Put(a.shape, a.v, a.on, a.at, a.kind, (1, -1)))
    return Rig([Move("open", "Tool opened", 0.0, 55.0, "°", 1.0, 0.0)], N, Q, rams)


# --------------------------------------------------------------------------------------------- harvester head
def d_harvframe(v):
    """The head lying along the trunk (x), the trunk's axis at z = -.62 g under it; 0 = the pins of the bail it hangs in. The saw is at its rear end (-x)."""
    b, (g,) = Bench(v), v.sizes
    zt = -.62 * g
    o = rounded([(-.98 * g, zt + .30 * g), (-.98 * g, -.10 * g), (-.60 * g, .06 * g), (-.12 * g, .10 * g), (.12 * g, .10 * g), (.52 * g, .02 * g), (.70 * g, -.12 * g), (.70 * g, zt + .30 * g)], .07 * g, v.pick(5, 3, 1))
    cheeks(b, "HEAD CHEEK", "body", o, .27 * g, .035 * g, .004 * g)
    b.add(rbox("HEAD SPINE", "body", (1.55 * g, .50 * g, .05 * g), (-.14 * g, 0, zt + .335 * g), .01 * g, 1), rbox("HEAD END", "body", (.04 * g, .50 * g, .22 * g), (-.95 * g, 0, -.20 * g), .01 * g, 1), rbox("HEAD END", "body", (.04 * g, .50 * g, .20 * g), (.665 * g, 0, -.22 * g), .01 * g, 1))
    b.add(rbox("VALVE COVER", "body", (.62 * g, .46 * g, .10 * g), (-.45 * g, 0, -.02 * g), .03 * g, 2), tube("BAIL PIN", "castiron", [(0, -.40 * g, UP * g), (0, .40 * g, UP * g)], .045 * g, v.pick(18, 10, 5)))
    b.add(*(plate("BAIL LUG", "body", rounded([(-.24 * g, -.06 * g), (.24 * g, -.06 * g), (.08 * g, (UP + .07) * g), (-.08 * g, (UP + .07) * g)], .05 * g, v.pick(5, 3, 1)), SIDE, *sorted((q * .268 * g, q * .312 * g)), .003 if v.near else 0) for q in BOTH))
    b.add(plate("TOP KNIFE", "steel", arcplate(zt, .30 * g, 50, 130, .045 * g, v.pick(12, 7, 4)), FRONT, .60 * g, .66 * g, 0))
    # the pins of its arms, all along x
    for x, r in ((.52, .030), (-.42, .030), (.04, .038)):
        b.add(*(tube("ARM PIN", "castiron", [((x - .11) * g, q * .30 * g, zt + .33 * g), ((x + .11) * g, q * .30 * g, zt + .33 * g)], r * g, v.pick(16, 9, 5)) for q in BOTH), *(rbox("ARM LUG", "body", (.035 * g, .10 * g, .10 * g), ((x + e * .105) * g, q * .285 * g, zt + .33 * g), .006 * g, 1) for q in BOTH for e in BOTH))
    for x in (.52, -.42):                                             # where the knives' cylinders hang
        for q in BOTH:
            b.add(*(plate("CYLINDER EAR", "body", rounded([(q * .26 * g, -.10 * g), (q * .26 * g, .06 * g), (q * .335 * g, .09 * g), (q * .37 * g, .05 * g), (q * .30 * g, -.10 * g)][::q], .02 * g, 3), FRONT, (x + e * .040 - .010) * g, (x + e * .040 + .010) * g, 0) for e in BOTH), tube("CYLINDER PIN", "castiron", [((x - .060) * g, q * .33 * g, .05 * g), ((x + .060) * g, q * .33 * g, .05 * g)], .016 * g, v.pick(12, 8, 5)))
    # the saw's box
    b.add(plate("SAW BOX", "body", rounded([(-.24 * g, zt + .24 * g), (.42 * g, zt + .24 * g), (.42 * g, zt + .42 * g), (.24 * g, zt + .56 * g), (-.24 * g, zt + .56 * g)], .05 * g, v.pick(5, 3, 1)), FRONT, -1.10 * g, -1.075 * g, 0), plate("SAW BOX", "body", rounded([(-.24 * g, zt + .36 * g), (.42 * g, zt + .36 * g), (.42 * g, zt + .42 * g), (.24 * g, zt + .56 * g), (-.24 * g, zt + .56 * g)], .03 * g, 3), FRONT, -1.0 * g, -.955 * g, 0), rbox("SAW BOX", "body", (.15 * g, .46 * g, .02 * g), (-1.025 * g, 0, zt + .555 * g), .004, 1), rbox("SAW BRACKET", "body", (.05 * g, .22 * g, .12 * g), (-.955 * g, .27 * g, zt + .46 * g), .008 * g, 1))
    motor(b, (-.985 * g, .33 * g, zt + .46 * g), .065 * g, .16 * g, "x")
    if v.near:
        b.add(*(nut((x * g, q * .27 * g - (.010 * g if q < 0 else 0), -.05 * g), .016 * g, "y") for q in BOTH for x in (-.55, -.30, .28, .45)))
        b.add(*(tube("HEAD HOSE", "black", [((-.14 + k * .05) * g, q * (.12 + .013 * k) * g, .02 * g), ((-.06 + k * .05) * g, q * (.16 + .015 * k) * g, (.10 + .012 * k) * g), ((.16 + k * .05) * g, q * (.18 + .015 * k) * g, (.11 + .012 * k) * g), ((.34 + k * .04) * g, q * (.17 + .013 * k) * g, -.02 * g), ((.36 + k * .04) * g, q * .16 * g, -.24 * g)], .012 * g, v.pick(8, 5, 3), spline=v.pick(4, 2, 0)) for q in BOTH for k in (0, 1)))
        b.add(revolve("MEASURING WHEEL", "steel", [(0, -.012 * g), (.085 * g, -.012 * g), (.085 * g, .012 * g), (0, .012 * g)], v.pick(28, 16, 7)).moved(t=(-.66 * g, 0, zt + .25 * g)))
    b.boxes += [((1.6 * g, .52 * g, .42 * g), (-.14 * g, 0, -.18 * g))]
    return b.done()


def arcplate(zc, r, a0, a1, w, n):
    """A ring's piece in the plane across the trunk (y, z)."""
    A, B = arc((0, zc), r + w / 2, a0, a1, n), arc((0, zc), r - w / 2, a1, a0, n)
    return np.concatenate([A, B])


def d_bail(v):
    """What it hangs in: a bow over the head from pin to pin, its own swivel on top; 0 = the pins."""
    b, (g, h) = Bench(v), v.sizes
    b.add(*(plate("BAIL ARM", "body", rounded([(-.07 * g, -.07 * g), (.07 * g, -.07 * g), (.10 * g, h - .14 * g), (.10 * g, h - .04 * g), (-.10 * g, h - .04 * g), (-.10 * g, h - .14 * g)], .05 * g, v.pick(5, 3, 1)), SIDE, *sorted((q * .325 * g, q * .365 * g)), .003 if v.near else 0) for q in BOTH), rbox("BAIL TOP", "body", (.22 * g, .74 * g, .07 * g), (0, 0, h - .035 * g), .015 * g, 2))
    b.boxes.append(((.2 * g, .7 * g, h), (0, 0, h / 2)))
    return b.done()


def d_delimb(v):
    """A curved knife on the left that goes round the trunk, 0 = its pin (along x)."""
    b, (g, wide, r) = Bench(v), v.sizes
    n = v.pick(16, 9, 5)
    C = (-.30 * g, -.33 * g)                                          # the trunk's middle seen from the pin
    a = arc(C, r, 32, -62, n)
    P = np.concatenate([[(.0, .015 * g), (.012 * g, -.07 * g)], a])
    o = claw(P, np.concatenate([[.030 * g, .036 * g], np.interp(np.linspace(0, 1, n), [0, .5, 1], [.045, .034, .008]) * g]))
    b.add(plate("DELIMBING KNIFE", "steel", o, FRONT, -wide / 2, wide / 2, .006 * g if v.near else 0), tube("ARM BOSS", "castiron", [(-.085 * g, 0, 0), (.085 * g, 0, 0)], .045 * g, v.pick(18, 10, 5)))
    b.add(plate("CYLINDER EAR", "body", rounded([(-.02 * g, .045 * g), (.10 * g, .025 * g), (.17 * g, -.005 * g), (.14 * g, -.055 * g), (-.02 * g, -.045 * g)], .02 * g, 3), FRONT, .030 * g, .050 * g, 0), plate("CYLINDER EAR", "body", rounded([(-.02 * g, .045 * g), (.10 * g, .025 * g), (.17 * g, -.005 * g), (.14 * g, -.055 * g), (-.02 * g, -.045 * g)], .02 * g, 3), FRONT, -.050 * g, -.030 * g, 0), tube("CYLINDER PIN", "castiron", [(-.060 * g, .13 * g, -.02 * g), (.060 * g, .13 * g, -.02 * g)], .016 * g, v.pick(12, 8, 5)))
    b.boxes.append(((wide, .1 * g, .5 * g), (0, 0, -.25 * g)))
    return b.done()


def d_rollarm(v):
    """The arm of a feed roller on the left, 0 = its pin (along x): the motor sits in the roller's upper end."""
    b, (g,) = Bench(v), v.sizes
    b.add(plate("ROLLER ARM", "body", rounded([(-.020 * g, -.045 * g), (.05 * g, -.07 * g), (.20 * g, -.05 * g), (.22 * g, .02 * g), (.10 * g, .09 * g), (-.020 * g, .055 * g)], .04 * g, v.pick(5, 3, 1)), FRONT, -.08 * g, .08 * g, .008 * g if v.near else 0),
          tube("ROLLER MOTOR", "castiron", [(0, .15 * g, -.12 * g), (0, .15 * g, .10 * g)], .075 * g, v.pick(24, 14, 6)))
    b.boxes.append(((.16 * g, .3 * g, .15 * g), (0, .09 * g, 0)))
    return b.done()


def d_feedroller(v):
    """A feed roller about z with rows of spikes, 0 = its upper end."""
    b, (g,) = Bench(v), v.sizes
    r, h = .155 * g, .34 * g
    b.add(revolve("FEED ROLLER", "castiron", [(0, -h), (r * .92, -h), (r, -h + .02 * g), (r, -.02 * g), (r * .92, 0), (0, 0)], v.pick(32, 20, 8), "z"))
    if v.near:
        m, k = v.pick(12, 10, 0), v.pick(5, 4, 0)
        for i in range(m):
            a = 2 * math.pi * i / m
            for j in range(k):
                z = -h * (.12 + .76 * (j + .5 * (i % 2) * .8) / (k - .5))
                b.add(rbox("ROLLER SPIKE", "steel", (.032 * g, .018 * g, .040 * g), (r + .010 * g, 0, 0), .002, 0, taper=lambda V: V * np.stack([np.ones(len(V)), 1 - .6 * (V[:, 0] > 0), 1 - .5 * (V[:, 0] > 0)], 1)).moved(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])).moved(t=(0, 0, z)))
    b.boxes.append(((1.8 * r, 1.8 * r, h), (0, 0, -h / 2)))
    return b.done()


def d_sawbar(v):
    """The chain saw's bar, 0 = the pin it swings on (along x); folded it points to -y."""
    b, (g,) = Bench(v), v.sizes
    L, w = .80 * g, .055 * g
    n = v.pick(12, 7, 3)
    o = np.concatenate([arc((-L + w, 0), w, 90, 270, n), arc((0, 0), w * 1.1, -90, 90, n)])
    b.add(plate("SAW BAR", "steel", o, FRONT, -.006 * g, .006 * g, 0), tube("SAW SPROCKET", "castiron", [(-.016 * g, 0, 0), (.016 * g, 0, 0)], w * .9, v.pick(18, 10, 5)))
    if v.near:
        O = np.concatenate([arc((-L + w, 0), w * 1.12, 90, 270, n), arc((0, 0), w * 1.22, -90, 90, n)])
        b.add(tube("SAW CHAIN", "castiron", [(0, y, z) for y, z in O], .008 * g, 5, closed=True))
    return b.done()


UP = .34                                # how far over its back a harvester head's hinge is, at scale 1


def harv(v):
    """(its scale: 1 = cuts 650 mm, the pins' scale)"""
    return by(v, (8, .66), (14, .82), (22, 1.0), (33, 1.15)), dig_scale(v)


def r_harvester(v, base, at):
    g, _s = harv(v)
    drop = .20 * _s
    s, H, N, Q = hanger(v, base, at, drop)
    h = .36 * g
    R0 = plus(H, 0, 0, -drop - .20 * s)                               # under the rotator
    B = plus(R0, 0, 0, -h)
    zt = -.62 * g
    Q += [put("digger_tools", "rotator", (s, .20 * s - .02 * s), "tool_ring", R0), put("forest", "bail", (g, h), "tool_ring", B), put("forest", "harvframe", (g,), "head", plus(B, 0, 0, -UP * g))]
    N.append(Node("head", "Head, laid down", "tool_ring", B, "y", lambda p, _a: p["upright"]))
    B = plus(B, 0, 0, -UP * g)                                        # from here on: the head's own middle
    K, rams = {}, []
    for q, side in ((1, "left"), (-1, "right")):
        for i, x, part, sizes in (("knife_front", .52, "delimb", (g, .16 * g, .33 * g)), ("knife_rear", -.42, "delimb", (g, .10 * g, .33 * g)), ("roller_arm", .04, "rollarm", (g,))):
            P = plus(B, x * g, q * .30 * g, zt + .33 * g)
            K[i, q] = f"{i}_{side}"
            label = {"knife_front": "Front knife", "knife_rear": "Rear knife", "roller_arm": "Arm of the roller"}[i]
            N.append(Node(K[i, q], f"{label}, {side}", "head", P, "x", lambda p, _a, q=q, f=(.62 if i == "roller_arm" else 1.0): q * f * p["open"]))
            Q.append(put("forest", part, sizes, K[i, q], P, q))
        rams += [Ram(f"{K[i, q]}", f"{t} knife's cylinder, {side}", ("head", plus(B, x * g, q * .33 * g, .05 * g)), (K[i, q], plus(B, x * g, q * .43 * g, zt + .31 * g)), .024 * g, (1.0, 0.0, 0.0)) for i, t, x in (("knife_front", "Front", .52), ("knife_rear", "Rear", -.42))]
        W = plus(B, .04 * g, q * .45 * g, zt + .20 * g)
        N.append(Node(f"feed_{side}", f"Feed roller, {side}", K["roller_arm", q], W, "z", lambda p, _a, q=q: -q * p["feed"]))
        Q.append(put("forest", "feedroller", (g,), f"feed_{side}", W, q))
    S = plus(B, -1.02 * g, .33 * g, zt + .46 * g)
    N.append(Node("saw", "Chain saw", "head", S, "x", lambda p, _a: p["saw"]))
    Q.append(put("forest", "sawbar", (g,), "saw", S))
    return Rig([TURN, UPRIGHT, Move("open", "Tool opened", 0.0, 60.0, "°", 1.0, 15.0), FEED, SAW], N, Q, rams)


UPRIGHT, FEED, SAW = Move("upright", "Head set upright", 0.0, 90.0), spin("Feed rollers turned", "feed"), Move("saw", "Saw through the trunk", 0.0, 80.0)


# --------------------------------------------------------------------------------------------- stump cutter, stump shear, splitter
def stump(v):
    """(the wheel's radius over its teeth, its axis from the head plate, scale)"""
    s, D = dig_scale(v), by(v, (3, .47), (8, .70), (20, .915), (40, 1.10))
    return round(D / 2, 3), round(.26 * s + D * .5, 3), s


def d_stumpframe(v):
    b, (R, x, s) = Bench(v), v.sizes
    y = .10 * s + .02
    frame(b, s, .20 * s, .16 * s, .24, "body")
    o = rounded([(.02 * s, -.17 * s), (x * .60, -.13 * s), (x + .10 * s, -.09 * s), (x + .13 * s, 0), (x + .10 * s, .09 * s), (x * .60, .13 * s), (.02 * s, .17 * s)], [.02 * s, .1 * s, .07 * s, .08 * s, .07 * s, .1 * s, .02 * s], v.pick(6, 3, 1))
    b.add(plate("CUTTER ARM", "body", o, SIDE, y, y + .055 * s, .006 * s if v.near else 0), revolve("CUTTER GEARBOX", "castiron", [(0, y - .05 * s), (.11 * s, y - .05 * s), (.14 * s, y + .05 * s), (.14 * s, y + .10 * s), (0, y + .10 * s)], v.pick(28, 16, 6)).moved(t=(x, 0, 0)))
    motor(b, (x, y + .095 * s, 0), .085 * s, .18 * s)
    n = v.pick(18, 10, 5)
    G = np.concatenate([arc((x, 0), R + .05 * s, 200, 80, n), arc((x, 0), R + .025 * s, 80, 200, n)])
    b.add(plate("CUTTER GUARD", "body", G, SIDE, -y * .8, y + .02 * s, 0), rbox("GUARD POST", "body", (max(.04, x - R - .06 * s), .10 * s, .20 * s), ((x - R - .03 * s) / 2 + .01, .02 * s, 0), .01 * s, 1))
    if v.near:
        b.add(plate("GUARD FLAP", "rubber", [(x + (R + .03 * s) * math.cos(math.radians(80)), (R + .03 * s)), (x + (R + .05 * s) * math.cos(math.radians(80)), R + .05 * s), (x + R * .72, R + .10 * s), (x + R * .70, R + .08 * s)], SIDE, -y * .8, y, 0))
    b.boxes.append(((x, .3 * s, .3 * s), (x / 2, .1 * s, 0)))
    return b.done()


def d_stumpwheel(v):
    """A thick disc about y with teeth all round to both sides. 0 = its middle."""
    b, (R, s) = Bench(v), v.sizes
    r, n = R * .84, v.pick(14, 12, 6)
    b.add(revolve("CUTTER WHEEL", "castiron", [(0, -.022 * s), (r, -.022 * s), (r, .022 * s), (0, .022 * s)], v.pick(40, 24, 10)), tube("WHEEL HUB", "castiron", [(0, -.05 * s, 0), (0, .06 * s, 0)], R * .30, v.pick(24, 14, 6)))
    for i in range(n):
        a = 2 * math.pi * i / n
        e = (-1, 0, 1)[i % 3]
        M = about(a)
        b.add(rbox("TOOTH HOLDER", "castiron", (.13 * R, .07 * s, .20 * R), (r + .01 * R, e * .022 * s, 0), .004, 1).moved(M), plate("STUMP TOOTH", "steel", [(0, -.09 * R), (.12 * R, -.05 * R), (.15 * R, .07 * R), (0, .09 * R)], SIDE, e * .045 * s - .022 * s, e * .045 * s + .022 * s, 0).moved(t=(r + .02 * R, 0, 0)).moved(M))
    b.boxes.append(((1.5 * R, .06 * s, 1.5 * R), (0, 0, 0)))
    return b.done()


def r_stumpcutter(v, base, at):
    R, x, s = stump(v)
    P = front(at, s, x)
    return Rig([WHEEL], [turning("wheel", "Cutting wheel", base, P, move="wheel_on")], [plain(s, base, at), put("forest", "stumpframe", (R, x, s), base, front(at, s)), put("forest", "stumpwheel", (R, s), "wheel", P)])


WHEEL = spin("Wheel turned", "wheel_on")


def d_stumphook(v):
    """The part that stands still: a long spike with a foot against the wood. 0 = the head plate's front."""
    b, (s,) = Bench(v), v.sizes
    frame(b, s, .20 * s, .20 * s, .30, "body")
    o = rounded([(.02 * s, .30 * s), (.02 * s, -.24 * s), (.34 * s, -.26 * s), (.55 * s, -.08 * s), (.70 * s, .14 * s), (1.10 * s, .16 * s), (1.45 * s, -.08 * s), (1.52 * s, -.04 * s), (1.34 * s, .26 * s), (.90 * s, .40 * s), (.40 * s, .40 * s)],
                [.03 * s, .03 * s, .1 * s, .1 * s, .16 * s, .2 * s, .01 * s, .01 * s, .15 * s, .2 * s, .15 * s], v.pick(7, 4, 1))
    b.add(*(plate("HOOK CHEEK", "body", o, SIDE, *sorted((q * .10 * s, q * .145 * s)), .004 * s if v.near else 0) for q in BOTH), plate("HOOK KNIFE", "steel", [(.74 * s, .17 * s), (1.08 * s, .19 * s), (1.44 * s, -.05 * s), (1.49 * s, -.03 * s), (1.30 * s, .24 * s), (.90 * s, .32 * s)], SIDE, -.025 * s, .025 * s, 0))
    b.add(*(rbox("HOOK BRIDGE", "body", (.10 * s, .22 * s, .06 * s), (x * s, 0, z * s), .01 * s, 1) for x, z in ((.55, .33), (.98, .31))), pinned(v, "HOOK PIN", (.42 * s, 0, -.10 * s), .19 * s, .065 * s), tube("CYLINDER PIN", "castiron", [(.16 * s, -.16 * s, .20 * s), (.16 * s, .16 * s, .20 * s)], .042 * s, v.pick(16, 10, 5)))
    if v.near:
        b.add(*(tube("PIN COVER", "castiron", [(.42 * s, q * .14 * s, -.10 * s), (.42 * s, q * .175 * s, -.10 * s)], .11 * s, v.pick(26, 14, 6)) for q in BOTH))
    b.boxes.append(((1.3 * s, .28 * s, .3 * s), (.7 * s, 0, .2 * s)))
    return b.done()


def d_stumpjaw(v):
    """The hook that closes, 0 = its pin; it reaches out to the machine's side (-z) and round."""
    b, (s, wear) = Bench(v), v.sizes
    m = v.pick(14, 8, 5)
    P = np.concatenate([[(-.05 * s, .10 * s), (.04 * s, -.05 * s)], arc((.62 * s, -.14 * s), .56 * s, 192, 332, m)])
    o = claw(P, np.concatenate([[.075 * s, .10 * s], np.interp(np.linspace(0, 1, m), [0, .4, 1], [.115, .10, .012]) * s]))
    b.add(plate("STUMP HOOK", "body", o, SIDE, -.045 * s, .045 * s, .006 * s if v.near else 0), tube("HOOK BOSS", "castiron", [(0, -.085 * s, 0), (0, .085 * s, 0)], .11 * s, v.pick(24, 14, 6)))
    if v.near:
        b.add(plate("HOOK TIP", bright(v, wear), claw(P[-5:], np.array([.052, .045, .036, .026, .010]) * s), SIDE, -.055 * s, .055 * s, 0))
    b.add(*(plate("CYLINDER EAR", "body", rounded([(.05 * s, .05 * s), (.13 * s, .02 * s), (.20 * s, .22 * s), (.13 * s, .29 * s), (.07 * s, .24 * s)], .03 * s, 3), SIDE, *sorted((q * .045 * s, q * .070 * s)), 0) for q in BOTH), tube("CYLINDER PIN", "castiron", [(.13 * s, -.078 * s, .22 * s), (.13 * s, .078 * s, .22 * s)], .038 * s, v.pick(14, 9, 5)))
    b.boxes.append(((1.0 * s, .1 * s, .5 * s), (.5 * s, 0, -.4 * s)))
    return b.done()


def r_stumpshear(v, base, at):
    s = dig_scale(v)
    C = front(at, s)
    P = plus(C, .42 * s, 0, -.10 * s)
    return Rig([Move("open", "Tool opened", 0.0, 35.0, "°", 1.0, 0.0)], [Node("hook", "Hook", base, P, "y", lambda p, _a: -p["open"])], [plain(s, base, at), put("forest", "stumphook", (s,), base, C), put("forest", "stumpjaw", (s, v.wear), "hook", P)],
               [Ram("hook", "Hook's cylinder", (base, plus(C, .16 * s, 0, .20 * s)), ("hook", plus(P, .13 * s, 0, .22 * s)), .045 * s)])


def d_splitter(v):
    """The motor and its bearing, 0 = the head plate's front."""
    b, (s, r, x) = Bench(v), v.sizes
    frame(b, s, .17 * s, .16 * s, .22, "body")
    n = v.pick(32, 18, 7)
    b.add(revolve("SPLITTER MOTOR", "castiron", [(0, .02 * s), (.12 * s, .02 * s), (.13 * s, .05 * s), (.13 * s, x * .55), (0, x * .55)], n, "x"), revolve("SPLITTER BEARING", "body", [(0, x * .50), (r * 1.10, x * .50), (r * 1.15, x * .58), (r * 1.15, x - .035 * s), (r * .95, x - .015 * s), (0, x - .015 * s)], n, "x"))
    if v.near:
        b.add(*(nut((x * .50 - .010 * s, r * 1.0 * math.cos(a), r * 1.0 * math.sin(a)), .014 * s) for a in np.radians(range(0, 360, 60))), *(rbox("MOTOR PORT", "steel", (.05 * s, .05 * s, .05 * s), (.12 * s, q * .07 * s, .125 * s), .004, 1) for q in BOTH))
    b.boxes.append(((x, .3 * s, .3 * s), (x / 2, 0, 0)))
    return b.done()


def d_cone(v):
    """The cone with its thread about x, 0 = where it begins."""
    b, (r, L, s) = Bench(v), v.sizes
    b.add(revolve("SPLITTING CONE", "steel", [(0, 0), (r, 0), (r, .04 * s), (r * .12, L - .02 * s), (0, L)], v.pick(32, 20, 8), "x", 25))
    if v.near:
        turns = 9
        a = np.linspace(0, 2 * math.pi * turns, int(turns * v.pick(18, 12, 6)))
        t = np.linspace(.05 * s, L - .03 * s, len(a))
        q = np.interp(t, [.04 * s, L - .02 * s], [r, r * .12]) + .002
        b.add(tube("CONE THREAD", "steel", np.stack([t, q * np.cos(a), q * np.sin(a)], 1), np.linspace(.013, .006, len(a)) * s, v.pick(5, 4, 3)))
    b.boxes.append(((L * .8, r, r), (L * .4, 0, 0)))
    return b.done()


def split(v):
    return round(by(v, (3, .20), (8, .245), (15, .30)) / 2, 3), round(by(v, (3, .45), (8, .60), (15, .75)), 2), round(.40 * dig_scale(v), 3), dig_scale(v)


def r_splitter(v, base, at):
    r, L, x, s = split(v)
    P = front(at, s, x)
    return Rig([CONE], [turning("cone", "Splitting cone", base, P, "x", "cone_on")], [plain(s, base, at), put("forest", "splitter", (s, r, x), base, front(at, s)), put("forest", "cone", (r, L, s), "cone", P)])


CONE = spin("Cone turned", "cone_on")
S = dig_scale
MODULES = (
    pieces("forest", "Tools for the forest", {"fingerbody": d_fingerbody, "fingers": d_fingers, "treebody": d_treebody, "knife": d_knife, "holdarm": d_holdarm, "harvframe": d_harvframe, "bail": d_bail, "delimb": d_delimb, "rollarm": d_rollarm,
                                             "feedroller": d_feedroller, "sawbar": d_sawbar, "stumpframe": d_stumpframe, "stumpwheel": d_stumpwheel, "stumphook": d_stumphook, "stumpjaw": d_stumpjaw, "splitter": d_splitter, "cone": d_cone}),
    T("grab_finger", "Finger grab, three and two", fed(r_fingers), boxed(0, lambda v: 1.36 * fingers(v)[0], lambda v: .30 * fingers(v)[0], lambda v: -.55 * fingers(v)[0], lambda v: .55 * fingers(v)[0]), moves=(OPEN,), fields=(WEAR,), weight=1.5, takes=(1.0, 40.0), mass=lambda v: by(v, (1.5, .053), (3, .08), (6, .24), (10, .35), (16, .57), (22, .72), (33, 1.0))),
    T("tree_shear", "Tree shear", fed(r_treeshear), boxed(0, lambda v: 1.02 * shear_size(v)[0], lambda v: .62 * shear_size(v)[0], lambda v: -.37 * shear_size(v)[0], lambda v: .68 * shear_size(v)[0]), under=10, moves=(Move("open", "Tool opened", 0.0, 55.0, "°", 1.0, 0.0),), takes=(3.5, 36.0),
      mass=lambda v: by(v, (4, .185), (8, .35), (14, .90), (22, 2.0), (33, 2.8))),
    T("harvester", "Harvester head", fed(r_harvester, 2, True), hanging, under=0, moves=(TURN, UPRIGHT, Move("open", "Tool opened", 0.0, 60.0, "°", 1.0, 15.0), FEED, SAW), starts=OUT_FRONT, takes=(8.0, 36.0), mass=lambda v: by(v, (8, .77), (14, 1.05), (22, 1.45), (33, 1.9))),
    T("stump_cutter", "Stump cutter", fed(r_stumpcutter, 2, True), boxed(0, lambda v: stump(v)[1] + stump(v)[0], lambda v: .40 * S(v), lambda v: -stump(v)[0] - .02, lambda v: stump(v)[0] + .11 * S(v)), under=0, moves=(WHEEL,), takes=(2.5, 45.0), mass=lambda v: by(v, (3, .20), (8, .32), (20, 1.13), (40, 1.5))),
    T("stump_shear", "Stump shear", fed(r_stumpshear), boxed(0, lambda v: 1.60 * S(v), lambda v: .22 * S(v), lambda v: -.85 * S(v), lambda v: .45 * S(v)), under=0, moves=(Move("open", "Tool opened", 0.0, 35.0, "°", 1.0, 0.0),), fields=(WEAR,), takes=(10.0, 50.0), mass=lambda v: by(v, (11, .60), (20, .90), (36, 1.3))),
    T("splitter", "Cone that splits wood", fed(r_splitter), boxed(0, lambda v: split(v)[2] + split(v)[1], .20, -.20, .20), under=15, moves=(CONE,), takes=(2.5, 18.0), weight=.6, mass=lambda v: by(v, (3, .12), (8, .155), (15, .32))))
