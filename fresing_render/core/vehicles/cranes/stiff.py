"""Stiff telescopic cranes behind the cab (task 0897a): one boom that does not fold, two to four sections, a rope winch at its rear end and a hook block; for the road it lies over the
bed. Sizes from a maker's sheets: ``tasks/0883/REF-cranes.md``. In ``N.STIFF`` ``main`` is the boom pushed in and ``high`` its pin."""
from __future__ import annotations

import functools
import math

import numpy as np

from . import _kit as K
from . import _numbers as N
from . import _shape, _tools
from ..kit import SIDE, bar, plate, revolve, rounded, tube
from ..truck_frame import Crane, Field, Number, Option

ROPE = .55                              # the hook block hangs at least this far under the boom's end
WALL = 1.14                             # a flat bed's front wall above the frame, and a hand
LYING = math.radians(1.0)


def lifting(S, a) -> tuple:
    """The lifting cylinder's pins: low on the column, under the boom."""
    k, p = S.s, pin(S)
    return (.24 * k, .10 + 1.12 * k), N.along(p, a, 2.0 * k, -.27 * k - .03)


def pin(S) -> tuple:
    return -.32 * S.s, S.high


@functools.lru_cache(64)
def steepest(S) -> float:
    shut = math.dist(*lifting(S, LYING))
    return next(a for a in (math.radians(d) for d in range(76, 20, -1)) if math.dist(*lifting(S, a)) <= 1.84 * shut)


def block(k) -> float:
    """How high the hook block is."""
    return .62 * k + .10


def plan(v) -> N.Plan:
    S, n = N.of(v), N.count(v)
    p1, back = pin(S), 0.0 if v.crane_at == "rear" else math.pi
    legs = v.legs if v.legs != "auto" else "down" if v.pose == "work" else "up"
    if v.pose != "work":
        return N.Plan(S, n, p1, p1, LYING, LYING, (0.0,) * n, N.along(p1, LYING, S.main), back, legs)
    # At work behind the cab the ram must pass beside a container’s front rail. Keep explicit turns.
    ask = v.turn if v.turn is not None else (75.0 if v.crane_at == "behind_cab" else 60.0)
    if v.crane_at == "behind_cab":
        ask = max(-N.BESIDE, min(N.BESIDE, ask))
    far = S.main + S.step * n
    reach = v.reach or round((S.main + .55 * S.step * n) * .72 * 2) / 2
    up = (v.lift if v.lift is not None else 3.0) - v.frame_z + block(S.s) + ROPE
    dx = max(.3, reach - p1[0])
    a = max(math.atan2(up - p1[1], dx), min(math.radians(38), math.acos(min(1.0, dx / far))), 0.0)     # as steep as looks right, the rope does the rest
    a = min(a, steepest(S))
    d = min(far, max(S.main, dx / math.cos(a)))
    more = (d - S.main) / n
    return N.Plan(S, n, p1, p1, a, a, (more,) * n, N.along(p1, a, d), math.pi + math.radians(ask), legs)


