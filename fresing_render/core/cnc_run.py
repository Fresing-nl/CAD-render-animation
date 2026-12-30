"""The program while it plays (task 0530, the owner's picks C1 and C3 of the user tests): no Blender.

* **Tool changes on the time line** – ``tool_marks`` gives a mark at every M6 of a step (frame, tool, line); the marks'
  names (``mark_name``: "T2 (M6)") and ``is_mark`` tell the app's marks from the user's own.
* **The running line** – ``line_rows`` gives the frames where the line the machine runs changes (the program's own line:
  a subroutine's moves show the line that called it), ``row_at`` finds the row of a frame by bisection.
* **Travel** – ``travel_breaches`` finds every line where an axis goes past its travel (machine coordinates, mm, as
  G53 counts them), ``travel_texts`` says the first few in words ("X goes 40 mm past its travel at line 112").

Times come from :class:`core.gcode.Schedule` (``pieces``: a move and its seconds from the step's start).
"""

from __future__ import annotations

import bisect
import math
import re
from typing import NamedTuple

from . import units_text

MARK_RE = re.compile(r"^T(\d+) \(M6\)$")
SHOW_FIRST = 5                     # travel lines said in words; the rest are counted


def mark_name(tool: int) -> str:
    """The name of a tool change's mark on the time line."""
    return f"T{int(tool)} (M6)"


def mark_frame(frame: float) -> int:
    """The whole frame a mark stands on: the first one at or after the M6 starts, so the M6 already runs there."""
    return int(math.ceil(frame - 1e-6))


def is_mark(name: str) -> bool:
    """True for a mark this module named (the user's own marks are left alone)."""
    return bool(MARK_RE.match(name or ""))


def tool_marks(pieces, f0: float, fps: float) -> list:
    """[(frame, tool, line)] – one row at each tool change (a TOOL move: the M6) of a step's pieces."""
    out = []
    for p in pieces:
        m = p.move
        if m.kind == "TOOL" and m.tool:
            out.append((f0 + p.v0 * fps, int(m.tool), int(m.top or m.line)))
    return out


def line_rows(pieces, f0: float, fps: float, end: float | None = None) -> list:
    """[(frame, line)]: from that frame on the machine runs that line of the program (its own line, ``Move.top``); a
    last row (frame of ``end`` s, 0) where the step ends. Rows only where the line changes."""
    out, last = [], None
    for p in pieces:
        line = int(p.move.top or p.move.line)
        if line != last:
            out.append((f0 + p.v0 * fps, line))
            last = line
    if out:
        if end is None:
            q = pieces[-1]
            end = q.v0 + q.vd
        out.append((f0 + end * fps, 0))
    return out


def row_at(frames: list, frame: float) -> int:
    """The row of ``frame`` among rows sorted by their frames (a row holds from its frame to the next one's); -1
    before the first."""
    return bisect.bisect_right(frames, frame + 1e-6) - 1


def next_mark(frames: list, frame: float) -> float | None:
    """The first mark after ``frame`` (from the start again after the last one); None without marks."""
    fs = sorted(frames)
    if not fs:
        return None
    k = bisect.bisect_right(fs, frame + 0.5)
    return fs[k] if k < len(fs) else fs[0]


class Breach(NamedTuple):
    axis: str              # "X", "Y", "Z"
    past: float            # mm beyond the travel (the most on that line)
    line: int              # the program's own line
    side: int              # +1 beyond "to", -1 below "from"


def _arc_points(m, z0, z1):
    """Endpoints and analytic extrema. The normal axis and G43 lift vary
    linearly with path fraction. A vertical plane can thus have a tilted Z
    sinusoid. Only the first and last occurrence of each peak can win.
    """
    from .gcode import PLANES

    i, j, _ = PLANES[m.plane]
    start = math.atan2(m.a[j] - m.centre[j], m.a[i] - m.centre[i])
    phases = []
    for axis, offset in ((i, 0), (j, math.pi / 2)):
        # d/du [R cos(start + sweep*u - offset) + dz*u] = 0
        dz = z1 - z0 if axis == 2 else 0
        if abs(m.sweep * m.r0) <= abs(dz):
            continue
        angle = math.asin(dz / (m.sweep * m.r0))
        phases.extend((offset + angle, offset + math.pi - angle))
    yield m.a, z0
    yield m.b, z1
    for phase in phases:
        first = ((phase - start) * (1 if m.sweep > 0 else -1)) % math.tau
        turns = math.floor((abs(m.sweep) - first) / math.tau)
        if turns < 0:
            continue
        for n in {0, turns}:
            u = (first + n * math.tau) / abs(m.sweep)
            yield m.at(u), z0 + u * (z1 - z0)


