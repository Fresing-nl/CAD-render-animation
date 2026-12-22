"""The lamps' test bench (task 0836a): plain boxes with every kind of lamp – a truck, a trailer behind it, a van and a
small ship. For the tests, the test tour, the PC check and the pictures; no real vehicle, no real sizes to rely on.

The boxes are props of the app's own ("cnc": outside the CAD tree). ``truck`` … return the model's root."""

from __future__ import annotations

import bpy
from mathutils import Matrix

from ..core import lamps as core
from ..core.lamps import Lamp
from . import lamps

TAG = "fr_lamp_bench"
F, B, UP = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)


def _paint(name: str, colour, rough=0.4, coat=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        p = m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (*colour, 1.0)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Coat Weight"].default_value = coat
        m.diffuse_color = (*colour, 1.0)
    return m


def _boxes(name: str, rows, mats):
    """One mesh from boxes (x0, x1, y0, y1, z0, z1, material number)."""
    pts, faces, mi = [], [], []
    for x0, x1, y0, y1, z0, z1, k in rows:
        o = len(pts)
        pts += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(o + i for i in f))
            mi.append(k)
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], faces)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mi)
    me.update()
    return me


def _pairs(rows) -> list:
    out = []
    for p in rows:
        out += [p, core.mirrored(p)]
    return out


def _on(rows) -> list:
    return [core.on_surface(p) for p in rows]


def truck_lamps() -> list:
    """A tractor: 6.0 m long, 2.5 m wide, 3.6 m high, its front at x = 0."""
    y = 1.0
    two = [Lamp("dipped.L", "dipped", (0.0, 0.92, 0.75), F, 0.17, 0.17),
            Lamp("main.L", "main", (0.0, 0.70, 0.75), F, 0.15, 0.15),
            Lamp("daytime.L", "daytime", (0.0, 0.81, 0.90), F, 0.40, 0.035, round=False),
            Lamp("position.L", "front_position", (0.0, 0.81, 0.61), F, 0.30, 0.03, round=False),
            Lamp("indicator.L", "indicator", (0.0, 1.10, 0.75), F, 0.10, 0.20, round=False),
            Lamp("front_fog.L", "front_fog", (0.0, 0.90, 0.42), F, 0.12, 0.12),
            Lamp("outline.L", "outline_front", (0.0, 1.05, 3.45), F, 0.10, 0.05, round=False),
            Lamp("side_indicator.L", "indicator", (-0.35, 1.25, 1.05), (0, 1, 0), 0.10, 0.05, round=False),
            Lamp("side_marker_1.L", "side_marker", (-2.6, 1.25, 0.85), (0, 1, 0), 0.11, 0.04, round=False),
            Lamp("side_marker_2.L", "side_marker", (-5.1, 1.25, 0.85), (0, 1, 0), 0.11, 0.04, round=False),
            Lamp("tail.L", "tail", (-6.0, y, 0.80), B, 0.13, 0.13, round=False),
            Lamp("stop.L", "stop", (-6.0, y - 0.15, 0.80), B, 0.13, 0.13, round=False),
            Lamp("rear_indicator.L", "indicator", (-6.0, y + 0.15, 0.80), B, 0.13, 0.13, round=False),
            Lamp("reversing.L", "reversing", (-6.0, y - 0.30, 0.80), B, 0.13, 0.13, round=False),
            Lamp("rear_reflector.L", "reflector_red", (-6.0, y, 0.66), B, 0.16, 0.06, round=False),
            Lamp("rear_work.L", "work", (-1.72, 0.85, 3.30), B, 0.16, 0.11, round=False),
            Lamp("beacon.L", "beacon", (-0.6, 0.85, 3.60), F, 0.15, 0.17)]
    two = [core.replace(p, function="left") if p.kind == "indicator" else p for p in two]
    return _on(_pairs(two) + [
        Lamp("rear_fog", "rear_fog", (-6.0, 0.45, 0.80), B, 0.13, 0.13, round=False),
        Lamp("plate_lamp", "plate", (-6.03, 0.0, 0.72), (0.35, 0.0, -1.0), 0.10, 0.03, round=False),
        Lamp("cab", "cab", (-0.9, 0.0, 3.25), (0, 0, -1), 0.20, 0.08, round=False)])


