"""Slots: the parts of a cab or a van that can be changed for another – bumper, lamps, grille, mirrors, steps … (task 0903a; no Blender).
How to write one: ``tasks/0903/PARTS-API.md``.

A **slot** is a named place on a type: its zero, its outline, what stands behind it, and which of the type's own parts stand there (``drawn``). A
**part** is a module (``modular.py``) in ``cab_parts/`` or ``van_parts/`` that says which slot it is for. No part knows a type, no type knows a part.

The type is drawn once. With every slot as the type has it the vehicle has that one shape, as before. When one is changed it is shown as its
**core** (what lies in no slot), a **slice** for each slot that stays, and the chosen parts: the slices are cut out of the same drawing, so together
they are the type to the triangle, and there is one of each however many combinations there are.
"""
from __future__ import annotations

import math
import sys
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

import numpy as np

from . import cab_move, kit
from .kit import Door
from .modular import Module, Piece, Values, first, model_of, placed, plain_number, small, values
from .spec import AS_USUAL, Field, Option

STANDARD, NONE = "standard", "none"
GROUPS = ("Front", "Sides and rear")
# every slot there is: id -> (label, group). An id never changes, has no "_" and is no other choice's: saved projects name it
SLOTS = {
    "bumper": ("Bumper", 0), "hatch": ("Front hatch", 0), "headlamps": ("Headlamps", 0), "grille": ("Upper grille", 0), "intake": ("Lower grille", 0),
    "foglamps": ("Fog lamps", 0), "visor": ("Sun visor", 0), "mirrors": ("Mirrors", 1), "steps": ("Steps", 1), "arches": ("Wheel arch edges", 1),
    "deflectors": ("Air deflectors", 1), "markers": ("Side marker lamps", 1), "strips": ("Side strips", 1), "railcover": ("Sliding door rail", 1), "handles": ("Door handles", 1),
    "rearbumper": ("Rear bumper", 1), "taillamps": ("Rear lamps", 1), "plateholder": ("Number plate holder", 1), "badge": ("Badge", 0)}
AS_USUAL.update(SLOTS)                                  # (their "standard" is not written: a text from before there were slots stays as it is)
LIMIT = (12000, 1800, 240, 60)                          # triangles of a part: close, near, light, distant (the last for 0885a's fourth level)
# the lamps the law asks for: a part in this slot brings one of each kind, an opening for them is never closed (UN R48)
MUST = {"headlamps": ("dipped", "main", "indicator", "front_position"), "taillamps": ("tail", "stop", "indicator", "reversing"), "rearbumper": ("reflector_red", "rear_fog")}
# (a slot may say others: ``Slot.must``)
# what stands open with ``v.doors``: door -> values of that choice
OPENS = {"door_fl": ("driver",), "door_side": ("slide", "work"), "door_rl": ("rear", "work"), "door_rr": ("rear", "work")}
# what a part may ask for beside what every module may: name -> what it is
FACTS = {
    "slot_wide": "the slot's outline: how wide", "slot_high": "… and how high", "outline": "its corners from the slot's zero: (across, up)", "bow": "how the surface runs across: ((across, metres out), …)",
    "lean": "… and upwards: ((up, metres out), …)", "holes": "what must stay open in it: ((slot, its corners from this slot's zero), …)"}


# --------------------------------------------------------------------------------------------- what a type and a part say
@dataclass(frozen=True)
class Also:
    """A further place where the same part stands once more: the edges of the rear wheel arches, the handle of the sliding door."""
    at: tuple                           # as ``Slot.at``, not an offset
    pair: object = None                 # as ``Slot.pair``; None = the same
    on: str = ""                        # as ``Slot.on``; "" = the same


@dataclass(frozen=True)
class Slot:
    """A place on a type, in the type's own coordinates (metres; x forward, y left, z up). ``outline`` = its corners seen from outside: (y, z) at the
    front and the rear, (x, z) at a side, from ``at``."""
    id: str
    at: tuple                           # its zero, on the surface: of a pair, the left one's
    outline: tuple                      # ((-1.2, -.3), (1.2, -.3), …)
    look: str = "front"                 # front | side (the left one) | rear: which way is out
    drawn: tuple = ()                   # names of the type's own parts there begin so; "NUMBER PLATE@front" = only those in the front half (@rear, @side: see ``HALVES``)
    pair: object = False                # True: the same on the right, mirrored. "right": only there, described as if it were on the left
    on: str = "cab"                     # what it moves with: "cab", "frame" (stays when the cab tilts), or a door: "door_fl"
    open: bool = True                   # behind it is a hole: a part must cover the outline. False: closed bodywork, a part may be smaller
    room: tuple = (.25, .15)            # metres a part may reach behind the surface and out of it
    bow: tuple = ()                     # the surface across, ((across, out), …), straight between; () = flat
    lean: tuple = ()                    # … and upwards
    form: str = ""                      # the name of its opening: lamps made for one say it (``Part.forms``)
    inside: str = ""                    # the slot this opening is cut into: "bumper", "hatch"; a marker lamp in the arch's edge: "arches"
    tags: tuple = ()                    # what a part can ask for: "truck", "old", "round_nose"
    standard: str = ""                  # "" = the type draws it itself; else the part that stands there
    also: tuple = ()                    # ``Also``: where the same part stands once more
    bare: bool = False                  # may be left away: the choice "None"
    only: dict = field(default_factory=dict)        # {"form": ("closed", "crew")}: only with these choices of the vehicle
    sized: Callable = None              # sized(v) -> {"at": …, "outline": …}: what is different at another size of the type
    label: str = ""                     # another name than in ``SLOTS``: "Side step"
    must: tuple = ()                    # the lamps the law asks for here when they are others than ``MUST`` says: a van with the rear fog lamp in its rear lamps
    corner: tuple = ()                  # (from, to) metres behind its zero: there the vehicle's side runs, and a part goes on along it as the type's own does; not held against outline and room


