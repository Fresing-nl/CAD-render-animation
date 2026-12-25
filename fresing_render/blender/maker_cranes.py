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
"""

from __future__ import annotations

import json
import re
import time

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import workshop as W
from ..core import workshop_crane as C
from ..core import workshop_runway as R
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
        MW.AFTER.insert(0, sync)                         # (before the doors' joints, whose batch ends with the scene
        #                                                  update that takes the cranes' changes in too: task 0860b)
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
    hook is nearer. "" = none."""
    hits = [q for q in placed(scene) if q.id and q.area and _inside(p, q.area)]
    if len(hits) < 2:
        return hits[0].id if hits else ""
    have = roots(scene)

    def far(q):
        r = have.get(q.id)
        h = _hook_xy(scene, r) if r is not None else None
        return (h[0] - p[0]) ** 2 + (h[1] - p[1]) ** 2 if h is not None else 1e18
    return min(hits, key=far).id


def picked(scene) -> tuple:
    """(crane id, its ``Placed`` or None) of ``maker.pick`` when a crane is picked; ("", None) otherwise."""
    kind, _, ident = MW.state(scene).pick.partition(" ")
    if kind != PICK or not ident:
        return "", None
    return ident, next((q for q in placed(scene) if q.id == ident), None)


def _machine_box(scene):
    """(low, high) world corners of the machine's parts (``maker_workshop.machine_roots`` and what hangs below them),
    or None when the project holds no machine."""
    import numpy as np
    from . import logic, tree_maps
    rs = MW.machine_roots(scene)
    if not rs:
        return None
    lo = hi = None
    maps = tree_maps.Maps()
    for r in rs:
        for ob in [r] + maps.children_recursive(r):
            if ob.type != "MESH" or ob.data is None or not len(ob.data.vertices):
                continue
            m = np.array(logic.world(ob))
            v = np.array(ob.bound_box) @ m[:3, :3].T + m[:3, 3]
            lo = v.min(axis=0) if lo is None else np.minimum(lo, v.min(axis=0))
            hi = v.max(axis=0) if hi is None else np.maximum(hi, v.max(axis=0))
    return None if lo is None else (lo, hi)


def _largest_door(ws, rid: str):
    """(width, the floor point DOOR_IN inside the room's largest door) or None when the room has no door."""
    info = next((i for i in W.layout(ws) if i.room.id == rid), None)
    if info is None:
        return None
    walls = set(info.walls)
    best = None
    for o in ws.openings:
        if getattr(o, "kind", "") not in DOORS or getattr(o, "wall", None) not in walls:
            continue
        try:
            spec = W.opening_spec(ws, o.id)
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
    its top (no machine: the middle of the bridge's area, on the floor). ``words`` says what was taken."""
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
    box = _machine_box(scene)
    if box is not None:
        lo, hi = box
        place = Vector(((lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, float(hi[2]) + PLACE_ABOVE))
        said.append("to over the machine")
    else:
        a = p.area
        place = Vector((sum(x for x, _ in a) / 4.0, sum(y for _, y in a) / 4.0, floor))
        said.append("to the middle of the hall (no machine in the project)")
    return pick, place, " ".join(said)


# ------------------------------------------------------------------- task 0748: one motion a crane, Play, two cranes

LIFT_NAME = re.compile(rf"^{WC.LIFT_AND_MOVE}( \d+| – .*)?$")   # the names the button gives (older ones: "… 2")
_MADE: list = []                    # what this session's button made (``_print``): a motion still like that is ours


def _rows(rows) -> tuple:
    return tuple((r.joint, float(r.v0), float(r.v1), float(r.start), float(r.end), str(r.easing), int(r.stage))
                 for r in rows)


def _print(lm) -> tuple:
    """Everything of a lead motion the user can change."""
    return (lm.name, round(float(lm.seconds), 4), lm.description,
            tuple((x.name, round(float(x.at), 3)) for x in lm.stops),
            tuple((r.kind, r.joint, round(float(r.v0), 4), round(float(r.v1), 4), round(float(r.start), 3),
                   round(float(r.end), 3), r.easing, int(r.stage)) for r in lm.rows))


def _as_made(lm, rows) -> bool:
    """Whether ``lm`` is still as the button made it: made in this session and untouched, or (another session) just
    what the button would make now."""
    if _print(lm) in _MADE:
        return True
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
    names = set()
    for key in ("bridge", "trolley", "hoist"):
        j = WC.joint(scene, root, key)
        if j is None:
            return []
        names.add(j.name)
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


def crash_line(scene, cid: str) -> str:
    """One sentence when the crane's *Lift and move* drives its bridge into the other crane of its runway, as that one
    stands now (two cranes share a runway and the motion moves only its own); "" otherwise."""
    _i, lm = motion_of(scene, cid)
    root = roots(scene).get(cid)
    if lm is None or root is None:
        return ""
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
    pick, place, words = lift_points(scene, cid)
    bpy.context.view_layer.update()
    rows = WC.lift_rows(scene, root, pick, place, clear=0.0)
    name = f"{WC.LIFT_AND_MOVE} – {WC.crane_of(root).name}"
    there = motions_of(scene, cid)
    ours = [x for x in there if _as_made(x, rows)]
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
        lm = lead_motions.add(scene, name, rows, seconds=12.0, description=WC.LIFT_WORDS)
        if there:
            words += f"; \"{there[-1].name}\" is not as Lift and move made it, so it is kept"
    lm.position = 0.0
    _MADE.append(_print(lm))
    del _MADE[:-50]
    return lm, words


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
