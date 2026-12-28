"""A crane on a ship's deck, set up (task 0858b) – plain Python + NumPy, no Blender.

What belongs to a crane that stands on a vessel and is not in ``lifting_ship.py`` (the sums over time):

* **Angles on deck** (``Bearing``): the slew joint's value <-> the angle the plan speaks of: 0° = the boom points to the
  stern, 90° = to starboard, 180° = to the bow. It runs the way the joint runs or the other way round, never in jumps.
* **Propose from the ship** (``propose``): the no-go areas of what stands on deck within the boom's reach and higher than the
  boom's foot – from the shapes themselves, not from their boxes. A proposal: the user takes, changes or removes each.
* **The winch** in the crane's file: ``"winch": {"speed": 2.0, "accel": 1.5, "delay": 0.1, "modes": ["passive", "active"],
  "lead": [x, y, z], "hold": true}`` (m/s and m/s² of rope at the drum, s; ``lead`` = where the rope leaves the drum, in the
  rig's mm; ``hold`` = an A-frame's Hold the hook's height; ``passive`` = {"stroke": m at the hook, "period": s, "load_min",
  "load_max": t}, its passive unit, task 0858d) and ``limits.off_lead`` / ``limits.side_lead`` (degrees). A number that is
  not known is left out: it stays unknown everywhere and is named, never filled in.

Units: m, degrees; the ship seen from above.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import lifting_reach as LR, lifting_ship as K, units_text as ut

STERN, STARBOARD, BOW, PORT = 0.0, 90.0, 180.0, 270.0
MODE_KEYS = (K.PASSIVE, K.ACTIVE, K.TENSION)             # Off needs no entry: every winch can stand still
PASSIVE_FIELDS = (("stroke", "stroke"), ("period", "own period"), ("load_min", "smallest load"), ("load_max", "largest load"))
MARGIN = 1.0               # m the boom keeps clear of what it passes, in a proposal
GAP = 6.0                  # degrees: two areas of one thing this close are one
JOIN = 15.0                # degrees: two pieces of one thing nearer than this are one area (no boom works in between)
LEAST = 2.0                # degrees: a proposed area is at least this wide
SPACING = 0.5              # m between the places looked at on a big face
MOST = 400_000             # places looked at of one thing


def file_problems(data: dict) -> list:
    """What is wrong with ``winch`` and ``stands_on`` in a crane's file ([] = nothing)."""
    out = []
    w = data.get("winch")
    if w is not None and not isinstance(w, dict):
        out.append("'winch' must be a table (speed, accel, delay, modes …).")
    elif w:
        for k, word in (("speed", "rope speed"), ("accel", "rope acceleration")):
            if w.get(k) is not None and not (LR._number(w[k]) and w[k] > 0):
                out.append(f"The winch's {word} must be a number above 0 (leave it out when it is not known).")
        if w.get("delay") is not None and not (LR._number(w["delay"]) and w["delay"] >= 0):
            out.append("The winch's reaction time must be a number of 0 or more (leave it out when it is not known).")
        m = w.get("modes")
        if m is not None and (not isinstance(m, list) or any(x not in K.MODES for x in m)):
            out.append("The winch's modes must be a list of: " + ", ".join(MODE_KEYS) + ".")
        p = w.get("passive")
        if p is not None and not isinstance(p, dict):
            out.append("The winch's 'passive' must be a table (stroke, period, load_min, load_max).")
        for k, word in PASSIVE_FIELDS if isinstance(p, dict) else ():
            if p.get(k) is not None and not (LR._number(p[k]) and p[k] > 0):
                out.append(f"The passive unit's {word} must be a number above 0 (leave it out when it is not known).")
        if w.get("lead") is not None and LR._vec3(w["lead"]) is None:
            out.append("The winch's place ('lead') must be [x, y, z].")
    s = data.get("stands_on")
    if s is not None and s not in ("ground", "vessel"):
        out.append("'stands_on' must be \"ground\" or \"vessel\".")
    lim = data.get("limits")
    for k, word in (("off_lead", "off-lead"), ("side_lead", "side-lead")):
        v = lim.get(k) if isinstance(lim, dict) else None
        if v is not None and not (LR._number(v) and 0 < v <= 45):
            out.append(f"The {word} limit must be between 0° and 45° (leave it out when it is not known).")
    return out


