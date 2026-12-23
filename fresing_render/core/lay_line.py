"""Along the whole cable: the bend and the pull at every station (task 0532d; study 0532 picks 3 and 4, notes n1, n4;
0550 row 18). No Blender.

A cable of ``blender/paths.py`` runs from its start (a carousel or drum, a clamp, a free end) over its contacts
(sheaves, rollers, chutes, bends in the air, the tensioners' grips of task 0532c) and – into the sea – down a catenary
to the touch-down and along the seabed. A **station** is one place along it that the owner names (study 0532 pick 4):
the start of the line, each contact, the hang-off, the touch-down. Each station has, per moment (frame), the radius
the cable bends at there (``inf`` = straight, ``0`` = a kink) and its height; this module turns them into

* **the tightest bend** over the whole cable and every moment (0550 row 18: "Tightest: R 0.16 m at 'CABLE ROLLER',
  frame 1"), and every station that bends tighter than the smallest bend, first moment each (pick 3: warn, never
  refuse);
* **the pull at every station** (pick 4). With no friction on rollers, sheaves and chutes – said so in the panel – a
  heavy cable keeps ``T - w g z`` the same along it (w = its weight per metre where it is: in air above the water, in
  water below; the catenary's own ``top = H + w g h`` is that rule). So between two grips the pull follows the
  height alone; at each grip it steps (task 0532c: the back tension on the carousel side, the drop shared evenly).
* **once the second end is off its carousel** (task 0532g, :func:`pulls_of_end`): a station the end has passed is ``past``
  – no bend, no pull –, and the line starts at the end itself: 0 kN there while it is free, what the quadrant holds once
  it is held.

Units: m, kN, kg/m. Arrays: (F,) per station, F = the moments (1 for the pose shown).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

G = 9.81
SEA_WATER = 1025.0                    # kg/m³: what a metre of cable displaces in sea water
INF = math.inf

TOLERANCE = 0.005                     # a bend within 0.5 % of the MBR is not under it (a 3 m chute read from its mesh as
                                      # R 2.9998 m is not "under" a typed 3 m)

# station kinds (what it is, for the words and the icon)
START, SPOOL, SHEAVE, ROLLER, CHUTE, BEND, GRIP, KINK, CHUTE_END, HANG, TDP = (
    "START", "SPOOL", "SHEAVE", "ROLLER", "CHUTE", "BEND", "GRIP", "KINK", "CHUTE_END", "HANG", "TDP")
WORDS = {START: "the start of the line", SPOOL: "the inner turns on", SHEAVE: "", ROLLER: "", CHUTE: "", BEND: "",
         GRIP: "", KINK: "the mouth of", CHUTE_END: "the end of", HANG: "where it leaves", TDP: "the touch-down"}
NOT_BENT = (ROLLER, GRIP, HANG, START)  # the cable runs straight there: never under the MBR


def under(radius, mbr: float):
    """True (or a bool array) where ``radius`` is tighter than the smallest bend ``mbr`` – by more than
    :data:`TOLERANCE` of it. No MBR (0): never."""
    r = np.asarray(radius, dtype=float)
    if not mbr > 0.0:
        return np.zeros(r.shape, dtype=bool) if r.ndim else False
    low = r < float(mbr) * (1.0 - TOLERANCE)
    return low if r.ndim else bool(low)


def dry_weight(wet: float, diameter: float) -> float:
    """kg/m in air from the weight in water and the diameter (what the cable displaces: sea water)."""
    return float(wet) + SEA_WATER * math.pi * float(diameter) ** 2 / 4.0


@dataclass
class Station:
    """One place along the cable. ``radius`` / ``z`` / ``s``: (F,) or one number for every moment."""
    name: str                          # the part's name ('GUIDE SHEAVE', 'TENSIONER 1') or a word ('Touch-down')
    kind: str
    s: object = 0.0                    # m along the cable from its start
    radius: object = INF               # m: the bend there (inf: straight, 0: a kink)
    z: object = 0.0                    # m: height (up = the seabed's up), for the pull
    under: object = False              # under the water (the weight in water counts)
    checked: bool = True               # its bend is checked against the MBR (task 0376 row D: not a CAD rope's own
    #                                    sheave when the MBR is the kind's rule)
    held: object = None                # GRIP: (F,) kN this grip holds back (from :func:`pulls`)
    past: object = None                # (F,) bool: the cable's second end has gone past it (task 0532g); None: never
    limit: float = 0.0                 # m: its own smallest bend (task 0768: a wire rope's drum, D/d 18); 0 = the MBR
    extra: dict = field(default_factory=dict)

    def arr(self, name: str, F: int) -> np.ndarray:
        v = np.asarray(getattr(self, name), dtype=float)
        return np.broadcast_to(v, (F,)).astype(float) if v.ndim == 0 else v.astype(float)


def set_past(st: Station, past) -> None:
    """The cable's second end has gone past ``st`` at the moments ``past`` (F,): it bends nothing there any more."""
    past = np.asarray(past, dtype=bool)
    if past.any():
        st.past = past
        st.radius = np.where(past, INF, st.arr("radius", len(past)))


