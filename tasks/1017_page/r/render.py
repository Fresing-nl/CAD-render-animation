"""1017r. Run with the project's bpy Python. Optional arguments select view names."""
from dataclasses import replace
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"c1"))
from pictures import material, cab_sheet, _new_mesh
from fresing_render.blender import vehicles as B
from fresing_render.core.vehicles import cab_sets as C, modular, spec, truck_frame as F, parts, looks

cache = {}


def fitted(sp, opened=False, close=False):
    lay = F.FRAME.layout(sp)
    pieces = modular.pieces_at(lay, "close" if close else "full")
    base = next(p for p in pieces if p.kind == "cab")
    result = []
    for p in pieces:
        if p.kind not in ("inside", "behind", "cab", "cab_part"):
            continue
        key = replace(p, v=modular.Values(p.module, {k:v for k,v in p.v._got.items() if k != "cab_dyes"})).key
        if key not in cache:
            cache[key] = modular.model_of(p, "close" if close else "full", True, F.BUDGET)
        model = modular.placed(cache[key], replace(p, at=tuple(np.subtract(p.at, base.at))))
        ps = parts.opened(model.parts, model.doors, {"door_fl": 1.}) if opened else model.parts
        result.extend((q, p.v._got.get("cab_dyes")) for q in ps if q.mat not in looks.GLASS)
    return lay.room, result


def view(name, sp, mode="wide", night=False, grey=False):
    if sys.argv[1:] and name not in sys.argv[1:]:
        return
    r, rows = fitted(sp, mode == "door", mode == "close")
    x, y, z = r.hip
    fl, d = r.floor, r.dash
    eye, target, lens = (x-.24, -.18, fl+1.32), (x+.36,.30,fl+.57), 13
    if mode == "front":
        eye, target, lens = (x-.065, -.12*r.hand, fl+1.12), (x+.41, .32*r.hand, fl+.58), 13
    if mode == "crew":
        eye, target, lens = (x-.045, .12, fl+1.15), (x+.31, -.34, fl+.51), 12
    if mode == "eye":
        eye, target, lens = r.eye, (d+.32,.23,r.dash_top+.05), 16
    if mode == "bunk":
        eye, target, lens = (r.back+.20, 0, r.bunk_z+.49), (d,0,r.dash_top), 16
    if mode == "door":
        eye, target, lens = (x+.26, 2.45, fl+1.15), (x+.24, -.25, fl+.68), 25
    if mode == "rear":
        eye, target, lens = (x+.36, 0, fl+1.08), (r.back+.15, 0, fl+.99), 12
    if mode in ("seat", "wheel"):
        target = (x-.02,y,z+.27) if mode == "seat" else r.wheel
        eye = Vector(target)+Vector((1,.47,.12) if mode == "seat" else (-.72,-.38,.67)).normalized()*.30
        lens = 23
    print(name, tuple(eye), target, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material.cache_clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 3
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 960, 628, 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    scene.render.filepath = str(HERE/(name+".jpg"))
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.005,.009,.021) if night else (.52,.61,.72)
    ps = [q for q, dyes in rows]
    starts = np.cumsum([0]+[len(q.V) for q in ps])
    mesh = _new_mesh(name, np.concatenate([q.V for q in ps]), np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q,k in zip(ps,starts)]))
    mesh.materials.clear()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    tags = [("grey clay",0,None) if grey else (*C.finish(q),dyes) if dyes else (q.mat,0,None) for q,dyes in rows]
    keys = list(dict.fromkeys(tags))
    if not grey:
        from fresing_render.core.vehicles.looks import cab_surface
        cuts = np.concatenate([cab_surface.cuts(q, (1, 0, 2) if "CUSHION" in q.name else (1, 2, 0)) for q in ps])
        B._attribute(mesh, "cab_cut", "FLOAT_VECTOR", "CORNER", cuts)
    for k, role, dyes in keys:
        mesh.materials.append(B.cab_material(k, dyes, role) if role else material(k,"comfort",night))
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(tag) for tag in tags], [len(q.T) for q in ps]).astype("i4"))
    scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    data = bpy.data.cameras.new("Lens")
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cab_sheet.aim(cam, eye, target, lens)
    data.clip_start = .016
    for pos, power, colour in [((.45,.65,fl+1.55), 57, (1.,.88,.75)),
                               ((.55,-.58,fl+1.31), 35, (.72,.84,1.)),
                               ((-.52,0,fl+1.53), 39, (1.,.88,.76)),
                               (eye, 6 if mode in ("seat","wheel") else 24, (.92,.94,1.))]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy = power * (.05 if night else 1.)
        lamp.size, lamp.color = .72, colour
        ob = bpy.data.objects.new("Softbox", lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    bpy.ops.render.render(write_still=True)


def thumbnails():
    folder = HERE.parents[2]/"fresing_render"/"data"/"cab_sets"
    folder.mkdir(exist_ok=True, parents=True)
    for key in C.SETS:
        icon = bpy.data.images.load(str(HERE/(key+".jpg")))
        icon.scale(320, 209)
        icon.file_format = "JPEG"
        icon.filepath_raw = str(folder/(key+".jpg"))
        icon.save()
        bpy.data.images.remove(icon)


if __name__ == "__main__" and "--icons" in sys.argv:
    thumbnails()
elif __name__ == "__main__":
    truck = spec.new("truck", design="truck_long_square", cab="high", quality="full", seed=3)
    for step in range(1,6):
        order, said = C.apply(truck, "pearl", step)
        view("step"+str(step), order)
    for key in C.SETS:
        model, size, hand = {"town": ("long_square", "day", "right"), "quarry": ("site", "day", "standard"),
                             "crew": ("electric", "day", "right"), "channel": ("long_square", "high", "right")}.get(
                                 key, ("long_square", "high", "standard"))
        sp, notes = C.apply(spec.new("truck", design="truck_"+model, cab=size, quality="full", seed=3, drive=hand), key)
        print(key, notes, flush=True)
        mode = "crew" if key == "crew" else "front" if key in ("night", "town", "quarry", "bonnet", "channel") else "wide"
        view(key, sp, mode)
        if key == "saloon":
            view("lounge", sp, "rear")
    for name in ("eye", "door", "bunk", "rear", "seat", "wheel", "close"):
        view(name, order, name)
    view("night-eye", order, "eye", night=True)
    view("grey", order, grey=True)
    if not sys.argv[1:] or "personal" in sys.argv:
        from fresing_render.core.vehicles import page
        p = page.Page(order)
        for channel, colour in zip(C.SUFFIX, ("#BD6934", "#202941", "#F4D797", "#FFF6DC")):
            assert p.choose("in_driver_seat"+channel, colour)
        assert p.choose("in_driver_seat_sewing", "pipes")
        assert p.choose("cab_load", "lived")
        assert p.interior(step=2)
        view("personal", p.sp, "door")
