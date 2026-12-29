"""Doors, windows, hatches … set freely on the walls of a body (task 0893a; no Blender, knows no trucks).

A **wall** (``Wall``) is a flat side: how long, how high, and where nothing can stand (``Keep``, each with its reason in a sentence). A **sort**
(``Sort``) is what can stand on one. What stands there is a list as ``spec.Several`` holds it: ``[["door", {"wall": "right", "at": 2.4}], …]``;
every number that is not said is worked out. ``Board`` = walls and list together: what fits, the free stretches, add, move, take out, spread,
the same on the other side – each gives a **new list** to hand to ``change``, or a ``ValueError`` with a sentence.

Coordinates of a wall, metres: ``at`` = from its front end to the thing's front edge (rear and front wall: from the vehicle's left edge);
``up`` = from the loading floor to its lower edge (roof: from the left edge). For a page: ``Board.outline``, ``pluses``, ``hit``, ``Drag``; ``Wall.flip``
= drawn as one sees it from outside, its front end is on the right. How to use it: ``tasks/0893/PLACES-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Optional

from .modular import small
from .spec import Field, Number, Option, Several, entry

SNAP = .05
SILL = .03                              # an opening at 0 stands this much above the floor
WALLS = (("left", "On the left"), ("right", "On the right"), ("rear", "At the rear"), ("front", "At the front"), ("roof", "On the roof"))
WHERE = {"left": "on the left", "right": "on the right", "rear": "at the rear", "front": "at the front", "roof": "on the roof"}
OTHER = {"left": "right", "right": "left"}
FAR, NEAR = 168.0, 90.0                 # degrees a leaf opens: back against the wall; when something is there: straight out


@dataclass(frozen=True)
class Sort:
    """What can stand on a wall. ``wide``, ``high``, ``up`` = (least, most, usual). ``want`` = where it likes to stand: 0 the front end … 1 the other."""
    id: str
    label: str
    walls: tuple
    wide: tuple
    high: tuple
    up: tuple = (0.0, 2.6, 0.0)
    hinge: tuple = ()                   # ((id, label), …): which edge it turns about, which way it slides; the first = usual
    opens: str = ""                     # what "open" is called; "" = it does not open
    edge: float = .06                   # its frame round the opening
    want: float = .06
    hole: bool = True                   # the wall is cut
    layer: str = "wall"                 # "under" = below the floor, beside the frame
    fixed: tuple = ()                   # sizes the user does not set
    about: str = ""

    def fields(self) -> tuple:
        names = dict(WALLS)
        out = [Field("wall", "Wall", tuple(Option(w, names[w]) for w in self.walls)), Number("at", "From the front", 0.0, 14.0, SNAP)]
        for n, label in (("wide", "Width"), ("high", "Height"), ("up", "Above the floor")):
            if n not in self.fixed:
                lo, hi, _u = getattr(self, n)
                out.append(Number(n, label, lo, hi, SNAP))
        if self.hinge:
            out.append(Field("hinge", {"sliding": "Slides to", "window": "Pane"}.get(self.id, "Hinges"), tuple(Option(*h) for h in self.hinge)))
        if self.opens:
            out.append(Number("open", self.opens, 0, 100, 5, "%"))
        if self.id in ("door", "double", "sliding"):
            out.append(Field("step", "Step", (Option("auto", "Where it fits"), Option("none", "None"))))
        return tuple(out)


SIDES, UPRIGHT = ("right", "left"), ("right", "left", "rear", "front")
FORE = (("rear", "At its rear edge"), ("front", "At its front edge"))
SORTS = (
    Sort("door", "Hinged door", ("right", "left", "rear"), (.50, 1.30, .95), (1.00, 2.70, 1.99), (0.0, 1.5, 0.0), FORE, "Open", about="for people"),
    Sort("double", "Double door", ("right", "left", "rear"), (1.00, 2.60, 1.80), (1.00, 2.70, 1.99), (0.0, 1.5, 0.0), (), "Open", want=.5, about="two leaves"),
    Sort("sliding", "Sliding door", ("right", "left"), (.70, 2.40, 1.20), (1.00, 2.70, 1.99), (0.0, 1.5, 0.0), (("rear", "The rear"), ("front", "The front")), "Open", edge=.07, want=.12, about="runs along the wall outside"),
    Sort("shutter", "Roller shutter", ("right", "left", "rear"), (.50, 2.50, 1.50), (.40, 2.50, 1.99), (0.0, 1.8, 0.0), (), "Open", want=.5, about="rolls up inside"),
    Sort("hatch", "Hatch", ("right", "left", "rear", "front", "roof"), (.25, 1.50, .70), (.25, 1.20, .50), (0.0, 2.6, .10), (("top", "At its top"), ("bottom", "At its bottom"), *FORE), "Open", want=.5, about="a small flap"),
    Sort("flap", "Flap that swings up", ("right", "left", "rear"), (.80, 5.00, 2.40), (.40, 1.80, 1.00), (0.0, 2.0, .95), (("top", "At its top"), ("bottom", "At its bottom")), "Open", want=.5, about="held by gas struts"),
    Sort("window", "Window", ("right", "left", "rear", "front", "roof"), (.30, 1.50, .90), (.25, 1.00, .50), (0.0, 2.6, 1.15), (("top", "Tilts out at the bottom"), ("fixed", "Does not open")), "Open", edge=.045, want=.5),
    Sort("vent", "Vent", ("right", "left", "rear", "front", "roof"), (.10, .90, .35), (.10, .60, .20), (0.0, 2.6, 1.75), edge=.03, want=.85),
    Sort("lamp", "Work lamp", ("right", "left", "rear", "front"), (.10, .60, .20), (.06, .15, .10), (0.0, 2.9, 1.95), edge=.02, want=.5, hole=False),
    Sort("ladder", "Ladder in the wall", ("rear", "right", "left"), (.30, .50, .40), (.80, 3.00, 9.0), (0.0, 1.5, 0.0), edge=.04, want=.98, about="lies flush, up to the roof"),
    Sort("awning", "Awning", ("right", "left"), (1.90, 5.00, 3.00), (.12, .12, .12), (0.0, 2.9, 9.0), (), "Out", edge=.01, want=.5, fixed=("high", "up"), about="its case lies in the wall, under the roof"),
    Sort("step", "Fold-out step", ("right", "left"), (.40, 1.60, .70), (.10, .10, .10), (0.0, 0.0, 0.0), (), "Out", edge=.02, want=.06, hole=False, layer="under", fixed=("high", "up")),
)
_BY = {s.id: s for s in SORTS}
sort_of = _BY.get
ROOF_UP = {"hatch": (.60, .60), "window": (.90, .60), "vent": (.35, .35)}                 # usual sizes on the roof, along and across


MOST = 16
TOO_MANY = f"At most {MOST} things can be set in the walls of a body"


def field_(label="Doors and windows", sorts=None, i="places", most=MOST) -> Several:
    """The choice a body has for it (``body_places`` on a truck). What is said together stays together."""
    return Several(i, label, tuple(Option(s.id, s.label, 1.0, s.fields()) for s in SORTS if sorts is None or s.id in sorts), most=most, whole=True)


# --------------------------------------------------------------------------------------------- walls
@dataclass(frozen=True)
class Keep:
    """Where nothing can stand, and why (a sentence without its end: "the cooling unit hangs there")."""
    a: float
    e: float
    lo: float
    hi: float
    why: str


@dataclass(frozen=True)
class Wall:
    id: str
    long: float
    high: float                         # for openings: up to here above the floor (roof: across)
    kept: tuple = ()
    closed: str = ""                    # nothing can be set here, and why (a sentence)
    ends: tuple = (.16, .16)            # the corner posts
    flip: bool = False
    sorts: Optional[tuple] = None       # only these; None = all that go on such a wall
    under: tuple = ()                   # under the floor beside the frame: ((from, to, all the way down?), …) without a wheel
    nots: tuple = ()                    # ((a sort, why it cannot be here: a sentence), …)
    unders: str = "There is no room under the floor there: a wheel stands in the way"

    @property
    def span(self) -> tuple:
        """(from, to, lowest, highest) for a thing with its frame."""
        return self.ends[0], self.long - self.ends[1], -.06, self.high + .06


@dataclass
class Item:
    """A thing in its place, every number worked out."""
    number: int
    sort: str
    wall: str
    at: float
    up: float
    wide: float
    high: float
    hinge: str = ""
    open: float = 0.0                   # share, 0 … 1
    step: tuple = ()                    # ("deep" | "slim", from, to): its step under the floor
    swing: float = FAR
    flat: bool = True                   # a sliding leaf, a leaf: room beside it

    @property
    def label(self) -> str:
        return _BY[self.sort].label

    @property
    def end(self) -> float:
        return round(self.at + self.wide, 4)

    @property
    def top(self) -> float:
        return round(self.up + self.high, 4)

    def room(self) -> tuple:
        """What it takes of the wall: (from, to, lowest, highest) with its frame, handles, and the way of a sliding leaf."""
        return room(_BY[self.sort], self.at, self.up, self.wide, self.high, self.hinge)

    def data(self) -> dict:
        """As plain numbers: what a body's shape is drawn from."""
        return {"sort": self.sort, "wall": self.wall, "at": round(self.at, 3), "up": round(self.up, 3), "wide": round(self.wide, 3), "high": round(self.high, 3), "hinge": self.hinge,
                "open": round(self.open, 3), "step": list(self.step), "swing": self.swing}


