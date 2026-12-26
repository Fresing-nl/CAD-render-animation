"""The wheels turn when it drives (task 0847g): a **drive** (``drive.py``, task 0846c) of a **vehicle on its wheels** (``vehicle_rig.py``,
task 0847a). The sums: ``core/drive_car.py`` (how it steers along its way) and ``core/vehicle_roll.py`` (how far each wheel turns).

*It drives as itself.* A thing that is a vehicle on its wheels says its kind (``measures``, for ``drive.MEASURES``): the middle of the line it
turns about follows the path, its front is the vehicle's own, and ``model`` (for ``drive.MODELS``) gives it its own axles and largest
steering angle; the preset picked under "Drives as" only says how fast it goes, speeds up and steers. A path that was there before the
wheels gets them when the vehicle is set up (``adopt``).

*Its wheels.* ``turn_wheels`` is the last hook of ``drive.BAKE_HOOKS``: it reads the keys the drive and the ride over the ground (task 0847c)
made and keys Steer and every wheel's roll from them. They go on from where the step before left them; a vehicle that waits before
its drive turns its wheels over while it stands. Nothing runs while the animation plays.
"""

from __future__ import annotations

import math
import time
from dataclasses import replace

import numpy as np

from ..core import drive_car, drive_models
from ..core import vehicle_live as LV
from ..core import vehicle_ride as R
from ..core import vehicle_rig as V
from ..core import vehicle_roll as VL
from . import build, drive, joints, logic
from . import vehicle_ride as RD
from . import vehicle_tyres
from . import vehicle_rig as VR

OF_CLASS = {"CAR": "car", "TRUCK": "truck", "CRANE": "crane", "FORKLIFT": "forklift"}      # vehicle_ride's classes -> kinds
KINDS = ("glide", "car", "truck", "forklift", "crane", "tracked")
SIDEWAYS = math.radians(0.5)        # a crab angle worth a word
_MODELS: dict = {}                  # what a model was made from -> the model, or why there is none
_PLANS: dict = {}                   # a vehicle's text -> its joints' plan
STATS: dict = {}                    # what the last drive's wheels cost


# ------------------------------------------------------------------------------------------- the vehicle of a thing

def vehicle_of(scene, ob):
    """The vehicle on its wheels that the thing ``ob`` *is*, or None: a ship or a pallet with a car on it is no car."""
    rig = RD.vehicle_of(scene, ob) if ob is not None else None
    if rig is None or rig.top == ob:
        return rig
    tree = logic.cached_tree(scene)
    mine = 1 + len(tree.members(rig.top))
    return rig if 2 * mine >= len(tree.members(ob)) else None


def kind_of(rig) -> str:
    """The kind it drives as by itself; "" = it cannot steer, so it goes along like a thing without wheels."""
    sp = VR.spec(rig)
    return OF_CLASS[R.class_of(sp)] if V.steer_base(sp) > 0.05 else ""


def measures(scene, _item, ob):
    """For ``drive.MEASURES``: what follows the path is the middle of the line the vehicle turns about, on the ground."""
    rig = vehicle_of(scene, ob)
    if rig is None:
        return None
    sp = VR.spec(rig)
    M = np.linalg.inv(np.array(logic.world(ob), float)) @ np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)
    st = V.stations(sp)
    line = V.turn_line(sp)
    size = float(np.cbrt(abs(np.linalg.det(np.array(logic.world(ob), float)[:3, :3] @ M[:3, :3]))))
    foot = (max(max(abs(V.axle_x(a) - line) for a in sp["axles"] if V.sides_of(a)), 0.1) * size,
            max(max(abs(V.centre(d)[1]) for *_q, d in st), 0.1) * size)
    front = M[:3, 0] / np.linalg.norm(M[:3, 0])
    return {"front": front, "ref": (M @ np.array([line, 0.0, 0.0, 1.0]))[:3], "foot": foot, "kind": kind_of(rig)}


# ----------------------------------------------------------------------------------------------- drives as itself

