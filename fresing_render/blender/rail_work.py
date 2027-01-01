"""0905f. Keep choices on animation bars. Reconstruct the yard at Build, never on a frame change."""
from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, StringProperty, PointerProperty

from ..core import rail_work as W, rail_keys as K, rail_pose as P
from . import build, rail_drive as T

JOBS = [
    ("COUPLE", "Couple", "Walk up to the other train, connect the screw and brake pipe"),
    ("SPLIT", "Uncouple", "Separate the train just before this vehicle"),
    ("MOVE", "Move", "Drive the current row to the chosen stop, reversing where necessary"),
    ("LOAD", "Load", "Pass a box or coil from the moving tool to this wagon"),
    ("UNLOAD", "Unload", "Pass the load from this wagon to the moving tool"),
    ("EMPTY", "Empty", "Open the hopper gates or tip the tubs and pour out the load"),
    ("OPEN", "Open doors", "Extend the steps and open only the platform side"),
    ("CLOSE", "Close doors", "Close the doors and retract the steps"),
    ("UP", "Raise pantograph", "Lift the contact strips to the wire and follow it"),
    ("DOWN", "Lower pantograph", "Fold the arms down to the roof"),
]
SIDES = [("LEFT", "Left", "Platform on the left looking towards the train's front"),
         ("RIGHT", "Right", "Platform on the right looking towards the train's front")]


def key(ob):
    return str(ob.get(build.PROP_UID) or ob.name) if ob else ""


def find(scene, uid):
    if not uid:
        return None
    return next((o for o in scene.objects if o.get(build.PROP_UID) == uid), scene.objects.get(uid))


def _changed(self, context):
    from . import animation
    animation.timing_changed(self.id_data, self)


def _settings(step):
    kw = dict(update=_changed) if step else {}
    p = {
        "rw_job": EnumProperty(name="Job", items=JOBS, description="What happens to the selected train", **kw),
        "rw_side": EnumProperty(name="Platform", items=SIDES, description="Which side faces the platform, looking along the train", **kw),
        "rw_time": FloatProperty(name="Seconds", default=2.5, min=.1, soft_max=15, description="Time for the work after coming to a stop", **kw),
        "rw_speed": FloatProperty(name="Speed (km/h)", default=15, min=.1, max=160, description="Top speed for this move. Coupling is capped at walking pace", **kw),
        "rw_track": StringProperty(name="Track", description="Track identifier of the stop, for example t1", **kw),
        "rw_metre": FloatProperty(name="Stop (m)", min=0, description="Metres from the start of that track to the leading end", **kw),
        "rw_avoid": StringProperty(name="Avoid", description="Track identifiers separated by spaces. The locomotive finds another route", **kw),
        "rw_share": FloatProperty(name="Hand over", min=0, max=1, default=.5, subtype="FACTOR", description="Moment of contact within this step, from start to finish", **kw),
    }
    for name, title, words in (("car", "Vehicle", "A vehicle of the row that moves, or the first vehicle to leave behind"),
                               ("other", "Other train", "Any vehicle of the standing train to couple to"),
                               ("cargo", "Load", "The container or coil object to transfer"),
                               ("tool", "Tool", "The crane hook, fork or spreader that carries the load")):
        p["rw_" + name] = (StringProperty(name=title, description=words, **kw) if step else
                           PointerProperty(name=title, type=bpy.types.Object, description=words))
    return p


STEP_PROPS = _settings(True)
SCENE_PROPS = _settings(False)
_PLANS = {}
_TRIPS = []


def label(b):
    text = next(t for j, t, _ in JOBS if j == b.rw_job)
    return f"{text} · {b.rw_track} {b.rw_metre:g} m" if b.rw_job == "MOVE" else f"{text} · {b.rw_car.removeprefix('vehicle ')}"


def _yard(scene):
    groups = []
    for it in T.items(scene):
        if it.own:
            continue
        cars = T.cars(scene, it)
        if not cars or len(cars) != len(it.cars):
            continue
        groups.append(W.Group(tuple(key(o) for o in cars), T.train_of(scene, it).row.t, T.read(it).at))
    return W.Yard(T.worked(scene), groups)


