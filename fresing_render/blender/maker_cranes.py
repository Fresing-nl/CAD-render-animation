"""The workshop's overhead cranes in the scene (task 0623a, designed in prep P0623: ``tasks/0623_prep/DESIGN.md`` §6).

The cranes' choices live in the workshop's ONE settings text (``ws.cranes``, ``core/workshop_runway.py``); each crane
is 0617's app-made model (``blender/workshop_crane.py``) whose root carries ``TAG`` = its id in the workshop ("k1",
"k1.2"). ``sync`` – hooked into ``maker_workshop.AFTER`` – makes the models agree with the settings after every build
and rebuild: a new crane is made, a crane whose span / length / rail height / choices changed is remade IN PLACE (its
joints, their values, lead motions and Build steps stay), a crane whose place changed has its root moved (never a
part: 0468), a crane whose entry or room is gone is removed with its lead motions. A crane that cannot stand where it
is now (``Placed.made`` false: not a rectangle where it sweeps, too narrow, too low, a column in its way … – the
sentence says why) is **hidden** (its collection, in the view and in renders), not removed, so the second of two
corner moves, or Ctrl+Z, brings it back with its joints and lead motions; one never made waits. Nothing is remade when
nothing of a crane changed.

``HOLD`` is raised round live steps (0623c: a corner dragged): ``sync`` then only notes that it owes a pass, and
``release(scene)`` does it once.
"""

from __future__ import annotations

import json
import time

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix

from ..core import workshop as W
from ..core import workshop_crane as C
from ..core import workshop_runway as R
from . import maker_workshop as MW
from . import workshop_crane as WC

TAG = "fr_ws_crane"                 # on a crane's root: its id among the workshop's cranes
TIMES: dict = {}
HOLD = [0]                          # > 0 while live steps run (a corner dragged): the cranes follow at the release
PENDING = [False]                   # a sync was skipped while HOLD was up
GONE = ("crane_room", "crane_broken")   # a crane whose room went (or whose entry is unreadable) is removed


def roots(scene) -> dict:
    """{id: root} of the workshop's cranes (from the cached model roots: no walk of the scene)."""
    from . import panel_cache
    out = {}
    for r in panel_cache.model_roots(scene):
        cid = r.get(TAG)
        if isinstance(cid, str) and cid and cid not in out:
            out[cid] = r
    return out


def _key(c: C.Crane) -> str:
    d = c.to_data()
    d.pop("name", None)                                  # (the model keeps the name it was made with)
    return json.dumps(d, sort_keys=True)


def _moved(r, m: Matrix) -> bool:
    return any(abs(a - b) > 1e-6 for ra, rb in zip(r.matrix_basis, m) for a, b in zip(ra, rb))


def sync(scene, ws, names=None) -> dict:
    """The cranes' models made to agree with ``ws.cranes``. Returns {"made", "remade", "moved", "removed"} (``{}``
    while ``HOLD`` is up)."""
    if HOLD[0]:
        PENDING[0] = True
        return {}
    PENDING[0] = False
    t0 = time.perf_counter()
    try:
        placed = R.plan(ws) if ws is not None else []
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError):
        placed = None                                    # (``check`` says it in words; what stands is left alone)
    t1 = time.perf_counter()
    done = {"made": 0, "remade": 0, "moved": 0, "removed": 0}
    if placed is None:
        TIMES.clear()
        TIMES.update(plan=t1 - t0, models=0.0, **done)
        return done
    have = roots(scene)
    done["hidden"] = 0
    for p in placed:
        if not p.id:
            continue
        if not p.made:
            if not any(x.code in GONE for x in p.problems):
                r = have.pop(p.id, None)                 # hidden as it stood (joints, lead motions kept): the
                if r is not None and _show(r, False):    # sentence says why it cannot stand; a new one waits
                    done["hidden"] += 1
            continue
        m = Matrix(p.matrix)
        r = have.pop(p.id, None)
        if r is not None:
            _show(r, True)
        if r is None:
            c = C.fitted(p.crane)
            r = WC.make(scene, c, at=m)
            r[TAG] = p.id
            done["made"] += 1
            continue
        want = C.fitted(p.crane)
        if _key(WC.crane_of(r)) != _key(want):
            WC.remake(scene, r, want)
            done["remade"] += 1
        if _moved(r, m):
            r.matrix_basis = m
            done["moved"] += 1
    for r in have.values():
        _remove(scene, r)
        done["removed"] += 1
    if done["made"] or done["removed"]:
        from . import panel_cache
        panel_cache.drop()
    TIMES.clear()
    TIMES.update(plan=t1 - t0, models=time.perf_counter() - t1, **done)
    return done


def _show(root, on: bool) -> bool:
    """The crane's own collection shown / hidden (view and render); True when it changed."""
    changed = False
    for col in root.users_collection:
        if col.hide_viewport == on or col.hide_render == on:
            col.hide_viewport = col.hide_render = not on
            changed = True
    return changed


def _remove(scene, root) -> None:
    """0617's ``remove`` + the lead motions that move only this crane's joints (their rows on it go from others)."""
    from . import lead_motions
    mine = {j.name for j in (WC.joint(scene, root, k) for k in ("bridge", "trolley", "hoist")) if j is not None}
    WC.remove(scene, root)
    if not mine:
        return
    lms = scene.fresing.lead_motions
    for i in reversed(range(len(lms))):
        lm = lms[i]
        on = [r for r in lm.rows if not lead_motions.is_child(r)]
        if on and all(r.joint in mine for r in on) and len(on) == len(lm.rows):
            lead_motions.remove(scene, i)
            continue
        for k in reversed(range(len(lm.rows))):
            if not lead_motions.is_child(lm.rows[k]) and lm.rows[k].joint in mine:
                lm.rows.remove(k)


