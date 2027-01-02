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

import functools
import math
from dataclasses import dataclass, replace
from typing import Optional

from . import cab_move, cab_room as CR, slots as SL, spec as SP, truck_frame as F
from .body_places import Board
from .kit import Axle
from .modular import Clash, Piece, Values, first, pack, small, strange, values
from .spec import Size, entry
from .truck_drive import Drive

GAP = .05                               # metres between the cab's back wall and a body (the Volvo sheets' "front clearance of 50 mm")
BOGIE = 1.37                            # metres between two rear axles (Volvo: overall length = front + wheelbase + 1.37 + frame behind)
SHARE = .42                             # the frame behind the last axle as a share of the wheelbase, when nothing is said
BESIDE = .04                            # metres between two things on the frame's side
ROUND = .13                             # what a wheel with its mudguard takes beyond the tyre, along the frame
TAIL = .22                              # the last metres of the frame: lamps and underrun bar
LIFT = .08                              # a lifted axle stands this much higher
OVER_WHEEL, ENGINE = .11, -.74           # a crane over a wheel stands on beams so high; x where the engine ends
RAILS = .20                             # a crane on rails stands at least this far behind the bed's front wall
FIFTH = .175                            # the fifth wheel's plate above the frame
CORNER = 1.65                           # … and to its corner where that comes past the air deflectors at the cab's sides (1.18 m out), with a hand's room
TURN = 2.04                             # metres from the king pin to the farthest point of a trailer's front (Directive 96/53/EC, Annex I 4.4)
FRONT_AXLE = 9.0                        # tonnes on a steered front axle (Volvo FMX 8 x 4 tridem: 9 t by design, 8 t on the road)
ALLOWED = {2: 18.0, 3: 26.0, 4: 32.0}   # tonnes by the number of axles (Directive 96/53/EC, Annex I 2.3)
FIVE = 50.0                             # tonnes of one truck in the Netherlands (RDW, page 7): the directive says nothing about five axles. It is less when
ONE, THREE = 10.0, {True: 27.0, False: 24.0}     # its axles may not carry it: tonnes on one axle not driven; on three close ones, two driven, with twin tyres or without (pages 8, 9)

FRONT_ROOM = .12                        # metres a frame stands higher over a driven front axle: its differential clears the oil pan


