"""Task 0852o: the numbers beside the mouse while a crane is placed or a set-down point picked (no Blender).

The plan's own check (``lifting_path.Checks.use``: C1) at the pose Hook to here would take for the point – nothing is
summed a second time here. ``Spot.why`` is the plain word when there is no use to give."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import lifting
from . import lifting_reach as LR
from . import units_text as ut

NO_LOAD, NO_CHART, OUT, NO_CAPACITY = "no load yet", "no chart", "out of reach", "no capacity here"


@dataclass
class Spot:
    radius: float | None = None       # m, slew axis -> the point
    capacity: float | None = None     # kg
    use: float | None = None
    status: str = lifting.NOT_CHECKED
    why: str = ""
    note: str = ""                    # what was taken for granted


OUT_NOTE = "outriggers out"


def set_up(checks, values: dict, pose: dict) -> tuple:
    """(values, note): a crane standing with its outriggers further in than every chart wants (a crane just placed:
    travel) is looked at with the outriggers of its file's Set up pose ``pose``, and the line says so."""
    need = [c.config.get("outriggers") for c in checks.charts]
    need = [float(x) for x in need if isinstance(x, (int, float))]
    have = checks.setup(values).get("outriggers")
    if not need or have is None or have >= min(need) - 1e-6 or not pose:
        return values, ""
    out = {**values, **pose}
    now = checks.setup(out).get("outriggers")
    return (out, OUT_NOTE) if now is not None and now > have else (values, "")


def at_pose(checks, values: dict) -> Spot:
    """The plan's numbers at a pose."""
    ro, row = checks.use(values)
    out = Spot(radius=ro.radius, capacity=ro.capacity, use=ro.use, status=row.status)
    if checks.plan.missing:
        out.why = row.words
    elif not checks.charts:
        out.why = NO_CHART
    elif ro.tilt:                                         # an A-frame: its load comes from a table by tilt, never a chart
        out.why = NO_CAPACITY if ro.capacity is None else ""
    elif ro.chart is None:
        out.why = "no chart for this set-up"
    elif ro.capacity is None:
        longest = max((float(r) for r in ro.chart.radius), default=0.0)
        out.why = OUT if ro.radius > longest else NO_CAPACITY
    return out


def at_point(checks, values: dict, target_mm, boom_m: float | None = None) -> Spot:
    """The hook plumb on ``target_mm`` (the crane's model frame): the pose Hook to here finds, then the plan's check."""
    p = checks.plan
    a = LR.hook_to(checks.rig, target_mm, values, checks.charts, checks.setup(values),
                   load_kg=max(p.load_kg, 0.0) * max(p.contingency, 0.0), hook_block_kg=p.hook_block_kg,
                   boom_m=boom_m)
    if not a.ok:
        return Spot(radius=a.radius or None, status=lifting.RED, why=OUT)      # an A-frame gives none
    return at_pose(checks, {**values, **a.values})


def words(spot: Spot) -> list:
    """[(text, status or "")]: the pieces of the line beside the mouse; a status colours its piece."""
    if spot.why == NO_LOAD:
        return [("No load yet", "")]
    out = [(f"Radius {ut.m(spot.radius, 1)}", "")] if spot.radius is not None else []
    if spot.why:
        out.append((spot.why, spot.status if spot.status != lifting.NOT_CHECKED else ""))
        return out
    out.append((f"capacity {ut.t(lifting.tonnes(spot.capacity), 1)}", ""))
    out.append((f"use {spot.use * 100:.0f} %", spot.status))
    if spot.note:
        out.append((spot.note, ""))
    return out


def reach(ok, longest: float, steps: int = 24, finer: int = 6) -> float | None:
    """The furthest radius (m) for which ``ok(radius)`` holds, up to ``longest``: None when none does."""
    if longest <= 0:
        return None
    rs = np.linspace(longest / steps, longest, steps)
    last = None
    for i in range(len(rs) - 1, -1, -1):                # from far in: the first that holds
        if ok(float(rs[i])):
            last = i
            break
    if last is None:
        return None
    lo = float(rs[last])
    if last == len(rs) - 1:
        return lo
    hi = float(rs[last + 1])
    for _ in range(finer):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo
