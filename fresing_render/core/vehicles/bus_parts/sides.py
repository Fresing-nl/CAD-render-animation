"""The bays of a bus's side (task 0888a; drawn as real sheet, glass and arches by 0888b): panels, luggage flaps, windows, wheel arches, the driver's window."""
from __future__ import annotations

import numpy as np

from . import decks, high, old_sides
from ..bus_frame import Shape, Side, Window
from ..bus_kit import GLUED, LOW, SKIRT, Tile, box, circle, cover, cross, m3, rounded, swing
from ..bus_open import Opens
from ..kit import Door as Hinge
from ..van_kit import through
from ._kit import bar, flat, rbox

E = .080                                # metres a window's black edge is wide at each end of its bay


def floor(b, v):
    """The strip of floor beside the aisle: only the lowest bays have it, a wheel arch where the floor is higher than the wheel."""
    if v.z0 <= v.skirt + .001:
        b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (-v.length, .60, v.floor_z), (-v.length, v.half - .03, v.floor_z), (0, v.half - .03, v.floor_z)][::-1]))
        b.inner("LINING", "interior", 0, -v.length, v.floor_z, v.z1)


def skirted(v):
    """The side of a bus with a low belt: under the line runs a skirt of its own."""
    return v.z0 <= v.skirt + .001 and v.z1 < 1.70 and not old_sides.old(v)


def second(v) -> str:
    """What the skirt and the wheel arches are painted with: a coach with two decks has one colour all over."""
    return "body" if v.build == "coach" else SKIRT


def skirt(b, v, x0, x1):
    b.sheet("SKIRT PANEL", second(v), box(x0, x1, v.z0, LOW, 0, 1), low=True, bow=.0008)


SILL = .90                              # a shorter panel has no flap


def sills(v) -> list:
    """The flaps along the sill of this bay: [(from x, back to x)], about 1.2 m each; only a bus with a low belt has them."""
    n = max(1, round(v.length / 1.25)) if skirted(v) and v.length >= SILL and not (v.vent and v.decks > 1) else 0
    return [(-v.length * k / n, -v.length * (k + 1) / n) for k in range(n)]


def sill_rooms(v) -> list:
    """Behind each of them: as deep as the box along the wall inside."""
    return [(x1 + .05, x0 - .05, v.half - .225, v.half - .030, v.z0 + .012, LOW - .015) for x0, x1 in sills(v)]


