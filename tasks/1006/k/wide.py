"""Reconstruct the 0997f wide camera. Deliberately break sharing for diagnosis only."""
from pathlib import Path
import sys
import bpy
import fresing_render
from fresing_render.blender import build, queue, world
from trial import grid, start
from report import delta


def setup(bg):
    start()
    sc = bpy.context.scene
    sc.fresing.background = bg
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    cam.location = (24, -67, 52)
    cam.data.lens = 25
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    world.apply(sc, sc.fresing)
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 96, 54, 100
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.cycles.device, sc.cycles.samples = "CPU", 1
    sc.cycles.use_denoising = sc.cycles.use_animated_seed = False
    sc.cycles.seed = 0
    return sc


def run(folder, bg):
    sc = setup(bg)
    col, parts = grid(sc, 25000)
    shared = parts[0].data
    root = bpy.data.objects.new("Model", None)
    root[build.PROP_ROOT] = 1
    root[build.PROP_KIND] = "assembly"
    col.objects.link(root)
    blocks = bpy.data.collections.new("Blocks")
    for start_index in range(0, len(parts), 100):
        asm = bpy.data.objects.new(f"Group{start_index}", None)
        asm[build.PROP_KIND] = "assembly"
        asm.parent = root
        col.objects.link(asm)
        group = parts[start_index:start_index+100]
        for ob in group:
            ob.data = shared
            ob.parent = asm
            ob[build.PROP_KIND] = "part"
        mesh = bpy.data.meshes.new("Block")
        mesh.from_pydata([v.co+ob.location for ob in group for v in shared.vertices], [],
                         [tuple(8*i+k for k in p.vertices) for i in range(100) for p in shared.polygons])
        block = bpy.data.objects.new("Block", mesh)
        block[build.PROP_KIND] = "part"
        blocks.objects.link(block)
    assert shared.users == 25000 and len(blocks.objects) == 250

    def path(mode, f):
        return folder / f"wide-{bg}-{mode}-{f}.png"

    for mode in ("original", "grouped"):
        if mode == "grouped":
            sc.collection.children.unlink(col)
            sc.collection.children.link(blocks)
        bpy.context.view_layer.update()
        for f in range(14, 20):
            queue._render_frame(sc, {"composite": False}, f, str(path(mode, f)))
    print("wide", bg, [delta(path("original", f), path("grouped", f)) for f in range(14, 20)], flush=True)
    fresing_render.unregister()


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), sys.argv[2])