def trailer_lamps() -> list:
    """A box trailer: 10 m long, 2.55 m wide, 4.0 m high, its front at x = 0."""
    two = [Lamp("tail.L", "tail", (-10.0, 0.86, 1.0), B, 0.13, 0.13),
           Lamp("stop.L", "stop", (-10.0, 0.70, 1.0), B, 0.13, 0.13),
           Lamp("indicator.L", "indicator", (-10.0, 1.02, 1.0), B, 0.13, 0.13, function="left"),
           Lamp("outline.L", "outline_rear", (-10.0, 1.15, 3.85), B, 0.05, 0.12, round=False),
           Lamp("triangle.L", "reflector_red", (-10.0, 1.02, 0.80), B, 0.15, 0.15),
           Lamp("tape_top.L", "tape_red", (-10.0, 0.62, 3.93), B, 1.15, 0.05, round=False),
           Lamp("tape_edge.L", "tape_red", (-10.0, 1.235, 2.55), B, 0.05, 2.5, round=False)]
    for i in range(4):
        two.append(Lamp(f"side_{i}.L", "side_marker", (-0.6 - 2.8 * i, 1.275, 1.05), (0, 1, 0), 0.11, 0.04, round=False))
        two.append(Lamp(f"reflex_{i}.L", "reflector_amber", (-1.5 - 2.6 * i, 1.275, 1.05), (0, 1, 0), 0.09, 0.05,
                        round=False))
        two.append(Lamp(f"tape_{i}.L", "tape_white", (-1.3 - 2.45 * i, 1.275, 1.25), (0, 1, 0), 2.3, 0.05, round=False))
    return _on(_pairs(two) + [Lamp("tape_low", "tape_red", (-10.0, 0.0, 1.25), B, 2.3, 0.05, round=False)])


def van_lamps() -> list:
    """A van: 5.4 m long, 2.0 m wide, 2.5 m high, its front at x = 0; the white and yellow reflectors are here."""
    two = [Lamp("dipped.L", "dipped", (0.0, 0.78, 0.80), F, 0.22, 0.14, round=False),
           Lamp("daytime.L", "daytime", (0.0, 0.78, 0.93), F, 0.24, 0.025, round=False),
           Lamp("position.L", "front_position", (0.0, 0.60, 0.80), F, 0.05, 0.10, round=False),
           Lamp("indicator.L", "indicator", (0.0, 0.94, 0.80), F, 0.07, 0.14, round=False, function="left"),
           Lamp("tail.L", "tail", (-5.4, 0.93, 1.20), B, 0.09, 0.22, round=False),
           Lamp("stop.L", "stop", (-5.4, 0.93, 0.97), B, 0.09, 0.18, round=False),
           Lamp("rear_indicator.L", "indicator", (-5.4, 0.93, 0.80), B, 0.09, 0.12, round=False, function="left"),
           Lamp("white_reflector.L", "reflector_white", (0.0, 0.70, 0.45), F, 0.10, 0.04, round=False),
           Lamp("yellow_tape.L", "tape_yellow", (-3.2, 1.0, 0.70), (0, 1, 0), 3.4, 0.05, round=False)]
    return _on(_pairs(two))


