"""Task 0480: the prototype's logic in Blender as a Python module (no window).

    ~/venv/bin/python tasks/0480/check_logic.py [--out <folder>]

Checks and numbers for the report: Explode twice = the same places (never cumulative); "Along the stack" leaves no
two pieces of the spindle unit overlapping along its axis; a piece moved by hand stays when Explode is pressed again
and when Spread changes; a sub-assembly moved after its parts were moved carries them; Reset this part; Keep in place;
the slider at 0 / 50 / 100 %; Save + reopen keeps the views (choices only) and shows the same places; bytes in the
saved file per 100 / 1,000 rows; an old project without the field opens; a removed part's row waits.
"""
import json
import os
import sys
import tempfile
import time

import bpy  # noqa: I001
import addon_utils
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fresing_render  # noqa: E402
import xviews  # noqa: E402

OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else tempfile.mkdtemp(prefix="xv0480_")
os.makedirs(OUT, exist_ok=True)
DATA = os.path.join(ROOT, "fresing_render", "data")
RES = {}
_REG = []


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not _REG:
        fresing_render.register()
        _REG.append(1)
    xviews.register("fresing_render")
    sc = bpy.context.scene
    sc.fresing.out_folder = OUT
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    return sc


def unload():
    for c in reversed(xviews.CLASSES):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.fr_xv
    bpy.msgbus.clear_by_owner(xviews._OWNER)
    xviews.forget()


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") == "part"}


def same(a, b, tol=1e-6):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a) < tol


def new_view(sc, **kw):
    x = sc.fr_xv
    v = x.views.add()
    v.name = kw.pop("name", f"View {len(x.views)}")
    for k, val in kw.items():
        setattr(v, k, val)
    x.quiet = True
    x.index = len(x.views) - 1
    x.quiet = False
    return v


def world_boxes(sc, names_parent):
    bpy.context.view_layer.update()
    out = {}
    for o in sc.objects:
        if o.type == "MESH" and o.get("fr_kind") == "part" and o.parent and o.parent.get("fr_name") == names_parent:
            m = np.array(o.matrix_world)
            bb = np.array([c[:] for c in o.bound_box]) @ m[:3, :3].T + m[:3, 3]
            out[o.get("fr_uid")] = (bb.min(axis=0), bb.max(axis=0))
    return out


def spindle():
    sc = load("test_sequence.step")
    cad = places(sc)
    unit = ob(sc, "SPINDLE.UNIT")
    v = new_view(sc, name="Spindle", target=unit["fr_uid"], kind="STACK", spread=1.0)
    t = time.perf_counter()
    n = xviews.explode(sc)
    RES["spindle_explode_s"] = round(time.perf_counter() - t, 4)
    RES["spindle_pieces"] = n
    p1 = places(sc)
    xviews.explode(sc)
    p2 = places(sc)
    RES["explode_twice_same"] = same(p1, p2)
    # along the stack: overlaps along the axis between the pieces after Explode
    boxes = world_boxes(sc, "SPINDLE.UNIT")
    lo = np.array([b[0] for b in boxes.values()])
    hi = np.array([b[1] for b in boxes.values()])
    ax = xviews._main_axis((lo + hi) / 2, np.prod(np.maximum(hi - lo, 1e-6), axis=1))
    iv = sorted(((min(np.r_[l @ ax, h @ ax]), max(np.r_[l @ ax, h @ ax])) for l, h in zip(lo, hi)))
    # pieces at the same place along the axis (the 4 bolts lie side by side round it) are one layer
    layers = []
    for a, b in iv:
        if layers and abs(a - layers[-1][0]) < 1e-6 and abs(b - layers[-1][1]) < 1e-6:
            continue
        layers.append((a, b))
    over = sum(1 for (a0, b0), (a1, b1) in zip(layers, layers[1:]) if a1 < b0 - 1e-6)
    RES["stack_axis"] = [round(float(c), 3) for c in ax]
    RES["stack_layers"] = len(layers)
    RES["stack_overlaps_after"] = over
    # the user moves the pulley 80 mm further along; Explode again: the move wins; Spread changed: it stays
    pul = ob(sc, "PULLEY")
    _n, way = xviews.way_of(pul)
    RES["pulley_way"] = [round(c, 3) for c in way] if way else None
    ent = xviews._PLAN["plan"][pul][0]
    xviews.move_piece(sc, pul["fr_uid"], ent + way * 0.08)
    bpy.context.view_layer.update()
    w_moved = pul.matrix_world.translation.copy()
    xviews.explode(sc)
    v.spread = 2.0
    bpy.context.view_layer.update()
    RES["move_wins_over_explode_and_spread"] = (pul.matrix_world.translation - w_moved).length < 1e-6
    v.spread = 1.0
    # slider 0 / 50 / 100
    sc.fr_xv.position = 0.0
    RES["slider_0_is_cad"] = same(places(sc), cad)
    sc.fr_xv.position = 50.0
    bpy.context.view_layer.update()
    half = pul.matrix_world.translation.copy()
    sc.fr_xv.position = 100.0
    bpy.context.view_layer.update()
    full = pul.matrix_world.translation.copy()
    c0 = Vector(cad[pul["fr_uid"]][:3, 3])
    RES["slider_50_halfway"] = ((half - c0) - (full - c0) * 0.5).length < 1e-6
    # reset this part
    sc.fr_xv.current = pul["fr_uid"]
    bpy.ops.fresing.xv_reset_part()
    bpy.context.view_layer.update()
    RES["reset_part_back_to_explode"] = (pul.matrix_world.translation - (c0 + ent)).length < 1e-5 if True else None
    # keep in place: the housing's cover stays
    cov = ob(sc, "COVER")
    sc.fr_xv.current = cov["fr_uid"]
    bpy.ops.fresing.xv_keep()
    RES["keep_in_place_at_cad"] = bool(np.abs(places(sc)[cov["fr_uid"]] - cad[cov["fr_uid"]]).max() < 1e-6)
    # save + reopen: the views come back, the places are worked out again
    xviews.move_piece(sc, pul["fr_uid"], ent + way * 0.08)
    before = places(sc)
    path = os.path.join(OUT, "spindle.blend")
    xviews.reset(sc)                                   # derived places are not what the project keeps
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    xviews.forget()
    sc = bpy.context.scene
    RES["reopen_views"] = [(v.name, v.kind, len(v.parts)) for v in sc.fr_xv.views]
    RES["reopen_at_cad_until_shown"] = same(places(sc), cad)
    xviews.show(sc)
    RES["reopen_same_places"] = same(places(sc), before, 1e-5)
    unload()


