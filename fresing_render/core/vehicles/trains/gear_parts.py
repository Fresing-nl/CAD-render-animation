"""What a bogie is put together from when one stands in the pit under it (task 0905h): box beams with their weld beads, motor, coupling, gear case with its torque arm, brake disc and
caliper, the magnet brake, links with bushed eyes, cables that end in glands. Each function gives a list of parts; everything has a place of its own, nothing is hung in the air.
For any bogie: say where. x forward, y left, z up, metres. "Local" = its axis is y and its middle 0; ``lay`` puts it there. Sizes: ``tasks/1024/f/REF.md`` rows 51 – 81."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import SIDE, bar, circle, cross, m3, rbox, revolve, rounded, tube

B = "bogiegrey"
TO_X = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])          # what lies along y lies along x
HALF = np.diag([-1.0, -1.0, 1.0])                                  # half a turn: the second motor looks the other way
V3 = lambda *p: np.array(p, float)                                 # noqa: E731


def lay(ps, t=(0, 0, 0), R=None):
    return [p.moved(R, t) for p in ps]


def along(t):
    """The turn that lays y along ``t``."""
    t = np.asarray(t, float) / np.linalg.norm(t)
    a = V3(0, 0, 1) if abs(t[2]) < .9 else V3(1, 0, 0)
    x = np.cross(t, a)
    x /= np.linalg.norm(x)
    return np.stack([x, t, np.cross(x, t)], 1)


def half_turned(ps):
    """These and the same turned by half a turn: a bogie with two motors."""
    return [*ps, *(p.moved(HALF) for p in ps)]


def four(ps):
    """One quarter's parts at all four corners."""
    return [q for p in ps for q in (p, p.mirrored(), p.moved(HALF), p.mirrored().moved(HALF))]


def mirror(ps):
    return [q for p in ps for q in (p, p.mirrored())]


# --------------------------------------------------------------------------------------------- steel
def bead(pts, r=.0055, step=.0135, closed=False, mat=B):
    """A weld laid along a line: scale upon scale."""
    P = np.asarray(pts, float)
    P = np.concatenate([P, P[:1]]) if closed else P
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(d) > 1e-6])
    P, d = P[keep], d[keep]
    n = max(4, int(d[-1] / step))
    s = np.linspace(0, d[-1], n + 1)
    Q = np.stack([np.interp(s, d, P[:, k]) for k in range(3)], 1)
    k = np.where(np.arange(len(Q)) % 2, 1.0, .74) * r
    return [tube("WELD BEAD", mat, Q, k, 4)]


def web(outline, y0, y1, lip=.014, inset=.016, holes=(), name="BOGIE SIDE", mat=B, frame=SIDE, bead_on=(1, -1)):
    """A welded box beam seen from the side: two webs set back between a belt of thicker plate all round, a bead in each inner corner. ``holes`` = outlines cut through a web, with a ring."""
    o = M._ccw(np.asarray(outline, float))
    small = M.grown(o, -lip)
    out = [M.slab("BOGIE FLANGE", mat, o, frame, y0, y1, .0035, holes=[small], seg=2),
           M.slab(name, mat, M.grown(o, -lip * .6), frame, y0 + inset, y1 - inset, 0, holes=[h for h in holes])]
    F = np.asarray(frame, float)
    for k, w in ((-1, y0 + inset), (1, y1 - inset)):
        if k in bead_on:
            out += bead(np.concatenate([M.grown(o, -lip - .002), np.full((len(M.grown(o, -lip - .002)), 1), w + k * .0015)], 1) @ F.T, closed=True)
        for h in holes:
            out.append(M.slab("HOLE RING", mat, M.grown(h, .011), frame, *sorted((w - k * .004, w + k * .006)), .002, holes=[h], seg=1))
    return out


def plate(name, outline, frame, w0, w1, holes=(), r=.0025, mat=B, seg=1):
    return [M.slab(name, mat, outline, frame, w0, w1, min(r, abs(w1 - w0) * .4), holes=holes, seg=seg)]


def eye_plate(pin, base0, base1, r, across, w, thick, hole=0.0, name="BRACKET", mat=B, weld=True):
    """A lug: from the round about its ``pin`` straight down to its foot ``base0`` – ``base1``; ``across`` = along the pin, ``w`` = where on it the plate's middle lies."""
    pin, b0, b1, a = (np.asarray(q, float) for q in (pin, base0, base1, across))
    a = a / np.linalg.norm(a)
    u = b1 - b0
    u = u - (u @ a) * a
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    if (pin - b0) @ v < 0:
        u, b0, b1 = -u, b1, b0
        v = np.cross(a, u)
    F = np.stack([u, v, a], 1)
    P0, P1 = ((q - pin) @ F for q in (b0, b1))
    hull = m3.CrossSection([circle(0, 0, r, 24)]) + m3.CrossSection([M._ccw([(P0[0], P0[1]), (P1[0], P1[1]), (P1[0], P1[1] + .004), (P0[0], P0[1] + .004)])])
    o = np.asarray(max(hull.hull().to_polygons(), key=len))
    out = [M.slab(name, mat, o, F, w - thick / 2, w + thick / 2, min(.003, thick * .3), holes=[circle(0, 0, hole, 20)] if hole else (), seg=1).moved(t=pin)]
    if weld:
        for k in (1, -1):
            q = np.array([[P0[0] + .004, P0[1] + .003, w + k * (thick / 2 + .001)], [P1[0] - .004, P1[1] + .003, w + k * (thick / 2 + .001)]])
            out += bead(q @ F.T + pin, .0045)
    return out


def clevis(pin, base0, base1, r, across, gap, thick=.014, name="BRACKET", mat=B, hole=0.0):
    """Two lugs with a ``gap`` between them for an eye."""
    return [p for k in (1, -1) for p in eye_plate(pin, base0, base1, r, across, k * (gap + thick) / 2, thick, hole, name, mat)]


