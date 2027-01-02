"""PC check "Heavy" (task 0033): longer, bigger tests that really load the PC.

A big machine is *made at run time* (``heavy_scene.py``, about 3,000 placed / 600 unique generic parts) and
deleted at the end; nothing of it is in the repository. The lines then import it, work with it, render
stills up to 4K and a real 10 s animation through the queue. ``FRESING_PCCHECK_HEAVY_SMALL=1`` shrinks every
size (a few hundred parts, 12 frames, 480 × 270) so GitHub and small machines run the same lines in minutes.

Round 1: scene, import, working with it, stills, video. Round 2 (from the owner's first Heavy run on a 24-core PC
with an RTX 3090: 7 lines in 12 minutes, so the sizes stay): Detailed halls, milling with chips at length,
playback under load, and the own-model Heavy lines (4K picture, a 3 s EEVEE video).
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
import time

import numpy as np

from . import core
from .checks import (CRANE_A, DATA, H, MILL, _boom_joint, _check, _mill_scene, _ob, _per_frame,  # noqa: F401
                     _queue_job, _update, line)

SMALL_ENV = "FRESING_PCCHECK_HEAVY_SMALL"
SMALL_EEVEE_SAMPLES = 8                          # the app's own renders use 64 (queue._setup_animation)


def small() -> bool:
    return os.environ.get(SMALL_ENV, "") == "1"


def sizes() -> dict:
    """Every size of the Heavy lines, full or scaled down."""
    if small():
        return dict(unique=60, placed=300, w=480, h=270, w4k=640, h4k=360, seconds=0.16, clip_seconds=0.12,
                    sheet=4, still_quality=("draft", "draft"), anim_res=("preview", "square"))
    return dict(unique=600, placed=3000, w=1920, h=1080, w4k=3840, h4k=2160, seconds=10.0, clip_seconds=3.0,
                sheet=8, still_quality=("preview", "final"), anim_res=("hd", "presentation"))


def peak_memory_mb() -> float:
    """The biggest memory this program (Blender) has used so far, in MB. Windows: the peak working set
    (GetProcessMemoryInfo); Linux: the peak resident size."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class COUNTERS(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(COUNTERS), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            c = COUNTERS()
            c.cb = ctypes.sizeof(COUNTERS)
            if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
                return c.PeakWorkingSetSize / 2 ** 20
        except Exception:  # noqa: BLE001
            pass
        return 0.0
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("VmHWM:"):
                    return int(ln.split()[1]) / 1024
    except OSError:
        pass
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except (ImportError, OSError):
        return 0.0


def _step(ctx) -> str:
    path = getattr(ctx, "heavy_step", "")
    if not path or not os.path.isfile(path):
        raise RuntimeError("the big test machine was not made")
    return path


def _memory(ctx) -> None:
    mb = peak_memory_mb()
    if mb:
        ctx.metric("peak memory", round(mb), "MB")


def _output(s, w, h):
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = w, h


def _hero(ctx, scene):
    """Product studio light and a three-quarter camera on the whole machine."""
    import bpy

    from ..blender import cameras
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.background = "COLOR"
    cameras.add_camera(scene, "ISO", name="Heavy hero")
    scene.camera.data.lens = 35.0                       # room for the parts that move in the video
    return s


# ---------------------------------------------------------------------------
# the scene
# ---------------------------------------------------------------------------

@line("heavy.scene", "Big test machine is made", "0.2.29", (H,), expected=60,
      what="A generic machine of about 3,000 placed parts is written as a STEP file in a temporary folder",
      shows="That the app's STEP writer/reader library works on a big assembly, and how fast this PC makes it",
      not_shown="Anything about your own parts: this machine is invented and is deleted afterwards")
def heavy_scene(ctx):
    from ..importer import runner as import_runner
    z = sizes()
    out = os.path.join(ctx.work, "heavy_machine.step")
    env = dict(os.environ)
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heavy_scene.py")
    t0 = time.time()
    r = subprocess.run([import_runner.python_executable(), script, out, str(z["unique"]), str(z["placed"])],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                       timeout=1800,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0 or not os.path.isfile(out):
        raise RuntimeError("the big test machine could not be written: " + (r.stderr or r.stdout).strip()[-300:])
    ctx.heavy_step = out
    ctx.metric("make", time.time() - t0, "s")
    ctx.metric("file size", round(os.path.getsize(out) / 1e6, 1), "MB")
    ctx.metric("parts placed", z["placed"], "")
    return f"{os.path.getsize(out) / 1e6:.0f} MB STEP file"


# the reader's stages in tree.json stats (task 0366): (key, metric name, runs on one core)
READER_STAGES = (
    ("seconds_parse", "reader: parse the file", True),
    ("seconds_transfer", "reader: transfer (shapes, names, colours, tree)", True),
    ("seconds_material_names", "reader: material names", True),
    ("seconds_hash", "reader: part keys", True),
    ("seconds_copy", "reader: copy parts to the helpers", True),
    ("seconds_mesh", "reader: meshing (wall time)", False),
    ("seconds_write", "reader: write the cache", True),
)
# the Blender side: (module, function, metric name) – each wrapped with a clock while the import runs
BLENDER_STAGES = (
    ("logic", "apply_rules", "Blender: sorting"),
    ("weld_cad", "after_import", "Blender: welds from the file"),
    ("logic", "rebuild_tree", "Blender: structure"),
    ("logic", "update_bounds", "Blender: bounds"),
    ("world", "apply", "Blender: surroundings"),
)


def import_stages(import_fn) -> dict:
    """Run ``import_fn()`` (an import that ends in ``ops_import.finish_import``) with a clock round each stage of the
    Blender side; returns {"blender": {metric name: s}, "reader": the root's ``tree.json`` stats, "root": root}.
    The meshes and objects come from ``build.LAST_TIMES`` (the meshes' time includes reading the cache)."""
    import importlib

    from ..blender import build
    clocks: dict = {}
    saved = []
    for mod_name, fn_name, key in BLENDER_STAGES:
        mod = importlib.import_module(f"..blender.{mod_name}", __package__)
        real = getattr(mod, fn_name)

        def timed(*a, _real=real, _key=key, **k):
            t = time.perf_counter()
            try:
                return _real(*a, **k)
            finally:
                clocks[_key] = clocks.get(_key, 0.0) + time.perf_counter() - t
        saved.append((mod, fn_name, real))
        setattr(mod, fn_name, timed)
    try:
        t0 = time.perf_counter()
        import_fn()
        total = time.perf_counter() - t0
    finally:
        for mod, fn_name, real in saved:
            setattr(mod, fn_name, real)
    import json

    import bpy
    roots = [o for o in bpy.context.scene.objects if o.get(build.PROP_ROOT)]
    root = max(roots, key=lambda o: o.get(build.PROP_IMPORTED, 0.0)) if roots else None
    try:
        stats = json.loads(root.get("fr_stats", "{}")) if root is not None else {}
    except ValueError:
        stats = {}
    blender = {"Blender: meshes": float(build.LAST_TIMES.get("meshes", 0.0)),
               "Blender: objects": float(build.LAST_TIMES.get("objects", 0.0))}
    blender.update(clocks)
    return {"blender": blender, "reader": stats, "root": root, "total": total}


def first_draw(scene, w: int, h: int, out: str, redraws: int = 3) -> tuple:
    """(first, next) seconds: the model drawn as the Solid view draws it (Workbench) – the first picture after the
    import (it hands every mesh to the graphics card) and the mean of the next ``redraws``. The PC check runs without
    a window, so a draw handler in a 3D view never runs: this picture stands in for the view's first frame."""
    import bpy

    from ..blender import cameras
    cameras.add_camera(scene, "ISO", name="Heavy first draw")
    r = scene.render
    before = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath)
    try:
        r.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        r.filepath = out
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        first = time.perf_counter() - t0
        t0 = time.perf_counter()
        for _ in range(redraws):
            bpy.ops.render.render(write_still=False)
        again = (time.perf_counter() - t0) / max(1, redraws)
    finally:
        r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = before
    return first, again


@line("heavy.import_stages", "Big machine: where the import time goes", "0.2.266", (H,), requires=("heavy.scene",),
      expected=90,
      what="Imports the big machine once more from its STEP file (the normal number of helpers) and times every stage: "
           "the reader's parse, transfer, meshing, cache, then Blender's meshes, objects, sorting, structure, bounds, "
           "surroundings and the first picture",
      shows="Which stages of an import use one core on your PC and which use all of them – the lead decides from it "
            "whether a bigger change to the reader (splitting the transfer over the cores) is worth it",
      not_shown="A model with real CAD surfaces (fillets, free forms read slower than this machine's planes and "
                "cylinders) and the 3D view's own first frame on your screen (the check runs without a window: a "
                "Solid-view picture stands in for it)")
def heavy_import_stages(ctx):
    step = _step(ctx)
    got = import_stages(lambda: ctx.fresh(step, quality="normal", read_again=True))
    st, bl = got["reader"], got["blender"]
    if not st:
        raise RuntimeError("the import wrote no stage times")
    for key, name, _single in READER_STAGES:
        if key in st:
            ctx.metric(name, float(st[key]), "s")
    helpers = int(st.get("mesh_helpers", 0) or 0)
    ctx.metric("reader: helpers used", helpers, "")
    if "seconds_part_total" in st:
        ctx.metric("reader: part-seconds (all parts' meshing added)", float(st["seconds_part_total"]), "s")
    if "seconds_biggest_part" in st:
        ctx.metric("reader: biggest part", float(st["seconds_biggest_part"]), "s")
    ctx.metric("reader: whole", float(st.get("seconds_total", 0.0)), "s")
    for name, sec in bl.items():
        ctx.metric(name, sec, "s")
    ctx.metric("import, whole", got["total"], "s")
    z = sizes()
    drawn = ", first draw not measured here (no graphics card)"
    if ctx.has_gpu:          # without one, drawing in this program can crash Blender (GitHub's Windows): the rest counts
        try:
            first, again = first_draw(ctx.scene_of("heavy.import_stages"), z["w"], z["h"],
                                      os.path.join(ctx.work, "first_draw.png"))
            ctx.metric("first draw (Solid view picture)", first, "s")
            ctx.metric("next draws, each", again, "s")
            drawn = f", first draw {first:.1f} s"
        except RuntimeError as exc:
            print("Fresing Render PC check: first draw not measured:", exc)
    single = sum(float(st.get(k, 0.0)) for k, _n, s1 in READER_STAGES if s1) + sum(bl.values())
    ctx.metric("on one core (reader + Blender)", single, "s")
    _memory(ctx)
    return (f"on one core {single:.1f} s (parse {float(st.get('seconds_parse', 0.0)):.1f}, transfer "
            f"{float(st.get('seconds_transfer', 0.0)):.1f}, Blender {sum(bl.values()):.1f}); meshing "
            f"{float(st.get('seconds_mesh', 0.0)):.1f} s on {helpers} helper{'s' if helpers != 1 else ''}{drawn}")


@line("heavy.import", "Big machine: import, build, sort", "0.2.29", (H,), requires=("heavy.scene",), expected=240,
      what="Reads the big STEP file on all cores, builds the objects and sorts the parts; then again from the cache",
      shows="Import speed on all your cores, build and sort time, how much memory the app needs for a big model",
      not_shown="Reading a STEP file from a slow network drive, or the extra memory of the helper programs")
def heavy_import(ctx):
    from ..blender import build
    from ..core import rules as R
    step = _step(ctx)
    t0 = time.time()
    scene = ctx.fresh(step, quality="normal", read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    t0 = time.time()
    scene = ctx.fresh(step, quality="normal")
    ctx.metric("from cache (build + sort)", time.time() - t0, "s")
    parts = list(build.iter_parts(scene))
    z = sizes()
    _check(len(parts) >= z["placed"] * 0.9, f"only {len(parts)} parts came in of about {z['placed']}")
    unsorted = sum(1 for o in parts if o.get(build.PROP_GROUP) == R.FALLBACK_GROUP)
    tris, seen = 0, set()
    for o in parts:
        if o.data.name in seen:
            continue
        seen.add(o.data.name)
        tris += len(o.data.polygons)
    ctx.metric("parts", len(parts), "")
    ctx.metric("unique parts", len(seen), "")
    ctx.metric("faces (unique)", round(tris / 1e6, 2), "M")
    ctx.metric("sorted", round(100.0 * (len(parts) - unsorted) / max(1, len(parts)), 1), "%")
    _memory(ctx)
    return f"{len(parts)} parts, {len(seen)} unique"


@line("heavy.import_into_project", "Big machine: imported into a crane project, then made the load", "0.2.507", (H,),
      requires=("heavy.scene",), expected=180,
      what="A new project with the AT-500 sample crane; the big STEP file imported into it (from the cache); the "
           "outlines the 3D view draws on the ground worked out once (every part of the machine an obstacle) and once "
           "more after a change; then every part of the machine made the load with Use selected parts and the outlines "
           "worked out with it",
      shows="Whether the app stays quick after an import into a project with a crane (it froze for minutes in "
            "0.2.506): the times in ms of the outlines and of Use selected parts on this PC",
      not_shown="The 3D view's own drawing on your screen (the check runs without a window), the import of a STEP "
                "file that is not in the cache yet")
def heavy_import_into_project(ctx):
    import bpy

    from ..blender import build, lifting, lifting_plan as LP, lifting_zones as LZ, logic, workspaces
    step = _step(ctx)
    bpy.ops.wm.read_homefile(use_empty=True)
    ctx.loaded = ("", "")                                   # the lines after this one import the machine anew
    scene = bpy.context.scene
    workspaces.use_all(scene)
    scene.fresing.out_folder = os.path.join(ctx.work, "renders")
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-500"), (8.0, 0.0, 0.0), math.pi)
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=step, quality="normal")
    _check(res == {"FINISHED"}, f"the import returned {res}: {scene.fresing.last_message}")
    ctx.metric("import into the crane project", time.time() - t0, "s")
    roots = [r for r in build.model_roots(scene) if r != crane.root]
    _check(len(roots) == 1, f"{len(roots)} models came in besides the crane")
    parts = [o for o in logic.descendants(roots[0], logic.cached_tree(scene)) if o.get(build.PROP_KIND) == "part"]
    LZ.forget()
    LP.forget()
    t0 = time.time()
    first = LP.outlines(scene, crane, None)
    ms_first = (time.time() - t0) * 1000.0
    ctx.metric("outlines after the import", ms_first, "ms")
    _check(len(first["obstacles"]) > 0, "no part of the machine was drawn as an obstacle")
    LZ.forget()
    LP.forget()
    t0 = time.time()
    LP.outlines(scene, crane, None)
    ctx.metric("outlines after a change", (time.time() - t0) * 1000.0, "ms")
    built = [0]
    real = logic.Tree.__init__

    def counted(self, *a, **k):
        built[0] += 1
        real(self, *a, **k)

    logic.Tree.__init__ = counted
    try:
        t0 = time.time()
        res = bpy.ops.fresing.lifting_load_selected("EXEC_DEFAULT", names="\n".join(o.name for o in parts))
        ms_load = (time.time() - t0) * 1000.0
    finally:
        logic.Tree.__init__ = real
    _check(res == {"FINISHED"}, f"Use selected parts returned {res}")
    ctx.metric("Use selected parts", ms_load, "ms")
    _check(built[0] <= 5, f"the part tree was built {built[0]} times for one load (once per part is the freeze)")
    ld = lifting.active_load(scene)
    LP.forget()
    t0 = time.time()
    got = LP.outlines(scene, crane, ld)
    ms_with = (time.time() - t0) * 1000.0
    ctx.metric("outlines with the load", ms_with, "ms")
    _check(len(got["load"]) == 1, f"the load is drawn as {len(got['load'])} outlines")
    _memory(ctx)
    return (f"{len(parts)} parts: outlines {ms_first:.0f} ms after the import, Use selected parts {ms_load:.0f} ms, "
            f"outlines with the load {ms_with:.0f} ms")


@line("heavy.work", "Big machine: tree, search, show only, explode, pose, save", "0.2.29", (H,),
      requires=("heavy.import",), expected=90,
      what="Structure list, search, Show only, explode, a pose, then save the project and open it again",
      shows="Whether the side panel stays quick with 3,000 parts, and how big the saved project is",
      not_shown="Drawing the 3D view live on your screen (the check runs without a window)")
def heavy_work(ctx):
    import bpy

    from ..blender import build, finder, joints, logic, states, tree
    from mathutils import Vector
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    t0 = time.time()
    logic.Tree(scene)
    ctx.metric("tree walk", time.time() - t0, "s")
    t0 = time.time()
    logic.rebuild_tree(scene)
    ctx.metric("structure list", time.time() - t0, "s")
    s.find_text = "BRACKET"
    t0 = time.time()
    found = finder.run_search(scene)
    ctx.metric("search", time.time() - t0, "s")
    _check(found > 0, "the search for BRACKET found nothing in the big machine")
    parts = [o for o in build.iter_parts(scene) if "BRACKET" in o.get(build.PROP_NAME, "")]
    t0 = time.time()
    tree.show_only(scene, parts[:200], "PC check")
    ctx.metric("show only", time.time() - t0, "s")
    tree.end_show_only(scene)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    n = states.explode(scene, root, 0.5)
    _update()
    ctx.metric("explode", time.time() - t0, "s")
    _check(n >= 2, f"explode moved only {n} subassemblies")
    states.reset_pose(scene)
    mod = _ob(scene, "MODULE 01")
    j = joints.create(scene, "ROTATE", [mod], mod.matrix_world.translation.copy(), Vector((0, 0, 1)), name="Heavy turn")
    t0 = time.time()
    joints.set_value(j, math.radians(30))
    _update()
    ctx.metric("pose", time.time() - t0, "s")
    path = os.path.join(ctx.work, "PC check heavy.blend")
    t0 = time.time()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    ctx.metric("save", time.time() - t0, "s")
    ctx.metric("project size", round(os.path.getsize(path) / 1e6, 1), "MB")
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=path)
    ctx.metric("open", time.time() - t0, "s")
    scene = bpy.context.scene
    _check(scene.fresing.joints.get("Heavy turn") is not None, "the joint is gone after opening the project again")
    joints.set_value(scene.fresing.joints.get("Heavy turn"), 0.0)
    _memory(ctx)
    return f"{found} names found, explode moved {n}"


