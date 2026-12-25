"""An engine, a gearbox, an electric drive by itself: on a stand, a pallet, in the hook (task 0896a). One kind of the vehicles' text, "driveline", made
from the same modules as the ones in a truck; the shape: ``designs/driveline_usual.py``. z = 0 the floor, x = 0 where the engine ends and the gearbox begins.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import truck_drive as TD
from .drivelines import boxes, engines
from .modular import Piece, joined, model_of, values
from .spec import Field, Kind, Option, Rule, Size
from .truck_frame import BUDGET as TRUCK, SHELF

ENGINES, BOXES = engines.MODULES, boxes.MODULES
DRIVEN = tuple(e.id for e in ENGINES if not e.unit)
GEARED = tuple(m.id for m in BOXES if not m.electric)
OTHERS = (*GEARED, "motor", "axle_motors", "treatment")
FIELDS = (
    Field("shown", "What", (*(Option(e.id, "Power electronics" if e.id == "electric" else e.label, 1) for e in ENGINES if e.id != "electric_axle"), *(Option(m.id, m.label, 1) for m in BOXES), Option("treatment", "Exhaust treatment", .5))),
    Field("with_it", "With it", (Option("none", "Nothing", 2), Option("gearbox", "The gearbox", 1), Option("coolers", "The coolers", 1), Option("all", "Gearbox and coolers", 1))),
    Field("box", "Which gearbox", (Option("usual", "The usual one", 1), *(Option(m.id, m.label, 0) for m in BOXES if not m.electric))),
    Field("on_box", "On the gearbox", (Option("none", "Nothing", 2), Option("pump", "Power take-off with a pump", 1), Option("transfer", "Transfer box", 1), Option("both", "Transfer box, power take-off", 0))),
    Field("support", "Stands", (Option("stand", "On a stand", 3), Option("pallet", "On a pallet", 2), Option("hook", "In the hook", 1), Option("none", "On nothing", 0))),
    Field("engine_colour", "Colour", TD.COLOURS.options), Field("engine_state", "Condition", TD.STATES.options),
)
BUDGET = {**TRUCK, "gearbox": (18000, 1800, 40), "support": (12000, 1500, 200), "treatment": (15000, 900, 24)}
BOX_ONLY = tuple(i for i in OTHERS if i not in GEARED)
RULES = (Rule({"shown": OTHERS}, {"with_it": ("gearbox", "coolers", "all")}, "Only an engine takes a gearbox and coolers with it"),
         Rule({"shown": OTHERS}, {"box": GEARED}, "Only an engine takes another gearbox with it"),
         Rule({"shown": ("fuel_cell", "electric")}, {"box": GEARED}, "An electric drive has its own gears"),
         Rule({"shown": (*BOX_ONLY, "fuel_cell", "electric")}, {"on_box": ("pump", "transfer", "both")}, "A power take-off and a transfer box go on a gearbox"),
         *(Rule({"shown": e.id}, {"box": tuple(i for i in GEARED if i not in e.boxes)}, f"This gearbox does not go behind this engine ({e.label})") for e in ENGINES if not e.unit and set(GEARED) - set(e.boxes)),
         *(Rule({"shown": DRIVEN, "with_it": w}, {"on_box": ("pump", "transfer", "both")}, "Without a gearbox there is nothing to put it on") for w in ("none", "coolers")))


def pieces(sp: dict) -> list:
    """The parts where they stand: the lowest of them as high over the floor as what it stands on asks for."""
    return list(_pieces(*(sp.get(f.id) for f in FIELDS)))


@lru_cache(64)
def _pieces(shown, with_it, box, on_box, support, colour, state) -> tuple:
    own = {"colour": colour, "condition": state, "tilt": 0.0, "rail": TD.RAIL, "lever": True, "under": False, "pump": on_box in ("pump", "both"), "transfer": on_box in ("transfer", "both")}
    e, out = SHELF.get("engine", shown), []
    gear = with_it in ("gearbox", "all")
    if e is not None:
        out.append(Piece(e, values(e, {}, {**own, "open": not gear, "transfer": False}), (0.0, 0.0, 0.0), kind="engine"))
        if gear:
            g = SHELF.get("gearbox", e.unit) or SHELF.get("gearbox", box) or SHELF.get("gearbox", e.boxes[0])
            out.append(Piece(g, values(g, {}, {**own, "open": False}), (0.0, 0.0, 0.0), kind="gearbox"))
        if with_it in ("coolers", "all"):
            ps = TD.pipes(TD.ports(e))
            fan = next(q for q in ps if q[0] == "fan")
            m = SHELF.get("shape", "cooling")
            z = (round(fan[3] - e.fan_r - .10, 4), round(fan[3] + e.fan_r + .06, 4))
            out.append(Piece(m, values(m, {}, {**own, "ports": ps, "fan_r": e.fan_r, "cooler_w": .84, "cooler_z": z, "cooler_x": 0.0}), (0.0, 0.0, 0.0), kind="cooling"))
    else:
        g = SHELF.get("gearbox", shown) or SHELF.get("shape", shown)
        out.append(Piece(g, values(g, {}, {**own, "open": True}), (0.0, 0.0, 0.0), kind="gearbox" if g.role == "gearbox" else shown))
    s = SHELF.get("support", support)
    V = np.concatenate([q.V for p in out for q in model_of(p, "near", False, BUDGET).parts])
    up = round(float(s.height - V[:, 2].min()), 4)
    posts, lifts, eyes = _posts(out, V), _lifts(out, V), not any(q[0].startswith("eye") for p in out for q in _ports(p))
    out = [Piece(p.module, p.v, (0.0, 0.0, up), kind=p.kind) for p in out]
    if support != "none":
        r = lambda ps: tuple((round(x, 4), round(y, 4), round(z + up, 4)) for x, y, z in ps)           # noqa: E731
        v = values(s, {}, {"posts": r(posts), "lifts": r(lifts), "eyes": eyes, "reach": (round(float(V[:, 0].min()), 3), round(float(V[:, 0].max()), 3), round(float(abs(V[:, 1]).max()), 3))})
        out.append(Piece(s, v, (0.0, 0.0, 0.0), kind="support"))
    return tuple(out)


def _ports(p) -> tuple:
    return TD.ports(p.module) if p.module.role in ("engine", "gearbox") else ()


def _low(V, x, half=.10) -> float:
    """How low the thing reaches round x, near its middle."""
    q = V[(abs(V[:, 0] - x) < half) & (abs(V[:, 1]) < .12)]
    return float((q if len(q) else V)[:, 2].min())


def _posts(ps, V) -> tuple:
    """Where it rests: on its feet, and where it has them on one side of its middle only, under its case at the other end too; without feet at the corners."""
    feet = [q[1:] for p in ps for q in _ports(p) if q[0].startswith("foot")]
    if not feet:
        x0, x1 = float(V[:, 0].min()), float(V[:, 0].max())
        y = float(abs(V[:, 1]).max()) * .62
        at = [(x0 + (x1 - x0) * f, s * y) for f in (.22, .78) for s in (1, -1)]
        out = []
        for x, yy in at:
            q = V[(abs(V[:, 0] - x) < .07) & (abs(V[:, 1] - yy) < .07)]
            out.append((x, yy, float((q if len(q) else V)[:, 2].min())))
        return tuple(out)
    if len({round(f[0], 2) for f in feet}) == 1:                      # a gearbox hangs from the engine at its front: a post under the bell's rim
        feet.append((-.03, 0.0, _low(V, -.03, .03)))
    return tuple(feet)


def _lifts(ps, V) -> tuple:
    """The eyes for the hook; without any two on top of the case."""
    eyes = [q[1:] for p in ps[:1] for q in _ports(p) if q[0].startswith("eye")]
    if len(eyes) >= 2:
        return tuple(eyes)
    x0, x1 = float(V[:, 0].min()), float(V[:, 0].max())
    out = []
    for f in (.30, .80):
        x = x0 + (x1 - x0) * f
        q = V[(abs(V[:, 0] - x) < .05) & (abs(V[:, 1]) < .10)]
        out.append((x, 0.0, float((q if len(q) else V)[:, 2].max()) + .050))
    return tuple(out)


@lru_cache(64)
def _size(*own) -> Size:
    V = np.concatenate([q.V for p in _pieces(*own) for q in _placed(p)])
    return Size(round(float(V[:, 0].min()), 3), round(float(V[:, 0].max()), 3), round(2 * float(abs(V[:, 1]).max()), 3), round(float(V[:, 2].max()), 3))


def _placed(p):
    from .modular import placed
    return placed(model_of(p, "near", False, BUDGET), p).parts


def size(sp: dict) -> Size:
    return _size(*(sp.get(f.id) for f in FIELDS))


def make(sp: dict, level: str = "near", split: bool = False):
    return joined(pieces(sp), [], level, split, BUDGET)


KINDS = (Kind("driveline", "Engine or gearbox by itself", "machine", FIELDS, weight=0, rules=RULES, plates=False),)