def winch_numbers(data: dict) -> dict:
    """{"speed", "accel", "delay": number or None, "modes": [...], "off_lead", "side_lead": degrees or None, "hold": bool}."""
    w = data.get("winch") if isinstance(data.get("winch"), dict) else {}
    lim = data.get("limits") if isinstance(data.get("limits"), dict) else {}

    def num(d, k):
        return float(d[k]) if LR._number(d.get(k)) else None
    return {"speed": num(w, "speed"), "accel": num(w, "accel"), "delay": num(w, "delay"),
            "modes": [m for m in MODE_KEYS if m in (w.get("modes") or ())], "off_lead": num(lim, "off_lead"),
            "side_lead": num(lim, "side_lead"), "hold": bool(w.get("hold", False)),
            "passive": {k: num(w["passive"] if isinstance(w.get("passive"), dict) else {}, k) for k, _word in PASSIVE_FIELDS}}


def winch_block(speed=None, accel=None, delay=None, modes=(), lead=None, hold=None, passive=None) -> dict:
    """The file's ``winch`` table; unknown numbers are left out ({} = nothing known)."""
    out = {k: round(float(v), 6) for k, v in (("speed", speed), ("accel", accel), ("delay", delay)) if v is not None}
    m = [x for x in MODE_KEYS if x in modes]
    if m:
        out["modes"] = m
    if lead is not None:
        out["lead"] = [round(float(v), 3) for v in lead]
    if hold is not None:
        out["hold"] = bool(hold)
    unit = {k: round(float(passive[k]), 6) for k, _word in PASSIVE_FIELDS if (passive or {}).get(k)}
    if unit:
        out["passive"] = unit
    return out


def unknown_words(speed, accel, delay, falls=1, off_lead=0.0, side_lead=0.0) -> str:
    """'' or what of the winch is not entered, for the panel: 'Not known: the winch's rope speed, … – the rows that need
    them say "not checked"'."""
    miss = K.Winch(speed, accel, delay, falls).missing()
    miss += [w for v, w in ((off_lead, "the off-lead limit"), (side_lead, "the side-lead limit")) if v is None]
    return f"Not known: {', '.join(miss)}. What needs them stays \"not checked\"" if miss else ""


# ---------------------------------------------------------------------------------------------------------------------
# angles on deck

def turn(deg: float) -> float:
    """An angle within one turn, 0 … 360 (360 itself is 0; rounding noise does not show as 360)."""
    v = float(deg) % 360.0
    return 0.0 if v > 360.0 - 1e-6 else v


@dataclass(frozen=True)
class Bearing:
    """How a crane's slew joint reads on deck: angle = ``zero`` + ``sign`` × the joint's value. ``ship`` False: the crane
    stands on no vessel, 0° is where the boom points with the slew joint at 0."""
    zero: float = 0.0
    sign: float = 1.0
    ship: bool = True

    def angle(self, value: float) -> float:
        """The angle on deck for a joint value (degrees); runs on past 360 as the joint does."""
        return self.zero + self.sign * float(value)

    def value(self, angle: float, near: float = 0.0) -> float:
        """The joint value that points there, the one nearest ``near``."""
        v = (float(angle) - self.zero) * self.sign
        return v + 360.0 * round((near - v) / 360.0)


def bearing(boom_dir, stern_yaw: float | None, sign: float = 1.0) -> Bearing:
    """``boom_dir``: the level direction (x, y; the world, the ship as she was put) the boom points in with the slew at 0;
    ``stern_yaw``: the direction from her bow to her stern (radians; None = no ship); ``sign``: +1 when the joint's + turns
    anticlockwise seen from above. From the stern anticlockwise lies starboard."""
    if stern_yaw is None:
        return Bearing(0.0, 1.0 if sign >= 0 else -1.0, False)
    a = math.degrees(math.atan2(float(boom_dir[1]), float(boom_dir[0])) - float(stern_yaw))
    return Bearing(turn(a), 1.0 if sign >= 0 else -1.0, True)


