"""Small folding cranes for vans with an open bed (task 0897a): the truck's knuckle crane (``cranes/_shape.py``, ``cranes/_numbers.py``) at 1, 2 and 4 tm, behind the cab on the
frame or on a rear corner of the bed; no support leg, one or two. Sizes from a maker's sheets: ``tasks/0883/REF-cranes.md``."""
from __future__ import annotations

import math
from dataclasses import replace

from ..cranes import _kit as K
from ..cranes import _numbers as N
from ..cranes import _shape, _tools
from ..kit import revolve, tube
from ..truck_frame import Crane, Field, Number, Option

RAIL = .155                             # how high a van's frame rail is
EDGE = .07                              # from the bed's side to what stands on it
LEG_TONNES = {"none": 0.0, "one": .08, "two": .13}
rbox, Lay = _shape.rbox, _shape.Lay


def spans(S) -> tuple:
    """Folded: from where to where it reaches along the plane of its booms, counted from the slewing axis; its levers stand behind the column."""
    p1, p2, _a, b = N.folded(S)
    tip = N.along(p2, b, S.outer)
    return min(-.51 * S.s - .125, p1[0] - .19 * S.s, tip[0] - .15 * S.s), p2[0] + .22 * S.s


class Work(_shape.Work):
    wide = 1.02
    under = None                                                       # (a van's tank hangs beside the rail: no studs go down there)
    tank = False                                                       # a small electric pump on the frame does it

    def setup(self, v):
        self.corner = N.asked(v, "corner", "")
        self.legs_at = {"none": (), "one": (-1,), "two": (-1, 1)}[v.support] if not self.corner else ()

    def __init__(self, v, lean=0):
        super().__init__(v, lean)
        k = self.k
        if not self.legs_at:                                           # it stands on a plate, there are no beams
            self.th, self.tw = .06 if self.corner else .10, .34 * k
            self.zc, self.zs = .02 + self.th / 2, .02 + self.th + .24 * k
        if not self.corner and v.pose != "folded":                    # turned, its levers point to the cab
            a = abs(self.p.turn - math.pi)
            self.ahead = max(self.ahead, (.51 * k + .13) * math.cos(min(a, math.pi / 2)) + .10 * math.sin(a))
        if self.corner:
            lo, _hi = spans(self.S)
            half, right = N.asked(v, "wide", 2.05) / 2, self.corner == "right"
            out = self.off + self.bw / 2 + .012 + (.24 * k if v.tool == "winch" else .11 if v.tool in N.TURNED and not self.inside else 0.0)
            laid = self.off + max(self.bw / 2 + .012, _tools.pin_out(self) + .08 if v.tool in N.TURNED else .47 * (.28 * k + .06) + .01)
            fold, bare = max(out, laid) + .01, max(.24 * k, self.past) + .03
            bare, fold = max(bare, .51 * k + .13), max(fold, .51 * k + .13)       # (its levers, when it lies over the bed)
            y = half - EDGE - max(-lo, fold if right else 0.0)
            self.ahead, self.behind = (fold, bare) if right else (bare, fold)
            turn = self.p.turn
            if v.pose == "folded":
                turn = math.pi / 2 if right else -math.pi / 2
            elif v.pose == "work" and v.turn is None:
                turn = math.pi + math.radians(65.0 if right else -65.0)
            self.p = replace(self.p, side=-y if right else y, turn=turn)

    def stand(self):
        v, k, b, y = self.v, self.k, self.base, self.p.side
        hz, a = .02 + self.th, .48 * k + .06
        up = 0.0 if self.corner else .050                              # on the frame it stands on two beams across the rails
        if self.legs_at:
            super().stand()
            return b([rbox("CRANE SUBFRAME", "chassis", (self.front + self.tw, .07, .018), (self.front / 2, s * .385, .010), .004, 1) for s in (1, -1)])
        if up:
            b([rbox("CRANE SUBFRAME", "chassis", (.08, max(.90, 2 * abs(y) + a), up - .003), (x, 0, up / 2 + .001), .006, 1) for x in (a * .28, -a * .28)])
        b(rbox("CRANE BASE PLATE", "body", (a, a, .022), (0, y, up + .012), .008, v.pick(2, 1, 0)), rbox("CRANE BASE", "body", (a * .78, a * .78, hz - up - .02), (0, y, (hz + up + .02) / 2), .010, v.pick(2, 1, 0)))
        prof = [(0, hz), (.25 * k, hz), (.25 * k, hz + .05 * k), (.215 * k, hz + .07 * k), (.215 * k, hz + .19 * k), (.235 * k, hz + .20 * k), (.235 * k, self.zs), (0, self.zs)]
        b(revolve("SLEWING HOUSING", "body", prof if v.near else [(0, hz), (.23 * k, hz), (.23 * k, self.zs), (0, self.zs)], v.pick(40, 12, 6), "z", 30).moved(t=(0, y, 0)))
        if v.near:
            for sx in (1, -1):
                for sy in (1, -1):
                    b(revolve("BASE BOLT", "galv", [(0, 0), (.016, 0), (.016, .014), (0, .014)], 6, "z", 30).moved(t=(sx * (a / 2 - .025), y + sy * (a / 2 - .025), up + .023)))

    def second(self):
        """A crane on the corner of the bed: its legs stand under the bed at the rear, the first below the crane itself."""
        v = self.v
        n = {"none": 0, "one": 1, "two": 2}[v.support] if self.corner else 0
        if not n:
            return
        k, road, floor, how = max(.42, self.k), -v.frame_z, N.asked(v, "bed_floor", .135), self.p.legs
        x, z, r, top = 0.0, -floor - RAIL - .045, .05 * k + .012, -floor + .005      # its beam under the rails, its barrels up to the bed's frame
        s0 = -1 if self.corner == "right" else 1
        half = N.asked(v, "wide", 2.05) / 2 - .10
        y = half + (.30 if how != "up" else 0.0)
        pad = .10 * k + .04
        self.base(rbox("REAR LEG TUBE", "body", (.10, 2 * half - .20 if n == 2 else half + .30, .07), (x, 0 if n == 2 else s0 * (half - .40) / 2 , z), .008, v.pick(2, 1, 0)))
        if v.near:
            self.base([rbox("REAR LEG HANGER", "chassis", (.09, .012, RAIL + .05), (x, s * .413, -floor - RAIL / 2 - .035), .003, 1) for s in (1, -1)])
        low = road + .30
        foot = road + .045 if how == "down" else low - .05
        m = v.pick(24, 8, 5)
        for s in (s0, -s0)[:n]:
            if y > half:
                self.base(rbox("REAR LEG BEAM", "chassis", (.07, .50, .045), (x, s * (y - .25), z), .004, 1))
            q = [revolve("LEG CYLINDER", "chassis", [(0, low), (r, low), (r, top - .015), (r * .85, top), (0, top)], m, "z", 30) if v.near else tube("LEG CYLINDER", "chassis", [(0, 0, low), (0, 0, top)], r, 5, caps=False),
                 self.rod("LEG ROD", "chrome", (0, 0, foot + .02), (0, 0, low + .02), r * .68, m),
                 revolve("LEG FOOT", "chassis", [(0, foot), (pad, foot), (pad, foot + .012), (r * .95, foot + .03), (0, foot + .03)], v.pick(32, 12, 6), "z", 30)]
            if v.near:
                q.append(rbox("LEG CLAMP", "chassis", (2 * r + .03, 2 * r + .03, .08), (0, 0, z), .008, 1))
                q += [revolve("LEG STRIPE", ("lens_red", "plate_white")[c], [(r + .002, low + .03 + .05 * c), (r + .002, low + .08 + .05 * c)], m, "z", 30) for c in range(2)]
            if how == "down":
                q.append(rbox("LEG PLATE", "dark", (.34, .34, .04), (0, 0, road + .02), .012, v.pick(3, 1, 0)))
            self.base([p.moved(t=(x, s * y, 0)) for p in q])

    def bank(self):
        """Its levers on a block behind the column: they turn with it."""
        v, k = self.v, self.k
        u, z, n = -.51 * k - .046, self.zs + .34 * (self.p.p1[1] - self.zs), 4
        w = .034 * n + .03
        self.add(rbox("VALVE BLOCK", "chassis", (.075, w, .085), (u, 0, z), .006, v.pick(2, 1, 0)))
        if not v.near:
            return
        self.add(rbox("VALVE FOOT", "chassis", (.03, .06, .05), (u + .035, 0, z), .004, 1))
        for q in range(n):
            y = (q - (n - 1) / 2) * .034
            self.add(tube("VALVE LEVER", "steel", [(u - .03, y, z + .03), (u - .055, y, z + .08), (u - .06, y, z + .15)], .005, v.pick(8, 4, 3)))
            if v.close:
                self.add(revolve("LEVER KNOB", "dark" if q % 3 else "lens_red", [(0, -.013), (.010, -.008), (.013, .002), (.008, .013), (0, .015)], 12, "z", 60).moved(t=(u - .06, y, z + .155)))

    def levers(self):
        self.bank()

    def remote(self):
        self.bank()
        if self.v.near:                                                # the box hangs under the levers
            u, z = -.51 * self.k - .046, self.zs + .34 * (self.p.p1[1] - self.zs) - .15
            self.add(rbox("REMOTE CONTROL", "black", (.06, .19, .12), (u, 0, z), .014, self.v.pick(3, 1, 1)), rbox("REMOTE FACE", "yellow_hose", (.008, .16, .09), (u - .031, 0, z), .004, 1), rbox("REMOTE HOLDER", "chassis", (.012, .04, .06), (u, 0, z + .08), .003, 1))