def model(item, d):
    """For ``drive.MODELS``: the vehicle's own axles and largest steering angle, the rest from the preset picked."""
    like = drive_models.make(d.kind, d.preset)
    scene = item.id_data
    ob = drive.thing_of(scene, item)
    rig = vehicle_of(scene, ob)
    if rig is None or not kind_of(rig):
        return like
    key = (rig.made, rig.name, d.kind, d.preset, item.measured, tuple(round(v, 6) for v in ob.matrix_world.to_scale()))
    got = _MODELS.get(key)
    if got is None:
        try:
            got = _own(VR.spec(rig), rig.name, like, drive.measured(item), _size(rig))
        except ValueError as exc:
            got = str(exc)
        if len(_MODELS) > 40:
            _MODELS.clear()
        _MODELS[key] = got
    return like if isinstance(got, str) else got


def _size(rig) -> float:
    return float(np.cbrt(abs(np.linalg.det(np.array(logic.world(rig.top), float)[:3, :3] @ np.array(VR.frame(rig), float)[:3, :3])))) or 1.0


def _own(sp: dict, name: str, like, got: dict, size: float):
    m = drive_car.from_rig(dict(sp, name=name), like)
    ch = m.chassis
    line = ch.line
    if abs(size - 1.0) > 1e-4:
        ch = drive_car.Chassis(tuple(replace(a, x=a.x * size, track=a.track * size, r=a.r * size) for a in ch.axles), line * size)
        line *= size
    xs = [a.x for a in ch.axles]
    long, wide = max(got["size"][0], 0.1), max(got["size"][1], 0.1)
    mid = line + got["box"][0]
    hook = sp.get("coupling") if isinstance(sp.get("coupling"), dict) else {}
    at = hook.get("at")
    at = float(at[0]) * size if isinstance(at, (list, tuple)) and len(at) == 3 else None
    fifth = at if hook.get("kind") == "FIFTH_WHEEL" else None
    m = drive_car.Wheeled(replace(m.spec, chassis=ch, front=max(mid + long / 2 - max(xs), 0.0), rear=max(min(xs) - mid + long / 2, 0.0),
                                  width=wide, fifth=fifth, tow=None if fifth is not None else at), m.kind)
    most = V.curve_of(sp, V.largest_steer(sp)) / size                  # (its king pins lean: the Steer joint's own end counts)
    if 0.0 < most < m.kmax:
        m.kmax, m.rate = most, most / m.spec.lock_time
    return m


def drives_as(item, d) -> str:
    """The words of "Drives as"."""
    rig = vehicle_of(item.id_data, drive.thing_of(item.id_data, item))
    title = d.preset or drive_models.title(d.kind)
    return f"{rig.name} ({title[0].lower()}{title[1:]})" if rig is not None and d.kind in OF_CLASS.values() and kind_of(rig) else title


def adopt(scene, rig, had: bool) -> None:
    """A vehicle was set up (``vehicle_rig.AFTER_SET_UP``): a path it already has knows its wheels. Set up again, it keeps the
    kind the user picked."""
    from . import drive_dots, vessel_motion
    for item in drive.items(scene):
        ob = drive.thing_of(scene, item)
        if ob is None or vehicle_of(scene, ob) != rig:
            continue
        drive._PLANS.pop(item.name, None)
        drive_dots._LINES.pop(item.name, None)
        try:
            with vessel_motion.at_rest(scene):
                drive.measure(scene, item)
            d, kind = drive.read(item), kind_of(rig)
            if not had and d.kind == "glide" and kind:
                drive.set_kind(scene, item, kind)
            else:
                drive.changed(scene, item)
        except (ValueError, RuntimeError) as exc:                      # (a path it cannot drive stays as it was)
            VR.SAID.append(f"its path '{item.name}' still goes without wheels: {exc}")


# -------------------------------------------------------------------------------------------------- Build: the wheels

def _plan(rig) -> list:
    got = _PLANS.get(rig.made)
    if got is None:
        if len(_PLANS) > 20:
            _PLANS.clear()
        got = _PLANS[rig.made] = V.tidy(V.plan(VR.spec(rig)))
    return got


def _dense(keys: list, frames: np.ndarray) -> np.ndarray:
    """The numbers of keys at whole frames: one a picture where it drives, held between."""
    at = np.array([q[0] for q in keys], float)
    i = np.clip(np.searchsorted(at, frames, side="right") - 1, 0, len(keys) - 1)
    return np.array([q[1] for q in keys], float)[i]


