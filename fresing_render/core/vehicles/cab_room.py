"""The room of a truck's cab as numbers, and what stands in it at the level "Full" (task 1017a; no Blender).
For whoever writes a part: ``tasks/1017/FULL-API.md``.

A cab's room is **measured from its own drawing**: ``room("long_round", "high")`` runs the cab's ``make`` once without cutting any skin (``Survey``),
keeps the curves of its body, its panes, its door line and what it told ``Cab.inside``, and works the rest out from them. Nothing is typed twice, and a
new cab has its room without a line of code.

``Room``    where floor, tunnel, walls, roof, screen, doors, driver are; ``across``, ``ahead``, ``behind``, ``above`` = how far one can go from a place inside.
``Place``   one slot: its zero, its room (``wide``, ``deep``, ``high``) and more numbers of its own. ``places(room)`` = all a cab has.
``Inner``   a part for a slot: a file in ``cab_inside/`` or ``cab_behind/``. It never sees the cab, only its place's numbers.

Metres; x forward from the front axle, y left, z up from the road, as the cab was drawn.
"""
from __future__ import annotations

import contextlib
import functools
import json
import math
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

import numpy as np

from . import kit
from .modular import Module, Piece, Shelf, Values, placed, small, values
from .spec import AS_USUAL, Field, Option

WALL = .060                             # from the skin's outside to the lining's inside
STEP = .01                              # a slot's sizes are said in centimetres, always the smaller one: cabs that are nearly alike share their parts
# where a driver sits and reaches, metres. Usual numbers of trucks (seat reference point 0.40 – 0.53 m above the heel, eye about 0.65 m above it): a guess that
# ``tasks/1017/REF-inside.md`` may put right – here and nowhere else.
DRIVER = {"hip_high": .43, "eye": (-.03, .655), "shoulder": (-.10, .47), "reach": .64, "heel": .58, "wheel": (.46, .27), "wheel_r": .225, "thigh": .09, "eye_under": .06, "eye_over": .22}


# --------------------------------------------------------------------------------------------- what a cab says of its inside
@dataclass(frozen=True)
class Given:
    """What a cab tells ``Cab.inside``: read there and here, so that the simple inside and the room are the same one."""
    floor: float
    sill: float
    dash: float = .92
    seats: tuple = (.22, .62)
    wheel: float = .66
    bunk: bool = False
    curtain: bool = False
    low: Optional[float] = None
    split_z: Optional[float] = None
    seat_z: Optional[float] = None
    upper: bool = False
    shelf: Optional[float] = None
    up: float = .0


def laid(B, g: Given) -> dict:
    """The boxes of the simple inside: {name: (size, middle)}, and the numbers they come from. ``cab_kit.Cab.inside`` draws them, ``Room`` measures them."""
    h, rear, floor, dash = B.wide - .10, float(B.back_at(1.6)) + .06, g.floor, g.dash
    sill = g.sill + g.up
    seat_z = g.seat_z or sill - g.up - .60
    z = seat_z + .52
    return {"half": h, "rear": rear, "sill": sill, "seat_z": seat_z, "bunk_z": z,
            "FLOOR": ((dash - rear + .05, 2 * h - .14, .04), ((dash + rear) / 2 + .03, 0, floor)),
            "ENGINE TUNNEL": ((dash - rear, .74, .22), ((dash + rear) / 2, 0, floor + .10)),
            "BUNK": ((.66, 2 * h - .16, .15), (rear + .36, 0, z)),
            "BUNK BASE": ((.66, 2 * h - .16, z - .08 - floor), (rear + .36, 0, (z - .08 + floor) / 2)),
            "BUNK HIGH": ((.60, 2 * h - .20, .11), (rear + .34, 0, z + .98))}


# --------------------------------------------------------------------------------------------- the cab drawn without its skin
class _Bare:
    """Stands where a shell's skin would: it answers where a line meets the body and cuts nothing."""
    def __init__(self, body):
        self.body, self.taken, self.parts, self.scores = body, [], [], []

    def on(self, origin, direction):
        o, d = np.asarray(origin, float), np.asarray(direction, float)
        d = d / np.linalg.norm(d)
        t = np.linspace(0, 14, 561)
        f = self.body.field(o + d * t[:, None])
        k = int(np.argmax(f < 0))
        if not (f < 0).any() or k == 0:
            return None
        a, b = t[k - 1], t[k]
        for _ in range(20):
            m = (a + b) / 2
            a, b = (a, m) if self.body.field([o + d * m])[0] < 0 else (m, b)
        P = o + d * a
        g = np.array([self.body.field([P + e])[0] - self.body.field([P - e])[0] for e in np.eye(3) * 2e-4])
        return P, g / max(float(np.linalg.norm(g)), 1e-12)

    def normals(self, P):
        P = np.asarray(P, float).reshape(-1, 3)
        g = np.stack([self.body.field(P + e) - self.body.field(P - e) for e in np.eye(3) * 2e-4], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)


def _nothing(*_a, **_k):
    return kit.Part("", "dark", np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)))


@dataclass
class Block:
    """One body of the cab, or a piece before it, and what was cut into it: [(name, look, outline)]."""
    body: object
    fixed: bool
    cuts: list = field(default_factory=list)
    vent: tuple = (0., 0., 0.)
    boards: tuple = ()
    feet: tuple = ()


def survey_classes():
    """The shell and the cab that only take notes. (Made late: ``cab_kit`` reads this file.)"""
    from . import cab_kit as K

    class BareShell(K.Shell):
        def __init__(self, cab, body, height=None, scores=(), keep=.74, step=.085, fixed=False, tol=.0005):
            self.cab, self.B, self.fixed, self.near, self.clear, self.holes, self.S = cab, body, fixed, False, None, [], _Bare(body)
            self.out = cab.fixed if fixed else cab.out
            self.note = Block(body, fixed)
            cab.blocks.append(self.note)

        def _cut(self, name, look, outline):
            self.note.cuts.append((name, look, tuple((round(float(a), 4), round(float(b), 4)) for a, b in np.asarray(outline, float))))

        def pane(self, name, outline, look="side", *a, **kw):
            self._cut(name, look, outline)
            if name == "DOOR GLASS":
                self.note.glass_band = a[0] if a else kw.get("band", .045)

        def panel(self, name, outline, look="front", *a, **kw):
            self._cut(name, look, outline)
            return _nothing()

        def sunk(self, name, outline, look="front", *a, **kw):
            self._cut(name, look, outline)
            return []

        def headlamp(self, name, outline, *a, **kw):
            self._cut(name, "pair", outline)

        def wipers(self, z, feet, blade=.66, rise=.09, foot=-.055):
            self.note.feet = tuple((y, z+foot) for y in feet)

        def steps(self, outline, treads, *a, **kw):
            self._cut("STEPS", "side", outline)
            self.note.treads = tuple(treads)
            self.note.well_depth = kw.get("deep", .26)

        def ring(self, outline, look="side", n=64, side=0):
            return super().ring(outline, look, 28, side)
    for n in ("over", "seal", "backing", "cut", "patch", "seam", "strip", "frame", "across", "upright", "mesh", "radiator", "marker", "roof_marker", "badge", "plate", "handle", "flare",
              "rear_arch", "arch", "room", "rest"):
        setattr(BareShell, n, _nothing)

    class Survey(K.Cab):
        def __init__(self, level="room"):
            super().__init__("distant")
            self.blocks, self.given, self.lines, self.under = [], None, [], None

        def shell(self, body, **kw):
            s = BareShell(self, body, **{k: v for k, v in kw.items() if k == "fixed"})
            self.shells.append(s)
            return s

        def door(self, s, outline, hinge, degrees=70, mat="body"):
            super().door(s, outline, hinge, degrees, mat)
            self.lines.append(("door_fl", np.asarray(outline, float)))

        def hatch(self, s, x, y=0., size=(.62, .72)):
            s.note.vent = (x, *size)

        def pair(self, parts, lamps=(), fixed=False):
            if fixed and any(p.name == "STEP" for p in parts):
                self.blocks[0].boards = tuple((p.V.min(0), p.V.max(0)) for p in parts if p.name == "STEP")

        def inside(self, s, *a, **kw):
            self.given, self.shut = Given(*a, **kw), s

        def suspension(self, s, *a, **kw):
            pass

        def done(self, s, under, open_doors=(), logo=(), **more):
            if "door_rl" in self.doors:                               # both doors' outlines are one line by now, the front one first
                o, n = np.asarray(self.door_line, float), len(self.lines[0][1]) + 1
                self.lines.append(("door_rl", o[n:-1]))
            self.under, self.more = under, more
            return self
    for n in ("mirror_head", "mirrors", "front_mirror", "camera_wing", "visor", "roof_deflector", "antenna", "beacons", "deflectors", "back_fields", "back_wall", "usual_mounts"):
        setattr(Survey, n, lambda self, *a, **k: None)
    return Survey


