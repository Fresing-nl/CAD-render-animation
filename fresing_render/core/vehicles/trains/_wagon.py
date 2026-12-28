"""What the goods wagons share (task 0905c2): the frame under a body (sole bars, middle beam, cross beams, headstocks, steps, handles, the brake), sheet walls with the dents
of a used wagon, a load that lies loose in it, the writing on its side. x = 0 the body's middle, z = 0 the rail; sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, Part, rect, revolve, rounded, tube, vertex_normals
from ..train_frame import Field, Option
from .body_wagon import _ink, brake, steps
from .gear_goods import along

C = "body"
# what lies in an open one -> (its look, tonnes a cubic metre)
GOODS = {"coal": ("Coal", "coal", .85), "sand": ("Sand", "sand", 1.6), "gravel": ("Gravel", "gravel", 1.6), "ore": ("Iron ore", "ore", 2.4), "soil": ("Soil", "soil", 1.5), "scrap": ("Scrap steel", "scrap", .9), "chips": ("Wood chips", "bark", .3)}


def goods_field(first="coal", ids=tuple(GOODS)):
    return Field("goods", "What lies in it", tuple(Option(i, GOODS[i][0]) for i in sorted(ids, key=lambda i: i != first)), group="Load")


USED = Field("used", "Its sheets", (Option("dents", "Dented from use"), Option("new", "Straight")))


# --------------------------------------------------------------------------------------------- sheets
def patch(name, mat, a, b, c, d, dent=0.0, thick=.006, seed=1, step=.16, zone=None, back=True):
    """A sheet between four corners (a, b below, c, d above b and a; it looks to (b - a) x (d - a)), ``dent`` metres out of true between its edges, with an inner face."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    long, high = max(np.linalg.norm(b - a), np.linalg.norm(c - d)), max(np.linalg.norm(d - a), np.linalg.norm(c - b))
    n, m = (max(2, int(long / step) + 1), max(2, int(high / step) + 1)) if dent > 0 else (2, 2)
    u, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij")
    P = (a * ((1 - u) * (1 - w))[..., None] + b * (u * (1 - w))[..., None] + c * (u * w)[..., None] + d * ((1 - u) * w)[..., None])
    N = np.cross(b - a, d - a)
    N /= np.linalg.norm(N)
    if dent > 0:
        g = np.random.default_rng([7, seed])
        off = np.zeros(u.shape)
        for _k in range(max(3, int(long * high * 2.2))):                    # what fell against it from inside, now and then something from outside
            s = g.uniform(.10, .34)
            off += g.choice([1.0, 1.0, -.7]) * g.uniform(.3, 1) * np.exp(-(((u - g.random()) * long) ** 2 + ((w - g.random()) * high) ** 2) / (2 * s * s))
        off = np.clip(off, -1.3, 1.3) + .55                               # and it bulges as a whole
        edge = np.minimum(1, np.minimum(np.minimum(u, 1 - u) * long, np.minimum(w, 1 - w) * high) / .16)
        P = P + (off * dent * edge)[..., None] * N
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
    V = P.reshape(-1, 3)
    faces = [Part(name, mat, V, T, vertex_normals(V, T))]
    if back:
        W, B = V - N * thick, T[:, ::-1]
        faces.append(Part(name, mat, W, B, vertex_normals(W, B)))
    for p in faces:
        p.zone = zone if zone is not None else p.zone
    return faces


