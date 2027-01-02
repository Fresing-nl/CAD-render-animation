"""PC-check lines: scene and surroundings - places, cameras, houses, people, the makers.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import math
import os
import shutil
import time

from ..checks import (CRANE_A, DATA, line, MILL, PATHS, SEA_CABLE, WAYCOVER, _boom_joint, _check, _cpu_still, _ob, _per_frame,
                      _queue_job, _small_output, _update)  # noqa: F401


@line("view.part_show", "A list row shows its parts in the 3D view", "0.2.404",
      what="The test crane's orange group shown as a list row shows it, in each look of Settings > Colours > Show a "
           "row's parts (tint + edges, edges only, tint only, see-through, rest faded): the tint and the edges lie on "
           "the group's parts and nowhere else, the label reads '<row> · 2 parts', a very big row is drawn as boxes "
           "and says so, the boom joint draws through it, and a render starting ends it", order=560)
def part_show(ctx):
    import time

    import numpy as np
    from mathutils import Vector

    from ...blender import part_show as PS
    from ...core import part_show as P
    from ...blender import logic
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
           "costs no pass over every part; 2 Structure still selects by standard", order=570)
def part_rows(ctx):
    import time

    from ...blender import build, logic, part_rows as PR, part_show as PS, tree, waycover
    from ...core import part_show as P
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


@line("view.measure", "Measure in the 3D view: the crane's base measures its drawn sizes", "0.2.244",
      what="On the test crane's base (5000 x 3000 x 500 mm, bolt holes Ø33 4500 mm apart), clicked as a user would: "
           "face to face, hole centre to hole centre (snapped), a hole's rim, and through a slice the cut face to the "
           "back face – each within 0.01 mm of the drawing; the measurement follows the part when it moves; a mouse "
           "move over the model is quick", order=900)
def view_measure(ctx):
    import time

    from mathutils import Vector

    from ...blender import measure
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
           "colours and no picture; nothing of the export stays in the project", order=910)
def view_size_export(ctx):
    import json
    import struct
    import time

    import bpy

    from ...blender import build, measure, ops_export_mesh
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


def _print_set_changes(folder: str, marks: list) -> None:
    """Task 0935: the made set once more, put in the place of itself – first with a file of it open, as a slicer holds it."""
    import shutil

    from ...core import print_set as S

    def again():
        new = S.fresh(folder, marks)
        shutil.copytree(folder, new, dirs_exist_ok=True)
        return S.put(new, folder, marks)

    def whole(f):
        got = S.read(f)
        return got is not None and all(os.path.isfile(os.path.join(f, n)) for n in got["files"])
    with open(os.path.join(folder, S.read(folder)["files"][0]), "rb"):
        to, words = again()
    _check(whole(folder) and whole(to), f"a set is not whole while a file is open: {words}")
    if os.name == "nt":
        _check(to != folder and "stays as it was" in words, f"a set with an open file was replaced: {words}")
    to, words = again()
    _check(to == folder and whole(to) and "in place of the last one" in words, f"the last set was not replaced: {words}")
    left = [n for n in os.listdir(os.path.dirname(folder)) if n.startswith("~")]
    _check(not left, f"left behind: {left}")


@line("view.print_model", "File > Model for 3D printing: the crane made as a model that moves", "0.2.666",
      what="A plain crawler crane at 1 : 150: the window's words, the joints tried before Make, then Make in a program of its "
           "own – every piece closed and read back, it slews, lifts and bends with room on its whole way, the hook on a "
           "thread, 3MF, STL and the picture sheet written; a new set takes the place of the last one, and leaves it whole while a "
           "file of it is open", order=915)
def view_print_model(ctx):
    import bpy

    from ...blender import ops_print_model, print_model
    scene = ctx.fresh(os.path.join(DATA, "test_print_crane.step"))
    crane = print_model.set_up_test_model(scene)
    s = scene.fresing.printing
    s.folder = os.path.join(ctx.work, "print model é")
    s.scale_pick, s.scale_own = "OWN", 700.0
    reading = ops_print_model.reading(bpy.context, again=True)
    words = ops_print_model.before_words(scene, reading)
    _check(any("eye" in w and "available" in w for w in words["joints"]), "Check the hinge dimensions at 1 in 700")
    s.title, s.scale_pick = "Test crane é", "150"
    words = ops_print_model.before_words(scene, ops_print_model.reading(bpy.context, again=True))
    _check(any("DECK PLATE" in t for t in words["thick"]), "the window does not say that the deck gets thicker")
    _check(words["gone"] == ["20 × BOLT M24x80"], f"the window does not say that the bolts are left out: {words['gone']}")
    trial = print_model.Trial(*print_model.collect_joints(bpy.context))
    while not trial.poll():
        time.sleep(0.1)
    _check(trial.result and not trial.result["stiff"], f"the joints tried before Make: {trial.error or trial.result['stiff']}")
    res = bpy.ops.fresing.print_model()
    _check(res == {"FINISHED"}, scene.fresing.last_message)
    got, folder = ops_print_model.STATE["result"], ops_print_model.STATE["folder"]
    ctx.metric("print_model", got["seconds"], "s")
    room = {j["name"]: j["least"] for j in got["joints"]}
    _check(set(room) == set(crane), f"only {', '.join(room) or 'nothing'} moves in the print")
    tight = [f"{n} {v:.2f} mm" for n, v in room.items() if v is not None and v < 0.1]
    _check(not tight, f"too little room on the way: {', '.join(tight)}")
    _check(not got["wrong"], f"files that did not pass the check: {got['wrong']}")
    missing = [f for f in got["files"] if not os.path.isfile(os.path.join(folder, f))]
    _check(not missing, f"not written: {missing}")
    _check(any(f.endswith(".pdf") for f in got["files"]), "no picture sheet")
    _print_set_changes(folder, print_model.marks())
    return f"{len(got['pieces'])} closed pieces, 4 joints with at least {min(v for v in room.values() if v is not None):.2f} mm"


@line("scene.sea", "Surroundings: open sea", "0.2.12", what="The crane on the open sea (Simple), rendered small", order=1120)
def scene_sea(ctx):
    from ...blender import surroundings
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "SEA"
    _check(surroundings.root_object() is not None, "the sea was not built")
    _small_output(s)
    info = _cpu_still(ctx, scene, "sea", "Open sea (processor, draft)", model_check=False)
    return f"rendered in {info['seconds']} s"


@line("scene.sea_floats", "Surroundings: a ship floats", "0.2.654",
      what="The open sea picked for a test workboat: Water level suggested as a third of the hull's height; the crane "
           "stays at 0", order=1125)
def scene_sea_floats(ctx):
    scene = ctx.fresh(os.path.join(DATA, "test_lay.step"))
    s = scene.fresing
    s.background = "SEA"
    level = float(s.water_level)
    _check(1.2 <= level <= 1.8 and abs(s.water_suggested - level) < 0.001,
           f"a 4.5 m hull got a water level of {level:.2f} m, not about 1.5 m")
    crane = ctx.fresh(CRANE_A).fresing
    crane.background = "SEA"
    _check(crane.water_level == 0.0, f"the crane, no hull, got a water level of {crane.water_level:.2f} m")
    return f"workboat: {level:.1f} m suggested; crane: 0"


@line("scene.sea_spec", "Sea: 64-wave sea matches its Hs / Tp; ms a frame", "0.2.332",
      what="Task 0401: the crane on the open sea (Detailed, moving) drawn from the sea's one description – the North "
           "Sea of study 0396 (64 waves with their own periods, 35 m deep, a 0.6 m/s current, an old swell, sharp "
           "crests): its Hs and Tp measured back from the drawn water as wave buoys would, the drawn waves compared "
           "with the numbers, and the time a frame takes next to today's Calm sea", order=1130)
def scene_sea_spec(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import surroundings, world
    from ...core import sea as sea_core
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
           "(task 0554); then Custom: the old Calm sea, exactly as before", order=1140)
def scene_ocean_types(ctx):
    import json as _json
    import time as _time

    from ...blender import sea_settings, surroundings, world
    from ...core import sea as sea_core
    from ...core import sea_types as T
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


@line("scene.under_water", "Sea: a camera under water sees the water from inside; one above does not", "0.2.665",
      what="Task 0841: the test vessel on a Tropical sea; the camera under the hull (picture, processor, draft), then the "
           "lens in the surface, then above the water, where the sea draws as always and nothing of the underwater look is "
           "left on; the six looks under water each set their own colour and sight", order=1145)
def scene_under_water(ctx):
    from ...blender import underwater
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    cams = underwater.set_up_test(scene)
    words = underwater.check_text(scene)
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "under_water", "Under the hull (processor, draft)", model_check=False)
    seen = set()
    for item in scene.fresing.bl_rna.properties["sea_under_look"].enum_items:      # every look, its own numbers
        scene.fresing.sea_under_look = item.identifier
        node = underwater.sea_object().data.materials[0].node_tree.nodes[underwater.NODE]
        seen.add((tuple(round(v, 4) for v in node.inputs["Colour"].default_value), round(node.inputs["Absorb"].default_value, 4)))
    _check(len(seen) == 6, f"only {len(seen)} of the 6 looks under water differ")
    for k in underwater.U.SLIDERS:                                              # every slider reaches the water
        setattr(scene.fresing, k.prop, k.hi)
    _check(underwater.U.changed("PLAIN", underwater.values(scene.fresing)), "the sliders did not move")
    scene.fresing.sea_under_look = "REAL"
    _check(not underwater.U.changed("REAL", underwater.values(scene.fresing)), "a look does not put its sliders back")
    scene.camera = cams["half"]
    _update()
    underwater.check_text(scene)
    cams["half"].location.z += 15.0
    _update()
    sea = underwater.sea_object()
    _check(not underwater.under(scene) and not sea.get(underwater.KEY), "a camera above the water still sees it from inside")
    _check(all(o.hide_render for o in underwater.helpers()), "the underwater look's wall or specks are still rendered")
    return f"{words}; 6 looks; rendered in {info['seconds']} s"


@line("scene.water_edge", "Sea: wet edges and foam round a pile and a crate that dips in", "0.2.756",
      what="Task 0864a: a davit on its pile in a rough sea lowers a crate into the water and lifts it out, built; the pile and "
           "the crate get wet, the crate comes out dripping and dries, unticked nothing of it is left; a picture just "
           "after it came out (processor, draft)", order=1147)
def scene_water_edge(ctx):
    from ...blender import animation, float_example, water_edge, water_edge_example as W
    scene = ctx.fresh(os.path.join(DATA, "test_float.step"))
    out = W.set_up(scene)
    animation.bake(scene, out["animation"])
    bad = W.test_errors(scene)
    _check(not bad, "; ".join(bad))
    float_example.camera(scene, "Wet edge", eye=(5.0, -3.0, 2.2), at=(0.2, 2.6, 1.0), lens=35.0)
    scene.frame_set(1 + round(W.UP * scene.render.fps))       # sample the dip before showing the crate lifted out
    scene.frame_set(1 + round((W.UP + 1.1) * scene.render.fps))
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "water_edge", "The crate just out of the sea (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    scene.fresing.water_edge = False
    _update()
    left = [o.name for o in scene.objects if o.get(water_edge.ON) is not None]
    _check(not left, f"unticked, still wet: {', '.join(left)}")
    return f"pile and crate wet, the crate dries; rendered in {info['seconds']} s"


@line("scene.sea_detail", "Sea: the fine sea (Medium) made for a shot – its time, size and picture", "0.2.397",
      what="Task 0404: the crane on a North Sea at Quality Medium; Make the fine sea as its button does (30 s of short "
           "waves at 24 fps, into the PC check's own folder), timed, its size on disk; the sea built again with it "
           "and a small picture close to the water (processor, draft); a sea changed afterwards no longer uses it "
           "(drawn as Low); then it is deleted", order=1150)
def scene_sea_detail(ctx):
    import time as _time

    from mathutils import Vector

    from ...blender import cameras, sea_detail, sea_settings, surroundings, world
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
           "takes the sea's rings towards it, within half the waved area of the machine (task 0702)", order=1160)
def scene_sea_horizon(ctx):
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from ...blender import cameras, surroundings
    from ..runner import read_pixels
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
    # a camera 1 km along: the rings go with it, but stay within half the waved area of the machine so the vessel keeps
    # its waves (task 0702; the Horizon group reads the scene camera, no Python)
    import bpy
    root = surroundings.root_object()
    size = np.maximum(np.subtract(root["fr_max"], root["fr_min"]), 0.05)
    half = 0.5 * max(40.0, 5.0 * float(max(size[0], size[1])))
    cam.location.x += 1000.0
    _update()
    dg = bpy.context.evaluated_depsgraph_get()
    centre = sea.evaluated_get(dg).data.vertices[0].co
    _check(centre.x > 0.8 * half and math.hypot(centre.x, centre.y) <= half + 2.0,
           f"the sea's rings did not follow the camera 1 km along towards it, within {half:.0f} m of the machine "
           f"(centre at x = {centre.x:.1f}, y = {centre.y:.1f} m)")
    ctx.metric("sea horizon: band / sea below", round(band / max(below, 1e-6), 3), "")
    return f"rendered in {info['seconds']} s; eye row {y0}, sky held {sky_near / sky_far:.3f}, band {band / below:.3f}"


@line("scene.sea_ground", "Sea cut-away: the ground and a pile below the seabed", "0.2.115",
      what="The crane on the open sea with a bright red pile that goes 30 m into the ground; the cut-away box round the "
           "pile also cuts the seabed: the soil section shows (layers) and the pile is seen down into it, rendered "
           "small (processor, draft); with the ground off the same view shows no pile (task 0148)", order=1170)
def scene_sea_ground(ctx):
    import bmesh
    import bpy
    import numpy as np

    from ...blender import build, cameras, surroundings
    from ..runner import read_pixels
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
    surroundings.ensure(scene, s, replace=True)        # (task 0866b: 'Fit surroundings to the model' – the pile is new)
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
    from ...blender import render
    render.render_still(scene, s, "draft", filepath=path)
    off = read_pixels(path)
    shut = (off[..., 0] > 0.5) & (off[..., 1] < 0.15) & (off[..., 2] < 0.15)
    _check(shut[h // 2 - 6:h // 2 + 6, w // 2 - 6:w // 2 + 6].sum() < red[h // 2 - 6:h // 2 + 6, w // 2 - 6:w // 2 + 6].sum()
           // 2 + 1, "with the ground off the pile below the seabed is still seen")
    return f"rendered in {info['seconds']} s"


@line("scene.ocean_floor", "The detailed ocean floor under a cable", "0.2.645",
      what="The sea cable test model over the five ocean floors: each one makes its ground and its stones, nothing lies "
           "on the cable's way; a pallet put on the seabed clears its place and gives it back; Stones and boulders rendered small (processor, draft) next to the plain sand: another "
           "picture, no glowing sand, and how much longer it takes (task 0805)", order=1175)
def scene_ocean_floor(ctx):
    import bpy

    from ...blender import ocean_floor, paths, paths_sea
    from ...blender import tour
    from ...core.ocean_floor import FLOORS
    from ..runner import read_pixels
    scene = ctx.fresh(SEA_CABLE)
    s = scene.fresing
    s.out_format, s.out_custom_w, s.out_custom_h = "custom", 960, 540          # (a draft of it: half of this)
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    s.water_level, s.sea_depth, s.sea_clarity = 2.0, 15.0, 15.0
    made = paths_sea.set_up_test_model(scene)
    s.sea_cut_auto = s.sea_cutaway = True
    from ...blender import cameras
    cam = cameras.add_camera(scene, "ISO")
    cam.matrix_world = paths_sea.view_matrix(scene, paths.find(scene, made["cable"]))
    cam.data.lens = 30.0
    scene.camera = cam
    plain = _cpu_still(ctx, scene, "ocean_floor_off", "The plain sand (switch off)", model_check=False)
    s.sea_floor = True
    check = next(st for st in tour.STOPS if st.id == "sea_floor")
    for kind in FLOORS:
        s.sea_floor_kind = kind
        bed = next(o for o in scene.objects if o.name.startswith("FR Sea: seabed"))
        _check(bed.data.materials[0].name.startswith(ocean_floor.ground_material(kind).name), f"{kind}: not its ground")
    check.setup(scene)
    said = check.check(scene)
    from ...blender import surroundings              # task 0866c: something put down there clears its place
    ways = bpy.data.objects[ocean_floor.WAYS]
    was = ways["fr_floor_parts"]
    prop = surroundings.add_prop(scene, "PALLET")
    x, y, z = ways["fr_floor_centre"]
    prop.location = (x, y, z)
    bpy.context.view_layer.update()
    _check(ocean_floor.refresh_ways(scene) and ways["fr_floor_parts"] != was, "the floor made no room for a pallet on it")
    bpy.data.objects.remove(prop)
    bpy.context.view_layer.update()
    ocean_floor.refresh_ways(scene)
    _check(ways["fr_floor_parts"] == was, "the pallet's place was not given back")
    info = _cpu_still(ctx, scene, "ocean_floor", "Stones and boulders on the detailed ocean floor (processor, draft)",
                      model_check=False)
    a, b = (read_pixels(os.path.join(ctx.work, f"{k}.png"))[..., :3] for k in ("ocean_floor_off", "ocean_floor"))
    _check(float(abs(a - b).mean()) > 0.005, "the detailed floor looks like the plain sand")
    ctx.metric("ocean_floor_s", info["seconds"], "s")
    return f"{said}; rendered in {info['seconds']} s (plain sand {plain['seconds']} s)"


@line("house.bake", "House from House Planner: import, bake, export", "0.2.92",
      what="The made-up sample house (sample-house.hpscene): File > Import > House Planner scene, then Bake and export "
           "of one moment (summer morning, 4 samples, no photo); the package's structure is checked (files, page "
           "sizes and rows, rectangles = each surface's map size, light per vertex = each surface's vertex count)", order=1300)
def house_bake(ctx):
    import bpy

    from ...blender import house_bake as hb
    from ...blender import house_import
    from ...core import house_scene as hs
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    from ...blender import workspaces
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
           "check's project is as it was", order=1310)
def house_toolbox(ctx):
    from pathlib import Path

    import bpy

    from ...blender import toolbox_inbox as ti
    from ...blender import workspaces
    from ...core import house_scene as hs
    from ...core import toolbox as tb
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


@line("scene.vessel_motion", "Vessel motion at sea", "0.2.65",
      what="The crane on the Vessel deck in a calm beam sea: the deck and the crane heave, pitch and roll, the sea "
           "and the camera stay. Amplitudes measured over 2 minutes; a frame rendered small (processor, draft)", order=1430)
def scene_vessel_motion(ctx):
    import math

    import bpy

    from ...blender import surroundings, vessel_motion
    from ...core import vessel_motion as vcore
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


@line("scene.vessel_on_type", "Vessel motion: ocean types – roll / heave grow with the sea", "0.2.479",
      what="Task 0403: the crane on the open sea with vessel motion on, the ocean types Harbour, North Sea and Severe "
           "North Sea storm (beam sea) picked in turn: the vessel moves by the type's own waves – the harbour leaves "
           "it still, the North Sea rolls it about 2°, the storm 12–22° – measured from the rig over 2 minutes; the "
           "time the rig takes to build; no swell added to a type's sea", order=1435)
def scene_vessel_on_type(ctx):
    import json as _json

    from ...blender import sea_settings, surroundings, vessel_motion, world
    from ...core import sea as sea_core
    from ...core import vessel_motion as vcore
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail, s.background, s.sea_state = "SIMPLE", "SEA", "CALM"
    s.vessel.enabled = True
    s.vessel.auto_size = False
    s.vessel.length, s.vessel.beam = 124.0, 28.0          # (the reference hull: the crane alone is small)
    world.apply(scene, s)
    _update()
    got = {}
    for tid, frm, lo, hi in (("HARBOUR", 45.0, 0.0, 0.1), ("NORTH_SEA", 45.0, 1.2, 3.2),
                             ("SEVERE_STORM", 90.0, 12.0, 22.0)):
        sea_settings.apply_type(scene, tid)
        s.sea.from_deg = frm
        v = vessel_motion.rig("vessel")
        if v is not None:
            v["fr_key"] = ""                       # (the rig built again here, timed)
        t0 = time.perf_counter()
        vessel_motion.sync(scene)
        _update()
        piv = vessel_motion.rig("pivot")
        _check(piv is not None, f"{tid}: vessel motion did not set itself up")
        _check("|sea" in str(vessel_motion.rig("vessel").get("fr_key", "")), f"{tid}: the rig does not follow the type")
        mo = vessel_motion.motion(scene)
        ctx.metric(f"rig build ({tid.lower()})", (time.perf_counter() - t0) * 1000, "ms")
        m = vcore.measure(mo, 120.0, 0.05)
        got[tid] = m
        _check(lo <= m["roll"] <= hi, f"{tid}: roll ±{m['roll']:.2f}° over 2 minutes, expected {lo}–{hi}°")
        sea = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
        rows = _json.loads(sea.data.materials[0].get("fr_waves", "[]")) if sea is not None else []
        _check(len(rows) == sea_core.N_SPEC, f"{tid}: {len(rows)} waves drawn – a swell was added to the type's sea")
    _check(got["HARBOUR"]["heave"] < 0.05, f"Harbour: heave ±{got['HARBOUR']['heave']:.2f} m – not lying still")
    _check(got["SEVERE_STORM"]["heave"] > got["NORTH_SEA"]["heave"] > got["HARBOUR"]["heave"],
           "the heave does not grow with the sea")
    for tid in got:
        ctx.metric(f"roll {tid.lower()}", got[tid]["roll"], "deg")
    # a 10 m boat in the harbour moves where the 124 m ship lies still (owner, 11 Dec 2026)
    sea_settings.apply_type(scene, "HARBOUR")
    s.vessel.length, s.vessel.beam = 10.0, 3.5
    small = vcore.measure(vessel_motion.motion(scene), 120.0, 0.05)
    _check(small["roll"] > 0.3, f"a 10 m boat in the harbour rolls only ±{small['roll']:.2f}°")
    sea_settings.apply_type(scene, "CUSTOM")
    return (f"Harbour ±{got['HARBOUR']['roll']:.2f}° (a 10 m boat ±{small['roll']:.1f}°), North Sea "
            f"±{got['NORTH_SEA']['roll']:.1f}°, severe storm beam sea ±{got['SEVERE_STORM']['roll']:.0f}° / heave "
            f"±{got['SEVERE_STORM']['heave']:.1f} m")


@line("scene.vessel_work", "Vessel at work: wake, waves, thruster jets", "0.2.127",
      what="A workboat with two azimuths and a bow thruster (test model) on the open sea: sailing ahead at 8 knots "
           "(a wake, the waves 19.5° each side, a bow wave), then pushed sideways (the azimuths steer round, white "
           "jets beside the hull); the propellers' keys after Build. Both rendered small (processor, draft): judge "
           "the white trail behind the stern and the jets streaming out on one side", order=1440)
def scene_vessel_work(ctx):
    import math

    import bpy

    from ...blender import animation, joints, vessel_work
    from ...core import vessel_work as vw_core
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


@line("scene.float", "Let it float: weights, waves, a crate let go", "0.2.657",
      what="The float test model on the open sea at Beaufort 4: how deep the buoy, the pallet and the crate lie and that the "
           "steel block sinks; Build of a 10 s film in which a davit lowers the crate and lets go after 4 s; the same Build "
           "again gives the same film; Stop puts everything back. One frame rendered small (processor, draft): judge that "
           "the buoy lies in the waves with a thin ring of foam and nothing hovers over the water", order=1442)
def scene_float(ctx):
    import numpy as np

    from ..checks import FLOAT
    from ...blender import animation, float_example as X, floaters
    from ...blender.tour_sets import float as tour_float
    scene = ctx.fresh(FLOAT)
    t0 = time.time()
    o = X.set_up(scene)
    _update()
    ctx.metric("set up (with the sea)", time.time() - t0, "s")
    said = tour_float._check_float(scene)
    obs = [o["buoy"], o["pallet"], o["crate"], o["block"]]
    rest = [np.array(ob.matrix_basis) for ob in obs]

    def places(frames):
        out = []
        for f in frames:
            scene.frame_set(f)
            out.append([np.array(ob.matrix_world) for ob in obs])
        return np.array(out)
    t0 = time.time()
    r = animation.bake(scene, o["animation"])
    ctx.metric("build", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"]))
    moved = tour_float._check_let_go(scene)
    cost = floaters.cost(scene)
    ctx.metric("size in the project", cost["bytes"] / 1000.0, "kB")
    frames = range(1, r["frames"], 31)
    first = places(frames)
    animation.bake(scene, o["animation"])
    _check(np.array_equal(first, places(frames)), "the same Build gave another film")
    X.camera(scene, "PC check afloat")
    scene.frame_set(170)
    _small_output(scene.fresing)
    _cpu_still(ctx, scene, "float", "Let it float: Beaufort 4 (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _check(all(np.allclose(np.array(ob.matrix_basis), m, atol=1e-5) for ob, m in zip(obs, rest)),
           "Stop did not put everything back")
    return f"{said}; {moved}"


@line("scene.jets", "Sprays water: a monitor, a spray bar, a cone, a burst pipe", "0.2.759",
      what="A water truck (test model) drives, its spray bar wets the road, the monitor on its tank swings over a container and "
           "shuts; the same picture comes from playing and from a jump. One small picture in the swing (processor, draft): judge "
           "a white, ragged arc of water that breaks up into drops and mist, and a dark, wet lane behind the truck", order=1442)
def scene_jets(ctx):
    import numpy as np

    from ..checks import JETS
    from ...blender import animation, jets, jets_example as X
    from ...blender.tour_sets import jets as tour_jets
    scene = ctx.fresh(JETS)
    t0 = time.time()
    o = X.set_up(scene)
    _update()
    ctx.metric("set up", time.time() - t0, "s")
    said = tour_jets._check_jets(scene)
    key = o["nozzles"]["monitor"]
    # one large jet alone, a picture in the view
    others = [it.key for it in jets.items(scene) if it.key != key]
    for k in others:
        jets.get(scene, k).on = False
    jets.get(scene, key).on = True
    jets.sync(scene)
    took = []
    for f in range(2, 14):
        scene.frame_set(f)
        took.append(jets.STATS["draw_ms"])
    ctx.metric("one large jet, a picture", min(took), "ms")
    jets.get(scene, key).on = False
    for k in others:
        jets.get(scene, k).on = True
    t0 = time.time()
    r = animation.bake(scene, o["animation"])
    ctx.metric("build", time.time() - t0, "s")
    _check(not r["warnings"], "; ".join(r["warnings"]))
    film = tour_jets._check_film(scene)

    def places():
        out = {}
        for ob in jets._drawn(scene):
            v = np.empty(3 * len(ob.data.vertices), np.float32)
            if len(v):
                ob.data.attributes["position"].data.foreach_get("vector", v)
            out[ob.name] = v
        return out
    for f in range(136, 141):
        scene.frame_set(f)
    played = places()
    scene.frame_set(20)
    scene.frame_set(140)
    jumped = places()
    _check(played.keys() == jumped.keys() and all(np.array_equal(played[k], jumped[k]) for k in played),
           "a jump gave another picture than playing")
    X.camera(scene, "PC check water")
    _small_output(scene.fresing)
    _cpu_still(ctx, scene, "jets", "Sprays water: a monitor over a container (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _check(not jets.built(scene), "Stop did not take the film of the water off")
    return f"{said}; {film}"


@line("scene.float_hits", "Let it float: a boat bumps into containers and rocks one", "0.2.676",
      what="A workboat (test model) sails at 9 knots through three floating containers: Build of a 14 s film; her bow pushes "
           "the first into the second, nothing lies more than 2 cm in anything, the third only rocks in her waves. "
           "One frame rendered small (processor, draft): judge that the bow "
           "touches the first container and neither lies in the other", order=1443)
def scene_float_hits(ctx):
    from ...blender import animation, build, float_example as X, floaters
    from ...blender.tour_sets import float as tour_float
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    o = X.set_up_bumps(scene, build.model_roots(scene)[0])
    _small_output(scene.fresing)                         # (first: another shape of picture moves the cameras)
    X.camera(scene, "PC check bumped", eye=(84.0, -33.0, 13.0), at=(56.0, -1.0, 0.0), lens=30.0)
    _update()
    t0 = time.time()
    r = animation.bake(scene, o["animation"])
    ctx.metric("build", time.time() - t0, "s")
    _check(not [w for w in r["warnings"] if "Container" in w], "; ".join(r["warnings"]))
    said = tour_float.check_bumps(scene)
    ctx.metric("size in the project", floaters.cost(scene)["bytes"] / 1000.0, "kB")
    scene.frame_set(120)
    _cpu_still(ctx, scene, "float_hits", "Let it float: a boat pushes containers aside (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    return said


@line("scene.ready_manoeuvres", "A ship comes alongside a quay by herself and turns on the spot", "0.2.757",
      what="4 Motion > Drive along a path > Ready manoeuvre…: the workboat test model comes alongside a plain quay, lies "
      "there without touching it, goes clear and turns round. Judge a boat close along the quay", order=1441)
def scene_ready_manoeuvres(ctx):
    import bpy
    from mathutils import Matrix, Vector

    from ...blender import animation, build, cameras, manoeuvres
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    root = build.model_roots(scene)[0]
    _small_output(scene.fresing)
    t0 = time.time()
    got = manoeuvres.set_up_test(scene, root)
    ctx.metric("plan two ready manoeuvres", time.time() - t0, "s")
    animation.bake(scene, got["animation"])
    r = manoeuvres.test_check(scene)
    ctx.metric("she lies off the quay", 100.0 * r["gap"], "cm")
    _check(0.0 < r["gap"] < 0.3, f"she lies {r['gap']:.2f} m off the quay")
    _check(abs(r["turned"] - 180.0) < 5.0, f"she turned {r['turned']:.0f}° instead of 180°")
    _check(not r["through"], "her line runs through " + ", ".join(r["through"]))
    cam = cameras.add_camera(scene, "ISO", 30.0, name="PC check quay")
    at, eye = Vector((95.0, -22.0, 6.0)), Vector((160.0, 40.0, 30.0))
    cam.matrix_world = Matrix.LocRotScale(eye, (at - eye).to_track_quat("-Z", "Y"), None)
    scene.camera = cam
    berth = manoeuvres.M.berths(manoeuvres.DR.read(got["drive"]))[0]
    tr = manoeuvres.DR.track_of(scene, got["drive"], animation.fps_of(got["animation"]))
    scene.frame_set(int(min(range(len(tr)), key=lambda i: abs(tr.x[i] - berth.x) + abs(tr.y[i] - berth.y))) + 10)
    bpy.context.view_layer.update()
    _cpu_still(ctx, scene, "ready_manoeuvres", "A workboat alongside a quay (processor, draft)", model_check=False)
    return f"{100 * r['gap']:.0f} cm off the quay, turned {r['turned']:.0f}°"


@line("scene.drive_ship", "A ship sails the way she is driven, her propellers and wake follow", "0.2.737",
      what="A workboat (test model) sails a line in a bend with a Drive step: Build of the film; she keeps within 0.8 m of the drive, both "
           "stern propellers turn, the wake is made for her speed. Then made keys drive her and everything goes back. One small picture "
           "(processor, draft): judge a curved white trail behind the boat", order=1444)
def scene_drive_ship(ctx):
    from ...blender import animation, build, drive_sea
    from ...blender.tour_sets import drive_sea as T
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    root = build.model_roots(scene)[0]
    a = drive_sea.set_up_test(scene, root)["animation"]
    _small_output(scene.fresing)
    from ...blender import float_example
    float_example.camera(scene, "PC check ship", eye=(-20.0, -45.0, 45.0), at=(85.0, 35.0, 0.0), lens=28.0)
    _update()
    t0 = time.time()
    r = animation.bake(scene, a)
    ctx.metric("build", time.time() - t0, "s")
    said = T.check_film(scene)
    scene.frame_set(max(int(r["frames"] * 0.75), 1))
    _cpu_still(ctx, scene, "drive_ship", "A ship in the bend she was driven through (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _update()
    return f"{said}; {T._check_live(scene)}"


@line("scene.wake", "The wake: live, through a stop, the Trail slider", "0.2.659",
      what="A workboat (test model) sails ahead at 10 knots and stops in the film: the water behind her keeps her trail "
           "(white, turquoise, a calm lane), her waves lie down after the stop, Trail works without a new Build, and a "
           "map that is gone from the cache folder is made again. One small picture just after the stop (processor, "
           "draft): judge a white-to-turquoise trail that no longer grows", order=1445)
def scene_wake(ctx):
    import bpy

    from ...blender import animation, vessel_work, wake
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    s = scene.fresing
    vessel_work.set_up_test_model(scene)
    s.weather.vessel_speed = 10.0
    _check(wake.shown(scene) == "straight", f"sailing ahead the water shows \"{wake.shown(scene)}\", not her live wake")
    anim = s.animations.add()
    anim.name, anim.tail = "PC check wake", 6.0
    blk = anim.blocks.add()
    blk.kind, blk.start, blk.duration, blk.vw_mode = "VESSEL", 6.0, 6.0, "STILL"
    t0 = time.time()
    r = animation.bake(scene, anim)
    ctx.metric("build with the wake's map", time.time() - t0, "s")
    _check(not [w for w in r["warnings"] if "wake" in w], "; ".join(r["warnings"]))
    _check(wake.shown(scene) == "map", "the film with a stop did not make the wake's map")
    maps = [i for i in bpy.data.images if i.get("fr_wake_map")]
    _check(maps and all(os.path.isfile(bpy.path.abspath(i.filepath)) for i in maps), "the wake's map is not in the cache folder")
    s.vessel_work.trail = 50.0
    _check(s.anim_baked and wake.shown(scene) == "map", "moving Trail took the built animation off")
    s.vessel_work.trail = 100.0
    scene.frame_set(scene.frame_end)
    _check(abs(float(scene[wake.PREFIX + "kn"])) < 1e-6, "after the stop her waves still follow a sailing vessel")
    t0 = time.time()
    scene.frame_set(scene.frame_start)
    scene.frame_set(scene.frame_end)
    ctx.metric("frame change", (time.time() - t0) / 2 * 1000, "ms")
    from mathutils import Matrix, Vector
    cam = bpy.data.objects.new("PC check wake", bpy.data.cameras.new("PC check wake"))
    scene.collection.objects.link(cam)
    at, look = Vector((-90.0, -45.0, 45.0)), Vector((-25.0, 0.0, 0.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.lens, cam.data.clip_end = 28.0, 5000.0
    scene.camera = cam
    _small_output(s)
    _cpu_still(ctx, scene, "wake_stop", "The wake after a stop (processor, draft)", model_check=False)
    animation.clear_keys(scene)
    _check(wake.shown(scene) == "straight", "Clear keys did not bring the live wake back")
    return "live, a stop, Trail and Clear keys all show the right water"


@line("scene.fast_boat", "A fast boat: bow up, the hollow behind her, 45 knots", "0.2.756",
      what="The workboat (test model) at a quarter of its size, a 10 m boat: at 6 knots she lies as before, at 25 knots she "
           "lifts her bow and leaves a hollow, a hump and white water behind her, at 45 knots the panel says that such a hull "
           "does not go that fast. One small picture at 25 knots (processor, draft): judge the hollow right behind the boat",
      order=1446)
def scene_fast_boat(ctx):
    import math

    import bpy
    from mathutils import Matrix, Vector

    from ...blender import build, vessel_motion, vessel_work, wake_fast
    scene = ctx.fresh(os.path.join(DATA, "test_thrusters.step"))
    s = scene.fresing
    root = build.model_roots(scene)[0]
    root.matrix_basis = Matrix.Scale(0.25, 4) @ root.matrix_basis
    bpy.context.view_layer.update()
    s.water_level, s.background, s.weather.bow = 1.0, "SEA", "POS_X"
    s.vessel_work.mode, s.weather.vessel_speed = "AHEAD", 6.0
    _check(wake_fast.boat(scene) is None and vessel_motion.rig("vessel") is None, "at 6 knots she is treated as a fast boat")
    t0 = time.time()
    s.weather.vessel_speed = 25.0
    bpy.context.view_layer.update()
    ctx.metric("Speed from 6 to 25 knots", time.time() - t0, "s")
    p = wake_fast.now(scene)
    up = math.degrees(math.asin(max(min((root.matrix_world.to_3x3().normalized() @ Vector((1.0, 0.0, 0.0))).z, 1.0), -1.0)))
    _check(up > 1.0 and abs(up - math.degrees(p.trim)) < 0.1, f"the bow is {up:.1f} degrees up, not {math.degrees(p.trim):.1f}")
    on = wake_fast._sea().modifiers[wake_fast.MOD]
    times = {}
    for show in (False, True):
        on.show_viewport = show
        t0 = time.time()
        for f in range(20, 32):
            scene.frame_set(f)
        times[show] = (time.time() - t0) / 12 * 1000
    ctx.metric("the hollow, per frame while playing", max(times[True] - times[False], 0.0), "ms")
    s.weather.vessel_speed = 45.0
    _check(any("Faster than" in w for w in wake_fast.words(scene)), "at 45 knots the panel does not say it is fast for her")
    s.weather.vessel_speed = 25.0
    lay = vessel_work.stored_layout(scene)
    o = wake_fast._origin(wake_fast._sea())
    mid = Vector((o.x + lay["mid"][0], o.y + lay["mid"][1], o.z))
    cam = bpy.data.objects.new("PC check fast boat", bpy.data.cameras.new("PC check fast boat"))
    scene.collection.objects.link(cam)
    at, look = mid + Vector((-27.0, -12.0, 9.0)), mid + Vector((-8.0, 0.0, 0.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.lens, cam.data.clip_end = 32.0, 5000.0
    scene.camera = cam
    _small_output(s)
    _cpu_still(ctx, scene, "fast_boat", "A 10 m boat at 25 knots (processor, draft)", model_check=False)
    s.weather.vessel_speed = 6.0
    _check(wake_fast._sea().modifiers.get(wake_fast.MOD) is None, "slow again, the hollow stayed")
    return f"bow up {up:.1f} degrees at 25 knots, a hollow of {p.depth:.1f} m, gone again at 6 knots"


@line("scene.moving_water", "Water that moves round parts", "0.2.674",
      what="A river with a pile and a rock in it and a wheel that drives through, all with Moves the water ticked, built "
           "and worked out: how high the water moves, how well it meets the river at its edge, the time per picture on "
           "the processor and – with a graphics card – on the card, and how far the two differ; rendered small "
           "(processor, draft): judge foam, drops and brown water at the wheel, the wet band on pile and rock, and no line "
           "round the moving water", order=2645)
def scene_moving_water(ctx):
    import bpy

    from ...blender import animation, moving_water as MW, moving_water_bench as MB
    scene = ctx.fresh(CRANE_A)
    d = MB.set_up(scene)
    info = animation.bake(scene, d["anim"])
    _check(not info["warnings"], "; ".join(info["warnings"]))
    text = MB.check(scene)
    ms, far, why = MB.compare(scene, 24)
    ctx.metric("moving_water.processor", ms[0], "ms")
    if len(ms) > 1:
        ctx.metric("moving_water.card", ms[1], "ms")
        _check(far < 60.0, f"the graphics card's water stands {far:.0f} mm off the processor's")
        text += (f"; per picture: processor {ms[0]:.0f} ms, graphics card {ms[1]:.0f} ms, at most {far:.1f} mm apart after "
                 f"24 pictures")
    else:
        text += f"; per picture: processor {ms[0]:.0f} ms, no graphics card used ({why})"
    MB.camera(scene)
    scene.frame_set(80)
    MW.sync(scene)
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    _cpu_still(ctx, scene, "moving_water", "Water round a pile, a rock and a wheel", False)
    return text


@line("scene.moving_water_hulls", "A barge that moors moves the water", "0.2.756",
      what="A river with a quay and a plain barge that comes up it, turns and moors, built and worked out: her hull as one "
           "body, the window that goes along with her, the wave before her bow, how well the water meets the river at its edge, the "
           "time per picture; rendered small (processor, draft): judge her wake, and no line round the moving water", order=2646)
def scene_moving_water_hulls(ctx):
    import bpy

    from ...blender import animation, moving_water as MW, moving_water_harbour as MH
    scene = ctx.fresh(CRANE_A)
    d = MH.set_up(scene)
    info = animation.bake(scene, d["anim"])
    _check(not info["warnings"], "; ".join(info["warnings"]))
    text = MH.check(scene)
    a = MW.runtime(scene).areas[0]
    first = max(a.film.kept)                            # (what is worked out already costs nothing)
    a.film.work(first)
    t0 = time.perf_counter()
    a.film.work(first + 24)
    ms = (time.perf_counter() - t0) / 24 * 1000
    ctx.metric("moving_water.hull", ms, "ms")
    text += f"; {ms:.0f} ms per picture ({'graphics card' if a.patch.CARD else 'processor'})"
    MH.camera(scene)
    scene.frame_set(320)
    MW.sync(scene)
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    _cpu_still(ctx, scene, "moving_water_hulls", "A barge in a river", False)
    return text


@line("scene.hall", "Surroundings: CNC hall", "0.2.12", what="The crane in the CNC hall (Simple), rendered small", order=1450)
def scene_hall(ctx):
    from ...blender import surroundings
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    s.background = "CNC"
    _check(surroundings.root_object() is not None, "the hall was not built")
    _small_output(s)
    info = _cpu_still(ctx, scene, "hall", "CNC hall (processor, draft)", model_check=False)
    return f"rendered in {info['seconds']} s"


@line("scene.bg_workshop", "Surroundings: workshop with overhead crane", "0.2.651",
      what="Task 0639a: the test mill, Background on Workshop with overhead crane: a hall of the Surroundings maker made "
           "round it (its floor at the mill's lowest point), a crane whose hook comes 2 m over the mill, the end door "
           "open, Lift and move from the door to over the mill; rendered small (processor, draft); then another "
           "background: the hall, its crane and doors are gone and the mill never moved", order=1453)
def scene_bg_workshop(ctx):
    from ...blender import bg_workshop, maker_cranes, maker_workshop, workshop_crane
    scene = ctx.fresh(MILL)
    s = scene.fresing
    at = [tuple(r.matrix_world.translation) for r in maker_workshop.machine_roots(scene)]
    n = len(s.joints), len(s.lead_motions)
    t0 = time.perf_counter()
    s.background = bg_workshop.KIND
    ctx.metric("pick the workshop", time.perf_counter() - t0, "s")
    bg_workshop.set_up_test(scene)
    told = bg_workshop.check_test(scene)
    _check(at == [tuple(r.matrix_world.translation) for r in maker_workshop.machine_roots(scene)], "the mill moved")
    root = next(iter(maker_cranes.roots(scene).values()))
    lm = s.lead_motions[-1]
    lm.position = 100.0
    _update()
    hook, want = workshop_crane.hook_point(scene, root), maker_cranes.lift_points(scene, "k1")[1]
    _check((hook - want).length < 0.02, "Lift and move does not end over the mill")
    lm.position = bg_workshop.VIEW_AT
    _update()
    _small_output(s, 640, 360)
    info = _cpu_still(ctx, scene, "bg_workshop", "The mill in a workshop: a yellow overhead crane, red welding curtains, a "
                      "steel rack, benches (processor, draft)", model_check=False)
    t0 = time.perf_counter()
    s.background = "COLOR"
    ctx.metric("pick another background", time.perf_counter() - t0, "s")
    _check(not maker_workshop.has_workshop(scene) and not maker_cranes.roots(scene), "the hall or its crane stayed")
    _check((len(s.joints), len(s.lead_motions)) == n, "joints or a lead motion of the hall stayed")
    return f"{told}; rendered in {info['seconds']} s"


@line("scene.bg_workshop_small", "Surroundings: small workshop", "0.2.759",
      what="Task 0639d: the test mill, Background on Workshop with overhead crane, Size on Small workshop: a close room "
           "with a bench wall and a light crane whose hook comes 0.5 m over the mill, the door open; rendered small "
           "(processor, draft); then Size: Crane hall and back: the same number of joints and objects as before; the mill "
           "made four times as big gets the hall, with the words that say so", order=1454)
def scene_bg_workshop_small(ctx):
    import bpy

    from ...blender import bg_workshop, maker_cranes, maker_workshop
    from ...core import bg_workshop as core
    from ...core import bg_workshop_small as small
    scene = ctx.fresh(MILL)
    s = scene.fresing
    s.env_detail = "SIMPLE"
    t0 = time.perf_counter()
    bg_workshop.set_up_small(scene)
    ctx.metric("pick the small workshop", time.perf_counter() - t0, "s")
    told = bg_workshop.check_test(scene)
    _small_output(s, 640, 360)
    info = _cpu_still(ctx, scene, "bg_workshop_small", "The mill in a small workshop: a workbench, a red cabinet, a shelf and "
                      "a yellow light crane under the roof (processor, draft)", model_check=False)

    def count():
        return len(s.joints), len(s.lead_motions), len(maker_cranes.roots(scene)), len(maker_workshop.objects(scene))
    was = count()
    s.env_workshop_size = "HALL"
    _check(core.record(maker_workshop.get(scene))["size"] == "HALL", "Size: Crane hall did not make the hall")
    bg_workshop.check_test(scene)
    s.env_workshop_size = "SMALL"
    _check(count() == was, f"Size there and back left something behind ({was} -> {count()})")
    for r in maker_workshop.machine_roots(scene):
        r.scale = (4.0, 4.0, 4.0)
    _update()
    bpy.ops.fresing.env_place()
    _check(core.record(maker_workshop.get(scene))["size"] == "HALL" and small.NEEDS_HALL in bg_workshop.line(scene),
           "a machine too big for the small workshop did not get the hall")
    return f"{told}; rendered in {info['seconds']} s"


@line("scene.hall_floor", "Halls: a floor that is worked on, the warehouse from bay copies", "0.2.475",
      what="The crane in the warehouse (Detailed), Floor on Used (task 0637): the used floor's own material on the "
           "floor, the racks as copies of a few bay meshes, the build time, rendered small (processor, draft); then "
           "Floor: Clean gives the floor of before", order=1455)
def scene_hall_floor(ctx):
    from ...blender import surroundings
    from ...core import floor_wear
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing

    def names():
        return {m.name for ob in surroundings._objects(scene) if ob[surroundings.TAG] == "floor"
                for m in ob.data.materials if m is not None}

    _check(s.env_floor == "USED", "a new project's Floor is not on Used")
    s.env_detail = "DETAILED"
    t0 = time.time()
    s.background = "WAREHOUSE"
    _check(surroundings.root_object() is not None, "the hall was not built")
    ctx.metric("build the warehouse (Detailed, the first time)", time.time() - t0, "s")
    worn = surroundings.MAT_PREFIX + floor_wear.USED["floor_concrete"]
    _check(worn in names(), f"the used floor's material is not on the floor: {sorted(names())}")
    racks = [ob for ob in surroundings._objects(scene) if ": rack " in ob.name]
    meshes = {ob.data.name for ob in racks}
    _check(len(racks) > 20, f"only {len(racks)} rack pieces stand in the warehouse")
    _check(len(meshes) <= 11, f"the racks have {len(meshes)} meshes: they are not copies of a few bays")
    _small_output(s)
    info = _cpu_still(ctx, scene, "hall_floor", "Warehouse, Floor: Used (processor, draft)", model_check=False)
    kept = {ob.as_pointer() for ob in surroundings._objects(scene)}
    s.env_floor = "CLEAN"
    t0 = time.time()
    _check(surroundings.MAT_PREFIX + "floor_concrete" in names() and worn not in names(),
           f"Floor: Clean does not give the clean floor: {sorted(names())}")
    _check({ob.as_pointer() for ob in surroundings._objects(scene)} == kept,
           "Floor: Clean built the hall again (task 0702: only its floor's look is swapped)")
    s.env_floor = "USED"
    ctx.metric("build the warehouse again (Floor: Used)", time.time() - t0, "s")
    _check(worn in names(), "back on Used the floor stays clean")
    return f"{len(racks)} rack pieces from {len(meshes)} meshes; render {info['seconds']} s"


@line("scene.showroom", "Surroundings: an exhibition stand in the brand kit's colours", "0.2.657",
      what="The crane on the exhibition stand (task 0643): the three styles built, the kit's logo on the wall, the counter "
           "with a person, rendered small (processor, draft); back on Solid colour nothing of the stand is left", order=1456)
def scene_showroom(ctx):
    from ...blender import showroom_looks, surroundings
    from ...core import brand
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing

    def names():
        return {ob.name.split(": ")[-1].split(".")[0] for ob in surroundings._objects(scene)}

    s.env_detail = "SIMPLE"
    t0 = time.time()
    s.background = "SHOWROOM"
    ctx.metric("build the exhibition stand (the first time)", time.time() - t0, "s")
    _check({"back", "side", "floor", "logo", "contact"} <= names(), f"a part of the stand is missing: {sorted(names())}")
    s.env_stand_kit = brand.SHIPPED_NAME
    _check(showroom_looks.kit(scene).name == brand.SHIPPED_NAME, "the picked brand kit is not on the stand")
    _check("person" not in names(), "Things around is off, but a person stands there")
    s.env_stand_things = True
    s.env_stand_style = "WOOD"
    _check("person" in names() and any(n.startswith("plant") for n in names()), "no person or no plants on the wooden stand")
    s.env_stand_style = "DARK"
    _check(not any(n.startswith("plant") for n in names()), "the wooden stand's plants stand on the dark one too")
    _small_output(s)
    info = _cpu_still(ctx, scene, "showroom", "Exhibition stand, dark (processor, draft)", model_check=False)
    s.background = "COLOR"
    _check(not surroundings._objects(scene), "the stand is still there with Solid colour")
    return f"three styles, kit '{brand.SHIPPED_NAME}'; render {info['seconds']} s"


@line("scene.outdoor_look", "Outdoors: open ground, a real ship, a quay in use", "0.2.625",
      what="The crane under Sky, on the Vessel deck and on the Quayside with Look: Real (task 0638): the ground reaches "
           "the horizon and goes on round the machine, the ship has a bow, a vessel lies at the quay; each rendered "
           "small (processor, draft); Things around at 0 % takes the fence and the vehicles away (task 0815); then Look: "
           "Plain gives the shapes of before", order=1457)
def scene_outdoor_look(ctx):
    from ...blender import surroundings
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _small_output(s)
    said = []
    for bg, kind, title in (("SKY", "GROUND", "Sky"), ("DECK", "DECK", "Vessel deck"), ("QUAY", "QUAY", "Quayside")):
        t0 = time.time()
        s.background = bg
        ctx.metric(f"build {title} (Real)", time.time() - t0, "s")
        _check(s.env_look == "REAL", f"a new project's Look is not on Real under {title}")
        root = surroundings.root_object()
        _check(root is not None and root["fr_kind"] == kind, f"{title}: nothing was built")
        names = {m.name[len(surroundings.MAT_PREFIX):] for ob in surroundings._objects(scene)
                 for m in ob.data.materials if m is not None}
        want = {"SKY": "open_ground", "DECK": "hull_sea", "QUAY": "quay_used"}[bg]
        _check(want in names, f"{title}: '{want}' is not there: {sorted(names)}")
        info = _cpu_still(ctx, scene, f"outdoor_{bg.lower()}", f"{title}, Look: Real (processor, draft)", model_check=False)
        said.append(f"{title} {info['seconds']} s")
    wire = surroundings.MAT_PREFIX + "fence_wire"                 # task 0815: Things around
    for amount, there in ((0, False), (60, True)):
        s.env_things = amount
        names = {m.name for ob in surroundings._objects(scene) for m in ob.data.materials if m is not None}
        _check((wire in names) == there, f"Things around at {amount} %: the fence is {'missing' if there else 'still there'}")
    s.env_look = "PLAIN"
    names = {m.name for ob in surroundings._objects(scene) for m in ob.data.materials if m is not None}
    _check(surroundings.MAT_PREFIX + "quay_used" not in names, "Look: Plain still shows the used quay")
    s.background = "SKY"
    _check(not list(surroundings._objects(scene)), "Look: Plain still has a ground under the sky")
    return "renders: " + ", ".join(said)


@line("scene.ship_setup", "Ship: eight paints, other set-ups, Random, the company's colours", "0.2.661",
      what="The crane on the Vessel deck (task 0837b): every ready scheme paints the ship in place; the house aft with a helideck, a "
           "crane and 110 m builds another ship; Random twice gives two ships and keeps the locked paint; the company "
           "scheme takes the brand kit's colours and logo; one rendered small (processor, draft)", order=1458)
def scene_ship_setup(ctx):
    import bpy

    from ...blender import cameras, ship, surroundings, video
    from ...core import brand, ship_setup as SS
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _small_output(s)
    s.background = "DECK"
    _check(s.env_look == "REAL", "a new project's Look is not on Real")
    obs = {ob.name: ob.data.as_pointer() for ob in surroundings._objects(scene)}
    t0 = time.time()
    for scheme, _n, label, colours, _tip in SS.SCHEMES[1:]:
        s.ship.scheme = scheme
        ob = next(o for o in surroundings._objects(scene) if "fr_ship_hull" in o)
        _check(all(abs(a - b) < 1e-3 for a, b in zip(ob["fr_ship_hull"], colours["hull"])), f"{label}: the hull has another colour")
    ctx.metric("paint her in a ready scheme", (time.time() - t0) / 7, "s")
    _check({o.name: o.data.as_pointer() for o in surroundings._objects(scene)} == obs, "a new paint built the ship again")
    ship.apply(scene, SS.from_data({"house_at": "AFT", "helideck": True, "crane_n": "ONE", "length": 110.0}))
    _check(abs(ship.length_now(scene) - 110.0) < 0.5, f"asked for 110 m, she is {ship.length_now(scene):.0f} m")
    names = {m.name[len(surroundings.MAT_PREFIX):] for o in surroundings._objects(scene) for m in o.data.materials if m is not None}
    _check({"ship_heli", "ship_crane"} <= names, "the helideck or the crane is missing")
    s.ship.keep_paint = True
    seen = {ship.text_of(s)}
    for seed in (5, 6):
        _check(bpy.ops.fresing.ship_random(seed=seed) == {"FINISHED"}, "Random did not work")
        seen.add(ship.text_of(s))
    _check(len(seen) == 3 and s.ship.scheme == "BLUE", "Random gave the same ship again or changed the locked paint")
    s.brand_color1, s.brand_color2 = (0.004, 0.16, 0.16), (0.80, 0.26, 0.01)
    s.brand_logo = os.path.join(video.brand_dir(), brand.SHIPPED_LOGO_REVERSED)
    s.ship.scheme = "COMPANY"
    _check(s.ship.logo and any(o.name.startswith("FR ship logo") for o in surroundings._objects(scene)), "the logo is not on her side")
    cam = cameras.add_camera(scene, "ISO", 35.0, "Ship")
    scene.camera = cam
    ship.aim(scene, cam, 55.0, 15.0, 1.1)
    info = _cpu_still(ctx, scene, "ship_company", "The company's ship (processor, draft)", model_check=False)
    return f"8 schemes, 4 set-ups; render {info['seconds']} s"


@line("scene.props", "Props for scale and people in detail", "0.2.124",
      what="Every prop beside the crane and three people in other poses and clothes (task 0155): all on the floor, "
           "detailed near the camera and light far away, rendered small (processor, draft)", order=1460)
def scene_props(ctx):
    import bpy

    from ...blender import cameras, props_scale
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


@line("scene.close_up", "Things beside the machine from near", "0.2.755",
      what="A tool trolley 1.5 m from the camera (task 0918): the picture shows its fine shape, the 3D view "
           "stays simple, nothing of it stays in the project; made, then rendered small (processor, draft)", order=1470)
def scene_close_up(ctx):
    from ...blender import close_props, close_up, props_scale
    from ...blender import surroundings as sur
    scene = ctx.fresh(CRANE_A)
    ob = sur.add_prop(scene, "TOOL_TROLLEY")
    ob.location = (12.0, 0.0, ob.location.z)
    close_props.camera_near(scene, ob, "PC check from near")
    words = close_props.check_near(scene)
    t0 = time.time()
    close_up.still(scene, (1920, 1080))
    ctx.metric("make the fine shape", time.time() - t0, "s")
    close_up.drop()
    ob.fresing_detail = "CLOSE"                        # (a small picture alone would not ask for it)
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "close_up", "A tool trolley from near (processor, draft)", model_check=False)
    _check(not close_up.forms(), "the fine shapes stayed after the picture")
    _check(props_scale.visible_level(ob) != "LIGHT", "the trolley shows its light version from near")
    return f"{words}; render {info['seconds']} s"


@line("people.walk", "People walk, carry and meet", "0.2.128",
      what="Two people beside the crane (task 0157): Anna walks in with a toolbox, puts it down, they shake hands "
           "and talk. Build, feet on the floor without sliding, the box on the floor, the frame time with them, a "
           "small render (processor, draft)", order=1480)
def people_walk(ctx):
    import bpy

    from ...blender import animation, cameras, people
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


@line("scene.looks", "Light looks", "0.2.17", what="All five light looks apply; Product studio rendered small", order=1490)
def scene_looks(ctx):
    import bpy

    from ...core import studio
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
           "camera is left behind", order=1500)
def scene_render_view(ctx):
    import bpy
    import numpy as np

    from ...blender import ops_render_view, render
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
           "shape), keeps that choice for the next time and leaves the Picture's settings as they were", order=1510)
def scene_render_view_window(ctx):
    import bpy

    from ...blender import ops_render_view, render_view_settings as rvs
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


@line("scene.views", "Camera views", "0.2.17", what="Every one-click view frames the whole model", order=1520)
def scene_views(ctx):
    import bpy
    import numpy as np

    from ...blender import build, cameras, render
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


@line("scene.camera_names", "Cameras: a useful name, renamed in the list, every place follows", "0.2.597",
      what="A camera aimed at the crane is called 'Camera N – <unit>'; renamed in the camera list, the render queue "
           "and the restore camera follow", order=1525)
def scene_camera_names(ctx):
    import bpy

    from ...blender import build, cameras
    from mathutils import Matrix, Vector
    scene = ctx.fresh(CRANE_A)
    part = max(build.iter_parts(scene), key=lambda o: o.dimensions.length)
    centre = part.matrix_world @ (sum((Vector(c) for c in part.bound_box), Vector()) / 8)
    eye = centre + Vector((6.0, -8.0, 4.0))
    rot = (centre - eye).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()
    seen = cameras.looked_at(bpy.context, Matrix.Translation(eye) @ rot)
    _check(seen, "a view straight at the crane named nothing")
    name = cameras.new_name(scene, seen)
    _check(name.startswith("Camera ") and name.endswith(cameras.NAME_DASH + seen), f"new camera called '{name}'")
    cam = cameras.add_camera(scene, "SIDE", name=name)
    s = scene.fresing
    job = s.queue.add()
    job.camera = cam.name
    s.anim_restore_camera = cam.name
    cam.fresing_camera_name = "Side for the brochure"
    _check(cam.name == "Side for the brochure", f"the rename gave '{cam.name}'")
    _check(job.camera == cam.name and s.anim_restore_camera == cam.name, "the queue or the restore camera kept the old name")
    s.queue.remove(len(s.queue) - 1)
    return f"'{name}' → '{cam.name}'"


@line("scene.shots", "Propose three shots: rules kept over the whole motion", "0.2.615",
      what="Propose three shots on the test crane with its boom going up in an animation: three cameras in the list, "
           "every rule of a good picture kept, the whole motion inside the first two pictures, no two alike; Three "
           "others changes them, a renamed one stays; the first one rendered with the boom up", order=1527)
def scene_shots(ctx):
    import numpy as np

    import bpy

    from ...blender import animation, cameras, joints, shot_proposals as SP
    from ...core import shot_rules as R
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    SP.forget()
    boom = _boom_joint(scene)
    a = s.animations.add()
    a.name = "Boom up"
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.use_from, b.to_angle = "JOINT", boom.name, 2.0, False, math.radians(60)
    animation.bake(scene, a)
    try:
        t0 = time.perf_counter()
        _check(bpy.ops.fresing.propose_shots() == {"FINISHED"}, "Propose three shots did not run")
        seconds = time.perf_counter() - t0
        cams = SP.proposals(scene)
        _check(len(cams) == 3, f"{len(cams)} proposed cameras instead of three")
        points, read = SP.motion_points(scene)
        _check(read == "animation", "the built animation was not read")
        views, fills = [], []
        for c in cams:
            shot, model = SP.shot_of(c)
            at = (points.min(axis=0) + points.max(axis=0)) / 2.0
            bad = R.check(shot, model)
            if shot.kind == "detail":
                at = np.array(cameras.focus_marker(c).matrix_world.translation)
            else:
                got = SP.shares(scene, c, points)
                bad += R.check_framing(got)
                fills.append(max(got[:2]))
            _check(not bad, f"'{c.name}' breaks a rule: {'; '.join(bad)}")
            views.append(SP.view_of(c, at))
        _check(all(R.differ(views[i], views[j]) for i, j in ((0, 1), (0, 2), (1, 2))), "two of the shots look alike")
        hero = next(c for c in cams if SP.shot_of(c)[0].kind == "hero")
        hero.fresing_camera_name = "Kept"
        _check(bpy.ops.fresing.propose_shots(others=True) == {"FINISHED"}, "Three others did not run")
        _check("Kept" in bpy.data.objects and len(SP.proposals(scene)) == 3, "Three others did not keep the renamed one")
        scene.camera = bpy.data.objects["Kept"]
        scene.frame_set(scene.frame_end)
        _small_output(s)
        _cpu_still(ctx, scene, "shots", "The first proposed shot with the boom up: nothing cut off")
    finally:
        SP.forget()
    return f"three shots in {seconds:.1f} s; the motion fills " + " and ".join(f"{100 * f:.0f} %" for f in fills)


@line("scene.shots_film", "The proposed shots cut in the film", "0.2.649",
      what="The enclosed test mill's film – doors, table, spindle, and back – with Use these in the film: the whole "
           "machine first, close while the spindle moves (it is in the picture then, not behind a door), then from the "
           "side; a film with Camera steps is not changed without asking; the close shot rendered with the doors open",
      order=1528)
def scene_shots_film(ctx):
    import bpy

    from ...blender import animation, shot_proposals as SP
    from ...blender.tour_sets import film_shots as F
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    F.set_up(scene)
    _check(bpy.ops.fresing.lead_and_back() == {"FINISHED"}, "And back again added nothing")
    a = scene.fresing.animations[F.FILM_ANIM]
    SP.forget()
    try:
        t0 = time.perf_counter()
        SP.propose(scene)
        seconds = time.perf_counter() - t0
        _check(bpy.ops.fresing.shots_to_film() == {"FINISHED"}, "Use these in the film did not run")
        n = len(a.blocks)
        try:
            again = bpy.ops.fresing.shots_to_film()
        except RuntimeError:
            again = {"CANCELLED"}
        _check(again == {"CANCELLED"} and len(a.blocks) == n, "a film with Camera steps was changed without asking")
        animation.bake(scene, a)
        words = F._check_cuts(scene)
        scene.frame_set(1 + round(6.0 * int(a.fps)))
        _small_output(scene.fresing)
        _cpu_still(ctx, scene, "shots_film", "The film at 6 s: the close shot sees the spindle between the open doors")
    finally:
        SP.forget()
    return f"three shots in {seconds:.1f} s; {words}"


@line("scene.format_fit", "A new picture shape keeps the model in the picture", "0.2.330",
      what="Social story 9:16 after a 16:9 camera view: the camera moves back so the whole crane is in the picture; "
           "a saved scene's Use says its picture size and weather", order=1530)
def scene_format_fit(ctx):
    import bpy

    from ...blender import cameras, states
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


@line("scene.saved_sea", "A saved scene keeps the sea", "0.2.676",
      what="A shallow Tropical sea and a deep North Sea saved as two scenes: Use brings each back whole, with its ocean "
           "floor and cut-away", order=1535)
def scene_saved_sea(ctx):
    from ...blender import states, world
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    seas = {"Shallow": ("TROPICAL", 12.0, True, "ROCK", 7), "Deep": ("NORTH_SEA", 40.0, False, "MUD", 1)}
    kept = {}
    for name, (kind, depth, cut, floor, shuffle) in seas.items():
        s.live_update = False
        s.background, s.sea.type = "SEA", kind
        s.sea_depth, s.sea_cutaway, s.sea_floor = depth, cut, True
        s.sea_floor_kind, s.sea_floor_shuffle = floor, shuffle
        s.live_update = True
        world.apply(scene, s)
        states.save_shot(scene, name)
        kept[name] = states.sea_data(s)
    for name in seas:
        told = states.apply_shot(scene, name)
        now = states.sea_data(s)
        off = [k for k in kept[name] if now[k] != kept[name][k]]
        _check(not off, f"'{name}' did not bring back: {', '.join(off)}")
        _check(not any("sea" in w for w in told), f"'{name}' says: {told}")
    return "ocean type, depth, cut-away and ocean floor came back in both scenes"


@line("scene.blur", "Background blur + sharp spot", "0.2.17", what="Blur on, a sharp spot on the trolley", order=1540)
def scene_blur(ctx):
    from ...blender import cameras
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
      what="One-click turntable; its time test renders two frames in the background queue", order=1550)
def scene_turntable(ctx):
    from ...blender import turntable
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


@line("camera.path", "Camera rides along a part and flies a path", "0.2.62",
      what="The crane's boom turns up while the trolley runs out; the camera rides on the boom for 2 s, then flies a "
           "path round the crane keeping the trolley in the middle. Its error numbers are measured; six frames are "
           "rendered small (processor, draft) as a contact sheet", order=1560)
def camera_path(ctx):
    from mathutils import Vector

    from ...blender import animation, joints, render, tour
    from .. import core, runner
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


@line("camera.moves", "Ready-made camera moves", "0.2.664",
      what="The crane's boom goes up while the camera pushes in on the trolley, goes round the crane and rises over it: the "
           "machine in the picture, the camera above the floor. Then each of the moves is picked by name on the built "
           "film: the camera follows at once, without a Build. The picture tiles are there, and a move added at the playhead "
           "goes in", order=1565)
def camera_moves_line(ctx):
    from ...blender import animation, camera_moves, tour
    from ...core import camera_moves as cm
    import bpy
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.MOVES_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    tour.camera_moves_film(scene, a)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_camera_moves(scene)
    b = next(x for x in a.blocks if x.kind == camera_moves.KIND and x.mv_kind == "ORBIT")
    b.duration_typed = 4.0                         # (a length of its own: the film stays as long as it is)
    animation.resolve_times(a)
    animation.bake(scene, a)
    slowest = 0.0
    for move in cm.KINDS:
        t0 = time.time()
        camera_moves.choose(scene, a, b, move)
        slowest = max(slowest, time.time() - t0)
        _check(b.mv_kind == move and not animation.is_stale(scene), f"{cm.KINDS[move].label}: the film asks for a Build")
    ctx.metric("follow", slowest * 1000, "ms")
    from ...blender import ops_camera_moves
    for move in cm.KINDS:
        ops_camera_moves.tile(move)
        _check(tuple(ops_camera_moves._ICONS[0][move].image_size) == (180, 180), f"no picture for {cm.KINDS[move].label}")
    n = len(a.blocks)
    scene.frame_set(animation.frame_of(a, animation.length_seconds(a)))
    bpy.ops.fresing.camera_move_add(move="CRANE_DOWN", part="")
    _check(len(a.blocks) == n + 1 and a.blocks[a.blocks_index].mv_kind == "CRANE_DOWN", "the + menu's move did not go in")
    return note + f"; {len(cm.KINDS)} moves picked, the camera followed in {slowest * 1000:.0f} ms at most"


@line("camera.more_moves", "Fly over, focus pull, follow and shake", "0.2.695",
      what="The camera flies over the crane, changes the sharpness from the trolley to the pedestal, and goes along with the "
           "boom, a little late and hand-held, while that goes up: never in the crane or under the floor, no swing, sharp on the "
           "right part. Two pictures show the change of sharpness", order=1567)
def camera_more_moves_line(ctx):
    from ...blender import animation, render, tour
    from .. import core, runner
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    tour._boom_joint(scene)
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.MORE_MOVES_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    steps_ = tour.camera_more_moves_film(scene, a)
    info = animation.bake(scene, a)
    _check(not info["warnings"], "; ".join(info["warnings"][:2]))
    note = tour._check_more_moves(scene)
    b = steps_[1]
    frames = [animation.frame_of(a, b.start) + 1, animation.frame_of(a, animation.block_end(b)) - 1]
    _small_output(s)
    s.use_gpu = False
    pics = []
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(ctx.work, f"focus_{f:03d}.png")
        render.render_still(scene, s, "draft", filepath=path)
        pics.append(runner.read_pixels(path))
        bad = core.picture_problems(pics[-1], True)
        _check(not bad, f"frame {f} is {'; '.join(bad)}")
    ctx.picture_pixels(core.contact_sheet(pics, cols=2), "camera_focus_pull", "Focus pull: the trolley sharp, then the pedestal",
                       width=760, settings=f"frames {', '.join(str(f) for f in frames)} (processor, draft)")
    return note


@line("camera.curve", "The camera path as a curve you drag", "0.2.388",
      what="The crane's boom turns up while the camera flies a path round it; after Build a point of the path is "
           "moved as a drag in Edit in the view moves it: the camera follows at once, without a Build. Then a built "
           "Orbit step of a whole turn is made a curve (Make it a curve): a closed loop with no gap, flown smoothly "
           "round", order=1570)
def camera_curve(ctx):
    import numpy as np
    from mathutils import Vector

    from ...blender import animation, camera_path, tour
    from ...core import camera_path as P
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
    next(b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH").enabled = False   # (``fly`` again)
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
    mid = (before.min(axis=0) + before.max(axis=0)) / 2           # task 0854d: the orbit is still round as a curve
    far = np.linalg.norm(after - mid, axis=1)
    out = float(np.abs(far / np.linalg.norm(before[0] - mid) - 1.0).max()) * 100
    _check(out < 0.5, f"the orbit made a curve is {out:.1f} % out of round")
    return (f"{note}; Make it a curve: a closed loop through {n} points within {worst * 1000:.0f} mm of the orbit, "
            f"{out:.2f} % out of round")


@line("scene.sales", "Sales in one click: brochure picture, RAL scheme, each weather, job cards", "0.2.443",
      requires=("import.crane",),
      what="Task 0517: Brochure picture 'Morning mist' sets the weather and a camera that shows the whole crane, and its "
           "picture renders; a paint scheme made from typed RAL numbers keeps the project's colours; 'Queue a picture in "
           "each weather' puts one picture per ticked weather into the queue without changing the project; the job "
           "cards and the Use box of a saved scene answer", order=1830)
def scene_sales(ctx):
    import json

    import bpy

    from ...blender import cameras, queue, sales, states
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


@line("place.move", "Place: a model moved 1 m and turned 90° builds the same motion; the boom moved 100 mm takes its "
      "joint along; Back to the CAD place", "0.2.219",
      what="On the test crane with the crane lesson's joints, cylinder and animation: the whole crane moved 1 m along X "
           "and turned 90° builds the same motion, moved; the boom subassembly moved 100 mm up takes its joint's axis "
           "along and keeps it through Build; Back to the CAD place puts both back; the fields read the move", order=1980)
def place_move(ctx):
    import math
    import time

    import bpy
    from mathutils import Matrix

    from ...blender import animation, build, joints, lesson, ops_place, place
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
    j = joints.find(scene, "Boom")                      # (a move may change the joint list)
    o1, _d = joints.axis_world(j)
    _check(abs((o1 - o0).z - 0.1) < 1e-5, f"the boom's joint did not go along: {(o1 - o0).z * 1000:.2f} mm")
    animation.bake(scene, a)
    animation.clear_keys(scene)
    _update()
    j = joints.find(scene, "Boom")
    _check(abs((joints.axis_world(j)[0] - o0).z - 0.1) < 1e-5, "Build lost the boom's new place")
    place.back_to_cad(scene, [boom])
    _update()
    j = joints.find(scene, "Boom")
    _check((joints.axis_world(j)[0] - o0).length < 1e-5, "Back to the CAD place did not put the joint back")
    return "crane moved 1 m + 90°: same motion; boom +100 mm: joint along, kept by Build; back again"


@line("place.ground_drag", "Place: Drag over the ground – the crane leans with the hillside, an IBC tank stays upright, "
      "one step back, the time of a mouse step", "0.2.629",
      what="The test crane on a made-up terrain: dragged off its pad onto the slope it stands on it leaning (Follow the "
           "ground), an IBC tank beside it upright; neither sinks nor floats (looked at afresh, corner by corner); 60 "
           "mouse steps timed; saved and opened again both stand where they were; rendered small (processor, draft): "
           "judge the crane leaning with the slope, the tank straight with a gap under one end", order=1985)
def place_ground_drag(ctx):
    import math

    import bpy
    import numpy as np

    from ...blender import build, ground_drag as D, render, surroundings
    scene = ctx.fresh(CRANE_A, quality="draft")
    _check(hasattr(bpy.ops.fresing, "ground_drag"), "Place's button Drag over the ground is missing")
    got = D.set_up_test(scene)
    crane, box = build.model_roots(scene)[0], surroundings.props(scene)[0]
    lean = got["crane"].stand.leans
    _check(8.0 < lean < 15.0, f"the crane leans {lean:.1f}° on the slope, not about 11°")
    _check(got["tank"].stand.leans < 0.01, "the tank leans: it must stay upright")

    def look(sc):
        for name, ob in (("crane", build.model_roots(sc)[0]), ("tank", surroundings.props(sc)[0])):
            sink, gap = D.stands(sc, ob)
            _check(sink < 0.002 and gap < 0.005, f"the {name} sinks {sink * 1000:.1f} mm or floats {gap * 1000:.1f} mm")
    look(scene)
    before = {o.name: np.array(o.matrix_world) for o in (crane, box)}
    for what, ob, real in (("model", crane, False), ("prop", box, None)):
        dr = D.Drag(scene, [ob], real=real)
        for i in range(60):
            a = math.radians(6.0 * i)
            dr.put(-28.0 + 8.0 * math.cos(a), -30.0 + 8.0 * math.sin(a), None, True)
        dr.put_back()
        ctx.metric(f"ground.{what}_step", 1000.0 * float(np.median(dr.times)), "ms")
        ctx.metric(f"ground.{what}_step_max", 1000.0 * max(dr.times), "ms")
    _update()
    _check(all(np.abs(np.array(scene.objects[n].matrix_world) - m).max() < 1e-5 for n, m in before.items()),
           "a drag that was put back moved something")
    blend = os.path.join(ctx.work, "ground_drag.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(all(np.abs(np.array(scene.objects[n].matrix_world) - m).max() < 1e-5 for n, m in before.items()),
           "the crane or the tank stands elsewhere after saving and opening the project")
    look(scene)
    D.test_camera(scene, "PC check hillside")
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "ground_drag.png")
    render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "ground_drag", "The crane and an IBC tank on a hillside (processor, draft)", model_check=False)
    return f"the crane leans {lean:.1f}° with the slope, the tank stands straight; both stay after saving"


@line("place.copy", "Copy and paste: the crane copied with its joints and cylinder, both move by themselves",
      "0.2.227",
      what="On the test crane with the crane lesson's set-up: Copy + Paste makes 'TEST.CRANE (2)' beside it with joints "
           "'Boom (2)', 'Trolley (2)' and its own cylinder, shapes shared; the copy's boom moves without the original's; "
           "Build plays; the boom alone copied is a model of its own whose cylinder is left out (the window says so); "
           "Remove of the copy leaves the original whole", order=1990)
def place_copy(ctx):
    import math
    import time

    import bpy

    from ...blender import animation, build, copy, joints, lesson, remove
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
           "copy's sheaves follow the copy's rope; paying out the copy's rope leaves the original's where it is", order=2000)
def place_copy_cable(ctx):
    import time

    import numpy as np

    from ...blender import build, copy, joints, paths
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
           "bring with 'Beside what is there' lands beside", order=2010)
def place_from_project(ctx):
    import time

    import bpy
    import numpy as np

    from ...blender import build, copy, joints, paths, place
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
           "of the clipboard file is left behind", order=2020)
def place_paste_across(ctx):
    import time

    import bpy
    import numpy as np

    from ...blender import build, clip_file, copy, joints, paths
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
           "removed – no joint, cylinder, label, step or object of it left", order=2030)
def place_remove(ctx):
    import time

    import bpy

    from ...blender import animation, build, lesson, remove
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
    # (the lesson's camera flight stays: its camera is still there, task 0856b)
    _check(not any(b.kind != "CAMERA" for a in s.animations for b in a.blocks), "an animation step of the crane is left")
    return "trolley: its joint went, the rest builds; crane: nothing left"


@line("make.parts_list", "Parts list (CSV)", "0.2.430",
      what="Make > Parts list (CSV)… on the crane: every placed part counted once, read back with Python's csv module; "
           "the PC's list separator; rows, parts and seconds", order=2550)
def make_parts_list(ctx):
    import csv

    import bpy

    from ...blender import build
    from ...blender import parts_list as pl
    from ...core import csv_out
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


@line("make.instructions", "Assembly instructions (PDF)", "0.2.482",
      what="Make > Assembly instructions (PDF)… on the spindle unit's Realistic take-apart: 7 steps (step 6 the cover "
           "with its four screws), a small picture per step on the processor, the PDF read back (pages, pictures, "
           "the steps' titles), the project as it was before; a picture of step 6", order=2555)
def make_instructions(ctx):
    import bpy

    from ...blender import instructions
    from ..checks import SEQUENCE
    scene = ctx.fresh(SEQUENCE)
    _check(hasattr(bpy.ops.fresing, "instructions"), "the button Assembly instructions (PDF)… is missing")
    unit = _ob(scene, "SPINDLE.UNIT")
    _check(bpy.ops.fresing.xv_new() == {"FINISHED"}, "a new exploded view could not be made")
    v = scene.fresing.exploded_views[scene.fresing.exploded_views_index]
    v.target, v.kind = unit.get("fr_uid"), "REALISTIC"
    if scene.camera is None:
        from ...blender import cameras
        cameras.add_camera(scene, "ISO")
    before = {o.name: (o.matrix_basis.copy(), o.hide_render) for o in scene.objects}
    cam = scene.camera
    t0 = time.time()
    path = instructions.make(scene, {"view": v.name, "quality": "draft", "scale": 0.4, "samples": 16},
                             os.path.join(ctx.work, "instructions"))
    seconds = time.time() - t0
    last = instructions.LAST
    _check(last["steps"] == 7, f"{last['steps']} steps, not 7: {last['titles']}")
    _check(last["titles"][5] == "Fit COVER and fasten", f"step 6 is '{last['titles'][5]}'")
    data = open(path, "rb").read()
    pages = data.count(b"/Type /Page ")
    _check(pages == 8, f"the PDF has {pages} pages, not 8")
    _check(data.count(b"/Subtype /Image") == 8, "the PDF does not hold 8 pictures")
    _check(len(last["balloons"].get(6, [])) == 2, f"step 6 has balloons {last['balloons'].get(6)}")
    moved = [n for n, (m, h) in before.items() if n in scene.objects
             and (scene.objects[n].hide_render != h or any(abs(x - y) > 1e-6 for r1, r2 in zip(scene.objects[n].matrix_basis, m) for x, y in zip(r1, r2)))]
    _check(not moved and scene.camera == cam, f"not put back: {moved[:5]}, camera {scene.camera and scene.camera.name}")
    ctx.picture(os.path.join(last["folder"], "step 06.png"), "instructions_step6",
                "Assembly instructions: step 6 (the cover and its screws just off their places)")
    ctx.metric("instructions.pictures", last["pictures"])
    ctx.metric("instructions.seconds", seconds, "s")
    return f"7 steps, 8 pages, {last['pictures']} pictures in {seconds:.1f} s; everything put back"


@line("scene.overhead_crane", "Overhead crane made by the app", "0.2.465",
      what="A 10 t double-girder overhead crane is made over the test mill: three slide joints with limits, the "
           "lead motion Lift and move brings the hook from one side of the machine to the other, the rope reaches "
           "the hook block at every step, a change of span and height keeps the same objects and joints; a picture", order=2560)
def overhead_crane(ctx):
    import time

    import bpy

    from ...blender import cameras, joints, render
    from ...blender import workshop_crane as wc
    from ...core import workshop_crane as core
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


@line("scene.load_swings", "A crane's load swings when it stops", "0.2.686",
      what="An overhead crane runs over the test mill and stops: its hook swings on (Lively up to 8°, Calm up to 3°, "
           "None not at all), the falls of rope lean with it and stay on the block's sheaves; a picture of the "
           "widest swing", order=2561)
def load_swings(ctx):
    import time

    import numpy as np

    from ...blender import animation, cameras, render, swing
    from ...blender import workshop_crane as wc
    scene = ctx.fresh(MILL)
    s = scene.fresing
    root, _lm, pick, place = wc.set_up_example(scene)
    hoist = wc.joint(scene, root, "hoist")
    _check(hoist.swing == "CALM", f"a new crane's Load swings is '{hoist.swing}', not Calm")
    a = s.animations.add()
    a.name, a.fps = "Swing", "25"
    from ...blender.tour_sets.workshop_crane import swing_film
    swing_film(scene, root, pick, place, a)
    widest, f = {}, 1
    for style, most in (("NONE", 0.0), ("CALM", 3.2), ("LIVELY", 8.5)):
        wc.joint(scene, root, "hoist").swing = style
        t0 = time.perf_counter()
        animation.bake(scene, a)
        seconds = time.perf_counter() - t0
        angle = np.degrees(swing.LAST[0]["angle"]) if swing.LAST else np.zeros(1)
        widest[style], f = float(angle.max()), int(np.argmax(angle)) + 1
        _check(widest[style] <= most, f"{style.capitalize()}: the load swings out by {widest[style]:.1f}°, more than "
               f"{most:.1f}°")
    _check(1.0 < widest["CALM"] < widest["LIVELY"], f"the swings do not differ: {widest}")
    scene.frame_set(f)
    _update()
    low, axis = wc.rope_reach(root)
    _check(abs(low - axis) < 0.003, f"the leaning rope ends {abs(low - axis) * 1000:.1f} mm from the block's sheaves")
    scene.camera = cameras.add_camera(scene, "FRONT", 35.0, "PC check load swings")
    _small_output(s, 640, 360)
    s.use_gpu = False
    path = os.path.join(ctx.work, "load_swings.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "load_swings", "The overhead crane over the mill, its hook and rope leaning to one side")
    ctx.metric("load_swings.build", seconds, "s")
    return f"None 0°, Calm {widest['CALM']:.1f}°, Lively {widest['LIVELY']:.1f}°; the rope on its sheaves"


@line("maker.plan", "Surroundings maker: a floor plan under the floor (PDF and DXF)", "0.2.458",
      what="Fresing > Surroundings maker…, Workshop, Plan: a made-up hall of 40.3 x 22.3 m loaded as a PDF page (the "
           "bundled PDF reader) and as a DXF (layers ticked), each scaled by two clicks on its long wall and a typed "
           "40.3 m, put round the test mill and shown in the picture; rendered small from above (processor, draft): "
           "judge the hall's thin dark walls, the column grid and the door's arc on the floor round the mill", order=2570)
def maker_plan(ctx):
    import bpy

    from ...blender import cameras, maker_plan as M, render
    from ...core import plan as P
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


@line("maker.workshop", "Surroundings maker: a workshop round the mill, from the plan's layers", "0.2.486",
      what="Fresing > Surroundings maker…, Workshop, More: the made-up hall's DXF under the test mill, its walls from the "
           "layer A-WALL (pitched roof, eaves 7 m), the roller door from A-DOOR, high-bay lamps, Detail Full, the mill "
           "placed in the room's middle; a corner moved and back, the room's eaves changed; rendered small from outside "
           "and inside (processor, draft): judge four walls with a roof, the door's opening in the front wall, the mill "
           "inside under lamps", order=2575)
def maker_workshop(ctx):
    import bpy

    from ...blender import maker_workshop as M, render
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_draw"), "the Workshop tab's Draw walls is missing")
    t0 = time.perf_counter()
    r = M.set_up_test(scene, ctx.work)
    made = time.perf_counter() - t0
    note = M.check_test(scene)
    ws = M.get(scene)
    nid = sorted(ws.nodes)[0]
    x, y = ws.nodes[nid]
    t0 = time.perf_counter()
    M.move_corner(scene, nid, x + 1.0, y + 0.5)
    bpy.context.view_layer.update()
    moved = time.perf_counter() - t0
    M.move_corner(scene, nid, x, y)
    rid = M.get(scene).rooms[0].id
    t0 = time.perf_counter()
    M.set_room(scene, rid, eaves=8.0)
    bpy.context.view_layer.update()
    eaves = time.perf_counter() - t0
    M.set_room(scene, rid, eaves=M.TEST_EAVES)
    M.check_test(scene)
    for key, v in (("walls_from_layer", r["walls"]), ("doors_from_layer", r["doors"]), ("set_up", made),
                   ("corner_move", moved), ("room_eaves", eaves)):
        ctx.metric(f"maker_workshop.{key}", v, "s")
    outside, inside = M.test_cameras(scene)
    _small_output(s)
    s.use_gpu = False
    secs = 0.0
    for cam, name, words in ((outside, "maker_workshop", "The workshop round the test mill from outside"),
                             (inside, "maker_workshop_inside", "Inside the workshop: the mill under the lamps")):
        scene.camera = cam
        path = os.path.join(ctx.work, name + ".png")
        info = render.render_still(scene, s, "draft", filepath=path)
        secs += float(info["seconds"])
        ctx.picture(path, name, words + " (processor, draft)", model_check=False)
    return (f"{note}; made in {made:.2f} s, a corner moved in {moved:.3f} s, the eaves in {eaves:.3f} s; render "
            f"{secs:.0f} s")



@line("maker.looks", "Surroundings maker: workshop looks that are real – cladding, brick, roofs, floors, weather",
      "0.2.529",
      what="Fresing > Surroundings maker…, Workshop, More: the made-up hall round the test mill with the standard looks "
           "(grey-white sandwich panels RAL 9002 on a concrete plinth, anthracite trapezoid roof RAL 7016, concrete "
           "floor); every face wears a look, not a plain colour; one wall's Outside set to Brick and back, the roof's "
           "colour to RAL 5010 and back, Weather Old and back – none builds a mesh again; rendered small from the "
           "front-left corner with the looks and with plain colours (processor, draft): judge the panels' joints, "
           "the corner flashing, the plinth and the roof's edge; the looks may cost at most 1.3 x the plain render",
      order=2576)
def maker_looks(ctx):
    import bpy

    from ...blender import maker_workshop as M, render, ui_maker_looks as L
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_look"), "the Workshop tab's look rows are missing")
    M.set_up_test(scene, ctx.work)
    note = L.check_test(scene)
    ws = M.get(scene)
    wid = ws.walls[0].id
    rid = ws.rooms[0].id
    meshes = {n: ob.data.name for n, ob in M.objects(scene).items()}
    times = {}
    for key, row, ident, value in (("wall_brick", "wall", wid, "brick"), ("wall_back", "wall", wid, ""),
                                   ("roof_colour", "roof", rid, "trapezoid RAL 5010"), ("roof_back", "roof", rid, "")):
        t0 = time.perf_counter()
        L.set_choice(scene, row, ident, value)
        _update()
        times[key] = time.perf_counter() - t0
    for weather in ("old", "used"):
        t0 = time.perf_counter()
        L.set_weather(scene, weather)
        _update()
        times["weather_" + weather] = time.perf_counter() - t0
    now = {n: ob.data.name for n, ob in M.objects(scene).items() if n in meshes}
    _check(all(now[n] == meshes[n] for n in now), "a look change made a part's mesh again")
    note = L.check_test(scene)
    for key, v in times.items():
        ctx.metric(f"maker_looks.{key}", v, "s")
    _small_output(s)
    s.use_gpu = False
    scene.camera = L.corner_camera(scene)
    path = os.path.join(ctx.work, "maker_looks.png")
    looks_s = float(render.render_still(scene, s, "draft", filepath=path)["seconds"])
    ctx.picture(path, "maker_looks", "The workshop's corner with its looks (processor, draft)", model_check=False)
    swapped = _plain_looks(scene)
    try:
        plain_s = float(render.render_still(scene, s, "draft", filepath=os.path.join(ctx.work, "maker_plain.png"))
                        ["seconds"])
    finally:
        for me, i, m in swapped:
            me.materials[i] = m
    ratio = looks_s / max(plain_s, 1e-3)
    ctx.metric("maker_looks.render_x_plain", ratio, "x")
    return (f"{note}; Brick on a wall {times['wall_brick']:.2f} s, Weather Old {times['weather_old']:.2f} s; render "
            f"{looks_s:.1f} s with the looks, {plain_s:.1f} s plain ({ratio:.2f} x)")


@line("maker.crane", "Surroundings maker: an overhead crane that follows the workshop", "0.2.622",
      what="Fresing > Surroundings maker…, Workshop, More, 6 Cranes: Add crane in the made-up hall round the test mill – "
           "10 t with two girders by the hall's size, on brackets, as wide and high as fits; its capacity changed to "
           "16 t and back, the hall's eaves raised 1 m: the rail goes up 1 m, the same joints stay, Lift and "
           "move is made again; it goes from the roller door to over the mill; rendered small from inside (processor, draft): judge the bridge across "
           "the hall on its rails, the hook hanging over the mill, the lamps above the crane", order=2579)
def maker_crane(ctx):
    import bpy

    from ...blender import maker_cranes as MC, maker_workshop as M, render, workshop_crane as WC
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_crane_add"), "the Workshop tab's Add crane is missing")
    M.set_up_test(scene, ctx.work)
    r = MC.set_up_test(scene, ctx.work)
    note = MC.check_test(scene)
    cid = r["crane"]
    root = MC.roots(scene)[cid]
    joints_of = lambda: [WC.joint(scene, MC.roots(scene)[cid], k).name for k in ("bridge", "trolley", "hoist")]  # noqa: E731
    names, rail = joints_of(), WC.crane_of(root).rail_z
    for tons in (16.0, 10.0):
        MC.set_crane(scene, cid, 0, capacity_t=tons)
        _check(WC.crane_of(MC.roots(scene)[cid]).capacity_t == tons, f"the crane did not become a {tons:g} t crane")
    rid = M.get(scene).rooms[0].id
    t0 = time.perf_counter()
    M.set_room(scene, rid, eaves=M.TEST_EAVES + 1.0)
    bpy.context.view_layer.update()
    followed = time.perf_counter() - t0
    up = WC.crane_of(MC.roots(scene)[cid]).rail_z - rail
    _check(abs(up - 1.0) < 0.01, f"the eaves went up 1 m, the crane's rail {up:.2f} m")
    _check(MC.roots(scene)[cid] == root and joints_of() == names, "the crane lost its joints when the hall changed")
    lms = scene.fresing.lead_motions                             # task 0834b: Lift and move is made again by itself
    lms[-1].position = 100.0
    bpy.context.view_layer.update()
    off = (WC.hook_point(scene, root) - MC.lift_points(scene, cid)[1]).length
    lms[-1].position = 0.0
    _check(len(lms) == 1 and off < 0.01, f"the hall changed and Lift and move ends {off:.2f} m from its place over the mill")
    M.set_room(scene, rid, eaves=M.TEST_EAVES)
    MC.check_test(scene)
    ctx.metric("maker_crane.add", r["added"], "s")
    ctx.metric("maker_crane.eaves", followed, "s")
    _small_output(s)
    s.use_gpu = False
    r["lead_motion"].position = 100.0
    scene.camera = MC.test_camera(scene)
    _update()
    path = os.path.join(ctx.work, "maker_crane.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_crane", "The workshop's overhead crane over the mill (processor, draft)", model_check=False)
    return (f"{note}; added in {r['added']:.2f} s, the eaves + 1 m took it along in {followed:.2f} s; render "
            f"{info['seconds']} s")


@line("maker.jibs", "Surroundings maker: jib and gantry cranes in the workshop", "0.2.696",
      what="Fresing > Surroundings maker…, Workshop, More, 6 Cranes: a made-up hall round the test mill with a pillar jib, a "
           "wall jib, a gantry and a semi-gantry; each stands clear and has its Lift and move; the pillar jib is moved 1 m, "
           "the wall jib along its wall, the gantry's span changed – the same joints stay; rendered small from under the roof "
           "(processor, draft): judge four yellow cranes, an arm on a pillar beside the mill, an arm on the wall, a gantry on "
           "two floor rails, one with a leg on the back wall's side", order=2580)
def maker_jibs(ctx):
    import bpy

    from ...blender import maker_cranes as MC, maker_workshop as M, render, workshop_crane as WC
    from ...core import workshop_stands as S
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_crane_place"), "the Workshop tab's Add crane has no clicks for a jib or gantry")
    t0 = time.perf_counter()
    got = MC.set_up_kinds(scene)
    made = time.perf_counter() - t0
    note = MC.check_kinds(scene)
    names = {k: [WC.joint(scene, MC.roots(scene)[c], j).name for j in ("bridge", "trolley", "hoist")]
             for k, (c, _lm) in got.items()}
    at = {k: MC.roots(scene)[c].matrix_world.translation.copy() for k, (c, _lm) in got.items()}
    e = next(x for x in M.get(scene).cranes if x["id"] == got["JIB_PILLAR"][0])
    t0 = time.perf_counter()
    MC.set_place(scene, e["id"], y=e["y"] + 1.0)
    moved = time.perf_counter() - t0
    e = next(x for x in M.get(scene).cranes if x["id"] == got["JIB_WALL"][0])
    MC.set_place(scene, e["id"], at=e["at"] + 0.5)
    MC.set_crane(scene, got["GANTRY"][0], 0, span=6.0)
    bpy.context.view_layer.update()
    for kind, far in (("JIB_PILLAR", 1.0), ("JIB_WALL", 0.5), ("GANTRY", 0.0)):
        cid = got[kind][0]
        root = MC.roots(scene)[cid]
        way = (root.matrix_world.translation - at[kind]).length
        _check(abs(way - far) < 0.01, f"the {MC.KIND_NAMES[kind].lower()} went {way:.2f} m, not {far:g} m")
        _check([WC.joint(scene, root, j).name for j in ("bridge", "trolley", "hoist")] == names[kind],
               f"the {MC.KIND_NAMES[kind].lower()} lost its joints")
    _check(abs(WC.crane_of(MC.roots(scene)[got["GANTRY"][0]]).span - 6.0) < 1e-3, "the gantry's span did not change")
    MC.check_kinds(scene)
    _check(all(S.is_stand(x) for x in M.get(scene).cranes), "a crane lost its kind")
    ctx.metric("maker_jibs.make", made, "s")
    ctx.metric("maker_jibs.move", moved, "s")
    _small_output(s)
    s.use_gpu = False
    for _c, lm in got.values():
        next(m for m in s.lead_motions if m.name == lm.name).position = 50.0
    scene.camera = MC.kinds_camera(scene)
    _update()
    path = os.path.join(ctx.work, "maker_jibs.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_jibs", "Jib and gantry cranes in a hall (processor, draft)", model_check=False)
    return f"{note}; made in {made:.2f} s, one moved in {moved:.2f} s; render {info['seconds']} s"


@line("maker.small_cranes", "Surroundings maker: a light crane in a garage, and the other small cranes", "0.2.703",
      what="Fresing > Surroundings maker…, Workshop, More, 6 Cranes: a garage round the test mill, too low for an overhead "
           "crane; Add crane hangs a light crane under its roof with its Lift and move; the roof raised 1 m takes it along, "
           "the same joints stay; then the single track, both on their own frame and the gantry on castors are put down in turn; "
           "the garage rendered small (processor, draft): judge a yellow bridge under the roof between two grey tracks, "
           "its hook over the mill", order=2580)
def maker_small_cranes(ctx):
    import bpy

    from ...blender import maker_cranes as MC, maker_workshop as M, render, workshop_crane as WC
    from ...core import workshop as W
    scene = ctx.fresh(MILL)
    s = scene.fresing
    got = MC.set_up_garage(scene)
    note, cid = MC.check_garage(scene), got["crane"]
    root = MC.roots(scene)[cid]
    names = [WC.joint(scene, root, j).name for j in ("bridge", "trolley", "hoist")]
    _small_output(s)
    s.use_gpu = False
    got["lead_motion"].position = 60.0
    scene.camera = MC.garage_camera(scene)
    _update()
    path = os.path.join(ctx.work, "maker_small_cranes.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_small_cranes", "A light crane in a garage (processor, draft)", model_check=False)
    was = WC.crane_of(root).height
    ws = M.copy(scene)
    ws.rooms[0].eaves += 1.0
    M.rebuild(scene, ws, set(W.parts(ws)))
    root = MC.roots(scene)[cid]
    _check(WC.crane_of(root).height > was + 0.8, "the light crane did not go up with the roof")
    _check([WC.joint(scene, root, j).name for j in ("bridge", "trolley", "hoist")] == names, "it lost its joints")
    MC.remove(scene, cid)
    x, y = (sum(p[i] for p in ws.nodes.values()) / len(ws.nodes) for i in (0, 1))
    said = []
    for kind, supports in (("MONORAIL", ""), ("LIGHT", "COLUMNS"), ("MONORAIL", "COLUMNS"), ("GANTRY_CASTORS", "")):
        if kind == "MONORAIL" and not supports:
            cid = MC.add_small(scene, ws.rooms[0].id, kind)
        else:
            cid = MC.add_stand(scene, kind, {"x": x, "y": y, "turn": 0.0}, **({"supports": supports} if supports else {}))
        p = next(q for q in MC.placed(scene) if q.id == cid)
        _check(p.made and cid in MC.roots(scene), f"{p.crane.name}: " + "; ".join(q.sentence() for q in p.problems))
        said.append(p.crane.name.lower())
        MC.remove(scene, cid)
    bpy.context.view_layer.update()
    ctx.metric("maker_small_cranes.add", got["added"], "s")
    return f"{note}; added in {got['added']:.2f} s; also put down: {', '.join(said)}; render {info['seconds']} s"


@line("maker.presets", "Surroundings maker: a ready-made hall, saved, used again and saved as an environment", "0.2.625",
      what="Fresing > Surroundings maker…, Workshop: the ready-made Assembly hall round the test mill (Simple, Start from "
           "A preset); Save as my workshop… into a test folder and used again in the same project (More, step 10): the "
           "same rooms and doors; Save as environment… into a test folder: one collection with a light under every lamp, "
           "the project left as it was; the hall rendered small from inside (processor, draft): judge a large hall with "
           "columns along its walls, the mill in the middle under rows of lamps", order=2581)
def maker_presets(ctx):
    import bpy

    from ...blender import locations, maker_presets as MP, maker_workshop as M, render
    from ...core import workshop_presets as P
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_environment_save"), "the Workshop tab's Save as environment is missing")
    entry = next(e for e in MP.presets() if e.key == "builtin:ASSEMBLY")
    t0 = time.perf_counter()
    MP.use(scene, MP.load(entry, scene), how="replace", where="model")
    made = time.perf_counter() - t0
    first = P.summary(M.get(scene))
    _check(len(M.get(scene).rooms) == 1, "the assembly hall is not one room")
    t0 = time.perf_counter()
    path = MP.save(scene, "PC check hall", ctx.work)
    saved_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    MP.use(scene, P.read(path), how="replace", where="model")
    used = time.perf_counter() - t0
    back = P.summary(M.get(scene))
    _check(dict(back, name="") == dict(first, name=""), f"the saved hall did not come back the same: {first} / {back}")
    folder = os.path.join(ctx.work, "Environments")
    os.makedirs(folder, exist_ok=True)
    was = [dict(m) for m in locations.mine_list("environments")]
    locations.state()["mine"]["environments"] = [{"path": folder, "on": True, "ready": False}]
    locations.made(folder)
    try:
        count = (len(bpy.data.objects), len(bpy.data.collections))
        env, _note = MP.save_environment(scene, "PC check hall")
        _check(os.path.isfile(env), "the environment's file was not written")
        _check((len(bpy.data.objects), len(bpy.data.collections)) == count, "Save as environment left things behind")
    finally:
        locations.state()["mine"]["environments"] = was
    env_s = MP.LAST["environment"]
    for key, v in (("make", made), ("save", saved_s), ("use", used), ("environment", env_s)):
        ctx.metric(f"maker_presets.{key}", v, "s")
    _outside, inside = M.test_cameras(scene)
    _small_output(s)
    s.use_gpu = False
    scene.camera = inside
    path = os.path.join(ctx.work, "maker_presets.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_presets", "The ready-made assembly hall round the test mill (processor, draft)",
                model_check=False)
    return (f"{P.line(first, M._show)}; made in {made:.2f} s, saved in {saved_s:.2f} s, used in {used:.2f} s, as an "
            f"environment in {env_s:.2f} s; render {info['seconds']} s")


@line("maker.generate", "Surroundings maker: Generate… makes a workshop of each kind round the mill; Again, Back, a number",
      "0.2.671",
      what="Fresing > Surroundings maker…, Workshop, Simple, Generate…: each of the seven kinds round the test mill, then a "
           "machine shop with number 217, Again five times, Only the looks, Only the things, Back, and 217 typed again: the "
           "same workshop, the mill never moved; rendered small from inside (processor, draft): judge a machine shop with "
           "the mill on its free floor", order=2597)
def maker_generate(ctx):
    import bpy

    from ...blender import maker_workshop as M, ops_maker_generate as O, render
    from ...core import workshop as W, workshop_gen as G, workshop_kinds as K
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "ws_generate"), "the Workshop tab's Generate is missing")
    root = M.machine_roots(scene)[0]
    stood = root.matrix_world.copy()
    made = []
    for kind in K.ORDER:
        O.forget()
        O.pick_kind(kind)
        O.FORM["size"] = "S"
        t0 = time.perf_counter()
        O.generate(scene, "1")
        bpy.context.view_layer.update()
        made.append(time.perf_counter() - t0)
        h = O.hall(scene)
        _check(h is not None and h.rec["kind"] == kind, f"Generate did not make a {K.table()[kind]['words']}")
    O.set_up_test(scene)
    first = W.to_data(M.get(scene))
    again = []
    for _ in range(5):
        t0 = time.perf_counter()
        O.again(scene)
        bpy.context.view_layer.update()
        again.append(time.perf_counter() - t0)
    _check(G.number_text(O.hall(scene).rec) == "222", "Again did not count on from 217 to 222")
    O.again(scene, "looks")
    O.again(scene, "things")
    O.back(scene)
    O.back(scene)
    _check(G.number_text(O.hall(scene).rec) == "222", "Back did not bring the workshop from before")
    O.generate(scene, "217")
    _check(W.to_data(M.get(scene))["walls"] == first["walls"], "number 217 did not make the same walls again")
    words = O.check_test(scene)
    _check((root.matrix_world.translation - stood.translation).length < 1e-6, "the mill moved")
    _outside, inside = M.test_cameras(scene)
    scene.camera = inside
    _small_output(s)
    s.use_gpu = False
    path = os.path.join(ctx.work, "maker_generate.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_generate", "A generated machine shop, number 217, round the test mill (processor, draft)",
                model_check=False)
    ctx.metric("a workshop generated (slowest of 7 kinds)", max(made), "s")
    return (f"{words}; each kind made in at most {max(made):.2f} s, Again in at most {max(again):.2f} s; render "
            f"{info['seconds']} s")


def _yard_ground():
    """A grey yard round the made-up hall, 1 cm under its floor, for one outside picture."""
    import bpy

    mesh = bpy.data.meshes.new("PC check yard")
    mesh.from_pydata([(x, y, -0.012) for x, y in ((-300, -300), (300, -300), (300, 300), (-300, 300))], [],
                     [(0, 1, 2, 3)])
    mat = bpy.data.materials.new("PC check yard")
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.16, 0.16, 0.155, 1.0)
    shader.inputs["Roughness"].default_value = 0.9
    mesh.materials.append(mat)
    ob = bpy.data.objects.new("PC check yard", mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _drop_yard_ground(ob) -> None:
    import bpy

    mesh = ob.data
    mats = list(mesh.materials)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(mesh)
    for mat in mats:
        bpy.data.materials.remove(mat)


@line("maker.roofs", "Surroundings maker: the four roofs – flat, pitched, mono-pitch, saw-tooth – and their roof steel",
      "0.2.633",
      what="Fresing > Surroundings maker…, Workshop, More, 3 Rooms: the made-up hall round the test mill with a flat "
           "roof on trusses, a pitched and a mono-pitch roof on rafters and a saw-tooth roof on rafters; each rendered "
           "small from outside and inside (processor, draft): judge the roof's shape, the saw-tooth's glass and the "
           "steel under the roof", order=2583)
def maker_roofs(ctx):
    from ...blender import maker_workshop as M, render
    scene = ctx.fresh(MILL)
    s = scene.fresing
    M.set_up_test(scene, ctx.work)
    _small_output(s)
    s.use_gpu = False
    times = []
    for roof, steel, words in (("flat", "trusses", "Flat roof on trusses"), ("pitched", "rafters", "Pitched roof on "
                               "rafters"), ("mono", "rafters", "Mono-pitch roof on rafters"),
                               ("sawtooth", "rafters", "Saw-tooth roof on rafters")):
        t0 = time.perf_counter()
        M.set_up_w4(scene, roof=roof, steel=steel)
        _update()
        times.append(time.perf_counter() - t0)
        M.check_w4(scene, roof=roof, steel=steel)
        for view, where in (("out_back" if roof == "sawtooth" else "out", "outside"), ("in", "inside")):
            if where == "outside":   # a sky and a ground, else the hall hangs in the air over its small shadow floor
                s.background_color, s.lighting, s.sun_elevation, s.floor = (0.36, 0.47, 0.62), "SKY", 38.0, "NONE"
                s.exposure = -0.4
                ground = _yard_ground()
            else:
                s.background_color, s.lighting, s.floor, s.exposure = (1.0, 1.0, 1.0), "STUDIO", "SHADOW", -1.2
            scene.camera = M.w4_camera(scene, view, f"PC check {roof} {where}")
            path = os.path.join(ctx.work, f"maker_roof_{roof}_{where}.png")
            render.render_still(scene, s, "draft", filepath=path)
            ctx.picture(path, f"maker_roof_{roof}_{where}", f"{words}, {where} (processor, draft)", model_check=False)
            if where == "outside":
                _drop_yard_ground(ground)
        s.exposure = 0.0
        ctx.metric(f"maker_roofs.{roof}", times[-1], "s")
    return f"4 roofs, each with its steel; the slowest change took {max(times):.2f} s"


@line("maker.mezzanine", "Surroundings maker: a mezzanine with a stair, and floor markings", "0.2.633",
      what="Fresing > Surroundings maker…, Workshop, More, 7 Mezzanines and 8 Floor markings: in the made-up hall "
           "round the test mill Add along a wall makes a mezzanine with its stair, its deck height changed and timed; "
           "a walkway, a zone and a hatched area painted on the floor; rendered small (processor, draft): judge the "
           "posts, the yellow rails, the stair and the paint", order=2584)
def maker_mezzanine(ctx):
    import bpy

    from ...blender import maker_workshop as M, render
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(all(hasattr(bpy.ops.fresing, n) for n in ("ws_mezzanine", "ws_stair", "ws_marking", "ws_mezz_add")),
           "the Workshop tab's mezzanine or marking tools are missing")
    M.set_up_test(scene, ctx.work)
    t0 = time.perf_counter()
    M.set_up_w4(scene, mezzanine=True)
    _update()
    added = time.perf_counter() - t0
    mid = M.get(scene).mezzanines[0]["id"]
    deck = M.get(scene).mezzanines[0]["deck"]
    t0 = time.perf_counter()
    M.set_mezzanine(scene, mid, deck=deck - 0.3)
    _update()
    changed = time.perf_counter() - t0
    M.set_mezzanine(scene, mid, deck=deck)
    M.set_up_w4(scene, mezzanine=True, markings=True)
    note = M.check_w4(scene, mezzanine=True, markings=True)
    ctx.metric("maker_mezzanine.add", added, "s")
    ctx.metric("maker_mezzanine.change", changed, "s")
    _small_output(s)
    s.use_gpu = False
    s.exposure = -1.2
    for view, words in (("mezzanine", "The mezzanine with its stair"), ("markings", "The floor markings")):
        scene.camera = M.w4_camera(scene, view, f"PC check {view}")
        path = os.path.join(ctx.work, f"maker_{view}.png")
        render.render_still(scene, s, "draft", filepath=path)
        ctx.picture(path, f"maker_{view}", words + " (processor, draft)", model_check=False)
    s.exposure = 0.0
    return f"{note}; added in {added:.2f} s, the deck height changed in {changed:.2f} s"


def _plain_looks(scene) -> list:
    """Every look of the workshop that the camera-ray gate dresses (not glass, roof lights, the lamps' glow) swapped for
    a plain material of its own colour – the time rule's baseline. Returns (mesh, slot, material) to put back."""
    import bpy

    from ...blender import maker_workshop as M
    plain, swapped = {}, []
    for ob in M.objects(scene).values():
        for i, m in enumerate(ob.data.materials):
            if m is None or "fr_ws_key" not in m or not m.node_tree or "FR gate" not in m.node_tree.nodes:
                continue
            if m.name not in plain:
                p = bpy.data.materials.new("FR pc plain " + m.name)
                p.diffuse_color = m.diffuse_color
                p.use_nodes = True
                bsdf = p.node_tree.nodes.get("Principled BSDF")
                if bsdf is not None:
                    bsdf.inputs["Base Color"].default_value = m.diffuse_color
                    bsdf.inputs["Roughness"].default_value = 0.5
                plain[m.name] = p
            swapped.append((ob.data, i, m))
            ob.data.materials[i] = plain[m.name]
    return swapped

@line("maker.doors", "Surroundings maker: doors that open – roller, sectional, double and personnel doors", "0.2.499",
      what="Fresing > Surroundings maker…, Workshop, More, 4 Doors and windows: study 0571's two-room example workshop "
           "made round the test mill (two roller doors, a sectional door, a double door, three personnel doors – each "
           "an app-made model with one joint); every door opened by its joint to 60 % and every part read back – the "
           "roller curtains wound on their rolls, the sectional's panels on their tracks, the leaves turned on their "
           "hinges, each within 1 mm of where the joint puts it; Open the doors makes its lead motion; rendered small "
           "from outside the front wall (processor, draft): judge the roller curtain rolled up at the top, the "
           "personnel door open, the sectional's panels up under the roof", order=2577)
def maker_doors(ctx):
    import bpy

    from ...blender import joints, maker_doors as MD, render
    scene = ctx.fresh(MILL)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "maker_open_doors"), "the Workshop tab's Open the doors is missing")
    r = MD.set_up_test(scene)
    shut = MD.check_places(scene)
    _check(shut["doors"] == len(MD.TEST_DOORS), f"{shut['doors']} doors that open, the example has "
                                                f"{len(MD.TEST_DOORS)}")
    _check(shut["joints"] == 8, f"{shut['joints']} joints, the example's doors have 8")
    lm = r["lead_motion"]
    _check(len(lm.rows) == len(MD.TEST_DOORS), f"Open the doors has {len(lm.rows)} rows, not one per door")
    t0 = time.perf_counter()
    for oid in MD.TEST_DOORS:
        j = MD.joint(scene, oid)
        lo, hi = joints.limits(j)
        joints.set_value(j, lo + 0.6 * (hi - lo))
    _update()
    opened = time.perf_counter() - t0
    got = MD.check_places(scene)
    worst = max(shut["worst"], got["worst"])
    _check(worst < 1e-3, "a door part stands {:.1f} mm from where its joint puts it ({})".format(
        worst * 1000.0, max(got["per"], key=got["per"].get)))
    ctx.metric("maker_doors.made", r["made"], "s")
    ctx.metric("maker_doors.opened", opened, "s")
    _small_output(s)
    s.use_gpu = False
    scene.camera = MD.test_camera(scene)
    path = os.path.join(ctx.work, "maker_doors.png")
    info = render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "maker_doors", "The workshop's doors 60 % open, from outside the front wall (processor, draft)",
                model_check=False)
    return (f"{got['doors']} doors, {got['joints']} joints; every part within {worst * 1000:.3f} mm of where its joint "
            f"puts it, shut and 60 % open; made in {r['made']:.2f} s, opened in {opened:.2f} s; render "
            f"{info['seconds']} s")