# --------------------------------------------------------------------------------------------- the room
def _reach(field_, at, way, most=4.0) -> np.ndarray:
    """How far one can go from places inside until the field is 0."""
    at, way = np.atleast_2d(np.asarray(at, float)), np.asarray(way, float)
    # Each call to the body field evaluates seven curves. Batch three
    # bisections at a time, following the same midpoints even on a return.
    a, step = np.zeros(len(at)), most
    offsets, row = np.arange(1, 8), np.arange(len(at))
    for _ in range(10):
        step /= 8
        m = a[:, None] + step * offsets
        inside = (field_(at.repeat(7, axis=0) + way * m.reshape(-1, 1)) < 0).reshape(-1, 7)
        k = 4 * inside[:, 3]
        k += 2 * inside[row, k + 1]
        k += inside[row, k]
        a += step * k
    return a


@dataclass
class Room:
    """One size of one cab, with the driver on the left (``hand`` = 1) or on the right (-1)."""
    kind: str
    size: str
    hand: int
    body: object                        # ``cab_kit.Body``: its curves
    given: Given
    blocks: list                        # ``Block``: the cab, then the pieces before it (hatch, bumper, steps)
    under: float
    doors: dict                         # {"door_fl": {"outline", "low", "high", "front", "rear", "hinge", "how", "far"}, "door_rl": …}
    hatch: tuple                        # (its hinge's place, degrees, the names of its parts); () = none
    says: dict = field(default_factory=dict)

    # ---- how far one can go
    def _in(self, P):
        return self.body.field(P) + WALL

    def across(self, x, z) -> np.ndarray:
        """Half the width inside, at (x, z). Any shape of numbers."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        return _reach(self._in, np.stack([x.ravel(), 0 * x.ravel(), z.ravel()], 1), (0, 1, 0)).reshape(x.shape)

    def ahead(self, y, z, x=None) -> np.ndarray:
        """x of the inside of front and screen at (y, z)."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        x = self.says["mid"] if x is None else x
        return x + _reach(self._in, np.stack([0 * y.ravel() + x, y.ravel(), z.ravel()], 1), (1, 0, 0)).reshape(y.shape)

    def behind(self, y, z, x=None) -> np.ndarray:
        """x of the back wall's inside at (y, z)."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        x = self.says["mid"] if x is None else x
        return x - _reach(self._in, np.stack([0 * y.ravel() + x, y.ravel(), z.ravel()], 1), (-1, 0, 0)).reshape(y.shape)

    def above(self, x, y=0.0) -> np.ndarray:
        """z of the roof's inside at (x, y)."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        z = self.floor + .5
        return z + _reach(self._in, np.stack([x.ravel(), y.ravel(), 0 * x.ravel() + z], 1), (0, 0, 1)).reshape(x.shape)

    def inside(self, P, slack=0.0) -> np.ndarray:
        """Are these points in the room: within the linings and above the floor?"""
        P = np.asarray(P, float).reshape(-1, 3)
        return (self._in(P) < slack) & (P[:, 2] > self.floor - slack)

    # ---- what the numbers are called: ``room.floor``, ``room.hip`` …
    def __getattr__(self, name):
        if name.startswith("_") or name == "says":
            raise AttributeError(name)
        try:
            return self.says[name]
        except KeyError:
            raise AttributeError(f"a cab's room has no '{name}': {', '.join(sorted(self.says))}") from None

    def cut(self, *names) -> list:
        """The outlines with these names, and the block each is cut into: [(name, look, outline, Block)]."""
        return [(*c, b) for b in self.blocks for c in b.cuts if c[0].startswith(names)]


@contextlib.contextmanager
def _measuring():
    from . import cab_kit as K
    with kit.at_level("light"):
        K.SURVEY.append(survey_classes())
        try:
            yield
        finally:
            K.SURVEY.pop()


def _room(got, title, kind, size, drive) -> Room:
    if getattr(got, "given", None) is None:
        raise ValueError(f"{title}: it never calls 'inside', so its room is not known")
    g, B, hand = got.given, got.shut.B, 1 if drive == "left" else -1
    doors = {}
    for node, o in got.lines:
        d = got.doors[node]
        doors[node] = {"outline": tuple((round(float(a), 4), round(float(b), 4)) for a, b in o), "low": float(o[:, 1].min()), "high": float(o[:, 1].max()),
                       "front": float(o[:, 0].max()), "rear": float(o[:, 0].min()), "hinge": tuple(d.pivot), "how": d.how, "far": d.far}
    r = Room(kind, size, hand, B, g, got.blocks, got.under, doors, tuple(got.more.get("hatch", ())))
    r.says.update(_numbers(r))
    # A bent bumper channel has no shell block. Measure its actual section and bow.
    for part in got.fixed:
        if part.name == "BUMPER" and len(part.V):
            pts = part.V
            nose, half, top = pts.max(0)
            low = pts[:, 2].min()
            ys = np.unique(pts[:, 1].round(1))
            bow = _line((y, pts[abs(pts[:, 1]-y) < .06, 0].max()-nose) for y in ys)
            r.says["bumper_channel"] = (*_r((nose, half, low, top), 5), bow)
            break
    return r


@functools.lru_cache(64)
def room(kind: str, size: str = "", drive: str = "left", **choices) -> Room:
    """The room of one cab. ``size`` "" = its first; ``drive`` "left" or "right" = the side the driver sits on; ``choices`` = what else its ``make`` takes
    (the bonnet's length)."""
    from . import cab_kit as K
    t = K.cabs().get(kind)
    if t is None:
        raise ValueError(f"no cab '{kind}': one of {', '.join(K.cabs())}")
    size = size or t.sizes[0].id
    if size not in [s.id for s in t.sizes]:
        raise ValueError(f"{t.title} has no size '{size}': one of {', '.join(s.id for s in t.sizes)}")
    with K.driven_from(drive), _measuring():
        got = t.make(size, "room", **choices)
    return _room(got, t.title, kind, size, drive)


_OF: dict = {}


def room_of(m: Module, v: Values) -> Room:
    """The room of a truck's cab: ``m`` = its module, ``v`` = ``Layout.cab_values()``. What says nothing about the room (doors, the gap behind) is no other room."""
    own = {n: q for n, q in v._got.items() if n not in ("doors", "free", "drive")}
    drive = v._got.get("drive", "left")
    key = (m.id, m.version, json.dumps(own, sort_keys=True, default=str), drive)
    r = _OF.get(key)
    if r is None:
        with _measuring():
            got = m.make(Values(m, {"free": 0.0, **v._got}, "room", False))     # (asked for before the gap behind the cab is known: it says nothing about the room)
        if len(_OF) > 100:
            _OF.clear()
        r = _OF[key] = _room(got, m.label, m.id, v._got.get("cab_size", ""), drive)
    return r


def _numbers(r: Room) -> dict:
    B, g, D = r.body, r.given, DRIVER
    at = laid(B, g)
    top = lambda n: at[n][1][2] + at[n][0][2] / 2                                                                           # noqa: E731
    s = r.says
    s["floor"] = floor = round(top("FLOOR"), 4)                                       # its upper side
    (tl, tw, _th), (tx, _y, _z) = at["ENGINE TUNNEL"]
    s["tunnel_half"], s["tunnel_top"] = tw / 2, round(top("ENGINE TUNNEL"), 4)
    s["mid"] = g.seats[0] + .30                                                         # a place in the open, from which the walls are looked for
    s["dash"] = g.dash                                                                  # x of the dashboard's edge towards the driver
    # ---- the glass
    glass = [c for c in r.cut("WINDSCREEN") if not c[0].endswith("EDGE")]
    P = np.concatenate([np.asarray(c[2]) for c in glass])
    mid = P[np.abs(P[:, 0]) < .25] if (np.abs(P[:, 0]) < .25).any() else P
    s["screen"] = tuple(c[2] for c in glass)
    s["screen_low"], s["screen_high"], s["screen_half"] = float(mid[:, 1].min()), float(P[:, 1].max()), float(np.abs(P[:, 0]).max())
    s["windows"] = tuple((c[0], c[1], c[2]) for c in r.cut("DOOR GLASS", "QUARTER WINDOW", "REAR WINDOW"))
    # ---- front to back
    s["dash_top"] = round(s["screen_low"] - .02, 4)                                    # the dashboard's top lies just under the glass
    zs = np.linspace(floor + .05, s["screen_low"] - .05, 7)
    s["front_wall"] = tuple((round(float(z), 3), round(float(x), 3)) for z, x in zip(zs, r.ahead(0.0, zs)))
    zs = np.linspace(floor + .05, float(r.above(g.seats[0])) - .12, 7)
    s["back_wall"] = tuple((round(float(z), 3), round(float(x), 3)) for z, x in zip(zs, r.behind(0.0, zs)))
    s["back"] = max(x for _z, x in s["back_wall"])                                      # nothing goes further back than this at any height
    s["rear_seats"] = "door_rl" in r.doors
    # ---- the driver
    sx, sy = g.seats
    low, high = s["screen_low"] + D["eye_over"], s["screen_high"] - D["eye_under"]
    eye = min(max(floor + D["hip_high"] + D["eye"][1], low), high)                      # one looks through the glass, not at its frame
    head = float(r.above(sx - .05, sy)) - .14                                           # and the crown of the head stays under the roof
    eye = min(eye, head)
    hip = (sx - .02, r.hand * sy, eye - D["eye"][1])
    s["hip"], s["eye"] = _r(hip), _r((hip[0] + D["eye"][0], hip[1], eye))
    s["shoulder"] = _r((hip[0] + D["shoulder"][0], hip[1], hip[2] + D["shoulder"][1]))
    s["hip_high"] = round(hip[2] - floor, 4)
    wx, wz = min(hip[0] + D["wheel"][0], g.dash - .10), hip[2] + D["wheel"][1]
    s["wheel"] = _r((wx, hip[1], wz))                                                   # its middle: the hands are ``wheel_r`` from it
    wall = float(r.ahead(hip[1], floor + .12))
    s["heel"] = _r((min(hip[0] + D["heel"], wall - .24), hip[1], floor))
    s["passenger"] = _r((hip[0], -hip[1], hip[2]))
    s["reach"] = D["reach"]
    # ---- where one sleeps
    s["bunk"], s["bunk_high"] = g.bunk, g.bunk and g.upper
    if g.bunk:
        s["bunk_z"] = round(top("BUNK"), 4)
        s["bunk_high_z"] = round(top("BUNK HIGH"), 4)
    s["curtain"] = g.curtain
    return s