def _places(k, ob, rig, frames) -> np.ndarray:
    """(n, 4, 4) the vehicle's frame at ``frames``, from the keys its thing has by now."""
    from . import vessel_motion
    with vessel_motion.at_rest(k.scene):
        P = drive._parent_world(ob)
        C = np.linalg.inv(np.array(logic.world(ob), float)) @ np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)
        rest = np.array(build.rest_basis(ob), float)
    return P @ RD._from_keyed(ob, rest, _dense(k.okeys[ob.name], frames)) @ C


def turn_wheels(k, b, item, ob, track, f0: int) -> None:
    """The hook of a drive (``drive.BAKE_HOOKS``), after the ride's: Steer and every wheel."""
    from . import animation
    scene, label = k.scene, animation.block_label(b)
    rigs = RD.vehicles_of(scene, ob)
    if not rigs or not len(track):
        return
    if len(rigs) > 1:
        k.warnings.append(f"'{label}': {len(rigs)} vehicles go along in one: their wheels do not turn. Give each a path of its own")
        return
    rig = vehicle_of(scene, ob)
    if rig is None:                                                    # it is carried
        return
    t0 = time.perf_counter()
    sp, js, fps = VR.spec(rig), VR.joints_of(scene, rig), animation.fps_of(k.anim)
    if VR.incomplete(scene, rig):
        k.warnings.append(f"'{label}': a joint of '{rig.name}' was removed, so not all its wheels turn: press Set it up again")
    last = f0 + len(track) - 1
    steer, start = _steering(k, item, rig, sp, js, track, f0, fps, label)
    end = max(int(k.okeys[ob.name][-1][0]), last)                     # (its body may still come to rest after the drive)
    frames = np.arange(start, end + 1)
    # (while its wheels are turned over it stands where the drive begins: a jump to there rolls nothing)
    G = _places(k, ob, rig, np.maximum(frames, f0))
    values = {key: _dense(k.jkeys[j.name], np.maximum(frames, f0)) for key, j in js.items() if key.endswith(".travel") and j.name in k.jkeys}
    values.update({key: joints.get_value(j) for key, j in js.items() if key.endswith(".travel") and key not in values})
    if steer is not None:
        values.update(steer=np.r_[steer, np.repeat(steer[-1], end - last)])
    elif "steer" in js:
        values["steer"] = joints.get_value(js["steer"])
    if "crab" in js:                                                   # (keyed by _steering for as long as Steer is)
        values["crab"] = _dense(k.jkeys[js["crab"].name], np.maximum(frames, start)) if js["crab"].name in k.jkeys else joints.get_value(js["crab"])
    plan = _plan(rig)
    for i, s, d in V.stations(sp):
        key = V.key(i, s, "roll")
        j = js.get(key)
        if j is None or j.follows:
            continue
        q = VL.rolled(G, plan, key, values, vehicle_tyres.rolling(k, scene, rig, V.key(i, s), V.radius(d))) * VR.roll_sign(j) + k.jstate.get(j.name, 0.0)
        RD._travel_keys(k, j, label, start, q, last - start + 1, end - last)
    _said(k, rig, js, label, f0, last)
    STATS.update(seconds=time.perf_counter() - t0, frames=len(frames))


