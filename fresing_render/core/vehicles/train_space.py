"""Where everything of a rail vehicle goes, what it weighs, and what does not fit (task 0905a; no Blender).

**The vehicle's own coordinates:** x = 0 in the middle between the faces of its two couplings, to the front; y to the left; z = 0 the top of the
rail. Metres and tonnes. A vehicle that goes the other way round in a train is turned half round about that middle.

**What carries it:** ``supports`` – beams, bogies, axles as a tree, each with the x of its pivot. An end without a bogie of its own *rests* on
the neighbour (a tram's hanging body, the second half of a container wagon), so its weight there is the neighbour's: ``forces``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Optional

from . import spec as SP
from . import train_frame as F
from . import words
from .kit import Axle
from .modular import Clash, Piece, entry, pack, small, strange, values
from .spec import Size

RAIL = .035                             # half a rail's head: the wheels run on the middle of the rails, gauge / 2 + this
BUFFERS = 1.75                          # metres between the middles of a vehicle's two buffers
BEND = 150.0                            # the smallest radius every wagon must take by the law (REF-trains.md)


@dataclass(frozen=True)
class Support:
    """One beam, bogie or single axle. ``x`` = its pivot on the vehicle, ``on`` = the beam it is under, "" = the body."""
    name: str                           # the node it turns with: bogie_1 …, beam_1 …
    kind: str                           # bogie | beam
    x: float
    on: str = ""
    axles: tuple = ()                   # x of its axles from the pivot
    sets: tuple = ()                    # their nodes: set_1 …
    turned: bool = False
    shared: str = ""                    # front | rear: it stands under this coupling and carries the neighbour's end too


@dataclass(frozen=True)
class Put:
    """A thing or a load in its place: ``x`` = as its module says (a thing's front, a load's middle)."""
    field: str
    k: int
    module: object
    v: object
    x: float
    z: float
    tonnes: float = 0.0


@dataclass(frozen=True)
class Stands:
    """Another vehicle or a model on a wagon: where its own zero goes, on the vehicle."""
    k: int
    what: dict
    at: tuple
    turned: bool
    length: float
    width: float
    height: float
    tonnes: float
    mid: float                          # x of its middle on the vehicle


def with_usual(m, own: dict) -> dict:
    """A thing's or a load's own choices, a number that nobody said as it usually is."""
    return {**{n: x for n, x in m.usual.items() if own.get(n) is None}, **{n: x for n, x in own.items() if x is not None}}


def m2(x: float) -> str:
    return f"{x:.2f} m"


class Layout:
    def __init__(self, sp: dict, raw: bool = False):
        self.sp, self.clashes, self._raw = sp, [], raw
        self.start, self.body = F.start_of(sp), F.body_of(sp)
        self.f = {f.id: f for f in F.fields(sp)}
        for f in self.f.values():
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                text = f"{f.label}: {f.range()}" if f.sort in ("number", "text") else \
                    next((w for w in map(f.wrong, v if isinstance(v, (list, tuple)) else [v]) if w), "Too much on it") if f.sort == "carried" else f"{f.label}: '{strange(f, v)}' is not known"
                self.clash(text, f.id)
        if sp.get("trailer") is not None:
            self.clash("A rail vehicle pulls no trailer: put the vehicles behind one another in a train", "trailer")
        self.mod = {n: F.module(r, self.one(n)) for n, r in F.ROLES}
        self.gear = self.mod["gear"]
        self.lengthwise()
        self.running()
        self.along()
        self.things()
        self.loaded()
        self.needs()
        self.weigh()

    # ---- the choices
    def one(self, i: str) -> str:
        f, v = self.f[i], self.sp.get(i)
        return v if f.takes(v) else f.options[0].id

    def num(self, i: str) -> Optional[float]:
        f, v = self.f.get(i), self.sp.get(i)
        return float(v) if f is not None and v is not None and f.takes(v) else None

    def usual(self, i: str):
        return F.usual(self.sp, i)

    def listed(self, name: str) -> list:
        """The things of a list as chosen, or the usual ones."""
        f, v = self.f.get(name), self.sp.get(name)
        if f is None or f.sort == "carried":
            return list(v or ()) if isinstance(v, (list, tuple)) else []
        got = v if v is not None and f.takes(v) else self.usual(name) or ()
        return [e for e in got if f.takes([e])]

    def clash(self, text: str, *fields, entry=None) -> None:
        if all(c.text != text for c in self.clashes):
            self.clashes.append(Clash(text, fields, entry))

    def own(self, prefix: str, m) -> dict:
        """A module's own choices, an automatic number as it usually is."""
        out = {}
        for f in m.fields:
            i = f"{prefix}_{f.id}"
            if f.sort == "number":
                v = self.num(i)
                out[f.id] = v if v is not None else self.usual(i)
            else:
                out[f.id] = self.one(i) if f.sort == "one" else self.sp.get(i)
        return out

    def val(self, prefix: str, m, **more):
        return values(m, self.own(prefix, m), {**self.facts, **more})

    # ---- how long everything is
    def lengthwise(self) -> None:
        b, own_l = self.body, self.num("length")
        lo, hi, step, normal = b.length
        n = own_l if own_l is not None else self.usual("length") or normal
        self.length = float(n)
        self.gauge = int(self.one("gauge")) / 1000
        self.facts = {"@": (F.SHELF, self), "whole": self.length, "gauge": self.gauge}
        g = self.gear
        gv = self.val("gear", g)
        self.wheel_r, self.offsets, self.half = float(g.wheel(gv)), tuple(float(a) for a in g.axles(gv)), float(g.half(gv))
        self.motors = {k % len(self.offsets) for k in g.driven(gv)}
        self.facts.update(wheel_r=self.wheel_r, axles_x=self.offsets, gear_half=self.half, gear_high=g.high)
        v = self.val("body", b)
        self.wide, self.floor, self.high = float(b.width(v)), float(b.floor(v)), float(b.high(v))
        self.roof_z = self.high if b.stand is None else float(b.stand(v))
        self.facts.update(wide=self.wide, floor=self.floor, high=self.high)
        self.facts["waist"] = float(b.waist(self.val("body", b)))
        self.heads = {n: float(self.mod[n].long(self.val(n, self.mod[n], end=e))) for n, e in (("head", "front"), ("tail", "rear"))}
        self.reach = {"front": self.mod["front"].reach, "rear": self.mod["rear"].reach}
        front, rear = self.length / 2 - self.reach["front"] - self.heads["head"], -self.length / 2 + self.reach["rear"] + self.heads["tail"]
        if front - rear < 1.0:
            self.clash(f"Too short: {m2(self.length)} leaves no room for the body between its ends", "length", "head", "tail")
            front, rear = max(front, rear + 1.0), rear
        self.body_x, self.body_l = (front + rear) / 2, front - rear         # the body's middle on the vehicle
        self.facts["length"] = self.body_l

    # ---- bogies, beams, axles
    def running(self) -> None:
        under, L = self.one("under"), self.length
        ends = {e: self.mod[e].support for e in ("front", "rear")}
        n, gap = F.COUNT[under], .12
        reach = self.half if n == 1 else self.half * n + gap * (n - 1) / 2         # half of what stands under one end
        face = {"front": L / 2, "rear": -L / 2}
        self.supports, self.rests = [], {e: face[e] + (1 if e == "front" else -1) * self.mod[e].deep for e in ends if ends[e] == "rests"}
        self.pivot = dict(self.rests)                                   # end -> x of what carries the body there
        self.pivots = None
        put = []                                                      # (x, bogies, turned, shared)
        if under.startswith("middle"):
            if "shared" in ends.values():
                self.clash("With one bogie in the middle no neighbour can share a bogie at its ends", "under", "front", "rear")
            shift = self.num("shift")
            x = shift if shift is not None else self.usual("shift") or 0.0
            self.pivot = {"middle": x, **self.rests}
            put.append((x, n, False, ""))
            if n == 1 and len(self.offsets) == 1 and not self.rests:
                self.clash("On one axle it would tip over", "under", "gear")
            if abs(x) + reach > L / 2 + 1e-6:
                self.clash(f"Too short for what is under it: {m2(abs(x) + reach - L / 2)} beyond the coupling", "shift", "length", "gear_base", "under", "gear")
        else:
            fix = {e: self.rests.get(e, face[e]) for e in ends if ends[e] in ("shared", "rests")}
            free = [e for e in ("front", "rear") if e not in fix]
            least = {e: self.reach[e] + reach + .05 for e in free}
            pivots = self.num("pivots")
            shift = self.num("shift")
            shift = shift if shift is not None else self.usual("shift") or 0.0
            if pivots is None:
                over = {e: max(self.over(), least[e] if not self.heads["head" if e == "front" else "tail"] else reach + .2) for e in free}
                x = {**fix, **{e: face[e] - (over[e] if e == "front" else -over[e]) + (shift if len(free) == 2 else 0.0) for e in free}}
            elif len(free) == 2:
                x = {"front": pivots / 2 + shift, "rear": -pivots / 2 + shift}
            elif free:
                x = {**fix, free[0]: fix["front"] - pivots if free[0] == "rear" else fix["rear"] + pivots}
            else:
                x = dict(fix)
            self.pivot, self.pivots = {e: round(x[e], 4) for e in ("front", "rear")}, x["front"] - x["rear"]
            for e in ("front", "rear"):
                if ends[e] != "rests":
                    put.append((x[e], n if ends[e] != "shared" else 1, e == "rear", e if ends[e] == "shared" else ""))
            for e in free:
                if abs(x[e]) + reach > L / 2 + 1e-6:
                    self.clash(f"The {'bogies stand' if n > 1 else 'bogie stands'} out at the {e}: {m2(abs(x[e]) + reach - L / 2)} beyond the coupling", "pivots", "shift", "length", "under", "gear")
            inner = [reach if ends[e] != "shared" else self.half for e in ("front", "rear") if ends[e] != "rests"]
            if len(inner) == 2 and self.pivots < sum(inner) + .1:
                self.clash(f"No room for its bogies: {m2(self.pivots)} from pivot to pivot, at least {m2(sum(inner) + .1)}", "pivots", "under", "gear", "length")
        for x, k, turned, shared in put:
            self._tree(x, k, "", turned, shared, 2 * self.half + gap)
        n = 0
        for i, s in enumerate(sorted((s for s in self.supports if s.kind == "bogie"), key=lambda s: -s.x)):
            names = tuple(f"set_{n + j + 1}" for j in range(len(s.axles)))
            n += len(names)
            self.supports[self.supports.index(s)] = replace(s, name=f"bogie_{i + 1}", sets=names)
        self.supports.sort(key=lambda s: (s.kind != "beam", -s.x))

    def over(self) -> float:
        """From a coupling's face to the pivot, as this sort of vehicle has it."""
        L, p = self.start.usual.get("length"), self.start.usual.get("pivots")
        if self.body.id == self.start.usual["body"] and L and p and self.one("under") == self.start.usual.get("under", self.f["under"].options[0].id):
            own = sum(F.module("end", self.start.usual.get(e, "screw")).support in ("own", "carries") for e in ("front", "rear"))
            return (L - p) / max(own, 1)
        return self.body.over

    def _tree(self, x, n, on, turned, shared, step) -> None:
        if n == 1:
            self.supports.append(Support("", "bogie", round(x, 4), on, self.offsets if not turned else tuple(-a for a in reversed(self.offsets)), (), turned, shared))
            return
        name = f"beam_{sum(s.kind == 'beam' for s in self.supports) + 1}"
        self.supports.append(Support(name, "beam", round(x, 4), on, turned=turned))
        for s in (1, -1):
            self._tree(x + s * step * n / 4, n // 2, name, turned, "", step)

    def bogies(self) -> list:
        return [s for s in self.supports if s.kind == "bogie"]

    def along(self) -> None:
        """What the body says when it knows how long it is; whether it stands clear of the wheels."""
        b, x = self.body, sorted(self.pivot.values(), reverse=True)
        self.facts["arm"] = self.mod["front"].deep if "front" in self.rests else 0.0
        self.facts.update(front_x=x[0] - self.body_x, rear_x=x[-1] - self.body_x)
        inner = self.inner()
        self.facts["low"] = max(0.0, inner[0] - inner[1] - .1) if inner else 0.0
        self.body_v = self.val("body", b)
        need = float(b.low(self.body_v))
        if need > self.facts["low"] + .02:
            self.clash(f"Its low part is {m2(need)} long, between the wheels there are {m2(self.facts['low'])}", "body_sunk", "pivots", "length", "under", "gear")
        if b.clear is not None and self.bogies() and float(b.clear(self.body_v)) < self.gear.high - 1e-6:
            self.clash(f"The {small(self.gear.label)} reaches {m2(self.gear.high)} above the rail, what is above it begins at {m2(float(b.clear(self.body_v)))}", "gear", "body_bed", "body_tank", "body_top", "body")
        need, there = float(b.room(self.body_v)), self.high - self.floor
        if there < need - 1e-6:
            self.clash(f"Too low: {m2(there)} from its floor to its top, it needs {m2(need)}", "body_top", "body_bed", "body")
        if self.gauge not in self.gear.gauges:
            names = dict(F.GAUGES)
            self.clash(f"The {small(self.gear.label)} is not made for this track ({small(names[self.gauge])})", "gear", "gauge")

    def inner(self) -> Optional[tuple]:
        """The stretch between the running gear under the two ends, on the vehicle: (front, rear); None with one bogie in the middle."""
        if "middle" in self.pivot:
            return None
        mid = sum(self.pivot.values()) / 2
        front = min([s.x - self.half for s in self.bogies() if s.x > mid] or [self.length / 2 - self.reach["front"]])
        rear = max([s.x + self.half for s in self.bogies() if s.x <= mid] or [-self.length / 2 + self.reach["rear"]])
        return front, rear

    # ---- things on the roof, under the floor, at the ends
    def things(self) -> None:
        self.puts = []
        for name in ("roof", "below", "front_on", "rear_on"):
            got = [(k, F.module("thing", i), own) for k, (i, own) in enumerate(entry(e) for e in self.listed(name))]
            got = [(k, m, with_usual(m, own)) for k, m, own in got if m is not None]
            for m in {q[1].id: q[1] for q in got}.values():
                n = sum(q[1] is m for q in got)
                if n > m.most:
                    self.clash(f"{m.label}: at most {m.most}", name, entry=(name, max(k for k, q, _o in got if q is m)))
            if name in ("front_on", "rear_on"):
                sign, x = (1, self.length / 2 - self.reach["front"]) if name == "front_on" else (-1, -self.length / 2 + self.reach["rear"])
                for k, m, own in got:
                    v = values(m, own, {**self.facts, "end": "front" if sign > 0 else "rear", "end_z": self.mod["front" if sign > 0 else "rear"].height[2]})
                    self.puts.append(Put(name, k, m, v, x, 0.0, m.tonnes(v)))
                continue
            if name == "roof":
                free = [(a + self.body_x, b + self.body_x) for a, b in self.body.roof(self.body_v)]
            else:
                free = self.free_below()
            vals = [self.fit(m, own, free, len(got)) for _k, m, own in got]
            hang = float(self.body.belly(self.body_v))
            for (k, m, own), v in zip(got, vals):
                if name == "below" and m.high(v) > hang + 1e-6:
                    self.clash(f"{m.label}: it hangs {m2(m.high(v))} below the floor, there are {m2(hang)}" if hang > 0 else f"{m.label}: there is no room under this floor", name, "body", entry=(name, k))
            places, bad, most = pack([m.room(v) for (_k, m, _o), v in zip(got, vals)], free, .08) if got else ([], -1, 0)
            while places is None:                                     # what finds no place is said, the rest stands where it can
                k, m, _o = got.pop(bad)
                room = m.room(vals.pop(bad))
                self.clash(f"{m.label}: no room {'on the roof' if name == 'roof' else 'under the floor'}, it needs {m2(room)}", name, entry=(name, k))
                places, bad, most = pack([m.room(v) for (_k, m, _o), v in zip(got, vals)], free, .08) if got else ([], -1, 0)
            for (k, m, _o), v, x in zip(got, vals, places):
                self.puts.append(Put(name, k, m, v, x, self.roof_z if name == "roof" else 0.0, m.tonnes(v)))

    def fit(self, m, own, free, n):
        """The thing's values; its automatic length as long as there is room, up to what it likes."""
        if m.grow and own.get(m.grow) is None:
            f = next(f for f in m.fields if f.id == m.grow)
            room = max([a - b for a, b in free] or [0.0]) / max(1, n) - .08
            own = {**own, m.grow: f.on_step(min(m.likes or f.hi, room), math.floor)}
        return values(m, own, self.facts)

    def free_below(self) -> list:
        """The stretches under the floor beside its low part."""
        got = self.inner()
        if got is None or got[0] - got[1] < .3:
            return []
        low, mid = float(self.body.low(self.body_v)), self.body_x
        return [(a, b) for a, b in ((got[0], mid + low / 2), (mid - low / 2, got[1])) if a - b > .3] if low > 0 else [got]

    # ---- the load
    def loaded(self) -> None:
        self.stands = []
        bays = [replace(b, x0=b.x0 + self.body_x, x1=b.x1 + self.body_x, pin=b.pin + self.body_x if b.pin else 0.0) for b in self.body.bays(self.body_v)]
        self.bays, self.pins = bays, []
        bodies = [(k, e) for k, e in enumerate(self.listed("carries")) if not self.f["carries"].wrong(e)] if "carries" in self.f else []
        for k, e in bodies:                                           # first what has a place of its own
            if e.get("at") is not None:
                self._carry(bays, None, None, k, e)
        bays = self._free(bays)
        left = [b.x0 for b in bays]
        mine = [[] for _ in bays]                                     # per bay: (length, "loads" | "carries", …)
        if "loads" in self.f:
            for k, e in enumerate(self.listed("loads")):
                i, own = entry(e)
                m = F.module("load", i)
                v = values(m, with_usual(m, own), self.facts)
                lx, ly, lz = m.size(v)
                self._in(bays, left, mine, m.on, lx, ly, m.gap, (k, m, v, own.get("tonnes")), "loads", m.label, lz)
            for k, e in bodies:
                if e.get("at") is None:
                    self._carry(bays, left, mine, k, e)
        fixed = [p for p in self.stands]
        for b, got in zip(bays, mine):
            total = sum(q[0] for q in got) + sum(q[1] for q in got[:-1])
            x = b.x0 - (b.x0 - b.x1 - total) / 2                       # together in the middle of their place
            for lx, gap, what, more in got:
                if what == "loads":
                    k, m, v, t = more
                    self.puts.append(Put("loads", k, m, v, x - lx / 2, b.z, t if t is not None else -m.full))
                else:
                    fixed.append(self._stand(*more, x - lx / 2, b))
                x -= lx + gap
        self.stands = sorted(fixed, key=lambda s: s.k)

    def _free(self, bays) -> list:
        """What is left of the bays beside the things that have a place of their own, 0.30 m between."""
        out = []
        for b in bays:
            x = b.x0
            for s in sorted((s for s in self.stands if s.at[2] == b.z), key=lambda s: -s.mid):
                if x - (s.mid + s.length / 2 + .3) > .05:
                    out.append(replace(b, x0=x, x1=s.mid + s.length / 2 + .3))
                x = min(x, s.mid - s.length / 2 - .3)
            if x - b.x1 > .05:
                out.append(replace(b, x0=x))
        return out

    def _in(self, bays, left, mine, tag, lx, ly, gap, more, what, label, lz) -> None:
        fits = [i for i, b in enumerate(bays) if tag in b.takes]
        k = more[0]
        if not fits:
            some = any(tag in b.takes for b in self.bays)
            self.clash(f"{label}: no room, something else stands there" if some else f"{label}: this wagon has no place for it", what, "body", entry=(what, k))
            return
        under = [i for i in fits if not bays[i].high or lz <= bays[i].high + 1e-6]
        if not under:
            self.clash(f"{label}: {m2(lz)} high, there is {m2(max(bays[i].high for i in fits))} above the deck", what, "body", entry=(what, k))
            return
        fits = under
        slim = [i for i in fits if not bays[i].strict or ly <= bays[i].width + 1e-6]
        if not slim:
            self.clash(f"{label}: {m2(ly)} wide, between the sides there are {m2(max(bays[i].width for i in fits))}", what, "body", entry=(what, k))
            return
        ok = [i for i in slim if left[i] - bays[i].x1 >= lx - 1e-6]
        if not ok:
            free = max(max(0.0, left[i] - bays[i].x1) for i in slim)
            self.clash(f"{label}: no room, it is {m2(lx)} long and {m2(free)} {'are' if free else 'is'} free", what, "length", entry=(what, k))
            return
        i = ok[0]
        left[i] -= lx + gap
        mine[i].append((lx, gap, what, more))

    def _carry(self, bays, left, mine, k, e) -> None:
        if "model" in e:
            (lx, ly, lz), t, tag, name, zero, pin = e["size"], float(e.get("tonnes", 0.0)), "model", e["model"][:40] or "The model", 0.0, None
        else:
            sp = e["vehicle"]
            d = SP.design_of(sp)
            try:
                s = d.size(sp)
                hitch = SP.trait(sp, "hitch")
            except Exception:                                         # noqa: BLE001 - a text of a newer app: it is said, not raised
                self.clash("The vehicle on it cannot be read by this app", "carries", entry=("carries", k))
                return
            lx, ly, lz, t, name = s.length, s.width, s.height, weight_of(sp), d.title
            tag = "semi" if hitch is not None and hitch[0] == "fifth_wheel" else "vehicle"
            zero, pin = -(s.front + s.rear) / 2, hitch[1] if tag == "semi" else None       # its zero from its middle
        more = (k, e, zero, (lx, ly, lz), t, pin)
        if e.get("at") is None:
            if tag == "semi" and e.get("turned") and any(b.pin for b in bays):
                self.clash(f"{name}: its king pin stands at the front of this wagon: turn the wagon", "carries", entry=("carries", k))
                return
            self._in(bays, left, mine, tag, lx, ly, .3, more, "carries", name, lz)
            return
        x = float(e["at"])
        ok = [b for b in bays if tag in b.takes and b.x0 >= x + lx / 2 - 1e-6 and b.x1 <= x - lx / 2 + 1e-6 and (not b.strict or ly <= b.width + 1e-6) and (not b.high or lz <= b.high + 1e-6)]
        if not ok:
            self.clash(f"{name}: it does not fit there, {m2(lx)} long, {m2(ly)} wide and {m2(lz)} high", "carries", entry=("carries", k))
        elif any(abs(q.mid - x) < (q.length + lx) / 2 - 1e-6 and q.at[2] == ok[0].z for q in self.stands):
            self.clash(f"{name}: something else stands there", "carries", entry=("carries", k))
        else:
            self.stands.append(self._stand(*more, x, ok[0], False))

    def _stand(self, k, e, zero, size, t, pin, x, bay, free=True) -> Stands:
        turned = bool(e.get("turned", False))
        if pin is not None and bay.pin:
            way = -1 if turned else 1
            if free:                                                  # its pin where the stand usually is, as far as the bay lets it
                x = max(bay.x1 + size[0] / 2, min(bay.x0 - size[0] / 2, bay.pin - way * (pin[0] + zero)))
            at = x + way * (pin[0] + zero)
            on = bay.z if self._sunk(at) else self.floor
            self.pins.append((round(at, 3), on))
            self.facts["stand_z"] = round(bay.z + float(pin[2]) - on, 3)
        return Stands(k, e, (x + (-zero if turned else zero), 0.0, bay.z), turned, *size, t, x)

    def _sunk(self, x) -> bool:
        """Is the body's low part there."""
        return abs(x - self.body_x - (self.facts["front_x"] + self.facts["rear_x"]) / 2) < float(self.body.low(self.body_v)) / 2

    # ---- tags
    def needs(self) -> None:
        have = {n: m for n, m in self.mod.items()}
        rows = [("body", self.body), *have.items(), *((p.field, p.module) for p in self.puts)]
        tags = {t for _n, m in rows for t in m.gives} | {f"end:{t}" for t in self.body.gives}
        for n, m in rows:
            for tag, why in m.needs:
                if (tag[1:] in tags) if tag.startswith("-") else (tag not in tags):
                    self.clash(why, n, *(("body",) if n != "body" else ("head", "tail", "gear", "front", "rear")))

    # ---- weight
    def weigh(self) -> None:
        g = self.gear
        self.gear_t = {s.name: g.tonnes(self.val("gear", g)) for s in self.bogies()}
        beam = F.module("shape", "beam")
        self.gear_t |= {s.name: beam.tonnes(values(beam, {}, {**self.facts, "spread": 2.0})) for s in self.supports if s.kind == "beam"}
        rest = [(self.body_x + s * (self.body_l + self.heads[n]) / 2, self.mod[n].tonnes(self.val(n, self.mod[n], end="front" if s > 0 else "rear"))) for n, s in (("head", 1), ("tail", -1))]
        rest += [(s * (self.length - self.reach[e]) / 2, self.mod[e].tonnes(values(self.mod[e], {}, {**self.facts, "end": e, "end_z": self.mod[e].height[2]}))) for e, s in (("front", 1), ("rear", -1))]
        rest += [(p.x if p.field == "loads" else p.x - p.module.room(p.v) / 2 if p.field in ("roof", "below") else p.x, p.tonnes) for p in self.puts if p.field != "loads"]
        body = self.body.tonnes(self.body_v)
        if not self._raw and self.start.tare and self.body.id == self.start.usual["body"]:
            body = max(.2 * body, body * known(self.sp["design"], self.sp["kind"]))
        self.tare = body + sum(t for _x, t in rest) + sum(self.gear_t.values())
        only = self.bogies()                                     # uneven axles in the frame itself: its builder puts the weight over their middle
        off = round(sum(only[0].axles) / len(only[0].axles), 6) if len(only) == 1 else 0.0
        self.points = [(self.body_x + (off * self.tare / body if off and body > 0 else 0.0), body), *rest]
        # the load: what was said stands, the rest is as heavy as the axles allow
        said, free = [], []
        self.holds = float(self.body.holds(self.body_v)) if self.body.holds is not None else 0.0
        if self.body.holds is not None:
            v = self.num("load")
            v = v if v is not None else self.usual("load")
            said, free = ([(self.body_x, float(v))], []) if v is not None else ([], [(self.body_x, self.holds)])
        for p in self.puts:
            if p.field == "loads":
                (said if p.tonnes >= 0 else free).append((p.x, abs(p.tonnes)))
        said += [(s.mid, s.tonnes) for s in self.stands]
        share = self.allowed(said, free) if free else 1.0
        if share < 1.0:
            free = [(x, math.floor(t * share * 10 + 1e-6) / 10) for x, t in free]
            self.puts = [replace(p, tonnes=-math.floor(-p.tonnes * share * 10 + 1e-6) / 10) if p.field == "loads" and p.tonnes < 0 else p for p in self.puts]
        self.puts = [replace(p, tonnes=abs(p.tonnes)) for p in self.puts]
        self.cargo = [*said, *free]
        self.load = sum(t for _x, t in self.cargo)
        self.gross = self.tare + self.load
        self.facts["fill"] = round(min(1.0, self.load / self.holds) * 20) / 20 if self.holds else 0.0
        self.facts["loaded"] = "yes" if self.load > 0 else "no"
        if self.holds and self.load > self.holds + 1e-6:
            self.clash(f"It holds at most {self.holds:g} t of this, not {self.load:g} t", "load", "body")
        self.axle_t, self.push = self.forces()
        most = max(self.axle_t.values(), default=0.0)
        if most > self.gear.load + .05:
            text = f"{most:.1f} t on an axle, the {small(self.gear.label)} carries at most {self.gear.load:g} t"
            self.clash(text if self.load else f"Too heavy for its wheels: {text}", *(("load", "loads", "carries") if self.load else ()), "gear", "under", "length", "below", "roof")
        if min([*self.axle_t.values(), *self.push.values()], default=0.0) < -.01:
            self.clash("Its load stands so far to one end that the other end lifts", "loads", "carries", "pivots")

    def allowed(self, said, free) -> float:
        """Which share of the free load the axles allow."""
        a, _p = self.forces(cargo=said)
        b, _p = self.forces(cargo=[*said, *free])
        most = [(self.gear.load - a[n]) / (b[n] - a[n]) for n in a if b[n] - a[n] > 1e-9]
        return max(0.0, min([1.0, *most]))

    def forces(self, more: Optional[dict] = None, cargo=None) -> tuple:
        """({set_1: tonnes on that axle, …}, {"front": tonnes it puts on the neighbour there, …}). ``more`` = what a neighbour puts on this one:
        {"rear": 21.0}. Without it an end that shares its bogie is taken as in a row of the same vehicles."""
        points = [*self.points, *(self.cargo if cargo is None else cargo)]
        face = {"front": self.length / 2, "rear": -self.length / 2}
        given = dict(more or {})
        for e, t in given.items():
            if self.mod[e].support == "carries":
                points.append((face[e] - (1 if e == "front" else -1) * self.mod[e].deep, t))
        total, moment = sum(t for _x, t in points), sum(x * t for x, t in points)
        at = self.pivot
        on = {}
        if "middle" in at and len(at) == 1:
            on["middle"] = (total, moment - total * at["middle"])
        else:
            (e1, x1), (e2, x2) = sorted(at.items(), key=lambda q: -q[1])[:2]
            r1 = (moment - total * x2) / (x1 - x2) if x1 - x2 > 1e-6 else total / 2
            on = {e1: (r1, 0.0), e2: (total - r1, 0.0)}
        push = {e: on[e][0] for e in self.rests if e in on}
        out = {}
        for s in self.bogies():
            if s.shared:
                t, turn = on[s.shared][0], 0.0
                t += given.get(s.shared, t if more is None else 0.0)
            else:
                top = s                                               # the end it belongs to is the one its uppermost beam stands at, not the one it is nearest to
                while top.on:
                    top = next(q for q in self.supports if q.name == top.on)
                e = "middle" if "middle" in on else min((q for q in on if q not in push), key=lambda q: abs(at[q] - top.x))
                t, turn = on[e][0] / F.COUNT[self.one("under")], on[e][1]
                if e == "middle" and s.on:                            # two under a beam share a weight that stands to one side
                    dx = s.x - at[e]
                    t, turn = t + turn / (2 * dx), 0.0
                b = s
                part = 1.0
                while b.on:                                           # its share of the beams it is under
                    b = next(q for q in self.supports if q.name == b.on)
                    t += self.gear_t[b.name] / (F.COUNT[self.one("under")] * part)
                    part /= 2
            t += self.gear_t[s.name]
            m = round(sum(s.axles) / len(s.axles), 6)             # not 0 when the axles of a stiff frame stand unevenly
            square = sum((a - m) ** 2 for a in s.axles)
            for a, name in zip(s.axles, s.sets):
                out[name] = t / len(s.axles) + ((turn - t * m) * (a - m) / square if square > 1e-9 else 0.0)
        return out, push

    # ---- what others ask
    def value(self, name: str):
        """What a choice comes to."""
        got = {"length": self.length, "pivots": round(self.pivots, 3) if self.pivots is not None else None, "shift": 0.0, "load": self.load, "speed": self.speed, "power": self.power, "pull": self.pull}
        f = self.f.get(name)
        if f is None:
            return self.sp.get(name)
        if f.sort == "one":
            return self.one(name)
        if f.sort == "text":
            v = self.sp.get(name)
            return v if v and f.takes(v) else words.automatic(self.sp) if name == "number" else None
        if f.sort == "number":
            v = self.num(name)
            u = self.usual(name)
            return v if v is not None else got[name] if name in got and not (name == "shift" and u) else u
        if name == "loads":
            return [[p.module.id, {**(entry(self.listed("loads")[p.k])[1]), "tonnes": round(p.tonnes, 1)}] for p in sorted((p for p in self.puts if p.field == "loads"), key=lambda p: p.k)]
        return self.listed(name)

    @property
    def speed(self) -> float:
        """km/h: as this sort of vehicle goes, never faster than its wheels are made for."""
        v = self.num("speed")
        return v if v is not None else min(self.gear.speed, self.usual("speed") or self.gear.speed)

    @property
    def power(self) -> float:
        v = self.num("power")
        return (v if v is not None else float(self.usual("power") or 0.0)) if self.motors else 0.0

    @property
    def pull(self) -> float:
        """kN at the start; without a number a quarter of the weight on the driven axles."""
        v = self.num("pull")
        v = v if v is not None else self.usual("pull")
        return (float(v) if v is not None else round(self.driven_t() * 9.81 * .25)) if self.motors else 0.0

    def driven_t(self) -> float:
        """Tonnes on the axles with a motor."""
        return sum(self.axle_t[n] for s in self.bogies() for k, n in enumerate(s.sets) if self.motor(s, k))

    def motor(self, s, k) -> bool:
        return (len(s.axles) - 1 - k if s.turned else k) in self.motors

    @property
    def bend(self) -> float:
        """The smallest radius it takes, metres."""
        own = [self.gear.bend, *(self.mod[e].bend for e in ("front", "rear"))]
        same = self.body.id == self.start.usual["body"] and self.gear.id == self.usual("gear")
        return max(own) if not (same and self.start.bend) else self.start.bend

    def swing(self, radius: float) -> tuple:
        """How far it reaches out of the track's middle line in a bend beside its own width: (to the inside, to the outside), metres."""
        at = sorted(self.pivot.values(), reverse=True)
        a = at[0] - at[-1] if len(at) > 1 else 0.0
        p = self.offsets[0] - self.offsets[-1] if self.bogies() else 0.0
        inside = (a * a + p * p) / (8 * radius)
        return max(0.0, inside), max(0.0, *(self.off(e, radius) for e in ("front", "rear")))

    def required_width(self, radius: Optional[float] = None) -> float:
        """The width of the room it takes, the track's middle line in its middle, metres: in a bend its middle goes inwards, the ends of its bodywork outwards."""
        if radius is None:
            return self.outline(raised=False)[0]
        return self.outline(raised=False)[0] + 2 * max(self.swing(radius)[0], *(self.off(e, radius, self.reach[e]) for e in ("front", "rear")))

    def off(self, end: str, radius: float, less: float = 0.0) -> float:
        """How far the middle of a coupling stands to the outside of the track's middle line in a bend; to the inside is negative. ``less`` = that
        much before the coupling's face (the bodywork's end: a buffer is narrow)."""
        at = sorted(self.pivot.values(), reverse=True)
        a = at[0] - at[-1] if len(at) > 1 else 0.0
        p = self.offsets[0] - self.offsets[-1] if self.bogies() else 0.0
        n = self.length / 2 - at[0] if end == "front" else at[-1] + self.length / 2
        n = max(0.0, n - less)
        return n * (n + a) / (2 * radius) - p * p / (8 * radius)

    def outline(self, raised: bool = True) -> tuple:
        """(widest, highest) with what stands on it, metres. ``raised=False``: with its pantographs down."""
        wide, high = self.wide, max(self.high, self.floor)
        high += max(float(self.mod[n].over(self.val(n, self.mod[n], end=e))) for n, e in (("head", "front"), ("tail", "rear")))        # a box on a cab's roof
        for p in self.puts:
            if p.field == "loads":
                _l, w, h = p.module.size(p.v)
                wide, high = max(wide, w), max(high, p.z + h)
            elif p.field == "roof":
                high = max(high, p.z + (p.module.high(p.v) if raised or not p.module.power else min(.70, p.module.high(p.v))))
        for s in self.stands:
            wide, high = max(wide, s.width), max(high, s.at[2] + s.height)
        return wide, high

    def size(self) -> Size:
        w, h = self.outline()
        return Size(-self.length / 2, self.length / 2, w, h, special=True)       # (the road's limits are not the railway's: ``consist.fits``)

    def waist(self) -> float:
        return self.facts["waist"]

    def coupling(self) -> dict:
        return {}

    def doors(self) -> list:
        """(x on the vehicle, width, the floor's height) of the doors on each side."""
        return [(x + self.body_x, w, z) for x, w, z in self.body.doors(self.body_v)]

    def axle_list(self) -> list:
        y = self.gauge / 2 + RAIL
        return [Axle(s.x + a, y, self.wheel_r, .135, {"L": n, "R": n}, driven=self.motor(s, k)) for s in self.bogies() for k, (a, n) in enumerate(zip(s.axles, s.sets))]

    def pieces(self) -> list:
        """Every shape in its place."""
        many = "s" if len(self.bogies()) > F.MANY else ""
        self.facts["stand_x"] = round(self.pins[0][0] - self.body_x, 3) if self.pins else 0.0
        out = [Piece(self.body, self.val("body", self.body), (self.body_x, 0.0, 0.0), kind="body")]
        for n, e, s in (("head", "front", 1), ("tail", "rear", -1)):
            m = self.mod[n]
            if m.make is not None:
                out.append(Piece(m, self.val(n, m, end=e, end_z=self.mod[e].height[2], reach=self.reach[e]), (self.body_x + s * self.body_l / 2, 0.0, 0.0), (s, s), kind="head"))
            m = self.mod[e]
            if m.make is not None:
                out.append(Piece(m, values(m, {}, {**self.facts, "end": e, "end_z": m.height[2], "reach": m.reach}), (s * self.length / 2, 0.0, 0.0), (s, s), kind="end"))
            if self.sp["kind"] == "rail_tram" and m.support in ("rests", "carries"):       # what one body of a tram stands on the other with
                j = F.module("shape", "tram_joint")
                out.append(Piece(j, values(j, {}, {**self.facts, "reach": m.reach, "carries": m.support == "carries"}), (s * self.length / 2, 0.0, 0.0), (s, s), kind="end"))
        wheels, beam = F.module("shape", "wheelset"), F.module("shape", "beam")
        for s in self.supports:
            turn = (-1, -1) if s.turned else (1, 1)
            if s.kind == "beam":
                under = [q.x for q in self.supports if q.on == s.name]
                out.append(Piece(beam, values(beam, {}, {**self.facts, "spread": round(max(under) - min(under), 3)}), (s.x, 0.0, 0.0), turn, s.name, "beam"))
                continue
            out.append(Piece(self.gear, self.val("gear", self.gear), (s.x, 0.0, 0.0), turn, s.name, "bogie" + many))
            for k, (a, n) in enumerate(zip(s.axles, s.sets)):               # (a metro's or tram's rear motor stands half a turn round: its axle with the gear wheel and disc too)
                out.append(Piece(wheels, values(wheels, {}, {**self.facts, "driven": bool(self.motor(s, k))}), (round(s.x + a, 4), 0.0, self.wheel_r),
                                 (-1, -1) if self.gear.full and a < 0 else (1, 1), node=n, kind="set" + many))
        for p in self.puts:
            s = -1 if p.field == "rear_on" else 1
            out.append(Piece(p.module, p.v, (p.x, 0.0, p.z), (s, s), kind="load" if p.field == "loads" else "thing",
                             says=words.piece({**p.v.says, "number": p.v.says.get("number") or words.container(self.sp, p.k)}) if p.v.says else ()))
        for x, z in self.pins:
            m = F.module("shape", "stand")
            out.append(Piece(m, values(m, {}, self.facts), (x, 0.0, z), kind="stand"))
        return out


def weight_of(sp: dict) -> float:
    """Tonnes of a road vehicle as it stands on a wagon: what its layout says, else about what one of its length weighs."""
    d = SP.design_of(sp)
    lay = d.frame.layout(sp) if d.frame is not None else None
    for name in ("gross", "weight", "total"):
        got = getattr(lay, name, None)
        got = got() if callable(got) else got
        if isinstance(got, (int, float)):
            return float(got)
    if isinstance(getattr(lay, "empty", None), (int, float)) and isinstance(getattr(lay, "load", None), (int, float)):
        return float(lay.empty + lay.load)
    group = SP.get(sp["kind"]).group
    return round({"car": .33, "van": .45, "trailer": .55}.get(group, .95) * d.size(sp).length, 1)


def known(design: str, kind: str) -> float:
    """By how much the body of this sort is heavier than its module says, so that a new vehicle weighs what the real one does."""
    got = F._RAW.get(design)
    if got is None:
        sp = F.FRAME.read({"kind": kind, "design": design})
        lay = Layout(sp, raw=True)
        rest = lay.tare - lay.points[0][1]
        got = F._RAW[design] = max(.05, (lay.start.tare - rest) / max(lay.points[0][1], 1e-6))
    return got
