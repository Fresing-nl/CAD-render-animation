"""The page where a vehicle is chosen, without its window (tasks 0836g, 0883m; no Blender): what is chosen now, what is locked, what gave way.

The page knows no type of vehicle by name. ``groups_of(page.sp)`` = the choices to draw, under the headings their kind gives them; each is drawn by
its ``sort``: ``"one"`` of a list, a ``"number"``, ``"several"`` things that may have choices of their own, or a ``"text"`` he types. A **path** names one choice: ``"body"``,
or ``"left.0.litres"`` = the litres of the first thing on the left. ``choose(path, value)`` sets it; ``value`` None = automatic / the usual ones. ``back`` goes through the last ten.
"""
from __future__ import annotations

import math

from .. import ral
from . import bus_uses, combination as combo, paint, spec, spots, train_row, train_uses, truck_uses

ALL = "*"                          # in ``touched``: the whole vehicle, not single choices
SCHEME_WORDS = {                    # what each colour of a scheme is on the vehicle (``paint.numbers``)
    "white": (), "one": ("Colour",), "contractor": ("Colour",), "cab": ("Cab", "Body"), "line": ("Colour", "Below", "Line"), "stripes": ("Colour", "Wide stripe", "Narrow stripe"),
    "company": ("Colour", "Below"), "broad": ("Colour", "Stripe", "Fine lines"), "fine": ("Colour", "Stripes"), "swoosh": ("Colour", "Below the swoosh", "Swoosh"),
    "diagonal": ("Colour", "Wide band", "Narrow band"), "fade": ("Front", "Rear"), "halves": ("Front half", "Rear half", "Slanting line"), "works": ("Colour",), "letters": ("Colour",), "old": ("Colour", "Lower part", "Lines"), "municipal": ("Colour",),
    "rescue": ("Colour", "Squares"), "fire_line": ("Colour", "Line"), "fire_slant": ("Colour",), "utility": ("Colour", "Band"), "heavy": ("Colour", "Below", "Line"), "rental": ("Colour", "Band"), "primer": ("Cab", "Primer"), "bare": ("Cab",)}
SCHEME_COLOURS = {s: len(w) for s, w in SCHEME_WORDS.items()}
USUAL_COLOUR = {("municipal", "c1"): "RAL 2011", ("rescue", "c1"): "RAL 1026", ("fire_line", "c1"): "RAL 3000", ("fire_line", "c2"): "RAL 9010", ("fire_slant", "c1"): "RAL 3000", ("utility", "c1"): "RAL 9016", ("rental", "c1"): "RAL 9016", ("primer", "c2"): "RAL 7035", ("old", "c3"): "RAL 1015"}
LOGO = ("kit", "logo_at", "logo_size")            # of the paint: the user's own logo, whatever the colours are
PAINT, DIRT = "Paint", "Condition"  # the page's own headings, beside those of the fields
BACK = 10                           # so many steps back
MINE = {"NO": "New ones", "HALF": "Half of them mine", "ONLY": "Only mine"}
NO_COLOUR = "'{}' is no colour the app knows: type a RAL number such as 5010, or #1A2B3C"


def groups_of(sp: dict) -> list:
    """[(heading, [field, …])] in the page's order; fields without a heading come under "Choices"."""
    out: dict = {}
    for f in spec.fields(sp):
        out.setdefault(f.group or "Choices", []).append(f)
    order = getattr(getattr(spec.design_of(sp), "frame", None), "headings", ())       # (a kind that says in which order)
    return sorted(out.items(), key=lambda g: order.index(g[0]) if g[0] in order else len(order)) if order else list(out.items())


def entries(sp: dict, name: str) -> list:
    """What a ``Several`` holds now, the usual things worked out: [(id, {its own choices}, its option)]."""
    f = spec.field_of(sp, name)
    got = [spec.entry(e) for e in spec.value(sp, name) or []]
    return [(i, own, f.option(i)) for i, own in (g for g in got if g is not None)]


def _listed(sp, name):
    if name == "body_places":
        # Do not freeze automatic sizes or positions while editing another fitting.
        return [list(spec.entry(e)) for e in spec.listed(sp, name)]
    return [[i, dict(own)] for i, own, _ in entries(sp, name)]


def label(f, v) -> str:
    """A choice's words: "Sleeper cab"."""
    return next((o.label for o in getattr(f, "options", ()) if o.id == v), "" if v is None else str(v))


def number(f, v) -> str:
    n = max(0, -int(math.floor(math.log10(f.step) + 1e-9))) if f.step < 1 else 0
    return f"{v:.{n}f} {f.unit}".strip()


def said_of(sp: dict, name: str) -> str:
    """One line on what a choice is now."""
    f = spec.field_of(sp, name)
    v = spec.value(sp, name)
    if f.sort == "one":
        return label(f, v)
    if f.sort == "number":
        return "" if v is None else number(f, v)
    if f.sort == "text":
        return f"'{v}'" if v else "nothing" if f.blank else "as it comes"
    if f.sort != "several":                                       # (what stands on a wagon, 0911: only said here)
        return ", ".join(str(e.get("model") or "a vehicle") for e in v or ()) or "nothing"
    got = [o.label for _i, _own, o in entries(sp, name) if o is not None]
    return ", ".join(got) if got else "nothing"


def scheme_label(sp: dict, s: str) -> str:
    """The name of a paint scheme on this vehicle: a trailer has no cab, there it is the frame."""
    t, _, more = paint.SCHEMES[s][0].partition(",")
    if sum(v[0].partition(",")[0] == t for v in paint.SCHEMES.values()) > 1:      # "New body, in primer" and "New body, bare aluminium"
        t = more.strip().capitalize()
    if s == "cab" and spec.get(sp["kind"]).group == "rail":
        return "Front in another colour"
    return t.replace("Cab", "Frame") if s == "cab" and spec.get(sp["kind"]).group == "trailer" else t


