"""Where everything on a ship goes, and what does not fit (task 0890a; no Blender).

``Layout(sp)`` works a ship out from her choices: her numbers, her hull, then what stands at bow and stern, the house with its funnel, what stands at the
sides, what covers the free deck, the cranes, the load, what stands on the house, what drives her – and what she weighs. ``clashes`` = what does not
go together, each one sentence. Metres and tonnes; x forward from the middle of her length, y to port, z up from the water.

Sources: ``tasks/0890/REF-ships.md`` (sizes). What the bridge must see: SOLAS chapter V, regulation 22: the water from two ship's lengths or 500 m before the bow on,
whichever is less. The weight of a hull's steel: ``ship_form.steel``. Her stability is a plain check (GM above ``GM``), no stability calculation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from ..vehicles.modular import Clash, Piece, first, small, values
from ..vehicles.spec import entry
from ..vessel_kinds import BY_KEY, EASY, _least
from . import ship_frame as F
from .spec import Size

GM = .15                                # m of roll stability she needs at least
TOUCH = .03                             # m two boxes may meet


@dataclass
class Put:
    """A module in its place. ``boxes`` = the room it takes, on the ship."""
    module: F.Part
    v: object
    at: tuple = (0.0, 0.0, 0.0)
    turn: tuple = (1, 1)
    field: str = ""
    entry: tuple | None = None
    boxes: tuple = ()
    kind: str = ""

    @property
    def label(self) -> str:
        return self.module.label

    @property
    def tonnes(self) -> float:
        return self.module.tonnes(self.v)

    @property
    def middle(self) -> tuple:
        """Where its weight sits."""
        h = self.module.high(self.v) or self.module.size(self.v)[2] / 2
        return self.at[0], self.at[1], self.at[2] + h

    @property
    def cargo(self) -> tuple:
        """What it carries, in the ship's coordinates."""
        return tuple(replace(c, at=F.turned(c.at, self), floor=None if c.floor is None else self.at[2] + c.floor) for c in self.module.cargo(self.v))


def m1(x: float) -> str:
    return f"{x:.1f} m"


def boxes_of(m, v) -> tuple:
    if m.rooms is not None:
        return tuple(m.rooms(v))
    l, w, h = m.size(v)
    return ((-l / 2, l / 2, -w / 2, w / 2, 0.0, h),)


def moved(boxes, at, turn=(1, 1)) -> tuple:
    out = []
    for x0, x1, y0, y1, z0, z1 in boxes:
        xs, ys = sorted((x0 * turn[0] + at[0], x1 * turn[0] + at[0])), sorted((y0 * turn[1] + at[1], y1 * turn[1] + at[1]))
        out.append((float(xs[0]), float(xs[1]), float(ys[0]), float(ys[1]), float(z0 + at[2]), float(z1 + at[2])))
    return tuple(out)


def meet(a, b, by=TOUCH) -> bool:
    return a[0] < b[1] - by and b[0] < a[1] - by and a[2] < b[3] - by and b[2] < a[3] - by and a[4] < b[5] - by and b[4] < a[5] - by


