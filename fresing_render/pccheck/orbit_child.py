"""PC check Stress, line ``stress.orbit`` (task 0435, study 0415 V1): runs INSIDE a second Blender with a window.

The PC check itself runs in the background (no window, no 3D view), so ``stress.py`` saves the imported Stress project
and starts the app once more with a window and this script:

    <blender> -p 0 0 1920 1080 --app-template fresing_render <project.blend> --python orbit_child.py -- <answer.json> <n>

Once the window has drawn its 3D view (a draw handler) and 2 s more have gone by: the Solid view as the app set it, the
whole model in view, 3 warm-up pictures, then ``n`` pictures with the view turned 3° each – the 3D view drawn as a
mouse turn draws it (``wm.redraw_timer`` type DRAW, never DRAW_SWAP: that one waits for the screen's refresh and would
stop at 60 or 144 a second) and ONE pixel read back in a POST_PIXEL draw handler, so the graphics card has finished the
picture before the clock stops –, then up to 20 pictures with the overlays off, then a still redraw. The answer (JSON)
holds the numbers, the object and triangle counts, the renderer and the backend, or ``error``. Then Blender closes;
the PC check closes it itself when it hangs.

Stress uses only Blender. Full PC check also uses the installed extension to measure the rendered view at rest.
"""

from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time
import traceback

import bpy

WAIT_AFTER_DRAWN = 2.0          # s after the first drawn 3D view before the pictures start
WARM_UP = 3


def args() -> tuple[str, int]:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else os.environ.get("FRESING_ORBIT_OUT", "")
    n = int(argv[1]) if len(argv) > 1 else 60
    return out, max(3, n)


OUT, N = args()
VIEW_REST = "--view-rest" in sys.argv
TURN_DEG = 360.0 / N if VIEW_REST else 3.0
T_START = time.perf_counter()
STATE = {"draws": 0, "first_draw": None, "pixel": None}


def write(answer: dict) -> None:
    if not OUT:
        print("orbit_child:", json.dumps(answer), flush=True)
        return
    tmp = OUT + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(answer, fh, indent=1)
    for k in range(40):                 # the PC check sees the whole file or none
        try:
            os.replace(tmp, OUT)
            return
        except OSError:                 # Windows: a virus scan can hold a file it has just seen written
            if k == 39:
                raise
            time.sleep(0.1)


def main_view():
    """(window, area, region) of the largest 3D view: the app's main view."""
    best = None
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type != "VIEW_3D":
                continue
            for r in a.regions:
                if r.type == "WINDOW" and (best is None or r.width * r.height > best[2].width * best[2].height):
                    best = (w, a, r)
    return best


def on_draw():
    """POST_PIXEL in every 3D view: counts the drawn pictures and reads one pixel back, so the clock that times a
    picture stops only once the graphics card has finished it."""
    STATE["draws"] += 1
    if STATE["first_draw"] is None:
        STATE["first_draw"] = time.perf_counter()
    try:
        import gpu
        fb = gpu.state.active_framebuffer_get()
        STATE["pixel"] = fb.read_color(0, 0, 1, 1, 4, 0, "UBYTE")
    except Exception:  # noqa: BLE001 - a read-back that is not possible here: the draw call itself still counts
        STATE["pixel"] = None


HANDLE = bpy.types.SpaceView3D.draw_handler_add(on_draw, (), "WINDOW", "POST_PIXEL")


def draw_once(w, a, r) -> float:
    """One picture of the 3D view, in ms."""
    with bpy.context.temp_override(window=w, area=a, region=r):
        t0 = time.perf_counter()
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        return (time.perf_counter() - t0) * 1000.0


def turned(w, a, r, n: int, start_deg: float) -> list[float]:
    """``n`` pictures, the view turned TURN_DEG about the vertical each time (as a mouse turn does)."""
    from mathutils import Quaternion
    rv = a.spaces.active.region_3d
    q0 = rv.view_rotation.copy()
    out = []
    for k in range(n):
        rv.view_rotation = q0 @ Quaternion((0.0, 0.0, 1.0), math.radians(start_deg + TURN_DEG * (k + 1)))
        out.append(draw_once(w, a, r))
    rv.view_rotation = q0
    return out


def counts(scene) -> tuple[int, int]:
    """(mesh objects shown, triangles of those objects) – each mesh counted once per object that shows it."""
    import numpy as np
    per_mesh: dict = {}
    objs = tris = 0
    for o in scene.objects:
        if o.type != "MESH" or not o.visible_get():
            continue
        me = o.data
        n = per_mesh.get(me.name)
        if n is None:
            sizes = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get("loop_total", sizes)
            n = per_mesh[me.name] = int((sizes - 2).sum()) if len(sizes) else 0
        objs += 1
        tris += n
    return objs, tris