def item_of(d: dict, k: int = 0) -> Item:
    return Item(k, d["sort"], d["wall"], d["at"], d["up"], d["wide"], d["high"], d.get("hinge", ""), d.get("open", 0.0), tuple(d.get("step", ())), d.get("swing", FAR))


def leaves(it: Item) -> list:
    """Where its leaf lies along the wall when it is all the way open: [(from, to)]; none for what tilts, slides or rolls."""
    n, out = it.wide / 2 if it.sort == "double" else it.wide, []
    if it.sort == "double" or it.sort in ("door", "hatch") and it.hinge == "rear":
        out.append((it.end, it.end + n + .12))
    if it.sort == "double" or it.sort in ("door", "hatch") and it.hinge == "front":
        out.append((it.at - n - .12, it.at))
    return out


def amiss(i: str, own: dict, walls: bool = False) -> str:
    """What is wrong with one thing's own numbers, as a sentence; "" = nothing. ``walls``: also whether it goes on that wall at all."""
    s = _BY.get(i)
    if s is None:
        return f"'{str(i)[:40]}' is no door, window or other thing for a wall"
    f = {q.id: q for q in s.fields()}
    for n, x in own.items():
        q = f.get(n)
        if q is None:
            return f"{s.label}: it has no choice '{str(n)[:40]}'"
        if n == "wall" and isinstance(x, str) and x in WHERE:
            if walls and not q.takes(x):
                return f"{_a(s.label).capitalize()} does not go {WHERE[x]}"
        elif not q.takes(x):
            return f"{s.label}: {small(q.label)} from {q.lo:g} to {q.hi:g} {q.unit}".rstrip() if q.sort == "number" else f"{s.label}: there is no choice '{str(x)[:40]}' for its {small(q.label)}"
    return ""


