"""What helps when a cable's route is clicked or changed by hand (task 0851e; the rows of study 0830c).

* ``meant_wheel`` – which wheel a click means: the side of a sheave, its hub or its pin mean the sheave's groove, the
  round hole of the frame a sheave sits in means that sheave (it was laid on the frame: "Chute … does not turn").
* ``other_side`` – a route that cannot be drawn: which ONE wheel, passed on its other side, would make it possible.
* ``end_note`` – a wire whose end sits on something its load does not move with: which part, which load.
* ``came_from`` / ``move_contact`` / ``as_sheave`` – "What it touches": back to its old place, up and down, a chute that
  is a sheave.

World metres unless said otherwise. The solver and the contacts are ``paths.py``'s."""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np

from . import build, drawn, flex, joints, paths, round_parts
from ..core import paths as P

DISC = 0.6              # a round part narrower than this share of its diameter's half on each side is a wheel seen from
#                         its side (a sheave), not a roller or a drum
PIN = 0.4               # a round part at most this share of a wheel's size, through its middle, is its pin
BORE = 0.5              # a wheel at least this share of the radius of a frame's round face sits in it
LIP = 0.0015            # m: a groove is at least this deep


# ---------------------------------------------------------------------------
# which wheel a click means
# ---------------------------------------------------------------------------

def _about(ob, budget=None):
    """(middle, axis, reach, half its width) of a part round all the way, world; None; or WAIT."""
    r = drawn._round_about(ob, budget)
    if r is None or r is round_parts.WAIT:
        return r
    c, d, reach = r
    box = np.array([tuple(k) for k in ob.bound_box], dtype=float)
    w = np.array(ob.matrix_world, dtype=float)
    e = round_parts.of(ob.data)
    if round_parts.similar(w) > 0.0 and e.half is not None:
        return c, d, reach, float(e.half) * round_parts.similar(w)
    t = (box @ w[:3, :3].T + w[:3, 3] - c) @ d
    return c, d, reach, 0.5 * float(t.max() - t.min())


def on_axis(ob, loc, budget=None):
    """The place clicked lies so near the axis of a part round all the way that it says no side (WAIT: not known)."""
    r = drawn._round_about(ob, budget)
    if r is None or r is round_parts.WAIT:
        return r
    return _radial(np.asarray(loc, dtype=float), r[0], r[1])[0] < 0.15 * r[2]


def _radial(p, c, d) -> tuple:
    """(distance from the axis, unit direction away from it, place along it)."""
    rel = np.asarray(p, dtype=float) - c
    t = float(rel @ d)
    flat = rel - d * t
    n = float(np.linalg.norm(flat))
    return n, (flat / n if n > 1e-9 else np.zeros(3)), t


def _grooves(zs, rs) -> list:
    """The grooves of an outline (places, radii): [(lo, hi, the floor's first and last place)] – lower than the wall on
    both sides."""
    if len(zs) < 3:
        return []
    top, low = float(rs.max()), float(rs[rs > 0.0].min()) if (rs > 0.0).any() else 0.0
    out, k = [], 0
    limit = top - max(LIP, 0.02 * top)
    deep = rs < limit
    while k < len(zs):
        if not deep[k]:
            k += 1
            continue
        a = k
        while k < len(zs) and deep[k]:
            k += 1
        if a > 0 and k < len(zs) and top > low:
            part = rs[a:k]
            floor = np.flatnonzero(part <= part.min() + 1e-4) + a
            out.append((float(zs[a]), float(zs[k - 1]), float(zs[floor[0]]), float(zs[floor[-1]])))
    return out


