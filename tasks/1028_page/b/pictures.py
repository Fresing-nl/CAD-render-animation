"""Run with the project's bpy Python, followed by IDs. Use 'scene' for the group."""

import math
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "1015_page" / "c"))
import sheet
from sheet import GT, G


def start(sun, on):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    if sun:
        sheet.sky(scene, 32, -40)
    else:
        scene.world = bpy.data.worlds.new("Cloud")
        scene.world.color = (0.65, 0.71, 0.83)
        bg = scene.world.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.82, 0.88, 1, 1)
        bg.inputs[1].default_value = 0.84
        light = bpy.data.lights.new("Softbox", "AREA")
        light.size, light.energy = 10, 1000
        ob = bpy.data.objects.new("Softbox", light)
        scene.collection.objects.link(ob)
        ob.location = (-3, -3, 8)
    ground = sheet.ground("hard" if on == "hard" else "grass")
    if on == "soil":
        mix = next(n for n in ground.data.materials[0].node_tree.nodes if n.type == "MIX")
        mix.inputs[6].default_value = (0.055, 0.024, 0.009, 1)
        mix.inputs[7].default_value = (0.14, 0.073, 0.028, 1)
    return scene


def picture(name, m, path):
    options = {"stile": {"style": "double"}}.get(name, {})
    a = G.ask(name, **options, wear=0 if m == 1 else 0.85)
    info = G.info(a)
    scene = start(m == 1, info.on)
    ob = GT.add(scene, a)
    GT.set_level(ob, "CLOSE" if m == 1 else "NEAR")
    v = G.draw(a, "close" if m == 1 else "near")["V"]
    if m == 1 and G.things()[name].draw.__module__.endswith(".play"):
        v = v[v[:, 2] > 0.065]
    lo, hi = v.min(0), v.max(0)
    w, _, h = hi - lo
    target = (lo + hi) / 2
    tilt = math.radians(24 if h < 1.6 else 13)
    if name.startswith("silage_"):
        tilt = math.radians(38 if m == 1 else 28)
    az = math.radians(22 if w < 4 else 10)
    eye = np.array([-math.sin(az) * math.cos(tilt), -math.cos(az) * math.cos(tilt), math.sin(tilt)])
    if m == 1 and h > 3:
        target[2] = h - 0.79
    # Position the camera m metres ahead of the frontmost point along the viewing direction.
    camera = sheet.camera(scene, target + eye * (m + ((v - target) @ eye).max()), target)
    p = (v - np.array(camera.location)) @ np.array(camera.rotation_euler.to_matrix())
    u = p[:, :2] / -p[:, 2, None]
    span = max(abs(u[:, 0]).max(), abs(u[:, 1]).max() * 800 / 540)
    camera.data.lens = 16 / span
    if m == 1 and h > 3:
        camera.data.lens = 19
    if m == 1 and name in ("tennis_net", "volleyball_net", "goal", "small_goal"):
        camera.location.x += lo[0] + 0.68
        camera.data.lens = 19
    if m == 1 and name in ("field_gate", "electric_fence"):
        camera.location.x += lo[0] + 0.59
        camera.data.lens = 20
    scene.cycles.max_bounces = 4
    sheet.render(scene, str(path), (800, 540), 2)


def group(name):
    scene = start(True, "grass" if name != "seasons" else "soil")
    if name == "scene":
        # At the end of the allotment, with a grass lane between the plots.
        items = [
            ("allotment_shed", -3, 3, 7),
            ("water_tank", -5.25, 3, 22),
            ("compost", -5.15, 0.85, 15),
            ("allotment_greenhouse", 1, 3.55, -8),
            ("orchard_row", 4.45, 3.1, -20),
            ("bean_poles", 4.25, 0.84, -15),
            ("scarecrow", 2.3, 0.57, -8),
            ("picnic_table", -2.65, -0.42, -7),
            ("hand_pump", -0.45, 0.33, 18),
            ("beehive", 5.2, -1.7, -28),
            ("sunflower", 3.42, -1.78, -17),
            ("vine", 1.9, -1.75, 0),
            ("log_pile", -5.12, -1.49, 80),
            ("field_gate", -0.63, -3.45, 0),
            ("wayside_sign", -6.03, -3.15, 14),
        ]
        for i, (ident, x, y, turn) in enumerate(items):
            options = {"door": "open"} if ident == "allotment_shed" else {}
            a = G.ask(ident, number=i, wear=0.12 + 0.48 * (i % 3) / 2, **options)
            GT.set_level(GT.add(scene, a, (x, y, 0), turn), "CLOSE")
        sheet.camera(scene, (6.4, -15.8, 8.35), (0, 0, 0.75), 36)
    elif name == "seasons":
        crops = ["maize", "sunflower", "rapeseed", "wheat", "grass", "potato", "sugar_beet"]
        for i, crop in enumerate(crops):
            for j, stage in enumerate(["stubble", "young", "high"]):
                a = G.ask(crop, stage=stage, number=j)
                GT.set_level(GT.add(scene, a, ((i - 3) * 1.3, (j - 1) * 1.35, 0)), "CLOSE")
        sheet.camera(scene, (0, -9, 6.8), (0, 0, 0.62), 37)
    else:
        for i, style in enumerate(G.things()["field_gate"].choices["style"]):
            a = G.ask("field_gate", style=style, wear=0.10 + i * 0.135)
            GT.set_level(GT.add(scene, a, ((i % 2 - 0.5) * 4.5, (i // 2 - 1) * 2.65, 0)), "CLOSE")
        sheet.camera(scene, (-1, -10, 6), (0, 0, 0.52), 34)
    sheet.render(scene, str(OUT / f"{name}.jpg"), (1600, 1000), 5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        for name in sys.argv[1:]:
            if name in ("scene", "seasons", "gates"):
                group(name)
                continue
            pair = Image.new("RGB", (1600, 540))
            for m in (1, 4):
                path = Path(work) / f"{name}-{m}.jpg"
                picture(name, m, path)
                pair.paste(Image.open(path), (0 if m == 1 else 800, 0))
            pair.save(OUT / f"{name}.jpg", quality=93)
