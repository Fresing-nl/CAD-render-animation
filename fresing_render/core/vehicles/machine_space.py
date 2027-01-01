"""Where everything on a machine goes, how it stands, and what does not fit (task 0891a; no Blender).

``Layout(sp)`` works a machine out from its choices: its size class's numbers, the wheels, the ``Plan`` of its type, then the arm, the legs, the tool
and the small things on their places, all in one ``machine_arm.Rig`` with one pose. ``Layout.clashes`` = what does not go together, each one
sentence. What gives way to a new choice: ``modular.Frame.give_way``. Metres, degrees and tonnes. It is a picture, not a load chart: the balance
here only keeps a machine from carrying what it plainly cannot.
"""
from __future__ import annotations

import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from . import machine_frame as F
from .kit import Axle
from .machine_arm import Node, Put, Rig
from .modular import Clash, Piece, Posed, first, small, strange, values
from .spec import Size, entry

LOAD = .50                              # metres from the forks' heel to the middle of the load (VDI 2198)
HANGS = 45.0                            # degrees a boom may be turned about its length with something that hangs from it
SPARE = .02                             # metres that stay free under a door
FRONT = (*F.CHAIN, "tool", "thumb")      # what hangs on the arm's head
LOOSE = ("things", "doors", "stand")     # choices that change no cylinder's or hose's length
GIVES = ("load", "sleeves", "long", "wide", "kind")      # a tool's own choices that weigh or reach
HEIGHTS = ("lift", "raise", "stick", "curl", "tip")      # numbers that bring the tool up
BESIDE = .05                            # metres between two small things
SIDES = {1: "left", -1: "right"}


def m2(x: float) -> str:
    return f"{x:.2f} m"


def said(q, v: float) -> str:
    """A number of the pose as the user reads it."""
    return f"{v:g}{q.unit}" if q.unit in ("°", "%") else f"{v:g} {q.unit}".strip()


