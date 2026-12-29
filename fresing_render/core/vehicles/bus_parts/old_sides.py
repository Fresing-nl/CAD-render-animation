"""The sides of a bus of the eighties and nineties (task 0888d): sheet with rows of rivets or pressed ribs, each window a pane of its own in a black
rubber frame with sliding panes along its top, a moulding under them, a rain gutter over them, a rubber lip round the wheels.

Drawn like every bay (``sides.py``), which hands over to this file where ``v.build`` says "riveted" (a city bus) or "ribbed" (a coach)."""
from __future__ import annotations

import numpy as np

from ..bus_kit import Tile, box, cross, m3, rounded
from ..kit import Door as Hinge
from ._kit import bar, flat, part, rbox
from . import high

OLD = ("riveted", "ribbed")
POST = .052                             # metres of painted post on each side of a window's rubber
RUB = [(-.012, -.021), (.006, -.021), (.011, -.014), (.011, .010), (.006, .017), (-.012, .017)]        # the rubber round a pane: (out, across)


def old(v) -> bool:
    return v.build in OLD


def band_mat(v):
    """The posts between the windows: painted on the city bus, black on the coach, so its windows read as one band."""
    return "frit" if v.build == "ribbed" else "body"


def rivets(b, rows, node="body"):
    """Small round heads along lines [((x, z), (x, z)), …], one every 95 mm. Only from close by: 9 mm wide."""
    v = b.v
    if not v.close:
        return
    a = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    ring = np.concatenate([np.stack([.0052 * np.cos(a), 0 * a - .0006, .0052 * np.sin(a)], 1), np.stack([.0030 * np.cos(a), 0 * a + .0022, .0030 * np.sin(a)], 1), [(0, .0028, 0)]])
    i, j = np.arange(6), (np.arange(6) + 1) % 6
    T = np.concatenate([np.stack([i, i + 6, j + 6], 1), np.stack([i, j + 6, j], 1), np.stack([i + 6, np.full(6, 12), j + 6], 1)])
    P = []
    for (x0, z0), (x1, z1) in rows:
        n = max(1, int(np.hypot(x1 - x0, z1 - z0) / .095))
        P += [(x0 + (x1 - x0) * (k + .5) / n, z0 + (z1 - z0) * (k + .5) / n) for k in range(n)]
    if P:
        V = np.concatenate([ring + [x, v.half, z] for x, z in P])
        b.add(part("RIVET", "body", V, np.concatenate([T + 13 * k for k in range(len(P))]), 60, node))


def moulding(b, x0, x1, z, high=.034, mat="alu"):
    """A flat strip on the side, a black insert in it."""
    h = high / 2
    b.strip("SIDE MOULDING", mat, [(x0, z), (x1, z)], [(-.004, -h), (.008, -h), (.013, -.7 * h), (.013, .7 * h), (.008, h), (-.004, h)] if b.near else [(-.002, -h), (.012, -h), (.012, h), (-.002, h)])
    if b.near:
        b.strip("SIDE MOULDING", "black", [(x0, z), (x1, z)], [(.012, -.45 * h), (.016, -.38 * h), (.016, .38 * h), (.012, .45 * h)])


BAND = 1.90                             # where the windows' band of a coach begins
RIB_FROM = 1.34                         # the ribs of a coach begin here and go up to the windows


def ribs(b, x0, x1, z0, z1):
    """Pressed ribs from front to rear, a few centimetres apart."""
    n = max(2, int((z1 - z0) / .068))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + .5) / n
        s = [(-.003, -.017), (.0045, -.011), (.0065, 0), (.0045, .011), (-.003, .017)] if b.near else None
        if s:
            b.strip("SIDE RIB", "body", [(x0, z), (x1, z)], s, angle=60)
    if not b.near:                                                     # from far: one line where the middle one is
        z = (z0 + z1) / 2
        b.strip("SIDE RIB", "body", [(x0, z), (x1, z)], [(-.002, -.02), (.006, 0), (-.002, .02)])


def markers(b, v, node="body"):
    L, z = v.length, v.z0 + .10
    if L > .9:
        n = len(b.out)
        b.lamp("SIDE MARKER", "side.L", "side_marker", (.10, .018, .042), (-.24, v.half + .004, z), (0, 1, 0), .006, "lens_amber")
        for p in b.out[n:]:
            p.node = node


