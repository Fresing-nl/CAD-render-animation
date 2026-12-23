"""How far route 2's one simulation can be pulled: the falling water alone at 1 x, 1.5 x and 2 x the height (and 1.5 x the
width) before a plain dark wall, small: ``stretch.py <out.jpg>``."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib2 as L                        # noqa: E402
import bpy                              # noqa: E402
import r2                               # noqa: E402

sc, bvh, stones, wn, mesh = L.scene2()
for o in list(sc.objects):
    if o.type == "MESH":
        bpy.data.objects.remove(o)
m, n, out = L.material("wall")
n.put(out.inputs[0], n("ShaderNodeBsdfPrincipled", iBase_Color=(0.05, 0.05, 0.05, 1), iRoughness=0.8))
L.obj("back", [[L.X0 - 0.4, -30, -2], [L.X0 - 0.4, 30, -2], [L.X0 - 0.4, 30, 9], [L.X0 - 0.4, -30, 9]], [[0, 1, 2, 3]], {}, m, False)
L.obj("floor", [[L.X0 - 0.4, -30, L.FOOT], [L.X0 + 30, -30, L.FOOT], [L.X0 + 30, 30, L.FOOT], [L.X0 - 0.4, 30, L.FOOT]], [[0, 1, 2, 3]], {}, m, False)
mats = {"drop": L.mat_drops("d"), "foam": L.mat_drops("f", 0.86)}
at = -9.5
for st in ((1, 1, 1), (1.22, 1, 1.5), (1.41, 1, 2.0), (1, 1.5, 1)):
    w = 2.9 * st[1]
    at += w
    r2.Player(os.path.join(os.environ["FR2_SIM"], "r2_fall.npz"), mats, (0, at, 0), st).frame(40)
    at += w
L.light2(sc, "CYCLES", (1600, 480), 16)
L.P1.camera(sc, (L.X0 + 22, 1.9, 3.0), (L.X0, 1.9, 2.4), 32.0)
sc.render.image_settings.file_format = "JPEG"
sc.render.filepath = sys.argv[1]
bpy.ops.render.render(write_still=True)
