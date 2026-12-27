"""A column of a refinery, lying: a long vessel with round ends, nozzles, manholes and rings."""
from ._kit import STEEL, Load, Size, lying, math, near, np, pipe


def tonnes(v):
    return STEEL * v["long"] * math.pi * v["wide"] * (.012 + v["wide"] * .0055) * 1.25


def _domed(R, L, n=9):
    """Its outline from one round end to the other: ends half as deep as they are wide."""
    a = np.linspace(0, math.pi / 2, n)
    h = R / 2
    left = [(R * math.sin(t), -L / 2 + h - h * math.cos(t)) for t in a]
    return left + [(r, -x) for r, x in reversed(left)]


def make(v):
    L, R = v["long"], v["wide"] / 2
    P = _domed(R, L)
    out = [lying("COLUMN", "load_wrap", P, 80)]
    skirt = min(3.0, L * .08)
    out.append(lying("COLUMN SKIRT", "load_steel", [(R + .001, -L / 2 + R / 2 + .3), (R + .02, -L / 2 + R / 2 + .3), (R + .16, -L / 2 - skirt), (R + .13, -L / 2 - skirt)], 80))
    out.append(lying("COLUMN SKIRT RING", "load_steel", [(R + .36, -L / 2 - skirt), (R + .36, -L / 2 - skirt - .06), (R - .10, -L / 2 - skirt - .06), (R - .10, -L / 2 - skirt)], 80))
    # (what stands out stays clear of where saddles lie: above its middle)
    n = max(4, round(L / 5))
    for k in range(n):
        x = -L / 2 + 2.5 + (L - 5) * (k + .5) / n
        a = (62, 100, 135, 80, 48)[k % 5]
        r = (.32, .16, .22, .12, .30)[k % 5]
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        A, B = np.array([x, c * (R - .1), s * (R - .1)]), np.array([x, c * (R + .38), s * (R + .38)])
        out.append(pipe("NOZZLE", "load_wrap", A, B, r))
        d = np.array([0, c, s])
        out.append(pipe("NOZZLE FLANGE", "load_steel", B - d * .05, B + d * .01, r * 1.55, 24))
        if near():
            out.append(pipe("NOZZLE COVER", "load_yellow" if k % 2 else "load_steel", B + d * .011, B + d * .055, r * 1.5, 24))
            u, w = np.array([1.0, 0, 0]), np.array([0, -s, c])
            for q in range(8):
                t = math.pi * (q + .5) / 4
                at = B + (u * math.cos(t) + w * math.sin(t)) * r * 1.3
                out.append(pipe("NOZZLE BOLT", "steel", at - d * .07, at + d * .085, .014, 6))
    if near():
        for x in np.arange(-L / 2 + R / 2 + 1.5, L / 2 - R / 2, 3.0):
            out.append(lying("COLUMN BAND", "load_wrap", [(R - .01, x - .05), (R + .006, x - .04), (R + .006, x + .04), (R - .01, x + .05)], 64))
    for x in (-L * .33, L * .36):                                     # lifting trunnions at its sides
        for s in (1, -1):
            out.append(pipe("TRUNNION", "load_yellow", (x, s * (R - .1), .1), (x, s * (R + .42), .1), .24))
            out.append(pipe("TRUNNION PLATE", "load_yellow", (x, s * (R + .42), .1), (x, s * (R + .46), .1), .34, 28))
    return out


LOAD = Load("column", "Refinery column", (Size("long", "Length", 12, 80, 36, 1), Size("wide", "Diameter", 1.5, 7, 4.2)), tonnes, make, 60)
