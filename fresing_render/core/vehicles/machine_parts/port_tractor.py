"""The tractor of a port's yard (task 0891e): two rails, one narrow cab at the left with a door in its back, the engine low beside it, and a coupling plate that lifts.

``T`` = the places the pieces share. A body draws the chassis, a place the cab (``port_cabs`` made it; here its screen is bent and its back gets a sliding
door), a drive what stands beside the cab, the arm the lifting frame with its plate. Sizes: ``tasks/0891/REF-port.md``. Every place is given in the machine's own
coordinates: front axle x = 0, road z = 0.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, Door, Model, cross, m3, manifold, prism, rbox, revolve, solid, tube as plain
from ..port_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..wheels import steel_truck
from . import port_cabs as C, port_wheels as W_
from ._kit import Arm, Body, Drive, Move, Mount, Node, Place, Put, Ram, Rig, Run, Shape

ROUND = m3.JoinType.Round
HINGE, PIN = 1.25, .45                  # metres from the king pin forward to the lifting frame's hinge; from the rear axle to the king pin
HZ, PZ, TOP_Z = .88, 1.068, 1.187          # heights: the hinge, the plate's own pin, the plate's upper side
RISE = .45
DRIVES = .15                             # the plate of a tractor that drives off with a trailer on legs
LONG = 9.0                              # the trailer the plate lies against when it lifts: metres from its king pin to its wheels
R_ARM = math.hypot(HINGE, PZ - HZ)
E_ARM = math.asin((PZ - HZ) / R_ARM)
STEP_OFF = 1.72                         # from the king pin forward to where a trailer's nose comes at most, turned and lifted


class T:
    """Where things are on this one."""
    def __init__(self, v):
        self.v, self.H, self.rx, self.nose, self.rear = v, v.width / 2, -v.wheelbase, v.nose, v.rear
        self.pin = v.arm[0]
        self.zf, self.zr = .985 * v.tyre_r, .985 * v.rear_r
        self.cw, self.c = v.room[1], v.seat[1]
        self.right, self.back = self.c - self.cw / 2, v.seat[0] - v.room[0] / 2          # the cab's right side, its back
        self.xb = self.pin + STEP_OFF                                # nothing may stand high behind this
        self.ry = min(.43, v.clear - .03)                             # the rails' outer side
        self.z0, self.z1 = .76, 1.0                                  # … under and upper side
        self.arch = math.hypot(v.tyre_r, v.tyre_w / 2) + .10          # how far from the axle the front wheel's room goes
        self.old = "old" in str(getattr(v, "place", ""))

    def end(self, y):
        """The bumper's lower edge at this place across."""
        return float(np.interp(abs(y), [self.H - .34, self.H + .06], [.40, .64]))


# --------------------------------------------------------------------------------------------- the chassis
def rails(t) -> list:
    v, y, z0, z1 = t.v, t.ry, t.z0, t.z1
    x0, x1 = t.rear + .10, t.nose - .34
    out = []
    side = [(x0, z0 + .05), (x0 + .22, z0), (x1 - .30, z0), (x1, z0 + .06), (x1, z1 - .02), (x1 - .30, z1), (x0, z1)]
    holes = [K.circle(x, z, .013, 7) for x in np.arange(t.pin + .75, t.back - .2, .155) for z in (z0 + .06, z1 - .06)] if K.close() else []
    for s in BOTH:
        out.append(X.slab("FRAME RAIL", "chassis", side, SIDE, *sorted((s * y, s * (y - .010))), 0, holes=holes))
        if X.near():
            out += [rbox("FRAME FLANGE", "chassis", (x1 - x0 - .55, .075, .010), ((x0 + x1) / 2 - .02, s * (y - .0375), z), 0, 0) for z in (z0 + .005, z1 - .005)]
    for x, r, z in ((x1 - .14, .05, .86), (t.back - .42, .05, .86), (t.rx - .46, .055, .86)):
        out.append(tube("CROSS TUBE", "chassis", [(x, -y + .008, z), (x, y - .008, z)], r, pick(14, 8, 4)))
        if K.close():
            for s in BOTH:                                            # its flange with four bolts on the rail's outside
                out.append(X.turned("CROSS TUBE", "chassis", [(0, 0), (.095, 0), (.095, .010), (0, .010)], 16).moved(t=(x, s * y - (0 if s > 0 else .010), z)))
                for a in BOTH:
                    for b in BOTH:
                        out += X.screw((x + a * .058, s * (y + .010), z + b * .058), (0, s, 0), .014, washer=False)
    return out


def springs(t) -> list:
    """The front axle's leaf springs with their brackets, the dampers."""
    if not X.near():
        return []
    out, y, L = [], t.ry - .045, .60
    zt = t.z0 - .015
    n = pick(4, 2, 1)
    for s in BOTH:
        for k in range(n):
            l_ = L * (1 - .20 * k)
            a = np.linspace(-l_, l_, pick(13, 7, 3))
            P = [(x, s * y, zt - .055 - .012 * k + .050 * (x / L) ** 2) for x in a]
            out.append(plain("LEAF SPRING", "castiron", P, .010, 4, flat=3.6) if not K.close() else X.bar("LEAF SPRING", "castiron", P, [(-.0052, -.036), (.0052, -.036), (.0052, .036), (-.0052, .036)], (0, 0, 1.0), angle=30))
        for e in BOTH:
            out.append(X.slab("SPRING BRACKET", "castiron", rounded([(e * L - .06, t.z0 + .10), (e * L + .06, t.z0 + .10), (e * L + .035, zt - .045), (e * L - .035, zt - .045)], .02, pick(3, 1, 1)), SIDE, *sorted((s * (y - .045), s * (y + .040))), 0))
        if K.close():
            for e in BOTH:                                            # the bows that hold the axle, and the damper
                out.append(tube("SPRING BOW", "zinc", K.through([(e * .07, s * (y - .046), zt - .19), (e * .07, s * (y - .046), zt - .03), (e * .07, s * y, zt - .016), (e * .07, s * (y + .046), zt - .03), (e * .07, s * (y + .046), zt - .19)], .03), .009, 6))
            out += [tube("DAMPER", "blackpaint", [(-.30, s * (y - .02), .52), (-.36, s * (y - .02), .66)], .026, 12), tube("DAMPER", "steel", [(-.36, s * (y - .02), .66), (-.40, s * (y - .02), .75)], .014, 10)]
    return out


def front(t, mats=("signal", "ink")) -> tuple:
    """The bumper: one folded plate round the front with slots before the cooler, its underside rising to the sides, lamps in the corners. -> (parts, [lamp places])"""
    v, H, n = t.v, t.H, t.nose
    xr, zt, th = t.arch - .02, 1.105, .014
    xc, yc = n - .34, H - .50
    half = [(xr, H - .012), (xc, H - .004), (n - .035, yc), (n, yc - .16)]
    plan = np.array([*half, *[(x, -y) for x, y in half[::-1]]])
    r = [0, .10, .10, .5, .5, .10, .10, 0]
    outer = rounded(plan, r, pick(8, 8, 1))
    o = cross(outer)
    inner = o.offset(-th, ROUND, 2.0, 48).translate((-.0001, 0)) + m3.CrossSection([[(xr - .2, -H + th + .012), (xr + .03, -H + th + .012), (xr + .03, H - th - .012), (xr - .2, H - th - .012)]])
    end = [(-H - .06, zt), (-H - .06, .64), (-H + .34, .40), (H - .34, .40), (H + .06, .64), (H + .06, zt)]
    M = prism(o - inner, TOP, .3, zt + .1) ^ prism(cross(end), FRONT, xr - .3, n + .2)
    out, spots = [], []
    slots = []
    if X.near():
        for z in (.98, .845, .71, .575):
            for y in BOTH:
                w = .53 if z > .5 else .4
                slots.append(rounded([(y * .045, z - .042), (y * w, z - .042), (y * (w + .02), z + .042), (y * .045, z + .042)], .026, pick(5, 2, 1)))
        for q in slots:
            M = M - prism(cross(K._ccw(q)), FRONT, n - .12, n + .1)
    for s in BOTH:                                                   # the corners
        a, b = np.array([xc, s * (H - .004)]), np.array([n - .035, s * yc])
        mid, d = (a + b) / 2, (b - a) / np.linalg.norm(b - a)
        nrm = np.array([abs(d[1]), s * abs(d[0]) if d[0] > 0 else -s * abs(d[0])])
        z = .845
        where = K.against((*mid, z), (*nrm, 0))
        spots.append((where, nrm, mid, z, s))
        if X.near():
            q = rounded([(-.235, -.085), (.235, -.085), (.235, .085), (-.235, .085)], .035, pick(5, 2, 1))
            M = M - prism(cross(q), where[0], -.09, .09).translate(tuple(where[1]))
    p = solid("BUMPER", "chassis", M, 32)
    out.append(X.true(p, X.Curve(plan, r, TOP, .2, zt + .2, .001)) if X.near() else p)
    if X.near():                                                      # behind the holes
        for where, nrm, mid, z, s in spots:
            q = rounded([(-.255, -.105), (.255, -.105), (.255, .105), (-.255, .105)], .04, pick(4, 1, 1))
            pocket = prism(cross(q), where[0], -.085, -th - .001) - prism(cross(K.grown(np.asarray(q), -.012)), where[0], -.073, 0)
            out.append(solid("LAMP POCKET", "plastic", pocket.translate(tuple(where[1])), 32))
        cooler(t, out, n - .185, -.60, .60, .50, 1.097)
        out.append(X.slab("FRONT EDGE", "seal", np.concatenate([X.less(K.grown(outer, -.030)), ]), TOP, zt + .001, zt + .020, 0))
        for s in BOTH:                                                # stripes round the corners
            a, b = np.array([xc + .05, s * (H - .004)]), np.array([n - .055, s * yc])
            where, nrm, mid, z, _s = spots[0 if s > 0 else 1]
            half_, up = .315, zt - .02 - z
            low = lambda u, w=where, m_=mid: t.end(m_[1] + u * w[0][1][0]) - z + .02          # noqa: E731
            u0, u1 = -half_ + .055, half_ - .055
            for lo, hi in ((lambda u: .10, lambda u: up), (low, lambda u: -.10)):
                o_ = [(u0, lo(u0)), (u1, lo(u1)), (u1, hi(u1)), (u0, hi(u0))]
                out += X.stripes("STRIPES", o_, where, .085, 1.0 * s, mats)
            side = K.plane((0, s * (H - .0065), 0), (-s, 0, 0), (0, 0, 1.0))
            zs = t.end(H) + .03
            o_ = np.array([(xr + .03, zs), (xc - .05, zs), (xc - .05, zt - .02), (xr + .03, zt - .02)]) * [-s, 1]
            out += X.stripes("STRIPES", o_, side, .085, 1.0 * s, mats)
    else:
        out += [X.slab("GRILLE", "dark", [(-.55, .53), (.55, .53), (.55, 1.02), (-.55, 1.02)], FRONT, n + .001, n + .003, 0)]
    out += tow(t, n)
    return out, spots