def stud(at, across, r, long, mat="zinc"):
    """The bolt through an eye: a head on one side, washer, nut and thread on the other."""
    a = np.asarray(across, float) / np.linalg.norm(across)
    at = np.asarray(at, float)
    p, q = at + a * long / 2, at - a * long / 2
    return [tube("PIN", mat, [q - a * r * 1.5, p], r, 12), *M.bolt(p - a * r * .1, a, r * 1.9, mat), *M.bolt(q + a * r * .1, -a, r * 1.9, mat)]


def link(name, a, b, r, eye, wide, across=(0, 1, 0), mat="castiron", pins=True, reach=None, ends=(None, None)):
    """A rod between two eyes with rubber in them; ``across`` = along both pins (``ends`` = one of its own for an end), ``wide`` = an eye's length along it, ``reach`` = the pin's."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    q = eye * .72
    s = [q, q + eye * .55, L - q - eye * .55, L - q]
    out = [tube(name, mat, [a + t * k for k in (s[0], s[0] + .002, s[1], s[1] + .004, s[2] - .004, s[2], s[3] - .002, s[3])], np.array([r * 1.45, r * 1.45, r * 1.05, r, r, r * 1.05, r * 1.45, r * 1.45]), 18)]
    for p, own in ((a, ends[0]), (b, ends[1])):
        out += bush(p, own or across, eye, wide, name + " EYE", mat, reach if pins else 0)
    return out


def bush(at, across, eye, wide, name="EYE", mat="castiron", reach=None):
    """An eye: a ring, rubber in it, a sleeve, its bolt."""
    h = wide / 2
    R = along(across)
    out = [M._revolved(name, mat, [(eye * .70, -h), (eye * .95, -h), (eye, -h * .88), (eye, h * .88), (eye * .95, h), (eye * .70, h)], 28),
           M._revolved(name + " RUBBER", "rubber", [(eye * .34, -h * 1.10), (eye * .52, -h * 1.10), (eye * .72, -h * .90), (eye * .72, h * .90), (eye * .52, h * 1.10), (eye * .34, h * 1.10)], 24)]
    out = lay(out, at, R)
    return out + (stud(at, across, eye * .34, reach or wide * 1.25) if reach != 0 else [])


def damper(name, a, b, r, across=(0, 1, 0), wide=.05, share=.52, mat="greypaint", reach=None):
    """A hydraulic damper with its dust tube, bright rod and two bushed eyes. ``a`` = the thick end."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t, eye = (b - a) / L, r * .92
    R, e = along(t), eye * .8
    m = L * share
    out = [M.turned(name, mat, [(0, e), (r * .80, e), (r * .96, e + .006), (r * .96, m - .02), (r * .80, m - .012), (0, m - .012)], 28),
           M.turned(name + " TUBE", mat, [(0, m + .030), (r * 1.10, m + .030), (r * 1.14, m + .036), (r * 1.14, L - e - .012), (r * 1.04, L - e), (0, L - e)], 28),
           M.turned(name + " ROD", "chrome", [(0, m - .02), (r * .42, m - .02), (r * .42, m + .05), (0, m + .05)], 16),
           M.turned(name + " BAND", "zinc", [(r * .9, m * .45), (r * 1.0, m * .45), (r * 1.0, m * .45 + .014), (r * .9, m * .45 + .014)], 28)]
    out = lay(out, a, R)
    for p in (a, b):
        out += bush(p, across, eye, wide, name + " EYE", "castiron", reach)
    return out


def coil(name, at, r, wire, z0, z1, turns, mat="blackpaint"):
    """A coil spring with its ends ground flat, rubber under it."""
    n = int(turns * (14 if wire < .008 else 20))
    a = np.linspace(0, 2 * math.pi * turns, n + 1)
    rise = np.clip((a / a[-1] - .5 / turns * .8) / (1 - .8 / turns), 0, 1)
    P = np.stack([at[0] + (r - wire) * np.cos(a), at[1] + (r - wire) * np.sin(a), z0 + wire * .9 + (z1 - z0 - 1.8 * wire) * rise], 1)
    ring = [(r * .45, z0 - .012), (r * 1.06, z0 - .012), (r * 1.06, z0), (r * .45, z0)]
    return [tube(name, mat, P, wire, 7 if wire < .008 else 9), revolve(name + " SEAT", "rubber", ring, 30, "z", closed=True).moved(t=(at[0], at[1], 0))]


# --------------------------------------------------------------------------------------------- cables
def gland(at, to, r, mat="alu"):
    """The screwed gland a cable leaves a box by. ``to`` = the cable's way."""
    R = M._turn(to)
    hexa = lambda k: circle(0, 0, r * k, 6)                                                       # noqa: E731
    return [M.slab("CABLE GLAND", mat, hexa(1.95), M.FLAT, 0, r * .9, .001, seg=1).moved(R, at), revolve("CABLE GLAND", mat, [(0, 0), (r * 1.45, 0), (r * 1.45, r * 1.5), (r * 1.18, r * 2.3), (0, r * 2.3)], 14, "z").moved(R, at)]


def cable(pts, r=.009, ends=("gland", "gland"), clips=(), mat="hose", name="CABLE", n=9):
    """A cable or hose through points: each end in a gland ("gland"), a pressed hose end ("hose"), a lug ("lug") or as it is (None). ``clips`` = (which point, the way out of what holds it)."""
    P = np.asarray(pts, float)
    Q = M.through(P, .022)
    out = [tube(name, mat, Q, r, n)]
    for e, p, q in ((ends[0], Q[0], Q[1]), (ends[1], Q[-1], Q[-2])):
        t = (q - p) / np.linalg.norm(q - p)
        if e == "gland":
            out += gland(p - t * r * .4, t, r)
        elif e == "hose":
            out += [tube("HOSE END", "zinc", [p - t * .002, p + t * .030], r * 1.32, 12), M.slab("HOSE NUT", "zinc", circle(0, 0, r * 1.75, 6), M.FLAT, -.016, .000, .001, seg=1).moved(M._turn(t), p)]
        elif e == "lug":
            out += [tube("CABLE LUG", "copper", [p - t * .004, p + t * .030], r * 1.18, 10), tube("CABLE BOOT", "rubber", [p + t * .026, p + t * .058], r * 1.3, 10)]
    for k, out_ in clips:
        i = int(np.argmin(np.linalg.norm(Q - P[k], axis=1)))
        t = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]
        out += saddle(Q[i], t, out_, r)
    return out