def colour_of(text: str) -> str:
    """"5010" -> "RAL 5010", "1a2b3c" -> "#1A2B3C"; "" = no colour the app knows."""
    got = ral.lookup(text)
    if got:
        return f"RAL {got[0]}"
    got = ral.parse_colour(text)
    return ral.rgb_to_hex(got[1]) if got else ""


def shown_colour(pt: dict, which: str) -> str:
    """The colour a scheme shows when nobody chose one."""
    return str(pt.get(which) or USUAL_COLOUR.get((pt.get("scheme", "white"), which)) or (pt.get("c1") if which == "c2" else "") or "RAL 9010")


def size_words(sp: dict) -> str:
    z = spec.design_of(sp).size(sp)
    return f"{z.length:.2f} m long, {z.width:.2f} m wide, {z.height:.2f} m high"


def types() -> list:
    """The types with something to pick, in the page's order: those of ``many.groups`` and the trains, which no street or car park draws."""
    return [g for g in spec.GROUPS if (train_row.picks() if g == "rail" else spec.kinds(g, offered=True))]


def first(group: str) -> dict:
    """What the page starts with when a type is picked: its most common design, in the colour of its picture."""
    if group == "rail":
        if not train_row.picks():
            raise ValueError("There are no trains to choose yet")
        return (train_uses.ready() or [("", "", train_row.made(train_row.item(train_row.picks()[0][0])))])[0][2]
    k = max(spec.kinds(group, offered=True), key=lambda k: spec.designs_of(k.id)[0].weight * (k.weight or 1e-3), default=None)
    if k is None:
        raise ValueError(f"There are no {spec.GROUPS[group].lower()} to choose yet")
    return sample(spec.designs_of(k.id)[0])


def sample(d) -> dict:
    """A design as its picture shows it: as it comes, in the colour that suits it."""
    return spec.new(d.kind, design=d.id, paint={"scheme": "one", "c1": d.colour})


def designs(group: str, also: str = "") -> list:
    """Every design of a type, the most common first (``also``: one that is not on offer, but is what stands there)."""
    out = [d for k in spec.kinds(group) for d in spec.designs_of(k.id)]
    d = spec.design(also)
    if d is not None and d not in out and spec.get(d.kind).group == group:
        out.append(d)
    return out


def table_of(group: str):
    """The table of what these vehicles are for: ``truck_uses``, ``bus_uses``, ``train_uses``."""
    return {"rail": train_uses, "bus": bus_uses}.get(group, truck_uses)


def has_uses(group: str) -> bool:
    """Is there a table of what these vehicles are for?"""
    if group in ("rail", "bus"):
        return True
    return any(spec.get(k) is not None and spec.get(k).group == group for k in truck_uses.kinds_built())


def places_of(sp: dict) -> dict:
    """{id: words}: where a logo can go on this vehicle – only what its shape really has a place for (``spots``: the mixer's upright water tank has none)."""
    body, d = paint.body_of(sp), spec.design_of(sp)
    truck = d.frame is not None and spec.get(sp["kind"]).group == "truck"
    own = getattr(body, "logo_at", ()) or ()
    has = {s.on for p in d.frame.drawn(sp, False).pieces() if getattr(p.module, "spots", None) is not None for s in p.module.spots(p.v)} if truck or own else set()
    own = [k for k in own if k in has]
    side = {"drum": "Drum"} if "drum" in own else {"side": "Sides"}
    open_rear = "low_tail" in (getattr(body, "gives", ()) or ()) or "drum" in own                 # a hopper, a chute: no plate for it there
    return {**side, **({"cab": "Doors"} if truck else {}), **({} if open_rear else {"rear": "Rear"}), **{k: spots.NAMES[k] for k in own if k != "drum"},
            **({"flaps": spots.NAMES["flaps"]} if truck and "flaps" in has else {})}


def logo_places(sp: dict) -> list:
    """The places the logo is chosen for and has on this vehicle; a drum stands for the sides."""
    ok, got = places_of(sp), sp["paint"].get("logo_at") or ("side",)
    return [w for w in dict.fromkeys("drum" if w == "side" and "drum" in ok else w for w in ((got,) if isinstance(got, str) else got)) if w in ok]


def settled(sp: dict) -> tuple:
    """(the vehicle, what to say): a logo whose every place is gone with a change stands on the usual one, or it would vanish unsaid."""
    pt = sp.get("paint") or {}
    if not pt.get("kit") or not pt.get("logo_at") or spec.design_of(sp) is None or logo_places(sp):
        return sp, []
    got = (pt["logo_at"],) if isinstance(pt["logo_at"], str) else pt["logo_at"]
    was = " and ".join(spots.NAMES.get(w, str(w)).lower() for w in got)
    now = next(iter(places_of(sp).values())).lower()
    return {**sp, "paint": {**pt, "logo_at": ["side"]}}, [f"The logo stands on the {now} now: this vehicle has no place for it on the {was}"]


def _as_fine(new: dict, sp: dict) -> dict:
    """``new`` in the quality that was chosen for ``sp``: how it is shown is not what it is, so another vehicle in its place keeps it."""
    return {**new, "quality": sp["quality"]} if sp.get("quality") and spec.can_be_full(new) else new


class Locked(ValueError):
    """No draw was compatible with the choices on the page."""


def _check_locks(sp, new, locks):
    """Check after fitting, including choices that disappeared with a design or body."""
    if not locks:
        return
    for key, word in (("design", "Design"), ("paint", PAINT), ("dirt", DIRT)):
        if key in locks and sp.get(key) != new.get(key):
            raise Locked(f"{word} is locked. No other vehicle fits that choice")
    if "group" in locks and spec.get(sp["kind"]).group != spec.get(new["kind"]).group:
        raise Locked("Type is locked. No other vehicle fits that choice")
    for f in spec.fields(sp):
        if f.id in locks and (spec.field_of(new, f.id) is None or new.get(f.id) != sp.get(f.id)):
            raise Locked(f"{f.label} is locked. No other vehicle fits that choice")


