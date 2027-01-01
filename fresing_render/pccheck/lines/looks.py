"""PC-check lines: looks - materials, welds, finishes, paint, faces, decals, rules, weather.

Task 0585d1: moved here from checks.py unchanged (a pure move); the lines run in the order of their ``order=``.
New lines of this area go at the end of this file with the next free ``order=`` (CLAUDE.md section 6).
"""

from __future__ import annotations

import os
import time

from ..core import Skipped
from ..checks import (CRANE_A, CRANE_B, DATA, DECALS, F, FACES, line, MACHINE, PAINTED, SPOOL, WELDMENT, _check,
                      _cpu_still, _ob, _small_output)  # noqa: F401


WELDMENT_CAD = os.path.join(DATA, "test_weldment_cad_inventor.step")   # task 0323: solid weld beads in the file
WELDMENT_GAP = os.path.join(DATA, "test_weldment_gap_inventor.step")   # task 0368: a square groove with a root gap
FINISHES = os.path.join(DATA, "test_finishes.step")    # task 0274: the finishes' sample board and headset


@line("faces.painted", "Painted faces", "0.2.9",
      what="Faces painted in CAD come in painted; a face painted by hand keeps its look", order=160)
def faces_painted(ctx):
    import bpy

    from ...blender import faces, logic, ops_panels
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
    from ...blender import build, faces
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
           "faces stopped Blender)", order=170)
def faces_undo(ctx):
    import bpy

    from ...blender import logic, ops_panels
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


@line("decals.add", "Decals: text and stickers on the model", "0.2.21",
      what="A warning sticker and a text on a flat face, a sticker round a barrel; rendered small", order=320)
def decals_add(ctx):
    import bpy

    from ...blender import decals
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
           "rendered small", order=330)
def looks_welds(ctx):
    import time

    from ...blender import welds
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
           "the weld list as CSV", order=340)
def looks_weld_symbols(ctx):
    import time

    from ...blender import build, copy, weld_symbols, welds
    from ...core import weld_symbols as core_symbols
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
    from ...core import csv_out                     # task 0522 (F8): Windows' own list separator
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
           "the CAD beads with ripples and paint, heat-tint strips beside them", order=350)
def looks_weld_cad(ctx):
    import time

    from ...blender import build, weld_cad, welds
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
           "filler bar is no weld", order=360)
def looks_weld_gap(ctx):
    from ...blender import weld_cad, weld_symbols, welds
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
           "judge metals, paint, rubber and glass in one picture", order=370)
def looks_materials(ctx):
    from ...blender import material_sheet
    from ...core import materials_lib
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
           "steel parts share one group, and a part without a CAD colour gets its own group name", order=380)
def looks_plain_steel(ctx):
    from ...blender import build
    from ...core import materials_lib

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
    bare_name = bare.name                      # (``bare`` is gone with its project: read after the next one opens, it stops Blender)
    scene = ctx.fresh(WELDMENT)                # the invented weldment: plates, tubes, a post, a gusset in one colour
    by = groups_of(scene)
    steel = {by[n] for n in ("FIN", "GUSSET", "POST", "MAIN TUBE", "BRANCH")}
    _check(len(steel) == 1, f"one weldment's steel parts are in {len(steel)} groups: {', '.join(sorted(steel))}")
    scene = ctx.fresh(CRANE_B)                 # revision B: the boom's lamp has no CAD colour
    lamp = groups_of(scene).get("BOOM.LAMP", "")
    _check(not lamp.startswith("Welded frames"), f"the lamp without a CAD colour is in '{lamp}'")
    return f"bare steel: {bare_name}; weldment: {steel.pop()}; lamp: {lamp}"


@line("looks.picker", "Material picker: pictures, this project's list, an own material", "0.2.241",
      what="The built-in materials' pictures are there; a group's look saved as an own material (in the check's own "
           "folder, not in your library) gets its picture from a background Blender, another group uses it, it goes "
           "on this project's list and into a template; the project still knows it once its folder is gone. "
           "Judge the own material's picture: blue satin paint on a block, a knob and a disc", order=390)
