"""How a loader crane is drawn (task 0883j): real pieces that lie before and behind each other, each where its numbers (``_numbers.py``) put it.

The booms are drawn lying along x and then laid on their pins (:class:`Lay`): x = along the boom, y = to its left, z = up from it. The whole arm stands
in the plane of the booms and is turned about the slewing axis at the end.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import manifold3d as m3
import numpy as np

from . import _numbers as N
from ..chassis._kit import Bench
from ._tools import LINKS, TOOLS, bow, pin_out, rbox, turned, whole
from ..kit import LEVEL, FRONT, SIDE, bar, circle, cross, join, plate, prism, revolve, rounded, solid, tube
from ..parts import FR_LETTERS, FR_SWOOSH, _path, fr_badge, lamp_box, seat

CLEAR, REAR, BEFORE = .36, .46, .30      # a leg that hangs stays this far above the road; the second pair: this far before the frame's end, this far before the bumper
BACK = .47                              # a seat's back behind its middle
SEAT, CABIN = .52, .86                  # how wide the high seat (with its rails) and the cabin are
CAB_HIGH = 1.62
OVER = .35                              # what hangs over the bed stays this far above the frame
LAID = ("magnet", "basket")             # taken off for the road: the hook is there
UP = ("seat", "stand", "cabin")         # worked from a place beside the column that turns with it
FREE = .024                             # a stowed hook lies at least this far from the boom (2 cm, and what round shapes differ between the levels)
SPIN = np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])               # a quarter turn about its own swivel: the hook lies flat


def rot(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


@dataclass(frozen=True)
class End:
    """The end of a boom with extensions, in the boom's own axes: ``x`` along it, its cylinders on the upper side."""
    lay: object
    w: float                            # to the side
    pin: tuple                          # what the hook hangs on (x, z)
    k: float
    heads: list                         # (x from, x to, z of its lower side), the thickest first
    box: float                          # z of the box's own lower side
    half: float                         # half the width of its last head

    def low(self, x0, x1) -> float:
        """The lowest thing between two places along it."""
        return min([z for a, b, z in self.heads if b >= x0 and a <= x1] + [self.box if x0 < self.heads[0][0] else 0.0])


class Lay:
    """A boom's own axes laid on the plane of the booms: ``o`` = where its pin is, ``a`` = its angle."""
    def __init__(self, o, a):
        self.o, self.a, self.R = o, a, rot(a)

    def on(self, *parts) -> list:
        return [p.moved(self.R, (self.o[0], 0, self.o[1])) for p in parts]

    def at(self, x, z) -> tuple:
        return N.along(self.o, self.a, x, z)

    def p3(self, x, y, z) -> tuple:
        u, w = self.at(x, z)
        return u, y, w


def badge(side, h, close):
    """Our mark on the boom; a flat one in Normal."""
    if close:
        return fr_badge((0, 0, 0), (0, side, 0), h)
    c = h * .62 / 242
    out = [rbox("BADGE", "gloss", (h * 1.22, h * .10, h), (0, side * h * .05, 0), 0, 0)]
    for mat, d in (("mark_green", FR_SWOOSH), ("chrome", FR_LETTERS)):
        out += [plate("BADGE", mat, (q + [-158.25, 121]) * [-c * side, c], SIDE, *sorted((side * h * .09, side * h * .13))) for q in _path(d, 2)]
    return out


def cs_of(P):
    return cross(np.asarray(P, float))


def outline(cs) -> np.ndarray:
    return max(cs.to_polygons(), key=len)


def hull(*circles) -> np.ndarray:
    """The outline round some circles (x, z, r): a link, a lug."""
    pts = np.concatenate([circle(x, z, r, 32) for x, z, r in circles])
    return outline(m3.CrossSection.hull_points([tuple(p) for p in pts]).simplify(.0008 if LEVEL[0] == "close" else .0025))


def section(w, h, seg=2, near=True):
    """Six-sided, narrow below: it cannot turn in the next one."""
    P = [(-w * .5, h * .22), (-w * .30, h * .5), (w * .30, h * .5), (w * .5, h * .22), (w * .5, -h * .16), (w * .20, -h * .5), (-w * .20, -h * .5), (-w * .5, -h * .16)]
    return rounded(P, min(.02, w * .09), seg) if near and LEVEL[0] == "close" else np.array(P) if near else np.array([(-w * .5, h * .25), (-w * .25, h * .5), (w * .25, h * .5), (w * .5, h * .25), (w * .2, -h * .5), (-w * .2, -h * .5)])


