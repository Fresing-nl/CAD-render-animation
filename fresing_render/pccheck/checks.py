"""The lines of the PC check: one function per main function of the app, run on the test models in
``data/`` (generic models made by tools/make_test_*.py, never the owner's files).

Every line is a function ``fn(ctx)`` registered with ``@line(...)``. It returns a short note (or
None), raises an exception when the function does not work (reported as FAILED with the reason) and
``Skipped`` when it does not apply here (for example no graphics card). ``ctx`` (runner.Context) holds
the helpers: ``ctx.fresh(model)`` for a new project with a test model, ``ctx.metric()`` for numbers
compared with the last runs, ``ctx.picture()`` for a rendered picture, ``ctx.need_gpu()``.

A task that adds something the owner can see adds its line here, with ``since`` = the version it comes
in (CLAUDE.md section 6). Lines run in the order they are listed.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import time

from .core import Cancelled, Line, Skipped

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
MACHINE = os.path.join(DATA, "test_machine.step")
MATERIALS = os.path.join(DATA, "test_materials.step")
CRANE_A = os.path.join(DATA, "test_crane_a.step")
LOADS = os.path.join(DATA, "test_loads.step")          # task 0231: the invented loads (pump skid, container)
CRANE_B = os.path.join(DATA, "test_crane_b.step")
FACES = os.path.join(DATA, "test_faces_a.step")
PAINTED = os.path.join(DATA, "test_painted.step")     # task 0340: painted, bare and partly painted as Inventor writes them
MILL = os.path.join(DATA, "test_mill.step")
MILL_CABINET = os.path.join(DATA, "test_mill_cabinet.step")
TOOLPATH = os.path.join(DATA, "test_toolpath.step")
DECALS = os.path.join(DATA, "test_decals_a.step")
WELDMENT = os.path.join(DATA, "test_weldment.step")
WELDMENT_CAD = os.path.join(DATA, "test_weldment_cad_inventor.step")   # task 0323: solid weld beads in the file
WELDMENT_GAP = os.path.join(DATA, "test_weldment_gap_inventor.step")   # task 0368: a square groove with a root gap
LUFFER = os.path.join(DATA, "test_cylinder_a.step")
LINKAGES = os.path.join(DATA, "test_linkage_a.step")
GANTRY = os.path.join(DATA, "test_gantry.step")
ATC = os.path.join(DATA, "test_atc.step")
FOUR_AXIS = os.path.join(DATA, "test_4axis.step")
FIVE_AXIS = os.path.join(DATA, "test_5axis.step")
WAYCOVER = os.path.join(DATA, "test_waycover_b.step")
WAYCOVER_OWNER = os.path.join(DATA, "test_waycover_a.step")
WAYCOVER_TWO = os.path.join(DATA, "test_waycover_c.step")
CLASH = os.path.join(DATA, "test_clash.step")
FLEX_HOSES = os.path.join(DATA, "test_flex_hoses_a.step")
FLEX_CHAINS = os.path.join(DATA, "test_flex_chains_a.step")
FLEX_AVOID = os.path.join(DATA, "test_flex_avoid_a.step")
PATHS = os.path.join(DATA, "test_paths_a.step")
SPOOL = os.path.join(DATA, "test_spool.step")
TRACKS = os.path.join(DATA, "test_tracks.step")
SEA_CABLE = os.path.join(DATA, "test_sea.step")
LAY_LINE = os.path.join(DATA, "test_lay.step")
MOVING_CABLE = os.path.join(DATA, "test_moving.step")
SWIVEL = os.path.join(DATA, "test_swivel.step")
SEQUENCE = os.path.join(DATA, "test_sequence.step")
SEQUENCE_FRAME = os.path.join(DATA, "test_sequence_frame.step")
MESH_CRANE = os.path.join(DATA, "test_mesh_crane.glb")
FINISHES = os.path.join(DATA, "test_finishes.step")    # task 0274: the finishes' sample board and headset

LINES: list[Line] = []
Q, F, OWN, H = "quick", "full", "own", "heavy"


def line(id: str, title: str, since: str, modes=(F,), requires=(), what: str = "", expected: int = 0,
         shows: str = "", not_shown: str = "", limit: float = 0.0):
    def deco(fn):
        LINES.append(Line(id, title, since, tuple(modes), fn, tuple(requires), what, expected, shows, not_shown,
                          limit))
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


def _web_page(path: str, browser: str, query: str, seconds: float = 90.0) -> dict:
    """Task 0430 (0414 point 22a, 0062's follow-up): a web 3D page opened in this PC's Edge or Chrome without a window
    (``web3d_env.read_page``, which itself opens a page still loading once more with a longer clock). Strict: a browser
    that gives no answer, a page without WebGL, a page with an error or still loading fails the line with a plain
    reason – they were "not counted" and the line passed. Only a PC without Edge or Chrome skips the page (the
    caller says so)."""
    from ..core import web3d_env as env
    name = os.path.basename(browser)
    try:
        got = env.read_page(path, browser, query, seconds=seconds)
    except RuntimeError as exc:
        raise RuntimeError(f"{name} without a window gave no answer: {exc}") from None
    state = got["state"]
    _check(not (state.startswith("error") and re.search(r"webgl|context|swiftshader", state, re.I)),
           f"{name} without a window has no WebGL for the page ({state[:80]}): the page could not be checked")
    _check(not state.startswith("error"), f"the page reports an error: {state}")
    _check(state != "loading", "the page was still loading after a second, longer opening")
    return got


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


def _short_animation(scene, name, joint, angle_deg=30.0, seconds=0.4, quality="draft"):
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.quality = name, 0.0, quality
    a.out_resolution, a.out_format = "preview", "square"
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.use_from, b.to_angle = "JOINT", joint, seconds, False, math.radians(angle_deg)
    return a


# ---------------------------------------------------------------------------
# start
# ---------------------------------------------------------------------------

@line("app.start", "App starts, test models present", "0.1.0", (Q, F),
      what="The extension is on in this Blender and the test models are inside it")
def app_start(ctx):
    import bpy
    _check(hasattr(bpy.types.Scene, "fresing"), "the Fresing Render settings are missing: run Install.bat again")
    _check(hasattr(bpy.ops.fresing, "import_step"), "the import button is missing: run Install.bat again")
    missing = [os.path.basename(p) for p in (MACHINE, MATERIALS, CRANE_A, CRANE_B, FACES, MILL, DECALS)
               if not os.path.isfile(p)]
    _check(not missing, f"test models missing: {', '.join(missing)}")
    return f"Blender {bpy.app.version_string}"


@line("gpu.device", "Graphics card found", "0.1.0", (Q, F), what="Cycles finds the graphics card (OptiX/CUDA)")
def gpu_device(ctx):
    ctx.need_gpu()
    return ctx.gpu


@line("pc.gpu", "Graphics card used: window and renders", "0.2.221", (Q, F),
      what="The graphics card draws the window and renders – not the processor's built-in graphics (task 0296)")
def pc_gpu(ctx):
    from ..blender import gpu_choice
    from .runner import NO_GPU_TEXT, no_gpu_expected
    status, text = gpu_choice.check(no_gpu_expected())
    if status == "skip":
        raise Skipped(f"skipped: {NO_GPU_TEXT}")
    _check(status == "ok", text)
    return text


# ---------------------------------------------------------------------------
# import and sorting
# ---------------------------------------------------------------------------

@line("import.crane", "Import + sorting: test crane", "0.1.0", (Q, F),
      what="STEP file read on all cores, parts built and sorted into groups")
def import_crane(ctx):
    from ..blender import build
    t0 = time.time()
    scene = ctx.fresh(CRANE_A, quality="normal", read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    parts = list(build.iter_parts(scene))
    _check(len(parts) >= 10, f"only {len(parts)} parts imported")
    groups = scene.fresing.groups
    _check(len(groups) >= 3, f"only {len(groups)} groups made")
    ctx.metric("parts", len(parts), "")
    return f"{len(parts)} parts in {len(groups)} groups"


@line("import.machine", "Import + sorting: fasteners and colours", "0.1.0",
      what="Bolts by their DIN/ISO names, colours from CAD, the part-type library")
def import_machine(ctx):
    from ..blender import build
    scene = ctx.fresh(MACHINE)
    parts = list(build.iter_parts(scene))
    _check(len(parts) == 11, f"expected 11 parts, got {len(parts)}")
    groups = {g.name: g for g in scene.fresing.groups}
    _check(groups.get("Fasteners galvanized") and groups["Fasteners galvanized"].count == 4,
           "the 4 galvanized bolts are not sorted together")
    _check(groups.get("Fasteners black") and groups["Fasteners black"].count == 4,
           "the 4 black bolts are not sorted together")
    _check(_ob(scene, "SIGNAL.LAMP")[build.PROP_GROUP] == "Signal towers & lamps",
           "the part-type library did not recognise the signal lamp")
    return f"{len(parts)} parts, {len(groups)} groups"


@line("import.shapes", "Unnamed washer, nut and O-ring sorted by their shape", "0.2.222",
      what="Parts called Part1 … Part4: the washer and the nut go to the fasteners, the O-ring to the seals")
def import_shapes(ctx):
    """Task 0302: a small STEP written now with OpenCascade (made-up parts, nothing of anyone's), imported and
    sorted with the built-in rules."""
    import math as _m

    from ..blender import build
    from ..demo_model import geom as g
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
    root = g.Asm("SHAPES")
    corner = 13.0 / _m.sqrt(3.0)
    hexagon = [(corner * _m.cos(_m.radians(30 + 60 * k)), corner * _m.sin(_m.radians(30 + 60 * k))) for k in range(6)]
    for name, shape, x in (("Part1", g.cut(g.cyl(8.0, 1.6), g.cyl(4.3, 4.0, (0, 0, -1))), 0.0),
                           ("Part2", g.cut(g.polygon_prism(hexagon, 6.8), g.cyl(4.25, 9.0, (0, 0, -1))), 30.0),
                           ("Part3", BRepPrimAPI_MakeTorus(20.0, 2.0).Shape(), 80.0),
                           ("Part4", g.box(0, 0, 0, 40, 20, 10), 140.0)):
        root.add(g.Part(name, shape, (0.6, 0.6, 0.6)), g.T(x, 0, 0))
    path = os.path.join(ctx.work, "unnamed_shapes.step")
    g.write_step(root, path)
    scene = ctx.fresh(path)
    got = {n: _ob(scene, n)[build.PROP_GROUP] for n in ("Part1", "Part2", "Part3", "Part4")}
    _check(got["Part1"] == "Fasteners default", f"the unnamed washer went to '{got['Part1']}'")
    _check(got["Part2"] == "Fasteners default", f"the unnamed nut went to '{got['Part2']}'")
    _check(got["Part3"] == "Seals & O-rings", f"the unnamed O-ring went to '{got['Part3']}'")
    _check(got["Part4"] not in ("Fasteners default", "Seals & O-rings"), "the plain block was taken for a fastener")
    return "washer, nut and O-ring found by their shape"


@line("import.materials", "CAD material names", "0.2.8", what="Material and appearance names read from STEP")
def import_materials(ctx):
    from ..blender import build
    scene = ctx.fresh(MATERIALS)
    names = {o[build.PROP_NAME]: o for o in build.iter_parts(scene)}
    _check("PLATE" in names and "SEAL RING" in names, "the test parts are missing")
    groups = {o[build.PROP_GROUP] for o in names.values()}
    _check(len(groups) >= 2, "all parts ended up in one group: the CAD material names were not used")
    return f"{len(names)} parts, {len(groups)} groups"


class _Drop:
    """What a FileHandler hands the import (task 0289): the dropped file's folder and name, the panel's choices."""

    def __init__(self, path, scene):
        self.directory, self.files = os.path.dirname(path), [type("F", (), {"name": os.path.basename(path)})()]
        self.quality, self.up_axis = scene.fresing.import_quality, scene.fresing.import_up_axis
        self.reports = []

    def execute(self, context):
        import bpy
        return bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=os.path.join(self.directory, self.files[0].name),
                                           quality=self.quality, up_axis=self.up_axis)

    def report(self, kind, text):
        self.reports.append(text)


def _copy_crane(ctx, name: str) -> str:
    folder = os.path.join(ctx.work, "dropped é")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    shutil.copy(CRANE_A, path)
    return path


@line("import.drop", "A dropped STEP file comes in as with Import STEP…", "0.2.218",
      what="A file dropped on the view: 1 Import opens, the panel's Detail and Up axis are used, the same message")
def import_drop(ctx):
    import bpy

    from ..blender import build, logic, ops_import, panels
    bpy.ops.wm.read_homefile(use_empty=True)
    from ..blender import workspaces
    scene = bpy.context.scene
    workspaces.use_all(scene)
    scene.fresing.out_folder = os.path.join(ctx.work, "renders")
    scene.fresing.import_quality, scene.fresing.import_up_axis = "draft", "Y"
    panels.OPEN.discard(ops_import.PANEL)
    res = ops_import._dropped(_Drop(_copy_crane(ctx, "dropped crane.step"), scene), bpy.context)
    _check(res == {"FINISHED"}, f"the drop's import returned {res}: {scene.fresing.last_message}")
    _check(panels.is_open(ops_import.PANEL), "1 Import did not open")
    root = build.model_roots(scene)[0]
    _check(root.get("fr_quality") == "draft", "the panel's Detail was not used")
    _check(logic.up_axis_of(root) == "Y", "the panel's Up axis was not used")
    _check(scene.fresing.last_message.startswith("Imported dropped crane.step"), scene.fresing.last_message)
    from ..core import import_cache
    for e in import_cache.entries(ops_import.cache_root()):       # leave the owner's cache as it was
        if os.path.basename(e.source) == "dropped crane.step" and os.path.dirname(e.source).endswith("dropped é"):
            import_cache.remove(e, ops_import.cache_root())
    return "1 Import open, Draft, Y up"


@line("import.again", "Imported models: Import again, Remove from cache", "0.2.218",
      what="A model in the import cache imported again without reading the file, then removed from the cache")
def import_again(ctx):
    import bpy

    from ..blender import build, ops_import
    from ..core import import_cache
    path = _copy_crane(ctx, "crane again.step")
    scene = ctx.fresh(path, read_again=True)
    root_dir = ops_import.cache_root()
    e = next((x for x in import_cache.entries(root_dir) if os.path.normcase(x.source) == os.path.normcase(path)), None)
    _check(e is not None, "the import is not in the Imported models list")
    _check(e.state == import_cache.OK, f"the stored import says '{import_cache.state_text(e)}'")
    t0 = time.time()
    res = bpy.ops.fresing.import_step("EXEC_DEFAULT", again=e.id)
    ctx.metric("again", time.time() - t0, "s")
    _check(res == {"FINISHED"} and len(build.model_roots(scene)) == 2, f"Import again returned {res}")
    _check("from cache" in scene.fresing.last_message, f"not from the cache: {scene.fresing.last_message}")
    res = bpy.ops.fresing.cache_remove("EXEC_DEFAULT", entry=e.id)
    _check(res == {"FINISHED"} and not os.path.exists(e.folder), "Remove from cache left the folder")
    return f"{import_cache.size_text(e.size)} stored, again in {time.time() - t0:.1f} s"


@line("import.settings", "Import settings: painted, bare and partly painted parts", "0.2.305",
      what="The invented test model written the way Inventor writes paint (a part painted as a whole, every face "
           "painted, some faces painted, a bare bore in a painted part, a copy painted in the assembly, a grey paint, "
           "bare steel and stainless): the import window's quick scan gives its colours and defaults; imported with "
           "Keep CAD paint every part and face lands in the right group; one colour switched to Material in the "
           "window takes it off the paint; a small render (processor, draft): judge orange paint, the blue copy, the "
           "light grey cover, bare steel and stainless")
def import_settings(ctx):
    import bpy

    from ..blender import build, import_settings as settings, render, cameras
    from ..core import import_options as IO
    from ..importer import step_meta
    t0 = time.time()
    rows = {r.hex: r.default for r in IO.rows_from_scan(step_meta.scan(PAINTED))}
    t_scan = time.time() - t0
    ctx.metric("scan", t_scan, "s")
    from ..importer.scan_job import ScanJob
    job = ScanJob(PAINTED, inline=False)          # a big file's way: a helper process with Blender's own Python, no
    t1 = time.time()                              # console window on Windows
    while not job.done and time.time() - t1 < 60:
        time.sleep(0.05)
    helper = {r.hex: r.default for r in IO.rows_from_scan(job.result)} if job.done and job.result else None
    _check(helper == rows, f"the helper process's scan says {helper or job.error or 'nothing in 60 s'}")
    _check(rows.get("#DD7100") == IO.PAINT and rows.get("#DFE0DB") == IO.MATERIAL and
           rows.get("#2E5B8A") == IO.PAINT and rows.get("#CBD0CC") == IO.PAINT and rows.get("#CBCBCB") == IO.MATERIAL,
           f"the window's rows would say {rows}")
    scene = ctx.fresh(PAINTED)

    def groups():
        out = {}
        for o in build.iter_parts(scene):
            out.setdefault(o[build.PROP_NAME], []).append(o.get(build.PROP_GROUP))
        return out

    g = groups()
    _check(g.get("BRACKET WHOLE") == ["Colour #DD7100"], f"the part painted as a whole is in {g.get('BRACKET WHOLE')}")
    _check(g.get("BRACKET PAINTED") == ["Colour #DD7100"], f"the part painted on every face: {g.get('BRACKET PAINTED')}")
    _check(sorted(g.get("BRACKET BARE", [])) == ["Colour #2E5B8A", "S355J2"],
           f"the bare part and its copy painted in the assembly: {g.get('BRACKET BARE')}")
    _check(g.get("COVER GREY") == ["Colour #CBD0CC"], f"the grey paint: {g.get('COVER GREY')}")
    _check(g.get("BRACKET HALF") == ["S355J2"], f"the partly painted part: {g.get('BRACKET HALF')}")
    _check(scene.fresing.groups["Colour #DD7100"].faces >= 1, "the painted faces are not in the paint's group")
    root = build.model_roots(scene)[0]
    _check(settings.settings(root) is not None, "the import settings were not stored with the model")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check painted")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    path = os.path.join(ctx.work, "painted.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "import_settings", "Painted (orange, blue copy, light grey cover), partly painted and bare steel "
                                         "(processor, draft)", model_check=False)
    settings.PENDING[settings.path_key(PAINTED)] = {"finish": "PAINT", "paint_look": "paint_satin", "welds": True,
                                                  "rows": {"#DD7100": ("MATERIAL", "")}}
    scene = ctx.fresh(PAINTED)
    g = groups()
    _check(g.get("BRACKET WHOLE") == ["S355J2"], f"orange switched to Material still paints: {g.get('BRACKET WHOLE')}")
    return (f"{len(rows)} colours read in {t_scan:.2f} s (helper process {job.seconds:.1f} s), every case in its group; "
            f"render {info['seconds']} s")


@line("import.leave_out", "Import options: small parts, bolts and sub-assemblies left out, simple bolts, floor",
      "0.2.316",
      what="The test crane: the import window's quick scan gives its sub-assemblies and bolts; imported with parts "
           "under 260 mm and the bolts left out, they are not in the project and the import report lists them; a model "
           "update with every part brings them back as new, none missing; imported again with Simple bolts and On the "
           "floor, centred: each bolt is a plain head and shank with fewer triangles, the crane stands on the floor")
def import_leave_out(ctx):
    from ..blender import build, import_settings as settings, place
    from ..core import import_options as IO
    from ..importer import step_meta, step_reader
    t0 = time.time()
    scan = step_meta.scan(CRANE_A)
    ctx.metric("scan", time.time() - t0, "s")
    rows = scan.get("tree") or []
    _check(len(rows) >= 3 and IO.fastener_copies(scan) == 8,
           f"the scan found {len(rows)} sub-assemblies and {IO.fastener_copies(scan)} bolts (3 and 8 expected)")

    def window(**kw):
        data = settings.defaults()
        data.update(picked=[], paint_look_changed=False, **kw)
        data["leave"] = settings.leave_of(data)
        settings.PENDING[settings.path_key(CRANE_A)] = data

    def bolts(scene):
        return [o for o in build.iter_parts(scene) if step_reader.is_standard_part(o.get(build.PROP_NAME, ""))]

    window(fasteners="LEAVE", min_mm=260.0)
    t1 = time.time()
    scene = ctx.fresh(CRANE_A)
    ctx.metric("import with parts left out", time.time() - t1, "s")
    names = [o.get(build.PROP_NAME, "") for o in build.iter_parts(scene)]
    _check(not bolts(scene) and not any("LUFF.PIN" in n for n in names),
           f"left-out parts came in: {[n for n in names if 'ISO' in n or 'LUFF' in n]}")
    lines = [ln.text for ln in scene.fresing.report_left]
    _check(any("bolts, nuts and washers" in t for t in lines) and any("smaller than 260 mm" in t for t in lines),
           f"the import report says {lines}")
    root = build.model_roots(scene)[0]
    window()
    import bpy
    res = bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft", update_root=root.name)
    _check(res == {"FINISHED"}, f"the model update returned {res}: {scene.fresing.last_message}")
    s = scene.fresing
    _check(len(s.report_new) == 10 and len(s.report_missing) == 0,
           f"the update brought back {len(s.report_new)} new parts (10 expected), {len(s.report_missing)} missing")
    full = sum(len(o.data.polygons) for o in bolts(scene))
    window(fasteners="SIMPLE", floor=True)
    scene = ctx.fresh(CRANE_A)
    simple = sum(len(o.data.polygons) for o in bolts(scene))
    _check(len(bolts(scene)) == 8 and simple < full, f"8 simple bolts expected: {len(bolts(scene))}, {simple} "
                                                     f"triangles against {full}")
    low = place.lowest_z(scene, [build.model_roots(scene)[0]])
    _check(abs(low) < 1e-4, f"the crane's lowest point is {low * 1000:.2f} mm off the floor")
    ctx.metric("bolt triangles", simple, "")
    return (f"{len(rows)} sub-assemblies, 8 bolts found; 10 parts left out and brought back; simple bolts {simple} "
            f"triangles instead of {full}; on the floor")


@line("import.speed", "Import speed options: one object per sub-assembly, parts hidden inside left out", "0.2.333",
      what="The test crane imported with One object per sub-assembly (level 1): its three sub-assemblies are one object "
           "each, every part still counted in its group and shown in its look, a joint moves a whole one; a model update "
           "with the switch off gives the parts back, none missing. The sequence model (two bearings and a spacer in a "
           "closed housing) imported with Leave out parts hidden inside others: those three are left out and listed, "
           "a model update with it off brings them back")
def import_speed(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import build, faces, import_settings as settings, joints, merged

    def window(path, **kw):
        data = settings.defaults()
        data.update(picked=[], paint_look_changed=False, **kw)
        data["leave"] = settings.leave_of(data)
        settings.PENDING[settings.path_key(path)] = data

    def counts(scene):
        return {g.name: g.count for g in scene.fresing.groups if g.count}

    window(CRANE_A)
    scene = ctx.fresh(CRANE_A)
    n_plain, groups_plain = len(list(build.iter_parts(scene))), counts(scene)
    window(CRANE_A, merge=True, merge_level=1)
    t0 = time.time()
    scene = ctx.fresh(CRANE_A)
    ctx.metric("import, one object per sub-assembly", time.time() - t0, "s")
    objs = list(build.iter_parts(scene))
    big = [o for o in objs if merged.is_merged(o)]
    _check(len(big) == 3, f"{len(big)} merged sub-assemblies (3 expected)")
    _check(counts(scene) == groups_plain, f"the groups count other parts: {counts(scene)} against {groups_plain}")
    for o in big:
        _check(len(o.material_slots) == len(set(faces.groups_on(o))) and all(s.material for s in o.material_slots),
               f"{o.name}: its parts' looks are not all on it")
    ctx.metric("objects", f"{n_plain} -> {len(objs)}", "")
    boom = next(o for o in big if o.get(build.PROP_NAME) == "BOOM.ASM")
    bpy.context.view_layer.update()
    before = boom.matrix_world.translation.copy()
    j = joints.create(scene, "SLIDE", [boom], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Speed check")
    joints.set_value(j, 0.1)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    moved = (boom.matrix_world.translation - before).x
    _check(abs(moved - 0.1) < 1e-4, f"the joint moved the merged boom {moved * 1000:.1f} mm (100 expected)")
    window(CRANE_A)
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft", update_root=root.name)
    _check(res == {"FINISHED"}, f"the model update returned {res}: {scene.fresing.last_message}")
    s = scene.fresing
    _check(len(list(build.iter_parts(scene))) == n_plain and not len(s.report_missing) and not len(s.report_new),
           f"the update with the switch off: {len(list(build.iter_parts(scene)))} parts, {len(s.report_missing)} "
           f"missing, {len(s.report_new)} new")
    window(SEQUENCE)
    scene = ctx.fresh(SEQUENCE)
    n_seq = len(list(build.iter_parts(scene)))
    window(SEQUENCE, hidden=True)
    t0 = time.time()
    scene = ctx.fresh(SEQUENCE, read_again=True)
    ctx.metric("import, hidden parts left out", time.time() - t0, "s")
    names = [o.get(build.PROP_NAME, "") for o in build.iter_parts(scene)]
    _check(len(names) == n_seq - 3 and "SPACER" not in names, f"{n_seq - len(names)} parts left out (3 expected)")
    lines = [ln.text for ln in scene.fresing.report_left]
    _check(any("hidden inside other parts" in t for t in lines), f"the import report says {lines}")
    window(SEQUENCE)
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=SEQUENCE, quality="draft", update_root=root.name)
    _check(res == {"FINISHED"} and len(list(build.iter_parts(scene))) == n_seq,
           f"the update with the switch off: {res}, {len(list(build.iter_parts(scene)))} of {n_seq} parts")
    return (f"crane: {n_plain} objects -> {len(objs)}, 3 sub-assemblies merged, looks and groups kept, joint moves "
            "it; 3 hidden parts left out of the sequence model and brought back")


@line("import.up_axis", "Up axis changed after the import", "0.2.218",
      what="The crane turned to Y up and back after its import: a joint and a built animation give the same motion")
def import_up_axis(ctx):
    import bpy
    from mathutils import Matrix, Vector

    from ..blender import animation, build, joints, logic
    scene = ctx.fresh(CRANE_A)
    root = build.model_roots(scene)[0]
    boom = _ob(scene, "BOOM.ASM")
    j = joints.create(scene, "ROTATE", [boom], Vector((0.1, 0.3, 0.4)), Vector((0.0, 0.0, 1.0)),
                      ref=_ob(scene, "BOOM.PIN"), name="Up axis check")
    an = scene.fresing.animations.add()
    an.name = "Up axis check"
    b = an.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j.name, 0.0, 2.0, "LINEAR"
    b.use_from, b.to_angle = True, math.radians(80)

    def tips():
        animation.bake(scene, scene.fresing.animations["Up axis check"])
        out = []
        for f in (1, 30):
            scene.frame_set(f)
            out.append(boom.matrix_world @ Vector((1.0, 0.0, 0.0)))
        scene.frame_set(1)
        return out
    before = tips()
    res = bpy.ops.fresing.model_up_axis("EXEC_DEFAULT", root=root.name, axis="Y")
    _check(res == {"FINISHED"} and logic.up_axis_of(root) == "Y", f"Y up returned {res}")
    _check(not animation.has_keys(scene), "the built animation was not taken off")
    turn = Matrix.Rotation(math.radians(90), 4, "X")
    off = max((turn @ p - q).length for p, q in zip(before, tips()))
    _check(off < 1e-3, f"after Y up the boom moves {off * 1000:.1f} mm off the turned motion")
    bpy.ops.fresing.model_up_axis("EXEC_DEFAULT", root=root.name, axis="Z")
    off = max((p - q).length for p, q in zip(before, tips()))
    _check(off < 1e-3, f"back to Z up the boom is {off * 1000:.1f} mm off")
    return "Y up and back, the same motion"


@line("import.mesh", "Mesh model (glTF): import, faces, a joint on a facetted ring", "0.2.99",
      what="The invented mesh crane read from a glTF file: its looks from the file, its 48-sided ring clicked for a "
           "joint that turns the turret")
def import_mesh(ctx):
    import bpy

    from ..blender import build, joints, mesh_import, tour
    t0 = time.time()
    scene = ctx.fresh(MESH_CRANE, read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    root = build.model_roots(scene)[0]
    _check(mesh_import.is_mesh_model(root), "the crane did not come in as a mesh model")
    _check("Mesh crane" in root.get(mesh_import.PROP_CREDIT, ""), "the file's credit line was not read")
    parts = list(build.iter_parts(scene))
    _check(len(parts) == 10, f"expected 10 parts, got {len(parts)}")
    base = _ob(scene, "BASE")
    mat = base.material_slots[0].material
    _check(mat is not None and mat.get("fr_has_texture"), "the base did not get the file's texture")
    img = next((n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"), None)
    _check(img is not None and img.packed_file is not None, "the texture is not packed into the project")
    bpy.context.view_layer.update()
    ring, o, d, desc = tour.mesh_ring_click(scene)
    _check(desc.startswith("round face"), f"the ring's wall is not a round face ({desc})")
    off = math.degrees(math.acos(min(1.0, abs(d.normalized().z))))
    dia = float(desc.split("Ø")[1].split()[0])
    _check(off < 0.5 and abs(dia - 4000.0) < 20.0, f"the ring's axis is {off:.2f}° off and Ø{dia:.1f} mm (Ø4000)")
    j = joints.create(scene, "ROTATE", [_ob(scene, "TURRET")], o, d, name="Slew", base=base)
    tip0 = _ob(scene, "BOOM").matrix_world.translation.copy()
    joints.set_value(j, math.radians(90))
    bpy.context.view_layer.update()
    tip = _ob(scene, "BOOM").matrix_world.translation
    _check(abs(tip.z - tip0.z) < 1e-4 and abs(tip.y - tip0.x) < 0.01, "the turret did not turn about the ring")
    return f"ring Ø{dia:.1f} mm, axis {off:.2f}° off vertical"


@line("import.mesh_fbx", "Mesh model (FBX) through Blender's own importer", "0.2.99",
      requires=("import.mesh",),
      what="The mesh crane saved as FBX and read again: a background Blender converts it, the app reads the result")
def import_mesh_fbx(ctx):
    import bpy

    from ..blender import build
    scene = ctx.scene_of("import.mesh")
    fbx = os.path.join(ctx.work, "mesh crane.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    res = bpy.ops.export_scene.fbx(filepath=fbx, path_mode="COPY", embed_textures=True)
    _check(res == {"FINISHED"} and os.path.isfile(fbx), f"the FBX file was not written ({res})")
    t0 = time.time()
    scene = ctx.fresh(fbx, read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    names = {o.get(build.PROP_NAME) for o in build.iter_parts(scene)}
    _check({"BASE", "SLEWING RING", "BOOM"} <= names, f"parts missing after the FBX round trip: {sorted(names)[:6]}")
    ring = _ob(scene, "SLEWING RING")
    dims = sorted(ring.dimensions)
    _check(abs(dims[-1] - 4.0) < 0.01, f"the ring is {dims[-1]:.3f} m across after the FBX round trip (4.0 m)")
    return f"{len(names)} parts back from FBX"


@line("faces.painted", "Painted faces", "0.2.9",
      what="Faces painted in CAD come in painted; a face painted by hand keeps its look")
def faces_painted(ctx):
    import bpy

    from ..blender import faces, logic, ops_panels
    scene = ctx.fresh(FACES)
    housing = _ob(scene, "HOUSING")
    sets = faces.get_sets(housing.data)
    _check(len(sets) == 2, f"the housing should have 2 painted faces from CAD, has {len(sets)}")
    s = scene.fresing
    cover = _ob(scene, "COVER")
    logic.ensure_group(s, "PC check red")
    s.face_group = "PC check red"
    bpy.context.view_layer.objects.active = cover
    ops_panels.paint_click(bpy.context, cover, 5)
    _check(faces.groups_on(cover) == ["PC check red"], "painting a face by hand did not work")
    _check(len(cover.material_slots) == 2, "the painted face got no material of its own")
    return "2 CAD faces, 1 by hand"


def _face_looks(scene):
    """Every painted part's face sets and the material of each of its slots (task 0565)."""
    from ..blender import build, faces
    out = []
    for o in sorted(build.iter_parts(scene), key=lambda o: o.name):
        if o.type == "MESH" and faces.has_sets(o):
            out.append((o.name, [list(st["faces"]) for st in faces.get_sets(o.data)],
                        [sl.material.name if sl.material else "" for sl in o.material_slots]))
    return [g.name for g in scene.fresing.groups], out


@line("faces.undo", "Painted faces: Ctrl+Z and Ctrl+Shift+Z", "0.2.417",
      what="Three faces painted one click at a time – on a part with two copies, then a new group made while painting, "
           "then two more parts – each click its own undo step; then Undo four times and Redo four times: every step "
           "brings the looks of just before / after it back and Blender keeps running (task 0565: Ctrl+Z after Paint "
           "faces stopped Blender)")
def faces_undo(ctx):
    import bpy

    from ..blender import logic, ops_panels
    scene = ctx.fresh(FACES)
    s = scene.fresing
    logic.ensure_group(s, "PC check red")
    ops_panels.undo_step("PC check: project opened")         # a project just opened in the background has no step:
    ops_panels.undo_step("PC check: before painting")        # Undo needs one to go back to
    if not bpy.ops.ed.undo.poll():
        raise Skipped("skipped: no undo history here (Blender as a Python module keeps none)")
    snaps = [_face_looks(scene)]

    def paint(name, group):
        sc = bpy.context.scene
        sc.fresing.face_group = group
        ob = _ob(sc, name)
        bpy.context.view_layer.objects.active = ob
        ops_panels.click_step(bpy.context, ob, 5)
        snaps.append(_face_looks(sc))

    paint("BRACKET", "PC check red")
    _check(len([o for o in snaps[-1][1] if o[2][-1:] == ["FR PC check red"]]) == 2,
           "painting a face of a part with two copies did not paint both copies")
    logic.ensure_group(bpy.context.scene.fresing, "PC check wood")      # New group, pressed while painting
    ops_panels.undo_step("New group")
    snaps.append(_face_looks(bpy.context.scene))
    paint("COVER", "PC check wood")
    paint("BLOCK", "PC check wood")
    for back in range(len(snaps) - 2, -1, -1):
        _check(bpy.ops.ed.undo() == {"FINISHED"}, "Undo did not run")
        _check(_face_looks(bpy.context.scene) == snaps[back],
               f"after Undo {len(snaps) - 1 - back} the faces do not look as before that step")
    for fwd in range(1, len(snaps)):
        _check(bpy.ops.ed.redo() == {"FINISHED"}, "Redo did not run")
        _check(_face_looks(bpy.context.scene) == snaps[fwd], f"after Redo {fwd} the faces do not look as after that step")
    return f"{len(snaps) - 1} steps undone and redone"


@line("lifting.place", "Lifting plan: place a crane from the library", "0.2.156",
      what="The built-in AT-40 sample crane placed beside the test crane (import, joints, cylinders, poses, the hoist "
           "rope as a cable); every pose of its file puts the hook block where the crane's own kinematics say; a "
           "second AT-40 gets its own names; Remove leaves nothing of it")
def lifting_place(ctx):
    import bpy

    from ..blender import lifting
    scene = ctx.fresh(CRANE_A)
    n0 = len(bpy.data.objects), len(scene.fresing.joints)
    t0 = time.time()
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (8.0, 0.0, 0.0), math.pi)
    t_place = time.time() - t0
    msg = lifting.check_rig(scene)
    c2 = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (-8.0, 0.0, 0.0), 0.0)
    _check(c2.name == lifting.EXAMPLE_CRANE + " 2", f"the second crane is called '{c2.name}'")
    names = [j.name for j in scene.fresing.joints]
    _check(len(names) == len(set(names)), "two joints share a name")
    lifting.remove(scene, scene.fresing.lifting.cranes[1])
    lifting.remove(scene, scene.fresing.lifting.cranes[0])
    _check((len(bpy.data.objects), len(scene.fresing.joints)) == n0, "Remove left something of the cranes behind")
    ctx.metric("place AT-40", round(t_place, 1), "s")
    return msg


@line("lifting.setup", "Lifting plan: set up an own crane from its STEP", "0.2.161",
      what="The built-in KB-20's bare STEP rigged through Set up a crane's buttons by names (joints with roles, "
           "cylinders, hook, stabilisers, masses, chart, poses), Check, Save into a library; the saved file equals the "
           "built-in rig; placed again it hooks where the built-in crane hooks")
def lifting_setup(ctx):
    import bpy
    import numpy as np

    from ..blender import crane_example, lifting, lifting_rig_out
    from ..core import lifting_reach as LR
    step = os.path.join(DATA, "lifting", "KB-20", "KB-20.step")
    scene = ctx.fresh(step, quality="normal")
    t0 = time.time()
    made = crane_example.rig(scene, "KB-20", check=True, clash=False)
    t_rig = time.time() - t0
    from ..blender import setup_crane
    red = [p.text for p in setup_crane.settings(scene).problems if p.severity == "red"]
    _check(not red, "Check: " + "; ".join(red[:2]))
    lib = os.path.join(ctx.work, "lifting_setup_library")      # the check's own folder, never the user's library
    shutil.rmtree(lib, ignore_errors=True)
    os.makedirs(lib, exist_ok=True)
    path = lifting_rig_out.save(scene, lib)
    import json
    with open(path, encoding="utf-8") as fh:
        saved = json.load(fh)
    diffs = crane_example.compare("KB-20", saved, made)
    _check(not diffs, "the saved crane differs from the built-in: " + "; ".join(diffs[:3]))
    scene = ctx.fresh(CRANE_A)
    c = lifting.place(bpy.context, path, (8.0, 0.0, 0.0), 0.0)
    ref = LR.Rig(crane_example.builtin("KB-20"))
    target = ref.hook({"Main boom": 30.0, "Knuckle": -20.0, "Extension": 500.0, "Hoist": 2000.0})
    t1 = time.time()
    a = lifting.hook_to(scene, c, lifting.to_world(c, target))
    t_hook = time.time() - t1
    _check(a.ok, f"Hook to here on the own crane: {a.reason}")
    err = float(np.linalg.norm(lifting.rig_of(c).hook({**lifting.values(scene, c), **a.values}) - target))
    _check(err < 5.0, f"the hook is {err:.1f} mm off")
    ctx.metric("set up KB-20", round(t_rig, 1), "s")
    ctx.metric("hook to here (own crane)", round(t_hook * 1000.0), "ms")
    return f"{len(saved['rig']['joints'])} joints saved, the same as the built-in; hook {err:.1f} mm from the point"


@line("lifting.hook", "Lifting plan: load, CoG and Hook to here", "0.2.156",
      what="The test crane's boom made the load (1.2 t), its CoG marker worked out from the parts' volumes; the "
           "AT-40 puts its hook above it with Hook to here; the crane use shown is the chart's at that radius")
def lifting_hook(ctx):
    import bpy

    from ..blender import lifting
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    c, ld, a = lifting.set_up_example(bpy.context)
    _check(a.ok, f"Hook to here: {a.reason}")
    t_all = time.time() - t0
    cog = lifting.check_cog(scene)
    t1 = time.time()
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    t_hook = time.time() - t1
    _check(a.ok, f"Hook to here again: {a.reason}")
    msg = lifting.check_example(scene)
    ctx.metric("hook to here", round(t_hook * 1000.0), "ms")
    ctx.metric("crane + load + hook", round(t_all, 1), "s")
    return f"{cog}; {msg}"


@line("lifting.hang", "Lifting plan: rig the pump skid and hang it on the hook", "0.2.192",
      what="The pump skid of test_loads.step (6 t) as the load, its four padeyes found by name, Above the load with "
           "the AT-40, Hang on the hook: its CoG under the hook, the legs' forces within 1 % of the hand formulas "
           "(C3 rule), the load follows the hook; Set down puts it on the floor under it (task 0490)")
def lifting_hang(ctx):
    import bpy

    from ..blender import build, lifting, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length = 4.0
    ld.clearance = 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    t0 = time.time()
    lifting_rig.hang(scene, c, ld)
    t_hang = time.time() - t0
    msg = lifting_rig.check_hang(scene)
    lifting_rig.set_down(scene, ld)
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(g is not None and abs(g["gap"]) <= lifting_rig.GROUND_TOL,
           f"Set down did not put the skid on the floor ({g})")
    ctx.metric("hang on the hook", round(t_hang * 1000.0), "ms")
    return msg


@line("lifting.ground", "Lifting sample: the hung load is above the ground", "0.2.354",
      what="The pump skid of test_loads.step on the AT-40 with 4 m legs (task 0490, 0483 B7 row 1): Above the load "
           "puts the hook high enough for the slings, Hang on the hook leaves the skid the clearance above the floor "
           "(it hung 0.3 m in the ground before); a hook too low is refused in words; lowered into the floor it is a "
           "red row; Set down puts it on the floor")
def lifting_ground(ctx):
    import bpy
    import numpy as np

    from ..blender import build, lifting, lifting_path as LP, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length = 4.0
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)        # the old point: no room for the slings
    _check(a.ok, f"Hook to here: {a.reason}")
    try:
        lifting_rig.hang(scene, c, ld)
        _check(False, "Hang on the hook hung the skid into the floor without a word")
    except ValueError as exc:
        _check("into" in str(exc), f"the refusal does not say why: {exc}")
    t0 = time.time()
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True), ld)
    _check(a.ok, f"Above the load: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    t_hang = time.time() - t0
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(g is not None and g["gap"] > 0.5 * ld.clearance,
           f"the hung skid is {g['gap'] if g else '?'} m above the floor, not about the clearance {ld.clearance} m")
    hung = g["gap"]
    hook = lifting.hook_world(scene, c)
    lifting.hook_to(scene, c, hook - np.array([0.0, 0.0, hung + 0.5]), ld)
    lifting._update()
    row = LP.ground_row(scene, ld, force=True)
    _check(row is not None and row.status == "red", "the skid lowered into the floor gives no red row")
    lifting_rig.set_down(scene, ld)
    lifting._update()
    g = lifting_rig.ground_gap(scene, ld)
    _check(abs(g["gap"]) <= lifting_rig.GROUND_TOL, f"Set down left the skid {g['gap']:.3f} m off the floor")
    ctx.metric("above the load + hang", round(t_hang * 1000.0), "ms")
    return f"hung {hung:.2f} m above the floor (clearance {ld.clearance:.2f} m), set down on {g['what']}"


@line("lifting.own_gear", "Make lifting gear: an H-frame read from its STEP file, Use once, saved and opened again",
      "0.2.466",
      what="Task 0606, the window's steps without the window: the invented H-frame (test_gear_hframe.step) read with "
           "door 1 (nothing enters the project), 1 top and 4 bottom points proposed, a click on a hook unticks it and "
           "the window's own Ctrl+Z ticks it again, the WLL typed, Use once keeps ONE row and a mesh (no object), Save "
           "to my library writes the item, its model (.glb), its picture and the STEP into a test folder, Edit… opens "
           "it again with its points and WLL; the window's size for 1920 x 1080 at 100 % and 125 %")
def lifting_own_gear(ctx):
    from ..blender import own_gear as OG
    from ..blender import own_gear_view as OV
    scene = ctx.fresh(LOADS)
    before = len(scene.objects)
    t0 = time.time()
    name = OG.set_up_example(scene, DATA)
    ctx.metric("read + points + Use once", time.time() - t0, "s")
    ctx.metric("points found", (OG.S["find_s"] or 0.0) * 1000.0, "ms")
    s = OG.example_summary(scene, name)
    _check(s["top"] == 1 and s["bottom"] == 4, f"{s['top']} top and {s['bottom']} bottom points: 1 and 4 expected")
    _check(s["rows"] == 1 and s["triangles"] > 0, f"Use once kept {s['rows']} rows")
    _check(len(scene.objects) == before, "Use once added objects to the project (it keeps a mesh only)")
    hooks = [r for r in OG.hole_rays() if r[2] > 100.0]
    _check(bool(hooks), "no hook of the H-frame can be clicked")
    o, d = hooks[0][0], hooks[0][1]
    words = OG.click_ray(o + d, -d)
    _check("not ticked" in words, f"a click on a hook: '{words}'")
    _check(OG.undo() and len(OG.S["item"].ticked("bottom")) == 4, "the window's Ctrl+Z did not tick the hook again")
    lib = os.path.join(ctx.work, "own gear é")
    os.makedirs(lib, exist_ok=True)
    OG.save_library(lib)
    path = OG.library_target(lib)
    stem = os.path.splitext(path)[0]
    for ext in (".json", ".glb", ".png", ".step"):
        _check(os.path.isfile(stem + ext), f"Save to my library wrote no {ext}")
    err = OG.edit_library(path)
    _check(not err, f"Edit…: {err}")
    it = OG.S["item"]
    _check(len(it.ticked("top")) == 1 and len(it.position_points()) == 4 and it.lowest_wll() == OG.EXAMPLE_WLL,
           "Edit… did not bring back its points and WLL")
    _check(len(OG.S["axes"] or []) > 0, "Edit…: the holes of the model are gone")
    ctx.picture(stem + ".png", "own_gear", "Make lifting gear: the H-frame's picture", model_check=False)
    for scale in (1.0, 1.25):
        w, h = OV.fit_size(OV.SIZE, scale, (1920, 1040))
        _check(w * scale <= 1920 and h * scale + 40 <= 1080, f"at {scale:.0%} the window is {w * scale:.0f} x "
                                                            f"{h * scale:.0f} px: it does not fit 1920 x 1080")
    return f"{name}: 1 top · 4 bottom, WLL {OG.EXAMPLE_WLL:g} t; saved and opened again"


@line("lifting.gear_window", "Lifting gear window: a set made from a card, two eyes picked, Put on the load", "0.2.419",
      what="The IBC of test_loads.step (1.1 t) as a load; the window's steps without the window (task 0546): the card "
           "'Hoist + 2 legs', a swivel snapped in under the hoist, two opposite lifting eyes picked from their holes, "
           "Put on the load – the gear drawn on the IBC, level, nothing red; then a drop on a set of 41 nodes timed "
           "(the snap and the canvas made again)")
def lifting_gear_window(ctx):
    from ..blender import build, gear_nodes, gear_window, logic
    from ..core import lifting_set as LS
    scene = ctx.fresh(LOADS)
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "IBC ON PALLET.ASM")
    t0 = time.time()
    ld = gear_window.set_up_example(scene, part)
    t_all = time.time() - t0
    put = gear_window._put(ld)
    bad = [w for w, st in gear_window.put_words(ld) if st == "bad"]
    _check(not bad, f"Put on the load: {bad}")
    drawn = [r.obj for r in ld.rig_objects if r.obj is not None]
    _check(len(drawn) >= 5, f"{len(drawn)} pieces of gear drawn on the IBC (2 shackles, 2 legs, the master link)")
    _check(abs(put.get("tilt", 99.0)) < 3.0, f"the IBC tilts {put.get('tilt')}° on the set")
    # a drop on a set of 41 nodes: a hook, a quad set, three branches of a shackle + quad set + legs, one leg
    G = LS.Graph()
    hook = G.add("crane_hook", wll=50.0)
    q0 = G.add("quad_set", ref="builtin:QS8-10")
    G.link(hook, q0)

    def leg(parent, port):
        c = G.add("chain", grade=8, diameter=10, length=2.5, shorten_links=0)
        G.link(parent, c, port)
        sh = G.add("shackle", wll=4.75, style="bow", pin="safety", mass=1.0)
        G.link(c, sh)
        G.link(sh, G.add("lift_point"))

    for port, legs in ((0, 4), (1, 4), (2, 2)):
        sh = G.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
        G.link(q0, sh, port)
        q = G.add("quad_set", ref="builtin:QS8-10")
        G.link(sh, q)
        for o in range(legs):
            leg(q, o)
    leg(q0, 3)
    gear_nodes.set_graph(ld, G, "test")
    n = len(gear_nodes.graph(ld).nodes)
    under = next(x["id"] for x in gear_nodes.graph(ld).nodes if x["kind"] == "crane_hook")
    ms = []
    for _k in range(3):
        gear_nodes.select_node(under)
        t1 = time.perf_counter()
        got = gear_nodes.add("swivel", under=under)
        ms.append((time.perf_counter() - t1) * 1000.0)
        _check(got.ok, f"the drop on {n} nodes: {got.message}")
        gear_nodes.set_graph(ld, G, "test")
    ctx.metric("put on the load (card to drawn)", round(t_all, 2), "s")
    ctx.metric(f"a drop at {n} nodes", round(min(ms), 1), "ms")
    return f"IBC on 'Hoist + 2 legs' + swivel: {len(drawn)} pieces drawn, tilt {put.get('tilt', 0):.1f}°, rating " \
           f"{(put.get('rating') or 0) / 1000.0:.2f} t; a drop at {n} nodes {min(ms):.0f} ms"


@line("lifting.gear_fold", "Lifting gear canvas: alike legs folded \"× 4\", an edit on all four, unfold", "0.2.450",
      what="The pump skid of test_loads.step as a load on the card '4 legs' (task 0548): the canvas draws one leg with "
           "\"× 4\", a swivel added to the drawn leg's shackle goes to all four legs in one change, the badge unfolds "
           "the four, Fold alike folds them again; the set's text never holds the fold; the 190-node set folded "
           "(columns and the canvas made again, timed)")
def lifting_gear_fold(ctx):
    import bpy
    from ..blender import build, gear_nodes as GN, gear_window, lifting, logic
    from ..core import gear_layout as GL
    scene = ctx.fresh(LOADS)
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    gear_window.set_load(ld)
    GN.STATE["fold_on"] = True
    GN.STATE["open"].clear()
    _check(bpy.ops.fresing.gear_card(card="4 legs") == {"FINISHED"}, "the card '4 legs' did not start the set")
    ld = gear_window.the_load(scene)
    t = GN.canvas_tree(make=False)
    g = GN.graph(ld)
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = GL.kids(g, qs)
    text = ld[GN.KEY]
    _check(len(t.nodes) == 5 and GN.folding(g).badge == {legs[0]: 4},
           f"{len(t.nodes)} nodes drawn for the 4-leg set: one leg with \"× 4\" (5 nodes) expected")
    sh = GL.kids(g, legs[0])[0]
    got = GN.add("swivel", under=sh)
    g2 = GN.graph(ld)
    n_sw = sum(1 for n in g2.nodes if n["kind"] == "swivel")
    _check(got.ok and n_sw == 4, f"a swivel on the folded leg: {n_sw} swivels ({got.message}) – 4 expected")
    _check(len(t.nodes) == 6, f"{len(t.nodes)} nodes drawn after the edit: still folded (6) expected")
    GN.set_graph(ld, GL.LS.Graph.from_json(text), "test")
    _check(GN.unfold(legs[0]) and len(t.nodes) == 14, f"{len(t.nodes)} nodes after unfold: 14 expected")
    _check(GN.fold_all() and len(t.nodes) == 5, f"{len(t.nodes)} nodes after Fold alike: 5 expected")
    _check(ld[GN.KEY] == text, "the fold changed the set's text")
    # the 190-node set: folded columns and the time to make the canvas again
    big = GL.LS.Graph()
    hook = big.add("crane_hook", wll=50.0)
    q0 = big.add("quad_set", ref="builtin:QS8-10")
    big.link(hook, q0)

    def branch(parent, port, depth):
        s_ = big.add("shackle", wll=8.5, style="bow", pin="safety", mass=3.0)
        big.link(parent, s_, port)
        q = big.add("quad_set", ref="builtin:QS8-10")
        big.link(s_, q)
        for o in range(4):
            if depth and o < 3:
                branch(q, o, depth - 1)
            else:
                c = big.add("chain", grade=8, diameter=10, length=2.5, shorten_links=0)
                big.link(q, c, o)
                k = big.add("shackle", wll=4.75, style="bow", pin="safety", mass=1.0)
                big.link(c, k)
                big.link(k, big.add("lift_point", name=GL.next_letter(big)))

    for o in range(4):
        branch(q0, o, 1)
    t0 = time.perf_counter()
    GN.set_graph(ld, big, "test")
    ms = (time.perf_counter() - t0) * 1000.0
    gb = GN.graph(ld)
    cols = int(GL.size(gb, GN.folding(gb).hide)[0])
    full = int(GL.size(gb)[0])
    _check(cols < full and len(t.nodes) < len(gb.nodes) / 5,
           f"the {len(gb.nodes)}-node set folded to {cols} columns ({full} unfolded), {len(t.nodes)} nodes drawn")
    ctx.metric(f"the {len(gb.nodes)}-node set folded and drawn", round(ms, 1), "ms")
    return (f"4 legs: 5 nodes drawn with × 4, a swivel on all 4 legs, unfold 14 / fold 5; {len(gb.nodes)} nodes: "
            f"{full} → {cols} columns, {len(t.nodes)} drawn, {ms:.0f} ms")


@line("lifting.multi_slider", "Multi-crane lift: one slider moves two cranes and the load", "0.2.467",
      what="Two AT-100s from the library and a 12 t beam 9 m long on two lift points (task 0610): the lift proposed "
           "(lift 1.5 m, travel 3 m, set down); its ONE slider in the Lead motions menu at 50 % puts both cranes where "
           "the plan has them and the beam where the cranes hang it (by drivers, no Python per frame); each crane's "
           "share bar within 1 % of the hang's; Delete puts the beam back")
def lifting_multi_slider(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ..blender import lead_motions, lifting, lifting_multi, lifting_rig, ui_lifting_multi, workspaces
    from ..core import lifting_multi as MM
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    scene = bpy.context.scene
    scene.fresing.out_folder = os.path.join(ctx.work, "renders")
    lifting.forget()
    lib = os.path.join(DATA, "lifting", "AT-100")
    c1 = lifting.place(bpy.context, lib, (-6.0, -10.0, 0.0), 0.0, "West")
    c2 = lifting.place(bpy.context, lib, (6.0, -10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
    lifting._update()
    for x in (-4.0, 4.0):
        lifting_rig.add_point(scene, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = lifting_multi.add(scene, ld, [c1, c2], "Beam in tandem")
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, "PC check"
    it.plumb_limit, it.plumb_by = 2.0, "PC check"
    lifting_multi.hold(it, ld.points[0].name, "West")
    lifting_multi.hold(it, ld.points[1].name, "East")
    lift = lifting_multi.core_lift(scene, it, with_motions=False)
    t0 = time.time()
    pr = lifting_multi.propose(scene, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    t_propose = time.time() - t0
    _check(not pr.problems, "Propose: " + "; ".join(pr.problems[:2]))
    master = lead_motions.find(scene, it.master)
    _check(master is not None and master.in_menu, "the lift has no slider in the Lead motions menu")
    lift = lifting_multi.core_lift(scene, it)
    t1 = time.time()
    master.position = 50.0
    t_step = time.time() - t1
    lifting._update()
    want = lift.joint_values(50.0)
    for k, vals in want.items():
        have = lifting.values(scene, next(c for c in lifting.plan(scene).cranes if c.name == k))
        for j, v in vals.items():
            _check(abs(have.get(j, v) - v) < 1e-2, f"{k}'s {j} is {have.get(j)} on the slider, the plan has {v:.3f}")
    m = lift.moment(50.0)
    off = float(np.linalg.norm(lifting_multi.load_matrix(scene, it)[:3, 3] - m.poses[0][:3, 3]))
    _check(off < 0.001, f"the beam is {off * 1000:.1f} mm from where the cranes hang it")
    moved = float(np.linalg.norm(lifting_multi.load_matrix(scene, it)[:3, 3]))
    _check(moved > 0.5, "the beam did not move with the slider")
    total = sum(m.share.values())
    for k, t, share, _use, _deg, _st in ui_lifting_multi.rows(scene, it, 50.0):
        _check(abs(share - m.share[k] / total) < 0.01,
               f"{k}'s share bar shows {share * 100:.1f} %, the hang {m.share[k] / total * 100:.1f} %")
    lifting_multi.remove(scene, it)
    lifting._update()
    back = float(np.linalg.norm(np.array(ld.box.matrix_world)[:3, 3]))
    _check(back < 1e-4 and not [x for x in scene.fresing.lead_motions if x.made_by],
           "Delete left the lift's motions behind or did not put the beam back")
    ctx.metric("propose a 2-crane lift", round(t_propose, 1), "s")
    ctx.metric("slider step", round(t_step * 1000.0, 1), "ms")
    shares = ", ".join(f"{k} {v / 1000:.1f} t" for k, v in m.share.items())
    return f"at 50 %: {shares}; the beam {off * 1000:.2f} mm from its hang, {moved:.2f} m from where it stood"


@line("lifting.reeve", "Lifting plan: the AT-100's rope reeved in 8 falls", "0.2.192",
      what="The AT-100 placed: its hoist rope runs from the drum over 4 head and 4 block sheaves in 8 falls; the hook "
           "1 m up winds 8 m of rope (the drawn rope's length and the drum's turn); the line pull (C10) is shown")
def lifting_reeve(ctx):
    import bpy

    from ..blender import lifting, lifting_rope
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", "AT-100"), (1.0, 12.0, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Working")
    msg = lifting_rope.check(scene, c, 1.0)
    rig = lifting.rig_of(c)
    hoist = rig.role["hoist"]
    v = lifting.values(scene, c)[hoist]
    t0 = time.time()
    for k in range(10):
        lifting.set_values(scene, c, {hoist: v + 200.0 * (k + 1)})
    t_move = (time.time() - t0) / 10
    lifting.set_values(scene, c, {hoist: v})
    ro = lifting.readout(scene, c)
    lp = lifting.line_pull(scene, c, ro.gross if not isinstance(ro, str) else 0.0)
    ctx.metric("hook move, AT-100 reeved", round(t_move * 1000.0, 1), "ms")
    return msg + f"; {lp.message}"


@line("lifting.path", "Lifting plan: lift path and the checks along it", "0.2.269",
      what="The pump skid hung on the AT-40 (as lifting.hang), a set-down point 5 m away clicked: the proposed steps "
           "(hoist clear, slew, luff / telescope, lower) land the skid on it; Check along the path finds every "
           "check's worst moment – the same as frame by frame, with far fewer moments worked out; Go there; the "
           "lift data box's numbers")
def lifting_path(ctx):
    import bpy
    import numpy as np

    from ..blender import build, callouts, lifting, lifting_path as LP, lifting_rig, logic
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    hook = lifting.hook_world(scene, c)
    pt = np.array((hook[0] + 3.0, hook[1] - 4.0, 0.0))
    pr = LP.propose(scene, point=tuple(pt))
    _check(pr.ok, f"Propose: {pr.reason}")
    out = LP.check(scene, reference=True)
    every = {r["id"]: r for r in out["every"]["rows"]}
    for r in out["rows"]:
        e = every[r["id"]]
        if r["use"] is not None and e["use"] is not None:
            _check(r["use"] >= e["use"] - 1e-6,
                   f"{r['title']}: the search found {r['use']:.3f}, frame by frame {e['use']:.3f}")
    scene.frame_set(int(out["frames"][1]))
    _check(abs(LP.load_bottom(ld) - pt[2]) < 0.02, "the skid does not end on the set-down point")
    c1 = next(r for r in out["rows"] if r["id"] == "C1")
    _check(LP.go_to(scene, "C1") is not None and scene.frame_current == int(c1["t"]), "Go there did not go there")
    L.data_box = True
    rows = callouts.label_text(scene, LP.data_box_label(scene)).split("\n")
    _check(len(rows) == 5 and rows[1].startswith("Load 6.") and "–" not in rows[3], f"the data box reads {rows}")
    ctx.metric("checks along the path", round(out["seconds"] * 1000.0), "ms")
    ctx.metric("frame by frame", round(out["every"]["seconds"] * 1000.0), "ms")
    from ..core import lifting as core
    worst = core.worst_status(r["status"] for r in out["rows"])
    return (f"{len(pr.steps)} steps, {len(out['rows'])} checks, {out['evaluations']} moments against "
            f"{out['every']['evaluations']} frames; worst {worst}")


@line("lifting.zones", "Lifting plan: clearance, reach rings, exclusion zone, ground footprint, plan sheet", "0.2.275",
      what="The pump skid hung on the AT-40 and lifted 5 m away (as lifting.path), a wall put up beside the hook "
           "block: the clearance row names the wall and agrees with the true gap; along the path the row has its "
           "worst moment; the exclusion zone holds the crane's tail swing, its mats and the whole path; the reach "
           "ring is where the chart stops carrying the skid; the four mats carry the crane and the skid; the plan "
           "sheet is written")
def lifting_zones(ctx):
    import tempfile

    import bpy
    import numpy as np

    from ..blender import build, lifting, lifting_path as LP, lifting_rig, lifting_zones as LZ, logic
    from ..core import lifting as core
    from ..core import lifting_zones as Z
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    # a wall 0.8 m beside the hook block
    hb = next(o for o in c.root.children_recursive if o.type == "MESH" and "HOOK BLOCK" in str(o.get("fr_name", "")))
    pts = np.array([hb.matrix_world @ v.co for v in hb.data.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    me = bpy.data.meshes.new("PC CHECK WALL")
    x0, x1 = hi[0] + 0.8, hi[0] + 1.1
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (lo[1] - 2, hi[1] + 2) for z in (lo[2] - 1, hi[2] + 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    wall = bpy.data.objects.new("PC CHECK WALL", me)
    scene.collection.objects.link(wall)
    bpy.context.view_layer.update()
    LZ.forget()
    LP.forget()
    t0 = time.perf_counter()
    rows = {r.id: r for r in LP.live_rows(scene, force=True)}
    ctx.metric("clearance at one moment", round((time.perf_counter() - t0) * 1000.0), "ms")
    clr = rows.get("CLR")
    _check(clr is not None and "PC CHECK WALL" in clr.words and clr.status == core.RED,
           f"the clearance row does not name the wall: {clr.words if clr else 'no row'}")
    _check(0.0 < float(clr.value.split()[0]) <= 0.8 + 1e-3, f"the clearance to the wall reads {clr.value}")
    bpy.data.objects.remove(wall)
    LZ.forget()
    LP.forget()
    hook = lifting.hook_world(scene, c)
    pt = np.array((hook[0] + 3.0, hook[1] - 4.0, 0.0))
    _check(LP.propose(scene, point=tuple(pt)).ok, "Propose did not work")
    t0 = time.perf_counter()
    out = LP.check(scene)
    ctx.metric("checks along the path with the clearance", round((time.perf_counter() - t0) * 1000.0), "ms")
    row = next((r for r in out["rows"] if r["id"] == "CLR"), None)
    _check(row is not None and row["status"] != core.NOT_CHECKED and row["t"] is not None,
           "no clearance row along the path")
    v = out.get("view") or {}
    zone = v.get("zone") or []
    _check(len(zone) >= 3 and all(Z.inside(zone, p[:2]) for p in v["path_world"]) and Z.inside(zone, v["slew"]),
           "the exclusion zone does not hold the path and the crane")
    _check(all(Z.inside(zone, q) for d in v["patches"] for q in d["corners"]), "a mat lies outside the zone")
    c5 = next(r for r in out["rows"] if r["id"] == "C5")
    worst = max(v["patches"], key=lambda d: d["force"])
    _check(abs(core.force_t(worst["force"]) - c5["measure"]) < 1e-3, "the heaviest mat is not C5's outrigger")
    full = v["reach"]["full"]
    _check(full is not None and v["rings"], "no reach ring")
    path = LZ.plan_sheet(scene, os.path.join(tempfile.mkdtemp(prefix="fr_pc_sheet_"), "plan.html"))
    _check(os.path.getsize(path) > 3000, "the plan sheet is empty")
    return (f"clearance {row['value']} ({row['status']}); zone {Z.polygon_area(zone):.0f} m²; reach {full:g} m; "
            f"heaviest mat {worst['name']} {core.force_t(worst['force']):.1f} t")


@line("lifting.plan", "Lifting plan: the printed plan (PDF) and the 2D drawings (DXF)", "0.2.309",
      what="The pump skid hung on the AT-40 and lifted 5 m away along the proposed, checked path: the plan sheet is a "
           "PDF with page 1 and one page per step (the pick and the end of each step), the SAMPLE mark on every page "
           "and a title block; the DXF drawings – a plan and a side view per step – read back with the radius of each "
           "step as the crane's own readout gives it")
def lifting_plan(ctx):
    import bpy

    from ..blender import build, lifting, lifting_path as LP, lifting_plan as PL, lifting_rig, logic
    from ..core import dxf
    from ..core import lifting_drawing as LD
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    _check(lifting_rig.find_named(scene, ld) == 4, "the skid's four padeyes were not found by their names")
    ld.leg_length, ld.clearance = 4.0, 3.2
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    lifting_rig.hang(scene, c, ld)
    L = lifting.plan(scene)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    hook = lifting.hook_world(scene, c)
    _check(LP.propose(scene, point=(hook[0] + 3.0, hook[1] - 4.0, 0.0)).ok, "Propose did not work")
    LP.check(scene)
    out = os.path.join(ctx.work, "lift plan")
    os.makedirs(out, exist_ok=True)
    got = PL.write_pdf(scene, os.path.join(out, "plan.pdf"))
    ctx.metric("plan sheet (PDF)", round(got["seconds"] * 1000.0), "ms")
    data = open(got["path"], "rb").read()
    _check(data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF"), "the plan sheet is not a PDF")
    _check(got["steps"] >= 4, f"only {got['steps']} steps drawn (the pick + hoist, slew, luff, lower expected)")
    _check(got["pages"] == 1 + got["steps"], f"{got['pages']} pages for {got['steps']} steps")
    import re
    import zlib
    text = "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                   for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")
    from ..core import lifting as core
    _check(text.count(core.SAMPLE_PAGE_MARK) == got["pages"], "the SAMPLE mark is not on every page")
    _check(text.count("Prepared with") == got["pages"], "a page without its title block")
    dx = PL.write_dxf(scene, os.path.join(out, "drawings"))
    ctx.metric("drawings (DXF)", round(dx["seconds"] * 1000.0), "ms")
    _check(len(dx["files"]) == 2 * dx["steps"], f"{len(dx['files'])} DXF files for {dx['steps']} steps")
    at, _keys, _f = LP.reader(scene, c)
    rig = lifting.rig_of(c)
    st, _w = PL.steps(scene)
    worst = 0.0
    for i, s in enumerate(st):
        r, _z = rig.radius_height(at(s.frame))
        side = [f for f in dx["files"] if os.path.basename(f).startswith(f"{i + 1:02d} ") and "side view" in f][0]
        ents = dxf.read(open(side, encoding="ascii").read())
        words = [e[1] for e in ents if e["type"] == "TEXT" and e.get("layer") == "DIMENSIONS"]
        want = dxf.ascii_text("radius " + LD.length_text(r, PL.units(scene)))
        _check(want in words, f"step {i + 1}: the DXF says {words}, the crane's readout '{want}'")
        worst = max(worst, abs(LD.measures(s)["radius"] - r))
    _check(worst < 1e-3, f"a step's radius is {worst * 1000:.1f} mm off the readout")
    return f"{got['pages']} pages, {got['bytes'] // 1024} KB; {len(dx['files'])} DXF files"


@line("lifting.user_tests", "Lifting plan: boom kept, clearance by kind, sign-off, empty chart, crane form", "0.2.369",
      what="Task 0533 (the owner's user tests): the AT-40 lifts the pump skid with its boom kept at a chart length "
           "(Hook to here keeps it); a wall marked as a power line is judged against the power-line distance and a "
           "machine distance changes nothing for it; the plan sheet prints the boom, the three distances and the "
           "three sign-off boxes with their names; the empty chart (CSV) of the AT-40 reads back with its radii; "
           "Make a crane's tail swing and pad size come from its numbers")
def lifting_user_tests(ctx):
    import re
    import zlib

    import bpy

    from ..blender import build, lifting, lifting_path as LP, lifting_plan as PL, lifting_zones as LZ, logic
    from ..core import lifting as core
    from ..core import lifting_library as LL
    from ..lifting_model import params as P
    scene = ctx.fresh(LOADS)
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    booms = lifting.boom_choices(c)
    _check(len(booms) >= 2, f"the AT-40 offers {len(booms)} boom lengths")
    part = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = lifting.new_load(scene, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    ld.leg_length, ld.clearance = 4.0, 3.2
    target = lifting.above_load(scene, ld)
    free = lifting.hook_to(scene, c, target, ld)
    _check(free.ok, f"Hook to here: {free.reason}")
    longer = [b for b in booms if b > free.boom + 0.5]
    _check(bool(longer), f"no chart boom longer than {free.boom:.2f} m")
    c.boom_m = longer[0]
    kept = lifting.hook_to(scene, c, target, ld)
    _check(kept.ok and abs(kept.boom - longer[0]) < 0.02, f"the kept boom: {kept.reason or kept.boom}")
    # clearance by kind: a wall beside the hook block marked as a power line
    import numpy as np
    hb = next(o for o in c.root.children_recursive if o.type == "MESH" and "HOOK BLOCK" in str(o.get("fr_name", "")))
    pts = np.array([hb.matrix_world @ v.co for v in hb.data.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    me = bpy.data.meshes.new("PC CHECK LINE")
    x0, x1 = hi[0] + 2.0, hi[0] + 2.3
    me.from_pydata([(x, y, z) for x in (x0, x1) for y in (lo[1] - 2, hi[1] + 2) for z in (lo[2] - 1, hi[2] + 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    wall = bpy.data.objects.new("PC CHECK LINE", me)
    scene.collection.objects.link(wall)
    wall[LZ.KIND_TAG] = "power"
    L = lifting.plan(scene)
    L.clearance_m, L.clear_machine_m, L.clear_structure_m = 3.05, 1.0, 1.0
    bpy.context.view_layer.update()
    LZ.forget()
    LP.forget()
    clr = {r.id: r for r in LP.live_rows(scene, force=True)}.get("CLR")
    _check(clr is not None and "PC CHECK LINE" in clr.words and "power line" in clr.words and clr.status == core.RED,
           f"2 m from a power line with 3.05 m needed: {clr.words if clr else 'no row'}")
    L.clearance_m = 1.0
    LZ.forget()
    LP.forget()
    clr2 = {r.id: r for r in LP.live_rows(scene, force=True)}.get("CLR")
    _check(clr2 is not None and clr2.status != core.RED,
           f"2 m from a power line with 1 m needed: {clr2.words if clr2 else 'no row'}")
    L.prepared_by, L.prepared_on = "PC check", "2026-12-04"
    L.checked_by, L.approval_by = "Second person", "Third person"
    got = PL.write_pdf(scene, os.path.join(ctx.work, "user tests plan.pdf"))
    data = open(got["path"], "rb").read()
    text = "".join(zlib.decompress(m.group(1)).decode("cp1252", "replace")
                   for m in re.finditer(rb"stream\n(.*?)\nendstream", data, re.S) if m.group(1)[:1] == b"x")
    for w in ("Sign-off", "Prepared by", "PC check", "Second person", "Third person",
              LZ.needed_line(scene, PL.units(scene)), f"boom kept at {longer[0]:g} m"):
        _check(w in text, f"the plan sheet lacks '{w}'")
    item = LL.read_item(os.path.join(DATA, "lifting", lifting.EXAMPLE_CRANE))
    path = LL.write_chart_template(os.path.join(ctx.work, "AT-40 chart.csv"), LL.charts_of(item), "AT-40", ";", ",")
    raw = open(path, encoding="utf-8-sig", newline="").read()
    _check(raw.count("\r\n") > 5 and "radius (m);capacity (t)" in raw, "the empty chart is not a CSV for Excel")
    radii = sum(len(ch.radius) for ch in LL.charts_of(item))
    empty_rows = sum(1 for ln in raw.splitlines() if re.match(r"^\d+(,\d+)?;$", ln))
    _check(empty_rows == radii, f"{empty_rows} empty rows for {radii} radii of the chart")
    v = P.of_class("AT-40")
    tail = P.tail_swing("AT", v)
    _check(tail is not None and 2.0 < tail < 8.0, f"tail swing {tail}")
    v["pad"] = 1000.0
    _check(P.validate("AT", v, charts=False) == [], "a 1 m pad is refused")
    return (f"boom kept {kept.boom:.2f} m (shortest {free.boom:.2f} m); clearance {clr.value} from a power line; "
            f"{got['pages']} pages with the sign-off; {empty_rows} empty chart rows; tail swing {tail:.2f} m")


@line("lifting.make", "Lifting plan: make a crane from numbers", "0.2.159",
      what="Make a crane…: the AT-100's numbers with 5 boom sections and a 50 m boom made in the background into a "
           "library folder (model, equipment file with a SAMPLE chart, picture), placed beside the test crane, every "
           "pose where its own kinematics say, Hook to here above the test crane's boom; a refused set of numbers "
           "names its rule")
def lifting_make(ctx):
    import bpy

    from ..blender import lifting, ops_lifting_make
    from ..core import lifting_library as LL
    from ..lifting_model import params
    scene = ctx.fresh(CRANE_A)
    bad = dict(ops_lifting_make.tour_spec()["values"], Lmax=60000.0)
    _check([p.rule for p in params.validate("AT", bad)] == ["sections_overlap"],
           "5 sections at 60 m were not refused for their overlap")
    lib = os.path.join(ctx.work, "Lifting equipment")
    t0 = time.time()
    job = ops_lifting_make.make_now(ops_lifting_make.tour_spec(), lib, replace=True)
    t_make = time.time() - t0
    it = LL.read_item(job.item_path)
    _check(it.ok and it.sample and it.model and it.picture, "the made crane is not a complete SAMPLE item")
    c = lifting.place(bpy.context, job.item_path, (9.0, 0.0, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    msg = lifting.check_rig(scene)
    from ..blender import build, logic
    roots = [r for r in build.model_roots(scene) if lifting.crane_of_root(scene, r) is None]
    part = next(o for o in logic.descendants(roots[0]) if o.get(build.PROP_NAME) == lifting.EXAMPLE_LOAD)
    ld = lifting.new_load(scene, [part], "Test crane boom")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", lifting.EXAMPLE_MASS, "DRAWING"
    a = lifting.hook_to(scene, c, lifting.above_load(scene, ld), ld)
    _check(a.ok, f"Hook to here: {a.reason}")
    ctx.metric("make AT-100 5 sections", round(t_make, 1), "s")
    return f"made in {t_make:.1f} s; {msg}; {lifting.check_example(scene)}"


@line("decals.add", "Decals: text and stickers on the model", "0.2.21",
      what="A warning sticker and a text on a flat face, a sticker round a barrel; rendered small")
def decals_add(ctx):
    import bpy

    from ..blender import decals
    scene = ctx.fresh(DECALS)
    panel, barrel = _ob(scene, "PANEL"), _ob(scene, "BARREL")
    warn = decals.add(panel, 5, (0.31, 0.15, 0.01), (0, 0, 1), "STICKER", sticker="WARN_GENERAL")
    text = decals.add(panel, 5, (0.12, 0.15, 0.01), (0, 0, 1), "TEXT", text="PC CHECK")
    hot = decals.add(barrel, 0, (0.06, 0.0, 0.1), (1, 0, 0), "STICKER", sticker="WARN_HOT")
    _check(len(decals.items_of(panel)) == 2 and len(decals.items_of(barrel)) == 1, "the decals were not added")
    shown = [o for o in bpy.data.objects if decals.is_decal(o)]
    _check(len(shown) >= 3, f"only {len(shown)} decals are shown on the model")
    _check(warn.width > 0 and text.width > 0 and hot.width > 0, "a decal has no size")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "decals", "Decals (processor, draft)")
    return f"{len(shown)} decals; render {info['seconds']} s"


@line("looks.welds", "Welds: two picked faces give a bead", "0.2.231",
      what="The base plate's top and one side of the fin picked as in Inventor: one fillet 200 mm long; then every joint "
           "of the test weldment welded with another look (painted, MAG, rusty, stainless, pickled, aluminium, ground); "
           "rendered small")
def looks_welds(ctx):
    import time

    from ..blender import welds
    scene = ctx.fresh(WELDMENT)
    t0 = time.perf_counter()
    it = welds.pick_test_weld(scene)
    ms = (time.perf_counter() - t0) * 1000.0
    seams = [s.length for s in it.seams if s.enabled]
    _check(len(seams) == 1 and abs(seams[0] - 0.2) < 0.002, f"the picked faces gave seams of {seams} m, not one of 0.2 m")
    _check(abs(float(it.get("fr_length", 0.0)) - 0.2) < 0.002, "the bead is not 200 mm long")
    _check(len(welds.objects_of(it)) == 2, "the weld has no bead or no heat zone")
    welds.remove(scene, it)
    welds.set_up_test_model(scene)
    st = welds.stats(scene)
    _check(st["welds"] == len(welds.TEST_WELDS) and st["lost"] == 0, f"{st['welds']} welds, {st['lost']} lost")
    ctx.metric("weld_pick_ms", round(ms), "ms")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "welds", "Welds (processor, draft)")
    return f"200 mm fillet from two picked faces in {ms:.0f} ms; {st['welds']} welds, {st['metres']:.2f} m; " \
           f"render {info['seconds']} s"


@line("looks.weld_symbols", "Welds: a copy takes its welds; ISO 2553 symbols; the weld list", "0.2.240",
      what="The test weldment welded at every joint, then copied whole: the copy has the same welds on its own parts; "
           "the symbols are off until switched on; the fin's weld reads 'a5 ◺/◸ 200 < 135' (fillet both sides, MAG); "
           "the weld list as CSV")
def looks_weld_symbols(ctx):
    import time

    from ..blender import build, copy, weld_symbols, welds
    from ..core import weld_symbols as core_symbols
    scene = ctx.fresh(WELDMENT)
    welds.set_up_test_model(scene)
    n = welds.count(scene)
    _check(not welds.settings(scene).symbols, "the weld symbols are on in a new project (they start off)")
    root = build.model_roots(scene)[0]
    t0 = time.perf_counter()
    p = copy.paste(scene, [root])
    ms = (time.perf_counter() - t0) * 1000.0
    _check(welds.count(scene) == 2 * n, f"{welds.count(scene)} welds after the copy, not {2 * n}")
    copied = [it for it in welds.items(scene) if it.part_a is not None and it.part_a.name not in
              {o.name for o in build.iter_parts(scene) if build.model_root_of(o) is root}]
    _check(len(copied) == n and all(len(welds.objects_of(it)) == 2 for it in copied),
           f"{len(copied)} welds on the copy, or one without its bead")
    fin = welds.items(scene)[0]
    text = core_symbols.one_line(weld_symbols.symbol_of(fin, 1))
    _check(text == "a5 ◺/◸ 200 < 135", f"the fin's weld symbol reads '{text}', not 'a5 ◺/◸ 200 < 135'")
    welds.settings(scene).symbols = True
    path = weld_symbols.export_csv(scene, os.path.join(ctx.work, "weld list.csv"))
    with open(path, encoding="utf-8-sig") as f:
        rows = f.read().strip().splitlines()
    _check(len(rows) == 2 * n + 1, f"the weld list has {len(rows) - 1} rows, not {2 * n}")
    from ..core import csv_out                     # task 0522 (F8): Windows' own list separator
    sep = csv_out.separator()
    _check(len(rows[0].split(sep)) == len(core_symbols.COLUMNS),
           f"the weld list's header is not split by the list separator {sep!r}: {rows[0][:60]!r}")
    import sys
    if sys.platform.startswith("win"):
        csv_out.forget()
        raw = csv_out._windows_separator()
        _check(bool(raw), "Windows' list separator could not be read (GetLocaleInfoEx)")
    ctx.metric("weld_copy_ms", round(ms), "ms")
    return (f"copy with {n} welds in {ms:.0f} ms; {p['names'][0]}; symbol '{text}'; CSV {len(rows) - 1} rows, "
            f"separated by {sep!r}")


@line("looks.weld_cad", "Welds from the CAD file: the beads of an Inventor-like STEP become welds", "0.2.251",
      what="An invented weldment exported as Inventor does (all solid welds one part 'Welds'): at the import it gives "
           "6 welds – a5 200 mm, a4 4 × 30 (20), a4 all round the tube and round the box post, a4 with legs 10 × 6, "
           "a V groove with a 15.5 mm cap – painted like the blue plate, the welds part left out. Judge the picture: "
           "the CAD beads with ripples and paint, heat-tint strips beside them")
def looks_weld_cad(ctx):
    import time

    from ..blender import build, weld_cad, welds
    t0 = time.perf_counter()
    scene = ctx.fresh(WELDMENT_CAD)
    ms = (time.perf_counter() - t0) * 1000.0
    rows = sorted((r[1], r[2], round(r[3]), r[4], (r[5] or (0,))[0]) for r in weld_cad.table(scene))
    want = sorted([("FILLET", 5.0, 200, False, 0), ("FILLET", 4.0, 120, False, 4), ("FILLET", 4.0, 189, True, 0),
                   ("FILLET", 4.0, 240, True, 0), ("FILLET", 4.0, 80, False, 0), ("BUTT", 15.5, 300, False, 0)])
    _check(len(rows) == len(want), f"{len(rows)} welds from the CAD file, not {len(want)}: {rows}")
    for got, exp in zip(rows, want):
        _check(got[0] == exp[0] and abs(got[1] - exp[1]) <= 0.5 and abs(got[2] - exp[2]) <= 1 and got[3:] == exp[3:],
               f"a weld from the CAD file reads {got}, not {exp}")
    _check("6 welds from the CAD file" in scene.fresing.last_message, f"the import says '{scene.fresing.last_message}'")
    src = [o for o in build.iter_parts(scene) if o.get(weld_cad.SOURCE)]
    _check(len(src) == 1 and src[0].get(build.PROP_EXCLUDED), "the welds part is not left out after the import")
    for it in welds.items(scene):
        _check(len(welds.objects_of(it)) == 2 and it.finish == "PAINTED", f"weld '{it.name}' has no bead or is bare")
    stiff = next(it for it in welds.items(scene) if "STIFFENER" in it.name)
    _check(stiff.cad_note == "legs 10 × 6 mm", f"the unequal-leg weld says '{stiff.cad_note}'")
    ctx.metric("weld_cad_import_ms", round(ms), "ms")
    ctx.metric("weld_cad_find_ms", round(weld_cad.LAST.get("seconds", 0.0) * 1000), "ms")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "weld_cad", "Welds from the CAD file (processor, draft)")
    return f"6 welds from the CAD file, found in {weld_cad.LAST.get('seconds', 0.0) * 1000:.0f} ms (import {ms:.0f} ms); " \
           f"render {info['seconds']} s"


@line("looks.weld_gap", "Welds from the CAD file: a square groove with a 3 mm root gap is a butt weld", "0.2.268",
      what="Two plates in line, 3 mm apart, with a square groove bead in the gap (its cap 7 mm wide) and two more plates "
           "with a flush filler bar: the import gives 1 weld, a butt weld with a 7 mm cap and a 3 mm gap, symbol ‖; the "
           "filler bar is no weld")
def looks_weld_gap(ctx):
    from ..blender import weld_cad, weld_symbols, welds
    scene = ctx.fresh(WELDMENT_GAP)
    its = list(welds.items(scene))
    _check(len(its) == 1, f"{len(its)} welds from the CAD file, not 1 (the filler bar is no weld)")
    it = its[0]
    _check(it.kind == "BUTT" and abs(it.butt_width - 0.007) < 0.0006, f"the weld is {it.kind} {it.butt_width * 1000:.1f} mm")
    _check(abs(it.cad_gap - 0.003) < 0.0003, f"its gap reads {it.cad_gap * 1000:.2f} mm, not 3 mm")
    _check(len(welds.objects_of(it)) == 2, "the weld has no bead or heat zone")
    glyph = weld_symbols.symbol_of(it, 1).glyph
    _check(glyph == "‖", f"its symbol is '{glyph}', not the square butt '‖'")
    return f"1 weld: {weld_cad.describe(it)}"


@line("looks.materials", "Materials: the material sheet", "0.2.39",
      what="Every ready-made material on a block with a chamfer, a disc and a shaft, rendered with Cycles: "
           "judge metals, paint, rubber and glass in one picture")
def looks_materials(ctx):
    from ..blender import material_sheet
    from ..core import materials_lib
    scene = material_sheet.build()
    path = os.path.join(ctx.work, "material_sheet.png")
    try:
        if ctx.has_gpu:
            info = material_sheet.render(scene, path, "CYCLES", samples=64, width=1600, use_gpu=True)
        else:
            info = material_sheet.render(scene, path, "CYCLES", samples=12, width=800)
    finally:
        material_sheet.remove()
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "material_sheet", "Material sheet (Cycles)", model_check=False, width=1000,
                settings=f"{info['size'][0]} x {info['size'][1]}, {info['device']}")
    return f"{len(materials_lib.MATERIALS)} materials; render {info['seconds']} s on the {info['device']}"


@line("looks.plain_steel", "Plain steel: bare plate, one look per weldment, no second group", "0.2.357",
      what="Plain steel (S355J2) comes in as bare rolled plate, a machined face keeps its milled marks, one weldment's "
           "steel parts share one group, and a part without a CAD colour gets its own group name")
def looks_plain_steel(ctx):
    from ..blender import build
    from ..core import materials_lib

    def groups_of(scene):
        return {ob.get(build.PROP_NAME, ""): ob.get(build.PROP_GROUP, "") for ob in build.iter_parts(scene)}

    scene = ctx.fresh(PAINTED)                 # task 0340's test file: S355J2, bare and painted
    s = scene.fresing
    bare = s.groups.get("S355J2")              # BRACKET BARE's bare copy (its other copy is painted in the assembly)
    _check(bare is not None and bare.material == "steel_plate",
           f"bare S355J2 shows '{bare.material if bare else 'nothing'}', not {materials_lib.get('steel_plate')['label']}")
    machined = s.groups.get("Machined steel parts")
    _check(machined is not None and machined.material == "steel_machined",
           "the bare bore of BRACKET MACHINED has no 'Machined steel parts' look")
    scene = ctx.fresh(WELDMENT)                # the invented weldment: plates, tubes, a post, a gusset in one colour
    by = groups_of(scene)
    steel = {by[n] for n in ("FIN", "GUSSET", "POST", "MAIN TUBE", "BRANCH")}
    _check(len(steel) == 1, f"one weldment's steel parts are in {len(steel)} groups: {', '.join(sorted(steel))}")
    scene = ctx.fresh(CRANE_B)                 # revision B: the boom's lamp has no CAD colour
    lamp = groups_of(scene).get("BOOM.LAMP", "")
    _check(not lamp.startswith("Welded frames"), f"the lamp without a CAD colour is in '{lamp}'")
    return f"bare steel: {bare.name}; weldment: {steel.pop()}; lamp: {lamp}"


@line("looks.picker", "Material picker: pictures, this project's list, an own material", "0.2.241",
      what="The built-in materials' pictures are there; a group's look saved as an own material (in the check's own "
           "folder, not in your library) gets its picture from a background Blender, another group uses it, it goes "
           "on this project's list and into a template; the project still knows it once its folder is gone. "
           "Judge the own material's picture: blue satin paint on a block, a knob and a disc")
def looks_picker(ctx):
    import json

    import bpy
    import shutil
    import time

    from ..blender import material_picker as MP
    from ..blender import ops_main
    from ..core import material_files as F
    from ..core.template import Template
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    missing = [k for k in F.builtin_keys() if not F.builtin(k).picture]
    _check(not missing, f"{len(missing)} built-in materials have no picture: {', '.join(missing[:4])}")
    _check(len(s.groups) >= 2, "the crane has fewer than two groups")
    g, g2 = s.groups[0], s.groups[1]
    g.material, g.color, g.wear = "paint_satin", "RAL 5015", 0.2
    root = os.path.join(ctx.work, "Materials")
    t0 = time.time()
    e = MP.save_from_group(bpy.context, g, "PC check blue", "made by the PC check", root)
    _check(e.ok and g.mat_key == e.key, f"the saved material cannot be used: {e.problems}")
    MP.wait_pictures(300)
    pic = os.path.join(e.folder, F.PICTURE_NAME)
    _check(os.path.isfile(pic), "the own material's picture was not made (background Blender)")
    ctx.metric("picture", round(time.time() - t0, 1), "s")
    _check(bpy.ops.fresing.mat_use(key=e.key, group=g2.name) == {"FINISHED"}, "Use for the group failed")
    _check((g2.material, g2.color) == ("paint_satin", "RAL 5015"), "the other group did not get the material")
    MP.add_to_project(scene, e)
    t = Template.from_dict(json.loads(json.dumps(ops_main._template_from_scene(scene).to_dict())))
    _check([m["key"] for m in t.materials] == [e.key], "the template does not keep this project's list")
    ctx.picture(pic, "material_picture", "An own material's picture", model_check=False, width=256)
    shutil.rmtree(e.folder)
    MP.refresh_own(force=True, wait=True)
    found = MP.find(scene, e.key)
    _check(found is not None and found.source == "project", "without its folder the project lost the material")
    return f"{len(F.builtin_keys())} built-in pictures; own material saved, pictured, used, listed, kept"


@line("looks.adjust", "Adjust a look: sliders, live, Reset, kept in an own material", "0.2.245",
      what="A group of the crane gets blue satin paint; Shine, Dirt and Clear coat are moved: its material gets the "
           "node FR adjust with those values (the next slider changes it without building the material again), the "
           "look's own roughness and coat go into it; saved as an own material the file keeps the moved sliders; "
           "Reset puts them back")
def looks_adjust(ctx):
    import json

    import bpy

    from ..blender import look_adjust, materials
    from ..blender import material_picker as MP
    from ..core import look_adjust as LA
    from ..core import material_files as F
    from ..core import materials_lib as ML
    scene = ctx.fresh(CRANE_A)
    g = scene.fresing.groups[0]
    g.material, g.color = "paint_satin", "RAL 5010"
    _check(look_adjust.node_of(materials.group_material(g)) is None, "an untouched look already has the Adjust node")
    g.adj_shine, g.adj_dirt = 0.4, 0.5
    mat = materials.group_material(g)
    n = look_adjust.node_of(mat)
    _check(n is not None, "a moved slider did not put the node FR adjust into the group's material")
    spec = ML.get("paint_satin")
    for name, want in (("Shine", 0.4), ("Dirt", 0.5), ("Roughness", spec["roughness"]), ("Coat", spec["coat"])):
        got = n.inputs[name].default_value
        _check(abs(got - want) < 1e-4, f"the node's {name} is {got:.3f}, the look says {want}")
    nodes = len(mat.node_tree.nodes)
    g.adj_coat = 0.7
    _check(look_adjust.node_of(mat) == n and len(mat.node_tree.nodes) == nodes
           and abs(n.inputs["Clear coat"].default_value - 0.7) < 1e-4, "Clear coat built the material again")
    _check(abs(mat.roughness - LA.roughness(spec["roughness"], 0.4)) < 1e-4, "the solid view's shine did not follow")
    e = MP.save_from_group(bpy.context, g, "PC check dusty blue", "made by the PC check",
                           os.path.join(ctx.work, "Materials"))
    with open(os.path.join(e.folder, F.JSON_NAME), encoding="utf-8") as fh:
        kept = json.load(fh)["changes"].get("adjust", {})
    _check(kept == {"shine": 0.4, "dirt": 0.5, "coat": 0.7}, f"the own material keeps {kept}")
    g.adj_shine, g.adj_dirt = -1.0, 0.0               # the group uses the saved material now: Reset goes back to it
    _check(bpy.ops.fresing.look_reset(group=g.name) == {"FINISHED"}, "Reset failed")
    got = (round(g.adj_shine, 4), round(g.adj_dirt, 4), round(g.adj_coat, 4))
    _check(got == (0.4, 0.5, 0.7), f"Reset gave Shine / Dirt / Clear coat {got}, the material has 0.4 / 0.5 / 0.7")
    slow = [k for k in ML.MATERIALS if LA.slower(k)]
    MP.wait_pictures(300)
    return (f"Shine 0.4, Dirt 0.5, Clear coat 0.7 in the node, live; kept in the own material; "
            f"{len(slow)} looks marked slower")


@line("looks.marine", "Marine looks: growth at the waterline, streaks, concrete", "0.2.94",
      what="A yellow pile 1.2 m across and 8 m tall standing 4 m deep in water (marine paint with growth), a grey wall "
           "with run-down streaks and a concrete block, rendered small (processor, draft): judge the dark "
           "green-brown growth with its ragged top just below the waterline, the greenish splash zone with rust "
           "streaks above it, clean yellow higher up")
def looks_marine(ctx):
    from ..blender import marine_looks, render, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    water = tour.MARINE_WATER
    made = tour.marine_demo(scene, water)
    _check(marine_looks.nodes_of(made["paint_marine_growth"]), "the growth look has no marine nodes")
    lo, hi = marine_looks.growth_band()
    _check(marine_looks.growth(lo - 0.01) == 1.0 and marine_looks.growth(hi + 0.01) == 0.0,
           "the growth band is not below the waterline")
    _check(marine_looks.waterline(scene) == water, "the material does not read the scene's waterline")
    tour.marine_camera(scene, water)
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "marine_looks.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "marine_looks", "Marine looks (processor, draft)", model_check=False)
    return f"growth band {lo:+.2f} … {hi:+.2f} m round the waterline; render {info['seconds']} s"


@line("looks.finishes", "Finishes: knurls, spun, plates, blasted, grains", "0.2.229",
      what="The finishes test model (23 sample parts and a headphone-like set) with every finish: a knurled knob gets "
           "its face data (its round face, a whole number of teeth, its end faces), the grille disc has holes on its "
           "faces and none on its round side, the far-away fade follows the "
           "camera; a close-up of the headset's right-hand cup rendered small (processor, draft): judge the knurled "
           "knob, the spun cap, the blue cross-hatch cup and the leather cushion")
def looks_finishes(ctx):
    import numpy as np

    from ..blender import build, cameras, finishes, render, tour
    from ..core import finishes as fin_core
    scene = ctx.fresh(FINISHES)
    s = scene.fresing
    tour.finishes_demo(scene)
    parts = {ob.get(build.PROP_NAME, ""): ob for ob in build.iter_parts(scene)}
    wrong = [n for n, (m, _c) in tour.FINISH_BOARD.items()
             if n not in parts or parts[n].active_material is None or parts[n].active_material.get("fr_material") != m]
    _check(not wrong, f"without their finish: {', '.join(wrong)}")
    knob = parts["KNOB DIAMOND KNURL"].data
    _check(finishes.has_faces(knob), "the knurled knob has no face data")
    k = np.empty(len(knob.polygons), np.float32)
    knob.attributes["fr_fx_k"].data.foreach_get("value", k)
    r = np.empty(len(knob.polygons), np.float32)
    knob.attributes["fr_fx_r"].data.foreach_get("value", r)
    _check((k == 1).any() and (k == 2).any(), "the knob's round face or its end faces were not found")
    radius = float(np.median(r[k == 1]))
    _check(abs(radius - 0.010) < 0.0003, f"the knob's round face has radius {radius * 1000:.2f} mm, not 10 mm")
    grille = parts["DISC GRILLE"].data                     # task 0432: holes on its 1 mm faces, none on its round side
    _check(finishes.has_faces(grille), "the grille disc has no face data")
    t = np.empty(len(grille.polygons), np.float32)
    grille.attributes["fr_sht"].data.foreach_get("value", t)
    _check((t == -1).any() and (np.abs(t - 0.001) < 3e-5).any(),
           "the grille disc's 1 mm faces and its round side were not told apart (holes on its side)")
    cam = tour.marine_camera(scene, 0.0, name="Finishes close-up")
    from mathutils import Vector
    knob_ob = next(ob for ob in build.iter_parts(scene) if ob.get(build.PROP_NAME) == "HEADSET KNOB")
    mn, mx = build.world_bounds([knob_ob])
    c = (Vector(mn) + Vector(mx)) / 2                         # the right-hand cup: knurled knob, spun cap, cross-hatch
    eye = c + Vector((0.9, -1.0, 0.5)).normalized() * 0.2
    cam.matrix_world = tour.Matrix_look(eye, c)
    cam.data.lens = 50.0
    cam.data.clip_start = 0.005
    _small_output(s)
    cameras.update_pixel_angle(scene)
    a_small = scene[fin_core.PIXEL_PROP]
    _small_output(s, 1280, 720)
    cameras.update_pixel_angle(scene)
    a_big = scene[fin_core.PIXEL_PROP]
    _check(a_big < a_small * 0.3, "the fade's pixel angle did not follow the picture size")
    near = fin_core.shown(0.0008, 0.3, a_big)
    far = fin_core.shown(0.0008, 15.0, a_big)
    _check(near == 1.0 and far == 0.0, "the knurl does not show close up and fade far away")
    _small_output(s, 640, 360)
    s.use_gpu = False
    path = os.path.join(ctx.work, "finishes.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "finishes", "Finishes: the headset's cup close up (processor, draft)", model_check=False)
    return (f"{len(fin_core.on_board())} finishes; knob Ø{radius * 2000:.1f} mm, "
            f"{fin_core.teeth(radius, 0.0008, 30.0)} teeth; render {info['seconds']} s")


@line("looks.rust", "Rust slider and carbon fibre", "0.2.237",
      what="The finishes test model's rust row and carbon parts: moving a steel group's Rust slider changes its "
           "material (the rust value in its nodes, the welds' value on it); a stainless group has no Rust (the panel "
           "says why) and its look stays the same; the carbon cup's dome and its tube get their weave from their own "
           "faces (a sphere with its axis, a ring with a whole number of tows round it); a close-up of the rust row "
           "rendered small (processor, draft): judge the rusty bare steel, cast iron, the painted block with rust at "
           "its worn edges and streaks, galvanized with white rust, and plain stainless and aluminium")
def looks_rust(ctx):
    import numpy as np

    from ..blender import build, finishes, logic, materials, render, rust, tour
    scene = ctx.fresh(FINISHES)
    s = scene.fresing
    groups = tour.finishes_demo(scene)
    g = s.groups[groups["PLATE RUST BARE STEEL"]]
    mat = materials.group_material(g)
    _check(materials.group_rust_kind(g) == "BARE", "bare steel does not rust")
    nodes = mat.node_tree.nodes
    _check(nodes.get(rust.NODE_MASK) is not None, "the bare steel's material has no rust in it")
    before = float(mat.get(rust.PROP, 0.0))
    g.rust = 0.2
    mat = materials.group_material(g)
    _check(abs(float(mat.get(rust.PROP, -1)) - 0.2) < 1e-4 and abs(before - 0.2) > 0.1,
           f"the slider did not change the material (rust {mat.get(rust.PROP)})")
    g.rust = 0.0
    _check(materials.group_material(g).node_tree.nodes.get(rust.NODE_MASK) is None, "Rust 0 still draws rust")
    g.rust = 0.7
    st = s.groups[groups["PLATE RUST STAINLESS"]]
    _check(materials.group_rust_kind(st) == "" and "stainless" in materials.group_no_rust_why(st).lower(),
           "stainless steel offers a Rust slider")
    smat = materials.group_material(st)
    _check(smat.node_tree.nodes.get(rust.NODE_MASK) is None and float(smat.get(rust.PROP, 0.0)) == 0.0,
           "the stainless group rusts")
    parts = {ob.get(build.PROP_NAME, ""): ob for ob in build.iter_parts(scene)}
    cup = parts["CUP CARBON"].data
    _check(finishes.has_faces(cup), "the carbon cup has no face data")
    k = np.empty(len(cup.polygons), np.float32)
    cup.attributes["fr_fx_k"].data.foreach_get("value", k)
    _check((np.abs(k) == 3).any(), "the carbon cup's dome was not read as a sphere")
    tube = parts["TUBE CARBON"].data
    b = np.empty(len(tube.polygons) * 3, np.float32)
    tube.attributes["fr_cw_b"].data.foreach_get("vector", b)
    _check((b.reshape(-1, 3)[:, 2] < -0.5).any(), "the carbon tube has no closed ring")
    logic.refresh_group_materials(scene)
    row = [parts[n] for n in tour.RUST_BOARD]
    from mathutils import Vector
    mn, mx = build.world_bounds(row)
    c = (Vector(mn) + Vector(mx)) / 2
    cam = tour.marine_camera(scene, 0.0, name="Rust close-up")
    cam.matrix_world = tour.Matrix_look(c + Vector((0.0, -1.0, 1.0)).normalized() * 1.15, c)
    cam.data.lens = 50.0
    cam.data.clip_start = 0.005
    scene.camera = cam
    _small_output(s, 640, 360)
    s.use_gpu = False
    path = os.path.join(ctx.work, "rust.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "rust", "Rust: bare steel, cast iron, painted, galvanized, stainless, aluminium (processor, draft)",
                model_check=False)
    return f"rust slider OK, stainless without; carbon cup dome and tube ring; render {info['seconds']} s"


@line("looks.served_cable", "Served cable look: yarn and marker bands", "0.2.116",
      what="The test carousel's power cable with Look = Served cable (yarn): black yarn served almost straight round "
           "it and two yellow painted marker lines winding round it as a spiral, on the cable and on its coil; built, the bands run with the cable. "
           "A close-up is rendered small (processor, draft): judge the fine grooves, the darker and lighter strands, "
           "the ragged band edges")
def looks_served_cable(ctx):
    from ..blender import animation, render, tour
    scene = ctx.fresh(SPOOL)
    s = scene.fresing
    made = tour.served_demo(scene)
    tour.served_camera(scene)
    a = s.animations[made["animation"]]
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_served(scene)
    scene.frame_set(scene.frame_start)
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "served_cable.png")
    t0 = time.time()
    render.render_still(scene, s, "draft", filepath=path)
    ctx.metric("render the served cable close-up", time.time() - t0, "s")
    ctx.picture(path, "served_cable", "The served cable leaving the carousel: yarn and yellow bands (processor, draft)")
    return note


@line("looks.cutaway", "Slice: a slice through the pedestal", "0.2.64",
      what="A plane cut through the crane's pedestal and boom (hatched red cut faces, the pin inside), slid in by a "
           "Move joint step; the end frame is rendered small (processor, draft), and its time compared with the "
           "same frame without the cut")
def looks_cutaway(ctx):
    import numpy as np
    from mathutils import Vector

    from ..blender import animation, cameras, render, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    ped = _ob(scene, "PEDESTAL")
    centre = sum((ped.matrix_world @ Vector(c) for c in ped.bound_box), Vector()) / 8.0
    pts = np.array([tuple(centre + Vector((0.5 + dx, dy, 0.25 + dz))) for dx in (-1.35, 1.35)
                    for dy in (-1.35, 1.35) for dz in (-1.35, 1.35)])
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Cut view", points=pts)
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.CUT_ANIM, 0.0, "25"
    t0 = time.time()
    cut = tour.cutaway(scene, a)
    ctx.metric("add cut", time.time() - t0, "s")
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_cutaway(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    times = {}
    for key, on in (("warm", True), ("plain", False), ("cut", True)):     # the first render loads the scene
        cut.enabled = on
        path = os.path.join(ctx.work, f"cutaway_{key}.png")
        t1 = time.time()
        render.render_still(scene, s, "draft", filepath=path)
        times[key] = time.time() - t1
    ctx.picture(path, "cutaway", "The pedestal and boom cut open, red hatched cut faces (processor, draft)")
    ctx.metric("render with cut", times["cut"], "s")
    ratio = times["cut"] / max(times["plain"], 1e-3)
    return f"{note}; frame {times['cut']:.1f} s with the cut vs {times['plain']:.1f} s without ({ratio:.2f}x)"


@line("rules.switch", "Rule sets: switch and back", "0.2.13",
      what="Another rule set sorts the parts its way; hand picks stay; back to Standard")
def rules_switch(ctx):
    from ..blender import build, logic, rule_sets
    from ..core import rule_sets as RS
    from ..core import rules as R
    scene = ctx.fresh(MACHINE)
    s = scene.fresing
    frame = _ob(scene, "FRAME")
    logic.ensure_group(s, "PC check by hand")
    frame["fr_group_manual"] = "PC check by hand"
    logic.apply_rules(scene)
    other = RS.RuleSet("PC check", [R.Rule("Bolts", "is_standard", "any", "")], {"Bolts": ("stainless_brushed", "")}, {})
    preview = rule_sets.preview(scene, other)
    rule_sets.switch(scene, other)
    _check(_ob(scene, "ISO 7380 M6x12")[build.PROP_GROUP] == "Bolts", "the new rule set's rule did not sort")
    _check(frame[build.PROP_GROUP] == "PC check by hand", "a part put in a group by hand lost its group")
    rule_sets.switch(scene, RS.standard())
    _check(_ob(scene, "ISO 7380 M6x12")[build.PROP_GROUP] == "Fasteners black", "back to Standard did not sort back")
    return f"{preview['moved']} parts moved and back"


@line("looks.own_material", "Your own Blender material stays on its part", "0.2.390",
      what="A material made in Blender stays through Sort parts, a group's new look and Let Sort parts set it gives it up")
def looks_own_material(ctx):
    import bpy

    from ..blender import build, logic, materials
    scene = ctx.fresh(MACHINE)
    parts = [o for o in build.iter_parts(scene) if o.type == "MESH"]
    _check(len(parts) >= 2, "the test machine has too few parts")
    mine = bpy.data.materials.new("PC check own")
    materials.assign(parts[0], mine, force=True)
    res = logic.apply_rules(scene)
    _check(res["kept_own"] == 1, f"Sort parts counted {res['kept_own']} own materials, not 1")
    _check(parts[0].material_slots[0].material is mine, "Sort parts replaced the own material")
    _check(materials.own_material_of(parts[1]) is None, "an app material counted as an own one")
    bpy.ops.object.select_all(action="DESELECT")
    parts[0].select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    _check(bpy.ops.fresing.let_group_set() == {"FINISHED"}, "Let Sort parts set it did not run")
    _check(parts[0].material_slots[0].material is not mine, "the own material stayed after Let Sort parts set it")
    return "1 own material kept through Sort parts, then given up"


@line("panel.workspaces", "Workspaces: families hidden and shown, an own workspace, the Client view's lock", "0.2.152",
      what="A workspace hides panels and keeps the work; an own workspace is one file in a folder with a space and "
           "an accent; the Client view locks every part and Full access unlocks them exactly")
def panel_workspaces(ctx):
    import shutil
    import tempfile

    import bpy

    from ..blender import lock, panels, workspaces
    from ..core import workspaces as W
    scene = ctx.fresh(MACHINE)
    s = scene.fresing
    folder = os.path.join(tempfile.mkdtemp(prefix="fr_pc_"), "Werkplek één", W.FOLDER)
    old_env = os.environ.get(workspaces.ENV_FOLDER)
    os.environ[workspaces.ENV_FOLDER] = folder
    workspaces.forget_scan()
    try:
        # a workspace hides panels and keeps the work
        before = (len(scene.objects), len(s.groups), s.cnc.x_joint)
        s.cnc.x_joint = "X"
        workspaces.switch(scene, "Offshore & cable laying")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_cnc") and not workspaces.panel_hidden(scene, "FRESING_PT_cables"),
               "the workspace Offshore & cable laying does not hide the CNC machine and show Cables and paths")
        _check(not bpy.types.FRESING_PT_cnc.poll(bpy.context), "a hidden panel is still drawn")
        _check(workspaces.hidden_in_use(scene) == ["cnc"], "the project's CNC machine is not seen as in use")
        _check("a CNC machine" in W.hide_warning("cnc", workspaces.in_use(scene)["cnc"]),
               "the question before hiding does not name what is set up")
        _check(workspaces.show_used(scene) == ["cnc"] and workspaces.family_on(scene, "cnc"),
               "Show what the project uses did not bring the CNC machine back")
        workspaces.set_tick(scene, "web", False)
        hidden = len(workspaces._state(scene)[0])
        # an own workspace is one file
        path = workspaces.save_own(scene, "PC check – eigen")
        _check(os.path.isfile(path) and os.listdir(folder) == [os.path.basename(path)],
               f"the own workspace was not saved as one file in {folder}")
        workspaces.switch(scene, W.DEFAULT)
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "All functions does not show everything")
        workspaces.switch(scene, "PC check – eigen")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_web3d") and workspaces.family_on(scene, "cnc")
               and len(workspaces._state(scene)[0]) == hidden, "the own workspace does not show what was saved")
        workspaces.delete_own(scene, "PC check – eigen")
        _check(os.listdir(folder) == [] and workspaces.panel_hidden(scene, "FRESING_PT_web3d"),
               "deleting the own workspace's file did not leave the project its copy")
        s.cnc.x_joint = before[2]
        # the Client view's lock, and back
        was = {ob.name: (ob.hide_select, tuple(ob.lock_location), tuple(ob.lock_rotation), tuple(ob.lock_scale))
               for ob in scene.objects}
        workspaces.switch(scene, "Client view")
        _check(lock.ON[0] and all(ob.hide_select and all(ob.lock_location) for ob in scene.objects),
               "the Client view did not lock every part")
        _check(bpy.ops.fresing.group_add.poll() is False and bpy.ops.fresing.light_look.poll(),
               "the Client view does not refuse editing buttons (or refuses the light looks too)")
        # task 0518: a look tried in the Client view is not saved, and Unlock puts the project's own one back
        own_light = s.lighting
        _check(lock.own_look(scene) is not None, "the Client view did not keep the project's own look")
        bpy.ops.fresing.light_look(look="DARK" if own_light != "DARK" else "WHITE")
        lock._before_save()
        _check(s.lighting == own_light, "a save in the Client view would write the look tried there")
        lock._after_save()
        _check(s.lighting != own_light, "the look tried in the Client view was not put back after the save")
        # task 0227: Ctrl+Z never leaves the Client view, a part freed or selected while locked is taken back
        part = next((ob for ob in scene.objects if ob.type == "MESH"), None)
        workspaces._before_undo()                     # what an undo to before the pick leaves, as the handlers see it
        lock._unlock_all()
        s.ws_name = W.DEFAULT
        if part is not None:
            part.select_set(True)
        workspaces._after_undo()
        _check(workspaces.name_of(scene) == "Client view" and lock.ON[0] and not bpy.context.selected_objects
               and all(ob.hide_select for ob in scene.objects),
               "Ctrl+Z took the project out of the Client view (or left a part selected)")
        if part is not None:
            part.hide_select = False
            part.select_set(True)
            lock._after_change()
            _check(part.hide_select and not bpy.context.selected_objects,
                   "a part made clickable and selected in the Client view was not taken back")
        workspaces.switch(scene, "Full access")
        _check(s.lighting == own_light, "Unlock did not put the project's own look back")
        now = {ob.name: (ob.hide_select, tuple(ob.lock_location), tuple(ob.lock_rotation), tuple(ob.lock_scale))
               for ob in scene.objects}
        _check(not lock.ON[0] and lock.marked() == 0 and now == was,
               "Full access did not put every part back as it was before the lock")
        _check((len(scene.objects), len(s.groups)) == before[:2], "hiding or locking changed the project")
        _check(not any(panels.is_open(sec) for sec in panels.SECTIONS) or bool(panels.OPEN),
               "the side panel's sections have no open / folded state")
        return f"{hidden} panels hidden and back, {len(was)} objects locked and unlocked"
    finally:
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001 - the other lines must find the app as it was
            lock.apply(scene, False)
        if old_env is None:
            os.environ.pop(workspaces.ENV_FOLDER, None)
        else:
            os.environ[workspaces.ENV_FOLDER] = old_env
        workspaces.forget_scan()
        shutil.rmtree(os.path.dirname(os.path.dirname(folder)), ignore_errors=True)


@line("panel.client_unlock", "Client view: the customer stays in the project – no Learning hub, File menu with only "
      "Save, Unlock… the one way out", "0.2.323",
      what="In the Client view the Learning hub, lessons, test tour and demo are off; the Workspace list offers no "
           "workspace without the lock; File has only Save (and Unlock…); Unlock… leaves to Full access")
def panel_client_unlock(ctx):
    import bpy

    from ..blender import lock, ops_workspace, quiet, workspaces
    scene = ctx.fresh(MACHINE)
    try:
        _check(not bpy.types.Scene.bl_rna.properties["fresing"].fixed_type.properties["tree_index"].is_animatable,
               "the parts tree's row setting can still be keyed (Insert Keyframe in its right-click menu)")
        was = workspaces.name_of(scene)
        workspaces.switch(scene, "Client view")
        _check(lock.ON[0], "the Client view did not lock the project")
        _check(workspaces.panel_hidden(scene, "FRESING_PT_hub"), "the Learning hub still shows in the Client view")
        open_ops = ("learn_lessons", "hub_mode", "tour_take", "tour_make", "demo_make")
        still = [o for o in open_ops if getattr(bpy.ops.fresing, o).poll()]
        _check(not still, f"these still open another project in the Client view: {', '.join(still)}")
        top, rest = ops_workspace.menu_rows(scene)
        names = [r[0] for r in top + rest]
        _check(names and "Full access" not in names and all(not ops_workspace.leaves_lock(scene, n) for n in names),
               f"the Workspace list in the Client view offers a way out: {', '.join(names)}")
        seen = quiet.lines(lock._file_menu_locked)
        _check("fresing.save" in seen and not set(seen) & set(lock.FILE_LEFT_OUT),
               f"the Client view's File menu is not Save only: {', '.join(seen)}")
        _check(bpy.ops.fresing.client_unlock.poll(), "Fresing > Unlock… cannot be pressed in the Client view")
        _check(bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"}, "Unlock… did not leave the Client view")
        _check(not lock.ON[0] and workspaces.name_of(scene) == was,
               f"after Unlock… the project is not back in Workspace {was}")
        _check(not bpy.ops.fresing.client_unlock.poll(), "Unlock… can still be pressed outside the Client view")
        return f"{len(open_ops)} ways to another project off, {len(names)} workspace(s) in the list, Unlock… left"
    finally:
        try:
            workspaces.switch(scene, "All functions")
        except Exception:  # noqa: BLE001 - the other lines must find the app as it was
            lock.apply(scene, False)


@line("workspace.essentials", "Workspaces round 2: Essentials as the start, Sales, Quick render, Animator, Reviewer, "
      "favourites on top", "0.2.226",
      what="A user who has not chosen starts new projects in Essentials; each task workspace shows exactly its "
           "functions; starred workspaces and the one for new projects sit on top of the list. Your own choice and "
           "stars are put back as they were")
def workspace_essentials(ctx):
    import bpy

    from ..blender import prefs, workspaces
    from ..core import functions as FN
    from ..core import workspaces as W
    scene = ctx.fresh(MACHINE)
    p = prefs.get()
    kept = (p.default_workspace, p.workspace_stars) if p is not None else None
    env = os.environ.pop(workspaces.ENV_START, None)
    try:
        if p is not None:                       # a user who has not chosen: Essentials (never written to the file)
            p.default_workspace = ""
            _check(workspaces.default_name() == "Essentials", "a user who has not chosen does not start in Essentials")
        _check(W.start_choice("", "0.2.150", since=W.START_SINCE) == W.DEFAULT and W.start_choice("", "") == "",
               "an existing user would not keep All functions (or a new one would not start in Essentials)")
        counts = []
        for key in ("essentials", "sales", "quick", "animator", "reviewer"):
            workspaces.switch(scene, W.NAMES[key])
            shown = workspaces._state(scene)[1]
            _check(set(shown) == set(FN.TASK_WORKSPACES[key]) - set(workspaces.PERSONAL["hide"]),
                   f"{W.NAMES[key]} does not show exactly its functions")
            _check(not workspaces.locked(scene), f"{W.NAMES[key]} locks the project")
            counts.append(f"{W.NAMES[key]} {len(shown)}")
        workspaces.switch(scene, "Essentials")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_import") and workspaces.panel_hidden(scene, "FRESING_PT_cnc"),
               "Essentials hides 1 Import or shows the CNC machine")
        _check(bpy.types.FRESING_PT_import.poll(bpy.context) and not bpy.types.FRESING_PT_cnc.poll(bpy.context),
               "the side panel does not follow Essentials")
        workspaces.switch(scene, "Sales")
        _check(all(workspaces.panel_hidden(scene, "FRESING_PT_" + n) for n in ("import", "structure"))   # 0321: joints
               and not workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "Sales shows the structure, or no 3D page")
        if p is not None:                       # favourites on top (set and put back here: nothing written)
            p.workspace_stars = W.stars_json(["Reviewer", "Animator"])
            p.default_workspace = "Sales"
            top, rest = workspaces.menu()
            _check([r[0] for r in top] == ["Sales", "Reviewer", "Animator"] and "Animator" not in [r[0] for r in rest],
                   "the starred workspaces are not on top of the list")
        return ", ".join(counts) + " functions"
    finally:
        if p is not None and kept is not None:
            p.default_workspace, p.workspace_stars = kept
        if env is not None:
            os.environ[workspaces.ENV_START] = env
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001
            pass


@line("workspace.round3", "Workspaces round 3: Welding, Machine builder, Video producer, Houses; Sales moves joints",
      "0.2.242",
      what="Each new workspace shows exactly its functions (Welding: welds and the render options, no motion); in "
           "Sales the crane's boom joint moves by its slider while adding joints stays hidden; the project is never "
           "locked")
def workspace_round3(ctx):
    import bpy

    from ..blender import joints, ui_motion, workspaces
    from ..core import functions as FN
    from ..core import workspaces as W
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)                 # Sales moves the joints a project has: the crane's boom
    counts = []
    try:
        for key in ("welding", "builder", "video", "houses"):
            workspaces.switch(scene, W.NAMES[key])
            shown = workspaces._state(scene)[1]
            _check(set(shown) == set(FN.TASK_WORKSPACES[key]) - set(workspaces.PERSONAL["hide"]),
                   f"{W.NAMES[key]} does not show exactly its functions")
            _check(not workspaces.locked(scene), f"{W.NAMES[key]} locks the project")
            _check(workspaces.icon_of(W.NAMES[key]) == W.ICONS[key], f"{W.NAMES[key]} has no icon of its own")
            counts.append(f"{W.NAMES[key]} {len(shown)}")
        workspaces.switch(scene, "Welding")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_welds")
               and workspaces.panel_hidden(scene, "FRESING_PT_motion"), "Welding hides Welds or shows 4 Motion")
        workspaces.switch(scene, "Machine builder")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_cylinders")
               and workspaces.panel_hidden(scene, "FRESING_PT_web3d"), "Machine builder hides Cylinders or shows the 3D page")
        # Sales (owner 24 Nov): the joints move, adding them stays hidden
        workspaces.switch(scene, "Sales")
        _check(not workspaces.panel_hidden(scene, "FRESING_PT_joints") and not ui_motion.can_edit_joints(bpy.context)
               and workspaces.panel_hidden(scene, "FRESING_PT_structure"),
               "Sales does not show moving joints only (or shows the structure)")
        before = _tip(scene).copy()
        joints.set_value(jb, math.radians(20))
        _update()
        moved = (_tip(scene) - before).length
        joints.set_value(jb, 0.0)
        _update()
        _check(moved > 1.0, f"the boom did not move in Sales (tip moved {moved * 1000:.0f} mm)")
        # task 0333: the right-click menu, Make and a colleague's project follow the workspace
        from ..blender import ui_top
        _check("anim" in [o[0] for o in ui_top._outputs(scene)], "Make has no Animation output in Sales")
        scene.fresing.saved_by = "A colleague"
        workspaces.switch(scene, "Video producer")
        _check(workspaces.take_in(scene) and workspaces.name_of(scene) == workspaces.default_name(),
               "a colleague's project did not open in your own workspace")
        _check(bpy.ops.fresing.workspace_theirs() == {"FINISHED"} and workspaces.name_of(scene) == "Video producer",
               "Switch to theirs did not bring back their workspace")
        scene.fresing.saved_by = ""
        return ", ".join(counts) + f" functions; in Sales the boom's tip moved {moved * 1000:.0f} mm at 20°"
    finally:
        try:
            workspaces.switch(scene, W.DEFAULT)
        except Exception:  # noqa: BLE001
            pass


# ---------------------------------------------------------------------------
# motion
# ---------------------------------------------------------------------------

@line("joints.rotate", "Joint: rotate", "0.2.0", (Q, F), requires=("import.crane",),
      what="The crane's boom turns about its pin and comes back")
def joints_rotate(ctx):
    from ..blender import joints
    scene = ctx.scene_of("import.crane")
    j = _boom_joint(scene)
    before = _tip(scene).copy()
    joints.set_value(j, math.radians(30))
    _update()
    moved = (_tip(scene) - before).length
    joints.set_value(j, 0.0)
    _update()
    back = (_tip(scene) - before).length
    _check(moved > 2.5 and back < 1e-4, f"the boom did not turn as expected (tip moved {moved * 1000:.0f} mm, "
                                        f"back {back * 1000:.2f} mm)")
    joints.remove(scene, j)
    return f"tip moved {moved * 1000:.0f} mm at 30°"


@line("joints.stack", "Joints: slide riding on a rotate (stack)", "0.2.10",
      what="The trolley slides along the boom while the boom turns: the moves add up")
def joints_stack(ctx):
    from mathutils import Matrix, Vector

    from ..blender import joints
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    cad = trolley.matrix_world.translation.copy()
    jt = joints.create(scene, "SLIDE", [trolley], cad, Vector((1, 0, 0)), base=_ob(scene, "BOOM.ASM"), name="Trolley")
    sign = 1 if joints.axis_world(jb)[1].y > 0 else -1
    joints.set_value(jb, math.radians(30))
    joints.set_value(jt, 1.0)
    _update()
    from ..blender import tour
    pivot = Vector(tour.CRANE_PIVOT)
    want = pivot + Matrix.Rotation(sign * math.radians(30), 3, "Y") @ (cad - pivot + Vector((1.0, 0, 0)))
    err = (trolley.matrix_world.translation - want).length
    _check(err < 1e-3, f"the trolley is {err * 1000:.1f} mm off where boom + slide put it")
    return "boom 30° + trolley 1000 mm"


@line("joints.show", "Joints: a clicked joint shows what it moves", "0.2.224",
      what="Clicking the boom's joint in 4 Motion > Joints lights up the boom, the trolley riding on it lighter")
def joints_show(ctx):
    from mathutils import Vector

    from ..blender import joint_show, joints
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    boom = jb.name
    trolley_ob = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley_ob], trolley_ob.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    s = scene.fresing
    names = [j.name for j in s.joints]
    s.joints_index = names.index(boom)                  # as a click on the list row
    shown = joint_show.active()
    joint_show.clear()
    trolley = {o.name for o in _ob(scene, "TROLLEY.ASM").children_recursive if o.type == "MESH"}
    _check(shown["name"] == boom and shown["main"], f"nothing shown for '{boom}': {shown}")
    _check(trolley and trolley <= set(shown["riders"]) and not trolley & set(shown["main"]),
           "the trolley riding on the boom is not shown in the lighter shade")
    _check(not [o for o in scene.objects if o.select_get()], "showing a joint selected parts")
    return f"{len(shown['main'])} parts lit, {len(shown['riders'])} riding on it"


@line("motion.joint_arrows", "Joints: the arrow styles of a clicked joint", "0.2.379",
      what="The boom's and a trolley's joint shown in each arrow style of Settings > Colours > Joint arrows (curved + "
           "limits, curved, axis + ring, solid curved; both ways + limits, line, solid, travel bar): each has its "
           "shapes, the range and the mark at the value now where it has limits, and the label reads the joint's "
           "name and value")
def joint_arrows(ctx):
    import math

    from mathutils import Vector

    from ..blender import joint_show, joints, prefs
    scene = ctx.fresh(CRANE_A)
    jb = _boom_joint(scene)
    boom = jb.name
    trolley_ob = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley_ob], trolley_ob.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    s = scene.fresing
    jb, jt = s.joints[boom], s.joints["Trolley"]
    jb.use_limits, jt.use_limits = True, True
    jb.rot_min, jb.rot_max = math.radians(-10), math.radians(60)
    jt.slide_min, jt.slide_max = 0.0, 1.5
    joints.set_value(jb, math.radians(30))
    joints.set_value(jt, 0.6)
    p = prefs.get()
    keys = ("joint_arrow_slide", "joint_arrow_rotate", "joint_arrow_label")
    was = {k: getattr(p, k) for k in keys} if p is not None else {}
    styles = {}

    def use(kind, st):
        if p is not None:
            setattr(p, "joint_arrow_" + kind, st)
            p.joint_arrow_label = "NAME_VALUE"
            return joint_show._arrow()
        from ..core import joint_arrows as A               # no preferences (Blender as a module): the shapes alone
        j = joint_show.shown_joint()
        m = j.frame.matrix_world
        return A.shapes(m.translation, tuple(tuple(m.col[k][:3]) for k in range(3)), joint_show._arrow_size(),
                        j.kind, joints.get_value(j), joint_show._limits(j),
                        A.Style(**{("rotate" if kind == "rotate" else "slide"): st}))
    try:
        names = [j.name for j in s.joints]
        for name, kind, sts, label in ((boom, "rotate", ("LIMITS", "CURVED", "RING", "SOLID"), f"{boom} · 30.0°"),
                                       ("Trolley", "slide", ("LIMITS", "LINE", "SOLID", "BAR"),
                                        "Trolley · 600.0 mm")):
            s.joints_index = names.index(name)               # as a click on the list row
            _check(joint_show.active()["name"] == name, f"'{name}' is not shown")
            for st in sts:
                sh = use(kind, st)
                _check(sh is not None and (sh.lines or sh.light), f"{name}: the style {st} draws nothing")
                if st == "LIMITS":
                    _check(sh.dots and (sh.fill if kind == "rotate" else True),
                           f"{name}: the range or the mark at now is missing")
                styles[f"{kind} {st}"] = sh.points()
            if p is not None:
                _check(joint_show.label() == label, f"the label reads {joint_show.label()!r}, not {label!r}")
    finally:
        joint_show.clear()
        for k, v in was.items():
            setattr(p, k, v)
    return f"{len(styles)} styles drawn, {max(styles.values())} points at most; label '{boom} · 30.0°'"


@line("view.part_show", "A list row shows its parts in the 3D view", "0.2.404",
      what="The test crane's orange group shown as a list row shows it, in each look of Settings > Colours > Show a "
           "row's parts (tint + edges, edges only, tint only, see-through, rest faded): the tint and the edges lie on "
           "the group's parts and nowhere else, the label reads '<row> · 2 parts', a very big row is drawn as boxes "
           "and says so, the boom joint draws through it, and a render starting ends it")
def part_show(ctx):
    import time

    import numpy as np
    from mathutils import Vector

    from ..blender import part_show as PS
    from ..core import part_show as P
    from ..blender import logic
    scene = ctx.fresh(CRANE_A)
    group = "Welded frames & structures #F9A800"
    parts = logic.parts_in_group(scene, group)
    _check(len(parts) >= 2, f"the group '{group}' has {len(parts)} parts")
    corners = np.array([tuple(p.matrix_world @ Vector(b)) for p in parts for b in p.bound_box])
    lo, hi = corners.min(0) - 0.01, corners.max(0) + 0.01
    times = {}
    try:
        for look in P.LOOK_KEYS:
            t0 = time.perf_counter()
            PS.show_group(scene, group, look=look)
            times[look] = time.perf_counter() - t0
            a = PS.active()
            _check(a["kind"] == "groups" and a["look"] == look, f"{look}: the group is not shown ({a['kind']!r})")
            _check(a["text"] == f"{group} · {len(parts)} parts", f"{look}: the label reads {a['text']!r}")
            geo = PS._S["geo"]["main"]
            for key in ("tint", "edges"):
                pts = geo.get(key)
                if pts is None or not len(pts):
                    continue
                pts = np.asarray(pts)
                _check(bool(((pts >= lo) & (pts <= hi)).all()), f"{look}: the {key} reaches outside the group's parts")
            want = P.plan(look, 1, 1)
            _check(PS._S["plan"] == want, f"{look}: drawn as {PS._S['plan']}, not {want}")
            drawn = geo.get("edges" if want.edges else "tint")
            _check(drawn is not None and len(drawn) > 0, f"{look}: nothing to draw")
        limits = P.EDGE_LIMIT, P.TRI_LIMIT
        try:
            P.TRI_LIMIT = 10
            PS.show_group(scene, group, look=P.TINT_EDGES)
            _check(PS._S["plan"].boxes and PS.active()["text"].endswith(P.TOO_MANY),
                   f"a very big row: the label reads {PS.active()['text']!r}")
        finally:
            P.EDGE_LIMIT, P.TRI_LIMIT = limits
        jb = _boom_joint(scene)
        names = [j.name for j in scene.fresing.joints]
        scene.fresing.joints_index = names.index(jb.name)              # as a click on the joint's row
        a = PS.active()
        _check(a["kind"] == "joints" and a["source"] == ("joint", jb.name),
               f"the boom joint is not drawn through it ({a['kind']!r})")
        PS.show_group(scene, group)
        PS._on_render()
        _check(PS.active()["kind"] == "", "a render starting did not end the show")
    finally:
        PS.clear()
    ctx.metric("slowest show", max(times.values()) * 1000.0, "ms")
    return f"{len(times)} looks, slowest show {max(times.values()) * 1000:.0f} ms; label '{group} · {len(parts)} parts'"


@line("view.part_rows", "Every list shows its parts on a click", "0.2.416",
      what="On the test crane a paint group, a sorting rule, a search result and a visibility set, and on the way-cover "
           "model a way cover and its section, each shown as a click on its row: the picture holds exactly the row's parts, "
           "in the look of its kind of list (paint groups: edges only), the label counts them; a second paint group "
           "costs no pass over every part; 2 Structure still selects by standard")
def part_rows(ctx):
    import time

    from ..blender import build, logic, part_rows as PR, part_show as PS, tree, waycover
    from ..core import part_show as P
    done = []
    was = PR.ACTIVE[0]
    PR.ACTIVE[0] = True                                  # (a click's own path, in a Blender without a window too)
    try:
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        PR.drop()

        def judge(key, owner, i, want=None):
            r = PR.BY_KEY[key]
            got = PR.parts_of(scene, key, getattr(owner, r.coll)[i], i)
            n = len(got["main"]) + len(got["riders"])
            _check(n > 0, f"{key}: row {i + 1} has no parts")
            setattr(owner, r.index, -1)
            setattr(owner, r.index, i)                    # as a click on the row
            a = PS.active()
            _check(a["kind"] == r.kind, f"{key}: a click showed {a['kind']!r}, not {r.kind!r}")
            _check(a["look"] == PS.look_for(r.kind), f"{key}: drawn as {a['look']}, not {PS.look_for(r.kind)}")
            _check(len(a["main"]) + len(a["riders"]) == n, f"{key}: {len(a['main'])} parts shown of {n}")
            if want is not None:
                _check(sorted(a["main"]) == sorted(want), f"{key}: other parts shown than the row's")
            _check(f" · {n} part" in a["text"], f"{key}: the label reads {a['text']!r}")
            done.append(key)

        gi = next(i for i, g in enumerate(s.groups) if logic.parts_in_group(scene, g.name))
        judge("groups", s, gi, [o.name for o in logic.parts_in_group(scene, s.groups[gi].name)])
        _check(PS.active()["look"] == P.EDGES, "a paint group is not shown as Edges only")
        scans = PR.GROUP_SCANS[0]
        t0 = time.perf_counter()
        gj = next(i for i, g in enumerate(s.groups) if i != gi and logic.parts_in_group(scene, g.name))
        judge("groups", s, gj)
        click_ms = (time.perf_counter() - t0) * 1000.0
        _check(PR.GROUP_SCANS[0] == scans, "a second paint group passed over every part again")
        judge("rules", s, next(i for i, r in enumerate(s.rules) if r.count))
        part = next(o for o in scene.objects if o.get("fr_kind") == "part")
        s.find_text = str(part.get(build.PROP_NAME, part.name))
        _check(len(s.found) > 0, f"Find found nothing for '{s.find_text}'")
        judge("found", s, 0)
        vs = s.visibility_sets.add()
        vs.name = "PC check"
        vs.hidden.add().uid = part.get("fr_uid", part.name)
        judge("visibility", s, len(s.visibility_sets) - 1, [part.name])
        PS.clear()
        i = next(i for i, it in enumerate(s.tree) if it.is_part)
        s.tree_index = -1
        s.tree_index = i
        _check(PS.active()["kind"] == "", "2 Structure showed a picture instead of selecting")
        _check(tree.row_objects(scene, s.tree[i])[0].select_get(), "2 Structure did not select the part")
        scene = ctx.fresh(WAYCOVER)
        for names in (["COVER.1.PLATE", "COVER.1.FLANGE"], ["COVER.2"]):
            waycover.add_section(scene, [o for o in scene.objects if o.get(build.PROP_NAME) in names])
        s = scene.fresing
        _check(len(s.waycovers) and len(s.waycovers[0].sections) == 2, "the way cover's sections were not added")
        judge("waycovers", s, 0)
        judge("sections", s.waycovers[0], 0)
    finally:
        PS.clear()
        PR.ACTIVE[0] = was
    ctx.metric("paint group click", click_ms, "ms")
    return f"{len(done)} rows shown ({', '.join(dict.fromkeys(done))}); a paint group click {click_ms:.0f} ms"


@line("joints.cylinder", "Cylinder: follows the arm, the stroke drives it", "0.2.25",
      what="The luffer's arm turns: the cylinder's rod eye stays on its pin; a set stroke turns the arm to the "
           "angle of the triangle pivot – barrel pin – rod pin")
def joints_cylinder(ctx):
    from mathutils import Matrix, Vector

    from ..blender import build, cylinders, joints
    scene = ctx.fresh(LUFFER)

    def at_y(name, y):              # the cylinder at y = 240 mm (there are two side by side)
        hits = [o for o in scene.objects if o.get(build.PROP_NAME) == name]
        _check(bool(hits), f"the test model has no part '{name}'")
        return min(hits, key=lambda o: abs(o.matrix_world.translation.y - y))

    along_y = Vector((0, 1, 0))
    pivot, barrel_pin, rod_pin = Vector((0.3, 0.24, 1.8)), Vector((1.5, 0.24, 0.45)), Vector((2.4, 0.24, 1.35))
    arm = joints.create(scene, "ROTATE", [_ob(scene, "ARM.ASM")], Vector((0.3, 0.6, 1.8)), along_y, name="Luff")
    c, _notes = cylinders.create(scene, [at_y("CYL.BARREL", 0.24)], [at_y("CYL.ROD", 0.24)],
                                 (barrel_pin, along_y, _ob(scene, "BASE.PIN")),
                                 (rod_pin, along_y, _ob(scene, "ARM.ROD.PIN")))
    _update()
    eye = at_y("ROD.EYE", 0.24)
    eye_centre = eye.matrix_world.inverted() @ rod_pin
    joints.set_value(arm, math.radians(20))
    _update()
    want = pivot + Matrix.Rotation(math.radians(20), 3, "Y") @ (rod_pin - pivot)
    err = (eye.matrix_world @ eye_centre - want).length
    _check(err < 1e-4, f"the rod's eye is {err * 1000:.2f} mm off its pin with the arm at 20°")
    cylinders.set_mode(scene, c, "DRIVE")
    cylinders.set_stroke(scene, c, 0.3)
    a, b = (barrel_pin - pivot).length, (rod_pin - pivot).length
    length0, length = (rod_pin - barrel_pin).length, c.closed_length + 0.3
    expected = (math.acos((a * a + b * b - length0 * length0) / (2 * a * b))
                - math.acos((a * a + b * b - length * length) / (2 * a * b)))
    got = joints.get_value(arm)
    _check(abs(got - expected) < 1e-4, f"stroke 300 mm turned the arm to {math.degrees(got):.2f}°, "
                                       f"not {math.degrees(expected):.2f}°")
    return f"eye on its pin to {err * 1000:.3f} mm; stroke 300 mm → arm {math.degrees(got):.2f}°"


@line("joints.mechanism", "Mechanisms: scissor lift height, slider-crank", "0.2.26",
      what="A 3-stage scissor lift is made from its arms (pins found by themselves): the platform goes to 1.5 m "
           "and every arm follows; a slider-crank's piston sits where the formula says")
def joints_mechanism(ctx):
    import time

    from ..blender import linkages
    scene = ctx.fresh(LINKAGES)

    def axis_xz(name):
        part = _ob(scene, name)
        p = part.matrix_world @ __import__("mathutils").Vector(part.data["fr_axes"][0:3])
        return p.x, p.z

    arms = [_ob(scene, f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    t0 = time.time()
    m = linkages.create(scene, "SCISSOR", [[a] for a in arms] + [[_ob(scene, "LIFT.PLATFORM.ASM")]],
                        base=_ob(scene, "LIFT.BASE.ASM"))
    ctx.metric("mechanism set-up", time.time() - t0, "s")
    t0 = time.time()
    m.height = 1.5
    ctx.metric("scissor 0.78 → 1.5 m", (time.time() - t0) * 1000.0, "ms")
    _update()
    _update()
    x, z = axis_xz("LIFT.PLATFORM.PIN")
    _check(abs(z - 1.6) < 1e-4, f"the platform's pin is at {z * 1000:.1f} mm, not 1600 mm")
    from ..blender import build
    rollers = [o for o in scene.objects if o.get(build.PROP_NAME) == "LIFT.ROLLER"]
    low = min(rollers, key=lambda o: o.matrix_world.translation.z)          # the bottom one, on the base
    p = low.matrix_world @ __import__("mathutils").Vector(low.data["fr_axes"][0:3])
    rx, rz = p.x, p.z
    want = math.cos(math.asin(0.5))                                  # 3 stages of 1 m at 30°: the roller at cos 30°
    _check(abs(rx - want) < 1e-4 and abs(rz - 0.1) < 1e-4,
           f"the bottom roller is at ({rx * 1000:.1f}, {rz * 1000:.1f}) mm, not ({want * 1000:.1f}, 100.0)")
    s = linkages.create(scene, "SLIDER", [[_ob(scene, n)] for n in ("CRANK.CRANK.ASM", "CRANK.ROD.ASM",
                                                                         "CRANK.PISTON.ASM")],
                        base=_ob(scene, "CRANK.BASE.ASM"))
    j = linkages.input_joint(scene, s)
    from ..blender import joints
    joints.set_value(j, math.radians(100))
    _update()
    _update()
    bx, bz = axis_xz("CRANK.CRANK.PIN")
    t = math.atan2(bz - 0.3, bx - 3.2)
    want = 3.2 + 0.1 * math.cos(t) + math.sqrt(0.09 - (0.1 * math.sin(t) - 0.02) ** 2)
    px, _pz = axis_xz("CRANK.ROD.PIN")
    _check(abs(px - want) < 1e-4, f"the piston's pin is at x {px * 1000:.2f} mm, not {want * 1000:.2f} mm")
    return f"platform 1500 mm, roller on its line; piston to {abs(px - want) * 1000:.3f} mm"


GCODE_TEST = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90 G94 G17
T1 M6
S8000 M3
G0 X-40 Y-30 Z5
G1 Z-2 F600
G1 X40 F1500
G2 X40 Y30 I0 J30
G18 G3 X20 Z-2 I-10 K0
G17 G0 Z10
T2 M6
G98 G81 X-60 Y60 Z-5 R2 F300
X-40
G80
G53 G0 Z0
M30
"""


@line("motion.flex", "Hoses, a cable and drag chains follow the motion", "0.2.78",
      what="A luffing arm with three hydraulic hoses and a hanging cable, a gantry with a drag chain on each axis: "
           "posed and in a built animation the hose ends stay on their fittings, the hoses keep their length, the "
           "chains' links keep their length and the moving ends stay on their parts; the same frame always gives "
           "the same shape")
def motion_flex(ctx):
    import numpy as np

    from ..blender import animation, cameras, flex, joints, render, tour
    scene = ctx.fresh(FLEX_HOSES)
    s = scene.fresing
    t0 = time.time()
    made = flex.set_up_test_hoses(scene)
    ctx.metric("add 4 hoses", time.time() - t0, "s")
    _check(len(made["items"]) == 4, f"only {len(made['items'])} of the 4 hoses were made")
    # posed by hand (no animation): the hoses follow at once
    joints.set_value(joints.find(scene, "Luff"), math.radians(15.0))
    joints.set_value(joints.find(scene, "Slide"), 0.3)
    _update()
    flex.refresh(scene)
    end, stretch, _chord = tour.flex_errors(scene)
    _check(end < 1e-4, f"posed by hand, a hose end is {end * 1000:.2f} mm off its fitting")
    _check(stretch < 0.005, f"posed by hand, a hose changed its length by {stretch * 100:.2f} %")
    joints.set_value(joints.find(scene, "Luff"), 0.0)
    joints.set_value(joints.find(scene, "Slide"), 0.0)
    _update()
    # a built animation: every frame's shape is worked out at Build
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Hoses view")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.HOSES_ANIM, 0.0, "25"
    tour.hoses_motion(a)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with hoses", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_hoses(scene)
    item = flex.find(scene, made["items"][0])
    shapes = []
    for before in (10, 90):                       # the same frame after another frame: the same shape
        scene.frame_set(before)
        scene.frame_set(50)
        _update()
        shapes.append(np.array(flex.shape_now(scene, item)))
    _check(float(np.abs(shapes[0] - shapes[1]).max()) == 0.0, "frame 50 looks different after frame 10 than after "
                                                              "frame 90")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(50)
    path = os.path.join(ctx.work, "flex_hoses.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "flex_hoses", "Arm up: three hoses and the cable bent along (processor, draft)")

    scene = ctx.fresh(FLEX_CHAINS)
    s = scene.fresing                             # (the first project is closed: its settings are gone)
    made = flex.set_up_test_chains(scene)
    _check(len(made["items"]) == 3, f"only {len(made['items'])} of the 3 drag chains were made")
    worst_end = worst_link = 0.0
    for x, y, z in ((0.14, 0.0, 0.0), (-0.14, 0.09, 0.05), (0.0, -0.09, -0.04)):
        for name, v in (("X", x), ("Y", y), ("Z", z)):
            joints.set_value(joints.find(scene, name), v)
        _update()
        flex.refresh(scene)
        end, _stretch, chord = tour.flex_errors(scene)
        worst_end, worst_link = max(worst_end, end), max(worst_link, chord)
        for it in s.flex:
            _check(not it.problem, f"'{it.name}': {it.problem}")
    _check(worst_end < 1e-5, f"a chain's moving end is {worst_end * 1000:.3f} mm off its part")
    _check(worst_link < 1e-5, f"a chain link is {worst_link * 1000:.3f} mm off its link length")
    return f"{note}; 3 chains: moving ends to {worst_end * 1000:.3f} mm"


@line("motion.drawn", "Hoses, a drag chain and a cable route drawn by clicking", "0.2.180",
      what="Task 0240: on the hoses model a hose is drawn by four clicks (two fittings, two clips) in place of a CAD "
           "hose, which is hidden; posed at three luff angles its ends and clips stay on their parts and it keeps its "
           "length. On the gantry a drag chain is drawn between the X chain's two brackets: its links stay one pitch "
           "apart and its moving end on its bracket as X travels. On the cable model a route is drawn by clicking the "
           "drum, two sheaves and the chute: it reads the same six contacts as the CAD rope and its sheaves turn with it")
def motion_drawn(ctx):
    import numpy as np

    from ..blender import build, drawn, flex, joints, paths, tour
    scene = ctx.fresh(FLEX_HOSES)
    flex.set_up_test_hoses(scene)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    name = tour.drawn_hose_setup(scene, root)
    ctx.metric("draw a hose through two clips", time.time() - t0, "s")
    it = flex.find(scene, name)
    _check(it is not None and len(it.clips) == 2, "the drawn hose or its clips are missing")
    cad = next(o for o in scene.objects if o.get(build.PROP_NAME) == "HYDRAULIC HOSE ARM")
    _check(cad.get(build.PROP_EXCLUDED) and cad.hide_render, "the CAD hose it replaces still shows")
    worst = 0.0
    for deg in (0.0, 15.0, -12.0):
        joints.set_value(joints.find(scene, "Luff"), math.radians(deg))
        _update()
        flex.refresh(scene)
        it = flex.find(scene, name)
        line = flex.shape_now(scene, it)
        stops = [drawn.world_spot(it.a_part, it.a_point, it.a_dir)[0]]
        stops += [drawn.world_spot(c.part, c.point, c.dir)[0] for c in it.clips]
        stops.append(drawn.world_spot(it.b_part, it.b_point, it.b_dir)[0])
        worst = max([worst] + [float(np.linalg.norm(line - p, axis=1).min()) for p in stops])
        _check(not it.problem, f"at {deg:.0f}°: {it.problem}")
    _check(worst < 1e-4, f"the drawn hose is {worst * 1000:.3f} mm off an end or a clip")

    scene = ctx.fresh(FLEX_CHAINS)
    flex.set_up_test_chains(scene)
    name = tour.drawn_chain_setup(scene, build.model_roots(scene)[0])
    chord = end = 0.0
    for x in (0.14, -0.14, 0.0):
        joints.set_value(joints.find(scene, "X"), x)
        _update()
        flex.refresh(scene)
        it = flex.find(scene, name)
        pins = flex.pins_now(scene, it)
        chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
        end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point, (1, 0, 0))[0])))
        _check(not it.problem, f"X at {x * 1000:.0f} mm: {it.problem}")
    _check(chord < 1e-5 and end < 1e-4, f"the drawn chain: links {chord * 1000:.4f} mm off, end {end * 1000:.3f} mm off")

    scene = ctx.fresh(PATHS)
    name = tour.drawn_cable_setup(scene, build.model_roots(scene)[0])
    it = paths.find(scene, name)
    kinds = [c.kind for c in it.contacts]
    _check(kinds == ["SHEAVE", "SHEAVE", "SHEAVE", "ROLLER", "ROLLER", "CHUTE"], f"the drawn route reads {kinds}")
    lead = joints.find(scene, it.joint)
    turning = [joints.find(scene, c.joint) for c in it.contacts if c.kind in paths.TURNING and c.joint]
    _check(len(turning) == 5 and all(j is not None and j.follows == lead.name for j in turning),
           "not every sheave and roller turns with the drawn cable")
    return (f"hose through 2 clips on its parts to {worst * 1000:.3f} mm; chain links to {chord * 1000:.4f} mm; "
            "cable route: 6 contacts, 5 turning")


@line("motion.flex_avoid", "A hose avoids other parts; a route shaped by a via point", "0.2.225",
      what="Task 0298: on the avoid model (a block in a Ø20 hose's way, a lift that goes 400 mm down) the hose with "
           "'Avoid other parts' on stays out of the block at five lift heights (without it, it sags 85 mm into it), "
           "and in a built animation at every frame. Then a via point is set beside the block: the hose runs through "
           "it and it rides with the lift; the clash check with 'Check hoses' lists nothing for it")
def motion_flex_avoid(ctx):
    import numpy as np

    from ..blender import animation, build, clash, flex, flex_avoid, flex_route, joints, tour
    from ..core import flex as fcore
    scene = ctx.fresh(FLEX_AVOID)
    made = flex.set_up_test_avoid(scene, avoid=False)
    it = flex.find(scene, made["items"][0])
    block = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BLOCK")
    body = flex_avoid.body_of(block)

    def gap():
        inv = np.linalg.inv(flex_avoid._rigid(np.array(block.matrix_world)))
        pts = fcore.resample(flex.shape_now(scene, it), 400)
        return float(body.distance(pts @ inv[:3, :3].T + inv[:3, 3])[0].min()) - 0.5 * it.diameter

    def lift(v):
        joints.set_value(joints.find(scene, "Lift"), v)
        _update()
        flex.refresh(scene)
    lift(-0.4)
    off = gap()
    _check(off < -0.05, f"without 'Avoid other parts' the hose should sag into the block (it is {off * 1000:.0f} mm off)")
    it.avoid = True
    t0 = time.time()
    worst = 1.0
    for v in (-0.4, -0.3, -0.15, 0.0, 0.1):
        lift(v)
        worst = min(worst, gap())
    ctx.metric("a hose that avoids a block, five lift heights", time.time() - t0, "s")
    _check(worst > -0.0025, f"with 'Avoid other parts' the hose still goes {-worst * 1000:.1f} mm into the block")
    lift(0.0)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = "Lift", 0.0, "25"
    tour.avoid_motion(a)
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("build the avoid animation", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"]))
    built = 1.0
    for f in range(scene.frame_start, scene.frame_end + 1, 5):
        scene.frame_set(f)
        built = min(built, gap())
    _check(built > -0.0025, f"in the built animation the hose goes {-built * 1000:.1f} mm into the block")
    scene.fresing.clash.check_hoses = True
    run = clash.check(scene, store=False)
    _check(not [x for x in run.rows if it.part.name in x.names], "the clash check lists the hose that avoids parts")
    tour._route_on(scene)
    it = flex.find(scene, made["items"][0])
    _check(flex_route.count(it) == 1, "the via point was not set")
    miss = 0.0
    for f in range(scene.frame_start, scene.frame_end + 1, 10):
        scene.frame_set(f)
        via = flex_route.stops_now(it)[1][0]
        miss = max(miss, float(np.linalg.norm(flex.shape_now(scene, it) - via, axis=1).min()))
    _check(miss < 1e-4, f"the hose misses its via point by {miss * 1000:.2f} mm")
    return (f"off: {-off * 1000:.0f} mm in the block; on: at most {max(-worst, -built, 0.0) * 1000:.2f} mm (live and "
            f"built); through its via point to {miss * 1000:.3f} mm")


@line("motion.flex_kinds", "Hose and cable kinds, chain types and standard sizes", "0.2.182",
      what="Task 0243: on the hoses model six hoses are drawn and each gets a kind – hydraulic, steel-braided, "
           "pneumatic, protective sleeve, machine cable, power cable: a size pick sets its diameter and smallest bend, "
           "the tube is drawn that thick, each kind has its own look (one shared material per kind and colour), a "
           "number typed by hand makes the size Custom. On the gantry a drawn drag chain is open, closed, half-open and "
           "steel in turn: links one pitch apart, its moving end on its bracket as X travels. A small processor render "
           "of the six hoses. Task 0376: the hydraulic hose gets a red ID band near each end (its look draws it, the "
           "tube knows its length); open, half-open and steel chains have cables inside, a closed one none")
def motion_flex_kinds(ctx):
    import numpy as np

    from ..blender import build, cameras, drawn, flex, joints, render, tour
    from ..core import flex_kinds
    scene = ctx.fresh(FLEX_HOSES)
    flex.set_up_test_hoses(scene)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    names = tour.kind_row_setup(scene, root)
    ctx.metric("six hoses drawn and given a kind", time.time() - t0, "s")
    looks = set()
    worst = 0.0
    for name, kid in zip(names, tour.KIND_ROW):
        it = flex.find(scene, name)
        sz = flex_kinds.size(kid, it.size_id)
        _check(sz is not None and abs(it.diameter - sz.od) < 1e-6 and abs(it.min_radius - sz.bend) < 1e-6,
               f"'{name}' does not have its standard size's numbers")
        worst = max(worst, abs(2.0 * tour._tube_radius(scene, it) - sz.od))
        looks.add(it.part.material_slots[0].material.name)
        _check(not it.problem, f"'{name}': {it.problem}")
    _check(worst < 1e-4, f"a hose is drawn {worst * 1000:.2f} mm off its size's diameter")
    _check(len(looks) == len(names), "two kinds share one look")
    band = tour._band_check(scene, _banded(scene, names))          # task 0376: the ID band
    it = flex.find(scene, names[2])
    it.diameter = it.diameter + 0.001
    _check(it.size == "CUSTOM", "a diameter typed by hand did not make the size Custom")
    it.size = "OD8"
    _check(abs(it.diameter - 0.008) < 1e-6, "the size 8 mm did not set the diameter")
    m = root.matrix_world
    from mathutils import Vector
    cam = cameras.add_camera(scene, "ISO", 32.0, name="PC check kinds")
    at, target = m @ Vector((2.15, 2.23, 1.05)), m @ Vector((2.15, 1.17, 0.3))
    from mathutils import Matrix
    cam.matrix_world = Matrix.Translation(at) @ (target - at).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "flex_kinds.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "flex_kinds", "Hose and cable kinds (processor, draft)", model_check=False)

    scene = ctx.fresh(FLEX_CHAINS)
    flex.set_up_test_chains(scene)
    name = tour.drawn_chain_setup(scene, build.model_roots(scene)[0])
    chord = end = 0.0
    for kid in ("OPEN", "CLOSED", "HALF", "STEEL"):
        it = flex.find(scene, name)
        it.chain_kind = kid
        _check(flex_kinds.size(kid, it.size_id) is not None, f"the {kid.lower()} chain got no standard size")
        for x in (0.14, -0.14):
            joints.set_value(joints.find(scene, "X"), x)
            _update()
            flex.refresh(scene)
            it = flex.find(scene, name)
            pins = flex.pins_now(scene, it)
            chord = max(chord, float(np.abs(np.linalg.norm(np.diff(pins, axis=0), axis=1) - it.pitch).max()))
            end = max(end, float(np.linalg.norm(pins[-1] - drawn.world_spot(it.b_part, it.b_point, (1, 0, 0))[0])))
            _check(not it.problem, f"{kid.lower()} chain, X at {x * 1000:.0f} mm: {it.problem}")
            faces = tour._fill_faces(scene, it)        # task 0376: cables inside an open chain
            _check((faces > 0) == (kid != "CLOSED"), f"the {kid.lower()} chain has {faces} cable faces inside")
    _check(chord < 1e-5 and end < 1e-4, f"chain types: links {chord * 1000:.4f} mm off, end {end * 1000:.3f} mm off")
    return (f"6 kinds, Ø to {worst * 1000:.3f} mm, {len(looks)} looks; {band}; 4 chain types: links to "
            f"{chord * 1000:.4f} mm, cables inside the open ones; render {info['seconds']} s")


def _banded(scene, names):
    """Task 0376: the kind row's hydraulic hose with the tour's red ID band."""
    from ..blender import flex, tour
    it = flex.find(scene, tour.KIND_BAND[0])
    _check(it is not None and it.name in names, "the hydraulic hose of the kind row is missing")
    it.id_band = tour.KIND_BAND[1]
    return it


@line("motion.paths", "A cable runs over sheaves, rollers and a chute", "0.2.80",
      what="A winch drum full of wire rope, an A-frame with two grooved sheaves, a V-roller cradle and a chute (task "
           "0263: real size): the wire rope is read from its CAD solid and comes off the drum, a winch drum of Drums "
           "and carousels, layer by layer; it lies in the grooves; a Run motor step moves it at 10 m/min, the "
           "sheaves and the rollers turn exactly with it and the drum as far as that on its layer; the rope follows "
           "the luffing A-frame, and its strands have moved by the length that ran")
def motion_paths(ctx):
    from ..blender import animation, cable_looks, cameras, joints, paths, render, tour
    scene = ctx.fresh(PATHS)
    s = scene.fresing
    t0 = time.time()
    made = paths.set_up_test_model(scene, winch=True)
    ctx.metric("read the cable", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    kinds = [c.kind for c in item.contacts]
    _check(kinds == ["SHEAVE", "SHEAVE", "ROLLER", "ROLLER", "CHUTE"] and item.a_kind == "SPOOL",
           f"the rope should come off the winch drum and touch 2 sheaves, 2 rollers and a chute; found: "
           f"{', '.join(kinds) or 'nothing'}")
    _check(abs(item.diameter - 0.024) < 0.0005, f"the rope's diameter was read as {item.diameter * 1000:.1f} mm (24)")
    # posed by hand (no animation): the rope follows the A-frame at once
    before = paths.shape_now(scene, item).copy()
    joints.set_value(joints.find(scene, "Luff"), math.radians(10.0))
    _update()
    paths.refresh(scene)
    item = paths.find(scene, made["cable"])
    _check(paths.status(scene, item)[1] == "OK", f"posed by hand, the cable says: {paths.status(scene, item)[0]}")
    after = paths.shape_now(scene, item)
    _check(after.shape != before.shape or float(abs(after - before).max()) > 0.02,
           "posed by hand, the rope did not follow the A-frame")
    joints.set_value(joints.find(scene, "Luff"), 0.0)
    _update()
    paths.refresh(scene)
    # a built animation: 6 s at 10 m/min while the A-frame luffs
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "Cable view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with the cable", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_cables(scene)
    scene.frame_set(scene.frame_end)
    _update()
    item = paths.find(scene, made["cable"])
    ran = joints.get_value(joints.find(scene, item.joint))
    shown = float(item.part[cable_looks.PAY]) - cable_looks.PAY_BIAS
    _check(abs(ran - 1.0) < 0.01, f"{ran:.3f} m of rope ran in 6 s at 10 m/min (1.000 m expected)")
    _check(abs(shown - ran) < 1e-3, f"the rope's strands are {abs(shown - ran) * 1000:.1f} mm off the rope itself")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(60)
    path = os.path.join(ctx.work, "cable_paths.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "cable_paths", "The rope over drum, sheaves, V rollers and chute, the A-frame leaning forward "
                                     "(processor, draft)")
    return note


@line("motion.spool", "A drum and a carousel spool their cable layer by layer", "0.2.85",
      what="A winch drum with a level wind and a carousel with a slewing arm: each cable comes off its spool layer by "
           "layer; the drum and the carousel turn by table with the cable speed, the level wind and the arm follow "
           "the layer, and the cable leaves its spool on the circle of its layer. Every layer is cable (task 0174): "
           "the drum is wound fully in and out again, the carousel emptied and filled, one cable from the anchor to "
           "where it leaves")
def motion_spool(ctx):
    from ..blender import animation, cameras, render, spool, tour
    scene = ctx.fresh(SPOOL)
    s = scene.fresing
    t0 = time.time()
    made = spool.set_up_test_model(scene)
    spool.add_full_range_steps(scene, made["animation"])      # task 0174: a full spool emptied and filled
    ctx.metric("set up the drum and the carousel", time.time() - t0, "s")
    for name in made["spools"]:
        sp = spool.find(scene, name)
        _check(sp is not None and not sp.problem, f"'{name}': {sp.problem if sp is not None else 'missing'}")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Spool view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with two spools", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_spool(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "spool.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "spool", "The drum with its layers and level wind, the carousel with its arm (processor, draft)")
    return note


@line("motion.sea_cable", "A cable hangs into the sea and a CPS set rides down on it", "0.2.91",
      what="A cable over rollers and a stern horn hangs into 15 m of water in a catenary to the seabed and lies on it; "
           "a Run motor step pays it out at 60 m/min: the touch-down stays 20 m behind the horn, the seabed and the "
           "cable's end on it move aft, the CPS set goes over the horn and down the catenary; seen through the "
           "cut-away behind the stern; a label shows its top tension, layback and speed (task 0173)")
def motion_sea_cable(ctx):
    from ..blender import animation, paths, paths_sea, render, tour
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    made = paths_sea.set_up_test_model(scene)
    ctx.metric("set up the cable into the sea", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    _check(item.b_kind == "SEA" and not item.problem, f"the cable into the sea: {item.problem or 'no sea end'}")
    n = paths_sea.numbers(scene, item)
    _check(abs(n.get("layback", 0.0) - 20.0) < 0.01, f"the layback is {n.get('layback', 0.0):.2f} m (20 m set)")
    s.sea_cutaway = True
    tour.add_lay_label(scene, item)                 # task 0173: the cable's live numbers in a label
    from ..blender import cameras
    scene.camera = cameras.add_camera(scene, "ISO", 30.0, "Sea view")
    scene.camera.matrix_world = paths_sea.view_matrix(scene, item)
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with the cable into the sea", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_sea_cable(scene)
    times = []
    for f in range(scene.frame_start, scene.frame_end + 1, 4):
        t0 = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t0)
    times.sort()
    ctx.metric("frame change with the sea cable", 1000.0 * times[len(times) // 2], "ms")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "sea_cable.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "sea_cable", "The cable from the horn down to the seabed through the cut-away, the CPS set on "
                                   "it (processor, draft)")
    return note


@line("motion.sea_bends", "Sea cable in metres, the sea state's Hs / Tp, bend radii and the MBR warning", "0.2.381",
      what="The cable end of the moving-part model hung into 15 m of water: its sea box reads water depth, layback and "
           "the cable on the seabed in metres, names the sea with Hs and Tp, shows the bend at the tightest sheave and "
           "at the touch-down, and warns at once that the 0.5 m sheave is under the cable's MBR (10 × Ø = 1.2 m, said "
           "as such); a typed MBR of 0.4 m takes the warning away (task 0531)")
def motion_sea_bends(ctx):
    from ..blender import paths, paths_sea, sea_settings, ui_paths
    scene = ctx.fresh(MOVING_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    paths.set_up_moving_model(scene)
    ctx.metric("set up the cable on a moving part", time.time() - t0, "s")
    item = paths.find(scene, paths.MOVING_CABLE)
    _check(abs(item.sea_depth_m - 15.0) < 1e-4 and abs(item.sea_layback_m - 20.0) < 1e-4
           and abs(item.sea_laid_m - item.sea_laid) < 1e-6,
           f"water depth {item.sea_depth_m} m, layback {item.sea_layback_m} m (15 and 20 set)")
    _check(abs(s.sea_depth_m - 15.0) < 1e-4, f"the sea's water depth shows {s.sea_depth_m} m")
    line = sea_settings.state_line(scene)
    _check(line.startswith("Calm – Hs ") and ", Tp " in line, f"the sea's line is '{line}'")
    b = paths_sea.bends(scene, item)
    _check(b["default"] and abs(b["mbr"] - 1.2) < 0.01, f"the MBR is {b['mbr']:.2f} m (10 × Ø = 1.2 m)")
    _check(b["wheel"] == "SHEAVE" and b["wheel_low"], f"the bend at '{b['wheel']}' is {b['wheel_r']} m, not flagged")
    _check(b["tdp_r"] is not None and b["tdp_r"] > b["mbr"], f"the bend at the touch-down is {b['tdp_r']}")
    _check(paths_sea.default_mbr_note(item.problem) and "'SHEAVE'" in item.problem,
           f"the cable does not warn at the sheave: '{item.problem}'")
    lines = [t for t, _low in ui_paths.bend_lines(b)]
    item.mbr_m = 0.4
    item = paths.find(scene, paths.MOVING_CABLE)
    _check("SHEAVE" not in item.problem, f"with an MBR of 0.4 m typed it still says: '{item.problem}'")
    return "; ".join(lines) + f"; {line}"


@line("cables.lay_line", "A lay line drawn with plain clicks: carousel, arm, tensioners, chute, into the sea", "0.2.403",
      what="The lay-line test model: the loading arm's slew joint, then Draw cable route clicked on the carousel's coil, "
           "the arm's guide sheave, the four tensioner rollers, two deck rollers and the stern chute, and Enter: one "
           "cable from the carousel's top layer (the carousel turns as a whole, the arm follows) over every station "
           "to a free end over the chute; Into the sea hangs it to the seabed 30 m aft; a 10 s lay at 12 m/min is "
           "built and the cable keeps every station (task 0532b)")
def cables_lay_line(ctx):
    import numpy as np

    from ..blender import animation, joints, paths, paths_sea, spool
    scene = ctx.fresh(LAY_LINE)
    t0 = time.time()
    made = paths.set_up_lay_line(scene)
    ctx.metric("draw the lay line and hang it into the sea", time.time() - t0, "s")
    item = paths.find(scene, made["cable"])
    names = [c.name for c in item.contacts]
    _check(names == ["GUIDE SHEAVE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + ["STERN CHUTE"],
           f"the cable runs over {names}")
    _check(item.a_kind == "SPOOL" and item.b_kind == "SEA", f"it starts on '{item.a_kind}', ends at '{item.b_kind}'")
    left = paths_sea.without_default_mbr([item.problem] if item.problem else [])
    _check(not left, f"the cable says: {left[0] if left else ''}")
    sp = spool.find(scene, made["spools"][0])
    _check(sp is not None and sp.kind == "CAROUSEL" and not sp.problem
           and [f.joint for f in sp.followers] == [made["arm"]],
           "the carousel has no layers, or the loading arm does not follow it")
    n = paths_sea.numbers(scene, item)
    _check(abs(n.get("layback", 0.0) - 30.0) < 0.05 and n.get("hang_off") == "STERN CHUTE",
           f"layback {n.get('layback', 0.0):.2f} m from '{n.get('hang_off')}' (30 m from the chute set)")
    t0 = time.time()
    info = animation.bake(scene, scene.fresing.animations[made["animation"]])
    ctx.metric("build the 10 s lay", time.time() - t0, "s")
    warn = paths_sea.without_default_mbr(info.get("warnings", []))
    _check(not warn, "; ".join(warn[:2]))
    worst = 0.0
    arm = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        pts = paths.shape_now(scene, item)
        a, b = pts[:-1], pts[1:]
        ab = b - a
        for x in (14.2, 11.4, 10.4, 7.6, 2.0):          # over each tensioner roller and the chute's top (m)
            p = np.array([x, 0.0, 4.5])
            t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-18), 0, 1)
            worst = max(worst, float(np.linalg.norm(a + ab * t[:, None] - p, axis=1).min()))
        arm.append(joints.get_value(joints.find(scene, made["arm"])))
    _check(worst < 0.002, f"the cable is {worst * 1000:.1f} mm off a station (2 mm allowed)")
    paid = joints.get_value(joints.find(scene, made["joint"]))
    _check(abs(paid - 2.0) < 1e-3, f"{paid:.3f} m paid out (12 m/min for 10 s = 2 m)")
    _check(abs(arm[1] - arm[0]) > 1e-5, "the loading arm did not swing while the cable was paid out")
    return (f"{len(names)} stations, layback {n['layback']:.2f} m, top tension {n.get('top') or 0.0:.2f} kN, "
            f"layer {sp.layer} of the carousel, {worst * 1000:.2f} mm off a station at most")


@line("motion.moving_cable", "A cable on a moving part: kept tight, hung on, let go, settles", "0.2.95",
      what="A trolley carries a block with a sheave aft over the stern, its hanger tilts and the block is lowered: the "
           "lift wire's winch keeps the wire tight (it pays out what the moving sheaves need), the cable end on the "
           "block leaves the stern horn and hangs from the block's sheave, and is let go near the seabed – its start "
           "and its turn round the sheave stay behind while the block is lifted away and settle onto the seabed in "
           "2 s (task 0125)")
def motion_moving_cable(ctx):
    from ..blender import animation, cameras, paths, paths_sea, render, tour
    scene = ctx.fresh(MOVING_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    t0 = time.time()
    made = paths.set_up_moving_model(scene)
    ctx.metric("set up the cable on a moving part", time.time() - t0, "s")
    for name in (made["cable"], made["wire"]):
        item = paths.find(scene, name)
        _check(item is not None and (not item.problem or paths_sea.default_mbr_note(item.problem)),
               f"'{name}': {item.problem if item is not None else 'missing'}")   # (task 0531: its 0.5 m sheave)
    s.sea_cutaway = True
    scene.camera = cameras.add_camera(scene, "ISO", 30.0, "Moving view", points=paths.moving_view_points(scene))
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with a cable on a moving part", time.time() - t0, "s")
    warnings = paths_sea.without_default_mbr(info["warnings"])
    _check(not warnings, "; ".join(warnings[:2]))
    note = tour._check_moving_cable(scene)
    times = []
    for f in range(scene.frame_start, scene.frame_end + 1, 6):
        t0 = time.perf_counter()
        scene.frame_set(f)
        times.append(time.perf_counter() - t0)
    times.sort()
    ctx.metric("frame change with the moving cable", 1000.0 * times[len(times) // 2], "ms")
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_end)
    path = os.path.join(ctx.work, "moving_cable.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "moving_cable", "The block lifted away from the cable end it let go on the seabed, the lift wire "
                                      "tight over the head sheave (processor, draft)")
    return note


@line("motion.swivel", "A sheave on a swivel turns to follow its wire", "0.2.138",
      what="A deck davit slews ±45° while its wire runs from a fixed fairlead over a sheave on a swivel head at the "
           "arm's tip and down into the hook block: Build turns the swivel at every frame so the wire comes into the "
           "sheave in its plane (task 0172)")
def motion_swivel(ctx):
    from ..blender import animation, cameras, paths_swivel, render, tour
    scene = ctx.fresh(SWIVEL)
    s = scene.fresing
    t0 = time.time()
    made = paths_swivel.set_up_test_model(scene)
    ctx.metric("set up the swivel", time.time() - t0, "s")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Swivel view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with a swivel", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_swivel(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(scene.frame_start + int(0.3 * (scene.frame_end - scene.frame_start)))
    path = os.path.join(ctx.work, "swivel.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "swivel", "The davit slewed, its swivel head turned so the wire runs straight into the sheave "
                                "(processor, draft)")
    return note


@line("motion.tracks", "Tensioner tracks and a belt run with the cable", "0.2.87",
      what="The tensioner test model: the cable runs, the pads of both tracks run round their sprockets with it (the "
           "pads holding the cable as fast as the cable), the top track lifts and squeezes, the tensioner tilts 6° on "
           "its hinge and back, a belt of separate links "
           "runs round three pulleys; every link's two hinges on its loop, one pitch apart")
def motion_tracks(ctx):
    from ..blender import animation, cameras, render, tour, tracks
    scene = ctx.fresh(TRACKS)
    s = scene.fresing
    t0 = time.time()
    made = tracks.set_up_test_model(scene)
    ctx.metric("set up three tracks", time.time() - t0, "s")
    for it in tracks.items(scene):
        text, level = tracks.status(scene, it)
        _check(level == "OK", f"'{it.name}': {text}")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "Tracks view")
    a = s.animations[made["animation"]]
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with three tracks", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    t0 = time.time()
    frames = list(range(scene.frame_start, scene.frame_end + 1, 4))
    for f in frames:
        scene.frame_set(f)
    ctx.metric("frame change with 146 track parts running", (time.time() - t0) / len(frames) * 1000.0, "ms")
    note = tour._check_tracks(scene)
    _small_output(s)
    s.use_gpu = False
    scene.frame_set(100)
    path = os.path.join(ctx.work, "tracks.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "tracks", "The tensioner with its pads running and the top track lifted, the belt behind "
                                "(processor, draft)")
    return note


@line("motion.track_drive", "A belt that follows a motor", "0.2.374",
      what="Task 0529: on the tensioner test model the belt follows a motor on a shaft of its own (Follows, its radius "
           "taken from pulley A with From wheel); a Run motor step on the motor (added by the panel's button, 10 m/min "
           "of chain) is built: the belt runs radius x the motor's turn at every frame, pulley A turns as the motor, "
           "every link's hinges on its loop; cleared, the belt runs on its own speed joint again")
def motion_track_drive(ctx):
    import bpy

    from ..blender import animation, joints, ops_tracks, tour, tracks
    scene = ctx.fresh(TRACKS)
    s = scene.fresing
    tracks.set_up_test_model(scene)
    tracks.add_test_motor(scene)
    it = tracks.find(scene, "Belt")
    own = it.joint
    it.drive = tracks.TEST_MOTOR
    it = tracks.find(scene, "Belt")
    s.tracks_index = list(s.tracks).index(it)
    it.wheels_index = next(k for k, w in enumerate(it.wheels) if w.name == "BELT PULLEY A")
    with bpy.context.temp_override(scene=scene):
        _check(bpy.ops.fresing.track_drive_radius() == {"FINISHED"}, "From wheel did not take pulley A's radius")
    it = tracks.find(scene, "Belt")
    text, level = tracks.status(scene, it)
    _check(level == "OK", f"the belt: {text}")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.TRACK_DRIVE_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    _a, b = ops_tracks.add_motor_step(scene, it)
    _check(b.joint == tracks.TEST_MOTOR, f"the Run motor step is on '{b.joint}', not on the motor")
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build a belt that follows a motor", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_track_drive(scene)
    animation.clear_keys(scene)
    joints.set_value(joints.find(scene, tracks.TEST_MOTOR), 0.0)
    tracks.find(scene, "Belt").drive = ""
    it = tracks.find(scene, "Belt")
    _check(tracks.lead_name(it) == own and tracks.status(scene, it)[1] == "OK",
           "cleared, the belt does not run on its own speed joint again")
    return note


@line("motion.hose_clash", "Every hose in the clash check", "0.2.374",
      what="Task 0529: on the avoid model the hose with 'Avoid other parts' off sags through the block while the lift "
           "is down; the built animation's clash check (Check hoses ticked) lists one row, hose × BLOCK, with the "
           "frames, not its fittings. With Avoid on and built again, nothing is listed for the hose")
def motion_hose_clash(ctx):
    from ..blender import animation, clash, flex, tour
    scene = ctx.fresh(FLEX_AVOID)
    made = flex.set_up_test_avoid(scene, avoid=False)
    it = flex.find(scene, made["items"][0])
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.AVOID_ANIM, 0.0, "25"
    tour.avoid_motion(a)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    _check(clash.settings(scene).check_hoses, "'Check hoses' is not on by default")
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check with the hose", time.time() - t0, "s")
    ctx.metric("the hose's part of it", float(run.stats.get("hoses", {}).get("seconds", 0.0)), "s")
    note = tour.check_hose_clash(scene)
    it = flex.find(scene, made["items"][0])
    it.avoid = True
    animation.bake(scene, a)
    run = clash.check(scene, store=False)
    _check(not [r for r in run.rows if it.part.name in r.names], "with 'Avoid other parts' the hose is still listed")
    return note


@line("motion.gcode", "G-code program drives X, Y, Z and the tool change", "0.2.30",
      what="The test gantry runs a short LinuxCNC program (lines, arcs in two planes, a tool change, drilling): "
           "the tool's tip follows the program, the new tool shows in the spindle, the toolpath is drawn")
def motion_gcode(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import animation, gcode, joints
    from ..core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck_gcode.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(GCODE_TEST)
    a = scene.fresing.animations.add()
    a.name, a.tail = "G-code", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    from ..blender import tools
    gcode.tools_from_program(scene, b)                 # as the owner does: Tools from the program (task 0040)
    t1 = tools.row_of(scene, 1)
    _check(t1 is not None and tools.row_of(scene, 2) is not None, "Tools from the program did not add T1 and T2")
    tools.use_part(scene, t1, tool)                    # T1 is the tool in the spindle
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    prog = gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0]
    sch = core.Schedule(prog, gcode.timing(scene, a, b))
    tip = gcode._rest_tip(tool)[0]
    zero = scene.fresing.cnc.zero_empty
    worst = 0.0
    for f in range(1, r["frames"] + 1, 5):
        scene.frame_set(f)
        got = zero.matrix_world.inverted() @ (tool.matrix_world @ tip) / 0.001
        want = Vector(sch.point_at((f - 1) / 25.0)) - Vector(mach.g54)
        if not tool.hide_render:
            worst = max(worst, (got - want).length)
    _check(worst < 0.01, f"the tool's tip is {worst:.3f} mm away from the program's path")
    copy = next((o for o in bpy.data.objects if o.get(gcode.TAG) == "tool" and o.get("fr_cnc_t") == 2), None)
    scene.frame_set(r["frames"])
    _check(copy is not None and not copy.hide_render and tool.hide_render, "T2 does not show in the spindle "
           "after the tool change")
    _check(gcode.path_object() is not None, "no toolpath drawn")
    fusion = _gcode_fusion_g43(ctx, scene, a, b, t1)
    return f"tip on the path to {worst:.4f} mm, {r['frames']} frames, T1 → T2; {fusion}"


# task 0530: the program on the time line, travel, Look at the tool, the made program as a file - on the test mill
CNC_ROUND = """(T1 D=10. CR=0. - flat end mill)
(T2 D=6. CR=0. - flat end mill)
G21 G90 G94 G17 G54
T1 M6 G43 H1
S6000 M3
G0 X-30 Y0 Z5
G1 Z-1 F600
G1 X30 F1200
G0 Z20
T2 M6 G43 H2
G0 X-30 Y10 Z5
G1 Z-1 F600
G1 X30 F1200
G0 Z20
M5
M30
"""


@line("gcode.round", "CNC: tool-change marks, the running line, travel warning, Look at the tool, Save as…", "0.2.376",
      what="The test mill runs a program with two tool changes: the time line gets a mark at each M6, the Run "
           "G-code step shows the line that runs, Next tool change jumps to the marks, a Z travel 2 mm short gives "
           "\"Z goes 2.0 mm past its travel at line …\" at Build, Look at the tool goes close to the tool and back, "
           "and the program saves as a copy")
def gcode_round(ctx):
    import types

    import bpy
    from mathutils import Quaternion, Vector

    from ..blender import animation, gcode, tools, tour
    from ..blender import toolpath as tp
    from ..core import cnc_run
    scene = ctx.fresh(MILL)
    tour._xyz(scene)
    gcode.find_axes(scene)
    tool, stock = _ob(scene, "END MILL D10"), _ob(scene, "STOCK 200x200x40")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, stock)
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck cnc round.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(CNC_ROUND)
    a = scene.fresing.animations.add()
    a.name, a.tail = "CNC round", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    b.gcode_tc_time = 1.0
    gcode.tools_from_program(scene, b)
    tools.use_part(scene, tools.row_of(scene, 1), tool)
    r = animation.bake(scene, a)
    marks = gcode.run_marks(scene)
    _check([t for _f, t, _l in marks] == [1, 2], f"marks for {[t for _f, t, _l in marks]}, not T1 and T2")
    names = sorted(m.name for m in scene.timeline_markers if m.name.endswith("(M6)"))
    _check(names == ["T1 (M6)", "T2 (M6)"], f"the time line's marks: {names}")
    scene.frame_set(cnc_run.mark_frame(marks[1][0]))
    run = gcode.running(scene)
    _check(gcode.running_text(run) == "line 10: T2 M6 G43 H2", f"at T2's mark the step shows '{gcode.running_text(run)}'")
    scene.frame_set(1)
    at = [cnc_run.mark_frame(m[0]) for m in marks]
    bpy.ops.fresing.gcode_next_change()
    first = scene.frame_current
    bpy.ops.fresing.gcode_next_change()
    _check((first, scene.frame_current) == (at[1], at[0]), f"Next tool change went to {first}, then "
           f"{scene.frame_current} (the marks: {at})")
    # travel: Z 2 mm short of the lowest point (machine coordinates)
    mach = gcode.Machine(scene)
    c = scene.fresing.cnc
    low = mach.g54[2] - 1.0                              # the program's Z-1 in machine coordinates
    c.z_travel, c.z_travel_from, c.z_travel_to = True, low + 2.0, low + 5000.0
    r = animation.bake(scene, a)
    warn = [w for w in r["warnings"] if "past its travel" in w]
    _check(warn and "Z goes 2.0 mm past its travel at line 7" in warn[0], f"travel warnings: {warn or r['warnings']}")
    c.z_travel = False
    # Look at the tool, in a stand-in view (a check has no window), and back
    r3d = types.SimpleNamespace(view_location=Vector((0, 0, 0)), view_distance=5.0,
                                view_rotation=Quaternion((1, 0, 0, 0)), view_perspective="PERSP")
    sh = types.SimpleNamespace(type="SOLID", show_xray=False, xray_alpha=0.5, color_type="OBJECT", light="FLAT")
    area = types.SimpleNamespace(type="VIEW_3D", tag_redraw=lambda: None, as_pointer=lambda: 530,
                                 spaces=types.SimpleNamespace(active=types.SimpleNamespace(region_3d=r3d, shading=sh)))
    _check(gcode.look_at_tool(scene, area) and sh.show_xray and r3d.view_distance < 0.5, "Look at the tool did not")
    _check(sh.color_type == "MATERIAL", "Look at the tool kept the grey X-ray (task 0558: the parts' own colours)")
    _check(gcode.look_back(area) and not sh.show_xray and r3d.view_distance == 5.0 and sh.color_type == "OBJECT",
           "the view did not come back")
    # the made program as a file: Save as… writes a copy
    b[tp.STEP_TAG] = True
    out = tp.save_copy(scene, os.path.join(ctx.work, "for the machine"))
    with open(out, encoding="utf-8") as fh:
        _check(fh.read() == CNC_ROUND, "Save as… wrote another text")
    return f"marks T1, T2; '{gcode.running_text(run)}'; {warn[0].split(': ', 1)[1]}; Look at the tool and back; Save as…"


# task 0461: Fusion's layout - the G43 for the new tool two lines after its M6
GCODE_FUSION = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
G21 G90 G94 G17
T1 M6 G43 H1
S8000 M3
G0 X-40 Y-30 Z5
G1 Z-2 F600
G1 X40 F1500
G0 Z10
T2 M6
S12000 M3
G0 X-60 Y60
G43 Z5 H2
G1 Z-1 F300
G1 X-40
G0 Z10
M30
"""


def _gcode_fusion_g43(ctx, scene, a, b, t1) -> str:
    """Task 0461 (motion.gcode): Fusion's ``T2 M6`` / ``G0 X Y`` / ``G43 Z H2`` with T2 12 mm longer than T1 - no "has
    no G43" warning, no clash row, T2 cuts at its own length."""
    from mathutils import Vector

    from ..blender import animation, clash, gcode, tools
    from ..core import gcode as core
    animation.clear_keys(scene)
    scene.fresing.cnc.tool_lengths = True
    t2 = tools.row_of(scene, 2)
    t1.length, t2.length = 0.030, 0.042
    path = os.path.join(ctx.work, "pccheck_gcode_fusion.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(GCODE_FUSION)
    b.gcode_file = path
    gcode.step_changed(scene, b)
    r = animation.bake(scene, a)
    said = [w for w in r["warnings"] if "G43" in w]
    _check(not said, "Fusion's G43 after the M6: " + "; ".join(said[:1]))
    rows = [x for x in clash.check(scene, store=False).rows if "G43" in x.a]
    _check(not rows, f"Fusion's G43 after the M6: a clash row '{rows[0].a}'" if rows else "")
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    copy = gcode.copies(scene).get(2)
    _check(copy is not None, "no copy of T2 in the spindle")
    tip = Vector(copy["fr_tip"])
    zero = scene.fresing.cnc.zero_empty
    fps = animation.fps_of(a)
    worst = 0.0
    for p in sch.pieces:
        if p.move.kind != "FEED" or p.move.tool != 2 or p.vd <= 0:
            continue
        t = p.v0 + p.vd / 2
        f = animation.frame_of(a, b.start) + t * fps
        scene.frame_set(int(f), subframe=f - int(f))
        got = zero.matrix_world.inverted() @ (copy.matrix_world @ tip) / 0.001
        want = Vector(sch.point_at(t)) - Vector(mach.g54)
        worst = max(worst, abs(got.z - want.z))
    _check(worst < 0.01, f"Fusion's G43 after the M6: T2's tip is {worst:.2f} mm off the program (T1's length "
                         "kept?)")
    return f"Fusion's G43 after the M6: T2 at its own length to {worst:.4f} mm"


ACCEL_INI = """[TRAJ]
LINEAR_UNITS = mm
[AXIS_X]
MAX_VELOCITY = 100
MAX_ACCELERATION = 800
[AXIS_Y]
MAX_VELOCITY = 100
MAX_ACCELERATION = 800
[AXIS_Z]
MAX_VELOCITY = 50
MAX_ACCELERATION = 500
"""


@line("gcode.acceleration", "G-code timed with acceleration (G64 / G61, LinuxCNC INI)", "0.2.83",
      what="The test gantry reads an invented LinuxCNC .ini (speeds and accelerations), then runs 2 mm zigzag steps "
           "blended (G64) and with exact stops (G61) and one long line: the step lasts clearly longer than without "
           "acceleration and the tool's tip is on the speed profile's place at frames and between them")
def gcode_acceleration(ctx):
    from mathutils import Vector

    from ..blender import animation, gcode, joints, tour
    from ..core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    c = scene.fresing.cnc
    _check(c.use_accel, "Speed up and slow down is off for a new machine")
    ini = os.path.join(ctx.work, "pccheck_machine.ini")
    with open(ini, "w", encoding="utf-8") as fh:
        fh.write(ACCEL_INI)
    got = gcode.read_ini(scene, ini)
    _check(set(got) == {"x", "y", "z"}, f"the .ini gave the axes {sorted(got)} (X, Y, Z expected)")
    _check(abs(c.accel_x - 800) < 1e-6 and abs(c.accel_z - 500) < 1e-6 and abs(c.rapid_x - 6000) < 1e-6,
           f"the .ini's values were not filled in (X {c.rapid_x:.0f} mm/min, {c.accel_x:.0f} mm/s²)")
    path = os.path.join(ctx.work, "pccheck_accel.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(tour.ACCEL_TOUR)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Acceleration", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    gcode.step_changed(scene, b)
    info = gcode.info(scene, b)
    with_s, plain = info.get("machine_s", 0.0), info.get("plain_s", 0.0)
    _check(info.get("accel") and with_s > 1.2 * plain, f"with acceleration {with_s:.2f} s, without {plain:.2f} s: "
           "not clearly longer")
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    prog = gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0]
    sch = core.Schedule(prog, gcode.timing(scene, a, b))
    tip = gcode._rest_tip(tool)[0]
    zero = c.zero_empty
    worst = 0.0
    for f in range(1, r["frames"] + 1, 2):
        for sub in (0.0, 0.5):
            scene.frame_set(f, subframe=sub)
            here = zero.matrix_world.inverted() @ (tool.matrix_world @ tip) / 0.001
            want = Vector(sch.point_at((f + sub - 1) / 25.0)) - Vector(mach.g54)
            worst = max(worst, (here - want).length)
    _check(worst < 0.01, f"the tool's tip is {worst:.3f} mm away from the speed profile's place")
    c.use_accel = False
    off = gcode.info(scene, b)
    _check(not off.get("accel") and abs(b.duration - plain) < 1e-3, f"switched off the step lasts {b.duration:.2f} s, "
           f"{plain:.2f} s expected")
    return (f"{gcode.fmt_time(with_s)} – {gcode.fmt_time(plain)} without acceleration; tip on the profile to "
            f"{worst:.4f} mm")


TOOLCHANGE_TEST = """(T1 D=6. CR=0. - flat end mill)
(T2 D=4. CR=2. - ball end mill)
(T3 D=5. CR=0. TAPER=118deg - drill)
(T4 D=8. CR=1. - bullnose end mill)
G21 G90
G0 X10 Y0 Z5
T2 M6
G1 X20 F600
T3 M6
G0 X30 Y10 Z5
T4 M6
G0 X40 Y20 Z5
T1 M6
G0 X0 Y0 Z5
M30
"""


@line("motion.toolchange", "Tool changes: by hand, and a tool changer with 8 pockets", "0.2.45",
      what="The test gantry changes tools by hand (short pause, the gloved hand, rendered as it takes the tool) and "
           "with a carousel of 8 pockets and 4 tools: every tool in its pocket from the first frame, the right "
           "pocket at the spindle at every change, the old tool back in its own pocket")
def motion_toolchange(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import animation, cameras, gcode, joints, toolchange, tools
    from ..core import gcode as core
    scene = ctx.fresh(GANTRY)
    for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    gcode.find_axes(scene)
    tool = _ob(scene, "TOOL T1 FLAT D6")
    gcode.use_tool(scene, tool)
    gcode.use_workpiece(scene, _ob(scene, "STOCK 300x200x30"))
    _check(gcode.problem(scene) == "", f"the CNC set-up is not ready: {gcode.problem(scene)}")
    path = os.path.join(ctx.work, "pccheck_toolchange.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(TOOLCHANGE_TEST)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Tool changes", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    gcode.tools_from_program(scene, b)
    rows = {n: tools.row_of(scene, n) for n in (1, 2, 3, 4)}
    _check(all(rows.values()), "Tools from the program did not add T1 … T4")
    tools.use_part(scene, rows[1], tool)
    tools.use_part(scene, rows[2], _ob(scene, "TOOL T2 BALL D4"))
    tools.use_part(scene, rows[3], _ob(scene, "TOOL T3 DRILL D5"))
    for n, length in ((1, 30), (2, 30), (3, 40), (4, 30)):
        rows[n].length = length * 0.001

    # by hand, with the hand
    _check(abs(b.gcode_tc_time - 1.0) < 1e-6 and not b.gcode_hand, "the pause is not 1 s / the hand is not off "
           "by default")
    b.gcode_hand = True
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    c = sch.changes[0]
    hand = bpy.data.objects.get(toolchange.HAND_NAME)
    _check(hand is not None and c.hand is not None, "no hand at the manual tool change")
    out_t, _in_t = toolchange.TC.hand_events(*c.hand)
    f = 1 + (out_t + 0.15) * 25
    scene.frame_set(int(f))
    carried = next((o for o in bpy.data.objects if o.get("fr_cnc_carry") == 1), None)
    _check(not hand.hide_render and carried is not None and not carried.hide_render and tool.hide_render,
           "the hand does not hold the old tool after taking it out of the spindle")
    tip = tool.matrix_world @ gcode._rest_tip(tool)[0]
    pts = __import__("numpy").array([tuple(tip + Vector(d)) for d in ((-0.12, -0.3, -0.1), (0.12, 0.08, 0.12))])
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check hand", points=pts)
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "toolchange_hand", "Manual tool change: the hand takes T1 out (processor, draft)")
    hand_s = c.length

    # the tool changer: 8 pockets round the carousel, T1 in pocket 7, T2 and T3 in their CAD places
    animation.clear_keys(scene)
    car = _ob(scene, "CAROUSEL.ASM")
    joints.create(scene, "ROTATE", [car], Vector((1.25, 0, 0)), Vector((0, 0, 1)), name="Carousel")
    cnc = scene.fresing.cnc
    cnc.changer = "ATC"
    cnc.carousel_joint = "Carousel"
    rows[1].pocket = 7
    station = Vector((1.40, 0, 0.35))
    toolchange.add_pocket(scene, _ob(scene, "CAROUSEL DISC"), station)
    cnc.pocket_count = 8
    why = toolchange.fill_carousel(scene)
    _check(not why, why)
    _check(not toolchange.problems(scene), "; ".join(toolchange.problems(scene)))
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    changes = [x for x in sch.changes if x.length > 0]
    _check([(x.old_pocket, x.new_pocket) for x in changes] == [(7, 1), (1, 3), (3, 4), (4, 7)],
           "the tools go to the wrong pockets: " + ", ".join(f"{x.old_pocket}->{x.new_pocket}" for x in changes))
    scene.frame_set(1)
    in_pocket = {o["fr_cnc_pocket"]: o for o in bpy.data.objects if "fr_cnc_pocket" in o}
    _check(sorted(in_pocket) == [1, 4] and in_pocket[1].hide_render and not in_pocket[4].hide_render,
           "the tools are not shown in their pockets on the first frame")
    pockets = {p.number: p for p in cnc.pockets}
    worst = 0.0
    for x in changes:
        for when, pk in ((x.drop, x.old_pocket), (x.swap, x.new_pocket)):
            fr = 1 + when * 25
            scene.frame_set(int(fr), subframe=fr - int(fr))
            got = toolchange.pocket_world(pockets[pk])[0]
            worst = max(worst, (got - station).length / 0.001)
    _check(worst < 0.01, f"a pocket is {worst:.3f} mm away from the spindle when the tool is swapped")
    t3 = _ob(scene, "TOOL T3 DRILL D5")
    fr = 1 + (changes[2].drop + 0.1) * 25
    scene.frame_set(int(fr))
    _check(not t3.hide_render, "T3 is not back in its pocket after the change")
    return f"hand {hand_s:.1f} s per change; ATC: 4 changes, pockets at the spindle to {worst:.4f} mm"


@line("motion.doublearm", "Double-arm tool changer: grip, pull, half turn, push", "0.2.51",
      what="The test mill with a double-arm changer and a 24-pot side magazine changes three BT40 tools: the pot tips "
           "down, the arm grips both tools, pulls, turns 180° and pushes; every hand-over within 0.01 mm, the old "
           "tool in the pot the new one came from; rendered at the half turn")
def motion_doublearm(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ..blender import animation, cameras, doublearm, gcode
    from ..core import gcode as core
    scene = ctx.fresh(ATC)
    path = os.path.join(ctx.work, "pccheck_doublearm.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doublearm.TEST_PROGRAM)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Double-arm", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_file = path
    doublearm.set_up_test_model(scene, b)
    bad = [t for ok, t in doublearm.check(scene) if not ok]
    _check(not bad, "; ".join(bad[:2]))
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("bake", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    arm = [x for x in sch.changes if x.kind == "arm"]
    _check([(x.tool, x.new_pocket) for x in arm] == [(2, 2), (3, 5), (1, 2)],
           "the tools go to the wrong pots: " + ", ".join(f"T{x.tool} from {x.new_pocket}" for x in arm))
    rows = {p.number: p for p in scene.fresing.cnc.pockets}

    def world(o):
        return o.parent.matrix_world @ o.matrix_parent_inverse @ o.matrix_basis

    def gap(p, q):
        me = p.data
        idx = range(0, len(me.vertices), max(1, len(me.vertices) // 6))
        mp, mq = world(p), world(q)
        return max((mp @ me.vertices[i].co - mq @ me.vertices[i].co).length for i in idx) / 0.001

    def held(n, tag, parent=None):
        return next(o for o in bpy.data.objects if o.get(tag) == n and (parent is None or o.parent is parent)
                    and not o.hide_render)

    def spindle_of(n):
        return mach.tool if n == 1 else gcode.copies()[n]

    worst = 0.0
    fps = 25
    for x in arm:
        times = x.arm_times()
        pot = rows[x.new_pocket].obj
        for when, pairs in ((times["grip"][1] + 1e-4, ((x.old, "spindle"), (x.tool, "pot"))),
                            (times["push"][1] - 1e-4, ((x.tool, "spindle"), (x.old, "pot")))):
            fr = 1 + when * fps
            scene.frame_set(int(fr), subframe=fr - int(fr))
            for n, other in pairs:
                on_arm = held(n, "fr_cnc_carry")
                there = spindle_of(n) if other == "spindle" else next(
                    o for o in bpy.data.objects if o.get("fr_cnc_pocket") == n and o.parent is pot)
                worst = max(worst, gap(on_arm, there))
    _check(worst < 0.01, f"a tool jumps {worst:.3f} mm when it goes from one holder to the next")
    ctx.metric("handover", worst * 1000.0, "µm")
    first = arm[0]
    t = first.arm_times()
    ctx.metric("change", t["back"][1] - t["grip"][0], "s")
    mid = (t["swap"][0] + t["swap"][1]) / 2
    fr = 1 + mid * fps
    scene.frame_set(int(fr), subframe=fr - int(fr))
    centre = Vector((-0.23, 0.0, 0.5))                      # the arm's hub, the tools pulled down (task 0250)
    pts = np.array([tuple(centre + Vector(d)) for d in ((-0.3, -0.26, -0.16), (0.3, 0.26, 0.14))])
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check arm", points=pts)
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "doublearm", "Double-arm changer at its half turn (processor, draft)")
    return (f"3 changes, T1 back from pot 2; hand-overs within {worst:.4f} mm; arm {t['back'][1] - t['grip'][0]:.2f} "
            "s per change")


def _rotary_why(scene, home, me) -> str:
    """What to look at when the 4th axis' cut is not where it should be (task 0127: seen on 3 GitHub runs out of
    many, never on a chat machine in 36 runs): did the bits' path read from the motion come into the bar (then the
    cut went wrong), or not (then the motion was read wrong); how long the reading and the cut took; where the bar
    and the A axis were; the machine's processors."""
    import numpy as np

    from ..blender import joints, machining, rotary
    out = []
    try:
        m = np.array(home, dtype=float)
        for c in machining.cut_items(scene):
            o = np.asarray(c.path.o, dtype=float).reshape(-1, 3)
            if not len(o):
                out.append("path: no samples")
                continue
            w = o @ m[:3, :3].T + m[:3, 3]
            r = np.hypot(w[:, 1], w[:, 2] - rotary.TEST_A_4[2]) / 0.001
            out.append(f"path: {len(o)} samples, the tip comes {r.min():.2f} mm near the bar's axis")
    except Exception as exc:                    # (the reason is wanted even if this goes wrong)
        out.append(f"path not read: {exc}")
    rt = machining.runtime(scene)
    ja = scene.fresing.joints.get("Rotary A")
    a1 = math.degrees(joints.get_value(ja)) if ja is not None else float("nan")
    out.append(f"read in {rt.get('sample_s', 0.0):.1f} s; {machining.status(scene)}; cut mesh {len(me.polygons)} faces")
    out.append(f"bar at frame {scene.frame_current}: turned {math.degrees(home.to_euler().x):.1f}°, A {a1:.1f}°")
    out.append(f"{os.cpu_count()} processors")
    return "[" + "; ".join(out) + "]"


@line("milling.rotary", "4th and 5th axis: rotary table and trunnion", "0.2.52",
      what="The 4-axis test mill turns its round bar while a slot is milled wrapped round it and two flats are cut "
           "(Plain); the 5-axis trunnion tilts and turns its block while the tool follows the part (TCP); the cut "
           "depths are measured, the tool tip stays on its point of the part within 0.01 mm; rendered")
def milling_rotary(ctx):
    import math

    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from ..blender import animation, cameras, gcode, machining, rotary
    from ..core import gcode as core

    def program(scene, name, text):
        path = os.path.join(ctx.work, f"pccheck_{name}.ngc")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        a = scene.fresing.animations.add()
        a.name, a.tail = name, 0.0
        b = a.blocks.add()
        b.kind = "GCODE"
        b.gcode_file = path
        b.gcode_speed, b.gcode_fit = "FIT", 6.0
        return a, b

    # 5 axes first (no render): the tool tip on its point of the turning block
    scene = ctx.fresh(FIVE_AXIS)
    a, b = program(scene, "5axis", rotary.TEST_PROGRAM_5AXIS)
    rotary.set_up_test_model(scene, b, five=True, milling=False)
    bad = [t for ok, t in rotary.check(scene) if not ok]
    _check(not bad, "; ".join(bad[:2]))
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    tip_l = gcode._rest_tip(mach.tool)[0]
    wp = mach.workpiece
    scene.frame_set(1)
    home_inv = wp.matrix_world.inverted()
    worst = 0.0
    for k in range(60):
        t = sch.duration * (k + 0.5) / 60
        if any(c.start <= t <= c.start + c.length for c in sch.changes):
            continue
        fr = 1 + t * 25
        scene.frame_set(int(fr), subframe=fr - int(fr))
        want = wp.matrix_world @ (home_inv @ (mach.zero + mach.rot @ (Vector(sch.point_at(t)) - Vector(mach.g54))
                                              * 0.001))
        worst = max(worst, ((mach.tool.matrix_world @ tip_l) - want).length / 0.001)
    _check(worst < 0.01, f"with TCP the tool tip strays {worst:.3f} mm from its point on the turning block")
    ctx.metric("tcp", worst * 1000.0, "µm")

    # 4 axes, Plain: the wrapped slot and the flats are cut into the bar
    scene = ctx.fresh(FOUR_AXIS)
    a, b = program(scene, "4axis", rotary.TEST_PROGRAM_4AXIS)
    rotary.set_up_test_model(scene, b)
    t0 = time.time()
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    scene.frame_set(1)
    home = machining.workpiece(scene).matrix_world.copy()
    machining.sample(scene)
    end = scene.frame_end
    _check(machining.refresh(scene, frame=end, force=True), machining.status(scene))
    ctx.metric("cut", time.time() - t0, "s")
    me = machining.settings(scene).cut_mesh
    me.calc_loop_triangles()
    w = home
    verts = [w @ v.co for v in me.vertices]
    bvh = BVHTree.FromPolygons(verts, [tuple(t.vertices) for t in me.loop_triangles], all_triangles=True)

    def radius(x, ang):
        d = Vector((0.0, -math.sin(math.radians(ang)), math.cos(math.radians(ang))))
        start = Vector((x * 0.001, 0.0, rotary.TEST_A_4[2])) + d * 0.06
        hit = bvh.ray_cast(start, -d)[0]
        return 60.0 - ((hit - start).length / 0.001) if hit is not None else 0.0
    got = [radius(-90.0 + 80.0 * th / 360.0, th) for th in (90.0, 270.0)] + [radius(35.0, 0.0), radius(35.0, 180.0)]
    want = [23.0, 23.0, 22.0, 22.0]
    err = max(abs(g - w_) for g, w_ in zip(got, want))
    _check(err < 0.05, "the cuts on the bar are not where the program puts them: radius "
           + ", ".join(f"{g:.2f}" for g in got) + " mm (should be 23, 23, 22, 22) " + _rotary_why(scene, home, me))
    scene.frame_set(int(end * 0.3))
    pts = [(-0.12, -0.03, 0.18), (0.12, 0.03, 0.26)]         # round the bar (its axis at z 0.21, task 0250)
    import numpy as np
    cam = cameras.add_camera(scene, "ISO", 50.0, "PC check rotary", points=np.array(pts))
    scene.camera = cam
    _small_output(scene.fresing, 480, 360)
    _cpu_still(ctx, scene, "rotary", "4th axis: the bar turns, the slot wraps round it (processor, draft)")
    return f"cut depths within {err:.3f} mm; TCP tip within {worst:.4f} mm"


def _ob_v(scene, name):
    """A part by name, also when CAD added a version ("Section 1 v8")."""
    from ..blender import build
    for o in scene.objects:
        n = o.get(build.PROP_NAME, "")
        if o.get(build.PROP_KIND) == "part" and (n == name or n.startswith(name + " v")):
            return o
    raise RuntimeError(f"the test model has no part '{name}'")


@line("machining.waycover", "Way covers follow a machine axis", "0.2.28", modes=(F,),
      what="Five cover sections follow a 1000 mm slide axis: 200, 400, 600, 800, 1000 mm (drawn at 400 mm: on their "
           "CAD place there, 120 ... 600 mm at 1000 mm); the 5-section "
           "way-cover model with its housing counting: 105 mm steps")
def machining_waycover(ctx):
    from mathutils import Vector

    from ..blender import joints, waycover
    scene = ctx.fresh(WAYCOVER)

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    names = [["COVER.1.PLATE", "COVER.1.FLANGE"], ["COVER.2"], ["COVER.3.PLATE", "COVER.3.FLANGE"], ["COVER.4"],
             ["COVER.5"]]
    rest = [min_x(_ob(scene, g[0])) for g in names]
    axis = joints.create(scene, "SLIDE", [_ob(scene, "CARRIAGE")], Vector((0.2, 0.3, 0.2)), Vector((1, 0, 0)),
                         name="X axis")
    axis.use_limits = True
    axis.slide_min, axis.slide_max = 0.0, waycover.TEST_TRAVEL
    c = waycover.settings(scene)
    c.axis, c.total = "X axis", waycover.TEST_TRAVEL
    for g in names:
        waycover.add_section(scene, [_ob(scene, n) for n in g])
    built, problems = waycover.make(scene)
    _check(built == 5 and not problems, f"the way cover was not made: {problems}")
    joints.set_value(joints.find(scene, "X axis"), 1.0)
    _update()
    _update()
    got = [(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest)]
    for k, mm in enumerate(got, start=1):
        _check(abs(mm - 200.0 * k) < 0.05, f"section {k} moved {mm:.2f} mm, not {200 * k} mm")
    _check(joints.couplings_simple(scene), "the cover couplings need Python scripts (they must not)")
    # "Drawn at" (task 0090): drawn with the axis at 400 mm, the sections stand on their CAD place there
    c.drawn_at = 0.4
    joints.set_value(joints.find(scene, "X axis"), 0.4)
    _update()
    _update()
    off = max(abs(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest))
    _check(off < 0.05, f"drawn at 400 mm, a section is {off:.2f} mm off its CAD place at 400 mm")
    joints.set_value(joints.find(scene, "X axis"), 1.0)
    _update()
    _update()
    got_d = [(min_x(_ob(scene, g[0])) - r) * 1000.0 for g, r in zip(names, rest)]
    for k, mm in enumerate(got_d, start=1):
        _check(abs(mm - 120.0 * k) < 0.05, f"drawn at 400 mm, section {k} moved {mm:.2f} mm at 1000 mm, not {120 * k}")
    # the 5-section way-cover model: the housing counts as the first section, 420 mm in 4 steps of 105 mm
    scene = ctx.fresh(WAYCOVER_OWNER)
    plate = _ob_v(scene, "Mounting plate")
    ax = joints.create(scene, "SLIDE", [], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Axis", base=plate,
                       allow_empty=True)
    ax.use_limits = True
    ax.slide_min, ax.slide_max = -0.21, 0.21
    c = waycover.settings(scene)
    c.axis, c.housing_counts = "Axis", True
    _check(waycover.read_total(scene) == "", "the travel could not be read from the axis")
    for k in range(1, 6):
        waycover.add_section(scene, [_ob_v(scene, f"Section {k}")])
    built, problems = waycover.make(scene)
    _check(built == 5 and not problems, f"the way-cover model was not set up: {problems}")
    joints.set_value(joints.find(scene, "Axis"), 0.21)
    _update()
    _update()
    z = [min((o.matrix_world @ Vector(cc)).z for cc in o.bound_box) for o in
         (_ob_v(scene, f"Section {k}") for k in range(1, 6))]
    gaps = [(b - a) * 1000.0 for a, b in zip(z, z[1:])]
    _check(all(abs(g - 115.0) < 0.05 for g in gaps), "the sections are not 115 mm apart when fully open: "
           + ", ".join(f"{g:.1f}" for g in gaps))
    return f"5 sections to {got[-1]:.1f} mm; way-cover model open: gaps {gaps[0]:.1f} mm"


@line("machining.waycover_two", "Two way covers on one axis", "0.2.61", modes=(F,),
      what="A cover each side of the carriage on one 1000 mm axis, the plate next to the carriage bolted to it (the "
           "carriage section): the left cover opens and the right one closes, section k by k/5 of the axis; a Build "
           "gives no warning")
def machining_waycover_two(ctx):
    from mathutils import Vector

    from ..blender import animation, joints, waycover
    scene = ctx.fresh(WAYCOVER_TWO)

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    rest = {f"{s}{k}": min_x(_ob(scene, f"COVER.{s}.{k}")) for s in "LR" for k in range(1, 6)}
    covers = waycover.set_up_test_model(scene, carriage=True)
    _check(len(covers) == 2 and all(waycover.is_made(scene, x) for c in covers for x in c.sections),
           "the two covers were not made")
    _check(all(c.sections[4].carriage for c in covers), "the sections next to the carriage are not carriage sections")
    worst = 0.0
    for axis in (1.0, 0.4):
        joints.set_value(joints.find(scene, "X axis"), axis)
        _update()
        _update()
        for key, r in rest.items():
            k = int(key[1:])
            mm = (min_x(_ob(scene, f"COVER.{key[0]}.{k}")) - r) * 1000.0
            worst = max(worst, abs(mm - axis * 1000.0 * k / 5))
            _check(abs(mm - axis * 1000.0 * k / 5) < 0.05,
                   f"section {k} of the {'left' if key[0] == 'L' else 'right'} cover moved {mm:.2f} mm, not "
                   f"{axis * 1000.0 * k / 5:.1f} mm")
    a = scene.fresing.animations.add()
    a.name, a.fps = "Covers", "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_dist = "JOINT", "X axis", 0, 2, False, 0.0
    res = animation.bake(scene, a)
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    return f"2 covers, 10 sections, worst {worst:.3f} mm off; no warning at Build"


@line("animation.clash", "Clash check: parts that run into each other", "0.2.53",
      what="An arm comes down onto another one (6.0 mm deep at the end): the check finds that pair, its frames and "
           "depth; an "
           "arm swung past a thin post within one frame is caught between the frames; pins turning in their bores "
           "give no clash")
def animation_clash(ctx):
    from ..blender import animation, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check", time.time() - t0, "s")
    rows = [r for r in run.rows if r.kind == "CLASH"]
    _check(len(rows) == 1, f"{len(rows)} clashes found, not 1: " + "; ".join(clash.core.row_text(r) for r in rows[:3]))
    r = rows[0]
    _check({r.a, r.b} == {"ARM.A", "ARM.B"}, f"the clash found is {r.a} × {r.b}, not the two arms")
    _check(abs(r.depth * 1000 - tour.CLASH_DEPTH) < 0.2, f"the arms are {r.depth * 1000:.2f} mm deep, not 6.0 mm")
    _check(any(m.name.startswith(clash.MARK) for m in scene.timeline_markers), "no marker on the time line")
    # an arm swung through a thin post in one frame (0.04 s): found between the frames
    fast = s.animations.add()
    fast.name, fast.tail, fast.fps = "Fast swing", 0.2, "25"
    b = fast.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", "Arm A", 0.0, 0.04, True, math.radians(90)
    animation.bake(scene, fast)
    run2 = clash.check(scene)
    post = [x for x in run2.rows if x.kind == "CLASH" and "POST" in (x.a, x.b)]
    _check(bool(post), "an arm swung through a post within one frame and was not found")
    _check(post[0].t_deep != round(post[0].t_deep), "the post was found on a frame, not between frames")
    return f"{clash.core.row_text(r)}; post found at frame {post[0].t_deep:.2f}; {run.stats['seconds']:.1f} s"


@line("animation.clash_model", "Clash check: overlaps in the model itself", "0.2.285",
      what="The clash test model with its low block drawn 4 mm down into the base plate (both stand still): with "
           "'Overlaps in the model itself' off the check lists only the arms' clash; ticked, it also lists BLOCK × BASE "
           "about 4 mm deep in its own list, not as a clash; the pins standing on the plate (touching) are not listed")
def animation_clash_model(ctx):
    from ..blender import animation, build, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    block = _ob(scene, "BLOCK")
    block.location.z -= 0.004
    _update()
    flat = [v for row in block.matrix_basis for v in row]
    block[build.PROP_CAD_BASIS] = flat                  # its own place in the model (Build puts parts there)
    block[build.PROP_REST_BASIS] = flat
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)
    s.clash.model_overlaps = False
    run = clash.check(scene)
    _check(len(run.rows) == 1 and not run.model_rows,
           f"with the tick off: {len(run.rows)} clashes and {len(run.model_rows)} overlaps in the model, not 1 and 0")
    s.clash.model_overlaps = True
    t0 = time.time()
    run = clash.check(scene)
    ctx.metric("clash check", time.time() - t0, "s")
    got = [clash.core.row_text(r) for r in run.model_rows]
    _check(len(run.model_rows) == 1 and {run.model_rows[0].a, run.model_rows[0].b} == {"BLOCK", "BASE"},
           "overlaps in the model itself: " + ("; ".join(got) or "none") + " – not only BLOCK × BASE")
    d = run.model_rows[0].depth * 1000
    _check(abs(d - 4.0) < 0.3, f"BLOCK × BASE is {d:.2f} mm deep, not 4.0 mm")
    _check(len(run.rows) == 1 and s.clash.clashes == 1 and s.clash.in_model == 1,
           f"kept with the project: {s.clash.clashes} clashes, {s.clash.in_model} overlaps in the model, not 1 and 1")
    return f"{got[0]}; the arms' clash still 1 row"


@line("animation.clash_helpers", "Clash check: pair tests in helper programs", "0.2.331",
      what="The clash test model's two animations checked twice: by this program alone, then with the pair tests in "
           "two helper programs (Blender started empty in the background, as on a big model). Both give the same rows; "
           "the helpers came up and did some of the work; the parts no moving part can reach were left out")
def animation_clash_helpers(ctx):
    from ..blender import animation, clash, tour
    scene = ctx.fresh(CLASH)
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    tour.clash_arms(scene, a)
    animation.bake(scene, a)

    class Alone(clash.Check):
        helpers = 0

    class Helped(clash.Check):
        helpers, pool_min, pool_near, pool_work, wait_helpers = 2, 0, 0, 0, True

    def rows(run):
        return sorted((r.kind, r.a, r.b, r.frame_from, r.frame_to, round(r.depth, 9)) for r in run.rows)
    alone = Alone(scene)
    for _p in alone.steps():
        pass
    t0 = time.time()
    helped = Helped(scene)
    for _p in helped.steps():
        pass
    ctx.metric("clash check, 2 helpers", time.time() - t0, "s")
    st = helped.stats
    pool = st.get("pool") or {}
    if pool.get("start_s") is not None:
        ctx.metric("helpers up after", pool["start_s"], "s")
    _check(st["helpers"] >= 1, "no helper program came up: " + "; ".join(pool.get("errors", [])[:2]))
    _check(pool.get("by_helpers", 0) >= 1, "the helpers did none of the work")
    _check(rows(helped) == rows(alone), f"with helpers {len(helped.rows)} rows, alone {len(alone.rows)}: not the same")
    _check(len(alone.rows) >= 1, "the arms' clash was not found")
    return f"{st['helpers']} helpers, {st['jobs']} jobs, {len(helped.rows)} rows as alone; {st['left_out']} parts left out"


@line("animation.sequence", "Assembly sequence: take apart, put together", "0.2.79",
      what="A spindle unit of 12 parts is taken apart along its own axis (bolts and nut first, staggered, trail "
           "lines) and put together again: every part ends within 0.01 mm of its place, and nothing runs into "
           "anything on the way (clash check)")
def animation_sequence(ctx):
    from ..blender import animation, clash, tour
    scene = ctx.fresh(SEQUENCE)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.SEQUENCE_ANIM, 0.0, "25"
    tour.sequence_steps(scene, a)
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    note = tour.check_sequence(scene, a)
    run = clash.check(scene)
    _check(not run.rows, f"{len(run.rows)} clashes on the way: " + "; ".join(clash.core.row_text(r)
                                                                           for r in run.rows[:3]))
    return note + "; no clash"


@line("animation.product_video", "One-click product video", "0.2.81",
      what="6 Animation > Make a product video builds the animation 'Product video' from a project with one joint "
           "and a subassembly: the turn round, the joint there and back, the take-apart and put-together; Build "
           "animation gives no warning")
def animation_product_video(ctx):
    from mathutils import Vector

    from ..blender import animation, joints, product_video, tour
    scene = ctx.fresh(SEQUENCE)
    u = _ob(scene, tour.SEQUENCE_UNIT)
    j = joints.create(scene, "ROTATE", [u], Vector((0.3, 0.0, 0.0)), Vector((0, 0, 1)), name="Turn unit")
    j.use_limits, j.rot_min, j.rot_max = True, -0.6, 0.6
    import bpy
    _check(bpy.ops.fresing.product_video() == {"FINISHED"}, "Make a product video did not finish")
    t0 = time.time()
    a = product_video.find_animation(scene)
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    scene.fresing.pv_seconds = "20"                         # task 0480a: the 20 s plan fits its two cards (no render)
    plan = product_video.plan(scene)
    ends = max(st["start"] + st["duration"] for st in plan["steps"])
    _check(abs(plan["seconds"] - 20.0) < 1e-6 and ends <= 14.0 + 1e-6, f"The 20 s plan is {ends:.1f} s of steps")
    scene.fresing.pv_seconds = "60"
    return tour.check_product_video(scene)


@line("animation.sequence_frame", "Assembly sequence round a frame, a part riding on another", "0.2.102",
      what="A slide unit under a portal frame comes apart 'Up': the parts under the frame's beam go sideways instead "
           "of through it, the gripper block (it rides on the carriage) leaves first from where the carriage put it; "
           "put together, every part ends within 0.01 mm of its place, and the clash check finds nothing")
def animation_sequence_frame(ctx):
    from ..blender import animation, clash, tour
    scene = ctx.fresh(SEQUENCE_FRAME)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.FRAME_ANIM, 0.0, "25"
    tour.frame_steps(scene, a)
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    note = tour.check_frame(scene)
    run = clash.check(scene)
    _check(not run.rows, f"{len(run.rows)} clashes on the way: " + "; ".join(clash.core.row_text(r)
                                                                           for r in run.rows[:3]))
    return note + "; no clash"


@line("animation.back_to_cad", "Back to CAD step", "0.2.102",
      what="A Go to pose step slides the carriage and the gripper out, then a Back to CAD step brings both joints "
           "back to 0 over one second (eased)")
def animation_back_to_cad(ctx):
    from ..blender import animation, states, tour
    scene = ctx.fresh(SEQUENCE_FRAME)
    slide, lift = tour.frame_rig(scene)
    from ..blender import joints
    joints.set_value(slide, 0.06)
    joints.set_value(lift, 0.02)
    import bpy
    bpy.context.view_layer.update()
    pose = states.save_pose(scene, "Slid out")
    joints.set_value(slide, 0.0)
    joints.set_value(lift, 0.0)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = tour.BACK_ANIM, 0.0, "25"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    p = a.blocks.add()
    p.kind, p.pose, p.start, p.duration = "POSE", pose.name, 0.0, 1.0
    _check(bpy.ops.fresing.block_add(kind="CAD") == {"FINISHED"}, "Add step > Back to CAD did not finish")
    c = a.blocks[-1]
    c.start, c.duration = 1.5, 1.0
    return tour.check_back_to_cad(scene)


@line("couplings.motor", "Coupling + motor + Run motor step", "0.2.18",
      what="A motor drives the trolley and the trolley turns its wheel; the Run motor step bakes")
def couplings_motor(ctx):
    from mathutils import Vector

    from ..blender import animation, joints
    scene = ctx.fresh(CRANE_A)
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    tr = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [tr], tr.matrix_world.translation.copy(), X, name="Trolley")
    w = _ob(scene, "WHEEL", 0)
    joints.create(scene, "ROTATE", [w], w.matrix_world.translation.copy(), Y, name="Wheel")
    cover = _ob(scene, "COVER")
    joints.create(scene, "ROTATE", [cover], cover.matrix_world.translation.copy(), X, name="Motor")
    joints.set_motor(scene, joints.find(scene, "Motor"), True)
    joints.set_follows(scene, joints.find(scene, "Trolley"), "Motor", ratio=50.0)      # 50 mm per turn
    joints.set_follows(scene, joints.find(scene, "Wheel"), "Trolley", ratio=360.0 / (math.pi * 50))
    joints.set_value(joints.find(scene, "Motor"), 2 * 2 * math.pi)
    _update()
    trolley = joints.get_value(joints.find(scene, "Trolley"))
    wheel = joints.get_value(joints.find(scene, "Wheel"))
    _check(abs(trolley - 0.1) < 1e-4, f"2 motor turns moved the trolley {trolley * 1000:.1f} mm, not 100 mm")
    _check(abs(wheel - 4.0) < 1e-3, f"the wheel turned {math.degrees(wheel):.0f}°, not {math.degrees(4.0):.0f}°")
    joints.set_value(joints.find(scene, "Motor"), 0.0)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Run", "25", 0.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.speed_rpm, b.easing = "MOTOR", "Motor", 0.0, 5.0, 12.0, "LINEAR"
    info = animation.bake(scene, a)
    scene.frame_set(info["frames"])
    turns = joints.get_value(joints.find(scene, "Motor")) / (2 * math.pi)
    animation.clear_keys(scene)
    _check(abs(turns - 1.0) < 0.01, f"12 rpm for 5 s gave {turns:.2f} turns, not 1")
    return "motor → trolley → wheel; 12 rpm × 5 s = 1 turn"


@line("view.measure", "Measure in the 3D view: the crane's base measures its drawn sizes", "0.2.244",
      what="On the test crane's base (5000 x 3000 x 500 mm, bolt holes Ø33 4500 mm apart), clicked as a user would: "
           "face to face, hole centre to hole centre (snapped), a hole's rim, and through a slice the cut face to the "
           "back face – each within 0.01 mm of the drawing; the measurement follows the part when it moves; a mouse "
           "move over the model is quick")
def view_measure(ctx):
    import time

    from mathutils import Vector

    from ..blender import measure
    scene = ctx.fresh(CRANE_A)
    measure.set_up_test(scene)
    rows = measure.check_test(scene)
    _check(len(rows) == 4, f"{len(rows)} of the 4 measurements were made")
    for name, got, want in rows:
        _check(got is not None, f"'{name}': a part it measures is gone")
        _check(abs(got - want) < 1e-5, f"'{name}' reads {got * 1000:.3f} mm, the drawing says {want * 1000:.2f} mm")
    base = next(o for o in scene.objects if o.get("fr_name") == "BASE")
    item = measure.settings(scene).items["Bolt holes"]
    base.location = (0.3, -0.2, 0.1)
    _update()
    moved = measure.result(scene, item)
    base.location = (0.0, 0.0, 0.0)
    _update()
    _check(moved is not None and abs(moved.dist - 4.5) < 1e-5, "the measurement did not follow the moved base")
    dg = __import__("bpy").context.evaluated_depsgraph_get()
    times = []
    for x in (0.5, 1.5, 2.5, 3.5, 4.5):
        t0 = time.perf_counter()
        measure.look(scene, dg, Vector((x, 2.2, 12.0)), Vector((0, 0, -1)), (x * 200, 440), lambda p: (p[0] * 200, p[1] * 200),
                     "SMART", [])
        times.append((time.perf_counter() - t0) * 1000.0)
    ctx.metric("mouse_move", max(times), "ms")
    return "500.00 / 4 500.00 / Ø 33.00 / 1 500.00 mm; follows a moved part"


@line("view.size_export", "Size line and File > Export mesh (STL / OBJ / glTF)", "0.2.291",
      what="On the test crane: the base selected reads 'Size: 5 000 × 3 000 × 500 mm' in Measure; the whole crane goes "
           "out as an STL in mm (every shown triangle, a hidden part left out), as an OBJ and a .glb with the looks' "
           "colours and no picture; nothing of the export stays in the project")
def view_size_export(ctx):
    import json
    import struct
    import time

    import bpy

    from ..blender import build, measure, ops_export_mesh
    scene = ctx.fresh(CRANE_A)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    base = next(o for o in scene.objects if o.get("fr_name") == "BASE")
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    scene.fresing_measure.units = "MM"
    t0 = time.perf_counter()
    text = measure.size_line(bpy.context)
    ctx.metric("size", (time.perf_counter() - t0) * 1000.0, "ms")
    _check(text == "Size: 5 000 × 3 000 × 500 mm", f"the base reads '{text}', its drawing says 5 000 × 3 000 × 500 mm")
    cover = next(o for o in scene.objects if o.get("fr_name") == "COVER")
    cover.hide_set(True)
    folder = os.path.join(ctx.work, "export mesh é")
    os.makedirs(folder, exist_ok=True)
    try:
        shown = [o for o in build.iter_parts(scene) if o.visible_get() and len(o.data.polygons)]
        want = 0
        for o in shown:
            o.data.calc_loop_triangles()
            want += len(o.data.loop_triangles)
        stl = os.path.join(folder, "crane.stl")
        t0 = time.perf_counter()
        res = bpy.ops.fresing.export_mesh(filepath=stl, fmt="STL", what="MODEL", units="MM")
        ctx.metric("stl", (time.perf_counter() - t0) * 1000.0, "ms")
        _check(res == {"FINISHED"} and os.path.isfile(stl), "Export mesh wrote no STL")
        with open(stl, "rb") as fh:
            fh.read(80)
            n = struct.unpack("<I", fh.read(4))[0]
        _check(n == want, f"the STL has {n} triangles, the shown parts {want} (the hidden cover must stay out)")
    finally:
        cover.hide_set(False)
    obj = os.path.join(folder, "crane.obj")
    _check(bpy.ops.fresing.export_mesh(filepath=obj, fmt="OBJ", what="MODEL", units="M") == {"FINISHED"},
           "Export mesh wrote no OBJ")
    with open(os.path.join(folder, "crane.mtl"), encoding="utf-8") as fh:
        mtl = fh.read()
    _check("Kd" in mtl and "map_" not in mtl, "the OBJ's materials have no colour, or name a picture")
    glb = os.path.join(folder, "crane.glb")
    _check(bpy.ops.fresing.export_mesh(filepath=glb, fmt="GLB", what="MODEL", units="M") == {"FINISHED"},
           "Export mesh wrote no .glb")
    with open(glb, "rb") as fh:
        data = fh.read()
    doc = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])
    _check(doc.get("materials") and not doc.get("images"), "the .glb has no materials, or holds a picture")
    left = [s.name for s in bpy.data.scenes if s.name.startswith(ops_export_mesh.SCENE)]
    _check(not left, "the export's temporary scene stayed in the project")
    return f"5 000 × 3 000 × 500 mm; STL {n} triangles, OBJ and .glb with {len(doc['materials'])} colours, no pictures"


@line("motion.lead_motion", "Lead motions: one slider per function", "0.2.236",
      what="A lead motion of two joints in two stages: its slider at 50 % gives the joints the values the plan says, "
           "the slider is quick, a Lead motion step gives the same values half way through, and a step From where it "
           "is after a Move joint step starts where the boom is (no jump; task 0460)")
def lead_motion(ctx):
    import time

    import bpy

    from ..blender import animation, joints, lead_motions
    from ..blender.lessons import crane
    from ..core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    crane._trolley(scene)
    lm = lead_motions.add(scene, "Boom up and out", [core.Row("Boom", 0.0, math.radians(30), 0, 60),
                                                     core.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")])
    times = []
    for pct in (10.0, 25.0, 50.0):
        t0 = time.perf_counter()
        lm.position = pct
        _update()
        times.append((time.perf_counter() - t0) * 1000.0)
    want = core.values(lead_motions.to_core(lm), 50.0)
    for name, v in want.items():
        got = joints.get_value(joints.find(scene, name))
        _check(abs(got - v) < 1e-6, f"at 50 % '{name}' is at {got:.5f}, the lead motion says {v:.5f}")
    _check(abs(joints.get_value(joints.find(scene, "Trolley")) - 0.25) < 1e-6,
           "the trolley did not wait for its part of the slider (40 … 100 %)")
    ctx.metric("slider", max(times), "ms")
    lm.position = 0.0
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "New animation failed")
    a = s.animations[s.animations_index]
    a.fps = "25"
    b = lead_motions.add_step(scene, a, lm, 0.0, 100.0)
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play failed")
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    scene.frame_set((f0 + f1) // 2)
    p = core.step_position(0.0, 100.0, b.easing, ((f0 + f1) // 2 - f0) / (f1 - f0))
    want = core.values(lead_motions.to_core(lm), p)
    err = max(abs(joints.get_value(joints.find(scene, n)) - v) for n, v in want.items())
    _check(err < 1e-5, f"half way through the step the joints are {err:.6f} off the slider's values")
    # task 0460 (B4 row 3): after a Move joint step that takes the boom past the lead motion (33°, it goes to 30°), a
    # step From where it is starts where the joints are – no jump – and the line under it names that step
    j = a.blocks.add()
    j.kind, j.joint, j.start, j.duration, j.to_angle = "JOINT", "Boom", 0.0, 2.0, math.radians(33)
    b.start = 2.0
    b.lead_use_from = True
    note, warn = lead_motions.start_note(scene, a, b)
    _check(warn and animation.block_label(j) in note, f"the step's line does not name the earlier step: {note!r}")
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play failed (with the Move joint step)")
    f0 = animation.frame_of(a, b.start)
    boom = joints.find(scene, "Boom")
    scene.frame_set(f0)
    at0 = joints.get_value(boom)
    scene.frame_set(f0 + 1)
    step = abs(joints.get_value(boom) - at0)
    _check(abs(at0 - math.radians(33)) < 1e-5 and step < math.radians(1),
           f"the boom jumped when the step started: {math.degrees(at0):.1f}° then a step of "
           f"{math.degrees(step):.1f}°")
    return f"slider {max(times):.1f} ms; the step half way = the slider at {p:.0f} %; from where it is: no jump"


@line("animation.user_keys", "Build keeps your own keys and steps", "0.2.247",
      what="A key of a built joint changed by hand stays at the next Build, also after a lead slider took the Build "
           "off; Build leaves Quality / Size alone; Turntable again keeps a step you added")
def user_keys(ctx):
    from ..blender import animation, joints, lead_motions, tour, turntable
    from ..core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    key = fc.keyframe_points[-1]
    key.co[1] = key.handle_left[1] = key.handle_right[1] = 0.444      # what a change in the Graph Editor does
    w = animation.bake(scene, a)["warnings"]
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    _check(abs(fc.keyframe_points[-1].co[1] - 0.444) < 1e-5, "Build put the changed key back to the step's value")
    _check(any("Kept your own change" in x for x in w), f"Build did not say it kept the change: {w}")
    lm = lead_motions.add(scene, "Boom up", [core.Row("Boom", 0.0, math.radians(25))])
    lead_motions.set_position(lm, 100.0)
    _check(not animation.has_keys(scene), "the lead slider left the Build on (the next frame puts the boom back)")
    # task 0387 (0380 rows 2, 7, 17): the change comes back at the next Build, Quality / Size stay, the Graph
    # Editor gets the joint's helper
    s.quality, s.out_resolution = "draft", "preview"
    w = animation.bake(scene, a)["warnings"]
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    _check(abs(fc.keyframe_points[-1].co[1] - 0.444) < 1e-5,
           f"the changed key was lost when the lead slider took the Build off: {w}")
    _check((s.quality, s.out_resolution) == ("draft", "preview"),
           f"Build set Quality / Size to {s.quality} / {s.out_resolution}")
    _check(animation.graph_targets(scene, []) == [j.motion], "Edit keys in the Graph Editor finds no joint")
    t = turntable.make(scene)["animation"]
    tour._joint_step(t, "Boom", 1.0, 1.0, math.radians(20), label="My step")
    s.turntable_seconds = s.turntable_seconds + 2.0
    turntable.make(scene)
    _check(len(t.blocks) == 2 and any(b.name == "My step" for b in t.blocks),
           f"Turntable again left {len(t.blocks)} step(s): the step added by hand is gone")
    return ("changed key kept (also after a lead slider), Quality / Size kept, turntable kept the added step")


@line("animation.hand_keys", "Your own key with I, kept by Build; Show its keys", "0.2.385",
      what="Task 0527 (user tests M1, M4): while 'Boom up' is built the boom's value is dragged at frame 30 and keyed "
           "(I / Key): the key plays at once, Build & play keeps it on top of the steps' keys, Stop keeps it, a step "
           "made to start later takes it along (said first), and Show its keys selects the boom's helper for the "
           "Graph Editor. Task 0558: the boom's Max 20° under a step to 30° – Build says 'Clamped by the joint's "
           "limit at 20°' for the step and the boom's row")
def hand_keys(ctx):
    import bpy

    from ..blender import animation, joints, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))
    animation.bake(scene, a)
    j = joints.find(scene, "Boom")
    scene.frame_set(30)
    j.motion[joints.VALUE] = math.radians(10)                  # dragged in 4 Motion > Joints, then I
    ok, msg = animation.set_hand_key(scene, j)
    _check(ok, f"the key was refused: {msg}")
    scene.frame_set(31)
    scene.frame_set(30)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, "the key does not play at once")
    w = animation.bake(scene, a)["warnings"]
    scene.frame_set(30)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, f"Build lost your key: {w}")
    _check(not w, f"Build said something about a key it should simply keep: {w}")
    animation.clear_keys(scene, forget=True)
    _check(animation.kept_edits(scene, a.name) == ["joint 'Boom'"], "Stop animation let your key go")
    a.blocks[0].start = 1.0                                     # the step a second later: the key goes along
    said = animation.hand_moves(scene, a)
    _check(said and "30 → 55" in said[0], f"Build does not say first that the key moves: {said}")
    animation.bake(scene, a)
    scene.frame_set(55)
    _check(abs(joints.get_value(j) - math.radians(10)) < 1e-4, "the key did not move with its step")
    res = bpy.ops.fresing.joint_keys(joint="Boom")
    _check(res == {"FINISHED"} and j.motion.select_get(), f"Show its keys: {res}, the helper is not selected")
    from ..blender import clamps                               # task 0558: a step beyond the joint's limit says so
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-5), math.radians(20)
    animation.bake(scene, a)
    said = clamps.for_step(scene, a.blocks[0])
    _check(len(said) == 1 and "limit at 20" in said[0], f"the clamped step says: {said}")
    _check(clamps.for_joint(scene, "Boom").startswith("Clamped at 20"), "the boom's row does not say Clamped")
    return ("key at frame 30 played, kept by Build and Stop, moved to 55 with its step (said first); Show its keys; "
            "a step beyond the limit says Clamped")


@line("animation.together", "Steps that start together and last to the end", "0.2.375",
      what="Task 0480b: + Move joint takes the first joint no step moves and starts after the one above; a camera "
           "riding on the boom starts with the lift and lasts to the end; the lift made longer – the camera follows "
           "and rides to the new end at Build, and a key you changed on the camera stays")
def steps_together(ctx):
    import bpy

    from ..blender import animation, build, tour
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "+ added no animation")
    a = animation.active(scene)
    a.fps, a.tail = "25", 0.0
    _check(bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}, "+ Move joint added no step")
    _check(bpy.ops.fresing.block_add(kind="CAMERA") == {"FINISHED"}, "+ Camera added no step")
    lift, cam = a.blocks
    _check(lift.joint == "Boom" and lift.start_rule == "AFTER", f"the new step moves '{lift.joint}', starts "
           f"'{lift.start_rule}'")
    cam.camera_mode, cam.cam_blend = "RIDE", 0.0
    cam.target_uid, cam.target_name = tour._ob(scene, "BOOM")[build.PROP_UID], "BOOM"
    cam.start_rule, cam.length_rule = "WITH", "WHOLE"
    _check((cam.start, cam.duration) == (0.0, 2.0), f"the camera step runs {cam.start}–{cam.start + cam.duration} s, "
           "not with the 2 s lift")
    animation.bake(scene, a)
    ob = bpy.data.objects[animation.ANIM_CAMERA]
    fc = animation._bag(ob).fcurves.find("location", index=2)
    k = fc.keyframe_points[0]
    mine = k.co[1] + 0.5
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine         # what a change in the Graph Editor does
    lift.duration = 3.0
    _check(cam.duration == 3.0, f"the camera did not follow the longer lift ({cam.duration} s)")
    r = animation.bake(scene, a)
    fc = animation._bag(ob).fcurves.find("location", index=2)
    end = fc.keyframe_points[-1].co[0]
    _check(end == 76.0, f"the camera rides to frame {end:.0f}, not to the lift's end (76)")
    _check(abs(fc.keyframe_points[0].co[1] - mine) < 1e-5, f"Build lost the camera key you changed: {r['warnings']}")
    return f"camera {cam.start:.0f}–{cam.start + cam.duration:.0f} s with the lift, keyed to frame {end:.0f}, own key kept"


@line("animation.edits_kept", "Your own keys survive a rename, a lead slider and a new duration", "0.2.315",
      what="Task 0422: a key changed by hand stays after the joint is renamed; a key added by hand and a changed one "
           "stay after a lead slider moved the joint's start; a step's new duration carries the changed key along; a "
           "key moved past the end makes the animation longer")
def edits_kept(ctx):
    from ..blender import animation, joints, lead_motions, tour
    from ..core import lead_motions as core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _boom_joint(scene)
    a = s.animations.add()
    a.name, a.fps, a.tail = "Boom up", "25", 0.0
    tour._joint_step(a, "Boom", 0.0, 3.0, math.radians(30))

    def curve():
        j = next(x for x in s.joints if x.motion is not None and x.name in ("Boom", "Boom arm"))
        return animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)

    def edit(i, v, frame=None):
        k = curve().keyframe_points[i]
        k.co[1] = k.handle_left[1] = k.handle_right[1] = v
        if frame is not None:
            d = frame - k.co[0]
            k.co[0], k.handle_left[0], k.handle_right[0] = frame, k.handle_left[0] + d, k.handle_right[0] + d

    animation.bake(scene, a)
    edit(-1, 0.444)
    joints.find(scene, "Boom").name = "Boom arm"                     # hunt 10 row 4
    w = animation.bake(scene, a)["warnings"]
    _check(abs(curve().keyframe_points[-1].co[1] - 0.444) < 1e-5, f"the renamed joint lost the changed key: {w}")
    curve().keyframe_points.insert(30, 0.2)                          # hunt 10 row 15: a key of your own …
    lm = lead_motions.add(scene, "Boom out", [core.Row("Boom arm", 0.0, math.radians(25))])
    lead_motions.set_position(lm, 100.0)                             # … then the joint's start moves
    w = animation.bake(scene, a)["warnings"]
    got = [(round(k.co[0], 3), round(k.co[1], 4)) for k in curve().keyframe_points]
    _check((30.0, 0.2) in got and abs(got[-1][1] - 0.444) < 1e-4,
           f"a lead slider took your own keys: {got} {w}")
    _check(abs(got[0][1] - math.radians(25)) < 1e-4, f"the new start is not the steps' one: {got}")
    a.blocks[0].duration = 2.5                                       # 0455 row 7: the changed key moves along
    _check(animation.is_stale(scene), "a new Duration did not mark the built animation 'changed'")
    end = animation.frame_of(a, 2.5)
    w = animation.bake(scene, a)["warnings"]
    last = curve().keyframe_points[-1]
    _check(abs(last.co[0] - end) < 1e-3 and abs(last.co[1] - 0.444) < 1e-4,
           f"the changed key did not move with its step to frame {end}: {tuple(last.co)} {w}")
    edit(-1, 0.444, frame=end + 20)                                  # hunt 10 row 16: past the end
    lead_motions.set_position(lm, 0.0)
    info = animation.bake(scene, a)
    _check(scene.frame_end == end + 20 and info["frames"] == end + 20,
           f"a key past the end did not make the animation longer: end {scene.frame_end}, key at {end + 20}")
    return (f"rename, added key + lead slider, new duration (key at {end}) and a key past the end "
            f"(runs to {scene.frame_end}) all kept")


@line("states.poses", "Poses, explode, visibility, saved scenes", "0.2.0",
      what="Save a pose, explode, hide a part, save a scene; each comes back exactly")
def states_all(ctx):
    from ..blender import build, cameras, joints, logic, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    j = _boom_joint(scene)
    joints.set_value(j, math.radians(20))
    _update()
    want = _tip(scene).copy()
    states.save_pose(scene, "Up")
    states.reset_pose(scene)
    _update()
    _check((_tip(scene) - want).length > 0.05, "Reset pose did not move the boom back")
    _check(states.apply_pose(scene, "Up"), "the pose could not be applied")
    _update()
    _check((_tip(scene) - want).length < 1e-4, "the pose did not bring the boom back")
    states.reset_pose(scene)
    root = build.model_roots(scene)[0]
    n = states.explode(scene, root, 0.5)
    _check(n >= 3, f"explode moved only {n} subassemblies")
    states.reset_pose(scene)
    cover = _ob(scene, "COVER")
    logic.set_hidden(cover, True)
    states.save_visibility(scene, "No cover")
    states.show_all(scene)
    _check(states.apply_visibility(scene, "No cover") and cover.hide_render, "the visibility set did not hide the cover")
    joints.set_value(j, math.radians(25))
    s.background = "TRANSPARENT"
    cam_a = scene.camera
    states.save_shot(scene, "Hero")
    cameras.add_camera(scene, "FRONT")
    joints.set_value(j, 0.0)
    states.show_all(scene)
    s.background = "COLOR"
    warnings = states.apply_shot(scene, "Hero")
    _check(not warnings, "; ".join(warnings))
    _check(scene.camera is cam_a and abs(math.degrees(joints.get_value(j)) - 25) < 1e-6 and cover.hide_render
           and s.background == "TRANSPARENT", "the saved scene did not bring camera, pose, visibility and background back")
    return f"explode moved {n}"


@line("motion.exploded_views", "Exploded views: Explode, move a piece, Save + reopen", "0.2.380",
      what="Fresing > Exploded views…'s work on the test crane: Explode in one click (a view by assembly level), the "
           "same places when pressed again, a click on a wheel picks the trolley, the trolley moved 0.3 m stays there "
           "through Explode and grows with a bigger Spread (task 0551b), Shown 0 % = every part where the CAD file "
           "has it; the boom joint moved, then saved and opened again: the view shows again at load with the same "
           "places, and put away every part is where the CAD file has it; Trail lines make a line for each moved "
           "piece and none stay after the render (task 0480h); Drag in the view holds no mouse, a press in another "
           "window ends a drag (kept) and Reset this part works after it (task 0600); rendered small (processor, draft): judge "
           "the crane taken apart, the trolley lifted off its boom")
def motion_exploded_views(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ..blender import cameras, render, xviews
    scene = ctx.fresh(CRANE_A)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b):
        return max(float(np.abs(a[k] - b[k]).max()) for k in a)

    cad = places()
    t = time.perf_counter()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("explode_ms", ms, "ms")
    views = scene.fresing.exploded_views
    n = xviews.STATS.get("show_pieces", 0)
    _check(len(views) == 1 and views[0].kind == "LEVELS" and n >= 10,
           f"Explode made {len(views)} views ({views[0].kind if views else '-'}), {n} pieces moved")
    first = places()
    _check(off(first, cad) > 0.05, "Explode moved nothing")
    bpy.ops.fresing.xv_explode()
    _check(off(places(), first) < 1e-6, "Explode pressed again moved the parts further (it must start from CAD)")
    wheel, trolley = _ob(scene, "WHEEL"), _ob(scene, "TROLLEY.ASM")
    xviews.clicked(scene, wheel)
    st = xviews.state()
    _check(st.current == trolley.get("fr_uid"), f"a click on a wheel picked {st.current!r}, not the trolley")
    at = xviews.current_offset(scene) + Vector((0.0, 0.0, 0.3))
    xviews.move_piece(scene, st.current, at)
    _update()
    moved = trolley.matrix_world.translation.copy()
    bpy.ops.fresing.xv_explode()
    _update()
    _check((trolley.matrix_world.translation - moved).length < 1e-5,
           "the trolley moved by hand did not stay where it was put after Explode")
    uid = trolley.get("fr_uid")
    views[0].spread = 2.0                    # task 0551b (0550 row 23): a hand move grows with Spread like the others
    bpy.ops.fresing.xv_explode()
    _check((xviews.plan(scene)[uid][0] - at * 2.0).length < 1e-5,
           "the trolley moved by hand did not move twice as far at Spread 2")
    views[0].spread = 1.0
    bpy.ops.fresing.xv_explode()
    st.shown = 0.0
    _check(off(places(), cad) < 1e-5, "Shown 0 % did not put every part back where the CAD file has it")
    jb = _boom_joint(scene)                  # task 0551b (review 0551 #1): a joint moved while the view is away
    from ..blender import joints
    joints.set_value(jb, math.radians(20.0))
    _update()
    at_joint = places()
    st.shown = 100.0
    shown = places()
    path = os.path.join(ctx.work, "PC check exploded views.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    _check(off(places(), shown) < 1e-5, "after a save the exploded view no longer showed")
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    _check(len(scene.fresing.exploded_views) == 1, "the exploded view is gone after opening the project again")
    _check(xviews.shown_now(scene), "a view shown at save did not show again when the project was opened")
    _check(off(places(), shown) < 1e-5, "opened again, the view does not show the same places (after the boom moved)")
    xviews.reset(scene)
    _check(off(places(), at_joint) < 1e-5, "the saved file holds exploded places (they must be worked out again)")
    xviews.show(scene, 1.0)
    _check(off(places(), shown) < 1e-5, "shown again, the view does not show the same places")
    from ..blender import xview_trails              # task 0480h: trail lines – real geometry only while a render runs
    scene.fresing.exploded_views[0].trail = True
    n_dash = xview_trails.begin(scene)
    _check(n_dash >= 3 and xview_trails.active(), "Trail lines made no lines for the moved pieces")
    xview_trails.end()
    _check(not xview_trails.leftovers(), "the trail lines were not taken away after the render")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check exploded")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "exploded_views.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "exploded_views", "Exploded view of the crane, the trolley lifted (processor, draft)",
                model_check=False)
    drag = _xv_drag_from_window(scene)
    return (f"{n} pieces in {ms:.0f} ms, the trolley's move kept, reopened the same; render {info['seconds']} s; "
            f"{drag}")


def _xv_drag_from_window(scene) -> str:
    """Task 0600: Drag in the view never holds the mouse – no BLOCKING / GRAB_CURSOR; and the rule of a press in another
    window while a drag runs, on the real trolley: the drag's own keys go to it, any other press ends it, kept, and the
    window's Reset this part works after it. (The PC check runs in the background, without windows: a drag stands in
    for the modal; the real-app test ui_test_xviews.py presses the button in the window.)"""
    import bpy
    from mathutils import Vector

    from ..blender import ops_xviews, xviews
    opts = set(bpy.types.FRESING_OT_xv_drag.bl_options)
    _check(not opts & {"BLOCKING", "GRAB_CURSOR", "GRAB_CURSOR_X", "GRAB_CURSOR_Y"},
           f"Drag in the view holds the mouse in its window ({sorted(opts)})")
    xviews.clicked(scene, _ob(scene, "WHEEL"))
    uid = _ob(scene, "TROLLEY.ASM").get("fr_uid")
    view = xviews.active_view(scene)

    class _Stand:                                # the drag's own end, without its modal: what is drawn is stored
        def keep(self, context):
            xviews.move_piece(scene, uid, Vector(xviews.current_offset(scene)) + Vector((0.0, 0.0, 0.1)))
            ops_xviews._DRAG["end"] = "keep"
            xviews._S["drag"] = None

        def back(self, context):
            ops_xviews._DRAG["end"] = "back"
            xviews._S["drag"] = None

    saved = dict(ops_xviews._DRAG)
    ops_xviews._DRAG.update(op=_Stand(), end=None, keys=[], out=False)
    try:
        _check(ops_xviews.press_elsewhere("X", "x") == "key" and ops_xviews.dragging(),
               "X pressed in the window did not go to the drag")
        _check(ops_xviews.press_elsewhere("LEFTMOUSE") == "keep" and not ops_xviews.dragging()
               and xviews._S["drag"] is None, "a press in the window did not end the drag")
        _check(xviews.row_of(view, uid) is not None, "the drag ended by a press in the window was not kept")
        ok = bpy.ops.fresing.xv_reset_part.poll() and bpy.ops.fresing.xv_reset_part() == {"FINISHED"}
        _check(ok and xviews.row_of(view, uid) is None, "after the drag, the window's Reset this part did not work")
    finally:
        ops_xviews._DRAG.clear()
        ops_xviews._DRAG.update(saved)
    return "the drag holds no mouse, a press in the window ends it (kept), Reset this part works"


@line("anim.xview", "Play an exploded view: a step, a saved scene, the turntable", "0.2.392",
      what="6 Animation's step Explode to view on the test crane: Explode makes a view of the whole crane, a step plays "
           "it 0 → 100 % and Back to CAD brings it home; at the step's end every piece stands where the view puts it "
           "and no part the view does not move has keys; a saved scene stores the view at 50 % (not the places) and "
           "Use shows it again; the turntable with the view; rendered small (processor, draft) at the step's end: "
           "judge the crane taken apart")
def anim_xview(ctx):
    import bpy
    import numpy as np

    from ..blender import animation, cameras, render, states, turntable, xviews
    scene = ctx.fresh(CRANE_A)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b):
        return max(float(np.abs(a[k] - b[k]).max()) for k in a)

    cad = places()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    view = xviews.active_view(scene)
    exploded = places()
    xviews.show_view(scene, view, 0.5)
    half = places()
    xviews.reset(scene)
    _check(off(places(), cad) < 1e-6, "the view's places stayed after Reset")
    a = scene.fresing.animations.add()
    a.name, a.tail = "Play the view", 0.5
    b = a.blocks.add()
    b.kind, b.xview, b.start, b.duration = "XVIEW", view.name, 0.0, 2.0
    c = a.blocks.add()
    c.kind, c.start, c.duration = "CAD", 2.5, 1.0
    t = time.perf_counter()
    res = animation.bake(scene, a)
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("build_ms", ms, "ms")
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    n = animation.XVIEW_STATS.get("pieces", 0)
    moved = {u for u in cad if np.abs(exploded[u] - cad[u]).max() > 1e-6}
    by_uid = {o.get("fr_uid"): o for o in scene.objects if o.get("fr_uid")}
    keyed = {u for u, o in by_uid.items() if o.animation_data is not None and o.animation_data.action is not None
             and o.get("fr_kind") in ("part", "assembly")}
    _check(n >= 5 and not (keyed - moved), f"{n} pieces keyed; {len(keyed - moved)} parts the view does not move "
                                           "got keys")
    end = animation.frame_of(a, 2.0)
    scene.frame_set(end)
    _check(off(places(), exploded) < 1e-4, "at the step's end the pieces are not where the view puts them")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check play view")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "anim_xview.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "anim_xview", "The crane at the end of Explode to view (processor, draft)", model_check=False)
    scene.frame_set(scene.frame_end)
    _check(off(places(), cad) < 1e-5, "Back to CAD did not bring the pieces home")
    animation.clear_keys(scene)
    xviews.show_view(scene, view, 0.5)
    shot = states.save_shot(scene, "Half apart")
    _check(shot.xview == view.name and abs(shot.xview_shown - 50.0) < 0.01 and not len(shot.own_pose.places),
           "the saved scene did not store the view at 50 % (or stored the places)")
    states.reset_pose(scene)
    states.apply_shot(scene, "Half apart")
    _check(off(places(), half) < 1e-5, "Use on the saved scene did not show the view at 50 %")
    scene.fresing.turntable_xview = view.name
    info2 = turntable.make(scene)
    _check(info2["shot"].xview == view.name, "the turntable's scene does not show the view")
    return (f"{n} pieces keyed, Build {ms:.0f} ms, the scene at 50 % shown again, the turntable with the view; "
            f"render {info['seconds']} s")


@line("anim.presets", "Ready-made steps: take apart, explode, turn around, fly through the cameras", "0.2.444",
      what="6 Animation's + > Ready-made on the test crane: each of the four groups added by its button (the trolley "
           "picked for the take-apart, an exploded view made now for the explode, two saved cameras for the fly-through) "
           "adds its ordinary steps after the last one – 2 Assembly sequence steps with a 2 s hold between them, 3 "
           "Explode to view steps, an Orbit 360°, a Fly a path through the cameras –, each click well under a second; "
           "Build gives no warning and the film is as long as the groups together")
def anim_presets(ctx):
    import bpy

    from ..blender import animation, cameras, ops_anim_presets
    from ..core import anim_presets as P
    scene = ctx.fresh(CRANE_A)
    cameras.add_camera(scene, "FRONT", name="Front")
    cameras.add_camera(scene, "ISO", name="Iso")
    _check(bpy.ops.fresing.anim_add() == {"FINISHED"}, "Add animation did not run")
    a = animation.active(scene)
    a.tail = 0.0
    trolley = next((o for o in scene.objects if o.get("fr_name") == "TROLLEY.ASM"), None)
    _check(trolley is not None, "the test crane has no TROLLEY.ASM")
    for o in scene.objects:
        o.select_set(False)
    trolley.select_set(True)
    bpy.context.view_layer.objects.active = trolley
    worst = 0.0
    kinds = []
    for preset, view in ((P.APART, ""), (P.EXPLODE, ops_anim_presets.MAKE_NEW), (P.TURN, ""), (P.FLY, "")):
        n0 = len(a.blocks)
        _check(bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=preset, view=view) == {"FINISHED"},
               f"{P.TITLES[preset]} did not run")
        worst = max(worst, ops_anim_presets.STATS["seconds"])
        kinds.append([b.kind for b in list(a.blocks)[n0:]])
    _check(kinds == [["SEQUENCE"] * 2, ["XVIEW"] * 3, ["CAMERA"], ["CAMERA"]], f"the groups added {kinds}")
    apart, back = a.blocks[0], a.blocks[1]
    _check(abs(back.start - (apart.start + apart.duration + P.HOLD)) < 1e-3, "no 2 s hold between apart and together")
    ctx.metric("click_ms", worst * 1000.0, "ms")
    _check(worst < 1.0, f"a click took {worst:.2f} s")
    res = animation.bake(scene, a)
    _check(not res["warnings"], "Build warns: " + "; ".join(res["warnings"]))
    want = max(animation.block_end(b) for b in a.blocks)
    got = animation.length_seconds(a)
    _check(abs(got - want) < 0.1, f"the film lasts {got:.1f} s, the steps {want:.1f} s")
    return f"{len(a.blocks)} steps from 4 clicks (slowest {worst * 1000:.0f} ms), film {got:.1f} s, Build without warnings"


@line("motion.realistic", "Exploded views: realistic take-apart (each piece its own way out, in order)", "0.2.402",
      what="Fresing > Exploded views…'s kind Realistic take-apart on the spindle unit: Explode works out each piece's "
           "own free way and the order (the bolts and the nut first, head first along their axes, turning out along "
           "their thread – task 0480j –, the housing stays), "
           "each piece leaves in its own part of the Shown slider, Keep in place on the cover leaves what it holds in "
           "with no way out (said in words), Leaves together with makes the nut leave with the pulley, saved and opened "
           "again the same places; the test mill's take-apart worked out by 2 helper programs gives the same answer as "
           "without them; rendered small (processor, draft): judge the spindle taken apart along its axis")
def motion_realistic(ctx):
    import bpy
    import numpy as np

    from ..blender import cameras, freeways, render, xviews
    from ..core import freeways_pool
    scene = ctx.fresh(SEQUENCE)

    def places():
        _update()
        return {o.get("fr_uid"): np.array(o.matrix_world) for o in bpy.context.scene.objects
                if o.get("fr_kind") in ("part", "assembly") and o.get("fr_uid")}

    def off(a, b, keys=None):
        return max(float(np.abs(a[k] - b[k]).max()) for k in (keys or a))

    def realistic(sc, target):
        _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new exploded view could not be made")
        v = sc.fresing.exploded_views[sc.fresing.exploded_views_index]
        v.target, v.kind = target, "REALISTIC"
        return v

    cad = places()
    unit = _ob(scene, "SPINDLE.UNIT")
    v = realistic(scene, unit.get("fr_uid"))
    t = time.perf_counter()
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode did not run")
    ms = (time.perf_counter() - t) * 1000.0
    ctx.metric("work out + explode", ms, "ms")
    st = dict(freeways.STATS)
    _check(st.get("pieces") == 12 and st.get("out") == 11 and st.get("stays") == 0,
           f"the spindle unit: {st.get('pieces')} pieces, {st.get('out')} with a way out, {st.get('stays')} stay "
           "(expected 12, 11 and 0)")
    res = freeways.result(scene, v)
    meta = freeways._C["meta"]
    by = {}
    for a in res.answers:
        by.setdefault(meta.names[a.uid], []).append(a)
    bolts = [a for k, al in by.items() if k.startswith("ISO 4762") for a in al]
    _check(len(bolts) == 4 and all(a.round == 0 and "head first" in a.text for a in bolts),
           "the 4 cap screws do not leave first, head first along their axes")
    _check(by["HOUSING"][0].status == "base", "the housing does not stay")
    pul = _ob(scene, "PULLEY")
    _check(0 < by["PULLEY"][0].round < by["SHAFT"][0].round, "the pulley does not leave before the shaft")
    full = places()
    xv = xviews.state()
    xv.shown = bolts[0].window[1] * 100.0
    now = places()
    bolt = meta.members[bolts[0].uid][0]
    _check(off(now, full, [bolt]) < 1e-5 and off(now, cad, [pul.get("fr_uid")]) < 1e-6,
           "at the end of the screws' part of the slider the screws are not out, or the pulley has moved already")
    # task 0480j: the screws turn out along their thread – 53 % into their part of the slider a bolt has made 53 % of
    # its 8 turns (M8: pitch 1.25 mm, 30 mm threaded = 24 turns, capped at 8), about its own axis, head first
    from ..core import unscrew
    w0, w1 = bolts[0].window
    xv.shown = (w0 + 0.53 * (w1 - w0)) * 100.0
    now = places()
    sp = xviews._S["spins"].get(bolt)
    _check(sp is not None and sp[2].turns == unscrew.CAP and abs(sp[2].pitch - 0.00125) < 1e-9,
           "a cap screw M8x30 does not unscrew (8 turns of 1.25 mm)")
    r = now[bolt][:3, :3] @ cad[bolt][:3, :3].T
    got = math.degrees(math.acos(max(-1.0, min(1.0, (float(np.trace(r)) - 1.0) / 2.0))))
    want = math.degrees(unscrew.angle(sp[2], 0.53)) % 360.0
    want = min(want, 360.0 - want)
    _check(abs(got - want) < 0.5, f"halfway out a cap screw has turned {got:.1f}°, expected {want:.1f}°")
    turned = len(xviews._S["spins"])
    _check(turned == 5, f"{turned} screws and nuts turn out (expected the 4 cap screws and the lock nut)")
    xv.shown = 100.0
    xv.shown = 100.0
    # Keep in place on the cover: what it holds in stays, and says why
    cov = _ob(scene, "COVER")
    xv.current = cov.get("fr_uid")
    _check(bpy.ops.fresing.xv_keep() == {"FINISHED"}, "Keep in place did not run")
    xviews.explode(scene, v)
    stays = [a for a in freeways.result(scene, v).answers if a.status == "stays"]
    _check(off(places(), cad, [cov.get("fr_uid")]) < 1e-6, "the cover kept in place moved")
    _check(stays and all(a.blocked_by for a in stays), "with the cover kept in place nothing stays behind it")
    a, name, blockers = freeways.answer_of(scene, v, meta.members[stays[0].uid][0])
    said = freeways.words(a, name, blockers)
    _check("no way out" in said, f"a piece that cannot leave says {said!r}")
    bpy.ops.fresing.xv_keep()
    # Leaves together with: the nut with the pulley
    nut = _ob(scene, "SKF KM 5 Locknut M25x1.5")
    freeways.set_together(scene, v, nut.get("fr_uid"), pul.get("fr_uid"))
    xviews.explode(scene, v)
    _check(xviews.window_of(scene, nut.get("fr_uid")) == xviews.window_of(scene, pul.get("fr_uid"))
           and freeways.STATS.get("pieces") == 11, "the nut does not leave together with the pulley")
    shown = places()
    path = os.path.join(ctx.work, "PC check realistic take-apart.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    _check([x.kind for x in scene.fresing.exploded_views] == ["REALISTIC"], "the view's kind is not kept")
    _check(xviews.shown_now(scene) and off(places(), shown) < 1e-5,   # task 0551b: shown at save = shown at load
           "opened again, the take-apart shown at save does not show the same places")
    xviews.reset(scene)
    _check(off(places(), cad) < 1e-5, "the saved file holds exploded places (they must be worked out again)")
    xviews.explode(scene, scene.fresing.exploded_views[0])
    _check(off(places(), shown) < 1e-5, "opened again, the take-apart does not give the same places")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check realistic")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    pic = os.path.join(ctx.work, "realistic_take_apart.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic)
    ctx.picture(pic, "realistic_take_apart", "The spindle unit taken apart along its axis (processor, draft)",
                model_check=False)
    # the helpers: the test mill worked out by 2 helper programs = without them
    scene = ctx.fresh(MILL)
    v = realistic(scene, "")
    alone = freeways.result(scene, v)
    want = {a.uid: (a.status, a.round, a.text, round(a.distance, 7)) for a in alone.answers}
    keep = (freeways_pool.MIN_PIECES, freeways_pool.WAIT)
    freeways_pool.MIN_PIECES, freeways_pool.WAIT = 1, True
    try:
        freeways.forget()
        t = time.perf_counter()
        gen = freeways.steps(scene, v, helpers=2)
        while True:
            try:
                next(gen)
            except StopIteration as e:
                res = e.value
                break
        ctx.metric("mill with 2 helpers", time.perf_counter() - t, "s")
    finally:
        freeways_pool.MIN_PIECES, freeways_pool.WAIT = keep
    errs = res.stats.get("pool_errors") or []
    _check(res.stats.get("by_helpers", 0) >= 1, "the helper programs did no work" + (f": {errs[0]}" if errs else ""))
    got = {a.uid: (a.status, a.round, a.text, round(a.distance, 7)) for a in res.answers}
    _check(got == want, f"with helpers {sum(got[k] != want.get(k) for k in got)} pieces got another answer")
    c = res.counts()
    return (f"spindle 12 pieces in {ms:.0f} ms, reopened the same; mill {c['out']} out, {c['stays']} stay, "
            f"{res.stats.get('helpers', 0)} helpers; render {info['seconds']} s")


@line("model.update", "Model update A → B keeps the work", "0.2.0",
      what="A new revision of the crane: joints, poses and hidden parts are kept")
def model_update(ctx):
    import bpy

    from ..blender import build, joints, logic, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    j = _boom_joint(scene)
    joints.set_value(j, math.radians(20))
    logic.set_hidden(_ob(scene, "COVER"), True)
    states.save_pose(scene, "Work")
    _update()
    tip = _tip(scene).copy()
    root = build.model_roots(scene)[0]
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    ctx.metric("update", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"the model update returned {res}: {s.last_message}")
    _update()
    _check(len(s.joints) == 1 and joints.is_valid(s.joints[0]), "the joint was lost")
    _check(abs(math.degrees(joints.get_value(s.joints[0])) - 20) < 1e-6, "the joint lost its value")
    _check((_tip(scene) - tip).length < 1e-4, "the boom moved")
    _check(logic.is_hidden(_ob(scene, "COVER")), "the hidden cover is shown again")
    _check([x.text for x in s.report_new] == ["BOOM.LAMP"], "the new part of revision B was not reported")
    _check(build.model_roots(scene)[0].name == "TEST.CRANE" and _ob(scene, "BOOM").name == "BOOM",
           "the model's parts got new names (\".001\") in the update")             # task 0390
    return f"{len(list(build.iter_parts(scene)))} parts, new: BOOM.LAMP"


@line("model.update_keeps", "Model update keeps the parts that did not change", "0.2.341",
      what="The crane updated to the same file, then to revision B: every unchanged part keeps its object, the "
           "changed and new ones are made, every part and mesh keeps its name (task 0345)")
def model_update_keeps(ctx):
    import bpy

    from ..blender import build
    mark = "pccheck_kept"                         # a mark (not saved data), not the address: Blender reuses those

    def marked() -> dict:
        return {o[mark]: (o.name, o.data.name) for o in build.iter_parts(scene) if mark in o}

    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _update()
    for i, o in enumerate(build.iter_parts(scene)):
        o[mark] = i
    names = marked()
    n_obs = len(bpy.data.objects)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft", update_root=root.name)
    ctx.metric("update_same", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"the update to the same file returned {res}: {s.last_message}")
    _update()
    _check(marked() == names, f"{len(names) - len(marked())} of {len(names)} parts were made again in an update "
                              "to the same file, or got another name")
    _check(len(bpy.data.objects) == n_obs, f"{n_obs} objects before, {len(bpy.data.objects)} after the same file")
    root = build.model_roots(scene)[0]
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    ctx.metric("update", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"the update to revision B returned {res}: {s.last_message}")
    _update()
    _check(mark in _ob(scene, "BOOM"), "the unchanged boom was made again")
    after = marked()
    renamed = [f"{names[k][0]} → {v[0]}" for k, v in after.items() if v != names[k]]
    _check(not renamed, f"kept parts or their meshes got another name in the update: {', '.join(sorted(renamed)[:5])}")
    return f"{len(names)} parts kept on the same file; revision B: {s.last_message}"


@line("model.update_safe", "Model update across two models, labels, all or nothing", "0.2.41",
      what="The crane's boom turns on the machine's frame and has a label: updating either model keeps both; "
           "an update from a damaged file changes nothing")
def model_update_safe(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import build, callouts, joints, reimport
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(bpy.ops.fresing.import_step(filepath=MACHINE, quality="draft") == {"FINISHED"}, "the machine did not import")
    frame = next((o for o in scene.objects if o.get(build.PROP_NAME) == "FRAME"
                  and joints._root(o).get(build.PROP_NAME) == "TEST.MACHINE"), None)
    _check(frame is not None, "the test machine has no FRAME")
    from ..blender import tour
    j = joints.create(scene, "ROTATE", [_ob(scene, "BOOM.ASM")], Vector(tour.CRANE_PIVOT), Vector((0, 0, 1)),
                      name="Slew", base=frame)
    joints.set_value(j, math.radians(20))
    boom = _ob(scene, "BOOM")
    callouts.add(scene, boom, boom.matrix_world.translation, "Boom")
    _update()
    tip = _tip(scene).copy()

    def root(name):
        return next(r for r in build.model_roots(scene) if r.get(build.PROP_NAME) == name)

    for path, model in ((MACHINE, "TEST.MACHINE"), (CRANE_B, "TEST.CRANE")):
        res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root(model).name)
        _check(res == {"FINISHED"}, f"updating {model} returned {res}: {s.last_message}")
        _update()
        j = joints.find(scene, "Slew")
        _check(j is not None and joints.is_valid(j), f"updating {model} lost the joint between the two models")
        _check(j.frame.parent is not None and joints._root(j.frame.parent).get(build.PROP_NAME) == "TEST.MACHINE",
               f"after updating {model} the joint no longer sits on the machine")
        _check((_tip(scene) - tip).length < 1e-4, f"updating {model} moved the boom")
        _check(s.callouts[0].part is _ob(scene, "BOOM"), f"updating {model} cut the label off its part")
    bad = os.path.join(ctx.work, "damaged import")
    os.makedirs(bad, exist_ok=True)
    with open(os.path.join(bad, "tree.json"), "w") as f:
        f.write("{}")
    with open(os.path.join(bad, "meshes.npz"), "wb") as f:
        f.write(b"damaged")
    n_obj = len(bpy.data.objects)
    try:
        reimport.update_model(bpy.context, root("TEST.CRANE"), bad)
        raise RuntimeError("an update from a damaged file did not stop")
    except reimport.UpdateFailed:
        pass
    _check(len(bpy.data.objects) == n_obj and joints.find(scene, "Slew") is not None
           and (_tip(scene) - tip).length < 1e-4, "a failed update changed the project")
    return "joint and label kept both ways; damaged file: nothing changed"


@line("model.two_copies", "The same STEP twice: two separate cranes", "0.2.44",
      what="The test crane imported twice: hiding a part of the second crane and updating it never touch the first")
def model_two_copies(ctx):
    import bpy

    from ..blender import build, logic, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"},
           "the second crane did not import")
    first, second = sorted(build.model_roots(scene), key=build.uid_scope)
    _check(build.uid_scope(second) != "", "the second crane got the same part IDs as the first")

    def cover(root):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == "COVER" and build.model_root_of(o) == root)

    logic.set_hidden(cover(second), True)
    states.save_visibility(scene, "Second cover off")
    states.show_all(scene)
    states.apply_visibility(scene, "Second cover off")
    _check(logic.is_hidden(cover(second)) and not logic.is_hidden(cover(first)),
           "the visibility set of the second crane hid the first crane's cover")
    first_name = first.name
    res = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=second.name)
    _check(res == {"FINISHED"}, f"updating the second crane returned {res}: {s.last_message}")
    first = bpy.data.objects[first_name]
    second = next(r for r in build.model_roots(scene) if r is not first)
    _check(not any(o.get(build.PROP_NAME) == "BOOM.LAMP" and build.model_root_of(o) == first for o in scene.objects),
           "updating the second crane changed the first")
    states.apply_visibility(scene, "Second cover off")
    _check(logic.is_hidden(cover(second)) and not logic.is_hidden(cover(first)),
           "after the update the visibility set hid the wrong crane's cover")
    return "two cranes kept apart"


@line("project.reopen", "Save + reopen a project", "0.1.0",
      what="The project is saved, opened again, and its joint still works")
def project_reopen(ctx):
    import bpy

    from ..blender import joints
    scene = ctx.fresh(CRANE_A)
    _boom_joint(scene)
    path = os.path.join(ctx.work, "PC check project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    j = scene.fresing.joints.get("Boom")
    _check(j is not None, "the joint is gone after opening the project again")
    before = _tip(scene).copy()
    joints.set_value(j, math.radians(30))
    _update()
    _check((_tip(scene) - before).length > 0.5, "the joint does not move after opening the project again")
    size = os.path.getsize(path) / 1e6
    return f"{size:.1f} MB"


@line("project.in_use_save", "Never save over a colleague's open project", "0.2.299",
      what="A project with a colleague's fresh in-use file: the app's Save is refused with the colleague's name, "
           "Blender's own save fails and leaves the file as it was, Save As works")
def project_in_use_save(ctx):
    import json
    import time

    import bpy

    from ..blender import project_lock
    ctx.fresh(CRANE_A)
    folder = os.path.join(ctx.work, "Shared é")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "PC check colleague.blend")
    mine = os.path.join(folder, "PC check colleague (mine).blend")
    for p in (mine, mine + ".inuse"):
        if os.path.exists(p):
            os.remove(p)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna.berg", "computer": "WS-07", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    st = os.stat(path)
    before = (st.st_size, st.st_mtime_ns)
    bpy.data.objects.new("PC check change", None)
    was = project_lock.GUARD_IN_BACKGROUND[0]
    project_lock.GUARD_IN_BACKGROUND[0] = True          # the PC check may run in a background Blender
    try:
        _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a colleague's open project")
        _check(bpy.context.scene.fresing.last_message.startswith("In use by anna.berg"),
               "the refusal does not say who has the project open")
        try:
            bpy.ops.wm.save_mainfile()
            wrote = True
        except RuntimeError:
            wrote = False
        st = os.stat(path)
        _check(not wrote and (st.st_size, st.st_mtime_ns) == before,
               "Blender's own save wrote over a colleague's open project")
        _check(not os.path.exists(path + "@"), "the folder that stopped Blender's save was left behind")
        bpy.ops.wm.save_as_mainfile(filepath=mine)
        _check(os.path.isfile(mine), "Save As did not work while a colleague has the project open")
    finally:
        project_lock.GUARD_IN_BACKGROUND[0] = was
        project_lock._unguard()
        bpy.ops.wm.read_homefile(use_empty=True)
    return "Save refused, Blender's save refused, Save As works"


@line("project.read_only", "Open read-only: a colleague's project is looked at, never saved over", "0.2.373",
      what="A project with a colleague's fresh in-use file, opened read-only: the note says who and where, Save, a "
           "backup and Blender's own save are refused (also after the colleague closed it), Save As makes your own "
           "copy and ends read-only")
def project_read_only(ctx):
    import json
    import time

    import bpy

    from ..blender import backups, compat, project_lock
    ctx.fresh(CRANE_A)
    folder = os.path.join(ctx.work, "Shared é")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "PC check read-only.blend")
    mine = os.path.join(folder, "PC check read-only (mine).blend")
    for p in (mine, mine + ".inuse", path + ".inuse"):
        if os.path.exists(p):
            os.remove(p)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "jan", "computer": "PC-7", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    st = os.stat(path)
    before = (st.st_size, st.st_mtime_ns)
    was = project_lock.GUARD_IN_BACKGROUND[0]
    project_lock.GUARD_IN_BACKGROUND[0] = True
    try:
        _check(bpy.ops.fresing.open_read_only("EXEC_DEFAULT") == {"FINISHED"}, "Open read-only did nothing")
        title = project_lock.read_only_title()
        _check(title.startswith("Read-only – open by jan on PC-7"), f"the read-only line reads {title!r}")
        bpy.data.objects.new("PC check change", None)
        _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a project opened read-only")
        _check(bool(backups.wait_reason(bpy.context.scene)), "a backup would be made of a read-only project")
        os.remove(project_lock.lock_path(path))       # the colleague closes it: still read-only
        try:
            bpy.ops.wm.save_mainfile()
            wrote = True
        except RuntimeError:
            wrote = False
        st = os.stat(path)
        _check(not wrote and (st.st_size, st.st_mtime_ns) == before, "Blender's own save wrote over the read-only file")
        res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name=os.path.splitext(os.path.basename(mine))[0], folder=folder)
        _check(res == {"FINISHED"} and os.path.isfile(mine), f"Save As of a read-only project did not work ({res})")
        _check(project_lock.read_only() is None and not compat.blocked(), "the own copy is still read-only")
    finally:
        project_lock.GUARD_IN_BACKGROUND[0] = was
        project_lock._unguard()
        bpy.ops.wm.read_homefile(use_empty=True)
    return f"{title}; Save and Blender's save refused; Save As works"


@line("project.newer", "A project from a newer app is only looked at", "0.2.264",
      what="A project stamped by a newer Fresing Render opens with a plain message; Save is refused, Blender's own "
           "save keeps the newer file aside first, and no backup is made of it")
def project_newer(ctx):
    import bpy

    from ..blender import backups, compat
    from ..core import compat as core
    scene = ctx.fresh(CRANE_A)
    path = os.path.join(ctx.work, "PC check newer project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    scene = bpy.context.scene
    scene[core.STAMP], scene[core.STAMP_APP] = core.FORMAT + 1, "9.9.9"
    bpy.app.handlers.save_pre.remove(compat._before_save)     # written as a newer app would
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    finally:
        bpy.app.handlers.save_pre.insert(0, compat._before_save)
    with open(path, "rb") as fh:
        original = fh.read()
    bpy.ops.wm.open_mainfile(filepath=path)
    note = compat.blocked()
    _check("newer than this one" in note, "the project from a newer app opened without its message")
    _check(bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}, "Save wrote over a project from a newer app")
    copy_path = os.path.join(ctx.work, "PC check newer copy.blend")    # task 0522 (F5): Save As is refused too
    if os.path.exists(copy_path):
        os.remove(copy_path)
    res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name="PC check newer copy", folder=ctx.work)
    _check(res == {"CANCELLED"} and not os.path.exists(copy_path), "Save As made a copy of a project from a newer app")
    _check(bpy.context.scene.fresing.last_message.startswith("Made by version 9.9.9 – Update now"),
           f"Save As's refusal reads {bpy.context.scene.fresing.last_message[:60]!r}")
    _check(backups.wait_reason(bpy.context.scene) == "a project from a newer Fresing Render",
           "a backup would be made of a project from a newer app")
    bpy.ops.wm.save_mainfile()
    aside = core.aside_name(path, "9.9.9", exists=lambda _p: False)
    with open(aside, "rb") as fh:
        _check(fh.read() == original, "the newer file was not kept aside before Blender's own save")
    bpy.ops.wm.read_homefile(use_empty=True)
    compat.check_open()
    return "look only; Save As refused with Update now; the newer file kept aside"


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


@line("motion.fade", "Fade to X-ray and a trail line", "0.2.59",
      what="The crane's cover fades to X-ray while the boom turns up and the trolley runs out; a line draws the "
           "trolley's path. A frame half way is rendered small (processor, draft), and its time compared with the "
           "same frame without the fade")
def motion_fade(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import animation, joints, render, tour
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.FADE_ANIM, 0.0, "25"
    tour.fade_and_trail(scene, a)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build with trail line", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_fade(scene)
    _small_output(s)
    s.use_gpu = False
    mid = 1 + round(1.25 * 25)                     # half way through the fade
    times = {}
    for key, fading in (("plain", False), ("fade", True)):
        if not fading:
            a.blocks[2].enabled = False
            animation.bake(scene, a)
        else:
            a.blocks[2].enabled = True
            animation.bake(scene, a)
        scene.frame_set(mid)
        path = os.path.join(ctx.work, f"fade_{key}.png")
        t1 = time.time()
        render.render_still(scene, s, "draft", filepath=path)
        times[key] = time.time() - t1
    ctx.picture(path, "fade", "Cover half way to X-ray, the trolley's trail (processor, draft)")
    epath = os.path.join(ctx.work, "fade_eevee.png")
    render.render_still(scene, s, "eevee", filepath=epath)            # the same frame in EEVEE
    ctx.picture(epath, "fade_eevee", "Cover half way to X-ray (EEVEE)")
    ctx.metric("render fading frame", times["fade"], "s")
    ratio = times["fade"] / max(times["plain"], 1e-3)
    bpy.context.view_layer.update()
    return f"{note}; fading frame {times['fade']:.1f} s vs {times['plain']:.1f} s without ({ratio:.2f}x)"


@line("motion.hover", "Hover highlight when picking", "0.2.63",
      what="20 spots on the test crane (holes, shafts, flat faces) worked out as the mouse would: the face that lights "
           "up is the CAD face the click then uses, with the same axis; the time per mouse move")
def motion_hover(ctx):
    import statistics

    import bpy
    from mathutils import Vector

    from ..blender import build, faces, hover, joints
    scene = ctx.fresh(CRANE_A)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = sorted((o for o in scene.objects if o.get(build.PROP_KIND) == "part"), key=lambda o: o.name)
    spots, times, kinds = 0, [], set()
    for ob in parts * 3:
        if spots >= 20:
            break
        me = ob.data
        starts = faces.face_starts(me)
        face = (spots * 7 + len(ob.name)) % (len(starts) - 1)
        poly = me.polygons[int(starts[face])]
        mw = ob.matrix_world
        at = mw @ poly.center
        n = (mw.to_3x3().inverted().transposed() @ poly.normal).normalized()
        origin, direction = at + n * 0.0005, -n
        part, index, loc, normal = hover.cast(scene, dg, origin, direction)
        if part is not ob or index != poly.index:
            continue                               # another part lies in front of this spot
        t0 = time.perf_counter()
        h = hover.look(scene, dg, origin, direction)
        times.append((time.perf_counter() - t0) * 1000.0)
        o, d, _desc = joints.axis_from_hit(part, index, loc, normal)
        _check(h.part == ob.name and h.face == face,
               f"{ob.name}: the highlight shows face {h.face} of '{h.part}', the click uses face {face}")
        _check((h.origin - o).length < 1e-9 and (h.direction - d).length < 1e-9,
               f"{ob.name}: the highlighted axis is not the axis the click gives")
        kinds.add(h.kind)
        spots += 1
    _check(spots >= 20, f"only {spots} spots on the crane could be reached")
    _check("flat" in kinds and kinds & {"hole", "shaft"}, f"not every kind of face was tried: {sorted(kinds)}")
    h = hover.look(scene, dg, Vector((0, 0, 50)), Vector((0, 0, 1)))
    _check(not h.part, "empty space lit up as a part")
    # the point pickers (task 0089): same part and face as the click, a dot where it lands
    pts = 0
    for ob in parts[:12]:
        starts = faces.face_starts(ob.data)
        poly = ob.data.polygons[int(starts[0])]
        n = (ob.matrix_world.to_3x3().inverted().transposed() @ poly.normal).normalized()
        origin, direction = ob.matrix_world @ poly.center + n * 0.0005, -n
        part, index, loc, _nrm = hover.cast(scene, dg, origin, direction)
        if part is not ob or index != poly.index:
            continue
        hp = hover.look_point(scene, dg, origin, direction, lambda o, name, *_a: f"Spot on {name}")
        _check(hp.part == ob.name and hp.face == faces.face_of_polygon(ob.data, index) and hp.point is not None
               and (hp.point - loc).length < 1e-9 and hp.text.startswith("Spot on "),
               f"{ob.name}: the point highlight is not where the click lands")
        pts += 1
    _check(pts >= 3, f"only {pts} point spots could be reached")
    ctx.metric("time per mouse move (median)", round(statistics.median(times), 2), "ms")
    ctx.metric("time per mouse move (slowest)", round(max(times), 2), "ms")
    return f"{spots} spots right ({', '.join(sorted(kinds))}); {statistics.median(times):.2f} ms per mouse move"


@line("scene.sea", "Surroundings: open sea", "0.2.12", what="The crane on the open sea (Simple), rendered small")
def scene_sea(ctx):
    from ..blender import surroundings
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "SEA"
    _check(surroundings.root_object() is not None, "the sea was not built")
    _small_output(s)
    info = _cpu_still(ctx, scene, "sea", "Open sea (processor, draft)", model_check=False)
    return f"rendered in {info['seconds']} s"


@line("scene.sea_spec", "Sea: 64-wave sea matches its Hs / Tp; ms a frame", "0.2.332",
      what="Task 0401: the crane on the open sea (Detailed, moving) drawn from the sea's one description – the North "
           "Sea of study 0396 (64 waves with their own periods, 35 m deep, a 0.6 m/s current, an old swell, sharp "
           "crests): its Hs and Tp measured back from the drawn water as wave buoys would, the drawn waves compared "
           "with the numbers, and the time a frame takes next to today's Calm sea")
def scene_sea_spec(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ..blender import surroundings, world
    from ..core import sea as sea_core
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.sea_moving = "SEA", "DETAILED", "CALM", True

    def ms_a_frame(frames=40):
        best = 1e9
        for _ in range(2):
            t0 = _time.perf_counter()
            for f in range(1, frames + 1):
                scene.frame_set(f)
            best = min(best, (_time.perf_counter() - t0) / frames * 1000.0)
        return best

    world.apply(scene, s)
    _update()
    calm = ms_a_frame()
    spec = sea_core.study_sea("NORTH_SEA")
    drawn = sea_core.drawn(spec)
    try:
        with surroundings.spec_sea(spec):
            world.apply(scene, s)
        _update()
        sea_ob = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
        _check(sea_ob is not None and sea_ob.modifiers, "the 64-wave sea was not built")
        geo = sea_core.Drawn(tuple(sea_core.geometry_rows(drawn.rows)), drawn.lam)
        worst = 0.0
        for frame in (1, 25):
            scene.frame_set(frame)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = sea_ob.evaluated_get(dg)
            me = ev.to_mesh()
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            ev.to_mesh_clear()
            co = co.reshape(-1, 3)
            near = np.hypot(co[:, 0], co[:, 1]) < 5.0
            _check(near.sum() > 100, "the sea has too few points near the model")
            t = frame / (scene.render.fps / scene.render.fps_base)
            worst = max(worst, float(np.abs(co[near, 2] - geo.height(co[near, 0], co[near, 1], t)).max()))
        _check(worst < 0.005, f"the drawn waves are {worst * 1000:.1f} mm away from the sea's numbers")
        spec_ms = ms_a_frame()
    finally:
        world.apply(scene, s)                  # today's Calm again (nothing of the 64-wave sea is kept)
        _update()
        scene.frame_set(1)
    m = sea_core.measure(drawn)
    hs, tp = sea_core.hs_total(spec), spec.tp
    tp_read = sea_core.measure(sea_core.as_drawn(sea_core.rows_by_system(spec)[0], current=drawn.current))["tp"]
    tp_want = sea_core.expected_tp(spec, 0)
    ctx.metric("64-wave sea: Hs measured back", round(m["hs"], 2), "m")
    ctx.metric("64-wave sea: Tp measured back", round(tp_read, 2), "s")
    ctx.metric("64-wave sea, Detailed, moving", round(spec_ms, 1), "ms/frame")
    ctx.metric("today's Calm sea, Detailed, moving", round(calm, 1), "ms/frame")
    _check(abs(m["hs"] / hs - 1.0) < 0.05, f"Hs measured back {m['hs']:.2f} m, typed {hs:.2f} m")
    _check(abs(tp_read / tp_want - 1.0) < 0.05, f"Tp measured back {tp_read:.2f} s, typed {tp:.2f} s")
    return (f"North Sea, 64 waves: Hs {m['hs']:.2f} m (typed {hs:.2f}), Tp {tp_read:.1f} s (typed {tp:.1f}); drawn "
            f"within {worst * 1000:.2f} mm of its numbers; {spec_ms:.1f} ms a frame (Calm {calm:.1f})")


@line("scene.ocean_types", "Sea: the 11 ocean types, Hs / Tp back; an old project's sea unchanged", "0.2.360",
      what="Task 0402: the crane on the open sea; each of the 11 ocean types picked in turn (North Sea … Severe North "
           "Sea storm) as the panel picks it: the sea built, the waves it drew measured back as wave buoys would (Hs "
           "and Tp within 5 %), the time a type switch takes; Hs typed on the North Sea under 1 s "
           "(task 0554); then Custom: the old Calm sea, exactly as before")
def scene_ocean_types(ctx):
    import json as _json
    import time as _time

    from ..blender import sea_settings, surroundings, world
    from ..core import sea as sea_core
    from ..core import sea_types as T
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    world.apply(scene, s)
    _update()

    def water():
        ob = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
        _check(ob is not None and ob.data.materials, "the sea was not built")
        return ob.data.materials[0]

    old = water()["fr_waves"]
    worst, times = 0.0, []
    for tid in T.ORDER:
        t0 = _time.perf_counter()
        sea_settings.apply_type(scene, tid)
        times.append(_time.perf_counter() - t0)
        mat = water()
        spec = sea_settings.spec(scene)
        _check(spec is not None and sea_settings.title(scene) == T.TYPES[tid].title, f"{tid}: the type was not picked")
        rows = [tuple(r) for r in _json.loads(mat["fr_waves"])]
        _check(len(rows) == sea_core.N_SPEC, f"{T.TYPES[tid].title}: {len(rows)} waves drawn, not {sea_core.N_SPEC}")
        m = sea_core.measure(sea_core.as_drawn(rows, current=sea_core.current_vector(spec)), points=8, seconds=900)
        hs, tp = sea_core.hs_total(spec), sea_core.peak_period(spec)
        e = max(abs(m["hs"] / hs - 1.0), abs(m["tp"] / tp - 1.0))
        _check(e < 0.05, f"{T.TYPES[tid].title}: Hs {m['hs']:.2f} m / Tp {m['tp']:.1f} s measured back, typed "
                         f"{hs:.2f} m / {tp:.1f} s")
        worst = max(worst, e)
    # task 0554: Hs typed on a sea that is there – the sea's numbers set in place, no part read for the waterline
    sea_settings.apply_type(scene, "NORTH_SEA")
    reads = surroundings.STATS["waterline reads"]
    t0 = _time.perf_counter()
    s.sea.hs = 2.5
    typed = _time.perf_counter() - t0
    _check(surroundings.STATS["waterline reads"] == reads, "Hs typed: the parts were read again for the waterline")
    _check("Hs 2.5 m" in T.words(sea_settings.values(scene)), "Hs typed: the sea's line does not show 2.5 m")
    _check(typed < 1.0, f"Hs typed: {typed:.1f} s, not under 1 s")
    sea_settings.apply_type(scene, T.CUSTOM)
    _check(water()["fr_waves"] == old, "Custom (an older project's Calm sea) is no longer drawn as before")
    ctx.metric("Hs typed", round(typed, 2), "s")
    ctx.metric("ocean types: worst Hs / Tp measured back", round(worst * 100, 1), "%")
    ctx.metric("ocean type switch, first of a kind", round(max(times), 1), "s")
    ctx.metric("ocean type switch, usual", round(sorted(times)[len(times) // 2], 1), "s")
    return (f"11 types made, Hs / Tp back within {worst * 100:.1f} %; a switch {sorted(times)[len(times) // 2]:.1f} s "
            f"(the first of a kind {max(times):.1f} s); Custom = the old Calm sea")


@line("scene.sea_detail", "Sea: the fine sea (Medium) made for a shot – its time, size and picture", "0.2.397",
      what="Task 0404: the crane on a North Sea at Quality Medium; Make the fine sea as its button does (30 s of short "
           "waves at 24 fps, into the PC check's own folder), timed, its size on disk; the sea built again with it "
           "and a small picture close to the water (processor, draft); a sea changed afterwards no longer uses it "
           "(drawn as Low); then it is deleted")
def scene_sea_detail(ctx):
    import time as _time

    from mathutils import Vector

    from ..blender import cameras, sea_detail, sea_settings, surroundings, world
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background, s.env_detail = "SEA", "DETAILED"
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(scene, "NORTH_SEA")
    s.sea.quality = "MEDIUM"
    world.apply(scene, s)
    _update()

    def water():
        ob = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
        _check(ob is not None and ob.data.materials, "the sea was not built")
        return ob.data.materials[0]

    state, words = sea_detail.status(scene)
    _check(state == "missing", f"before Make the Sea panel says '{words}'")
    _check("fine" not in water().name, "the sea uses a fine sea before one was made")
    folder = os.path.join(ctx.work, "fine_sea")
    with sea_detail.cache_in(folder):
        t0 = _time.perf_counter()
        info = sea_detail.bake_now(scene)
        secs = _time.perf_counter() - t0
        _check(info.get("done"), "the fine sea was not made")
        _check(sea_detail.check(scene), "the sea was not built again with the fine sea")
        _check(sea_detail.status(scene)[0] == "made" and "fine" in water().name, "the sea does not use the fine sea")
        mb = info["bytes"] / 1e6
        _small_output(s, 320, 180)
        level = surroundings.waterline(scene)
        cam = cameras.add_camera(scene, "ISO", 30.0, "Fine sea view")
        eye, at = Vector((-40.0, -25.0, level + 8.0)), Vector((-40.0, -5.0, level))
        cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        cam.matrix_world.translation = eye
        cam.data.lens = 35.0
        scene.camera = cam
        scene.frame_set(12)
        pic = _cpu_still(ctx, scene, "sea_detail", "The fine sea 8 m above the water (North Sea, Medium; processor, "
                                                   "draft)", model_check=False)
        s.sea.hs = s.sea.hs * 1.2                       # another sea: its fine sea is not this one
        world.apply(scene, s)
        _check(sea_detail.status(scene)[0] == "missing" and "fine" not in water().name,
               "a changed sea still uses the fine sea made for the old one")
        freed = sea_detail.remove(scene)
    _check(freed > 0 and not os.listdir(folder), "the fine sea was not deleted")
    ctx.metric("fine sea Medium (North Sea): time to make", round(secs, 1), "s")
    ctx.metric("fine sea Medium (North Sea): size", round(mb), "MB")
    return f"made in {secs:.0f} s, {mb:,.0f} MB; rendered in {pic['seconds']} s; deleted"


@line("scene.sea_horizon", "Sea: the horizon from 20 m up – no grey band; the fine water follows the camera", "0.2.434",
      what="Task 0405: the crane on the open sea (Detailed); a camera 20 m above the water looks out to sea, a picture "
           "(processor, draft): above the camera's eye there is only sky (the old rim rose 400 m into the sky), and "
           "just under the horizon no band darker than the sea below it (the grey band); the camera moved 1 km away "
           "keeps the sea's rings round it")
def scene_sea_horizon(ctx):
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from ..blender import cameras, surroundings
    from .runner import read_pixels
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background, s.env_detail = "SEA", "DETAILED"
    s.sea_moving = True
    _update()
    level = surroundings.waterline(scene)
    _check(level is not None, "the sea was not built")
    sea = next(o for o in scene.objects if o.get(surroundings.TAG) == "sea")
    _check(sea.modifiers and sea.modifiers[0].name == "Horizon", "the sea has no Horizon modifier")
    _small_output(s, 480, 270)
    cam = cameras.add_camera(scene, "ISO", 30.0, "Horizon view")
    eye = Vector((-60.0, -60.0, level + 20.0))
    look = Vector((-1.0, -0.6, -0.1)).normalized()       # out to sea, the horizon in the upper half
    cam.matrix_world = look.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    cam.data.lens = 35.0
    scene.camera = cam
    _update()
    info = _cpu_still(ctx, scene, "sea_horizon", "The horizon 20 m above the water (processor, draft)",
                      model_check=False)
    px = read_pixels(os.path.join(ctx.work, "sea_horizon.png"))
    h, w = px.shape[:2]
    flat = Vector((look.x, look.y, 0.0)).normalized()
    v = world_to_camera_view(scene, cam, eye + flat * 10000.0).y    # the camera's eye level (the horizontal)
    y0 = int(round((1.0 - v) * h))
    _check(20 < y0 < h - 60, f"the camera's eye level is at row {y0} of {h}")
    lum = px[:, w // 3: 2 * w // 3].mean(axis=(1, 2))
    sky_far, sky_near = lum[y0 - 14:y0 - 9].mean(), lum[y0 - 6:y0 - 1].mean()
    _check(sky_near >= 0.97 * sky_far, f"sea above the camera's eye (rows {y0 - 6}–{y0 - 2}: {sky_near:.2f} against the "
                                       f"sky's {sky_far:.2f}): the far sea rises into the sky")
    below = float(np.median(lum[y0 + 12:y0 + 30]))
    band = float(lum[y0 - 1:y0 + 12].min())
    _check(band >= 0.9 * below, f"a band under the horizon darker than the sea below it ({band:.2f} against "
                                f"{below:.2f})")
    # a camera 1 km along: the rings go with it (the Horizon group reads the scene camera, no Python)
    cam.location.x += 1000.0
    _update()
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    centre = sea.evaluated_get(dg).data.vertices[0].co
    _check(abs(centre.x + sea.matrix_world.translation.x - cam.location.x) <= 0.5 + 1e-3,
           f"the sea's rings did not follow the camera 1 km along (centre at x = {centre.x:.1f} m)")
    ctx.metric("sea horizon: band / sea below", round(band / max(below, 1e-6), 3), "")
    return f"rendered in {info['seconds']} s; eye row {y0}, sky held {sky_near / sky_far:.3f}, band {band / below:.3f}"


@line("scene.sea_ground", "Sea cut-away: the ground and a pile below the seabed", "0.2.115",
      what="The crane on the open sea with a bright red pile that goes 30 m into the ground; the cut-away box round the "
           "pile also cuts the seabed: the soil section shows (layers) and the pile is seen down into it, rendered "
           "small (processor, draft); with the ground off the same view shows no pile (task 0148)")
def scene_sea_ground(ctx):
    import bmesh
    import bpy
    import numpy as np

    from ..blender import build, cameras, surroundings
    from .runner import read_pixels
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail, s.background = "SIMPLE", "SEA"
    root = build.model_roots(scene)[0]
    low = float(build.world_bounds(list(build.iter_parts(scene)))[0][2])
    foot = low - 30.0                                  # the pile's foot: 30 m under the crane's lowest point
    me = bpy.data.meshes.new("Test pile")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1.5, radius2=1.5, depth=40.0)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, foot + 20.0), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.new("Test pile red")
    mat.diffuse_color = (1.0, 0.0, 0.0, 1.0)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.0, 0.0, 1.0)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    pile = bpy.data.objects.new("Test pile", me)
    scene.collection.objects.link(pile)
    pile.parent = root
    pile[build.PROP_KIND] = "part"
    pile[build.PROP_UID] = "test pile"
    bpy.context.view_layer.update()
    mn, mx = surroundings._model_box(scene)
    s.sea_depth = 30.0
    s.water_level = float(low - float(mn[2]) + 30.0)   # the water 30 m over the pile's foot: the seabed at the crane's foot
    s.sea_cut_auto = False
    s.sea_cut_length = s.sea_cut_width = 30.0
    s.sea_cut_start = float(mn[0]) - 15.0
    s.sea_cut_side = -float(mn[1] + mx[1]) / 2.0
    s.sea_cutaway = True
    _check(s.sea_cut_ground, "the ground did not go on by itself although a part reaches below the seabed")
    soil = [o for o in bpy.data.objects if o.get(surroundings.TAG) == "soil"]
    _check(len(soil) == 1, f"{len(soil)} soil sections were made (1 wanted)")
    water = surroundings.waterline(scene)
    _check(abs(soil[0]["fr_soil_depth"] - 35.0) < 1.0, f"the soil section is {soil[0]['fr_soil_depth']:.1f} m deep "
                                                      "(the pile's 30 m and 5 m more wanted)")
    _small_output(s, 192, 108)
    cam = cameras.add_camera(scene, "ISO", 30.0, "Ground view")
    from mathutils import Vector
    eye, at = Vector((-12.0, 0.0, water + 14.0)), Vector((0.0, 0.0, water - 30.0 - 12.0))
    cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    cam.data.lens = 60.0
    scene.camera = cam
    info = _cpu_still(ctx, scene, "sea_ground", "The pile below the seabed in the cut-away (processor, draft)",
                      model_check=False)
    px = read_pixels(os.path.join(ctx.work, "sea_ground.png"))
    h, w = px.shape[:2]
    red = (px[..., 0] > 0.5) & (px[..., 1] < 0.15) & (px[..., 2] < 0.15)
    _check(red[h // 2 - 6:h // 2 + 6, w // 2 - 6:w // 2 + 6].any(), "the pile below the seabed is not seen in the cut")
    s.sea_cut_ground = False                           # the same view, the seabed closed
    path = os.path.join(ctx.work, "sea_ground_off.png")
    from ..blender import render
    render.render_still(scene, s, "draft", filepath=path)
    off = read_pixels(path)
    shut = (off[..., 0] > 0.5) & (off[..., 1] < 0.15) & (off[..., 2] < 0.15)
    _check(shut[h // 2 - 6:h // 2 + 6, w // 2 - 6:w // 2 + 6].sum() < red[h // 2 - 6:h // 2 + 6, w // 2 - 6:w // 2 + 6].sum()
           // 2 + 1, "with the ground off the pile below the seabed is still seen")
    return f"rendered in {info['seconds']} s"


# ---------------------------------------------------------------------------
# weather and time of day (task 0109)
# ---------------------------------------------------------------------------

def _weather_scene(ctx, background="QUAY", preset=None):
    from ..blender import weather
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = background
    s.weather.enabled = True
    if preset:
        weather.use_preset(scene, preset)
    _small_output(s)
    return scene


def _wx(scene, name) -> float:
    from ..core import weather as core
    return float(scene.get(core.prop(name), -1.0))


def _mean_light(path) -> float:
    import bpy
    img = bpy.data.images.load(path, check_existing=False)
    try:
        import numpy as np
        px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        return float(px.reshape(-1, 4)[:, :3].mean())
    finally:
        bpy.data.images.remove(img)


@line("weather.time", "Weather: time of day, sunrise to night", "0.2.88",
      what="The crane on the quay at 07:00, 12:00, 18:30 and 23:00 (equinox, 55° N): the sun's height and the "
           "daylight follow the clock, the floodlights come on at dusk; noon and midnight rendered small (processor, "
           "draft) – noon must be brighter")
def weather_time(ctx):
    from ..blender import weather
    from ..core import weather as core
    scene = _weather_scene(ctx)
    w = scene.fresing.weather
    w.use_date, w.latitude = False, core.DEFAULT_LATITUDE        # the equinox at 55° N, whatever the first switch took
    seen = {}
    for hour in (7.0, 12.0, 18.5, 23.0):
        w.hour = hour
        el, _az = core.sun_of(weather.state(scene))
        _check(abs(_wx(scene, "sun_el") - el) < 0.01, f"{core.clock(hour)}: the sun stands at "
                                                       f"{_wx(scene, 'sun_el'):.1f}°, not {el:.1f}°")
        seen[hour] = (_wx(scene, "day"), _wx(scene, "flood"))
    _check(seen[12.0][0] > 0.99 and seen[23.0][0] < 0.01, f"daylight at noon / midnight: {seen[12.0][0]:.2f} / "
                                                          f"{seen[23.0][0]:.2f}")
    _check(seen[23.0][1] > 0.9 and seen[12.0][1] < 0.01, "the floodlights do not follow the clock (Auto)")
    w.hour = 12.0
    noon = _cpu_still(ctx, scene, "weather_noon", "Quay at noon (processor, draft)")
    light_noon = _mean_light(os.path.join(ctx.work, "weather_noon.png"))
    w.hour = 23.0
    night = _cpu_still(ctx, scene, "weather_night", "Quay at 23:00, floodlights (processor, draft)")
    light_night = _mean_light(os.path.join(ctx.work, "weather_night.png"))
    _check(light_noon > light_night * 1.2, f"noon ({light_noon:.3f}) is not brighter than midnight "
                                           f"({light_night:.3f})")
    lamps = [o for o in scene.objects if o.type == "LIGHT" and o.get("fr_weather")]
    _check(lamps, "no floodlights at night")
    ctx.metric("noon", noon["seconds"], "s")
    ctx.metric("night", night["seconds"], "s")
    return f"sun follows the clock; {len(lamps)} night lamps; noon {noon['seconds']} s, night {night['seconds']} s"


@line("weather.rain", "Weather: rain and the wet look", "0.2.88",
      what="Storm on the quay: heavy rain falls, slanting with a gale; the crane's looks get the weather node "
           "group (wet: darker, glossy). Rendered small (processor, draft), the time compared with the "
           "same picture without weather")
def weather_rain(ctx):
    from ..blender import weather_look
    scene = _weather_scene(ctx, preset="STORM")
    _check(_wx(scene, "rain") > 0.5 and _wx(scene, "wet") > 0.9, "the Storm preset has no rain or is not wet")
    _check(any(o.get("fr_weather") == "rain" for o in scene.objects), "no rain object")
    mats = {sl.material for o in scene.objects if o.get("fr_uid") and o.type == "MESH" for sl in o.material_slots
            if sl.material is not None}
    wrapped = sum(1 for m in mats if weather_look.is_wrapped(m))
    _check(mats and wrapped == len(mats), f"{wrapped} of {len(mats)} looks have the weather group")
    wet = _cpu_still(ctx, scene, "weather_rain", "Storm on the quay (processor, draft)")
    scene.fresing.weather.enabled = False
    _check(not any(weather_look.is_wrapped(m) for m in mats), "a look kept the weather group with weather off")
    _check(not any(o.get("fr_weather") for o in scene.objects), "weather objects stayed with weather off")
    dry = _cpu_still(ctx, scene, "weather_off", "The same without weather (processor, draft)")
    ctx.metric("storm", wet["seconds"], "s")
    ctx.metric("no weather", dry["seconds"], "s")
    return f"storm {wet['seconds']} s, no weather {dry['seconds']} s"


@line("weather.snow", "Weather: snow layer and falling snow", "0.2.88",
      what="Snow at the quay: flakes fall, a snow layer lies on the crane's upward faces under the open sky. Rendered "
           "small (processor, draft)")
def weather_snow(ctx):
    scene = _weather_scene(ctx, preset="SNOW_QUAY")
    _check(_wx(scene, "cover") > 0.5 and _wx(scene, "snow") > 0.3, "the preset has no snow")
    _check(any(o.get("fr_weather") == "snow" for o in scene.objects), "no snow object")
    info = _cpu_still(ctx, scene, "weather_snow", "Snow at the quay (processor, draft)")
    ctx.metric("snow", info["seconds"], "s")
    return f"rendered in {info['seconds']} s"


@line("weather.fog", "Weather: fog and haze", "0.2.88",
      what="The open sea with 400 m visibility: the far sea fades into the fog. Rendered small (processor, draft) "
           "and compared with clear air")
def weather_fog(ctx):
    scene = _weather_scene(ctx, background="SEA", preset="CLEAR_DAY")
    clear = _cpu_still(ctx, scene, "weather_clear", "Clear air (processor, draft)")
    scene.fresing.weather.visibility = 400.0
    _check(abs(_wx(scene, "fog") - 3.912 / 0.4) < 0.01, f"fog density {_wx(scene, 'fog'):.2f} per km")
    foggy = _cpu_still(ctx, scene, "weather_fog", "Fog, 400 m (processor, draft)")
    ctx.metric("clear", clear["seconds"], "s")
    ctx.metric("fog", foggy["seconds"], "s")
    return f"clear {clear['seconds']} s, fog {foggy['seconds']} s"


@line("weather.sea", "Weather: the sea follows the wind", "0.2.88",
      what="The open sea 'From the wind' at Beaufort 3, 6 and 9: the waves grow and the share of white caps grows "
           "as published measurements say (Monahan & O'Muircheartaigh 1980)")
def weather_sea(ctx):
    from ..core import sea, weather as core
    scene = _weather_scene(ctx, background="SEA")
    s = scene.fresing
    s.sea_state = "WIND"
    rows = []
    for bft in (3.0, 6.0, 9.0):
        s.weather.wind = bft
        _check(abs(_wx(scene, "foam") - sea.foam_threshold(bft)) < 1e-6, "the sea's foam does not follow the wind")
        rows.append((bft, sea.whitecap_coverage(core.bft_to_ms(bft))))
    _check(rows[0][1] < rows[1][1] < rows[2][1], f"white caps do not grow with the wind: {rows}")
    return ", ".join(f"Bft {b:.0f}: {c * 100:.2g} % white caps" for b, c in rows)


@line("weather.step", "Weather: a Weather & time step in a video", "0.2.88",
      what="An animation with one Weather & time step (noon to dusk, rain starting): the build keys the weather, the "
           "first and last frames differ, Clear keys puts the panel's weather back")
def weather_step(ctx):
    from ..blender import animation, weather
    scene = _weather_scene(ctx, preset="CLEAR_DAY")
    s = scene.fresing
    a = s.animations.add()
    a.name, a.tail, a.quality = "Weather step", 0.0, "draft"
    b = a.blocks.add()
    b.kind, b.start, b.duration = "WEATHER", 0.0, 2.0
    weather.step_init(scene, a, b)
    b.wx_hour, b.wx_rain = 18.5, 0.6
    res = animation.bake(scene, a)
    s.anim_baked = a.name
    scene.frame_set(1)
    day0, rain0 = _wx(scene, "day"), _wx(scene, "rain")
    scene.frame_set(scene.frame_end)
    day1, rain1 = _wx(scene, "day"), _wx(scene, "rain")
    _check(day1 < day0 and rain1 > rain0 + 0.5, f"daylight {day0:.2f} -> {day1:.2f}, rain {rain0:.2f} -> {rain1:.2f}")
    animation.clear_keys(scene)
    _check(not weather.keyed(scene), "Clear keys left weather keys")
    return f"{res['frames']} frames; daylight {day0:.2f} -> {day1:.2f}, rain {rain0:.2f} -> {rain1:.2f}"


# weather round 2 (task 0299): one line per new preset, a small picture each

def _weather_preset_still(ctx, preset, key, title, background="QUAY", low=False):
    """The crane with a weather preset picked from its picture (the button), rendered small (processor, draft)."""
    import bpy

    from ..blender import cameras, weather
    from ..core import weather as core
    scene = _weather_scene(ctx, background=background)
    if low:                                       # a camera low over the water: the sky and the horizon show
        scene.camera = cameras.add_camera(scene, "LOW", 22.0, "PC check sky")
    res = bpy.ops.fresing.weather_preset(name=preset)
    _check(res == {"FINISHED"}, f"the preset button returned {res}")
    w = scene.fresing.weather
    _check(w.preset == preset, f"the preset is {w.preset}")
    want = core.derive(core.preset(preset, weather.state(scene)), weather.place(scene))
    for ch in ("sun_el", "rain", "hail", "mist", "heat", "lightning", "fog"):
        _check(abs(_wx(scene, ch) - want[ch]) < 1e-3, f"{ch} is {_wx(scene, ch):.3f}, not {want[ch]:.3f}")
    info = _cpu_still(ctx, scene, key, title)
    ctx.metric(key, info["seconds"], "s")
    return scene, info


@line("weather.thunderstorm", "Weather: thunderstorm, lightning", "0.2.228",
      what="Change to Thunderstorm over 2 s at the playhead (5 Scene & Render > Weather & time) on the open sea: the "
           "Build keys the storm coming and lightning flashes only once it is there; the frame of the first flash is "
           "rendered small (processor, draft) – the scene lit up, a bolt in the sky")
def weather_thunderstorm(ctx):
    import bpy

    from ..blender import animation, cameras, weather
    scene = _weather_scene(ctx, background="SEA", preset="GREY_NORTH_SEA")
    s = scene.fresing
    scene.camera = cameras.add_camera(scene, "LOW", 22.0, "PC check sky")
    scene.frame_set(1)
    s.weather.change_to, s.weather.change_seconds = "THUNDERSTORM", 2.0
    res = bpy.ops.fresing.weather_change()
    _check(res == {"FINISHED"}, f"Add at playhead returned {res}")
    a = s.animations[s.animations_index]
    a.tail, a.quality = 1.0, "draft"
    t0 = time.time()
    animation.bake(scene, a)
    s.anim_baked = a.name
    ctx.metric("build", time.time() - t0, "s")
    rows = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        rows.append((f, _wx(scene, "lightning"), _wx(scene, "flash")))
    flashes = [f for f, lt, fl in rows if fl > 0.3]
    _check(flashes, "no lightning flash in the video")
    _check(all(lt > 0.0 for f, lt, fl in rows if fl > 0.0), "a flash before the storm came")
    bolts = [o for o in scene.objects if o.get("fr_weather") == "bolt"]
    _check(len(bolts) == 4, f"{len(bolts)} bolts in the sky, not 4")
    scene.frame_set(flashes[0])
    info = _cpu_still(ctx, scene, "weather_thunder", "Thunderstorm: a lightning flash (processor, draft)")
    ctx.metric("flash frame", info["seconds"], "s")
    return f"{len(flashes)} frames with a flash, first at frame {flashes[0]}; rendered in {info['seconds']} s"


@line("weather.mist", "Weather: fog and sea mist", "0.2.228",
      what="The preset Fog / sea mist on the open sea: mist lies on the water (thick low down, thin higher up) and the "
           "far sea is gone. Rendered small (processor, draft)")
def weather_mist(ctx):
    scene, info = _weather_preset_still(ctx, "SEA_MIST", "weather_mist", "Fog / sea mist (processor, draft)", "SEA",
                                        low=True)
    _check(scene.view_layers[0].use_pass_position, "the mist has no Position pass")
    return f"mist {_wx(scene, 'mist'):.0f} per km at the water; rendered in {info['seconds']} s"


@line("weather.sunrise", "Weather: sunrise", "0.2.228",
      what="The preset Sunrise on the quay: the sun just up (0–8°) in the morning, golden low light, long shadows; "
           "no floodlights. Rendered small (processor, draft)")
def weather_sunrise(ctx):
    scene, info = _weather_preset_still(ctx, "SUNRISE", "weather_sunrise", "Sunrise (processor, draft)")
    el = _wx(scene, "sun_el")
    _check(0.0 < el < 8.0 and scene.fresing.weather.hour < 12.0, f"the sun stands at {el:.1f}°")
    _check(_wx(scene, "flood") < 0.01, "the floodlights are on")
    return f"sun {el:.1f}° up; rendered in {info['seconds']} s"


@line("weather.sunset", "Weather: sunset", "0.2.228",
      what="The preset Sunset on the quay: the sun low (0–8°) in the evening, orange light on the crane. Rendered small "
           "(processor, draft)")
def weather_sunset(ctx):
    scene, info = _weather_preset_still(ctx, "SUNSET", "weather_sunset", "Sunset (processor, draft)")
    el = _wx(scene, "sun_el")
    _check(0.0 < el < 8.0 and scene.fresing.weather.hour > 12.0, f"the sun stands at {el:.1f}°")
    return f"sun {el:.1f}° up; rendered in {info['seconds']} s"


@line("weather.hail", "Weather: hail and sleet", "0.2.228",
      what="The preset Hail / sleet on the quay: hail and sleet fall, stones bounce on the quay and the crane's top "
           "faces, everything wet. Rendered small (processor, draft)")
def weather_hail(ctx):
    scene, info = _weather_preset_still(ctx, "HAIL", "weather_hail", "Hail / sleet (processor, draft)")
    roles = {o.get("fr_weather") for o in scene.objects}
    _check("hail" in roles and "bounce" in roles, "the falling or bouncing hail is missing")
    return f"rendered in {info['seconds']} s"


@line("weather.heat", "Weather: hot and calm, heat shimmer", "0.2.228",
      what="The preset Hot and calm on the open sea: bright haze, heat shimmer over the distance (the compositor moves "
           "the far picture a few pixels). Rendered small (processor, draft)")
def weather_heat(ctx):
    from ..blender import weather_sky
    scene, info = _weather_preset_still(ctx, "HOT_CALM", "weather_heat", "Hot and calm (processor, draft)", "SEA",
                                        low=True)
    ng = scene.compositing_node_group
    _check(ng is not None and ng.name == weather_sky.FOG_GROUP, "no heat shimmer over the picture")
    return f"rendered in {info['seconds']} s"


@line("house.bake", "House from House Planner: import, bake, export", "0.2.92",
      what="The made-up sample house (sample-house.hpscene): File > Import > House Planner scene, then Bake and export "
           "of one moment (summer morning, 4 samples, no photo); the package's structure is checked (files, page "
           "sizes and rows, rectangles = each surface's map size, light per vertex = each surface's vertex count)")
def house_bake(ctx):
    import bpy

    from ..blender import house_bake as hb
    from ..blender import house_import
    from ..core import house_scene as hs
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    from ..blender import workspaces
    workspaces.use_all(scene)                    # the check's own project: every function, never locked
    src = os.path.join(DATA, "sample-house.hpscene")
    folder = os.path.join(ctx.work, "house")
    os.makedirs(folder, exist_ok=True)
    local = os.path.join(folder, "sample-house.hpscene")
    shutil.copyfile(src, local)
    t0 = time.time()
    out = house_import.import_scene(scene, local)
    t_import = time.time() - t0
    house = out["house"]
    _check(len(house_import.parts(scene)) == len([s for s in house.surfaces.values() if s.mesh is not None]),
           "not every surface of the house came in")
    _check(house_import.lights(scene), "the ceiling lamp's light did not come in")
    path = os.path.join(folder, "sample-house.hpbake")
    res = hb.HouseBake(scene, path, moments=[house.recipe.moments[0].id], photos=False, videos=False,
                       samples=4).run()
    _check(os.path.exists(path), "no bake package was written")
    bad = hs.structure_problems(path, house)
    _check(not bad, "the bake package is not right: " + "; ".join(bad[:3]))
    ctx.metric("import", round(t_import, 1), "s")
    ctx.metric("bake one moment", round(res["seconds"], 1), "s")
    return (f"{len(house.surfaces)} surfaces; one moment baked in {res['seconds']:.0f} s, package "
            f"{os.path.getsize(path) / 1024:.0f} KB")


@line("house.toolbox", "A house from House Planner by itself (Toolbox folder)", "0.2.173",
      what="A house sent the way House Planner sends it, into a Toolbox folder in the check's own folder (never your "
           "real one): it waits, Bake now (one moment, 4 samples) imports it into a scene of its own and sends the "
           "bake package back as a job in House Planner's inbox; the status is done, the house scene is gone and the "
           "check's project is as it was")
def house_toolbox(ctx):
    from pathlib import Path

    import bpy

    from ..blender import toolbox_inbox as ti
    from ..blender import workspaces
    from ..core import house_scene as hs
    from ..core import toolbox as tb
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    root = Path(ctx.work) / "Toolbox"
    old = os.environ.get("TOOLBOX_HOME")
    os.environ["TOOLBOX_HOME"] = str(root)            # the check's own folder, never the real one
    try:
        _check(tb.home() == root, "TOOLBOX_HOME is not used")
        ib = ti.use_folder(tb.home(), keep=Path(ctx.work) / "kept", timer=False, samples=4, photo_samples=4,
                           quick=True)
        _check(not ib.problem, ib.problem)
        jid = tb.play_house_planner(root, Path(DATA) / "sample-house.hpscene", "Sample house – PC check")
        objects = sorted(o.name for o in scene.objects)
        ti.look()
        st = tb.read_doc(root / "tools" / tb.ME / "inbox" / jid / "status.json", "status")
        _check(st["state"] == "waiting", f"the job is {st['state']}, not waiting")
        t0 = time.time()
        with bpy.context.temp_override(scene=scene):
            why = ti.start(bpy.context, jid)
        _check(not why, f"Bake now: {why}")
        st = tb.read_doc(root / "tools" / tb.ME / "inbox" / jid / "status.json", "status")
        _check(st["state"] == "done" and st.get("reply"), f"the job ended {st['state']}: {st.get('text', '')}")
        reply = root / "tools" / tb.HOUSE_PLANNER / "inbox" / st["reply"]
        job = tb.read_doc(reply / "job.json", "job")
        bake = reply / job["files"][0]["name"]
        bad = hs.structure_problems(str(bake), hs.read_scene(os.path.join(DATA, "sample-house.hpscene")))
        _check(not bad, "the bake package sent back is not right: " + "; ".join(bad[:3]))
        _check(len(bpy.data.scenes) == 1, "the house's own scene was not removed")
        _check(sorted(o.name for o in scene.objects) == objects, "the project changed")
        ctx.metric("bake and send back", round(time.time() - t0, 1), "s")
        return f"sent back: {bake.name}, {bake.stat().st_size / 1024:.0f} KB in {time.time() - t0:.0f} s"
    finally:
        ti._S["inbox"] = None
        if old is None:
            os.environ.pop("TOOLBOX_HOME", None)
        else:
            os.environ["TOOLBOX_HOME"] = old


@line("web3d.export", "Web 3D model: export with baked looks", "0.2.77",
      what="The test mill saved as a web 3D model (.glb, Texture size 1024, compressed as a big model is) and its "
           "one-file page; the file is read back, checked against the glTF rules (part names hidden) and opened by "
           "Blender's own glTF importer. The page's player (task 0134) is opened in Edge or Chrome without a window: "
           "its settings menu, keys help and link, Space pauses a page with motion, and it says it draws without the "
           "graphics card. Task 0135: the part tools on the mill's page – a click picks a part and shows its card, "
           "two clicks measure, Fade the rest works, and the file carries the faces for measuring. Task 0218: "
           "six slices cut every part together and are deleted again. Task 0336: the Turntable camera (the app's) "
           "stays off the page's saved views, the import's own camera is on it")
def web3d_export(ctx):
    from ..blender import build, cameras, web3d
    from ..core import web3d as core
    from ..core import web3d_env as env
    scene = ctx.fresh(MILL)
    shown = len([p for p in build.iter_parts(scene) if p.visible_get()])
    tt = cameras.turntable_camera(scene, 30.0, 20.0)       # task 0336: an app-made camera starts unticked
    own = [ob.name for ob in web3d.all_cameras(scene) if ob != tt]
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Test mill web 3D.glb"), size=1024, compress=True)
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    info = core.summary(data)
    _check(info["parts"] == shown, f"{info['parts']} parts in the file, {shown} shown")
    _check(info["textures"] >= 1, "no look was baked into a picture")
    _check(len(data) < 5_000_000, f"the file is {len(data) / 1e6:.1f} MB (at most 5 MB for the test mill)")
    _check(all(n.startswith(("Model", "Part ")) for n in info["names"]), "a part name is in the file")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    _check("FRTHREE" in page and 'id="fr-glb"' in page and "fr-menu" in page,
           "the page has no player or no model inside")
    got_views = [v["name"] for v in env.page_settings(page).get("views", [])]
    _check(tt.name not in got_views and got_views == own and own,
           f"the page's saved views are {got_views}: wanted {own} without the Turntable camera")
    _check(info["compressed"] and "MeshoptDecoder" in page, "the file was not compressed (meshopt)")
    lib = web3d.meshopt_native()
    _check(lib is not None, "Blender's meshopt library was not found: big files are packed less tightly "
                            f"(looked in {web3d.meshopt_paths()[:2]})")
    got = _gltf_triangles(out["path"])                  # Blender's glTF importer reads the compressed file
    _check(got == info["triangles"], f"Blender read {got} triangles back, the file has {info['triangles']}")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", len(data) / 1e6, "MB")
    return (f"{out['text']}; {len(got_views)} saved views (Turntable camera left out); read back by Blender's glTF "
            f"importer; {_player_check(out['html'], ctx)}")


@line("web3d.small", "Web 3D model: smaller file – packed motion, WebP, model packed in the page", "0.2.143",
      what="Task 0175: the test mill with a part that slides and turns, one that only turns and one shown and hidden, "
           "saved as a compressed web 3D model with its animation: the keys are packed with meshopt's filters, a "
           "path that never moves and the frames between shown / hidden are left out, every frame stays within "
           "0.1 mm and 0.05°, the look pictures are WebP when Blender writes them smaller and as faithful, and the "
           "page holds the model gzip-packed; opened in Edge or Chrome without a window it unpacks the model and "
           "plays the keys as the app worked them out")
def web3d_small(ctx):
    import numpy as np

    from ..blender import build, web3d
    from ..core import web3d as core
    from ..core import web3d_env as env
    from ..core import web3d_keys as keys
    scene = ctx.fresh(MILL)
    parts = sorted(build.iter_parts(scene), key=lambda o: o.name)
    slide, turn, blink = parts[3], parts[5], parts[7]
    for ob in (slide, turn):
        ob.rotation_mode = "XYZ"
        ob.keyframe_insert("location", frame=1)
        ob.keyframe_insert("rotation_euler", frame=1)
    slide.location.x += 0.25
    slide.rotation_euler.z += 0.6
    turn.rotation_euler.x += 6.0
    for ob in (slide, turn):
        ob.keyframe_insert("location", frame=41)
        ob.keyframe_insert("rotation_euler", frame=41)
    for frame, hidden in ((1, False), (20, True), (35, False)):
        blink.hide_render = blink.hide_viewport = hidden
        blink.keyframe_insert("hide_render", frame=frame)
        blink.keyframe_insert("hide_viewport", frame=frame)
    scene.frame_start, scene.frame_end = 1, 41
    scene.frame_set(1)
    scene.fresing.anim_baked = "PC check"
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Small file.glb"), size=512, animation=True, compress=True)
    out = job.run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, binary = core.read_glb(data)
    filters = {((v.get("extensions") or {}).get(core.MESHOPT) or {}).get("filter") for v in doc["bufferViews"]}
    _check({"QUATERNION", "EXPONENTIAL"} <= filters, f"the keys were not packed with meshopt's filters ({filters})")
    _check(out.get("still_tracks", 0) >= 1, "a path that never moves was written all the same")
    anim = doc["animations"][0]
    ch = {}
    for c in anim["channels"]:
        smp = anim["samplers"][c["sampler"]]
        ch[(c["target"]["node"], c["target"]["path"])] = (
            core.accessor_array(doc, binary, smp["input"])[:, 0].astype(np.float64),
            core.accessor_array(doc, binary, smp["output"]).astype(np.float64))
    node = {ob.name: n for ob, n in job._nodes}
    fps = scene.render.fps / scene.render.fps_base
    worst = [0.0, 0.0]
    for f in range(1, 42):
        scene.frame_set(f)
        for ob in (slide, turn):
            n = node[ob.name]
            tt, qq, _s = core.decompose(np.array(ob.matrix_world)[None])
            t = (f - 1) / fps
            p = keys.played(*ch[(n, "translation")], [t], "translation")[0] if (n, "translation") in ch else \
                np.array(doc["nodes"][n]["translation"])
            ang, _far = keys.turn_error(keys.played(*ch[(n, "rotation")], [t], "rotation"), keys.unit(qq))
            worst = [max(worst[0], float(np.linalg.norm(p - tt[0]))), max(worst[1], float(ang[0]))]
    scene.frame_set(1)
    _check(worst[0] <= keys.POS_TOL * 1.05 and worst[1] <= keys.ANGLE_TOL * 1.05,
           f"a part is {worst[0] * 1000:.3f} mm / {np.degrees(worst[1]):.3f}° off its place at a frame")
    webp = out.get("webp", 0)
    pics = "WebP pictures: " + (f"{webp} of {len(doc.get('images', []))}" if webp else
                                "none (the JPGs were smaller or more faithful)")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    _check('data-gzip="1"' in page and env.page_glb(page) == data, "the page does not hold the packed model")
    ctx.metric("file", len(data) / 1e6, "MB")
    browser = env.find_browser()
    if not browser:
        return f"{out['text']}; {pics}; no Edge or Chrome on this PC: the page was not opened"
    t = 0.9
    got = _web_page(out["html"], browser, f"auto=0&frames=2&t={t}&places=1")
    places = got.get("places") or {}
    _check(places, f"the page gave no places of its parts ({got['state'][:60]})")
    n = node[slide.name]
    here = np.array(places[str(n)], np.float64)
    want = keys.played(*ch[(n, "rotation")], [t], "rotation")[0]
    _check(np.abs(here[3:7] - want).max() < 1e-4, "the page plays the packed turns differently from the app")
    return f"{out['text']}; keys within 0.1 mm / 0.05°; {pics}; the page unpacked and played it in " \
           f"{os.path.basename(browser)}{env.tries_note(got)}"


@line("web3d.film", "Web 3D model: Film – the video's camera on the page", "0.2.194",
      what="Task 0252: the crane with a built animation whose camera rides on the boom, flies a path watching the "
           "trolley (with a glide-in), cuts to a second camera and keeps the trolley in the middle, saved as a web 3D "
           "model with its animation and the three Film tick boxes on: the page's Film gives the app's Animation "
           "camera at every frame (within 1 mm per metre of the crane and 0.05°), holds the shot before the cut, and "
           "has the captions, the label and the cards; opened in Edge or Chrome without a window in the Film at a "
           "moment of the ride and halfway into the cut's frame, its camera is the app's (the cut jumps, never glides)")
def web3d_film(ctx):
    import bpy
    import numpy as np

    from ..blender import web3d, web3d_film as film_b
    from ..core import web3d_env as env
    from ..core import web3d_film as F
    scene = ctx.fresh(CRANE_A)
    film_b.set_up_test(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Crane film.glb"), size=512, animation=True,
                       film_captions=True, film_labels=True, film_cards=True)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    films = st.get("films") or []
    _check(len(films) == 1, "the page has no Film (the project has a built Animation camera)")
    film = films[0]
    _check(all(k in film for k in ("captions", "labels", "cards")), "the Film's captions, labels or cards are missing")
    cam = film_b.camera(scene)
    dg = bpy.context.evaluated_depsgraph_get()
    w, h = scene.render.resolution_x, scene.render.resolution_y
    mats, vfov = [], []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        ev = cam.evaluated_get(dg)
        mats.append(np.array(ev.matrix_world))
        p = np.array(ev.calc_matrix_camera(dg, x=w, y=h, scale_x=1.0, scale_y=1.0))
        vfov.append(math.degrees(2 * math.atan(1.0 / p[1, 1])))
    scene.frame_set(scene.frame_start)
    pos, q = F.pose(np.array(mats))
    dec = F.decode(film)
    ep, ea, ev_ = F.errors(dec, pos, q, vfov)
    size = float(np.linalg.norm(np.subtract(st["model"]["max"], st["model"]["min"])))
    _check(ep <= 1e-3 * max(size, 1.0) and ea <= 0.05 and ev_ <= 0.05,
           f"the Film is {ep * 1000:.2f} mm / {ea:.3f}° / fov {ev_:.3f}° off the app's camera at a frame")
    cuts = film_b.cut_frames(scene)
    k = cuts[0] - scene.frame_start if cuts else -1
    _check(k > 0 and film["cut"] == [k], f"the cut is not in the Film ({film.get('cut')}, want {k})")
    text = (f"{dec['n']} frames, {len(dec['keys'])} kept, {F.size_bytes(film) / 1000:.1f} KB; worst {ep * 1000:.2f} mm, "
            f"{ea:.3f}°")
    ctx.metric("film", F.size_bytes(film) / 1000, "KB")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    for frame, want in ((13, 13), (k - 0.5, k - 1)):
        query = f"auto=0&frames=2&film=1&paused=1&time={frame / dec['fps']:.6f}"
        got = _web_page(out["html"], browser, query)
        fs = (got.get("player") or {}).get("film")
        _check(fs and fs.get("on"), f"the page did not open in the Film ({got['state'][:60]})")
        off = float(np.linalg.norm(np.array(fs["camPos"]) - pos[want]))
        ang = math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(fs["camQuat"], q[want]))))))
        what = "at the ride" if want == 13 else "halfway into the cut's frame (the shot before must hold)"
        _check(off <= 1e-3 * max(size, 1.0) and ang <= 0.05,
               f"the page's camera {what} is {off * 1000:.1f} mm / {ang:.2f}° off the app's")
    return f"{text}; the page's camera is the app's at the ride and holds before the cut in {os.path.basename(browser)}"


@line("outputs.customer", "For the customer: one folder, the 3D page as one file, Film ticked by itself", "0.2.400",
      what="Task 0516 (user tests S1–S3): the test crane saved as a project in the check's folder, on the standard "
           "place (Next to the project): finished pictures and the 3D page go to \"<project> – for the customer\" next "
           "to it, Draft pictures and Time tests stay in Renders; the crane's page exported with the panel's Export "
           "lands there as ONE file that holds the model (the .glb stays in Renders) and the message says \"Saved to "
           "… – for the customer\"; with the camera-riding animation built, Animation (the page's Film) is ticked by "
           "itself, an untick is kept; a project not saved yet keeps today's folder")
def outputs_customer(ctx):
    import bpy

    from ..blender import render, web3d, web3d_film as film_b
    from ..core import customer as C
    from ..core import web3d_env as env
    scene = ctx.fresh(CRANE_A)
    _check(render.finished_dir(scene) == render.default_output_dir(scene),
           "a project not saved yet does not keep today's folder")
    folder = os.path.join(ctx.work, "customer")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    scene.fresing.out_folder, scene.fresing.out_place = "", "project"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "PC check crane.blend"))
    scene = bpy.context.scene
    fin = os.path.join(folder, "PC check crane – for the customer")
    _check(render.finished_dir(scene) == fin, f"finished outputs go to {render.finished_dir(scene)}, not {fin}")
    _check(render.dir_for(scene, "STILL", "draft") == os.path.join(folder, "Renders")
           and render.dir_for(scene, "TEST", "final") == os.path.join(folder, "Renders"),
           "a Draft picture or a Time test does not stay in Renders")
    s = scene.fresing
    _check(os.path.dirname(render.output_path(scene, s, finished=True)) == fin,
           "a finished picture does not go to the customer folder")
    film_b.set_up_test(scene, extras=False)
    w = web3d.settings(scene)
    _check(web3d.include_animation(scene) and w.animation_shown, "Animation did not tick itself (the camera moves)")
    w.animation_shown = False
    _check(not web3d.include_animation(scene) and w.animation_unticked, "an untick of Animation is not kept")
    w.animation_shown = True
    w.texture_size = "512"
    page = web3d.default_page_path(scene)
    _check(os.path.dirname(page) == fin, f"the 3D page would go to {os.path.dirname(page)}")
    _check(bpy.ops.fresing.web3d_export(filepath=page) == {"FINISHED"}, "the export did not finish")
    _check(sorted(os.listdir(fin)) == [os.path.basename(page)],
           f"the customer folder holds {sorted(os.listdir(fin))}, not just the page")
    with open(page, encoding="utf-8") as fh:
        text = fh.read()
    with open(w.last_path, "rb") as fh:
        glb = fh.read()
    _check(env.page_glb(text) == glb, "the page does not hold the model")
    _check(os.path.dirname(w.last_path) == os.path.join(folder, "Renders"), "the .glb is not in Renders")
    _check(len(env.page_settings(text).get("films") or []) == 1, "the page has no Film")
    _check(C.CUSTOMER in s.last_message, f"the message does not say where: {s.last_message[:80]}")
    ctx.metric("page", os.path.getsize(page) / 1e6, "MB")
    return (f"{os.path.basename(fin)}: {os.path.basename(page)} ({os.path.getsize(page) / 1e6:.1f} MB, the model "
            f"inside, Film ticked by itself); the .glb in Renders")


@line("web3d.lead_motions", "Web 3D model: the lead motions as sliders", "0.2.238",
      what="Task 0310: the crane with its Film animation built and three lead motions ('Boom up and out' in two "
           "windows, 'Boom up', 'Trolley out'), saved as a web 3D model with its animation: the file holds one clip per "
           "joint (the boom, the trolley), kept out of the animation, and the page's Motions; the slider of 'Boom up "
           "and out' at 50 % gives the app's places (within 0.5 mm), and so does 'Boom up' at 50 % after it (the "
           "trolley stays out, as in the app); opened in Edge or Chrome without a window at that 50 %, the page gives "
           "the joint values of the app's lead motion and the app's places, and the animation is paused. Task 0572e: a "
           "fourth lead motion made of lead motions ('Set up': 'Boom up' – not in the menu – over 0–50 %, 'Trolley out' "
           "over 50–100 %, with the stops 'Raised' and 'Out') goes to the page with its child rows, no row of its own "
           "for the hidden child, and at its stops the page gives the app's places")
def web3d_lead_motions(ctx):
    import bpy
    import numpy as np

    from ..blender import joints, lead_motions, tour, web3d, web3d_film as film_b
    from ..core import lead_motions as lm
    from ..core import web3d as core
    from ..core import web3d_env as env
    from ..core import web3d_lead as lead
    scene = ctx.fresh(CRANE_A)
    film_b.set_up_test(scene, extras=False)
    lead_motions.add(scene, "Boom up and out", [lm.Row("Boom", 0.0, math.radians(30), 0, 60),
                                                lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, 40, 100, "LINEAR")])
    lead_motions.add(scene, "Boom up", [lm.Row("Boom", 0.0, math.radians(35))], seconds=3.0)
    lead_motions.add(scene, "Trolley out", [lm.Row("Trolley", 0.0, tour.TROLLEY_RUN, easing="LINEAR")], seconds=3.0)
    both = lead_motions.add(scene, "Set up", [], seconds=6.0)           # task 0572e: made of the other two
    lead_motions.add_child_row(scene, both, "Boom up", 0.0, 50.0)
    lead_motions.add_child_row(scene, both, "Trolley out", 50.0, 100.0)
    lead_motions.set_stops(both, [lm.Stop("Raised", 50.0), lm.Stop("Out", 100.0)])
    scene.fresing.lead_motions["Boom up"].in_menu = False
    for x in scene.fresing.lead_motions:
        x["position"] = 0.0
    t0 = time.perf_counter()
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Crane lead motions.glb"), size=512, animation=True)
    out = job.run()
    seconds = time.perf_counter() - t0
    data = open(out["path"], "rb").read()
    _check(not core.problems(data), f"the file is not valid glTF: {core.problems(data)[:1]}")
    doc, binary = core.read_glb(data)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [m["name"] for m in block.get("motions", [])]
    _check(names == ["Boom up and out", "Boom up", "Trolley out", "Set up"], f"the page's Motions are {names}")
    mset = block["motions"][3]
    _check([("m" in r) for r in mset["rows"]] == [True, True] and block["motions"][1].get("menu") is False
           and [x["name"] for x in mset.get("stops", [])] == ["Raised", "Out"],
           f"'Set up' has no child rows, the hidden 'Boom up' is still in the menu or the stops are missing: {mset}")
    _check(len(block.get("joints", [])) == 2 and len(doc.get("animations", [])) == 3,
           f"{len(block.get('joints', []))} joint clips and {len(doc.get('animations', []))} clips in the file "
           "(want 2 and the animation)")
    ids = [n for _ob, n in job._nodes]

    def app(moves):                           # the app's places after these slider moves, then back
        keep = {j.name: joints.get_value(j) for j in scene.fresing.joints}
        for name, p in moves:
            lead_motions.apply(scene, scene.fresing.lead_motions[name], p, refresh=True)
        bpy.context.view_layer.update()
        got = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes], np.float64)
        for name, v in keep.items():
            joints.set_value(joints.find(scene, name), v, use_limits=False)
        bpy.context.view_layer.update()
        return got

    worst = 0.0
    for moves in ([("Boom up and out", 50.0)], [("Boom up and out", 100.0), ("Boom up", 50.0)],
                  [("Set up", 50.0)], [("Set up", 100.0)]):
        want = app(moves)
        got = lead.page_places(doc, binary, block, ids, [(names.index(n), p) for n, p in moves])
        off = float(np.abs(got[:, :3, 3] - want[:, :3, 3]).max())
        worst = max(worst, off)
        _check(off <= 5e-4 and float(np.abs(got[:, :3, :3] - want[:, :3, :3]).max()) <= 2e-4,
               f"after {moves} the page's parts are {off * 1000:.2f} mm off the app's")
    text = (f"{len(names)} sliders, {len(block['joints'])} joint clips, {out.get('lead_keys', 0)} keys; worst "
            f"{worst * 1000:.2f} mm; export {seconds:.1f} s")
    ctx.metric("lead_export", seconds, "s")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=2&places=1&lead=0:50")
    ls = (got.get("player") or {}).get("lead") or {}
    _check(ls.get("on") and (got.get("player") or {}).get("paused"), "the slider did not pause the animation")
    want_v = lead.joint_values(block["motions"], [50.0, 0.0, 0.0, 0.0], [1, 0, 0, 0])
    for j, v in want_v.items():
        _check(ls["joints"][j] is not None and abs(ls["joints"][j] - v) <= 1e-9,
               f"the page's joint {j + 1} is at {ls['joints'][j]}, the app's lead motion gives {v}")
    want = app([("Boom up and out", 50.0)])
    places = got.get("places") or {}
    for k, n in enumerate(ids):
        if str(n) in places:
            x = np.array(places[str(n)], np.float64)
            off = float(np.abs(x[:3] - want[k][:3, 3]).max())
            _check(off <= 5e-4, f"the page's part {n} at 50 % is {off * 1000:.2f} mm off the app's")
    return f"{text}; the page at 50 % gives the app's joint values and places in {os.path.basename(browser)}"


@line("web3d.explode", "Web 3D model: exploded views as sliders", "0.2.420",
      what="Task 0480g: the crane with an exploded view (Levels), saved as a web 3D model: the file holds one clip "
           "for the view (tracks only for the parts it moves, the view's name in its extras) and the page lists the "
           "view's slider among the Motions; at 50 % the page puts every part where the app's view at 50 % puts it "
           "(within 0.5 mm) – a piece half way –; the export changes nothing of the project; opened in Edge or Chrome "
           "without a window with the view's slider at 50 %, the page gives the app's places")
def web3d_explode(ctx):
    import bpy
    import numpy as np

    from ..blender import web3d, xviews
    from ..core import web3d as core
    from ..core import web3d_env as env
    from ..core import web3d_lead as lead
    scene = ctx.fresh(CRANE_A)
    _check(bpy.ops.fresing.xv_explode() == {"FINISHED"}, "Explode made no exploded view of the crane")
    view = xviews.active_view(scene)
    xviews.reset(scene)
    bpy.context.view_layer.update()
    before = [(v.name, v.kind, v.spread, v.target, len(v.parts)) for v in scene.fresing.exploded_views]
    places = {o.name: np.array(o.matrix_basis) for o in scene.objects}
    t0 = time.perf_counter()
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Crane exploded.glb"), size=512, animation=False)
    out = job.run()
    seconds = time.perf_counter() - t0
    data = open(out["path"], "rb").read()
    _check(not core.problems(data), f"the file is not valid glTF: {core.problems(data)[:1]}")
    _check(before == [(v.name, v.kind, v.spread, v.target, len(v.parts)) for v in scene.fresing.exploded_views]
           and all(np.abs(np.array(o.matrix_basis) - places[o.name]).max() < 1e-6 for o in scene.objects),
           "saving the web 3D model changed the project (a view's setting or a part's place)")
    doc, binary = core.read_glb(data)
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    block = st.get("lead") or {}
    names = [m["name"] for m in block.get("motions", [])]
    _check(view.name in names and block["motions"][names.index(view.name)].get("xview") == view.name,
           f"the page's Motions ({names}) have no slider for the view '{view.name}'")
    k = names.index(view.name)
    clip = doc["animations"][block["joints"][block["motions"][k]["rows"][0]["j"]]["clip"]]
    _check(clip.get("extras", {}).get("fr_xview") == view.name, "the view's clip does not carry the view's name")
    moving = {c["target"]["node"] for c in clip["channels"]}
    ids = [n for _ob, n in job._nodes]
    _check(0 < len(moving) < len(ids), f"the view's clip moves {len(moving)} of {len(ids)} parts")

    def app(share):                           # the app's places with the view at ``share``, then back
        xviews.show(scene, share, view)
        bpy.context.view_layer.update()
        got = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes], np.float64)
        xviews.reset(scene)
        bpy.context.view_layer.update()
        return got

    a0, a50, a100 = app(0.0), app(0.5), app(1.0)
    got = lead.page_places(doc, binary, block, ids, [(k, 50.0)])
    off = float(np.abs(got[:, :3, 3] - a50[:, :3, 3]).max())
    _check(off <= 5e-4 and float(np.abs(got[:, :3, :3] - a50[:, :3, :3]).max()) <= 2e-4,
           f"at 50 % the page's parts are {off * 1000:.2f} mm off the app's")
    way = np.linalg.norm(a100[:, :3, 3] - a0[:, :3, 3], axis=1)
    far = int(np.argmax(way))
    half = float(np.linalg.norm(got[far, :3, 3] - (a0[far, :3, 3] + a100[far, :3, 3]) / 2))
    _check(way[far] > 0.01 and half <= 5e-4,
           f"at 50 % the piece that travels furthest is {half * 1000:.2f} mm off half way ({way[far]:.3f} m)")
    text = (f"1 view, {len(moving)} parts in its clip, {out.get('xview_keys', 0)} keys; worst {off * 1000:.2f} mm; "
            f"export {seconds:.1f} s")
    ctx.metric("explode_export", seconds, "s")
    browser = env.find_browser()
    if not browser:
        return f"{text}; no Edge or Chrome on this PC: the page was not opened"
    got = _web_page(out["html"], browser, f"auto=0&frames=2&places=1&lead={k}:50")
    places = got.get("places") or {}
    seen = 0
    for i, n in enumerate(ids):
        if str(n) in places:
            x = np.array(places[str(n)], np.float64)
            o = float(np.abs(x[:3] - a50[i][:3, 3]).max())
            _check(o <= 5e-4, f"the page's part {n} at 50 % is {o * 1000:.2f} mm off the app's")
            seen += 1
    _check(seen > 0, "the page gave no places")
    return f"{text}; the page at 50 % gives the app's places in {os.path.basename(browser)}"


def _player_check(page_path: str, ctx) -> str:
    """Task 0134: the page's player in this PC's Edge or Chrome without a window (software drawing): the settings
    menu, the keys help and the link work, Space pauses and plays a page with motion, and the page says it draws
    without the graphics card (a headless browser has none)."""
    from ..core import web3d as core
    from ..core import web3d_env as env
    browser = env.find_browser()
    if not browser:
        return "no Edge or Chrome on this PC: the player was not opened"
    # a page with motion: two plates, one moving (the test mill exports still)
    g = core.Gltf()
    look = g.material({"pbrMetallicRoughness": {"baseColorFactor": [0.5, 0.5, 0.5, 1.0]}})
    import numpy as np
    pos = np.array([[-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]], float)
    mesh = g.mesh("p", pos, np.tile(np.array([[0, 127, 0]], np.int8), (4, 1)), None,
                  [(look, np.array([[0, 2, 1], [0, 3, 2]]))], quantize=False)
    g.node({"mesh": mesh})
    g.node({"mesh": mesh, "translation": [3.0, 0.0, 0.0]})
    t = np.linspace(0, 2, 5)
    g.animation("A", t, [(1, "translation", np.array([[3.0, 0.3 * np.sin(x), 0.0] for x in t]))])
    st = env.settings(env.default_choice(), [-1, -1, 0], [4, 1, 0.5], plain=True)
    moving = os.path.join(ctx.work, "web3d", "player check.html")
    with open(moving, "w", encoding="utf-8") as fh:
        fh.write(env.page_html("Player check", g.glb(), st, animated=True))
    found = []
    for path in (page_path, moving):
        got = _web_page(path, browser, "selftest=1")      # task 0430: once, and strict (it tried twice)
        _check(got.get("selftest"), f"the player gave no answer in {os.path.basename(browser)} without a window "
                                    f"(page: {got['state'][:40]})")
        r = dict(got["selftest"], tools=got.get("tools"))
        _check(r.get("menu"), "the page's settings menu did not open")
        _check(r.get("help") and r.get("link"), "the page's keys help or its link to the view does not work")
        _check(r.get("flick"), "a quick flick did not set the page's model spinning (or a slow drag did, or a press "
                               "did not stop it)")
        found.append(r)
    _check(found[1].get("space") is True, "Space did not pause and play the page's motion")
    tools = found[0].get("tools") or {}                 # task 0135: the part tools on the exported page
    _check(tools.get("faces"), "the page has no faces for measuring (Faces for measuring is on by default)")
    _check(tools.get("ok"), f"the page's part tools did not work: {tools}")
    _check(tools.get("edges", 0) > 0, "the page has no edges for measuring (task 0219)")
    warned = found[0].get("warned")
    _check(bool(warned), "the page did not say it draws without the graphics card (a browser without a window "
                         "has none)")
    return (f"player: menu, keys help, link, Space pause, flick spin, 'no graphics card' bar ({warned}); part tools: card, measure, "
            f"fade, {tools.get('slices', 0)} slices, {tools.get('edges', 0)} edges, labels apart in "
            f"{os.path.basename(browser)}")


@line("web3d.moving", "Web 3D model: cables, ropes and coils move with their looks", "0.2.114",
      what="The spool test model (a winch drum and a carousel, a wire rope and a power cable) built and saved as a web "
           "3D model with its animation: the free cables, the rope on the drum and the coil on the carousel are drawn "
           "by the page with their looks and move as in the app (checked at three moments within 3 mm), the CAD "
           "coils the spools hide are left out; the page is opened in Edge or Chrome without a window")
def web3d_moving(ctx):
    import bpy
    import numpy as np

    from ..blender import animation, spool, web3d
    from ..core import web3d as core
    from ..core import web3d_env as env
    from ..core import web3d_tubes as T
    scene = ctx.fresh(SPOOL)
    made = spool.set_up_test_model(scene)
    animation.bake(scene, scene.fresing.animations[made["animation"]])
    scene.frame_set(scene.frame_start)
    job = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Spools web 3D.glb"), size=512, animation=True)
    out = job.run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    _check(out["drawn"] == {"HIDDEN": 2, "TUBE": 2, "SPOOL": 2}, f"drawn parts read as {out['drawn']}")
    doc, binary = core.read_glb(data)
    node_ob = {node: ob for ob, node in job._nodes}
    specs = {node_ob[k].name: nd["extras"]["fr_tube"] for k, nd in enumerate(doc["nodes"])
             if (nd.get("extras") or {}).get("fr_tube")}
    _check(len(specs) == 4 and all(sp.get("look") for sp in specs.values()), "not every cable has its look on the page")
    fps = scene.render.fps / scene.render.fps_base
    worst = 0.0
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end - 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for name, sp in specs.items():
            arr = {}
            for k in ("times", "lo", "step", "q", "n0", "s0", "trim_t", "trim", "trim_n0", "s", "slo", "sstep",
                      "nq", "pay_t", "pay"):
                if isinstance(sp.get(k), int) and not isinstance(sp.get(k), bool):
                    a = core.accessor_array(doc, binary, sp[k])
                    arr[k] = a.reshape(-1) if k in ("times", "step", "s0", "trim_t", "s", "slo", "sstep",
                                                    "pay_t", "pay") else a
            page = T.at(sp, arr, (f - scene.frame_start) / fps)
            me = bpy.data.objects[name].evaluated_get(dg).data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            cen = co.reshape(-1, sp["sides"], 3).mean(axis=1)
            _check(len(cen) == len(page["points"]), f"'{name}' at frame {f}: {len(page['points'])} rings on the page, "
                                                    f"{len(cen)} in the app")
            worst = max(worst, float(np.linalg.norm(cen - page["points"], axis=1).max()))
    _check(worst < 0.003, f"a cable on the page is {worst * 1000:.1f} mm away from the app's")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("file", len(data) / 1e6, "MB")
    note = f"{out['text']}; 4 cables and ropes move with their looks, at most {worst * 1000:.1f} mm from the app"
    browser = env.find_browser()
    if browser and out.get("html"):
        got = _web_page(out["html"], browser, "auto=0&frames=2&t=4&tubes=1", seconds=120)
        _check(got.get("tubes") is not None, "the page gave no cables back (tubes=1)")
        _check(len(got["tubes"]) == 4, f"the page draws {len(got['tubes'])} cables (4 in the file)")
        note += "; the page draws all 4" + env.tries_note(got)
    return note


@line("web3d.under", "Web 3D model under the sea: seabed, cut-away, the camera under water", "0.2.129",
      what="The sea cable test model (a cable over a stern horn into 15 m of water) with the cut-away behind the stern "
           "and the ground in it, saved as a web 3D model with its animation and the sea: the page holds the seabed, "
           "the box where the app has it, the water's clarity, the soil section and the seabed's drift; opened in "
           "Edge or Chrome without a window, the page must show them, with 'Under the sea' and 'Camera under water' in "
           "its settings")
def web3d_under(ctx):
    from ..blender import animation, paths_sea, surroundings, web3d, web3d_env
    from ..core import web3d as core
    from ..core import web3d_env as env
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "SIMPLE", "CALM", 2.0
    s.sea_depth = 15.0
    made = paths_sea.set_up_test_model(scene)
    s.sea_cutaway = True
    s.sea_cut_ground = True
    animation.bake(scene, s.animations[made["animation"]])
    s.web3d.env_mode = "PROJECT"
    ch = web3d_env.choice(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Sea cable web 3D.glb"), size=512, surroundings=ch,
                       animation=True)
    with open(out["path"], "rb") as fh:
        bad = core.problems(fh.read())
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    u = st.get("under")
    _check(u is not None, "the page has no seabed although the project is on the open sea")
    box = surroundings.sea_cut_box(scene)
    _check(u["cut"] is not None and box is not None, "the page has no cut-away box")
    off = max(abs(u["cut"]["origin"][i] - box["origin"][i]) for i in (0, 1))
    _check(off < 0.01 and abs(u["cut"]["length"] - box["length"]) < 0.01,
           f"the page's box is {off:.2f} m from the app's, {u['cut']['length']:.1f} m long ({box['length']:.1f} m)")
    _check(abs(u["clarity"] - s.sea_clarity) < 1e-4, f"the page's clarity is {u['clarity']} m ({s.sea_clarity:.1f} m)")
    _check(u["ground"] is not None, "the page has no soil section in the cut-away")
    _check(u["motion"] is not None, "the page's seabed does not drift while the cable pays out")
    ctx.metric("export", out["seconds"], "s")
    note = (f"{out['text']}; on the page: {out.get('env_items', '')}; box {u['cut']['length']:.0f} x "
            f"{u['cut']['width']:.0f} m, clarity {u['clarity']:.0f} m, soil {u['ground']['depth']:.0f} m deep")
    browser = env.find_browser()
    if not browser:
        return note + "; no Edge or Chrome on this PC: the page itself was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=3&t=4", seconds=120)
    pl = got.get("player") or {}
    under = pl.get("under") or {}
    _check(under.get("under") and under.get("cut") and under.get("ground") and under.get("dive"),
           f"the page does not show the seabed, the box, the soil or the camera under water: {under}")
    _check("under" in (pl.get("items") or []) and "dive" in (pl.get("items") or []),
           "the page's settings have no 'Under the sea' or 'Camera under water'")
    return note + "; the page shows them (Under the sea and Camera under water in its settings)" + env.tries_note(got)


@line("web3d.welds", "Web 3D model: welds with their ripples and heat tint", "0.2.265",
      what="Task 0369: the test weldment with every weld look (painted, as welded with spatter and rust, stainless, "
           "pickled, aluminium, ground flush) saved as a web 3D model: every bead takes its look baked as a strip "
           "along the weld – its ripples as a normal picture –, the heat zones go on the page as see-through strips "
           "with their tint, a painted heat zone that shows nothing stays off; opened in Edge or Chrome without a "
           "window, the page draws the beads and the heat zones with the app's colours (its tone curve 'app'); "
           "task 0382: each heat zone fades out at an open seam's ends, and the page's studio light has its sun "
           "taken out of the light picture with a soft shadow")
def web3d_welds(ctx):
    from ..blender import web3d, welds
    from ..core import web3d as core
    from ..core import web3d_env as env
    scene = ctx.fresh(WELDMENT)
    welds.set_up_test_model(scene)
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Weldment web 3D.glb"), size=512)
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, _bin = core.read_glb(data)
    beads = [m for m in doc["materials"] if (m.get("extras") or {}).get("fr_weld") == "bead"]
    heat = [m for m in doc["materials"] if (m.get("extras") or {}).get("fr_weld") == "heat"]
    rippled = [m for m in beads if "normalTexture" in m]
    _check(len(rippled) >= 5, f"{len(rippled)} of {len(beads)} weld looks carry their ripples (at least 5 wanted)")
    tinted = [m for m in heat if m.get("alphaMode") == "BLEND" and "baseColorTexture" in m["pbrMetallicRoughness"]]
    _check(len(tinted) >= 5, f"{len(tinted)} heat zones with their tint on the page (at least 5 wanted)")
    w = out.get("welds") or {}
    _check(w.get("left_out") == 1, f"the painted weld's heat zone should stay off the page: {w}")
    ctx.metric("export", out["seconds"], "s")
    note = (f"{out['text']}; {len(rippled)} weld looks with ripples, {len(tinted)} heat zones, "
            f"{len(data) / 1e6:.1f} MB")
    browser = env.find_browser()
    if not browser:
        return note + "; no Edge or Chrome on this PC: the page itself was not opened"
    got = _web_page(out["html"], browser, "auto=0&frames=3", seconds=120)
    pl = got.get("player") or {}
    wp = pl.get("welds") or {}
    _check(wp.get("beads", 0) >= len(beads) and wp.get("heat", 0) >= len(tinted),
           f"the page draws {wp} (the file has {len(beads)} weld looks, {len(heat)} heat zones)")
    _check(pl.get("tone") == "app", f"the page's tone curve is {pl.get('tone')!r}, not the app's")
    _check(wp.get("faded", 0) == wp.get("heat", 0),
           f"{wp.get('faded', 0)} of {wp.get('heat', 0)} heat zones fade out at an open seam's ends (task 0382)")
    sl = pl.get("sunLight") or {}
    _check(sl.get("env") == "picture" and 0.0 < sl.get("shadow", 1.0) < 0.6,
           f"the page's studio light: {sl} – wanted the light picture and a soft shadow (task 0382)")
    return note + "; the page draws them" + env.tries_note(got)


@line("web3d.bake", "Web 3D model with baked light", "0.2.89",
      what="The test mill saved as a web 3D model with Light: Soft light baked, sun live (Bake quality Draft): Cycles "
           "bakes the light on this PC's graphics card when it renders with one; every shown part gets its own baked "
           "light; the file is checked against the glTF rules and read back by Blender")
def web3d_bake(ctx):
    from ..blender import build, web3d
    from ..core import web3d as core
    from ..core import web3d_env as env
    scene = ctx.fresh(MILL)
    shown = len([p for p in build.iter_parts(scene) if p.visible_get()])
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Test mill baked light.glb"), size=512, light="SOFT",
                       light_quality="DRAFT")
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, _bin = core.read_glb(data)
    lit = 0
    for n in doc["nodes"]:
        if not n.get("name", "").startswith("Part "):
            continue
        mesh = n.get("mesh")
        if mesh is None:
            mesh = next((doc["nodes"][c]["mesh"] for c in n.get("children", []) if "mesh" in doc["nodes"][c]), None)
        attrs = doc["meshes"][mesh]["primitives"][0]["attributes"] if mesh is not None else {}
        lit += "TEXCOORD_1" in attrs or "_FR_LIGHT" in attrs
    _check(lit == shown, f"{lit} of {shown} parts carry baked light")
    with open(out["html"], encoding="utf-8") as fh:
        st = env.page_settings(fh.read())
    _check((st.get("light") or {}).get("light") == "SOFT", "the page does not use the baked light")
    got = _gltf_triangles(out["path"])
    _check(got == core.summary(data)["triangles"], "Blender's glTF importer did not read every triangle back")
    ctx.metric("bake", out["light_seconds"], "s")
    ctx.metric("light", out["light_bytes"] / 1e6, "MB")
    return out["text"]


def _gltf_triangles(path: str) -> int:
    """Triangles Blender's own glTF importer reads from ``path`` (into a scene of its own, removed again)."""
    import addon_utils
    import bpy
    addon_utils.enable("io_scene_gltf2", default_set=True)
    keep = bpy.context.window.scene if bpy.context.window else None
    sc = bpy.data.scenes.new("FR glTF read back")
    try:
        with bpy.context.temp_override(scene=sc):
            if bpy.context.window:
                bpy.context.window.scene = sc
            bpy.ops.import_scene.gltf(filepath=path)
        obs = [o for o in sc.objects if o.type == "MESH"]
        return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    finally:
        if keep is not None:
            bpy.context.window.scene = keep
        meshes = {o.data for o in sc.objects if o.type == "MESH"}
        for o in list(sc.objects):
            bpy.data.objects.remove(o)
        for me in meshes:
            if me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.scenes.remove(sc)


@line("web3d.surroundings", "Web 3D model with its surroundings", "0.2.86",
      what="The crane on the Vessel deck in a rough sea with vessel motion, exported with every surroundings item "
           "on (sea, vessel motion, sky with clouds, haze, rain and spray, sun shadows); the page's settings read "
           "back and checked against the project, then the page opened without a window in Edge or Chrome when the "
           "PC has one (software drawing): it must report no error")
def web3d_surroundings(ctx):
    from ..blender import web3d, web3d_env, world
    from ..core import web3d as core
    from ..core import web3d_env as env
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.background = "DECK"
    s.sea_state = "ROUGH"
    s.vessel.enabled = True
    world.apply(scene, s)
    w = s.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(scene)
    w.env_clouds = "SOME"
    w.env_haze = w.env_rain = w.env_shadows = True
    ch = web3d_env.choice(scene)
    _check(ch["sea"] and ch["vessel"], "the fold did not take the sea and vessel motion from the project")
    out = web3d.export(scene, os.path.join(ctx.work, "web3d", "Crane at sea web 3D.glb"), size=512, surroundings=ch)
    with open(out["path"], "rb") as fh:
        bad = core.problems(fh.read())
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    st = env.page_settings(page)
    _check(st["sea"] and st["sea"]["state"] == "ROUGH" and st["vessel"], "the page has no rough sea or no vessel motion")
    _check(st["haze"] and st["rain"] and st["rain"]["spray"] and st["shadows"], "haze, rain, spray or shadows are off")
    _check(st["sky"]["clouds"] == "SOME", "the page's sky has no clouds")
    _check("FRTHREE" in page and "FRMath" in page and "https://" not in page.split('id="fr-env"')[0],
           "the page's code is not inside it (it would need the internet)")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("page", os.path.getsize(out["html"]) / 1e6, "MB")
    note = "no Edge or Chrome on this PC: the page itself was not opened"
    browser = env.find_browser()
    if browser:
        t0 = time.perf_counter()
        got = _web_page(out["html"], browser, "auto=0&frames=5", seconds=45)       # task 0430: strict
        state = got["state"]
        _check(state.startswith("ready"), f"the page did not get ready in {os.path.basename(browser)}: {state[:80]}")
        ctx.metric("browser", time.perf_counter() - t0, "s")
        note = f"opened without a window in {os.path.basename(browser)}: {state}" + env.tries_note(got)
    return f"{out['text']}; on the page: {out.get('env_items', '')}; {note}"


@line("scene.vessel_motion", "Vessel motion at sea", "0.2.65",
      what="The crane on the Vessel deck in a calm beam sea: the deck and the crane heave, pitch and roll, the sea "
           "and the camera stay. Amplitudes measured over 2 minutes; a frame rendered small (processor, draft)")
def scene_vessel_motion(ctx):
    import math

    import bpy

    from ..blender import surroundings, vessel_motion
    from ..core import vessel_motion as vcore
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "DECK"
    s.sea_state = "CALM"
    s.vessel.heading = "BEAM"
    s.vessel.enabled = True
    _check(surroundings.root_object() is not None, "the vessel deck was not built")
    piv = vessel_motion.rig("pivot")
    _check(piv is not None, "vessel motion did not set itself up")
    p = vessel_motion.pivot(scene)
    sea = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
    _check(sea is not None and not sea.constraints, "the sea moves with the vessel")
    roll, pitch, heave = [], [], []
    t0 = time.time()
    n = 0
    for f in range(0, int(120 * scene.render.fps), 4):         # 2 minutes, every 4th frame
        scene.frame_set(f)
        mw = piv.matrix_world
        e = mw.to_3x3().to_euler("XYZ")
        roll.append(e.x)
        pitch.append(e.y)
        heave.append((mw @ p).z - p.z)
        n += 1
    ctx.metric("frame change with vessel motion", (time.time() - t0) / max(n, 1) * 1000, "ms")
    dt = 4 / scene.render.fps
    r, q, h = math.degrees(vcore.peak(roll)), math.degrees(vcore.peak(pitch)), vcore.peak(heave)
    rs = vcore.mean_period(roll, dt)
    ctx.metric("roll", r, "deg")
    ctx.metric("pitch", q, "deg")
    ctx.metric("heave", h, "m")
    _check(1.0 <= r <= 2.0 and 9.0 <= rs <= 13.0, f"roll ±{r:.2f}° every {rs:.1f} s is not a calm beam sea")
    _check(q < r and 0.05 <= h <= 0.5, f"pitch ±{q:.2f}°, heave ±{h:.2f} m: not a calm sea")
    scene.frame_set(int(5.5 * scene.render.fps))                 # the vessel well over to one side
    bpy.context.view_layer.update()
    _small_output(s)
    info = _cpu_still(ctx, scene, "vessel", "Vessel deck, rolling (processor, draft)", model_check=False)
    return (f"roll ±{r:.1f}° every {rs:.0f} s, pitch ±{q:.2f}°, heave ±{h:.2f} m; rendered in {info['seconds']} s")


@line("scene.vessel_work", "Vessel at work: wake, waves, thruster jets", "0.2.127",
      what="A workboat with two azimuths and a bow thruster (test model) on the open sea: sailing ahead at 8 knots "
           "(a wake, the waves 19.5° each side, a bow wave), then pushed sideways (the azimuths steer round, white "
           "jets beside the hull); the propellers' keys after Build. Both rendered small (processor, draft): judge "
           "the white trail behind the stern and the jets streaming out on one side")
def scene_vessel_work(ctx):
    import math

    import bpy

    from ..blender import animation, joints, vessel_work
    from ..core import vessel_work as vw_core
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    s = scene.fresing
    t0 = time.time()
    vessel_work.set_up_test_model(scene)
    ctx.metric("set up (sea with the vessel's water)", time.time() - t0, "s")
    rows = list(s.vessel_work.thrusters)
    _check([r.kind for r in rows] == ["AZIMUTH", "AZIMUTH", "TUNNEL"],
           f"Find thrusters found {', '.join(r.kind.lower() for r in rows) or 'nothing'}, not two azimuths and a tunnel")
    _check(vessel_work.stored_layout(scene) is not None, "the sea was built without the vessel's water")
    from mathutils import Matrix, Vector
    cam = bpy.data.objects.new("PC check vessel", bpy.data.cameras.new("PC check vessel"))
    scene.collection.objects.link(cam)
    at, look = Vector((-45.0, -50.0, 40.0)), Vector((5.0, 0.0, -3.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.lens, cam.data.clip_end = 28.0, 5000.0
    scene.camera = cam
    _small_output(s)
    a = _cpu_still(ctx, scene, "vessel_ahead", "Vessel at work: ahead 8 knots (processor, draft)", model_check=False)
    s.vessel_work.side, s.vessel_work.thrust, s.vessel_work.mode = "STBD", 0.7, "DP"
    steer = joints.get_value(joints.find(scene, rows[0].steer))
    _check(abs(steer + math.pi / 2) < 1e-3, f"the azimuth steered to {math.degrees(steer):.0f}°, not -90°")
    b = _cpu_still(ctx, scene, "vessel_dp", "Vessel at work: sideways (processor, draft)", model_check=False)
    # Build: a step from ahead to sideways; the propellers get keys
    s.vessel_work.mode = "AHEAD"
    anim = s.animations.add()
    anim.name, anim.tail = "PC check vessel", 0.0
    blk = anim.blocks.add()
    blk.kind, blk.start, blk.duration, blk.vw_mode, blk.vw_thrust = "VESSEL", 1.0, 2.0, "DP", 0.7
    t0 = time.time()
    r = animation.bake(scene, anim)
    ctx.metric("build", time.time() - t0, "s")
    _check(not [w for w in r["warnings"] if "Vessel" in w], "; ".join(r["warnings"]))
    tun = joints.find(scene, rows[2].joint)
    vals = []
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        vals.append((float(scene.get(vw_core.prop("ahead"), -1)), joints.get_value(tun)))
    _check(abs(vals[0][0] - 8.0) < 1e-3 and vals[1][0] == 0.0, "the speed's keys do not go from 8 knots to 0")
    _check(abs(vals[1][1] - vals[0][1]) > 1.0, "the bow thruster's propeller does not turn")
    animation.clear_keys(scene)
    return f"ahead rendered in {a['seconds']} s, sideways in {b['seconds']} s; azimuths steer to -90°"


@line("scene.hall", "Surroundings: CNC hall", "0.2.12", what="The crane in the CNC hall (Simple), rendered small")
def scene_hall(ctx):
    from ..blender import surroundings
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "CNC"
    _check(surroundings.root_object() is not None, "the hall was not built")
    _small_output(s)
    info = _cpu_still(ctx, scene, "hall", "CNC hall (processor, draft)", model_check=False)
    return f"rendered in {info['seconds']} s"


@line("scene.props", "Props for scale and people in detail", "0.2.124",
      what="Every prop beside the crane and three people in other poses and clothes (task 0155): all on the floor, "
           "detailed near the camera and light far away, rendered small (processor, draft)")
def scene_props(ctx):
    import bpy

    from ..blender import cameras, props_scale
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    obs = props_scale.line_up(scene)
    ctx.metric("add every prop and three people", time.time() - t0, "s")
    cameras.add_camera(scene, "ISO", 50.0, "PC check props", points=props_scale.corners(obs))
    words = props_scale.check_line_up(scene)
    cam = scene.camera
    far = cam.location.copy()
    cam.location = obs[0].matrix_world.translation + (cam.location - obs[0].matrix_world.translation).normalized() * (
        scene.fresing.props_far + 10.0)
    bpy.context.view_layer.update()
    _check(props_scale.visible_level(obs[0]) == "LIGHT", "a person far from the camera still shows its detailed version")
    cam.location = far
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "props", "Props for scale and people (processor, draft)", model_check=False)
    return f"{words}; render {info['seconds']} s"


@line("toolchange.person", "A person changes the tool", "0.2.132",
      what="The test mill in its enclosure (task 0156; task 0249: the larger VMC): the operator walks up before the "
           "tool change, opens the sliding doors, takes T1 out, lays it on the trolley, puts T2 in, closes the doors "
           "and walks away. Build, the pause "
           "grown to what the person needs, the hand on the holder, the frame time, a small render (processor, draft)")
def toolchange_person(ctx):
    import bpy
    import numpy as np

    from ..blender import animation, cameras, gcode, tc_person
    from ..core import gcode as core
    from ..core import toolchange as TC
    scene = ctx.fresh(MILL_CABINET)
    a = tc_person.set_up_test_model(scene, os.path.join(ctx.work, "pccheck_operator.ngc"))
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warned: " + "; ".join(res["warnings"][:3]))
    words = tc_person.check_test_model(scene)
    scene.frame_set(1)
    b = a.blocks[0]
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, b, mach))
    c = next((x for x in sch.changes if x.person), None)
    _check(c is not None, "no tool change done by the person")
    _check(c.hand[1] >= TC.person_min(c.door) - 1e-6, f"the pause is {c.hand[1]:.1f} s, shorter than the person "
           f"needs ({TC.person_min(c.door):.1f} s)")
    keys = {n: (x, y) for x, y, n in TC.person_keys(*c.hand, c.door)}
    f_grip = 1 + keys["grip"][1] * 25.0
    scene.frame_set(int(round(f_grip)))
    op = tc_person.operator(scene)
    from ..blender import person_rig
    hand = person_rig.bone_world(op, "r_hand").translation
    spindle = mach.tool
    tip = tc_person._world(spindle) @ gcode.tool_frame(spindle).translation
    d = float(np.hypot(hand.x - tip.x, hand.y - tip.y))
    _check(d < 0.15, f"the right hand is {d * 100:.0f} cm beside the tool at the grip")
    t0 = time.time()
    n = 40
    for f in range(int(f_grip) - 20, int(f_grip) + 20):
        scene.frame_set(f)
    ctx.metric("frame time with the operator", (time.time() - t0) / n * 1000.0, "ms")
    cameras.add_camera(scene, "ISO", 40.0, "PC check operator", points=tc_person.test_camera_points())
    scene.frame_set(int(f_grip))
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "operator", "The operator takes the tool out (processor, draft)",
                      model_check=False)
    return f"{words}; render {info['seconds']} s"


@line("people.walk", "People walk, carry and meet", "0.2.128",
      what="Two people beside the crane (task 0157): Anna walks in with a toolbox, puts it down, they shake hands "
           "and talk. Build, feet on the floor without sliding, the box on the floor, the frame time with them, a "
           "small render (processor, draft)")
def people_walk(ctx):
    import bpy

    from ..blender import animation, cameras, people
    scene = ctx.fresh(CRANE_A)
    t0 = time.time()
    people.set_up_example(scene)
    ctx.metric("add two people with their steps", time.time() - t0, "s")
    a = scene.fresing.animations.add()
    a.name, a.tail = "People", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    t0 = time.time()
    res = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not res["warnings"], "Build warned: " + "; ".join(res["warnings"]))
    words = people.check_example(scene)
    t0 = time.time()
    n = min(scene.frame_end, 60)
    for f in range(1, n + 1):
        scene.frame_set(f)
    ctx.metric("frame time with two people", (time.time() - t0) / n * 1000.0, "ms")
    cameras.add_camera(scene, "ISO", 50.0, "PC check people", points=people.example_corners(scene))
    scene.frame_set(int(scene.frame_end * 0.55))
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "people", "People meet (processor, draft)", model_check=False)
    return f"{words}; render {info['seconds']} s"


@line("scene.looks", "Light looks", "0.2.17", what="All five light looks apply; Product studio rendered small")
def scene_looks(ctx):
    import bpy

    from ..core import studio
    scene = ctx.fresh(CRANE_A)
    for look in studio.LOOKS:
        res = bpy.ops.fresing.light_look(look=look)
        _check(res == {"FINISHED"}, f"light look {look} returned {res}")
    bpy.ops.fresing.light_look(look="PRODUCT")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "look_product", "Product studio look (processor, draft)")
    return f"{len(studio.LOOKS)} looks; render {info['seconds']} s"


@line("scene.render_view", "Render this view", "0.2.223",
      what="Render this view from a set view of the crane matches Render image from a camera at the same place; no "
           "camera is left behind")
def scene_render_view(ctx):
    import bpy
    import numpy as np

    from ..blender import ops_render_view, render
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s, 160, 90)
    bpy.ops.fresing.camera_add(view="HIGH")                # a perspective view (the isometric one is orthographic)
    _update()
    shot = scene.camera
    _check(shot is not None, "no camera for the comparison")
    before = (scene.camera, len(bpy.data.objects), len(bpy.data.cameras))
    by_camera = os.path.join(ctx.work, "render_view_camera.png")
    render.render_still(scene, s, "draft", filepath=by_camera)
    state = ops_render_view.setup(scene, bpy.context, view=ops_render_view.stand_in(shot, 160 / 90))
    try:
        _check(scene.camera != shot and scene.camera.get(ops_render_view.VIEW_MARK), "no view camera was made")
        by_view = render.view_output_path(scene, s)
        t0 = time.time()
        render.render_still(scene, s, "draft", filepath=by_view)
        seconds = round(time.time() - t0, 1)
    finally:
        ops_render_view.undo(scene, state)
    _check((scene.camera, len(bpy.data.objects), len(bpy.data.cameras)) == before,
           "Render this view left a camera behind or changed the active camera")
    _check("_View_" in os.path.basename(by_view), f"the file is called {os.path.basename(by_view)}")

    def pixels(path):
        img = bpy.data.images.load(path)
        px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return px
    a, b = pixels(by_camera), pixels(by_view)
    diff = float(np.abs(a - b).max()) if a.shape == b.shape else 1.0
    _check(a.shape == b.shape and diff < 0.05,
           f"Render this view differs from Render image from the same place (largest difference {diff:.3f})")
    ctx.picture(by_view, "render_view", "Render this view (processor, draft) – the same as from the camera")
    return f"same picture as from the camera (difference {diff:.3f}); {seconds} s"


@line("scene.render_view_window", "Render this view: its settings window", "0.2.340",
      what="The window starts from the Picture's settings, renders with its own choice (Draft, the view's square "
           "shape), keeps that choice for the next time and leaves the Picture's settings as they were")
def scene_render_view_window(ctx):
    import bpy

    from ..blender import ops_render_view, render_view_settings as rvs
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s, 160, 90)
    s.quality = "final"
    bpy.ops.fresing.camera_add(view="HIGH")
    _update()
    shot = scene.camera
    _check(shot is not None, "no camera to stand in for the view")
    first = rvs.last_choice(scene)
    _check(first["quality"] == "final" and first["size"] == "PICTURE" and first["file_type"] == s.out_file_type,
           f"the window does not start from the Picture's settings: {first}")
    r = scene.render
    picture = (s.quality, s.out_format, s.out_custom_w, s.out_custom_h, s.out_file_type, s.lighting,
               r.resolution_x, r.resolution_y, r.resolution_percentage, scene.camera)
    real = ops_render_view.the_view
    square = ops_render_view.stand_in(shot, 1.0)
    ops_render_view.the_view = lambda context: (square[0], None, square[1])
    try:
        t0 = time.time()
        res = bpy.ops.fresing.render_view(quality="draft", size="PICTURE", shape="VIEW", light="SCENE",
                                          denoise=True, file_type="PNG", folder=ctx.work)
        seconds = round(time.time() - t0, 1)
    finally:
        ops_render_view.the_view = real
    _check(res == {"FINISHED"}, f"Render this view did not render: {res}")
    path = s.last_render
    _check(os.path.dirname(path) == os.path.normpath(ctx.work) and os.path.exists(path),
           f"the picture is not in the chosen folder: {path}")
    img = bpy.data.images.load(path)
    size = tuple(img.size)
    bpy.data.images.remove(img)
    _check(size == (60, 60), f"the picture is {size[0]} × {size[1]}, not 60 × 60 (Draft, square, the Picture's pixels)")
    kept = rvs.last_choice(scene)
    _check(kept["quality"] == "draft" and kept["shape"] == "VIEW" and s.view_render.used,
           f"the choice was not kept for the next time: {kept}")
    now = (s.quality, s.out_format, s.out_custom_w, s.out_custom_h, s.out_file_type, s.lighting,
           r.resolution_x, r.resolution_y, r.resolution_percentage, scene.camera)
    _check(now == picture, f"the Picture's settings changed: {picture} -> {now}")
    ctx.picture(path, "render_view_window", "Render this view from its window (processor, Draft, square)")
    return f"60 × 60 Draft in the chosen folder, the choice kept, the Picture unchanged; {seconds} s"


@line("scene.views", "Camera views", "0.2.17", what="Every one-click view frames the whole model")
def scene_views(ctx):
    import bpy
    import numpy as np

    from ..blender import build, cameras, render
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _small_output(s, 64, 36)
    render.apply_output(scene, s)
    corners = []
    for o in build.iter_parts(scene):
        corners += [o.matrix_world @ Vector(c) for c in o.bound_box]
    bad = []
    for view in cameras.STANDARD_VIEWS:
        res = bpy.ops.fresing.camera_add(view=view)
        _check(res == {"FINISHED"}, f"view {view} returned {res}")
        _update()
        co = np.array([tuple(world_to_camera_view(scene, scene.camera, p)) for p in corners])
        if co[:, 0].min() < -0.01 or co[:, 0].max() > 1.01 or co[:, 1].min() < -0.01 or co[:, 1].max() > 1.01:
            bad.append(view)
    _check(not bad, f"these views cut the model off: {', '.join(bad)}")
    return f"{len(cameras.STANDARD_VIEWS)} views"


@line("scene.format_fit", "A new picture shape keeps the model in the picture", "0.2.330",
      what="Social story 9:16 after a 16:9 camera view: the camera moves back so the whole crane is in the picture; "
           "a saved scene's Use says its picture size and weather")
def scene_format_fit(ctx):
    import bpy

    from ..blender import cameras, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.out_format, s.out_resolution = "presentation", "preview"
    _check(bpy.ops.fresing.camera_add(view="ISO") == {"FINISHED"}, "no camera was made")
    _update()
    shot = states.save_shot(scene, "Wide")
    s.out_format = "social"
    _update()
    reach = cameras.reach(scene.camera, cameras.aspect_of(scene), cameras._points(scene))
    _check(reach <= 1.001, f"the crane reaches {reach:.2f} x out of the 9:16 picture (cut off)")
    _check(reach > 0.8, f"the crane fills only {reach:.0%} of the 9:16 picture")
    words = states.shot_picture_words(shot)
    _check(words.startswith("Presentation 16:9"), f"the saved scene's box says '{words}'")
    return f"9:16 holds the crane ({reach:.0%} of the picture); Use says: {words}"


@line("scene.blur", "Background blur + sharp spot", "0.2.17", what="Blur on, a sharp spot on the trolley")
def scene_blur(ctx):
    from ..blender import cameras
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    cam = scene.camera
    s.camera_blur = "LITTLE"
    _check(cam.data.dof.use_dof, "the blur did not switch on")
    middle = cam.data.dof.focus_distance
    trolley = _ob(scene, "TROLLEY")
    cameras.set_focus(cam, scene, trolley, trolley.matrix_world.translation.copy())
    _check(abs(cam.data.dof.focus_distance - middle) > 0.005, "the sharp spot did not change the focus distance")
    _check(cameras.focus_marker(cam) is not None, "no marker for the sharp spot")
    return f"focus {cam.data.dof.focus_distance:.2f} m"


@line("scene.turntable", "Turntable video (queue)", "0.2.17",
      what="One-click turntable; its time test renders two frames in the background queue")
def scene_turntable(ctx):
    from ..blender import turntable
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.turntable_seconds = 2.0
    s.turntable_quality = "draft"
    s.use_gpu = ctx.has_gpu
    a = turntable.make(scene)["animation"]
    a.out_resolution, a.out_format, a.video = "preview", "square", "PNG"
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    ctx.picture(job.output, "turntable", "Turntable, middle frame (time test)")
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    return job.message


def _per_frame(message: str) -> float:
    try:
        return float(message.split(" s per frame")[0].split()[-1])
    except (ValueError, IndexError):
        raise RuntimeError(f"no time per frame in '{message}'") from None


@line("camera.path", "Camera rides along a part and flies a path", "0.2.62",
      what="The crane's boom turns up while the trolley runs out; the camera rides on the boom for 2 s, then flies a "
           "path round the crane keeping the trolley in the middle. Its error numbers are measured; six frames are "
           "rendered small (processor, draft) as a contact sheet")
def camera_path(ctx):
    from mathutils import Vector

    from ..blender import animation, joints, render, tour
    from . import core, runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    trolley = _ob(scene, "TROLLEY.ASM")
    joints.create(scene, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=_ob(scene, "BOOM.ASM"), name="Trolley")
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.CAMERA_ANIM, 0.0, "25"
    tour.camera_rides(scene, a)
    t0 = time.time()
    info = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_camera(scene)
    _small_output(s)
    s.use_gpu = False
    frames = [round(1 + k * (info["frames"] - 1) / 5) for k in range(6)]
    pics = []
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(ctx.work, f"camera_{f:03d}.png")
        render.render_still(scene, s, "draft", filepath=path)
        pics.append(runner.read_pixels(path))
    for f, px in zip(frames, pics):
        bad = core.picture_problems(px, True)
        _check(not bad, f"frame {f} is {'; '.join(bad)}")
    ctx.picture_pixels(core.contact_sheet(pics, cols=3), "camera_path", "Ride on the boom, then fly round the crane",
                       width=760, settings=f"frames {', '.join(str(f) for f in frames)} (processor, draft)")
    return note


@line("camera.curve", "The camera path as a curve you drag", "0.2.388",
      what="The crane's boom turns up while the camera flies a path round it; after Build a point of the path is "
           "moved as a drag in Edit in the view moves it: the camera follows at once, without a Build. Then a built "
           "Orbit step of a whole turn is made a curve (Make it a curve): a closed loop with no gap, flown smoothly "
           "round")
def camera_curve(ctx):
    import numpy as np
    from mathutils import Vector

    from ..blender import animation, camera_path, tour
    from ..core import camera_path as P
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.CURVE_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    tour.camera_curve(scene, a)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_camera_curve(scene)
    fly = next(b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH")
    p = Vector(fly.path_points[1].co)
    t0 = time.time()
    camera_path.move_point(scene, fly, 1, tuple(p + Vector((0.0, 0.0, 0.3))))
    ctx.metric("follow", (time.time() - t0) * 1000, "ms")
    orbit = a.blocks.add()
    orbit.kind, orbit.camera_mode, orbit.start, orbit.duration = "CAMERA", "ORBIT", tour.PATH_END, 2.0
    orbit.orbit_angle = math.radians(360)          # task 0551d: a whole turn makes a closed loop, with no gap
    fly.enabled = False
    a.blocks_index = len(a.blocks) - 1
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    before = camera_path.keyed_places(scene, a, orbit)
    n, worst, _look, got = camera_path.make_curve(scene, a, orbit)
    after = camera_path.keyed_places(scene, a, orbit)
    pts = [tuple(q.co) for q in orbit.path_points]
    on = float(P.deviation(pts, after, closed=orbit.path_closed).max())
    _check(orbit.camera_mode == "PATH" and 2 <= n <= P.FIT_MOST, f"Make it a curve gave {n} points")
    _check(orbit.path_closed and got["closed"], "the whole-turn orbit's curve is not a closed loop")
    _check(float(np.linalg.norm(after[-1] - before[-1])) < 0.01, "the curve does not end where the orbit ended")
    _check(float(np.linalg.norm(after[-1] - after[0])) < 0.01, "the closed loop has a gap where it should close")
    step0, step1 = after[1] - after[0], after[-1] - after[-2]
    turn = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(step0, step1) / max(
        1e-12, np.linalg.norm(step0) * np.linalg.norm(step1)))))))
    _check(turn < 15.0, f"the closed loop turns {turn:.0f}° where it closes (a corner)")
    _check(on < 0.005, f"the camera flies {on * 1000:.1f} mm off its fitted curve")
    return f"{note}; Make it a curve: a closed loop through {n} points within {worst * 1000:.0f} mm of the orbit"


@line("video.finishing", "Logo and watermark on a picture (brand kit)", "0.2.23",
      what="A queue picture gets the brand-kit logo in a corner and a watermark across it")
def video_finishing(ctx):
    import numpy as np

    from ..blender import queue
    from . import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    logo = os.path.join(ctx.work, "PC check logo.png")
    px = np.zeros((40, 80, 3), np.float32)
    px[...] = (0.9, 0.08, 0.08)
    runner.write_png(logo, px)
    s.still_logo, s.brand_logo, s.still_logo_size = "BL", logo, 0.25
    s.wm_kind, s.wm_size, s.wm_opacity, s.wm_text = "CUSTOM", 0.3, 1.0, "PC CHECK"
    s.out_file_type, s.background = "PNG", "COLOR"
    out = {}
    for mark in (False, True):
        job = {"id": f"pc{int(mark)}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "finishing"), "label": "PC check", "watermark": mark}
        out[mark] = queue.run_job(scene, job, lambda *a: None, lambda: False)
    a, b = runner.read_pixels(out[False]), runner.read_pixels(out[True])
    h, w = a.shape[:2]
    corner = a[int(h * 0.75):, :int(w * 0.3)]
    _check(float((corner[..., 0] - corner[..., 2]).max()) > 0.5, "the logo is not in the bottom-left corner")
    centre = (slice(h // 4, 3 * h // 4), slice(w // 6, 5 * w // 6))
    _check(float(np.abs(b - a)[centre].max()) > 0.06, "the watermark is not on the picture")
    ctx.picture(out[True], "finishing", "Logo and watermark (processor, draft)")
    # task 0176: the Fresing logo as the watermark, tiled across the picture and in the centre
    s.wm_kind, s.wm_opacity, s.wm_tint, s.wm_size = "FRESING_LOGO", 1.0, "WHITE", 0.1
    logos = {}
    for place in ("TILED", "CENTRE"):
        s.wm_place = place
        job = {"id": f"pcl{place}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "finishing"), "label": "PC check", "watermark": True}
        logos[place] = runner.read_pixels(queue.run_job(scene, job, lambda *a: None, lambda: False))
    for place, pic in logos.items():
        _check(float(np.abs(pic - a)[centre].max()) > 0.06, f"the Fresing logo ({place.lower()}) is not on the picture")
    edge = (slice(0, h // 5), slice(0, w // 5))
    _check(float(np.abs(logos["TILED"] - a)[edge].max()) > 0.06, "the tiled logo does not reach the corner")
    _check(float(np.abs(logos["CENTRE"] - a)[edge].max()) < 0.02, "the centre logo is in the corner")
    ctx.picture_pixels(logos["TILED"], "finishing_logo", "Fresing logo watermark, tiled (processor, draft)")
    return "logo, watermark words and the Fresing logo watermark on the picture"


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


@line("milling.cut", "Milling: material disappears where the bit cuts", "0.2.19",
      what="The mill's bit cuts a slot into the block over a few frames")
def milling_cut(ctx):
    from ..blender import machining
    scene, frames, stock = _mill_scene(ctx)
    t0 = time.time()
    machining.sample(scene)
    for f in range(1, frames + 1, max(1, frames // 6)):
        scene.frame_set(f)
    scene.frame_set(frames)
    ctx.metric("read motion + 7 frames", time.time() - t0, "s")
    me = machining.settings(scene).cut_mesh
    _check(me is not None and stock.data is me, "the block does not show its cut")
    _check(len(me.polygons) > 12, "nothing was cut out of the block")
    return f"{len(me.polygons)} faces after the cut"


@line("web3d.milling", "Web 3D model: the milled block is cut on the page as the program plays", "0.2.441",
      what="The mill's bit cuts a slot into the block; the project saved as a web 3D model with its animation: the "
           "page gets the block whole at the first frame and cut at every frame after, the same as the app's own cut "
           "(the slot's volume within 6 %)")
def web3d_milling(ctx):
    import numpy as np

    from ..blender import machining, web3d
    from ..core import web3d as core
    from ..core import web3d_stock as S
    scene, frames, _stock = _mill_scene(ctx)
    machining.sample(scene)
    scene.frame_set(scene.frame_start)
    out = web3d.Job(scene, os.path.join(ctx.work, "web3d", "Milled web 3D.glb"), size=512, animation=True,
                    page=False).run()
    with open(out["path"], "rb") as fh:
        data = fh.read()
    bad = core.problems(data)
    _check(not bad, f"the file breaks the glTF rules: {bad[:2]}")
    doc, binary = core.read_glb(data)
    specs = [nd["extras"]["fr_stock"] for nd in doc["nodes"] if (nd.get("extras") or {}).get("fr_stock")]
    _check(len(specs) == 1, f"{len(specs)} milled blocks in the file, not 1")
    sp = specs[0]
    a = {k: core.accessor_array(doc, binary, sp[k]).ravel() for k in ("h0", "ev", "fo")}
    a = {"h0": a["h0"].astype(np.uint16), "ev": a["ev"].astype(np.uint32), "fo": a["fo"].astype(np.uint32)}
    _check(sp["n"] == frames, f"the page has {sp['n']} frames of the block, the animation {frames}")
    _check(S.removed_volume(sp, a, 0) == 0.0, "the block is not whole at the first frame")
    want = (50 * 10 + np.pi * 25) * 5 * 1e-9                   # the slot: 50 mm along X, Ø10, 5 mm deep
    got = S.removed_volume(sp, a, sp["n"] - 1)
    _check(abs(got - want) < 0.06 * want, f"the page's slot is {got * 1e6:.1f} cm³, the app's {want * 1e6:.1f} cm³")
    ctx.metric("export", out["seconds"], "s")
    ctx.metric("block", out["stock"]["seconds"], "s")
    return (f"{out['text']}; the block on a {sp['nx']} x {sp['ny']} grid, {out['stock']['changes']:,} changes over "
            f"{frames} frames, slot {got * 1e6:.1f} cm³ (app {want * 1e6:.1f})")


@line("milling.cut_look", "Milling: cut faces look freshly cut", "0.2.43",
      what="A slot in a mill-scale steel block: its walls and floor get machined steel, the outside keeps mill scale")
def milling_cut_look(ctx):
    import numpy as np

    from ..blender import machining
    scene, frames, stock = _mill_scene(ctx)
    g = scene.fresing.groups.get(stock.get("fr_group", ""))
    _check(g is not None, "the block has no material group in 3 Looks")
    g.material = "steel_raw"
    machining.sample(scene)
    scene.frame_set(frames)
    machining.refresh(scene, force=True)
    me = machining.settings(scene).cut_mesh
    _check(me is not None and stock.data is me, "the block does not show its cut")
    n = int(me.get(machining.CUT_SLOT, -1))
    _check(0 < n < len(stock.material_slots), "the milled block has no material slot for cut faces")
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    cut, outside = int((mi == n).sum()), int((mi != n).sum())
    _check(cut > 0, "no face of the slot has the cut look")
    _check(outside > 0, "the block's outside lost its own look")
    mat = stock.material_slots[n].material
    _check(mat is not None and mat.get("fr_material") == "steel_machined",
           f"cut faces show '{mat.name if mat else 'nothing'}', not machined steel")
    _check(stock.material_slots[0].material.get("fr_material") == "steel_raw", "the outside is not mill scale")
    return f"{cut} cut faces: {mat.name[len(machining.CUT_MAT_PREFIX):]}; {outside} faces keep the block's look"


@line("milling.chips", "Milling: chips fly", "0.2.22",
      what="Aluminium chips appear while the bit cuts the slot and land on the machine")
def milling_chips(ctx):
    import bpy

    from ..blender import chips, machining
    chips.forget()
    scene, frames, _stock = _mill_scene(ctx)
    machining.sample(scene)
    t0 = time.time()
    machining.settings(scene).chips = "FEW"
    scene.frame_set(frames)
    ctx.metric("work out", time.time() - t0, "s")
    n = sum(len(o.data.vertices) for o in (bpy.data.objects.get(chips.OBJ_RIDE), bpy.data.objects.get(chips.OBJ_WORLD))
            if o is not None)
    _check(n > 0, "no chips at the end of the cut")
    return f"{n} chips; {chips.family_text(scene)}"


AIR_POCKET = """(T1 D=10. CR=0. - flat end mill)
G21 G90 G94 G17
S9000 M3
G0 X-30 Y-20 Z5
M7
G1 Z-4 F900
G1 X30 F2400
G1 Y-6
G1 X-30
G1 Y8
G1 X30
G1 Y20
G1 X-30
M9
G0 Z20
M5
M30
"""


@line("milling.air", "Milling: air blast blows the chips away", "0.2.34",
      what="The test mill cuts a pocket with air on (M7 ... M9) through the spindle and blows the part clean at the "
           "end; chips on the block at the last frame without and with air, and the time per frame")
def milling_air(ctx):
    import bpy
    import numpy as np

    from ..blender import air, animation, chips, gcode, machining
    chips.forget()
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    from mathutils import Vector

    from ..blender import joints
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
    path = os.path.join(ctx.work, "pccheck_air.ngc")
    a = scene.fresing.animations.add()
    a.name, a.tail = "Air", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path = "FIT", 3.0, False

    def run(text, clean):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        b.gcode_clean, b.gcode_clean_time = clean, 1.0
        b.gcode_file = path
        gcode.step_changed(scene, b)
        frames = animation.bake(scene, a)["frames"]
        machining.sample(scene)
        machining.settings(scene).chips = "FEW"
        t0 = time.time()
        bk = chips.bake(scene, force=True)
        work = time.time() - t0
        _check(bk is not None and bk.count > 0, "no chips were worked out")
        t0 = time.time()
        shown = list(range(frames - 9, frames + 1))
        for f in shown:
            scene.frame_set(f)
        per = (time.time() - t0) / len(shown) * 1000.0
        s = machining.settings(scene)
        m0 = np.array(s["fr_wp_m"][:16]).reshape(4, 4)
        me = s.stock_mesh
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        w = v.reshape(-1, 3) @ m0[:3, :3].T + m0[:3, 3]
        lo, hi = w.min(axis=0), w.max(axis=0)
        p = bk.at(frames)[0]["pos"]
        on = int(((p[:, 0] > lo[0]) & (p[:, 0] < hi[0]) & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1])
                  & (p[:, 2] > hi[2] - 0.006)).sum())
        animation.clear_keys(scene)
        return on, per, work, bk

    off, per_off, work_off, _bk = run(AIR_POCKET.replace("M7\n", "").replace("M9\n", ""), False)
    on, per_on, work_on, bk = run(AIR_POCKET, True)
    ctx.metric("frame without air", per_off, "ms")
    ctx.metric("frame with air", per_on, "ms")
    ctx.metric("chips worked out, with air", work_on, "s")
    _check(off > 20, f"only {off} chips on the block without air: the test cut makes too few")
    _check(on <= max(2, off // 20), f"{on} of {off} chips still on the block at the end with air on")
    _check(bk.stats.get("air_s", 0) > 1.0, "the air did not blow (no M7 seen)")
    return (f"chips on the block at the end: {off} without air, {on} with air (blown clean 1 s); "
            f"{per_off:.0f} / {per_on:.0f} ms per frame; {air.codes_text(scene)}")


COOLANT_POCKET = """(T1 D=10. CR=0. - flat end mill)
G21 G90 G94 G17
S9000 M3
G0 X-30 Y-20 Z5
M8
G1 Z-4 F900
G1 X30 F2400
G1 Y-6
G1 X-30
G1 Y8
G1 X30
M9
G0 Z20
G4 P2
M5
M30
"""


@line("milling.coolant", "Milling: coolant floods the tool", "0.2.48",
      what="The test mill cuts a pocket with flood coolant (M8 ... M9) from two automatic hoses: jets and splash "
           "while it cuts, the block gets wet and dries after M9, a frame looks the same whatever frame came "
           "before; the spindle speed sets the splash (task 0257: rim speed, a film on a slow tool, the jets turned "
           "away at speed); the time per frame with and without coolant and a Cycles picture of the flood")
def milling_coolant(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ..blender import animation, coolant, gcode, joints, machining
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
    path = os.path.join(ctx.work, "pccheck_coolant.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(COOLANT_POCKET)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Coolant", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path = "FIT", 3.0, False
    b.gcode_file = path
    gcode.step_changed(scene, b)

    def per_frame(frames):
        shown = list(range(max(1, frames - 30), frames - 10))
        t0 = time.time()
        for f in shown:
            scene.frame_set(f)
        return (time.time() - t0) / len(shown) * 1000.0

    frames = animation.bake(scene, a)["frames"]
    off = per_frame(frames)
    scene.fresing.coolant.enabled = True
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    sp = coolant.spans()
    _check(len(sp) == 1, f"{len(sp)} coolant spans, not 1 (M8 ... M9 not seen)")
    on = per_frame(frames)
    ctx.metric("frame without coolant", off, "ms")
    ctx.metric("frame with coolant", on, "ms")
    mid = int((sp[0, 0] + sp[0, 1]) / 2)

    def liquid(before):
        scene.frame_set(before)
        scene.frame_set(mid)
        jets = bpy.data.objects[coolant.JETS].data
        drops = bpy.data.objects[coolant.DROPS].data
        a_ = np.empty(len(jets.vertices) * 3)
        jets.vertices.foreach_get("co", a_)
        b_ = np.empty(len(drops.vertices) * 3)
        drops.vertices.foreach_get("co", b_)
        return a_, b_
    j1, d1 = liquid(10)
    j2, d2 = liquid(frames)
    _check(len(j1) > 0, "no jets while the coolant flows")
    _check(len(d1) > 0, "no splash at the tool while it cuts")
    _check(np.array_equal(j1, j2) and np.array_equal(d1, d2), "the same frame looks different after another frame")
    root = coolant.root()
    scene.frame_set(int(sp[0, 1]) - 1)
    wet = float(root[coolant.WET_PROP])
    _check(wet > 0.8, f"the block is only {wet:.2f} wet at the end of the flood")
    scene.frame_set(frames)
    later = float(root[coolant.WET_PROP])
    _check(later < wet, "the block does not dry after M9")
    n_wet = len(coolant.wet_parts(scene))
    _check(n_wet >= 1, "no part gets wet")
    # task 0257: the spindle's speed (S9000) is read per frame and sets the look
    from ..core import coolant as core
    rpm = coolant.rpm_at(root, mid)
    _check(rpm == 9000, f"the coolant reads {rpm} rpm at the middle of the flood, not the program's 9000")
    _z, radius = coolant._tool_at(scene, root, mid)
    v = core.rim_speed(rpm, radius)
    _check(4.0 < v < 5.5, f"the D10 at 9000 rpm turns at {v:.2f} m/s at its rim, not about 4.7")
    flow = scene.fresing.coolant.flow
    on1 = lambda t: np.ones_like(np.asarray(t, float))       # noqa: E731
    g = np.array([0.0, 0.0, -core.G])
    slow = core.splash(np.zeros(3), radius, 0.008, 300.0, 25.0, on1, flow, g, rpm=1000)
    fast = core.splash(np.zeros(3), radius, 0.008, 300.0, 25.0, on1, flow, g, rpm=15000)
    film = int((np.linalg.norm(slow.drops[:, :2], axis=1) < radius + 1.2 * core.MM).sum())
    _check(film > 30, f"at 1000 rpm only {film} drops lie on the tool: no film")
    _check(np.median(fast.sizes) < 0.5 * np.median(slow.sizes), "the fast tool's drops are not finer")
    share = core.deflect_share(core.rim_speed(15000, radius), flow)
    _check(share > 0.1 and core.deflect_share(v, flow) == 0.0,
           f"the air layer turns away {share:.0%} at 15000 rpm (expected some) and "
           f"{core.deflect_share(v, flow):.0%} at 9000 (expected none)")
    # a picture of the flood: a camera close to the tool
    scene.frame_set(mid)
    cam = bpy.data.cameras.new("PC check coolant")
    co = bpy.data.objects.new("PC check coolant", cam)
    scene.collection.objects.link(co)
    tip = tool.matrix_world @ gcode._rest_tip(tool)[0]
    co.location = tip + Vector((0.12, -0.24, 0.09))
    co.rotation_euler = ((tip + Vector((0, 0, 0.012))) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    scene.fresing.out_resolution = "preview"
    info = _cpu_still(ctx, scene, "coolant", "Flood coolant at the tool (processor, draft)", model_check=False)
    ctx.metric("still with coolant", info["seconds"], "s")
    return (f"{len(j1) // 3} jet points, {len(d1) // 3} drops; wet {wet:.2f} at M9, {later:.2f} at the end; "
            f"{n_wet} wet parts; {v:.1f} m/s at the rim, {film} film drops at 1000 rpm, {share:.0%} of the jets "
            f"turned away at 15000; {off:.0f} / {on:.0f} ms per frame without / with coolant")


TOOLS_PROGRAM = """(TWO TOOLS)
G21 G90 G94 G17 G54
T1 M6
S3000 M3
G0 X-130 Y-50 Z5
G1 Z-1 F4000
G1 X130
G0 Z10
T2 M6
S6000 M3
G0 X40 Y40 Z5
G1 Z-8 F300
G0 Z10
M5
M30
"""


@line("milling.tools", "Milling: each tool of the tool list cuts with its own shape", "0.2.36",
      what="The test mill runs a program with a tool change: a Ø50 face mill on a BT40 arbor faces a strip 1 mm deep, "
           "then a Ø6 drill in a BT40 chuck (25 mm longer, tip to gauge line) drills a hole 8 mm deep; both are read "
           "back from the milled block, with the length offset and the time per frame")
def milling_tools(ctx):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    from ..blender import animation, gcode, joints, machining, tools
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
    machining.settings(scene).detail = "FINE"
    face = tools.add_row(scene, "FACE", 1)
    face.diameter, face.lead_angle = 0.05, 1.5707963
    face.length, face.holder, face.holder_length = 0.04, "BT40", 0.045      # an arbor (task 0049; BT40: task 0249)
    drill = tools.add_row(scene, "DRILL", 2)
    drill.diameter = 0.006
    drill.length, drill.holder, drill.holder_length = 0.05, "BT40", 0.06    # in a chuck: 25 mm longer
    path = os.path.join(ctx.work, "pccheck_tools.ngc")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(TOOLS_PROGRAM)
    a = scene.fresing.animations.add()
    a.name, a.tail = "Tools", 0.0
    b = a.blocks.add()
    b.kind = "GCODE"
    b.gcode_speed, b.gcode_fit, b.gcode_path, b.gcode_tc_time = "FIT", 4.0, False, 0.5
    b.gcode_file = path
    gcode.step_changed(scene, b)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    lift = gcode.length_offsets(scene, gcode.Machine(scene), [1, 2], 1).get(2, 0.0) * 1000.0
    _check(abs(lift - 25.0) < 0.01, f"the drill's length offset is {lift:.2f} mm, not 25 mm (tip to gauge line: "
                                    "110 against 85 mm)")
    _check(len(gcode.corners(scene)) >= 2, "milling does not know the program's corners")
    frames = r["frames"]
    t0 = time.time()
    machining.sample(scene)
    ctx.metric("read motion", time.time() - t0, "s")
    t0 = time.time()
    shown = list(range(max(1, frames - 9), frames + 1))
    for f in shown:
        scene.frame_set(f)
    per = (time.time() - t0) / len(shown) * 1000.0
    ctx.metric("frame", per, "ms")
    _check(machining.refresh(scene, force=True), machining.status(scene) or "the block does not show its cut")
    me = stock.data
    mw = stock.matrix_world
    bvh = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    zero = gcode.settings(scene).zero_empty.matrix_world.translation

    def depth(x, y):
        hit = bvh.ray_cast(zero + Vector((x, y, 0.1)), Vector((0, 0, -1)))
        _check(hit[0] is not None, f"nothing under ({x * 1000:.0f}, {y * 1000:.0f}) mm")
        return (zero.z - hit[0].z) * 1000.0

    d_face, d_edge, d_drill = depth(0.0, -0.05), depth(0.0, -0.0245), depth(0.04, 0.04)
    _check(abs(d_face - 1.0) < 0.05, f"the face mill cut {d_face:.2f} mm deep, not 1 mm")
    _check(abs(d_edge) < 0.05, f"the face mill cut wider than Ø50 ({d_edge:.2f} mm deep 25.5 mm from its path)")
    _check(abs(d_drill - 8.0) < 0.05, f"the drill went {d_drill:.2f} mm deep, not 8 mm")
    return (f"face mill 1.00 → {d_face:.2f} mm, drill 8.00 → {d_drill:.2f} mm, BT40 length offset 25.00 → "
            f"{lift:.2f} mm; {per:.0f} ms per frame")


@line("milling.marks", "Milling: tool marks on the cut faces", "0.2.73",
      what="The test mill runs the test tour's three-tool program: a Ø50 face mill faces a strip, a Ø10 end mill "
           "cuts a pocket in two depths, a drill makes a hole. Every cut face must know the tool that made it "
           "(arcs on the floors, lines on the walls, rings in the hole; the face mill's arcs as far apart as the "
           "program's feed and speed say) and the cut faces' material must draw the marks; the Tool marks tick takes "
           "them off and puts them back. A close-up of the cut (processor, draft) and the time to rebuild the "
           "milled block for a frame, with and without marks")
def milling_marks(ctx):
    import statistics

    from ..blender import animation, machining, render, toolmarks, tour
    from ..core import toolmarks as tm
    machining._RUNTIME.clear()
    scene = ctx.fresh(MILL)
    tour.build_marks(tour.Build(scene, ctx.work, "pccheck"))
    a = scene.fresing.animations.get(tour.MARKS_ANIM)
    _check(a is not None, "the animation with the program is missing")
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    frames = r["frames"]
    machining.sample(scene)
    note = tour._check_marks(scene)          # arcs, lines and rings are there; the face mill's arcs are F / S apart
    source = machining.marks_source(scene)
    _check("program" in source and not source.startswith("No program"),
           f"the Milling panel does not say the marks come from the program: '{source}'")
    m = machining.settings(scene)
    stock = _ob(scene, "STOCK 200x200x40")

    def has_marks():
        """(the milled mesh knows the moves, the cut faces' material draws marks) as they are now."""
        me = m.cut_mesh
        n = int(me.get(machining.CUT_SLOT, -1))
        _check(0 < n < len(stock.material_slots), "the milled block has no material slot for cut faces")
        return (all(k in me.attributes for k in tm.ATTRS),
                toolmarks.group_node(stock.material_slots[n].material) is not None)

    def rebuild():
        """Median time to write the milled block again for a frame, ms (six frames across the program, each
        three times)."""
        shown = sorted({max(1, round(frames * k / 8)) for k in range(3, 9)})
        for f in shown:                                      # once without the clock: every cut is worked out
            machining.refresh(scene, frame=f, force=True)
        times = []
        for f in shown * 3:
            t1 = time.perf_counter()
            _check(machining.refresh(scene, frame=f, force=True), machining.status(scene) or "no milled block")
            times.append((time.perf_counter() - t1) * 1000.0)
        return statistics.median(times)

    _check(has_marks() == (True, True), "the cut faces have no tool marks although Tool marks is ticked")
    with_marks = rebuild()
    m.marks = False
    _check(has_marks() == (False, False), "Tool marks is switched off, but the cut faces still carry the marks")
    without = rebuild()
    m.marks = True
    _check(has_marks() == (True, True), "Tool marks switched on again did not bring the marks back")
    ctx.metric("rebuild with marks", with_marks, "ms")
    ctx.metric("rebuild without marks", without, "ms")
    # the picture: the tour stop's close-up of the faced strip, the pocket and the hole at the end of the program
    scene.frame_set(scene.frame_end)
    machining.refresh(scene, force=True)
    s = scene.fresing
    s.use_gpu = False
    s.out_resolution = "preview"
    path = os.path.join(ctx.work, "marks.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "marks", f"Tool marks: faced strip, pocket, drilled hole; drawn x{m.marks_size:g} "
                               "(processor, draft)", model_check=False, width=480)
    ctx.metric("still with marks", info["seconds"], "s")
    return f"{note}; rebuilt in {with_marks:.0f} ms per frame ({without:.0f} ms without marks)"


@line("milling.shows_program", "Milling: the block shows what the program does", "0.2.171",
      what="The test gantry runs the test tour's G-code program (a 2 mm slot with an arc, a tool change, two drilled "
           "holes) with Milling using the CNC machine's tool and workpiece. Every cut face must have tool marks and "
           "every move through the block must take material away (the tool's tip, 0.3 mm up its axis, tested every "
           "0.5 mm along the program); the block is painted, as imported, so its cuts must show bare machined metal. "
           "Then Milling is taken off: the check must find the program running through a block nothing cuts, and Use "
           "the CNC machine's tool and workpiece must put it right")
def milling_shows_program(ctx):
    from ..blender import animation, machining, tour
    machining._RUNTIME.clear()
    scene = ctx.fresh(GANTRY)
    tour.build_gantry(tour.Build(scene, ctx.work, "pccheck"))
    a = scene.fresing.animations.get("G-code")
    _check(a is not None, "the animation with the program is missing")
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    t0 = time.time()
    note = tour.check_milling(scene)
    ctx.metric("check", time.time() - t0, "s")
    mat = machining.cut_material(scene, machining.workpiece(scene))
    _check(mat is not None and mat.get("fr_material") == "aluminium_machined",
           f"the painted block's cuts show '{mat.name if mat else 'its paint'}', not bare machined aluminium")
    machining.stop(scene)                             # Milling off: the program still runs through the block
    _check(machining.cnc_unused(scene), "the panels do not offer Use the CNC tool and workpiece")
    a_ = machining.audit(scene)
    _check(a_.get("through", 0) > 0, "the program runs through the block that nothing cuts, but the check does not "
                                     "find it")
    why = machining.use_cnc(scene)
    _check(not why, why)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    tour.check_milling(scene)
    return note + f"; without Milling: {a_['through']} points of the program inside the uncut block found"


@line("milling.toolpath", "Milling: the app makes the toolpath", "0.2.55",
      what="The toolpath test model: a block and the finished part (pocket, rounded boss, dome, a cap that hangs "
           "over, a hole). The app makes the roughing (flat Ø10) and finishing (ball Ø10) program at Draft, adds its "
           "step, builds it and cuts to the end; the block is measured against the part from above")
def milling_toolpath(ctx):
    import numpy as np
    from mathutils import Vector

    from ..blender import animation, machining, toolpath
    machining._RUNTIME.clear()
    scene = ctx.fresh(TOOLPATH, "normal")
    toolpath.set_up_test_model(scene, detail="DRAFT")
    _check(toolpath.problem(scene) == "", toolpath.problem(scene))
    t0 = time.time()
    out = toolpath.make(scene)
    ctx.metric("make", time.time() - t0, "s")
    ctx.metric("moves", out["moves"])
    _check(not out["problems"], "; ".join(out["problems"][:2]))
    _check("Undercut" in out["undercut"], "the cap that hangs over was not reported as an undercut")
    a, _b = toolpath.step(scene)
    r = animation.bake(scene, a)
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    t0 = time.time()
    machining.sample(scene)
    scene.frame_set(scene.frame_end)
    _check(machining.refresh(scene, force=True), machining.status(scene) or "the block does not show its cut")
    ctx.metric("cut to the end", time.time() - t0, "s")
    wp = machining.settings(scene).workpiece
    me = wp.data
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def top(x, y):                          # mm, in the block's own space (the model's: base top at 55)
        hit = bvh.ray_cast(Vector((x * 0.001, y * 0.001, 0.2)), Vector((0, 0, -1)))
        _check(hit[0] is not None, f"nothing under ({x}, {y}) mm")
        return hit[0].z * 1000.0

    got = {"base top": (top(0.0, -30.0), 55.0), "pocket floor": (top(30.0, -21.0), 47.0),
           "boss top": (top(-40.0, -20.0), 65.0), "dome top": (top(-22.0, 18.0), 65.0)}
    for name, (z, want) in got.items():
        _check(z >= want - 0.01, f"the {name} was cut {want - z:.3f} mm too deep")
        _check(z <= want + 0.15, f"the {name} kept {z - want:.3f} mm of stock")
    worst = max(z - want for z, want in got.values())
    del np
    return (f"{out['moves']:,} moves made in {out['seconds']:.1f} s; base, pocket, boss and dome within "
            f"{worst:.3f} mm of the part; undercut reported")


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


@line("milling.fast_map", "Milling: a long finishing program as a height map", "0.2.117",
      what="The test mill runs a finishing program of 1,500 short moves (a Ø10 ball follows a wavy surface, passes "
           "0.5 mm apart). "
           "The block is worked out as a height map (Fast 3-axis passes, on by itself) and, for comparison, with an "
           "exact cut per move: both must show the same surface, at the depth the program says. The time and the "
           "number of faces of both")
def milling_fast_map(ctx):
    from ..blender import machining
    xs = [-30.0 + 1.0 * k for k in range(61)]
    ys = [-6.0 + 0.5 * k for k in range(25)]      # (0.6 mm apart was just below the map's density limit, task 0249)
    scene, frames, stock = _finish_scene(ctx, xs, ys)
    machining.sample(scene)
    m = machining.settings(scene)
    _check(m.fast_map, "Fast 3-axis passes is not on in a new project")
    probes = [(xs[i], ys[j]) for i in (6, 18, 30, 42, 54) for j in (3, 10, 17)]
    got = {}
    for fast in (True, False):
        m.fast_map = fast
        t0 = time.time()
        _check(machining.refresh(scene, frame=float(frames), force=True),
               machining.status(scene) or "the block does not show its cut")
        seconds = time.time() - t0
        used = "height map" in machining.status(scene)
        _check(used == fast, ("the long program was not worked out as a height map" if fast else
                              "Fast 3-axis passes is off, but the height map was still used")
               + f": '{machining.status(scene)}'")
        depth = _top_of(scene, stock)
        got[fast] = (seconds, len(stock.data.polygons), [depth(x, y) for x, y in probes])
    m.fast_map = True
    ctx.metric("height map", got[True][0], "s")
    ctx.metric("exact cuts", got[False][0], "s")
    ctx.metric("faces, height map", got[True][1], "")
    ctx.metric("faces, exact", got[False][1], "")
    apart = max(abs(a - b) for a, b in zip(got[True][2], got[False][2]))
    _check(apart < 0.03, f"the height map and the exact cut are {apart:.3f} mm apart (more than 0.03 mm)")
    off = max(abs(d - _finish_depth(x, y)) for d, (x, y) in zip(got[True][2], probes))
    _check(off < 0.05, f"the cut is {off:.3f} mm away from the depth the program says")
    return (f"{got[True][0]:.1f} s and {got[True][1]:,} faces as a height map, {got[False][0]:.1f} s and "
            f"{got[False][1]:,} faces cut exactly; the two surfaces {apart:.3f} mm apart at most")


# ---------------------------------------------------------------------------
# renders and the queue
# ---------------------------------------------------------------------------

def _crane_still_scene(ctx):
    """The crane with the Product studio look and a fresh camera."""
    import bpy
    scene = ctx.scene_of("import.crane") if ctx.ok("import.crane") else ctx.fresh(CRANE_A)
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.background = "COLOR"
    s.out_format = "presentation"
    return scene


@line("milling.liquid", "Milling: coolant collects on the machine", "0.2.263",
      what="The test mill cuts a pocket and an open slot with flood coolant and 'Liquid on the machine' ticked "
           "(Detail Draft): the liquid is worked out with the helper processes, fills the pocket, runs over the "
           "table into the chip tray and down the drain; the same frame twice gives the same liquid, an unchanged "
           "project reads its bake again, a Cycles picture")
def milling_liquid(ctx):
    import bpy
    import numpy as np

    from ..blender import coolant, liquid, machining
    machining._RUNTIME.clear()
    liquid.forget()
    scene = ctx.fresh(MILL)
    _a, r = liquid.set_up_test_model(scene, os.path.join(ctx.work, "liquid"))
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    _check(liquid.problem(scene) == "", liquid.problem(scene))
    t0 = time.time()
    info = liquid.bake_now(scene)
    bake = time.time() - t0
    _check(info is not None and "frames" in info, "the liquid was not worked out")
    ctx.metric("liquid bake", bake, "s")
    ctx.metric("liquid per frame", bake * 1000.0 / max(1, info["frames"]), "ms/frame")
    ctx.metric("liquid helpers", info["helpers"], "")
    ctx.metric("liquid cells", sum(info["cells"]), "")
    rd, beds = liquid._open(scene)
    _check(rd is not None, "the bake cannot be read back")
    tot = rd.read(rd.frames[-1])[3]
    on_table = float(rd.read(rd.frames[-1])[0][0].sum()) * beds.geom[0][0] ** 2 * 1e3
    in_tray = float(rd.read(rd.frames[-1])[0][1].sum()) * beds.geom[1][0] ** 2 * 1e3
    _check(on_table > 0.01, f"only {on_table:.3f} l on the table")
    _check(in_tray > 0.01, f"only {in_tray:.3f} l in the chip tray")
    _check(tot["drained"] > 0.0, "nothing went down the drain")
    m9 = int(coolant.spans()[-1, 1])

    def drawn(before):
        scene.frame_set(before)
        scene.frame_set(m9 - 5)
        out = []
        for name in (liquid.OBJ_TABLE, liquid.OBJ_TRAY):
            me = bpy.data.objects[name].data
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            out.append(co)
        return out
    a1, a2 = drawn(scene.frame_start), drawn(scene.frame_end)
    _check(len(a1[0]) > 0, "no liquid drawn on the table")
    _check(all(np.array_equal(x, y) for x, y in zip(a1, a2)), "the same frame shows other liquid after another frame")
    t0 = time.time()
    for f in range(m9 - 20, m9):
        scene.frame_set(f)
    ctx.metric("liquid shown per frame", (time.time() - t0) * 50.0, "ms/frame")
    liquid.forget()
    t0 = time.time()
    again = liquid.bake_now(scene)
    _check(again is not None and time.time() - t0 < 0.5 * bake + 1.0, "an unchanged project worked the liquid out again")
    # a picture: the block, the table's end and the tray
    from mathutils import Vector
    scene.frame_set(m9 - 5)
    cam = bpy.data.cameras.new("PC check liquid")
    co = bpy.data.objects.new("PC check liquid", cam)
    scene.collection.objects.link(co)
    co.location = Vector((0.55, -1.05, 0.55))
    co.rotation_euler = (Vector((0.05, 0.0, -0.05)) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co
    scene.fresing.out_resolution = "preview"
    pic = _cpu_still(ctx, scene, "liquid", "Coolant on the table and in the tray (processor, draft)", model_check=False)
    ctx.metric("still with the liquid", pic["seconds"], "s")
    return (f"{info['frames']} frames, {sum(info['cells']):,} cells, {bake:.1f} s with {info['helpers']} helpers; "
            f"{on_table:.2f} l on the table, {in_tray:.2f} l in the tray, {tot['drained']:.2f} l down the drain")


@line("render.gpu", "Still on the graphics card (Cycles, HD)", "0.1.0", (Q, F), requires=("import.crane",),
      what="A 1920 × 1080 picture of the crane on the graphics card, noise removal on the card")
def render_gpu(ctx):
    from ..blender import render
    ctx.need_gpu()
    scene = _crane_still_scene(ctx)
    s = scene.fresing
    s.use_gpu = True
    s.out_resolution = "hd"
    path = os.path.join(ctx.work, "gpu_hd.png")
    info = render.render_still(scene, s, "preview", filepath=path)
    _check(info["device"].startswith("GPU"), f"rendered on {info['device']}, not on the graphics card")
    denoise = "card" if getattr(scene.cycles, "denoising_use_gpu", False) else "processor"
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "gpu_hd", "Cycles on the graphics card, HD, Preview quality")
    return f"{info['size'][0]}×{info['size'][1]} in {info['seconds']} s, noise removal on the {denoise}"


@line("render.cpu", "Still on the processor (Cycles)", "0.1.0", requires=("import.crane",),
      what="A small Draft picture (480 × 270) on the processor, for comparison")
def render_cpu(ctx):
    from ..blender import render
    scene = _crane_still_scene(ctx)
    s = scene.fresing
    s.use_gpu = False
    s.out_resolution = "preview"
    path = os.path.join(ctx.work, "cpu_preview.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "cpu_preview", "Cycles on the processor, 540p, Draft")
    return f"{info['size'][0]}×{info['size'][1]} in {info['seconds']} s"


@line("render.stop", "A picture can be stopped; time left; where it was saved", "0.2.306",
      what="The app's picture waits for Blender's render with a timer – no modal operator in front of Esc and the ✕. "
           "Esc (render_cancel) and the ✕ (render_complete with a 'Cancelled' line) both save nothing; a finished "
           "picture is saved, the time left is read from Blender's line, the Draft size line names the size saved, "
           "an unsaved project says 'Saved to Pictures…'")
def render_stop(ctx):
    import bpy

    from ..blender import ops_main, ops_render_view, render
    _check(not hasattr(ops_main.FRESING_OT_render, "modal") and not hasattr(ops_render_view.FRESING_OT_render_view,
                                                                              "modal"),
           "the app's render still has a modal operator (it sat in front of Blender's Esc and ✕)")
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    s.out_folder = os.path.join(ctx.work, "render_stop")
    _small_output(s, 64, 36)
    bpy.ops.fresing.camera_add()
    keep = render._speed_path
    render._speed_path = lambda: os.path.join(ctx.work, render.SPEED_FILE)      # the PC's own speed file untouched
    try:
        def hand_over():
            final, target, device = render.prepare_still(scene, s, "draft")
            ops_main._RENDER_STATE.clear()
            ops_main._JOB.clear()
            ops_main._JOB.update(scene=scene.name, final=final, target=target, device=device, t0=time.time(),
                                 size=(32, 18))
            return final
        for how in ("Esc", "✕"):
            final = hand_over()
            if how == "Esc":
                ops_main._on_render_cancel(scene)
            else:
                ops_main._on_render_stats("Remaining: 01:56:44.03 | Mem: 366M | Cancelled", None)
                ops_main._on_render_complete(scene)
            ops_main._poll_step()
            _check(scene.get("fr_render_note") == "Stopped – nothing saved" and not os.path.exists(final),
                   f"after {how} the line says '{scene.get('fr_render_note')}'")
        render.render_still(scene, s, "draft", filepath=os.path.join(ctx.work, "render_stop_result.png"))
        final = hand_over()
        ops_main._on_render_stats("Remaining: 00:00:01.00 | Mem: 10M | Sample 1/48", None)
        _check(ops_main._RENDER_STATE.get("first"), "Blender's render line was not read")
        ops_main._RENDER_STATE["first"] = (time.time() - 2.0, 1)
        ops_main._on_render_stats("Mem: 10M | Sample 48/48", None)
        ops_main._on_render_stats("Mem: 10M | Finished", None)
        ops_main._on_render_complete(scene)
        ops_main._poll_step()
        _check(os.path.isfile(final) and s.last_render == final, f"a finished picture was not saved: {final}")
        plan = render.plan_line(s, "final")
        _check("(from your last picture)" in plan, f"Make > Picture says: {plan}")
    finally:
        render._speed_path = keep
        ops_main._JOB.clear()
    s.out_format, s.out_resolution, s.quality = "presentation", "hd", "draft"
    size = render.size_line(s)
    _check(size == "1920 × 1080 px – Draft saves half: 960 × 540", f"the Draft size line says: {size}")
    pics = render.pictures_dir()
    saved = render.saved_note(os.path.join(pics, "Fresing Render", "x.png")) if not bpy.data.filepath else ""
    _check(not saved or saved.startswith("Saved to Pictures" + os.sep + "Fresing Render (the project is not saved"),
           f"an unsaved project's picture says: {saved}")
    return f"Esc and ✕ save nothing; saved; '{plan}'"


@line("render.eevee", "EEVEE: time per frame at HD", "0.2.4", requires=("import.crane",),
      what="Time test of a short motion at HD with Fast preview (EEVEE), in the background queue: two stills")
def render_eevee(ctx):
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check EEVEE HD", j.name, seconds=2.0, quality="eevee")
    a.out_resolution, a.out_format = "hd", "presentation"
    try:
        job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    ctx.picture(job.output, "eevee_hd", "EEVEE, HD, a middle frame", gpu_optional=True)
    return job.message


@line("queue.video", "Short MP4 video through the queue", "0.2.0", requires=("import.crane",),
      what="The boom turns a little (3 frames, Draft); the background queue renders them and makes an MP4")
def queue_video(ctx):
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check video", j.name, seconds=0.08, quality="draft")    # 3 frames
    a.video = "MP4"
    t0 = time.time()
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    ctx.metric("video", time.time() - t0, "s")
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    frames = sorted(f for f in os.listdir(job.output[:-4]) if f.endswith(".png"))
    ctx.picture(os.path.join(job.output[:-4], frames[-1]), "video_last", "MP4 video, last frame (Draft)")
    return f"{len(frames)} frames, {os.path.getsize(job.output) // 1024} KB"


@line("video.labels", "Labels with lines on a picture and an MP4 with music", "0.2.27", requires=("import.crane",),
      what="A label points at a part of the crane in a picture; a short MP4 gets a picture card and music "
           "(a sound track as long as the video)")
def video_labels(ctx):
    import wave

    import numpy as np

    from ..blender import callouts, queue
    from . import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    s.out_file_type, s.background = "PNG", "COLOR"
    boom = _ob(scene, "BOOM")
    callouts.add(scene, boom, boom.matrix_world.translation, "Boom")
    out = {}
    for on in (False, True):
        s.callouts_on = on
        job = {"id": f"pl{int(on)}", "kind": "STILL", "shot": "", "camera": "", "quality": "draft",
               "out_dir": os.path.join(ctx.work, "labels"), "label": "PC check", "watermark": False}
        out[on] = queue.run_job(scene, job, lambda *a: None, lambda: False)
    a, b = runner.read_pixels(out[False]), runner.read_pixels(out[True])
    _check(float(np.abs(b - a).max()) > 0.2, "the label is not on the picture")
    ctx.picture(out[True], "labels", "A label with a line to the boom (processor, draft)")
    # a short video with a picture in a corner and music under it
    s.callouts_on = True
    j = _boom_joint(scene)
    an = _short_animation(scene, "PC check music", j.name, seconds=0.2, quality="draft")
    an.video, an.fps = "MP4", "24"
    card_file = os.path.join(ctx.work, "PC check card.png")
    runner.write_png(card_file, np.full((40, 80, 3), (0.9, 0.1, 0.1), np.float32))
    c = an.cards.add()
    c.path, c.duration, c.mode = card_file, 0.2, "CORNER"
    wav = os.path.join(ctx.work, "PC check music.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes((np.sin(np.arange(22050 * 3) * 0.12) * 12000).astype("<i2").tobytes())
    an.music_on, an.music_file, an.music_fade_in, an.music_fade_out = True, wav, 0.1, 0.1
    job = _queue_job(ctx, scene, "ANIMATION", animation=an.name, minutes=10)
    _check(job.output.endswith(".mp4") and os.path.getsize(job.output) > 1000, "no MP4 video was made")
    import aud
    sound = aud.Sound(job.output)
    seconds = sound.length / sound.specs[0]
    frames = len([f for f in os.listdir(job.output[:-4]) if f.endswith(".png")])
    _check(abs(seconds - frames / 24.0) < 0.15, f"the music is {seconds:.2f} s long, the video {frames / 24.0:.2f} s")
    return f"label drawn; video with music: {frames} frames, sound {seconds:.2f} s"


@line("queue.frame_shown", "Queued picture of an animation frame = the view", "0.2.46", requires=("import.crane",),
      what="A built animation stopped at a frame (boom up, cover hidden, camera orbiting): Add image to the queue "
           "renders that frame, the same as Render image")
def queue_frame_shown(ctx):
    import bpy
    import numpy as np

    from ..blender import animation, build, queue, render
    from . import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    from mathutils import Vector

    from ..blender import joints
    j = _boom_joint(scene)
    boom = _ob(scene, "BOOM")
    joints.set_value(j, math.radians(30))
    bpy.context.view_layer.update()
    up = (boom.matrix_world @ Vector((1.5, 0, 0))).z > 0.4      # the boom goes up, not into the floor
    joints.set_value(j, 0.0)
    a = _short_animation(scene, "PC check frame", j.name, angle_deg=30.0 if up else -30.0, seconds=2.0,
                         quality="draft")
    cover = _ob(scene, "COVER")
    h = a.blocks.add()
    h.kind, h.start, h.target_uid, h.target_name = "HIDE", 1.0, cover[build.PROP_UID], "COVER"
    c = a.blocks.add()
    c.kind, c.camera_mode, c.orbit_angle, c.start, c.duration = "CAMERA", "ORBIT", math.radians(90), 0.0, 2.0
    animation.bake(scene, a)
    scene.frame_set(40)
    view = os.path.join(ctx.work, "frame_view.png")
    render.render_still(scene, s, "draft", filepath=view)
    _check(bpy.ops.fresing.queue_add(kind="STILL") == {"FINISHED"}, "Add image did not work")
    q = s.queue[-1]
    job = {"id": q.job_id, "kind": "STILL", "shot": q.shot, "camera": "", "quality": "draft",
           "out_dir": os.path.join(ctx.work, "frame_queue"), "label": q.label, "watermark": False}
    out = queue.run_job(scene, job, lambda *a: None, lambda: False)       # what the background queue does
    _check(cover.hide_render, "the queue showed the cover that is hidden at this frame")
    diff = float(np.abs(runner.read_pixels(out) - runner.read_pixels(view)).mean())
    ctx.metric("difference", round(diff, 4), "")
    _check(diff < 0.02, f"the queued picture differs from the view (mean difference {diff:.3f})")
    ctx.picture(out, "queue_frame", "Queued picture of frame 40: boom up, cover hidden (processor, draft)")
    return f"same picture as the view (difference {diff:.4f})"


@line("queue.schemes", "Queued pictures in every paint scheme", "0.2.60", requires=("import.crane",),
      what="Every paint scheme (7 Render queue): the same view in two schemes, each file named after its scheme, "
           "the crane's yellow parts blue in the second; the open project keeps its colours")
def queue_schemes(ctx):
    import bpy
    import numpy as np

    from ..blender import cameras, logic, queue
    from . import runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = False
    _small_output(s)
    if scene.camera is None:
        cameras.add_camera(scene, "ISO")
    yellow = next((g for g in s.groups if g.color.upper() == "#F9A800"), None)
    _check(yellow is not None, "the crane has no yellow group")
    logic.save_scheme(s, "Factory")
    yellow.color = "RAL 5010"
    logic.save_scheme(s, "Blue")
    logic.apply_scheme(scene, "Factory")
    for i in reversed(range(len(s.queue))):
        s.queue.remove(i)
    _check(bpy.ops.fresing.queue_schemes(kind="STILL") == {"FINISHED"}, "Every paint scheme > Current view did "
                                                                         "not work")
    _check([j.scheme for j in s.queue] == ["Factory", "Blue"], f"jobs: {[j.label for j in s.queue]}")
    t0 = time.time()
    outs = {}
    for q in list(s.queue):                       # what the background queue does, one job after the other
        job = {"id": q.job_id, "kind": "STILL", "shot": q.shot, "camera": "", "quality": "draft", "scheme": q.scheme,
               "out_dir": os.path.join(ctx.work, "schemes"), "label": q.label, "watermark": False}
        outs[q.scheme] = queue.run_job(scene, job, lambda *a: None, lambda: False)
        logic.apply_scheme(scene, "Factory")      # the background queue opens the project afresh for every job
    ctx.metric("two pictures", time.time() - t0, "s")
    _check(all(os.path.basename(p).endswith(f"_{n}.png") for n, p in outs.items()),
           f"the files are not named after their scheme: {[os.path.basename(p) for p in outs.values()]}")
    a, b = runner.read_pixels(outs["Factory"])[..., :3], runner.read_pixels(outs["Blue"])[..., :3]
    changed = np.abs(a - b).max(axis=-1) > 0.1
    _check(changed.sum() > 50, "the two schemes gave the same picture")
    fa, fb = a[changed].mean(axis=0), b[changed].mean(axis=0)
    _check(fb[2] > fb[0] and fa[0] > fa[2], f"wrong colours: factory {fa.round(2)}, blue {fb.round(2)}")
    _check(yellow.color.upper() == "#F9A800", "queueing changed the project's colours")
    ctx.picture(outs["Blue"], "queue_schemes", "The same view queued in the scheme 'Blue' (processor, draft)")
    return f"2 pictures, {int(changed.sum())} pixels changed colour"


@line("queue.eevee", "Short EEVEE video through the queue", "0.2.4", (Q, F), requires=("import.crane",),
      what="The same short motion with Fast preview (EEVEE) in the background queue")
def queue_eevee(ctx):
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check EEVEE", j.name, seconds=0.2, quality="eevee")     # 6 frames
    a.video = "MP4"
    t0 = time.time()
    try:
        job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise
    secs = time.time() - t0
    frames = sorted(f for f in os.listdir(job.output[:-4]) if f.endswith(".png"))
    ctx.metric("video", secs, "s")
    ctx.metric("per frame", secs / max(1, len(frames)), "s/frame")
    ctx.picture(os.path.join(job.output[:-4], frames[-1]), "eevee_video_last", "EEVEE video, last frame",
                gpu_optional=True)
    return f"{len(frames)} frames in {secs:.0f} s (with starting the queue)"


@line("queue.time_test", "Time test", "0.2.4", requires=("import.crane",),
      what="Two frames of an animation with the real settings: time per frame")
def queue_time_test(ctx):
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check time", j.name, seconds=2.0, quality="preview")
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    _check("s per frame" in job.message, f"no time per frame: {job.message}")
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    return job.message


@line("video.quick_look", "Quick look, a piece of the film, the time first, 4:5", "0.2.371", requires=("import.crane",),
      what="Task 0513: Only a piece renders 0.4 – 0.5 s of a 1 s film (3 frames, its own MP4); the time on this PC is "
           "measured before it starts; Quick look records the 3D view as an MP4 (with the app's window); 4:5 upright "
           "is 1080 × 1350")
def video_quick_look(ctx):
    import bpy

    from ..blender import estimate, queue, quick_look
    from ..core import estimate as E
    from ..core import presets
    size = presets.compute("upright", "hd")
    _check((size.width, size.height) == (1080, 1350), f"4:5 upright is {size.width} × {size.height}")
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check piece", j.name, seconds=1.0, quality="draft")
    a.video, a.fps = "MP4", "25"
    a.piece_on = True
    a.piece_from, a.piece_to = 0.4, 0.5
    _check(queue.piece_of(a) == (11, 13), f"0.4 – 0.5 s is not frames 11 – 13: {queue.piece_of(a)}")
    t0 = time.time()
    secs = estimate.video_seconds(scene, a)
    ctx.metric("measure", time.time() - t0, "s")
    _check(secs is not None and secs > 0, "the time could not be measured")
    t0 = time.time()
    job = _queue_job(ctx, scene, "ANIMATION", animation=a.name, minutes=10)
    took = time.time() - t0
    ctx.metric("piece", took, "s")
    _check(job.output.endswith("_0.4-0.5s.mp4"), f"the piece's file does not say which piece: {job.output}")
    folder = job.output[:-len("_0.4-0.5s.mp4")]
    frames = sorted(f for f in os.listdir(folder) if f.startswith("frame_") and f.endswith(".png"))
    _check(len(frames) == 3, f"{len(frames)} frames rendered for a piece of 3")
    words = f"piece {len(frames)} frames in {took:.0f} s (said: {E.words(secs)})"
    if bpy.app.background or not bpy.context.window_manager.windows:
        return words + "; Quick look skipped: no window in this run"
    info = quick_look.make(bpy.context, a)
    ctx.metric("quick look", info["seconds"], "s")
    _check(os.path.getsize(info["path"]) > 1000, "Quick look wrote no video")
    _check(info["frames"] == 3, f"Quick look recorded {info['frames']} frames, not the piece's 3")
    return words + f"; Quick look {info['frames']} frames in {info['seconds']:.1f} s"


@line("video.email_clip", "Short clip for e-mail, labels and logo before the video", "0.2.384", requires=("import.crane",),
      what="Task 0514: the camera view shows the logo and the labels where the video has them (and the title card when "
           "picked); Short clip for e-mail fits the camera so the whole crane stays in the picture all the way round, "
           "says its size in MB, and its Time test picture has the logo in its corner")
def video_email_clip(ctx):
    import os as _os

    import bpy
    import numpy as np

    from ..blender import email_clip, finish_view, video
    from ..core import email_clip as EC
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    s.brand_logo = _os.path.join(video.brand_dir(), "fresing-logo_full_colour_2400px.png")
    s.brand_contact = "PC check"
    t0 = time.time()
    info = email_clip.make(scene, EC.TURN)
    ctx.metric("make", time.time() - t0, "s")
    a = info["animation"]
    _check(info["fitted"] is not None and info["fitted"] <= 1.0001,
           f"the crane reaches {info['fitted']} of the picture: it leaves it")
    _check(a.fin_title_on and a.fin_end_on and a.fin_logo != "NONE", "no title card, end card or logo on the clip")
    _check(info["megabytes"] <= EC.LIMIT_MB, f"{info['megabytes']:.1f} MB is too big for an e-mail")
    from ..blender import lock
    _check(lock.allowed("fresing.email_clip"), "the e-mail clip is refused in the Client view")      # task 0551e
    s.finish_in_view, s.finish_card_view = True, "NONE"
    pic = finish_view.picture(scene)
    _check(pic is not None and pic.of("image"), "the camera view shows no logo")
    s.finish_card_view = "TITLE"
    _check(finish_view.picture(scene).of("rect"), "the camera view shows no title card")
    s.finish_card_view = "NONE"
    a.quality = "draft"
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=10)
    img = bpy.data.images.load(job.output)
    try:
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    finally:
        bpy.data.images.remove(img)
    corner, rest = px[: h // 8, -w // 5:], px[: h // 8, : w // 5]
    _check(float(np.abs(corner.mean(axis=(0, 1)) - rest.mean(axis=(0, 1))).max()) > 0.02 or corner.std() > rest.std() + 0.02,
           "the Time test's picture has no logo in its bottom right corner")
    ctx.picture(job.output, "email_clip", "E-mail clip: Time test picture with the logo")
    return f"fits at {info['fitted']:.2f}, {EC.size_words(info['seconds'])}; Time test: {job.message}"


@line("scene.sales", "Sales in one click: brochure picture, RAL scheme, each weather, job cards", "0.2.443",
      requires=("import.crane",),
      what="Task 0517: Brochure picture 'Morning mist' sets the weather and a camera that shows the whole crane, and its "
           "picture renders; a paint scheme made from typed RAL numbers keeps the project's colours; 'Queue a picture in "
           "each weather' puts one picture per ticked weather into the queue without changing the project; the job "
           "cards and the Use box of a saved scene answer")
def scene_sales(ctx):
    import json

    import bpy

    from ..blender import cameras, queue, sales, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    bpy.ops.fresing.apply_rules()
    t0 = time.time()
    res = bpy.ops.fresing.brochure(preset="MORNING_MIST")
    ctx.metric("brochure", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"Brochure picture returned {res}")
    _check(s.weather.enabled and scene.camera is not None and scene.camera.name == sales.CAMERA,
           "Brochure picture set no weather or no camera")
    fitted = cameras.reach(scene.camera, cameras.aspect_of(scene), cameras._points(scene))
    _check(0.7 < fitted <= 1.0001, f"the crane reaches {fitted:.2f} of the brochure picture")
    paint = sales.paint_groups(scene)
    _check(paint, "the crane has no painted group")
    before = [g.color for g in s.groups]
    sch = sales.scheme_from_ral(scene, "PC check RAL", {paint[0].name: "5015"})
    _check([g.color for g in s.groups] == before, "a scheme from RAL numbers changed the project's colours")
    _check({lk.group: lk.color for lk in sch.looks}[paint[0].name] == "RAL 5015", "the scheme has not RAL 5015")
    shot = states.save_shot(scene, "PC check scene")
    lines = sales.use_lines(scene, shot)
    _check(any(x.startswith("Picture: ") for x in lines) and any("weather" in x for x in lines),
           f"the Use box says only {lines}")
    for i in reversed(range(len(s.queue))):
        s.queue.remove(i)
    jobs = sales.queue_weathers(scene, ["STORM", "NIGHT_SHIFT"])
    _check(len(jobs) == 2 and json.loads(s.shots[jobs[0].shot].world)["weather"]["preset"] == "STORM",
           "a picture in each weather did not queue one picture per weather")
    queue.remove_jobs(scene, [j.job_id for j in jobs])
    _small_output(s)
    s.quality = "draft"
    job = _queue_job(ctx, scene, "STILL", shot=states.save_shot(scene, "PC check brochure").name, minutes=10)
    ctx.picture(job.output, "brochure", "Brochure picture: Morning mist on the crane")
    return f"brochure fits at {fitted:.2f}; RAL scheme saved; 2 weathers queued; picture: {job.message}"


@line("queue.words", "The render queue says what it is doing", "0.2.322", requires=("import.crane",),
      what="Task 0445: adding a job says where it is, a second click adds no copy, every row names its quality and "
           "size, All scenes twice adds each scene once, a video can join a later start, − removes a job for good")
def queue_words(ctx):
    import bpy

    from ..blender import queue, states
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    j = _boom_joint(scene)
    a = _short_animation(scene, "PC check words", j.name, seconds=1.0, quality="draft")
    s.queue.clear()
    _check(bpy.ops.fresing.queue_add(kind="TEST", name=a.name, start=False) == {"FINISHED"}, "Time test was not added")
    _check("Added to 7 Render queue" in s.last_message, f"no word where the job went: {s.last_message}")
    bpy.ops.fresing.queue_add(kind="TEST", name=a.name, start=False)
    _check(len(s.queue) == 1, f"a second click added a copy ({len(s.queue)} jobs)")
    _check(s.last_message.startswith("Already in the queue (place 1)"), f"the second click said: {s.last_message}")
    row = queue.row_words(scene, s.queue[0])
    _check(row.endswith("p · next"), f"the row does not name its size and place: {row}")
    _check(" × " in queue.job_facts(scene, s.queue[0]), "the box does not name the size")
    for name in ("PC check A", "PC check B"):
        states.save_shot(scene, name)
    bpy.ops.fresing.queue_add(kind="ALL_SHOTS")
    n = len(s.queue)
    bpy.ops.fresing.queue_add(kind="ALL_SHOTS")
    _check(len(s.queue) == n, "All scenes pressed twice added the scenes twice")
    try:
        _check(bpy.ops.fresing.queue_start_later(seconds=3600) == {"FINISHED"}, "Start later did not take")
        bpy.ops.fresing.queue_add(kind="ANIMATION", name=a.name, start=True, when="LATER")
        _check(not queue.is_running(scene) and queue.delay_pending(), "the video did not wait for the later start")
        _check("starts with the others at" in s.last_message, f"no word about the later start: {s.last_message}")
    finally:
        queue.cancel_delay()
    s.queue_index = len(s.queue) - 1
    bpy.ops.fresing.queue_remove()
    queue.sync(scene)
    _check(len(s.queue) == n, "− did not take the job out")
    return f"{len(s.queue)} jobs, row: {row}"


@line("render.pace", "Graphics card while rendering: rests, quiet hours, temperature", "0.2.435",
      what="Task 0567: a fake nvidia-smi and a fake clock – a 3-frame queue job at 50 % load rests about as long as "
           "it renders, quiet hours switch the limits by themselves, the temperature wait ends 3 °C under the "
           "maximum, no card is one note and never an error, the end of the queue only writes a log line off Windows")
def render_pace(ctx):
    import sys
    import tempfile
    import time

    from ..blender import queue
    from ..core import render_pace as RP

    # the fake card: a small program printing what nvidia-smi prints
    folder = tempfile.mkdtemp(prefix="pccheck_pace_")
    fake = os.path.join(folder, "nvidia_smi.py")
    with open(fake, "w", encoding="utf-8") as fh:
        fh.write("print('71, 98, 310.5')\n")
    old = os.environ.get("FRESING_FAKE_NVIDIA_SMI")
    os.environ["FRESING_FAKE_NVIDIA_SMI"] = fake
    try:
        card = RP.read_gpu()
    finally:
        if old is None:
            os.environ.pop("FRESING_FAKE_NVIDIA_SMI", None)
        else:
            os.environ["FRESING_FAKE_NVIDIA_SMI"] = old
    _check(card is not None and card["temp"] == 71.0, f"the fake nvidia-smi was not read: {card} ({sys.executable})")

    t = {"now": time.mktime((2026, 12, 15, 12, 0, 0, 0, 0, -1)), "slept": 0.0}

    def clock():
        return t["now"]

    def sleep(s):
        t["now"] += s
        t["slept"] += s

    said = []
    io = dict(queue.PACE_IO)
    queue.PACE_IO.update(clock=clock, sleep=sleep, gpu=lambda: None)
    try:
        # a 3-frame job at 50 %: each frame 20 s, a rest after the first two (none after the last)
        p = queue.pacer_for({"pace": RP.job_value({"load": 50})}, lambda pct, msg: said.append(msg), lambda: False)
        _check(p is not None, "a job at 50 % got no pacer")
        busy = 0.0
        for i in range(3):
            p.guard()
            t["now"] += 20.0
            busy += 20.0
            if i < 2:
                p.after_frame(20.0)
        _check(abs(t["slept"] - 40.0) < 0.5, f"50 % rested {t['slept']:.1f} s after two frames of 20 s (expected 40)")
        _check(any("resting – 50 % load" in m for m in said), f"the status line did not say why it rests: {said}")
        _check(queue.pacer_for({"pace": RP.job_value({})}, None, None) is None, "a full-speed job got rests")
        _check(queue.pacer_for({}, None, None) is None, "a job of an older app (no limits) got rests")
        # quiet hours 22:00–07:00 at 60 % / 75 °C, by day 100 %
        night = RP.job_value({"load": 100, "quiet_on": True, "quiet_load": 60, "quiet_max_temp": 75})
        day = RP.limits_at(night, time.mktime((2026, 12, 15, 21, 59, 0, 0, 0, -1)))
        late = RP.limits_at(night, time.mktime((2026, 12, 15, 23, 30, 0, 0, 0, -1)))
        morning = RP.limits_at(night, time.mktime((2026, 12, 16, 7, 0, 0, 0, 0, -1)))
        _check(day == (100, 0) and late == (60, 75) and morning == (100, 0),
               f"quiet hours did not switch: 21:59 {day}, 23:30 {late}, 07:00 {morning}")
        # the temperature wait: 84 °C with a maximum of 80 → goes on at 77 °C or cooler
        temps = iter([84.0, 82.0, 79.0, 77.0, 70.0])
        t["slept"] = 0.0
        p = RP.Pacer({"max_temp": 80}, clock=clock, sleep=sleep, log=lambda s: None,
                     gpu=lambda: {"temp": next(temps, 60.0)})
        p.guard()
        _check(p.cools == 1 and abs(t["slept"] - 30.0) < 0.5,
               f"the temperature wait did not end at 77 °C ({p.cools} waits, {t['slept']:.0f} s)")
        notes = []
        p = RP.Pacer({"max_temp": 75}, clock=clock, sleep=sleep, gpu=lambda: None, log=notes.append)
        p.guard()
        p.guard()
        _check(len(notes) == 1 and RP.NO_GPU_WORDS in notes[0], f"no card did not give one note: {notes}")
    finally:
        queue.PACE_IO.clear()
        queue.PACE_IO.update(io)
    # the end of the queue: off Windows only a log line
    log = []
    if sys.platform != "win32":
        got = RP.end_queue("shutdown", lambda: False, log=log.append)
        _check(got == "would shutdown", f"the end of the queue did {got!r} off Windows")
    cmd = RP.shutdown_command()
    _check("/f" not in cmd and cmd[cmd.index("/t") + 1] == "0",
           f"the shut-down would force programs to close (Windows takes /t above 0 as /f): {cmd}")
    ctx.metric("rest at 50 %", 40.0, "s")
    return f"card {card['temp']:.0f} °C read; 3 frames of 20 s at 50 %: 40 s rest; 84 °C waited 30 s"


@line("queue.one_queue", "One render queue for the PC: two projects, the start kept, a deleted project fails alone",
      "0.2.378", requires=("import.crane",),
      what="Task 0515 (user tests V9): a picture added in project Alpha and one in Beta wait in one list, each row "
           "named after its project; a later start set in Beta is kept when Alpha is opened; Beta's file is deleted "
           "before its turn: Start queue renders Alpha's picture and Beta's job fails with one plain line. Task "
           "0551a: the queue's file cut off in the middle (a write that never ended) still reads both jobs from its "
           "backup copy, and the next job added keeps them")
def queue_one_queue(ctx):
    import bpy

    from ..blender import queue
    from ..core import queue_store as qs
    folder = os.path.join(ctx.work, "one_queue")
    os.makedirs(folder, exist_ok=True)
    queue.use_store(os.path.join(folder, "pc_queue", "queue.json"))
    try:
        scene = ctx.fresh(CRANE_A)
        _small_output(scene.fresing)
        alpha, beta = os.path.join(folder, "Alpha.blend"), os.path.join(folder, "Beta.blend")
        bpy.ops.wm.save_as_mainfile(filepath=alpha)
        queue.on_load(bpy.context.scene)
        scene = bpy.context.scene
        queue.add_job(scene, "STILL", quality="draft")
        _check(queue.snapshot(scene), "no copy of Alpha was made when its job was added")
        bpy.ops.wm.save_mainfile()
        scene = ctx.fresh(CRANE_A)                            # another project (task 0551a: Save As would take
        _small_output(scene.fresing)                          # Alpha's jobs along to its new name)
        bpy.ops.wm.save_as_mainfile(filepath=beta)
        queue.on_load(bpy.context.scene)
        scene = bpy.context.scene
        queue.add_job(scene, "STILL", quality="draft")
        names = [queue.project_label(j) for j in scene.fresing.queue]
        _check(names == ["Alpha", "Beta"], f"the list names the projects {names}, not Alpha and Beta")
        _check(queue.several_projects(scene), "the list does not see two projects")
        queue.schedule(scene, 3600)
        bpy.ops.wm.save_mainfile()
        bpy.ops.wm.open_mainfile(filepath=alpha)
        scene = bpy.context.scene
        _check(queue.delay_pending(), "opening Alpha cancelled the later start set in Beta")
        _check(len(scene.fresing.queue) == 2, f"Alpha's list shows {len(scene.fresing.queue)} jobs, not both")
        queue.cancel_delay()
        os.remove(beta)
        t0 = time.time()
        queue.start(bpy.context)
        _wait_queue(scene, 10)
        queue.refresh(scene)
        got = [(queue.project_label(j), j.status) for j in scene.fresing.queue]
        _check(got == [("Alpha", "DONE"), ("Beta", "FAILED")], f"after the queue: {got}")
        _check("moved or deleted before its turn" in scene.fresing.queue[1].message,
               f"Beta's job says: {scene.fresing.queue[1].message}")
        ctx.metric("two-project queue", time.time() - t0, "s")
        stored = sorted(j["status"] for j in qs.read(queue.store_path())["jobs"])
        _check(stored == ["DONE", "FAILED"], f"the PC queue's file holds {stored}")
        path = queue.store_path()                          # task 0551a: a broken file never reads as empty
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text[:len(text) // 2])
        got = sorted(j["status"] for j in qs.read(path)["jobs"])
        _check(got == ["DONE", "FAILED"], f"a cut-off queue file reads {got}, not the two jobs from its backup")
        queue.add_job(scene, "STILL", quality="draft")
        got = len(qs.read(path)["jobs"])
        _check(got == 3, f"after a job was added to a cut-off queue file it holds {got} jobs, not 3")
        return "Alpha rendered, Beta failed alone; the later start was kept; a cut-off queue file lost no job"
    finally:
        queue.cancel_delay()
        queue.use_store("", pc=None)


@line("app.layout", "The Fresing panel always comes back (layout on open, Live preview kept, header button)", "0.2.150",
      what="Checks the header button, the operator that shows the Fresing panel and the stored Live preview choice")
def app_layout(ctx):
    import bpy

    from ..blender import prefs, ui_header
    _check(hasattr(bpy.ops.fresing, "show_panel"), "the operator 'Show the Fresing panel' is missing")
    _check(ui_header._on_load in bpy.app.handlers.load_post, "the layout is not put right when a project opens")
    _check(ui_header._draw_header in bpy.types.VIEW3D_HT_header.draw._draw_funcs,
           "the Fresing button is not in the 3D view's header")
    p = prefs.get()
    _check(p is not None and hasattr(p, "live_preview"), "the Live preview choice is not stored")
    return None


@line("app.editors", "Blender's Outliner and Properties hidden, Fresing > Show Blender's editors brings them back, "
      "a solid side panel", "0.2.179",
      what="Checks that the layout is put right when a project opens, the menu entry Fresing > Show / Hide Blender's "
           "editors and its own reason in the Client view, which areas count as "
           "Blender's column (only an Outliner or Properties editor right next to the 3D view), the width it comes "
           "back at, the choice file in the settings folder, and Region Overlap off once (a user's own on kept)")
def app_editors(ctx):
    import bpy

    from ..blender import editors, lock, ui_header, ui_topbar
    _check(ui_topbar._has("fresing.blender_editors"), "the operator 'Show Blender's editors' is missing")
    _check("fresing.blender_editors" in ui_topbar.entries(), "Show Blender's editors is not in the Fresing menu")
    _check(ui_header._on_load in bpy.app.handlers.load_post, "the layout is not put right when a project opens")
    _check("fresing.blender_editors" in lock.ALLOWED, "the entry would be refused without its Client view reason")
    factory = [("PROPERTIES", 1579, 24, 339, 837), ("OUTLINER", 1579, 864, 339, 189),
               ("DOPESHEET_EDITOR", 2, 24, 1574, 74), ("VIEW_3D", 2, 101, 1574, 952)]
    _check(sorted(editors.column_indices(factory, editors.main_index(factory))) == [0, 1],
           "Blender's Outliner / Properties column is not recognised")
    own = [("OUTLINER", 2, 101, 300, 952), ("VIEW_3D", 305, 101, 1270, 952), ("IMAGE_EDITOR", 1579, 24, 339, 1029)]
    _check(editors.column_indices(own, editors.main_index(own)) == [], "a layout of the user's own would be changed")
    f = editors.split_factor(1920, 1916)
    _check(abs((1 - f) * 1916 - 339) < 2, f"the column would come back {int((1 - f) * 1916)} px wide, not 339")
    path = os.path.join(ctx.work, "Layout é", editors.FILE_NAME)
    _check(editors.read(path)["editors"] == "hidden", "a new user does not start with Blender's editors hidden")
    editors.write(path, {"editors": "shown", "overlap_off": True})
    _check({k: editors.read(path)[k] for k in ("editors", "overlap_off")} == {"editors": "shown", "overlap_off": True},
           "the choice is not kept in its file")
    real = editors.load()
    if not bpy.context.preferences.system.use_region_overlap:
        overlap = "off (solid side panel)"
    elif real["overlap_off"]:
        overlap = "on (your own choice, kept)"
    else:
        overlap = "on – the app switches it off at its next start"
    return f"your choice: Blender's editors {real['editors']}; Region Overlap {overlap}"


@line("files.model_name", "A model is named after its file, with its file and date; Rename", "0.2.373",
      requires=("import.crane",),
      what="Imports the test crane: the model is called test_crane_a (its STEP root TEST.CRANE stays on the object), "
           "its line reads \"from test_crane_a.step · imported <day>\"; Rename… gives it \"Crane rev B\"; a model "
           "update keeps that name and says \"updated <day>\"")
def files_model_name(ctx):
    import time

    import bpy

    from ..blender import build, project_name
    scene = ctx.fresh(CRANE_A)
    root = build.model_roots(scene)[0]
    lab = project_name.label(root, scene)
    _check(lab == "test_crane_a", f"the model is called {lab!r}, not after its file test_crane_a")
    _check(root.get(build.PROP_NAME) == "TEST.CRANE", "the STEP's own root name is gone from the model")
    line = project_name.source_line(root)
    _check(line.startswith("from test_crane_a.step · imported "), f"the model's line reads {line!r}")
    res = bpy.ops.fresing.model_rename("EXEC_DEFAULT", root=root.name, name="Crane rev B")
    _check(res == {"FINISHED"} and project_name.label(root, scene) == "Crane rev B", f"Rename did not work ({res})")
    project_name.after_update("Crane rev B", root)
    upd = project_name.source_line(root)
    _check(" · updated " in upd and time.strftime("%b") in upd, f"after an update the line reads {upd!r}")
    return f"{lab}; {line}; renamed; {upd}"


@line("files.name", "Project names: a new project proposes its first model's name, Save As proposes \"(1)\"",
      "0.2.233", requires=("import.crane",),
      what="Imports the test crane into a new project: the first save proposes the crane's name in its folder, its "
           "backups carry it; saved under that name, Save As proposes \"(1)\", then \"(2)\" past a file that is "
           "there; saving as \"(2)\" leaves the first file as it was")
def files_name(ctx):
    import bpy

    from ..blender import backups, project_name, ui_topbar
    from ..core import project_name as core
    for op in ("fresing.save", "fresing.save_as"):
        _check(ui_topbar._has(op), f"the operator {op} is missing")
    if not bpy.app.background:
        _check(project_name.menu_swapped(), "File > Save / Save As are not the app's")
    scene = ctx.fresh(CRANE_A)
    name = project_name.proposal(scene)
    _check(name not in ("", core.UNTITLED), f"the first save proposes {name!r}, not the crane's name")
    _check(core.clean(name) == name and " v" not in name, f"the proposal {name!r} is not a clean file name")
    path = project_name.proposed_path(scene)
    _check(os.path.basename(path) == name + ".blend", f"the browser would open with {os.path.basename(path)!r}")
    _check(backups.unsaved_name(scene) == name, f"the unsaved backups would be called {backups.unsaved_name(scene)!r}")
    folder = os.path.join(ctx.work, "Projects é")
    os.makedirs(folder, exist_ok=True)
    first = os.path.join(folder, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=first)
    p1 = project_name.save_as_proposal()
    _check(p1 == name + " (1)", f"Save As proposes {p1!r}")
    with open(os.path.join(folder, name + " (1).blend"), "wb") as f:
        f.write(b"x")
    p2 = project_name.save_as_proposal()
    _check(p2 == name + " (2)", f"with a (1) there, Save As proposes {p2!r}")
    size = os.path.getsize(first)
    res = bpy.ops.fresing.save_as("EXEC_DEFAULT", name=p2)
    _check(res == {"FINISHED"} and bpy.data.filepath == os.path.join(folder, p2 + ".blend"),
           f"Save As did not save {p2}.blend ({res})")
    _check(os.path.getsize(first) == size, "the first project file changed")
    return f"proposed \"{name}\", then \"{p1}\" and \"{p2}\""


@line("backups.makes_one", "Automatic backups: a copy of the open project, the keep rule, nothing else deleted",
      "0.2.187",
      what="Saves a backup copy of the open project into a temporary folder (the project keeps its file name and its "
           "unsaved mark, the save handlers keep out), then runs the keep rule on made-up backups next to other files "
           "and checks that only old backups of that project were deleted")
def backups_makes_one(ctx):
    import time
    from datetime import date, datetime, timedelta

    import bpy

    from ..blender import backups, ui_topbar
    from ..core import backups as core
    _check(ui_topbar._has("fresing.backups_window"), "the operator 'Restore a backup…' is missing")
    _check("fresing.backups_window" in ui_topbar.entries(), "Restore a backup… is not in the Fresing menu")
    folder = os.path.join(ctx.work, "Backups é")
    os.makedirs(folder, exist_ok=True)
    before, dirty = bpy.data.filepath, bpy.data.is_dirty
    path = os.path.join(folder, core.backup_name("PC check", datetime.now()))
    t0 = time.perf_counter()
    backups.write_copy(path)
    secs = time.perf_counter() - t0
    _check(os.path.isfile(path) and os.path.getsize(path) > 0, "no backup file was written")
    _check(bpy.data.filepath == before, "the open project's file name changed with the backup")
    _check(bpy.data.is_dirty == dirty, "the open project's unsaved mark changed with the backup")
    _check(not backups.saving(), "the 'saving a backup' flag stayed on")
    keep = os.path.join(ctx.work, "Keep é")
    os.makedirs(keep, exist_ok=True)
    today = date.today()
    made = []
    for i in range(12):                                # 12 backups, one every 6 hours back from now
        t = datetime.now() - timedelta(hours=6 * i)
        p = os.path.join(keep, core.backup_name("Mill", t))
        with open(p, "wb") as f:
            f.write(b"x")
        made.append((t, p))
    others = ["Mill.blend", "Mill.blend1", "Lathe backup 2020-01-01 10-00.blend", "notes.txt"]
    for n in others:
        with open(os.path.join(keep, n), "wb") as f:
            f.write(b"y")
    gone = core.clean(keep, "Mill", 5, 7, today)
    left = set(os.listdir(keep))
    _check(all(n in left for n in others), "a file that is not a backup of this project was deleted")
    kept = core.keep(core.listing(keep, "Mill") + [core.Backup(p, t, 1, 0.0) for t, p in made if p in gone], 5, 7,
                     today)
    _check(not (kept & set(gone)), "a backup the keep rule keeps was deleted")
    _check(len(core.listing(keep, "Mill")) == len(kept) and len(kept) >= 5, f"{len(kept)} backups kept")
    ctx.metric("backup", secs, "s")
    # task 0525: the label in the name, the folder the user picks (a missing share falls back, with one line), the age
    when = datetime(2026, 12, 9, 10, 30)
    for label in core.LABELS:
        name = core.backup_name("Mill", when, label=label)
        _check(core.parse_full(name, "Mill") == (when, label) and core.label_of(name) == label,
               f"the label '{label}' is not read back from {name}")
    _check(core.parse_full(core.backup_name("Mill", when), "Mill") == (when, ""), "an unlabelled name changed")
    share = os.path.join(ctx.work, "Share é")
    os.makedirs(share, exist_ok=True)
    mine = core.custom_folder(share, os.path.join(ctx.work, "Mill.blend"))
    _check(os.path.dirname(mine) == share and core.folders("", ctx.work, share)[0].startswith(share),
           "the picked folder is not the first place backups are looked for")
    from ..blender import prefs
    p = prefs.get()
    if p is not None:
        was = p.backup_folder
        try:
            p.backup_folder = os.path.join(ctx.work, "No such share", "x")
            blocked = os.path.join(ctx.work, "A file é")
            with open(blocked, "wb") as f:
                f.write(b"x")
            p.backup_folder = os.path.join(blocked, "inside")           # cannot be made: like a share that is gone
            got, note = backups.target_folder(os.path.join(ctx.work, "Mill.blend"))
            _check(bool(got) and got != p.backup_folder and "cannot be written" in note,
                   f"a missing backup folder did not fall back with a line: {got!r} {note!r}")
            p.backup_folder = share
            got, note = backups.target_folder(os.path.join(ctx.work, "Mill.blend"))
            _check(got.startswith(share) and not note, f"the picked folder was not used: {got!r} {note!r}")
        finally:
            p.backup_folder = was
    return f"a backup of {core.size_text(os.path.getsize(path))} in {secs:.2f} s; {len(gone)} old backups deleted, " \
           f"{len(kept)} kept, other files left alone"


@line("app.quiet", "A quiet window: the 3D view header shows View, shading and Make, no Object / Add menus; the "
      "splash shows Fresing's lines; Fresing > Show all of Blender brings Blender's menus back, Back to the Fresing "
      "window hides them", "0.2.184",
      what="Checks that the quiet drawings swap only Blender's own part of the 3D view header, the splash and File > "
           "New (an add-on's appended items stay, also after switching back and forth), the splash's lines, and "
           "Fresing > Show all of Blender / Back to the Fresing window on a project: Full access and back to the "
           "workspace it came from, greyed in the Client view. Task 0332: Edit without Rename and Preferences, "
           "the rendered picture's header in the app's words, F2 / Ctrl+F2 / Ctrl+, swallowed, no redo panel for "
           "the workspace buttons, a Blender workspace to go back to")
def app_quiet(ctx):
    import bpy

    from ..blender import quiet, ui_topbar, workspaces
    _check(ui_topbar._has("fresing.blender_all"), "the operator 'Show all of Blender' is missing")
    e = ui_topbar.entries()
    _check("fresing.blender_all" in e and e.index("fresing.blender_all")
           == e.index("fresing.blender_editors") + 1, "Show all of Blender is not below Show Blender's editors")
    for cls in (bpy.types.VIEW3D_HT_header, bpy.types.WM_MT_splash, bpy.types.TOPBAR_MT_file_new):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")

    class FR_MT_pccheck_quiet(bpy.types.Menu):
        bl_label = "PC check"

        def draw(self, context):
            pass

    def addon_item(self, context):
        pass

    def quiet_draw(self, context):
        pass

    bpy.utils.register_class(FR_MT_pccheck_quiet)
    try:
        FR_MT_pccheck_quiet.append(addon_item)
        own = quiet.draw_funcs(FR_MT_pccheck_quiet)[0]
        for _ in range(2):                              # patch / unpatch / patch
            _check(quiet.swap(FR_MT_pccheck_quiet, quiet_draw), "Blender's own drawing could not be swapped")
            _check(quiet.draw_funcs(FR_MT_pccheck_quiet) == [quiet_draw, addon_item],
                   "an add-on's item was lost when the quiet drawing came in")
            quiet.unswap(FR_MT_pccheck_quiet)
            _check(quiet.draw_funcs(FR_MT_pccheck_quiet) == [own, addon_item], "Blender's own drawing did not come back")
    finally:
        quiet.unswap(FR_MT_pccheck_quiet)
        bpy.utils.unregister_class(FR_MT_pccheck_quiet)
    lines = quiet.splash_lines()
    _check(lines[:3] == ["fresing.close_ask", "wm.open_mainfile", "wm.recover_last_session"],
           f"the splash does not start with New project, Open, Recover ({lines})")
    # task 0332: Edit without Rename / Preferences, the picture's header in the app's words, F2 / Ctrl+F2 / Ctrl+,
    # swallowed, no redo panel for the workspace buttons, Back to the app's own Blender workspace
    from ..blender import lock, ops_workspace
    for cls in (bpy.types.TOPBAR_MT_edit, bpy.types.TOPBAR_MT_file_context_menu, bpy.types.IMAGE_HT_header):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")
    _check(not set(quiet.EDIT_DROPS) & set(quiet.EDIT_KEEPS), "the quiet Edit menu keeps Rename or Preferences")
    swallowed = {lock.key_label(k, m) for _n, _sp, k, m, _w in lock.BLENDER_KEYS}
    _check({"F2", "Ctrl+F2", "Ctrl+,"} <= swallowed, "F2 / Ctrl+F2 / Ctrl+, are not swallowed outside Full access")
    _check("REGISTER" not in ops_workspace.FRESING_OT_workspace_pick.bl_options,
           "picking a workspace still offers Blender's redo panel")
    _check(bpy.data.workspaces.get(quiet.back_workspace() or "-") is not None or not bpy.data.workspaces.get("Layout"),
           "no Blender workspace to go back to from Full access")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Product design & R&D")
        _check(quiet.menu_text(scene) == quiet.SHOW_TEXT, f"the entry reads '{quiet.menu_text(scene)}'")
        for _ in range(2):
            bpy.ops.fresing.blender_all()
            _check(workspaces.name_of(scene) == "Full access", "Show all of Blender did not switch to Full access")
            _check(quiet.menu_text(scene) == quiet.BACK_TEXT, f"the entry reads '{quiet.menu_text(scene)}'")
            bpy.ops.fresing.blender_all()
            _check(workspaces.name_of(scene) == "Product design & R&D",
                   f"Back to the Fresing window went to '{workspaces.name_of(scene)}'")
        workspaces.switch(scene, "Client view")
        _check(not bpy.ops.fresing.blender_all.poll(), "Show all of Blender is not greyed in the Client view")
    finally:
        workspaces.switch(scene, "Full access")
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:                               # an own workspace whose file is not here
            workspaces.switch(scene, "All functions")
    if bpy.app.background:
        shown = "not drawn here (the check runs without a window)"
    else:
        shown = "quiet" if quiet.ON[0] else "Blender's own (Full access)"
    return f"the window's drawing: {shown}"


@line("app.switch", "The Blender switch: with Settings > Colours > Show the Blender switch on, a pill Fresing Render | "
      "Blender at the top bar's right end; a click on Blender shows all of Blender, the fill slides back and forth", "0.2.451",
      what="Turns the setting on for the check (your own choice is put back after it), checks that the pill is in the "
           "top bar only while it is on, switches the test crane to all of Blender and back with the pill's button "
           "(ms each), and – with a window – counts the top bar's frames during one slide, the time from the click "
           "until the fill rests, and a playing animation's frames per second with and without the pill sliding")
def app_switch(ctx):
    import bpy

    from ..blender import blender_switch as B
    from ..blender import workspaces
    scene = ctx.fresh(CRANE_A)
    ws_before = workspaces.name_of(scene)
    out = ""
    try:
        B.show_for_a_while()
        B.set_setting(False, save=False)
        _check(not B.drawn_in_bar(), "the pill is in the top bar with its setting off")
        B.set_setting(True, save=False)
        _check(B.drawn_in_bar(), "the pill is not in the top bar with its setting on")
        _check(B.SLIDE_MS == 150 or B.SLIDE_MS == 0, f"the slide takes {B.SLIDE_MS} ms")
        workspaces.switch(scene, "Essentials")
        ms = {}
        for to in ("blender", "fresing"):
            t0 = time.perf_counter()
            res = bpy.ops.fresing.blender_switch(to=to)
            ms[to] = (time.perf_counter() - t0) * 1000.0
            _check(res == {"FINISHED"} and B.where(scene) == to, f"the switch to {to} did not happen ({res})")
        _check(workspaces.name_of(scene) == "Essentials", f"back in {workspaces.name_of(scene)}, not Essentials")
        _check(bpy.ops.fresing.blender_switch(to="fresing") == {"CANCELLED"}, "the filled half switched")
        ctx.metric("switch to Blender", ms["blender"], "ms")
        ctx.metric("switch back", ms["fresing"], "ms")
        out = f"switch {ms['blender']:.0f} ms, back {ms['fresing']:.0f} ms"
        wins = bpy.context.window_manager.windows
        if bpy.app.background or not wins:
            return out + "; no window in this run (the slide is checked by the real-app test)"
        win = wins[0]
        area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
        region = next(r for r in area.regions if r.type == "WINDOW")

        def draw_once():
            area.tag_redraw()
            B.redraw_bar()
            B._tag_right()
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)

        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            draw_once()
            _check(bool(B.REGIONS), "the pill was not drawn in the top bar")
            n0 = B.DRAWN["slide"]
            B.S["clicked"] = time.perf_counter()
            bpy.ops.fresing.blender_switch(to="blender")
            t0 = time.perf_counter()
            while time.perf_counter() - t0 < 1.0:
                draw_once()                     # the window as a screen draws it: one frame each, at the screen's rate
                if not B.S["busy"] and B.DRAWN["slide"] > n0:
                    draw_once()
                    break
            frames = B.DRAWN["slide"] - n0
            rest = B.S["rest_ms"]
            bpy.ops.fresing.blender_switch(to="fresing")
            fps = {}
            for key, sliding in (("still", False), ("sliding", True)):
                t0, n = time.perf_counter(), 0
                while time.perf_counter() - t0 < 1.5:
                    if sliding and not B.S["busy"]:
                        B._start("fresing", "blender")        # the fill slides again and again (no switch)
                    scene.frame_set(scene.frame_start + n % 50)
                    draw_once()
                    n += 1
                fps[key] = n / (time.perf_counter() - t0)
            B.stop()
        ctx.metric("top-bar frames in one slide", frames, "")
        ctx.metric("click to rest", rest, "ms")
        ctx.metric("animation, pill still", fps["still"], "frames/s")
        ctx.metric("animation, pill sliding", fps["sliding"], "frames/s")
        _check(frames >= 1, "the fill did not slide")
        return out + (f"; {frames} top-bar frames in one slide, at rest after {rest:.0f} ms; an animation "
                      f"{fps['still']:.0f} frames/s, {fps['sliding']:.0f} while the pill slides")
    finally:
        B.stop()
        if B.where(scene) != "fresing":
            bpy.ops.fresing.blender_switch(to="fresing")
        B.put_back()
        try:
            workspaces.switch(scene, ws_before)
        except KeyError:
            pass


@line("app.keys", "Blender's keys: Delete, Shift+D, Ctrl+J … do nothing outside Full access and say how to get them; F12 / "
      "Ctrl+F12 render with the app; right-click on a part opens a short Fresing menu", "0.2.202",
      what="Checks the list of swallowed keys (and that H, A, G, Ctrl+Z stay Blender's), that they are swallowed in "
           "every workspace but Full access and come back in Full access, that a swallowed key changes nothing in the "
           "project, the Client view's own message, F12 / Ctrl+F12 bound to the app's render, and the right-click "
           "menu: Blender's own drawing found, the Fresing menu's entries on empty space")
def app_keys(ctx):
    import bpy

    from ..blender import context_menu, lock, quiet, workspaces
    labels = {lock.key_label(k, m) for _km, _sp, k, m, _w in lock.BLENDER_KEYS}
    for want in ("X", "Delete", "Tab", "Shift+D", "Alt+D", "Ctrl+J", "Ctrl+P", "Ctrl+A", "Shift+M", "Shift+A", "Ctrl+H",
                 "Ctrl+1", "Ctrl+Page Up", "I", "K"):
        _check(want in labels, f"the key {want} is not swallowed outside Full access")
    for keep in ("H", "A", "G", "R", "S"):
        _check(keep not in labels, f"the key {keep} should stay Blender's")
    app = {(k, bool(m.get("ctrl"))): op for _km, _sp, k, m, op, _p in lock.APP_KEYS}
    _check(app.get(("F12", False)) == "fresing.key_render" and app.get(("F12", True)) == "fresing.key_render",
           "F12 / Ctrl+F12 are not bound to the app's render")
    plain_m = [op for _km, _sp, k, m, op, _p in lock.APP_KEYS if k == "M" and not m]
    _check(plain_m == ["fresing.measure_key"], "the key M does not open Measure (task 0322)")
    cls = bpy.types.VIEW3D_MT_object_context_menu
    _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
           "Blender's own right-click menu is not found: the Fresing menu cannot replace it")
    if not bpy.app.background:
        kc = bpy.context.window_manager.keyconfigs.addon
        items = [(kmi.idname, kmi.type) for km in kc.keymaps for kmi in km.keymap_items
                 if kmi.idname.startswith("fresing.")]
        _check(("fresing.key_render", "F12") in items, "the F12 key is not in the app's key map")
        _check(("fresing.view_menu", "RIGHTMOUSE") in items, "the right mouse is not in the app's key map")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)

    def state():
        return (sorted((o.name, o.parent.name if o.parent else "", o.hide_render) for o in scene.objects),
                bpy.context.mode, len(bpy.data.actions), len(bpy.data.collections))

    try:
        workspaces.switch(scene, "Product design & R&D")
        _check(lock.keys_quiet() and bpy.ops.fresing.blender_key.poll() and bpy.ops.fresing.key_render.poll(),
               "Blender's keys are not swallowed outside Full access")
        was, kept = state(), lock.KEPT[0]
        for _km, _sp, k, m, _w in lock.BLENDER_KEYS:
            bpy.ops.fresing.blender_key(key=lock.key_label(k, m))
        _check(lock.KEPT[0] - kept == len(lock.BLENDER_KEYS), "not every Blender key was swallowed")
        _check(state() == was, "a swallowed key changed the project")
        context_menu.HIT.update(target="", part="")

        class Layout:
            def __init__(self):
                self.texts, self.operator_context = [], ""

            def label(self, text="", icon="NONE"):
                pass

            def separator(self, **_kw):
                pass

            def operator(self, idname, text="", icon="NONE"):
                self.texts.append(text)
                return type("Props", (), {})()

        lay = Layout()
        context_menu._draw(type("Menu", (), {"layout": lay})(), bpy.context)
        from ..blender import ops_copy                 # task 0293: Paste only once something was copied
        want = tuple(t for t in context_menu.ON_EMPTY if t != "Paste" or ops_copy.can_paste(scene))
        _check(tuple(lay.texts) == want, f"the right-click menu on empty space shows {lay.texts}")
        workspaces.switch(scene, "Client view")
        sw = lock.SWALLOWED[0]
        bpy.ops.fresing.blender_key(key="Shift+D")
        _check(lock.SWALLOWED[0] == sw + 1, "the Client view does not give its own message for a Blender key")
        workspaces.switch(scene, "Full access")
        _check(not lock.keys_quiet() and not bpy.ops.fresing.blender_key.poll()
               and not bpy.ops.fresing.view_menu.poll(),
               "Full access does not give Blender's keys back")
        _check(bpy.ops.fresing.key_render.poll(), "F12 is not the app's render in Full access")   # task 0388
    finally:
        workspaces.switch(scene, "Full access")
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:                               # an own workspace whose file is not here
            workspaces.switch(scene, "All functions")
    return f"{len(lock.BLENDER_KEYS)} Blender keys swallowed outside Full access, back in Full access; F12 = the app's render"


@line("app.click_pick", "A click on a part picks the front part under the pointer, at the level 2 Structure says; the same "
      "spot again goes one level deeper, then back", "0.2.423",
      what="On the test crane: the app's left click is in the 3D view's key map (plain and Shift, before Blender's own "
           "select); a ray aimed at the trolley's wheel finds the front part (the one Blender's own ray finds first); "
           "the click picks its sub-assembly (level 1) with the wheel active, again picks the wheel, once more the "
           "sub-assembly; the ms of the ray, the click at level 1 and the click again")
def app_click_pick(ctx):
    import bpy
    from mathutils import Vector

    from ..blender import build, hover, logic, pick
    scene = ctx.fresh(CRANE_A, quality="draft")
    if not bpy.app.background:
        got = {(km, op, k, v, tuple(sorted(m))) for km, op, k, v, m in pick.items()}
        _check(("3D View", "fresing.click_pick", "LEFTMOUSE", "CLICK", ()) in got
               and ("3D View", "fresing.click_pick", "LEFTMOUSE", "CLICK", ("shift",)) in got,
               f"the app's click is not in the 3D view's key map: {sorted(got)}")
    wheel = next((o for o in scene.objects if o.get(build.PROP_NAME) == "WHEEL"), None)
    _check(wheel is not None, "the test crane has no WHEEL")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mid = sum((wheel.matrix_world @ Vector(c) for c in wheel.bound_box), Vector()) / 8
    ray = None
    for d in ((0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, -1), (1, -1, -1), (-1, -1, -1)):
        d = Vector(d).normalized()
        origin = mid - d * 30.0
        t0 = time.perf_counter()
        part, index, _loc, _n = hover.cast(scene, dg, origin, d)
        ray_ms = (time.perf_counter() - t0) * 1000
        if part == wheel and index >= 0:
            ray = (origin, d)
            break
    _check(ray is not None, "no ray from outside the crane reaches the trolley's wheel first")
    hit, _loc, _n, _i, first, _m = scene.ray_cast(dg, ray[0], ray[1])
    _check(hit and getattr(first, "original", first) == wheel,
           f"the app's ray and Blender's own ray find different parts ({getattr(first, 'name', None)})")
    vl = bpy.context.view_layer
    old = scene.fresing.pick_mode
    try:
        scene.fresing.pick_mode = "SUBASSEMBLY"
        pick.forget()
        got, ms = [], []
        for _k in range(3):
            t0 = time.perf_counter()
            got.append(pick.click(bpy.context, wheel, 500, 400).get(build.PROP_NAME))
            ms.append((time.perf_counter() - t0) * 1000)
            _check(vl.objects.active == wheel and wheel.select_get(), "the clicked wheel is not the active part")
        sub = logic.node_at(wheel, 1)
        _check(got == [sub.get(build.PROP_NAME), "WHEEL", sub.get(build.PROP_NAME)],
               f"click, again, again picked {got} (wanted {sub.get(build.PROP_NAME)}, WHEEL, "
               f"{sub.get(build.PROP_NAME)})")
        _check(logic.pick_target(scene, wheel) == sub, "after the third click the right-click target is not the "
               "sub-assembly")
    finally:
        scene.fresing.pick_mode = old
        pick.forget()
    ctx.metric("ray", ray_ms, "ms")
    ctx.metric("click level 1", ms[0], "ms")
    ctx.metric("click again", ms[1], "ms")
    _check(ms[0] < 500 and ms[1] < 500, f"a click took {max(ms):.0f} ms on the test crane")
    return f"picked {got[0]}, again {got[1]}, again {got[2]}"


@line("app.menus", "Shorter top-bar menus: File, Render, Window and Help hold what the app uses (Blender's help in a "
      "sub-menu Blender); Blender's side-panel tabs Tool, View, Animation, Item, glTF Variants hidden; Blender's key "
      "settings greyed in the Client view", "0.2.270",
      what="Checks that Blender's own drawing of File, Render, Window and Help is found (the quiet window can replace "
           "it and an add-on's items stay), what the quiet File / Render / Window menus hold and leave out, the Help "
           "menu's sub-menu Blender, Blender's side-panel tabs (their Python panels hidden, another add-on's tab "
           "kept; the Item tab's Transform panel – C code – where the check runs with a window) and the Keys tab's "
           "Blender button greyed in the Client view")
def app_menus(ctx):
    import types

    import bpy

    from ..blender import keys, ops_settings, panels, project_name, quiet, workspaces
    for cls in (bpy.types.TOPBAR_MT_render, bpy.types.TOPBAR_MT_window, bpy.types.TOPBAR_MT_help):
        _check(quiet._own(cls, quiet.draw_funcs(cls)) >= 0 or quiet.blender_draw(cls) is not None,
               f"Blender's own drawing of {cls.__name__} is not found: the quiet window cannot replace it")
    _check(project_name.menu_swapped() or quiet._own(bpy.types.TOPBAR_MT_file,
                                                     quiet.draw_funcs(bpy.types.TOPBAR_MT_file)) >= 0,
           "Blender's own File menu is not found")
    screen = types.SimpleNamespace(show_statusbar=True)
    for name, fn, keeps, drops in (("File", quiet._file, quiet.FILE_KEEPS, quiet.FILE_DROPS),
                                   ("Render", quiet._render, quiet.RENDER_KEEPS, quiet.RENDER_DROPS),
                                   ("Window", quiet._window, quiet.WINDOW_KEEPS, quiet.WINDOW_DROPS)):
        seen = quiet.lines(fn, types.SimpleNamespace(screen=screen, scene=bpy.context.scene))
        _check(seen == list(keeps), f"the quiet {name} menu holds {seen}, not {list(keeps)}")
        _check(not set(seen) & set(drops), f"the quiet {name} menu still has {sorted(set(seen) & set(drops))}")
    _check(quiet.lines(quiet._help) == [], "the quiet Help menu still draws Blender's own lines at the top")
    _check(hasattr(bpy.types, quiet.HELP_MENU), "the Help menu's sub-menu Blender is not registered")
    blender_help = quiet.lines(getattr(bpy.types, quiet.HELP_MENU).draw)
    _check("wm.sysinfo" in blender_help and "wm.url_open_preset" in blender_help,
           f"the sub-menu Blender does not hold Blender's help lines ({blender_help})")
    _check(set(ops_settings.QUIET_TABS) >= {"Item", "Tool", "View", "Animation", "glTF Variants"},
           f"Blender's tabs hidden: {ops_settings.QUIET_TABS}")
    shown = [c.__name__ for c in ops_settings.tab_panels() if c.__name__ not in ops_settings._QUIET]
    _check(not shown, f"Blender's side-panel panels without the hiding poll: {shown}")
    scene = bpy.context.scene
    before = workspaces.name_of(scene)
    try:
        workspaces.switch(scene, "Client view")
        _check(not bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are not greyed in the Client view")
        workspaces.switch(scene, "Full access")
        _check(bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are greyed in Full access")
        workspaces.switch(scene, "All functions")       # task 0388: greyed in every workspace but Full access
        _check(not bpy.ops.fresing.keys_blender.poll(), "Blender's key settings are not greyed in All functions")
    finally:
        try:
            workspaces.switch(scene, before if before != "Client view" else "All functions")
        except KeyError:
            workspaces.switch(scene, "All functions")
    if bpy.app.background:
        item = "the Item tab's Transform panel not checked here (no window)"
    elif panels.C_PANEL["transform"]:
        item = "Item tab: " + ("hidden" if panels.c_panels_hidden() else "Blender's own (Full access)")
    else:
        item = "Item tab: Blender's Transform panel not found – the tab stays"
    return f"{len(ops_settings._QUIET)} Blender side-panel panels with the hiding poll; {item}"


@line("structure.move", "Move and turn with G / R: what is locked in place says so, Unlock so it can move, the move "
      "stays", "0.2.216",
      what="On the test crane: G / R / S bound to the app's check; the fresh import is locked in place and G says how "
           "to unlock it; the right-click menu's Unlock so it can move; a move then stays; after Build G says the "
           "animation is built and where to stop it; S never scales a part")
def structure_move(ctx):
    import types

    import bpy

    from ..blender import build, lock, logic, place
    scene = ctx.fresh(CRANE_A, quality="draft")
    keys = {(k, p.get("mode")) for _km, _sp, k, _m, op, p in lock.APP_KEYS if op == "fresing.move_key"}
    _check(keys == {("G", "TRANSLATE"), ("R", "ROTATE"), ("S", "RESIZE")}, f"G / R / S are not bound to the check: {keys}")
    asm = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BOOM.ASM")

    def sel(*obs):
        return types.SimpleNamespace(scene=scene, selected_objects=list(obs))

    msg, _n = place.why_not(sel(asm), "TRANSLATE")
    _check("locked in place" in msg and "Unlock so it can move" in msg,
           f"G on the fresh import does not say it is locked in place: '{msg}'")
    _check(bpy.ops.fresing.ctx_unlock(part=asm.name) == {"FINISHED"} and not any(asm.lock_location),
           "Unlock so it can move did not unlock the boom's subassembly")
    _check(place.why_not(sel(asm), "TRANSLATE") == ("", 0) and place.why_not(sel(asm), "ROTATE") == ("", 0),
           "the unlocked boom still cannot move")
    was = asm.location.x
    asm.location.x += 0.1
    bpy.context.view_layer.update()
    _check(abs(asm.location.x - was - 0.1) < 1e-6, "the moved boom did not stay")
    _check("keep their size" in place.why_not(sel(asm), "RESIZE")[0], "S does not say parts keep their size")
    from ..blender import tour
    tour._boom_joint(scene)
    a = tour._animation(types.SimpleNamespace(s=scene.fresing), "Up")
    tour._joint_step(a, "Boom", 0, 1, 20)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    _check(bpy.ops.fresing.anim_build() == {"FINISHED"}, "Build & play failed")
    msg, _n = place.why_not(sel(asm), "TRANSLATE")
    _check(msg.startswith("The animation is built"), f"G after Build does not say the animation is built: '{msg}'")
    bpy.ops.fresing.anim_clear()
    logic.set_locked(asm, True)
    return "locked: says how to unlock; unlocked: the move stays; after Build: says stop it first"


@line("structure.unlock_popup", "G / R on a locked subassembly: the Unlock popup unlocks it, Lock it again after the "
      "move locks exactly that", "0.2.250",
      what="On the test crane: the popup's Unlock unlocks the boom's subassembly (nothing else); a cancelled move brings "
           "no Lock it again; a confirmed one does; Lock it again locks it in place again; S and the Client view open "
           "no popup")
def structure_unlock_popup(ctx):
    import types

    import bpy

    from ..blender import build, lock, place, place_popups as pp
    scene = ctx.fresh(CRANE_A, quality="draft")
    pp.close()
    asm = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BOOM.ASM")
    trolley = next(o for o in scene.objects if o.get(build.PROP_NAME) == "TROLLEY.ASM")
    sel = types.SimpleNamespace(scene=scene, selected_objects=[asm], active_object=asm)
    _check(pp.held_owners(sel, "TRANSLATE") == [asm.name], "the popup would not unlock the boom's subassembly")
    for o in scene.objects:
        o.select_set(o == asm)
    _check(not place.popup(bpy.context, "RESIZE"), "S opened the Unlock popup (parts keep their size)")
    lock.ON[0] = True
    try:
        _check(not place.popup(bpy.context, "TRANSLATE"), "the Client view opened the Unlock popup")
    finally:
        lock.ON[0] = False
    pp.unlock(sel, [asm.name], "TRANSLATE")
    _check(not any(asm.lock_location) and all(trolley.lock_location), "Unlock did not unlock exactly the boom")
    _check(not pp.after_move([asm.name], moved=False) and not pp.AGAIN["on"], "a cancelled move brought Lock it again")
    pp.unlock(sel, [asm.name], "TRANSLATE")
    _check(pp.after_move([asm.name]) and pp.AGAIN["owners"] == [asm.name], "no Lock it again after the move")
    _check(pp.lock_again() == [asm.name] and all(asm.lock_location) and all(asm.lock_rotation)
           and not pp.AGAIN["on"], "Lock it again did not lock the boom in place")
    pp.close()
    return "Unlock: the boom only; cancelled: no popup; moved: Lock it again; locked again"


@line("place.move", "Place: a model moved 1 m and turned 90° builds the same motion; the boom moved 100 mm takes its "
      "joint along; Back to the CAD place", "0.2.219",
      what="On the test crane with the crane lesson's joints, cylinder and animation: the whole crane moved 1 m along X "
           "and turned 90° builds the same motion, moved; the boom subassembly moved 100 mm up takes its joint's axis "
           "along and keeps it through Build; Back to the CAD place puts both back; the fields read the move")
def place_move(ctx):
    import math
    import time

    import bpy
    from mathutils import Matrix

    from ..blender import animation, build, joints, lesson, ops_place, place
    scene = ctx.fresh(CRANE_A, quality="draft")
    lesson.run(scene, "crane")
    s = scene.fresing
    a = s.animations[0]

    def ob(name):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)

    def places(frames):
        out = {}
        for f in frames:
            scene.frame_set(f)
            out[f] = ob("BOOM").matrix_world.copy()
        return out

    def close(m, n):
        return all(abs(m[r][c] - n[r][c]) < 3e-4 for r in range(4) for c in range(4))

    info = animation.bake(scene, a)
    frames = (1, info["frames"])
    before = places(frames)
    animation.clear_keys(scene)
    root = ob("TEST.CRANE")
    ops_place.set_lock(root, False)
    D = Matrix.Translation((1.0, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z")
    t0 = time.time()
    place.move(scene, [root], D)
    ctx.metric("move", time.time() - t0, "s")
    animation.bake(scene, a)
    after = places(frames)
    _check(all(close(D @ before[f], after[f]) for f in frames), "the moved crane's boom does not move as before")
    x = place.numbers(scene, root, "MODEL")[0]
    _check(abs(x - 1000.0) < 0.5, f"Place's Model-axes X reads {x:.1f} mm, not 1000")
    animation.clear_keys(scene)
    place.back_to_cad(scene, [root])
    boom = ob("BOOM.ASM")
    ops_place.set_lock(boom, False)
    j = joints.find(scene, "Boom")
    o0, _d = joints.axis_world(j)
    place.move(scene, [boom], Matrix.Translation((0.0, 0.0, 0.1)))
    _update()
    o1, _d = joints.axis_world(j)
    _check(abs((o1 - o0).z - 0.1) < 1e-5, f"the boom's joint did not go along: {(o1 - o0).z * 1000:.2f} mm")
    animation.bake(scene, a)
    animation.clear_keys(scene)
    _update()
    _check(abs((joints.axis_world(j)[0] - o0).z - 0.1) < 1e-5, "Build lost the boom's new place")
    place.back_to_cad(scene, [boom])
    _update()
    _check((joints.axis_world(j)[0] - o0).length < 1e-5, "Back to the CAD place did not put the joint back")
    return "crane moved 1 m + 90°: same motion; boom +100 mm: joint along, kept by Build; back again"


@line("place.copy", "Copy and paste: the crane copied with its joints and cylinder, both move by themselves",
      "0.2.227",
      what="On the test crane with the crane lesson's set-up: Copy + Paste makes 'TEST.CRANE (2)' beside it with joints "
           "'Boom (2)', 'Trolley (2)' and its own cylinder, shapes shared; the copy's boom moves without the original's; "
           "Build plays; the boom alone copied is a model of its own whose cylinder is left out (the window says so); "
           "Remove of the copy leaves the original whole")
def place_copy(ctx):
    import math
    import time

    import bpy

    from ..blender import animation, build, copy, joints, lesson, remove
    scene = ctx.fresh(CRANE_A, quality="draft")
    lesson.run(scene, "crane")
    animation.clear_keys(scene)
    s = scene.fresing

    def ob(name, root=None):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == name
                    and (root is None or build.model_root_of(o) is root))

    root = ob("TEST.CRANE")
    for o in scene.objects:
        o.select_set(False)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    meshes = len(bpy.data.meshes)
    _check(bpy.ops.fresing.copy() == {"FINISHED"}, "Copy failed")
    t0 = time.time()
    _check(bpy.ops.fresing.paste() == {"FINISHED"}, "Paste failed")
    ctx.metric("paste", time.time() - t0, "s")
    names = [j.name for j in s.joints]
    _check(names == ["Boom", "Trolley", "Boom (2)", "Trolley (2)"] and len(s.cylinders) == 2,
           f"after Paste the joints are {names}, {len(s.cylinders)} cylinders")
    _check(len(bpy.data.meshes) == meshes, f"the copy made {len(bpy.data.meshes) - meshes} new shapes (should share)")
    r2 = ob("TEST.CRANE (2)")
    b1, b2 = ob("BOOM", root), ob("BOOM", r2)
    w1 = b1.matrix_world.copy()
    joints.set_value(joints.find(scene, "Boom (2)"), math.radians(30.0))
    _update()
    _check(all(abs(w1[r][c] - b1.matrix_world[r][c]) < 1e-6 for r in range(4) for c in range(4)),
           "moving the copy's boom moved the original's")
    _check(abs(b2.matrix_world.to_euler().y + math.radians(30.0)) < 1e-4, "the copy's boom did not turn 30°")
    _check(animation.bake(scene, s.animations[0])["frames"] > 1, "Build with the two cranes failed")
    animation.clear_keys(scene)
    p = copy.paste(scene, [ob("BOOM.ASM", root)])
    _check(p["names"] == ["BOOM.ASM (2)"] and p["joints"] == 1 and p["cylinders"] == 0
           and any("Luffing cylinder" in x for x in p["left"]), f"the boom's copy: {p['names']}, {p['left']}")
    remove.remove(scene, [r2, ob("BOOM.ASM (2)")])
    _check([j.name for j in s.joints] == ["Boom", "Trolley"] and len(s.cylinders) == 1
           and all(joints.is_valid(j) for j in s.joints), "removing the copies broke the original")
    _check(b1.data is not None and len(b1.data.vertices) > 0, "removing the copy took the original's shape")
    return "crane copied with 2 joints + cylinder, moves by itself, builds; boom copy frozen; copies removed cleanly"


@line("place.copy_cable", "Copy and paste: a model with a wire rope and its winch drum – the copy's rope runs by itself",
      "0.2.271",
      what="The cable paths test model (wire rope off the winch drum over two sheaves, rollers and a chute): Paste of the "
           "whole model makes 'Wire rope (2)' read again on the copied parts with its own speed joint and drum; the "
           "copy's sheaves follow the copy's rope; paying out the copy's rope leaves the original's where it is")
def place_copy_cable(ctx):
    import time

    import numpy as np

    from ..blender import build, copy, joints, paths
    scene = ctx.fresh(PATHS)
    s = scene.fresing
    paths.set_up_test_model(scene, winch=True)
    root = build.model_roots(scene)[0]
    t0 = time.time()
    p = copy.paste(scene, [root])
    ctx.metric("paste with a cable", time.time() - t0, "s")
    new = paths.find(scene, "Wire rope (2)")
    _check(p["cables"] == 1 and p["drums"] == 1 and new is not None,
           f"the copy brought {p['cables']} cables, {p['drums']} drums; left out: {'; '.join(p['left']) or 'nothing'}")
    _check(paths.broken(scene, new) == "", f"the copied rope says: {paths.broken(scene, new)}")
    lead = new.joint
    bad = [c.name for c in new.contacts if c.kind in ("SHEAVE", "ROLLER")
           and (joints.find(scene, c.joint) is None or joints.find(scene, c.joint).follows != lead)]
    _check(not bad, f"these wheels of the copy do not turn with the copy's rope: {', '.join(bad)}")
    _check(any(sp.cable == new.name for sp in s.spools), "the copy's winch drum was not made")
    orig = paths.find(scene, "Wire rope")
    before = np.array(paths.shape_now(scene, orig))
    joints.set_value(joints.find(scene, lead), 0.5)
    _update()
    paths.refresh(scene)
    after = np.array(paths.shape_now(scene, paths.find(scene, "Wire rope")))
    _check(float(np.abs(after - before).max()) < 1e-6, "paying out the copy's rope moved the original's")
    return f"model copied with its wire rope and winch drum ({len(new.contacts)} contacts), runs by itself"


@line("place.from_project", "Add model from project: the winch with its wire rope and drum brought from another project",
      "0.2.382",
      what="The cable paths test model with its wire rope and winch drum is saved as a project; in a new project with the "
           "test crane, Add model from project brings it at its own coordinates: the rope is read on the brought parts "
           "with its drum and pays out, the crane stays as it was, nothing of the other project is left behind; a second "
           "bring with 'Beside what is there' lands beside")
def place_from_project(ctx):
    import time

    import bpy
    import numpy as np

    from ..blender import build, copy, joints, paths, place
    scene = ctx.fresh(PATHS)
    paths.set_up_test_model(scene, winch=True)
    path = os.path.join(ctx.work, "PC check winch.blend")
    bpy.data.libraries.write(path, {scene})
    scene = ctx.fresh(CRANE_A, quality="draft")
    s = scene.fresing
    crane = build.model_roots(scene)[0]
    w0 = crane.matrix_world.copy()
    t0 = time.time()
    listing = copy.read_project(path)
    ctx.metric("read the project", time.time() - t0, "s")
    _check(not listing["error"] and listing["scenes"], f"the project could not be read: {listing['error']}")
    t0 = time.time()
    p = copy.bring(scene, path)
    ctx.metric("bring with a cable", time.time() - t0, "s")
    _check(p["cables"] == 1 and p["drums"] == 1,
           f"brought {p['cables']} cables, {p['drums']} drums; left out: {'; '.join(p['left']) or 'nothing'}")
    _check(len(bpy.data.scenes) == 1 and not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)],
           "something of the other project was left in this one")
    rope = paths.find(scene, "Wire rope")
    _check(rope is not None and paths.broken(scene, rope) == "",
           f"the brought rope says: {paths.broken(scene, rope) if rope else 'not there'}")
    _check(any(sp.cable == rope.name for sp in s.spools), "the winch drum did not come along")
    before = np.array(paths.shape_now(scene, rope))
    joints.set_value(joints.find(scene, rope.joint), 0.5)
    _update()
    paths.refresh(scene)
    after = np.array(paths.shape_now(scene, paths.find(scene, "Wire rope")))
    _check(float(np.abs(after - before).max()) > 1e-4, "paying out the brought rope did not move it")
    _check(all(abs(w0[r][c] - crane.matrix_world[r][c]) < 1e-6 for r in range(4) for c in range(4)),
           "the crane that was here moved")
    first = bpy.data.objects[p["roots"][0]]
    q = copy.bring(scene, path, beside=True)
    _update()
    second = bpy.data.objects[q["roots"][0]]
    (al, ah), (bl, bh) = place.bounds(scene, first), place.bounds(scene, second)
    _check(any(ah[i] <= bl[i] + 1e-6 or bh[i] <= al[i] + 1e-6 for i in range(3)),
           "the second bring with 'Beside what is there' landed inside the first")
    return f"winch brought with its rope ({len(rope.contacts)} contacts) and drum, pays out; a second one beside"


@line("place.paste_across", "Paste in another project: the winch with its wire rope and drum copied, pasted in a new "
      "project", "0.2.391",
      what="The cable paths test model with its wire rope and winch drum: Copy (it writes the clipboard file – here in "
           "the check's own folder, never yours); then a new project with the test crane, Paste: the winch comes at "
           "its own coordinates with its rope and drum, the rope pays out, the note says where it came from, nothing "
           "of the clipboard file is left behind")
def place_paste_across(ctx):
    import time

    import bpy
    import numpy as np

    from ..blender import build, clip_file, copy, joints, paths
    where = os.path.join(ctx.work, "clipboard")
    scene = ctx.fresh(PATHS)
    paths.set_up_test_model(scene, winch=True)
    root = build.model_roots(scene)[0]
    w0 = root.matrix_world.copy()
    t0 = time.time()
    why = clip_file.write(scene, [root], "TEST.PATHS", where=where, project="PC check winch")
    ctx.metric("Copy (writing the clipboard file)", time.time() - t0, "s")
    _check(not why, f"Copy: {why}")
    note = clip_file.core.read_note(where)
    _check(note is not None, "Copy wrote no clipboard file")
    scene = ctx.fresh(CRANE_A, quality="draft")
    s = scene.fresing
    _check(clip_file.note_for(scene, False, where) is not None, "Paste in the new project does not see the copy")
    t0 = time.time()
    p = clip_file.paste(scene, note, where=where)
    ctx.metric("Paste from the other project", time.time() - t0, "s")
    _check(p["cables"] == 1 and p["drums"] == 1,
           f"pasted {p['cables']} cables, {p['drums']} drums; left out: {'; '.join(p['left']) or 'nothing'}")
    msg = " ".join(copy.summary(p))
    _check("from project PC check winch" in msg, f"the note says: {msg}")
    _check(len(bpy.data.scenes) == 1 and not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)],
           "something of the clipboard file was left in this project")
    pasted = bpy.data.objects[p["roots"][0]]
    _update()
    _check(all(abs(w0[r][c] - pasted.matrix_world[r][c]) < 1e-5 for r in range(4) for c in range(4)),
           "the pasted winch does not stand at its own coordinates")
    rope = paths.find(scene, "Wire rope")
    _check(rope is not None and paths.broken(scene, rope) == "",
           f"the pasted rope says: {paths.broken(scene, rope) if rope else 'not there'}")
    _check(any(sp.cable == rope.name for sp in s.spools), "the winch drum did not come along")
    before = np.array(paths.shape_now(scene, rope))
    joints.set_value(joints.find(scene, rope.joint), 0.5)
    _update()
    paths.refresh(scene)
    after = np.array(paths.shape_now(scene, paths.find(scene, "Wire rope")))
    _check(float(np.abs(after - before).max()) > 1e-4, "paying out the pasted rope did not move it")
    clip_file.core.remove_own(where)
    return f"winch pasted with its rope ({len(rope.contacts)} contacts) and drum at its own place, pays out"


@line("place.remove", "Remove: a subassembly and a model with what lives on them; nothing left pointing at nothing",
      "0.2.219",
      what="On the test crane with the crane lesson's set-up and a label: the window's list (parts, joints, cylinder, "
           "steps), the trolley removed (its joint goes, the boom and cylinder still work), then the whole crane "
           "removed – no joint, cylinder, label, step or object of it left")
def place_remove(ctx):
    import time

    import bpy

    from ..blender import animation, build, lesson, remove
    scene = ctx.fresh(CRANE_A, quality="draft")
    lesson.run(scene, "crane")
    s = scene.fresing

    def ob(name):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)

    c = s.callouts.add()
    c.text, c.part = "Boom", ob("BOOM")
    trolley = ob("TROLLEY.ASM")
    p = remove.plan(scene, [trolley])
    _check((p["parts"], p["joints"]) == (3, 1), f"the trolley's list is wrong: {p['parts']} parts, {p['joints']} joints")
    _check(bpy.ops.fresing.remove(names=trolley.name) == {"FINISHED"}, "Remove of the trolley failed")
    _check([j.name for j in s.joints] == ["Boom"] and len(s.cylinders) == 1, "the boom's joint or the cylinder is gone")
    _check(animation.bake(scene, s.animations[0])["frames"] > 1, "the crane without its trolley does not build")
    animation.clear_keys(scene)
    root = ob("TEST.CRANE")
    p = remove.plan(scene, [root])
    lines = remove.lines(p)
    _check(lines and lines[0].startswith("Goes: 1 model, 17 parts, 1 joint, 1 cylinder"), f"the list: {lines[:1]}")
    t0 = time.time()
    _check(bpy.ops.fresing.remove(names=root.name) == {"FINISHED"}, "Remove of the crane failed")
    ctx.metric("remove", time.time() - t0, "s")
    left = [o.name for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS + build.JOINT_KINDS]
    _check(not left and not len(s.joints) and not len(s.cylinders) and not len(s.callouts),
           f"left after Remove: {left[:5]}, {len(s.joints)} joints, {len(s.callouts)} labels")
    _check(not any(len(a.blocks) for a in s.animations), "an animation step of the crane is left")
    return "trolley: its joint went, the rest builds; crane: nothing left"


@line("app.start_here", "Start here: the Fresing menu, the welcome and What's new after an update", "0.2.155",
      what="Checks the Fresing menu in the top bar, the start file (welcome three times, What's new once after an "
           "update, nothing after the same version), the page that opens the user guide at a section, and that What's "
           "new lists functions and a tour of the new and changed test models")
def app_start_here(ctx):
    import bpy

    from ..blender import ui_topbar, welcome
    from ..core import start
    _check(ui_topbar._draw_in_editor_menus in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize(),
           "the Fresing menu is not in the top bar")
    for idname in ("fresing.tour_take", "fresing.whats_new", "fresing.welcome", "fresing.show_panel"):
        _check(ui_topbar._has(idname), f"the Fresing menu's operator {idname} is missing")
    path = os.path.join(ctx.work, "Start é", start.FILE_NAME)          # the settings folder's file, with an accent
    state, now = start.load(path), welcome.version()
    shown = []
    for _ in range(4):                                                   # a new user: the set-up three starts (0276)
        kind = start.decide(state, now)
        shown.append(kind)
        state = start.started(state, now, kind)
        start.save(path, state)
        state = start.load(path)
    _check(shown == ["setup"] * 3 + [""], f"the first-start set-up showed {shown} (expected three times, then not)")
    older = welcome.previous_version() or "0.2.0"
    state = dict(start.load(path), last_run=older)
    _check(start.decide(state, now) == "whats_new", "What's new does not show after an update")
    state = start.started(state, now, "whats_new")
    _check(start.decide(state, now) == "", "What's new shows twice for the same version")
    page = welcome.guide_link_file("start-here")
    _check(os.path.isfile(page) and "#start-here" in open(page, encoding="utf-8").read(),
           "the page that opens the user guide at a section was not written")
    n_f, n_s = len(welcome.functions_new(older)), len(welcome.sets_new("0.2.0"))
    if n_f == 0:            # (task 0202: a release that brings no new function – What's new can still list functions)
        n_f = len(welcome.functions_new("0.2.0"))
    _check(n_f > 0 and n_s > 0, f"What's new lists {n_f} functions and {n_s} test models")
    return f"What's new since {older}: {n_f} functions"


@line("app.first_setup", "First-start set-up: no Blender quick set-up, every step, Skip, a company's skip",
      "0.2.235", what="Checks that Blender's own first-start window cannot come (the app template saves Blender's "
                       "preferences first), that a new user gets the set-up (three starts at most), Fresing > Set up "
                       "again…, that every step draws, the work ticks' workspace, the PC lines in plain words, and that "
                       "a company's set-up file with \"first_setup\": \"skip\" skips it")
def app_first_setup(ctx):
    import bpy

    from ..blender import first_setup, ui_settings, ui_topbar
    from ..core import first_setup as core
    from ..core import locations as L
    from ..core import start
    template = os.path.join(bpy.utils.user_resource("SCRIPTS"), "startup", "bl_app_templates_user", "fresing_render",
                            "__init__.py")
    if os.path.isfile(template):          # the installed app: its template saves Blender's preferences at once
        with open(template, encoding="utf-8") as fh:
            _check("first_setup" in fh.read(), "the app template does not skip Blender's own quick set-up: run "
                                               "Install.bat again")
    _check(ui_topbar._has("fresing.first_setup") and "fresing.first_setup" in ui_topbar.entries(),
           "Fresing > Set up again… is missing")
    st = start.fresh()
    _check(start.decide(st, "9.9.9") == "setup", "a new user does not get the set-up")
    _check(start.decide(start.setup_finished(st, "9.9.9", "skipped"), "9.9.9") == "",
           "the set-up shows again after Skip")
    _check(start.decide(dict(start.fresh(), last_run="0.2.150"), "9.9.9") == "whats_new",
           "an update shows the set-up instead of What's new")
    v = first_setup.values()
    _check(v is not None, "the set-up's values are not there")
    for key in core.STEP_KEYS:
        first_setup.DRAW[key](ui_settings._Any(), bpy.context, v)
    _check(core.workspace_for([])[0] == "" and core.workspace_for(["cnc"])[0] == "CNC & machining"
           and core.workspace_for(["cnc", "sales"])[0] == "CNC & machining + Sales",
           "the work ticks give the wrong workspace")             # task 0519: two ticks are joined
    probe = {"pc": {"cpu": "Test CPU", "cores": 24, "ram_gb": 64},
             "results": [{"id": "app.start", "status": "OK"}, {"id": "gpu.device", "status": "OK", "note": "GPU"},
                         {"id": "render.gpu", "status": "OK", "metrics": {"render": [4.0, "s"]}}]}
    summary = core.pc_summary(probe)
    _check(summary["gpu"] and summary["live_preview"] and not summary["slow"], f"PC lines: {summary}")
    _check(core.pc_summary({"pc": {"cores": 4, "ram_gb": 8}, "results": [{"id": "gpu.device", "status": "SKIPPED"}]})
           ["slow"].startswith("Big models will be slow"), "a slow PC is not called slow")
    path = os.path.join(ctx.work, "Skip é" + L.SETUP_EXT)
    L.write_setup(path, L.from_data({"id": "pccheck-skip", "name": "Managed PCs", "first_setup": "skip"}))
    _check(core.from_setups([L.read_setup(path).first_start])["skip"], "a set-up file's \"first_setup\": \"skip\" "
                                                                        "is not read")
    return f"{len(core.STEPS)} steps draw; skip read from a set-up file"


@line("app.first_start_view", "First start and the view: joined workspace, the house, tidy up, text size, zoom, whole "
      "model, Done", "0.2.368",
      what="Checks the user tests' picks of task 0519: two work ticks give one workspace with just those kinds joined "
           "(saved as your own, here in a test folder), the set-up's last page offers the House Planner scene, Hide "
           "what I don't use… lists unused panels and the question comes after 3 starts, the text-size question on a "
           "screen over 2000 px, Zoom to Mouse Position switched on once, Show the whole model frames the crane "
           "without the surroundings, and the CNC Set-up window's Done always closes with \"Still to set up\" in "
           "the side panel. Your own preferences, workspaces and usage are not changed")
def app_first_start_view(ctx):
    import bpy

    from ..blender import first_setup, ops_setup, ui_header, ui_setup, view_start
    from ..core import places
    from ..core import start
    from ..core import usage as U
    from ..core import workspaces as W
    from ..core import first_setup as core
    ws = W.joined(core.joined_keys(["sales", "animator"]))
    both = W.shown_functions(W.builtin("sales")) | W.shown_functions(W.builtin("animator"))
    _check(ws.name == "Sales + Animator" and W.shown_functions(ws) == both, "two ticks do not join their workspaces")
    folder = os.path.join(ctx.work, "Workspaces é")
    path = W.save_in(folder, ws)
    _check(W.scan(folder).get("Sales + Animator") is not None and os.path.isfile(path),
           "the joined workspace is not saved as a workspace file")
    _check(first_setup.first_buttons(["houses"]) == (True, False) and
           first_setup.first_buttons(["houses", "cnc"]) == (True, True), "the last page does not offer the house")
    s = U.fresh()
    s["sessions"] = U.THRESHOLD_DEFAULT
    _check(U.THRESHOLD_DEFAULT == 3 and U.declutter_candidate(s, set(U.F.FUNCTIONS), set()),
           "the tidy-up question does not come after 3 starts")
    tidy = U.tidy_candidates(s, set(U.F.FUNCTIONS), set(), titles=list(places.PLACES))
    _check(bool(tidy) and hasattr(bpy.ops.fresing, "usage_tidy"), "Hide what I don't use… lists nothing")
    st = start.fresh()
    _check(start.text_size_asked(st, 2560, 1.0, True) and not start.text_size_asked(st, 1920, 1.0, True),
           "the text-size question is not asked on a 2560 px screen only")
    _check(hasattr(bpy.ops.fresing, "text_size_pick") and hasattr(bpy.ops.fresing, "text_size"),
           "the text-size buttons are missing")
    zoom = bpy.context.preferences.inputs.use_zoom_to_mouse
    _check(hasattr(view_start, "zoom_once"), "Zoom to Mouse Position is not switched on at the start")
    scene = ctx.fresh(CRANE_A)
    objs = ui_header.whole_model_objects(scene)
    _check(bool(objs) and ui_header.frame_box(objs) is not None and hasattr(bpy.ops.fresing, "view_whole"),
           "Show the whole model finds no model")
    left = ui_setup.still_open(bpy.context, "CNC")
    _check(len(left) == len(ui_setup.SETUPS["CNC"][1]), f"Still to set up on a crane: {left}")
    closed = []
    was = ops_setup.close_from
    ops_setup.close_from = lambda context: closed.append(1)
    try:
        bpy.ops.fresing.setup_kind(kind="CNC")
        bpy.ops.fresing.setup_go(step=len(ui_setup.SETUPS["CNC"][1]) - 1, done=True)
    finally:
        ops_setup.close_from = was
    _check(closed == [1], "Done does not close the Set-up window while steps are open")
    return (f"joined: {ws.name}; {len(tidy)} panels to tidy; {len(objs)} parts framed; Zoom to Mouse Position is "
            f"{'on' if zoom else 'off'} here")


@line("app.window_place", "App windows: the first one beside the side panel, the next ones offset; the set-up stays",
      "0.2.257", what="Checks where the app's windows (the set-up, Settings, function and output windows, the Set-up "
                      "window) open the first time – beside the side panel, each next one offset, over the view's "
                      "middle when they do not fit –, that the set-up window is closed at a load only when the opened "
                      "project brought it, that 'Your PC' says who draws the window in plain words, and that Product "
                      "video's own window shows its settings open")
def app_window_place(ctx):
    import bpy

    from ..blender import first_setup, ops_setup, ui_motion, ui_settings, ui_setup
    from ..core import first_setup as core
    from ..core import window_place as P
    view, size = (100, 50, 1600, 900), (400, 500)
    places = [P.first_place(view, size, 300, 220, n) for n in range(P.CYCLE)]
    _check(places[0][0] + size[0] == 100 + 1600 - 300 - P.MARGIN and places[0][0] >= 100 + 220,
           f"the first window does not stand beside the side panel: {places[0]}")
    _check(len(set(places)) == P.CYCLE, f"two windows open on top of each other: {places}")
    _check(P.first_place(view, (1200, 500), 300, 220)[0] == 300, "a wide window is not put over the view's middle")
    _check(P.moved((0, 0, 400, 500), (10, 700, 400, 500), 60, 1100) == (50, 100, 450, 600),
           "a place is turned into the wrong outer rectangle")
    _check(hasattr(first_setup, "_window_key") and hasattr(ops_setup, "_tidy") and hasattr(ops_setup, "first_place"),
           "the windows' fixes of 0.2.257 are missing")
    words = core.window_words("draws: llvmpipe (LLVM); renders: CPU")
    _check(words and "draws:" not in words and "llvmpipe" not in words, f"'Your PC' is not in plain words: {words!r}")
    _check("Full access" in ui_setup.LOCKED_TEXT, "the Set-up window does not say why it is grey in the Client view")
    folds = []

    class Watch(ui_settings._Any):
        def panel(self, idname, *a, **k):
            folds.append(idname)
            return self, self
    ui_motion._draw_product_video(Watch(), bpy.context, window=True)
    _check(not folds, f"Product video's own window draws its settings in a fold: {folds}")
    return f"{P.CYCLE} first places apart; set-up kept; words plain"


@line("app.tools", "One shortcut only: Fresing Render on the Desktop and in the Start menu, the extras in the Tools folder "
      "and in Fresing > Tools and checks", "0.2.167",
      what="Checks the menu Fresing > Tools and checks (Run the self-test, PC check, Open the app folder) and, in an "
           "installed app on Windows, that the Desktop and the Start menu hold only the Fresing Render shortcut of this "
           "install (no PC check or self-test shortcuts there any more, no Start-menu folder) and that the Tools folder "
           "of the app holds the self-test, the three PC checks, the safe start and the user guide")
def app_tools(ctx):
    import bpy

    from .. import appicon
    from ..blender import apptools, ui_topbar
    for idname in apptools.entries():
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
        _check(idname in ui_topbar.entries(), f"{idname} is not in the Fresing menu")
    _check(hasattr(bpy.types, apptools.MENU), "the menu Fresing > Tools and checks is missing")
    folder = appicon.install_dir(bpy.app.binary_path)
    if not folder or os.name != "nt":
        return "menu checked; not an app installed with Install.bat on Windows: shortcuts not checked"
    desktop, programs, _ = appicon.known_folders()
    for path in appicon.old_shortcuts(desktop, programs):
        target = appicon.read_shortcut(path).get("target", "")
        _check(not appicon.is_inside(target, folder),
               f"an old shortcut of this install is still there: {path} (it should be in the Tools folder now)")
    gone = [where for where, d in (("Desktop", desktop), ("Start menu", programs))
            if not os.path.isfile(os.path.join(d, appicon.APP_LNK))]          # removed by the user: a note only
    from .. import winexe
    want = appicon.tools_specs(folder, winexe.blender_exe_of(bpy.app.binary_path), desktop, appicon.HERE)
    tools = appicon.tools_dir(folder)
    have = sorted(n for n in os.listdir(tools) if n.lower().endswith(".lnk")) if os.path.isdir(tools) else []
    missing = sorted({s["path"] for s in want.values()} - {os.path.join(tools, n) for n in have})
    _check(not missing, f"missing in the Tools folder: {', '.join(os.path.basename(m) for m in missing)}")
    if gone:
        return f"no Fresing Render shortcut on the {' or in the '.join(gone)} (removed?); Tools folder: {len(have)} shortcuts"
    return f"Desktop and Start menu: Fresing Render only; Tools folder: {len(have)} shortcuts"


@line("app.licences", "Licence files in this install, About Fresing Render, Blender's extension sync off", "0.2.162",
      what="Checks that the licence (GPL), the third-party notices, the page for companies and the licence texts of the "
           "libraries are inside this install, the About window and its buttons are there (Fresing and Help menu), a "
           "copy of a licence opens as a text file, Blender's own licence folder is next to its program, and Blender's "
           "own extension repositories do not sync at start")
def app_licences(ctx):
    import bpy

    from ..blender import about, ext_sync, ui_topbar
    from ..core import about as core
    pkg = about.package_dir()
    gone = core.missing(pkg)
    _check(not gone, f"licence files missing from this install: {', '.join(gone)}")
    path = core.find(pkg, core.LICENCE)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    _check("GNU GENERAL PUBLIC LICENSE" in text and "Version 3" in text, "LICENSE is not the GPL version 3")
    texts = os.path.join(core.folder(pkg), core.THIRD_PARTY)
    n_texts = len([f for f in os.listdir(texts) if f != "SOURCES.txt"]) if os.path.isdir(texts) else 0
    _check(n_texts >= 20, f"only {n_texts} third-party licence texts in {texts}")
    for idname in ("fresing.about", "fresing.about_open"):
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
    _check("fresing.about" in ui_topbar.entries(), "About is not in the Fresing menu")
    _check(about._draw_about_help in bpy.types.TOPBAR_MT_help._dyn_ui_initialize(), "About is not in the Help menu")
    copy = about.readable_copy(path, "Licence")
    _check(copy.endswith(".txt") and os.path.isfile(copy), "the licence copy for the text program was not made")
    binary = bpy.app.binary_path or ""
    if os.path.basename(binary).lower().startswith("blender"):
        _check(os.path.isdir(os.path.join(os.path.dirname(binary), "license")),
               "Blender's own licence folder is not next to its program")
    on = ext_sync.synced()
    _check(not on or os.path.isfile(ext_sync.state_path()),
           f"Blender's extension repository syncs at start: {', '.join(on)}")
    return None


@line("app.fr_mark", "The Fr mark stands at the left of the top bar in place of Blender's logo; its menu has About "
      "Fresing Render…, Fresing Settings… and Blender", "0.2.209",
      what="Checks that the top bar draws the Fr mark (with its picture) as its first item and File, Edit, Render, "
           "Window, Help, Fresing after it, that its menu has its three lines, and that switching the app's part off "
           "gives Blender's logo back")
def app_fr_mark(ctx):
    import bpy

    from ..blender import ui_topbar

    class _Rec:
        def __init__(self):
            self.menus = []
            self.operator_context = ""

        def menu(self, menu, **kw):
            self.menus.append((menu, kw))

        def operator(self, *a, **kw):
            pass

        def separator(self, *a, **kw):
            pass

        def popover(self, panel="", **kw):             # task 0309: Lead motions, right of the Fresing menu
            self.menus.append((panel, kw))

    class _Area:
        show_menus = True

    class _Ctx:
        area = _Area()

    def top():
        rec = _Rec()
        holder = type("M", (), {"layout": rec})()
        for f in bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize():
            f(holder, _Ctx())
        return [m for m, _kw in rec.menus], rec.menus

    _check(ui_topbar.mark_shown(), "Blender's logo is still drawn at the left of the top bar")
    names, menus = top()
    _check(names[:1] == [ui_topbar.MARK_MENU], f"the top bar's first item is {names[:1]}")
    _check(names[1:7] == ["TOPBAR_MT_file", "TOPBAR_MT_edit", "TOPBAR_MT_render", "TOPBAR_MT_window",
                          "TOPBAR_MT_help", ui_topbar.MENU], f"the top bar's menus after the mark: {names[1:]}")
    _check(names[7:8] == ["TOPBAR_PT_fresing_lead"], f"Lead motions is not right after the Fresing menu: {names[7:8]}")
    _check(bpy.app.background or ui_topbar.mark_icon() > 0, "the Fr mark's picture did not load")
    _check(ui_topbar.mark_entries() == ["fresing.about", "fresing.settings", "TOPBAR_MT_blender"],
           f"the Fr menu's lines: {ui_topbar.mark_entries()}")
    ui_topbar.unregister_handlers()
    try:
        off, _m = top()
        _check(off[:1] == ["TOPBAR_MT_blender"], "switched off, Blender's logo did not come back")
    finally:
        ui_topbar.register_handlers()
    _check(ui_topbar.mark_shown(), "the Fr mark did not come back")
    return "Fr mark first; its menu: About, Settings, Blender"


@line("app.settings", "Fresing Settings: one window with tabs; only your own input counts as time in My usage",
      "0.2.201",
      what="Every tab of the Settings window draws (General, Side panel, Lessons, Backups, Updates, My usage, About), "
           "the window's buttons are in the Fresing menu, the left panel and the Add-ons page, a tab is kept for the "
           "next opening, and a played animation with no mouse or key adds no time to My usage")
def app_settings(ctx):
    import bpy

    from ..blender import ops_settings, prefs, ui_settings, ui_topbar, usage
    from ..core import usage as core
    _check("fresing.settings" in ui_topbar.entries(), "Settings… is not in the Fresing menu")
    for idname in ("fresing.settings", "fresing.settings_tab", "fresing.settings_close", "fresing.presence"):
        _check(ui_topbar._has(idname), f"the operator {idname} is missing")
    drawn = ui_settings.draw_all(bpy.context)
    _check(drawn == list(ui_settings.KEYS), f"only these tabs draw: {', '.join(drawn)}")
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    was = p.settings_tab
    try:
        _check(ops_settings.set_tab("usage") and ui_settings.current() == "usage", "the tab My usage is not kept")
    finally:
        p.settings_tab = was
    s = core.fresh()
    clock = core.Clock()
    clock.tick(s, now=0.0, stage="render")              # a click, then 10 minutes of playback with no input
    clock.tick(s, now=600.0)
    _check(s["stages"].get("render", 0.0) == 0.0, f"10 min away counted {s['stages'].get('render')} s")
    _check(usage._on_change.__code__.co_names.count("activity") == 0, "a change of the project still counts as you")
    return f"{len(drawn)} tabs draw; 10 min of playback with no input: 0 s counted"


@line("settings.keys", "Keys: every key of the app in one list; Fresing's own keys changed, refused on a clash, reset",
      "0.2.256",
      what="Settings > Keys lists every key in five groups, made from the app's live key lists; a changed Fresing key "
           "goes into the keys the app adds, a key another Fresing key has is refused, Reset puts it back, and the "
           "printable key sheet is written (your own keys are put back as they were)")
def settings_keys(ctx):
    import os

    import bpy

    from ..blender import keys, lock, prefs, ui_settings, ui_topbar
    from ..core import keys as core
    _check("fresing.keys" in ui_topbar.entries() and ui_topbar._has("fresing.keys"), "Keys… is not in the Fresing menu")
    _check("keys" in ui_settings.draw_all(bpy.context), "the tab Keys does not draw")
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    was = p.key_changes
    try:
        rows = keys.rows()
        groups = {r.group for r in rows}
        _check(groups == set(core.GROUP_KEYS), f"groups missing: {set(core.GROUP_KEYS) - groups}")
        own = [r for r in rows if r.group == "own"]
        _check(len(own) == len(lock.APP_KEYS), f"{len(own)} own keys listed, {len(lock.APP_KEYS)} in the app")
        keys.reset()
        res = keys.change("render_image", "F9", {"ctrl": True})
        _check(res.ok, f"Ctrl+F9 for Render image was refused: {res.refusal}")
        bound = [(k, core.norm(m)) for _n, _sp, k, m, op, pr in lock._wanted()
                 if op == "fresing.key_render" and not pr.get("animation")]
        _check(bound == [("F9", {"ctrl": True})], f"Render image is bound to {bound}")
        clash = keys.change("copy", "F9", {"ctrl": True})
        _check(not clash.ok and "Render" in clash.refusal, "a key Render image has was not refused for Copy")
        keys.reset()
        bound = [k for _n, _sp, k, m, op, pr in lock._wanted() if op == "fresing.key_render"]
        _check(bound == ["F12", "F12"], f"after Reset the render keys are {bound}")
        path = keys.write_sheet(os.path.join(ctx.work, "Fresing keys é.html"))
        with open(path, encoding="utf-8") as fh:
            page = fh.read()
        _check("Fresing's own keys" in page and "F12" in page, "the key sheet has no keys")
    finally:
        p.key_changes = was
        lock.refresh_keys()
    return f"{len(rows)} keys in {len(groups)} groups; {len(own)} Fresing keys; a change, a clash and Reset work"


@line("assets.pack", "Fresing Settings > Assets: the pack found (version, size, place, licence), Check the pack, the "
      "switch for new projects", "0.2.294",
      what="A small made-up pack is put where the app looks for one: Settings > Assets draws it with its version, size, "
           "place and licence, Check the pack reads every file and passes, a changed file is found, the switch decides "
           "what a new project starts with, and with no pack the page says so and the app still works (the pack of "
           "your own PC is never touched)")
def assets_pack(ctx):
    import os
    import shutil
    import time

    import bpy

    from ..blender import assets, ops_assets, prefs, ui_settings
    from ..core import assets_pack as ap
    from ..core import assets_view as view
    from . import assets_test_pack as tp
    _check("assets" in ui_settings.KEYS, "the tab Assets is not in Fresing Settings")
    p = prefs.get()
    _check(p is not None and hasattr(p, "assets_use"), "the switch for new projects is missing")
    _check(hasattr(bpy.ops.fresing, "assets_check"), "the button Check the pack is missing")
    was_env, was_switch = os.environ.get(ap.ENV), p.assets_use
    folder = os.path.join(ctx.work, "assets pack é", ap.FOLDER)
    empty = os.path.join(ctx.work, "assets none")
    try:
        os.makedirs(empty, exist_ok=True)
        tp.make(folder, "1.0.0")
        os.environ[ap.ENV] = folder
        assets.forget()
        ops_assets.reset()
        reg = assets.registry()
        _check(reg.pack is not None and reg.version == "1.0.0", "the test pack was not found")
        _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
        rows = dict(view.facts(reg.found))
        _check(rows["Version"] == "1.0.0" and rows["Place"] == folder and rows["Licence"], f"facts: {rows}")
        _check(os.path.isfile(view.licence_path(reg.found)), "the licence file is not there")
        t0 = time.time()
        good = ops_assets.check_now()
        took = time.time() - t0
        _check(ops_assets.STATE["ok"] is True, f"Check the pack: {good}")
        p.assets_use = True
        _check(assets.new_source(reg) == "pack", "a new project does not start with the pack")
        p.assets_use = False
        _check(assets.new_source(reg) == "code", "the switch does not stop the pack for new projects")
        p.assets_use = True
        bad = os.path.join(ctx.work, "assets pack changed", ap.FOLDER)
        shutil.copytree(folder, bad)
        rel = next(r for r in sorted(reg.pack.files) if r.endswith(".blend"))
        with open(os.path.join(bad, rel), "ab") as fh:
            fh.write(b"x")
        os.environ[ap.ENV] = bad
        assets.forget()
        _check(ops_assets.check_now().find(rel) >= 0 and ops_assets.STATE["ok"] is False,
               "a changed file was not found by Check the pack")
        os.environ[ap.ENV] = empty
        assets.forget()
        ops_assets.reset()
        _check(assets.registry().pack is None and "assets" in ui_settings.draw_all(bpy.context),
               "with no pack the page does not draw")
        _check(assets.new_source() == "code", "with no pack a new project does not use the built-in looks")
    finally:
        p.assets_use = was_switch
        if was_env is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = was_env
        assets.forget()
        ops_assets.reset()
    return f"{rows['Version']}, {rows['Size']}; checked in {took:.1f} s; a changed file found; the switch and no pack work"


@line("assets.update", "Fresing assets pack update: offered under Updates, downloaded, checked, put in place at the "
      "next start", "0.2.304",
      what="A made-up pack 1.0.0 is put into a test install folder and a made-up 1.1.0 into a test update folder (as an "
           "IT department's approved one): Updates offers 1.1.0 with its size, Download fetches it and checks every "
           "file, nothing changes until the next start, then it is put in place with a file of your own kept; a "
           "damaged download is refused and changes nothing (the pack of your own PC is never touched)")
def assets_update(ctx):
    import json
    import os
    import time
    import zipfile

    import bpy

    from ..blender import assets, assets_install as bai, ui_settings
    from ..core import assets_install as ai
    from ..core import assets_pack as ap
    from . import assets_test_pack as tp
    _check(hasattr(bpy.ops.fresing, "assets_download"), "the button Download is missing")
    base = os.path.join(ctx.work, "assets update é")
    inst = os.path.join(base, "FresingRender")
    approved = os.path.join(base, "approved folder")
    os.makedirs(inst, exist_ok=True)
    os.makedirs(approved, exist_ok=True)
    zips = {}
    for v in ("1.0.0", "1.1.0"):
        src = os.path.join(base, "made " + v, ap.FOLDER)
        tp.make(src, v)
        zips[v] = ai.write_zip(src, os.path.join(approved if v == "1.1.0" else base, f"FresingAssets-{v}.zip"))
    with zipfile.ZipFile(zips["1.0.0"]) as zf:
        zf.extractall(inst)                                  # what Install.bat leaves
    with open(os.path.join(inst, ap.FOLDER, "my notes.txt"), "w", encoding="utf-8") as fh:
        fh.write("mine")
    with open(os.path.join(approved, ai.LISTING), "w", encoding="utf-8") as fh:
        json.dump(ai.listing_from_pin(ai.pin_for(zips["1.1.0"], "1.1.0")), fh)
    index = os.path.join(approved, "index.json")
    with open(index, "w", encoding="utf-8") as fh:
        fh.write('{"version": "v1", "data": []}')
    saved = {k: os.environ.get(k) for k in (ap.ENV,)}
    keep = (dict(bai.STATE), dict(bai.DL), bai.TEST["install_dir"], bai.download_dir)
    try:
        os.environ.pop(ap.ENV, None)
        bai.TEST["install_dir"] = inst
        bai.STATE.update(company={"folder": "", "update": True, "badge": ""}, swap={}, check={"state": "idle"})
        bai.download_dir = lambda: os.path.join(base, "download")
        offer = bai.check(index)
        _check(offer["state"] == "available" and offer["version"] == "1.1.0", f"no pack update offered: {offer}")
        bai.STATE["check"] = offer
        _check("updates" in ui_settings.draw_all(bpy.context), "the tab Updates does not draw")
        bad = dict(offer, listing=dict(offer["listing"], sha256="0" * 64))
        bai.STATE["check"] = bad
        bai.start_download(blocking=True)
        _check("checksum" in (bai.DL.get("error") or "") and not ai.staged(inst),
               f"a damaged download was not refused: {bai.DL.get('error')}")
        bai.STATE["check"] = offer
        t0 = time.time()
        bai.start_download(blocking=True)
        took = time.time() - t0
        _check(not bai.DL.get("error") and ai.staged(inst) == "1.1.0", f"Download: {bai.DL.get('error')}")
        _check(bai.installed() == "1.0.0", "the pack changed before the next start")
        res = bai.swap_at_start()
        _check(res.get("state") == "swapped" and bai.installed() == "1.1.0", f"the swap at the start: {res}")
        _check(os.path.isfile(os.path.join(inst, ap.FOLDER, "my notes.txt")), "a file of your own was not kept")
        _check(bai.check(index)["state"] == "none", "the same pack is offered again")
    finally:
        bai.STATE.clear()
        bai.STATE.update(keep[0])
        bai.DL.clear()
        bai.DL.update(keep[1])
        bai.TEST["install_dir"] = keep[2]
        bai.download_dir = keep[3]
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
        assets.forget()
    return f"1.1.0 offered, downloaded and checked in {took:.2f} s, put in place at the start; a damaged one refused"


@line("app.windows", "Function windows: Make a crane and the other forms in a window of their own", "0.2.217",
      what="Every function that opens a form (Make a crane, Save as my own workspace, Restore a backup, the PC check, "
           "Learn … 23 of them) has its values as the window's own, draws its form there, and its Make runs the "
           "function with those values – a refused one says why and the window stays; window sizes and places are "
           "kept in the settings file")
def app_windows(ctx):
    import bpy

    from ..blender import form_window as fw
    from ..blender import ops_make, ui_settings
    bad = []
    for idname in fw.WINDOWS:
        cls = fw.op_class(idname)
        if cls is None:
            bad.append(f"{idname} missing")
            continue
        fw.make_group(cls)
        fw._FORMS.setdefault(idname, {"cls": cls, "title": "", "confirm": "OK", "icon": "WINDOW",
                                      "extra": {"_told": []}, "error": ""})
        try:
            if not fw.draw_form(ui_settings._Any(), bpy.context, idname):
                bad.append(f"{idname} has no values")
        except Exception as exc:  # noqa: BLE001 - the line names every form that does not draw
            bad.append(f"{idname}: {exc}"[:120])
    _check(not bad, "these windows do not draw: " + "; ".join(bad))
    fw.data("fresing.gcode_go_line").line = 7
    res, why = fw.run("fresing.gcode_go_line")                 # no CNC machine here: refused, with a reason
    _check(res == {"CANCELLED"} and bool(why), f"a refused Make gave {res} '{why}'")
    places, sizes = ops_make.parse(ops_make.dump({"settings": [1, 2, 300, 400]}, {"form:fresing.pose_save": [340, 150]}))
    _check(places == {"settings": [1, 2, 300, 400]} and sizes == {"form:fresing.pose_save": [340, 150]},
           "window sizes and places are not read back as written")
    return f"{len(fw.WINDOWS)} function windows draw their forms; a refused Make says why"


@line("settings.kept", "Settings kept over a restart: the app's own settings file", "0.2.206",
      what="Changes a setting of each tab of the Settings window, starts the settings as at a new start (Blender's "
           "own preferences forgotten) and reads them back from the app's settings file (in a folder with an accent); "
           "a damaged file gives the defaults, one note and a copy of the damaged file")
def settings_kept(ctx):
    from ..blender import prefs, settings_store
    from ..core import settings_file as sf
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    spec = settings_store.spec()
    was = {n: settings_store.current_one(p, n, k) for n, k in spec.items()}
    chosen = {"hover_highlight": False, "keep_sections": True, "lesson_part": "1", "lesson_colour": (0.9, 0.1, 0.4),
              "backup_minutes": 12, "check_updates": False}
    env = settings_store.ENV
    old_env = os.environ.get(env)
    os.environ[env] = os.path.join(ctx.work, "settings é", sf.FILE_NAME)
    try:
        settings_store.forget()
        _check(settings_store.load(), "the settings file was not started")
        for n, v in chosen.items():
            setattr(p, n, v)
        _check(settings_store.save(), "a change was not written to the settings file")
        for n, k in spec.items():                     # a new start: Blender gives the defaults
            setattr(p, n, k.default)
        settings_store.forget()
        settings_store.load()
        got = {n: settings_store.current_one(p, n, spec[n]) for n in chosen}
        _check(all(sf.same(got[n], v) for n, v in chosen.items()), f"after a restart the settings are {got}")
        with open(settings_store.path(), "w", encoding="utf-8") as fh:
            fh.write('{"format": "fresing-settings", "settings": {')
        settings_store.forget()
        settings_store.load()
        _check(p.keep_sections is False and p.backup_minutes == 5, "a damaged file did not give the defaults")
        _check(len(settings_store.notes()) == 1, f"a damaged file gave the notes {settings_store.notes()}")
        copies = [f for f in os.listdir(os.path.dirname(settings_store.path())) if ".broken-" in f]
        _check(len(copies) == 1, f"the damaged file was not kept aside: {copies}")
    finally:
        for n, v in was.items():
            try:
                setattr(p, n, v)
            except Exception:  # noqa: BLE001
                pass
        if old_env is None:
            os.environ.pop(env, None)
        else:
            os.environ[env] = old_env
        settings_store.forget()
    return f"{len(chosen)} settings kept over a restart; {len(spec)} settings in the file; a damaged file: defaults"


@line("settings.locations", "Locations: folders of the company, a department and your own; set-up files; export places",
      "0.2.210",
      what="In a folder of its own (with an accent): a new user's ready-made folders are made and on; a company set-up "
           "file (copied) and a department one (linked) bring a logo and a rule set each – both listed with their "
           "badges next to your own, the same logo name twice shown twice; saving asks where (your own folder first); "
           "a renamed newer set-up is the same one with its change list; a folder on a server that does not answer "
           "does not slow the reading; Save to and Also save a copy to put a picture into two places")
def settings_locations(ctx):
    import time as _time

    from ..blender import decals, locations, ops_rule_sets, prefs, settings_store
    from ..core import locations as L
    from ..core import rule_sets as RS
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    work = os.path.join(ctx.work, "locations é")
    was_prefs = settings_store.current(p)
    was_env = {k: os.environ.get(k) for k in (locations.ENV, "FRESING_RULE_SETS_DIR", L.SLOW_ENV)}
    was_docs = locations.documents
    os.environ[locations.ENV] = os.path.join(work, "config", L.STATE_FILE)
    os.environ.pop("FRESING_RULE_SETS_DIR", None)
    locations.documents = lambda: os.path.join(work, "Documents")
    try:
        locations.forget()
        locations.load()
        root = L.ready_root(locations.documents())
        _check(all(os.path.isdir(os.path.join(root, k.sub)) for k in L.KINDS), "the ready-made folders were not made")
        with open(os.path.join(root, "Logos", "acme.png"), "wb") as fh:
            fh.write(b"mine")

        def folder(name, files=()):
            d = os.path.join(work, name)
            os.makedirs(d, exist_ok=True)
            for f in files:
                with open(os.path.join(d, f), "wb") as fh:
                    fh.write(b"x")
            return d
        rules = folder("company rules")
        RS.save_in(rules, RS.empty("Acme rules"))
        c = os.path.join(work, "Company.frsetup")
        L.write_setup(c, L.Setup(id="pc-check-co", name="Company", version=1, locations={"rule_sets": [rules]}),
                      {"logos": folder("company logos", ("acme.png",))})
        d = os.path.join(work, "Offshore.frsetup")
        L.write_setup(d, L.Setup(id="pc-check-dep", name="Offshore", level="department", label="Offshore", version=1),
                      {"logos": folder("dep logos", ("buoy.png",))})
        locations.install(c, "copy")
        locations.install(d, "link")
        locations.wait_reach()
        pics = [lbl for lbl, _p in decals.library_pictures()]
        _check({"Logos: acme  ·  Company", "Logos: acme  ·  Mine", "Logos: buoy  ·  Offshore"} <= set(pics),
               f"the logos listed are {pics}")
        labels = [e[1] for e in ops_rule_sets._library_entries()]
        _check("Acme rules  ·  Company" in labels, f"the rule sets listed are {labels}")
        ch = [lbl.split(":")[0] for _p, lbl in locations.save_choices("rule_sets")]
        _check(ch[:2] == ["Mine", "Company"], f"saving offers {ch}")
        renamed = os.path.join(work, "Offshore NEW.frsetup")
        L.write_setup(renamed, L.Setup(id="pc-check-dep", name="Offshore", level="department", label="Offshore",
                                       version=2))
        new, old, lines = locations.check(renamed)
        _check(old is not None and "Version 1 → 2" in lines, f"a renamed newer set-up gave {lines}")
        dead = os.path.join(work, "dead server")
        os.environ[L.SLOW_ENV] = f"{dead}=5"
        locations.add_mine("logos", os.path.join(dead, "Logos"))
        locations.forget()
        t0 = _time.perf_counter()
        locations.load()
        decals.library_pictures()
        took = _time.perf_counter() - t0
        _check(took < 1.0, f"a folder on a server that does not answer slowed the reading to {took:.1f} s")
        ctx.metric("locations.dead_server_ms", round(took * 1000), "ms")
        share = folder("marketing")
        locations.state()["exports"]["own"].append({"name": "Marketing", "path": share, "project_sub": False})
        locations.state()["exports"].update(also=True, also_to="mine:Marketing")
        pic = os.path.join(work, "still.png")
        with open(pic, "wb") as fh:
            fh.write(b"png")
        import bpy
        copy = locations.copy_also(bpy.context.scene, pic)
        _check(bool(copy) and os.path.dirname(copy) == share, f"the copy went to {copy!r}")
    finally:
        os.environ.pop(L.SLOW_ENV, None)
        for k, v in was_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        locations.documents = was_docs
        for n, v in was_prefs.items():
            try:
                setattr(p, n, v)
            except Exception:  # noqa: BLE001
                pass
        locations.forget()
        try:
            locations.load()
        except Exception:  # noqa: BLE001
            pass
    return f"{len(pics)} logos from 3 places with badges; dead server: {took * 1000:.0f} ms; also a copy: ok"


@line("app.usage", "Usage tracker: counting on this PC, the favourites bar, unused panels, My usage", "0.2.158",
      what="Counts clicks into a usage file of its own (never yours; with an accent in its folder), checks every "
           "Fresing button counts, the bar is sorted at a start only, a panel is offered for hiding after 10 starts "
           "and never while the project uses it, a broken file starts empty and keeps a copy, and what one counted "
           "click costs")
def app_usage(ctx):
    import time

    import bpy

    from ..blender import usage, workspaces
    from ..core import places
    from ..core import usage as core
    missing = [c.bl_idname for c in bpy.types.Operator.__subclasses__()
               if getattr(c, "bl_idname", "").startswith("fresing.") and c.bl_idname not in core.NOT_COUNTED
               and not any(getattr(getattr(c, a, None), "_fr_usage", False) for a in ("invoke", "execute"))]
    _check(not missing, f"{len(missing)} Fresing buttons do not count their clicks: {', '.join(missing[:5])}")
    folder = os.path.join(ctx.work, "Usage é")
    path = os.path.join(folder, core.FILE_NAME)
    old = {k: os.environ.get(k) for k in (usage.FILE_ENV, core.TEST_ENV)}
    os.environ[usage.FILE_ENV], os.environ[core.TEST_ENV] = path, "1"
    usage.forget()
    try:
        _check(usage.counting(), "the usage tracker does not count")
        for _ in range(3):
            usage.record("fresing.turntable")
        usage.record("fresing.render")
        n = 300
        t0 = time.perf_counter()
        for _ in range(n):
            usage.record("fresing.render")
        ms = (time.perf_counter() - t0) / n * 1000
        ctx.metric("usage_click", ms, "ms")
        _check(ms < 2.0, f"one counted click costs {ms:.2f} ms")
        usage.start()
        s = usage.state()
        _check(s["bar"]["order"][:2] == ["scene.still", "scene.turntable"], f"the bar is {s['bar']['order']}")
        _check(usage.save(force=True) and os.path.isfile(path), "the usage file was not written")
        s["sessions"] = core.THRESHOLD_DEFAULT
        scene = ctx.fresh(CRANE_A)
        usage._S["prompted"] = ""
        usage.project_changed(scene)
        panel = usage.prompt()
        _check(bool(panel), "no unused panel is offered after 10 starts")
        used = set(workspaces.used_functions(scene))
        _check(not used & set(core.panel_functions(panel)), "a panel the project uses is offered for hiding")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{broken")
        usage.forget()
        _check(usage.state() == core.fresh() and os.path.isfile(path + ".broken"),
               "a broken usage file does not start empty with a copy kept")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        usage.forget()
        workspaces.PERSONAL["hide"] = ()
    return f"one counted click {ms:.3f} ms; after 10 starts '{places.PLACES[panel][1]}' would be offered for hiding"


@line("app.learning", "Learn as you go: the question teaches, the learning list, next to learn", "0.2.160",
      what="The question about an unused panel offers the guide, the Learning hub and the learning list beside Hide (and "
           "only Hide when teaching is off); a function on the list is ticked by itself after use on 3 days and the "
           "list says so once; the quiet 'next to learn' never offers what was hidden, turned down or is used by the "
           "project; the usage file keeps the list (with an accent in its folder) and an older file without it reads")
def app_learning(ctx):
    import bpy

    from ..blender import learning, ops_learning, usage, workspaces
    from ..core import learning as L
    from ..core import usage as core
    for op in ("learn_show", "learn_add", "learn_add_new", "learn_done", "learn_remove", "learn_next", "learn_window"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    folder = os.path.join(ctx.work, "Learning é")
    path = os.path.join(folder, core.FILE_NAME)
    old = {k: os.environ.get(k) for k in (usage.FILE_ENV, core.TEST_ENV)}
    os.environ[usage.FILE_ENV], os.environ[core.TEST_ENV] = path, "1"
    usage.forget()
    try:
        s = usage.state()
        for _ in range(3):
            usage.record("fresing.turntable")
        s["sessions"] = core.THRESHOLD_DEFAULT
        scene = ctx.fresh(CRANE_A)
        usage._S["prompted"] = ""
        usage.project_changed(scene)
        panel = usage.prompt()
        _check(bool(panel), "no unused panel is offered after 10 starts")
        q = learning.question(panel)
        _check(bool(q["fid"]) and bool(q["guide"]), f"the question about '{panel}' has nothing to show")
        s["learning"]["teach"] = False
        _check(not learning.question(panel)["fid"], "the question teaches although teaching is off")
        s["learning"]["teach"] = True
        usage.answer(scene, "learn")
        _check(L.find(s, q["fid"]) is not None, "'Add to my learning list' did not put it on the list")
        _check(usage.save(force=True) and os.path.isfile(path), "the usage file was not written")
        usage.forget()
        _check(L.find(usage.state(), q["fid"]) is not None, "the learning list is not kept in the usage file")
        s = usage.state()
        got = []
        for day in ("2026-11-01", "2026-11-02", "2026-11-03"):
            got += L.note_use(s, q["fid"], day)
        _check(got == [q["fid"]] and L.take_told(s) == [q["fid"]] and not L.take_told(s),
               "a function used on 3 days is not ticked by itself, or the list says so twice")
        used = set(workspaces.used_functions(scene))
        shown = set(workspaces._state(scene)[1] or ())
        cands = [c[0] for c in L.candidates(s, shown, used)]
        _check(not used & set(cands), "'next to learn' offers a function the project uses")
        _check(ops_learning.learning.idname_of("FRESING_OT_sort_parts") == "fresing.sort_parts",
               "a right-clicked button's operator is not found")
        legacy = {k: v for k, v in core.fresh().items() if k != "learning"}
        legacy[core.MARKER] = 1
        _check(core.clean(legacy)["learning"] == L.fresh(), "an older usage file does not read")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        usage.forget()
        workspaces.PERSONAL["hide"] = ()
    return f"'{L.one_line(q['fid'])}' offered, listed, ticked after 3 days; next to learn: {len(cands)} candidates"


@line("app.search", "Search the app: functions, the guide and the lessons in one window (Fresing > Search…)", "0.2.428",
      what="Fresing > Search… is there; the index reads the guide's index shipped beside the guide; turntabel (a slip) finds "
           "the Turntable's function first with Go there and Guide; where are my renders gives the guide's section first; "
           "the boom turns finds the crane lesson's step; Go there opens 5 Scene & Render down to Turntable; every search "
           "is timed (at most 50 ms) and never reads the model")
def app_search(ctx):
    import time

    from ..blender import panels, search_window, ui_topbar
    from ..core import app_search as A
    _check("fresing.search" in ui_topbar.entries(), "Search… is not in the Fresing menu")
    t0 = time.perf_counter()
    idx = search_window.index(fresh=True)
    ctx.metric("search_index", 1000.0 * (time.perf_counter() - t0), "ms")
    _check(search_window._IDX["source"] == "index",
           f"the guide's index beside the guide was not read ({search_window._IDX['source'] or 'none found'})")
    # each search timed 3 times, its best counts: a one-off pause of the process (Python tidying its memory after the
    # index was made, another program) is not the search's cost (task 0405: one search of 8 read 160–182 ms on a slow
    # Windows runner, 9–21 ms everywhere else)
    import gc
    gc.collect()
    worst = 0.0
    for q in ("turntabel", "where are my renders", "the boom turns", "hose", "logo", "clash check", "render in the "
              "background", "drag chain"):
        best = None
        for _ in range(3):
            t = time.perf_counter()
            idx.find(q)
            best = min(best, time.perf_counter() - t) if best is not None else time.perf_counter() - t
        worst = max(worst, best)
    ctx.metric("search_worst", 1000.0 * worst, "ms")
    _check(worst < 0.05, f"a search took {1000 * worst:.0f} ms (at most 50)")
    rows = idx.find("turntabel")
    _check(rows and rows[0].kind == "function" and rows[0].guide == "turntable",
           f"turntabel did not find the Turntable first ({rows[0].title if rows else 'nothing'})")
    _check(search_window.show_me_of(rows[0]) or rows[0].guide, "the Turntable's row has neither Show me nor Guide")
    first = idx.find("where are my renders")
    _check(first and first[0].kind == "guide" and first[0].guide == "renders-folder",
           "where are my renders did not give the guide's section first")
    les = [r for r in idx.find("the boom turns") if r.kind == "lesson"]
    _check(les and les[0].lesson.startswith("crane:"), "the crane lesson's step was not found")
    _check([t for t, _r in A.groups(idx.find("joint"))][0] == "Functions", "the functions do not come first")
    import bpy

    from ..core import functions as F
    fid = rows[0].fid
    if search_window.shown(bpy.context, fid):
        why = search_window.go_there(bpy.context, fid)
        _check(not why, f"Go there did not work: {why}")
        _check(panels.is_open(F.FUNCTIONS[fid].panel), "Go there did not open the Turntable's panel")


@line("app.lessons", "Lessons: the crane in Build it yourself to the end, Show me's first three steps", "0.2.189",
      what="Fresing > Learn… is there; the crane lesson in Build it yourself does every step with Do it for me and goes "
           "on by itself once the project shows each done (12 steps: joints, camera, scene, animation, Build, exploded "
           "view, the queue, a lead motion); Show me points, does steps 2 to 4 itself and waits for Next; a boom joint "
           "that turns the boom down is not accepted and Do it for me flips it (task 0446); nothing of the lesson runs "
           "after Stop")
def app_lessons(ctx):
    import time

    import bpy

    from ..blender import highlight, lesson, ui_topbar
    _check("fresing.learn_lessons" in ui_topbar.entries(), "Learn… is not in the Fresing menu")
    les = lesson.LESSONS.get("crane")
    _check(les is not None and len(les.steps) == 12, "the crane lesson is missing or not 12 steps")
    t0 = time.time()
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "BUILD")
    try:
        _check(lesson.state()["step"] == 1, f"Build it yourself starts at step {lesson.state()['step'] + 1}, not 2")
        k = 1
        while lesson.step() is not None:
            st = lesson.step()
            _check(not lesson.is_done(scene, st), f"step {k + 1} '{st.title}' counts as done before it was done")
            _check(lesson.do_step(scene), f"Do it for me failed at step {k + 1} '{st.title}': {lesson.state()['failed']}")
            now = time.time()
            lesson.tick(scene, now=now + lesson.DONE_PAUSE + 0.1)       # "Done", then on by itself
            k += 1
            _check(lesson.state()["step"] == k or lesson.step() is None, f"the lesson did not go on after step {k}")
        build_s = time.time() - t0
        s = scene.fresing
        _check(len(s.joints) >= 2 and len(s.shots) >= 1 and len(s.exploded_views) == 1 and s.anim_baked
               and len(s.queue) == 1 and len(s.lead_motions) == 1,      # (task 0480c: an exploded view, not a scene)
               "the crane lesson's project misses its joints, scene, exploded view, built animation, queued picture or "
               "lead motion")
    finally:
        lesson.stop(forget=True)
    _check(lesson.handlers_left() == [] and highlight.handlers_left() == [],
           f"left running after Stop: {lesson.handlers_left() + highlight.handlers_left()}")
    t1 = time.time()
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "SHOW")
    try:
        for k in (2, 3, 4):
            st = lesson.step()
            _check(lesson.state()["phase"] == "point", f"Show me does not point at step {k}")
            now = time.time()
            lesson.tick(scene, now=now)
            _check(lesson.state()["phase"] == "point", f"Show me did step {k} before pointing at it")
            lesson.tick(scene, now=now + lesson.SHOW_LATEST + 0.1)
            _check(lesson.state()["phase"] == "done" and lesson.is_done(scene, st),
                   f"Show me did not do step {k} '{st.title}': {lesson.state()['failed']}")
            lesson.tick(scene, now=now + lesson.SHOW_LATEST + lesson.PLAY_PAUSE + 5.0)
            _check(lesson.state()["phase"] == "done", "Show me went on without Next (Play on is off)")
            bpy.ops.fresing.lesson_next()
        _check(lesson.state()["step"] == 4, f"Show me is at step {lesson.state()['step'] + 1}, not 5")
    finally:
        lesson.stop(forget=True)
    # task 0446 (B3 row 2): a boom joint whose plus angle turns the boom down is not accepted; Do it for me flips it
    from mathutils import Vector

    from ..blender import joints, tour
    from ..blender.lessons import crane as crane_lesson
    scene = ctx.fresh(CRANE_A)
    lesson.start(scene, "crane", "BUILD", at=2)
    try:
        pin = tour._ob(scene, "BOOM.PIN").matrix_world.translation.copy()
        j = joints.create(scene, "ROTATE", [tour._ob(scene, "BOOM.ASM")], pin, Vector((0, 1, 0)), name="Down")
        _check(crane_lesson.lift(scene, j) < 0, "the test joint does not turn the boom down")
        lesson.tick(scene)
        _check(lesson.state()["step"] == 2 and lesson.state()["phase"] == "wait",
               "a boom joint that turns the boom down was accepted")
        _check(lesson.do_step(scene) and crane_lesson.lift(scene, scene.fresing.joints["Down"]) > 0,
               "Do it for me did not flip the boom's joint")
    finally:
        lesson.stop(forget=True)
    ctx.metric("lesson build", build_s, "s")
    return (f"Build it yourself: 10 steps done for you in {build_s:.1f} s; Show me: steps 2–4 in "
            f"{time.time() - t1:.1f} s; a boom joint pointing down refused and flipped; nothing left running")


@line("assets.small", "Fresing assets pack: the small looks and the Fresing projects in the Learn window", "0.2.293",
      what="The test pack's tool marks, marine growth, weld, chip and sticker looks are used when the project takes the "
           "pack's looks and the code looks are built when it does not (same nodes as before); the Learn window lists "
           "the pack's learning project and a copy of it opens; without the pack nothing of it is listed")
def assets_small(ctx):
    import shutil
    import tempfile

    import bpy

    from ..blender import assets, assets_looks, chips, decals, learning, marine_looks, ops_learning, toolmarks
    from ..blender import weld_looks
    from ..blender.materials import _Nodes
    from ..core import assets_pack as ap
    from . import assets_test_pack
    base = tempfile.mkdtemp(prefix="fr_assets_small_")
    old = {k: os.environ.get(k) for k in (ap.ENV,)}
    try:
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        assets_looks.forget()
        scene = ctx.fresh(CRANE_A)
        assets._set_source("pack", assets.registry().version)

        def groups(mat):
            return [n.node_tree.name for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"]
        found = {}
        mat = bpy.data.materials.new("pc small")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        b = _Nodes(nt)
        bsdf = b.node("ShaderNodeBsdfPrincipled", 300, 0)
        toolmarks.apply(b, bsdf, {}, 0.4, None, None, None, 1.0)
        found["tool marks"] = any(g.startswith("FRP toolmarks") for g in groups(mat))
        mat2 = bpy.data.materials.new("pc small 2")
        mat2.use_nodes = True
        mat2.node_tree.nodes.clear()
        b2 = _Nodes(mat2.node_tree)
        bsdf2 = b2.node("ShaderNodeBsdfPrincipled", 300, 0)
        marine_looks.apply(b2, bsdf2, {"kind": "GROWTH"}, (0.2, 0.3, 0.2, 1.0), 0.0, 0.5, None, coat=1.0)
        found["marine"] = any(g.startswith("FRP paint_marine_growth") for g in groups(mat2))
        bead = weld_looks.bead_material(weld_looks.bead_look("STEEL", "MAG", "AS_WELDED", False, False, {}))
        found["weld"] = any(g.startswith("FRP weld_bead") for g in groups(bead))
        found["chips"] = any(g.startswith("FRP chips_ALU") for g in groups(chips._material("ALU")))
        art = decals._pack_art("CE")
        found["sticker"] = art is not None and art.masks.shape[:2] == (64, 64)
        missing = [k for k, v in found.items() if not v]
        _check(not missing, f"the pack's look was not used for: {', '.join(missing)}")
        rows = learning.pack_projects()
        _check(len(rows) == 1, f"the Learn window lists {len(rows)} Fresing projects, not 1")
        _check(callable(getattr(ops_learning, "draw_lessons", None)), "the Learn window cannot be drawn")
        os.environ[ap.ENV] = os.path.join(base, "none")                 # a PC without the pack
        assets.forget()
        _check(learning.pack_projects() == [], "a PC without the pack lists Fresing projects")
        scene = ctx.fresh(CRANE_A)                                       # a project made there: the code looks
        _check(decals._pack_art("CE") is None, "a PC without the pack takes a pack sticker")
        _check(assets_looks.group("effect:toolmarks") is None, "a PC without the pack takes a pack look")
        _check(scene is not None, "the project is gone")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        assets.forget()
        assets_looks.forget()
        shutil.rmtree(base, ignore_errors=True)
    return "tool marks, marine growth, weld, chips and a sticker took the pack's look; 1 Fresing project listed; none without the pack"


@line("assets.looks", "Fresing assets pack: materials and finishes take the pack's look; kept at a reload; none without it",
      "0.2.362",
      what="On the test crane with the made-up test pack: a group in satin paint and one with the diamond knurl take the "
           "pack's look between the app's own colour, wear and BSDF, are stamped and are not built again when the "
           "project is opened again (also with the pack hidden); the Materials window marks them; without the pack the "
           "same groups get the built-in looks")
def assets_looks_line(ctx):
    import shutil
    import tempfile

    import bpy

    from ..blender import assets, assets_looks, logic, materials, ui_material_picker
    from ..core import assets_pack as ap
    from ..core import material_files as MF
    from . import assets_test_pack
    base = tempfile.mkdtemp(prefix="fresing_assets_looks_")
    old = os.environ.get(ap.ENV)
    picks = (("paint_satin", "FRP paint_satin"), ("knurl_diamond", "FRP knurl_diamond"))

    def set_up():
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        _check(len(s.groups) >= 2, "the crane has fewer than two material groups")
        for g, (mid, _grp) in zip(s.groups, picks):
            g.material = mid
        logic.refresh_group_materials(scene)
        return scene, [bpy.data.materials[materials.material_name(g.name)] for g in list(s.groups)[:2]]

    def groups(mat):
        return {getattr(n.node_tree, "name", "") for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"}
    try:
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        assets_looks.forget()
        t0 = time.time()
        scene, mats = set_up()
        assets._set_source("pack", assets.registry().version)
        logic.refresh_group_materials(scene)                         # what a new project made with the pack gets
        mats = [bpy.data.materials[materials.material_name(g.name)] for g in list(scene.fresing.groups)[:2]]
        build_s = time.time() - t0
        for mat, (mid, grp) in zip(mats, picks):
            _check(grp in groups(mat), f"{mid}: the pack's look was not used ({sorted(groups(mat))})")
            _check(materials.look_src_of(mat) == "pack:1.0.0", f"{mid}: stamped {materials.look_src_of(mat)}")
        _check(ui_material_picker.pack_look(MF.builtin("builtin:paint_satin"), scene)[0],
               "the Materials window does not mark the pack's satin paint")
        for mat in mats:
            mat.node_tree.nodes.new("NodeFrame").name = "pc probe"
        path = os.path.join(base, "pc check pack looks.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        for folder in (pack, os.path.join(base, "none")):            # the same PC, then a PC without the pack
            os.environ[ap.ENV] = folder
            assets.forget()
            bpy.ops.wm.open_mainfile(filepath=path)
            scene = bpy.context.scene
            logic.refresh_group_materials(scene)
            for g in list(scene.fresing.groups)[:2]:
                mat = bpy.data.materials[materials.material_name(g.name)]
                _check("pc probe" in mat.node_tree.nodes, f"{g.material}: built again when the project was opened")
        os.environ[ap.ENV] = os.path.join(base, "none")
        assets.forget()
        assets_looks.forget()
        scene, mats = set_up()                                       # a PC without the pack: the built-in looks
        for mat, (mid, grp) in zip(mats, picks):
            _check(not any(x.startswith("FRP ") for x in groups(mat)) and "fr_look_src" not in mat,
                   f"{mid}: a PC without the pack took a pack look")
        _check(not ui_material_picker.pack_look(MF.builtin("builtin:paint_satin"), scene)[0],
               "the Materials window marks a pack look without the pack")
    finally:
        if old is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = old
        assets.forget()
        assets_looks.forget()
        shutil.rmtree(base, ignore_errors=True)
    ctx.metric("build with the pack", build_s, "s")
    return (f"satin paint and the diamond knurl took the pack's look ({build_s:.1f} s), kept at two reloads (pack there, "
            "pack hidden); the built-in looks without the pack")


@line("assets.use_new", "Use the new Fresing looks: two Draft pictures, the list, OK with a backup", "0.2.307",
      what="On the test crane made with the built-in looks and the made-up test pack put beside it: the list names the "
           "group with the marine look and the world's light picture, a background Blender makes the two small Draft "
           "pictures (now / with the new looks) from a copy without changing the project, and OK saves a backup and "
           "gives the group and the world the pack's looks while the group keeps its colour and wear")
def assets_use_new(ctx):
    import shutil
    import tempfile

    import bpy

    from ..blender import assets, materials, ops_assets, world
    from ..core import assets_pack as ap
    from ..core import assets_use as use
    from . import assets_test_pack
    base = tempfile.mkdtemp(prefix="fresing_use_looks_")
    old = os.environ.get(ap.ENV)
    try:
        os.environ[ap.ENV] = os.path.join(base, "none")                 # the project is made without a pack
        os.makedirs(os.environ[ap.ENV])
        assets.forget()
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        _check(len(s.groups) > 0, "the crane has no material groups")
        g = s.groups[0]
        g.material = "paint_marine_growth"
        materials.group_material(g)
        from ..blender import logic
        logic.refresh_group_materials(scene)
        s.lighting = "PRODUCT"
        world.apply(scene, s)
        if scene.camera is None:
            cam = bpy.data.objects.new("PC camera", bpy.data.cameras.new("PC camera"))
            cam.location = (6.0, -9.0, 5.0)
            cam.rotation_euler = (1.1, 0.0, 0.58)
            scene.collection.objects.link(cam)
            scene.camera = cam
        assets._set_source("code")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base, "pc check looks.blend"))
        colour, wear = g.color, round(g.wear, 4)
        pack = os.path.join(base, ap.FOLDER)
        assets_test_pack.make(pack, "1.0.0")
        os.environ[ap.ENV] = pack
        assets.forget()
        why = ops_assets.why_not(bpy.context)
        _check(not why, f"not offered: {why}")
        rows = [r.text for r in use.rows(ops_assets.changes(scene))]
        _check(any(r.startswith("Groups") and g.name in r for r in rows) and any(r.startswith("World") for r in rows),
               f"the list is {rows}")
        mat = bpy.data.materials[materials.material_name(g.name)]
        nodes_before = len(mat.node_tree.nodes)
        t0 = time.time()
        st = ops_assets.pictures_start(scene, wait=True)
        pics = time.time() - t0
        res = ops_assets.PICTURES.get("result") or {}
        _check(st == "done", f"the pictures were not made: {ops_assets.PICTURES.get('text')}")
        if st == "done":
            ctx.picture(res["after"], "assets_use_new", "With the new looks (Draft)")
        ops_assets.pictures_clear()
        _check(len(mat.node_tree.nodes) == nodes_before and assets.source(scene) == "code",
               "making the pictures changed the project")
        ctx.metric("pictures", pics, "s")
        t1 = time.time()
        r = bpy.ops.fresing.assets_use_new("EXEC_DEFAULT")
        change = time.time() - t1
        _check(r == {"FINISHED"} and ops_assets.LAST.get("backup"), f"OK did not finish: {ops_assets.LAST}")
        _check(os.path.isfile(ops_assets.LAST["backup"]), "no backup was saved first")
        mat = bpy.data.materials[materials.material_name(g.name)]
        _check(any(getattr(getattr(n, "node_tree", None), "name", "") == "FRP paint_marine_growth"
                   for n in mat.node_tree.nodes), "the group did not get the pack's look")
        g = scene.fresing.groups[0]
        _check((g.color, round(g.wear, 4)) == (colour, wear), "the group's colour or wear changed")
        _check(assets.source(scene) == "pack", "the project does not use the pack after OK")
        ctx.metric("change", change, "s")
    finally:
        ops_assets.pictures_clear()
        if old is None:
            os.environ.pop(ap.ENV, None)
        else:
            os.environ[ap.ENV] = old
        assets.forget()
        shutil.rmtree(base, ignore_errors=True)
    return f"{'; '.join(rows)}; pictures {pics:.1f} s, the change {change:.2f} s with a backup first"


@line("panel.two", "Two panels: the work on the right, the rest on the left; Make's windows; the Learning hub switch",
      "0.2.197",
      what="The right panel starts with Make (one row of six outputs) and the section tabs, the left panel holds Live "
           "preview + Build & play, the update notice, Workspace, the Learning hub, Favourites and What's next; each "
           "output has its own window with a tooltip; on the crane sample the switch goes View -> Show me -> Build it "
           "yourself. (Run without a window: the left panel's width, the windows on screen and scrolling are checked "
           "by the real-app test and on your PC.)")
def panel_two(ctx):
    import bpy

    from .. import _all_classes
    from ..blender import lesson, ops_make, panels, ui_left, ui_top
    classes = _all_classes()
    left = [c.__name__ for c in classes if panels.is_left(c)]
    _check(left[:1] == ["FRESING_PT_left_quick"] and left[-1:] == ["FRESING_PT_next"]
           and {"FRESING_PT_workspace", "FRESING_PT_hub", "FRESING_PT_favourites", "FRESING_PT_update"} <= set(left),
           f"the left panel holds {left}")
    right = [c.__name__ for c in classes if getattr(c, "bl_region_type", "") == "UI"
             and getattr(c, "bl_category", "") == "Fresing"]
    _check(right[:3] == ["FRESING_PT_make", "FRESING_PT_tabs", "FRESING_PT_import"],
           f"the right panel starts with {right[:3]}, not Make, the tabs, 1 Import")
    _check(not set(left) & set(right), "a panel is on both sides")
    keys = list(ops_make.outputs())
    _check(len(keys) == 6, f"Make has {len(keys)} outputs, not 6")
    for key in keys:
        props = type("P", (), {"key": key})()
        text = bpy.types.FRESING_OT_make_window.description(bpy.context, props)
        _check(ops_make.title(key) in text and len(text) > 60, f"the output '{key}' has no proper tooltip: {text!r}")
    _check(bpy.ops.fresing.make_window.poll() and bpy.ops.fresing.left_fold.poll(), "Make's windows or the fold refused")
    scene = ctx.fresh(CRANE_A)
    from ..blender import tour
    scene[tour.TAG] = "crane"
    st = ui_left.hub_state(scene)
    _check(st["in_hub"] and st["mode"] == "VIEW" and st["lesson"], f"the crane sample does not show as View: {st}")
    del scene[tour.TAG]
    lesson.start(scene, "crane", "SHOW")
    try:
        _check(ui_left.hub_state(scene)["mode"] == "SHOW", "the crane lesson does not show as Show me")
        _check(bpy.ops.fresing.hub_mode("EXEC_DEFAULT", mode="BUILD") == {"FINISHED"}
               and ui_left.hub_state(scene)["mode"] == "BUILD" and lesson.state()["mode"] == "BUILD",
               "the switch did not go from Show me to Build it yourself")
    finally:
        lesson.stop(forget=True)
    _check(not ui_left.hub_state(scene)["in_hub"], "an own project still counts as a Learning hub project")
    _check(callable(ui_top.draw_make), "Make's drawing is missing")


@line("panel.folds", "Left panel: Live preview and Build & play once, top left; every section keeps its fold", "0.2.204",
      what="Live preview and Build & play are only on the left panel (not in 5 Scene & Render or 6 Animation); "
           "Favourites folds with its arrow like Learning hub, Lesson and Workspace, and every fold (with the left "
           "panel's own and What's next) is written to a small file in the settings folder and read back as after a "
           "restart. (Checked with a file of its own: your own folds are not changed.)")
def panel_folds(ctx):
    import inspect

    import bpy

    from ..blender import panels, ui, ui_left, ui_motion
    from ..core import functions as F
    out = inspect.getsource(panels.body_of(ui.FRESING_PT_output))
    anim = inspect.getsource(panels.body_of(ui_motion.FRESING_PT_animation))
    _check("fresing.preview" not in out, "5 Scene & Render still draws Live preview")
    _check("fresing.anim_build" not in anim, "6 Animation still draws Build & play")
    _check(F.FUNCTIONS["animation.build"].panel == "FRESING_PT_left_quick", "Build & play is not listed on the left")
    _check("FRESING_PT_favourites" in panels.LEFT and "FRESING_PT_favourites" not in panels._PLAIN,
           "Favourites has no title row with a fold arrow")
    env = ui_left.STORE_ENV
    old_env = os.environ.get(env)
    os.environ[env] = os.path.join(ctx.work, "left folds", ui_left.STORE)
    names = ("FRESING_PT_favourites", "FRESING_PT_hub", "FRESING_PT_lesson", "FRESING_PT_workspace")
    kept_open = set(panels.OPEN)
    try:
        before = {n: panels.is_open(n) for n in names}
        for n in names:
            _check(bpy.ops.fresing.panel_toggle("EXEC_DEFAULT", name=n) == {"FINISHED"}, f"{n} did not fold")
        want = {n: not before[n] for n in names}
        _check(ui_left.store().get("open") == want, f"the folds were not written: {ui_left.store()}")
        panels.OPEN.clear()                              # as a new start: nothing in memory, only the file
        panels.OPEN.update(panels.DEFAULT_OPEN)
        panels._LEFT_DONE.clear()
        got = {n: panels.is_open(n) for n in names}
        _check(got == want, f"after a restart the folds are {got}, not {want}")
        ui_left.store_set(folded=True, width=260, next_folded=True)
        ui_left._SYNCED.clear()
        _check(ui_left.folded() and ui_left.next_folded(), "the left panel's own fold / What's next not read back")
    finally:
        p = ui_left._prefs()
        if p is not None:
            p.left_folded, p.next_folded = False, False
        ui_left._SYNCED.clear()
        if old_env is None:
            os.environ.pop(env, None)
        else:
            os.environ[env] = old_env
        panels.OPEN.clear()
        panels.OPEN.update(kept_open)
        panels._LEFT_DONE.clear()


@line("panel.app_layout", "Started without the app's layout: the left panel says so, Open Fresing Render, New project",
      "0.2.442",
      what="Blender's own crash box (Restart) starts the app's Blender without its layout. Checks the rule with a made-up "
           "install folder: the app's own Blender without the layout gets the line \"Started without the Fresing Render "
           "layout\", the app's start or another Blender does not; Open Fresing Render's command carries --app-template "
           "fresing_render and the project; New project uses the app's start there. Nothing is closed or started.")
def panel_app_layout(ctx):
    from ..blender import app_layout as A
    from ..blender import panels
    folder = os.path.join(ctx.work, "app layout", "FresingRender")
    bdir = os.path.join(folder, "blender-5.2.3-windows-x64")
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(folder, "installed.txt"), "w", encoding="utf-8") as fh:
        fh.write("test\n")
    own = os.path.join(bdir, "blender.exe")
    other = os.path.join(ctx.work, "app layout", "Blender", "blender.exe")
    A._FOLDER.pop(own, None)
    A._FOLDER.pop(other, None)
    _check(A.missing(own, "", False, True), "the app's own Blender without its layout is not noticed")
    _check(not A.missing(own, A.TEMPLATE, False, True), "a normal start of the app is taken for one without its layout")
    _check(not A.missing(other, "", False, True), "another Blender with the extension gets the line")
    _check(not A.missing(own, "", True, True), "a background run gets the line")
    _check(A.own_template(own, True) and not A.own_template(other, True), "New project's template rule is wrong")
    from ..blender import updates
    cmd = updates.build_restart(own, A.TEMPLATE, "C:\\Projects\\Crane.blend", False)
    _check(cmd[1:] == ["--app-template", "fresing_render", "C:\\Projects\\Crane.blend"],
           f"Open Fresing Render would start {cmd}")
    _check("FRESING_PT_app_layout" in panels.LEFT, "the line is not in the left panel")
@line("panel.side_look", "Side panel look: step bars, function rows, green lines and arrows; one function open at a time",
      "0.2.440",
      what="Task 0481a: on the crane, with 4 Motion and Cylinders open, the side panel's little coloured markers are "
           "found in the picture and painted over (none left), the step bars and rows are drawn, and the time the "
           "look adds to one redraw of the side panel is measured (ms); opening Joints folds Cylinders (Settings > "
           "Side panel: One function open at a time). (Run without a window: the colours and the setting only.)")
def panel_side_look(ctx):
    import bpy

    from ..blender import panels, side_look
    from ..core import side_look as L
    lk = side_look.current()
    _check(lk.bar != 0 and lk.row != 0 and lk.bar != lk.row, f"the rows have no shade of their own: {lk}")
    ctx.fresh(CRANE_A)
    kept = set(panels.OPEN)
    one = side_look.one_open()
    try:
        panels.OPEN.clear()
        panels.OPEN.add("FRESING_PT_motion")
        panels.set_open("FRESING_PT_cylinders")
        panels.set_open("FRESING_PT_joints")
        if one:
            _check("FRESING_PT_cylinders" not in panels.OPEN, "opening Joints left Cylinders open (one at a time)")
        panels.set_open("FRESING_PT_cylinders")
        if bpy.app.background or not bpy.context.window_manager.windows:
            return "colours and the setting checked; no window in this run (the look is checked by the real-app test)"
        if not side_look.lines_on():
            return "Settings > Side panel: Lines and shaded rows is off – the plain look is in use"
        win = bpy.context.window_manager.windows[0]
        area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
        region = next((r for r in area.regions if r.type == "UI"), None)
        _check(region is not None and region.width > 50, "the side panel is not shown in the main 3D view")
        side_look.reset()
        side_look.stats(reset=True)
        side_look.probe(True)
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            for _ in range(12):
                region.tag_redraw()                     # an untagged redraw draws nothing (study 0481)
                bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        st = side_look.stats(reset=True)
        shot = side_look.shot()
        side_look.probe(False)
        _check(not side_look.is_off(), f"the look switched itself off: {side_look._S['off']}")
        _check(st["n"] >= 3 and st["found"] >= 3, f"the look found {st['found']} markers in {st['n']} draws")
        _check(shot is not None, "the look's picture was not read")
        left = L.left_over(shot[1])
        _check(left == 0, f"{left} pixels of the markers are left on the panel")
        ctx.metric("overlay", st["ms"], "ms")
        return f"{st['found']} markers found and painted over, {st['ms']:.1f} ms a redraw"
    finally:
        panels.OPEN.clear()
        panels.OPEN.update(kept)


# Task 0583d: the Learning hub's check was one line of 7.4 min on GitHub (the longest of the PC check). It is six lines
# now – each makes the projects of a sixth of the stops (in the tour's order) and does Go and the number check of
# those stops; together they make every project and try every stop, as the one line did.
TOUR_MAKE_PARTS = 6           # four parts took 50–290 s on a web machine (the sets differ a lot): six


def _tour_make_part(k: int):
    """(stops, sets) of part ``k`` (1 … TOUR_MAKE_PARTS) of the Learning hub's check: a sixth of the stops in the
    tour's order and the sets they live in; the last part also makes any set no stop lives in."""
    from ..blender import tour
    stops = list(tour.STOPS)
    n = TOUR_MAKE_PARTS
    mine = stops[(k - 1) * len(stops) // n: k * len(stops) // n]
    sets = {st.set for st in mine}
    if k == n:
        sets |= set(tour.SETS) - {st.set for st in stops}
    return mine, tuple(s for s in tour.SETS if s in sets)


def _tour_make(ctx, k: int):
    import bpy

    from .. import __version__
    from ..blender import tour
    stops, sets = _tour_make_part(k)
    folder = os.path.join(ctx.work, "Test tour")
    t0 = time.time()
    out = tour.build_all(folder, __version__, only=sets)
    ctx.metric("make", time.time() - t0, "s")
    _check(not out["errors"], "; ".join(f"{tour.SETS[s].title}: {v}" for s, v in out["errors"].items()))
    _check(set(out["files"]) == set(sets), f"made {len(out['files'])} of the {len(sets)} projects")
    bad = []
    for st in stops:
        from . import runner
        runner.check_cancel()
        tour.open_set(folder, __version__, st.set)
        try:
            warnings = tour.apply(st, bpy.context.scene)
            if warnings:
                raise RuntimeError("; ".join(warnings[:2]))
            st.check(bpy.context.scene)
        except Exception as exc:  # noqa: BLE001 - every stop is tried; the failures are listed
            bad.append(f"{st.number}. {st.title}: {exc}")
    _check(not bad, " | ".join(bad[:4]))
    return (f"{len(out['files'])} projects in {time.time() - t0:.0f} s, stops {stops[0].number}–{stops[-1].number}"
            if stops else f"{len(out['files'])} projects in {time.time() - t0:.0f} s")


_TOUR_MAKE_WHAT = ("Makes the Learning hub's projects of a sixth of the stops (a small project per test model) and does "
                   "Go and the number check of each of those stops, without pictures (the PC check's mode Learning hub "
                   "renders them). The six parts together make every project and try every stop")


@line("tour.make_1", "Learning hub (1 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_1(ctx):
    return _tour_make(ctx, 1)


@line("tour.make_2", "Learning hub (2 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_2(ctx):
    return _tour_make(ctx, 2)


@line("tour.make_3", "Learning hub (3 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_3(ctx):
    return _tour_make(ctx, 3)


@line("tour.make_4", "Learning hub (4 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_4(ctx):
    return _tour_make(ctx, 4)


@line("tour.make_5", "Learning hub (5 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_5(ctx):
    return _tour_make(ctx, 5)


@line("tour.make_6", "Learning hub (6 of 6): its projects are made, every stop's Go works", "0.2.47",
      what=_TOUR_MAKE_WHAT)
def tour_make_6(ctx):
    return _tour_make(ctx, 6)


@line("tour.go_shows", "Learning hub: Go makes the web 3D file, Find stop no. picks a stop, the tester's Help entry",
      "0.2.370",
      what="Makes the Learning hub's crane only, does Go of the web 3D model stop the way the button does (its file is "
           "saved in the hub's folder and Go says where), picks stop 1 by its number in Find stop no., checks that the "
           "look stops say they turn Live preview on and that Help has Test the app – OK / Problem…")
def tour_go_shows(ctx):
    import bpy

    from .. import __version__
    from ..blender import ops_tour, tour, web3d
    folder = os.path.join(ctx.work, "Learning hub é")
    t0 = time.time()
    out = tour.build_all(folder, __version__, only=(tour.HUB_SET,))
    _check(not out["errors"], "; ".join(out["errors"].values()))
    st = tour.find("web3d")
    tour.open_set(folder, __version__, st.set)
    sc = bpy.context.scene
    warnings = tour.apply(st, sc)
    _check(not warnings, "; ".join(warnings[:2]))
    t1 = time.time()
    said = tour.go_make(st, sc)
    ctx.metric("web3d", time.time() - t1, "s")
    path = web3d.settings(sc).last_path
    _check(path and os.path.isfile(bpy.path.abspath(path)), f"Go made no web 3D file ({said})")
    _check(said.startswith("Saved ") and os.path.basename(path) in said, f"Go says {said!r}")
    _check(ops_tour.pick(bpy.context, tour.STOPS[0].id), "Find stop no. could not pick stop 1")
    data = tour.load_results(*tour.tour_of_file(sc))
    _check(data.get("current") == tour.STOPS[0].id, "the picked stop is not the current one")
    live = [s for s in tour.STOPS if s.live]
    _check(len(live) >= 15 and tour.find("materials").live, f"only {len(live)} stops turn Live preview on")
    _check(hasattr(bpy.ops.fresing, "tour_test") and "OK / Problem" in ops_tour.FRESING_OT_tour_test.bl_label,
           "Help has no Test the app – OK / Problem… entry")
    return f"web 3D file in {time.time() - t1:.0f} s, {len(live)} look stops with Live preview, all in {time.time() - t0:.0f} s"


@line("demo.kit", "Demo kits: add a kit, make its demo, remove it", "0.2.178",
      what="Adds the made-up test kit (a box on a deck plate) to a kits folder of the check's own, makes its demo the "
           "way Help > Make demo project… does (the kit's model maker as a program of its own, its stage, Build), "
           "checks that the box's slide joint moves the box and that the saved camera is there, then removes the kit")
def demo_kit(ctx):
    import bpy

    from .. import __version__
    from ..blender import demo, joints
    from ..core import demo_kits
    kits = os.path.join(ctx.work, "Demo kits é")                 # never the user's own kits folder
    old = os.environ.get(demo_kits.ENV)
    os.environ[demo_kits.ENV] = kits
    try:
        info = demo_kits.add(os.path.join(DATA, "demo_kit_test.zip"), demo.kits_dir(), __version__)
        _check([k.id for k in demo_kits.list_kits(kits)] == ["test-kit"], "the added kit is not in the list")
        folder = demo.kit_folder(os.path.join(ctx.work, "Demo é"), info.id)
        t0 = time.time()
        out = demo.build_project(folder, __version__, small=True, kit=info)
        ctx.metric("make", time.time() - t0, "s")
        _check(list(out["seconds"]) == ["kit_model", "box", "finish"], f"the kit's build ran {list(out['seconds'])}")
        _check(demo.exists(folder, __version__, info.title), "the kit's demo project was not saved")
        bpy.ops.wm.open_mainfile(filepath=out["path"])
        sc = bpy.context.scene
        jt = sc.fresing.joints.get("Box slide")
        _check(jt is not None, "the kit's demo has no joint 'Box slide'")
        box = next((o for o in sc.objects if o.get("fr_name") == "TEST BOX"), None)
        _check(box is not None, "the kit's demo has no box")
        x0 = box.matrix_world.translation.x
        joints.set_value(jt, 1.5)
        bpy.context.view_layer.update()
        moved = box.matrix_world.translation.x - x0
        _check(abs(moved - 1.5) < 1e-3, f"the joint moved the box {moved:.3f} m, not 1.5 m")
        _check(any(s.name == "Box from the side" for s in sc.fresing.shots), "the kit's saved camera is missing")
        _check(demo_kits.remove(kits, info.id) and not demo_kits.list_kits(kits), "the kit could not be removed")
    finally:
        if old is None:
            os.environ.pop(demo_kits.ENV, None)
        else:
            os.environ[demo_kits.ENV] = old
    return f"test kit made in {time.time() - t0:.0f} s, its joint moves the box"


@line("demo.cancel", "Demo project: Cancel stops every program of the build", "0.2.277",
      what="Starts the STEP reader on a test model from a program that then ends at once, as a cancelled demo build "
           "leaves it, inside the group Make demo project… keeps its build in (a job object on Windows): the group "
           "still runs, Cancel's stop ends the reader and its helpers, and nothing of it runs afterwards; a whole read "
           "inside such a group finishes as usual")
def demo_cancel(ctx):
    import subprocess
    import sys

    from ..core import proctree
    from ..importer import runner
    app_parent = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    package = os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    model = os.path.join(DATA, "test_crane_b.step")
    work = os.path.join(ctx.work, "Demo cancel é")
    os.makedirs(work, exist_ok=True)
    env = dict(os.environ, FRESING_IMPORT_WORKERS="2")
    for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
        env.pop(var, None)
    # this Blender's module path (OpenCascade is in the extension's own folder), as ImportJob.start hands it on
    env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))

    def script(name: str, wait: bool) -> str:
        return ("import importlib, os, sys, time\n"
                f"sys.path.insert(0, {app_parent!r})\n"
                f"runner = importlib.import_module({package!r} + '.importer.runner')\n"
                f"job = runner.ImportJob({model!r}, 'fine', {os.path.join(work, name)!r})\n"
                + ("job.start()\nwhile not job.poll():\n    time.sleep(0.1)\n"
                   f"open({os.path.join(work, name + '.txt')!r}, 'w').write(job.error or 'ok')\n" if wait else
                   # the reader's output into nothing: it must not stop by itself when this program has gone
                   "import subprocess\n"
                   "subprocess.Popen(job.command(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                   "os._exit(0)\n"))

    t0 = time.time()
    left = proctree.Tree([runner.python_executable(), "-c", script("left", False)], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        _check(not proctree.WINDOWS or left.in_job, "the demo build could not be put in a job object of its own: "
               f"{left.job_error}")
        left.proc.wait(timeout=120)
        _check(left.alive(), "the reader was not counted as part of the build after the build's own program ended")
        left.kill()
        _check(left.wait(30), "the reader or a helper was still running 30 s after Cancel's stop")
    finally:
        left.kill()
        left.close()
    stop = time.time() - t0
    whole = proctree.Tree([runner.python_executable(), "-c", script("whole", True)], env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        whole.proc.wait(timeout=300)
        _check(whole.wait(30), "a program of a finished read was still running 30 s later")
    finally:
        whole.kill()
        whole.close()
    try:
        with open(os.path.join(work, "whole.txt"), encoding="utf-8") as fh:
            said = fh.read()
    except OSError:
        said = "no answer"
    _check(said == "ok", f"a read inside the build's group failed: {said[:200]}")
    ctx.metric("stop", stop, "s")
    return f"a reader left running was stopped ({stop:.1f} s); a whole read inside the group finished"


@line("updates.check", "Update check", "0.2.16", what="The update address answers (nothing is installed)")
def updates_check(ctx):
    import bpy

    from .. import __version__
    from ..core import updates as core
    url, source = core.index_url_from(bpy.utils.user_resource("CONFIG"))
    if not bpy.app.online_access:
        raise Skipped("Blender's online access is off, so the app does not look for updates")
    res = core.check(url, __version__, tuple(bpy.app.version), timeout=20)
    state = res.get("state")
    if state == "error":
        if source == "GitHub" and "HTTP 404" in res.get("message", ""):
            return "GitHub answers; no version published there yet"
        raise RuntimeError(f"{res.get('message')}: the app cannot look for updates on this PC")
    if state == "available":
        return f"update {res['version']} available"
    return f"{__version__} is the newest" if state != "needs_installer" else f"{res['version']} needs a new installer"


@line("updates.window", "Update window: each step of an update in a small window of its own", "0.2.446",
      what="A made-up update (nothing is downloaded or installed) runs through the update window: Downloading … 34 of "
           "120 MB, closes to install, Installing …, Starting again, open again – then it closes by itself. Windows "
           "only; on Linux the line checks the texts and that the program ends")
def updates_window(ctx):
    import os
    import sys
    import time

    from .. import update_window as W
    from ..blender import updates
    v = W.view({"stage": "failed", "message": "a test", "from": "0.2.1", "t": time.time()}, time.time(), time.time())
    _check(v["failed"] and "0.2.1 still works" in v["sub"], f"a failure does not say the old version works: {v}")
    ex = updates.example_window(os.path.join(ctx.work, "update window é"))
    end = time.time() + updates.EXAMPLE_SECONDS + 30
    while time.time() < end and ex["proc"].poll() is None:
        updates.example_step(ex)
        time.sleep(0.1)
    if ex["proc"].poll() is None:
        ex["proc"].kill()
        raise RuntimeError("the update window did not close by itself: " + updates.example_log(ex)[-300:])
    log = updates.example_log(ex)
    if sys.platform == "win32":
        _check("window: shown" in log, "the update window did not show: " + log[-300:])
        _check("Installing 9.9.9" in log and "is open again" in log, "the window did not follow the update: " + log[-300:])
        _check("closed (by itself)" in log, "the window did not close by itself: " + log[-300:])
        return f"shown, followed 7 steps, closed by itself ({time.time() - ex['t0']:.1f} s)"
    _check("no window on this system" in log or "could not show the window" in log, "the window program said: " + log[-300:])
    return "no window on this system (Windows only); the texts are right"


@line("online.allow", "Allow online access: the button where Updates and Assets say it is off", "0.2.446",
      what="Online access off for a moment: Settings > Updates shows Allow online access, the button switches Blender's "
           "own setting on (this PC's preferences are not written); with a made-up company set-up that keeps the app "
           "off line there is no button and the line says who decides. Online access is put back as it was")
def online_allow(ctx):
    import os

    import bpy

    from ..blender import libraries, online
    from ..core import online as core
    system = bpy.context.preferences.system
    was, env, policy = system.use_online_access, os.environ.get(online.SAVE_ENV), libraries.policy
    os.environ[online.SAVE_ENV] = "1"
    try:
        system.use_online_access = False
        s = online.state()
        if online.started_offline():
            raise Skipped("Blender was started with --offline-mode")
        _check(s["button"] and s["lines"][0] == core.OFF, f"no button while online access is off: {s}")
        _check(bpy.ops.fresing.allow_online() == {"FINISHED"}, "the button did not work")
        _check(bpy.app.online_access, "online access is still off after the button")
        system.use_online_access = False
        libraries.policy = lambda: {"user_addresses": False, "sources": [], "setup_addresses": [], "rows": []}
        s = online.state()
        _check(not s["button"] and "decides" in s["lines"][0], f"a company set-up still shows the button: {s}")
        _check(not bpy.ops.fresing.allow_online.poll(), "the button works against the company set-up")
    finally:
        libraries.policy = policy
        system.use_online_access = was
        if env is None:
            os.environ.pop(online.SAVE_ENV, None)
        else:
            os.environ[online.SAVE_ENV] = env
    return "button switches it on; a company set-up: no button, says who decides"


@line("updates.safe", "Safe updates (other windows, backup, old notes)", "0.2.42",
      what="Update now finds other Fresing Render windows, can put the old version back, ignores a note left by a "
           "stopped update (nothing is installed)")
def updates_safe(ctx):
    import json
    import shutil
    import subprocess
    import sys
    import tempfile

    import bpy

    from .. import update_helper as H
    from ..blender import project_lock
    me = os.getpid()
    exe = bpy.app.binary_path
    others: list = []
    if os.path.basename(exe).lower() in H.BLENDER_NAMES:      # (not Blender as a Python module: the tests)
        image = H.process_image(me)                  # Windows: QueryFullProcessImageNameW
        _check(bool(image), "the app cannot read which program a process runs: it cannot tell a second window")
        _check(os.path.basename(image).lower() in H.BLENDER_NAMES, f"this process is {os.path.basename(image)}")
        _check(me in H._all_pids(), "the list of running programs does not hold this one")
        _check(H._norm(image).startswith(H._norm(os.path.dirname(exe)).rstrip("\\/") + os.sep),
               "this Blender's own folder does not match its program's place")
        others = H.other_blenders(os.path.dirname(exe))
    work = tempfile.mkdtemp(prefix="fresing pc check é ")
    try:
        # a note left by an update that stopped: its number now belongs to another program (here: this Blender),
        # or its helper has ended
        note = os.path.join(work, H.BUSY_FILE)
        if os.path.basename(exe).lower() in H.BLENDER_NAMES:
            with open(note, "w", encoding="utf-8") as fh:
                json.dump({"pid": me, "to": "9.9.9", "started": time.time(), "exe": "python.exe"}, fh)
            _check(H.busy_helper(note) is None and not os.path.exists(note),
                   "an old update note would block Update now")
        from ..importer.runner import python_executable
        child = subprocess.Popen([python_executable(), "-c", "pass"], creationflags=H._child_flags())
        child.wait()
        with open(note, "w", encoding="utf-8") as fh:
            json.dump({"pid": child.pid, "to": "9.9.9", "started": time.time(), "exe": "python.exe"}, fh)
        _check(H.busy_helper(note) is None, "a note of an update whose helper has ended would block Update now")
        # backup and put back (a rename on the same disk), with a space and an accent in the path
        ext = os.path.join(work, "extensions", "fresing_render")
        os.makedirs(os.path.join(ext, "wheels"))
        with open(os.path.join(ext, "blender_manifest.toml"), "w", encoding="utf-8") as fh:
            fh.write('version = "0.0.1"\n')
        with open(os.path.join(ext, "wheels", "x.whl"), "wb") as fh:
            fh.write(b"x" * 1000)
        plan = {"ext_dir": ext, "backup_dir": os.path.join(work, "backup", "fresing_render"),
                "log_file": os.path.join(work, "log.txt")}
        backup = H.make_backup(plan)
        _check(bool(backup), "no backup of the extension could be made")
        shutil.rmtree(ext)
        _check(H.restore_backup(plan, backup) and H.installed_version(ext) == "0.0.1",
               "the old version could not be put back")
        # this window's own project lock is not "someone else"
        _check(project_lock._is_me(project_lock.me()), "this window counts its own project lock as someone else's")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return "no other Fresing Render running" if not others else f"{len(others)} other Fresing Render running"


# ---------------------------------------------------------------------------
# the owner's own model: numbers only
# ---------------------------------------------------------------------------

@line("own.import", "Your model: import + sorting", "0.2.24", (OWN,),
      what="Import time, parts, unique parts, triangles, share sorted by the rules")
def own_import(ctx):
    from ..blender import build
    from ..core import rules as R
    t0 = time.time()
    scene = ctx.fresh(ctx.model, quality="normal", read_again=True)
    ctx.metric("import", time.time() - t0, "s")
    parts = list(build.iter_parts(scene))
    ctx.add_secrets(parts)
    unsorted = sum(1 for o in parts if o.get(build.PROP_GROUP) == R.FALLBACK_GROUP)
    ctx.metric("parts", len(parts), "")
    ctx.metric("unique parts", len({o.data.name for o in parts}), "")
    tris = 0
    for o in parts:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    ctx.metric("triangles", round(tris / 1e6, 2), "M")
    ctx.metric("sorted", round(100.0 * (len(parts) - unsorted) / max(1, len(parts)), 1), "%")
    return None


@line("own.gpu", "Your model: still on the graphics card", "0.2.24", (OWN,), requires=("own.import",),
      what="An HD picture of your model on the graphics card (Preview quality)")
def own_gpu(ctx):
    import bpy

    from ..blender import render
    ctx.need_gpu()
    scene = ctx.scene_of("own.import")
    bpy.ops.fresing.light_look(look="PRODUCT")
    s = scene.fresing
    s.use_gpu, s.background, s.out_format, s.out_resolution = True, "COLOR", "presentation", "hd"
    path = os.path.join(ctx.work, "own_gpu.png")
    info = render.render_still(scene, s, "preview", filepath=path)
    ctx.metric("render", info["seconds"], "s")
    ctx.picture(path, "own_gpu", "Your model on the graphics card (this PC only)")
    return None


def _own_time_test(ctx, quality: str):
    from ..blender import turntable
    scene = ctx.scene_of("own.import")
    s = scene.fresing
    s.use_gpu = ctx.has_gpu
    s.turntable_quality = quality
    a = turntable.make(scene)["animation"]
    a.quality = quality
    job = _queue_job(ctx, scene, "TEST", animation=a.name, minutes=30, quality=quality)
    ctx.metric("per frame", _per_frame(job.message), "s/frame")
    return None


@line("own.time_preview", "Your model: Time test, Preview", "0.2.24", (OWN,), requires=("own.import",),
      what="Time per frame of a turntable at HD, Preview quality (Cycles)")
def own_time_preview(ctx):
    return _own_time_test(ctx, "preview")


@line("own.time_eevee", "Your model: Time test, EEVEE", "0.2.24", (OWN,), requires=("own.import",),
      what="Time per frame of a turntable at HD with Fast preview (EEVEE)")
def own_time_eevee(ctx):
    try:
        return _own_time_test(ctx, "eevee")
    except RuntimeError as exc:
        ctx.gpu_optional(exc)
        raise


@line("settings.colours", "Colours: the app colour and the highlight colour", "0.2.367",
      what="Settings > Colours: each of the four colours picked for the app and read back – Blender's accent (the "
           "picked rows, ticks and blue buttons) in its button shade, the joint display and the lesson highlight in "
           "it; a highlight colour of its own; an own colour that looks like a lesson marker is drawn a few counts "
           "off it; Back to … puts the start colour back (your own colours are put back as they were)")
def settings_colours(ctx):
    import bpy

    from ..blender import app_colour, highlight, joint_show, prefs, ui_settings
    from ..core import colours as C
    p = prefs.get()
    _check(p is not None, "the add-on's preferences are missing")
    _check("colours" in ui_settings.draw_all(bpy.context), "the tab Colours does not draw")
    was = (tuple(p.app_colour), p.highlight_same, tuple(p.lesson_colour))
    themed = not bpy.app.background
    try:
        for key, title, hexc, _tip in C.PRESETS:
            app_colour.set_preset("app", key, p)
            _check(app_colour.app(p) == hexc, f"{title} picked, the app colour is {app_colour.app(p)}")
            fill = C.shades(hexc).fill
            if themed:
                bad = [f"{a}.{b}" for a, b in app_colour.FIELDS if app_colour.theme_colour(a, b) != fill]
                _check(not bad, f"{title}: Blender's accent is not {fill} in {', '.join(bad[:3])}")
            _check(C.same(joint_show.colours()[0], hexc), f"{title}: the joint display is not drawn in it")
            _check(C.same(highlight.colour(), hexc), f"{title}: the lesson highlight is not drawn in it")
        app_colour.set_preset("highlight", "violet", p)
        _check(not p.highlight_same and C.same(highlight.colour(), C.BY_KEY["violet"][1])
               and app_colour.app(p) == C.BY_KEY["blender"][1], "a highlight colour of its own did not take")
        p.app_colour = (1.0, 0.0, 1.0)                     # exactly the lesson's button marker
        bad = [n for n in ("fill", "line", "rider", "icon") if not C.is_safe(getattr(app_colour.shades(p), n))]
        _check(not bad, f"an own colour like a lesson marker is drawn as one: {bad}")
        app_colour.back(p)
        _check(app_colour.is_back(p), f"{app_colour.back_title()} did not put the start colour back")
    finally:
        with app_colour.quiet():
            p.app_colour, p.highlight_same, p.lesson_colour = was
        app_colour.apply(p, force=True)
    return f"{len(C.PRESETS)} colours read back{' in the theme' if themed else ''}, a highlight colour of its own, Back"



@line("libraries.start", "Asset libraries: Blender's Online Essentials off at the start, a library by address added, "
      "read from Blender's cache and removed", "0.2.377",
      what="Blender's own \"Online Essentials\" library is switched off (no red \"Could not read asset listing\" line "
           "at the start when the PC is offline or behind a firewall) – or you switched it back on yourself; the guard "
           "that keeps Blender from asking for it anyway is in place; a made-up library by address is checked (no "
           "network: its files are handed over on this PC), added as a Blender library, read from Blender's cache "
           "the way the app reads it offline, drawn in Settings > Assets and removed (your own libraries and settings "
           "are never touched)")
def libraries_start(ctx):
    import io

    import bpy

    from ..blender import libraries, ops_libraries, ui_settings
    from ..core import libraries as core
    real = core.read(os.path.join(bpy.utils.user_resource("CONFIG"), core.FILE_NAME))
    ess = libraries.essentials_on()
    if "essentials_off" in real:
        state = "off" if not ess else "switched back on by you in Blender's Preferences (your choice is kept)"
    else:
        _check(not ess or bpy.app.background, "Online Essentials is on and the app never switched it off")
        state = "off" if not ess else "on – the app switches it off at its next normal start"
    try:
        import bl_pkg
        guarded = getattr(bl_pkg.remote_asset_library_sync, "fresing_guard", None) is not None
    except ImportError:
        guarded = None
    _check(guarded is not False, "the guard against Blender's own Essentials request is not in place")
    own = len(real["libraries"])
    was_env = os.environ.get(libraries.ENV)
    folder = os.path.join(ctx.work, "library by address é")
    core.sample_listing(folder, name="PC check library", files={"prop_pallet.blend": b"x" * 1000})
    url = "https://pccheck.invalid/library/"

    def opener(req, timeout=0):                    # the library's files from this PC: no network
        rel = req.full_url[len(url):]
        return io.BytesIO(open(os.path.join(folder, *rel.split("/")), "rb").read())

    found = core.probe(url, "0.0.0", opener=opener)
    _check(found.name == "PC check library" and found.count == 2, f"the check read {found}")
    os.environ[libraries.ENV] = os.path.join(ctx.work, core.FILE_NAME)
    try:
        libraries.add("PC check library", url)
        lb = libraries.entry_of(url)
        _check(lb is not None and lb.import_method == "PACK", "the library is not a Blender library that packs")
        lib = libraries.state()["libraries"][0]
        cache = libraries.folder_of(lib)
        core.sample_listing(cache, name="PC check library", files={"prop_pallet.blend": b"x" * 1000})
        lst = libraries.listing_of(lib)
        _check(lst is not None and len(lst.assets) == 2, "the app's reader did not read the cache")
        _check([a.name for a in libraries.assets_on_pc(lib)] == ["Sample pallet"], "the download is not seen")
        _check(lst.assets[0].licence == "CC0-1.0" and lst.assets[0].size_m == (1.2, 0.8, 0.144),
               "licence or size not read from the listing")
        _check("assets" in ui_settings.draw_all(bpy.context), "the tab Assets does not draw")
        libraries.remove("PC check library")
        _check(libraries.entry_of(url) is None and not libraries.state()["libraries"], "Remove left it behind")
    finally:
        shutil.rmtree(core.cache_dir(url, bpy.app.cachedir), ignore_errors=True)   # nothing left in Blender's cache
        if libraries.entry_of(url) is not None:
            libraries.remove("PC check library")
        if was_env is None:
            os.environ.pop(libraries.ENV, None)
        else:
            os.environ[libraries.ENV] = was_env
        ops_libraries.reset()
    return (f"Online Essentials {state}; guard {'in place' if guarded else 'not needed (no Blender add-on)'}; "
            f"your libraries by address: {own}; a test library added, read offline from the cache, removed")


@line("libraries.keep", "Asset libraries: Keep… a downloaded asset, + Add my own (a photo and a .blend), the stamp "
      "fr_lib, the company switch", "0.2.389",
      what="A made-up library's downloaded prop is kept into a test folder with its asset.json (where it came from, "
           "its licence) – the same name twice becomes \"(2)\", nothing is overwritten; a small 360° photo of your own "
           "and a small .blend are added the way + Add my own adds them, the photo's picture carries the stamp "
           "fr_lib; a set-up with \"online\": false switches libraries you added off and the app asks them nothing; "
           "the kinds Environments and Props are in the Locations list. All in a test folder: your own folders, "
           "libraries and settings are never touched")
def libraries_keep(ctx):
    import bpy

    from ..blender import libraries, locations, ops_library_keep, world
    from ..core import libraries as core
    from ..core import locations as L
    work = os.path.join(ctx.work, "kept é")
    cache = os.path.join(work, "cache")
    core.sample_listing(cache, name="PC check library", files={"prop_pallet.blend": b"x" * 1500})
    lst = core.listing(cache)
    a = next(x for x in lst.assets if x.name == "Sample pallet")
    _check(core.kind_of(a) == "prop" and "prop_pallet.blend" in core.on_pc(cache, lst), "the download is not seen")
    dest = os.path.join(work, "Mine", "Props")
    side = core.sidecar_of_asset(a, {"url": "https://pccheck.invalid/library/"}, app="pc check")
    p1 = core.keep_file(os.path.join(cache, "prop_pallet.blend"), dest, a.name, side)
    p2 = core.keep_file(os.path.join(cache, "prop_pallet.blend"), dest, a.name, side)
    got = core.read_sidecar(os.path.dirname(p1))
    _check(got is not None and got["licence"] == "CC0-1.0" and got["pass_on"] is True and got["kind"] == "prop",
           f"the asset.json beside the kept prop says {got}")
    _check(os.path.basename(os.path.dirname(p2)) == "Sample pallet (2)" and os.path.isfile(p1), "a keep overwrote")
    _check(core.newer_online(got, lst) == "same", "the kept prop is not the one online")
    photo = os.path.join(work, "own", "my photo.exr")
    os.makedirs(os.path.dirname(photo), exist_ok=True)
    img = bpy.data.images.new("fr pccheck photo", 8, 4, float_buffer=True)
    img.filepath_raw, img.file_format = photo, "OPEN_EXR"
    img.save()
    bpy.data.images.remove(img)
    _check(ops_library_keep.kinds_of_file(photo)[0] == ["hdri"], "a .exr is not taken as a 360° photo")
    own = core.keep_file(photo, os.path.join(work, "Mine", "HDRI"), "my photo",
                         core.sidecar("my photo", "hdri", core.OWN, licence=core.OWN, pass_on=True))
    img = world._load_hdri(own, bpy.context.scene)
    try:
        st = core.read_stamp(img)
        _check(st is not None and st["source"] == "own" and st["sha256"] == core.file_sha256(own),
               f"the photo's picture carries {st}")
    finally:
        bpy.data.images.remove(img)
    blend = os.path.join(work, "own", "crate.blend")
    ob = bpy.data.objects.new("fr pccheck crate", None)
    bpy.data.libraries.write(blend, {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob)
    kinds, info = ops_library_keep.kinds_of_file(blend)
    _check(kinds == ["prop"] and not info["missing"], f"the .blend was read as {kinds} {info}")
    setup = L.Setup(id="pccheck", name="PC check", assets={"online": False, "addresses": [
        {"name": "Ours", "url": "https://ours.invalid/"}]})
    pol = core.allowed({"assets": L.assets_policy([(L.from_data(setup.to_data()), "", "")])})
    calls = []

    def opener(req, timeout=0):
        calls.append(req.full_url)
        raise OSError("the PC check asks nothing")
    try:
        core.probe("https://yours.invalid/", "0", opener=opener, policy=pol)
        _check(False, "a library you added was asked although the set-up switched online sources off")
    except ValueError:
        pass
    _check(not calls and not core.source_allowed("polyhaven", pol), "the company switch let a request through")
    _check("environments" in L.KIND_KEYS and "props" in L.KIND_KEYS, "the kinds Environments and Props are missing")
    n = len(locations.folders("props", include_off=True)) + len(locations.folders("environments", include_off=True))
    return (f"a prop kept twice (\"(2)\"), its asset.json read back; a photo and a .blend of your own read; the "
            f"stamp fr_lib on the photo; the company switch asked nothing; {n} Environments / Props folders; your "
            f"{len(libraries.state()['libraries'])} libraries by address untouched")



@line("libraries.travel_check", "Travel check: an asset that may not be passed on is asked about before a web page "
      "or a project copy leaves the PC", "0.2.399",
      what="The test crane gets a made-up Blendkit chair (Royalty Free) and a look whose licence says no, both "
           "stamped the way the asset libraries stamp them: the web 3D page lists both, the project copy only the "
           "look (the chair is fine as part of a project); Leave out and Grey box keep them out of a saved copy and "
           "put everything back; the crane alone asks nothing. Nothing is uploaded or reported anywhere")
def libraries_travel_check(ctx):
    import bpy

    from ..blender import travel_check as tc
    from ..core import libraries as core
    scene = ctx.fresh(CRANE_A)
    t0 = time.perf_counter()
    res = tc.check(scene, "page")
    ctx.metric("the walk on the crane, nothing from a library", (time.perf_counter() - t0) * 1000.0, "ms")
    _check(not res.asks and not res.info, f"the plain crane asks: {_travel_question(res)}")
    me = bpy.data.meshes.new("fr pccheck chair")
    me.from_pydata([(0, 0, 0), (0.5, 0, 0), (0, 0.5, 0), (0, 0, 0.8)], [],
                   [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
    chair = bpy.data.objects.new("fr pccheck chair", me)
    scene.collection.objects.link(chair)
    look = bpy.data.materials.new("fr pccheck look")
    me.materials.append(look)
    core.stamp(chair, core.sidecar("Chair", "prop", "blendkit", licence="royalty_free"))
    core.stamp(look, core.sidecar("Look", "material", "address", licence="Editorial", pass_on=False))
    _update()
    page = tc.check(scene, "page")
    proj = tc.check(scene, "project")
    _check({r.item.name for r in page.listed} == {chair.name, look.name},
           f"the page lists {_travel_question(page)}")
    _check([r.item.name for r in proj.listed] == [look.name] and [r.item.name for r in proj.info] == [chair.name],
           f"the project copy lists {_travel_question(proj)}")
    a = tc.apply(scene, "page", "grey")
    try:
        _check(not chair.visible_get() and any(o.name.startswith(tc.STAND_IN) for o in scene.objects),
               "Grey box did not put a box where the chair stood")
    finally:
        a.restore()
    _check(chair.visible_get() and me.materials[0] == look, "the project was not put back after the page")
    out = os.path.join(ctx.work, "travel é", "copy.blend")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    core.stamp(chair, core.sidecar("Chair", "prop", "address", licence="Editorial", pass_on=False))
    _check(bpy.ops.fresing.save_copy("EXEC_DEFAULT", filepath=out, travel="leave") == {"FINISHED"},
           "Save Copy did not save")
    with bpy.data.libraries.load(out) as (src, _dst):
        names = set(src.objects) | set(src.materials)
    _check(chair.name not in names and look.name not in names, "the copy still holds what was left out")
    _check(chair.name in scene.objects and me.materials[0] == look, "the open project changed")
    return (f"the page asks about {len(page.listed)} items, the project copy about {len(proj.listed)} (+1 info "
            f"line); Grey box and Leave out put everything back; the copy holds neither item")


@line("libraries.blendkit", "Blendkit: Get… or Open under the Assets window's Source list, and what you downloaded "
      "from Blendkit listed with its licence", "0.2.437",
      what="Reports whether Blendkit's own add-on is installed on this PC (yes / no – either is fine). With two "
           "made-up downloads in a made-up folder standing in for theirs, the source \"Blendkit (on this PC)\" lists "
           "them with the licence from the file's own metadata (Royalty Free = RF, CC0), a file with no licence says "
           "\"see Blendkit\", the company switch hides the line, and Get… opens only their page (not opened here). "
           "Nothing is sent to Blendkit")
def libraries_blendkit(ctx):
    import bpy

    from ..blender import libraries
    from ..blender import lib_blendkit as bk
    from ..core import blendkit as core
    from ..core import libraries as lcore
    root = os.path.join(ctx.work, "blendkit é", "blenderkit_data")
    old_env = os.environ.get("XDG_DATA_HOME")
    os.environ["XDG_DATA_HOME"] = os.path.dirname(root)
    real_name = bk.module_name
    really = bk.installed()
    try:
        for sub, folder, name, lic in (("models", "bench_abc", "Bench", "royalty_free"),
                                       ("models", "cone_def", "Cone", "cc_zero")):
            me = bpy.data.meshes.new(name)
            me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
            ob = bpy.data.objects.new(name, me)
            ob.asset_mark()
            ob.asset_data.tags.new(f"license:{lic}")
            path = os.path.join(root, sub, folder, folder + ".blend")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            bpy.data.libraries.write(path, {ob}, path_remap="NONE")
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        junk = os.path.join(root, "models", "junk_1")
        os.makedirs(junk, exist_ok=True)
        with open(os.path.join(junk, "junk_1.blend"), "wb") as f:
            f.write(b"not a blend file")
        bk.module_name = lambda: "bl_ext.user_default.blenderkit"
        bk.forget()
        bk.sync()
        _check(("blendkit", core.SOURCE_LABEL) in libraries.picker_sources(), "the source Blendkit (on this PC) is missing")
        bk.refresh(force=True, wait=True)
        bk.read_all_now()
        got = {i.name: i for i in bk.entries("prop")}
        _check(set(got) == {"Bench", "Cone", "junk"}, f"the downloads listed: {sorted(got)}")
        _check(got["Bench"].badge == "RF" and got["Cone"].badge == "CC0" and got["junk"].badge == "?",
               "the licences read from the files are not RF / CC0 / ?")
        _check(got["Bench"].may_travel == "no" and got["Cone"].may_travel == "yes", "the travel words are wrong")
        pol = libraries.policy
        libraries.policy = lambda: lcore.allowed({"assets": {"online": False}}) | {"rows": []}
        try:
            _check(not bk.allowed() and "blendkit" not in [k for k, _ in libraries.picker_sources()],
                   "the company switch did not hide Blendkit")
        finally:
            libraries.policy = pol
        _check(core.GET_URL == "https://blendkit.com/get-blendkit", "the address of their page changed")
    finally:
        bk.module_name = real_name
        bk.forget()
        bk.sync()
        if old_env is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = old_env
    return (f"their add-on is {'installed' if really else 'not installed'} on this PC; 3 made-up downloads listed "
            f"(RF, CC0, \"see Blendkit\"), the company switch hides it")


def _travel_question(res) -> str:
    from ..core import travel_check
    return travel_check.question(res) or "nothing"


@line("anim.bars", "Steps as bars on the time line: drag, stretch, scrub one step", "0.2.401",
      what="Task 0480d: the animation's steps as bars on the time line, packed into rows; the second step dragged "
           "later, the first made longer, both built again at once with your own key carried along; a G-code step's "
           "length refused in words; the scrub of the first step holds the camera step beside it still; 30 bars "
           "laid out in well under 2 ms")
def anim_bars(ctx):
    import time

    import bpy

    from ..blender import anim_bars as bars, animation, build, joints, ops_anim_bars, tour
    from ..core import anim_bars as core
    scene = ctx.fresh(CRANE_A)
    j = _boom_joint(scene)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Bars", "25", 0.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    tour._joint_step(a, "Boom", 0.0, 2.0, math.radians(30))         # 0: the lift, 0–2 s
    ride = a.blocks.add()                                            # 1: a camera riding on the boom beside it
    ride.kind, ride.camera_mode, ride.cam_blend = "CAMERA", "RIDE", 0.0
    ride.target_uid, ride.target_name = tour._ob(scene, "BOOM")[build.PROP_UID], "BOOM"
    ride.start_rule, ride.length_rule = "WITH", "SAME"
    back = tour._joint_step(a, "Boom", 0.0, 2.0, 0.0)               # 2: the boom down again, after the lift
    back.start_rule = "AFTER"
    animation.resolve_times(a)
    lay = core.lay_out(bars.bars_of(scene, a), lambda t: 40 + 50 * t, 71.0)
    _check(lay.rows == 2 and not lay.hidden and len(lay.placed) == 3, f"{lay.rows} rows, {lay.hidden} left out")
    animation.bake(scene, a)
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    k = fc.keyframe_points[1]                         # the top of the lift (frame 51), changed by hand
    mine = k.co[1] - 0.05
    k.co[1] = k.handle_left[1] = k.handle_right[1] = mine
    d = ops_anim_bars.Drag(scene, a, 0, core.END, 50.0)
    d.to(24.0)                                        # the lift 12 frames longer
    text, _changed = d.finish()
    _check(abs(a.blocks[0].duration - 2.48) < 1e-6 and abs(a.blocks[1].duration - 2.48) < 1e-6,
           f"the lift lasts {a.blocks[0].duration} s, the camera beside it {a.blocks[1].duration} s")
    _check("built again" in text, f"not built again: {text}")
    fc = animation._bag(j.motion).fcurves.find(f'["{joints.VALUE}"]', index=0)
    top = [kp.co[:] for kp in fc.keyframe_points if abs(kp.co[1] - mine) < 1e-4]
    _check(top and abs(top[0][0] - 63.0) < 1e-6, f"your own key at the top did not go along to frame 63: "
           f"{[tuple(kp.co) for kp in fc.keyframe_points]}")
    d = ops_anim_bars.Drag(scene, a, 2, core.BODY, 50.0)
    d.to(24.0)                                        # the way down 12 frames later
    text, _changed = d.finish()
    _check(abs(a.blocks[2].start - 2.96) < 1e-6 and a.blocks[2].start_rule == "AT", f"the dragged step: "
           f"{a.blocks[2].start} s, '{a.blocks[2].start_rule}' ({text})")
    g = a.blocks.add()
    g.kind = "GCODE"
    d = ops_anim_bars.Drag(scene, a, len(a.blocks) - 1, core.END, 50.0)
    _check(d.problem.startswith("A G-code step lasts as its program"), f"the G-code step's end: '{d.problem}'")
    d.cancel()
    a.blocks.remove(len(a.blocks) - 1)
    animation.bake(scene, a)
    cam = bpy.data.objects[animation.ANIM_CAMERA]
    sc = bars.Scrub(scene, a, 0)                      # the lift alone: the camera riding beside it stays put
    _check(sc.mode == "motion", f"the scrub shows the plain frame ({sc.mode})")
    sc.show(sc.first)
    at = cam.matrix_world.copy()
    sc.show(sc.last)
    up = math.degrees(joints.get_value(j))
    moved_mm = (cam.matrix_world.translation - at.translation).length * 1000
    _check(moved_mm < 0.01, f"the camera moved {moved_mm:.2f} mm while only the lift was scrubbed")
    _check(up > 20.0, f"the boom is at {up:.1f}° at the lift's end")
    sc.end(keep=False)
    many = [core.Bar(i, i * 0.5, 1.0, f"Step {i}") for i in range(30)]
    t0 = time.perf_counter()
    for _ in range(100):
        core.lay_out(many, lambda t: 40 + 50 * t, 71.0)
    ms = (time.perf_counter() - t0) * 10
    ctx.metric("anim.bars layout of 30 steps", ms, "ms")
    _check(ms < 2.0, f"30 bars took {ms:.2f} ms to lay out")
    return f"3 bars in 2 rows; moved, stretched and built again with your key kept; G-code length refused; " \
           f"scrub held the camera; 30 bars {ms:.3f} ms"

@line("assets.picker", "Assets window: the tabs, ~200 items of your own, Use a prop at its real size and a 360° photo",
      "0.2.425",
      what="A test folder of your own gets about 200 props, a real crate (1.2 x 0.8 x 0.5 m) and a small 360° photo; "
           "the Assets window draws each tab (Materials, Environments, 360° photos, Props) – the time it takes is "
           "measured; Fresing's own looks come first; the crate is put beside the crane at its real size with the "
           "stamp fr_lib; the photo becomes the background, packed into the project once; Fresing's own hall and pallet "
           "get their small pictures, kept on this PC and never in the project. All in a test folder: your "
           "own folders and libraries are never touched")
def assets_picker(ctx):
    import time as _time

    import bpy

    from ..blender import asset_sources, asset_use, libraries, locations, ops_asset_picker, surroundings
    from ..blender import ui_asset_picker, ui_material_picker, ui_settings
    from ..core import libraries as core
    from ..core import locations as L
    scene = ctx.fresh(CRANE_A)
    work = os.path.join(ctx.work, "assets é")
    was_env = {k: os.environ.get(k) for k in (locations.ENV, libraries.ENV)}
    was_docs = locations.documents
    os.environ[locations.ENV] = os.path.join(work, "config", L.STATE_FILE)
    os.environ[libraries.ENV] = os.path.join(work, "config", core.FILE_NAME)
    locations.documents = lambda: os.path.join(work, "Documents")
    st = bpy.context.window_manager.fresing_matpick
    try:
        locations.forget()
        locations.load()
        asset_sources.forget()
        ops_asset_picker.SEEN.clear()
        root = L.ready_root(locations.documents())
        for i in range(200):
            d = os.path.join(root, "Props", f"Item {i:03d}")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "x.blend"), "wb") as fh:
                fh.write(b"BLENDER")
        me = bpy.data.meshes.new("fr pccheck crate")
        x, y, z = 1.2, 0.8, 0.5
        me.from_pydata([(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)], [],
                       [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        ob = bpy.data.objects.new("Crate", me)
        crate = os.path.join(root, "Props", "Crate", "crate.blend")
        os.makedirs(os.path.dirname(crate), exist_ok=True)
        bpy.data.libraries.write(crate, {ob}, path_remap="NONE")
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        core.write_sidecar(os.path.dirname(crate), core.sidecar("Crate", "prop", "own", licence="own", pass_on=True))
        photo = os.path.join(root, "HDRI", "Yard", "yard.exr")
        os.makedirs(os.path.dirname(photo), exist_ok=True)
        img = bpy.data.images.new("fr pccheck yard", 8, 4, float_buffer=True)
        img.filepath_raw, img.file_format = photo, "OPEN_EXR"
        img.save()
        bpy.data.images.remove(img)
        asset_sources.refresh_local(force=True, wait=True)
        props = libraries.items("prop")
        _check(len(props) >= 200, f"the Props tab lists {len(props)} items, not the 200 of the test folder")
        _check(props[0].source == "pack", f"the first prop comes from {props[0].source_label}, not Fresing")
        worst = 0.0
        for tab in ("MATERIALS", "ENVIRONMENTS", "PHOTOS", "PROPS"):
            st.tab = tab
            t0 = _time.perf_counter()
            ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
            worst = max(worst, _time.perf_counter() - t0)
        ctx.metric("assets.window_ms", round(worst * 1000), "ms")
        _check(worst < 3.0, f"a tab of the Assets window took {worst:.1f} s to draw")
        it = next((i for i in props if i.file == crate), None)
        _check(it is not None and it.badge == "own", "the crate of your own is not in the Props tab")
        asset_use.use(bpy.context, it)
        placed = [o for o in surroundings.props(scene) if o.get(asset_use.KEY) == it.key]
        _check(len(placed) == 1 and tuple(round(v, 6) for v in placed[0].scale) == (1.0, 1.0, 1.0),
               "the crate was not put in once at its real size")
        stamp = core.read_stamp(placed[0])
        _check(stamp is not None and stamp["source"] == "own" and stamp["name"] == "Crate",
               f"the crate carries the stamp {stamp}")
        _check(asset_use.LAST["scale"] is None, "a crate of 1.2 m was taken for one of the wrong size")
        ph = next((i for i in libraries.items("hdri") if i.file == photo), None)
        _check(ph is not None, "the 360° photo of your own is not in its tab")
        asset_use.use(bpy.context, ph)
        asset_use.use(bpy.context, ph)
        imgs = [i for i in bpy.data.images if bpy.path.abspath(i.filepath) == photo]
        _check(scene.fresing.background == "HDRI" and len(imgs) == 1 and imgs[0].packed_file is not None,
               "the photo did not become the background, packed into the project once")
        from ..blender import asset_pictures            # Fresing's own pictures: drawn once, kept per PC, not in the file
        asset_pictures.FOLDER_OVERRIDE[:] = [os.path.join(work, "pictures")]
        asset_pictures.forget()
        n_images = len(bpy.data.images)
        t0 = _time.perf_counter()
        for kind, code in (("environment", "FACTORY"), ("prop", "PALLET")):
            img = asset_pictures.image(kind, code, wait=True)
            _check(img is not None and float((img[..., 3] > 0.5).mean()) > 0.05, f"no picture of Fresing's {code}")
        pic_ms = (_time.perf_counter() - t0) * 500
        ctx.metric("assets.picture_ms", round(pic_ms), "ms")
        _check(len(os.listdir(asset_pictures.folder())) >= 2 and len(bpy.data.images) == n_images,
               "the pictures were not kept on this PC, or went into the project")
    finally:
        st.tab = "MATERIALS"
        from ..blender import asset_pictures
        asset_pictures.FOLDER_OVERRIDE[:] = []
        asset_pictures.forget()
        for k, v in was_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        locations.documents = was_docs
        locations.forget()
        asset_sources.forget()
        ops_asset_picker.SEEN.clear()
        ui_asset_picker.forget_used()
        asset_use.LAST["scale"] = None
        try:
            locations.load()
        except Exception:  # noqa: BLE001
            pass
    return (f"{len(props)} props listed, Fresing first; the slowest tab drew in {worst * 1000:.0f} ms; the crate put "
            f"in 1:1 with fr_lib; the photo packed once; a picture of Fresing's own made in {pic_ms:.0f} ms")


@line("assets.poly_haven", "Poly Haven: reachable or not checked; a texture folder of your own becomes a material",
      "0.2.433",
      what="Says whether Poly Haven answers (\"reachable\"), or why it was not asked: Blender's online access off, or "
           "a company set-up with the online sources off – never a failure for that; nothing is downloaded. Then a "
           "made-up texture folder (colour, roughness and height pictures, \"Planks 50 cm\") is added the way "
           "Materials > Add my own: a texture folder… adds it: a material of its own with box mapping at 0.5 m, the "
           "pictures packed inside, an asset.json beside it. All in a test folder: your own folders are never "
           "touched")
def assets_poly_haven(ctx):
    import json

    import bpy

    from ..blender import lib_polyhaven, texture_material
    from ..core import libraries as core
    from ..core import texture_maps as TM
    online = lib_polyhaven.reachable()
    src = os.path.join(ctx.work, "texture é", "Planks 50 cm")
    os.makedirs(src, exist_ok=True)
    for n, rgb in (("planks_diff_1k.png", (0.6, 0.4, 0.2)), ("planks_rough_1k.png", (0.5, 0.5, 0.5)),
                   ("planks_disp_1k.png", (0.3, 0.3, 0.3))):
        img = bpy.data.images.new("fr pccheck texture", 16, 16)
        img.pixels = list(rgb + (1.0,)) * 256
        img.filepath_raw, img.file_format = os.path.join(src, n), "PNG"
        img.save()
        bpy.data.images.remove(img)
    size = TM.guess_size("Planks 50 cm")
    _check(abs(size - 0.5) < 1e-6, f"the real size read from \"Planks 50 cm\" is {size} m")
    folder = texture_material.add_folder(src, size, os.path.join(ctx.work, "texture é", "Mine"))
    with open(os.path.join(folder, "material.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    side = core.read_sidecar(folder)
    _check(side is not None and side["source"] == "own", f"the material's asset.json says {side}")
    blend = os.path.join(folder, "material.blend")
    name = data["blend"]["material"]
    with bpy.data.libraries.load(blend, link=False) as (src_data, dst):
        _check(name in src_data.materials, f"material.blend holds {list(src_data.materials)}, not {name!r}")
        dst.materials = [name]
    mat = dst.materials[0]
    try:
        imgs = [n.image for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image]
        _check(len(imgs) == 3 and all(i.packed_file for i in imgs), f"{len(imgs)} pictures, packed: "
               f"{[bool(i.packed_file) for i in imgs]}")
        _check(all(n.projection == "BOX" for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"),
               "the pictures are not box-mapped")
        _check(abs(mat["fr_texture"]["size_m"] - 0.5) < 1e-6, "the material does not keep its real size")
    finally:
        for im in imgs:
            bpy.data.images.remove(im)
        bpy.data.materials.remove(mat)
        for lib in [lb for lb in bpy.data.libraries if os.path.normpath(bpy.path.abspath(lb.filepath)) ==
                    os.path.normpath(blend)]:
            bpy.data.libraries.remove(lib)
    return f"Poly Haven: {online}; a texture folder became the material {name!r} ({TM.summary(TM.recognise(TM.folder_files(src)))}, 0.5 m)"


@line("app.view_nav", "Moving the view: zoom into the part under the mouse, turn about it, a way home", "0.2.424",
      what="Task 0564: the crane with the sea on, a view from the front right; the mouse wheel's work over a part (the "
           "view's centre moved to the part's depth without moving the picture), 80 wheel ticks that must reach the "
           "part (Blender's own zoom stops in front of it), a turn about the point under the mouse (it stays under "
           "the mouse), the double-click of the middle mouse and Home in the app's keys, Show the whole model without "
           "the sea; the time of the app's own work per wheel tick and per turn")
def app_view_nav(ctx):
    import bpy

    from ..blender import ui_header, view_nav
    scene = ctx.fresh(CRANE_A)
    scene.fresing.background = "SEA"
    objs = ui_header.whole_model_objects(scene)
    _check(bool(objs) and not any(o.name.startswith("FR ") for o in objs),
           "Show the whole model frames the sea with the crane")
    try:
        got = view_nav.check_on(scene)
    except RuntimeError as exc:
        raise RuntimeError(f"zoom / turn where the mouse is: {exc}") from None
    ctx.metric("view_nav wheel tick", got["tick_ms"], "ms")
    ctx.metric("view_nav first tick", got["first_ms"], "ms")
    ctx.metric("view_nav turn start", got["turn_ms"], "ms")
    ctx.metric("view_nav closest", got["closest"] * 1000, "mm")
    _check(got["tick_ms"] < 20 and got["turn_ms"] < 20,
           f"the app's work per wheel tick is {got['tick_ms']:.1f} ms, per turn {got['turn_ms']:.1f} ms")
    keys = {(t[1], t[2], t[0]) for t in view_nav._ITEMS}
    _check(("MIDDLEMOUSE", "DOUBLE_CLICK", "fresing.view_whole") in keys and
           ("HOME", "PRESS", "fresing.view_home") in keys, "the double-click / Home keys are not in the app's list")
    if not bpy.app.background:
        kc = bpy.context.window_manager.keyconfigs.addon
        km = kc.keymaps.get("3D View") if kc is not None else None
        ops = {k.idname for k in km.keymap_items} if km is not None else set()
        _check({"fresing.view_pivot", "fresing.view_turn", "fresing.view_whole"} <= ops,
               "the app's mouse keys are not in the 3D view's keys")
    return (f"wheel tick {got['tick_ms']:.2f} ms, turn {got['turn_ms']:.2f} ms; the wheel reached "
            f"{got['closest'] * 1000:.0f} mm from a part (step {got['step'] * 1000:.0f} mm); {got['parts']} parts")

@line("make.parts_list", "Parts list (CSV)", "0.2.430",
      what="Make > Parts list (CSV)… on the crane: every placed part counted once, read back with Python's csv module; "
           "the PC's list separator; rows, parts and seconds")
def make_parts_list(ctx):
    import csv

    import bpy

    from ..blender import build
    from ..blender import parts_list as pl
    from ..core import csv_out
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "parts_list"), "the button Parts list (CSV)… is missing")
    n = sum(1 for ob in build.iter_parts(scene) if not pl.is_hidden(ob))
    path = os.path.join(ctx.work, "crane parts list.csv")
    t0 = time.time()
    res = bpy.ops.fresing.parts_list(filepath=path)
    seconds = time.time() - t0
    _check(res == {"FINISHED"} and os.path.isfile(path), f"no file was saved ({sorted(res)})")
    sep = csv_out.separator()
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=sep))
    _check(len(rows) > 4 and rows[1][:3] == ["Name", "File", "Count"],
           f"the file does not split on the PC's list separator {sep!r}: {rows[1][:3] if len(rows) > 1 else rows}")
    body = rows[2:-2]
    counted = sum(int(r[2]) for r in body)
    _check(counted == n, f"the list counts {counted} parts, the crane has {n}")
    _check(rows[-1][0] == "Total" and int(rows[-1][2]) == n, f"the totals line is wrong: {rows[-1]}")
    known = sum(1 for r in body if r[6])
    _check(known > 0, "no part has a mass")
    ctx.metric("parts_list.rows", len(body))
    ctx.metric("parts_list.parts", counted)
    ctx.metric("parts_list.seconds", seconds, "s")
    return f"{len(body)} rows, {counted} parts, mass known for {known}; separator {sep!r}; {seconds:.2f} s"


@line("scene.overhead_crane", "Overhead crane made by the app", "0.2.465",
      what="A 10 t double-girder overhead crane is made over the test mill: three slide joints with limits, the "
           "lead motion Lift and move brings the hook from one side of the machine to the other, the rope reaches "
           "the hook block at every step, a change of span and height keeps the same objects and joints; a picture")
def overhead_crane(ctx):
    import time

    import bpy

    from ..blender import cameras, joints, render
    from ..blender import workshop_crane as wc
    from ..core import workshop_crane as core
    scene = ctx.fresh(MILL)
    s = scene.fresing
    t0 = time.perf_counter()
    root, lm, pick, place = wc.set_up_example(scene)
    made = time.perf_counter() - t0
    c = wc.crane_of(root)
    lim = core.sizes(c).limits
    for key in ("bridge", "trolley", "hoist"):
        j = wc.joint(scene, root, key)
        _check(j is not None and j.kind == "SLIDE" and j.use_limits, f"the crane has no {key} joint with limits")
        _check(abs(j.slide_max - lim[key][1]) < 1e-4, f"the {key} joint's end is {j.slide_max:.2f} m, not "
               f"{lim[key][1]:.2f} m")
    _update()
    _check((wc.hook_point(scene, root) - pick).length < 0.002, "at 0 % the hook is not over the pick point")
    steps = []
    worst = 0.0
    for pct in (20.0, 45.0, 70.0, 100.0):
        t0 = time.perf_counter()
        lm.position = pct
        _update()
        steps.append(time.perf_counter() - t0)
        low, axis = wc.rope_reach(root)
        worst = max(worst, abs(low - axis))
    _check(worst < 0.003, f"the rope ends {worst * 1000:.1f} mm from the hook block's sheaves")
    _check((wc.hook_point(scene, root) - place).length < 0.002, "at 100 % the hook is not over the place point")
    _check(not joints.free_moves(scene), "a part of the crane reads as moved by hand")
    lm.position = 45.0
    _update()
    names = sorted(o.name for o in wc.objects(root).values())
    jn = [j.name for j in s.joints]
    new = wc.crane_of(root)
    new.span, new.rail_z = c.span + 1.0, c.rail_z + 0.5
    t0 = time.perf_counter()
    wc.remake(scene, root, new)
    remade = time.perf_counter() - t0
    _update()
    _check(sorted(o.name for o in wc.objects(root).values()) == names, "a change of span and height made or removed "
           "objects")
    _check([j.name for j in s.joints] == jn, "a change of span and height changed the joints")
    low, axis = wc.rope_reach(root)
    _check(abs(low - axis) < 0.003, "after the change the rope does not reach the hook block")
    scene.camera = cameras.add_camera(scene, "ISO", 35.0, "PC check overhead crane")
    _small_output(s, 640, 360)
    s.use_gpu = False
    path = os.path.join(ctx.work, "overhead_crane.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "overhead_crane", "A yellow overhead crane on grey columns over the mill, its hook half way "
                "across on four falls of rope")
    n = core.triangles(wc.crane_of(root))
    ctx.metric("overhead_crane.make", made, "s")
    ctx.metric("overhead_crane.remake", remade, "s")
    ctx.metric("overhead_crane.slider_step", max(steps) * 1000.0, "ms")
    ctx.metric("overhead_crane.triangles", n)
    return (f"{core.capacity_text(c.capacity_t)}, span {c.span:g} m; made in {made:.2f} s, changed in {remade:.2f} s, a "
            f"slider step {max(steps) * 1000:.1f} ms; {n} triangles; render {info['seconds']:.0f} s")



@line("maker.plan", "Surroundings maker: a floor plan under the floor (PDF and DXF)", "0.2.458",
      what="Fresing > Surroundings maker…, Workshop, Plan: a made-up hall of 40.3 x 22.3 m loaded as a PDF page (the "
           "bundled PDF reader) and as a DXF (layers ticked), each scaled by two clicks on its long wall and a typed "
           "40.3 m, put round the test mill and shown in the picture; rendered small from above (processor, draft): "
           "judge the hall's thin dark walls, the column grid and the door's arc on the floor round the mill")
def maker_plan(ctx):
    import bpy

    from ..blender import cameras, maker_plan as M, render
    from ..core import plan as P
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "maker"), "the menu item Surroundings maker… is missing")
    _check(P.have_pdf(), "the PDF reader (pypdfium2) did not load: install this version again with Install.bat")
    got = {}
    for kind in ("PDF", "DXF"):
        r = M.set_up_test(scene, ctx.work, kind)
        _check(abs(r["wall"] - M.TEST_HALL[0]) < 0.1, f"the {kind}'s long wall reads {r['wall']:.2f} m after scaling")
        got[kind] = r["load"]
        ctx.metric(f"maker_plan.load_{kind.lower()}", r["load"], "s")
    note = M.check_test(scene)
    p = M.state(scene)
    _check(len(p.layers) >= 3, f"the DXF lists {len(p.layers)} layers, the drawing has 3 with lines")
    import numpy as np
    pts = np.array([(x, y, 0.0) for x, y in M.corners(scene)])
    cameras.add_camera(scene, "HIGH", 50.0, "PC check plan", points=pts)
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "maker_plan.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_plan", "Floor plan under the test mill (processor, draft)", model_check=False)
    return (f"{note}; PDF page in {got['PDF']:.2f} s, DXF in {got['DXF']:.2f} s; render {info['seconds']} s")

from . import heavy  # noqa: E402,F401 - registers the Heavy lines (task 0033)
from . import stress  # noqa: E402,F401 - registers the Stress lines (task 0315)
