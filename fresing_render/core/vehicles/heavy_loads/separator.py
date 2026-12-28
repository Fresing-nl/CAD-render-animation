"""A separator of a gas plant: a drum with round ends, its front half on a steel frame with pipes, its back half free."""
from ._kit import STEEL, Load, Size, lying, math, near, np, pipe, rbox
from .column import _domed


def tonnes(v):
    return STEEL * v["long"] * math.pi * v["wide"] * (.016 + v["wide"] * .008) * 1.3 + 1.1 * v["long"]


def _beam(name, mat, a, b, h, w) -> list:
    """An I-beam between two points at one height, its foot at their height."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
    L, m, t = float(np.abs(b - a).max()), (a + b) / 2, .03
    size = (lambda x, y, z: (x, y, z)) if along_x else (lambda x, y, z: (y, x, z))
    return [rbox(name, mat, size(L, w, t), (m[0], m[1], a[2] + t / 2), .004, 1), rbox(name, mat, size(L, w, t), (m[0], m[1], a[2] + h - t / 2), .004, 1),
            rbox(name, mat, size(L - .004, .02, h - 2 * t), (m[0], m[1], a[2] + h / 2), 0, 0)]


def make(v):
    L, R = v["long"], v["wide"] / 2
    zc = R + .62                                                      # its middle over the frame's foot
    P = _domed(R, L)
    out = [lying("DRUM", "load_wrap", P, 80).moved(t=(0, 0, zc))]
    x0, x1, half, h = L * .02, L * .46, R * .72, .40                  # the frame under its front half
    for s in (1, -1):
        out += _beam("FRAME BEAM", "load_steel", (x0, s * half, 0), (x1, s * half, 0), h, .30)
    n = max(3, round((x1 - x0) / 1.6))
    for k in range(n + 1):
        x = x0 + .16 + (x1 - x0 - .32) * k / n
        out += _beam("FRAME CROSS BEAM", "load_steel", (x, -half + .15, .02), (x, half - .15, .02), h - .04, .2)
    a = np.radians(np.linspace(228, 312, 15))
    for x in (x0 + .9, x1 - 1.1 - R * .35):                           # two saddles welded on the frame
        top = [(R * 1.004 * math.cos(t), zc + R * 1.004 * math.sin(t)) for t in a]
        for q, wide in ((-.16, .03), (.16, .03), (0, .03)):
            for i in range(len(top) - 1):
                (y, z), (y1, z1) = top[i], top[i + 1]
                m, c = (z + z1) / 2, (y + y1) / 2
                out.append(rbox("DRUM SADDLE", "load_steel", (wide, abs(y1 - y) + .002, m - h), (x + q, c, h + (m - h) / 2), 0, 0))
        out.append(rbox("SADDLE FOOT", "load_steel", (.5, 2 * abs(top[0][0]) + .1, .03), (x, 0, h + .015), .004, 1))
    for k, (x, w) in enumerate(((-L * .36, .26), (-L * .18, .16), (L * .05, .34), (L * .24, .16), (L * .36, .22))):        # nozzles on top
        A, B = np.array([x, 0, zc + R - .05]), np.array([x, 0, zc + R + .42])
        d = np.array([0, 0, 1.0])
        out.append(pipe("NOZZLE", "load_wrap", A, B, w))
        out.append(pipe("NOZZLE FLANGE", "load_steel", B - d * .05, B + d * .01, w * 1.55, 24))
        if near():
            out.append(pipe("NOZZLE COVER", "load_yellow" if k % 2 else "load_steel", B + d * .011, B + d * .05, w * 1.5, 24))
            for q in range(8):
                t = math.pi * (q + .5) / 4
                at = B + np.array([math.cos(t), math.sin(t), 0]) * w * 1.3
                out.append(pipe("NOZZLE BOLT", "steel", at - d * .07, at + d * .08, .014, 6))
    out.append(pipe("MANHOLE", "load_wrap", (-L / 2 + .05, 0, zc), (-L / 2 - .30, 0, zc), .36, 32))
    out.append(pipe("MANHOLE COVER", "load_steel", (-L / 2 - .30, 0, zc), (-L / 2 - .36, 0, zc), .50, 32))
    y = -half - .05                                                   # pipes and valves along the frame
    for z, r in ((h + .28, .11), (h + .62, .08)):
        out.append(pipe("PIPE", "load_grey", (x0 + .3, y, z), (x1 - .3, y, z), r, 18))
        for x in np.arange(x0 + .8, x1 - .5, 1.7):
            out.append(rbox("PIPE SUPPORT", "load_steel", (.08, .26, z - r - h), (x, y, h + (z - r - h) / 2), .004, 1))
    x = (x0 + x1) / 2
    for q in (-.9, .7):
        out.append(rbox("VALVE", "load_yellow", (.42, .36, .36), (x + q, y, h + .28), .05, 2))
        out.append(pipe("VALVE STEM", "steel", (x + q, y, h + .42), (x + q, y - .30, h + .86), .03, 12))
        out.append(pipe("VALVE WHEEL", "load_red", (x + q, y - .30, h + .86), (x + q, y - .325, h + .90), .19, 24))
    out.append(rbox("CONTROL BOX", "load_grey", (.8, .35, 1.3), (x1 - .7, half + .02, h + .67), .02, 2))
    for x in (-L * .30, L * .30):                                     # what it is lifted by
        for s in (1, -1):
            out.append(pipe("TRUNNION", "load_yellow", (x, s * (R - .1), zc + .2), (x, s * (R + .30), zc + .2), .16))
            out.append(pipe("TRUNNION PLATE", "load_yellow", (x, s * (R + .30), zc + .2), (x, s * (R + .34), zc + .2), .24, 28))
    return out


LOAD = Load("separator", "Separator", (Size("long", "Length", 7, 24, 14), Size("wide", "Diameter", 2, 5, 3.6)), tonnes, make, 65)
