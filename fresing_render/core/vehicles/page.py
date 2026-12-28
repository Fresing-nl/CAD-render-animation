"""The page where a vehicle is chosen, without its window (task 0836g; no Blender): what is chosen now, what is locked, what gave way.

The page knows no type of vehicle by name. ``groups_of(page.sp)`` = the choices to draw, under the headings their kind gives them; each is drawn by
its ``sort``: ``"one"`` of a list, a ``"number"``, or ``"several"`` things that may have choices of their own. A **path** names one choice: ``"body"``,
or ``"left.0.litres"`` = the litres of the first thing on the left. ``choose(path, value)`` sets it; ``value`` None = automatic / the usual ones.
"""
from __future__ import annotations

import math

from .. import ral
from . import paint, spec, spots

ALL = "*"                          # in ``touched``: the whole vehicle, not single choices
SCHEME_COLOURS = {"white": 0, "one": 1, "contractor": 1, "cab": 2, "line": 3, "stripes": 3, "company": 2}
LOGO = ("kit", "logo_at", "logo_size")            # of the paint: the user's own logo, whatever the colours are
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
    if f.sort != "several":                                       # (what stands on a wagon, 0911: only said here)
        return ", ".join(str(e.get("model") or "a vehicle") for e in v or ()) or "nothing"
    got = [o.label for _i, _own, o in entries(sp, name) if o is not None]
    return ", ".join(got) if got else "nothing"


def scheme_label(sp: dict, s: str) -> str:
    """The name of a paint scheme on this vehicle: a trailer has no cab, there it is the frame."""
    t, _, more = paint.SCHEMES[s][0].partition(",")
    if sum(v[0].partition(",")[0] == t for v in paint.SCHEMES.values()) > 1:      # "New body, in primer" and "New body, bare aluminium"
        t = more.strip().capitalize()
    return t.replace("Cab", "Frame") if s == "cab" and spec.get(sp["kind"]).group == "trailer" else t


def colour_of(text: str) -> str:
    """"5010" -> "RAL 5010", "1a2b3c" -> "#1A2B3C"; "" = no colour the app knows."""
    got = ral.lookup(text)
    if got:
        return f"RAL {got[0]}"
    got = ral.parse_colour(text)
    return ral.rgb_to_hex(got[1]) if got else ""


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


def another(sp: dict, seed: int, locks=()) -> dict:
    """A vehicle at random in place of ``sp``. ``locks``: what stays – "group" (the type), "design", "paint", "dirt" and any choice by its id. What
    cannot be made with the locked choices gives way to them."""
    hold = {}
    k = spec.get(sp["kind"])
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
    for h in (hold, {n: v for n, v in hold.items() if n in ("group", "design", "dirt")}, {"group": k.group}, {"design": sp["design"]}):
        try:                                                           # nothing has all of it: the type and the design first
            new = spec.random_spec(seed, h)
            break
        except ValueError:
            continue
    if new is None:
        raise ValueError(spec.problems(sp)[0] if spec.problems(sp) else "There is no other vehicle to choose from")
    for i, v in kept.items():
        try:
            new = spec.change(new, **{i: v})
        except ValueError:                                              # (this one does not have that choice)
            pass
    if "paint" in locks:
        new["paint"] = dict(sp["paint"])
    return new


