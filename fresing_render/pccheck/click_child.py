"""PC check Stress, line ``stress.click_level`` (task 0553d): runs INSIDE a second Blender with a window.

The PC check runs in the background, where Blender keeps no undo history and draws nothing, so ``stress.py`` saves the
imported Stress project and the objects of the levels a click selects (``<levels.json>``: names of "part", "level 1",
"top") and starts the app once more with a window and this script:

    <blender> -p 0 0 1920 1080 --app-template fresing_render <project.blend> --python click_child.py -- <answer.json>
        <levels.json>

Once the window has drawn its 3D view and 2 s more have gone by, for each level (3 rounds, each from the part alone):
the level selected object by object, then what Blender does after any selection – its update (``view_layer.update``),
the redraw of the 3D view with the selection's outline (``wm.redraw_timer`` type DRAW, the region tagged) and the undo
step a click pushes (``ed.undo_push``) – each timed. The answer (JSON) holds the medians in ms, or ``error``. Then
Blender closes; the PC check closes it itself when it hangs.

No Fresing code is needed here (plain ``bpy``), so it works whatever name Blender gave the installed package.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
import traceback

import bpy

WAIT_AFTER_DRAWN = 2.0
ROUNDS = 3
LEVELS = ("part", "level 1", "top")


def args() -> tuple[str, str]:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return (argv[0] if argv else ""), (argv[1] if len(argv) > 1 else "")


OUT, LEVELS_FILE = args()
T_START = time.perf_counter()
STATE = {"first_draw": None}


def write(answer: dict) -> None:
    if not OUT:
        print("click_child:", json.dumps(answer), flush=True)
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


def on_draw():
    if STATE["first_draw"] is None:
        STATE["first_draw"] = time.perf_counter()


HANDLE = bpy.types.SpaceView3D.draw_handler_add(on_draw, (), "WINDOW", "POST_PIXEL")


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


def ms(t0: float) -> float:
    return (time.perf_counter() - t0) * 1000.0


def select_only(vl, now: set, objs: list, active) -> set:
    """Changes the selection from ``now`` to ``objs`` object by object (as the app's click does), ``active`` active."""
    want = set(objs)
    for o in now - want:
        o.select_set(False)
    for o in want - now:
        o.select_set(True)
    vl.objects.active = active
    return want


def measure() -> dict:
    with open(LEVELS_FILE, encoding="utf-8") as fh:
        names = json.load(fh)
    by_name = {o.name: o for o in bpy.context.scene.objects}
    levels = {k: [by_name[n] for n in names[k] if n in by_name] for k in LEVELS}
    part = levels["part"][0]
    w, a, r = main_view()
    vl = bpy.context.view_layer
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_all(center=False)
        now = set(bpy.context.selected_objects)
        ans: dict = {"objects": len(by_name), "view": [r.width, r.height]}
        for key in LEVELS:
            got = {"select": [], "update": [], "redraw": [], "undo": []}
            for _k in range(ROUNDS):
                now = select_only(vl, now, levels["part"], part)        # from the part alone, not timed
                vl.update()
                now = set(bpy.context.selected_objects)    # the app's own handlers may have changed it
                a.tag_redraw()
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                t0 = time.perf_counter()
                now = select_only(vl, now, levels[key], part)
                got["select"].append(ms(t0))
                t0 = time.perf_counter()
                vl.update()
                got["update"].append(ms(t0))
                a.tag_redraw()                                         # redraw_timer draws only tagged regions
                t0 = time.perf_counter()
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                got["redraw"].append(ms(t0))
                t0 = time.perf_counter()
                bpy.ops.ed.undo_push(message="Select what you click")
                got["undo"].append(ms(t0))
            ans[key] = {k: round(statistics.median(v), 1) for k, v in got.items()}
            ans[key]["selected"] = len(levels[key])
    return ans


def finish(answer: dict) -> None:
    answer["seconds_in_child"] = round(time.perf_counter() - T_START, 1)
    try:
        write(answer)
    except Exception:  # noqa: BLE001 - no answer: the PC check says the child stopped without one
        traceback.print_exc()
    finally:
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


def tick():
    if STATE["first_draw"] is None or time.perf_counter() - STATE["first_draw"] < WAIT_AFTER_DRAWN:
        if time.perf_counter() - T_START > 600:
            finish({"error": "the 3D view was never drawn"})
            return None
        return 0.2
    try:
        answer = measure()
    except Exception as exc:  # noqa: BLE001 - every failure goes back to the PC check as text
        traceback.print_exc()
        answer = {"error": f"{type(exc).__name__}: {exc}"}
    finish(answer)
    return None


bpy.app.timers.register(tick, first_interval=0.5)