def ribbed(v, name, mat, x0, x1, p, q, pitch=.24, deep=.045, flat=.42, end=.10):
    """A sheet pressed into upright folds between two lines along x, ``p`` and ``q`` = their (y, z), p the lower one on the left: ``deep`` = how far a fold goes in, ``flat`` = its share of the pitch,
    ``end`` = metres left straight at both ends."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    out = np.array([d[1], -d[0]]) * (1 if p[0] >= 0 else -1)              # away from the middle
    k = max(1, round((x1 - x0 - 2 * end) / pitch))
    step = (x1 - x0 - 2 * end) / k
    X, D = [x0], [0.0]
    if v.near:
        for i in range(k):
            a = x0 + end + step * i
            s, f = step * (1 - flat) * .5, step * .10
            X += [a + s - f, a + s, a + step - s, a + step - s + f]
            D += [0, deep, deep, 0]
    X, D = np.array([*X, x1]), np.array([*D, 0.0])
    P = np.concatenate([np.stack([X, c[0] - out[0] * D, c[1] - out[1] * D], 1) for c in (p, q)])
    n = len(X)
    i = np.arange(n - 1)
    T = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])
    f = np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])
    T = T if f[1] * out[0] + f[2] * out[1] > 0 else T[:, ::-1]
    N = np.array([0, *out]) * .004
    return [M.part(name, mat, P, T, 20), M.part(name, mat, P - N, T[:, ::-1], 20)]


def coil(v, r, w, seed=0, straps=3, bare="steel"):
    """A steel coil lying across, its middle at 0: the wound sheet's edges show as rings on its faces, straps round it, the last turn's end."""
    g = np.random.default_rng([31, seed])
    n, e = v.pick(56, 26, 10), .30 if r > .5 else .55 * r
    prof = [(e, -w / 2), (r, -w / 2), (r, w / 2), (e, w / 2)]
    if v.near:                                                           # some turns stand out a little
        k = v.pick(15, 5, 1)
        q = np.linspace(e, r, k + 1)
        off = g.uniform(-.004, .004, k) * (g.random(k) < .7)
        prof = [(a, -w / 2 - o) for a0, a1, o in zip(q[:-1], q[1:], off) for a in (a0, a1)] + [(a, w / 2 - o) for a0, a1, o in zip(q[:-1][::-1], q[1:][::-1], off[::-1]) for a in (a1, a0)]
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = lambda q, y: np.stack([q * np.cos(a), np.full(n, y), q * np.sin(a)], 1)                                              # noqa: E731
    out = [_spun("STEEL COIL", bare, [*prof, prof[0]], ring, n)]
    if v.near:
        for y in np.linspace(-w * .3, w * .3, straps):
            out += [_spun("COIL STRAP", "castiron", [(r + .001, y - .016), (r + .004, y - .016), (r + .004, y + .016), (r + .001, y + .016)], ring, n)]
        t = g.uniform(.6, 2.4)
        out.append(M.slab("COIL END", bare, rect(-.12, 0, .12, .005, 0), SIDE, -w / 2 + .004, w / 2 - .004, 0).moved(_turn(np.pi / 2 - t), (r * np.cos(t), 0, r * np.sin(t))))
        s_ = np.radians(g.uniform(200, 340))
        for y in (-1, 1) if v.close else ():                              # a strap through the eye, a sticker
            out.append(M.slab("COIL LABEL", "plate_white", rect(-.09, -.06, .09, .06, 0), SIDE, *sorted((y * (w / 2 + .005), y * (w / 2 + .006))), 0).moved(t=((r + e) / 2 * np.cos(s_), 0, (r + e) / 2 * np.sin(s_))))
    return out


def _turn(a):
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


def _spun(name, mat, prof, ring, n):
    P = np.concatenate([ring(q, y) for q, y in prof])
    i = np.arange(n)
    j = (i + 1) % n
    T = np.concatenate([np.concatenate([np.stack([k * n + i, k * n + j, k * n + n + j], 1), np.stack([k * n + i, k * n + n + j, k * n + n + i], 1)]) for k in range(len(prof) - 1)])
    return M.part(name, mat, P, T, 34)


def heap(v, x0, x1, half, floor, level, mat, peaks=2, over=.0, free=.11):
    """Goods as they fell: hills under the places they were tipped from, lumps of three sizes; ``level`` = how high they lie in the middle, ``over`` = how much higher a hill may stand, ``free`` = how far a lump's middle keeps from the walls."""
    if mat == "scrap":
        return scrap(v, x0, x1, half, floor, level)
    n, m = v.pick((int((x1 - x0) / .10), 30), (int((x1 - x0) / .30), 10), (6, 4))
    g = np.random.default_rng([11, round(100 * (x1 - x0)), peaks])
    u, w = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    hill = np.abs(np.sin(np.pi * u * peaks)) ** .7
    rise = max(.12, min(.42, (level - floor) * .5))
    Z = level + over * hill * (1 - w * w) - rise * (1 - .55 * hill) * (.35 + .65 * np.abs(w) ** 1.6)
    for size, much in ((.9, .8), (.35, .55), (.14, .4)):
        a, b = max(3, int((x1 - x0) / size)), max(3, int(2 * half / size))
        R = g.random((a + 1, b + 1)) - .5
        ia, ib = u * a * .999, (w + 1) / 2 * b * .999
        i, j = ia.astype(int), ib.astype(int)
        fa, fb = ia - i, ib - j
        fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
        Z += .09 * much * ((R[i, j] * (1 - fa) + R[i + 1, j] * fa) * (1 - fb) + (R[i, j + 1] * (1 - fa) + R[i + 1, j + 1] * fa) * fb)
    P = np.stack([x0 + (x1 - x0) * u, half * w, np.maximum(Z, floor + .02)], 2).reshape(-1, 3)
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    out = [Part("HEAP", mat, P, T, vertex_normals(P, T))]
    if v.close:                                                       # single lumps on top
        k = 420
        q = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]) * .5
        f = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
        at = P[g.integers(0, len(P), k)]
        at[:, 0], at[:, 1] = np.clip(at[:, 0], x0 + free, x1 - free), np.clip(at[:, 1], -half + free, half - free)
        if mat not in ("sand", "bark"):
            R, _r = np.linalg.qr(g.normal(size=(k, 3, 3)))
            R[np.linalg.det(R) < 0, :, 0] *= -1
            L = np.einsum("kij,vj->kvi", R, q) * (g.uniform(.05, .15, (k, 1, 1)) * (1.0 if mat == "coal" else .7)) + at[:, None]
            out.append(M.part("HEAP LUMPS", mat, L.reshape(-1, 3), (f[None] + 8 * np.arange(k)[:, None, None]).reshape(-1, 3), 20))
    return out


