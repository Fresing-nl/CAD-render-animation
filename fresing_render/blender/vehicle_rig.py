"""A vehicle on its wheels (task 0847a, study 0598 V1): wheels, steering and suspension as the app's own joints.

``core/vehicle_rig.py`` knows how a vehicle moves (its text, "the spec", and ``plan``: which joints, which tables);
``core/vehicle_find.py`` proposes the spec from the shapes. This module reads the model for the finder, makes the joints,
drives them by hand ("Try it") and keeps them through a model update, a copy, a Remove.

* **The vehicle** = ``top``: the one object that carries all of it (a model's root, or a sub-assembly). Only the parts
  below it are read and written – also in a model of 25,000 parts.
* **Joints**: made in one batch (``set_up``), each with the tag ``motion["fr_rig"] = "<uid>:<key>"``. Leaders are Steer, one
  roll and one height per wheel; everything else follows them by tables (``joints.set_table``): nothing of the app runs
  while an animation plays, and poses, lead motions, the clash check and the 3D page know them as any joint.
* **A wheel the user already turns by a joint of his own** keeps that joint (its name, value and steps): it is seated on
  the vehicle's upright and given back when the set-up is taken off (``OWN`` = its sense, ``SEAT`` = what it sat on).
* **Two texts** per vehicle: ``data`` = what the Set-up window shows and changes, ``made`` = what the joints were made from.
  They differ = "press Set it up again".

What other tasks may use: ``tasks/0847/RIG-API.md``.
"""

from __future__ import annotations

import copy
import json
import math
import uuid

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import vehicle_find as F
from ..core import vehicle_rig as V
from ..core.words import plural
from . import build, joints, logic

TAG = "fr_rig"                  # on a joint's motion: "<rig uid>:<key>"
OWN = "fr_rig_own"              # … of a joint of the user's own that turns a wheel: +1 / -1 (its sense); 2 / -2: it had no
                                # limits and turns without end as long as the vehicle has it
SEAT = "fr_rig_seat"            # … what it sat on before: "part:<uid>" / "joint:<name>" / ""
OWNER = "vehicle:"              # the tables' owner: "vehicle:<name>" (the joint's panel shows it)
MOST = 6000                     # parts below one top the finder reads
LIFTED = 1.6                    # a level up belongs to the vehicle while it is at most this much longer than its wheels say
AFTER_SET_UP: list = []         # fn(scene, rig, had): after a vehicle was set up; had = it was before (task 0847g: its paths)
SAID: list = []                 # what the last ``set_up`` did to joints of the user's own, in words (its button shows it)
_FOUND: dict = {}               # rig uid -> (top's name, number of parts, Found): read once a session


# ------------------------------------------------------------------------------------------------ the list

def rigs(scene):
    return scene.fresing.vehicle_rigs


def active(scene):
    s = scene.fresing
    return s.vehicle_rigs[s.vehicle_rigs_index] if 0 <= s.vehicle_rigs_index < len(s.vehicle_rigs) else None


def by_uid(scene, uid: str):
    return next((r for r in rigs(scene) if r.uid == uid), None)


def of_top(scene, top):
    return next((r for r in rigs(scene) if r.top is not None and r.top == top), None)


def _name(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def _uid(ob) -> str:
    return str(ob.get(build.PROP_UID, "") or "")


def _text(spec: dict) -> str:
    return json.dumps(spec, separators=(",", ":"))


def _load(text: str) -> dict:
    try:
        d = json.loads(text) if text else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) and isinstance(d.get("axles"), list) else {"format": V.FORMAT, "axles": []}


def draft(rig) -> dict:
    """What the Set-up window shows (a new dict every time)."""
    return _load(rig.data)


def write(rig, spec: dict) -> None:
    rig.data = _text(spec)
    _count(rig, spec)


def _count(rig, spec: dict) -> None:
    """One row per axle for the page's fields (they read and write the text themselves: ``axle_get``)."""
    n = len(spec["axles"])
    while len(rig.axles) < n:
        rig.axles.add()
    while len(rig.axles) > n:
        rig.axles.remove(len(rig.axles) - 1)


def spec(rig) -> dict:
    """What the joints were made from; before Set it up: the draft."""
    return _load(rig.made or rig.data)


def is_made(rig) -> bool:
    return bool(rig.made)


def _core(text: str) -> dict:
    d = _load(text)
    for k in ("round", "sig", "left_out", "name", "joints", "ride", "speeds"):
        d.pop(k, None)
    return d


def is_stale(rig) -> bool:
    """The set-up was changed since the joints were made."""
    return bool(rig.made) and _core(rig.made) != _core(rig.data)


def frame(rig) -> Matrix:
    """4 x 4: the vehicle's frame -> its top object's own coordinates."""
    f = spec(rig).get("frame")
    return Matrix(np.array(f, float).reshape(4, 4).tolist()) if f else Matrix.Identity(4)


def joints_of(scene, rig) -> dict:
    """{key: joint} of this vehicle."""
    out, head = {}, rig.uid + ":"
    for j in scene.fresing.joints:
        t = j.motion.get(TAG) if j.motion is not None else None
        if t and str(t).startswith(head):
            out[str(t)[len(head):]] = j
    return out


def joint(scene, rig, key: str):
    return joints_of(scene, rig).get(key)


def roll_sign(j) -> float:
    """+1, or -1 for a wheel's joint of the user's own that turns the other way."""
    return math.copysign(1.0, float(j.motion.get(OWN, 1))) if j is not None and j.motion is not None else 1.0


def set_roll(scene, rig, key: str, rad: float) -> None:
    j = joint(scene, rig, key)
    if j is not None:
        joints.set_value(j, rad * roll_sign(j))


# ------------------------------------------------------------------------------------------------ reading the model

def parts_below(top, scene=None) -> list:
    """The mesh parts below ``top`` that belong to the model and were not taken out for good."""
    tree = logic.cached_tree(scene or bpy.context.scene)
    obs = [top] if top.type == "MESH" else []
    obs += [o for o in tree.descendants(top) if o.type == "MESH" and o.get(build.PROP_KIND) == "part"]
    return sorted((o for o in obs if not o.get(build.PROP_EXCLUDED) and _uid(o)), key=lambda o: (_uid(o), o.name))