def _r(p, n=4) -> tuple:
    return tuple(round(float(c), n) for c in p)


# --------------------------------------------------------------------------------------------- the slots
# id: (label, which group on the page). The ids are the choices' names on a truck: they never change.
INSIDE = {"in_dashboard": "Dashboard", "in_instruments": "Instruments", "in_screen": "Second screen", "in_wheel": "Steering wheel", "in_stalks": "Stalks", "in_levers": "Levers",
          "in_pedals": "Pedals", "in_driver_seat": "Driver's seat", "in_passenger_seat": "Passenger's seat", "in_rear_seats": "Second row", "in_floor": "Floor", "in_tunnel": "Engine tunnel",
          "in_linings": "Linings", "in_roof": "Roof lining", "in_lockers_front": "Lockers over the screen", "in_lockers_rear": "Lockers over the bunk", "in_bunk_low": "Lower bunk",
          "in_bunk_high": "Upper bunk", "in_under_bunk": "Under the bunk", "in_back_wall": "Back wall", "in_curtains": "Curtains and blinds", "in_lamps": "Lamps inside", "in_things": "Small things",
          "in_table": "Table", "in_cold": "Cold storage"}
BEHIND = {"behind_engine_wall": "Engine-side wall", "behind_hatch": "Behind the hatch", "behind_grille": "Behind the grille", "behind_lamps": "Behind the lamps", "behind_bumper": "Behind the bumper",
          "behind_door": "Inside the doors", "behind_roof": "Inside the roof", "behind_steps": "Under the steps"}
SLOTS = {**INSIDE, **BEHIND}

# The continuous INNER SHELL stays behind the fitted trim, including around the door and window reveals.
# which pieces of today's drawing stand in a slot, and go when a part stands there: names begin so; "@" = only those where ``HALF`` says yes
DRAWN = {"in_dashboard": ("DASHBOARD",), "in_instruments": ("INSTRUMENTS@own",), "in_screen": ("INSTRUMENTS@beside",), "in_wheel": ("STEERING WHEEL", "STEERING COLUMN"), "in_driver_seat": ("SEAT@driver",), "in_passenger_seat": ("SEAT@passenger",),
         "in_rear_seats": ("SEAT@second",), "in_floor": ("FLOOR",), "in_tunnel": ("ENGINE TUNNEL@inside",), "in_linings": (), "in_roof": (),
         "in_lockers_front": ("ROOF SHELF",), "in_bunk_low": ("BUNK@low", "PILLOW"), "in_bunk_high": ("BUNK@high",), "in_under_bunk": ("BUNK BASE@low",), "in_curtains": ("CURTAIN",),
         "behind_engine_wall": ("FRONT WALL",),
         # The Full power train already supplies the bonnet's engine, cooler and fan.
         "behind_grille": ("COOLER", "ENGINE BLOCK", "ENGINE HEAD", "ENGINE COVER", "ENGINE NUT",
                           "ENGINE PUMP", "ENGINE PIPE", "ENGINE EXHAUST", "ENGINE FILTER"),
         "behind_hatch": ("FILLER NECK", "FILLER CAP", "WIPER ROD", "WIPER MOTOR", "HEATER GRILLE", "HEATER BLADE"),
         "behind_door": (), "behind_roof": (), "behind_steps": ("STEP LIGHT",)}
HALF = {"driver": lambda r, c, _p: c[1] * r.hand > .10 and not _second(r, c), "passenger": lambda r, c, _p: c[1] * r.hand <= .10 and not _second(r, c), "second": lambda r, c, _p: _second(r, c),
        "own": lambda r, c, _p: abs(c[1] - r.hip[1]) < .20, "beside": lambda r, c, _p: abs(c[1] - r.hip[1]) >= .20,
        "low": lambda r, c, p: p.mat != "headliner" if p.name == "INNER SHELL" else c[2] < r.says.get("bunk_z", 9) + .30,
        "high": lambda r, c, p: p.mat == "headliner" if p.name == "INNER SHELL" else c[2] >= r.says.get("bunk_z", 9) + .30, "inside": lambda r, c, _p: c[2] > r.floor - .10}


def _second(r, c) -> bool:
    return r.rear_seats and c[0] < r.doors["door_rl"]["front"]


def owner(r: Room, p) -> str:
    """The slot a piece of the simple inside stands in, "" = none. The longest name counts."""
    best, got, c = 0, "", None
    for i, names in DRAWN.items():
        for n in names:
            n, _at, half = n.partition("@")
            if len(n) > best and p.name.startswith(n):
                c = (p.V.max(0) + p.V.min(0)) / 2 if c is None else c
                if not half or HALF[half](r, c, p):
                    best, got = len(n), i
    return got


@dataclass(frozen=True)
class Place:
    """One slot of one cab: ``at`` = its zero in the cab, ``wide`` (across), ``deep`` (along), ``high`` = the room a part may fill, always from its zero as
    ``box`` says; ``says`` = more numbers of its own (``ASKS``). ``pair``: the same once more on the right, mirrored. ``on`` = what it moves with."""
    slot: str
    at: tuple
    wide: float
    deep: float
    high: float
    box: tuple                          # ((x from, to), (y from, to), (z from, to)) from its zero
    says: dict = field(default_factory=dict)
    pair: bool = False
    on: str = "cab"


# what a part can ask for besides ``wide``, ``deep`` and ``high``
ASKS = {"bay": "drive equipment and service opening heights", "sill": "height of the service sill",
        "feet": "wiper output centres on the cowl", "mouth": "nose and bottom and top of the air inlet",
        "pack": "installed radiator and engine connections", "transition": "end of the lower cover beneath a sleeper drawer from the back wall", "wide": "the room across, metres", "deep": "the room along the cab", "high": "the room upwards", "hand": "1 = the driver sits on the left, -1 = on the right",
        "clearance": "vertical room above the underside of the upper bunk", "divider": "drop from rail to mattress, zero in a day cab",
        "anchor": "lamp centre from roof zero (x, z)", "rise": "clearance housing above the floor", "pan_depth": "floor depth over the tilt arm", "start": "rear edge of the housing from floor zero", "heel_x": "heel position ahead of the back wall", "canopy": "grid of roof heights (x, y, z) from the slot zero",
        "skid": "a skid plate already protects the bottom", "intake_low": "the air opening above the bumper foot",
        "sill_height": "base of the fixed windscreen cowl above the hatch foot",
        "carrier": "the front service mounting plane, x from this part’s zero", "swing": "opening angle of the door or service hatch in degrees",
        "lid_face": "underside of the raised lid at the hinge and keeper",
        "window_stop": "clear drop inside the window pocket", "glass_band": "printed border of the pane",
        "door_skin": "x, z and the y of the outer door sheet", "crown": "x, absolute y and the z of the roof lining",
        "vent": "centre x, length and width of the roof hatch", "treads": "each tread’s height, depth and thickness", "open_steps": "exposed running boards",
        "driver_y": "y of the driver's middle from the zero", "front": "((y, x), …): the inside of the front from the zero, at the slot's height", "floor": "z of the floor from the zero",
        "tunnel_half": "half the engine tunnel's width", "tunnel_high": "its height above the floor", "knee": "how far down a dashboard may come before a knee, from the zero",
        "hip_high": "the hip above the floor", "back": "metres free behind the hip, up to the bunk, the second row or the wall",
        "low_back": "metres behind the hip to the storage box that can project beyond the bunk",
        "foot": "half the width free on the floor, beside the engine tunnel", "dash": "(x of the dashboard's edge, z of its top, z of its underside) from the zero",
        "skin": "((x, ((z, half the width), …)), …): the walls at several places along the cab, from the zero", "lean": "degrees the wheel leans back from upright", "profile": "((z, half the width), …) of the walls from the zero",
        "roof": "((x, z), …) of the roof's inside from the zero", "fall": "how far the roof falls towards 1 m from its middle", "openings": "outlines (x, z) that stay open: windows, doors",
        "wall": "((z, x), …) of a wall that stands across the cab, from the zero; of a door ((z, y), …): its outside where it lies furthest in", "outline": "the opening it stands behind: (y, z), of a door (x, z)", "lower": "the bunk under it: metres down",
        "base": "metres from the bunk's underside to the floor", "hinge": "where its door or hatch turns: (x, z) from the zero", "half": "half the width of what it stands in"}