def scrap(v, x0, x1, half, floor, level):
    """Cut steel: plates, angles, tubes and beams, thrown in."""
    g = np.random.default_rng([5, round(100 * (x1 - x0))])
    n, m = v.pick(420, 130, 0), 5
    base = [M.slab("HEAP", "rust", [(-half, floor), (half, floor), (half, level - .42), (half * .3, level - .2), (-half * .4, level - .24), (-half, level - .45)], FRONT, x0, x1, 0)]
    for k in range(n):
        a = g.uniform(.25, 1.5)
        x, y = g.uniform(x0 + .35, x1 - .35), g.uniform(-half + .35, half - .35)
        a = min(a, 1.7 * min(x - x0, x1 - x, half - abs(y)))
        z = level - .30 + g.uniform(-.12, .30) * (1 - (abs(y) / half) ** 2)
        t, tilt, roll = g.uniform(0, 6.28), g.normal(0, .22), g.uniform(0, 6.28)
        ct, st, cr, sr = np.cos(tilt), np.sin(tilt), np.cos(roll), np.sin(roll)
        R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]) @ np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        mat = ("rust", "rust", "rust", "castiron", "discrust", "discrust", "wheelrust", "scuffed", "steel", "box_brown", "box_grey", "box_rust", "box_navy")[int(g.integers(0, 13))]
        kind = k % m
        b = g.uniform(.05, .13)
        if kind == 0:
            p = M.slab("SCRAP", mat, rect(-a / 2, -2.4 * b, a / 2, 2.4 * b, 0), TOP, -.004, .004, 0)
        elif kind == 1:
            p = M.slab("SCRAP", mat, [(-b, -b), (b, -b), (b, -b + .012), (-b + .012, -b + .012), (-b + .012, b), (-b, b)], FRONT, -a / 2, a / 2, 0)
        elif kind == 2:
            p = tube("SCRAP", mat, [(-a / 2, 0, 0), (a / 2, 0, 0)], .4 * b, v.pick(10, 6, 4))
        elif kind == 3:
            p = M.slab("SCRAP", mat, [(-b, -b), (b, -b), (b, -b + .012), (.006, -b + .012), (.006, b - .012), (b, b - .012), (b, b), (-b, b), (-b, b - .012), (-.006, b - .012), (-.006, -b + .012), (-b, -b + .012)], FRONT, -a / 2, a / 2, 0)
        else:
            q = np.linspace(-a / 2, a / 2, 6)
            p = tube("SCRAP", mat, [(x_, .16 * a * np.sin(5 * x_ + k), .08 * a * np.cos(4 * x_)) for x_ in q], .018, v.pick(6, 4, 3), spline=v.pick(2, 0, 0))
        p = p.moved(R, (x, y, z))
        base.append(p.moved(t=(0, 0, min(0.0, level + .12 - p.V[:, 2].max()))))        # what would stand up high sinks in
    return base


