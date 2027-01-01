"""What one can have inside a bus (task 0888e): a place for a wheelchair or a pram, a luggage rack, a toilet, a kitchen, a table with four seats. Drawn on the left, x = 0 its front end."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Thing
from ._make import FRONT, SIDE, TOP, Bench, bend, flat, pad, plate, platform, rbox, revolve, rounded, tube

IN = ("length", "floor_z")
SIGN = {"wheelchair": ([(-.03, .30), (-.03, .10), (.20, .10), (.30, -.18), (.38, -.15)], (-.03, .42), (.02, -.10, .24)), "pram": ([(-.38, .30), (-.28, .22), (-.18, .02), (.22, .02), (.30, .22), (-.05, .22)], (.05, .40), (.0, -.24, .09))}


def sign(b, kind, at, size):
    """White on blue, on the floor: a wheelchair, a pram."""
    x, y, z = at
    b.add(plate("FLOOR SIGN", "screen_blue", rounded([(x - size / 2, y - size / 2), (x + size / 2, y - size / 2), (x + size / 2, y + size / 2), (x - size / 2, y + size / 2)], .04, 4), TOP, z, z + .002))
    line, (hy, hz), (cy, cz, r) = SIGN[kind]
    at3 = lambda p, q: (x + q * size, y - p * size, z + .0025)        # noqa: E731
    # Screen-printed strokes lie flat on the floor, including the two joined curves.
    def stroke(points, width):
        for (u, w), (a, c) in zip(points, points[1:]):
            scale = width / np.hypot(a - u, c - w)
            du, dw = (c - w) * scale, (u - a) * scale
            b.add(flat("FLOOR SIGN PICTURE", "screen_white", [at3(u + du, w + dw), at3(a + du, c + dw),
                                                             at3(a - du, c - dw), at3(u - du, w - dw)]))
    stroke(line, .035)
    if kind == "wheelchair":
        b.add(revolve("FLOOR SIGN PICTURE", "screen_white", [(0, 0), (.075 * size, 0), (.075 * size, .001), (0, .001)], 16, "z").moved(t=at3(hy, hz)))
        a = np.linspace(np.radians(100), np.radians(380), 18)
        stroke([(cy + r * np.cos(q), cz + r * np.sin(q)) for q in a], .03)
    else:
        for p in (-.16, .20):
            b.add(revolve("FLOOR SIGN PICTURE", "screen_white", [(0, 0), (r * size, 0), (r * size, .001), (0, .001)], 16, "z").moved(t=at3(p, cz)))


def place(v):
    """One rides with the back to the driver: a padded rest, a rail along the side, a folding seat, a blue button within reach."""
    b, z, L = Bench(v), v.floor_z, v.length
    if not b.near:
        b.block("WHEELCHAIR REST", "cover_blue", (.08, .50, .90), (-.06, .85, z + .85), 0, 0)
        return b.done()
    b.add(plate("WHEELCHAIR PLATE", "platform", rounded([(-.02, .42), (-L + .02, .42), (-L + .02, 1.17), (-.02, 1.17)], .05, v.pick(4, 1, 1)), TOP, z, z + .003))
    b.add(plate("WHEELCHAIR REST PANEL", "panel_light", rounded([(.58, z + .36), (1.16, z + .36), (1.16, z + 1.42), (.58, z + 1.42)], .06, v.pick(5, 1, 1)), FRONT, -.05, -.022))
    b.add(pad("WHEELCHAIR REST", "cover_blue", [(-.082, z + .44), (-.076, z + .90), (-.070, z + 1.34)], [.17, .19, .15], .055, v.pick(18, 6, 0), .012, .35, 4, .87))
    for y in (.56, .87 + .30):
        b.rail("GRAB POLE", "rail_yellow", [(-.036, y, z), (-.036, y, z + 1.52)], .015, v.pick(12, 5, 0))
        for height in (.47, 1.31):
            b.block("REST CLAMP", "alu", (.043, .085, .036), (-.036, y, z + height), .004, v.pick(1, 0, 0))
        b.block("REST FOOT", "alu", (.070, .075, .010), (-.036, y, z + .005), 0, 0)
    b.rail("GRAB BAR", "rail_yellow", [(-.036, .56, z + 1.52), (-.036, 1.17, z + 1.52)], .015, v.pick(12, 5, 0))
    b.rail("GRAB BAR", "rail_yellow", [(-.18, 1.21, z + .84), (-.20, 1.155, z + .84), (-L + .10, 1.155, z + .84), (-L + .08, 1.21, z + .84)], .015, v.pick(10, 5, 0))
    x = -L + .34                                                      # folded up against the side
    b.add(pad("FOLDING SEAT", "cover_blue", [(1.135, z + .46), (1.115, z + .66), (1.12, z + .84 - .06)], .20, .045, v.pick(16, 6, 0), 0, .35, 4).moved(np.array([[0, 1.0, 0], [1, 0, 0], [0, 0, 1]]), (x, 0, 0)))
    if v.full:
        b.out[-1].node = "tip_seat"
    b.block("FOLDING SEAT HOLDER", "shell_dark", (.40, .05, .06), (x, 1.17, z + .44), .01, v.pick(1, 0, 0))
    if v.full:
        from ._access import folding
        folding(b, x, z)
    if v.close:
        sign(b, "wheelchair", (-.45, .78, z + .003), .42), sign(b, "pram", (-.95, .78, z + .003), .42)
        b.block("CALL BUTTON", "rail_yellow", (.09, .035, .13), (-.50, 1.195, z + 1.00), .012, 2)
        b.add(revolve("CALL BUTTON", "screen_blue", [(0, 0), (.027, 0), (.024, .008), (0, .008)], 20).moved(np.diag([1.0, -1.0, 1.0]), (-.50, 1.178, z + 1.00)))
        b.add(tube("HOLDING BELT", "black", [(-.10, 1.08, z + 1.22), (-.115, 1.09, z + .95), (-.115, 1.10, z + .72)], .02, 6, flat=.12))
    return b.done()


def shelves(v):
    """Three shelves of tubes with an edge, so a case does not slide out."""
    b, z, L = Bench(v), v.floor_z, v.length
    for h in (.22, .72, 1.18):
        if not b.near:
            b.block("LUGGAGE SHELF", "shell_dark", (L - .04, .75, .03), (-L / 2, .82, z + h), 0, 0)
            continue
        b.block("LUGGAGE SHELF", "shell_dark", (L - .06, .74, .016), (-L / 2, .82, z + h), .005 if v.close else 0, v.pick(1, 0, 0))
        for k in range(5) if v.close else ():
            b.add(rbox("LUGGAGE SHELF RIB", "rubber", (L - .10, .018, .005), (-L / 2, .54 + .14 * k, z + h + .010), 0, 0))
        b.rail("LUGGAGE RAIL", "alu", [(-.03, 1.18, z + h + .09), (-.03, .455, z + h + .09), (-L + .03, .455, z + h + .09), (-L + .03, 1.18, z + h + .09)], .010, v.pick(8, 3, 0))
    for x in (-.03, -L + .03):
        for y in (.455, 1.18) if b.near else (.455,):
            if b.near:
                b.rail("LUGGAGE POST", "alu", [(x, y, z), (x, y, z + 1.49)], .016, v.pick(12, 4, 0))
            else:
                b.block("LUGGAGE POST", "alu", (.03, .03, 1.49), (x, y, z + .745), 0, 0)
        b.rail("LUGGAGE POST", "alu", [(x, .455, z + 1.48), (x, 1.18, z + 1.48)], .014, v.pick(10, 4, 0)) if b.near else None
    if v.close:                                                       # two cases and a bag on them
        for c, (x, y, h, s) in (("wear_navy", (-.26, .80, .23, (.34, .58, .24))), ("wear_red", (-.60, .82, .23, (.24, .50, .36))), ("wear_grey", (-.42, .80, .73, (.52, .36, .26)))):
            b.block("CASE", c, s, (x, y, z + h + s[2] / 2 + .004), .035, 3)
            b.add(tube("CASE GRIP", "shell_dark", [(x - .06, y, z + h + s[2]), (x - .05, y, z + h + s[2] + .025), (x + .05, y, z + h + s[2] + .025), (x + .06, y, z + h + s[2])], .007, 6))
    return b.done()


def cabin(v):
    """A cabin with round edges at the aisle: a door with its frame, handle, sign and a light when somebody is in it."""
    b, z, L, H = Bench(v), v.floor_z, v.length, 1.74
    if not b.near:
        b.block("TOILET CABIN", "panel_light", (L - .02, .80, H), (-L / 2, .80, z + H / 2), 0, 0)
        return b.done()
    if v.full:
        from ._service import door, washroom
        washroom(b, L, z)
    else:
        b.add(plate("TOILET CABIN", "panel_light", rounded([(-.01, 1.20), (-.01, .40), (-L + .01, .40), (-L + .01, 1.20)], [0, .07, .07, 0], v.pick(8, 2, 1)), TOP, z, z + H))
    x = -L / 2
    b.add(plate("CABIN DOOR", "headliner", rounded([(x - .30, z + .03), (x + .30, z + .03), (x + .30, z + 1.66), (x - .30, z + 1.66)], .05, v.pick(5, 1, 1)), SIDE, .388, .400))
    if v.close:
        b.add(tube("CABIN DOOR GAP", "black", [(x + s * .302, .3985, z + q) for s, q in ((-1, .03), (-1, 1.62), (-.93, 1.663), (.93, 1.663), (1, 1.62), (1, .03))], .003, 4))
        b.add(tube("CABIN HANDLE", "chrome", [(x + .235, .387, z + .92), (x + .235, .352, z + .92), (x + .130, .352, z + .92)], .009, 9))
        b.add(revolve("CABIN LOCK", "chrome", [(0, 0), (.024, 0), (.024, .005), (0, .005)], 18).moved(np.diag([1.0, -1.0, 1.0]), (x + .235, .388, z + 1.02)))
        b.block("CABIN SIGN", "screen_blue", (.12, .004, .12), (x, .386, z + 1.42), .001, 1)
        for s, w in ((-1, .034), (1, .022)):                          # a woman and a man
            b.add(revolve("CABIN SIGN PICTURE", "screen_white", [(0, 0), (.009, 0), (.009, .001), (0, .001)], 12).moved(np.diag([1.0, -1.0, 1.0]), (x + s * .027, .384, z + 1.455)))
            b.add(flat("CABIN SIGN PICTURE", "screen_white", [(x + s * .027 - w / 2, .3832, z + 1.38), (x + s * .027 + w / 2, .3832, z + 1.38), (x + s * .027 + .010, .3832, z + 1.442), (x + s * .027 - .010, .3832, z + 1.442)]))
        b.block("CABIN LIGHT", "button_red", (.05, .006, .014), (x, .386, z + 1.69), .002, 1)
        b.add(tube("GRAB BAR", "alu", [(-.022, .372, z + .70), (-.022, .345, z + .72), (-.022, .345, z + 1.30), (-.022, .372, z + 1.32)], .011, 8))
    if v.full:
        names = {"CABIN DOOR", "WC LINER", "CABIN HANDLE", "CABIN LOCK", "CABIN SIGN", "CABIN SIGN PICTURE"}
        door(b, "wc_door", (x - .302, .382, z), -89, 1.66, names)
    return b.done()


def kitchen(v):
    """A small kitchen at the second door: a worktop with a sink, a coffee machine, a fridge below."""
    b, z, L = Bench(v), v.floor_z, v.length
    if not b.near:
        b.block("KITCHEN", "panel_light", (L - .02, .62, 1.05), (-L / 2, .88, z + .53), 0, 0)
        return b.done()
    if v.full:
        from ._service import door, galley
        galley(b, L, z)
    else:
        b.block("KITCHEN", "panel_light", (L - .02, .60, .90), (-L / 2, .89, z + .45), .02, v.pick(2, 1, 0))
        b.block("KITCHEN TOP", "stainless", (L, .63, .025), (-L / 2, .885, z + .913), .006, v.pick(2, 0, 0))
    b.block("COFFEE MACHINE", "shell_dark", (.24, .30, .19), (-L + .16, 1.00, z + 1.02), .02, v.pick(2, 0, 0))
    b.block("FRIDGE", "shell_grey", (L * .56, .012, .74), (-L * .69 + .01, .586, z + .47), .006, v.pick(1, 0, 0))
    if v.close:
        b.block("CABINET DOOR", "headliner", (L * .34, .012, .74), (-L * .21, .586, z + .47), .006, 1)
        b.add(tube("CABINET HANDLE", "chrome", [(-L * .34, .578, z + .60), (-L * .34, .560, z + .60), (-L * .34, .560, z + .74), (-L * .34, .578, z + .74)], .005, 7), tube("CABINET HANDLE", "chrome", [(-L * .47, .578, z + .60), (-L * .47, .560, z + .60), (-L * .47, .560, z + .74), (-L * .47, .578, z + .74)], .005, 7))
        b.block("COFFEE MACHINE", "chrome", (.17, .06, .012), (-L + .16, .83, z + .932), .003, 1), b.block("COFFEE MACHINE", "shell_dark", (.18, .09, .055), (-L + .16, .84, z + 1.088), .012, 2)
        b.add(revolve("COFFEE JUG", "smoke", [(0, 0), (.045, 0), (.052, .03), (.045, .075), (.032, .095), (0, .095)], 22, "z").moved(t=(-L + .16, .83, z + .938)))
        b.block("DISPLAY", "screen_blue", (.07, .004, .030), (-L + .16, .794, z + 1.092), .001, 1)
        if not v.full:
            b.block("SINK", "dark", (.24, .28, .004), (-.17, .86, z + .9262), .001, 1)
        b.add(tube("SINK EDGE", "chrome", [(-.17 + p * .12, .86 + q * .14, z + .928) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .005, 6, closed=True))
        b.add(tube("TAP", "chrome", bend([(-.17, 1.05, z + .925), (-.17, 1.05, z + 1.08), (-.17, 1.02, z + 1.12), (-.17, .95, z + 1.10), (-.17, .93, z + 1.07)], 4), .009, 9))
    if v.full:
        # The second pull belongs to the cooler.
        for p in b.out:
            if p.name == "CABINET HANDLE" and p.V[:, 0].mean() < -.40 * L:
                p.name = "FRIDGE HANDLE"
        door(b, "galley", (-.039 * L, .577, z), 91, .84, {"CABINET DOOR", "CABINET HANDLE", "CABINET LINER", "CABINET CATCH"})
    return b.done()


BENCH = .76                             # metres one row of a table corner takes


def table(v):
    """Two rows of seats looking at one another (they are rows like the others: ``bus_space.py``), between them a table with cups."""
    b, z, L, h = Bench(v), v.floor_z, v.length, v.rise
    x, top = -L / 2, z + h + .72
    if h > .02:
        platform(b, x + L / 2 - BENCH, x - L / 2 + BENCH, v.half - .055, z, z + h)
    if not b.near:
        b.block("TABLE", "shell_grey", (.55, .74, .03), (x, .82, top), 0, 0)
        return b.done()
    b.add(plate("TABLE", "shell_grey", rounded([(x - .28, 1.18), (x - .28, .44), (x + .28, .44), (x + .28, 1.18)], [.01, .10, .10, .01], v.pick(7, 2, 1)), TOP, top - .025, top))
    b.rail("TABLE LEG", "alu", [(x, .60, z + h), (x, .60, top - .02)], .025, v.pick(16, 5, 0))
    if v.close:
        b.add(tube("TABLE EDGE", "shell_dark", [(x - .283, 1.17, top - .012), (x - .283, .54, top - .012), (x - .25, .462, top - .012), (x - .18, .437, top - .012), (x + .18, .437, top - .012), (x + .25, .462, top - .012), (x + .283, .54, top - .012), (x + .283, 1.17, top - .012)], .007, 6))
        for p, q in ((-.13, .72), (.14, .98)):
            b.add(revolve("CUP", "wear_white", [(0, .002), (.026, .002), (.036, .085), (.033, .085), (.024, .008), (0, .008)], 20, "z").moved(t=(x + p, q, top)))
        b.block("LAMP FOOT", "shell_dark", (.07, .05, .03), (x, 1.14, top + .015), .008, 2)
        b.add(tube("LAMP FOOT", "shell_dark", bend([(x, 1.14, top + .03), (x, 1.14, top + .17), (x, 1.10, top + .21)], 4), .006, 7), revolve("LAMP FOOT", "shell_dark", [(0, 0), (.036, 0), (.022, .05), (0, .05)], 18, "z").moved(t=(x, 1.09, top + .185)))
    return b.done()


MODULES = (
    Thing("wheelchair", "Wheelchair place", place, where="inside", mount="door", asks=IN, room=lambda v: 1.35, high=lambda v: 1.55, most=2, gives=("wheelchair",), needs=(("-old", "This bus has steps at every door"),), weight=4),
    Thing("luggage", "Luggage rack", shelves, where="inside", mount="front", asks=IN, room=lambda v: .85, high=lambda v: 1.5, most=2, mass=.03),
    Thing("toilet", "Toilet", cabin, where="inside", mount="door", asks=IN, room=lambda v: .95, high=lambda v: 1.75, mass=.12, fits=("coach",), weight=2, needs=(("middle_door", "The toilet stands beside the second door"),)),
    Thing("kitchen", "Small kitchen", kitchen, where="inside", mount="door", asks=IN, room=lambda v: .75, high=lambda v: 1.12, mass=.06, fits=("coach",)),
    Thing("table", "Table with four seats", table, where="inside", mount="front", asks=(*IN, "half", "rise"), room=lambda v: 1.96, high=lambda v: 1.3, most=2, mass=.02, fits=("coach", "regional"), seats=2),
)
