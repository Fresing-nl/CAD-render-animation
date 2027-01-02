"""The head of a tunnel machine: its shield, lying, and the wheel with cutters at its front."""
from ._kit import FRONT, Load, Size, bolts, lying, math, near, np, pipe, rbox, revolve, slab


def tonnes(v):
    return .62 * math.pi / 4 * v["wide"] ** 2 * v["long"] * 1.9


def make(v):
    L, R = v["long"], v["wide"] / 2
    f, b = L / 2, -L / 2
    t = max(.06, R * .02)
    out = [lying("SHIELD", "load_white", [(R, b), (R, f - .9), (R - .3, f - .9), (R - .3, f - 1.4), (R - t, f - 1.4), (R - t, b)], 96),
           lying("SHIELD EDGE", "load_steel", [(R + .015, f - .9), (R + .015, f - .72), (R - .28, f - .72), (R - .28, f - .9)], 96),
           lying("SHIELD WALL", "load_grey", [(0, f - 1.5), (R - t - .01, f - 1.5), (R - t - .01, f - 1.7), (0, f - 1.7)], 64)]
    # the cutting wheel: a rim, eight spokes, plates between them with openings
    w0, w1, rim = f - .70, f - .12, R - .02
    out.append(lying("WHEEL RIM", "load_red", [(rim, w0), (rim, w1 - .08), (rim - .09, w1), (rim - .45, w1), (rim - .45, w0)], 96))
    n = 8
    r0 = R * .2
    out.append(lying("WHEEL HUB", "load_red", [(0, w0), (r0, w0), (r0, w1 + .02), (r0 * .8, w1 + .12), (0, w1 + .12)], 40))
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        M = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        half = R * .085
        out.append(rbox("WHEEL SPOKE", "load_red", (w1 - w0, rim - .4 - r0 + .06, 2 * half), ((w0 + w1) / 2, (rim - .4 + r0) / 2, 0), .02, 2).moved(M))
        g = math.pi / n
        ring_ = lambda r, u0, u1, q=7: [(r * math.cos(u), r * math.sin(u)) for u in np.linspace(u0, u1, q)]                    # noqa: E731
        u0 = math.asin(half / (R * .45))
        P = [*ring_(R * .45, u0, 2 * g - u0), *reversed(ring_(R * .80, half / (R * .80), 2 * g - half / (R * .80)))]
        out.append(slab("WHEEL PLATE", "load_red", P, FRONT, w0 + .1, w1 - .06, .01 if near() else 0).moved(M))
        cut = max(3, round((rim - .6 - r0) / .42))
        for q in range(cut):                                          # disc cutters in the spokes
            r = r0 + .30 + (rim - .55 - r0) * q / cut
            if near():
                out.append(rbox("CUTTER BOX", "load_steel", (.06, .24, half * 1.3), (w1 + .01, r, 0), .01, 1).moved(M))
            disc = revolve("CUTTER", "steel", [(0, -.03), (.13, -.03), (.17, -.008), (.17, .008), (.13, .03), (0, .03)], 24, "y", 20)
            out.append(disc.moved(t=(w1 + .02, r, 0)).moved(M))
        for q in range(4 if near() else 0):                           # scrapers along its edges
            r = R * (.5 + .11 * q)
            out.append(rbox("SCRAPER", "load_steel", (.10, .18, .05), (w1 + .02, r, half + .02), .006, 1).moved(M))
    # behind the wall: the ring of jacks that push it on, the drive
    m = max(12, round(2 * math.pi * R / 1.1))
    for k in range(m):
        a = 2 * math.pi * (k + .5) / m
        y, z = (R - t - .26) * math.cos(a), (R - t - .26) * math.sin(a)
        out.append(pipe("PUSH JACK", "load_yellow", (f - 1.72, y, z), (b + .75, y, z), .125, 14))
        out.append(pipe("PUSH ROD", "chrome", (b + .75, y, z), (b + .32, y, z), .085, 14))
        out.append(pipe("PUSH SHOE", "load_steel", (b + .32, y, z), (b + .22, y, z), .19, 14))
    out.append(lying("DRIVE RING", "load_grey", [(R * .30, f - 1.7), (R * .56, f - 1.7), (R * .56, f - 2.4), (R * .30, f - 2.4)], 48))
    for k in range(10):
        a = 2 * math.pi * k / 10
        y, z = R * .44 * math.cos(a), R * .44 * math.sin(a)
        out.append(pipe("DRIVE MOTOR", "load_green", (f - 2.4, y, z), (max(b + .9, f - 3.6), y, z), R * .07, 20))
    if near():
        out.append(bolts("RING BOLTS", [(f - 1.71, R * .53 * math.cos(a), R * .53 * math.sin(a)) for a in 2 * math.pi * np.arange(40) / 40], "-x", .02, .03))
    return out


LOAD = Load("tunnel_head", "Tunnel machine head", (Size("wide", "Diameter", 3, 12, 6.6), Size("long", "Length", 4, 12, 6.0)), tonnes, make, 80)