def saddle(at, way, out_, r):
    """A clamp round a cable with the screw that holds it on the plate behind (``out_`` points away from the plate)."""
    o = np.asarray(out_, float)
    t = np.asarray(way, float) - np.asarray(way, float) @ o * o
    t /= np.linalg.norm(t)
    u = np.cross(o, t)
    F = np.stack([u, o, t], 1)
    ring = [(-r * 1.25, -r * 1.05), *circle(0, 0, r * 1.25, 9, 180, 0), (r * 1.25, -r * 1.05), (r * 1.25 + .024, -r * 1.05), (r * 1.25 + .024, -r * 1.05 + .004), (r * 1.25 + .003, -r * 1.05 + .004), *circle(0, 0, r * 1.25 + .003, 9, 0, 180), (-r * 1.25 - .003, -r * 1.05)]
    return [M.slab("CABLE CLIP", "galv", ring, F, -.010, .010, 0).moved(t=at), *M.bolt(np.asarray(at) + u * (r * 1.25 + .013) - o * (r * 1.05 - .004), o, .008, washer=False)]


def three_leads(a, b, way, r=.013, rings=("tap_red", "tap_yellow", "plate_white"), side=(0, 1, 0), pitch=.044, mid=(), ends=("gland", "gland")):
    """Three phase leads side by side from ``a`` to ``b`` by the points ``mid``; a coloured ring on each."""
    out, s = [], np.asarray(side, float)
    for k, m in zip((-1, 0, 1), rings):
        P = [np.asarray(p, float) + s * k * pitch for p in (a, *mid, b)]
        out += cable(P, r, ends, name="PHASE LEAD")
        q = M.through(P, .02)
        out.append(tube("LEAD RING", m, [q[3], q[4]], r * 1.10, 10))
    return out


def braid(a, b, sag, wide=.025, thick=.005, n=9, mat="copper", bow=(0, 0, -1), across=None):
    """A flat braided strap with a lug bolted down at each end."""
    a, b, w = np.asarray(a, float), np.asarray(b, float), np.asarray(bow, float)
    s = np.linspace(0, 1, n)
    P = a + (b - a) * s[:, None] + w * (4 * sag * s * (1 - s))[:, None]
    up = np.cross(b - a, across) if across is not None else w
    o = [(-thick / 2, -wide / 2), (thick / 2, -wide / 2), (thick / 2, wide / 2), (-thick / 2, wide / 2)]
    out = [bar("EARTH STRAP", mat, P, o, up)]
    for p, q in ((P[0], P[1]), (P[-1], P[-2])):
        t = (q - p) / np.linalg.norm(q - p)
        out.append(bar("STRAP LUG", "zinc", [p - t * .012, p + t * .026], [(-thick, -wide * .56), (thick, -wide * .56), (thick, wide * .56), (-thick, wide * .56)], up))
    return out


# --------------------------------------------------------------------------------------------- the drive
def motor(L, R, fins="along", feet=(), count=30, free=(), shafts=(1,), name="MOTOR"):
    """Local: the shaft leaves at + (``shafts`` (1, −1): at both ends). ``fins`` "along" = cast fins that run along it, "round" = rings. ``free`` = angles (degrees, from, to) without fins: feet, terminal box."""
    c, h = R * .87, L / 2
    e = min(.070, L * .13)                                          # an end shield's length
    out = [M.turned(name, "chassis", [(0, -h + e), (c, -h + e), (c, h - e), (0, h - e)], 56)]
    if fins == "along":
        a, long = [], L - 2 * e - .012
        for t in np.arange(0, 360, 360 / count):
            if any(lo <= (t - lo_) % 360 + lo_ <= hi for lo, hi in free for lo_ in (lo,)):
                continue
            q = math.radians(t)
            f = M.slab("MOTOR FIN", "chassis", [(-.0045, 0), (.0045, 0), (.0030, R - c + .006), (-.0030, R - c + .006)], np.stack([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]], 1).astype(float), -long / 2, long / 2, 0)
            a.append(f.moved(t=(c - .006, 0, 0)).moved([[math.cos(q), 0, -math.sin(q)], [0, 1, 0], [math.sin(q), 0, math.cos(q)]]))
        out += a
    else:
        n = max(6, int((L - 2 * e) / .028))
        for y in np.linspace(-h + e + .016, h - e - .016, n):
            out.append(M._revolved("MOTOR FIN", "chassis", [(c - .004, y - .005), (R - .002, y - .0032), (R, y), (R - .002, y + .0032), (c - .004, y + .005)], 40))
    for k in (1, -1):                                               # end shields: a rim with its bolts, a dished face with ribs, the bearing's cap
        g = [M.turned("MOTOR END", "chassis", [(0, h - e), (R * .985, h - e), (R, h - e + .004), (R, h - e + .024), (R * .97, h - e + .028), (R * .90, h - e + .030), (R * .80, h - .020), (R * .46, h - .006), (R * .46, h + .002), (0, h + .002)], 56),
             M.turned("BEARING CAP", "castiron", [(0, h), (R * .36, h), (R * .38, h + .003), (R * .38, h + .012), (R * .34, h + .016), (0, h + .016)], 32)]
        g += M.around(lay(M.bolt((0, 0, 0), (0, 1, 0), .012), (R * .94, h - e + .028, 0)), 10, .2)
        g += M.around(lay(M.bolt((0, 0, 0), (0, 1, 0), .008, washer=False), (R * .31, h + .015, 0)), 6)
        rib = M.slab("MOTOR RIB", "chassis", [(R * .40, h - e + .010), (R * .86, h - e + .010), (R * .86, h - e + .036), (R * .78, h - .012), (R * .44, h + .003), (R * .40, h + .003)], np.array([[1., 0, 0], [0, 1., 0], [0, 0, 1.]]), -.005, .005, .002, seg=1)
        g += M.around([rib], 8, .2 + math.pi / 10)
        g.append(M.turned("GREASE NIPPLE", "brass", [(0, 0), (.005, 0), (.005, .008), (.003, .012), (0, .016)], 8).moved(t=(0, h + .014, R * .20)))
        out += g if k > 0 else [p.moved(np.diag([1., -1, 1])) for p in g]
    for k in shafts:
        out.append(tube("MOTOR SHAFT", "worn", [(0, k * (h + .010), 0), (0, k * (h + .036), 0)], R * .20, 24))
    return out