# --------------------------------------------------------------------------------------------- the frame
def frame(s, v, Y, z, deep=.28, sill=.34, cross=None, side=C, low=None, mid_beam=True, hang=.15, brakes=True, rods=None):
    """Two sole bars whose faces stand at ``Y``, the beam along the middle, cross beams at ``cross``, both ends with their headstocks, and the brake that hangs ``hang`` under the sole bars' tops.
    ``low`` = the sole bar's lower edge as points when it is no straight one."""
    L, r = v.length / 2, v.pick(.003, 0, 0)
    mid = (v.front_x + v.rear_x) / 2
    under = low or [(-L, z - deep), (L, z - deep)]
    edge = lambda x: float(np.interp(x, *np.array(under).T))                                                          # noqa: E731
    s.boxes.append(((2 * L, 2 * Y, .3), (0, 0, z - .15)))
    if not v.near:
        s.both(M.slab("SOLE BAR", side, [*under, (L, z), (-L, z)], SIDE, Y - .06, Y, 0))
        if mid_beam:
            s.box("MIDDLE BEAM", C, (-L, L), (-.2, .2), (z - sill, z - .02), 0, 0)
        return
    s.both(M.slab("SOLE BAR", side, [*under, (L, z), (-L, z)], SIDE, Y - .009, Y, r, seg=1), *[q.moved(t=(0, -.045, 0)) for q in along(list(under), Y, .09, .012, "SOLE BAR FLANGE", side)], *[q.moved(t=(0, -.045, 0)) for q in along([(-L, z - .006), (L, z - .006)], Y, .09, .012, "SOLE BAR FLANGE", side)])
    if mid_beam:
        s.both(M.slab("MIDDLE BEAM", C, rect(-L, z - sill, L, z - .03, 0), SIDE, .180, .190, 0), M.slab("MIDDLE BEAM", C, rect(-L, .12, L, .25, 0), TOP, z - sill - .012, z - sill, 0))
    for x in np.linspace(-L + 1.0, L - 1.0, max(3, round(2 * L / 1.9))) if cross is None else cross:
        h = z - .22
        s.put(M.slab("CROSS BEAM", C, rect(x - .005, h, x + .005, z - .02, 0), SIDE, -Y + .01, Y - .01, 0), M.slab("CROSS BEAM", C, rect(x - .05, h - .008, x + .05, h, 0), SIDE, -Y + .01, Y - .01, 0))
    for px, k in ((v.front_x, 1), (v.rear_x, -1)):
        headstock(s, v, k, px, Y, z, L, r)
    if brakes:
        b = max(1.25, v.low / 2 - .85)
        brake(s, v, L, Y + .235 - .155, Y - .080, z - hang, mid, b, lambda x: edge(x) + .03)
        for sgn in (1, -1):                                             # what the levers' plates and the handwheel hang from
            q, p = mid + sgn * .9, mid + sgn * (b - .35)
            for x in (q - .12, q + .12, q + .28, q + .46, p):
                s.put(M.slab("LEVER BRACKET", C, rect(x - .02, z - hang - .34, x + .02, z - .10, 0), SIDE, *sorted((sgn * (Y - .012), sgn * (Y - .002))), 0))
    s.logo_y = Y


