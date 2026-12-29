"""The page where a vehicle is chosen, without its window (tasks 0836g, 0883m; no Blender): what is chosen now, what is locked, what gave way.

The page knows no type of vehicle by name. ``groups_of(page.sp)`` = the choices to draw, under the headings their kind gives them; each is drawn by
its ``sort``: ``"one"`` of a list, a ``"number"``, ``"several"`` things that may have choices of their own, or a ``"text"`` he types. A **path** names one choice: ``"body"``,
or ``"left.0.litres"`` = the litres of the first thing on the left. ``choose(path, value)`` sets it; ``value`` None = automatic / the usual ones. ``back`` goes through the last ten.
"""
from __future__ import annotations

import math

from .. import ral
from . import paint, spec, spots, truck_uses

ALL = "*"                          # in ``touched``: the whole vehicle, not single choices
SCHEME_WORDS = {                    # what each colour of a scheme is on the vehicle (``paint.numbers``)
    "white": (), "one": ("Colour",), "contractor": ("Colour",), "cab": ("Cab", "Body"), "line": ("Colour", "Below", "Line"), "stripes": ("Colour", "Wide stripe", "Narrow stripe"),
    "company": ("Colour", "Below"), "broad": ("Colour", "Stripe", "Fine lines"), "fine": ("Colour", "Stripes"), "swoosh": ("Colour", "Below the swoosh", "Swoosh"),
    "diagonal": ("Colour", "Wide band", "Narrow band"), "fade": ("Front", "Rear"), "halves": ("Front half", "Rear half", "Slanting line"), "works": ("Colour",), "letters": ("Colour",), "old": ("Colour", "Lower part", "Lines"), "municipal": ("Colour",),
    "rescue": ("Colour", "Squares"), "utility": ("Colour", "Band"), "heavy": ("Colour", "Below", "Line"), "rental": ("Colour", "Band"), "primer": ("Cab", "Primer"), "bare": ("Cab",)}
SCHEME_COLOURS = {s: len(w) for s, w in SCHEME_WORDS.items()}
USUAL_COLOUR = {("municipal", "c1"): "RAL 2011", ("rescue", "c1"): "RAL 1026", ("utility", "c1"): "RAL 9016", ("rental", "c1"): "RAL 9016", ("primer", "c2"): "RAL 7035", ("old", "c3"): "RAL 1015"}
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
    return list(out.items())


def entries(sp: dict, name: str) -> list:
    """What a ``Several`` holds now, the usual things worked out: [(id, {its own choices}, its option)]."""
    f = spec.field_of(sp, name)
    got = [spec.entry(e) for e in spec.value(sp, name) or []]
    return [(i, own, f.option(i)) for i, own in (g for g in got if g is not None)]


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


def first(group: str) -> dict:
    """What the page starts with when a type is picked: its most common design, in the colour of its picture."""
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


def has_uses(group: str) -> bool:
    """Is there a table of what these vehicles are for (``truck_uses``)?"""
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


def _kept(new: dict, sp: dict, locks) -> dict:
    """``new`` with what is locked on ``sp``: all of it at once, else one after the other as far as this vehicle has it."""
    kept = {f.id: sp.get(f.id) for f in spec.fields(sp) if f.id in locks and spec.field_of(new, f.id) is not None}
    try:
        new = spec.change(new, **kept) if kept else dict(new)
    except ValueError:
        for i, v in kept.items():
            try:
                new = spec.change(new, **{i: v})
            except ValueError:                                          # (this one does not have that choice)
                pass
    if "paint" in locks:
        new["paint"] = dict(sp["paint"])
    if "dirt" in locks:
        new["dirt"] = sp["dirt"]
    return settled(new)[0]


def another_of(mine: list, sp: dict, seed: int, locks=()) -> dict | None:
    """One of the user's own vehicles at random, with a plate of its own; None when none of them is of the locked type or design."""
    ok = [m for m in mine if spec.design_of(m) is not None and ("group" not in locks or spec.get(m["kind"]).group == spec.get(sp["kind"]).group)
          and ("design" not in locks or m["design"] == sp["design"])]
    others = [m for m in ok if spec.write({**m, "seed": 0, "plate": ""}) != spec.write({**sp, "seed": 0, "plate": ""})] or ok
    if not others:
        return None
    new = dict(others[int(spec.draw(seed, "mine", len(others)) * len(others))])
    new["seed"] = seed
    if spec.get(new["kind"]).plates:
        new["plate"] = paint.plate_text(seed)
    return _kept(new, sp, locks)