def screen(L, R, k=-1):
    """The air intake at a motor's end away from the shaft: a hood with a grille, the speed pickup in its middle."""
    h = L / 2
    out = [M.turned("MOTOR HOOD", "chassis", [(R * .70, h - .030), (R * .74, h - .030), (R * .74, h + .040), (R * .70, h + .046), (R * .30, h + .046), (R * .30, h + .040), (R * .70, h + .036)], 48),
           M.turned("SPEED PICKUP", "blackpaint", [(0, h + .014), (R * .24, h + .014), (R * .24, h + .050), (R * .20, h + .056), (0, h + .056)], 28)]
    slot = rbox("MOTOR GRILLE", "dark", (R * .26, .003, .010), (R * .50, h + .046, 0), 0, 0)
    out += M.around([slot], 18)
    return out if k > 0 else [p.moved(np.diag([1., -1, 1])) for p in out]


def terminal_box(at, size, faces=(-1, 0, 0), glands=3, r=.013, pitch=.044, small=True):
    """The box the leads end in: its lid with screws, the glands on the side ``faces``. ``at`` = the middle of its foot. -> (parts, the gland's places)."""
    x, y, z = at
    w, d, h = size
    out = [rbox("TERMINAL BOX", "chassis", (w, d, h), (x, y, z + h / 2), .008, 2), rbox("TERMINAL LID", "chassis", (w + .012, d + .012, .008), (x, y, z + h + .004), .003, 1)]
    for a in (1, -1):
        for b in (-1, 0, 1):
            out += M.bolt((x + a * (w / 2 - .010), y + b * (d / 2 - .012), z + h + .008), (0, 0, 1), .007, washer=False)
    f = np.asarray(faces, float)
    s = np.cross([0, 0, 1.0], f)
    p0 = V3(x, y, z + h * .5) + f * (w if abs(f[0]) > .5 else d) / 2
    places = [p0 + s * (k - (glands - 1) / 2) * pitch for k in range(glands)]
    sign = M.sticker("warn", min(.05, h * .7)) if hasattr(M, "sticker") else []
    out += [M.laid(p, M.against(tuple(p0 - 2 * f * (w if abs(f[0]) > .5 else d) / 2 - f * .0006), tuple(-f))) for p in sign]
    return out, places


def coupling(y0, y1, R, shaft):
    """Local, from ``y0`` to ``y1``: two hubs with crowned teeth in a sleeve of two halves bolted together, a paint stripe that shows it turn."""
    m, h = (y0 + y1) / 2, (y1 - y0) / 2
    prof = [(0, -h), (shaft * 1.6, -h), (shaft * 1.65, -h * .72), (R * .76, -h * .66), (R * .82, -h * .60), (R * .82, -h * .22), (R, -h * .20), (R, -h * .02), (R * .985, 0), (R, h * .02), (R, h * .20), (R * .82, h * .22), (R * .82, h * .60), (R * .76, h * .66), (shaft * 1.65, h * .72), (shaft * 1.6, h), (0, h)]
    out = [M.turned("COUPLING", "castiron", prof, 40), M._revolved("COUPLING SEAL", "rubber", [(shaft * 1.6, -h * .70), (R * .72, -h * .69), (R * .72, -h * .64)], 32), M._revolved("COUPLING SEAL", "rubber", [(shaft * 1.6, h * .70), (R * .72, h * .69), (R * .72, h * .64)][::-1], 32)]
    for k in (1, -1):
        out += [p for p in M.around(lay(M.bolt((0, 0, 0), (0, k, 0), .009, washer=False), (R * .91, k * h * .20, 0)), 6)]
    out.append(rbox("COUPLING MARK", "tap_yellow", (.0015, h * 1.1, .008), (R * .82, 0, 0), 0, 0).moved(np.eye(3)))
    return lay(out, (0, m, 0))


def outline_of(*circles):
    """The line round several circles ((x, z, r), …), seen from the side."""
    c = m3.CrossSection([circle(*circles[0], 64)])
    for q in circles[1:]:
        c = c + m3.CrossSection([circle(*q, 48)])
    return np.asarray(max(c.hull().to_polygons(), key=len))


