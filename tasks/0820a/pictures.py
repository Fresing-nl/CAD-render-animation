"""Task 0820a's pictures: every new kind on a made-up hall, outside and inside, with the app's own looks (Cycles on the
processor). Run from the repository folder:

    PYTHONPATH=. ~/venv/bin/python tasks/0820a/pictures.py <folder> [names, comma separated] [samples] [width]
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

import fresing_render
fresing_render.register()
from fresing_render.blender import maker_workshop as MW, workspaces  # noqa: E402
from fresing_render.core import workshop as W, workshop_mezz as MZ, workshop_outside as O, workshop_site as S  # noqa: E402

out = sys.argv[1]
only = [n for n in (sys.argv[2] if len(sys.argv) > 2 else "").split(",") if n]
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 24
width = int(sys.argv[4]) if len(sys.argv) > 4 else 640
L, D = 40.0, 20.0


def hall(roof, pitch, **room):
    ws = W.rectangle(L, D, 7.0, roof, pitch)
    r = ws.rooms[0]
    r.roof_lights = 1
    for k, v in room.items():
        setattr(r, k, v)
    return ws


def mezz(settings, stair=None, walkway=False):
    ws = hall("pitched", 8.0, steel="rafters", roof_lights=2)
    if walkway:
        d = MZ.walkway(ws, "r1", stair=(stair or {}).get("kind", "ladder"))
    else:
        d = MZ.along_wall(ws, "r1", "back", 5.0, 3.2)
        d["length"], d["x"] = 14.0, 16.0
        d["stairs"] = [dict({"edge": "front", "at": -4.5, "width": 1.0, "run": "out"}, **(stair or {}))]
    d.update(settings)
    ws.mezzanines = [d]
    return ws


def outside(kind):
    ws = W.rectangle(L, D, 8.0, "pitched", 8.0, doors=False)
    if kind == "dock":
        for at in (9.0, 14.0):
            o = ws.add_opening("wAB", at, "sectional", width=3.0, height=3.2)
            o.more.update(dock="ramp")
        ws.openings[1].more["canopy"] = "flat"
        ws.add_opening("wAB", 24.0, "door")
    elif kind == "yard":
        for at in (9.0, 14.0, 19.0):
            ws.add_opening("wAB", at, "sectional", width=3.0, height=3.2).more.update(dock="yard")
        ws.add_opening("wAB", 27.0, "door").more.update(steps="right", canopy="flat")
    elif kind == "front":
        ws.add_opening("wAB", 6.0, "double").more["canopy"] = "glass"
        O.along(ws, "wAB", "front", height=5.5)
        O.along(ws, "wDA", "band", height=1.4)
    elif kind == "annex":
        ws.add_opening("wAB", 30.0, "roller", width=4.0, height=4.5).more["canopy"] = "flat"
        ws.add_opening("wAB", 12.0, "door", sill=3.6).more["steps"] = "left"
        O.along(ws, "wAB", "band", height=1.2, sill=6.2)
        O.add_annex(ws, "wDA", 5.0, 3.0)
        ws.rooms[0].gutters = "round"
    return ws


ROOF = {"round": ("barrel", 38.0, {}), "round_three": ("barrel", 30.0, {"spans": 3}),
        "hipped": ("hipped", 22.0, {}), "raised_ridge": ("monitor", 8.0, {}), "butterfly": ("butterfly", 7.0, {}),
        "two_slopes": ("uneven", 30.0, {}), "pitched_three": ("pitched", 12.0, {"spans": 3})}
STEEL = {"truss_n": ("mono", 4.0), "truss_w": ("flat", 0.0), "truss_curved": ("pitched", 10.0),
         "cellular": ("pitched", 6.0), "timber": ("pitched", 12.0), "concrete": ("pitched", 5.0)}
SCENES = {}
for n, (roof, pitch, more) in ROOF.items():
    SCENES[f"roof_{n}_outside"] = (lambda a=roof, b=pitch, c=more: hall(a, b, **c), "out")
    SCENES[f"roof_{n}_inside"] = (lambda a=roof, b=pitch, c=more: hall(a, b, steel="rafters", **c), "in")
for n, (roof, pitch) in STEEL.items():
    SCENES[f"beams_{n}"] = (lambda n=n, a=roof, b=pitch: hall(a, b, steel=n), "in")
SCENES["gutters_round"] = (lambda: hall("pitched", 12.0, gutters="round"), "corner")
SCENES["gutters_hoppers"] = (lambda: hall("sawtooth", 22.0, gutters="hoppers"), "corner")
for n, st in (("quarter", {"kind": "quarter", "side": "right"}), ("spiral", {"kind": "spiral"}),
              ("ladder", {"kind": "ladder"})):
    SCENES[f"stair_{n}"] = (lambda st=st: mezz({"rail_kind": {"quarter": "mesh", "spiral": "glass"}.get(
        st["kind"], "tubes"), "deck_kind": "concrete" if st["kind"] == "quarter" else "plate"}, st), "mezz")
SCENES["walkway"] = (lambda: mezz({}, {"kind": "ladder"}, True), "walk")
SCENES["grating"] = (lambda: mezz({"deck_kind": "grating"}, {"kind": "spiral"}), "under")
for n in ("dock", "yard", "front", "annex"):
    SCENES[f"outside_{n}"] = (lambda n=n: outside(n), "side_" + n)
#           eye, aim, lens
VIEWS = {"out": ((-20, -24, 14), (15, 6, 3.5), 28), "in": ((2.5, 5.0, 2.2), (24, 12, 6.2), 18),
         "corner": ((-8, -9, 4.5), (3.5, 1.5, 5.0), 26), "mezz": ((7.0, 8.0, 4.4), (12.6, 14.5, 2.3), 26),
         "walk": ((8.0, 12.0, 1.9), (2.5, 19.5, 3.1), 20), "under": ((6.0, 9.0, 1.7), (13, 17, 3.0), 20),
         "side_dock": ((2.0, -12, 4.2), (13, 0, 1.2), 26), "side_yard": ((33, -11, 3.2), (20, 0, 1.4), 24),
         "side_front": ((-3, -12, 3.2), (12, 0, 3.2), 24), "side_annex": ((-9, -15, 6.0), (7, 2, 3.0), 26)}


def ground(sc, ws):
    """The ground as the maker's terrain would have it: the building's own stamp on a flat field."""
    old = bpy.data.objects.get("ground")
    if old:
        bpy.data.objects.remove(old)
    x, y = np.arange(-60, 100, 0.5), np.arange(-60, 80, 0.5)
    X, Y = np.meshgrid(x, y)
    H = np.full(X.shape, -S.STEP_DOWN)
    for st in S.site_stamps(ws).values():
        H = st.shape(X, Y, H)
    V = np.stack([X, Y, H], -1).reshape(-1, 3)
    n, m = X.shape
    i = np.arange(n * m).reshape(n, m)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("ground")
    me.from_pydata(V.tolist(), [], F.tolist())
    me.materials.append(GROUND)
    ob = bpy.data.objects.new("ground", me)
    sc.collection.objects.link(ob)


bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
GROUND = bpy.data.materials.new("ground")
GROUND.use_nodes = True
GROUND.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.23, 0.15, 1.0)
GROUND.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 4.0, 0.02
sun.rotation_euler = (math.radians(50), 0.0, math.radians(-30))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.66, 0.82, 1.0)
sc.world = w
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = width, int(width * 0.6)
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
os.makedirs(out, exist_ok=True)
for name, (make, view) in SCENES.items():
    if only and not any(name.startswith(o) for o in only):
        continue
    ws = make()
    for r in ws.rooms:                                    # coloured steel: white on white shows no shape
        r.more["looks"] = {"steel": "RAL 5010", "column": "RAL 5010", "frame": "RAL 5010"}
    for p in W.check(ws):
        print("  says:", name, p.text)
    MW.forget()
    MW.new_from(sc, ws)
    ground(sc, ws)
    eye, aim, lens = VIEWS[view]
    cam.data.lens = lens
    cam.matrix_world = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.location = eye
    inside = view in ("in", "mezz", "walk", "under")
    sc.view_settings.exposure = -0.35 if inside else -0.3
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sc.render.filepath = os.path.join(os.path.abspath(out), name + ".jpg")
    sc.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True)
    print("made", name, flush=True)
