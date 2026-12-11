"""The lines of the PC check: one function per main function of the app, run on the test models in
``data/`` (generic models made by tools/make_test_*.py, never the owner's files).

Every line is a function ``fn(ctx)`` registered with ``@line(...)``. It returns a short note (or
None), raises an exception when the function does not work (reported as FAILED with the reason) and
``Skipped`` when it does not apply here (for example no graphics card). ``ctx`` (runner.Context) holds
the helpers: ``ctx.fresh(model)`` for a new project with a test model, ``ctx.metric()`` for numbers
compared with the last runs, ``ctx.picture()`` for a rendered picture, ``ctx.need_gpu()``.

A task that adds something the owner can see adds its line in ``lines/<area>.py`` (task 0585d1: one file per area,
each line moved there unchanged), with ``since`` = the version it comes in and ``order=`` = its place in the run
(CLAUDE.md section 6). This file keeps what more than one area uses: the test models' paths, the ``line`` decorator and
the helpers; at its end it loads ``lines/*.py`` in name order, puts what they define in its own names (so
``checks._ob``, ``checks.MILL`` ... still work for the Heavy / Stress lines, tests and tools) and sorts the lines by
``order=``. Lines run in that order.
"""


from __future__ import annotations

import math
import os
import re
import shutil
import time

from .core import Cancelled, Line, Skipped

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKS_FILE = os.path.abspath(__file__)           # task 0585d1: lines moved to lines/<area>.py find the package through it
DATA = os.path.join(HERE, "data")
MACHINE = os.path.join(DATA, "test_machine.step")
MATERIALS = os.path.join(DATA, "test_materials.step")
CRANE_A = os.path.join(DATA, "test_crane_a.step")
CRANE_B = os.path.join(DATA, "test_crane_b.step")
FACES = os.path.join(DATA, "test_faces_a.step")
PAINTED = os.path.join(DATA, "test_painted.step")     # task 0340: painted, bare and partly painted as Inventor writes them
MILL = os.path.join(DATA, "test_mill.step")
DECALS = os.path.join(DATA, "test_decals_a.step")
WELDMENT = os.path.join(DATA, "test_weldment.step")
GANTRY = os.path.join(DATA, "test_gantry.step")
WAYCOVER = os.path.join(DATA, "test_waycover_b.step")
PATHS = os.path.join(DATA, "test_paths_a.step")
SPOOL = os.path.join(DATA, "test_spool.step")
SEA_CABLE = os.path.join(DATA, "test_sea.step")
SEQUENCE = os.path.join(DATA, "test_sequence.step")

LINES: list[Line] = []
Q, F, OWN, H = "quick", "full", "own", "heavy"


def line(id: str, title: str, since: str, modes=(F,), requires=(), what: str = "", expected: int = 0,
         shows: str = "", not_shown: str = "", limit: float = 0.0, order: int = 0):
    """Registers a PC-check line. ``order`` = its place in the run (task 0585d1): the lines of ``lines/<area>.py`` are
    sorted by it once all files are loaded (10, 20, 30 ...; a number between two neighbours puts a line between them)."""
    def deco(fn):
        LINES.append(Line(id, title, since, tuple(modes), fn, tuple(requires), what, expected, shows, not_shown,
                          limit, order))
        return fn
    return deco


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _ob(scene, name, n=0):
    from ..blender import build
    hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name), key=lambda o: o.get(build.PROP_UID))
    if len(hits) <= n:
        raise RuntimeError(f"the test model has no part '{name}'")
    return hits[n]


def _update():
    import bpy
    bpy.context.view_layer.update()


def _check(cond: bool, message: str) -> None:
    if not cond:
        raise RuntimeError(message)


def _boom_joint(scene):
    """The crane's boom turns about its pin (picked like a click on the pin's round face), + turns it up; the
    luffing cylinder follows it (task 0122). The same joint as the test tour's."""
    from ..blender import tour
    return tour._boom_joint(scene)


def _tip(scene):
    from mathutils import Vector
    from ..blender import tour
    return _ob(scene, "BOOM").matrix_world @ Vector((tour.CRANE_BOOM, 0, 0))


def _wait_queue(scene, minutes: float):
    from ..blender import queue
    from . import runner
    t0 = time.time()
    while queue.is_running(scene) and time.time() - t0 < minutes * 60:
        if runner.cancel_requested():
            queue.kill(scene)
            raise Cancelled("cancelled")
        time.sleep(0.5)
    if queue.is_running(scene):
        queue.kill(scene)
        raise RuntimeError(f"the queue did not finish within {minutes:.0f} minutes")
    queue.sync(scene)


def _queue_job(ctx, scene, kind, minutes=10.0, **kw):
    """Add one job, start the background queue, wait; returns the finished job."""
    import bpy

    from ..blender import queue
    s = scene.fresing
    for i in reversed(range(len(s.queue))):
        s.queue.remove(i)
    queue.add_job(scene, kind, **kw)
    time.sleep(1.05)            # a queue started in the same second as the last one would reuse its folder
    qdir = queue.start(bpy.context)
    _wait_queue(scene, minutes)
    job = s.queue[-1]
    if job.status != "DONE":
        raise RuntimeError(f"{job.status}: {job.message} | {queue.log_tail(qdir, 8)}")
    return job


