"""1046a. Run with the project's Python from the repo root, giving an output directory."""
import sys
import time
from statistics import median
from pathlib import Path

import bpy
import mathutils
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.core import block_body as body  # noqa: E402

box = body.box
CASES = [
    ("Office and low hall", "office", "town_ribbon", [box(0, 0, 12, 12, 13), box(12, 3, 29, 16, 5)]),
    ("Harbour tower", "office", "quay_office", [box(0, 0, 21, 10, 7), box(13, 1, 21, 10, 19, 7)]),
    ("Corner house", "row", "nl_thirties", [box(0, 0, 11, 7, 9), box(5, 7, 11, 14, 9)]),
    ("School", "school", "town_campus", [box(0, 0, 22, 8, 7), box(2, 8, 10, 21, 7), box(14, 8, 22, 21, 7)]),
    ("Offices in front", "industry", "sheet_depot", [box(0, 5, 24, 22, 9), dict(box(0, 0, 16, 5, 6), kind="office", style="town_ribbon")]),
    ("Passage", "office", "nl_today", [box(0, 0, 7, 9, 6), box(14, 0, 21, 9, 6), box(0, 0, 21, 9, 12, 6)]),
    ("Round corner", "shop", "nl_today", [box(0, 0, 15, 11, 9, radius=5)]),
    ("Sloping roof", "industry", "sheet_depot", [box(0, 0, 18, 12, 5, rise=3)]),
    ("Setbacks", "flats", "town_gallery", [box(0, 0, 18, 12, 6), box(2, 2, 16, 12, 12, 6), box(4, 4, 14, 12, 15, 12)]),
    ("Gate lodge", "detached", "gb_thirties", [box(0, 0, 8, 8, 6), box(8, 2, 13, 8, 3)]),
    ("Courtyard", "hotel", "it_old_town", [box(0, 0, 20, 6, 9), box(0, 6, 6, 16, 9),
                                            box(14, 6, 20, 16, 9), box(0, 16, 20, 22, 9)]),
    ("Warehouse", "industry", "quay_office", [box(0, 0, 16, 10, 6, rise=2), box(2, 8, 14, 19, 10)]),
]


def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 4
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.22, .31, .49, 1)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 5
    sun.rotation_euler = (.82, -.48, -.35)
    sc.collection.objects.link(sun)
    sc.camera = bpy.data.objects.new("View", bpy.data.cameras.new("View"))
    sc.collection.objects.link(sc.camera)
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, -.01))
    mat = bpy.data.materials.new("Paving")
    mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.20, .19, .18, 1)
    bpy.context.object.data.materials.append(mat)
    return sc


def clay(blocks):
    me = bpy.data.meshes.new("Shape")
    tri = np.concatenate([f.triangles for f in body.envelope(blocks)])
    me.from_pydata(tri.reshape(-1, 3).tolist(), [], np.arange(3*len(tri)).reshape(-1, 3).tolist())
    me.materials.append(bpy.data.materials.new("Clay"))
    return me


def picture(sc, me, blocks, path, view="above", size=(480, 340)):
    ob = bpy.data.objects.new("Example", me)
    sc.collection.objects.link(ob)
    pts = np.concatenate([b["v"] for b in blocks])
    to = mathutils.Vector((pts.max(0)+pts.min(0))/2)
    cam = sc.camera
    span = max(np.ptp(pts, axis=0))
    cam.data.lens = 33
    cam.location = to + mathutils.Vector((1.05, -1.65, 1.05)) * span
    if view == "eye":
        cam.location.z = 1.65
        cam.data.lens = 32
    if view == "close":
        x = min(to.x, max(p[0] for p in blocks[0]["v"])-1.5)
        cam.location = (x, -5, 1.65)
        to = (x, 0, 2)
        cam.data.lens = 26
    cam.rotation_euler = (mathutils.Vector(to)-cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob, do_unlink=True)


def changed(blocks):
    return body.pull(blocks, "0.0", 2.5)


def finished(sc, root, i, case, views):
    from fresing_render.core import block_building as bb
    from fresing_render.blender import buildings
    name, kind, style, original = case
    for phase in ("built", "pulled"):
        blocks = original if phase == "built" else changed(original)
        if phase == "pulled" and not set(views) & {"pulled", "eye"}:
            continue
        d = bb.draw(blocks, kind, style, edits=edits(i))
        print(i, phase, d.triangles(), d.said, flush=True)
        me = buildings.mesh(name, d.whole(), d.number)
        for view in views:
            if view == phase or (view == "eye" and phase == "pulled") or (view == "close" and phase == "built"):
                picture(sc, me, original, root / f"{i:02}-{view}.jpg", view,
                        (620, 420) if view in ("close", "eye") else (480, 340))
        bpy.data.meshes.remove(me)


def edits(i):
    return {1: {"1.0.0": "gate"}, 3: {"0.2.0": "shop"}, 5: {"0.0.0": "gate"},
            6: {"2.0.0": "glass"}, 7: {"0.0.0": "shop"}}.get(i, {})


def measure():
    """Warm median, including the actual Outdoor mesh replacement and a view layer update."""
    import fresing_render
    from fresing_render.blender import maker_blocks as maker
    from fresing_render.core import block_building as bb
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    try:
        for i, (name, kind, style, original) in enumerate(CASES, 1):
            counts = [bb.draw(original, kind, style, level=lv, edits=edits(i)).triangles()
                      for lv in ("block", "light", "full", "close")]
            make, pull = [], []
            for _ in range(4):
                t = time.perf_counter()
                data = maker.recipe(sc, original)
                data.update(kind=kind, style=style, number=113, edits=edits(i))
                ob, notes = maker.build(sc, data)
                bpy.context.view_layer.update()
                t1 = time.perf_counter()
                data = maker.read(ob)
                data["blocks"] = changed(data["blocks"])
                maker.build(sc, data, ob)
                bpy.context.view_layer.update()
                t2 = time.perf_counter()
                make.append(round(1000*(t1-t)))
                pull.append(round(1000*(t2-t1)))
                maker.remove(sc, ob)
            print("|", name, "|", median(make[1:]), "|", median(pull[1:]), "|",
                  " | ".join(map(str, counts)), "|", flush=True)
    finally:
        fresing_render.unregister()


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]:
        measure()
        sys.exit()
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    sc = scene()
    views = sys.argv[2:] or ["shape", "built", "pulled", "eye", "close"]
    for i, case in enumerate(CASES, 1):
        if "shape" in views:
            picture(sc, clay(case[-1]), case[-1], root / f"{i:02}-shape.jpg")
        if set(views)-{"shape"}:
            finished(sc, root, i, case, views)