def label(st: Station) -> str:
    """'GUIDE SHEAVE', 'the inner turns on 'Carousel'', 'the touch-down' – how a note names a station."""
    if st.kind in (TDP, START):
        return WORDS[st.kind]
    if st.kind in (SPOOL, KINK, CHUTE_END, HANG):
        return f"{WORDS[st.kind]} '{st.name}'"
    return f"'{st.name}'"


# ---------------------------------------------------------------------------------------------------------------------
# bends
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Bend:
    station: int                       # index into the stations, -1: none
    radius: float                      # m (inf: the cable is straight everywhere)
    moment: int                        # the first moment it is that tight
    low: bool                          # under the MBR


def limit_of(st: Station, mbr: float) -> float:
    """The smallest bend station ``st`` is checked against: its own (a wire rope's drum) or the cable's MBR."""
    return float(st.limit) if float(st.limit or 0.0) > 0.0 else float(mbr)


def tightest(stations: list, mbr: float, ok=None, only_checked: bool = True) -> Bend:
    """The tightest bend along the whole cable over every moment (``ok`` (F,) bool: the moments counted – drawn and
    shown). Ties: the first station along the cable, the first moment."""
    F = _moments(stations, ok)
    ok = np.ones(F, dtype=bool) if ok is None else np.asarray(ok, dtype=bool)
    best = Bend(-1, INF, 0, False)
    for i, st in enumerate(stations):
        if (only_checked and not st.checked) or st.kind in NOT_BENT:
            continue
        r = np.where(ok, st.arr("radius", F), INF)
        k = int(np.argmin(r))
        if float(r[k]) < best.radius - 1e-9:
            best = Bend(i, float(r[k]), k, bool(under(float(r[k]), limit_of(st, mbr))))
    return best


def too_tight(stations: list, mbr: float, ok=None) -> list[Bend]:
    """Every checked station that bends tighter than ``mbr`` at some moment: (station, its tightest, the first moment
    it is under the MBR), in order along the cable."""
    F = _moments(stations, ok)
    ok = np.ones(F, dtype=bool) if ok is None else np.asarray(ok, dtype=bool)
    out = []
    if not mbr > 0.0:
        return out
    for i, st in enumerate(stations):
        if not st.checked or st.kind in NOT_BENT:
            continue
        r = st.arr("radius", F)
        low = ok & under(r, limit_of(st, mbr))
        if low.any():
            out.append(Bend(i, float(r[ok].min()), int(np.argmax(low)), True))
    return out


def bend_words(stations: list, b: Bend, mbr: float, show=lambda r: f"{r:.2f} m", when=None) -> str:
    """'bends tighter than its smallest bend at 'CABLE ROLLER': R 0.16 m (MBR 1.2 m), frame 1' – the note of one
    station (``when(moment)`` -> ' at frame 12' or '')."""
    st = stations[b.station]
    r = "a kink" if b.radius <= 1e-9 else f"R {show(b.radius)}"
    at = when(b.moment) if when else ""
    return f"bends tighter than its smallest bend at {label(st)}: {r} (MBR {show(mbr)}){at}"