def wrong(v, f) -> str:
    """Why this list cannot be the choice ``f`` (``field_``)."""
    if not isinstance(v, (list, tuple)):
        return f"{f.label}: this is no list of things"
    for e in v:
        got = entry(e)
        if got is None:
            return f"{f.label}: '{str(e)[:40]}' is no thing for a wall"
        why = amiss(*got, walls=True)
        if why:
            return why
        if got[0] not in f.ids():
            return f"{_BY[got[0]].label}: not on this body"
    return TOO_MANY


def number(*xs) -> None:
    """Refuses what is no number."""
    if any(x is not None and (not isinstance(x, (int, float)) or not math.isfinite(x)) for x in xs):
        raise ValueError("A place or a size has to be a number")


def margins(s: Sort, wide: float, hinge: str) -> tuple:
    """Beyond the opening: (before, behind, below, above)."""
    a = e = lo = hi = s.edge
    if s.id == "door":                                                      # the grab handle beside the free edge
        a, e = (.11, .075) if hinge != "front" else (.075, .11)
    elif s.id == "sliding":
        a, e = (a, e + wide + .04) if hinge != "front" else (a + wide + .04, e)
        lo = .06
    elif s.id == "double":
        a = e = .075
    if s.id in ("door", "double", "shutter", "ladder", "flap", "hatch"):
        lo = .05
    return a, e, lo, hi


def room(s: Sort, at, up, wide, high, hinge="") -> tuple:
    a, e, lo, hi = margins(s, wide, hinge)
    return at - a, at + wide + e, up - lo, up + high + hi


def m2(x: float) -> str:
    return f"{x:.2f} m"


def named(it: Item) -> str:
    """"Hinged door on the right at 2.40 m"."""
    return f"{it.label} {WHERE[it.wall]} at {m2(it.at)}"


def _a(word: str) -> str:
    w = word[:1].lower() + word[1:]
    return ("an " if w[:1] in "aeio" else "a ") + w


def snapped(x: float) -> float:
    return round(round(x / SNAP) * SNAP, 4)


EPS = 1e-4


def _holes(lo, hi, blocks) -> list:
    """What is left of lo … hi without the open intervals ``blocks``."""
    out, at = [], lo
    for a, e in sorted(blocks):
        if e <= at + EPS:
            continue
        if a > at - EPS:
            out.append((at, min(a, hi)))
        at = max(at, e)
        if at > hi + EPS:
            break
    if at <= hi + EPS:
        out.append((at, hi))
    return [(a, max(a, e)) for a, e in out if e >= a - EPS and a <= hi + EPS]


def _nearest(want: float, spans: list) -> Optional[float]:
    """The free place nearest to ``want``, on the 5 cm grid when there is one in that stretch."""
    if any(a - EPS <= want <= e + EPS for a, e in spans):
        return round(want, 4)
    best = None
    for a, e in spans:
        x = min(max(want, a), e)
        g = snapped(x)
        if g < a - EPS:
            g = round(math.ceil(a / SNAP - 1e-6) * SNAP, 4)
        if g > e + EPS:
            g = round(math.floor(e / SNAP + 1e-6) * SNAP, 4)
        if not a - EPS <= g <= e + EPS:
            g = round((a + e) / 2, 3)                                       # (a stretch between two marks of the grid)
        if best is None or abs(g - want) < abs(best - want) - 1e-9:
            best = g
    return best