def down(x, step=STEP) -> float:
    """The next smaller step: a part made a little too small is still inside."""
    return round(math.floor(x / step + 1e-6) * step, 4)


def _box(x, y, z) -> tuple:
    return tuple((round(float(a), 4), round(float(b), 4)) for a, b in (x, y, z))


def _line(P, n=3) -> tuple:
    return tuple((round(float(a), n), round(float(b), n)) for a, b in P)


def _places(r: Room) -> dict:
    s, h, out = r.says, r.hand, {}
    fl, dash, top = s["floor"], s["dash"], s["dash_top"]
    hip, wheel, heel, pas = s["hip"], s["wheel"], s["heel"], s["passenger"]
    around = lambda x, z0, z1: float(r.across(x, np.linspace(z0, z1, 7)).min())                                           # noqa: E731 – the narrowest between two heights

    def put(slot, at, wide, deep, high, x=None, z=None, says=None, pair=False, on="cab", y=None):
        wide, deep, high = down(wide), down(deep), down(high)
        out[slot] = Place(slot, _r(at), wide, deep, high, _box(x or (0, deep), y or (-wide / 2, wide / 2), z or (0, high)), says or {}, pair, on)
    # The low floors wrap the turbo and the charge pipes, then step in below
    # the cushions. Keep the rear at the common height under the bunk drawer.
    skirt, crown = {"town": (.465, .30), "site": (.49, .32), "long_square": (.49, .25)}.get(
        r.kind, (s["tunnel_half"], s["tunnel_top"] - fl))
    # ---- the dashboard: from its edge towards the driver to the screen, down to the knees
    knee = min(hip[2] + DRIVER["thigh"] + .06, top - .20)
    half = around(dash + .02, knee, top) - .01
    ys = np.linspace(-half, half, 13)
    lines = np.min([r.ahead(ys, z, dash - .05) for z in (top, (top + knee) / 2, knee)], 0) - dash
    column = _r((dash - wheel[0], top - wheel[2], max(knee, top - .30) - wheel[2]), 3)
    # The front grab handle sits 55 mm inside the 30 mm door return.
    # Leave space for the hand too where the grip crosses the dashboard end.
    grip = r.doors["door_fl"]["front"] - .085 - dash
    wing = half
    if top - fl > .40 and -.03 < grip < max(.054, lines[-1] - .132) + .04:
        wing = min(half, max(abs(hip[1]) + .39, half - .11))
    put("in_dashboard", (dash, 0, top), 2 * wing, float(lines[6]), top - fl, x=(-.03, down(lines[6])), z=(-(top - fl), .18),
        says={"dash": column, "floor": round(fl - top, 4), "front": _line(zip(ys, np.maximum(lines, .02))), "driver_y": round(hip[1], 3), "knee": down(top - knee), "tunnel_half": s["tunnel_half"], "tunnel_high": down(crown)})
    side = min(half - abs(hip[1]) - .03, .30)
    put("in_instruments", (dash, hip[1], top), 2 * side, min(.30, float(np.interp(abs(hip[1]) + side, ys, lines)) - .02), .20, x=(-.12, down(min(.30, float(np.interp(abs(hip[1]) + side, ys, lines)) - .02))), z=(-.16, .24), says={"dash": column})
    put("in_screen", (dash, h * .10, top - .08), .36, .16, .24, x=(-.10, .06), z=(-.14, .10))
    # ---- where the hands and the feet are
    put("in_wheel", wheel, .50, .30, .50, x=(-.24, down(dash - wheel[0] + .15)), z=(min(-.30, round(max(knee, top - .30) - wheel[2], 2)), .24), says={"lean": 52.0, "floor": round(fl - wheel[2], 3), "dash": column})
    a = math.radians(52.0)                                                             # along the column, just under the wheel
    put("in_stalks", (wheel[0] + .06 * math.cos(a), wheel[1], wheel[2] - .06 * math.sin(a)), .50, .16, .20, x=(-.10, .10), z=(-.10, .10), says={"lean": 52.0})
    # Leave space beside the seat cushion even where the tunnel extends underneath it.
    put("in_levers", (hip[0] + .20, h * min(s["tunnel_half"] - .10, abs(hip[1]) - .390), fl + crown), .16, .30, .40, x=(-.15, .15))
    foot = min(float(r.ahead(hip[1], fl + .10)), float(r.ahead(hip[1], fl + .30)))
    free = abs(hip[1]) - s["tunnel_half"], around(heel[0] + .15, fl + .05, fl + .35) - abs(hip[1])      # to the tunnel, to the wall
    # The front spring head and damper eye sit beside the tunnel (Cab.suspension).
    # If the floor cannot clear the tilt arm, press a well around it and put the feet outboard.
    rise = max(0., round(r.under + .204 - fl, 4)) if min(free) > .12 else 0.
    foot_y = h * max(abs(heel[1]), .732) if rise else heel[1]
    out["in_dashboard"].says["rise"] = rise
    put("in_pedals", (heel[0], foot_y, fl), .19 if rise else 2 * min(*(f - .01 for f in free), .24), foot - heel[0], .36, says={"wall": _line((z - fl, x - heel[0]) for z, x in s["front_wall"] if z < fl + .5)})
    # ---- the seats: zero under the hip, on the floor
    wide = 2 * min(around(hip[0], fl + .30, hip[2] + .45) - abs(hip[1]) - .02, abs(hip[1]) - .06)
    # The rear wall curves in above shoulder level in low cabs. Include the
    # raised head restraint, both edges, when setting the slide and rake stops.
    head_y = hip[1] + np.array([-.16, 0., .16])[:, None]
    behind = hip[0] - float(np.max(r.behind(head_y, np.linspace(hip[2], hip[2] + .79, 10)))) - .02
    rear = float(np.max(r.behind(0.0, np.linspace(fl + .4, fl + 1.1, 4)))) + .032          # leave room for the wall pocket behind the second row
    bunk = min(.80, max(hip[0] - .25 - s["back"], .46))                                    # how far a bunk comes forward
    behind = min(behind, hip[0] - s["back"] - bunk if s["bunk"] else 9.0, hip[0] - rear - .95 if s["rear_seats"] else 9.0)
    # The simple under-bunk box can project past the mattress in a short sleeper.
    base_size, base_at = laid(r.body, r.given)["BUNK BASE"]
    low_back = hip[0] - base_at[0] - base_size[0] / 2 if s["bunk"] else behind
    side = [np.asarray(o) for n, look, o in s["windows"] if look == "side"]
    rail = max(float(o[:, 1].max()) for o in side) + .04
    # When a raised head restraint reaches the divider rail, stop the seat before its front edge.
    stop = min(behind, .20) if s["bunk"] and rail < hip[2] + .87 else behind
    for slot, p in (("in_driver_seat", hip), ("in_passenger_seat", pas)):
        put(slot, (p[0], p[1], fl), wide, behind + .42, float(r.above(p[0] - .1, abs(p[1]))) - fl - .03, x=(-down(behind), .45), says={"hip_high": s["hip_high"], "back": down(stop), "low_back": down(low_back, .001), "tunnel_half": s["tunnel_half"], "foot": down(min(abs(p[1]) - skirt - .006, wide / 2))})
    if s["rear_seats"]:
        x = rear
        put("in_rear_seats", (x, 0, fl), 2 * min(around(x + k, fl + .3, fl + 1.0) for k in (.0, .45, .95)) - .04, .95, float(r.above(x + .2)) - fl - .03, says={"hip_high": s["hip_high"], "tunnel_half": s["tunnel_half"]})
    # ---- all round
    x0, x1 = s["back"], min(foot, float(r.ahead(0.0, fl + .05)))
    # Trace both faces of the pan, including the tight return at the toe board.
    xs = np.linspace(x0 + .005, x1 - .006, 35)
    pan = np.minimum(r.across(xs, fl - .04), r.across(xs, fl + .01))
    # Stop at the inboard edge of the riser (cab_kit.doorways), clear of the pocket as the door closes.
    pan = np.minimum(pan, r.body.wide - .196)
    transition = round(hip[0] - x0 - .20, 3) if s["bunk"] else 0.
    put("in_floor", (x0, 0, fl), 2 * around((x0 + x1) / 2, fl, fl + .1), x1 - x0, max(.06, rise), z=(-.05, max(.06, rise)),
        says={"profile": _line(zip(xs - x0, pan)), "transition": transition, "driver_y": foot_y, "rise": rise, "pan_depth": .012 if skirt > .40 else .038 if rise else round(np.clip(fl - r.under - .19, .012, .038), 4), "start": round(hip[0] + .35 - x0, 4), "heel_x": round(heel[0] - x0, 4), "tunnel_half": skirt, "tunnel_high": down(crown)})
    put("in_tunnel", (x0, 0, fl), 2 * skirt, x1 - x0, crown, says={"transition": transition, "heel_x": round(heel[0] - x0, 4)})
    high = s["screen_high"] + .02
    zs = np.linspace(fl, float(r.above(s["mid"])) - .15, 11)
    open_ = tuple((n, _line((a - x0, b - fl) for a, b in o)) for n, look, o in s["windows"] if look == "side") + tuple((n, _line((a - x0, b - fl) for a, b in d["outline"])) for n, d in r.doors.items())
    put("in_linings", (x0, 0, fl), 2 * float(r.across(s["mid"], zs).max()), x1 - x0, float(zs[-1]) - fl, says={"profile": _line((z - fl, w) for z, w in zip(zs, r.across(s["mid"], zs))), "openings": open_,
                                                                                                                              "skin": tuple((round(float(x - x0), 3), _line((z - fl, w) for z, w in zip(zs, r.across(x, zs)))) for x in np.linspace(x0 + .04, s["dash"], 13))})
    xs = np.linspace(x0 + .12, float(r.ahead(0.0, high)) - .05, 9)
    line = r.above(xs)
    # A real transverse section for the liner and its lamps, including the high cab's steep brow.
    xx, yy = np.meshgrid(np.linspace(xs[0], xs[-1] - .07, 23), np.linspace(0, .84, 9), indexing="ij")
    zz = r.above(xx, yy)
    canopy = tuple(tuple(_r(point, 4) for point in zip(a - x0, b, c - line.min())) for a, b, c in zip(xx, yy, zz))
    put("in_roof", (x0, 0, float(line.min())), 2 * float(r.across(s["mid"], float(line.min()) - .05)), float(xs[-1]) - x0, float(np.ptp(line)) + .03, z=(-.10, float(np.ptp(line)) + .001),
        says={"canopy": canopy, "roof": _line((x - x0, z - line.min()) for x, z in zip(xs, line)), "fall": round(float(r.above(s["mid"]) - r.above(s["mid"], .8)) / .64, 3)})
    # ---- lockers: over the screen where the roof is high enough, over the bunk
    room_up = float(np.min(r.above(np.linspace(hip[0] + .45, float(r.ahead(0, high + .05)) - .10, 5)))) - high
    if room_up > .16:
        z1 = high + room_up - .02
        half = min(around(hip[0] + .60, high, z1), 1.2) - .02
        ys = np.linspace(-half, half, 9)
        line = np.min([r.ahead(ys, z) for z in (high + .02, (high + z1) / 2, z1)], 0)
        x = max(hip[0] + .42, float(line[4]) - .62)
        put("in_lockers_front", (x, 0, high), 2 * half, float(line[4]) - x, z1 - high, says={"front": _line(zip(ys, line - x))})
    if s["bunk"]:
        z, zb = s["bunk_z"], s["bunk_z"] - .15
        half = around(x0 + .35, zb, z + .3) - .02
        put("in_bunk_low", (x0, 0, zb), 2 * half, bunk, .15 + .16, says={"base": round(zb - fl, 3)})
        put("in_under_bunk", (x0, 0, fl), 2 * half, bunk, zb - fl, z=(0, zb - fl),
            says={"tunnel_half": s["tunnel_half"], "tunnel_high": s["tunnel_top"] - fl, "base": zb - fl})
        ceiling = float(np.min(r.above(np.linspace(x0 + .15, x0 + .65, 4))))
        if s["bunk_high"]:
            zu = s["bunk_high_z"] - .11
            bow = float(r.above(x0 + .58, .92)) - zu
            put("in_bunk_high", (x0, 0, zu), 2 * around(x0 + .35, zu - .05, zu + .3) - .04, .70, .25, z=(-.06, bow),
                says={"lower": round(zu - z, 3), "clearance": bow})
        elif ceiling - z > 1.05:
            put("in_lockers_rear", (x0, 0, ceiling - .36), 2 * around(x0 + .2, ceiling - .36, ceiling - .10) - .04, .36, .32)
    zs = np.linspace(fl + .05, float(r.above(x0 + .15)) - .06, 9)
    put("in_back_wall", (x0, 0, fl), 2 * around(x0 + .10, fl + .1, float(zs[-1]) - .1), .08, float(zs[-1]) - fl, x=(-.10, .08),
        says={"base": zb - fl if s["bunk"] else 0, "tunnel_high": s["tunnel_top"] - fl,
              "wall": _line((z - fl, x - x0) for z, x in zip(zs, r.behind(0.0, zs, x0 + .3))),
              "openings": tuple((n, _line((y, z - fl) for y, z in o)) for n, look, o in s["windows"] if look == "back")})
    if hip[0] - .22 - x0 > .10:
        mount = float(r.across(hip[0] - .246, rail - .082))
        put("in_curtains", (hip[0] - .22, 0, rail), 2 * float(r.across(hip[0], rail)) - .06, hip[0] - .22 - x0, rail - s["dash_top"] + .15,
            y=(-mount, mount), x=(-(hip[0] - .22 - x0), float(r.ahead(0, rail)) - hip[0] + .22), z=(-(rail - s["dash_top"] + .15), .05),
            says={"half": mount, "openings": out["in_back_wall"].says["openings"], "divider": rail - s["bunk_z"] if s["bunk"] else 0,
                  "front": _line(zip(np.linspace(-.9, .9, 9), r.ahead(np.linspace(-.9, .9, 9), rail) - (hip[0] - .22)))})
    cx, length, _ = r.blocks[0].vent
    lamp = hip[0]+.15
    if abs(lamp-cx) < length/2+.080:
        ahead, behind = cx+length/2+.084, cx-length/2-.084
        lamp = behind if behind > x0+.11 else min(ahead, xs[-1]-.085)
        if x0+.054 < behind <= x0+.11:
            # On a short roof the full dome runs into the rear corner.
            lamp = cx-length/2-.046
    put("in_lamps", (lamp, 0, float(r.above(lamp))), 2 * float(r.across(hip[0], float(r.above(hip[0])) - .10)), .60, .10, x=(-.30, .30), z=(-.10, 0),
        says={"canopy": canopy, "anchor": _r((lamp - x0, float(r.above(lamp) - out["in_roof"].at[2]))),
              "roof": _line((x, r.above(lamp + x) - r.above(lamp)) for x in np.linspace(-.30, .30, 5)), "fall": round(float(r.above(s["mid"]) - r.above(s["mid"], .8)) / .64, 3)})
    put("in_things", (dash, 0, top), 2 * around(dash + .1, top - .02, top + .1) - .10, float(lines.min()) if lines.min() > .1 else .10, .25, says={"driver_y": round(hip[1], 3)})
    _behind(r, put)
    from .cab_behind import _bay, _mounts
    _bay.survey(r, out)
    out["behind_door"] = _mounts.door(r, "door_fl")
    x, length, width = r.blocks[0].vent
    out["in_roof"].says["vent"] = _r((x-x0, length, width))
    _mounts.roof(r, put)
    if "behind_steps" not in out and r.blocks[0].boards:
        _mounts.boards(r.blocks[0], put)
    return out


