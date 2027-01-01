"""The driver's place (task 0888e). x = 0 where the sides begin: the dash stands there, the driver sits behind it on the left; it ends 1.6 m further back."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape
from ._make import FRONT, SIDE, Bench, bar, bend, pad, plate, rbox, revolve, rounded, tube

SEAT_X, SEAT_Y = -.79, .72              # the middle of the driver's cushion
WHEEL, AXIS = (-.40, .72, .815), (.42, 0.0, -.9075)                  # the steering wheel's middle above his floor, and the way its column goes
TILT = np.array([[.9075, 0, -.42], [0, 1, 0], [.42, 0, .9075]])      # flat on the column


def wheel(b, v, z):
    """A bus's large flat wheel on its column."""
    at = (WHEEL[0], WHEEL[1], z + WHEEL[2])
    a = np.linspace(0, 2 * np.pi, v.pick(36, 14, 0), endpoint=False)
    b.add(tube("STEERING WHEEL", "dark", np.stack([.225 * np.cos(a), .225 * np.sin(a), 0 * a], 1), .0155, v.pick(10, 4, 0), closed=True, node="steer").moved(TILT, at))
    b.add(rbox("STEERING WHEEL", "dark", (.12, .15, .035), (0, 0, -.022), .015, v.pick(2, 0, 0), node="steer").moved(TILT, at))
    for q in (np.pi / 2, -np.pi / 2, np.pi):
        b.add(tube("STEERING WHEEL", "dark", [(.05 * np.cos(q), .05 * np.sin(q), -.022), (.15 * np.cos(q), .15 * np.sin(q), -.014), (.222 * np.cos(q), .222 * np.sin(q), 0)], .014, v.pick(8, 3, 0), node="steer").moved(TILT, at))
    foot = np.array(at) + np.array(AXIS) * .52
    b.add(tube("STEERING COLUMN", "dark", [np.array(at) + np.array(AXIS) * .05, foot], .045, v.pick(14, 5, 0)))
    return at, AXIS


def chair(b, v, z):
    """An air sprung seat: base, bellows, cushion, high back, headrest, armrest, belt."""
    x, y, n = SEAT_X, SEAT_Y, v.pick(22, 6, 0)
    b.block("SEAT BASE", "dark", (.42, .40, .09), (x, y, z + .045), .02, v.pick(2, 0, 0))
    if v.close:
        for k in range(4):                                            # the bellows
            b.block("SEAT BELLOWS", "dark", (.33, .33, .05), (x, y, z + .115 + k * .045), .02, 2)
    else:
        b.block("SEAT BELLOWS", "dark", (.33, .33, .18), (x, y, z + .18), 0, 0)
    b.block("SEAT PAN", "shell_dark", (.46, .46, .05), (x, y, z + .305), .02, v.pick(2, 0, 0))
    seat, back = [(x + .25, z + .375), (x + .12, z + .392), (x - .12, z + .388), (x - .24, z + .386)], [(x - .245, z + .42), (x - .265, z + .60), (x - .31, z + .84), (x - .35, z + 1.05)]
    if not v.close:
        seat, back = seat[::3], back[::3]
    b.add(pad("SEAT", "cover_grey", bend(seat, 3) if v.close else seat, .245, .11, n, .022, .35, 4, y), pad("SEAT", "cover_grey", bend(back, 3) if v.close else back, .240 if not v.close else [.24] * 8 + [.225, .20], .085, n, .032, .35, 4, y))
    b.add(pad("HEADREST", "cover_grey", bend([(x - .345, z + 1.13), (x - .362, z + 1.21), (x - .383, z + 1.29)], v.pick(3, 1, 1)), .135, .075, v.pick(16, 4, 0), .012, .4, 4, y))
    if v.close:
        for q in (-.05, .05):
            b.add(tube("HEADREST POST", "chrome", [(x - .345, y + q, z + 1.04), (x - .362, y + q, z + 1.18)], .006, 6))
        b.add(pad("ARMREST", "shell_dark", [(x + .10, z + .665), (x - .10, z + .660), (x - .27, z + .650)], .028, .05, 10, 0, .4, 4, y - .29), pad("SEAT SHELL", "shell_dark", bend([(x - .305, z + .45), (x - .325, z + .62), (x - .37, z + .86), (x - .405, z + 1.04)], 3), .235, .02, 14, .01, .4, 4, y))
        b.add(tube("SEAT BELT", "black", [(x - .32, y + .19, z + 1.02), (x - .235, y + .13, z + .78), (x - .19, y + .17, z + .52), (x - .16, y + .25, z + .40)], .022, 6, flat=.12, spline=3))


