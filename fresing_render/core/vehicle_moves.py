"""Ready moves of a vehicle (task 0884j): what a truck, a trailer or a van can do, read from its moving parts. No Blender.

A vehicle of the app says of every part that moves how it does (``kit.Door``: the hinge, how it turns or slides, how far). ``read`` turns that
into two lists of plain data:

* **axes** – one joint per moving part: value 0 = the shape at rest, ``far`` = open. Some parts get a second one (a tail lift folds out, then goes
  down), and the vehicle itself gets some (its air springs, an axle that lifts);
* **moves** – what the user sees: "Rear doors", "Tipping body". Each is a lead motion: a slider 0 … 100 % over one or more axes, each in its own part
  of the slider (the right door first, then the left), with named stops.

``TABLE`` says what belongs together, by the parts' names. A part no row knows is a move of its own under the name its module gives it: a new kind of
trailer needs a row here only for a better name, an order or stops. ``SEQUENCES`` are whole scenes made of ordinary steps; which one a vehicle is offered
follows from its moves. Hand-over note: tasks/0884/MOVES-API.md."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

ROTATE, SLIDE = "ROTATE", "SLIDE"
TURNS = 10                               # a drum, a reel: this many times round over its slider
AIR_UP, AIR_DOWN = 0.10, 0.07            # m at the rear axles: how far air springs lift and lower a trailer or a truck
AXLE_UP = 0.05                           # m: a lifted axle's wheels over the road (its mudguards stand 6 cm over the tyre)
LIFT_UNDER = 0.26                        # m: a tail lift's hinge under the bed while it is folded up
FLOOR = 0.01                             # m: a tail lift's underside stops this far over the road
PLATE = (0.05, 1.7)                      # m: a tail lift's plate lying flat: how far its underside is below the hinge, how far it reaches
NECK_FAR = 40.0                          # m: a neck that is off goes where the truck takes it; the slider shows the first metres


@dataclass(frozen=True)
class Axis:
    """One joint: ``parts`` (nodes) turn about, or slide along, ``dir`` through ``at`` (the vehicle's own metres), from ``lo`` to ``hi`` (rad / m).
    ``on`` = the axis it rides on ("" the vehicle)."""
    key: str
    kind: str
    parts: tuple
    at: tuple
    dir: tuple
    lo: float
    hi: float
    on: str = ""
    name: str = ""
    by: str = ""                         # it follows this axis by the table ``xs`` -> ``ys`` (a ram); nobody moves it by hand
    xs: tuple = ()
    ys: tuple = ()


@dataclass(frozen=True)
class Row:
    axis: str
    v0: float
    v1: float
    start: float = 0.0
    end: float = 100.0
    easing: str = "SMOOTH"


@dataclass(frozen=True)
class Stop:
    name: str
    at: float


@dataclass(frozen=True)
class Move:
    id: str
    title: str
    rows: tuple
    seconds: float = 4.0
    stops: tuple = ()
    rest: float = 0.0                    # % where the vehicle stands as it was made
    says: str = ""


@dataclass(frozen=True)
class Known:
    """A row of ``TABLE``: the parts whose names match belong to one move (``each``: every one is a move of its own)."""
    id: str
    match: str
    title: str
    seconds: float = 4.0
    says: str = ""
    order: tuple = ()                    # names' ends in the order they go; those not named go together, last
    lap: float = 0.0                     # how much of a part's own time the next one waits; 0 = all together
    stops: tuple = ()                    # (name, degrees): a stop where every part has gone that far
    ends: tuple = ("Closed", "Open")
    each: bool = False
    easing: str = "SMOOTH"


TABLE = (
    Known("curtain", r"^curtain", "Curtain", 6.0, "The curtain is pushed together along its rail", ends=("Closed", "Open")),
    Known("rear_doors", r"^(door_r[lr]|rear_door)", "Rear doors", 6.0, "The right door first, then the left, right round against the sides", ("r", "l"), .30,
          (("Open 90°", 90.0), ("Open 180°", 180.0)), ("Closed", "Open")),
    Known("cab_doors", r"^door_f", "Cab doors", 2.5, "Driver's and passenger's door", ("l", "r"), .30),
    Known("sliding_door", r"^door_slide|^slid", "Sliding door", 2.5, "Pushed back along its rail"),
    Known("side_doors", r"^door_side|^side_door", "Side door", 3.0, "The door in the side"),
    Known("tail_lift", r"^tail_lift", "Tail lift", 7.0, "Folds out, then goes down to the ground"),
    Known("ramps", r"^ramp", "Ramps", 6.0, "Folded down until they lie on the ground", ends=("Up", "On the ground")),
    Known("tailgate", r"^tailgate|^side_rear", "Tailgate", 2.0, "Hangs open while the body is tipped"),
    Known("tip", r"^tip$", "Tipping body", 10.0, "The ram lifts the body", ends=("Down", "Tipped")),
    Known("boards", r"^(side|board|drop_side)[_.]?", "Side boards", 4.0, "Folded down one after the other", lap=.25, ends=("Up", "Down")),
    Known("stakes", r"^stake|^stanchion", "Stakes", 4.0, "One after the other", lap=.12, ends=("In place", "Away")),
    Known("legs", r"^legs", "Landing legs", 6.0, "Cranked up and down", ends=("Down", "Up"), easing="LINEAR"),
    Known("outriggers", r"^outrigger|^stabil", "Outriggers", 8.0, "Out to the sides, then down", ends=("In", "Set")),
    Known("hook", r"^(hook|lift_arm|jib)", "Hook arm", 9.0, "Puts a container down and takes it up"),
    Known("skip", r"^skip", "Skip loader's arms", 9.0, "Put a skip down and take it up"),
    Known("container", r"^container", "Container", 8.0, "Off the bed and on it"),
    Known("neck", r"^neck", "Neck", 5.0, "Comes off the bed and goes ahead with the truck", ends=("On", "Off")),
    Known("bed", r"^(pull|bed|slide_out)", "Pulled out", 6.0, "The bed gets longer", ends=("Short", "Long")),
    Known("wide", r"^wide", "Widened", 4.0, "The bed gets wider", ends=("Narrow", "Wide")),
    Known("arms", r"^(arm|pad)", "Arms and pads", 5.0, "They hold a boat, one after the other", lap=.15, ends=("Away", "Holding")),
    Known("blade_lift", r"^(lift(_rod|_barrel)?|root_up|tip_up)$", "Blade up", 12.0, "The holder lifts the blade", ends=("Down", "Up")),
    Known("drum", r"drum|mixer", "Drum", 20.0, "Turns round and round", each=True, easing="LINEAR"),
    Known("reel", r"reel|roller", "Reel", 8.0, "Turns round and round", each=True, easing="LINEAR"),
    Known("step", r"^step", "Step", 1.5, "The step comes out", ends=("In", "Out")),
    Known("lids", r"^(lid|locker|flap)", "Lids", 3.0, "One after the other", lap=.2),
    Known("beams", r"^bolster", "Turning beams", 6.0, "They turn with the load in a corner", ends=("Straight", "Across")),
)
FIRST = {("rear_doors", "tail_lift"): 35.0}      # (a move, another of the same vehicle): the other stands at least so far (%) before it goes
DRAGS = {"tail_lift": (0.6, "folds its tail lift up", "its tail lift is on the ground"), "ramps": (0.5, "puts its ramps up", "its ramps are on the ground"),
         "legs": (0.5, "cranks its legs up", "its landing legs are down"), "outriggers": (0.3, "takes its outriggers in", "its outriggers are set")}
"""What would be dragged over the road when the vehicle drives: from which share of its way it stands on the ground, what to do first, how it is said."""
NOT_MOVES = ("body", "steer", "dolly")   # what drives and steers is the wheels' own (task 0847a, 0884c)


def known(node: str):
    """The row of ``TABLE`` a part belongs to, or None."""
    return next((k for k in TABLE if re.search(k.match, node.lower())), None)


NAMES = {"door_fl": "Left cab door", "door_fr": "Right cab door", "door_slide": "Sliding door", "door_rl": "Left rear door", "door_rr": "Right rear door",
         "door_side": "Side door", "side_rear": "Tailgate"}


def plain(node: str) -> str:
    """A part's name as a title when its module gives it none."""
    if node in NAMES:
        return NAMES[node]
    t = re.sub(r"[_.]+", " ", node).strip()
    return t[:1].upper() + t[1:]


def direction(how, far) -> tuple:
    """(kind, unit direction, how far in rad or m) of a door."""
    if how == "slide":
        n = math.sqrt(sum(float(q) ** 2 for q in far))
        return SLIDE, tuple(float(q) / n for q in far) if n else (0.0, 0.0, 1.0), n
    d = {"z": (0.0, 0.0, 1.0), "y": (0.0, -1.0, 0.0), "x": (1.0, 0.0, 0.0)}.get(how) if isinstance(how, str) else tuple(float(q) for q in how)
    if d is None:
        raise ValueError(f"A part that moves '{how}' is not known")
    a = math.radians(float(far))
    return ROTATE, d if a >= 0 else tuple(-q + 0.0 for q in d), abs(a)


@dataclass
class Vehicle:
    """What ``read`` is told. ``doors`` = {node: {"pivot", "how", "far", "on"}}; ``names`` = {node: what its module calls it}; ``now`` = {node: 0 … 1
    how far it stands}; ``nodes`` = every part. ``springs`` = (x the vehicle leans about, z there, x of the rear axles) or None; ``lifts`` = the numbers of
    the axles that can be lifted."""
    doors: dict
    nodes: tuple = ()
    names: dict = field(default_factory=dict)
    now: dict = field(default_factory=dict)
    springs: tuple | None = None
    lifts: tuple = ()
    plates: dict = field(default_factory=dict)      # {a tail lift's node: (its underside below the hinge, how far it reaches), lying flat, m}


def on_ground(ident: str, rows, at: dict) -> bool:
    """Does a move of ``DRAGS`` stand on the ground where its joints have the values ``at`` {axis or joint: value}? ``rows`` = [(name, v0, v1)]."""
    share = [(at[n] - a) / (b - a) for n, a, b in rows if n in at and abs(b - a) > 1e-9]
    if ident not in DRAGS or not share:
        return False
    if ident == "legs":                                                    # (0 = down, 1 = up)
        return min(share) < DRAGS[ident][0]
    return (share[-1] if ident == "tail_lift" else max(share)) > DRAGS[ident][0]      # (a lift: how far down, its last row)


def plate_most(v: Vehicle, node: str, frame=None, lean: float = 0.0, road=None) -> float:
    """How far a tail lift can go down before its plate, lying flat, meets the road. ``frame`` = the vehicle's 4 x 4 in the world (None: level, on its
    wheels), ``lean`` = its air springs' angle, ``road(x, y, z)`` = the height of what lies under a point."""
    under, reach = v.plates.get(node, PLATE)
    px, py, pz = v.doors[node]["pivot"]
    x, z, _rear = v.springs or (0.0, 0.0, 0.0)
    F = np.eye(4) if frame is None else np.asarray(frame, float)
    c, s = math.cos(lean), math.sin(lean)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])                       # (+ = the rear comes up)
    down = F[2, :3] @ R @ (0.0, 0.0, -1.0)
    out = []
    for far in (0.0, reach):
        for y in (-1.0, 1.0):
            p = F[:3, :3] @ (R @ (px - far - x, py + y, pz - under - z) + (x, 0.0, z)) + F[:3, 3]
            out.append((p[2] - FLOOR - (0.0 if road is None else road(*p))) / max(-down, 0.5))
    return min(out)


