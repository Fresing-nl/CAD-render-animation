"""Along the whole cable: the bend and the pull at every station (prep 0532d – PROTOTYPE on ``prep/0532d-stations``,
never merged; the real task 0532d takes it from here). No Blender.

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

Units: m, kN, kg/m. Arrays: (F,) per station, F = the moments (1 for the pose shown).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

G = 9.81
SEA_WATER = 1025.0                    # kg/m³: what a metre of cable displaces in sea water
INF = math.inf

# station kinds (what it is, for the words and the icon)
START, SPOOL, SHEAVE, ROLLER, CHUTE, BEND, GRIP, KINK, HANG, TDP = (
    "START", "SPOOL", "SHEAVE", "ROLLER", "CHUTE", "BEND", "GRIP", "KINK", "HANG", "TDP")
WORDS = {START: "the start of the line", SPOOL: "the inner turns on", SHEAVE: "", ROLLER: "", CHUTE: "", BEND: "",
         GRIP: "", KINK: "the mouth of", HANG: "where it leaves", TDP: "the touch-down"}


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
    extra: dict = field(default_factory=dict)

    def arr(self, name: str, F: int) -> np.ndarray:
        v = np.asarray(getattr(self, name), dtype=float)
        return np.broadcast_to(v, (F,)).astype(float) if v.ndim == 0 else v.astype(float)


def label(st: Station) -> str:
    """'GUIDE SHEAVE', 'the inner turns on 'Carousel'', 'the touch-down' – how a note names a station."""
    if st.kind in (TDP, START):
        return WORDS[st.kind]
    if st.kind in (SPOOL, KINK, HANG):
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


def tightest(stations: list, mbr: float, ok=None, only_checked: bool = True) -> Bend:
    """The tightest bend along the whole cable over every moment (``ok`` (F,) bool: the moments counted – drawn and
    shown). Ties: the first station along the cable, the first moment."""
    F = _moments(stations, ok)
    ok = np.ones(F, dtype=bool) if ok is None else np.asarray(ok, dtype=bool)
    best = Bend(-1, INF, 0, False)
    for i, st in enumerate(stations):
        if only_checked and not st.checked:
            continue
        r = np.where(ok, st.arr("radius", F), INF)
        k = int(np.argmin(r))
        if float(r[k]) < best.radius - 1e-9:
            best = Bend(i, float(r[k]), k, bool(mbr > 0.0 and float(r[k]) < mbr - 1e-6))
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
        if not st.checked:
            continue
        r = st.arr("radius", F)
        low = ok & (r < mbr - 1e-6)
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
    for i in range(first + 1):
        out[i] = start_side(i)
    for i in range(last, hang + 1):
        out[i] = sea_side(i)
    # what all the grips hold: the sea side of the last less the start side of the first and the height between them
    total = out[last] - out[first] - climb(stations[first].arr("z", F), stations[last].arr("z", F))
    share = total / len(grips)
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
