"""Many vehicles at once (task 0836g; no Blender): which vehicle stands where, from a way of standing, a number and a seed.

``plan(ask, ways, busy)`` answers with ``Put``s: a spec and its place on the map – the front axle's middle (x, y) and the direction it
drives in. The same seed gives the same vehicles on the same places; every place draws its own numbers, so a longer row leaves the first
ones as they were. How high the ground is there, and how it leans, is for ``blender/ops_vehicles.py``.

**The ways:** ``ROAD`` – along lanes, by the metres between two vehicles; ``QUEUE`` – nose to tail back from a gate; ``BAYS`` – in parking
bays beside a line; ``YARD`` / ``TRACKS`` – cuts of wagons in rows, on the scene's own tracks. A quay is a set of ready bays (``quay_rows``). Heavy vehicles take the outer lane of a road that has more than one.
"""
from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass

import numpy as np

from . import bus_uses, paint, spec, truck_uses

WAYS = {"ROAD": "Along a road", "QUEUE": "Queue at a gate", "BAYS": "In parking bays", "QUAY": "On the quay", "YARD": "Wagons in rows", "TRACKS": "Wagons on the tracks"}
RAILS = ("YARD", "TRACKS")         # task 0905g: standing wagons (``rail_stand.py``)
MOST = 500
HEAVY = ("truck", "trailer", "machine", "bus")
ROOM = .25                         # m between two vehicles beside each other at the least
TRIES = 24
FEW = 4                            # bodies of one type of van among many: each takes up to half a minute, once per PC; colours, plates and dirt differ
FEW_BUSES = 24                     # builds one wish draws its buses from: 120 of them need 890 pieces, twice what trucks do; paint, dirt and plate differ
LOOKS = 120                        # different vehicles one wish draws from: 500 each of its own shape take a minute to place and two to shuffle
# metres; ``only``: the groups of vehicles, () = all there are but loose trailers
DEFAULTS = {"way": "ROAD", "seed": 1, "number": 10, "gap": 40.0, "filled": .8, "bay": 3.5, "angle": 90.0, "other_side": False,
            "only": (), "design": "", "scheme": "", "colour": "", "kit": "", "dirt": None, "line": (), "z": 0.0, "deep": 18.0, "road": "",
            "tracks": 4, "apart": 4.5, "wagons": "goods"}
PARKED, DRIVING, WAITING = "OFF", "DRIVING", "BRAKING"


@dataclass(frozen=True)
class Put:
    i: int                          # its place in the set: the same after a shuffle
    spec: dict
    x: float
    y: float
    heading: float
    frame: object = None            # its whole place, 4 x 4: on rails; None = on the ground there


@dataclass(frozen=True)
class Bay:
    x: float                        # the middle of its open side
    y: float
    inward: float                   # radians: the way a vehicle drives in nose first
    deep: float
    wide: float


def ask(**kw) -> dict:
    """A whole set of wishes; what is not known is refused."""
    bad = set(kw) - set(DEFAULTS)
    if bad:
        raise ValueError(f"no such wish: {', '.join(sorted(bad))}")
    return {**DEFAULTS, **kw}


