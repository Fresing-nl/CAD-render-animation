"""What is seen behind an open cover of a bus (task 0888b): the motor, batteries, air tanks, a charging socket. Drawn as shapes of their own that are only there
when a cover stands open or the bus is in parts. ``v.room`` = (x0, x1, y0, y1, z0, z1) of the space, open towards the cover; nothing here reaches out of it."""
from __future__ import annotations

import math

import numpy as np

from ..bus_frame import Shape
from ..bus_kit import nook
from ._kit import Bench, rbox, revolve, tube

ELECTRIC = ("battery", "hydrogen")


class Room(Bench):
    """A bench in a space with its middle, its size and the pieces that come back in every one of them."""
    def __init__(self, v):
        super().__init__(v)
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1 = v.room
        self.w, self.h = self.y1 - self.y0, self.z1 - self.z0

    def box(self, name, mat, a, b, r=.008):
        """From one corner to the other. (Far away only the large ones are left, here and below.)"""
        a, b = np.minimum(a, b), np.maximum(a, b)
        if not self.near and np.prod(b - a) < .025:
            return
        self.add(rbox(name, mat, tuple(b - a), tuple((a + b) / 2), r if self.near else 0, self.v.pick(2, 1, 0)))

    def drum(self, name, mat, at, axis, r, long, n=28, edge=.10):
        """A cylinder with soft ends round ``at``."""
        e, h = min(edge * r, long / 4), long / 2
        if self.near:
            self.add(revolve(name, mat, [(0, -h), (r - e, -h), (r, -h + e), (r, h - e), (r - e, h), (0, h)], self.v.pick(n, max(8, n // 2), 5), axis).moved(t=at))

    def disc(self, name, mat, at, axis, rows, n=28):
        if self.near:
            self.add(revolve(name, mat, rows, self.v.pick(n, max(8, n // 2), 5), axis).moved(t=at))

    def hose(self, name, mat, pts, r, spline=6):
        if self.near:
            self.add(tube(name, mat, pts, r, self.v.pick(12, 7, 4), spline=self.v.pick(spline, max(2, spline // 2), 0)))

    def screws(self, mat, pts, axis, r=.009, high=.007):
        if self.v.close:
            self.add(*(revolve("SCREW", mat, [(0, high), (r, high), (r, 0)], 6, axis).moved(t=p) for p in pts))


# --------------------------------------------------------------------------------------------- the motor room at the rear: open towards -x
def motor_room(v):
    b = Room(v)
    b.add(*nook("MOTOR ROOM", "room_grey", v.room, "-x", "interior"))
    (electric if v.power in ELECTRIC else engine)(b, v)
    if b.near:                                                         # its floor: a tray with two bearers
        for y in (-.42, .42):
            b.box("MOTOR BEARER", "chassis", (b.x0 + .06, y - .03, b.z0 + .004), (b.x1 - .02, y + .03, b.z0 + .065))
    return b.done()


def electric(b, v):
    x, z0, z1 = b.x0 + .10, b.z0, b.z1                                 # what is nearest to the cover begins here
    # the motor lies across, its gear at one end, ribs round it
    m = (x + .175, -.16, z0 + .235)
    b.drum("MOTOR", "alu", m, "y", .165, .56, 40)
    for k in range(9 if v.close else 5 if b.near else 0):
        b.disc("MOTOR RIB", "alu", (m[0], m[1] - .215 + .43 * k / (8 if v.close else 4), m[2]), "y", [(.160, -.006), (.178, -.005), (.178, .005), (.160, .006)], 40)
    b.drum("MOTOR GEAR", "castiron", (m[0], m[1] + .37, m[2] - .01), "y", .150, .18, 32)
    b.disc("MOTOR END", "castiron", (m[0], m[1] - .285, m[2]), "y", [(0, -.045), (.05, -.045), (.06, -.02), (.135, -.012), (.150, 0)], 32)
    # above it the electronics in a ribbed box, the coolant bottle, the fuse box
    b.box("POWER BOX", "alu", (x + .03, -.52, z1 - .205), (x + .33, .14, z1 - .035), .012)
    for k in range(15 if v.close else 0):
        y = -.49 + .60 * k / 14
        b.box("POWER BOX RIB", "alu", (x + .018, y - .004, z1 - .190), (x + .034, y + .004, z1 - .055), .001)
    b.box("FUSE BOX", "black", (x + .05, .24, z1 - .225), (x + .25, .50, z1 - .045), .010)
    b.disc("COOLANT BOTTLE", "white_lamp", (x + .13, .665, z0 + .175), "z", [(0, 0), (.080, .004), (.088, .02), (.088, .19), (.060, .235), (.026, .245), (0, .245)], 28)
    b.disc("COOLANT CAP", "black", (x + .13, .665, z0 + .42), "z", [(.036, 0), (.036, .028), (.030, .034), (0, .034)], 20)
    b.box("BOTTLE SEAT", "chassis", (x + .02, .55, z0 + .14), (x + .25, .78, z0 + .172))
    # the pump and the fan of its cooler at the other side
    fan(b, (x + .03, -.755, z0 + .30), .165)
    # high voltage: three cables from the box down to the motor
    for k in range(3):
        y = -.33 + .085 * k
        b.hose("HIGH VOLTAGE CABLE", "cable_orange", [(x + .06, y, z1 - .205), (x + .035, y + .005, z1 - .255), (x + .055, y + .03, m[2] + .19), (x + .11, y + .035, m[2] + .145)], .0135)
        if v.close:
            b.disc("CABLE GLAND", "black", (x + .06, y, z1 - .222), "z", [(.021, 0), (.021, .022), (0, .022)], 16)
    b.hose("HIGH VOLTAGE CABLE", "cable_orange", [(x + .10, .14, z1 - .13), (x + .08, .18, z1 - .14), (x + .09, .24, z1 - .13)], .015)
    b.hose("HOSE", "black", [(x + .13, .60, z0 + .20), (x + .07, .45, z0 + .13), (x + .06, .34, z0 + .30), (x + .09, .31, z0 + .44), (x + .12, .18, z1 - .23), (x + .12, .10, z1 - .20)], .019, 8)
    b.hose("HOSE", "black", [(x + .10, .665, z0 + .40), (x + .05, .60, z0 + .50), (x + .07, .55, z1 - .12), (x + .12, .50, z1 - .10)], .013, 8)
    if v.close:                                                        # our own small sign: high voltage
        b.box("SIGN PLATE", "sign_yellow", (x + .0135, -.10, z1 - .160), (x + .0175, .03, z1 - .070), .001)
        b.hose("SIGN BOLT", "black", [(x + .013, -.030, z1 - .080), (x + .013, -.048, z1 - .115), (x + .013, -.022, z1 - .113), (x + .013, -.040, z1 - .150)], .0035, 0)


def engine(b, v):
    """A diesel or gas engine, lengthways in the middle: what one sees is its end with the belt, the cooler beside it, the air filter above."""
    x, z0, z1 = b.x0 + .07, b.z0, b.z1
    b.box("ENGINE BLOCK", "castiron", (x + .13, -.36, z0 + .07), (b.x1 - .01, .20, z0 + .40), .02)
    b.box("ENGINE COVER", "black", (x + .11, -.33, z0 + .39), (b.x1 - .01, .17, z0 + .50), .035)
    b.box("BELT PLATE", "alu", (x + .10, -.34, z0 + .09), (x + .135, .18, z0 + .38), .01)
    wheels = (((-.08, .16), .105), ((-.25, .32), .062), ((.10, .33), .070), ((-.26, .15), .045))
    for (y, z), r in wheels:
        b.disc("BELT PULLEY", "steel", (x + .10, y, z0 + z), "x", [(0, -.050), (.30 * r, -.050), (.35 * r, -.030), (.80 * r, -.026), (r, -.045), (.93 * r, -.030), (r, -.012), (.9 * r, 0)], 32)
    if b.near:
        P = belt([((y, z0 + z), r) for (y, z), r in wheels])
        b.add(tube("BELT", "black", [(x + .072, y, z) for y, z in P], .011, v.pick(6, 4, 4), closed=True, flat=.5))
    b.drum("AIR FILTER", "black", (x + .16, -.62, z1 - .17), "y", .115, .40, 32)
    for y in (-.79, -.45):
        b.disc("AIR FILTER CLIP", "galv", (x + .16, y, z1 - .17), "y", [(.115, -.012), (.121, -.012), (.121, .012), (.115, .012)], 32)
    b.hose("INTAKE PIPE", "black", [(x + .16, -.42, z1 - .17), (x + .15, -.30, z1 - .15), (x + .17, -.18, z1 - .12), (x + .24, -.10, z1 - .13)], .045, 8)
    if b.h > .75:
        b.box("INTAKE ELBOW", "castiron", (x + .19, -.151, z1 - .182), (x + .295, -.049, z1 - .085), .021)
        b.drum("INLET", "black", (x + .24, -.10, (z1 - .17 + z0 + .49) / 2), "z", .046, b.h - .66)
        for h in (z1 - .195, z0 + .52):
            b.drum("INLET BAND", "galv", (x + .24, -.10, h), "z", .049, .016)
    fan(b, (x + .03, .60, z0 + .28), .215)
    b.hose("HOSE", "black", [(x + .10, .40, z0 + .45), (x + .06, .30, z0 + .50), (x + .09, .20, z0 + .44), (x + .14, .13, z0 + .40)], .026, 8)
    b.hose("HOSE", "black", [(x + .10, .40, z0 + .09), (x + .06, .30, z0 + .06), (x + .10, .20, z0 + .10), (x + .14, .15, z0 + .14)], .026, 8)
    b.disc("COOLANT BOTTLE", "white_lamp", (x + .13, .32, z1 - .22), "z", [(0, 0), (.070, .004), (.078, .02), (.078, .12), (.050, .16), (.024, .165), (0, .165)], 28)
    b.disc("COOLANT CAP", "blue_cap", (x + .13, .32, z1 - .055), "z", [(.032, 0), (.032, .024), (0, .026)], 20)
    b.disc("OIL CAP", "sign_yellow", (x + .19, -.22, z0 + .50), "z", [(.030, 0), (.030, .018), (0, .020)], 20)
    b.disc("OIL FILTER", "white_lamp", (x + .09, -.44, z0 + .17), "z", [(0, -.10), (.045, -.095), (.048, -.08), (.048, .08), (0, .085)], 24)
    if v.power == "hybrid":
        b.box("POWER BOX", "alu", (x + .04, -.86, z0 + .06), (x + .28, -.58, z0 + .27), .012)
        for k in range(2):
            b.hose("HIGH VOLTAGE CABLE", "cable_orange", [(x + .06, -.60 + .0 * k, z0 + .14 + .06 * k), (x + .04, -.52, z0 + .10 + .07 * k), (x + .10, -.44, z0 + .06 + .05 * k), (x + .16, -.37, z0 + .12)], .0135)


def belt(wheels, n=10):
    """A belt round pulleys ((y, z), r): the outer line of all of them."""
    from ..bus_kit import circle, cross, m3
    c = m3.CrossSection.batch_hull([cross(circle(*at, r, 6 * n)) for at, r in wheels])
    return np.asarray(c.simplify(.0008).to_polygons()[0], float)


def fan(b, at, r):
    """A fan in its ring before a cooler, seen from the rear."""
    x, y, z = at
    b.box("COOLER", "dark", (x + .075, y - r - .03, z - r - .03), (x + .13, y + r + .03, z + r + .03), .004)
    if b.v.close:
        for k in range(13):
            q = z - r + 2 * r * k / 12
            b.box("COOLER TUBE", "alu", (x + .071, y - r - .02, q - .003), (x + .077, y + r + .02, q + .003), 0)
    b.disc("FAN RING", "black", (x, y, z), "x", [(r - .010, .070), (r - .010, 0), (r, -.004), (r + .012, 0), (r + .012, .070)], 40)
    b.disc("FAN HUB", "black", (x + .035, y, z), "x", [(0, -.030), (.24 * r, -.028), (.30 * r, -.012), (.30 * r, .03)], 24)
    n = b.v.pick(9, 7, 0)
    for k in range(n):
        a = 2 * math.pi * k / n
        p = rbox("FAN BLADE", "black", (.006, r * .34, r * .64), (0, 0, r * .60), .002, 1 if b.v.close else 0)
        c, s = math.cos(.55), math.sin(.55)
        p = p.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]))
        c, s = math.cos(a), math.sin(a)
        b.add(p.moved(np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]]), (x + .035, y, z)))


# --------------------------------------------------------------------------------------------- behind the flaps along the sill: open towards +y
def sill_room(v):
    """In turn: air tanks, the 24 V batteries, pump and pipes of the heating."""
    b = Room(v)
    b.add(*nook("SILL ROOM", "room_grey", v.room, "+y", "interior"))
    L, m = b.x1 - b.x0, (b.x0 + b.x1) / 2
    y, z = b.y1 - .105, b.z0 + .115
    if v.nth % 3 == 0:                                                 # two tanks for the air, one behind the other, with their straps and cock
        r = min(.088, (b.y1 - b.y0) / 2 - .01, b.h / 2 - .02)
        if v.full and v.low:
            # Sit above the saloon floor and behind the wheel-box return.
            r, y = .055, b.y1 - .073
            L, m = (L - .78, m + .11) if L > 1.45 else (L - .27, m - .135)
        long = min(L / 2 - .07, .62)
        for k in (-1, 1):
            c = (m + k * (long / 2 + .02), y, b.z0 + r + (.088 if v.full and v.low else .035))
            b.drum("AIR TANK", "galv", c, "x", r, long, 32, .35)
            for q in (-.3, .3) if b.near else ():
                b.disc("TANK STRAP", "black", (c[0] + q * long, *c[1:]), "x", [(r, -.014), (r + .004, -.014), (r + .004, .014), (r, .014)], 32)
            b.hose("AIR PIPE", "black", [(c[0] + k * long * .40, y, c[2] + r - .003), (c[0] + k * long * .38, y + .02, c[2] + r + .05), (m + k * .16, y + .03, b.z1 - .074), (m + k * .044, y + .03, b.z1 - .055)], .006, 0)
        b.box("AIR VALVE", "alu", (m - .05, y - .01, b.z1 - .085), (m + .05, y + .06, b.z1 - .030))
    elif v.nth % 3 == 1:                                               # two batteries on their tray
        w = min(.56, L / 2 - .01)
        u, h = w / 2 - .005, w / 2 - .025                              # a battery's middle, half its length
        b.box("BATTERY TRAY", "chassis", (m - w, b.y0 + .01, b.z0 + .015), (m + w, b.y1 - .02, b.z0 + .040))
        for k in (-1, 1):
            x0 = m + k * u
            b.box("STARTER BATTERY", "black", (x0 - h, b.y0 + .02, b.z0 + .042), (x0 + h, b.y1 - .035, b.z0 + .245), .010)
            b.box("BATTERY LID", "grey", (x0 - h + .005, b.y0 + .025, b.z0 + .240), (x0 + h - .005, b.y1 - .040, b.z0 + .262), .006)
            for q, mat in ((-1, "cap_red"), (1, "black")):
                b.disc("BATTERY POLE", mat, (x0 + q * (h - .065), y + .03, b.z0 + .260), "z", [(.024, 0), (.024, .028), (.018, .034), (0, .034)], 18)
        for q, mat in ((-u - h + .065, "cable_red"), (u + h - .065, "black")):
            b.hose("BATTERY CABLE", mat, [(m + q, y + .03, b.z0 + .285), (m + q * .94, y + .04, b.z0 + .325), (m + q * .6, y + .01, b.z0 + .335), (m + q * .5, y - .06, b.z0 + .30)], .009, 6)
        b.hose("BATTERY CABLE", "black", [(m - u + h - .065, y + .03, b.z0 + .285), (m - .05, y + .035, b.z0 + .318), (m + .05, y + .035, b.z0 + .318), (m + u - h + .065, y + .03, b.z0 + .285)], .009, 6)
    else:                                                              # the heating: its box, the pump, pipes that run on
        b.box("HEATER", "alu", (m - .34, b.y0 + .01, b.z0 + .03), (m + .10, b.y1 - .05, b.z0 + .250), .014)
        b.drum("PUMP", "black", (m + .28, y, z), "x", .055, .17, 24)
        b.disc("PUMP HEAD", "castiron", (m + .385, y, z), "x", [(.060, 0), (.066, .01), (.066, .04), (.03, .055), (0, .055)], 24)
        for q, mat in ((.0, "cable_red"), (.06, "cable_blue")):
            b.hose("HEATING PIPE", mat, [(m - L / 2 + .02, y + .02, b.z1 - .055 - q * .8), (m - .1, y + .02, b.z1 - .055 - q * .8), (m + .2, y + .02, b.z1 - .055 - q * .8), (m + L / 2 - .02, y + .02, b.z1 - .055 - q * .8)], .015, 0)
        b.hose("HOSE", "black", [(m + .09, y, z + .02), (m + .13, y + .02, z + .03), (m + .19, y, z)], .020, 5)
    return b.done()


# --------------------------------------------------------------------------------------------- the hold under a coach's floor: open towards +y
CASES = ("case_red", "case_blue", "case_green", "case_grey", "case_black", "case_yellow")


def luggage_room(v):
    """Suitcases and bags in rows, another order behind every flap; one in three is half empty."""
    b = Room(v)
    b.add(*nook("LUGGAGE ROOM", "room_grey", v.room, "+y", "dark"))
    if v.full and v.berth:
        from ..bus_inside._service import berth
        berth(b)
        return b.done()
    rnd = np.random.default_rng(23 + int(v.nth))
    if b.near:                                                         # ribs on the floor, a lamp under the ceiling
        for k in range(v.pick(5, 3, 0)):
            y = b.y0 + .12 + (b.w - .2) * k / (v.pick(5, 3, 2) - 1)
            b.box("HOLD RIB", "alu", (b.x0 + .02, y - .015, b.z0 + .002), (b.x1 - .02, y + .015, b.z0 + .012), 0)
        b.box("HOLD LAMP", "white_lamp", ((b.x0 + b.x1) / 2 - .12, b.y1 - .16, b.z1 - .022), ((b.x0 + b.x1) / 2 + .12, b.y1 - .11, b.z1 - .004), .004)
    x, end = b.x0 + .03, b.x1 - .03
    if int(v.nth) % 3 == 2:
        end = x + (end - x) * .55
    while True:                                                        # upright cases with their narrow side out, soft bags between
        soft = rnd.random() < .22
        w = float(rnd.uniform(.26, .34) if not soft else rnd.uniform(.34, .46))
        h = min(float(rnd.uniform(.58, .76) if not soft else rnd.uniform(.28, .36)), b.h - .05)
        if x + w > end:
            break
        d, y1 = float(rnd.uniform(.44, .52)), b.y1 - .03 - float(rnd.uniform(0, .07))
        mat = CASES[int(rnd.integers(len(CASES)))]
        z = b.z0 + .014
        b.box("BAG" if soft else "SUITCASE", mat, (x + .008, y1 - d, z + (0 if soft else .035)), (x + w - .008, y1, z + h), .07 if soft else .030)
        m = x + w / 2
        if soft and b.near:
            b.hose("BAG STRAP", "black", [(m - .09, y1 - .10, z + h - .010), (m - .06, y1 - .12, z + h + .060), (m + .06, y1 - .12, z + h + .060), (m + .09, y1 - .10, z + h - .010)], .009)
        elif b.near:                                                   # wheels, ribs, a handle on its narrow side
            for q in (-1, 1):
                b.box("CASE WHEEL", "black", (m + q * w * .30 - .014, y1 - .07, z), (m + q * w * .30 + .014, y1 - .02, z + .045), .006 if v.close else 0)
            for k in range(3 if v.close else 0):
                q = x + w * (.28 + .22 * k)
                b.box("SUITCASE", mat, (q - .012, y1 - .02, z + .10), (q + .012, y1 + .006, z + h - .07), .004)
            b.box("CASE HANDLE", "black", (m - .012, y1 + .004, z + h * .52), (m + .012, y1 + .026, z + h * .52 + .15), .006 if v.close else 0)
        if h < b.h * .52 and rnd.random() < .7:                        # another one lies on top
            b.box("BAG", CASES[int(rnd.integers(len(CASES)))], (x + .02, y1 - d + .02, z + h), (x + w - .02, y1 - .03, min(z + h + .26, b.z1 - .03)), .06)
        x += w + .006
    return b.done()


# --------------------------------------------------------------------------------------------- the lid where it is filled: open towards +y
def filler_room(v):
    b = Room(v)
    b.add(*nook("FILLER ROOM", "bumper_black", v.room, "+y"))
    m, y, z = (b.x0 + b.x1) / 2, b.y0, (b.z0 + b.z1) / 2
    if v.power == "battery":                                           # a socket with round holes above and two large ones below
        from ..bus_kit import circle, cross, rounded
        from ..kit import SIDE, prism
        from ..van_kit import solid
        face = cross(rounded([(-.040, -.075), (.040, -.075), (.046, .015), (.046, .055), (.0, .068), (-.046, .055), (-.046, .015)], .02, v.pick(6, 3, 1)))
        holes = [(0, .040, .0055), (-.016, .026, .0065), (.016, .026, .0065), (-.022, .008, .0065), (.022, .008, .0065), (-.010, -.006, .0045), (.010, -.006, .0045), (-.020, -.046, .0135), (.020, -.046, .0135)]
        rim = face.offset(.012)
        b.add(solid("CHARGING SOCKET", "black", prism(rim - face, SIDE, y + .020, y + .062).translate((m, 0, z)), 40))
        cut = face
        for hx, hz, r in holes if b.near else ():
            cut = cut - cross([(hx + r * math.cos(a), hz + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, v.pick(16, 8, 5), endpoint=False)])
        b.add(solid("CHARGING SOCKET", "black", prism(cut, SIDE, y + .018, y + .050).translate((m, 0, z)), 40))
        b.add(solid("CHARGING SOCKET PIN", "brass", prism(face.offset(-.004), SIDE, y + .010, y + .024).translate((m, 0, z)), 40))
        b.add(rbox("CHARGING LIGHT", "mark_green", (.10, .004, .008), (m, y + .004, b.z1 - .022), .002, 1))
    elif v.power in ("gas", "hydrogen"):                               # two nozzles with their caps
        for q in (-.07, .07):
            b.disc("NOZZLE", "brass", (m + q, y, z), "y", [(.030, .0), (.030, .020), (.018, .024), (.018, .055), (.010, .058), (.010, .030), (0, .030)], 24)
        b.disc("GAUGE", "white_lamp", (m, y + .002, z + .065), "y", [(.026, 0), (.026, .016), (0, .016)], 24)
    else:                                                              # diesel with its black cap, the blue one for AdBlue
        for q, r, mat in ((.055, .055, "black"), (-.085, .034, "blue_cap")):
            b.disc("FILLER NECK", "steel", (m + q, y, z), "y", [(r + .012, 0), (r + .012, .012), (r, .014)], 32)
            b.disc("FILLER CAP", mat, (m + q, y + .010, z), "y", [(r, 0), (r, .032), (r - .006, .040), (0, .042)], 32)
            b.box("FILLER GRIP", mat, (m + q - r * .85, y + .048, z - .009), (m + q + r * .85, y + .064, z + .009), .005)
    return b.done()


# --------------------------------------------------------------------------------------------- behind the front flap: open towards +x
def front_room(v):
    b = Room(v)
    b.add(*nook("FRONT ROOM", "room_grey", v.room, "+x"))
    x, z0, z1 = b.x1 - .06, b.z0, b.z1
    b.box("WASHER BOTTLE", "white_lamp", (x - .13, .24, z0 + .02), (x, .50, z0 + .22), .03)
    b.disc("WASHER CAP", "blue_cap", (x - .065, .43, z0 + .215), "z", [(.030, 0), (.030, .038), (.024, .044), (0, .044)], 20)
    b.box("FUSE BOX", "black", (x - .10, -.02, z0 + .05), (x - .01, .18, z0 + .22), .010)
    for k in range(6 if v.close else 0):
        b.box("FUSE BOX CLIP", "grey", (x - .012, .0 + .028 * k, z0 + .19), (x - .004, .016 + .028 * k, z0 + .21), .001)
    for k, r in enumerate((.060, .052)):                               # two horns
        b.disc("HORN", "black", (x - .05, -.20 - .15 * k, z0 + .12), "x", [(0, -.045), (.5 * r, -.040), (r, -.022), (r, 0), (.9 * r, .012), (.45 * r, .018), (.35 * r, .010), (0, .010)], 28)
    b.drum("WIPER MOTOR", "castiron", (x - .06, -.10, z1 - .055), "y", .036, .15, 20)
    b.box("WIPER LINK", "galv", (x - .035, -.52, z1 - .064), (x - .025, .46, z1 - .044), .002)
    b.hose("CABLE LOOM", "black", [(x - .08, -.56, z0 + .06), (x - .05, -.42, z0 + .035), (x - .04, -.10, z0 + .028), (x - .05, .04, z0 + .034), (x - .055, .10, z0 + .06)], .014, 3)
    b.hose("HOSE", "black", [(x - .06, .30, z0 + .215), (x - .05, .28, z0 + .27), (x - .04, .10, z1 - .10), (x - .05, -.02, z1 - .09)], .006, 6)
    return b.done()


# --------------------------------------------------------------------------------------------- on the roof, under a cover or without: open towards +z
def pack_room(v):
    """Batteries for driving, one box after another across the roof."""
    b = Room(v)
    n = max(1, int(round(v.nth or 1)))
    long = (b.x1 - b.x0) / n
    for y in (-.62, .62):
        b.box("PACK RAIL", "alu", (b.x0 + .02, y - .03, b.z0), (b.x1 - .02, y + .03, b.z0 + .03), .003)
    for k in range(n):
        x0, x1 = b.x0 + long * k + .035, b.x0 + long * (k + 1) - .035
        b.box("BATTERY PACK", "alu", (x0, b.y0 + .10, b.z0 + .03), (x1, b.y1 - .03, b.z1 - .02), .014)
        for q in range(5 if v.close else 0):                           # ribs pressed into its lid
            y = b.y0 + .30 + (b.y1 - b.y0 - .55) * q / 4
            b.box("PACK RIB", "alu", (x0 + .06, y - .035, b.z1 - .022), (x1 - .06, y + .035, b.z1 - .014), .003)
        b.box("PACK PLUG", "cable_orange", (x0 + .10, b.y0 + .055, b.z0 + .075), (x0 + .20, b.y0 + .102, b.z0 + .135), .006)
        b.box("PACK PLUG", "cable_orange", (x1 - .20, b.y0 + .055, b.z0 + .075), (x1 - .10, b.y0 + .102, b.z0 + .135), .006)
        if v.close:
            b.box("SIGN PLATE", "sign_yellow", (x0 + .08, b.y1 - .26, b.z1 - .0205), (x0 + .17, b.y1 - .17, b.z1 - .0185), 0)
        if k:                                                          # its cable to the one before it
            b.hose("HIGH VOLTAGE CABLE", "cable_orange", [(x0 + .15, b.y0 + .055, b.z0 + .105), (x0 + .10, b.y0 + .030, b.z0 + .10), (x0 - .13, b.y0 + .030, b.z0 + .10), (x0 - .22, b.y0 + .055, b.z0 + .105)], .012, 5)
    b.hose("COOLANT PIPE", "black", [(b.x0 + .05, b.y0 + .075, b.z0 + .035), (b.x1 - .05, b.y0 + .075, b.z0 + .035)], .014, 0)
    return b.done()


def cooler_room(v):
    """The air conditioning: two fans that blow up, the coils at the sides, compressor and pipes between."""
    b = Room(v)
    L, m = b.x1 - b.x0, (b.x0 + b.x1) / 2
    b.box("COOLER TRAY", "alu", (b.x0 + .03, b.y0 + .04, b.z0), (b.x1 - .03, b.y1 - .04, b.z0 + .02), .003)
    for s in (-1, 1):                                                  # the coils
        y = s * (b.y1 - .14)
        b.box("COOLER COIL", "alu", (b.x0 + .08, y - .055, b.z0 + .02), (b.x1 - .08, y + .055, b.z1 - .025), .003)
        for k in range(int(L / .05) if v.close else 0):
            x = b.x0 + .10 + .05 * k
            if x < b.x1 - .10:
                b.box("COOLER FIN", "dark", (x - .003, y - .057, b.z0 + .03), (x + .003, y + .057, b.z1 - .0235), 0)
    for q in (-.28, .28):
        c, r = (m + q * L, 0.0, b.z0 + .03), min(.24, L * .17)
        b.disc("FAN RING", "black", c, "z", [(r + .02, 0), (r + .02, b.h - .06), (r + .010, b.h - .050), (r, b.h - .06), (r, 0)], 40)
        b.disc("FAN HUB", "black", c, "z", [(.28 * r, 0), (.28 * r, .080), (.20 * r, .092), (0, .094)], 24)
        for k in range(v.pick(7, 5, 0)):
            a = 2 * math.pi * k / v.pick(7, 5, 1)
            p = rbox("FAN BLADE", "black", (r * .68, r * .36, .006), (r * .62, 0, 0), .002, 0)
            s, co = math.sin(.42), math.cos(.42)
            p = p.moved(np.array([[1.0, 0, 0], [0, co, -s], [0, s, co]]))
            s, co = math.sin(a), math.cos(a)
            b.add(p.moved(np.array([[co, -s, 0], [s, co, 0], [0, 0, 1.0]]), (c[0], c[1], c[2] + .045)))
    b.drum("COMPRESSOR", "castiron", (m, -.10, b.z0 + .085), "y", .062, .30, 24)
    b.hose("COPPER PIPE", "copper", [(m, .05, b.z0 + .09), (m + .01, .20, b.z0 + .10), (m + .05, .34, b.z0 + .07), (m + .05, b.y1 - .20, b.z0 + .07)], .011, 6)
    b.hose("COPPER PIPE", "copper", [(m, -.25, b.z0 + .09), (m - .01, -.36, b.z0 + .10), (m - .05, -.46, b.z0 + .07), (m - .05, b.y0 + .20, b.z0 + .07)], .011, 6)
    return b.done()


def bottle_room(v):
    """Five long bottles side by side in their straps, a valve and a pipe at one end."""
    b = Room(v)
    gas = v.power == "gas"
    name, mat, n = ("GAS BOTTLE", "white_lamp", 5) if gas else ("HYDROGEN BOTTLE", "black", 5)
    L, r = b.x1 - b.x0, min((b.y1 - b.y0) / n / 2 - .018, b.h / 2 - .015)
    for q in (.22, .78):                                               # two saddles under them
        x = b.x0 + L * q
        b.box("BOTTLE SADDLE", "alu", (x - .05, b.y0 + .01, b.z0), (x + .05, b.y1 - .01, b.z0 + .05), .003)
    for k in range(n):
        y, z = b.y0 + (b.y1 - b.y0) * (k + .5) / n, b.z0 + .02 + r
        if not b.near:
            b.box(name, mat, (b.x0 + .06, y - r, z - r), (b.x1 - .06, y + r, z + r))
            continue
        h = L / 2 - .10
        b.disc(name, mat, ((b.x0 + b.x1) / 2, y, z), "x", [(0, -h), (.25 * r, -h), (.72 * r, -h + .30 * r), (r, -h + .80 * r), (r, h - .80 * r), (.72 * r, h - .30 * r), (.25 * r, h), (0, h)], 28)
        b.disc("BOTTLE VALVE", "brass", (b.x1 - .085, y, z), "x", [(0, .045), (.022, .045), (.022, 0), (.034, 0), (.034, -.03), (0, -.03)], 14)
        b.disc("PIPE UNION", "brass", (b.x1 - .048, y, z), "y", [(0, -.034), (.014, -.034), (.014, .034), (0, .034)], 6)
        for q in (.22, .78):
            b.disc("BOTTLE STRAP", "steel" if gas else "alu", (b.x0 + L * q, y, z), "x", [(r, -.022), (r + .005, -.022), (r + .005, .022), (r, .022)], 28)
    if b.near:
        b.hose("GAS PIPE", "copper" if gas else "steel", [(b.x1 - .048, b.y0 + (b.y1 - b.y0) * q / n, b.z0 + .02 + r) for q in (.5, n - .5)], .008, 0)
    return b.done()


ASKS = ("room", "nth", "power")
MODULES = tuple(Shape(i, label, make, asks=ASKS) for i, label, make in (
    ("motor_room", "Motor room", motor_room), ("sill_room", "Behind a flap along the sill", sill_room), ("filler_room", "Socket or filler", filler_room), ("luggage_room", "The luggage hold", luggage_room), ("front_room", "Behind the front flap", front_room),
    ("pack_room", "Batteries on the roof", pack_room), ("cooler_room", "Air conditioning", cooler_room), ("bottle_room", "Bottles on the roof", bottle_room)))