def dash(b, v, z):
    """The dash: a body right across his place, a hood over the instruments, a console to each side."""
    if not b.near:
        b.block("DASH", "dark", (.24, 1.0, .40), (.10, .70, z + .60), 0, 0)
        return
    n = v.pick(3, 1, 1)
    shape = rounded([(-.24, -.42), (-.02, -.42), (.06, -.06), (.17, .00), (.17, .055), (.06, .11), (-.10, .165), (-.24, .14)], .03, n)          # (towards him, up)
    y0, y1 = .20, 1.205
    b.add(bar("DASH", "dark", [(.05, y0, z + .72), (.05, y1, z + .72)], shape, [-1, 0, 0]))
    b.block("DASH FRONT", "dark", (.03, y1 - y0, .72), (.16, (y0 + y1) / 2, z + .37), 0, 0)
    hood = [(.10, z + .80), (.045, z + .885), (-.03, z + .930), (-.115, z + .935)]
    b.add(pad("DASH HOOD", "dark", bend(hood, v.pick(3, 1, 1)) if v.close else hood[::3], .235, .030, v.pick(20, 6, 0), -.030, .35, 5, WHEEL[1]))
    M = np.array([[np.cos(.75), 0, np.sin(.75)], [0, 1, 0], [-np.sin(.75), 0, np.cos(.75)]])                      # the instruments face him, leaning back
    face = lambda name, mat, size, at, r=.006: b.add(rbox(name, mat, size, (0, 0, 0), r if v.close else 0, v.pick(2, 0, 0)).moved(M, at))                 # noqa: E731
    face("INSTRUMENTS", "gloss", (.018, .40, .165), (-.055, WHEEL[1], z + .857))
    if v.close:
        if v.full:
            cluster(b, M, z)
        else:
            for q, r in ((-.115, .056), (.115, .056)):                    # two round scales with a ring, a screen between them
                c = np.array([-.0105, q, 0.0])
                b.add(revolve("DIAL", "screen_blue", [(0, 0), (r, 0), (r, .002), (0, .002)], 28, "x").moved(M, np.array([-.055, WHEEL[1], z + .857]) + M @ c), revolve("DIAL RING", "alu", [(r, 0), (r + .004, 0), (r + .004, .005), (r, .005)], 28, "x", closed=True).moved(M, np.array([-.055, WHEEL[1], z + .857]) + M @ c))
                b.add(rbox("DIAL NEEDLE", "button_red", (.003, .004, r * .85), (0, 0, r * .4), 0, 0).moved(M @ turned(40 if q < 0 else -70), np.array([-.055, WHEEL[1], z + .857]) + M @ (c + [-.003, 0, 0])))
            face("DISPLAY", "screen_white", (.004, .085, .105), np.array([-.055, WHEEL[1], z + .857]) + M @ np.array([-.0105, 0, 0]), .002)
        for k in range(9):                                            # a row of switches on each side of the wheel
            y = (.30 if k < 4 else 1.02) + .042 * (k if k < 4 else k - 4)
            face("SWITCH", "button_red" if k % 5 == 2 else "shell_grey", (.012, .030, .022), (-.112, y, z + .800), .003)
        for y in (.62, .84):                                          # air nozzles
            b.add(revolve("NOZZLE", "black", [(0, 0), (.030, 0), (.034, .010), (.028, .014), (0, .006)], 18, "x").moved(t=(-.108, y, z + .765)))
        for s in (1, -1):                                             # the stalks for indicators and wipers
            b.add(tube("STALK", "dark", [(WHEEL[0] + .10, WHEEL[1] + s * .05, z + .70), (WHEEL[0] + .09, WHEEL[1] + s * .20, z + .745)], .008, 7))
        for y, w in () if v.full else ((.60, .10), (.74, .075)):
            b.add(rbox("PEDAL", "black", (.16, w, .014), (0, 0, 0), .006, 1).moved(M, (.02, y, z + .075)))
    b.add(pad("CONSOLE", "dark", [(-.16, z + .735), (-.45, z + .720), (-.78, z + .700)], [.075, .070, .055], .075, v.pick(14, 4, 0), 0, .4, 4, 1.13))
    if v.close:
        for k in range(6):
            b.block("SWITCH", "shell_grey" if k % 3 else "rail_yellow", (.030, .026, .010), (-.24 - .045 * k, 1.125, z + .770 - .003 * k), .003, 1)
        b.add(revolve("HAND BRAKE", "black", [(0, 0), (.018, 0), (.012, .05), (.02, .075), (0, .09)], 14, "z").moved(t=(-.56, 1.13, z + .755)))