def _plan(y, b):
    car = b.rw_car
    if b.rw_job == "COUPLE":
        return y.couple(car, b.rw_other, b.rw_speed)
    if b.rw_job == "SPLIT":
        return y.split(car)
    if b.rw_job == "MOVE":
        return y.move(car, b.rw_track, b.rw_metre, b.rw_speed, b.rw_avoid.split(), check=False)
    g = y.of(car)
    g.stand(y.w)
    return W.Change(g, (g,))


def _run(scene, a, until=None, warnings=None):
    """Timeline order, including a trip made with Send before the first yard operation."""
    y = _yard(scene)
    for b in sorted((b for b in a.blocks if b.enabled and b.kind in {"TRAIN", "RAIL_WORK"}), key=lambda b: b.start):
        if b.kind == "TRAIN":
            it = T.get(scene, b.train)
            if it and not it.own and it.cars and not T.problem(scene, it):
                ride = T.ride_of(scene, it)
                g = y.of(key(it.cars[0].thing))
                y.groups[y.groups.index(g)] = replace(g, at=ride.place(ride.seconds))
            continue
        try:
            result = _plan(y, b)
        except (ValueError, KeyError) as exc:
            if warnings is None:
                raise
            if b == until:
                warnings.append(f"{label(b)} · {exc}")
                return None
            continue
        if b == until:
            return result
    return y


def prepare(scene, anim, b, warnings):
    _PLANS.pop(b.as_pointer(), None)
    if anim is None:
        return
    try:
        change = _run(scene, anim, b, warnings)
        if not isinstance(change, W.Change):
            return
        _PLANS[b.as_pointer()] = change
        seconds = change.ride.seconds if change.ride else 0
        b.duration = max(.04, seconds + (0 if b.rw_job == "MOVE" else b.rw_time))
    except (ValueError, KeyError) as exc:
        warnings.append(f"{label(b)} · {exc}")


def add(scene, action, car, other=None, track="", metre=0, **options):
    from . import animation, compat
    if why := compat.blocked(scene):
        raise ValueError(why)
    a = animation.active(scene)
    new = a is None
    if new:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    i = len(a.blocks)
    b = a.blocks.add()
    try:
        b.kind = "RAIL_WORK"
        b.rw_job, b.rw_car, b.rw_other = action, key(car), key(other)
        b.rw_track, b.rw_metre = track, metre
        for name, value in options.items():
            setattr(b, "rw_" + name, key(value) if name in {"tool", "cargo"} else value)
        b.start_rule = "AFTER"
        animation.resolve_times(a)
        warnings = []
        prepare(scene, a, b, warnings)
        if warnings:
            raise ValueError(warnings[0])
        a.blocks_index = i
        animation.resolve_times(a)
        return a, b
    except Exception:
        a.blocks.remove(i)
        if new:
            scene.fresing.animations.remove(len(scene.fresing.animations) - 1)
        raise


