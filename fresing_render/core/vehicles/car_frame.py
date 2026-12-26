"""What a car can be: its type, wheels, signs, what it carries (task 0836e3; no Blender). A car is as long as it is sold, so this is small: a type (``car_types/<id>.py``: a
table ``car_kit.Car`` and a line ``MODULE = car("saloon", …)``), wheels, one thing on the roof, a sign, a tow ball, and the slots of ``slots.py``."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable, Optional

import numpy as np

from . import car_kit as K, kit, slots as SL
from .car_slots import slots_of
from .kit import Axle
from .modular import Clash, Frame, Module, Piece, Shelf, Values, first, joined, plain_number, small, strange, values
from .spec import Design, Field, Option, Size
from .truck_frame import Shape                                                      # noqa: F401 - ``car_base`` takes it from here

SIGNS = (("none", "As sold"), ("taxi", "Taxi"), ("school", "Driving school"))
DOORS = (("closed", "Closed"), ("driver", "Driver's door open"), ("all", "All doors open"), ("tailgate", "Tailgate or boot open"))
BUDGET = {"cab": (145000, 48500, 9000), "wheel": (9000, 2200, 500), "thing": (6000, 1200, 200), "part": SL.LIMIT}       # triangles: close, near, light ("cab" = the car itself)
FAR = {"cab": 120, "wheel": 28, "thing": 12, "part": 0}
BEHIND = .13                                             # how far a tow ball stands out behind the car
HITCH = .39                                              # its middle above the road


@dataclass(frozen=True)
class CarType(Module):
    """A car = a design of the kind "car", ``car_<id>``. ``car`` = its table of numbers."""
    car: Optional[K.Car] = None
    distant: Optional[Callable] = None
    rims: tuple = ()                    # of ``car_kit.RIMS``, the usual one first
    sign: str = "none"                  # what a new one has
    offered: bool = False
    colour: str = "RAL 9006"
    about: str = ""
    often: float = 1.0
    carries: tuple = ("bars", "box", "ball")        # what can be put on it
    slots: tuple = ()
    hinges: object = field(default_factory=dict)
    stands: Callable = None
    role = "car"


@dataclass(frozen=True)
class Thing(Module):
    """Something put on a car. ``where``: sign | roof | rear."""
    where: str = "roof"
    high: float = 0.0                   # above the roof
    role = "thing"


def car(i: str, label: str, c: K.Car, **more) -> CarType:
    """A type from its table."""
    K_ = dict(rims=(c.rim, *(r for r in ("alloy", "five", "steel") if r != c.rim)))
    return CarType(i, label, lambda v: K.make_of(c, v), car=c, distant=lambda v: K.distant_of(c, v), hinges=K.hinges_of(c), stands=opened, slots=slots_of(c, ("car", "old" if c.old else "now")), **{**K_, **more})


def opened(v) -> dict:
    """What stands open: {"door_fl": 1.0}."""
    return {n: 1.0 for n, when in K.OPEN.items() if v.doors in when}


FACTS = {"tyre_r": "the tyre's outer radius", "tyre_w": "its width", "rim_r": "the rim's radius", "rim": "one of ``car_kit.RIMS``", "power": "engine or battery", "doors": "which stand open", "roof_line": "((x, z at the middle), …) of the roof, from front to rear",
         "roof_edge": "((x, y, z), …) where a bar stands on it, left", "wheelbase": "metres", **SL.FACTS}
SHELF = Shelf(("car_base", "car_fit", "car_parts", "car_types"), FACTS)
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def car_of(sp: dict) -> CarType:
    return module("car", sp["design"][len("car_"):])


def designs() -> list:
    """The types as designs of the kind "car"."""
    return [Design("car_" + t.id, t.label, "car", lambda sp: FRAME.layout(sp).size(), make, version=t.version, weight=t.often, offered=t.offered, colour=t.colour, about=t.about, waist=lambda sp: car_of(sp).car.lamp[0][2],
                   couplings=lambda sp: FRAME.layout(sp).coupling(), fields=(), frame=FRAME) for t in sorted(modules("car"), key=lambda t: t.id)]


@lru_cache(None)
def _fixed(i: str) -> tuple:
    t = module("car", i)
    two = len(t.car.doors) == 1
    signs = sorted(SIGNS, key=lambda q: q[0] != t.sign)
    out = [Field("sign", "Used as", tuple(Option(n, l, 1.0 if n == t.sign else {"none": .3, "taxi": 0 if two else .03, "school": .015}[n]) for n, l in signs if not (two and n == "taxi")), True, "Car")]
    have = [m for m in modules("thing") if m.where == "roof" and m.id in t.carries]
    if have:
        out.append(Field("on_roof", "On the roof", (Option("none", "Nothing", 14), *(Option(m.id, m.label, m.weight) for m in have)), True, "On the roof"))
    if "ball" in t.carries:
        out.append(Field("tow", "Tow ball", (Option("none", "None", 5), Option("ball", "Tow ball", 1)), True, "Outside"))
    last = [Field("rim", "Rims", tuple(Option(r, dict(K.RIMS)[r], 3.0 if k == 0 else 1.0) for k, r in enumerate(t.rims)), True, "Wheels"),
            Field("doors", "Doors", tuple(Option(n, l, float(n == "closed")) for n, l in DOORS), True, "Condition")]
    return tuple(out), tuple(last)


def fields(sp: dict) -> tuple:
    head, last = _fixed(sp["design"][len("car_"):])
    return (*head, *SL.fields(SHELF, car_of(sp), sp), *last)


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole car as one model."""
    lay = FRAME.layout(sp)
    return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)


