"""A line of axles without its wheels; one wheel, one mudguard, one flap (task 0884a; piece by piece 0884d). x = 0 the middle of the axle, z = 0 the
road; a wheel: its own middle.

An air-sprung axle, front to rear: a bracket under the beam, in it the pin the arm turns on; the arm over (or under) the axle tube, held by two
U-bolts; the bellow on its rear end; a damper from arm to bracket. Large wheels have discs with a calliper before the axle, small ones drums with a
cam. What steers has a king pin at each end and a rod before the axle.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from .. import trailer_parts as TP
from ..chassis import _steel as S
from ..chassis import wheel as W
from ..kit import circle, manifold, rounded, tube
from ..trailer_frame import Axle, Shape
from . import _under as U
from ._kit import SIDE, Bench, bar, cross, plate, prism, rbox, revolve, solid

X = U.X
DISC = .255                                                            # rims smaller than this have drums


# --------------------------------------------------------------------------------------------- the axles
def beam(v):
    """A tube on two trailing arms with air bags."""
    s = Bench(v)
    c, z = s.close, v.tyre_r - .012
    s.tube("AXLE", "castiron", [(0, -v.track + .1, z), (0, v.track - .1, z)], .0635, 20 if c else 10 if v.near else 6)
    if not v.near:
        return s.ready()
    low, mat = v.hang, s.frame
    edge = (v.inner if v.twin else v.track) - v.tyre_w / 2            # the tyres' inner side
    y = max(.28, min(v.girder, edge - (.15 if v.steered else .12)))
    zp = min(low - .095, z + .16)                                     # the arm's pin
    over = low - z > .235                                             # does the arm pass over the axle or under it
    za = z + (.0635 + .040) * (1 if over else -1)
    seat = max(min(z + (.02 if over else -.10), low - .17), low - .34)
    # the arm: from the pin over the axle to the bellow's seat
    way = [(-.50, zp), (-.42, zp), (-.20, (zp + za) / 2 + (.02 if over else -.02)), (-.09, za), (.10, za), (.26, seat - .035), (.50, seat - .035)]
    sec = [(-.036, -.022), (-.028, -.032), (.028, -.032), (.036, -.022), (.036, .022), (.028, .032), (-.028, .032), (-.036, .022)] if c else [(-.036, -.032), (.036, -.032), (.036, .032), (-.036, .032)]
    s.add(bar("TRAILING ARM", "castiron", [X(d, y, q) for d, q in way], sec, (0, 0, 1.0)), both=True)
    s.add(S.turned("ARM EYE", "castiron", [(0, 0), (.044, 0), (.048, .004), (.048, .076), (.044, .08), (0, .08)], X(-.50, y - .04, zp), X(-.50, 9, zp), 16 if c else 8), both=True)
    s.box("AXLE SEAT", "castiron", (-.085, .085), (y - .055, y + .055), sorted((z + (.05 if over else -.05), za)), .010, both=True)
    s.box("AXLE SEAT", "castiron", (-.085, .085), (y - .055, y + .055), sorted((z - (.088 if over else -.088), z - (.062 if over else -.062))), .006, both=True)
    ends = (z - .115, za + .052) if over else (za - .062, z + .082)
    s.add([p for p in S.u_bolts(0, y, *ends, .118, .105, .010, close=c)], both=True)
    hanger(s, v, y, low, zp, mat)
    if not v.many or c:
        bellow(s, v, y, edge, seat, low, mat)
        s.add(S.damper(X(.045, y - .082, za + (.0 if over else .06)), X(-.36, y - .082, max(zp + .03, low - .05)), .029, n=12 if c else 6, close=c), both=True)
        if c:
            s.tube("DAMPER PIN", "steel", [(.045, y - .11, za + (0 if over else .06)), (.045, y - .01, za + (0 if over else .06))], .011, 8, both=True)
            s.tube("DAMPER PIN", "steel", [(-.36, y - .11, max(zp + .03, low - .05)), (-.36, y - .01, max(zp + .03, low - .05))], .011, 8, both=True)
    (disc_brake if v.rim_r > DISC else drum_brake)(s, v, z, y, low, edge, c)
    if v.steered:
        steering(s, v, z, edge, c)
    if v.lifted:
        lift(s, y, low, zp, z, c, mat)
    return s.ready()


def hanger(s, v, y, low, zp, mat):
    """The bracket under the beam: two cheeks, a front plate, a foot plate, the pin through all; a channel to the other side's one."""
    c = s.close
    o = [(-.64, low), (-.37, low), (-.375, low - .03), (-.440, zp - .045), (-.475, zp - .062), (-.525, zp - .062), (-.560, zp - .045), (-.625, low - .03)]
    if c:
        for q in (y - .060, y + .050):
            s.side_plate("AXLE HANGER", mat, o, (q, q + .010), holes=[circle(-.50, low - .035, .020, 10)] if low - zp > .13 else ())
        s.box("AXLE HANGER", mat, (-.622, -.612), (y - .050, y + .050), (max(zp - .01, low - .16), low), .002, both=True)
    else:
        s.side_plate("AXLE HANGER", mat, [o[0], o[1], o[3], o[4], o[5], o[6]], (y - .060, y + .060))
    out = v.girder + .075 if v.girder > y + .02 else y + .075
    s.box("HANGER FOOT", mat, (-.66, -.35), (min(y - .075, v.girder - .075), max(out, y + .075)), (low - .010, low + .002), .002, both=True)
    s.add(S.turned("HANGER PIN", "steel", [(0, 0), (.034, 0), (.034, .020), (.020, .024), (.020, .136), (.032, .140), (.032, .164), (0, .164)] if c else [(0, 0), (.032, 0), (.032, .164), (0, .164)], X(-.50, y - .082, zp), X(-.50, 9, zp), 6 if not c else 12), both=True)
    if low - zp > .085 and v.girder < .70:                                          # (a very low one has no room for it, nor one with a well for coils between beams set wide)
        h = min(.085, low - zp - .03)
        s.add(bar("HANGER TIE", mat, [X(-.50, y - .06, low - .012 - h / 2), X(-.50, -y + .06, low - .012 - h / 2)], [(-h / 2, -.035), (-h / 2 + .007, -.035), (-h / 2 + .007, .028), (h / 2 - .007, .028), (h / 2 - .007, -.035), (h / 2, -.035), (h / 2, .035), (-h / 2, .035)], (0, 0, 1.0)))


