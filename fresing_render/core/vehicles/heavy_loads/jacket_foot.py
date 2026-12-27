"""The lower part of a jacket: four legs with their feet, tied with crossing tubes."""
from ._kit import STEEL, Load, Size, TOP, circle, math, near, np, pipe, revolve, slab


def tonnes(v):
    r = _leg(v)
    legs = 4 * v["high"] * 2 * math.pi * r * r / 14
    ties = 8 * math.hypot(v["wide"], v["high"] / 2) * 2 * 2 * math.pi * (r * .5) ** 2 / 14
    return STEEL * (legs + ties) * 1.7


def _leg(v):
    return max(.45, v["wide"] * .043)


def make(v):
    W, H = v["wide"] / 2, v["high"]
    r, lean = _leg(v), .10
    out = []
    at = lambda sx, sy, z: np.array([sx * (W - lean * z), sy * (W - lean * z), z])                     # noqa: E731
    corners = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    for sx, sy in corners:
        out.append(pipe("LEG", "load_yellow", at(sx, sy, .5), at(sx, sy, H), r, 32))
        out.append(pipe("LEG COLLAR", "load_yellow", at(sx, sy, H - .5), at(sx, sy, H + .02), r * 1.12, 32))
        c = at(sx, sy, 0)
        foot = 2.1 * r
        out.append(slab("FOOT PLATE", "load_steel", circle(c[0], c[1], foot, 36 if near() else 12), TOP, 0, .08))
        out.append(revolve("FOOT", "load_yellow", [(0, .08), (r * 1.35, .08), (r * 1.35, .5), (r * 1.05, 1.0), (0, 1.0)], 32, "z", 40).moved(t=c))
        if near():
            for k in range(12):
                a = math.pi * k / 6
                M = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                out.append(slab("FOOT KNEE", "load_steel", [(r * 1.33, .08), (foot * .96, .08), (foot * .96, .12), (r * 1.33, .48)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -.012, .012).moved(M, c))
    bays = max(1, round(H / (1.5 * W)))
    hs = np.linspace(1.6, H - 1.4, bays + 1)
    for (a, b) in zip(corners, corners[1:] + corners[:1]):
        for lo, hi in zip(hs, hs[1:]):
            out.append(pipe("BRACE", "load_yellow", at(*a, lo), at(*b, hi), r * .48))
            out.append(pipe("BRACE", "load_yellow", at(*b, lo), at(*a, hi), r * .48))
        out.append(pipe("BRACE", "load_yellow", at(*a, hs[0] - .5), at(*b, hs[0] - .5), r * .42))
    if near():
        for sx, sy in corners:                                        # blocks of zinc against rust
            for z in np.arange(2.6, H - 1, 1.7):
                c = at(sx, sy, z)
                o = np.array([sx, sy, 0]) / math.sqrt(2)
                out.append(pipe("ANODE", "alu", c + o * (r + .18) - (0, 0, .5), c + o * (r + .18) + (0, 0, .5), .075, 6))
                for e in (-.42, .42):
                    out.append(pipe("ANODE FOOT", "load_steel", c + o * (r - .02) + (0, 0, e), c + o * (r + .18) + (0, 0, e), .02, 5))
    return out


LOAD = Load("jacket_foot", "Jacket foot", (Size("wide", "Between its legs", 8, 24, 14, .5), Size("high", "Height", 6, 30, 13, 1)), tonnes, make, 40)
