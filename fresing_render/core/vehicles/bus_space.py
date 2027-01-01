"""Where everything on and in a bus goes, and what does not fit (task 0888a; no Blender).

``Layout(sp)`` works a bus out from its choices: its bodies (one, or two and three with a bellows between), the doors, the sides filled with bays
between doors and wheel arches, the roof and what stands on it, the rows of seats, what it weighs, and what the law says. ``Layout.clashes`` =
what does not go together, each one sentence. What gives way: ``modular.Frame.give_way``. Metres and tonnes.

The law (read on 25 Dec 2026 for ``tasks/0888/REF-buses.md``, part 1): Directive 96/53/EC, Annex I – 1.1 lengths, 1.4a what hangs at the rear counts,
2.3 and 2.4 weights. New electric buses in the Netherlands are registered above its weights (same place); the directive's are used here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import NamedTuple
from itertools import product

from . import bus_frame as F, bus_open as O, spec as SP, truck_space as TS
from .kit import Axle, Door
from .modular import Piece, pack, small, values
from .bus_inside._fill import fill, style_of
from .bus_inside.things import BENCH as CORNER
from .spec import Size, entry
from .truck_space import already, m2

TWO, MORE, BENDS = 13.50, 15.00, 18.75  # metres: two axles, more than two, articulated or with a trailer
HIGH, HIGH_LEFT = 4.00, 4.40            # metres; where traffic drives on the left there are buses of 4.2 to 4.3 m (REF-buses.md); 4.40 is our own limit
WEIGHT = {2: 19.5, 3: 26.0, "bends": 28.0}      # tonnes by the axles
BELLOWS = 1.45                          # metres between two bodies (an estimate: 1.3 to 1.6; part 3)
SECTION = 1.5                           # metres of a section of roof and floor, about
BESIDE = .06                            # metres between two things on the roof
POST = .002                             # what is shorter than this is no gap
POST_FILL = .35                         # … in a band that is filled
CAB = 1.60                              # metres the driver's place takes from where the sides begin
BELT_HIGH = 1.95                        # panels that reach this high are a coach's: smooth, luggage flaps under them (``bus_parts/high.py``)
STAIR = 1.9                             # metres of a staircase between two decks
FEET = .30                              # metres of floor before a bench that stands on the box over a wheel
ON_BOX = .36                            # a bench's lower edge above the platform of its row
HITCH = .40                             # the tow ball above the road (ISO 1103: 350 – 420 mm with a load)


def full(x: float, unit: str = "m") -> str:
    """What something needs, rounded up: a sentence never says 0.80 m do not fit into 0.80 m."""
    return f"{math.ceil(x * 100 - 1e-4) / 100:.2f} {unit}"


def spare(x: float, unit: str = "m") -> str:
    """What there is, rounded down."""
    return f"{max(0.0, math.floor(x * 100 + 1e-4) / 100):.2f} {unit}"


def does(label: str, one: str, several: str) -> str:
    """"Batteries need", "Ski box needs"."""
    head = label.split(" for ")[0].split(" of ")[0].split(" with ")[0].split(" on ")[0]
    return f"{label} {several if head.endswith('s') and not head.endswith('ss') else one}"


def bays(room: float, widths: tuple) -> tuple:
    """The bays that fill a stretch – as few as leave the least over, the usual width first – and what is left: a post."""
    best = None
    top = int(room / widths[0] + 1e-6)
    for n in range(top, max(-1, top - 2), -1):
        for more in product(range(3), repeat=len(widths) - 1):
            left = room - n * widths[0] - sum(k * w for k, w in zip(more, widths[1:]))
            if left < -1e-6:
                continue
            cost = (round(left, 3) + .12 * sum(more), sum(more), -n)
            if best is None or cost < best[0]:
                best = cost, [widths[0]] * n + [w for k, w in zip(more, widths[1:]) for _ in range(k)], max(0.0, left)
    return (best[1], best[2]) if best else ([], max(0.0, room))


def tiles(room: float, band) -> tuple:
    """The bays of one stretch of a band and what is left over."""
    if not band.fill:
        return bays(room, band.widths)
    w = band.widths[0]
    n = max(1, round(room / w))
    return [w] * (n - 1) + [round(room - (n - 1) * w, 4)], 0.0


def at_arches(free: list, axles, arch: float) -> list:
    """The stretches of glass of a coach, cut where a wheel arch ends: (from, to) from front to rear."""
    cut = [x for n, a in enumerate(axles) for x in ((a + arch, a - arch) if n else (a - arch,))]
    out = []
    for x0, x1 in free:
        for x in cut:
            if x0 - POST_FILL > x > x1 + POST_FILL:
                out.append((x0, round(x, 4)))
                x0 = round(x, 4)
        out.append((x0, x1))
    return out


def under(x0: float, x1: float, joints, want: float) -> list:
    """The panels of one stretch below the glass: their joints lie under joints of the windows, as near to ``want`` metres long as that allows."""
    can = sorted((j for j in joints if x1 + POST_FILL < j < x0 - POST_FILL), reverse=True)
    best = None
    for k in range(2 ** min(len(can), 10)):
        cut = [x0, *(j for i, j in enumerate(can) if k >> i & 1), x1]
        long = [a - b for a, b in zip(cut, cut[1:])]
        if min(long) < POST_FILL and len(long) > 1:
            continue
        cost = sum((q - want) ** 2 for q in long)
        if best is None or cost < best[0] - 1e-9:
            best = cost, long
    return [round(q, 4) for q in best[1]]


def without(free: list, a: float, b: float) -> list:
    """The free stretches [(from, to)] without a … b (a before b)."""
    return [q for x, y in free for q in ((x, max(y, a)), (min(x, b), y)) if q[0] - q[1] > POST]


def at_floor(where, level):
    """Where a sign, a number, a mirror's arm sits on an end: fixed, or worked out for this floor (a function of the ``Level``)."""
    return where(level) if callable(where) else where


@dataclass
class Body:
    """One part of the bus that keeps its own heading: its sides run from ``x0`` back to ``x1``."""
    node: str
    x0: float
    x1: float
    joint: float = 0.0                  # the middle of the bellows before it


@dataclass
class Gap:
    """A door in its place."""
    slot: str
    number: int                         # 1 the front one, … ("leaf_a_2")
    x0: float
    x1: float
    body: int
    leaves: int
    clear: float


@dataclass
class Cell:
    """One tile of a side: from ``x0`` back to ``x1``, from ``z0`` up to ``z1``; ``side`` 1 left, -1 right."""
    what: str                           # window | panel | post | arch | door | driver_side
    side: int
    x0: float
    x1: float
    z0: float
    z1: float
    body: int = 0
    band: str = ""
    more: dict = field(default_factory=dict)


@dataclass
class Put:
    """A thing in its place."""
    thing: F.Thing
    field: str
    number: int
    own: dict
    at: tuple = (0.0, 0.0, 0.0)
    side: int = 1
    length: float = 0.0
    body: int = 0


class Row(NamedTuple):
    """Two seats on one side. ``way`` 1 = facing forward, ``x`` the front end of the row; -1 = facing back, ``x`` its rear end."""
    x: float
    side: int
    z: float                            # its platform
    body: int
    deck: int = 0
    way: int = 1
    stand: float = 0.0                  # how far below the platform the floor is; -1 = it sits on the box over a wheel
    thing: bool = False                 # it belongs to a thing inside: a table corner


