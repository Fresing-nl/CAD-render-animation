"""0905f. Keep choices on animation bars. Reconstruct the yard at Build, never on a frame change."""
from __future__ import annotations

import math
from dataclasses import replace

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, StringProperty, PointerProperty

from ..core import rail_work as W, rail_keys as K, rail_pose as P
from . import build, rail_drive as T, ops_rail_drive as ops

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
    return scene.objects.get(uid) or next((o for o in scene.objects if o.get(build.PROP_UID) == uid), None)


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
_EVENTS = {}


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
    old_index = scene.fresing.animations_index
    make_load = options.pop("make_load", False)
    if new:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    i, old_block = len(a.blocks), a.blocks_index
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
        _PLANS.pop(b.as_pointer(), None)
        if make_load:
            from . import rail_work_parts
            cargo = rail_work_parts.loose(scene, car)
            b.rw_cargo = key(cargo)
            scene.fresing.rw_cargo = cargo
        a.blocks_index = i
        animation.resolve_times(a)
        return a, b
    except Exception:
        _PLANS.pop(b.as_pointer(), None)
        a.blocks.remove(i)
        if new:
            scene.fresing.animations.remove(len(scene.fresing.animations) - 1)
            scene.fresing.animations_index = old_index
        else:
            a.blocks_index = old_block
            animation.resolve_times(a)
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
    from . import rail_work_parts
    rail_work_parts.pantographs(k, ride, tops, f0, fps)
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
    _EVENTS[b.as_pointer()] = change
    start = _drive(k, b, f0, change) if change.ride else f0
    if change.joint:
        for g in change.after:
            light([find(k.scene, uid) for uid in g.ids], g.stand(T.worked(k.scene)), f1, 1)
    from . import rail_work_parts
    rail_work_parts.apply(k, b, change, start, f1)


def clear(scene):
    from . import rail_work_parts
    _TRIPS.clear()
    _EVENTS.clear()
    _PLANS.clear()
    rail_work_parts.clear(scene)
    for ob in scene.objects:
        if "rw_lights" in ob:
            for prop, value in ob["rw_lights"].items():
                ob[prop] = value
            del ob["rw_lights"]


def draw(col, scene, settings):
    step = settings != scene.fresing
    job = settings.rw_job
    col.prop(settings, "rw_job")
    for field in ("rw_car", "rw_other", "rw_cargo", "rw_tool"):
        if field == "rw_other" and job != "COUPLE":
            continue
        if field in {"rw_cargo", "rw_tool"} and job not in {"LOAD", "UNLOAD"}:
            continue
        if step:
            col.prop_search(settings, field, scene, "objects")
        else:
            col.prop(settings, field)
    if job == "MOVE":
        for field in ("rw_track", "rw_metre", "rw_avoid"):
            col.prop(settings, field)
    else:
        col.prop(settings, "rw_time")
    if job in {"MOVE", "COUPLE"}:
        col.prop(settings, "rw_speed")
    if job in {"OPEN", "CLOSE"}:
        col.prop(settings, "rw_side")
    if job in {"LOAD", "UNLOAD"}:
        col.prop(settings, "rw_share")


def panel(body, context):
    from .ui import gap, hint, split_props
    gap(body)
    body.operator("fresing.train_shunt", icon="TRACKING")
    s = context.scene.fresing
    draw(split_props(body), context.scene, s)
    if s.rw_job in {"LOAD", "UNLOAD"}:
        hint(body, context, "Leave Load empty to make a box or coil on the empty wagon. Bring the tool to its seat at hand-over.")
    elif s.rw_job == "SPLIT":
        hint(body, context, "Choose the first vehicle to leave behind.")
    elif not s.rw_car:
        hint(body, context, "Leave Vehicle empty to use the front of the selected train.")
    body.operator("fresing.train_work", icon="ADD")


def _root(scene, ob):
    item = T.of_object(scene, ob)
    if item and not item.own:
        while ob:
            if ob in T.cars(scene, item):
                return ob
            ob = ob.parent
    raise ValueError("Choose a vehicle from Trains on tracks")