def axes(v: Vehicle) -> list:
    """The joints, those others ride on first."""
    out, air = [], ""
    if v.springs is not None:
        x, z, rear = v.springs
        long = abs(x - rear) or 1.0
        s = 1.0 if rear < x else -1.0                                      # + lifts the rear
        air = "air"
        parts = tuple(n for n in v.nodes if n == "body" and n not in v.doors)
        out.append(Axis("air", ROTATE, parts, (x, 0.0, z), (0.0, s, 0.0), -AIR_DOWN / long, AIR_UP / long, name="Air springs"))
    for i in v.lifts:
        out.append(Axis(f"axle{i}.up", SLIDE, tuple(n for n in v.nodes if re.match(rf"^axle{i}\.", n)), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.0, AXLE_UP, name=f"Axle {i} up"))
    left = {n: d for n, d in v.doors.items() if n not in NOT_MOVES and d["how"] not in ("ram", "arm")}
    while left:
        ready = [n for n, d in left.items() if (d.get("on") or "") not in left] or list(left)[:1]     # (a ring of names: taken as it comes)
        for n in ready:
            d = left.pop(n)
            up = known(n) is not None and known(n).id == "tail_lift" and d["how"] == "y" and float(d["far"]) < 0      # (its hinge is told from flat, its shape
            kind, way, far = direction(d["how"], -float(d["far"]) if up else d["far"])                                  # drawn folded up at the floor's height)
            if far < 1e-9:
                continue
            on = d.get("on") if d.get("on") in v.doors and d.get("on") not in NOT_MOVES else air
            name = v.names.get(n) or plain(n)
            k = known(n)
            if k is not None and k.id == "tail_lift":
                along = tuple(m for m, e in v.doors.items() if e["how"] == "arm" and e["far"]["by"] == n and not e["far"].get("tube"))      # (its foot)
                out.append(Axis(f"{n}.down", SLIDE, along, tuple(d["pivot"]), (0.0, 0.0, -1.0), 0.0 if up else -LIFT_UNDER, max(plate_most(v, n), 0.0), on, f"{name} down"))
                on = f"{n}.down"
            hi = far * TURNS if kind == ROTATE and far >= math.radians(359.5) else NECK_FAR if k is not None and k.id == "neck" and kind == SLIDE else far
            out.append(Axis(n, kind, (n,), tuple(d["pivot"]), way, 0.0, hi, on, name))
    if "roof_19" in v.doors:
        out = _folds(out)
    return out + _rams(v, air) + _arms(v, out)


