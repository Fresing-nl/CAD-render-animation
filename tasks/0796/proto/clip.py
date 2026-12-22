"""python clip.py <rock|wheels> <first> <last> <folder> [w h samples dx] – the frames of a Cycles clip (processor)."""
import sys, os, time, json
import scenes, bpy
c, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
w, h, sm = (list(map(int, sys.argv[5:8])) + [768, 432, 16][len(sys.argv[5:8]):])
dx = float(sys.argv[8]) if len(sys.argv) > 8 else .05
part = int(os.environ.get('PART', 0)); of = int(os.environ.get('OF', 1))
sc, W, i = getattr(scenes, c)(dx)
scenes.light(sc, (w, h), sm)
sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THR', 2))
x, y = i['at']; z = i['level']
scenes.camera(sc, *{'rock': ((x + 4.6, y - 5.0, z + 2.6), (x + 1.6, y + .2, z), 28), 'wheels': ((x + 6.0, y + 5.2, z + 2.1), (x - .2, y + .1, z + .1), 30)}[c])
os.makedirs(out, exist_ok=True)
ts, tr = [], []
sc.frame_set(1)
if c == 'rock': W.path = {f: W.path[1] for f in range(1, b + 1)}; sc.frame_end = b
for f in range(1, b + 1):
    t = time.time(); sc.frame_set(f); ts.append(time.time() - t)
    if f < a or (f - a) % of != part: continue
    sc.render.filepath = os.path.join(out, f'{f:04d}.png'); t = time.time(); bpy.ops.render.render(write_still=True); tr.append(time.time() - t); print(f, round(tr[-1], 1), flush=True)
json.dump(dict(water_s_per_frame=sum(ts) / len(ts), render_s_per_frame=sum(tr) / len(tr), kept_MB=W.bytes() / 1e6, solver=type(W.p).__name__, cells=[W.p.nx, W.p.ny]), open(os.path.join(out, f'times{part}.json'), 'w'))