def looks_picker(ctx):
    import json

    import bpy
    import shutil
    import time

    from ...blender import material_picker as MP
    from ...blender import ops_main
    from ...core import material_files as F
    from ...core.template import Template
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
           "Reset puts them back", order=400)
def looks_adjust(ctx):
    import json

    import bpy

    from ...blender import look_adjust, materials
    from ...blender import material_picker as MP
    from ...core import look_adjust as LA
    from ...core import material_files as F
    from ...core import materials_lib as ML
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
           "streaks above it, clean yellow higher up", order=410)
def looks_marine(ctx):
    from ...blender import marine_looks, render, tour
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
           "knob, the spun cap, the blue cross-hatch cup and the leather cushion", order=420)
def looks_finishes(ctx):
    import numpy as np

    from ...blender import build, cameras, finishes, render, tour
    from ...core import finishes as fin_core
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
           "its worn edges and streaks, galvanized with white rust, and plain stainless and aluminium", order=430)
def looks_rust(ctx):
    import numpy as np

    from ...blender import build, finishes, logic, materials, render, rust, tour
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
           "the ragged band edges", order=440)
def looks_served_cable(ctx):
    from ...blender import animation, render, tour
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
           "same frame without the cut", order=450)
def looks_cutaway(ctx):
    import numpy as np
    from mathutils import Vector

    from ...blender import animation, cameras, render, tour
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
      what="Another rule set sorts the parts its way; hand picks stay; back to Standard", order=460)
def rules_switch(ctx):
    from ...blender import build, logic, rule_sets
    from ...core import rule_sets as RS
    from ...core import rules as R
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
      what="A material made in Blender stays through Sort parts, a group's new look and Let Sort parts set it gives it up", order=470)
def looks_own_material(ctx):
    import bpy

    from ...blender import build, logic, materials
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


def _weather_scene(ctx, background="QUAY", preset=None):
    from ...blender import weather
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
    from ...core import weather as core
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
           "draft) – noon must be brighter", order=1180)
def weather_time(ctx):
    from ...blender import weather
    from ...core import weather as core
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


@line("weather.real_sun", "The real sun for a place and a date", "0.2.666",
      what="The crane on the quay with a pasted map link (Rotterdam's harbour), 21 June 2027: the sun's height and side by "
           "the clock there with summer time, the clock running from 14:00 to 23:30 along a film, north turned, and unticked "
           "everything as before; 14:00 and 23:30 rendered small (processor, draft)", order=1185)
def weather_real_sun(ctx):
    from datetime import datetime, timezone

    from ...blender import animation, place_sun, weather
    from ...core import sun
    from ...core import weather as core
    scene = _weather_scene(ctx)
    s = scene.fresing
    s.weather.enabled = False
    exposure = scene.view_settings.exposure
    place_sun.set_up_example(scene)
    w = s.weather
    _check(w.enabled and w.real_known and w.real_zone == "CET", "the pasted link gave no place")
    az, el = sun.position(datetime(2027, 6, 21, 12, 0, tzinfo=timezone.utc), 51.95, 4.13)      # 14:00 summer time
    _check(abs(_wx(scene, "sun_el") - el) < 0.02 and abs(_wx(scene, "sun_az") - core.to_scene_az(az, 90.0)) < 0.02,
           f"at 14:00 the sun stands at {_wx(scene, 'sun_el'):.2f}°, not {el:.2f}°")
    day = _cpu_still(ctx, scene, "real_sun_14", "The real sun, Rotterdam 21 June 14:00 (processor, draft)")
    a = s.animations.add()
    a.name, a.tail = "Real sun", 2.0
    s.animations_index = len(s.animations) - 1
    animation.bake(scene, a)
    scene.frame_set(scene.frame_end)
    there, hour = place_sun.film_run(scene).at(1.0)
    _check(abs(hour - 23.5) < 1e-3 and abs(_wx(scene, "sun_el") - there.sun(hour)[0]) < 0.02,
           "the clock does not run to 23:30 along the film")
    _check(_wx(scene, "sun_el") < -5.0 and _wx(scene, "flood") > 0.5, "no dusk with floodlights at the film's end")
    dusk = _cpu_still(ctx, scene, "real_sun_2330", "The same film's end, 23:30 (processor, draft)")
    animation.clear_keys(scene)
    w.real_north = 0.0
    _check(abs(_wx(scene, "sun_az") - core.to_scene_az(az, 0.0)) < 0.02, "the sun does not turn with north")
    w.real_sun = False
    _check(not weather.enabled(scene) and abs(scene.view_settings.exposure - exposure) < 1e-6,
           "unticked, the scene is not as before")
    ctx.metric("14:00", day["seconds"], "s")
    ctx.metric("23:30", dusk["seconds"], "s")
    return f"14:00: the sun {el:.1f}° high; 23:30: {there.sun(hour)[0]:.1f}°"