class FRESING_OT_train_work(ops._Button, bpy.types.Operator):
    """Put this job after the last step. Change its place or settings in 6 Animation and press Build & play"""
    bl_idname = "fresing.train_work"
    bl_label = "Add train job"

    def do(self, scene, item):
        s = scene.fresing
        car = _root(scene, s.rw_car or (item.cars[0].thing if item.cars else None))
        other = _root(scene, s.rw_other) if s.rw_job == "COUPLE" else None
        extra = {}
        if s.rw_job in {"LOAD", "UNLOAD"}:
            if not s.rw_tool or s.rw_tool in {car, s.rw_cargo} or s.rw_cargo == car:
                raise ValueError("Choose a separate hook, fork or spreader")
            extra.update(tool=s.rw_tool, cargo=s.rw_cargo, share=s.rw_share, make_load=not s.rw_cargo)
        a, b = add(scene, s.rw_job, car, other, s.rw_track, s.rw_metre, time=s.rw_time,
                   side=s.rw_side, speed=s.rw_speed, avoid=s.rw_avoid, **extra)
        return f"{label(b)} in '{a.name}' ({b.duration:.1f} s)"


def shunt(scene, car, track, metre):
    from . import animation
    a = animation.active(scene)
    y = _run(scene, a) if a else _yard(scene)
    here = y.of(key(car))
    active = T.active(scene)
    engines = [uid for group in [here, *y.groups] for uid, v in zip(group.ids, group.train.row.cars)
               if v.sp["kind"] == "rail_loco"]
    if not engines:
        raise ValueError("Put a locomotive on the track first")
    engine = next((uid for uid in engines if uid in here.ids or T.of_object(scene, find(scene, uid)) == active), engines[0])
    jobs = y.shunt(engine, key(car), track, metre)
    previous = scene.fresing.animations_index if a else None
    n, index = (len(a.blocks), a.blocks_index) if a else (0, 0)
    try:
        for action, uid, options in jobs:
            if "other" in options:
                options["other"] = find(scene, options["other"])
            add(scene, action, find(scene, uid), **options)
    except Exception:
        if previous is not None:
            a = scene.fresing.animations[previous]
            while len(a.blocks) > n:
                a.blocks.remove(n)
            a.blocks_index = index
            animation.resolve_times(a)
        elif animation.active(scene):
            scene.fresing.animations.remove(len(scene.fresing.animations)-1)
        raise
    return len(jobs)


class _ShuntTool(ops._Tool):
    wagon = ""

    def words(self):
        return ["Click the siding where the wagon should stop" if self.wagon else "Click the wagon to leave behind"]


class FRESING_OT_train_shunt(ops._Click, bpy.types.Operator):
    """Click a wagon and where to leave it. The locomotive, stops and turnouts are worked out together. Esc cancels both clicks"""
    bl_idname = "fresing.train_shunt"
    bl_label = "Shunt a wagon…"
    WORDS = "Click the wagon, then the siding · Backspace to pick again · Esc to cancel"

    def _tool(self, context, area, region):
        return _ShuntTool(context, area, region)

    def _key(self, context, t):
        if t == "BACK_SPACE":
            self.tool.wagon, self.tool.last = "", None
            self._said(context, self.WORDS)
        return {"RUNNING_MODAL"}

    def _click(self, context, m):
        from .ops_panels import undo_step
        tl, scene = self.tool, context.scene
        if not tl.wagon:
            o, d = ops.TV.ray(tl.region, ops.V.rv3d_of(tl.area), m)
            ok, _, _, _, ob, _ = ops.hover.ray(scene, context.evaluated_depsgraph_get(), tuple(o), tuple(d))
            tl.wagon = key(_root(scene, getattr(ob, "original", ob) if ok else None))
            self._said(context, tl.words()[0])
            return {"RUNNING_MODAL"}
        if not tl.on:
            raise ValueError("Click a track for the wagon")
        count = shunt(scene, find(scene, tl.wagon), *tl.on[:2])
        ops.show(context)
        undo_step("Shunt a wagon")
        self.report({"INFO"}, f"Added {count} steps in 6 Animation. Press Build & play")
        return self._end(context, {"FINISHED"})


CLASSES = (FRESING_OT_train_work, FRESING_OT_train_shunt)


def meeting(w, first, second, ride, start, t):
    p = ride.place(t - start)
    return (f"'{first}' and '{second}' are in each other's way at {t:.1f} s. "
            f"The front of '{first}' is on {w.name(p.track)} at {p.m:.1f} m. "
            "Trains do not see each other. Let one wait or choose another track")


