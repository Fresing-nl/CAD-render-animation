"""The example of "Sprays water" (task 0898c) on ``test_jets.step``, shared by the test tour, the PC check, the tests, the
guide's pictures and the clip: a water truck drives, its bar wets the road, its monitor swings over a container; a hand nozzle
in a stand sprays a cone; a pipe has burst."""

from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

LOOKS = {"CHASSIS": ("Dark steel", "paint_satin", "RAL 7021"), "CAB": ("Truck red", "paint_gloss", "RAL 3000"),
         "TANK": ("Truck white", "paint_gloss", "RAL 9016"), "TANK WALKWAY": ("Grey steel", "paint_satin", "RAL 7042"),
         "LAMP BAR": ("Lamp blue", "plastic_gloss", "RAL 5002"), "MONITOR BASE": ("Grey steel", "paint_satin", "RAL 7042"),
         "MONITOR BARREL": ("Truck red", "paint_gloss", "RAL 3000"), "SPRAY BAR": ("Grey steel", "paint_satin", "RAL 7042"),
         "CONTAINER": ("Container blue", "paint_satin", "RAL 5010"), "NOZZLE STAND": ("Dark steel", "paint_satin", "RAL 7021"),
         "HAND NOZZLE": ("Truck red", "paint_gloss", "RAL 3000"), "PIPE": ("Grey steel", "paint_satin", "RAL 7042")}
WINDOWS = ("CAB WINDOW FRONT", "CAB WINDOW LEFT", "CAB WINDOW RIGHT")
ANIM = "Sprays water"
DRIVE, TURN, TIP = "Drive", "Monitor turns", "Monitor tips"
PIVOT = Vector((-1.8, 0.0, 3.75))
ON, OFF, END = 0.5, 8.5, 12.0         # s: the monitor's water
FAR = 14.0                            # m the truck drives


def named(scene, name: str):
    from . import build
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"the test model test_jets.step is not imported ({name})")
    return ob


def looks(scene) -> None:
    from . import build, logic
    s = scene.fresing
    for ob in scene.objects:
        name = ob.get(build.PROP_NAME, "")
        want = LOOKS.get(name) or (("Tyres", "rubber_black", "") if name.startswith("WHEEL") else
                                   ("Window", "glass_tinted", "") if name in WINDOWS else None)
        if want and ob.get(build.PROP_KIND) == "part":
            g = logic.ensure_group(s, want[0])
            g.material, g.color = want[1], want[2]
            ob[build.PROP_GROUP] = want[0]
    logic.refresh_group_materials(scene)


def nozzles(scene) -> dict:
    """The four nozzles, in the list: {"monitor", "bar", "hand", "pipe"} -> row name (rows move when the list grows)."""
    from . import jets
    out = {}
    for key, part, kind, on in (("monitor", "MONITOR BARREL", "MONITOR", False), ("bar", "SPRAY BAR", "BAR", True),
                                ("hand", "HAND NOZZLE", "CONE", True), ("pipe", "PIPE", "BURST", True)):
        out[key] = jets.add(scene, named(scene, part), kind, on=on).key
    return out


def _block(a, kind: str, start: float, dur: float, **values):
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, start, dur
    for k, v in values.items():
        setattr(b, k, v)
    return b


def set_up(scene, film: bool = True) -> dict:
    """The whole example. ``film``: with its animation (not built)."""
    from . import joints
    looks(scene)
    bpy.context.view_layer.update()
    truck, base, barrel = (named(scene, n) for n in ("WATER TRUCK.ASM", "MONITOR BASE", "MONITOR BARREL"))
    joints.create(scene, "SLIDE", [truck], truck.matrix_world.translation.copy(), Vector((1, 0, 0)), name=DRIVE)
    joints.create(scene, "ROTATE", [base, barrel], PIVOT.copy(), Vector((0, 0, 1)), name=TURN)
    joints.create(scene, "ROTATE", [barrel], PIVOT.copy(), Vector((0, -1, 0)), name=TIP)
    out = {"nozzles": nozzles(scene), "truck": truck, "barrel": barrel}
    if film:
        s = scene.fresing
        a = s.animations.add()
        a.name, a.fps = ANIM, "25"
        s.animations_index = len(s.animations) - 1
        key = out["nozzles"]["monitor"]
        r = math.radians
        _block(a, "JOINT", 0.0, 9.0, joint=DRIVE, use_from=True, to_dist=FAR, name="The truck drives")
        _block(a, "JOINT", 0.0, 0.4, joint=TIP, use_from=True, to_angle=r(6.0), name="The monitor tips up")
        _block(a, "JOINT", 0.0, 0.4, joint=TURN, use_from=True, to_angle=r(-14.0), name="… and looks aside")
        _block(a, "JET", ON, 0.1, jet=key, jet_do="ON")
        _block(a, "JOINT", 2.0, 5.5, joint=TURN, use_from=False, from_angle=r(-14.0), to_angle=r(24.0), name="It swings over the container")
        _block(a, "JET", OFF, 0.1, jet=key, jet_do="OFF")
        a.tail = END - OFF
        out["animation"] = a
    return out


