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

from ..core import units_text as ut
from . import lifting_multi as ML
from . import lifting_multi_table as T

ICON = {"red": "ERROR", "amber": "INFO", "ok": "CHECKMARK", "not_checked": "QUESTION"}
TIMING = {"last_ms": 0.0, "count": 0}       # the last draw's time (tests, the PC check, the report)
HOLD_S = 0.5                                # s: a lift's problems / staleness are looked at again after this
_SEEN: dict = {}                            # uid -> (time, problems, fingerprint)
_LATER: set = set()                         # (scene name, uid) a timer looks at again


def forget(uid: str | None = None) -> None:
    """The lift is gone or reopened: nothing kept (the next draw looks at it)."""
    if uid is None:
        _SEEN.clear()
    else:
        _SEEN.pop(uid, None)


def look(scene, it) -> tuple[list, str]:
    """Look at the lift now: its problems and its lead motions' fingerprint (kept for the draws), and a new table when
    the lift was touched up by hand. Propose, Check and the timer call it – a draw only reads what it kept."""
    fp = ML._fingerprint(scene, it)
    probs = ML.problems(scene, it, fp)
    _SEEN[it.uid] = (time.monotonic(), probs, fp)
    if T.working(scene, it) is None and not [p for p in probs if "no longer" in p or "deleted" in p or "gone" in p]:
        T.refresh_if_stale(scene, it, fp)
    return probs, fp


def _look_later(scene, it) -> None:
    """A timer looks at the lift again and draws once more, so a touch-up by hand shows by itself (the draw itself
    stays < 1 ms: a fingerprint costs ~0.15–0.4 ms, more on a slow PC)."""
    key = (scene.name, it.uid)
    if key in _LATER:
        return
    import bpy
    _LATER.add(key)

    def tick():
        _LATER.discard(key)
        sc = bpy.data.scenes.get(key[0])
        lift = ML.by_uid(sc, key[1]) if sc is not None else None
        if lift is None:
            _SEEN.pop(key[1], None)
            return None
        try:
            look(sc, lift)
        except Exception as exc:  # noqa: BLE001 - a draw must never fail for it
            print(f"Fresing Render (multi-crane lift): could not look at the lift: {exc}")
        wm = getattr(bpy.context, "window_manager", None)
        for win in (wm.windows if wm is not None else []):
            for area in win.screen.areas:
                area.tag_redraw()
        return None
    try:
        bpy.app.timers.register(tick, first_interval=0.05)
    except Exception:  # noqa: BLE001 - no timers: the next draw after HOLD_S looks itself
        _LATER.discard(key)


def seen(scene, it) -> tuple[list, str, bool]:
    """(problems, fingerprint, fresh) for a draw: what ``look`` kept; older than ``HOLD_S`` → a timer looks again (or,
    without a timer, this draw). Nothing kept (the first draw after a reopen): looked at now (``fresh``)."""
    got = _SEEN.get(it.uid)
    if got is None:
        probs, fp = look(scene, it)
        return probs, fp, True
    if time.monotonic() - got[0] >= HOLD_S:
        import bpy
        if bpy.app.timers is not None and not bpy.app.background:
            _look_later(scene, it)
        else:
            probs, fp = look(scene, it)
            return probs, fp, True
    return got[1], got[2], False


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
    probs, fp, fresh = seen(scene, it)                      # twice a second at most (problems, the table's key)
    gone = [p for p in probs if "no longer" in p or "deleted" in p or "gone" in p]
    if gone:
        r = col.row()
        r.alert = True
        r.label(text=gone[0], icon="ERROR")
        _done(t0)
        return True
    work = T.working(scene, it)                             # (a touch-up by hand: ``look`` asked for the table)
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
        r.progress(factor=min(max(share, 0.0), 1.0), type="BAR", text=f"{ut.t(t, 1)} · {share * 100:.0f} %")
        u = r.row()
        u.ui_units_x = 4
        u.label(text="use –" if math.isnan(use) else f"use {use * 100:.0f} %")
        g = r.row()
        g.ui_units_x = 3
        g.label(text=ut.deg(deg, 1))
    from . import lifting_multi_sea                         # task 0858f: how two sides move against each other
    text, bad = lifting_multi_sea.line(scene, it, short=True)
    if text:
        r = col.row()
        r.alert = bad
        r.label(text=text, icon="ERROR" if bad else "MOD_OCEAN")
    if probs:
        col.label(text=probs[0], icon="INFO")
    _done(t0)
    return True


def _done(t0) -> None:
    TIMING["last_ms"] = (time.perf_counter() - t0) * 1000.0
    TIMING["count"] += 1