def crane():
    sc = load("test_crane_a.step")
    cad = places(sc)
    v = new_view(sc, name="Crane by level", kind="LEVELS", spread=0.8)
    t = time.perf_counter()
    n = xviews.explode(sc)
    RES["crane_levels_explode_s"] = round(time.perf_counter() - t, 4)
    RES["crane_levels_pieces"] = n
    trolley, wheel = ob(sc, "TROLLEY.ASM"), next(o for o in sc.objects if o.get("fr_name") == "WHEEL")
    # the user moves a wheel inside its trolley (parent frame), then moves the whole trolley
    _n, way = xviews.way_of(wheel)
    ent_w = xviews._PLAN["plan"].get(wheel, (Vector(), ""))[0]
    xviews.move_piece(sc, wheel["fr_uid"], ent_w + (way or Vector((0, 1, 0))) * 0.15)
    bpy.context.view_layer.update()
    rel_before = trolley.matrix_world.inverted() @ wheel.matrix_world
    ent_t = xviews._PLAN["plan"].get(trolley, (Vector(), ""))[0]
    xviews.move_piece(sc, trolley["fr_uid"], ent_t + Vector((0, 0, 0.6)))
    bpy.context.view_layer.update()
    rel_after = trolley.matrix_world.inverted() @ wheel.matrix_world
    RES["tweaked_part_follows_its_sub_assembly"] = bool(np.abs(np.array(rel_after) - np.array(rel_before)).max() < 1e-6)
    p1 = places(sc)
    xviews.explode(sc)
    RES["crane_explode_again_keeps_moves"] = same(p1, places(sc))
    # a row for a part the model no longer has: kept (waits), nothing breaks
    r = v.parts.add()
    r.uid = "TEST.CRANE#1/GONE#1"
    r.offset = (0.1, 0, 0)
    xviews.forget()
    try:
        xviews.show(sc)
        RES["row_of_removed_part_harmless"] = True
    except Exception as exc:  # noqa: BLE001
        RES["row_of_removed_part_harmless"] = repr(exc)
    # bytes per row in the saved file: 100 and 1,000 rows (uids as long as the crane's)
    xviews.reset(sc)
    base = os.path.join(OUT, "crane_0.blend")
    v.parts.clear()
    bpy.ops.wm.save_as_mainfile(filepath=base, compress=False)
    s0 = os.path.getsize(base)
    uid = wheel["fr_uid"]
    for n_rows in (100, 1000):
        v.parts.clear()
        for i in range(n_rows):
            q = v.parts.add()
            q.uid = f"{uid[:-2]}#{i + 1}"            # e.g. TEST.CRANE#1/TROLLEY.ASM#1/WHEEL#17
            q.offset = (0.01 * i, 0.002, 0.0)
        p = os.path.join(OUT, f"crane_{n_rows}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=False)
        RES[f"bytes_per_row_{n_rows}"] = round((os.path.getsize(p) - s0) / n_rows, 1)
        RES[f"json_bytes_per_row_{n_rows}"] = round(len(json.dumps(
            [{"uid": q.uid, "o": [round(c, 6) for c in q.offset]} for q in v.parts])) / n_rows, 1)
    RES["uid_length"] = len(uid)
    # radial and along-X on the whole crane: the numbers of pieces
    for kind in ("RADIAL", "STACK", "X"):
        v2 = new_view(sc, name=kind, kind=kind, spread=1.0)
        RES[f"crane_{kind.lower()}_pieces"] = xviews.explode(sc)
    unload()
    # an old project (no fr_xv): open it with the prototype registered
    sc = load("test_crane_a.step")
    unload()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "old.blend"))
    xviews.register("fresing_render")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "old.blend"))
    RES["old_project_opens_with_no_views"] = len(bpy.context.scene.fr_xv.views) == 0
    unload()


spindle()
crane()
print("RESULTS", json.dumps(RES, indent=1))
with open(os.path.join(OUT, "check_logic.json"), "w") as fh:
    json.dump(RES, fh, indent=1)