def front_old(t, m) -> tuple:
    """The nineties' front: a painted panel with upright slots and square lamps, a straight black channel before it."""
    from ..parts import bowl, lamp_over, round_lamp, tagged
    H, n, xr, z0, zt = t.H, t.nose, t.arch - .02, .80, 1.105
    f = n - .055                                                      # the panel's face
    P = [(xr, H - .014), (f - .05, H - .014), (f, H - .075), (f, .075 - H), (f - .05, .014 - H), (xr, .014 - H)]
    out = []
    o = cross(rounded(P, [0, .03, .03, .03, .03, 0], pick(5, 2, 1)))
    inner = o.offset(-.012, ROUND, 2.0, 32) + m3.CrossSection([[(xr - .2, .028 - H), (xr + .03, .028 - H), (xr + .03, H - .028), (xr - .2, H - .028)]])
    M = prism(o - inner, TOP, z0, zt)
    if X.near():
        for y in np.arange(-.40, .41, .10 if K.close() else .20):
            M = M - prism(cross(rounded([(y - .026, .865), (y + .026, .865), (y + .026, 1.055), (y - .026, 1.055)], .012, pick(3, 1, 1))), FRONT, f - .1, f + .1)
        for s in BOTH:
            y = s * (H - .24)
            M = M - prism(cross(rounded([(y - .085, .925), (y + .085, .925), (y + .085, 1.055), (y - .085, 1.055)], .012, pick(3, 1, 1))), FRONT, f - .1, f + .1)
        cooler(t, out, n - .185, -.60, .60, .60, 1.097)
        out += [rbox("FRONT EDGE", "seal", (.02, 2 * H - .2, .02), (f - .0105, 0, zt + .009), 0, 0)]
    out.append(solid("FRONT PANEL", "body", M, 32))
    c = [(n - .20, H), (n, H), (n, -H), (n - .20, -H)] if not X.near() else [(n - .20, H - .004), (n - .045, H - .004), (n, H - .10), (n, .10 - H), (n - .045, .004 - H), (n - .20, .004 - H)]
    out.append(X.pressed("BUMPER", "blackpaint", c, .025, TOP, .49, .785, (.012, .012), pick(5, 2, 1), pick(3, 1, 1)))
    if X.near():
        for s in BOTH:                                                # what it is bolted to
            out.append(rbox("BUMPER ARM", "chassis", (.40, .014, .20), (n - .36, s * (t.ry - .03), .75), 0, 0))
    if K.close():
        out += [rbox("BUMPER SLOT", "dark", (.004, .050, .10), (n - .0012, y, .655), 0, 0) for y in np.arange(-.30, .31, .10)]
        for s in BOTH:
            for y in (.52, .62):
                for z in (.56, .71):
                    out += X.screw((n - .001, s * y, z), (1, 0, 0), .018)
    out += tow(t, n, .56)
    for s in BOTH:
        side, y = "L" if s > 0 else "R", s * (H - .24)
        q = rounded([(y - .090, .920), (y + .090, .920), (y + .090, 1.060), (y - .090, 1.060)], .014, pick(3, 1, 1))
        out.append(X.slab("LAMP BEZEL", "bezel", q, FRONT, f - .004, f + .006, pick(.003, 0, 0), seg=1, holes=[K.circle(y, .990, .060, pick(28, 12, 6))] if X.near() else ()))
        if X.near():
            out += [rbox("LAMP POCKET", "dark", (.008, .20, .15), (f - .088, y, .985), 0, 0), *(rbox("LAMP POCKET", "dark", (.078, .008, .15), (f - .049, y + e, .985), 0, 0) for e in (-.096, .096)), *bowl("HEADLAMP", f"dipped.{side}", (f + .001, y, .990), .0615, .055)]
        m.lamps.append(round_lamp(f"dipped.{side}", "dipped", (f + .004, y, .990), .060))
        p = X.slab("INDICATOR", "lens_amber", rounded([(y - .075, .850), (y + .075, .850), (y + .075, .905), (y - .075, .905)], .012, pick(3, 1, 1)), FRONT, f - .015, f + .018, pick(.005, 0, 0))
        tagged(p, f"indicator_front.{side}", "face")
        m.parts.append(p)
        m.lamps.append(lamp_over(f"indicator_front.{side}", "indicator", [p], (1, 0, 0), function="left" if s > 0 else "right"))
    return out, []


def cooler(t, out, x, y0, y1, z0, z1):
    out.append(rbox("COOLER", "dark", (.05, y1 - y0, z1 - z0), (x, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0))
    if K.close():
        out += [rbox("COOLER FIN", "castiron", (.004, y1 - y0 - .04, .0035), (x + .027, (y0 + y1) / 2, z), 0, 0) for z in np.arange(z0 + .02, z1 - .01, .016)]
        out += [tube("COOLER PIPE", "alu", [(x + .032, y, z0 + .02), (x + .032, y, z1 - .02)], .006, 5) for y in np.linspace(y0 + .06, y1 - .06, 7)]


def tow(t, n, z=.50) -> list:
    """The jaw in the middle of the bumper with its pin on a chain."""
    if not X.near():
        return []
    out = []
    for q in BOTH:
        out.append(X.slab("TOW JAW", "chassis", rounded([(n - .02, -.085), (n + .055, -.060), (n + .055, .060), (n - .02, .085)], .02, pick(4, 1, 1)), TOP, z + q * .045 - .008, z + q * .045 + .008, pick(.002, 0, 0)))
    out.append(revolve("TOW PIN", "steel", [(0, .10), (.010, .10), (.016, .094), (.016, -.075), (0, -.075)], pick(14, 6, 4), "z").moved(t=(n + .030, 0, z)))
    out += few(tube("TOW PIN GRIP", "steel", K.through([(n + .03, -.028, z + .085), (n + .03, -.034, z + .125), (n + .03, 0, z + .145), (n + .03, .034, z + .125), (n + .03, .028, z + .085)], .012), .0045, 6))
    return out


def front_lamps(m, t, spots):
    for where, nrm, mid, z, s in spots:
        side = "L" if s > 0 else "R"
        way = np.array([nrm[0], nrm[1] * .55, 0])
        u = np.array([-nrm[1] * s, nrm[0] * s])                        # along the corner, outwards
        at = lambda a, deep: (*(mid + u * a - nrm * deep), z)         # noqa: E731
        K.work_lamp(m, f"dipped.{side}", at(-.06, .008), way, size=(.20, .115, .06), kind="dipped", bow=False)
        w = K.against(at(.13, .034), (*nrm, 0))
        from ..parts import lamp_over, tagged
        p = K.laid(X.slab("INDICATOR", "lens_amber", rounded([(-.040, -.055), (.040, -.055), (.040, .055), (-.040, .055)], .010, pick(3, 1, 1)), K.FLAT, -.045, .012, pick(.004, 0, 0)), w)
        tagged(p, f"indicator_front.{side}", "face")
        m.parts.append(p)
        m.lamps.append(lamp_over(f"indicator_front.{side}", "indicator", [p], (1, 0, 0), function="left" if s > 0 else "right"))


def fenders(t) -> list:
    """Sheets over the front wheels, mudguards behind them; the flat tops over the twin wheels, rubber flaps."""
    H, out = t.H, []
    a, zt = t.arch, t.zf + t.v.tyre_r + .058
    line = rounded([(a, .80), (a * .72, zt), (-a * .74, zt), (-a - .02, .86), (-a - .10, .50)], [0, .16, .16, .16, 0], pick(8, 3, 1))
    if not X.near():
        line = [(a, .80), (a * .72, zt), (-a * .74, zt), (-a - .02, .80)]
    line = np.asarray(line)
    for s in BOTH:
        out += X.fender("FENDER", "chassis", line, s * (t.ry + .16), s * (H - .012), .010, .045)
        if X.near():                                                  # carried by two arms from the rail, over the tyre
            for x in (-.30, .30):
                out += [rbox("FENDER ARM", "chassis", (.06, .05, zt - t.z1), (x, s * (t.ry - .03), (zt + t.z1) / 2 - .001), 0, 0), rbox("FENDER ARM", "chassis", (.06, .26, .016), (x, s * (t.ry + .07), zt - .0072), 0, 0)]
        if K.close():                                                 # stiffened by a folded strip below, and a bolted seam
            for x in (-.30, .05, .36):
                out += X.screw((x, s * (H - .05), zt + .010), (0, 0, 1), .010)
    z = t.zr + t.v.rear_r + .055
    rx, q = t.rx, t.v.rear_r
    inner = H - 2 * t.v.rear_w - .06
    P = rounded([(rx + q + .13, .90), (rx + .34, z), (rx - .34, z), (rx - q - .11, .92)], [0, .12, .12, 0], pick(7, 3, 1))
    for s in BOTH:
        out += X.fender("REAR FENDER", "chassis", P, s * inner, s * (H - .004), .012, .055)
        o = [(s * (inner + .02), .20), (s * (H - .03), .20), (s * (H - .03), .93), (s * (inner + .02), .93)]
        out.append(X.slab("MUD FLAP", "rubber", o, FRONT, rx - q - .125, rx - q - .113, 0))
        if X.near():
            out.append(rbox("MUD FLAP BAR", "chassis", (.03, H - inner - .06, .05), (rx - q - .105, s * (H + inner) / 2, .905), 0, 0))
        if X.near():
            for x in (rx - .22, rx + .22):                              # what carries it, on the rail
                out += [rbox("FENDER ARM", "chassis", (.05, .012, z - .008 - t.z1 + .06), (x, s * (t.ry + .005), (z - .008 + t.z1 - .06) / 2), 0, 0), rbox("FENDER ARM", "chassis", (.05, H - .10 - t.ry, .014), (x, s * (H - .10 + t.ry) / 2, z - .0155), 0, 0)]
        if K.close():
            for e in np.linspace(.08, H - inner - .10, 4):
                out += X.screw((rx - q - .126, s * (inner + e), .895), (-1, 0, 0), .010)
            for x in np.arange(rx - .28, rx + .30, .07):               # rows of raised dots to stand on
                for y in np.arange(inner + .10, H - .08, .07):
                    out.append(rbox("TREAD DOT", "chassis", (.028, .009, .003), (x, s * y, z + .012 + .0013), 0, 0))
    return out


def tail(t, m) -> list:
    """The beam across the end: a plate with holes and lamps, the hook, gussets to the rails."""
    H, x, out = t.H, t.rear, []
    z0, z1 = .60, 1.085
    w = H - .06
    o = rounded([(-w, z1), (-w, z0 + .17), (-w + .20, z0 + .03), (-.34, z0 + .03), (-.28, z0), (.28, z0), (.34, z0 + .03), (w - .20, z0 + .03), (w, z0 + .17), (w, z1)], .03, pick(4, 1, 1))
    holes = []
    for s in BOTH:
        holes += [K.circle(s * (w - .13), .955, .066, 24), K.circle(s * (w - .30), .955, .066, 24), K.circle(s * (w - .46), .955, .036, 16), rounded([(s * .46, .74), (s * .70, .74), (s * .70, .84), (s * .46, .84)], .025, 4), K.circle(s * .20, .955, .028, 14)]
    out.append(X.slab("END PLATE", "chassis", o, FRONT, x, x + .014, pick(.003, 0, 0), seg=1, holes=[K._ccw(np.asarray(h)) for h in holes] if K.close() else ()))
    if X.near():
        out.append(X.slab("END PLATE", "chassis", [(x + .010, -w), (x + .20, -w), (x + .20, w), (x + .010, w)], TOP, z1 - .012, z1, 0))
        out += [X.slab("END GUSSET", "chassis", [(x + .012, z0 + .08), (x + .20, t.z0 + .02), (x + .20, z1 - .010), (x + .012, z1 - .010)], SIDE, s * y - .005, s * y + .005, 0) for s in BOTH for y in (t.ry - .02, w - .02)]
    for s in BOTH:
        side = "L" if s > 0 else "R"
        for y, kind, mat, r in ((w - .13, "indicator", "lens_amber", .060), (w - .30, "tail", "lens_red", .060)):
            round_rear(m, f"{kind}_rear.{side}" if kind == "indicator" else f"{kind}.{side}", kind, (x + (.012 if K.close() else 0), s * y, .955), r, mat, ("left" if s > 0 else "right") if kind == "indicator" else "")
        round_rear(m, f"reversing.{side}", "reversing", (x + (.012 if K.close() else 0), s * (w - .46), .955), .032, "lens_white")
        out.append(rbox("REFLECTOR", "lens_red", (.006, .07, .035), (x - .003, s * (w - .22), .82), 0, 0))
    if X.near():                                                      # the ramps a trailer's nose slides up on
        for s in BOTH:
            L = X.lean(np.array([(x - .06, 1.00), (x - .02, 1.062), (x + .06, 1.098), (t.pin - .70, 1.128)]))
            y = s * .30
            out.append(X.slab("RAMP", "worn", np.concatenate([L, X.shifted(L, -.014)[::-1]]), SIDE, y - .085, y + .085, pick(.003, 0, 0), seg=1))
            out += [X.slab("RAMP RIB", "chassis", [(x + .012, 1.02), (t.pin - .72, 1.02), (t.pin - .72, 1.116), (x + .06, 1.088), (x + .012, 1.070)], SIDE, y + e - .005, y + e + .005, 0) for e in (-.06, .06)]
        out.append(rbox("RAMP BEAM", "chassis", (.05, 2 * t.ry - .02, .10), (t.pin - .75, 0, .975), 0, 0))
    z = .78                                                           # the hook
    if X.near():
        out.append(rbox("HOOK PLATE", "chassis", (.018, .24, .22), (x - .009, 0, z), .004 if K.close() else 0, 1))
        out.append(X.turned("HOOK", "castiron", [(0, 0), (.045, 0), (.045, .05), (.030, .075), (0, .075)], pick(18, 8, 5)).moved(np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]]), (x - .018, 0, z)))
        a = np.radians(np.linspace(200, -60, pick(20, 8, 4)))
        out.append(plain("HOOK", "castiron", [(x - .135 + .046 * math.cos(q), 0, z + .012 + .046 * math.sin(q)) for q in a], np.linspace(.013, .022, len(a)), pick(12, 6, 4)))
        for a in BOTH if K.close() else ():
            for b in BOTH:
                out += X.screw((x - .018, a * .09, z + b * .08), (-1, 0, 0), .016)
    return out