def _drive(k, b, f0, change):
    """Use the same reduction tolerances as Send. Carry tyre angles through each change of row."""
    from . import animation
    ride = change.ride
    fps = animation.fps_of(k.anim)
    frames = np.arange(max(1, round(ride.seconds * fps)) + 1)
    times = np.linspace(0, ride.seconds, len(frames))
    at, f = frames + f0, ride.on(times)
    tops = [find(k.scene, uid) for uid in change.before.ids]
    nodes = T._nodes(k.scene, tops)
    rows = k.__dict__.setdefault("rail_keys", {})
    touched = set()
    for v, ob in enumerate(tops):
        item = T.of_object(k.scene, ob)
        item.home = True
        p, A = f.body(v)
        # A parked body already leans on its springs. Ease out that offset over the first metre.
        # Solve the running gear against the corrected body so the wheels stay on the rail.
        old = k.__dict__.setdefault("yard_pose", {})
        if ob.name not in old:
            original = T.ride_of(k.scene, item).on([0.]).body(T.cars(k.scene, item).index(ob))
            old[ob.name] = original[0][0], original[1][0]
        origin, rotation = old[ob.name]
        weight = np.zeros(len(p))
        if np.linalg.norm(p[0] - origin) < .05:
            weight = np.maximum(0., 1 - np.linalg.norm(p - p[0], axis=1))
            p = p + weight[:, None] * (origin - p[0])
            A = A + weight[:, None, None] * (rotation - A[0])
        old[ob.name] = p[-1], A[-1]
        back = np.linalg.inv(T._carrier(ob))
        q, Q = T._keep(rows, ob, "QUATERNION", at, *T._seen(back, p, A), T.BODY, T.NODS)
        q, B0 = T._seen_back(back, q, Q)
        touched.add(ob.name)
        roll = f.roll(v)
        for node, (g, B) in f.under(v).items():
            part = nodes[ob.name].get(node)
            if not part:
                continue
            touched.add(part.name)
            g, B = np.einsum("nji,nj->ni", B0, g - q), np.einsum("nji,njk->nik", B0, B)
            last = [rows.get((part.name, "location", i)) for i in range(3)]
            rest = np.array([axis[1][-1] for axis in last]) if all(last) else np.array(part.location)
            if np.linalg.norm(g[0] - rest) < .02:
                g += weight[:, None] * (rest - g[0])
            if node in roll:
                angles = K.wheel(B, roll[node])
                prior = rows.get((part.name, "rotation_euler", 1))
                previous = prior[1][-1] if prior else part.rotation_euler.y
                angles[:, 1] += previous - angles[0, 1]
                T._keep(rows, part, "YXZ", at, g, angles)
            else:
                T._keep(rows, part, "QUATERNION", at, g, P.quats(B))
        k.driven.setdefault(ob.name, []).append((f0, int(at[-1]), label(b), p[-1], A[-1, :2, 0] * ride.train.vehicles[v].way))
    T.STATS.setdefault("keys", 0)
    T._lay({key_: row for key_, row in rows.items() if key_[0] in touched})
    _TRIPS.append((ride, lambda seconds: f0 + seconds * fps))
    k.last_key = max(k.last_key, int(at[-1]))
    light(tops, ride, f0, fps)
    return int(at[-1])


def light(tops, ride, f0, fps):
    from . import lamps
    from ..core.vehicles.train_frame import LAMPS
    if not ride.train.row:
        return
    for stretch in ride.stretches:
        start = f0 + round(stretch.t0 * fps)
        forward = ride.forward([stretch.t0 + 1e-5])[0] > 0
        for ob, active in zip(tops, ride.train.row.lamps(forward)):
            for o in lamps._with_glow(ob):
                for fn in {p.fn for p in lamps.lamps_of(o)} & set(LAMPS.values()):
                    prop = lamps.core.prop(fn)
                    if "rw_lights" not in o:
                        o["rw_lights"] = {}
                    if prop not in o["rw_lights"]:
                        o["rw_lights"][prop] = float(o.get(prop, 0))
                    o[prop] = active.get(fn, 0.)
                    from . import animation
                    animation._channelbag(o, "OBJECT")
                    o.keyframe_insert(data_path=f'["{prop}"]', frame=start)
                    for fc in lamps._curves(o):
                        if fc.data_path == f'["{prop}"]':
                            for pt in fc.keyframe_points:
                                pt.interpolation = "CONSTANT"


def bake(k, b, f0, f1):
    change = _PLANS.pop(b.as_pointer(), None)
    if not change:
        return
    start = _drive(k, b, f0, change) if change.ride else f0
    if change.joint:
        for g in change.after:
            light([find(k.scene, uid) for uid in g.ids], g.stand(T.worked(k.scene)), f1, 1)
    from . import rail_work_parts
    rail_work_parts.apply(k, b, change, start, f1)


def clear(scene):
    from . import rail_work_parts
    _TRIPS.clear()
    _PLANS.clear()
    rail_work_parts.clear(scene)
    for ob in scene.objects:
        if "rw_lights" in ob:
            for prop, value in ob["rw_lights"].items():
                ob[prop] = value
            del ob["rw_lights"]
