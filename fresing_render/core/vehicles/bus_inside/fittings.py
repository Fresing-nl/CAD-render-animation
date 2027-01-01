"""What is fixed inside a bus (task 0888e): ceiling and light strips, rails and straps, poles, screens by the doors, luggage racks, curtains, steps, stairs. Where each stands: ``_fill.py``."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Shape
from ..parts import Lamp, tagged
from ._make import FRONT, SIDE, Bench, bar, flat, part, plate, rbox, revolve, rounded, text, tube

RAIL = .40                              # the rails along the ceiling: from the middle


def strip(name, mat, L, pts, smooth=35):
    """A moulding along the bus: its outline [(y, z)] from x = 0 back to -L."""
    return bar(name, mat, [(0, 0, 0), (-L, 0, 0)], pts, [0, 1.0, 0], angle=smooth, caps=False)


def aisle(v):
    """A length of ceiling: a coved panel over the windows on both sides, a strip of light in it, rails with straps where people stand."""
    b, L, zc = Bench(v), v.length, v.floor_z + v.ceiling
    coach = v.style == "coach"
    city, soft = v.style in ("city", "old"), v.pick(5, 2, 1)
    lit = [(.50, zc - .030), (.63, zc - .050)] if coach else [(.665, zc - .046), (.815, zc - .084)]
    if b.near:
        cove = [(1.205, zc - .002), (.60, zc - .002), (.61, zc - .022), (.66, zc - .040), (.82, zc - .080), (.99, zc - .125), (1.09, zc - .175), (1.115, zc - .195), (1.205, zc - .195)]
        if coach:                                                     # the racks hang in it
            cove = [(1.205, zc - .002), (.44, zc - .002), (.45, zc - .014), (.50, zc - .026), (.64, zc - .050), (.80, zc - .058), (1.0, zc - .060), (1.10, zc - .064), (1.205, zc - .064)]
        b.pair([strip("CEILING PANEL", "headliner" if v.style != "old" else "panel_light", L, rounded(cove, [0, .008, .01, .02, .03, .06, .03, .008, 0], soft))])
    for s in (1, -1):
        (y0, z0), (y1, z1) = lit
        b.add(flat("CEILING LIGHT", "light_panel", [(0, s * y0, z0), (0, s * y1, z1), (-L, s * y1, z1), (-L, s * y0, z0)][::1 if s < 0 else -1]))
        tagged(b.out[-1:], "inside", "face")
        if v.close:
            for y, z in lit:                                          # the strip's frame
                b.add(rbox("CEILING LIGHT FRAME", "alu", (L, .008, .010), (-L / 2, s * y, z - .003), 0, 0))
    if v.full:
        from ._overhead import lining
        lining(b, L, zc, lit)
    b.lamps.append(Lamp("inside", "cab", (-L / 2, 0.0, zc - .06), (0.0, 0.0, -1.0), 1.3, .3, "pos", round=False, power=150.0))
    if b.near and city:
        z, mat = min(zc - .20, v.floor_z + 1.95), "rail_yellow" if v.style == "city" else "chrome"
        for s in (1, -1):
            b.rail("GRAB BAR", mat, [(0, s * RAIL, z), (-L, s * RAIL, z)], .016, v.pick(12, 5, 0))
            b.rail("GRAB BAR HOLDER", mat, [(-L / 2, s * RAIL, z), (-L / 2, s * RAIL, zc)], .012, v.pick(8, 4, 0))
            for q in (() if v.full and v.standing else (.2, .7)):
                strap(b, v, -L * q, s * RAIL, z)
    return b.done()


def strap(b, v, x, y, z):
    """A band over the rail with a grip to hold on to."""
    b.add(rbox("STRAP", "black", (.026, .006, .15), (x, y, z - .075), 0, 0))
    if v.close:
        a = np.radians(np.linspace(0, 360, 14, endpoint=False))
        b.add(tube("STRAP GRIP", "shell_dark", np.stack([x + .052 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7, 0 * a + y, z - .200 + .050 * np.sin(a)], 1), .0085, 7, closed=True), rbox("STRAP CLIP", "shell_dark", (.036, .042, .040), (x, y, z), .008, 1))
    else:
        b.add(tube("STRAP GRIP", "shell_dark", [(x - .05, y, z - .19), (x - .04, y, z - .25), (x + .04, y, z - .25), (x + .05, y, z - .19)], .009, 3, caps=False))


def pole(v):
    """From the floor to the ceiling; ``what``: "button" a stop button on it, "reader" the card reader, "bare"."""
    b, z0, zc = Bench(v), v.floor_z, v.floor_z + v.ceiling
    if not b.near:
        return b.done()
    mat = "rail_yellow" if v.style != "old" else "chrome"
    b.rail("GRAB POLE", mat, [(0, 0, z0), (0, 0, zc)], .0165, v.pick(16, 6, 0))
    if v.close:
        for z, k in ((z0, 1), (zc, -1)):
            b.add(revolve("POLE FOOT", "alu", [(0, 0), (.036, 0), (.036, k * .008), (.018, k * .030), (0, k * .030)][::k], 18, "z").moved(t=(0, 0, z)))
    if v.full:
        z = v.bar_z
        y = v.reach
        b.rail("POLE JOINT", "alu", [(0, 0, z), (0, y, z)], .014, 10)
        b.rail("POLE COLLAR", "alu", [(0, 0, z - .025), (0, 0, z + .025)], .022, 12)
        b.rail("BAR COLLAR", "alu", [(-.022, y, z), (.022, y, z)], .021, 12)
    if v.what == "button":
        z = z0 + 1.28
        b.block("STOP BUTTON", "shell_dark", (.040, .046, .115), (.014, 0, z), .010, v.pick(2, 0, 0))
        b.block("STOP BUTTON", "button_red", (.012, .032, .032), (.036, 0, z - .012), .005, v.pick(2, 0, 0))
        if v.full:
            b.add(text("STOP LEGEND", "screen_white", "STOP", (.035, -.017 * v.side, z + .016), .010, (0, v.side, 0)))
            b.block("STOP TELLTALE", "rail_yellow", (.004, .023, .005), (.034, 0, z + .038), .001, 1)
    if v.what == "reader":                                            # it faces who comes in: the bus's outside
        z = z0 + 1.12
        b.block("CARD READER", "rail_yellow", (.135, .085, .235), (0, .045, z), .022, v.pick(3, 0, 0))
        b.block("CARD READER SCREEN", "screen_blue", (.095, .004, .065), (0, .0885, z + .055), .001, v.pick(1, 0, 0))
        if v.close:
            b.add(revolve("CARD READER FIELD", "screen_white", [(0, 0), (.036, 0), (.036, .003), (0, .003)], 24).moved(t=(0, .0865, z - .045)), revolve("CARD READER RING", "shell_dark", [(.036, 0), (.042, 0), (.042, .004), (.036, .004)], 24, closed=True).moved(t=(0, .0865, z - .045)))
        if v.full:
            b.add(text("READER STATUS", "screen_white", "OK", (.017 * v.side, .091, z + .044), .021, (-v.side, 0, 0)))
            b.rail("READER WIRE", "black", [(0, .012, z - .154), (0, .035, z - .137), (0, .035, z - .11)], .005)
            for k in range(3):
                r = .013 + k * .008
                b.rail("TAP", "screen_blue", [(.012 - r * np.cos(a), .090, z - .045 + r * np.sin(a)) for a in np.linspace(-.75, .75, 12)], .0016, 6)
    return b.done()


def shield(v):
    """Beside a door: a pane in a frame, closed below, so nobody on the seat gets the draught or a bag."""
    b, z, y0, y1 = Bench(v), v.floor_z, .335, v.half - .13
    if not b.near:
        return b.done()
    low, high = z + .10, z + min(1.52, v.ceiling - .35)
    b.add(plate("DOOR SHIELD", "panel_light", rounded([(y0 + .02, low), (y1, low), (y1, z + .70), (y0 + .02, z + .70)], .02, v.pick(3, 1, 0)), FRONT, -.009, .009), plate("DOOR SHIELD GLASS", "pane", rounded([(y0 + .02, z + .715), (y1, z + .715), (y1, high), (y0 + .02, high)], .03, v.pick(4, 1, 0)), FRONT, -.004, .004))
    b.rail("GRAB BAR", "rail_yellow" if v.style != "old" else "chrome", [(0, y0, z + .72), (0, y0, high - .04), (0, y0 + .05, high + .012), (0, y1, high + .012)], .014, v.pick(10, 4, 0))
    if v.full:
        b.rail("GLASS CHANNEL", "rubber", [(0, y0, z + .708), (0, y1, z + .708)], .014, 8)
        for h in (.18, .64, .81, 1.41):
            b.block("SHIELD CLIP", "alu", (.046, .087, .035), (0, y0 + .029, z + h), .005, 2)
    return b.done()


STOPS = ("Harbour", "Old Market", "Central Station")


def screens(v):
    """Hung from the ceiling, turned to the passengers: in a city bus two side by side – the next stops, and the map of the line; in a coach one."""
    b, zc = Bench(v), v.floor_z + v.ceiling
    if not b.near:
        return b.done()
    w, h, r = .50, .285, .012
    for k in ((1, -1) if v.style != "coach" else (0,)):
        c, z = k * (w / 2 + .018), zc - .075 - h / 2
        b.block("SCREEN CASE", "shell_dark", (.055, w + .03, h + .03), (-.0285, c, z), r, v.pick(2, 0, 0))
        x = -.057
        look = "screen_blue" if k == -1 else "screen_white"
        b.add(flat("SCREEN PICTURE", look, [(x, c + w / 2, z - h / 2), (x, c - w / 2, z - h / 2), (x, c - w / 2, z + h / 2), (x, c + w / 2, z + h / 2)]))
        if v.full:
            b.rail("SCREEN BRACKET", "alu", [(-.0285, c, z + .149), (-.0285, c, zc)], .019)
        if not v.close or (v.style == "coach" and not v.full):
            continue
        x -= .001
        way = (0, -1, 0)                                              # one reads it from behind: from his left to his right
        if k >= 0:
            b.add(flat("SCREEN BAND", "screen_blue", [(x, c + w / 2, z + h * .28), (x, c - w / 2, z + h * .28), (x, c - w / 2, z + h / 2), (x, c + w / 2, z + h / 2)]), text("SCREEN LETTERS", "screen_white", "12  Next stop" if v.full else "Next stop", (x - .001, c + w * .46, z + h * .325), .034, way))
            b.add(rbox("SCREEN LINE", "screen_blue", (.001, .006, h * .52), (x, c + w * .42, z - h * .13), 0, 0))
            for n, name in enumerate(STOPS):
                q = z + h * (.10 - .23 * n)
                b.add(revolve("SCREEN DOT", "button_red" if n == 0 else "screen_blue", [(0, 0), (.011, 0), (.011, .002), (0, .002)], 14, "x").moved(t=(x, c + w * .42, q)), text("SCREEN LETTERS", "shell_dark", name, (x, c + w * .36, q - .013), .030, way))
        else:                                                         # the line on a map
            pts = [(c + w * .40, z - h * .30), (c + w * .18, z - h * .05), (c - .02, z - h * .02), (c - w * .20, z + h * .22), (c - w * .40, z + h * .30)]
            b.add(tube("SCREEN LINE", "screen_white", [(x, y, q) for y, q in pts], .005, 5))
            for n, (y, q) in enumerate(pts):
                b.add(revolve("SCREEN DOT", "rail_yellow" if n == 2 else "screen_white", [(0, 0), (.010, 0), (.010, .004), (0, .004)], 14, "x").moved(t=(x - .003, y, q)))
    b.block("SCREEN HOLDER", "shell_dark", (.05, .16 if v.style == "coach" else .60, .07), (-.0285, 0, zc - .036), 0, 0)
    return b.done()


def rack(v):
    """Over the seats. A coach: a closed rack with flaps, lamps and air nozzles under it. A regional bus: open rails."""
    b, L, zc, out = Bench(v), v.length, v.floor_z + v.ceiling, v.half - .072
    if not b.near:
        if v.style == "coach":
            b.block("LUGGAGE RACK", "headliner", (L, .42, .22), (-L / 2, .99, zc - .14), 0, 0)
        return b.done()
    if v.style != "coach":
        z = zc - .27
        for y, r in ((.70, .013), (.82, .009), (.94, .009), (1.06, .009)):
            b.rail("LUGGAGE RACK", "alu", [(0, y, z + (.05 if y < .75 else 0)), (-L, y, z + (.05 if y < .75 else 0))], r, v.pick(8, 3, 0))
        for x in ((-L * .25, -L * .75) if v.close else (-L / 2,)):
            b.rail("LUGGAGE RACK HOLDER", "shell_dark", [(x, 1.14, z - .015), (x, .72, z - .010), (x, .685, z + .045), (x, .70, zc - .05)], .012, v.pick(8, 3, 0))
        return b.done()
    if v.full:
        from ._overhead import locker
        return locker(v)
    lines = [(out, zc - .275), (out, zc - .10), (.90, zc - .06), (.74, zc - .055), (.690, zc - .095), (.700, zc - .205), (.765, zc - .255), (.90, zc - .275)]
    b.add(strip("LUGGAGE RACK", "headliner", L, rounded(lines, [0, 0, .01, .03, .03, .05, .05, .02], v.pick(5, 2, 0))))
    n = max(1, round(L / .78))
    d = L / n
    for k in range(n):
        x = -d * (k + .5)
        b.add(rbox("RACK SERVICE PANEL", "shell_grey", (.30, .17, .014), (x, .985, zc - .281), .005 if v.close else 0, v.pick(1, 0, 0)))
        if v.close:
            b.add(rbox("RACK FLAP JOINT", "shell_dark", (.005, .010, .115), (-d * k - .003, .693, zc - .150), 0, 0), rbox("RACK FLAP HANDLE", "chrome", (.10, .012, .016), (x, .694, zc - .188), .004, 1))
            for q in (-.05, .05):
                b.add(revolve("READING LAMP", "white_lamp", [(0, 0), (.019, 0), (.019, .006), (0, .006)], 16, "z").moved(t=(x + .08, .985 + q, zc - .293)), revolve("AIR NOZZLE", "shell_dark", [(0, 0), (.020, 0), (.017, .014), (0, .014)], 14, "z").moved(t=(x - .07, .985 + q, zc - .300)))
    return b.done()


def curtain(v):
    """Drawn open: folds at both ends of a window, on a rail along its top."""
    b, L, (z0, z1), y = Bench(v), v.length, v.glass, v.half - (.055 if v.full else .098)
    if not b.near:
        return b.done()
    z1 += .02
    if v.close:
        b.rail("CURTAIN RAIL", "alu", [(-.03, y, z1), (-L + .03, y, z1)], .006, v.pick(6, 3, 0))
    n, m, w = v.pick(29, 6, 0), v.pick(4, 2, 0), .17
    for a, way in ((-.035, -1), (-L + .035, 1)):
        u = np.linspace(0, 1, n)
        rows = []
        for q in np.linspace(0, 1, m):                                # tied in a little at two thirds of its height
            tie = 1 - .42 * np.exp(-((q - .62) / .20) ** 2)
            rows.append(np.stack([a + way * w * u * tie, y + .014 * np.sin(u * np.pi * 9), np.full(n, z1 - .008 - (z1 - z0 - .03) * q)], 1))
        V = np.concatenate(rows)
        i = np.concatenate([np.arange(n - 1) + n * r for r in range(m - 1)])
        T = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])
        b.add(part("CURTAIN", "curtain", V, T, 80), part("CURTAIN", "curtain", V - [0, .0015, 0], T[:, ::-1], 80))
    return b.done()


def podium(v):
    """A footrest before and behind the box over a wheel for the benches on it. x = 0 its front end."""
    b, z, h = Bench(v), v.floor_z, v.rise
    b.block("SEAT PLATFORM", "platform", (v.length, v.half - .055 - .33, h), (-v.length / 2, (v.half - .055 + .33) / 2, z + h / 2), 0, 0)
    if v.close:
        b.block("STEP EDGE", "rail_yellow", (v.length, .022, .004), (-v.length / 2, .343, z + h + .002), 0, 0)
    return b.done()


def step(v):
    """Where the floor gets higher: a riser from side to side and the steps in the aisle. x = 0 the front of the lowest step, the riser at -v.length."""
    b, L, h, w = Bench(v), v.length, v.rise, v.half - .055
    n = max(1, int(np.ceil(h / .25 - 1e-6)))
    b.add(flat("STEP RISER", "platform", [(-L + .004, -w, v.floor_z), (-L + .004, w, v.floor_z), (-L + .004, w, v.floor_z + h), (-L + .004, -w, v.floor_z + h)]))
    for k in range(1, n):
        x = -L + (L / (n - 1)) * (n - k)
        b.block("AISLE STEP", "platform", (x + L, .60, h / n), (-L + (x + L) / 2, 0, v.floor_z + h * (k - .5) / n), 0, 0)
        if v.close:
            b.block("STEP EDGE", "rail_yellow", (.030, .60, .004), (x - .016, 0, v.floor_z + h * k / n + .002), 0, 0)
    if v.close:
        b.block("STEP EDGE", "rail_yellow", (.012, .60, .030), (-L + .010, 0, v.floor_z + h - .016), 0, 0)
    return b.done()


def stairs(v):
    """Between two decks: treads with a bright edge, closed below, a wall towards the aisle with a rail, another rail on the bus's side."""
    b, L, z0, up = Bench(v), v.length, v.floor_z, v.upper_z - v.floor_z
    n = v.pick(9, 9, 4)
    t, h = L / n, up / n
    for k in range(n):
        x, z = -t * (k + .5), z0 + h * (k + 1)
        if b.near:
            b.block("STAIR", "platform", (t, .70, .035), (x, .84, z - .0175), 0, 0), b.block("STAIR", "shell_grey", (.012, .70, h - .035), (-t * k - .012, .84, z - .035 - (h - .035) / 2), 0, 0)
            if v.close:
                b.block("STEP EDGE", "rail_yellow", (.030, .70, .004), (-t * k - .016, .84, z + .002), 0, 0)
        else:
            b.block("STAIR", "platform", (t, .72, h), (x, .84, z - h / 2), 0, 0)
    if b.near:
        wall = [(-.02, z0 + .02), (-.02, z0 + h + .10), (-L + .01, v.upper_z + .08), (-L + .01, v.upper_z - .10), (-.30, z0 + .02)]
        b.add(plate("STAIR WALL", "panel_light", wall, SIDE, .460, .484))
        mat = "rail_yellow" if v.style != "coach" else "alu"
        b.rail("GRAB BAR", mat, [(-.04, .472, z0 + .05), (-.04, .472, z0 + .92), (-.10, .472, z0 + 1.02), (-L + .02, .472, v.upper_z + .86)], .016, v.pick(10, 4, 0))
        b.rail("GRAB BAR", mat, [(-.10, 1.16, z0 + 1.00), (-L + .05, 1.16, v.upper_z + .80)], .014, v.pick(10, 4, 0))
    return b.done()


UP = ("floor_z", "ceiling", "style")
MODULES = (Shape("aisle", "Aisle", aisle, asks=("length", *UP)), Shape("pole", "Pole", pole, asks=(*UP, "what")), Shape("shield", "Pane beside a door", shield, asks=("half", *UP)), Shape("screens", "Screens for the next stop", screens, asks=UP),
           Shape("rack", "Luggage rack over the seats", rack, asks=("length", "half", *UP)), Shape("curtain", "Curtains", curtain, asks=("length", "half", "glass")), Shape("podium", "Footrest at a wheel", podium, asks=("length", "half", "floor_z", "rise")),
           Shape("step", "Step in the floor", step, asks=("length", "half", "floor_z", "rise")), Shape("stairs", "Stairs", stairs, asks=("length", "floor_z", "upper_z", "style")))