@line("weather.report", "Weather of that day", "0.2.756",
      what="Type fog and wind for the quay in Rotterdam, use them and change the sight again, all offline", order=1186)
def weather_report(ctx):
    from ...blender.lessons import weather
    scene = _weather_scene(ctx)
    weather._report(scene)
    w = scene.fresing.weather
    _check(w.real_sun and w.visibility == 300 and w.wind_from == 135 and w.wind_ref == "NORTH",
           "The report did not set 300 m of sight and a south-east wind")
    w.visibility = 800
    _check(w.visibility == 800 and w.real_sun, "Changing the sight lost the real sun")
    return "Sight 300 m, changed to 800 m, wind from 135°"


@line("weather.rain", "Weather: rain and the wet look", "0.2.88",
      what="Storm on the quay: heavy rain falls, slanting with a gale; the crane's looks get the weather node "
           "group (wet: darker, glossy). Rendered small (processor, draft), the time compared with the "
           "same picture without weather", order=1190)
def weather_rain(ctx):
    from ...blender import weather_look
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
           "small (processor, draft)", order=1200)
def weather_snow(ctx):
    scene = _weather_scene(ctx, preset="SNOW_QUAY")
    _check(_wx(scene, "cover") > 0.5 and _wx(scene, "snow") > 0.3, "the preset has no snow")
    _check(any(o.get("fr_weather") == "snow" for o in scene.objects), "no snow object")
    info = _cpu_still(ctx, scene, "weather_snow", "Snow at the quay (processor, draft)")
    ctx.metric("snow", info["seconds"], "s")
    return f"rendered in {info['seconds']} s"


@line("weather.fog", "Weather: fog and haze", "0.2.88",
      what="The open sea with 400 m visibility: the far sea fades into the fog. Rendered small (processor, draft) "
           "and compared with clear air", order=1210)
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
           "as published measurements say (Monahan & O'Muircheartaigh 1980)", order=1220)
def weather_sea(ctx):
    from ...core import sea, weather as core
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
           "first and last frames differ, Clear keys puts the panel's weather back", order=1230)
def weather_step(ctx):
    from ...blender import animation, weather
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

    from ...blender import cameras, weather
    from ...core import weather as core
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
           "rendered small (processor, draft) – the scene lit up, a bolt in the sky", order=1240)
def weather_thunderstorm(ctx):
    import bpy

    from ...blender import animation, cameras, weather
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
           "far sea is gone. Rendered small (processor, draft)", order=1250)
def weather_mist(ctx):
    scene, info = _weather_preset_still(ctx, "SEA_MIST", "weather_mist", "Fog / sea mist (processor, draft)", "SEA",
                                        low=True)
    _check(scene.view_layers[0].use_pass_position, "the mist has no Position pass")
    return f"mist {_wx(scene, 'mist'):.0f} per km at the water; rendered in {info['seconds']} s"


@line("weather.sunrise", "Weather: sunrise", "0.2.228",
      what="The preset Sunrise on the quay: the sun just up (0–8°) in the morning, golden low light, long shadows; "
           "no floodlights. Rendered small (processor, draft)", order=1260)