def coaxial_wheel(scene, ob, c, d, radius: float, least: float, along: float = 0.25):
    """The widest shown part round all the way on the axis (``c``, ``d``) through the place ``c``, of at least ``least``
    (m) – the sheave a pin or a frame's bore belongs to; ``along``: this many times its size beside ``c`` at most. None:
    there is none."""
    r = max(float(radius), 0.05) + 1.0
    best = None
    for o in paths._parts_near(scene, np.asarray(c) - r, np.asarray(c) + r):
        if o == ob or o.get(build.PROP_EXCLUDED) or drawn.is_drawn(o) or not round_parts.has_axis(o):
            continue
        try:
            if not o.visible_get():
                continue
        except (AttributeError, ReferenceError, RuntimeError):
            continue
        a = _about(o)
        if a is None:
            continue
        mid, axis, reach, half = a
        off, _u, t = _radial(mid, c, d)
        if reach < least or half > DISC * reach or abs(float(axis @ d)) < 0.9995 or off > max(0.002, 0.03 * reach):
            continue
        if abs(t) > half + along * reach:
            continue
        if best is None or reach > best[0]:
            best = reach, o
    return best[1] if best is not None else None


def meant_wheel(scene, ob, hit) -> tuple:
    """(part, the place on it) the click ``hit`` on ``ob`` means for a cable that runs over it: on a sheave's side, hub
    or flange the groove nearest the click, on that side of the wheel; on its pin, or on the round hole of the frame it
    sits in, the sheave itself. Anything else stays as clicked."""
    hit = np.asarray(hit, dtype=float)
    a = _about(ob)
    if a is None:                               # round over a part of the turn only: a chute – or a sheave's frame
        got = paths._axis_k(ob, hit)
        if got is None:
            return ob, hit
        e, k = got
        w = np.array(ob.matrix_world, dtype=float)
        o, d = w[:3, :3] @ e.axes[k, :3] + w[:3, 3], paths._unit(w[:3, :3] @ e.d[k])
        rho, _u, t = _radial(hit, o, d)
        other = coaxial_wheel(scene, ob, o + d * t, d, rho, BORE * rho, along=4.0)
        return (other, _on_rim(other, hit)) if other is not None else (ob, hit)
    c, d, reach, half = a
    if half > reach * PIN:                      # longer than it is wide: a pin through a sheave?
        t = _radial(hit, c, d)[2]
        for at in (t, 0.0):
            other = coaxial_wheel(scene, ob, c + d * at, d, reach, reach / PIN)
            if other is not None:
                return other, _on_rim(other, hit)
    return ob, _on_rim(ob, hit, a)


def _on_rim(ob, hit, about=None) -> np.ndarray:
    """Where on the wheel ``ob`` a click at ``hit`` lays the cable: in its groove nearest the click, on that side."""
    c, d, reach, half = about or _about(ob)
    rho, u, t = _radial(hit, c, d)
    if rho < 1e-6:                              # right on the axis: its top
        u = np.array((0.0, 0.0, 1.0)) if abs(d[2]) < 0.9 else np.array((1.0, 0.0, 0.0))
        u = paths._unit(u - d * float(u @ d))
    if half <= 0.0 or half > DISC * reach:
        return np.asarray(hit, dtype=float)
    verts, tris = flex._mesh_arrays(ob.data)
    w = np.array(ob.matrix_world, dtype=float)
    zs, rs = P._outline(P._edges_of(verts @ w[:3, :3].T + w[:3, 3], tris, c, d), -half, half, half / 32.0)
    if not len(zs):
        return np.asarray(hit, dtype=float)
    here = float(rs[int(np.argmin(np.abs(zs - t)))])
    grooves = _grooves(zs, rs)
    if not grooves and rho >= 0.97 * here and here > 0.8 * reach:
        return np.asarray(hit, dtype=float)     # a plain narrow wheel: where it was clicked
    at = 0.0
    if grooves:                                 # (a click on a groove's flank: the cable sinks to its floor)
        _lo, _hi, a, b = min(grooves, key=lambda g: max(g[0] - t, t - g[1], 0.0) + 1e-3 * abs(0.5 * (g[2] + g[3]) - t))
        at = min(max(t, a), b)
    return c + d * at + u * reach