@dataclass(frozen=True)
class Opening:
    """An opening of a part's own for another slot: a bumper with round holes for the lamps. ``fill`` = the part that stands there when nothing
    else is chosen: it always brings one."""
    at: tuple                           # from the zero of the slot it is in
    outline: tuple
    fill: str
    form: str = ""
    bow: tuple = ()
    lean: tuple = ()
    room: tuple = (.25, .10)


@dataclass(frozen=True)
class Part(Module):
    """What can stand in a slot. It draws from the slot's zero, x forward, y left, z up; of a pair the left one."""
    slot: str = ""
    fits: tuple = ()                    # tags the slot must have, all of them; () = goes on every type that has the slot
    wide: tuple = (0.0, 9.0)            # the outline it can be made to: width from, to
    high: tuple = (0.0, 9.0)            # … and height
    forms: tuple = ()                   # the openings it is made for; () = it is drawn to any outline
    openings: object = field(default_factory=dict)      # {slot: Opening, or None = closed}, or openings(v). A slot not named keeps the type's own
    mounts: Callable = lambda v: {}     # {"bumper": Mount(…)} from its own zero, None = no place for things there any more. Not named = as on the type
    takes: tuple = ()                   # what else it takes: slots ("intake"), mounts ("roof_rear"), places of things at a van's rear ("step", "lamps")
    ahead: Callable = lambda v: 0.0     # metres the vehicle gets longer with it, at the front or, in a slot at the rear, there
    beside: Callable = lambda v: 0.0    # metres it stands out at each side
    above: Callable = lambda v: 0.0     # its top above the slot's zero, when that may be the vehicle's highest point; 0 = it is not
    couplings: Callable = lambda v: {}  # {"ball": (x, y, z)} from its own zero
    ages: tuple = ()                    # seen at random only on a type whose slot has one of these tags; () = on all
    role = "part"

    def opening(self, v) -> dict:
        return self.openings(v) if callable(self.openings) else self.openings


# --------------------------------------------------------------------------------------------- a slot, worked with
def box(s) -> tuple:
    """((across from, to), (up from, to)) of an outline."""
    P = np.asarray(s.outline if hasattr(s, "outline") else s, float)
    return (float(P[:, 0].min()), float(P[:, 0].max())), (float(P[:, 1].min()), float(P[:, 1].max()))


def out_at(s, a, b) -> np.ndarray:
    """How far the surface stands out at (across, up): ``s`` = a slot, or a part's values that has ``bow`` and ``lean``."""
    a, b, d = np.asarray(a, float), np.asarray(b, float), 0.0
    for line, q in ((s.bow, a), (s.lean, b)):
        if len(line):
            L = np.asarray(sorted(line), float)
            d = d + np.interp(q, L[:, 0], L[:, 1])
    return d + 0.0 * a


def on_surface(s, look, a, b, out=0.0) -> np.ndarray:
    """Points (across, up, metres out of the surface) of a slot -> x, y, z from its zero."""
    d = out_at(s, a, b) + out
    a, b, d = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float), d)
    return np.stack({"front": (d, a, b), "rear": (-d, a, b), "side": (a, d, b)}[look], -1)


def panel(v, look, name, mat, outline=None, holes=None, out=0.0, thick=.03, step=None) -> kit.Part:
    """A plate cut to an outline that follows the slot's surface: ``v`` asked for ``outline``, ``bow`` and ``lean`` (and ``holes``: they stay open)."""
    from . import kit as K
    outline = v.outline if outline is None else outline
    holes = [o for _i, o in v.holes] if holes is None and "holes" in v._got else holes or ()
    cs = K.cross(outline)
    for h in holes:
        cs = cs - K.cross(h)
    if not v.near:
        cs = cs.simplify(.035)
    M = K.prism(cs, K.TOP, out - thick, out)                          # (across, up, out)
    if len(v.bow) or len(v.lean):                                     # (a flat one needs no points between its corners)
        M = M.refine_to_length(step or v.pick(.08, .16, .60))
    me = M.to_mesh()
    P, T = np.asarray(me.vert_properties, float)[:, :3], np.asarray(me.tri_verts, int)
    if v.level == "light":
        T = T[(P[T][:, :, 2] > out - thick + 1e-6).any(1)]             # (nobody sees its back from there)
    V = on_surface(v, look, P[:, 0], P[:, 1], P[:, 2])
    if look == "side":                                                # (seen from the left x runs the other way)
        T = T[:, ::-1]
    elif look == "rear":
        T = T[:, ::-1]
    return K.part(name, mat, V, T, 40)


def _depths(s, P) -> tuple:
    """Points of the type -> (across, up) from the slot's zero, metres out of its surface."""
    P = np.asarray(P, float) - s.at
    k, d = {"front": (1, P[:, 0]), "rear": (1, -P[:, 0]), "side": (0, P[:, 1])}[s.look]
    Q = P[:, [k, 2]]
    return Q, d - out_at(s, Q[:, 0], Q[:, 1])


