"""Where everything in and on a van goes, and what does not fit (task 0887a; no Blender).

``Layout(sp)`` works a van out from its choices: which length goes with which roof and build, the room inside between the wall behind the
seats, the side doors, the wheel boxes and the rear doors, the roof with what it may carry, the rear end, a body on a chassis, and what it
weighs. ``Layout.clashes`` = what does not go together, each one sentence. What gives way: ``modular.Frame.give_way``. Metres and tonnes.
"""
from __future__ import annotations

import math
from dataclasses import replace

from . import slots as SL, truck_space as TS, van_frame as F
from .kit import Axle
from .modular import Piece, Values, does, pack, plain_number, small, values
from .spec import Size
from .truck_space import Put, already, m2

BESIDE = .03                            # metres between two things inside
WALL = .02                              # … and to the wall behind the seats, and the doors
LEAN = .09                              # … and to rear doors that lean in towards the roof
HITCH = .40                             # the tow ball above the road (ISO 1103: 350 - 420 mm with a load)
GRILLE = (-.05, .34)                    # a van that does not say where its grille is has it here, from its bumper's middle: ahead, up
WHEEL_BOX = .24                         # how high the wheel boxes stand above the lowest load floor
OVER_EDGE = .15                         # what fills the roof may reach down over its rounded edge (a high roof of plastic)
PERSON = .075                           # tonnes: one in a seat
LIGHT = .010                            # tonnes: what weighs less does not count on the roof (beacons)


def kg(t: float) -> str:
    return f"{round(t * 1000 / 5) * 5} kg"


def full(x: float, unit: str = "m") -> str:
    """What something needs, rounded up: a sentence never says 0.80 m do not fit into 0.80 m."""
    return f"{math.ceil(x * 100 - 1e-4) / 100:.2f} {unit}"


def spare(x: float, unit: str = "m") -> str:
    """What there is, rounded down."""
    return f"{max(0.0, math.floor(x * 100 + 1e-4) / 100):.2f} {unit}"


def a(text: str) -> str:
    return f"{'an' if text[:1].lower() in 'aeiou' else 'a'} {small(text)}"


def unknown(f, v) -> str:
    """Why this value of a saved text cannot be used, without showing it: it is code."""
    if f.sort == "number":
        return f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}" + (f", not {v:g}" if isinstance(v, (int, float)) and abs(v) < 1e6 else "")
    if f.sort == "several" and isinstance(v, list) and any(isinstance(e, str) and f.option(e) is None or isinstance(e, list) and e and isinstance(e[0], str) and f.option(e[0]) is None for e in v):
        return f"{f.label}: something is chosen here that this version of the app does not have"
    if f.sort == "several" and isinstance(v, list) and len(v) > f.most:
        return f"{f.label}: at most {f.most}"
    return f"{f.label}: what is chosen here is not made" if f.sort == "one" else f"{f.label}: a size chosen here is not made"