def _behind(r: Room, put) -> None:
    """What lies between the skin and the room."""
    s, main = r.says, r.blocks[0]
    outer = lambda y, z: float(_reach(main.body.field, [(s["mid"], y, z)], (1, 0, 0))[0]) + s["mid"]                       # noqa: E731
    low, high = max(r.under, main.body.low) + .05, s["screen_low"] - .06
    zs = np.linspace(low, high, 9)
    line = [(z, outer(0.0, z)) for z in zs]
    x = max(q for _z, q in line)
    before = [b for b in r.blocks[1:] if not b.fixed]                                  # the block of the hatch, when the cab has one before its wall
    bump = [b for b in r.blocks[1:] if b.fixed]
    # Space for the service carrier in the pressing. The nose of a curved hatch
    # can lie well ahead of its upper edge. Keep the two side bays behind that edge.
    carrier = x - .03
    if before and any(c[0] == "HATCH" for c in before[0].cuts):
        lid = before[0].body
        carrier = min(x - .096, float(lid.front_at(.72, lid.top - .105)) - .115)
        # Run the carrier to the service sill, including a low-entry overhang.
        low = float(lid.low) + (.065 if lid.top - lid.low < .6 else .038)
        line = [(z, outer(0., z)) for z in np.linspace(low, high, 9)]
    put("behind_engine_wall", (x, 0, low), 2 * float(r.across(s["dash"], (low + high) / 2 if low > s["floor"] else s["floor"] + .1)), .16, high - low, x=(-.16, .0), says={"carrier": round(carrier - x, 4), "wall": _line((z - low, q - x) for z, q in line), "floor": round(s["floor"] - low, 3)})
    front = [c for b in before for c in b.cuts if c[0] == "HATCH"]
    if before:
        b = before[0].body
        deep = float(b.nose) - .06 - x
        z0, z1 = float(b.low), float(b.top)
        hinge = r.hatch[0] if r.hatch else (x, 0, z1)
        put("behind_hatch", (x, 0, z0), 2 * float(b.side_at(x, (z0 + z1) / 2)) - .10, max(deep, .03), z1 - z0,
            x=(carrier - x - .005, max(deep, .03)), z=(0, max(z1, hinge[2]+.01)-z0),
            says={"carrier": round(carrier - x, 4), "swing": r.hatch[1] if r.hatch else 0,
                  "sill_height": round(min((z for c in main.cuts if c[0] == "COWL" for _, z in c[2]), default=z1) - z0, 3),
                  "outline": _line((y, z - z0) for y, z in front[0][2]) if front else (), "hinge": _r((hinge[0] - x, hinge[2] - z0), 3), "wall": _line((z - z0, outer(0.0, z) - x) for z in np.linspace(z0, z1, 7))})
    for slot, names, blocks, pair in (("behind_grille", ("GRILLE", "SLOT"), r.blocks, False), ("behind_lamps", ("HEAD LAMP",), r.blocks, True), ("behind_steps", ("STEPS",), bump, True)):
        got = [(c, b) for b in blocks for c in b.cuts if c[0].startswith(names) and not c[0].endswith((" MESH", " BAR"))]
        if not got:
            continue
        (name, look, o), b = max(got, key=lambda q: float(np.ptp(np.asarray(q[0][2]), axis=0).prod()))
        o = np.asarray(o)
        (a0, z0), (a1, z1) = o.min(0), o.max(0)
        if look == "side":                                                             # the steps: seen from the left
            y = float(b.body.side_at((a0 + a1) / 2, (z0 + z1) / 2))
            put(slot, ((a0 + a1) / 2, y, z0), .40, a1 - a0, z1 - z0, x=((a0 - a1) / 2, (a1 - a0) / 2), y=(-.40, 0), says={"outline": _line((p - (a0 + a1) / 2, q - z0) for p, q in o),
                "treads": tuple(_r((z - z0, b.well_depth, .028)) for z in b.treads), "open_steps": False}, pair=True, on="frame")
            continue
        yc = (a0 + a1) / 2 if pair else 0.0
        nose = float(b.body.nose_at(max(abs(a0), abs(a1)) if pair else 0.0, (z0 + z1) / 2))
        back = .30 if b.fixed else max(.03, min(.30, nose - .10 - x))
        if slot == "behind_lamps" and b.fixed:
            # The outer corner is occupied by the lens wrap. Put the driver
            # behind the inboard projector, keeping its plug ahead of the shield.
            yc = a0 + min(.010, (a1-a0)/2)
            back = min(back, nose - float(b.body.back_at((z0 + z1)/2)) - .10)
        if slot == "behind_grille":
            # A shallow cooler is bolted to the wall. A long bonnet has a separate cradle at the nose.
            at = round(max(carrier - nose, -.25), 4)
            if front:
                # A tall carrier has a separate drain over the latch.
                lid = before[0].body
                z0 = max(z0, float(lid.low) + (.110 if lid.top - lid.low > .8 else .086))
            put(slot, (nose, yc, z0), a1 - a0, .032, z1 - z0, x=(at, at + .032),
                says={"carrier": at, "outline": _line((p, q - z0) for p, q in o), "half": round(float(b.body.wide), 3)})
            continue
        put(slot, (nose, yc, z0), a1 - a0, back, z1 - z0, x=(-back - .10, -.10), says={"outline": _line((p - yc, q - z0) for p, q in o), "half": round(float(b.body.wide), 3)}, pair=pair, on="frame" if b.fixed else "cab")
    if bump:
        b = max(bump, key=lambda b: float(b.body.nose)).body
        z0, z1 = float(b.low), float(b.top)
        ys = np.linspace(-1.1, 1.1, 9)
        nose = float(b.nose_at(0.0, (z0 + z1) / 2))
        cuts = [c for shell in bump for c in shell.cuts]
        intake = min((z for name, _, line in cuts if name == "INTAKE" for _, z in line), default=z1)
        put("behind_bumper", (nose, 0, z0), 2 * b.wide - .10, .30, z1 - z0, x=(-.36, -.06),
            says={"front": _line(zip(ys, b.front_at(ys, (z0 + z1) / 2) - nose)),
                  "skid": any(c[0] == "SKID PLATE" for c in cuts), "intake_low": round(intake-z0, 3)}, on="frame")
    elif "bumper_channel" in s:
        nose, half, low, top, front = s["bumper_channel"]
        put("behind_bumper", (nose, 0, low), 2*half, .30, top-low, x=(-.36, -.06),
            says={"front": front, "skid": False, "intake_low": 0.}, on="frame")