def room(v) -> float:
    w = Work(v)
    if w.corner:
        return round(w.ahead + w.behind + .01, 2)
    return round(max(w.S.room, _shape.deep(v, Work)), 2)


def across(v) -> float:
    """How much of the bed's width it takes, folded."""
    w = Work(v)
    if not w.corner:
        return 0.0
    lo, hi = spans(w.S)
    return round(N.asked(v, "wide", 2.05) / 2 - abs(w.p.side) + hi, 2)


def mass(v) -> float:
    return round(K.mass(v) + LEG_TONNES[v.support], 3)


def wrong(v):
    if v.tool in ("clamshell", "auger") and v.size != "t4":
        yield f"{'A clamshell' if v.tool == 'clamshell' else 'An earth auger'} is too heavy for this crane: it needs the 4 tm one", ("tool", "size")
    yield from K.too_long(v, Work)
    if v.support != "none" and N.asked(v, "wheels_at"):
        w = Work(v)
        xs = [0.0] if w.corner else [w.front] * (-1 in w.legs_at) + [0.0] * (1 in w.legs_at)
        if any(abs(x - (q - w.ahead)) < (.72 if w.corner else .44 + w.pad) for x in N.asked(v, "wheels_at") for q in xs):
            yield "The crane's leg would stand in the way of a wheel here", ("support", "crane_at", "body_length", "length")