class Layout:
    """One machine worked out."""
    def __init__(self, sp: dict):
        self.sp, self.clashes, self.auto, self.has = sp, [], {}, {}
        self.ahead = self.low = 0.0
        self.marked = False                                           # the arm says itself where its ends are
        self.small = None                                             # the facts for the tools of an arm that carries smaller ones than the machine could
        fs = F.fields(sp)
        self.f = {f.id: f for f in fs}
        for f in fs:
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(f"{f.label}: '{strange(f, v)}' is not known" if f.sort != "number" else f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}, not {v}", f.id)
        self.m = F.machine_of(sp)
        self.klass = self.m.size(self.one("size"))
        self.has = {r: g for r in F.ROLES if (g := F.part_of(sp, r)) is not None}
        self.numbers()
        self.wheels()
        self.places()
        self.work()
        self.needs()
        self.put_together()
        self.small_things()
        self.drives_through()
        self.stands()

    # ------------------------------------------------------------------ small things
    def one(self, i: str) -> str:
        f, v = self.f.get(i), self.sp.get(i)
        return "" if f is None else v if v is not None and f.takes(v) else first(f)

    def num(self, i: str):
        f, v = self.f.get(i), self.sp.get(i)
        return float(v) if f is not None and v is not None and f.takes(v) else None

    def clash(self, text: str, *fields, entry=None) -> None:
        self.clashes.append(Clash(text, fields, entry))

    def own(self, role: str) -> dict:
        """The module's own choices, the automatic ones worked out."""
        got = {f.id: (self.sp.get(f"{role}_{f.id}") if self.sp.get(f"{role}_{f.id}") is not None and f.takes(self.sp.get(f"{role}_{f.id}")) else first(f)) for f in self.has[role].fields}
        return {k: self.auto.get(f"{role}_{k}") if v is None else v for k, v in got.items()}

    def v(self, role: str):
        """What a module draws from."""
        wide = self.plan.tool_wide if role == "tool" and hasattr(self, "plan") else 0
        facts = self.small if self.small and role in FRONT else self.facts
        return values(self.has[role], self.own(role), {**facts, "width": round(wide / .92, 4)} if wide else facts)

    # ------------------------------------------------------------------ sizes
    def numbers(self) -> None:
        n, k = self.klass.n, self.klass
        self.wheelbase = self.num("wheelbase") or n["wheelbase"]
        self.width = self.num("width") or n["width"]
        self.door = self.num("door")
        for i, name in (("wheelbase", "wheelbase"), ("width", "width"), ("top", "roof height")):
            x = self.num(i)
            lo, hi = n[i] * .88, n[i] * 1.12
            if x is not None and not lo - .005 <= x <= hi + .005:
                self.clash(f"In the size {k.label} the {name} goes from {m2(lo)} to {m2(hi)}, not {m2(x)}", i, "size")
        place = self.has.get("place")
        roof = place is None or place.roof
        self.top = self.num("top") or n["top"]
        if self.num("top") is None and self.door is not None and roof:        # lower, as the ones made for containers are
            self.top = round(max(min(self.top, self.door - SPARE), n["top"] * .93), 3)
        self.auto.update(wheelbase=self.wheelbase, width=self.width, top=self.top)

    def wheels(self) -> None:
        n, run = self.klass.n, self.has["run"]
        self.tyre = {"tyre_r": n.get("r1", .3), "tyre_w": n.get("w1", .2), "rear_r": n.get("r2", n.get("r1", .3)), "rear_w": n.get("w2", n.get("w1", .2))}
        self.steer = self.one("steer") if "steer" in self.f else "skid"
        base = {"@": (F.SHELF, self), "lifts": self.klass.lifts, "klass": self.klass.id, "wheelbase": self.wheelbase, "width": self.width, "top": self.top, "door": self.door, **self.tyre, "steer": self.steer,
                "tyre": self.one("tyre") or "none", "doors": self.one("doors"), "n": tuple(sorted((a, b) for a, b in n.items() if isinstance(b, (int, float)))), **{r: g.id for r, g in self.has.items() if r in F.FACTS},
                **{r: "none" for r in ("run", "drive", "place", "weight", "tool") if r not in self.has}}
        self.facts = base
        self.rows = [] if run.tracks else [tuple(w) for w in run.wheels(values(run, self.own("run"), base))]
        self.swing()
        if self.klass.lifts > run.most:
            self.clash(f"{run.label} carry a machine of at most {run.most:g} t; this one is of the {self.klass.label} class", "run", "size")
        for text, about in run.fits(values(run, self.own("run"), base)):
            self.clash(text, *about)

    def places(self) -> None:
        run = self.has["run"]
        g = SimpleNamespace(**{**self.klass.n, **{k: v for k, v in self.facts.items() if k != "n"}, "id": self.klass.id})
        self.plan = p = self.m.plan(g)
        self.turns, self.bends = "turns" in self.m.gives, self.steer == "bent" and not run.tracks
        self.under = "raised" if "legs" in self.has and self.has["legs"].raises is not None else "body"      # what it all stands on: the ground, or legs that lift it
        self.upper = "upper" if self.turns else self.under            # what the driver sits on
        self.trails = self.bends and "trails" in self.m.gives         # it bends, and the driver sits on the front half: the rear one is the part that turns
        self.base = "upper" if self.turns else ("tail" if self.trails else "front") if self.bends else self.under         # what the arm stands on
        w = self.has.get("weight")
        self.facts.update({"rear": p.rear, "nose": p.nose, "under": p.under, "floor": p.floor, "deck": p.deck, "seat": p.seat, "room": p.room, "arm": p.arm, "arm_wide": p.arm_wide, "face": p.face,
                           "ring": p.ring, "waist": p.waist, "legs": p.legs, "leg_z": p.leg_z, "look": p.look,
                           "exhaust": p.exhaust, "carriage": p.carriage, "bottle": p.bottle, "flap": p.flap})
        self.rear = p.rear - (w.back(self.v("weight")) if w else 0.0)
        self.facts["rear"] = round(self.rear, 4)
        place = self.has.get("place")
        self.roof = p.deck if place is None else self.top if place.roof else place.high(self.v("place"))
        self.mounts = {**p.mounts, **(place.mounts(self.v("place")) if place else {})}
        if self.door is not None and self.roof > self.door - SPARE + 1e-6:
            self.clash(f"It does not go through a door of {m2(self.door)}: it is {m2(self.roof)} high" + (f" ({small(place.label)})" if place else ", over its hood"), "top", "door", "place", "size")

    def work(self) -> None:
        """The arm's own numbers, and what of them does not go together."""
        arm = self.has.get("arm")
        if arm is None:
            return
        if self.plan.arm_wide < arm.wide - 1e-6:
            self.clash(f"{self.has['run'].label} leave {m2(max(self.plan.arm_wide, 0))} between them, and a {small(arm.label).split(',')[0]} needs {m2(arm.wide)}", "run", "width", "size")
        got, bad = arm.work(self.v("arm"))
        self.auto.update({"arm_" + k: v for k, v in got.items()})
        for text, about in bad:
            self.clash(text, *("arm_" + a if arm_has(arm, a) else a for a in about), "arm", "size")
        self.low = arm.high(self.v("arm"))
        k = arm.tools(self.v("arm"))
        if k != 1.0:
            self.small = {**self.facts, "lifts": round(self.klass.lifts * k ** 3, 2), "n": tuple((a, round(b * k, 4) if a == "boom" else b) for a, b in self.facts["n"])}
        if self.door is not None and self.low > self.door - SPARE + 1e-6 and not bad:
            self.clash(f"It does not go through a door of {m2(self.door)}: the {small(arm.label).split(',')[0]} is {m2(self.low)} high, lowered", *("arm_" + f.id for f in arm.fields), "door", "arm", "size")

    # ------------------------------------------------------------------ what goes together
    def needs(self) -> None:
        tags = {*self.m.gives, *(f"{r}:{g.id}" for r, g in self.has.items()), f"tyre:{self.one('tyre')}", f"steer:{self.steer}", *(t for g in self.has.values() for t in g.gives)}
        self.tags = tags
        for r, g in [("size", self.m), *self.has.items()]:
            for tag, why in g.needs:
                if (tag[1:] in tags) if tag.startswith("-") else (tag not in tags):
                    about = [x.partition(":")[0] for x in [tag.lstrip("-")] if ":" in x] or [q for q, h in self.has.items() if tag.lstrip("-") in h.gives]
                    self.clash(why, r, *about)
        if self.one("doors") == "open" and "door" not in tags:
            self.clash("There is no cab door to open on this machine", "doors", "place")
        arm, tool, cp = self.has.get("arm"), self.has.get("tool"), self.has.get("coupler")
        if arm is not None:
            self.chained(arm)
        if tool is None:
            return
        head = arm.head if arm else ""
        if head not in tool.heads:
            self.clash(f"{tool.label}: that does not hang on this {small(arm.label) if arm else 'machine'}", "tool", "arm")
            return
        if cp is not None and head not in cp.heads:
            self.clash(f"{cp.label}: that does not go on this {small(arm.label).split(',')[0]}", "coupler", "arm")
        lo, hi = tool.takes
        if not lo - 1e-6 <= self.klass.lifts <= hi + 1e-6:
            self.clash(f"{tool.label}: made for machines {'up to ' + format(hi, 'g') if self.klass.lifts > hi else 'from ' + format(lo, 'g')} t, this one is of the {self.klass.label} class", "tool", "size")
        for text, about in tool.fits(self.v("tool")):
            self.clash(text, *("tool_" + a if arm_has(tool, a) else a for a in about), "tool", "size")
        if head in ("carriage", "coupler"):
            tv, w = self.v("tool"), self.has.get("weight")
            out = self.plan.face + self.ahead + tool.ahead(tv)
            whole = self.klass.lifts * (w.holds if w else 1.0)
            left = whole * (self.plan.face + LOAD) / (out + LOAD) - tool.tonnes(tv) - (cp.tonnes(self.v("coupler")) if cp else 0.0)
            want = tool.least(tv)
            if left < want - 1e-6:
                self.clash(f"With {small(tool.label)} in front{' and ' + small(w.label) if w and w.holds != 1 else ''} it can carry {max(left, 0):.1f} t, and needs at least {want:.1f}: it would tip forward", *(f"tool_{q.id}" for q in tool.fields if q.id in GIVES), "tool", "weight", "coupler", "size")

    def chained(self, arm) -> None:
        """What sits between the arm and the tool: does it go there, is it of this size?"""
        cp = self.has.get("coupler")
        self.ahead = cp.ahead(self.v("coupler")) if cp else 0.0
        for r in ("tilt", "under", "thumb"):
            g = self.has.get(r)
            if g is None:
                continue
            if arm.head not in getattr(g, "heads", (arm.head,)):
                self.clash(f"{g.label}: that does not go on this {small(arm.label)}", r, "arm")
            for text, about in g.fits(self.v(r)):
                self.clash(text, *(f"{r}_{a}" if arm_has(g, a) else a for a in about), r, "size")

    # ------------------------------------------------------------------ the moving parts
    def put_together(self) -> None:
        p, f, run = self.plan, self.facts, self.has["run"]
        body = self.has["body"]
        rig = Rig()
        if self.under == "raised":
            most, share = self.has["legs"].raises(self.v("legs"))
            rig = rig.add(Rig([], [Node("raised", "Machine on its legs", "body", (0.0, 0.0, 0.0), "slide", lambda q, at, high=most, share=share: high * share(q), (0.0, 0.0, 1.0))]))
        if self.turns:
            rig = rig.add(Rig([F.SLEW], [Node("upper", "Upper part", self.under, p.ring, "z", lambda q, at: q["slew"])]))
        self.steer_move = None
        if not run.tracks and self.steer not in ("skid", "each"):
            most = self.turns_to()
            self.steer_move = replace(F.STEER, lo=-most, hi=most)
            rig.moves.append(self.steer_move)
        if self.bends:
            rig = rig.add(Rig([], [Node("tail", "Rear half", self.under, (p.waist, 0.0, p.floor), "z", lambda q, at: -q["steer"]) if self.trails else Node("front", "Front half", self.under, (p.waist, 0.0, p.floor), "z", lambda q, at: q["steer"])]))
        puts = [Put("body/" + body.id, f, self.upper, kind="body")]
        if body.base:
            puts.append(Put(body.base, f, self.under if self.turns else self.base, kind="body"))
        for r, kind in (("weight", "weight"), ("drive", "drive"), ("place", "cab")):
            if r in self.has:
                puts.append(Put(f"{r}/{self.has[r].id}", f, self.upper, kind=kind))
        if run.tracks:
            puts.append(Put("run/" + run.id, f, self.under, kind="body"))
        rig = rig.add(Rig([], [], puts))
        rig = rig.add(run.more(self.v("run"), self.wheel_rig()) if run.more else self.wheel_rig())
        extra = self.has.get("extra")
        if extra is not None:
            for text, about in extra.fits(self.v("extra")):
                self.clash(text, *("extra_" + a for a in about), "extra", "size")
            rig = rig.add(extra.rig(self.v("extra"), self.base))
        arm = self.has.get("arm")
        if arm is not None:
            rig = rig.add(arm.rig(self.v("arm"), self.base))
            self.marked = bool(rig.marks)
        self.tool_at = rig.head
        tool, cp = self.has.get("tool"), self.has.get("coupler")
        if rig.head is not None and (arm.head in tool.heads if tool is not None else "tilt" in self.has and arm.head in self.has["tilt"].heads):
            node, at = arm_end = rig.head
            if cp is not None and self.ahead is not None:
                rig.puts.append(Put("coupler/" + cp.id, self.small or f, node, at, "tool"))
                at = tuple(np.add(at, (self.ahead, 0, 0)).tolist())
            for r in ("tilt", "under"):                               # what tilts and turns, and the coupler under it: each hangs on the one before
                g = self.has.get(r)
                if g is None:
                    continue
                gv = self.v(r)
                if g.rig is not None:
                    rig = rig.add(g.rig(gv, node, at))
                    node, at = rig.head
                else:
                    rig.puts.append(Put(f"{r}/{g.id}", self.small or f, node, at, "tool"))
                    at = tuple(np.add(at, (g.ahead(gv), 0, 0)).tolist())
            self.tool_at = (node, at)
            if "thumb" in self.has:
                rig = rig.add(self.has["thumb"].rig(self.v("thumb"), arm_end))
            if tool is None:
                pass
            elif tool.rig is not None:
                tv = self.v("tool")
                tv.look = "" if cp is not None and self.ahead is not None else rig.look      # (forks on a quick coupler hang on that, not on the finished carriage)
                part = tool.rig(tv, node, at)
                if self.rolls(rig) and part.nodes.get("tool_hang") is not None and part.nodes["tool_hang"].how == "y":      # held on its side: it needs a cross to hang by
                    from .machine_tools._kit import plumb
                    part = Rig(part.moves, [x for q in part.nodes.values() for x in (plumb(q.id, q.name, q.on, q.at) if q.id == "tool_hang" else [q])], part.puts, part.rams, part.lines, part.head, part.marks, part.feels, part.groups, part.look)
                rig = rig.add(part)
            else:
                rig.puts.append(Put("tool/" + tool.id, {**(self.small or f), "look": rig.look, **({"width": round(p.tool_wide / .92, 4)} if p.tool_wide else {})}, node, at, "tool"))
        legs = self.has.get("legs")
        if legs is not None:
            lv = self.v("legs")
            rooms = p.legs[:legs.pairs]
            want = legs.room(lv)
            have = min([b - a for a, b in rooms] or [0.0]) if len(rooms) == legs.pairs else 0.0
            if want > have + 1e-6:
                self.clash(f"{legs.label} need {m2(want)} along the machine; beside the wheels {m2(max(have, 0))} is free", "legs", "wheelbase", "size")
            else:
                for text, about in legs.fits(lv):
                    self.clash(text, *("legs_" + a for a in about), "legs", "size")
                rig = rig.add(legs.rig(lv, self.under))
                self.axles += legs.axles(lv)
        rig.key = tuple((f, repr(self.sp.get(f))) for f in self.f if f not in LOOSE and not f.startswith("to_")) + (self.m.id,)
        self.rig = rig
        for c, a, b in rig.impossible():
            about = [r for r in ("arm", "legs", "extra", "tool") if r in self.has]
            self.clash(f"{c.name}: no cylinder goes from {m2(a)} to {m2(b)}, as this machine would need", *(f"{r}_{x.id}" for r in about for x in self.has[r].fields), *about, "wheelbase", "size")

    def way_of(self) -> tuple:
        """(x beside which the machine turns, how far the farthest steered axle is from there)."""
        xs = [w[0] for w in self.rows]
        steered, fixed = [w[0] for w in self.rows if w[3]], [w[0] for w in self.rows if not w[3]]
        mid = sum(fixed) / len(fixed) if fixed else sum(xs) / max(len(xs), 1)
        return mid, max((abs(x - mid) for x in steered), default=1.0) or 1.0

    def turns_to(self) -> float:
        """How far it steers, degrees: what the plan says (a short machine with fat tyres), else – and until there is a plan – what its wheels can."""
        return (self.plan.angle if hasattr(self, "plan") else {}).get(self.steer, self.has["run"].angle.get(self.steer, 35.0))

    def swing(self) -> None:
        """How far its steered wheels really turn – the inner one more than the middle –, and what they leave free between them."""
        run, (mid, far), t = self.has["run"], self.way_of(), self.tyre
        a, free = 0.0, []
        for x, y, front, steer, _d, _t in self.rows:
            r, w = (t["tyre_r"], t["tyre_w"]) if front else (t["rear_r"], t["rear_w"])
            b = math.atan2(abs(x - mid), max(far / math.tan(math.radians(self.turns_to())) - y, 1e-6)) if steer and not run.pair else 0.0
            a, c = max(a, b), min(b, math.atan2(2 * r, w))            # (its corner comes in farthest at ``c``)
            free.append(y - r * math.sin(c) - w / 2 * math.cos(c))
        self.facts.update(swing=round(math.degrees(a), 2), clear=round(max(min(free, default=self.width / 2 - t["tyre_w"]), .05), 4))

    def wheel_rig(self) -> Rig:
        run, nodes, puts, pushes, self.axles = self.has["run"], [], [], [], []
        self.rods = {}                                                # the steering of each axle for a machine that drives (``blender/vehicles.rig``)
        f, t, n = self.facts, self.tyre, len(self.rows)
        mid, far = self.way_of()                                      # the machine turns about a point beside this

        def turned(x, y):
            def value(q, at):
                a = q.get("steer", 0.0)
                if abs(a) < 1e-6:
                    return 0.0
                if self.steer == "crab" or abs(a) > 90.0:             # all alike; a single wheel that turns right round
                    return a if self.steer == "crab" or x > mid else -a
                b = math.degrees(math.atan2(x - mid, abs(far / math.tan(math.radians(abs(a)))) - y * (1 if a > 0 else -1)))
                return b if a > 0 else -b
            return value
        for k, (x, y, front, steer, driven, twin) in enumerate(self.rows):
            r, w = (t["tyre_r"], t["tyre_w"]) if front else (t["rear_r"], t["rear_w"])
            z = round(r * .985, 4)
            where = "front" if k == 0 else "rear" if k == n - 1 else f"{k + 1}."
            mark = "f" if k == 0 else "r" if k == n - 1 else str(k + 1)
            on = ("tail" if self.trails else "front") if self.bends and (x > self.plan.waist) != self.trails else self.under
            look = {"tyre_r": r, "tyre_w": w, "tyre": f["tyre"], "driven": driven, "look": self.plan.look}
            if k == n - 1 and self.plan.axle_roll:
                # A passive hinge in Parts. On level ground both tyres sit at the same height.
                nodes.append(Node("rear_axle", "Swinging rear axle", on, (x, 0.0, z), "x"))
                on = "rear_axle"
            ahead = 1 if x > mid else -1
            hung = self.plan.link(ahead, y, r, w) if self.plan.link and steer and y and not run.pair else None
            if hung is None or not hung.r:
                side = lambda s, x=x, y=y: turned(x, s * y)                            # noqa: E731
                if hung is not None:                                  # its cylinder is out of sight: only what turns beside each wheel
                    pushes += [Node(f"knuckle_{mark}{'l' if s > 0 else 'r'}", f"Steering arm, {'front' if ahead > 0 else 'rear'}, {SIDES[s]}", on, (x, s * y, z), "z", side(s)) for s in (1, -1)]
            else:
                side, more = self.linkage(hung, mark, on, (x, y, z), w, ahead, abs(x - mid), turned)
                puts += more.puts
                pushes += more.nodes.values()
            pair = run.pair and k == n - 1
            if pair:
                nodes.append(Node("bogie", "Steered pair", on, (x, 0.0, z), "z", turned(x, 0.0) if steer else (lambda q, at: 0.0)))
                if run.beam:
                    puts.append(Put("bogie", {"tyre_r": r, "track": y, "high": round(self.plan.under + .28, 3)}, "bogie", (x, 0.0, z), "axle"))
            elif run.beam:
                inner = y - w / 2 - (w + .03 if twin else 0) - .16 * w
                end = inner
                for a in np.radians(np.linspace(0, self.facts["swing"], 13)) if steer else ():        # where the turned tyre comes over the axle
                    end = min(end, y - .015 - min(r, (min(r * .24, .14) + w / 2 * math.sin(a)) / math.cos(a)) * math.sin(a) - w / 2 * math.cos(a))
                hub = y + .4 * w - (.05 if r < .5 else .10) - .03            # the wheel's disc
                puts.append(Put(run.shapes.get("axle", "axle"), {"track": round(end, 3), "r": round(min(r * (.19 if self.plan.look else .24), .14), 3), "driven": driven, "steered": steer and run.hubs, "wide": round((hub if run.hubs or not steer else y - .012) - end, 3), "look": self.plan.look}, on, (x, 0.0, z), "axle"))
            for s in (1, -1) if y else (1,):
                name = f"wheel_{mark}{'l' if s > 0 else 'r'}"
                at = (x, s * y, z)
                nodes.append(Node(name, f"{where[:1].upper() + where[1:]} wheel" + (f", {SIDES[s]}" if y else ""), "bogie" if pair else on, at, "z", side(s) if steer and not pair else (lambda q, at: 0.0)))
                puts.append(Put(run.shapes.get("wheel", run.wheel), look, name, at, "wheel", (1, s)))
                if steer and not pair and run.beam and run.hubs and hung is None:
                    puts.append(Put(run.shapes.get("spindle", "spindle"), {"long": round(y - end + .03, 3), "wide": round(hub - y, 3), "r": round(min(r * .24, .14) * .6, 3), "look": self.plan.look}, name, at, "axle", (1, s)))
                if twin:
                    puts.append(Put(run.shapes.get("tyre", run.second), look, name, (x, s * (y - w - .03), z), "tyre", (1, s)))
            self.axles.append(Axle(x, y, r, w, {"L": f"wheel_{mark}l", "R": f"wheel_{mark}r"} if y else {"L": f"wheel_{mark}l"}, bool(steer), bool(driven), bool(twin)))
        if self.has["run"].tracks:
            r, w = t["tyre_r"], t["tyre_w"]
            self.axles = [Axle(x, self.width / 2 - w / 2, r, w, {}, False, True, False) for x in (0.0, -self.wheelbase)]
        return Rig([], nodes + pushes, puts)

    def linkage(self, k, mark: str, on: str, at: tuple, wide: float, ahead: int, far: float, turned) -> tuple:
        """The steering of the axle at ``at`` (its wheels' half distance as y): (value of the wheel on side 1 / -1, a rig with rod, tie rods and hubs). The inner wheel turns as ``turned`` says, the other
        one as its rods let it."""
        from .machine_parts import steering as S
        x, y, z = at
        most = math.degrees(math.atan2(far, far / math.tan(math.radians(self.turns_to())) - y))
        q = S.fitted(k, round(y, 4), round(wide, 4), round(most, 2), round(self.wheelbase, 4))
        front = "front" if ahead > 0 else "rear"

        def now(pose, here):
            """(the side of the inner wheel, its angle, how far the rod stands to that side, the outer wheel's angle < 0)."""
            a = pose.get("steer", 0.0)
            if abs(a) < 1e-6:
                return 1, 0.0, 0.0, 0.0
            s = (1 if a > 0 else -1) * (ahead if self.steer == "crab" else 1)
            i = q.both(math.radians(abs(a))) if self.steer == "crab" else math.radians(abs(turned(x, s * y)(pose, here)))
            return s, i, *q.at(i)

        def side(s):
            def value(pose, here):
                to, i, _u, o = now(pose, here)
                return math.degrees(i if s == to else o) * ahead * s
            return value

        def leans(i, u):
            """Where the tie rod points, from straight out."""
            return math.atan2(q.back * math.cos(i) - q.arm * math.sin(i) - q.rod, q.back * math.sin(i) + q.arm * math.cos(i) + y - q.end - u)

        def link(s):
            def value(pose, here):
                to, i, u, o = now(pose, here)
                return -s * ahead * math.degrees((leans(i, u) if s == to else leans(o, -u)) - leans(0.0, 0.0))
            return value
        up, r = z + k.high, round(k.r * S.ROD, 4)
        own = f"steer_rod_{mark}"
        nodes = [Node(own, f"Steering cylinder's rod, {front}", on, (x + ahead * q.rod, 0.0, up), "slide", lambda pose, here: now(pose, here)[0] * now(pose, here)[2], (0.0, 1.0, 0.0))]
        half = round(q.end - q.stroke - k.r * 1.75, 3)                    # the rod's thick ends stay out of it
        puts = [Put("steer_barrel", {"half": half, "r": k.r, "back": round(q.rod, 4), "drop": round(k.high - k.beam * .8, 4), "ahead": ahead}, on, (x + ahead * q.rod, 0.0, up), "axle"),
                Put("steer_rod", {"end": round(q.end, 4), "r": r}, own, (x + ahead * q.rod, 0.0, up), "axle")]
        rods = self.rods[mark] = {"rack": own}
        for s in (1, -1):
            name, piv = f"steer_link_{mark}{'l' if s > 0 else 'r'}", (x + ahead * q.rod, s * q.end, up)
            t = -s * ahead * leans(0.0, 0.0)
            nodes.append(Node(name, f"Tie rod, {front}, {SIDES[s]}", own, piv, "z", link(s)))
            hub = f"knuckle_{mark}{'l' if s > 0 else 'r'}"               # beside the wheel, not on it: it steers with it and does not roll
            nodes.append(Node(hub, f"Steering arm, {front}, {SIDES[s]}", on, (x, s * y, z), "z", side(s)))
            rods["LR"[s < 0]] = {"tie_rod": name, "tie_in": piv, "tie_out": (x + ahead * q.back, s * (y + q.arm), up)}
            puts += [Put("steer_tie", {"long": round(q.long, 4), "r": r}, name, piv, "axle", (1, s), (math.cos(t), -math.sin(t), 0.0, math.sin(t), math.cos(t), 0.0, 0.0, 0.0, 1.0)),
                     Put("steer_knuckle", {"tall": k.tall, "root": k.root, "ahead": round(ahead * q.back, 4), "over": round(q.arm, 4), "high": k.high, "r": r}, hub, (x, s * y, z), "axle", (1, s))]
        return side, Rig([], nodes, puts)

    # ------------------------------------------------------------------ small things
    def small_things(self) -> None:
        f, v = self.f["things"], self.sp.get("things")
        if v is not None and f.takes(v):
            mine, usual = [entry(e) for e in v], False
        else:
            mine, usual = [entry(e) for e in self.m.usual.get("things", ()) if f.option(entry(e)[0])], True
        self.auto["things"] = [[i, o] if o else i for i, o in mine]
        taken: dict = {}
        self.tallest = self.roof
        for k, (i, own) in enumerate(mine):
            t = F.module("thing", i)
            bad = next((why for tag, why in t.needs if ((tag[1:] in self.tags) if tag.startswith("-") else (tag not in self.tags))), "")
            if bad:
                if not usual:
                    self.clash(bad, "things", entry=("things", k))
                continue
            spots = [n for n in t.mount if n in self.mounts]
            if not spots:
                if not usual:
                    self.clash(f"{t.label}: this machine has no place for it", "things", "place", entry=("things", k))
                continue
            if usual and self.door is not None:                       # nobody asked for it: rather through the door than on the roof
                edge = lambda n: self.mounts[n][1] if isinstance(self.mounts[n], tuple) else self.mounts[n]            # noqa: E731
                spots = [n for n in spots if not n.startswith("roof") or edge(n).at[2] + t.high(values(t, {q.id: own.get(q.id, first(q)) for q in t.fields}, {**self.facts, "half": edge(n).half})) <= self.door - SPARE + 1e-6]
                if not spots:
                    continue
            for name in spots:
                mt = self.mounts[name]
                node, mt = (mt[0], mt[1]) if isinstance(mt, tuple) else (self.upper, mt)
                tv = values(t, {q.id: own.get(q.id, first(q)) for q in t.fields}, {**self.facts, "half": mt.half})
                w = t.wide(tv)
                want = [1.0, -1.0] if t.both else [t.at(tv) if callable(t.at) else t.at]
                have = taken.setdefault(name, [])
                got = []
                for a in want:
                    y = beside(a * (mt.half - w / 2), w, mt.half, have + got)
                    if y is None:
                        break
                    got.append((y, w))
                if len(got) == len(want):
                    break
            else:
                if not usual:
                    self.clash(f"{t.label}: there is no room left for it", "things", entry=("things", k))
                continue
            have += got
            if name.startswith("roof"):
                self.tallest = max(self.tallest, mt.at[2] + t.high(tv))
            z = np.asarray(mt.look, float)
            x = np.array([1.0, 0, 0]) if abs(z[0]) < .9 else np.array([0, 0, -np.sign(z[0])])      # a thing is drawn with its foot at 0, z = out, x = forward (on a wall: down)
            y_ = np.cross(z, x)
            R = np.stack([x, y_ / np.linalg.norm(y_), z], 1)
            side = np.array([0, 1.0, 0]) if abs(z[1]) < .9 else np.array([1.0, 0, 0])
            for y, _w in got:
                at = np.asarray(mt.at, float) + side * y
                self.rig.puts.append(Put("thing/" + t.id, {**self.facts, "half": mt.half, **{q.id: own.get(q.id, first(q)) for q in t.fields}}, node, tuple(at.tolist()), "thing", (1, 1), tuple(R.ravel().tolist())))
        if self.door is not None and self.tallest > self.door - SPARE + 1e-6 and self.roof <= self.door - SPARE + 1e-6 and not usual:
            self.clash(f"It does not go through a door of {m2(self.door)}: with what is on the roof it is {m2(self.tallest)} high", "things", "door")

    def drives_through(self) -> None:
        """Its arm as it drives, against the door."""
        if self.door is None or "arm" not in self.has or any("door" in c.fields for c in self.clashes):
            return
        s, arm = self.rig.solve({}), self.has["arm"]
        z = max([s.at(n, a)[2] for n, a in self.rig.marks] + [s.at(*q)[2] + c.r for c in self.rig.rams for q in (c.a, c.b)], default=0.0)
        if z > self.door - SPARE + 1e-6:
            self.clash(f"It does not go through a door of {m2(self.door)}: the {small(arm.label).split(',')[0]} is {m2(z)} high as it drives", *("arm_" + f.id for f in arm.fields), "door", "arm", "size")

    # ------------------------------------------------------------------ how it stands
    def stands(self) -> None:
        way, arm = self.one("stand"), self.has.get("arm")
        shares = {k: (v,) for k, v in self.m.drives.items()} if way == "drive" else {} if arm is None else arm.stands.get(way, {q.id: {"half": .45, "up": 1.0, "out": .8}[way] for q in arm.moves})
        self.pose = {}
        with_it = dict(self.has["tool"].starts) if way == "drive" and "tool" in self.has else {}
        for q in self.rig.moves:
            got = self.num("to_" + q.id)
            if got is None and q.id in with_it:
                got = min(q.hi, max(q.lo, with_it[q.id]))
            if got is None and q.id in shares:
                got = q.share(shares[q.id]) if not isinstance(shares[q.id], tuple) else shares[q.id][0]
            if got is None and q.id == "raise" and "door_front" in self.tags and self.one("doors") == "open":
                got = q.hi                                                # the arms stand up: the door in front opens under the tool
            v = q.rest if got is None else got
            if not q.lo - 1e-6 <= v <= q.hi + 1e-6:
                about = [r for r, g in self.has.items() if q.id in [x.id for x in getattr(g, "moves", ())]] or ["run", "steer"]
                fields = [f"{r}_{x.id}" for r in about if r in self.has for x in self.has[r].fields]
                self.clash(f"{q.label}: on this machine from {said(q, round(q.lo, 2))} to {said(q, round(q.hi, 2))}", "to_" + q.id, *fields, *about, "size")
                v = min(q.hi, max(q.lo, v))
            self.pose[q.id] = v
            self.auto["to_" + q.id] = round(v, 3)
        for r in ("legs", "arm"):
            for text, about in self.has[r].poses(self.v(r), self.pose) if r in self.has else ():
                self.clash(text, *about, "stand")
        self.lifted(way)
        self.state = self.rig.solve(self.pose)
        self.touches()

    def lifted(self, way: str) -> None:
        """Nobody said how high: what hangs below its tool, or reaches into the machine, is carried just clear of both."""
        tool = self.has.get("tool")
        free = [q for q in self.rig.moves if q.id in HEIGHTS]
        if way != "drive" or tool is None or self.tool_at is None or not free or any(self.num("to_" + q.id) is not None for q in free):
            return

        def bad(pose, least=-.03):
            self.state = self.rig.solve(pose)
            C = self.corners()
            return bool(len(C)) and (not tool.digs and C[:, 2].min() < least or self.within(C))
        if tool.carried and "tip" in {q.id for q in free}:             # an arm that tips: level, not tipped back as with a bucket
            self.even(tool.carried == "ground", next(q for q in free if q.id == "tip"), next((q for q in free if q.id == "raise"), None))
        elif tool.carried == "ground" and any(q.id == "lift" for q in free):      # a mast comes all the way down
            q = next(q for q in free if q.id == "lift")
            self.pose = {**self.pose, "lift": q.lo}
            self.auto["to_lift"] = q.lo
        if not bad(self.pose):
            return
        up = [q for q in free if q.id in ("lift", "raise")]
        turns = [q for q in free if q.id in ("stick", "curl")]
        rest = {q.id: self.pose[q.id] if q.id in dict(tool.starts) else self.m.drives.get(q.id, q.rest) if q in up else q.rest for q in free}
        for t in [None, *((q, x) for q in turns[::-1] for x in np.linspace(rest[q.id], q.hi if rest[q.id] < (q.lo + q.hi) / 2 else q.lo, 7)[1:])]:
            for q in up:
                n = max(1, min(60, math.ceil((q.hi - rest[q.id]) / q.step)))
                for x in np.linspace(rest[q.id], q.hi, n + 1):
                    pose = {**self.pose, q.id: q.on_step(float(x)), **({t[0].id: t[0].on_step(float(t[1]))} if t else {})}
                    if not bad(pose, .10):
                        self.pose = pose
                        self.auto.update({"to_" + i: round(v, 3) for i, v in pose.items()})
                        return

    def even(self, down: bool, tip, up) -> None:
        """The head held level – and, ``down``, on the ground – by tipping and raising."""
        node, at = self.tool_at

        def slope(pose):
            m = self.rig.solve(pose)
            return math.degrees(math.asin(max(-1.0, min(1.0, float((m.at(node, np.add(at, (1.0, 0, 0))) - m.at(node, at))[2]))))), float(m.at(node, at)[2])
        pose, xs = dict(self.pose), np.linspace(up.lo, up.hi, 41) if down and up else [None]
        best = None
        for x in xs:
            p = {**pose, **({up.id: float(x)} if x is not None else {})}
            for _k in range(6):                                       # (the linkage is not quite one to one)
                p[tip.id] = min(tip.hi, max(tip.lo, p[tip.id] - slope(p)[0]))
            a, z = slope(p)
            off = abs(a) + (abs(z) * 100 if down else 0)
            if best is None or off < best[0]:
                best = off, p
        self.pose = best[1]
        self.auto.update({"to_" + q.id: round(best[1][q.id], 3) for q in (tip, *([up] if up else []))})
        if down:
            self.floated(slope(best[1])[1])

    def floated(self, z: float) -> None:
        """A tool that works on the ground goes down the last bit by itself, where its arm does not come down to it."""
        q = next((q for q in self.rig.moves if q.id == "float"), None)
        if q is not None and self.num("to_float") is None:
            self.pose["float"] = round(min(q.hi, max(q.lo, z)), 3)
            self.auto["to_float"] = self.pose["float"]

    @staticmethod
    def rolls(rig) -> bool:
        return any(q.id == "roll" for q in rig.moves)

    def corners(self, on="") -> np.ndarray:
        """The tool's box now: its eight corners in the world; ``on`` = the part of the tool it moves with, when that turns by itself (a broom swung aside)."""
        tool = self.has.get("tool")
        if tool is None or self.tool_at is None:
            return np.zeros((0, 3))
        lo, hi = (np.asarray(a, float) for a in tool.box(self.v("tool")))
        node, at = self.tool_at
        node = on if on in self.rig.nodes else node
        return np.array([self.state.at(node, np.add(at, [(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]])) for i in (0, 1) for j in (0, 1) for k in (0, 1)])

    def touches(self) -> None:
        """The tool in the ground, or in the machine itself."""
        tool, C = self.has.get("tool"), self.corners()
        moves = tuple("to_" + q.id for q in self.rig.moves)
        if self.rig.feels:
            Q = np.array([self.state.at(n, a) for n, a in self.rig.feels])
            if self.turns:                                       # the cylinders under an arm that turns with the upper part
                for c in self.rig.rams:
                    if c.a[0] == self.upper:
                        A, B = self.state.at(*c.a), self.state.at(*c.b)
                        Q = np.vstack([Q, *([A + (B - A) * k - (0, 0, 1.25 * c.r)] for k in (.15, .3, .45, .6))])
            legs = self.has.get("legs")
            if legs is not None and legs.feet is not None:
                if self.in_legs(np.vstack([Q, self.edges()])):
                    self.clash(f"The {small(self.has['arm'].label).split(',')[0]} would come down on its own legs", *moves, "stand")
                    return
            if self.inside(Q, False):
                self.clash(f"The {small(self.has['arm'].label)} would hit the machine itself", *moves, "stand")
                return
        if tool is None and self.marked and not ("arm" in self.has and self.has["arm"].digs):
            low = min(self.state.at(n, a)[2] for n, a in [*self.rig.marks, *([self.rig.head] if self.rig.head else [])])
            if low < -.03:
                self.clash(f"The end of the {small(self.has['arm'].label).split(',')[0]} would be {m2(-low)} in the ground", *moves, "stand")
        if abs(self.pose.get("roll", 0.0)) > HANGS + 1e-6 and "tool_hang" in self.rig.nodes:
            self.clash(f"{tool.label}: with the boom turned {abs(self.pose['roll']):.0f}° about its length it would lie against it; it hangs free up to {HANGS:.0f}°", "to_roll", "tool")
        if not len(C):
            return
        if not tool.digs and C[:, 2].min() < -.03:
            self.clash(f"{tool.label} would be {m2(-C[:, 2].min())} in the ground", *moves, "stand")
        if "door_front" in self.tags and self.one("doors") == "open" and C[:, 2].min() < self.plan.floor + 1.2:
            self.clash(f"The {small(tool.label)} is in the way of the open door in front: lift the arms first", "doors", *moves)
        if self.within(C):
            self.clash(f"{tool.label} would hit the machine itself", *moves, "stand", "tool")

    def within(self, C) -> bool:
        """Does the tool's box reach into the machine?"""
        t = np.stack(np.meshgrid(*[np.linspace(0, 1, 7)] * 3), -1).reshape(-1, 3)      # points all through it
        E = np.array((C[4] - C[0], C[2] - C[0], C[1] - C[0]))
        if self.inside(C[0] + t @ E):
            return True
        if "tilts" in self.tags and len(self.rig.feels) > 3:
            q = (self.edges() - C[0]) @ np.linalg.inv(E)                    # its own boom, on a tool that hangs lower and turns
            m = .03 / np.linalg.norm(E, axis=1)
            if ((q > m) & (q < 1 - m)).all(1).any():
                return True
        legs = self.has.get("legs")
        return legs is not None and legs.feet is not None and self.in_legs(C[0] + np.stack(np.meshgrid(*[np.linspace(0, 1, 17)] * 3), -1).reshape(-1, 3) @ E)

    def edges(self) -> np.ndarray:
        """Points close together along the boom's two lower edges (``Rig.feels``) and between them, in the world."""
        Q = np.array([self.state.at(n, a) for n, a in self.rig.feels])
        n = len(Q)
        return np.vstack([Q, *(A[:-1] + (A[1:] - A[:-1]) * k for A in (Q[:n:2], Q[1:n:2], (Q[:n:2] + Q[1:n:2]) / 2) for k in np.linspace(0, 1, 9)[:-1])])

    def in_legs(self, P) -> bool:
        """Is one of these points in one of the legs it stands on, its wheel or its foot?"""
        for g in self.has["legs"].feet(self.v("legs")):
            a, b = (np.asarray(self.state.at("leg_" + g.id, self.rig.nodes[n + g.id].at)) for n in ("leg_", "head_"))
            t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), .15, 1)
            if (np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) < .17 * g.long / 1.46).any():
                return True
            M = np.linalg.inv(self.state.M["wheel_" + g.id])
            q = P @ M[:3, :3].T + M[:3, 3] - self.rig.nodes["wheel_" + g.id].at
            if ((np.hypot(q[:, 0], q[:, 2]) < g.r + .02) & (np.abs(q[:, 1]) < g.w / 2 + .03)).any():
                return True
            if g.foot:
                M, k = np.linalg.inv(self.state.M["foot_" + g.id]), g.foot[2] / .42
                q = P @ M[:3, :3].T + M[:3, 3] - self.rig.nodes["foot_" + g.id].at
                if ((np.abs(q[:, 0]) < .14 * k) & (np.abs(q[:, 1]) < .13 * k) & (np.abs(q[:, 2] - .29 * k) < .75 * k)).any():
                    return True
        return False

    def inside(self, P, upper=True) -> bool:
        """Is one of these points in one of the machine's ``solids``? ``upper`` = in those that turn with the arm too."""
        for x0, x1, half, z0, z1, up in self.plan.solids:
            if up and not upper:
                continue
            M = np.linalg.inv(self.state.M[self.upper if up else self.under])
            q = P @ M[:3, :3].T + M[:3, 3]
            y = np.abs(q[:, 1])
            aside = y > half[0] + .02 if isinstance(half, tuple) else y < half - .02           # (a pair: outside it on both sides – a truck's legs)
            if ((q[:, 0] > x0 + .02) & (q[:, 0] < x1 - .02) & aside & (q[:, 2] > z0 + .02) & (q[:, 2] < z1 - .02)).any():
                return True
        return False

    # ------------------------------------------------------------------ what ``modular.Frame`` asks
    def value(self, name: str):
        v = self.sp.get(name)
        if v is not None:
            return v
        f = self.f.get(name)
        return self.auto.get(name, first(f) if f is not None else None)

    def listed(self, name: str) -> list:
        return list(self.auto.get(name) or [])

    def pieces(self, zero: bool = False) -> list:
        """Every shape in its place; ``zero`` = in parts: with every joint at zero."""
        still = np.eye(3).ravel().tolist()

        def make(shape, v, kind, node, pivot, at, rot, rest_at, turn):
            role, _, i = shape.rpartition("/")
            m = F.module(role or "shape", i)
            if m is None:
                raise ValueError(f"there is no {role or 'shape'} '{i}'")
            own = self.own(role) if role in self.has and role != "thing" else {q.id: v.get(q.id, first(q)) for q in m.fields}
            vals = values(m, own, v)
            if not zero and np.allclose(rot, still, atol=1e-9):
                return Piece(m, vals, at, turn, node, kind)
            return Posed(m, vals, at, turn, node, kind, rot=rot, rest_at=rest_at, pivot=pivot)
        return self.rig.pieces(self.state, make, zero)

    def axle_list(self) -> list:
        return self.axles

    def hinges(self) -> dict:
        """The hinges of its moving parts, for a machine in parts."""
        out, lim = {}, self.limits()
        for n in self.rig.nodes.values():
            most = max(lim[n.id], key=abs)
            out[n.id] = {"pivot": list(n.at), "how": n.how, "far": [c * most for c in n.way] if n.how == "slide" else most, "on": n.on if n.on != "body" else ""}
        out.update({k: {"pivot": [0.0, 0.0, 0.0], "how": "z", "far": 0.0, "on": on if on != "body" else ""} for k, on in self.rig.carried().items()})
        return out

    def limits(self) -> dict:
        """{node: (least, most)} of its joint over every pose tried, this one too."""
        limits = {n: (min(lo, self.state.value[n]), max(hi, self.state.value[n])) for n, (lo, hi) in self.rig.limits().items()}
        if self.plan.axle_roll:
            limits["rear_axle"] = (-self.plan.axle_roll, self.plan.axle_roll)
        return limits

    def shares(self) -> dict:
        lim = self.limits()
        return {n: v / max(lim[n], key=abs) for n, v in self.state.value.items() if abs(v) > 1e-9}

    def mechanism(self) -> dict:
        """What moves, as plain data (metres and degrees, every joint at zero): for joints and ready moves (0891i)."""
        lim, sizes, r = self.limits(), self.rig.sizes(), self.rig
        nodes = [{"id": n.id, "name": n.name, "on": n.on, "at": list(n.at), "how": n.how, "way": list(n.way) if n.how == "slide" else [], "from": lim[n.id][0], "to": lim[n.id][1], "now": self.state.value[n.id]} for n in r.nodes.values()]
        return {"moves": [{"id": q.id, "name": q.label, "from": q.lo, "to": q.hi, "rest": q.rest, "unit": q.unit, "now": self.pose[q.id]} for q in r.moves], "nodes": nodes,
                "cylinders": [{"id": c.id, "name": c.name, "from": [c.a[0], list(c.a[1])], "to": [c.b[0], list(c.b[1])], "shortest": sizes[c.id][0], "longest": sizes[c.id][1], "tubes": len(r.tubes(c))} for c in r.rams],
                "lines": [{"id": q.id, "name": q.name, "on": q.on, "keeps": q.keeps} for q in r.lines], "head": [r.head[0], list(r.head[1])] if r.head else None}

    def table(self, move: str, steps: int = 25) -> dict:
        """{node: [(number, value of its joint), …]}: how each joint follows one number of the pose, the others as they are now."""
        q = next(q for q in self.rig.moves if q.id == move)
        xs = np.linspace(q.lo, q.hi, steps).tolist()
        got = [self.rig.solve({**self.pose, move: x}).value for x in xs]
        return {n: [(x, g[n]) for x, g in zip(xs, got)] for n in self.rig.nodes if max(g[n] for g in got) - min(g[n] for g in got) > 1e-9}

    def size(self) -> Size:
        """As it stands now."""
        p, s = self.plan, self.state
        half = self.width / 2
        P = [s.at(self.upper, (self.rear, y, p.deck)) for y in (-half * .6, half * .6)] + [s.at(self.upper, (self.rear + .28, q * half * .96, p.deck)) for q in (1, -1)] + [s.at(self.under, q) for q in ((p.nose, 0, p.deck), (0, half, .5), (0, -half, .5))]
        for a in self.axles:
            z = round(a.r * .985, 4)
            P += [s.at(a.wheels.get(side, self.under), (a.x + d, q * a.y + e * a.w / 2, z + u)) for side, q in (("L", 1), ("R", -1)) for d, u in ((-a.r, 0), (a.r, 0), (0, -a.r), (0, a.r)) for e in (-1, 1)]
        P += [s.at(n, a) for n, a in self.rig.marks]
        if self.has.get("place"):
            P += [s.at(self.upper, a) for a in self.has["place"].marks(self.v("place"))]
        for c in self.rig.rams:
            P += [s.at(*q) + d for q in (c.a, c.b) for d in np.vstack([np.eye(3), -np.eye(3)]) * c.r * 1.05]
        P = np.concatenate([np.array(P), self.corners("swing")])
        top = max(self.tallest + s.value.get("raised", 0.0), P[:, 2].max(), *([self.low] if "arm" in self.has and not self.rig.marks else []))
        return Size(round(float(P[:, 0].min()), 4), round(float(P[:, 0].max()), 4), round(float(2 * np.abs(P[:, 1]).max()), 4), round(float(top), 4), special=True)

    def coupling(self) -> dict:
        return {}

    def waist(self) -> float:
        return round(self.plan.deck, 3)


def arm_has(arm, name: str) -> bool:
    return any(f.id == name for f in arm.fields)


def beside(y: float, w: float, half: float, taken: list):
    """The nearest free place on an edge to ``y`` for something ``w`` wide; None = there is none."""
    if w > 2 * half + 1e-6:
        return None
    tries = [y] + [q + s * ((b + w) / 2 + BESIDE) for q, b in taken for s in (1, -1)]
    ok = [t for t in tries if abs(t) <= half - w / 2 + 1e-6 and all(abs(t - q) >= (b + w) / 2 + BESIDE - 1e-6 for q, b in taken)]
    return min(ok, key=lambda t: abs(t - y)) if ok else None