# --------------------------------------------------------------------------------------------- what stands on them
class Board:
    """The walls of one body and what stands on them. ``got`` = the list as chosen; ``items`` = every thing in its place, ``faults`` = {number: sentence}
    for those that cannot be."""
    def __init__(self, walls: dict, got=(), name: str = "body_places"):
        self.walls, self.name = walls, name
        self.got = [list(entry(e)) for e in got or ()]
        self.items, self.faults = [], {}
        order = sorted(range(len(self.got)), key=lambda k: self.got[k][1].get("at") is None)          # what has a place first
        for k in order:
            it, why = self._place(k, *self.got[k])
            if why:
                self.faults[k] = why
            elif it is not None:
                self.items.append(it)
        self.items.sort(key=lambda i: i.number)
        flat = []
        for it in self.items:
            it.step = self._step(it, self.walls[it.wall], self.got[it.number][1])      # (now that every one has its place)
            self._beside(it, flat)

    # ------------------------------------------------------------------ working out
    def _sizes(self, s: Sort, w: Wall, own: dict) -> tuple:
        """(wide, high, up): what was said, else the usual as far as the wall has room."""
        roof = w.id == "roof"
        a, e, lo, hi = w.span
        usual = ROOF_UP.get(s.id, (s.wide[2], s.high[2])) if roof else (s.wide[2], s.high[2])
        wide, high, up = own.get("wide"), own.get("high"), own.get("up")
        if "high" in s.fixed:
            high = s.high[2]
        if "up" in s.fixed:
            up = None
        if wide is None:
            wide = min(usual[0], max(s.wide[0], math.floor((e - a - 2 * s.edge) / SNAP) * SNAP))
        if s.layer == "under":
            return wide, high, -.10
        if roof:
            high = usual[1] if high is None else high
            return wide, high, up if up is not None else round((w.high - high) / 2, 3)
        if high is None:
            most = w.high - (up or 0.0)
            high = max(s.high[0], min(usual[1], round(most, 4)))
        if up is None:
            up = max(0.0, min(s.up[2], round(w.high - high, 4)))
            if s.id == "awning":
                up = round(w.high + .05 - high, 4)
        return wide, high, up

    def _others(self, wall: str, layer: str, but: int = -1) -> list:
        return [i for i in self.items if i.wall == wall and i.number != but and _BY[i.sort].layer == layer]

    def _blocks(self, s: Sort, w: Wall, wide, high, up, hinge, others) -> list:
        """Where its front edge cannot be, at this height: open intervals."""
        a, e, lo, hi = margins(s, wide, hinge)
        z0, z1 = up - lo, up + high + hi
        out = []
        for q in others:
            qa, qe, q0, q1 = q.room()
            if q0 < z1 - EPS and z0 < q1 - EPS:
                out.append((qa - wide - e, qe + a))
        for k in w.kept:
            if k.lo < z1 - EPS and z0 < k.hi - EPS:
                out.append((k.a - wide - e, k.e + a))
        return out

    def _under(self, s: Sort, w: Wall, wide, others) -> list:
        """The same for what hangs under the floor: the free places as closed intervals."""
        got = [(a + .02, e - .02 - wide) for a, e, _d in w.under if e - a - .04 >= wide - EPS]
        blocks = [(q.at - wide - .04, q.end + .04) for q in others]
        return [h for a, e in got for h in _holes(max(a, w.ends[0]), min(e, w.long - w.ends[1] - wide), blocks) if h[1] >= h[0]]

    def _free_at(self, s, w, wide, high, up, hinge, others) -> list:
        """Closed intervals its front edge can be in."""
        if s.layer == "under":
            return self._under(s, w, wide, others)
        a, e, lo, hi = margins(s, wide, hinge)
        A, E, Z0, Z1 = w.span
        if up - lo < Z0 - EPS or up + high + hi > Z1 + EPS + (.06 if s.id == "awning" else 0):
            return []
        if w.id != "roof" and up + high > w.high + EPS and s.id != "awning":
            return []
        return _holes(A + a, E - e - wide, self._blocks(s, w, wide, high, up, hinge, others))

    def _why_wall(self, s: Sort, w: Optional[Wall], wall: str) -> str:
        if w is None:
            return f"This body has no wall {WHERE.get(wall, wall)}"
        if w.id not in s.walls or w.sorts is not None and s.id not in w.sorts:
            can = [WHERE[i] for i in s.walls if i in self.walls and not self.walls[i].closed]
            return f"{_a(s.label).capitalize()} does not go {WHERE[w.id]}" + (f", but {' or '.join(can)}" if can else "")
        return w.closed or dict(w.nots).get(s.id, "")

    def _place(self, k: int, i: str, own: dict, others=None) -> tuple:
        """(the item or None, why it cannot be there or "")."""
        s, why = _BY.get(i), amiss(i, own)
        if why:
            return None, why
        wall = own.get("wall")
        if wall is None:                                                    # the first wall that takes it
            wall = next((w for w in s.walls if not self._why_wall(s, self.walls.get(w), w)), s.walls[0])
            if own.get("at") is None:
                for w in s.walls:
                    it, why = self._place(k, i, {**own, "wall": w}, others)
                    if not why:
                        return it, ""
        w = self.walls.get(wall)
        why = self._why_wall(s, w, wall)
        if why:
            return None, why
        others = self._others(wall, s.layer, k) if others is None else others
        hinge = own.get("hinge") or (s.hinge[0][0] if s.hinge else "")
        wide, high, up = self._sizes(s, w, own)
        it = Item(k, i, wall, 0.0, up, wide, high, hinge, float(own.get("open") or 0) / 100)
        spans = self._free_at(s, w, wide, high, up, hinge, others)
        at = own.get("at")
        if at is not None:
            it.at = float(at)
            if any(a - 2e-3 <= at <= e + 2e-3 for a, e in spans):
                it.step = self._step(it, w, own)
                return it, ""
            if self._any_height(s, own):                                    # its usual height is taken there: another one
                two = self._near2(s, w, wide, high, hinge, at, up, others, fixed=True)
                if two is not None:
                    it.up = two[1]
                    return it, ""
            return it, self._why_there(s, w, it, others)
        A, E, *_ = w.span
        want = snapped(A + s.want * max(0.0, E - A - wide))
        if s.id == "door":
            want = .40
        got = _nearest(want, spans)
        if got is None and self._any_height(s, own):                         # not at its usual height: anywhere on the wall
            two = self._near2(s, w, wide, high, hinge, want, up, others)
            if two is not None:
                got, it.up = two
        if got is None:
            return None, self._why_none(s, w, wide, high)
        it.at = got
        it.step = self._step(it, w, own)
        return it, ""

    @staticmethod
    def _any_height(s: Sort, own: dict) -> bool:
        """May its height above the floor be worked out? (A door's stays at the floor.)"""
        return own.get("up") is None and "up" not in s.fixed and s.up[2] > 0

    def _near2(self, s, w, wide, high, hinge, at, up, others, fixed=False) -> Optional[tuple]:
        """The free place (at, up) nearest to the one wanted; ``fixed``: only right above or below it."""
        _a0, _e0, lo, hi = margins(s, wide, hinge)
        _A, _E, Z0, Z1 = w.span
        most = min(s.up[1], (w.high - high) if w.id != "roof" else Z1 - hi - high)
        least = max(0.0, Z0 + lo) if w.id != "roof" else max(0.0, Z0 + lo + .0)
        if most < least - EPS:
            return None
        want = min(max(up, least), most)
        ups = {want, least, most}
        for q in others:
            _qa, _qe, q0, q1 = q.room()
            ups |= {q1 + lo, q0 - hi - high}
        for k in w.kept:
            ups |= {k.hi + lo, k.lo - hi - high}
        tries = set()
        for u in ups:                                                       # on the grid, on the side that is free
            tries |= {round(math.ceil(u * 1000 - 1e-6) / 1000, 3), round(math.floor(u * 1000 + 1e-6) / 1000, 3), snapped(u), round(math.ceil(u / SNAP - 1e-6) * SNAP, 4), round(math.floor(u / SNAP + 1e-6) * SNAP, 4)}
        best = None
        for u in sorted(t for t in tries if least - EPS <= t <= most + EPS):
            spans = self._free_at(s, w, wide, high, u, hinge, others)
            x = at if fixed and any(a - 2e-3 <= at <= e + 2e-3 for a, e in spans) else None if fixed else _nearest(at, spans)
            if x is not None:
                far = math.hypot(x - at, u - up)
                if best is None or far < best[0] - 1e-6:
                    best = (far, x, u)
        return None if best is None else best[1:]

    def _step(self, it: Item, w: Wall, own: dict) -> tuple:
        """Under a door for people: a step that folds out where no wheel is, two treads where nothing at all hangs."""
        s = _BY[it.sort]
        if s.layer == "under":
            deep = any(d and a - EPS <= it.at and it.end <= e + EPS for a, e, d in w.under)
            return ("deep" if deep else "slim", round(it.at, 3), round(it.end, 3))
        if it.sort not in ("door", "double", "sliding") or it.wall not in ("left", "right") or it.up > .30 or own.get("step") == "none":
            return ()
        for q in self._others(w.id, "under"):                              # the user's own one is there
            if q.at < it.end and it.at < q.end:
                return ()
        best = ()
        for a, e, d in sorted(w.under, key=lambda u: not u[2]):
            x0, x1 = max(a + .02, it.at + .10), min(e - .02, it.end - .10)
            if x1 - x0 >= .38 and (not best or d == (best[0] == "deep") and x1 - x0 > best[2] - best[1] + .05):
                m, half = (x0 + x1) / 2, min(x1 - x0, .85) / 2
                best = ("deep" if d else "slim", round(m - half, 3), round(m + half, 3))
        return best

    def _beside(self, it: Item, flat: list) -> None:
        """How far a leaf can open: flat against the wall, or straight out when something or another one's leaf is in the way (``flat``)."""
        w, zs, ways = self.walls[it.wall], (it.up - .05, it.top + .05), leaves(it)
        if not ways or any(x == it.wall and a < e1 and a1 < e and z0 < zs[1] and zs[0] < z1 for a, e in ways for x, a1, e1, z0, z1 in flat):
            it.swing = NEAR
            return
        for a, e in ways:
            if a < .0 or e > w.long or any(q.room()[0] < e and a < q.room()[1] and q.room()[2] < zs[1] and zs[0] < q.room()[3] for q in self._others(it.wall, "wall", it.number)) \
                    or any(k.a < e and a < k.e and k.lo < zs[1] and zs[0] < k.hi for k in w.kept):
                it.swing = NEAR
                return
        flat += [(it.wall, a, e, *zs) for a, e in ways]

    # ------------------------------------------------------------------ sentences
    def _why_there(self, s, w, it, others) -> str:
        me = named(it)
        if s.layer == "under":
            hit = next((q for q in others if q.at - .04 < it.end and it.at < q.end + .04), None)
            return f"{me}: {named(hit)[:1].lower() + named(hit)[1:]} is there" if hit else f"{me}: {w.unders[:1].lower() + w.unders[1:]}"
        a, e, z0, z1 = it.room()
        A, E, Z0, Z1 = w.span
        if a < A - 2e-3 or e > E + 2e-3:
            if E - A < e - a:
                return f"{me} is too wide: with its frame it takes {m2(e - a)}, the wall has {m2(E - A)}"
            return f"{me}: there it stands over the {('front', 'rear')[a >= A] if w.id in ('left', 'right', 'roof') else ('left', 'right')[a >= A]} end of the wall; from {m2(A + it.at - a)} to {m2(E - (e - it.at))} it can be"
        if w.id == "roof" and (z0 < Z0 - EPS or z1 > Z1 + EPS):
            return f"{me}: it stands over the edge of the roof"
        if it.top > w.high + EPS or z1 > Z1 + EPS:
            return f"{me} ends {m2(it.top)} above the floor; the wall takes openings up to {m2(w.high)}"
        for k in w.kept:
            if k.a < e - EPS and a < k.e - EPS and k.lo < z1 - EPS and z0 < k.hi - EPS:
                return f"{me}: {k.why}"
        for q in others:
            qa, qe, q0, q1 = q.room()
            if qa < e - EPS and a < qe - EPS and q0 < z1 - EPS and z0 < q1 - EPS:
                it_runs = it.sort == "sliding" and not (it.at < q.end + .05 and q.at - .05 < it.end)
                q_runs = q.sort == "sliding" and not (it.at < q.end + .05 and q.at - .05 < it.end)
                other = named(q)[:1].lower() + named(q)[1:]
                if it_runs or q_runs:
                    return f"{me}: " + (f"when it slides open it runs over the {other}" if it_runs else f"the {other} runs over it when it opens")
                return f"{me} needs the room of the {other}"
        return f"{me}: there is no room for it there"

    def _why_none(self, s, w, wide, high) -> str:
        if s.layer == "under":
            return w.unders if not w.under else f"{s.label}: {m2(wide)} are needed under the floor {WHERE[w.id]}, there is no such place without a wheel"
        A, E, Z0, Z1 = w.span
        a, e, lo, hi = margins(s, wide, s.hinge[0][0] if s.hinge else "")
        if high > w.high + EPS or w.high < s.high[0]:
            return f"{s.label}: it needs {m2(max(high, s.high[0]))} of height, {WHERE[w.id]} there are {m2(max(0, w.high))}"
        return f"{s.label}: {m2(wide + a + e)} are needed with its frame, {WHERE[w.id]} there is no such place left"

    # ------------------------------------------------------------------ asking
    def on(self, wall: str) -> list:
        return [i for i in self.items if i.wall == wall]

    def item(self, k: int) -> Optional[Item]:
        return next((i for i in self.items if i.number == k), None)

    def free(self, wall: str, up: float | None = None, high: float | None = None, sort: str = "") -> list:
        """The free stretches of a wall as [(from, to)], frames of the neighbours left out: over its whole height, or between ``up`` and ``up + high``.
        With ``sort``: where a thing of that sort (its usual size) can have its front edge."""
        w = self.walls.get(wall)
        if w is None or w.closed:
            return []
        if sort:
            s = _BY[sort]
            if self._why_wall(s, w, wall):
                return []
            wide, hi, u = self._sizes(s, w, {"up": up, "high": high})
            return [(round(a, 3), round(e, 3)) for a, e in self._free_at(s, w, wide, hi, u, s.hinge[0][0] if s.hinge else "", self._others(wall, s.layer))]
        A, E, Z0, Z1 = w.span
        z0, z1 = (Z0, Z1) if up is None else (up, up + (high or .1))
        blocks = [(a, e) for a, e, lo, hi in [*(q.room() for q in self._others(wall, "wall")), *((k.a, k.e, k.lo, k.hi) for k in w.kept)] if lo < z1 - EPS and z0 < hi - EPS]
        return [(round(a, 3), round(e, 3)) for a, e in _holes(A, E, blocks) if e - a > .02]

    def why_not(self, sort: str, wall: str = "") -> str:
        """Why one more of this sort does not fit (on this wall); "" = it does."""
        try:
            self.add(sort, wall)
        except ValueError as e:
            return str(e)
        return ""

    def can(self, wall: str) -> list:
        """The sorts of which one more fits on this wall."""
        return [s.id for s in SORTS if wall in s.walls and not self.why_not(s.id, wall)]

    # ------------------------------------------------------------------ doing: each gives the new list
    def listed(self) -> list:
        return [[i, dict(own)] if own else i for i, own in self.got]

    def said_now(self) -> list:
        """The list with every place and size worked out, each thing with the choices it has: said again it is the same."""
        out = []
        for i in self.items:
            has, own = {f.id for f in _BY[i.sort].fields()}, self.got[i.number][1]
            now = {n: x for n, x in i.data().items() if n in ("wall", "at", "up", "wide", "high", "hinge") and n in has and x != ""}
            out.append([i.sort, {**now, **{n: own[n] for n in ("open", "step") if own.get(n) is not None}}])
        return out

    def _with(self, k: int, it: Item, **more) -> list:
        """The list with this one where ``it`` stands."""
        own = {n: v for n, v in self.got[k][1].items() if v is not None} if k < len(self.got) else {}
        own.update({"wall": it.wall, "at": round(it.at, 3), **more})
        s = _BY[it.sort]
        if "up" not in s.fixed and (own.get("up") is not None or abs(self._sizes(s, self.walls[it.wall], {**own, "up": None})[2] - it.up) > EPS):
            own["up"] = round(it.up, 3)
        out = self.listed()
        out[k:k + 1] = [[it.sort, own]]
        return out

    def add(self, sort: str, wall: str = "", at: float | None = None, up: float | None = None, **own) -> list:
        """One more: at the first good place, or at the free one nearest to ``at`` (and ``up``)."""
        k = len(self.got)
        self._room()
        number(at, up)
        why = amiss(sort, own)
        if why:
            raise ValueError(why)
        s = _BY.get(sort)
        at, up = None if at is None else snapped(at), None if up is None else snapped(up)
        ways = (wall,) if wall else s.walls
        why = ""
        for w in ways:
            it, y = self._place(k, sort, {**own, "wall": w, **({"up": up} if up is not None and at is None else {})})
            if at is not None and w in self.walls:
                it, y = self._near(k, sort, {**own, "wall": w}, at, up)
            if not y:
                return self._with(k, it, **own)
            why = why or y
        raise ValueError(why)

    def _near(self, k, i, own, at, up) -> tuple:
        """(the item at the free place nearest to (at, up), why there is none)."""
        s, w = _BY[i], self.walls.get(own["wall"])
        why = self._why_wall(s, w, own["wall"])
        if why:
            return None, why
        others = self._others(w.id, s.layer, k)
        hinge = own.get("hinge") or (s.hinge[0][0] if s.hinge else "")
        wide, high, u = self._sizes(s, w, {**own, "up": None} if up is not None else own)
        if up is not None and "up" not in s.fixed and s.layer == "wall":
            two = self._near2(s, w, wide, high, hinge, at, up, others)
        else:
            x = _nearest(at, self._free_at(s, w, wide, high, u, hinge, others))
            two = None if x is None else (x, u)
            if two is None and self._any_height(s, own):
                two = self._near2(s, w, wide, high, hinge, at, u, others)
        if two is None:
            return None, self._why_none(s, w, wide, high)
        return Item(k, i, w.id, two[0], two[1], wide, high, hinge, float(own.get("open") or 0) / 100), ""

    def move(self, k: int, at: float | None = None, up: float | None = None, wall: str = "") -> list:
        """Number ``k`` to the free place nearest to this one."""
        self._there(k)
        number(at, up)
        i, own = self.got[k]
        now = self.item(k)
        own = {**own, "wall": wall or (now.wall if now else own.get("wall") or _BY[i].walls[0])}
        if at is None:
            at = now.at if now else own.get("at") or .4
        it, why = self._near(k, i, own, at, up)
        if why:
            raise ValueError(why)
        return self._with(k, it, **{n: v for n, v in own.items() if v is not None and n not in ("wall", "at", "up")})

    def resize(self, k: int, wide: float | None = None, high: float | None = None, at: float | None = None, up: float | None = None) -> list:
        """Another size; refused with a sentence when there is no room for it where it stands."""
        self._there(k)
        number(wide, high, at, up)
        i, own = self.got[k]
        now, s = self.item(k), _BY[i]
        if now is None:
            raise ValueError(self.faults.get(k) or f"{s.label}: it has no place")
        new = {**own, "wall": now.wall, "at": now.at if at is None else at}
        for n, v in (("wide", wide), ("high", high), ("up", up)):
            if v is not None and n not in s.fixed:
                lo, hi, _u = getattr(s, n)
                if not lo - EPS <= v <= hi + EPS:
                    raise ValueError(f"{s.label}: {({'wide': 'width', 'high': 'height', 'up': 'place above the floor'})[n]} from {m2(lo)} to {m2(hi)}")
                new[n] = round(v, 3)
        if high is not None and up is None and "up" not in s.fixed:
            new["up"] = round(now.up, 3)
        it, why = self._place(k, i, new)
        if why:
            raise ValueError(why)
        return self._with(k, it, **{n: v for n, v in new.items() if n not in ("wall", "at")})

    def _room(self, n: int = 1) -> None:
        if len(self.got) + n > MOST:
            raise ValueError(TOO_MANY)

    def _there(self, k) -> None:
        if not isinstance(k, int) or not 0 <= k < len(self.got):
            raise ValueError(f"There is no thing number {k}")

    def take_out(self, k: int) -> list:
        self._there(k)
        out = self.listed()
        del out[k]
        return out

    def spread(self, wall: str) -> list:
        """The things of a wall with the same distance between them; what stands above another one goes along with it."""
        w = self.walls.get(wall)
        its = sorted((i for i in self._others(wall, "wall") if i.sort != "awning"), key=lambda i: i.room()[0])
        groups = []
        for i in its:
            a, e, *_ = i.room()
            if groups and a < groups[-1][1] - EPS:
                groups[-1][1] = max(groups[-1][1], e)
                groups[-1][2].append(i)
            else:
                groups.append([a, e, [i]])
        if not groups:
            return self.listed()
        A, E, *_ = w.span
        left = (E - A - sum(e - a for a, e, _g in groups)) / (len(groups) + 1)
        out, x = self.listed(), A + left
        done = Board(self.walls, [e for k, e in enumerate(out) if self.item(k) is None or self.item(k) not in its], self.name)
        # one after the other, each at the free place nearest to its share
        got = {}
        for a, e, members in groups:
            shift = snapped(x - a)
            for i in members:
                got[i.number] = i.at + shift
            x += e - a + left
        trial = [self._named(i) for i in its]
        new = {i.number: [i.sort, {**own, "at": round(got[i.number], 3)}] for i, own in zip(its, trial)}
        res = [new.get(k, e) for k, e in enumerate(out)]
        bad = Board(self.walls, res, self.name).faults
        if not bad:
            return res
        for i in its:                                                       # something is in the way there: the nearest place that is free
            k = len(done.got)
            it, why = done._near(k, i.sort, self._named(i), got[i.number], None if "up" in _BY[i.sort].fixed else i.up)
            if why:
                raise ValueError(f"{WHERE[wall].capitalize()} they cannot stand evenly: {why[:1].lower() + why[1:]}")
            it.step, it.number = (), k
            done.got.append([i.sort, {}])
            done.items.append(it)
            res[i.number] = [i.sort, {**self._named(i), "at": round(it.at, 3), **({"up": round(it.up, 3)} if "up" not in _BY[i.sort].fixed and abs(it.up - i.up) > EPS else {})}]
        bad = Board(self.walls, res, self.name).faults
        if bad:
            raise ValueError(next(iter(bad.values())))
        return res

    def _named(self, it: Item) -> dict:
        """What was chosen of a thing, with its place in numbers."""
        own = {n: v for n, v in self.got[it.number][1].items() if v is not None}
        own.update(wall=it.wall, at=round(it.at, 3))
        if "up" not in _BY[it.sort].fixed and abs(self._sizes(_BY[it.sort], self.walls[it.wall], {**own, "up": None})[2] - it.up) > EPS:
            own["up"] = round(it.up, 3)
        return own

    def mirror(self, k: int) -> list:
        """The same thing on the other side too, at the same place or the free one nearest to it."""
        self._there(k)
        self._room()
        it = self.item(k)
        if it is None or it.wall not in OTHER:
            raise ValueError("Only what stands on the left or the right has another side" if it else self.faults.get(k, "It has no place"))
        own = {**self._named(it), "wall": OTHER[it.wall]}
        two, why = self._near(len(self.got), it.sort, own, it.at, None if "up" in _BY[it.sort].fixed else it.up)
        if why:
            raise ValueError(why)
        return self._with(len(self.got), two, **{n: v for n, v in own.items() if n not in ("wall", "at", "up")})

    def mirror_wall(self, wall: str) -> list:
        """The other side as this one: what stood there goes."""
        if wall not in OTHER:
            raise ValueError("Only the left and the right have another side")
        got = [[i.sort, self._named(i)] for i in self.items if i.wall != OTHER[wall]]
        got += [[i.sort, {**self._named(i), "wall": OTHER[wall]}] for i in self.items if i.wall == wall]
        if len(got) > MOST:
            raise ValueError(TOO_MANY)
        bad = Board(self.walls, got, self.name).faults
        if bad:
            raise ValueError(next(iter(bad.values())))
        return got

    # ------------------------------------------------------------------ for a page: a wall seen flat
    def outline(self, k: int) -> list:
        """The thing's opening in the flat view: four corners (at, up), the lower front one first."""
        i = self.item(k)
        return [] if i is None else [(i.at, i.up), (i.end, i.up), (i.end, i.top), (i.at, i.top)]

    def marks(self, k: int) -> list:
        """What a page may draw in it: lines [((at, up), (at, up)), …] – to the hinges, the middle of a double door, the way of a sliding one."""
        i = self.item(k)
        if i is None:
            return []
        m, z = i.at + i.wide / 2, i.up + i.high / 2
        side = {"rear": ((i.end, i.up), (i.at, z), (i.end, i.top)), "front": ((i.at, i.up), (i.end, z), (i.at, i.top)), "top": ((i.at, i.top), (m, i.up), (i.end, i.top)),
                "bottom": ((i.at, i.up), (m, i.top), (i.end, i.up))}
        if i.sort == "double":
            return [((m, i.up), (m, i.top)), ((i.at, i.up), (m, z)), ((m, z), (i.at, i.top)), ((i.end, i.up), (m, z)), ((m, z), (i.end, i.top))]
        if i.sort == "sliding":
            to = i.end + i.wide if i.hinge != "front" else i.at - i.wide
            return [((m, z), (to - (m - i.at) * (1 if i.hinge != "front" else -1), z))]
        a = side.get(i.hinge)
        return [(a[0], a[1]), (a[1], a[2])] if a else []

    def pluses(self, wall: str) -> list:
        """Where a page puts its "+": the middle (at, up) of every free stretch in which something fits."""
        w = self.walls.get(wall)
        if w is None or w.closed or not self.can(wall):
            return []
        return [(round((a + e) / 2, 3), round(w.high / 2, 3)) for a, e in self.free(wall) if e - a >= .30]

    def hit(self, wall: str, at: float, up: float, near: float = .04) -> Optional[tuple]:
        """What is under the mouse: (number, "move" | "front" | "rear" | "top" | "bottom"); an edge within ``near`` metres sets the size. The smallest first."""
        best = None
        for i in self.items:
            if i.wall != wall:
                continue
            tol = min(near, i.wide / 4, i.high / 4)
            if not (i.at - near <= at <= i.end + near and i.up - near <= up <= i.top + near):
                continue
            s = _BY[i.sort]
            part = "move"
            d = {"front": abs(at - i.at), "rear": abs(at - i.end)}
            if "high" not in s.fixed:
                d.update(bottom=abs(up - i.up), top=abs(up - i.top))
            edge = min(d, key=d.get)
            if d[edge] <= (tol if i.at < at < i.end and i.up < up < i.top else near):
                part = edge
            if best is None or i.wide * i.high < best[0]:
                best = (i.wide * i.high, i.number, part)
        return best[1:] if best else None

    def drag(self, k: int, part: str, at: float, up: float) -> "Drag":
        """The mouse went down on this one at (at, up)."""
        self._there(k)
        if self.item(k) is None:
            raise ValueError(self.faults.get(k, "It has no place"))
        return Drag(self, k, part, at, up)


