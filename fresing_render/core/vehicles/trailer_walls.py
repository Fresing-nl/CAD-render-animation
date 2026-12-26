"""What stands on a semi-trailer's frame (task 0836d1, no Blender): curtain, walls, doors, containers, tanks, half-pipe.

Every function adds to a ``trailer_parts.Semi``; places ``d`` = metres behind the king pin, y to the left, z up.
"""
from __future__ import annotations

import numpy as np

from .kit import *  # noqa: F401,F403
from .kit import Door, Part, m3                                    # noqa: F401
from .trailer_parts import Semi, loft, revolve


def curtain(s: Semi, d0, d1, y, z0, z1, step=.62, straps=True, billow=.014):
    """A tarpaulin wall: the cloth stands out a little between its straps; a buckle at the foot of each."""
    n = max(2, round((d1 - d0) / step))
    k = 6 if s.near else 1
    u = np.linspace(0, n, n * k + 1)
    v = np.array([0, .06, .35, .7, .95, 1.0]) if s.near else np.array([0, 1.0])
    U, W = np.meshgrid(u, v, indexing="ij")
    puff = np.abs(np.sin(np.pi * U)) ** .7 * np.sin(np.pi * np.clip(W, 0, 1)) ** .5 * billow * (.7 + .3 * np.sin(2.1 * np.round(U - .5)))
    fold = .003 * np.sin(23 * U + 5 * W) * (W < .5)
    P = np.stack([s.x(d0 + (d1 - d0) * U / n), y + puff + (fold if s.near else 0), z0 + (z1 - z0) * W], 2).reshape(-1, 3)
    m = len(v)
    a = np.arange(n * k)[:, None] * m + np.arange(m - 1)[None]
    a = a.ravel()
    T = np.concatenate([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
    if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[1] < 0:
        T = T[:, ::-1]
    s.add(Part("CURTAIN", "tarp", P, T, vertex_normals(P, T)), both=True)
    if not straps:
        return
    for q in np.linspace(d0, d1, n + 1)[1:-1]:
        s.box("STRAP", "black", (q - .022, q + .022), (y - .002, y + .006), (z0 - .10, z1), 0, 0, both=True)
        if s.near:
            s.box("STRAP BUCKLE", "steel", (q - .030, q + .030), (y + .004, y + .022), (z0 - .02, z0 + .085), .005, both=True)
            s.box("STRAP HOOK", "steel", (q - .024, q + .024), (y - .03, y + .012), (z0 - .125, z0 - .095), .004, both=True)


def ribbed(s: Semi, name, mat, a, b, y, z0, z1, pitch=.278, deep=.036, end=False, both=True, share=(.27, .52, .79)):
    """Corrugated sheet: along the side at ``y`` from d = a to b, or – ``end`` – across at d = y from a to b (y values)."""
    n = max(1, round((b - a) / pitch))
    p = (b - a) / n
    o = []
    for q in range(n):
        u = a + q * p
        o += [(u, 0), (u + share[0] * p, 0), (u + share[1] * p, -deep), (u + share[2] * p, -deep)] if s.near or n < 8 else ([(u, 0)] if q == 0 else [])
    o += [(b, 0), (b, -deep - .012), (a, -deep - .012)]
    if end:
        s.add(plate(name, mat, [(s.x(y) + v * end, u) for u, v in o], TOP, z0, z1))
    else:
        s.add(plate(name, mat, [(s.x(u), y + v) for u, v in o], TOP, z0, z1), both=both)


def rear_doors(s: Semi, d, w, z0, z1, mat="body", frame="alu", bars=2, post=.09, sill=.13, head=.10, hinges=4, zone=2, leaf=.035):
    """Two door leaves in their frame, hinges, lock bars with handles. Each leaf turns about the rear corner until it lies along the side."""
    H = z1 - z0
    s.box("REAR SILL", frame, (d - .10, d), (-w / 2 + post, w / 2 - post), (z0 - sill, z0 + .02), .010)
    s.box("REAR HEAD", frame, (d - .10, d), (-w / 2 + post, w / 2 - post), (z1 - head, z1), .010)
    s.box("REAR POST", frame, (d - .10, d), (w / 2 - post, w / 2), (z0 - sill, z1), .012, both=True)
    y1 = w / 2 - post
    s.box("BOX DOOR", mat, (d - leaf + .008, d + .008), (.004, y1 - .004), (z0 + .024, z1 - head - .004), .006, both=True, zone=zone, node="door_rl")
    s.box("DOOR SEAL", "black", (d - .02, d + .011), (-.012, .012), (z0 + .024, z1 - head - .004), .002, node="door_rl")
    for z in np.linspace(z0 + .25, z1 - head - .22, hinges):
        s.box("BOX HINGE", "steel", (d - .01, d + .022), (y1 - .11, y1 + .045), (z - .032, z + .032), .006, both=True)
    ys = [y1 * f for f in ((.16, .60) if bars == 2 else (.30,))]
    for y in ys:
        s.tube("LOCK BAR", "galv", [(d + .030, y, z0 - .03), (d + .030, y, z1 - .04)], .0145, 8, both=True, node="door_rl")
        s.box("LOCK HANDLE", "galv", (d + .040, d + .056), (y - .02, y + .30), (z0 + .50 + (y == ys[0]) * .10 - .017, z0 + .50 + (y == ys[0]) * .10 + .017), .006, both=True, node="door_rl")
        for z in (z0 + .06, z0 + .28 * H, z0 + .55 * H, z0 + .8 * H, z1 - head - .05):
            s.box("LOCK GUIDE", "galv", (d + .008, d + .034), (y - .036, y + .036), (z - .022, z + .022), .005, both=True, node="door_rl")
    leaves(s, d + .030, w / 2 - .010)


def leaves(s: Semi, d, y, far=250.0, on=""):
    """The hinges of two rear doors (parts ``door_rl`` and ``door_rr``)."""
    s.m.doors["door_rl"] = Door((s.x(d), y, 0.0), "z", -far, on)
    s.m.doors["door_rr"] = Door((s.x(d), -y, 0.0), "z", far, on)


def buffers(s: Semi, d, w, z, tall=.30):
    """Rubber blocks for the loading ramp."""
    s.box("RUBBER BUFFER", "rubber", (d, d + .085), (w / 2 - .19, w / 2 - .03), (z - tall, z), .018, both=True)


def container(s: Semi, d0, length, z0, high=2.591, w=2.438):
    """A freight container: corner castings, posts, corrugated walls, doors at the rear. ISO 668 sizes."""
    d1, z1 = d0 + length, z0 + high
    zone, s.zone = s.zone, 1
    for d in (d0, d1):
        a, b = (d, d + .178) if d == d0 else (d - .178, d)
        for z in (z0, z1 - .118):
            s.box("CORNER CASTING", "body", (a, b), (w / 2 - .162, w / 2), (z, z + .118), .012, both=True)
            q = (a + b) / 2
            s.box("CASTING HOLE", "dark", (q - .040, q + .040), (w / 2 - .004, w / 2 + .001), (z + .030, z + .090), .001, 0, both=True)
        s.box("CORNER POST", "body", (a + (.01 if d == d0 else .06), b - (.06 if d == d0 else .01)), (w / 2 - .12, w / 2 - .004), (z0 + .1, z1 - .1), .010, both=True)
    s.box("BOTTOM RAIL", "body", (d0 + .17, d1 - .17), (w / 2 - .05, w / 2 - .004), (z0 + .012, z0 + .165), .006, both=True)
    s.box("TOP RAIL", "body", (d0 + .17, d1 - .17), (w / 2 - .06, w / 2 - .004), (z1 - .075, z1 - .008), .006, both=True)
    ribbed(s, "CONTAINER WALL", "body", d0 + .12, d1 - .12, w / 2 - .012, z0 + .16, z1 - .07)
    ribbed(s, "CONTAINER WALL", "body", -w / 2 + .11, w / 2 - .11, d0 + .012, z0 + .16, z1 - .07, .25, .045, end=1)
    s.box("FRONT RAIL", "body", (d0 + .008, d0 + .07), (-w / 2 + .1, w / 2 - .1), (z0 + .012, z0 + .17), .006)
    s.box("FRONT RAIL", "body", (d0 + .008, d0 + .07), (-w / 2 + .1, w / 2 - .1), (z1 - .08, z1 - .008), .006)
    s.box("CONTAINER ROOF", "body", (d0 + .05, d1 - .05), (-w / 2 + .04, w / 2 - .04), (z1 - .045, z1 - .020), .004)
    s.box("CONTAINER FLOOR", "wood", (d0 + .05, d1 - .05), (-w / 2 + .04, w / 2 - .04), (z0 + .12, z0 + .15), 0, 0)
    y1 = w / 2 - .115
    s.box("DOOR HEAD", "body", (d1 - .10, d1 - .008), (-w / 2 + .1, w / 2 - .1), (z1 - .11, z1 - .006), .006)
    s.box("DOOR SILL", "body", (d1 - .10, d1 - .008), (-w / 2 + .1, w / 2 - .1), (z0 + .006, z0 + .15), .006)
    s.box("CONTAINER DOOR", "body", (d1 - .060, d1 - .030), (.006, y1), (z0 + .155, z1 - .115), .006, both=True, zone=2)
    if s.near:
        for z in np.linspace(z0 + .42, z1 - .38, 5):                                        # the pressed fields of the doors
            s.box("DOOR PANEL", "body", (d1 - .040, d1 - .022), (.09, y1 - .08), (z - .145, z + .145), .010, both=True, zone=2)
    for y in (.13, .13 + .56 * y1):
        s.tube("LOCK BAR", "galv", [(d1 + .004, y, z0 + .06), (d1 + .004, y, z1 - .05)], .0165, 8, both=True)
        s.box("LOCK HANDLE", "galv", (d1 + .012, d1 + .026), (y - .02, y + .34), (z0 + 1.04, z0 + 1.075), .006, both=True)
        for z in np.linspace(z0 + .20, z1 - .18, 4):
            s.box("LOCK GUIDE", "galv", (d1 - .024, d1 + .008), (y - .04, y + .04), (z - .022, z + .022), .005, both=True)
    s.zone = zone


def twist_locks(s: Semi, places, z, y=1.13):
    for d in places:
        s.box("TWIST LOCK", "galv", (d - .075, d + .075), (y - .075, y + .075), (z - .14, z - .012), .012, both=True)
        s.box("TWIST LOCK CONE", "steel", (d - .045, d + .045), (y - .028, y + .028), (z - .02, z + .035), .012, both=True)


# --------------------------------------------------------------------------------------------- tanks
def suitcase(w, z0, z1, n=44, e=3.4):
    """A tank's cross-section: wide, flat sides, round corners. -> (n, 2) of y, z."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.stack([w / 2 * np.sign(c) * np.abs(c) ** (2 / e), (z0 + z1) / 2 + (z1 - z0) / 2 * np.sign(s) * np.abs(s) ** (2 / e)], 1)


def tank(s: Semi, stations, dish=.22, mat="body", name="TANK SHELL"):
    """``stations`` = [(d, outline (n, 2))] from the front to the rear, closed by dished ends."""
    rings = []
    t = np.linspace(1, 0, 6 if s.near else 3)[:-1]                                          # from the end's middle outwards
    ring = lambda d, o: np.column_stack([np.full(len(o), s.x(d)), o])                    # noqa: E731
    d, o = stations[0]
    c = o.mean(0)
    for u in t:
        rings.append(ring(d - dish * np.sin(u * np.pi / 2) + 0 * u, c + (o - c) * max(.02, np.cos(u * np.pi / 2) ** .8)))
    rings += [ring(d, o) for d, o in stations]
    d, o = stations[-1]
    c = o.mean(0)
    for u in t[::-1]:
        rings.append(ring(d + dish * np.sin(u * np.pi / 2), c + (o - c) * max(.02, np.cos(u * np.pi / 2) ** .8)))
    s.add(loft(name, mat, rings, True, 40))


def ring_on(s: Semi, d, outline, thick=.012, wide=.05, mat="alu"):
    """A hoop round a tank."""
    P = np.column_stack([np.full(len(outline), s.x(d)), outline])
    up = np.column_stack([np.zeros(len(outline)), outline - outline.mean(0)])
    s.add(bar("TANK HOOP", mat, P, [(-.004, -wide / 2), (thick, -wide / 2), (thick, wide / 2), (-.004, wide / 2)], up, closed=True, angle=30))


def ladder(s: Semi, d, y, z0, z1, w=.36, side=False, mat="alu", lean=0.0):
    """At the rear (rungs across), or on the side (rungs along)."""
    for q in (-w / 2, w / 2):
        s.tube("LADDER", mat, [(d + (q if side else 0) + lean, y + (0 if side else q), z0), (d + (q if side else 0), y + (0 if side else q), z1)], .017, 6)
    for z in np.arange(z0 + .12, z1 - .05, .30):
        f = lean * (1 - (z - z0) / (z1 - z0))
        a = (d + f - w / 2, y, z) if side else (d + f, y - w / 2, z)
        b = (d + f + w / 2, y, z) if side else (d + f, y + w / 2, z)
        s.tube("LADDER RUNG", mat, [a, b], .014, 6)


def manhole(s: Semi, d, z, r=.27, y=0.0, mat="alu"):
    s.add(revolve("MANHOLE", mat, [(0, .13), (r * .75, .125), (r * .95, .10), (r, .07), (r, .05), (r * 1.08, .05), (r * 1.08, -.08)], 24, "z").moved(t=(s.x(d), y, z)))
    if s.near:
        for q in range(6):
            a = np.pi / 3 * q + .3
            s.box("MANHOLE CLAMP", "steel", (d + r * np.cos(a) - .02, d + r * np.cos(a) + .02), (y + r * np.sin(a) - .02, y + r * np.sin(a) + .02), (z + .05, z + .14), .006)


def cylinder(d0, z0, r0, d1, z1, r1, s: Semi, n=40):
    """A straight cone or cylinder between two middles in the plane y = 0 as a solid."""
    a, b = np.array([s.x(d0), 0, z0]), np.array([s.x(d1), 0, z1])
    L = np.linalg.norm(b - a)
    w = (b - a) / L
    u = np.array([0, 1.0, 0])
    v = np.cross(w, u)
    M = m3.Manifold.cylinder(L, r0, r1, n if s.near else 14)
    return M.transform(np.column_stack([u, v, w, a]))


def half_pipe(s: Semi, d0, d1, w, z0, z1, thick=.05, node="tip", mat="body", rake=.25, round_=.86):
    """An open steel body with a round bottom, its front wall leaning forward by ``rake``."""
    a = np.linspace(np.pi, 2 * np.pi, 29 if s.near else 11)
    h = w / 2

    def section(off):
        return [(-h + off, z1)] + [((h - off) * np.cos(q), z0 + off + (h - off) * round_ * (1 + np.sin(q))) for q in a] + [(h - off, z1)]
    out, inn = section(0), section(thick)
    M = prism(cross(out + inn[::-1]), FRONT, s.x(d1), s.x(d0 - rake) + 1)
    full = prism(cross([(y, z + (1e-3 if z == z1 else 0)) for y, z in out]), FRONT, s.x(d1), s.x(d0 - rake) + 1)
    lean = lambda e: [(s.x(d0) + e, z0 - .01), (s.x(d0 - rake) + e, z1 + .01)]                # noqa: E731
    behind = prism(cross([(s.x(d1) - 1, z0 - .01), *lean(0), (s.x(d1) - 1, z1 + .01)]), SIDE, -3, 3)
    wall = prism(cross([*lean(-thick), *lean(0)[::-1]]), SIDE, -3, 3) ^ full
    s.add(solid("TIPPER BODY", mat, (M ^ behind) + wall, 32, node))
    return out


def walls(s: Semi, front, rear, floor, top, w, style="smooth", trim="alu", mat="body", thick=.05, low=.10):
    """A closed box: sides, front, roof and its corner trims. ``style``: "smooth", "panels" (upright joints), "ribbed" (pressed steel)."""
    zone, s.zone = s.zone, 1
    a, b, h = -front, rear, w / 2
    z0, z1 = floor - low, top
    if style == "ribbed":
        ribbed(s, "BOX SIDE", mat, a + .08, b - .10, h - .010, z0 + .13, z1 - .10, .32, .030)
        ribbed(s, "BOX FRONT", mat, -h + .09, h - .09, a + .012, z0 + .13, z1 - .10, .32, .030, end=1)
        s.box("SIDE SILL", trim, (a + .086, b - .102), (h - .06, h), (z0, z0 + .14), .010, both=True)
        s.box("FRONT SILL", trim, (a, a + .06), (-h + .086, h - .086), (z0, z0 + .14), .010)
    else:
        s.box("BOX SIDE", mat, (a + .03, b - .09), (h - thick, h - .004), (z0, z1 - .05), 0, 0, both=True)
        s.box("BOX FRONT", mat, (a + .004, a + thick), (-h + .03, h - .03), (z0, z1 - .05), 0, 0)
        s.box("SIDE SILL", trim, (a + .02, b - .102), (h - .02, h + .002), (z0 - .02, z0 + .10), .008, both=True)
        if style == "panels" and s.near:
            for d in np.arange(a + 1.24, b - .5, 1.24):
                s.box("PANEL JOINT", trim, (d - .020, d + .020), (h - .006, h + .001), (z0 + .10, z1 - .09), .002, both=True)
    s.box("BOX ROOF", mat, (a + .03, b - .05), (-h + .03, h - .03), (z1 - .055, z1 - .012), 0, 0)
    r = .040 if style != "ribbed" else .015
    s.box("CORNER TRIM", trim, (a, a + .085), (h - .085, h), (z0, z1 - .001), r, 2, both=True)
    s.box("ROOF RAIL", trim, (a + .001, b - .102), (h - .085, h - .001), (z1 - .10, z1), r, 2, both=True)
    s.box("ROOF RAIL", trim, (a + .0015, a + .085), (-h + .02, h - .02), (z1 - .10, z1 - .0005), r, 2)
    s.zone = zone


ROUND = 2.065                            # metres round the king pin that a cooling machine stays within: a truck's cab is no farther


def cooler_deep(y, ahead, deep):
    """How far a cooling machine stands out ``y`` from the middle, ``ahead`` metres before the king pin."""
    return round(max(.15, min(deep, np.sqrt(max(0.0, ROUND ** 2 - y * y)) - ahead)), 3)


def cooler(s: Semi, front, z=(1.95, 3.85), w=2.05, deep=.43, style="tall", ahead=1.60):
    """A cooling machine on the front wall, of no make: "tall" = a dark louvred top over two doors, "slim" = flat and wide, louvres up its sides."""
    a, h, H, most = -front, w / 2, z[1] - z[0], deep
    s.zone = 0
    out = lambda y: cooler_deep(y, ahead, most)                       # noqa: E731
    deep = out(0.0)

    def bowed(name, mat, y0, y1, z0, z1, back, more, bevel=0.0):
        """Across the front and bowed as it is: the truck's cab turns close before it."""
        ys = [y for y in (-.90, -.62, -.36, 0.0, .36, .62, .90) if y0 + .05 < y < y1 - .05]
        ys = [y0, *ys, y1]
        line = [(s.x(a - out(y) - more), y) for y in ys]
        rear = [(s.x(a - out(y) + back), y) for y in reversed(ys)] if back is not None else [(s.x(a + .01), y1), (s.x(a + .01), y0)]
        s.add(plate(name, mat, line + rear, TOP, z0, z1, bevel))
    bowed("COOLER", "plate_white", -h, h, *z, None, 0.0, .035)

    def louvres(y0, y1, z0, z1, step=.062):
        bowed("COOLER GRILLE", "black", y0, y1, z0, z1, .03, .010)
        for q in np.arange(z0 + .05, z1 - .03, step if s.near else .4):
            bowed("COOLER SLAT", "dark", y0 + .03, y1 - .03, q - .030, q - .016, .0, .030)
    if style == "tall":
        louvres(-h + .10, h - .10, z[0] + .52 * H, z[1] - .10)
        s.box("COOLER SEAM", "black", (a - deep - .001, a - deep + .02), (-.004, .004), (z[0] + .08, z[0] + .46 * H), 0, 0)
        bowed("COOLER SEAM", "black", -h + .07, h - .07, z[0] + .47 * H, z[0] + .485 * H, .02, .001)
        for y in (-.13, .13):
            s.box("COOLER CATCH", "black", (a - deep - .012, a - deep + .01), (y - .03, y + .03), (z[0] + .24 * H, z[0] + .32 * H), .008)
        for y in (-h + .10, h - .10):
            for q in (.10, .38):
                s.box("COOLER HINGE", "steel", (a - out(y) - .012, a - out(y) + .02), (y - .02, y + .02), (z[0] + q * H, z[0] + (q + .06) * H), .007)
    else:
        louvres(-h + .10, -h + .62, z[0] + .12, z[1] - .12)
        louvres(h - .62, h - .10, z[0] + .12, z[1] - .12)
        for y in (-h + .66, h - .66):
            s.box("COOLER SEAM", "black", (a - out(y) - .003, a - out(y) + .02), (y - .004, y + .004), (z[0] + .08, z[1] - .08), 0, 0)
    s.box("COOLER PANEL", "gloss", (a - out(h) * .85, a - out(h) * .85 + .13), (h - .01, h + .035), (z[0] + .14, z[0] + .44), .012, 2)


def tarp_roof(s: Semi, front, rear, top, w, rise=.0, name="ROOF COVER", node="body", mat="tarp"):
    """A cloth cover across, a little arched, lying on hoops."""
    n = max(2, round((rear + front) / .75)) if s.near else 2
    y = np.linspace(-w / 2, w / 2, 9 if s.near else 5)
    d = np.linspace(-front, rear, n * (4 if s.near else 1) + 1)
    D, Y = np.meshgrid(d, y, indexing="ij")
    sag = .022 * np.abs(np.sin(np.pi * n * (D + front) / (rear + front))) * (1 - (2 * Y / w) ** 2)
    Z = top - .012 + rise * (1 - (2 * Y / w) ** 2) - sag
    P = np.stack([s.x(D), Y, Z], 2).reshape(-1, 3)
    m = len(y)
    a = (np.arange(len(d) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    T = np.concatenate([np.stack([a, a + m, a + m + 1], 1), np.stack([a, a + m + 1, a + 1], 1)])
    if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[2] < 0:
        T = T[:, ::-1]
    s.add(Part(name, mat, P, T, vertex_normals(P, T), node))


def headboard(s: Semi, front, floor, high, w=2.55, planks=5, mat="alu", post="chassis"):
    """The wall at the front that holds the load."""
    a = -front
    for q in range(planks):
        z = floor + high * q / planks
        s.box("HEADBOARD", mat, (a, a + .035), (-w / 2 + .05, w / 2 - .05), (z + .004, z + high / planks - .004), .008)
    for y in (-w / 2 + .04, -.45, .45, w / 2 - .04):
        s.box("HEADBOARD POST", post, (a - .03, a + .045), (y - .04, y + .04), (floor - .10, floor + high + .02), .010)


def lashing(s: Semi, d0, d1, z, y=1.262, step=1.15):
    """Rings for the straps, along the edge of the bed."""
    for d in np.arange(d0 + .4, d1 - .1, step):
        s.box("LASHING PLATE", "galv", (d - .05, d + .05), (y - .02, y + .010), (z - .11, z - .02), .004, both=True)
        if s.near:
            s.tube("LASHING RING", "steel", [(d - .035, y + .012, z - .06), (d - .040, y + .016, z - .12), (d, y + .018, z - .145), (d + .040, y + .016, z - .12), (d + .035, y + .012, z - .06)], .007, 6, both=True)


def orange_plate(s: Semi, d, y, z, look):
    s.box("DANGER PLATE", "black", (d - .006, d + .006), (y - .21, y + .21), (z - .16, z + .16), .004)
    s.box("DANGER PLATE", "orange_plate", (d - .010 if look > 0 else d - .002, d + .002 if look > 0 else d + .010), (y - .195, y + .195), (z - .145, z + .145), .002)
