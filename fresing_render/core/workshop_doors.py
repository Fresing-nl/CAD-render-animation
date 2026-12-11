"""Doors that open – the shapes and the rig, without Blender (PROTOTYPE of prep P0622, branch prep/0622-doors-that-open;
the design: ``tasks/0622_prep/DESIGN.md``).

A door hangs in one opening of ``core/workshop.py`` (kinds ``door``, ``double``, ``roller``, ``sectional``, ``gate``;
a window never opens here). Everything is worked out in the **door's own frame** (``frame(spec)``):

* origin = the opening's middle on the wall's centre line, at the sill (a door: the floor);
* +y = ``inner`` (the side the leaf and its gear are on – ``Opening.flip`` swaps it), z = up, x = y x z.

The door's choices are the opening's (``kind``, ``width``, ``height``, ``open``, ``flip``, ``material``) plus a few keys
of its own that ``core/workshop.py`` keeps in ``Opening.more`` (it keeps keys it does not know and writes them out
again): ``hand`` ("left" / "right": where the hinge of a single leaf is, seen from the side it opens to), ``style``
(a gate: "swing" / "sliding"), ``swing`` (the largest angle of a hinged leaf, degrees). ``door_of(opening)`` reads
them with their defaults; nothing else is saved – every mesh is made again from these.

``model(spec, door)`` gives the door as ``Model``: its **pieces** (``Piece``: a ``core.workshop.Part`` written in the
coordinates of the empty it hangs on, the surface kinds of 0618, so 0621's looks apply), the **empties** (hinges,
carriers: name, place in the door's frame) and the **joints** (kind, the empty that is their base, axis, limits, which
piece they move, a follower's leader). A curtain or a row of panels moves by **Geometry Nodes** fed by the joint's
value (``Piece.travel``: "roll" or "panels"); ``track_point`` is the sectional door's path in plain Python – the
nodes compute the same.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import workshop as W

KINDS = ("door", "double", "roller", "sectional", "gate")       # what opens (a window never does)
HANDS = ("left", "right")
STYLES = ("swing", "sliding")

FRAME = 0.05            # the frame's width (as core.workshop's still doors)
LEAF_T = {"door": 0.045, "double": 0.045, "gate": 0.07}
SLAT = 0.10             # a roller curtain's rows (m): the curtain is cut at every row so the part that winds up
#                         into the hood folds away row by row, the rows under it keep their look
PANEL = 0.60            # a sectional door's usual panel height
TRACK_GAP = 0.06        # roller / sectional: the curtain's plane, in front of the wall's inner face
RISE_GAP = 0.05         # sectional: the bend starts this far above the opening
CHORD_STEPS = 2         # secant steps for the upper roller (the nodes do the same): < 0.1 mm
SWING = 90.0            # a hinged leaf's largest angle (degrees); "swing" in ``more`` changes it (30 … 180)


@dataclass
class Door:
    kind: str
    hand: str = "left"
    style: str = "swing"
    swing: float = SWING


def door_of(o: W.Opening) -> Door:
    """The door's choices: its kind and the keys of ``Opening.more`` with their defaults (a wrong value = the
    default; ``problems`` names it)."""
    m = o.more or {}
    hand = m.get("hand", "left")
    style = m.get("style", "swing")
    swing = m.get("swing", SWING)
    return Door(o.kind,
                hand if hand in HANDS else "left",
                style if style in STYLES else "swing",
                float(swing) if isinstance(swing, (int, float)) and math.isfinite(swing) else SWING)


def opens(o: W.Opening) -> bool:
    return o.kind in KINDS


# ----------------------------------------------------------------------------------------------------------------------
# where a door is
# ----------------------------------------------------------------------------------------------------------------------

def frame(spec: dict) -> list:
    """The door's frame as a 4 x 4 matrix (rows, world = M @ local): x = inner x up, y = inner, z = up, origin = the
    opening's middle on the wall's centre line at its sill."""
    (cx, cy), (ix, iy) = spec["centre"], spec["inner"]
    xx, xy = iy, -ix                                             # inner x up
    return [[xx, ix, 0.0, cx],
            [xy, iy, 0.0, cy],
            [0.0, 0.0, 1.0, max(spec["sill"], 0.0)],
            [0.0, 0.0, 0.0, 1.0]]


def clear_height(spec: dict) -> float:
    """The height the door fills (an opening is cut down to its wall, as core.workshop builds it)."""
    return max(0.2, min(spec["height"], spec["wall_height"] - max(spec["sill"], 0.0)))


# ----------------------------------------------------------------------------------------------------------------------
# the sectional door's track
# ----------------------------------------------------------------------------------------------------------------------

def track(spec: dict) -> tuple:
    """(rise, radius, run): the track goes straight up to ``rise`` over the sill, turns into the room on a quarter
    circle of ``radius`` and runs level for ``run`` – far enough for the whole door to lie on it when open."""
    ht = clear_height(spec)
    radius = 0.38 if ht <= 5.0 else 0.50                         # the usual 15" bend; 20" for tall doors
    rise = ht + RISE_GAP
    run = max(0.3, 2.0 * ht - rise - radius * math.pi / 2.0 + 0.25)
    return rise, radius, run


def headroom(spec: dict) -> float:
    """What a sectional door needs above its opening for the bend and the level track."""
    rise, radius, _ = track(spec)
    return rise - clear_height(spec) + radius + 0.12


def track_point(s: float, rise: float, radius: float) -> tuple:
    """(y, z) of the point ``s`` metres along the track from the sill (y into the room from the curtain's plane)."""
    u = min(max((s - rise) / radius, 0.0), math.pi / 2.0)
    z = min(s, rise) + radius * math.sin(u)
    y = radius * (1.0 - math.cos(u)) + max(s - rise - radius * math.pi / 2.0, 0.0)
    return y, z


def panel_place(s0: float, lift: float, pitch: float, rise: float, radius: float) -> tuple:
    """A panel whose lower edge sits at ``s0`` when closed, with the door ``lift`` metres open: ((y, z) of its lower
    edge, (dy, dz) the unit direction to its upper edge) – its two rollers on the track (the same as the nodes)."""
    yb, zb = track_point(s0 + lift, rise, radius)

    def chord(x):
        y, z = track_point(x, rise, radius)
        return math.hypot(y - yb, z - zb)

    # the upper roller one PANEL away (a chord), not one panel's length along the bend: a fixed-point step, then
    # secant steps (a division by nothing adds nothing – as Blender's Math node does)
    s1 = s0 + lift + pitch
    c1 = chord(s1)
    s2 = s1 + pitch - c1
    c2 = chord(s2)
    for _ in range(CHORD_STEPS):
        d = c2 - c1
        s1, c1, s2 = s2, c2, s2 + ((pitch - c2) * (s2 - s1) / d if d != 0.0 else 0.0)
        c2 = chord(s2)
    yt, zt = track_point(s2, rise, radius)
    L = math.hypot(yt - yb, zt - zb) or 1.0
    return (yb, zb), ((yt - yb) / L, (zt - zb) / L)


# ----------------------------------------------------------------------------------------------------------------------
# the model
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Empty:
    key: str                    # "hinge 1" …
    at: tuple                   # (x, y, z) in the door's frame
    on: str = ""                # the empty it hangs on ("" = the door's own empty)


@dataclass
class Piece:
    key: str                    # "leaf 1", "bar", "curtain", "panels"
    words: str                  # the part's name in 2 Structure
    part: W.Part                # in the coordinates of ``on``
    on: str = ""                # the empty it hangs on ("" = the door's own empty)
    travel: str = ""            # "" / "roll" / "panels": moved by nodes from the joint's value
    attrs: dict = field(default_factory=dict)   # per point attributes for the nodes ("fr_s0": [..])


@dataclass
class Joint:
    key: str                    # "leaf 1" …
    kind: str                   # "ROTATE" / "SLIDE"
    base: str                   # the empty it sits on ("" = the door's own empty)
    origin: tuple               # in the door's frame
    direction: tuple
    limits: tuple               # (lo, hi) rad / m
    moves: str = ""             # the piece it moves ("" = nothing: the nodes follow its value)
    follows: str = ""           # a follower: the key of its leader (ratio 1)
    travel: float = 0.0         # the value that is "fully open"


@dataclass
class Model:
    empties: list
    pieces: list
    joints: list
    nodes: dict = field(default_factory=dict)       # the nodes' numbers: lift input's partner values


def _hinged(spec: dict, d: Door) -> Model:
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    lt = LEAF_T[d.kind]
    clear = wd - 2 * FRAME
    n = 2 if d.kind in ("double", "gate") else 1
    lw = clear / n - 0.006
    off = t / 2 - lt / 2 - 0.005
    hi = math.radians(min(max(d.swing, 30.0), 180.0))
    empties, pieces, joints = [], [], []
    # which jamb each leaf hangs on: a single leaf by its hand; a pair on both
    sides = [1.0 if d.hand == "left" else -1.0] if n == 1 else [-1.0, 1.0]
    for k, sx in enumerate(sides, start=1):
        key = f"leaf {k}"
        hx = sx * clear / 2
        empties.append(Empty(f"hinge {k}", (hx, off, 0.0)))
        p = W.Part(key, "openings")
        ex = -sx                                                  # along the leaf, from its hinge to its free edge
        p.box((ex * lw / 2, 0.0), (1.0, 0.0), lw, lt, 0.01, ht - FRAME - 0.005, "leaf", "")
        hxp = ex * (lw - 0.09)                                    # the handle, near the free edge, both faces
        for sd in (-1.0, 1.0):
            q = sd * (lt / 2 + 0.03)
            p.beam((hxp - 0.06, q, 1.05), (hxp + 0.06, q, 1.05), 0.02, 0.02, "hardware")
        pieces.append(Piece(key, f"Leaf {k}" if n > 1 else "Leaf", p, on=f"hinge {k}"))
        # turning the leaf from along ex towards +y: about +z when ex = +1, about -z when ex = -1
        joints.append(Joint(key, "ROTATE", f"hinge {k}", (hx, off, 0.0), (0.0, 0.0, ex), (0.0, hi), moves=key,
                            follows="leaf 1" if k == 2 else "", travel=math.radians(90.0)))
    return Model(empties, pieces, joints)


def _sliding_gate(spec: dict, d: Door) -> Model:
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    sx = 1.0 if d.hand == "left" else -1.0                       # the side it runs to
    lw = wd + 0.30
    y = t / 2 + 0.10
    p = W.Part("gate", "openings")
    p.box((0.0, 0.0), (1.0, 0.0), lw, 0.07, 0.05, ht - 0.02, "leaf", "")
    p.beam((-lw / 2, 0.0, 0.02), (lw / 2, 0.0, 0.02), 0.08, 0.06, "hardware")    # the bottom rail on its wheels
    rail = W.Part("rail", "openings")
    rail.beam((-wd / 2 - 0.2 if sx > 0 else -wd * 1.5 - 0.3, y, 0.005),
              (wd * 1.5 + 0.3 if sx > 0 else wd / 2 + 0.2, y, 0.005), 0.06, 0.01, "hardware")
    empties = [Empty("carrier", (0.0, y, 0.0))]
    return Model(empties,
                 [Piece("gate", "Gate", p, on="carrier"), Piece("rail", "Floor rail", rail)],
                 [Joint("gate", "SLIDE", "carrier", (0.0, y, 0.0), (sx, 0.0, 0.0), (0.0, wd + 0.1), moves="gate",
                        travel=wd + 0.1)])


def _roller(spec: dict, d: Door) -> Model:
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    y = t / 2 + TRACK_GAP
    bar = W.Part("bar", "openings")
    bar.beam((-wd / 2, 0.0, 0.04), (wd / 2, 0.0, 0.04), 0.07, 0.08, "hardware")
    cur = W.Part("curtain", "openings")
    rows = max(1, int(math.ceil((ht + 0.05 - 0.08) / SLAT)))
    z0, z1 = 0.08, ht + 0.05
    for i in range(rows):
        a, b = z0 + (z1 - z0) * i / rows, z0 + (z1 - z0) * (i + 1) / rows
        for side in (-1.0, 1.0):                                  # both faces of a 20 mm curtain
            yy = side * 0.01
            p0, p1 = (-wd / 2, yy), (wd / 2, yy)
            if side < 0:
                cur.wallrect(p0, p1, a, b, -wd / 2, wd / 2, "leaf", "")
            else:
                cur.wallrect(p1, p0, a, b, wd / 2, -wd / 2, "leaf", "")
    top = ht + 0.05
    empties = [Empty("carrier", (0.0, y, 0.0))]
    return Model(empties,
                 [Piece("bar", "Bottom bar", bar, on="carrier"),
                  Piece("curtain", "Curtain", cur, on="carrier", travel="roll")],
                 [Joint("bar", "SLIDE", "", (0.0, y, 0.0), (0.0, 0.0, 1.0), (0.0, max(0.0, ht - 0.15)), moves="bar",
                        travel=max(0.0, ht - 0.15))],
                 {"top": top})


def _sectional(spec: dict, d: Door) -> Model:
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    y = t / 2 + TRACK_GAP
    n = max(2, int(round(ht / PANEL)))
    ph = ht / n
    rise, radius, _run = track(spec)
    p = W.Part("panels", "openings")
    s0 = []
    for k in range(n):
        lo = k * ph
        before = len(p.V)
        p.box((0.0, 0.0), (1.0, 0.0), wd, 0.045, lo + 0.004, lo + ph - 0.004, "leaf", "")
        s0 += [lo] * (len(p.V) - before)
    return Model([Empty("track", (0.0, y, 0.0))],
                 [Piece("panels", "Panels", p, on="track", travel="panels", attrs={"fr_s0": s0})],
                 [Joint("lift", "SLIDE", "track", (0.0, y, 0.0), (0.0, 0.0, 1.0), (0.0, ht + RISE_GAP),
                        travel=ht + RISE_GAP)],                  # open: its lowest edge at the start of the bend
                 {"rise": rise, "radius": radius, "pitch": ph})


def model(spec: dict, d: Door | None = None) -> Model:
    """The door that hangs in the opening of ``opening_spec`` ``spec``."""
    d = d or Door(spec["kind"])
    if d.kind in ("door", "double") or (d.kind == "gate" and d.style == "swing"):
        return _hinged(spec, d)
    if d.kind == "gate":
        return _sliding_gate(spec, d)
    if d.kind == "roller":
        return _roller(spec, d)
    if d.kind == "sectional":
        return _sectional(spec, d)
    raise W.WorkshopError(f"A {spec['kind']} does not open.")


def words(kind: str) -> str:
    return W.OPENINGS[kind].words


# ----------------------------------------------------------------------------------------------------------------------
# checks (the page's problems line adds these to core.workshop.check's)
# ----------------------------------------------------------------------------------------------------------------------

def problems(ws: W.Workshop) -> list:
    """What does not fit for a door that opens: a sectional door's tracks under the wall's top, a sliding gate's
    run beside its opening, a door choice that holds what it should not."""
    out = []
    for o in ws.openings:
        if not opens(o):
            continue
        m = o.more or {}
        name = f"The {words(o.kind).lower()} {o.id}"
        if "hand" in m and m["hand"] not in HANDS:
            out.append(W.Problem("number", f"{name}: its hinge side is not left or right.", ("opening", o.id), {}))
        if "style" in m and m["style"] not in STYLES:
            out.append(W.Problem("number", f"{name}: a gate swings or slides.", ("opening", o.id), {}))
        try:
            spec = W.opening_spec(ws, o.id)
        except W.WorkshopError:
            continue                                               # core.workshop.check names it
        d = door_of(o)
        if o.kind == "sectional":
            need = headroom(spec)
            room = spec["wall_height"] - max(spec["sill"], 0.0) - spec["height"]
            if room < need - 1e-6:
                out.append(W.Problem("headroom", name + " needs {need} above it for the bend of its tracks; the "
                                     "wall leaves {room}. Make the door lower or the wall higher.", ("opening", o.id),
                                     {"need": (need, "distance"), "room": (max(room, 0.0), "distance")}))
        if o.kind == "gate" and d.style == "sliding":
            L = ws.length(o.wall)
            sx = 1.0 if d.hand == "left" else -1.0
            # the wall's direction a -> b is +along; the door's x is +along or -along by the side the gear is on
            along_is_x = (spec["along"][0] * spec["inner"][1] - spec["along"][1] * spec["inner"][0]) > 0
            to_b = (sx > 0) == along_is_x
            free = (L - o.at - o.width / 2) if to_b else (o.at - o.width / 2)
            if free < o.width + 0.1 - 1e-6:
                out.append(W.Problem("slide_room", name + " slides {need} along the wall; there is {free} of wall "
                                     "beside it. Let it run to the other side or make it narrower.",
                                     ("opening", o.id),
                                     {"need": (o.width + 0.1, "distance"), "free": (max(free, 0.0), "distance")}))
    return out
