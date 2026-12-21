"""How much of a task's picture script is work a graphics card can take over? Runs the script of a finished task and
times every render: "before" = Blender and Cycles getting the scene ready (stays on the processor), "picture" = from
the first sample to the end (a card does this part, denoising too).
    python picture_time.py <script.py> <its arguments …>          (with bpy)
    blender -b --python picture_time.py -- <script.py> <its arguments …>"""
import atexit, json, os, runpy, sys, time
import bpy
from bpy.app.handlers import persistent
T0 = time.time()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
rows, now = [], {}


@persistent
def begin(*_a):
    now.clear()
    now["t"] = time.time()


@persistent
def stats(text, *_a):
    if "Sample" in str(text) and "first" not in now:
        now["first"] = time.time()


@persistent
def end(*_a):
    if "t" in now:
        t = time.time()
        rows.append((round(now.get("first", t) - now["t"], 2), round(t - now.get("first", t), 2)))
        now.clear()


def hang(*_a):
    h = bpy.app.handlers
    for lst, f in ((h.render_init, begin), (h.render_stats, stats), (h.render_complete, end)):
        if f not in lst:
            lst.append(f)


def say():
    a, b = sum(r[0] for r in rows), sum(r[1] for r in rows)
    print("PICTURES", json.dumps({"script": os.path.basename(argv[0]), "pictures": len(rows), "whole_s": round(time.time() - T0, 1),
                                  "before_s": round(a, 1), "picture_s": round(b, 1), "rows": rows}), flush=True)


atexit.register(say)
hang()
sys.argv = [argv[0], *(["--"] if "--" in sys.argv else []), *argv[1:]]
sys.path.insert(0, os.path.dirname(os.path.abspath(argv[0])))
runpy.run_path(argv[0], run_name="__main__")
say()
