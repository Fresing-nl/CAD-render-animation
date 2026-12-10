"""Task 0586 (trial only): the real app window on a macOS arm64 runner.

    Blender --app-template fresing_render -p 0 0 1920 1080 --python tools/trial_0586/probe_gui.py
Prints "[GUI]" lines: the window, the left panel's stored width (ui_left.sizex_address), DPI numbers, the gpu backend;
takes a screenshot with macOS's screencapture and prints it small as base64 (the run's files cannot be fetched by the
chat). Quits by itself.
"""
import base64
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("TRIAL_OUT", "/tmp/fr_gui")
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
N = {"tick": 0}


def say(*a):
    print("[GUI]", *a, flush=True)


def shot(name, width=900):
    png = os.path.join(OUT, name + ".png")
    jpg = os.path.join(OUT, name + ".jpg")
    r = subprocess.run(["screencapture", "-x", png], capture_output=True, text=True, timeout=60)
    if not os.path.isfile(png):
        say("screencapture failed", r.returncode, r.stderr.strip())
        return
    subprocess.run(["sips", "-Z", str(width), "-s", "format", "jpeg", "-s", "formatOptions", "45", png,
                    "--out", jpg], capture_output=True, timeout=60)
    data = open(jpg, "rb").read()
    say(f"SHOT {name} {len(data)} bytes")
    b = base64.b64encode(data).decode()
    for i in range(0, len(b), 4000):
        print(f"[B64 {name}] {b[i:i + 4000]}", flush=True)
    print(f"[B64 {name}] END", flush=True)


def app_module():
    import addon_utils
    m = [x.__name__ for x in addon_utils.modules() if x.__name__.endswith("fresing_render")]
    return sys.modules.get(m[0]) if m else None


def report():
    import gpu
    say("gpu", gpu.platform.backend_type_get(), gpu.platform.renderer_get())
    prefs = bpy.context.preferences
    say("ui_scale(system)", prefs.system.ui_scale, "view.ui_scale", prefs.view.ui_scale, "pixel_size",
        prefs.system.pixel_size, "dpi", prefs.system.dpi)
    for w in bpy.context.window_manager.windows:
        say("window", w.width, w.height, w.screen.name, w.workspace.name)
        for a in w.screen.areas:
            regs = [(r.type, r.width, r.height) for r in a.regions]
            say("  area", a.type, a.width, a.height, regs)
    mod = app_module()
    say("app module", mod and mod.__name__)
    if not mod:
        return
    ui_left = sys.modules[mod.__name__ + ".blender.ui_left"]
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type != "VIEW_3D":
                continue
            for r in a.regions:
                if r.type in ("TOOLS", "UI"):
                    addr = ui_left.sizex_address(r)
                    import ctypes
                    say("sizex_address", r.type, r.width, "->", addr,
                        addr and ctypes.c_short.from_address(addr).value)
            try:
                say("ui_left.width", ui_left.width(a))
            except Exception as e:      # noqa: BLE001
                say("ui_left.width failed", e)


def tick():
    N["tick"] += 1
    t = time.time() - T0
    try:
        if N["tick"] == 1:
            say("first timer tick after", f"{t:.1f} s")
        if N["tick"] == 8:          # ~16 s: the app has tidied the window
            report()
            shot("start")
        if N["tick"] == 9:
            mod = app_module()
            # the crane test model, as a user would: Import STEP
            data = os.path.join(os.path.dirname(mod.__file__), "data") if mod else ""
            step_file = os.path.join(data, "test_crane_a.step")
            say("import", step_file, os.path.isfile(step_file))
            t1 = time.time()
            try:
                r = bpy.ops.fresing.import_step(filepath=step_file, quality="normal")
                say("import_step", r, f"{time.time() - t1:.1f} s")
            except Exception as e:      # noqa: BLE001
                say("import_step failed", type(e).__name__, e)
        if N["tick"] == 30:
            say("objects", len(bpy.data.objects))
            report()
            shot("imported")
        if N["tick"] >= 31:
            say("RESULT done")
            bpy.ops.wm.quit_blender()
            return None
    except Exception:       # noqa: BLE001
        traceback.print_exc()
        say("RESULT error")
        bpy.ops.wm.quit_blender()
        return None
    return 2.0


bpy.app.timers.register(tick, first_interval=2.0)