class Layout(TS.Layout):
    """One bus worked out. (From the truck's: how a choice and a size are read, the smallest room of a thing.)"""
    def __init__(self, sp: dict):
        self.sp, self.clashes, self.puts, self.said = sp, [], [], {}
        fs = F.fields(sp)
        self.f = {f.id: f for f in fs}
        for f in fs:
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(unknown(f, v), f.id)
        t = self.bus = F.bus_of(sp)
        self.step = F.step_of(sp)
        self.level = t.levels[self.one("floor")]
        self.front, self.rear, self.power, self.seat, self.door, self.window, self.mirror = (F.part_of(sp, n) for n in ("front", "rear", "power", "seat", "door", "window", "mirror"))
        self.energy = self.one("energy_at") if "energy_at" in self.f else ""
        self.s = -1 if self.one("traffic") != "left" else 1            # the side the doors are on
        self.now = {n: (self.num(n) or 0.0) / 100 for n in O.FACTS}    # how far each cover stands open
        self.said.update({n: 0 for n in O.FACTS if n in self.f}, sign="12 Centrum" if "service" in t.kin else "", number="")
        self.along()
        self.place_doors()
        self.sides()
        self.roof_things()
        self.indoors()
        self.around()
        self.needs()
        self.law()
        self.weigh()
        self.trailer()

    def many(self, i: str) -> tuple:
        """(the entries, were they chosen) – else the usual ones: what the drive brings, then the type's."""
        f, v = self.f[i], self.sp.get(i)
        if v is not None and f.takes(v):
            return [entry(e) for e in v], True
        got = [entry(e) for e in (*(self.power.brings if i == "on_roof" and self.energy in ("roof", "") else ()), *self.bus.usual.get(i, ()))]
        return [e for e in got if f.option(e[0])], False

    # ------------------------------------------------------------------ along the bus
    def along(self) -> None:
        """Axles, bodies, and where nose and tail begin."""
        t, s = self.bus, self.step
        self.x_front, self.x_rear = t.ahead, round(t.ahead - s.length, 4)
        r = t.tyre[0]
        self.arch, self.axle_z = round(r + t.arch, 4), round(r * .978, 4)
        self.box_z = round(self.axle_z + self.arch + .015, 4)           # the top of the box over a wheel (``bus_parts/sides.py``)
        n = len(s.axles)
        both = self.one("driven") == "both"
        self.xs = [(0.0, "front")]                                    # (x, what it is: front, driven, twin, third)
        for k, d in enumerate(s.axles, 1):
            kind = ("driven" if k == 2 or both else "twin") if s.joints and k <= 2 else "third" if k > 1 else "driven"
            self.xs.append((round(-d, 4), kind))
        a, b = round(self.x_front - self.front.deep, 4), round(self.x_rear + self.rear.deep, 4)
        cuts = [round(-j, 4) for j in s.joints]
        ends = [a, *(q for c in cuts for q in (round(c + BELLOWS / 2, 4), round(c - BELLOWS / 2, 4))), b]
        self.bodies = [Body("body" if k == 0 else f"body_{k + 1}", ends[2 * k], ends[2 * k + 1], cuts[k - 1] if k else 0.0) for k in range(len(cuts) + 1)]
        self.articulated, self.count = bool(cuts), n + 1

    def body_at(self, x: float) -> int:
        return sum(x < b.joint for b in self.bodies[1:])

    def clear(self, slot: str) -> float:
        """A door's upper edge."""
        return self.level.clear if slot == "front" else self.level.clear_rest or self.level.clear

    # ------------------------------------------------------------------ doors
    def zone(self, slot: str) -> tuple:
        """Where a door of this slot can stand: (from x, to x, number of the body)."""
        axles, a, last = [x for x, _k in self.xs], self.arch, self.bodies[-1]
        if slot == "front":
            return self.bodies[0].x0, axles[0] + a, 0
        if slot == "middle":
            return axles[0] - a, axles[1] + a, 0
        if slot == "second":
            return self.bodies[1].x0, axles[2] + a, 1
        return axles[-1] - a, last.x1, len(self.bodies) - 1

    def place_doors(self) -> None:
        t = self.bus
        self.gaps = []
        pattern = next(q[2] for q in F.DOORS if q[0] == self.one("doors"))
        named = {"front": "Before the front axle", "middle": "Between the axles", "second": "Before the rear body's axle", "rear": "Behind the last axle"}
        if self.articulated is False and "second" in pattern:
            self.clash("Only a bus that bends has a door in its rear half before the axle", "doors", "length")
            pattern = tuple(p for p in pattern if p != "second")
        if self.level.floor_rear and "rear" in pattern:
            self.clash("Behind the rear axle the floor is high here: a door there needs a floor that is low all through", "doors", "floor")
        for slot in pattern:
            leaves = self.one("door_1" if slot == "front" else "door_more")
            w = t.widths[leaves]
            hi, lo, body = self.zone(slot)
            if hi - lo < w - 1e-6:
                self.clash(f"{named[slot]} {spare(hi - lo)} are free, the door needs {full(w)}", "door_1" if slot == "front" else "door_more", "doors", "length")
                if hi - lo < .3:
                    continue
                w = round(hi - lo, 4)
            x0 = self.door_place(slot, w, hi, lo)
            self.gaps.append(Gap(slot, len(self.gaps) + 1, x0, round(x0 - w, 4), body, 2 if leaves == "double" else 1, self.clear(slot)))
        two = next((g for g in self.gaps if g.slot == "middle"), None)
        if two is not None:
            self.said["door_2_at"] = round(-two.x0, 4)
        elif self.num("door_2_at") is not None:
            self.clash("This bus has no second door between its axles", "door_2_at", "doors")
        rises = self.level.up or self.level.floor_rear                 # from here back the floor is higher
        self.driver_x = self.bodies[0].x0                              # the dash stands here, the driver's place reaches CAB back
        self.x_cab = round(self.driver_x - CAB, 4) if self.level.driver < self.level.floor - .10 else None
        self.x_step = None if not rises else two.x1 if two else round(self.xs[1][0] + self.arch, 4)

    def door_place(self, slot, w, hi, lo) -> float:
        """x of its front edge: near where such a door is, there where the bays beside it leave the least over."""
        t = self.bus
        if slot == "middle" and self.num("door_2_at") is not None:
            x0 = round(-self.num("door_2_at"), 4)
            if x0 > hi + 1e-6 or x0 - w < lo - 1e-6:
                self.clash(f"The second door would stand in a wheel arch: here it goes from {spare(-hi + .005)} to {spare(w - lo)} behind the first axle", "door_2_at", "length", "door_more")
            return min(hi, max(x0, lo + w))
        want = {"front": hi, "middle": lo + t.near_axle + w, "second": (hi + lo + w) / 2, "rear": hi - .15}[slot]
        slack = 0.0 if slot == "front" else t.slack
        want = min(hi, max(want, lo + w))
        bands = [b for b in self.level.bands if b.z0 < self.clear(slot) - .05]
        best = None
        for k in range(-int(slack / .05 + 1e-6), int(slack / .05 + 1e-6) + 1):
            x0 = want + .05 * k
            if x0 > hi + 1e-6 or x0 - w < lo - 1e-6:
                continue
            left = 0.0
            for b in bands:                                           # (the panels lie between the arches, the glass runs over them)
                a, c = (hi, lo) if b is self.level.bands[0] else (hi + self.arch, lo - self.arch)
                left += tiles(a - x0, b)[1] + tiles(x0 - w - c, b)[1]
            cost = (round(left, 2), abs(k), k)
            if best is None or cost < best[0]:
                best = cost, x0
        return round(best[1] if best else want, 4)

    # ------------------------------------------------------------------ the sides
    def edges(self, x: float) -> list:
        """The bands' edges at this place: from the skirt to where the roof begins."""
        L = self.level
        up = L.up if self.x_step is not None and x < self.x_step - 1e-6 else 0.0
        return [L.skirt, *(round(b.z1 + up, 4) for b in L.bands[:-1]), L.edge]

    def sides(self) -> None:
        L, self.cells = self.level, []
        first, last = self.xs[0][0] + self.arch, self.xs[-1][0] - self.arch
        arch_top = self.axle_z + self.arch
        if arch_top > L.bands[0].z1 + 1e-6 and self.bus.steps:
            self.clash(f"The wheel arches are {full(arch_top)} high, here the glass begins at {m2(L.bands[0].z1)}", "floor")
        for n, b in enumerate(self.bodies):
            for side in (1, -1):
                tall = []                                             # doors, and the driver's window: (x0, x1, over how many bands)
                for g in self.gaps:
                    if g.body != n or side != self.s and g.slot != "front":
                        continue
                    e = self.edges(g.x1 + .01)
                    many = next((k for k in range(1, len(e)) if e[k] >= g.clear - .05), len(e) - 1)
                    what = "door" if side == self.s else "driver_side"
                    tall.append((g.x0, g.x1, many))
                    self.cells.append(Cell(what, side, g.x0, g.x1, e[0], e[many], n, more={"gap": g, "band": many}))
                joints = []
                if len(L.bands) > 1 and L.bands[0].fill and L.bands[1].fill:                      # where the windows meet, seen first: the panels follow
                    free = [(b.x0, b.x1)]
                    for x0, x1, many in tall:
                        free = without(free, x0, x1) if many > 1 else free
                    if self.x_step is not None:
                        free = [q for x0, x1 in free for q in (((x0, self.x_step), (self.x_step, x1)) if x0 - POST > self.x_step > x1 + POST else ((x0, x1),))]
                    if L.bands[1].arches:
                        free = at_arches(free, [x for x, _kind in self.xs], self.arch)
                    for x0, x1 in free:
                        for w in tiles(x0 - x1, L.bands[1])[0]:
                            x0 = round(x0 - w, 4)
                            joints.append(x0)
                for k, band in enumerate(L.bands):
                    free = [(b.x0, b.x1)]
                    for x0, x1, many in tall:
                        free = without(free, x0, x1) if k < many else free
                    if k == 0:
                        for x, _kind in self.xs:
                            if self.body_at(x) == n:
                                free = without(free, x + self.arch, x - self.arch)
                                x0, x1 = min(b.x0, x + self.arch), max(b.x1, x - self.arch)
                                self.cells.append(Cell("arch", side, round(x0, 4), round(x1, 4), *self.edges(x)[:2], n, band.id))
                    if self.x_step is not None and k > 0 or self.x_step is not None and L.up:
                        free = [q for x0, x1 in free for q in (((x0, self.x_step), (self.x_step, x1)) if x0 - POST > self.x_step > x1 + POST else ((x0, x1),))]
                    if band.arches:
                        free = at_arches(sorted(free, reverse=True), [x for x, _kind in self.xs], self.arch)
                    number = 0
                    high_up = [*joints, *(q for t in tall if t[2] > 1 for q in t[:2])] if k > 1 and band.glass and band.fill else []                 # two decks: the upper panes meet over the lower ones
                    for x0, x1 in sorted(free, reverse=True):
                        widths, left = (under(x0, x1, high_up or joints, band.widths[0]), 0.0) if (k == 0 or high_up) and joints else tiles(x0 - x1, band)
                        e, x = self.edges((x0 + x1) / 2), x0
                        for w in (*widths, *((left,) if left > POST else ())):
                            if x < x1 + .001:                          # (the bay before took the rest)
                                break
                            end = x1 if x - w - x1 < 2 * POST else round(x - w, 4)
                            mid = (x + end) / 2
                            place = "front" if mid > first else "rear" if mid < last else "middle"
                            post = w < .35 if band.fill else w is left and left > POST and len(widths) == 0 or round(w, 4) not in [round(q, 4) for q in band.widths]
                            what = "post" if post else "window" if band.glass else "panel"
                            more = {"place": place}
                            if what == "window":
                                number += w > 1.1
                                closed = self.one("panes") == "closed" or self.one("panes") == "rear_closed" and place == "rear"
                                more["pane"] = "closed" if closed else "emergency" if self.one("way_out") == "usual" and w > 1.1 and number % 3 == 2 else "glazed"
                                if n == 0 and side == self.s and number == 1 and more["pane"] == "glazed" and "service" in self.bus.kin and w > 1.1 and mid > last:
                                    more["pane"] = "sign"
                                more["glass"] = (round(band.glass[0] + (e[k] - band.z0), 4), band.glass[1])
                            if what == "panel":
                                more["what"] = band.between if band.between and place == "middle" else ""
                            self.cells.append(Cell(what, side, round(x, 4), end, e[k], e[k + 1], n, band.id, more))
                            x = end

    # ------------------------------------------------------------------ on the roof
    def facts(self, **more) -> dict:
        t, L = self.bus, self.level
        r, w, rim = t.tyre
        got = {"@": (F.SHELF, self), "half": round(t.width / 2, 4), "skirt": L.skirt, "edge": L.edge, "roof_z": L.roof, "fairing": L.fairing, "step": L.step, "clear": L.clear, "decks": 2 if L.upper else 1, "build": t.build, "upper_z": L.upper, "driver_z": L.driver, "ceiling": L.ceiling,
               "floor_z": L.floor, "under": L.skirt, "power": self.power.id, "energy_at": self.energy, "tyre_r": r, "tyre_w": w, "rim_r": rim, "rim": self.one("rim"), "tread": "road", "axle_z": self.axle_z, "arch_r": self.arch,
               "bumper": self.one("bumper"), "shell": self.one("mirror_shell"), "sign_colour": self.one("sign_colour"), "style": style_of(t.kin), "rise": L.seats, "row_pitch": self.said.get("pitch", t.pitch), "what": "", "who": 0, **self.now}
        return {**got, **more}

    def roof_room(self) -> list:
        """The free stretches of the roof, one on every body."""
        return [(round(b.x0 - .05, 4), round(b.x1 + .05, 4)) for b in self.bodies]

    def on_the_roof(self, items) -> tuple:
        """A place (front end) for each [(thing, room)]: as near to where it would like to stand as there is room; when that does not work, one after the
        other. -> (places or None, which one found none, the longest stretch left)."""
        free, out, count = self.roof_room(), {}, {}
        for k in sorted(range(len(items)), key=lambda k: {"front": 0, "rear": 1}.get(items[k][0].mount, 2)):
            t, room = items[k]
            n = count[t.id] = count.get(t.id, -1) + 1
            b = self.bodies[n % len(self.bodies)] if t.each else self.bodies[0] if t.mount != "rear" else self.bodies[-1]
            want = {"front": b.x0, "rear": b.x1 + room}.get(t.mount, (b.x0 + b.x1 + room) / 2)
            spots = [min(x, max(want, y + room)) for x, y in free if x - y >= room - 1e-6]
            if not spots:
                break
            x = min(spots, key=lambda q: abs(q - want))
            out[k] = x
            free = without(free, x + BESIDE, x - room - BESIDE)
        else:
            return [out[k] for k in range(len(items))], -1, 0.0
        return pack([r for _t, r in items], self.roof_room(), BESIDE)

    def roof_things(self) -> None:
        self.top = self.level.roof + self.level.fairing
        got, chosen = self.many("on_roof") if "on_roof" in self.f else ([], False)
        facts, items, count = self.facts(), [], {}
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            count[i] = count.get(i, 0) + 1
            most = t.most * (len(self.bodies) if t.each else 1)
            if count[i] > most:
                if chosen:
                    self.clash(f"{t.label}: one is enough" if most == 1 else f"{t.label}: at most {most} on this bus", "on_roof", entry=("on_roof", k))
                continue
            items.append([k, t, dict(own), self.least(t, own, facts)])
        def fits():                                                                                 # noqa: E306
            return self.on_the_roof([(t, r) for _k, t, _o, r in items])
        while items:
            at, bad, room = fits()
            if at is not None:
                break
            k, t, own, r = items.pop(bad)
            if chosen or t.id in self.power.brings:
                self.clash(f"{does(t.label, 'needs', 'need')} {full(r)} of the roof, {spare(room)} are free", "on_roof", "length", "energy_at", entry=("on_roof", k) if chosen else None)
        for it in items:                                               # what may be larger grows into the room left
            t, own = it[1], it[2]
            f = next((f for f in t.fields if f.id == t.grow), None)
            if f is None or own.get(f.id) is not None:
                continue
            was = it[2], it[3]
            for q in range(int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step)), -1, -1):
                it[2] = {**own, f.id: round(f.lo + q * f.step, 4)}
                it[3] = t.room(values(t, it[2], facts))
                if fits()[0] is not None:
                    break
            else:
                it[2], it[3] = was
        for (k, t, own, r), x in zip(items, fits()[0] or []):
            v = values(t, own, self.facts(length=round(r, 3)))
            self.puts.append(Put(t, "on_roof", k, own, (round(x, 4), 0.0, self.level.roof), 1, r, self.body_at(x - r / 2)))
            self.top = max(self.top, self.level.roof + t.high(v))
        self.top = round(self.top, 4)

    # ------------------------------------------------------------------ inside
    def floor_at(self, x: float) -> float:
        """The floor here. Where all of it is high, the driver sits lower, and the front door leads up to his floor first."""
        return self.level.driver if self.x_cab is not None and x > self.x_cab + 1e-6 else self.seat_floor(x)

    def seat_floor(self, x: float) -> float:
        L = self.level
        return L.floor_rear if L.floor_rear and self.x_step is not None and x < self.x_step - 1e-6 else L.floor

    def boxes(self) -> list:
        """The boxes over the wheels that stand above the floor: [(from x, to x, body, do the benches stand on it)]."""
        out = []
        for x, _kind in self.xs:
            floor = self.floor_at(x)
            if floor < self.box_z - .03:
                out.append((round(x + self.arch, 4), round(x - self.arch, 4), self.body_at(x), floor + self.level.seats + ON_BOX < self.box_z + .005))
        return out

    def indoors(self) -> None:
        """The rows of seats on both sides and both decks, stairs, and what stands inside."""
        L, t = self.level, self.bus
        front = next((g.x1 for g in self.gaps if g.slot == "front"), self.bodies[0].x0 - .9)
        two = next((g for g in self.gaps if g.slot == "middle"), None)
        self.rows, self.stairs, free = [], [], {}
        boxes = self.boxes()
        deep = .55 if self.energy == "rear" else .08
        for n, b in enumerate(self.bodies):
            x0 = b.x0 - .25 if n else None
            x1 = b.x1 + (deep if n == len(self.bodies) - 1 else .25)
            for side in (1, -1):
                start = x0 if n else front - .10 if side == self.s else self.driver_x - CAB
                got = [(round(start, 4), round(x1, 4))]
                for g in self.gaps:
                    if g.body == n and side == self.s and g.slot != "front":
                        got = without(got, g.x0 + .08, g.x1 - .08)
                free[0, n, side] = got
        if L.upper:                                                    # the front stairs climb forward over the wheel, the rear ones back
            d, b = -self.s, self.bodies[0]
            low = -self.arch - STAIR * (self.box_z - L.floor + .10) / (L.upper - L.floor)
            a = min(free[0, 0, d][0][0], low + STAIR)
            hi, lo = a - STAIR - .04, self.xs[1][0] + self.arch + STAIR + .01
            c = max(lo, min(hi, (two.x0 if two else (b.x0 + b.x1) / 2) + .1))
            c = c if max(hi - c, c - lo) > 1.42 else max(lo, min(hi, lo))
            self.stairs = [round(a, 4), round(c, 4)]
            self.stair_glass(d)
            for side in (1, -1):
                free[1, 0, side] = [(round(b.x0 - .55, 4), round(b.x1 + .10, 4))]
            for x in self.stairs:
                for deck in (0, 1):
                    free[deck, 0, d] = without(free[deck, 0, d], x + .02, x - STAIR - .02)
        flat = {k: list(v) for k, v in free.items()}
        for x0, x1, n, _on in boxes:
            for side in (1, -1):
                flat[0, n, side] = without(flat[0, n, side], x0, x1)
        for n, side, a, c in self.things_inside(flat, two):
            free[0, n, side] = without(free[0, n, side], a, c)
        self.on_boxes(free, boxes)
        pitch = self.num("pitch") or t.pitch
        self.said["pitch"] = pitch
        self.seats = 1                                                 # the driver's
        for (deck, n, side), got in sorted(free.items()):
            for a, c in got if self.seat is not None else ():
                k = int((a - c) / pitch + 1e-6)
                for q in range(k):
                    x = round(a - q * pitch, 4)
                    z = L.upper + .10 if deck else self.seat_floor(x - pitch) + L.seats
                    self.rows.append(Row(x, side, round(z, 4), n, deck, 1, round(z - (L.upper if deck else self.floor_at(x - .38)), 3)))
        for p in self.puts:                                            # a table corner: two rows that look at one another
            if p.field == "inside" and p.thing.seats and self.seat is not None:
                z = round(p.at[2] + L.seats, 4)
                self.rows += [Row(round(p.at[0] - CORNER, 4), p.side, z, p.body, 0, -1, L.seats, True), Row(round(p.at[0] - p.length + CORNER, 4), p.side, z, p.body, 0, 1, L.seats, True)]
        self.seats += len(self.rows) * (self.seat.people if self.seat else 0)
        if self.rows:
            self.seats += t.back_row * (2 if L.upper else 1)
        inside = sum(b.x0 - b.x1 for b in self.bodies)
        self.standing = int(L.standing * inside * (1.6 if self.seat is None else 1.0))

    def stair_glass(self, side) -> None:
        """A city bus with two decks: a pane between the decks beside its front stairs, one sees who climbs them."""
        if self.bus.build != "city":
            return
        hi, lo = round(self.stairs[0] + .02, 4), round(self.stairs[0] - STAIR - .02, 4)
        out, z = [], None
        for c in self.cells:
            if c.side != side or c.band != "belt" or c.x1 > hi - POST or c.x0 < lo + POST:
                out.append(c)
                continue
            z = c.z0, c.z1
            out += [replace(c, x0=a, x1=e, more=dict(c.more)) for a, e in ((c.x0, hi), (lo, c.x1)) if a - e > POST]
        if z:
            out.append(Cell("window", side, hi, lo, *z, 0, "belt", {"place": "middle", "pane": "stairs", "glass": (round(z[0] + .075, 4), round(z[1] - .075, 4))}))
        self.cells = out

    def on_boxes(self, free, boxes) -> None:
        """Where the floor is low, two benches stand back to back on the box over a wheel, feet on the floor before and behind it."""
        for x0, x1, n, on in boxes:
            for side in (1, -1) if on else ():
                was = free[0, n, side]
                others = [q for q in boxes if q[2] == n and q[0] != x0]

                def room(a, b):
                    return any(p >= a - 1e-6 and q <= b + 1e-6 for p, q in was) and not any(p > b + 1e-6 and q < a - 1e-6 for p, q, _n, _o in others)                # noqa: B023
                z = round(self.box_z - ON_BOX, 4)
                got = without(was, x0, x1)
                if room(x0 + FEET, x0 - .57):
                    self.seat and self.rows.append(Row(round(x0 + .14, 4), side, z, n, 0, 1, -1.0))
                    got = without(got, x0 + FEET, x0) if self.seat else got
                if room(x1 + .57, x1 - FEET):
                    self.seat and self.rows.append(Row(round(x1 - .14, 4), side, z, n, 0, -1, -1.0))
                    got = without(got, x1, x1 - FEET) if self.seat else got
                free[0, n, side] = got

    def things_inside(self, free, two) -> list:
        """Each thing in its place on the flat floor -> [(body, side, from x, to x)] what they take."""
        took = []
        got, chosen = self.many("inside") if "inside" in self.f else ([], False)
        facts, count, d, last = self.facts(), {}, -self.s, len(self.bodies) - 1
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            v = values(t, own, facts)
            room = t.room(v)
            count[i] = count.get(i, 0) + 1
            if count[i] > t.most:
                self.clash(f"{t.label}: one is enough" if t.most == 1 else f"{t.label}: at most {t.most} in a bus", "inside", entry=("inside", k)) if chosen else None
                continue
            if t.high(v) > self.level.ceiling + 1e-6:
                self.clash(f"{does(t.label, 'is', 'are')} {full(t.high(v))} high, inside {spare(self.level.ceiling)} are free", "inside", "floor", entry=("inside", k)) if chosen else None
                continue
            want = two.x0 if t.mount == "door" and two else self.bodies[-1].x1 + room if t.mount == "rear" else free[0, 0, d][0][0] if free[0, 0, d] else 0.0
            best = None
            for n in {"rear": range(last, -1, -1)}.get(t.mount, range(last + 1)):
                for x, y in free[0, n, d]:
                    if x - y >= room - 1e-6:
                        at = min(x, max(want, y + room))
                        if best is None or abs(at - want) < best[0] - 1e-6:
                            best = abs(at - want), at, n
            if best is None:
                left = max([0.0, *(x - y for n in range(last + 1) for x, y in free[0, n, d])])
                self.clash(f"{does(t.label, 'needs', 'need')} {full(room)} inside, {spare(left)} are free", "inside", "length", "seat", entry=("inside", k)) if chosen else None
                continue
            _far, x, n = best
            free[0, n, d] = without(free[0, n, d], x + .01, x - room - .01)
            took.append((n, d, x + .01, x - room - .01))
            self.puts.append(Put(t, "inside", k, dict(own), (round(x, 4), 0.0, round(self.floor_at(x - room / 2), 4)), d, room, n))
        return took

    # ------------------------------------------------------------------ at the rear, the front, along the sides
    def around(self) -> None:
        for name in ("at_rear", "at_front"):
            got, chosen = self.many(name) if name in self.f else ([], False)
            taken: dict = {}
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                bad = list({taken[q].id: taken[q] for q in t.slots if q in taken}.values())
                if bad:
                    for o in bad if chosen else ():
                        self.clash(already(t, o), name, entry=(name, k))
                    continue
                taken.update({q: t for q in t.slots})
                at = (self.x_rear, 0.0, 0.0) if name == "at_rear" else (self.x_front, 0.0, 0.0)
                self.puts.append(Put(t, name, k, dict(own), at, body=len(self.bodies) - 1 if name == "at_rear" else 0))
        got, chosen = self.many("at_side") if "at_side" in self.f else ([], False)
        free = {}
        for side in (-self.s, self.s):                                 # the driver's side first: there are no doors
            row = sorted((c for c in self.cells if c.side == side and c.band == self.level.bands[0].id and c.what in ("panel", "post")), key=lambda c: -c.x0)
            for c in row:
                q = free.setdefault(side, [])
                if q and abs(q[-1][1] - c.x0) < POST and q[-1][2] == c.body and q[-1][3] == (c.z0, c.z1):
                    q[-1][1] = c.x1
                else:
                    q.append([c.x0, c.x1, c.body, (c.z0, c.z1)])
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            v = values(t, own, self.facts())
            room, tall = t.room(v), t.tall(v)
            hit = next(((side, q) for side in (-self.s, self.s) for q in sorted(free.get(side, []), key=lambda q: q[1] - q[0]) if q[0] - q[1] >= room - 1e-6 and q[3][1] - q[3][0] >= tall - 1e-6), None)
            if hit is None:
                left = max([0.0, *(q[0] - q[1] for qs in free.values() for q in qs if q[3][1] - q[3][0] >= tall - 1e-6)])
                if chosen:
                    self.clash(f"{does(t.label, 'needs', 'need')} {full(room)} between doors and wheels, {spare(left)} are free" if left else f"{does(t.label, 'is', 'are')} {full(tall)} high, the panels below the windows are lower",
                               "at_side", "length", "doors", "floor", entry=("at_side", k))
                continue
            side, q = hit
            x = q[0]
            self.puts.append(Put(t, "at_side", k, dict(own), (round(x, 4), round(side * self.bus.width / 2, 4), round((q[3][0] + q[3][1]) / 2, 4)), side, room, q[2]))
            q[0] = round(x - room - BESIDE, 4)

    # ------------------------------------------------------------------ what must be there
    def needs(self) -> None:
        L = self.level
        self.tags = {self.bus.id, *self.bus.kin, *L.tags, self.power.id, *self.bus.gives, *self.front.gives, *self.rear.gives, *self.power.gives, *(g for p in self.puts for g in p.thing.gives), f"{self.count}_axles",
                     *(("articulated",) if self.articulated else ()), *((f"energy_{self.energy}",) if self.energy else ()), *(("seats",) if self.rows else ()), *(g.slot + "_door" for g in self.gaps)}
        parts = [(m, (m.role,), None) for m in (self.front, self.rear, self.power, self.door, self.window, self.mirror, *((self.seat,) if self.seat else ()))]
        for m, own, e in [*parts, *((p.thing, (p.field,), (p.field, p.number)) for p in list(self.puts))]:
            for tag, why in m.needs:
                if (tag[1:] in self.tags) if tag.startswith("-") else tag not in self.tags:
                    if e is not None and not self.many(e[0])[1]:
                        self.puts = [q for q in self.puts if (q.field, q.number) != e]       # the usual ones just stay away
                        break
                    self.clash(why, *own, "energy_at", "rear", "doors", "floor", "power", "length", entry=e)
        if self.energy == "floor" and ("low" in self.tags or "entry" in self.tags):
            self.clash("Under a low floor there is no room for batteries", "energy_at", "floor")
        if self.energy in ("roof", "") and self.power.brings:
            for i in self.power.brings:
                t = F.module("thing", i)
                if t is not None and i not in [p.thing.id for p in self.puts] and not any(t.label in c.text for c in self.clashes):
                    self.clash(f"With this drive the roof carries this: {small(t.label)}", "on_roof", "energy_at", "power")

    # ------------------------------------------------------------------ the law
    def law(self) -> None:
        size = self.size()
        long, what = size.length, [p.thing for p in self.puts if p.field in ("at_rear", "at_front") and p.thing.room(values(p.thing, p.own, self.facts())) > .005]
        with_it = f" with the {small(what[0].label)}" if what else ""
        near = ("at_front", "at_rear", "length")
        if self.articulated:
            if long > BENDS + 1e-4 and self.one("permit") != "own":
                self.clash(f"It is {full(long)} long{with_it}: longer than {BENDS} m a bus drives only on its own route, with a permit", *near, "permit")
        elif long > MORE + 1e-4:
            self.clash(f"It is {full(long)} long{with_it}: a bus longer than {MORE:.2f} m must be articulated", *near)
        elif self.count == 2 and long > TWO + 1e-4:
            self.clash(f"It is {full(long)} long{with_it}: a bus longer than {TWO:.2f} m needs a third axle", *near)
        left = self.one("traffic") == "left"
        if not left and size.height > HIGH + 1e-4:
            alone = self.level.roof > HIGH + 1e-4
            self.clash(f"It is {full(size.height)} high, at most {HIGH:.2f} m are allowed" + (" where traffic drives on the right" if alone else f": the roof is {m2(self.level.roof)} high, on it {spare(HIGH - self.level.roof)} are free"), "on_roof", "floor", "energy_at")
        if left and size.height > HIGH_LEFT + 1e-4:
            self.clash(f"It is {full(size.height)} high: higher than {HIGH_LEFT:.2f} m it does not pass under bridges", "on_roof", "floor", "energy_at")

    def weigh(self) -> None:
        t = self.bus
        self.empty = round(t.kerb + t.per_metre * (self.step.length - t.kerb_at) + 1.2 * (self.count - 2 - len(self.step.joints)) + 1.6 * len(self.step.joints) + self.power.tonnes(self.power_values())
                           + sum(p.thing.tonnes(values(p.thing, p.own, self.facts(side=p.side, length=round(p.length, 3)))) for p in self.puts), 3)
        self.most = WEIGHT["bends"] + self.power.law + (10.0 if self.count > 3 else 0.0) if self.articulated else WEIGHT[self.count]
        people = (self.seats * t.person)
        room = self.most - self.empty - people
        if room < -.01:
            self.clash(f"Empty it weighs {self.empty:.1f} t, with its {self.seats} seats taken {self.empty + people:.1f} t; it may weigh {self.most:g} t", "on_roof", "at_rear", "at_side", "energy_at", "power", "length", "pitch", "seat")
        self.standing = max(0, min(self.standing, int(room / t.person + 1e-6)))

    def power_values(self):
        return values(self.power, self.own("power", self.power), self.facts(length=self.step.length))

    # ------------------------------------------------------------------ a trailer
    def trailer(self) -> None:
        t = self.sp.get("trailer")
        d = SP.design_of(t) if isinstance(t, dict) else None
        if d is None or SP.trait(t, "hitch") is None:
            return
        how, eye = SP.trait(t, "hitch")
        at = self.coupling().get(how)
        if at is None:
            self.clash("This bus has no tow ball" if how == "ball" else "This trailer does not hang on a tow ball, a bus has no other coupling", "trailer")
            return
        long = self.size().front - (at[0] - eye[0] + d.size(t).rear)
        if long > BENDS + 1e-4:
            self.clash(f"With its trailer it is {full(long)} long, at most {BENDS} m are allowed", "trailer", "length")
        for text in SP.legal(t):
            self.clash(text, "trailer")

    # ------------------------------------------------------------------ answers
    def coupling(self) -> dict:
        p = next((p for p in self.puts if "ball" in p.thing.gives), None)
        return {} if p is None else {"ball": (round(self.x_rear - p.thing.room(values(p.thing, p.own, self.facts())) + .03, 4), 0.0, HITCH)}

    def waist(self) -> float:
        return next((b.z0 for b in self.level.bands if b.glass), 1.2)

    def size(self) -> Size:
        """(``special``: a bus has its own lengths in the law; they are in ``law``, not in ``spec.legal``)"""
        rear, front = self.x_rear, self.x_front
        for p in self.puts:
            if p.field in ("at_rear", "at_front"):
                out = p.thing.room(values(p.thing, p.own, self.facts()))
                rear, front = (min(rear, self.x_rear - out), front) if p.field == "at_rear" else (rear, max(front, self.x_front + out))
        return Size(round(rear, 4), round(front, 4), self.bus.width, self.top, special=True)

    def axle_list(self) -> list:
        """As ``kit.Axle``: what the rig, the dirt and the far shape need."""
        out, (r, w, _rim), tr = [], self.bus.tyre, self.bus.track
        for k, (x, kind) in enumerate(self.xs):
            two = kind in ("driven", "twin")
            names = {0: ("wheel_fl", "wheel_fr"), 1: ("wheel_rl", "wheel_rr")}.get(k, (f"wheel_l{k + 1}", f"wheel_r{k + 1}"))
            out.append(Axle(x, tr[0] if k == 0 else tr[1] if two else tr[2], r, round(2 * w + .03, 4) if two else w, {"L": names[0], "R": names[1]}, steered=k == 0 or kind == "third" and (k == 3 if self.articulated else self.one("third") == "steered"),
                            driven=kind == "driven", twin=two))
        return out

    def places(self) -> list:
        """Everything that stands on it, in it and at it: [(id, field, from x, to x, from y, to y, from z, to z)], z above the road."""
        out, half, L = [], self.bus.width / 2, self.level
        for p in self.puts:
            t, v = p.thing, values(p.thing, p.own, self.facts(side=p.side, length=round(p.length, 3)))
            x, _y, z = p.at
            if p.field == "on_roof":
                out.append((t.id, p.field, x, x - p.length, -t.wide(v) / 2, t.wide(v) / 2, z, z + t.high(v)))
            elif p.field == "inside":
                out.append((t.id, p.field, x, x - p.length, *sorted((p.side * .35, p.side * (half - .10))), z, z + t.high(v)))
            elif p.field == "at_side":
                out.append((t.id, p.field, x, x - p.length, *sorted((p.side * half, p.side * (half + .03))), z - t.tall(v) / 2, z + t.tall(v) / 2))
        pitch = self.said["pitch"]
        for r in self.rows:
            if r.thing:
                continue
            a, c = (r.x, r.x - pitch) if r.stand >= 0 else sorted((r.x - .14 * r.way, r.x - .66 * r.way), reverse=True)
            out.append(("seat", f"deck_{r.deck}", a, c, *sorted((r.side * .3, r.side * (half - .10))), r.z, r.z + 1.1))
        for x in self.stairs:
            out.append(("stairs", "deck_0", x, x - STAIR, *sorted((-self.s * .3, -self.s * (half - .10))), L.floor, L.upper))
        return out

    def written(self, name: str) -> str:
        """What the sign says, the number of the bus."""
        v, f = self.sp.get(name), self.f.get(name)
        return v.strip() if f is not None and v is not None and f.takes(v) else self.said.get(name, "")

    def value(self, name: str):
        f = self.f.get(name)
        return self.written(name) if f is not None and f.sort == "text" else super().value(name)

    def shares(self) -> dict:
        """{the part that moves: how far its choice opens it, 0 … 1}: for a bus in parts, which is drawn shut."""
        result = {}
        if SP.is_full(self.sp) and self.bus.id in ("city", "coach"):
            from .bus_inside._full import poses
            result = poses(self)
        if not any(self.now.values()):
            return result
        return {**result, **{p.prefix + n + p.tag: self.now[O.fact(o.id)] for p in self.pieces(True) for o in getattr(p.module, "opens", ()) if self.now[O.fact(o.id)] and o.when(p.v) for n in o.nodes}}

    def dressed_side(self, c) -> dict:
        """What the side of a coach has at one place only: the black that falls from the belt line to the front, the grille beside the engine."""
        mine = [q for q in self.cells if q.side == c.side and q.body == c.body and q.z0 == c.z0]
        front = c.side == -self.s and not c.body and self.level.bands[0].z1 >= BELT_HIGH and c.z0 <= self.level.skirt + .001
        beside = [q for q in mine if q.what == "panel" and not c.body]
        first = max(beside, key=lambda q: q.x0, default=None)
        last = min((q for q in mine if q.what == "panel"), key=lambda q: q.x1, default=None)
        coach = self.level.bands[0].z1 >= BELT_HIGH and c.z0 <= self.level.skirt + .001
        sweep = 0.0
        if coach and c.what == "driver_side":
            sweep = 1.25
        elif coach and c.what == "door" and c.x0 > self.xs[0][0]:
            sweep = 1.66
        elif coach and c is first and c.x0 > self.xs[0][0]:
            sweep = 1.25 if front else 1.66
        glass = [q for q in self.cells if q.side == c.side and q.what == "window" and q.body == len(self.bodies) - 1]
        two = bool(self.level.upper)
        fore = 0.0
        if two and self.bus.build == "coach" and c.what in ("panel", "post") and self.level.bands[0].z1 < c.z0 < self.level.upper + .3:                              # the black goes back to just behind the first door
            fore = max(0.0, round(c.x0 - min(q.x1 for q in self.cells if q.side == c.side and q.what in ("door", "driver_side") and q.x0 > self.xs[0][0]) + .42, 4))
        return {"last": (two or self.level.bands[0].z1 >= BELT_HIGH) and c.what == "window" and c.z0 >= BELT_HIGH and c is min((q for q in glass if q.z0 >= BELT_HIGH), key=lambda q: q.x1), "sweep": sweep, "fore": fore,
                "vent": (coach or (two or self.bus.build in ("riveted", "ribbed")) and c.z0 <= self.level.skirt + .001) and c is last and c.x1 < min(q[0] for q in self.xs) and self.power.id not in ("battery", "hydrogen")}

    def full_pieces(self, parts=False):
        if self.bus.id not in ("city", "coach"):
            return self.pieces(parts)
        from .bus_inside._full import fit
        return fit(self, self.pieces(parts, full=True), parts)

    def pieces(self, parts: bool = False, full=False) -> list:
        """The shapes and their places, body by body. ``parts``: covers shut, with what is behind them."""
        P, L, t, out, count = Piece, self.level, self.bus, [], {}
        shape = {m.id: m for m in F.modules("shape")}
        base = self.facts(**({n: 0.0 for n in self.now} if parts else {}))
        hinge = {n: Door((b.joint, 0.0, L.floor), "z", F.BEND, self.bodies[n - 1].node) for n, b in enumerate(self.bodies) if n}

        def put(m, more, at, side=1, n=0, kind="side", own=None, node="", tag="", way=1):
            at = tuple(round(float(c), 4) for c in at)
            opens = getattr(m, "opens", ())
            if opens and kind in ("side", "thing"):                    # each of them has hinges of its own
                tag = f"_{count.setdefault('opens', 1)}"
                count["opens"] += 1
            v = values(m, own or {}, {**base, **more})
            out.append(P(m, v, at, (way, side), node or self.bodies[n].node, kind, tag=tag, hinge=None if node else hinge.get(n), on=self.bodies[n].node if node and n else ""))
            for o in opens:                                            # what is seen behind a cover: only when somebody can see it
                if o.behind and o.when(v) and (o.bare(v) or parts or full or self.now[O.fact(o.id)]):
                    for room in o.room(v):
                        count[o.behind] = count.get(o.behind, -1) + 1
                        put(shape[o.behind], {"room": tuple(round(float(q), 4) for q in room), "nth": o.nth(v) if o.nth else count[o.behind]}, at, side, n, "room", way=way)

        def write(words, plane, wide, pitch, lamp, at, side=1, n=0):
            """Lamps of a sign: a piece of its own, so another text is there at once."""
            if words:
                put(shape["sign"], {"words": words, "plane": plane, "wide": wide, "pitch": pitch, "lamp": lamp}, at, side, n, "sign")

        def paint(plane, high, at, side=1, n=0):
            if number:
                put(shape["number"], {"words": number, "plane": plane, "high": high}, at, side, n, "sign")
        text, number = self.written("sign"), self.written("number").upper()
        line = text.split()[0] if text.split() and len(text.split()[0]) <= 4 and (len(text.split()) > 1 or any(c.isdigit() for c in text)) else ""      # "12" of "12 Centrum"

        def seam(x):                                                   # the side it meets: every band's edges, and the pane in it
            e = self.edges(x)
            return tuple((e[k], e[k + 1], *((round(b.glass[0] + e[k] - b.z0, 4), b.glass[1]) if b.glass else (0.0, 0.0))) for k, b in enumerate(L.bands))
        boxes = self.boxes()
        s, last = -self.s, len(self.bodies) - 1                        # (all of it is drawn with the driver on the left)
        put(self.front, {"length": self.front.deep, "bands": seam(self.bodies[0].x0 - .01)}, (self.bodies[0].x0, 0, 0), s, 0, "front", self.own("front", self.front))
        put(self.rear, {"length": self.rear.deep, "bands": seam(self.bodies[-1].x1 + .01)}, (self.bodies[-1].x1, 0, 0), s, last, "rear", self.own("rear", self.rear))
        for e, x, n, words, lamp in ((self.front, self.bodies[0].x0, 0, text, "sign_front"), (self.rear, self.bodies[-1].x1, last, line, "sign_rear")):
            if e.sign:
                write(words, *at_floor(e.sign, L), lamp, (x, 0, 0), s, n)
            if e.number:
                paint(*at_floor(e.number, L), (x, 0, 0), s, n)
        named = set()
        for c in self.cells:
            f = {"length": round(c.x0 - c.x1, 4), "z0": c.z0, "z1": c.z1, "place": c.more.get("place", ""), "floor_z": self.floor_at((c.x0 + c.x1) / 2), "box": next((.40 if on else .60 for x0, x1, _n, on in boxes if x1 < (c.x0 + c.x1) / 2 < x0), 0.0) if c.what == "arch" else 0.0, "glass": c.more.get("glass", ()), "pane": c.more.get("pane", "")}
            at = (c.x0, 0, 0)
            f.update(self.dressed_side(c))
            if c.what == "door":
                g = c.more["gap"]
                f.update(leaves=g.leaves, clear=g.clear, open=self.one("open") == "all" or self.one("open") == "front" and g.slot == "front", floor_z=self.floor_at(g.x1 + .01))
                put(self.door, f, at, c.side, c.body, "door", tag=f"_{g.number}")
            elif c.what == "driver_side":
                put(shape["driver_side"], f, at, c.side, c.body)
            elif c.what == "window":
                put(self.window, f, at, c.side, c.body)
                if f.get("pane") == "sign":
                    write(text, ((round(-f["length"] / 2, 4), round(t.width / 2 - .0585, 4), round(c.z1 - .150, 4)), (0, 1, 0), (0, 0, 1)), round(min(.90, f["length"] - .26), 4), .0068, f"sign_side_{count.setdefault('side signs', 0) + 1}.L", at, c.side, c.body)
                    count['side signs'] += 1
                if c.side not in named and c.body == 0 and f["length"] > .9 and c.z1 - (f["glass"][1] if f.get("glass") else c.z1 - .2) > .09:             # in the dark above the first window of each side
                    named.add(c.side)
                    top = f["glass"][1] if f.get("glass") else c.z1 - .2
                    paint(((round(-f["length"] / 2, 4), t.width / 2, round((top + c.z1) / 2 + .01, 4)), (0, 1, 0), (0, 0, 1)), round(min(.10, (c.z1 - top) * .42), 3), at, c.side, c.body)
            elif c.what == "panel":
                put(self.panel(c.more["what"]), f, at, c.side, c.body)
            else:
                put(shape[c.what], f, at, c.side, c.body)
        for n, b in enumerate(self.bodies):
            self.in_sections(b.x0, b.x1, lambda x, d: put(shape["roof"], {"length": d}, (x, 0, 0), 1, n, "roof"))
            cut = [b.x0, *(q for q in (self.x_cab, self.x_step if L.floor_rear else None) if q is not None and b.x1 < q < b.x0), b.x1]
            for a, c in zip(cut, cut[1:]):
                self.in_sections(a, c, lambda x, d: put(shape["floor"], {"length": d, "floor_z": self.floor_at(x - d / 2)}, (x, 0, 0), 1, n, "floor"))
                self.in_sections(a, c, lambda x, d: put(shape["aisle"], {"length": d, "floor_z": self.floor_at(x - d / 2), "ceiling": round((L.upper - .06 if L.upper else L.edge) - .004 - self.floor_at(x - d / 2), 3)}, (x, 0, 0), 1, n, "inside"))
            if L.upper:
                self.in_sections(b.x0, b.x1, lambda x, d: put(shape["deck"], {"length": d, "hole": tuple((round(min(q - x, 0.0), 4), round(max(q - STAIR - x, -d), 4)) for q in self.stairs if q - STAIR < x - .01 and q > x - d + .01)}, (x, 0, 0), s, n, "floor"))
        put(shape["driver"], {}, (self.driver_x, 0, 0), s, 0, "inside")
        for k, x in enumerate(self.stairs):
            put(shape["stairs"], {"length": STAIR}, (x if k else x - STAIR, 0, 0), s, 0, "inside", way=1 if k else -1)
        for r in self.rows:
            put(self.seat, {"stand": r.stand, "row_pitch": CORNER if r.thing else self.said["pitch"]}, (r.x, 0, r.z), r.side, r.body, "seat", self.own("seat", self.seat), way=r.way)
        fill(self, put, shape)
        for k, a in enumerate(self.axle_list()):
            n = self.body_at(a.x)
            f = {"driven": a.driven, "steered": a.steered, "twin": a.twin, "track": a.y}
            put(shape["axle"], f, (a.x, 0, 0), 1, n, "axle")
            y, v = a.y + (t.tyre[1] / 2 + .015 if a.twin else 0.0), values(shape["wheel"], {}, {**base, "twin": a.twin})
            for sign, node in ((1, a.wheels["L"]), (-1, a.wheels["R"])):
                out.append(P(shape["wheel"], v, (a.x, round(sign * y, 4), self.axle_z), (sign, sign), node, "wheel", on=self.bodies[n].node if n else ""))
        for n, b in enumerate(self.bodies[1:], 1):
            at = (b.joint, 0, 0)
            put(shape["bellows"], {"length": BELLOWS}, at, 1, n - 1, "joint")
            put(shape["turntable"], {"length": BELLOWS}, at, 1, n - 1, "joint")
        q = at_floor(self.front.arm, L) or (.065, t.width / 2 + .005, max(min(L.edge, L.upper or 9.0, 3.1) - .10, self.clear("front") + .12))
        # The hanging arm has a 54 mm mounting boss behind its datum.
        # Keep it on the nose, clear of the header at the start of the side.
        if self.mirror.id in ("mirrors", "one_each"):
            q = (max(q[0], .060), *q[1:])
        put(self.mirror, {"foot": (round(q[0] - self.front.deep, 4), *q[1:]), "clear": self.clear("front")}, (self.x_front, 0, 0), s, 0, "thing")
        for p in self.puts:
            f = {"length": round(p.length, 3), "side": p.side, "floor_z": p.at[2] if p.field == "inside" else base["floor_z"]}
            put(p.thing, f, p.at if p.field != "inside" else (p.at[0], 0, 0), p.side if p.field in ("inside", "at_side") else s, p.body, "inside" if p.field == "inside" else "thing", p.own)
        for n, b in enumerate(self.bodies):                            # only for the far shape: one box each, painted as this bus looks
            a, c = self.x_front if n == 0 else b.x0, self.x_rear if n == last else b.x1
            look = tuple((round(q.x0 - a, 3), round(q.x1 - a, 3), q.z0 if q.what != "door" else L.step, q.z1, "glass") for q in self.cells
                         if q.body == n and q.side == self.s and (q.what == "door" or q.band != L.bands[0].id and q.more.get("pane") != "closed" and q.what in ("window", "post")))
            wheels = tuple((round(x - a, 3), t.tyre[0], t.tyre[2]) for x, _k in self.xs if self.body_at(x) == n)
            put(shape["hull"], {"length": round(a - c, 4), "outline": look, "wheels": wheels, "ends": (n == 0, n == last and "rear_window" in self.rear.gives), "bands": seam(a - 1.0)}, (a, 0, 0), 1, n, "hull")
        return out

    def panel(self, what: str):
        """The panel below the windows: a luggage flap where the type has them, else its own."""
        return F.panel_of(self.bus.id, what)

    @staticmethod
    def in_sections(a: float, b: float, put) -> None:
        """Equal sections from a back to b: each one the same mesh."""
        n = max(1, round((a - b) / SECTION))
        d = round((a - b) / n, 4)
        for k in range(n):
            put(a - (a - b) * k / n, d)


def unknown(f, v) -> str:
    """Why this value of a saved text cannot be used, without showing it: it is code."""
    if f.sort == "number":
        return f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}" + (f", not {v:g}" if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e6 else "")
    if f.sort == "several" and isinstance(v, (list, tuple)) and len(v) > f.most:
        return f"{f.label}: at most {f.most}"
    if f.sort == "several":
        return f"{f.label}: something is chosen here that this version of the app does not have for this bus"
    name = F.ENERGY.get(v) if f.id == "energy_at" and isinstance(v, str) else None
    m = F.module(f.id, v)
    return f"{f.label}: {small(name or m.label)} is not made for this bus" if name or m else f"{f.label}: this version of the app does not know what is chosen here"
