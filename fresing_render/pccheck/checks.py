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
DECK = os.path.join(DATA, "test_deck.step")                    # task 0895c
CRANE_B = os.path.join(DATA, "test_crane_b.step")
FACES = os.path.join(DATA, "test_faces_a.step")
PAINTED = os.path.join(DATA, "test_painted.step")     # task 0340: painted, bare and partly painted as Inventor writes them
COMPOSITE = os.path.join(DATA, "test_composite.step")  # task 0759: supplier files – bodies, surfaces, loose patches
BODIES_A = os.path.join(DATA, "test_bodies_a.step")    # task 0760: a supplier's unit as ONE part of many bodies
BODIES_B = os.path.join(DATA, "test_bodies_b.step")    # (its next revision: a bolt less, two bodies more)
CHAINS = os.path.join(DATA, "test_chains.step")  # task 0868b: a concept machine with plain blocks and discs
PLATFORMS = os.path.join(DATA, "test_platforms_a.step")  # task 0857e: a gangway on six cylinders, a table on three
RING_LIFT = os.path.join(DATA, "test_ring_lift.step")   # task 0857f: a scissor lift pushed by a lever and a rod
SWASHPLATE = os.path.join(DATA, "test_swashplate.step")  # … and a helicopter's swashplate
BALL_ENDS = os.path.join(DATA, "test_ball_ends_a.step")  # task 0857a: a platform on ball cylinders, a steering
READY_JOINTS = os.path.join(DATA, "test_ready_joints.step")  # task 0857c: a ball, a universal joint, a screw …
CAMS = os.path.join(DATA, "test_cams.step")             # task 0857b: a cam, a Geneva wheel, a planetary drive, a stop
SAME_PARTS = os.path.join(DATA, "test_same_parts.step")  # task 0769: 4 same winches (one odd), 6 same rollers
JETS = os.path.join(DATA, "test_jets.step")            # task 0898c: a water truck, a container, a hand nozzle, a pipe
FLOAT = os.path.join(DATA, "test_float.step")          # task 0840b: a buoy, a pallet, a crate on a davit, a steel block
MILL = os.path.join(DATA, "test_mill.step")
MILL_CABINET = os.path.join(DATA, "test_mill_cabinet.step")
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


def _tandem_beam(ctx):
    """0610's lift, shared by lifting.multi_slider, lifting.multi_sheet, web3d.multi_lift and video.multi_lift: two
    AT-100s "West" and "East" and a 12 t beam 9 m long on two lift points, proposed (lift 1.5 m, travel 3 m, set down) –
    the test tour's set-up of the set "multi_lift" (task 0613a: one set-up for both). Returns (scene, ld, it, seconds of
    Propose)."""
    import bpy

    from ..blender import workspaces
    from ..blender.tour_sets import multi_lift
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    scene.fresing.out_folder = os.path.join(ctx.work, "renders")
    try:
        ld, it, _pr, seconds = multi_lift.set_up_beam(scene, limit_by="PC check")
    except ValueError as exc:
        _check(False, str(exc))
    return scene, ld, it, seconds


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


from . import heavy  # noqa: E402,F401 - registers the Heavy lines (task 0033)
from . import stress  # noqa: E402,F401 - registers the Stress lines (task 0315)