def bellow(s, v, y, edge, seat, low, mat):
    c = s.close
    r = min(.150, (edge - .02) / 2)
    yb = min(y - .025, edge - r - .025)
    top = min(low - .012, seat + .31)
    s.box("SPRING SEAT", mat, (.285, .505), (yb - .075, max(yb + .075, y + .034)), (seat - .010, seat), .003, both=True)
    s.add(S.bellows(seat, top, X(.395, yb, 0), r, 24 if c else 8, c), both=True)
    if top < low - .03:                                               # high under the bed: a stool between
        s.box("SPRING STOOL", mat, (.31, .48), (yb - .075, yb + .075), (top + .010, low - .010), .006, both=True)
    s.box("SPRING PLATE", mat, (.275, .515), (min(yb - .10, v.girder - .06), max(yb + .10, v.girder + .06) if abs(yb - v.girder) < .25 else yb + .10), (low - .012, low + .002), .002, both=True)
    if v.full:
        # Side port below the spring plate, connected to the axle relay.
        zf = top - .041
        s.tube("AIR FITTING", "steel", [(.36, yb - r + .02, zf), (.36, yb - r - .022, zf)], .012, 10, both=True)
        s.box("AXLE RELAY", "castiron", (-.14, -.06), (.266, .405), (low - .105, low - .045), .004, both=True)
        s.box("RELAY BRACKET", mat, (-.14, -.06), (.397, v.girder + .018), (low - .086, low - .066), .003, both=True)
        U.hose(s, "AIR HOSE", "black", [(.36, yb - r - .02, zf), (.27, yb - r - .060, zf - .01),
               (.12, .287, low - .09), (-.065, .29, low - .068)], .0055, both=True)
    elif c:
        s.add(S.turned("AIR FITTING", "steel", [(0, 0), (.011, 0), (.011, .018), (0, .018)], X(.31, yb - .06, top - .001), X(.31, yb - .06, 9), 8), both=True)
        U.hose(s, "AIR HOSE", "black", [(.31, yb - .06, top + .012), (.24, yb - .13, top + .0), (.10, y - .16, low - .030), (-.10, y - .15, low - .012)], .0055, both=True)


def disc_brake(s, v, z, y, low, edge, c):
    """The calliper grips the disc before the axle; its cylinder points inwards under the arm. (The disc itself turns with the wheel.)"""
    m = v.track - .155 if not v.twin else v.track - .160
    n, deep = 18 if c else 8, v.rim_r * .74
    kp = .105 if v.steered else 0.0
    s.add(S.turned("HUB CARRIER", "castiron", [(0, 0), (.078, 0), (.090, .02), (.078, .07), (.078, .14), (0, .14)], X(0, m - .165, z), X(0, 9, z), n), both=True)
    f = lambda q: -(deep - q)                                          # noqa: E731
    o = [(f(-.03), z - .105), (f(-.045), z - .06), (f(-.045), z + .06), (f(-.03), z + .105), (f(.06), z + .085), (f(.06), z - .085)]
    s.side_plate("BRAKE CALIPER", "castiron", rounded(o, .018, 3 if c else 1), (m - .085, m + .038), bevel=.006 if c else 0)
    s.side_plate("BRAKE CALIPER", "castiron", rounded([(f(-.005), z - .070), (f(-.005), z + .070), (f(.115), z + .055), (f(.115), z - .055)], .015, 3 if c else 1), (m - .125, m - .062), bevel=.005 if c else 0)
    s.side_plate("CALIPER CARRIER", "castiron", [(f(.05), z - .115), (f(.02), z + .115), (-.02, z + .085), (-.02, z - .085)], (m - .066, m - .046))
    at = (max(f(.028), .112 - v.rim_r), m - .122, z - .012)           # (it stays clear of the rim round it)
    s.add(S.brake_cylinder(X(*at), (0, -1, 0), True, "body", c, n, .86), both=True)
    if c:
        for q in (-.06, 0.0, .06):
            s.box("BRAKE CALIPER RIB", "castiron", (f(-.052), f(.02)), (m - .078, m + .030), (z + q - .006, z + q + .006), 0, 0, both=True)
        U.bolts(s, "CALIPER BOLT", [(f(.010), m - .125, z + q) for q in (-.052, .052)] + [(-.045, m - .066, z + q) for q in (-.06, .06)], (0, -1, 0), .024, .014, both=True)
        s.tube("CALIPER PIN", "steel", [(f(.075), m - .135, z + .040), (f(.075), m - .055, z + .040)], .013, 8, both=True)
        a = (at[0] - .075, at[1] - .13, z + .02)
        for q in (0, 1):                                              # the hoses hang in a bow: the wheel goes up and down
            U.hose(s, "BRAKE HOSE", "black", [(a[0], a[1] - .09 * q, a[2]), (a[0] - .07, a[1] - .09 * q - .02, a[2] - .045), (a[0] - .13, .36 - .03 * q, z + .02), (-.44, .28 - .03 * q, low - .10), (-.43, .26 - .03 * q, low - .03)], .0065, both=True)
        if v.full:
            s.box("ABS SOCKET", "black", (.023, .076), (.228, .276), (low - .085, low - .041), .003, both=True)
            s.box("SOCKET CARRIER", "steel", (-.084, .075), (.273, .295), (low - .082, low - .070), .002, both=True)
        U.hose(s, "SENSOR CABLE", "black", [(-.05, m - .08, z + .09), (-.02, m - .20, z + .085), (.04, y - .20, z + .078), (.05, .24, low - .06)], .004, 5, both=True)
    del kp


