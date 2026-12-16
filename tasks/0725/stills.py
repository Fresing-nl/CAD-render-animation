"""Task 0725: the stills of the report – a background Blender with the app (BLENDER_USER_RESOURCES).

    blender -b --python tasks/0725/stills.py -- <out folder> weather   # New / Used / Old, doors shut, the test crane
    blender -b --python tasks/0725/stills.py -- <out folder> machine   # the floor round the machine, from above
    blender -b --python tasks/0725/stills.py -- <out folder> big       # the largest hall (120 x 40 m), the floor

Writes PNGs and times.json (seconds a render) into the folder. Cycles on the processor, 1280 x 720, 48 samples.
"""
import importlib
import json
import os
import sys
import time

import addon_utils
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out, mode = argv[0], argv[1]
os.makedirs(out, exist_ok=True)
mod = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod.__name__, default_set=True)
P = mod.__name__


def m(name):
    return importlib.import_module(P + "." + name)


bpy.ops.wm.read_homefile(use_empty=True)
m("blender.workspaces").use_all(bpy.context.scene)
sc = bpy.context.scene
W = m("core.workshop")
MW, MD = m("blender.maker_workshop"), m("blender.maker_doors")
UL = m("blender.ui_maker_looks")
cameras = m("blender.cameras")
times = {}


def cam(name, eye, aim, lens=22.0):
    c = cameras.add_camera(sc, "ISO", lens, name)
    mm = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    mm.translation = Vector(eye)
    c.rotation_mode = "XYZ"
    c.matrix_world = mm
    return c


def render(c, name):
    sc.camera = c
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.filepath = os.path.join(out, name + ".png")
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    times[name] = round(time.perf_counter() - t, 2)


def crane():
    path = os.path.join(os.path.dirname(m("blender").__file__), "..", "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=os.path.abspath(path), quality="draft") == {"FINISHED"}
    m("blender.panel_cache").drop()


if mode == "weather":
    crane()
    MW.new_from(sc, W.example())
    x, y = MW.room_middle(sc)
    MW.place_machine(sc, x, y)
    bpy.context.view_layer.update()
    c = MD.test_camera(sc)
    for weather in ("new", "used", "old"):
        UL.set_weather(sc, weather)
        render(c, f"doors_{weather}")
        try:
            times[f"check {weather}"] = UL.check_test(sc)
        except RuntimeError as e:
            times[f"check {weather}"] = "FAILS: " + str(e)
elif mode == "machine":
    crane()
    MW.new_from(sc, W.example())
    x, y = MW.room_middle(sc)
    MW.place_machine(sc, x, y)
    bpy.context.view_layer.update()
    try:
        m("blender.maker_looks_floors").machine_moved(sc)         # what Place the machine's click does (0725)
    except AttributeError:
        pass
    fl = bpy.data.objects.get("FR Floor")     # the world's shadow-catcher ground lies over the workshop floor (open
    if fl is not None:                        # point of 0725's report): out of this picture
        fl.hide_render = True
    render(cam("floor", (x - 11.5, y - 1.5, 3.2), (x + 2.0, y + 0.5, 0.0), 18.0), "floor_machine")
elif mode == "big":
    MS = m("blender.maker_simple")
    MS.make(sc, 120.0, 40.0, 10.0)
    UL.set_weather(sc, "old")
    ws = MW.get(sc)
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    render(cam("big", (cx - 40.0, cy - 8.0, 4.0), (cx + 10.0, cy + 2.0, 0.0), 30.0), "big_floor")
img = bpy.data.images.get("FR_ws floor wear")
times["picture"] = list(img.size) if img else None
with open(os.path.join(out, f"times_{mode}.json"), "w") as f:
    json.dump(times, f, indent=1)
print(json.dumps(times))
