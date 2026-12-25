"""Where everything on a truck goes, and what does not fit (task 0883a; no Blender).

``layout(sp)`` works a truck out from its choices: the frame's height, the axles' places, how long the body and the frame behind the last
axle are, the free stretches of the frame's sides between the wheels and what hangs in them, what stands behind the cab, at the rear and
on the cab, and what it weighs. ``Layout.clashes`` = what does not go together, each one sentence.

What gives way to a new choice: ``modular.Frame.give_way``. Metres and tonnes.

Sizes read at their source on 25 Dec 2026: Volvo Trucks' model range sheets (wheelbases, frame behind the last axle, own weights, where a
body begins; ``chassis/axle_sets.py`` names each), Directive 96/53/EC, Annex I (weights by axles) and, for five axles, RDW's "Overzicht maten en gewichten in
Nederland", version 2025-01, pages 7 to 9 (www.rdw.nl). In the Netherlands two to four axles may carry more than the directive's numbers, too, as
far as the axle loads go; the directive's are used here, they hold in every member state. (Its 32 t on four axles ask for the same
tyres or springs as the 26 t on three; for a truck without them it has no number, and 32 is kept: the Dutch axle loads allow more.)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from . import spec as SP, truck_frame as F
from .kit import Axle
from .modular import Clash, Piece, Values, first, pack, small, strange, values
from .spec import Size, entry

GAP = .05                               # metres between the cab's back wall and a body (the Volvo sheets' "front clearance of 50 mm")
BOGIE = 1.37                            # metres between two rear axles (Volvo: overall length = front + wheelbase + 1.37 + frame behind)
SHARE = .42                             # the frame behind the last axle as a share of the wheelbase, when nothing is said
BESIDE = .04                            # metres between two things on the frame's side
ROUND = .13                             # what a wheel with its mudguard takes beyond the tyre, along the frame
TAIL = .22                              # the last metres of the frame: lamps and underrun bar
LIFT = .08                              # a lifted axle stands this much higher
SHAFT = -1.47                           # where the gearbox ends: the propeller shaft begins there (``chassis/rails.py``)
FIFTH = .175                            # the fifth wheel's plate above the frame
TURN = 2.04                             # metres from the king pin to the farthest point of a trailer's front (Directive 96/53/EC, Annex I 4.4)
FRONT_AXLE = 9.0                        # tonnes on a steered front axle (Volvo FMX 8 x 4 tridem: 9 t by design, 8 t on the road)
ALLOWED = {2: 18.0, 3: 26.0, 4: 32.0}   # tonnes by the number of axles (Directive 96/53/EC, Annex I 2.3)
FIVE = 50.0                             # tonnes of one truck in the Netherlands (RDW, page 7): the directive says nothing about five axles. It is less when
ONE, THREE = 10.0, {True: 27.0, False: 24.0}     # its axles may not carry it: tonnes on one axle not driven; on three close ones, two driven, with twin tyres or without (pages 8, 9)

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


def already(t, there) -> str:
    return f"{t.label}: one is enough" if t is there else f"{t.label}: that place is taken ({small(there.label)})"


def m2(x: float) -> str:
    return f"{x:.2f} m"


def behind(x: float) -> str:
    return f"{abs(x):.2f} m {'before' if x < -.005 else 'behind'}"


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
                self.clash(f"{f.label}: '{strange(f, v)}' is not known" if f.sort != "number" else f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}, not {v}", f.id)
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
        return "" if f is None else v if f.takes(v) and v is not None else first(f)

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
        return {f.id: self.sp.get(f"{prefix}_{f.id}") if f.takes(self.sp.get(f"{prefix}_{f.id}")) and self.sp.get(f"{prefix}_{f.id}") is not None else first(f) for f in m.fields}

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
               "skirt": any(p.thing.fills and not p.thing.around for p in getattr(self, "puts", ())),
               "springs": self.one("springs"), "guards": self.one("guards"), "hubs": self.one("hubs"), "doors": self.one("doors"), "cab_size": self.one("cab")}
        if hasattr(self, "seam"):
            got.update(cab_back=self.seam.back, cab_roof=self.seam.roof + self.drop, cab_width=self.seam.width)
        for n in ("gap", "wide", "bed", "end"):
            if hasattr(self, n):
                got[n] = getattr(self, n)
        if hasattr(self, "xs"):
            got["axles_x"] = tuple(a[0] for a in self.xs)
        return {**got, **more}

    def cab_values(self):
        own = {**self.own("cab", self.cab), }
        v = values(self.cab, own, self.facts())
        return Values(self.cab, {**v._got, "cab_size": self.one("cab"), "bonnet": self.one("bonnet") if self.cab.bonnets else "", "doors": self.one("doors")})

    # ------------------------------------------------------------------ along the truck
    def lengthwise(self) -> None:
        A, s = self.axles, self.seam
        if s.frame + self.cab.lift[0] - 1e-6 > self.frame_z or self.frame_z > s.frame + self.cab.lift[1] + 1e-6:
            self.clash(f"This cab does not stand on a frame {m2(self.frame_z)} high: from {m2(s.frame + self.cab.lift[0])} to {m2(s.frame + self.cab.lift[1])}", "height", "tyre", "cab")
        if len(A.front) > 1 and A.front[1] + self.tyre[0] > s.back + .02:
            self.clash(f"{A.label}: the second axle's wheels stand under this cab", "axles", "cab")
        # behind the cab
        x, self.behind = s.back, []
        got, chosen = self.many("behind")
        flat = lambda i, own: F.module("thing", i).room(values(F.module("thing", i), own, self.facts(gap=0.0))) > 0        # noqa: E731
        there = {}
        for k, (i, own) in sorted(enumerate(got), key=lambda q: flat(*q[1])):       # what stands beside the cab's back wall first
            t = F.module("thing", i)
            there[i] = there.get(i, 0) + 1
            if there[i] > t.most:
                if chosen:
                    self.clash(f"{t.label}: one is enough", "behind", entry=("behind", k))
                continue
            v = values(t, own, self.facts(gap=0.0))
            room = t.room(v)
            if not chosen and self.tractor is False and room > 0:      # (what is usual behind a tractor's cab stands in a body's way)
                continue
            self.behind.append((t, k, own, x))
            x -= room
        crane, self.crane_x, self.bed_split = self.crane, None, None
        self.crane_v = values(crane, self.own("crane", crane), self.facts()) if crane else None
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
            lead = .58 if len(A.rear) == 1 else last / 2 + .55         # the fifth wheel stands a little before the middle of the rear axles
            if wb is None:                                             # just long enough for a trailer's front to swing behind the cab
                wb = min(hi, max(lo, math.ceil((lead - x + TURN) / .05 - 1e-6) * .05))
            wheel = -wb + lead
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
                n = max(0, math.floor((L - l0) / step + 1e-6), math.ceil((min(l1, ends(lo, least)) - l0) / step - 1e-6))
                L = l0 + n * step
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
                    self.clash(f"A {small(self.body.label)} of {m2(L)} ends {behind(ov2)} the last axle, the frame {m2(ov)} behind it", "overhang", "body_length", "wheelbase", "axles")
                ov = ov2
            else:
                ov = ov if ov is not None else max(least, min(most, SHARE * wb))
                L = l0 + math.floor((min(l1, max(l0, ends(wb, ov))) - l0) / step + 1e-6) * step
                ov = L - fixed + last - wb
            end = -wb + last - ov
            self.bed, self.gap, self.fifth_x = round(L, 4), round(s.back - front, 4), None
            if ov < least - 1e-6 or ov > min(most, share * wb) + .02:
                self.clash(f"With a body of {m2(L)} the frame ends {behind(ov)} the last axle; at a wheelbase of {m2(wb)} from {m2(least)} to {m2(min(most, share * wb))} behind it",
                           "body_length", "wheelbase", "overhang", "axles", "body", "crane", "crane_at", "behind")
            if place == "middle":
                a = round(max(1.0, L * .5) / step) * step
                self.bed_split = (a, L - a)
                self.crane_x = front - a - .02
            if place == "rear":
                self.crane_x = end + tail - .02
        if not lo - 1e-6 <= wb <= hi + 1e-6:
            self.clash(f"{A.label}: the wheelbase is from {m2(lo)} to {m2(hi)}, not {m2(wb)}", "wheelbase", "axles", "body")
        if crane and self.crane_x is None:
            self.crane_x = end + room
        if self.tractor and crane and place != "behind_cab":
            self.clash("A tractor carries its crane behind the cab", "crane_at", "crane", "body")
        self.wb, self.ov, self.end = round(wb, 4), round(ov, 4), round(end, 4)
        self.xs = [(x, True, A.front_driven, False, False) for x in A.front] + [(round(-wb + x, 4), st, dr, tw, li) for x, dr, st, tw, li in A.rear]
        self.said.update(wheelbase=round(wb, 2), overhang=round(ov, 2), body_length=self.bed)

    def rear_room(self) -> float:
        """How far things stand out behind the frame."""
        got, _ = self.many("rear")
        return max([.05] + [F.module("thing", i).room(values(F.module("thing", i), own, self.facts())) for i, own in got])

    # ------------------------------------------------------------------ the frame's sides
    def stretches(self) -> list:
        """The free stretches of the frame's sides; a crane has its own piece of the truck to itself, its support legs hang there."""
        free = self.between_wheels()
        if self.crane:
            a, b = self.crane_x + BESIDE, self.crane_x - self.crane.room(self.crane_v) - BESIDE
            free = [q for x0, x1 in free for q in ((x0, max(x1, min(x0, a))), (min(x0, max(x1, b)), x1)) if q[0] - q[1] > .05]
        return free

    def between_wheels(self) -> list:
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
                    self.clash(f"{t.label}: at most {t.most} on a side" if t.most > 1 else f"{t.label}: one on each side is enough", side, entry=(side, k))
                    continue
                if t.fills:
                    fills.append((k, t, own))
                    continue
                items.append([k, t, dict(own), self.least(t, own, facts)])
            while True:                                                # what is usual and finds no place is left out
                at, bad, room = pack([r for *_, r in items], free, BESIDE)
                if at is not None or not items:
                    break
                k, t, own, r = items.pop(bad)
                if chosen:
                    where = "between the axles" if len(self.xs) > 1 else "on the frame"
                    size = f"{t.label} of {own[t.grow]:g} {next(f.unit for f in t.fields if f.id == t.grow)}" if t.grow and own.get(t.grow) else t.label
                    self.clash(f"{size}: {m2(r)} needed, {m2(room)} free {where} on the {side}", side, "axles", "wheelbase", "body_length", "body", entry=(side, k))
            for it in items:                                           # and what may be larger grows into the room left
                k, t, own, r = it
                f = next((f for f in t.fields if f.id == t.grow), None)
                if f is None or own.get(f.id) is not None:
                    continue
                n = int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step))
                for q in range(n, -1, -1):
                    v = round(f.lo + q * f.step, 4)
                    it[2] = {**own, f.id: v}
                    it[3] = t.room(values(t, it[2], facts))
                    trial = pack([r for *_, r in items], free, BESIDE)[0]
                    if trial is not None:
                        at = trial
                        break
            for (k, t, own, r), x in zip(items, at or []):
                self.puts.append(Put(t, side, k, own, (round(x, 4), 0.0, self.frame_z), sign, r))
            seen = False
            for k, t, own in fills:
                if seen:
                    if chosen:
                        self.clash(f"{t.label}: the side is closed already", side, entry=(side, k))
                    continue
                seen = True
                spans = free
                for p in [p for p in self.puts if t.around and p.field == side and p.thing.shuts]:
                    spans = [q for a, b in spans for q in ((a, max(b, min(a, p.at[0]))), (min(a, max(b, p.at[0] - p.length)), b)) if q[0] - q[1] > .4]
                for a, b in spans:
                    if a - b > (.4 if t.around else .5) and (b > self.xs[-1][0] or a - b > .8) and not (len(self.axles.front) == 2 and a > -1.9):
                        n = round(a - b - .06, 3)
                        self.puts.append(Put(t, side, k, own, (round(a - .03, 4), 0.0, self.frame_z), sign, n))

    def least(self, t, own, facts) -> float:
        """The room a thing takes, an automatic size at its smallest."""
        f = next((f for f in t.fields if f.id == t.grow), None)
        if f is not None and own.get(f.id) is None:
            own = {**own, f.id: f.lo}
        return t.room(values(t, own, facts))

    # ------------------------------------------------------------------ on the cab and at the rear
    def cab_things(self) -> None:
        self.top = self.seam.roof + self.drop
        if self.one("permit") == "yes":
            self.brings = {"roof": "beacon", "front": "marks", "rear": "marks"}
        else:
            self.brings = {}
        taken = []
        for name in ("roof", "front", "side", "along", "inside"):
            got, chosen = self.with_permit(name)
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                if not t.mount:                                        # along the truck: from the front axle, on the frame's upper edge
                    same = next((o for o, _q in taken if o.where == t.where and (o is t or set(o.slots) & set(t.slots))), None)
                    if same is None:
                        taken.append((t, []))
                        self.puts.append(Put(t, name, k, own, (0.0, 0.0, self.frame_z)))
                    elif chosen:
                        self.clash(already(t, same), name, entry=(name, k))
                    continue
                M = self.seam.mount(t.mount)
                if M is None:
                    if chosen:
                        self.clash(f"This cab has no place for this: {small(t.label)}", name, "cab", entry=(name, k))
                    continue
                facts = self.facts(**self.of_mount(M))
                f = next((f for f in t.fields if f.id == t.grow), None)
                if f is not None and own.get(f.id) is None:            # as high as it likes to be, and the truck stays under the law's height
                    fits = lambda x: at[2] + t.high(values(t, {**own, f.id: x}, facts)) <= SP.LEGAL["height"] + 1e-6        # noqa: E731
                    at = (M.at[0], M.at[1], M.at[2] + self.drop)
                    n = int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step))
                    own = {**own, f.id: next((x for q in range(n, 0, -1) if fits(x := round(f.lo + q * f.step, 4))), f.lo)}
                v = values(t, own, facts)
                rects = [((abs(M.look[2]) > .5, abs(M.look[1]) > .5, name == "inside", t.layer), *self.on_cab(M, r)) for r in t.area(v)]
                out = next((r for r in t.area(v) if max(-r[0], r[1]) > M.half + 1e-6 or max(-r[2], r[3]) > M.deep + 1e-6), None)
                hit = next((o for o, qs in taken for q in qs for r in rects if q[0] == r[0] and q[1] < r[2] - 1e-6 and r[1] < q[2] - 1e-6 and q[3] < r[4] - 1e-6 and r[3] < q[4] - 1e-6), None)
                if out or hit:
                    if chosen:
                        self.clash(f"{t.label}: there is no room on this cab" if out else already(t, hit),
                                   name, *(("cab",) if out else ()), entry=(name, k))
                    continue
                taken.append((t, rects))
                at = (M.at[0], M.at[1], M.at[2] + self.drop)
                self.puts.append(Put(t, name, k, own, tuple(round(c, 4) for c in at)))
                if abs(M.look[1]) > .5:                                # on both sides of the cab
                    self.puts.append(Put(t, name, k, own, (round(at[0], 4), round(-at[1], 4), round(at[2], 4)), -1))
                if name == "roof":
                    self.top = max(self.top, at[2] + t.high(v))
        for t, k, own, x in self.behind:
            self.puts.append(Put(t, "behind", k, own, (round(x, 4), 0.0, self.frame_z)))
            self.top = max(self.top, self.frame_z + t.high(values(t, own, self.facts())))

    def of_mount(self, M) -> dict:
        """What a thing on the cab may ask about its place."""
        a, b = self.seam.mount("bumper"), self.seam.mount("grille")
        top, low = self.seam.mount("pane"), self.seam.mount("dash")
        if top and low and M in (top, low):                            # behind the windscreen: metres back per metre up
            return {"half": M.half, "deep": M.deep, "bend": M.bend, "leans": round((low.at[0] - top.at[0]) / max(.2, top.at[2] - low.at[2]), 3)}
        return {"half": M.half, "deep": M.deep, "bend": M.bend, "leans": round(a.at[0] - b.at[0], 3) if a and b else 0.0}

    @staticmethod
    def on_cab(M, r) -> tuple:
        """An area of a mount in the cab's own metres, so that things of two mounts are compared: across, and along or up."""
        i, j = (1, 0) if abs(M.look[2]) > .5 else (0, 2) if abs(M.look[1]) > .5 else (1, 2)
        return r[0] + M.at[i], r[1] + M.at[i], r[2] + M.at[j], r[3] + M.at[j]

    def notes(self) -> list:
        """What on this truck is only for the show, a sentence each."""
        out = []
        for p in self.puts:
            M = self.seam.mount(p.thing.mount) if p.thing.mount else None
            text = p.thing.says(values(p.thing, p.own, self.facts(length=round(p.length, 3), **(self.of_mount(M) if M else {}))))
            if text and text not in out:
                out.append(text)
        return out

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
                    self.clash(already(t, taken[bad]), "rear", *(("crane_at", "crane") if taken[bad] is self.crane else ()), entry=("rear", k))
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
    def allowed(self) -> float:
        """Tonnes on the road, or with a permit what it is built for."""
        A, n = self.axles, self.axles.count
        if self.one("permit") == "yes":
            return A.rated
        most = ALLOWED[n] if n in ALLOWED else min(FIVE, ONE * len(A.front) + THREE[self.one("twins") == "twin"])
        if n == 3 and not (self.one("twins") == "twin" and (self.one("springs") == "air" or sum(a[1] for a in A.rear) > 1 and not A.front_driven)):
            most = 25.0                                                # Annex I 2.3.2: 26 t with twin tyres and air springs, or twin tyres on each driven axle
        if n == 4:
            most = min(most, 5.0 * abs(self.xs[0][0] - self.xs[-1][0]))  # Annex I 4.3
        return round(min(most, A.rated), 2)

    def weigh(self) -> None:
        A = self.axles
        front = sum(x for x in A.front) / len(A.front)
        back = -self.wb + sum(a[0] * (.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear) / sum((.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear)
        self.kerb = sum(A.kerb) + self.cab.tonnes
        on = [(self.cab.tonnes, self.seam.back / 2)]                    # (tonnes, where)
        body_v = self.body_values()
        if not self.tractor:
            on.append((self.body.tonnes(body_v), self.body_front - self.bed / 2))
        if self.crane:
            on.append((self.crane.tonnes(self.crane_v), self.crane_x - .3))
        for p in self.puts:
            on.append((p.thing.tonnes(values(p.thing, p.own, self.facts(side=p.side, length=p.length))), p.at[0] - p.length / 2))
        own = self.empty = sum(A.kerb) + sum(m for m, _x in on)
        most = self.most = self.allowed()
        least = self.body.least(body_v) if not self.tractor else 8.0
        load = self.num("load")
        room = most - own
        if load is None:
            load = max(0.0, math.floor(room * 2 + 1e-6) / 2)
            load = min(load, 30.0)
            if room < least - 1e-6:
                self.clash(f"Empty it weighs {own:.1f} t and may weigh {most:.0f} t on {A.count} axles: {max(0, room):.1f} t are left, a {small(self.body.label)} needs {least:.1f} t",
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
    def waist(self) -> float:
        return self.cab.waist(self.cab_values()) + self.drop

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
        v = values(self.body, own, {**facts, "bed": L})
        return Values(self.body, {**v._got, "length": round(L, 4)})

    def size(self) -> Size:
        rear, top, wide = self.end - .05, self.top, max(2.5, self.seam.width)
        for p in self.puts:
            if p.field == "rear":
                rear = min(rear, self.end - p.thing.room(values(p.thing, p.own, self.facts())))
        if not self.tractor:
            v = self.body_values()
            top, wide = max(top, self.frame_z + self.body.high(v)), max(wide, self.body.width(v))
        if self.crane:
            top, wide = max(top, self.frame_z + self.crane.high(self.crane_v)), max(wide, self.crane.width(self.crane_v))
        front = self.seam.front + max([0.0] + [p.thing.room(values(p.thing, p.own, self.facts())) for p in self.puts if p.field == "front"])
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

    def listed(self, name: str) -> list:
        """The things of a list as they were chosen, the usual ones that found a place when nobody chose: to choose one more, or one less."""
        got, chosen = self.many(name)
        if chosen:
            return list(self.sp[name])
        there = {p.number for p in self.puts if p.field == name}
        return [[i, own] if own else i for k, (i, own) in enumerate(got) if k in there]

    def places(self) -> list:
        """What hangs on the frame's sides, for whoever asks: [(id, "left" / "right", from x, to x)]."""
        return [(p.thing.id, p.field, p.at[0], round(p.at[0] - p.length, 4)) for p in self.puts if p.field in ("left", "right")]

    def axle_list(self) -> list:
        """As ``kit.Axle``: what the rig, the dirt and the far shape need."""
        out, r = [], self.tyre[0]
        for k, (x, steered, driven, twin, _lift) in enumerate(self.xs):
            names = {0: ("wheel_fl", "wheel_fr"), 1: ("wheel_rl", "wheel_rr")}.get(k, (f"wheel_l{k + 1}", f"wheel_r{k + 1}"))
            w, y, two = self.wheel_at(k)
            out.append(Axle(x, y - (w / 2 + .015 if two else 0), r, 2 * w + .03 if two else w, {"L": names[0], "R": names[1]}, steered=steered, driven=driven, twin=two, up=self.wheel_z(k)))
        return out

    def wheel_z(self, k: int) -> float:
        """The wheels' middle above the road: a lifted axle stands higher."""
        return round(self.axle_z + (LIFT if self.xs[k][4] and self.one("lift_axle") == "up" else 0.0), 4)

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
        P, out = Piece, []
        r = self.tyre[0]
        out.append(P(self.cab, self.cab_values(), (0.0, 0.0, round(self.drop, 4)), kind="cab"))
        z = self.frame_z
        shape = {i: F.module("shape", i) for i in ("rails", "axle", "wheel")}
        out.append(P(shape["rails"], values(shape["rails"], {}, self.facts(front=round(min(1.0, self.seam.front - .45), 2), length=round(-self.end, 4), motor="electric" if "traction" in self.tags else "diesel", axles_x=tuple(a[0] for a in self.xs[len(self.axles.front):]))),
                     (0.0, 0.0, z), kind="rails"))
        for p in self.puts:
            if p.field == "rear":
                out.append(P(p.thing, values(p.thing, p.own, self.facts()), p.at, kind="thing"))
        shafts, fronts = SHAFT, len(self.axles.front)
        drives = [k for k, a in enumerate(self.xs) if a[2] and k >= fronts]
        for k, (x, steered, driven, twin, lifts) in enumerate(self.xs):
            w, y, two = self.wheel_at(k)
            lead = k < fronts
            pair = next((j for j in (k - 1, k + 1) if j in drives), None) if k in drives else None
            f = self.facts(steered=steered, driven=driven, twin=two, track=y, tyre_w=w, to_axle=round(shafts - x, 3) if driven and not lead else 0.0, axle_z=self.wheel_z(k), lead=lead, first=k == 0,
                           partner=round((self.xs[pair][0] - x) / 2, 4) if pair is not None else 0.0, lifts=lifts, pusher=not lead and not driven and k < drives[0])
            if driven and not lead:
                shafts = round(x - .315, 3)
            out.append(P(shape["axle"], values(shape["axle"], {}, f), (x, 0.0, 0.0), kind="axle", prefix=f"axle{k + 1}."))
            a = self.axle_list()[k]
            fw = {**f, "steered": lead, "driven": driven and not lead, "tyre_r": r}
            v = values(shape["wheel"], {}, fw)
            out.append(P(shape["wheel"], v, (x, y, self.wheel_z(k)), node=a.wheels["L"], kind="wheel"))
            out.append(P(shape["wheel"], v, (x, -y, self.wheel_z(k)), (-1, -1), node=a.wheels["R"], kind="wheel"))
        for p in self.puts:
            if p.field == "rear":
                continue
            M = self.seam.mount(p.thing.mount) if p.thing.mount else None
            v = values(p.thing, p.own, self.facts(length=round(p.length, 3), **(self.of_mount(M) if M else {})))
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