@line("heavy.explode", "Big machine: exploded views", "0.2.380", (H,), requires=("heavy.import",), expected=60,
      what="Exploded views on the 3,000-part machine: Explode the whole machine, Explode one module, a piece dragged "
           "20 steps and let go, the Shown slider at 50 % and 100 %, the view deleted",
      shows="Whether Explode and dragging a piece stay quick on a big machine (the aim: Explode within a second, a drag "
            "step well under 50 ms)",
      not_shown="Drawing the piece's tint in the 3D view on your screen (the check runs without a window); models "
                "above 20,000 objects, which show boxes while the slider moves")
def heavy_explode(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import xviews
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    t0 = time.time()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    _update()
    ctx.metric("explode whole", time.time() - t0, "s")
    n_whole = xviews.STATS.get("show_pieces", 0)
    _check(n_whole >= 2, f"Explode moved only {n_whole} pieces of the big machine")
    mod = _ob(scene, "MODULE 01")
    _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new view could not be made")
    s.exploded_views[s.exploded_views_index].target = mod.get("fr_uid")
    t0 = time.time()
    bpy.ops.fresing.xv_explode()
    _update()
    ctx.metric("explode one module", time.time() - t0, "s")
    n_mod = xviews.STATS.get("show_pieces", 0)
    plan = xviews.plan(scene) or {}
    uid = next(iter(plan), "")
    _check(uid, "Explode of one module moved nothing")
    start = Vector(plan[uid][0])
    steps = []
    for i in range(20):
        t = time.perf_counter()
        xviews.move_piece(scene, uid, start + Vector((0.0, 0.0, 0.01 * (i + 1))), store=False)
        _update()
        steps.append(time.perf_counter() - t)
    t = time.perf_counter()
    xviews.move_piece(scene, uid, start + Vector((0.0, 0.0, 0.2)), store=True)
    _update()
    ctx.metric("release", time.perf_counter() - t, "s")
    ms = sorted(steps)[len(steps) // 2] * 1000.0
    ctx.metric("drag step", ms, "ms")
    st = xviews.state()
    t0 = time.time()
    st.shown = 50.0
    _update()
    ctx.metric("slider 50 %", time.time() - t0, "s")
    t0 = time.time()
    st.shown = 100.0
    _update()
    ctx.metric("slider 100 %", time.time() - t0, "s")
    while s.exploded_views:
        bpy.ops.fresing.xv_remove()
    _check(not xviews._S["touched"], "deleting the views did not put the parts back")
    _check(ms < 2000.0, f"a drag step takes {ms:.0f} ms: far too slow")
    _memory(ctx)
    return f"whole: {n_whole} pieces, one module: {n_mod}, drag step {ms:.1f} ms"


@line("heavy.part_show", "Big machine: a list row shows its parts", "0.2.404", (H,), requires=("heavy.import",),
      expected=60,
      what="The 3,000-part machine's parts shown as one list row in each look of Settings > Colours > Show a row's "
           "parts (tint + edges, edges only, tint only, see-through, rest faded), then one module of it; a part hidden "
           "while it shows",
      shows="How long a big row takes to show on this PC (the aim: well under a second) and how much memory its "
            "drawing needs; whether a very big row falls back to boxes and says so",
      not_shown="Drawing it in the 3D view on your screen (the check runs without a window: a draw's time shows in "
                "the Full check's pictures only)")
def heavy_part_show(ctx):
    from ..blender import part_show as PS
    from ..core import part_show as P
    scene = ctx.scene_of("heavy.import")
    parts = [o for o in scene.objects if o.type == "MESH" and o.visible_get()]
    _check(len(parts) >= 100, f"only {len(parts)} parts shown in the big machine")
    worst, note, n_parts = 0.0, "", 0
    try:
        for look in P.LOOK_KEYS:
            t0 = time.perf_counter()
            PS.show(scene, parts, kind="single", label="Whole machine", look=look)
            dt = time.perf_counter() - t0
            worst = max(worst, dt)
            ctx.metric(f"show all, {P.TITLES[look].lower()}", dt, "s")
            _check(PS.active()["kind"] == "single", f"{look}: the row is not shown")
            if look == P.TINT_EDGES:
                st = PS.stats()
                n_parts = int(st.get("parts", 0))
                ctx.metric("triangles", int(st.get("tris", 0)), "")
                ctx.metric("edge pieces", int(st.get("edges") or 0), "")
                note = PS._S["plan"].note
        t0 = time.perf_counter()
        PS.show(scene, [_ob(scene, "MODULE 01")], kind="single", label="MODULE 01", look=P.TINT_EDGES)
        ctx.metric("show one module", time.perf_counter() - t0, "s")
        n_mod = PS.active()["text"]
        PS.show(scene, parts, kind="single", label="Whole machine", look=P.TINT_EDGES)
        one = PS.held()["main"][0]
        one.hide_set(True)
        _update()
        PS.refresh()
        t0 = time.perf_counter()
        _check(PS.settle(), "hiding a part did not make the drawing again")
        ctx.metric("again after a part is hidden", time.perf_counter() - t0, "s")
        _check(PS.hidden() == 1, f"the label counts {PS.hidden()} hidden parts, not 1")
        one.hide_set(False)
    finally:
        PS.clear()
    _check(worst < 20.0, f"showing the whole machine takes {worst:.1f} s: far too slow")
    _memory(ctx)
    return (f"{n_parts} parts: slowest look {worst * 1000:.0f} ms{' (' + note + ')' if note else ''}; "
            f"one module: '{n_mod}'")


@line("heavy.freeways", "Big machine: realistic take-apart", "0.2.402", (H,), requires=("heavy.import",), expected=90,
      what="The realistic take-apart (each piece its own way out, in order) worked out on the 3,000-part machine: one "
           "module with the helper programs, then the whole machine; the Shown slider at 50 %",
      shows="How long working out the ways takes on a big machine and how many helper programs worked (the aim: one "
            "module within a few seconds, the whole machine within a minute), how many pieces found a way out",
      not_shown="The progress line and Cancel in the window (the check runs without a window: it works the same steps "
                "at once)")
def heavy_freeways(ctx):
    import bpy

    from ..blender import freeways, xviews
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    mod = _ob(scene, "MODULE 01")
    _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new view could not be made")
    v = s.exploded_views[s.exploded_views_index]
    v.target, v.kind = mod.get("fr_uid"), "REALISTIC"
    t0 = time.time()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    _update()
    ctx.metric("one module", time.time() - t0, "s")
    st = dict(freeways.STATS)
    ctx.metric("module pieces", st.get("pieces", 0), "")
    ctx.metric("module helpers", st.get("helpers", 0), "")
    _check(st.get("pieces", 0) >= 10 and st.get("out", 0) >= st["pieces"] // 2,
           f"one module: {st.get('out', 0)} of {st.get('pieces', 0)} pieces found a way out")
    v.target = ""
    t0 = time.time()
    bpy.ops.fresing.xv_explode()
    _update()
    ctx.metric("whole machine", time.time() - t0, "s")
    whole = dict(freeways.STATS)
    ctx.metric("pieces", whole.get("pieces", 0), "")
    ctx.metric("out", whole.get("out", 0), "")
    ctx.metric("stays", whole.get("stays", 0), "")
    ctx.metric("helpers", whole.get("helpers", 0), "")
    ctx.metric("jobs by helpers", whole.get("by_helpers", 0), "")
    _check(whole.get("out", 0) >= whole.get("pieces", 0) // 2,
           f"the whole machine: {whole.get('out', 0)} of {whole.get('pieces', 0)} pieces found a way out")
    t0 = time.time()
    xviews.state().shown = 50.0
    _update()
    ctx.metric("slider 50 %", time.time() - t0, "s")
    while s.exploded_views:
        bpy.ops.fresing.xv_remove()
    _memory(ctx)
    return (f"one module: {st.get('out', 0)} of {st.get('pieces', 0)} out ({st.get('helpers', 0)} helpers); whole: "
            f"{whole.get('out', 0)} of {whole.get('pieces', 0)} out, {whole.get('stays', 0)} stay, "
            f"{whole.get('rounds', 0)} rounds ({whole.get('helpers', 0)} helpers)")


# ---------------------------------------------------------------------------
# stills
# ---------------------------------------------------------------------------

def _still(ctx, scene, key, title, w, h, quality, gpu: bool):
    from ..blender import render
    s = scene.fresing
    _output(s, w, h)
    s.use_gpu = gpu
    path = os.path.join(ctx.work, f"{key}.png")
    info = render.render_still(scene, s, quality, filepath=path)
    device = info["device"]
    ctx.metric(key.replace("_", " "), info["seconds"], "s")
    ctx.picture(path, key, title, model_check=False, width=760,
                settings=f"{info['size'][0]} × {info['size'][1]}, Cycles {quality}, {device}")
    return info


@line("heavy.stills_cycles", "Big machine: Cycles pictures, HD and 4K", "0.2.29", (H,),
      requires=("heavy.import",), expected=420,
      what="The whole machine from a three-quarter view, Cycles on the graphics card: HD and 4K, Preview and Final",
      shows="How long a real picture of a big machine takes on your graphics card, at the sizes you deliver",
      not_shown="Graphics-card memory use (not readable here), or pictures with your own parts and materials")
def heavy_stills_cycles(ctx):
    from . import runner
    ctx.need_gpu()
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    _hero(ctx, scene)
    low, high = z["still_quality"]
    for key, title, w, h, q in (
            ("hd_preview", "Cycles HD, Preview", z["w"], z["h"], low),
            ("hd_final", "Cycles HD, Final", z["w"], z["h"], high),
            ("uhd_preview", "Cycles 4K, Preview", z["w4k"], z["h4k"], low),
            ("uhd_final", "Cycles 4K, Final", z["w4k"], z["h4k"], high)):
        runner.check_cancel()
        _still(ctx, scene, "cycles_" + key, title, w, h, q, True)
    _memory(ctx)
    return None


def _eevee_test(ctx, scene, res: str, fmt: str, key: str, title: str):
    """EEVEE time per frame through the queue (a time test of a short move), and its middle frame."""
    from ..blender import joints
    from mathutils import Vector
    j = scene.fresing.joints.get("Heavy turn")
    if j is None:
        mod = _ob(scene, "MODULE 01")
        j = joints.create(scene, "ROTATE", [mod], mod.matrix_world.translation.copy(), Vector((0, 0, 1)),
                          name="Heavy turn")
    a = scene.fresing.animations.get(key) or scene.fresing.animations.add()
    a.name, a.tail, a.quality, a.out_resolution, a.out_format = key, 0.0, "eevee", res, fmt
    if not len(a.blocks):
        b = a.blocks.add()
        b.kind, b.joint, b.duration, b.use_from, b.to_angle = "JOINT", j.name, 2.0, False, math.radians(30)
    from ..blender import queue
    if small():                                  # task 0882: 64 EEVEE samples are a minute without a graphics card
        os.environ[queue.EEVEE_SAMPLES_ENV] = str(SMALL_EEVEE_SAMPLES)     # read by the background renderer
    try:
        job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=30)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    finally:
        if small():
            os.environ.pop(queue.EEVEE_SAMPLES_ENV, None)
    ctx.metric(key.replace("_", " "), _per_frame(job.message), "s/frame")
    ctx.picture(job.output, key, title, model_check=False, gpu_optional=True, width=760,
                settings=f"{res.upper()} EEVEE, a middle frame of the time test")


@line("heavy.stills_eevee", "Big machine: EEVEE per frame, HD and 4K", "0.2.29", (H,),
      requires=("heavy.import",), expected=180,
      what="The same machine with Fast preview (EEVEE): time per frame at HD and at 4K, through the queue",
      shows="How smooth real-time rendering is with a big model at the two sizes",
      not_shown="Cycles quality: EEVEE is the quick preview engine")
def heavy_stills_eevee(ctx):
    from . import runner
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    _hero(ctx, scene)
    scene.fresing.use_gpu = ctx.has_gpu
    small_run = small()
    combos = (("preview" if small_run else "hd", "square" if small_run else "presentation",
                                  "eevee_hd", "EEVEE HD per frame"),
                                 ("preview" if small_run else "4k", "square" if small_run else "presentation",
                                  "eevee_4k", "EEVEE 4K per frame"))
    for res, fmt, key, title in combos[:1] if small_run else combos:       # scaled down: one size is enough
        runner.check_cancel()
        _eevee_test(ctx, scene, res, fmt, key, title)
    _memory(ctx)
    return None


# ---------------------------------------------------------------------------
# a real animation through the queue
# ---------------------------------------------------------------------------

def _heavy_animation(ctx, scene, name: str, seconds: float, quality: str):
    """Steps on the big machine: a joint turns a module, another module slides, a motor runs a third."""
    from ..blender import joints
    from mathutils import Vector
    z = sizes()
    mods = [_ob(scene, f"MODULE {i:02d}") for i in (1, 2, 3)]
    j1 = scene.fresing.joints.get("Heavy turn") or joints.create(
        scene, "ROTATE", [mods[0]], mods[0].matrix_world.translation.copy(), Vector((0, 0, 1)), name="Heavy turn")
    j2 = scene.fresing.joints.get("Heavy slide") or joints.create(
        scene, "SLIDE", [mods[1]], mods[1].matrix_world.translation.copy(), Vector((1, 0, 0)), name="Heavy slide")
    j3 = scene.fresing.joints.get("Heavy motor")
    if j3 is None:
        j3 = joints.create(scene, "ROTATE", [mods[2]], mods[2].matrix_world.translation.copy(), Vector((0, 0, 1)),
                           name="Heavy motor")
        joints.set_motor(scene, j3, True)
    turn, slide, motor = "Heavy turn", "Heavy slide", "Heavy motor"  # (a new joint moves the list: names, task 0809)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail, a.quality, a.video = name, "25", 0.0, quality, "MP4"
    a.out_resolution, a.out_format = z["anim_res"]
    third = seconds / 3.0
    for kind, joint, start, extra in (("JOINT", turn, 0.0, {"to_angle": math.radians(90)}),
                                      ("JOINT", slide, third, {"to_dist": 4.0}),
                                      ("MOTOR", motor, 2 * third, {"speed_rpm": 15.0})):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = kind, joint, start, third, "LINEAR"
        if kind == "JOINT":
            b.use_from = False
        for k, v in extra.items():
            setattr(b, k, v)
    return a


def _frames_of(job) -> list:
    folder = job.output[:-4]
    return sorted(f for f in os.listdir(folder) if f.endswith(".png"))


def _check_video(ctx, job, a, expected_frames: int, t_start: float, key: str, title: str, settings: str) -> str:
    """The numbers and pictures of a finished queue video: frames, file, motion visible, no black frames."""
    import bpy

    from . import runner
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    frames = _frames_of(job)
    _check(abs(len(frames) - expected_frames) <= 1,
           f"{len(frames)} frames were rendered, {expected_frames} expected")
    folder = job.output[:-4]
    try:
        clip = bpy.data.movieclips.load(job.output)
        try:
            dur, size = clip.frame_duration, tuple(clip.size)
        finally:
            bpy.data.movieclips.remove(clip)
    except Exception as exc:  # noqa: BLE001 - say what is wrong in plain words
        raise RuntimeError(f"the video file does not open: {exc}") from exc
    _check(abs(dur - len(frames)) <= 2, f"the video has {dur} frames, the pictures {len(frames)}")
    n = min(len(frames), sizes()["sheet"])
    idx = sorted({round(i * (len(frames) - 1) / max(1, n - 1)) for i in range(n)})
    pics = [runner.read_pixels(os.path.join(folder, frames[i])) for i in idx]
    for i, px in zip(idx, pics):
        bad = core.picture_problems(px, False)
        _check(not bad, f"frame {i + 1} is {'; '.join(bad)}")
    diff = core.picture_difference(core.thumbnail(pics[0]), core.thumbnail(pics[-1]))
    _check(diff is not None and diff > 0.002, "the first and the last frame look the same: nothing moves")
    ctx.picture_pixels(core.contact_sheet(pics, cols=4), key + "_sheet", title + ": contact sheet", False,
                       width=760, settings=f"{len(idx)} frames across the video; {settings}")
    ctx.picture_pixels(pics[-1], key + "_last", title + ": last frame", False, width=760, settings=settings)
    total = time.time() - t_start
    first = min(os.path.getmtime(os.path.join(folder, f)) for f in frames)
    ctx.metric("frames", len(frames), "")
    ctx.metric("total", total, "s")
    ctx.metric("per frame", total / max(1, len(frames)), "s/frame")
    ctx.metric("start-up", max(0.0, first - t_start), "s")
    ctx.metric("video size", round(os.path.getsize(job.output) / 1e6, 1), "MB")
    ctx.metric("moves", round(diff, 3), "")
    _ = size
    return f"{len(frames)} frames, {size[0]} × {size[1]}, {total:.0f} s"


@line("heavy.video_eevee", "Big machine: 10 s EEVEE video, rendered fully", "0.2.29", (H,),
      requires=("heavy.import",), expected=420,
      what="A joint, a slide and a motor move the machine for 10 s (250 frames); the queue renders every frame "
           "(EEVEE, 1920 × 1080) and makes the MP4",
      shows="Time per frame over a long run, the queue's start-up, that the video has all frames and moves",
      not_shown="Cycles video quality, or the cylinders and mechanisms (those are in the Full check)")
def heavy_video_eevee(ctx):
    from . import runner
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    _hero(ctx, scene)
    scene.fresing.use_gpu = ctx.has_gpu
    a = _heavy_animation(ctx, scene, "Heavy EEVEE", z["seconds"], "eevee")
    runner.check_cancel()
    t0 = time.time()
    try:
        job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=60)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    return _check_video(ctx, job, a, round(z["seconds"] * 25) + 1, t0, "eevee_video", "EEVEE video",
                        f"{a.out_resolution}, EEVEE, {z['seconds']:.0f} s, 25 frames/s")


@line("heavy.video_cycles", "Big machine: Cycles Preview clip", "0.2.29", (H,),
      requires=("heavy.import",), expected=420,
      what="A shorter clip (3 s, 75 frames) rendered with Cycles Preview on the graphics card through the queue",
      shows="Time per frame of a real Cycles animation with a big model",
      not_shown="Final-quality animations (those take much longer)")