def also_words(stations: list, low: list, first: Bend | None, show=lambda r: f"{r:.2f} m", when=None) -> str:
    """Owner's answer 7: after the tightest, ONE line naming every other station under the MBR in order along the
    cable – "also bends tighter than its smallest bend at the inner turns on 'Carousel' (R 1.06 m) and 'GUIDE SHEAVE'
    (R 0.80 m)"; '' when there is no other."""
    rest = [b for b in low if first is None or b.station != first.station]
    if not rest:
        return ""
    parts = []
    for b in rest:
        r = "a kink" if b.radius <= 1e-9 else f"R {show(b.radius)}"
        parts.append(f"{label(stations[b.station])} ({r}{when(b.moment) if when else ''})")
    names = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return f"also bends tighter than its smallest bend at {names}"


def tightest_line(stations: list, b: Bend, show=lambda r: f"{r:.2f} m", when=None) -> str:
    """The panel's row (0550 row 18): 'Tightest: R 0.16 m at 'CABLE ROLLER', frame 1' / 'Tightest: straight'."""
    if b.station < 0 or not math.isfinite(b.radius):
        return "Tightest bend: – (straight all along)"
    r = "a kink" if b.radius <= 1e-9 else f"R {show(b.radius)}"
    return f"Tightest bend: {r} at {label(stations[b.station])}{when(b.moment) if when else ''}"


# ---------------------------------------------------------------------------------------------------------------------
# pulls
# ---------------------------------------------------------------------------------------------------------------------

def pulls(stations: list, top, z_top, w_air: float, w_water: float, waterline: float = 0.0,
          back: float | None = None, z_start=None) -> list:
    """(F,) kN at every station, in order along the cable.

    ``top`` (F,): the catenary's top tension at the hang-off (``paths_sea.numbers()['top']``), at height ``z_top``;
    ``w_air`` / ``w_water`` kg/m. Stations past the hang-off (the touch-down) keep what the sea gives them: put it in
    ``extra['pull']``. From the hang-off towards the start: ``T = top + w g (z - z_top)``, the weight of each metre of
    height in air or in water as it lies, up to the last grip. With grips (``kind == GRIP``) and ``back`` (the back
    tension at the start, kN, at height ``z_start``): the start side of the first grip is ``back + w g (z - z_start)``,
    and what the grips hold – the difference – is shared evenly; ``st.held`` gets each grip's share. Without grips the
    start just gets what is left of the sea's pull (the carousel holds it)."""
    F = _moments(stations, None)
    top = np.broadcast_to(np.asarray(top, dtype=float), (F,))
    z_top = np.broadcast_to(np.asarray(z_top, dtype=float), (F,))
    out = [None] * len(stations)
    hang = next((i for i, st in enumerate(stations) if st.kind == HANG), len(stations) - 1)
    for i in range(hang + 1, len(stations)):
        p = stations[i].extra.get("pull")
        out[i] = np.broadcast_to(np.asarray(p if p is not None else np.nan, dtype=float), (F,)).copy()

    def climb(z0, z1):
        """kN gained going up from z0 to z1 (in air above the water, in water below it)."""
        a0, a1 = np.minimum(z0, z1), np.maximum(z0, z1)
        wet = np.clip(np.minimum(a1, waterline) - a0, 0.0, None)
        dry = (a1 - a0) - wet
        return np.sign(z1 - z0) * (w_air * dry + w_water * wet) * G / 1000.0

    grips = [i for i in range(hang + 1) if stations[i].kind == GRIP]
    sea_side = lambda i: top + climb(z_top, stations[i].arr("z", F))            # noqa: E731
    if not grips or back is None:
        for i in range(hang + 1):
            out[i] = sea_side(i)
        return out
    zs = stations[0].arr("z", F) if z_start is None else np.broadcast_to(np.asarray(z_start, float), (F,))
    first, last = grips[0], grips[-1]
    start_side = lambda i: back + climb(zs, stations[i].arr("z", F))            # noqa: E731
    for i in range(hang + 1):
        out[i] = sea_side(i)
    # what all the grips hold: the sea side of the last less the start side of the first and the height between them
    # (task 0532c: a sea pull below the back tension – the grips hold nothing, the line pulls the sea's all through)
    total = out[last] - start_side(first) - climb(stations[first].arr("z", F), stations[last].arr("z", F))
    holds = total > 0.0
    share = np.where(holds, total, 0.0) / len(grips)
    for i in range(first + 1):
        out[i] = np.where(holds, start_side(i), out[i])
    level = out[first].copy()                    # the pull on the start side of the grip being handed
    for k, g in enumerate(grips):
        nxt = grips[k + 1] if k + 1 < len(grips) else None
        stations[g].held = share.copy()
        stations[g].extra["pull_in"] = level.copy()
        level = level + share
        out[g] = level.copy()                    # a grip's row: the pull on its sea side
        if nxt is None:
            break
        for i in range(g + 1, nxt + 1):
            out[i] = level + climb(stations[g].arr("z", F), stations[i].arr("z", F))
        level = out[nxt].copy()
    return out