def gear_case(out_, in_, y0, y1, bore, shaft, between=(), name="GEAR CASE", mat="castiron", drain=True, side=False):
    """``out_`` = (x, z, r) round the axle, ``in_`` round the pinion, ``between`` others: a cast case in two halves with the flange they are bolted at, bearing covers on both faces,
    ribs, filler and breather above, sight glass and level plug at the side, the drain at the lowest place. ``side`` = the pinion's shaft comes in lengthwise: no covers there."""
    o = outline_of(out_, in_, *between)
    m, w = (y0 + y1) / 2, y1 - y0
    out = [M.slab(name, mat, o, SIDE, y0, y1, min(.026, w * .2), seg=4)]
    a, b = V3(out_[0], 0, out_[1]), V3(in_[0], 0, in_[1])
    d = (b - a) / np.linalg.norm(b - a)
    n = V3(-d[2], 0, d[0])
    n = n if n[2] > 0 else -n
    s0, s1 = -out_[2] - .024, np.linalg.norm(b - a) + in_[2] + .024
    F = np.stack([d, [0, 1.0, 0], np.cross(d, [0, 1.0, 0])], 1)
    out.append(M.slab(name + " FLANGE", mat, rounded([(s0, y0 - .024), (s1, y0 - .024), (s1, y1 + .024), (s0, y1 + .024)], .020, 4), F, -.013, .013, .003, seg=1).moved(t=a))
    out.append(M.slab("GEAR CASE SEAM", "dark", rounded([(s0 - .0006, y0 - .0246), (s1 + .0006, y0 - .0246), (s1 + .0006, y1 + .0246), (s0 - .0006, y1 + .0246)], .020, 4), F, -.0008, .0008, 0).moved(t=a))
    k = max(4, int((s1 - s0) / .085))
    for s in np.linspace(s0 + .020, s1 - .020, k):
        for y in (y0 - .011, y1 + .011):
            for q in (1, -1):
                out += M.bolt(a + d * s + n * .0125 * q + V3(0, y, 0), n * q, .011)
    for s in (s0 + .011, s1 - .011):
        for q in (1, -1):
            out += M.bolt(a + d * s + n * .0125 * q + V3(0, m, 0), n * q, .011)
    for k in (1, -1):                                               # covers round the axle and round the pinion's bearing
        f = y1 if k > 0 else y0
        for (x, z, r), hole in ((out_, bore), (in_, shaft))[:1 if side else 2]:
            R = min(r * .68, hole + .075)
            t = [(hole + .004, -.004), (R, -.004), (R, .008), (R - .004, .012), (hole + .020, .014), (hole + .012, .024), (hole + .004, .024)]
            g = [M._revolved("BEARING COVER", mat, [(q, h * k) for q, h in (t if k > 0 else t[::-1])], 40)]
            if hole > shaft or k > 0:
                g += M.around(lay(M.bolt((0, 0, 0), (0, k, 0), .009, washer=False), (R - .012, k * .011, 0)), 8, .3)
            out += lay(g, (x, f, z))
        x, z, r = out_
        inner = min(r * .68, bore + .075) - .006
        for t in np.radians([-150, -115, -65, 115, 60]) + math.atan2(d[2], d[0]):
            u = V3(math.cos(t), 0, math.sin(t))
            G = np.stack([u, [0, 1.0, 0], np.cross(u, [0, 1.0, 0])], 1)
            out.append(M.slab("GEAR CASE RIB", mat, [(inner, 0), (r * .97, 0), (r * .90, k * .010), (inner, k * .016)], G, -.005, .005, .0015, seg=1).moved(t=(x, f, z)))
    x, z, r = out_
    if drain:
        out += [*M.bolt((x, m, z - r + .002), (0, 0, -1), .020, "castiron"), tube("DRAIN PLUG", "brass", [(x, m, z - r - .012), (x, m, z - r - .022)], .009, 8)]
    f = y1
    e = V3(*((a + b) / 2)) + d * .02
    out += [M._revolved("OIL SIGHT", "brass", [(0, .010), (.013, .010), (.017, .012), (.021, .010), (.021, -.004)][::-1], 24).moved(t=(e[0], f, e[2] - .012)), M._revolved("OIL GLASS", "dark", [(0, .0108), (.0135, .0108)][::-1], 20).moved(t=(e[0], f, e[2] - .012)),
            *M.bolt((e[0] + d[0] * .055, f, e[2] - .02), (0, 1, 0), .014, "brass")]
    q = V3(x, m, z) + V3(0, 0, r)
    out += [tube("BREATHER", "brass", [q - V3(0, 0, .006), q + V3(0, 0, .022)], .008, 10), revolve("BREATHER", "brass", [(0, 0), (.015, 0), (.016, .004), (.016, .012), (.010, .018), (0, .018)], 16, "z").moved(t=q + V3(0, 0, .020))]
    return out


# --------------------------------------------------------------------------------------------- brakes
def bolt_at(r, k, y):
    """One bolt ``r`` from the axle, looking to ``k`` along y: for ``M.around``."""
    return lay(M.bolt((0, 0, 0), (0, k, 0), .010, washer=False), (r, k * y, 0))


def disc(R, r0, w, bore, vents=30, ties=6, hub=.055, mat="discrust", inner="castiron", name="AXLE DISC"):
    """Local: a ring of two plates with vanes between them, from ``r0`` to ``R``, ``w`` thick, held by ties on a hub that sits on the shaft (``bore``; ``hub`` = half its length)."""
    h, t = w / 2, w * .30
    out = []
    for k in (1, -1):
        p = [(r0, h - t), (r0, h - .003), (r0 + .003, h), (R - .003, h), (R, h - .003), (R, h - t), (r0, h - t)]
        out.append(M._revolved(name, mat, [(a, k * b) for a, b in p][::k], 72, 30))
    a = M.slab("DISC VANE", mat, [(r0 + .004, -.003), (R - .004, -.004), (R - .004, .004), (r0 + .004, .003)], SIDE, -h + t - .001, h - t + .001, 0)
    out += M.around([a], vents)
    if r0 - .046 < bore + .032:                                     # a small one: ring and hub in one web, bolts through it
        w_ = h * .45
        out.append(M._revolved("DISC HUB", inner, [(bore, -hub), (bore + .018, -hub), (bore + .022, -hub + .004), (bore + .022, -w_), (r0 + .004, -w_), (r0 + .004, w_), (bore + .022, w_), (bore + .022, hub - .004), (bore + .018, hub), (bore, hub)], 48))
        return out + [p for k in (1, -1) for p in M.around(bolt_at((r0 + bore + .022) / 2 - .002, k, w_ - .001), 8, .2)]
    out.append(M._revolved("DISC HUB", inner, [(bore, -hub), (bore + .026, -hub), (bore + .032, -hub + .006), (bore + .032, -.014), (r0 - .034, -.012), (r0 - .030, -.008), (r0 - .030, .008), (r0 - .034, .012), (bore + .032, .014), (bore + .032, hub - .006), (bore + .026, hub), (bore, hub)], 48))
    tie = [M.slab("DISC TIE", inner, rounded([(r0 - .046, -.026), (r0 + .008, -.020), (r0 + .008, .020), (r0 - .046, .026)], .006, 2), SIDE, -h * .72, h * .72, .003, seg=1)]
    for k in (1, -1):
        tie += lay(M.bolt((0, 0, 0), (0, k, 0), .011), (r0 - .022, k * h * .70, 0))
    return out + M.around(tie, ties, .26)


