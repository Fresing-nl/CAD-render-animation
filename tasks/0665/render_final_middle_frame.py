import bpy, sys, time
import importlib; render = importlib.import_module("bl_ext.user_default.fresing_render.blender.render")
argv = sys.argv[sys.argv.index("--") + 1:]
out, cam = argv[0], argv[1]
sc = bpy.context.scene
if cam != "-":
    sc.camera = bpy.data.objects[cam]
sc.frame_set((sc.frame_start + sc.frame_end) // 2)
render.apply_quality(sc, "final", use_gpu=False)
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = out
t = time.time()
bpy.ops.render.render(write_still=True)
print("FINAL", out, "frame", sc.frame_current, "of", sc.frame_end, "camera", sc.camera.name, "samples", sc.cycles.samples, round(time.time() - t), "s")
