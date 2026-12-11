"""Multi-crane lifts (task 0610, piece D): each crane's share under the lift's slider in the Lead motions drop-down, in
the Keep open window and – read-only, as everything there – in the Client view (study 0573 pick 13).

One row per crane: a bar of its share of the load (tonnes and %), the use of its tandem limit (or its chart when none
was entered), its rope off plumb, and its worst check as the row's look (red = a check over its limit, amber = close or
not entered). The numbers come from the lift's table (``lifting_multi_table.readout``) – nothing is worked out while the
drop-down draws (< 1 ms a draw). While the table is made again (after a reopen, a touch-up, a model update) the rows
say "Working out the lift…"; a lift that cannot play says why in one line.
"""

from __future__ import annotations

import math
import time

from . import lifting_multi as ML
from . import lifting_multi_table as T

ICON = {"red": "ERROR", "amber": "INFO", "ok": "CHECKMARK", "not_checked": "QUESTION"}
TIMING = {"last_ms": 0.0, "count": 0}       # the last draw's time (tests, the PC check, the report)


def lift_of(scene, lm):
    """The multi-crane lift whose slider ``lm`` is, or None (fast: by its tag)."""
    uid = getattr(lm, "made_by", "")
    if not uid:
        return None
    it = ML.by_uid(scene, uid)
    if it is None:
        return None
    m = ML.master_of(scene, it)
    return it if m is not None and m.name == lm.name else None


def rows(scene, it, pct: float) -> list:
    """[(crane, share t, share 0–1, use 0–1 or nan, rope °, status)] for the bars at ``pct``."""
    got = T.readout(scene, it, pct)
    total = sum(max(kg, 0.0) for _k, kg, _u, _g, _s in got) or 1.0
    return [(k, kg / 1000.0, max(kg, 0.0) / total, use, deg, st) for k, kg, use, deg, st in got]


def draw_shares(layout, scene, lm) -> bool:
    """Under ``lm``'s slider: nothing unless ``lm`` is a multi-crane lift's slider. True when something was drawn."""
    t0 = time.perf_counter()
    it = lift_of(scene, lm)
    if it is None:
        return False
    col = layout.column(align=True)
    fp = ML._fingerprint(scene, it)                         # once a draw: problems and the table's key share it
    probs = ML.problems(scene, it, fp)
    gone = [p for p in probs if "no longer" in p or "deleted" in p or "gone" in p]
    if gone:
        r = col.row()
        r.alert = True
        r.label(text=gone[0], icon="ERROR")
        _done(t0)
        return True
    work = T.working(scene, it)
    if work is None and T.refresh_if_stale(scene, it, fp):    # a touch-up by hand: the table again (a job, ~0.15 ms here)
        work = T.working(scene, it)
    err = T.error(it) if work is None else ""
    if err:
        r = col.row()
        r.alert = True
        r.label(text=err, icon="ERROR")
        _done(t0)
        return True
    got = rows(scene, it, float(lm.position))
    if work is not None or not got:
        col.label(text="Working out the lift…" + (f" {work * 100:.0f} %" if work else ""), icon="TIME")
        _done(t0)
        return True
    for k, t, share, use, deg, st in got:
        r = col.row(align=True)
        r.alert = st == "red"
        name = r.row()
        name.ui_units_x = 4
        name.label(text=k, icon=ICON.get(st, "BLANK1"))
        r.progress(factor=min(max(share, 0.0), 1.0), type="BAR", text=f"{t:.1f} t · {share * 100:.0f} %")
        u = r.row()
        u.ui_units_x = 4
        u.label(text="use –" if math.isnan(use) else f"use {use * 100:.0f} %")
        g = r.row()
        g.ui_units_x = 3
        g.label(text=f"{deg:.1f}°")
    if probs:
        col.label(text=probs[0], icon="INFO")
    _done(t0)
    return True


def _done(t0) -> None:
    TIMING["last_ms"] = (time.perf_counter() - t0) * 1000.0
    TIMING["count"] += 1