def round_rear(m, name, kind, at, r, mat, fn=""):
    """A round lamp looking back: its rubber ring, a lens with rings."""
    from ..parts import lamp_over, tagged
    x, y, z = at
    p = revolve("LAMP LENS", mat, [(0, -.020), (r * .45, -.019), (r * .80, -.014), (r * .92, -.006), (r * .92, .004), (0, .004)] if K.close() else [(0, -.016), (r * .92, -.004), (r * .92, .004)], pick(26, 10, 5), "x").moved(t=at)
    tagged(p, name, "face")
    m.parts.append(p)
    if X.near() and (K.close() or r > .04):
        m.parts.append(revolve("LAMP RING", "seal", [(r * .93, .012), (r * .93, -.008), (r * .98, -.012), (r * 1.10, -.010), (r * 1.10, .012)] if K.close() else [(r * .93, -.010), (r * 1.10, -.010), (r * 1.10, .012)], pick(20, 10, 6), "x", closed=K.close()).moved(t=at))
    m.lamps.append(lamp_over(name, kind, [p], (-1, 0, 0), function=fn))


def side_boxes(t) -> list:
    """Between the wheels: steps and the battery's box at the left, the fuel tank and the oil's at the right; air tanks inside."""
    H, y0, out = t.H, t.ry + .05, []
    xa, xe = -t.arch - .16, t.rx + t.v.rear_r + .16                    # behind the front mudguard … before the rear fender
    y1 = H - .020
    zt = 1.03
    # ---- left: three steps, then the box
    xs = xa - .40
    if X.near():
        for x in (xa, xs):
            out.append(X.slab("STEP CHEEK", "chassis", rounded([(y0, .40), (y1, .40), (y1, .66), (y1 - .10, .98), (y0, .98)], .02, pick(3, 1, 1)), FRONT, x - .005, x + .005, 0))
    for z, y in ((.42, y1 - .005), (.70, y1 - .06), (.97, y1 - .12)):
        out += X.tread("STEP TREAD", xs + .008, xa - .008, y - .24, y, z, "galv", .030)
    x0 = xe
    out += chest(t, x0, xs - .012, y0, y1, .44, zt, 1)
    # ---- right: the tank and the oil's
    k = xa - (xa - xe) * .60
    a, b = k + .03, xa - .03
    o = [(y0 + .02, .43), (y1, .43), (y1, zt - .03), (y0 + .02, zt - .03)]
    P = np.array(o) * [-1, 1]
    if t.v.drive == "port_tractor_electric":                          # no tank: the inverter's box
        out += chest(t, a - .02, b + .01, y0, y1, .44, zt, -1)
    elif X.near():
        out.append(X.pressed("FUEL TANK", "alu" if not t.old else "chassis", P, .10, FRONT, a, b, (.018, .018), pick(8, 3, 1), pick(4, 1, 1)))
        for x in (a + .16, b - .16) if K.close() else ():
            out.append(X.pressed("TANK STRAP", "zinc" if not t.old else "blackpaint", K.grown(rounded(P, 0, 1), .005), .105, FRONT, x - .025, x + .025, (.001, .001), 8, 1))
        out += [rbox("BOX ARM", "chassis", (.06, .10, .30), (x, -(y0 - .005), .82), 0, 0) for x in (a + .10, b - .10)]
        out.append(rbox("TANK SHELF", "chassis", (b - a - .06, .50, .05), ((a + b) / 2, -(y0 + .28), .402), 0, 0))
        out.append(revolve("TANK CAP", "blackpaint", [(0, .060), (.040, .058), (.046, .050), (.046, .028), (.036, .026), (.036, -.01), (0, -.01)], pick(20, 9, 5), "z").moved(t=(b - .30, -(y1 - .14), zt - .03)))
        out += few(tube("TANK CHAIN", "steel", [(b - .254, -(y1 - .14), zt + .005), (b - .22, -(y1 - .13), zt - .02), (b - .19, -(y1 - .14), zt - .028)], .003, 5))
    else:
        out.append(rbox("FUEL TANK", "chassis", (b - a, y1 - y0, zt - .46), ((a + b) / 2, -(y0 + y1) / 2, (zt + .40) / 2), 0, 0))
    out += chest(t, xe, k - .01, y0, y1, .44, zt, -1, lid=False)
    if X.near():                                                      # air tanks lying across, above the shaft
        for x in (t.pin + 1.62,):
            for s in BOTH:
                out += [rbox("TANK HOOP", "zinc", (.035, .05, .14), (x + e, s * (t.ry - .16), .742), 0, 0) for e in (-.17, .17)] + [rbox("TANK HOOP", "zinc", (.035, .17, .012), (x + e, s * (t.ry - .09), .80), 0, 0) for e in (-.17, .17)]
                out.append(revolve("AIR TANK", "blackpaint", [(0, -.30), (.06, -.295), (.095, -.26), (.10, -.23), (.10, .23), (.095, .26), (.06, .295), (0, .30)] if K.close() else [(0, -.30), (.07, -.29), (.10, -.23), (.10, .23), (.07, .29), (0, .30)], pick(20, 9, 5), "x").moved(t=(x, s * (t.ry - .16), .60)))
    return out


def chest(t, x0, x1, y0, y1, z0, z1, s, lid=True) -> list:
    """A steel box with a lid or a door: seams, latches, vents."""
    a, b = sorted((s * y0, s * y1))
    if not X.near():
        return [rbox("SIDE BOX", "chassis", (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (a + b) / 2, (z0 + z1) / 2), 0, 0)]
    P = [(x0, z0), (x1, z0), (x1, z1 - .03), (x0, z1 - .03)]
    out = [X.pressed("SIDE BOX", "chassis", P, .02, SIDE, a, b, (.012, .012), pick(3, 1, 1), pick(2, 1, 1)),
           X.pressed("BOX LID", "chassis", [(a - (.008 if s < 0 else 0), z1 - .055), (b + (.008 if s > 0 else 0), z1 - .055), (b + (.008 if s > 0 else 0), z1), (a - (.008 if s < 0 else 0), z1)], .012, FRONT, x0 - .008, x1 + .004, (.008, .008), pick(3, 1, 1), pick(2, 1, 1))]
    out += [rbox("BOX ARM", "chassis", (.05, .075, .26), (x, s * (y0 - .022), .84), 0, 0) for x in (x0 + .08, x1 - .08)]
    face = s * y1
    d = K.plane((0, face, 0), (-s, 0, 0), (0, 0, 1.0))
    q = rounded(np.array([(x0 + .05, z0 + .05), (x1 - .05, z0 + .05), (x1 - .05, z1 - .10), (x0 + .05, z1 - .10)]) * [-s, 1], .03, pick(4, 1, 1))
    if x1 - x0 > .3:
        out.append(K.laid(X.slab("BOX DOOR", "chassis", K._ccw(q), K.FLAT, -.002, .010, pick(.004, 0, 0)), d))
    if K.close():
        for x in (x0 + .16, x1 - .16):
            out += X.hinge((x, face + s * .004, z1 - .075), (1, 0, 0), (0, s, 0), .07, .007, .022)
            out += [K.laid(p, K.against((x, face + s * .010, z0 + .10), (0, s, 0))) for p in (X.slab("BOX LATCH", "zinc", rounded([(-.022, -.030), (.022, -.030), (.022, .030), (-.022, .030)], .006, 2), K.FLAT, 0, .005, .001), rbox("BOX LATCH", "zinc", (.012, .045, .008), (0, .006, .010), .002, 1))]
        if x1 - x0 > .8:
            out += [K.laid(p, K.against(((x0 + x1) / 2 + .1, face + s * .0102, (z0 + z1) / 2 + .08), (0, s, 0))) for p in K.sticker("warn", .13)]
            for i in range(5):
                out.append(rbox("BOX VENT", "dark", (.14, .003, .010), (x0 + .22, face + s * .010, z0 + .16 + .025 * i), 0, 0))
    return out


def gangway(t) -> list:
    """What one stands on behind the cab: a grating, a step down to the deck between the rails, a rail at its left, the post with the couplings for the trailer."""
    H, out = t.H, []
    x1, x0 = t.back - .035, t.xb - .02
    yl, yr = H - .03, t.right + .02
    z = BOARD_Z
    out += X.tread("PLATFORM", x0, x1, yr, yl, z, "galv", .038)
    if X.near():
        out += [rbox("PLATFORM BEAM", "chassis", (.05, yl - yr - .03, .035), (x, (yl + yr) / 2, z - .0565), 0, 0) for x in (x0 + .05, x1 - .05)]
        out += [rbox("PLATFORM POST", "chassis", (.05, .05, z - .07 - t.z1), (x0 + .05, s * (t.ry - .05), (z - .07 + t.z1) / 2 - .003), 0, 0) for s in BOTH]
    xd = t.pin + HINGE + .09                                           # the deck ends before the lifting frame's hinge
    if x0 - xd > .12:
        out += X.tread("DECK", xd, x0 - .01, -t.ry - .02, t.ry + .03, 1.045, "galv", .035)
    mat = "signal"
    zt = z + .92
    out += X.rail([(x0 + .05, yl - .03, z), (x0 + .05, yl - .03, zt), (x1 - .20, yl - .03, zt), (x1 - .20, yl - .03, z)] if x1 - x0 > .45 else [(x0 + .05, yl - .03, z), (x0 + .05, yl - .03, zt), (x0 + .05, yl - .34, zt), (x0 + .05, yl - .34, z)], .019, .10, mat, feet=(0, -1))
    return out + couplings(t, x0, z)