def drum_brake(s, v, z, y, low, edge, c):
    """The cam shaft into the drum, its lever, the cylinder that pulls it, on a bracket on the axle."""
    n, yl = 16 if c else 8, max(.16, min(y - .16, edge - .34))
    zc = z - .035
    s.add(S.turned("BRAKE BACK PLATE", "castiron", [(.064, 0), (.10, 0), (.10, .012), (v.rim_r * .80, .016), (v.rim_r * .80, .024), (.064, .024)], X(0, edge - .01, z), X(0, 9, z), 24 if c else 12), both=True)
    s.tube("BRAKE CAM", "steel", [(.105, yl - .03, zc), (.105, edge + .01, zc)], .018, 10 if c else 5, both=True)
    s.side_plate("BRAKE LEVER", "castiron", rounded([(.075, zc - .03), (.135, zc - .03), (.128, zc + .13), (.090, zc + .13)], .020, 3 if c else 1), (yl - .012, yl + .012), bevel=.003 if c else 0)
    s.add(S.brake_cylinder(X(-.075, yl, zc + .118), (1, 0, 0), True, "body", c, n, .80), both=True)
    s.tube("BRAKE PUSH ROD", "steel", [(-.08, yl, zc + .118), (.105, yl, zc + .118)], .010, 8 if c else 5, both=True)
    s.side_plate("CYLINDER BRACKET", "castiron", [(-.09, zc + .02), (-.075, zc + .20), (-.066, zc + .20), (-.050, zc + .02)], (yl - .055, yl + .055))
    if c:
        s.box("CAM BEARING", "castiron", (.045, .135), (edge - .09, edge - .05), (zc - .032, zc + .032), .008, both=True)
        for q in (0, 1):
            U.hose(s, "BRAKE HOSE", "black", [(-.13 - .10 * q, yl, zc + .19), (-.15 - .10 * q, yl - .02, zc + .24), (-.30, yl - .06, min(low - .05, zc + .26)), (-.42, yl - .05, low - .02)], .0065, both=True)


