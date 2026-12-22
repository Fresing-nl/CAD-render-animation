import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
sc.render.resolution_percentage, sc.cycles.samples = 60, 8
for f in a[1:]:
    sc.frame_set(int(f)); sc.render.filepath = f"{a[0]}_{f}.png"; bpy.ops.render.render(write_still=True)