FIELDS = (
    Field("size", "Size", tuple(Option(i, N.SIZES[i].label.split(", ")[1] + f", {round(N.SIZES[i].tonnes * 1000)} kg", w) for i, w in (("t2", 4), ("t1", 3), ("t4", 2)))),
    Number("extensions", "Extensions", 1, 4, 1), Number("by_hand", "Of these pulled out by hand", 0, 3, 1),
    Field("support", "Support legs", (Option("one", "One", 4), Option("none", "None", 3), Option("two", "Two", 2))),
    Field("tool", "On the boom", tuple(o for i in ("hook", "winch", "clamshell", "auger") for o in K.TOOLS if o.id == i)),
    Field("control", "Worked from", (Option("levers", "Levers on the column", 4), Option("remote", "Remote control", 3))),
    K.HOSES, K.STATIC_POSE, K.LEGS,
    K.AT_WORK[0], Number("reach", "At work: reach", 1, 10, .25), Number("lift", "At work: hook above the road", 0, 8, .25),
)
MODULE = Crane("folding", "Folding crane", lambda v: K.make(v, Work), weight=.6, fields=FIELDS, places=("behind_cab", "rear_right", "rear_left"), gives=("legs",), room=room, across=across, mass=mass,
               high=lambda v: max(K.high(v), N.of(v).high + .30 * N.of(v).s), wrong=wrong, width=lambda v: 2.04, axles=lambda v: 2,
               asks=("frame_z", "crane_at", "corner", "wide", "bed_floor", "to_rear", "to_board", "wheels_at"), needs=(("-closed", "A folding crane needs an open bed"),))