def steering(s, v, z, edge, c):
    """King pins at the axle's ends, an arm on each, the rod between them before the axle; what turns them depends on how it steers."""
    k = edge - .070
    n, zr, dr = 16 if c else 8, z - .110, -.31
    s.add(S.turned("KING PIN EYE", "castiron", [(0, 0), (.050, 0), (.056, .006), (.056, .196), (.050, .202), (0, .202)], X(0, k, z - .101), X(0, k, 9), n), both=True)
    if v.full and v.twin and v.way == "led":
        from . import _detachable
        _detachable.steering(s, v, k, z)
        return
    s.add(tube("STEERING ARM", "castiron", [X(0, k, z - .095), X(-.14, k - .010, zr + .0), X(dr, k - .035, zr)], [.030, .024, .020], 8 if c else 5), both=True)
    s.tube("TRACK ROD", "steel", [(dr, -k + .035, zr), (dr, k - .035, zr)], .021, 12 if c else 6)
    for q in (1, -1):
        s.add(S.turned("ROD END", "castiron", [(0, 0), (.030, 0), (.034, .010), (.034, .040), (.020, .052), (0, .052)], X(dr, q * (k - .035), zr - .026), X(dr, q * (k - .035), 9), 12 if c else 6))
    if v.way in ("led", "bogie", "lines", "hand"):                    # turned by a ram on the axle, oil in two hoses
        s.box("RAM EYE", "castiron", (-.12, -.04), (-.05, .05), (z - .115, z - .050), .008)
        s.add(S.turned("STEERING RAM", "black", [(0, 0), (.036, 0), (.040, .006), (.040, .27), (.034, .28), (0, .28)], X(-.10, .0, z - .098), X(dr + .03, k - .10, zr), n))
        a, b = np.array(X(-.10, 0, z - .098)), np.array(X(dr + .03, k - .10, zr))
        s.add(tube("STEERING RAM ROD", "chrome", [a + (b - a) * min(.9, .27 / np.linalg.norm(b - a)), b], .018, 10 if c else 6))
        if c:
            for q, m in ((-.02, "black"), (.02, "black")):
                U.hose(s, "OIL HOSE", m, [(-.115, .03 + q, z - .06), (-.17, .0 + q, z - .02), (-.24, -.10 + q, z + .06), (-.44, -.16 + q, v.hang - .05)], .008)
    else:                                                             # follows by itself: a damper keeps it calm, a small cylinder locks it
        s.add(S.damper(X(dr + .005, -k + .16, zr + .050), X(dr + .060, .10, z - .040), .028, n=12 if c else 6, close=c, axis="z"))
        s.box("LOCK CYLINDER", "black", (dr + .10, dr + .20), (.14, .24), (z - .150, z - .050), .02, 2)
        s.box("LOCK BRACKET", "castiron", (dr + .19, -.03), (.16, .22), (z - .085, z - .060), .003)
        s.tube("LOCK ROD", "steel", [(dr, .19, zr), (dr + .11, .19, zr)], .012, 8 if c else 5)


def lift(s, y, low, zp, z, c, mat):
    """A lifting axle: a small bellow before the bracket pushes the arm's nose down, so the axle goes up."""
    s.box("LIFT ARM", mat, (-.74, -.50), (y - .13, y - .085), (zp - .105, zp - .060), .006, both=True)
    s.box("LIFT PLATE", mat, (-.84, -.66), (y - .20, y - .03), (zp - .115, zp - .103), .003, both=True)
    s.add(S.bellows(zp - .103, low - .012, X(-.75, y - .115, 0), .085, 20 if c else 10, c), both=True)


def swing(v):
    """Heavy modules: on each side a turntable under the deck, a bent arm, its ram, a short axle through two wheels."""
    s = Bench(v)
    c, y, z, r = s.close, v.inner - v.tyre_w / 2 - .085, v.bogie_z, v.tyre_r - .012
    o = [(-.16, z - .22), (.16, z - .22), (.34, .70), (.10, .38), (-.03, .30), (-.08, .40), (.10, .72)]
    if v.many > 1 and not c:
        if not v.near:
            s.box("SWING ARM", s.frame, (-.10, .24), (-y - .06, y + .06), (.36, z - .22), 0, 0)
        else:
            s.tube("SWIVEL", s.frame, [(0, y, z - .05), (0, y, z - .24)], .20, 10, both=True)
            s.side_plate("SWING ARM", s.frame, o, (y - .065, y + .065))
            s.tube("AXLE", "castiron", [(0, v.inner - v.tyre_w / 2, r), (0, v.track - .1, r)], .055, 6, both=True)
            s.tube("SWING RAM", "chrome", [(-.10, y, z - .26), (.04, y, .52)], .042, 6, both=True)
        return s.ready()
    if not v.near:
        s.side_plate("SWING ARM", s.frame, o, (y - .065, y + .065), bevel=.006)
        return s.ready()
    n = v.pick(28, 14, 8)
    s.add(S.turned("SWIVEL", s.frame, [(0, 0), (.20, 0), (.20, .030), (.17, .036), (.17, .080), (.205, .086), (.205, .175), (0, .175)] if c else [(0, 0), (.20, 0), (.20, .175), (0, .175)], X(0, y, z - .225), X(0, y, 9), n), both=True)
    s.side_plate("SWING ARM", s.frame, rounded(o, [.02, .02, .09, .05, .02, .04, .10], 4 if c else 1), (y - .065, y + .065), bevel=.008 if c else 0)
    s.add(S.turned("ARM PIN", "steel", [(0, 0), (.038, 0), (.044, .006), (.044, .170), (.038, .176), (0, .176)], X(.255, y - .088, .66), X(.255, 9, .66), 14 if c else 6), both=True)
    s.tube("AXLE", "castiron", [(0, v.inner - v.tyre_w / 2 - .02, r), (0, v.track - .1, r)], .055, 14 if c else 6, both=True)
    s.add(S.turned("SWING RAM", "black", [(0, 0), (.052, 0), (.058, .008), (.058, .17), (.048, .18), (0, .18)], X(-.10, y, z - .24), X(.04, y, .52), 16 if c else 8), both=True)
    s.tube("SWING RAM", "chrome", [(-.055, y, z - .39), (.04, y, .50)], .036, 12 if c else 6, both=True)
    s.box("STEER ARM", "steel", (-.05, .05), (y - .26, y - .16), (z - .262, z - .235), .006, both=True)
    s.tube("STEER ROD", "steel", [(-.02, .42, z - .29), (-.02, y - .19, z - .25)], .022, 8 if c else 5, both=True)
    if c:
        U.bolts(s, "SWIVEL BOLT", [(.186 * math.cos(a), y + .186 * math.sin(a), z - .195) for a in np.radians(np.arange(16) * 22.5)], (0, 0, -1), .016, .010, both=True)
        s.add(S.turned("ROD END", "castiron", [(0, 0), (.032, 0), (.032, .05), (0, .05)], X(-.02, y - .19, z - .278), X(-.02, y - .19, 9), 12), both=True)
        for q in (-.025, .025):
            U.hose(s, "OIL HOSE", "black", [(-.13, y - .05 + q, z - .27), (-.24, y - .10 + q, z - .33), (-.27, y - .24 + q, z - .26), (-.20, .40, z - .20)], .009, both=True)
    return s.ready()