@line("view.find_in", "Right-click Find in: every place a part is, one click to its row", "0.2.484",
      what="On the test crane the boom (on a joint, in a paint group and in a visibility set) right-clicked: "
           "its Find in lists Structure, its paint group, the joint that moves it and Visibility sets; a click "
           "on the joint's line picks it in 4 Motion > Joints and shows its parts; the places are worked out once per "
           "right-click, never with a pass over every part", order=575)
def find_in(ctx):
    import time

    import bpy

    from ...blender import context_menu, find_in as FI, joint_show, part_rows as PR
    from ...core import find_in as F
    was = PR.ACTIVE[0]
    PR.ACTIVE[0] = True
    try:
        scene = ctx.fresh(CRANE_A)
        s = scene.fresing
        j = _boom_joint(scene)
        boom = _ob(scene, "BOOM")
        vs = s.visibility_sets.add()
        vs.name = "PC check"
        vs.hidden.add().uid = boom.get("fr_uid", boom.name)
        scans = PR.GROUP_SCANS[0]
        context_menu.OPENED[0] += 1
        t0 = time.perf_counter()
        got = FI.places(scene, boom)
        first_ms = (time.perf_counter() - t0) * 1000.0
        keys = {p.key for p in got}
        for want in ("tree", "groups", "joints", "visibility"):
            _check(want in keys, f"Find in of {boom.name} has no {F.LISTS[want].title if want in F.LISTS else want} "
                                 f"line ({', '.join(F.line(p) for p in got)})")
        _check(PR.GROUP_SCANS[0] == scans, "a right-click passed over every part (the group index was rebuilt)")
        jp = next(p for p in got if p.key == "joints")
        _check(jp.how == F.MOVES and jp.label == j.name,
               f"the joint line reads {F.line(jp)!r}, not '{j.name} – moves it'")
        ok, text = FI.go(bpy.context, jp.path, part=jp.part)
        _check(ok, f"the jump did not work: {text}")
        _check(s.joints[s.joints_index].name == j.name, "4 Motion > Joints did not pick the boom's joint")
        a = joint_show.active()
        _check(boom.name in list(a.get("main", ())) + list(a.get("riders", ())),
               "the joint's parts are not shown in the view")
    finally:
        PR.ACTIVE[0] = was
    ctx.metric("places worked out", first_ms, "ms")
    return f"{len(got)} places for {boom.name} in {first_ms:.1f} ms; the joint line picked '{j.name}'"