class Layout:
    """One car worked out."""
    def __init__(self, sp: dict):
        self.sp, self.clashes = sp, []
        fs = fields(sp)
        self.f = {f.id: f for f in fs}
        for f in fs:
            v = sp.get(f.id)
            if v is not None and not f.takes(v):
                self.clash(f"{f.label}: '{strange(f, v)}' is not known", f.id)
        self.type = t = car_of(sp)
        self.c = c = t.car
        self.form = _form(t.id)
        self.parts = SL.Fits(self, t, self.shell_values(), SHELF)
        self.rear, self.front = self.c.more.get("ends", (round(float(self.form.rear), 4), round(float(self.form.front), 4)))        # (``ends``: bumpers that stand out)
        self.top = round(float(self.form.top) + c.ride, 4)
        self.axle_z = round(c.tyre[0] - .012, 4)                       # (it stands on a flattened tyre)
        self.things = [m for m in (module("thing", i) for i in (self.one("sign"), self.one("on_roof"), self.one("tow"))) if m]
        ids = {m.id for m in self.things}
        if "box" in ids and ids & {"taxi", "school"}:
            self.clash(f"The roof box lies where the {'taxi' if 'taxi' in ids else 'driving school'} sign stands", "on_roof", "sign")
        for g, own, _e in self.parts.needs():
            for tag, why in g.needs:
                if (tag[1:] in ids) if tag.startswith("-") else tag not in ids:
                    self.clash(why, *own)

    def one(self, i: str) -> str:
        """The option chosen, or the first when there is none that is known."""
        f, v = self.f.get(i), self.sp.get(i)
        return "" if f is None else v if v is not None and f.takes(v) else first(f)

    def own(self, prefix: str, m) -> dict:
        got = {f.id: self.sp.get(f"{prefix}_{f.id}") for f in m.fields}
        return {f.id: got[f.id] if got[f.id] is not None and f.takes(got[f.id]) else first(f) for f in m.fields}

    def clash(self, text: str, *names, entry=None) -> None:
        self.clashes.append(Clash(text, names, entry))

    def value(self, name: str):
        return self.sp.get(name)

    def listed(self, name: str) -> list:
        return []

    def shell_values(self) -> Values:
        return Values(self.type, {"power": self.c.power[0], "doors": self.one("doors") or "closed"})

    def facts(self) -> dict:
        r, w, rim = self.c.tyre
        return {"tyre_r": r, "tyre_w": w, "rim_r": rim, "rim": self.one("rim"), "power": self.c.power[0], "doors": self.one("doors"), "wheelbase": self.c.wb, "roof_line": _roof(self.type.id)[0], "roof_edge": _roof(self.type.id)[1]}

    def coupling(self) -> dict:
        own = self.parts.couplings()
        return {**own, "ball": (round(self.rear - BEHIND + .03, 4), 0.0, HITCH)} if self.one("tow") == "ball" else own

    def size(self) -> Size:
        c, rear = self.c, self.rear - (BEHIND if self.one("tow") == "ball" else 0)
        top = self.top + max([0.0] + [m.high for m in self.things])
        return Size(round(rear, 4), self.front, round(2 * K.v_half(c), 4), round(top, 4))

    def axle_list(self) -> list:
        c = self.c
        y = round(c.track - c.tyre[1] / 2 + .012, 4)
        driven = {"front": (True, False), "rear": (False, True), "four": (True, True)}[c.more.get("drive", "front")]
        return [Axle(x, y, c.tyre[0], c.tyre[1], {"L": a, "R": b}, steered=k == 0, driven=driven[k]) for k, (x, a, b) in enumerate(((0.0, "wheel_fl", "wheel_fr"), (-c.wb, "wheel_rl", "wheel_rr")))]

    def pieces(self) -> list:
        """The shapes and their places: the car first."""
        f = self.facts()
        out = self.parts.pieces(Piece(self.type, self.shell_values(), (0.0, 0.0, 0.0), kind="cab", shelf="car"))
        w = module("shape", "wheel")
        for a in self.axle_list():
            v = values(w, {}, f)
            out += [Piece(w, v, (a.x, a.y, self.axle_z), node=a.wheels["L"], kind="wheel", shelf="car"), Piece(w, v, (a.x, -a.y, self.axle_z), (-1, -1), node=a.wheels["R"], kind="wheel", shelf="car")]
        for m in self.things:
            out.append(Piece(m, values(m, {}, f), (self.rear, 0.0, 0.0) if m.where == "rear" else (0.0, 0.0, 0.0), kind="thing", shelf="car"))
        return out