def inner(b, v):
    b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (-v.length, .60, v.floor_z), (-v.length, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
    b.inner("LINING", "interior", 0, -v.length, v.floor_z, v.z1)


def upper_sheet(b, v, x0, x1):
    """What lies over a coach's flaps: a smooth sheet with ribs up to the windows."""
    b.sheet("SIDE PANEL", "body", box(x0, x1, RIB_FROM, v.z1, 0, 1), gap=.004, bow=.0012)
    ribs(b, x0 + .002, x1 - .002, RIB_FROM + .055, v.z1 - .045)
    moulding(b, x0, x1, RIB_FROM + .010, .030, "black")


def panel(v, flap):
    b, L = Tile(v), v.length
    ribbed = v.build == "ribbed"
    top = RIB_FROM if ribbed else v.z1
    if flap:
        if ribbed:
            b.behind(0, -L, top - .02, v.z1 + .02)
            upper_sheet(b, v, 0, -L)
        markers(b, v, "flap")
        high.hung(b, v, top)
        inner(b, v)
        return b.done()
    if v.vent and L > .55:                                             # beside the engine: slats
        high_ = min(.52, top - v.z0 - .32)                              # (its share of the sheet: as high as the slats of the time)
        o = box(-.12, -L + .12, top - .12 - high_, top - .12, .03)
        b.behind(0, -L, v.z0 + .12, v.z1 + .02, [o])
        b.sheet("SIDE PANEL", "body", box(0, -L, v.z0, top, 0, 1), 0, [o], low=True)
        b.sheet("ENGINE GRILLE", "dark", o, -.045, gap=0, lip=False)
        if b.near:
            b.ring("ENGINE GRILLE", "body", o, [(-.043, -.012), (.004, -.012), (.006, -.004), (.004, .004), (-.043, .002)], n=0)
            x0, x1 = -.125, -L + .125
            n = v.pick(11, 7, 0)
            for k in range(n):
                z = top - .12 - high_ + .035 + (high_ - .07) * k / (n - 1)
                b.strip("ENGINE GRILLE", "body", [(x0, z), (x1, z)], [(-.040, .020), (-.037, .023), (-.002, -.012), (-.005, -.016)])
    else:
        b.behind(0, -L, v.z0 + .12, v.z1 + .02)
        b.sheet("SIDE PANEL", "body", box(0, -L, v.z0, top, 0, 1), low=True, bow=.0022)
        if not ribbed:                                                 # its frame shows: a row along each edge
            e = .032
            rivets(b, [((-e, v.z0 + .13), (-e, top - .06)), ((-L + e, v.z0 + .13), (-L + e, top - .06)), ((-e, top - .050), (-L + e, top - .050)), ((-e, v.z0 + .115), (-L + e, v.z0 + .115))])
        markers(b, v)
    if ribbed:
        upper_sheet(b, v, 0, -L)
    else:
        if not v.vent:
            moulding(b, 0, -L, .86, .046)
        belt_strip(b, v)
    inner(b, v)
    return b.done()


def belt_strip(b, v):
    moulding(b, 0, -v.length, v.z1 - .004, .030)


def post(v):
    b, L = Tile(v), v.length
    if v.z0 > v.skirt + .001:                                          # between two windows
        b.behind(0, -L, v.z0, v.z1)
        b.sheet("SIDE POST PANEL", band_mat(v), box(0, -L, v.z0, v.z1, 0, 1), gap=0, lip=False)
        gutter(b, v)
        b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
        return b.done()
    b.behind(0, -L, v.z0 + .12, v.z1 + .02)
    top = RIB_FROM if v.build == "ribbed" else v.z1
    b.sheet("SIDE POST PANEL", "body", box(0, -L, v.z0, top, 0, 1), low=True)
    if v.build == "ribbed":
        upper_sheet(b, v, 0, -L)
    else:
        moulding(b, 0, -L, .86, .046)
        belt_strip(b, v)
    inner(b, v)
    return b.done()


def gutter(b, v):
    """The rain gutter under the roof's edge."""
    z = v.z1 - .014
    b.strip("RAIN GUTTER", "alu", [(0, z), (-v.length, z)], [(-.003, -.012), (.014, -.010), (.017, .008), (.012, .009), (.009, -.003), (-.003, -.002)] if b.near else [(-.002, -.01), (.016, -.01), (.012, .008)])


def framed(b, v, x0, x1, z0, z1, kind, r=.085):
    """One pane in its rubber; ``kind``: fixed, slider (two small panes along the top, one slides), flap (one that tips in)."""
    n = v.pick(7, 3, 1)
    o = rounded([(x1, z0), (x0, z0), (x0, z1), (x1, z1)], r, n)
    split = kind != "fixed" and x0 - x1 > .80
    low = z1 - .36
    b.sheet("SIDE GLASS", "tint", o, -.004, gap=0, lip=False, bow=.0035)
    if not b.near:
        b.sheet("SIDE GLASS EDGE", "black", box(x0 + .02, x1 - .02, z0 - .02, z1 + .02, .05), .002, [o], 0, lip=False)
        if split:
            b.sheet("WINDOW FRAME", "alu", box(x0, x1, low - .014, low + .014, 0, 1), .004, gap=0, lip=False)
        return
    q = np.asarray(o, float)
    b.ring("SIDE GLASS EDGE", "black", q, RUB, n=0)
    b.ring("SIDE GLASS TRIM", "alu" if v.build == "riveted" else "black", cross(q).offset(.004, m3.JoinType.Round, 2.0, 16).to_polygons()[0][::-1], [(.009, -.003), (.013, -.002), (.013, .002), (.009, .003)], n=0) if v.close else None
    if split:
        sec = [(-.012, -.015), (.004, -.015), (.007, -.009), (.007, .009), (.004, .015), (-.012, .015)]
        b.strip("WINDOW FRAME", "alu", [(x0 - .010, low), (x1 + .010, low)], sec)
        if kind == "slider":
            m = (x0 + x1) / 2
            b.strip("WINDOW FRAME", "alu", [(m, low + .012), (m, z1 - .012)], [(-.014, -.013), (.003, -.013), (.005, .013), (-.014, .013)])
            b.strip("WINDOW FRAME", "alu", [(x0 - .012, z1 - .020), (x1 + .012, z1 - .020)], [(-.012, -.009), (.002, -.009), (.002, .009), (-.012, .009)])
            if v.close:
                b.add(rbox("WINDOW CATCH", "black", (.024, .016, .085), (m - .034, v.half + .002, (low + z1) / 2), .005, 2), rbox("WINDOW CATCH", "black", (.024, .016, .085), (m + .034, v.half - .010, (low + z1) / 2), .005, 2))
        else:
            b.strip("WINDOW FRAME", "black", [(x0 - .015, low + .022), (x1 + .015, low + .022)], [(-.010, -.006), (.004, -.006), (.004, .006), (-.010, .006)])
            if v.close:
                b.add(rbox("WINDOW CATCH", "black", (.11, .022, .030), ((x0 + x1) / 2, v.half - .030, z1 - .045), .006, 2))


def window(v, kind):
    b, L = Tile(v), v.length
    z0, z1 = v.glass
    if v.pane == "closed":
        b.behind(0, -L, v.z0, v.z1)
        b.sheet("SIDE PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1))
        gutter(b, v)
        b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
        return b.done()
    e = POST + .021
    o = box(-e, -L + e, z0, z1, .085, 7)
    b.behind(0, -L, v.z0 - .02, v.z1 + .02, [o])
    b.sheet("SIDE FRAME PANEL", band_mat(v), box(0, -L, v.z0, v.z1, 0, 1), 0, [o], gap=.004)
    framed(b, v, -e, -L + e, z0, z1, kind)
    gutter(b, v)
    if not b.near:
        return b.done()
    rivets(b, [((-.030, v.z0 + .06), (-.030, v.z1 - .05))])
    for x in (0, -L):
        b.add(rbox("PILLAR", "interior", (.052, .05, v.z1 - v.z0), (x + (-.027 if x == 0 else .027), v.half - .054, (v.z0 + v.z1) / 2), 0, 0))
    b.inner("LINING", "interior", 0, -L, z1 - .01, v.z1, .080), b.inner("LINING", "interior", 0, -L, v.z0, z0 + .01, .080)
    b.add(flat("LINING", "interior", [(0, v.half - .02, z1 - .01), (-L, v.half - .02, z1 - .01), (-L, v.half - .08, z1 - .01), (0, v.half - .08, z1 - .01)]))
    if v.pane == "sign":
        m = np.array([-L / 2, v.half - .060, v.z1 - .150])
        b.add(rbox("SIDE SIGN", "black", (min(.96, L - .2), .03, .19), m - [0, .018, 0], .004, 0))
    if v.pane == "emergency":
        b.sheet("EMERGENCY STICKER", "cap_red", box(-.17, -.33, z0 + .06, z0 + .11, .005, 2), .0012, gap=0, lip=False)
    return b.done()


def arch(b, v, hole, top):
    """The sheet over a wheel, a broad rubber lip round its opening."""
    L = v.length
    ribbed = v.build == "ribbed"
    up = RIB_FROM if ribbed else v.z1
    b.behind(0, -L, v.z0 + .12, v.z1, [hole])
    b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, up, 0, 1), 0, [hole], .005, .006, .034)
    if ribbed:
        upper_sheet(b, v, 0, -L)
    else:
        belt_strip(b, v)
    r = min(v.arch_r - .085, v.tyre_r + .085)
    c, zc = -L / 2, v.axle_z + .015
    t = np.linspace(np.pi, 0, v.pick(30, 16, 5))
    P = [(c + r * np.cos(k), v.half, zc + r * np.sin(k)) for k in t]
    P = [(P[0][0], v.half, v.z0 + .01), *P, (P[-1][0], v.half, v.z0 + .01)]
    up_ = [(np.cos(k), 0, np.sin(k)) for k in [np.pi, *t, 0]]
    if b.near:
        b.add(bar("WHEEL ARCH LIP", "rubber", P, [(-.004, -.012), (.002, .018), (.036, .016), (.046, .004), (.046, -.012)], up_, angle=35))