def read(top) -> tuple:
    """(the parts for the finder in ``top``'s place turned level, part id -> its sub-assemblies, that place): in the CAD
    pose, worked out without touching the scene."""
    from ..core import auto_contacts as AC
    from .auto_joints import _cad_world, shape_of
    obs = parts_below(top)
    if not obs:
        raise RuntimeError(f"'{_name(top)}' holds no parts")
    if len(obs) > MOST:
        raise RuntimeError(f"'{_name(top)}' holds {len(obs):,} parts: click the vehicle's own sub-assembly")
    memo: dict = {}
    L = _level_turn(top, memo)
    T = L @ np.array(_cad_world(top, memo), float)
    shapes, parts, trees = {}, [], {}
    for ob in obs:
        if ob.data.name not in shapes:
            shapes[ob.data.name] = shape_of(ob.data)
        parts.append(AC.Part(_uid(ob), _name(ob), shapes[ob.data.name], L @ np.array(_cad_world(ob, memo), float)))
        up, p = [], build.logical_parent(ob)
        while p is not None and p != top:
            up.append(p.name)
            p = build.logical_parent(p)
        trees[_uid(ob)] = up
    return parts, trees, T


def _level_turn(top, memo: dict) -> np.ndarray:
    """4 x 4: the turn that puts the model's own up (the axis of its root nearest to the world's) straight up – a model that
    was tilted after the import (it stands on a slope) is read as the CAD has it."""
    from .auto_joints import _cad_world
    root = build.model_root_of(top) or top
    R = np.array(_cad_world(root, memo), float)[:3, :3]
    R = R / np.maximum(np.linalg.norm(R, axis=0), 1e-12)
    k = int(np.argmax(np.abs(R[2])))
    up = R[:, k] * math.copysign(1.0, R[2, k])
    out = np.eye(4)
    out[:3, :3] = np.array(Vector(up).rotation_difference(Vector((0, 0, 1))).to_matrix())
    return out


def _keep(rig, found) -> None:
    if len(_FOUND) > 8:
        _FOUND.clear()
    _FOUND[rig.uid] = (rig.top.name, len(found.ps), found)


def _at(rig, sp: dict):
    """The finder's reading of this vehicle with the draft's wheel list (kept while the project is open)."""
    if rig.top is None:
        raise RuntimeError("The vehicle's own sub-assembly is no longer in the model")
    hit = _FOUND.get(rig.uid)
    if hit is None or hit[0] != rig.top.name or hit[1] != len(parts_below(rig.top)):
        parts, _trees, T = read(rig.top)
        found = F.again(parts, T @ np.array(sp["frame"], float).reshape(4, 4), sp.get("round") or [])
        _keep(rig, found)
        return found
    return hit[2]


@persistent
def forget(*_args) -> None:
    _FOUND.clear()


def _spec_of(rig, found, T, old: dict | None = None) -> dict:
    sp = F.spec_of(found, rig.name)
    if old:
        sp = F.carry(sp, old)
    sp["frame"] = [float(x) for x in (np.linalg.inv(T) @ found.frame).ravel()]
    sp["round"] = F.rounds(found)
    return sp


def _wheels_seen(top) -> tuple:
    """(how many wheels, on how many axles, how long the parts are against the wheels' distance)."""
    parts, trees, _T = read(top)
    found = F.look(parts, trees)
    on = [w for w in found.wheels if w.on]
    n = len(F.axles(found.wheels))
    if n < 2:
        return len(on), n, 0.0
    xs = [w.at[0] for w in on]
    lo, hi = min(p.lo[0] for p in found.ps), max(p.hi[0] for p in found.ps)
    return len(on), n, float(hi - lo) / max(0.1, max(xs) - min(xs))


def best_top(ob):
    """The vehicle a clicked part belongs to: the smallest sub-assembly above it with two axles, and further up as long
    as what is added belongs to the same vehicle (no more wheels, not much longer)."""
    p = ob if ob.type != "MESH" else build.logical_parent(ob) or ob
    best = first = None
    while p is not None:
        n = len(parts_below(p))
        if n > MOST:
            break
        if n > 2:
            first = first or p
            wheels, axles, long = _wheels_seen(p)
            if best is None:
                if axles >= 2 and wheels >= 3:
                    best = (p, wheels, long)
            elif wheels == best[1] and long < LIFTED * max(best[2], 1.0):
                best = (p, wheels, best[2])
            else:
                break
        p = build.logical_parent(p)
    return best[0] if best else first or build.model_root_of(ob) or ob


def unique_name(scene, base: str, skip=None) -> str:
    names = {r.name for r in rigs(scene) if skip is None or r != skip}
    n, out = 2, base
    while out in names:
        out, n = f"{base} {n}", n + 1
    return out


def _add(scene, top, name: str = ""):
    s = scene.fresing
    rig = s.vehicle_rigs.add()
    rig.uid = uuid.uuid4().hex[:10]
    rig["name"] = unique_name(scene, name or _name(top), skip=rig)
    rig.top, rig.top_uid = top, _uid(top)
    s.vehicle_rigs_index = len(s.vehicle_rigs) - 1
    return rig


# ------------------------------------------------------------------------------------------------ the Set-up window's steps

