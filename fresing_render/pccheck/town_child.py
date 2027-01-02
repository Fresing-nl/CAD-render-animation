"""One throwaway window for Stress. Time Make through undo and the first view of the finished town."""
import importlib
import json
import os
import sys
import time
import traceback

import bpy

answer = sys.argv[sys.argv.index("--") + 1]
clock = time.perf_counter
state = {}


def draw():
    if "done" in state and bpy.context.scene == state["scene"] and state["maker"].window_of(bpy.context):
        state.setdefault("draw", clock())


def finish(data):
    bpy.types.SpaceView3D.draw_handler_remove(handle, "WINDOW")
    with open(answer + ".part", "w", encoding="utf-8") as file:
        json.dump(data, file)
    os.replace(answer + ".part", answer)
    bpy.app.timers.register(quit_soon, first_interval=.2)


def quit_soon():
    bpy.ops.wm.quit_blender()


def begin():
    name = next(k for k in sys.modules if k.endswith("fresing_render.blender.make_place"))
    package = name.rsplit(".", 2)[0]
    mp = sys.modules[name]
    op = importlib.import_module(package + ".blender.ops_real_place")
    tc = importlib.import_module(package + ".pccheck.town_check")
    stress = importlib.import_module(package + ".pccheck.stress")
    km = 0 if stress.small() else 2
    win = bpy.context.window_manager.windows[0]
    scene = win.scene
    mk = scene.fresing.maker
    mk.place_street, mk.place_gardens, mk.place_land, mk.place_far = "MANY", True, True, True
    sq = op.place_store.Square.of(tc.LAT, tc.LON, km * 1000 or 220)
    op.set_square(scene, sq)
    with bpy.context.temp_override(window=win):
        bpy.ops.fresing.maker('EXEC_DEFAULT', True, tab='OUTDOOR')
        op.state(scene)["open"] = True
        bpy.ops.ed.undo_push(message="Before Make")

    def completed(job):
        op._made(job)
        state["done"] = clock()
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    a.tag_redraw()

    queue = importlib.import_module(package + ".blender.queue")
    state.update(start=clock(), last=clock(), gap=0., after_gap=0., scene=scene, mp=mp, maker=op.maker_window,
                 memory=stress.current_memory_mb, peak=0., high_water=queue._app_memory_mb)
    with bpy.context.temp_override(window=win):
        state["job"] = mp.start(scene, lambda: tc.town(km), sq, "NL", on_done=completed, far=(tc.Flat(0), False))


def tick():
    try:
        if not state:
            begin()
        now = clock()
        state["gap"] = max(state["gap"], now - state["last"])
        if "done" in state:
            # The last heartbeat before completion can include the whole switch and undo.
            state["after_gap"] = max(state["after_gap"], now - max(state["last"], state["done"]))
        state["last"] = now
        state["peak"] = max(state["peak"], state["memory"]())
        job = state["job"]
        if job.running:
            return .04
        if job.state != "done" or "done" not in state:
            raise RuntimeError(job.error or "Make stopped before the first view")
        if "draw" not in state:
            if now - state["done"] > 120:
                raise RuntimeError("The town was made but the view did not return")
            return .04
        if now - state["draw"] < 2:
            return .04
        times = state["mp"].TIMES
        finish(dict(make=state["done"] - state["start"], draw=state["draw"] - state["done"],
                    gap=state["gap"], after_gap=state["after_gap"], update=times["scene_update"], undo=times["undo"],
                    peak=max(state["peak"], state["high_water"]()[1]), houses=job.result["counts"]["buildings"],
                    work=times["work"], put=times["put"]))
    except Exception as exc:  # noqa: BLE001 - send the failure to the parent
        traceback.print_exc()
        finish({"error": str(exc) or type(exc).__name__})
    return None


handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), "WINDOW", "POST_PIXEL")
bpy.app.timers.register(tick, first_interval=2.)