def heavy_video_cycles(ctx):
    from . import runner
    ctx.need_gpu()
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    _hero(ctx, scene)
    scene.fresing.use_gpu = True
    a = _heavy_animation(ctx, scene, "Heavy Cycles", z["clip_seconds"], "preview")
    runner.check_cancel()
    t0 = time.time()
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=60)
    out = _check_video(ctx, job, a, round(z["clip_seconds"] * 25) + 1, t0, "cycles_video", "Cycles video",
                       f"{a.out_resolution}, Cycles Preview, {z['clip_seconds']:.0f} s")
    _memory(ctx)
    return out


# ---------------------------------------------------------------------------
# round 2: Detailed halls, milling with chips at length, playback under load
# ---------------------------------------------------------------------------

@line("heavy.halls", "Big machine: CNC hall and open sea, Detailed", "0.2.32", (H,), requires=("heavy.import",),
      expected=150,
      what="The big machine in the CNC hall and on the open sea with Detailed surroundings, Cycles Preview at HD "
           "on the graphics card",
      shows="What the Detailed surroundings (real waves, the whole hall) add to the render time of a big model",
      not_shown="The Simple surroundings (the Full check renders those) or halls with your own photos")
def heavy_halls(ctx):
    from ..blender import surroundings
    from . import runner
    ctx.need_gpu()
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    s = _hero(ctx, scene)
    low = z["still_quality"][0]
    for kind, key, title in (("CNC", "hall_detailed", "CNC hall, Detailed"), ("SEA", "sea_detailed", "Open sea, Detailed")):
        runner.check_cancel()
        s.env_detail = "DETAILED"
        s.background = kind
        _check(surroundings.root_object() is not None, f"the {title.lower()} was not built")
        _still(ctx, scene, key, title, z["w"], z["h"], low, True)
    s.background = "COLOR"
    s.env_detail = "SIMPLE"
    _memory(ctx)
    return None


@line("heavy.milling", "Milling: a long cut with chips", "0.2.32", (H,), expected=150,
      what="The test mill cuts a long slot (more than 100 frames); chips Realistic are worked out; the time per "
           "frame with and without chips",
      shows="How the milling view and the chips cope with a long program: work-out time, ms per frame, faces left in the block",
      not_shown="A real CNC program with thousands of moves (the G-code demo is a hand test on your machine)")
def heavy_milling(ctx):
    from ..blender import chips, machining
    z = sizes()
    scale = 0.15 if small() else 4.0                  # seconds of the program: about 100+ frames when full size
    chips.forget()
    scene, frames, stock = _mill_scene(ctx, scale=scale, x_mm=60.0 if small() else 150.0)
    if not small():
        _check(frames >= 100, f"the long cut has only {frames} frames")
    t0 = time.time()
    machining.sample(scene)
    ctx.metric("read motion", time.time() - t0, "s")
    probes = sorted({max(1, round(frames * i / 20)) for i in range(1, 21)})

    def scrub() -> float:
        t = time.time()
        for f in probes:
            scene.frame_set(f)
        return (time.time() - t) * 1000.0 / len(probes)

    machining.settings(scene).chips = "NONE"
    ctx.metric("per frame, no chips", scrub(), "ms/frame")
    t0 = time.time()
    machining.settings(scene).chips = "REALISTIC"
    scene.frame_set(frames)
    ctx.metric("chips work out", time.time() - t0, "s")
    ctx.metric("per frame, chips", scrub(), "ms/frame")
    me = machining.settings(scene).cut_mesh
    _check(me is not None and stock.data is me, "the block does not show its cut")
    ctx.metric("block faces", len(me.polygons), "")
    ctx.metric("frames", frames, "")
    _memory(ctx)
    return f"{frames} frames, {len(me.polygons)} faces in the block"


@line("heavy.milling_finish", "Milling: a long finishing program (height map)", "0.2.117", (H,), expected=30,
      what="The test mill runs a finishing program of 40,000 points (a Ø10 ball follows a wavy surface over "
           "100 x 60 mm, passes 0.3 mm apart) as a G-code step; the block is worked out to the end as a height map "
           "(Fast 3-axis passes), then 20 frames one after the other",
      shows="How long a real finishing program takes: building the step, reading the motion, working out the whole "
            "cut (the exact cut per move took minutes), ms per frame while playing, faces in the block",
      not_shown="Roughing with side cuts, tilted and rotary moves (they are cut exactly, move by move, as before); "
                "the same program with Fast 3-axis passes off (minutes)")