def pick_body(scene, objs: list, exact: bool = False):
    """Step 1: the vehicle the clicked parts belong to; its wheels are looked for at once. ``exact``: this very object.
    A vehicle that is set up already is shown again."""
    obs = [o for o in objs if o is not None and o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if not obs:
        raise RuntimeError("Click a part of the vehicle in the main window first")
    if not exact:
        p = obs[0]
        while p is not None:
            had = of_top(scene, p)
            if had is not None:
                scene.fresing.vehicle_rigs_index = list(rigs(scene)).index(had)
                return had
            p = build.logical_parent(p)
    top = obs[0] if exact else best_top(obs[0])
    rig = active(scene)
    if rig is None or is_made(rig):
        rig = _add(scene, top)
    else:                                               # the one being set up: another body for it
        rig.top, rig.top_uid = top, _uid(top)
        rig["name"] = unique_name(scene, _name(top), skip=rig)
    find(scene, rig)
    return rig


def look_like(rig) -> str:
    """"4 wheels on 2 axles"."""
    sp = draft(rig)
    n = sum(len(V.sides_of(a)) for a in sp["axles"])
    return f"{plural(n, 'wheel')} on {plural(len(sp['axles']), 'axle')}" if n else "no wheels found"


TOP_GONE = "The vehicle's own sub-assembly is no longer in the model"


def level(scene, rig, up: bool) -> None:
    """One level up, or down to the sub-assembly below that holds most of the parts."""
    if rig.top is None:
        raise RuntimeError(TOP_GONE)
    if up:
        to = build.logical_parent(rig.top)
        if to is None:
            raise RuntimeError(f"'{_name(rig.top)}' is the whole model")
    else:
        kids = [k for k in logic.cached_tree(scene).children(rig.top) if k.get(build.PROP_KIND) == "assembly"]
        if not kids:
            raise RuntimeError(f"There is no sub-assembly below '{_name(rig.top)}'")
        to = max(kids, key=lambda k: len(parts_below(k)))
    pick_body(scene, [to], exact=True)


def find(scene, rig, forward=None) -> None:
    """Look for wheels, axles, steering and suspension; the whole text is new."""
    parts, trees, T = read(rig.top)
    found = F.look(parts, trees, forward)
    _keep(rig, found)
    ride = draft(rig).get("ride")
    write(rig, dict(_spec_of(rig, found, T), **({"ride": ride} if ride else {})))


def _top_place(rig, sp, found) -> np.ndarray:
    return found.frame @ np.linalg.inv(np.array(sp["frame"], float).reshape(4, 4))


def turn_round(scene, rig) -> None:
    """The front is at the other end."""
    sp = draft(rig)
    found = _at(rig, sp)
    ratio = (sp.get("steering_wheel") or {}).get("ratio")
    find(scene, rig, forward=-found.frame[:3, 0])
    new = draft(rig)
    if ratio and new.get("steering_wheel"):
        new["steering_wheel"]["ratio"] = ratio
        write(rig, new)


def _regroup(rig, sp, found) -> None:
    write(rig, _spec_of(rig, found, _top_place(rig, sp, found), sp))


def tick(scene, rig, k: int) -> None:
    sp = draft(rig)
    found = _at(rig, sp)
    if not 0 <= k < len(found.wheels):
        raise RuntimeError("That wheel is no longer in the list")
    found.wheels[k].on = not found.wheels[k].on
    _regroup(rig, sp, found)


def add_wheel(scene, rig, objs: list) -> None:
    sp = draft(rig)
    found = _at(rig, sp)
    why = F.use_wheel(found, _keys_below(rig, objs))
    if why:
        raise RuntimeError(why)
    _regroup(rig, sp, found)


def _keys_below(rig, objs: list) -> list:
    """The ids of the vehicle's parts among (and below) the clicked objects."""
    mine = {_uid(o) for o in parts_below(rig.top)}
    from .own_chain import parts_below as below
    keys = [_uid(o) for o in below([o for o in objs if o is not None]) if _uid(o) in mine]
    if not keys:
        raise RuntimeError(f"Click a part of '{rig.name}' in the main window first")
    return keys


def use_part(scene, rig, i: int, side: str, role: str, objs: list) -> None:
    """The clicked parts are this role's (``core.vehicle_find.use_parts``)."""
    sp = draft(rig)
    keys = _keys_below(rig, objs)
    for k, s, d in V.stations(sp):
        if set(keys) & set(d["wheel"]["parts"]):
            raise RuntimeError(f"That is the {V.wheel_words(sp, k, s).lower()} wheel itself: click the part that holds it")
    F.use_parts(_at(rig, sp), sp, i, side, role, keys)
    write(rig, sp)


def clear_part(scene, rig, i: int, side: str, role: str) -> None:
    sp = draft(rig)
    F.use_parts(_at(rig, sp), sp, i, side, role, [])
    write(rig, sp)


def set_axle(rig, i: int, **values) -> None:
    """Steered, suspension, travel of one axle of the draft."""
    sp = draft(rig)
    if not 0 <= i < len(sp["axles"]):
        return
    a = sp["axles"][i]
    a.update(values)
    if "suspension" in values:
        found = _at(rig, sp)
        for s in V.sides_of(a):
            F.read_points(found, sp, i, s)
    write(rig, sp)


def axle_of(item) -> tuple:
    """(rig, number) of a row of ``rig.axles``: where it stands in the project."""
    from . import item_path
    path = item_path.path_of(item)                      # fresing.vehicle_rigs[0].axles[1]
    a, b = path.split("vehicle_rigs[", 1)[1].split("].axles[", 1)
    return item.id_data.fresing.vehicle_rigs[int(a)], int(b.rstrip("]"))


def axle_get(item, what: str):
    rig, i = axle_of(item)
    axles = draft(rig)["axles"]
    if i >= len(axles) or not V.sides_of(axles[i]):
        return {"steered": False, "suspension": 0}.get(what, 0.0)
    a = axles[i]
    if what == "steered":
        return bool(a.get("steered"))
    if what == "suspension":
        return V.KINDS.index(a.get("suspension", V.NONE))
    lo, hi = V.travel_of(a, V.sides_of(a)[0])
    return -lo if what == "down" else hi


def axle_set(item, what: str, value) -> None:
    rig, i = axle_of(item)
    try:
        if what == "steered":
            set_axle(rig, i, steered=bool(value))
        elif what == "suspension":
            set_axle(rig, i, suspension=V.KINDS[int(value)])
        else:
            a = draft(rig)["axles"][i]
            lo, hi = V.travel_of(a, V.sides_of(a)[0])
            set_axle(rig, i, travel=[lo, abs(float(value))] if what == "up" else [-abs(float(value)), hi])
    except (RuntimeError, IndexError) as exc:
        print("Fresing Render: vehicle:", exc)


def get_most(rig) -> float:
    return float(draft(rig).get("max_steer") or V.MAX_STEER)


def set_most(rig, value: float) -> None:
    sp = draft(rig)
    sp["max_steer"] = float(value)
    write(rig, sp)


def get_ratio(rig) -> float:
    return float((draft(rig).get("steering_wheel") or {}).get("ratio") or V.RATIO)


def set_ratio(rig, value: float) -> None:
    sp = draft(rig)
    if sp.get("steering_wheel"):
        sp["steering_wheel"]["ratio"] = float(value)
        write(rig, sp)


def names_of(rig, keys: list) -> list:
    by = {_uid(o): _name(o) for o in parts_below(rig.top)} if rig.top is not None else {}
    return [by.get(k, "(gone)") for k in keys]


def notes(scene, rig) -> list:
    """The Check: ``core.vehicle_rig.check`` + what the scene says (joints of the user's own that move these parts)."""
    sp = draft(rig)
    if rig.top is None:
        return [V.Note(TOP_GONE, True)]
    wrong = V.problems(sp) if sp["axles"] else []
    if wrong:
        return [V.Note(w, True) for w in wrong]
    out = V.check(sp)
    out += [V.Note(_shared_words(n), True) for n in _shared(scene, rig.top, sp)]
    try:
        own, other = _user_joints(scene, rig, sp)
    except RuntimeError as exc:
        return out + [V.Note(str(exc), True)]
    for _key, (name, _sign, _rest) in own.items():
        j = joints.find(scene, name)
        stops = j is not None and j.use_limits and not joints.is_motor(j)
        out.append(V.Note(f"Joint '{name}' already turns a wheel: it stays, with its name and its steps" +
                          (". It has limits: there its wheel stops and slides. Take them off to drive further" if stops
                           else "")))
    for name in other:
        out.append(V.Note(f"Joint '{name}' moves parts of this vehicle: the vehicle's own joints take them over"))
    return out


# ------------------------------------------------------------------------------------------------ making the joints

def _axis_cad(j) -> tuple:
    """(a point, the direction) of a joint's axis in the CAD pose, worked out from a part it moves."""
    from .auto_joints import _cad_world
    W = logic.world(j.frame)
    m = next(iter(joints.members(j)), None)
    if m is not None:
        W = _cad_world(m, {}) @ logic.world(m).inverted_safe() @ W
    return np.array(W.translation), np.array((W.to_3x3() @ Vector((0, 0, 1))).normalized())


def _user_joints(scene, rig, sp: dict) -> tuple:
    """({roll key: (name of the user's joint that turns the wheel, its sense, the wheel's parts it does not move)},
    [names of other joints of the user that move parts of this vehicle]). RuntimeError: a wheel's joint follows another."""
    from .auto_joints import _cad_world
    from .own_chain import parts_below as below
    mine = V.all_parts(sp)
    wheels = {V.key(i, s, "roll"): (i, s, d, set(d["wheel"]["parts"])) for i, s, d in V.stations(sp)}
    T = None
    own, other = {}, []
    for j in scene.fresing.joints:
        if not joints.is_valid(j):
            continue
        tag = str(j.motion.get(TAG) or "")
        if tag and OWN not in j.motion:
            continue
        moved = {_uid(o) for o in below(joints.members(j))}
        if not moved & mine:
            continue
        hit = next(((k, w) for k, w in wheels.items() if moved <= w[3]), None)
        if hit is not None and j.kind == "ROTATE" and hit[0] not in own:
            key, (i, s, d, parts) = hit
            if T is None:
                f = np.array(sp.get("frame") or np.eye(4).ravel(), float).reshape(4, 4)
                T = np.array(_cad_world(rig.top, {}), float) @ f
            at, axis = (T @ np.append(V.centre(d), 1.0))[:3], T[:3, :3] @ V.roll_axis(d)
            o, v = _axis_cad(j)
            if V.angle_between(v, axis) < 3.0 and np.linalg.norm(np.cross(at - o, V.unit(v))) < 0.02 * V.radius(d) + 0.002:
                if j.follows:
                    raise RuntimeError(f"{V.wheel_words(sp, i, s)} wheel is turned by the joint '{j.name}', which follows "
                                       f"'{j.follows}': clear its Follows, or remove that joint")
                own[key] = (j.name, 1.0 if float(v @ axis) > 0 else -1.0, parts - moved)
                continue
        if not tag:
            other.append(j.name)
    return own, other


def _reseat(scene, j, base) -> None:
    """A joint onto another base, inside a batch: its axis stays where it is in the CAD pose."""
    w = joints.world_of(scene, j.frame)
    j.frame.parent = base
    j.frame.matrix_parent_inverse = Matrix.Identity(4)
    j.frame.matrix_basis = joints.world_of(scene, base).inverted() @ w if base is not None else w
    joints._settle(j.frame, w)
    joints.sync_base(j)


def _seat_text(scene, j) -> str:
    below = joints.rides_on(scene, j)
    if below is not None:
        return f"joint:{below.name}"
    p = j.frame.parent
    return f"part:{_uid(p)}" if p is not None and _uid(p) else ""


def _shared(scene, top, sp: dict) -> list:
    """The names of other vehicles of the same model that have parts of this one (two imports of one file have the same
    part ids)."""
    mine, root = V.all_parts(sp), build.model_root_of(top)
    return [r.name for r in rigs(scene) if r.top is not None and r.top != top and is_made(r) and
            build.model_root_of(r.top) == root and mine & V.all_parts(spec(r))]


def _shared_words(name: str) -> str:
    return f"Vehicle '{name}' already has these wheels or arms: change that one, or remove its set-up first"


def _give_back(scene, j, top, gone=()) -> None:
    """A wheel's joint of the user's own, inside a batch: back on what it sat on before, without the vehicle's marks."""
    kind, _s, what = str(j.motion.get(SEAT) or "").partition(":")
    seat = None
    if kind == "joint":
        b = joints.find(scene, what)
        seat = b.motion if b is not None and b.name not in gone and TAG not in b.motion else None
    elif kind == "part":
        seat = _by_uid(top, what)
    _reseat(scene, j, seat or next((build.logical_parent(m) for m in joints.members(j)), top))
    if abs(float(j.motion.get(OWN, 1))) > 1.5:
        joints._set_raw(j, is_motor=False)
    for k in (TAG, OWN, SEAT):
        if k in j.motion:
            del j.motion[k]


def _stopped(scene, uid: str, aside: dict, old: dict, was: dict) -> None:
    """The making of the joints stopped half-way: what is there of them goes, and a vehicle that was set up before is made
    again from the text its joints had."""
    rig = by_uid(scene, uid)
    before, data = rig.made, rig.data
    js = [j.name for j in scene.fresing.joints if j.motion is not None and str(j.motion.get(TAG) or "").startswith(uid + ":")
          and j.name in aside.values()]
    riders = [(r.name, k) for k, n in aside.items() if n in js for r in joints.riders(scene, joints.find(scene, n))
              if r.name not in aside.values()]
    with joints._batch(scene, objs=[rig.top]):
        for name, _k in riders:
            _reseat(scene, joints.find(scene, name), rig.top)
    if js:
        joints.remove_many(scene, js)
    if not before:
        take_off(scene, by_uid(scene, uid), with_item=False)
        return
    rig = set_up(scene, rig.top, _load(before), rig=by_uid(scene, uid), _again=(old, was, riders))
    rig.data = data


def set_up(scene, top, spec_: dict | None = None, name: str = "", rig=None, _again=None):
    """Make the vehicle's joints on ``top`` from a spec (or ``rig``'s draft); made before: made again, names, values and
    where it was driven to are kept. Returns the rig. RuntimeError with the reason in words – then nothing was changed."""
    from . import animation
    if top is None:
        raise RuntimeError(TOP_GONE)
    SAID.clear()
    if rig is None:
        rig = of_top(scene, top)
    sp = copy.deepcopy(spec_) if spec_ is not None else draft(rig) if rig is not None else {}
    if spec_ is None and not sp.get("axles"):
        raise RuntimeError("No wheels are ticked")
    bad = V.problems(sp)
    if bad:
        raise RuntimeError(bad[0])
    bad = [n for n in V.check(sp) if n.bad]
    if bad:
        raise RuntimeError(bad[0].text)
    try:
        plan = V.tidy(V.plan(sp))
    except V.NoFit as exc:
        raise RuntimeError(str(exc)) from exc
    why = V.unusable(plan)
    if why:
        raise RuntimeError(why)
    for n in _shared(scene, top, sp):
        raise RuntimeError(_shared_words(n))
    parts = {_uid(o): o for o in parts_below(top)}
    lost = [k for k in V.all_parts(sp) if k not in parts]
    if lost:
        raise RuntimeError(f"{plural(len(lost), 'part')} of this vehicle {'is' if len(lost) == 1 else 'are'} not below "
                           f"'{_name(top)}'")
    fresh = rig is None
    if fresh:
        rig = _add(scene, top, name or str(sp.get("name") or ""))
    elif name:
        rig["name"] = unique_name(scene, name, skip=rig)
    try:
        own, _other = _user_joints(scene, rig, sp)
        for j in plan:
            why = joints.check_members(scene, [parts[k] for k in j.parts], top, allow_empty=True)
            if why:
                raise RuntimeError(why)
    except RuntimeError:
        if fresh:
            rigs(scene).remove(len(rigs(scene)) - 1)
            scene.fresing.vehicle_rigs_index = max(0, len(rigs(scene)) - 1)
        raise
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid, rig_i = rig.uid, list(rigs(scene)).index(rig)
    had = joints_of(scene, rig)
    old = {k: j.name for k, j in had.items() if OWN not in j.motion}
    mine = {j.name: joints.get_value(j) for j in had.values() if OWN in j.motion}
    was = {k: joints.get_value(joints.find(scene, n)) for k, n in old.items()}
    _sync(rig)
    away = (rig.trip, rig.get("gone", 0.0), list(rig.start)) if rig.trip else None
    back_to_start(scene, rig)
    aside = {}                                          # the joints made before step aside: the new ones take their names
    for k, n in old.items():
        j = joints.find(scene, n)
        aside[k] = f"\u00b7 {n} \u00b7 {uid}"
        j["name"] = j["_old_name"] = aside[k]
        _aside_followers(scene, n, aside[k], set(old.values()))
    made: dict = {}
    f = Matrix(np.array(sp.get("frame") or np.eye(4).ravel(), float).reshape(4, 4).tolist())
    try:
        _make(scene, rig_i, top, sp, plan, parts, own, old if _again is None else {**_again[0], **old}, aside, made, f)
        if _again is not None:
            with joints._batch(scene, objs=[top]):
                for n, k in _again[2]:
                    _reseat(scene, joints.find(scene, n), made[k][1] if k in made else top)
    except Exception as exc:  # noqa: BLE001 - whatever stops it, no half set-up stays
        if _again is not None:
            raise
        said = str(exc) or type(exc).__name__
        _stopped(scene, uid, aside, old, was)
        rig = by_uid(scene, uid)
        for n, v in mine.items():
            joints.set_value(joints.find(scene, n), v)
        if away:
            _put_away(rig, away)
        if fresh:
            rigs(scene).remove(rig_i)
            scene.fresing.vehicle_rigs_index = max(0, len(rigs(scene)) - 1)
        joints._update(scene)
        raise RuntimeError(f"The vehicle could not be set up: {said}. Nothing was changed") from exc
    if aside:
        joints.remove_many(scene, list(aside.values()))
        joints.refresh_couplings(scene, names=[made[k][0] for k in made if k in old])
    for k, v in (was if _again is None else {**was, **_again[1]}).items():
        if k in made and k not in own and k in ("steer",) + tuple(p.key for p in plan if not p.leader):
            joints.set_value(joints.find(scene, made[k][0]), v)
    for n, v in mine.items():
        joints.set_value(joints.find(scene, n), v)
    rig = rig_of(scene, rig_i)
    if away:
        _put_away(rig, away)
    if "round" not in sp:                               # a library vehicle's text: its wheels are the list
        sp["round"] = [dict(d["wheel"], parts=list(d["wheel"]["parts"]), on=True, why="", gap=0.0,
                            w=d["wheel"].get("w") or 0.2, axis=d["wheel"].get("axis") or [0.0, 1.0, 0.0])
                       for _i, _s, d in V.stations(sp)]
    sp.setdefault("frame", [float(x) for x in np.eye(4).ravel()])
    sp["joints"] = sorted(made)
    _leave_out(scene, rig, sp, parts)
    found = _signatures(rig, sp)
    if found:
        sp["sig"] = found
    write(rig, sp)
    had, rig.made = bool(rig.made), rig.data
    joints._update(scene)
    for fn in AFTER_SET_UP:
        fn(scene, rig, had)
    return rig


def _make(scene, rig_i: int, top, sp: dict, plan: list, parts: dict, own: dict, old: dict, aside: dict, made: dict, f) -> None:
    """The joints of a plan (``made``: key -> (name, motion), filled as they come); ``aside``: the ones made before."""
    uid = rig_of(scene, rig_i).uid
    with joints._batch(scene, objs=[top, *(parts[k] for k in V.all_parts(sp))]):
        for j in list(joints_of(scene, rig_of(scene, rig_i)).values()):
            if OWN in j.motion and j.name not in {n for n, _s, _r in own.values()}:       # its wheel is no longer ticked
                SAID.append(f"joint '{j.name}' is on its own again")
                _give_back(scene, j, top)
        T = joints.world_of(scene, top) @ f
        R = T.to_3x3()
        for p in plan:
            base = parts[p.on] if p.on else made[p.base][1] if p.base else top
            if p.key in own:
                jname, sign, rest = own[p.key]
                j = joints.find(scene, jname)
                if OWN not in j.motion:
                    j.motion[SEAT] = _seat_text(scene, j)
                _reseat(scene, j, base)
                j = joints.find(scene, jname)                # (re-seating may change the joint list)
                if rest:
                    joints.add_members(scene, j, [parts[k] for k in sorted(rest)])
                    j = joints.find(scene, jname)
                free = not j.use_limits and not joints.is_motor(j)
                j.motion[OWN] = sign * (2.0 if free or abs(float(j.motion.get(OWN, 1))) > 1.5 else 1.0)
                if free:
                    joints._set_raw(j, is_motor=True)
                    joints.apply_limits(j, 10.0, clamp=False)
            else:
                j = joints.create(scene, p.kind, [parts[k] for k in p.parts], T @ Vector(p.at), R @ Vector(p.axis),
                                  name=old.get(p.key) or f"{rig_of(scene, rig_i).name} {p.name}", base=base, ref=base,
                                  stack=False, allow_empty=True)
                _limit(j, p)
            j.motion[TAG] = f"{uid}:{p.key}"
            made[p.key] = (j.name, j.motion)
        for p in plan:                                  # (a leader is always made by then)
            if p.leader and p.key not in own:
                j = joints.find(scene, made[p.key][0])
                if p.xs is None:
                    per = lambda key, r: math.degrees(r) / 1000.0 if p.kind == "ROTATE" and joints.find(scene, made[key][0]).kind == "SLIDE" else r      # noqa: B023, E731 (as typed: degrees per mm)
                    joints.set_follows(scene, j, made[p.leader][0], ratio=per(p.leader, p.ratio))
                    if p.second:
                        joints.set_second(scene, joints.find(scene, made[p.key][0]), made[p.second][0], ratio=per(p.second, p.ratio2))
                else:
                    joints.set_table(scene, j, made[p.leader][0], p.xs, p.ys, OWNER + rig_of(scene, rig_i).name)
        for k, n in aside.items():                      # what the user put on a joint made before stays on the new one
            for r in joints.riders(scene, joints.find(scene, n)):
                if r.name not in aside.values():
                    _reseat(scene, r, made[k][1] if k in made else top)
                    if k not in made:
                        SAID.append(f"joint '{r.name}' sat on '{old[k]}', which is gone: it sits on the vehicle now")
            if k not in made:
                for r in scene.fresing.joints:
                    if r.follows == old[k] and r.name not in aside.values():
                        SAID.append(f"joint '{r.name}' followed '{old[k]}', which is gone: it moves by itself now")
                        joints._set_raw(r, follows=n)   # (goes free with it)


def rig_of(scene, i: int):
    return rigs(scene)[i]


def _aside_followers(scene, name: str, to: str, own: set) -> None:
    """The vehicle's own followers go on naming the leader that stepped aside; the user's keep the name (the new
    joint takes it)."""
    for j in scene.fresing.joints:
        if j.follows == name and (j.name in own or str(j.name).startswith("\u00b7 ")):
            joints._set_raw(j, follows=to)
        if j.follows and j.follows2 == name and (j.name in own or str(j.name).startswith("\u00b7 ")):
            joints._set_raw(j, follows2=to)


def _limit(j, p) -> None:
    if p.limits is not None:
        lo, hi = p.limits
        joints._set_raw(j, use_limits=True, **({"rot_min": lo, "rot_max": hi} if p.kind == "ROTATE" else
                                               {"slide_min": lo, "slide_max": hi}))
    elif p.key.endswith(".roll"):
        joints._set_raw(j, use_limits=False, is_motor=True)       # turns without end
    else:
        joints._set_raw(j, use_limits=False)
    joints.apply_limits(j, 10.0, clamp=False)


def _leave_out(scene, rig, sp: dict, parts: dict) -> None:
    """Springs do not get shorter yet: they are left out of the clash check (and come back when the set-up goes)."""
    from . import clash
    before = set(spec(rig).get("left_out") or ()) if rig.made else set()
    want = {k for k in V.springs(sp) if k in parts}
    for k in before - want:
        if k in parts:
            clash.leave_out(parts[k], False)
    new = [k for k in sorted(want) if k in before or not clash.left_out(parts[k], scene)]
    for k in new:
        clash.leave_out(parts[k])
    sp["left_out"] = new


def _signatures(rig, sp: dict) -> dict:
    """{part id: where it is in the vehicle and how big} – a model update compares them."""
    M = np.linalg.inv(np.array(sp.get("frame") or np.eye(4).ravel(), float).reshape(4, 4))
    mine = V.all_parts(sp)
    from .auto_joints import _cad_world
    memo: dict = {}
    T = np.linalg.inv(np.array(_cad_world(rig.top, memo), float))
    out = {}
    for ob in parts_below(rig.top):
        if _uid(ob) in mine:
            W = M @ T @ np.array(_cad_world(ob, memo), float)
            c = np.array(ob.bound_box, float) @ W[:3, :3].T + W[:3, 3]
            out[_uid(ob)] = [round(float(x), 5) for x in (*c.min(0), *c.max(0))]
    return out


def take_off(scene, rig, with_item: bool = True) -> None:
    """The vehicle's joints go: its parts are back in the CAD structure where they stand in the CAD, a wheel's joint of
    the user's own sits where it sat. The vehicle stays where it was driven to."""
    from . import animation, clash
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    mine = joints_of(scene, rig)
    own = [j.name for j in mine.values() if OWN in j.motion]
    names = [j.name for j in mine.values() if OWN not in j.motion]
    out = set(names)
    freed = [f.name for n in names for f in joints.followers(scene, joints.find(scene, n)) if f.name not in out]
    for n in dict.fromkeys(freed):
        f = joints.find(scene, n)
        if f.follows in out:
            joints._free(scene, f)
        else:                                            # (only its second leader goes, task 0857b)
            joints._lose_leader(scene, f, f.follows2)
    obs = [o for n in names for o in joints.members(joints.find(scene, n))]
    top = rig.top
    if names or own:
        with joints._batch(scene, objs=[o for o in [top, *obs] if o is not None]):
            for n in own:
                _give_back(scene, joints.find(scene, n), top, out)
            for n in sorted(names, key=lambda n: joints.depth(scene, joints.find(scene, n))):    # the lowest first
                j = joints.find(scene, n)
                pair = [j.motion, j.frame]
                joints._drop_table(j)
                joints._take_out(scene, j)
                for ob in pair:
                    if ob is not None:
                        bpy.data.objects.remove(ob, do_unlink=True)
                s = scene.fresing
                s.joints.remove(next(i for i, x in enumerate(s.joints) if x.name == n))
        for r in scene.fresing.joints:
            if r.frame is not None:
                joints.sync_base(r)
        scene.fresing.joints_index = min(scene.fresing.joints_index, max(0, len(scene.fresing.joints) - 1))
    if top is not None:
        by = {_uid(o): o for o in parts_below(top)}
        for k in spec(rig).get("left_out") or ():
            if k in by:
                clash.leave_out(by[k], False)
    if with_item:
        _FOUND.pop(rig.uid, None)
        s = scene.fresing
        s.vehicle_rigs.remove(list(rigs(scene)).index(rig))
        s.vehicle_rigs_index = max(0, min(s.vehicle_rigs_index, len(s.vehicle_rigs) - 1))
    else:
        rig.made = ""


def _by_uid(top, uid: str):
    root = build.model_root_of(top) if top is not None else None
    if root is None:
        return None
    if _uid(root) == uid:
        return root
    return next((o for o in logic.cached_tree(bpy.context.scene).descendants(root) if _uid(o) == uid), None)


# ------------------------------------------------------------------------------------------------ Try it

def why_not(scene, rig) -> str:
    """Why the vehicle cannot be driven by hand now ('' = it can)."""
    if not is_made(rig):
        return "Press Set it up first"
    if rig.top is None:
        return TOP_GONE
    if is_stale(rig):
        return "Something was changed: press Set it up again"
    if incomplete(scene, rig):
        return "A joint of it was removed: press Set it up again"
    from . import animation
    if animation.has_keys(scene):
        return "An animation is built: stop it to move the vehicle by hand"
    return ""


def incomplete(scene, rig) -> bool:
    """One of its joints was removed in the joint list."""
    return is_made(rig) and not set(_load(rig.made).get("joints") or ()) <= set(joints_of(scene, rig))


def _trip(rig) -> np.ndarray:
    try:
        return np.array(json.loads(rig.trip), float).reshape(4, 4) if rig.trip else np.eye(4)
    except ValueError:
        return np.eye(4)


def _m(m) -> np.ndarray:
    return np.array(m, float).reshape(4, 4)


def _near(a, b) -> bool:
    """The same place, as far as Blender's 32-bit numbers can say so."""
    return bool(np.abs(a - b).max() < 1e-4 + 2e-6 * np.abs(b).max())


def _was_put_back(rig) -> bool:
    """Something else (a pose, Undo's own pose) put a driven vehicle back where its drive began."""
    if not rig.trip or rig.top is None:
        return False
    now, start = _m(rig.top.matrix_basis), _m(list(rig.start))
    return _near(now, start) and not _near(now, start @ _trip(rig))


def _sync(rig) -> None:
    """The drive so far fits where the vehicle stands: put back by a pose = nothing driven; moved by hand = its start
    moves along."""
    if not rig.trip or rig.top is None:
        return
    if _was_put_back(rig):
        rig.trip, rig["gone"] = "", 0.0
        return
    now, D = _m(rig.top.matrix_basis), _trip(rig)
    if not _near(now, _m(list(rig.start)) @ D):
        rig.start = (now @ np.linalg.inv(D)).ravel().tolist()


def _put_away(rig, away: tuple) -> None:
    rig.trip, rig["gone"], rig.start = away
    rig.top.matrix_basis = Matrix((_m(list(rig.start)) @ _trip(rig)).tolist())


def drive(scene, rig, ds: float) -> None:
    """``ds`` metres forward (backward: negative) with the steering as it stands: the vehicle rolls, no wheel slides."""
    if why_not(scene, rig) or abs(ds) < 1e-9:
        return
    sp, js = spec(rig), joints_of(scene, rig)
    steer = joints.get_value(js["steer"]) if "steer" in js else 0.0
    M, rolls = V.roll_step(sp, steer, ds, joints.get_value(js["crab"]) if "crab" in js else 0.0)
    f = np.array(sp.get("frame") or np.eye(4).ravel(), float).reshape(4, 4)
    D = f @ M @ np.linalg.inv(f)
    _sync(rig)
    if not rig.trip:
        rig.start = [x for row in rig.top.matrix_basis for x in row]
    D = _trip(rig) @ D
    rig.trip = json.dumps(D.ravel().tolist())
    rig.top.matrix_basis = Matrix((_m(list(rig.start)) @ D).tolist())      # (from the start: many small steps add up exactly)
    rig["gone"] = float(rig.get("gone", 0.0)) + ds
    for k, a in rolls.items():
        if k in js:
            joints.set_value(js[k], joints.get_value(js[k]) + a * roll_sign(js[k]))


def forward_get(rig) -> float:
    return 0.0 if _was_put_back(rig) else float(rig.get("gone", 0.0))


def forward_set(rig, value: float) -> None:
    drive(rig.id_data, rig, float(value) - forward_get(rig))


def is_away(rig) -> bool:
    return bool(rig.trip) and not _was_put_back(rig)


def back_to_start(scene, rig) -> None:
    """Back where it stood before it was driven, its wheels turned back too (steering and heights stay). Moved by hand
    meanwhile: only the driving is taken back."""
    if not rig.trip:
        return
    if rig.top is not None:
        _sync(rig)
        rig.top.matrix_basis = Matrix(_m(list(rig.start)).tolist())
        for k, j in joints_of(scene, rig).items():
            if k.endswith(".roll"):
                joints.set_value(j, 0.0)
    rig.trip = ""
    rig["gone"] = 0.0


def at_rest(scene, rig) -> None:
    """Back at the start, wheels straight, every wheel at its CAD height."""
    back_to_start(scene, rig)
    for j in joints_of(scene, rig).values():
        if not j.follows:
            joints.set_value(j, 0.0)


def moved_by(scene, j) -> str:
    """What moved this joint last: '' at its CAD place, else the lead motion's or the leader's name, or "hand"."""
    if j is None or j.motion is None:
        return ""
    if j.follows:
        return j.follows
    from . import lead_motions
    v = joints.get_value(j)
    if abs(v) < 1e-7:
        return ""
    s = scene.fresing
    lib = lead_motions.lib_of(scene)
    for n in lead_motions._last(scene):
        if n not in s.lead_motions:
            continue
        want = lead_motions.values_at(s.lead_motions[n], s.lead_motions[n].position, lib)
        if j.name in want:
            return n if abs(want[j.name] - v) < 1e-4 * max(1.0, abs(v)) else "hand"
    return "hand"


# ------------------------------------------------------------------------------------------------ model update, copy, remove

def _map_keys(sp: dict, to) -> None:
    """Every part id in a text through ``to`` (id -> new id, None = gone: it leaves its list)."""
    lists = V.part_lists(sp) + [w["parts"] for w in sp.get("round") or []]
    if "left_out" in sp:
        lists.append(sp["left_out"])
    for lst in lists:
        lst[:] = [n for n in (to(k) for k in lst) if n]
    if "sig" in sp:
        sp["sig"] = {to(k): v for k, v in sp["sig"].items() if to(k)}


def after_model_update(scene, by_uid_new: dict, mapping: dict) -> list[str]:
    """The model's parts are new objects (or some are gone): every vehicle finds its parts again; one whose parts moved or
    changed is made again on them, a wheel that is gone is named."""
    out: list = []
    for uid in [r.uid for r in rigs(scene)]:
        rig = by_uid(scene, uid)
        if rig.top_uid not in mapping and by_uid_new.get(rig.top_uid) is None:
            continue                                                    # another model's
        _FOUND.pop(uid, None)
        top_uid = str(mapping.get(rig.top_uid, rig.top_uid))
        top = by_uid_new.get(top_uid)
        if top is None:
            name = rig.name
            _drop(scene, rig)
            out.append(f"Vehicle '{name}' is no longer in the model: its wheels, steering and suspension are gone too")
            continue
        rig.top, rig.top_uid = top, top_uid
        here = {_uid(o) for o in parts_below(top)}

        def to(k):
            n = str(mapping.get(k, k))
            return n if n in here else None
        try:
            out += _update_one(scene, rig, to)
        except Exception as exc:  # noqa: BLE001 - a model update never stops at a vehicle
            out.append(f"Vehicle '{by_uid(scene, uid).name}' could not be set up again on the new model: {exc}. Look at it "
                       "in Set up a vehicle")
    return out


def _drop(scene, rig) -> None:
    """A vehicle whose parts are gone: its joints that are left (Steer moves nothing itself) and its row go."""
    names = [j.name for j in joints_of(scene, rig).values() if OWN not in j.motion]
    joints.remove_many(scene, names)
    s = scene.fresing
    s.vehicle_rigs.remove(list(rigs(scene)).index(rig))
    s.vehicle_rigs_index = max(0, min(s.vehicle_rigs_index, len(s.vehicle_rigs) - 1))


def _update_one(scene, rig, to) -> list[str]:
    out: list = []
    made = is_made(rig)
    stale = is_stale(rig)
    sp = draft(rig)
    before = {(i, s): (V.wheel_words(sp, i, s), list(d["wheel"]["parts"])) for i, s, d in V.stations(sp)}
    lost = {k for k in V.all_parts(sp) if to(k) is None}
    _map_keys(sp, to)
    old_sig = sp.pop("sig", {})
    for (i, s), (words, keys) in before.items():
        if keys and all(k in lost for k in keys):
            del sp["axles"][i]["sides"][s]
            out.append(f"Vehicle '{rig.name}': the {words.lower()} wheel is not in the model any more")
    sp["round"] = [w for w in sp.get("round") or [] if w["parts"]]
    if not made:
        out += [f"Vehicle '{rig.name}': {w}" for w in V.soften(sp)]
        write(rig, sp)
        return out
    m = _load(rig.made)
    _map_keys(m, to)
    now = _signatures(rig, sp)
    moved = {k for k, v in now.items() if k not in old_sig or max(abs(a - b) for a, b in zip(v, old_sig[k])) > 5e-5}
    if not moved and not lost:
        m["sig"] = now
        rig.made = _text(m)
        sp["sig"] = now
        write(rig, sp)
        if not stale:
            rig.data = rig.made
        return out
    found = _at(rig, sp)
    for i, a in enumerate(sp["axles"]):
        beam = {k for lst in (a.get("beam") or {}).values() for k in lst}
        for s in V.sides_of(a):
            d = a["sides"][s]
            if set(d["wheel"]["parts"]) & moved or lost & set(before[(i, s)][1]):
                F.measure_wheel(found, d["wheel"])
            if (V._all_parts(d) | beam) & moved:
                F.read_points(found, sp, i, s)
        if set((a.get("beam") or {}).get("track_rod") or []) & moved:
            F.use_parts(found, sp, i, "", "track_rod", list(a["beam"]["track_rod"]))
    sw = sp.get("steering_wheel")
    if sw and set(sw["parts"]) & moved:
        F.use_parts(found, sp, 0, "", "steering_wheel", list(sw["parts"]))
    elif sw and not sw["parts"]:
        sp.pop("steering_wheel")
    out += [f"Vehicle '{rig.name}': {w}" for w in V.soften(sp)]
    write(rig, sp)
    if not sp["axles"]:
        name = rig.name
        take_off(scene, rig)
        return out + [f"Vehicle '{name}' has no wheels left: its set-up was taken off"]
    set_up(scene, rig.top, sp, rig=rig)
    if moved:
        out.append(f"Vehicle '{rig.name}': {plural(len(moved), 'part')} moved or changed, its joints were fitted again")
    return out


def for_copy(scene, names: set, joint_names: list, left: list, onto: bool = False) -> list:
    """A copy of the objects ``names``: the vehicles that come along (plain data); their joints are added to
    ``joint_names``. A vehicle that is only partly in the copy leaves its joints out, said in ``left``."""
    out = []
    for rig in rigs(scene):
        mine = [j.name for j in joints_of(scene, rig).values()]
        if not is_made(rig) or rig.top is None:
            continue
        parts = {o.name for o in parts_below(rig.top, scene) if _uid(o) in V.all_parts(spec(rig))}
        if not parts & names:
            continue
        if rig.top.name in names and parts <= names and not onto:
            joint_names += [n for n in mine if n not in joint_names]
            out.append({"uid": rig.uid, "name": rig.name, "top_uid": rig.top_uid, "data": rig.data, "made": rig.made})
        else:
            joint_names[:] = [n for n in joint_names if n not in mine]
            left.append(f"Vehicle '{rig.name}' is {'not copied: set it up on the other one' if onto else 'only partly in the copy: its wheels, steering and suspension stay behind'}")
    return out


def copy_to(scene, one_rigs: list, uids: dict, by_uid_new: dict, names_j: dict, rename=None) -> list:
    """The vehicles of a paste (``for_copy``'s data) on the copied parts: new rows, their joints tagged for them.
    ``names_j``: a joint's name -> its copy's."""
    made = []
    for r in one_rigs:
        top = by_uid_new.get(uids.get(r["top_uid"], ""))
        if top is None:
            continue
        rig = _add(scene, top, rename(r["name"]) if rename else r["name"])
        for k in ("data", "made"):
            sp = _load(r[k])
            _map_keys(sp, uids.get)
            sp["name"] = rig.name
            setattr(rig, k, _text(sp))
        _count(rig, draft(rig))
        from . import clash
        by = {_uid(o): o for o in parts_below(top)}
        for k in spec(rig).get("left_out") or ():
            if k in by:
                clash.leave_out(by[k])
        for n in names_j.values():
            j = joints.find(scene, n)
            t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
            if t.startswith(r["uid"] + ":"):
                j.motion[TAG] = f"{rig.uid}:{t.split(':', 1)[1]}"
                kind, _s, what = str(j.motion.get(SEAT) or "").partition(":")
                if kind:                                # what the user's own joint goes back on is a copy too
                    what = (names_j if kind == "joint" else uids).get(what, "")
                    j.motion[SEAT] = f"{kind}:{what}" if what else ""
                if j.couple_table:
                    joints._set_raw(j, couple_table=OWNER + rig.name)
        made.append(rig.uid)
    return made


def going(scene, names: set) -> list:
    """The vehicles whose top is among the objects ``names`` (a Remove)."""
    return [r for r in rigs(scene) if r.top is not None and r.top.name in names]


def renamed(rig) -> None:
    """Another name for the vehicle: the tables' owner is shown at each joint."""
    scene = rig.id_data
    want = unique_name(scene, rig.name.strip() or "Vehicle", skip=rig)
    if want != rig.name:
        rig["name"] = want
    for j in joints_of(scene, rig).values():
        if j.couple_table:
            joints._set_raw(j, couple_table=OWNER + rig.name)


def register():
    for h in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if forget not in h:
            h.append(forget)


def unregister():
    for h in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        while forget in h:
            h.remove(forget)