def caliper(rp, w, reach, name="BRAKE CALIPER", mat=B, act=.055, pad=.105, seal=True):
    """Local: the disc turns about y at 0, ``w`` thick; its pads bear on it at −x, ``rp`` from the axle, 65 high … a yoke round its rim, the actuator behind, two ears at x = −``reach``
    for the bolts of the bracket that takes the brake's force. The hose goes to ``caliper_port``."""
    h = w / 2
    out = []
    for k in (1, -1):
        s = lambda a, b: sorted((k * a, k * b))                                                   # noqa: E731
        shoe = rounded([(-rp - .052, -pad / 2), (-rp + .013, -pad / 2 + .010), (-rp + .013, pad / 2 - .010), (-rp - .052, pad / 2)], .008, 3)
        out += [M.slab("BRAKE PAD", "dark", shoe, SIDE, *s(h + .0015, h + .019), .002, seg=1), M.slab("PAD PLATE", "zinc", M.grown(shoe, .004), SIDE, *s(h + .019, h + .025), .001, seg=1)]
        arm = rounded([(-rp + .018, -.030), (-rp + .018, .030), (-rp - .055, .058), (-reach + .075, .050), (-reach + .075, -.050), (-rp - .055, -.058)], [.012, .012, .02, .015, .015, .02], 4)
        out.append(M.slab(name, mat, arm, SIDE, *s(h + .025, h + .058), .008, seg=2))
        out += M.bolt((-rp - .018, k * (h + .057), .022), (0, k, 0), .012) + M.bolt((-rp - .018, k * (h + .057), -.022), (0, k, 0), .012)
    x0, x1 = -reach + .035, -reach + .100                          # the yoke's back, outside the disc's rim
    out.append(M.slab(name, mat, rounded([(x0, -.062), (x1, -.050), (x1, .050), (x0, .062)], .012, 3), SIDE, -h - .056, h + .056, .010, seg=2))
    out += [M.turned("BRAKE ACTUATOR", "chassis", [(0, h + .054), (act * .94, h + .054), (act, h + .058), (act, h + .072), (act * .86, h + .082), (act * .40, h + .085), (act * .36, h + .092), (0, h + .092)], 36).moved(t=(-reach + .072, 0, 0)),
            *lay(M.around(lay(M.bolt((0, 0, 0), (0, 1, 0), .007, washer=False), (act * .86, h + .072, 0)), 8), (-reach + .072, 0, 0)),
            *([M.turned("ACTUATOR SEAL", "rubber", [(0, -h - .054), (act * .7, -h - .054), (act * .66, -h - .062), (0, -h - .062)], 28).moved(t=(-reach + .072, 0, 0))] if seal else [])]
    for z in (.048, -.048):                                         # ears with their pins
        out += [M.turned(name + " EAR", mat, [(.012, -.030), (.027, -.030), (.027, .030), (.012, .030)], 22).moved(t=(-reach + .012, 0, z)), *stud((-reach + .012, 0, z), (0, 1, 0), .012, .092)]
    out.append(rbox(name + " EAR", mat, (.040, .052, .150), (-reach + .030, 0, 0), .006, 1))
    return out


def caliper_port(rp, w, reach):
    return V3(-reach + .072, w / 2 + .092, 0)


def caliper_seat(x0, x1, z, y, z0, z1, name="CALIPER BRACKET"):
    """What a caliper's two ears are bolted to: two cheeks from the beam at ``x0`` (``z0`` – ``z1`` high there) to the ears at ``x1``."""
    out = []
    for k in (1, -1):
        o = rounded([(x0, z0), (x1 - .010, z - .076), (x1 + .024, z - .066), (x1 + .024, z + .066), (x1 - .010, z + .076), (x0, z1)], [0, .02, .02, .02, .02, 0], 3)
        w0, w1 = sorted((y + k * .032, y + k * .044))
        out.append(M.slab(name, B, o, SIDE, w0, w1, .003, holes=[circle((x0 + x1) / 2 - .01, z, min(.022, abs(z1 - z0) * .2), 18)], seg=1))
        out += bead([(x0 - .0, y + k * .046, z0 + .006), (x0 - .0, y + k * .046, z1 - .006)])
    return out