def _beyond(outline, Q) -> np.ndarray:
    """How far points (across, up) lie outside an outline; inside it is negative."""
    A = np.asarray(outline, float)
    B = np.roll(A, -1, 0)
    e, near, odd = B - A, np.full(len(Q), 1e9), np.zeros(len(Q), bool)
    for a, b, d in zip(A, B, e):
        t = np.clip((Q - a) @ d / max(float(d @ d), 1e-12), 0, 1)
        near = np.minimum(near, np.hypot(*(Q - a - t[:, None] * d).T))
        if a[1] != b[1]:
            odd ^= ((a[1] > Q[:, 1]) != (b[1] > Q[:, 1])) & (Q[:, 0] < a[0] + (Q[:, 1] - a[1]) * d[0] / d[1])
    return np.where(odd, -near, near)


def _filled(s, step=.03) -> np.ndarray:
    """Points all through the room of a slot."""
    (a0, a1), (b0, b1) = box(s)
    A, B, D = np.meshgrid(*(np.linspace(q0, q1, max(3, int((q1 - q0) / step) + 1)) for q0, q1 in ((a0, a1), (b0, b1), (-s.room[0], s.room[1]))))
    A, B, D = A.ravel(), B.ravel(), D.ravel()
    ok = _beyond(s.outline, np.stack([A, B], 1)) < 0
    return on_surface(s, s.look, A[ok], B[ok], D[ok]) + s.at


def shared(a, b, slack=.02) -> float:
    """Metres that the rooms of two slots reach into each other; 0 = they do not."""
    deep = 0.0
    for s, q in ((a, b), (b, a)):
        P = _filled(s)
        if len(P):
            Q, d = _depths(q, P)
            deep = max(deep, float(np.minimum(np.minimum(-_beyond(q.outline, Q), d + q.room[0]), q.room[1] - d).max()))
    return deep if deep > slack else 0.0


def corners(a0, b0, a1, b1) -> tuple:
    """A plain outline: from (across, up) to (across, up)."""
    return ((a0, b0), (a1, b0), (a1, b1), (a0, b1))


def about(at, points, look="front") -> tuple:
    """An outline given in the type's coordinates, from a slot's zero."""
    k = 0 if look == "side" else 1
    return tuple((round(float(a) - at[k], 3), round(float(b) - at[2], 3)) for a, b in points)


def arch(r0, r1, low, turn=180, back=None, n=14) -> tuple:
    """The outline of a wheel arch's edge about the wheel's middle: from r0 to r1, down to ``low``; ``turn`` degrees round from the front, then
    straight back to ``back``."""
    a = np.radians(np.linspace(0, turn, n))
    lines = [[(r, low), *zip(r * np.cos(a), r * np.sin(a)), (back, r * np.sin(a[-1])) if back is not None else (-r, low)] for r in (r1, r0)]
    return tuple((round(float(x), 3), round(float(z), 3)) for x, z in lines[0] + lines[1][::-1])


HALVES = {"": lambda c: True, "front": lambda c: c[0] > 0, "rear": lambda c: c[0] <= 0, "side": lambda c: abs(c[1]) > .5}


def _names(s) -> tuple:
    return tuple(n.partition("@") for n in s.drawn)


def owner(slots, p) -> str:
    """Whose slot a part of the type's drawing lies in; "" = none's. The longest name counts."""
    best, got = 0, ""
    for s in slots:
        for name, _at, half in _names(s):
            if len(name) > best and p.name.startswith(name) and (not half or HALVES[half](p.V.mean(0))):
                best, got = len(name), s.id
    return got


def present(t, sp) -> tuple:
    """The slots of a type with these choices of the vehicle, those that others are cut into first."""
    got = [s for s in t.slots if all(sp.get(n) is None or sp.get(n) in ok for n, ok in s.only.items())]
    there = {s.id for s in got}
    return tuple(sorted((s for s in got if not s.inside or s.inside in there), key=lambda s: bool(s.inside)))


def offered(p: Part, s: Slot) -> bool:
    """Is it in the list of this type? What does not fit only now is in it, with the reason."""
    return p.slot == s.id and set(p.fits) <= set(s.tags) and (bool(s.inside) or not misfit(p, s))


def misfit(p: Part, s, host="") -> str:
    """Why this part does not go into this opening, in a sentence; "" = it does. ``host`` = what the opening is cut into."""
    (a0, a1), (b0, b1) = box(s)
    where = f"the opening in {host}" if host else "its place"
    if p.forms and s.form not in p.forms:
        return f"{p.label}: made for another shape of opening than {'the one in ' + host if host else 'this one'}"
    for size, (lo, hi), word in ((a1 - a0, p.wide, "wide"), (b1 - b0, p.high, "high")):
        if not lo - 1e-6 <= size <= hi + 1e-6:
            return f"{p.label}: from {lo:.2f} to {hi:.2f} m {word}, {where} is {size:.2f} m"
    return ""


# --------------------------------------------------------------------------------------------- the choices
_KEPT_FIELDS: dict = {}