def ship_lamps() -> list:
    """A small ship: 26 m long, 7 m wide, its bow towards +x, deck at 2.5 m, a house aft with a mast."""
    out = [Lamp("masthead", "masthead", (-5.0, 0.0, 12.0), F, 0.28, 0.32),
           Lamp("side.L", "side_red", (-3.0, 2.6, 7.6), F, 0.26, 0.30),
           Lamp("side.R", "side_green", (-3.0, -2.6, 7.6), F, 0.26, 0.30),
           Lamp("stern", "stern", (-12.9, 0.0, 4.4), B, 0.26, 0.30),
           Lamp("towing", "towing", (-12.9, 0.0, 5.0), B, 0.26, 0.30),
           Lamp("masthead_tow", "masthead", (-5.0, 0.0, 10.0), F, 0.28, 0.32, function="tow"),   # 24(a): two when towing
           Lamp("anchor", "round_white", (-5.0, 0.0, 13.0), F, 0.26, 0.30),
           Lamp("ram_top", "round_red", (-5.0, 0.7, 11.4), F, 0.26, 0.30),
           Lamp("ram_middle", "round_white", (-5.0, 0.7, 10.4), F, 0.26, 0.30, function="ram"),
           Lamp("ram_bottom", "round_red", (-5.0, 0.7, 9.4), F, 0.26, 0.30),
           Lamp("nuc_top", "round_red", (-5.0, -0.7, 11.4), F, 0.26, 0.30, function="nuc"),
           Lamp("nuc_bottom", "round_red", (-5.0, -0.7, 9.4), F, 0.26, 0.30, function="nuc"),
           Lamp("fishing", "round_green", (-5.0, 0.0, 9.0), F, 0.26, 0.30, function="search"),
           Lamp("search", "search", (-3.4, 0.0, 8.2), (0.985, 0.0, -0.17), 0.45, 0.45),
           Lamp("deck.L", "deck_flood", (-3.0, 2.0, 7.0), F, 0.40, 0.28, round=False),
           Lamp("deck.R", "deck_flood", (-3.0, -2.0, 7.0), F, 0.40, 0.28, round=False)]
    n = 0
    for z in (3.9, 6.0):
        for x in (-4.4, -6.2, -8.0, -9.8):
            for y in (2.8, -2.8):
                n += 1
                out.append(Lamp(f"window_{n}", "window", (x, y, z), (0, 1 if y > 0 else -1, 0), 0.9, 0.7, round=False))
    for y in (-1.8, -0.6, 0.6, 1.8):
        n += 1
        out.append(Lamp(f"window_{n}", "window", (-3.0, y, 6.2), F, 0.9, 0.8, round=False))
    return _on(out)


def _model(scene, name: str, rows, mats, lamp_list, level: str):
    """A box model: its body, and its lamps as a mesh of their own below it."""
    key = f"FR bench {name} {level}"
    body = bpy.data.meshes.get(f"{key} body") or _boxes(f"{key} body", rows, mats)
    glass = bpy.data.meshes.get(f"{key} lamps") or lamps.mesh_of(f"{key} lamps", lamp_list, level)
    root = bpy.data.objects.new(f"FR bench {name}", body)
    ob = bpy.data.objects.new(f"FR bench {name} lamps", glass)
    ob.parent = root
    for o in (root, ob):
        o["fr_kind"], o[TAG] = lamps.HELPER_KIND, name
        scene.collection.objects.link(o)
    return root


def truck(scene, level: str = "near", colour=(0.05, 0.16, 0.42)):
    m = [_paint(f"FR bench paint {colour}", colour, 0.35, 0.8), _paint("FR bench dark", (0.02, 0.02, 0.022), 0.6),
         _paint("FR bench pane", (0.01, 0.012, 0.014), 0.05), _paint("FR bench plate", (0.75, 0.74, 0.70), 0.4)]
    rows = [(-1.7, -0.01, -1.25, 1.25, 1.0, 3.6, 0), (-1.75, -0.01, -1.24, 1.24, 0.30, 1.0, 1),
            (-0.10, 0.0, -1.10, 1.10, 1.85, 2.75, 2), (-5.99, -1.7, -0.45, 0.45, 0.65, 0.95, 1),
            (-5.99, -5.85, -1.22, 1.22, 0.60, 0.95, 1), (-6.0, -5.99, -0.26, 0.26, 0.60, 0.71, 3)]
    for x in (-1.0, -4.5):
        rows += [(x - 0.5, x + 0.5, s * 1.08 - 0.15, s * 1.08 + 0.15, 0.0, 1.0, 1) for s in (1, -1)]
    return _model(scene, f"truck {colour}", rows, m, truck_lamps(), level)


def trailer(scene, level: str = "near"):
    m = [_paint("FR bench white", (0.72, 0.73, 0.72), 0.45), _paint("FR bench dark", (0.02, 0.02, 0.022), 0.6)]
    rows = [(-9.99, 0.0, -1.27, 1.27, 1.15, 4.0, 0), (-9.99, 0.0, -1.27, 1.27, 0.95, 1.15, 1),
            (-9.99, -9.85, -1.2, 1.2, 0.62, 1.12, 1)]
    for x in (-6.6, -7.9, -9.2):
        rows += [(x - 0.5, x + 0.5, s * 1.08 - 0.15, s * 1.08 + 0.15, 0.0, 0.95, 1) for s in (1, -1)]
    return _model(scene, "trailer", rows, m, trailer_lamps(), level)


