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


def _points(m) -> list:
    """Where a move goes: its end, and along an arc. Not its start – that is the move before's end: a line that comes
    back from past the travel is not reported again."""
    if m.kind == "ARC":
        return [m.at(k / 16) for k in range(1, 17)]
    return [m.b]


def travel_breaches(moves, travel: dict, tol: float = 0.001) -> list:
    """Every (axis, line) where a move goes past its axis' travel: ``travel`` = {0: (from, to), 1: …, 2: …} in machine
    coordinates (mm), only the axes that have one. One row per axis and line (the furthest point), in line order."""
    best: dict = {}
    for m in moves:
        if not getattr(m, "moving", True) or m.kind in ("TOOL", "DWELL", "PAUSE", "SPINDLE"):
            continue
        line = int(m.top or m.line)
        for p in _points(m):
            for i, (lo, hi) in travel.items():
                v = float(p[i])
                for side, past in ((1, v - hi), (-1, lo - v)):
                    if past > tol:
                        key = (i, line)
                        if key not in best or past > best[key].past:
                            best[key] = Breach("XYZ"[i], past, line, side)
    return sorted(best.values(), key=lambda b: (b.line, b.axis))


def breach_text(b: Breach) -> str:
    """'X goes 40 mm past its travel at line 112'."""
    past = units_text.mm(b.past / 1000.0, 0 if b.past >= 9.5 else 1)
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