def fields(shelf, t, sp) -> tuple:
    """The choices the slots bring: one for each, and the chosen part's own (``bumper_colour``). No slots, or nothing to choose: none."""
    if not t.slots:
        return ()
    slots = present(t, sp)
    key = (id(shelf), t.id, tuple((s.id, sp.get(s.id) if isinstance(sp.get(s.id), str) else None) for s in slots))
    got = _KEPT_FIELDS.get(key)
    if got is None:
        out = []
        for s in slots:
            label, group = SLOTS[s.id]
            ok = [p for p in shelf.list("part") if offered(p, s)]
            opts = [Option(STANDARD, "Standard" if s.drawn or s.standard else "None", 10.0), *(Option(p.id, p.label, p.weight if not p.ages or set(p.ages) & set(s.tags) else 0.0) for p in ok if p.id != s.standard)]
            if s.bare and (s.drawn or s.standard):
                opts.append(Option(NONE, "None", 0.0))
            if len(opts) > 1:
                out.append(Field(s.id, s.label or label, tuple(opts), True, GROUPS[group]))
                m = next((p for p in ok if p.id == sp.get(s.id)), None)
                out += [replace(f, id=f"{s.id}_{f.id}", group=GROUPS[group]) for f in m.fields] if m else []
        if len(_KEPT_FIELDS) > 500:
            _KEPT_FIELDS.clear()
        got = _KEPT_FIELDS[key] = tuple(out)
    return got


def unlike(name, b) -> float:
    """What gives way in a slot goes back to the standard first."""
    return float(name in SLOTS and b != STANDARD)


def clear():
    _KEPT_FIELDS.clear()
    _WHOLE.clear()


# --------------------------------------------------------------------------------------------- what stands where on one vehicle
@dataclass
class Fit:
    """What stands in one slot of one vehicle. ``slot`` = the place as it is there (another bumper's opening), ``part`` None = the type's own, or nothing."""
    slot: Slot
    part: Optional[Part] = None
    v: Optional[Values] = None
    own: bool = True                    # the type's own drawing stands there
    chosen: bool = False