def torsion(v):
    """Behind a car: a square tube with a rubber-sprung arm at each end."""
    s = Bench(v, "galv")
    c, z = s.close, v.tyre_r - .012
    up = z + .10 if not v.beside else max(z, v.floor - .16)
    e = v.track - v.tyre_w / 2 - .05
    s.box("AXLE", "galv", (.10, .18), (-e + .04, e - .04), (up - .04, up + .04), .006)
    s.side_plate("SWING ARM", "galv", rounded([(.18, up + .04), (.06, up + .04), (-.05, z + .04), (-.05, z - .04), (.03, z - .04), (.18, up - .04)], .02, 3 if c else 1) if v.near else [(.18, up + .04), (.06, up + .04), (-.05, z + .04), (-.05, z - .04), (.03, z - .04), (.18, up - .04)], (e - .03, e), bevel=.003 if c else 0)
    if v.near:
        s.tube("AXLE STUB", "steel", [(0, e - .005, z), (0, v.track - .03, z)], .022, 8, both=True)
        s.add(S.turned("BRAKE BACK PLATE", "galv", [(0, 0), (v.rim_r * .60, 0), (v.rim_r * .72, .008), (v.rim_r * .72, .014), (0, .014)], X(0, e + .004, z), X(0, 9, z), 24 if c else 10), both=True)
        yb = .62 * (v.track + v.tyre_w / 2 + .03 if not v.beside else v.track - v.tyre_w / 2 - .05)      # under the bed's own beam
        s.box("AXLE BRACKET", "galv", (.06, .22), (yb - .035, yb + .035), (up + .038, max(up + .048, v.floor - .118)), .003, both=True)
        s.box("BRAKE EQUALISER", "galv", (-.57, -.53), (-.055, .055), (up + .018, up + .042), .003)
        s.tube("BRAKE ROD", "steel", [(-.55, 0, up + .03), (-.55, 0, z - .085)], .009, 6)
        s.tube("BRAKE CABLE", "black", [(.05, e - .01, z + .05), (-.10, e - .10, up), (-.30, .06, up + .02), (-.55, .02, up + .03)], .006, 6 if c else 4, both=True)
        if c:
            U.bolts(s, "AXLE BOLT", [(d, e - q, up + .038) for d in (.075, .205) for q in (e - yb - .02, e - yb + .02)], (0, 0, -1), .016, .010, both=True)
            s.add(S.turned("ARM CAP", "black", [(0, 0), (.034, 0), (.034, .008), (0, .010)], X(.14, e, up), X(.14, 9, up), 14), both=True)
    return s.ready()


