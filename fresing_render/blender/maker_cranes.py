"""PROTOTYPE (prep P0623, branch ``prep/0623-runway-cranes`` – never merged): the workshop's overhead cranes in the
scene. The cranes' choices live in the workshop's ONE settings text (``ws.cranes``, see ``core/workshop_runway.py``);
each crane is 0617's app-made model (``blender/workshop_crane.py``) whose root carries ``TAG`` = its id in the
workshop ("k1", "k1.2"). ``sync`` – hooked into ``maker_workshop.AFTER`` – makes the models agree with the settings
after every build / rebuild: a new crane is made, a crane whose span / length / rail height / choices changed is
remade IN PLACE (its joints, their values, lead motions and Build steps stay), a crane whose place changed has its
root moved (never a part: 0468), a crane that is gone is removed.
"""

from __future__ import annotations

import json
import time

import bpy
from mathutils import Matrix

from ..core import workshop as W
from ..core import workshop_crane as C
from ..core import workshop_runway as R
from . import maker_workshop as MW
from . import workshop_crane as WC

TAG = "fr_ws_crane"                 # on a crane's root: its id among the workshop's cranes
TIMES: dict = {}
HOLD = [0]                          # > 0 while a corner is dragged live: the cranes follow at the release


def roots(scene) -> dict:
    """{id: root} of the workshop's cranes (from the cached model roots: no walk of the scene)."""
    from . import panel_cache
    return {r[TAG]: r for r in panel_cache.model_roots(scene) if TAG in r}


def _same(a: C.Crane, b: C.Crane) -> bool:
    da, db = a.to_data(), b.to_data()
    da.pop("name", None)
    db.pop("name", None)
    return json.dumps(da, sort_keys=True) == json.dumps(db, sort_keys=True)


def sync(scene, ws, names=None) -> dict:
    """The cranes' models made to agree with ``ws.cranes``. Returns {"made", "remade", "moved", "removed"}."""
    if HOLD[0]:
        return {}
    t0 = time.perf_counter()
    placed = R.plan(ws) if ws is not None else []
    t1 = time.perf_counter()
    have = roots(scene)
    done = {"made": 0, "remade": 0, "moved": 0, "removed": 0}
    for p in placed:
        if not p.matrix:                                     # (its room is gone)
            continue
        m = Matrix(p.matrix)
        r = have.pop(p.id, None)
        if r is None:
            p.crane.name = p.crane.name if p.crane.name != C.Crane.name else "Overhead crane"
            r = WC.make(scene, p.crane, at=m)
            r[TAG] = p.id
            done["made"] += 1
            continue
        want = C.fitted(p.crane)
        if not _same(WC.crane_of(r), want):
            WC.remake(scene, r, want)
            done["remade"] += 1
        if any(abs(a - b) > 1e-6 for ra, rb in zip(r.matrix_basis, m) for a, b in zip(ra, rb)):
            r.matrix_basis = m
            done["moved"] += 1
    for r in have.values():
        WC.remove(scene, r)
        done["removed"] += 1
    TIMES.clear()
    TIMES.update(plan=t1 - t0, models=time.perf_counter() - t1, **done)
    return done


def register():
    if sync not in MW.AFTER:
        MW.AFTER.append(sync)


def unregister():
    if sync in MW.AFTER:
        MW.AFTER.remove(sync)


# ------------------------------------------------------------------------------------------------- change calls

def add(scene, room: str, **choices) -> str:
    """A runway with one crane in ``room``; the room's lamps are raised above it when they hang in its way (one line
    says so on the page). Returns the runway's id."""
    ws = MW.copy(scene)
    entry = R.new_entry(ws, room, **choices)
    ws.cranes.append(entry)
    names = set()
    p = next(q for q in R.plan(ws) if q.runway == entry["id"])
    rm = ws.room(room)
    if p.lamp_drop is not None:
        now = rm.lamp_drop if rm.lamp_drop is not None else W.sizes(rm.eaves).lamp_drop
        if now > p.lamp_drop:
            rm.lamp_drop = p.lamp_drop
            names |= W.changes(ws, room=room, detail=MW.detail(scene))
    MW.rebuild(scene, ws, names)
    return entry["id"]


def add_second(scene, runway: str, **choices) -> None:
    """A second crane on a runway."""
    ws = MW.copy(scene)
    e = next(e for e in ws.cranes if e.get("id") == runway)
    e["cranes"].append({k: v for k, v in choices.items() if k in R.OWN})
    MW.rebuild(scene, ws, set())


def set_crane(scene, runway: str, index: int = 0, **choices) -> None:
    ws = MW.copy(scene)
    e = next(e for e in ws.cranes if e.get("id") == runway)
    e["cranes"][index].update({k: v for k, v in choices.items() if k in R.OWN})
    MW.rebuild(scene, ws, set())


def remove(scene, runway: str) -> None:
    ws = MW.copy(scene)
    ws.cranes = [e for e in ws.cranes if e.get("id") != runway]
    MW.rebuild(scene, ws, set())