class Fits:
    """Every slot of one vehicle worked out. ``lay`` = its layout; what does not go together goes into ``lay.clashes``."""
    def __init__(self, lay, t, tv, shelf):
        self.t, self.tv, self.fits, self.held, self.shelf, self.of = t, tv, {}, {}, shelf, lay.sp["kind"]
        for s in present(t, lay.sp) if t.slots else ():
            self.fits[s.id] = self._one(lay, replace(s, **s.sized(tv)) if s.sized else s)
        self._taken(lay)
        self._lit(lay)
        for f in self.fits.values():                                  # the holes are known only when everything has its place
            if f.part and "holes" in f.part.asks:
                f.v = self._values(lay, f, self._holes(f.slot))

    def __iter__(self):
        return (f for f in self.fits.values() if f.part is not None)

    def _one(self, lay, s) -> Fit:
        host = self.fits.get(s.inside)
        said, closed = "", False
        if host is not None and host.part is not None:
            said = f"this {small(SLOTS[s.inside][0])}"
            op = host.part.opening(host.v)
            if s.id in op:
                o, closed = op[s.id], op[s.id] is None
                if o is not None:
                    s = replace(s, at=tuple(round(a + b, 4) for a, b in zip(host.slot.at, o.at)), outline=o.outline, form=o.form, bow=o.bow, lean=o.lean, room=o.room, standard=o.fill, drawn=(), on=host.slot.on, open=True)
        want = lay.one(s.id) or STANDARD
        name = small(s.label or SLOTS[s.id][0])
        if want == NONE:
            return Fit(s, own=False, chosen=True)
        if want != STANDARD:
            p = self.shelf.get("part", want)
            why = f"{p.label}: {said} has no opening for {name}" if closed else misfit(p, s, said)
            if not why:
                return self._fit(lay, s, p, True)
            lay.clash(why, s.id, *((s.inside,) if said else ()))
        if closed:
            return Fit(s, own=False)
        p = self.shelf.get("part", s.standard)
        return self._fit(lay, s, p, False) if p else Fit(s, own=bool(s.drawn))

    def _fit(self, lay, s, p, chosen) -> Fit:
        f = Fit(s, p, None, False, chosen)
        f.v = self._values(lay, f, ())
        return f

    def _values(self, lay, f, holes) -> Values:
        s, p = f.slot, f.part
        (a0, a1), (b0, b1) = box(s)
        own = lay.own(s.id, p) if f.chosen else {}
        return values(p, own, {**({"rear": self.tv._got["rear"]} if "rear" in self.tv._got else {}), **lay.facts(), "slot_wide": a1 - a0, "slot_high": b1 - b0, "outline": s.outline, "bow": s.bow, "lean": s.lean, "holes": holes})

    def _holes(self, s) -> tuple:
        """The openings in a part, from its own zero: of the slots cut into it, whatever stands there."""
        out, k = [], 0 if s.look == "side" else 1
        for f in self.fits.values():
            q = f.slot
            if q.inside == s.id and (f.own or f.part is not None):
                for sign in sides(q.pair):
                    o = [(round(sign * (a + q.at[k]) - s.at[k], 4), round(b + q.at[2] - s.at[2], 4)) for a, b in q.outline]
                    out.append((q.id, tuple(o if sign > 0 else o[::-1])))
        return tuple(out)

    def _taken(self, lay) -> None:
        """What a part takes beside its own slot: the type's own there goes, what was chosen there is refused."""
        for f in list(self):
            for n in f.part.takes:
                there = self.fits.get(n)
                if there is None:
                    self.held[n] = f.part
                elif there.chosen and there.part is not None:
                    lay.clash(f"{there.part.label}: that place is taken ({small(f.part.label)})", n, f.slot.id)
                elif not there.chosen:
                    self.fits[n] = Fit(there.slot, own=False)

    def _lit(self, lay) -> None:
        """No vehicle without the lamps the law asks for: who took them away and brings none (``gives``) is refused."""
        for i, f in self.fits.items():
            if i in MUST and not f.own and f.part is None:
                who = [g for g in self if i in g.part.takes or i in g.part.opening(g.v)]
                if not any(i in g.part.gives for g in who):
                    n = small(f.slot.label or SLOTS[i][0])
                    lay.clash(f"{who[0].part.label}: it has no {n}, and the law asks for them" if who else f"The law asks for {n}", *([g.slot.id for g in who] or [i]))

    # ---- what the rest of the vehicle hears from it
    def mounts(self) -> dict:
        out = {}
        for f in self:
            for n, m in f.part.mounts(f.v).items():
                out[n] = None if m is None else replace(m, at=tuple(round(a + b, 4) for a, b in zip(f.slot.at, m.at)))
        return out

    def seam(self, seam):
        """The type's seam as it is with these parts: longer, wider, higher, its mounts moved."""
        if not self.fits:
            return seam
        got = {**seam.mounts, **self.mounts()}
        more = {"mounts": {n: m for n, m in got.items() if m is not None}, "front": round(seam.front + max([0.0] + [f.part.ahead(f.v) for f in self if f.slot.look != "rear"]), 4),
                "width": round(seam.width + 2 * max([0.0] + [f.part.beside(f.v) for f in self]), 4)}
        return replace(seam, **more)

    def on_mounts(self) -> list:
        """The mounts a part has taken, as ``truck_space`` counts what stands on them: [(part, [(mount, across from, to, along from, to)])]."""
        return [(p, [(n, -99.0, 99.0, -99.0, 99.0)]) for n, p in self.held.items()]

    def behind(self) -> float:
        """Metres longer at the rear."""
        return max([0.0] + [f.part.ahead(f.v) for f in self if f.slot.look == "rear"])

    def top(self) -> float:
        """The highest point of the parts, in the type's coordinates; 0 = none of them counts."""
        return max([0.0] + [f.slot.at[2] + f.part.above(f.v) for f in self if f.part.above(f.v)])

    def gives(self) -> set:
        return {g for f in self for g in f.part.gives}

    def needs(self) -> list:
        return [(f.part, (f.slot.id,), None) for f in self]

    def tonnes(self) -> list:
        """[(tonnes more than the standard, x)]"""
        return [(f.part.tonnes(f.v), f.slot.at[0]) for f in self]

    def couplings(self) -> dict:
        return {n: tuple(round(a + b, 4) for a, b in zip(f.slot.at, at)) for f in self for n, at in f.part.couplings(f.v).items()}

    # ---- the shapes
    def pieces(self, whole: Piece) -> list:
        """The type's piece as the core, its slices and the parts; as it was when every slot is the type's own."""
        out, gone = [], self._drawn_away()
        if not gone:
            out.append(whole)
        else:
            out.append(_cut(whole, ""))
            out += [_cut(whole, s.id) for s in self.t.slots if s.drawn and s.id not in gone]
        for f in self:
            out += self._put(f, whole)
        return out

    def _drawn_away(self) -> set:
        """The slots whose own drawing is not wanted: (an opening of another bumper's has no ``drawn`` any more)."""
        own = {s.id for s in self.t.slots if s.drawn}
        return {i for i, f in self.fits.items() if i in own and not f.own}

    def _put(self, f, whole) -> list:
        s, out = f.slot, []
        for k, (place, side) in enumerate((q, side) for q in (Also(s.at), *s.also) for side in sides(s.pair if q.pair is None else q.pair)):
            x, y, z = place.at[0], side * place.at[1], place.at[2]
            at = (x, y, round(z + whole.at[2], 4))
            node, chain = hinges(self.t, self.tv, place.on or s.on, side)
            if node == "body":
                out.append(Piece(f.part, f.v, at, (1, side), kind="part", node=cab_move.of_slot(self.t, place.on or s.on, s.drawn), prefix=f"{s.id}{k or ''}.", shelf=self.of))
                continue
            share = stands(self.t, self.tv)
            doors = tuple((n, tuple(round(a - b, 5) for a, b in zip(d.pivot, (x, y, z))), d.how, plain_number(d.far), d.on, float(share.get(n, 0.0))) for n, d in chain)
            m = replace(f.part, id=f"{f.part.id}-{node}", make=_hung, **{k: _hung for k in ("light", "distant") if getattr(f.part, k, None)})
            out.append(Piece(m, Values(m, {**f.v._got, "_part": f"{self.of}.{f.part.id}", "_doors": doors, "_right": side < 0}), at, kind="part", shelf=self.of))
            _HUNG[f"{self.of}.{f.part.id}.{f.part.version}"] = f.part
        return out


# --------------------------------------------------------------------------------------------- on a door, on a cab that tilts
_HUNG: dict = {}                                        # the parts that hang on something that moves, by id and version


def right(node: str) -> str:
    """The node on the other side: door_fl -> door_fr."""
    return node[:-1] + "r" if node[-2:] in ("fl", "rl") else node


