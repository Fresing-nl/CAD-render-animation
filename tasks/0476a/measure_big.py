"""Task 0476a: a list row's show measured on a big model in the real app (and the ship pictures).

    BLENDER_USER_RESOURCES=~/fr_user MEASURE_STEP=<model.step> MEASURE_OUT=<folder> [MEASURE_ROWS=<rows>] \\
        [MEASURE_PICTURES=1] [MEASURE_HIDE=<top assembly names, comma>] \\
        xvfb-run -a -s "-screen 0 2800x1600x24" blender -p 0 0 2800 1600 --app-template fresing_render --enable-event-simulate \\
        --python tasks/0476a/measure_big.py

The model is imported at Normal. Rows: ``group`` = the biggest paint group, ``asm:<name>`` = a top sub-assembly's
parts (as 2 Structure's row), ``group:<name>``. For each row and look: the show (click until the arrays are made),
our draw per redraw (the time inside part_show's draw handler, over 3 full window draws), the arrays' memory, the
label. A part of the row moved: the next redraw. MEASURE_PICTURES: the view 2560 px wide per row in its standard look
(Tint + edges). Results: ``<out>/measure.json`` and lines "MEASURE …" in the log. Nothing of the model is kept.
"""

import json
import os
import subprocess
import time
import traceback

import bpy
from mathutils import Vector

STEP = os.environ["MEASURE_STEP"]
OUT = os.environ.get("MEASURE_OUT", "/tmp/measure_big")
ROWS = [r for r in os.environ.get("MEASURE_ROWS", "group").split(";") if r]
PICS = os.environ.get("MEASURE_PICTURES", "") == "1"
HIDE = [h for h in os.environ.get("MEASURE_HIDE", "").split(",") if h]
LOOKS = ("TINT", "TINT_EDGES", "EDGES", "SEE_THROUGH", "FADED")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "measure.log"), "w")
RES = {"model": os.path.basename(STEP), "rows": []}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[MEASURE]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def mod(name):
    import importlib

    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def draw_now():
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)


def rss_mb():
    with open("/proc/self/status") as fh:
        for ln in fh:
            if ln.startswith("VmRSS:"):
                return int(ln.split()[1]) / 1024.0
    return 0.0


def geo_mb():
    ps = mod("blender.part_show")
    total = 0
    for key in ("main", "riders"):
        g = (ps._S["geo"] or {}).get(key) or {}
        total += sum(getattr(v, "nbytes", 0) for v in g.values())
    return total / 1e6


def rows_of(scene):
    build = mod("blender.build")
    tm = mod("blender.tree_maps")
    out = []
    by_group = {}
    for ob in scene.objects:
        g = ob.get(build.PROP_GROUP)
        if g and ob.type == "MESH":
            by_group.setdefault(g, []).append(ob)
    roots = build.model_roots(scene)
    for r in ROWS:
        if r == "group":
            name, objs = max(by_group.items(), key=lambda kv: len(kv[1]))
            out.append(("groups", name, objs))
        elif r.startswith("group:"):
            out.append(("groups", r[6:], by_group.get(r[6:], [])))
        elif r.startswith("asm:"):
            maps = tm.Maps()
            top = [c for root in roots for c in maps.children(root) if c.get(build.PROP_NAME) == r[4:]]
            out.append(("structure", r[4:], top))
    return out


def frame_view(objs):
    pts = []
    for ob in objs[:: max(1, len(objs) // 400)]:
        pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[k] for p in pts) for k in range(3)])
    hi = Vector([max(p[k] for p in pts) for k in range(3)])
    mid, size = (lo + hi) / 2, (hi - lo).length
    rv = ui()[1].spaces[0].region_3d
    rv.view_perspective = "PERSP"
    eye = mid + Vector((0.55, -0.75, 0.45)).normalized() * size * 1.4
    rv.view_rotation = (mid - eye).to_track_quat("-Z", "Y")
    rv.view_location = mid
    rv.view_distance = (mid - eye).length


def grab(name):
    win, _a, region = ui()
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", "-crop",
                    f"{region.width}x{region.height}+{region.x}+{win.height - (region.y + region.height)}", "+repage",
                    path], check=False)
    return path


STATE = {"step": 0, "t": 0.0}