def weather_sunrise(ctx):
    scene, info = _weather_preset_still(ctx, "SUNRISE", "weather_sunrise", "Sunrise (processor, draft)")
    el = _wx(scene, "sun_el")
    _check(0.0 < el < 8.0 and scene.fresing.weather.hour < 12.0, f"the sun stands at {el:.1f}°")
    _check(_wx(scene, "flood") < 0.01, "the floodlights are on")
    return f"sun {el:.1f}° up; rendered in {info['seconds']} s"


@line("weather.sunset", "Weather: sunset", "0.2.228",
      what="The preset Sunset on the quay: the sun low (0–8°) in the evening, orange light on the crane. Rendered small "
           "(processor, draft)", order=1270)
def weather_sunset(ctx):
    scene, info = _weather_preset_still(ctx, "SUNSET", "weather_sunset", "Sunset (processor, draft)")
    el = _wx(scene, "sun_el")
    _check(0.0 < el < 8.0 and scene.fresing.weather.hour > 12.0, f"the sun stands at {el:.1f}°")
    return f"sun {el:.1f}° up; rendered in {info['seconds']} s"


@line("weather.hail", "Weather: hail and sleet", "0.2.228",
      what="The preset Hail / sleet on the quay: hail and sleet fall, stones bounce on the quay and the crane's top "
           "faces, everything wet. Rendered small (processor, draft)", order=1280)
def weather_hail(ctx):
    scene, info = _weather_preset_still(ctx, "HAIL", "weather_hail", "Hail / sleet (processor, draft)")
    roles = {o.get("fr_weather") for o in scene.objects}
    _check("hail" in roles and "bounce" in roles, "the falling or bouncing hail is missing")
    return f"rendered in {info['seconds']} s"


@line("weather.heat", "Weather: hot and calm, heat shimmer", "0.2.228",
      what="The preset Hot and calm on the open sea: bright haze, heat shimmer over the distance (the compositor moves "
           "the far picture a few pixels). Rendered small (processor, draft)", order=1290)
def weather_heat(ctx):
    from ...blender import weather_sky
    scene, info = _weather_preset_still(ctx, "HOT_CALM", "weather_heat", "Hot and calm (processor, draft)", "SEA",
                                        low=True)
    ng = scene.compositing_node_group
    _check(ng is not None and ng.name == weather_sky.FOG_GROUP, "no heat shimmer over the picture")
    return f"rendered in {info['seconds']} s"


@line("looks.words", "Looks from words: the parts get the looks typed", "0.2.614",
      what="On the test crane the words 'frame RAL 5010, cylinders chrome, gratings galvanised' are read: boom and "
           "pedestal turn blue, the cylinder chrome, and 'gratings' is listed as not understood (the crane has none)",
      order=2610)
def looks_words(ctx):
    from ...blender import build, ops_looks_words

    scene = ctx.fresh(CRANE_A)
    res = ops_looks_words.apply_words(scene, "frame RAL 5010, cylinders chrome, gratings galvanised")
    looks = {}
    for ob in build.iter_parts(scene):
        g = scene.fresing.groups.get(ob.get(build.PROP_GROUP, ""))
        if g is not None:
            looks[ob.get(build.PROP_NAME, ob.name)] = (g.material, g.color)
    _check(looks.get("BOOM") == ("paint_satin", "RAL 5010"), f"the boom is {looks.get('BOOM')}")
    _check(looks.get("HYDRAULIC CYLINDER.ROD", ("", ""))[0] == "chrome",
           f"the rod is {looks.get('HYDRAULIC CYLINDER.ROD')}")
    _check(any("gratings" in p for p in res["problems"]), "the missing gratings are not listed")
    return f"{res['parts']} parts got their look"


@line("looks.condition", "How worn, how dirty: a whole machine old and rusty", "0.2.656",
      what="The test crane is made old and rusty with one click: every part of it carries it, the exhaust-like parts rust first, "
           "a chrome rod not at all; a small picture is rendered; Brand new gives back every look exactly", order=2630)
