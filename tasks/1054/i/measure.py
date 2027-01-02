"""From the repository root with the Blender Python module. Set KM=1 for one district."""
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
                print(' '.join(Path(f.filename).stem+':'+f.name for f in frames[-9:]), file=log, flush=True)


def run():
    scene = bpy.context.scene
    maker = scene.fresing.maker
    maker.place_street, maker.place_gardens, maker.place_land, maker.place_far = 'MANY', True, True, True
    sq = place_store.Square.of(tc.LAT, tc.LON, km*1000.)
    far = far_world.World(tc.LAT, tc.LON, lambda x, y: np.zeros_like(x)).kept(sq)
    print('start', mb(), flush=True)
    job = mp.start(scene, lambda: tc.town(km), sq, 'NL', on_done=ops_real_place._made, far=(far, False))
    last = ''
    while job.running:
        if job.words != last:
            last = job.words
            print(round(job.seconds, 2), mb(), last, flush=True)
        if not job._end:
            time.sleep(.05)
        else:
            mp.step(job)
    print(job.state, job.error, job.result, mp.TIMES, mb(), flush=True)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    app.register()
    log = open(os.environ['TRACE'], 'w')
    threading.Thread(target=sample, daemon=True).start()
    run()