def places(r: Room) -> dict:
    """{slot: Place}: the slots this cab has. A day cab has no bunk."""
    if "_there" not in r.__dict__:
        r.__dict__["_there"] = _places(r)
    return r.__dict__["_there"]


# --------------------------------------------------------------------------------------------- a part, and how it grows
@dataclass(frozen=True)
class Inner(Module):
    """A part for a slot inside a cab or behind its panels. ``make(v)`` draws it about the slot's zero (x forward, y left, z up), from ``v.wide``, ``v.deep``,
    ``v.high`` and what it ``asks`` (``ASKS``); of a pair the left one. It is drawn at the level "Full" only."""
    slot: str = ""
    family: str = ""                    # the same thing in several sizes: the choice is the family, the cab takes the largest that fits. "" = it is alone
    wide: tuple = (0.0, 9.0)            # the room it can be made to: across from, to. More room than "to" stays empty or gets the next size
    deep: tuple = (0.0, 9.0)
    high: tuple = (0.0, 9.0)
    takes: tuple = ()                   # other slots it fills too: a dashboard with its own instruments
    full: bool = True
    role = "inner"

    def __post_init__(self):
        for n in (self.slot, *self.takes):
            if n not in SLOTS:
                raise ValueError(f"{self.label}: there is no place '{n}' in a cab; there are {', '.join(SLOTS)}")

    @property
    def choice(self) -> str:
        return self.family or self.id


SHELF = Shelf(("cab_inside", "cab_behind"), ASKS)


def misfit(m: Inner, p: Place) -> str:
    """Why this one does not go there, in a sentence; "" = it does."""
    for word, (lo, _hi), have in (("wide", m.wide, p.wide), ("deep", m.deep, p.deep), ("high", m.high, p.high)):
        if have < lo - 1e-6:
            return f"{m.label}: it needs {lo:.2f} m, this cab has {have:.2f} m there ({word})"
    return ""


def choose(p: Place, choice: str = "") -> tuple:
    """(the part that stands there, "") or (None, why not). ``choice`` = a family; "" = the most common one. Of a family the largest that fits comes."""
    every = _modules().get(p.slot, ())
    if not every:
        return None, ""
    choice = choice or every[0].choice
    mine = sorted((m for m in every if m.choice == choice), key=lambda m: (m.wide[0], m.deep[0], m.high[0], m.id), reverse=True)
    if not mine:
        return None, f"{SLOTS[p.slot]}: there is no '{choice}'"
    got = next((m for m in mine if not misfit(m, p)), None)
    return (got, "") if got else (None, misfit(mine[-1], p))


def values_at(m: Inner, p: Place, r: Room, own: Optional[dict] = None) -> Values:
    """What the part is drawn from in this place."""
    facts = {**p.says, "wide": min(p.wide, m.wide[1]), "deep": min(p.deep, m.deep[1]), "high": min(p.high, m.high[1]), "hand": r.hand}
    for n in m.asks:
        if n not in facts:
            raise ValueError(f"{m.label}: {p.slot} has no '{n}', only {', '.join(sorted(facts))}")
    return values(replace(m, asks=tuple(dict.fromkeys(("wide", "deep", "high", *m.asks)))), own or {}, facts)