def sides(pair) -> tuple:
    return (-1,) if pair == "right" else (1, -1) if pair else (1,)


def hinged(t, v) -> dict:
    """The hinges of a type; they may move with its length."""
    return t.hinges(v) if callable(t.hinges) else t.hinges


def hinges(t, v, on, side) -> tuple:
    """(what a part in a slot moves with, [(node, Door), what that sits on, …])."""
    node = on if side > 0 else right(on)
    own = hinged(t, v)
    have = {**own}
    for n, d in own.items():
        if right(n) != n:                                             # the right door is the left one mirrored
            have.setdefault(right(n), Door((d.pivot[0], -d.pivot[1], d.pivot[2]), d.how, -d.far if d.how == "z" else d.far, d.on))
    if node not in have:
        return "body", []
    chain, n = [], node
    while n in have and len(chain) < 4:
        chain.append((n, have[n]))
        n = have[n].on
    return node, chain


def stands(t, v) -> dict:
    """{node: 0 … 1}: what stands open on this one."""
    if t.stands is not None:
        return t.stands(v)
    doors = v._got.get("doors", "closed")
    return {n: 1.0 for n, when in OPENS.items() if doors in when}


def _hung(v) -> kit.Model:
    """A part on a door: drawn about its slot's zero, on the right mirrored, its node the door's, open as the door is."""
    p = _HUNG[f"{v._part}.{v._module.version}"]
    make = v.level in ("light", "distant") and getattr(p, v.level, None) or p.make
    m = make(Values(p, {k: q for k, q in v._got.items() if k not in ("_part", "_doors", "_right")}, v.level, v.split))
    if v._right:
        m = placed(m, Piece(p, v, (0.0, 0.0, 0.0), (1, -1)))
    node = v._doors[0][0]
    doors = {n: Door(tuple(at), how, far, on) for n, at, how, far, on, _s in v._doors}
    parts = [q.moved(node=node) if q.node == "body" else q for q in m.parts]
    lamps = m.lamps
    share = {n: s for n, *_x, s in v._doors if s}
    if share and not v.split:
        from .parts import opened
        parts = opened(parts, doors, share)
        spot = [kit.Part("p", "body", np.array([q.at, np.add(q.at, q.aim)]), np.zeros((0, 3), int), np.zeros((2, 3)), node) for q in lamps]
        lamps = [replace(q, at=tuple(w.V[0].tolist()), aim=tuple((w.V[1] - w.V[0]).tolist())) for q, w in zip(lamps, opened(spot, doors, share))]
    return replace(m, parts=parts, lamps=lamps, doors={**m.doors, **doors})


# --------------------------------------------------------------------------------------------- the type's drawing, cut into its slots
_WHOLE: OrderedDict = OrderedDict()                     # the last drawings: a cab takes seconds, its slices nothing
KEEP = 8


def _whole(t, v, level) -> kit.Model:
    """The type as it is shown alone at this level, thinned to its limit."""
    key = (id(t.make), t.id, t.version, v.key(), level, v.split)
    got = _WHOLE.get(key)
    if got is None:
        from . import bake
        m = model_of(Piece(t, v, (0.0, 0.0, 0.0), kind="cab"), level, v.split, sys.modules[type(t).__module__].BUDGET)
        got = (t.make, replace(m, lamps=bake.clear_of_nose(m) if m.parts else m.lamps))       # (``t.make`` is kept: its number stays its own)
        while len(_WHOLE) >= KEEP:
            _WHOLE.popitem(last=False)
        _WHOLE[key] = got
    _WHOLE.move_to_end(key)
    return got[1]


def _cut(whole: Piece, slot: str) -> Piece:
    """The piece of the type's own parts in a slot, or ("") in none."""
    t = whole.module

    def make(v):
        m = _whole(t, Values(t, v._got, v.level, v.split), v.level)
        mine = [owner(t.slots, p) for p in m.parts]
        lit = {}
        for p, i in zip(m.parts, mine):
            if p.lamp:
                lit.setdefault(p.lamp.rpartition(":")[0], i)
        parts = [p for p, i in zip(m.parts, mine) if i == slot]
        lamps = [q for q in m.lamps if lit.get(q.name, "") == slot]
        if not slot:
            return replace(m, parts=parts, lamps=lamps, seen=m.parts)
        nodes = {p.node for p in parts}
        return kit.Model(parts, None, lamps, doors={n: d for n, d in m.doors.items() if n in nodes or any(m.doors[k].on == n for k in nodes if k in m.doors)}, made=m.made)
    # 0885a: the levels after ``near`` are thinned from it. The whole type is thinned, then cut: slices thinned one by one would not meet
    mod = replace(t, id=f"{t.id}-{slot or 'core'}", make=make, **{k: make for k in ("light", "distant") if hasattr(t, k)})
    return replace(whole, module=mod, v=Values(mod, whole.v._got))


