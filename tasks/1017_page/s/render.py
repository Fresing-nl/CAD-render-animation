"""Run with the Blender test Python and plates, cab, kit, or individual accessory ids."""
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
from fresing_render.blender import vehicles as B
from fresing_render.core.vehicles import bake, cab_things as C, kit, modular, paint, spec, truck_frame
from fresing_render.core.vehicles.cab_things_list._draw import Drawing

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
scene.render.engine = "CYCLES"
scene.cycles.samples = 6 if "plates" in sys.argv else 3
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.camera = cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
cam.data.clip_start = .002
scene.collection.objects.link(cam)
objects = []


def point(ob, at, aim):
    ob.location = Vector(at)
    ob.rotation_euler = (Vector(at)-Vector(aim)).to_track_quat("Z", "Y").to_euler()


def add(parts, night=False, used=False):
    for emitting in (False, True):
        group = [q for q in parts if bool(night and q.lamp.startswith(("cab_neon:", "cab_plate:"))) == emitting]
        if not group:
            continue
        a, names = bake._arrays(group, kit.Model(group), {})
        a["lamp"][:] = 0
        me = B._mesh("Sample", a, names, [])
        if emitting:
            for i, original in enumerate(me.materials):
                mat = original.copy()
                bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                bsdf.inputs["Emission Color"].default_value = original.diffuse_color
                bsdf.inputs["Emission Strength"].default_value = 5
                me.materials[i] = mat
        ob = bpy.data.objects.new("Sample", me)
        for key, value in paint.numbers(paint.worn("worn" if used else "washed", truck)).items():
            ob["fr_v_"+key] = value
        scene.collection.objects.link(ob)
        objects.append(ob)


def shoot(name, at, target, width, res, night=False, size=1):
    for offset, watts in [((-1, -1, 1.5), 38), ((1, .6, 1.2), 27), ((.1, 1, .35), 10)]:
        light = bpy.data.lights.new("Softbox", "AREA")
        light.size = .65*size
        light.energy = watts*size**2*(.044 if night else 1)
        ob = bpy.data.objects.new("Softbox", light)
        point(ob, Vector(target)+Vector(offset)*size, target)
        scene.collection.objects.link(ob)
        objects.append(ob)
    background.inputs["Strength"].default_value = .035 if night else .62
    point(cam, at, target)
    cam.data.lens = 36*(Vector(at)-Vector(target)).length/width
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = str(OUT/(name+".jpg"))
    bpy.ops.render.render(write_still=True)
    for ob in objects:
        bpy.data.objects.remove(ob, do_unlink=True)
    objects.clear()
    bpy.data.orphans_purge(do_recursive=True)


def studio(parts):
    add(parts + [kit.rbox("FLOOR", "trim", (3, 3, .01), (0, 0, -.005), 0, 0)])


def thing(key):
    background.inputs["Color"].default_value = (.05, .05, .05, 1)
    d = Drawing("cab_ocean")
    C.catalogue()[key].draw(d)
    v = np.concatenate([p.V for p in d.parts])
    centre = Vector((v.max(0)+v.min(0))/2)
    high = np.ptp(v[:, 2]) < .061
    side = key in ("atlas", "wallet")
    aim = Vector((.45, -1, .4) if side else (1 if key in ("tv", "reading_lamp") else -1, -.4, 1.55 if high else .45))
    if key in ("strip", "spots"):
        background.inputs["Color"].default_value = (.78, .82, .91, 1)
        aim = Vector((-.32, .04, -1))
        add(d.parts)
    else:
        studio(d.parts)
    camera = centre+aim.normalized()*.30
    xy = (v-camera) @ np.asarray(aim.to_track_quat("Z", "Y").to_matrix())
    frame = np.max(abs(xy[:, :2]/xy[:, 2:]) * (1, 620/430))*.68
    shoot(key, camera, centre, frame, (620, 430))


def layout(**kw):
    sp = spec.new("truck", design="truck_long_round", quality="full", cab_number=19, **kw)
    lay = truck_frame.FRAME.layout(sp)
    parts = []
    for p in modular.pieces_at(lay, "full"):
        if p.kind in ("cab", "inside"):
            model = modular.model_of(p, "full", True, truck_frame.BUDGET)
            parts.extend(modular.placed(model, p).parts)
    return parts


truck = spec.new("truck", design="truck_long_round", quality="full")
P = C.plates
names = ("RIVA", "Loek", "Élin", "Miko", "NOVA", "Mara", "Sanne", "Timo")
styles = ("block", "heavy", "slanted", "round", "dotted", "narrow", "heavy", "slanted")
boards = [[P.PERSON[i%4], dict(form=form, name=names[i], style=styles[i],
           ink="cab_ink" if i in (1, 4) else "cab_sky" if i == 5 else "cab_cream",
           ground="cab_cream" if i == 4 else "cab_claret" if i == 3 else "cab_ink")]
          for i, form in enumerate(P.FORMS)]

if "plates" in sys.argv or any(b[1]["form"] in sys.argv for b in boards):
    for i, (who, entry) in enumerate(boards):
        if "plates" not in sys.argv and entry["form"] not in sys.argv:
            continue
        m = P.make(SimpleNamespace(**P.values(who, entry, 0), rise=37))
        for night, suffix in enumerate(("day", "night")):
            add(m.parts, night)
            target = Vector((.005, 0, .057))
            shoot(entry["form"]+"-"+suffix, target+Vector((1, -.18, .16)).normalized()*.5,
                  target, .344, (900, 340), night)
if "road" in sys.argv or "high" in sys.argv:
    for j in (0, 4):
        parts = layout(cab_plates=boards[j:j+4])
        for night, suffix in enumerate(("day", "night")):
            add(parts, night)
            if "high" in sys.argv:
                shoot(f"high{j}-"+suffix, (4.4, 0, 2.98), (1.15, 0, 2.36), 1.99, (1400, 394), night, 2.7)
            else:
                shoot(f"road{j}-"+suffix, (5.8, 0, 1.73), (1.1, 0, 2.48), 2.74, (1500, 620), night, 3)
if "cab" in sys.argv:
    parts = layout(cab_load="lived")
    for name, at, target, w in [("lived", (.06, 0, 2.76), (1.03, 0, 2.29), 2.48),
                                 ("bunk", (.69, 0, 2.96), (-.54, -.13, 2.19), 2.3)]:
        add(parts, used=True)
        lamp = bpy.data.lights.new("Cab fill", "AREA")
        lamp.size, lamp.energy = .48, 12
        ob = bpy.data.objects.new("Cab fill", lamp)
        point(ob, (.32, 0, 2.92), target)
        scene.collection.objects.link(ob)
        objects.append(ob)
        shoot(name, at, target, w, (1080, 660))
for k in C.catalogue():
    if "kit" in sys.argv or k in sys.argv:
        thing(k)
if "wear" in sys.argv:
    tray = Drawing("cab_ocean")
    C.catalogue()["tray"].draw(tray)
    for worn, suffix in enumerate(("washed", "worn")):
        add([p.moved(t=(0, 0, 2.2)) for p in tray.parts], used=worn)
        shoot("tray-"+suffix, (-.095, -.076, 2.49), (0, -.061, 2.21), .132, (620, 430))
