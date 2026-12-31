"""One ready train of the tree in the current folder: from its front, and whole from the side to one scale. argv: out folder, number."""
import json, math, os, sys, time
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "tools")]
import bpy
import machine_sheet as S, train_sheet as T
out, n = sys.argv[1], int(sys.argv[2])
scene = S.ready(14)
from fresing_render.blender import vehicle_rail as VR
from fresing_render.core.vehicles import train_uses as U, train_row as R, combination as C
got = U.ready()
i, name, sp = got[n]
t = time.time()
cam, sun = S.stage(scene)
scene.objects["floor"].location.z = -.75
tops = VR.put(scene, sp, 0, 0, 0, 0)
bpy.context.view_layer.update()
from fresing_render.blender import vehicles as B
for q in tops[:6]:
    B.set_level(q, 'NEAR')
total = R.of  # (length from the words)
T.track(scene, 100.0)
for q in list(scene.objects):
    if q.name in ("rail head", "rail", "rail.001", "rail head.001", "sleepers", "bed"):
        for k in range(1, 4):
            c = q.copy(); c.location.x = -200.0 * k; scene.collection.objects.link(c)
front = VR._faces(tops[0])[0].x
rear = VR._faces(tops[-1])[1].x
z = tops[0].matrix_world.translation.z
S.shoot(scene, cam, sun, f"{out}/{n:02d}_front.jpg", (front + 15, -12.5, 4.4), (front - 14, 0, 1.6), 38, .42, 1300, turn=-35)
cam.data.type = "ORTHO"
WIDE = 560.0
cam.data.ortho_scale = WIDE
cam.data.clip_end = 2000
scene.view_layers[0].use_pass_combined = True
S.shoot(scene, cam, sun, f"{out}/{n:02d}_side.jpg", (front - WIDE / 2 + 4, -200, 2.2), (front - WIDE / 2 + 4, 0, 2.2), 50, .0145, 2600, turn=30)
json.dump({"id": i, "name": name, "said": R.said(sp), "pulls": R.pulls(sp), "n": len(tops), "long": front - rear, "lines": [R.name_of(sp, a, b) for a, b in R.groups(sp)]}, open(f"{out}/{n:02d}.json", "w"))
print("DONE", n, name, round(front - rear, 1), round(time.time() - t))