# --------------------------------------------------------------------------------------------- for whoever writes a type or a part: is it right?
def measured(parts, look="front", n=9) -> dict:
    """``at``, ``outline``, ``bow`` and ``lean`` of parts as they are drawn, to start a ``Slot`` from. Of a pair: give it the left one's parts."""
    P = np.concatenate([p.V for p in parts])
    sign, d, a = {"front": (1, 0, 1), "rear": (-1, 0, 1), "side": (1, 1, 0)}[look]
    out, A, B = sign * P[:, d], P[:, a], P[:, 2]
    if A.min() < 0 < A.max() and look != "side":
        A, mid = np.concatenate([A, -A]), 0.0
        out, B = np.tile(out, 2), np.tile(B, 2)
    else:
        mid = round(float((A.min() + A.max()) / 2), 3)
    z, far = round(float((B.min() + B.max()) / 2), 3), float(out.max())

    def line(Q, m):
        e = np.linspace(Q.min(), Q.max(), n)
        w = (e[1] - e[0]) * .75
        return tuple((round(float(q - m), 3), round(float(out[np.abs(Q - q) <= w].max() - far), 3)) for q in e if (np.abs(Q - q) <= w).any())
    at = [0.0, 0.0, z]
    at[d], at[a] = round(sign * far, 3), mid
    (a0, a1), (b0, b1) = ((round(float(Q.min() - m), 3), round(float(Q.max() - m), 3)) for Q, m in ((A, mid), (B, z)))
    return {"at": tuple(at), "outline": ((a0, b0), (a1, b0), (a1, b1), (a0, b1)), "bow": line(A, mid), "lean": line(B, z)}


def _tree(parts):
    from mathutils.bvhtree import BVHTree
    V, T, m = [], [], 0
    for p in parts:
        V.append(p.V), T.append(p.T + m)
        m += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def _hit(tree, look, Q) -> np.ndarray:
    """How far out the first thing stands that is met from outside at points (across, up); nan = nothing."""
    out = []
    for a, b in Q:
        start, way = {"front": ((9, a, b), (-1, 0, 0)), "rear": ((-19, a, b), (1, 0, 0)), "side": ((a, 9, b), (0, -1, 0))}[look]
        hit = tree.ray_cast(start, way, 30)[0]
        out.append(np.nan if hit is None else {"front": hit[0], "rear": -hit[0], "side": hit[1]}[look])
    return np.array(out, float)


def surface(parts, look, a0, b0, a1, b1, n=7) -> dict:
    """The same of a place on closed bodywork: ``parts`` = the type without what stands there; from (across, up) to (across, up) in its coordinates."""
    A, B = np.linspace(a0, a1, n), np.linspace(b0, b1, n)
    D = _hit(_tree(parts), look, [(a, b) for a in A for b in B]).reshape(n, n)
    far = float(np.nanmax(D))
    am, bm = round((a0 + a1) / 2, 3), round((b0 + b1) / 2, 3)
    at = {"front": (round(far, 3), am, bm), "rear": (round(-far, 3), am, bm), "side": (am, round(far, 3), bm)}[look]
    lines = [tuple((round(float(q - c), 3), round(float(w - np.nanmax(M)), 3)) for q, w in zip(Q, M) if w == w) for Q, c, M in ((A, am, np.nanmedian(D, 1)), (B, bm, np.nanmedian(D, 0)))]
    return {"at": at, "outline": corners(round(a0 - am, 3), round(b0 - bm, 3), round(a1 - am, 3), round(b1 - bm, 3)), "bow": lines[0], "lean": lines[1], "depth": float(np.nanmax(D) - np.nanmin(D))}


def check_type(t, v, parts=()) -> list:
    """What is wrong with a type's slots, each a sentence; [] = nothing. ``v`` = its values as a layout gives them."""
    out, slots = [], [replace(s, **s.sized(v)) if s.sized else s for s in present(t, v._got)]
    if not slots:
        return out
    ids = [s.id for s in slots]
    out += [f"'{i}' is no slot: one of {', '.join(SLOTS)}" for i in ids if i not in SLOTS] + [f"two slots '{i}'" for i in {i for i in ids if ids.count(i) > 1}]
    out += [f"{s.id}: is cut into '{s.inside}', which this type has not" for s in slots if s.inside and s.inside not in ids]
    out += [f"{s.id}: its standard '{s.standard}' is no part" for s in slots if s.standard and s.standard not in {p.id for p in parts}]
    out += [f"{s.id}: hangs on '{n}', the type has no such hinge" for s in slots for n in (s.on, *(q.on for q in s.also)) if n not in ("", "cab", "frame", *hinged(t, v))]
    out += [f"{s.id}: the law asks for lamps there, it cannot be left away" for s in slots if s.id in MUST and s.bare]
    m = _whole(t, v, "near")
    names = {s.id: [p for p in m.parts if owner(t.slots, p) == s.id] for s in slots}
    for s in slots:
        for name, at, half in _names(s):
            if not any(p.name.startswith(name) for p in names[s.id]):
                out.append(f"{s.id}: the type draws no part whose name begins with {name}{at}{half}")
        P = np.concatenate([p.V for p in names[s.id]] or [np.zeros((0, 3))])
        Q, d = _depths(s, P * [1, -1, 1] if s.pair == "right" else P)
        d = d[_beyond(s.outline, Q) < 0]
        if len(P) and (not len(d) or not -.012 <= d.max() <= s.room[1] + .02):
            out.append(f"{s.id}: its own drawing " + ("does not lie in its outline" if not len(d) else f"comes to {d.max():.3f} m out of its surface: at, bow or lean is wrong"))
        if s.id in MUST and s.drawn:
            lit = {p.lamp.rpartition(":")[0] for p in names[s.id]}
            out += [f"{s.id}: its own drawing has no {k} lamp" for k in s.must or MUST[s.id] if not any(q.kind == k and q.name in lit for q in m.lamps)]
    core = [p for p in m.parts if not owner(t.slots, p)]
    trees = {}
    for s in slots:
        if s.open:
            continue
        right = s.pair == "right"
        tree = trees[right] = trees.get(right) or _tree([p.mirrored() for p in core] if right else core)
        (a0, a1), (b0, b1) = box(s)
        Q = np.array([(a, b) for a in np.linspace(a0, a1, 11) for b in np.linspace(b0, b1, 11)])
        Q = Q[_beyond(s.outline, Q) < -.002]
        k = 0 if s.look == "side" else 1
        d = _hit(tree, s.look, Q + [s.at[k], s.at[2]]) - (s.at[1 - k] * (-1 if s.look == "rear" else 1) + out_at(s, Q[:, 0], Q[:, 1]))
        d = d[np.abs(d) < s.room[0] + .15]
        if not len(d) or abs(np.median(d)) > .02:
            out.append(f"{s.id}: the bodywork there lies " + (f"{np.median(d):.3f} m further out than the slot says" if len(d) else "nowhere near the slot"))
    where = {}
    for p in m.parts:
        if p.lamp:
            where.setdefault(p.lamp.rpartition(":")[0], set()).add(owner(t.slots, p))
    out += [f"lamp '{n}' lies in {' and in '.join(repr(i or 'no slot') for i in sorted(w))}: all its parts belong in one" for n, w in where.items() if len(w) > 1]
    if v.split:
        out += [f"{n}: its hinge stands at {tuple(round(c, 3) for c in d.pivot)} here and at {tuple(round(c, 3) for c in m.doors[n].pivot)} in the drawing" for n, d in hinged(t, v).items()
                if n in m.doors and not np.allclose(d.pivot, m.doors[n].pivot, atol=.002)]
    for i, a in enumerate(slots):
        for b in slots[i + 1:]:
            if a.inside != b.id and b.inside != a.id and (deep := shared(a, b)):
                out.append(f"{a.id} and {b.id} reach {deep:.2f} m into each other: two parts could stand in one place")
    return out


