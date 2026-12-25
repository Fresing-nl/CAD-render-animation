"""Plain bays of the side (task 0888a): panels, luggage flaps, windows, wheel arches, the driver's window. b, c and d make them in detail."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape, Side, Window
from ..kit import SIDE
from ._kit import SKIN, Wall, bar, flat, plate, rbox

JOINT = .006                            # half the dark joint between two panes


def floor(b, v):
    """The strip of floor beside the aisle: only the lowest bays have it, a wheel arch where the floor is higher than the wheel."""
    if v.z0 <= v.skirt + .001:
        b.add(flat("FLOOR", "trim", [(0, .60, v.floor_z), (-v.length, .60, v.floor_z), (-v.length, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
        b.inner("LINING", "interior", 0, -v.length, v.floor_z, v.z1)


def panel(flap):
    def make(v):
        b, L = Wall(v), v.length
        g = .004 if b.near else 0
        b.wall("SIDE PANEL", "body", -g, -L + g, v.z0, v.z1)
        if b.near:
            b.wall("PANEL JOINT", "black", 0, -L, v.z0 + .02, v.z1, -.012, .01)
        if flap and v.close:
            for x in (-.12, -L + .12):
                b.wall("FLAP HANDLE", "black", x + .06, x - .06, v.z0 + .10, v.z0 + .13, .002, .01)
        if L > .9:
            b.lamp("SIDE MARKER", "side.L", "side_marker", (.11, .016, .035), (-L / 2, v.half, v.z0 + .07), (0, 1, 0), .005, "reflex_amber")
        floor(b, v)
        return b.done()
    return make


def window(kind):
    def make(v):
        b, L = Wall(v), v.length
        z0, z1 = v.glass
        if v.pane == "closed":
            b.wall("SIDE PANEL", "body", -.004, -L + .004, v.z0, v.z1)
            b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
            return b.done()
        e = JOINT if b.near else 0
        if b.near:                                                     # the pane reaches over the whole band, black where it is glued on
            b.wall("SIDE GLASS", "glass", -.05, -L + .05, z0, z1, 0, .008, 0)
            for x0, x1, a, c in ((-e, -L + e, v.z0, z0), (-e, -L + e, z1, v.z1), (-e, -.05, z0, z1), (-L + .05, -L + e, z0, z1)):
                b.wall("GLASS FRIT", "frit", x0, x1, a, c, 0, .008, 0)
            for x in (0, -L):                                          # half a pillar at each end
                b.add(rbox("PILLAR", "interior", (.045, .05, v.z1 - v.z0), (x + (-.0225 if x == 0 else .0225), v.half - .038, (v.z0 + v.z1) / 2), 0, 0))
            b.inner("LINING", "interior", 0, -L, z1 + .02, v.z1)
            if kind == "flap" and L > 1.1:
                b.wall("WINDOW BAR", "black", -.06, -L + .06, z1 - .36, z1 - .33, .003, .012)
            if kind == "slider" and L > 1.1:
                b.wall("WINDOW BAR", "black", -.06, -L + .06, z1 - .32, z1 - .29, .003, .012)
                b.wall("WINDOW BAR", "black", -L / 2 + .015, -L / 2 - .015, z1 - .29, z1, .003, .012)
            if v.pane == "emergency":
                b.wall("EMERGENCY STICKER", "lens_red", -.10, -.26, z1 - .12, z1 - .06, .001, .002, 0)
        else:
            b.wall("SIDE GLASS", "glass", 0, -L, z0, z1)
            b.wall("GLASS FRIT", "frit", 0, -L, v.z0, z0), b.wall("GLASS FRIT", "frit", 0, -L, z1, v.z1)
        return b.done()
    return make


def post(v):
    """What is left between a bay and a door or a wheel arch."""
    b, dark = Wall(v), v.z0 > v.skirt + .001
    b.wall("SIDE POST", "gloss" if dark else "body", 0, -v.length, v.z0, v.z1)
    if dark:
        b.inner("LINING", "interior", 0, -v.length, v.z0, v.z1)
    else:
        floor(b, v)
    return b.done()


def arch(v):
    b, L, r = Wall(v), v.length, v.arch_r - .03
    a = np.radians(np.linspace(180, 0, v.pick(28, 14, 5)))
    c = -L / 2
    low = max(-.98, (v.z0 - v.axle_z) / r)
    s = np.arcsin(np.clip(low, -1, 1))
    ring = [(c + r * np.cos(t), v.axle_z + r * np.sin(t)) for t in np.linspace(np.pi - s, s, len(a))]
    out = [(0, v.z0), (0, v.z1), (-L, v.z1), (-L, v.z0), *ring]
    b.add(plate("WHEEL ARCH PANEL", "body", out[::-1], SIDE, v.half - SKIN, v.half))
    n, r = v.pick(18, 12, 3), r + .015
    path = [(c + r * np.cos(t), v.half - .32, v.axle_z + r * np.sin(t)) for t in np.linspace(np.pi, 0, n)]
    up = [(np.cos(t), 0, np.sin(t)) for t in np.linspace(np.pi, 0, n)]
    b.add(bar("WHEEL HOUSING", "black", path, [(0, -.32), (0, .28), (.012, .28), (.012, -.32)], up, angle=30))
    if not v.box:
        floor(b, v)
    elif b.near:                                                       # inside, a box over the wheel
        h, y = v.axle_z + r + .03, v.box
        b.add(rbox("WHEEL BOX", "trim", (L, .03, h - v.floor_z), (c, y + .015, (h + v.floor_z) / 2), 0, 0), flat("WHEEL BOX", "trim", [(0, y, h), (0, v.half - .03, h), (-L, v.half - .03, h), (-L, y, h)]))
        for x, k in ((-.002, 1), (-L + .002, -1)):                     # … shut at both ends
            b.add(flat("WHEEL BOX", "trim", [(x, y, v.floor_z), (x, v.half - .03, v.floor_z), (x, v.half - .03, h), (x, y, h)][::k]))
        b.inner("LINING", "interior", 0, -L, h, v.z1)
    return b.done()


def driver_side(v):
    """Opposite the front door: a panel with the driver's window in it."""
    b, L, z = Wall(v), v.length, max(1.15, v.driver_z + .85)
    top = min(v.z1, max(z + .9, min(v.z1 - .2, v.driver_z + 1.9)))
    b.wall("SIDE PANEL", "body", -.004, -L + .004, v.z0, z)
    b.wall("DRIVER WINDOW GLASS", "glass", -.05, -L + .05, z, top, 0, .008, 0)
    if b.near:
        b.wall("GLASS FRIT", "frit", 0, -.05, z, top, 0, .008, 0), b.wall("GLASS FRIT", "frit", -L + .05, -L, z, top, 0, .008, 0)
        b.wall("WINDOW BAR", "black", -L / 2 + .015, -L / 2 - .015, z, top, .003, .012)
    b.wall("GLASS FRIT", "frit", 0, -L, top, v.z1, 0, .008, 0)
    b.inner("LINING", "interior", 0, -L, v.floor_z, z)
    b.add(flat("FLOOR", "trim", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
    return b.done()


BAY = ("length", "z0", "z1", "half", "skirt", "floor_z")
PANE = ("length", "z0", "z1", "half", "glass", "pane")
MODULES = (
    Side("panel", "Panel", panel(False), asks=BAY), Side("flap", "Luggage flap", panel(True), asks=BAY),
    Window("fixed", "Fixed panes", window("fixed"), asks=PANE, weight=3), Window("flap", "Small windows that tip in", window("flap"), asks=PANE, not_for=("coach",), weight=2), Window("slider", "Small sliding windows", window("slider"), asks=PANE, not_for=("coach",)),
    Shape("post", "Post", post, asks=BAY), Shape("arch", "Wheel arch", arch, asks=(*BAY, "axle_z", "arch_r", "box")), Shape("driver_side", "Driver's window", driver_side, asks=(*BAY, "driver_z")),
)