def spread(total: float, fixed, plain=(.04, .30)) -> list:
    """How a part grows: ``fixed`` = [(name, width)] keep their real size, the rest of ``total`` goes into plain pieces between them, all the same, none wider
    than ``plain[1]``. -> [(name or "", from, to)] from 0 to ``total``. A ``ValueError`` in a sentence when the fixed ones alone are too wide."""
    left = total - sum(w for _n, w in fixed)
    if left < -1e-9:
        raise ValueError(f"The pieces alone are {total - left:.2f} m wide, there are {total:.2f} m")
    gaps = max(1, len(fixed) - 1)
    each = left / gaps
    if each < plain[0]:                                                                 # too little for a plain piece everywhere: it all goes into the first gap
        shares = [left] + [0.0] * (gaps - 1)
    else:
        shares = [each] * gaps
    out, at = [], 0.0

    def fill(w):
        nonlocal at
        n = max(1, math.ceil(w / plain[1] - 1e-9))
        for _ in range(n if w > 1e-6 else 0):
            out.append(("", at, at + w / n))
            at += w / n
    for k, (name, w) in enumerate(fixed):
        out.append((name, at, at + w))
        at += w
        if k < gaps:
            fill(shares[k])
    return [(n, round(a, 5), round(b, 5)) for n, a, b in out]


def loft(name, mat, rings, angle=32) -> kit.Part:
    """A closed shape through rings of as many points each, its ends shut: what follows a front, a wall or a roof. ``rings`` = [[(x, y, z), …], …]; each runs
    anticlockwise seen from the end the rings go to."""
    P = np.asarray(rings, float)
    n, k = P.shape[:2]
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    a, b = (i * k + j).ravel(), (i * k + (j + 1) % k).ravel()
    T = [np.stack([a, b, b + k], 1), np.stack([a, b + k, a + k], 1)]
    for at, turn in ((0, -1), (n - 1, 1)):                             # the ends, whatever outline they have
        R = P[at]
        c = np.cross(R - R.mean(0), np.roll(R, -1, 0) - R.mean(0)).sum(0)
        u = R[1] - R[0]
        u = u - c * (u @ c) / (c @ c)
        u /= np.linalg.norm(u)
        w = np.cross(c / np.linalg.norm(c), u)
        flat = np.stack([(R - R[0]) @ u, (R - R[0]) @ w], 1)
        T.append(np.asarray(kit.m3.triangulate([flat]), int)[:, ::turn] + at * k)
    return kit.part(name, mat, P.reshape(-1, 3), np.concatenate(T), angle)


def repeats(total: float, size: float, least_gap=.0) -> tuple:
    """How many of a thing of one real size go into ``total``, and the room between them: (n, gap)."""
    n = int((total + least_gap + 1e-9) / (size + least_gap))
    return n, round((total - n * size) / (n + 1), 5) if n else 0.0


def misplaced(m: Inner, p: Place, r: Room, v: Optional[Values] = None, slack=.004, *, model=None) -> list:
    """For tests: does the part keep to its place and to the cab's room? Sentences, [] = yes."""
    v = v or values_at(m, p, r)
    parts = (model if model is not None else m.make(v.at("full", False))).parts
    P, out = np.concatenate([q.V for q in parts]), []
    for k, word in enumerate(("along", "across", "up")):
        lo, hi = p.box[k]
        if P[:, k].min() < lo - slack or P[:, k].max() > hi + slack:
            out.append(f"{m.label}: {word} it goes from {P[:, k].min():.3f} to {P[:, k].max():.3f}, its place from {lo:.3f} to {hi:.3f}")
    Q = P + p.at
    if p.slot == "behind_bumper" and "bumper_channel" in r.says:
        ys, xs = zip(*p.says["front"])
        if (P[:, 0] - np.interp(P[:, 1], ys, xs)).max() > -.020 + slack:
            out.append(f"{m.label}: it crosses the face of the steel channel")
    elif p.slot in BEHIND and p.slot != "behind_engine_wall" and not p.says.get("open_steps"):                            # (that one stands before the wall, in the open)
        off = np.min([b.body.field(Q) for b in r.blocks], 0)
        if p.slot == "behind_roof":
            # The moving leaves pass through the aperture to the underside
            # of the lid, which stands above the crown, on its own rake.
            x, length, width = p.says["vent"]
            front, rear = p.says["lid_face"]
            lid = (front+rear)/2 + (P[:, 0]-x)*(front-rear)/length
            through = (abs(P[:, 0]-x) <= length/2-.030) & (abs(P[:, 1]) < width/2-.04)
            moving = np.repeat([q.node == "vent" for q in parts], [len(q.V) for q in parts])
            off[through & moving] = (P[:, 2]-lid)[through & moving]
        if p.slot == "behind_door":
            # The exposed journal and the two leaves bridge from the
            # external swing axis to the door pressing and fixed post.
            # The rest of the wet hardware must stay under the skin.
            barrel = np.hypot(P[:, 0], P[:, 1]-p.says["hinge"][1]) <= .105
            fittings = np.repeat([q.name.startswith(("HINGE PIN", "HINGE KNUCKLE", "HINGE NECK", "PILLAR ", "CHECK ", "GUIDE BRIDGE", "DOOR CHECK STRAP")) for q in parts], [len(q.V) for q in parts])
            off[barrel & fittings] = 0
        if p.slot == "behind_hatch" and r.hatch:
            # The hinge runs in the gap between shells. Count the two pin
            # barrels as part of the skin, confined to 12 mm about its axis.
            x, _, z = r.hatch[0]
            barrel = (np.abs(abs(Q[:, 1]) - .37) <= .028) & (np.hypot(Q[:, 0]-x, Q[:, 2]-z) <= .012)
            pins = np.repeat([q.name in ("FLAP PIN", "FIXED CLEVIS", "FLAP ARM", "HINGE SPRING") for q in parts], [len(q.V) for q in parts])
            off[barrel & pins] = 0
        if off.max() > slack:
            q = Q[int(off.argmax())]
            out.append(f"{m.label}: it sticks {off.max() * 1000:.0f} mm out of the skin at ({q[0]:.2f}, {q[1]:.2f}, {q[2]:.2f})")
    if p.slot in INSIDE:
        low = Q[(Q[:, 2] < r.tunnel_top - slack) & (Q[:, 2] > r.floor) & (np.abs(Q[:, 1]) < r.tunnel_half - slack) & (Q[:, 0] < r.dash)]
        if len(low) and p.slot not in ("in_tunnel", "in_floor"):
            out.append(f"{m.label}: it stands {(r.tunnel_half - np.abs(low[:, 1]).min()) * 1000:.0f} mm in the engine tunnel")
        off = r._in(Q).max()
        if off > slack:
            q = Q[int(r._in(Q).argmax())]
            out.append(f"{m.label}: it goes {off * 1000:.0f} mm into the wall at ({q[0]:.2f}, {q[1]:.2f}, {q[2]:.2f})")
    return out


# --------------------------------------------------------------------------------------------- what stands in one truck's cab
@dataclass
class Stand:
    """One slot filled."""
    place: Place
    part: Inner
    v: Values


STANDARD = "standard"


def wanted(lay) -> dict:
    """{slot: family} of what was chosen by hand."""
    got = {i: lay.one(i) for i in SLOTS if i in lay.f}
    return {i: c for i, c in got.items() if c not in ("", STANDARD)}


def filled(r: Room, want: Optional[dict] = None, own: Callable = lambda slot, m: {}, style: str = STANDARD) -> tuple:
    """([Stand], [(slot, why it does not go there)]) for a cab: in every slot the family chosen in ``want``, else its most common one; a slot without a part, or
    one whose place another part takes, keeps the simple piece. ``own(slot, part)`` = the part's own choices."""
    want, there, out, no = want or {}, places(r), {}, []
    if want:
        from .cab_inside._furniture import arrange
        there, want, no = arrange(r, there, want)
    for i, c in want.items():
        if i not in there:
            no.append((i, f"{SLOTS[i]}: this cab has no place for it"))
    for i, p in there.items():
        choice = want.get(i, "")
        if not choice and style in STYLES:
            choice = next((m.choice for m in _modules().get(i, ()) if m.label == STYLES[style]), "")
        m, why = choose(p, choice)
        if why and i in want:
            no.append((i, why))
            m = choose(p)[0]
        if m is not None:
            out[i] = Stand(p, m, values_at(m, p, r, own(i, m)))
    for i, st in sorted(out.items(), key=lambda q: (q[0] not in want, -q[1].part.weight)):      # what a part brings itself needs no other one there: the chosen ones first, then the most common
        for n in st.part.takes if i in out else ():
            if n in want and n in out:
                no.append((n, f"{out[n].part.label}: that place is taken ({small(st.part.label)})"))
            out.pop(n, None)
    if want:
        from .cab_inside._fit import arrange
        arrange(r, out, no)
    # The second pair shares the choice, but has its own opening and hinges.
    if "behind_door" in out and "door_rl" in r.doors:
        from .cab_behind import _mounts
        p = _mounts.door(r, "door_rl")
        m = out["behind_door"].part
        out["door_rl"] = Stand(p, m, values_at(m, p, r, own(p.slot, m)))
    return list(out.values()), no


FRONT_SLOTS = ("behind_engine_wall", "behind_hatch", "behind_grille", "behind_lamps", "behind_bumper")