class Page:
    """What is chosen on the page. ``change``: names of the vehicles that are to become this one ([] = a new one is put down)."""

    def __init__(self, sp: dict, change=()):
        self.sp, self.change = sp, list(change)
        self.locks = {"group"}
        self.said: list = []                       # what gave way at the last choice, or why it cannot be
        self.touched: dict = {}                    # what the user chose himself, for several vehicles at once

    @property
    def group(self) -> str:
        return spec.get(self.sp["kind"]).group

    def pick_group(self, group: str) -> None:
        if group == self.group:
            return
        try:
            self.sp, self.said, self.touched = first(group), [], {ALL: True}
        except ValueError as exc:
            self.said = [str(exc)]

    def pick_design(self, design_id: str) -> None:
        d = spec.design(design_id)
        if d is None or d.id == self.sp["design"]:
            return
        if d.kind == self.sp["kind"]:                               # another look of the same sort: what fits stays
            self._set({"design": d.id})
        else:
            keep = {n: self.sp[n] for n in ("paint", "dirt", "state", "seed")}
            self.sp, self.said = spec.new(d.kind, design=d.id, **keep), []
        self.touched = {ALL: True}

    def _set(self, choices: dict) -> bool:
        try:
            self.sp, said = spec.change_said(self.sp, **choices)
        except ValueError as exc:
            self.said = [str(exc)]
            return False
        self.said = list(said)
        self.touched.update({n: self.sp.get(n) for n in choices})
        return True

    def choose(self, path: str, value) -> bool:
        """Set one choice. False = it cannot be: ``said`` says why, everything is as it was."""
        name, *rest = path.split(".")
        f = spec.field_of(self.sp, name)
        if not rest:
            if f is not None and f.sort == "number" and value is not None:
                value = f.on_step(float(value))
            why = spec.why_not(self.sp, name, value) if f is not None and f.sort == "one" and value in f.ids() else ""
            ok = self._set({name: value})
            if not ok and why:
                self.said = [why]
            return ok
        got = [[i, dict(own)] for i, own, _o in entries(self.sp, name)]
        i, sub = int(rest[0]), rest[1]
        o = f.option(got[i][0])
        g = next(g for g in o.fields if g.id == sub)
        if value is None:
            got[i][1].pop(sub, None)
        else:
            got[i][1][sub] = g.on_step(float(value)) if g.sort == "number" else value
        return self._set({name: got})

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
        return own.get(sub, None if g.sort == "number" else g.ids()[0] if g.sort == "one" else ()), g

    def paint(self, p: dict) -> None:
        self._set({"paint": dict(p)})

    def scheme(self, s: str) -> None:
        """A paint scheme; its colours are the ones there are, or what is seen on the road."""
        old = self.sp["paint"]
        new = paint.random_paint(self.sp.get("seed", 0), self.sp, held=(s,))
        n = SCHEME_COLOURS.get(s, 0)
        self._set({"paint": {**new, **{k: old[k] for k in ("c1", "c2", "c3", "kit")[:n] if old.get(k) and s != "contractor"}, **{k: old[k] for k in (*LOGO, *self.painted()) if old.get(k)}}})
        if self.sp["paint"].get("kit"):                                    # (no other firm's name beside the user's own)
            self.sp["paint"].pop("name", None)

    def colour(self, which: str, value: str) -> None:
        self._set({"paint": {**self.sp["paint"], which: value}})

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
        own = getattr(self.body, "logo_at", ()) or ()
        side = {"drum": "Drum"} if "drum" in own else {"side": "Sides"}
        truck = spec.design_of(self.sp).frame is not None and self.group == "truck"
        open_rear = "low_tail" in (getattr(self.body, "gives", ()) or ()) or "drum" in own             # a hopper, a chute: no plate for it there
        return {**side, **({"cab": "Doors"} if truck else {}), **({} if open_rear else {"rear": "Rear"}), **{k: spots.NAMES[k] for k in own if k != "drum"}, **({"flaps": spots.NAMES["flaps"]} if truck else {})}

    def logo(self, name: str) -> None:
        """The user's own logo (a brand kit's name) or a name he types; "" = none. The paint stays."""
        pt = {k: v for k, v in self.sp["paint"].items() if k not in ("kit", "name")}
        self._set({"paint": {**pt, **({"kit": name} if name else {})}})

    def logo_on(self, where: str) -> None:
        """Put the logo there, or take it away; the last one stays."""
        got = self.logo_at()
        got = [w for w in got if w != where] if where in got else [*got, where]
        if got:
            self._set({"paint": {**self.sp["paint"], "logo_at": got}})

    def logo_at(self) -> list:
        ok = self.places()
        got = self.sp["paint"].get("logo_at") or ("side",)
        return [w for w in dict.fromkeys("drum" if w == "side" and "drum" in ok else w for w in ((got,) if isinstance(got, str) else got)) if w in ok]

    def lock(self, name: str) -> None:
        self.locks ^= {name}

    def random(self, seed: int) -> None:
        """Another one at random, but for what is locked."""
        state = self.sp.get("state")
        self.sp, self.said, self.touched = another(self.sp, seed, self.locks), [], {ALL: True}
        self.sp["state"] = state

    def for_vehicle(self, old: dict) -> dict:
        """What a vehicle becomes when several are changed at once: only what was chosen here changes on it. ``ValueError`` when one cannot."""
        if ALL in self.touched or len(self.change) < 2 or spec.design_of(old) is None:
            return dict(self.sp)
        mine = {n: v for n, v in self.touched.items() if n in ("paint", "dirt", "state") or spec.field_of(old, n) is not None}
        return spec.change(old, **mine) if mine else dict(old)