def side_words(angle: float) -> str:
    """'to starboard', 'between the stern and port' … for an angle on deck."""
    a = turn(angle)
    names = ["to the stern", "to starboard", "to the bow", "to port"]
    k = int(round(a / 90.0)) % 4
    if abs((a - 90.0 * round(a / 90.0))) <= 5.0:
        return names[k]
    i = int(a // 90.0)
    short = ["the stern", "starboard", "the bow", "port"]
    return f"between {short[i]} and {short[(i + 1) % 4]}"


def state_words(slewing: K.Slewing, angle: float) -> str:
    """'' when the boom may point there, else why not: 'in no-go area House' / 'outside its slew range'."""
    got = slewing.blocked(angle)
    if not got:
        return ""
    areas = [n or "no name" for n in got if n != "outside the slew range"]
    out = []
    if areas:
        out.append(("in no-go area " if len(areas) == 1 else "in no-go areas ") + ", ".join(areas))
    if len(areas) < len(got):
        out.append("outside its slew range")
    return " and ".join(out)


def way_words(slewing: K.Slewing, a: float, b: float) -> str:
    """'' when the boom gets from ``a`` to ``b`` (straight on in numbers) clear of everything, else what it passes."""
    got = slewing.crossed(a, b)
    if not got:
        return ""
    names = [f"no-go area {n or 'without a name'}" if n != "outside the slew range" else "places outside its slew range"
             for n in got]
    return "passes " + ", ".join(names)


# ---------------------------------------------------------------------------------------------------------------------
# Propose from the ship

def _dense(tris: np.ndarray, spacing: float, most: int) -> np.ndarray:
    """Points on triangles (n, 3, 3): their corners and edges' in-betweens so that no two neighbours lie farther apart
    than ``spacing`` – each triangle halved at its longest edge until it is small."""
    out, todo, n = [tris.reshape(-1, 3)], tris, len(tris) * 3
    for _ in range(24):
        if not len(todo):
            break
        e = np.linalg.norm(todo - np.roll(todo, -1, axis=1), axis=2)
        big = e.max(axis=1) > spacing
        todo, e = todo[big], e[big]
        if not len(todo) or n > most:
            break
        k = e.argmax(axis=1)
        i = np.arange(len(todo))
        a, b, c = todo[i, k], todo[i, (k + 1) % 3], todo[i, (k + 2) % 3]
        m = 0.5 * (a + b)
        out.append(m)
        n += len(m)
        todo = np.concatenate([np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return np.concatenate(out)


def _near(tris: np.ndarray, foot, reach: float, z: float) -> np.ndarray:
    """The triangles that may have a place within ``reach`` of the foot and above ``z``."""
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    d = np.maximum(np.maximum(lo[:, :2] - foot[:2], foot[:2] - hi[:, :2]), 0.0)
    return tris[(hi[:, 2] > z) & (np.hypot(d[:, 0], d[:, 1]) <= reach)]


def propose(foot, stern_yaw: float | None, reach: float, things, zero_yaw: float = 0.0, margin: float = MARGIN,
            inner: float = 0.0) -> tuple[list, list]:
    """(areas, names of what the crane stands among) from ``things`` = [(name, triangles (n, 3, 3) in the world, m)]: every
    direction in which a thing stands higher than ``foot`` (the boom's own foot: x, y, z) within ``reach``, ``margin`` metres
    wider on both sides. ``inner``: nearer than this is the crane's own place (its pedestal) and is left out. A thing right
    round the crane gives no area: its name comes back instead. ``stern_yaw`` None: angles from ``zero_yaw``."""
    foot = np.asarray(foot, float)
    yaw = zero_yaw if stern_yaw is None else stern_yaw
    out, among = [], []
    for name, tris in things:
        tris = _near(np.asarray(tris, float).reshape(-1, 3, 3), foot, reach, float(foot[2]))
        if not len(tris):
            continue
        p = _dense(tris, SPACING, MOST)
        d = p[:, :2] - foot[:2]
        r = np.hypot(d[:, 0], d[:, 1])
        ok = (p[:, 2] > foot[2] + 1e-6) & (r <= reach) & (r > max(inner, 1e-3))
        if not ok.any():
            continue
        a = np.degrees(np.arctan2(d[ok, 1], d[ok, 0]) - yaw)
        w = np.degrees(np.arcsin(np.minimum(1.0, margin / r[ok])))
        arcs = _join(a - w, a + w)
        if arcs is None:
            among.append(name)
            continue
        for lo, hi in arcs:
            grow = max(0.0, LEAST - (hi - lo)) / 2
            lo, hi = math.floor(lo - grow), math.ceil(hi + grow)       # whole degrees, never narrower
            if hi - lo >= 360:
                among.append(name)
                break
            out.append(K.Area(name, turn(lo), turn(lo) + (hi - lo)))
    return _tidy(out), among


def _join(lo: np.ndarray, hi: np.ndarray):
    """The arcs [lo, hi] (degrees) joined where they touch or lie within ``JOIN``: [(first, last)], or None: all round."""
    k = np.floor(lo / 360.0)
    lo, hi = lo - 360.0 * k, hi - 360.0 * k
    o = np.argsort(lo)
    lo, hi = lo[o], np.maximum.accumulate(hi[o])
    cut = np.flatnonzero(lo[1:] > hi[:-1] + JOIN)
    first = np.r_[lo[0], lo[cut + 1]]
    last = np.r_[hi[cut], hi[-1]]
    arcs = [[float(a), float(b)] for a, b in zip(first, last)]
    while len(arcs) > 1 and arcs[0][0] + 360.0 <= arcs[-1][1] + JOIN:         # across 360
        a = arcs.pop(0)
        arcs[-1][1] = max(arcs[-1][1], a[1] + 360.0)
    if arcs[-1][1] - arcs[-1][0] >= 360.0 - GAP:
        return None
    return [tuple(a) for a in arcs]


def _tidy(areas: list) -> list:
    """Areas that lie wholly inside another are left out; several of one name are numbered."""
    keep = []
    for i, a in enumerate(areas):
        wa = a.last - a.first
        inside = False
        for j, b in enumerate(areas):
            wb = b.last - b.first
            if i != j and (a.first - b.first) % 360.0 + wa <= wb + 1e-6 and (wa < wb - 1e-6 or j < i):
                inside = True
                break
        if not inside:
            keep.append(a)
    keep.sort(key=lambda a: a.first)
    n = {}
    for a in keep:
        n[a.name] = n.get(a.name, 0) + 1
    seen, out = {}, []
    for a in keep:
        if n[a.name] > 1:
            seen[a.name] = seen.get(a.name, 0) + 1
            a = K.Area(f"{a.name} {seen[a.name]}", a.first, a.last)
        out.append(a)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# drawing: seen from above

def sector(centre, yaw: float, first: float, last: float, radius: float, inner: float = 0.0, step: float = 3.0) -> list:
    """The outline (x, y) of an area from ``first`` to ``last`` (degrees on deck; ``yaw``: the direction of 0°, radians)."""
    w = (last - first) % 360.0 or 360.0
    n = max(2, int(math.ceil(w / step)) + 1)
    a = yaw + np.radians(np.linspace(first, first + w, n))
    arc = [(centre[0] + radius * math.cos(t), centre[1] + radius * math.sin(t)) for t in a]
    if inner > 0.0:
        return arc + [(centre[0] + inner * math.cos(t), centre[1] + inner * math.sin(t)) for t in a[::-1]]
    return arc + [(float(centre[0]), float(centre[1]))]


def outside(slewing: K.Slewing) -> tuple | None:
    """(first, last) of what lies outside the slew range, or None (all round)."""
    if slewing.first is None:
        return None
    w = slewing.last - slewing.first if slewing.last >= slewing.first else (slewing.last - slewing.first) % 360.0
    if w >= 360.0:
        return None
    return turn(slewing.first + w), turn(slewing.first + w) + (360.0 - w)


def short_state(slewing: K.Slewing) -> str:
    """The grey words on the fold's title row: what is set, short."""
    n = len(slewing.areas)
    got = (["range"] if outside(slewing) is not None else []) + ([f"{n} area{'s' if n != 1 else ''}"] if n else [])
    return ", ".join(got)
