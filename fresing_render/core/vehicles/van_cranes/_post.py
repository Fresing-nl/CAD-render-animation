"""The little column crane (task 0897a): a post on a plate, an arm on its head that a strut holds up, a winch worked by hand or by a motor. ``column.py`` stands it on a corner
of the bed, ``door.py`` beside a door inside. The strut's length never changes: another hole of the arm gives another slope. Folded, the arm hangs down along the post."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from ..cranes import _numbers as N
from ..cranes import _shape, _tools
from ..kit import SIDE, plate, revolve, rounded, tube

rbox, Lay = _shape.rbox, _shape.Lay
TAKES = .36                             # it stands on so much of the floor, lengthwise and across


@dataclass(frozen=True)
class Post:
    label: str
    tonnes: float
    high: float                         # the arm's pin above the floor
    main: float                         # the arm pushed in
    step: float                         # what its inner tube adds
    s: float                            # how thick everything is


# one seller's figures for 500 kg: its own weight 34 kg, arm 1.10 - 1.55 m, hook up to 1.94 m; the others are drawn from it (tasks/0883/REF-cranes.md)
POSTS = {
    "p150": Post("150 kg", .018, 1.30, .70, .30, .62),
    "p250": Post("250 kg", .024, 1.50, .85, .35, .72),
    "p500": Post("500 kg", .034, 1.70, 1.05, .45, .85),
    "p1000": Post("1,000 kg", .062, 1.75, 1.15, .50, 1.05),
}


def post(v) -> Post:
    """The size, no higher than the roof lets it be, and its arm never longer than the post when it hangs along it."""
    P, roof = POSTS[v.size], N.asked(v, "inside_high")
    high = min(P.high, roof - .16) if roof else P.high
    return replace(P, high=round(high, 3), main=round(min(P.main, high - .42), 3))


class Work(_shape.Work):
    """Its plane is the arm's: u out along the arm, z up; w to the side."""
    legs_at, tank, under = (), False, None

    def __init__(self, v, lean=0):
        P = self.P = post(v)
        self.v, self.b, self.lean, self.fine, self.k, self.S = v, _shape.Bench(v), lean, v.close, P.s, P
        self.group, self.arm, self.lit, self.inside, self.jib_at = [], [], [], True, (0, 0)
        self.r = .032 * P.s + .012                                     # the post
        self.aw, self.ah = .048 * P.s + .016, .062 * P.s + .018           # the arm
        self.head = (self.r + .055 * P.s + self.ah / 2 + .01, P.high)
        self.ahead = TAKES / 2
        self.p = self.stands()

    def stands(self):
        v, P = self.v, self.P
        right = v.corner == "right"
        half = N.asked(v, "wide", 2.05) / 2
        side = (half - .06 - TAKES / 2) * (-1 if right else 1)
        out, a = 0.0, 0.0
        way = 1 if v.crane_at == "rear" else -1                         # over the bed: away from the end it stands at
        turn = 0.0 if way > 0 else math.pi
        if v.pose == "folded":
            a = -math.pi / 2
        elif v.pose == "work":
            ask = v.turn if v.turn is not None else {"rear_door": 0.0, "side_door": 90.0}.get(N.asked(v, "door", ""), 60.0 if v.crane_at == "rear" else 95.0) * (1 if right else -1)
            turn = math.pi + math.radians(ask)
            a = math.radians(0.0 if N.asked(v, "inside_high") else N.asked(v, "slope") if N.asked(v, "slope") is not None else 20.0)
            reach = v.reach if v.reach is not None else P.main + self.head[0] + .6 * P.step
            out = min(P.step, max(0.0, (reach - self.head[0]) / math.cos(a) - P.main))
        return N.Plan(P, 1, self.head, self.head, a, a, (out,), N.along(self.head, a, P.main + out), turn, "up", (), side)

    def make(self):
        self.stand()
        self.does("column", self.column)
        self.does("main", self.beam)
        self.does("hung", self.rope)
        p = self.p
        for a, b, h in (((0.0, 0.0), (0.0, p.p1[1]), 2 * self.r), (p.p1, p.tip, self.ah)):
            self.b.far.append(tube("CRANE FAR", "body", [(a[0], 0, a[1]), (b[0], 0, b[1])], h, 4, caps=False))
        return self.finish()

    def stand(self):
        v, k, y, b = self.v, self.k, self.p.side, self.base
        a = .20 * k + .10
        self.zb = .34 * k + .06                                        # as high as the socket the post turns in
        b(rbox("COLUMN PLATE", "body", (a, a, .012), (0, y, .007), .006, v.pick(2, 1, 0)))
        r = self.r + .012
        b(revolve("COLUMN SOCKET", "body", [(self.r + .002, .013), (r, .013), (r, self.zb), (self.r + .002, self.zb)] if v.near else [(0, .013), (r, .013), (r, self.zb), (0, self.zb)], v.pick(32, 10, 5), "z", 30, closed=v.near).moved(t=(0, y, 0)))
        if not v.near:
            return
        for q in range(4):
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]
            g = plate("COLUMN GUSSET", "body", [(r - .003, .012), (a / 2 - .008, .012), (a / 2 - .008, .03), (r + .012, self.zb * .62), (r - .003, self.zb * .62)], SIDE, -.004, .004)
            b(g.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (0, y, 0)))
            sx, sy = [(1, 1), (1, -1), (-1, 1), (-1, -1)][q]
            b(revolve("BASE BOLT", "galv", [(0, 0), (.012, 0), (.012, .010), (0, .010)], 6, "z", 30).moved(t=(sx * (a / 2 - .022), y + sy * (a / 2 - .022), .013)))
        b(revolve("SWING LOCK", "yellow_hose", [(0, 0), (.007, 0), (.007, .05), (.016, .05), (.016, .066), (0, .066)], v.pick(14, 6, 5), "y", 30).moved(t=(0, y + r - .003, self.zb - .035)))

    def column(self):
        v, k, r = self.v, self.k, self.r
        (u1, z1), n = self.p.p1, v.pick(32, 10, 5)
        self.add(tube("CRANE COLUMN", "body", [(0, 0, .03), (0, 0, z1 + .02)], r, n))
        wall = self.aw / 2 + .010                                      # the head's two cheeks, the arm between them
        self.eye = (0.0, z1 + .055 * k + .03)                             # the sheave on the post's head
        self.low = (r + .018, z1 - .40 * k - .03)                         # the strut's lower pin
        P = _shape.hull((-r * .6, z1 - .08 * k, .014), (*self.eye, .030 * k + .010), (u1, z1, .026 * k + .008), (r * .5, z1 - .12 * k, .014))
        if not v.near:
            self.add(self.flat("COLUMN HEAD", "body", P, 0, 2 * wall))
            self.add(rbox("WINCH", "chassis", (.13 * k, .16 * k, .13 * k), (-r - .085 * k, 0, z1 - .62 * k), 0, 0))
            return
        self.add(self.two("COLUMN HEAD", "body", P, wall + .003, .006), self.pin(u1, z1, .010 * k + .003, wall + .018))
        self.add(self.disc("TOP SHEAVE", "steel", *self.eye, .030 * k + .006, -.010, .010, .002, v.pick(28, 12, 6)), self.pin(*self.eye, .007 * k, wall + .014)[:1])
        self.add(self.two("STRUT BRACKET", "body", _shape.hull((*self.low, .014), (r * .4, self.low[1] + .024, .010), (r * .4, self.low[1] - .024, .010)), .018, .006), self.pin(*self.low, .007 * k + .002, self.aw / 2 + .042)[:1])
        self.winch()

    def winch(self):
        """On a plate at the post's back: a drum with its rope, a gear and a crank, or a motor beside the drum with a box on a cable."""
        v, k, r = self.v, self.k, self.r
        self.drum = (-r - .085 * k, self.p.p1[1] - .62 * k)
        (u, z), n = self.drum, v.pick(28, 12, 6)
        w = .045 * k + .010
        add = self.add
        add(rbox("WINCH PLATE", "chassis", (.014, 2 * w + .03, .20 * k), (-r - .006, 0, z), .004, 1), *(rbox("WINCH CHEEK", "galv", (.13 * k, .006, .12 * k), (u + .012 * k, s * (w + .004), z), .012, v.pick(2, 1, 0)) for s in (1, -1)))
        add(self.disc("WINCH DRUM", "steel", u, z, .026 * k, -w, w, 0, n))
        add(revolve("WINCH ROPE", "steel", [(.026 * k, -w + .003), (.040 * k, -w + .003), (.040 * k, w - .003), (.026 * k, w - .003)], n, "y", 30, closed=True).moved(t=(u, 0, z)))
        if v.winch == "hand":
            y = w + .012
            add(self.disc("WINCH GEAR", "galv", u, z, .050 * k, y, y + .008, .001, v.pick(36, 14, 8)))
            c = (u - .045 * k, z - .045 * k)
            add(tube("WINCH CRANK", "galv", [(c[0], y, c[1]), (c[0], y + .030, c[1]), (c[0] - .02, y + .032, c[1] + .16 * k), (c[0] - .02, y + .034, c[1] + .165 * k)], .007, v.pick(10, 5, 4)),
                revolve("CRANK HANDLE", "yellow_hose", [(0, 0), (.013, 0), (.015, .03), (.013, .085), (0, .085)], v.pick(16, 6, 5), "y", 30).moved(t=(c[0] - .02, y + .036, c[1] + .155 * k)))
        else:
            add(self.disc("WINCH MOTOR", "black", u, z, .046 * k, w + .008, w + .008 + .16 * k, .006, v.pick(28, 10, 6)), self.disc("WINCH GEARBOX", "chassis", u, z, .052 * k, -w - .008 - .06 * k, -w - .008, .004, v.pick(28, 10, 6)),
                rbox("WINCH SWITCH", "black", (.05, .07, .10), (-r - .035, 0, z - .20 * k - .02), .010, 1), rbox("REMOTE CONTROL", "yellow_hose", (.03, .05, .12), (-r - .078, 0, z - .20 * k - .05), .010, v.pick(2, 1, 1)),
                tube("HOSE", "dark", [(-r - .078, 0, z - .20 * k - .11), (-r - .07, .02, z - .20 * k - .20), (-r - .04, .045, z - .20 * k - .16), (-r - .035, .034, z - .20 * k - .05)], .005, v.pick(8, 4, 3), spline=v.pick(6, 2, 0)))

    def beam(self):
        """The arm, its inner tube with the holes, the sheave at its end; the strut in one of its holes."""
        v, k, p, P = self.v, self.k, self.p, self.P
        o, (aw, ah) = Lay(p.p1, p.a), (self.aw, self.ah)
        far, out = P.main, p.out[0]
        inner = far - .07
        self.add(o.on(rbox("ARM", "body", (inner + .04, aw, ah), ((inner - .04) / 2, 0, 0), .006, v.pick(2, 1, 0)), rbox("ARM INNER", "galv", (.30 + out, aw - .014, ah - .014), (far - .15 + out / 2 - .02, 0, 0), .004, 1)))
        tip = far + out
        self.tip_eye = (tip, .012)
        if not v.near:
            return
        rs = .030 * k + .006
        if v.close:
            self.add(o.on(*(self.disc("ARM HOLE", "black", inner + .05 + .06 * q, 0, .006, *sorted((s * (aw / 2 - .0072), s * (aw / 2 - .0062))), 0, 10) for q in range(int(max(0, out) / .06)) for s in (1, -1))))
        self.add(o.on(self.disc("ARM PIN", "yellow_hose", inner - .04, 0, .007, -aw / 2 - .012, aw / 2 + .012, .001, v.pick(14, 6, 5)), rbox("ARM COLLAR", "body", (.03, aw + .012, ah + .012), (inner - .005, 0, 0), .004, 1)))
        self.add(o.on(self.disc("ROPE SHEAVE", "steel", *self.tip_eye, rs, -.010, .010, .002, v.pick(28, 12, 6)),
                      *self.two("ARM TIP", "galv", _shape.hull((*self.tip_eye, rs * .72), (tip - .045, 0, ah * .36)), .017, .005), *self.pin(*self.tip_eye, .007 * k, .030)[:1]))
        # the strut: always as long, from the post's bracket to the hole of the arm it reaches; folded it hangs along the post
        a, L = self.low, .46 * k + .03
        if v.pose == "folded":
            b = (a[0], a[1] - L)
        else:
            dx, dz = p.p1[0] - a[0], p.p1[1] - a[1]
            h = dx * math.cos(p.a) + dz * math.sin(p.a)
            d = -h + math.sqrt(max(0.0, h * h - dx * dx - dz * dz + L * L))
            b = o.at(d, 0)
        q = Lay(a, math.atan2(b[1] - a[1], b[0] - a[0]))
        t, h = aw / 2 + .024, .022 * k + .008
        bar = rounded([(-h, -h), (L + h, -h), (L + h, h), (-h, h)], h * .9, v.pick(5, 2, 1))
        self.add(q.on(*self.two("ARM STRUT", "chassis", bar, t, .008)))
        if v.pose != "folded":
            self.add(self.disc("STRUT PIN", "yellow_hose", *b, .007, -t - .014, t + .014, .001, v.pick(14, 6, 5)))

    def rope(self):
        """From the drum over the post's head and the arm's end to the hook: at work straight down, else pulled up short."""
        v, k, p = self.v, self.k, self.p
        o = Lay(p.p1, p.a)
        x, z = o.at(*self.tip_eye)
        rs = .030 * k + .008
        h = .13 * k + .05
        if v.pose == "work":
            over = -v.frame_z
            c, s = math.cos(p.turn), math.sin(p.turn)
            X, Y = x * c, p.side + x * s
            if N.asked(v, "bed") and 0 <= (X if v.crane_at == "rear" else -X) + .1 and abs(Y) < N.asked(v, "wide", 2.05) / 2 + .1:
                over = 0.0                                             # it hangs over the bed
            want = (v.lift if v.lift is not None else .60) - v.frame_z + h
            low = min(z - .10, max(want, over + h + .05))
        else:
            low = z - rs - .05
        down = (x + rs, z)
        if v.near:
            u, zd = self.drum
            top = (self.eye[0], self.eye[1] + rs)
            along = [o.at(.02, rs + .010), o.at(self.tip_eye[0], rs + .012)]
            pts = [(u - .035 * k, zd), (-rs, self.eye[1]), top]
            if v.pose == "folded":
                pts += [(self.eye[0] + rs * .8, self.eye[1] + rs * .55), along[1], (down[0], low)]
            else:
                pts += [along[1], (down[0], z), (down[0], low)]
            self.add(tube("WINCH ROPE", "steel", [(a, 0, b) for a, b in pts], .0035 + .0015 * k, v.pick(8, 4, 3)))
            self.add(revolve("ROPE STOP", "yellow_hose", [(0, 0), (.018, .004), (.018, .034), (0, .038)], v.pick(18, 8, 5), "z", 30).moved(t=(down[0], 0, low - .004)))
        else:
            self.add(tube("WINCH ROPE", "steel", [(down[0], 0, z), (down[0], 0, low)], .006, 3, caps=False))
        self.add([q.moved(t=(down[0], 0, low)) for q in _tools.hook_shape(self, h)])