def summary(ms: list[float]) -> dict:
    if not ms:
        return {}
    s = sorted(ms)
    slow = s[int(len(s) * 0.9):] or s[-1:]
    med = statistics.median(s)
    return {"n": len(s), "median_ms": round(med, 2), "slowest10_ms": round(statistics.mean(slow), 2),
            "max_ms": round(s[-1], 2), "pictures_per_s": round(1000.0 / med, 2) if med > 0 else 0.0}


def measure() -> dict:
    import gpu
    scene = bpy.context.scene
    w, a, r = main_view()
    sp = a.spaces.active
    if sp.shading.type != "SOLID":
        sp.shading.type = "SOLID"
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_all(center=False)
    ans: dict = {"window": [w.width, w.height], "view": [r.width, r.height]}
    ans["renderer"] = gpu.platform.renderer_get()
    ans["vendor"] = gpu.platform.vendor_get()
    try:
        ans["backend"] = gpu.platform.backend_type_get()
    except AttributeError:
        ans["backend"] = getattr(bpy.context.preferences.system, "gpu_backend", "")
    ans["objects"], ans["triangles"] = counts(scene)
    ans["first_picture_s"] = round(STATE["first_draw"] - T_START, 2)        # the file was open; drawing data made
    warm = [draw_once(w, a, r) for _ in range(WARM_UP)]
    ans["warm_up_ms"] = [round(x, 1) for x in warm]
    ans["turning"] = summary(turned(w, a, r, N, 0.0))
    ov = sp.overlay.show_overlays
    sp.overlay.show_overlays = False
    try:
        ans["overlays_off"] = summary(turned(w, a, r, min(N, 20), 0.0))
    finally:
        sp.overlay.show_overlays = ov
    ans["still_ms"] = round(draw_once(w, a, r), 2)
    ans["read_back"] = STATE["pixel"] is not None
    ans["draws"] = STATE["draws"]
    return ans


def finish(answer: dict) -> None:
    answer["seconds_in_child"] = round(time.perf_counter() - T_START, 1)
    try:
        write(answer)
    except Exception:  # noqa: BLE001 - no answer: the PC check says the child stopped without one
        traceback.print_exc()
    finally:                            # the window never stays open because the answer could not be written
        try:
            bpy.types.SpaceView3D.draw_handler_remove(HANDLE, "WINDOW")
        except Exception:  # noqa: BLE001
            pass
        bpy.app.timers.register(quit_soon, first_interval=0.2)


def quit_soon():
    try:
        bpy.ops.wm.quit_blender()
    except Exception:  # noqa: BLE001 - the PC check closes the program when it is still there
        pass
    return None


def _rest():
    """Only Full PC check asks for the extra minute. Find the installed extension."""
    import importlib
    from types import SimpleNamespace
    # The startup template also ends with ".fresing_render" and loads first.
    # Installed extensions live under bl_ext.<repository>. Development
    # installs can register the package directly.
    package = next((n for n in sys.modules if n.startswith("bl_ext.") and n.endswith(".fresing_render")),
                   "fresing_render")
    check = importlib.import_module(package + ".pccheck.view_rest")
    return check.in_window(SimpleNamespace(measure=measure, main_view=main_view, STATE=STATE))


def tick():
    """Waits for the window's first drawn 3D view (+ WAIT_AFTER_DRAWN), then measures once."""
    if STATE["first_draw"] is None:
        if time.perf_counter() - T_START > 150:
            finish({"error": "the 3D view was never drawn"})
            return None
        if main_view() is None and time.perf_counter() - T_START > 30:
            finish({"error": "the window has no 3D view"})
            return None
        return 0.2
    if time.perf_counter() - STATE["first_draw"] < WAIT_AFTER_DRAWN:
        return 0.2
    try:
        if VIEW_REST:
            if "rest" not in STATE:
                STATE["rest"] = _rest()
            try:
                return next(STATE["rest"])
            except StopIteration as done:
                answer = done.value
        else:
            answer = measure()
    except Exception as exc:  # noqa: BLE001 - the answer says why, the PC check shows it
        answer = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-2000:]}
    finish(answer)
    return None


if bpy.app.background:
    write({"error": "Blender runs without a window here"})
else:
    bpy.app.timers.register(tick, first_interval=0.5, persistent=True)