def helix(a, b, r, turns, sag, n) -> np.ndarray:
    """A coiled air hose between two points, hanging through by ``sag``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = np.linspace(0, 1, n)
    c = a + (b - a) * u[:, None] - np.array([0, 0, 1.0]) * (4 * sag * u * (1 - u))[:, None]
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    p = np.cross(d, np.cross(b - a, [0, 0, 1.0]) / np.linalg.norm(np.cross(b - a, [0, 0, 1.0])))
    p /= np.linalg.norm(p, axis=1)[:, None]
    q = np.cross(d, p)
    k = np.clip(np.minimum(u, 1 - u) * 12, 0, 1)
    w = 2 * math.pi * turns * u
    return c + (r * k)[:, None] * (np.cos(w)[:, None] * p + np.sin(w)[:, None] * q)


BOARD_Z = 1.150                          # the platform the hose board stands on
COUPLED = {"air": (.10, .66), "electric": (.38, .66)}      # what leads to a trailer: how far across the board from its right edge, how high over the platform it leaves


def outlet(pin, right, which) -> tuple:
    """Where a hose to the trailer leaves the board."""
    y, z = COUPLED[which]
    return pin + STEP_OFF + .015 - .045, right - .02 + y, BOARD_Z + z


def coil(v) -> Model:
    """The hose from the board to a trailer, coiled: ``points`` = its middle line. The hose is always as long; pulled out, its turns get narrower."""
    mat, turns = ("red_hose" if v.part == "air" else "hose"), 16
    was, K.DETAIL[0] = K.DETAIL[0], v.level
    try:
        C = np.asarray(v.points, float)
        if not v.near:
            return Model([tube("AIR HOSE", mat, C[[0, len(C) // 2, -1]], .012, 3)])
        C = K.through(C, .015)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        far = d[-1]
        r = math.sqrt(max(1.0 + (2 * math.pi * turns * .034) ** 2 - far * far, .04)) / (2 * math.pi * turns)
        u = np.linspace(0, 1, turns * pick(8, 4, 3) + 1)
        P = np.stack([np.interp(u * far, d, C[:, k]) for k in range(3)], 1)
        T_ = np.gradient(P, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        a = np.cross(T_[0], (0, 0, 1.0))
        A = []
        for q in T_:                                                  # the frame is carried along: the turns run even round a bend
            a = a - q * (a @ q)
            a /= np.linalg.norm(a)
            A.append(a)
        A = np.array(A)
        w, k = 2 * math.pi * turns * u, r * np.clip(np.minimum(u, 1 - u) * far / .07 - .7, 0, 1)
        return Model([tube("AIR HOSE", mat, P + k[:, None] * (np.cos(w)[:, None] * A + np.sin(w)[:, None] * np.cross(T_, A)), .0075 if v.part == "air" else .0065, pick(5, 3, 3))])
    finally:
        K.DETAIL[0] = was


def couplings(t, x0, z) -> list:
    """The post behind the cab: a zinced panel, the two air hoses and the lamps' cable, coiled, both ends in their couplings. With a trailer behind it
    the red one and the cable lead there (``coil``); the yellow one, for a trailer with two lines, stays."""
    y0, y1 = t.right - .02, t.right + .46
    coupled = t.v.tool != "none"
    x = x0 + .035
    zp0, zp1 = z + .06, z + .72
    if not X.near():
        return [rbox("HOSE PANEL", "galv", (.03, y1 - y0, zp1 - z), (x, (y0 + y1) / 2, (z + zp1) / 2), 0, 0)]
    out = [X.slab("HOSE PANEL", "galv", rounded([(y0, zp0), (y1, zp0), (y1, zp1 - .06), (y1 - .08, zp1), (y0 + .08, zp1), (y0, zp1 - .06)], .02, pick(3, 1, 1)), FRONT, x, x + .004, 0, holes=[K.circle(y, q, .008, 10) for y in (y0 + .04, y1 - .04) for q in (zp0 + .05, zp1 - .12)] if K.close() else ())]
    out += [rbox("HOSE PANEL", "galv", (.04, .04, zp0 + .10 - z), (x + .024, y, (z + zp0 + .10) / 2), 0, 0) for y in (y0 + .05, y1 - .05)]
    for i, (mat, col) in enumerate((("red_hose", "gasred"), ("yellow_hose", "signal"), ("hose", "blackpaint"))):
        y = y0 + .10 + .14 * i
        used = coupled and i != 1
        a, b = (x - .045, y, z + COUPLED["air"][1] if used else zp1 - (.25 if coupled else .13)), (x - .045, y + .005, zp0 + .16)
        for (px, py, pz), up in ((a, 1), (b, -1)):                    # fixed to the panel: a block with a nut; parked: a coupling's head on a dummy
            out.append(rbox("COUPLING", "castiron" if up > 0 else "alu", (.045, .045, .038), (px + .022, py, pz), .006 if K.close() else 0, 1))
            if K.close():
                out.append(plain("COUPLING NUT", "brass", [(px + .004, py, pz), (px - .022, py, pz)], .013, 6))
                if up < 0 and not used:
                    out.append(revolve("COUPLING HEAD", col, [(0, .030), (.026, .028), (.032, .020), (.032, -.002), (0, -.002)], 18, "z").moved(t=(px + .010, py, pz + .019)))
        if used:
            continue
        A, B = np.array(a) + [.008, 0, 0], np.array(b) + [.008, 0, 0]
        P = helix(A - [.06, 0, .02], B - [.06, 0, -.02], .034, pick(6 if coupled else 8, 4, 1), 0.0, pick(62 if coupled else 88, 15, 5))
        P = np.concatenate([[A, A - [.03, 0, .002]], P, [B - [.03, 0, -.002], B]])
        out.append(tube("AIR HOSE", mat, P, .0075, pick(6, 3, 3)))
    return out


def shaft(t) -> list:
    """The gearbox behind the engine and the shaft to the rear axle, with its two joints."""
    if not X.near():
        return []
    a, b = np.array([-.55, 0, .81]), np.array([t.rx + .04, 0, t.zr + .01])
    d = b - a
    out = [plain("GEARBOX", "castiron", [(.10, 0, .84), (-.10, 0, .84), (-.45, 0, .82), (-.58, 0, .81)], [.25, .22, .16, .10], pick(20, 10, 5)), tube("SHAFT", "blackpaint", [a, b], .046, pick(16, 8, 4)),
           rbox("GEARBOX MOUNT", "castiron", (.09, 2 * t.ry - .018, .05), (-.32, 0, .80), 0, 0)]
    if K.close():
        for q in (.02, .98):
            c = a + d * q
            out += [rbox("SHAFT JOINT", "castiron", (.07, .13, .045), c, .008, 1), rbox("SHAFT JOINT", "castiron", (.07, .045, .13), c, .008, 1)]
    return out


def body(old):
    @drawn
    def make(v):
        t = T(v)
        m = Model([])
        got, spots = front(t) if not old else front_old(t, m)
        ps = [rails(t), springs(t), got, fenders(t), side_boxes(t), gangway(t), shaft(t), tail(t, m), feet(t)]
        m.parts += X.flat(ps)
        front_lamps(m, t, spots)
        if X.near():
            m.parts += X.flat(ram_feet(t))
        m.boxes = far_boxes(t)
        return m
    return make


def feet(t) -> list:
    """What the cab and the hood stand on: a plate over the wheels, rubber mounts."""
    H, x0, x1 = t.H, -.10, t.nose - .16
    if not X.near():
        return [rbox("FRONT PLATE", "chassis", (x1 - x0, 2 * H - .12, .01), ((x0 + x1) / 2, 0, 1.10), 0, 0)]
    out = [rbox("FRONT PLATE", "chassis", (x1 - t.arch - .02, 2 * H - .10, .008), ((x1 + t.arch - .02) / 2, 0, 1.098), 0, 0), rbox("FRONT BEAM", "chassis", (.10, 2 * t.ry - .03, .09), (x1 - .2, 0, 1.045), 0, 0)]
    hm = t.v.floor - .055 * (t.v.top - t.v.floor) - 1.100 + .003       # up to the cab's floor
    xb = t.back + .12                                                 # the beam under the cab's rear end, on two posts
    out += [rbox("CAB BEAM", "chassis", (.11, t.c + .36 + t.ry - .02, .034), (xb, (t.c + .36 - t.ry + .02) / 2, 1.0835), 0, 0), *[rbox("CAB BEAM", "chassis", (.09, .06, .072), (xb, s * (t.ry - .055), 1.0345), 0, 0) for s in BOTH]]
    for x in (xb, x1 - .10):
        for y in (t.c - .30, t.c + .30):
            out.append(revolve("CAB MOUNT", "rubber", [(0, 0), (.045, 0), (.054, hm / 2), (.045, hm), (0, hm)], pick(18, 8, 5), "z").moved(t=(x, y, 1.100)))
    return out


def ram_feet(t) -> list:
    """The low box between the rails the two lifting cylinders stand on."""
    x, z = foot_at(t.pin)
    r = .040
    y = t.ry - .012
    out = [rbox("LIFT FOOT", "chassis", (.16, 2 * y, .05), (x, 0, z - .095), .004 if K.close() else 0, 1)]
    for s in BOTH:
        out.append(X.slab("LIFT FOOT", "chassis", [(x - .10, z - .12), (x + .10, z - .12), (x + .10, t.z0 + .08), (x - .10, t.z0 + .08)], SIDE, *sorted((s * (y - .002), s * (y - .014))), 0))
        for q in BOTH:
            yy = s * RAM_Y + q * .052
            out.append(X.slab("LIFT EAR", "chassis", rounded([(x - .075, z - .075), (x + .075, z - .075), (x + .045, z + .035), (x - .045, z + .035)], [0, 0, .03, .03], pick(5, 2, 1)), SIDE, yy - .009, yy + .009, 0))
        out += X.pin("LIFT PIN", (x, s * RAM_Y, z), .072, .022, keeper=0)
    out += [p for s in BOTH for p in X.boss("HINGE EAR", (t.pin + HINGE, s * (t.ry - .030), HZ), .022, .075, .042, "castiron")]
    return out


def far_boxes(t):
    H = t.H
    return [((t.nose - .55, 2 * H, .66), ((t.nose + .55) / 2, 0, .775)), ((t.pin + HINGE - t.rx + 1.0, 2 * t.ry, .26), ((t.nose - .4 + t.rear) / 2, 0, .88)),
            ((-t.arch - t.rx - t.v.rear_r - .3, 2 * H - .04, .58), ((-t.arch + t.rx + t.v.rear_r) / 2, 0, .73)), ((1.2, 2 * H, .14), (t.rx, 0, 1.03)), ((.03, 2 * H - .12, .48), (t.rear + .015, 0, .84))]


# --------------------------------------------------------------------------------------------- what drives it
def hood_line(t, high, front):
    """The hood's upper edge seen from the side."""
    x0, x1 = -.30, t.nose - .02
    return [(x0, 1.128), (x1, 1.128), (x1 - .01, 1.128 + front), (x1 - .30, 1.128 + high * .92), (x0 + .25, 1.128 + high), (x0, 1.128 + high)]


def hood(t, high=.60, front=.30) -> list:
    y0, y1 = -t.H + .035, t.right - .035
    P = hood_line(t, high, front)
    r = [0, .05, .12, .35, 0, .05]
    n, g = pick(8, 4, 1), pick(5, 2, 1)
    if not X.near():
        return [X.slab("HOOD", "body", P, SIDE, y0, y1, 0)]
    M = X.cushion(P, r, SIDE, y0, y1, .045, n, g)
    x0, x1 = P[0][0], P[1][0]
    y = (y0 + y1) / 2
    if K.close():                                                     # the lid's seam on top and both sides, the opening in front
        q = rounded([(x0 + .06, 1.128 + .20), (x1 - .40, 1.128 + .20), (x1 - .40, 1.128 + high + .3), (x0 + .06, 1.128 + high + .3)], .04, 5)
        M = M - prism(X.groove(q), SIDE, y0 - .1, y0 + .006) - prism(X.groove(q), SIDE, y1 - .006, y1 + .1)
    holes = []
    a, b = y0 + .13, y1 - .13
    zs = [1.128 + .055 + .058 * i for i in range(4)]
    for z in zs:
        holes.append(rounded([(a, z - .017), (b, z - .017), (b, z + .017), (a, z + .017)], .015, pick(4, 1, 1)))
    for h in holes:
        M = M - prism(cross(h), FRONT, x1 - .055, x1 + .1)
    lv = (-.14, .50, 1.128 + .24, 1.128 + .47)
    pocket = prism(cross(rounded([(lv[0], lv[2]), (lv[1], lv[2]), (lv[1], lv[3]), (lv[0], lv[3])], .02, 3)), SIDE, y0 - .1, y0 + .045)
    M = M - pocket
    out = [X.true(solid("HOOD", "body", M, 32), X.Curve(P, r, SIDE, y0, y1, .045))]
    out.append(rbox("HOOD MESH", "dark", (.004, b - a + .02, .24), (x1 - .058, y, 1.128 + .14), 0, 0))
    out += X.louvres("HOOD VENT", lv[0] + .004, lv[1] - .004, lv[2] + .004, lv[3] - .004, 7, y0 + .004, -1, .038)
    if K.close():
        for x in (x0 + .20, x1 - .62):
            out += X.hinge((x, y1 - .06, 1.128 + high * .985 if x < .5 else 1.128 + high * .94), (1, 0, 0), (0, 0, 1), .09, .008, .026)
            out += [K.laid(p, K.against((x, y0 - .0005, 1.128 + .12), (0, -1, 0))) for p in (rbox("HOOD LATCH", "rubber", (.030, .085, .012), (0, .02, .006), .004, 1), rbox("HOOD LATCH", "zinc", (.040, .018, .016), (0, -.026, .008), .003, 1))]
        out += [K.laid(p, K.against((.62, y0 - .0005, 1.128 + .42), (0, -1, 0))) for p in K.sticker("warn", .11)]
        out += [rbox("HOOD GRIP", "blackpaint", (.02, .16, .012), (x0 - .016, y, 1.128 + high * .8), .004, 1), *[rbox("HOOD GRIP", "blackpaint", (.02, .02, .012), (x0 - .006, y + q * .07, 1.128 + high * .8), 0, 0) for q in BOTH]]
    return out


def hood_feet(t) -> list:
    """The strips of rubber the hood lies on, on the plate over the wheels."""
    y0, y1 = -t.H + .08, t.right - .08
    return [rbox("HOOD FOOT", "rubber", (.06, y1 - y0, .032), (x, (y0 + y1) / 2, 1.1155), 0, 0) for x in (t.arch + .10, t.nose - .24)]