def another(sp: dict, seed: int, locks=(), use: str = "", place: str = "") -> dict:
    """A vehicle at random in place of ``sp``. ``locks``: what stays – "group" (the type), "design", "paint", "dirt" and any choice by its id. What
    cannot be made with the locked choices gives way to them. ``use``, ``place``: what it is for and where it is seen (``truck_uses``)."""
    hold = {}
    k = spec.get(sp["kind"])
    if has_uses(k.group):
        hold.update({n: v for n, v in (("use", use), ("place", place)) if v})
    if "design" in locks:
        hold["design"] = sp["design"]
    elif "group" in locks:
        hold["group"] = k.group
    if "dirt" in locks:
        hold["dirt"] = sp["dirt"]
    if "paint" in locks:
        hold["scheme"] = sp["paint"].get("scheme", "white")
    kept = {f.id: sp.get(f.id) for f in spec.fields(sp) if f.id in locks}
    hold.update({i: v for i, v in kept.items() if spec.field_of(sp, i).sort == "one" and v is not None})
    new = None
    for h in (hold, {n: v for n, v in hold.items() if n in ("group", "design", "dirt", "use", "place")}, {n: v for n, v in hold.items() if n in ("group", "design", "dirt")},
              {"group": k.group}, {"design": sp["design"]}):
        try:                                                           # nothing has all of it: the type and the design first
            new = spec.random_spec(seed, h)
            break
        except ValueError:
            continue
    if new is None:
        raise ValueError(spec.problems(sp)[0] if spec.problems(sp) else "There is no other vehicle to choose from")
    return _kept(new, sp, locks)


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
    """What is chosen on the page. ``change``: names of the vehicles that are to become this one ([] = a new one is put down)."""

    def __init__(self, sp: dict, change=()):
        self.sp, self.change = sp, list(change)
        self.locks = {"group"}
        self.said: list = []                       # what gave way at the last choice, or why it cannot be
        self.touched: dict = {}                    # what the user chose himself, for several vehicles at once
        self.give = ""                             # several at once: "" = what was chosen here, ALL = everything, a heading = that group
        self.use = self.place = ""                 # what Random makes one for
        self.mine = "NO"                           # of ``MINE``: what Random takes
        self.own = ""                              # the file of the user's own vehicle this one was taken from
        self.past: list = []                       # up to ``BACK`` steps: (sp, touched, own)
        self._step = ""

    @property
    def group(self) -> str:
        return spec.get(self.sp["kind"]).group

    # ---- steps back
    def _mark(self, what: str = "") -> None:
        """Before a change. ``what``: a slider or a colour – pulling on at the same one is one step."""
        if not what or what != self._step:
            self.past = [*self.past, (self.sp, dict(self.touched), self.own)][-BACK:]
        self._step = what

    def _unmark(self) -> None:
        self.past, self._step = self.past[:-1], ""

    def back(self) -> bool:
        if not self.past:
            return False
        (self.sp, self.touched, self.own), self.past = self.past[-1], self.past[:-1]
        self.said, self._step = [], ""
        return True

    # ---- choosing
    def pick_group(self, group: str) -> None:
        if group == self.group:
            return
        try:
            new = first(group)
        except ValueError as exc:
            self.said = [str(exc)]
            return
        self._mark()
        self.sp, self.said, self.touched, self.own = new, [], {ALL: True}, ""

    def pick_design(self, design_id: str) -> None:
        d = spec.design(design_id)
        if d is None or d.id == self.sp["design"]:
            return
        if d.kind == self.sp["kind"]:                               # another look of the same sort: what fits stays
            if not self._set({"design": d.id}):
                return
        else:
            keep = {n: self.sp[n] for n in ("paint", "dirt", "state", "seed")}
            self._mark()
            self.sp, self.said = settled(spec.new(d.kind, design=d.id, **keep))
        self.touched, self.own = {ALL: True}, ""

    def put(self, sp: dict, own: str = "") -> bool:
        """A whole vehicle: one of the user's own, or a ready one. Its lamps stay as they are chosen here."""
        bad = spec.problems(sp)
        if bad:
            self.said = [bad[0]]
            return False
        self._mark()
        new, said = settled({**sp, "state": self.sp.get("state", "AUTO")})
        self.sp, self.said, self.touched, self.own = new, said, {ALL: True}, own
        return True

    def _set(self, choices: dict, step: str = "") -> bool:
        try:
            new, said = spec.change_said(self.sp, **choices)
        except ValueError as exc:
            self.said = [str(exc)]
            return False
        new, more = settled(new)
        self._mark(step)
        self.sp, self.said = new, [*more, *said]
        self.touched.update({n: self.sp.get(n) for n in choices})
        return True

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
            why = spec.why_not(self.sp, name, value) if f is not None and f.sort == "one" and value in f.ids() else ""
            ok = self._set({name: value}, path if slides else "")
            if not ok and why:
                self.said = [why]
            return ok
        got = [[i, dict(own)] for i, own, _o in entries(self.sp, name)]
        i, sub = int(rest[0]), rest[1]
        o = f.option(got[i][0])
        g = next(g for g in o.fields if g.id == sub)
        if g.sort == "text":
            value = g.tidy(value)
        if value is None:
            got[i][1].pop(sub, None)
        else:
            got[i][1][sub] = g.on_step(float(value)) if g.sort == "number" else value
        return self._set({name: got}, path if g.sort == "number" and value is not None else "")

    def add(self, name: str, option: str) -> bool:
        why = spec.why_not(self.sp, name, option)
        if why:
            self.said = [why]
            return False
        return self._set({name: [[i, dict(own)] for i, own, _o in entries(self.sp, name)] + [option]})

    def take(self, name: str, i: int) -> bool:
        got = [[j, dict(own)] for j, own, _o in entries(self.sp, name)]
        return self._set({name: got[:i] + got[i + 1:]})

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
        self.paint({k: v for k, v in p.items() if v not in (None, "")}, step)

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
        self._set({"paint": self.in_scheme(s)["paint"]})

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
            self._set({"paint": {**self.sp["paint"], "logo_at": got}})

    def logo_at(self) -> list:
        return logo_places(self.sp)

    def wear(self, w: str) -> None:
        """One word for how it looks after its work; "" = only the dirt that is chosen."""
        if w not in paint.WEAR:
            self.set_paint(wear=None)
            return
        t = paint.worn(w, self.sp)
        self._set({"paint": t["paint"], "dirt": t["dirt"]})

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

    def random(self, seed: int, heading: str = "", mine=()) -> None:
        """Another one at random, but for what is locked. ``heading``: only this group. ``mine``: the user's own vehicles, for ``self.mine``."""
        state, new = self.sp.get("state"), None
        if heading:
            for k in range(8):                                           # (a press that changes nothing would look broken)
                new = another_group(self.sp, heading, seed + 7919 * k, self.locks)
                if new != self.sp:
                    break
        elif self.mine == "ONLY" or self.mine == "HALF" and spec.draw(seed, "half mine") < .5:
            new = another_of(list(mine), self.sp, seed, self.locks)
            if new is None and self.mine == "ONLY":
                raise ValueError("None of your own vehicles is of this type: save one first with Save as mine…")
        if new is None:
            new = another(self.sp, seed, self.locks, self.use, self.place)
        self._mark()
        new = {**new, "state": state}
        if heading:
            self.touched.update({n: new.get(n) for n in self.ids_of(heading) | set(new) if new.get(n) != self.sp.get(n) and n not in ("made", "seed")})
        else:
            self.touched, self.own = {ALL: True}, ""                     # another vehicle: "Save over" would write it over the one before
        self.sp, self.said = new, []

    # ---- several at once
    def for_vehicle(self, old: dict) -> dict:
        """What a vehicle becomes when several are changed at once: what was chosen here, everything, or one group of it (``give``).
        ``ValueError`` when one cannot."""
        if len(self.change) < 2 or spec.design_of(old) is None or self.give == ALL or not self.give and ALL in self.touched:
            return dict(self.sp)
        words = {n: self.sp.get(n) for n in self.ids_of(self.give)} if self.give else self.touched
        mine = {n: v for n, v in words.items() if n in ("paint", "dirt", "state") or spec.field_of(old, n) is not None}
        if self.give:                                                    # (a body's own choices come along with the body)
            mine.update({n: v for n, v in words.items() if n not in mine and spec.field_of({**old, **mine}, n) is not None})
        return settled(spec.change(old, **mine))[0] if mine else dict(old)