def check_part(p: Part, s: Slot, v: Values, limit: dict, seam=None, rear=None) -> list:
    """What is wrong with a part in this slot, each a sentence; [] = nothing. ``seam``, ``rear`` = the type's own, to see that it says how far it stands out."""
    from . import looks
    from .. import lamps as L
    out, near = [], None
    for level in ("near", "light"):
        m = model_of(Piece(p, v, (0.0, 0.0, 0.0), kind="part"), level, False, limit)
        near = near or m
        n, most = kit.triangles(m.parts), limit["part"][1 if level == "near" else 2]
        if n > most:
            out.append(f"{n} triangles at {level}, at most {most}")
        out += [f"no material '{q.mat}'" for q in m.parts if q.mat not in looks.KEYS]
    out += L.check(near.lamps)
    for i in {s.id, *(set(p.takes) & set(p.gives))} & set(MUST):
        out += [f"brings no {k} lamp" for k in (s.must if i == s.id and s.must else MUST[i]) if not any(q.kind == k for q in near.lamps)]
    if not near.parts:
        return [*out, "draws nothing"]
    P = np.concatenate([q.V for q in near.parts]) + s.at
    back = (s.at[0] - P[:, 0]) * (-1 if s.look == "rear" else 1)
    if s.corner and back.max() > s.corner[1] + .02:
        out.append(f"goes {back.max() - s.corner[1]:.2f} m too far round the corner")
    Q, d = _depths(s, P[back < s.corner[0]] if s.corner else P)
    for e, where in ((_beyond(s.outline, Q).max(), "past its outline"), (-d.min() - s.room[0], "behind its room"), (d.max() - s.room[1], "out of its room")):
        if e > .02:
            out.append(f"stands {e:.2f} m {where}")
    if seam is not None:
        for e, word in ((P[:, 0].max() - seam.front - p.ahead(v), "ahead") if s.look != "rear" else (rear - P[:, 0].min() - p.ahead(v) if rear is not None else 0.0, "ahead"),
                        (np.abs(P[:, 1]).max() - seam.width / 2 - p.beside(v) if s.id not in ("mirrors", "handles") else 0.0, "beside"), (P[:, 2].max() - seam.roof - max(0.0, s.at[2] + p.above(v) - seam.roof) if hasattr(seam, "roof") else 0.0, "above")):
            if e > .03:
                out.append(f"stands {e:.2f} m further out than '{word}' says")
    if s.open:
        out += _uncovered(p, s, near, v)
    return out


def _uncovered(p, s, m, v) -> list:
    """Is any of the outline left open, seen from outside? The holes for other slots may be."""
    from manifold3d import CrossSection, FillRule
    a = 0 if s.look == "side" else 1
    T = np.concatenate([q.V[q.T] for q in m.parts])[:, :, [a, 2]]
    e, g = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    area = e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]
    T = np.where(area[:, None, None] < 0, T[:, ::-1], T)[np.abs(area) > 1e-7]
    seen = CrossSection([t for t in T], FillRule.Positive).offset(.004)
    want = kit.cross(s.outline).offset(-.012)
    for _i, o in v._got.get("holes", ()) or ():
        want = want - kit.cross(o).offset(.01)
    left = want - seen
    return [f"leaves {left.area() * 1e4:.0f} cm2 of its opening uncovered"] if left.area() > 4e-3 else []