@dataclass
class Drag:
    """A thing held with the mouse. ``to(at, up)`` = the list for where the mouse is now: on 5 cm, at the nearest place that is free, so it is always one
    that can be; the drawing shows ``Board(walls, list)``, the project gets the last one when the mouse is let go."""
    board: Board
    k: int
    part: str
    at: float
    up: float
    last: list = field(default_factory=list)

    def __post_init__(self):
        self.was = replace(self.board.item(self.k))
        self.last = self.board.listed()

    def to(self, at: float, up: float, wall: str = "") -> list:
        i, dx, dz = self.was, at - self.at, up - self.up
        s = _BY[i.sort]
        if not (math.isfinite(dx) and math.isfinite(dz)):
            return self.last
        try:
            if self.part == "move":
                same = abs(dz) < SNAP / 2 or "up" in s.fixed
                self.last = self.board.move(self.k, snapped(i.at + dx) if abs(dx) >= SNAP / 2 else i.at, i.up if same and "up" not in s.fixed else None if same else max(0.0, snapped(i.up + dz)), wall or i.wall)
            else:
                self.last = self._edge(s, i, dx, dz)
        except ValueError:
            pass                                                            # (no place at all there: it stays where it was last)
        return self.last

    def _edge(self, s, i, dx, dz) -> list:
        """An edge follows the mouse as far as there is room."""
        flat = self.part in ("front", "rear")
        lo, hi, _u = s.wide if flat else s.high
        now = i.wide if flat else i.high
        far = {"front": -dx, "rear": dx, "top": dz, "bottom": -dz}[self.part]
        edge = {"front": i.at, "rear": i.end, "top": i.top, "bottom": i.up}[self.part]
        sign = -1 if self.part in ("front", "bottom") else 1
        to = snapped(edge + sign * far)
        steps = int(round(abs(to - edge) / SNAP)) + 1
        for n in range(steps + 1):                                          # back towards where it was until it fits
            e = to - (1 if to > edge else -1) * n * SNAP
            if (to - edge) * (e - edge) < 0:
                break
            size = round(now + sign * (e - edge), 3)
            if not lo - EPS <= size <= hi + EPS:
                continue
            try:
                if flat:
                    return self.board.resize(self.k, wide=size, at=round(e, 3) if self.part == "front" else i.at)
                return self.board.resize(self.k, high=size, up=round(e, 3) if self.part == "bottom" else round(i.up, 3))
            except ValueError:
                continue
        return self.last