# --------------------------------------------------------------------------------------------- the wheel and what is round it
def wheel(v):
    """The left one, its middle at 0, outside +y; a twin with its inner tyre, both one part. Drawn with the trucks' pieces (``chassis/wheel.py``)."""
    s = Bench(v)
    if v.tyre_w < .2:
        return _small(s, v, v.pick(56, 40, 12))
    if (v.many > 1 and not v.close) or (v.many and not v.near):
        return _crowd(s, v, SimpleNamespace(r=v.tyre_r, rim=v.rim_r, w=v.tyre_w))
    c, near, rim, k, w = s.close, v.near, v.rim_r, v.rim_r / .2858, v.tyre_w
    b, dish, style = w / 2 * .82, bool(v.twin), "alloy" if v.rim == "alu" else "steel"
    mat = W.PAINT[style]
    t = SimpleNamespace(tyre_r=v.tyre_r, tyre_w=w, rim_r=rim, tread="road", close=c and not v.many, near=near, pick=v.pick)
    out = W.tyre(t, False, v.many)
    if not near:
        y = b - .15 if dish else b - .01
        out.append(revolve("RIM", mat, [(0, y + .02), (rim * .55, y + .02), (rim + .016, b - .02)], 10, angle=45))
    else:
        cc = c and not v.many
        out.append(W.barrel(rim, b, mat, 40 if cc else 20 if not v.many else 30 if c else 16))
        parts, y = W.disc(style, rim, k, b, dish, mat, 40 if cc else 30 if c else 16, True, cc)
        out += parts + W.nut_ring(k, y, "steel", c, False)
        r, L = .1405 * k, .105 if not dish else .135                  # a trailer's hub: long, with a dust cap
        out.append(revolve("HUB", "castiron", [(0, y + L), (r * .42, y + L), (r * .50, y + L - .006), (r * .52, y + L - .030), (r * .62, y + L - .034), (r * .64, y + .040), (r * .92, y + .020), (r * .985, y + .002), (r * .985, y - .03)] if c else [(0, y + L), (r * .50, y + L - .004), (r * .60, y + .038), (r * .96, y + .010), (r * .985, y - .03)], 26 if cc else 10, angle=35))
        if cc:
            out.append(W.turns(S.bolts("HUB BOLTS", "steel", [(r * .57, y + L - .034, 0)], (0, 1, 0), .012, .008), 8))
            q = rim - .064
            out.append(tube("VALVE", "steel", [(q * .98, y - .02, .008), (q * .96, y + (.05 if dish else .010), .008), (q * .93, y + (.075 if dish else .030), .008)], .0045, 6))
        if rim > DISC:
            d, ri, n = (y - .10 if dish else -.135), rim * .74, 32 if cc else 12
            out.append(revolve("BRAKE DISC", "disc", [(.12 * k, d), (ri, d), (ri, d - .016), (ri * .97, d - .017), (ri * .97, d - .028), (ri, d - .029), (ri, d - .045), (.12 * k, d - .045)] if cc else [(.12 * k, d), (ri, d), (ri, d - .045)], n, closed=cc, angle=35))
            out.append(revolve("BRAKE HUB", "castiron", [(.118 * k, y - .012), (.118 * k, d - .045), (.094 * k, d - .06)][:None if c else 2], 20 if cc else 8, angle=35))
        else:                                                         # a drum, its cooling rim behind
            e, m = -(v.twin_gap if dish else 0) - w * .42, y - .012
            rd = rim * .84
            out.append(revolve("BRAKE DRUM", "castiron", [(.12 * k, m), (rd - .012, m), (rd, m - .010), (rd, e + .040), (rd + .008, e + .036), (rd + .008, e), (rd - .014, e)] if c else [(.12 * k, m), (rd, m - .004), (rd, e)], 28 if cc else 12, angle=35))
    if dish:                                                          # the inner wheel, turned round, its disc against the outer one's
        if not near:
            r = v.tyre_r
            out.append(revolve("TYRE", "rubber", [(rim, -w * .45), (r * .97, -w * .45), (r, -w * .3), (r, w * .3), (r * .97, w * .45), (rim, w * .45)], 8, angle=40).moved(t=(0, -v.twin_gap, 0)))
        else:
            turn, at = np.diag([-1., -1., 1.]), (0, -v.twin_gap, 0)
            out += [p.moved(turn, at) for p in W.tyre(t, False, True)] + [W.barrel(rim, b, mat, 24 if cc else 10).moved(turn, at)]
    if v.full and v.deflection and dish:
        angle = math.radians(v.deflection)
        c, t = math.cos(angle), math.sin(angle)
        R = np.array(((c, -t, 0), (t, c, 0), (0, 0, 1)))
        pin = np.array([0, -v.twin_gap - w / 2 - .070, 0])
        out = [p.moved(R, pin - R @ pin) for p in out]
    s.add(out)
    return s.ready()