def run():
    st = STATE
    try:
        if st["step"] == 0:
            win, _a, _r = ui()
            win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
            win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
            bpy.context.preferences.system.use_region_overlap = False
            st["step"] = 0.5          # an Esc in the same step as the import cancels it (CLAUDE.md section 8)
            return 1.0
        if st["step"] == 0.5:
            st["t"] = time.time()
            with override():
                bpy.ops.fresing.import_step(filepath=STEP, quality="normal")
            st["step"] = 1
            return 5.0
        if st["step"] == 1:
            if bpy.context.scene.fresing.model_count == 0:
                return 5.0
            log(f"imported in {time.time() - st['t']:.0f} s, {len(bpy.context.scene.objects)} objects")
            sc = bpy.context.scene
            sp = ui()[1].spaces[0]
            sp.show_region_ui = False
            ov = sp.overlay
            ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
            sp.shading.type = "SOLID"
            if HIDE:
                build = mod("blender.build")
                tm = mod("blender.tree_maps")
                maps = tm.Maps()
                for root in build.model_roots(sc):
                    for c in maps.children(root):
                        if c.get(build.PROP_NAME) in HIDE:
                            mod("blender.logic").set_hidden(c, True)
            measure(sc)
            st["step"] = 2
            return 1.0
    except Exception:
        log("ERROR", traceback.format_exc())
    LOG.close()
    with open(os.path.join(OUT, "measure.json"), "w") as fh:
        json.dump(RES, fh, indent=1)
    bpy.ops.wm.quit_blender()
    return None


def measure(sc):
    ps = mod("blender.part_show")
    t0 = time.perf_counter()
    rows = rows_of(sc)
    log(f"rows found in {time.perf_counter() - t0:.2f} s (once, not per click)")
    draw_now()
    t0 = time.perf_counter()
    draw_now()
    base = time.perf_counter() - t0
    log(f"a whole window draw with nothing shown: {base:.2f} s")
    RES["window_draw_s"] = base
    for kind, name, objs in rows:
        with override():                            # the row's parts (a sub-assembly's empty has no size of its own)
            ps.show(sc, objs, kind=kind, label=name, look="TINT")
        parts = list(ps.held()["main"])
        ps.clear()
        frame_view(parts)
        big = sorted(parts, key=lambda o: -max(o.dimensions))[:5]
        log("largest parts of the row: " + "; ".join(
            f"{o.name} {max(o.dimensions):.2f} m at {tuple(round(v, 1) for v in o.matrix_world.translation)}" for o in big))
        draw_now()
        row = {"kind": kind, "name": name, "parts": 0, "looks": {}}
        for look in LOOKS:
            m0 = rss_mb()
            t0 = time.perf_counter()
            with override():
                ps.show(sc, objs, kind=kind, label=name, look=look)
            show = time.perf_counter() - t0
            s = ps.stats()
            draws = []
            for _ in range(3):
                draw_now()
                draws.append(ps.stats().get("draw_s", 0.0))
            r = {"show_s": show, "draw_s": sorted(draws)[1], "first_draw_s": ps.stats().get("first_draw_s", 0.0),
                 "arrays_mb": geo_mb(), "rss_more_mb": rss_mb() - m0, "tris": s.get("tris"), "edges": s.get("edges"),
                 "note": s.get("note", ""), "text": ps.label_text()}
            row["parts"] = s.get("parts", 0)
            row["looks"][look] = r
            log(f"MEASURE {name} · {look}: {row['parts']} parts, show {show * 1000:.0f} ms, our draw "
                f"{r['draw_s'] * 1000:.1f} ms (first {r['first_draw_s'] * 1000:.0f} ms), arrays {r['arrays_mb']:.0f} MB, "
                f"tris {r['tris']}, edges {r['edges']}, label '{r['text']}'")
            if look == "TINT_EDGES":
                if PICS:
                    draw_now()
                    log("picture", grab(f"big_{kind}_{len(RES['rows'])}.png"))
                one = ps.held()["main"][0]
                one.location.z += 0.05
                mod("blender.joints").tag_moved(one) if hasattr(mod("blender.joints"), "tag_moved") else None
                bpy.context.view_layer.update()
                t0 = time.perf_counter()
                draw_now()
                r["moved_redraw_s"] = time.perf_counter() - t0
                r["moved_make_s"] = ps.stats().get("make_s", 0.0)
                log(f"MEASURE {name}: a part moved – the next window draw {r['moved_redraw_s']:.2f} s "
                    f"(arrays made again in {r['moved_make_s'] * 1000:.0f} ms)")
                one.location.z -= 0.05
                bpy.context.view_layer.update()
        ps.clear()
        draw_now()
        RES["rows"].append(row)


bpy.app.timers.register(run, first_interval=3.0, persistent=True)