def _folds(axes):
    # The two leaves of each fold have fixed length. Drive their angle from
    # carriage travel. Closer samples near the flat position resolve the cusp.
    from dataclasses import replace
    by_name = {a.key: a for a in axes}
    result = []
    for a in axes:
        if re.fullmatch(r"(left|right|roof)_\d+_(front|back)", a.key):
            by = "roof_19" if a.key.startswith("roof") else a.key.split("_")[0] + "_24"
            if by in by_name:
                leader = by_name[by]
                angles = np.linspace(0, a.hi, 65)
                travel = leader.hi * (1 - np.cos(angles)) / (1 - math.cos(a.hi))
                a = replace(a, by=by, xs=tuple(travel), ys=tuple(angles))
        result.append(a)
    return result


def _arms(v: Vehicle, have: list) -> list:
    """The arms under a tail lift: they go down with its plate and keep pointing at their tube."""
    out = []
    for n, d in v.doors.items():
        down = next((a for a in have if d["how"] == "arm" and d["far"].get("tube") and a.key == f"{d['far']['by']}.down"), None)
        if down is None:
            continue
        x, _y, z = d["far"]["tube"]
        xs = [down.lo + (down.hi - down.lo) * i / 24 for i in range(25)]
        ys = [math.atan2(z, x) - math.atan2(z + q, x) for q in xs]
        out.append(Axis(n, ROTATE, (n,), tuple(d["pivot"]), (0.0, 1.0, 0.0), min(ys), max(ys), down.key, "Tail lift arms", down.key, tuple(xs), tuple(ys)))
    return out


