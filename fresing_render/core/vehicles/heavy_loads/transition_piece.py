"""A transition piece, upright: what stands between a monopile and the tower – yellow, with its platform, boat landing and ladder."""
from ._kit import STEEL, Load, Size, TOP, circle, ladder, lying, math, near, np, pipe, rail, rbox, slab, upright


def tonnes(v):
    return STEEL * v["high"] * math.pi * v["wide"] * (v["wide"] / 95) * 1.45


def make(v):
    H, R = v["high"], v["wide"] / 2
    t = v["wide"] / 95
    red = min(2.0, H * .1)
    out = [upright(lying("PIECE FOOT", "load_steel", [(R, .1), (R, red), (R - t, red), (R - t, .1)], 88)),
           upright(lying("PIECE", "load_yellow", [(R, red), (R, H), (R - t, H), (R - t, red)], 88)),
           upright(lying("PIECE FLANGE", "support_tread", [(R + .02, H), (R + .02, H + .14), (R - .3, H + .14), (R - .3, H)], 88)),
           upright(lying("TRANSPORT RING", "load_steel", [(R + .22, 0), (R + .22, .1), (R - .42, .1), (R - .42, 0)], 88))]
    if near():
        for k in range(24):                                           # knees between its wall and the ring it stands on
            a = 2 * math.pi * k / 24
            c, s = math.cos(a), math.sin(a)
            M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            out.append(slab("RING KNEE", "load_steel", [(R - .002, .1), (R + .20, .1), (R + .20, .13), (R - .002, .42)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), -.008, .008).moved(M))
    z = H - 2.4                                                       # the platform
    P = R + 1.9
    out.append(slab("PLATFORM", "load_grey", circle(0, 0, P, 64 if near() else 20), TOP, z - .10, z, 0, [circle(0, 0, R, 64 if near() else 20)]))
    out.append(upright(lying("PLATFORM EDGE", "load_yellow", [(P, z - .28), (P + .03, z - .28), (P + .03, z + .12), (P, z + .12)], 64)))
    n = 28 if near() else 10
    out += rail([((P - .05) * math.cos(a), (P - .05) * math.sin(a), z) for a in 2 * math.pi * np.arange(n) / n], closed=True)
    for k in range(12):
        a = 2 * math.pi * (k + .5) / 12
        c, s = math.cos(a), math.sin(a)
        out.append(pipe("PLATFORM STRUT", "load_yellow", ((R - .02) * c, (R - .02) * s, z - 1.7), ((P - .25) * c, (P - .25) * s, z - .12), .07, 10))
    # the boat landing at its front: two fenders and a ladder between
    lo, hi, far = H * .16, H * .60, R + 1.05
    for s in (1, -1):
        y = s * .95
        out.append(pipe("FENDER", "load_yellow", (far, y, lo), (far, y, hi), .22))
        for h in (lo + .25, (lo + hi) / 2, hi - .25):
            out.append(pipe("FENDER STUB", "load_yellow", (math.sqrt(max(.1, R * R - y * y)) - .05, y, h), (far, y, h), .13, 14))
    out += ladder(far - .45, 0, lo + .4, hi, (1, 0))
    out += ladder(R + .30, 0, hi - .2, z + .9, (1, 0))
    a = math.radians(140)                                             # the door above the platform
    c, s = math.cos(a), math.sin(a)
    M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    out.append(rbox("DOOR", "load_grey", (.12, .95, 2.0), (R - .005, 0, z + 1.12), .03, 2).moved(M))
    for q in (-1, 1):                                                 # tubes for the cable
        a = math.radians(180 + 24 * q)
        out.append(pipe("CABLE TUBE", "load_yellow", ((R + .28) * math.cos(a), (R + .28) * math.sin(a), .5), ((R + .28) * math.cos(a), (R + .28) * math.sin(a), z - .1), .17, 14))
    return out


LOAD = Load("transition_piece", "Transition piece", (Size("high", "Height", 10, 30, 18, 1), Size("wide", "Diameter", 4, 9, 6.0)), tonnes, make, 30)
