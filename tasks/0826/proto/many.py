"""Times and memory for 1, 50 and 500 vehicles of one level: python many.py <near|light|far> <out folder>. Half vans, half trucks,
ten of them different meshes (as different paints / set-ups would be), the rest copies that share those."""
import sys, os, time, resource, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
lv, out = sys.argv[1], sys.argv[2]
sys.argv = ["x", "none", "x"]
import bpy, scene, pictures as P
mem = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
sc = scene.reset(); scene.studio(sc)
base = mem(); t = time.time()
kinds = [P.vehicle("van" if i % 2 == 0 else "truck", lv, "white blue red silver yellow".split()[i // 2]) for i in range(2)]
print("MANY", lv, "make one van + one truck", round(time.time() - t, 1), "s", flush=True)
for i in range(2, 10):                                      # ten different meshes
    r = scene.copy(kinds[i % 2]); kinds.append(r)
    for c in r.children: c.data = c.data.copy(); c.color = (*P.looks.PAINT["white blue red silver yellow green orange grey".split()[i % 8]], 1)
have = list(kinds)
place = [(-(i // 10) * 8.5, (i % 10) * 4.0 - 18) for i in range(500)]
place.sort(key=lambda p: abs(p[0]) + abs(p[1] + 2) * .5)
def at(i): scene.put(have[i], place[i][0], place[i][1], 0, 0)
scene.camera(sc, (16, -14, 5.5), (-14, -1, 0), 28)
scene.render(sc, os.path.join(out, "warm.png"), 64, 36, 1)
for n in (1, 50, 500):
    t = time.time()
    while len(have) < n: have.append(scene.copy(kinds[len(have) % 10]))
    for i, r in enumerate(have):
        at(i)
        for c in r.children: c.hide_render = i >= n
    bpy.context.view_layer.update(); placed = time.time() - t
    s = scene.render(sc, os.path.join(out, f"{lv}_{n}.png"), 960, 540, 16)
    print("MANY", lv, n, "placed", round(placed, 2), "s, render", round(s, 1), "s, memory", round(mem() - base), "MB", flush=True)