# ---------------------------------------------------------------------------
# a route that cannot be drawn: the wheel that is passed on the wrong side
# ---------------------------------------------------------------------------

TRIES, TRY_TIME = 12, 3.0       # so many wheels at most, and no new try after so many seconds


def other_side(scene, start: dict, wheels: list, end, solve, cut_s=None, spans=()) -> dict | None:
    """The ONE wheel whose other side makes a refused route possible: {"index": its place in ``wheels`` (-1: the drum it
    starts on), "part", "name"}; None. ``solve(start, wheels)`` -> the route's length, or None when it is refused.
    ``spans``: where along the route each of ``wheels`` starts (the ones nearest before ``cut_s`` are tried first). Of
    those that work, the shortest route is the one meant."""
    order = [k for k, (ob, _h, _f) in enumerate(wheels) if ob is not None]
    if cut_s is not None and len(spans) == len(wheels):
        order.sort(key=lambda k: (spans[k] > cut_s, abs(cut_s - spans[k])))
    if start.get("round"):
        order.append(-1)
    t0, best = time.perf_counter(), None
    for k in order[:TRIES]:
        if time.perf_counter() - t0 > TRY_TIME:
            break
        if k < 0:
            length = solve(dict(start, flip=not start.get("flip", False)), wheels)
        else:
            ob, hit, flip = wheels[k]
            length = solve(start, wheels[:k] + [(ob, hit, not flip)] + wheels[k + 1:])
        if length is not None and (best is None or length < best[0] * (1.0 - 1e-6)):
            best = length, k
    if best is None:
        return None
    ob = start["part"] if best[1] < 0 else wheels[best[1]][0]
    return {"index": best[1], "part": ob.name, "name": paths._part_name(ob)}


# ---------------------------------------------------------------------------
# a wire whose end does not reach its load
# ---------------------------------------------------------------------------

LOAD_ROOM = 0.5         # m: a load hangs under the last wheel within its radius and this
UPRIGHT = 0.9           # of a joint's axis: it goes up and down
_NOTES: dict = {}       # (scene, cable) -> (what it was worked out from, the words)
_UNDER: dict = {}       # (scene, a joint's motion) -> (what its list hangs on, the parts it moves)
_CLOCK = [0]            # + 1 whenever Blender says that something moved, came, went or got another shape


def _on_update(_scene=None, depsgraph=None) -> None:
    """The load, its hook or a joint moved (task 0963): the notes are asked again – not after a click that only selects."""
    from . import handlers
    if depsgraph is None or depsgraph.id_type_updated("COLLECTION") or depsgraph.id_type_updated("MESH") or \
            (depsgraph.id_type_updated("OBJECT") and not handlers._only_selection(depsgraph)):
        _CLOCK[0] += 1


def _listen() -> None:
    """From the first note asked until ``forget`` (undo, load, the extension off)."""
    calls = bpy.app.handlers.depsgraph_update_post
    if _on_update not in calls:
        _CLOCK[0] += 1
        calls.append(_on_update)


def forget() -> None:
    _NOTES.clear()
    _UNDER.clear()
    calls = bpy.app.handlers.depsgraph_update_post
    while _on_update in calls:
        calls.remove(_on_update)


def _stamp(scene, item) -> tuple:
    """(``_CLOCK`` and the frame stand for every place the note asks: the load's, the wheels', the end's)"""
    return (_CLOCK[0], scene.frame_current_final, item.a_part, item.b_part, item.a_kind, item.b_kind, item.a_free_end, item.b_free_end, item.still, item.joint,
            tuple((c.carrier, c.side, c.kind, round(c.radius, 4)) for c in item.contacts),
            tuple(_joint_stamp(j) for j in scene.fresing.joints), len(scene.objects))