def _points(item, lift):
    """Scheduled changer legs, offset transitions and programmed movements."""
    m = getattr(item, "move", item)
    if m.kind == "TOOL":
        change = getattr(item, "change", None)
        if change is not None:
            times = {t for t, pt in change.knots()}
            if lift is not None:
                end = item.v0 + item.vd
                times.update(lift.times[bisect.bisect_left(lift.times, item.v0):bisect.bisect_right(lift.times, end)])
            for t in times:
                yield change.point_at(t, m.b), lift(t) if lift is not None else 0
        return
    if not m.moving:
        return
    z0 = lift(item.v0) if lift is not None else 0
    z1 = lift(item.v0 + item.vd) if lift is not None else 0
    if m.kind == "ARC":
        yield from _arc_points(m, z0, z1)
    else:
        yield m.b, z1


def travel_breaches(moves, travel: dict, tol: float = 0.001, *, lift=None, machine_samples=None) -> list:
    """Check scheduled pieces with the same spindle lift as Build. Plain
    moves alone describe only the programmed path. For transformed rotary
    motion Build supplies the actual machine keys and flags the gaps.
    """
    best: dict = {}
    if not travel:
        return []

    def check(m, p, dz):
        line = int(m.top or m.line)
        for i, (lo, hi) in travel.items():
            v = float(p[i]) + (dz if i == 2 else 0)
            for side, past in ((1, v - hi), (-1, lo - v)):
                if past > tol:
                    key = (i, line)
                    if key not in best or past > best[key].past:
                        best[key] = Breach("XYZ"[i], past, line, side)

    if machine_samples is not None:
        for m, pt, dz in machine_samples:
            check(m, pt, dz)
    else:
        for item in moves:
            m = getattr(item, "move", item)
            for pt, dz in _points(item, lift):
                check(m, pt, dz)
    return sorted(best.values(), key=lambda b: (b.line, b.axis))


def breach_text(b: Breach) -> str:
    """'X goes 40 mm past its travel at line 112'."""
    decimals = 0 if b.past >= 9.5 else 1 if b.past >= 0.05 else 2 if b.past >= 0.005 else 3
    past = units_text.mm(b.past / 1000.0, decimals)
    if past == units_text.mm(0, decimals):
        past = units_text.units.show(b.past / 1000.0, "size", unit="mm", decimals=decimals)
    return f"{b.axis} goes {past} past its travel at line {b.line}"


def travel_texts(breaches: list, n: int = SHOW_FIRST) -> list:
    """The first ``n`` breaches in words, then 'and 12 more' (one string per line)."""
    out = [breach_text(b) for b in breaches[:n]]
    if len(breaches) > n:
        out.append(f"and {len(breaches) - n} more")
    return out


def lesson_cut(diameter: float, flutes: int, vc: float, fz: float, depth: float, pass_depth: float,
               length: float, plunge_share: float = 0.25, back: float = 1.0) -> dict:
    """The numbers of a real slot (task 0530, C5): spindle speed n = vc·1000 / (π·D) rpm, feed vf = fz·z·n mm/min,
    passes = depth / depth per pass (rounded up), the time of every pass along + down (at ``plunge_share`` of the
    feed) + ``back`` s back to the start. Every length in mm, vc in m/min, fz in mm per tooth."""
    n = vc * 1000.0 / (math.pi * diameter)
    n = round(n / 10.0) * 10.0
    vf = round(fz * flutes * n / 10.0) * 10.0
    passes = max(1, math.ceil(depth / pass_depth - 1e-9))
    along = length / vf * 60.0
    down = pass_depth / (vf * plunge_share) * 60.0
    return {"rpm": n, "feed": vf, "fz": fz, "flutes": flutes, "vc": vc, "passes": passes, "pass_depth": pass_depth,
            "seconds": round(passes * (along + down + back))}