def _steering(k, item, rig, sp, js, track, f0: int, fps: float, label: str) -> tuple:
    """Keys the Steer joint; (its values from the first frame they are for, that frame). None = nothing steers it."""
    j = js.get("steer")
    if j is None or j.follows or V.steer_base(sp) < 1e-6:
        return None, f0
    scene, ob = k.scene, drive.thing_of(k.scene, item)
    m = drive.model_of(item)
    slips = not isinstance(m, drive_car.Wheeled)
    if slips:                                                          # a thing without wheels, a tracked machine: its own axles all the same
        kind = kind_of(rig) or "car"
        try:
            m = _own(sp, rig.name, drive_models.make(kind, ""), drive.measured(item), _size(rig))
        except ValueError:
            return None, f0
        k.warnings.append(f"'{label}' goes as '{drive_models.title(drive.read(item).kind)}': where that turns or slides as no wheels can, the wheels of "
                          f"'{rig.name}' slip. Pick a {drive_models.title(kind).lower()} under Drives as")
    d = drive.read(item)
    W = drive_car.wheels(m, track, d.as_driven)
    if slips and d.as_driven:                                          # (as they were seen while it was driven, task 0916b)
        W.bend, W.crab = LV.chased(track, m)
    W.bend, W.crab = LV.stood(d.extra, track.t, np.hypot(track.u, track.v), W.bend, W.crab, m.kmax)      # (0916b)
    k.warnings += [f"'{label}': {t}" for t in W.notes]
    side, over = np.abs(W.crab) > SIDEWAYS, js.get("crab")             # task 0847f: all its wheels the same way
    if over is not None and over.follows:
        over = None
    if side.any() and over is None:
        k.warnings.append(f"'{label}': from {track.t[int(np.argmax(side))] - track.t[0]:.1f} s '{rig.name}' goes sideways (crab steering), and its wheels cannot all "
                          "turn the same way: they slide there")
    hand = -1.0 if np.linalg.det(np.array(logic.world(rig.top), float)[:3, :3] @ np.array(VR.frame(rig), float)[:3, :3]) < 0 else 1.0
    most = V.largest_steer(sp)
    v = np.clip(np.arctan(W.bend * hand * _size(rig) * V.steer_base(sp)), -most, most)
    slant = np.clip(W.crab * hand, -V.crab_most(sp), V.crab_most(sp)) if over is not None else np.zeros(len(v))
    # it waits before this drive: it turns its wheels over while it stands
    now = float(k.jstate.get(j.name, 0.0))
    free = max(1, int(k.busy_until.get(j.name, 1)), *(int(q[1]) for q in k.driven.get(ob.name, ())[:-1]))
    need = abs(math.tan(v[0]) - math.tan(now)) / V.steer_base(sp) / (m.rate * _size(rig))
    askew = float(k.jstate.get(over.name, 0.0)) if over is not None else 0.0
    if over is not None:
        free = max(free, int(k.busy_until.get(over.name, 1)))
        need = max(need, abs(slant[0] - askew) / max(V.crab_most(sp), 1e-6) * m.spec.crab_time)
    start = min(f0, max(free, f0 - int(math.ceil(need * fps))))
    if need > (f0 - start) / fps + 0.25 and f0 > 1:
        k.warnings.append(f"'{label}': the wheels of '{rig.name}' have to be turned over before it starts: let it wait {math.ceil(need * 10) / 10:.1f} s there")
    n = f0 - start
    v = np.r_[now + (v[0] - now) * np.arange(n) / max(n, 1), v]
    drive.joint_keys(k, j, label, start, v)
    if over is not None and (side.any() or abs(askew) > 1e-6):
        drive.joint_keys(k, over, label, start, np.r_[askew + (slant[0] - askew) * np.arange(n) / max(n, 1), slant])
    return v, start


def _said(k, rig, js, label: str, f0: int, last: int) -> None:
    """A step that starts during the drive and moves its steering or a wheel as well: Build names the two."""
    from . import animation, lead_motions
    names = {j.name for key, j in js.items() if key in ("steer", "crab") or key.endswith(".roll")}
    for x in k.anim.blocks:
        a = animation.frame_of(k.anim, x.start)
        if not x.enabled or not f0 <= a < last or x.kind == "DRIVE":
            continue
        both = sorted(names & lead_motions._moves(k.scene, x))
        if both:
            other = animation.block_label(x)
            what = f"'{both[0]}'" + (f" and {len(both) - 1} more" if len(both) > 1 else "")
            k.warnings.append(f"'{label}' and '{other}' both move {what} at the same time")


def register() -> None:
    drive.MEASURES.append(measures) if measures not in drive.MEASURES else None
    for kind in OF_CLASS.values():
        drive.MODELS.setdefault(kind, model)
    for kind in KINDS:
        fns = drive.BAKE_HOOKS.setdefault(kind, [])
        if turn_wheels not in fns:
            fns.append(turn_wheels)
    if adopt not in VR.AFTER_SET_UP:
        VR.AFTER_SET_UP.append(adopt)


def unregister() -> None:
    if measures in drive.MEASURES:
        drive.MEASURES.remove(measures)
    for kind in OF_CLASS.values():
        if drive.MODELS.get(kind) is model:
            del drive.MODELS[kind]
    for kind in KINDS:
        if turn_wheels in drive.BAKE_HOOKS.get(kind, ()):
            drive.BAKE_HOOKS[kind].remove(turn_wheels)
    if adopt in VR.AFTER_SET_UP:
        VR.AFTER_SET_UP.remove(adopt)
    _MODELS.clear()
    _PLANS.clear()
