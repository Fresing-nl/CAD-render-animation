"""A beam of a bridge: a steel box with sloping sides, its deck wider than its floor."""
from ._kit import FRONT, STEEL, Load, Size, near, np, rbox, slab


def tonnes(v):
    return STEEL * v["long"] * (v["wide"] + 1.2 * v["high"] * 2 + v["wide"] * .55) * .034


def make(v):
    L, W, H = v["long"], v["wide"], v["high"]
    a, mid, t, m = W * .27, W * .33, .05, "load_white"
    shape = [(-a, 0), (a, 0), (mid, H - .22), (W / 2, H - .12), (W / 2, H), (-W / 2, H), (-W / 2, H - .12), (-mid, H - .22)]
    ia, im = a - t, mid - t * 1.2
    hole = [(-ia, t), (ia, t), (im, H - .24), (-im, H - .24)]
    out = [slab("BRIDGE BEAM", m, shape, FRONT, -L / 2, L / 2, 0, [hole])]
    f = lambda z: a + (mid - a) * z / (H - .22)                       # noqa: E731  (half its width at a height)
    n = max(3, round(L / 3))
    for k in range(n + 1):
        x = k / n * (L - .2) - (L - .2) / 2
        for s in (1, -1):                                             # brackets under the deck
            out.append(slab("DECK BRACKET", m, [(s * f(H - 1.0 if H > 1.3 else H * .4), H - 1.0 if H > 1.3 else H * .4), (s * (W / 2 - .06), H - .125), (s * (mid - .02), H - .215)], FRONT, x - .012, x + .012))
    for x in (-L / 2 + .7, L / 2 - .7):                               # plates inside at its ends
        out.append(slab("END BULKHEAD", "load_steel", hole, FRONT, x - .015, x + .015))
    if near():
        for s in (1, -1):
            for z in (H * .3, H * .55):
                y = s * (f(z) + .05)
                out.append(rbox("SIDE STIFFENER", m, (L - .3, .11, .016), (0, y, z), 0, 0))
        for x in np.arange(-L / 2 + 1, L / 2, 2.0):                   # studs for the concrete
            for y in np.linspace(-W * .42, W * .42, 9):
                out.append(rbox("STUD", "load_steel", (.03, .03, .14), (x, y, H + .07), 0, 0))
    for sx in (1, -1):
        for s in (1, -1):
            out.append(slab("LIFTING LUG", "load_yellow", [(sx * L * .36 - .25, H), (sx * L * .36 + .25, H), (sx * L * .36 + .13, H + .42), (sx * L * .36 - .13, H + .42)],
                            np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), s * mid * .9 - .025, s * mid * .9 + .025, .004))
    return out


LOAD = Load("bridge_beam", "Bridge beam", (Size("long", "Length", 12, 60, 32, 1), Size("wide", "Width", 2.5, 12, 6.0), Size("high", "Height", 1.2, 4, 2.4)), tonnes, make, 70)
