"""The bays of a bus's side (task 0888a; drawn as real sheet, glass and arches by 0888b): panels, luggage flaps, windows, wheel arches, the driver's window."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape, Side, Window
from ..bus_kit import LOW, SKIRT, Tile, box, circle, cross, lamp_over, m3, rounded, sign, tagged
from ._kit import bar, flat, rbox

E = .080                                # metres a window's black edge is wide at each end of its bay


def floor(b, v):
    """The strip of floor beside the aisle: only the lowest bays have it, a wheel arch where the floor is higher than the wheel."""
    if v.z0 <= v.skirt + .001:
        b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (-v.length, .60, v.floor_z), (-v.length, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
        b.inner("LINING", "interior", 0, -v.length, v.floor_z, v.z1)


def skirted(v):
    """The side of a bus with a low belt: under the line runs a skirt of its own. (Not on a bus whose sheets reach down in one piece: ``Level.belt`` 0.)"""
    return v.z0 <= v.skirt + .001 and v.z1 < 1.70 and v.belt > 0


def skirt(b, v, x0, x1):
    b.sheet("SKIRT PANEL", SKIRT, box(x0, x1, v.z0, LOW, 0, 1), low=True, bow=.0008)


def panel(flap):
    def make(v):
        b, L = Tile(v), v.length
        low = LOW if skirted(v) else v.z0
        b.behind(0, -L, low - .02 if low > v.z0 else v.z0 + .12, v.z1 + .02)
        if low > v.z0:
            skirt(b, v, 0, -L)
        b.sheet("SIDE PANEL", "body", box(0, -L, low, v.z1, 0, 1), low=low <= v.z0, bow=.0014)
        if flap and v.close:
            for x in (-.16, -L + .16):
                b.sheet("FLAP HANDLE", "black", box(x + .07, x - .07, v.z0 + .16, v.z0 + .20, .018), .003, gap=0, r=.002, depth=.004)
        if v.z0 > v.skirt + .001:                                      # a strip between the flaps and the windows
            b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
        elif L > .9:
            z = v.z0 + .07
            for x, nm in ((-.26 if L > 2.0 else -L / 2, "side.L"), *(((-L + .26, "side_2.L"),) if L > 2.0 else ())):
                b.lamp("SIDE MARKER", nm, "side_marker", (.095, .016, .032), (x, v.half + .001, z), (0, 1, 0), .005, "reflex_amber")
                if v.close:
                    b.ring("MARKER HOLDER", "black", box(x + .053, x - .053, z - .021, z + .021, .006, 2), [(-.004, -.003), (.004, -.002), (.004, .002), (-.004, .003)], n=0)
        floor(b, v)
        return b.done()
    return make


def window(kind):
    def make(v):
        b, L = Tile(v), v.length
        z0, z1 = v.glass
        if v.pane == "closed":
            b.behind(0, -L, v.z0, v.z1)
            b.sheet("SIDE PANEL", "gloss", box(0, -L, v.z0, v.z1, 0, 1))
            b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
            return b.done()
        e = min(E, .12 * L)
        clear = box(-e, -L + e, z0 + .012, z1, .075, 7)
        b.glazed("SIDE GLASS", box(0, -L, v.z0, v.z1, .006, 2), clear, mat="tint")
        if not b.near:
            return b.done()
        b.behind(0, -L, v.z0 - .02, v.z1 + .02, [box(-.05, -L + .05, z0 + .006, z1 + .006, .035)])
        for x in (0, -L):                                              # half a pillar at each end, the lining above and below
            b.add(rbox("PILLAR", "interior", (.056, .05, v.z1 - v.z0), (x + (-.028 if x == 0 else .028), v.half - .054, (v.z0 + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, z1 - .01, v.z1, .080)
        b.add(flat("LINING", "interior", [(0, v.half - .02, z1 - .01), (-L, v.half - .02, z1 - .01), (-L, v.half - .08, z1 - .01), (0, v.half - .08, z1 - .01)]))
        frame = [(-.014, -.013), (.0025, -.011), (.0035, -.006), (.0035, .006), (.0025, .011), (-.014, .013)]
        if kind != "fixed" and L > 1.1:                                # a small sash along the top: it tips in, or slides
            low = z1 - .43
            b.ring("WINDOW FRAME", "black", box(-e - .022, -L + e + .022, low, z1 - .020, .035), frame, n=0)
            if kind == "slider":
                b.strip("WINDOW FRAME", "black", [(-L / 2, low + .005), (-L / 2, z1 - .025)], frame)
            elif v.close:
                b.add(rbox("WINDOW CATCH", "black", (.11, .022, .030), (-L / 2, v.half - .030, z1 - .055), .006, 2))
        if v.pane == "sign":                                           # where it goes, for who stands at the stop
            m = np.array([-L / 2, v.half - .060, z1 - .150])
            b.add(rbox("SIDE SIGN", "black", (min(.96, L - .2), .03, .19), m - [0, .018, 0], .004, 0))
            p = sign("SIDE SIGN LAMPS", "12 Centrum", m, (0, 1, 0), (0, 0, 1), .0068)
            b.add(tagged(p, "sign_side.L", "face"))
            b.lamps.append(lamp_over("sign_side.L", "sign", [p], (0, 1, 0)))
        if v.pane == "emergency":
            b.sheet("EMERGENCY STICKER", "mark_green", box(-.13, -.27, z1 - .10, z1 - .055, .005, 2), .0012, gap=0, lip=False)
        return b.done()
    return make


def post(v):
    """What is left between a bay and a door or a wheel arch."""
    b, L = Tile(v), v.length
    if v.z0 > v.skirt + .001:
        b.sheet("SIDE POST", "gloss", box(0, -L, v.z0, v.z1, 0, 1), gap=min(.008, L / 4))
        b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
        return b.done()
    low = LOW if skirted(v) else v.z0
    if low > v.z0:
        skirt(b, v, 0, -L)
    b.behind(0, -L, max(low - .02, v.z0 + .12), v.z1 + .02)
    b.sheet("SIDE POST PANEL", "body", box(0, -L, low, v.z1, 0, 1), low=low <= v.z0)
    floor(b, v)
    return b.done()


def arch(v):
    """A wheel arch: a surround of its own with sloping shoulders, its edge rolled in; the housing behind it; inside a box over the wheel."""
    b, L, r = Tile(v), v.length, min(v.arch_r - .085, v.tyre_r + .085)
    c, zc = -L / 2, v.axle_z + .015
    hole = np.concatenate([circle(c, zc, r, v.pick(34, 18, 6), 0, 180), [(c - r, zc - 1.0), (c + r, zc - 1.0)]])
    top = min(v.z1 - .055, zc + r + .13)
    if skirted(v):
        n = v.pick(5, 3, 1)
        a = np.array([(0, v.z0), (0, LOW + .05), (-.115, top - .13), (-.215, top), (-L + .215, top), (-L + .115, top - .13), (-L, LOW + .05), (-L, v.z0)])
        a = rounded([tuple(q) for q in a[::-1]], [0, .12, .16, .10, .10, .16, .12, 0][::-1], n)
        b.behind(0, -L, LOW - .02, v.z1 + .02, [hole])
        b.sheet("WHEEL ARCH", SKIRT, a, .003, [hole], .005, .006, .034, low=False)
        b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), 0, [cross(a).offset(.0025, m3.JoinType.Round, 2.0, 12)])
    else:
        b.behind(0, -L, v.z0 + .12, v.z1, [hole])
        b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), 0, [hole], .008, .006, .034)
    n = v.pick(22, 12, 3)
    t = np.linspace(np.pi, 0, n)
    q = r + (.012 if b.near else 0)
    path = [(c + q * np.cos(k), v.half - .32, zc + q * np.sin(k)) for k in t]
    path = [(path[0][0], path[0][1], v.z0 + .02), *path, (path[-1][0], path[-1][1], v.z0 + .02)]
    up = [(np.cos(k), 0, np.sin(k)) for k in [np.pi, *t, 0]]
    b.add(bar("WHEEL HOUSING", "black", path, [(0, -.32), (0, .30), (.012, .30), (.012, -.32)], up, angle=30))
    if not v.box:
        floor(b, v)
    elif b.near:
        h, y = zc + r + .045, v.box
        b.add(rbox("WHEEL BOX", "grey", (L, .03, h - v.floor_z), (c, y + .015, (h + v.floor_z) / 2), 0, 0), flat("WHEEL BOX", "grey", [(0, y, h), (0, v.half - .03, h), (-L, v.half - .03, h), (-L, y, h)]))
        for x, k in ((-.002, 1), (-L + .002, -1)):                     # … shut at both ends
            b.add(flat("WHEEL BOX", "grey", [(x, y, v.floor_z), (x, v.half - .03, v.floor_z), (x, v.half - .03, h), (x, y, h)][::k]))
        b.inner("LINING", "interior", 0, -L, h, v.z1)
    return b.done()


def driver_side(v):
    """Opposite the front door: the driver's window with its lower edge falling to the front, a sliding pane in it, a panel with a flap below."""
    b, L, z = Tile(v), v.length, max(1.15, v.driver_z + .85) + .03
    top = v.z1 - .24 if v.z1 - z < 1.75 else min(v.z1 - .2, v.driver_z + 1.95)
    back = max(z + .15, min(1.32, z + .3)) if v.belt > 0 else z + .012
    low = LOW if v.z1 < 3.2 and z > LOW + .3 and v.belt > 0 else v.z0
    e = .022
    line = [(0, z - .012), (-.42, z - .004), (-L + .45, back - .012), (-L, back)] if b.near else [(0, z), (-L, back)]
    b.behind(0, -L, max(low - .02, v.z0 + .12), v.z1 + .02, [[(-e, z + .10), (-e, top), (-L + e, top), (-L + e, back + .05)]])
    if low > v.z0:
        skirt(b, v, 0, -L)
    b.sheet("SIDE PANEL", "body", [*line, (-L, low), (0, low)], low=low <= v.z0, bow=.0014)
    clear = rounded([(-L + e, back + .018), (-L + .45, back + .006), (-.42, z + .012), (-e, z + .006), (-e, top), (-L + e, top)], [.05, .3, .3, .06, .05, .05], v.pick(4, 2, 1))
    b.glazed("DRIVER WINDOW GLASS", [*line, (-L, v.z1), (0, v.z1)], clear, mat="tint")
    if b.near:
        s = box(-L + e + .390, -L + e + .073, top - .892, top - .110, .045)
        b.ring("WINDOW FRAME", "black", s, [(-.016, -.014), (.003, -.012), (.005, -.006), (.005, .006), (.003, .012), (-.016, .014)], n=0)
        b.strip("WINDOW FRAME", "black", [(-L + e + .2315, top - .887), (-L + e + .2315, top - .115)], [(-.010, -.010), (.002, -.008), (.002, .008), (-.010, .010)])
        for x in (0, -L):
            b.add(rbox("PILLAR", "interior", (.05, .05, v.z1 - back), (x + (-.025 if x == 0 else .025), v.half - .054, (back + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, top - .01, v.z1, .080)
        if low > v.z0:                                                 # a small flap with a lock: the plug and the filler caps
            f = box(-.20, -.56, low + .09, z - .16, .03)
            b.ring("FLAP JOINT", "dark", f, [(-.003, -.0025), (.0006, -.0025), (.0006, .0025), (-.003, .0025)], n=0)
            if v.close:
                b.sheet("FLAP LOCK", "black", circle(-.505, (low + z) / 2 - .03, .013, 14), .002, gap=0, r=.001, depth=.003)
    b.inner("LINING", "interior", 0, -L, v.floor_z, z)
    b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
    return b.done()


BAY = ("length", "z0", "z1", "half", "skirt", "floor_z", "belt")
PANE = ("length", "z0", "z1", "half", "glass", "pane")
MODULES = (
    Side("panel", "Panel", panel(False), asks=BAY), Side("flap", "Luggage flap", panel(True), asks=BAY),
    Window("fixed", "Fixed panes", window("fixed"), asks=PANE, weight=3), Window("flap", "Small windows that tip in", window("flap"), asks=PANE, not_for=("coach",), weight=2), Window("slider", "Small sliding windows", window("slider"), asks=PANE, not_for=("coach",)),
    Shape("post", "Post", post, asks=BAY), Shape("arch", "Wheel arch", arch, asks=(*BAY, "axle_z", "arch_r", "tyre_r", "box")), Shape("driver_side", "Driver's window", driver_side, asks=(*BAY, "driver_z")),
)