def headstock(s, v, k, px, Y, z, L, r):
    """One end: the beam the buffers are bolted to, the bolster over the bogie with its plate, diagonals, a shunter's step, bar and handle, a lamp's bracket, the rope's hook."""
    e, w = k * L, Y - .005
    lo, hi = min(e, e - k * .014), max(e, e - k * .014)
    s.put(M.slab("END BEAM", C, rect(-w, z - .36, w, z - .002, .012, 2), FRONT, lo, hi, r, seg=1), *[M.slab("END BEAM", C, rect(min(e, e - k * .12), -w, max(e, e - k * .12), w, 0), TOP, a, a + .014, 0) for a in (z - .36, z - .018)])
    if k * px <= L - .5:
        s.put(M.slab("BOLSTER", C, [(-Y + .01, z - .20), (-.62, z - .26), (.62, z - .26), (Y - .01, z - .20), (Y - .01, z - .02), (-Y + .01, z - .02)], FRONT, px - .20, px + .20, r, seg=1),
              revolve("CENTRE PLATE", "greased", [(0, .905), (.18, .905), (.19, z - .22), (0, z - .22)], v.pick(28, 14, 6), "z").moved(t=(px, 0, 0)))
        s.both(tube("FRAME DIAGONAL", C, [(px + k * .20, .19, z - .14), (e - k * .10, Y * .82, z - .14)], .045, v.pick(8, 5, 4)))
    y = -k * (Y - .145)
    s.put(*steps(v, e - k * .30, y, z, C))
    for sgn in (1, -1):
        s.put(tube("BUFFER BAR", "tap_yellow", [(e - k * .03, sgn * .66, z - .33), (e + k * .10, sgn * .66, z - .45), (e + k * .10, sgn * 1.12, z - .45), (e - k * .03, sgn * 1.12, z - .33)], .014, v.pick(9, 5, 4)),
              M.slab("LAMP BRACKET", C, rect(sgn * 1.17 - .035, z - .20, sgn * 1.17 + .035, z + .06, .006, 1), FRONT, min(e, e + k * .008), max(e, e + k * .008), 0))
        s.put(*rope_hook(v, e - k * (.92 if sgn == -k else .55), sgn, Y, z))


def rope_hook(v, x, sgn, Y, z):
    """The cast hook a wagon is pulled by with a rope, yellow, under the sole bar's edge."""
    o = [(-.060, .02), (.060, .02), (.060, -.13), (.095, -.20), (.050, -.255), (-.040, -.235), (-.030, -.205), (.030, -.205), (.045, -.185), (.0, -.13), (-.060, -.10)]
    return [M.slab("ROPE HOOK", "tap_yellow", [(x + a, z - .11 + b) for a, b in o], SIDE, *sorted((sgn * (Y + .012), sgn * (Y + .052))), v.pick(.006, 0, 0), seg=1),
            M.slab("ROPE HOOK PLATE", "tap_yellow", rect(x - .075, z - .20, x + .075, z - .07, .01, 1), SIDE, *sorted((sgn * Y, sgn * (Y + .014))), 0)]


def corner_handles(s, v, x, y, z0, z1, k, sgn, out=.075):
    """A yellow bar on the side and one on the end, where a shunter holds on: ``x`` / ``y`` = the faces they stand on."""
    n = v.pick(9, 5, 4)
    xs, ys = x - k * .16, y - sgn * .16
    s.put(tube("CORNER HANDLE", "tap_yellow", [(xs, y - sgn * .01, z0), (xs, y + sgn * out, z0), (xs, y + sgn * out, z1), (xs, y - sgn * .01, z1)], .013, n),
          tube("CORNER HANDLE", "tap_yellow", [(x - k * .01, ys, z0), (x + k * out, ys, z0), (x + k * out, ys, z1), (x - k * .01, ys, z1)], .013, n))