def _small_output(s, w=320, h=180):
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = w, h


# ---------------------------------------------------------------------------
# scene: surroundings, light, cameras
# ---------------------------------------------------------------------------

def _cpu_still(ctx, scene, key, title, model_check=True, quality="draft"):
    from ..blender import render
    s = scene.fresing
    s.use_gpu = False
    path = os.path.join(ctx.work, f"{key}.png")
    info = render.render_still(scene, s, quality, filepath=path)
    ctx.picture(path, key, title, model_check=model_check)
    return info


def _per_frame(message: str) -> float:
    try:
        return float(message.split(" s per frame")[0].split()[-1])
    except (ValueError, IndexError):
        raise RuntimeError(f"no time per frame in '{message}'") from None


def _mill_scene(ctx, scale: float = 1.0, x_mm: float = 50.0):
    """The test mill with X/Y/Z slides, a short slot (plunge 25 mm, then 50 mm along X), the flat end
    mill as bit and the block as workpiece. ``scale`` makes the program longer (Heavy), ``x_mm`` the slot."""
    import bpy
    from mathutils import Vector

    from ..blender import animation, joints, machining
    from ..core import machining as core
    if not core.available():
        raise RuntimeError("the Manifold library did not load: run Install.bat again")
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Mill", 0.0
    for j, start, dur, to in (("Z", 0.0, 0.4 * scale, -25.0), ("X", 0.4 * scale, 0.8 * scale, x_mm)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j, start, dur, "LINEAR"
        b.use_from, b.to_dist = True, to * 0.001
    frames = animation.bake(scene, a)["frames"]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bit = _ob(scene, "END MILL D10")
    bit.select_set(True)
    bpy.context.view_layer.objects.active = bit
    _check(bpy.ops.fresing.mill_add_bit() == {"FINISHED"}, "the bit could not be picked")
    bit.select_set(False)
    stock = _ob(scene, "STOCK 200x200x40")
    stock.select_set(True)
    bpy.context.view_layer.objects.active = stock
    _check(bpy.ops.fresing.mill_set_workpiece() == {"FINISHED"}, "the block could not be picked")
    return scene, frames, stock


def _finish_depth(x: float, y: float) -> float:
    """How deep (mm, below the block's top) the finishing program of ``_finish_scene`` runs at (x, y) mm."""
    return 2.0 + 0.8 * math.sin(x / 9.0) * math.cos(y / 7.0)


def _finish_scene(ctx, xs, ys, seconds: float = 6.0):
    """The test mill with a finishing program as a user would run it (task 0146): T1, a Ø10 ball (the part in the
    spindle, with the tool list's sizes), follows a wavy surface 1.2 to 2.8 mm deep in a zigzag over the points
    ``xs`` x ``ys`` (mm from the work zero, the middle of the block's top). A G-code step fitted into ``seconds``
    of video (milling reads the bit's path frame by frame: a frame should not hold hundreds of moves), built;
    milling is set up. Returns (scene, frames, block)."""
    import bpy
    from mathutils import Vector

    from ..blender import animation, gcode, joints, machining, tools
    from ..core import machining as core
    if not core.available():
        raise RuntimeError("the Manifold library did not load: run Install.bat again")
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    for ob, op in ((tool, bpy.ops.fresing.mill_add_bit), (stock, bpy.ops.fresing.mill_set_workpiece)):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        _check(op() == {"FINISHED"}, f"'{ob.name}' could not be picked for milling")
    tools.use_part(scene, tools.add_row(scene, "BALL", 1), tool)
    ball = tools.row_of(scene, 1)                   # (Use part reads the part's own shape, a flat end mill:
    ball.kind = "BALL"                              # the owner then picks the type and types the sizes)
    ball.diameter, ball.length, ball.flute_length = 0.010, 0.040, 0.025
    rows = ["(FINISHING RASTER)", "G21 G90 G94 G17 G54", "T1 M6", "S12000 M3",
            f"G0 X{xs[0]:.3f} Y{ys[0]:.3f} Z5", f"G1 Z{-_finish_depth(xs[0], ys[0]):.4f} F1200"]
    for k, y in enumerate(ys):
        for x in (xs if k % 2 == 0 else xs[::-1]):
            rows.append(f"G1 X{x:.3f} Y{y:.3f} Z{-_finish_depth(x, y):.4f}")
    rows += ["G0 Z10", "M5", "M30", ""]
    path = os.path.join(ctx.work, "pccheck_finish.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows))
    a = scene.fresing.animations.add()
    a.name, a.tail = "Finish", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path = "FIT", float(seconds), False
    b.gcode_file = path
    gcode.step_changed(scene, b)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    return scene, r["frames"], stock


def _top_of(scene, stock):
    """A function (x, y in mm from the work zero) -> how deep the milled block's top lies there, in mm below the
    work zero (the middle of the block's uncut top)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from ..blender import gcode
    me, mw = stock.data, stock.matrix_world
    bvh = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    zero = gcode.settings(scene).zero_empty.matrix_world.translation.copy()

    def depth(x, y):
        hit = bvh.ray_cast(zero + Vector((x * 0.001, y * 0.001, 0.1)), Vector((0, 0, -1)))
        _check(hit[0] is not None, f"nothing under ({x:.1f}, {y:.1f}) mm")
        return (zero.z - hit[0].z) * 1000.0
    return depth


def _load_lines() -> None:
    """Task 0585d1: imports every ``lines/<area>.py`` (name order), copies the names they define that this file does not
    have into its own, and sorts ``LINES`` by ``order=`` (a line without one comes last, in the order registered)."""
    import importlib
    import pkgutil
    import sys

    from . import lines as package
    for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda i: i.name):
        if info.name.startswith("_"):
            continue
        mod = importlib.import_module(f"{package.__name__}.{info.name}")
        for name, value in vars(mod).items():
            if not name.startswith("__") and name not in globals() and not isinstance(value, type(sys)):
                globals()[name] = value
    LINES.sort(key=lambda ln: ln.order or 10 ** 9)


_load_lines()

@line("maker.terrain", "Surroundings maker: the ground round the machine (terrain, brushes, ground kinds, map)",
      "0.2.466",
      what="Fresing > Surroundings maker…, Outdoor: a 120 m terrain at 0.5 m made round the test crane, hills kept "
           "flat round it, the crane's concrete pad, gravel / grass / sand painted, a raise stroke and a paint stroke "
           "dragged as the brush tool does (each touch's time with its tiles), the Map view's picture, saved and "
           "opened again; rendered small (processor, draft): judge the crane level on its grey pad among soft green "
           "hills with the painted patches")
def maker_terrain(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ..blender import cameras, maker_map, maker_terrain as M, ops_maker_terrain as O, render
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "terrain_make"), "the Outdoor tab's Make terrain button is missing")
    t0 = _time.perf_counter()
    t = M.set_up_test(scene)
    ctx.metric("terrain.make", _time.perf_counter() - t0, "s")
    note = M.check_text(scene)
    _check(not M.pad_off(scene), "the crane stands off its pad right after the terrain was made")
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    path = [(cx + 20.0 + 0.5 * i, cy - 20.0 + 0.25 * i) for i in range(40)]
    v0 = t.version
    dabs, per, worst = O.timed_stroke(scene, path, brush="RAISE", radius=6.0, strength=0.6)
    _check(dabs > 3 and M.current(scene).version > v0, f"the raise stroke made {dabs} touches and changed nothing")
    ctx.metric("terrain.raise_touch", per, "ms")
    ctx.metric("terrain.raise_touch_max", worst, "ms")
    pd, pper, _w = O.timed_stroke(scene, [(cx - 20.0 - 0.5 * i, cy + 15.0) for i in range(40)], brush="PAINT",
                                  radius=5.0, strength=1.0)
    _check(pd > 3, f"the paint stroke made {pd} touches")
    ctx.metric("terrain.paint_touch", pper, "ms")
    maker_map.refresh(scene)
    pic = maker_map.picture(scene)
    _check(pic is not None and pic.shape[:2] == M.current(scene).shape, "the Map view made no picture of the ground")
    base = M.current(scene).base.copy()
    paint = M.current(scene).paint.copy()
    blend = os.path.join(ctx.work, "maker_terrain.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    size = os.path.getsize(blend) / 1e6
    ctx.metric("terrain.project", size, "MB")
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    back = M.current(scene)
    _check(back is not None, "the terrain did not come back when the project was opened again")
    _check(np.array_equal(back.base, base), "the ground's heights differ after saving and opening the project")
    _check(float(np.abs(back.paint - paint).max()) <= 1.0 / 255.0 + 1e-6,
           "the painted ground kinds differ after saving and opening the project")
    _check(all(len(ob.data.vertices) for ob in M.tiles(scene)), "a tile of the ground is empty after opening")
    s = scene.fresing
    pts = np.array([(cx - 30.0, cy - 30.0, 0.0), (cx + 30.0, cy + 30.0, 0.0), (cx - 30.0, cy + 30.0, 6.0),
                    (cx + 30.0, cy - 30.0, 6.0)])
    cameras.add_camera(scene, "HIGH", 35.0, "PC check terrain", points=pts)
    _small_output(s)
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "maker_terrain.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "maker_terrain", "The ground round the test crane (processor, draft)", model_check=False)
    return (f"{note}; a raise touch {per:.1f} ms with its tiles (paint {pper:.1f} ms); project {size:.1f} MB; "
            f"render {info['seconds']} s")


from . import heavy  # noqa: E402,F401 - registers the Heavy lines (task 0033)
from . import stress  # noqa: E402,F401 - registers the Stress lines (task 0315)
