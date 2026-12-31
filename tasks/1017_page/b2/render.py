"""Rebuild the 1017b2 owner views with the project's bpy Python. Run from repository root."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.blender.vehicles import material
from fresing_render.core.vehicles import cab_room as room, cab_kit, looks
from fresing_render.core.vehicles.parts import opened


cab_at = lru_cache(None)(cab_kit.cab)


def aim(obj, point, target):
    obj.location = point
    obj.rotation_euler = (Vector(target) - Vector(point)).to_track_quat("-Z", "Y").to_euler()


def light(scene, at, target, size, power, rgb):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.size, data.energy, data.color = size, power, rgb
    lamp = bpy.data.objects.new("Light", data)
    scene.collection.objects.link(lamp)
    aim(lamp, at, target)


def clean(key):
    """Use the app's grain, with the clean colour and finish in the look table.
    No vehicle instance is present to drive the age and dirt node groups here.
    """
    if key not in looks.PLAIN:
        key = "black" if key == "rubber" else "rail_shell"
    mat = material(key)
    colour, rough, metal, coat, _ = looks.PLAIN[key]
    nt = mat.node_tree
    shader = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for name, value in (("Base Color", (*colour, 1)), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat)):
        socket = shader.inputs[name]
        for link in list(socket.links):
            nt.links.remove(link)
        socket.default_value = value
    return mat


def build(parts, scene, grey):
    batches = defaultdict(list)
    for p in parts:
        if p.mat in looks.GLASS:
            continue
        batches["trim" if grey else p.mat].append(p)
    for mat, ps in batches.items():
        v = np.concatenate([p.V for p in ps])
        t = np.concatenate([p.T + i for p, i in zip(ps, np.cumsum([0] + [len(p.V) for p in ps]))])
        mesh = bpy.data.meshes.new(mat)
        mesh.from_pydata(v.tolist(), [], t.tolist())
        mesh.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype('f').ravel())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
        mesh.normals_split_custom_set_from_vertices(np.concatenate([p.N for p in ps]).tolist())
        mesh.materials.append(clean(mat))
        scene.collection.objects.link(bpy.data.objects.new(mat, mesh))


def view(label, size, family, at, target, lens, width=1600):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4 if width == 1600 else 2
    scene.cycles.max_bounces = 2
    scene.cycles.use_light_tree = False
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = width, width * 5 // 8
    scene.render.resolution_percentage = 100
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(HERE / (label + ".jpg")) if width == 1600 else str(Path.cwd() / f"{label}-proof.jpg")
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    night = label == "night"
    scene.world.color = (.012, .022, .058) if night else (.52, .61, .75)
    data = bpy.data.cameras.new("Lens")
    data.lens, data.clip_start = lens, .48 if label == "eye" else .012
    camera = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    crew = size == "crew"
    r = room.room("town" if crew else "long_round", size)
    base = np.array(room.places(r)["in_rear_seats" if crew else "in_driver_seat"].at)
    studio = label in ("grey", "crew", "close", "base", "sand", "fold")
    scene.view_settings.exposure = -1.15 if studio else (.65 if night else -.32)
    options = {"cover": "sand", "web": "red", "armrest": "no"} if label == "sand" else {}
    stands, no = room.filled(r, {k: family for k in room.places(r) if "seat" in k},
                             lambda slot, m: options if slot == "in_driver_seat" else {})
    assert not no
    parts = []
    if not studio:
        cab = cab_at(r.kind, size, "full", split=True, open_doors=("door_fl",))
        gone = {s.place.slot for s in stands}
        parts.extend(p.moved(t=-base) for p in opened(cab.parts, cab.doors, {"door_fl": 1})
                     if room.owner(r, p) not in gone)
    for st in stands:
        slot = st.place.slot
        keep = "in_rear_seats" if crew else ("in_passenger_seat" if label == "fold" else "in_driver_seat")
        if studio and slot != keep:
            continue
        model = st.part.make(st.v.at("full", True))
        ps = opened(model.parts, model.doors, {"squab": 1, "arm": 1}) if label == "fold" else model.parts
        parts.extend(p.moved(t=np.array(st.place.at) - base if not studio else (0, 0, 0)) for p in ps)
    build(parts, scene, label == "grey")
    if studio:
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.001))
        bpy.context.object.data.materials.append(clean("rail_wall"))
    if label == "eye":
        at = np.array(r.eye) - base
    aim(camera, at, target)
    light(scene, (.45, .90, 1.65), (0, 0, .45), 1.35, 8 if night else 105, (.46, .61, 1.) if night else (1., .91, .81))
    light(scene, (.60, -.62, 1.36), (0, -.54, .52), .76, 14 if night else 48, (1., .42, .16) if night else (.84, .92, 1.))
    light(scene, (-.44, -.72, 1.57), (0, 0, .55), .66, 4 if night else 60, (1., .80, .62))
    if night:
        light(scene, (.31, -1.64, 1.21), (.04, -1.22, .62), .84, 15, (.32, .56, 1.))
    if studio:
        light(scene, (1.3, .06, .48), (0, 0, .22), .91, 52, (1., .95, .85))
    bpy.ops.render.render(write_still=True)


VIEWS = {
    "work": ("sleeper", "plain_seat", (.594, 1.32, .94), (.075, -.26, .54), 21),
    "comfort": ("high", "comfort_seat", (.59, 1.24, .81), (.042, -.28, .53), 21),
    "show": ("extra_high", "show_seat", (.58, 1.27, .99), (.05, -.23, .55), 21),
    "eye": ("high", "comfort_seat", None, (.084, -1.27, .65), 25),
    "bunk": ("high", "comfort_seat", (-.81, -.64, 1.19), (.18, -.64, .62), 14),
    "night": ("extra_high", "show_seat", (.48, .13, 1.24), (.05, -1.12, .67), 24),
    "grey": ("high", "comfort_seat", (1.43, 1.55, 1.31), (.09, 0, .57), 32),
    "crew": ("crew", "comfort_seat", (2.37, 1.24, 1.46), (.26, 0, .51), 37),
    "close": ("high", "show_seat", (.372, .487, .707), (.025, .205, .471), 34),
    "base": ("sleeper", "plain_seat", (.48, .82, .33), (.12, .115, .193), 32),
    "sand": ("high", "show_seat", (1.84, 1.07, 1.18), (.07, 0, .555), 31),
    "fold": ("high", "comfort_seat", (1.65, -1.31, 1.17), (.03, 0, .546), 30),
}

if __name__ == "__main__":
    for key in [k for k in sys.argv[1:] if k in VIEWS] or VIEWS:
        view(key, *VIEWS[key], width=640 if "--proof" in sys.argv else 1600)
