"""Render with the same meshes, looks and colour management as the garden sheets.

Run with bpy from the repository root. Pass individual ids to rebuild just their
pictures, or 'street' for the grouped comparison.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "1015_page" / "c"))
from sheet import GT, G, camera, ground, render, sky


def start(sun):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    sky(scene, 39, -38, 0.32)
    if not sun:
        for node in scene.world.node_tree.nodes:
            if node.type == "TEX_SKY":
                node.sun_disc = False
                node.air_density = 1.7
            if node.type == "BACKGROUND":
                node.inputs[1].default_value = 0.17
    ground("hard", z=-0.001)
    return scene


EXTRAS = {
    "tram": ("shelter", {"line": "tram", "country": "DE", "style": "flat"}),
    "paper": ("recycling", {"style": "slope", "waste": "paper", "colour": "blue"}),
    "clothes": ("recycling", {"style": "round", "waste": "clothes", "colour": "yellow"}),
    "fallen_bike": ("bicycle", {"style": "electric", "pose": "lie"}),
    "fallen_scooter": ("street_scooter", {"style": "seat", "pose": "lie"}),
}


def street(sun):
    """Fifteen pieces, including the same bench at two ages in the same light."""
    scene = start(sun)
    road = ground("grey", z=-0.0001, box=(-35, -18, 35, -1.62))
    road.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.79
    items = [
        ("shelter", -4.5, 2.45, 0, {"line": "tram", "colour": "dark_green"}),
        ("lamp", -2.29, 2.7, 0, {"style": "old"}),
        ("kiosk", -0.24, 2.9, 0, {"style": "gable", "colour": "teal"}),
        ("market_stall", 3.2, 2.83, -5, {}),
        ("poster", 5.37, 2.25, -24, {}),
        ("street_bench", -0.99, 0.03, 0, {"wear": 0.02}),
        ("street_bench", 1.14, 0.03, 0, {"wear": 0.71}),
        ("stop_bin", 2.58, 0.12, 0, {"style": "cage"}),
        ("bicycle", 4.65, 0.21, -19, {"colour": "red"}),
        ("street_scooter", 3.38, -0.77, -16, {"pose": "lie"}),
        ("bollard", -5.75, -1.32, 0, {"style": "cast"}),
        ("bollard", -3.48, -1.32, 0, {"style": "cast"}),
        ("cycle_stand", -3.47, 0.144, 0, {}),
        ("drain", -1.64, -1.88, 0, {}),
        ("manhole", 4.18, -2.81, 0, {}),
    ]
    for i, (name, x, y, angle, params) in enumerate(items):
        a = G.ask(name, **{"wear": 0.24, "number": i, **params})
        GT.set_level(GT.add(scene, a, (x, y, 0), angle), "NEAR")
    camera(scene, (5.2, -14.5, 5.01), (0, 0.91, 1.10), 36)
    label = "sun" if sun else "overcast"
    render(scene, str(HERE / f"street-{label}.jpg"), (1600, 970), 5)


def portrait(key, close):
    name, params = EXTRAS.get(key, (key, {}))
    scene = start(close)
    a = G.ask(name, wear=0.05 if close else 0.55, **params)
    info = G.info(a)
    w, depth, _ = a["size"]
    h = info.height
    ob = GT.add(scene, a)
    GT.set_level(ob, "CLOSE" if close else "NEAR")
    dist = 1 if close else 4
    # Look at the fittings of long and tall pieces, the whole of small ones.
    centre = Vector((0, 0, h * 0.49))
    if close:
        centre.z = {
            "shelter": 1.44,
            "stop_flag": 2.45,
            "name": 2.45,
            "speed": 2.45,
            "parking": 2.32,
            "direction": 2.44,
            "traffic_light": 2.6,
            "lamp": h - 0.32,
            "timetable": 1.45,
            "guard_rail": 0.51,
            "poster": 1.33,
            "board": 1.38,
            "parking_meter": 1.27,
        }.get(name, centre.z)
        centre.x = {"lamp": 0.84, "shelter": 0.87, "street_bench": 0.44, "guard_rail": 1, "street_skip": 0.95}.get(name, 0)
        centre.y = -depth * 0.44 if depth > 0.3 and h > 0.18 else 0
    slope = 57 if h < 0.18 or params.get("pose") == "lie" else 26 if h < 1.15 else 12
    if close and name in ("kiosk", "market_stall", "site_hut"):
        centre.z, centre.y = 1.29, {"kiosk": -1.08, "market_stall": -0.68, "site_hut": -1.0}[name]
    if close and name in ("underground_bin", "recycling"):
        centre.z, centre.y = h - 0.44, -0.41 if name == "underground_bin" else -0.57
    if close and name == "lowered_kerb":
        slope, centre.x = 16, 0.81
    az, el = map(math.radians, (9 if name in ("board", "poster", "timetable", "stop_flag") else 24, slope))
    handlebars = close and key == "street_scooter"
    if handlebars:
        centre = Vector((0.26, 0, 1.04))
        az, el = map(math.radians, (-71, 33))
    eye = centre + dist * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    span = max(w + 0.42 * depth, h + depth * 0.45, depth)
    if close:
        span = max(0.56, min(1.48, span))
    if handlebars:
        span = 0.63
    if close and name in ("poster", "board"):
        span = 1.99
    if not close and name in ("kiosk", "market_stall", "site_hut"):
        span *= 1.13
    if not close and name == "lamp":
        span *= 1.22
    lens = min(185, 29 * dist / span)
    camera(scene, eye, centre, lens)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    render(scene, str(HERE / f"{key}-{dist}.jpg"), (800, 800), 2)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        if key == "street":
            street(True)
            street(False)
            continue
        for detail in (True, False):
            portrait(key, detail)
        pair = Image.new("RGB", (1600, 800))
        for left, distance in ((0, 1), (800, 4)):
            path = HERE / f"{key}-{distance}.jpg"
            with Image.open(path) as panel:
                pair.paste(panel, (left, 0))
            path.unlink()
        pair.save(HERE / f"{key}.jpg", quality=94)
        print(key, flush=True)