def write(a: dict) -> str:
    return json.dumps({k: v for k, v in a.items() if DEFAULTS.get(k, "-") != v}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def read(text: str) -> dict:
    try:
        d = json.loads(text)
    except (TypeError, ValueError):
        d = {}
    return {**DEFAULTS, **(d if isinstance(d, dict) else {})}


def groups() -> list:
    """The groups with a design on offer, in the page's order."""
    return [g for g in spec.GROUPS if spec.kinds(g, offered=True)]


# --------------------------------------------------------------------------------------------- which vehicle
def _hold(a: dict, only=None) -> dict:
    h = {}
    if a["design"]:
        h["design"] = a["design"]
    else:
        h["group"] = tuple(only if only is not None else a["only"] or [g for g in groups() if g != "trailer"])
    if a["scheme"]:
        h["scheme"] = a["scheme"]
    if a["colour"]:
        h["colours"] = (a["colour"],)
    if a["kit"]:
        h["kit"], h["scheme"] = tuple(a["kit"]) if not isinstance(a["kit"], str) else (a["kit"], "", ""), "company"
    if a["dirt"] is not None:
        h["dirt"] = a["dirt"]
    return h


def _held(hold: dict | None, n: str):
    v = (hold or {}).get(n)
    return None if v is None else tuple(v) if isinstance(v, (list, tuple, set)) else (v,)


def few(sp: dict, seed: int, hold: dict | None = None) -> dict:
    """The same van with one of the few bodies its type has among many (each body has a shape of its own that takes long; a truck's cab has not)."""
    d = spec.design_of(sp)
    if d.frame is None or spec.get(sp["kind"]).group != "van":
        return sp
    out = spec.random_spec(1000 + int(spec.draw(seed, "body") * FEW), {"design": d.id})
    out.update({k: sp[k] for k in ("seed", "plate", "dirt", "state") if k in sp})
    return _painted(out, seed, hold)


def _painted(sp: dict, seed: int, hold) -> dict:
    sp["paint"] = paint.random_paint(seed, sp, _held(hold, "scheme"), _held(hold, "colours"), _held(hold, "kit"))
    return sp


@functools.lru_cache(maxsize=8 * LOOKS)
def _look(n: int, hold: str) -> str:
    return json.dumps(spec.random_spec(2000 + n, json.loads(hold)))


def one_of(seed: int, hold: dict) -> dict:
    """One of the ``LOOKS`` vehicles these wishes have, in the paint, dirt and plate of its own number. Shuffled, a set takes from the same ones."""
    sp = json.loads(_look(int(spec.draw(seed, "look") * LOOKS), json.dumps(hold)))
    if spec.get(sp["kind"]).group == "bus" and sp.get("use"):
        n = int(spec.draw(seed, "bus") * FEW_BUSES)
        return bus_uses.dress_again(seed, json.loads(_look(n, json.dumps({**hold, **({} if "design" in hold else {"group": "bus"})}))), hold)
    if sp.get("use"):
        return truck_uses.dress_again(seed, sp, hold)
    sp["seed"] = seed
    if "plate" in sp:
        sp["plate"] = paint.plate_text(seed)
    if "dirt" not in hold:
        sp["dirt"] = round(.05 + .75 * spec.draw(seed, "dirt") ** 1.8, 2)
    return few(_painted(sp, seed, hold), seed, hold)


def draw(a: dict, i: int, state: str, fits=None, only=None):
    """The vehicle of place ``i``; ``fits(size)`` says whether it may stand there: the next number is tried when not. None = none does."""
    hold = _hold(a, only)
    for t in range(TRIES):
        seed = int(spec.draw(a["seed"], "place", i, t) * 2 ** 31)
        sp = one_of(seed, hold)                                        # (ValueError: nothing is held that there is)
        if fits is None or fits(spec.design_of(sp).size(sp)):
            sp["state"] = state
            return sp
    return None


def state_of(a: dict) -> str:
    """Their lamps, by how they stand."""
    return PARKED if a["way"] in ("BAYS", "QUAY", *RAILS) else WAITING if a["way"] == "QUEUE" or a["gap"] <= 4 else DRIVING


def nothing(a: dict) -> str:
    """Why no vehicle can be drawn with these wishes ("" = it can)."""
    if a["way"] in RAILS:
        from . import train_uses
        return "" if train_uses.CUTS.get(a["wagons"]) and train_uses.table(train_uses.CUTS[a["wagons"]][1]) else "There are no such wagons yet"
    try:
        draw(a, 0, PARKED)
    except ValueError:
        return "There is no vehicle of this type yet – tick another one"
    return ""


# --------------------------------------------------------------------------------------------- lines
class Line:
    """A polyline by metres."""

    def __init__(self, pts):
        P = np.asarray(pts, float).reshape(-1, 2)
        keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]
        self.P = P[keep]
        self.s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))]

    @property
    def length(self) -> float:
        return float(self.s[-1])

    def at(self, s):
        """The point ``s`` metres along (straight on past both ends)."""
        s = float(s)
        if len(self.P) < 2:
            return self.P[0] if len(self.P) else np.zeros(2)
        i = int(np.clip(np.searchsorted(self.s, s, "right") - 1, 0, len(self.P) - 2))
        u = (self.P[i + 1] - self.P[i]) / (self.s[i + 1] - self.s[i])
        return self.P[i] + u * (s - self.s[i])

    def nearest(self, p) -> tuple:
        """(metres along, distance) of the nearest place on the line."""
        a, d = self.P[:-1], np.diff(self.P, axis=0)
        t = np.clip(((np.asarray(p, float) - a) * d).sum(1) / (d * d).sum(1), 0, 1)
        r = np.linalg.norm(a + d * t[:, None] - p, axis=1)
        i = int(np.argmin(r))
        return float(self.s[i] + t[i] * (self.s[i + 1] - self.s[i])), float(r[i])