def van(scene, level: str = "near", colour=(0.66, 0.67, 0.66)):
    m = [_paint(f"FR bench paint {colour}", colour, 0.35, 0.8), _paint("FR bench dark", (0.02, 0.02, 0.022), 0.6),
         _paint("FR bench pane", (0.01, 0.012, 0.014), 0.05)]
    rows = [(-5.39, -1.1, -0.99, 0.99, 0.55, 2.5, 0), (-1.1, -0.01, -0.99, 0.99, 0.55, 1.25, 0),
            (-1.12, -1.09, -0.85, 0.85, 1.35, 2.2, 2), (-5.38, -0.02, -0.98, 0.98, 0.32, 0.55, 1)]
    for x in (-0.95, -4.3):
        rows += [(x - 0.35, x + 0.35, s * 0.88 - 0.11, s * 0.88 + 0.11, 0.0, 0.70, 1) for s in (1, -1)]
    return _model(scene, f"van {colour}", rows, m, van_lamps(), level)


def ship(scene, level: str = "near"):
    m = [_paint("FR bench hull", (0.03, 0.06, 0.12), 0.45), _paint("FR bench cream", (0.68, 0.65, 0.56), 0.5),
         _paint("FR bench deck", (0.10, 0.19, 0.13), 0.7)]
    rows = [(-13.0, 13.0, -3.5, 3.5, 0.0, 2.4, 0), (-12.8, 12.8, -3.3, 3.3, 2.4, 2.5, 2),
            (-11.0, -3.01, -2.79, 2.79, 2.5, 7.3, 1), (-5.08, -4.92, -0.08, 0.08, 7.3, 13.2, 1),
            (-5.05, -4.95, -0.8, 0.8, 9.9, 9.98, 1), (-5.05, -4.95, -0.8, 0.8, 8.9, 8.98, 1),
            (-13.0, -12.95, -0.05, 0.05, 2.5, 5.2, 1), (-3.2, -2.8, -2.8, 2.8, 7.3, 7.42, 1)]
    return _model(scene, "ship", rows, m, ship_lamps(), level)


def place(root, x: float = 0.0, y: float = 0.0, turn: float = 0.0, z: float = 0.0):
    import math
    root.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    return root


CAMERA = "Tour vehicle lamps"


def yard(scene):
    """A concrete yard under the vehicles: light on dark grass would hardly show."""
    m = [_paint("FR bench concrete", (0.20, 0.195, 0.185), 0.8)]
    ob = bpy.data.objects.new("FR bench yard", _boxes("FR bench yard", [(-14.0, 30.0, -17.0, -5.0, -0.2, 0.012, 0)], m))
    ob["fr_kind"], ob[TAG] = lamps.HELPER_KIND, "yard"
    scene.collection.objects.link(ob)
    return ob


def set_up_test(scene, state: str = "DRIVING"):
    """A truck with its trailer and a van beside the model, at night: the test tour, the PC check and the tests share
    it. Returns (truck, trailer, van)."""
    from . import weather
    s = scene.fresing
    s.background = "SKY"
    s.weather.enabled = True
    weather.use_preset(scene, "NIGHT_SHIFT")
    s.weather.floodlights, s.weather.wet = "OFF", 0.0
    yard(scene)
    # (at rest: the two vehicles a lane apart, their noses 6 m from each other, clear of the test crane)
    got = place(truck(scene), 3.0, -9.0), place(trailer(scene), 0.4, -9.0), place(van(scene), 9.0, -13.0)
    for ob, st, seed in zip(got, (state, state, "HAZARD"), (0.0, 0.0, 0.37)):
        lamps.add(scene, ob, st, seed=seed, lights=False)
    cam = scene.objects.get(CAMERA)
    if cam is None:
        cam = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
        scene.collection.objects.link(cam)
    cam.data.lens = 32.0
    cam.data.clip_end = 2000.0
    from mathutils import Vector
    at, to = Vector((24.0, -4.5, 3.4)), Vector((3.0, -10.6, 0.7))
    cam.matrix_world = Matrix.Translation(at) @ (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    lamps.refresh(scene)
    return got


def web_objects(scene) -> list:
    """The bench on the 3D page: its boxes with their lamps."""
    return [o for o in scene.objects if TAG in o and o.type == "MESH"]


WEB_PARTS = web_objects
