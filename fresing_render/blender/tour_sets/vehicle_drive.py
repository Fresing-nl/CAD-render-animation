"""Test tour set "vehicle_drive": the wheels turn when it drives (task 0847g) – its build and its stops.

The invented test car and test truck each drive a figure of eight painted on a yard: their front wheels steer left, then right,
every wheel rolls as far as its own way goes, the body leans out of the bends. ``set_up``, ``slip`` and ``check_drive`` are shared
with the PC check's motion.vehicle_drive and the tests."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, name_models, stop, tour_set
from .vehicle_ride import ROAD, _drive, side_camera

CAR_ANIM, TRUCK_ANIM = "Car drives an eight", "Truck drives an eight"
AT = {"car": (0.0, 0.0), "truck": (0.0, 24.0)}      # the middle of each eight …
LONG = {"car": 16.0, "truck": 26.0}                 # … from there to its far ends (m): its tightest bend is a third of it …
SPEED = {"car": 3.8, "truck": 3.7}                  # … and how fast it goes (m/s)


def eight(key: str, points: int = 24) -> list:
    """A figure of eight that starts and ends in its middle; its bends come and go evenly, as a driver steers them."""
    (x, y), a = AT[key], LONG[key]
    q = [math.pi / 2 - 2 * math.pi * i / points for i in range(points + 1)]
    return [(x + a * math.cos(t) / (1 + math.sin(t) ** 2), y + a * math.sin(t) * math.cos(t) / (1 + math.sin(t) ** 2)) for t in q]


def yard(scene, keys=("car", "truck")) -> None:
    """The yard and the eights painted on it, as meshes of their own."""
    import bpy

    def mesh(name, verts, faces, colour):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color = (*colour, 1.0)
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree is not None else None
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
        me.materials.append(m)
    mesh("Test yard", [(x, y, ROAD) for x in (-34.0, 34.0) for y in (-16.0, 42.0)], [(0, 2, 3, 1)], (0.10, 0.105, 0.11))
    verts, faces = [], []
    for key in keys:
        way = eight(key, 192)
        n = len(verts)
        for i, (x, y) in enumerate(way):
            (x0, y0), (x1, y1) = way[max(i - 1, 0)], way[min(i + 1, len(way) - 1)]
            far = math.hypot(x1 - x0, y1 - y0)
            verts += [(x + side * (y0 - y1) / far, y + side * (x1 - x0) / far, ROAD + 1e-3) for side in (0.06, -0.06)]
        faces += [(n + 2 * i + 1, n + 2 * i + 3, n + 2 * i + 2, n + 2 * i) for i in range(len(way) - 1)]
    mesh("Test yard lines", verts, faces, (0.8, 0.8, 0.78))


def set_up(scene, car, truck) -> dict:
    """Both vehicles on their wheels, each with its eight and its animation. Returns {name: animation}. How it drives is not
    said anywhere: a vehicle on its wheels drives as itself."""
    from .. import drive, ops_vehicle_rig as OPS
    out = {}
    for key, ob, name in (("car", car, CAR_ANIM), ("truck", truck, TRUCK_ANIM)):
        if ob is None:
            continue
        rig = OPS.example(scene, ob)
        rig.name = f"Test {key}"
        item = drive.add(scene, ob, eight(key), 0.0)
        item.speed = SPEED[key]
        out[key] = _drive(scene, item, name)
    return out


@tour_set("vehicle_drive", "Wheels that turn on a drive", "test_car.step", "test_truck.step", added="0.2.682", changed="0.2.691", order=267)
def build_vehicle_drive(b: Build):
    from .. import build, logic
    sc = b.scene
    _look("PRODUCT")
    roots = build.model_roots(sc)
    car = next(r for r in roots if any(o.get(build.PROP_NAME) == "Body" for o in logic.descendants(r)))
    truck = next(r for r in roots if r != car)
    name_models(car=car, truck=truck)
    car.location, truck.location = ((*AT[k], 0.0) for k in ("car", "truck"))
    yard(sc)
    _update()
    made = set_up(sc, car, truck)
    for key, eye in (("car", (-6.0, -26.0, 13.0)), ("truck", (-10.0, -24.0, 26.0))):
        side_camera(b, f"Test {key} view", eye, (*AT[key], 0.0), 28.0)
        made[key].start_shot = _shot(b, f"@vehicle_drive_{key}").name
        if key == "car":
            _shot(b, "Tour: drive the car yourself")


def slip(scene, rig, frames, hill: bool = False, rest: dict | None = None) -> dict:
    """Read from the parts as Blender moves them, wheel by wheel: {"1L": (the most its rim went further or less far than its middle went
    the way it looks, m; its way, m; the most it was dragged sideways in one picture, share of its way)}. ``rest`` = ``hubs`` read
    while the vehicle stood as drawn (else: before the first of ``frames`` was shown)."""
    import bpy
    import numpy as np
    rest = rest or hubs(rig)
    seen = {k: ([], []) for k in rest}
    dg = bpy.context.evaluated_depsgraph_get()
    for f in frames:
        scene.frame_set(int(f))
        for k, (ob, hub, _a, _r) in rest.items():
            M = np.array(ob.evaluated_get(dg).matrix_world, float)
            seen[k][0].append(M[:3, :3])
            seen[k][1].append((M @ hub)[:3])
    out = {}
    for k, (R, c) in seen.items():
        a, r = rest[k][2:]
        R, c = np.array(R), np.array(c)
        size = float(np.linalg.norm(R[0] @ a) / np.linalg.norm(a))
        axle = R @ a / (size * np.linalg.norm(a))
        ahead = np.cross(axle, [0, 0, 1.0])
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        mark = R @ np.cross(a, [0.3, 0.1, 1.0])                          # a mark on the wheel, square to its axle
        turned = np.unwrap(np.arctan2(-np.einsum("ni,ni->n", mark, np.cross(ahead, axle)), np.einsum("ni,ni->n", mark, ahead)))
        yaw = np.diff(np.unwrap(np.arctan2(ahead[:, 1], ahead[:, 0])))
        mid = ahead[1:] + ahead[:-1]
        mid /= np.linalg.norm(mid, axis=1, keepdims=True)
        ax, go = (axle[1:] + axle[:-1]) / 2, np.diff(c, axis=0)
        level = np.einsum("ni,ni->n", go, mid)
        bent = np.abs(yaw) > 1e-5
        step = np.sign(level) * np.hypot(level, go[:, 2] if hill else 0.0) * \
            np.where(bent, yaw / 2 / np.where(bent, np.sin(yaw / 2), 1.0), 1.0)
        # (a leaning wheel in a bend rolls like a cone)
        rim = np.cumsum((np.diff(turned) + yaw * ax[:, 2]) * r * size - step)
        fast = np.abs(step) > 0.02
        side = np.abs(np.einsum("ni,ni->n", go, ax))[fast] / np.abs(step)[fast]
        out[k] = (float(np.abs(rim).max()), float(np.abs(step).sum()), float(side.max(initial=0.0)))
    return out


def hubs(rig) -> dict:
    """{"1L": (a part of the wheel, its hub and its axle in that part's own coordinates, the tyre's radius)}, read as it stands now – with
    its wheels at rest, or on a drive as far as Steer, rolls and heights say."""
    import numpy as np

    from ...core import vehicle_rig as V, vehicle_roll as VL
    from .. import joints, vehicle_rig as VR
    sp, js = VR.spec(rig), VR.joints_of(rig.id_data, rig)
    parts = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    F = np.array(rig.top.matrix_world @ VR.frame(rig), float)
    plan = V.tidy(V.plan(sp))
    now = {k: joints.get_value(j) * (VR.roll_sign(j) if k.endswith(".roll") else 1.0) for k, j in js.items() if not j.follows}
    out = {}
    for i, s, d in V.stations(sp):
        ob = parts[d["wheel"]["parts"][0]]
        key = V.key(i, s, "roll")
        W = VL.carried(plan, key, now, 1)[0] @ V.turn_about(V.centre(d), V.roll_axis(d), now.get(key, 0.0))
        own = np.linalg.inv(np.array(ob.matrix_world, float)) @ F @ W
        out[V.key(i, s)] = (ob, own @ np.append(V.centre(d), 1.0), own[:3, :3] @ V.roll_axis(d), V.radius(d))
    return out


def check_drive(scene, name: str) -> str:
    """The built animation: it drives as itself, no wheel slips (read from Blender's own frames), its wheels steer both ways: the
    tour's check and the PC check's."""
    from .. import animation, drive, joints, vehicle_drive as VD, vehicle_rig as VR
    rig = next((r for r in VR.rigs(scene) if r.name == name), None)
    _check(rig is not None and VR.is_made(rig), f"'{name}' is not set up")
    item = drive.drive_of(scene, rig.top)
    _check(item is not None, f"'{name}' has no path")
    words = VD.drives_as(item, drive.read(item))
    _check(name in words, f"it drives as '{words}'")
    a = animation.active(scene)
    b = next((x for x in a.blocks if x.kind == "DRIVE" and x.drive == item.name), None)
    _check(b is not None, "the animation has no Drive step for it")
    f0 = animation.frame_of(a, b.start)
    f1 = f0 + len(drive.track_of(scene, item, animation.fps_of(a))) - 1
    keep, steer = scene.frame_current, VR.joint(scene, rig, "steer")
    turned = []
    try:
        for f in range(f0, f1 + 1, 5):
            scene.frame_set(f)
            turned.append(math.degrees(joints.get_value(steer)))
        got = slip(scene, rig, range(f0, f1 + 1))
    finally:
        scene.frame_set(keep)
    rim, way = max(v[0] / max(v[1], 1.0) for v in got.values()), min(v[1] for v in got.values())
    side = max(v[2] for v in got.values())
    _check(way > 50.0, f"a wheel rolled {way:.0f} m only")
    _check(rim < 2e-5, f"a wheel slips {rim * 1e5:.1f} mm in 100 m")
    _check(side < 0.03, f"a wheel is dragged sideways by {side * 100:.0f} % of its way")
    _check(max(turned) > 10.0 and min(turned) < -10.0, f"it steers from {min(turned):.0f}° to {max(turned):.0f}° only")
    return (f"drives as {words}: every wheel rolled {way:.0f} m or more, {rim * 1e5:.1f} mm of slip in 100 m at most, steered "
            f"{min(turned):.0f}° to {max(turned):.0f}°")


stop("vehicle_drive_car", MOTION, "vehicle_drive", "A car drives a figure of eight",
     "Press Build & play. The test car drives along the painted eight: its front wheels turn right, then left, the steering wheel with "
     "them, and every wheel rolls without slipping. Nobody set that up: a vehicle on its wheels drives as itself, as Drives as says "
     "in 4 Motion > Drive along a path. Drag a point of the path in the view and build again: the wheels follow.",
     where=places.where("FRESING_PT_drive"), animation=CAR_ANIM, play=True, since="0.2.682", models=("car",),
     check=lambda scene: check_drive(scene, "Test car"), auto="clip", order=681)

stop("vehicle_drive_truck", MOTION, "vehicle_drive", "A truck drives a figure of eight",
     "The test truck on a wider eight: its twin rear wheels follow a little inside the front ones, as a real truck's do.",
     where=places.where("FRESING_PT_drive"), animation=TRUCK_ANIM, play=True, since="0.2.682", models=("truck",),
     check=lambda scene: check_drive(scene, "Test truck"), auto="clip", order=684)


LIVE_KEYS = ((2.0, ("UP",)), (1.2, ("UP", "LEFT")), (2.4, ("UP", "RIGHT")), (0.6, ("RIGHT",)), (2.0, ("SPACE",)))


def check_live(scene, name: str) -> str:
    """Made keys drive it as somebody would: its wheels roll and steer and its body moves on its springs at once, then all is as it was:
    the tour's check and part of the PC check's."""
    import bpy
    import numpy as np

    from .. import drive, drive_live, joints, vehicle_rig as VR
    rig = next((r for r in VR.rigs(scene) if r.name == name), None)
    _check(rig is not None and VR.is_made(rig), f"'{name}' is not set up")
    item = drive.drive_of(scene, rig.top)
    _check(item is not None, f"'{name}' has no path")
    js = VR.joints_of(scene, rig)
    was = {k: joints.get_value(j) for k, j in js.items()}
    home = np.array(rig.top.matrix_basis)
    live = drive_live.Live(scene, item=item, real=True)
    try:
        _check(live.wheels is not None, "it drives without its wheels")
        dips, turned, ticks = [], [], []
        for seconds, held in LIVE_KEYS:
            ticks += drive_live.drive_with(live, ((seconds, held),))
            turned.append(math.degrees(joints.get_value(js["steer"])))
            dips.append(math.degrees(math.asin(max(min(float(live.wheels.F[2, 0]), 1.0), -1.0))))
        far = {k: joints.get_value(j) * VR.roll_sign(j) - was[k] * VR.roll_sign(j) for k, j in js.items() if k.endswith(".roll")}
        metres = live.metres
    finally:
        live.close()
    bpy.context.view_layer.update()
    _check(metres > 5.0, f"the keys drove it {metres:.1f} m only")
    _check(max(turned) > 3.0 and min(turned) < -3.0, f"its front wheels steered from {min(turned):.0f}° to {max(turned):.0f}° only")
    _check(min(far.values()) > 5.0, f"a wheel turned {math.degrees(min(far.values())):.0f}° only")
    _check(max(dips) - min(dips) > 0.1, "its body does not move on its springs")
    _check(all(joints.get_value(j) == was[k] for k, j in js.items()) and (np.array(rig.top.matrix_basis) == home).all(),
           "it does not stand as before the drive")
    return (f"made keys drove {metres:.1f} m: every wheel turned {min(far.values()) / math.tau:.1f} times or more, steered {min(turned):.0f}° to "
            f"{max(turned):.0f}°, {1000.0 * float(np.median(ticks)):.1f} ms a picture, everything back in its place")


stop("vehicle_drive_live", MOTION, "vehicle_drive", "Drive it: the wheels go with you",
     "Click the car and press Drive it yourself…. Hold the Up arrow, then Left and Right: the wheels roll, the front ones and the steering "
     "wheel turn, the body leans out of the bend and its nose dips when you press Space. Steer while it stands: the wheels turn over. "
     "Enter keeps the drive; Add to animation and Build & play show what you saw. Esc: the car and its wheels stand as before.",
     where=places.where("FRESING_PT_drive"), shot="Tour: drive the car yourself", since="0.2.691", models=("car",),
     check=lambda scene: check_live(scene, "Test car"), order=682)
