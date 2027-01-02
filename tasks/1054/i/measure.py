"""From the repository root with the Blender Python module. Set KM=1 for one district."""
import hashlib
import os
import sys
import time
import threading
import traceback
from pathlib import Path

import bpy
import numpy as np

sys.path[:0] = [os.getcwd(), 'tests', 'tools']
import fresing_render as app
from fresing_render.blender import make_place as mp, ops_real_place
from fresing_render.pccheck import town_check as tc
from fresing_render.core import place_store
import far_world

km = int(os.getenv("KM", 2))


def mb():
    return round(int(Path('/proc/self/statm').read_text().split()[1])*4096/1e6)


def sample():
    while True:
        time.sleep(0.25)
        for t in (threading.main_thread(), getattr(mp.job(), '_thread', None)):
            if not t or t.ident not in sys._current_frames():
                continue
            frames = traceback.extract_stack(sys._current_frames()[t.ident])
            if frames:
                print(' '.join(Path(f.filename).stem+':'+f.name + ':' + str(f.lineno) for f in frames[-9:]), file=log, flush=True)


def shapes(scene):
    """Include actual face boundaries, UVs and material assignments, even for coincident meshes."""
    rows = []
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        me = ob.data
        h = hashlib.sha256(np.asarray(ob.matrix_world, np.float32).tobytes())
        for data, key, width, dtype in ((me.vertices, "co", 3, np.float32), (me.loops, "vertex_index", 1, np.int32),
                                        (me.polygons, "loop_start", 1, np.int32), (me.polygons, "material_index", 1, np.int32),
                                        *((uv.data, "uv", 2, np.float32) for uv in me.uv_layers)):
            a = np.empty(len(data)*width, dtype)
            if a.size:
                data.foreach_get(key, a)
            h.update(a.tobytes())
        h.update(str([m.name if m else None for m in me.materials]).encode())
        rows.append((ob.name, h.hexdigest()))
    return sorted(rows)


def run():
    scene = bpy.context.scene
    maker = scene.fresing.maker
    maker.place_street, maker.place_gardens, maker.place_land, maker.place_far = 'MANY', True, True, True
    sq = place_store.Square.of(tc.LAT, tc.LON, km*1000. or 220.)
    far = far_world.World(tc.LAT, tc.LON, lambda x, y: np.zeros_like(x)).kept(sq) if km else None
    print('start', mb(), flush=True)
    job = mp.start(scene, lambda: tc.town(km), sq, 'NL', on_done=ops_real_place._made, far=(far, False) if km else None)
    last = ''
    while job.running:
        if job.words != last:
            last = job.words
            print(round(job.seconds, 2), mb(), last, flush=True)
        if not job._end:
            time.sleep(.05)
        else:
            mp.step(job)
    print(job.state, job.error, job.result.get("words"), mp.TIMES, mb(), flush=True)
    if job.state != "done":
        raise RuntimeError(job.error)
    rows = shapes(scene)
    Path(os.environ["TRACE"] + ".shapes").write_text("\n".join(f"{h} {k}" for k, h in rows))
    print(len(rows), hashlib.sha256(str(rows).encode()).hexdigest(), flush=True)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    app.register()
    log = open(os.environ['TRACE'], 'w')
    threading.Thread(target=sample, daemon=True).start()
    run()