@line("maker.kept", "Surroundings maker: the workshop keeps your own work – a material, a part moved, a copy", "0.2.568",
      what="The example workshop round the test mill: a material of your own put on its front wall, then a corner moved "
           "and Rebuild all – the wall keeps your material; a wall moved by hand goes back with Rebuild all; a copy "
           "of a wall (Shift+D) becomes your own object and stays when the workshop changes (task 0700)",
      order=2578)
def maker_kept(ctx):
    import bpy

    from ...blender import maker_workshop as M
    from ...core import workshop as W
    scene = ctx.fresh(MILL)
    M.new_from(scene, W.example())
    wall = M.objects(scene)["wall wAB"]
    mine = bpy.data.materials.new("PC check own paint")
    for i in range(len(wall.data.materials)):
        wall.data.materials[i] = mine
    x, y = M.get(scene).nodes["A"]
    t0 = time.perf_counter()
    M.move_corner(scene, "A", x - 0.5, y)
    bpy.ops.fresing.ws_rebuild()
    secs = time.perf_counter() - t0
    wall = M.objects(scene)["wall wAB"]
    kept = sum(1 for p in wall.data.polygons if wall.data.materials[p.material_index] == mine)
    _check(kept == len(wall.data.polygons) > 0,
           f"your material is on {kept} of the wall's {len(wall.data.polygons)} faces after a change and Rebuild all")
    other = M.objects(scene)["wall wBC"]
    other.location.x += 2.0
    bpy.ops.fresing.ws_rebuild()
    other = M.objects(scene)["wall wBC"]
    _check(other.location.length < 1e-6, f"Rebuild all left a wall moved by hand {other.location.length:.2f} m off")
    src = M.objects(scene)["wall wCD"]
    dup = src.copy()
    dup.data = src.data.copy()
    M.collection(scene).objects.link(dup)
    M.move_corner(scene, "C", *M.get(scene).nodes["C"])
    M.move_corner(scene, "A", x, y)
    _check(M.TAG not in dup and M.objects(scene)["wall wCD"] == src,
           "a copy of a wall (Shift+D) was taken for the workshop's own wall")
    ctx.metric("maker_kept.change_and_rebuild", secs, "s")
    return f"your material on all {kept} faces, a moved wall back, the copy your own; change + Rebuild all {secs:.2f} s"