def _rams(v: Vehicle, air: str) -> list:
    """The rams of a body that tips to the rear (``core/vehicles/rams.py``): how each leans and comes out, by the body's angle."""
    out = []
    for n, d in sorted(((n, d) for n, d in v.doors.items() if d["how"] == "ram"), key=lambda q: q[1]["far"]["stage"]):
        f, foot = d["far"], d["pivot"]
        b = v.doors.get(f["by"])
        if b is None or b["how"] != "y":
            continue
        (hx, _y, hz), far = b["pivot"], math.radians(float(b["far"]))
        px, pz = foot[0] + f["head"][0] - hx, foot[2] + f["head"][2] - hz
        xs = [abs(far) * i / 32 for i in range(33)]
        long, lean = [], []
        for a in (math.copysign(x, far) for x in xs):
            x, z = hx + px * math.cos(a) - pz * math.sin(a) - foot[0], hz + px * math.sin(a) + pz * math.cos(a) - foot[2]
            long.append(math.hypot(x, z))
            lean.append(math.atan2(z, x))
        name = v.names.get("ram") or "Ram"
        if not f["stage"]:
            ys = [q - lean[0] for q in lean]
            out.append(Axis(n, ROTATE, (n,), tuple(foot), (0.0, -1.0, 0.0), min(ys), max(ys), air, name, f["by"], tuple(xs), tuple(ys)))
        else:
            ys = [(q - long[0]) * f["stage"] / f["of"] for q in long]
            way = tuple(q / long[0] for q in f["head"])
            out.append(Axis(n, SLIDE, (n,), tuple(foot), way, min(ys), max(ys), "ram", f"{name} stage {f['stage']}", f["by"], tuple(xs), tuple(ys)))
    return out


