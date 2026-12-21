"""Presses "Start queue" in the test project, on this PC or on the server, and waits for the end (the real Blender):
    blender --background --python press_start.py -- <project.blend> <out folder> <pc|server> [kinds]
prints one line per change of a job's message, as the panel shows them."""
import importlib, os, sys, time
import bpy
blend, out, where = sys.argv[sys.argv.index("--") + 1:][:3]
PKG = "bl_ext.user_default.fresing_render"
m = importlib.import_module(PKG)
hasattr(bpy.types.Scene, "fresing") or m.register()
queue, link = (importlib.import_module(f"{PKG}.blender.{n}") for n in ("queue", "server_link"))
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene.fresing
s.out_folder = out
link.set_on(where == "server")
SCALE = float(os.environ.get("SCALE", "0.25"))        # small pictures: this machine has no graphics card
spawn = queue._spawn


def small(qdir, exe=None):
    import json
    p = os.path.join(qdir, "queue.json")
    q = json.load(open(p, encoding="utf-8"))
    for j in q["jobs"]:
        j["scale"] = SCALE
    json.dump(q, open(p, "w", encoding="utf-8"))
    return spawn(qdir, exe)


queue._spawn = small
t0 = time.time()
qdir = queue.start(bpy.context)
print("QDIR", qdir, f"start took {time.time() - t0:.2f} s", flush=True)
said = {}
first = {}
while True:
    going = queue.sync(bpy.context.scene)
    for j in s.queue:
        now = (j.status, j.message)
        if said.get(j.job_id) != now:
            said[j.job_id] = now
            print(f"{time.time() - t0:6.1f} s  {j.kind:9} {j.status:8} {j.progress:3.0f} %  {j.message}", flush=True)
    if not going:
        break
    time.sleep(0.3)
print(f"ENDED after {time.time() - t0:.1f} s", [(j.status, j.output) for j in s.queue])