def panel(flap):
    def make(v):
        if old_sides.old(v):
            return old_sides.panel(v, flap)
        if decks.belt(v):
            return decks.between(v)
        if high.high(v):
            return high.panel(v, flap)
        if flap:
            return high.lower_flap(v)
        b, L = Tile(v), v.length
        if v.vent and v.decks > 1 and L > .55:
            return decks.grille(b, v)
        low = LOW if skirted(v) else v.z0
        b.behind(0, -L, low - .02 if low > v.z0 else v.z0 + .12, v.z1 + .02)
        flaps = {} if flap else {f"side_flap_{'abcdefgh'[k]}": q for k, q in enumerate(sills(v))}
        for node, (x0, x1) in flaps.items():
            cover(b, node, "SKIRT PANEL", second(v), box(x0, x1, v.z0, LOW, 0, 1), Hinge((0.0, v.half - .012, LOW - .004), "x", 104.0), low=True, bow=.0008)
            for x in (x0 - .16, x1 + .16) if v.close else ():
                b.sheet("FLAP LOCK", "black", circle(x, v.z0 + .055, .011, 14), .002 - .006, gap=0, r=.001, depth=.003, node=node)
        swing(b, {n: v.open_flaps for n in flaps})
        if low > v.z0 and not flaps:
            skirt(b, v, 0, -L)
        b.sheet("SIDE PANEL", "body", box(0, -L, low, v.z1, 0, 1), low=low <= v.z0, bow=.0014)
        if L > .9:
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
        if old_sides.old(v):
            return old_sides.window(v, kind)
        b, L = Tile(v), v.length
        z0, z1 = v.glass
        if v.pane == "closed":
            b.behind(0, -L, v.z0, v.z1)
            b.sheet("SIDE PANEL", "gloss", box(0, -L, v.z0, v.z1, 0, 1))
            b.inner("LINING", "interior", 0, -L, v.z0, v.z1)
            return b.done()
        coach = v.build == "coach" if v.build else v.z0 >= high.BELT   # one dark strip from front to rear: only thin joints in it
        e = min(.030 if coach else E, .12 * L)
        clear = box(-e, -L + e, z0 + .012, z1, .030 if coach else .075, 7 if v.close or not v.build else 4)
        edge = box(0, -L, v.z0, v.z1, .006, 2)
        if v.last:
            edge, clear = high.last_pane(b, v, clear)
        mat = "tint_dark" if coach else "pane" if v.pane == "stairs" else "tint"
        if v.build and b.near and not v.close:                         # two decks have twice as many: without the turned edge, 1.5 mm that nobody sees from there
            b.sheet("SIDE GLASS", mat, clear, gap=0, lip=False, bow=.003)
            b.sheet("SIDE GLASS EDGE", "frit", edge, 0, [clear], GLUED, lip=False, bow=.003)
        else:
            b.glazed("SIDE GLASS", edge, clear, mat=mat)
        if not b.near:
            return b.done()
        b.behind(0, -L, v.z0 - .02, v.z1 + .02, [box(-.05, -L + .05, z0 + .006, z1 + .006, .035)])
        for x in (0, -L):                                              # half a pillar at each end, the lining above and below
            b.add(rbox("PILLAR", "interior", (.056, .05, v.z1 - v.z0), (x + (-.028 if x == 0 else .028), v.half - .054, (v.z0 + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, z1 - .01, v.z1, .080)
        b.add(flat("LINING", "interior", [(0, v.half - .02, z1 - .01), (-L, v.half - .02, z1 - .01), (-L, v.half - .08, z1 - .01), (0, v.half - .08, z1 - .01)]))
        frame = [(-.014, -.013), (.0025, -.011), (.0035, -.006), (.0035, .006), (.0025, .011), (-.014, .013)]
        if kind != "fixed" and L > 1.1 and v.pane != "stairs":                                # a small sash along the top: it tips in, or slides
            low = z1 - (.30 if v.build else .43)
            if v.build and not v.close:                                # (two decks have twice as many)
                frame = [(-.014, -.012), (.0035, -.008), (.0035, .008), (-.014, .012)]
            b.ring("WINDOW FRAME", "black", box(-e - .022, -L + e + .022, low, z1 - .020, .035, 1 if v.build and not v.close else 4), frame, n=0)
            if kind == "slider":
                b.strip("WINDOW FRAME", "black", [(-L / 2, low + .005), (-L / 2, z1 - .025)], frame)
            elif v.close:
                b.add(rbox("WINDOW CATCH", "black", (.11, .022, .030), (-L / 2, v.half - .030, z1 - .055), .006, 2))
        if v.pane == "sign":                                           # where it goes, for who stands at the stop
            m = np.array([-L / 2, v.half - .060, z1 - .150])
            b.add(rbox("SIDE SIGN", "black", (min(.96, L - .2), .03, .19), m - [0, .018, 0], .004, 0))                     # (its lamps: ``bus_space`` puts them there)
        if v.pane == "emergency":
            b.sheet("EMERGENCY STICKER", "mark_green", box(-.13, -.27, z1 - .10, z1 - .055, .005, 2), .0012, gap=0, lip=False)
        return b.done()
    return make


def post(v):
    """What is left between a bay and a door or a wheel arch."""
    b, L = Tile(v), v.length
    if old_sides.old(v):
        return old_sides.post(v)
    if decks.belt(v):
        return decks.between(v)
    if high.high(v):
        return high.post(v)
    if v.place == "rear" and v.z0 >= high.BELT and L > .15:
        return high.tail(v)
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
    if skirted(v) and v.build == "coach":                              # one smooth sheet round the wheel
        b.behind(0, -L, v.z0 + .12, v.z1, [hole])
        b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), 0, [hole], .006, .006, .034, low=False)
    elif skirted(v):
        n = v.pick(5, 3, 1)
        a = np.array([(0, v.z0), (0, LOW + .05), (-.115, top - .13), (-.215, top), (-L + .215, top), (-L + .115, top - .13), (-L, LOW + .05), (-L, v.z0)])
        a = rounded([tuple(q) for q in a[::-1]], [0, .12, .16, .10, .10, .16, .12, 0][::-1], n)
        b.behind(0, -L, LOW - .02, v.z1 + .02, [hole])
        b.sheet("WHEEL ARCH", second(v), a, .003, [hole], .005, .006, .034, low=False)
        b.sheet("WHEEL ARCH PANEL", "body", box(0, -L, v.z0, v.z1, 0, 1), 0, [cross(a).offset(.0025, m3.JoinType.Round, 2.0, 12)])
    elif old_sides.old(v):
        old_sides.arch(b, v, hole, top)
    elif high.high(v):
        high.arch(b, v, hole, top)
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


def window_low(v) -> float:
    """The lower edge of the driver's window; with two decks its upper edge lies low, and so does this one."""
    return max(1.15, v.driver_z + (.68 if v.decks > 1 else .85)) + .03


def lid(v) -> tuple:
    """Where the lid of the socket or the filler is in the driver's side: (x0, x1, z0, z1), () = no room."""
    if v.build == "ribbed":                                            # below the ribs
        return (-.20, -.56, .98, 1.25) if v.length > .75 else ()
    z = window_low(v)
    if v.sweep:                                                        # a coach: under the foot of the black
        return (-.20, -.56, v.sweep - .515, v.sweep - .245) if v.length > .75 else ()
    base = LOW if v.z1 < 3.2 and z > LOW + .3 else v.z0
    a = base + .09 if base == LOW else z - .50
    return (-.20, -.56, a, min(a + .27, z - .16)) if v.length > .75 and z - .16 - a > .2 else ()


def lid_room(v) -> list:
    x0, x1, z0, z1 = lid(v)
    return [(x1 + .012, x0 - .012, v.half - .15, v.half - .022, z0 + .012, z1 - .012)]


def driver_side(v):
    """Opposite the front door: the driver's window with its lower edge falling to the front, a sliding pane in it, a panel with a flap below."""
    b, L, z = Tile(v), v.length, window_low(v)
    q = lid(v)
    if v.sweep:                                                        # a coach: black all round the window
        high.driver(b, v, q)
        b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
        swing(b, {"filler_lid": v.open_filler, "drivers_window": v.open_window})
        return b.done()
    if old_sides.old(v):
        old_sides.driver_side(b, v, q, z)
        if q:
            cover(b, "filler_lid", "FILLER LID", "body", box(*q, .03), Hinge((q[0] + .004, v.half - .006, (q[2] + q[3]) / 2), "z", -112.0))
            if v.close:
                b.sheet("FLAP LOCK", "black", circle(q[1] + .055, (q[2] + q[3]) / 2, .013, 14), .002, gap=0, r=.001, depth=.003, node="filler_lid")
        b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
        swing(b, {"filler_lid": v.open_filler, "drivers_window": v.open_window})
        return b.done()
    top = driver_top(v)
    back = max(z + .15, min(1.32, z + .3))
    low = LOW if v.z1 < 3.2 and z > LOW + .3 else v.z0
    if v.decks > 1 and v.build == "coach":                             # the black of the front runs on under the window into the glass behind it, in one soft line
        z, back = 1.112, LOW_GLASS
    e = .022
    line = [(0, z - .012), (-.42, z - .004), (-L + .45, back - .012), (-L, back)] if b.near else [(0, z), (-L, back)]
    if b.near and L < .95:                                             # (a short bay: the two level ends would overlap)
        line = [tuple(q) for q in through([(0, z - .012), (-.22 * L, z + .10 * (back - z)), (-.62 * L, back - .22 * (back - z)), (-L, back)], .035 if v.close else .15)]
    b.behind(0, -L, max(low - .02, v.z0 + .12), v.z1 + .02, [[(-e, z + .10), (-e, top), (-L + e, top), (-L + e, back + .05)]])
    if low > v.z0:
        skirt(b, v, 0, -L)
    f = [box(*q, .03)] if q else []
    b.sheet("SIDE PANEL", "body", [*line, (-L, low), (0, low)], holes=f, low=low <= v.z0, bow=.0014)
    if q:                                                              # the lid before the socket or the caps where it is filled
        cover(b, "filler_lid", "FILLER LID", "body", f[0], Hinge((q[0] + .004, v.half - .006, (q[2] + q[3]) / 2), "z", -112.0))
        if v.close:
            b.sheet("FLAP LOCK", "black", circle(q[1] + .055, (q[2] + q[3]) / 2, .013, 14), .002, gap=0, r=.001, depth=.003, node="filler_lid")
    clear = rounded([(-L + e, back + .018), (-L + .45, back + .006), (-.42, z + .012), (-e, z + .006), (-e, top), (-L + e, top)], [.05, .3, .3, .06, .05, .05], v.pick(4, 2, 1))
    # its front half slides back behind the other one
    x0, x1, z0, z1 = pane(v)
    m = (x0 + x1) / 2
    gap = box(x0 - .010, m + .004, z0 + .010, z1 - .010, .035)
    b.sheet("DRIVER WINDOW GLASS", "tint", clear, holes=[gap], gap=0, lip=False, bow=.003)
    b.sheet("DRIVER WINDOW GLASS EDGE", "frit", [*line, (-L, v.z1), (0, v.z1)], 0, [clear], .010, .0015, .006, bow=.003)
    b.sheet("DRIVER WINDOW GLASS", "tint", box(x0 - .006, m - .012, z0 + .006, z1 - .006, .035), -.016, gap=0, lip=False, node="drivers_window")
    b.doors["drivers_window"] = Hinge((x0, v.half - .016, (z0 + z1) / 2), "slide", (m - x0 + .030, 0.0, 0.0))
    if b.near:
        s = box(x0, x1, z0, z1, .045)
        b.ring("WINDOW FRAME", "black", s, [(-.022, -.014), (.003, -.012), (.005, -.006), (.005, .006), (.003, .012), (-.022, .014)], n=0)
        b.strip("WINDOW FRAME", "black", [(m, z0 + .005), (m, z1 - .005)], [(-.012, -.010), (.002, -.008), (.002, .008), (-.012, .010)])
        q = [(x0 - .022, z0 + .010), (x0 - .022, z1 - .010)]           # the grip that goes with it
        b.strip("WINDOW GRIP", "black", q, [(-.030, -.006), (-.018, -.008), (-.018, .008), (-.030, .006)], node="drivers_window")
        for x in (0, -L):
            b.add(rbox("PILLAR", "interior", (.05, .05, v.z1 - back), (x + (-.025 if x == 0 else .025), v.half - .054, (back + v.z1) / 2), 0, 0))
        b.inner("LINING", "interior", 0, -L, top - .01, v.z1, .080)
    b.inner("LINING", "interior", 0, -L, v.floor_z, z)
    b.add(flat("FLOOR", "grey", [(0, .60, v.floor_z), (0, v.half - .03, v.floor_z), (-L, v.half - .03, v.floor_z), (-L, .60, v.floor_z)]))
    swing(b, {"filler_lid": v.open_filler, "drivers_window": v.open_window})
    return b.done()


LOW_GLASS = 1.270                       # where the lower windows of a double-deck coach begin


def pane(v) -> tuple:
    """The driver's window that slides: (x0, x1, z0, z1)."""
    top, long = driver_top(v), min(.80, v.length - .55)
    x1 = -v.length + .095
    return (x1 + long, x1, max(top - .892, window_low(v) + .19), top - (.050 if v.decks > 1 else .110))


def driver_top(v):
    if v.decks > 1:
        return v.z1 - .075
    return v.z1 - .24 if v.z1 - (max(1.15, v.driver_z + .85) + .03) < 1.75 else min(v.z1 - .2, v.driver_z + 1.95)


FLAPS = Opens("flaps", {f"side_flap_{c}": "Flap along the sill" for c in "abcdefgh"}, "sill_room", sill_rooms, when=lambda v: bool(sills(v)))
FILLER = Opens("filler", {"filler_lid": "Charging or filling flap"}, "filler_room", lid_room, when=lambda v: bool(lid(v)))
SASH = Opens("window", {"drivers_window": "Driver's window"})
BAY = ("length", "z0", "z1", "half", "skirt", "floor_z", "build", "decks", "upper_z", "fore")
PANE = ("length", "z0", "z1", "half", "glass", "pane", "last", "build")
MODULES = (
    Side("panel", "Panel", panel(False), asks=(*BAY, "open_flaps", "sweep", "vent"),
         opens=(FLAPS,), moving=FLAPS.nodes), Side("flap", "Luggage flap", panel(True), asks=(*BAY, "open_luggage", "sweep", "vent"), opens=(high.LUGGAGE,), moving=high.LUGGAGE.nodes),
    Window("fixed", "Fixed panes", window("fixed"), asks=PANE, weight=3), Window("flap", "Small windows that tip in", window("flap"), asks=PANE, not_for=("coach",), weight=2), Window("slider", "Small sliding windows", window("slider"), asks=PANE, not_for=("coach",)),
    Shape("post", "Post", post, asks=(*BAY, "sweep", "place")), Shape("arch", "Wheel arch", arch, asks=(*BAY, "sweep", "axle_z", "arch_r", "tyre_r", "box")), 
    Shape("driver_side", "Driver's window", driver_side, asks=(*BAY, "driver_z", "open_filler", "open_window", "sweep"),
          opens=(FILLER, SASH), moving={**FILLER.nodes, **SASH.nodes}),
)