def stack(t, x, y, old) -> list:
    """The silencer standing behind the hood in its shield full of holes, the pipe up beside the cab with its bend."""
    z0, top = 1.16, t.v.top - .02
    r, zs = .095, z0 + (1.0 if not old else 1.15)
    if not X.near():
        return [plain("SILENCER", "chassis", [(x, y, z0), (x, y, zs)], .11, 5), plain("EXHAUST", "steel", [(x, y, zs), (x, y, top - .1), (x - .06, y, top)], .05, 4)]
    n = pick(28, 12, 6)
    out = [revolve("SILENCER", "blackpaint" if not old else "castiron", [(0, z0 - .03), (r * .8, z0 - .03), (r, z0), (r, zs - .06), (r * .72, zs), (.056, zs + .03), (.056, zs + .07), (0, zs + .07)], n, "z").moved(t=(x, y, 0))]
    q = np.radians(np.linspace(0, 80, pick(9, 4, 2)))                  # up, then bent back to throw it over the trailer
    P = [(x, y, zs + .02), *[(x - .16 * (1 - math.cos(a)), y, top - .19 + .16 * math.sin(a)) for a in q], (x - .16 * .83 - .05, y, top - .02)]
    pipe = tube("EXHAUST", "steel", P, .046, pick(18, 9, 5))
    out.append(pipe)
    if K.close():
        out.append(plain("EXHAUST END", "dark", [np.array(P[-1]) + [-.0008, 0, 0], np.array(P[-1]) + [-.0016, 0, 0]], .041, 16))
        out += [revolve("PIPE CLIP", "zinc", [(.047, 0), (.052, 0), (.052, .028), (.047, .028)], 20, "z", closed=True).moved(t=(x, y, z)) for z in (zs + .035,)]
    # the shield: a sheet round its rear and outer half
    R, m_ = r + .030, pick(15, 6, 3)
    b = np.radians(np.linspace(95, 335, m_))
    zz = [z0 + .02, zs - .04]
    if K.close():
        O = [(R * q, z) for q, z in ((b[0], zz[0]), (b[-1], zz[0]), (b[-1], zz[1]), (b[0], zz[1]))]
        holes = [K.circle(R * q, z, .017, 7) for i, z in enumerate(np.arange(zz[0] + .06, zz[1] - .04, .062)) for q in np.arange(b[0] + .22 + (.17 if i % 2 else 0), b[-1] - .15, .36)]
        c = cross(O) - m3.CrossSection([h for h in holes])
        cols = []
        for i in range(m_ - 1):
            cols.append((c ^ m3.CrossSection([[(R * b[i], 0), (R * b[i + 1], 0), (R * b[i + 1], 5), (R * b[i], 5)]])).to_polygons())
        V, F, Nn, k = [], [], [], 0
        for ps in cols:
            if not ps:
                continue
            q = np.concatenate(ps)
            f = np.asarray(m3.triangulate(ps), int).reshape(-1, 3)
            th = q[:, 0] / R
            nn = np.stack([np.cos(th), np.sin(th), 0 * th], 1)
            V += [np.stack([R * np.cos(th), R * np.sin(th), q[:, 1]], 1), np.stack([(R - .003) * np.cos(th), (R - .003) * np.sin(th), q[:, 1]], 1)]
            F += [f + k, f[:, ::-1] + k + len(q)]
            Nn += [nn, -nn]
            k += 2 * len(q)
        from ..kit import Part
        out.append(Part("SHIELD", "chassis", np.concatenate(V) + [x, y, 0], np.concatenate(F), np.concatenate(Nn), "body"))
    else:
        o = np.array([(x + R * math.cos(q), y + R * math.sin(q)) for q in b] + [(x + (R - .004) * math.cos(q), y + (R - .004) * math.sin(q)) for q in b[::-1]])
        out.append(X.slab("SHIELD", "chassis", o, TOP, zz[0], zz[1], 0))
    out += [rbox("SILENCER FOOT", "chassis", (.16, .16, .05), (x, y, z0 - .045), 0, 0)]
    for z in (zz[0] + .015, zz[1] - .015):
        out += [rbox("SHIELD ARM", "chassis", (.05, .04, .02), (x - R * .93, y, z), 0, 0)]
    return out


def air(t, x, y) -> list:
    """The air cleaner with its bowl, the snorkel up to a cap."""
    z = 1.17
    if not X.near():
        return [plain("AIR CLEANER", "plastic", [(x, y, z), (x, y, z + .5)], .11, 5)]
    n = pick(26, 11, 5)
    out = [revolve("AIR CLEANER", "plastic", [(0, z), (.08, z), (.095, z + .02), (.095, z + .07), (.112, z + .08), (.112, z + .40), (.10, z + .43), (.05, z + .45), (.05, z + .50), (0, z + .50)], n, "z").moved(t=(x, y, 0)),
           tube("SNORKEL", "plastic", [(x, y, z + .46), (x, y, z + .86)], .044, pick(16, 7, 4)),
           revolve("AIR CAP", "plastic", [(0, z + 1.03), (.05, z + 1.02), (.09, z + .985), (.095, z + .96), (.095, z + .90), (.085, z + .885), (.05, z + .86), (0, z + .86)], n, "z").moved(t=(x, y, 0))]
    if K.close():
        out += [revolve("CLEANER CLIP", "zinc", [(.113, 0), (.116, 0), (.116, .022), (.113, .022)], 24, "z", closed=True).moved(t=(x, y, z + .20)), *[rbox("AIR SLOT", "dark", (.004, .010, .045), (0, 0, 0), 0, 0).moved(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]), (x + .0945 * math.cos(a), y + .0945 * math.sin(a), z + .93)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]]
    out.append(rbox("CLEANER FOOT", "chassis", (.14, .20, .045), (x, y, z - .024), 0, 0))
    return out


def shelf(t, x0, x1) -> list:
    """The plate behind the hood its silencer and cleaner stand on."""
    y0, y1 = -t.H + .04, t.right - .02
    out = [rbox("SHELF", "chassis", (x1 - x0, y1 - y0, .012), ((x0 + x1) / 2, (y0 + y1) / 2, 1.119), 0, 0)]
    if X.near():
        out += [rbox("SHELF", "chassis", (.04, .04, 1.114 - t.z1), (x0 + .04, y, (1.114 + t.z1) / 2), 0, 0) for y in (-t.ry + .05,)]
    return out


def mirror_post(t) -> list:
    """The right mirror on its post at the front corner."""
    x, y = t.nose - .16, -t.H + .10
    z = t.v.top - .40
    P = [(x, y, 1.13), (x, y, z - .12), (x + .03, y - .03, z)]
    out = [tube("MIRROR POST", "blackpaint", P if not X.near() else K.through(P, pick(.05, .2, 1)), .022, pick(12, 6, 3))]
    return out + glass(( x + .03, y - .03, z), -1)


def glass(at, s, small=True) -> list:
    """Two mirrors one over the other, looking back to the driver."""
    out, (x, y, z) = [], at
    for h, w, dz in ((.40, .19, -.24), (.18, .19, -.56)) if small else ((.40, .19, -.24),):
        q = K.against((x - .02, y, z + dz), (-1.0, -.32 * s, -.05))
        o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        out += [X.pressed("MIRROR", "plastic", o, .045, K.FLAT, -.065, 0, (.026, .005), pick(7, 3, 1), pick(4, 1, 1)).moved(*q), K.laid(X.slab("MIRROR GLASS", "chrome", rounded(K.grown(np.array(o), -.013), .035, pick(6, 2, 1)), K.FLAT, -.002, .0010, 0), q)] if X.near() else [K.laid(X.slab("MIRROR", "plastic", o, K.FLAT, -.06, 0, 0), q)]
    if X.near():
        out.append(tube("MIRROR ARM", "blackpaint", [(x + .045, y, z + .04), (x + .045, y, z - .68)], .010, pick(8, 4, 3)))
        out += [tube("MIRROR ARM", "blackpaint", [(x - .005, y, z), (x + .045, y, z)], .012, pick(8, 4, 3))]
    return out


@drawn
def diesel(v):
    t = T(v)
    xs = -.50
    out = [hood(t, *((.60, .30) if not t.old else (.56, .40))), shelf(t, xs - .17, -.29), stack(t, xs, -t.H + .20, t.old), air(t, xs, -t.H + .50), mirror_post(t)]
    if X.near():
        out += hood_feet(t)
        out.append(rbox("ENGINE MOUNT", "castiron", (.10, 2 * t.ry - .018, .05), (.42, 0, .815), 0, 0))
        out.append(rbox("ENGINE", "castiron", (.72, .52, .26), (.55, -.02, .92), .02 if K.close() else 0, 1))
        out.append(rbox("ENGINE PAN", "blackpaint", (.60, .36, .12), (.58, -.02, .74), .02 if K.close() else 0, 1))
    return out