def driver_side(b, v, lid, z):
    """The driver's window: a frame of its own whose lower edge lies deeper, its front half slides."""
    L = v.length
    ribbed = v.build == "ribbed"
    top = v.z1 - (.090 if ribbed else .115)
    e = POST + .010
    x0, x1 = -e, -L + e
    n = v.pick(6, 3, 1)
    o = rounded([(x1, z), (x0, z), (x0, top), (x1, top)], .075, n)
    f = [box(*lid, .03)] if lid else []
    b.behind(0, -L, v.z0 + .12, v.z1 + .02, [o])
    b.sheet("SIDE PANEL", "body", box(0, -L, v.z0, BAND if ribbed else v.z1, 0, 1), 0, [o, *f], low=True, bow=.0016)
    if ribbed:                                                         # the black band of the windows runs on to the front
        b.sheet("SIDE FRAME PANEL", "frit", box(0, -L, BAND, v.z1, 0, 1), 0, [o], gap=.004)
        gutter(b, v)
    m = (x0 + x1) / 2
    way = box(x0 + .01, m + .004, z - .01, top + .01, 0, 1)
    b.sheet("DRIVER WINDOW GLASS", "tint", o, -.004, [way], 0, lip=False, bow=.003)
    half = cross(o) ^ cross(box(x0 + .01, m - .014, z - .01, top + .01, 0, 1))
    b.sheet("DRIVER WINDOW GLASS", "tint", max(half.to_polygons(), key=len), -.016, gap=0, lip=False, node="drivers_window")
    b.doors["drivers_window"] = Hinge((x0, v.half - .016, (z + top) / 2), "slide", (-(x0 - m) + .03, 0.0, 0.0))
    if b.near:
        b.ring("WINDOW FRAME", "black", np.asarray(o, float), RUB, n=0)
        b.strip("WINDOW FRAME", "alu", [(m, z + .010), (m, top - .010)], [(-.014, -.013), (.003, -.013), (.005, .013), (-.014, .013)])
        b.strip("WINDOW GRIP", "black", [(x0 - .030, (z + top) / 2 - .06), (x0 - .030, (z + top) / 2 + .06)], [(-.030, -.006), (-.012, -.008), (-.012, .008), (-.030, .006)], node="drivers_window")
        for x in (0, -L):
            b.add(rbox("PILLAR", "interior", (.05, .05, v.z1 - z), (x + (-.025 if x == 0 else .025), v.half - .054, (z + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, top - .01, v.z1, .080)
    if ribbed:
        ribs(b, -.002, -L + .002, RIB_FROM + .055, min(z - .06, v.z1))
        moulding(b, 0, -L, RIB_FROM + .010, .030, "black")
    else:
        if not lid or not lid[2] < .885 < lid[3]:
            moulding(b, 0, -L, .86, .046)
    b.inner("LINING", "interior", 0, -L, v.floor_z, z)

