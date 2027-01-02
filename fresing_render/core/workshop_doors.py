"""Doors that open – the shapes and the rig, without Blender (task 0622a, from prep P0622; the design:
``tasks/0622_prep/DESIGN.md``).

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
HOODS = ("open", "box")  # roller door: the roll shows on two end plates, or sits in a closed hood
COIL_BARREL = 0.08      # roller door: the barrel's radius the curtain winds onto
COIL_LAYER = 0.022      # one turn of the roll: the curtain's 20 mm and a little play
COIL_CLEAR = 0.05       # between the guides' top and the full roll's lowest point
GUIDE_OVER = 0.05       # the guides end this far above the opening
SLAT_COIL = 0.05        # a winding curtain's rows (the roll is drawn by them: shorter rows, a rounder roll)


@dataclass
class Door:
    kind: str
    hand: str = "left"
    style: str = "swing"
    swing: float = SWING
    hood: str = "open"
    material: str = ""          # the opening's leaf choice (task 0621d: the leaves wear it; "" = the kind's standard)


def leaf_choice(d: Door) -> str:
    """The choice a leaf of door ``d`` wears: the opening's own, else the standard of its kind – a roller door's slats,
    a sectional door's panels, a steel leaf (task 0621d: 0620's look hook knows no opening, so the leaf says it)."""
    from . import workshop_looks as WL
    return d.material or WL.default_choice("leaf", opening=d.kind)


def door_of(o: W.Opening) -> Door:
    """The door's choices: its kind and the keys of ``Opening.more`` with their defaults (a wrong value = the
    default; ``problems`` names it)."""
    m = o.more or {}
    hand = m.get("hand", "left")
    style = m.get("style", "swing")
    swing = m.get("swing", SWING)
    hood = m.get("hood", "open")
    return Door(o.kind,
                hand if hand in HANDS else "left",
                style if style in STYLES else "swing",
                float(swing) if isinstance(swing, (int, float)) and math.isfinite(swing) else SWING,
                hood if hood in HOODS else "open",
                o.material if isinstance(o.material, str) else "")


def opens(o: W.Opening) -> bool:
    return o.kind in KINDS and not ({"door", "gate"} & o.more.get("fittings", {}).keys())


# ----------------------------------------------------------------------------------------------------------------------
# where a door is
# ----------------------------------------------------------------------------------------------------------------------

def frame(spec: dict) -> list:
    """The door's frame as a 4 x 4 matrix (rows, world = M @ local): x = inner x up, y = inner, z = up, origin = the
    opening's middle on the wall's centre line at its sill, on its building's floor level (task 0630b)."""
    (cx, cy), (ix, iy) = spec["centre"], spec["inner"]
    xx, xy = iy, -ix                                             # inner x up
    return [[xx, ix, 0.0, cx],
            [xy, iy, 0.0, cy],
            [0.0, 0.0, 1.0, max(spec["sill"], 0.0) + float(spec.get("level", 0.0))],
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


def roll_travel(spec: dict) -> float:
    """How far a roller door's bottom bar goes up: to just under the guides' top."""
    return max(0.0, clear_height(spec) - 0.15)


def coil(spec: dict) -> dict:
    """A roller door's roll, in the curtain's frame (y into the room from the curtain's plane, z up from the sill):
    the guides end at ``guide``; the barrel's axle at (``axle_y``, ``axle_z``) lies so that the FULL roll (radius
    ``full``) touches the curtain's plane and clears the guides; ``core`` = the first turn's radius (barrel + half
    the curtain), ``layer`` = one turn's growth; ``top`` = where the curtain's top edge is when the door is shut (it
    is fixed to the barrel there: the straight run from the guides' top to the empty barrel)."""
    ht = clear_height(spec)
    guide = ht + GUIDE_OVER
    core = COIL_BARREL + 0.011
    most = roll_travel(spec) + 0.3                                # what is wound when open, and a little more
    full = math.sqrt(core * core + COIL_LAYER * most / math.pi)
    ay, az = full, guide + full + COIL_CLEAR
    d2 = ay * ay + (az - guide) ** 2
    return {"guide": guide, "core": core, "layer": COIL_LAYER, "axle_y": ay, "axle_z": az, "full": full,
            "top": guide + math.sqrt(d2 - core * core)}


def _theta(a: float, core: float, layer: float) -> float:
    """The turn (radians) at which ``a`` metres of curtain are wound on (an Archimedes spiral r = core + layer θ/2π;
    its length core θ + layer θ² / 4π)."""
    return 2.0 * math.pi / layer * (math.sqrt(core * core + layer * max(a, 0.0) / math.pi) - core)


def _span(r: float, c: dict) -> tuple:
    """The free run from the guides' top to the roll of radius r: (length, the touch point's angle round the axle)."""
    vy, vz = -c["axle_y"], c["guide"] - c["axle_z"]
    d = math.sqrt(vy * vy + vz * vz)
    return math.sqrt(max(d * d - r * r, 0.0)), math.atan2(vz, vy) - math.acos(min(r / d, 1.0))


def wound(lift: float, c: dict) -> float:
    """How much curtain is on the roll when the bar is ``lift`` up: the lift, and what the free run gave up as the
    roll grew (one fixed-point step; the nodes take the same step)."""
    s0, _ = _span(c["core"], c)
    w = lift
    for _ in range(2):
        r = c["core"] + c["layer"] * _theta(w, c["core"], c["layer"]) / (2.0 * math.pi)
        w = max(lift + s0 - _span(r, c)[0], 0.0)
    return w


def curtain_point(m: float, w: float, lift: float, c: dict) -> tuple:
    """(y, z) of the curtain's point that stands ``m`` up from the sill when the door is shut, ``w`` across the
    curtain (+ into the room), with the bar ``lift`` up: in the guides, on the free run, or wound on the roll."""
    core, layer, G = c["core"], c["layer"], c["guide"]
    on = wound(lift, c)
    tw = _theta(on, core, layer)
    rw = core + layer * tw / (2.0 * math.pi)
    span, phi_t = _span(rw, c)
    mm = m + lift
    if mm <= G:
        return w, mm
    ty, tz = c["axle_y"] + rw * math.cos(phi_t), c["axle_z"] + rw * math.sin(phi_t)
    dy, dz = ty / span, (tz - G) / span
    if mm <= G + span:
        k = mm - G
        return dy * k + dz * w, G + dz * k - dy * w
    a = on - (mm - G - span)                                      # from the curtain's top edge on the barrel
    t = _theta(a, core, layer)
    r = core + layer * t / (2.0 * math.pi) - w
    phi = phi_t - (tw - t)
    return c["axle_y"] + r * math.cos(phi), c["axle_z"] + r * math.sin(phi)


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


SWING_STEP = 0.5        # degrees: the swing cap is found in these steps (task 0699)


def _leaf_outline(spec: dict, d: Door) -> list:
    """One leaf of a hinged door in its hinge's coordinates, closed (x along the leaf from its hinge, y across): points
    every 5 mm round the leaf's edge and its handles' corners – what can meet the wall when it turns past 90°."""
    t, wd = spec["thickness"], spec["width"]
    lt = LEAF_T[d.kind]
    n = 2 if d.kind in ("double", "gate") else 1
    lw = (wd - 2 * FRAME) / n - 0.006
    steps = max(2, int(lw / 0.005))
    pts = [(lw * i / steps, sd * lt / 2) for i in range(steps + 1) for sd in (-1.0, 1.0)]
    pts += [(0.0, lt * (i / 8.0 - 0.5)) for i in range(9)] + [(lw, lt * (i / 8.0 - 0.5)) for i in range(9)]
    hxp = lw - 0.09                                               # the handles (as ``_hinged`` draws them)
    for sd in (-1.0, 1.0):
        q = sd * (lt / 2 + 0.03)
        for dx in (-0.07, 0.07):
            for dy in (-0.01, 0.01):
                pts.append((hxp + dx, q + dy))
    return pts


def max_swing(spec: dict, d: Door) -> float:
    """The largest angle (degrees, at most 180, in ``SWING_STEP`` steps) a hinged leaf of door ``d`` turns to before
    it meets the wall beside its opening (task 0699, review 0666 B 0622a-3: at 180° the leaf went 90 mm into the
    wall – its hinge sits inside the wall's thickness). The same for every leaf of a pair (they are mirror images)."""
    if d.kind not in ("door", "double", "gate") or (d.kind == "gate" and d.style != "swing"):
        return 180.0
    t, wd = spec["thickness"], spec["width"]
    lt = LEAF_T[d.kind]
    off = t / 2 - lt / 2 - 0.005
    hx = (wd - 2 * FRAME) / 2                                    # the hinge (on the +x jamb; the leaf runs to -x)
    pts = _leaf_outline(spec, d)
    lw = (wd - 2 * FRAME) / (2 if d.kind in ("double", "gate") else 1) - 0.006
    corner = (wd / 2, t / 2)                                     # the wall's edge beside the opening, inner face

    def clear(deg: float) -> bool:
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        # the leaf runs from the hinge to -x and turns about -z (``_hinged``: direction (0, 0, ex), ex = -1)
        for (u, v) in pts:
            x, y = -u, v
            qx, qy = hx + x * c + y * s, off - x * s + y * c
            if qx > wd / 2 + 1e-6 and abs(qy) < t / 2 - 1e-6:
                return False
        # the wall's edge inside the leaf (the leaf lying across it)
        px, py = corner[0] - hx, corner[1] - off
        u, v = -(px * c - py * s), px * s + py * c               # back into the leaf's own coordinates
        return not (0.0 < u < lw and abs(v) < lt / 2)

    deg = 180.0
    while deg > 30.0 and not clear(deg):
        deg -= SWING_STEP
    return deg


def _hinged(spec: dict, d: Door) -> Model:
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    lt = LEAF_T[d.kind]
    clear = wd - 2 * FRAME
    n = 2 if d.kind in ("double", "gate") else 1
    lw = clear / n - 0.006
    off = t / 2 - lt / 2 - 0.005
    hi = math.radians(min(max(d.swing, 30.0), 180.0, max_swing(spec, d)))   # task 0699: never into its own wall
    empties, pieces, joints = [], [], []
    # which jamb each leaf hangs on: a single leaf by its hand; a pair on both
    sides = [1.0 if d.hand == "left" else -1.0] if n == 1 else [-1.0, 1.0]
    for k, sx in enumerate(sides, start=1):
        key = f"leaf {k}"
        hx = sx * clear / 2
        empties.append(Empty(f"hinge {k}", (hx, off, 0.0)))
        p = W.Part(key, "openings")
        ex = -sx                                                  # along the leaf, from its hinge to its free edge
        p.box((ex * lw / 2, 0.0), (1.0, 0.0), lw, lt, 0.01, ht - FRAME - 0.005, "leaf", leaf_choice(d))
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
    p.box((0.0, 0.0), (1.0, 0.0), lw, 0.07, 0.05, ht - 0.02, "leaf", leaf_choice(d))
    p.beam((-lw / 2, 0.0, 0.02), (lw / 2, 0.0, 0.02), 0.08, 0.06, "hardware")    # the bottom rail on its wheels
    rail = W.Part("rail", "openings")
    rail.beam((-wd / 2 - 0.2 if sx > 0 else -wd * 1.5 - 0.3, y, 0.005),
              (wd * 1.5 + 0.3 if sx > 0 else wd / 2 + 0.2, y, 0.005), 0.06, 0.01, "hardware")
    empties = [Empty("carrier", (0.0, y, 0.0))]
    return Model(empties,
                 [Piece("gate", "Gate", p, on="carrier"), Piece("rail", "Floor rail", rail)],
                 [Joint("gate", "SLIDE", "carrier", (0.0, y, 0.0), (sx, 0.0, 0.0), (0.0, wd + 0.1), moves="gate",
                        travel=wd + 0.1)])


def slide_reach(spec: dict, d: Door) -> float:
    """How far from the opening's middle a sliding gate reaches along its run: the open gate's far end or its floor
    rail's, whichever is further (task 0699: the room the check asks for)."""
    m = _sliding_gate(spec, d)
    jd = m.joints[0]
    gate = next(p for p in m.pieces if p.key == "gate")
    rail = next(p for p in m.pieces if p.key == "rail")
    far = max(abs(v[0] + jd.direction[0] * jd.limits[1]) for v in gate.part.V)
    return max(far, max(abs(v[0]) for v in rail.part.V))


def _roller(spec: dict, d: Door) -> Model:
    """The bottom bar (the joint's part) and the curtain: rows from the bar to the barrel; the nodes put each row in
    the guides, on the free run or wound on the roll (``curtain_point``)."""
    t, wd = spec["thickness"], spec["width"]
    y = t / 2 + TRACK_GAP
    c = coil(spec)
    travel = roll_travel(spec)
    bar = W.Part("bar", "openings")
    bar.beam((-wd / 2, 0.0, 0.04), (wd / 2, 0.0, 0.04), 0.07, 0.08, "hardware")
    cur = W.Part("curtain", "openings")
    z0, z1 = 0.08, c["top"]
    rows = max(1, int(math.ceil((z1 - z0) / SLAT_COIL)))
    for i in range(rows):
        a, b = z0 + (z1 - z0) * i / rows, z0 + (z1 - z0) * (i + 1) / rows
        for side in (-1.0, 1.0):                                  # both faces of a 20 mm curtain
            yy = side * 0.01
            p0, p1 = (-wd / 2, yy), (wd / 2, yy)
            if side < 0:
                cur.wallrect(p0, p1, a, b, -wd / 2, wd / 2, "leaf", leaf_choice(d))
            else:
                cur.wallrect(p1, p0, a, b, wd / 2, -wd / 2, "leaf", leaf_choice(d))
    empties = [Empty("carrier", (0.0, y, 0.0))]
    return Model(empties,
                 [Piece("bar", "Bottom bar", bar, on="carrier"),
                  Piece("curtain", "Curtain", cur, on="carrier", travel="roll")],
                 [Joint("bar", "SLIDE", "", (0.0, y, 0.0), (0.0, 0.0, 1.0), (0.0, travel), moves="bar",
                        travel=travel)],
                 {k: c[k] for k in ("guide", "core", "layer", "axle_y", "axle_z")})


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
        p.box((0.0, 0.0), (1.0, 0.0), wd, 0.045, lo + 0.004, lo + ph - 0.004, "leaf", leaf_choice(d))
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


def still(spec: dict, d: Door | None = None, opened: float = 0.0) -> list:
    """Task 0820c: the door as a picture of itself, for a building nobody stands in – [(piece, its points in the door's
    frame, n x 3)] with the door ``opened`` (0 … 1, as ``Opening.open``): point for point where the hung door's objects and
    nodes put them (``blender/maker_doors``)."""
    import numpy as np
    m = model(spec, d)
    at = {}
    for e in m.empties:
        at[e.key] = tuple(np.add(at.get(e.on, (0.0, 0.0, 0.0)), e.at))
    lead = next(j for j in m.joints if not j.follows)
    value = min(max(opened, 0.0), 1.0) * lead.travel
    out = []
    for p in m.pieces:
        co = np.asarray(p.part.V, float).reshape(-1, 3)
        j = next((j for j in m.joints if j.moves == p.key), None)
        if p.travel == "roll" and len(co):
            c = m.nodes
            rows, back = np.unique(co[:, 1:], axis=0, return_inverse=True)
            co[:, 1:] = np.array([curtain_point(z, y, value, c) for y, z in rows])[back.ravel()]
        elif p.travel == "panels" and len(co):
            s0 = np.asarray(p.attrs["fr_s0"], float)
            ends = {s: panel_place(s, value, m.nodes["pitch"], m.nodes["rise"], m.nodes["radius"]) for s in set(s0.tolist())}
            e = np.array([(*ends[s][0], *ends[s][1]) for s in s0.tolist()])
            u, w = co[:, 2] - s0, co[:, 1].copy()
            co[:, 1], co[:, 2] = e[:, 0] + u * e[:, 2] + w * e[:, 3], e[:, 1] + u * e[:, 3] - w * e[:, 2]
        elif j is not None:
            v = min(max(value, j.limits[0]), j.limits[1])
            if j.kind == "SLIDE":
                co = co + np.asarray(j.direction, float) * v
            elif v:                                               # about the upright axis at its hinge
                a = v * j.direction[2]
                x, y = co[:, 0].copy(), co[:, 1].copy()
                co[:, 0], co[:, 1] = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        out.append((p, co + np.asarray(at.get(p.on, (0.0, 0.0, 0.0)), float)))
    return out


def words(kind: str) -> str:
    return W.OPENINGS[kind].words


# ----------------------------------------------------------------------------------------------------------------------
# the room a door takes (task 0834a)
# ----------------------------------------------------------------------------------------------------------------------

PASSAGE = 1.5           # m: this far from the wall's faces nothing may hang lower than the door's head


@dataclass
class Taken:
    """One upright box a door needs, in the door's own frame (``frame(spec)``: x along the wall, y into the room from
    the wall's centre line, z up from the sill)."""
    what: str                   # "way", "leaf", "gate", "roll", "track" or "hole" – see ``room_taken``
    lo: tuple
    hi: tuple


def room_taken(spec: dict, d: Door | None = None) -> list:
    """**The room the opening of ``spec`` takes, shut, open and on the way between** – the one call for everything
    that must stay clear of a door (the overhead crane and its runway today, ``core/workshop_runway.py``; cranes of
    other kinds and ready-made backgrounds ask the same). ``spec`` = ``core.workshop.opening_spec``, ``d`` =
    ``door_of(opening)``. ``[Taken, …]``, boxes in the door's frame; ``taken_in(spec, d)`` gives them in the world.

    * ``"way"`` – the way through: the opening's width and height, through the wall and ``PASSAGE`` on both its sides
      (a leaf on the other side – ``flip`` – leaves the way into the room as it is).
      Only what **stands still** may not be in it (a beam, a bracket, a column); a crane that drives past is no fault.
    * ``"leaf"`` – hinged leaves (door, double door, swing gate) over their whole turn, up to the angle they open to.
    * ``"gate"`` – a sliding gate over its whole run, with its floor rail.
    * ``"roll"`` – a roller door: its guides with the curtain, and the full roll with its end plates or hood.
    * ``"track"`` – a sectional door: the upright tracks, the bend, and the level tracks the whole door lies on when
      it is open.
    * ``"hole"`` – a window: nothing can be fixed to the wall there (it does not open, so it takes no more).

    Nothing at all may be in the last five, moving or not. The boxes hold the shapes of ``model`` at every position
    and of the still frame ``core.workshop`` builds (``tests/test_crane_doors_0834.py``); keep them in step."""
    d = d or Door(spec["kind"])
    t, wd, ht = spec["thickness"], spec["width"], clear_height(spec)
    w2, face = wd / 2.0, t / 2.0
    if d.kind not in KINDS:
        return [Taken("hole", (-w2, -face, 0.0), (w2, face + 0.05, ht))]
    out = [Taken("way", (-w2, -face - PASSAGE, 0.0), (w2, face + PASSAGE, ht))]
    if d.kind in ("door", "double") or (d.kind == "gate" and d.style == "swing"):
        lt = LEAF_T[d.kind]
        n = 2 if d.kind in ("double", "gate") else 1
        lw = (wd - 2 * FRAME) / n - 0.006
        turn = math.radians(min(max(d.swing, 30.0), 180.0, max_swing(spec, d)))
        side = lt + 0.05                                         # the leaf's thickness and its handle
        deep = lw * math.sin(min(turn, math.pi / 2.0))
        past = max(0.0, -lw * math.cos(turn)) + side             # beyond 90 degrees: beside the opening
        left = w2 + (past if n == 2 or d.hand == "right" else 0.0)
        right = w2 + (past if n == 2 or d.hand != "right" else 0.0)
        out.append(Taken("leaf", (-left, -face - 0.02, 0.0), (right, face + deep + side, ht)))
    elif d.kind == "gate":
        far = slide_reach(spec, d)
        near = w2 + 0.2
        lo, hi = (-near, far) if d.hand == "left" else (-far, near)
        out.append(Taken("gate", (lo, -face - 0.02, -0.02), (hi, face + 0.16, ht)))
    elif d.kind == "roller":
        c = coil(spec)
        back = face + TRACK_GAP + c["axle_y"] + c["full"] + 0.06
        out.append(Taken("roll", (-w2 - 0.09, -face, 0.0), (w2 + 0.09, face + TRACK_GAP + 0.06, c["guide"])))
        out.append(Taken("roll", (-w2 - 0.15, face, c["guide"] - 0.02),
                         (w2 + 0.15, back, c["axle_z"] + c["full"] + 0.06)))
    else:
        rise, radius, run = track(spec)
        y0 = face + TRACK_GAP
        x = w2 + 0.08
        out.append(Taken("track", (-x, -face, 0.0), (x, y0 + 0.08, rise)))
        out.append(Taken("track", (-x, face, rise - 0.03), (x, y0 + radius + 0.06, rise + radius + 0.06)))
        out.append(Taken("track", (-x, y0 + radius, rise + radius - 0.05),
                         (x, y0 + radius + run + 0.03, rise + radius + 0.06)))
    return out


def taken_in(spec: dict, d: Door | None = None) -> list:
    """``room_taken`` in the world: ``[(what, ((x, y) four corners), z0, z1), …]``."""
    m = frame(spec)
    out = []
    for k in room_taken(spec, d):
        (x0, y0, z0), (x1, y1, z1) = k.lo, k.hi
        pts = tuple((m[0][0] * x + m[0][1] * y + m[0][3], m[1][0] * x + m[1][1] * y + m[1][3])
                    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
        out.append((k.what, pts, z0 + m[2][3], z1 + m[2][3]))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# checks (the page's problems line adds these to core.workshop.check's)
# ----------------------------------------------------------------------------------------------------------------------

def problems(ws: W.Workshop) -> list:
    """What does not fit for a door that opens: a sectional door's tracks under the wall's top, a sliding gate's
    run beside its opening, a door choice that holds what it should not."""
    out = []
    topo = None                                                    # task 0820c: worked out once, not at every door
    for o in ws.openings:
        if not opens(o):
            continue
        m = o.more or {}
        name = W._q(f"The {words(o.kind).lower()} {o.id}")
        if "hand" in m and m["hand"] not in HANDS:
            out.append(W.Problem("number", f"{name}: its hinge side is not left or right.", ("opening", o.id), {},
                                 False))
        if "style" in m and m["style"] not in STYLES:
            out.append(W.Problem("number", f"{name}: a gate swings or slides.", ("opening", o.id), {}, False))
        sw = m.get("swing", SWING)
        if isinstance(sw, bool) or not isinstance(sw, (int, float)) or not 30.0 <= sw <= 180.0:
            out.append(W.Problem("number", f"{name}: it opens to between 30° and 180°.", ("opening", o.id), {},
                                 False))
        try:
            topo = topo or W._Topo(ws)
            spec = W.opening_spec(ws, o.id, topo, o)
        except W.WorkshopError:
            continue                                               # core.workshop.check names it
        d = door_of(o)
        if isinstance(sw, (int, float)) and not isinstance(sw, bool) and 30.0 <= sw <= 180.0:
            cap = max_swing(spec, d)
            if sw > cap + 1e-6:                                    # task 0699: it stops before its wall
                out.append(W.Problem("swing", name + " opens to at most {cap} in this wall (its hinges sit in the "
                                     "opening), not {swing}: it stops there.", ("opening", o.id),
                                     {"cap": (cap, "angle"), "swing": (sw, "angle")},   # degrees, as every Problem
                                     False))
        if o.kind == "roller":
            c = coil(spec)
            need = c["axle_z"] + c["full"] + 0.05 - clear_height(spec)
            room = spec["wall_height"] - max(spec["sill"], 0.0) - spec["height"]
            if room < need - 1e-6:
                out.append(W.Problem("headroom", name + " needs {need} above it for its roll; the wall leaves "
                                     "{room}. Make the door lower or the wall higher.", ("opening", o.id),
                                     {"need": (need, "distance"), "room": (max(room, 0.0), "distance")}, False))
        if "hood" in m and m["hood"] not in HOODS:
            out.append(W.Problem("number", f"{name}: its roll sits in a box or shows.", ("opening", o.id), {},
                                 False))
        if o.kind == "sectional":
            need = headroom(spec)
            room = spec["wall_height"] - max(spec["sill"], 0.0) - spec["height"]
            if room < need - 1e-6:
                out.append(W.Problem("headroom", name + " needs {need} above it for the bend of its tracks; the "
                                     "wall leaves {room}. Make the door lower or the wall higher.", ("opening", o.id),
                                     {"need": (need, "distance"), "room": (max(room, 0.0), "distance")}, False))
        if o.kind == "gate" and d.style == "sliding":
            L = ws.length(o.wall)
            sx = 1.0 if d.hand == "left" else -1.0
            # the wall's direction a -> b is +along; the door's x is +along or -along by the side the gear is on
            along_is_x = (spec["along"][0] * spec["inner"][1] - spec["along"][1] * spec["inner"][0]) > 0
            to_b = (sx > 0) == along_is_x
            # task 0699: up to the face of a wall that meets this one at that end (not its centre line), and as far as
            # the open gate and its floor rail really reach (``slide_reach``), not just its travel
            w = ws.wall(o.wall)
            end = w.b if to_b else w.a
            face = max((x.thickness for x in ws.walls if x.id != w.id and end in (x.a, x.b)), default=0.0) / 2
            free = ((L - o.at - o.width / 2) if to_b else (o.at - o.width / 2)) - face
            need = slide_reach(spec, d) - o.width / 2
            if free < need - 1e-6:
                out.append(W.Problem("slide_room", name + " slides {need} along the wall; there is {free} of wall "
                                     "beside it. Let it run to the other side or make it narrower.",
                                     ("opening", o.id),
                                     {"need": (need, "distance"), "free": (max(free, 0.0), "distance")},
                                     False))
    return out