GROUP = "Inside the cab"
FAMILIES: dict = {}
STYLES = {"work": "Work truck", "comfort": "Comfort", "show": "Show truck"}
WHOLE = Field("cab_set", "Whole cab", (Option(STANDARD, "Standard", 10.0),
              *(Option(k, label, 0.) for k, label in STYLES.items())), True, GROUP)


@functools.lru_cache(None)
def _modules():
    out = {}
    for m in SHELF.list("inner"):
        out.setdefault(m.slot, []).append(m)
    return out


def _families(shelf):
    slots = {i: {} for i in SLOTS}
    for m in shelf.list("inner"):
        slots[m.slot].setdefault(m.choice, m)
    for i, fam in slots.items():
        if len(fam) > 1:
            options = (Option(STANDARD, "Standard", 10.0), *(Option(k, FAMILIES.get(k, m.label), 0.0) for k, m in fam.items()))
            own = {k: tuple(replace(f, id=f"{i}_{f.id}", group=GROUP) for f in m.fields) for k, m in fam.items()}
            yield Field(i, SLOTS[i], options, True, GROUP), own


@functools.lru_cache(None)
def _choices():
    return tuple(_families(SHELF))


SHELF.changed.extend((_choices.cache_clear, _modules.cache_clear))


def fields(sp: dict, shelf: Optional[Shelf] = None) -> tuple:
    """Only Full offers a new interior. Keep saved choices when switching back to Automatic."""
    from . import cab_things
    full = not sp.get("design") or sp.get("quality") == "full"
    out = [WHOLE] if full or "cab_set" in sp else []
    for field, own in _families(shelf) if shelf else _choices():
        if not full and field.id not in sp:
            continue
        out.append(field)
        # A saved choice reaches this lookup before the layout validates its type.
        choice = sp.get(field.id)
        if isinstance(choice, str):
            out.extend(own.get(choice, ()))
    from . import cab_sets
    return (*out, *cab_things.fields(sp), *cab_sets.fields(sp))


AS_USUAL.update((*SLOTS, "cab_set", "drive"))
DRIVE = Field("drive", "Steering wheel", (Option(STANDARD, "On the left", 1.0), Option("right", "On the right", 0.0)), True, "Cab")


def _emptied(core: Piece, r: Room, gone: tuple, stands=()) -> Piece:
    """The cab without the simple pieces of these slots."""
    from . import slots as SL
    from .cab_inside._front import Front
    card = next((st for st in stands if isinstance(st.part, Front) and st.part.door_trim), None)
    t = core.module

    def make(v):
        w = Values(t, v._got, v.level, v.split)
        m = t.make(w) if t.id.endswith("-core") else SL._whole(t, w, v.level)
        parts = [p for p in m.parts if owner(r, p) not in gone]
        if "behind_engine_wall" in gone:
            from .cab_behind.bulkhead import recessed
            parts = recessed(parts, places(r)["behind_engine_wall"])
        if "behind_door" in gone or "behind_roof" in gone:
            from .cab_behind import _mounts
            active = {st.place.slot for st in stands if st.part.moving}
            parts = list(_mounts.attach(parts, active, r.doors["door_fl"]["hinge"]))
            if v.split:
                m = replace(m, doors={**m.doors, **dict(_mounts.shared_joints(stands))})
        if card:
            from .cab_inside._door_card import replace_trim
            parts = replace_trim(parts, card)
        model = replace(m, parts=parts, seen=m.seen or m.parts, steer=() if "in_wheel" in gone else m.steer)
        if v.split and "behind_hatch" in gone:
            from .cab_behind import _linkage
            model = _linkage.attach(model, places(r)["behind_hatch"], r.blocks[0].body)
        return model
    mod = replace(t, id=f"{t.id}-without-{'-'.join(sorted(gone))}", make=make)
    if card:
        # The door trim travels on the cab mesh. Include its finish in that mesh's cache key.
        mod = replace(mod, id=f"{mod.id}-{card.part.id}-{card.v._got.get('panel') or card.v.material}-{getattr(card.v, 'sewing', 'plain')}")
    return replace(core, module=mod, v=Values(mod, core.v._got))


def _on_door(v: Values) -> kit.Model:
    """A part on a door, as ``slots._hung`` draws those outside – and what moves in it (a handle, a lid) hangs on that door, under a name of its own."""
    from . import slots as SL
    from .parts import opened
    m = SL._HUNG[f"{v._part}.{v._module.version}"]
    own = {k: q for k, q in v._got.items() if k not in ("_part", "_doors", "_right", "_called", "_post")}
    out = m.make(Values(m, own, v.level, v.split))
    if v._post is not None:
        # Flat returns to the fixed post webs, outside the wet door module.
        for q in list(out.parts):
            if q.name not in ("PILLAR BACKING", "KEEPER PLATE", "CHECK CLEVIS"):
                continue
            x, y, z = (q.V.max(0)+q.V.min(0))/2
            if q.name == "CHECK CLEVIS":
                x, y = q.V[:, 0].max()-.004, q.V[:, 1].min()+.004
            h = .010 if q.name == "CHECK CLEVIS" else .075
            out.parts.append(kit.rbox("JAMB WEB", "steel", (.031, abs(y-v._post)+.003, h),
                                      (x, (y+v._post)/2, z), .002, 1, "pillar"))
    if v._right:
        out = placed(out, Piece(m, v, (0.0, 0.0, 0.0), (1, -1)))
    node, hinge, how, far, _on, stand = v._doors[0]
    def called(n):
        if n == "pillar":
            return "body"  # the host piece is parented to the sprung cab
        return v._called + n if n in out.doors else node                                                            # noqa: E731
    doors = {called(n): replace(d, on="" if d.on == "pillar" else called(d.on)) for n, d in out.doors.items()}
    doors[node] = kit.Door(tuple(hinge), how, far)
    parts, lamps, share = [replace(q, node=called(q.node)) for q in out.parts], out.lamps, {node: stand}
    if stand and not v.split:
        parts = opened(parts, doors, share)
        spot = [kit.Part("p", "body", np.array([q.at, np.add(q.at, q.aim)]), np.zeros((0, 3), int), np.zeros((2, 3)), node) for q in lamps]
        lamps = [replace(q, at=tuple(w.V[0].tolist()), aim=tuple((w.V[1] - w.V[0]).tolist())) for q, w in zip(lamps, opened(spot, doors, share))]
    return replace(out, parts=parts, lamps=lamps, doors=doors)


def pieces(cab: Piece, r: Room, stands: list, of: str) -> tuple:
    """(the cab's own piece without what is replaced, the pieces of what stands in it). ``cab`` = the piece of its core, where it stands on the truck."""
    from . import cab_move, slots as SL
    gone = {st.place.slot for st in stands if st.place.slot in DRAWN} | {n for st in stands for n in st.part.takes if n in DRAWN}
    out = []
    # The Full liner also supplies the door hinge. Its parent must still be the cab.
    mount = cab_move.of_slot(cab.module, "cab", ())
    for st in stands:
        p, m = st.place, st.part
        kind = "inside" if p.slot in INSIDE else "behind"
        for side in (1, -1) if p.pair else (1,):
            called = "" if p.slot == "in_wheel" else p.slot + ("_r." if side < 0 else ".")          # before the names of its own moving parts
            if p.on == "door_rl":
                called = "behind_rear_door" + ("_r." if side < 0 else ".")
            at = _r((p.at[0] + cab.at[0], side * p.at[1] + cab.at[1], p.at[2] + cab.at[2]))
            node = p.on if side > 0 else SL.right(p.on)
            if node in ("cab", "frame"):
                local = Values(m, dict(st.v._got, installed=True)) if p.slot == "behind_hatch" else st.v
                out.append(Piece(m, local, at, (1, side), node=mount if node == "cab" else "body", kind=kind, prefix=called, shelf=of))
                continue
            d = r.doors[p.on]                                          # on a door: as the parts of the outside hang there (``slots._put``)
            hinge = tuple(round(a - b, 5) for a, b in zip((d["hinge"][0], side * d["hinge"][1], d["hinge"][2]), (p.at[0], side * p.at[1], p.at[2])))
            stand = SL.stands(cab.module, cab.v).get(node, 0.0)
            post = round(float(r.across(r.hip[0], r.floor+.3))-.142-p.at[1], 5) if p.slot == "behind_door" else None
            hung = replace(m, id=f"{m.id}-{node}", make=_on_door)
            out.append(Piece(hung, Values(hung, {**st.v._got, "_part": f"{of}.{m.id}", "_doors": ((node, hinge, d["how"], d["far"] * side, "", float(stand)),), "_right": side < 0, "_called": called, "_post": post}), at, node=mount, kind=kind, shelf=of))
            SL._HUNG[f"{of}.{m.id}.{m.version}"] = m
    return (_emptied(cab, r, tuple(sorted(gone)), stands) if gone else cab), out