def magnet(m, low, high, hang, wide=.0475, name="MAGNET BRAKE"):
    """A magnet brake over a rail (y = 0 its middle, z from the rail), ``m`` = half its length: the yoke, its pole shoes in pieces with gaps between them, shoes that turn up at the ends,
    two guides and springs that hold it up to ``hang`` = (x, the seat's height), its coil's cable gland. ``low`` / ``high`` = the yoke's lower and upper edge."""
    o = rounded([(-m + .05, low), (m - .05, low), (m, low + .04), (m, high - .02), (m - .03, high), (-m + .03, high), (-m, high - .02), (-m, low + .04)], [.004, .004, .01, .01, .012, .012, .01, .01], 3)
    out = [M.slab(name, "blackpaint", o, SIDE, -wide, wide, .006, seg=2)]
    n = 9
    e = np.linspace(-m + .06, m - .06, n + 1)
    for a, b in zip(e[:-1], e[1:]):
        for k in (1, -1):
            out.append(rbox("MAGNET SHOE", "tread", (b - a - .006, wide * .72, .024), ((a + b) / 2, k * wide * .54, low - .010), .003, 1))
        out.append(rbox("MAGNET GAP", "brass", (b - a - .010, wide * .30, .014), ((a + b) / 2, 0, low - .006), .001, 1))
    for k in (1, -1):
        out.append(M.slab("MAGNET NOSE", "castiron", [(k * (m - .058), low - .022), (k * (m - .015), low - .006), (k * (m + .012), low + .030), (k * (m - .004), low + .034), (k * (m - .058), low + .002)], SIDE, -wide * .9, wide * .9, .003, seg=1))
        for s in (1, -1):
            out += M.bolt((k * (m - .085), s * wide, (low + high) / 2 + .012), (0, s, 0), .012)
        x, top = k * hang[0], hang[1]
        out += [rbox("MAGNET LUG", "blackpaint", (.090, 2 * wide - .010, .016), (x, 0, high + .006), .003, 1), tube("MAGNET GUIDE", "chrome", [(x, 0, high + .010), (x, 0, top + .030)], .012, 16),
                *coil("MAGNET SPRING", (x, 0), .031, .0052, high + .026, top, 5.0, "zinc"), revolve("MAGNET SPRING CAP", "zinc", [(0, top + .026), (.020, top + .026), (.020, top + .040), (0, top + .040)], 14, "z").moved(t=(x, 0, 0))]
    for y in (1, -1):
        out += [M.laid(p, M.against((-.10, y * (wide + .0006), (low + high) / 2 - .008), (0, y, 0))) for p in M.letters("MG 60 KN", .020, "plate_white")]
    out += gland((.06, wide - .002, high - .030), (0, 1, 0), .009)
    return out


# --------------------------------------------------------------------------------------------- at the axle's end
def axle_cover(o, r=1.0, bolts=6, mark=True, name="AXLE COVER"):
    """Local, outwards = +y: the cover on an axle box whose outer face lies at ``o``."""
    p = [(0, o + .040), (.050, o + .040), (.060, o + .034), (.064, o + .014), (.100, o + .012), (.106, o + .006), (.134, o + .004), (.139, o - .002), (.139, o - .012), (0, o - .012)]
    out = [M.turned(name, "castiron", [(a * r, b) for a, b in p], 44), *M.around(lay(M.bolt((0, 0, 0), (0, 1, 0), .013), (.119 * r, o + .003, 0)), bolts, .5)]
    out += M.around(lay(M.bolt((0, 0, 0), (0, 1, 0), .008, washer=False), (.082 * r, o + .012, 0)), 4, .2)
    return out


def sensor(o, r=1.0):
    """The speed pickup screwed into the cover, its cable leaves at ``sensor_port``."""
    return [rbox("SPEED SENSOR", "blackpaint", (.036, .030, .050), (.030 * r, o + .052, .010), .004, 1), *M.bolt((.030 * r, o + .066, .026), (0, 1, 0), .007, washer=False), *gland((.030 * r, o + .054, .034), (0, 0, 1), .008)]


def sensor_port(o, r=1.0):
    return V3(.030 * r, o + .054, .050)


def brush_holder(o, r=1.0):
    """Instead of the plain cover: the insulated holder of the brushes that lead the current back to the rail; two braids."""
    out = [M.turned("BRUSH INSULATOR", "tap_red", [(0, o + .010), (.066 * r, o + .010), (.066 * r, o + .024), (0, o + .024)], 36),
           M.turned("BRUSH HOLDER", "blackpaint", [(0, o + .022), (.060 * r, o + .022), (.060 * r, o + .058), (.052 * r, o + .066), (.020 * r, o + .068), (0, o + .068)], 36), rbox("BRUSH CAP", "alu", (.050, .016, .030), (0, o + .072, .016), .003, 1), rbox("BRUSH CAP", "alu", (.050, .016, .030), (0, o + .072, -.022), .003, 1)]
    for z in (.016, -.022):
        out += M.bolt((0, o + .078, z), (0, 1, 0), .008, "brass")
    return out


def sand_nozzle(pts, clamp, foot, r=.016):
    """A sand hose down to a steel nozzle over the rail; ``clamp`` = which point the holder grips, ``foot`` = where its flat bar is bolted to the frame."""
    P = np.asarray(pts, float)
    Q = M.through(P, .02)
    out = [tube("SAND PIPE", "rubber", Q[:-3], r, 12), tube("SAND NOZZLE", "galv", Q[-6:], r * 1.16, 12), tube("SAND CLAMP", "zinc", [Q[-7], Q[-5]], r * 1.32, 12)]
    c, f = P[clamp], np.asarray(foot, float)
    i = int(np.argmin(np.linalg.norm(Q - c, axis=1)))
    t = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]
    t /= np.linalg.norm(t)
    out.append(tube("SAND CLAMP", "zinc", [c - t * .014, c + t * .014], r * 1.35, 14))
    d = (f - c) / np.linalg.norm(f - c)
    s = np.cross(d, [0, 1.0, 0])
    s = s / np.linalg.norm(s) if np.linalg.norm(s) > .2 else V3(1, 0, 0)
    out += [bar("SAND HOLDER", "galv", [c + d * r * 1.1, c + (f - c) * .5, f], [(-.003, -.017), (.003, -.017), (.003, .017), (-.003, .017)], np.cross(d, s))]
    return out


def plate_sign(at, out_, size=(.12, .07), text="", mat="alu"):
    """A riveted type plate with lines on it."""
    w, h = size
    ps = [rbox("TYPE PLATE", mat, (w, h, .002), (0, 0, .001), .0006, 0), *(rbox("TYPE PLATE LINE", "dark", (w * k, h * .07, .0006), (-w * (.42 - k / 2), h * q, .0023), 0, 0) for k, q in ((.70, .28), (.50, .06), (.62, -.12), (.40, -.30)))]
    ps += [revolve("RIVET", "zinc", [(0, 0), (.0032, 0), (.0028, .0022), (0, .0030)][::1], 8, "z").moved(t=(a * (w / 2 - .007), b * (h / 2 - .007), .002)) for a in (1, -1) for b in (1, -1)]
    if text:
        ps += [p.moved(t=(-w * .42, h * .34, .0022)) for p in M.letters(text, h * .16, "dark")]
    W = M.against(at, out_)
    return [M.laid(p, W) for p in ps]