class Layout:
    """One ship worked out."""

    def __init__(self, sp: dict, deeper: float = 0.0, tries: int = 0, wider: float = 1.0):
        self.sp, self.type, self.deeper, self.wider = sp, F.type_of(sp), deeper, wider
        self.clashes, self.puts, self.said, self.lists = [], [], {}, {}
        self.f = {f.id: f for f in F.fields(sp)}
        for f in self.f.values():
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(F.refused(f, v), f.id)
        self.numbers()
        self.small = self.length < 40
        self.gap = .08 if self.small else .3                           # m between two things on deck
        self.hull()
        self.way = .35 if self.small else float(np.clip(.045 * self.beam, .8, 1.6))      # m to walk beside what stands on deck
        self.broad = max(self.form.edge(x) for x in np.linspace(*[getattr(self.areas["main"], q) for q in ("x0", "x1")], 9)[1:-1])     # half the main deck's greatest breadth
        self.lim = {a.id: [a.x0, a.x1] for a in self.areas.values()}
        self.ends()
        self.house()
        self.at_sides()
        self.deck()
        self.cranes("middle")
        self.load()
        self.on_house()
        self.drive()
        self.draw_hull()
        self.fits()
        self.needs()
        self.weigh()
        broad = self.wider * 1.05 if self.gm < GM and self.num("beam") is None and self.beam * 1.05 <= min(self.f["beam"].hi, self.length / self.type.slim[0], self.draught * self.type.flat[1]) else 0.0
        if tries < 9 and (self.too_heavy or broad):                    # she lies deeper until she carries it, she gets wider until she stands upright
            again = Layout(sp, deeper + self.too_heavy, tries + 1, broad or self.wider)
            self.__dict__ = again.__dict__

    # ------------------------------------------------------------------ small things
    def one(self, i: str) -> str:
        f, v = self.f.get(i), self.sp.get(i)
        return "" if f is None else v if v is not None and f.takes(v) else first(f)

    def num(self, i: str):
        f, v = self.f.get(i), self.sp.get(i)
        return float(round(v) if F.whole(f) else v) if f is not None and v is not None and f.takes(v) else None

    def clash(self, text: str, *fields, entry=None) -> None:
        self.clashes.append(Clash(text, fields, entry))

    def usual(self, name: str):
        return F.said(self.type, name, self.length)

    def many(self, i: str) -> tuple:
        """(the entries, were they chosen)"""
        f, v = self.f[i], self.sp.get(i)
        if v is not None and f.takes(v):
            return [entry(e) for e in v], True
        return [entry(e) for e in self.usual(i) or () if f.option(entry(e)[0])], False

    def listed(self, name: str) -> list:
        """A list as it was chosen, or the usual things that found a place."""
        v = self.sp.get(name)
        if v is not None and self.f[name].takes(v):
            return list(v)
        return [i if not own else [i, own] for i, own in self.lists.get(name, [])]

    def value(self, name: str):
        f = self.f.get(name)
        if f is not None and f.sort == "several":
            return self.listed(name)
        v = self.sp.get(name)
        return v if v is not None else self.said.get(name)

    def facts(self, **more) -> dict:
        return {"length": self.length, "beam": self.beam, "depth": self.depth, "draught": self.draught, "name": str(self.sp.get("name", "")), "port": str(self.sp.get("port", "")), "side": 0, "gap": 0.0,
                "eye": (), "bed": self.length, "wide": self.beam, "place": "", "tall": 0.0, "roof": 0.0, "up": 0.0,
                "behind": 0, "leg": 0.0, "seat": 0.0, "inboard": 0.0, "ahead": 0.0, **more}

    def own(self, role: str, m, facts: dict) -> dict:
        """The module's own choices: chosen, as the type usually has them, or worked out."""
        out = {}
        for f in m.fields:
            n = f"{role}_{f.id}"
            v = self.sp.get(n)
            if v is not None and f.takes(v) and F.whole(f):
                v = round(v)
            if v is None or not f.takes(v):
                v = self.automatic(f, m, facts, self.usual(n)) if f.sort == "number" else first(self.f.get(n, f))
            out[f.id] = self.said[n] = v
        return out

    @staticmethod
    def automatic(f, m, facts, usual=None):
        v = usual if usual is not None else m.auto[f.id](facts) if f.id in m.auto else f.lo
        return round(float(min(f.hi, max(f.lo, v))), 3)

    def thing(self, i: str, own: dict, **facts):
        """A thing with its own numbers worked out -> (module, values)"""
        m = F.module("thing", i)
        fa = self.facts(**facts)
        mine = {f.id: own.get(f.id) if own.get(f.id) is not None else self.automatic(f, m, fa) if f.sort == "number" and f.id in m.auto else first(f) for f in m.fields}
        return m, values(m, mine, fa)

    def put(self, m, v, at, turn=(1, 1), field="", entry=None, kind="") -> Put:
        p = Put(m, v, tuple(float(a) for a in at), turn, field, entry, moved(boxes_of(m, v), at, turn), kind or m.role)
        self.puts.append(p)
        return p

    # ------------------------------------------------------------------ her numbers
    def numbers(self) -> None:
        t = self.type
        L = self.length = float(self.num("length") or t.length[2])
        got = dict(zip(("beam", "depth", "draught"), t.numbers(L)))
        got["beam"] *= self.wider
        if self.num("depth") is None:                                  # her side grows with her draught
            low = self.num("draught") or got["draught"] + self.deeper
            got["depth"] = max(got["depth"], math.ceil(low / (1 - t.free) * 100 + .1) / 100)
        for n in got:
            v = self.num(n)
            if v is None:
                v = got[n] if n != "draught" else got[n] + self.deeper
                if n == "draught" and self.num("depth") is not None:
                    v = min(v, self.depth * got["draught"] / got["depth"])
                v = round(min(self.f[n].hi, max(self.f[n].lo, v)), 3)
            setattr(self, n, v)
        self.said.update(length=L, beam=self.beam, depth=self.depth, draught=self.draught)
        lo, hi = t.slim
        if not lo - 1e-6 <= L / self.beam <= hi + 1e-6:
            self.clash(f"She is {L / self.beam:.1f} times as long as wide; for this type it is {lo:g} to {hi:g} times", "beam", "length")
        lo, hi = t.flat
        if not lo - 1e-6 <= self.beam / self.draught <= hi + 1e-6:
            self.clash(f"She is {self.beam / self.draught:.1f} times as wide as deep in the water; for this type it is {lo:g} to {hi:g} times", "draught", "beam")
        if self.depth - self.draught < t.free * self.depth - 1e-6:
            self.clash(f"Her deck lies {m1(self.depth - self.draught)} over the water; with a hull of {m1(self.depth)} it is at least {t.free * self.depth:.2f} m", "draught", "depth")

    def hull(self) -> None:
        m = self.hull_module = F.chosen(self.sp, "hull") if self.one("hull") == self.sp.get("hull") or self.sp.get("hull") is None else F.module("hull", self.one("hull"))
        fa = self.facts(holes=(), rails=(), busy=(), house_from=0.0, house_to=0.0)
        self.hull_own = self.own("hull", m, fa)
        self.fit_ship(m, "hull")
        self.hull_v = values(m, self.hull_own, fa)
        f = self.form = F.form(self.hull_v)
        for text, names in f.why:
            self.clash(text, *(n if n in ("length", "beam", "depth", "draught") else f"hull_{n}" for n in names), "hull")
        self.areas = {a.id: a for a in f.areas()}
        self.gear = [tuple(float(q) for q in b) for b in m.rooms(self.hull_v)] if m.rooms is not None else []
        self.blocks = [tuple(float(q) for q in b) for b in f.blocks()]

    def fit_ship(self, m, field, entry=None) -> bool:
        lo, hi = m.ships
        if lo - 1e-6 <= self.length <= hi + 1e-6:
            return True
        self.clash(f"{m.label}: for ships of {lo:g} to {hi:g} m, not {self.length:g} m", field, "length", entry=entry)
        return False

    # ------------------------------------------------------------------ places on deck
    def level(self, x0, x1) -> float:
        """The deck's height where something from x0 to x1 stands."""
        return min(self.form.deck(x) for x in (x0 + .01, (x0 + x1) / 2, x1 - .01))

    def edge(self, x0, x1) -> float:
        """The least half breadth of the deck between x0 and x1."""
        n = max(3, min(9, int((x1 - x0) / 2) + 2))
        return float(min(self.form.edge(x) for x in np.linspace(x0 + .01, x1 - .01, n)))

    def narrow(self, x0, x1) -> float:
        """The least half breadth of the whole hull between x0 and x1, from the deck to near the bottom: what goes through her."""
        zs = np.linspace(-.7 * self.draught, self.level(x0, x1) - .1, 5)
        return min(self.form.side(x, z) for x in np.linspace(x0, x1, 5) for z in zs)

    def seat(self, room, half, lim, end):
        """Where something stands whose room reaches from room[0] to room[1] (from its foot's middle) and needs ``half`` a deck to each side, as near to an end as it goes; None = there is
        no place."""
        a, b = lim
        lo, hi = room
        step = max(.1, self.length / 400)
        for k in range(max(0, int((b - a - hi + lo) / step)) + 1):
            x = (a - lo + k * step) if end == "aft" else (b - hi - k * step)
            if x + lo < a - 1e-6 or x + hi > b + 1e-6:
                break
            if self.edge(x + lo, x + hi) >= half - 1e-6:
                return round(x, 3)
        return None

    @staticmethod
    def reach(m, v) -> tuple:
        """How far its room reaches aft and forward of its foot's middle, near the deck."""
        B = boxes_of(m, v)
        low = [b for b in B if b[4] < 1.0] or B
        return min(b[0] for b in low), max(b[1] for b in low)

    def ends(self) -> None:
        """What stands at bow and stern."""
        got, own = self.many("ends")
        out = []
        for k, (i, mine) in sorted(enumerate(got), key=lambda q: F.module("thing", q[1][0]).where not in ("stern", "bow")):
            m = F.module("thing", i)
            if sum(q[0] == i for q in got[:k]) >= m.most:
                if own:
                    self.clash(f"{m.label}: one is enough", "ends", entry=("ends", k))
                continue
            if not self.suits(m, "ends", k, own):
                continue
            end = "aft" if m.where in ("aft", "stern") else "fore"
            area = self.areas.get(end) or self.areas["main"]
            lim = self.lim[area.id]
            m, v = self.thing(i, mine, bed=round(lim[1] - lim[0], 2), wide=round(2 * self.edge((lim[0] + lim[1]) / 2 - .1, (lim[0] + lim[1]) / 2 + .1), 2), tall=round(area.z, 3), place=end)
            l, w, _h = m.size(v)
            r0, r1 = self.reach(m, v)
            if m.where in ("stern", "bow"):                            # over the end: x = her stern or stem at deck height
                x = self.form.stern if m.where == "stern" else max(a.x1 for a in self.areas.values())
                z = self.form.deck(x + (.05 if m.where == "stern" else -.05))
                self.put(m, v, (x, 0, z), field="ends", entry=("ends", k))
                lim[0 if end == "aft" else 1] = x + r1 + self.gap if end == "aft" else x + r0 - self.gap
            else:
                x = self.seat((r0, r1), w / 2, lim, end)
                if x is None:
                    if own:
                        self.clash(f"{m.label}: no room for {m1(l)} by {m1(w)} at the {'stern' if end == 'aft' else 'bow'}", "ends", entry=("ends", k))
                    continue
                self.put(m, v, (x, 0, self.level(x + r0, x + r1)), field="ends", entry=("ends", k))
                lim[0 if end == "aft" else 1] = x + r1 + self.gap if end == "aft" else x + r0 - self.gap
            out.append((i, mine))
        self.lists["ends"] = out

    def suits(self, m, field, k, chosen) -> bool:
        """Is the thing made for ships of this length? (The usual one that is not stays away.)"""
        lo, hi = m.ships
        return lo - 1e-6 <= self.length <= hi + 1e-6 if not chosen else self.fit_ship(m, field, (field, k))

    # ------------------------------------------------------------------ house and funnel
    def house(self) -> None:
        self.home = None
        m, fu = F.chosen(self.sp, "house") if self.one("house") != "none" else None, F.chosen(self.sp, "funnel") if self.one("funnel") != "none" else None
        fv = None
        if fu:
            self.fit_ship(fu, "funnel")
            fa = self.facts(tall=round(self.areas["main"].z, 3))
            fv = values(fu, self.own("funnel", fu, fa), fa)
        behind = fu is not None and m is not None and self.one("funnel_at") == "house"
        if m:
            self.fit_ship(m, "house")
            place = self.one("house_at")
            aside = place == "side"                                     # at the starboard edge, near the bow: cargo as long as she is passes it
            area = self.areas.get("fore" if aside else place) if place != "middle" else None
            sides = 2.9 if any(F.module("thing", i).where == "beside" for i, _ in self.many("top")[0]) and self.length > 60 else self.way
            fl = fu.size(fv)[0] + self.gap if behind else 0.0

            def look(lim, whole):
                """Its values and its place within ``lim``."""
                wide = self.beam
                for n in range(24):                                     # its breadth follows the deck where it stands, and that its place
                    fa = self.facts(bed=round(lim[1] - lim[0], 2), wide=round(max(1.0, .36 * self.beam if aside else wide - 2 * sides), 2), place=place, behind=int(behind))
                    v = values(m, self.own("house", m, fa), fa)
                    l, w, _h = m.size(v)
                    x = self.num("house_x")
                    if x is None and self.usual("house_front") is not None:
                        x = round(self.usual("house_front") - l / 2, 3)
                    if x is None and self.usual("house_back") is not None:
                        x = round(self.usual("house_back") + l / 2, 3)
                    if x is None and place == "middle":
                        x = round((lim[0] + lim[1]) / 2 + .02 * self.length, 1)
                    if x is None:
                        need = .40 * self.beam if aside else w / 2 if m.share == 0 or self.sp.get("house_wide") is not None else m.share * self.beam * .36
                        hi = (m.front(v) if m.front is not None else max(b[1] for b in boxes_of(m, v))) if place == "fore" else l / 2        # (a bridge may stand out forward: over what stands there)
                        x = self.seat((-l / 2, max(l / 2, hi)), min(need, .99 * self.form.edge(0)), [lim[0] + (fl if place == "aft" else 0), lim[1]], "fore" if aside else place)
                    if x is None or not m.share or aside:
                        return v, x
                    e = 2 * self.edge(x - l / 2, x + l / 2)
                    if abs(e - wide) < .05 and (n > 16 or wide <= e):
                        break
                    wide = min(e, self.beam, wide if n > 16 else 999)
                return v, x
            l0, l1 = self.lim["main"]
            lims = [self.lim[area.id]] if area is not None and area.id != "main" else []
            for lim in (*lims, [l0, l1]):
                v, x = look(lim, True)
                if x is not None:
                    break
            if x is None:
                l, w, _h = m.size(v)
                self.clash(f"{m.label}: {m1(l)} long and {m1(w)} wide has no place {({'aft': 'aft', 'fore': 'at the bow', 'side': 'at the side'}).get(place, 'in the middle')}", "house", "house_at", *(f"house_{f.id}" for f in m.fields), "length", "hull")
                x = 0.0
            l = m.size(v)[0]
            self.said["house_x"] = x
            y = -max(0.0, self.edge(x - l / 2, x + l / 2) - m.size(v)[1] / 2 - .1) if aside else 0.0
            self.home = self.put(m, v, (x, y, self.level(x - l / 2, x + l / 2)), field="house")
        if fu:
            l, w, _h = fu.size(fv)
            y = self.home.at[1] if behind else 0.0
            if behind:
                x = self.home.at[0] - m.size(self.home.v)[0] / 2 - l / 2 - .05
                for q in self.blocks:                                  # not across a step in the deck
                    if x - l / 2 < q[0] < x + l / 2:
                        x = q[0] - l / 2 - .05
            else:
                x = self.usual("funnel_back")                          # (a type may keep room for cargo behind it)
                x = self.seat((-l / 2, l / 2), w / 2 + .3, self.lim["main"], "aft") if x is None else round(x + l / 2, 3)
                x = self.form.stern + l if x is None else x
            fa = self.facts(tall=round(self.level(x - l / 2, x + l / 2), 3), up=round(m.size(self.home.v)[2], 2) if self.home else 0.0, behind=int(behind))
            fv = values(fu, self.own("funnel", fu, fa), fa)
            self.put(fu, fv, (x, y, self.level(x - l / 2, x + l / 2)), field="funnel")

    # ------------------------------------------------------------------ what stands at the sides
    def free(self, way: float, low=2.2, centred=False, most=4) -> list:
        """The free stretches of the main deck, the largest first cut out: [(from, to, from, to)] in x and y. ``way`` = metres left free at the sides; ``low`` = how high it must be
        free; ``centred``: as far to port as to starboard."""
        x0, x1 = self.lim["main"]
        if x1 - x0 < 1:
            return []
        n = max(24, min(110, int((x1 - x0) / (.15 if self.small else .8))))
        X = np.linspace(x0, x1, n + 1)
        e = np.array([max(0.0, self.form.edge(x) - way) for x in np.clip(X, x0 + .01, x1 - .01)])
        e = np.minimum(e[1:], e[:-1])
        z = self.areas["main"].z
        B = [b for b in (*(b for p in self.puts for b in p.boxes), *self.gear) if b[4] < z + low and b[5] > z + .02]
        lo, hi = -e, e.copy()
        for k in range(n):
            free = [(-e[k], e[k])]
            for b in B:
                if b[0] - self.gap < X[k + 1] and b[1] + self.gap > X[k]:
                    free = [q for f0, f1 in free for q in ((f0, min(f1, b[2] - self.gap)), (max(f0, b[3] + self.gap), f1)) if q[1] - q[0] > .3]
            if centred:
                free = [(-q, q) for f0, f1 in free for q in (min(-f0, f1),) if q > .3]
            lo[k], hi[k] = max(free, key=lambda q: q[1] - q[0]) if free else (0.0, 0.0)
        out = []

        def best(i0, i1):
            top = (0.0, 0, 0, 0.0, 0.0)
            for i in range(i0, i1):
                if hi[i] <= lo[i]:
                    continue
                a, b = np.maximum.accumulate(lo[i:i1]), np.minimum.accumulate(hi[i:i1])
                area = np.maximum(0, b - a) * (X[i + 1:i1 + 1] - X[i])
                j = int(np.argmax(area))
                if area[j] > top[0]:
                    top = (float(area[j]), i, i + j + 1, float(a[j]), float(b[j]))
            return top
        todo = [(0, n)]
        while todo and len(out) < most:
            got = [(best(*q), q) for q in todo]
            (area, i, j, a, b), q = max(got, key=lambda g: g[0][0])
            if area < (.4 if self.small else 2.0) or out and area < .12 * (out[0][1] - out[0][0]) * (out[0][3] - out[0][2]):
                break
            out.append((float(X[i]), float(X[j]), a, b))
            todo.remove(q)
            todo += [w for w in ((q[0], i), (j, q[1])) if w[1] > w[0]]
        return sorted(out)

    def at_sides(self) -> None:
        """What stands at the deck's edge, on one side or both, and what goes through the hull."""
        got, own = self.many("stands")
        out, main = [], self.areas["main"]
        order = sorted(range(len(got)), key=lambda k: F.module("thing", got[k][0]).where != "through")
        for k in order:
            i, mine = got[k]
            m = F.module("thing", i)
            if sum(q[0] == i for q in got[:k]) >= m.most:
                if own:
                    self.clash(f"{m.label}: {'one is' if m.most == 1 else f'{m.most} are'} enough", "stands", entry=("stands", k))
                continue
            if not self.suits(m, "stands", k, own):
                continue
            m, v = self.thing(i, mine, bed=round(main.length, 2), wide=round(2 * self.broad, 2), tall=round(main.z, 3), side=1)
            l, w, _h = m.size(v)
            x0, x1 = self.lim["main"]
            if m.spots is not None:
                ways = [(x0, x1)]                                      # along the whole deck, else as far as the house
                if self.home:
                    a, b = min(q[0] for q in self.home.boxes) - self.gap, max(q[1] for q in self.home.boxes) + self.gap
                    ways += sorted(((x0, a), (b, x1)), key=lambda q: q[0] - q[1])[:1]
                for a, b in ways:
                    trial = [(m, v, (float(x), float(y), self.level(x - l / 2, x + l / 2)), t) for x, y, t in m.spots(v, (a, b, self.narrow if m.where == "through" else self.edge))]
                    fits = self.free_for(trial)
                    if fits:
                        break
                if fits or own:
                    for q in trial:
                        self.put(*q, field="stands", entry=("stands", k))
                    out.append((i, mine))
                continue
            x = mine.get("x")
            want = x if x is not None else x0 + l / 2 + m.likes * max(0, x1 - x0 - l)
            sides = (1, -1) if m.pair else (1 if mine.get("side", "port") == "port" else -1,)
            step, done = max(.25, self.length / 200), None
            for q in [0] if x is not None else [s * n for n in range(int((x1 - x0) / step) + 1) for s in ((1, -1) if n else (1,))]:
                at = want + q * step
                if at - l / 2 < x0 - 1e-6 or at + l / 2 > x1 + 1e-6:
                    if x is None:
                        continue
                if at - l / 2 < self.form.stern or at + l / 2 > self.form.bow:
                    break
                e = self.edge(at - l / 2, at + l / 2)
                if e < w * (1.0 if m.pair else .6):
                    continue
                trial = [(m, v, (round(at, 3), s * (e - w / 2 - (0 if m.over else .05)), self.level(at - l / 2, at + l / 2)), (1, s)) for s in sides]
                if self.free_for(trial):
                    done = trial
                    break
            if done is None:
                if own:
                    self.clash(f"{m.label}: no free place of {m1(l)} by {m1(w)} at the side of the deck", "stands", entry=("stands", k))
                continue
            for q in done:
                self.put(*q, field="stands", entry=("stands", k))
            out.append((i, mine))
        self.lists["stands"] = out
        self.cranes("side")

    @staticmethod
    def beside(m, at, p) -> tuple:
        """The rooms of ``p`` that something at ``at`` must keep clear of: a crane round a leg stands over what is on that leg's house."""
        if not getattr(m, "rides", False) or p.at[:2] != tuple(at[:2]):
            return p.boxes
        return tuple(b for b in p.boxes if not (at[2] - .2 < b[4] and b[5] < at[2] + 4.2))

    def free_for(self, trial) -> bool:
        there = [b for p in self.puts for b in self.beside(trial[0][0], trial[0][2], p)] + self.blocks + self.gear
        return not any(meet(a, b) for m, v, at, t in trial for a in moved(boxes_of(m, v), at, t) for b in there)

    # ------------------------------------------------------------------ deck, cranes, load
    def deck(self) -> None:
        self.beds = []
        m = F.chosen(self.sp, "deck") if self.one("deck") != "none" else None
        if m:
            self.fit_ship(m, "deck")
        runs = self.free(.05 if m and m.whole else self.way, centred=bool(m and m.centred))
        big = max([q[1] - q[0] for q in runs] or [0])
        for a, b, y0, y1 in runs:
            if m and b - a < m.least:
                continue
            fa = self.facts(bed=round(b - a, 2), wide=round(y1 - y0, 2), tall=round(self.areas["main"].z, 3))
            own = self.own("deck", m, fa) if m else {}
            least = next((f.lo for f in m.fields if f.id == "across"), None) if m else None
            if least is not None and own.get("across", 0) > fa["wide"] - .6 and self.sp.get("deck_across") is None:        # as wide as what stands beside it leaves
                own["across"] = self.said["deck_across"] = max(least, round(fa["wide"] - .6, 1))
            v = values(m, own, fa) if m else None
            z = self.level(a, b)
            p = self.put(m, v, ((a + b) / 2, (y0 + y1) / 2, z), field="deck") if m else None
            self.beds.append((a, b, (y1 - y0) / 2, (y0 + y1) / 2, z, p))
        if m and not self.beds:
            self.clash(f"{m.label}: needs {m1(m.least)} of free deck, the longest stretch is {m1(big)}", "deck", "stands", "house", "length", "house_at")

    def cranes(self, where: str) -> None:
        """First those at the sides, then – between the hatches – those in the middle."""
        got, own = self.many("cranes")
        got = [(k, i, mine, mine.get("stand") or first(next(f for f in F.module("thing", i).fields if f.id == "stand"))) for k, (i, mine) in enumerate(got)]
        mine_now = [q for q in got if (q[3] == "middle") == (where == "middle")]
        if where == "side":
            self.lists["cranes"] = []
        x0, x1 = self.lim["main"]
        posts = [(p.at[0] + x, p.at[2]) for *_r, p in self.beds if p is not None for x in p.module.posts(p.v)] if where == "middle" else []
        if where == "middle" and not posts:                            # an open deck: along its middle
            n = len(mine_now)
            runs = [(a, b, z) for a, b, _h, _y, z, _p in self.beds] if not any(p for *_q, p in self.beds) or self.one("deck") == "open" else []
            posts = [(a + (b - a) * (k + .5) / n, z) for a, b, z in runs[:1] for k in range(n)]
        free = [k for k, q in enumerate(mine_now) if q[2].get("x") is None]
        if posts and free and len(posts) > len(free):
            posts = [posts[int(round(j))] for j in np.linspace(0, len(posts) - 1, len(free) + 2)[1:-1]] if len(free) < len(posts) - 1 else posts[:len(free)]
        gap = min([b[0] - a[0] for a, b in zip(posts, posts[1:])] or [x1 - x0])
        for n, (k, i, mine, stand) in enumerate(mine_now):
            m = F.module("thing", i)
            if not self.suits(m, "cranes", k, own):
                continue
            x = mine.get("x")
            if m.rides:
                trial = self.round_a_leg(i, mine, stand)
                if trial is None:
                    if own:
                        self.clash(f"{m.label}: there is no leg {'in the middle' if stand == 'middle' else 'to ' + stand} to stand round", "cranes", "stands", entry=("cranes", k))
                    continue
                m = trial[0][0][0]
            elif where == "middle":
                if x is None:
                    j = free.index(n)
                    if j >= len(posts):
                        if own:
                            self.clash(f"{m.label}: there is no place for it in the middle of this deck", "cranes", "deck", entry=("cranes", k))
                        continue
                    x = posts[j][0]
                m, v = self.thing(i, mine, gap=round(gap, 2), tall=round(self.level(x - .1, x + .1), 3), **self.before(x, self.level(x - .1, x + .1)))
                l, w, _h = m.size(v)
                trial = [[(m, v, (round(x, 3), 0.0, self.level(x - .5, x + .5)), t)] for t in ((-1, -1), (1, 1))]
            else:
                side = 1 if stand == "port" else -1
                same = [j for j, q in enumerate(mine_now) if q[3] == stand and q[2].get("x") is None]
                m, v = self.thing(i, mine, gap=round((x1 - x0) / max(1, len(same)), 2), side=side, tall=round(self.areas["main"].z, 3), inboard=round(.35 * self.beam, 2),
                                  **self.before(mine.get("x") or x0 + (x1 - x0) * .5 / len(same), self.areas["main"].z))
                l, w, _h = m.size(v)
                want = x if x is not None else x0 + (x1 - x0) * (m.likes if m.onward or len(same) == 1 else (same.index(n) + .5) / len(same))
                trial = []
                for q in [0] if x is not None else [s * j * self.length / 60 for j in range(60) for s in ((1, -1) if j else (1,))]:
                    at = want + q
                    if at - l / 2 < x0 or at + l / 2 > x1:
                        continue
                    e = self.edge(at - l / 2, at + l / 2)
                    if w > 2 * e:
                        continue
                    if m.onward:                                       # how it lies goes by what it has before it from there
                        m, v = self.thing(i, mine, gap=round(self.length, 2), side=side, tall=round(self.areas["main"].z, 3), inboard=round(e - w / 2, 2), **self.before(at, self.areas["main"].z))
                        trial = [[(m, v, (round(at, 3), side * (e - w / 2 - .05), self.level(at - l / 2, at + l / 2)), (1, 1))]]
                        if self.free_for(trial[0]):
                            break
                        continue
                    trial += [[(m, v, (round(at, 3), side * (e - w / 2 - .05), self.level(at - l / 2, at + l / 2)), t)] for t in ((-1, -1), (1, 1))]
            done = next((t for t in trial if self.free_for(t)), None)
            if done is None:
                if own:
                    self.clash(f"{m.label}: no free place on the deck {'in the middle' if where == 'middle' else 'to ' + stand} for its post and its boom", "cranes", "house", "house_at", "deck", "stands", "funnel_at",
                               entry=("cranes", k))
                continue
            self.put(*done[0], field="cranes", entry=("cranes", k), kind="crane")
            self.lists["cranes"].append((i, mine))

    def before(self, x, z) -> dict:
        """What a crane with its foot at x, height z, has before it: the way to the house's back, the house's height over its foot."""
        if self.home is None:
            return {}
        return {"ahead": round(min(b[0] for b in self.home.boxes) - x, 1), "up": round(max(b[5] for b in self.home.boxes) - z, 1)}

    def round_a_leg(self, i, mine, stand):
        """Where a crane that stands round a leg goes: on the house of the hindmost (or foremost) one on its side; None = there is none."""
        side = 1 if stand == "port" else -1
        legs = sorted((p for p in self.puts if getattr(p.module, "holds", None) is not None and p.at[1] * side > 0), key=lambda p: p.at[0])
        if stand == "middle" or not legs:
            return None
        p = legs[-1 if mine.get("end") == "fore" else 0]
        r, _a, b, h = p.module.holds(p.v)
        ahead = [q.at[0] - p.at[0] for q in legs if q.at[0] > p.at[0] + 1]
        z = p.at[2] + h
        m, v = self.thing(i, mine, gap=round(min(ahead or [self.length]), 2), side=side, tall=round(z, 3), leg=round(r, 3), seat=round(b, 3), inboard=round(abs(p.at[1]), 2), **self.before(p.at[0], z))
        w = v
        if any(f.id == "rest" for f in m.fields):                      # turned to face aft its boom lies over the free deck: no frame stands ahead of it
            m, w = self.thing(i, {**mine, "rest": "no"}, gap=round(min(ahead or [self.length]), 2), side=side, tall=round(z, 3), leg=round(r, 3), seat=round(b, 3), inboard=round(abs(p.at[1]), 2), **self.before(p.at[0], z))
        return [[(m, q, (p.at[0], p.at[1], z), t)] for q, t in ((v, (1, 1)), (w, (-1, -1)))]

    def load(self) -> None:
        m = F.chosen(self.sp, "load") if self.one("load") != "none" else None
        if not m:
            return
        self.fit_ship(m, "load")
        done = False
        eye = ()
        if self.home is not None:
            ex, ez = self.home.module.eye(self.home.v)
            eye = (self.home.at[0] + ex, self.home.at[2] + ez, self.form.bow)
        above = [b for p in self.puts if p.kind == "crane" for b in p.boxes]
        for a, b, h, y, z, p in sorted(self.beds, key=lambda q: (q[0] - q[1]) * q[2]) if m.once else self.beds:
            if done and m.once:
                break
            place = p.module.floor(p.v) if p is not None else ((a - b) / 2, (b - a) / 2, h, 0.0)
            if place is None:
                continue
            f0, f1, half, up = place
            for q in above:                                            # what only just reaches in makes the load a little narrower
                inner = max(q[2] - y, y - q[3])
                if q[0] < b and q[1] > a and .8 * half < inner < half + .1 and not (m.once and q[4] > z + up + 14):  # (a boom high over the deck: ``up`` tells the load)
                    half = inner - .1
            posts = [b for b in above if b[2] < y + half and b[3] > y - half]
            x = (a + b) / 2
            runs = [(x + f0, x + f1)]
            for q in posts:                                            # not under a crane's post
                if q[4] < z + up + 1.0:
                    runs = [r for s0, s1 in runs for r in ((s0, min(s1, q[0] - self.gap)), (max(s0, q[1] + self.gap), s1)) if r[1] - r[0] > 1.0] if any(q[0] < s1 and q[1] > s0 for s0, s1 in runs) else runs
            if posts:
                runs = [max(runs, key=lambda r: r[1] - r[0])] if runs else []
            for s0, s1 in runs:
                s0, s1 = float(s0), float(s1)
                xm = (s0 + s1) / 2
                over = min([b[4] for b in posts if b[0] < s1 and b[1] > s0 and b[4] >= z + up + 1.0] or [999.0]) - z - up        # what a boom at rest leaves free
                fa = self.facts(bed=round(s1 - s0, 2), wide=round(2 * half, 2), tall=round(z + up, 3), eye=tuple(round(q, 2) for q in (eye[0] - xm, eye[1] - z - up, eye[2] - xm)) if eye else (), up=round(over, 2))
                v = values(m, self.own("load", m, fa), fa)
                l, w, hh = m.size(v)
                if l <= 0 or l > s1 - s0 + .01 or w > 2 * half + .01 or hh > over:
                    continue
                self.put(m, v, (xm, y, z + up), field="load")
                done = True
        if not done:
            self.clash(f"{m.label}: no free deck for it", "load", "deck", "stands", *(f"load_{f.id}" for f in m.fields))

    # ------------------------------------------------------------------ on the house, under the stern
    def on_house(self) -> None:
        got, own = self.many("top")
        out = []
        self.lists["top"] = out
        if self.home is None:
            if own and got:
                self.clash(f"{F.module('thing', got[-1][0]).label}: there is no house to stand on", "top", "house", entry=("top", len(got) - 1))
            return
        hm, hv, at = self.home.module, self.home.v, self.home.at
        r0, r1, half, up = hm.roof(hv)
        l0, w0, h0 = hm.size(hv)
        left = r1
        for k, (i, mine) in sorted(enumerate(got), key=lambda q: -F.module("thing", q[1][0]).likes):       # what likes to stand forward first
            m = F.module("thing", i)
            if sum(q[0] == i for q in got[:k]) >= m.most:
                if own:
                    self.clash(f"{m.label}: one is enough", "top", entry=("top", k))
                continue
            if not self.suits(m, "top", k, own):
                continue
            m, v = self.thing(i, mine, bed=round(left - r0, 2), wide=round(w0, 2), roof=round(2 * half, 2), up=round(h0, 2), tall=round(at[2] + up, 3))
            l, w, h = m.size(v)
            if m.where == "beside":
                z = max(0.0, min(h0 - h - .3, h0 * .35))
                y = w0 / 2 + w / 2 + .1
                e = self.edge(at[0] - l / 2, at[0] + l / 2)
                trial = [(m, v, (at[0], at[1] + s * y, at[2] + z), (1, s)) for s in (1, -1)]
                if abs(at[1]) + y + w / 2 > e + .6 or not self.free_for([(m, v, (at[0], at[1] + s * (y + .01), at[2] + z), (1, s)) for s in (1, -1)]):
                    if own:
                        room = max(0, e + .6 - abs(at[1]) - w0 / 2)
                        self.clash(f"{m.label}: beside the house {m1(room)} are free, it needs {m1(w + .1)}" if room < w + .1 else f"{m.label}: beside the house something else stands in the way", "top", "house_wide", "house", entry=("top", k))
                    continue
                for q in trial:
                    self.put(*q, field="top", entry=("top", k))
            else:
                if left - r0 < l - 1e-6 or w > 2 * half + 1e-6 and not m.over:
                    if own:
                        self.clash(f"{m.label}: {m1(l)} by {m1(w)} needed, {m1(max(0, left - r0))} by {m1(2 * half)} free on the house", "top", "house", "house_floors", entry=("top", k))
                    continue
                self.put(m, v, (at[0] + left - l / 2, at[1], at[2] + up), field="top", entry=("top", k))
                left -= l + .1
            out.append((i, mine))

    def drive(self) -> None:
        m = self.driven = F.chosen(self.sp, "drive") if self.one("drive") != "none" else None
        if not m:
            return
        self.fit_ship(m, "drive")
        fa = self.facts(spots=(), stern=self.form.stern)
        own = self.own("drive", m, fa)
        n = m.count(values(m, own, fa))
        spots = tuple(tuple(round(float(q), 4) for q in s) for s in self.form.spots(m.what, n))
        if any(s[3] < .12 * self.draught and m.what in ("prop", "pod", "azimuth") for s in spots):
            self.clash(f"{m.label}: under this stern there is no room for {'it' if n == 1 else f'{n} of them'}", "drive", *(f"drive_{f.id}" for f in m.fields), "hull_stern", "hull")
        self.put(m, values(m, own, self.facts(spots=spots, stern=round(float(self.form.stern), 4))), (0, 0, 0), field="drive")

    def draw_hull(self) -> None:
        """Last: what stands on her says where rails and openings are."""
        a = self.areas["main"]
        holes = tuple(tuple(round(q, 3) for q in b) for p in self.puts for b in moved(p.module.holes(p.v), p.at, p.turn))
        rails = []
        shut = [b for p in self.puts if p.module.role in ("house", "funnel", "thing") for b in p.boxes if b[4] < a.z + 1.0 and b[5] > a.z] + self.blocks
        for s in (1, -1):
            runs = [(a.x0 + .1, a.x1 - .1)]
            for b in shut:
                y = max(b[3] * s, b[2] * s)
                e = self.edge(max(a.x0, b[0]), min(a.x1, b[1])) if b[1] > a.x0 and b[0] < a.x1 else 99
                if y > e - .5:
                    runs = [r for r0, r1 in runs for r in ((r0, min(r1, b[0] - .1)), (max(r0, b[1] + .1), r1)) if r[1] - r[0] > 1.4]
            rails += [(round(r0, 2), round(r1, 2), s) for r0, r1 in runs]
        busy = tuple(sorted({tuple(round(q, 2) for q in b) for p in self.puts if p.module.role != "drive" for b in p.boxes if any(b[4] < q.z + 1.1 and b[5] > q.z + .3 and b[0] < q.x1 and b[1] > q.x0
                                                                                                                               for q in self.areas.values())}))
        h = self.home
        l = h.module.size(h.v)[0] / 2 if h else 0
        fa = self.facts(holes=holes, rails=tuple(rails), busy=busy, house_from=round(h.at[0] - l, 3) if h else 0.0, house_to=round(h.at[0] + l, 3) if h else 0.0)
        self.hull_put = Put(self.hull_module, values(self.hull_module, self.hull_own, fa), field="hull", kind="hull")

    # ------------------------------------------------------------------ what does not go together
    FIELD = {"house": ("house", "house_at", "house_x", "house_floors", "house_wide", "house_long"), "funnel": ("funnel", "funnel_at"), "deck": ("deck",), "load": ("load",)}

    def about(self, p) -> tuple:
        return (*self.FIELD.get(p.field, (p.field,)), *([f"load_{f.id}" for f in p.module.fields] if p.field == "load" else []))

    def fits(self) -> None:
        """Nothing stands in another thing, and nothing over the side."""
        P = self.puts
        for i, p in enumerate(P):
            for q in P[i + 1:]:
                deep = max((min(min(a[k + 1], b[k + 1]) - max(a[k], b[k]) for k in (0, 2, 4)) for a in self.beside(q.module, q.at, p) for b in self.beside(p.module, p.at, q) if meet(a, b)), default=0)
                if p.entry is not None and p.entry == q.entry or not deep:
                    continue
                late = q if q.entry else p
                self.clash(f"{p.label} and {small(q.label)}: there is no room for both in that place, {max(.1, deep):.1f} m too little", *self.about(q), *self.about(p), entry=late.entry)
            if p.module.role == "drive":
                continue
            if any(meet(a, b, .06) for a in p.boxes for b in self.blocks):
                self.clash(f"{p.label}: the raised end of the ship is in the way", *self.about(p), "hull_fore", "hull_aft", entry=p.entry)
            if getattr(p.module, "over", False) or p.field in ("top",) or getattr(p.module, "where", "") in ("bow", "stern"):
                continue
            z = p.at[2]
            for b in p.boxes:
                if b[4] < z + 1.0 and b[1] - b[0] < self.length:
                    if b[0] < self.form.stern - .05 or b[1] > self.form.bow + .05:
                        out = max(self.form.stern - b[0], b[1] - self.form.bow)
                        self.clash(f"{p.label} stands out {m1(max(.1, out))} over the {'stern' if b[0] < self.form.stern else 'bow'}", *self.about(p), entry=p.entry)
                        break
                    e = self.edge(b[0], b[1])
                    if max(b[3], -b[2]) > e + .08:
                        self.clash(f"{p.label}: {m1(max(b[3], -b[2]) * 2)} wide, the deck there is {m1(2 * e)}", *self.about(p), "beam", entry=p.entry)
                        break

    def needs(self) -> None:
        there = {t for p in (*self.puts, self.hull_put) for t in p.module.gives} | {self.form.family}
        for p in (*self.puts, self.hull_put):
            for tag, why in p.module.needs:
                if (tag[1:] in there) if tag[0] == "-" else tag not in there:
                    self.clash(why, *self.about(p), entry=p.entry)

    # ------------------------------------------------------------------ weight and water
    def weigh(self) -> None:
        w = self.water = self.form.water()
        body = self.form.body()
        self.weight = max(1e-3, w.weight)                              # (a leg fills the well it stands in)
        W, M, X = body, body * .52 * self.depth, 0.0
        for p in self.puts:
            t = p.tonnes
            W, M, X = W + t, M + t * (p.middle[2] + self.draught), X + t * p.at[0]
        own = W - sum(p.tonnes for p in self.puts if p.module.role == "load")
        self.goods = self.stowed(W)
        for c in self.goods:
            W, M, X = W + c.tonnes, M + c.tonnes * (c.at[2] + self.draught), X + c.tonnes * c.at[0]
        self.light, self.laden = own, W
        rest = self.weight - W
        self.too_heavy = 0.0
        if rest < 0:
            deeper = min(self.f["draught"].hi, (1 - self.type.free) * (self.depth if self.num("depth") else self.f["depth"].hi), self.beam / self.type.flat[0]) - self.draught
            step = -rest / max(1e-6, w.lwl * w.bwl * 1.025 * .8)
            if deeper > .02 and self.num("draught") is None:
                self.too_heavy = min(deeper, max(.02, step))
            heavy = max(self.puts, key=lambda p: p.tonnes, default=None)
            self.clash(f"She is {-rest:{',.0f' if -rest >= 10 else '.2f'}} t too heavy: with a draught of {self.draught:.2f} m the water carries {self.weight:{',.0f' if self.weight >= 100 else '.1f'}} t", "draught", *(self.about(heavy) if heavy else ()), "load", "cranes", "beam", "length",
                       entry=heavy.entry if heavy else None)
        M += max(0, rest) * self.form.ballast * min(self.depth, 1.9 * self.draught)
        self.kg = M / max(W, self.weight)
        self.gm = w.kb + w.bm - self.kg
        if self.gm < GM:
            high = max(self.puts, key=lambda p: p.tonnes * p.middle[2], default=None)
            self.clash(f"She would fall over: her stability (GM) is {self.gm:.2f} m, she needs {GM:.2f} m", *(self.about(high) if high else ()), "load", "cranes", "beam", "house_floors", "draught", "depth", entry=high.entry if high else None)

        # cranes and cargo at one side: ballast at the other holds her upright, as far as she can still carry it
        side = sum(p.tonnes * p.at[1] for p in self.puts) + sum(c.tonnes * c.at[1] for c in self.goods)
        over = abs(side) - max(0, rest) * .3 * self.beam
        lean = math.degrees(math.atan2(over, max(self.weight, W) * max(self.gm, GM))) if over > 0 else 0.0
        if lean > 3:
            far = max(self.puts, key=lambda p: (p.tonnes * p.at[1] + sum(c.tonnes * c.at[1] for c in p.cargo)) * (1 if side > 0 else -1))
            self.clash(f"She would lean {lean:.0f} degrees to {'port' if side > 0 else 'starboard'}, also with all the ballast she can carry", *self.about(far), "cranes", "load", "beam", "draught", entry=far.entry)

    def stowed(self, before: float) -> tuple:
        """What she carries in holds and tanks and on her hooks: of what is loose or liquid no more than she can bear at her draught beside the ``before`` tonnes that are there."""
        deck = [c for p in self.puts if p.module.role != "load" for c in p.cargo]
        full = any(c.floor is not None for c in deck)                  # (her holds are full already: no containers in them too)
        got = deck + [c for p in self.puts if p.module.role == "load" for c in p.cargo if c.floor is None or not full]
        fixed, loose = (sum(c.tonnes for c in got if (c.floor is None) == q) for q in (True, False))
        q = min(1.0, max(0.0, (self.weight - before - fixed) * .96 / loose)) if loose > 0 else 1.0        # (the rest is fuel, stores and water)
        return tuple(c.share(q) for c in got if c.tonnes > 0)

    # ------------------------------------------------------------------ what follows
    def free_deck(self) -> tuple:
        runs = self.free(.05, 3.0)
        if not runs:
            return ()
        a, b, y0, y1 = max(runs, key=lambda r: (r[1] - r[0]) * (r[3] - r[2]))
        return (round(a, 2), round(b, 2), round(y0, 2), round(y1, 2), round(self.areas["main"].z, 3))

    def top_of(self) -> float:
        """The highest point over the water: what a bridge must leave free."""
        return max([b[5] for p in self.puts for b in p.boxes] + [a.z for a in self.areas.values()])

    def figures(self) -> dict:
        """Numbers to read: metres, tonnes, seconds."""
        d = self.free_deck()
        return {"length": self.length, "beam": self.beam, "draught": self.draught, "freeboard": round(self.depth - self.draught, 2), "air_draught": round(self.top_of(), 1), "weight": round(self.weight, 1),
                "own_weight": round(self.light, 1), "carries": round(self.weight - self.light, 1), "cargo": round(self.laden - self.light, 1), "ballast": round(max(0.0, self.weight - self.laden), 1), "gm": round(float(self.gm), 2), "roll_period": round(self.floats().roll_period, 1),
                "deck_long": round(d[1] - d[0], 1) if d else 0.0, "deck_wide": round(d[3] - d[2], 1) if d else 0.0}

    def size(self) -> Size:
        B = [b for p in self.puts for b in p.boxes]
        f = self.form
        x0, x1, y, z, deep = f.stern, f.bow, self.beam / 2, max(a.z for a in self.areas.values()) + 1.15, self.draught       # (her rails)
        if self.hull_module.extent is not None:
            a = self.hull_module.extent(self.hull_put.v)
            x0, x1, y, z, deep = min(x0, a[0]), max(x1, a[1]), max(y, a[2]), max(z, a[3]), max(deep, a[4])
        return Size(float(min([x0] + [b[0] for b in B])), float(max([x1] + [b[1] for b in B])), float(2 * max([y] + [abs(q) for b in B for q in b[2:4]])), float(max([z] + [b[5] for b in B])),
                    float(max([deep] + [-b[4] for b in B])))

    def floats(self):
        """Her as a ``core/vessel_kinds.Kind``: 0839 sails her, 0840 lets her float."""
        w, k = self.water, BY_KEY[self.type.vessel]
        s = self.size()
        speed = self.usual("knots") or self.type.knots
        n = len(dict(self.driven_spots())) if self.driven else 0
        demi = w.demi
        wide = 2 * demi if demi else w.bwl
        got = replace(k, key="", base=k.key, name=self.type.label, what=(self.type.about or self.type.label)[:200], hull="cat" if demi else "box" if self.form.family == "pontoons" else k.hull if k.hull != "cat" else "mono",
                       length=float(s.length), beam=float(max(self.beam, w.bwl)), depth=float(self.depth), lwl=float(min(w.lwl, s.length)), bwl=float(w.bwl), demi=float(demi), draught=float(self.draught),
                       below=round(float(max(0, s.deep - self.draught)), 3), block=float(self.weight / 1.025 / (w.lwl * wide * self.draught)), weight=float(self.weight), gm=float(min(60, max(.02, self.gm))),
                       cruise=float(speed), top=float(speed * 1.15), thrusters=(), dp="none",
                       propulsion=f"{n} x {small(self.driven.label)}"[:200] if self.driven else "none")
        turn, stop = _least(got, EASY)
        return replace(got, turn_lengths=float(max(k.turn_lengths, 3.0, turn)), stop_lengths=float(max(k.stop_lengths, 3.0, stop)))

    def driven_spots(self) -> list:
        p = next((p for p in self.puts if p.field == "drive"), None)
        return list(enumerate(p.v._got.get("spots", ()))) if p else []

    def pieces(self) -> list:
        return [Piece(p.module, p.v, p.at, p.turn, kind=p.kind) for p in (self.hull_put, *self.puts)]

    def axle_list(self) -> list:
        return []

    def coupling(self) -> dict:
        return {}