def _stand_on(line: Line, front: float, size) -> tuple:
    """(x, y, heading) of a vehicle whose nose is ``front`` metres along the line: both ends of it on the line, as a vehicle in a bend."""
    axle = front - size.front
    p, q = line.at(axle), line.at(axle + min(-1.0, .62 * size.rear))
    d = p - q
    return float(p[0]), float(p[1]), math.atan2(d[1], d[0])


# --------------------------------------------------------------------------------------------- the ways
def road(a: dict, lanes: list) -> tuple:
    """``lanes`` = [(name, line in its driving direction, outer?)]. (puts, words)."""
    out, words = [], []
    several = any(not outer for _n, _l, outer in lanes)
    light = [g for g in (a["only"] or groups()) if g not in HEAVY and spec.kinds(g, offered=True)]
    if several and not a["design"] and not light:
        words.append("The inner lanes stay empty: heavy vehicles keep to the outer one")
    for k, (name, xy, outer) in enumerate(lanes):
        line = Line(xy)
        if line.length < 8 or not (outer or a["design"] or light):
            continue
        s = line.length - spec.draw(a["seed"], name, "first") * min(a["gap"], line.length / 2)
        for n in range(MOST - len(out)):
            i = 10000 * k + n                                          # each lane counts for itself: a longer one leaves the others alone
            sp = draw(a, i, state_of(a), None, None if outer else light)
            size = spec.design_of(sp).size(sp)
            if s - size.length < 0:
                break
            out.append(Put(i, sp, *_stand_on(line, s, size)))
            s -= size.length + a["gap"] * (.45 + 1.1 * spec.draw(a["seed"], i, "gap"))
    if len(out) >= MOST:
        words.append(f"Stopped at {MOST} vehicles")
    return out, words


def queue(a: dict, xy) -> tuple:
    """``xy``: from the tail towards the gate (its last point)."""
    line, out, s = Line(xy), [], 0.0
    for i in range(min(MOST, int(a["number"]))):
        sp = draw(a, i, WAITING)
        size = spec.design_of(sp).size(sp)
        out.append(Put(i, sp, *_stand_on(line, line.length - s, size)))
        s += size.length + 1.0 + 2.0 * spec.draw(a["seed"], i, "gap") ** 2
    over = s - line.length
    return out, [f"The queue is {s:.0f} m long, {over:.0f} m longer than the line you drew"] if over > 5 and line.length > 5 else []


