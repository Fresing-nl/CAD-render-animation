"""What a thing dragged over the ground catches on, and exact numbers typed while it is held (task 0797). Pure Python.

The rules are those of study 0756 (``tasks/0756/MOVE.md``), for any outline: a face lines up with a face looking the same
way ("in line with …"), and stands at whole metres from one that looks at it. ``core/site_move.py`` (task 0630b) has the
same rules for a whole building with its roads, yards and aprons."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

TURN_STEP = 15.0          # degrees: R turns in steps of this
GAP_STEP = 1.0            # m: facing sides catch at whole metres apart …
GAP_MIN = 1.0             # m: … never closer (a closer gap is typed, or Ctrl)
GAP_REACH = 15.0          # m: … and only this near
PARALLEL = math.radians(1.0)


def _m(v: float) -> str:
    try:
        from . import units
        return units.show(v, "distance")
    except Exception:  # noqa: BLE001
        return f"{v:g} m"


def faces(poly, half: float = 0.0) -> list:
    """The outer faces of a counter-clockwise outline, moved out by ``half``: [(a, b, n)] with n the unit normal outwards."""
    out = []
    k = len(poly)
    for i in range(k):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % k]
        L = math.hypot(bx - ax, by - ay)
        if L < 1e-6:
            continue
        nx, ny = (by - ay) / L, -(bx - ax) / L          # ccw: the right side is outside
        out.append(((ax + nx * half, ay + ny * half), (bx + nx * half, by + ny * half), (nx, ny)))
    return out


@dataclass
class Edge:
    """A straight line something can catch on: a neighbour's outer face, a yard's edge, a road's edge."""
    a: tuple
    b: tuple
    n: tuple                 # unit normal, pointing AWAY from its owner (towards where a thing may stand)
    owner: str               # words: "the Hall", "'Tool trolley'"
    kind: str                # "wall" | "yard" | "road"


@dataclass
class Placed:
    dx: float
    dy: float
    turn: float
    snaps: list = field(default_factory=list)     # words of what caught
    guides: list = field(default_factory=list)    # [((x, y), (x, y))] lines to draw

    @property
    def words(self) -> str:
        return " · ".join(self.snaps)


def _overlap(fa, fb, e, axis, d) -> bool:
    """Do a face and an edge lie side by side (overlap along the face, or within 30 m of each other's ends)?"""
    tx, ty = -axis[1], axis[0]
    f0, f1 = sorted((fa[0] * tx + fa[1] * ty, fb[0] * tx + fb[1] * ty))
    e0, e1 = sorted((e.a[0] * tx + e.a[1] * ty, e.b[0] * tx + e.b[1] * ty))
    return f0 < e1 + 30.0 and e0 < f1 + 30.0


def catch(out: Placed, faces, edges, axes, radius: float) -> Placed:
    """Shift ``out`` onto the nearest catch within ``radius`` metres, along each of ``axes`` (two unit directions) on
    its own: ``faces`` = [(a, b, outward normal)] of the thing as it stands now, ``edges`` = what it may catch on. Its
    words and guide lines go into ``out``."""
    for ax, ay in axes:
        best = None                                # (|shift|, shift, words, guide)
        for fa, fb, fn in faces:
            if abs(fn[0] * ax + fn[1] * ay) < 0.999:          # a face whose normal is along this axis
                continue
            for e in edges:
                if abs(e.n[0] * fn[1] - e.n[1] * fn[0]) > math.sin(PARALLEL):
                    continue                                    # not parallel
                # signed distance from the face's line to the edge's line, measured along the axis
                d = ((e.a[0] - fa[0]) * ax + (e.a[1] - fa[1]) * ay)
                sign = fn[0] * ax + fn[1] * ay                  # +1: the face looks along +axis
                facing = (e.n[0] * fn[0] + e.n[1] * fn[1]) < 0
                if not _overlap(fa, fb, e, (ax, ay), d):
                    continue
                cands = []
                if not facing:
                    cands.append((d, f"in line with {e.owner}"))
                else:
                    gap = d * sign                               # > 0: the edge lies in front of the face
                    if -0.5 < gap <= GAP_REACH:
                        g = max(GAP_MIN, round(gap / GAP_STEP) * GAP_STEP)
                        cands.append((d - g * sign, f"{_m(g)} from {e.owner}"))
                for sh, words in cands:
                    if abs(sh) <= radius and (best is None or abs(sh) < best[0]):
                        best = (abs(sh), sh, words, (e.a, e.b))
        if best is not None:
            out.dx += ax * best[1]
            out.dy += ay * best[1]
            out.snaps.append(best[2])
            out.guides.append(best[3])
    return out


_TURN = re.compile(r"^\s*(?:r|turn)\s*(-?\d+(?:[.,]\d+)?)\s*°?\s*$|^\s*(-?\d+(?:[.,]\d+)?)\s*°\s*$", re.I)


def typed(text: str, drag=(1.0, 0.0)) -> tuple:
    """Exact numbers typed while dragging → ("shift", dx, dy) | ("turn", degrees). "6" = 6 m along the drag's
    direction, "-6; 0" = a shift (x, y) – only ";" splits, "90°" / "r90" = a turn; lengths in the user's units
    (``units.read``). Raises ``ValueError`` in words."""
    from . import units
    t = str(text).strip()
    m = _TURN.match(t)
    if m:
        return ("turn", float((m.group(1) or m.group(2)).replace(",", ".")))
    parts = [q for q in re.split(r"\s*;\s*", t) if q]     # only ";" splits: "1 m 20 cm", "1 500" stay one length
    try:
        vals = [units.read(q, "distance") for q in parts]
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Type a distance (6), a shift (-6; 0) or a turn (90°): {e}") from None
    if not all(math.isfinite(v) for v in vals) or not all(math.isfinite(v) for v in drag):
        raise ValueError("Type a distance (6), a shift (-6; 0) or a turn (90°).")
    if len(vals) == 1:
        L = math.hypot(*drag)
        ux, uy = (drag[0] / L, drag[1] / L) if L > 1e-9 else (1.0, 0.0)
        return ("shift", vals[0] * ux, vals[0] * uy)
    if len(vals) == 2:
        return ("shift", vals[0], vals[1])
    raise ValueError("Type a distance (6), a shift (-6; 0) or a turn (90°).")