class Work(_shape.Work):
    plan = staticmethod(plan)

    def __init__(self, v, lean=0):
        super().__init__(v, lean)
        out = self.box()[0] / 2 + .012 + .024 + .010 * self.k - self.cheek - .022 - .012 * self.k
        self.seat_w += max(0.0, out)
        self.ahead += max(0.0, out) if v.control == "seat" else 0.0
        self.tail = .76 * self.k + .14                                 # the boom's rear end with its winch, behind the axis
        if v.crane_at != "rear":
            self.ahead = max(self.ahead, self.tail)

    def box(self) -> tuple:
        return .27 * self.k + .02, .36 * self.k + .04

    def make(self):
        self.stand()
        self.legs()
        self.second()
        self.supply()
        self.does("column", self.column)
        self.does("main", self.boom)
        self.does("hung", self.rope)
        self.does("seat", {"remote": self.remote, "levers": self.levers, "seat": self.high_seat}[self.v.control])
        p = self.p
        for a, b, h in (((0.0, 0.0), p.p1, .26 * self.k), (p.p1, p.tip, .22 * self.k)):
            self.b.far.append(tube("CRANE FAR", "body", [(a[0], 0, a[1]), (b[0], 0, b[1])], h, 4, caps=False))
        return self.finish()

    def column(self):
        v, k, zs = self.v, self.k, self.zs
        (u1, z1), t = self.p.p1, .024 + .010 * k
        in_ = self.box()[0] / 2 + .012
        y, h = in_ + t / 2, z1 - zs
        P = rounded([(-.34 * k, zs), (.36 * k, zs), (.36 * k, zs + .22 * k), (.10 * k, zs + .45 * h), (u1 + .17 * k, z1 + .02), (u1 + .10 * k, z1 + .15 * k), (u1 - .10 * k, z1 + .15 * k), (u1 - .19 * k, z1), (-.46 * k, zs + .40 * h)], .04 * k, v.pick(5, 2, 1))
        if not v.near:
            self.add(self.flat("CRANE COLUMN", "body", P, 0, 2 * (in_ + t)))
            return
        self.add(self.two("CRANE COLUMN", "body", P, y, t))
        self.add(rbox("COLUMN FOOT", "body", (.66 * k, 2 * in_ + .002, .08 * k), (0, 0, zs + .04 * k), .004, 1),
                 bar("COLUMN BACK", "body", [(-.33 * k, 0, zs + .02), (-.44 * k, 0, zs + .40 * h)], [(-.008, -in_ - .001), (.008, -in_ - .001), (.008, in_ + .001), (-.008, in_ + .001)], (1.0, 0, .001)))
        a = lifting(self.S, self.p.a)[0]
        self.add(self.pin(*a, .045 * k, y + t / 2 + .012), self.pin(u1, z1, .055 * k, y + t / 2 + .014))
        for s in (1, -1):
            for q, r in ((a, .085 * k), ((u1, z1), .11 * k)):
                self.add(self.disc("COLUMN BOSS", "body", *q, r, *sorted((s * (y + t / 2 - .002), s * (y + t / 2 + .008))), .003, v.pick(32, 10, 8)))

    def boom(self):
        """The box with its sections one in the other, the lifting cylinder under it, the winch on its rear end, the sheaves at its head."""
        v, k, S, p = self.v, self.k, self.S, self.p
        o = Lay(p.p1, p.a)
        bw, bh = self.box()
        keep, self.off = self.off, 0.0
        base = -.42 * k - .10
        heads, tz, _top = self.telescope(o, 0.0, bw, bh, base, p.out, S.main, k, 0.0, p.n, rams=False)
        self.off, self.heads = keep, heads
        a, b = lifting(S, p.a)
        r = .085 * k
        lug = _shape.hull((2.0 * k, -.27 * k - .03, .07 * k), (1.78 * k, -bh / 2 + .02, .02), (2.22 * k, -bh / 2 + .02, .02))
        if v.near:
            self.add(o.on(*self.two("CYLINDER LUG", "body", lug, r * .70 + .016, .022), *self.pin(2.0 * k, -.27 * k - .03, .040 * k, r * .70 + .042)))
        self.ram(a, b, r, 0.0, math.dist(*lifting(S, LYING)) * .985)
        # the winch behind the pin, over the box; the rope along the boom's top
        x, z, n = -.24 * k - .04, bh / 2 + .17 * k, v.pick(36, 12, 6)
        w = bw / 2 - .01
        self.add(o.on(revolve("WINCH DRUM", "chassis", [(0, -w), (.15 * k, -w), (.15 * k, -w + .02), (.09 * k, -w + .02), (.09 * k, w - .02), (.15 * k, w - .02), (.15 * k, w), (0, w)] if v.near else [(0, -w), (.13 * k, -w), (.13 * k, w), (0, w)], n, "y", 30).moved(t=(x, 0, z))))
        if not v.near:
            return
        self.add(o.on(revolve("WINCH ROPE", "steel", [(.09 * k, -w + .022), (.118 * k, -w + .022), (.118 * k, w - .022), (.09 * k, w - .022)], n, "y", 30, closed=True).moved(t=(x, 0, z)),
                      *(rbox("WINCH PLATE", "chassis", (.26 * k, .014, .24 * k), (x, s * (w + .009), z - .06 * k), .010, 1) for s in (1, -1))))
        e, rs = self.last.pin[0], self.sheave + .02
        self.rs, self.eye = rs, (e + .02, self.last.pin[1] + rs * .5)
        q = self.eye
        top = bh / 2 + .10 * k + .03
        self.add(o.on(*(self.disc("ROPE SHEAVE", "steel", *q, rs, s * .045 - .013, s * .045 + .013, .004, v.pick(32, 12, 8)) for s in (1, -1)),
                      *(plate("HEAD CHEEK", "chassis", _shape.hull((*q, rs * .85), (heads[-1] - .03, self.last.pin[1] + rs * .5, rs * .7)), SIDE, s * .078 - .006, s * .078 + .006) for s in (1, -1)),
                      tube("WINCH ROPE", "steel", [(x + .02, 0, z + .115 * k), (heads[0] - .05, .03, top), (q[0], .045, q[1] + rs + .004)], .006, v.pick(8, 5, 3)),
                      rbox("ROPE GUIDE", "chassis", (.05, .10, top - bh / 2 + .02), (heads[0] - .05, .03, (top + bh / 2) / 2 - .02), .006, 1)))
        for s in (1, -1):
            self.add(o.on(*(g.moved(t=(S.main * .40, s * (bw / 2 + .001), 0)) for g in _shape.badge(s, .12 * k + .03, v.close))))

    def rope(self):
        """The falls of the rope and the hook block, straight down from the head; on the road pulled up short."""
        v, k = self.v, self.k
        if not v.near:
            x, z = self.p.tip
            self.add(rbox("HOOK BLOCK", "yellow_hose", (.24 * k, .12, block(k)), (x, 0, z - ROPE - block(k) / 2 + .1), 0, 0))
            return
        x, z = Lay(self.p.p1, self.p.a).at(*self.eye)
        rs, x1 = self.rs, x + self.rs
        up = (v.lift if v.lift is not None else 3.0) - v.frame_z + block(k)
        low = min(z - ROPE, max(up, block(k) - v.frame_z + .1)) if v.pose == "work" else z - .34 * k - .16     # where the block hangs
        r = .13 * k
        self.add([tube("WINCH ROPE", "steel", [(x1, y, z), (x1 + (r - .02) * q, y, low - .02)], .006, v.pick(8, 4, 3)) for y in (.045, -.045) for q in ((-1, 1) if self.p.n > 2 else (0,))])
        self.add(revolve("BLOCK SHEAVE", "steel", [(0, -.05), (r, -.05), (r, .05), (0, .05)], v.pick(32, 12, 8), "y", 30).moved(t=(x1, 0, low - r)),
                 [plate("HOOK BLOCK", "yellow_hose", _shape.hull((x1, low - r, r + .02), (x1, low - 2.0 * r, r * .8)), SIDE, s * .062 - .008, s * .062 + .008, .003 if v.close else 0) for s in (1, -1)],
                 rbox("BLOCK CROSS", "chassis", (.11 * k, .16, .07 * k), (x1, 0, low - 2.5 * r), .008, 1), [q.moved(t=(x1, 0, low - 2.5 * r - .02)) for q in _tools.hook_shape(self, .30 * k + .06)])