def heavy_milling_finish(ctx):
    from ..blender import machining
    from .checks import _finish_depth, _finish_scene, _top_of
    if small():
        # (passes 0.5 mm apart: at 0.6 the program was just below the map's density limit, 0.747 of 0.75, task 0249)
        xs, ys = [-30.0 + 1.0 * k for k in range(61)], [-6.0 + 0.5 * k for k in range(25)]
    else:
        xs, ys = [-50.0 + 0.5 * k for k in range(201)], [-30.0 + 0.3 * k for k in range(201)]
    t0 = time.time()
    scene, frames, stock = _finish_scene(ctx, xs, ys, seconds=max(6.0, len(xs) * len(ys) / 250.0))
    ctx.metric("build the step", time.time() - t0, "s")
    t0 = time.time()
    machining.sample(scene)
    ctx.metric("read motion", time.time() - t0, "s")
    t0 = time.time()
    _check(machining.refresh(scene, frame=float(frames), force=True),
           machining.status(scene) or "the block does not show its cut")
    whole = time.time() - t0
    ctx.metric("whole cut", whole, "s")
    status = machining.status(scene)
    _check("height map" in status, f"the long program was not worked out as a height map: '{status}'")
    faces = len(stock.data.polygons)
    depth = _top_of(scene, stock)
    probes = [(xs[i], ys[j]) for i in (len(xs) // 5, len(xs) // 2, 4 * len(xs) // 5)
              for j in (len(ys) // 4, len(ys) // 2, 3 * len(ys) // 4)]
    off = max(abs(depth(x, y) - _finish_depth(x, y)) for x, y in probes)
    _check(off < 0.05, f"the cut is {off:.3f} mm away from the depth the program says")
    first = max(1, frames // 2)
    shown = list(range(first, min(frames, first + 20) + 1))
    machining.refresh(scene, frame=float(shown[0]), force=True)
    t0 = time.time()
    for f in shown[1:]:
        _check(machining.refresh(scene, frame=float(f), force=True), machining.status(scene))
    per = (time.time() - t0) * 1000.0 / max(1, len(shown) - 1)
    ctx.metric("per frame", per, "ms/frame")
    ctx.metric("block faces", faces, "")
    ctx.metric("moves", len(xs) * len(ys), "")
    _memory(ctx)
    return f"{len(xs) * len(ys):,} points: the whole cut in {whole:.1f} s, {faces:,} faces, {per:.0f} ms per frame"


@line("heavy.liquid", "Milling: coolant liquid of a 10-minute program", "0.2.263", (H,), expected=900,
      what="The test mill roughs six pockets and slots with flood coolant, the program fitted to 10 minutes (14,400 "
           "frames); 'Liquid on the machine' at Detail Normal (2 mm cells on the table, 5 mm in the tray) is worked "
           "out with all helper processes",
      shows="How long the liquid of a real-length program takes on this PC (the aim: under 10 minutes), its frames "
            "and cells, the share of frames at rest, the bake's size on disk",
      not_shown="The 4th / 5th axis (task 0347); Draft is about 4-8 times quicker")
def heavy_liquid(ctx):
    from ..blender import liquid, machining
    machining._RUNTIME.clear()
    liquid.forget()
    scene = ctx.fresh(os.path.join(DATA, "test_mill.step"))
    seconds = 20.0 if small() else 600.0
    detail = "DRAFT" if small() else "NORMAL"
    t0 = time.time()
    _a, r = liquid.set_up_test_model(scene, os.path.join(ctx.work, "liquid_heavy"), liquid.long_program(6),
                                      fit=seconds, detail=detail, fast_map=True)
    ctx.metric("build and read the motion", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    _check(liquid.problem(scene) == "", liquid.problem(scene))
    t0 = time.time()
    info = liquid.bake_now(scene)
    bake = time.time() - t0
    _check(info is not None and "frames" in info, "the liquid was not worked out")
    ctx.metric("liquid bake", bake, "s")
    ctx.metric("frames", info["frames"], "")
    ctx.metric("cells", sum(info["cells"]), "")
    ctx.metric("per frame", bake * 1000.0 / max(1, info["frames"]), "ms/frame")
    ctx.metric("helpers", info["helpers"], "")
    ctx.metric("frames at rest", 100.0 * info["settled"] / max(1, info["frames"]), "%")
    ctx.metric("bake on disk", info["mb"], "MB")
    tot = info["totals"]
    _check(tot["drained"] > 0.0, "nothing went down the drain")
    _memory(ctx)
    return (f"{info['frames']:,} frames, {sum(info['cells']):,} cells ({detail.title()}): {bake / 60.0:.1f} min with "
            f"{info['helpers']} helpers, {info['mb']:.0f} MB; {tot['drained']:.1f} of {tot['poured']:.1f} l down the "
            f"drain")


@line("heavy.liquid4", "Milling: coolant liquid on the 4th axis, a long program", "0.2.279", (H,), expected=900,
      what="The 4th-axis test mill cuts six pockets round its bar and three wrapped grooves with flood coolant, the "
           "program fitted to 5 minutes (7,200 frames); 'Liquid on the machine' at Detail Normal (four charts round "
           "the bar, the table, the tray) is worked out with all helper processes",
      shows="How long the liquid of a 4th-axis program takes on this PC and how big its bake is on disk (the charts "
            "round the bar change at every frame while it turns)",
      not_shown="The trunnion (its charts are the same kind as the 3-axis table's)")
def heavy_liquid4(ctx):
    from ..blender import liquid, machining
    machining._RUNTIME.clear()
    liquid.forget()
    scene = ctx.fresh(os.path.join(DATA, "test_4axis.step"))
    seconds = 16.0 if small() else 300.0
    detail = "DRAFT" if small() else "NORMAL"
    t0 = time.time()
    _a, r = liquid.set_up_test_rotary(scene, os.path.join(ctx.work, "liquid4_heavy"), fit=seconds, detail=detail,
                                      text=liquid.long_program_4(6))
    ctx.metric("build and read the motion", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    _check(liquid.problem(scene) == "", liquid.problem(scene))
    t0 = time.time()
    info = liquid.bake_now(scene)
    bake = time.time() - t0
    _check(info is not None and "frames" in info, "the liquid was not worked out")
    ctx.metric("liquid bake", bake, "s")
    ctx.metric("frames", info["frames"], "")
    ctx.metric("cells", sum(info["cells"]), "")
    ctx.metric("per frame", bake * 1000.0 / max(1, info["frames"]), "ms/frame")
    ctx.metric("helpers", info["helpers"], "")
    ctx.metric("bake on disk", info["mb"], "MB")
    ctx.metric("bake on disk per minute", info["mb"] * 60.0 / max(seconds, 1.0), "MB/min")
    tot = info["totals"]
    _check(tot["poured"] > 0.0 and tot["on_charts"] + tot["drained"] > 0.0, "no liquid on the machine")
    _memory(ctx)
    return (f"{info['frames']:,} frames, {sum(info['cells']):,} cells ({detail.title()}): {bake / 60.0:.1f} min with "
            f"{info['helpers']} helpers, {info['mb']:.0f} MB ({info['mb'] * 60.0 / max(seconds, 1.0):.0f} MB a "
            f"minute of program)")


@line("heavy.close_up", "A hall with 60 things, 5 from near", "0.2.755", (H,), expected=60,
      what="60 props in a row of a big empty floor, five tool trolleys within 3.5 m of the camera (task 0918): the same picture "
           "with the simple shapes and with the fine ones, on the graphics card",
      shows="How much longer a picture takes and how much memory it needs when five things show their fine shape, and how long "
            "the shapes take to make",
      not_shown="Trees, vehicles and your own parts from near")
def heavy_close_up(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import close_up
    from ..blender import surroundings as sur
    ctx.need_gpu()
    z = sizes()
    scene = ctx.fresh(CRANE_A)
    near, x = [], 40.0                             # (beside the crane, out of the picture)
    for i in range(12 if small() else 60):
        kind = "TOOL_TROLLEY" if i < 5 else ("PALLET", "IBC", "GAS_RACK", "BARRIER", "TOOL_TROLLEY")[i % 5]
        ob = sur.add_prop(scene, kind)
        ob.location = (x + i * 0.8 - 1.6, 0.0, 0.0) if i < 5 else (x + (i % 10) * 3.0 - 13.5, 12.0 + 3.0 * (i // 10), 0.0)
        near += [ob] if i < 5 else []
    cam = bpy.data.objects.new("Heavy from near", bpy.data.cameras.new("Heavy from near"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.location = 36.0, (x + 0.1, -3.4, 1.4)
    cam.rotation_euler = (Vector((x, 0, 0.7)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    bpy.context.view_layer.update()
    s, secs = scene.fresing, {}
    if small():                                    # (its pictures are too small to ask for them)
        for ob in near:
            ob.fresing_detail = "CLOSE"
    _still(ctx, scene, "close_up_warm", "(the first picture loads the renderer)", z["w"], z["h"], "draft", True)
    for best, title in (("NORMAL", "Five trolleys, simple shapes"), ("CLOSE", "The same from near")):
        s.close_best = best
        secs[best] = _still(ctx, scene, f"close_up_{best.lower()}", title, z["w"], z["h"], z["still_quality"][0], True)["seconds"]
    t0 = time.time()
    n = close_up.still(scene)
    ctx.metric("make the fine shapes", time.time() - t0, "s")
    close_up.drop()
    _memory(ctx)
    _check(n == 5, f"{n} trolleys from near, expected 5")
    return f"{secs['NORMAL']:.1f} s with simple shapes, {secs['CLOSE']:.1f} s with five from near"


@line("heavy.playback", "Big machine: playback under load", "0.2.32", (H,), requires=("heavy.import",), expected=60,
      what="Three joints with a coupling move the 3,000-part machine through a 10 s animation; every frame is set "
           "and evaluated one after the other",
      shows="Milliseconds per frame while scrubbing a big machine with joints and couplings (the Full check shows "
            "0.03 to 0.09 ms on a small one)",
      not_shown="Drawing speed in the 3D view on your screen, cylinders and mechanisms (they are in the Full check)")
def heavy_playback(ctx):
    from ..blender import animation, joints
    from mathutils import Vector
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    a = _heavy_animation(ctx, scene, "Heavy playback", z["seconds"], "preview")
    mod = _ob(scene, "UNIT 02.3")
    j4 = joints.create(scene, "SLIDE", [mod], mod.matrix_world.translation.copy(), Vector((0, 1, 0)), name="Heavy coupled")
    joints.set_follows(scene, j4, "Heavy turn", ratio=0.01)
    t0 = time.time()
    frames = animation.bake(scene, a)["frames"]
    ctx.metric("build animation", time.time() - t0, "s")
    t0 = time.time()
    for f in range(1, frames + 1):
        scene.frame_set(f)
    ms = (time.time() - t0) * 1000.0 / frames
    ctx.metric("per frame", ms, "ms/frame")
    ctx.metric("frames", frames, "")
    animation.clear_keys(scene)
    _check(ms < 2000.0, f"playback takes {ms:.0f} ms per frame: far too slow")
    return f"{frames} frames, {ms:.1f} ms per frame"


@line("heavy.clash", "Big machine: clash check of a 10 s animation", "0.2.53", (H,), requires=("heavy.import",),
      expected=60,
      what="A module of the 3,000-part machine turns, another slides 4 m, a third runs as a motor (10 s); the clash "
           "check goes through every frame and between frames where parts move fast",
      shows="How long Check for clashes takes on a big machine (aim: well under a minute), how many clashes it "
            "lists (the made-up machine's modules really run through each other)",
      not_shown="Your own model's motion (try Check for clashes on it), the red parts in the view")
def heavy_clash(ctx):
    from ..blender import animation, clash
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    a = _heavy_animation(ctx, scene, "Heavy clash", z["seconds"], "preview")
    animation.bake(scene, a)
    t0 = time.time()
    run = clash.check(scene, store=False)
    secs = time.time() - t0
    animation.clear_keys(scene)
    st = run.stats
    ctx.metric("clash check", secs, "s")
    ctx.metric("moments", st["moments"] + st["between"], "")
    ctx.metric("clashes", len(run.rows), "")
    ctx.metric("parts held still", st.get("held", 0), "")         # round parts turning in place (task 0092)
    _check(st["moments"] > 0 and st["parts"] > 100, "the check did not go through the machine")
    _check(secs < 600.0, f"the clash check took {secs:.0f} s: far too slow")
    return (f"{st['parts']} parts, {st['bodies']} bodies, {st['moments']} frames + {st['between']} between: "
            f"{len(run.rows)} clashes in {secs:.1f} s ({st.get('held', 0)} turning parts held still)")


@line("heavy.vessel", "Big machine: vessel motion on the open sea", "0.2.65", (H,), requires=("heavy.import",),
      expected=30,
      what="The 3,000-part machine on the open sea: frames of the time line stepped through with vessel motion off "
           "and on (calm, beam sea); every part then moves each frame",
      shows="What vessel motion adds to each frame of a big model (playback in the view, building a video)",
      not_shown="The render time itself (about the same with and without it), the swell in the sea (Detail Simple)")
def heavy_vessel(ctx):
    from ..blender import vessel_motion
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    before = (s.background, s.env_detail)
    s.env_detail = "SIMPLE"
    s.background = "SEA"
    frames = max(10, int(z["seconds"] * scene.render.fps))
    times = {}
    try:
        for on in (False, True):
            s.vessel.heading = "BEAM"
            s.vessel.enabled = on
            _check(on == (vessel_motion.rig("pivot") is not None),
                   "vessel motion did not switch " + ("on" if on else "off"))
            scene.frame_set(1)
            t0 = time.time()
            for f in range(2, frames + 2):
                scene.frame_set(f)
            times[on] = (time.time() - t0) * 1000.0 / frames
        ctx.metric("per frame, off", times[False], "ms/frame")
        ctx.metric("per frame, on", times[True], "ms/frame")
        _check(times[True] < 2000.0, f"a frame takes {times[True]:.0f} ms with vessel motion: far too slow")
    finally:
        s.vessel.enabled = False
        s.background, s.env_detail = before
    return (f"{frames} frames: {times[False]:.1f} ms per frame without, {times[True]:.1f} ms with vessel motion "
            f"(+{times[True] - times[False]:.1f} ms)")


@line("heavy.weather", "Big machine: weather and time of day", "0.2.88", (H,), requires=("heavy.import",),
      expected=150,
      what="The 3,000-part machine on the quayside with Weather & time: Cycles Preview at HD on the graphics card in "
           "clear noon light, a storm (rain, wet look, low clouds), snow (falling + a snow layer), fog and at night "
           "with floodlights; then frames of the time line stepped through with the storm on",
      shows="What each kind of weather adds to the render time of a big model, and to each frame of playback",
      not_shown="EEVEE (the Full check renders the weather small on the processor), the Detailed sea")
def heavy_weather(ctx):
    from ..blender import weather
    ctx.need_gpu()
    z = sizes()
    scene = ctx.scene_of("heavy.import")
    s = _hero(ctx, scene)
    low = z["still_quality"][0]
    s.env_detail = "SIMPLE"
    s.background = "QUAY"
    s.weather.enabled = True
    frames = max(10, int(z["seconds"] * scene.render.fps))
    try:
        for preset, key, title in (("CLEAR_DAY", "weather_clear", "Clear day"), ("STORM", "weather_storm", "Storm"),
                                   ("SNOW_QUAY", "weather_snow", "Snow at the quay"),
                                   ("NIGHT_SHIFT", "weather_night", "Night shift, floodlights")):
            runner_check()
            weather.use_preset(scene, preset)
            _still(ctx, scene, key, title, z["w"], z["h"], low, True)
        weather.use_preset(scene, "CLEAR_DAY")
        s.weather.visibility = 500.0
        _still(ctx, scene, "weather_fog", "Fog, 500 m", z["w"], z["h"], low, True)
        weather.use_preset(scene, "STORM")
        scene.frame_set(1)
        t0 = time.time()
        for f in range(2, frames + 2):
            scene.frame_set(f)
        ctx.metric("per frame, storm", (time.time() - t0) * 1000.0 / frames, "ms/frame")
    finally:
        s.weather.enabled = False
        s.background = "COLOR"
    _memory(ctx)
    return None


def runner_check():
    from . import runner
    runner.check_cancel()


@line("heavy.web3d", "Big machine: web 3D model", "0.2.77", (H,), requires=("heavy.import",), expected=60,
      what="The 3,000-part machine saved as a web 3D model (.glb, Texture size 1024, part names hidden, compressed: "
           "the panel's default for a big model) and its viewer page; the file is read back",
      shows="How long 5 Scene & Render > Web 3D model > Export takes on a big model and how big the file gets",
      not_shown="How fast a browser shows it (try the page on a phone), the animation (not included)")
def heavy_web3d(ctx):
    from ..blender import web3d
    from ..core import web3d as core
    scene = ctx.scene_of("heavy.import")
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Big machine web 3D.glb"), size=1024, light="LIVE")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", len(data) / 1e6, "MB")
    ctx.metric("peak memory", peak_memory_mb(), "MB")
    PAGES["heavy.web3d"] = out.get("html", "")            # heavy.web3d_turn opens it (task 0734)
    if not small():
        _check(out.get("compressed"), "the big model was not compressed (Smaller file is on by default)")
        _check(len(data) < 20_000_000, f"the file is {len(data) / 1e6:.0f} MB (at most 20 MB for 3,000 parts; "
                                       "35 MB before compression)")
    return out["text"]


@line("heavy.web3d_bake", "Big machine: web 3D model with baked light", "0.2.89", (H,), requires=("heavy.import",),
      expected=240, what="The 3,000-part machine saved as a web 3D model with Light: Soft light baked, sun live, Bake "
                         "quality Draft (on the graphics card when the app renders with one)",
      shows="How long baking the light of a big model takes and how much it adds to the file",
      not_shown="Normal and Fine quality (about 4 and 16 times the samples), how the page looks (open it)")
def heavy_web3d_bake(ctx):
    from ..blender import web3d
    from ..core import web3d as core
    scene = ctx.scene_of("heavy.import")
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Big machine baked light.glb"), size=512,
                       light="SOFT", light_quality="DRAFT")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    ctx.metric("bake", out["light_seconds"], "s")
    ctx.metric("light", out["light_bytes"] / 1e6, "MB")
    ctx.metric("file", len(data) / 1e6, "MB")
    ctx.metric("peak memory", peak_memory_mb(), "MB")
    return out["text"]


PAGES: dict = {}                    # the pages the lines above wrote, for the lines that open them


@line("heavy.web3d_turn", "Big machine: the web 3D page turns", "0.2.584", (H,), requires=("heavy.web3d",), expected=90,
      what="The big machine's web 3D page (written by the line before last) opened in Edge or Chrome without a window "
           "but with the graphics card, Quality fixed: the view turned round the model for 8 s, once as the page "
           "draws it (task 0734: the still parts of a big model merged into a few draw calls) and once with every "
           "part drawn by itself as before",
      shows="Pictures a second while turning, draw calls and the processor's time for one picture, merged and not; "
            "how long the page takes to open – on this PC's graphics card",
      not_shown="Your own model's page (open it and turn it), phones and tablets, the browser with a window")
def heavy_web3d_turn(ctx):
    from ..core import web3d_env as env
    from ..core import web3d_turn
    page = PAGES.get("heavy.web3d", "")
    _check(page and os.path.isfile(page), "the web 3D page of 'Big machine: web 3D model' was not written")
    browser = env.find_browser()
    if not browser:
        return "no Edge or Chrome on this PC: the page was not opened"
    name = os.path.basename(browser)
    # the scaled-down machine (GitHub) is below the size the page merges from: merge it on purpose there
    runs = (("merged", "auto=0" if not small() else "auto=0&merge=1"), ("each part", "auto=0&merge=0"))
    got = {}
    for key, query in runs:
        try:
            got[key] = web3d_turn.turn(page, browser, query, seconds=2.0 if small() else 8.0)
        except RuntimeError as exc:
            raise RuntimeError(f"{name} without a window: {exc}") from None
        _check(not got[key]["errors"], f"the page reports an error: {got[key]['errors'][:1]}")
    m, e = got["merged"], got["each part"]
    note = ""
    if m["software"] and not (m["merge"] or {}).get("batched"):
        # without a graphics card the page draws every part by itself (software pays for triangles, not calls):
        # the merged numbers are measured on purpose all the same
        try:
            m = web3d_turn.turn(page, browser, "auto=0&merge=1", seconds=2.0 if small() else 8.0)
        except RuntimeError as exc:
            raise RuntimeError(f"{name} without a window: {exc}") from None
        note = "; merged on purpose (without a graphics card the page itself does not merge)"
    merge = m["merge"] or {}
    _check(merge.get("batched", 0) > 0, f"the page did not merge the parts ({merge.get('why') or merge})")
    _check(m["calls"] < e["calls"], f"merged the page needs {m['calls']} draw calls, not fewer than {e['calls']}")
    ctx.metric("pictures a second merged", m["fps"], "/s")
    ctx.metric("pictures a second each part", e["fps"], "/s")
    ctx.metric("draw calls merged", m["calls"])
    ctx.metric("draw calls each part", e["calls"])
    ctx.metric("processor a picture merged", m["render_ms"], "ms")
    ctx.metric("processor a picture each part", e["render_ms"], "ms")
    ctx.metric("page opens", m["open_s"], "s")
    how = "without the graphics card (this browser drew in software)" if m["software"] else "on the graphics card"
    return (f"{name}, {how}: {m['fps']:.1f} pictures a second merged ({m['calls']:,} draw calls, {m['render_ms']} ms "
            f"of processor a picture), {e['fps']:.1f} with every part by itself ({e['calls']:,} calls, "
            f"{e['render_ms']} ms); the page opens in {m['open_s']:.1f} s{note}")


# ---------------------------------------------------------------------------
# Heavy with the owner's own model: numbers only
# ---------------------------------------------------------------------------

OWNH = "ownheavy"


@line("own.heavy_4k", "Your model: 4K picture on the graphics card", "0.2.32", (OWNH,), requires=("own.import",),
      expected=120, what="A 3840 × 2160 Cycles Preview picture of your model on the graphics card",
      shows="How long a 4K picture of your own model takes, and the peak memory",
      not_shown="Final-quality pictures (several times slower)")
def own_heavy_4k(ctx):
    import bpy

    from ..blender import render
    ctx.need_gpu()
    z = sizes()
    scene = ctx.scene_of("own.import")
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.background = "COLOR"
    _output(s, z["w4k"], z["h4k"])
    s.use_gpu = True
    path = os.path.join(ctx.work, "own_4k.png")
    info = render.render_still(scene, s, z["still_quality"][0], filepath=path)
    ctx.metric("render 4K", info["seconds"], "s")
    ctx.picture(path, "own_4k", "Your model, 4K (this PC only)", model_check=False)
    _memory(ctx)
    return None


@line("own.heavy_video", "Your model: 3 s EEVEE turntable, rendered fully", "0.2.32", (OWNH,),
      requires=("own.import",), expected=300,
      what="A 3 second turntable of your model at HD through the queue (EEVEE, every frame, MP4)",
      shows="Time per frame over a real run with your model, and the queue's start-up",
      not_shown="Cycles animations (see the time test lines)")
def own_heavy_video(ctx):
    from ..blender import turntable
    scene = ctx.scene_of("own.import")
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    s.turntable_seconds = 1.0 if small() else 3.0
    s.turntable_quality = "eevee"
    a = turntable.make(scene)["animation"]
    a.quality, a.video = "eevee", "MP4"
    a.out_resolution, a.out_format = sizes()["anim_res"]
    t0 = time.time()
    try:
        job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=60)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    frames = _frames_of(job)
    total = time.time() - t0
    ctx.metric("frames", len(frames), "")
    ctx.metric("total", total, "s")
    ctx.metric("per frame", total / max(1, len(frames)), "s/frame")
    _memory(ctx)
    return None


# ---------------------------------------------------------------------------
# the demo project (task 0077)
# ---------------------------------------------------------------------------

@line("heavy.demo", "Demo project: Vessel in a wind park", "0.2.68", (H,), expected=120,
      what="Makes the demo project as Help > Make demo project does (the invented ship in a wind park: model, 33 "
           "joints, the crane's hoist wire on its drum, sea, park, cameras, the animation 'What it can do today'), "
           "renders the overview and steps through the animation",
      shows="How long the demo takes to make on this PC, the Build time of its animation, the time per frame while "
            "you scrub it (the ship, nine turbines with turning rotors, the crane's wire), and the memory it needs",
      not_shown="The demo's video rendered in full (render it from the queue: 7 Render queue)")
def heavy_demo(ctx):
    import bpy

    from ..blender import animation, demo, render, states
    z = sizes()
    folder = os.path.join(ctx.work, "demo")
    t0 = time.time()
    out = demo.build_project(folder, "pccheck", small=small())
    ctx.loaded = ("", "")                                   # the PC check's project was replaced
    make = time.time() - t0
    ctx.metric("make", make, "s")
    for k in ("write", "import", "joints", "build"):
        if k in out["timings"]:
            ctx.metric(k, out["timings"][k], "s")
    bpy.ops.wm.open_mainfile(filepath=out["path"])
    scene = bpy.context.scene
    s = scene.fresing
    _check(len(s.joints) >= demo.MIN_JOINTS, f"the demo has {len(s.joints)} joints, not {demo.MIN_JOINTS}")
    hook = s.joints.get(demo.HOOK)                          # task 0247: the deck crane's hook on its hoist wire
    _check(hook is not None and hook.follows == demo.CRANE_TRAVEL, "the deck crane's hook does not follow its wire")
    gap = demo.luff_gap(scene, -20.0)                       # task 0807e: her two luffing cylinders hold the boom
    _check(len(s.cylinders) == 2 and 0.0 <= gap < 0.001, "the deck crane's luffing cylinders do not follow her boom")
    for n, _rpm in demo.turning_joints(demo.Demo(scene, folder, "pccheck", small=small())):   # task 0153
        j = s.joints.get(n)
        _check(j is not None and j.is_motor, f"the vessel's '{n}' is not there or does not turn without end")
    for cam in (demo.STERN_THRUSTERS, demo.HULL_SIDE, demo.DECK_CRANE, demo.AT_THE_SEABED):
        _check(scene.objects.get(cam) is not None, f"the demo has no saved camera '{cam}'")
    a = s.animations.get(demo.ANIM)
    _check(a is not None, f"the demo has no animation '{demo.ANIM}'")
    t0 = time.time()
    animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    frames = list(range(scene.frame_start, scene.frame_end + 1, max(1, (scene.frame_end - scene.frame_start) // 40)))
    t0 = time.time()
    for f in frames:
        scene.frame_set(f)
    per = (time.time() - t0) / max(1, len(frames))
    ctx.metric("per frame", per, "s/frame")
    states.apply_shot(scene, demo.SEA_SHOT)
    scene.frame_set(scene.frame_start)
    _output(s, z["w"], z["h"])
    s.use_gpu = ctx.has_gpu
    path = os.path.join(ctx.work, "demo_overview.png")
    info = render.render_still(scene, s, z["still_quality"][0], filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "demo_overview", "Demo project: the ship on the open sea in the wind park")
    _memory(ctx)
    _check(per < 5.0, f"a frame of the demo animation takes {per:.1f} s: far too slow")
    return f"{len(s.joints)} joints, '{demo.ANIM}' {scene.frame_end} frames, {per * 1000:.0f} ms per frame"


def write_cylinders_glb(path: str, count: int, sides: int = 48, stacks: int = 20) -> int:
    """An invented big mesh model (task 0117): ``count`` facetted cylinders (``sides`` sides, ``stacks`` rings up the
    wall, capped) in ONE glTF mesh, as a model downloaded in one piece comes. Returns its triangles."""
    import json as _json
    import struct
    ang = np.arange(sides) * 2 * np.pi / sides
    ring = np.stack((np.cos(ang), np.sin(ang)), axis=1)
    zs = np.linspace(0.0, 1.0, stacks + 1)
    wall = np.concatenate([np.column_stack((ring, np.full(sides, z))) for z in zs])
    pts = np.concatenate((wall, [[0, 0, 0], [0, 0, 1]]))
    tris = []
    for k in range(stacks):
        a = k * sides + np.arange(sides)
        b = k * sides + (np.arange(sides) + 1) % sides
        tris += [np.stack((a, b, b + sides), 1), np.stack((a, b + sides, a + sides), 1)]
    bot, top = len(pts) - 2, len(pts) - 1
    i = np.arange(sides)
    tris += [np.stack((np.full(sides, bot), (i + 1) % sides, i), 1),
             np.stack((np.full(sides, top), stacks * sides + i, stacks * sides + (i + 1) % sides), 1)]
    tri = np.concatenate(tris)
    side = int(math.ceil(math.sqrt(count)))
    P, T = [], []
    for k in range(count):
        x, y = (k % side) * 0.5, (k // side) * 0.5
        r, h = 0.1 + 0.05 * (k % 3), 0.2 + 0.1 * (k % 4)
        p = pts * (r, r, h) + (x, y, 0.0)
        P.append(np.column_stack((p[:, 0], p[:, 2], -p[:, 1])))       # Z up -> glTF's Y up
        T.append(tri + k * len(pts))
    pos = np.concatenate(P).astype(np.float32)
    idx = np.concatenate(T).astype(np.uint32).reshape(-1)
    binary = pos.tobytes() + idx.tobytes()
    doc = {"asset": {"version": "2.0", "copyright": "Fresing PC check (invented)"}, "scene": 0,
           "scenes": [{"nodes": [0]}], "nodes": [{"name": "HEAVY MESH", "mesh": 0}],
           "meshes": [{"name": "Cylinders", "primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
           "buffers": [{"byteLength": len(binary)}],
           "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": pos.nbytes},
                           {"buffer": 0, "byteOffset": pos.nbytes, "byteLength": idx.nbytes}],
           "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
                          "min": pos.min(0).tolist(), "max": pos.max(0).tolist()},
                         {"bufferView": 1, "componentType": 5125, "count": len(idx), "type": "SCALAR"}]}
    js = _json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
    return len(idx) // 3


@line("heavy.mesh", "Big mesh model: import, split into parts, faces", "0.2.99", (H,), expected=60,
      what="An invented mesh of about 1 million triangles (500 facetted cylinders in one glTF mesh, no normals) is "
           "imported: split into its loose parts, flat and round faces found, the axis of every cylinder",
      shows="How long a big downloaded mesh model (a vessel or a truck in one piece) takes to come in on this PC",
      not_shown="Textures, or scans with millions of tiny faces")
def heavy_mesh(ctx):
    import json as _json

    from ..blender import build
    count = 30 if small() else 500
    path = os.path.join(ctx.work, "heavy_mesh.glb")
    tris = write_cylinders_glb(path, count)
    t0 = time.time()
    scene = ctx.fresh(path, read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    root = build.model_roots(scene)[0]
    st = _json.loads(root.get("fr_stats", "{}"))
    ctx.metric("faces found in", st.get("seconds_faces", 0.0), "s")
    ctx.metric("triangles", round(tris / 1e6, 2), "M")
    parts = list(build.iter_parts(scene))
    _check(len(parts) == count, f"{len(parts)} parts, the mesh has {count} loose cylinders")
    _check(st.get("round_faces", 0) >= count, f"only {st.get('round_faces', 0)} round faces for {count} cylinders")
    _memory(ctx)
    return f"{tris:,} triangles, {len(parts)} parts, faces in {st.get('seconds_faces', 0.0):.1f} s"


@line("heavy.spool", "Big coil: a carousel of kilometres, every layer cable", "0.2.139", (H,), expected=120,
      what="The test carousel given a thin cable (Ø 10 mm: some 7 km in 38 layers, like the demo's full carousel; "
           "scaled down Ø 20 mm): every layer drawn as cable; the cable is paid out by hand, built, played, and the "
           "carousel emptied and filled again",
      shows="Whether a big coil keeps playback and posing quick on this PC: ms per frame and per step, memory",
      not_shown="Drawing the 3D view on your screen (the check runs without a window)")
def heavy_spool(ctx):
    import bpy

    from ..blender import animation, joints, paths, spool
    from ..core import spool as S
    from .checks import SPOOL
    d = 0.02 if small() else 0.01
    scene = ctx.fresh(SPOOL)
    t0 = time.time()
    made = spool.set_up_test_model(scene)
    it = paths.find(scene, "Power cable")
    it.diameter = d
    sp = spool.find(scene, "Carousel")
    path = spool.path_of(scene, sp)
    sp.wound = 0.8 * float(path.total)                 # (redraws it: every layer up to there)
    sp = spool.find(scene, "Carousel")
    _check(not sp.problem, f"the big carousel: {sp.problem}")
    path = spool.path_of(scene, sp)
    layers = spool.layer_objects(scene, sp)
    _check(len(layers) == path.layer_count - 1, f"{len(layers)} layer objects for {path.layer_count} layers")
    ctx.metric("set up", time.time() - t0, "s")
    ctx.metric("cable on it", round(float(sp.wound) / 1000.0, 2), "km")
    # live: the cable's joint stepped by hand (a layer's worth over 10 steps)
    j = joints.find(scene, it.joint)
    step = float(path.total) / path.layer_count / 10.0
    sign = -1.0 if it.reverse else 1.0
    dg = bpy.context.evaluated_depsgraph_get()
    t0 = time.time()
    for k in range(1, 11):
        joints.set_value(j, sign * step * k, use_limits=False)
        dg.update()
    ctx.metric("live, per step", 1000.0 * (time.time() - t0) / 10.0, "ms")
    shown = sum(not ob.hide_viewport for ob in spool.layer_objects(scene, sp))
    want = int(S.shown_layers(path, float(sp.wound), np.array([step * 10.0]))[0].sum())
    _check(shown == want, f"{shown} full layers shown, {want} expected")
    joints.set_value(j, 0.0, use_limits=False)
    spool.add_full_range_steps(scene, made["animation"])
    a = scene.fresing.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    spool_warn = [w for w in info["warnings"] if "runs empty" in w or "overfills" in w]
    _check(not spool_warn, "; ".join(spool_warn[:2]))
    frames = list(range(scene.frame_start, scene.frame_end + 1, 4))
    t0 = time.time()
    for f in frames:
        scene.frame_set(f)
    ctx.metric("playback, per frame", 1000.0 * (time.time() - t0) / len(frames), "ms")
    tris = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in spool.layer_objects(scene, sp) + [sp.owner]:
        me = ob.evaluated_get(dg).data
        tris += 2 * len(me.vertices)
    ctx.metric("triangles of the coil", round(tris / 1e6, 2), "M")
    _memory(ctx)
    return (f"{float(sp.wound) / 1000.0:.1f} km in {path.layer_count} layers (Ø {d * 1000:.0f} mm), "
            f"{len(layers)} full layers drawn once")


# ---------------------------------------------------------------------------
# welds from the CAD file (task 0379: the speed claims of tasks 0319 / 0323 / 0368, measured on this PC)
# ---------------------------------------------------------------------------

def weld_cells() -> int:
    """Cells of the invented welded frame, 3 welds each: 100 = 300 welds (task 0368's frame), scaled down 12 = 36."""
    return 12 if small() else 100


def make_weld_frame(path: str, cells: int, revision: str = "A") -> dict:
    """``heavy_welds.py`` as its own program (Blender's Python with the bundled OpenCascade, like the big machine);
    returns its numbers (welds, parts, changed parts …)."""
    import json

    from ..importer import runner as import_runner
    env = dict(os.environ)
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heavy_welds.py")
    r = subprocess.run([import_runner.python_executable(), script, path, str(cells), "--revision", revision],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=900,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0 or not os.path.isfile(path):
        raise RuntimeError("the welded test frame could not be written: " + (r.stderr or r.stdout).strip()[-300:])
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError("the welded test frame's maker gave no numbers: " + r.stdout.strip()[-200:]) from None


@line("heavy.terrain", "Big ground: a 1 km terrain round the machine, shaped and saved", "0.2.474", (H,), expected=60,
      what="Fresing > Surroundings maker…, Outdoor: a terrain of 1 x 1 km at 1 m between points (a million points; "
           "scaled down 250 m) made round the test crane, a raise stroke and a paint stroke of 20 mouse points as "
           "the brush tool makes them, the raise stroke also as on a big model (drawn over the view, written at the end), the project saved (how big) and opened again (how long until the ground is back)",
      shows="Whether shaping a large ground stays quick on this PC (ms per mouse point with its tiles), how much it adds to "
            "a project, how long it takes to come back when the project opens; memory",
      not_shown="The brush tool's drawing of its ring, a render of the ground")
def heavy_terrain(ctx):
    import bpy

    from ..blender import maker_terrain as M, ops_maker_terrain as O
    side = 250.0 if small() else 1000.0
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    t = M.make(scene, side, side, 1.0)
    ctx.metric("make", time.time() - t0, "s")
    ctx.metric("points", round(t.points / 1e6, 2), "M")
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    path = [(cx + 40.0 + 2.0 * i, cy + 30.0) for i in range(20)]
    up = O.timed_stroke(scene, path, brush="RAISE", radius=8.0, strength=0.6, live=True)
    _check(up.dabs >= 10, f"the raise stroke made only {up.dabs} touches")
    ctx.metric("raise, a mouse point", up.point, "ms")
    ctx.metric("raise, slowest mouse point", up.worst, "ms")
    over = O.timed_stroke(scene, path, brush="RAISE", radius=8.0, strength=0.6, live=False)      # task 0732
    ctx.metric("raise with the overlay, a mouse point", over.point, "ms")
    ctx.metric("raise with the overlay, the write at the end", over.write, "ms")
    colour = O.timed_stroke(scene, path, brush="PAINT", radius=8.0, strength=1.0, live=True)
    ctx.metric("paint, a mouse point", colour.point, "ms")
    path_blend = os.path.join(ctx.work, "heavy_terrain.blend")
    t0 = time.time()
    bpy.ops.wm.save_as_mainfile(filepath=path_blend)
    ctx.metric("save", time.time() - t0, "s")
    size = os.path.getsize(path_blend) / 1e6
    ctx.metric("project", size, "MB")
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=path_blend)
    back = M.current(bpy.context.scene)
    ctx.metric("reopen", time.time() - t0, "s")
    _check(back is not None and back.points == t.points, "the ground did not come back whole when the project opened")
    _memory(ctx)
    return (f"{side:.0f} m at 1 m ({t.points:,} points): a mouse point of a raise stroke {up.point:.1f} ms with its tiles "
            f"(paint {colour.point:.1f} ms), with the overlay of a big model {over.point:.1f} ms and "
            f"{over.write:.0f} ms at the end, "
            f"project {size:.1f} MB")


@line("heavy.roads", "Big ground with a long road: add, drag, the view turning", "0.2.570", (H,), expected=90,
      what="Fresing > Surroundings maker…, Outdoor: a terrain of 1 x 1 km at 1 m (scaled down 250 m) round the test "
           "crane, a country road of about 1 km across it added and one of its points dragged, the project saved; "
           "then a second Fresing Render with a window opens it and turns the 3D view round the whole ground (the "
           "ground's hole modifier on every tile)",
      shows="Whether adding and dragging a long road stays quick on this PC (s), the ribbon's size and the ground "
            "faces hidden under it, and how smoothly the 3D view turns with the roads' holes in the ground (pictures "
            "a second; judged only with a graphics card)",
      not_shown="The road tools of the Surroundings maker (clicking the road's points), a render of the road")
def heavy_roads(ctx):
    import bpy

    from ..blender import maker_roads as MR, maker_terrain as M
    from . import stress
    f = 0.25 if small() else 1.0
    side = 1000.0 * f
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    t = M.make(scene, side, side, 1.0)
    ctx.metric("ground made", time.time() - t0, "s")
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    pts = [(x0 + 20.0 * f, cy - 250.0 * f), (cx - 250.0 * f, cy - 120.0 * f), (cx, cy - 80.0 * f),
           (cx + 250.0 * f, cy - 120.0 * f), (x1 - 20.0 * f, cy - 250.0 * f)]
    t0 = time.time()
    road = MR.add(scene, "road", pts, rid="Long road")
    add = time.time() - t0
    ctx.metric("road added", add, "s")
    length = road.line().length
    ctx.metric("road length", round(length), "m")
    x, y = pts[2]
    t0 = time.time()
    MR.drag_point(scene, "Long road", 2, (x, y - 10.0 * f))
    drag = time.time() - t0
    ctx.metric("point dragged", drag, "s")
    got = MR.check_test(scene)
    ctx.metric("ribbon faces", got[1], "")
    ctx.metric("ground faces hidden", got[2], "")
    _check(got[0] == 1 and got[2] > 0, f"the long road has {got[0]} ribbons and {got[2]} hidden ground faces")
    _check(MR.ground_missing(scene) == 0, "the ground under the long road has a hole")
    g = MR._hole_group()
    for ob in M.tiles(scene):                      # every tile with the hole modifier (most without a hidden face)
        if ob.modifiers.get(MR.HOLE_MOD) is None:
            mod = ob.modifiers.new(MR.HOLE_MOD, "NODES")
            mod.node_group = g
            mod.show_in_editmode = False
    tiles = len(M.tiles(scene))
    text = (f"{side:.0f} m ground, a {length:.0f} m road: added in {add:.1f} s, a point dragged in {drag:.1f} s; "
            f"{got[1]:,} ribbon faces, {got[2]:,} ground faces hidden; {tiles} tiles with the hole modifier")
    exe = stress.orbit_program()
    if not exe:
        _memory(ctx)
        return text + "; the view's turning not measured (Blender as a Python module has no window)"
    if not ctx.has_gpu and sys.platform == "win32":       # (a Windows machine without one has no OpenGL at all:
        _memory(ctx)                                      # a Blender with a window waits for ever)
        return text + "; the view's turning not measured (no graphics card here)"
    folder = os.path.join(ctx.work, "roads_orbit")
    os.makedirs(folder, exist_ok=True)
    blend = os.path.join(folder, "Heavy roads.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    pictures = stress.ORBIT_PICTURES if ctx.has_gpu else stress.ORBIT_PICTURES_NO_GPU
    answer = os.path.join(folder, "answer.json")
    ans = stress.run_orbit_child(stress.orbit_command(exe, blend, answer, pictures), answer,
                                 os.path.join(folder, "blender.log"))
    if ans.get("error"):
        if not ctx.has_gpu:
            ctx.gpu_optional(RuntimeError(ans["error"]))
        raise RuntimeError("the Blender with a window: " + str(ans["error"])[:200])
    for name, value, unit in stress.orbit_metrics(ans, ctx.has_gpu):
        ctx.metric(name, value, unit)
    turn = ans.get("turning") or {}
    _check(turn.get("n", 0) >= pictures, f"only {turn.get('n', 0)} of {pictures} pictures were drawn")
    fps = turn.get("pictures_per_s", 0.0)
    text += f"; the view turns at {fps:.1f} pictures a second"
    if not ctx.has_gpu:
        text += " (no graphics card here: not judged)"
    elif fps < stress.ORBIT_SLOW_BELOW:
        text += f"; slow: below {stress.ORBIT_SLOW_BELOW:.0f}"
    _memory(ctx)
    return text



@line("heavy.motorway", "2 km of motorway with an interchange: put down, moved, opened again", "0.2.729", (H,), expected=90,
      what="Fresing > Surroundings maker…, Outdoor, 6 Roads: a terrain of 2 x 0.9 km at 1 m (scaled down 1.7 x 0.8 km at 2 m) "
           "round the test crane, a motorway across all of it, a lane over it on a bridge, a diamond interchange put in the "
           "motorway and moved 20 m along it, the project saved and opened again",
      shows="How long each of these takes on this PC (s), the faces of the roads, the ground faces hidden under them and the "
            "project's size",
      not_shown="The tools' mouse work (clicking and dragging in the maker's window), a render of the motorway")
def heavy_motorway(ctx):
    import bpy

    from ..blender import maker_roads as MR, maker_terrain as M, ops_maker_roads as OR
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    t = M.make(scene, *((1700.0, 800.0, 2.0) if small() else (2000.0, 900.0, 1.0)))
    M.hills(scene, 3.0, 250.0, keep_flat=0.0)
    ctx.metric("ground made", time.time() - t0, "s")
    x0, y0, x1, y1 = t.rect
    y = 0.5 * (y0 + y1) - 20.0
    t0 = time.time()
    OR.draw(scene, "motorway", [(x0 + 10.0, y), (x1 - 10.0, y)])
    drawn = time.time() - t0
    ctx.metric("motorway drawn", drawn, "s")
    t0 = time.time()
    lane = OR.draw(scene, "lane", [(x0 + 60.0, y - 200.0), (x0 + 60.0, y + 200.0)])
    bridge = time.time() - t0
    ctx.metric("bridge made", bridge, "s")
    _check(len(OR.road(scene, lane).decks) == 1, "the lane drawn over the motorway is no bridge")
    t0 = time.time()
    iid, _words = OR.place_interchange(scene, "diamond", (x1 - 800.0, y), 0.0, 80)
    put = time.time() - t0
    ctx.metric("interchange put down", put, "s")
    t0 = time.time()
    OR.change_interchange(scene, iid, at=(x1 - 780.0, y))
    move = time.time() - t0
    ctx.metric("interchange moved", move, "s")
    miss, up = MR.ground_missing(scene, most=4000), MR.ground_through(scene, 2000)
    _check(miss == 0, f"{miss} places have neither ground nor road (a hole)")
    _check(up < 0.0, f"the ground comes {up:.1f} mm above a road somewhere: it shows through")
    faces, hidden = sum(len(o.data.polygons) for o in MR.ribbons(scene)), MR.hidden_count(scene)
    ctx.metric("road faces", faces, "")
    ctx.metric("ground faces hidden", hidden, "")
    want = OR.snapshot(scene)
    blend = os.path.join(ctx.work, "heavy_motorway.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    size = os.path.getsize(blend) / 1e6
    ctx.metric("project size", size, "MB")
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=blend)
    again = time.time() - t0
    ctx.metric("reopen", again, "s")
    _check(OR.snapshot(bpy.context.scene) == want, "the roads differ after saving and opening")
    _memory(ctx)
    return (f"{x1 - x0:.0f} m of motorway drawn in {drawn:.1f} s, a bridge over it {bridge:.1f} s, the interchange put down in "
            f"{put:.1f} s and moved in {move:.1f} s; {faces:,} road faces, {hidden:,} ground faces hidden; opened in {again:.1f} s, "
            f"{size:.1f} MB")


@line("heavy.plants", "Big forest: 10,000 and 100,000 trees on the ground, rendered and viewed", "0.2.569", (H,),
      expected=240,
      what="Fresing > Surroundings maker…, Outdoor: a terrain of 2.45 x 2.45 km at 2 m between points (scaled down 0.9 km) "
           "with a broadleaf and a conifer layer painted: first a patch of about 10,000 trees, then the whole ground "
           "(about 100,000; scaled down about 10,000). Each time: how long the trees take to be worked out, a small "
           "picture from inside the forest (graphics card, draft), the Solid view's picture as the view draws it (with a "
           "graphics card), the "
           "work of one camera move (the trees cut to what the camera sees) and the memory",
      shows="Whether a forest of this size stays usable on this PC: render time, how long the view takes to follow a "
            "camera move, how much memory the trees take",
      not_shown="The 3D view's real frame rate on your screen (the check runs without a window: the Solid picture "
                "and a camera move's work stand in for it), grass (it is made near the camera only)")
def heavy_plants(ctx):
    import bpy
    import numpy as np
    from mathutils import Euler

    from ..blender import maker_scatter as MS, maker_scatter_view as V, maker_terrain as M
    z = sizes()
    side = 900.0 if small() else 2450.0
    scene = ctx.fresh(CRANE_A)
    t = M.make(scene, side, side, 2.0)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    trees = [MS.add_layer(scene, "broadleaf").id, MS.add_layer(scene, "conifer").id]
    gz = float(t.height(np.array([cx]), np.array([cy - 60.0]))[0])
    cam = bpy.data.objects.new("Heavy plants", bpy.data.cameras.new("Heavy plants"))
    scene.collection.objects.link(cam)
    cam.location = (cx, cy - 60.0, gz + 12.0)
    cam.rotation_euler = Euler((np.radians(82.0), 0.0, 0.0))
    scene.camera = cam
    s = scene.fresing
    out = []
    for step, r in (("10k", 0.29 * side), ("100k", side)):
        t0 = time.time()
        if r >= side:
            for lid in trees:                       # the whole ground, one big touch a layer
                MS.paint(scene, lid, cx, cy, side)
        else:
            for lid in trees:                       # a patch round the camera
                MS.paint(scene, lid, cx, cy, r)
        made = time.time() - t0
        n = sum(MS.count(scene, lid) for lid in trees)
        ctx.metric(f"{step}: trees", n, "")
        ctx.metric(f"{step}: worked out", made, "s")
        _check(n > 1000, f"only {n} trees were made")
        dg = bpy.context.evaluated_depsgraph_get()
        moves = []
        for k in range(5):                          # the camera turns a little: the trees cut again
            cam.rotation_euler.z = np.radians(4.0 * (k + 1))
            t0 = time.perf_counter()
            V.settle_camera(scene, z["w"] // 2)     # (a big wood: the squares the 3D view draws, task 0819)
            dg.update()
            moves.append(time.perf_counter() - t0)
        cam.rotation_euler.z = 0.0
        dg.update()
        move = 1000.0 * float(np.median(moves))
        ctx.metric(f"{step}: camera move", move, "ms")
        if ctx.has_gpu:     # without one, drawing in this program can crash Blender (GitHub's Windows; import_stages)
            _first, again = first_draw(scene, z["w"] // 2, z["h"] // 2,
                                      os.path.join(ctx.work, f"plants_{step}_solid.png"))
            scene.camera = cam                       # first_draw adds its own camera
            ctx.metric(f"{step}: Solid view picture", again, "s")
        info = _still(ctx, scene, f"plants_{step}", f"A forest of {n:,} trees (draft)", z["w"] // 2, z["h"] // 2,
                      "draft", gpu=ctx.has_gpu)
        _memory(ctx)
        out.append(f"{n:,} trees: worked out {made:.1f} s, render {info['seconds']} s, a camera move {move:.0f} ms")
    return "; ".join(out)


@line("heavy.big_woods", "Big woods: a million plants on 2.6 x 2.6 km, walked through and rendered", "0.2.667", (H,),
      expected=150,
      what="A terrain of 2.6 x 2.6 km overgrown with trees, conifers and bushes (about a million plants; scaled down 0.7 x 0.7 km "
           "with about 70,000). How long the plants take, how long the 3D view's squares of far woods take to be made, the "
           "work of a walk of 10 x 5 m through the wood, a brush stroke, the Solid view's picture (with a graphics card), and "
           "a picture from high up with the wood to the horizon (graphics card, draft)",
      shows="Whether far trees stay cheap on this PC: a picture and its memory hardly depend on how far the wood goes on, and "
            "walking works out a few squares at a time",
      not_shown="The 3D view's real frame rate on your screen (the check runs without a window)")
def heavy_big_woods(ctx):
    import bpy
    import numpy as np
    from mathutils import Euler

    from ..blender import maker_scatter as MS, maker_scatter_view as V, maker_terrain as M
    from ..core import scatter as S
    z, w = sizes(), sizes()["w"] // 2
    side = 700.0 if small() else 2600.0
    scene = ctx.fresh(CRANE_A)
    t = M.make(scene, side, side, 2.0)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    t.hills(amp=30.0, scale=450.0, keep_flat=70.0, centre=(cx, cy))
    M.update(scene)
    t0 = time.time()
    lids = [MS.add_layer(scene, k).id for k in ("broadleaf", "conifer", "bush")]
    X, Y = t.grid(t._all())
    for lid in lids:
        t.channels[S.PREFIX + lid][:] = (np.hypot(X - cx, Y - cy) > 60.0).astype(np.float32)
    t.touch()
    M.update(scene)
    n = sum(MS.count(scene, lid) for lid in lids)
    ctx.metric("plants", n, "")
    ctx.metric("worked out", time.time() - t0, "s")
    _check(V.big(scene), f"{n:,} plants on {side:g} m are not taken for a big wood")
    gz = float(t.height(np.array([cx]), np.array([cy - 80.0]))[0])
    cam = scene.camera = bpy.data.objects.new("Big woods", bpy.data.cameras.new("Big woods"))
    scene.collection.objects.link(cam)
    cam.location, cam.rotation_euler, cam.data.clip_end = (cx, cy - 80.0, gz + 3.0), Euler((np.radians(88.0), 0, 0)), 20000.0
    dg = bpy.context.evaluated_depsgraph_get()
    t0 = time.perf_counter()
    V.settle_camera(scene, w)
    dg.update()
    ctx.metric("squares made", time.perf_counter() - t0, "s")
    squares = V.squares(scene)
    _check(squares and sum(len(ob.data.vertices) for ob in squares.values()) == n, "the squares do not hold every plant")
    walk = []
    for k in range(10):
        cam.location.y -= 5.0
        t0 = time.perf_counter()
        V.settle_camera(scene, w)
        dg.update()
        walk.append(1000.0 * (time.perf_counter() - t0))
    walk = float(np.median(walk))
    ctx.metric("a step of 5 m", walk, "ms")
    t0 = time.perf_counter()
    t.channel_dab(S.PREFIX + lids[-1], cx + 100.0, cy, 15.0, 1.0, True)
    M.update(scene)
    dg.update()
    dab = 1000.0 * (time.perf_counter() - t0)
    ctx.metric("a touch of the brush", dab, "ms")
    if ctx.has_gpu:                 # (as in heavy.plants)
        _first, again = first_draw(scene, w, z["h"] // 2, os.path.join(ctx.work, "big_woods_solid.png"))
        scene.camera = cam
        ctx.metric("Solid view picture", again, "s")
    cam.location = (cx, y0 + 0.08 * side, gz + min(260.0, 0.25 * side))
    cam.rotation_euler = Euler((np.radians(76.0), 0, 0))
    info = _still(ctx, scene, "big_woods", f"A wood of {n:,} plants to the horizon (draft)", w, z["h"] // 2, "draft",
                  gpu=ctx.has_gpu)
    _memory(ctx)
    return (f"{n:,} plants: a step of 5 m {walk:.0f} ms, a touch of the brush {dab:.0f} ms, render from high up "
            f"{info['seconds']} s")


@line("heavy.welds", "Welded frame: how fast the welds are found", "0.2.279", (H,), expected=90,
      what="Writes an invented welded frame (100 cells = 300 welds as solid beads in the file, 301 parts) and imports it; "
           "then a second revision (every tenth cell's fin taller) is read in with Model update. The time of finding and "
           "making the welds is read at the import and at the update, with the helper programs that worked on it",
      shows="How long the weld finding takes on this PC with its cores (about 7 s on the 4-core test machine for 300 "
            "welds, 17 s on one core), at the import and at a model update, and that every weld is kept",
      not_shown="Welds with no name or a different shape in the CAD file (found by shape: slower), a square groove "
                "round a pipe, your own models")
def heavy_welds(ctx):
    import bpy

    from ..blender import build, weld_cad
    cells = weld_cells()
    out_a = os.path.join(ctx.work, "heavy_welds_a.step")
    out_b = os.path.join(ctx.work, "heavy_welds_b.step")
    t0 = time.time()
    info = make_weld_frame(out_a, cells, "A")
    info_b = make_weld_frame(out_b, cells, "B")
    ctx.metric("make (both revisions)", time.time() - t0, "s")
    ctx.metric("welds in the file", info["welds"], "")
    ctx.metric("parts in the file", info["parts"], "")
    weld_cad.LAST.clear()
    t0 = time.time()
    scene = ctx.fresh(out_a, quality="normal", read_again=True)
    ctx.metric("import, whole", time.time() - t0, "s")
    got = dict(weld_cad.LAST)
    st = weld_cad.stats(scene)
    _check(not got.get("error"), f"finding the welds failed: {got.get('error')}")
    _check(st["welds"] == info["welds"] and not st["lost"],
           f"{st['welds']} welds found, {st['lost']} lost, not the {info['welds']} in the file")
    ctx.metric("import: welds found and made", float(got.get("seconds", 0.0)), "s")
    for key, name in (("find_s", "  finding"), ("items_s", "  weld items"), ("beads_s", "  beads and heat zones")):
        if key in got:
            ctx.metric(name, float(got[key]), "s")
    helpers_in = int(got.get("helpers", 0) or 0)
    ctx.metric("  helper programs", helpers_in, "")
    # the model update: the same frame, a taller fin in every tenth cell
    spent = [0.0]
    real = weld_cad.carry_over

    def timed(*a, **k):
        t = time.perf_counter()
        try:
            return real(*a, **k)
        finally:
            spent[0] += time.perf_counter() - t
    roots = build.model_roots(scene)
    _check(bool(roots), "no model in the project")
    weld_cad.carry_over = timed
    try:
        t0 = time.time()
        res = bpy.ops.fresing.import_step(filepath=out_b, quality="normal", update_root=roots[0].name)
        secs = time.time() - t0
    finally:
        weld_cad.carry_over = real
    _check(res == {"FINISHED"}, f"the model update returned {res}: {scene.fresing.last_message}")
    _update()
    scene = bpy.context.scene
    st2 = weld_cad.stats(scene)
    _check(st2["welds"] == info["welds"] and not st2["lost"],
           f"{st2['welds']} welds after the update, {st2['lost']} lost, not {info['welds']}")
    ctx.metric("parts changed", info_b["changed_placed"], "")
    ctx.metric("model update, whole", secs, "s")
    ctx.metric("update: welds carried over", spent[0], "s")
    _memory(ctx)
    return (f"{info['welds']} welds in {info['parts']} parts: found and made in {float(got.get('seconds', 0.0)):.1f} s "
            f"at the import ({helpers_in} helper program{'s' if helpers_in != 1 else ''}), {spent[0]:.1f} s at the "
            f"model update ({info_b['changed_placed']} parts changed); all {st2['welds']} kept")


@line("heavy.maker_workshop", "Big machine: a workshop round it, a corner moved and a room changed", "0.2.486", (H,),
      requires=("heavy.import",), expected=60,
      what="The made-up hall of the Surroundings maker (walls from its DXF's layer, a roller door, Detail Full with "
           "lamps) built round the 3,000-part machine; a sectional door and a personnel door added (task 0622d: every "
           "door opens, each a small model with a joint); then a corner of the hall moved and a room's eaves changed, "
           "each five times, every change rebuilding only the workshop's parts and doors it touches, and the sectional "
           "door's Open dragged five steps",
      shows="How long a workshop change takes with a big model in the project (about 0.2 s with 25,000 objects on the "
            "4-core test machine; with three doors that open about 0.4 s, a door added about 1.6 s, a step of a door's "
            "Open about 0.08 s): the aim is well under half a second, so dragging a corner or a door feels live",
      not_shown="The drag in the window itself (above 5,000 objects only outlines are drawn while the mouse moves and "
                "the walls are made once at the release), your own floor plans")
def heavy_maker_workshop(ctx):
    import bpy

    from ..blender import maker_workshop as M
    scene = ctx.scene_of("heavy.import")
    t0 = time.perf_counter()
    M.set_up_test(scene, ctx.work)
    ctx.metric("workshop made", time.perf_counter() - t0, "s")
    M.check_test(scene)
    from ..blender import joints, maker_doors as MD
    wid = M.get(scene).openings[0].wall                  # task 0622d: two more doors that open in the door's wall
    t0 = time.perf_counter()
    sec = M.add_opening(scene, wid, 20.0, "sectional", width=4.0, height=4.2)
    bpy.context.view_layer.update()
    added = time.perf_counter() - t0
    per = M.add_opening(scene, wid, 30.0, "door", width=1.0, height=2.1)
    n_doors = len(MD.doors(scene))
    if n_doors != 3:
        raise RuntimeError(f"{n_doors} doors that open in the hall, not 3 (its roller door + the two added)")
    ws = M.get(scene)
    nid = sorted(ws.nodes)[0]
    x, y = ws.nodes[nid]
    rid = ws.rooms[0].id
    moves, rooms, steps = [], [], []
    j = MD.joint(scene, sec)
    for k in range(5):
        t0 = time.perf_counter()
        M.move_corner(scene, nid, x + 0.2 * (k + 1), y)
        bpy.context.view_layer.update()
        moves.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        M.set_room(scene, rid, eaves=M.TEST_EAVES + 0.1 * (k + 1))
        bpy.context.view_layer.update()
        rooms.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        joints.set_value(j, 0.8 * (k + 1))
        bpy.context.view_layer.update()
        steps.append(time.perf_counter() - t0)
    M.move_corner(scene, nid, x, y)
    M.set_room(scene, rid, eaves=M.TEST_EAVES)
    got = MD.check_places(scene)
    if got["worst"] > 1e-3:
        raise RuntimeError(f"a door part stands {got['worst'] * 1000:.1f} mm from where its joint puts it")
    M.remove_opening(scene, per)
    M.remove_opening(scene, sec)
    M.check_test(scene)
    n = len(scene.objects)
    M.remove(scene)                              # the lines after this one see the machine as it was
    ctx.metric("objects in the project", n, "")
    ctx.metric("corner move (slowest of 5)", max(moves), "s")
    ctx.metric("room's eaves (slowest of 5)", max(rooms), "s")
    ctx.metric("door added", added, "s")
    ctx.metric("door's Open step (slowest of 5)", max(steps), "s")
    _memory(ctx)
    return (f"{n} objects, 3 doors that open: a corner moved in {max(moves):.2f} s, a room's eaves in {max(rooms):.2f} s, "
            f"a door's Open step in {max(steps):.3f} s (slowest of 5); a door added in {added:.2f} s")


@line("heavy.move_building", "Big machine: a building on the ground dragged and put down", "0.2.626", (H,),
      requires=("heavy.import",), expected=60,
      what="A 160 m ground with hills and a hall, an office and a store on it made round the 3,000-part machine; the "
           "store dragged 60 steps (only its light form is worked out) and put down five times – its walls, door, "
           "apron and the ground under it made once each time",
      shows="Whether moving a building stays quick with a big model in the project: a step of the drag (the aim: a few "
            "ms at most, whatever the model) and the release (about 0.2 s on the 4-core test machine)",
      not_shown="The drag in the window itself (what the graphics card draws), your own workshops")
def heavy_move_building(ctx):
    import bpy

    from ..blender import maker_site as M, maker_site_view as V, maker_terrain, maker_workshop
    scene = ctx.scene_of("heavy.import")
    t0 = time.perf_counter()
    bid = M.set_up_test(scene)["Store"]
    bpy.context.view_layer.update()
    ctx.metric("site made", time.perf_counter() - t0, "s")
    steps, downs = [], []
    for k in range(5):
        b = M.building(scene, bid)
        x, y = b.middle
        h = V.Hold(scene, b, M.form(scene, b), (x, y), b.level)
        side = 1.0 if k % 2 else -1.0
        for i in range(12):
            t0 = time.perf_counter()
            h.follow((x + side * 0.8 * (i + 1), y), 0.4, True)
            steps.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        M.move(scene, bid, h.placed.dx, h.placed.dy, h.placed.turn)
        bpy.context.view_layer.update()
        downs.append(time.perf_counter() - t0)
        if abs(M.building(scene, bid).middle[0] - x - h.placed.dx) > 0.01:
            raise RuntimeError("the store does not stand where its light form was put down")
    n = len(scene.objects)
    maker_workshop.remove(scene)                 # the lines after this one see the machine as it was
    maker_terrain.remove(scene)
    ctx.metric("objects in the project", n, "")
    ctx.metric("drag step (slowest of 60)", max(steps) * 1000.0, "ms")
    ctx.metric("put down (slowest of 5)", max(downs), "s")
    _memory(ctx)
    return (f"{n} objects: a step of the drag {1000 * max(steps):.1f} ms, the building and its ground put down in "
            f"{max(downs):.2f} s (slowest of 5)")


@line("heavy.many_buildings", "Big machine: 200 halls on the ground round it", "0.2.757", (H,), requires=("heavy.import",), expected=240,
      what="A 1 km ground with hills and 200 made-up halls on it (scaled down 12) round the 3,000-part machine: made, one of them "
           "changed (its height, a door, moved) three times each, the project saved, the 3D view turned round with and without the "
           "halls in a second Fresing Render with a window, and two pictures: all halls from outside, and one hall from inside",
      shows="Whether a site of many buildings stays quick on this PC: one change (about 0.15 to 0.3 s on the 4-core test machine), how "
            "much slower the view turns with 200 halls (the aim: at most 1.2 times), and – first numbers with a graphics card – "
            "what a picture of them costs",
      not_shown="Your own buildings; the pictures are plain test pictures with a fixed number of samples")
def heavy_many_buildings(ctx):
    import statistics

    import bpy
    from mathutils import Vector

    from ..blender import maker_far, maker_lamps, maker_site as MS, maker_terrain as MT, maker_workshop as MW, render, world
    from ..core import studio
    from . import estate, stress
    scene = ctx.scene_of("heavy.import")
    n = 12 if small() else 200
    folder = os.path.join(ctx.work, "many_buildings")
    os.makedirs(folder, exist_ok=True)

    def save(name):
        path = os.path.join(folder, name + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        return path

    def timed(fn, *a, **kw):
        t0 = time.perf_counter()
        fn(*a, **kw)
        bpy.context.view_layer.update()
        return time.perf_counter() - t0
    before = save("Heavy machine")
    try:
        side = 500.0 if small() else 1000.0
        t = MT.make(scene, side, side, 2.0)
        t.hills(amp=4.0, scale=120.0, seed=4, keep_flat=40.0, centre=MT._middle(t))
        MT.update(scene)
        bare = save("Ground")
        ws = estate.workshop(n, MT._middle(t), t)
        made = timed(MW.new_from, scene, ws)
        ctx.metric("halls", n, "")
        ctx.metric("halls made", made, "s")
        _check(len(set(maker_far.joined(scene).values())) == n, "not every hall is one object")
        MW.checked(scene)
        b = MS.buildings(scene)[0]
        oid = next(o.id for o in MW.get(scene).openings if o.kind == "door")
        MW.set_room(scene, b.rooms[0], eaves=6.0)                       # (the first change after a build is not the measure)
        eaves = [timed(MW.set_room, scene, b.rooms[0], eaves=6.1 + 0.1 * k) for k in range(3)]
        door = [timed(MW.set_opening, scene, oid, width=1.05 + 0.05 * k) for k in range(3)]
        move = [timed(MS.move, scene, b.id, 1.0 if k % 2 else -1.0, 0.0) for k in range(3)]
        change = [statistics.median(v) for v in (eaves, door, move)]
        for name, v in zip(("a hall's height changed", "a door changed", "a hall moved"), change):
            ctx.metric(name, v, "s")
        full = save("Halls")
        ctx.metric("the halls add to the project", (os.path.getsize(full) - os.path.getsize(bare)) / 1e6, "MB")
        turn = _turned(ctx, stress, folder, {"ground": bare, "halls": full})

        s = scene.fresing
        s.live_update = False
        for k, v in studio.look_settings("SUN", s.background).items():
            setattr(s, k, v)
        world.apply(scene, s)
        cam = bpy.data.objects.new("Heavy halls", bpy.data.cameras.new("Heavy halls"))
        cam.data.clip_end = 5000.0
        scene.collection.objects.link(cam)
        scene.camera = cam
        device = render.apply_quality(scene, "final")
        r, c = scene.render, scene.cycles
        r.resolution_x, r.resolution_y, r.resolution_percentage = (320, 180, 100) if small() else (1920, 1080, 100)
        r.image_settings.file_format = "PNG"
        c.samples, c.use_adaptive_sampling = (4 if small() else 64), False

        def shot(name, at, to, lens):
            cam.data.lens = lens
            m = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
            m.translation = at
            cam.matrix_world = m
            bpy.context.view_layer.update()
            maker_lamps.sync_for_render(scene)
            r.filepath = os.path.join(folder, name + ".png")
            return timed(bpy.ops.render.render, write_still=True)
        x, y = MT._middle(MT.current(scene))
        shot("Warm up", (x - 210.0, y - 260.0, 95.0), (x, y, 0.0), 32.0)            # (the graphics card's programs are made)
        out = shot("Outside", (x - 210.0, y - 260.0, 95.0), (x, y, 0.0), 32.0)
        _check(c.use_light_tree, "the picture from outside is not set up for many lamps")
        b = MS.building(scene, b.id)
        poly = b.polys[0]
        (ax, ay), (cx, cy) = poly[0], poly[2]
        z = b.level
        inside = shot("Inside", (ax + 0.06 * (cx - ax), ay + 0.06 * (cy - ay), z + 2.6), (cx, cy, z + 2.8), 20.0)
        _check(not c.use_light_tree, "the picture from inside is not set up for one hall's lamps")
        ctx.metric("picture from outside", out, "s")
        ctx.metric("picture inside a hall", inside, "s")
        ctx.metric("pictures made with", device[:60], "")
        _memory(ctx)
    finally:
        bpy.ops.wm.open_mainfile(filepath=before)                       # the lines after this one see the machine as it was
    _check(max(change) < 2.0, f"one change of one hall took {max(change):.1f} s: too slow")
    return (f"{n} halls made in {made:.0f} s; one changed in {change[0]:.2f} s (height), {change[1]:.2f} s (a door), {change[2]:.2f} s "
            f"(moved); {turn}; a picture from outside {out:.1f} s, inside one hall {inside:.1f} s")


def _turned(ctx, stress, folder: str, projects: dict) -> str:
    """The 3D view turned in each project ({name: .blend}, the first is what the last is held against), in words."""
    exe = stress.orbit_program()
    if not exe:
        return "the view's turning not measured (Blender as a Python module has no window)"
    if not ctx.has_gpu and sys.platform == "win32":
        return "the view's turning not measured (no graphics card here)"
    pictures = stress.ORBIT_PICTURES if ctx.has_gpu else stress.ORBIT_PICTURES_NO_GPU
    ms = []
    for name, blend in projects.items():
        answer = os.path.join(folder, f"turned {name}.json")
        ans = stress.run_orbit_child(stress.orbit_command(exe, blend, answer, pictures), answer,
                                     os.path.join(folder, f"turned {name}.log"))
        if ans.get("error"):
            if not ctx.has_gpu:
                ctx.gpu_optional(RuntimeError(ans["error"]))
            raise RuntimeError("the Blender with a window: " + str(ans["error"])[:200])
        ms.append(float((ans.get("turning") or {}).get("median_ms", 0.0)))
        ctx.metric(f"a picture of the turning view, {name}", ms[-1], "ms")
    k = ms[-1] / ms[0] if ms[0] else 0.0
    ctx.metric("the view with the halls", k, "x")
    return f"the view turns {k:.2f} times as slowly with them" + ("" if ctx.has_gpu else " (no graphics card here: not judged)")


@line("heavy.generate", "Big machine: a generated workshop round it, Again ten times", "0.2.671", (H,),
      requires=("heavy.import",), expected=60,
      what="A machine shop generated round the 3,000-part machine, then Again ten times, Only the looks and Only the things",
      shows="Whether trying one workshop after the other stays quick with a big model in the project (the aim: at most 2 s "
            "each), and whether the machine stays where it stands",
      not_shown="The window's own redraw (what the graphics card draws), the shaders it makes for a new look")
def heavy_generate(ctx):
    import bpy

    from ..blender import maker_workshop, ops_maker_generate as O
    scene = ctx.scene_of("heavy.import")
    tab, mode = scene.fresing.maker.tab, scene.fresing.maker.mode
    root = maker_workshop.machine_roots(scene)[0]
    stood = root.matrix_world.translation.copy()

    def timed(fn, *a):
        t0 = time.perf_counter()
        fn(*a)
        bpy.context.view_layer.update()
        return time.perf_counter() - t0
    first = timed(O.set_up_test, scene)
    times = [timed(O.again, scene) for _ in range(3 if small() else 10)]
    looks, things = timed(O.again, scene, "looks"), timed(O.again, scene, "things")
    if (root.matrix_world.translation - stood).length > 1e-6:
        raise RuntimeError("the machine moved")
    n = len(scene.objects)
    maker_workshop.remove(scene)                 # the lines after this one see the machine as it was
    O.forget()
    scene.fresing.maker.tab, scene.fresing.maker.mode = tab, mode
    ctx.metric("objects in the project", n, "")
    ctx.metric("the first workshop", first, "s")
    ctx.metric("Again (slowest)", max(times), "s")
    ctx.metric("Again (middle one)", sorted(times)[len(times) // 2], "s")
    _memory(ctx)
    return (f"{n} objects: the first workshop in {first:.2f} s, Again in {min(times):.2f} to {max(times):.2f} s, only the "
            f"looks {looks:.2f} s, only the things {things:.2f} s")


@line("heavy.area", "Big machine: a yard, a quay and a field generated round it", "0.2.757", (H,),
      requires=("heavy.import",), expected=120,
      what="An industrial yard, a quay at the sea and a field with a road, Medium, generated one after the other round the "
           "3,000-part machine, with their halls, things, cars and plants",
      shows="How long you wait after Generate with a big model in the project, what a step of the time line costs with the yard "
            "in it, and whether the machine stays where it stands",
      not_shown="The window's own redraw (what the graphics card draws)")
def heavy_area(ctx):
    import bpy

    from ..blender import maker_area, maker_terrain, maker_workshop, ops_maker_area as O
    scene = ctx.scene_of("heavy.import")
    tab, mode = scene.fresing.maker.tab, scene.fresing.maker.mode
    root = maker_workshop.machine_roots(scene)[0]
    stood = root.matrix_world.translation.copy()
    O.forget()
    O.FORM["size"] = "S" if small() else "M"
    made, now = {}, scene.frame_current

    def step():
        t0 = time.perf_counter()
        scene.frame_set(now)
        return time.perf_counter() - t0
    alone = min(step() for _ in range(3))
    for kind in ("quay", "field", "yard"):
        O.FORM["kind"] = kind
        t0 = time.perf_counter()
        O.generate(scene, "1")
        bpy.context.view_layer.update()
        made[kind] = time.perf_counter() - t0
        if (root.matrix_world.translation - stood).length > 1e-6:
            raise RuntimeError(f"the machine moved for the {kind}")
        ctx.metric(f"a {kind}", made[kind], "s")
    beside = min(step() for _ in range(3))
    n = len(scene.objects)
    maker_area._clear(scene, False)               # the lines after this one see the machine as it was
    maker_terrain.remove(scene, put_back=True)
    O.forget()
    scene.fresing.maker.tab, scene.fresing.maker.mode = tab, mode
    ctx.metric("a step of the time line, the machine alone", alone, "s")
    ctx.metric("a step of the time line in the yard", beside, "s")
    _memory(ctx)
    return (f"{n} objects: {', '.join(f'{k} {v:.1f} s' for k, v in made.items())}; a step of the time line {alone * 1000:.0f} ms alone, "
            f"{beside * 1000:.0f} ms in the yard")


@line("heavy.float", "Big machine: 100 things float on the sea beside it", "0.2.657", (H,),
      requires=("heavy.import",), expected=90,
      what="The open sea at Beaufort 5 round the 3,000-part machine with 100 props in it (containers, pallets, tanks): put in "
           "the water at once, then a film of 10 s built; no foam and no wet band (more than 20 things)",
      shows="How long 100 floating things take to work out, how much room their "
            "keys take in the project, and a step of the time line with them in it",
      not_shown="Rendering, foam (off for more than 20 things), your own parts as floating things")
def heavy_float(ctx):
    import bpy

    from ..blender import animation, cameras, float_example, floaters, surroundings
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    was = (s.background, s.env_detail, s.sea.type, s.water_level, s.sea_moving, s.sea_foam)
    seconds = 1.0 if small() else 10.0
    float_example.sea(scene, 5.0)
    kinds = ("CONTAINER", "PALLET", "PALLET", "IBC")
    obs = [surroundings.add_prop(scene, kinds[i % 4]) for i in range(100)]
    for i, ob in enumerate(obs):
        ob.location = (40.0 + 9.0 * (i % 10), 7.0 * (i // 10) - 30.0, 0.0)
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    floaters.add(scene, obs)
    bpy.context.view_layer.update()
    ctx.metric("100 things put in the water", time.perf_counter() - t0, "s")
    steps = []
    for f in range(2, 12):
        t0 = time.perf_counter()
        scene.frame_set(f)
        steps.append(time.perf_counter() - t0)
    a = s.animations.add()
    a.name, a.tail, a.fps = "PC check afloat", seconds, "25"
    name = a.name
    cam = cameras.add_camera(scene, "ISO", 35.0, "PC check afloat")
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera = "CAMERA", 0.0, 0.04, cam
    t0 = time.perf_counter()
    r = animation.bake(scene, a)
    build = time.perf_counter() - t0
    cost = floaters.cost(scene)
    played = []
    for f in range(2, min(r["frames"], 12)):
        t0 = time.perf_counter()
        scene.frame_set(f)
        played.append(time.perf_counter() - t0)
    z = [ob.matrix_world.translation.z for ob in obs]
    foam = any(o.get("fr_float") == "ring" for o in scene.objects)
    animation.clear_keys(scene)                  # the lines after this one see the machine as it was
    floaters.remove(scene, obs)
    for ob in obs + [cam]:
        bpy.data.objects.remove(ob)
    s.animations.remove(s.animations.find(name))
    s.background, s.env_detail, s.sea.type, s.water_level, s.sea_moving, s.sea_foam = was
    if r["warnings"]:
        raise RuntimeError("; ".join(r["warnings"]))
    if max(abs(v) for v in z) > 6.0 or foam:
        raise RuntimeError("a thing left the water" if not foam else "100 things have foam: it must be off")
    ctx.metric("a step of the time line before Build (slowest of 10)", max(steps) * 1000.0, "ms")
    ctx.metric("build, all 100", build, "s")
    ctx.metric("their share of the build", cost["seconds"], "s")
    ctx.metric("a step of the built film (slowest of 10)", max(played) * 1000.0 if played else 0.0, "ms")
    ctx.metric("size in the project", cost["bytes"] / 1e6, "MB")
    _memory(ctx)
    return (f"100 things for {seconds:.0f} s worked out in {cost['seconds']:.1f} s, {cost['keys']:,} keyed moments, "
            f"{cost['bytes'] / 1e6:.2f} MB in the project")


@line("heavy.maker_crane", "Big machine: an overhead crane in the workshop round it follows the hall", "0.2.622", (H,),
      requires=("heavy.import",), expected=40,
      what="The made-up hall of the Surroundings maker built round the 3,000-part machine, a crane added by the hall's "
           "size, then the hall's eaves changed five times: each time the crane is made again in its place, its joints "
           "kept",
      shows="How long Add crane takes in a big project (measured on the 4-core test machine with 25,000 other objects: "
            "4–6 s) and how long a change of the hall takes with the crane in it (the crane's own part there 0.2–0.3 s)",
      not_shown="A corner dragged with the mouse (the crane stands still meanwhile and follows at the release)")
def heavy_maker_crane(ctx):
    import bpy

    from ..blender import maker_cranes as MC, maker_workshop as M, ops_maker_cranes as O, workshop_crane as WC
    scene = ctx.scene_of("heavy.import")
    M.set_up_test(scene, ctx.work)
    rid = M.get(scene).rooms[0].id
    t0 = time.perf_counter()
    cid = O.add_by_size(scene, rid)
    bpy.context.view_layer.update()
    added = time.perf_counter() - t0
    root = MC.roots(scene).get(cid)
    _check(root is not None, "Add crane made no crane")
    names = [WC.joint(scene, root, k).name for k in ("bridge", "trolley", "hoist")]
    rail = WC.crane_of(root).rail_z
    secs, own = [], []
    for k in range(5):
        t0 = time.perf_counter()
        M.set_room(scene, rid, eaves=M.TEST_EAVES + 0.2 * (k + 1))
        bpy.context.view_layer.update()
        secs.append(time.perf_counter() - t0)
        own.append(MC.TIMES.get("models", 0.0))
    now = MC.roots(scene).get(cid)
    _check(now == root and [WC.joint(scene, now, k).name for k in ("bridge", "trolley", "hoist")] == names,
           "the crane lost its joints when the hall changed")
    up = WC.crane_of(now).rail_z - rail
    _check(abs(up - 1.0) < 0.01, f"the eaves went up 1 m, the crane's rail {up:.2f} m")
    n = len(scene.objects)
    M.remove(scene)                              # the lines after this one see the machine as it was
    _check(not MC.roots(scene), "the crane stayed when the workshop was removed")
    ctx.metric("objects in the project", n, "")
    ctx.metric("crane added", added, "s")
    ctx.metric("hall's eaves with a crane (slowest of 5)", max(secs), "s")
    ctx.metric("the crane's own part (slowest of 5)", max(own), "s")
    _memory(ctx)
    return (f"{n} objects: a crane added in {added:.2f} s; the hall's eaves changed in {max(secs):.2f} s, the crane's "
            f"own part {max(own):.2f} s (slowest of 5)")


@line("heavy.bg_workshop", "Big machine: Background: Workshop with overhead crane picked and taken away", "0.2.651", (H,),
      requires=("heavy.import",), expected=60,
      what="Task 0639a: beside the 3,000-part machine the background Workshop with overhead crane is picked, fitted again "
           "with nothing changed, and another background picked",
      shows="How long one click takes in a big project: the hall, crane, doors and contents made, and taken away again",
      not_shown="The 3D view's own drawing on your screen (the check runs without a window)")
def heavy_bg_workshop(ctx):
    import bpy

    from ..blender import bg_workshop, maker_workshop as M, surroundings
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    was = s.background
    if M.has_workshop(scene):
        M.remove(scene)
    n = len(scene.objects)

    def timed(fn):
        t0 = time.perf_counter()
        fn()
        bpy.context.view_layer.update()
        return time.perf_counter() - t0

    pick = timed(lambda: setattr(s, "background", bg_workshop.KIND))
    told = bg_workshop.check_test(scene)
    fit = timed(lambda: surroundings.ensure(scene, s, replace=True))
    _check(bg_workshop.ours(scene), "Fit surroundings to the model: the hall is no longer the background's")
    away = timed(lambda: setattr(s, "background", "COLOR"))
    _check(not M.has_workshop(scene), "the hall stayed when another background was picked")
    s.background = was                           # the lines after this one see the machine as it was
    ctx.metric("objects in the project", n, "")
    ctx.metric("workshop picked", pick, "s")
    ctx.metric("fitted again", fit, "s")
    ctx.metric("another background picked", away, "s")
    _memory(ctx)
    return f"{n} objects: picked in {pick:.2f} s, fitted again in {fit:.2f} s, gone in {away:.2f} s; {told}"


@line("heavy.crane_drag", "Big machine: a crane dragged and standing still beside it, ground drawing on and off", "0.2.508", (H,),
      requires=("heavy.import",), expected=95,
      what="An AT-500 from the library placed beside the 3,000-part machine; its slew turned 60 steps of 0.5° as a mouse "
           "drag does, with the lifting plan's drawing on the ground (exclusion zone, outlines, reach rings, footprint) "
           "off and then on; then the crane standing still and the view redrawn 6 times 0.25 s apart (an orbit, a "
           "hover over the panel), the drawing off and on; the crane taken away again",
      shows="The time of one drag step with the drawing on the ground off and on (the aim: on costs a few ms more, "
            "task 0660 – before it a step took ~0.4–0.7 s), the slowest step, and that the rest of the project is not "
            "looked at while the crane moves; the time of one redraw of a still crane, off and on (task 0692: before "
            "it every redraw passed over the whole project again – ~0.3 s at 25k objects, ~1 s with the drawing on)",
      not_shown="Drawing the lines on your screen (the check runs without a window); a drag with the mouse in the "
                "side panel (the panel's own redraws)")
def heavy_crane_drag(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import lifting
    from ..blender import lifting_zones as LZ
    from . import lift_drag
    scene = ctx.scene_of("heavy.import")
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for ob in scene.objects:
        if ob.type == "MESH":
            w = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
            lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
    at = (float(lo[0]) - 14.0, float((lo[1] + hi[1]) / 2.0), float(lo[2]))      # 14 m off the machine's side
    t0 = time.perf_counter()
    crane = lift_drag.place_crane(bpy.context, "AT-500", at)
    ctx.metric("crane placed", time.perf_counter() - t0, "s")
    was = LZ.DEFER[0]
    LZ.DEFER[0] = True                          # as in the app's window (a background run passes over every look)
    try:
        off = lift_drag.drag(scene, crane, ground=False, steps=60)
        on = lift_drag.drag(scene, crane, ground=True, steps=60)
        still_off = _still_crane(scene, ground=False)
        still_on = _still_crane(scene, ground=True)
    finally:
        LZ.DEFER[0] = was
        lifting.plan(scene).show_ground = False
        lifting.remove(scene, crane)            # the lines after this one see the machine as it was
        _update()
    ctx.metric("drag step, drawing off", off["ms"], "ms")
    ctx.metric("drag step, drawing on", on["ms"], "ms")
    ctx.metric("slowest step, drawing on", on["worst"], "ms")
    ctx.metric("drawing's own work a step", on["split"].get("ground", 0.0), "ms")
    ctx.metric("passes over the project while dragging", on["walks"], "")
    _check(on["walks"] == 0, f"the whole project was looked at {on['walks']} times while the crane moved")
    _check(on["views"] >= 1 and on["outlines"] >= 1, "the drawing on the ground was not worked out while it was on")
    _check(off["views"] == 0 and off["outlines"] == 0, "the drawing was worked out while it was off")
    _check(on["ms"] < 3.0 * off["ms"] + 15.0,
           f"a drag step takes {on['ms']:.1f} ms with the drawing, {off['ms']:.1f} ms without: too slow")
    ctx.metric("redraw of a still crane, drawing off", still_off["ms"], "ms")
    ctx.metric("redraw of a still crane, drawing on", still_on["ms"], "ms")
    ctx.metric("passes over the project while it stands", still_off["walks"] + still_on["walks"], "")
    _check(still_off["walks"] == 0 and still_on["walks"] == 0,
           f"a still crane looked at the whole project {still_off['walks']} / {still_on['walks']} times in "
           f"{still_off['redraws']} redraws (drawing off / on)")
    _memory(ctx)
    return (f"drag step {off['ms']:.1f} ms with the ground drawing off, {on['ms']:.1f} ms on (slowest "
            f"{on['worst']:.0f} ms); the project not looked at while moving; a redraw of the still crane "
            f"{still_off['ms']:.1f} / {still_on['ms']:.1f} ms (off / on)")


def _still_crane(scene, ground: bool, redraws: int = 6, gap: float = 0.25) -> dict:
    """Task 0692: the crane standing still, ``redraws`` redraws of the 3D view ``gap`` s apart (an orbit, a hover over
    the panel) – what each asks of the hook bar and the drawing on the ground. {"ms": a redraw's mean, "walks": passes
    over the project, "redraws"}."""
    import bpy

    from ..blender import lifting
    from ..blender import lifting_path as LP
    from ..blender import lifting_zones as LZ
    lifting.plan(scene).show_ground = ground
    bpy.context.view_layer.update()
    for _ in range(2):                          # the look once the pose has stood (after the drag): one pass
        time.sleep(LZ.LIVE_STILL + 0.05)
        LP.forget_live()
        LP.bar_numbers(scene)
        LZ.drawing(scene)
    w0 = LZ.COUNT["walk"]
    spent = 0.0
    for _ in range(redraws):
        time.sleep(gap)
        LP.forget_live()                        # each redraw asks again, as after the live rows' time
        t0 = time.perf_counter()
        LP.bar_numbers(scene)
        LZ.drawing(scene)
        spent += time.perf_counter() - t0
    return {"ms": round(1000.0 * spent / redraws, 2), "walks": LZ.COUNT["walk"] - w0, "redraws": redraws}


@line("heavy.soil", "Big machine: live ground dug beside it, by hand and in a film", "0.2.676", (H,),
      requires=("heavy.import",), expected=60,
      what="Task 0861b: the invented trencher and excavator imported beside the 3,000-part machine; the share dragged 40 steps "
           "through a bed of sand; then their film worked out and played, with the ground and without it",
      shows="Whether the live ground stays quick with a big model in the project: a drag step and a played picture with the "
            "ground, against the same picture without it, and how long the film takes to be worked out (measured on the "
            "4-core test machine beside 11,500 objects: 9 ms more a picture, a drag step 41 ms, 100 pictures in 4 s)",
      not_shown="What the graphics card draws (the check runs without a window)")
def heavy_soil(ctx):
    import bpy
    import numpy as np

    from ..blender import animation, build, joints, live_made, remove, soil, soil_example
    scene = ctx.scene_of("heavy.import")
    res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, soil_example.MODEL), quality="draft")
    _check(res == {"FINISHED"}, f"the import returned {res}: {scene.fresing.last_message}")
    _update()
    root = build.model_root_of(soil_example.named(scene, "SHARE"))
    n0 = len(scene.fresing.animations)
    try:
        soil_example.add_joints(scene)
        soil_example.add_parts(scene)
        soil.refresh(scene)
        steps = []
        for k in range(1, 41):
            joints.set_value(scene.fresing.joints["Share"], soil_example.DOWN * min(k, 10) / 10)
            joints.set_value(scene.fresing.joints["Trencher"], 0.1 * max(k - 10, 0))
            _update()
            t0 = time.perf_counter()
            with live_made.updating():
                soil.sync(scene, soil.BUDGET)
            steps.append(1000.0 * (time.perf_counter() - t0))
        a = soil_example.add_animation(scene, 4.0)
        animation.bake(scene, a)
        t0 = time.perf_counter()
        soil.prepare(scene)
        made = time.perf_counter() - t0

        def play():
            out = []
            for f in range(scene.frame_start, scene.frame_start + 60):
                t0 = time.perf_counter()
                scene.frame_set(f)
                out.append(1000.0 * (time.perf_counter() - t0))
            return float(np.median(out))
        play()
        on = play()
        got = soil_example.result(scene)
        scene.fresing.soil.show = False
        soil.refresh(scene)
        off = play()
    finally:
        animation.clear_keys(scene)
        while len(scene.fresing.animations) > n0:
            scene.fresing.animations.remove(len(scene.fresing.animations) - 1)
        remove.remove(scene, [root])                # the lines after this one see the machine as it was
        soil.refresh(scene)
        _update()
    ctx.metric("drag step, the ground's work", float(np.median(steps)), "ms")
    ctx.metric("ground worked out", made, "s")
    ctx.metric("picture with the ground", on, "ms")
    ctx.metric("picture without it", off, "ms")
    _check(got["lost"] < 1e-4, f"{got['lost']:.4f} m3 of soil was lost")
    _check(on < off + 60.0, f"a picture takes {on:.0f} ms with the ground, {off:.0f} ms without: too slow")
    _memory(ctx)
    return (f"a drag step costs the ground {np.median(steps):.0f} ms; {got['pictures']} pictures worked out in {made:.1f} s; "
            f"a picture {on:.0f} ms with it, {off:.0f} ms without")


@line("heavy.winch_sea", "Big machine: a crane's winch works against a rough sea in a 60 s film beside it", "0.2.694", (H,),
      requires=("heavy.import",), expected=60,
      what="Task 0858d: the app's vessel under the 3,000-part machine in a rough sea, a small test crane on her deck; a film of "
           "1,500 pictures built and played with the crane's winch Off and then Active, and the crane posed with the winch on",
      shows="What the winch adds to Build, to a played picture and to a posed joint in a big project (measured on the 4-core test "
            "machine: Build 0.4 s more, a played picture less than 1 ms more)",
      not_shown="What the graphics card draws (the check runs without a window)")
def heavy_winch_sea(ctx):
    import bpy

    from ..blender import animation, deck_example as DE, joints, lifting, winch_sea as LS, vessel_motion as VM
    from ..blender import winch_sea_example as X, world
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing
    seconds = 12.0 if small() else 60.0
    was, n0, crane, out = (s.background, s.sea_state, VM.settings(scene).enabled), len(s.animations), None, {}
    try:
        s.background, s.sea_state = "DECK", "ROUGH"
        _update()
        crane = lifting.place(bpy.context, DE.item("pedestal"), (-30.0, X.SIDE, 0.0), math.radians(90.0),
                              on=bpy.data.objects.get(DE.FLOOR)).name
        c = lifting.crane_named(scene, crane)
        DE.set_to(scene, c, **X.POSE)
        c.winch.speed, c.winch.accel, c.winch.delay_known, c.winch.delay = X.SPEED, X.ACCEL, True, X.DELAY
        VM.settings(scene).enabled = True
        VM.changed(scene)
        _update()
        a = s.animations.add()
        a.name, a.fps, a.tail = "Winch at sea", "25", seconds - 6.0
        X.add_lift(scene, a, {"ACTIVE": crane})
        name = LS.hoist(scene, c).motion.name

        def play():
            took, z = [], []
            for f in range(170, 230):            # (the lift is done: only the sea)
                t0 = time.perf_counter()
                scene.frame_set(f)
                took.append(1000.0 * (time.perf_counter() - t0))
                z.append(scene.objects[name].matrix_world.translation.z)
            return float(np.median(took)), float(np.ptp(z))
        for mode in ("OFF", "ACTIVE", "OFF", "ACTIVE"):          # (the second round counts: the first fills the caches)
            LS.set_mode(scene, lifting.crane_named(scene, crane), mode)
            t0 = time.perf_counter()
            animation.bake(scene, a)
            out[mode] = (time.perf_counter() - t0, *play())
        keys = LS.LAST[0]["keys"] if LS.LAST else 0
        animation.clear_keys(scene)
        _update()
        j = LS.hoist(scene, lifting.crane_named(scene, crane))
        steps = []
        for k in range(5):
            t0 = time.perf_counter()
            joints.set_value(j, 2.0 + 0.1 * k)
            _update()
            LS.sync(scene)
            steps.append(1000.0 * (time.perf_counter() - t0))
    finally:
        animation.clear_keys(scene)
        while len(s.animations) > n0:
            s.animations.remove(len(s.animations) - 1)
        if crane is not None:
            lifting.remove(scene, lifting.crane_named(scene, crane))
        VM.settings(scene).enabled = was[2]
        s.background, s.sea_state = was[:2]
        VM.changed(scene)
        world.apply(scene, s)
        _update()
    more, frame = out["ACTIVE"][0] - out["OFF"][0], out["ACTIVE"][1] - out["OFF"][1]
    ctx.metric("Build, winch Off", out["OFF"][0], "s")
    ctx.metric("the winch adds to Build", more, "s")
    ctx.metric("played picture, winch Off", out["OFF"][1], "ms")
    ctx.metric("the winch adds to a picture", frame, "ms")
    ctx.metric("a posed joint and the winch worked out again", float(np.median(steps)), "ms")
    _check(out["ACTIVE"][2] < 0.5 * out["OFF"][2], f"the hook moves {out['ACTIVE'][2]:.2f} m with the winch, {out['OFF'][2]:.2f} m without")
    _check(more < 10.0, f"the winch adds {more:.1f} s to Build: too slow")
    _check(frame < 15.0, f"the winch adds {frame:.1f} ms to a picture: too slow")
    _memory(ctx)
    return (f"Build {out['OFF'][0]:.1f} s, {more:+.1f} s with the winch ({keys} keys); a picture {out['OFF'][1]:.0f} ms, "
            f"{frame:+.1f} ms with it; a posed joint {np.median(steps):.0f} ms")


@line("heavy.slot", "Big machine: a slot 10 m deep dug beside it", "0.2.725", (H,), requires=("heavy.import",), expected=60,
      what="Task 0920: a plain block 0.6 m wide and 12 m high beside the 3,000-part machine goes 10 m into the ground and 30 m along, "
           "ticked Digs a narrow slot; its film worked out and played. Then the same film without the tick, 1 m deep, as Live ground "
           "did before, and with the ground switched off",
      shows="What a picture costs with a slot 10 m deep and with an ordinary shallow furrow, and how long the film takes to be worked "
            "out. The slot may cost at most 10 ms a picture more on a PC as quick as the test machine",
      not_shown="What the graphics card draws (the check runs without a window)")
def heavy_slot(ctx):
    import bpy
    import numpy as np

    from ..blender import logic, ops_soil, remove, soil
    scene = ctx.scene_of("heavy.import")
    s = scene.fresing.soil
    lo, hi = logic.cached_bounds(scene)
    first, span = scene.frame_start, (scene.frame_start, scene.frame_end)
    was, built = (s.place, s.level, s.show), scene.fresing.anim_baked
    x0, y0, n = float(lo[0]), float(hi[1]) + 12.0, 240
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x0, y0, 8.0))
    ob = bpy.context.object
    ob.name, ob.scale = "Slot block", (1.2, 0.6, 12.0)

    def film(deep):
        ob.animation_data_clear()
        for f, x, z in ((0, 0.0, 0.5), (60, 0.0, -deep), (n, 30.0, -deep)):
            ob.location = (x0 + x, y0, z + 6.0)
            ob.keyframe_insert("location", frame=first + f)
        soil.changed(scene)
        t0 = time.perf_counter()
        soil.prepare(scene)
        made = time.perf_counter() - t0
        play()
        return made, min(play() for _ in range(3))   # (a busy moment of the PC only makes a round slower: the best one counts)

    def play():
        out = []
        for f in range(first + 140, first + 200):
            t0 = time.perf_counter()
            scene.frame_set(f)
            out.append(1000.0 * (time.perf_counter() - t0))
        return float(np.median(out))
    try:
        scene.frame_end = first + n
        scene.fresing.anim_baked = "Slot"           # (its keys are the film)
        s.place, s.show = "BED", True
        ops_soil.tick(scene, [ob], slot=True)
        s["level"] = 0.0
        made, on = film(10.0)
        run = soil.run_of(scene)
        deep = -float(np.nanmin(run.sim.f.profile(np.linspace(x0, x0 + 24.0, 200), np.full(200, y0)).bottom))
        soil.row_of(scene, ob).slot = False
        made1, plain = film(1.0)
        s.show = False
        soil.refresh(scene)
        off = play()
    finally:
        ops_soil.tick(scene, [ob], on=False)
        remove.remove(scene, [ob])                  # the lines after this one see the machine as it was
        s.place, s.show = was[0], was[2]
        s["level"] = was[1]
        scene.fresing.anim_baked = built
        scene.frame_start, scene.frame_end = span
        scene.frame_set(first)
        soil.refresh(scene)
        _update()
    ctx.metric("picture with a slot 10 m deep", on, "ms")
    ctx.metric("picture with a furrow 1 m deep", plain, "ms")
    ctx.metric("picture without the ground", off, "ms")
    ctx.metric("slot worked out", made, "s")
    _check(abs(deep - 10.0) < 0.01, f"the slot is {deep:.2f} m deep, not 10 m")
    # what the slot adds: 40 ms, or on a slower PC the plain furrow's own time (task 1022: 44 beside 71 ms on GitHub's machines)
    _check(on < plain + max(40.0, 0.95 * plain), f"a picture takes {on:.0f} ms with the slot, {plain:.0f} ms with a plain furrow: too slow")
    _memory(ctx)
    return (f"a picture takes {on:.0f} ms with a slot 10 m deep, {plain:.0f} ms with a furrow 1 m deep, {off:.0f} ms without the ground; "
            f"{n} pictures worked out in {made:.1f} s ({made1:.1f} s without the slot)")


@line("heavy.train", "Big machine: a goods train of 60 wagons goes 5 km beside it", "0.2.757", (H,), requires=("heavy.import",), expected=60,
      what="Task 0905e2: a curved line of 7 km beside the 3,000-part machine, a goods train of 60 wagons (1 km long) put on it and sent 5 km along; "
           "Build, then the film played",
      shows="How long Build takes for a long train, how many keys it makes and what its 430 moving parts cost in a picture. Build may take at most 60 s",
      not_shown="What the graphics card draws (the check runs without a window)")
def heavy_train(ctx):
    import numpy as np

    from ..blender import animation, logic, rail_drive as T, rails
    from ..core import rail_drive as R
    from ..core import rail_net as N
    scene = ctx.scene_of("heavy.import")
    lo, hi = logic.cached_bounds(scene)
    wagons, far = (4, 300.0) if small() else (60, 5000.0)
    first, span = scene.frame_start, (scene.frame_start, scene.frame_end)
    x = np.arange(0.0, far + 2400.0, 200.0)
    y = float(hi[1]) + 40.0 + 80.0 * (1.0 - np.cos(x / 700.0))
    net = N.Net("NL", (N.Track("t1", tuple((float(lo[0]) + float(a), float(b)) for a, b in zip(x, y)), use="main"),))
    item = a = None
    try:
        rails.put(scene, net)
        t0 = time.perf_counter()
        item = T.put(scene, T.ready_cars("GOODS", wagons), N.Place("t1", 1300.0 if wagons > 10 else 200.0, 1))
        put = time.perf_counter() - t0
        trip = T.read(item)
        T.write(scene, item, R.Trip(at=trip.at, goals=(R.Goal("t1", trip.at.m + far),)))
        a, _b = T.add_step(scene, item)
        t0 = time.perf_counter()
        said = animation.bake(scene, a)["warnings"]
        made, keys = time.perf_counter() - t0, T.STATS["keys"]
        _check(not said, "Build says: " + "; ".join(said))
        out = []
        for f in range(first + 100, first + 160):
            t0 = time.perf_counter()
            scene.frame_set(f)
            out.append(1000.0 * (time.perf_counter() - t0))
        got = T.test_check(scene, item, 2)
    finally:
        if a is not None:
            animation.clear_keys(scene)
            s = scene.fresing
            s.animations.remove(next(i for i, q in enumerate(s.animations) if q == a))
        if item is not None:
            T.remove(scene, item, vehicles_too=True)
        rails.put(scene, None)
        scene.frame_start, scene.frame_end = span
        scene.frame_set(first)
        _update()
    ctx.metric("train put down", put, "s")
    ctx.metric("Build with the train", made, "s")
    ctx.metric("a played picture with the train", float(np.median(out)), "ms")
    _check(got["beside"] < 0.003 and got["over"] < 0.003, f"a wheel stands {1000 * got['beside']:.1f} mm beside its rail")
    _check(made < 60.0, f"Build took {made:.0f} s")
    _memory(ctx)
    return f"{wagons} wagons over {far / 1000:g} km: put down in {put:.1f} s, Build {made:.1f} s with {keys:,} keys, a picture {np.median(out):.0f} ms"


@line("heavy.wall_details", "Wall details on a long street", "next", (H,), expected=25,
      what="Place and clear loose fittings on a street of 200 houses sharing one design",
      shows="Time to dress nearby houses and how many far fronts were skipped",
      not_shown="Render speed on a street of different designs or during a camera move")
def heavy_wall_details(ctx):
    import bpy
    from ..core import building_gen
    from ..blender import buildings, wall_details
    bpy.ops.wm.read_homefile(use_empty=True)
    ctx.loaded = ("", "")
    scene = bpy.context.scene
    count = min(200, sizes()["placed"]//15)
    proto = buildings.add(building_gen.make("row", 1, "nl_thirties"), "light", joined=True)[0]
    homes = [proto]
    for i in range(1, count):
        ob = proto.copy()
        scene.collection.objects.link(ob)
        ob.location.x += 6*i
        homes.append(ob)
    _update()
    started = time.perf_counter()
    added = wall_details.street(scene, homes, 1., eye=(0., -8., 2.))
    _update()
    elapsed = time.perf_counter()-started
    ctx.metric("dress fronts", elapsed, "s")
    _check(0 < len(added) < count, "The near and far fronts were not separated")
    _check(all(ob.parent.location.x < 70 for ob in added), "A distant house got a close fitting")
    wall_details.street(scene, homes, 0.)
    _check(not any(ob.get(wall_details.AUTO) for ob in scene.objects), "Automatic details were left behind")
    return f"{len(added)} nearby fronts out of {count} in {elapsed:.2f} s"
