"""The gear pair turning by one tooth (a loop), Cycles: render_clip.py <shapes.blend> <out dir> <width> <samples> <frames>"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); a = sys.argv
src = open(os.path.join(HERE, "render_parts.py")).read()
sys.argv = [a[0], a[1], a[2], a[3], a[4], "gears"]
src = src.replace('sc.render.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)', "PARTS = lib.objects(r); S = lib.data(r)['s']")
exec(compile(src, "render_parts.py", "exec"))
from mathutils import Matrix
import kinds
N = int(a[5]); r = [q for n, q in zip(names, roots) if n == "gears"][0]; P = lib.objects(r); s = lib.data(r)["s"]; c = kinds.Gears.centre2(s)
sc.render.use_persistent_data = True
for i in range(N):
    t = 2 * math.pi / s["z1"] * i / N
    P["Gear 1"].matrix_basis = Matrix.Rotation(t, 4, "Z")
    P["Gear 2"].matrix_basis = Matrix.Translation((c, 0, 0)) @ Matrix.Rotation(-t * s["z1"] / s["z2"], 4, "Z") @ Matrix.Translation((-c, 0, 0))
    sc.render.filepath = os.path.join(out, f"g{i:03d}.png"); bpy.ops.render.render(write_still=True)