def _kept(new: dict, sp: dict, locks) -> dict:
    """Apply the locks together. Reject the draw if fitting it cost a locked choice."""
    new = _as_fine(dict(new), sp)
    kept = {f.id: sp.get(f.id) for f in spec.fields(sp) if f.id in locks and new.get(f.id) != sp.get(f.id)}
    if kept:
        try:
            new = spec.change(new, **kept)
        except ValueError as exc:
            _check_locks(sp, new, locks)
            raise Locked(str(exc)) from exc
    if "paint" in locks:
        new["paint"] = dict(sp["paint"])
    if "dirt" in locks:
        new["dirt"] = sp["dirt"]
    new = settled(new)[0]
    _check_locks(sp, new, locks)
    if new.get("cab_plates"):                                         # even when the plate is locked, a random vehicle gets an invented name
        from . import cab_things
        new = cab_things.without_names(new)
    return new


def another_of(mine: list, sp: dict, seed: int, locks=()) -> dict | None:
    """One of the user's own vehicles at random, with a plate of its own; None when none of them is of the locked type or design."""
    ok = [m for m in mine if spec.design_of(m) is not None and ("group" not in locks or spec.get(m["kind"]).group == spec.get(sp["kind"]).group)
          and ("design" not in locks or m["design"] == sp["design"])]
    others = [m for m in ok if spec.write({**m, "seed": 0, "plate": ""}) != spec.write({**sp, "seed": 0, "plate": ""})] or ok
    if not others:
        return None
    start = int(spec.draw(seed, "mine", len(others)) * len(others))
    for candidate in others[start:] + others[:start] + [m for m in ok if m not in others]:
        new = {**candidate, "seed": seed}
        if spec.get(new["kind"]).plates:
            new["plate"] = paint.plate_text(seed)
        try:
            return _kept(new, sp, locks)
        except Locked:
            continue
    return None


def _number(seed, *more) -> int:
    """A whole number out of a seed and what is said beside it."""
    return int(seed) if not more and isinstance(seed, int) else int(spec.draw(seed, *more) * 2 ** 31)


def another(sp: dict, seed: int, locks=(), use: str = "", place: str = "", more: dict | None = None) -> dict:
    """A vehicle at random in place of ``sp``. ``locks``: what stays – "group" (the type), "design", "paint", "dirt" and any choice by its id. What
    cannot be made with the locked choices gives way to them. ``use``, ``place``: what it is for and where it is seen (``truck_uses``). ``more``: choices held beside the locked ones."""
    hold = dict(more or {})
    k = spec.get(sp["kind"])
    if has_uses(k.group):
        hold.update({n: v for n, v in (("use", use), ("place", place)) if v})
        if k.group == "bus" and (use or place):                              # (a work and a place belong to its own type)
            hold["group"] = "bus"
    if "design" in locks:
        hold["design"] = sp["design"]
        hold.pop("group", None)
    elif "group" in locks:
        hold["group"] = k.group
    if "dirt" in locks:
        hold["dirt"] = sp["dirt"]
    if "paint" in locks:
        hold["scheme"] = sp["paint"].get("scheme", "white")
    kept = {f.id: sp.get(f.id) for f in spec.fields(sp) if f.id in locks}
    hold.update({i: v for i, v in kept.items() if spec.field_of(sp, i).sort == "one" and v is not None})
    # Try the requested use first. A design fallback still has to pass every lock.
    failure = None
    attempts = [hold, {n: v for n, v in hold.items() if n in ("group", "design", "dirt", "use", "place")},
                {n: v for n, v in hold.items() if n in ("group", "design", "dirt")}, {"design": sp["design"]}]
    for i, h in enumerate(attempts):
        if h in attempts[:i]:
            continue
        try:
            return _kept(spec.random_spec(seed, h), sp, locks)
        except Locked as exc:
            failure = exc
        except ValueError:
            continue
    if failure:
        raise failure
    raise ValueError(spec.problems(sp)[0] if spec.problems(sp) else "There is no other vehicle to choose from")


def another_group(sp: dict, heading: str, seed: int, locks=()) -> dict:
    """The same vehicle with one group of its choices at random: ``PAINT``, or a heading of ``groups_of``. The other groups stay as they are."""
    if heading == PAINT:
        return {**sp, "paint": dict(sp["paint"]) if "paint" in locks else paint.random_paint(seed, sp)}
    new, rest = sp, {f.id: sp.get(f.id) for g, fs in groups_of(sp) for f in fs if g != heading or f.id in locks}
    done: set = set()
    while True:                                                          # (a body brings choices of its own: they come after it)
        f = next((f for g, fs in groups_of(new) if g == heading for f in fs if f.id not in done and f.id not in locks), None)
        if f is None:
            break
        done.add(f.id)
        for v in _throws(new, f, seed):
            try:
                t = spec.change(new, **{f.id: v})
            except ValueError:
                continue
            if all(t.get(i) == v0 for i, v0 in rest.items()):
                new = t
                break
    if heading == DIRT and "dirt" not in locks:
        new = {**new, "dirt": round(.05 + .75 * spec.draw(seed, "dirt") ** 1.8, 2)}
    return new