def _crowd(s, v, t):
    r, q, b, n = t.r, t.rim, t.w / 2, 16 if v.many > 3 else 28
    if not v.near or v.many == 3:                                     # (a twin from afar, or between two rows of modules: one wide tyre)
        s.add(revolve("TYRE", "rubber", [(r * .6, -b - v.twin_gap), (r, -b * .85 - v.twin_gap), (r, b * .85), (q, b * .9)] if v.twin else [(r * .6, -b), (r, -b * .85), (r, b * .85), (q, b * .9)], 14 if v.near else 5 if v.many == 3 else 7, angle=50), revolve("RIM", "alu" if v.rim == "alu" else "rim", [(q, b * .8), (0, b * .3)], 9 if v.near else 5, angle=50))
        return s.ready()
    s.add(revolve("TYRE", "rubber", [(q, b * .80), (q + .02, b * .95), ((q + r) / 2, b), (r - .012, b * .86), (r, b * .70), (r, -b * .85), (q, -b * .85)], n, angle=40))
    deep = -b * .30 if v.twin else b * .55
    s.add(revolve("RIM", "alu" if v.rim == "alu" else "rim", [(q + .004, b * .82), (q - .012, b * .80), (q - .030, deep), (q * .50, deep + .05), (q * .42, deep + .03)], n * 3 // 4, angle=40))
    s.add(revolve("HUB", "castiron", [(q * .45, deep), (q * .40, deep + .10), (q * .28, deep + .14), (0, deep + .14)], 9, angle=40))
    if v.twin:
        s.add(revolve("TYRE", "rubber", [(q, -b * .9), (r, -b * .8), (r, b * .8), (q, b * .9)], n, angle=40).moved(t=(0, -v.twin_gap, 0)))
    return s.ready()


def _small(s, v, n):
    """Of a trailer behind a car: a tyre with ribs and a rounded shoulder, a dish with holes, a hub with its dust cap."""
    b, r, q, c = v.tyre_w / 2, v.tyre_r, v.rim_r, s.close
    look = "alu" if v.rim == "alu" else "rim"
    if not v.near:                                                     # in traffic: within its limit as it is made, for thinning took the corner it stands on (task 0888d)
        s.add(revolve("TYRE", "rubber", [(q, -b * .95), (r, -b * .75), (r, b * .75), (q, b * .95)], 10, angle=50))
        s.add(revolve("RIM", look, [(q, b * .90), (q, b * .45), (q * .5, b * .55), (0, b * .60)], 10, angle=50))
        return s.ready()
    side = [(q, b * .80), (q + .02, b * .95), ((q + r) / 2, b), (r - .020, b * .86), (r - .006, b * .68), (r, b * .60)]
    if v.near:
        for y in (b * .36, b * .0) if not c else (b * .42, b * .14):
            if y > 0:
                side += [(r, y + .005), (r - .007, y + .0035), (r - .007, y - .0035), (r, y - .005)]
    prof = [*side, *[(a, -y) for a, y in side[::-1]]]
    s.add(revolve("TYRE", "rubber", [(a, -y) for a, y in prof], n, angle=40))
    if c:                                                             # sipes on the shoulders
        for e in (1, -1):
            s.add(W.blocks([(*sorted((e * b * .46, e * b * .70)), .74, e * .006, 0.0)], 44, r + .0015, .008))
    s.add(revolve("RIM", look, [(q + .006, b * .84), (q - .006, b * .84), (q - .018, b * .5), (q - .020, -b * .8)], max(12, n * 2 // 3), angle=45))
    f = revolve("RIM", look, [(q - .016, b * .10), (q * .78, b * .30), (q * .52, b * .52), (.055, b * .52), (.055, b * .40), (q * .50, b * .40), (q * .76, b * .18), (q - .016, b * -.02)], 32, closed=True, angle=50)
    M = manifold(f)
    for k in range(8):
        a = np.pi * (k + .5) / 4
        M = M - prism(cross(circle(q * .74 * np.cos(a), q * .74 * np.sin(a), q * .10, 14 if c else 8)), SIDE, -.3, .3)
    s.add(solid("RIM", look, M, 40))
    s.add(revolve("HUB", "castiron", [(0, b * .95), (.026, b * .92), (.032, b * .52), (.075, b * .50), (.075, -b * .6), (0, -b * .6)], 16))
    s.add(W.turns(S.bolts("WHEEL NUTS", "steel", [(.049, b * .52, 0)], (0, 1, 0), .019, .015), 4))
    return s.ready()


# --------------------------------------------------------------------------------------------- mudguards and flaps
def _across(v):
    """(width, middle) of a mudguard over the tyres of one side."""
    return (v.tyre_w, v.track) if not v.twin else (v.track - v.inner + v.tyre_w, (v.track + v.inner) / 2)


def _section(w):
    """Pressed plastic: both edges turned down, a step along each side."""
    a, t, lip, rib = w / 2, .004, .030, .008
    top = [(-lip, -a - .012), (0, -a - .012), (0, -a + .040), (rib, -a + .054), (rib, a - .042), (0, a - .028), (0, a + .012), (-lip, a + .012)]
    low = [(-lip, a + .012 - t), (-t, a + .012 - t), (-t, a - .026), (rib - t, a - .040), (rib - t, -a + .052), (-t, -a + .038), (-t, -a - .012 + t), (-lip, -a - .012 + t)]
    return top + low


def _arc(s, v, d, a0, a1, n):
    w, y = _across(v)
    z, r = v.tyre_r - .012, v.tyre_r + v.gap
    sec = _section(w) if s.near else [(0, -w / 2 - .012), (.006, -w / 2 - .012), (.006, w / 2), (.0, w / 2 + .012), (-.030, w / 2 + .012), (-.030, w / 2 + .004), (0, w / 2 - .002)]
    a = np.radians(np.linspace(a1, a0, (n if s.close else max(5, n * 2 // 3)) if s.near else 5))
    P = np.stack([s.x(d) + r * np.cos(a), np.full(len(a), y), np.minimum(z + r * np.sin(a), v.top - (.009 if s.near else 0))], 1)
    s.add(bar("MUDGUARD", "black", P, sec, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=30), both=True)


def _stay(s, v, d, z):
    """A round bar from the beam out over the wheel, close under the guard, two clamps through it."""
    w, y = _across(v)
    e = v.girder + .012
    if y - w / 2 - e < .02 or not s.near:
        return
    s.tube("GUARD ARM", s.frame, [(d, e - .02, z - .018), (d, y + w / 2 - .06, z - .018)], .013, 8 if s.close else 4, both=True)
    if s.close:
        for q in (-.30, .30):
            s.box("GUARD CLAMP", "black", (d - .028, d + .028), (y + q * w - .016, y + q * w + .016), (z - .034, z + .010), .004, both=True)


def guard(v):
    s = Bench(v)
    _arc(s, v, 0, 28, 152, 13)
    z = min(2 * v.tyre_r - .012 + v.gap, v.top)
    for d in (-.13, .13) if v.close else (0,):
        _stay(s, v, d, min(z, v.tyre_r - .012 + (v.tyre_r + v.gap) * math.sqrt(1 - (d / (v.tyre_r + v.gap)) ** 2) + .003))
    return s.ready()


def guard_wide(v):
    """Flat over a group of wheels, rounded in front of the first and behind the last."""
    s, (w, y) = Bench(v), _across(v)
    top = min(2 * v.tyre_r - .012 + v.gap, v.top)
    _arc(s, v, 0, 12, 88, 8)
    _arc(s, v, v.group, 92, 168, 8)
    if v.group:
        s.box("MUDGUARD", "black", (-.025, v.group + .025), (y - w / 2, y + w / 2 + .01), (top - .004, top + .004), .002, both=True)
        if s.near:
            for q in (-.28, 0, .28):                                  # ribs pressed into it, the outer edge turned down
                s.box("MUDGUARD RIB", "black", (.05, v.group - .05), (y + q * w - .022, y + q * w + .022), (top + .004, top + .010), .002, both=True)
            s.box("MUDGUARD", "black", (0, v.group), (y + w / 2 + .006, y + w / 2 + .010), (top - .032, top + .004), 0, 0, both=True)
            for d in np.linspace(.10, v.group - .10, max(2, round(v.group / .9))):
                _stay(s, v, d, min(top + .008, v.top + .004))
    return s.ready()


def flap(v):
    """Rubber with ribs that hold the spray, on a rail with an arm from the beam."""
    s, (w, y) = Bench(v), _across(v)
    k = min(1.0, v.tyre_r / .5)
    z0, z1 = .16 * k, .72 * k
    s.box("MUD FLAP", "black", (0, .01), (y - w / 2, y + w / 2), (z0, z1), .003, both=True)
    if s.near:
        n = 14 if s.close else 5
        for q in np.linspace(-w / 2 + .03, w / 2 - .03, n):
            s.box("MUD FLAP RIB", "black", (-.007, .001), (y + q - .007, y + q + .007), (z0 + .03, z1 - .06), 0, 0, both=True)
        s.box("FLAP RAIL", s.frame, (-.012, .022), (y - w / 2 - .01, y + w / 2), (z1 - .040, z1 + .006), .004, both=True)
        if v.girder + .02 < y - w / 2 - .01 and v.tyre_r > .32:
            s.box("GUARD ARM", s.frame, (-.010, .020), (v.girder - .05, y - w / 2 - .01), (z1 - .036, z1 + .002), .004, both=True)
            s.box("GUARD ARM", s.frame, (-.010, .020), (v.girder - .05, v.girder - .02), (z1 - .036, max(z1, v.hang)), .003, both=True)
        elif v.tyre_r > .32:                                          # (the beam runs over it)
            s.box("GUARD ARM", s.frame, (-.010, .020), (y - w / 2 - .01, y - w / 2 + .03), (z1 - .036, max(z1, v.hang)), .003, both=True)
        if v.tyre_r <= .32:                                           # (behind a car: from the bed's rail)
            s.box("GUARD ARM", s.frame, (-.010, .020), (y + w / 2 - .012, y + w / 2 + .010), (z1 - .036, max(z1, v.hang + .036)), .002, both=True)
        U.bolts(s, "FLAP BOLT", [(.022, y + q * w, z1 - .018) for q in (-.4, -.13, .13, .4)], (1, 0, 0), .014, .008, both=True)
    return s.ready()


def _track(t, w):
    y = min(t.y, w / 2 - t.w / 2 - .002) + (max(0.0, (w - 2.57) / 2) if t.r < .45 else 0)
    return round(y, 4), round(y - t.twin, 4) if t.twin else 0.0


_TYRE = ("tyre_r", "tyre_w", "twin")
MODULES = (
    Axle("beam", "Air-sprung axles", beam, full=True, weight=9, asks=(*_TYRE, "deflection", "rim_r", "track", "inner", "hang", "many", "paint", "girder", "steered", "way", "lifted"), track=_track),
    Axle("swing", "Swinging axles of heavy modules", swing, weight=.3, asks=(*_TYRE, "track", "inner", "bogie_z", "paint", "many"), track=lambda t, w: (round(w / 2 - .25, 4), round(w / 2 - .50, 4)), guards=False),
    Axle("torsion", "Rubber-sprung axle under the bed", torsion, weight=.5, asks=(*_TYRE, "rim_r", "track", "floor", "beside"), track=lambda t, w: (round(w / 2 - t.w / 2 - .03, 4), 0.0)),
    Axle("beside", "Rubber-sprung axle, wheels beside the bed", torsion, weight=.5, asks=(*_TYRE, "rim_r", "track", "floor", "beside"), track=lambda t, w: (round(w / 2 + t.w / 2 + .05, 4), 0.0)),
    Shape("wheel", "Wheel", wheel, full=True, asks=(*_TYRE, "deflection", "rim_r", "rim", "twin_gap", "many")),
    Shape("guard", "Mudguard", guard, asks=(*_TYRE, "track", "inner", "gap", "top", "girder", "paint")),
    Shape("guard_wide", "Mudguard over the group", guard_wide, asks=(*_TYRE, "track", "inner", "gap", "top", "group", "girder", "paint")),
    Shape("flap", "Mud flap", flap, asks=(*_TYRE, "track", "inner", "girder", "hang", "paint")),
)