@drawn
def electric(v):
    """Its battery stands where the engine's hood would be: a steel cabinet in two halves, orange cables, the charger's socket."""
    t = T(v)
    y0, y1, x0, x1 = -t.H + .035, t.right - .035, -.62, t.nose - .02
    z0, z1 = 1.128, 1.80
    P = [(x0, z0), (x1, z0), (x1 - .02, z0 + .28), (x1 - .26, z1 - .02), (x0 + .30, z1), (x0, z1)]
    if not X.near():
        return [X.slab("BATTERY", "chassis", P, SIDE, y0, y1, 0), *mirror_post(t)]
    r = [.03, .05, .10, .18, 0, .04]
    M = X.cushion(P, r, SIDE, y0, y1, .035, pick(8, 4, 1), pick(4, 2, 1))
    if K.close():
        for x in (x0 + .58, x0 + 1.16):
            M = M - prism(cross([(x - .003, 0), (x + .003, 0), (x + .003, 3), (x - .003, 3)]), SIDE, y0 - .1, y0 + .005) - prism(cross([(x - .003, z1 - .10), (x + .003, z1 - .10), (x + .003, 3), (x - .003, 3)]), SIDE, y0 - .1, y1 + .1) ^ m3.Manifold.cube((9, 9, 9), True)
    out = [X.true(solid("BATTERY", "chassis", M, 32), X.Curve(P, r, SIDE, y0, y1, .035))]
    y = (y0 + y1) / 2
    for i, x in enumerate((x0 + .06, x0 + .63, x0 + 1.21)):           # a pressed field in each part's side
        w = min(.46, x1 - .28 - x)
        o = np.array([(x, z0 + .10), (x + w, z0 + .10), (x + w, z1 - .14), (x, z1 - .14)])
        out.append(X.pressed("BATTERY PANEL", "chassis", o, .05, SIDE, y0 - .010, y0 + .01, (.008, 0), pick(5, 2, 1), pick(3, 1, 1)))
        if K.close():
            out += [K.laid(p, K.against((x + w / 2, y0 - .0104, z0 + .36), (0, -1, 0))) for p in K.sticker("warn", .13)] if i != 1 else []
            for a in (x + .05, x + w - .05):
                for z in (z0 + .14, z1 - .18):
                    out += X.screw((a, y0 - .010, z), (0, -1, 0), .012)
    if K.close():
        q = K.against((x0 + .86, y0 - .0104, z0 + .30), (0, -1, 0))
        out += [K.laid(p, q) for p in (X.slab("CHARGE LID", "plastic", rounded([(-.09, -.11), (.09, -.11), (.09, .11), (-.09, .11)], .025, 5), K.FLAT, 0, .030, .008), rbox("CHARGE LID", "plastic", (.05, .02, .02), (0, -.10, .036), .004, 1), rbox("CHARGE LAMP", "mark_green", (.09, .008, .004), (0, .135, .002), 0, 0))]
        for a in (y - .22, y, y + .22):                               # eyes to lift it out by
            out.append(plain("LIFT EYE", "zinc", [(x0 + .5 + .026 * math.cos(b), a, z1 + .024 + .026 * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .007, 6, closed=True))
    for i in range(3):                                                # the thick orange cables down behind it
        yy = y1 - .12 - .055 * i
        A = [(x0 + .02, yy, z0 + .34), (x0 - .07, yy, z0 + .33), (x0 - .10, yy, z0 + .20), (x0 - .10, yy, z0 - .02), (x0 - .05, yy, .98)]
        out.append(tube("POWER CABLE", "orange_plate", K.through(A, pick(.02, .02, .5)), .016, pick(10, 5, 3)))
        out += few(plain("CABLE GLAND", "plastic", [(x0 + .012, yy, z0 + .34), (x0 - .035, yy, z0 + .338)], .024, 8))
    out += [rbox("SHELF", "chassis", (.16, y1 - y0, .012), (x0 - .055, y, 1.119), 0, 0)] if not K.close() else []
    out += mirror_post(t)
    out += hood_feet(t)
    out.append(rbox("ENGINE MOUNT", "castiron", (.10, 2 * t.ry - .018, .05), (.42, 0, .815), 0, 0))
    out.append(revolve("MOTOR", "alu", [(0, -.42), (.20, -.42), (.215, -.40), (.215, .0), (.20, .02), (0, .02)], pick(26, 11, 5), "x").moved(t=(.62, 0, .87)))
    return out


# --------------------------------------------------------------------------------------------- the cab
YARD = C.Look(front=((.0, -.055), (.0, .06), (.0, .19), (.10, .945)), back=((1.0, .945), (1.0, -.055)), round_=(.05, .5, .30, .18, .06, .05), panes=((2, 3),),
              left=(("pane", .11, .50, .16), ("pane", .54, .94, .16)), right=(("pane", .11, .50, .30), ("pane", .54, .94, .30)), rear=0, posts=.062, frame="body", roof="body", over=(.10, .05, .02), high=.115, pad=False, mirrors=0, lamps=1, seat=.56)
YARD_OLD = C.Look(front=((.0, -.055), (.0, .12), (.02, .24), (.17, .94)), back=((1.0, .94), (1.0, -.055)), round_=(.05, .3, .06, .06, .05, .05), panes=((2, 3),),
                  left=(("pane", .13, .44, .28), ("pane", .50, .94, .36)), right=(("pane", .13, .50, .34), ("pane", .55, .94, .34)), rear=0, posts=.070, frame="body", roof="body", over=(.03, .05, .025), high=.085, pad=True, mirrors=0, lamps=1, seat=.55)
BEND = .13                              # how far the corners of today's screen stand back


def sliced(p, at, xs=-1e9):
    """A piece with an edge along every plane y = ``at`` (where it reaches before ``xs``): so it can be bent there."""
    V, N, F = [*map(np.asarray, p.V)], [*map(np.asarray, p.N)], p.T.tolist()
    for y0 in at:
        d = np.array([q[1] for q in V]) - y0
        d[np.abs(d) < 1e-6] = 0
        got, more = {}, []

        def mid(i, j):
            if (i, j) in got:
                return got[i, j]
            a, b = (i, j) if tuple(V[i]) <= tuple(V[j]) else (j, i)
            k = d[a] / (d[a] - d[b])
            q = V[a] + (V[b] - V[a]) * k
            q[1] = y0
            n = N[a] + (N[b] - N[a]) * k
            V.append(q), N.append(n / max(np.linalg.norm(n), 1e-9))
            got[i, j] = got[j, i] = len(V) - 1
            return len(V) - 1
        for f in F:
            if max(V[i][0] for i in f) <= xs:
                more.append(f)
                continue
            s = [np.sign(d[i]) for i in f]
            if min(s) >= 0 or max(s) <= 0:
                more.append(f)
                continue
            if 0 in s:
                k = s.index(0)
                a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
                e = mid(b, c)
                more += [[a, b, e], [a, e, c]]
                continue
            k = next(k for k in range(3) if s[k] != s[(k + 1) % 3] and s[k] != s[(k + 2) % 3])
            a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
            e, g = mid(a, b), mid(a, c)
            more += [[a, e, g], [e, b, c], [e, c, g]]
        F = more
    p.V, p.N, p.T = np.array(V), np.array(N), np.array(F, int)
    return p


def bend(m, f, deep, n) -> None:
    """The cab's front pressed round: its corners stand back, all that is there goes with them."""
    x1, x0, c, w = f.x(0) + .02, f.x(.52), f.c, f.w
    cuts = c + np.linspace(-w, w, n + 1)[1:-1] * .98

    def back(P):
        u = np.clip((P[:, 0] - x0) / (x1 - x0), 0, 1)
        s, ds = u * u * (3 - 2 * u), np.where((u > 0) & (u < 1), 6 * u * (1 - u), 0) / (x1 - x0)
        q = (P[:, 1] - c) / w
        return deep * q * q * s, deep * q * q * ds, deep * 2 * q / w * s
    for p in m.parts:
        if p.V[:, 0].max() < x0 or p.name.startswith(("SEAT", "BELT", "DOOR", "LEVER", "SWITCH", "ROOF LINING", "STEERING", "CONSOLE", "COLUMN", "PEDAL", "SCREEN HOUSING", "SCREEN PICTURE", "CAB FLOOR")):
            continue
        if np.ptp(p.V[:, 1]) < .24:                                    # a small thing goes along as it is
            b = back(p.V.mean(0)[None])[0][0]
            p.V = p.V - [b, 0, 0]
            continue
        sliced(p, cuts, x0)
        b, bx, by = back(p.V)
        p.V = p.V - np.stack([b, 0 * b, 0 * b], 1)
        N = np.stack([p.N[:, 0] / (1 - bx), p.N[:, 1] + p.N[:, 0] / (1 - bx) * by, p.N[:, 2]], 1)
        p.N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    m.lamps = [replace(q, at=(q.at[0] - float(back(np.array([q.at]))[0][0]), *q.at[1:])) for q in m.lamps]


def cab(look, deep):
    @drawn
    def make(v):
        f = C.Cab(v, look)
        if not X.near():
            m = C.far(v, f)
            return m
        m = C.close_(v, f)
        m.parts = [p for p in m.parts if p.name not in ("REAR SHELF", "AERIAL", *(("CAB ROOF", "CAB ROOF PAD", "ROOF GUTTER") if deep else ()))]
        rear = f.x(.8)                                                # (its lamps to the back stand on the roof, as things of their own)
        m.parts = [p for p in m.parts if not (p.name.startswith(("WORK LAMP", "LAMP BRACKET")) and p.V[:, 0].max() < rear)]
        m.lamps = [q for q in m.lamps if q.at[0] > rear]
        if K.close():                                                 # behind glass: the seat's sides as Normal has them
            s = Model([])
            with X.level("near"):
                C.seat(s, f.x(look.seat), f.c, f.z0 + .012 + .44)
            m.parts = [p for p in m.parts if p.name != "SEAT BOLSTER"] + [p for p in s.parts if p.name == "SEAT BOLSTER"]
        for p in m.parts:
            if p.name == "CAB FLOOR" and deep:                        # it ends before the front bends back
                p.V[:, 0] = np.minimum(p.V[:, 0], f.x(.13))
        back_door(m, v, f, bool(deep))
        m.parts += face(f, deep)
        if deep:
            bend(m, f, deep, pick(10, 4, 2))
            m.parts += lid(v, f, deep)
        zb = f.z(-.055)                                               # the frame it stands on its mounts with
        m.parts.append(rbox("CAB BASE", "blackpaint", (f.L - .24, 2 * f.w - .13, .05), (f.x(.5) - .05, f.c, zb + .0235), 0, 0))
        m.parts += outside(v, f, deep)
        x, y, z = C.roof_line(f)[0], f.c - f.w + .08, v.top           # (its aerial at two levels: a machine is as high from afar)
        m.parts.append(tube("AERIAL", "blackpaint", [(x + .09, y, z - .02), (x + .09, y, z + .03), (x + .02, y, z + .30)], [.014, .008, .003], pick(8, 4, 3)))
        if K.close():                                                 # its number in the fleet
            m.parts += X.written("T 27", .15, (f.x(.70), f.c + f.w + .0006, f.z(.075)), (0, 1.0, 0), mat="ink")
            if not deep:                                              # the black band over the screen with its five amber markers
                x = C.roof_line(f)[1]
                m.parts.append(rbox("ROOF BAND", "blackpaint", (.014, 2 * f.w - .10, .062), (x - .002, f.c, v.top - .046), .004, 1))
                m.parts += [rbox("ROOF MARKER", "lens_amber", (.022, .085, .030), (x + .012, f.c + (i - 2) * .27, v.top - .046), .008, 2) for i in range(5)]
        return m
    return make


def face(f, deep) -> list:
    """Below the screen: today a slot for air with its trim, in the nineties a pressed field; the washer's jets; a grip to clean the screen by."""
    out, x, c, w = [], f.x(0), f.c, f.w
    if deep:
        o = rounded([(c - .36, f.z(.095)), (c + .36, f.z(.095)), (c + .40, f.z(.135)), (c - .40, f.z(.135))], .028, pick(3, 1, 1))
        out += [X.slab("NOSE SLOT", "dark", o, FRONT, x - .003, x + .0068, 0)]
        if K.close():
            out += [rbox("NOSE SLAT", "greypaint", (.004, .70, .008), (x + .008, c, f.z(q)), 0, 0) for q in (.107, .122)]
    if K.close():
        z = f.z(.172)
        for s in BOTH:
            out.append(rbox("WASHER JET", "blackpaint", (.022, .022, .014), (f.front_at(z) + .008, c + s * .20, z), .003, 1))
            zs = f.z(.27), f.z(.52)
            P = [(f.front_at(zs[0]) - .02, c + s * (w - .012), zs[0]), (f.front_at(zs[0]) + .045, c + s * (w - .004), zs[0] + .03), (f.front_at(zs[1]) + .045, c + s * (w - .004), zs[1] - .03), (f.front_at(zs[1]) - .02, c + s * (w - .012), zs[1])]
            out.append(tube("SCREEN GRIP", "blackpaint", K.through(P, .045), .011, 6))
    return out


def lid(v, f, deep) -> list:
    """The roof of today's cab: its front bent as the screen, a deep edge, a black gap under it."""
    k, c = f.k, f.c
    (x0, x1), y = C.roof_line(f), f.w + k.over[2]
    z1 = v.top
    P = lambda e: [(x0 + e, c - y + e), (x1 - deep * .95 - e, c - y + e), (x1 + deep * .20 - e, c), (x1 - deep * .95 - e, c + y - e), (x0 + e, c + y - e)]          # noqa: E731
    r = [.09, .10, .9, .10, .09]
    out = [X.pressed("CAB ROOF", k.roof, P(0), r, TOP, z1 - k.high, z1, (.014, .050), pick(9, 4, 1), pick(6, 3, 1)),
           X.slab("ROOF GUTTER", "seal", rounded(P(.022), r, pick(6, 3, 1)), TOP, z1 - k.high - .016, z1 - k.high + .004, 0)]
    if K.close():                                                     # two pressed ribs along it
        out += [X.pressed("ROOF RIB", k.roof, [(x0 + .16, c + s * .20 - .05), (x1 - .30, c + s * .20 - .05), (x1 - .30, c + s * .20 + .05), (x0 + .16, c + s * .20 + .05)], .045, TOP, z1 - .02, z1 + .008, (0, .007), 6, 2) for s in BOTH]
    return out


def back_door(m, v, f, black=False) -> None:
    """The way in: an opening in the back at the left, a door that slides to the right before the fixed pane."""
    k, x, c, w = f.k, f.x(1.0), f.c, f.w
    z = f.z
    y1, y0 = c + w - .075, c + w - .075 - min(.66, w * .98)
    zb, zt = z(.03), z(.885)
    shell = next(p for p in m.parts if p.name == "CAB FRAME")
    i = m.parts.index(shell)
    M = manifold(shell)
    hole = rounded([(y0 + .02, zb + .02), (y1 - .02, zb + .02), (y1 - .02, zt - .02), (y0 + .02, zt - .02)], .05, pick(7, 3, 1))
    M = M - prism(cross(hole), FRONT, x - .1, x + .10)
    fixed = rounded([(c - w + .075, z(.34)), (y0 - .045, z(.34)), (y0 - .045, zt - .03), (c - w + .075, zt - .03)], .05, pick(7, 3, 1))
    look_back = K.plane((x, 0, 0), (0, -1.0, 0), (0, 0, 1.0))
    fix = K._ccw(np.asarray(fixed) * [-1, 1])
    M = M - prism(cross(X.less(fix, .0004)), look_back[0], -.1, .1).translate(tuple(look_back[1]))
    pts = f.side()
    line = X.Curve(pts, k.round_, SIDE, c - w, c + w, .045)
    if black:                                                         # the screen's surround is black, as are the posts beside it
        za, zb_ = z(.200), z(1.2)
        band = prism(cross([(f.front_at(za) - .105, za), (f.front_at(za) + .3, za), (f.front_at(zb_) + .3, zb_), (f.front_at(zb_) - .105, zb_)]), SIDE, c - w - .1, c + w + .1)
        m.parts[i] = X.true(solid("CAB FRAME", k.frame, M - band, 32), line)
        m.parts.insert(i, X.true(solid("SCREEN SURROUND", "gloss", M ^ band, 32), line))
    else:
        m.parts[i] = X.true(solid("CAB FRAME", k.frame, M, 32), line)
    m.parts += X.pane("REAR", fix, look_back)
    # the door: a frame of its own before the opening
    at = K.plane((x - .046, 0, 0), (0, -1.0, 0), (0, 0, 1.0))
    o = K._ccw(np.asarray(rounded([(y0 - .012, zb - .005), (y1 + .020, zb - .005), (y1 + .020, zt + .012), (y0 - .012, zt + .012)], .045, pick(6, 3, 1))) * [-1, 1])
    g = K._ccw(np.asarray(rounded([(y0 + .055, z(.25)), (y1 - .045, z(.25)), (y1 - .045, zt - .055), (y0 + .055, zt - .055)], .05, pick(7, 3, 1))) * [-1, 1])
    leaf = X.cushion(X.less(o), 0, at[0], -.036, 0, (0, .008), 1, pick(3, 1, 1)) - prism(cross(X.less(g, .0004)), at[0], -.2, .2)
    door = [solid("CAB DOOR", k.frame, leaf.translate(tuple(at[1])), 32), *X.pane("DOOR", g, at)]
    h = K.against((x - .046, y0 + .025, z(.30)), (-1, 0, 0))
    door += [K.laid(p, h) for p in (X.slab("DOOR HANDLE", "plastic", rounded([(-.020, -.11), (.020, -.11), (.020, .11), (-.020, .11)], .010, pick(3, 1, 1)), K.FLAT, .028, .044, pick(.005, 0, 0)), *few(rbox("DOOR HANDLE", "plastic", (.02, .03, .03), (0, .09, .014), 0, 0), rbox("DOOR HANDLE", "plastic", (.02, .03, .03), (0, -.09, .014), 0, 0)))]
    slide = -(y1 - y0) + .035
    for p in door:
        p.node = "door_fl"
    if v.doors == "open":
        door = [p.moved(t=(0, slide, 0)) for p in door]
    m.parts += door
    m.doors["door_fl"] = Door((x - .046, (y0 + y1) / 2, (zb + zt) / 2), "slide", (0.0, slide, 0.0))
    # its two rails
    for zz, high in ((zt + .038, .040), (zb - .030, .030)):
        m.parts.append(X.slab("DOOR RAIL", "alu" if zz > zt else "blackpaint", [(x - .001, zz - high / 2), (x - .001, zz + high / 2), (x - .052, zz + high / 2), (x - .052, zz - high / 2 + .018), (x - .046, zz - high / 2 + .018), (x - .046, zz + high / 2 - .006), (x - .010, zz + high / 2 - .006), (x - .010, zz - high / 2)] if K.close() else
                              [(x - .001, zz - high / 2), (x - .001, zz + high / 2), (x - .052, zz + high / 2), (x - .052, zz - high / 2)], SIDE, c - w + .05, c + w - .03, 0))
    ys = y1 + .045                                                    # the bar one holds on to
    m.parts.append(tube("CAB RAIL", "signal", K.through([(x + .002, ys - .02, z(.10)), (x - .075, ys - .02, z(.12)), (x - .085, ys - .02, z(.20)), (x - .085, ys - .02, z(.50)), (x - .075, ys - .02, z(.56)), (x + .002, ys - .02, z(.58))], pick(.03, .025, .4)), .014, pick(10, 5, 3)))


def outside(v, f, deep) -> list:
    """The left mirrors on their arm, a small rail over the screen."""
    c, w = f.c, f.w
    z = f.z(.90)
    x = f.front_at(z) - deep * .9 - .03
    y = min(c + w + .075, v.width / 2 + .02)
    out = [tube("MIRROR ARM", "blackpaint", K.through([(x - .06, c + w - .01, z - .05), (x + .05, c + w + .02, z), (x + .15, y, z)], pick(.02, .05, .3)), .013, pick(10, 5, 3))]
    return out + glass((x + .15, y, z), 1)


def mounts(look):
    inner = C.mounts(look)

    def at(v):
        got = inner(v)
        got.pop("post_l", None), got.pop("post_rear", None)
        return got
    return at


# --------------------------------------------------------------------------------------------- wheels
def rows(v):
    """The steered axle with one tyre each side, the driven one with two."""
    four = dict(v.n).get("all", 0) > 0
    return [(0.0, round((v.width - v.tyre_w) / 2 - .012, 4), True, True, four, False), (-v.wheelbase, round((v.width - v.rear_w) / 2 - .012, 4), False, False, True, True)]


LUG = [(.04, .30), (.42, .30), (.46, .62), (.40, 1.0), (.02, 1.0), (.06, .62)]


def truck_tyre(R, w, q, hidden=False, lugs=True) -> list:
    """A tyre for the yard: ribs round it, notches in its shoulders, a fat side wall with a step where it rubs. ``hidden`` = the inner one of two; ``lugs`` False = a
    trailer's: only ribs round it."""
    H, b = R - q, w / 2
    if not X.near():
        return [X.turned("TYRE", "rubber", [(R - .02, -.94 * b), (R - .02, .94 * b), (q, .80 * b)], 9, 45)]
    d, n = .016, pick(24 if hidden else 52 if lugs else 36, 20, 9)
    wall = [(q - .004, .72), (q + .012, .85), (q + .045, .91), (q + .30 * H, .985), (q + .59 * H, 1.0), (q + .62 * H, 1.014), (q + .66 * H, 1.012), (q + .68 * H, .985), (R - .020, .915)]
    if not K.close():
        wall = [wall[i] for i in (0, 2, 4, 8)]
    ribs = []
    if K.close():
        for v in (.56, .19):
            ribs += [(R - .001, v + .034), (R - d, v), (R - .001, v - .034)]
        edge = [(R - d, .80)] if not hidden else [(R - .001, .90), (R - .001, .80)]
    else:
        edge = [(R - .003, .84)]
    half = [(r, y * b) for r, y in [*wall, *edge, *([(R - .002, .795)] if K.close() and not hidden else []), *ribs]]
    out = [X.turned("TYRE", "rubber", [(r, -y) for r, y in half] + half[::-1], n, pick(38, 40, 45))]
    if K.close() and lugs and not hidden:                                      # the shoulders' lugs
        k = 38
        a = 2 * math.pi / k
        p = K.slab("TYRE LUG", "rubber", K._ccw(np.array([(-.30, .795), (.30, .795), (.34, .90), (.25, .945), (-.25, .945), (-.34, .90)]) * [a * R, b]), K.FLAT, -d - .004, 0, 0, angle=35)
        p.T = p.T[(p.V[p.T][:, :, 2] > -d - .0035).any(1)]
        lug = K._wrapped(p, R - .0012, lambda v: .030 * (np.abs(v) / b - .78).clip(0))
        out += [K._around(lug, k), K._around(lug.moved(np.diag([1, -1.0, 1])), k, a / 2)]
    return out


def shone(p, prof, n, angle=20):
    """A turned part that holes were cut in: its shine again as the lathe left it (``prof``: closed, [(radius, y)], turned with ``n`` sides)."""
    P = np.asarray(prof, float)
    d = np.roll(P, -1, 0) - P
    L = np.linalg.norm(d, axis=1)
    m = np.stack([d[:, 1], -d[:, 0]], 1) / L[:, None]
    m *= np.sign((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum())
    b = np.roll(m, 1, 0)                                              # at each corner: both sides' or, over a soft one, one between them
    soft = (b * m).sum(1) > math.cos(math.radians(angle))
    mid = (b + m) / np.maximum(np.linalg.norm(b + m, axis=1, keepdims=True), 1e-9)
    n0, n1 = np.where(soft[:, None], mid, m), np.where(np.roll(soft, -1)[:, None], np.roll(mid, -1, 0), m)
    a = np.arctan2(p.V[:, 2], p.V[:, 0])
    w = 2 * math.pi / n
    r = np.hypot(p.V[:, 0], p.V[:, 2]) * np.cos(np.mod(a, w) - w / 2) / math.cos(w / 2)
    Q, own = np.stack([r, p.V[:, 1]], 1), np.stack([p.N[:, 0] * np.cos(a) + p.N[:, 2] * np.sin(a), p.N[:, 1]], 1)
    t = np.clip(((Q[:, None] - P) * d).sum(2) / L ** 2, 0, 1)
    look = own @ m.T
    far = np.linalg.norm(Q[:, None] - P - t[..., None] * d, axis=2) + 1.0 * (look < .75)
    k = (far - .002 * look).argmin(1)                                 # (at a crisp corner: the side it looks along)
    ok = far[np.arange(len(k)), k] < .0012
    t = t[np.arange(len(k)), k][:, None]
    N = n0[k] * (1 - t) + n1[k] * t
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    p.N = np.where(ok[:, None], np.stack([N[:, 0] * np.cos(a), N[:, 1], N[:, 0] * np.sin(a)], 1), p.N)
    return p


def truck_rim(q, w, rear, mat="rim", sides=38) -> list:
    """The 22.5-inch steel wheel of ``wheels.steel_truck``, its rim and dish pressed with round bends and round enough for a picture close by."""
    ps = [p for p in steel_truck(q, w, K.close(), rear=rear) if p.name != "RIM"]
    b, n = w / 2 * .82, pick(sides, 20, 8)
    barrel = [(q + .016, b - .002), (q + .006, b + .003), (q - .012, b - .016), (q - .026, b - .045), (q - .040, b - .075), (q - .040, -b)]
    ps.append(revolve("RIM", "rim", barrel, n, angle=50))
    i, k = b - .085, b - (.165 if rear else .012)
    a, z = ([(q - .034, i), (q - .055, i - .012), (q - .085, i - .045), (.185, k)], [(.187, k - .012), (q - .092, i - .056), (q - .060, i - .026), (q - .040, i - .014)]) if rear else \
        ([(q - .034, i), (q - .050, i + .020), (q - .080, k - .014), (.190, k)], [(.187, k - .012), (q - .086, k - .028), (q - .058, i + .008), (q - .040, i - .012)])
    P = rounded([*a, (.105, k), (.105, k - .012), *z], [0, .016, .016, .012, 0, 0, 0, 0, 0, 0], 4) if K.close() else np.array([*a, (.105, k), (.105, k - .012), z[0], z[-1]])
    if not K.close():
        ps.append(revolve("RIM", "rim", P, n, closed=True, angle=50))
    else:
        M = manifold(revolve("RIM", "rim", P, n, closed=True, angle=50))
        for j in range(10):
            e = 2 * math.pi * (j + .5) / 10
            M = M - prism(cross(K.circle((q - .068) * math.cos(e), (q - .068) * math.sin(e), .022, 12)), SIDE, -.3, .3)
        ps.append(shone(solid("RIM", "rim", M, 20), P, n))
    for p in ps:
        if p.mat == "rim":
            p.mat = mat
    return ps


def wheel(mat):
    @drawn
    def make(v):
        R, w = v.tyre_r, v.tyre_w
        q = .286 * min(1.0, R / .52)
        ps = truck_rim(q, w, v.driven and w < .35, mat) if X.near() else []
        if not X.near():
            ps = [X.turned("RIM", "rim", [(0, w * .30), (q * .95, w * .34), (q * .95, w * .30), (0, w * .26)], 7)]
            ps[0].mat = mat
        return [truck_tyre(R, w, q), ps]
    return make


@drawn
def inner(v):
    R, w = v.tyre_r, v.tyre_w
    q = .286 * min(1.0, R / .52)
    b = w / 2 * .82
    if not X.near():
        return truck_tyre(R, w, q)
    return [truck_tyre(R, w, q, True), X.turned("RIM", "rim", [(q - .036, -b), (q + .008, -b), (q + .008, -b + .015), (q - .024, -b + .05), (q - .024, b - .03), (q - .036, b - .03)], pick(30, 12, 7))]


def truck_axle(v):
    """The port's cast axle; a steered one reaches into its wheels, where the pin stands they turn about."""
    m = W_.axle(v)
    if v.steered:
        m.parts = [p for p in m.parts if p.name != "HUB"]             # (it would turn into the tyre)
        y = v.track + v.wide - .03
        for s in BOTH:
            m.parts.append(tube("STEERING ARM", "castiron", [(0, s * (v.track - .06), 0), (0, s * y, 0)], .044, v.pick(14, 7, 4)))
            if v.near:
                m.parts.append(tube("STEERING PIN", "castiron", [(0, s * y, -.11), (0, s * y, .11)], .036, v.pick(14, 7, 4)))
    return m


# --------------------------------------------------------------------------------------------- the lifting plate
RAM_Y = .19


def foot_at(pin):
    return pin + .74, .475


def raised(lift: float) -> float:
    """How far the frame turns to lift the plate by so much, in degrees."""
    return math.degrees(math.asin(min(1.0, (lift + R_ARM * math.sin(E_ARM)) / R_ARM)) - E_ARM)


def arm_rig(v, base):
    x = v.arm[0]
    t = T(v)
    y = t.ry - .012

    def tip(p, at):                                                   # level, then against the trailer it carries
        return raised(p["lift"]) + math.degrees(math.asin(p["lift"] / LONG)) * math.cos(math.radians(p.get("turn", 0.0)))
    nodes = [Node("lift_frame", "Lifting frame", base, (x + HINGE, 0.0, HZ), "y", lambda p, at: -raised(p["lift"])), Node("plate", "Coupling plate", "lift_frame", (x, 0.0, PZ), "y", tip)]
    puts = [Put("port_lift", {"part": "frame", "sizes": (round(y, 3),)}, "lift_frame", (x + HINGE, 0.0, HZ)), Put("port_lift", {"part": "plate", "sizes": (round(y, 3),)}, "plate", (x, 0.0, TOP_Z))]
    fx, fz = foot_at(x)
    rams = [Ram("lift_" + s, f"Lifting cylinder, {n}", (base, (fx, q * RAM_Y, fz)), ("lift_frame", (x + .24, q * RAM_Y, .955)), .048) for q, s, n in ((1, "l", "left"), (-1, "r", "right"))]
    marks = [("plate", (x + a, b, TOP_Z)) for a in (-.45, .45) for b in (-.44, .44)]
    move = replace(MOVES[0], rest=DRIVES) if v.tool == "port_yard_trailer" else MOVES[0]      # so high that the trailer's legs are off the road
    return Rig([move], nodes, puts, rams, [], ("plate", (x, 0.0, TOP_Z)), marks)


def frame(v):
    """Two box girders side by side with a tube across the hinge, a plate on top to step on, the ears for the plate's pin. 0 = the hinge; it runs back."""
    (w,) = v.sizes
    zp, out = PZ - HZ, []
    low, top = [(-HINGE - .11, zp - .13), (-HINGE + .22, zp - .15), (-.35, -.10), (.06, -.055)], [(-HINGE - .11, zp - .055), (-HINGE + .30, zp - .055), (-.40, .105), (.06, .060)]
    for s in BOTH:
        y = s * (w - .075)
        for p in X.box("LIFT ARM", top, low, .085, .010, .008, .012, "chassis"):
            out.append(p.moved(t=(0, y, 0)))
        out += [p for q in BOTH for p in ear_(-HINGE, y + q * .050, zp)]
    out += X.boss("CROSS TUBE", (0, 0, 0), w - .038, .070, .044, "chassis") if K.close() else [tube("CROSS TUBE", "chassis", [(0, -w + .04, 0), (0, w - .04, 0)], .068, pick(16, 9, 5))]
    out.append(tube("HINGE PIN", "castiron", [(0, -w - .004, 0), (0, w + .004, 0)], .040, pick(16, 8, 4)))
    xr = -HINGE + .24
    if X.near():
        out.append(rbox("LIFT BEAM", "chassis", (.12, 2 * w - .20, .10), (xr + .13, 0, zp - .095), .004 if K.close() else 0, 1))
        for s in BOTH:
            for q in BOTH:
                yy = s * RAM_Y + q * .052
                out.append(X.slab("LIFT EAR", "chassis", rounded([(xr + .15, zp - .06), (xr + .10, zp - .15), (xr - .035, zp - .145), (xr - .045, zp - .085), (xr + .02, zp - .05)], .02, pick(4, 1, 1)), SIDE, yy - .009, yy + .009, 0))
            out += X.pin("LIFT PIN", (xr, s * RAM_Y, .955 - HZ), .072, .022, keeper=0)
        # the cover one walks on
        out.append(X.slab("LIFT COVER", "chassis", [(-.94, .112), (-.42, .112), (-.10, .088), (-.10, .094), (-.42, .118), (-.94, .118)], SIDE, -w + .06, w - .06, 0))
        if K.close():
            for x in np.arange(-.90, -.44, .06):
                for i, y in enumerate(np.arange(-w + .11, w - .08, .06)):
                    out.append(rbox("TREAD DOT", "chassis", (.024, .008, .003), (x, y, .1192), 0, 0))
    return out


def ear_(x, y, z):
    return [X.slab("PLATE EAR", "chassis", rounded([(x - .11, z - .10), (x + .17, z - .10), (x + .055, z + .055), (x - .055, z + .055)], [0, 0, .05, .05], pick(6, 2, 1)), SIDE, y - .009, y + .009, 0)]


def plate_(v):
    """The plate itself: 0 = the middle of the king pin at its upper side. Its rear opens in a V with sloping lips; the jaw, the grip that opens it; grease."""
    (w,) = v.sizes
    zp, w_mid = PZ - TOP_Z, w - .075
    n = pick(40, 16, 7)
    R = .465
    a = np.radians(np.linspace(-118, 118, n))
    rim = [(R * math.cos(q), R * math.sin(q) * .955) for q in a]
    ye, yi = .405, .195
    back = -.46
    slot = [(back, yi + .02), (-.10, .052)]
    throat = [(.030 * math.cos(q), .030 * math.sin(q)) for q in np.radians(np.linspace(90, -90, pick(12, 6, 3)))]
    o = [*rim, (back, ye - .05), *slot, *throat, *[(x, -y) for x, y in slot[::-1]], (back, -ye + .05)]
    o = X.lean(np.array(o)) if K.close() else np.array(o)
    if not X.near():
        return [X.slab("COUPLING PLATE", "greased", o, TOP, -.05, 0, 0), *[rbox("PLATE FOOT", "castiron", (.12, .10, .13), (0, s * .30, -.10), 0, 0) for s in BOTH]]
    out = [X.slab("COUPLING PLATE", "castiron", o, TOP, -.036, -.0008, pick(.005, 0, 0), seg=1, both=False)]
    hole = m3.CrossSection([K.circle(.0, 0, .115, 32)])
    face = (cross(K.grown(o, -.02)) - hole.offset(0, ROUND, 2.0, 24))
    ps = [np.asarray(p) for p in face.simplify(.001).to_polygons()]
    T_ = np.asarray(m3.triangulate(ps), int).reshape(-1, 3)
    q = np.concatenate(ps)
    from ..kit import Part
    out.append(Part("PLATE GREASE", "greased", np.concatenate([q, np.full((len(q), 1), 0.0)], 1), T_, np.tile((0, 0, 1.0), (len(q), 1)), "body"))
    if K.close():
        c = [(.115 * math.cos(b), .115 * math.sin(b)) for b in np.radians(np.linspace(-140, 140, 26))]
        out.append(X.slab("JAW RING", "worn", [*c, *[(x * .72, y * .72) for x, y in c[::-1]]], TOP, -.02, -.0002, 0))
        for b in np.radians((0, 55, -55, 100, -100)):                 # the grease grooves
            g = np.array([(.17, -.006), (.40, -.006), (.40, .006), (.17, .006)]) @ np.array([[math.cos(b), math.sin(b)], [-math.sin(b), math.cos(b)]])
            out.append(X.slab("GREASE GROOVE", "grease", g, TOP, .0001, .0004, 0))
    skirt = X.shifted(np.array(rim), 0)
    ring = cross(np.array([*rim, (back, ye - .05), (back, -ye + .05)]))
    out.append(solid("PLATE RIM", "castiron", prism(ring - ring.offset(-.016, ROUND, 2.0, 32) - m3.CrossSection([[(back - .1, -.36), (back + .06, -.36), (back + .06, .36), (back - .1, .36)]]), TOP, -.075, -.034), 34))
    for s in BOTH:
        out += [p.moved(t=(0, s * w_mid, 0)) for p in [X.slab("PLATE POST", "castiron", rounded([(-.13, -.036), (.13, -.036), (.055, zp - .045), (-.055, zp - .045)], [0, 0, .05, .05], pick(6, 2, 1)), SIDE, -.028, .028, pick(.004, 0, 0))]]
        out += X.pin("PLATE PIN", (0, s * w_mid, zp), .072, .026, keeper=s, side=(s,))
        # the lips that lead a trailer in
        lip = X.slab("PLATE LIP", "worn", K._ccw(np.array([(back + .004, s * (yi + .025)), (back + .004, s * (ye - .055)), (back - .16, s * (ye - .08)), (back - .16, s * (yi + .055))])), TOP, -.020, 0, 0)
        k = math.radians(20)
        R3 = np.array([[math.cos(k), 0, -math.sin(k)], [0, 1, 0], [math.sin(k), 0, math.cos(k)]])
        p0 = np.array([back + .004, 0, 0])
        out.append(lip.moved(R3, p0 - R3 @ p0 + [0, 0, -.004]))
        out.append(X.slab("PLATE RIB", "castiron", [(-.40, -.034), (.36, -.034), (.30, -.062), (-.34, -.062)], SIDE, s * .165 - .007, s * .165 + .007, 0))
    out.append(rbox("JAW CASE", "castiron", (.22, .24, .040), (.10, 0, -.056), .006 if K.close() else 0, 1))
    out += [tube("JAW GRIP", "steel", K.through([(.06, .10, -.062), (.06, .36, -.062), (.05, .52, -.060), (.02, .60, -.052)], pick(.03, .1, .5)), .009, pick(8, 4, 3))]
    if K.close():
        a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
        out.append(plain("JAW GRIP", "steel", [(.02 + .030 * math.cos(b), .63 + .034 * math.sin(b), -.050) for b in a], .007, 6, closed=True))
        out += [p for x, y in ((.30, .22), (.30, -.22), (-.30, .30), (-.30, -.30), (.12, .36), (.12, -.36)) for p in [X.turned("BOLT HOLE", "dark", [(0, 0), (.013, 0), (.013, .0006), (0, .0006)], 10).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, .0))]]
    return out


@drawn
def lifting(v):
    return frame(v) if v.part == "frame" else plate_(v)


MOVES = (Move("lift", "Plate lifted", 0.0, RISE, "m", .01, 0.0),)
WASKS = ("tyre_r", "tyre_w", "tyre", "driven")
BASKS = ("rear", "nose", "under", "floor", "deck", "seat", "room", "arm", "wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "swing", "clear", "place", "top", "drive", "tool")
DASKS = ("rear", "nose", "seat", "room", "arm", "wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "clear", "place", "top")


def _place(i, label, look, deep, weight):
    return Place(i, label, cab(look, deep), weight=weight, asks=("floor", "top", "seat", "room", "doors", "width"), mounts=mounts(look), gives=("roof", "door"))


def _run(i, label, wheel_, weight):
    return Run(i, label, None, weight=weight, asks=(*("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer"), "n"), wheels=rows, steers=("front",), angle={"front": 40.0}, shapes={"wheel": wheel_, "tyre": "port_truck_inner", "axle": "port_truck_axle"})


MODULES = (
    Body("port_tractor", "Yard tractor", body(False), weight=5, asks=BASKS), Body("port_tractor_old", "Yard tractor of the nineties", body(True), weight=1, asks=BASKS),
    _place("port_tractor_cab", "Cab at the left, bent screen, door in its back", YARD, BEND, 5), _place("port_tractor_cab_old", "Cab at the left, of the nineties", YARD_OLD, 0.0, 1),
    Drive("port_tractor_diesel", "Diesel", diesel, weight=4, asks=DASKS, gives=("engine",)), Drive("port_tractor_electric", "Electric", electric, weight=2, asks=DASKS, gives=("battery",)),
    Shape("port_truck_axle", "Truck axle", truck_axle, asks=("track", "r", "driven", "steered", "wide")),
    _run("port_tractor_run", "One in front, two behind each other's side", "port_truck_wheel", 4), _run("port_tractor_run_old", "The same, painted rims", "port_truck_wheel_old", 1),
    Shape("port_truck_wheel", "Truck wheel", wheel("rim"), asks=WASKS), Shape("port_truck_wheel_old", "Truck wheel, painted", wheel("white"), asks=WASKS), Shape("port_truck_inner", "Truck wheel, the inner one", inner, asks=WASKS),
    Shape("port_coil", "Coiled hose to the trailer", coil, budget=(1500, 420, 40), asks=("points", "part")),
    Shape("port_lift", "Lifting frame and coupling plate", lifting, asks=("part", "sizes")),
    Arm("port_plate", "Coupling plate that lifts", None, weight=1, asks=("arm", "wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "rear", "nose", "seat", "room", "clear", "tool"), rig=arm_rig, moves=MOVES, head="plate"))