@line("maker.terrain", "Surroundings maker: the ground round the machine (terrain, brushes, ground kinds, map)",
      "0.2.474",
      what="Fresing > Surroundings maker…, Outdoor: a 120 m terrain at 0.5 m made round the test crane, hills kept "
           "flat round it, the crane's concrete pad, gravel / grass / sand painted, a raise stroke and a paint stroke "
           "dragged as the brush tool does (each mouse point's time with its tiles), the Map view's picture, saved and "
           "opened again; rendered small (processor, draft): judge the crane level on its grey pad among soft green "
           "hills with the painted patches", order=2580)
def maker_terrain(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, maker_map, maker_terrain as M, ops_maker_terrain as O, render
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
    up = O.timed_stroke(scene, path, brush="RAISE", radius=6.0, strength=0.6)
    _check(up.dabs > 3 and M.current(scene).version > v0,
           f"the raise stroke made {up.dabs} touches and changed nothing")
    ctx.metric("terrain.raise_point", up.point, "ms")              # task 0732: a mouse point and the write, apart
    ctx.metric("terrain.raise_point_max", up.worst, "ms")
    ctx.metric("terrain.raise_write", up.write, "ms")
    colour = O.timed_stroke(scene, [(cx - 20.0 - 0.5 * i, cy + 15.0) for i in range(40)], brush="PAINT",
                                  radius=5.0, strength=1.0)
    _check(colour.dabs > 3, f"the paint stroke made {colour.dabs} touches")
    ctx.metric("terrain.paint_point", colour.point, "ms")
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
    return (f"{note}; a mouse point of a raise stroke {up.point:.1f} ms with its tiles (paint "
            f"{colour.point:.1f} ms); project {size:.1f} MB; "
            f"render {info['seconds']} s")


@line("scene.beach_waves", "Waves on a beach and the wet sand", "0.2.709",
      what="A beach of sand, gravel and rock under a North Sea: the waves worked out, the ground wet where the last ones were "
           "and dry above, each ground in its own way; a brush stroke on dry land leaves the waves alone, one in the water works "
           "them out again; rendered small (processor, draft): judge dark, shining sand beside the foam, pale sand higher up, "
           "no hard line in the sand or in the water", order=2598)
def scene_beach_waves(ctx):
    import time as _time

    import bpy

    from ...blender import maker_coast, ops_maker_terrain as OT, render, shore, shore_example as X, shore_maps
    scene = ctx.fresh(CRANE_A)
    t0 = _time.perf_counter()
    X.set_up(scene)
    ctx.metric("beach_waves.set_up", _time.perf_counter() - t0, "s")
    said = X.check(scene)
    c = maker_coast.current(scene)
    was = shore.INFO[scene.name]["maps"]
    x, y = c.place("INLAND")
    _check(OT.brush_stroke(scene, [(x, y), (x + 4.0, y)], "RAISE", 3.0, 0.3) > 0, "the stroke on dry land did nothing")
    shore_maps.sync(scene)
    _check(shore.INFO[scene.name]["maps"].key == was.key, "a stroke on dry land worked the waves out again")
    x, y = c.place("IN_WATER")
    OT.brush_stroke(scene, [(x - 6.0, y), (x + 6.0, y)], "RAISE", 6.0, 0.6)
    t0 = _time.perf_counter()
    shore_maps.sync(scene)
    ctx.metric("beach_waves.again", _time.perf_counter() - t0, "s")
    _check(shore.INFO[scene.name]["maps"].key != was.key, "a stroke in the water left the waves as they were")
    X.check(scene)
    t0 = _time.perf_counter()
    for f in range(2, 8):
        scene.frame_set(f)
    ctx.metric("beach_waves.frame", 1000.0 * (_time.perf_counter() - t0) / 6, "ms")
    scene.camera = X.camera(scene, "PC check beach waves")
    scene.frame_set(110)
    bpy.context.view_layer.update()
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "beach_waves.png")
    info = render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "beach_waves", "Waves on sand, gravel and rock (processor, draft)", model_check=False)
    return f"{said}; render {info['seconds']} s"


