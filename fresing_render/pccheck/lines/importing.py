"""PC-check lines: importing STEP and mesh files - the model, its structure.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import shutil
import time

from ..checks import (BODIES_A, BODIES_B, COMPOSITE, CRANE_A, CRANE_B, DATA, F, line, MACHINE, MATERIALS, PAINTED, Q, SEQUENCE, _boom_joint, _check, _ob,
                      _small_output, _tip, _update)  # noqa: F401


MESH_CRANE = os.path.join(DATA, "test_mesh_crane.glb")


@line("import.crane", "Import + sorting: test crane", "0.1.0", (Q, F),
      what="STEP file read on all cores, parts built and sorted into groups", order=40)
def import_crane(ctx):
    from ...blender import build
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
      what="Bolts by their DIN/ISO names, colours from CAD, the part-type library", order=50)
def import_machine(ctx):
    from ...blender import build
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
      what="Parts called Part1 … Part4: the washer and the nut go to the fasteners, the O-ring to the seals", order=60)
def import_shapes(ctx):
    """Task 0302: a small STEP written now with OpenCascade (made-up parts, nothing of anyone's), imported and
    sorted with the built-in rules."""
    import math as _m

    from ...blender import build
    from ...demo_model import geom as g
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


@line("import.materials", "CAD material names", "0.2.8", what="Material and appearance names read from STEP", order=70)
def import_materials(ctx):
    from ...blender import build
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
      what="A file dropped on the view: 1 Import opens, the panel's Detail and Up axis are used, the same message", order=80)
def import_drop(ctx):
    import bpy

    from ...blender import build, logic, ops_import, panels
    bpy.ops.wm.read_homefile(use_empty=True)
    from ...blender import workspaces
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
    from ...core import import_cache
    for e in import_cache.entries(ops_import.cache_root()):       # leave the owner's cache as it was
        if os.path.basename(e.source) == "dropped crane.step" and os.path.dirname(e.source).endswith("dropped é"):
            import_cache.remove(e, ops_import.cache_root())
    return "1 Import open, Draft, Y up"


@line("import.again", "Imported models: Import again, Remove from cache", "0.2.218",
      what="A model in the import cache imported again without reading the file, then removed from the cache", order=90)
def import_again(ctx):
    import bpy

    from ...blender import build, ops_import
    from ...core import import_cache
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
           "light grey cover, bare steel and stainless", order=100)
def import_settings(ctx):
    import bpy

    from ...blender import build, import_settings as settings, render, cameras
    from ...core import import_options as IO
    from ...importer import step_meta
    t0 = time.time()
    rows = {r.hex: r.default for r in IO.rows_from_scan(step_meta.scan(PAINTED))}
    t_scan = time.time() - t0
    ctx.metric("scan", t_scan, "s")
    from ...importer.scan_job import ScanJob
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


@line("import.composite", "Supplier files: parts of several bodies, surfaces, inside-out patches", "0.2.593",
      what="The invented supplier file (a composite of surfaces, two bodies in two colours, two bodies in one colour, a "
           "painted face beside a second body, a solid with a surface fin, a small machine saved as ONE part, loose "
           "patches of which some are inside out, a part of only lines): every body in its colour, inside-out patches "
           "turned outwards, the part without faces named in the import report; a small render (processor, draft): "
           "judge that no part is black, see-through or one flat colour where it should have several", order=105)
def import_composite(ctx):
    import numpy as np

    from ...blender import build, render, cameras
    scene = ctx.fresh(COMPOSITE, read_again=True)
    parts = {}
    for o in build.iter_parts(scene):
        parts.setdefault(o[build.PROP_NAME], []).append(o)
    _check("CURVES ONLY" not in parts and len(parts) == 8, f"the parts made: {sorted(parts)}")
    left = [line.text for line in scene.fresing.report_left]
    _check(any("only lines or points" in t and "CURVES ONLY" in t for t in left),
           f"the import report does not name the part without faces: {left}")
    one = sorted(o.get(build.PROP_GROUP) for o in parts["TWO BODIES ONE"])
    _check(one == ["Colour #2E5B8A", "Colour #4C6B3F"], f"two bodies in one colour (and its copy painted blue): {one}")
    groups = {g.name: g for g in scene.fresing.groups}
    for hexv, what in (("#2E5B8A", "the blue body"), ("#E6BE28", "the yellow surface fin"),
                       ("#DD7100", "the orange painted face / column")):
        g = groups.get(f"Colour {hexv}")
        _check(g is not None and (g.faces >= 1 or g.count >= 1), f"{what} has no colour group ({hexv})")
    _check(len({o.get(build.PROP_GROUP) for o in parts["MACHINE AS ONE PART"]}) == 1,
           "the machine saved as one part is not one part")
    for name, axis_x in (("PATCHES INSIDE OUT", True), ("BOX OF PATCHES", False)):
        ob = parts[name][0]
        me = ob.data
        n = len(me.polygons)
        nrm = np.empty(n * 3)
        cen = np.empty(n * 3)
        me.polygons.foreach_get("normal", nrm)
        me.polygons.foreach_get("center", cen)
        nrm, cen = nrm.reshape(-1, 3), cen.reshape(-1, 3)
        out = cen - (0.0 if axis_x else cen.mean(axis=0))
        if axis_x:
            out[:, 0] = 0.0
        inward = int((np.einsum("ij,ij->i", nrm, out) < 0).sum())
        _check(inward == 0, f"{name}: {inward} of {n} faces still point inwards")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check composite")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    path = os.path.join(ctx.work, "composite.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "import_composite", "Supplier files: every body in its colour, no black or see-through patch "
                                          "(processor, draft)", model_check=False)
    return f"8 parts, every body in its colour, inside-out patches turned; render {info['seconds']} s"


@line("import.split_bodies", "Split a part into its bodies, the model update, One part again", "0.2.594",
      what="The invented supplier's unit saved as ONE part of 11 bodies and a loose fin (twice): Split into its bodies "
           "makes each copy a sub-assembly with a part per body in the same place, its four bolts sorted as bolts; a "
           "joint on the arm; the next revision (a bolt less, a GUARD and a bracket more) finds the same bodies again – "
           "the joint stays on the arm, 2 new and 1 missing per copy; One part again puts the unit back as one part; a "
           "small render after the split (processor, draft): judge that every body has its own colour", order=106)
def import_split_bodies(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import bodies, build, cameras, joints, logic, render
    scene = ctx.fresh(BODIES_A, read_again=True)
    units = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "SUPPLIER UNIT"]
    _check(len(units) == 2 and all(bodies.body_count(o) == 12 for o in units),
           f"the unit is not one part of 12 bodies: {[bodies.body_count(o) for o in units]}")
    t0 = time.time()
    res = bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=units[0].name)
    ctx.metric("split", time.time() - t0, "s")
    _check(res == {"FINISHED"}, f"Split into its bodies: {scene.fresing.last_message}")
    tree = logic.Tree(scene)
    split = [o for o in scene.objects if bodies.is_split(o)]
    _check(len(split) == 2 and all(len(bodies.body_parts(o, tree)) == 12 for o in split),
           f"not two sub-assemblies of 12 parts: {[len(bodies.body_parts(o, tree)) for o in split]}")
    bolts = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "ISO 4017 - M10 x 30"]
    _check(len(bolts) == 8 and all("astener" in str(o.get(build.PROP_GROUP, "")) for o in bolts),
           f"the bolts among the bodies are not sorted as bolts: {sorted({o.get(build.PROP_GROUP) for o in bolts})}")
    arm = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "ARM")
    joints.create(scene, "ROTATE", [arm], Vector((0.15, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm lift")
    scene.camera = cameras.add_camera(scene, "ISO", 50.0, "PC check bodies")
    _small_output(scene.fresing, 640, 360)
    scene.fresing.use_gpu = False
    path = os.path.join(ctx.work, "split_bodies.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=path)
    ctx.picture(path, "import_split_bodies", "Split into its bodies: every body its own colour (processor, draft)",
                model_check=False)
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=BODIES_B, quality="draft", update_root=root.name)
    s = scene.fresing
    _check(res == {"FINISHED"}, f"the model update: {s.last_message}")
    new = sorted(t.text for t in s.report_new)
    missing = sorted(t.text for t in s.report_missing)
    _check(new.count("GUARD") == 2 and len(new) == 4 and missing == ["ISO 4017 - M10 x 30"] * 2,
           f"the update did not find the same bodies again: new {new}, missing {missing}")
    j = s.joints.get("Arm lift")
    _check(j is not None and joints.is_valid(j) and [o.get(build.PROP_NAME) for o in joints.members(j)] == ["ARM"],
           "the joint on the arm did not stay on the arm")
    split = [o for o in scene.objects if bodies.is_split(o)]
    res = bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=split[0].name)
    _check(res == {"FINISHED"} and not any(bodies.is_split(o) for o in scene.objects),
           f"One part again: {s.last_message}")
    _check(sum(1 for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "SUPPLIER UNIT") == 2,
           "the unit is not one part again")
    return f"2 x 12 bodies, the update found them again, one part again; render {info['seconds']} s"


@line("import.leave_out", "Import options: small parts, bolts and sub-assemblies left out, simple bolts, floor",
      "0.2.316",
      what="The test crane: the import window's quick scan gives its sub-assemblies and bolts; imported with parts "
           "under 260 mm and the bolts left out, they are not in the project and the import report lists them; a model "
           "update with every part brings them back as new, none missing; imported again with Simple bolts and On the "
           "floor, centred: each bolt is a plain head and shank with fewer triangles, the crane stands on the floor", order=110)
def import_leave_out(ctx):
    from ...blender import build, import_settings as settings, place
    from ...core import import_options as IO
    from ...importer import step_meta, step_reader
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
           "a model update with it off brings them back", order=120)
def import_speed(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import build, faces, import_settings as settings, joints, merged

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
      what="The crane turned to Y up and back after its import: a joint and a built animation give the same motion", order=130)
def import_up_axis(ctx):
    import bpy
    from mathutils import Matrix, Vector

    from ...blender import animation, build, joints, logic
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
           "joint that turns the turret", order=140)
def import_mesh(ctx):
    import bpy

    from ...blender import build, joints, mesh_import, tour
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
      what="The mesh crane saved as FBX and read again: a background Blender converts it, the app reads the result", order=150)
def import_mesh_fbx(ctx):
    import bpy

    from ...blender import build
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


@line("model.update", "Model update A → B keeps the work", "0.2.0",
      what="A new revision of the crane: joints, poses and hidden parts are kept", order=1020)
def model_update(ctx):
    import bpy

    from ...blender import build, joints, logic, states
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
           "changed and new ones are made, every part and mesh keeps its name (task 0345)", order=1030)
def model_update_keeps(ctx):
    import bpy

    from ...blender import build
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


@line("model.update_look", "Model update says first what would be lost, and finds what moved with new names", "0.2.737",
      what="An invented machine: a unit that moved and whose parts have new names keeps its hidden cover, two equal clamps "
           "are asked about, not guessed, and the picked one keeps its joint; the look before changes nothing", order=1035)
def model_update_look(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import build, joints, logic, ops_import, update_ask, update_losses
    from ...core.words import plural
    from ...importer.runner import ImportJob
    scene = ctx.fresh(os.path.join(DATA, "test_update_a.step"))
    s = scene.fresing
    jaw = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "CLAMP JAW"
               and build.logical_parent(o).get(build.PROP_NAME) == "CLAMP 1")
    logic.set_hidden(_ob(scene, "COVER"), True)
    joints.create(scene, "SLIDE", [jaw], jaw.matrix_world.translation.copy(), Vector((0, 1, 0)), name="Clamp stroke")
    _update()
    root = build.model_roots(scene)[0]
    b = os.path.join(DATA, "test_update_b.step")
    job = ImportJob(b, "draft", ops_import.cache_root())       # reads the file, as the update does before its window
    if not job.cached:
        job.start()
        while not job.poll():
            time.sleep(0.1)
    _check(not job.error, f"revision B was not read: {job.error}")
    n = len(bpy.data.objects)
    t0 = time.time()
    p = update_losses.preview(scene, root, job.cache_dir)
    ctx.metric("look", time.time() - t0, "s")
    _check(len(bpy.data.objects) == n and _ob(scene, "SENSOR") is not None, "the look before the update changed the project")
    _check(any("Clamp stroke" in t for t in p.lines), f"the joint that would go is not named: {p.lines}")
    _check(not any("COVER" in t for t in p.lines), "the cover of the unit that moved was not found")
    row = next((r for r in p.rows if r.name == "CLAMP 1"), None)
    _check(row is not None and row.equal and len(row.new) == 2, "the two equal clamps are not asked about")
    pick = next(u for u, name, _how in row.new if name.startswith("CLAMP RIGHT"))
    update_ask.SURE.update(root=root.name, folder=update_ask._norm(job.cache_dir), answers={row.uid: pick})
    update_ask.STARTING[0] = True                              # as the window's Update starts it
    try:
        res = bpy.ops.fresing.import_step(filepath=b, quality="draft", update_root=root.name)
    finally:
        update_ask.STARTING[0] = False
    _check(res == {"FINISHED"}, f"the model update returned {res}: {s.last_message}")
    _update()
    j = joints.find(scene, "Clamp stroke")
    _check(j is not None and [build.logical_parent(o).get(build.PROP_NAME) for o in joints.members(j)] == ["CLAMP RIGHT"],
           "the joint is not on the clamp that was picked")
    _check(logic.is_hidden(_ob(scene, "COVER R2")), "the hidden cover shows again")
    return f"{plural(len(p.lines), 'loss', 'losses')} named, {plural(len(p.rows), 'choice')}; {s.last_message}"


@line("model.update_safe", "Model update across two models, labels, all or nothing", "0.2.41",
      what="The crane's boom turns on the machine's frame and has a label: updating either model keeps both; "
           "an update from a damaged file changes nothing", order=1040)
def model_update_safe(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import build, callouts, joints, reimport
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(bpy.ops.fresing.import_step(filepath=MACHINE, quality="draft") == {"FINISHED"}, "the machine did not import")
    frame = next((o for o in scene.objects if o.get(build.PROP_NAME) == "FRAME"
                  and joints._root(o).get(build.PROP_NAME) == "TEST.MACHINE"), None)
    _check(frame is not None, "the test machine has no FRAME")
    from ...blender import tour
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
      what="The test crane imported twice: hiding a part of the second crane and updating it never touch the first", order=1050)
def model_two_copies(ctx):
    import bpy

    from ...blender import build, logic, states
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


@line("structure.move", "Move and turn with G / R: what is locked in place says so, Unlock so it can move, the move "
      "stays", "0.2.216",
      what="On the test crane: G / R / S bound to the app's check; the fresh import is locked in place and G says how "
           "to unlock it; the right-click menu's Unlock so it can move; a move then stays; after Build G says the "
           "animation is built and where to stop it; S never scales a part", order=1960)
def structure_move(ctx):
    import types

    import bpy

    from ...blender import build, lock, logic, place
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
    from ...blender import tour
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
           "no popup", order=1970)
def structure_unlock_popup(ctx):
    import types

    import bpy

    from ...blender import build, lock, place, place_popups as pp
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


@line("model.update_motion", "A moved shaft turns on its new centre", "0.2.758",
      what="Move a picked wheel 500 mm in a new revision, check Motion, turn it and measure its centre", order=1036)
def model_update_motion(ctx):
    import bpy
    import json
    from mathutils import Vector
    from ...blender import build, joints, reimport, update_losses, update_motion

    scene = ctx.fresh(os.path.join(DATA, "test_chains.step"))
    root = build.model_roots(scene)[0]
    name = "SPARE IDLER"
    wheel = _ob(scene, name)
    face = wheel.data.polygons[wheel.data["fr_axis_faces"][0]]
    p, d, _ = joints.axis_from_hit(wheel, face.index, wheel.matrix_world @ face.center, face.normal)
    local = wheel.matrix_world.inverted() @ p
    joints.create(scene, "ROTATE", [wheel], p, d, ref=wheel, name="Test turn")
    cache = root["fr_cache"]
    folder = os.path.join(ctx.work, "moved-wheel")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(cache, "tree.json"), encoding="utf-8") as f:
        tree = json.load(f)
    node = next(n for n in tree["nodes"] if n["name"] == name)
    node["matrix"][0][3] += .5
    with open(os.path.join(folder, "tree.json"), "w", encoding="utf-8") as f:
        json.dump(tree, f)
    shutil.copyfile(os.path.join(cache, "meshes.npz"), os.path.join(folder, "meshes.npz"))
    preview = update_losses.preview(scene, root, folder)
    _check(any(r[1:3] == ["Test turn", "moved along"] for r in preview.motion), "Motion missed the moved axis")
    reimport.update_model(bpy.context, root, folder)
    _check(any(r[1:3] == ["Test turn", "moved along"] for r in update_motion.report(scene)["rows"]),
           "The update report missed the moved axis")
    wheel = _ob(scene, name)
    before = wheel.matrix_world @ local
    _check(abs((before - p).length - .5) < .0001, "The wheel did not move 500 mm")
    joints.set_value(joints.find(scene, "Test turn"), math.pi / 2)
    _update()
    off = (wheel.matrix_world @ local - before).length * 1000
    _check(off < .1, f"The centre moved {off:.3f} mm. Pick the shaft again in Motion")
    return f"Centre moved {off:.4f} mm in a quarter turn"