def _joint_stamp(j) -> tuple:
    """What ``_load_under`` asks of a joint: its kind, what it moves, and whether it goes up and down now (its axis, or one
    it hangs on, turned: task 0937)."""
    up = j.frame is not None and j.kind == "SLIDE" and abs(float(j.frame.matrix_world.col[2].normalized()[2])) >= UPRIGHT
    return (j.name, j.kind, j.follows, up, len(j.members), tuple(m.obj.name if m.obj else "" for m in j.members[:20]))


def end_note(scene, item) -> str:
    """'' or why the wire lifts nothing: its end sits on a part that stands still against its wheels, while a load hangs
    under its last wheel on a joint of its own that goes up and down (0830c row 5: the end was on the portal's post, the
    load went up and the winch paid out 0.00 m, all in green)."""
    if item.still or item.b_kind == "SEA" or item.a_kind == "GROUND" or not len(item.contacts):
        return ""
    _listen()
    key = (scene.name, item.name)
    stamp = _stamp(scene, item)
    got = _NOTES.get(key)
    if got is None or got[0] != stamp:
        if len(_NOTES) > 100:
            _NOTES.clear()
        got = _NOTES[key] = (stamp, _end_note(scene, item))
    return got[1]


def _end_note(scene, item) -> str:
    wheels = [c for c in item.contacts if c.kind == "SHEAVE" and c.carrier is not None]
    if not wheels:
        return ""
    own = joints.find(scene, item.joint) if item.joint else None
    ends = [(k, getattr(item, k + "_part"), w) for k, w in (("b", wheels[-1]), ("a", wheels[0]))
            if getattr(item, k + "_kind") == "FIXED" and not getattr(item, k + "_free_end")
            and getattr(item, k + "_part") is not None]
    if not ends:
        return ""
    held = {flex._movers(c.carrier) for c in wheels} | {flex._movers(ob) for _k, ob, _w in ends}
    if len(held) != 1:
        return ""                               # (something the wire runs over or ends on moves: it pulls that)
    for key, part, wheel in ends:
        load = _load_under(scene, wheel, float(wheel.radius), own, part)
        if load is not None:
            j, ob = load
            word = "End on" if key == "b" else "Start on"
            return (f"does not reach its load: it {'ends' if key == 'b' else 'starts'} on '{paths._part_name(part)}', "
                    f"which stands still, while '{paths._part_name(ob)}' goes up and down with joint '{j.name}'. "
                    f"Press the pipette at '{word}' and click '{paths._part_name(ob)}' where the wire holds it")
    return ""


def _load_under(scene, wheel, radius: float, own, end_part):
    """(joint, part) of the load that hangs under the wheel: a slide joint that goes up and down and moves a part below
    the wheel, in plan within its radius + ``LOAD_ROOM``; the highest such part. None."""
    m = np.array(wheel.carrier.matrix_world, dtype=float)
    c = m[:3, :3] @ np.array(wheel.centre, dtype=float) + m[:3, 3]
    room = radius + LOAD_ROOM
    best = None
    for j in scene.fresing.joints:
        if j.kind != "SLIDE" or j == own or j.frame is None or j.motion is None or \
                j.motion.name in flex._movers(end_part) or j.motion.name in flex._movers(wheel.carrier):
            continue
        if abs(float(paths._unit(np.array(j.frame.matrix_world, dtype=float)[:3, 2])[2])) < UPRIGHT:
            continue
        obs, lo, hi = _parts_under(scene, j)
        if not obs:
            continue
        on = (lo[:, :2] - room <= c[:2]).all(1) & (hi[:, :2] + room >= c[:2]).all(1) & (hi[:, 2] < c[2])
        if on.any():
            i = int(np.argmax(np.where(on, hi[:, 2], -np.inf)))
            if best is None or hi[i, 2] > best[0]:
                best = float(hi[i, 2]), j, obs[i]
    return (best[1], best[2]) if best is not None else None