# --------------------------------------------------------------------------------------------- writing
def write(s, sgn, x, z, y, *lines, mat=None):
    """Lines of fixed text on a side: ``lines`` = (metres to the right of x as one looks at it, metres above z, text, height). Close by only."""
    if not s.v.close:
        return
    R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
    for dx, dz, text, high in lines:
        for p in M.letters(text, high, "white", weight=.15):
            p = _ink(p)
            p.mat = mat or p.mat
            s.put(p.moved(R, (x - sgn * dx, sgn * y, z + dz)))


def rule(s, sgn, x, z, y, *bars):
    """Painted lines: (from right, from above, to right, to above) beside x, z."""
    if s.v.close:
        s.put([_ink(M.slab("LETTERS", "white", rect(min(x - sgn * a, x - sgn * c), z + b, max(x - sgn * a, x - sgn * c), z + d, 0), SIDE, *sorted((sgn * y, sgn * (y + .0012))), 0)) for a, b, c, d in bars])


def load_table(s, sgn, x, z, y, tonnes=(44, 52, 60, 70), tare=22.0):
    """What it may carry on lines of the classes A to D, in its frame; ``x``, ``z`` = its lower left corner."""
    w, h, n = .150, .085, 4
    t = .007
    rule(s, sgn, x, z, y, (0, 0, w * (n + 1), t), (0, h, w * (n + 1), h + t), (w, 2 * h, w * (n + 1), 2 * h + t), (0, 3 * h - h, w, 2 * h + t), (w, 3 * h, w * (n + 1), 3 * h + t),
         *[(w * k, 0 if k else 0, w * k + t, 3 * h if k else 2 * h) for k in range(n + 2)])
    write(s, sgn, x, z, y, (.035, h + .020, "S", .048), (.018, .020, "120", .048), (w * 2.1, .020, "00.0", .048), *[(w * (k + 1) + .050, 2 * h + .020, "ABCD"[k], .048) for k in range(n)], *[(w * (k + 1) + .020, h + .020, f"{t_ - tare * 0:.0f}.0"[:4], .042) for k, t_ in enumerate(tonnes)])


def number(s, sgn, x, z, y, high=.12, wide=1.55, ink="auto"):
    s.put(words.strip("number", high, wide, (x, sgn * y, z), (0, sgn, 0), ink, name="WAGON NUMBER", lift=.002))


def owner(s, sgn, x, z, y, high=.09, wide=1.3, ink="auto"):
    """The name one types (nothing stands there until then)."""
    s.put(words.strip("name", high, wide, (x, sgn * y, z), (0, sgn, 0), ink, name="WAGON NAME", lift=.002))


def small_print(s, sgn, x, z, y, whole, tare, sort):
    """Length, empty weight and the sort's letters, under the number: ``x`` = its left end."""
    write(s, sgn, x, z, y, (0, 0, sort, .070), (.62, 0, f"{whole:.2f} M", .048), (1.16, 0, f"{tare * 1000:.0f} KG", .048))
    rule(s, sgn, x, z, y, (.56, .020, .60, .026), (1.02, .020, 1.08, .026), (1.12, -.020, 1.12 + .52, -.014), (1.12, .068, 1.12 + .52, .074), (1.12, -.020, 1.126, .074), (1.634, -.020, 1.64, .074))


def inspection(s, sgn, x, z, y):
    """The small frames of the workshop: when it was last looked at."""
    rule(s, sgn, x, z, y, (0, 0, .36, .005), (0, .15, .36, .155), (0, 0, .005, .155), (.355, 0, .36, .155), (0, .075, .36, .080), (.12, 0, .125, .155))
    write(s, sgn, x, z, y, (.02, .095, "REV", .030), (.14, .095, "05.26", .030), (.02, .020, "6", .030), (.14, .020, "FR 26", .030))


__all__ = [n for n in dir() if not n.startswith("__")]
_ = (Part, TOP, rounded)