def turned(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def pay(b, v, z):
    """Where one pays or checks in: a small screen towards the door, a printer under it."""
    b.block("TICKET MACHINE", "shell_dark", (.20, .13, .24), (-.40, .20, z + .90), .02, v.pick(2, 0, 0))
    b.rail("TICKET MACHINE ARM", "shell_dark", [(-.40, .24, z + .74), (-.02, .30, z + .74)], .022, v.pick(12, 4, 0))
    if v.close:
        b.block("TICKET MACHINE", "shell_dark", (.22, .10, .05), (-.40, .22, z + .75), .015, 2)
        b.block("DISPLAY", "screen_blue", (.15, .004, .10), (-.40, .133, z + .945), .001, 1), b.block("DISPLAY", "screen_white", (.13, .003, .022), (-.40, .131, z + .965), 0, 0)
        b.block("DISPLAY", "screen_white", (.15, .004, .10), (-.40, .2665, z + .945), .001, 1), b.block("TICKET SLOT", "black", (.09, .004, .012), (-.40, .1335, z + .845), 0, 0)
    else:
        b.block("DISPLAY", "screen_blue", (.15, .004, .10), (-.40, .133, z + .945), 0, 0)


def closed(b, v, z, top):
    """The cab of a city bus: a wall behind him up to the ceiling's edge, on the aisle a door with a high pane."""
    xb, y = -1.53, .20
    b.add(plate("DRIVER WALL", "panel_light", rounded([(y, z), (1.20, z), (1.20, z + 1.02), (y, z + 1.02)], 0, 1), FRONT, xb - .015, xb + .015))
    b.add(plate("DRIVER WALL GLASS", "pane", [(y + .03, z + 1.03), (1.19, z + 1.03), (1.19, top - .03), (y + .03, top - .03)], FRONT, xb - .005, xb + .005))
    door = [(-.62, z + .10), (-1.50, z + .10), (-1.50, z + .96), (-.70, z + .96), (-.62, z + .88)]
    b.add(plate("CAB DOOR PANEL", "panel_light", door, SIDE, y - .014, y + .014) if v.near else rbox("CAB DOOR PANEL", "panel_light", (.88, .028, .86), (-1.06, y, z + .53), 0, 0))
    glass = [(-.72, z + .98), (-1.50, z + .98), (-1.50, z + 1.62), (-1.02, z + 1.62), (-.82, z + 1.45)]
    b.add(plate("CAB DOOR GLASS", "pane", rounded(glass, .04, v.pick(4, 1, 1)), SIDE, y - .005, y + .005))
    b.rail("CAB POST", "rail_yellow", [(xb, y, v.floor_z), (xb, y, top)], .018, v.pick(14, 5, 0))
    if v.close:
        b.rail("CAB DOOR RAIL", "alu", [(-.70, y, z + .975), (-1.50, y, z + .975)], .012, 8)
        b.block("CAB DOOR HANDLE", "black", (.10, .02, .022), (-.76, y - .024, z + .86), .006, 1)
        b.add(tube("COAT HOOK", "chrome", [(xb + .015, .95, top - .20), (xb + .06, .95, top - .21), (xb + .065, .95, top - .17)], .005, 6))
        b.block("DRIVER CABINET", "panel_light", (.28, .92, .22), (xb + .16, .72, top - .13), .02, 2)
    if v.full:
        gate(b, z, glass)


def opened(b, v, z, top):
    """In a coach and an old bus: a low wall behind him with a rail on it, and a rail to the aisle."""
    xb = -1.53
    b.add(plate("DRIVER WALL", "panel_light", rounded([(.24, z), (1.20, z), (1.20, z + 1.18), (.24, z + 1.18)], .06 if v.near else 0, v.pick(5, 2, 1)), FRONT, xb - .018, xb + .018))
    b.add(plate("DRIVER WALL GLASS", "pane", [(.27, z + 1.18), (1.18, z + 1.18), (1.18, min(top - .10, z + 1.62)), (.27, min(top - .10, z + 1.62))], FRONT, xb - .005, xb + .005))
    b.rail("GRAB BAR", "chrome" if v.style == "old" else "alu", [(xb + .03, .235, z + 1.10), (xb + .10, .225, z + 1.18), (xb + .10, .225, z + .78), (-1.05, .225, z + .74), (-1.02, .225, z + .02)], .015, v.pick(10, 4, 0))


def driver(v):
    b, z, top = Bench(v), v.driver_z, v.floor_z + v.ceiling - .02
    if z - v.floor_z > .05:
        b.block("DRIVER FLOOR", "platform", (1.75, .97, .05), (-.60, .725, z - .025), 0, 0)
    dash(b, v, z)
    if not v.near:
        b.block("BENCH", "cover_grey", (.46, .50, .40), (SEAT_X, SEAT_Y, z + .22), 0, 0), b.block("BENCH", "cover_grey", (.10, .46, .80), (SEAT_X - .30, SEAT_Y, z + .82), 0, 0)
        b.block("DRIVER WALL", "panel_light", (.03, .95, 1.05), (-1.53, .725, z + .52), 0, 0)
        return b.done()
    workstation(b, z) if v.full else chair(b, v, z)
    m = wheel(b, v, z)
    (closed if v.style in ("city", "regional") else opened)(b, v, z, top)
    pay(b, v, z) if v.style != "coach" else None
    if v.close:
        b.add(revolve("FIRE EXTINGUISHER", "button_red", [(0, 0), (.055, 0), (.055, .30), (.03, .345), (0, .35)], 20, "z").moved(t=(-1.44, 1.10, z + .02)), rbox("FIRE EXTINGUISHER VALVE", "black", (.07, .03, .05), (-1.42, 1.10, z + .39), .006, 1))
    out = b.done()
    out.steer = m
    return out


MODULE = Shape("driver", "Driver's place", driver, asks=("driver_z", "floor_z", "ceiling", "style"))


def workstation(b, z):
    """Use the same floor-mounted controls and air seat as a truck, in bus coordinates."""
    from .. import modular
    from ..cab_inside import pedals, seats

    seat = next(m for m in seats.MODULES if m.id == "comfort_seat")
    facts = dict(hand=1, hip_high=.505, foot=.22, back=.45, low_back=.45)
    for m, own, x in ((seat, dict(cover="graphite", armrest="yes"), -.96), (pedals.MODULES[0], {}, -.215)):
        w = modular.values(m, own, facts).at("full", b.v.split)
        if m is not seat:
            w = modular.Values(m, dict(wide=.35, accent="grey"), "full", b.v.split)
        unit = modular.placed(m.make(w), modular.Piece(m, w, (x, SEAT_Y, z)))
        b.doors.update(unit.doors)
        b.add(*unit.parts)
    b.rail("COLUMN BOOT", "rubber", [(-.182, .72, z + .34), (-.087, .72, z + .43)], .064, 14)
    b.block("HEEL MAT", "rubber", (.31, .45, .006), (-.368, .72, z + .003), .002, 1)
    for k in range(13):
        b.block("MAT RIB", "black", (.01, .42, .003), (-.238 - .022 * k, .72, z + .007), .001, 1)


def cluster(b, M, z):
    from ..cab_inside.instruments import dial, legend

    ps = [rbox("DISPLAY", "screen_blue", (.005, .092, .090), (0, 0, 0), .002, 1),
          legend("GEAR", (-3, 0, 19), "N", 16), legend("ODOMETER", (-3, 0, -16), "068234", 10)]
    for sign in (-1, 1):
        dial(ps, [], sign * 115, sign < 0, "work", False)
    offset = np.array([-.055, WHEEL[1], z + .857]) + M @ [-.011, 0, 0]
    b.add(*(p.moved(M, offset) for p in ps))


def gate(b, z, glass):
    from ..kit import Door
    from ._full import swing

    x, y = -1.506, .181
    b.doors["cab_gate"] = Door((x, y, z), "z", -54)
    b.add(tube("CAB DOOR SEAL", "rubber", [(u, .20, h) for u, h in rounded(glass, .04, 4)], .011, 8, closed=True))
    b.block("CAB DOOR LINING", "shell_grey", (.828, .010, .783), (-1.064, .217, z + .518), .004, 1)
    b.block("CAB DOOR LOCK", "alu", (.065, .038, .074), (-.65, .197, z + .853), .005, 2)
    for p in b.out:
        if p.name.startswith("CAB DOOR"):
            p.node = "cab_gate"
    for h in (.18, .86):
        b.rail("GATE PIN", "steel", [(x, y, z + h - .056), (x, y, z + h + .056)], .006, 10)
        for sign in (-1, 1):
            b.block("GATE HINGE", "alu", (.048, .025, .040), (x - .018, y, z + h + .033 * sign), .005, 2)
        b.add(rbox("GATE DETENT", "black", (.070, .024, .023), (x + .027, y, z + h), .005, 2, node="cab_gate"))
    swing(b, b.v, ("cab_gate",))