Lay, rbox = _shape.Lay, _shape.rbox


def room(v) -> float:
    w = Work(v)
    (u0, z0), (u1, z1) = lifting(w.S, LYING)
    clear = u0 + (u1 - u0) * (WALL + .085 * w.k * 1.4 - z0) / (z1 - z0)          # where the lifting cylinder is higher than a bed's front wall
    beside = {"remote": .10 + .09 * (3 if w.k < .9 else 4), "levers": .08 + .09 * (3 if w.k < .9 else 4)}.get(v.control, 0.0)
    return round(max(w.S.room, w.ahead + clear + .03, w.ahead + max(.50 * w.k, w.tw / 2 + beside, w.tail if v.crane_at == "rear" else 0, _shape.BACK - w.seat_u() if v.control == "seat" and v.crane_at == "rear" else 0) + .01), 2)


def high(v) -> float:
    S = N.of(v)
    return round(max(S.high + .18 * S.s + .02 + .34 * S.s + math.sin(LYING) * S.main, _shape.seat_top(S) if v.control == "seat" else 0), 3)


def mass(v) -> float:
    S = N.of(v)
    return round(S.tonnes * (1 + .05 * (N.count(v) - S.usual)) + K.UP_TONNES.get(v.control, 0), 3)


_ALL = K.shared(Work)
FIELDS = (
    Field("size", "Size", tuple(Option(i, S.label, 1) for i, S in N.STIFF.items())),
    Number("extensions", "Sections pushed out", 2, 5, 1),
    Field("control", "Worked from", (Option("levers", "Levers beside it", 3), Option("remote", "Remote control", 3), Option("seat", "High seat", 2))),
    K.SWING, K.PAIR, Field("pose", "Stands", (Option("bed", "Lying over the bed for the road", 9), Option("work", "At work", 0), Option("moving", "Ready to lift something", 0))), K.LEGS,
    K.AT_WORK[0], Number("reach", "At work: reach", 3, 18, .5), Number("lift", "At work: hook above the road", 0, 14, .5),
)
MODULE = Crane("stiff", "Telescopic crane, stiff boom", _ALL.pop("make"), weight=.5, fields=FIELDS, needs=(("-closed", "A crane whose boom lies over the bed needs an open bed"), ("-tips", "The boom of this crane lies over the bed: a tipper could not tip"), ("rigid", "The boom of this crane lies where a trailer turns: a tractor cannot carry it")),
               **{**_ALL, "gives": (*_ALL["gives"], "low_boom"), "places": ("behind_cab", "rear"), "room": room, "high": high, "mass": mass})