@line("maker.beach", "Surroundings maker: a beach with dunes and the sea, the crane half in the water", "0.2.674",
      what="Fresing > Surroundings maker…, Outdoor > Beach…: a beach made round the test crane, the crane put in about 1 m of "
           "water and stood on the sand there, the sea at low and at middle tide, the sea bed meeting the beach's edge, "
           "saved size; rendered small (processor, draft): judge the crane standing in the sea before a wet and a dry beach "
           "with grassy dunes, the coast going on at both sides", order=2597)
def maker_beach(ctx):
    import time as _time

    import bpy

    from ...blender import maker_coast as M, render
    from ...core import coast as C
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "coast_make"), "the Outdoor tab's Beach button is missing")
    t0 = _time.perf_counter()
    M.make(scene, C.Coast(**M.TEST))
    ctx.metric("beach.make", _time.perf_counter() - t0, "s")
    t0 = _time.perf_counter()
    M.put_machine(scene, "IN_WATER")
    ctx.metric("beach.put_machine", _time.perf_counter() - t0, "s")
    low = M.set_water(scene, "LOW")
    t0 = _time.perf_counter()
    z = M.set_water(scene, "MIDDLE")
    ctx.metric("beach.water_level", _time.perf_counter() - t0, "s")
    _check(abs(z - low - 0.7) < 1e-6, f"middle tide lies {z - low:.2f} m over low tide, not 0.7 m")
    note = M.check_test(scene)
    path = os.path.join(ctx.work, "beach.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    size = os.path.getsize(path) / 1e6
    ctx.metric("beach.project", size, "MB")
    scene.camera = M.test_camera(scene, "PC check beach")
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic = os.path.join(ctx.work, "maker_beach.png")
    info = render.render_still(scene, s, "draft", filepath=pic)
    ctx.picture(pic, "maker_beach", "The crane in the sea before the beach (processor, draft)", model_check=False)
    return f"{note}; project {size:.1f} MB; render {info['seconds']} s"


@line("maker.buildings", "Surroundings maker: buildings and a yard on the ground, one moved", "0.2.626",
      what="Fresing > Surroundings maker…, Outdoor > 8 Buildings: a hall round the test crane on hilly ground, an "
           "office and a store fitted to the hill, an asphalt yard; the store dragged 24 steps as the mouse does (only "
           "its light form is worked out), put down and moved back (walls, aprons and ground made once each); every "
           "building's floor against the drawn ground, the crane's hall at 0; rendered small (processor, draft): judge "
           "the buildings level on the hill, the grass up to their gravel strips, the dark yard with no grass in it",
      order=2581)
def maker_buildings(ctx):
    import time as _time

    import bpy

    from ...blender import maker_site as M, maker_site_view as V
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "site_add"), "the Outdoor tab's Add building button is missing")
    t0 = _time.perf_counter()
    ids = M.set_up_test(scene)
    ctx.metric("buildings.site", _time.perf_counter() - t0, "s")
    note = M.check_test(scene)
    step, down = _move_store(scene, M, V, ids["Store"])
    ctx.metric("buildings.drag_step", step * 1000.0, "ms")
    ctx.metric("buildings.put_down", down, "s")
    M.check_test(scene)
    try:
        M.set_level(scene, ids["Hall"], 1.0)
    except M.ERRORS:
        pass
    else:
        raise RuntimeError("the hall the crane stands in was lifted – its floor must stay at 0")
    scene.camera = M.test_camera(scene, "PC check buildings")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_buildings", "Buildings and a yard on hilly ground (processor, draft)",
                      model_check=False)
    return (f"{note}; a step of the drag {step * 1000:.2f} ms, put down in {down:.2f} s (walls and ground); "
            f"render {info['seconds']} s")


def _move_store(scene, M, V, bid):
    """The store taken hold of, dragged 24 steps and put down, then moved back: (s per step, s the slower release)."""
    import time as _time
    b = M.building(scene, bid)
    was = b.middle
    h = V.Hold(scene, b, M.form(scene, b), was, b.level)
    t0 = _time.perf_counter()
    for k in range(1, 25):
        h.follow((was[0] - 1.2 * k, was[1] - 0.2 * k), 0.4, True)
    step = (_time.perf_counter() - t0) / 24
    p = h.placed
    t0 = _time.perf_counter()
    M.move(scene, bid, p.dx, p.dy, p.turn)
    down = _time.perf_counter() - t0
    now = M.building(scene, bid).middle
    _check(abs(now[0] - was[0] - p.dx) < 0.01 and abs(now[1] - was[1] - p.dy) < 0.01,
           "the store does not stand where its light form was put down")
    t0 = _time.perf_counter()
    M.place(scene, bid, *was)
    return step, max(down, _time.perf_counter() - t0)


@line("maker.real_place", "Real place: a village made from a map file, the machine on its meadow", "0.2.747",
      what="Fresing > Surroundings maker…, Outdoor > Real place…: the invented village that ships with the app read from its "
           "map file (nothing is asked on the network), 300 x 300 m made in steps – ground, streets, crossings, plants, "
           "houses –, stopped halfway first (the project must be as it was), made, the test crane put on the meadow; "
           "rendered small (processor, draft): judge the houses along the street, the crane on the grass, the small line "
           "that names OpenStreetMap at the top left", order=2597)
def maker_real_place(ctx):
    import time as _time

    import bpy

    from ...blender import make_place as MP, ops_real_place as O
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "place_make"), "the Real place page's Make this place button is missing")
    n = len(bpy.data.objects)
    k = O.test_kept()
    j = MP.start(scene, k.make, k.square)
    j._thread.join()
    while j.running and j.share < MP.WORK + 0.2 * MP.PUT:
        MP.step(j)
    _check(j.putting, f"the place was not being put down: {j.error or j.state}")
    MP.cancel()
    _check(len(bpy.data.objects) == n and len(bpy.data.scenes) == 1 and not MP.made(scene),
           "after Cancel something of the half-made place is left in the project")
    t0 = _time.perf_counter()
    O.set_up_test(scene)
    ctx.metric("real_place.make", _time.perf_counter() - t0, "s")
    ctx.metric("real_place.longest_step", MP.TIMES["longest"], "s")
    note = O.check_test(scene)
    scene.camera = O.test_camera(scene, "PC check real place")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_real_place", "A village from a map file, the crane on its meadow (processor, draft)",
                      model_check=False)
    _check(scene.render.use_stamp and "OpenStreetMap" in scene.render.stamp_note_text,
           "the picture does not name OpenStreetMap")
    return f"{note}; made in {MP.TIMES['all']:.1f} s, longest step {MP.TIMES['longest']:.1f} s; render {info['seconds']} s"


@line("maker.check_street", "Check this street · change a house by hand", "0.2.761",
      what="Make the example village offline, change a wall and check that Review lists it.", order=2597)
def maker_check_street(ctx):
    from ...blender import ops_real_place as O, street_fronts as S
    scene = ctx.fresh(CRANE_A)
    O.set_up_test(scene, side=160)
    st = S.Street(scene)
    c = st.current
    c.set("wall", "brick")
    c.set("colour", "yellow" if c.values["colour"] != "yellow" else "red")
    c.confirm()
    _check(st.apply(scene) == 1 and S.history(scene), "the front did not appear in Changes")
    _check(S.Street(scene).current.values["colour"] == c.values["colour"], "the wall colour did not stay")
    return "Changed one house on the example street"


@line("maker.world_ai", "Improve the place: review one house and take the change back", "0.2.759",
      what="Make a village from its local map, open an example .frworld list as a card in Review, compare the pictures, "
           "accept the wall colour and take the whole run back. No AI link or network connection is used.", order=2597)
def maker_world_ai(ctx):
    import numpy as np
    from ...blender import make_place as MP, ops_real_place as O, review_proposals as P, world_ai as WA
    from ...core import world_edits as WE
    scene = ctx.fresh(CRANE_A)
    O.set_up_test(scene, side=160)
    cards, aside = WA.example(scene)
    _check(len(cards) == 1 and not aside, "the example has no card")
    card = P.S["cards"][cards[0]]
    name = card["marks"][0][0]

    def walls():
        return WE.Book.from_text(MP.made(scene)["world"]["book"]).piece(name).values.get("walls")

    old = walls()
    a, b = WA.compare(scene, card)
    _check(not np.array_equal(a, b) and walls() == old, "the two choices must be visible before acceptance")
    P.accept(scene, card["id"])
    _check(walls() != old, "the wall colour did not change")
    WA.take_back(scene, card["run"])
    _check(walls() == old and not MP.changes(scene), "taking the run back left a change")
    return f"{name} has its old wall colour again"


@line("maker.world_plot", "Change by hand · move one house back from its street", "0.2.761",
      what="Make a village, find a rectangular house with room behind it, move it one metre and check its new position.",
      order=2597)
def maker_world_plot(ctx):
    import bpy
    from ...blender import make_place as MP, ops_real_place as O
    from ...core import world_edits as WE
    scene = ctx.fresh(CRANE_A)
    O.set_up_test(scene, side=160)
    book = WE.Book.from_text(MP.made(scene)["world"]["book"])
    for p in book:
        if p.kind != "building" or not p.front:
            continue
        trial = WE.Layer()
        trial.hand(book, p.name, "setback", 1)
        if not WE.lay(book, trial).aside:
            break
    else:
        raise RuntimeError("The test village has no space behind a house")
    result = bpy.ops.fresing.world_plot(field="setback", piece=p.name, metres=1)
    _check("FINISHED" in result, "The house did not move")
    after = WE.Book.from_text(MP.made(scene)["world"]["book"]).piece(p.name)
    import math
    _check(abs(math.dist(after.at, p.at)-1) < .02, "The house did not move one metre")
    return f"{p.name} moved back one metre"


@line("maker.real_place_far", "The far land behind a real place: hills, woods, towns and a lake to the horizon", "0.2.747",
      what="Fresing > Surroundings maker…, Outdoor > Real place… > 6 The far land: the invented village with an invented land behind it "
           "(nothing is asked on the network), the ground raised at the square's edge (the land behind must follow without a gap), "
           "Land to the horizon taken off (it must go) and made again; rendered small (processor, draft): judge the join behind the last "
           "houses, the lake, the town and the mountains in the haze", order=2598)
def maker_real_place_far(ctx):
    import time as _time

    import bpy

    from ...blender import make_place as MP, maker_terrain as MT, ops_real_place as O, place_far as PL
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "place_far"), "the Real place page's button Get the far land is missing")
    O.set_up_test(scene, far=True)
    note = O.check_far(scene)
    for name, v in PL.TIMES.items():
        if name in ("work", "put"):
            ctx.metric("real_place_far." + name, v, "s")
    t = MT.current(scene)
    t.base[:30, 40:120] += 3.0
    t.refresh_all()
    MT.update(scene)
    O.check_far(scene)
    scene.fresing.maker.place_far = False
    _check(not PL.stands(scene), "the far land stayed when Land to the horizon was taken off")
    scene.fresing.maker.place_far = True
    now = MP._stamp(scene)
    _check("the shape of the ground" in MP.changes(scene, now), "Make did not ask about the raised ground")
    O.set_up_test(scene, far=True, approved=now)
    O.far_camera(scene, "PC check far land")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_real_place_far", "The far land behind the village (processor, draft)", model_check=False)
    return f"{note}; worked out in {PL.TIMES['work']:.1f} s, put down in {PL.TIMES['put']:.1f} s; render {info['seconds']} s"


@line("maker.place_pieces", "Bridges, quays, fences and gardens of a real place", "0.2.750",
      what="The invented village again, 300 x 300 m: its gardens drawn, a hedge made an old dry stone wall and one garden removed (the page "
           "must say so before a new Make), an invented bridge on piers and a quay wall with bollards put on its meadow; rendered "
           "small (processor, draft): judge the hedges, fences, paths and sheds behind the brick houses", order=2599)
def maker_place_pieces(ctx):
    import bpy

    from ...blender import make_place as MP, maker_extras as MX, maker_terrain as MT, ops_extras as OX, ops_real_place as O
    from ...core import area_pieces as A, extra_pieces as X
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "extra_change"), "the page's Change… button is missing")
    O.set_up_test(scene)
    note = OX.check_test(scene)
    ctx.metric("real_place.pieces", len(MX.pieces(scene)), "pieces")
    scene.camera = OX.test_camera(scene, "PC check gardens")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_place_pieces", "Gardens behind the village's houses (processor, draft)", model_check=False)
    g = [s for s in MX.pieces(scene) if isinstance(s, X.Garden) and s.style == "hedge"]
    MX.change(scene, g[0].id, style="dry_stone", age=0.8)
    ob = next(o for o in MX.objects(scene) if o[MX.TAG] == g[0].id)
    _check(any("bw_" in m.name for m in ob.data.materials) and "fr_barrier" in ob.data.attributes, "the dry stone wall has not its own look")
    MX.remove(scene, g[1].id)
    _check(MP.changes(scene) == ["2 bridges, quays, fences or gardens"], f"the page would say: {MP.changes(scene)}")
    x, y = O.TEST_MACHINE
    z = float(MT.current(scene).height(x, y))
    for st in (X.Bridge(points=((x - 25, y - 14), (x + 15, y - 14)), levels=(z + 5, z + 5), piers=(12.0, 28.0), id="check bridge"),
               A.Quay(points=((x - 20, y + 14), (x + 10, y + 14)), level=z - 2, top=z, id="check quay")):
        MX.add(scene, st)
        ob = next(o for o in MX.objects(scene) if o[MX.TAG] == st.id)
        _check(len(ob.data.polygons) > 50, f"{st.id} is not drawn")
    return f"{note}; render {info['seconds']} s"



@line("maker.place_things", "Street things and Land in detail of a real place", "0.2.750",
      what="The invented village once more, 300 x 300 m, made with Street things on Usual and Land in detail on: lamps, parked cars, "
           "bollards and street trees, each an object of its own; one lamp moved and one car deleted (the page must say so before a new "
           "Make); rendered small (processor, draft): judge whether the cars stand on the street and the lamps on the pavement",
      order=2599)
def maker_place_things(ctx):
    import bpy
    from mathutils import Vector

    from ...blender import cameras, make_place as MP, maker_things as TH, ops_real_place as O
    scene = ctx.fresh(CRANE_A)
    mk = scene.fresing.maker
    _check(mk.place_street == "OFF" and not mk.place_land, "Street things or Land in detail is on before anybody asked for it")
    mk.place_street, mk.place_land = "USUAL", True
    O.set_up_test(scene)
    obs = TH.objects(scene)
    cars, lamps = [o for o in obs if TH.PAINT in o], [o for o in obs if o.data.name.startswith("FR thing lamp")]
    _check(len(cars) > 5 and len(lamps) > 10 and MP.changes(scene) == [],
           f"{len(cars)} cars, {len(lamps)} lamps, changed since it was made: {MP.changes(scene)}")
    ctx.metric("real_place.things", len(obs), "things")
    far = Vector((*O.TEST_MACHINE, 0.0))
    car = max((c for c in cars if c.matrix_world.translation.xy.length < 110.0), key=lambda c: (c.matrix_world.translation - far).length)
    to = car.matrix_world.translation.copy()
    cam = cameras.add_camera(scene, "HIGH", 28.0, "PC check street")
    at = car.matrix_world @ Vector((-13.0, 1.5, 3.2))                    # (down the street: no house stands there)
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    scene.camera = cam
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_place_things", "Parked cars and lamps along the village's streets (processor, draft)",
                      model_check=False)
    lamps[0].location.x += 1.0
    bpy.data.objects.remove(cars[0], do_unlink=True)
    _check(MP.changes(scene) == ["2 changed parts"], f"the page would say: {MP.changes(scene)}")
    return f"{len(cars)} cars, {len(lamps)} lamps, {len(obs)} things in all; render {info['seconds']} s"


@line("maker.without_model", "Surroundings maker without a model: the place first, the machine later", "0.2.577",
      what="An empty project: a 30 x 20 m workshop made with Make the workshop (its middle on the origin), the side "
           "panel's sections that light up (5 Scene & Render, not 2 Structure), Make > Picture of the workshop alone "
           "(processor, draft), then a 60 m terrain with a hill in the middle and the test crane imported: it stands "
           "inside the hall on a level pad made by the import; judge the empty hall in the picture", order=2582)
def maker_without_model(ctx):
    import bpy
    import numpy as np

    from ...blender import build, cameras, maker_simple as MS, maker_terrain as M, maker_workshop as MW, \
        surroundings_first as SF, workspaces
    from ...core import workshop_site
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    scene.fresing.out_folder = os.path.join(ctx.work, "renders")
    MS.make(scene, 30.0, 20.0, 7.0, "pitched", 10.0, doors=2)
    xs = [p[0] for p in MW.get(scene).nodes.values()]
    ys = [p[1] for p in MW.get(scene).nodes.values()]
    _check(abs(min(xs) + max(xs)) < 1e-6 and abs(min(ys) + max(ys)) < 1e-6,
           "the workshop made without a model is not round the origin")
    _check(SF.machine_count(scene) == 0 and SF.import_status(scene) == "no model yet",
           f"1 Import says '{SF.import_status(scene)}' with only the workshop – it counts the doors")
    _check(SF.section_ok(scene, "FRESING_PT_scene") and not SF.section_ok(scene, "FRESING_PT_structure"),
           "the side panel's sections do not follow the workshop alone (5 should light up, 2 stay grey)")
    _check(SF.output_ok(scene, "still"), "Make > Picture refuses the workshop alone")
    cameras.add_camera(scene, "HIGH", 35.0, "PC check workshop alone")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_without_model", "The workshop alone, no machine yet (processor, draft)",
                      model_check=False)
    M.make(scene, 60.0, 60.0, 0.5)
    M.current(scene).dab("raise", 0.0, 0.0, 12.0, 3.0)
    M.update(scene)
    _check(M.pad_settings(scene) == {}, "the terrain made without a machine has a pad")
    res = bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft")
    _check(res == {"FINISHED"}, f"the import into the place failed: {res}")
    from ...blender import panel_cache
    panel_cache.drop()
    _check(SF.machine_count(scene) == 1, "the crane did not come in as one machine")
    pad = M.pad_settings(scene)
    _check(bool(pad), "the first machine imported into the terrain got no level pad")
    want, memo = set(SF.machines(scene)), {}
    mn, mx = build.world_bounds([ob for ob in build.iter_parts(scene) if build.model_root_of(ob, memo) in want])
    x0, y0, x1, y1 = pad["rect"]
    _check(x0 <= mn[0] and mx[0] <= x1 and y0 <= mn[1] and mx[1] <= y1, "the pad does not lie under the crane")
    xs, ys = np.meshgrid(np.linspace(mn[0], mx[0], 5), np.linspace(mn[1], mx[1], 5))
    # task 0630b: it stands on the hall's floor (0); the ground under a building lies level just below its floor
    under = M.current(scene).height(xs, ys) + workshop_site.STEP_DOWN
    _check(float(np.abs(under).max()) < 1e-6, "the ground under the crane is not level below the hall's floor")
    _check(-15.0 < mn[0] and mx[0] < 15.0 and -10.0 < mn[1] and mx[1] < 10.0,
           "the crane imported later does not stand inside the workshop")
    return f"workshop alone rendered in {info['seconds']} s; crane inside the hall on its new pad"


@line("maker.ground_edges", "Surroundings maker: painted grounds run into each other", "0.2.654",
      what="Fresing > Surroundings maker…, Outdoor, 3 Ground: on a small (40 m) terrain round the test crane sand, mud, rock "
           "and asphalt are painted side by side. Every point keeps a ground (none black), the border is ragged beyond the "
           "paint, the paint itself is as painted, and the tufts, stones and lumps near the camera are there in the "
           "render and not in a saved project. Rendered small (processor, draft) from a person's height: judge sand between "
           "lumps of mud, mud in the rock's cracks, grass ending in tufts – no straight lines, no stair steps", order=2586)