class Layout(TS.Layout):
    """One van worked out. (From the truck's: how a choice, a list and a size are read, the smallest room of a thing.)"""
    def __init__(self, sp: dict):
        self.sp, self.clashes, self.puts, self.said = sp, [], [], {}
        fs = F.fields(sp)
        self.f = {f.id: f for f in fs}
        for f in fs:
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(unknown(f, v), f.id)
        self.cab = self.van = F.van_of(sp)                            # (``cab``: whose ``usual`` things the lists start with)
        self.body = F.body_of(sp) or NONE
        self.form = F.form_of(sp)
        self.crane, self.crane_v, self.crane_x, self.crane_z = F.crane_of(sp), None, 0.0, 0.0
        self.chassis = self.form in F.OPEN
        self.steps()
        self.seam = self.van.seam(self.shell_values())
        self.floor = round(self.seam.floor + self.floor_up + self.up, 4)      # above the road: the load floor, or a chassis' frame
        self.wheels()
        self.nose = self.seam.front                                    # (the lengths as sold count from there)
        self.parts = SL.Fits(self, self.van, self.shell_values(), F.SHELF)     # what stands in the van's slots
        self.seam = self.parts.seam(self.seam)
        if self.chassis:
            self.behind_cab()
        else:
            self.end = round(self.rear - self.parts.behind(), 4)
            self.inside()
        self.roof_things()
        self.ends()
        self.needs()
        self.rules()
        self.weigh()
        self.height()

    # ------------------------------------------------------------------ the steps as sold
    def steps(self) -> None:
        t = self.van
        s = self.step = next((q for q in t.steps if q.id == self.one("length")), t.steps[0])
        named = small(dict(F.FORMS)[self.form])
        if self.form not in s.forms:
            self.clash(f"The {m2(s.length)} long one is not made as {a(named)}" if self.form != "half" and self.form != "glazed" else f"The {m2(s.length)} long one is not made {named}", "length", "form")
        self.roof_id = self.one("roof") if not self.chassis else next(r for r, _l in F.ROOFS if r in t.roofs)
        self.roof = t.roofs[self.roof_id]
        if not self.chassis and self.roof_id not in s.roofs:
            self.clash(f"The {m2(s.length)} long van with a wheelbase of {m2(s.wheelbase)} is not made with {a(dict(F.ROOFS)[self.roof_id])}", "roof", "length")
        self.wb = s.wheelbase
        self.up = t.raised.get(self.one("drive"), 0.0)                 # the body stands higher, the axles do not
        self.floor_up = 0.0 if self.chassis else t.floors.get(self.one("drive"), 0.0)

    @property
    def rear(self) -> float:
        s = self.van.seam(self.shell_values(0.0))
        return round(s.front - (s.long or self.step.length), 4)

    def shell_values(self, rear=None):
        """What the type draws from. A chassis cab does not know its wheelbase: one mesh for every length."""
        t = self.van
        got = {"form": self.form, "wheelbase": 0.0, "rear": 0.0, "roof": self.roof_id, "high": self.roof.high, "floor_up": self.floor_up, "side_door": "none", "rear_doors": "none", "wall": "solid",
               "doors": self.one("doors") or "closed", "drive": self.one("drive"), "power": self.one("power"), "twin": self.one("drive") == "twin" and not self.chassis}
        if not self.chassis:
            got.update(wheelbase=self.wb, side_door=self.one("side_door"), rear_doors=self.one("rear_doors"), wall=self.one("wall"), rear=self.rear if rear is None else rear)
        return Values(t, {**{n: plain_number(x) for n, x in self.own("van", t).items()}, **got})

    # ------------------------------------------------------------------ wheels
    def wheels(self) -> None:
        t = self.van
        self.twin = self.one("drive") == "twin"
        self.tyre = t.twin if self.twin else t.tyre
        self.axle_z = round(self.tyre[0] * .978, 4)

    def facts(self, **more) -> dict:
        t = self.van
        r, w, rim = getattr(self, "tyre", t.tyre)
        got = {"@": (F.SHELF, self), "tyre_r": r, "tyre_w": w, "rim_r": rim, "rim": self.one("rim"), "form": self.form, "roof": self.roof_id, "side_door": self.one("side_door") or "none", "rear_doors": self.one("rear_doors") or "none",
               "drive": self.one("drive"), "power": self.one("power"), "wheelbase": self.wb, "load": self.num("load") or 0.0, "floor": 0.0, "rear_open": False}
        if hasattr(self, "axle_z"):
            s = self.seam
            got.update(axle_z=self.axle_z, front=s.front, van_width=s.width, cab_width=s.width, cab_back=s.back, bulkhead=s.back, floor_z=self.floor, frame_z=self.floor,
                       roof_z=round(self.roof.high + self.up, 4), cab_roof=round(self.roof.high + self.up, 4), roof_half=s.top[2], inside_high=self.high_inside(), door_from=s.side[0], door_to=s.side[1],
                       tail=s.tail, half=s.half, half_top=s.half_top, box_in=s.boxes[1 if self.twin else 0], box_high=round(WHEEL_BOX - self.floor_up, 4), arch=s.arch, panel=s.panel, roof_from=s.top[0], roof_to=s.top[1],
                       rear_glass=(*s.glass[:2], round(s.glass[2] + self.up, 4), round(s.glass[3] + self.up, 4)) if self.one("rear_doors") not in (None, "none", "doors") else (),
                       rear_free=tuple((a, b, round(c + self.up, 4), round(d + self.up, 4)) for a, b, c, d in s.free),
                       sill=round(max(0.0, s.back - WALL - s.side[0]), 4), second=tuple(s.second[1]) if s.second else (), beside=tuple(round(y - s.driver[1], 4) for y in s.beside) if s.driver else ())
            if s.driver and s.wheel:
                got.update(wheel_ahead=round(s.wheel[0] - s.driver[0], 3), wheel_above=round(s.wheel[2] - s.driver[2], 3), wheel_lean=s.wheel[3], wheel_radius=s.wheel[4])
        if hasattr(self, "end"):
            got["rear"] = self.end
        if self.chassis and hasattr(self, "body") and self.body is not NONE:
            length = getattr(self, "bed", 3.0)
            v = values(self.body, self.own("body", self.body), {"bed": length})
            deck = self.body.floor(Values(self.body, {**v._got, "length": length}))
            got.update(floor=deck.z if deck is not None else self.body.floor_at, rear_open=self.own("body", self.body).get("open") in ("rear", "all"))
        for n in ("bed", "wide", "gap"):
            if hasattr(self, n):
                got[n] = getattr(self, n)
        return {**got, **more}

    def high_inside(self) -> float:
        return round(self.roof.high - self.seam.floor - self.floor_up - self.seam.ceiling, 4)

    # ------------------------------------------------------------------ inside
    def room_at(self, z: float) -> float:
        """From the middle to the wall at this height above the floor: the walls lean in."""
        s = self.seam
        return s.half - self.lined + (s.half_top - s.half) * min(1.0, max(0.0, z / max(.1, self.high_inside())))

    def box(self) -> tuple:
        """The wheel boxes: from x, to x, from the middle to them."""
        a = self.seam.arch
        return -self.wb + a, -self.wb - a, self.seam.boxes[1 if self.twin else 0]

    lined = 0.0                             # what a lining takes from the room at each wall

    def lining(self) -> None:
        """What lies on the walls, the floor and the ceiling."""
        got, chosen = self.many("inside")
        taken: dict = {}
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            bad = next((taken[q] for q in t.slots if q in taken), None)
            if bad is not None:
                if chosen:
                    self.clash(already(t, bad), "inside", entry=("inside", k))
                continue
            taken.update({q: t for q in t.slots})
            self.lined = max(self.lined, t.thick(values(t, own, self.facts())))
            self.puts.append(Put(t, "inside", k, dict(own), (0.0, 0.0, self.floor)))

    def inside(self) -> None:
        self.lining()
        s, high = self.seam, round(self.high_inside() - self.lined, 4)
        a, b = round(s.back - WALL, 4), round(s.tail + WALL, 4)
        self.space = (a, b)
        doors = {"right": (False, True), "both": (True, True), "none": (False, False)}[self.one("side_door")]
        x0, x1 = min(a, s.side[0] + BESIDE), max(b, s.side[1] - BESIDE)
        self.walls = {}
        stands = self.beside_door(a, b, high)
        for name, sign, door in (("left", 1, doors[0]), ("right", -1, doors[1])):
            free = [q for q in ((a, x0), (x1, b)) if q[0] - q[1] > .10] if door else [(a, b)]
            if stands and name == "right" and self.one("crane_at") == "rear_door":
                free = [(p, max(q, stands[1] + BESIDE)) for p, q in free if p - max(q, stands[1] + BESIDE) > .10]
            self.walls[name] = self.along(name, sign, free, door, high)
        if stands:
            self.walls["right"].append((self.crane, stands[1], stands[1] - self.crane.room(self.crane_v), self.crane.across(self.crane_v), self.crane.high(self.crane_v)))
        self.on_floor(a, b, high)

    # ------------------------------------------------------------------ a crane
    def crane_facts(self, x, **more):
        """What a crane sees of the van it stands on, counted from its own front at ``x``."""
        place = self.one("crane_at")
        got = dict(crane_at=place.split("_")[0] if place not in ("behind_cab", "side_door") else {"side_door": "rear"}.get(place, place), corner="" if place == "behind_cab" else "left" if place.endswith("left") else "right",
                   wheels_at=(round(-x, 4), round(-self.wb - x, 4)), **more)
        return values(self.crane, self.own("crane", self.crane), self.facts(**got))

    def beside_door(self, a, b, high):
        """A small crane inside, on the right beside a door: None, or (its label, x of its front)."""
        if self.crane is None:
            return None
        s, place = self.seam, self.one("crane_at")
        opens = {"rear_door": ("rear", "work"), "side_door": ("slide", "work")}[place]
        v = self.crane_facts(0.0, frame_z=self.floor, inside_high=high, wide=round(2 * min(self.room_at(0), self.room_at(high)), 3), door=place, door_open="yes" if self.one("doors") in opens else "" if set(opens) & set(self.van.opens) else "never")
        room = self.crane.room(v)
        self.crane_v, self.crane_z = v, self.floor
        if place == "side_door":
            self.crane_x = round(s.side[1] + .03 + room, 4)
            if self.one("side_door") == "none":
                self.clash("This van has no sliding door for a crane to stand beside", "crane_at", "side_door", "crane")
                return None
        else:
            self.crane_x = round(b + LEAN + room, 4)
            free = self.box()[1] - b - LEAN
            if room > free + 1e-6 and self.room_at(0) - self.box()[2] > .05:
                self.clash(f"Between the wheel box and the rear doors {spare(free)} are free, this crane needs {full(room)}", "crane_at", "length", "crane")
        return self.crane.label, self.crane_x

    def crane_says(self) -> str:
        """What the crane does to the bed and the load, in one sentence; nothing without a crane."""
        if self.crane is None:
            return ""
        v, place = self.crane_v, self.one("crane_at")
        room, w, left = self.crane.room(v), kg(self.crane.tonnes(v)), spare(self.most - self.empty, "t")
        if place == "behind_cab":
            bed = f"the bed is {m2(self.bed)} and " if self.body is not NONE else ""
            return f"The crane takes {full(room)} {'of the bed' if bed else 'behind the cab'} and {w} of the load: {bed}{left} are left to carry"
        return f"The crane stands on {full(room)} by {full(self.crane.across(v))} of the {'floor' if place in F.INDOORS else 'bed'} and takes {w} of the load: {left} are left to carry"

    def along(self, name, sign, free, door, high) -> list:
        """The things along one wall: [(thing, from x, to x, how far in, how high)]."""
        got, chosen = self.many(name)
        facts, items, count = self.facts(side=sign, length=0.0), [], {}
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            v = values(t, own, facts)
            count[i] = count.get(i, 0) + 1
            if count[i] > t.most:
                self.clash(f"{t.label}: at most {t.most} on a wall" if t.most > 1 else f"{t.label}: one on each wall is enough", name, entry=(name, k))
            elif t.high(v) > high + 1e-6:
                self.too_high(t, v, high, name, k, chosen)
            else:
                items.append([k, t, dict(own), self.least(t, own, facts)])
        shelves = free
        if any(not t.over for _k, t, _o, _r in items):                 # what does not stand over a wheel box makes all of them keep clear
            c, d, _y = self.box()
            shelves = [q for x, y in free for q in ((x, max(y, c)), (min(x, d), y)) if q[0] - q[1] > .10]
        at = self.packed(name, items, shelves, chosen, "beside the sliding door" if door else "along this wall", ("side_door",) if door else ())
        self.grow(items, shelves, facts)
        at = pack([r for *_x, r in items], shelves, BESIDE)[0] or at
        out = []
        for (k, t, own, r), x in zip(items, at):
            v = values(t, own, facts)
            y = min(self.room_at(0), self.room_at(t.high(v)))
            deep = self.seam.half - y + t.deep(v)
            meets = next((o for other in self.walls.values() for o, p, q, far, _h in other if q < x - 1e-6 and x - r < p - 1e-6 and far + deep > 2 * self.seam.half - BESIDE), None)
            if meets is not None:                                      # what stands at the other wall reaches as far
                if chosen:
                    self.clash(f"{t.label}: {small(meets.label)} on the other wall is in the way", name, "length", entry=(name, k))
                continue
            self.puts.append(Put(t, name, k, own, (round(x, 4), round(sign * y, 4), self.floor), sign, r))
            out.append((t, x, x - r, deep, t.high(v)))
        return out

    def too_high(self, t, v, high, name, k, chosen) -> None:
        if chosen:
            self.clash(f"{does(t.label, 'is', 'are')} {full(t.high(v))} high; under this roof {spare(high)} are free inside", name, "roof", "length", entry=(name, k))

    def packed(self, name, items, free, chosen, where, more=()) -> list:
        """A place for each; what is usual and finds none is left out, what was chosen says so."""
        while True:
            at, bad, room = pack([r for *_x, r in items], free, BESIDE)
            if at is not None or not items:
                return at or []
            k, t, own, r = items.pop(bad)
            if chosen:
                self.clash(f"{does(t.label, 'needs', 'need')} {full(r)}; {where} {spare(room)} are free{'' if name == 'floor' else ' on the ' + name}", name, *more, "length", entry=(name, k))

    def grow(self, items, free, facts) -> None:
        """What may be larger grows into the room left."""
        for it in items:
            t, own = it[1], it[2]
            f = next((f for f in t.fields if f.id == t.grow), None)
            if f is None or own.get(f.id) is not None:
                continue
            was = it[2], it[3]
            for q in range(int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step)), -1, -1):
                it[2] = {**own, f.id: round(f.lo + q * f.step, 4)}
                it[3] = t.room(values(t, it[2], facts))
                if pack([r for *_x, r in items], free, BESIDE)[0] is not None:
                    break
            else:
                it[2], it[3] = was

    def on_floor(self, a, b, high) -> None:
        got, chosen = self.many("floor")
        facts, count, x = self.facts(length=0.0), {}, a
        c, d, box = self.box()

        def least(k):                                                  # what the things from number k on need at least
            return sum(BESIDE + F.module("thing", i).room(values(F.module("thing", i), o, facts)) for i, o in got[k:])

        def strip(x0, x1, h, above=False):
            """What is free across between what stands there: (from y, to y)."""
            y = min(self.room_at(0), self.room_at(h))
            side = {}
            for name in ("left", "right"):
                near = [deep for _t, p, q, deep, _h in self.walls[name] if q < x0 - 1e-6 and x1 < p - 1e-6]
                side[name] = min([y] + [self.seam.half - n - BESIDE for n in near])
            if x1 < c - 1e-6 and d < x0 - 1e-6 and not above:
                side = {n: min(s, box - .01) for n, s in side.items()}
            return -side["right"], side["left"]
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            g = next((f for f in t.fields if f.id == t.grow), None)
            if g is not None and own.get(g.id) is None:                # as many as there is room for
                most = t.likes(values(t, own, facts)) if callable(t.likes) else t.likes
                for q in range(int(round((min(most or g.hi, g.hi) - g.lo) / g.step)), -1, -1):
                    more = {**own, g.id: round(g.lo + q * g.step, 4)}
                    if x - t.room(values(t, more, facts)) - least(k + 1) >= b - 1e-6 or q == 0:
                        own = more
                        break
            v = values(t, own, facts)
            count[i] = count.get(i, 0) + 1
            room, wide = t.room(v), t.wide(v)
            if count[i] > t.most:
                self.clash(f"{t.label}: at most {t.most} in a van" if t.most > 1 else f"{t.label}: one is enough", "floor", entry=("floor", k))
                continue
            if t.high(v) > high + 1e-6:
                self.too_high(t, v, high, "floor", k, chosen)
                continue
            hit, best, at = None, 0.0, x
            if t.mount == "rear":                                      # it stands at the rear doors
                at = round(b + room, 4)
            while at - room >= b - 1e-6 and (t.mount != "rear" or at <= x + 1e-6):                               # the first place that is wide enough, from the seats back
                y0, y1 = strip(at, at - room, t.high(v), t.above)
                best = max(best, y1 - y0)
                if y1 - y0 >= wide - 1e-6:
                    hit = at, min(max(0.0, y0 + wide / 2), y1 - wide / 2)
                    break
                at = round(at - .05, 4)
            if hit is None:
                if chosen:
                    if best <= 0:
                        self.clash(f"{does(t.label, 'needs', 'need')} {full(room)}; on the floor {spare(x - b)} are left", "floor", "length", entry=("floor", k))
                    else:
                        self.clash(f"{does(t.label, 'is', 'are')} {full(wide)} wide; on the floor {spare(best)} are free across", "floor", "right", "left", "drive", "length", "roof", "form", entry=("floor", k))
                continue
            self.puts.append(Put(t, "floor", k, dict(own), (round(hit[0], 4), round(hit[1], 4), self.floor), 1, room))
            if t.mount == "rear":
                b = round(b + room + BESIDE, 4)
            else:
                x = hit[0] - room - BESIDE

    # ------------------------------------------------------------------ on the roof
    def roof_things(self) -> None:
        self.top = max(self.roof.high, self.parts.top()) + self.up
        self.on_top = 0.0
        got, chosen = self.many("on_roof")
        r0, r1, half = self.seam.top
        taken, carrier = [], None

        def turn(k):                                                   # what fills the roof takes what the others leave, then what lies on it
            t = F.module("thing", got[k][0])
            return 2 if t.on else int(t.fills)
        for k in sorted(range(len(got)), key=turn):
            t, own = F.module("thing", got[k][0]), dict(got[k][1])
            z, x0, x1 = self.roof.high + self.up - self.seam.dip, r0, r1
            if t.fills:
                x0, x1 = self.left_free([r for _t, _on, qs in taken for r in qs], r0, r1)
            elif t.on:
                carrier = next((p for p in self.puts if p.field == "on_roof" and t.on in p.thing.gives), None)
                if carrier is None:
                    if chosen:
                        self.clash(next((w for g, w in t.needs if g == t.on), f"{does(t.label, 'needs', 'need')} a roof rack"), "on_roof", entry=("on_roof", k))
                    continue
                z += carrier.thing.high(values(carrier.thing, carrier.own, self.facts(length=carrier.length)))
                x0, x1 = carrier.at[0] + carrier.length / 2, carrier.at[0] - carrier.length / 2
            long = round(x0 - x1, 3)
            v = values(t, own, self.facts(length=long))
            at = {"front": x0, "middle": (x0 + x1) / 2, "rear": x1}[t.mount]
            rects = [(p + at, q + at, y0, y1) for y0, y1, p, q in t.area(v)]
            most = half + (OVER_EDGE if t.fills else 0.0)
            out = t.fills and long < 1.0 or any(p < x1 - 1e-3 or q > x0 + 1e-3 or -c > most + 1e-6 or d > most + 1e-6 for p, q, c, d in rects)
            hits = [o for o, on, qs in taken if bool(on) == bool(t.on) and any(r[0] < e[1] - 1e-3 and e[0] < r[1] - 1e-3 and r[2] < e[3] - 1e-6 and e[2] < r[3] - 1e-6 for e in qs for r in rects)]
            if out or hits:
                if chosen and out:
                    self.clash(f"{t.label}: on {'the rack' if t.on else 'this roof'} {spare(long)} by {spare(2 * half)} are free, that is not enough", "on_roof", "length", entry=("on_roof", k))
                for o in hits if chosen and not out else ():
                    self.clash(already(t, o), "on_roof", entry=("on_roof", k))
                continue
            taken.append((t, t.on, rects))
            w = t.tonnes(v)
            self.on_top += w if w > LIGHT else 0.0
            self.puts.append(Put(t, "on_roof", k, own, (round(at, 4), 0.0, round(z, 4)), 1, long if t.fills else 0.0))
            self.top = max(self.top, z + t.high(v))
        if self.on_top > self.roof.load + 1e-6:
            self.clash(f"On {a(dict(F.ROOFS)[self.roof_id])} this van may carry {kg(self.roof.load) if self.roof.load else 'nothing'}, this weighs {kg(self.on_top)}", "on_roof", "roof")

    @staticmethod
    def left_free(rects, r0, r1) -> tuple:
        """The longest stretch of the roof nothing stands on: from x, to x."""
        cuts, best, at = sorted(((q, p) for p, q, _c, _d in rects), reverse=True), (r0, r0), r0
        for q, p in [*cuts, (r1, r1)]:
            if at - q > best[0] - best[1]:
                best = at, q
            at = min(at, p)
        return best

    # ------------------------------------------------------------------ behind the cab
    def behind_cab(self) -> None:
        t, s, b = self.van, self.seam, self.body
        x0, place = round(s.back - TS.GAP, 4), self.one("crane_at") if self.crane else ""
        if place == "behind_cab":
            self.crane_x, self.crane_z = round(s.back - .03, 4), self.floor
            x0 = round(self.crane_x - self.crane.room(self.crane_facts(self.crane_x)) - BESIDE, 4)
        self.body_front = x0
        self.gap, self.space, self.walls = TS.GAP, (0.0, 0.0), {"left": [], "right": []}
        lo, hi = -self.wb - t.behind[0], -self.wb - t.behind[1] * self.wb     # where a body may end
        if b is NONE:
            self.bed, self.end = 0.0, round(self.nose - (s.long or self.step.bare or self.step.length), 4)
            self.on_bed(place)
            return
        l0, l1, step, usual = b.length
        L = self.num("body_length")
        if L is None:
            top = l0 + math.floor((min(l1, x0 - hi) - l0) / step + 1e-6) * step
            low = l0 + math.ceil((max(l0, x0 - lo) - l0) / step - 1e-6) * step
            L = max(l0, min(max(s.bed or usual, low), top))
        self.bed, self.end = round(L, 4), round(x0 - L, 4)
        if not hi - 1e-6 <= self.end <= lo + 1e-6:
            self.clash(f"{a(b.label).capitalize()} of {m2(L)} ends {m2(abs(-self.wb - self.end))} {'behind' if self.end < -self.wb else 'before'} the rear axle; at a wheelbase of {m2(self.wb)} it is "
                       f"from {m2(t.behind[0])} to {m2(t.behind[1] * self.wb)} behind it", "body_length", "length", "body")
        self.said["body_length"] = self.bed
        self.on_bed(place)

    def on_bed(self, place) -> None:
        """The crane worked out with the bed: behind the cab on the frame, or on a corner of the bed."""
        if self.crane is None:
            return
        more = dict(wide=self.body.width(self.body_values()) if self.body is not NONE else 2.05, bed=self.bed, bed_floor=self.body.floor_at)
        if place != "behind_cab":
            if "floor" not in self.body.gives or "open" not in self.body.gives:
                self.clash("On a corner a crane needs a flat bed to stand on", "crane_at", "body", "crane")
            more["frame_z"] = self.crane_z = round(self.floor + self.body.floor_at, 4)
            room = self.crane.room(self.crane_facts(0.0, **more))
            self.crane_x = round(self.end + .07 + room if place.startswith("rear") else self.body_front - .08, 4)
        self.crane_v = self.crane_facts(self.crane_x, to_rear=round(self.end - self.crane_x, 4), to_board=round(self.body_front - .06 - self.crane_x, 4), **more)

    # ------------------------------------------------------------------ at the rear, the front, along the sides
    def ends(self) -> None:
        for name in ("in_front", "at_rear", "at_front", "outside"):
            got, chosen = self.many(name)
            taken: dict = dict(self.parts.held)
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                bad = list({taken[q].id: taken[q] for q in t.slots if q in taken}.values())
                M = self.seam.mounts.get(t.mount) if name == "at_front" else self.seat(t.mount) if name == "in_front" else None
                if name == "at_front" and M is None and t.mount == "grille" and "bumper" in self.seam.mounts:
                    B = self.seam.mounts["bumper"]
                    M = F.Mount((B.at[0] + GRILLE[0], B.at[1], B.at[2] + GRILLE[1]), B.look, B.half, B.deep)
                if bad or name in ("at_front", "in_front") and M is None:
                    for why in ([already(t, o) for o in bad] or [f"This van has no place for this: {small(t.label)}"]) if chosen else ():
                        self.clash(why, name, *(f.slot.id for f in self.parts), entry=(name, k))
                    continue
                taken.update({q: t for q in t.slots})
                at = {"at_rear": (self.end, 0.0, 0.0), "outside": (0.0, 0.0, 0.0)}.get(name) or (M.at[0], M.at[1], round(M.at[2] + self.up, 4))
                self.puts.append(Put(t, name, k, dict(own), at))

    def seat(self, mount):
        """Where someone sits: the driver, or the second row of a crew cab."""
        s = self.seam
        if mount == "second":
            return F.Mount((s.second[0], 0.0, s.second[2])) if s.second else None
        return F.Mount(tuple(s.driver)) if s.driver and s.wheel else None

    # ------------------------------------------------------------------ what must be there
    def needs(self) -> None:
        side, rear = self.one("side_door"), self.one("rear_doors")
        self.tags = {self.form, "chassis_form" if self.chassis else "van", self.one("drive"), self.one("power"), "roof_" + self.roof_id, *self.van.gives, *self.parts.gives(), *self.body.gives, *(self.crane.gives if self.crane else ()),
                     *(g for p in self.puts for g in p.thing.gives)}
        if self.chassis and self.body is NONE:
            self.tags.add("bare")
        if not self.chassis:
            self.tags |= {"side_right"} if side in ("right", "both") else set()
            self.tags |= {"side_left"} if side == "both" else set()
            self.tags |= {"no_side"} if side == "none" else set()
            self.tags |= {"windows"} if self.form in ("crew", "half", "glazed") else set()
            self.tags |= {"rear_glass"} if rear != "doors" else set()
            self.tags |= {"wall"} if self.one("wall") != "none" else set()
            self.tags |= {"tailgate"} if rear == "gate" else {"two_doors"}
            self.tags |= {"open_rear"} if self.one("doors") in ("rear", "work") else set()
            self.tags |= {"open_side"} if self.one("doors") in ("slide", "work") else set()
        for m, own, e in [(self.van, ("form",), None), *self.parts.needs(), (self.body, ("body",), None), *([(self.crane, ("crane", "crane_at"), None)] if self.crane else ()), *((p.thing, (p.field,), (p.field, p.number)) for p in list(self.puts))]:
            for tag, why in m.needs:
                if (tag[1:] in self.tags) if tag.startswith("-") else tag not in self.tags:
                    if e is not None and not self.many(e[0])[1]:
                        self.puts = [q for q in self.puts if (q.field, q.number) != e]       # the usual ones just stay away
                        break
                    self.clash(why, *own, "wall", "rear_doors", "side_door", "drive", "power", "roof", "body", "form", entry=e)

        if self.crane:
            for why, own in self.crane.wrong(self.crane_v):
                self.clash(why, *(o if o in ("crane_at", "body_length", "length", "doors") else "crane_" + o for o in own))

    def rules(self) -> None:
        now = {n: self.one(n) for n in ("form", "length", "roof", "side_door", "rear_doors", "wall", "drive", "power", "body") if n in self.f}
        now.update({n: self.one(n) for n in ("van_" + f.id for f in self.van.fields if f.sort == "one") if n in self.f})
        for r in self.van.rules:
            if r.broken(now):
                self.clash(r.why, *r.a, *r.b)
        for text, fields in self.body.check(self.body_values(), self) if self.body is not NONE else ():
            self.clash(text, *fields)
        door = self.one("doors")
        if door in ("slide", "work") and (self.chassis or now["side_door"] == "none"):
            self.clash("This van has no sliding door to open", "doors", "side_door")
        if door in ("rear", "work") and self.chassis:
            self.clash("A chassis cab has no rear doors to open", "doors", "form")

    # ------------------------------------------------------------------ what it weighs, how high it is
    def weigh(self) -> None:
        t, drive = self.van, self.one("drive")
        g = t.gross
        self.most = g.get("battery") if self.one("power") == "battery" and "battery" in g else g.get(drive, 3.5)
        own = t.kerb + .15 * ((self.step.bare or self.step.length) - t.steps[0].length) + (.15 if self.twin else .12 if drive == "four" else 0) + (t.battery if self.one("power") == "battery" else 0)
        own += -.35 if self.chassis else .10 * (self.roof.high - min(r.high for r in t.roofs.values())) / .25
        if t.id == "large" and self.form == "chassis" and drive == "front" and self.wb == 3.64 and self.one("power") == "engine":
            own = 1.764 + .075  # medium chassis including driver, before the conversion (1042b REF)
        own += self.body.tonnes(self.body_values()) if self.body is not NONE else 0
        own += self.crane.tonnes(self.crane_v) if self.crane else 0
        own += sum(p.thing.tonnes(values(p.thing, p.own, self.facts(side=p.side, length=p.length))) for p in self.puts) + sum(w for w, _x in self.parts.tonnes())
        self.empty = round(own, 3)
        room, load = self.most - own, self.num("load")
        least = self.body.least(self.body_values()) if self.body is not NONE else 0.0
        way = ("drive", "power", "load", "crane", "crane_size", "body", "at_rear", "on_roof", "floor", "left", "right", "length")
        if load is None:
            load = max(0.0, math.floor(room / .05 + 1e-6) * .05)
            if room < least - 1e-6:
                self.clash(f"Empty it weighs {own:.2f} t and may weigh {self.most:g} t: {spare(room, "t")} are left, {a(self.body.label)} needs {full(least, "t")}", *way)
            elif room < 0:
                self.clash(f"Empty it weighs {own:.2f} t already and may weigh {self.most:g} t", *way)
        elif load > room + .01:
            self.clash(f"With {load:g} t in it the van weighs {full(own + load, "t")}; it may weigh {self.most:g} t", *way)
        n = self.seats
        if n * PERSON > room + 1e-6 and load is not None and any(p.thing.people(values(p.thing, p.own, self.facts(length=p.length))) > 3 for p in self.puts):
            self.clash(f"{n} people weigh {full(n * PERSON, "t")}, and empty it weighs {own:.2f} t; it may weigh {self.most:g} t", *way)
        self.load = self.said["load"] = round(load, 2)

    def height(self) -> None:
        if self.body is not NONE:
            self.top = max(self.top, self.floor + self.body.high(self.body_values()))
        if self.crane and self.chassis:
            self.top = max(self.top, self.crane_z + self.crane.high(self.crane_v))
        most = self.num("under")
        if most is not None and self.top > most + 1e-6:
            self.clash(f"It is {full(self.top)} high and must fit under {m2(most)}", "on_roof", "roof", "crane", "crane_size", "crane_pose", "body_height", "body", "drive", "length")

    # ------------------------------------------------------------------ answers
    @property
    def seats(self) -> int:
        """Everyone who can sit in it, the driver too."""
        more = {"crew": 3, "chassis_crew": 4}.get(self.form, 0)
        return self.van.seats + more + sum(int(p.thing.people(values(p.thing, p.own, self.facts(length=p.length)))) for p in self.puts)

    def inside_size(self) -> tuple:
        """(length, width, height) of the load space; (0, 0, 0) on a chassis."""
        a, b = self.space
        return (round(a - b, 3), round(2 * self.seam.half, 3), self.high_inside()) if not self.chassis else (0.0, 0.0, 0.0)

    def waist(self) -> float:
        return self.van.waist(self.shell_values()) + self.up

    def coupling(self) -> dict:
        p = next((p for p in self.puts if "ball" in p.thing.gives), None)
        own = {n: (x, y, round(z + self.up, 4)) for n, (x, y, z) in self.parts.couplings().items()}
        return own if p is None else {**own, "ball": (round(self.end - p.thing.room(values(p.thing, p.own, self.facts())) + .03, 4), 0.0, HITCH)}

    def body_values(self):
        got = values(self.body, self.own("body", self.body), self.facts(wide=self.seam.width))._got
        return Values(self.body, {**got, "length": self.bed})

    def size(self) -> Size:
        rear, front, wide = min(self.end, self.seam.front - self.seam.long) if self.seam.long else self.end, self.seam.front, self.seam.width
        for p in self.puts:
            out = p.thing.room(values(p.thing, p.own, self.facts())) if p.field in ("at_rear", "at_front") else 0.0
            if p.field == "at_front":
                for y0, y1, *_ in p.thing.area(values(p.thing, p.own, self.facts())):
                    wide = max(wide, -2 * y0, 2 * y1)
            rear, front = min(rear, self.end - out) if p.field == "at_rear" else rear, max(front, self.seam.front + out) if p.field == "at_front" else front
        if self.body is not NONE:
            v = self.body_values()
            wide, rear = max(wide, self.body.width(v)), min(rear, self.end - self.body.reach(v))
        return Size(round(rear, 4), round(front, 4), round(wide, 4), round(self.top, 4), self.body.conditioned, self.standing)

    @property
    def standing(self) -> bool:
        """Drawn at work (tipped, legs down): not a van on the road."""
        return self.body is not NONE and bool(self.body.standing(self.body_values()))

    def load_floor(self):
        """Where a load stands on its body (``truck_frame.Floor``; the front axle x = 0, the road z = 0); None = it has no floor for one."""
        f = self.body.floor(self.body_values()) if self.body is not NONE else None
        if f is None:
            return None
        x, z = self.body_front, self.floor
        return replace(f, z=round(f.z + z, 4), front=round(f.front + x, 4), rear=round(f.rear + x, 4), strong=tuple((round(p + x, 4), q) for p, q in f.strong),
                       lash=tuple((round(p + x, 4), q, round(c + z, 4)) for p, q, c in f.lash))

    def road(self) -> list:
        """What on this van may not be used, or not be fitted, on the public road: one sentence each. Nothing is refused for it."""
        on = [(p.thing, values(p.thing, p.own, self.facts(side=p.side, length=p.length))) for p in self.puts if isinstance(p.thing, F.Thing)]
        out, n = [t.road(v) for t, v in on], sum(t.beams(v) for t, v in on)
        if n not in (0, 2):                                           # (UN R48 6.1.2, read in the EU's text of 2019)
            out.insert(0, f"With these lamps the van has {n + 2} main beams; the road allows two or four (UN R48 6.1). The added ones stay off there")
        return list(dict.fromkeys(q for q in out if q))

    def places(self) -> list:
        """What stands in it and on it, for whoever asks: [(id, field, from x, to x, from y, to y, from z, to z)], z above the road."""
        out = []
        for p in self.puts:
            t, v = p.thing, values(p.thing, p.own, self.facts(side=p.side, length=p.length))
            x, y, z = p.at
            if p.field in ("left", "right"):
                out.append((t.id, p.field, x, x - p.length, *sorted((y, y - p.side * t.deep(v))), z, z + t.high(v)))
            elif p.field == "floor":
                out.append((t.id, p.field, x, x - p.length, y - t.wide(v) / 2, y + t.wide(v) / 2, z, z + t.high(v)))
            elif p.field == "on_roof":
                out += [(t.id, p.field, x + x1, x + x0, y0, y1, z, z + t.high(v)) for y0, y1, x0, x1 in t.area(v)]
        return out

    def axle_list(self) -> list:
        """As ``kit.Axle``: what the rig, the dirt and the far shape need."""
        out = []
        for k, x in enumerate((0.0, -self.wb)):
            w, y, two = self.wheel_at(k)
            n = ("wheel_fl", "wheel_fr") if k == 0 else ("wheel_rl", "wheel_rr")
            drive = self.one("drive")
            out.append(Axle(x, y - (w / 2 + .015 if two else 0), self.tyre[0], 2 * w + .03 if two else w, {"L": n[0], "R": n[1]}, steered=k == 0,
                            driven=drive == "four" or (drive == "front") == (k == 0), twin=two))
        return out

    def wheel_at(self, k: int) -> tuple:
        """(width of one tyre, the middle of the outer one, twin) of an axle."""
        t, w = self.van, self.tyre[1]
        if t.id == "large" and self.form == "chassis" and self.one("drive") == "front":
            return w, (.8865, .892)[k], False
        return w, round(t.track[k] + (t.tyre[1] - w) / 2, 4), bool(k and self.twin)

    def pieces(self) -> list:
        """The shapes and their places: the van first, its body and what stands on it last."""
        P, t = Piece, self.van
        out = self.parts.pieces(P(t, self.shell_values(), (0.0, 0.0, self.up), kind="cab"))
        shape = {m.id: m for m in F.modules("shape")}
        for k, a in enumerate(self.axle_list()):
            w, y, two = self.wheel_at(k)
            f = self.facts(driven=a.driven, steered=k == 0, twin=two, track=round(abs(a.y), 4), frame_z=self.floor if self.chassis else 0.0)
            # The classic has its own torsion tubes and swing axles. The front-drive
            # chassis cab already carries its own knuckles and MacPherson struts.
            if t.id != "classic" and not (k == 0 and t.id == "large" and self.form == "chassis" and self.one("drive") == "front"):
                out.append(P(shape["axle"], values(shape["axle"], {}, f), (a.x, 0.0, 0.0), kind="axle"))
            v = values(shape["wheel"], {}, f)
            out.append(P(shape["wheel"], v, (a.x, y, self.axle_z), node=a.wheels["L"], kind="wheel"))
            out.append(P(shape["wheel"], v, (a.x, -y, self.axle_z), (-1, -1), node=a.wheels["R"], kind="wheel"))
        below = {"battery": "battery", "engine": "exhaust"}.get(self.one("power"))             # (an engine at the rear is the type's own)
        if below:
            out.append(P(shape[below], values(shape[below], {}, self.facts()), (0.0, 0.0, self.up), kind="under"))
        if self.chassis and not (self.form == "platform" and self.body is not NONE) and "own_frame" not in t.gives:       # (a low body carries itself)
            r = shape["rails"]
            rail = values(r, {}, self.facts(length=round(self.seam.back - self.end, 4), tyre_r=self.tyre[0]))
            if self.body.id == "tipper" and self.one("body_ways") == "rear":
                from .van_bodies.hoist import centres
                heel, _, _ = centres(self.bed, 0.)
                rail = Values(r, {**rail._got, "press": round(self.body_front - self.seam.back - heel[0], 4)})
            out.append(P(r, rail, (self.seam.back, 0.0, self.floor), kind="under"))
        if self.body is not NONE:
            out.append(P(self.body, self.body_values(), (self.body_front, 0.0, self.floor), kind="body"))
        if self.crane:
            out.append(P(self.crane, self.crane_v, (self.crane_x, 0.0, self.crane_z), kind="crane"))
        for p in self.puts:
            out.append(P(p.thing, values(p.thing, p.own, self.facts(length=round(p.length, 3), side=p.side)), p.at, (1, p.side), kind=p.thing.kind))
        return out


NONE = F.Body("none", "None")