def pulls_of_end(stations: list, free, z_end, top, z_top, w_air: float, w_water: float, waterline: float = 0.0,
                 back: float | None = None) -> list:
    """:func:`pulls` for a cable whose second end comes off its spool (task 0532g). A station that is ``past`` pulls
    nothing (NaN; its grip holds nothing) and shares nothing. At the moments ``free`` (F,) bool the cable starts at
    its own end, ``z_end`` (F,) high, with no pull at all: the grips still on it hold everything, from 0 kN and not from
    the ``back`` tension of the carousel. With no grip left on it the stations keep the sea's pull – what something would
    have to hold there. Moments that are neither get exactly what :func:`pulls` gives."""
    free = np.asarray(free, dtype=bool)
    F = len(free)
    gone = np.stack([np.zeros(F, bool) if st.past is None else np.asarray(st.past, bool) for st in stations], axis=1)
    top, z_top, z_end = (np.broadcast_to(np.asarray(v, float), (F,)) for v in (top, z_top, z_end))
    out = [np.full(F, np.nan) for _ in stations]
    held = [np.full(F, np.nan) for _ in stations]
    came = [np.full(F, np.nan) for _ in stations]
    grips = [i for i, st in enumerate(stations) if st.kind == GRIP]
    # (moments with the same grips on the cable are worked out together)
    key = np.concatenate([free[:, None], gone[:, grips]], axis=1)
    for row in np.unique(key, axis=0):
        idx = np.flatnonzero((key == row).all(axis=1))
        on = [i for i, st in enumerate(stations) if st.kind != GRIP or not gone[idx[0], i]]
        part = [Station(stations[i].name, stations[i].kind, z=stations[i].arr("z", F)[idx],
                        extra={"pull": np.broadcast_to(np.asarray(stations[i].extra["pull"], float), (F,))[idx]}
                        if stations[i].extra.get("pull") is not None else {}) for i in on]
        loose = bool(row[0])
        got = pulls(part, top[idx], z_top[idx], w_air, w_water, waterline,
                    back=back if not loose or back is None else 0.0, z_start=z_end[idx] if loose else None)
        for i, st, p in zip(on, part, got):
            out[i][idx] = p
            if st.held is not None:
                held[i][idx], came[i][idx] = st.held, st.extra["pull_in"]
    for i, st in enumerate(stations):
        out[i][gone[:, i]] = np.nan
        if st.kind == GRIP:
            st.held, st.extra["pull_in"] = held[i], came[i]
    return out


# ---------------------------------------------------------------------------------------------------------------------

def _moments(stations, ok) -> int:
    if ok is not None:
        return len(np.asarray(ok))
    F = 1
    for st in stations:
        for name in ("radius", "z", "s"):
            v = np.asarray(getattr(st, name))
            if v.ndim:
                F = max(F, len(v))
    return F