def conflicts(scene, anim, warnings):
    """Cut each train's time into rides and stands. A parked half stops occupying its old track when it moves."""
    events = _EVENTS.copy()
    _EVENTS.clear()
    w = T.worked(scene)
    if not w:
        return
    legs, standing = [], {}

    def record(ids, ride, a, end, parked=False):
        if end > a + .001:
            name = T.of_object(scene, find(scene, ids[0])).name
            legs.append((ids, name, ride, a, end, parked))

    for item in T.items(scene):
        if not item.cars or T.problem(scene, item):
            continue
        ids = tuple(key(ob) for ob in T.cars(scene, item))
        standing[ids] = (T.ride_of(scene, item), 0.)
    for b in sorted((b for b in anim.blocks if b.enabled and b.kind in {"TRAIN", "RAIL_WORK"}), key=lambda x: x.start):
        if b.kind == "TRAIN":
            item = T.get(scene, b.train)
            if not item or T.problem(scene, item):
                continue
            ids = tuple(key(ob) for ob in T.cars(scene, item))
            ride = T.ride_of(scene, item)
            following = {ids: ride}
        else:
            c = events.get(b.as_pointer())
            if not c or not (c.ride or c.joint):
                continue
            ids, ride = c.before.ids, c.ride
            following = {g.ids: g.stand(w) for g in c.after}
        end = b.start + (ride.seconds if ride else 0.)
        affected = {uid for group in following for uid in group}
        for old in list(standing):
            if affected.intersection(old):
                prev, at = standing.pop(old)
                if at > b.start + .05:
                    warnings.append(f"Two steps move the same vehicle at {b.start:.1f} s. Let the first finish")
                stop = end if old != ids else b.start
                record(old, prev, at, stop, True)
        if ride:
            record(ids, ride, b.start, end)
        standing.update({keys: (r, end) for keys, r in following.items()})
    for ids, (ride, start) in standing.items():
        record(ids, ride, start, math.inf, True)

    cache = {}
    def sample(i):
        if i not in cache:
            _, _, ride, at, _, parked = legs[i]
            rows = T._room(w, ride, at, stands=parked and not at, every=.2)
            cache[i] = [(at, math.inf, rows[-1][2])] if parked and rows else rows
        return cache[i]

    told = set()
    for i, (ids, name, ride, start, end, parked) in enumerate(legs):
        for j, (other, title, _, t0, t1, still) in enumerate(legs):
            # Compare motion against rest from the moving side. Also check two parked rows at time zero.
            if (parked and not still) or (parked == still and j <= i):
                continue
            pair = frozenset((ids, other))
            lo, hi = max(start, t0), min(end, t1)
            if lo >= hi or pair in told or set(ids).intersection(other):
                continue
            rows = sample(j)
            ix = 0
            for a, b, points in sample(i):
                t = max(a, lo, start)
                if t >= min(b, hi):
                    continue
                while ix+1 < len(rows) and rows[ix][1] <= t:
                    ix += 1
                if T._near(points, rows[ix][2]):
                    if name == title:
                        title = find(scene, other[0]).name
                    origin = t - (ride.seconds if start else 0.) if parked else start
                    warnings.append(meeting(w, name, title, ride, origin, t))
                    told.add(pair)
                    break


def tour_example(scene, item):
    """Uncouple and come back to the same wagon. Leave the existing trip in its own film."""
    from . import animation
    settings = scene.fresing
    old = settings.animations_index
    a = settings.animations.add()
    a.name = animation.unique_name(scene, "Fetch the wagons")
    settings.animations_index = len(settings.animations)-1
    try:
        loco, wagon = T.cars(scene, item)[:2]
        add(scene, "SPLIT", wagon)
        add(scene, "MOVE", loco, track="t1", metre=104, speed=5)
        add(scene, "COUPLE", loco, wagon)
        return animation.active(scene)
    finally:
        settings.animations_index = old


def check_example(scene):
    from . import animation
    a = animation.active(scene)
    item = T.active(scene)
    engine, wagon = T.cars(scene, item)[:2]
    frame = scene.frame_current
    def gap(f):
        scene.frame_set(f)
        return (engine.matrix_world.translation - wagon.matrix_world.translation).length
    try:
        start = gap(1)
        away = gap(animation.frame_of(a, a.blocks[-1].start)) - start
        back = gap(animation.frame_of(a, a.blocks[-1].start+a.blocks[-1].duration)) - start
        return away, abs(back)
    finally:
        scene.frame_set(frame)