def _throws(sp: dict, f, seed: int) -> list:
    """What one choice may become, best first: by how often it is seen, and rather something else than now."""
    if f.sort == "one":
        left = [(o.id, o.weight * (.25 if o.id == sp.get(f.id) else 1)) for o in f.options if not spec.why_not(sp, f.id, o.id)]
        out = []
        while left and len(out) < 6:
            i = spec.pick(seed, f"group {f.id}", left)
            if i is None:
                break
            out.append(i)
            left = [e for e in left if e[0] != i]
        return out
    if f.sort == "number":
        u = spec.draw(seed, "group", f.id)
        return [None] if u < .4 else [f.on_step(f.lo + (f.hi - f.lo) * spec.draw(seed, "group", f.id, k)) for k in range(5)] + [None]
    if f.sort == "several":
        got: list = []
        for o in f.options:                                              # each by itself, and only beside what is there already
            if spec.draw(seed, "group", f.id, o.id) < min(.45, .18 * max(o.weight, 0)) and not spec.why_not({**sp, f.id: list(got)}, f.id, o.id):
                got.append(o.id)
        return [got, got[:1], []] if got else [[], None]
    return []


class Page:
    """What is chosen on the page. ``change``: names of the vehicles that are to become this one ([] = a new one is put down).

    ``whole`` = the vehicle with all that hangs behind it (``combination.py``), ``at`` = the one of them that is being changed, 0 = the first. ``sp`` is that one, with what is
    behind it; ``locks`` are its own. ``one``: only single vehicles (several placed ones at once)."""

    def __init__(self, sp: dict, change=(), at: int = 0):
        self.change = list(change)
        self.one = len(self.change) > 1
        self.whole = combo.alone(sp) if self.one else sp
        self.at = min(max(0, at), len(combo.row(self.whole)) - 1)
        self._locks: list = []                     # for each vehicle of the row
        self.said: list = []                       # what gave way at the last choice, or why it cannot be
        self.touched: dict = {}                    # what the user chose himself, for several vehicles at once
        self.give = ""                             # several at once: "" = what was chosen here, ALL = everything, a heading = that group
        self.use = self.place = ""                 # what Random makes one for
        self.mine = "NO"                           # of ``MINE``: what Random takes
        self.own = ""                              # the file of the user's own vehicle this one was taken from
        self.past: list = []                       # up to ``BACK`` steps: (whole, at, locks, touched, own)
        self._step = ""
        self._why: dict = {}                       # (why a choice does not fit, asked at every redraw)
        self.alike = True                          # a train: what is chosen goes to every one of the same sort

    @property
    def sp(self) -> dict:
        return combo.row(self.whole)[self.at]

    @sp.setter
    def sp(self, new: dict) -> None:
        if self.train:
            self.whole = train_row.put_in(self.whole, self.at, new, self.alike)[0]
            return
        r = combo.row(self.whole)
        self.whole = combo.settled(combo.nest([*r[:self.at], *combo.row(new)]))

    @property
    def locks(self) -> set:
        while len(self._locks) <= self.at:
            self._locks.append({"group"})
        return self._locks[self.at]

    @locks.setter
    def locks(self, new) -> None:
        self.locks                                                       # (its place is there)
        self._locks[self.at] = set(new)

    @property
    def group(self) -> str:
        return spec.get(self.sp["kind"]).group

    @property
    def train(self) -> bool:
        """Is it a train (task 0905g), or one vehicle of one? Several placed ones that are changed at once are not."""
        return train_row.is_rail(self.whole)

    @property
    def lead(self) -> str:
        """The type of the whole."""
        return spec.get(self.whole["kind"]).group

    # ---- steps back
    def _mark(self, what: str = "") -> None:
        """Before a change. ``what``: a slider or a colour – pulling on at the same one is one step."""
        what = what and f"{self.at} {what}"
        if not what or what != self._step:
            self.past = [*self.past, (self.whole, self.at, [set(x) for x in self._locks], dict(self.touched), self.own)][-BACK:]
        self._step = what

    def _unmark(self) -> None:
        self.past, self._step = self.past[:-1], ""

    def back(self) -> bool:
        if not self.past:
            return False
        (self.whole, self.at, self._locks, self.touched, self.own), self.past = self.past[-1], self.past[:-1]
        self.said, self._step = [], ""
        return True

    # ---- the row: a truck and what hangs behind it
    @property
    def row(self) -> list:
        return combo.row(self.whole)

    def look_at(self, at: int) -> None:
        """This one of the row is the one that is changed from now on."""
        self.at, self._step, self.said = min(max(0, at), len(self.row) - 1), "", []

    def may_hang(self) -> str:
        """Why no trailer can be added; "" = one can."""
        if self.one:
            return "Several vehicles are changed at once: each stays single"
        return "" if not combo.pulls(self.whole) else combo.room(self.whole)

    def _train_is(self, whole: dict, at: int, said=()) -> None:
        self._mark()
        self.whole, self.said, self.touched = whole, list(said), {ALL: True}
        self.at = min(max(0, at), len(self.row) - 1)

    def couple(self, what: str, n: int = 1) -> bool:
        """``n`` of this pick (``train_row.picks``) behind the line that is chosen. False: ``said`` says why it does not go there."""
        if self.one:
            self.said = [self.may_hang()]
            return False
        try:
            new, at = train_row.add(self.whole, what, self.at, n)
        except ValueError as exc:
            self.said = [str(exc)]
            return False
        self._train_is(new, at)
        return True

    def does_not_couple(self, what: str) -> str:
        """The sentence beside a pick that does not go behind the chosen line."""
        k = ("couple", what)
        if self._why.get("of") != (id(self.whole), self.at):
            self._why = {"of": (id(self.whole), self.at), "whole": self.whole}
        if k not in self._why:
            try:
                train_row.add(self.whole, what, self.at)
                self._why[k] = ""
            except ValueError as exc:
                self._why[k] = str(exc)
        return self._why[k]

    def seen(self) -> dict:
        """What the large picture shows: all of it; of a long train the chosen vehicle and its neighbours."""
        return train_row.window(self.whole, self.at) if self.train else self.whole

    def uncouple(self, at: int) -> None:
        """This line of the train goes."""
        new = train_row.take(self.whole, at, True)
        if new is not self.whole:
            self._train_is(new, self.at if self.at < at else at - 1 if at else 0)

    def turn(self, at: int) -> None:
        """This one the other way round: a train in one piece whole, else the vehicle ``at``."""
        new = train_row.turn(self.whole, at)
        bad = train_row._new_faults(new, self.whole)
        if bad:
            self.said = [bad[0]]
            return
        self._train_is(new, at)

    def count(self, at: int, n: int) -> None:
        """So many in this line, or a train in one piece with so many cars."""
        new = train_row.count(self.whole, at, n)
        a = next(a for a, b in train_row.groups(self.whole) if a <= at < b)
        if new != self.whole:
            self._train_is(new, a)

    def hang(self, at: int, trailer: dict) -> bool:
        """This trailer at that place of the row: in the place of another, or behind the last one."""
        if self.one:
            self.said = [self.may_hang()]
            return False
        try:
            new, said = combo.hang(self.whole, at, trailer)
        except ValueError as exc:
            self.said = [str(exc)]
            return False
        self._mark()
        fresh = at >= len(self.row)
        self.whole, self.at, self.said = new, at, said
        if fresh:
            self.locks = {"group"}
        self.touched = {ALL: True}
        return True

    def take_off(self, at: int) -> None:
        new, said = combo.take(self.whole, at)
        if new is self.whole:
            return
        self._mark()
        del self._locks[at:at + 1]
        self.whole, self.said, self.touched = new, said, {ALL: True}
        self.at = min(self.at if self.at < at else self.at - 1, len(self.row) - 1)

    def same_paint(self, on: bool) -> None:
        """The paint of the one in front runs on over this one."""
        if self.at:
            self._mark()
            self.whole, self.said = combo.same_paint(self.whole, self.at, on), []

    def held(self, at: int) -> bool:
        """Is this one of the row locked as it is?"""
        return at < len(self._locks) and ALL in self._locks[at]

    def hold(self, at: int) -> None:
        was, self.at = self.at, at
        self.locks = self.locks ^ {ALL}
        self.at = was

    def why_not(self, name: str, option: str) -> str:
        """Why this option does not fit now: beside the others of its own vehicle, or the others of the row."""
        k = (name, str(option))
        if self._why.get("of") != (id(self.whole), self.at):
            self._why = {"of": (id(self.whole), self.at), "whole": self.whole}      # (kept: its number stays its own)
        if k not in self._why:
            why = spec.why_not(self.sp, name, option)
            if not why and self.train and not self.one:
                try:
                    train_row.put_in(self.whole, self.at, spec.change(self.sp, **{name: option}), self.alike)
                except ValueError as exc:
                    why = str(exc)
            elif not why and self.at:
                try:
                    why = combo.why_not(self.whole, self.at, spec.change(self.sp, **{name: option}))
                except ValueError as exc:
                    why = str(exc)
            self._why[k] = why
        return self._why[k]

    def does_not_hang(self, at: int, trailer: dict) -> str:
        """The sentence beside a trailer that does not fit as everything is now."""
        k = ("trailer", at, trailer.get("design"), spec.shape_key(trailer))
        if self._why.get("of") != (id(self.whole), self.at):
            self._why = {"of": (id(self.whole), self.at), "whole": self.whole}
        if k not in self._why:
            self._why[k] = combo.why_not(self.whole, at, trailer)
        return self._why[k]

    def _put_in(self, new: dict, said=(), step: str = "") -> bool:
        """The one that is changed becomes ``new``; what is in front of it gives way, or it is refused and all is as it was."""
        said = list(said)
        if self.train:
            try:
                whole, more = train_row.put_in(self.whole, self.at, new, self.alike and not self.one)
            except ValueError as exc:
                self.said = [str(exc)]
                return False
            self._mark(step)
            self.whole, self.said = whole, [*more, *said]
            return True
        if self.at:
            try:
                whole, more = combo.put_in(self.whole, self.at, new)
            except ValueError as exc:
                self.said = [str(exc)]
                return False
            said = [*more, *said]
        else:
            whole = combo.settled(combo.alone(new) if self.one else new)
        self._mark(step)
        self.whole, self.said = whole, said
        self.at = min(self.at, len(self.row) - 1)
        return True

    # ---- choosing
    def pick_group(self, group: str) -> None:
        if group == self.lead:
            self.look_at(0)
            return
        try:
            new = first(group)
        except ValueError as exc:
            self.said = [str(exc)]
            return
        self._mark()
        self.whole, self.at, self.said, self.touched, self.own = new, 0, [], {ALL: True}, ""
        self.use = self.place = ""                                       # (each type has uses of its own)

    def pick_design(self, design_id: str) -> None:
        if self.train and train_row.is_pick(design_id):
            self._pick_rail(design_id)
            return
        d = spec.design(design_id)
        if d is None or d.id == self.sp["design"]:
            return
        if d.kind == self.sp["kind"]:                               # another look of the same sort: what fits stays
            if not self._set({"design": d.id}):
                return
        else:
            keep = {n: self.sp[n] for n in ("paint", "dirt", "state", "seed")}
            new, said = settled(spec.new(d.kind, design=d.id, **keep))
            behind = self.sp.get("trailer")
            if self.at:
                if not self.hang(self.at, new):
                    return
                self.said = [*self.said, *said]
            else:
                if isinstance(behind, dict):
                    try:
                        new, more = combo.hang(new, 1, behind)
                    except ValueError as exc:
                        more = [f"The trailer went: {str(exc)[:1].lower() + str(exc)[1:]}"]
                    said = [*said, *more]
                self._put_in(new, said)
        self.touched, self.own = {ALL: True}, ""

    def _pick_rail(self, what: str) -> None:
        """In the place of the line that is chosen; a train of one line becomes this."""
        try:
            new, at = (train_row.made(train_row.item(what)), 0) if self.one else train_row.swap(self.whole, self.at, what)
        except ValueError as exc:
            self.said = [str(exc)]
            return
        self._train_is(new, at)
        self.own = ""

    def put(self, sp: dict, own: str = "") -> bool:
        """A whole vehicle: one of the user's own, or a ready one. Its lamps stay as they are chosen here. A trailer comes in the place of the trailer that is changed."""
        bad = spec.problems(sp)
        if bad:
            self.said = [bad[0]]
            return False
        new, said = settled(_as_fine({**sp, "state": self.sp.get("state", "AUTO")}, self.sp))
        if self.at and spec.trait(sp, "hitch") is not None:
            if not self.hang(self.at, new):
                return False
            self.said = [*self.said, *said]
        else:
            self._mark()
            self.whole, self.at, self.said, self.own = combo.settled(combo.alone(new) if self.one else new), 0, said, own
        self.touched = {ALL: True}
        return True

    def _set(self, choices: dict, step: str = "", *, paint_keys=(), fitting=None) -> bool:
        before = self.sp
        try:
            new, said = spec.change_said(before, **choices)
        except ValueError as exc:
            self.said = [str(exc)]
            return False
        if isinstance(self.sp.get("trailer"), dict) and "trailer" not in new:       # it went: does it stay when only its legs stand elsewhere, or a little shorter?
            back = combo.again(new, self.sp["trailer"])
            if back is not None:
                new, said = back[0], [*back[1], *(w for w in said if not w.startswith("The trailer went"))]
        new, more = settled(new)
        if choices.keys() == {"quality"} and new["kind"] == "truck":
            # Opening the Full controls must not turn unseen defaults into saved choices.
            new = {k: v for k, v in new.items() if k in self.sp or not spec.quiet(k, v)}
        if new.get("quality", "") is None:                               # (back to automatic: as if it was never said)
            new = {k: v for k, v in new.items() if k != "quality"}
        if "paint" in choices and combo.runs_on(self.sp):                # (it has a paint of its own from now on)
            new = {**new, "paint": {k: v for k, v in new["paint"].items() if k != "on"}}
        if "state" in choices:                                           # (one set of lamps for the row)
            self._mark(step)
            self.whole, self.said = combo.mapped(self.whole, lambda q: {**q, "state": new["state"]}), []
        elif not self._put_in(new, [*more, *said], step):
            return False
        for n in choices:
            if n == "paint" and paint_keys and n not in self.touched:
                self.touched.update({"paint." + key: self.sp[n].get(key) for key in paint_keys})
            elif n == "body_places" and self.one and fitting and n not in self.touched:
                # A fresh tuple keeps Back's snapshot independent.
                edits = self.touched.get("fittings") or (self._fittings(before),)
                self.touched["fittings"] = (*edits, fitting)
            else:
                self.touched[n] = self.sp.get(n)
        return True

    def quality(self, value: str) -> bool:
        """"full" = always in full detail, "" = automatic."""
        return self._set({"quality": value or None})

    def choose(self, path: str, value) -> bool:
        """Set one choice. False = it cannot be: ``said`` says why, everything is as it was."""
        name, *rest = path.split(".")
        f = spec.field_of(self.sp, name)
        if not rest:
            slides = name == "dirt" or f is not None and f.sort == "number" and value is not None
            if f is not None and slides:
                value = f.on_step(float(value))
            if f is not None and f.sort == "text":
                value = f.tidy(value)
            why = self.why_not(name, value) if f is not None and f.sort == "one" and value in f.ids() else ""
            ok = self._set({name: value}, path if slides else "")
            if not ok and why:
                self.said = [why]
            return ok
        got = _listed(self.sp, name)
        i, sub = int(rest[0]), rest[1]
        o = f.option(got[i][0])
        g = next(g for g in o.fields if g.id == sub)
        if g.sort == "text":
            value = g.tidy(value)
        if value is None:
            got[i][1].pop(sub, None)
        else:
            got[i][1][sub] = g.on_step(float(value)) if g.sort == "number" else value
        edit = (i, sub, got[i][1].get(sub))
        return self._set({name: got}, path if g.sort == "number" and value is not None else "", fitting=edit)

    @staticmethod
    def _fittings(sp):
        """Match by kind, wall and occurrence on that wall, independent of other fittings."""
        keys = [(sort, own.get("wall")) for sort, own, _ in entries(sp, "body_places")]
        return [(key, keys[:i].count(key)) for i, key in enumerate(keys)]

    def _fit_each(self, old, edits):
        target = Page(old)
        there = {key: i for i, key in enumerate(self._fittings(old))}
        indices = [there.get(key) for key in edits[0]]
        for index, sub, value in edits[1:]:
            if index is None:
                # The new door follows this truck's own doors, however many it has.
                indices.append(len(entries(target.sp, "body_places")))
                ok = target.add("body_places", value)
            elif sub:
                i = indices[index]
                if i is None:
                    continue
                ok = target.choose(f"body_places.{i}.{sub}", value)
            else:
                i = indices.pop(index)
                if i is None:
                    continue
                ok = target.take("body_places", i)
                indices = [j - 1 if j is not None and j > i else j for j in indices]
            if not ok:
                raise ValueError(target.said[0])
        return target.sp

    def add(self, name: str, option: str) -> bool:
        why = self.why_not(name, option)
        if why:
            self.said = [why]
            return False
        return self._set({name: _listed(self.sp, name) + [option]}, fitting=(None, "", option))

    def take(self, name: str, i: int) -> bool:
        got = _listed(self.sp, name)
        return self._set({name: got[:i] + got[i + 1:]}, fitting=(i, "", None))

    def sub_value(self, path: str):
        name, i, sub = path.split(".")
        _id, own, o = entries(self.sp, name)[int(i)]
        g = next(g for g in o.fields if g.id == sub)
        return own.get(sub, None if g.sort in ("number", "text") else g.ids()[0] if g.sort == "one" else ()), g

    # ---- paint
    def paint(self, p: dict, step: str = "") -> None:
        self._set({"paint": dict(p)}, step)

    def set_paint(self, step: str = "", **words) -> None:
        """Single words of the paint (``tasks/0883/PAINT-API.md``); None or "" = as if it was never said."""
        p = {**self.sp["paint"], **words}
        self._set({"paint": {k: v for k, v in p.items() if v not in (None, "")}}, step, paint_keys=words)

    def in_scheme(self, s: str) -> dict:
        """This vehicle in a paint scheme; its colours are the ones there are, or what is seen on the road. Names, parts, logo and wear stay."""
        old = self.sp["paint"]
        if s == old.get("scheme"):
            return self.sp
        new = paint.random_paint(self.sp.get("seed", 0), self.sp, held=(s,))
        n = SCHEME_COLOURS.get(s, 0)
        keep = {k: old[k] for k in ("c1", "c2", "c3")[:n] if old.get(k) and s not in ("contractor", "municipal", "rescue", "utility", "rental")}
        lettered = s in ("letters", "rental", "old", "municipal", "rescue") and not old.get("name") and not old.get("kit")
        return {**self.sp, "paint": {**{k: v for k, v in new.items() if k in ("scheme", "c1", "c2", "c3") or lettered and k in ("name", "number")}, **keep,
                                     **{k: v for k, v in old.items() if k not in ("scheme", "c1", "c2", "c3")}}}

    def scheme(self, s: str) -> None:
        self._set({"paint": self.in_scheme(s)["paint"]}, paint_keys=("scheme", "c1", "c2", "c3"))

    def colour(self, which: str, value: str) -> None:
        self.set_paint(which, **{which: value})

    def name(self, company: str) -> None:
        """An invented company's name on it; the user's own logo goes, there is one place for both."""
        self.set_paint(name=company, **({"kit": None, "logo_at": None, "logo_size": None} if company else {}))

    def logo(self, kit: str) -> None:
        """The logo of a brand kit on it, in any paint; "" = none."""
        if kit:
            self.set_paint(kit=kit, name=None, logo_at=self.sp["paint"].get("logo_at") or ["side"])
        else:
            self.set_paint(kit=None, logo_at=None, logo_size=None)

    def logo_on(self, where: str) -> None:
        """Put the logo there, or take it away; the last one stays."""
        got = self.logo_at()
        got = [w for w in got if w != where] if where in got else [*got, where]
        if got:
            self.set_paint(logo_at=got)

    def logo_at(self) -> list:
        return logo_places(self.sp)

    def wear(self, w: str) -> None:
        """One word for how it looks after its work; "" = only the dirt that is chosen."""
        if w not in paint.WEAR:
            self.set_paint(wear=None)
            return
        t = paint.worn(w, self.sp)
        self._set({"paint": t["paint"], "dirt": t["dirt"]}, paint_keys=("wear",))

    # ---- what a body has of its own (task 0894b)
    @property
    def body(self):
        """The body's module, or None."""
        return paint.body_of(self.sp)

    def painted(self) -> dict:
        """{word: label} of what has a colour of its own on this body: {"vessel": "Drum"}."""
        return dict(getattr(self.body, "painted", None) or {})

    def ready(self) -> tuple:
        """The body's ready paints."""
        return tuple(getattr(self.body, "ready", ()) or ())

    def in_ready(self, key: str) -> dict:
        """This vehicle in one of them."""
        r = next(r for r in self.ready() if r.id == key)
        return spec.change(self.sp, **{"body_" + k: v for k, v in r.choose.items()}, paint={**r.paint, **{k: v for k, v in self.sp["paint"].items() if k in LOGO and v}})

    def take_ready(self, key: str) -> None:
        """One of them; the user's own logo stays on."""
        r = next((r for r in self.ready() if r.id == key), None)
        if r is not None:
            old = self.sp["paint"]
            self._set({**{"body_" + k: v for k, v in r.choose.items()}, "paint": {**r.paint, **{k: old[k] for k in LOGO if old.get(k)}}})

    def is_ready(self) -> str:
        """The label of the ready paint it wears now, "" = its own."""
        pt = {k: v for k, v in self.sp["paint"].items() if k not in LOGO}
        return next((r.label for r in self.ready() if r.paint == pt and all(spec.value(self.sp, "body_" + k) == v for k, v in r.choose.items())), "")

    def places(self) -> dict:
        """{id: words}: where a logo can go on this vehicle."""
        return places_of(self.sp)

    # ---- random
    def lock(self, name: str) -> None:
        self.locks ^= {name}

    def ids_of(self, heading: str) -> set:
        if heading == PAINT:
            return {"paint"}
        return {f.id for g, fs in groups_of(self.sp) if g == heading for f in fs} | ({"dirt"} if heading == DIRT else set())

    def lock_group(self, heading: str) -> None:
        """All rows of a group locked, or all free when they were."""
        ids = self.ids_of(heading)
        self.locks = self.locks - ids if ids <= self.locks else self.locks | ids

    def random(self, seed: int, heading: str = "", mine=(), all_: bool = False) -> None:
        """Another one at random, but for what is locked. ``heading``: only this group. ``mine``: the user's own vehicles, for ``self.mine``. ``all_``: every
        vehicle of the row; else the one that is changed, and the others stay."""
        try:
            self._random(seed, heading, mine, all_)
        except Locked as exc:
            self.said = [str(exc)]

    def _random(self, seed, heading, mine, all_):
        if self.train and not heading and not self.one:
            return self._random_train(seed, mine)
        if all_ and len(self.row) > 1:
            return self._random_row(seed, mine)
        if self.held(self.at):
            raise ValueError("It is locked as it is: press the lock beside its name first")
        state, new, sp = self.sp.get("state"), None, self.sp
        if heading:
            for k in range(8):                                           # (a press that changes nothing would look broken)
                got = {**another_group(sp, heading, seed + 7919 * k, self.locks), "state": state}
                if got != sp and not (self.at and not self.train and combo.why_not(self.whole, self.at, got)):
                    new = got
                    break
            if new is None:
                self.said = ["Nothing else fits here now: unlock something, or change it by hand"]
                return
            ids, was = self.ids_of(heading), self.whole
            try:
                _check_locks(sp, new, self.locks)
                self.sp = new
            except ValueError as exc:                                    # (a train would not hold together any more)
                self.said = [str(exc)]
                return
            now, self.whole = self.whole, was
            self._mark()
            self.whole = now
            self.touched.update({n: new.get(n) for n in ids | set(new) if new.get(n) != sp.get(n) and n not in ("made", "seed", "trailer")})
            self.said = []
            return
        whole, at = self._thrown(self.whole, self.at, seed, mine)
        self._mark()
        self.touched, self.own = {ALL: True}, ""                         # another vehicle: "Save over" would write it over the one before
        self.whole, self.said = whole, []
        self.at = min(at, len(self.row) - 1)

    def _random_train(self, seed: int, mine) -> None:
        """Another train, by what it is for."""
        new = None
        if self.mine == "ONLY" or self.mine == "HALF" and spec.draw(seed, "half mine") < .5:
            new = another_of(mine, self.whole, seed, {"group"})
            if new is None and self.mine == "ONLY":
                raise ValueError("None of your own vehicles is a train: save one first with Save as mine…")
        state = self.whole.get("state", "AUTO")
        new = new or train_uses.random_train(seed, self.use if train_uses.use(self.use) else "")
        new = combo.mapped(new, lambda q: {**q, "state": state})
        self._check_row(new)
        self._train_is(new, 0)
        self.own = ""

    def _check_row(self, whole):
        row = combo.row(whole)
        for i, (sp, locks) in enumerate(zip(self.row, self._locks)):
            if not locks - {"group"}:
                continue
            if i >= len(row) or ALL in locks and combo.alone(row[i]) != combo.alone(sp):
                raise Locked("A vehicle in this row is locked. Leave it in place")
            _check_locks(sp, row[i], locks)

    def _random_row(self, seed: int, mine) -> None:
        if all(self.held(i) for i in range(len(self.row))):
            raise ValueError("All of them are locked as they are: press the lock beside a name first")
        whole = self.whole
        for i in range(len(self.row)):
            if not self.held(i):
                whole, _i = self._thrown(whole, i, f"{seed} {i}" if i else seed, mine)
        self._mark()
        self.touched, self.own = {ALL: True}, ""
        self.whole, self.said = whole, []

    def _thrown(self, whole: dict, at: int, seed, mine) -> tuple:
        """(the whole with another one at that place, at random; the others as they are, ``at``). ``ValueError`` when nothing else fits."""
        r = combo.row(whole)
        sp, locks, was = r[at], self._locks[at] if at < len(self._locks) else {"group"}, self.at
        locks, state = locks - {ALL}, whole.get("state")
        behind, why = sp.get("trailer"), ""
        for k in range(24):
            s = seed if not k else _number(seed, k)
            new = None
            if self.mine == "ONLY" or self.mine == "HALF" and spec.draw(s, "half mine") < .5:
                new = another_of([m for m in mine if at == 0 or spec.trait(m, "hitch") is not None], sp, _number(s), locks)
                if new is None and self.mine == "ONLY":
                    raise ValueError("None of your own vehicles is of this type: save one first with Save as mine…")
            if new is None:
                more = {"body": sp.get("body")} if at == 0 and isinstance(behind, dict) else {}
                new = another(sp, _number(s), locks, self.use if at == 0 else "", self.place if at == 0 else "", more)
            if isinstance(behind, dict) or at:
                new = {**combo.alone(new), **({"trailer": behind} if isinstance(behind, dict) else {})}
                new = combo._up(new) if at else new
            new = {**new, "state": state}
            if at == 0 and isinstance(behind, dict) and not self.held(1) and spec.problems(new):
                new = (combo.again(combo.alone(new), behind) or (new,))[0]
            got = combo.nest([*r[:at], *combo.row(new)])
            if self.one:
                got = combo.alone(got)
            bad = spec.problems(got)
            if not bad:
                got = combo.settled(got)
                self._check_row(got)
                return got, was
            why = why or bad[0]
        raise ValueError(f"Nothing else at random fits the others now: {why[:1].lower() + why[1:]}")

    # ---- several at once
    def for_vehicle(self, old: dict) -> dict:
        """What a vehicle becomes when several are changed at once: what was chosen here, everything, or one group of it (``give``).
        ``ValueError`` when one cannot."""
        if len(self.change) < 2 or spec.design_of(old) is None or self.give == ALL or not self.give and ALL in self.touched:
            return dict(self.whole if len(self.change) < 2 else combo.alone(self.whole))
        words = {n: self.sp.get(n) for n in self.ids_of(self.give)} if self.give else self.touched
        mine = {n: v for n, v in words.items() if n in ("paint", "dirt", "state") or spec.field_of(old, n) is not None}
        if self.give:                                                    # (a body's own choices come along with the body)
            mine.update({n: v for n, v in words.items() if n not in mine and spec.field_of({**old, **mine}, n) is not None})
        if "paint" not in mine:
            patch = {n[6:]: v for n, v in words.items() if n.startswith("paint.")}
            if patch:
                mine["paint"] = {n: v for n, v in {**old["paint"], **patch}.items() if v is not None}
        new = settled(spec.change(old, **mine))[0] if mine else dict(old)
        if "fittings" in words and "body_places" not in mine and spec.field_of(new, "body_places"):
            new = self._fit_each(new, words["fittings"])
        return new