def _parts_under(scene, j) -> tuple:
    """(the parts joint ``j`` moves, their boxes in the world (n, 3), (n, 3)) as they stand now: read once for all wires."""
    from . import panel_cache, tree_maps
    tops = joints.members(j)
    key, now = (scene.name, j.motion.name), (_CLOCK[0], scene.frame_current_final)
    tree = (len(bpy.data.objects), panel_cache._CHANGED[0], tuple(t.name for t in tops))
    got = _UNDER.get(key)
    if got is None or got[0] != tree:
        maps = tree_maps.reading()
        obs = [ob for top in tops for ob in [top] + maps.children_recursive(top)
               if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part" and not drawn.is_drawn(ob)]
        got = _UNDER[key] = [tree, obs, None, None]
    obs = got[1]
    try:
        if got[2] != now:
            got[2:] = now, _boxes_of(obs)
    except ReferenceError:                      # (a part went, another came, and Blender has not said so yet)
        del _UNDER[key]
        return [], None, None
    return (obs, *got[3])


def _boxes_of(obs: list) -> tuple:
    """Their boxes in the world: (lowest, highest corners) (n, 3)."""
    W = np.array([ob.matrix_world for ob in obs], dtype=float).reshape(-1, 4, 4)
    B = np.array([[k[:] for k in ob.bound_box] for ob in obs], dtype=float).reshape(-1, 8, 3)
    P = np.einsum("nij,nkj->nki", W[:, :3, :3], B) + W[:, None, :3, 3]
    return P.min(1), P.max(1)


# ---------------------------------------------------------------------------
# "What it touches": back to its place, up and down, a chute that is a sheave
# ---------------------------------------------------------------------------

def place_of(item, index: int) -> dict:
    """What a contact taken off the list came from: the parts before and after it and its side (kept with it in
    ``paths.REMOVED``)."""
    def uid(k):
        return item.contacts[k].part_uid or item.contacts[k].name if 0 <= k < len(item.contacts) else ""
    return {"before": uid(index - 1), "after": uid(index + 1), "side": int(item.contacts[index].side),
            "at": int(index)}


def came_from(item, ob) -> tuple | None:
    """(its place among the contacts now, its side) of a part that was taken off this cable's list; None."""
    want = paths._uid(ob)
    rec = next((r for r in reversed(paths.removed_of(item)) if want and r.get("uid") == want and "before" in r), None)
    if rec is None or rec.get("kind") not in paths.SHAPING:
        return None
    ids = [c.part_uid or c.name for c in item.contacts]
    if rec["before"] and rec["before"] in ids:
        at = ids.index(rec["before"]) + 1
    elif rec["after"] and rec["after"] in ids:
        at = ids.index(rec["after"])
    else:
        at = min(int(rec.get("at", 0)), len(ids))
    return at, int(rec.get("side", 1)) or 1


def can_move(item, index: int, step: int) -> str:
    """'' or why the contact cannot go up (-1) or down (+1) in the list."""
    if not 0 <= index < len(item.contacts):
        return "Choose a contact under What it touches first"
    if item.a_kind == "GROUND":
        return "A cable laid into the ground runs over its wheels in the order they stand"
    if item.contacts[index].kind not in paths.SHAPING:
        return "Its place follows from where the cable passes it: move the sheaves and chutes round it"
    to = _next_shaping(item, index, step)
    first = 0 if item.a_kind == "WHEEL" else -1
    last = len(item.contacts) - 1 if item.b_kind == "WHEEL" else -1
    if to < 0:
        return "It is the first already" if step < 0 else "It is the last already"
    if first in (index, to):
        return "The cable starts on the first one"
    if last >= 0 and last in (index, to):
        return "The cable ends on the last one"
    return ""


def _next_shaping(item, index: int, step: int) -> int:
    k = index + step
    while 0 <= k < len(item.contacts):
        if item.contacts[k].kind in paths.SHAPING:
            return k
        k += step
    return -1


def move_contact(scene, item, index: int, step: int) -> int:
    """The contact goes one wheel up (``step`` -1: nearer the cable's start) or down in the order the cable runs over
    them; it passes on the side it did, else on the other. Returns its new place. Raises PathError (nothing changed)."""
    why = can_move(item, index, step)
    if why:
        raise paths.PathError(why)
    iname = paths.index_of(scene, item)
    name, other = item.contacts[index].name, item.contacts[_next_shaping(item, index, step)].name
    to = _next_shaping(item, index, step)
    uids = item.contacts[index].part_uid, item.contacts[to].part_uid
    failed = None
    for turn_it, turn_other in ((False, False), (True, False), (False, True), (True, True)):
        def change(turn_it=turn_it, turn_other=turn_other):
            it = paths._cable(scene, iname)
            memo: dict = {}
            rows = [paths._row_of(c, memo) for c in it.contacts]
            for k, turn in ((index, turn_it), (to, turn_other)):
                if turn:
                    rows[k]["side"] = -rows[k]["side"]
                rows[k]["user"] = True
            rows.insert(to, rows.pop(index))
            _write(it, rows, to, memo)
            paths._reseat_ends(scene, it, memo)
        try:
            paths._guarded(scene, paths._cable(scene, iname), change,
                           f"The cable cannot run over '{name}' {'before' if step < 0 else 'after'} '{other}'")
            failed = None
            break
        except paths.PathError as exc:
            failed = failed or exc
    if failed is not None:
        raise failed
    it = paths._cable(scene, iname)
    at = _sort_rollers(scene, it, to)
    _route_moved(it, *uids)
    finish(scene, iname)
    return at


def _write(it, rows: list, index: int, memo: dict) -> None:
    with paths._quiet(it):
        it.contacts.clear()
        for d in rows:
            paths._write_contact(it.contacts.add(), d, memo)
        it.contacts_index = index


def _sort_rollers(scene, it, index: int) -> int:
    """The rollers and grips go where the new route passes them (the wheels keep their order)."""
    if all(c.kind in paths.SHAPING for c in it.contacts):
        return index
    memo: dict = {}
    got = paths.route_order(scene, it, memo)
    if got is None:
        return index
    along = list(got[0])
    wheels = [k for k, c in enumerate(it.contacts) if c.kind in paths.SHAPING]
    top = -math.inf
    for k in wheels:                            # (a wheel lifted off may lie a hair before the one before it)
        along[k] = top = max(top, along[k])
    order = sorted(range(len(along)), key=lambda k: (along[k], k))
    if [k for k in order if k in wheels] != wheels or order == list(range(len(order))):
        return index
    rows = [paths._row_of(c, memo) for c in it.contacts]
    _write(it, [rows[k] for k in order], order.index(index), memo)
    return order.index(index)


def _route_moved(it, a: str, b: str) -> None:
    """The clicks a drawn cable keeps follow the list's new order (a model update lays the route again from them)."""
    data = _route_data(it)
    if data is None:
        return
    ids = [w["uid"] for w in data["wheels"]]
    if a in ids and b in ids:
        i, k = ids.index(a), ids.index(b)
        data["wheels"].insert(k, data["wheels"].pop(i))
        it[paths.ROUTE] = json.dumps(data)


def _route_data(it) -> dict | None:
    try:
        return json.loads(it.get(paths.ROUTE, "") or "null")
    except (TypeError, ValueError):
        return None


def finish(scene, iname) -> None:
    """After a change of the contacts: couplings, what moves, the drawn shape."""
    item = paths._cable(scene, iname)
    paths._notes_of_joints(scene, item, {})
    paths._couple(scene, item)
    item = paths._cable(scene, iname)
    with paths._quiet(item):
        item.moving = paths._can_move(item)
    paths.forget()
    paths._rebuild(scene, item)


def sheave_of(scene, item, index: int):
    """The part that turns when the chute at ``index`` is taken as a sheave: the wheel in it, or the part itself; None
    when it is no chute."""
    if not 0 <= index < len(item.contacts) or item.a_kind == "GROUND":
        return None
    c = item.contacts[index]
    if c.kind != "CHUTE" or c.part is None or c.carrier is None:
        return None
    m = np.array(c.carrier.matrix_world, dtype=float)
    o = m[:3, :3] @ np.array(c.centre, dtype=float) + m[:3, 3]
    d = paths._unit(m[:3, :3] @ np.array(c.axis, dtype=float))
    r = float(c.surface) or float(c.radius)
    return coaxial_wheel(scene, c.part, o, d, r, 0.5 * BORE * r, along=4.0) or c.part


def as_sheave(scene, item, index: int) -> str:
    """Task 0851e (0830c row 19): a chute the cable runs round is a sheave – it turns with the cable. The sheave that sits
    in the clicked frame takes its place when there is one, else the part itself turns. Returns the turning part's name.
    Raises PathError."""
    ob = sheave_of(scene, item, index)
    if ob is None:
        raise paths.PathError("Choose a chute under What it touches first")
    iname = paths.index_of(scene, item)
    c = item.contacts[index]
    was, was_uid, name = c.name, c.part_uid, paths._part_name(ob)
    if ob != c.part and any(o.part == ob for k, o in enumerate(item.contacts) if k != index):
        raise paths.PathError(f"'{name}' is in the cable's list already: remove '{was}' instead")
    before = {j.name for j in scene.fresing.joints}

    def change():
        it = paths._cable(scene, iname)
        memo: dict = {}
        rows = [paths._row_of(k, memo) for k in it.contacts]
        row = rows[index]
        if ob != row["part"]:
            hit = row["centre"] + paths._unit(np.cross(row["axis"], (0.0, 0.0, 1.0)
                                                       if abs(row["axis"][2]) < 0.9 else (1.0, 0.0, 0.0))) * row["radius"]
            cad = flex._cad_world(ob, memo) @ np.linalg.inv(np.array(ob.matrix_world, dtype=float))
            back = np.linalg.inv(cad)
            w = paths._wheel_at(scene, ob, _on_rim(ob, paths._at(back, hit)), 0.5 * float(it.cad_diameter or it.diameter))
            axis = paths._unit(cad[:3, :3] @ w["axis"])
            if float(axis @ row["axis"]) < 0.0:
                axis = -axis                    # (its side is about its own axis)
            row.update(part=ob, name=name, centre=paths._at(cad, w["centre"]), axis=axis, radius=w["radius"],
                       surface=w["radius"] - 0.5 * float(it.cad_diameter or it.diameter))
        row.pop("carrier", None)
        row.update(kind="SHEAVE", full=True, user=True, joint="", made=False, coupled=False, turns=True, note="")
        paths._make_joints(scene, it, [row], memo)
        it = paths._cable(scene, iname)
        row.setdefault("carrier", ob)
        fresh: dict = {}
        again = [paths._row_of(k, fresh) for k in it.contacts]
        again[index] = row
        _write(it, again, index, fresh)
        paths._reseat_ends(scene, it, fresh)
    try:
        paths._guarded(scene, item, change, f"'{name}' cannot turn as a sheave")
    except paths.PathError:
        paths._remove_joints(scene, [j.name for j in scene.fresing.joints if j.name not in before])
        raise
    it = paths._cable(scene, iname)
    data = _route_data(it)
    if data is not None and paths._uid(ob) and paths._uid(ob) != was_uid:
        for w in data["wheels"]:                # (a model update lays the route over the sheave, not over its frame)
            if w["uid"] == was_uid and it.part is not None:
                old = next((o for o in scene.objects if o.get(build.PROP_UID) == was_uid), None)
                if old is not None:
                    w["hit"] = paths._route_local(ob, _on_rim(ob, paths._route_world(old, w["hit"])))
                    w["uid"] = paths._uid(ob)
        it[paths.ROUTE] = json.dumps(data)
    finish(scene, iname)
    return name
