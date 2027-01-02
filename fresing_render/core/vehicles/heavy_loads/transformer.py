"""A large transformer: a ribbed tank on skids, coolers at its sides, an oil vessel and high insulators on top."""
from ._kit import Load, Size, lying, near, pipe, rbox, revolve


def tonnes(v):
    return 2.35 * v["long"] * v["wide"] * v["high"] * .72


def make(v):
    L, W, H = v["long"], v["wide"], v["high"]
    g, out = "load_green", []
    base = .30
    for s in (1, -1):                                                 # skids along, plates across
        out.append(rbox("SKID", "load_steel", (L * .96, .42, base), (0, s * W * .30, base / 2), .015, 1))
    tank = H * .72
    body = W * .62
    out.append(rbox("TANK", g, (L * .90, body, tank), (0, 0, base + tank / 2), .05, 2))
    out.append(rbox("TANK EDGE", g, (L * .92, body + .16, .10), (0, 0, base + tank * .93), .01, 1))
    out.append(rbox("TANK FLOOR", g, (L * .93, W * .74, .06), (0, 0, base + .03), .006, 1))
    n = max(4, round(L / .8))
    for k in range(n):
        x = (k + .5) / n * L * .88 - L * .44
        for s in (1, -1):
            out.append(rbox("TANK RIB", g, (.05, .14, tank * .84), (x, s * (body / 2 + .06), base + tank * .48), .008, 1))
    m = max(2, int(L / 2.2))
    for s in (1, -1):                                                 # coolers: stacks of thin panels
        for k in range(m):
            x = (k + .5) / m * L * .86 - L * .43
            y0, deep = body / 2 + .30, W / 2 - body / 2 - .32
            q = 16 if near() else 1
            for i in range(q):
                w = L * .86 / m - .3
                out.append(rbox("COOLER", "load_grey", ((w / q) * .55 if q > 1 else w, deep, tank * .70), (x + (i + .5) * w / q - w / 2, s * (y0 + deep / 2), base + tank * .52), .01, 1 if near() else 0))
            for z in (base + tank * .20, base + tank * .84):
                out.append(pipe("COOLER PIPE", "load_grey", (x, s * (body / 2 - .05), z), (x, s * (W / 2 - .06), z), .085, 14))
    top = base + tank
    R = H * .10                                                       # the oil vessel
    P = [(0, -L * .22), (R * .8, -L * .22), (R, -L * .22 + .06), (R, L * .22 - .06), (R * .8, L * .22), (0, L * .22)]
    out.append(lying("OIL VESSEL", g, P, 32).moved(t=(-L * .12, -body * .30, top + R + .45)))
    for x in (-L * .26, L * .02):
        out.append(rbox("VESSEL FOOT", g, (.14, R * 1.5, .5), (x, -body * .30, top + .25), .01, 1))
    high = H - top
    for k in range(3):                                                # the insulators
        x = (k - 1) * L * .24 + L * .06
        prof = [(0, 0), (.20, 0), (.20, .14)]
        sheds = 11 if near() else 1
        z = .14
        d = (high - .30) / sheds
        for _ in range(sheds):
            prof += [(.105, z), (.105, z + d * .45), (.19, z + d * .55), (.105, z + d * .95)]
            z += d
        prof += [(.06, z), (.06, high - .04), (0, high - .04)]
        out.append(revolve("INSULATOR", "load_red", prof, 24, "z", 30).moved(t=(x, body * .22, top)))
        out.append(revolve("INSULATOR CAP", "alu", [(0, high - .10), (.09, high - .10), (.09, high), (0, high)], 16, "z", 30).moved(t=(x, body * .22, top)))
    out.append(rbox("CONTROL BOX", "load_grey", (.9, .35, 1.5), (L * .45 + .16, 0, base + tank * .45), .02, 2))
    for sx in (1, -1):                                                # jacking lugs at its corners
        for s in (1, -1):
            out.append(rbox("JACK LUG", g, (.36, .30, .22), (sx * L * .40, s * (body / 2 + .16), base + .42), .01, 1))
    return out


LOAD = Load("transformer", "Transformer", (Size("long", "Length", 5, 13, 9), Size("wide", "Width", 2.6, 5, 3.8), Size("high", "Height", 3.2, 6, 4.8)), tonnes, make, 50)
