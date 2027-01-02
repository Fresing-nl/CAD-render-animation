"""The driver's cab at the level "Full" (task 0905h): one can stand in its door and sit in its seat. A desk bent round the driver with sloping panels that are screwed in, displays, buttons with rings
of light and small letters, a driving lever in its gate, a telephone on a coiled lead, a pedal, a sprung seat on rails, a blind, a cabinet with its breakers, the wall behind with its door, trims round
every window. ``cab_rail.inside`` calls ``fill`` for a metro's or a tram's cab; x forward, y to the left, z from the rail. The other levels keep ``desk_city``."""
from __future__ import annotations

import math

import numpy as np

from ... import machine_kit as M
from ...kit import FRONT, SIDE, TOP, bar, cross, join, plate, rbox, revolve, rounded, tube
from ...parts import lamp_box, side_line
from . import _room as R
from . import people as H
from . import seats as C

UP = .70                                                                                # the desk's edge over the cab's floor
HOOD = .255                                                                             # its hood over that
LIT = ("room_lit_green", "room_lit_amber", "room_lit_white", "room_lit_blue", "room_lit_red")


def turn(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def lean(slope, yaw=0.0):
    """A panel that leans to the driver, looked at from the seat: its own x to the right, y up the panel, z out of it."""
    c, s = math.cos(slope), math.sin(slope)
    return turn(yaw) @ np.stack([np.array([0, -1.0, 0]), np.array([c, 0, s]), np.array([-s, 0, c])], 1)


def text(words, tall, x, y, z=0.0, mat="room_paper", weight=.15):
    """Small letters in the middle of (x, y) on a panel."""
    ps = M.letters(words, tall, mat, weight=weight, out=.0003, name="CAB LETTERS")
    if not ps:
        return []
    w = max(p.V[:, 0].max() for p in ps) + min(p.V[:, 0].min() for p in ps)
    return [p.moved(t=(x - w / 2, y - tall / 2, z)) for p in ps]


def soft(pts, r, n=5):
    """Round corners with the same number of points at every place, however the outline changes."""
    P, out = np.asarray(pts, float), []
    for k, (p, q) in enumerate(zip(P, r)):
        a, b = P[k - 1] - p, P[(k + 1) % len(P)] - p
        a, b = (w / np.linalg.norm(w) * min(q, .48 * np.linalg.norm(w)) for w in (a, b))
        out += [p + a * (1 - t) ** 2 + b * t * t for t in np.linspace(0, 1, n)] if q else [p]
    return np.array(out)


def flat(name, mat, w, h, x=0.0, y=0.0, z=0.0, deep=.0004, r=0.0):
    return rbox(name, mat, (w, h, deep), (x, y, z + deep / 2), r, 1 if r else 0)


# ------------------------------------------------------------------------------------------------ what stands on a panel
def board(w, h, x=0.0, y=0.0, mat="room_dark"):
    """A plate one can take out: rounded corners, four screws; its face at z = .003."""
    o = rounded([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], .006, 3)
    out = [M.slab("CAB PANEL", mat, o, TOP, -.004, .003, .0012, seg=1)]
    return out + [R.screw((x + a * (w / 2 - .009), y + b * (h / 2 - .009), .003), (0, 0, 1), .0032) for a in (1, -1) for b in (1, -1)]


def button(x, y, words, look="room_lit_green", ring=False, z=.003, big=.012):
    """A round button: a steel collar, a cap a little dished, or a dark cap in a ring of light; its word over it."""
    out = [revolve("CAB BUTTON RING", "room_steel", [(big * .80, 0), (big * .80, .0050), (big * .90, .0060), (big, .0045), (big * 1.02, 0)], 20, "z").moved(t=(x, y, z))]
    if ring:
        out += [revolve("CAB BUTTON LIGHT", look, [(big * .58, .0050), (big * .60, .0058), (big * .78, .0056), (big * .80, .0045)], 20, "z").moved(t=(x, y, z)),
                revolve("CAB BUTTON", "room_black", [(0, .0072), (big * .40, .0076), (big * .54, .0068), (big * .58, .0040)], 20, "z").moved(t=(x, y, z))]
    else:
        out.append(revolve("CAB BUTTON", look, [(0, .0074), (big * .5, .0080), (big * .70, .0072), (big * .78, .0035)], 20, "z").moved(t=(x, y, z)))
    return out + text(words, .0052, x, y + big + .0065, z)


def switch(x, y, words, on=False, z=.003):
    """A small tumbler switch on its nut."""
    a = (-1 if on else 1) * .42
    tip = (x, y + math.sin(a) * -.020, z + .006 + math.cos(a) * .020)
    return [revolve("CAB SWITCH NUT", "room_steel", [(.0030, .0062), (.0046, .0060), (.0062, .0030), (.0066, 0)], 6, "z").moved(t=(x, y, z)), tube("CAB SWITCH", "room_steel", [(x, y, z + .004), tuple((np.array((x, y, z + .006)) + tip) / 2), tip], [.0018, .0022, .0030], 8),
            *text(words, .0046, x, y + .0165, z)]


def knob(x, y, words, at=30, z=.003, r=.011):
    """A knob to turn, a white line on it, a scale round its foot."""
    n = 40
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rr = r * np.where(np.arange(n) % 4 < 2, 1.0, .90)
    ring = lambda k, h: np.column_stack([np.cos(a) * rr * k, np.sin(a) * rr * k, np.full(n, h)])                                 # noqa: E731
    out = [M.loft("CAB KNOB", "room_black", [ring(1.02, 0), ring(1.0, .004), ring(.94, .0145), ring(.84, .0160)]), flat("CAB KNOB LINE", "room_paper", .0014, r * .66, 0, r * .44, .0160)]
    T = turn(math.radians(-at))
    out = [p.moved(T, (x, y, z)) for p in out]
    for q in np.linspace(-135, 135, 7):
        out.append(flat("CAB LETTERS", "room_paper", .0010, .0030, 0, r + .0045).moved(turn(math.radians(-q)), (x, y, z)))
    return out + text(words, .0048, x, y + r + .0125, z)


def gauge(x, y, r, needle, words, top=10, z=.003, n=6):
    """A round instrument with its scale, numbers, a needle, its glass."""
    out = [revolve("CAB GAUGE RIM", "room_black", [(r * .90, .0040), (r * .92, .0100), (r * .97, .0115), (r * 1.04, .0095), (r * 1.06, 0)], 40, "z"), revolve("CAB GAUGE FACE", "room_ink", [(0, .0036), (r * .91, .0036), (r * .91, 0)], 40, "z"),
           revolve("CAB GAUGE HUB", "room_steel", [(0, .0078), (r * .09, .0074), (r * .11, .0040)], 16, "z")]
    for i, a in enumerate(np.linspace(-130, 130, 5 * n - 4)):
        m = not i % 5
        out.append(flat("CAB GAUGE MARK", "room_paper", r * (.034 if m else .016), r * (.15 if m else .08), 0, r * (.80 if m else .835), .0036).moved(turn(math.radians(-a))))
        if m:
            q = math.radians(a)
            out += text(str(round(top * i / (5 * n - 5))), r * .155, math.sin(q) * r * .58, math.cos(q) * r * .58, .0036)
    out += text(words, r * .13, 0, -r * .40, .0036)
    q = np.array([(-r * .032, -r * .18), (r * .032, -r * .18), (r * .010, r * .74), (-r * .010, r * .74)])
    out.append(plate("CAB GAUGE NEEDLE", "room_lit_amber", q, TOP, .0062, .0068).moved(turn(math.radians(-needle))))
    return [p.moved(t=(x, y, z)) for p in out]


def framed(w, h):
    """The housing of a display: a frame with a slope to its glass, keys under it; the glass at z = .0085."""
    o = lambda a, r: rounded([(-w / 2 + a, -h / 2 + a), (w / 2 - a, -h / 2 + a), (w / 2 - a, h / 2 - a), (-w / 2 + a, h / 2 - a)], r, 4)                       # noqa: E731
    k = [np.column_stack([o(a, r), np.full(20, z)]) for a, r, z in ((0, .009, -.004), (0, .009, .009), (.0015, .008, .0115), (.004, .006, .0118), (.0095, .004, .0086))]
    assert all(len(q) == len(k[0]) for q in k)
    out = [M.loft("CAB SCREEN FRAME", "room_black", k), M.slab("CAB SCREEN", "room_screen", o(.0095, .004), TOP, .0070, .0086, 0)]
    n = 7
    for i in range(n):                                                              # soft keys on the lower rim
        out.append(rbox("CAB SCREEN KEY", "room_dark", (.0125, .0050, .0022), ((i - (n - 1) / 2) * (w - .035) / (n - 1), -h / 2 + .0050, .0125), .0010, 1))
    return out


def ink(mat, w, h, x, y):
    return flat("CAB SCREEN PICTURE", mat, w, h, x, y, .0088, .0003)


def speed(w, h):
    """The driving display: a speed dial, the number in it, brake and pull beside it, the doors' state."""
    out, r, x0 = framed(w, h), h * .355, -w * .17
    for i, a in enumerate(np.linspace(-125, 125, 41)):
        m = not i % 5
        q = turn(math.radians(-a))
        p = ink("room_lit_white", .0014 if m else .0008, r * (.17 if m else .09), 0, r * (.90 if m else .94))
        out.append(p.moved(q, (x0, 0, 0)))
        if a < -10:
            out.append(ink("room_lit_green", r * .092, r * .045, 0, r * 1.05).moved(q, (x0, 0, 0)))
        if m:
            t = math.radians(a)
            out += text(str(2 * i), .0062, x0 + math.sin(t) * r * .68, math.cos(t) * r * .68, .0088, "room_lit_white")
    out += text("38", .024, x0, .002, .0088, "room_lit_white") + text("KMH", .0055, x0, -.020, .0088, "room_lit_white")
    for i, (m, f, n) in enumerate((("room_lit_blue", .62, "PULL"), ("room_lit_amber", .22, "BRAKE"))):
        x = w * (.20 + .11 * i)
        out += [ink("room_lit_white", .0125, .0007, x, h * .30), ink("room_lit_white", .0125, .0007, x, -h * .17), ink(m, .0100, h * .46 * f, x, -h * .165 + h * .23 * f), *text(n, .0045, x, h * .345, .0088, "room_lit_white")]
    for i in range(4):
        out.append(ink("room_lit_green", .0110, .0070, w * .175 + .0145 * i, -h * .28))
    return out + text("DOORS SHUT", .0048, w * .255, -h * .36, .0088, "room_lit_green") + text("NEXT  MARKET SQUARE", .0052, x0, -h * .375, .0088, "room_lit_amber")


def state(w, h):
    """The train's state: the cars in a row with their doors, a table of what is on."""
    out = [*framed(w, h), ink("room_lit_blue", w - .030, .0130, 0, h * .345), *text("LINE 5", .0066, -w * .32, h * .345, .0092, "room_paper"), *text("14.32", .0066, w * .34, h * .345, .0092, "room_paper")]
    a = (w - .050) / 3
    for i in range(3):
        x = (i - 1) * (a + .004)
        out += [ink("room_lit_white", a, .0008, x, h * .20), ink("room_lit_white", a, .0008, x, h * .055), ink("room_lit_white", .0008, h * .145, x - a / 2, h * .1275), ink("room_lit_white", .0008, h * .145, x + a / 2, h * .1275), *text(str(i + 1), .0070, x, h * .1275, .0088, "room_lit_white")]
        for k in range(3):
            for y in (.20, .055):
                out.append(ink("room_lit_green" if (i, k) != (1, 1) else "room_lit_amber", a * .16, .0034, x + (k - 1) * a * .31, h * y))
    for i, (n, m) in enumerate((("BATTERY 27V", "green"), ("AIR 8.4", "green"), ("HEATING", "white"), ("CAR 2 DOOR 4", "amber"))):
        x, y = (-.24, .24)[i % 2] * w, h * (-.09 - .115 * (i // 2))
        out += [ink("room_lit_" + m, .0055, .0055, x - w * .19, y), *text(n, .0054, x + .004, y, .0088, "room_lit_white")]
    for i in range(5):
        out += [ink("room_lit_blue", w * .155, .0100, (i - 2) * w * .178, -h * .375), *text(("DOOR", "AIR", "LAMP", "INFO", "BACK")[i], .0046, (i - 2) * w * .178, -h * .375, .0092, "room_paper")]
    return out


def looking(w, h):
    """What the cameras beside the doors see: four pictures of a platform."""
    out, a, b = framed(w, h), (w - .030) / 2, (h - .034) / 2
    for i in range(4):
        x, y = (i % 2 - .5) * (a + .003), .004 + (.5 - i // 2) * (b + .003)
        s = 1 if i % 2 else -1
        side = lambda pts, m, z=.0089: plate("CAB SCREEN PICTURE", m, [(x + s * u * a / 2, y + q * b / 2) for u, q in pts], TOP, z, z + .0001)                 # noqa: E731
        out += [ink("room_shell", a, b, x, y), side([(-1, -1), (.25, -1), (.05, .35), (-.10, .35), (-1, .1)][::s], "room_alu", .0091), side([(.25, -1), (.36, -1), (.09, .35), (.05, .35)][::s], "room_grit", .0092),
                side([(.42, -1), (1, -1), (1, 1), (.72, 1), (.12, .42), (.10, .30)][::s], "room_blue", .0091), side([(.62, -.35), (.86, -.62), (.86, .35), (.62, .30)][::s], "room_lit_white", .0092), side([(-1, 1), (.60, 1), (.05, .5), (-1, .72)][::s], "room_dark", .0091)]
        for u, q, k in ((-.55, -.25, 1.0), (-.30, .02, .6), (-.72, .05, .7))[: 1 + i % 3]:
            out += [ink("room_ink", .005 * k, .020 * k, x + s * u * a / 2, y + q * b / 2).moved(t=(0, 0, .0006)), ink("room_skin_a", .0036 * k, .0040 * k, x + s * u * a / 2, y + q * b / 2 + .0115 * k).moved(t=(0, 0, .0006))]
        out += text(f"DOOR {i + 1}", .0045, x - a / 2 + .015, y + b / 2 - .006, .0096, "room_lit_white")
    return out


def lever(x, y, at=.30):
    """The driving lever: a gate with its notches named, a gaiter, a steel stem, a grip across with the button the thumb holds down. ``at`` −1 brake … 1 pull. → (parts, the grip's place)"""
    out = [*board(.112, .176, x, y), M.slab("LEVER GATE", "room_alu", rounded([(x - .022, y - .070), (x + .022, y - .070), (x + .022, y + .070), (x - .022, y + .070)], .010, 4), TOP, .0028, .0050, .0008, seg=1)]
    for i, n in enumerate(("P4", "P3", "P2", "P1", "0", "B1", "B2", "B3", "EB")):
        q = y + .060 - .015 * i
        out += [flat("CAB LETTERS", "room_lit_red" if n == "EB" else "room_paper", .008, .0011, x + .028, q, .003), *text(n, .0058, x + .041, q, .003, "room_lit_red" if n == "EB" else "room_paper")]
    a = -.42 * at
    foot, d = np.array((x, y + .020 * at, .005)), np.array((0, -math.sin(a), math.cos(a)))
    T = np.stack([np.array((1.0, 0, 0)), np.cross(d, (1.0, 0, 0)), d], 1)
    fold = [(.0200 - .0022 * i - (.0045 if j else 0), .0062 * i + .0031 * j) for i in range(6) for j in (0, 1)]
    out.append(revolve("LEVER GAITER", "room_rubber", [(0, .040), (.0065, .040), *[(max(r, .0065), h) for r, h in fold[::-1]], (.021, -.002)], 24, "z", 50).moved(T, foot))
    out += [p.moved(T, foot) for p in (revolve("CAB LEVER", "room_steel", [(0, .122), (.0062, .122), (.0062, .03)], 16, "z"),
                                       tube("CAB LEVER GRIP", "room_black", [(-.050, 0, .128), (-.0485, 0, .128), (-.040, 0, .128), (0, 0, .129), (.040, 0, .128), (.0485, 0, .128), (.050, 0, .128)], [.010, .0140, .0165, .0175, .0165, .0140, .010], 20),
                                       revolve("CAB LEVER BUTTON", "room_red", [(0, .0050), (.0062, .0042), (.0076, 0)], 18, "x").moved(t=(.0495, 0, .128)), revolve("CAB LEVER COLLAR", "room_steel", [(.0062, .116), (.0095, .114), (.0095, .100), (.0062, .098)], 16, "z"))]
    return out, foot + d * .128


def stop(x, y):
    """The red mushroom on its yellow field."""
    o = rounded([(x - .034, y - .034), (x + .034, y - .034), (x + .034, y + .034), (x - .034, y + .034)], .006, 3)
    ring = [flat("CAB LETTERS", "room_ink", .0030, .0012, 0, .0275).moved(turn(q), (x, y, .0056)) for q in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    return [M.slab("STOP BUTTON FIELD", "room_yellow", o, TOP, .001, .0056, .001, seg=1), *ring,
            revolve("STOP BUTTON", "room_red", [(0, .0335), (.010, .0330), (.0165, .0300), (.0190, .0255), (.0180, .0215), (.0110, .0190), (.0105, .0050)], 32, "z").moved(t=(x, y, 0)), *text("STOP", .0060, x, y - .0285, .0056, "room_ink")]


def keypad(x, y):
    """A radio with its little window and twelve keys."""
    out = [*board(.150, .150, x, y), M.slab("CAB SCREEN", "room_screen", rounded([(x - .060, y + .030), (x + .014, y + .030), (x + .014, y + .060), (x - .060, y + .060)], .002, 2), TOP, .003, .0042, .0004, seg=1),
           *text("CH 5  CONTROL", .0056, x - .023, y + .050, .0043, "room_lit_amber"), *text("READY", .0056, x - .038, y + .039, .0043, "room_lit_amber")]
    for i in range(12):
        u, w = x - .050 + .024 * (i % 3), y + .012 - .0195 * (i // 3)
        out += [rbox("CAB KEY", "room_shell", (.0180, .0135, .0050), (u, w, .0052), .0022, 2), *text("123456789-0."[i], .0066, u, w, .0078)]
    for i in range(5):                                                              # its loudspeaker's slots
        out.append(flat("CAB SLOT", "room_ink", .040, .0026, x + .045, y + .055 - .0062 * i, .0029, .0003))
    return out + knob(x + .045, y - .014, "VOL", 60) + knob(x + .045, y - .052, "DIM", -40)


def handset(s, R_, t):
    """The telephone: a cradle on the panel, the receiver in it, a lead in coils that hangs in a loop to the desk."""
    out = [rbox("HANDSET CRADLE", "room_dark", (.056, .176, .014), (0, 0, .007), .006, 2)]
    q = np.linspace(-1, 1, 17)
    out.append(tube("HANDSET", "room_black", np.column_stack([0 * q, .092 * q, .049 - .009 * q * q]), .0150 + .0015 * q * q - .006 * np.abs(q) ** 12, 16, flat=.8))
    for y in (-.076, .076):
        out += [revolve("HANDSET", "room_black", [(0, -.026), (.019, -.025), (.0235, -.018), (.0235, .002), (.015, .010), (0, .012)], 28, "z").moved(t=(0, y, .036)), rbox("HANDSET REST", "room_shell", (.050, .012, .020), (0, y * .62, .018), .003, 1)]
    out += button(0, .0, "", "room_lit_green", big=.007, z=.062)
    s.put(*[p.moved(R_, t) for p in out])
    a, b = R_ @ np.array((0, -.092, .034)) + t, R_ @ np.array((.062, -.080, .006)) + t
    base = M.through([a, a + R_ @ np.array((0, -.030, .004)), (a + b) / 2 + R_ @ np.array((.006, -.052, .008)), b + R_ @ np.array((.002, -.022, .012)), b], .004)
    away = np.r_[0, np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))]
    n = int(away[-1] / .0052)
    u = np.linspace(0, away[-1], n * 9)
    P = np.stack([np.interp(u, away, base[:, k]) for k in range(3)], 1)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.cross(T, R_[:, 2] + .01)
    A /= np.linalg.norm(A, axis=1)[:, None]
    q = u / .0052 * 2 * math.pi
    s.put(tube("HANDSET LEAD", "room_black", P + .0058 * (A * np.cos(q)[:, None] + np.cross(T, A) * np.sin(q)[:, None]), .0019, 5))


# ------------------------------------------------------------------------------------------------ the desk
class Desk:
    """Its edge runs across before the driver and turns back at both sides; a section stands on it at every place. ``u`` along the edge from the middle, to the left."""
    half, r, yaw = .30, .25, math.radians(25)
    main = (.030, .008), (.236, .046)                                                 # the flat panel in the section, the upright one
    tall = (.262, .064), (.352, .226)

    def __init__(self, xe, z, fl, end, deep, free):
        self.xe, self.z, self.fl, self.deep, self.free, self.end = xe, z, fl, deep, free, end
        a = self.half + self.r * math.sin(self.yaw)
        self.bow = self.r * self.yaw
        self.long = self.half + self.bow + (end - a) / math.cos(self.yaw)

    def at(self, u):
        """→ (the edge's place, how far it has turned)"""
        s, u = math.copysign(1, u), abs(u)
        if u <= self.half:
            return np.array([self.xe, s * u, self.z]), 0.0
        a = min(u - self.half, self.bow) / self.r
        p = np.array([self.xe - self.r * (1 - math.cos(a)), s * (self.half + self.r * math.sin(a)), self.z])
        rest = max(0.0, u - self.half - self.bow)
        return p + rest * np.array([-math.sin(self.yaw), s * math.cos(self.yaw), 0]), s * a

    def section(self, deep, leg):
        o = [(leg, self.fl - self.z), (leg, -.080), (.035, -.060), (.0, -.045), (.0, .0), self.main[1], self.tall[0], self.tall[1], (.326, .236), (.332, .2555), (.400, .262), (max(deep - .02, .42), .245), (max(deep, .44), .200), (max(deep, .44), self.fl - self.z)]
        return soft(o, [0, .02, .02, .018, .014, .012, .012, .004, .004, .012, .03, .02, .03, 0])

    def body(self):
        rows = []
        us = np.unique(np.r_[np.linspace(0, self.half, 3), np.linspace(self.half, self.half + self.bow, 7), np.linspace(self.half + self.bow, self.long, 6)])
        for u in np.r_[-us[:0:-1], us]:
            p, a = self.at(u)
            n = np.array([math.cos(a), math.sin(a), 0])
            deep = self.deep
            while deep > .45 and not self.free(p + n * deep):
                deep -= .01
            o = self.section(deep, .42 if abs(u) < .34 else .30)
            rows.append(p + o[:, :1] * n + o[:, 1:] * np.array([0, 0, 1.0]))
        return rows

    def panel(self, u, up=False):
        """The frame of a panel, its middle at ``u``: ``up`` the upright one."""
        p, a = self.at(u)
        (d0, z0), (d1, z1) = self.tall if up else self.main
        return lean(math.atan2(z1 - z0, d1 - d0), a), p + turn(a) @ np.array([(d0 + d1) / 2, 0, (z0 + z1) / 2])


WORDS = (("DOOR L", "OPEN L", "SHUT", "OPEN R", "DOOR R"), ("LAMPS", "HIGH", "SAND", "HORN", "BELL"), ("WASH", "AIR", "HEAT", "TEST", "RESET"))


def desk(s, xe, x1, z, fl, end, free, old):
    d = Desk(xe, z, fl, end, x1 - xe, free)
    body, trim = "room_shell", "room_wood"
    s.put(M.loft("DESK", body, d.body()))
    # ---- a soft edge all along where the arms lie
    us = np.r_[np.linspace(-d.long + .012, -d.half, 14)[:-1], np.linspace(-d.half, d.half, 5), np.linspace(d.half, d.long - .012, 14)[1:]]
    P, N = [], []
    for u in us:
        p, a = d.at(u)
        P.append(p)
        N.append((-math.cos(a), -math.sin(a), 0))
    s.put(bar("DESK EDGE", trim if old else "room_black", np.array(P) + [0, 0, -.022], rounded([(-.012, -.026), (.012, -.024), (.016, .0), (.012, .024), (-.022, .030), (-.024, .026)], [.004, .010, .012, .012, .003, .001], 4), np.array(N), angle=50))

    def on(u, up, *parts):
        R_, t = d.panel(u, up)
        s.put(*[p.moved(R_, t) for p in parts])
        return R_, t
    # ---- the middle: two displays, under them the buttons for doors and lamps
    if old:                                                                           # two round instruments and a row of lamps, as when it was built
        on(.146, True, *board(.272, .176), *gauge(-.066, .012, .056, -30, "KMH", 60, n=7), *gauge(.066, .012, .056, 45, "BAR", 10),
           *[k for i, w in enumerate(("DOORS", "SAND", "BRAKE", "24 V", "TURN")) for k in button((i - 2) * .046, -.074, w, ("room_lit_green", "room_dark", "room_dark", "room_lit_white", "room_lit_amber")[i], big=.006)])
    else:
        on(.146, True, *speed(.272, .178))
    on(-.146, True, *state(.272, .178))
    b = board(.285, .186, -.146, 0) + board(.285, .186, .146, 0)
    for j, row in enumerate(WORDS):
        for i, w in enumerate(row):
            for side in (-1, 1):
                x, y = side * .146 + (i - 2) * .054, .058 - .058 * j
                k = (i + 2 * j + (side > 0)) % 5
                if j == 2 and side > 0:
                    b += switch(x, y, ("FAN", "WIPE", "BLIND", "CAB", "DESK")[i], i % 2)
                elif j == 1 and side > 0:
                    b += knob(x, y, ("INT", "SLOW", "WARM", "DIM", "SOUND")[i], -60 + 40 * i) if i % 2 == 0 else button(x, y, ("CALL", "TALK")[i // 2], "room_lit_white", True)
                elif j == 0:
                    b += button(x, y, w, ("room_lit_green", "room_lit_green", "room_lit_red", "room_lit_green", "room_lit_green")[i] if side < 0 else ("room_lit_white", "room_lit_amber", "room_lit_blue", "room_lit_amber", "room_lit_white")[i], side < 0)
                else:
                    b += button(x, y, w, ("room_dark", "room_paper", "room_yellow", "room_dark", "room_red")[k])
    on(0, False, *b)
    # ---- the left wing: the driving lever, the stop button; over them what the door cameras see
    m = d.half + d.bow + .115
    lv, grip = lever(.030, 0)
    R_, t = on(m, False, *lv, *stop(-.078, .045), *board(.084, .080, -.078, -.052), *knob(-.095, -.056, "WAY", 45), *button(-.060, -.056, "WAKE", "room_lit_amber", True))
    grip = R_ @ grip + t
    on(m - .02, True, *looking(.250, .176))
    # ---- the right wing: gauges, the radio, the key; the telephone
    on(-m + .055, True, *board(.128, .172, 0, 0), *gauge(-.028, .040, .032, -20, "BAR", 10), *gauge(.030, -.038, .032, 35, "VOLT", 40, n=5), *button(.036, .050, "AIR", "room_lit_green", big=.008), *button(-.032, -.040, "24 V", "room_lit_amber", big=.008))
    R_, t = on(-m, False, *keypad(-.020, .008))
    R_, t = d.panel(-m - .040, True)
    handset(s, R_, t + R_ @ np.array((.045, 0, 0)))
    # ---- lockers under both wings, each with its lock; a rail for the feet; plates that stop the shoes
    for q in (1, -1):
        p, a = d.at(q * (m + .01))
        T = turn(a)
        h = z - .12 - fl
        s.put(*[o.moved(T, p + T @ np.array((.300, 0, 0)) * (1, 1, 0) + (0, 0, fl + .02 + h / 2 - p[2])) for o in (rbox("DESK LOCKER", body, (.012, .300, h - .05), (-.005, 0, 0), .004, 2), revolve("DESK LOCK", "room_steel", [(0, .004), (.008, .0038), (.0095, 0)], 18, "x").moved(np.diag((-1., 1, -1)), (-.0115, -q * .12, h * .30)),
                                                                                                            rbox("DESK LOCKER VENT", "room_ink", (.001, .16, .004), (-.0112, 0, -h * .28), 0, 0), rbox("DESK LOCKER VENT", "room_ink", (.001, .16, .004), (-.0112, 0, -h * .32), 0, 0))])
    return d, grip


# ------------------------------------------------------------------------------------------------ the seat, the pedal, the floor
SHELL = R.Curve([(.438, .372), (.458, .400), (.442, .430), (.39, .438), (.25, .426), (.135, .426), (.076, .462), (.046, .55), (.012, .72), (-.026, .92), (-.044, 1.02), (-.052, 1.055)])


def seat(s, x, fl, st):
    """A sprung seat on rails: a rubber boot round its spring, a pan and a back with cushions of cloth and bolsters, a head rest, an arm rest at both sides, its levers. x = the back's foot."""
    own = dict(shell="room_black", cloth=st["cloth"], trim="room_dark")
    bent = C.dish(.018, .050)
    f = lambda t, w: bent(t, w) * float(np.interp(t, (.78, .97), (1, .15)))                                              # noqa: E731  its shoulders are flat
    pads = [C.R.sheet("ROOM SEAT SHELL", own["shell"], SHELL, .240, thick=.0055, dish=f, r=.120, ns=30, nv=17, soft_=.02)]
    for k, (a, b) in enumerate(((.075, .430), (.50, .965))):
        a, b = sorted(C.span(C.HIGH, a, b, k == 0))
        pads += [C.R.sheet("ROOM SEAT PAD", own["cloth"], C.HIGH, .211, a, b, thick=.004, dish=f, r=.045, lift=.0050, puff=.030, soft_=.024, ns=22, nv=17), C.R.piping("ROOM SEAT WELT", own["trim"], C.HIGH, .212, a - .001, b + .001, r=.046, lift=.0078, thick=.0026, dish=f)]
    head = C.R.Curve([(-.052, 1.040), (-.058, 1.10), (-.070, 1.18), (-.084, 1.235)])
    pads += [C.R.sheet("ROOM SEAT PAD", "room_black", head, .135, thick=.014, r=.045, lift=.004, puff=.028, soft_=.030, ns=14, nv=13), *[tube("CAB SEAT STEM", "room_steel", [(-.070, y, .98), (-.074, y, 1.12)], .006, 10) for y in (.05, -.05)]]
    out = [p for p in pads]
    out += [tube("CAB SEAT PIN", "room_dark", [(.0, y * .78, .655), (.0, y, .655)], .012, 12) for y in (.290, -.290)]
    for y in (.290, -.290):                                                          # the arm rests turn on a pin at the back
        out += [rbox("CAB SEAT ARM", "room_black", (.300, .052, .038), (.135, y, .660), .016, 3), rbox("CAB SEAT ARM", "room_dark", (.310, .020, .026), (.130, y, .634), .006, 2), revolve("CAB SEAT PIN", "room_dark", [(0, .028), (.020, .026), (.024, .018), (.024, -.018), (0, -.020)], 20, "y").moved(np.diag((1., math.copysign(1, -y), 1)), (-.022, y * .925, .636))]
    out += [rbox("CAB SEAT PAN", "room_dark", (.360, .400, .028), (.215, 0, .352), .008, 2), tube("CAB SEAT LEVER", "room_steel", [(.36, .13, .344), (.455, .13, .336), (.462, .10, .335), (.462, -.02, .335)], .0055, 8, spline=3),
            tube("CAB SEAT LEVER", "room_steel", [(.16, -.20, .345), (.16, -.262, .345), (.19, -.272, .343)], .0050, 8, spline=3), revolve("CAB KNOB", "room_black", [(0, .034), (.016, .032), (.020, .024), (.020, .006), (.012, 0)], 20, "y").moved(t=(.05, .238, .47))]
    fold = []
    for i in range(6):
        fold += [(.118, .335 - .037 * i), (.150, .3165 - .037 * i)]
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    sq = (np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5) ** (-1 / 5)
    out.append(M.loft("CAB SEAT BOOT", "room_rubber", [np.column_stack([.215 + np.cos(a) * sq * r, np.sin(a) * sq * r * .96, np.full(40, h)]) for r, h in [*fold, (.122, .108)]], angle=30))
    out.append(rbox("CAB SEAT FOOT", "room_dark", (.360, .330, .022), (.215, 0, .098), .006, 2))
    for y in (.130, -.130):
        out += [bar("CAB SEAT RAIL", "room_black", [(.005, y, .052), (.425, y, .052)], [(-.030, -.024), (.030, -.024), (.030, -.012), (.020, -.012), (.020, -.018), (-.020, -.018), (-.020, -.012), (-.030, -.012)], np.array([(0, 0, 1.0)] * 2)), rbox("CAB SEAT SLIDE", "room_steel", (.340, .026, .034), (.215, y, .070), .003, 1)]
        out += [rbox("CAB SEAT SHOE", "room_dark", (.045, .075, .012), (q, y, .0145), .003, 1) for q in (.03, .40)] + [q for k in (.03, .40) for w in (.028, -.028) for q in M.bolt((k, y + w, .0205), (0, 0, 1), .008, "room_steel", False)]
    s.put(*[p.moved(t=(x, 0, fl)) for p in out if p])


def pedal(s, x, z):
    """A foot plate that slopes up to the front, a ribbed pedal on it with its hinge and spring."""
    a = math.radians(24)
    T = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    out = [M.slab("FOOT PLATE", "room_alu", rounded([(0, -.24), (.300, -.24), (.300, .24), (0, .24)], .012, 3), TOP, .0, .005, .0015, seg=1)]
    out += [flat("FOOT PLATE GRIP", "room_rubber", .240, .010, .145, y, .005, .003, .0012) for y in np.linspace(-.21, .21, 15) if not -.165 < y < -.005]
    P = np.array([[math.cos(.12), 0, -math.sin(.12)], [0, 1, 0], [math.sin(.12), 0, math.cos(.12)]])
    ped = [M.slab("CAB PEDAL", "room_steel", rounded([(0, -.060), (.180, -.060), (.180, .060), (0, .060)], .012, 4), TOP, .0, .006, .002, seg=1), *[rbox("CAB PEDAL RIB", "room_rubber", (.0085, .100, .005), (.020 + .0156 * i, 0, .0075), .002, 1) for i in range(10)],
           tube("CAB PEDAL HINGE", "room_steel", [(.0, -.066, -.002), (.0, .066, -.002)], .006, 12)]
    out += [p.moved(P, (.060, -.085, .014)) for p in ped] + [revolve("CAB PEDAL SPRING", "room_black", [(.010, .028), (.012, .024), (.009, .019), (.012, .014), (.009, .009), (.012, .004), (.010, 0)], 18, "z").moved(t=(.205, -.085, .005))]
    s.put(*[p.moved(T, (x, 0, z)) for p in out])
    s.put(M.slab("FOOT PLATE SIDE", "room_dark", [(x, z), (x + .300 * math.cos(a), z), (x + .300 * math.cos(a), z + .300 * math.sin(a))], SIDE, -.236, .236, .001, seg=1))


def cabinet(s, x, y0, y1, z0, z1, st):
    """A cabinet on the wall: behind its frame, in a niche, breakers in rows with their levers, names under them; a latch, vents, a plate."""
    a, b, m = .090, y1 - y0, (y0 + y1) / 2
    n0, n1 = z0 + .30, z1 - .055
    niche = rounded([(y0 + .030, n0), (y1 - .030, n0), (y1 - .030, n1), (y0 + .030, n1)], .010, 3)
    box = rounded([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], .012, 3)
    out = [M.slab("CAB CUPBOARD", st["panel"], box, FRONT, x, x + a, .006, seg=2, holes=(niche,)), M.slab("CAB CUPBOARD NICHE", "room_dark", M.grown(niche, .004), FRONT, x + .004, x + .016, 0),
           R.loop("CAB CUPBOARD LIP", "room_alu", [(x + a + .0005, p, q) for p, q in niche], .0035, 6)]
    rows = max(2, int((n1 - n0 - .03) / .115))
    k = int((b - .085) / .0185)
    for j in range(rows):
        z = n1 - .070 - .115 * j
        out += [rbox("CAB BREAKER RAIL", "room_alu", (.008, b - .072, .035), (x + .020, m, z), .001, 0), rbox("CAB LABEL", "room_paper", (.0008, b - .080, .0135), (x + .0165, m, z - .054), 0, 0)]
        for i in range(k):
            y, on = m + (i - (k - 1) / 2) * .0185, (3 * i + 5 * j) % 11 != 4
            t = z + (.007 if on else -.007)
            out += [rbox("CAB BREAKER", "room_paper", (.030, .0174, .080), (x + .038, y, z), .0014, 1), rbox("CAB BREAKER", "room_paper", (.014, .0174, .044), (x + .058, y, z), .0014, 1), rbox("CAB BREAKER LEVER", "room_blue" if i % 4 else "room_ink", (.013, .0095, .0075), (x + .070, y, t), .0018, 1),
                    rbox("CAB BREAKER MARK", "room_ink", (.0004, .0090, .0014), (x + .0533, y, z + .031), 0, 0), rbox("CAB BREAKER MARK", "room_ink", (.0004, .0060 + .001 * (i % 4), .0018), (x + .0171, y, z - .052), 0, 0)]
    for i in range(5):
        out.append(rbox("CAB SLOT", "room_ink", (.0008, b * .55, .0050), (x + a + .0001, m, z0 + .060 + .014 * i), 0, 0))
    out += [R.turned("CAB LATCH", "room_steel", [(0, .010), (.006, .0095), (.008, .004), (.016, .0035), (.018, 0)], "x", at=(x + a, y0 + .040, z0 + .20), n=20), rbox("CAB LATCH", "room_steel", (.005, .026, .007), (x + a + .011, y0 + .040, z0 + .20), .002, 1)]
    out += [p.moved(R_FACE, (x + a, m + .02, z0 + .205)) for p in [flat("CAB LABEL", "room_yellow", .072, .034), *text("POWER", .0075, 0, .006, .0005, "room_ink"), *text("24 V", .0075, 0, -.007, .0005, "room_ink")]]
    s.put(*[p for p in out if p])


R_FACE = np.stack([np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0])], 1)                       # a plate on the wall behind, looked at from the front


def back(s, x, fl, f, top, width, st, open_, old):
    """The wall behind the driver, its two faces: panels, a door in a frame with a long pane, a handle, a hook with a coat hanger's bar, notices. ``open_`` = (half, height) of a wide way in the car's end wall that it fills
    (a tram), else the car has a door of its own there. ``width(z)`` = half the room."""
    d, h = .300, min(1.92, top - fl - .06)
    leaf = rounded([(-d, fl + .004), (d, fl + .004), (d, fl + h), (-d, fl + h)], [.002, .002, .05, .05], 5)
    pane = rounded([(-d + .085, fl + .86), (d - .085, fl + .86), (d - .085, fl + h - .14), (-d + .085, fl + h - .14)], .045, 5)
    z = np.linspace(fl, top, 14)
    y = np.array([width(q) for q in z])
    whole = cross(np.concatenate([np.stack([y, z], 1), np.stack([-y, z], 1)[::-1]]))
    hole = M.grown(leaf, .022)
    hole = [(p, min(q, 9) if q > fl + .1 else fl - .01) for p, q in hole]
    mat = st["panel"]
    side = []
    if open_:
        a = open_[0]
        side = [rounded([(k * (d + .095), f + .95), (k * (a - .055), f + .95), (k * (a - .055), f + h - .12), (k * (d + .095), f + h - .12)], .045, 5) for k in (1, -1)]
    wall = whole - cross(hole)
    for o in side:
        wall -= cross(o)
    xs = (x - .024, x)
    for c in wall.decompose():
        ps = sorted(c.to_polygons(), key=lambda q: -abs(cross(q).area()))
        s.put(M.slab("CAB WALL", mat, ps[0], FRONT, *xs, .003, seg=1, holes=ps[1:]))
    x0 = x - .024
    if open_:                                                                        # the same towards the car, set into its way
        a, up = open_
        x0 = -.082
        o = rounded([(-a + .004, f), (a - .004, f), (a - .004, f + up - .006), (-a + .004, f + up - .006)], [0, 0, .066, .066], 6)
        face = cross(o) - cross([(p, q if q > fl + .1 else f - .02) for p, q in hole])
        for w in side:
            face -= cross(w)
        for c in face.decompose():
            ps = sorted(c.to_polygons(), key=lambda q: -abs(cross(q).area()))
            s.put(M.slab("CAB WALL", "room_wood" if old else mat, ps[0], FRONT, x0, x0 + .018, .003, seg=1, holes=ps[1:]))
        for w in side:
            w = np.asarray(w)
            s.put(bar("CAB WALL REVEAL", "room_dark", np.column_stack([np.full(len(w), (x0 + x) / 2), w]), [(-.0035, -(x - x0) / 2 - .004), (.0015, -(x - x0) / 2 - .004), (.0015, (x - x0) / 2 + .004), (-.0035, (x - x0) / 2 + .004)], np.column_stack([np.zeros(len(w)), w.mean(0) - w]), closed=True),
                  plate("CAB WALL GLASS", "room_pane", M.grown(w, .002), FRONT, x - .020, x - .015))
    m = (x0 + x) / 2                                                                 # the jamb goes through the whole wall, the leaf stands in its middle
    line = [(m, q, r) for q, r in ((d + .012, fl), (d + .012, fl + h - .05), *[(d + .012 - .062 + .062 * math.cos(t), fl + h - .05 + .062 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 6)[1:]])]
    line += [(m, -q, r) for _m, q, r in line[::-1]]
    wide = (x - x0) / 2 + .008
    near = np.array([(0, math.copysign(1, q) if r < fl + h - .05 else q / (d + .012), 0 if r < fl + h - .05 else 1.0) for _m, q, r in line])
    s.put(bar("CAB DOOR FRAME", "room_alu" if not old else "room_wood", line, [(-.006, -wide), (.030, -wide), (.030, -wide + .006), (.004, -wide + .006), (.004, wide - .006), (.030, wide - .006), (.030, wide), (-.006, wide)], near))
    s.put(M.slab("CAB DOOR", "room_wood" if old else st["panel"], leaf, FRONT, m - .015, m + .015, .003, seg=1, holes=(pane,)), plate("CAB DOOR PANE", "room_pane", M.grown(pane, .002), FRONT, m - .003, m + .003),
          rbox("CAB DOOR SILL", "room_alu", (x - x0 + .02, 2 * d + .02, .004), (m, 0, fl + .001), .001, 0))
    for k in (1, -1):
        at = m + k * .015
        s.put(R.loop("CAB DOOR RUBBER", "room_rubber", [(at, p, q) for p, q in pane], .0065, 7), rbox("CAB DOOR PLATE", "room_steel", (.003, .046, .190), (at + k * .001, -d + .050, fl + 1.00), .001, 1),
              tube("CAB DOOR HANDLE", "room_steel", [(at, -d + .050, fl + 1.03), (at + k * .038, -d + .050, fl + 1.03), (at + k * .045, -d + .062, fl + 1.03), (at + k * .045, -d + .165, fl + 1.03)], .0085, 12, spline=3), rbox("CAB DOOR KICK", "room_alu", (.002, 2 * d - .05, .17), (at + k * .0005, 0, fl + .115), .0008, 1))
    if open_:
        T = np.stack([np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])], 1)
        s.put(*[p.moved(T, (m - .0152, .03, fl + .70)) for p in [flat("CAB NOTICE", "room_paper", .200, .072, deep=.0008, r=.0003), *text("STAFF ONLY", .0135, 0, .013, .0008, "room_ink"), *text("PLEASE DO NOT TALK", .0075, 0, -.009, .0008, "room_ink"), *text("TO THE DRIVER", .0075, 0, -.021, .0008, "room_ink")]])
    return d


def hanging(s, x, y, z):
    """A hook with a warning vest on it."""
    s.put(R.turned("CAB HOOK", "room_steel", [(0, .004), (.012, .003), (.014, 0)], "x", at=(x, y, z), n=18), tube("CAB HOOK", "room_steel", [(x + .002, y, z), (x + .030, y, z - .004), (x + .044, y, z + .008), (x + .046, y, z + .024)], .004, 8, spline=3))
    n, m = 22, 25
    t, w = np.linspace(0, 1, m), np.linspace(-1, 1, n)
    rows = []
    for q in t:
        half = .030 + .130 * min(1, q * 3.2) ** .7
        wave = .012 * (.4 + q) * np.sin(w * 7 + 1.2 * q) + .006 * np.sin(w * 15 + 3 * q)
        rows.append(np.column_stack([x + .040 + wave + .010 * (1 - w * w), y + w * half * (1 + .05 * math.sin(6 * q)), np.full(n, z + .010 - .56 * q) - .030 * np.abs(w) * (1 - q) * (q > 0)]))
    G = np.array(rows)
    for a, b, mat in ((0, 13, "room_yellow"), (13, 16, "room_steel"), (16, 19, "room_yellow"), (19, 22, "room_steel"), (22, m - 1, "room_yellow")):
        front = G[a:b + 1]
        ring = np.concatenate([front, front[:, ::-1] - (.0035, 0, 0)], 1)
        s.put(M.loft("CAB VEST", mat, ring, angle=70))


def blind(s, x, z, y0, y1, down):
    """A roller blind over the screen: its brackets, the roll, the cloth, a bar in its hem, a cord."""
    s.put(tube("BLIND ROLL", "room_black", [(x, y0, z), (x, y1, z)], .019, 24), *[rbox("BLIND BRACKET", "room_dark", (.050, .006, .056), (x, y, z + .004), .003, 1) for y in (y0 - .006, y1 + .006)],
          rbox("BLIND CLOTH", "room_black", (.0012, y1 - y0 - .012, down), (x + .0185, (y0 + y1) / 2, z - down / 2), 0, 0), tube("BLIND BAR", "room_alu", [(x + .0185, y0 + .004, z - down), (x + .0185, y1 - .004, z - down)], .006, 12),
          tube("BLIND CORD", "room_paper", [(x + .012, y0 + .03, z - down), (x + .010, y0 + .03, z - down - .06)], .0012, 5), revolve("BLIND CORD", "room_black", [(0, .012), (.005, .008), (.007, -.006), (0, -.010)], 12, "z").moved(t=(x + .010, y0 + .03, z - down - .068)))


def trims(s, q, seen):
    """From inside every window has a frame that closes the lining against the glass; the driver's own door its joint and a handle."""
    done = set()
    for name, outline, look in seen:
        if name in done or not name.endswith(("RUBBER", "SEAL")):
            continue
        done.add(name)
        door = name.endswith("SEAL")
        o = np.asarray(outline) if door else np.asarray(max(cross(outline).offset(-.030 if "SCREEN" in name else -.018, M.m3.JoinType.Round, 2.0, 24).to_polygons(), key=len))
        P, N = q.ring(o, look, 90)
        keep = np.r_[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > .004]
        P, N = P[keep], N[keep]
        sect = [(-.050, -.007), (-.076, -.009), (-.081, -.005), (-.081, .005), (-.076, .009), (-.050, .007)] if door else rounded([(-.012, -.019), (-.074, -.021), (-.080, -.016), (-.080, .016), (-.074, .021), (-.012, .019)], [0, .003, .004, .004, .003, 0], 3)
        p = bar("WINDOW TRIM" if not door else "CAB SIDE DOOR JOINT", "room_dark" if not door else "room_rubber", P, sect, N, closed=True, angle=45)
        s.put(p) if look == "front" else s.both(p)


def fill(s, q, c, v, sh, X, seen):
    """Everything inside the cab. ``seen`` = the windows' and the door's outlines on the front (name, outline, look)."""
    from ..cab_rail import room
    z, first = c.z, len(s.out)
    fl, up = v.floor + sh.up, z(min(3.42, sh.high - .38))
    old, tram = sh.round_top, bool(sh.extra)
    st = R.STYLE["old" if old else "back" if tram else "shell"]
    free = lambda x, zs, off=.082: room(q.B, x, zs, off)                                                                # noqa: E731
    xw = .046
    # ---- the wall behind, floor, ceiling
    back(s, xw, fl, v.floor, up + .02, lambda h: room(q.B, .05, (h,), .060), st, (.78, 2.12) if tram else None, old)
    x1 = X - .12
    e = [(x, free(x, (fl - .02, fl + .01), .060)) for x in np.linspace(xw - .02, x1, 16)]
    e = [p for p in e if p[1] > .15]
    s.put(plate("CAB FLOOR", st["floor"], [*e, *[(x, -y) for x, y in e[::-1]]], TOP, fl - .03, fl))
    for k in (1, -1):                                                                 # a skirting round the foot of the lining
        s.put(bar("CAB SKIRTING", "room_dark", [(x, k * (y - .004), fl) for x, y in e], [(-.004, 0), (.008, 0), (.008, .070), (.004, .076), (-.004, .076)][::k], [(0, -k, 0)] * len(e)))
    e = [(x, room(q.B, x, (up, up + .02), .060)) for x in np.linspace(xw - .02, x1, 24)]
    e = [p for p in e if p[1] > .40]
    s.put(M.slab("CAB CEILING", st["wall"], [*e, *[(x, -y) for x, y in e[::-1]]], TOP, up, up + .012, .003, seg=1))
    xc = (xw + e[-1][0]) / 2
    # ---- in the ceiling: a lamp, a reading lamp over the desk, a grille, a loudspeaker
    y, dim = min(.52, e[-1][1] - .10), []
    for k in (1, -1):
        x = min(xc + .06, e[-1][0] - .20)
        q_, a = lamp_box("CAB LAMP", f"inside_cab{'lr'[k < 0]}", "inside", (.300, .060, .006), (x, k * y, up - .0055), (0, 0, -1), .002, "white_lamp")
        s.put(q_, rbox("CAB LAMP FRAME", "room_alu", (.324, .084, .010), (x, k * y, up - .001), .003, 1))
        s.lamps.append(a)
        dim.append(q_)
    s.put(rbox("CAB GRILLE", "room_alu", (.120, .300, .006), (xw + .16, .22, up - .002), .002, 1), *[rbox("CAB SLOT", "room_ink", (.006, .270, .001), (xw + .115 + .011 * i, .22, up - .0052), 0, 0) for i in range(9)])
    s.put(R.turned("CAB SPEAKER", "room_dark", [(0, .004), (.045, .004), (.050, .0035), (.052, 0)], "z", n=36).moved(np.diag((1., -1, -1)), (xw + .16, -.22, up)), *[flat("CAB SLOT", "room_ink", .0048, .0048).moved(np.diag((1., -1, -1)), (xw + .16 + r * math.cos(t), -.22 + r * math.sin(t), up - .0041)) for r, n in ((0, 1), (.012, 6), (.024, 12), (.036, 18)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    # ---- the desk
    xs = sh.seat - .25                                                                # the seat's back
    xe, ze = xs + .47, fl + UP
    inside_ = lambda p: q.B.field(np.array([(p[0], p[1], fl + .05), (p[0], p[1], ze + .10), (p[0], p[1], ze + HOOD - .02)])).max() < -.080                    # noqa: E731
    xd = xe + .45
    while xd < X and inside_((xd + .01, 0)):
        xd += .01
    end = min(.80, free(xe + .10, (fl + .1, ze + .1)) - .02)
    d, grip = desk(s, xe, xd, ze, fl, end, inside_, old)
    # ---- on both sides a shelf out to the wall, open lockers' fronts under it
    p, a = d.at(d.long)
    x0 = max(p[0] + .06, (sh.door[1] + .03) if sh.door else 0)
    e = [(x, free(x, (ze - .30, ze, ze + .02), .072)) for x in np.linspace(x0, X - .15, 14)]
    e = [k for k in e if k[1] > d.end + .05]
    if len(e) > 2:
        o = [(x0, d.end + .003), (e[-1][0], d.end + .003), *e[::-1]]
        o = o if len(o) > 3 else []
        s.both(M.slab("CAB SHELF", st["panel"] if old else "room_shell", o, TOP, ze - .030, ze - .004, .004, seg=2), rbox("DESK LOCKER", st["panel"] if old else "room_shell", (.018, e[0][1] - d.end - .008, ze - .034 - fl), (x0 + .024, (e[0][1] + d.end) / 2, (fl + ze - .034) / 2), .003, 1),
               R.turned("DESK LOCK", "room_steel", [(0, .004), (.008, .0038), (.0095, 0)], "x", n=18).moved(np.diag((-1., -1, 1)), (x0 + .015, d.end + .06, ze - .10)))
        xm, ym = x0 + .10, min(d.end + .14, (d.end + e[1][1]) / 2)
        s.put(R.turned("CUP", "room_paper", [(0, .008), (.026, .008), (.033, .090), (.0355, .092), (.0360, .089), (.028, .001), (0, 0)], "z", n=32, at=(xm, ym, ze - .004)), R.turned("CUP", "room_leather", [(0, .070), (.0312, .070)], "z", n=32, at=(xm, ym, ze - .004)))
        T = turn(.2)
        s.put(*[k.moved(T, (xm + .02, -ym, ze - .004)) for k in (rbox("ROUTE BOOK", "room_blue", (.105, .150, .002), (0, 0, .013), .0005, 0), rbox("ROUTE BOOK", "room_paper", (.101, .146, .010), (0, 0, .007), .001, 0), rbox("ROUTE BOOK", "room_blue", (.105, .150, .002), (0, 0, .001), .0005, 0))])
    # ---- between the hood and the screen: a dark shelf, its slots blow at the glass
    zs, near = ze + .195, []
    for u in np.linspace(d.long, -d.long, 25):
        p, a = d.at(u)
        near.append(p + turn(a) @ np.array([.400, 0, 0]))
    e = [(x, free(x, (zs,), .072)) for x in np.linspace(near[0][0] - .05, X, 44)]
    e = [k for k in e if k[1] > .06]
    if len(e) > 3:
        o = cross([*[(x, -y) for x, y in e], *[(x, y) for x, y in e[::-1]]]) - cross([(k[0], k[1]) for k in near] + [(near[-1][0], -3), (-3, -3), (-3, 3), (near[0][0], 3)])
        o = max(o.simplify(.0008).to_polygons(), key=lambda k: abs(cross(k).area()), default=())
        if len(o):
            s.put(M.slab("SCREEN SHELF", "room_black", np.asarray(o), TOP, zs - .012, zs, .003, seg=1))
    if sh.door:                                                                      # the driver's own door has a lock with a lever inside, a rail to pull it by
        P, N = side_line(q.S, [(sh.door[0] + .075, fl + 1.02), (sh.door[0] + .075, fl + .92), (sh.door[1] - .06, fl + .70), (sh.door[1] - .06, fl + .95), (sh.door[1] - .06, fl + 1.20)])
        P = P - N * .070
        a, b = P[0], P[1]
        s.both(rbox("CAB DOOR PLATE", "room_steel", (.050, .004, .230), tuple((a + b) / 2), .0015, 1), tube("CAB DOOR HANDLE", "room_steel", [tuple(a), tuple(a - (0, .042, 0)), tuple(a - (-.012, .050, 0)), tuple(a - (-.120, .050, 0))], .0085, 12, spline=3),
               tube("CAB DOOR RAIL", "room_steel", [tuple(P[2] + (0, .01, 0)), tuple(P[2] - (0, .045, -.012)), tuple(P[3] - (0, .048, 0)), tuple(P[4] - (0, .045, .012)), tuple(P[4] + (0, .01, 0))], .011, 12, spline=4))
    seat(s, xs, fl, st)
    mat = rounded([(xe - .22, -.30), (xe + .16, -.30), (xe + .16, .30), (xe - .22, .30)], .02, 4)
    s.put(M.slab("CAB MAT", "room_rubber", mat, TOP, fl, fl + .005, .002, seg=1), *[rbox("CAB MAT RIB", "room_rubber", (.340, .008, .003), (xe - .03, y, fl + .006), .001, 0) for y in np.linspace(-.27, .27, 19)])
    pedal(s, xe + .165, fl + .002)
    # ---- on the wall behind: the cabinet at the driver's right, a vest and the extinguisher at the left
    wide = min(room(q.B, .10, (h,), .085) for h in (fl + .9, fl + 1.75))
    y0, y1 = -min(wide, .355 + .40), -.355
    if y1 - y0 > .20:
        cabinet(s, xw, y0, y1, fl + .92, min(fl + 1.72, up - .08), st)
    y = min(.355 + .13, wide - .10)
    s.put(R.turned("EXTINGUISHER", "room_red", [(0, .345), (.016, .345), (.020, .330), (.052, .300), (.056, .280), (.056, .012), (.050, 0), (0, 0)], "z", n=32, at=(xw + .070, y, fl + .06)), rbox("EXTINGUISHER VALVE", "room_black", (.026, .026, .040), (xw + .070, y, fl + .425), .005, 1),
          tube("EXTINGUISHER GRIP", "room_black", [(xw + .070, y, fl + .444), (xw + .125, y + .01, fl + .468)], .006, 8), tube("EXTINGUISHER HOSE", "room_rubber", [(xw + .083, y, fl + .425), (xw + .125, y + .02, fl + .38), (xw + .134, y + .02, fl + .28), (xw + .132, y + .015, fl + .18)], .008, 10, spline=4),
          rbox("EXTINGUISHER LABEL", "room_paper", (.002, .060, .090), (xw + .1255, y, fl + .21), .0005, 0), rbox("EXTINGUISHER STRAP", "room_steel", (.068, .118, .016), (xw + .062, y, fl + .25), .004, 1), rbox("EXTINGUISHER FOOT", "room_dark", (.130, .125, .012), (xw + .066, y, fl + .053), .003, 1))
    if not tram:
        hanging(s, xw, y, fl + 1.62)
    # ---- over the screen the blind, a sun visor beside it; every window's trim
    zt = min(z(max(h for _y, h in sh.screen)) - .07, up - .03)
    x = float(q.B.nose_at(.35, zt)) - (.235 if sh.display else .12)
    y = min(.42, free(x, (zt,)) - .05)
    if y > .2:
        blind(s, x, zt, -y, y, .085)
        s.put(*[rbox("BLIND BRACKET", "room_dark", (.022, .008, up - zt - .02), (x, k * (y + .006), (up + zt + .02) / 2), .002, 1) for k in (1, -1)])
    trims(s, q, seen)
    # ---- the driver, a hand on the lever
    for k in H.sitting(4, tuple(np.array(grip) - (xs, 0, fl))):
        k.name = "DRIVER"
        s.put(k.moved(t=(xs, 0, fl)))
    mine, groups, rest = s.out[first:], {}, []
    for k in mine:
        rest.append(k) if any(k is o for o in dim) or k.name == "DRIVER" or getattr(k, "lamp", "") else groups.setdefault((k.name, k.mat), []).append(k)
    s.out[first:] = rest + [join(k, name=n) if len(k) > 1 else k[0] for (n, _m), k in groups.items()]


__all__ = ["fill"]