def looks_condition(ctx):
    import bpy

    from ...blender import build, condition, render
    from ...core import condition as CO
    scene = ctx.fresh(CRANE_A)
    root = build.model_roots(scene)[0]
    n = len(list(build.iter_parts(scene)))
    t0 = time.time()
    _check(bpy.ops.fresing.condition(level="WORN", machine=root.name) == {"FINISHED"}, "Old and rusty did nothing")
    took = time.time() - t0
    obs = condition.parts_of(scene, root)
    _check(all(condition.is_worn(o) for o in obs), "parts still look new")
    _check(all(o[CO.RUST][0] == 0.0 for o in obs if "ROD" in o.get(build.PROP_NAME, "").upper().split(".")), "a chrome rod rusts")
    mats = {sl.material for o in obs for sl in o.material_slots if sl.material is not None}
    _check(all(m.node_tree.nodes.get(condition.NODE) for m in mats), "a material has no wear in it")
    from ...blender import tour
    from mathutils import Vector
    boom = _ob(scene, "BOOM")
    mn, mx = build.world_bounds([boom])
    c = (Vector(mn) + Vector(mx)) / 2
    cam = tour.marine_camera(scene, 0.0, name="Condition close-up")
    cam.matrix_world = tour.Matrix_look(c + Vector((0.5, -1.0, 0.6)).normalized() * (Vector(mx) - Vector(mn)).length * 1.1, c)
    scene.camera = cam
    s = scene.fresing
    _small_output(s, 640, 360)
    s.use_gpu = False
    path = os.path.join(ctx.work, "condition.png")
    render.render_still(scene, s, "draft", filepath=path)
    ctx.picture(path, "condition", "The test crane old and rusty (processor, draft)", model_check=False)
    bpy.ops.fresing.condition(level="NEW", machine=root.name)
    _check(not any(k in o for o in obs for k in CO.PROPS) and not any(m.node_tree.nodes.get(condition.NODE) for m in mats),
           "Brand new left some wear behind")
    return f"{n} parts worn out in {took:.1f} s, and new again"


@line("looks.wear", "How worn, how dirty: the sliders for a part, a group and the scene", "0.2.755",
      what="Two test cranes: the scene is made muddy, one crane used, one of its parts brand new, and each shows the nearest choice; "
           "the scene's rust slider writes nothing on the parts; Show wear and dirt off and on; the way back; the seconds of a slider step",
      order=2632)
def looks_wear(ctx):
    import bpy

    from ...blender import build, condition
    from ...core import condition as CO
    scene = ctx.fresh(CRANE_A)
    _check(bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}, "the second crane did not come in")
    one, two = build.model_roots(scene)[:2]
    obs = condition.parts_of(scene, one)
    part = obs[0]
    s = scene.fresing

    def pick(ob, what):
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        s.wear_for = what

    def whose(ob):
        c, kind, _who = condition.Chosen(scene).of(ob)
        return c.ready(), kind
    _check(whose(part) == ("NEW", "start"), "an imported machine does not start brand new")
    s.wear_for = "SCENE"
    bpy.ops.fresing.condition(level="SITE", machine="PANEL")
    _check(whose(part) == ("SITE", "scene"), "the parts do not follow the scene")
    had = {o.name: tuple(o[CO.RUST]) for o in obs if CO.RUST in o}
    s.wear_rust = 40.0
    _check(had == {o.name: tuple(o[CO.RUST]) for o in obs if CO.RUST in o}, "the scene's slider wrote on the parts")
    pick(part, "GROUP")
    bpy.ops.fresing.condition(level="SLIGHT", machine="PANEL")
    _check(whose(part)[0] == "SLIGHT" and whose(condition.parts_of(scene, two)[0])[1] == "scene", "the group's choice went wrong")
    pick(part, "THING")
    bpy.ops.fresing.condition(level="NEW", machine="PANEL")
    _check(whose(part)[0] == "NEW" and whose(obs[1])[0] == "SLIGHT", "the part's own choice does not win")
    t0 = time.perf_counter()
    for v in range(10, 60, 10):
        s.wear_dirt = float(v)
        bpy.context.view_layer.update()
    step = (time.perf_counter() - t0) / 5
    _check(abs(s.wear_dirt - 50.0) < 0.01 and part[CO.USED][1] > 0.0, "the slider did not reach the part")
    s.wear_show = False
    _check(not condition.shown(scene) and whose(obs[1])[0] == "SLIGHT", "Show wear and dirt off lost a choice")
    s.wear_show = True
    bpy.ops.fresing.wear_back()
    _check(whose(part)[0] == "SLIGHT", "the part does not follow its machine again")
    return f"the nearest choice wins; a slider step on one part takes {step * 1000:.0f} ms"