def bays_beside(p, q, wide: float, angle: float = 90.0, other_side: bool = False, deep: float = 18.0) -> list:
    """The bays along the line from ``p`` to ``q``, on its left (or its right): each ``wide`` across. ``angle`` 0 = one behind the other
    along the line."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    L = float(np.linalg.norm(d))
    if L < 1e-6:
        return []
    u, side = d / L, -1.0 if other_side else 1.0
    n = np.array([-u[1], u[0]]) * side
    along = math.atan2(u[1], u[0])
    if angle < 1:
        pitch = deep + 1.0
        return [Bay(*(p + u * (k * pitch) + n * wide / 2), along, deep, wide) for k in range(int((L + 1.0) / pitch))]
    w = math.radians(angle)
    pitch = wide / math.sin(w)
    return [Bay(*(p + u * (k + .5) * pitch), along + side * w, deep, wide) for k in range(int(L / pitch + 1e-6))]


def bays(a: dict, places: list) -> tuple:
    """Vehicles in ``places`` (``Bay``s), as many as ``filled`` says; most nose first, some backed in."""
    ok = sorted(range(len(places)), key=lambda i: spec.draw(a["seed"], "taken", i))[:min(MOST, round(a["filled"] * len(places)))]
    out, small = [], 0
    for i in sorted(ok):
        b = places[i]
        sp = draw(a, i, PARKED, lambda z: z.width + ROOM <= b.wide and z.length <= b.deep + .5)
        if sp is None:
            small += 1
            continue
        z = spec.design_of(sp).size(sp)
        back = spec.draw(a["seed"], i, "backed in") < (.75 if spec.get(sp["kind"]).group in HEAVY else .3)
        at = .35 + .3 * spec.draw(a["seed"], i, "deep")               # m from the open side to the vehicle
        turn = b.inward + (math.pi if back else 0.0)
        m = at + (z.front if back else -z.rear)                       # the front axle this far in
        off = (spec.draw(a["seed"], i, "aside") - .5) * min(.4, max(0.0, b.wide - z.width - ROOM))
        c, s = math.cos(b.inward), math.sin(b.inward)
        out.append(Put(i, sp, b.x + c * m - s * off, b.y + s * m + c * off, turn + .03 * (spec.draw(a["seed"], i, "askew") - .5)))
    return out, [f"{small} of the bays are too small for these vehicles"] if small else []


def quay_rows(q, wide: float = 3.6) -> list:
    """The bays of a quay (``quay_place.Place``): along its back edge on both sides of the road, 10 m deep, nose to the fence."""
    y, out = -q.land + 12.0, []
    for lo, hi in ((-q.qx + 6.0, q.road_x - 7.0), (q.road_x + 14.0, q.qx - 6.0)):
        if hi - lo >= wide:
            out += bays_beside((lo, y), (hi, y), wide, 90.0, True, 10.0)
    return out


# --------------------------------------------------------------------------------------------- nothing through each other
def outline(x: float, y: float, heading: float, size, grow: float = 0.0) -> np.ndarray:
    c, s = math.cos(heading), math.sin(heading)
    q = np.array([(size.rear - grow, -size.width / 2 - grow), (size.front + grow, -size.width / 2 - grow),
                  (size.front + grow, size.width / 2 + grow), (size.rear - grow, size.width / 2 + grow)])
    return np.stack([x + c * q[:, 0] - s * q[:, 1], y + s * q[:, 0] + c * q[:, 1]], 1)


def touch(A: np.ndarray, B: np.ndarray) -> bool:
    """Do two convex outlines overlap?"""
    for P in (A, B):
        e = np.roll(P, -1, 0) - P
        for n in np.stack([-e[:, 1], e[:, 0]], 1):
            a, b = A @ n, B @ n
            if a.max() <= b.min() or b.max() <= a.min():
                return False
    return True


def clear(puts: list, busy=()) -> tuple:
    """(the puts that touch neither ``busy`` (outlines) nor one before them, how many went)."""
    kept, have = [], [np.asarray(b, float) for b in busy]
    box = [(b.min(0), b.max(0)) for b in have]
    for p in puts:
        A = outline(p.x, p.y, p.heading, spec.design_of(p.spec).size(p.spec), .05 if p.frame is None else -.3)      # (coupled wagons touch, in a bend their corners meet)
        lo, hi = A.min(0), A.max(0)
        if any((lo < h).all() and (hi > l).all() and touch(A, B) for (l, h), B in zip(box, have)):
            continue
        kept.append(p)
        have.append(A)
        box.append((lo, hi))
    return kept, len(puts) - len(kept)


def plan(a: dict, ways: dict, busy=(), skip=()) -> tuple:
    """(puts, what there is to say). ``ways``: {"lanes": …} for ROAD, {"line": …} for QUEUE, {"bays": …} for BAYS and QUAY,
    {"tracks": lines of ``rail_stand``} for wagons. ``skip``: places
    that stay as they are."""
    why = nothing(a)
    if why:
        return [], [why]
    if a["way"] == "ROAD":
        got, words = road(a, ways.get("lanes") or [])
    elif a["way"] == "QUEUE":
        got, words = queue(a, ways["line"])
    elif a["way"] in RAILS:
        from . import rail_stand
        got, words = rail_stand.wagons(a, ways.get("tracks") or [])
    else:
        got, words = bays(a, ways.get("bays") or [])
    kept, gone = clear([p for p in got if p.i not in skip], busy)
    if gone:
        words.append(f"{gone} left out: something stands there already")
    return kept, words