def level(kind: str) -> bool:
    """Springs that keep the frame at its height, whatever the load."""
    return kind in ("air", "air_two", "independent", "hydraulic")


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
    tractor = False                                                  # (said here too: vans and buses take this class over)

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
        seam = self.cab.seam(self.cab_values())
        self.previous = sp.get("engine") is None and sp.get("quality") != "full"
        if self.previous:
            self.level_z = self.frame_z
            if self.body.id == "suction_dig":                         # 0903b moved the last wheel forward on new builds
                self.body = replace(self.body, hangs=0.0, short_frame=False)
        self.seam = self.cab.seam(self.cab_values()) if not self.previous and self.stands(seam) else seam
        self.drop = self.frame_z - self.seam.frame                   # the cab stands with the frame
        self.nose = self.seam.front                                    # the frame does not get longer with another bumper
        self.parts = SL.Fits(self, self.cab, self.cab_values(), F.SHELF)       # what stands in the cab's slots
        self.seam = self.parts.seam(self.seam)
        for i, why in self.inner[1] if CR.wanted(self) else ():        # (only what was chosen needs the room now)
            self.clash(why, i, "cab")
        self.lengthwise()
        self.sides()
        self.cab_things()
        self.rear_things()
        self.on_body()
        self.needs()
        self.drive = Drive(self, F.SHELF)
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
        body = self.body.usual
        got = [entry(e) for src in (self.cab.usual, body(self.own("body", self.body)) if callable(body) else body) for e in src.get(i, ())]
        known = [e for e in got if f.option(e[0])]
        if "emergency" in self.body.gives:                            # blue lights take the place of a cab's own amber ones
            known = [e for e in known if e[0] not in ("beacons", "light_bar")]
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
        rear, front = self.one("springs"), self.one("springs_front")
        if self.one("height") == "low" and not (level(rear) and (front == "auto" or level(front))):
            self.clash("A low frame needs air springs", "height", "springs", "springs_front")
        if self.axles.front_driven and self.one("height") == "low":
            self.clash("A driven front axle does not fit under a low frame", "height", "axles")
        self.kind = {"twin": (2 * w + .03, True, w), "single": (w, False, w), "wide": (.385, False, .385)}[self.one("twins")]
        if self.one("twins") == "wide" and r < .49:
            self.clash("There are no wide single tyres as small as these", "twins", "tyre")
        if self.one("twins") == "single" and self.axles.count > 1 and w < .28 and self.axles.count > 2:
            self.clash("Single tyres this small do not carry more than two axles' load", "twins", "tyre", "axles")

    # ------------------------------------------------------------------ what the axles hang on, what drives them (task 0896b)
    def spring(self, k: int) -> str:
        """What axle ``k`` hangs on, of ``chassis/springs.KINDS``."""
        n, rear = len(self.axles.front), self.one("springs")
        if k < n:
            f = self.one("springs_front")
            return f if f not in ("", "auto") else "steel" if rear in ("steel", "leaves", "rubber") else "hydraulic" if rear == "hydraulic" else "air"
        driven = self.axles.rear[k - n][1]
        return rear if driven or level(rear) else "air"                # (an axle that only carries stands on air beside leaves, too: it has to be lifted)

    def final(self) -> str:
        """Where the driven rear axles have their last reduction."""
        if self.one("engine") == "electric_axle":
            return "electric"
        f = self.one("final_drive")
        return f if f not in ("", "auto") else "hub" if self.axles.front_driven else "single"

    def stands(self, s) -> bool:
        """The frame's height after what the axles ask for: more room over a driven front axle, less with a load on leaves. True = it changed."""
        from .chassis.springs import KINDS
        z, c = self.frame_z, self.cab
        if self.axles.front_driven:
            z = max(z, min(z + FRONT_ROOM, s.frame + c.lift[1]))
        load, k = self.num("load"), KINDS.get(self.one("springs"))
        if k is not None and k.rise and c.usual.get("springs") not in ("steel", "leaves"):      # leaves: an empty truck stands higher (a cab that was drawn on leaves stands so already)
            z = max(z, min(z + k.rise, s.frame + c.lift[1]))
        self.level_z = round(z, 4)                                    # … unladen
        if load and k is not None and k.sinks:
            z = min(z, max(z - k.sinks * min(1.0, load / max(1.0, self.axles.rated - sum(self.axles.kerb))), s.frame + c.lift[0]))
        if self.axles.pulls[0]:
            z = max(z, self.axle_z + .58)                            # loaded, before the front stop
        got, self.frame_z = self.frame_z, round(z, 4)
        return got != self.frame_z

    def drives(self) -> None:
        """What of springs, drives and locks does not go together."""
        A, rear, front, final = self.axles, self.one("springs"), self.one("springs_front"), self.one("final_drive")
        many = sum(1 for a in A.rear if a[1])
        oil = self.one("front_drive") == "hydraulic"
        if rear == "rubber" and many < 2:
            self.clash("A walking beam on rubber blocks carries two driven axles, this truck has one", "springs", "axles")
        if front == "independent" and (A.front_driven or oil):
            self.clash("Independent front wheels are steered only: a driven front axle needs its housing between the wheels" if A.front_driven else "Oil motors in the hubs need a front axle with a beam, not independent wheels", "springs_front", "axles", "front_drive")
        if front == "independent" and len(A.front) > 1:
            self.clash("Independent front wheels are made for one front axle, this truck has two", "springs_front", "axles")
        if self.final() == "electric":
            if final not in ("auto", ""):
                self.clash("Motors on the axle have their own reduction. Set Driven axles to As usual for this truck.", "engine", "final_drive")
            if "traction" not in self.tags:
                self.clash("Motors on the axle need traction batteries on the frame", "final_drive", "left", "right", "behind")
            if A.front_driven:
                self.clash("There is no electric drive for a driven front axle", "final_drive", "axles")
            if oil:
                self.clash("The oil pump of driven front hubs sits on the gearbox: a truck with motors on its axle has none", "front_drive", "final_drive")
        if final == "hub" and self.tyre[2] < .28:
            self.clash("Hub reduction needs wheels of 22.5 inch", "final_drive", "tyre")
        if A.front_driven and self.tyre[2] < .28:
            self.clash("A driven front axle needs wheels of 22.5 inch", "axles", "tyre")
        if self.one("locks") == "all" and not A.front_driven:
            self.clash("There is no driven front axle to lock", "locks", "axles")

    def more(self) -> float:
        """Tonnes that springs, drives and locks add to the sheet's own weight (``chassis/springs.py``, ``chassis/driven.py``: what is an estimate there)."""
        from .chassis import driven as D, springs
        n, usual = len(self.axles.front), "hub" if self.axles.front_driven else "single"
        out = sum(springs.KINDS[self.spring(k)].mass for k in range(self.axles.count))
        many = sum(1 for a in self.axles.rear if a[1])
        out += many * (D.MASS[self.final()] - D.MASS[usual]) + (D.MOTOR_MASS if self.one("front_drive") == "hydraulic" else 0.0)
        out -= D.LOCK_MASS * many if self.one("locks") == "none" else 0.0
        return round(out + (D.LOCK_MASS * n if self.one("locks") == "all" else 0.0), 3)

    def axle_facts(self) -> list:
        """What each axle brings, front to back: {"springs", "final", "clear": metres free over the road under its lowest part, "travel": (down, up)
        from where it stands now, "lock"}. For the page, and for 0847's rig."""
        from .chassis import axle as X
        out = []
        for p in self.pieces():
            if p.kind != "axle" or "lead" not in p.module.asks:
                continue
            down, up = X.travel(p.v)
            up = max(.03, up - (self.level_z - self.frame_z))
            if not self.previous and p.v.first and p.v.driven:
                # The 16 l sump first meets the hub-reduction differential at
                # 625 mm between axle and rail top with the ordinary mounts.
                up = min(up, self.frame_z - p.v.axle_z + self.drive.rise - .635)
            out.append({"springs": p.v.springs, "final": p.v.final, "clear": round(X.lowest(p.v), 3), "travel": (down, round(up, 3)), "lock": p.v.lock, "hub": p.v.hub_drive})
        return out

    def facts(self, **more) -> dict:
        r, w, rim = self.tyre
        got = {"@": (F.SHELF, self), "frame_z": self.frame_z, "axle_z": self.axle_z, "tyre_r": r, "tyre_w": w, "rim_r": rim, "rim": self.one("rim"), "tread": self.one("tread"),
               "springs": self.one("springs") or "air", "guards": self.one("guards"), "hubs": self.one("hubs"), "doors": self.one("doors"), "cab_size": self.one("cab")}
        if hasattr(self, "seam"):
            got.update(cab_back=self.seam.back, cab_roof=self.seam.roof + self.drop, cab_width=self.seam.width)
        for n in ("gap", "wide", "bed"):
            if hasattr(self, n):
                got[n] = getattr(self, n)
        return {**got, **more}

    def cab_values(self):
        own = {**self.own("cab", self.cab), }
        v = values(self.cab, own, self.facts(**({"free": self.room_behind()} if hasattr(self, "gap") else {})))
        return Values(self.cab, {**v._got, "cab_size": self.one("cab"), "bonnet": self.one("bonnet") if self.cab.bonnets else "", "doors": self.one("doors"), **({"drive": "right"} if self.one("drive") == "right" else {})})

    # ------------------------------------------------------------------ inside the cab, at the level "Full" (task 1017a)
    @functools.cached_property
    def room(self):
        """The room of this cab (``cab_room.Room``)."""
        return CR.room_of(self.cab, self.cab_values())

    @functools.cached_property
    def inner(self) -> tuple:
        """([what stands in the cab], [(slot, why what was chosen does not go there)])."""
        return CR.filled(self.room, CR.wanted(self), self.own, self.one("cab_set") if "cab_set" in self.f else CR.STANDARD)

    def full_pieces(self) -> list:
        """``pieces()`` for "Full": the cab without the simple things of the slots that are filled, and what stands in them instead."""
        if self.previous:
            return F.FRAME.layout({**self.sp, "quality": "full"}).full_pieces()
        out = self.pieces(full=True)
        i = next(k for k, p in enumerate(out) if p.kind == "cab")
        out[i], more = CR.pieces(out[i], self.room, self.inner[0], self.sp["kind"])
        # Only the Full rail mesh depends on the feet of the selected
        # bumper and steps. Keep the datums in its piece key, in rail space.
        from .cab_behind import impact, steps
        j = next(k for k, p in enumerate(out) if p.kind == "rails")
        rail = out[j]
        feet = {}
        for st in self.inner[0]:
            station = {"behind_steps": steps.toes, "behind_bumper": impact.shoes}.get(st.place.slot)
            if station:
                x, y, z = st.place.at
                feet[st.place.slot] = tuple((round(x+a, 5), round(y+b, 5), round(z+d-self.seam.frame, 5))
                                            for a, b, d in station(st.v))
        out[j] = replace(rail, v=Values(rail.module, {**rail.v._got, "cab_feet": feet}))
        from .cab_behind.cooling import installed
        return installed(out + more)

    def room_behind(self) -> float:
        """Metres behind the cab's back wall up to the crane, the body or the trailer's coupling, in steps: few different cabs."""
        to = self.crane_x if self.crane and self.one("crane_at") == "behind_cab" else self.seam.back - self.gap
        room = self.seam.back - to
        if self.tractor and self.seam.middle is not None:
            room = min(room, self.seam.back - self.fifth_x - CORNER)                                             # the air deflectors end before a trailer's corner that comes round
        return round(min(.8, max(0.0, math.floor(room * 10 + 1e-6) / 10)), 1)

    # ------------------------------------------------------------------ along the truck
    def lengthwise(self) -> None:
        A, s = self.axles, self.seam
        if s.frame + self.cab.lift[0] - 1e-6 > self.frame_z or self.frame_z > s.frame + self.cab.lift[1] + 1e-6:
            self.clash(f"This cab does not stand on a frame {m2(self.frame_z)} high: from {m2(s.frame + self.cab.lift[0])} to {m2(s.frame + self.cab.lift[1])}", "height", "tyre", "cab")
        if len(A.front) > 1 and A.front[1] + self.tyre[0] > s.back + .02:
            self.clash(f"{A.label}: the second axle's wheels stand under this cab", "axles", "cab")
        # behind the cab
        x, self.behind = s.back - s.behind, []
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
            self.behind.append((t, k, own, x if room > 0 else s.back))     # (flat ones stand at the back wall itself)
            x -= room
        crane, self.crane_x, self.crane_z, self.bed_split = self.crane, None, 0.0, None
        self.crane_v = values(crane, self.own("crane", crane), self.facts()) if crane else None
        place = self.one("crane_at") if crane else ""
        room = crane.room(self.crane_v) if crane else 0.0
        if place == "behind_cab":
            self.crane_x = x - .02
            x -= room + .04
        tail = room + .04 if place == "rear" else 0.0
        middle = room + .04 if place == "middle" else 0.0
        front = self.body_front = round(x - GAP - (0.0 if self.tractor else self.body.clear), 4)
        last = A.rear[-1][0]
        lo, hi = A.wheelbase
        if (self.body.over or self.body.short_frame) and A.short and not self.tractor:
            lo = A.short
        least, share, most = A.overhang
        if self.body.hangs and not self.tractor:                      # the last wheel stands clear of what hangs down at the body's rear end
            least = max(least, round(self.body.hangs + tail + self.tyre[0] + ROUND, 3))
        wb, ov, L = self.num("wheelbase"), self.num("overhang"), self.num("body_length")
        if self.tractor:
            if not A.tractor:
                self.clash(f"There is no {A.label} with a fifth wheel", "axles", "body")
            lo, hi = A.tractor or A.wheelbase
            if s.middle is not None and x > s.back - s.behind - 1e-6:   # (nothing stands behind the cab but its own intake)
                x = s.back - s.middle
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
            if self.body.wants is not None:
                usual = self.body.wants(self.own("body", self.body))
            over = self.body.over
            fixed = front - tail - middle + over                       # (a body that reaches ``over`` metres behind the frame)

            def ends(w, o):
                return fixed - (-w + last - o)                         # the body's length with this wheelbase and overhang
            top = min(most, share * hi)
            if L is None and wb is None:
                L = min(max(usual, l0, ends(lo, least)), l1, ends(hi, min(top, share * hi)))
                if self.sp.get("permit") != "yes":
                    L = min(L, SP.LEGAL["length"] + self.cab.longer - (s.front - fixed) - max(over, self.rear_room()))
                n = max(0, math.floor((L - l0) / step + 1e-6), math.ceil((min(l1, ends(lo, least)) - l0) / step - 1e-6))
                L = l0 + n * step
            if L is not None:
                need = L - fixed + last                                # wheelbase + overhang
                if wb is None:
                    want = need - ov if ov is not None else need - max(least, self.tyre[0] + .30) if over else need / (1 + SHARE)
                    wb = min(hi, max(lo, round(want / .05) * .05))
                    if ov is None and need - wb < least:
                        wb = max(lo, math.floor((need - least) / .05 + 1e-6) * .05)
                    if ov is None and need - wb > min(most, share * wb):
                        wb = min(hi, math.ceil(need / (1 + share) / .05 - 1e-6) * .05)
                ov2 = need - wb
                back = min(over, least - ov2) if over and ov is None else 0.0        # a short one stands further forward over its frame
                if back > 0:
                    over, fixed, ov2 = over - back, fixed - back, ov2 + back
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
            if place == "rails":
                self.crane_x = front - RAILS - (self.crane_v.along or 0.0)
                self.crane_z = self.floor_at
        if not lo - 1e-6 <= wb <= hi + 1e-6:
            self.clash(f"{A.label}: the wheelbase is from {m2(lo)} to {m2(hi)}, not {m2(wb)}", "wheelbase", "axles", "body")
        if crane and self.crane_x is None:
            self.crane_x = end + room
        if self.tractor and crane and place != "behind_cab":
            self.clash("A tractor carries its crane behind the cab", "crane_at", "crane", "body")
        if crane and place != "rails" and (any(self.crane_x - room - .35 < q < self.crane_x + .35 for q in [*A.front, *(-wb + y[0] for y in A.rear)]) or self.crane_x > ENGINE):
            self.crane_z = OVER_WHEEL                                  # its beams pass over the mudguards, the engine's end
        self.wb, self.ov, self.end = round(wb, 4), round(ov, 4), round(end, 4)
        self.over = 0.0 if self.tractor else round(max(0.0, self.end + tail - self.body_front + self.bed + middle), 4) if self.body.over else 0.0
        self.xs = [(x, True, d, False, False) for x, d in zip(A.front, A.pulls)] + [(round(-wb + x, 4), st, dr, tw, li) for x, dr, st, tw, li in A.rear]
        low = None if self.tractor else self.body.over_tyres
        if low is not None and max(self.wheel_z(k) for k in range(len(self.xs))) + self.tyre[0] > self.frame_z + low + .02:
            self.clash(f"The {small(self.body.label)} lies just over the tyres: no axle can be lifted under it", "lift_axle", "body")
        if crane and place != "rails" and not self.previous:
            # Size the support beams for the actual guards, including the
            # second steering axle and any raised tag. The first has a cab arch.
            from .chassis.guards import running_radius
            axle = F.module("shape", "axle")
            for k, x, facts in self.axle_stations():
                if not k:
                    continue
                radius = running_radius(values(axle, {}, facts)) + .030  # crown and ribs
                gap = max(0., x - self.crane_x, self.crane_x - room - x)
                if gap < radius:
                    height = facts["axle_z"] + math.sqrt(radius**2 - gap**2)
                    self.crane_z = max(self.crane_z, round(height - self.frame_z, 4))
        if crane:                                                      # what it sees of the truck it stands on
            q = self.crane_x
            self.crane_v = values(crane, self.own("crane", crane), self.facts(frame_z=round(self.frame_z + self.crane_z, 4), to_board=round(front - q, 4), bed_floor=self.crane_z, to_front=round(s.front - q, 4), to_rear=round(self.end - q, 4), to_wheel=round(self.xs[-1][0] - self.tyre[0] - self.end, 4),
                                                                              wheels_at=tuple(round(x[0] - q, 4) for x in self.xs)))
        self.said.update(wheelbase=round(wb, 2), overhang=round(ov, 2), body_length=self.bed)

    def rear_room(self) -> float:
        """How far things stand out behind the frame."""
        got, _ = self.many("rear")
        return max([.05] + [F.module("thing", i).room(values(F.module("thing", i), own, self.facts())) for i, own in got])

    # ------------------------------------------------------------------ the frame's sides
    def stretches(self) -> list:
        """The free stretches of the frame's sides; a crane has its own piece of the truck to itself, its support legs hang there."""
        free = self.between_wheels()
        # The bottle rack occupies the full frame width, including the space for a brush motor.
        for t, _, own, x in self.behind:
            if t.id == "hydrogen":
                end = x - t.room(values(t, own, self.facts(gap=0.0))) - BESIDE
                free = [(min(a, end), b) for a, b in free if min(a, end) - b > .05]

        took = []
        if self.crane and self.one("crane_at") != "rails":
            took.append((self.crane_x + BESIDE, self.crane_x - self.crane.room(self.crane_v) - BESIDE))
        if self.crane:
            took += [(self.crane_x + a, self.crane_x + b) for a, b in self.crane.hangs(self.crane_v)]
        for a, b in took:
            free = [q for x0, x1 in free for q in ((x0, max(x1, min(x0, a))), (min(x0, max(x1, b)), x1)) if q[0] - q[1] > .05]
        for d0, d1 in () if self.tractor else self.body.beside(dict(self.own("body", self.body), length=self.bed)):
            a, b = self.body_front - d0 + BESIDE, self.body_front - d1 - BESIDE
            free = [q for x0, x1 in free for q in ((x0, max(x1, min(x0, a))), (min(x0, max(x1, b)), x1)) if q[0] - q[1] > .05]
        return free

    def between_wheels(self) -> list:
        """The free pieces of the frame's side: [(from, to)] front to back."""
        r = self.tyre[0] + ROUND
        cuts = sorted(((x + r, x - r) for x, *_ in self.xs), reverse=True)
        out, at, rear = [], self.seam.side, self.end + max(TAIL, 0.0 if self.tractor else self.body.hangs)
        for a, b in cuts:
            if at - a > .15:
                out.append((at, a))
            at = min(at, b)
        if at - rear > .15:
            out.append((at, rear))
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
        self.top = max(self.seam.roof, self.parts.top()) + self.drop
        if self.one("permit") == "yes":
            self.brings = {"roof": "beacon", "front": "marks", "rear": "marks"}
        else:
            self.brings = {}
        taken = self.parts.on_mounts()
        for name in ("roof", "front", "side"):
            got, chosen = self.with_permit(name)
            mine = len(self.many(name)[0]) if chosen else 0            # (what a wide load brings comes after them and stays away without a word)
            for k, (i, own) in enumerate(got):
                t = F.module("thing", i)
                M = self.seam.mounts.get(t.mount)
                if M is None:
                    if k < mine:
                        self.clash(f"This cab has no place for this: {small(t.label)}", name, *(f.slot.id for f in self.parts), "cab", entry=(name, k))
                    continue
                facts = self.facts(half=M.half, deep=M.deep)
                f = next((f for f in t.fields if f.id == t.grow), None)
                if f is not None and own.get(f.id) is None:            # as high as it likes to be, and the truck stays under the law's height
                    fits = lambda x: at[2] + t.high(values(t, {**own, f.id: x}, facts)) <= SP.LEGAL["height"] + 1e-6        # noqa: E731
                    at = (M.at[0], M.at[1], M.at[2] + self.drop)
                    n = int(round((min(t.likes or f.hi, f.hi) - f.lo) / f.step))
                    own = {**own, f.id: next((x for q in range(n, 0, -1) if fits(x := round(f.lo + q * f.step, 4))), f.lo)}
                v = values(t, own, facts)
                rects = [(t.mount, *r) for r in t.area(v)]
                out = next((r for r in rects if max(-r[1], r[2]) > M.half + 1e-6 or max(-r[3], r[4]) > M.deep + 1e-6), None)
                hit = next((o for o, qs in taken for q in qs for r in rects if q[0] == r[0] and q[1] < r[2] - 1e-6 and r[1] < q[2] - 1e-6 and q[3] < r[4] - 1e-6 and r[3] < q[4] - 1e-6), None)
                if out or hit:
                    if k < mine:
                        self.clash(f"{t.label}: there is no room on this cab" if out else already(t, hit),
                                   name, *(("cab", *(f.slot.id for f in self.parts)) if out else (hit.slot,) if hit.role == "part" else ()), entry=(name, k))
                    continue
                if i == "ladder":
                    from .extras._mounts import ladder_seats
                    low, high = ladder_seats(self)
                    if high-low < .45:
                        if k < mine:
                            self.clash("Ladder: too little space between the window and locker", name, "cab", entry=(name, k))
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
            self.top = max(self.top, self.frame_z + t.high(values(t, own, self.facts())))

    def with_permit(self, name) -> tuple:
        """The things of a list, and what a wide or long load brings when it is not there yet."""
        got, chosen = self.many(name)
        tag = self.brings.get(name)
        if tag and not any(tag in F.module("thing", i).gives for i, _o in got):
            if tag == "beacon":
                # Keep the front rail free where the normal rear feet fit.
                # A low sleeper can have a fairing instead of a rear mount.
                rear = "roof_rear" in self.seam.mounts and "roof_rear" not in self.parts.held
                rear = rear and not any(i == "spoiler" for i, _ in got)
                t = F.module("thing", "beacons" if rear else "front_beacons")
            else:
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

    # ------------------------------------------------------------------ what is set on the body's walls
    def on_body(self) -> None:
        """Doors, windows … in their places (``board``); what cannot stand where it was put, in a sentence each."""
        self.board, f = None, self.f.get("body_places")
        if f is None or self.body.walls is None or self.tractor:
            return
        v, said = self.body_values(), self.sp.get("body_places")
        said = said if f.takes(said) else None
        self.board = Board(self.body.walls(v, self), self.body.stands(v) if said is None else said)
        if said is not None:
            for k, why in self.board.faults.items():
                self.clash(why, "body_places", entry=("body_places", k))

    def beside_frame(self, sign: int, a: float, e: float) -> tuple:
        """Under the floor beside the frame, metres behind the body's front wall from ``a`` to ``e``: ((from, to, nothing hangs there?), …) without a wheel."""
        x0, out = self.body_front, []
        hang = [(x0 - p.at[0], x0 - p.at[0] + p.length) for p in self.puts if p.field == ("left" if sign > 0 else "right")]
        for x, y in self.free:
            d0, d1 = max(a, x0 - x), min(e, x0 - y)
            if d1 - d0 > .1:
                full, at = [], d0
                for h0, h1 in sorted(hang):
                    if h0 - .03 > at:
                        full.append((at, min(d1, h0 - .03)))
                    at = max(at, h1 + .03)
                full.append((at, d1))
                out += [(round(d0, 3), round(d1, 3), False), *((round(p, 3), round(q, 3), True) for p, q in full if q - p > .3)]
        return tuple(out)

    # ------------------------------------------------------------------ what must be there
    def needs(self) -> None:
        tags = {*self.body.gives, *self.axles.gives, *self.cab.gives, *self.parts.gives(), *(self.crane.gives if self.crane else ()), *(g for p in self.puts for g in p.thing.gives),
                f"{self.axles.count}_axles", *(("air" if level(self.one("springs")) else "steel",) if self.one("springs") else ()), "crane_" + self.one("crane_at") if self.crane else "", "rigid" if not self.tractor else "tractor"}
        self.tags = tags
        if hasattr(self, "level_z"):
            self.drives()
        for m, fields, e in [(self.body, ("body",), None), (self.cab, ("cab",), None), *self.parts.needs(), *([(self.crane, ("crane", "crane_at"), None)] if self.crane else ()),
                             *((p.thing, (p.field,), (p.field, p.number)) for p in self.puts)]:
            for tag, why in m.needs:
                if (tag[1:] in tags) if tag.startswith("-") else tag not in tags:
                    if e is not None and not self.many(e[0])[1]:
                        self.puts = [q for q in self.puts if (q.field, q.number) != e]       # the usual ones just stay away
                        break
                    self.clash(why, *fields, "body", "axles", "crane", "crane_at", entry=e)
        for text, fields in self.body.check(self.body_values(), self):
            self.clash(text, *fields)
        if self.crane:
            # A carrier with the box off it has the same headroom as an open bed.
            free = self.tractor or ("open" in self.body.gives and "works" not in self.body.gives) or ("container" in self.body.gives and self.one("body_kind") == "none")
            if self.one("crane_at") == "rails" and self.one("body_cargo") not in ("", "empty"):
                self.clash("The crane runs along the floor: leave the bed empty to keep its rails clear", "body_cargo", "crane", "crane_at", "body")
            if "low_boom" in tags and self.one("crane_at") == "behind_cab" and self.one("crane_pose") == "bed" and self.one("body_head") == "mesh":
                self.clash("The boom cylinder needs a lower front wall when it lies over the bed", "body_head", "crane_pose", "crane_at", "crane", "body")
            if not free and self.one("crane_pose") == "bed" and self.one("crane_mount") != "off":
                if self.crane.id == "loader" and "container" in self.body.gives:
                    self.clash("Fold the loader before putting a container or swap body on the bed",
                               "crane_pose", "body_kind", "crane", "body")
                else:
                    self.clash(f"The boom needs an open bed: it would lie through the {small(self.body.label)}",
                               "body", "body_kind", "crane", "crane_pose", "crane_mount")
            n = self.crane.axles(self.crane_v)
            if n > self.axles.count:
                self.clash(f"This crane needs a truck with at least {n} axles", "axles", "crane", "crane_size")
            for why, own in self.crane.wrong(self.crane_v):
                self.clash(why, *(o if o in ("crane_at", "axles", "front", "rear", "body_length") else "crane_" + o for o in own))

    # ------------------------------------------------------------------ what it weighs
    def allowed(self) -> float:
        """Tonnes on the road, or with a permit what it is built for."""
        A, n = self.axles, self.axles.count
        if self.one("permit") == "yes":
            return A.rated
        most = ALLOWED[n] if n in ALLOWED else min(FIVE, ONE * len(A.front) + THREE[self.one("twins") == "twin"])
        if n == 3 and not (self.one("twins") == "twin" and (level(self.one("springs")) or sum(a[1] for a in A.rear) > 1 and not A.front_driven)):
            most = 25.0                                                # Annex I 2.3.2: 26 t with twin tyres and air springs, or twin tyres on each driven axle
        if n == 4:
            most = min(most, 5.0 * abs(self.xs[0][0] - self.xs[-1][0]))  # Annex I 4.3
        return round(min(most, A.rated), 2)

    def weigh(self) -> None:
        A = self.axles
        front = sum(x for x in A.front) / len(A.front)
        back = -self.wb + sum(a[0] * (.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear) / sum((.65 if not a[1] and len(A.rear) == 2 else 1) for a in A.rear)
        more = self.more()
        self.kerb = sum(A.kerb) + self.cab.tonnes + more
        on = [(self.cab.tonnes, self.seam.back / 2), *self.parts.tonnes(), (self.drive.more, 0.0)]     # (tonnes, where)
        body_v = self.body_values()
        if not self.tractor:
            on.append((self.body.tonnes(body_v), self.body_front - self.bed / 2))
        if self.crane:
            on.append((self.crane.tonnes(self.crane_v), self.crane_x - .3))
        for p in self.puts:
            on.append((p.thing.tonnes(values(p.thing, p.own, self.facts(side=p.side, length=p.length))), p.at[0] - p.length / 2))
        if self.final() == "electric":
            from .chassis.driven import MASS
            # A tag or pusher shifts the group's centre away from the motor.
            for x, driven, *_ in A.rear:
                if driven:
                    on.append((MASS["electric"], x - self.wb))
                    more -= MASS["electric"]
        if more:
            on.append((more, back))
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
            put = d.frame.layout(t).swing() if d.frame is not None else None       # (one put together from modules knows its corners)
            swing = min(TURN, math.hypot(s.front - pin[0], s.width / 2)) if put is None else put
            free = self.gap
            if swing > free + (1e-6 if put is None else .03):
                self.clash(f"In a bend the trailer's front swings {m2(swing)} round the king pin; to the cab {m2(free)} are free", "trailer", "wheelbase", "behind", "cab")
        elif how == "drawbar":
            gap = (d.frame.layout(t).bar() if d.frame is not None else pin[0] - s.front) - (eye[0] - self.end)
            if gap < .8:
                self.clash(f"Between truck and trailer {m2(max(0, gap))} are left; in a bend they need 0.80 m", "trailer", "rear")
        if d.frame is not None:       # (a trailer put together knows its neck, its legs and its weight)
            from .trailer_space import together
            for text, fields in together(self, d.frame.layout(t)):
                self.clash(text, *fields)

    # ------------------------------------------------------------------ answers
    def gross(self) -> float:
        """Tonnes on the road, without what rests on it from a trailer: empty, with the load that was chosen."""
        return round(self.empty + (self.num("load") or 0.0 if not self.tractor else 0.0), 2)

    def waist(self) -> float:
        return self.cab.waist(self.cab_values()) + self.drop

    def coupling(self) -> dict:
        out = {n: (x, y, round(z + self.drop, 4)) for n, (x, y, z) in self.parts.couplings().items()}
        if self.tractor:
            out["fifth_wheel"] = (self.fifth_x, 0.0, round(self.frame_z + FIFTH, 4))
        for p in self.puts:
            if "drawbar" in p.thing.gives:
                out["drawbar"] = (round(self.end - .12, 4), 0.0, round(self.frame_z - .10, 4))
        return out

    def body_values(self, length=None):
        L = self.bed if length is None else length
        own = self.own("body", self.body)
        if getattr(self, "board", None) is not None and (own.get("places") is not None or self.body.fitted):
            own["places"] = tuple(i.data() for i in self.board.items)  # every number worked out: equal ones are one shape
        facts = self.facts(load=self.num("load") or 0.0, side=1)
        v = values(self.body, own, {**facts, "bed": L})
        return Values(self.body, {**v._got, "length": round(L, 4)})

    def size(self) -> Size:
        rear, top, wide = self.end - max(.05, self.over), self.top, max(2.5, self.seam.width)
        for p in self.puts:
            if p.field == "rear":
                rear = min(rear, self.end - p.thing.room(values(p.thing, p.own, self.facts())))
        if not self.tractor:
            v = self.body_values()
            top, wide = max(top, self.frame_z + self.body.high(v)), max(wide, self.body.width(v))
            rear = min(rear, self.body_front - self.bed - self.body.reach(v))
        if self.crane:
            top, wide = max(top, self.frame_z + self.crane_z + self.crane.high(self.crane_v)), max(wide, self.crane.width(self.crane_v))
        front = self.seam.front + max([0.0] + [p.thing.room(values(p.thing, p.own, self.facts())) for p in self.puts if p.field == "front"] + ([self.crane.ahead(self.crane_v)] if self.crane else []))
        front = front if self.tractor else max(front, self.body_front + self.body.ahead(v))
        return Size(round(rear, 4), round(front, 4), round(wide, 4), round(top, 4), self.body.conditioned, longer=self.cab.longer, special=self.one("permit") == "yes" or self.at_work)

    @property
    def at_work(self) -> bool:
        """Drawn at work (tipped, ramps down): not a truck on the road."""
        return not self.tractor and bool(self.body.standing(self.body_values()))

    @property
    def floor_at(self) -> float:
        """The loading floor's height above the frame."""
        if self.tractor:
            return self.body.floor_at
        L = getattr(self, "bed", 6.0)
        v = values(self.body, self.own("body", self.body), {"bed": L, "frame_z": self.frame_z})
        f = self.body.floor(Values(self.body, {**v._got, "length": round(L, 4)}))
        return self.body.floor_at if f is None else f.z

    def floor(self):
        """The body's floor on the truck (``truck_frame.Floor``; front axle x = 0, road z = 0), None = it has none."""
        f = None if self.tractor else self.body.floor(self.body_values())
        if f is None:
            return None
        x, z = self.body_front, self.frame_z
        return replace(f, z=round(f.z + z, 4), front=round(f.front + x, 4), rear=round(f.rear + x, 4), strong=tuple((round(a + x, 4), b) for a, b in f.strong),
                       lash=tuple((round(a + x, 4), b, round(c + z, 4)) for a, b, c in f.lash))

    def value(self, name: str):
        if name == "engine" and self.previous:
            return "auto"
        if name in self.said and self.num(name) is None:
            return self.said[name]
        f = self.f.get(name)
        if f is not None and f.sort == "number" and name.startswith("body_") and self.num(name) is None:
            return self.body.says(self.body_values()).get(name[5:])
        if f is not None and name == "body_places":
            return self.board.said_now() if self.board else []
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
        if name == "body_places":
            return self.board.listed() if self.board else []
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

    def floors(self) -> list:
        """What one can stand on the truck, in the vehicle's own coordinates: per loading floor its height above the road, from x to x, its width
        and its strongest places (where bearers cross the beams)."""
        out = []
        got = self.body.bearing(self.body_values())
        if got:
            x0 = self.body_front
            out.append({"z": round(self.frame_z + self.floor_at, 4), "x": tuple(round(x0 + x, 4) for x in got["x"]), "width": got["width"],
                        "strong": tuple((round(x0 + x, 4), y) for x in got["strong_x"] for y in got["strong_y"])})
        return out

    def axle_stations(self):
        """Share the installed suspension and tyre sizes with the crane supports."""
        fronts = len(self.axles.front)
        drives = [k for k, a in enumerate(self.xs) if a[2] and k >= fronts]
        pulls = [k for k, a in enumerate(self.xs) if a[2] and k < fronts]
        final = self.final()
        for k, (x, steered, driven, twin, lifts) in enumerate(self.xs):
            w, y, two = self.wheel_at(k)
            lead = k < fronts
            pair = next((j for j in (k - 1, k + 1) if j in drives), None) if k in drives else None
            kind = self.spring(k)
            hub_drive = "planets" if driven and (lead or final == "hub") else "motor" if k == 0 and self.one("front_drive") == "hydraulic" else ""
            locks = self.one("locks")
            f = self.facts(steered=steered, driven=driven, twin=two, track=y, tyre_w=w,
                           axle_z=self.wheel_z(k), lead=lead, first=k == 0,
                           partner=round((self.xs[pair][0] - x) / 2, 4) if pair is not None and kind in ("steel", "leaves", "rubber") else 0.0, lifts=lifts, pusher=not lead and not driven and k < drives[0],
                           springs=kind, final="" if not driven else "hub" if lead else final, through=bool(driven and (k + 1 in drives and not lead or k in pulls and k - 1 in pulls)) and final != "electric",
                           lock=driven and (locks == "all" or locks == "rear" and not lead), hub_drive=hub_drive)
            yield k, x, f

    def pieces(self, full=False) -> list:
        """The shapes and their places, the cab first, the body last."""
        P, out = Piece, []
        r = self.tyre[0]
        out += self.parts.pieces(P(self.cab, self.cab_values(), (0.0, 0.0, round(self.drop, 4)), kind="cab"))
        z = self.frame_z
        shape = {i: F.module("shape", i) for i in ("rails", "axle", "wheel")}
        out.append(P(shape["rails"], values(shape["rails"], {}, self.facts(front=round(min(1.0, self.nose - .45), 2), length=round(-self.end, 4), axles_x=tuple(a[0] for a in self.xs[len(self.axles.front):]))),
                     (0.0, 0.0, z), kind="rails"))
        if full or not self.previous:
            out += self.drive.pieces(full)
        for p in self.puts:
            if p.field == "rear":
                out.append(P(p.thing, values(p.thing, p.own, self.facts()), p.at, kind="thing"))
        for k, x, f in self.axle_stations():
            lead, driven, y = f["lead"], f["driven"], f["track"]
            out.append(P(shape["axle"], values(shape["axle"], {}, f), (x, 0.0, 0.0), kind="axle", prefix=f"axle{k + 1}."))
            a = self.axle_list()[k]
            fw = {**f, "steered": lead, "driven": driven and not lead, "tyre_r": r}
            v = values(shape["wheel"], {}, fw)
            out.append(P(shape["wheel"], v, (x, y, self.wheel_z(k)), node=a.wheels["L"], kind="wheel"))
            out.append(P(shape["wheel"], v, (x, -y, self.wheel_z(k)), (-1, -1), node=a.wheels["R"], kind="wheel"))
        for p in self.puts:
            if p.field == "rear":
                continue
            M = self.seam.mounts.get(p.thing.mount)
            v = values(p.thing, p.own, self.facts(length=round(p.length, 3), **({"half": M.half, "deep": M.deep} if M else {})))
            if M and (p.field in ("roof", "side") or p.thing.id in ("boards_front", "bull_bar", "blue_grille", "low_spots", "pin_lights")):
                from .extras._mounts import measured
                v = measured(self, p.thing.mount, v)
            out.append(P(p.thing, v, p.at, (1, p.side), kind="thing", node=cab_move.of_thing(self.cab, p.thing.mount)))
        if self.crane:
            out.append(P(self.crane, self.crane_v, (round(self.crane_x, 4), 0.0, z + self.crane_z), kind="crane"))
        if self.tractor:
            out.append(P(self.body, self.body_values(), (self.fifth_x, 0.0, z), kind="body"))
        elif self.bed_split:
            a, b = self.bed_split
            out.append(P(self.body, self.body_values(a), (self.body_front, 0.0, z), kind="body"))
            out.append(P(self.body, self.body_values(b), (round(self.end + b, 4), 0.0, z), kind="body"))
        else:
            out.append(P(self.body, self.body_values(), (self.body_front, 0.0, z), kind="body"))
        if self.previous and not full:
            from .chassis import _previous
            return _previous.pieces(self, out)
        return out
