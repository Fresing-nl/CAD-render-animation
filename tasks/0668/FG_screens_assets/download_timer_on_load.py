"""0668 G: libraries.download() hands the end of a download to the timer ``_run_done``, registered WITHOUT
persistent=True. Blender drops such timers when another project is opened. Proves the drop (bpy module) and what the
module's state then holds: a download that ends after the open stays "finishing" (``download`` refuses it again:
"already under way") and its ``done`` (asset_use.use on bpy.context) waits for the next download's timer - then runs
in whatever project is open then.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/download_timer_on_load.py"""
import os, sys, tempfile, threading, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ["FRESING_LIBRARIES_FILE"] = os.path.join(tempfile.mkdtemp(), "libraries.json")
import bpy
import fresing_render
from fresing_render.blender import libraries as LB
from fresing_render.core import asset_picker as AP
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
LB._run_done.__module__  # noqa
gate = threading.Event()
def hook(item, progress, cancel):
    gate.wait(5); return "/tmp/x"
def finish(item, path):
    return path
LB._SOURCE_HOOKS["t0668"] = {"download": hook, "finish": finish}
import types
item = AP.Item(key="t0668:hdri:a", kind="hdri", name="A", source="t0668", source_label="T", on_pc=False)
calls = []
# download() takes its window path (a thread + the timer) when not in the background: show it that path
LB.bpy = types.SimpleNamespace(app=types.SimpleNamespace(background=False, timers=bpy.app.timers), data=bpy.data,
                               context=bpy.context, types=bpy.types, ops=bpy.ops)
ok = LB.download(item, lambda p, e: calls.append((p, e, bpy.data.filepath)))
print("download started:", ok, "| _run_done timer registered:", bpy.app.timers.is_registered(LB._run_done))
bpy.ops.wm.read_homefile(use_empty=True)            # the user opens another project
print("after opening another project: _run_done timer registered:", bpy.app.timers.is_registered(LB._run_done))
gate.set(); time.sleep(0.5)
st = LB.DOWNLOADS["t0668:hdri:a"]
print("download's state after its thread ended:", st["state"], "| done called:", bool(calls),
      "| pending done calls:", len(LB._DONE_CALLS))
print("the same item can be downloaded again:", LB.download(item, None))
