"""A monopile, lying: the pile a wind turbine at sea stands on."""
from ._kit import STEEL, Load, Size, circle, lying, math, near, np, slab, FRONT


def _wall(v):
    return v["foot"] / 110


def _at(v, x):
    """Its radius at x: straight, a cone, straight."""
    L = v["long"]
    return float(np.interp(x, [-L / 2, -L * .10, L * .22, L / 2], [v["foot"] / 2, v["foot"] / 2, v["top"] / 2, v["top"] / 2]))


def tonnes(v):
    x = np.linspace(-v["long"] / 2, v["long"] / 2, 60)
    return STEEL * v["long"] * float(np.mean([2 * math.pi * _at(v, q) for q in x])) * _wall(v)


def make(v):
    L, t = v["long"], _wall(v)
    knots = sorted({-L / 2, -L * .10, L * .22, L / 2, *np.linspace(-L * .10, L * .22, 8).tolist()})
    paint = L * .30
    out = []
    for name, mat, a, b in (("PILE", "load_steel", -L / 2, paint), ("PILE TOP", "load_yellow", paint, L / 2)):
        xs = [a, *(k for k in knots if a < k < b), b]
        out.append(lying(name, mat, [*((_at(v, x), x) for x in xs), *((_at(v, x) - t, x) for x in reversed(xs))], 96))
    R = v["top"] / 2
    out.append(lying("PILE FLANGE", "support_tread", [(R + .012, L / 2 - .12), (R + .012, L / 2 + .04), (R - .34, L / 2 + .04), (R - .34, L / 2 - .12)], 96))
    if near():
        for x in np.arange(-L / 2 + 3.4, L / 2 - 1, 3.4):              # the seams between its rings
            r = _at(v, x)
            out.append(lying("PILE SEAM", "load_steel" if x < paint else "load_yellow", [(r - .01, x - .035), (r + .005, x - .02), (r + .008, x), (r + .005, x + .02), (r - .01, x + .035)], 72))
        n = 60
        for k in range(n):
            a = 2 * math.pi * k / n
            out.append(slab("PILE BOLT HOLE", "black", circle((R - .17) * math.cos(a), (R - .17) * math.sin(a), .042, 8), FRONT, L / 2 + .0405, L / 2 + .043))
    return out


LOAD = Load("monopile", "Monopile", (Size("long", "Length", 30, 100, 60, 1), Size("foot", "Diameter below", 4, 11, 7.5), Size("top", "Diameter above", 4, 9, 6.0)), tonnes, make, 20)
