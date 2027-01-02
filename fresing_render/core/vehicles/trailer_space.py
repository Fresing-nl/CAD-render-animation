"""Where everything on a trailer goes, and what does not fit (task 0884a; no Blender).

``Layout(sp)`` works a trailer out from its choices: the coupling, the neck, the bed, how many axles and where, the legs, the free places beside and
under the frame, what stands on it, what it weighs. ``Layout.clashes`` = what does not go together, each one sentence; what gives way to a new
choice: ``modular.Frame.give_way``. ``together(truck, trailer)`` = the two as one combination. Metres and tonnes, places ``d`` behind the king pin.

Rules read at their source: Directive 96/53/EC, Annex I (weights by axle groups 3.1 – 3.3, king pin 1.6 and 4.4, swept circle 1.5), in the version
``spec.LEGAL_SOURCE`` names; Regulation (EU) 1230/2012, Annex I part D 7: a semi-trailer passes the swept circle when from its king pin to the middle of
its stiff axles are no more than the root of (12.50 - 2.04)² - (5.30 + W / 2)². Real sizes: ``tasks/0884/REF-trailers.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import boat_fit, loads as LD, spec as SP, trailer_frame as F, trailer_walls as TW, wind_loads as W
from .kit import Axle
from .modular import Clash, Piece, Values, first, pack, small, strange, values
from .spec import Size, entry

BALL_MOST = 3.5                         # tonnes behind a ball, trailer and load
NECK = 28.0                             # tonnes the hydraulic neck of a trailer with ballast (a blade lifter) gives the truck at most; the rest goes to its lines
PIN_ROAD, PIN_BUILT = 12.0, 36.0        # tonnes on a king pin: the usual semi-trailer (Krone sheets, REF-trailers.md e); a heavy one with a dolly under it
BEHIND = 3.0                            # metres a load may stand out behind the bed, with a permit
BESIDE = .06                            # metres between two things beside the frame
LIFT = .030                             # a lifted axle: metres off the road (a mudguard stands .06 over the tyre)
NOSE = 1.90                              # metres a load may reach ahead of the king pin: behind that swings the cab
LEGS_FREE = .30                         # what the legs' braces and crank need behind them
NO_LEGS = 2.45                          # without legs: metres behind the king pin that nothing hangs in, for the truck's rear end
SWEPT = lambda w: math.sqrt((12.50 - 2.04) ** 2 - (5.30 + w / 2) ** 2)                            # noqa: E731
FRONT_TURN = 2.04                       # king pin to a front corner, at most (4.4)
MARK_EVERY = 2.75                       # side markers: UN R48 6.18.4.3 allows 3.00 m


def m2(x: float) -> str:
    return f"{x:.2f} m"


def group_road(n: int, pitch: float) -> float:
    """Tonnes a group of axles may carry on the road (Directive 96/53/EC, Annex I 3.1 – 3.3; from four lines on: 9 t a line, our own reading of national limits)."""
    if n == 0:
        return 0.0
    if n == 1:
        return 10.0
    if n == 2:
        return 11.0 if pitch < 1.0 else 16.0 if pitch < 1.3 else 18.0 if pitch < 1.8 else 20.0
    if n == 3:
        return 21.0 if pitch <= 1.3 else 24.0 if pitch <= 1.4 + 1e-6 else 27.0
    return 9.0 * n


@dataclass
class Put:
    """A thing in its place: ``at`` = (d, z), its front end or its middle."""
    thing: F.Thing
    field: str
    number: int
    own: dict
    at: tuple = (0.0, 0.0)
    side: int = 0                       # 1 left, -1 right, 0 across
    length: float = 0.0
    many: tuple = ()                    # along the edge: every place


class Layout:
    """One trailer worked out."""
    def __init__(self, sp: dict, lines: int = 0):
        """``lines``: this many axles where the number of axles is automatic (``TrailerFrame.work_out`` tries more for a heavy load)."""
        self.sp, self.clashes, self.puts, self.said, self.lines, self.short, self.by_load = sp, [], [], {}, lines, 0.0, {}
        fs = F.fields(sp)
        self.f = {f.id: f for f in fs}
        for f in fs:
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(f"{f.label}: '{strange(f, v)}' is not known" if f.sort != "number" else f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}, not {v}".replace("  ", " "), f.id)
        self.start = F.STARTS.get(sp.get("design", ""), {})
        self.C, self.N, self.F, self.B, self.L, self.A, self.S, self.R = (F.picked(sp, r) for r in ("coupling", "front", "frame", "body", "load", "axle", "stand", "lamps"))
        self.states = {f.id: self.one(f.id) for f in fs if f.group == "Condition" and f.sort == "one"}
        self.sizes()
        self.lengthwise()
        self.goes_together()
        self.sides()
        self.at_front_and_rear()
        self.needs()
        self.on_it()
        self.steer()
        self.weigh()
        self.coupled()

    # ------------------------------------------------------------------ small things
    def one(self, i: str) -> str:
        f, v = self.f.get(i), self.sp.get(i)
        return "" if f is None else v if v is not None and f.takes(v) else first(f)

    def num(self, i: str):
        """What was chosen for a number, None when it is automatic."""
        f, v = self.f.get(i), self.sp.get(i)
        return float(v) if f is not None and v is not None and f.takes(v) else None

    def clash(self, text: str, *fields, entry=None) -> None:
        if text not in [c.text for c in self.clashes]:
            self.clashes.append(Clash(text, fields, entry))

    BOUND = {"coupling_z": ("coupling",), "ahead": ("coupling", "front", "frame"), "neck": ("front", "frame"), "neck_z": ("front", "frame"), "length": ("frame",), "bed": ("frame",), "floor": ("frame",),
             "width": ("frame", "body"), "axles": ("frame",), "axles_front": ("frame", "coupling"), "spacing": ("frame", "tyre"), "overhang": ("frame",), "legs_at": ("stand", "frame"),
             "body_height": ("body", "frame"), "pull": ("frame",), "weight": ("frame", "body")}

    def usual(self, i: str, rule):
        """An automatic number: the start's while the parts it belongs to are the start's, else what body, frame and front usually have, else the rule."""
        if i in self.start and all(self.sp.get(r) in (None, self.start.get(r, self.sp.get(r))) for r in self.BOUND.get(i, ())):
            return self.start[i]
        for m in (self.B, self.F, self.A):
            u = getattr(m, "usual", {}).get(i)
            if u is not None and not isinstance(u, (tuple, list, str)):
                return u(self) if callable(u) else u
        return rule() if callable(rule) else rule

    def auto(self, i: str, rule) -> float:
        """What a number comes to: chosen, else automatic (kept within its range)."""
        v = self.num(i)
        if v is None:
            v = self.by_load[i] if i in self.by_load else self.usual(i, rule)
            f = self.f.get(i)
            if f is not None:
                v = min(f.hi, max(f.lo, v))
            self.said[i] = round(v, 3)
        return float(v)

    def own(self, prefix: str, m) -> dict:
        out = {f.id: self.num(f"{prefix}_{f.id}") if f.sort == "number" else self.one(f"{prefix}_{f.id}") for f in m.fields}
        if self.start.get(prefix) == m.id:                            # (a number of its own nobody chose: the start's)
            for i in [i for i, x in out.items() if x is None and f"{prefix}_{i}" in self.start]:
                self.said[f"{prefix}_{i}"] = out[i] = float(self.start[f"{prefix}_{i}"])
        return out

    def vals(self, m, own: dict | None = None, **facts) -> Values:
        """A module's values: its own choices, the facts and the states it asks for."""
        got = {**self.states, **self.facts(), **facts}
        v = values(m, own or {}, got)
        return Values(m, {**v._got, **{f.id: self.one(f.id) for f in getattr(m, "states", ())}})

    # ------------------------------------------------------------------ the numbers
    def sizes(self) -> None:
        C, N, K = self.C, self.N, self.F
        self.tyre = t = F.TYRES[self.one("tyre")]
        self.pin = self.auto("coupling_z", C.height[2])
        reach = self.auto("ahead", C.ahead[2])
        self.semi = C.how == "fifth_wheel"
        self.ahead = reach if self.semi else -reach                   # the bed's front edge stands at d = -ahead
        self.width = self.auto("width", 2.55)
        self.held = tuple(self.L.held(values(self.L, self.own("load", self.L), {})))                      # what its round end is held by
        self.held = self.held if self.held and self.held[:1] == (self.B.stock or self.held)[:1] else self.B.stock
        self.by_load = {}
        self.neck = self.auto("neck", N.length[3]) if N.length else 0.0
        self.neck_z = self.auto("neck_z", N.deck[2]) if N.deck else 0.0
        fl = K.numbers.get("floor")
        self.floor = self.auto("floor", lambda: K.rests(self, fl[3]) if K.rests else fl[3] if K.well else max(fl[3], math.ceil((2 * t.r - .012 + K.over) * 100 - 1e-6) / 100, self.pin + N.floor_over if N.floor_over else 0.0)) if fl else self.neck_z or K.flat
        self.pitch = self.auto("spacing", lambda: 1.31 if t.r > .45 else 1.50 if self.A.id == "swing" else 1.36 if t.r > .35 else 2 * t.r + .10)
        self.by_load = K.follows(self) if K.follows else {}
        self.pull = self.auto("pull", K.pulls(self)) if K.pull else 0.0
        self.widen = self.auto("widen", 0.0) if K.widens else 0.0
        self.nf = int(round(self.auto("axles_front", K.front_lines[0] or (1 if C.turns else 0)))) if "axles_front" in self.f else 0
        self.whole = self.auto("length", lambda: K.numbers["length"][3]) if "length" in K.numbers else 0.0
        self.bed = self.auto("bed", lambda: K.numbers["bed"][3]) if "bed" in K.numbers else 0.0
        self.permit = self.one("permit") == "yes"
        self.n = int(round(self.num("axles") or 0)) or self.lines or self.how_many()
        if self.num("axles") is None:
            self.said["axles"] = self.n
        self.front_d = -self.ahead

    def how_many(self) -> int:
        """Lines of axles (without those that turn with a drawbar): the usual number, more or fewer when it is longer, shorter or heavier."""
        K, lo, hi = self.F, *self.F.lines
        n0 = self.usual("axles", None)
        weight = self.num("weight")
        L0 = self.usual("length", 0) if K.numbers.get("length") else 0
        length = self.whole
        if n0 is None or L0 and abs(length - L0) > 1.5:
            n0 = 3 if length >= 11 else 2 if length >= 7.5 else 1
            if not self.semi:
                n0 = max(1, n0 - (1 if self.C.turns else 0)) if length < 9.0 else 2
            if self.B.dense > 2.4 and length >= 6.5:
                n0 = max(n0, 3)
        n = min(hi, max(lo, int(n0)))
        if weight is not None:
            while n < hi and self.can_carry(n) < weight + self.kerb(n) * .7 - 1e-6:
                n += 1
        return n

    def can_carry(self, n: int) -> float:
        """Tonnes ``n`` lines (and the pin) can carry together."""
        one = self.tyre.carries * len(self.F.rows(self)) * self.F.slow
        ax = one * n if self.permit else min(group_road(n, self.pitch), one * n)
        f = one * self.nf if self.permit else min(group_road(self.nf, self.pitch), one * self.nf)
        return ax + f + ((PIN_BUILT if self.permit else PIN_ROAD) * (1 if self.semi else 0))

    def kerb(self, n: int) -> float:
        """What it weighs empty, about: our own numbers on the makers' own weights (REF-trailers.md)."""
        if self.F.tare:
            return self.F.tare(self, n) + self.B.tonnes(self.body_rough())
        L = max(self.whole, self.neck + self.bed + n * self.pitch, 2.0)
        if self.C.how == "ball":
            return .10 * L + .06 * n + .02 + self.B.tonnes(self.body_rough())
        if self.F.tare:
            return self.F.tare(self, n) + self.B.tonnes(self.body_rough())
        heavy = self.tyre.carries / 10
        return .28 * L * (1.6 if self.A.id == "swing" else 1) + (.75 * heavy + (.9 if self.A.id == "swing" else 0)) * (n + self.nf) + self.B.tonnes(self.body_rough())

    def body_rough(self):
        return self.vals(self.B, self.own("body", self.B), long=max(self.whole, self.bed), wide=self.width, height=2.7)

    def legs_place(self) -> float:
        """The legs behind the king pin."""
        return self.auto("legs_at", lambda: min(self.S.at[1], max(self.S.at[0], self.S.at[2]))) if self.S.make else 0.0

    def group(self, rear: float, n: int | None = None) -> tuple:
        """The places of the axles behind the bed, front to rear, from the rear edge: ``overhang`` behind the last one."""
        n = self.n if n is None else n
        L0, n0 = self.usual("length", self.whole) or self.whole, self.usual("axles", n) or n
        ahead0 = self.usual("ahead", abs(self.ahead))
        span0, span = L0 - ahead0, (rear - self.pull) - 0.0

        def rule():
            K = self.F.usual.get("overhang")
            base = K if K is not None else (.255 * span if self.semi else None)
            return base if base is not None else max(.6, (rear + self.ahead) * .44 - (n - 1) * self.pitch / 2)
        o = self.num("overhang")
        if o is None:
            o = self.usual("overhang", rule)
            if span0 > 0 and self.semi:
                o *= max(.3, span / span0) if abs(span - span0) > 1e-6 else 1
            o -= (n - n0) * self.pitch / 2
            if self.semi and not self.nf:                             # the first wheel clears the legs and the neck: the group stands further back
                clear = max(self.legs_place() + self.S.half + .13 if self.S.make else 0.0, (self.neck if self.N.length else 0.0) + .06, .96)
                o = min(o, rear - (n - 1) * self.pitch - self.tyre.r - clear - .001)
            o = round(max(self.tyre.r + .22, .4, o), 3)
            self.said["overhang"] = o
        self.over_d = o
        return tuple(round(rear - o - (n - 1 - k) * self.pitch, 4) for k in range(n))

    # ------------------------------------------------------------------ along the trailer
    def lengthwise(self) -> None:
        K = self.F
        self.over_d = 0.0
        self.at = K.lay(self)
        first_d = self.at.axles[0]
        self.first = first_d                                          # the vehicle's x = first - d
        self.rear = self.at.rear
        self.legs_d = self.legs_place()
        self.bearing = max(self.at.decks, key=lambda q: (q.name in ("floor", "bed"), q.length)) if self.at.decks else None
        t, r = self.tyre, self.tyre.r
        rear_ones = [a for a in self.at.axles if a > (self.at.under[0][0] if self.at.under else 0)]
        self.wheels = [(a - r, a + r) for a in self.at.axles]
        lo, hi = K.lines
        if not lo <= self.n <= hi:
            self.clash(f"{K.label}: from {lo} to {hi} lines of axles, not {self.n}" if lo != hi else f"{K.label}: {lo} lines of axles, not {self.n}", "axles", "frame")
        if self.pitch < 2 * r + .04 and self.n + self.nf > 1:
            self.clash(f"Wheels of {m2(2 * r)} need more than {m2(self.pitch)} from axle to axle", "spacing", "tyre")
        if self.over_d and self.over_d < r + .20 - 1e-6:
            self.clash(f"Behind the last axle {m2(self.over_d)} are left; the wheels need {m2(r + .20)}", "overhang", "length", "axles", "spacing")
        # the bed stands over the wheels
        top = 2 * r - .012
        for d in self.at.decks:
            if self.A.id != "beside" and not self.A.apart and not ("sunk" in self.F.gives and d.name == "bed") and any(d.d0 + .02 < b and a < d.d1 - .02 for a, b in self.wheels) and d.z < top + K.over - 1e-6 and not (d.name == "neck" and self.neck):
                self.clash(f"The bed stands {m2(d.z)} high; over tyres of {m2(top)} it needs {m2(top + K.over)}", "floor", "tyre", "frame", "axles")
        if not self.at.decks and "bunk_beams" in K.gives and self.floor < top + .03 - 1e-6:
            self.clash(f"The beams stand {m2(self.floor)} high; the bunks over tyres of {m2(top)} need {m2(top + .03)}", "floor", "tyre", "frame")
        # the legs, then the first wheel
        ends = [self.legs_d + self.S.half + .05] if self.S.make and self.semi else []
        if rear_ones and ends and not self.nf:
            free = rear_ones[0] - r - (self.S.half + self.legs_d)
            if free < .12:
                self.clash(f"Between the legs and the first wheel {m2(max(0.0, free))} are left; {self.n} axles are too many for this length" if self.n > 1 else f"The wheel stands where the legs are: {m2(max(0.0, free))} are left",
                           "legs_at", "axles", "length", "overhang", "spacing", "tyre")
        begin = self.neck if self.N.length else 0.0
        if rear_ones and self.semi and rear_ones[0] - r < max(begin, .9) + .05 and not self.nf:
            self.clash(f"The first axle stands {m2(rear_ones[0])} behind the king pin; its wheels need {m2(max(begin, .9) + .05 + r)}", "axles", "overhang", "length", "neck", "spacing", "tyre", "frame")
        elif self.semi and self.at.axles[0] < .5:
            self.clash("Its axles stand behind the king pin, not under it", "axles", "overhang", "length", "axles_front", "spacing")
        if not self.semi and self.at.axles[0] - r < -self.ahead - .30 and self.A.id != "beside":
            self.clash("The first axle stands ahead of the bed", "axles", "overhang", "length", "spacing", "axles_front")
        if t.twin and self.A.id == "beam":
            y, inner = self.track()
            miss = K.girder - .02 - (inner - t.w / 2)                 # the inner tyre beside the beams
            if miss > 1e-6:
                self.clash(f"Twin tyres need a trailer {m2(math.ceil((self.width + 2 * miss) * 100 - 1e-6) / 100)} wide: beside the beams there is too little room", "width", "tyre")
        self.turning_group(r)

    def turning_group(self, r) -> None:
        """Axles that turn with a drawbar need room for their wheels to swing."""
        if not self.C.turns or self.semi:
            return
        front = self.at.axles[:self.nf]
        rest = self.at.axles[self.nf:]
        if rest and front:
            middle = sum(front) / len(front)
            swing = math.hypot(max(front) - middle + r, self.width / 2 - .06)
            if rest[0] - r - middle < swing + .05:
                self.clash(f"The front axle turns with the drawbar and needs {m2(swing + .05)} behind it; {m2(max(0, rest[0] - r - middle))} are free", "axles", "length", "axles_front", "overhang", "spacing")

    def goes_together(self) -> None:
        """Front, axle, tyres and frame are made for each other."""
        K, C, N = self.F, self.C, self.N
        if N.id not in K.fronts:
            self.clash(f"This front does not go with this frame: {small(N.label)}, {small(K.label)}", "front", "frame")
        elif C.id not in N.couples:
            self.clash(f"{C.label}: this front has no place for it", "coupling", "front")
        if self.A.id not in K.axle:
            self.clash(f"{K.label}: it has another kind of axle", "axle", "frame")
        if K.tyres and self.one("tyre") not in K.tyres:
            self.clash(f"{K.label}: these tyres do not fit under it", "tyre", "frame")
        if self.S.make and self.semi and (N.stands and self.S.id not in N.stands or N.legs_to and self.legs_d > self.neck - N.legs_to + 1e-6):
            if self.S.id not in N.stands:
                self.clash(f"{self.S.label}: there is no room for them under this front: {small(N.label)}", "stand", "front")
            else:
                self.clash(f"The legs stand {m2(self.legs_d)} behind the king pin; under this neck at most {m2(self.neck - N.legs_to)}", "legs_at", "neck", "front")
        if self.S.make and self.semi and not self.S.at[0] - .06 <= self.legs_d <= self.S.at[1] + 1e-6 and (self.S.id not in ("square", "wheel") or self.legs_d < self.S.at[0]):
            self.clash(f"{self.S.label}: from {m2(self.S.at[0])} to {m2(self.S.at[1])} behind the king pin, not {m2(self.legs_d)}", "legs_at", "stand")
        if self.S.make and C.id not in self.S.couples:
            self.clash(f"{self.S.label}: not with this coupling: {small(C.label)}", "stand", "coupling")
        if self.semi and not self.N.length and self.floor < self.pin + K.over_pin - 1e-6:
            self.clash(f"The bed ({m2(self.floor)}) must lie {m2(K.over_pin)} above the coupling ({m2(self.pin)}) at least" if K.over_pin else f"The frame ({m2(self.floor)}) lies lower than the coupling ({m2(self.pin)})",
                       "floor", "coupling_z", "front")
        if self.semi and self.N.deck and self.neck_z < self.pin + .13:
            self.clash(f"Between the coupling ({m2(self.pin)}) and the neck's deck ({m2(self.neck_z)}) a neck needs 0.13 m", "neck_z", "coupling_z")
        if self.semi and self.N.deck and self.floor > self.neck_z - .15 and K.numbers.get("floor"):
            self.clash(f"The bed ({m2(self.floor)}) lies lower than the neck ({m2(self.neck_z)}): by 0.15 m at least", "floor", "neck_z", "tyre", "front")
        if self.width > 2.60 + 1e-6 and self.A.id == "beam" and self.tyre.r > .45:
            self.clash(f"A trailer of {m2(self.width)} wide needs the small tyres of a low loader", "width", "tyre")
        if not C.wide[0] - 1e-6 <= self.width <= C.wide[1] + 1e-6:
            self.clash(f"{C.label}: from {m2(C.wide[0])} to {m2(C.wide[1])} wide, not {m2(self.width)}", "width", "coupling")
        if self.B.width and abs(self.B.width - self.width) > .06:
            self.clash(f"{self.B.label}: it is {m2(self.B.width)} wide, the frame {m2(self.width)}", "width", "body")
        if self.permit and self.B.closed and not self.B.special(self.body_rough()) and "beam" not in self.F.gives:
            self.clash("A permit is for loads that cannot be divided: not for a closed body", "permit", "body")
        if self.permit and self.one("long_set") == "yes":
            self.clash("A long combination carries no wide or long load", "long_set", "permit")

    # ------------------------------------------------------------------ beside and under the bed
    def track(self) -> tuple:
        """(middle of the outer wheel, of the inner one or 0)."""
        return self.A.track(self.tyre, self.width / len(self.F.rows(self)))

    def deck_at(self, d: float):
        return next((q for q in self.at.decks if q.d0 - 1e-6 <= d <= q.d1 + 1e-6), None)

    def stretches(self) -> list:
        """The free pieces beside and under the frame, front to back: [(from, to)] with d growing."""
        r = self.tyre.r + .13
        cuts = [(a - r, a + r) for a in self.at.axles]
        if self.C.turns and not self.semi and self.nf:
            front = self.at.axles[:self.nf]
            m = sum(front) / len(front)
            swing = math.hypot(max(front) - m + self.tyre.r, self.width / 2) + .05
            cuts.append((m - swing, m + swing))
        if self.semi:                                                 # (without legs: what hangs there clears the truck's rear end in a bend)
            cuts.append((-9.0, self.legs_d + self.S.half + LEGS_FREE if self.S.make else NO_LEGS))
        out = []
        for d0, d1 in self.at.under:
            at = d0
            for a, b in sorted(cuts):
                if b <= at or a >= d1:
                    continue
                if a - at > .15:
                    out.append((at, min(a, d1)))
                at = max(at, b)
            if d1 - at > .15:
                out.append((at, d1))
        return out

    def many(self, i: str) -> tuple:
        v = self.sp.get(i)
        chosen = v is not None and self.f[i].takes(v)
        return F.things_of(self.sp, i), chosen

    def listed(self, name: str) -> list:
        """The things of a list as they were chosen, the usual ones that found a place when nobody chose: to choose one more, or one less."""
        got, chosen = self.many(name)
        if chosen:
            return list(self.sp[name])
        there = {p.number for p in self.puts if p.field == name}
        return [[i, own] if own else i for k, (i, own) in enumerate(got) if k in there]

    def sides(self) -> None:
        """``under`` first (it takes both sides), then left and right; each thing in the first stretch where it fits."""
        free = self.free = self.stretches()
        taken = {"middle": [] if self.semi else [(-9.0, self.front_d + .42)], 1: [], -1: []}            # lane -> [(d0, d1)]; a drawbar reaches under the bed
        split = [s for s in self.at.split]
        last = max(self.at.axles) if self.at.axles else 0
        items = []
        for name, side in (("under", 0), ("left", 1), ("right", -1)):
            got, chosen = self.many(name)
            count = {}
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                count[i] = count.get(i, 0) + 1
                if count[i] > t.most:
                    self.clash(f"{t.label}: at most {t.most}" if t.most > 1 else f"{t.label}: one is enough", name, entry=(name, k))
                    continue
                items.append((name, side, k, t, dict(own), chosen))
        fills = [q for q in items if q[3].fills]
        for name, side, k, t, own, chosen in [q for q in items if not q[3].fills]:
            lanes = [w for lane in t.lanes for w in (["middle"] if lane == "middle" else [side] if side else [1, -1])]
            grow = next((f for f in t.fields if f.id == t.grow), None)
            sizes = [own]
            if grow is not None and own.get(grow.id) is None:
                n = int(round((min(t.likes or grow.hi, grow.hi) - grow.lo) / grow.step))
                sizes = [{**own, grow.id: round(grow.lo + q * grow.step, 4)} for q in range(n, -1, -1)]
            hit, longest = None, 0.0
            for own1 in sizes:
                need = t.room(self.vals(t, own1, side=side or 1, long=0.0))
                gaps = []
                for a, b in free:
                    blocked = sorted((x0 - BESIDE, x1 + BESIDE) for w in lanes for x0, x1 in taken[w])
                    blocked += [(s - .15, s + self.pull + .15) for s in split]
                    at = a
                    for x0, x1 in sorted(blocked):
                        if x1 <= at or x0 >= b:
                            continue
                        gaps.append((at, x0))
                        at = max(at, x1)
                    gaps.append((at, b))
                gaps = [(a, b) for a, b in gaps if self.hangs(t, a, min(b, a + need))]
                longest = max([longest, *(b - a for a, b in gaps)])
                fit = [(a, b) for a, b in gaps if b - a >= need - 1e-6]
                if fit:
                    fit.sort(key=lambda g: ((g[0] < last) if t.behind else 0, g[0]))
                    hit = (fit[0], own1, need)
                    break
            if hit is None:
                if chosen:
                    size = t.room(self.vals(t, sizes[-1], side=side or 1, long=0.0))
                    where = {"left": " on the left", "right": " on the right", "under": " under the bed"}[name]
                    self.clash(f"{t.label} {'need' if t.label.endswith('s') else 'needs'} {m2(size)}{where}; {m2(max(0.0, longest))} are free", name, "axles", "length", "legs_at", "overhang", "body", entry=(name, k))
                continue
            (a, b), own1, need = hit
            for w in lanes:
                taken[w].append((a, a + need))
            self.puts.append(Put(t, name, k, own1, (round(a, 4), self.edge_z(a, a + need)), side, round(need, 4)))
        for name, side, k, t, own, chosen in fills:
            n = 0
            seen = [p for p in self.puts if p.field == name and p.thing.fills]
            if seen:
                if chosen:
                    self.clash(f"{t.label}: the side is closed already", name, entry=(name, k))
                continue
            for a, b in free:
                if a > last and not t.over and b - a < 1.2:
                    continue
                blocks = [] if t.over else sorted((x0 - .03, x1 + .03) for x0, x1 in taken[side])
                blocks += [(s - .02, s + self.pull + .02) for s in split]
                at = a
                for x0, x1 in [*sorted(blocks), (b, b)]:
                    x0 = min(x0, b)
                    if x0 - at > .45 and self.hangs(t, at, x0):
                        self.puts.append(Put(t, name, k, own, (round(at + .02, 4), self.edge_z(at, x0)), side, round(x0 - at - .04, 3)))
                        n += 1
                    at = max(at, x1)
            if not n and chosen:
                self.clash(f"{t.label}: there is no free side to close", name, "body", "axles", entry=(name, k))

    def edge_z(self, d0, d1) -> float:
        """The lowest bed over this stretch: things hang from its edge."""
        zs = [q.z for q in self.at.decks if q.d0 < d1 - .02 and q.d1 > d0 + .02]
        return round(min(zs), 4) if zs else round(self.floor, 4)

    def hangs(self, t, d0, d1) -> bool:
        """Is there enough between the bed and the road?"""
        return d1 - d0 > .02 and self.edge_z(d0, d1) - .16 - t.tall >= .22 - 1e-6

    # ------------------------------------------------------------------ the front, the neck, the rear, along the edge
    def at_front_and_rear(self) -> None:
        got, chosen = self.many("front_things")
        used = None
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            if used or self.closed() or self.B.hold:
                if chosen:
                    self.clash(f"{t.label}: {'the body closes the front' if self.closed() or self.B.hold else 'one is enough at the front'}", "front_things", "body", entry=("front_things", k))
                continue
            used = t
            self.puts.append(Put(t, "front_things", k, own, (self.front_d, self.at.decks[0].z if self.at.decks else self.floor)))
        got, chosen = self.many("neck_things")
        neck = next((q for q in self.at.decks if q.name in ("neck", "front")), None)
        at = (neck.d0 + .25) if neck else 0
        if neck and "beam" in self.F.gives and self.at.seat:          # (behind the beam that turns)
            at = max(at, self.at.seat[0] + .56)
        full = self.B.hold is not None and neck is not None and neck.name == "front"         # (the root's frame, the clamp's turntable)
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            need = t.room(self.vals(t, own, long=0.0))
            if neck is None or at + need > neck.d1 - .05 or self.closed() or full:
                if chosen:
                    self.clash(f"{t.label}: {'there is no neck to stand on' if neck is None else 'the neck is full' if not self.closed() and not full else 'the body stands there'}", "neck_things", "front", "body", "neck", entry=("neck_things", k))
                continue
            self.puts.append(Put(t, "neck_things", k, own, (round(at, 4), neck.z), 0, need))
            at += need + .10
        taken = {}
        got, chosen = self.many("rear")
        last = self.at.decks[-1] if self.at.decks else None
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            hit = next((s for s in t.slots if s in taken), None)
            if hit:
                if chosen:
                    self.clash(f"{t.label}: {small(taken[hit].label)} {'are' if taken[hit].label.endswith('s') else 'is'} in that place already" if taken[hit] is not t else f"{t.label}: one is enough", "rear", entry=("rear", k))
                continue
            taken.update({s: t for s in t.slots})
            self.puts.append(Put(t, "rear", k, own, (self.rear, last.z if last and last.d1 > self.rear - .1 else self.floor)))
        got, chosen = self.many("edge")
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            if self.closed():
                if chosen:
                    self.clash(f"{t.label}: they need an open bed", "edge", "body", entry=("edge", k))
                continue
            if self.B.hold and t.high(self.vals(t, own, long=0.0)) > .70:
                if chosen:
                    self.clash(f"{t.label} stand in the way of what holds the load", "edge", "body", entry=("edge", k))
                continue
            if any(p.thing is t for p in self.puts):
                self.clash(f"{t.label}: once is enough", "edge", entry=("edge", k))
                continue
            found = [q for q in self.at.decks if q.name != "bogie" and q.length >= .8 and not (q.name == "bed" and "walls" in self.F.gives)]
            if not found and chosen:
                self.clash(f"{t.label}: there is no edge of a bed for them", "edge", "frame", entry=("edge", k))
            for q in found:
                n = max(1, round((q.length - .5) / t.step))
                ds = tuple(round(q.d0 + .25 + (q.length - .5) * (j + .5 if n == 1 else j) / max(1, n - (n > 1)), 4) for j in range(n))
                if t.joined:
                    n = int((q.length - .10) / t.step)
                    ds = tuple(round((q.d0 + q.d1) / 2 + (j - (n - 1) / 2) * t.step, 4) for j in range(n))
                self.puts.append(Put(t, "edge", k, own, (0.0, q.z), many=ds))

    def closed(self) -> bool:
        return self.B.closed

    # ------------------------------------------------------------------ what must be there
    def needs(self) -> None:
        self.tags = {*self.F.gives, *self.N.gives, *self.C.gives, *self.B.gives, *self.L.gives, *self.S.gives, *self.A.gives, *(g for p in self.puts for g in p.thing.gives), "closed" if self.closed() else "open",
                     self.C.how, f"{self.n}_axles", "wide" if self.width > 2.60 else "", "special" if self.permit else "", *(["pulled"] if self.pull else []), *(["low"] if self.at.decks and self.at.decks[-1].z <= 1.0 else [])}
        for m, fields, e in [(self.B, ("body", "frame"), None), (self.L, ("load", "frame", "body"), None), (self.F, ("frame",), None), (self.N, ("front", "frame"), None),
                             (self.C, ("coupling", "frame"), None), (self.A, ("axle", "frame"), None), (self.S, ("stand", "frame"), None), (self.R, ("lamps",), None),
                             *((p.thing, (p.field, "body", "frame"), (p.field, p.number)) for p in self.puts)]:
            for tag, why in m.needs:
                if (tag[1:] in self.tags) if tag.startswith("-") else tag not in self.tags:
                    if e is not None and not self.many(e[0])[1]:
                        self.puts = [q for q in self.puts if (q.field, q.number) != e]
                        break
                    self.clash(why, *fields, *(("floor",) if tag == "low" else ()), entry=e)

    # ------------------------------------------------------------------ the body and the load
    def bars(self) -> tuple:
        """Where the load wants something across under it: under its feet, else every two metres along it."""
        if not getattr(self, "load_at", None) or self.L.on != "bed":
            return ()
        v, n = values(self.L, self.own("load", self.L), {}), self.carried()[0]
        k, e = max(1, math.ceil((n - .5) / 2.2)), min(.25, n / 2)
        feet = (self.L.feet(v) if self.L.feet else None) or [e + (n - 2 * e) * j / k for j in range(k + 1)]
        return tuple(round(self.load_at[0] + x, 4) for x in feet)

    def carried(self) -> tuple:
        """(length, width, height, round) of what lies on it, for what holds it: () = nothing. ``round`` = 1 for a tube."""
        if self.L.make is None:
            return ()
        if self.L.on == "seat" or "load_long" in self.L.asks:
            # Racks, logs and pallet rows are sized by their supports or bed.
            # Until on_it has measured that space they cannot size a frame.
            return (*self.now, float(self.L.round)) if hasattr(self, "now") else ()
        if not hasattr(self, "_carried"):
            self._carried = ()                                        # (a load does not ask what holds it)
            self._carried = tuple(round(float(x), 3) for x in self.L.size(values(self.L, self.own("load", self.L), {}))) + (float(self.L.round),)
        return self._carried

    def body_v(self) -> Values:
        return self.vals(self.B, self.own("body", self.B), long=round(self.bed_long, 4), height=self.body_h)

    def load_v(self) -> Values:
        return self.vals(self.L, self.own("load", self.L))

    def on_it(self) -> None:
        B, L = self.B, self.L
        d0 = self.at.decks[0].d0 if self.at.decks else self.front_d
        self.body_d = d0 if "floor" in self.F.gives else self.front_d
        self.bed_long = (self.at.decks[-1].d1 if "second" in self.F.gives and self.at.decks else self.rear) - self.body_d       # (a link trailer's body ends before its fifth wheel)
        self.body_h = 0.0
        if B.height:
            lo, hi, step, usual = B.height
            room = (SP.LEGAL["height"] - self.floor)
            self.body_h = self.auto("body_height", min(usual, room))
            if self.num("body_height") is None and self.body_h > room + 1e-6 and not B.special(self.body_v()):
                self.body_h = self.said["body_height"] = round(max(lo, math.floor(room * 100 + 1e-6) / 100), 3)
        for text, *names in B.says(self.body_v()):
            self.clash(text, *names)
        self.load_at, self.behind, self.slack = None, 0.0, (0.0, 0.0)        # (slack: how far the load could go forward and back on its bed)
        self.bays = B.bays(self.body_v())
        if B.within:                                                  # (stakes and boards want the same edge)
            for p in [p for p in self.puts if p.field == "edge" and p.thing.high(self.vals(p.thing, p.own)) > .1]:
                if self.many("edge")[1]:
                    self.clash(f"{p.thing.label}: the boards stand there", "edge", "body", entry=("edge", p.number))
                self.puts.remove(p)
        self.room_for_load = self.free_for() if L.blocks or L.unseen else (0.,) * 4
        if B.least and self.bed_long < B.least - 1e-6:
            self.clash(f"{B.label}: it needs {m2(B.least)} of bed, here are {m2(self.bed_long)}", "body", "axles", "length", "bed")
        if L.make is None:
            return
        n, w, h = self.now = L.size(self.load_v())
        q = self.lies_on()
        if L.on == "locks":
            if not self.at.seat:
                return                                                # (said by needs)
            d1 = self.at.seat[1]
            low = self.at.seat[0] - .03
            a = d1 - n if d1 - n > low else self.rear - n
            ax = sum(self.at.axles) / len(self.at.axles)
            if n < 9 and self.semi and a + n / 2 > .97 * ax:          # a short one stands further to the front, or the trailer tips back
                a = next((q for q in self.at.spots if q + n / 2 <= .97 * ax), a)
            if a < low or a + n > d1 + .25:
                self.clash(f"The load ({small(L.label)}) is {m2(n)} long, the frame takes {m2(min(self.rear, d1 + .25) - low - .01)}", "load", "length", "ahead", "pull")
            self.load_at = (round(a, 4), self.floor)
        elif L.on == "keel":
            if self.at.seat and self.F.beams:                         # (else said by needs)
                boat_fit.put(self)
        elif L.on == "seat":
            if not self.at.seat:
                return
            a, b = self.at.seat
            self.load_at = (round((a + b) / 2 - n / 2, 4), round(self.floor + self.B.rest, 4))
            if n > b - a + 1e-6:
                self.clash(f"The load ({small(L.label)}) is {m2(n)} long, there is room for {m2(b - a)}", "load", "load_length", "load_number", "length", "pull", "body_bays")
            if self.F.well and w > self.F.well + 1e-6:
                self.clash(f"{L.label} is {m2(w)} wide, the well {m2(self.F.well)}", "load", "load_width", "load_number", "frame")
            if h > B.room(self.body_v()) + 1e-6:
                self.clash(f"{L.label} is {m2(h)} high; under the roof there are {m2(B.room(self.body_v()))}", "load", "load_height", "body_height", "body")
        elif L.on == "shaft":                                         # a drum hangs on its shaft, between two arms
            if self.at.seat and "drum" in self.F.gives:
                d, z = self.at.seat[0], self.at.laid[0]
                self.load_at = (round(d - n / 2, 4), round(z - h / 2, 4))
        elif L.on == "ends":
            if not self.at.seat:
                return
            a, b = self.at.seat
            front = (a + b) / 2 - n / 2                               # (ahead of the king pin stands the cab: the rest reaches out behind)
            self.load_at = (round(max(front, -NOSE) if self.semi else front, 4), round(self.floor + self.B.rest, 4))
            if n < b - a + .6:
                self.clash(f"The load ({small(L.label)}) is {m2(n)} long; it must reach over both ends, {m2(b - a + .6)}", "load", "load_length", "pull", "length")
        elif L.on == "held":
            if B.hold is not None:                                    # (else said by needs)
                d, z = B.hold(self)
                self.load_at = (round(d, 4), round(self.floor + z, 4))
                self.clear_of(W.made(self.held))
                why = B.lets(self.own("body", B)) if B.lets else ""
                if why:
                    self.clash(why, *dict.fromkeys(f"body_{n}" for n, _most in B.angles.values()), "load")
        elif q is not None and set(self.F.gives) & {"keel", "cars"}:
            self.clash(f"{L.label}: it needs a bed; this frame has {'only beams beside a keel' if 'keel' in self.F.gives else 'decks for cars'}", "load", "frame")
        elif q is not None:
            out = max(0.0, min(L.reach(self.load_v()), q.d0 - d0))   # (an arm that hangs over what is before the bed)
            if L.unseen and self.permit and 0 < n - q.length <= min(BEHIND, .25 * n) and q.d1 >= self.at.decks[-1].d1 - 1e-6:      # (a long one stands out behind, with a board and a flag)
                self.behind = round(n - q.length, 4)
            elif n > q.length + out + 1e-6:
                self.clash(f"The load ({small(L.label)}) is {m2(n)} long, the bed {m2(q.length + out)}", "load", "load_length", "length", "bed", "pull")
            if w > self.width + self.widen + 1e-6 and not self.permit:
                self.clash(f"{L.label} is {m2(w)} wide, the bed {m2(self.width)}: that needs a permit", "load", "load_width", "permit", "widen")
            if B.within and (w > self.width - B.within + 1e-6 or n > q.length - B.within):
                self.clash(f"{L.label} is {m2(n)} x {m2(w)}, between the boards there are {m2(q.length - B.within)} x {m2(self.width - B.within)}", "load", "load_length", "load_width", "body", "length", "permit")
            a = q.d0 + max(.10, (q.length - n) / 2 - .05 * q.length) if q.length - n > .3 else q.d0 + max(0.0, q.length - n) / 2
            head = next((p.thing.room(self.vals(p.thing, p.own, long=0.0)) for p in self.puts if p.field == "front_things"), 0.0) if q is self.at.decks[0] else 0.0
            a = max(a, q.d0 + head + .02) if n < q.length - head - .04 else a
            a = max(q.d0 - out, min(a, q.d1 - n - .10)) if out else a
            self.slack = (max(0.0, a - q.d0 - head - .02), max(0.0, q.d1 - a - n))
            self.load_at = (round(a, 4), round(q.z + self.F.pack(self), 4))
            if head and a < q.d0 + head - 1e-6:
                self.clash(f"{L.label} and what stands at the front of the bed need {m2(n + head)}, the bed has {m2(q.length)}", "load", "load_length", "front_things", "length")
            tight = [p for p in self.puts if p.field == "edge" and p.thing.high(self.vals(p.thing, p.own)) > .1 and w > self.width - .22]
            if tight and not self.many("edge")[1]:                    # (stakes nobody asked for stay at home)
                self.puts, tight = [p for p in self.puts if p not in tight], []
            for p in tight:
                self.clash(f"{L.label} is {m2(w)} wide: between the {small(p.thing.label)} {m2(self.width - .22)} are free", "load", "load_width", "edge")

    def lies_on(self):
        """The deck a load lies on; a stiff one over both halves of a bed that is pulled apart."""
        q, D = self.bearing, self.at.decks
        flat = q is not None and self.L.spans and self.pull and "floor" in self.F.gives and all(p.name == q.name and abs(p.z - q.z) < .002 for p in D)
        return F.Deck(D[0].d0, D[-1].d1, q.z, q.name) if flat else q

    def free_for(self) -> tuple:
        """What a load may be on the bed: (long, wide, high, tonnes)."""
        q = self.lies_on()
        if q is None or self.closed():
            return (0.0, 0.0, 0.0, 0.0)
        head = next((p.thing.room(self.vals(p.thing, p.own, long=0.0)) for p in self.puts if p.field == "front_things"), 0.0) if q.d0 <= self.at.decks[0].d0 + 1e-6 else 0.0
        kept = self.L, self.sp, list(self.clashes), dict(self.said)
        self.L, self.sp = F.module("load", "none"), {**self.sp, "weight": None}
        self.weigh()                                                  # (what lies in the middle of the bed)
        most = self.most
        self.L, self.sp, self.clashes, self.said = kept
        del self.weight
        return (round(math.floor((q.length - head - .10) * 20 + 1e-6) / 20, 3), round(self.width, 3), round(max(.5, SP.LEGAL["height"] - q.z), 3), math.floor(most * .92 * 2) / 2)

    def tied(self) -> tuple:
        """How the load is tied down, as ``loads.lash`` works it out; () = not."""
        L, how = self.L, self.one("lashing")
        if not self.load_at or L.blocks is None or how == "none":
            return ()
        v = self.load_v()
        return LD.lash(L.blocks(v), L.tie if how == "auto" else how, tonnes=L.tonnes(v), every=L.every, whole=L.size(v), **self.edge_for())

    def edge_for(self) -> dict:
        """What ``loads.lash`` asks of the bed, from the load's front: how wide, from where to where, its rings, what stands at its edge, its gaps."""
        q, d, D = self.lies_on(), self.load_at[0], self.at.decks
        edge = [(p.thing.high(self.vals(p.thing, p.own)) > .1, [round(m - d, 4) for m in p.many]) for p in self.puts if p.field == "edge"]
        return {"wide": round(self.width, 3), "bed": (round(q.d0 - d, 4), round(q.d1 - d, 4)), "rings": [m for high, ms in edge if not high for m in ms], "busy": [m for high, ms in edge if high for m in ms],
                "gaps": [(round(a.d1 - d, 4), round(b.d0 - d, 4)) for a, b in zip(D, D[1:]) if b.d0 > a.d1 + .05 and a.d0 >= q.d0 - 1e-6 and b.d1 <= q.d1 + 1e-6]}
    def clear_of(self, what) -> None:
        """A load held by its round end that hits the bed behind its carrier, or the road."""
        stands, (d, z) = self.facts()["stands"], self.load_at
        P = W.points(what, stands, self.facts()["rest_at"] or W.REST * what.long)
        own = [n for n in ("body_raise", "body_turn", "body_lean", "body_up") if n in self.f]
        if z + P[:, 2].min() < .08:
            self.clash(f"{self.L.label}: held like this it touches the road", "load", *own, "load_length", "load_bend", "load_chord", "load_low", "floor")
        for q in self.at.decks:
            on = (P[:, 0] > q.d0 - d) & (P[:, 0] < q.d1 - d) & (P[:, 0] > .5) & (np.abs(P[:, 1]) < self.width / 2)
            if on.any() and z + P[on, 2].min() < q.z + .05:
                self.clash(f"{self.L.label}: held like this it hits the bed behind it" + (": raise it first" if own and "body_raise" in own else ""), "load", *own, "load_chord", "load_length", "load_root")
                break

    def closed_to(self) -> float:
        """Where a closed body ends (d); its bed's front edge when there is none."""
        return self.body_d + self.bed_long if self.B.closed else self.front_d

    # ------------------------------------------------------------------ steering
    def steer(self) -> None:
        """Which lines steer, and how far: ``self.turned`` = {number of the line, from 0: degrees}."""
        kind, n = self.one("steering"), self.n
        most = F.STEERING[kind][1]
        want = self.num("steered")
        usual = {"stiff": 0, "self": 1, "led": max(1, n - 1), "bogie": n, "lines": n, "hand": max(1, n - 1)}[kind]
        if want is None:
            u = self.start.get("steered") if kind == self.start.get("steering") and n == self.start.get("axles") else None
            want = u if u is not None else usual
            self.said["steered"] = int(want)
        want = int(round(want))
        if kind == "stiff" and want:
            self.clash("Stiff axles do not steer: choose how they are steered", "steered", "steering")
        if kind != "stiff" and not want:
            self.clash("None of its axles steers: then they are stiff", "steered", "steering")
        if want > n:
            self.clash(f"It has {n} axle{'s' if n > 1 else ''}: {want} cannot steer", "steered", "axles")
        if kind in ("bogie", "lines") and want not in (0, n):
            self.clash(f"{'In a turning bogie' if kind == 'bogie' else 'Here'} every axle steers", "steered", "steering")
        want = min(want, n)
        if kind == "lines" and self.A.id != "swing" and "turns" not in self.A.gives:
            self.clash("Every line steers: that needs axles that swing under the bed", "steering", "axle")
        if kind == "bogie" and "bogie" not in self.F.gives:
            self.clash("A turning bogie needs a frame whose load lies on it", "steering", "frame")
        if self.A.id == "beside" and kind != "stiff":
            self.clash("Wheels beside the bed do not steer", "steering", "axle")
        total = len(self.at.axles)
        self.turned = {k: most for k in range(total - want, total)}
        if kind == "lines":
            self.turned = {k: most for k in range(total)}
        if "front_steers" in self.F.gives and want:                   # (the bogie before the bed too)
            self.turned.update({k: most for k in range(self.nf)})
        if self.C.turns and not self.semi:
            self.turned.update({k: 0 for k in range(self.nf)})        # (they turn with the drawbar)
        lift = self.one("lift")
        self.lifted = {"none": (), "first": (0,), "last": (total - 1,), "first_two": (0, 1)}[lift]
        if self.lifted and (self.A.id != "beam" or n < 2 or self.C.turns):
            self.clash("Only one of several ordinary axles can be lifted", "lift", "axles", "axle", "coupling")
        elif lift == "first_two" and n < 3:
            self.clash("Two axles are lifted: then it needs three", "lift", "axles")
        if self.lifted and (self.num("weight") or 0) > 8:
            self.clash(f"With {self.num('weight'):g} t on it all axles stand on the road", "lift", "weight")
        # the swept circle
        stiff = [a for k, a in enumerate(self.at.axles) if k not in self.turned]
        if self.semi and not self.special():
            line = sum(stiff) / len(stiff) if stiff else self.at.axles[-1] * .5
            most_d = SWEPT(self.width)
            if line > most_d + .01:
                self.clash(f"From the king pin to the middle of the stiff axles it is {m2(line)}; to get round a corner at most {m2(most_d)}, or more axles steer",
                           "steering", "steered", "overhang", "length", "axles", "pull", "permit")

    def special(self) -> bool:
        return self.permit

    # ------------------------------------------------------------------ what it weighs
    def weigh(self) -> None:
        n, one = self.n, self.tyre.carries * len(self.F.rows(self)) * self.F.slow
        neck, truck = 999.0, False
        self.empty = round(self.kerb(n), 2)
        # K1 and L6 (1042a). Scale only the length-dependent part of the tare.
        if n == 3:
            if self.sp["design"] == "semi_low_deep" and self.N.id == "goose_off" and self.A.id == "beam":
                self.empty = round(16.50 + .45 * (self.bed - 7.60), 2)
            elif self.sp["design"] == "semi_curtain_long" and self.B.id == "curtain":
                self.empty = round(5.94 + .28 * (self.bed_long - 13.62), 2)
        for why, *names in self.B.refuses(self.body_v()):
            self.clash(why, *names)
        ax = sum(self.at.axles[self.nf:]) / n
        back = one * n if self.permit else min(group_road(n, self.pitch), one * n)
        front_cap = one * self.nf if self.permit else min(group_road(self.nf, self.pitch), one * self.nf)
        if self.nf and not self.C.turns:                              # lines before and behind the bed share
            ax = sum(self.at.axles) / len(self.at.axles)
            back += front_cap
        mid = self.load_at[0] + (self.L.middle(self.load_v()) if self.L.middle else self.L.size(self.load_v())[0] / 2) if self.load_at else sum(self.at.seat) / 2 if self.at.seat else (self.bearing.d0 + self.bearing.d1) / 2 if self.bearing else (self.front_d + self.rear) / 2
        own_mid = (max(self.front_d, 0) + self.rear) / 2
        steady = self.B.steady(self) if self.B.steady else None       # a load that reaches far behind, and the ballast against it
        if steady:
            own_mid = (own_mid * (self.empty - steady[0]) + steady[1] * steady[0]) / self.empty
            half = self.at.axles[self.nf:][n // 2:] or self.at.axles[-1:]                   # (its lines are held in groups: it would tip over the middle of the rear one)
            ax = sum(half) / len(half)
        if self.F.supports:                                              # two ends: each carries its part, the front one half on the truck
            a, t, b, front = self.F.supports(self)
            r = max(.05, (mid - a) / max(1.0, b - a))
            on = min(1.0, t / max(.5, sum(self.at.axles[:self.nf]) / self.nf)) if self.nf else 0.0
            if r > .95:
                self.clash(f"{self.L.label}: it lies too far behind the rear dolly and would tip off the front one", "load", "load_length", "length", "pull")
                r = .95
            behind = self.empty - front
            room = [(one * n - behind) / r, (PIN_BUILT - front * (1 - on)) / max(.01, (1 - r) * (1 - on))] + ([(one * self.nf - front * on) / max(.01, (1 - r) * on)] if self.nf else [])
            truck = room[1] <= min(room)
            most, share, own = min(room), r + (1 - r) * on, (behind + front * on) / self.empty
        elif self.semi or not self.C.turns:
            ax = max(ax, .5)                                          # (an axle under the king pin is said already)
            share = max(.15, mid / ax)                                # of the load on the axles, the rest on the king pin
            own = min(1.0, own_mid / ax)
            if steady and share > 1:
                here = self.num("weight") if self.num("weight") is not None else self.L.tonnes(self.load_v()) if self.L.make else 0.0
                over = here * (share - 1) - self.empty * (1 - own)
                if over > .05:
                    self.clash(f"{self.L.label}: {here:.1f} t reach so far behind that it would tip backwards: more lines of axles, or a shorter one", "load", "load_length", "weight", "axles")
            elif self.semi and share > 1 + 1e-6:
                self.clash("Its load lies behind the middle of its axles: the trailer would tip back off the truck", "overhang", "load", "axles_front", "axles", "spacing", "length", "bed", "front")
                share = 1.0
            pin = PIN_BUILT if self.permit else PIN_ROAD if self.semi else 1.0
            if self.sp["design"] == "semi_low_deep" and self.F.id == "well" and self.N.id == "goose_off":
                pin = min(pin, 30.)
            room = [(back - self.empty * own) / share]
            if steady:                                                # its neck and its lines are hydraulic: more than the truck takes goes to the axles
                neck = NECK
                room += [back + neck - self.empty, steady[2]]
            elif share < .999 and self.semi:
                room.append((pin - self.empty * (1 - own)) / (1 - share))
            most = min(room)
            truck = len(room) == 2 and room[1] <= most
        else:
            f = sum(self.at.axles[:self.nf]) / max(1, self.nf)
            share, own = min(1.0, max(0.0, (mid - f) / (ax - f))), .5
            most = min((back - self.empty / 2) / max(.05, share), (front_cap - self.empty / 2) / max(.05, 1 - share))
        if self.C.how == "ball":                                      # (class O2, Regulation (EU) 2018/858, Article 4: up to 3.5 t)
            most = min(most, BALL_MOST - self.empty)
        most = max(0.0, most)
        self.most = round(math.floor(most * 2 + 1e-6) / 2, 1)
        self.can = back                                               # what the lines at the rear may carry, with the trailer itself
        more = self.with_permit() or (": the front end would rest too heavily on the truck" if truck else "")
        v = self.num("weight")
        its = self.B.carries(self.body_v()) if self.B.carries else 0.0
        carried = its + (self.L.tonnes(self.load_v()) if self.L.make else 0.0)
        if v is None:
            v = carried if self.L.make or self.B.carries else self.most
            self.said["weight"] = v = round(math.floor(v * 2 + 1e-6) / 2, 1)
            self.short = max(0.0, carried - self.most - .05)
            if self.short:
                self.clash(f"{self.L.label if self.L.make else self.B.label} weighs {carried:.1f} t; {self.lines_said()} can carry {self.most:.1f} t here{self.with_permit()}", "load", "load_length", "axles", "tyre", "spacing", "length")
        elif v > self.most + .05:
            self.short = v - self.most
            self.clash(f"The load of {v:g} t is too much: {self.lines_said()} can carry {self.most:.1f} t here{more}", "weight", "axles", "tyre", "spacing", "length", "load")
        self.weight = v
        self.on_axles = round(max(self.empty * own + v * share, self.empty + v - neck), 1)
        self.on_pin = round(self.empty + v - self.on_axles, 1) if self.semi else 0.0
        self.loaded = bool(self.L.make) or self.num("weight") is not None      # an automatic weight is what it may carry, not what lies on it
        self.pin_now = self.on_pin if self.loaded else round(min(neck, self.empty * (1 - own)), 1) if self.semi else 0.0
        self.axles_now = self.on_axles if self.loaded else round(max(self.empty * own, self.empty - neck), 1)

    def gross(self) -> float:
        """Tonnes on the road, without a second trailer: empty when nobody said what it carries."""
        return round(self.empty + (self.weight if self.loaded else 0.0), 2)

    def with_permit(self) -> str:
        return "" if self.permit or self.B.closed or self.one("long_set") == "yes" else "; more only as a wide or long load, with a permit"

    def lines_said(self) -> str:
        n = self.n + self.nf
        even = "even " if self.lines and self.num("axles") is None else ""
        return f"{even}{n} axles {m2(self.pitch)} apart" if n > 1 else "one axle"

    # ------------------------------------------------------------------ what pulls it, what it pulls
    def coupled(self) -> None:
        corner = math.hypot(self.ahead, self.width / 2 - .02)         # (a corner is rounded)
        if self.semi and not self.permit and corner > FRONT_TURN + .01 and not self.nose_narrow():
            self.clash(f"From the king pin to the front corner it is {m2(corner)}, at most {m2(FRONT_TURN)}", "ahead", "width", "front")
        t = self.sp.get("trailer")
        d = SP.design_of(t) if isinstance(t, dict) else None
        if d is not None and SP.trait(t, "hitch") is not None and SP.trait(t, "hitch")[0] not in self.couplings():
            self.clash("A second trailer needs a coupling at the rear of this one: a hook, or a frame with a fifth wheel", "trailer", "rear", "frame")
        elif d is not None and d.frame is not None and SP.trait(t, "hitch") is not None:
            for text in self.second(d.frame.layout(t)):
                self.clash(text, "trailer", "coupling_z", "length", "overhang", "body", "weight")

    def second(self, t: "Layout") -> list:
        """What does not go together between this trailer and the one behind it, in sentences."""
        out, (x, _y, z) = [], self.couplings()[t.C.how]
        at = self.first - x                                           # metres behind this trailer's own coupling
        if t.C.how == "drawbar":
            gap = t.bar() - (self.rear + self.F.out - at)
            if gap < .8:
                out.append(f"Between the two trailers {m2(max(0.0, gap))} are left; in a bend they need 0.80 m")
            return out
        if abs(z - t.pin) > .13:
            out.append(f"The fifth wheel of the first trailer stands {m2(z)} high, the second one needs {m2(t.pin)}")
        if self.B.closed and at - self.closed_to() < t.swing() - .01:
            out.append(f"In a bend the second trailer's front swings {m2(t.swing())} round its king pin; to the first one's body {m2(max(0.0, at - self.closed_to()))} are free")
        need = math.sqrt(max(0.0, (self.rear + self.F.out - at) ** 2 + 1.0 - t.S.y ** 2)) if self.rear > at else 0.0
        if t.clear() < need - .03:
            out.append(f"In a bend the first trailer's rear end swings {m2(need)} behind the king pin; the second one's legs or neck leave {m2(t.clear())}")
        here = t.pin_now * (1.0 if not self.semi else min(1.0, at / max(.5, sum(self.at.axles) / len(self.at.axles))))
        if self.axles_now + here > self.can + .5:
            out.append(f"The second trailer rests with {t.pin_now:.1f} t on the first one; with that its axles carry {self.axles_now + here:.1f} t, at most {self.can:.1f} t")
        return out

    def swing(self) -> float:
        """How far its front reaches round the king pin, in a bend."""
        if "cooler" in self.B.gives:                                  # (bowed to stay within its circle)
            return round(max(math.hypot(self.ahead, self.width / 2 - .02), TW.ROUND, self.ahead + .15), 3)
        out = math.hypot(self.ahead, self.width / 2 - .02) if not self.nose_narrow() else min(FRONT_TURN, math.hypot(self.ahead, self.width / 2))
        if self.L.on == "ends" and getattr(self, "load_at", None):    # (a tube that reaches out over the front)
            out = max(out, math.hypot(max(0.0, -self.load_at[0]), self.carried()[1] / 2))
        return round(out, 3)

    def bar(self) -> float:
        """From the eye to the first thing that stands behind it: the bed, or the next trailer's front on a dolly."""
        return round(self.front_d, 3)

    def nose_narrow(self) -> bool:
        """The front of a container frame or a tank is narrow or round: its corners are not at its full width."""
        return "narrow_nose" in self.F.gives or "narrow_nose" in self.B.gives

    def clear(self) -> float:
        """Metres behind the king pin that are free below the coupling's height: for the truck's rear end in a bend."""
        out = self.N.clear(self)
        if self.S.make:
            out = min(out, self.legs_d - self.S.half)
        out = min([out, *(p.at[0] for p in self.puts if p.field in ("left", "right", "under"))])
        return round(out, 3)

    def hitch(self) -> tuple:
        return self.C.how, (round(self.first, 4), 0.0, round(self.pin, 4))

    def couplings(self) -> dict:
        out = {how: (round(self.x(self.rear) + x, 4), 0.0, round(z, 4)) for how, (x, z) in self.F.couplings(self).items()}
        for p in self.puts:
            for how, (x, z) in p.thing.couplings(self.vals(p.thing, p.own, long=0.0)).items():
                out[how] = (round(self.x(self.rear) + x, 4), 0.0, round(z, 4))
        return out

    # ------------------------------------------------------------------ answers
    def x(self, d: float) -> float:
        return round(self.first - d, 4)

    def zones(self) -> bool:
        return self.B.closed or self.L.id != "none"

    def nose(self) -> dict:
        up, z = self.closed() or self.puts_front(), self.floor        # on the body's front wall or the headboard, else on the bed's edge
        got = {"head_z": z + (.24 if self.puts_front() else .09 if up else -.09), "lamp_z": min(1.45, z + (.06 if self.puts_front() else .10 if up else -.09)), "lamp_y": self.width / 2 - .155, "bar": False, "out": 0.0, **self.F.nose(self)}
        return got

    def size(self) -> Size:
        rear, top, wide = self.rear, 0.0, self.width + self.widen
        front = self.ahead + self.nose()["out"] if self.semi else 0.0
        for q in self.at.decks:
            top = max(top, q.z)
        top = max(top, self.N.high(self), self.F.top(self), self.S.high(self), *([max(self.boards(), self.boards_front()) + .15] if self.boards() else []))
        if not self.semi:
            top = max(top, self.pin + .10)                            # (a low bed behind a high eye)
        rear += self.F.out + .01 if self.F.out > 0 else 0.0
        if hasattr(self, "bed_long") and self.B.make:
            v = self.body_v()
            top, front = max(top, self.floor + self.B.high(v)), max(front, -self.body_d + self.B.out(v)) if self.semi else front
            rear = max(rear, self.rear + self.B.back(v))
            wide = max(wide, self.width + 2 * self.B.side(v))
            if self.B.width and not self.widen:
                wide = max(wide, self.B.width)
            wide = max(wide, self.width + 2 * self.B.aside(v))
            wide = max(wide, self.B.over(v))
        if getattr(self, "load_at", None) and self.L.extent:
            f, b, half, _low, high = self.L.extent(self.load_v())
            top, wide, rear = max(top, self.load_at[1] + high), max(wide, 2 * half), max(rear, self.load_at[0] + b)
            front = max(front, -self.load_at[0] - f)
        elif getattr(self, "load_at", None):
            n, w, h = self.L.size(self.load_v())
            top, wide = max(top, self.load_at[1] + h), max(wide, w + 2 * self.L.aside(self.load_v()))
            rear, front = max(rear, self.load_at[0] + n), max(front, -self.load_at[0]) if self.semi else front
        for p in self.puts:
            v = self.vals(p.thing, p.own, long=0.0, hang=p.at[1])
            top = max(top, p.at[1] + p.thing.high(v))
            if p.field == "rear":
                rear = max(rear, self.rear + p.thing.room(v))
            if p.field == "front_things" and self.semi:
                front = max(front, self.ahead + .04)
        track = self.track()[0]
        wide = max(wide, 2 * track + self.tyre.w + (.12 if self.A.id == "beside" else 0))
        return Size(self.x(rear), self.x(-front), round(wide, 4), round(top, 4), self.B.conditioned,
                    self.permit or bool(self.B.special(self.body_v())) or bool(self.L.make and self.L.special(self.load_v())) or any(p.thing.special(self.vals(p.thing, p.own, long=0.0, hang=p.at[1])) for p in self.puts), long=self.one("long_set") == "yes")

    def waist(self) -> float:
        return 1.6

    def value(self, name: str):
        if name in self.said and self.num(name) is None:
            return self.said[name]
        f = self.f.get(name)
        if f is not None and f.sort == "several":
            out, seen = [], set()
            for p in sorted((p for p in self.puts if p.field == name), key=lambda p: p.number):
                if p.number not in seen:
                    seen.add(p.number)
                    out.append([p.thing.id, p.own] if p.own else p.thing.id)
            return out
        return self.sp.get(name)

    def places(self) -> list:
        """What hangs beside and under the frame: [(id, field, from d, to d)]."""
        return [(p.thing.id, p.field, p.at[0], round(p.at[0] + p.length, 4)) for p in self.puts if p.field in ("left", "right", "under")]

    def axle_list(self) -> list:
        """As ``kit.Axle``: what the rig, the dirt and the far shape need. ``wheel_1l`` is the first line's left wheel, in every length."""
        y, t = self.track()[0] + self.F.rows(self)[-1], self.tyre
        return [Axle(self.x(d), y, t.r - .012, t.w, {"L": f"wheel_{k + 1}l", "R": f"wheel_{k + 1}r"}, steered=self.turned.get(k, 0) > 0, twin=bool(t.twin)) for k, d in enumerate(self.at.axles)]

    # ------------------------------------------------------------------ for driving and for moves
    def drive(self) -> dict:
        """What ``core/drive_trailer.Trailer`` asks for, as plain numbers (tasks/0846/CORE-API.md): x is counted from the coupling (the front axle of a turning
        drawbar), behind it negative; angles in degrees. ``steering`` = {"kind", "turn", "lines"} or None."""
        y, t = self.track()[0] + self.F.rows(self)[-1], self.tyre
        base = sum(self.at.axles[:self.nf]) / self.nf if self.C.turns and self.nf and not self.semi else 0.0
        rows = [{"x": round(base - d, 4), "track": round(2 * y, 4), "steer": self.turned.get(k, 0), "r": round(t.r - .012, 4), "twin": bool(t.twin)} for k, d in enumerate(self.at.axles)
                if not (self.C.turns and not self.semi and k < self.nf)]
        s = self.size()
        kind = "semi" if self.semi else "drawbar" if self.C.turns else "centre"
        steering = self.one("steering")
        have = self.couplings()
        return {"title": F.FRAME.title(self.sp), "kind": kind, "axles": rows, "front": round(s.front - self.first + base, 4), "rear": round(self.x(self.at.axles[-1]) - s.rear, 4), "width": s.width,
                "fold": self.C.fold, "bar": round(base, 4), "front_axle": {"x": 0.0, "track": round(2 * y, 4), "r": round(t.r - .012, 4), "twin": bool(t.twin)} if kind == "drawbar" else None,
                "hook": round(have["drawbar"][0] - self.first + base, 4) if "drawbar" in have else None, "fifth": round(have["fifth_wheel"][0] - self.first + base, 4) if "fifth_wheel" in have else None,
                "steering": None if steering == "stiff" else {"kind": steering, "turn": F.STEERING[steering][1], "lines": sorted(self.turned)}, "dolly": "dolly" in self.tags}

    def moves(self) -> list:
        """What moves, in plain words: [{"node", "name", "pivot" (x, y, z), "how" ("z" | "y" | "slide" | "x"), "far", "carries": (nodes that go along)}]. The names are the same in every length."""
        out = []
        for p in self.pieces():
            level = "full" if self.sp.get("quality") == "full" and p.module.full else "light"
            m = p.module.make(p.v.at(level, True)) if p.module.make else None
            for node, door in (m.doors if m else {}).items():
                if node not in [q["node"] for q in out]:
                    x, y, z = door.pivot
                    out.append({"node": node, "name": p.module.moving.get(node, p.module.label), "pivot": (round(x + p.at[0], 4), round(y * p.turn[1] + p.at[1], 4), round(z + p.at[2], 4)), "how": door.how,
                                "far": door.far, "carries": (), "on": door.on})
        total = len(self.at.axles)
        wheels = [w for k in range(total) for w in (f"wheel_{k + 1}l", f"wheel_{k + 1}r")]
        if self.C.turns and not self.semi and self.nf:
            out = [{**q, "carries": tuple(wheels[:2 * self.nf])} if q["node"] == "dolly" else q for q in out]
        return out

    def slides(self) -> list:
        """What moves by a number instead of a hinge, for a slider: [{"choice", "name", "from", "to", "now"}]. The shapes are made for each value (pulled out), or the
        number stands for the hinge of ``moves()`` named by "part" (a blade raised)."""
        by = {n: part for part, (n, _most) in self.B.angles.items()}
        out = []
        for i in ("pull", "widen", *(f"body_{n}" for n in by)):
            f = self.f.get(i)
            if f is not None:
                now = self.num(i)
                out.append({"choice": i, "name": f.label, "part": by.get(i[5:], "") if i.startswith("body_") else "", "from": f.lo, "to": f.hi, "now": now if now is not None else self.said.get(i, 0.0)})
        return out

    def own_load(self, found):
        """4 x 4 from the user's own mesh (``wind_loads.find``) to the trailer's coordinates, as its carrier holds it now."""
        f, M = self.facts(), np.eye(4)
        M[:3, 3] = self.x(self.load_at[0]), 0.0, self.load_at[1]
        return M @ W.onto(found, f["rest_at"], f["stands"])

    # ------------------------------------------------------------------ the shapes in their places
    def facts(self) -> dict:
        t = self.tyre
        got = {"@": (F.SHELF, self), "floor": self.floor, "wide": self.width, "pin": self.pin, "ahead": self.ahead, "neck": self.neck, "neck_z": self.neck_z, "bed": self.bed, "pull": self.pull, "pitch": self.pitch,
               "front_lines": self.nf, "tyre_r": t.r, "tyre_w": t.w, "rim_r": t.rim, "rim": self.one("rim"), "twin": bool(t.twin), "paint": "body" if self.one("frame_paint") == "body" else "chassis",
               "twin_gap": t.twin if self.A.id != "swing" else .25, "slope": .55 if self.own("frame", self.F).get("slope") == "slope" else 0.0, "legs": self.one("legs"), "ledge": "floor" in self.F.gives, "gap": .06, "beside": self.A.id == "beside",
               "edge": self.B.edge, "girder": self.F.girder, "closed": self.B.closed, "trough": self.F.trough(self), "bar_long": round(max(0.0, -self.ahead), 4), "special": self.permit}
        if hasattr(self, "at"):
            decks = self.at.decks
            got.update(bogie_z=next((q.z for q in reversed(decks) if q.name == "bogie"), self.floor), seat=self.at.seat or (0.0, 0.0))
            got.update(rear=self.at.rear, axles=self.at.axles, lines=len(self.at.axles), many=len(self.at.axles) > 4, joint=self.at.split, under=round(self.F.under(self), 4),
                       turns=round(sum(self.at.axles[:self.nf]) / self.nf, 4) if self.nf else 0.0)
        else:
            got.update(bogie_z=self.floor, seat=(0.0, 0.0), rear=0.0, axles=(), lines=0, many=False, joint=(), under=.8, turns=0.0)
        at = getattr(self, "load_at", None)
        got.update(load_box=(round(at[0], 4), round(at[0] + self.now[0], 4), round(self.now[1], 4), round(at[1] + self.now[2] - self.floor, 4)) if at else (), body_high=getattr(self, "body_h", 0.0), bays=getattr(self, "bays", 1),
                   pulled=(round(self.at.split[0] + self.ahead, 4), round(self.at.split[0] + self.pull + self.ahead, 4)) if self.pull and hasattr(self, "at") and self.at.split else ())
        got.update(beams=self.F.beams, boat=(boat_fit.key_of(self), *(round(x, 4) for x in at)) if at and self.L.hull else ())
        got.update(zip(("load_long", "load_wide", "load_high", "load_tonnes"), getattr(self, "room_for_load", (0.0,) * 4)))
        if hasattr(self, "weight"):
            got["weight"] = self.weight
        got["deflection"] = (self.sp.get("lock_angle") or 0.) if not self.sp.get("detach") else 0.
        got["unhook"] = tuple((self.sp.get(k) or 0.) / 100 for k in ("detach", "locker"))
        got["opening"], got["flaps"] = F.openings(self.sp)
        got.update(laid=self.at.laid if hasattr(self, "at") else (), widen=getattr(self, "widen", 0.0), carried=self.carried(), rows=len(self.F.rows(self)), bars=self.bars(), pack=self.F.pack(self) if hasattr(self, "at") else 0.0)
        if hasattr(self, "held"):
            own = self.own("body", self.B)
            got["laden"] = self.L.make is not None
            got["held"], got["stands"] = self.held, tuple(self.B.moved(self, own)) if self.B.moved and hasattr(self, "at") else ()
            got["held_at"], got["axis"] = self.B.hold(self) if self.B.hold and hasattr(self, "at") else (0.0, 0.0)
            got["rest_at"] = round(self.at.seat[1] - self.at.seat[0], 4) if hasattr(self, "at") and len(self.at.seat) > 1 else 0.0
        return got

    def boxes(self) -> list:
        """Blocks of the far shape that belong to no module: none so far."""
        return []

    def full_pieces(self):
        parts = self.pieces()
        if self.F.id != "well" or self.N.id != "goose_off":
            return parts
        # The split model hangs the parts on the neck. For a fixed display
        # move their origins too, including the lights and the warning boards.
        from .trailer_chassis import _detachable
        dx = 4 * _detachable.travel((self.sp.get("detach") or 0.) / 100)["neck"]
        for i, p in enumerate(parts):
            forward = p.module.id == "board" and p.v.look == 1 or p.module.id == "marker" and p.at[0] > self.first - self.neck
            if p.kind in ("legs", "coupling") or p.module.id == "head" or forward:
                parts[i] = replace(p, node="neck", at=(p.at[0] + dx, *p.at[1:]))
        return parts

    def pieces(self) -> list:
        """The shapes and their places, the frame first."""
        out, P, shape = [], Piece, lambda i: F.module("shape", i)      # noqa: E731
        X = lambda d: round(self.first - d, 4)                          # noqa: E731

        def add(m, v, at, turn=(1, 1), node="body", kind="shape"):
            if m is not None and m.make is not None:
                out.append(P(m, v, tuple(round(float(c), 4) for c in at), turn, node, kind))
        add(self.F, self.vals(self.F, self.own("frame", self.F), long=round(self.whole, 4)), (X(0), 0, 0), kind="frame")
        add(self.N, self.vals(self.N, self.own("front", self.N)), (X(0), 0, 0), kind="front")
        add(self.C, self.vals(self.C, {}), (X(0), 0, 0), kind="coupling")
        # axles and wheels
        t, (y, inner), many = self.tyre, self.track(), len(self.at.axles) > 4
        side, crowd = "wheels" if many else "wheel", 2 if many and len(self.at.axles) * len(self.F.rows(self)) > 12 else many          # (2: more than fifty wheels)
        hang, rows = self.F.legs(self), self.F.rows(self)
        for k, d in enumerate(self.at.axles):
            up = LIFT if k in self.lifted else 0.0
            f = dict(track=y, inner=inner, steered=self.turned.get(k, 0) > 0, way=self.one("steering"), lifted=k in self.lifted, hang=round(self.hang(d) - up, 4), many=crowd, beside=self.A.id == "beside")
            if "second" in self.F.gives:                              # (its rear beams stand closer together)
                f["girder"] = .44
            if self.C.turns and not self.semi and k < self.nf:        # (it hangs from the turntable's frame, not from the bed)
                f["hang"] = round(min(f["hang"], self.floor - .43), 4)
            on = "dolly" if self.C.turns and not self.semi and k < self.nf else "body"      # (everything on this line turns with the drawbar)
            for y0 in rows:
                add(self.A, self.vals(self.A, {}, **f), (X(d), y0, up), node=on, kind="axles" if many else "axle")
            v = self.vals(shape("wheel"), {}, **{**f, "deflection": (self.sp.get("lock_angle") or 0.) if f["steered"] and not self.sp.get("detach") else 0., "many": 4 if crowd == 2 and len(self.at.axles) * len(rows) > 20 else crowd})
            for s, turn, n in ((1, (1, 1), "l"), (-1, (1, -1), "r")):
                wheel = v
                if f["steered"] and v.deflection:
                    wheel = Values(v._module, {**v._got, "deflection": s * v.deflection})
                add(shape("wheel"), wheel, (X(d), s * (y + rows[-1]), t.r - .012 + up), turn, f"wheel_{k + 1}{n}", side)
            for y0 in rows[1:]:                                       # modules side by side: the wheels between them
                v = self.vals(shape("wheel"), {}, **{**f, "many": 3 if crowd == 2 else crowd})
                for s, turn, n in ((1, (1, -1), "l"), (-1, (1, 1), "r")):
                    add(shape("wheel"), v, (X(d), s * (y0 - y), t.r - .012 + up), turn, f"wheel_{k + 1}{n}2", side)
            if self.one("guards") == "each" and self.guarded(d):
                add(shape("guard"), self.vals(shape("guard"), {}, track=y, inner=inner, top=self.guard_top(d), beside=self.A.id == "beside"), (X(d), 0, 0), node=on)
        if self.A.guards and self.one("guards") != "none":
            groups = self.groups()
            for a, b in groups:
                on = "dolly" if self.C.turns and not self.semi and self.nf and a <= self.at.axles[self.nf - 1] else "body"
                if self.one("guards") == "wide" and self.guarded(a):
                    v = self.vals(shape("guard_wide"), {}, track=y, inner=inner, group=round(b - a, 4), top=self.guard_top(a))
                    add(shape("guard_wide"), v, (X(a), 0, 0), node=on)
                add(shape("flap"), self.vals(shape("flap"), {}, track=y, inner=inner, hang=round(self.hang(b + t.r + .09) + .01, 4)), (X(b + t.r + .09), 0, 0), node=on)
        if self.S.make:
            add(self.S, self.vals(self.S, {}, top=round(hang, 4), leg_y=round(self.F.girder + .17, 3) if self.F.girder > .65 else self.S.y), (X(self.legs_d if self.semi else self.S.at[2]), 0, 0), kind="legs")
        nose = self.nose()
        if self.semi:
            v = self.vals(shape("head"), {}, head_z=round(nose["head_z"], 3), lamp_z=round(nose["lamp_z"], 3), lamp_y=0.0 if "lamps_at" in nose else round(nose["lamp_y"], 3), bar=nose["bar"])
            add(shape("head"), v, (X(self.front_d - (.035 if self.puts_front() else max(0.0, nose["out"] - .02))), 0, 0))
        if not self.semi or "lamps_at" in nose:                       # (a narrow frame has them on its first beam across)
            v = self.vals(shape("nose_lamps"), {}, lamp_z=round(min(1.4, nose["lamp_z"]), 3), lamp_y=round(nose["lamp_y"], 3), bar=nose["bar"] and not self.semi)
            add(shape("nose_lamps"), v, (X(nose.get("lamps_at", self.front_d)), 0, 0))
        for d, z, arm, wide in self.marks():
            add(shape("marker"), self.vals(shape("marker"), {}, arm=arm, wide=wide), (X(d), 0, z), kind="edge")
        # the rear
        f = dict(top=round(self.rear_top(), 3), wide=round(self.width, 3), **({"girder": round(self.width / 2 - .17, 3)} if "drum" in self.F.gives else {}))      # (a drum comes down between its arms)
        add(self.R, self.vals(self.R, {}, **f), (X(self.rear + self.F.out), 0, 0), kind="lamps")
        full = any("floor" in p.thing.slots for p in self.puts)
        if self.C.how != "ball" and not full and self.tags & {"floor", "locks"} and (self.R.id in ("round", "old") or "floor" in self.tags and not self.closed()):
            z = round((self.at.decks[-1].z if self.at.decks else self.floor) - .16, 3)
            add(shape("arms"), self.vals(shape("arms"), {}), (X(self.rear - .05), 0, z))
        if self.boards():
            zb = self.boards()
            half = round((self.width + self.widen) / 2, 3)
            add(shape("board"), self.vals(shape("board"), {}, look=-1, wide=2 * half, hang=.22), (X(self.rear + self.F.out * .3 + .012), 0, zb))
            if self.width + self.widen > 2.60:
                d = self.neck - .30 if self.N.length and not self.N.deck else self.front_d - .10
                add(shape("board"), self.vals(shape("board"), {}, look=1, wide=2 * half, hang=.22 if not self.N.length or self.N.deck else .17 if self.floor > .7 else .37), (X(d), 0, self.boards_front()))
        # the things
        for p in self.puts:
            v = self.vals(p.thing, p.own, side=p.side or 1, long=round(p.length, 3), wide=round(self.width, 3), hang=p.at[1])
            if p.many:
                for d in p.many:
                    add(p.thing, v, (X(d), 0, p.at[1]), kind="edge")
            else:
                add(p.thing, v, (X(p.at[0]), 0, p.at[1]), (1, p.side or 1), kind="thing")
        if self.widen and "own_wide" not in self.F.gives:
            for q in self.at.decks:
                if q.name in ("floor", "bed"):
                    n = max(1, int(round(q.length, 3) / 1.30))        # (a plank reaches half way to the next bracket)
                    for j in range(n):
                        add(shape("bracket"), self.vals(shape("bracket"), {}, long=round(self.widen / 2, 3)), (X(q.d0 + q.length * (j + .5) / n), 0, q.z), kind="edge")
        if self.B.make:
            add(self.B, self.body_v(), (X(self.body_d), 0, self.floor), node=self.F.rides or "body", kind="body")
        if self.load_at and not self.L.unseen:
            add(self.L, self.load_v(), (X(self.load_at[0]), 0, self.load_at[1]), node=self.B.takes_along or self.F.rides or "body", kind="load")
            ties = self.tied()
            if ties:
                add(shape("lashing"), self.vals(shape("lashing"), {}, ties=ties), (X(self.load_at[0]), 0, self.load_at[1]), kind="lashing")
        if self.F.rides:                                              # what hangs on the part that goes up and down
            low = self.F.sinks(self)
            out = [replace(p, node=self.F.rides, at=(p.at[0], p.at[1], round(p.at[2] - low, 4))) if p.node == "body" and p.kind in ("edge", "lamps", "thing", "shape") and p.module.id not in ("guard", "guard_wide", "flap", "head") or p.node == self.F.rides else p for p in out]
        return out

    def puts_front(self) -> bool:
        return any(p.field == "front_things" for p in self.puts)

    def rear_top(self) -> float:
        """Where the arms of the lamp bar end: under the last bed."""
        q = self.at.decks[-1] if self.at.decks else None
        z = q.z if q else self.floor
        old = min(1.05, z - .20) if z > .9 else z - .08
        return round(min(z - .05, max(old, self.hang(self.rear - .25) + .010)) if self.F.low else old, 3)

    def boards(self) -> float:
        """The middle of the red and white boards at the rear; 0 = it has none."""
        if self.permit and "yard" not in self.F.gives and (self.width + self.widen > 2.60 or self.pull or "boards" in self.F.gives):
            return round((self.at.decks[-1].z if self.at.decks else self.floor - .40) + .20, 3)
        return 0.0

    def boards_front(self) -> float:
        """… and at the front of a wide one."""
        if not self.boards() or self.width + self.widen <= 2.60:
            return 0.0
        if self.N.length and not self.N.deck:                         # beside the neck, above the bed
            return round(self.floor + .15 if self.floor > .7 else .85, 3)
        return round((self.neck_z or self.floor) + .20, 3)

    def hang(self, d) -> float:
        """What an axle at ``d`` hangs under: the lower edge of the beams there."""
        if self.F.low:
            return self.F.low(self.vals(self.F, self.own("frame", self.F)), d)
        q = self.deck_at(d)
        return min(1.02, (q.z if q else self.floor) - .12)

    def guarded(self, d) -> bool:
        """Has the wheel at ``d`` a mudguard? None fits between a tyre and a bed close over it: the bed keeps the dirt down then."""
        return self.one("guards") != "none" and self.A.guards and self.guard_top(d) > 2 * self.tyre.r + .012 + (LIFT if any(self.at.axles[k] == d for k in self.lifted if k < len(self.at.axles)) else 0)

    def guard_top(self, d) -> float:
        if self.A.id == "beside":                                     # (nothing is over it)
            return round(2 * self.tyre.r + .06, 3)
        q = self.deck_at(d)
        z = q.z if q else self.floor
        return round(min(1.16, z - .17) if "floor" in self.F.gives else min(2 * self.tyre.r + .06, z - (.075 if "locks" in self.F.gives else .015)), 3)     # (locks hang below their beam)

    def groups(self) -> list:
        """Axles that stand together: [(first, last)]."""
        out = []
        for d in self.at.axles:
            if out and d - out[-1][1] < 2.2:
                out[-1][1] = d
            else:
                out.append([d, d])
        return out

    def marks(self) -> list:
        """Side markers: [(d, height, where the arm begins or 0)], at most ``MARK_EVERY`` apart, the last within a metre of the rear."""
        a, b = (self.front_d + .45 if self.semi else self.front_d + .35), self.rear - .30
        if b - a < .8:
            return [(round((a + b) / 2, 3), *self.mark((a + b) / 2))]
        n = max(1, math.ceil((b - a) / (MARK_EVERY if b - a < 50 else 3.9) - 1e-6))        # (a very long one: 4 m, the most the rule allows; the app draws 72 lamps on a vehicle)
        ds = [a + (b - a) * k / n for k in range(n + 1)]
        if self.semi and self.S.make:                                 # (an arm would run into the legs)
            ds = [d + math.copysign(.22 - abs(d - self.legs_d), d - self.legs_d + 1e-9) if abs(d - self.legs_d) < .22 else d for d in ds]
        if self.F.marks:                                              # (an arm over a wheel without a mudguard: between two wheels, or before or behind them)
            free = [e for a, b in self.wheels for e in (a - .06, b + .06) if all(not x - .05 < e < y + .05 for x, y in self.wheels)]
            ds = [min(free, key=lambda e: abs(e - d)) if free and (self.F.marks(self, d) or (0, 0))[1] and not self.guarded(d) and any(a - .05 < d < b + .05 for a, b in self.wheels) else d for d in ds]
            if self.one("guards") == "each":                          # (a round mudguard ends .45 m before and behind its wheel's middle)
                for k, d in enumerate(ds):
                    e = min(self.at.axles, key=lambda q: abs(q - d))
                    if self.guarded(d) and .40 < abs(d - e) < self.tyre.r + .06:
                        ds[k] = e + math.copysign(.40, d - e)
        if "wheel_room" in self.A.gives:                              # (the wheels stand in openings of the body: none across them)
            r = self.tyre.r + .10
            for k, d in enumerate(ds):
                if any(abs(d - q) < r for q in self.at.axles):
                    ds[k] = min((q + z * r for q in self.at.axles for z in (-1, 1) if all(abs(q + z * r - o) > r - 1e-6 for o in self.at.axles)), key=lambda e: abs(e - d))
        return [(round(d, 3), *m) for d, m in ((d, self.mark(d)) for d in ds) if m]

    def mark(self, d) -> tuple:
        """(height, where its arm begins or 0, how wide over both)."""
        wide = self.width + self.widen
        if self.F.marks is None:
            q = self.deck_at(d)
            return round((q.z if q else self.floor) - .10, 3), 0.0, round(wide, 3)
        if self.F.marks(self, d) is None:                             # (nothing there to put one on: between two dollies)
            return ()
        z, arm = self.F.marks(self, d)
        if arm and any(a - .04 < d < b + .04 for a, b in self.wheels) and self.guarded(d):       # on the mudguard, over the wheel
            y, inner = self.track()
            w, t = self.tyre.w, self.tyre
            top, off = min(2 * t.r + .048, self.guard_top(d)), min(abs(d - e) for e in self.at.axles)
            if self.one("guards") == "each":                          # (a round one falls away before and behind the wheel's middle)
                top = min(top, t.r - .012 + math.sqrt(max(.04, (t.r + .060) ** 2 - off * off)))
            return round(top - .010, 3), 0.0, round(2 * (y + w / 2 + .012), 3)
        return round(z, 3), round(arm, 3), round(wide - (.11 if arm else 0), 3)


# --------------------------------------------------------------------------------------------- truck and trailer
def pin_limit(truck, t: Layout) -> str:
    """The same fifth-wheel check on the page and for two vehicles in the scene."""
    if t.semi and truck.fifth_x is not None and t.pin_now > truck.load + 1.0:
        return f"The trailer rests with {t.pin_now:.1f} t on the truck, which can carry {truck.load:.1f} t"
    return ""


def together(truck, t: Layout) -> list:
    """What does not go together between a truck (``truck_space.Layout``) and this trailer behind it: [(sentence, fields of the truck)]. Heights, the front's
    swing and the drawbar's gap are the truck's own check (``truck_space.Layout.trailer``)."""
    out = []
    if t.semi and truck.fifth_x is not None:
        r, w = truck.tyre[0], 1.25
        behind = [(truck.fifth_x - x + r, w) for x, *_ in truck.xs] + [(truck.fifth_x - truck.end, .45)]
        need = max(math.sqrt(max(0.0, a * a + b * b - t.S.y ** 2)) if a > 0 else 0.0 for a, b in behind)
        need = max(need, truck.fifth_x - truck.end + .08)             # (straight on: its lamps)
        if t.clear() < need - .03:
            out.append((f"In a bend the truck's rear end swings {m2(need)} behind the king pin; the trailer's legs or neck leave {m2(t.clear())}", ("trailer", "axles", "overhang", "wheelbase")))
        if why := pin_limit(truck, t):
            out.append((why, ("trailer", "axles", "load")))
        if t.load_at and t.load_at[0] < 0 and t.load_at[1] < truck.size().height:      # (task 0884l: a long tube went through the cab)
            reach = math.hypot(t.load_at[0], t.L.size(t.load_v())[1] / 2 - .02)
            if reach > truck.gap + .03:
                out.append((f"In a bend the load swings {m2(reach)} round the king pin; to the cab {m2(truck.gap)} are free", ("trailer", "wheelbase", "behind", "cab")))
    return out