def _pixels_of(scene, px, name: str):
    """The picture's pixels (rows from below, RGB 0 … 1) whose ray from the camera meets the parts under ``name`` first."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera
    m = cam.matrix_world
    c = [Vector(p) for p in cam.data.view_frame(scene=scene)]          # top right, bottom right, bottom left, top left
    h, w = px.shape[:2]
    out = []
    for y in range(4, h, 9):
        for x in range(4, w, 9):
            p = c[2] + (c[1] - c[2]) * ((x + 0.5) / w) + (c[3] - c[2]) * ((y + 0.5) / h)
            ortho = cam.data.type == "ORTHO"
            at = m @ Vector((p.x, p.y, 0.0)) if ortho else m.translation
            to = m.to_3x3() @ (Vector((0.0, 0.0, -1.0)) if ortho else p)
            hit, _p, _n, _i, ob, _m = scene.ray_cast(dg, at, to.normalized())
            if hit and ob.get(build.PROP_NAME, "").upper().startswith(name):
                out.append(px[y, x, :3])
    return np.array(out)


@line("looks.true_colours", "True colours: a CAD yellow is that yellow in the picture", "0.2.730",
      what="The test crane as a new project shows it, rendered small: the middle colour of the boom's pixels lies within "
           "5 of its CAD colour #F9A800 (CIEDE2000, the eye's own measure); the colours of before are more than 8 off",
      order=2640)
def looks_true_colours(ctx):
    import numpy as np

    from ...core import view_colours as V
    from ..runner import read_pixels
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    _check(s.true_colours and s.lighting == "PRODUCT", "a new project did not start with the new colours and Product studio")
    _small_output(s, 480, 270)
    want = np.array([0xF9, 0xA8, 0x00]) / 255.0
    off = {}
    for key, new, title in (("true_colours", True, "The new colours"), ("true_colours_off", False, "The colours of before")):
        s.true_colours = new
        _cpu_still(ctx, scene, key, f"{title} (processor, draft)")
        px = _pixels_of(scene, read_pixels(os.path.join(ctx.work, f"{key}.png"))[::-1], "BOOM")
        _check(len(px) > 40, f"only {len(px)} pixels of the boom found")
        off[new] = V.delta_e(np.median(px, axis=0), want)
    _check(off[True] <= 5.0, f"the boom is {off[True]:.1f} away from its CAD colour (at most 5)")
    _check(off[False] > 8.0, f"without the new colours the boom is {off[False]:.1f} away: the tick changes nothing")
    return f"the boom is {off[True]:.1f} away from its CAD colour (before: {off[False]:.1f})"


@line("looks.round_edges", "Rounded edges: a line of light, and what it costs", "0.2.755",
      what="The same Final picture of the test crane's blue cover without and with rounded edges: the time of both on "
           "this PC (at most a quarter more is the aim), and every look is as it was afterwards", order=2640)
def looks_round_edges(ctx):
    import bpy
    import numpy as np
    from mathutils import Vector

    from ...blender import build, render, round_edges, tour
    from ..runner import read_pixels
    scene = ctx.fresh(CRANE_A)
    s = scene.fresing
    s.lighting = "PRODUCT"
    mn, mx = build.world_bounds([_ob(scene, "COVER")])
    mid, long = (Vector(mn) + Vector(mx)) / 2, (Vector(mx) - Vector(mn)).length
    cam = tour.marine_camera(scene, 0.0, name="Round edges close-up")
    cam.matrix_world = tour.Matrix_look(mid + Vector((0.45, -0.8, 0.55)).normalized() * long * 1.2, mid)
    scene.camera = cam
    s.use_gpu = bool(ctx.has_gpu)
    _small_output(s, *((1920, 1080) if ctx.has_gpu else (320, 180)))
    samples = render.QUALITY["final"]
    if not ctx.has_gpu:
        render.QUALITY["final"] = (12, 100, 0.0)
    keys = {m.name: (len(m.node_tree.nodes), len(m.node_tree.links)) for m in bpy.data.materials if m.node_tree}
    took, px = {}, {}
    try:
        for name, on in (("warm", True), ("sharp", False), ("round", True)):        # the first one only warms up
            s.round_edges = on
            path = os.path.join(ctx.work, f"round_edges_{name}.png")
            took[name] = render.render_still(scene, s, "final", filepath=path)["seconds"]
            px[name] = read_pixels(path)
    finally:
        render.QUALITY["final"] = samples
    after = {m.name: (len(m.node_tree.nodes), len(m.node_tree.links)) for m in bpy.data.materials if m.node_tree}
    _check(after == keys and not any(round_edges.MARK in m for m in bpy.data.materials), "a look kept the picture's nodes")
    diff = np.abs(np.asarray(px["round"]) - np.asarray(px["sharp"])).max(axis=2)
    share = float((diff > 0.02).mean())
    _check(share > 0.002, f"the edges look the same with and without ({100 * share:.2f} % of the picture changed)")
    _check(share < 0.25, f"more than the edges changed ({100 * share:.0f} % of the picture)")
    ratio = took["round"] / max(took["sharp"], 0.1)
    ctx.metric("without", took["sharp"], "s")
    ctx.metric("with", took["round"], "s")
    ctx.metric("times as long", ratio, "")
    for name, title in (("sharp", "Without rounded edges"), ("round", "With rounded edges")):
        ctx.picture(os.path.join(ctx.work, f"round_edges_{name}.png"), f"round_edges_{name}", title, model_check=False,
                    width=960)
    return f"{100 * share:.1f} % of the picture changed, {ratio:.2f} x the time"


@line("looks.wear_areas", "Wear in one area of a machine", "next", (F,), order=2634,
      what="Put the splash zone halfway up the sample crane, change its soft edge, then set the sliders to zero and remove it")
def looks_wear_areas(ctx):
    import bpy
    from ...blender import build, condition, wear_areas
    from ...core import condition as CO
    from ...core import wear_areas as WA
    scene = ctx.fresh(CRANE_A)
    root = build.model_roots(scene)[0]
    bpy.context.view_layer.objects.active = _ob(scene, "BOOM")
    s = scene.fresing
    for action in ("LEVEL", "SPLASH"):
        _check(bpy.ops.fresing.wear_area(action=action) == {"FINISHED"}, "the splash zone could not be put on")
    s.wear_area_soft = 7.
    a = wear_areas.active(root)
    _check(a["profile"] == "SPLASH" and abs(a["soft"] - .07) < 1.e-5, "the edge is not 7 cm wide")
    obs = condition.parts_of(scene, root)
    ng = bpy.data.node_groups[condition.NUMBERS]
    _check(any(WA.ACTIVE in ob for ob in obs) and WA.LAYOUT in ng, "no part has the area")
    for k in CO.SLIDERS:
        setattr(s, "wear_area_" + k, 0.)
    _check(WA.LAYOUT not in ng and all(WA.ACTIVE not in ob for ob in obs), "the zero sliders left wear on the crane")
    bpy.ops.fresing.wear_area(action="REMOVE")
    _check(WA.AREAS not in root, "the area was not removed")
    return "Splash zone on the crane, soft edge 7 cm, no wear left at zero"
