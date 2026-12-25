"""Where everything on a truck goes, and what does not fit (task 0883a; no Blender).

``layout(sp)`` works a truck out from its choices: the frame's height, the axles' places, how long the body and the frame behind the last
axle are, the free stretches of the frame's sides between the wheels and what hangs in them, what stands behind the cab, at the rear and
on the cab, and what it weighs. ``Layout.clashes`` = what does not go together, each one sentence.

``change`` keeps what was chosen last; what can give way moves, shrinks or goes, and it says what went. Metres and tonnes.

Sizes read at their source on 25 Dec 2026: Volvo Trucks' model range sheets (wheelbases, frame behind the last axle, own weights, where a
body begins; ``chassis/axle_sets.py`` names each) and Directive 96/53/EC, Annex I (weights by axles).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Optional

from . import spec as SP, truck_frame as F
from .kit import Axle
from .spec import Size, entry

GAP = .05                               # metres between the cab's back wall and a body (the Volvo sheets' "front clearance of 50 mm")
BOGIE = 1.37                            # metres between two rear axles (Volvo: overall length = front + wheelbase + 1.37 + frame behind)
SHARE = .42                             # the frame behind the last axle as a share of the wheelbase, when nothing is said
BESIDE = .04                            # metres between two things on the frame's side
ROUND = .13                             # what a wheel with its mudguard takes beyond the tyre, along the frame
TAIL = .22                              # the last metres of the frame: lamps and underrun bar
FIFTH = .175                            # the fifth wheel's plate above the frame
TURN = 2.04                             # metres from the king pin to the farthest point of a trailer's front (Directive 96/53/EC, Annex I 4.4)
FRONT_AXLE = 9.0                        # tonnes on a steered front axle (Volvo FMX 8 x 4 tridem: 9 t by design, 8 t on the road)
ALLOWED = {2: 18.0, 3: 26.0, 4: 32.0}   # tonnes by the number of axles (Directive 96/53/EC, Annex I 2.3)
FIVE = None                             # five axles: the directive says nothing; None = what the axles are built for
RULES = 1                               # raise it when a rule here changes what an automatic number comes to

# what gives way first when two choices do not go together
GIVE = ("side", "front", "roof", "rear", "behind", "right", "left", "load", "overhang", "wheelbase", "height", "springs", "tyre", "twins", "body_length",
        "crane_at", "axles", "crane", "bonnet", "cab", "body", "permit")


@dataclass
class Clash:
    text: str
    fields: tuple                       # the choices it is about
    entry: Optional[tuple] = None       # (field, number in its list) of a thing that found no place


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


def plain(text: str) -> str:
    return text[:1].lower() + text[1:]


def m2(x: float) -> str:
    return f"{x:.2f} m"


class Layout:
    """One truck worked out."""
    def __init__(self, sp: dict):
        self.sp, self.clashes, self.puts = sp, [], []
        self.said: dict = {}                                         # what automatic numbers come to
        fs = F.fields(sp)
        for f in fs:
            v = sp.get(f.id)
            if v is None and f.sort != "one":
                continue
            if v is not None and not f.takes(v):
                self.clash(f"{f.label}: '{v}' is not known" if f.sort != "number" else f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}, not {v}", f.id)
        self.f = {f.id: f for f in fs}
        self.cab, self.body, self.crane = F.cab_of(sp), F.body_of(sp), F.crane_of(sp)
        self.axles = F.module("axles", self.one("axles")) or F.modules("axles")[0]
        self.tractor = "fifth" in self.body.gives
        self.wheels()
        self.seam = self.cab.seam(self.cab_values())
        self.drop = self.frame_z - self.seam.frame                   # the cab stands with the frame
        self.lengthwise()
        self.sides()
        self.cab_things()
        self.rear_things()
        self.needs()
        self.weigh()
        self.trailer()

    # ------------------------------------------------------------------ small things
    def one(self, i: str) -> str:
        """The option chosen, or the first when there is none that is known."""
        f, v = self.f.get(i), self.sp.get(i)
        return "" if f is None else v if f.takes(v) and v is not None else F.first(f)

    def num(self, i: str) -> Optional[float]:
        f, v = self.f.get(i), self.sp.get(i)
        return float(v) if f is not None and v is not None and f.takes(v) else None

    def many(self, i: str) -> tuple:
        """(the entries, were they chosen) – else the usual ones of cab, body and permit."""
        f, v = self.f[i], self.sp.get(i)
        if v is not None and f.takes(v):
            return [entry(e) for e in v], True
        got = [entry(e) for src in (self.cab.usual, self.body.usual) for e in src.get(i, ())]
        known = [e for e in got if f.option(e[0])]
        return [e for k, e in enumerate(known) if e[0] not in [x[0] for x in known[:k]]], False

    def clash(self, text: str, *fields, entry=None) -> None:
        self.clashes.append(Clash(text, fields, entry))

    def own(self, prefix: str, m) -> dict:
        return {f.id: self.sp.get(f"{prefix}_{f.id}") if f.takes(self.sp.get(f"{prefix}_{f.id}")) and self.sp.get(f"{prefix}_{f.id}") is not None else F.first(f) for f in m.fields}

    # ------------------------------------------------------------------ wheels, height
    def wheels(self) -> None:
        r, w, rim = F.TYRES[self.one("tyre")]
        self.tyre = (r, w, rim)
        self.axle_z = round(r * .978, 4)                             # it stands on a flattened tyre
        self.frame_z = round(self.axle_z + {"low": .44, "normal": .52, "high": .56}[self.one("height")], 4)
        c = self.cab
        if not c.tyre[0] <= r <= c.tyre[1]:
            self.clash(f"{self.one('tyre')} tyres are too {'large' if r > c.tyre[1] else 'small'} for the wheel arches of this cab", "tyre", "cab")
        for low, want in (("low", "air"),):
            if self.one("height") == low and self.one("springs") != want:
                self.clash("A low frame needs air springs", "height", "springs")
        if self.axles.front_driven and self.one("height") == "low":
            self.clash("A driven front axle does not fit under a low frame", "height", "axles")
        self.kind = {"twin": (2 * w + .03, True, w), "single": (w, False, w), "wide": (.385, False, .385)}[self.one("twins")]
        if self.one("twins") == "wide" and r < .49:
            self.clash("There are no wide single tyres as small as these", "twins", "tyre")
        if self.one("twins") == "single" and self.axles.count > 1 and w < .28 and self.axles.count > 2:
            self.clash("Single tyres this small do not carry more than two axles' load", "twins", "tyre", "axles")

    def facts(self, **more) -> dict:
        r, w, rim = self.tyre
        got = {"frame_z": self.frame_z, "axle_z": self.axle_z, "tyre_r": r, "tyre_w": w, "rim_r": rim, "rim": self.one("rim"), "tread": self.one("tread"),
               "springs": self.one("springs"), "doors": self.one("doors"), "cab_size": self.one("cab")}
        if hasattr(self, "seam"):
            got.update(cab_back=self.seam.back, cab_roof=self.seam.roof + self.drop, cab_width=self.seam.width)
        for n in ("gap", "wide", "bed"):
            if hasattr(self, n):
                got[n] = getattr(self, n)
        return {**got, **more}

    def cab_values(self):
        own = {**self.own("cab", self.cab), }
        v = F.values(self.cab, own, self.facts())
        return F.Values(self.cab, {**v._got, "cab_size": self.one("cab"), "bonnet": self.one("bonnet") if self.cab.bonnets else "", "doors": self.one("doors")})

    # ------------------------------------------------------------------ along the truck
    def lengthwise(self) -> None:
        A, s = self.axles, self.seam
        if s.frame + self.cab.lift[0] - 1e-6 > self.frame_z or self.frame_z > s.frame + self.cab.lift[1] + 1e-6:
            self.clash(f"This cab does not stand on a frame {m2(self.frame_z)} high: from {m2(s.frame + self.cab.lift[0])} to {m2(s.frame + self.cab.lift[1])}", "height", "tyre", "cab")
        # behind the cab
        x, self.behind = s.back, []
        got, chosen = self.many("behind")
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            v = F.values(t, own, self.facts(gap=0.0))
            room = t.room(v)
            if not chosen and self.tractor is False and room > 0:      # (what is usual behind a tractor's cab stands in a body's way)
                continue
            self.behind.append((t, k, own, x))
            x -= room
        crane, self.crane_x, self.bed_split = self.crane, None, None
        self.crane_v = F.values(crane, self.own("crane", crane), self.facts()) if crane else None
        place = self.one("crane_at") if crane else ""
        room = crane.room(self.crane_v) if crane else 0.0
        if place == "behind_cab":
            self.crane_x = x - .02
            x -= room + .04
        tail = room + .04 if place == "rear" else 0.0
        middle = room + .04 if place == "middle" else 0.0
        front = self.body_front = round(x - GAP, 4)
        last = A.rear[-1][0]
        lo, hi = A.wheelbase
        least, share, most = A.overhang
        wb, ov, L = self.num("wheelbase"), self.num("overhang"), self.num("body_length")
        if self.tractor:
            if not A.tractor:
                self.clash(f"There is no {A.label} with a fifth wheel", "axles", "body")
            lo, hi = A.tractor or A.wheelbase
            wb = wb or min(hi, max(lo, 3.8 if A.count == 2 else 3.5))
            wheel = -wb + (.58 if len(A.rear) == 1 else .25 + (last / 2))
            if self.num("wheelbase") is None:                          # what stands behind the cab asks for a longer one
                more = 1.15 - (x - wheel)
                if more > 0:
                    wb = min(hi, math.ceil((wb + more) / .05) * .05)
                    wheel = -wb + (.58 if len(A.rear) == 1 else .25 + (last / 2))
            ov = ov if ov is not None else .92
            self.fifth_x, end = round(wheel, 4), -wb + last - ov
            self.bed, self.gap = 0.0, round(x - self.fifth_x, 4)
            if self.gap < 1.15 - 1e-6:
                self.clash(f"Between what stands behind the cab and the fifth wheel {m2(max(0, self.gap))} are left; a trailer needs 1.15 m", "behind", "crane", "crane_at", "wheelbase", "cab", "body")
            if ov > 1.45:
                self.clash(f"Behind the last axle of a tractor the frame is at most 1.45 m long, not {m2(ov)}", "overhang", "body")
        else:
            l0, l1, step, usual = self.body.length
            fixed = front - tail - middle

            def ends(w, o):
                return fixed - (-w + last - o)                         # the body's length with this wheelbase and overhang
            top = min(most, share * hi)
            if L is None and wb is None:
                L = min(max(usual, l0, ends(lo, least)), l1, ends(hi, min(top, share * hi)))
                if self.sp.get("permit") != "yes":
                    L = min(L, SP.LEGAL["length"] - (s.front - fixed) - self.rear_room())
                L = l0 + max(0, math.floor((L - l0) / step + 1e-6)) * step
            if L is not None:
                need = L - fixed + last                                # wheelbase + overhang
                if wb is None:
                    want = need - ov if ov is not None else need / (1 + SHARE)
                    wb = min(hi, max(lo, round(want / .05) * .05))
                    if ov is None and need - wb < least:
                        wb = max(lo, math.floor((need - least) / .05 + 1e-6) * .05)
                    if ov is None and need - wb > min(most, share * wb):
                        wb = min(hi, math.ceil(need / (1 + share) / .05 - 1e-6) * .05)
                ov2 = need - wb
                if ov is not None and abs(ov2 - ov) > .051:
                    self.clash(f"A {plain(self.body.label)} of {m2(L)} ends {m2(max(0, ov2))} behind the last axle, the frame {m2(ov)}", "overhang", "body_length", "wheelbase", "axles")
                ov = ov2
            else:
                ov = ov if ov is not None else max(least, min(most, SHARE * wb))
                L = l0 + math.floor((min(l1, max(l0, ends(wb, ov))) - l0) / step + 1e-6) * step
                ov = L - fixed + last - wb
            end = -wb + last - ov
            self.bed, self.gap, self.fifth_x = round(L, 4), round(s.back - front, 4), None
            if ov < least - 1e-6 or ov > min(most, share * wb) + .02:
                self.clash(f"With a body of {m2(L)} the frame ends {m2(ov)} behind the last axle; at a wheelbase of {m2(wb)} from {m2(least)} to {m2(min(most, share * wb))}",
                           "body_length", "wheelbase", "overhang", "axles", "body", "crane", "crane_at", "behind")
            if place == "middle":
                a = round(max(1.0, L * .5) / step) * step
                self.bed_split = (a, L - a)
                self.crane_x = front - a - .02
            if place == "rear":
                self.crane_x = end + tail - .02
        if not lo - 1e-6 <= wb <= hi + 1e-6:
            self.clash(f"{A.label}: the wheelbase is from {m2(lo)} to {m2(hi)}, not {m2(wb)}", "wheelbase", "axles", "body")
        if self.tractor and crane and place != "behind_cab":
            self.clash("A tractor carries its crane behind the cab", "crane_at", "crane", "body")
        self.wb, self.ov, self.end = round(wb, 4), round(ov, 4), round(end, 4)
        self.xs = [(x, True, A.front_driven, False, False) for x in A.front] + [(round(-wb + x, 4), st, dr, tw, li) for x, dr, st, tw, li in A.rear]
        self.said.update(wheelbase=round(wb, 2), overhang=round(ov, 2), body_length=self.bed)

    def rear_room(self) -> float:
        """How far things stand out behind the frame."""
        got, _ = self.many("rear")
        return max([.05] + [F.module("thing", i).room(F.values(F.module("thing", i), own, self.facts())) for i, own in got])

    # ------------------------------------------------------------------ the frame's sides
    def stretches(self) -> list:
        """The free pieces of the frame's side: [(from, to)] front to back."""
        r = self.tyre[0] + ROUND
        cuts = sorted(((x + r, x - r) for x, *_ in self.xs), reverse=True)
        out, at = [], self.seam.side
        for a, b in cuts:
            if at - a > .15:
                out.append((at, a))
            at = min(at, b)
        if at - (self.end + TAIL) > .15:
            out.append((at, self.end + TAIL))
        return out

    def pack(self, rooms, free) -> Optional[list]:
        """A place for each room (its front end), first fit in this order; None = one finds none. -> also the number of that one."""
        left = [[a, b] for a, b in free]
        out = []
        for k, r in enumerate(rooms):
            hit = next((s for s in left if s[0] - s[1] >= r - 1e-6), None)
            if hit is None:
                return None, k, max([s[0] - s[1] for s in left] or [0.0])
            out.append(hit[0])
            hit[0] -= r + BESIDE
        return out, -1, 0.0

    def fit_in(self, items, free) -> Optional[list]:
        """The same, moved about when the order given does not work: the longest first."""
        got, bad, room = self.pack([r for *_, r in items], free)
        if got is None:
            by = sorted(range(len(items)), key=lambda k: -items[k][-1])
            again, *_ = self.pack([items[k][-1] for k in by], free)
            if again is not None:
                got = [again[by.index(k)] for k in range(len(items))]
        return got, bad, room

    def sides(self) -> None:
        free = self.free = self.stretches()
        for side, sign in (("left", 1), ("right", -1)):
            got, chosen = self.many(side)
            items, count, fills = [], {}, []
            facts = self.facts(side=sign, length=0.0)
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                count[i] = count.get(i, 0) + 1
                if count[i] > t.most:
                    self.clash(f"{t.label}: at most {t.most} on a side" if t.most > 1 else f"{t.label}: one on a side is enough", side, entry=(side, k))
                    continue
                if t.fills:
                    fills.append((k, t, own))
                    continue
                items.append([k, t, dict(own), self.least(t, own, facts)])
            while True:                                                # what is usual and finds no place is left out
                at, bad, room = self.fit_in(items, free)
                if at is not None or not items:
                    break
                k, t, own, r = items.pop(bad)
                if chosen:
                    where = "between the axles" if len(self.xs) > 1 else "on the frame"
                    size = f"{t.label} of {own[t.grow]:g} {next(f.unit for f in t.fields if f.id == t.grow)}" if t.grow and own.get(t.grow) else t.label
                    self.clash(f"{size} needs {m2(r)}; {where} {m2(room)} are free {'on the ' + side}", side, "axles", "wheelbase", "body_length", "body", entry=(side, k))
            for it in items:                                           # and what may be larger grows into the room left
                k, t, own, r = it
                f = next((f for f in t.fields if f.id == t.grow), None)
                if f is None or own.get(f.id) is not None:
                    continue
                n = int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step))
                for q in range(n, -1, -1):
                    v = round(f.lo + q * f.step, 4)
                    it[2] = {**own, f.id: v}
                    it[3] = t.room(F.values(t, it[2], facts))
                    trial = self.fit_in(items, free)[0]
                    if trial is not None:
                        at = trial
                        break
            for (k, t, own, r), x in zip(items, at or []):
                self.puts.append(Put(t, side, k, own, (round(x, 4), 0.0, self.frame_z), sign, r))
            seen = False
            for k, t, own in fills:
                if seen:
                    self.clash(f"{t.label}: the side is closed already", side, entry=(side, k))
                    continue
                seen = True
                for a, b in free:
                    if a - b > .5 and (b > self.xs[-1][0] or a - b > .8) and not (len(self.axles.front) == 2 and a > -1.9):
                        n = round(a - b - .06, 3)
                        self.puts.append(Put(t, side, k, own, (round(a - .03, 4), 0.0, self.frame_z), sign, n))

    def least(self, t, own, facts) -> float:
        """The room a thing takes, an automatic size at its smallest."""
        f = next((f for f in t.fields if f.id == t.grow), None)
        if f is not None and own.get(f.id) is None:
            own = {**own, f.id: f.lo}
        return t.room(F.values(t, own, facts))

    # ------------------------------------------------------------------ on the cab and at the rear
    def cab_things(self) -> None:
        self.top = self.seam.roof + self.drop
        if self.one("permit") == "yes":
            self.brings = {"roof": "beacon", "front": "marks", "rear": "marks"}
        else:
            self.brings = {}
        for name in ("roof", "front", "side"):
            got, chosen = self.with_permit(name)
            taken = []
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                M = self.seam.mounts.get(t.mount)
                if M is None:
                    if chosen:
                        self.clash(f"This cab has no place for this: {plain(t.label)}", name, "cab", entry=(name, k))
                    continue
                v = F.values(t, own, self.facts())
                rects = [(t.mount, *r) for r in t.area(v)]
                out = next((r for r in rects if max(-r[1], r[2]) > M.half + 1e-6 or max(-r[3], r[4]) > M.deep + 1e-6), None)
                hit = next((o for o, qs in taken for q in qs for r in rects if q[0] == r[0] and q[1] < r[2] - 1e-6 and r[1] < q[2] - 1e-6 and q[3] < r[4] - 1e-6 and r[3] < q[4] - 1e-6), None)
                if out or hit:
                    if chosen:
                        self.clash(f"{t.label}: there is no room for it on this cab" if out else f"{t.label}: {plain(hit.label)} {'are' if hit.label.endswith('s') else 'is'} there already",
                                   name, *(("cab",) if out else ()), entry=(name, k))
                    continue
                taken.append((t, rects))
                at = (M.at[0], M.at[1], M.at[2] + self.drop)
                self.puts.append(Put(t, name, k, own, tuple(round(c, 4) for c in at)))
                if t.mount == "door":
                    self.puts.append(Put(t, name, k, own, (round(at[0], 4), round(-at[1], 4), round(at[2], 4)), -1))
                if name == "roof":
                    self.top = max(self.top, at[2] + t.high(v))
        for t, k, own, x in self.behind:
            self.puts.append(Put(t, "behind", k, own, (round(x, 4), 0.0, self.frame_z)))
            self.top = max(self.top, self.frame_z + t.high(F.values(t, own, self.facts())))

    def with_permit(self, name) -> tuple:
        """The things of a list, and what a wide or long load brings when it is not there yet."""
        got, chosen = self.many(name)
        tag = self.brings.get(name)
        if tag and not any(tag in F.module("thing", i).gives for i, _o in got):
            t = next((m for m in F.modules("thing") if tag in m.gives and m.where == name), None)
            if t is not None:
                got = [*got, (t.id, {})]
        return got, chosen

    def rear_things(self) -> None:
        got, chosen = self.with_permit("rear")
        taken = {}
        if self.crane and self.one("crane_at") == "rear":
            taken["floor"] = self.crane
        for k, (i, own) in enumerate(got):
            t = F.module("thing", i)
            bad = next((s for s in t.slots if s in taken), None)
            if bad:
                if chosen:
                    self.clash(f"{t.label}: {plain(taken[bad].label)} {'are' if taken[bad].label.endswith('s') else 'is'} there already", "rear", *(("crane_at", "crane") if taken[bad] is self.crane else ()), entry=("rear", k))
                continue
            taken.update({s: t for s in t.slots})
            self.puts.append(Put(t, "rear", k, own, (self.end, 0.0, self.frame_z)))

    # ------------------------------------------------------------------ what must be there
    def needs(self) -> None:
        tags = {*self.body.gives, *self.axles.gives, *self.cab.gives, *(self.crane.gives if self.crane else ()), *(g for p in self.puts for g in p.thing.gives),
                f"{self.axles.count}_axles", self.one("springs"), "crane_" + self.one("crane_at") if self.crane else "", "rigid" if not self.tractor else "tractor"}
        self.tags = tags
        for m, fields, e in [(self.body, ("body",), None), (self.cab, ("cab",), None), *([(self.crane, ("crane", "crane_at"), None)] if self.crane else ()),
                             *((p.thing, (p.field,), (p.field, p.number)) for p in self.puts)]:
            for tag, why in m.needs:
                if (tag[1:] in tags) if tag.startswith("-") else tag not in tags:
                    if e is not None and not self.many(e[0])[1]:
                        self.puts = [q for q in self.puts if (q.field, q.number) != e]       # the usual ones just stay away
                        break
                    self.clash(why, *fields, "body", "axles", "crane", "crane_at", entry=e)
        if self.crane:
            n = self.crane.axles(self.crane_v)
            if n > self.axles.count:
                self.clash(f"This crane needs a truck with at least {n} axles", "axles", "crane", "crane_size")

    # ------------------------------------------------------------------ what it weighs
    def tonnes(self, m, v) -> float:
        return float(m.mass(v) if callable(m.mass) else m.mass)

    def allowed(self) -> float:
        """Tonnes on the road, or with a permit what it is built for."""
        A, n = self.axles, self.axles.count
        if self.one("permit") == "yes":
            return A.rated
        most = ALLOWED.get(n, FIVE or A.rated)
        if n == 3 and not (self.one("twins") == "twin" and self.one("springs") == "air") and sum(a[1] for a in A.rear) < 2:
            most = 25.0                                                # Annex I 2.3.2: 26 t with twin tyres and air springs on the driven axle
        if n == 4:
            most = min(most, 5.0 * abs(self.xs[0][0] - self.xs[-1][0]))  # Annex I 4.3
        return round(most, 2)

    def weigh(self) -> None:
        A = self.axles
        front = sum(x for x in A.front) / len(A.front)
        back = -self.wb + sum(a[0] * (.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear) / sum((.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear)
        self.kerb = sum(A.kerb) + self.cab.tonnes
        on = [(self.cab.tonnes, self.seam.back / 2)]                    # (tonnes, where)
        body_v = self.body_values()
        if not self.tractor:
            on.append((self.tonnes(self.body, body_v), self.body_front - self.bed / 2))
        if self.crane:
            on.append((self.tonnes(self.crane, self.crane_v), self.crane_x - .3))
        for p in self.puts:
            on.append((self.tonnes(p.thing, F.values(p.thing, p.own, self.facts(side=p.side, length=p.length))), p.at[0] - p.length / 2))
        own = self.empty = sum(A.kerb) + sum(m for m, _x in on)
        most = self.most = self.allowed()
        least = self.body.least(body_v) if not self.tractor else 8.0
        load = self.num("load")
        room = most - own
        if load is None:
            load = max(0.0, math.floor(room * 2 + 1e-6) / 2)
            load = min(load, 30.0)
            if room < least - 1e-6:
                self.clash(f"Empty it weighs {own:.1f} t and may weigh {most:.0f} t on {A.count} axles: {max(0, room):.1f} t are left, a {plain(self.body.label)} needs {least:.1f} t",
                           "axles", "crane", "crane_size", "body", "body_length", "springs", "twins")
        elif load > room + .05:
            self.clash(f"With {load:g} t on it the truck weighs {own + load:.1f} t; on {A.count} axles it may weigh {most:.0f} t", "load", "axles", "crane", "crane_size", "body", "springs", "twins")
        self.load = load
        self.said["load"] = load
        at = self.body_front - self.bed / 2 if not self.tractor else self.fifth_x
        arm = front - back
        steer = A.kerb[0] + sum(m * (x - back) / arm for m, x in on) + load * max(0.0, at - back) / arm * (.6 if self.num("load") is None else 1)
        self.on_front = steer
        cap = FRONT_AXLE * len(A.front)
        if steer > cap + .3 and self.crane:
            self.clash(f"{'The front axle carries' if len(A.front) == 1 else 'The front axles carry'} {steer:.1f} t with this crane, at most {cap:.0f} t",
                       "crane", "crane_size", "axles", "load", "wheelbase", "body_length", "crane_at")

    # ------------------------------------------------------------------ the trailer
    def trailer(self) -> None:
        t = self.sp.get("trailer")
        d = SP.design_of(t) if isinstance(t, dict) else None
        if d is None or SP.trait(t, "hitch") is None:
            return
        how, pin = SP.trait(t, "hitch")
        eye = self.coupling().get(how)
        if eye is None:
            return                                                    # (said by spec.legal)
        s = d.size(t)
        if how == "fifth_wheel":
            if abs(eye[2] - pin[2]) > .13:
                self.clash(f"The fifth wheel stands {m2(eye[2])} high, the trailer needs {m2(pin[2])}", "trailer", "height", "tyre")
            swing = min(TURN, math.hypot(s.front - pin[0], s.width / 2))
            free = self.gap
            if swing > free + 1e-6 and free < TURN:
                self.clash(f"In a bend the trailer's front swings {m2(swing)} round the king pin; to the cab {m2(free)} are free", "trailer", "wheelbase", "behind", "cab")
        elif how == "drawbar":
            gap = (pin[0] - s.front) - (eye[0] - self.end)
            if gap < .8:
                self.clash(f"Between truck and trailer {m2(max(0, gap))} are left; in a bend they need 0.80 m", "trailer", "rear")

    # ------------------------------------------------------------------ answers
    def coupling(self) -> dict:
        out = {}
        if self.tractor:
            out["fifth_wheel"] = (self.fifth_x, 0.0, round(self.frame_z + FIFTH, 4))
        for p in self.puts:
            if "drawbar" in p.thing.gives:
                out["drawbar"] = (round(self.end - .12, 4), 0.0, round(self.frame_z - .10, 4))
        return out

    def body_values(self, length=None):
        L = self.bed if length is None else length
        own = self.own("body", self.body)
        facts = self.facts(load=self.num("load") or 0.0, side=1)
        v = F.values(self.body, own, {**facts, "bed": L})
        return F.Values(self.body, {**v._got, "length": round(L, 4)})

    def size(self) -> Size:
        rear, top, wide = self.end - .05, self.top, max(2.5, self.seam.width)
        for p in self.puts:
            if p.field == "rear":
                rear = min(rear, self.end - p.thing.room(F.values(p.thing, p.own, self.facts())))
        if not self.tractor:
            v = self.body_values()
            top, wide = max(top, self.frame_z + self.body.high(v)), max(wide, self.body.width(v))
        if self.crane:
            top, wide = max(top, self.frame_z + self.crane.high(self.crane_v)), max(wide, self.crane.width(self.crane_v))
        front = self.seam.front + max([0.0] + [p.thing.room(F.values(p.thing, p.own, self.facts())) for p in self.puts if p.field == "front"])
        return Size(round(rear, 4), round(front, 4), round(wide, 4), round(top, 4), self.body.conditioned, self.one("permit") == "yes")

    def value(self, name: str):
        if name in self.said and self.num(name) is None:
            return self.said[name]
        f = self.f.get(name)
        if f is not None and f.sort == "several":
            seen, out = set(), []
            for p in self.puts:
                if p.field == name and p.number not in seen:
                    seen.add(p.number)
                    out.append([p.thing.id, p.own] if p.own else p.thing.id)
            return out
        return self.sp.get(name)

    def places(self) -> list:
        """What hangs on the frame's sides, for whoever asks: [(id, "left" / "right", from x, to x)]."""
        return [(p.thing.id, p.field, p.at[0], round(p.at[0] - p.length, 4)) for p in self.puts if p.field in ("left", "right")]

    def axle_list(self) -> list:
        """As ``kit.Axle``: what the rig, the dirt and the far shape need."""
        out, r = [], self.tyre[0]
        for k, (x, steered, driven, twin, _lift) in enumerate(self.xs):
            names = {0: ("wheel_fl", "wheel_fr"), 1: ("wheel_rl", "wheel_rr")}.get(k, (f"wheel_l{k + 1}", f"wheel_r{k + 1}"))
            w, y, two = self.wheel_at(k)
            out.append(Axle(x, y - (w / 2 + .015 if two else 0), r, 2 * w + .03 if two else w, {"L": names[0], "R": names[1]}, steered=steered, driven=driven, twin=two))
        return out

    def wheel_at(self, k: int) -> tuple:
        """(width of one tyre, the middle of the outer one, twin) of an axle."""
        x, steered, driven, twin, _l = self.xs[k]
        w = self.tyre[1]
        if k < len(self.axles.front):
            return w, round(1.198 - w / 2, 4), False
        two, one = self.kind[1] and twin, self.kind[2] if twin else w
        return one, round(1.24 - one / 2, 4), two

    def pieces(self) -> list:
        """The shapes and their places, the cab first, the body last."""
        P, out = F.Piece, []
        r = self.tyre[0]
        out.append(P(self.cab, self.cab_values(), (0.0, 0.0, round(self.drop, 4)), kind="cab"))
        z = self.frame_z
        shape = {i: F.module("shape", i) for i in ("rails", "axle", "wheel")}
        out.append(P(shape["rails"], F.values(shape["rails"], {}, self.facts(front=round(min(1.0, self.seam.front - .45), 2), length=round(-self.end, 4), axles_x=tuple(a[0] for a in self.xs[len(self.axles.front):]))),
                     (0.0, 0.0, z), kind="rails"))
        for p in self.puts:
            if p.field == "rear":
                out.append(P(p.thing, F.values(p.thing, p.own, self.facts()), p.at, kind="thing"))
        shafts = -.6
        for k, (x, steered, driven, twin, _lift) in enumerate(self.xs):
            w, y, two = self.wheel_at(k)
            lead = k < len(self.axles.front)
            f = self.facts(steered=steered, driven=driven, twin=two, track=y, tyre_w=w, to_axle=round(shafts - x, 3) if driven and not lead else 0.0)
            if driven and not lead:
                shafts = x - .22
            out.append(P(shape["axle"], F.values(shape["axle"], {}, f), (x, 0.0, 0.0), kind="axle"))
            a = self.axle_list()[k]
            fw = {**f, "steered": lead, "tyre_r": r}
            v = F.values(shape["wheel"], {}, fw)
            out.append(P(shape["wheel"], v, (x, y, self.axle_z), node=a.wheels["L"], kind="wheel"))
            out.append(P(shape["wheel"], v, (x, -y, self.axle_z), (-1, -1), node=a.wheels["R"], kind="wheel"))
        for p in self.puts:
            if p.field == "rear":
                continue
            v = F.values(p.thing, p.own, self.facts(length=round(p.length, 3)))
            out.append(P(p.thing, v, p.at, (1, p.side), kind="thing"))
        if self.crane:
            out.append(P(self.crane, self.crane_v, (round(self.crane_x, 4), 0.0, z), kind="crane"))
        if self.tractor:
            out.append(P(self.body, self.body_values(), (self.fifth_x, 0.0, z), kind="body"))
        elif self.bed_split:
            a, b = self.bed_split
            out.append(P(self.body, self.body_values(a), (self.body_front, 0.0, z), kind="body"))
            out.append(P(self.body, self.body_values(b), (round(self.end + b, 4), 0.0, z), kind="body"))
        else:
            out.append(P(self.body, self.body_values(), (self.body_front, 0.0, z), kind="body"))
        return out


# --------------------------------------------------------------------------------------------- asked by truck_frame
_KEPT: dict = {}


def forget() -> None:
    _KEPT.clear()


def layout(sp: dict) -> Layout:
    """The truck worked out; the last ones are kept."""
    key = json.dumps({k: v for k, v in sp.items() if k not in ("paint", "dirt", "state", "seed", "plate", "made", "fmt")}, sort_keys=True, default=str)
    got = _KEPT.get(key)
    if got is None:
        if len(_KEPT) > 400:
            _KEPT.clear()
        got = _KEPT[key] = Layout(sp)
    return got


def size(sp: dict) -> Size:
    return layout(sp).size()


def couplings(sp: dict) -> dict:
    return layout(sp).coupling()


def waist(sp: dict, cab) -> float:
    lay = layout(sp)
    return cab.waist(lay.cab_values()) + lay.drop


def faults(sp: dict) -> list:
    """Every clash, and where it is larger than the law allows."""
    out = list(layout(sp).clashes)
    for text in SP.legal(sp):
        out.append(Clash(text, ("trailer", "body_length", "body_height", "wheelbase", "overhang", "body_width", "roof", "crane", "cab", "body", "rear", "crane_at", "behind", "axles")))
    return out


def why_not(sp: dict, name: str, option) -> str:
    """The first thing in the way of this choice beside the others as they are; "" = nothing. In a ``Several``: of one more."""
    if name == "design":
        t = {**{n: v for n, v in sp.items() if n in SP._COMMON or n in _shared(option)}, "design": option}
        return next((c.text for c in faults(F.FRAME.read(t))), "")
    f = SP.field_of(sp, name)
    if f is None:
        return "This vehicle does not have that choice"
    if f.sort == "several" and entry(option) is not None:
        option = [*(layout(sp).value(name) or ()), option]
    if not f.takes(option):
        return f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}" if f.sort == "number" else "This vehicle does not have that choice"
    old = {c.text for c in faults(sp)}
    return next((c.text for c in faults(settle({**sp, name: option}, sp)) if c.text not in old), "")


def _shared(design_id: str) -> set:
    return {f.id for f in F.fields({"design": design_id})} | {f.id for m in F._ALL.get("body", {}) for f in F._of_body(m)}


def settle(sp: dict, before: dict) -> dict:
    """The fields that came or went with a body or a crane: a new one gets its first value, one it does not have goes; the same one stays."""
    own = F.fields(sp)
    names = {f.id for f in own}
    was = {f.id for f in F.fields(before)} if SP._framed(before) is not None else set()
    out = {k: v for k, v in sp.items() if k in names or k not in was or k in SP._COMMON}
    for f in own:
        v = out.get(f.id)
        if v is None or (sp.get(f.id) == before.get(f.id) and not f.takes(v) and f.id.partition("_")[0] in ("body", "crane") and (sp.get("body"), sp.get("crane")) != (before.get("body"), before.get("crane"))):
            out[f.id] = F.first(f)
    return out


def _named(sp, f, v) -> str:
    if f.sort == "one":
        return next((o.label for o in f.options if o.id == v), str(v))
    return f"{v:g} {f.unit}" if v is not None else "automatic"


def change(sp: dict, choices: dict) -> tuple:
    """(the truck with these choices, what gave way in sentences). What was chosen now stays."""
    k = SP.get(sp["kind"])
    new_design = choices.get("design", sp.get("design")) != sp.get("design")
    t = {**sp, **choices}
    t["design"] = SP.design_of(t).id
    if new_design:                                                    # another cab: what was not chosen by hand is as this cab usually has it
        t = {n: v for n, v in t.items() if n in SP._COMMON or n in _shared(t["design"])}
        old = SP._framed(sp)
        for f in F.fields(t):
            if f.id not in choices and f.sort == "one" and (old is None or sp.get(f.id) == F.first(SP.field_of(sp, f.id) or f) or not f.takes(t.get(f.id))):
                t[f.id] = F.first(f)
    for n in choices:
        if n not in SP._FREE and not any(f.id == n for f in F.fields(t)):
            raise ValueError(f"{k.title} has no choice '{n}'")
    for f in F.fields(t):
        if f.id in choices and not f.takes(choices[f.id]):
            if f.sort == "number":
                raise ValueError(f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}")
            raise ValueError(f"{k.title}: {f.label} has no '{choices[f.id]}'")
    t = settle(t, sp if not new_design else t)
    if not set(choices) - {"paint", "dirt", "state", "seed", "plate", "made"}:
        return t, []
    keep = set(choices)
    fresh = {}
    for n in choices:                                                 # in a list: what is new in it stays, the rest may go
        f = SP.field_of(t, n)
        if f is not None and f.sort == "several" and choices[n] is not None:
            was = list(sp.get(n) or (layout(sp).value(n) if SP._framed(sp) is not None and not new_design else None) or ())
            fresh[n] = [json.dumps(entry(e)) for e in choices[n] if json.dumps(entry(e)) not in [json.dumps(entry(w)) for w in was]] or [json.dumps(entry(e)) for e in choices[n]]
    return give_way(t, keep, fresh)


def _ways(sp: dict, name: str, clash: Clash, keep, fresh) -> list:
    """What this choice could be instead: [(value, sentence)]."""
    f = SP.field_of(sp, name)
    if name == "trailer":
        return [(None, f"The trailer went: {clash.text}")] if "trailer" in sp and name not in keep else []
    if f is None:
        return []
    v = sp.get(name)
    if f.sort == "several":
        out, now = [], [entry(e) for e in v or ()]
        for k in range(len(now) - 1, -1, -1):
            if json.dumps(now[k]) in fresh.get(name, ()):
                continue
            i, own = now[k]
            m = F.module("thing", i)
            if m is None:
                continue
            if m.grow and own.get(m.grow) is not None:
                less = {n: x for n, x in own.items() if n != m.grow}
                out.append(([*v[:k], [i, less] if less else i, *v[k + 1:]], f"{m.label}: smaller than {own[m.grow]:g} {next(g.unit for g in m.fields if g.id == m.grow)}: {clash.text}"))
        for k in range(len(now) - 1, -1, -1):
            if json.dumps(now[k]) not in fresh.get(name, ()) and F.module("thing", now[k][0]):
                out.append(([*v[:k], *v[k + 1:]], f"{F.module('thing', now[k][0]).label} went: {clash.text}"))
        return out
    if name in keep:
        return []
    if f.sort == "number":
        return [(None, f"{f.label} follows the rest now: {clash.text}")] if v is not None else []
    ids = f.ids()
    at = ids.index(v) if v in ids else 0
    order = sorted((i for i in ids if i != v), key=lambda i: (_far(name, v, i), abs(ids.index(i) - at)))
    return [(i, f"{f.label}: {plain(_named(sp, f, i))} instead of {plain(_named(sp, f, v))}: {clash.text}") for i in order]


def _far(name, a, b) -> float:
    """How different two options are: axle sets by their axles, more of them before fewer; a crane gone last."""
    if name == "axles":
        x, y = F.module("axles", a), F.module("axles", b)
        return 0 if x is None else abs(y.count - x.count) * 2 + (y.count < x.count) + (x.front_driven != y.front_driven) + 1 / (1 + y.weight)
    if name == "body":
        x, y = F.module("body", a), F.module("body", b)
        return 0 if x is None else len(set(x.gives) ^ set(y.gives))
    return 0


def give_way(sp: dict, keep, fresh=None) -> tuple:
    """The other choices give way until nothing is in the way of ``keep``."""
    said, fresh, start = [], fresh or {}, sp
    for _ in range(40):
        bad = faults(sp)
        if not bad:
            return sp, said
        now, best = len(bad), None
        for c in bad[:3]:
            names = [n for n in GIVE_ALL(sp) if n in c.fields]
            for n in names:
                for v, text in _ways(sp, n, c, keep, fresh):
                    t = settle({**{a: b for a, b in sp.items() if n != "trailer" or a != "trailer"}, **({n: v} if n != "trailer" else {})}, sp)
                    left = faults(t)
                    if len(left) < now and not any(x.text == c.text for x in left):
                        best = (t, text)
                        break
                if best:
                    break
            if best:
                break
        if best is None:
            break
        sp, text = best[0], best[1]
        said.append(text)
    first_text = faults(sp)[0].text
    t = dict(start)                                                   # one at a time was not enough: back to what this cab usually has
    for n in GIVE_ALL(start):
        f = SP.field_of(t, n)
        if n == "trailer" and n not in keep:
            t.pop("trailer", None)
        elif f is not None and n not in keep and t.get(n) != F.first(f):
            t = settle({**t, n: F.first(f)}, t)
        else:
            continue
        got = faults(t)
        if not got:
            return t, [f"The other choices are as this truck usually has them: {first_text}"]
        if len(got) < 3:
            for m in ("axles", "wheelbase", "body_length", "body"):
                for v, _text in _ways(t, m, got[0], keep, fresh):
                    u = settle({**t, m: v}, t)
                    if not faults(u):
                        return u, [f"The other choices are as this truck usually has them: {first_text}"]
    raise ValueError(first_text)


def GIVE_ALL(sp: dict) -> list:
    """Every choice in the order in which it gives way."""
    own = [f.id for f in F.fields(sp) if f.id not in GIVE]
    return ["doors", "trailer", *(n for n in own if n != "doors"), *GIVE]


def random(sp: dict, seed: int, held) -> dict:
    """The truck of this number (0883l draws it from what it is for)."""
    t = F.FRAME.read(sp)
    fs = {f.id: f for f in F.fields(t)}
    keep = set()
    for i in ("body", "crane", "cab", "axles", *(n for n in fs if n not in ("body", "crane", "cab", "axles"))):
        f = SP.field_of(t, i)
        if f is None:
            continue
        h = held(i)
        if f.sort == "one":
            ok = [(o.id, o.weight or (1e-6 if h else 0)) for o in f.options if (h is None or o.id in h) and (h is not None or not why_not(t, i, o.id))]
            if not ok and h is not None:
                raise ValueError("No vehicle fits what is held")
            t = settle({**t, i: SP.pick(seed, i, ok) or t[i]}, t)
        elif h is not None:
            t = {**t, i: list(h) if f.sort == "several" else h[0]}
            if not f.takes(t[i]):
                raise ValueError("No vehicle fits what is held")
        if h is not None:
            keep.add(i)
    return give_way(t, keep)[0]
