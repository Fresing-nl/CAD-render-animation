"""Task 0587: the solvers at work on the test tour's projects, for a sampling profiler.

    ~/venv/bin/py-spy record --native -r 50 -f raw -o <out>.txt --subprocesses -- \
        ~/venv/bin/python tasks/0587/run_solver.py <work dir> <set> [<set> …]

Each set runs inside a function named ``case_<set>`` (``split.py --group case`` groups by it): the set's project is
built as the test tour builds it (import, set-up, its animations built – that is where hoses, cables, drums, tracks,
coolant, chips, the toolpath and the sea are solved), opened again, every animation built once more and the clash
check run on it (as ``tests/test_tour_clash.py``). The seconds of each part go to <work dir>/times.json.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402

work = os.path.abspath(sys.argv[1])
os.makedirs(work, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, clash, tour  # noqa: E402

TIMES = {}


def one(sid):
    t = {}
    t0 = time.perf_counter()
    folder = os.path.join(work, "tour")
    out = tour.build_all(folder, "9.9.9", only=(sid,))
    t["build the set"] = time.perf_counter() - t0
    if out["errors"]:
        t["errors"] = str(out["errors"])[:300]
        return t
    tour.open_set(folder, "9.9.9", sid)
    sc = bpy.context.scene
    b = c = 0.0
    for a in list(sc.fresing.animations):
        t1 = time.perf_counter()
        animation.bake(sc, a)
        t2 = time.perf_counter()
        clash.check(sc, store=False)
        b += t2 - t1
        c += time.perf_counter() - t2
    t["Build again (every animation)"] = b
    t["clash check (every animation)"] = c
    t["animations"] = len(sc.fresing.animations)
    return t


for sid in sys.argv[2:]:
    f = type(one)(one.__code__.replace(co_name="case_" + sid, co_qualname="case_" + sid), globals())
    try:
        TIMES[sid] = f(sid)
    except Exception as e:                                   # noqa: BLE001 – a study: note it and go on
        TIMES[sid] = {"error": repr(e)[:300]}
    print("CASE", sid, json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in TIMES[sid].items()}),
          flush=True)
    json.dump(TIMES, open(os.path.join(work, "times.json"), "w"), indent=1)