@lru_cache(None)
def _form(i: str) -> K.CarForm:
    return K.CarForm(**module("car", i).car.form)


@lru_cache(None)
def _roof(i: str) -> tuple:
    """The roof as signs and bars need it: its middle line, and where a bar's feet stand."""
    f, c = _form(i), module("car", i).car
    a, b = f.cabin
    xs = np.linspace(a - .05, b + .10, 25)
    mid = K.f_z(f, xs, np.zeros(25))
    ys = np.linspace(.35, .75, 41)                                      # a foot stands where the roof has come down a hand from its middle
    q = K.f_z(f, np.full(41, a - .55), ys)
    low = q < float(K.f_z(f, [a - .55], [0.0])[0]) - .062
    y = c.more.get("rail_y", .56) if c.rails else float(ys[np.argmax(low)] if low.any() else ys[-1])
    edge = K.f_z(f, xs, np.full(25, y))
    return plain_number(np.stack([xs, mid], 1).tolist()), plain_number(np.stack([xs, np.full(25, y), edge], 1).tolist())


class CarFrame(Frame):
    shelf = SHELF
    limits = (BUDGET, FAR)
    most = (60000, 12000)                                   # normal, traffic: ``bake.model``
    order = ("tow", "on_roof", "rim", "doors", "sign")
    size_fields = ("on_roof", "tow")
    lead = ("sign",)
    prefixes = tuple(SL.SLOTS)

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        return Layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        return SL.unlike(name, b) if name in SL.SLOTS else 0.0

    def title(self, sp) -> str:
        t = car_of(sp)
        words = [small(dict(SIGNS)[sp["sign"]])] if sp.get("sign") not in (None, "none", t.sign) else []
        words += [small(o.label) for o in next((f.options for f in self.fields(sp) if f.id == "on_roof"), ()) if o.id == sp.get("on_roof") and o.id != "none"]
        return ", ".join([t.label, *words])


FRAME = CarFrame()


def _clear():
    for f in (_fixed, _form, _roof):
        f.cache_clear()
    SL.clear()
    FRAME.forget()


SHELF.changed.append(_clear)