def _windows(names: list, k: Known) -> dict:
    """{part: (start, end) %} – one after the other, each a part of its time after the one before."""
    def place(n):
        t = n.lower()
        return next((i for i, e in enumerate(k.order) if t.endswith(e)), len(k.order))
    steps = sorted({place(n) for n in names}) if k.order else list(range(len(names)))
    if len(steps) < 2 or not k.lap:
        return {n: (0.0, 100.0) for n in names}
    long = 100.0 / (1.0 + k.lap * (len(steps) - 1))
    at = {n: steps.index(place(n)) if k.order else i for i, n in enumerate(names)}
    return {n: (round(k.lap * long * at[n], 2), round(k.lap * long * at[n] + long, 2)) for n in names}


def moves(v: Vehicle, js: list | None = None) -> list:
    """What it can do, in the order of ``TABLE``, then the parts no row knows, then the vehicle's own (air springs, lifted axles)."""
    js = {a.key: a for a in (axes(v) if js is None else js)}
    parts = [n for n in v.doors if n in js and not js[n].by]
    out = _trailer_groups(v, js, parts)
    for k in TABLE:
        mine = [n for n in parts if known(n) is k]
        for group in ([[n] for n in mine] if k.each else [mine] if mine else []):
            out.append(_move(k, group, js, v, single=k.each))
    for n in (n for n in parts if known(n) is None):
        out.append(_move(Known(n, "", v.names.get(n) or plain(n), says="Moves this part from one end to the other"), [n], js, v))
    if "air" in js:
        a = js["air"]
        mid = 100.0 * -a.lo / (a.hi - a.lo)
        out.append(Move("air", "Air springs", (Row("air", a.lo, a.hi, easing="LINEAR"),), 5.0, (Stop("Low", 0.0), Stop("Drives", round(mid, 1)), Stop("High", 100.0)), round(mid, 1),
                        "Lowers and lifts the rear on its air springs; the wheels stay on the road"))
    for i in v.lifts:
        a = js[f"axle{i}.up"]
        out.append(Move(f"axle{i}", "Lifting axle" if len(v.lifts) == 1 else f"Lifting axle {i}", (Row(a.key, 0.0, a.hi),), 3.0, (Stop("On the road", 0.0), Stop("Up", 100.0)), 0.0,
                        "Lifts its wheels off the road, for driving empty"))
    return out


def _trailer_groups(v, js, parts):
    """One action per mechanism, including the releases. Leave ordinary doors to TABLE."""
    out = []

    def group(ident, title, intervals, seconds=6.):
        rows = []
        rest = 0.
        for n in parts[:]:
            if n not in intervals:
                continue
            start, end = intervals[n]
            d = v.doors[n]
            far = math.dist((0, 0, 0), d["far"]) if d["how"] == "slide" else js[n].hi
            rows.append(Row(n, 0., far, start, end, "LINEAR"))
            if v.now.get(n, 0.):
                rest = max(rest, start + (end - start) * v.now[n])
            parts.remove(n)
        if rows:
            out.append(Move(ident, title, tuple(rows), seconds, (Stop("Closed", 0.), Stop("Open", 100.)), rest, title))

    if "pickup" in parts and "disconnect" in parts:
        group("neck", "Detach neck and unfold ramps", {"support": (0, 10), "safety": (10, 18), "disconnect": (18, 24),
              "pickup": (24, 38), "neck": (38, 68), "loading": (68, 100)}, 16.)
        group("locker", "Neck lockers", {"controls": (0, 100), "toolbox": (0, 100)})
    if "roof_19" in parts:
        for side in ("left", "right", "roof"):
            track = {n: (12.5, 100.) for n in parts if re.fullmatch(side + r"_\d+", n)}
            track.update({n: (0., 12.5) for n in parts if n.startswith(side + "_") and n.endswith(("_lever", "_hook", "_pole"))})
            if side == "roof":
                track["header"] = (0., 12.5)
            group("slide_" + side, "Sliding roof" if side == "roof" else side.title() + " curtain", track, 10.)
            posts = {n: (60., 100.) for n in parts if n.startswith(side + "_post_")}
            posts.update({n: (40., 60.) for n in parts if n.startswith(side + "_row")})
            posts.update({side + "_laths": (0., 20.), side + "_in": (20., 40.)})
            group("posts_" + side, side.title() + " boards and posts", posts)
        rear = {n: (0., 12.5) for n in parts if n.startswith("cam_")}
        rear.update(door_rl=(12.5, 100.), door_rr=(12.5, 100.))
        group("rear_doors", "Unlock and open rear doors", rear)
    return out


