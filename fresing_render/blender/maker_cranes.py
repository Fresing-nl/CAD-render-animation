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

Task 0623c adds what the view and the page's *Lift and move* ask: ``placed`` (the plan, kept per settings text),
``at_point`` (the crane a click on the floor lands on: inside its runway's area, the nearer hook of two),
``picked`` (``maker.pick`` = "crane k1"), ``lift_points`` / ``lift_and_move`` (0617's lead motion from the room's
largest door, on the floor, to over the machine's middle at its top + 0.5 m, the hook travelling at its highest).

Task 0834b: *Lift and move* follows. What the button made carries ``LIFT`` (what it was like, and what it was made for);
``follow`` – at the end of every ``sync``, after a machine was moved (``place._after``) or updated – makes it again in
place while it is still like that, and marks one the user changed (``stale``: "made for the hall as it was"). Where the
hook can really go is ``core/crane_lift.ends``; ``said`` = the sentence when that is not over the machine.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import crane_lift, units
from ..core import workshop as W
from ..core import workshop_crane as C
from ..core import workshop_runway as R
from ..core import workshop_small as SMALL
from ..core import workshop_stands as STANDS
from . import joints, lead_motions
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
    rode = _riding(scene, have)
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
        from . import panel_cache, tree
        panel_cache.drop()
        tree.count_models(scene)                         # task 0746: the cranes are models – 4 and 6 light up
    t2 = time.perf_counter()
    if ws is not None:
        follow(scene, rode, bool(done["made"] or done["remade"] or done["moved"]))
    TIMES.clear()
    TIMES.update(plan=t1 - t0, models=t2 - t1, lift=time.perf_counter() - t2, **done)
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
    mine = {j.name for j in (WC.joint(scene, root, k) for k in WC.KEYS) if j is not None}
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
        MW.AFTER.insert(0, sync)                         # (before the doors' joints, whose batch ends with the scene
        #                                                  update that takes the cranes' changes in too: task 0860b)
    if _note not in lead_motions.NOTES:
        lead_motions.NOTES.append(_note)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister():
    if sync in MW.AFTER:
        MW.AFTER.remove(sync)
    if _note in lead_motions.NOTES:
        lead_motions.NOTES.remove(_note)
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


def _own(choices: dict, kind: str = "BRIDGE") -> dict:
    bad = [k for k in choices if k not in STANDS.own_keys(kind)]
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


def add_stand(scene, kind: str, place: dict, typed=(), **choices) -> str:
    """Task 0626b: a jib or gantry crane at ``place`` (the keys of ``core/workshop_stands.py``), made to stand clear there
    where it can (lower, a shorter arm, less of a turn – never what is named in ``typed``). Returns its id."""
    if kind not in STANDS.KINDS:
        raise MW.WorkshopError(f"There is no kind of crane \"{kind}\".")
    ws = MW.copy(scene)
    if not isinstance(ws.cranes, list):
        ws.cranes = []
    return _add_entry(scene, ws, STANDS.fit(ws, STANDS.new_entry(ws, kind, place, **_own(choices, kind)), typed))


def add_small(scene, room: str, kind: str = "LIGHT", **choices) -> str:
    """Task 0831b: a light crane or single track that fits itself in ``room`` – hung from its roof, in a yard on its own
    frame –, its load and hoist by the height there is, ``choices`` on top. Returns its id."""
    if kind not in ("LIGHT", "MONORAIL"):
        raise MW.WorkshopError("A gantry on castors is put down with a click on the floor.")
    ws = MW.copy(scene)
    if not isinstance(ws.cranes, list):
        ws.cranes = []
    entry = SMALL.in_room(ws, room, kind)
    entry["cranes"][0].update(_own(choices, kind))
    return _add_entry(scene, ws, entry)


def _add_entry(scene, ws, entry: dict) -> str:
    ws.cranes.append(entry)
    names: set = set()
    p = next((q for q in R.plan(ws) if q.runway == entry["id"]), None)
    if p is not None and not p.made:
        raise MW.WorkshopError(p.problems[-1].sentence(MW._show) if p.problems else "This crane cannot stand there.")
    if p is not None and p.room and any(x.code == "crane_lamps" for x in p.problems) and R.lamps_clear(ws, p):
        names |= W.changes(ws, room=p.room, detail=MW.detail(scene))
    _store(scene, ws, names)
    return entry["id"]


def set_supports(scene, runway: str, to: str) -> None:
    """Task 0831b: a light crane or single track hung from the roof ("HALL") or on its own frame ("COLUMNS")."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if e.get("kind") not in ("LIGHT", "MONORAIL") or to not in ("HALL", "COLUMNS"):
        raise MW.WorkshopError("Only a light crane or a single track hangs from the roof or stands on its own frame.")
    new = SMALL.on_supports(ws, e, to)
    ws.cranes = [new if x is e else x for x in ws.cranes]
    _store(scene, ws)


def fill_room(scene, runway: str) -> None:
    """Task 0831b: a hung crane takes its place and its sizes from its room again."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if not SMALL.hung(e):
        raise MW.WorkshopError("Only a crane that hangs from the roof fits itself in its room.")
    for k in ("x", "y"):
        e.pop(k, None)
    for k in SMALL.ROOM_SIZES:
        e["cranes"][0].pop(k, None)
    _store(scene, ws)


_PLACE = ("room", "wall", "at", "x", "y", "turn", "flip")


def set_place(scene, runway: str, **place) -> None:
    """Where a jib or gantry crane stands. ``x``, ``y``, ``turn`` or ``at`` alone change that; a place with a ``wall`` (as
    ``workshop_stands.on_wall`` gives it) takes the old one's place."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if not STANDS.is_stand(e):
        raise MW.WorkshopError("This crane stands where its room lets it: pick another room, or remove it.")
    bad = [k for k in place if k not in (_PLACE + ("along",) if SMALL.hung(e) else _PLACE)]
    if bad:
        raise MW.WorkshopError(f"A crane's place has no setting \"{bad[0]}\".")
    if "wall" in place:
        for k in _PLACE:
            e.pop(k, None)
    e.update(place)
    if e.get("along") == "":
        del e["along"]
    _store(scene, ws)


def add_second(scene, runway: str, **choices) -> str:
    """A second crane on a runway (it parks at the far end). Returns its id ("k1.2")."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    if STANDS.is_stand(e):
        raise MW.WorkshopError("Only an overhead crane shares its runway with a second one: add another crane instead.")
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
    e["cranes"][index].update(_own(choices, e.get("kind", "BRIDGE")))
    _store(scene, ws)


_RUNWAY = ("on", "bay", "rail_z", "room")


def set_runway(scene, runway: str, **settings) -> None:
    """The runway's choices: ``on`` ("auto" / "columns" / "walls"), ``bay`` (0 = by itself), ``rail_z`` (None = as
    high as fits), ``room``."""
    ws = MW.copy(scene)
    e = _entry(ws, runway)
    for k, v in settings.items():
        if k == "room" and SMALL.hung(e):                # task 0831b: it fits itself in the other room
            for gone in ("x", "y"):
                e.pop(gone, None)
        elif k not in _RUNWAY or (STANDS.is_stand(e) and k != "rail_z"):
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
    from . import panel_cache, tree
    panel_cache.drop()
    _store(scene, ws)
    tree.count_models(scene)                                 # task 0746


# ------------------------------------------------------------------------------------- task 0623c: view, pick, lead

PICK = "crane"                      # ``maker.pick`` = "crane k1" for a picked crane
PLACE_ABOVE = 0.5                   # m: the hook's seat over the machine's top at the end of Lift and move
DOOR_IN = 1.0                       # m: the pick point inside the door (past the wall's inner face)
DOORS = ("door", "double", "roller", "sectional", "gate")
_PLACED: dict = {"text": None, "placed": ()}


def placed(scene) -> tuple:
    """``workshop_runway.plan`` of the stored settings, kept per settings text (the view asks it at every draw)."""
    st = MW.state(scene)
    text = st.workshop
    if _PLACED["text"] != text:
        ws = MW.get(scene)
        try:
            out = tuple(R.plan(ws)) if ws is not None else ()
        except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError, RecursionError):
            out = ()
        _PLACED.update(text=text, placed=out)
    return _PLACED["placed"]


def _inside(pt, poly) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def _hook_xy(scene, root):
    try:
        h = WC.hook_point(scene, root)
        return (h.x, h.y)
    except (ReferenceError, AttributeError, TypeError, ValueError):
        return None


def at_point(scene, p) -> str:
    """The id of the crane whose runway area holds the floor point ``p`` (x, y): of two on one runway, the one whose
    hook is nearer. "" = none. Task 0626b: a jib or gantry crane goes first, taken hold of where it stands (``grips``)."""
    have = roots(scene)
    hits = [q for q in placed(scene) if q.made and q.crane.kind in STANDS.KINDS
            and any(_inside(p, g) for g in grips(scene, q, have.get(q.id)))]
    hits = hits or [q for q in placed(scene) if q.id and q.area and q.crane.kind == "BRIDGE" and _inside(p, q.area)]
    if len(hits) < 2:
        return hits[0].id if hits else ""

    def far(q):
        r = have.get(q.id)
        h = _hook_xy(scene, r) if r is not None else None
        return (h[0] - p[0]) ** 2 + (h[1] - p[1]) ** 2 if h is not None else 1e18
    return min(hits, key=far).id


def grips(scene, q, root) -> list:
    """Task 0626b: where on the floor a jib or gantry crane is taken hold of: its pillar or brackets (0.25 m round them),
    its rails, and what is under its arm or girders as they stand now. Outlines (x, y)."""
    c = q.crane
    b, side = ((joints.get_value(j) if j is not None else 0.0 for j in
                (WC.joint(scene, root, k) for k in ("bridge", "side"))) if root is not None else (0.0, 0.0))
    if c.kind in SMALL.KINDS:
        return _small_grips(q, b, side)
    out = []
    for z in STANDS._spaces(c):
        if z.name == "foot" or z.name.startswith("track") or z.name == "runway":
            xs, ys = [x for x, _y in z.outline], [y for _x, y in z.outline]
            g = 0.25 if z.name == "foot" else 0.1
            out.append(crane_lift._corners(min(xs) - g, min(ys) - g, max(xs) + g, max(ys) + g))
    out += [pts for pts, _z0, _z1 in crane_lift._Way(c, None).at(b, 0.0)[:1]]
    return [STANDS._world(q.matrix, o) for o in out]


def _small_grips(q, b: float, side: float) -> list:
    """``grips`` of a small crane (task 0831b): its tracks, its posts, and its bridge or frame where it stands now."""
    out = []
    for z in STANDS._spaces(q.crane):
        if not z.moving and not (z.name == "tracks" and q.crane.kind == "LIGHT"):       # (a frame's tracks: all its floor)
            xs, ys = [x for x, _y in z.outline], [y for _x, y in z.outline]
            out.append(crane_lift._corners(min(xs) - 0.1, min(ys) - 0.1, max(xs) + 0.1, max(ys) + 0.1))
    way = crane_lift._Way(C.fitted(q.crane), None)
    out += [[(x, y + side) for x, y in pts] for (what, *_), (pts, _a, _z) in zip(way.boxes, way.at(b, 0.0))
            if what == "bridge"]
    return [STANDS._world(q.matrix, o) for o in out]


def picked(scene) -> tuple:
    """(crane id, its ``Placed`` or None) of ``maker.pick`` when a crane is picked; ("", None) otherwise."""
    kind, _, ident = MW.state(scene).pick.partition(" ")
    if kind != PICK or not ident:
        return "", None
    return ident, next((q for q in placed(scene) if q.id == ident), None)


def _machine_box(scene):
    """(low, high) world corners of the machine's parts (``maker_workshop.machine_roots`` and what hangs below them), or
    None when the project holds no machine. Task 0834b: hidden and left-out parts only count when nothing is shown, and
    with a film built the parts are taken in the CAD pose, not at the frame shown."""
    import numpy as np
    from . import animation, build, logic, machine_floor, tree_maps
    rs = MW.machine_roots(scene)
    if not rs:
        return None
    film, places = animation.has_keys(scene), {}
    shown, hidden = [], []
    maps = tree_maps.Maps()
    for r in rs:
        for ob in [r] + maps.children_recursive(r):
            if ob.type == "MESH" and ob.data is not None and len(ob.data.vertices):
                (shown if ob.visible_get() and not ob.get(build.PROP_EXCLUDED) else hidden).append(ob)
    obs = shown or hidden
    if not obs:
        return None
    boxes: dict = {}                                     # (a mesh many parts share: its box once)
    mats, mid, half = [], [], []
    for ob in obs:
        key = None if len(ob.modifiers) else ob.data.name_full
        box = boxes.get(key) if key else None
        if box is None:
            c = np.array(ob.bound_box, float)
            box = ((c.min(axis=0) + c.max(axis=0)) / 2.0, (c.max(axis=0) - c.min(axis=0)) / 2.0)
            if key:
                boxes[key] = box
        m = machine_floor._cad_place(ob, places) if film else logic.world(ob)
        mats.append([v for row in m for v in row])
        mid.append(box[0])
        half.append(box[1])
    m = np.array(mats, float).reshape(-1, 4, 4)
    at = np.einsum("nij,nj->ni", m[:, :3, :3], np.array(mid)) + m[:, :3, 3]
    out = np.einsum("nij,nj->ni", np.abs(m[:, :3, :3]), np.array(half))
    return (at - out).min(axis=0), (at + out).max(axis=0)


def _largest_door(ws, rid: str):
    """(width, the floor point DOOR_IN inside the room's largest door) or None when the room has no door."""
    info = next((i for i in W.layout(ws) if i.room.id == rid), None)
    if info is None:
        return None
    walls = set(info.walls)
    best, topo = None, None
    for o in ws.openings:
        if getattr(o, "kind", "") not in DOORS or getattr(o, "wall", None) not in walls:
            continue
        try:
            topo = topo or W._Topo(ws)
            spec = W.opening_spec(ws, o.id, topo, o)
        except W.WorkshopError:
            continue
        (cx, cy), (dx, dy) = spec["centre"], spec["along"]
        nx, ny = -dy, dx
        d = spec["thickness"] / 2.0 + DOOR_IN
        p = next(((cx + s * nx * d, cy + s * ny * d) for s in (1.0, -1.0)
                  if _inside((cx + s * nx * d, cy + s * ny * d), info.outline)), None)
        if p is None:
            continue
        key = (float(spec["width"]) * float(spec["height"]), float(spec["width"]))
        if best is None or key > best[0]:
            best = (key, p)
    return None if best is None else (best[0][1], best[1])


def lift_points(scene, cid: str) -> tuple:
    """(pick, place, words) of *Lift and move* for the crane ``cid``: the pick on the floor just inside its room's
    largest door (no door: the runway's near end, under the crane), the place PLACE_ABOVE over the machine's middle at
    its top (no machine: the middle of the bridge's area, on the floor). Task 0834b: when the hook does not get there, the
    place it does get to, never inside the machine. ``words`` says what was taken, and how far it stops short and why."""
    pick, place, words, short = _lift_points(scene, cid)
    return pick, place, f"{words}. {short}" if short else words


def _lift_points(scene, cid: str) -> tuple:
    """(pick, place, "from … to …", the sentence when the hook does not end as it should or "")."""
    p = next((q for q in placed(scene) if q.id == cid), None)
    if p is None or not p.made:
        raise MW.WorkshopError(f"There is no crane \"{cid}\" standing in this workshop.")
    ws = MW.get(scene)
    door = _largest_door(ws, p.room) if ws is not None else None
    floor = W.room_level(ws, p.room) if ws is not None else 0.0      # task 0630b: its building's floor
    if door is not None:
        pick = Vector((door[1][0], door[1][1], floor))
        said = ["from the largest door"]
    else:
        a = p.area
        pick = Vector(((a[0][0] + a[3][0]) / 2.0, (a[0][1] + a[3][1]) / 2.0, floor))
        said = ["from the runway's near end (the room has no door)"]
    if p.crane.kind != "BRIDGE":                         # task 0626b: its own reach decides where it can begin
        floor = p.matrix[2][3]
        pick, said, idle = _stand_points(p, None if door is None else pick)
    box = _machine_box(scene)
    if box is not None:
        lo, hi = box
        place = Vector(((lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, float(hi[2]) + PLACE_ABOVE))
    else:
        a = p.area
        if p.crane.kind != "BRIDGE":
            said.append("to the other end of its way (no machine in the project)")
            return pick, idle, " ".join(said), ""
        place = Vector((sum(x for x, _ in a) / 4.0, sum(y for _, y in a) / 4.0, floor))
        said.append("to the middle of the hall (no machine in the project)")
        return pick, place, " ".join(said), ""
    root = roots(scene).get(cid)
    m = root.matrix_basis.copy() if root is not None else Matrix(p.matrix)      # (a crane's root has no parent)
    crane = WC.crane_of(root) if root is not None else C.fitted(p.crane)
    side = WC.joint(scene, root, "side") if root is not None else None
    if side is not None:                                 # (task 0831b: a gantry on castors, where it was rolled to)
        m = m @ Matrix.Translation((0.0, joints.get_value(side), 0.0))
    inv = m.inverted()
    corners = [inv @ Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    frame = [[f(v[i] for v in corners) for i in range(3)] for f in (min, max)]
    got = crane_lift.ends(crane, inv @ pick, inv @ place, frame)
    if got is None:
        raise MW.WorkshopError("The machine is higher than the crane's hook and leaves it no place beside it: a higher "
                               "hall, or the machine elsewhere.")
    if got.moved:
        pick = m @ Vector(C.hook_point(crane, *got.start))
        said = ["from beside the machine" if got.kind == "low" else "from near the machine"]
    end = m @ Vector(C.hook_point(crane, *got.end))
    off = (end.xy - place.xy).length
    if (end - place).length > 1e-5:
        place = end
    far = units.show(off, "distance")
    if got.kind == "over":
        said.append("to over the machine")
        short = []
        if off > 0.1:
            short.append(f"It stops {far} short of the machine's middle: " + (
                "the crane's bridge would touch the machine." if got.bridge else "the hook reaches no further."))
        if got.above < PLACE_ABOVE - 0.01:
            short.append(f"It stays {units.show(got.above, 'distance')} over the machine's top: "
                         + ("the hook goes no higher." if not got.bridge else "as high as the hook goes."))
        return pick, place, " ".join(said), " ".join(short)
    said.append("towards the machine")
    if got.kind == "outside":
        return pick, place, " ".join(said), (f"It stops {far} short of the machine's middle: the machine stands outside "
                                             "the crane's reach.")
    why = ("the crane's bridge would touch it" if got.bridge else
           f"its highest point is {units.show(got.under, 'distance')} below the machine's top" if got.under > 0.005 else
           f"it is {units.show(got.low, 'distance')} too low to pass above it" if got.low > crane_lift.GAP else
           f"it would pass less than {units.show(crane_lift.GAP, 'distance')} above it")
    return pick, place, " ".join(said), f"It stops beside the machine, {far} short of its middle: {why}."


def _stand_points(p, door) -> tuple:
    """(where a jib's or gantry's hook starts, [words], where it ends without a machine): at the room's largest door when
    it comes within 0.5 m of it, else at one end of its way – the end nearer the door."""
    c, m = C.fitted(p.crane), Matrix(p.matrix)
    lim = C.sizes(c).limits
    (b0, b1), (_t0, t1), (_h0, h1) = (lim[k] for k in ("bridge", "trolley", "hoist"))
    if c.kind in ("JIB_PILLAR", "JIB_WALL") and b1 - b0 > math.pi:   # (half a turn is enough to show it)
        b0, b1 = -math.pi / 2.0, math.pi / 2.0
        b0, b1 = max(b0, lim["bridge"][0]), min(b1, lim["bridge"][1])
    t = t1 if c.kind.startswith("JIB") else 0.0
    ends = [m @ Vector(C.hook_point(c, b, t, h1)) for b in (b0, b1)]
    if c.kind == "MONORAIL":                             # (its trolley runs from end to end)
        ends = [m @ Vector(C.hook_point(c, 0.0, t, h1)) for t in (_t0, t1)]
    if door is not None:
        at = m @ Vector(C.hook_point(c, *C.joint_values(c, m.inverted() @ door)))
        ends.sort(key=lambda v: (v.xy - door.xy).length)
        if (at.xy - door.xy).length <= 0.5:
            return at, ["from the largest door"], ends[-1]
        return ends[0], ["from the end of its way nearer the largest door"], ends[-1]
    return ends[0], ["from one end of its way"], ends[-1]


# ------------------------------------------------------------------- task 0748: one motion a crane, Play, two cranes

LIFT_NAME = re.compile(rf"^{WC.LIFT_AND_MOVE}( \d+| – .*)?$")   # the names the button gives (older ones: "… 2")
LIFT = "fr_lift_made"               # on a lead motion the button made: JSON {"print": what it was like, "for": the rows'
#                                     values it was made for, "at": where the machines stood, "says": the sentence when
#                                     the hook does not get there, "stale": the hall is another one since}


def _rows(rows) -> tuple:
    return tuple((r.joint, float(r.v0), float(r.v1), float(r.start), float(r.end), str(r.easing), int(r.stage))
                 for r in rows)


def _joint_keys(scene, root) -> dict:
    """{the joint's name: "bridge" / "trolley" / "hoist"} of a crane (a single track has no bridge); {} when one is
    missing."""
    out = {}
    for key in ("trolley", "hoist") if WC.crane_of(root).kind == "MONORAIL" else ("bridge", "trolley", "hoist"):
        j = WC.joint(scene, root, key)
        if j is None:
            return {}
        out[j.name] = key
    return out


def _print(lm, keys: dict) -> str:
    """Everything of a lead motion the user can change, as a short text (a joint by what it does: it may be renamed)."""
    data = (lm.name, round(float(lm.seconds), 3), lm.description,
            [(x.name, round(float(x.at), 3)) for x in lm.stops],
            [(r.kind, keys.get(r.joint, r.joint), round(float(r.v0), 4), round(float(r.v1), 4), round(float(r.start), 3),
              round(float(r.end), 3), r.easing, int(r.stage)) for r in lm.rows])
    return hashlib.sha1(json.dumps(data).encode()).hexdigest()[:16]


def _record(lm) -> dict:
    try:
        d = json.loads(lm.get(LIFT) or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _values(rows) -> list:
    return [round(float(v), 4) for r in rows for v in (r.v0, r.v1)]


def _same_values(a, b) -> bool:
    return isinstance(a, list) and len(a) == len(b) and all(
        isinstance(x, (int, float)) and abs(x - y) <= 1e-3 for x, y in zip(a, b))


def _stand(scene) -> list:
    """Where the machines stand: cheap enough for a redraw."""
    return [[r.name] + [round(float(v), 4) for row in r.matrix_basis for v in row] for r in MW.machine_roots(scene)]


def _write(scene, lm, keys: dict, rows, says: str, mine: bool = True, made_for=None, stale: bool = False) -> None:
    text = json.dumps({"print": _print(lm, keys) if mine else "", "for": _values(rows) if made_for is None else made_for,
                       "at": _stand(scene), "says": says, "stale": stale})
    if lm.get(LIFT) != text:
        lm[LIFT] = text


def _as_made(lm, rows, keys: dict | None = None) -> bool:
    """Whether ``lm`` is still as the button made it: like its record says, or (one from before task 0834b) just what
    the button would make now."""
    rec = _record(lm)
    if rec and keys is not None:
        return bool(rec.get("print")) and rec["print"] == _print(lm, keys)
    if (not LIFT_NAME.match(lm.name) or abs(lm.seconds - 12.0) > 1e-4 or lm.description != WC.LIFT_WORDS
            or len(lm.stops) or len(lm.rows) != len(rows)):
        return False
    for r, want in zip(lm.rows, _rows(rows)):
        have = (r.joint, r.v0, r.v1, r.start, r.end, r.easing, r.stage)
        if (have[0], have[5], have[6]) != (want[0], want[5], want[6]) or r.kind == "LEAD":
            return False
        if any(abs(have[k] - want[k]) > 1e-4 for k in (1, 2, 3, 4)):
            return False
    return True


def motions_of(scene, cid: str) -> list:
    """The *Lift and move* motions of the crane ``cid``, found from their joints: every row drives one of this crane's
    three joints, and the name is (still) the button's."""
    root = roots(scene).get(cid)
    if root is None:
        return []
    names = _joint_keys(scene, root) if len(scene.fresing.lead_motions) else {}
    return [lm for lm in scene.fresing.lead_motions
            if lm.name.startswith(WC.LIFT_AND_MOVE) and not lm.made_by and len(lm.rows)
            and all(r.joint in names for r in lm.rows)]


def motion_of(scene, cid: str):
    """(index, lead motion) the page's Play row drives: the newest of ``motions_of``; (-1, None) without one."""
    got = motions_of(scene, cid)
    if not got:
        return -1, None
    lm = got[-1]
    return next(i for i, x in enumerate(scene.fresing.lead_motions) if x == lm), lm


def _span(scene, root) -> tuple:
    """(where the bridge's middle stands at value 0, the runway's direction, half a bridge's room along it) in the
    world."""
    c = WC.crane_of(root)
    s = C.sizes(c)
    m = root.matrix_world
    return (m @ Vector((s.park, 0.0, 0.0)), (m.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized(),
            s.ec_len / 2.0 + 0.6 * s.buffer_d)


_CRASH: dict = {"key": None, "line": ""}


def _pose(scene, root) -> tuple:
    out = []
    for k in ("bridge", "trolley", "hoist"):
        j = WC.joint(scene, root, k)
        out.append(float(joints.get_value(j)) if j is not None else 0.0)
    return tuple(out)


def _crash_other(scene, cid: str, lm, root) -> str:
    """Task 0626b: the first crane this *Lift and move* runs into, of those with a place of their own (or, when this is
    one, of all) – as they stand now. Worked out once per motion, place and pose."""
    mine = {q.id: q for q in placed(scene) if q.made}
    me = mine.get(cid)
    have = roots(scene)
    if me is None:
        return ""
    others = [q for k, q in mine.items() if k != cid and k in have and q.runway != me.runway
              and (me.crane.kind != "BRIDGE" or q.crane.kind != "BRIDGE")]
    if not others:
        return ""
    key = (MW.state(scene).workshop, cid, _rows(lm.rows), tuple((q.id, _pose(scene, have[q.id])) for q in others))
    if _CRASH["key"] == key:
        return _CRASH["line"]
    names = {k: n for n, k in _joint_keys(scene, root).items()}
    now = _pose(scene, root)
    stands = [(q, [(STANDS._world(q.matrix, o), a + q.matrix[2][3], b + q.matrix[2][3])
                   for o, a, b in crane_lift.posed(q.crane, *_pose(scene, have[q.id]))]) for q in others]
    line, before = "", None
    for i in range(41):
        v = lead_motions.values_at(lm, i * 2.5)
        at = tuple(float(v.get(names.get(k), x)) for k, x in zip(("bridge", "trolley", "hoist"), now))
        if at == before:
            continue
        before = at
        boxes = [(STANDS._world(me.matrix, o), a + me.matrix[2][3], b + me.matrix[2][3])
                 for o, a, b in crane_lift.posed(me.crane, *at)]
        hit = next((q for q, theirs in stands if any(STANDS._meets(x, y) for x in boxes for y in theirs)), None)
        if hit is not None:
            line = (f"Played now, it runs into \"{WC.crane_of(have[hit.id]).name}\" as that crane stands: move that one "
                    f"out of the way first.")
            break
    _CRASH.update(key=key, line=line)
    return line


def crash_line(scene, cid: str) -> str:
    """One sentence when the crane's *Lift and move* drives its bridge into the other crane of its runway, as that one
    stands now (two cranes share a runway and the motion moves only its own), or – task 0626b – into a jib or gantry
    crane, or a jib or gantry crane into any other; "" otherwise."""
    _i, lm = motion_of(scene, cid)
    root = roots(scene).get(cid)
    if lm is None or root is None:
        return ""
    line = _crash_other(scene, cid, lm, root)
    if line:
        return line
    runway = cid.split(".")[0]
    others = [(k, r) for k, r in roots(scene).items() if k != cid and k.split(".")[0] == runway]
    if not others:
        return ""
    bridge = WC.joint(scene, root, "bridge")
    ends = [v for r in lm.rows if bridge is not None and r.joint == bridge.name for v in (r.v0, r.v1)]
    if not ends:
        return ""
    zero, along, half = _span(scene, root)
    lo, hi = min(ends), max(ends)
    for _k, other in others:
        j = WC.joint(scene, other, "bridge")
        if j is None:
            continue
        z2, a2, half2 = _span(scene, other)
        at = (z2 + a2 * joints.get_value(j) - zero).dot(along)
        if lo - (half + half2) + 1e-3 < at < hi + (half + half2) - 1e-3:
            name = WC.crane_of(other).name
            return f"Played now, it runs into \"{name}\": set that crane's Bridge joint back to 0 first."
    return ""


def lift_and_move(scene, cid: str = ""):
    """0617's *Lift and move* on the workshop crane ``cid`` (or the picked one, or the only one): the hook goes up from
    just inside the room's largest door, travels at its highest and comes down over the machine. One motion a crane
    (task 0748): pressed again it is made again, unless the user changed it – then it is kept and a new one made.
    Returns (the lead motion, words)."""
    if not cid:
        cid = picked(scene)[0]
    if not cid:
        ids = [q.id for q in placed(scene) if q.id and q.made]
        if len(ids) != 1:
            raise MW.WorkshopError("Pick a crane first (click it in the view)." if ids
                                   else "This workshop has no crane yet – Add crane first.")
        cid = ids[0]
    root = roots(scene).get(cid)
    if root is None:
        raise MW.WorkshopError(f"The crane \"{cid}\" is not made yet – see the problems under the crane.")
    pick, place, words, short = _lift_points(scene, cid)
    bpy.context.view_layer.update()
    rows = WC.lift_rows(scene, root, pick, place, clear=0.0)
    keys = _joint_keys(scene, root)
    name = f"{WC.LIFT_AND_MOVE} – {WC.crane_of(root).name}"
    there = motions_of(scene, cid)
    ours = [x for x in there if _as_made(x, rows, keys)]
    if ours:
        lm = ours[-1]
        lead_motions.set_position(lm, 0.0)               # (its old rows, back to the start)
        if lm.name != name:
            lm.name = lead_motions.unique_name(scene, name, skip=lm)
        lead_motions.set_rows(lm, rows)
        lm.seconds, lm.description = 12.0, WC.LIFT_WORDS
        scene.fresing.lead_index = next(i for i, x in enumerate(scene.fresing.lead_motions) if x == lm)
        lead_motions.settle_windows()
        words += "; made again"
    else:
        kept = there[-1].name if there else ""
        lm = lead_motions.add(scene, name, rows, seconds=12.0, description=WC.LIFT_WORDS)
        if kept:
            words += f"; \"{kept}\" is not as Lift and move made it, so it is kept"
    lm.position = 0.0
    _write(scene, lm, keys, rows, short)
    return lm, f"{words}. {short}" if short else words


# ------------------------------------------------------------------------- task 0834b: the motion follows the hall

def _riding(scene, have: dict) -> set:
    """The names of the cranes' *Lift and move* motions whose crane stands where their slider says."""
    out = set()
    for cid in have if len(scene.fresing.lead_motions) else ():
        for lm in motions_of(scene, cid):
            if lead_motions.stands(scene, lm):
                out.add(lm.name)
    return out


def _take_film_off(scene, lm, keys: dict) -> None:
    """A built animation that plays this motion (or moves this crane) would go on playing the old one."""
    from . import animation, machine_floor
    if not animation.has_keys(scene):
        return
    a = scene.fresing.animations.get(scene.fresing.anim_baked)
    if a is None or any(b.lead == lm.name or b.joint in keys for b in a.blocks):
        animation.clear_keys(scene)
        scene.fresing.last_message = machine_floor.FILM_OFF


def follow(scene, rode=None, changed: bool = False) -> int:
    """The hall, a crane or the machine changed: each *Lift and move* that is still as the app made it is made again in
    place (its slider stays where it is, the crane with it when it stood there); one the user changed stays, marked
    ``stale`` while the app would make another one now than it did then. ``rode``: ``_riding`` before the change;
    ``changed``: a crane changed (for a motion without a record). Returns how many were made again."""
    if HOLD[0] or not len(scene.fresing.lead_motions):
        return 0
    MW.empty_bin()                                       # (task 0860b: what this change took away, before a scene update)
    n = 0
    for cid, root in roots(scene).items():
        try:
            there = motions_of(scene, cid)
            if there:
                n += _follow_one(scene, cid, root, there, _riding(scene, {cid: root}) if rode is None else rode, changed)
        except W.WorkshopError:                          # the crane cannot stand now, or the hook has no place beside
            for lm in motions_of(scene, cid):            # the machine: the motion stays as it was
                rec = _record(lm)
                if rec and not rec.get("stale"):
                    lm[LIFT] = json.dumps({**rec, "stale": True})
        except Exception as exc:  # noqa: BLE001 – a change of the hall never stops for it
            print("Fresing Render: Lift and move:", exc)
    return n


def _follow_one(scene, cid: str, root, there: list, rode: set, changed: bool) -> int:
    if any(abs(a - b) > 1e-6 for ra, rb in zip(root.matrix_world, root.matrix_basis) for a, b in zip(ra, rb)):
        bpy.context.view_layer.update()                  # (``sync`` has just moved the crane)
    pick, place, _words, short = _lift_points(scene, cid)
    rows = WC.lift_rows(scene, root, pick, place, clear=0.0)
    keys, now, n = _joint_keys(scene, root), _values(rows), 0
    for lm in there:
        if _as_made(lm, rows, keys):
            if not _same_values(_values(lm.rows), now):
                _take_film_off(scene, lm, keys)
                lead_motions.set_rows(lm, rows)
                if lm.name in rode:
                    lead_motions.apply(scene, lm)
                n += 1
            _write(scene, lm, keys, rows, short)
            continue
        rec = _record(lm)
        made_for = rec.get("for") if rec else ([] if changed else now)
        _write(scene, lm, keys, rows, "", False, made_for, not _same_values(made_for, now))
    return n


def machine_changed(scene) -> None:
    """The machine was moved or updated (``place._after``, a model update)."""
    if len(scene.fresing.lead_motions) and roots(scene):
        follow(scene)


def stale(scene, lm) -> bool:
    """This *Lift and move* was made for a hall, a crane or a machine that is not like that any more. Cheap: the page
    and the Lead motions menu ask at every redraw."""
    rec = _record(lm) if LIFT in lm else {}
    return bool(rec) and (bool(rec.get("stale")) or rec.get("at") != _stand(scene))


def stale_words(scene, lm) -> str:
    """The page's sentence about a ``stale`` motion."""
    why = ("The app could not make it again by itself" if _record(lm).get("print") else "You changed it, so it stays")
    return f"\"{lm.name}\" was made for the hall as it was. {why}: press Make again."


def says(lm) -> str:
    """The sentence when the hook of this motion does not get over the machine as it should, else ""."""
    v = _record(lm).get("says") if lm is not None else ""
    return v if isinstance(v, str) else ""


def _note(scene, lm) -> str:
    return "made for the hall as it was" if stale(scene, lm) else ""


# ------------------------------------------------------------------- task 0623d: the example of the tour and PC check

def set_up_test(scene, folder: str) -> dict:
    """The tour stop's and the PC check's crane: in the made-up hall round the test mill
    (``maker_workshop.set_up_test``, made when it is not there yet) *Add crane* by the hall's size and *Lift and
    move* from the roller door to over the mill. Returns {"crane", "lead_motion", "added" (s)}."""
    from . import ops_maker_cranes
    ws = MW.get(scene)
    if ws is None:
        MW.set_up_test(scene, folder)
        ws = MW.get(scene)
    t0 = time.perf_counter()
    cid = ops_maker_cranes.add_by_size(scene, ws.rooms[0].id)
    bpy.context.view_layer.update()
    added = time.perf_counter() - t0
    lm, _words = lift_and_move(scene, cid)
    return {"crane": cid, "lead_motion": lm, "added": added}


def test_camera(scene, name: str = "Workshop crane"):
    """A camera at eye height in the hall, a few metres off the machine: the bridge overhead, the hook over the mill."""
    from mathutils import Vector
    from . import cameras
    lo, hi = _machine_box(scene)
    mid = Vector(((lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, 0.0))
    eye = mid + Vector((-6.0, -5.4, 1.7))
    aim = mid + Vector((0.3, 0.0, 2.75))
    cam = cameras.add_camera(scene, "ISO", 19.0, name)
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    return cam


def show_test(scene, on: bool) -> None:
    """The workshop's cranes shown or hidden (the tour's other stops of the same hall show it without them)."""
    for r in roots(scene).values():
        _show(r, on)


def _need(ok: bool, why: str) -> None:
    if not ok:
        raise RuntimeError(why)


def check_test(scene) -> str:
    """What the tour stop and the PC check check of ``set_up_test``: one crane, by the hall's size, with the span and
    rail the runway's rules give; three joints with limits; Lift and move's four rows; at its start the hook at the
    roller door as low as it goes, at its end within 1 cm of PLACE_ABOVE over the machine's top. The slider is put
    back to where it was."""
    have = roots(scene)
    _need(len(have) == 1, f"{len(have)} cranes in the workshop, not 1")
    cid, root = next(iter(have.items()))
    p = next((q for q in placed(scene) if q.id == cid), None)
    _need(p is not None and p.made, "the crane does not stand in the hall")
    _need(not p.problems, "the crane has a problem: " + (p.problems[0].sentence(MW._show) if p.problems else ""))
    c = WC.crane_of(root)
    _need(abs(c.span - p.crane.span) < 1e-3 and abs(c.rail_z - p.crane.rail_z) < 1e-3,
          f"the crane's span {c.span:.2f} m and rail {c.rail_z:.2f} m are not the hall's {p.crane.span:.2f} m and "
          f"{p.crane.rail_z:.2f} m")
    _need(c.capacity_t == 10.0 and c.girders == 2,
          f"a hall {c.span:.1f} m wide takes a 10 t crane with two girders, not {c.capacity_t:g} t with {c.girders}")
    js = {k: WC.joint(scene, root, k) for k in ("bridge", "trolley", "hoist")}
    _need(all(j is not None and j.use_limits for j in js.values()), "a joint of the crane is missing or has no limits")
    names = {j.name for j in js.values()}
    lm = next((m for m in scene.fresing.lead_motions if m.rows and all(r.joint in names for r in m.rows)), None)
    _need(lm is not None and len(lm.rows) == 4, "there is no lead motion Lift and move with its four rows")
    pick, place, _words = lift_points(scene, cid)
    was = lm.position
    try:
        lm.position = 0.0
        bpy.context.view_layer.update()
        a = WC.hook_point(scene, root)
        lm.position = 100.0
        bpy.context.view_layer.update()
        b = WC.hook_point(scene, root)
    finally:
        lm.position = was
        bpy.context.view_layer.update()
    lim = C.sizes(c).limits["trolley"]
    reach = abs((root.matrix_world.inverted() @ pick).y)
    _need(abs(a.x - pick.x) < 0.01 and (abs(a.y - pick.y) < 0.01 or reach > max(abs(lim[0]), abs(lim[1])) - 1e-3),
          f"Lift and move starts at ({a.x:.2f}, {a.y:.2f}) m, not at the door ({pick.x:.2f}, {pick.y:.2f})")
    _need((b - place).length < 0.01, f"Lift and move ends {(b - place).length * 1000:.0f} mm from its place over the "
                                     "machine")
    return (f"a {c.capacity_t:g} t crane with {c.girders} girders, span {c.span:.2f} m, rail {c.rail_z:.2f} m; Lift "
            f"and move ends {(b.z - place.z + PLACE_ABOVE) * 100:.0f} cm over the machine")


# ------------------------------------------------------ task 0626b: the four kinds with a place of their own, shown at once

KIND_NAMES = {"JIB_PILLAR": "Pillar jib", "JIB_WALL": "Wall jib", "GANTRY": "Gantry", "SEMI_GANTRY": "Semi-gantry"}


def set_up_kinds(scene) -> dict:
    """The tour stop's and the PC check's hall of 36 x 20 m round the machine, with a pillar jib beside it, a wall jib, a
    semi-gantry along the back wall and a gantry – put down where the clicks of *Add crane* would – and each one's *Lift
    and move*. Returns {kind: (crane id, lead motion)}."""
    MW._feet_on_floor(scene)
    lo, hi = _machine_box(scene) or ((-1.0, -1.0, 0.0), (1.0, 1.0, 2.0))
    x0, y0 = (lo[0] + hi[0]) / 2.0 - 9.0, (lo[1] + hi[1]) / 2.0 - 6.0
    ws = W.Workshop(name="Crane hall")
    n = [ws.add_node(x0 + x, y0 + y) for x, y in ((0.0, 0.0), (36.0, 0.0), (36.0, 20.0), (0.0, 20.0))]
    for a, b in zip(n, n[1:] + n[:1]):
        ws.add_wall(a, b)
    ws.sync_rooms()
    ws.rooms[0].eaves = 8.0
    ws.rooms[0].lamps = "highbay"
    ws.add_opening(ws.walls[1].id, 7.0, "roller", width=4.0, height=4.0)
    MW.put(scene, ws)
    MW.build(scene)
    ws = MW.get(scene)
    ids = {}
    ids["JIB_PILLAR"] = add_stand(scene, "JIB_PILLAR", {"x": x0 + 12.1, "y": y0 + 6.0, "turn": 90.0}, ("reach", "height"),
                                  reach=5.0, height=4.0, capacity_t=2.0)      # (its hook, low, swings past the machine's
    #                                                                                far side; 2 t = a rope hoist)
    ids["JIB_WALL"] = add_stand(scene, "JIB_WALL", STANDS.on_wall(ws, x0 + 4.0, y0 + 0.4, 1.0), ("reach",), reach=3.0)
    place, own = STANDS.gantry_place((x0 + 18.0, y0 + 3.0), (x0 + 34.0, y0 + 3.0), (x0 + 18.0, y0 + 10.0))
    ids["GANTRY"] = add_stand(scene, "GANTRY", place, ("span", "length"), **own)
    back = STANDS.on_wall(ws, x0 + 18.0, y0 + 19.6, 1.0, columns=False)
    ids["SEMI_GANTRY"] = add_stand(scene, "SEMI_GANTRY", {"room": back["room"], "wall": back["wall"], "rail_z": None},
                                   ("span",), span=6.0)
    out = {}
    for kind, cid in ids.items():
        lm, _words = lift_and_move(scene, cid)
        out[kind] = (cid, lm.name)
    return {k: (cid, scene.fresing.lead_motions[name]) for k, (cid, name) in out.items()}


def kinds_camera(scene, name: str = "Workshop jibs and gantries"):
    """A camera under the roof in the hall's front left corner: the four cranes in one picture."""
    from mathutils import Vector
    from . import cameras
    x0, y0 = min(MW.get(scene).nodes.values())
    eye, aim = Vector((x0 + 0.9, y0 + 0.9, 7.0)), Vector((x0 + 14.5, y0 + 7.4, 1.4))
    cam = cameras.add_camera(scene, "ISO", 17.0, name)
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    return cam


def check_kinds(scene) -> str:
    """What the tour stop and the PC check check of ``set_up_kinds``: one crane of each kind that stands clear, its three
    joints, its *Lift and move* from one side to another with the hook high on the way, none running into another."""
    have = roots(scene)
    ps = {p.crane.kind: p for p in placed(scene) if p.made}
    _need(set(ps) == set(STANDS.JIBS_AND_GANTRIES) and len(have) == 4, f"{len(have)} cranes in the hall, not one of each kind")
    said = []
    for kind in STANDS.JIBS_AND_GANTRIES:
        p, name = ps[kind], KIND_NAMES[kind]
        root = have[p.id]
        _need(not p.problems, f"{name}: " + (p.problems[0].sentence(MW._show) if p.problems else ""))
        _need(all(WC.joint(scene, root, k) is not None for k in ("bridge", "trolley", "hoist")), f"{name}: a joint is missing")
        _i, lm = motion_of(scene, p.id)
        _need(lm is not None, f"{name}: there is no Lift and move")
        line = crash_line(scene, p.id)
        _need(not line, f"{name}: {line}")
        was, seen = lm.position, []
        try:
            for pos in (0.0, 50.0, 100.0):
                lm.position = pos
                bpy.context.view_layer.update()
                seen.append(WC.hook_point(scene, root).copy())
        finally:
            lm.position = was
            bpy.context.view_layer.update()
        way = (seen[2].xy - seen[0].xy).length
        _need(way > 1.5 and seen[1].z > seen[0].z + 1.0, f"{name}: its hook goes {way:.1f} m and "
                                                         f"{seen[1].z - seen[0].z:.1f} m up")
        said.append(f"{name.lower()} {way:.1f} m")
    return "4 cranes stand clear; their hooks go: " + ", ".join(said)


# --------------------------------------------------------------- task 0831b: the garage of the tour and the PC check

def set_up_garage(scene) -> dict:
    """The tour stop's and the PC check's garage: a small room round the machine, just high enough to lift it over, *Add
    crane* by its size – no overhead crane fits, so a light crane hangs under the roof – and its *Lift and move*. Returns
    {"crane", "lead_motion", "added" (s)}."""
    from . import ops_maker_cranes
    MW._feet_on_floor(scene)
    lo, hi = _machine_box(scene) or ((-1.0, -0.8, 0.0), (1.0, 0.8, 1.8))
    w, d = float(hi[0] - lo[0]) + 5.0, float(hi[1] - lo[1]) + 3.2
    x0, y0 = (lo[0] + hi[0]) / 2.0 - w / 2.0 - 0.6, (lo[1] + hi[1]) / 2.0 - d / 2.0
    ws = W.Workshop(name="Garage")
    n = [ws.add_node(x0 + x, y0 + y) for x, y in ((0.0, 0.0), (w, 0.0), (w, d), (0.0, d))]
    for a, b in zip(n, n[1:] + n[:1]):
        ws.add_wall(a, b)
    ws.sync_rooms()
    room = ws.rooms[0]
    room.name, room.roof, room.lamps, room.eaves = "Garage", "flat", "line", round(float(hi[2]) + 1.7, 1)
    ws.add_opening(ws.walls[1].id, d / 2.0, "roller", width=2.6, height=2.2)
    MW.put(scene, ws)
    MW.build(scene)
    t0 = time.perf_counter()
    cid = ops_maker_cranes.add_by_size(scene, room.id)
    bpy.context.view_layer.update()
    added = time.perf_counter() - t0
    lm, _words = lift_and_move(scene, cid)
    keys = _joint_keys(scene, roots(scene)[cid])
    row = next(r for r in lm.rows if keys.get(r.joint) == "bridge")
    row.v1 += 0.65                                  # beside the mill's column: over its middle the pendant would hang in it
    return {"crane": cid, "lead_motion": lm, "added": added}


def garage_camera(scene, name: str = "Garage crane"):
    """A camera at eye height in the garage's corner: the machine, the bridge under the roof and its hook."""
    from . import cameras
    p = next(q for q in placed(scene) if q.made)
    (x0, y0), (x1, y1) = (min(MW.get(scene).nodes.values()), max(MW.get(scene).nodes.values()))
    top = p.matrix[2][3] + p.crane.height
    eye, aim = Vector((x1 - 0.5, y0 + 0.5, 1.75)), Vector(((x0 + x1) / 2.0 - 0.5, (y0 + y1) / 2.0 + 0.3, top * 0.55))
    cam = cameras.add_camera(scene, "ISO", 15.0, name)
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    return cam


def check_garage(scene) -> str:
    """What the tour stop and the PC check check of ``set_up_garage``."""
    ps = [p for p in placed(scene) if p.made]
    _need(len(ps) == 1 and ps[0].crane.kind == "LIGHT" and ps[0].carried == "roof", "no light crane hangs in the garage")
    p, root = ps[0], roots(scene).get(ps[0].id)
    _need(root is not None, "the light crane has no model")
    _need(not p.problems, p.problems[0].sentence(MW._show) if p.problems else "")
    high = C.sizes(C.fitted(p.crane)).hook_high
    _need(high >= SMALL.HOOK_LEAST, f"its hook goes only {high:.2f} m high")
    _i, lm = motion_of(scene, p.id)
    _need(lm is not None and not says(lm), f"Lift and move: {says(lm) if lm is not None else 'there is none'}")
    was, seen = lm.position, []
    try:
        for pos in (0.0, 50.0, 100.0):
            lm.position = pos
            bpy.context.view_layer.update()
            seen.append(WC.hook_point(scene, root).copy())
    finally:
        lm.position = was
        bpy.context.view_layer.update()
    way = (seen[2].xy - seen[0].xy).length
    _need(way > 1.0 and seen[1].z > seen[0].z + 0.8, f"its hook goes {way:.1f} m and {seen[1].z - seen[0].z:.1f} m up")
    return f"a {p.crane.capacity_t:g} t light crane, span {p.crane.span:.2f} m, hook up to {high:.2f} m, goes {way:.1f} m"