def camera(scene, name: str, eye=(8.0, -34.0, 7.0), at=(24.0, 2.0, 3.0), lens: float = 24.0):
    from . import cameras
    cam = cameras.add_camera(scene, "ISO", lens, name)
    e, t = Vector(eye), Vector(at)
    cam.matrix_world = Matrix.LocRotScale(e, (t - e).to_track_quat("-Z", "Y"), None)
    scene.camera = cam
    return cam


def seen(scene, key: str) -> dict:
    """What there is of a nozzle's water at the frame shown, as numbers: lumps, metres it reaches from the nozzle, the
    highest point, how much ground is wet (m², about)."""
    import numpy as np

    from . import jets
    out = {"lumps": 0, "far": 0.0, "top": 0.0, "wet": 0.0}
    it = jets.get(scene, key)
    o = np.array(it.nozzle.matrix_world.translation, float)
    for ob in jets._drawn(scene):
        me = ob.data
        if ob.get(jets.OF) != key or not len(me.vertices):
            continue
        role = ob[jets.DRAW].split(" ")[0]
        P = np.empty(3 * len(me.vertices), np.float32)
        me.attributes["position"].data.foreach_get("vector", P)
        P = P.reshape(-1, 3)
        if role == "drops":
            v = np.empty(3 * len(P), np.float32)
            me.attributes["fr_tone"].data.foreach_get("vector", v)
            live = v.reshape(-1, 3)[:, 1] > 0
            jet = live & (v.reshape(-1, 3)[:, 0] < 0.5)
            out["lumps"] = int(live.sum())
            if jet.any():
                out["far"] = float(np.hypot(*(P[jet] - o)[:, :2].T).max())
                out["top"] = float(P[jet, 2].max())
        elif role == "wet":
            v = np.empty(3 * len(P), np.float32)
            me.attributes["fr_wet"].data.foreach_get("vector", v)
            run = jets.run_of(scene, key)
            size = run.patches[int(ob[jets.DRAW].split(" ")[1]) - 1].size if run is not None and run.patches else 0.0
            out["wet"] += float((v.reshape(-1, 3)[:, 0] > 0.5).sum()) * size ** 2
    return out


def review(scene, shot: str):
    """1037m. One spray at a time on the same STEP. Times in seconds, axes in metres."""
    from . import jets
    example = set_up(scene, film=False)
    keys = example["nozzles"]
    mist = shot in ("calm", "wind")
    key = keys["hand" if mist else "bar" if shot == "bar" else "monitor"]
    jets.remove(scene, [it for it in jets.items(scene) if it.key != key])
    a = scene.fresing.animations.add()
    a.name, a.fps = ANIM, "25"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    box = named(scene, "CONTAINER")
    for name in ("PIPE", "HAND NOZZLE", "NOZZLE STAND", "CONTAINER", "WATER TRUCK.ASM"):
        if (name == "PIPE" or (name in ("HAND NOZZLE", "NOZZLE STAND") and not mist)
                or (name == "CONTAINER" and shot not in ("wall", "foot", "lip"))
                or (name == "WATER TRUCK.ASM" and mist)):
            ob = named(scene, name)
            for part in (ob, *ob.children_recursive):
                part.hide_render = True
                part.hide_set(True)
    if shot == "bar":
        _block(a, "JOINT", 0., 5., joint=DRIVE, use_from=True, to_dist=10., easing="LINEAR")
    elif mist:
        it = jets.get(scene, key)
        it.kind, it.name = "MIST", "Mist"
        scene.fresing.background = "SKY"
        w = scene.fresing.weather
        w.enabled = True
        w.north, w.wind_from, w.wind = 0., 90., 2. if shot == "wind" else 0.
        _block(a, "JET", .2, .1, jet=key, jet_do="ON")
        _block(a, "JET", 2.4, .1, jet=key, jet_do="OFF")
        a.tail = 3.
    else:
        wall = shot in ("wall", "foot", "lip")
        if wall:
            box.matrix_world.translation = (10.4, 5.1, 0)
        else:
            box.matrix_world.translation = (44., 22., 0)
        start, end = (41., 29.) if wall else (0., -19.)
        _block(a, "JOINT", 0., .24, joint=TIP, use_from=True, to_angle=math.radians(-8. if wall else 6.))
        _block(a, "JOINT", 0., .24, joint=TURN, use_from=True, to_angle=math.radians(start))
        _block(a, "JET", .6, .1, jet=key, jet_do="ON")
        _block(a, "JOINT", 2.35 if wall else 5., 1.1 if wall else 2., joint=TURN,
               from_angle=math.radians(start), to_angle=math.radians(end), use_from=False)
        _block(a, "JET", 5. if wall else 8., .1, jet=key, jet_do="OFF")
        a.tail = 4.5
    bpy.context.view_layer.update()
    return a, key