class Work:
    """One crane while it is drawn. A crane that differs says so here, or draws a piece of its own (``timber.py``, ``brick.py``, the vans')."""
    wide = 1.25                                                        # half the truck's width: nothing folded stands outside
    under = -.30                                                       # how far its studs go down along the frame; None = it stands on a floor
    tank = True                                                        # its oil tank hangs on the frame below it
    plan = staticmethod(N.plan)                                        # where everything stands
    legs_at = (-1, 1)                                                  # a support leg on the right (-1), on the left (1)

    def __init__(self, v, lean=0):
        self.setup(v)
        self.v, self.p, self.b = v, self.plan(v), Bench(v)
        self.S = self.p.S
        k = self.k = self.S.s
        self.j = self.S.j                                              # how large the linkage is
        self.inside = N.asked(v, "hoses") == "inside"
        self.group: list = []                                          # (which piece of the crane, from, to in ``arm``): the test that nothing goes through anything
        self.arm: list = []                                            # what stands in the plane of the booms
        self.lit: list = []
        # across the boom (metres from the plane of the main boom)
        self.half = (.10 * k + .01) * self.S.broad                                      # the main boom
        self.cheek = self.half + .012 + .004
        self.fork = .030 * k                                           # how thick the fork's and the links' plates are
        self.links = self.cheek + self.fork + .004
        self.past = self.links + self.fork + .015
        self.bw, self.bh = (.25 * k + .01) * self.S.broad, .36 * k + .02                # the outer boom's box
        self.off = self.past + self.bw / 2 + .008         # it folds up beside the main boom
        tool = N.asked(v, "tool", "hook")
        if v.pose == "bed" and v.crane_at != "rear":                    # a broad one is turned a little further, so that nothing lies beside the bed
            q, y = .46 * k, self.p.side + self.off - self.wide + .03
            beside = self.bw / 2 + (2 * (.10 * q + .008) + 2 * (.016 + .06 * q + .02) + .25 * q + (.10 if tool in N.TURNED else .03) if self.p.jib else .24 * k + .02 if tool == "winch" else .10 if tool in N.TURNED else 0)
            hangs = 0 if self.p.jib or tool in LAID else .75 * N.tool_scale(self.S) if tool in N.TURNED else .15
            more = max(math.asin(min(.35, max(0.0, y + beside) / (self.S.main + .2))), math.asin(min(.35, max(0.0, y + hangs) / (self.S.main + self.S.outer - .8))))
            self.p = replace(self.p, turn=self.p.turn + more)
        # the beams of the support legs
        self.tw, self.th = (.17 * k + .02) * self.S.broad, .22 * k + .03
        self.leg_r = .065 * k + .010
        self.zc = .02 + self.th / 2
        self.pad = .13 * k + .05                                       # a leg's foot
        self.y_in = self.wide - self.pad                               # the legs pushed in: nothing outside the truck
        self.front = max(self.past + self.leg_r, self.tw / 2 + .05)    # x of the front beam before the slewing axis
        # before the slewing axis: the front leg's foot, and the column that leans that way when the boom lies over the bed
        self.ahead = max(self.front + self.pad, self.front + self.tw / 2 + .015, .53 * k + .015)
        wide = CABIN if v.control == "cabin" else SEAT
        self.seat_w = self.cheek + .022 + .012 * k + .02 + wide / 2     # the seat stands beside the column, clear of it
        if v.control in UP:
            self.ahead = max(self.ahead, self.seat_w + wide / 2 + .01)
            if v.pose == "bed" and v.crane_at != "rear":                # turned over the bed its place stands behind it, towards the cab
                a = abs(self.p.turn - math.pi)
                self.ahead = max(self.ahead, (BACK - self.seat_u()) * math.cos(a) + (self.seat_w + wide / 2) * math.sin(a) + .01)
            elif v.pose == "work":            # … and at work, wherever it turns, it stays behind the cab
                a = self.p.turn
                self.ahead = max(self.ahead, *(x * math.cos(a) - w * math.sin(a) + .02 for x in (self.seat_u() - BACK, self.seat_u() + .52) for w in (self.seat_w - wide / 2, self.seat_w + wide / 2)))
        self.sheave = .055 * k + .02                                   # the rope runs over this at the boom's end
        self.hung, self.jib_at = [], (0, 0)
        # with much on it a crane leaves out its smallest things (1), then its broken edges (2), so that it need not be thinned
        self.lean = lean
        self.fine = v.close and lean < 2                               # not while the small jib is drawn: its edges and holes are too small to see
        self.up = N.asked(v, "bed_floor", 0.0) if self.under is not None else 0.0      # it stands on beams so high above the frame
        if self.up:
            self.under -= self.up
        self.zs = .02 + self.th + .24 * k                              # where the column begins to turn

    def setup(self, v) -> None:
        """What a crane sets before anything is worked out."""

    # -------------------------------------------------------------- simple pieces
    def add(self, *parts):
        self.arm += [q for p in parts for q in (p if isinstance(p, list) else [p])]

    def base(self, *parts):
        self.b.out += [q for p in parts for q in (p if isinstance(p, list) else [p])]

    def bev(self, near=.005):
        return near if self.fine else 0.0

    def flat(self, name, mat, P, w, t, holes=(), bevel=None):
        """A plate in the plane of a boom, its middle ``w`` to the side."""
        return plate(name, mat, P, SIDE, w - t / 2, w + t / 2, min(self.bev(.004) if bevel is None else bevel, t * .3), holes=holes if self.v.near else ())

    def two(self, name, mat, P, w, t, holes=()):
        return [self.flat(name, mat, P, s * w, t, holes) for s in (1, -1)]

    def disc(self, name, mat, x, z, r, w0, w1, ch=.004, n=None):
        n = n or self.v.pick(32, 10, 6)
        ch = ch if self.v.close else 0
        prof = [(0, w0), (r - ch, w0), (r, w0 + ch), (r, w1 - ch), (r - ch, w1), (0, w1)] if ch else [(0, w0), (r, w0), (r, w1), (0, w1)]
        return revolve(name, mat, prof, n, "y", 40).moved(t=(x, 0, z))

    def pin(self, x, z, r, w):
        """A pin through a joint: its two ends, held by a small plate with a bolt."""
        v = self.v
        if not v.near:
            return []
        out = [self.disc("PIN", "steel", x, z, r, -w, w, .006, v.pick(28 if self.fine and not self.lean else 16, 8, 6))]
        if v.close and not self.lean:
            for s in (1, -1):
                out.append(rbox("PIN KEEPER", "galv", (r * 2.0, .008, r * .55), (x + r * .9, s * (w - .012), z), 0, 0))
                out.append(self.disc("PIN BOLT", "steel", x + r * 1.65, z, r * .20, *sorted((s * (w - .012), s * (w + .004))), 0, 6))
                out.append(self.disc("GREASE NIPPLE", "steel", x, z, .007, *sorted((s * w, s * (w + .014))), 0, 6))
        return out

    def rod(self, name, mat, a, b, r, n=None):
        return tube(name, mat, [a, b], r, n or self.v.pick(20, 10, 4))

    def ram(self, a, b, r, w, shut, name="CRANE CYLINDER", barrel="chassis", eye=1.35, below=False):
        """A cylinder from pin ``a`` to pin ``b`` (u, z): barrel, gland, bright rod, both eyes, oil pipe."""
        v = self.v
        L = math.dist(a, b)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        q = Lay(a, ang)
        end = shut - r * 2.3
        if not v.near:
            self.add(q.on(tube(name, barrel, [(0, w, 0), (end, w, 0)], r, 5, caps=False)))
            if L - end > r * 3:
                self.add(q.on(tube("CYLINDER ROD", "chrome", [(end, w, 0), (L, w, 0)], r * .6, 4, caps=False)))
            return
        n = v.pick(32, 10, 6)
        c = .004 if v.close else 0
        prof = [(0, r * .7), (r * .8, r * .7), (r, r * 1.1), (r, end - r * .9)]
        if v.close:
            prof += [(r * 1.09, end - r * .9 + c), (r * 1.09, end - c), (r * 1.05, end), (r * .66, end), (r * .64, end + r * .10), (0, end + r * .10)]
        else:
            prof += [(r * 1.09, end - r * .9), (r * 1.09, end), (0, end)]
        body = revolve(name, barrel, prof, n, "x", 30).moved(t=(0, w, 0))
        rod = revolve("CYLINDER ROD", "chrome", [(0, end - .01), (r * .60, end - .01), (r * .60, L - r * .6), (0, L - r * .6)], n, "x", 30).moved(t=(0, w, 0))
        t = r * eye
        eyes = [self.disc("CYLINDER EYE", barrel, x, 0, r * 1.02, w - t / 2, w + t / 2, .005, v.pick(28, 8, 6)) for x in (0, L)]
        self.add(q.on(body, rod, *eyes))
        if below:                                                          # (no room for a pipe beside it)
            return
        if v.close:
            pipe = [(r * 1.6, w, r * 1.02), (r * 1.6, w, r * 1.35), (end - r * 1.6, w, r * 1.35), (end - r * 1.2, w, r * 1.02)]
            self.add(q.on(tube("CYLINDER PIPE", "galv", pipe, .009, 8), *(rbox("CYLINDER PORT", barrel, (.045, .045, .03), (x, w, r * 1.05), .004, 1) for x in (r * 1.6, end - r * 1.3))))
        elif self.k > .8:
            self.add(q.on(tube("CYLINDER PIPE", "galv", [(r * 1.8, w, r * 1.25), (end - r * 1.2, w, r * 1.25)], .010, 5)))

    def hose(self, pts, r=.012, mat="dark", spline=4, name="HOSE"):
        if self.v.near:
            self.add(tube(name, mat, pts, r, self.v.pick(6 - self.lean, 4, 4), spline=self.v.pick(spline - self.lean, 1, 0)))

    def slack(self, a, b, more=1.25, side=(0, 0, -1.0)):
        """A hose's way from a to b that is ``more`` times as long as it need be: it hangs out to ``side``."""
        a, b, s = np.asarray(a, float), np.asarray(b, float), np.asarray(side, float)
        d = np.linalg.norm(b - a)
        sag = d * math.sqrt(max(0.0, 3 / 8 * (more - 1)))
        return [tuple(a + (b - a) * t + s * sag * 4 * t * (1 - t)) for t in (0, .17, .5, .83, 1)]

    # -------------------------------------------------------------- the whole
    def make(self):
        self.stand()
        self.legs()
        self.second()
        if self.tank:
            self.supply()
        self.does("column", self.column)
        self.does("main", self.main_boom)
        self.does("knuckle", self.knuckle, Lay(self.p.p1, self.p.a), self.S.main, Lay(self.p.p2, self.p.b), self.p.rel, self.k, 0.0, self.half, self.past)
        tip = self.does("outer", self.outer_boom)
        self.does("hung", self.hang, tip)
        self.does("seat", {"remote": self.remote, "levers": self.levers, "seat": self.high_seat, "stand": self.high_seat, "cabin": self.high_seat, "none": lambda: None}[self.v.control])
        self.far_shape()
        return self.finish()

    def does(self, name, draw, *args):
        """Draws one piece of the crane and notes which parts it is."""
        i = len(self.arm)
        got = draw(*args)
        self.group.append((name, i, len(self.arm)))
        return got

    def finish(self):
        c, s = math.cos(self.p.turn), math.sin(self.p.turn)
        R, t = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), (0, self.p.side, 0)
        back = np.array([-self.ahead, 0, 0])
        b = self.b
        b.out = [q.moved(t=back) for q in b.out] + [q.moved(R, np.asarray(t) + back) for q in self.arm]
        b.far = [q.moved(R, np.asarray(t) + back) for q in b.far]
        for p, lamp in self.lit:
            at = R @ np.asarray(lamp.at) + t + back
            b.out.append(p.moved(R, np.asarray(t) + back))
            b.lamps.append(replace(lamp, at=tuple(float(x) for x in at), aim=tuple(float(x) for x in R @ np.asarray(lamp.aim))))
        return b.done()

    def far_shape(self):
        """Twenty-four triangles: the column and both booms as square bars."""
        p, k = self.p, self.k
        tip = p.tip
        for a, b, w, h in (((.0, .0), (p.p1[0], p.p1[1]), 0.0, .24 * k), ((p.p1[0], p.p1[1]), p.p2, 0.0, .20 * k), (p.p2, tip, -self.off, .24 * k)):
            self.b.far.append(tube("CRANE FAR", "body", [(a[0], w, a[1]), (b[0], w, b[1])], h, 4, caps=False))


    # -------------------------------------------------------------------------------------------------- what stands on the frame
    def stand(self):
        v, k, b = self.v, self.k, self.base
        tw, th, zc, xf = self.tw, self.th, self.zc, self.front
        L = 2 * (self.y_in - self.leg_r - .03)
        t = .012 + .006 * k
        ring = lambda w, h: rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .018 if v.close else 0, 2)                  # noqa: E731
        for x in (xf, 0.0):                                                # two tubes side by side: one beam runs in each
            P = ring(tw / 2, th / 2)
            if v.near:
                b(plate("LEG TUBE", "body", P, SIDE, -L / 2 + .006, L / 2 - .006, self.bev(.003), holes=(ring(tw / 2 - t, th / 2 - t),)).moved(t=(x, 0, zc)))
            else:
                b(rbox("LEG TUBE", "body", (tw, L, th), (x, 0, zc), 0, 0))
            if v.near:                                                     # collars at both ends, where the beam comes out
                for s in (1, -1):
                    b(plate("LEG TUBE COLLAR", "body", ring(tw / 2 + .012, th / 2 + .012), SIDE, s * L / 2 - .05, s * L / 2, 0.0 if self.lean else self.bev(.003), holes=(ring(tw / 2 - t, th / 2 - t),)).moved(t=(x, 0, zc)))
            far = 1 if x else -1                                           # the end no beam comes out of is shut, with a hole for the hand
            if v.near:
                b(plate("LEG TUBE COVER", "body", ring(tw / 2 - t, th / 2 - t), SIDE, -.006, .006, holes=(circle(0, 0, .035 * k + .01, 24),) if v.close else ()).moved(t=(x, far * (L / 2 - .035), zc)))
        y0 = self.p.side
        # the housing between the tubes, the slewing ring's drum on it, two rack cylinders across
        mid = xf / 2
        wide = xf + tw
        hz = .02 + th
        b(rbox("CRANE BASE", "body", (wide - .02, .86 * k + .22, th * .86), (mid, y0 * .7, zc), .02, v.pick(3, 1, 0)))
        b(rbox("CRANE BASE PLATE", "body", (max(.60 * k, wide * .8), .74 * k, .035), (mid * .55, y0, hz + .012), .006, v.pick(2, 1, 0)))
        if v.near:
            prof = [(0, hz), (.25 * k, hz), (.25 * k, hz + .05 * k), (.215 * k, hz + .07 * k), (.215 * k, hz + .19 * k), (.235 * k, hz + .20 * k), (.235 * k, self.zs), (0, self.zs)]
            b(revolve("SLEWING HOUSING", "body", prof, v.pick(40, 12, 8), "z", 30).moved(t=(0, y0, 0)))
            for s in (1, -1):                                              # the racks that turn it lie across the truck, one before, one behind
                r, x = .075 * k, s * .235 * k
                z = hz + .125 * k
                half = min(.52 * k, .40)                                    # (the folded boom passes over their ends)
                prof = [(0, -half), (r * .8, -half), (r, -half + .02), (r, -half * .52), (r * 1.15, -half * .5), (r * 1.15, half * .5), (r, half * .52), (r, half - .02), (r * .8, half), (0, half)]
                b(revolve("SLEW CYLINDER", "chassis", prof if v.close else [(0, -half), (r, -half), (r, half), (0, half)],
                          v.pick(28, 10, 6), "y", 30).moved(t=(x, y0, z)))
            if v.close:
                for q in range(12):                                        # the ring of bolts round the drum
                    a = math.radians(q * 30 + 15)
                    b(revolve("RING BOLT", "steel", [(0, 0), (.013, 0), (.013, .012), (0, .012)], 6, "z", 30).moved(t=(.233 * k * math.cos(a), y0 + .233 * k * math.sin(a), hz + .05 * k)))
                for y in (-1, 1):                                          # gussets
                    b(plate("BASE GUSSET", "body", [(0, 0), (.14 * k, 0), (.02, .16 * k), (0, .16 * k)], SIDE, -.006, .006).moved(np.array([[0, 1, 0], [y, 0, 0], [0, 0, 1.0]]), (0, y0 + y * .24 * k, hz + .02)))
            # held on the truck's frame by long studs through plates under the rail; on a bed bolted through its floor
            # Raised beams sit on the rail flanges. Leave the outside of
            # each web clear for the mudguard stays rising alongside it.
            rail = .385 if self.up else .43
            for x in ((-.02, xf + .02) if k > .6 else (mid,)) if self.under is not None else ():
                # At an axle the springs and their hangers take the sides of the rails. Bolt into the subframe there.
                short = any(abs(x - self.ahead - axle) < 1.0 for axle in N.asked(v, "wheels_at") or ())
                # Blind studs thread into the raised beam and stop above
                # its bottom face, leaving the chassis flange intact.
                under = max(-.04, -self.up / 2) if short else self.under
                for y in ((rail, -rail) if short else (.49, -.49)):
                    b(self.rod("FRAME STUD", "galv", (x, y, under), (x, y, hz + .06), .011 + .003 * k, v.pick(12, 5, 4)))
                    if not short:
                        b(rbox("STUD PLATE", "chassis", (.07, .13, .022), (x, y - .03 * np.sign(y), self.under + .03), .003, 1))
                    if v.close:
                        b([revolve("STUD NUT", "galv", [(0, 0), (.023, 0), (.023, .02), (0, .02)], 6, "z", 30).moved(t=(x, y, z)) for z in ((hz + .012, hz + .034) if short else (hz + .012, hz + .034, under - .005))])
            if self.under is not None:
                b([rbox("CRANE SUBFRAME", "chassis", (wide + .02, .08 if self.up else .10, .02 + self.up), (mid, s * rail, .01 - self.up / 2), .004, 1) for s in (1, -1)])

    def stripes(self, x, y0, y1, z, h, look):
        """Red and white across the end of a beam, on its front and its back."""
        v = self.v
        n = max(2, round(abs(y1 - y0) / (.10 if v.close else .20)))
        ys = np.linspace(y0, y1, n + 1)
        red, white = [], []
        for q in range(n):
            P = [(ys[q] - h * .25, -h / 2), (ys[q + 1] - h * .25, -h / 2), (ys[q + 1] + h * .25, h / 2), (ys[q] + h * .25, h / 2)]
            P = [(min(max(a, min(y0, y1)), max(y0, y1)), b) for a, b in P]
            (red if q % 2 else white).append(plate("LEG STRIPE", "lens_red" if q % 2 else "plate_white", P, FRONT, 0, .002).moved(t=(x if look > 0 else x - .002, 0, z)))
        if v.near:
            self.base(join(red) if red else [], join(white) if white else [])

    def legs(self):
        v, k, S = self.v, self.k, self.S
        tw, th, zc = self.tw, self.th, self.zc
        t = .012 + .006 * k
        bw, bh = tw - 2 * t - .008, th - 2 * t - .008
        r = self.leg_r
        how = self.p.legs
        y_in = self.y_in
        y_out = S.spread / 2 if how != "up" else y_in
        d = y_out - y_in
        n = v.pick(28, 8, 5)
        long = .74 * k + .20
        fixed = N.asked(v, "swing") == "fixed"                              # they always hang; their barrels stand up over the beam then, so that they clear the road
        for side, x in ((-1, self.front), (1, 0.0)):                        # the right one runs in the front tube, clear of the folded knuckle
            if side not in self.legs_at:
                continue
            inner = y_in + d * (.5 if d > 1.5 else 1.0) - .02
            self.base(rbox("LEG BEAM", "chassis", (bw, 1.9, bh), (x, side * (inner - .95), zc), .010, v.pick(2, 1, 0)))
            if d > 1.5:                                                    # two stages
                self.base(rbox("LEG BEAM 2", "chassis", (bw - .035, 1.7, bh - .035), (x, side * (y_out - .85), zc), .010, v.pick(2, 1, 0)))
                if v.near:
                    self.base(rbox("LEG BEAM COLLAR", "chassis", (bw + .02, .05, bh + .02), (x, side * (inner - .025), zc), .006, 1))
            if v.near:
                a, z = (side * (y_out - .12), side * (y_out - min(1.1, max(d, .02) + .02))), zc
                if d > .3:
                    for look in (1, -1):
                        self.stripes(x + look * (bw / 2 - (.0175 if d > 1.5 else 0) + .0005), *sorted(a), z, min(.075, bh * .45), look)
                # the clamp that carries the leg: it turns about the beam
                self.base(plate("LEG CLAMP", "chassis", rounded([(-r - .02, -.10 * k - .01), (r + .02, -.10 * k - .01), (r + .02, .10 * k + .01), (-r - .02, .10 * k + .01)], .02, v.pick(4, 1, 1)), SIDE, -r - .010, r + .010, self.bev(.004)).moved(t=(x, side * y_out, zc)))
                if v.close:
                    self.base(revolve("LEG LOCK PIN", "steel", [(0, 0), (.012, 0), (.012, .05), (.02, .05), (.02, .065), (0, .065)], 12, "x", 30).moved(t=(x + r + .02, side * y_out, zc + .05 * k)))
            # the leg: hanging down, or swung up for the road
            q, up = [], how == "up" and not fixed and v.pose != "work"        # (at work nothing stands up beside what turns)
            top = .11 * k + .008
            if fixed:
                top = max(top, .62 - v.frame_z - zc + long)
            low = top - long
            if v.near:
                prof = [(0, low), (r * .95, low), (r * 1.1, low + .01), (r * 1.1, low + .06), (r, low + .07), (r, top - .02), (r * .85, top), (0, top)]
                q.append(revolve("LEG CYLINDER", "chassis", prof, n, "z", 30))
            else:
                q.append(tube("LEG CYLINDER", "chassis", [(0, 0, low), (0, 0, top)], r, 5, caps=False))
            foot = -(v.frame_z + zc) + .045 if how == "down" else low - .05
            pad = self.pad
            if v.near:
                q.append(self.rod("LEG ROD", "chrome", (0, 0, foot + .03), (0, 0, low + .02), r * .68, n))
                q.append(revolve("LEG FOOT", "chassis", [(0, foot), (pad, foot), (pad, foot + .012), (pad * .55, foot + .028), (r * .95, foot + .035), (r * .9, foot + .075), (0, foot + .075)] if v.close else [(0, foot), (pad, foot), (pad, foot + .014), (r * .9, foot + .035), (0, foot + .06)], v.pick(36, 12, 6), "z", 30))
                high = min(top, .11 * k + .008) - .24 * k - .05 - (low + .10)               # as far as the clamp
                m = max(2, int(high / .07)) if v.close else 3
                m = m if high > .06 else 0
                for c in range(2):                                     # red and white round the barrel
                    q += [revolve("LEG STRIPE", ("lens_red", "plate_white")[c], [(r + .002, low + .10 + high / m * z), (r + .002, low + .10 + high / m * (z + 1))], n, "z", 30) for z in range(c, m, 2)]
            else:
                q.append(tube("LEG ROD", "chrome", [(0, 0, foot), (0, 0, low)], r * .68, 4, caps=False))
                q.append(rbox("LEG FOOT", "chassis", (2 * pad, 2 * pad, .03), (0, 0, foot + .015), 0, 0))
            if up:                                                         # turned over the beam, the foot on top
                q = [p.moved(np.diag([1.0, -1, -1])) for p in q]
            self.base([p.moved(t=(x, side * y_out, zc)) for p in q])
            if how == "down":
                e = .20 + .10 * k
                z = -v.frame_z
                self.base(rbox("LEG PLATE", "dark", (2 * e, 2 * e, .045), (x, side * y_out, z + .0225), .012, v.pick(3, 1, 0)))
                if v.near:
                    self.base(tube("PLATE ROPE", "yellow_hose", [(x - .09, side * (y_out + e - .01), z + .03), (x - .05, side * (y_out + e + .07), z + .022), (x + .05, side * (y_out + e + .07), z + .022), (x + .09, side * (y_out + e - .01), z + .03)], .008, v.pick(8, 4, 3), spline=v.pick(5, 2, 0)))

    def second(self):
        """Two more legs: under the frame's rear end, before the underrun bar, on a beam that comes out; or before the bumper, straight down. They do not
        swing up: their barrels are short, their feet stay ``CLEAR`` above the road."""
        v, k = self.v, min(1.0, .55 + .45 * self.k)
        where = N.asked(v, "pair", "none")
        if where == "none":
            return
        road, how, r, drop = -v.frame_z, self.p.legs, .062 * k + .008, N.asked(v, "bed_floor", 0.0)
        out = how != "up"
        if where == "front":
            x, y = v.to_front + .17 + self.ahead, .42
            top, low = road + 1.12, road + .50
            self.base(rbox("FRONT LEG BEAM", "chassis", (.10, 2 * y + .20, .12), (x - .055, 0, road + .80), .010, v.pick(2, 1, 0)),      # (above the number plate, its arms through the bumper)
                      [rbox("FRONT LEG ARM", "chassis", (.17, .13, .052), (x - .185, s * .36, road + .78), .006, 1) for s in (1, -1)])
        else:
            x, z = v.to_rear + REAR + self.ahead, -.31 - .10 * k - drop
            h = .20 * k
            y = self.S.spread * .42 if out else 1.25 - .10 * k - .05
            top, low = min(-.05 - drop, z + .34 * k), road + CLEAR + .06
            self.base(rbox("REAR LEG TUBE", "body", (.17 * k + .02, 1.90, h), (x, 0, z), .010, v.pick(2, 1, 0)),
                      [rbox("REAR LEG BEAM", "chassis", (.13 * k + .01, max(.30, y - .50), h - .04), (x, s * (y - max(.30, y - .50) / 2), z), .006, 1) for s in (1, -1)],
                      [rbox("REAR LEG HANGER", "chassis", (.22, .006, .34), (x, s * .429, -.18 - drop), .003, 1) for s in (1, -1)] if v.near else [])
        n, pad = v.pick(24, 8, 5), .10 * k + .04
        foot = road + .045 if how == "down" else low - .06
        for s in (1, -1):
            q = [revolve("LEG CYLINDER", "chassis", [(0, low), (r, low), (r, top - .02), (r * .85, top), (0, top)], n, "z", 30)] if v.near else [tube("LEG CYLINDER", "chassis", [(0, 0, low), (0, 0, top)], r, 5, caps=False)]
            q.append(self.rod("LEG ROD", "chrome", (0, 0, foot + .02), (0, 0, low + .02), r * .68, n) if v.near else tube("LEG ROD", "chrome", [(0, 0, foot), (0, 0, low)], r * .68, 4, caps=False))
            q.append(revolve("LEG FOOT", "chassis", [(0, foot), (pad, foot), (pad, foot + .012), (r * .95, foot + .035), (0, foot + .035)], v.pick(32, 12, 6), "z", 30))
            if v.near:
                m = 4
                q += [revolve("LEG STRIPE", ("lens_red", "plate_white")[c], [(r + .002, low + .03 + .05 * c + .10 * i), (r + .002, low + .08 + .05 * c + .10 * i)], n, "z", 30) for c in range(2) for i in range(2)] if top - low > .30 else []
                q.append(rbox("LEG CLAMP", "chassis", (2 * r + .03, 2 * r + .03, .14), (0, 0, z if where == "rear" else road + .80), .010, 1))
            if how == "down":
                q.append(rbox("LEG PLATE", "dark", (.44, .44, .045), (0, 0, road + .0225), .012, v.pick(3, 1, 0)))
            self.base([p.moved(t=(x, s * y, 0)) for p in q])

    def supply(self):
        """The oil tank on the frame's right side under the legs' tubes, its filter and cap: nothing that turns comes there."""
        v, k = self.v, self.k
        d, h, w = min(.50 + .10 * k, self.ahead + .10), .36, .28 + .10 * min(k, 1.0)
        c = (self.front - d / 2 + self.tw / 2, -(.57 + w / 2), -.06 - h / 2 - self.up)
        if any(abs(x + self.ahead - c[0]) < d / 2 + .70 for x in N.asked(v, "wheels_at") or ()):      # a wheel stands there: the truck's own oil tank does it
            return
        self.base(rbox("CRANE OIL TANK", "chassis", (d, w, h), c, .03, v.pick(4, 1, 0)))
        if not v.near:
            return
        # The folding underrun arm takes the last 240 mm of the rail.
        # Move the rear strap with its 50 mm holder, leaving 15 mm free.
        rear, front = c[0] - d * .40, c[0] + d * .40
        end = N.asked(v, "to_rear")
        if end is not None and v.crane_at == "rear":
            rear = max(rear, min(c[0], end + self.ahead + .280))
        y = c[1] - w / 2                                                # its outer side
        self.base(revolve("OIL FILTER", "black", [(0, 0), (.05, 0), (.05, .06), (.036, .08), (0, .08)], v.pick(24, 10, 6), "y", 30).moved(np.diag([1.0, -1, -1]), (c[0] - d * .28, y, c[2] + h * .22)),
                  revolve("OIL CAP", "galv", [(0, 0), (.035, 0), (.035, .03), (0, .03)], v.pick(20, 8, 6), "y", 30).moved(np.diag([1.0, -1, -1]), (c[0] + d * .28, y, c[2] + h * .25)),
                  [rbox("TANK STRAP", "galv", (.035, w + .006, h + .006), (x, c[1], c[2]), .03, 2 if v.close else 1) for x in (rear, front)],
                  [rbox("TANK HOLDER", "chassis", (.05, .50, .05), (x, -.60, -.035 - self.up), .004, 1) for x in (rear, front)])
        if v.close:
            self.base(rbox("OIL GAUGE", "plate_white", (.025, .004, .14), (c[0] + d * .08, y - .001, c[2]), 0, 0), rbox("OIL LABEL", "yellow_hose", (.10, .003, .07), (c[0] - d * .05, y - .001, c[2] - .08), 0, 0))

    def valve(self, y, x, side):
        """A bank of levers on its block, at a side of the truck."""
        v, k = self.v, self.k
        n = 6 if k < .9 else 8
        w = .045 * n
        z = .30 + .20 * k
        c = "chassis"
        self.base(rbox("VALVE BLOCK", c, (w + .06, .13, .11), (x, y, z), .008, v.pick(2, 1, 0)))
        if not v.near:
            return
        self.base(rbox("VALVE FOOT", c, (.05, .08, z - .1), (x, y - side * .02, z / 2 + .02), .004, 1))
        for q in range(0, n, 1 if v.close else 2):
            a = x - w / 2 + .045 * (q + .5)
            self.base(tube("VALVE LEVER", "steel", [(a, y + side * .055, z + .02), (a, y + side * .10, z + .10), (a, y + side * .11, z + .20)], .006, v.pick(8, 4, 3)))
            if v.close:
                self.base(revolve("LEVER KNOB", "dark" if q % 3 else "lens_red", [(0, -.016), (.012, -.010), (.016, .002), (.010, .016), (0, .018)], v.pick(12, 6, 4), "z", 60).moved(t=(a, y + side * .11, z + .205)))
        self.base(rbox("LEVER SIGNS", "yellow_hose", (w, .003, .05), (x, y + side * .067, z - .015), 0, 0))
        hoses = [] if not v.close else [tube("HOSE", "dark", [(x - w / 2 + .045 * (q + .5), y - side * .06, z - .02), (x - w / 2 + .045 * (q + .5), y - side * .16, z - .05), (x + .02 * (q - n / 2) + .06, y - side * .40, .02 + self.th + .10), (0.02 * q - .05, self.p.side + side * .22 * k, .02 + self.th + .12)], .011, v.pick(8, 4, 3), spline=v.pick(5, 2, 0)) for q in range(n)]
        self.base(hoses)

    def levers(self):
        half = .045 * (3 if self.k < .9 else 4)
        x = -(self.tw / 2 + .03 + half)
        self.valve(.88, x, 1)
        if self.v.near:                                                    # a rail to hold on to and to keep the boom off the hands
            q = half + .035
            self.base(tube("LEVER GUARD", "chassis", [(x + q, .80, .06), (x + q, 1.02, .30), (x + q, 1.02, .78), (x - q, 1.02, .78), (x - q, 1.02, .30), (x - q, .80, .06)], .015, self.v.pick(12, 6, 4)))

    def remote(self):
        """The operator stands beside it with a box on the belly: here the box hangs on its hook, the receiver and the emergency levers beside it."""
        v = self.v
        x = -(self.tw / 2 + .06)
        self.valve(.80, x - .045 * (3 if self.k < .9 else 4), 1)
        if not v.near:
            return
        y, z = 1.06, .34 + .20 * self.k
        self.base(rbox("REMOTE CONTROL", "black", (.30, .12, .20), (x - .10, y, z), .024, v.pick(4, 1, 1)), rbox("REMOTE FACE", "yellow_hose", (.26, .012, .15), (x - .10, y + .058, z), .01, 1),
                  tube("REMOTE BAIL", "dark", [(x - .26, y, z + .05), (x - .27, y + .05, z + .16), (x + .07, y + .05, z + .16), (x + .06, y, z + .05)], .010, v.pick(8, 4, 3)))
        if v.close:
            self.base([tube("REMOTE STICK", "dark", [(x - .19 + .045 * q, y + .06, z + .01), (x - .19 + .045 * q, y + .10, z + .015)], .006, 8) for q in range(5)],
                      revolve("REMOTE STOP", "lens_red", [(0, 0), (.02, 0), (.02, .015), (0, .02)], 16, "y", 40).moved(t=(x - .20, y + .062, z - .05)))

    def high_seat(self):
        """A place beside the column that turns with it, on a foot plate with a bracket and a ladder: a seat with its rails, a stand with levers, or a
        cabin. Folded, its back is at the truck's side."""
        v, k, how = self.v, self.k, self.v.control
        z, half = self.high_floor(), (CABIN if how == "cabin" else SEAT) / 2 - .02
        u, w = self.seat_u(), self.seat_w
        ahead = .66 if how == "cabin" else .50                            # how far the plate reaches before the seat
        P = rounded([(-.30, -half), (ahead, -half), (ahead, half), (-.30, half)], .05, v.pick(4, 1, 1))
        self.add(plate("SEAT PLATFORM", "chassis", P, np.array([[1.0, 0, 0], [0, 1, 0], [0, 0, 1]]), z - .02, z, self.bev(.003)).moved(t=(u, w, 0)))
        self.add(rbox("SEAT BRACKET", "chassis", (.14, w - self.cheek + .10, .10), (min(u + .30, -.02), (w + .10 + self.cheek) / 2, z - .07), .01, v.pick(2, 1, 0)))
        if v.near:
            self.add([tube("SEAT STRUT", "chassis", [(q, self.cheek, max(self.zs + .10, z - .42)), (q, w + .16, z - .03)], .020, v.pick(12, 6, 4)) for q in (min(u + .12, -.18 * k), min(u + .30, -.02))])
        if v.near:
            self.valve_back()
        if how != "stand":
            s = seat("CRANE SEAT", .46, v.close)
            self.add([q.moved(np.eye(3) * .92, (u - .02, w, z)) for q in s] if v.near else rbox("CRANE SEAT", "seat", (.5, .44, .85), (u - .1, w, z + .45), 0, 0))
        if how == "cabin":
            self.cabin(u, w, z, half, ahead)
        if not v.near:
            return
        n = v.pick(12, 6, 4)
        if how == "stand":                                                 # it is stood on: a rail round it, a row of levers before it
            top = z + 1.05
            for q in (1, -1):
                y = w + q * (half - .015)
                self.add(tube("SEAT RAIL", "chassis", [(u + .46, y, z), (u + .46, y, top), (u - .26, y, top), (u - .26, y, z)], .016, n, spline=0),
                         tube("SEAT RAIL", "chassis", [(u + .46, y, z + .52), (u - .26, y, z + .52)], .012, n))
            self.add(tube("SEAT RAIL", "chassis", [(u + .46, w - half + .015, top), (u + .46, w + half - .015, top)], .016, n),
                     rbox("STAND VALVE", "chassis", (.12, 2 * half - .10, .16), (u + .40, w, z + .92), .012, v.pick(3, 1, 0)))
            m = 6 if v.close else 4
            self.add([tube("STAND LEVER", "steel", [(u + .37, w + (i - (m - 1) / 2) * .06, z + .99), (u + .33, w + (i - (m - 1) / 2) * .06, z + 1.16)], .006, v.pick(8, 4, 3)) for i in range(m)])
            if v.close:
                self.add([revolve("LEVER KNOB", "dark" if i % 3 else "lens_red", [(0, -.016), (.012, -.010), (.016, .002), (.010, .016), (0, .018)], 12, "z", 60).moved(t=(u + .33, w + (i - (m - 1) / 2) * .06, z + 1.17)) for i in range(m)])
        else:
            for q in (1, -1):
                y = w + q * .235
                if how == "seat":
                    self.add(tube("SEAT RAIL", "chassis", [(u - .27, y, z), (u - .29, y, z + .62), (u + .12, y, z + .62), (u + .20, y, z + .30)], .015, n, spline=0))
                self.add(rbox("SEAT CONSOLE", "black", (.26, .07, .05), (u + .16, y, z + .60), .012, v.pick(3, 1, 0)))
                self.add([tube("SEAT STICK", "dark", [(u + .12 + .06 * i, y, z + .62), (u + .13 + .06 * i, y, z + .72)], .007 if i else .009, v.pick(8, 4, 3)) for i in range(3 if v.close else 2)])
        foot, x = .30 + self.th, u + ahead + .012                          # at the end where one looks over the boom: beside the legs, never over them
        self.add([tube("SEAT LADDER", "chassis", [(x, w + q, z - .01), (x, w + q, foot)], .014, n) for q in (.15, -.15)])
        self.add([tube("LADDER RUNG", "chassis", [(x, w - .15, q), (x, w + .15, q)], .012, n) for q in np.arange(z - .22, foot - .02, -.26)])

    def cabin(self, u, w, z, half, ahead):
        """A cabin round the seat: posts, roof, panes all round, a door on its outer side, two lights over the front pane."""
        v = self.v
        x0, x1, h = u - .30, u + ahead, CAB_HIGH
        out = [(x0, z), (x1 - .10, z), (x1, z + .22), (x1, z + .95), (x1 - .16, z + h), (x0 + .05, z + h), (x0, z + h - .10)]
        if not v.near:
            self.add(plate("CRANE CABIN", "body", np.array(out), SIDE, w - half, w + half))
            return
        P = rounded(np.array(out), .05, v.pick(5, 2, 1))
        cs = cs_of(P)
        inner = outline(cs.offset(-.055, m3.JoinType.Round, 2, 12).simplify(.001))
        panes = outline(cs.offset(-.045, m3.JoinType.Round, 2, 12).simplify(.001))
        for s in (1, -1):                                                  # both side walls: a frame with a pane in it, solid below
            self.add(plate("CABIN FRAME", "body", P, SIDE, *sorted((w + s * half, w + s * (half - .04))), self.bev(.006), holes=(inner,)),
                     plate("CABIN GLASS", "glass", panes, SIDE, *sorted((w + s * (half - .017), w + s * (half - .023)))),
                     rbox("CABIN PANEL", "body", (x1 - x0 - .14, .024, .34), ((x0 + x1) / 2 - .02, w + s * (half - .02), z + .20), .006, 1))
        wide = 2 * half - .07
        self.add(rbox("CABIN ROOF", "body", (x1 - x0 - .22, wide, .05), ((x0 + x1) / 2 - .06, w, z + h - .028), .012, v.pick(3, 1, 0)),
                 rbox("CABIN PANEL", "body", (.035, wide, h - .16), (x0 + .02, w, z + h / 2 - .06), .008, 1),
                 rbox("CABIN PANEL", "body", (.03, wide, .10), (x1 - .02, w, z + .25), .006, 1))
        front = [(x1 - .018, z + .30), (x1 - .018, z + .95), (x1 - .172, z + h - .05)]
        self.add([bar("CABIN GLASS", "glass", [(a[0], w, a[1]), (b[0], w, b[1])], [(-.003, -wide / 2), (.003, -wide / 2), (.003, wide / 2), (-.003, wide / 2)], (1.0, 0, 0)) for a, b in zip(front, front[1:])])
        self.add(rbox("CABIN HANDLE", "black", (.03, .03, .16), (x1 - .26, w + half + .012, z + .72), .008, 1),
                 [rbox("CABIN LAMP", "lens_white", (.05, .13, .08), (x1 - .13, w + s * half * .55, z + h + .035), .012, 1) for s in (1, -1)])
        if v.close:
            self.add([rbox("CABIN SEAL", "dark", (.012, .006, .62), (x, w + half + .001, z + .82), 0, 0) for x in (x0 + .10, x1 - .20)],
                     tube("CABIN WIPER", "dark", [(x1 - .002, w - .05, z + .34), (x1 - .002, w + .18, z + .80)], .008, 8))

    def seat_u(self) -> float:
        return -(self.wide - .01 - self.p.side) + (.50 if self.v.control == "cabin" else .46)

    def high_floor(self) -> float:
        return floor_of(self.S, self.v.control)

    def valve_back(self):
        """The valves of a crane that is worked from a place on it: on the column's back."""
        k, zs = self.k, self.zs
        self.add(rbox("SEAT VALVE", "black", (.10 * k + .05, 2 * self.cheek + .04, .16 * k + .06), (-.38 * k - .06, 0, zs + .36 * (self.p.p1[1] - zs)), .015, self.v.pick(3, 1, 1)))

    # -------------------------------------------------------------------------------------------------- the column
    def column(self):
        v, k = self.v, self.k
        u1, z1 = self.p.p1
        zs, t = self.zs, .022 + .012 * k
        y = self.cheek + t / 2
        h, f = z1 - zs, self.S.pin
        P = np.array([(-.24 * k, zs), ((.03 + f) * k, zs), ((.10 + f) * k, zs + .10 * k), ((.09 + f) * k, zs + .24 * k), ((f - .03) * k, zs + .32 * k), (.10 * k, zs + .44 * h), (-.10 * k, z1 - .20 * k),
                      (u1 + .175 * k, z1), (u1 - .175 * k, z1), (u1 - .13 * k, z1 - .22 * k), (-.36 * k, zs + .45 * h), (-.30 * k, zs + .18 * h)])
        side = outline((cs_of(P) + cs_of(circle(u1, z1, .175 * k, v.pick(40, 12, 8)))).offset(-.03 * k, m3.JoinType.Round, 2, 16).offset(.03 * k, m3.JoinType.Round, 2, v.pick(24, 8, 8)).simplify(.0003 if v.close else .002))
        if not v.near:
            self.add(self.flat("CRANE COLUMN", "body", P, 0, 2 * (y + t / 2)))
            return
        self.add(self.two("CRANE COLUMN", "body", side, y, t))
        inside = 2 * self.cheek + .002
        # the back that joins the two sides, following their edge; ribs across lower down
        back = [(-.24 * k + .02, zs), (-.30 * k + .025, zs + .18 * h), (-.36 * k + .03, zs + .45 * h), (u1 - .10 * k, z1 - .27 * k)]
        self.add(bar("COLUMN BACK", "body", [(a, 0, b) for a, b in back], [(-.008, -inside / 2), (.008, -inside / 2), (.008, inside / 2), (-.008, inside / 2)], (1.0, 0, .001)))
        self.add(rbox("COLUMN FOOT", "body", (.50 * k, inside, .10 * k), (.04 * k, 0, zs + .05 * k), .004, 1), rbox("COLUMN RIB", "body", (.16 * k, inside, .016), (-.20 * k, 0, zs + .42 * h), .002, 1))
        a = self.lift_pins()
        self.add(self.pin(*a[0], .045 * k, y + t / 2 + .012), self.pin(u1, z1, .055 * k, y + t / 2 + .014))
        for s in (1, -1):
            self.add(self.disc("COLUMN BOSS", "body", u1, z1, .115 * k, *sorted((s * (y + t / 2 - .002), s * (y + t / 2 + .008))), .003, v.pick(36, 10, 8)))
            self.add(self.disc("COLUMN BOSS", "body", *a[0], .085 * k, *sorted((s * (y + t / 2 - .002), s * (y + t / 2 + .008))), .003, v.pick(32, 10, 8)))
        # the dark cover with the electrics on the column's back, a sign on it; hoses run up behind it
        if v.control not in UP:
            c = (-.36 * k - .065 * k, 0, zs + .34 * h)
            self.add(rbox("COLUMN COVER", "black", (.17 * k, inside + 2 * t + .05, .34 * k + .05), c, max(.026, .035 * k), v.pick(4, 1, 1)),
                     rbox("COVER SIGN", "yellow_hose", (.004, .13, .09), (c[0] - .085 * k - .001, 0, c[2] + .03), 0, 0))
            if v.close:
                self.add([rbox("COVER GROOVE", "dark", (.173 * k, inside + 2 * t + .053, .006), (c[0], 0, c[2] + s * .11 * k), .034 * k, 2) for s in (1, -1)])
        for q in range(4 if v.close else 2) if not self.inside else ():
            w = (q - (1.5 if v.close else .5)) * .035
            e = Lay(self.p.p1, self.p.a)
            a0 = (-.27 * k, w, zs + .06)
            mid = [(-.32 * k - .02, w, zs + .20 * h), (-.38 * k - .02, w, zs + .47 * h), (u1 - .15 * k, w, z1 - .20 * k)]
            self.hose([a0, *mid, (u1 - .190 * k, w, z1 + .02), e.p3(-.05 * k, w, .205 * k), e.p3(.22 * k, w, .315 * k)], .012, spline=4)

    def lift_pins(self):
        """The lifting cylinder: its foot on the column, its head under the main boom."""
        return N.lifting(self.S, self.p.a)

    # -------------------------------------------------------------------------------------------------- the main boom
    def main_boom(self):
        v, k, L, j = self.v, self.k, self.S.main, self.j
        on = Lay(self.p.p1, self.p.a)
        P = [(-.13 * k, .10 * k), (.06 * k, .235 * k), (L * .24, .315 * k), (L * .74, .240 * k), (L - .20 * k, .150 * k), (L - .04 * k, .112 * k), (L, .02), (L - .02 * k, -.105 * k), (L - .30 * k, -.085 * k),
             (L * .66, -.115 * k), (.66 * j, -.145 * k), (.53 * j, -.265 * k), (.41 * j, -.265 * k), (.30 * j, -.155 * k), (0, -.15 * k)]
        cs = cs_of(P) + cs_of(circle(0, 0, .160 * k, v.pick(36, 10, 8))) + cs_of(circle(L, 0, .112 * k, v.pick(32, 10, 8)))
        cs = cs.offset(-.012 * k, m3.JoinType.Round, 2, 16).offset(.012 * k, m3.JoinType.Round, 2, v.pick(16, 8, 8)).simplify(.0006 if v.close else .002)
        if not v.near:
            self.add(on.on(self.flat("MAIN BOOM", "body", [P[0], P[2], P[3], (L + .1 * k, .11 * k), (L + .1 * k, -.10 * k), P[9], P[11], P[12], P[14]], 0, 2 * self.half)))
            self.lifters()
            return
        # a welded box: the sides stand back between the flanges, plates doubled where the pins sit
        lip = .010 + .003 * k
        core = cs.offset(-lip, m3.JoinType.Round, 2, v.pick(16, 8, 8))
        self.add(on.on(self.flat("MAIN BOOM", "body", outline(core), 0, 2 * self.half)))
        ring = cs - core.offset(-.002, m3.JoinType.Miter)
        M = prism(ring, SIDE, -self.half - .012, self.half + .012)
        self.add(on.on(solid("MAIN BOOM FLANGE", "body", M, 40)))
        h = self.half
        for s in (1, -1):
            pads = [(0, 0, .115 * k), (.47 * j, -.205 * k, .055 * k), (L, 0, .085 * k)]
            self.add(on.on(*(self.disc("BOOM BOSS", "body", x, z, r, *sorted((s * (h - .002), s * (h + .014))), .003, v.pick(36, 10, 8)) for x, z, r in pads)))
            # the web is doubled where the pins and the cylinder pull
            near_p1 = [(-.10 * k, .08 * k), (.05 * j, .185 * k), (.50 * j, .225 * k), (.62 * j, .02), (.55 * j, -.215 * k), (.40 * j, -.215 * k), (.26 * j, -.115 * k), (-.02 * k, -.115 * k)]
            near_p2 = [(L - .46 * k, .135 * k), (L - .16 * k, .095 * k), (L + .02, .075 * k), (L + .06 * k, 0), (L, -.075 * k), (L - .40 * k, -.062 * k), (L - .56 * k, .03)]
            for D in (near_p1, near_p2):
                self.add(on.on(self.flat("BOOM DOUBLER", "body", rounded(D, .03 * k, v.pick(4, 1, 1)), s * (h + .003), .008)))
            if v.close:
                c = (L * .60, s * (h + .001), .055 * k)                    # the plate with the loads, a warning sign
                self.add(on.on(rbox("LOAD PLATE", "plate_white", (.20, .003, .11), c, 0, 0), *(rbox("LOAD LINE", "dark", (.17 - .02 * q, .004, .004), (c[0] - .01 * q, c[1] + s * .0005, c[2] + .035 - .022 * q), 0, 0) for q in range(4)),
                               plate("WARNING SIGN", "yellow_hose", [(L * .60 + .19, .0), (L * .60 + .31, .0), (L * .60 + .25, .105)], SIDE, *sorted((s * h, s * (h + .003))))))
        self.add(on.on(*self.pin(.47 * j, -.205 * k, .042 * k, h + .022)))
        # two brackets over the hoses along the top
        if not self.inside:
            self.boom_hoses(on, L)
        # our badge and the size on the web, on both sides
        for s in (1, -1):
            self.add(on.on(*(q.moved(t=(L * .40, s * (h + .001), .075 * k)) for q in badge(s, .13 * k + .03, v.close))))
        self.lifters()
        # a work light low on the free side of the boom, clear of both cylinders
        c = (L * (.68 if v.control in UP else .50), h + .075, -.10 * k)
        p, q = lamp_box("WORK LIGHT", "work_crane", "work", (.05, .11, .09), c, (0, 0, -1), .012, "lens_white")
        u = on.p3(*q.at)
        d = on.R @ np.asarray(q.aim, float)
        self.lit.append((on.on(p)[0], replace(q, at=u, aim=tuple(float(x) for x in d))))
        self.add(on.on(rbox("WORK LIGHT HOLDER", "black", (.066, .126, .045), (c[0], c[1], c[2] + .032), .008, 1)))

    def boom_hoses(self, on, L):
        """Hoses along the main boom's upper side."""
        v, k = self.v, self.k
        ys = [(q - (1.5 if v.close else .5)) * .035 for q in range(4 if v.close else 2)]
        top = [(.22 * k, .315 * k), (L * .27, .330 * k), (L * .70, .270 * k), (L - .24 * k, .200 * k)]
        for w in ys:
            self.add(on.on(tube("HOSE", "dark", [(x, w, z) for x, z in top], .012, v.pick(8, 5, 4))))
        for x, z in ((L * .28, .33), (L * .50, .30), (L * .70, .27)) if v.close else ((L * .3, .327), (L * .68, .272)):
            self.add(on.on(rbox("HOSE CLAMP", "galv", (.045, ys[-1] - ys[0] + .07, .012), (x, 0, z * k + .016), .003, 1)))

    def lifters(self):
        """One cylinder under the main boom; a broad one has two beside each other."""
        r = .085 * self.k
        for w in (0.0,) if self.half < .155 else (-self.half * .52, self.half * .52):
            self.ram(*self.lift_pins(), r if not w else min(r, self.half * .46), w, self.lift_shut())

    def lift_shut(self):
        return math.dist(*N.lifting(self.S, N.folded(self.S)[2])) * .985

    # -------------------------------------------------------------------------------------------------- the knuckle
    def knuckle(self, a: Lay, L, o: Lay, rel, k, w0, half, past):
        """The fork of the next boom round this one's end, two pairs of links and the cylinder under the boom that works them."""
        v = self.v
        g = k * self.j / self.k                                            # how large the linkage is; ``k`` = how thick
        K, Q, J = N.links(g, rel)
        t = .030 * k
        fork, link = half + .016 + t / 2, half + .016 + t + .004 + t / 2
        at = lambda p: (L + p[0], p[1])                                    # noqa: E731
        r = .062 * (k + g) / 2
        cyl = .068 * k
        foot = (L + self.S.foot * g, self.S.deep * k) if k == self.k else (L - 1.651 * g, -.321 * k)
        move = lambda ps: self.add([p.moved(t=(0, w0, 0)) for p in ps])    # noqa: E731
        q0 = (g * N.R2 * math.cos(N.F2), g * N.R2 * math.sin(N.F2))
        if v.near:
            F = hull((0, 0, .105 * k), (*q0, r), (.17 * k, .01 * k, .10 * k))
            move(o.on(*self.two("KNUCKLE FORK", "body", F, fork, t)))
            for p1, p2, s, nm in ((at(K), at(J), 1, "KNUCKLE LINK"), (at(Q), at(J), -1, "KNUCKLE LEVER")):       # one lies outside the other on their shared pin
                D = math.dist(p1, p2)
                ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
                P = outline((cs_of(hull((0, 0, r), (D, 0, r * .92))) - cs_of(circle(D / 2, D * .85, D * .85 - r * .55, 40)) - cs_of(circle(D / 2, -D * .85, D * .85 - r * .55, 40)))) if self.fine else hull((0, 0, r), (D, 0, r * .92))
                q = Lay(p1, ang)
                thick = t * .5 - .001
                move(a.on(*q.on(*self.two(nm, "chassis", P, link + s * (thick / 2 + .0005), thick))))
            ends = link + t / 2 + .008
            move(a.on(*self.pin(*at(K), .034 * k, ends), *self.pin(*at(J), .034 * k, ends), *self.pin(*at(Q), .034 * k, ends), *self.pin(L, 0, .050 * k, ends)))
            lug = hull((foot[0], foot[1], .06 * k), (foot[0] - .16 * k, foot[1] + .20 * k, .02), (foot[0] + .16 * k, foot[1] + .20 * k, .02))
            move(a.on(*self.two("CYLINDER LUG", "body", lug, cyl * .68 + .012, .018), *self.pin(*foot, .036 * k, cyl * .68 + .034)))
        ps = self.arm
        self.arm = []
        p, q = a.at(*foot), a.at(*at(J))
        shut = math.dist(foot, at(N.links(g, math.radians(N.FOLD))[2]))
        self.ram(p, q, cyl, w0, shut * .99, eye=1.2, below=k == self.k and self.S.deep > -.3)
        ps += self.arm
        self.arm = ps

    # -------------------------------------------------------------------------------------------------- the outer boom and its extensions
    def telescope(self, o: Lay, w0, bw, bh, base, out, long, k, cb, pushed, mat="body", rams=True, last=True):
        """A boom's box with the extensions in it, their heads and the cylinders on top -> the pin at its end."""
        v, n = self.v, len(out)
        d = .055 * k + .012                                                # the heads stand this far apart when it is pushed in
        nose = self.nose(k)
        L0 = long - n * d - nose
        seg = (2 if self.lean else 3) if self.fine else 1
        put = lambda *ps: self.add([p.moved(t=(0, w0, 0)) for p in o.on(*ps)])      # noqa: E731
        wall = .010 + .003 * k
        size = [(bw * .895 ** q, bh * .900 ** q) for q in range(n + 1)]
        up = lambda q: cb + (bh - size[q][1]) * .10                        # noqa: E731
        move = lambda P, z: np.asarray(P) + [0, z]                         # noqa: E731
        if v.near:
            hole = section(bw - 2 * wall, bh - 2 * wall, seg)
            put(plate("OUTER BOOM", mat, move(section(bw, bh, seg), cb), FRONT, base, L0, self.bev(.003), holes=(move(hole, cb),)))
        else:
            put(plate("OUTER BOOM", mat, move(section(bw, bh, 1, False), cb), FRONT, base, L0))
        heads = [L0]
        for q in range(n):
            heads.append(heads[-1] + d + out[q])
        cols = 1 if bw < .13 else 2 if pushed <= 4 else 3
        layers = math.ceil(pushed / cols) if rams else 0
        rc = min(.040 * k, bw / cols * .42)
        pitch = 2.25 * rc
        floor = cb + bh * .5 + .018 + rc
        spot = lambda q: ((q % cols - (cols - 1) / 2) * pitch, floor + (q // cols) * pitch)          # noqa: E731
        step = max(self.S.step, .1) if k > .62 * self.k else N.jib_long(self.S)[1]
        for q in range(1, n + 1):
            w, h = size[q]
            a = max(base + .10, heads[q] - (L0 - base) - .02) if v.near else heads[q - 1] - .01
            a = min(a, heads[q - 1] - .06)
            P = move(section(w, h, seg if v.close else 1) if v.near else np.array([(-w * .42, -h * .5), (w * .42, -h * .5), (w * .42, h * .5), (-w * .42, h * .5)]), up(q))
            put(plate(f"EXTENSION {q}", "chassis", P, FRONT, a, heads[q], self.bev(.0025)))
        if v.near:
            for q in range(n + 1):                                         # each head: a collar round the box, a tower on it that holds the cylinders
                w, h = size[q]
                c = .012 + .004 * k
                th = .042 * k + .008
                P = cs_of(move(section(w + 2 * c, h + 2 * c, seg), up(q)))
                hi = 0.0
                mine = [i for i in range(pushed) if rams and i in (q - 1, q)]
                if mine:
                    hi = max(spot(i)[1] for i in mine) + rc * 1.15
                    lo_w = max(abs(spot(i)[0]) for i in mine) + rc * 1.05
                    P = P + cs_of([(-w * .38, up(q)), (w * .38, up(q)), (lo_w, floor), (lo_w, hi), (-lo_w, hi), (-lo_w, floor)])
                P = outline(P.offset(-.006, m3.JoinType.Round, 2, 8).offset(.006, m3.JoinType.Round, 2, 8).simplify(.001) if v.close else P)
                holes = (move(section(size[q + 1][0] + .006, size[q + 1][1] + .006, 1), up(q + 1)),) if self.fine and not self.lean and q < n else ()
                put(plate("BOOM HEAD", mat if q == 0 and not rams else "chassis", P, FRONT, heads[q] - th, heads[q], self.bev(.004), holes=holes))
                if v.close:
                    put(*(rbox("HEAD PAD BOLT", "steel", (.016, .008, .016), (heads[q] - th / 2, s * (w / 2 + c + .002), up(q) + z), 0, 0) for s in (1, -1) for z in (.03 * k, -.03 * k)))
            for q in range(pushed if rams else 0):
                y, z = spot(q)
                front, rear = heads[q] + .012, max(base + .16 * k, heads[q] - step - .10)
                nn = v.pick(20, 6, 5)
                put(revolve("EXTENSION CYLINDER", "chassis", [(0, rear), (rc * .8, rear), (rc, rear + .012), (rc, front - .03), (rc * 1.08, front - .028), (rc * 1.08, front), (0, front)] if v.close else [(0, rear), (rc, rear), (rc, front), (0, front)], nn, "x", 30).moved(t=(0, y, z)),
                    tube("CYLINDER ROD", "chrome", [(front - .005, y, z), (heads[q + 1], y, z)], rc * .56, v.pick(16, 4, 4)))
                if v.close:
                    put(revolve("ROD NUT", "steel", [(0, 0), (rc * .8, 0), (rc * .8, .018), (0, .018)], 6, "x", 30).moved(t=(heads[q + 1], y, z)))
            if rams:                                                   # saddles that carry them along the box
                hi = spot(pushed - 1)[1] + rc * 1.1
                y = (cols - 1) / 2 * pitch + rc * 1.15
                for x in (.34, .80) if v.close else (.6,):
                    x = base + (L0 - base) * x
                    put(plate("CYLINDER SADDLE", mat, [(-bw * .34, cb + bh * .42), (bw * .34, cb + bh * .42), (y, floor - rc * .4), (y, hi), (-y, hi), (-y, floor - rc * .4)], FRONT, x - .012, x + .012, self.bev(.003)))
        elif rams and pushed:
            hi = floor + (layers - 1) * pitch + rc
            put(rbox("EXTENSION CYLINDER", "chassis", (heads[pushed] - base - .2 * k, bw * .7, hi - floor + rc), ((heads[pushed] + base + .2 * k) / 2, 0, (hi + floor - rc) / 2), 0, 0))
        end = heads[-1]
        if v.near:                                                         # the fork at the end with the pin the hook hangs on
            w, h = size[-1]
            r = .045 * k + .010
            P = hull((end - .02, up(n), h * .42), (end + nose, up(n) - h * .3, r))
            t = .010 + .004 * self.k
            wide = pin_out(self) if last else .03 * k + .03
            put(*self.two("BOOM TIP", "chassis", P, .008 + .014 * self.k, t), *self.pin(end + nose, up(n) - h * .3, .022 * k + .006, wide))
        tz = up(n) - size[-1][1] * .3
        th = .042 * k + .008
        self.last = End(o, w0, (end + nose, tz), k, [(heads[q] - th, heads[q], up(q) - size[q][1] / 2 - .012 - .004 * k) for q in range(n + 1)], cb - bh / 2, size[-1][0] / 2 + .012 + .004 * k)
        return heads, tz, floor + max(layers, 1) * pitch

    def nose(self, k) -> float:
        """From the last head to the pin: room for the shackle's eye beside the head."""
        _r, t = bow(self, N.asked(self.v, "tool", "hook") in N.TURNED)
        return max(.19 * k + .03, 1.8 * t + .032)

    def outer_boom(self):
        v, k, S, p = self.v, self.k, self.S, self.p
        o = Lay(p.p2, p.b)
        cb = .055 * k
        base = -.20 * k
        pushed = min(p.n, S.pushed)
        heads, tz, top = self.telescope(o, -self.off, self.bw, self.bh, base, p.out, S.outer, k, cb, pushed, last=not p.jib)
        self.first = self.last                                         # the outer boom's end, also with a jib on it
        if v.near:                                                         # the hub that joins the box to the fork beside it
            self.add(o.on(self.disc("KNUCKLE HUB", "body", 0, 0, .105 * k, -self.off + self.bw / 2 - .02, -self.cheek, .004, v.pick(36, 10, 8)),
                          self.disc("KNUCKLE HUB", "body", 0, 0, .125 * k, -self.off - self.bw / 2 - .012, -self.off - self.bw / 2 + .004, .004, v.pick(36, 10, 8)),
                          *(q.moved(t=(0, -self.off - self.bw / 2 - .012, 0)) for q in self.pin(0, 0, .045 * k, .012)[:1])))
            a = Lay(p.p1, p.a)
            for q in range(4 if v.close else 2) if not self.inside else ():                           # hoses with slack over the knuckle
                w = (q - (1.5 if v.close else .5)) * .035
                s = a.p3(S.main - .24 * k, w, .200 * k)
                e = o.p3(.42 * k, -self.off + .05 + q * .012, cb + self.bh * .5 + .015)
                m1 = a.p3(S.main + .06 * k, w * .8, .27 * k)
                m2 = o.p3(-.06 * k, -self.off * .6, .32 * k)
                self.hose([s, m1, m2, e], .012, spline=6)
            if v.tool in N.TURNED and not p.jib and not self.inside:  # (with a jib they run inside the booms)
                self.reel(o, heads, tz)
        end = self.last.pin
        if v.tool == "winch":
            self.winch(o, heads, tz)
        if p.jib:
            return self.jib(o, heads, tz)
        return o.p3(end[0], -self.off, end[1])

    def reel(self, o, heads, tz):
        """The hoses to the tool: from two reels on the box's side along the extensions."""
        v, k = self.v, self.k
        r, w = .17 * k + .06, -self.off - self.bw / 2
        x = max(.75 * k, .55)
        out = []
        for q in range(2):
            w1 = w - .022 - q * .042
            rim = [(.03, w1 - .034), (r, w1 - .034), (r, w1 - .030), (r * .62, w1 - .028), (r * .62, w1 - .006), (r, w1 - .004), (r, w1), (.03, w1)] if v.close else [(.03, w1 - .034), (r, w1 - .034), (r, w1), (.03, w1)]
            out.append(revolve("HOSE REEL", "chassis", rim, v.pick(30, 12, 8), "y", 30, closed=True).moved(t=(x, 0, .055 * k)))
            if v.close:
                out.append(revolve("HOSE", "dark", [(r * .6, w1 - .027), (r * .88, w1 - .027), (r * .88, w1 - .007), (r * .6, w1 - .007)], v.pick(40, 14, 8), "y", 30, closed=True).moved(t=(x, 0, .055 * k)))
            if v.close and q == 1:
                P = circle(0, 0, r * .90, 30)
                out.append(plate("HOSE REEL", "chassis", P, SIDE, w1 - .040, w1 - .034, .002, holes=[circle(r * .56 * math.cos(a), r * .56 * math.sin(a), r * .20, 10) for a in np.arange(6) * math.pi / 3]).moved(t=(x, 0, .055 * k)))
                out.append(revolve("REEL HUB", "chassis", [(0, w1 - .058), (r * .16, w1 - .058), (r * .22, w1 - .046), (r * .22, w1 - .036), (0, w1 - .036)], 24, "y", 30).moved(t=(x, 0, .055 * k)))
            z = .055 * k + r * .88
            end = heads[-1]
            out.append(tube("HOSE", "dark", [(x, w1 - .017, z), (x + .12, w1 - .015, z - .004), (heads[0], w - .028 - .004 * k - q * .022, .10 * k), (end, self.last.w - self.last.half - .014 - q * .022, tz + .02)], .010, v.pick(8, 4, 3)))
        self.add(o.on(*out))

    def winch(self, o, heads, tz):
        """A rope winch on the outer boom's side, with a jib (it folds there) on the free side; at work the rope runs over a sheave at the boom's end."""
        v, k = self.v, self.k
        r = .11 * k + .02
        f = r * 1.35
        x = max(.36 * k + .08, min(.62 * k + .10, self.first.heads[0][0] - (.17 + .24 + .30) * k - .07))         # its parked hook lies on the box before the heads
        w, z = -self.off - self.bw / 2, .055 * k
        if self.p.jib:
            w, z = -self.off + .115 * k, self.first.box - f - .020
        self.drum = (x, w - .11 * k, z)
        if not v.near:
            self.add(o.on(rbox("WINCH", "chassis", (2 * r, .20 * k, 2 * r), (x, w - .10 * k, z), 0, 0)))
            return
        if self.p.jib:
            self.add(o.on(rbox("WINCH PLATE", "chassis", (f * 2.3, .23 * k, .016), (x, -self.off, self.first.box - .008), .006, 1),
                          *(rbox("WINCH PLATE", "chassis", (f * 1.2, .010, f + .02), (x, w - q * k, z + f / 2 + .005), .003, 1) for q in (.026, .204))))
        else:
            self.add(o.on(rbox("WINCH PLATE", "chassis", (f * 2.3, .016, f * 2.1), (x, w - .010, z), .006, 1)))
        prof = [(.02, -.20 * k), (f, -.20 * k), (f, -.19 * k), (r, -.185 * k), (r, -.045 * k), (f, -.040 * k), (f, -.03 * k), (.02, -.03 * k)]
        self.add(o.on(revolve("WINCH DRUM", "body", prof, v.pick(40, 12, 8), "y", 30, closed=True).moved(t=(x, w, z)),
                      revolve("WINCH GEAR", "chassis", [(0, -.24 * k), (r * .55, -.24 * k), (r * .7, -.225 * k), (r * .7, -.19 * k), (0, -.19 * k)], v.pick(32, 10, 8), "y", 30).moved(t=(x, w, z))))
        turns = 7 if v.close else 3
        dw = .13 * k / turns
        self.add(o.on(*(revolve("WINCH ROPE", "steel", [(r, -.05 * k - dw * q - dw), (r + dw * .45, -.05 * k - dw * (q + .75)), (r + dw * .45, -.05 * k - dw * (q + .25)), (r, -.05 * k - dw * q)], v.pick(40, 14, 8), "y", 60).moved(t=(x, w, z)) for q in range(turns))))
        if self.p.jib:
            return
        e = self.last.pin[0]
        rs = self.sheave
        self.add(o.on(self.disc("ROPE SHEAVE", "steel", e, tz + rs, rs, -self.off - .014, -self.off + .014, .005, v.pick(32, 10, 8))))
        if v.pose != "folded":
            y = -self.off - self.bw / 2 - .035
            self.add(o.on(tube("WINCH ROPE", "steel", [(x, w - .11 * k, z + r + .004), (heads[0], y, tz + .20 * k), (heads[-1], y + .01, tz + 2 * rs), (e, -self.off, tz + 2 * rs + .006)], .006, v.pick(8, 4, 3))))

    def jib(self, o, heads, tz):
        """The jib: a second, smaller knuckle at the boom's end, its own cylinder beside the boom, its own extensions."""
        self.fine = False
        v, p, k = self.v, self.p, self.k * .46
        pin, ang, out = p.jib
        n = N.jib_long(self.S)
        out = out or (0.0,) * n[2]
        e = heads[-1]
        half = .10 * k + .008
        wj = -self.off - self.bw / 2 - half - .016 - 2 * .030 * k - .02
        L = heads[-1] + .13 * self.k
        if v.near:                                                         # the arm it sits on, held in the last extension's end
            self.add(o.on(plate("JIB ARM", "chassis", hull((L, 0, .055 * k * 2.2), (L - .95 * self.k, -.02 * k, .10 * k), (L - .2 * self.k, .10 * k, .10 * k)), SIDE, wj - half, wj + half, self.bev(.004)),
                          rbox("JIB HOLDER", "chassis", (.09 * self.k, abs(wj + self.off) + half + .03, .13 * self.k), (e - .03, (wj - self.off) / 2 + .01, tz), .008, 1)))
        else:
            self.add(o.on(rbox("JIB ARM", "chassis", (.95 * self.k, 2 * half, .15 * k), (L - .47 * self.k, wj, 0), 0, 0)))
        ps, self.arm = self.arm, []
        a, j = Lay(o.o, o.a), Lay(o.at(L, 0), ang)
        self.knuckle(a, L, j, ang - o.a, k, wj, half, 0)
        bw, bh = .25 * k + .012, .36 * k + .02
        side = wj - half - .016 - 2 * .030 * k - .02 - bw / 2
        i = len(self.arm)
        hs, jz, _t = self.telescope(j, side, bw, bh, -.2 * k, out, n[0], k, .055 * k, n[2], "chassis")
        if v.near:
            self.add(j.on(self.disc("KNUCKLE HUB", "chassis", 0, 0, .10 * k, side + bw / 2 - .01, wj - half - .016, .003, v.pick(28, 12, 6))))
        self.jib_at = (len(ps) + i, len(ps) + len(self.arm))           # which pieces of the arm its box and extensions are
        self.fine = v.close and self.lean < 2
        self.arm = ps + self.arm
        self.jib_side = side - bw / 2
        return j.p3(self.last.pin[0], side, jz)

    # -------------------------------------------------------------------------------------------------- what hangs on it
    def hang(self, tip):
        """On the road the hook lies back along the boom's free side (the cylinders are on the other), over a peg with a clip: folded that side looks up.
        Over the bed without a jib and at work it hangs straight down."""
        v = self.v
        tool, jib = v.tool, bool(self.p.jib)
        road = v.pose == "folded" or v.pose == "bed" and (jib or tool in LAID or tip[2] - N.hang(v) < OVER)       # (what would reach the bed's floor lies on it)
        if road and tool in N.TURNED:
            tool = "rotator"                                               # the tool itself rides on the bed
        elif road and tool in LAID:
            tool = "hook"                                                  # it was taken off the hook
        if tool == "winch":
            if not jib and v.pose != "folded":
                return self.rope()
            self.parked()
            if not jib:
                return
            tool = "hook"                                                  # the jib has a hook of its own
        i = len(self.arm)
        if road:
            p2, tilt = self.stowed(LINKS[tool](self), tool)
        else:
            self.add([p.moved(t=tip) for p in (whole(LINKS[tool](self)) if tool in LINKS else TOOLS[tool](self))])
            self.hung.append((i, len(self.arm)))
        if v.tool in N.TURNED and v.near:
            f = N.tool_scale(self.S)
            a, d = (self.last.lay.a, tilt) if road else (0.0, math.pi / 2)
            top = self.last.lay.at(*p2) if road else (tip[0], tip[2] + LINKS["rotator"](self)[1])
            down = (-math.cos(d), -math.sin(d))                        # the rotator's own down
            c, s = math.cos(a), math.sin(a)
            at = (top[0] + .11 * f * (down[0] * c - down[1] * s), top[1] + .11 * f * (down[0] * s + down[1] * c))
            self.tool_hoses(at, .085 * f)

    def tool_hoses(self, at, r):
        """Two hoses from the last head, where the reels' hoses end, round the pin to the rotator at ``at`` (u, z)."""
        v, E = self.v, self.last
        out = pin_out(self) + .035                                     # beside the pin's end
        for q in range(2):
            y = E.w - max(out, E.half + .03) - q * .030
            end = (at[0], E.w - r, at[1] - .035 * q)
            P = [E.lay.p3(E.heads[-1][1], E.w - E.half - .014 - q * .022, E.pin[1] + .02), E.lay.p3(E.pin[0], y, E.pin[1]), (end[0], y, end[2]), end]
            self.add(tube("TOOL HOSE", "dark", P, .010, v.pick(6, 5, 3), spline=v.pick(5, 3, 0)))

    def put(self, ps, at, a, spin=False):
        """Pieces that hang down from their origin, laid with that point ``at`` a place on the boom's end and down turned to ``a`` (0 = back along the
        boom, 90 degrees = away from it)."""
        E = self.last
        if spin:
            ps = [p.moved(SPIN) for p in ps]
        ps = [p.moved(rot(a - math.pi / 2), (at[0], 0, at[1])) for p in ps]
        return ps, [p.moved(t=(0, E.w, 0)) for p in E.lay.on(*ps)]

    def free(self, ps, gap=FREE) -> bool:
        """Do pieces (in the axes of the boom's end) lie clear of its heads and its box?"""
        E = self.last
        P = np.concatenate([p.V for p in ps])
        for a, b, z in [*E.heads, *((p[1], q[0], q[2]) for p, q in zip(E.heads, E.heads[1:])), (-9.0, E.heads[0][1], E.box)]:
            dx = np.maximum(np.maximum(a - P[:, 0], P[:, 0] - b), 0)
            if (np.hypot(dx, np.maximum(z - P[:, 2], 0)) < gap).any():
                return False
        return True

    def stowed(self, links, tool):
        """Both links laid along the boom: the shackle up from the pin, the hook back over the heads, as flat as they let it."""
        out, z, body = links
        E, spin = self.last, tool != "rotator"
        at, depth = E.pin, -z
        for up in range(50, 96, 5):
            a = math.radians(up)
            p2 = (at[0] - depth * math.cos(a), at[1] - depth * math.sin(a))
            if self.free(self.put(body, p2, 0.0, spin)[0]):
                tilt = 0.0
                break
        else:
            tilt = next((q for q in (math.radians(d) for d in range(1, 80)) if self.free(self.put(body, p2, q, spin)[0])), math.radians(80))
        first = self.put(out, at, a)[1] if out else []
        flat, laid = self.put(body, p2, tilt, spin)
        i = len(self.arm)
        self.add(first, laid)
        self.hung.append((i, len(self.arm)))                           # which pieces of the arm hang (the test for the free hook asks)
        self.held(p2, tilt, tool)
        return p2, tilt

    def held(self, p2, tilt, tool):
        """What holds it: a peg through the hook's bend with a spring clip, or two arms and a strap round the rotator."""
        v, E, k = self.v, self.last, self.k
        if not v.near:
            return
        c, s = math.cos(tilt), math.sin(tilt)
        on = lambda ps: self.add([p.moved(t=(0, E.w, 0)) for p in E.lay.on(*ps)])                # noqa: E731
        foot = lambda x: min(E.heads, key=lambda h: abs((h[0] + h[1]) / 2 - x)) if x > E.heads[0][0] else (x - .03, x + .03, E.box)      # noqa: E731
        if tool == "rotator":
            f = N.tool_scale(self.S)
            r, along = .085 * f, .12 * f
            x, z = p2[0] - along * c, p2[1] - along * s
            h = foot(x)
            R = r + .016
            legs = [rbox("TOOL HOLDER", "chassis", (.045, .012, h[2] - z + .01), ((h[0] + h[1]) / 2, q * (R + .004), (h[2] + z) / 2), .003, 1) for q in (1, -1)]
            t = np.radians(np.linspace(0, -180, v.pick(16, 8, 5)))
            on(legs + [bar("HOLDER STRAP", "orange_plate", [((h[0] + h[1]) / 2, (R + .004) * math.cos(q), z + (R + .004) * math.sin(q)) for q in t], [(-.02, -.002), (.02, -.002), (.02, .002), (-.02, .002)], (1.0, 0, 0)),
                       rbox("TOOL HOLDER", "chassis", (.045, 2 * R + .02, .012), ((h[0] + h[1]) / 2, 0, h[2] - .004), .002, 1)])
            return
        size = (.24 * k + .05, .17 * k) if tool == "winch" else (.28 * k + .06, -.035 * k)
        along = size[1] + size[0] * .59                                # the middle of the hook's bend
        side = -.12 * .34 * size[0]
        x, z = p2[0] - along * c, p2[1] - along * s
        h = foot(x)
        x = min(max(x, h[0] + .012), h[1] - .012)
        r, top = .009 + .006 * k, z - .045 * size[0] - .035
        on([revolve("HOOK PEG", "chassis", [(0, top), (r * .8, top), (r, top + .004), (r, h[2] + .004), (0, h[2] + .004)], v.pick(18, 8, 6), "z", 30).moved(t=(x, side, 0)),
            tube("PEG CLIP", "galv", [(x - r * 2.4, side, top + .012), (x + r * 2.4, side, top + .012)], .0035, v.pick(8, 4, 3))])

    def rope(self):
        """The winch's rope from the sheave straight down to its hook."""
        v, E, k, rs = self.v, self.last, self.k, self.sheave
        R = rs + .006
        x, z = E.lay.at(E.pin[0], E.pin[1] + rs)
        top = [(x + R * math.cos(q), z + R * math.sin(q)) for q in np.linspace(max(E.lay.a + math.pi / 2, .2), 0, 5)]
        end = (x + R, z - rs - .34 * k - .10)
        i = len(self.arm)
        self.add(tube("WINCH ROPE", "steel", [(u, E.w, q) for u, q in [*top, end]], .006, v.pick(8, 4, 3)), [p.moved(t=(end[0], E.w, end[1])) for p in LINKS["winch"](self)[2]])
        self.hung.append((i, len(self.arm)))

    def parked(self):
        """The winch's hook on its peg on the free side of the outer boom, beside the drum it comes from."""
        E, k = self.first, self.k
        self.last, keep = E, self.last
        x = self.drum[0] + .30 * k + .02
        body = LINKS["winch"](self)[2]
        d = next(q for q in np.arange(.02, .6, .005) if self.free(self.put(body, (x, E.box - q), math.pi, True)[0]))
        i = len(self.arm)
        self.add(self.put(body, (x, E.box - d), math.pi, True)[1])
        self.hung.append((i, len(self.arm)))
        X, y, z = self.drum[0], self.drum[1], self.drum[2]
        r = .11 * k + .02
        edge = [] if self.p.jib else [E.lay.p3(x - .14 * k, y + .02, E.box - .012)]
        self.add(tube("PARKED ROPE", "steel", [E.lay.p3(X, y, z - r - .006), *edge, E.lay.p3(x, E.w, E.box - d)], .006, self.v.pick(8, 4, 3)))
        self.held((x, E.box - d), math.pi, "winch")
        self.last = keep


def floor_of(S, how="seat") -> float:
    """The floor of the place beside the column: over the legs swung up beside it."""
    k = S.s
    return max(S.floor if how != "cabin" else 0, .95, .05 + .46 * k + .30, .02 + (.22 * k + .03) / 2 + .63 * k + .192 + .05 + .13)


def seat_top(S, how="seat") -> float:
    """How high the place beside the column stands above the frame: the seat's back, the stand's rail, the cabin's lamps."""
    return floor_of(S, how) + {"seat": 1.245, "stand": 1.24, "cabin": CAB_HIGH + .08}[how]


def too_wide(v, kind=Work) -> bool:
    """Does its place stand out beside the truck, or in the legs' way, when the boom lies over the bed?"""
    if v.pose != "bed" or v.control not in UP:
        return False
    w = kind(v)
    if v.crane_at != "rear" and abs(w.p.turn - math.pi) > .05:
        return True
    half = (CABIN if v.control == "cabin" else SEAT) / 2
    y = w.p.side + w.seat_w + half if v.crane_at == "rear" else w.seat_w + half - w.p.side
    return y > w.wide + .02


def deep(v, kind=Work) -> float:
    """Metres of the truck it takes, front to back."""
    w = kind(v)
    tool = v.tool in N.TURNED
    laid = pin_out(w) + .080 if tool else .47 * (.28 * w.k + .06) + .01    # half of what lies along the boom: the rotator's hoses, the flat hook
    at, half = w.off, w.bw / 2 + .012                                      # the middle of the last boom
    back = at + half
    if w.p.jib:
        k = w.k * .46
        at += w.bw / 2 + 2 * (.10 * k + .008) + 2 * (.016 + .06 * k + .02) + (.25 * k + .012) / 2
        half = (.25 * k + .012) / 2 + .020
    elif v.tool == "winch":
        back += .24 * w.k
    elif tool and not w.inside:
        back += .10
    back = max(back, at + half, at + laid)
    beside = {"remote": .10 + .09 * (3 if w.k < .9 else 4), "levers": .08 + .09 * (3 if w.k < .9 else 4)}.get(v.control, 0.0)
    if v.pose == "bed" and v.crane_at == "rear" and v.control in UP:       # it lies forward, its place stands behind it
        back = max(back, BACK - w.seat_u())
    return w.ahead + max(back, w.tw / 2 + beside, w.tw / 2 + .03) + .01