def maker_ground_edges(ctx):
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector

    from ...blender import cameras, ground_pieces, maker_terrain as M
    scene = ctx.fresh(CRANE_A)
    M.make(scene, 40.0, 40.0, 0.5)
    M.take_the_floor(scene)                                          # (as Make terrain does)
    t = M.current(scene)
    x0, y0, x1, y1 = t.rect
    cx = (x0 + x1) / 2.0
    by = y0 + 7.0
    for k, x in ((5, cx - 5.2), (6, cx - 2.0), (2, cx + 1.4), (3, cx + 4.8)):      # rock, mud, sand, asphalt
        t.paint_dab(k, x, by, 2.4, amount=1.0)
    paint = t.paint.copy()
    M.update(scene)
    from ...blender.tour_sets.outdoor import _check_edges
    note = _check_edges(scene)
    _check(np.array_equal(M.current(scene).paint, paint), "drawing the borders changed what was painted")
    _small_output(scene.fresing)                                     # (first: a new picture size frames the cameras again)
    cam = cameras.add_camera(scene, "HIGH", 20.0, "PC check ground edges")
    eye, at = Vector((cx, by - 4.6, 1.7)), Vector((cx, by - 0.6, 0.0))
    eye.z += float(t.height(np.array([eye.x]), np.array([eye.y]))[0])
    cam.matrix_world = Matrix.LocRotScale(eye, (at - eye).to_track_quat("-Z", "Y"), None)
    scene.camera = cam
    info = _cpu_still(ctx, scene, "maker_ground_edges", "Where painted grounds meet (processor, draft)", model_check=False)
    ob = ground_pieces.find(scene)
    _check(ob is not None and ob.modifiers[0].node_group.get(ground_pieces.KEY),
           "the tufts, stones and lumps near the camera were not made for the render")
    blend = os.path.join(ctx.work, "maker_ground_edges.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    size = os.path.getsize(blend) / 1e6
    ctx.metric("terrain.edges_project", size, "MB")
    return f"{note}; project {size:.1f} MB; render {info['seconds']} s"


@line("maker.terrain_photo", "Surroundings maker: a ground swatch takes a photo ground (a texture of your own)", "0.2.567",
      what="Fresing > Surroundings maker…, Outdoor, 3 Ground, More: Look · Pick…. A made-up texture of Mine (colour, "
           "roughness and height pictures with grain, 2 m across, written in a test folder – nothing is downloaded) is "
           "given to the gravel swatch of the test terrain round the crane: its kind stays Gravel, it takes the "
           "texture's name, the ground reads the pictures by world position (no seam where the terrain's pieces "
           "meet), the colour picture has its turned twin (no grid of repeats), Metallic stays off, the travel check "
           "lists it once, and it comes back after saving and opening with the texture's folder gone. Rendered small "
           "(processor, draft) close to the gravel patch, with the app's gravel look and with the photo – the render "
           "time of both is measured. Judge the second picture: a brown grain on the patch, no straight seams",
      order=2585)
def maker_terrain_photo(ctx):
    import time as _time

    import bpy

    from ...blender import cameras, ground_photo as GPB, maker_terrain as M, material_picker as MP, render
    from ...blender import travel_check as TC
    from ...blender.ground_looks import slot_groups
    import numpy as np
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(hasattr(bpy.ops.fresing, "terrain_app_look"), "the swatch's App look button is missing")
    t = M.set_up_test(scene)
    work = os.path.join(ctx.work, "photo ground é")
    e = GPB.make_test_texture(work)
    _check(e.ok and e.is_blend, f"the test texture is no usable material: {e.problems}")
    t0 = _time.perf_counter()
    _check(M.set_photo(scene, 1, e), "the gravel swatch did not take the texture")
    ctx.metric("terrain.photo_change", (_time.perf_counter() - t0) * 1000.0, "ms")
    sl = M.current(scene).slots[1]
    _check(sl.kind == "gravel" and sl.look == e.key and sl.name == GPB.TEST_NAME,
           f"the swatch is {sl.kind} / {sl.look} / {sl.name!r} – it should keep Gravel and take the texture's name")
    ng = GPB.group(scene, e.key)
    _check(ng is not None, "no ground group was made from the texture")
    kinds = [n.bl_idname for n in ng.nodes]
    _check("ShaderNodeTexCoord" not in kinds, "the ground still reads object coordinates (a seam at every tile)")
    imgs = [n for n in ng.nodes if n.bl_idname == "ShaderNodeTexImage"]
    _check(len(imgs) == 4, f"{len(imgs)} picture look-ups – 3 pictures and the colour's turned twin expected")
    _check(all(not n.inputs["Metallic"].is_linked and n.inputs["Metallic"].default_value == 0.0
               for n in ng.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), "the ground is metal")
    rows = [st for attr, _k, idb, st in TC.stamped(scene) if attr == "node_groups" and idb == ng]
    _check(len(rows) == 1, f"the travel check lists the photo ground {len(rows)} times")
    blend = os.path.join(ctx.work, "maker_terrain_photo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    shutil.rmtree(work, ignore_errors=True)            # the texture's folder gone: the project keeps its pictures
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    s = scene.fresing
    mat = M.tiles(scene)[0].data.materials[0]
    _check(slot_groups(mat)[1] == e.key, "the photo ground did not come back when the project was opened again")
    ng = GPB.group(scene, e.key)
    _check(ng is not None and all(n.image is not None and n.image.packed_file is not None
                                  for n in ng.nodes if n.bl_idname == "ShaderNodeTexImage"),
           "the photo's pictures are not inside the project")
    x0, y0, x1, y1 = M.current(scene).rect
    gx, gy = (x0 + x1) / 2.0 + 24.0, (y0 + y1) / 2.0 + 14.0
    pts = np.array([(gx - 6.0, gy - 6.0, 0.0), (gx + 6.0, gy + 6.0, 0.0), (gx - 6.0, gy + 6.0, 1.0),
                    (gx + 6.0, gy - 6.0, 1.0)])
    cameras.add_camera(scene, "HIGH", 35.0, "PC check photo ground", points=pts)
    _small_output(s)
    s.use_gpu = False
    secs = {}
    for name, use in (("app", False), ("photo", True)):
        if use:
            _check(M.set_photo(scene, 1, MP.find(scene, e.key) or e), "the swatch did not take the photo again")
        else:
            M.app_look(scene, 1)
        pic_path = os.path.join(ctx.work, f"maker_terrain_photo_{name}.png")
        render.render_still(scene, s, "draft", filepath=pic_path)          # (the first render compiles the shaders)
        t0 = _time.perf_counter()
        render.render_still(scene, s, "draft", filepath=pic_path)
        secs[name] = _time.perf_counter() - t0
    ctx.picture(pic_path, "maker_terrain_photo", "A photo ground on the gravel patch (processor, draft)",
                model_check=False)
    ratio = secs["photo"] / max(secs["app"], 1e-6)
    ctx.metric("terrain.photo_render", ratio, "x the app's look")
    return (f"swatch '{GPB.TEST_NAME}' (gravel), {len(imgs)} look-ups, back after reopening; render "
            f"{secs['photo']:.1f} s with the photo, {secs['app']:.1f} s with the app's look ({ratio:.2f} ×)")


@line("scene.plants", "Surroundings maker: trees, bushes, rocks and grass painted on the ground", "0.2.569",
      what="Fresing > Surroundings maker…, Outdoor: the test ground round the crane with six plant layers painted "
           "where a user would – broadleaf trees and conifers on the far hills, bushes along the pad, boulders and "
           "stones on the gravel, grass round the crane; a bush touch timed (only its own layer's points are worked "
           "out again), the project saved (its plants' points emptied in the file) and opened again (the same plants "
           "back, point for point); rendered small (processor, draft) from a low camera: judge green trees and "
           "darker conifers on the hills, a row of bushes (branches with leaves, no balls), grey rocks on the gravel and grass near the camera, "
           "nothing pink or floating", order=2587)
def maker_plants(ctx):
    import time as _time

    import bpy
    import numpy as np
    from mathutils import Euler

    from ...blender import maker_scatter as MS, maker_terrain as M, render
    scene = ctx.fresh(CRANE_A)
    t = M.set_up_test(scene)
    t0 = _time.perf_counter()
    ids = MS.set_up_test(scene)
    ctx.metric("plants.make", _time.perf_counter() - t0, "s")
    note = MS.check_text(scene)
    before = MS.check_test(scene)
    from ...core import scatter as SC
    _check(all(before[i] > 0 for i, ly in enumerate(MS.layers(scene)) if not SC.KINDS[ly.kind].dense),
           "a painted layer has no plants: " + note)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    others = {lid: MS.layer_points(scene, lid)["x"].copy() for kind, lid in ids.items() if kind not in ("bush", "grass")}
    t0 = _time.perf_counter()
    MS.paint(scene, ids["bush"], cx + 30.0, cy - 34.0, 4.0)
    dab = (_time.perf_counter() - t0) * 1000.0
    ctx.metric("plants.bush_touch", dab, "ms")
    for lid, xs in others.items():
        _check(np.array_equal(MS.layer_points(scene, lid)["x"], xs), "a bush touch changed another layer's plants")
    want = MS.check_test(scene)
    blend = os.path.join(ctx.work, "maker_plants.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    size = os.path.getsize(blend) / 1e6
    ctx.metric("plants.project", size, "MB")
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(MS.check_test(scene) == want, "the plants differ after saving and opening the project")
    s = scene.fresing
    t = M.current(scene)
    gz = float(t.height(np.array([cx - 5.0]), np.array([cy - 62.0]))[0])
    cam = bpy.data.objects.new("PC check plants", bpy.data.cameras.new("PC check plants"))
    scene.collection.objects.link(cam)
    cam.location = (cx - 5.0, cy - 62.0, gz + 9.0)
    cam.rotation_euler = Euler((np.radians(80.0), 0.0, np.radians(-10.0)))
    cam.data.lens = 30.0
    scene.camera = cam
    _small_output(s)
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "maker_plants.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "maker_plants", "Trees, bushes, rocks and grass round the test crane (processor, draft)",
                model_check=False)
    return f"{note}; a bush touch {dab:.0f} ms; project {size:.1f} MB; render {info['seconds']} s"


@line("scene.plants_brush", "Surroundings maker: the Plants and rocks step – add a layer, paint it with the Plants brush",
      "0.2.592",
      what="Fresing > Surroundings maker…, Outdoor, 5 Plants and rocks on the test ground round the crane: Add ▾ Bushes "
           "and Boulders (the new layer is picked), the Plants brush dragged in a row along the pad as a mouse does it, "
           "one point at a time (the time of each mouse move with its plants), Erase over half of it, Density 0.5, "
           "Size 1.5, Shuffle, the eye off and on, and the Map's dots of every layer (at most 2,000 a layer); a stroke "
           "on the boulders changes no bush", order=2589)
def maker_plants_brush(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import maker_scatter as MS, maker_terrain as M, ops_maker_scatter as P
    scene = ctx.fresh(CRANE_A)
    t = M.set_up_test(scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    _check(bpy.ops.fresing.plants_add(kind="bush") == {"FINISHED"}, "Add Bushes did not add a layer")
    bush = P.picked(scene)
    _check(bpy.ops.fresing.plants_add(kind="boulder") == {"FINISHED"}, "Add Boulders did not add a layer")
    rock = P.picked(scene)
    _check(rock != bush and len(MS.layers(scene)) == 2, "the new layer is not the picked one")
    P.pick(scene, bush)
    o = scene.fresing.maker.outdoor
    o.radius, o.strength = 4.0, 1.0
    pts = [(cx - 24.0 + 0.5 * k, cy - 24.0) for k in range(97)]
    per = []
    d = P._dabber(scene, t, bush, False)
    for x, y in pts:                                   # as the brush tool: one mouse point, its dabs, its plants
        t0 = _time.perf_counter()
        if d.stroke.to(x, y, 1.0):
            M.update(scene)
            per.append((_time.perf_counter() - t0) * 1000.0)
    _check(d.dabs > 10, f"the stroke made only {d.dabs} dabs")
    ctx.metric("plants.brush_move", float(np.mean(per)), "ms")
    ctx.metric("plants.brush_move_max", float(np.max(per)), "ms")
    full = MS.count(scene, bush)
    _check(full > 10, f"the painted row has only {full} bushes")
    before = MS.layer_points(scene, bush)["x"].copy()
    P.plants_stroke(scene, rock, [(cx + 24.0, cy + 14.0)], radius=8.0)
    _check(np.array_equal(before, MS.layer_points(scene, bush)["x"]), "a stroke on the boulders moved the bushes")
    P.plants_stroke(scene, bush, pts[:48], erase=True)
    half = MS.count(scene, bush)
    _check(0 < half < full, f"Erase over half the row left {half} of {full} bushes")
    o.plants_density = 0.5
    o.plants_size = 1.5
    ly = MS.live(scene).layer(bush)
    _check(abs(ly.density - 0.5) < 1e-6 and ly.size is not None, "Density / Size did not reach the layer")
    _check(bpy.ops.fresing.plants_shuffle() == {"FINISHED"}, "Shuffle did nothing")
    o.plants_show = False
    _check(not P.shown(scene, bush), "the eye did not hide the layer in the view")
    o.plants_show = True
    dots = {lid: len(xy) for lid, _c, xy in P.dots(scene)}
    _check(set(dots) == {bush, rock} and max(dots.values()) <= P.DOTS, f"the Map's dots are wrong: {dots}")
    rows = "; ".join(P.row_text(r) for r in P.tab_rows(scene))
    return (f"{rows}; a mouse move {np.mean(per):.0f} ms (at most {np.max(per):.0f}); after Erase {half} of {full} "
            f"bushes; Map dots {sum(dots.values())}")


@line("scene.plants_region", "Surroundings maker: the plants of another part of the world (Region, From a place…)", "0.2.750",
      what="Fresing > Surroundings maker…, Outdoor, 5 Plants and rocks on the test ground round the crane: From a "
           "place… with a port in Taiwan (Tropical coast) and then the Region list's Mediterranean, every painted "
           "place kept, back to no region gives the plants as before, the region kept after saving and opening; "
           "rendered small (processor, draft): judge stone pines, cypresses and olives, nothing pink or floating",
      order=2589)
def maker_plants_region(ctx):
    import time as _time

    import bpy
    import numpy as np
    from mathutils import Euler

    from ...blender import maker_scatter as MS, maker_terrain as M, render
    scene = ctx.fresh(CRANE_A)
    t = M.set_up_test(scene)
    ids = MS.set_up_test(scene)
    want = MS.check_test(scene)
    places = MS.layer_points(scene, ids["broadleaf"])["x"].copy()
    t0 = _time.perf_counter()
    _check(bpy.ops.fresing.plants_region_place(place="24.25 N 120.52 E") == {"FINISHED"}, "From a place did nothing")
    ctx.metric("plants.region_first", _time.perf_counter() - t0, "s")
    _check(MS.region(scene) == "tropic_coast", f"a port in Taiwan gave '{MS.region(scene)}', not the tropical coast")
    _check(np.array_equal(places, MS.layer_points(scene, ids["broadleaf"])["x"]), "the painted plants moved")
    _check(bpy.ops.fresing.plants_region(region="") == {"FINISHED"} and MS.check_test(scene) == want,
           "no region did not give the plants of before back")
    _check(bpy.ops.fresing.plants_region(region="mediterranean") == {"FINISHED"}, "the Region list did nothing")
    want = MS.check_test(scene)
    blend = os.path.join(ctx.work, "plants_region.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(MS.region(scene) == "mediterranean" and MS.check_test(scene) == want,
           "the region or its plants differ after saving and opening the project")
    t = M.current(scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    gz = float(t.height(np.array([cx - 5.0]), np.array([cy - 62.0]))[0])
    cam = bpy.data.objects.new("PC check region", bpy.data.cameras.new("PC check region"))
    scene.collection.objects.link(cam)
    cam.location = (cx - 5.0, cy - 62.0, gz + 9.0)
    cam.rotation_euler = Euler((np.radians(80.0), 0.0, np.radians(-10.0)))
    cam.data.lens = 30.0
    scene.camera = cam
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "plants_region.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "plants_region", "The Mediterranean plants round the test crane (processor, draft)",
                model_check=False)
    return f"Taiwan = tropical coast, the list = Mediterranean, places kept; render {info['seconds']} s"


@line("scene.water", "Surroundings maker: a pond and a river on the ground, drawn as the Water step draws them", "0.2.619",
      what="Fresing > Surroundings maker…, Outdoor, 7 Water on a small (60 m) terrain: a pond drawn from its outline and "
           "a river drawn along three points (the functions the clicks call), both drawn with their water and a wet edge "
           "on the ground, the pond's level changed, saved and opened again; rendered small (processor, draft): judge "
           "water in dug banks and a river that follows the ground, nothing pink, black or floating", order=2596)
def maker_water_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, maker_terrain as M, maker_water as MW, ops_maker_water as OW, render
    scene = ctx.fresh(CRANE_A)
    t = M.make(scene, 60.0, 60.0, 0.5)
    M.take_the_floor(scene)                              # as the Make terrain button does
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    t0 = _time.perf_counter()
    pond = OW.draw_pond(scene, ((cx - 20, cy - 22), (cx - 6, cy - 23), (cx - 4, cy - 14), (cx - 14, cy - 10),
                                (cx - 22, cy - 15)))
    river = OW.draw_river(scene, ((cx - 27.0, cy + 18.0), (cx, cy + 15.0), (cx + 27.0, cy + 18.0)), width=5.0,
                          depth=0.8)
    ctx.metric("water.draw", _time.perf_counter() - t0, "s")
    obs = MW.objects(scene)
    _check(set(obs) == {pond, river}, f"the water objects are {sorted(obs)}, not the pond and the river")
    _check(all(len(ob.data.polygons) and len(ob.data.materials) for ob in obs.values()), "a water body is not drawn")
    _check(MW.check_test(scene)[-1] > 0, "the ground beside the water has no wet band")
    level = float(M.current(scene).stamp(pond).level)
    OW.set_level(scene, pond, level - 0.1)
    _check(abs(float(M.current(scene).stamp(pond).level) - (level - 0.1)) < 1e-3, "the pond's level did not change")
    want = MW.check_test(scene)
    blend = os.path.join(ctx.work, "maker_water.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(MW.check_test(scene) == want, "the water differs after saving and opening the project")
    pts = np.array([(cx - 26.0, cy - 26.0, 0.0), (cx + 26.0, cy + 22.0, 0.0), (cx - 26.0, cy + 22.0, 3.0),
                    (cx + 26.0, cy - 26.0, 3.0)])
    cameras.add_camera(scene, "HIGH", 35.0, "PC check water", points=pts)
    _small_output(scene.fresing)
    scene.fresing.use_gpu = False
    pic_path = os.path.join(ctx.work, "maker_water.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic_path)
    ctx.picture(pic_path, "maker_water", "A pond and a river on the ground (processor, draft)", model_check=False)
    return f"{pond} and {river} drawn and back after reopening; render {info['seconds']} s"


@line("scene.falling_water", "Surroundings maker: a waterfall and a weir on a stream, made as the Water step makes them", "0.2.750",
      what="Fresing > Surroundings maker…, Outdoor, 7 Water: a stream down a slope behind the test crane, two drops made in it "
           "(2 m and 1 m, the function the click calls), a waterfall at the first and a weir with a gate at the second (the "
           "time), one setting changed, saved and opened again with the same falls; rendered small (processor, draft): judge "
           "white water falling over dark rock with foam below it, a concrete weir further down, no gap in the river",
      order=2597)
def falling_water_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, maker_falls as MF, ops_maker_falls as OF, render
    scene = ctx.fresh(CRANE_A)
    t0 = _time.perf_counter()
    first, second = OF.set_up_test(scene)
    ctx.metric("falls.make2", _time.perf_counter() - t0, "s")
    scene.fresing.maker.fall_gate = "HALF"               # the second one is picked: the last that was made
    t0 = _time.perf_counter()
    scene.fresing.maker.fall_water = "MUCH"
    ctx.metric("falls.change", _time.perf_counter() - t0, "s")
    want = MF.choices(scene)
    _check([(c.kind, c.water, c.gate) for c in want] == [("waterfall", 1.0, -1.0), ("weir", 1.5, 0.5)],
           f"the choices are {[(c.kind, c.water, c.gate) for c in want]}")
    OF.check_text(scene)
    sizes = {k: len(ob.data.vertices) for k, ob in MF.objects(scene).items()}
    blend = os.path.join(ctx.work, "falling_water.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(MF.choices(scene) == want, "the falls' settings differ after saving and opening the project")
    _check({k: len(ob.data.vertices) for k, ob in MF.objects(scene).items()} == sizes, "the falls differ after opening")
    f = first.fall
    pts = np.array([(f.x + 8.0, f.y - 4.0, f.bottom), (f.x - 2.0, f.y + 4.0, f.top + 1.0), (f.x + 24.0, f.y + 3.0, f.bottom - 1.0)])
    cam = cameras.add_camera(scene, "HIGH", 35.0, "PC check falling water", points=pts)
    OF.look_up_the_stream(cam, first)
    _small_output(scene.fresing)
    scene.fresing.use_gpu = False
    scene.frame_set(40)
    pic_path = os.path.join(ctx.work, "falling_water.png")
    info = render.render_still(scene, scene.fresing, "draft", filepath=pic_path)
    ctx.picture(pic_path, "falling_water", "A waterfall and a weir on a stream (processor, draft)", model_check=False)
    return f"{OF.check_text(scene)}; back after reopening; render {info['seconds']} s"


@line("scene.roads", "Roads on the ground: a street, a side street joined to it, a country road", "0.2.570",
      what="The roads of the Surroundings maker's Outdoor ground (task 0629b): on the test crane's terrain a street with "
           "kerbs and pavements, a side street joined to it at a slant and a country road with edge lines, each drawn "
           "as a ribbon of its own; the ground faces under them hidden, none missing and none showing through (rays "
           "straight down, the T-junction included), a point of the side street dragged (the time), saved and opened "
           "again; rendered small (processor, draft): judge the grey roads with white lines on the green ground, the "
           "side street's kerbs turning onto the street, no green showing through", order=2588)
def roads_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, maker_roads as MR, maker_terrain as M, render
    scene = ctx.fresh(CRANE_A)
    t = M.set_up_test(scene)
    t0 = _time.perf_counter()
    MR.set_up_test(scene)
    ctx.metric("roads.add3", _time.perf_counter() - t0, "s")
    got = MR.check_test(scene)
    _check(got[0] == 3, f"{got[0]} road ribbons instead of 3 (street, side street, country road)")
    _check(got[2] > 1000, f"only {got[2]} ground faces are hidden under the roads")
    _check(all(ob.hide_select for ob in MR.ribbons(scene)), "a road ribbon can be clicked (it must not be selectable)")
    miss = MR.ground_missing(scene)
    _check(miss == 0, f"{miss} places under the roads have neither ground nor road (a hole)")
    up = MR.ground_through(scene)
    _check(up < 0.0, f"the ground comes {up:.1f} mm above a road somewhere: it shows through")
    side = t.stamp("Side street")
    x, y = side.points[0]
    t0 = _time.perf_counter()
    MR.drag_point(scene, "Side street", 0, (x + 2.0, y))
    drag = _time.perf_counter() - t0
    ctx.metric("roads.drag", drag, "s")
    _check(MR.ground_missing(scene) == 0 and MR.ground_through(scene) < 0.0,
           "after dragging the side street the ground shows through it or has a hole")
    want = MR.check_test(scene)
    blend = os.path.join(ctx.work, "scene_roads.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(MR.check_test(scene) == want, f"the roads differ after saving and opening: {MR.check_test(scene)} "
                                         f"instead of {want}")
    _check(MR.ground_missing(scene) == 0, "after opening the project the ground under a road has a hole")
    note = MR.check_text(scene)
    t = M.current(scene)
    p = MR._rel(t, ((-26.0, -40.0), (26.0, -40.0), (-26.0, -10.0), (26.0, -10.0)))
    z = float(np.mean(t.height_fine(np.array([q[0] for q in p]), np.array([q[1] for q in p]))))
    pts = np.array([(x, y, z) for x, y in p] + [(p[0][0], p[0][1], z + 2.0)])
    cameras.add_camera(scene, "HIGH", 35.0, "PC check roads", points=pts)
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "scene_roads.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "scene_roads", "Roads on the ground round the test crane (processor, draft)",
                model_check=False)
    return f"{note}; a drag {drag:.2f} s; render {info['seconds']} s"


@line("scene.roads_edit", "Outdoor > Roads: a road drawn, joined, dragged, pinned; it follows a brush stroke", "0.2.631",
      what="The Roads step of the Surroundings maker's Outdoor tab (task 0629c) through its own functions, on the test "
           "crane's terrain: a street drawn, a lane whose end lands on it (joined), the lane's end pulled off (it lets "
           "go) and dropped back on (joined again), an end just over the street refused in words with nothing changed "
           "(no room for a crossing), a point pinned (Follow the ground goes off), a brush stroke beside the street (its heights follow "
           "at the stroke's end), the kinds kept after saving and opening; the time of a drag", order=2589)
def roads_edit_line(ctx):
    import time as _time

    import bpy

    from ...blender import maker_roads as MR, maker_terrain as M, ops_maker_roads as OR
    from ...core.terrain import TerrainError
    scene = ctx.fresh(CRANE_A)
    t = M.set_up_test(scene)

    def at(*p):
        return MR._rel(t, (p,))[0]
    main = OR.draw(scene, "street", (at(-54, -22), at(0, -25), at(54, -22)))
    side = OR.draw(scene, "lane", (at(10, -54), at(8, -40), at(5, -26)), end=main)
    _check(OR.road(scene, side).joins == ("", main), "the lane did not join the street")
    OR.shift(scene, side, 2, at(5, -37))
    _check(OR.road(scene, side).joins == ("", ""), "the lane's end pulled off the street is still joined")
    t0 = _time.perf_counter()
    OR.shift(scene, side, 2, at(5, -25))
    drag = _time.perf_counter() - t0
    ctx.metric("roads.step_drag", drag, "s")
    _check(OR.road(scene, side).joins == ("", main), "the lane's end dropped on the street did not join it")
    was = OR.snapshot(scene)
    try:
        OR.shift(scene, side, 2, at(5, -16))
    except TerrainError as exc:
        words = str(exc)
    else:
        raise RuntimeError("a lane that ends just over the street was not refused")
    _check(OR.snapshot(scene) == was, f"a refused drag changed a road ({words})")
    OR.toggle_pin(scene, side, 0)
    _check(not OR.road(scene, side).follow and len(OR.road(scene, side).pins) == 2, "the lane's start is not pinned")
    before = sum(OR.road(scene, main).levels)
    x, y = at(-35, -24)
    for _ in range(4):
        t.dab("raise", x, y, 12.0, 0.8)
    M.update(scene)
    MR.stroke_end(scene)
    _check(sum(OR.road(scene, main).levels) > before + 0.5, "the street did not follow the raised ground")
    miss = MR.ground_missing(scene)
    _check(miss == 0, f"{miss} places under the roads have neither ground nor road (a hole)")
    blend = os.path.join(ctx.work, "scene_roads_edit.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    kinds = [r.kind for r in MR.roads(bpy.context.scene)]
    _check(kinds == ["street", "lane"], f"after opening the project the roads are {kinds}, not a street and a lane")
    return f"joined, let go and joined again; refused: \"{words}\"; a drag {drag:.2f} s"


@line("scene.road_junctions", "Outdoor > Roads: two roads that cross, and a roundabout", "0.2.653",
      what="The Roads step (task 0629d) through its own functions, on the test crane's terrain, as in the "
           "Netherlands: a street drawn over a street makes a crossing (four arms, red cycle paths, green corner islands, "
           "zebras), a third one over it is made a roundabout (flower bed, lorry strip, cycle path round it, signs). Every "
           "other country's look and back. No step over 1 mm at a seam, no hole and no ground showing "
           "through; the roundabout's middle dragged (the time), saved and opened again; rendered small (processor, "
           "draft): judge the crossing on the left and the roundabout on the right: red cycle paths, white zebras, "
           "light kerbs round every corner and island, no green showing through the road", order=2594)
def road_junctions_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, maker_roads as MR, maker_terrain as M, ops_maker_roads as OR, render
    scene = ctx.fresh(CRANE_A)
    M.set_up_test(scene)
    t0 = _time.perf_counter()
    MR.set_up_junctions(scene)
    ctx.metric("roads.junctions", _time.perf_counter() - t0, "s")
    note = MR.check_junctions(scene)

    def sound(when):
        step, miss, up = MR.seam_step(scene), MR.ground_missing(scene), MR.ground_through(scene)
        _check(step < 1.0, f"{when} there is a step of {step} mm between a road and its crossing or roundabout")
        _check(miss == 0, f"{when} {miss} places have neither ground nor road (a hole)")
        _check(up < 0.0, f"{when} the ground comes {up:.1f} mm above a road somewhere: it shows through")
    sound("after drawing")
    j = next(j for j in MR.junctions(scene) if j.kind == "roundabout")
    x, y = j.at
    t0 = _time.perf_counter()
    OR.change_junction(scene, j.id, at=(x - 3.0, y + 2.0))
    drag = _time.perf_counter() - t0
    ctx.metric("roads.junction_drag", drag, "s")
    sound("after moving the roundabout")
    OR.change_junction(scene, j.id, at=(x, y))
    t0 = _time.perf_counter()
    for cid in ("DE", "GB", "FR", "US", "NL"):
        words = OR.set_country(scene, cid)
        _check(words == "", f"the look of {cid}: {words}")
        _check(MR.seam_step(scene) < 1.0, f"the look of {cid} makes a step at a seam")
    ctx.metric("roads.country", (_time.perf_counter() - t0) / 5, "s")
    sound("after the other countries")
    want = OR.snapshot(scene)
    blend = os.path.join(ctx.work, "scene_road_junctions.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(OR.snapshot(scene) == want, "the roads and junctions differ after saving and opening")
    _check(MR.ground_missing(scene) == 0, "after opening the project the ground under a road has a hole")
    s = scene.fresing
    _small_output(s)                                              # (first: a new format frames the model again)
    cameras.add_camera(scene, "HIGH", 35.0, "PC check junctions", points=MR.junction_view(scene))
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "scene_road_junctions.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "scene_road_junctions", "A crossing and a roundabout on the ground (processor, draft)",
                model_check=False)
    return f"{note}; moving the roundabout {drag:.2f} s; render {info['seconds']} s"


@line("scene.road_shapes", "Outdoor > Roads: two roads that cross, what fits there, and a change of shape", "0.2.745",
      what="The Roads step (task 0629f) through its own functions, on the test crane's terrain, which grows for it: a motorway, a "
           "country road drawn over it at an angle, What fits here (the shapes with their size, height and metres of bridge), a half "
           "cloverleaf put on the two roads; then larger, the motorway on top, three lanes each way (the time of each), and another "
           "shape. No hole and no ground showing through; every sentence about a limit; rendered small (processor, draft): "
           "judge the two loops beside the bridge, the roundabouts, the signs at the exits and the arrows on the exit lanes",
      order=2598)
def road_shapes_line(ctx):
    import time as _time

    import bpy

    from ...blender import cameras, maker_roads as MR, ops_maker_interchange as OI, ops_maker_roads as OR, render
    scene = ctx.fresh(CRANE_A)
    t0 = _time.perf_counter()
    iv, rows = MR.set_up_crossing(scene, "half_across", step=2.0)
    ctx.metric("roads.crossing", _time.perf_counter() - t0, "s")
    fits = [d for d in rows if d["why"] is None]
    _check(len(fits) >= 4, f"only {len(fits)} shapes fit on open ground")
    size = [d["long"] * d["wide"] for d in fits]
    _check(size == sorted(size), "the shapes are not in order, smallest first")
    _check(all(OI.row_words(d) for d in fits), "a row has no words")
    first = MR.check_interchange(scene)
    times = []
    for change in ({"size": 1.2}, {"size": 1.0, "top": "motorway"}, {"form": "diamond", "top": "second", "lanes": 3}):
        t0 = _time.perf_counter()
        OR.change_interchange(scene, iv.id, **change)
        times.append(_time.perf_counter() - t0)
        MR.check_interchange(scene)
    ctx.metric("roads.interchange_change", max(times), "s")
    OR.change_interchange(scene, iv.id, form="half_across", lanes=2)
    s = scene.fresing
    _small_output(s, 960, 540)                                              # (first: a new format frames the model again)
    cameras.add_camera(scene, "HIGH", 35.0, "PC check shapes", points=MR.interchange_view(scene, 200.0))
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "scene_road_shapes.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "scene_road_shapes", "A half cloverleaf put on two roads (processor, draft)", model_check=False)
    bpy.context.view_layer.update()
    return f"{len(fits)} shapes fit; {first}; slowest change {max(times):.1f} s; render {info['seconds']} s"


@line("scene.road_interchange", "Outdoor > Roads: a motorway with an interchange, and a bridge", "0.2.729",
      what="The Roads step (task 0629e) through its own functions, on the test crane's terrain, which grows for it: a diamond "
           "put down (the time), a country road drawn on from its end, a lane drawn over the motorway (a bridge), the "
           "interchange moved 15 m (the time) with its roads. No hole and no ground showing through; the free height under the "
           "bridges; saved and opened again; rendered small (processor, draft): judge the motorway with its guard rails, the "
           "concrete bridge, the two roundabouts and the slip roads, no green showing through a road", order=2597)
def road_interchange_line(ctx):
    import time as _time

    import bpy

    from ...blender import cameras, maker_roads as MR, maker_terrain as M, ops_maker_roads as OR, render
    scene = ctx.fresh(CRANE_A)
    M.set_up_test(scene)
    t0 = _time.perf_counter()
    iv = MR.set_up_interchange(scene)[0]
    ctx.metric("roads.interchange", _time.perf_counter() - t0, "s")
    lay = iv.layout()
    ends = [p for p in lay.ports if p.motorway]
    along = ends[1]
    out = lambda a, b: (along.at[0] + along.out[0] * a - along.out[1] * b, along.at[1] + along.out[1] * a + along.out[0] * b)  # noqa: E731
    t = M.current(scene)
    room = min(max(0.0, t.rect[2] - along.at[0]) if along.out[0] > 0 else along.at[0] - t.rect[0], 400.0)
    if room < 130.0:                                             # (the ground a little further that way)
        M.make_room(scene, (along.at[0] - 10.0, along.at[1] - 140.0, along.at[0] + along.out[0] * 160.0, along.at[1] + 140.0)
                    if along.out[0] > 0 else (along.at[0] - 160.0, along.at[1] - 140.0, along.at[0] + 10.0, along.at[1] + 140.0))
    m = OR.draw(scene, "motorway", [along.at, out(150.0, 0.0)], iv.id)
    lane = OR.draw(scene, "lane", [out(80.0, -125.0), out(80.0, 125.0)])
    over = OR.road(scene, lane)
    _check(over is not None and over.over == (m,), "the lane drawn over the motorway is no bridge")

    def sound(when):
        miss, up = MR.ground_missing(scene, most=2000), MR.ground_through(scene, 1500)
        _check(miss == 0, f"{when} {miss} places have neither ground nor road (a hole)")
        _check(up < 0.0, f"{when} the ground comes {up:.1f} mm above a road somewhere: it shows through")
    sound("after drawing")
    note = MR.check_interchange(scene)
    under = OR.road(scene, m)
    a, b, z = over.decks[0]
    p = over.line().at([0.5 * (a + b)])[0]
    free = z - float(under.z_centre(under.locate(p[:, 0], p[:, 1])[0])[0]) - 1.2
    _check(free > 5.4, f"only {free:.2f} m are free under the lane's bridge")
    x, y = iv.at
    t0 = _time.perf_counter()
    OR.change_interchange(scene, iv.id, at=(x + 9.0, y - 12.0))
    drag = _time.perf_counter() - t0
    ctx.metric("roads.interchange_move", drag, "s")
    sound("after moving the interchange")
    want = OR.snapshot(scene)
    blend = os.path.join(ctx.work, "scene_road_interchange.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(OR.snapshot(scene) == want, "the roads and the interchange differ after saving and opening")
    _check(MR.ground_missing(scene, most=1000) == 0, "after opening the project the ground under a road has a hole")
    s = scene.fresing
    _small_output(s, 960, 540)                                              # (first: a new format frames the model again)
    cameras.add_camera(scene, "HIGH", 35.0, "PC check interchange", points=MR.interchange_view(scene))
    s.use_gpu = False
    pic_path = os.path.join(ctx.work, "scene_road_interchange.png")
    info = render.render_still(scene, s, "draft", filepath=pic_path)
    ctx.picture(pic_path, "scene_road_interchange", "A motorway with a diamond interchange (processor, draft)",
                model_check=False)
    return f"{note}; {free:.1f} m free under the lane's bridge; moving it {drag:.1f} s; render {info['seconds']} s"


@line("scene.screens", "Screens: a video plays on the control panel's screen face", "0.2.515",
      what="Fresing > 5 Scene & Render > Screens: a screen on the test mill's control panel (the recessed 340 x 270 mm "
           "face) playing the shipped test video, a made-up machine display with its frame number as 12 black and "
           "white blocks along the bottom edge. Ten frames of the animation are rendered small (processor) and the "
           "frame number read back from each picture must be the video frame the screen's own keys give (on Windows "
           "this proves the shipped H.264 video decodes); the cost of reading one video frame is measured. Judge the "
           "last picture: a bright display with two round gauges and a trend line, not black or pink",
      order=2590)
def screens_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import screens
    from ...core import screens as core
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    it = screens.set_up_test_model(scene)
    path = screens.video_path(it)
    _check(bool(path) and os.path.isfile(path), "the screen's video was not written out")
    t0 = _time.perf_counter()
    px = screens.frame_pixels(path, 25)
    ctx.metric("screens.decode_frame", (_time.perf_counter() - t0) * 1000.0, "ms")
    _check(core.frame_code(px[:, :, :3]) == 25, "the video's frame 25 does not carry its own number")
    scene.frame_start, scene.frame_end = 1, 100
    cam = bpy.data.objects.new("PC check screen", bpy.data.cameras.new("PC check screen"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 0.31
    cam.location = (1.52, -1.2, 1.565)             # in front of the panel, looking along +y with z up
    cam.rotation_euler = (np.pi / 2, 0.0, 0.0)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("PC check world")
    scene.world.color = (0, 0, 0)
    seen, cost = [], []
    last = ""
    for k in range(10):
        frame = 1 + 10 * k
        scene.frame_set(frame)
        last = os.path.join(ctx.work, f"screens_{frame}.png")
        r.filepath = last
        t0 = _time.perf_counter()
        bpy.ops.render.render(write_still=True)
        cost.append(_time.perf_counter() - t0)
        img = bpy.data.images.load(last, check_existing=False)
        w, h = img.size
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
        seen.append((frame, core.frame_code(a.reshape(h, w, 4)[::-1, :, :3]), screens.shows(scene, it, frame).video_frame))
    bad = [(f, got, want) for f, got, want in seen if got != want]
    _check(not bad, "frame / read back from the render / the screen's own key: " + ", ".join(map(str, bad)))
    _check(len({got for _f, got, _w in seen}) == 10, "the video did not move between the ten frames")
    ctx.metric("screens.render", float(np.mean(cost)), "s")
    ctx.picture(last, "screens", "The control panel's screen at frame 91 (processor, 320 px)", model_check=False)
    return f"ten frames read back right ({seen[0][1]} … {seen[-1][1]}); a render {np.mean(cost):.2f} s each"


@line("scene.screen_step", "Screen steps: an animation plays, pauses and switches off the screen", "0.2.526",
      what="Fresing > 6 Animation > Add step > Screen: an animation with three Screen steps on the test mill's control "
           "panel screen (Play from 0:03 at 1 s, Pause at 2 s, Off at 3 s) is built, and three frames are rendered "
           "small (processor): ten frames after the play step the frame number read back from the picture is video "
           "frame 85, after the pause it stays 100, after Off the screen is dark. Judge the picture (the paused "
           "frame): a bright display, its frame number blocks reading 100, not black or pink",
      order=2591)
def screen_step_line(ctx):
    import bpy
    import numpy as np

    from ...blender import animation, screens
    from ...core import screens as core
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    it = screens.set_up_test_model(scene)
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "PC check screen steps", "25", 1.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for start, do, at in ((1.0, "PLAY", 3.0), (2.0, "PAUSE", 0.0), (3.0, "OFF", 0.0)):
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
        b.scr_key, b.scr_do, b.scr_at, b.scr_speed = it.key, do, at, 1.0
    animation.bake(scene, a)
    _check(scene.fresing.anim_baked == a.name, "Build animation did not build the Screen steps")
    cam = bpy.data.objects.new("PC check screen step", bpy.data.cameras.new("PC check screen step"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 0.31
    cam.location = (1.52, -1.2, 1.565)
    cam.rotation_euler = (np.pi / 2, 0.0, 0.0)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("PC check world")
    scene.world.color = (0, 0, 0)
    got, last = {}, ""
    for frame in (36, 70, 90):                    # playing 10 frames in / paused since 2 s / off since 3 s
        scene.frame_set(frame)
        last = os.path.join(ctx.work, f"screen_step_{frame}.png")
        r.filepath = last
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(last, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        px = px.reshape(h, w, 4)[::-1, :, :3]
        got[frame] = (core.frame_code(px), float((px.max(axis=2) > 0.6).mean()))   # share of bright pixels (1 sample: noise)
        if frame == 70:
            keep = last
    _check(abs(got[36][0] - 85) <= 1, f"10 frames after the Play step the picture reads video frame {got[36][0]}, "
           "expected 85 (the step plays from 0:03)")
    _check(abs(got[70][0] - 100) <= 1, f"after the Pause step the picture reads video frame {got[70][0]}, expected "
           "100 (the screen should stand still)")
    _check(got[70][1] > 0.03 and got[90][1] < got[70][1] * 0.3,
           f"after the Off step the screen is not dark (bright share {got[90][1]:.3f} against {got[70][1]:.3f})")
    ctx.picture(keep, "screen_step", "The screen paused at 2 s: video frame 100 (processor, 320 px)", model_check=False)
    return f"play from 0:03 reads {got[36][0]}, paused reads {got[70][0]}, Off is dark"


@line("scene.screens_pause", "Screens: Pause the screens holds the picture; a project saved paused opens playing",
      "0.2.553",
      what="Lead motions (top bar) > Pause the screens: the test mill's control panel screen plays the shipped test "
           "video; at frame 30 the button pauses every screen and the time line goes on to frame 60 – a small render "
           "(processor) there must read back the same video frame as at frame 30; Play the screens again and frame 60 "
           "reads its own frame. The project is saved while paused and opened again: it must play. Judge the "
           "picture (frame 60, paused): a bright display, its frame number blocks reading about 30, not black or pink",
      order=2592)
def screens_pause_line(ctx):
    import bpy
    import numpy as np

    from ...blender import screens
    from ...core import screens as core
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    it = screens.set_up_test_model(scene)
    key = it.key
    scene.frame_start, scene.frame_end = 1, 100
    cam = bpy.data.objects.new("PC check screen pause", bpy.data.cameras.new("PC check screen pause"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 0.31
    cam.location = (1.52, -1.2, 1.565)             # in front of the panel, looking along +y with z up
    cam.rotation_euler = (np.pi / 2, 0.0, 0.0)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("PC check world")
    scene.world.color = (0, 0, 0)

    def code(frame, tag):
        scene.frame_set(frame)
        path = os.path.join(ctx.work, f"screens_pause_{tag}.png")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return core.frame_code(px.reshape(h, w, 4)[::-1, :, :3]), path

    at30, _p = code(30, "30")
    scene.frame_set(30)
    _check(bpy.ops.fresing.screen_pause_all() == {"FINISHED"} and screens.paused(), "Pause the screens did nothing")
    held, keep = code(60, "60_paused")
    _check(held == at30, f"paused at frame 30 (video frame {at30}), frame 60 reads video frame {held}")
    blend = os.path.join(ctx.work, "screens_paused.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    _check(screens.paused(), "saving took the pause off the open project")
    bpy.ops.fresing.screen_pause_all()
    playing, _p = code(60, "60_playing")
    _check(playing == screens.shows(scene, screens.find(key)[1], 60).video_frame,
           f"after Play the screens frame 60 reads {playing}, its keys say "
           f"{screens.shows(scene, screens.find(key)[1], 60).video_frame}")
    bpy.ops.wm.open_mainfile(filepath=blend)
    _check(not screens.paused(), "the project saved while paused opened paused")
    ctx.picture(keep, "screens_pause", "The screen paused at frame 30, shown at frame 60 (processor, 320 px)",
                model_check=False)
    return f"paused at {at30}, frame 60 holds {held}; playing again {playing}; the saved project opens playing"


@line("scene.screens_shape", "Screens: Shape – a corner of the screen dragged, it stays on its face, Ctrl+Z", "0.2.521",
      what="Fresing > 5 Scene & Render > Screens > Shape in the view: the screen on the test mill's control panel has a "
           "corner dragged by Shape's own call – inwards with its shape kept, then far out with a free shape (Shift). "
           "It must keep its shape, stop at the face's border and never leave the face; one Ctrl+Z puts the drag back "
           "and Ctrl+Shift+Z brings it again. The time of one step while the mouse moves is measured",
      order=2593)
def screens_shape_line(ctx):
    import time as _time

    import bpy

    from ...blender import ops_screen_shape as shape
    from ...blender import screens
    from ...blender.ops_panels import undo_step
    from ...core import screens as core
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    it = screens.set_up_test_model(scene)
    key = it.key
    outer, holes = shape.outline(it)
    r0 = core.Rect(*it.rect)
    _check(core.rect_in(r0, outer, holes), "the fitted screen is not on its face")
    undo_step("PC check: a screen")
    r = bpy.ops.fresing.screen_drag(key=key, handle=2, to=(r0.x0 + r0.w * 0.6, r0.y0 + r0.h * 0.9))
    _check(r == {"FINISHED"}, f"Shape's drag did not run ({r})")
    undo_step(shape.UNDO_TEXT)                            # as Shape does after every drag
    it = screens.find(key)[1]
    r1 = core.Rect(*it.rect)
    _check(abs(r1.w / r1.h - r0.w / r0.h) < 1e-6 * (r0.w / r0.h) and r1.w < r0.w * 0.95,
           f"a corner pulled in did not keep the shape ({r1.w * 1000:.0f} x {r1.h * 1000:.0f} mm)")
    _check(abs(r1.x0 - r0.x0) < 1e-9 and abs(r1.y0 - r0.y0) < 1e-9, "the opposite corner moved")
    _check(bpy.ops.ed.undo() == {"FINISHED"}, "Ctrl+Z did not run")
    it = screens.find(key)[1]
    _check(it is not None and abs(it.rect[2] - r0.x1) < 1e-6, "one Ctrl+Z did not put the drag back")
    _check(bpy.ops.ed.redo() == {"FINISHED"}, "Ctrl+Shift+Z did not run")
    it = screens.find(key)[1]
    _check(abs(it.rect[2] - r1.x1) < 1e-6, "Ctrl+Shift+Z did not bring the drag again")
    bpy.ops.fresing.screen_drag(key=key, handle=2, to=(r0.x1 + 5.0, r0.y1 + 5.0), free=True)
    it = screens.find(key)[1]
    r2 = core.Rect(*it.rect)
    _check(core.rect_in(r2, outer, holes) and r2.w >= r1.w and r2.h >= r1.h,
           f"a corner dragged far out left the face or shrank ({r2.w * 1000:.0f} x {r2.h * 1000:.0f} mm)")
    names = [o.name for o in screens.objects_of(it)]
    ts = []
    for k in range(20):
        t0 = _time.perf_counter()
        to = (r1.x0 + r1.w * (0.5 + 0.02 * k), r1.y0 + r1.h * (0.5 + 0.02 * k))
        shape.drag(it, 2, to, start=r2, now=core.Rect(*it.rect), shape=(outer, holes), names=names)
        bpy.context.view_layer.update()
        ts.append((_time.perf_counter() - t0) * 1000.0)
    shape.finish(it, core.Rect(*it.rect), names)
    ts.sort()
    ctx.metric("screens.shape_step", ts[len(ts) // 2], "ms")
    return (f"pulled in to {core.shape_text(r1)}, shape kept; one Ctrl+Z back, Ctrl+Shift+Z again; far out it stops "
            f"at the face's border ({core.shape_text(r2)}); a step while dragging {ts[len(ts) // 2]:.1f} ms")


@line("scene.screens_ready", "Ready-made screens: an HMI and a 2 x 2 video wall play the test video", "0.2.520",
      what="Fresing > 5 Scene & Render > Screens > Add ready-made screen: behind the test mill a 15.6 inch HMI touch "
           "panel (its back on an imagined wall) and a video wall of 2 x 2 32 inch wall TVs, one picture over the "
           "whole wall, both made by the app and playing the shipped test video. One second into the animation each "
           "must show the video frame its own keys give (the frame number in the video's own picture is read back). "
           "The HMI is made 21 inch and back: its screen and video stay. The time to add and to resize is measured. "
           "Judge the picture: a dark grey panel and a wall of four TVs with thin black seams, each showing the "
           "machine display – not black, not pink",
      order=2595)
def screens_ready_line(ctx):
    import time as _time

    import bpy
    import numpy as np

    from ...blender import cameras, screen_models, screens
    scene = ctx.fresh(os.path.join(DATA, "test_mill_cabinet.step"))
    scene.frame_start, scene.frame_end = 1, 100
    t0 = _time.perf_counter()
    hmi, wall = screen_models.set_up_test(scene)
    ctx.metric("screens_ready.add_two", (_time.perf_counter() - t0) * 1000.0, "ms")
    key = hmi.fresing_screens[0].key
    t0 = _time.perf_counter()
    hmi.fresing_screen_model.size = "21"
    ctx.metric("screens_ready.resize", (_time.perf_counter() - t0) * 1000.0, "ms")
    _check(hmi.fresing_screens[0].key == key and screens.video_path(hmi.fresing_screens[0]),
           "the HMI lost its screen or its video when it was made 21 inch")
    _check("21″" in hmi[screen_models.build.PROP_NAME], f"the HMI is called {hmi[screen_models.build.PROP_NAME]!r}")
    hmi.fresing_screen_model.size = "15.6"
    said = screen_models.check_test(scene)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 4, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 480, 270, 100
    cam = cameras.add_camera(scene, "BACK", 50.0, "PC check ready-made", points=screen_models.test_camera_points(scene),
                             margin=1.15)
    scene.camera = cam
    scene.frame_set(scene.frame_start + 25)
    out = os.path.join(ctx.work, "screens_ready.png")
    r.filepath = out
    t0 = _time.perf_counter()
    bpy.ops.render.render(write_still=True)
    ctx.metric("screens_ready.render", _time.perf_counter() - t0, "s")
    img = bpy.data.images.load(out, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    rgb = a.reshape(h, w, 4)[:, :, :3]
    pink = float(((rgb[:, :, 0] > 0.8) & (rgb[:, :, 1] < 0.2) & (rgb[:, :, 2] > 0.8)).mean())
    _check(pink < 0.01, f"{pink:.0%} of the picture is pink (a missing texture)")
    _check(float(rgb.max()) > 0.3, "the picture is black")
    ctx.picture(out, "screens_ready", "The ready-made HMI and 2 x 2 video wall at frame 26 (processor, 480 px)",
                model_check=False)
    return said


@line("place.use_setup_on", "Use this set-up on…: one winch and one roller set up by hand, the others get the same",
      "0.2.601",
      what="The same-parts deck (4 winches – one with another motor –, 6 deck rollers, one turned round): WINCH 1's drum "
           "and brake and ROLLER 1's joint on the deck cable are put on the others that are the same; each joint sits "
           "on its own winch / roller where it stands, the odd winch is named, the turned roller still turns with the "
           "cable, one Ctrl+Z takes it away. Task 0787: six support rollers all called SUPPORT.ASM under a carousel, "
           "at 2 m and 3.5 m – the copies are named by place and the outer ones get their own ratio. Task 0835c: the turned "
           "roller's lowest and highest limit swap, and a second look lists nothing twice", order=2005)
def place_use_setup_on(ctx):
    from mathutils import Vector

    from ...blender import joints, same_setup
    from ..checks import SAME_PARTS
    scene = ctx.fresh(SAME_PARTS)
    st = same_setup.set_up_test_model(scene)
    own = joints.find(scene, st["roller_joint"])
    own.use_limits, own.rot_min, own.rot_max = True, -1.0, 4.0
    f = same_setup.find(scene, st["winch"])
    ctx.metric("find the same winches", f["seconds"], "s")
    _check([d["label"] for d in f["same"]] == ["WINCH 2", "WINCH 3", "WINCH 4"],
           f"the same winches found: {[d['label'] for d in f['same']]}")
    _check([n for n, _w in f["not_same"]] == ["WINCH 5"], f"not the same: {f['not_same']}")
    r = same_setup.apply(scene, st["winch"], [d["name"] for d in f["same"]])
    fr = same_setup.find(scene, st["roller"])
    rr = same_setup.apply(scene, st["roller"], [d["name"] for d in fr["same"]])
    _check(r["joints"] == 6 and rr["joints"] == 5, f"joints put on: {r['joints']} on winches, {rr['joints']} on rollers")
    _update()
    far = []
    for d in f["same"]:
        top = scene.objects[d["name"]]
        j = joints.find(scene, f"Drum ({d['label']})")
        want = top.matrix_world.translation.copy()
        want.z = 0.6
        if (j.frame.matrix_world.translation - want).length > 1e-4:
            far.append(d["label"])
    _check(not far, f"the drum joint is not on the drum of {', '.join(far)}")
    cable = joints.find(scene, st["cable"])
    spin = []
    for k in range(1, 7):
        j = joints.find(scene, st["roller_joint"] if k == 1 else f"Roller (ROLLER {k})")
        spin.append((j.frame.matrix_world.to_3x3() @ Vector((0, 0, 1))) * j.couple_ratio)
        _check(j.follows == cable.name, f"{j.name} does not turn with the deck cable")
    _check(all((v - spin[0]).length < 1e-3 for v in spin), "a roller turns the other way round with the cable")
    lim = {k: tuple(round(v, 3) for v in (joints.find(scene, f"Roller (ROLLER {k})").rot_min,
                                          joints.find(scene, f"Roller (ROLLER {k})").rot_max)) for k in (3, 4)}
    _check(lim == {3: (-1.0, 4.0), 4: (-4.0, 1.0)}, f"limits of ROLLER 3 and the turned ROLLER 4: {lim}")
    again = same_setup.find(scene, st["roller"])
    _check(not again["same"] and len(again["busy"]) == 5, f"a second look still lists {len(again['same'])} rollers")
    fs = same_setup.find(scene, st["support"])
    rs = same_setup.apply(scene, st["support"], [d["name"] for d in fs["same"]])
    names = sorted(j.name for j in scene.fresing.joints if j.follows == st["carousel"] and j.name != st["support_joint"])
    _check(len(names) == 5 and all(n.startswith("Support – no.") or n.startswith("Support – row") for n in names),
           f"the support rollers' joints are not named by place: {names}")
    ratios = sorted(round(abs(joints.find(scene, n).couple_ratio), 2) for n in names)
    _check(ratios == [16.67, 16.67, 29.17, 29.17, 29.17] and not rs["unsure"],
           f"the support rollers' ratios (2 m: 16.67, 3.5 m: 29.17): {ratios}")
    return (f"3 winches and 5 rollers set up from one each ({f['seconds'] * 1000:.0f} ms to find them); 5 support "
            f"rollers named by place, ratios {', '.join(str(x) for x in ratios)}")



@line("place.pattern", "Pattern…: copies in a row, a grid, a circle and along a line, light and working", "0.2.639",
      what="The test crane with its joint: each layout with light copies and with working copies stands where its numbers "
           "say; light copies are one object each and follow the original's boom; working copies have their own joints; "
           "the number changed later keeps the copies that stay; Remove pattern leaves nothing behind. Speed: 100 light "
           "copies and 10 working copies", order=2007)
def place_pattern(ctx):
    import bpy
    from mathutils import Matrix

    from ...blender import build, joints, pattern
    scene = ctx.fresh(CRANE_A)
    boom = _boom_joint(scene)
    boom = getattr(boom, "name", boom)
    src = build.model_roots(scene)[0]
    n0, nj = len(scene.objects), len(scene.fresing.joints)
    layouts = ({"layout": "ROW", "count": 4, "dist": 12.0},
               {"layout": "GRID", "count": 2, "count2": 2, "dist": 12.0, "dist2": 12.0},
               {"layout": "CIRCLE", "count": 4, "radius": 20.0},
               {"layout": "LINE", "count": 3, "measure": "TOTAL", "line": ((0, 20, 0), (30, 20, 0), (30, 50, 0))})
    foot, size = pattern.box(scene, src)

    def off(a, b, cols=4):
        return max(abs(a[i][j] - b[i][j]) for i in range(3) for j in range(cols))
    for s in layouts:
        slots = pattern.places_of(scene, pattern.settings_of(s), foot, size, False)
        want = [Matrix(pattern.core.matrix(k, foot)) for k in slots]
        for kind in ("LIGHT", "WORKING"):
            p = pattern.make(scene, src, s, kind)
            _update()
            got = [pattern.shift(c.ob) if kind == "LIGHT" else c.ob.matrix_world @ src.matrix_world.inverted()
                   for c in p.copies]
            _check(len(got) == 3 and all(off(g, w) < 1e-3 for g, w in zip(got, want)),
                   f"{s['layout']} {kind}: a copy stands wrong")
            if kind == "WORKING":
                _check(len(scene.fresing.joints) == 4 * nj, f"{len(scene.fresing.joints)} joints, not {4 * nj}")
            pattern.remove_pattern(scene, p)
            _check(len(scene.objects) == n0 and not len(scene.fresing.patterns), "Remove pattern left something behind")
    p = pattern.make(scene, src, layouts[0], "LIGHT")
    joints.set_value(joints.find(scene, boom), 0.3)
    _update()
    part = _ob(scene, "BOOM")
    dg = bpy.context.evaluated_depsgraph_get()
    drawn = [i.matrix_world.copy() for i in dg.object_instances if i.is_instance and i.object.original == part]
    _check(len(drawn) == 3 and all(off(m, part.matrix_world, 3) < 1e-3 for m in drawn),
           "the light copies do not show the original's boom up")
    keep = [c.ob.name for c in p.copies]
    p = pattern.change(scene, p, {**pattern.settings_of(p), "count": 6})
    _check([c.ob.name for c in p.copies][:3] == keep and len(p.copies) == 5, "Change… did not keep the copies")
    pattern.remove_pattern(scene, p)
    t0 = time.perf_counter()
    p = pattern.make(scene, src, {"layout": "GRID", "count": 10, "count2": 10, "dist": 12.0, "dist2": 12.0}, "LIGHT")
    light = time.perf_counter() - t0
    ctx.metric("100 cranes, light copies", light, "s")
    _check(len(scene.objects) - n0 == 99, f"99 light copies added {len(scene.objects) - n0} objects")
    pattern.remove_pattern(scene, p)
    t0 = time.perf_counter()
    pattern.make(scene, src, {"layout": "ROW", "count": 10, "dist": 12.0}, "WORKING")
    work = time.perf_counter() - t0
    ctx.metric("10 cranes, working copies", work, "s")
    return (f"4 layouts with both kinds; 100 cranes as light copies in {light:.2f} s (99 objects), 10 as working copies in "
            f"{work:.1f} s ({len(scene.objects) - n0} objects)")


@line("scene.vehicle_lamps", "Vehicle lamps", "0.2.653",
      what="A truck, its trailer and a van (boxes) at night: headlamps light the road, stop lamps come on with "
           "Braking, indicators flash, a side light at sea is gone from the other side; Few, Normal and All; rendered "
           "small (processor, draft)", order=2630)
def scene_vehicle_lamps(ctx):
    import bpy

    from ...blender import lamps, lamps_bench
    from ...core import lamps as core
    scene = ctx.fresh(CRANE_A)
    truck, trailer, _van = lamps_bench.set_up_test(scene)
    _update()

    def lit(word):
        return sum(w > 0.0 for name, w in lamps.power_now(scene) if word in name)
    _check(lit("Dipped") >= 2, "the headlamps do not light the road at night")
    _check(lit("Stop") == 0, "a stop lamp is on while driving")
    for ob in (truck, trailer):
        lamps.set_state(ob, "BRAKING")
    _update()
    _check(lit("Stop") >= 2, "Braking lights no stop lamp")
    flash = []
    for f in range(1, 26):
        scene.frame_set(f)
        flash.append(lit("indicator") > 0)
    _check(True in flash and False in flash, "the hazard lamps do not flash")
    scene.frame_set(6)
    _check(core.seen("side_red", (1, 0, 0), (1, 1, 0)) == 1.0 and core.seen("side_red", (1, 0, 0), (1, -1, 0)) == 0.0,
           "the red side light is not seen from the ship's left side only")
    n = {}
    for v in ("FEW", "ALL", "NORMAL"):
        scene.fresing.lamp_lights = v
        n[v] = len(lamps.power_now(scene))
    _check(n["FEW"] < n["NORMAL"] < n["ALL"], f"Few, Normal, All give {n}")
    bpy.context.view_layer.update()
    _small_output(scene.fresing)
    _cpu_still(ctx, scene, "vehicle_lamps", "Vehicle lamps at night", False)
    return f"real lights: Few {n['FEW']}, Normal {n['NORMAL']}, All {n['ALL']}; stop lamps and hazard lamps work"


@line("structure.parts", "Parts library: a beam, a bolt in a hole, a wheel on a turning pin, a pipe with a bend and gears put on the crane; a new size", "0.2.669",
      what="Five parts of the library put on the test crane as the mouse does it: the bolt takes its hole's size, the wheel its pin's and turns "
           "with it, the gears get their joints; a beam gets a size typed and an odd one with Make it anyway; the time of a size; saved and opened "
           "again all still there; one click in a hole of the foot puts a bolt in all four; rendered small (processor, draft): judge the five parts, "
           "the wheel on the pin's end", order=2640)
def structure_parts(ctx):
    import bpy

    from mathutils import Vector

    from ...blender import build, logic, ops_parts as O, parts, parts_example as E, parts_put as PP, render
    from ...blender.lessons import parts as L
    from ...core import parts as core
    scene = ctx.fresh(CRANE_A, quality="draft")
    screws = [o for o in build.iter_parts(scene) if o.get(build.PROP_NAME, "").startswith(L.SCREWS)]
    logic.set_hidden_many(screws, True)                    # empty holes in the yellow foot (task 0859j)
    _update()
    eye, at = (Vector(p) for p in L.HOLE_RAY)
    k = core.get("bolt_set")
    sp = PP.under(scene, bpy.context.evaluated_depsgraph_get(), eye, at - eye, k.id, k.settle({}).s)
    _check(sp is not None and sp.how == "hole" and sp.s["n"] == 4, f"a bolt in every hole: {sp and (sp.how, sp.words, sp.note)}")
    logic.set_hidden_many(screws, False)
    _update()
    got = E.set_up_test(scene)
    _check(not E.faults(scene), "; ".join(E.faults(scene)))
    beam = got["beam"]
    O.select(bpy.context, beam)
    n = len(scene.objects)
    times = []
    for text in ("HEB 220 x 900", "IPE 300 x 1500", "HEB 210 x 1200"):
        t0 = time.perf_counter()
        bpy.context.window_manager.fr_part_text = text
        _update()
        times.append(time.perf_counter() - t0)
    ctx.metric("parts.size", max(times), "s")
    _check(parts.settings(beam)["size"] in (200, 220) and "210" in O.said(beam), "an odd size did not say which one it took")
    bpy.ops.fresing.part_anyway()
    _check(parts.settings(beam)["size"] == 210 and len(scene.objects) == n, "Make it anyway did not make the beam 210")
    E.test_camera(scene, "Parts")
    blend = os.path.join(ctx.work, "parts.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(not E.faults(scene), "after opening the project again: " + "; ".join(E.faults(scene)))
    _check(parts.settings(next(r for r in parts.roots(scene) if parts.data(r)["kind"] == "beam"))["size"] == 210, "the odd size was lost on saving")
    png = os.path.join(ctx.work, "parts.png")
    s = scene.fresing
    _small_output(s)
    s.use_gpu = False
    render.render_still(scene, s, "draft", filepath=png)
    ctx.picture(png, "parts", "Five parts of the library on the crane (processor, draft)", model_check=False)
    return f"5 parts; a new size in {max(times):.2f} s"


@line("structure.parts_own", "Parts library: a part kept as your own, placed again; parts saved as STEP and imported again", "0.2.701",
      what="A beam of the library kept as a small file (in the check's own folder) and put down again from it with the same size; the beam and the "
           "wheel saved as a STEP file where they stand, by the program beside the app; imported again: the same size within 0.01 mm, closed "
           "solids; the time of the writing", order=2641)
def structure_parts_own(ctx):
    import bpy
    from mathutils import Matrix, Vector

    from ...blender import build, ops_parts as O, ops_parts_own as OWN, parts, parts_example as E, parts_put as PP
    scene = ctx.fresh(CRANE_A, quality="draft")
    got = E.set_up_test(scene)
    t0 = time.perf_counter()
    note = E.keep_and_write(scene, ctx.work)
    ctx.metric("parts.step", time.perf_counter() - t0, "s")
    own = OWN.load(os.path.join(ctx.work, "Own beam" + OWN.PF.EXT))
    h = O.Hold(scene, own.kind, own=own)
    h.spot = PP.Spot("floor", h.base, Matrix.Translation((6, 0, 0)), words="on the floor")
    again, _msg = O.put_down(bpy.context, h)
    _check(parts.settings(again) == parts.settings(got["beam"]) and parts._name(again).startswith("Own beam"), "the kept beam came back otherwise")
    _update()

    def size(roots):
        P = [o.matrix_world @ Vector(c) for o in build.iter_parts(scene) if build.model_root_of(o) in roots for c in o.bound_box]
        return [1000 * (max(p[i] for p in P) - min(p[i] for p in P)) for i in range(3)]
    want, before = size([got["beam"], got["wheel"]]), {r.name for r in build.model_roots(scene)}
    bpy.ops.fresing.import_step(filepath=os.path.join(ctx.work, "Beam and wheel.step"), quality="fine")
    _update()
    new = [r for r in build.model_roots(scene) if r.name not in before]
    _check(len(new) == 1, f"{len(new)} models came in from the STEP file")
    have = size(new)
    _check(max(abs(a - b) for a, b in zip(want, have)) < 1.0, f"the STEP file came back as {have} mm instead of {want}")
    beam = next((o for o in build.iter_parts(scene) if build.model_root_of(o) == new[0] and abs(max(o.dimensions) - 1.2) < 1e-5), None)
    _check(beam is not None, "no beam of 1200 mm in the STEP file")
    return note


@line("scene.vehicles", "Vehicles: a queue in one go, one changed in place, Shuffle, saved and opened", "0.2.705",
      what="A queue of vehicles is made with one button, one of them is changed in place, Shuffle makes the others anew and leaves that one alone; 60 "
           "vehicles more with their time; saved and opened again all still there; a small picture (processor, draft): judge that every vehicle "
           "stands on the ground and looks real", order=2650)
def scene_vehicles(ctx):
    import bpy

    from ...blender import ops_vehicles as O, vehicle_sets as S, vehicles as B
    from ...core.vehicles import many as M
    scene = ctx.fresh(CRANE_A)
    t0 = time.perf_counter()
    got = O.set_up_test(scene)
    ctx.metric("vehicles.first", time.perf_counter() - t0, "s")
    _update()
    _check(not O.faults(scene), "; ".join(O.faults(scene)))
    before = {o.name: o[B.TEXT] for o in S.members(scene, got["set"])}
    hand = scene.objects[got["changed"]]
    text, at = hand[B.TEXT], tuple(hand.matrix_world.translation)
    t0 = time.perf_counter()
    S.shuffle(scene, got["set"])
    ctx.metric("vehicles.shuffle", time.perf_counter() - t0, "s")
    _update()
    _check(hand[B.TEXT] == text and tuple(hand.matrix_world.translation) == at, "Shuffle changed the vehicle that was changed by hand")
    _check({o[B.TEXT] for o in S.members(scene, got["set"])} != set(before.values()), "Shuffle made the same vehicles again")
    _small_output(scene.fresing)
    _update()
    O.test_camera(scene, "Vehicles")                                    # after the size: a new shape of the picture moves a camera
    _cpu_still(ctx, scene, "vehicles", "Vehicles of the app (processor, draft)", False)
    design = S.wishes(scene, got["set"])["design"]
    t0 = time.perf_counter()
    sid, n, _w = S.make(scene, M.ask(way="QUEUE", seed=3, number=60, design=design, line=((-1200.0, 60.0), (0.0, 60.0))))
    ctx.metric("vehicles.60_more", time.perf_counter() - t0, "s")
    _check(n == 60, f"{n} of 60 vehicles were put there")
    all_ = len(B.vehicles(scene))
    blend = os.path.join(ctx.work, "vehicles.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    _check(len(B.vehicles(bpy.context.scene)) == all_, "vehicles were lost on saving")
    return f"{all_} vehicles; saved and opened again all there"


@line("scene.rail_tracks", "Railway tracks: a main line, a yard, a street across, one more point dragged", "0.2.737",
      what="Fresing > Surroundings maker…, Outdoor > 10 Railway tracks through its own functions, beside the test crane on its terrain: two tracks of a main "
           "line, a yard of four, a street that gives way; a bend put into the line and dragged (the time); saved and opened again; rendered small (processor, "
           "draft): judge the rails and turnouts, no ground over the sleepers, the street stopping at the stones", order=2599)
def scene_rail_tracks(ctx):
    import bpy

    from ...blender import cameras, maker_rails as M
    from ...core import rail_draw as D
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "rail_draw"), "Draw a track is missing on the Outdoor tab")
    t0 = time.perf_counter()
    M.example(scene)
    ctx.metric("rail_tracks.make", time.perf_counter() - t0, "s")
    note = M.check_example(scene)
    _update()
    blend = os.path.join(ctx.work, "tracks.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(M.check_example(scene) == note, "the tracks are other ones after opening the project again")
    _small_output(scene.fresing)                                        # (first: a new shape of the picture fits the camera to the model again)
    scene.camera = cameras.add_camera(scene, "HIGH", 35.0, "PC check tracks", points=M.example_view(scene))
    info = _cpu_still(ctx, scene, "rail_tracks", "A main line, a yard, a street across (processor, draft)", model_check=False)
    t = M.worked(scene).tracks["t6"]                                    # (the yard's outermost: its far end pulled 6 m aside)
    h = next(h for h in reversed(D.handles(M.worked(scene), "t6")) if h.what in ("point", "end"))
    t0 = time.perf_counter()
    M.move(scene, "t6", h, (h.x, h.y + 6.0))
    drag = time.perf_counter() - t0
    ctx.metric("rail_tracks.move", drag, "s")
    _check(abs(M.worked(scene).tracks["t6"].line.at(t.length)[0][1] - h.y) > 3.0, "a dragged point did not move the track")
    return f"{note}; a point moved in {drag:.2f} s; render {info['seconds']} s"


@line("scene.rail_works", "Railway bridges and tunnels: a tunnel, a bridge over a street, a steel bridge, one changed", "0.2.741",
      what="Fresing > Surroundings maker…, Outdoor > 10 Railway tracks, Put it on a track through its own functions, beside the test crane on its terrain: a "
           "tunnel through a hill, a concrete bridge over a street, a steel one over a hollow; the steel one made a lattice bridge (the time) and back; saved "
           "and opened again; rendered small (processor, draft): judge the open tunnel mouth, no ground on the street, the track without a gap on the bridges",
      order=2599)
def scene_rail_works(ctx):
    import bpy

    from ...blender import cameras, maker_rail_works as K, maker_rails as M
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "rail_work_put"), "Put it on a track is missing on the Outdoor tab")
    t0 = time.perf_counter()
    K.example(scene)
    ctx.metric("rail_works.make", time.perf_counter() - t0, "s")
    note = K.check_example(scene)
    _update()
    blend = os.path.join(ctx.work, "bridges.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(K.check_example(scene) == note, "the bridges are other ones after opening the project again")
    _small_output(scene.fresing)                                        # (first: a new shape of the picture fits the camera to the model again)
    scene.camera = cameras.add_camera(scene, "HIGH", 35.0, "PC check bridges", points=K.example_view(scene))
    info = _cpu_still(ctx, scene, "rail_works", "A tunnel and a bridge over a street (processor, draft)", model_check=False)
    before, wid = M.snapshot(scene), M.kept(scene).works[-1].id
    t0 = time.perf_counter()
    K.change(scene, wid, kind="truss")
    took = time.perf_counter() - t0
    ctx.metric("rail_works.change", took, "s")
    _check(K.get(scene, wid).kind == "truss", "the steel bridge did not become a lattice bridge")
    M.put_back(scene, before)
    _check(K.check_example(scene) == note, "the steel bridge did not come back")
    return f"{note}; another kind in {took:.2f} s; render {info['seconds']} s"


@line("scene.rail_work_kinds", "Railway bridges and tunnels: every kind of bridge and tunnel mouth, the one that fits, amount and age", "0.2.759",
      what="Fresing > Surroundings maker…, Outdoor > 10 Railway tracks, on the bridges' example: the bridge over the street taken away and put again with The one "
           "that fits; the steel one made every kind that can stand there (the slowest one's time), the others refused with a sentence; the tunnel with all eight "
           "mouths; Few and Many; Old; saved and opened again; rendered small (processor, draft): judge the bridge that was proposed and what stands round it",
      order=2600)
def scene_rail_work_kinds(ctx):
    import bpy

    from ...blender import cameras, maker_rail_works as K, maker_rails as M, rail_works as RWB, rails
    from ...core import rail_work_fits as FT, rail_work_kinds as WK
    from ...core.rail_line import RailError
    scene = ctx.fresh(CRANE_A)
    made = K.example(scene)
    tunnel, _over, steel = made["works"]
    tid = made["line"][0]
    M.remove(scene, made["works"][1])
    wid, said = K.add(scene, FT.FITS, tid, 255.0)
    kind = K.get(scene, wid).kind
    _check(said.startswith("it fits "), "the app did not say why its bridge fits")
    _check(kind in WK.BRIDGES and not K.problems(scene, wid), "the bridge the app proposed over a street does not fit there")

    def faces(i):
        return len(RWB.objects(rails.collection(scene))[i].data.polygons)
    before, slow, stands, refused = M.snapshot(scene), 0.0, 0, 0
    for k in WK.BRIDGES:
        t0 = time.perf_counter()
        try:
            K.change(scene, steel, kind=k)
        except RailError as err:
            _check(len(str(err)) > 20, f"{k} was refused without a reason")
            refused += 1
            continue
        slow, stands = max(slow, time.perf_counter() - t0), stands + 1
        _check(faces(steel) > 100, f"{k} is not drawn")
    _check(stands >= 10, f"only {stands} kinds of bridge could stand over the hollow")
    ctx.metric("rail_work_kinds.slowest", slow, "s")
    M.put_back(scene, before)
    for m in WK.MOUTHS:
        K.change(scene, tunnel, mouth=m)
        _check(faces(tunnel) > 100, f"the tunnel mouth {m} is not drawn")
    K.change(scene, tunnel, mouth="stone", mouth2="rock", care="old")
    K.change(scene, wid, stuff="few")
    few = faces(wid)
    K.change(scene, wid, stuff="many")
    _check(faces(wid) > few, "Many puts no more round the bridge than Few")
    _update()
    text = rails.text(scene)
    blend = os.path.join(ctx.work, "bridge_kinds.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    _check(rails.text(scene) == text, "the bridges are other ones after opening the project again")
    _small_output(scene.fresing)                                        # (first: a new shape of the picture fits the camera to the model again)
    scene.camera = cameras.add_camera(scene, "HIGH", 35.0, "PC check kinds of bridge", points=K.example_view(scene))
    info = _cpu_still(ctx, scene, "rail_work_kinds", "The bridge the app proposed over a street, and an old tunnel (processor, draft)", model_check=False)
    return f"proposed: {WK.KINDS[kind].name.lower()}; {stands} kinds stand, {refused} refused with a reason, slowest {slow:.2f} s; render {info['seconds']} s"


@line("scene.vehicles_own", "Own vehicles: one of every type saved as a file, read back and put down; the page's picture timed", "0.2.713",
      what="A vehicle of every type is saved as Save as mine… does (in the check's own folder), read back the same, copied and renamed; one is put down "
           "from its file; the time until the page shows another colour, another grille and another body", order=2650.5)
def scene_vehicles_own(ctx):
    from ...blender import ops_vehicles as O, vehicles as B
    from ...core.vehicles import own as OW, picture as P, spec as SP
    note = O.own_test(ctx.work)
    scene = ctx.fresh(CRANE_A)
    base = next(sp for _i, _n, sp in OW.ready("truck") if sp["design"] == "truck_town")
    P.draw(P.shape(base, B._folder()), base, P.LIVE)
    body = next(i for i in ("box", "curtain", "tipper", "flat") if i != base["body"] and not SP.why_not(base, "body", i))
    grille = next(i for i in SP.field_of(base, "grille").ids() if i != SP.value(base, "grille") and not SP.why_not(base, "grille", i))
    for name, sp in (("colour", {**base, "paint": {**base["paint"], "c1": "RAL 6018"}}), ("grille", SP.change(base, grille=grille)),
                     ("body", SP.change(base, body=body))):
        t0 = time.perf_counter()
        P.draw(P.shape(sp, B._folder()), sp, P.LIVE)
        took = time.perf_counter() - t0
        ctx.metric(f"vehicles.page_{name}", took, "s")
        _check(took < 90.0, f"another {name} took {took:.1f} s on the page")    # (it hangs; slower than last time is said by the metric)
    path = OW.save(base, ctx.work, "Check truck", replace=True)
    ob = B.add(scene, OW.load(path))
    _update()
    _check(ob is not None and B.spec(ob)["body"] == base["body"], "the vehicle from the file is another one")
    return note


@line("scene.vehicles_row", "Truck and trailer: put together, saved as one, put down coupled, the trailer changed", "0.2.728",
      what="A truck gets a trailer on the vehicle page's rules, one paint over both; saved as one file and read back; put down coupled, with the time of the "
           "first and the second one; another trailer behind it; rendered small (processor, draft): judge the gap between cab and trailer", order=2650.7)
def scene_vehicles_row(ctx):
    from ...blender import ops_vehicles as O, vehicle_trains as VT
    scene = ctx.fresh(CRANE_A)
    note = VT.trial(scene, ctx.work, (0.0, -40.0), lambda name, s: ctx.metric(f"vehicles.row_{name}", s, "s"))
    _small_output(scene.fresing)
    _update()
    cam = O.test_camera(scene, "Truck and trailer")
    cam.location.y, cam.data.lens = cam.location.y - 40.0, 62.0          # (they stand 40 m beside the test crane)
    _update()
    _cpu_still(ctx, scene, "vehicles_row", "Truck and trailer (processor, draft)", False)
    return note


@line("scene.vehicles_full", "A truck in full detail: made, back to Automatic, the one beside it unchanged", "0.2.752",
      what="One of two equal trucks gets Quality > Full detail as on the vehicle page, goes back to Automatic and gets it again, with the times; saved and opened; "
           "rendered small (processor, draft): judge the open driver's door: floor, seat, dashboard and the door's inside, no dark wall behind it", order=2650.72)
def scene_vehicles_full(ctx):                                            # task 1017a
    import bpy

    from ...blender import ops_truck_page as T, vehicles as B
    from ...core.vehicles import spec as SP
    scene = ctx.fresh(CRANE_A)
    for o in [o for o in scene.objects if o.parent is None]:
        o.location.x += 60.0                                             # the test crane out of the picture
    note = T.full_test(scene, lambda name, s: ctx.metric(f"vehicles.{name}", s, "s"))
    T.full_camera(scene, "Full detail")
    _small_output(scene.fresing)
    _update()
    _cpu_still(ctx, scene, "vehicles_full", "A truck in full detail, the door open (processor, draft)", False)
    blend = os.path.join(ctx.work, "vehicles_full.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    ctx.metric("vehicles.full_project", os.path.getsize(blend) / 1e6, "MB")
    bpy.ops.wm.open_mainfile(filepath=blend)
    _check(sum(SP.is_full(B.spec(r)) for r in B.vehicles(bpy.context.scene)) == 1, "after opening the project the truck is no longer in full detail")
    return note


@line("scene.vehicles_train", "Train: put together, saved as one, put down on one click, two wagons less, at random by use", "0.2.742",
      what="On the vehicle page's rules a locomotive gets five container wagons and one in two halves; saved as one file and read back; the whole train put down twice, with "
           "the time of the first and the second one; two wagons fewer, still coupled; a train at random for every use; rendered small (processor, draft): judge the gaps "
           "between the vehicles and the containers on the wagons", order=2650.75)
def scene_vehicles_train(ctx):
    from ...blender import ops_vehicles as O, vehicle_rail as VR
    scene = ctx.fresh(CRANE_A)
    note = VR.trial(scene, ctx.work, (8.0, -40.0), lambda name, s: ctx.metric(f"vehicles.{name}", s, "s"))
    _small_output(scene.fresing)
    _update()
    cam = O.test_camera(scene, "Train")
    cam.location.y, cam.data.lens = cam.location.y - 40.0, 40.0          # (it stands 40 m beside the test crane)
    _update()
    _cpu_still(ctx, scene, "vehicles_train", "Train (processor, draft)", False)
    return note


@line("scene.vehicles_bus", "Buses: a city bus and a holiday coach with their signs, one at random for every sort of work", "0.2.757",
      what="Two of the ready buses put down, with the time of each; the text of the sign changed on the page's rules; a bus at random for every sort of work and every place; "
           "rendered small (processor, draft): judge the lit signs at the front and the side, the windows and the paint", order=2650.8)
def scene_vehicles_bus(ctx):
    import time as _time

    from mathutils import Matrix, Vector

    from ...blender import ops_vehicles as O, vehicle_sets as S
    from ...core.vehicles import bus_uses as U, own as OW, page as PG, spec as SP
    scene = ctx.fresh(CRANE_A)
    ready = {i: sp for i, _n, sp in OW.ready("bus")}
    _check(len(ready) == 12, f"{len(ready)} ready buses, not twelve")
    p = PG.Page(ready["bus_town"])
    _check(p.choose("sign", "7 Harbour") and p.sp["sign"] == "7 Harbour", "the sign does not take another text")
    for k, u in enumerate(U.uses()):
        got = PG.another(p.sp, k, (), u.id)
        _check(got.get("use") == u.id and not SP.problems(got), f"{u.label} at random does not hold together")
    for k, place in enumerate(U.PLACES):
        _check(not SP.problems(PG.another(p.sp, 50 + k, (), "", place)), f"a bus for '{U.PLACES[place]}' does not hold together")
    for name, sp, x, y in (("city", p.sp, 8.0, -40.0), ("coach", ready["bus_holiday"], 13.0, -44.5)):
        t0 = _time.perf_counter()
        S.put(scene, {**sp, "state": "DRIVING"}, x, y, 0.0)
        ctx.metric(f"vehicles.bus_{name}", _time.perf_counter() - t0, "s")
    _small_output(scene.fresing)
    _update()
    cam = O.test_camera(scene, "Buses")
    eye, to = Vector((34.0, -33.0, 2.4)), Vector((9.5, -42.0, 1.7))      # (from the front, low: the signs are to be read; they stand 40 m beside the test crane)
    cam.matrix_world = Matrix.Translation(eye) @ (to - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.lens = 50.0
    _update()
    _cpu_still(ctx, scene, "vehicles_bus", "City bus and coach (processor, draft)", False)
    return f"two put down, {len(U.uses())} sorts of work and {len(U.PLACES)} places at random"

@line("scene.keep_open", "Keep open: ten props one after another", "0.2.759",
      what="Ten pallets are put down one after another, each at the place given for it, none beside it; every tool that Keep open starts again is "
           "there; the time of one. The mouse and the window that stays are tried by hand (Test tour > Keep open)", order=2649)
def scene_keep_open(ctx):
    from ...blender import keep_open
    scene = ctx.fresh(CRANE_A)
    _update()
    t0 = time.perf_counter()
    said = keep_open.test_check(scene)
    ctx.metric("keep_open.each", (time.perf_counter() - t0) / 10, "s")
    return said


@line("scene.vehicles_inside", "A camera inside a tram: its inside made, back to Automatic, the tram beside it unchanged", "0.2.759",
      what="One of two equal trams gets its inside, goes back to Automatic and gets it again with a camera on a seat, with the time; floor, ceiling and both walls are round the "
           "camera; rendered small (processor, draft): judge the seats' cloth, the posts, the doors and the lamps, no hole to the outside", order=2650.81)
def scene_vehicles_inside(ctx):                                          # task 0905h
    from ...blender import vehicle_inside as VI
    scene = ctx.fresh(CRANE_A)
    for o in [o for o in scene.objects if o.parent is None]:
        o.location.x += 60.0                                             # the test crane out of the picture
    note = VI.trial(scene, lambda name, s: ctx.metric(f"vehicles.{name}", s, "s"))
    _small_output(scene.fresing)
    _update()
    _cpu_still(ctx, scene, "vehicles_inside", "Inside a tram, from a seat (processor, draft)", False)
    return note


@line("scene.car_parks", "Car parks: bays on a deck of your own model, a car park, a multi-storey", "0.2.686",
      what="Fresing > Surroundings maker…, Outdoor > 9 Car parks: Slots here… on the deck of an invented pontoon, a car park of 64 x 35 m, a "
           "multi-storey of three floors; a car finds its way into a bay of each (up the ramp too), the car park filled up; rendered small "
           "(processor, draft): judge the cars between the lines, none on the pontoon's hatch, the slats of the multi-storey", order=2598)
def scene_car_parks(ctx):
    import time as _time

    import bpy

    from ...blender import maker_car_park as M
    from ..checks import DECK
    scene = ctx.fresh(DECK)
    _check(hasattr(bpy.ops.fresing, "car_park_draw"), "Slots here… is missing on the Outdoor tab")
    t0 = _time.perf_counter()
    ids = M.example(scene)
    ctx.metric("car_parks.make", _time.perf_counter() - t0, "s")
    note = M.check_example(scene)
    t0 = _time.perf_counter()
    M.change(scene, ids["yard"], fill=1.0)
    fill = _time.perf_counter() - t0
    ctx.metric("car_parks.fill", fill, "s")
    n = len(M.objects(scene, ids["yard"])[(ids["yard"], "vehicles")].data.vertices)
    _check(n == len(M.plan(M.park(scene, ids["yard"])).bays), "a full car park has a vehicle in every bay")
    M.change(scene, ids["yard"], fill=0.5)
    scene.camera = M.example_camera(scene, "PC check car parks")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "car_parks", "Bays on a deck, a car park, a multi-storey (processor, draft)", model_check=False)
    return f"{note}; filled up in {fill:.2f} s; render {info['seconds']} s"


@line("maker.area", "Surroundings maker: Generate a yard, quay or field round the machine; its pieces changed; a workshop put on a terrain", "0.2.757",
      what="Fresing > Surroundings maker…, Outdoor, Generate a yard, quay or field…: each of the three kinds, small, round the test crane, which never "
           "moves; Again and Back; the yard's fence changed to steel pales; a hall put on level ground of its own with a road to its door; "
           "rendered small (processor, draft): judge a fenced yard at work: a hall, a gate on the road, stores, painted lines, vehicles and people, and trees outside",
      order=2599)
def maker_area_line(ctx):
    import time as _time

    import bpy

    from ...blender import build, maker_area as M, maker_site, maker_terrain as MT, ops_maker_area as O, ops_maker_generate as OG
    from ...core import area_gen as G
    from ..checks import CRANE_A
    scene = ctx.fresh(CRANE_A)
    _check(hasattr(bpy.ops.fresing, "area_generate"), "Generate is missing on the Outdoor tab")
    root = build.model_roots(scene)[0]
    stood = root.matrix_world.copy()
    made = {}
    O.forget()
    for kind in G.KINDS:
        O.FORM.update(kind=kind, size="S")
        t0 = _time.perf_counter()
        O.generate(scene, "1")
        bpy.context.view_layer.update()
        made[kind] = _time.perf_counter() - t0
        _check(M.record(scene)["kind"] == kind and M.by_hand(scene) == [], f"Generate did not make a {kind}")
        ctx.metric(f"maker_area.{kind}", made[kind], "s")
    O.again(scene)
    O.back(scene)
    _check(M.record(scene)["number"] == 1, "Back did not bring the area from before")
    O.set_up_test(scene)
    words = O.check_test(scene)
    _check((root.matrix_world.translation - stood.translation).length < 1e-6, "the crane moved")
    scene.camera = O.test_camera(scene, "PC check yard")
    _small_output(scene.fresing)
    info = _cpu_still(ctx, scene, "maker_area", "A generated yard round the test crane (processor, draft)", model_check=False)
    M.change(scene, G.FENCE, style="palisade")
    _check(MT.current(scene).stamp(G.FENCE).style == "palisade" and M.by_hand(scene), "the fence did not change")
    scene = ctx.fresh(CRANE_A)
    MT.make(scene, 160.0, 160.0, 1.0, centre=(0.0, 70.0))
    OG.forget()
    scene.fresing.maker.tab = "OUTDOOR"
    OG.FORM["size"] = "S"
    OG.generate(scene, "2")
    down = M.workshop_down(scene)
    _check(bool(maker_site.buildings(scene)), "the hall is gone")
    return f"{words}; made in {', '.join(f'{k} {v:.1f} s' for k, v in made.items())}; {down}; render {info['seconds']} s"


@line("maker.world_handoff", "Improve with AI · copy a village and read an answer", "0.2.759",
      what="Use Text only on a test village, copy the wish and list, paste a wall colour, then skip the card. "
           "Check that no picture went into the folder and no change was made. No AI app is needed.", order=2597)
def maker_world_handoff(ctx):
    import json
    import tempfile
    from ...blender import ai_level, make_place as MP, ops_real_place as O, review_proposals as P, world_handoff as hand
    from ...core import helper_tools as H, world_edits as WE
    scene = ctx.fresh(CRANE_A)
    O.set_up_test(scene, side=160)
    ai_level.write(H.TEXT, False, "")
    before = scene[MP.MADE]
    book = WE.Book.from_text(MP.made(scene)["world"]["book"])
    with tempfile.TemporaryDirectory() as folder:
        path = hand.copy_for_ai(scene, folder)
        _check(sorted(p.name for p in path.iterdir()) == ["place.json", "wish.txt"], "Text only gave more than two files")
        _check(hand.DEFAULT in (path / "wish.txt").read_text(encoding="utf-8"), "missing wish")
        pieces = json.loads((path / "place.json").read_text(encoding="utf-8"))["pieces"]
        house = next(p for p in pieces if "walls" in p["values"] and p["values"]["walls"] != "brick red")
        row = WE.make_row(book, None, house["name"], "walls", "brick red", "Local brick")
        cards, aside = hand.paste(scene, WE.file_text(book, [row]))
        _check(len(cards) == 1 and not aside, "the answer needs one waiting card")
        P.skip(scene, cards[0])
        _check(scene[MP.MADE] == before, "the list changed the village")
    return "Two text files, one skipped card, no change to the village"


@line("scene.moving_water_ford", "Through a ford on wheels and tracks", "0.2.759",
      what="Build the crossing, check the van's four wheels, both tracks and the wet prints. Jump back to check "
           "that the drops return to the same places.", order=2647)
def scene_moving_water_ford(ctx):
    import numpy as np
    from ...blender import animation, moving_water as MW, moving_water_ford as ford
    scene = ctx.fresh(os.path.join(DATA, ford.MODEL), quality="draft")
    a, van, _ = ford.set_up(scene)
    animation.bake(scene, a)
    result = ford.check(scene)
    rt = MW.runtime(scene)
    k = int(rt.runoff.air[len(rt.runoff.air) // 3, 0])
    scene.frame_set(rt.first + k)
    MW.sync(scene)
    before = rt.runoff.drops(k)[0]
    scene.frame_set(rt.first + k + 3)
    scene.frame_set(rt.first + k)
    _check(len(before) and np.array_equal(before, rt.runoff.drops(k)[0]) and not rt.failed, "Drops changed on a jump")
    _check(MW.ticked(scene, van) == van, "The van lost its tick")
    return result