def _move(k: Known, group: list, js: dict, v: Vehicle, single: bool = False) -> Move:
    w, rows, stops = _windows(group, k), [], []
    title = v.names.get(group[0]) or plain(group[0]) if single or (len(group) == 1 and k.id in ("side_doors", "tailgate", "boards", "lids", "arms", "stakes")) else k.title
    if k.id == "tail_lift":
        n = group[0]
        a, d = js[n], js[f"{n}.down"]
        rows = [Row(n, 0.0, a.hi, 0.0, 35.0), *([Row(d.key, 0.0, d.lo, 35.0, 50.0)] if d.lo < 0 else []), Row(d.key, d.lo, d.hi, 55.0, 100.0)]
        stops = [Stop("Folded up", 0.0), Stop("At the bed", 52.0), Stop("On the ground", 100.0)]
    else:
        full = {n: js[n].hi for n in group}
        if k.id == "neck":
            full = {n: math.dist((0, 0, 0), v.doors[n]["far"]) if v.doors[n]["how"] == "slide" else js[n].hi for n in group}
        rows = [Row(n, 0.0, full[n], *w[n], easing=k.easing) for n in group]
        round_ = all(js[n].kind == ROTATE and js[n].hi > math.radians(700) for n in group)
        if not round_:
            stops = [Stop(k.ends[0], 0.0)]
            for name, deg in k.stops:
                at = max((_when(r, math.radians(deg)) for r in rows), default=None) if all(js[r.axis].kind == ROTATE and r.v1 > math.radians(deg) + 1e-6 for r in rows) else None
                if at is not None:
                    stops.append(Stop(name, round(at, 1)))
            stops.append(Stop(k.ends[1], 100.0))
    rest = 100.0 if group and all(v.now.get(n, 0.0) > .999 for n in group) else 0.0
    return Move(k.id if not single and k.match else group[0], title, tuple(rows), k.seconds, tuple(stops), rest, k.says)


def _when(r: Row, value: float) -> float:
    """The slider's % where this row has come to ``value``."""
    s = (value - r.v0) / (r.v1 - r.v0)
    t = s if r.easing == "LINEAR" else math.acos(1.0 - 2.0 * s) / math.pi
    return r.start + (r.end - r.start) * t


# --------------------------------------------------------------------------------------------------------- whole scenes
@dataclass(frozen=True)
class Sequence:
    """A scene of ordinary steps. ``needs`` = one set of moves of which the vehicle must have at least one each ("a|b" = either); ``asks`` = what
    the user points at: "" nothing, "trailer", "wall", "machine"."""
    id: str
    title: str
    says: str
    needs: tuple = ()
    asks: str = ""
    of: str = "any"                      # "trailer", "truck", "any"


SEQUENCES = (
    Sequence("couple", "Couple and drive off", "The truck backs under the trailer you click, couples it, its legs go up, and drives off with it", (), "trailer", "truck"),
    Sequence("deliver", "Back in, unload, drive away", "Backs to the wall you click, opens its doors or uses its tail lift, puts that away again, lets the trailer's legs down and drives away without it",
             ("legs",), "wall", "trailer"),
    Sequence("tip", "Tip and drive on", "Opens the tailgate, tips, creeps ahead while the load runs out, lets the body down and drives on", ("tip",)),
    Sequence("load_low", "Ramps down, a machine drives on", "Lets the ramps down, the machine you click drives up on the bed, the ramps go up and it drives off with it", ("ramps",), "machine"),
    Sequence("neck_off", "Neck off, a machine drives on, neck on", "The truck goes ahead with the neck, the machine you click drives on from the front, the truck comes back with the neck",
             ("neck",), "machine", "trailer"),
    Sequence("open", "Open and close", "Everything that opens, one after the other, and closed again", ("curtain|rear_doors|side_doors|sliding_door|cab_doors|tail_lift|ramps|boards|tailgate|lids|step",)),
)


def fits(q: Sequence, ids, trailer: bool = False, truck: bool = False) -> bool:
    """Is this scene one for a vehicle with these moves?"""
    if (q.of == "trailer" and not trailer) or (q.of == "truck" and not truck):
        return False
    ids = set(ids)
    return all(any(re.sub(r"\d+$", "", i) in n.split("|") or i in n.split("|") for i in ids) for n in q.needs)


def offered(ids, trailer: bool = False, truck: bool = False) -> list:
    return [q for q in SEQUENCES if fits(q, ids, trailer, truck)]


OPENS = ("curtain", "side_doors", "sliding_door", "cab_doors", "rear_doors", "tailgate", "boards", "lids", "tail_lift", "ramps", "step")
