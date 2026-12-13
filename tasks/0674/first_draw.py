"""Task 0674: the first draw of the 3D view after an import, in the real app on a virtual screen (software drawing).

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 1920x1080x24" blender --app-template fresing_render \
        --python tasks/0674/first_draw.py -- <step> <out.jsonl> <label>

A timer step imports the file (the import waits in the timer: no window context), the next step draws the whole window
once (``wm.redraw_timer`` DRAW_WIN_SWAP – every region; the 3D view hands every mesh to the drawing code the first
time) and then 3 more times. The web machine has no graphics card: Blender draws with Mesa's software OpenGL here, so
these seconds say where the first frame's work is (building the draw data of every object, on the processor) more
than what the owner's card does.
"""
import importlib
import json
import os
import sys
import time

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
step, out_json, label = os.path.abspath(argv[0]), os.path.abspath(argv[1]), argv[2]
res = {"label": label, "step": os.path.basename(step)}


def draw_once() -> float:
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()
    t = time.perf_counter()
    bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    return time.perf_counter() - t


def step1():
    try:
        draw_once()                                   # the empty project drawn once (shaders made)
        import addon_utils
        P = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
        importlib.import_module(P + ".blender.workspaces").use_all(bpy.context.scene)
        t = time.perf_counter()
        r = bpy.ops.fresing.import_step(filepath=step, quality="normal")
        res["import s"] = round(time.perf_counter() - t, 2)
        res["result"] = sorted(r)
        T[0] = t
    except Exception as exc:  # noqa: BLE001
        res["error"] = repr(exc)
        finish()
        return None
    bpy.app.timers.register(wait, first_interval=0.1)
    return None


T = [0.0]


def wait():
    """The import runs as a modal job in the window: wait until the model is in the scene and the job is done."""
    roots = [o for o in bpy.context.scene.objects if o.get("fr_root")]
    msg = bpy.context.scene.fresing.last_message
    if not roots or msg.startswith("Importing") or msg == "Import started":
        if time.perf_counter() - T[0] > 1500:
            res["error"] = "timed out"
            finish()
            return None
        return 0.05
    res["import s"] = round(time.perf_counter() - T[0], 2)
    res["objects"] = len(bpy.data.objects)
    res["message"] = msg
    bpy.app.timers.register(step2, first_interval=0.01)
    return None


def step2():
    try:
        res["first draw s"] = round(draw_once(), 2)
        res["next draws s"] = [round(draw_once(), 3) for _ in range(3)]
    except Exception as exc:  # noqa: BLE001
        res["error"] = repr(exc)
    finish()
    return None


def finish():
    with open(out_json, "a") as fh:
        fh.write(json.dumps(res) + "\n")
    print("F0674", json.dumps(res), flush=True)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(step1, first_interval=3.0)