@persistent
def _on_load(_dummy=None) -> None:
    HOLD[0] = 0                                          # (a hold never outlives its project)
    PENDING[0] = False


def release(scene) -> dict:
    """``HOLD`` taken down by one; the pass it held back is done when the last hold goes."""
    HOLD[0] = max(0, HOLD[0] - 1)
    if HOLD[0] or not PENDING[0]:
        return {}
    return sync(scene, MW.get(scene))


def register():
    if sync not in MW.AFTER:
        MW.AFTER.append(sync)                            # (after the doors' hook: 0622a puts its own first)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    if sync in MW.AFTER:
        MW.AFTER.remove(sync)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


# ------------------------------------------------------------------------------------------------- change calls

def _entry(ws: W.Workshop, runway: str) -> dict:
    for e in ws.cranes:
        if isinstance(e, dict) and e.get("id") == runway:
            if not isinstance(e.get("cranes"), list):
                e["cranes"] = []
            return e
    raise MW.WorkshopError(f"This workshop has no crane runway \"{runway}\".")


def _own(choices: dict) -> dict:
    bad = [k for k in choices if k not in R.OWN]
    if bad:
        raise MW.WorkshopError(f"A crane has no setting \"{bad[0]}\" that you can choose.")
    return dict(choices)


def _store(scene, ws: W.Workshop, names=()) -> None:
    MW.rebuild(scene, ws, set(names))


def add(scene, room: str, **choices) -> str:
    """A runway with one crane in ``room``; the room's lamps are raised above it when they hang in its way (one line
    says so on the page while they do). Returns the runway's id."""
    ws = MW.copy(scene)
    try:
        rm = ws.room(room)
    except (KeyError, W.WorkshopError) as e:
        raise MW.WorkshopError(f"This workshop has no room \"{room}\".") from e
    if not isinstance(ws.cranes, list):
        ws.cranes = []
    entry = R.new_entry(ws, room, **_own(choices))
    ws.cranes.append(entry)
    names: set = set()
    p = next((q for q in R.plan(ws) if q.runway == entry["id"]), None)
    if p is not None and p.made and p.lamp_drop is not None:
        now = rm.lamp_drop if rm.lamp_drop is not None else W.sizes(rm.eaves).lamp_drop
        if now > p.lamp_drop + 1e-6:
            rm.lamp_drop = p.lamp_drop
            names |= W.changes(ws, room=room, detail=MW.detail(scene))
    _store(scene, ws, names)
    return entry["id"]


def add_second(scene, runway: str, **choices) -> str:
    """A second crane on a runway (it parks at the far end). Returns its id ("k1.2")."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if len(e["cranes"]) >= R.MOST:
        raise MW.WorkshopError(f"The runway \"{runway}\" has two cranes already: two share a runway at most.")
    e["cranes"].append(_own(choices))
    _store(scene, ws)
    return R.crane_id(runway, len(e["cranes"]) - 1)


def set_crane(scene, runway: str, index: int = 0, **choices) -> None:
    """A crane's own choices (``workshop_runway.OWN``: capacity, girders, control, colours …)."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if not 0 <= index < len(e["cranes"]) or not isinstance(e["cranes"][index], dict):
        raise MW.WorkshopError(f"The runway \"{runway}\" has no crane {index + 1}.")
    e["cranes"][index].update(_own(choices))
    _store(scene, ws)


_RUNWAY = ("on", "bay", "rail_z", "room")


def set_runway(scene, runway: str, **settings) -> None:
    """The runway's choices: ``on`` ("auto" / "columns" / "walls"), ``bay`` (0 = by itself), ``rail_z`` (None = as
    high as fits), ``room``."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    for k, v in settings.items():
        if k not in _RUNWAY:
            raise MW.WorkshopError(f"A crane runway has no setting \"{k}\".")
        if k == "on" and v not in R.ON:
            raise MW.WorkshopError("A crane runway stands on \"auto\", \"columns\" or \"walls\".")
        e[k] = v
    _store(scene, ws)


def remove(scene, runway: str, index: int | None = None) -> None:
    """A runway with its cranes (``index`` None), or one crane of it: the other keeps its model and joints (it is
    then the first, at the near end)."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if index is None or len(e["cranes"]) <= 1:
        if index is not None and not 0 <= index < max(1, len(e["cranes"])):
            raise MW.WorkshopError(f"The runway \"{runway}\" has no crane {index + 1}.")
        ws.cranes = [x for x in ws.cranes if x is not e]
        _store(scene, ws)
        return
    if not 0 <= index < len(e["cranes"]):
        raise MW.WorkshopError(f"The runway \"{runway}\" has no crane {index + 1}.")
    have = roots(scene)
    gone = have.get(R.crane_id(runway, index))
    if gone is not None:
        _remove(scene, gone)
    for i in range(index + 1, len(e["cranes"])):            # the ones after it move up: their models are kept
        r = have.get(R.crane_id(runway, i))
        if r is not None:
            r[TAG] = R.crane_id(runway, i - 1)
    del e["cranes"][index]
    from . import panel_cache
    panel_cache.drop()
    _store(scene, ws)