def air_spring(r, z0, z1, layers=2):
    """Round z at 0: a rolling bellows between its beads, a stacked rubber spring under it, plates with their bolts."""
    h = z1 - z0
    f = z0 + h * .30                                                # the rubber stack's top
    out = [revolve("AIR SPRING PLATE", B, [(0, z0), (r * .80, z0), (r * .80, z0 + .014), (0, z0 + .014)], 40, "z")]
    k = 3
    for i in range(k):
        a, b = (z0 + .014 + (f - z0 - .014) * q / k for q in (i, i + 1))
        t = (b - a) * .28
        w = r * (.70 - .05 * i)
        out += [revolve("SPRING RUBBER", "rubber", [(0, a), (w, a), (w - .010, (a + b - t) / 2), (w - .004, b - t), (0, b - t)], 40, "z"), revolve("SPRING SHIM", "galv", [(0, b - t), (w + .004, b - t), (w + .004, b), (0, b)], 40, "z")]
    g = h - (f - z0)
    out.append(revolve("AIR SPRING", "bellows", [(0, f), (r * .66, f), (r * .74, f + g * .03), (r * .78, f + g * .12), (r * .90, f + g * .16), (r * .98, f + g * .30), (r, f + g * .46), (r * .97, f + g * .64), (r * .90, f + g * .78), (r * .86, z1 - .014), (0, z1 - .014)], 40, "z", 40))
    for q, w in ((f + g * .12, r * .80), (z1 - .030, r * .875)):
        out.append(revolve("SPRING BAND", "galv", [(w - .010, q - .006), (w + .003, q - .006), (w + .003, q + .006), (w - .010, q + .006)], 40, "z", closed=True))
    out.append(revolve("AIR SPRING PLATE", B, [(0, z1 - .014), (r * .93, z1 - .014), (r * .93, z1), (0, z1)], 40, "z"))
    for t in np.radians(range(20, 380, 45)):
        out += M.bolt((r * .75 * math.cos(t), r * .75 * math.sin(t), z0 + .014), (0, 0, 1), .012) if r * .75 < r * .80 - .010 else []
    return out


def layer_spring(r, z0, z1, layers=5):
    """Round z at 0: rubber and steel in layers, waisted between two bolted plates; a stop beside is the caller's."""
    out, t = [], .006
    a, b = z0 + .012, z1 - .012
    p = (b - a) / layers
    for i in range(layers):
        lo, hi = a + i * p, a + (i + 1) * p - (t if i < layers - 1 else 0)
        out.append(revolve("LAYER SPRING", "rubber", [(0, lo), (r * .97, lo), (r * .93, lo + (hi - lo) * .3), (r * .92, (lo + hi) / 2), (r * .93, lo + (hi - lo) * .7), (r * .97, hi), (0, hi)], 40, "z"))
        if i < layers - 1:
            out.append(revolve("SPRING SHIM", "galv", [(0, hi), (r, hi), (r, hi + t), (0, hi + t)], 40, "z"))
    for lo, hi in ((z0, a), (b, z1)):
        out.append(revolve("SPRING PLATE", "chassis", [(0, lo), (r * 1.20, lo), (r * 1.20, hi), (0, hi)], 40, "z"))
    for q in np.radians(range(45, 405, 90)):
        out += M.bolt((r * 1.09 * math.cos(q), r * 1.09 * math.sin(q), a), (0, 0, 1), .010) + M.bolt((r * 1.09 * math.cos(q), r * 1.09 * math.sin(q), b), (0, 0, -1), .010)
    return out


def tread_brake(X, r, y, seat, half=.11, wide=.040):
    """An iron block on the wheel's tread, on the side of the bogie's middle, hung on two straps from ``seat`` (its pin: x, z); behind it the cylinder with its slack adjuster, a spring that
    pulls it back. The front wheel's; y = the tread's middle."""
    a = half / r
    t = np.linspace(-a, a, 13) + math.pi
    q = r + .004
    block = [(X + q * math.cos(k), r + q * math.sin(k)) for k in t] + [(X + (q + .045) * math.cos(k), r + (q + .045) * math.sin(k)) for k in t[::-1]]
    c = V3(X - q - .058, y, r)
    out = [M.slab("BRAKE BLOCK", "castiron", block, SIDE, y - wide, y + wide, .003, seg=1), rbox("BLOCK HOLDER", "chassis", (.030, .050, .150), (c[0] + .004, y, r), .005, 1)]
    for k in (1, -1):
        out.append(M.slab("BLOCK STRAP", "chassis", outline_of((c[0], r, .022), (seat[0], seat[1], .018)), SIDE, y + k * .034 - .005, y + k * .034 + .005, .002, seg=1))
    out += stud(c, (0, 1, 0), .010, .090) + stud((seat[0], y, seat[1]), (0, 1, 0), .010, .092)
    return out


def chevron(X, y0, y1, r, k, top=.118, bottom=.166, z0=-.085, z1=.115, sheets=4):
    """A rubber spring that leans on the axle box: sheets of rubber and steel in turn, closer to the axle at the top, so that the car's weight presses it. ``k`` = 1 before the axle, −1 behind."""
    out, d = [], 0.0
    for i in range(2 * sheets - 1):
        t = .017 if i % 2 == 0 else .005
        e = .004 if i % 2 == 0 else -.004                           # the steel stands a little proud
        o = [(X + k * (bottom + d), r + z0 + e), (X + k * (bottom + d + t), r + z0 + e), (X + k * (top + d + t), r + z1 - e), (X + k * (top + d), r + z1 - e)]
        out.append(M.slab("RUBBER SPRING", "rubber" if i % 2 == 0 else "galv", o[::k], SIDE, y0 + e, y1 - e, .002, seg=1))
        d += t
    return out


CHEVRON = 4 * .017 + 3 * .005                                       # how thick such a pack is
