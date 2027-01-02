"""1052c. Full PC check on a copy of the bundled village. Only the child has a window."""

from __future__ import annotations

import os
import sys
import time

IDLE = 60.0


def cards() -> str:
    """One reading per NVIDIA card. Utilisation and memory are for the entire card."""
    from ..core.render_pace import _nvidia_smi
    from .runner import _run_quiet
    rows = _run_quiet([_nvidia_smi(), "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                       "--format=csv,noheader,nounits"])
    readings = []
    for row in rows.splitlines():
        fields = row.rsplit(", ", 3)
        if len(fields) == 4:
            name, util, used, total = fields
            readings.append(f"{name} {util}% ({used} of {total} MiB)")
    return ", ".join(readings) or "Card load and memory unavailable"


def in_window(orbit):
    """Timer steps for the disposable window. Do not force any draw while timing rest."""
    import bpy
    from ..blender import render
    from .stress import current_memory_mb

    w, area, _region = orbit.main_view()
    view = area.spaces.active
    started, cpu = time.perf_counter(), time.process_time()
    ans = orbit.measure()
    ans["motion_cpu"] = 100 * (time.process_time() - cpu) / (time.perf_counter() - started)
    ans["motion_card"] = cards()
    ans["motion_ram"] = current_memory_mb()
    scene = w.scene
    view.shading.type = "RENDERED"
    yield 1.0
    if scene.cycles.preview_samples != render.PREVIEW_SAMPLES or not scene.cycles.use_preview_denoising:
        raise RuntimeError("The rendered view did not get Live preview settings")
    ans["preview"] = render.preview_device(scene)[0]
    # Blender doesn't expose the viewport sample counter to Python. Look for
    # a quiet interval and keep reporting any work that continues after it.
    for _ in range(30):
        before = orbit.STATE["draws"]
        yield 3.0
        if before == orbit.STATE["draws"]:
            break
    else:
        ans["busy"] = True
    updates = 0

    def changed(*args):
        nonlocal updates
        updates += 1

    bpy.app.handlers.depsgraph_update_post.append(changed)
    try:
        before = orbit.STATE["draws"]
        started, cpu = time.perf_counter(), time.process_time()
        yield IDLE
        ans["rest_cpu"] = 100 * (time.process_time() - cpu) / (time.perf_counter() - started)
        ans["redraws"] = orbit.STATE["draws"] - before
        ans["updates"] = updates
        ans["rest_ram"] = current_memory_mb()
        ans["rest_card"] = cards()
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(changed)
        view.shading.type = "SOLID"
    yield 0.3
    return ans


def results(ctx, ans):
    """Keep missing telemetry distinct from a measured zero."""
    if ans.get("error"):
        raise RuntimeError("The view check stopped. " + str(ans["error"])[:220])
    fps = ans["turning"]["pictures_per_s"]
    for phase in ("motion", "rest"):
        ctx.metric(phase + " CPU", round(ans[phase + "_cpu"], 2), "% of one core")
        ctx.metric(phase + " RAM", round(ans[phase + "_ram"]), "MiB")
        ctx.metric(phase + " card", ans[phase + "_card"])
    ctx.metric("turning", fps, "pictures/s")
    ctx.metric("preview device", ans["preview"])
    ctx.metric("redraws at rest", ans["redraws"])
    ctx.metric("scene updates at rest", ans["updates"])
    warning = "Preview was still busy after 90 seconds. " if ans.get("busy") else ""
    return (warning + f"{fps:g} pictures/s turning, {ans['rest_cpu']:.1f}% of one core at rest. "
            "Aim for under 2% and no scene updates in one minute. Card readings cover all programs.")


def window_program(ctx):
    """The village picture works even on a headless Windows host. A window
    needs OpenGL there and Blender can hang waiting for the missing driver."""
    from . import runner, stress
    from .core import Skipped
    if sys.platform == "win32" and not ctx.has_gpu and runner.no_gpu_expected():
        raise Skipped("Village rendered. No window here (no graphics card on this Windows test server).")
    exe = stress.orbit_program()
    if not exe:
        raise Skipped("Village rendered. Blender as a Python module has no window to turn or time at rest.")
    return exe


def run(ctx, crane):
    import bpy

    from ..blender import ops_real_place, render
    from . import stress
    scene = ctx.fresh(crane)
    ops_real_place.set_up_test(scene, side=160)
    scene.camera = ops_real_place.test_camera(scene, "View check")
    render.preview_settings(scene)
    # A repeatable Cycles rate with an exact number of samples. Redraws
    # cannot count samples, as one draw can contain several of them.
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 320, 180, 100
    c = scene.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = 8, False, False
    start = time.perf_counter()
    if "FINISHED" not in bpy.ops.render.render():
        raise RuntimeError("The village picture stopped")
    ctx.metric("320 × 180 including set-up", round(c.samples / (time.perf_counter() - start), 3), "samples/s")
    exe = window_program(ctx)
    folder = os.path.join(ctx.work, "view_rest")
    os.makedirs(folder, exist_ok=True)
    blend = os.path.join(folder, "Village.blend")
    answer = os.path.join(folder, "answer.json")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    cmd = stress.orbit_command(exe, blend, answer, 120 if ctx.has_gpu else 12)
    ans = stress.run_orbit_child(cmd + ["--view-rest"], answer, os.path.join(folder, "window.log"), timeout=420)
    return results(ctx, ans)
