"""0415: the Stress model's view speed in the REAL app (real Blender under xvfb, app template + extension).

xvfb-run -a -s "-screen 0 1920x1080x24" blender -p 0 0 1920 1080 --app-template fresing_render \
    [--enable-event-simulate] <project.blend> --python m_view.py -- <out.json> <phases> [variant knobs]

phases (comma list): regions, overlays, profile, orbit, render, loop_draw, loop_render
knobs (key=value after the phases): any of
    simplify=0.0..1     scene.render.simplify (viewport) child/subdiv - n/a for plain meshes, kept for completeness
    bounds=1            every mesh object drawn as Bounds (display_type) - the "lighter look while orbiting"
    hide_fasteners=1    parts in Fasteners groups hide_viewport=True
    noapp=1             remove every SpaceView3D draw handler of the app + its depsgraph handlers (what is left = Blender)
Numbers are CPU + llvmpipe (software OpenGL): compare forms and parts, not PCs."""
import bpy
import cProfile
import io
import json
import math
import os
import pstats
import sys
import time

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
PHASES = argv[1].split(",")
KNOBS = dict(a.split("=", 1) for a in argv[2:])
RES = {"phases": PHASES, "knobs": KNOBS}


def log(*a):
    print("0415", *a, flush=True)


def save():
    json.dump(RES, open(OUT, "w"), indent=1)


def main_view():
    best = None
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                r = [r for r in a.regions if r.type == "WINDOW"][0]
                if best is None or r.width * r.height > best[2].width * best[2].height:
                    best = (w, a, r)
    return best


def regions_of(w):
    out = []
    for a in w.screen.areas:
        for r in a.regions:
            if r.width > 1 and r.height > 1:
                out.append((a, r))
    return out


def timed_redraw(w, a, r, kind="DRAW", n=10, warm=2):
    with bpy.context.temp_override(window=w, area=a, region=r):
        if warm:
            bpy.ops.wm.redraw_timer(type=kind, iterations=warm)
        t0 = time.perf_counter()
        bpy.ops.wm.redraw_timer(type=kind, iterations=n)
        return (time.perf_counter() - t0) * 1000 / n


def apply_knobs(scene):
    import gpu
    RES["gpu"] = {"backend": bpy.context.preferences.system.gpu_backend,
                  "renderer": gpu.platform.renderer_get(), "version": gpu.platform.version_get()}
    RES["objects"] = len(bpy.data.objects)
    RES["mesh_objects"] = sum(1 for o in bpy.data.objects if o.type == "MESH")
    RES["visible_mesh_objects"] = sum(1 for o in scene.objects if o.type == "MESH" and o.visible_get())
    if KNOBS.get("bounds") == "1":
        for o in scene.objects:
            if o.type == "MESH":
                o.display_type = "BOUNDS"
    if KNOBS.get("hide_fasteners") == "1":
        n = 0
        for o in scene.objects:
            if o.type == "MESH" and str(o.get("fr_group", "")).startswith("Fasteners"):
                o.hide_viewport = True
                n += 1
        RES["hidden_fasteners"] = n
    parts = [o for o in scene.objects if o.type == "MESH" and o.get("fr_kind") == "part"]
    t0 = time.perf_counter()
    if KNOBS.get("app_hide_fasteners") == "1":   # the app's own Hide (tag: eye; 0381a: eye + disabled)
        logic = next(m for k, m in sys.modules.items() if k.endswith("fresing_render.blender.logic"))
        n = 0
        for o in parts:
            if str(o.get("fr_group", "")).startswith("Fasteners"):
                logic.set_visible_flags(o, True); n += 1
        RES["app_hidden"] = n
    if KNOBS.get("half_eye") == "1":            # what the app's Hide does today (0.2.294): hide with the eye
        for o in parts[::2]:
            o.hide_set(True)
    if KNOBS.get("half_off") == "1":            # 0381a: "disabled in viewports"
        for o in parts[::2]:
            o.hide_viewport = True
    if KNOBS.get("small_bounds"):              # parts smaller than N mm drawn as boxes (a light look while moving)
        lim = float(KNOBS["small_bounds"]) / 1000
        n = 0
        for o in parts:
            if max(o.dimensions) < lim:
                o.display_type = "BOUNDS"; n += 1
        RES["small_bounds_n"] = n
    if KNOBS.get("small_off"):                 # parts smaller than N mm not drawn
        lim = float(KNOBS["small_off"]) / 1000
        n = 0
        for o in parts:
            if max(o.dimensions) < lim:
                o.hide_viewport = True; n += 1
        RES["small_off_n"] = n
    bpy.context.view_layer.update()
    RES["knob_switch_s"] = round(time.perf_counter() - t0, 2)
    w0 = main_view()
    sp = w0[1].spaces.active
    if KNOBS.get("outline") == "0":
        sp.shading.show_object_outline = False
    if KNOBS.get("overlays") == "0":
        sp.overlay.show_overlays = False
    if KNOBS.get("noapp") == "1":
        removed = 0
        for lst in (bpy.app.handlers.depsgraph_update_post, bpy.app.handlers.depsgraph_update_pre):
            for h in list(lst):
                if "fresing" in getattr(h, "__module__", ""):
                    lst.remove(h)
                    removed += 1
        RES["app_handlers_removed"] = removed


def tri_count(scene):
    seen = {}
    placed = 0
    for o in scene.objects:
        if o.type == "MESH" and o.visible_get():
            me = o.data
            k = me.name
            if k not in seen:
                me.calc_loop_triangles()
                seen[k] = len(me.loop_triangles)
            placed += seen[k]
    return placed, sum(seen.values()), len(seen)


def ph_regions(w, a, r):
    sp = a.spaces.active
    RES["shading"] = {"type": sp.shading.type, "light": sp.shading.light, "color": sp.shading.color_type,
                      "cavity": sp.shading.show_cavity, "shadows": sp.shading.show_shadows,
                      "outline": sp.shading.show_object_outline, "xray": sp.shading.show_xray,
                      "overlays": sp.overlay.show_overlays, "aa": getattr(bpy.context.preferences.system, "viewport_aa", "?"),
                      "size": [r.width, r.height]}
    view = timed_redraw(w, a, r, "DRAW", 10, 3)
    RES["view_redraw_ms"] = round(view, 1)
    log("3D view redraw", round(view, 1), "ms")
    per = {}
    for aa, rr in regions_of(w):
        if aa == a and rr == r:
            continue
        key = f"{aa.type}/{rr.type}"
        try:
            per[key] = round(timed_redraw(w, aa, rr, "DRAW", 10, 2), 2)
        except Exception as exc:  # noqa
            per[key] = str(exc)[:80]
    RES["region_redraw_ms"] = per
    log("regions", per)
    RES["window_redraw_ms"] = round(timed_redraw(w, a, r, "DRAW_WIN", 5, 1), 1)
    log("whole window", RES["window_redraw_ms"])
    pr = cProfile.Profile()
    with bpy.context.temp_override(window=w, area=a, region=r):
        t0 = time.perf_counter()
        pr.enable()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN", iterations=5)
        pr.disable()
        wall = (time.perf_counter() - t0) * 1000 / 5
    s = io.StringIO()
    st = pstats.Stats(pr, stream=s)
    tot = sum(v[2] for v in st.stats.values()) * 1000 / 5           # own time of every Python function
    st.sort_stats("cumulative").print_stats(25)
    RES["window_python_ms"] = round(tot, 2)
    RES["window_wall_ms_profiled"] = round(wall, 1)
    RES["window_python_top"] = s.getvalue()[-6000:]
    log("python in a window redraw", round(tot, 2), "ms of", round(wall, 1))


def ph_overlays(w, a, r):
    sp = a.spaces.active
    ov, sh = sp.overlay, sp.shading
    rows = {}
    rows["as is"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    keep = (ov.show_overlays, sh.show_object_outline, sh.type, sh.show_cavity, sh.show_shadows, sh.show_xray,
            ov.show_wireframes, ov.show_floor, ov.show_axis_x)
    ov.show_overlays = False
    rows["overlays off"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    ov.show_overlays = True
    sh.show_object_outline = False
    rows["outline off"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    sh.show_object_outline = keep[1]
    sel = [o for o in bpy.context.view_layer.objects if o.select_get()]
    for o in bpy.context.view_layer.objects:
        if o.type == "MESH":
            o.select_set(True)
    rows["everything selected"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    for o in bpy.context.view_layer.objects:
        o.select_set(o in sel)
    sh.type = "WIREFRAME"
    rows["wireframe"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    sh.type = "SOLID"
    sh.show_cavity = True
    rows["cavity on"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    sh.show_cavity = keep[3]
    sh.show_shadows = True
    rows["shadows on"] = timed_redraw(w, a, r, "DRAW", 8, 2)
    sh.show_shadows = keep[4]
    ov.show_overlays = keep[0]
    # region size: the raster share (llvmpipe) - a quarter of the pixels
    RES["overlay_rows_ms"] = {k: round(v, 1) for k, v in rows.items()}
    log("overlay rows", RES["overlay_rows_ms"])


def ph_orbit_py(w, a, r):
    """View turned from Python + the 3D view drawn: what one orbit step costs without the event loop."""
    rv = a.spaces.active.region_3d
    q0 = rv.view_rotation.copy()
    from mathutils import Quaternion
    t = []
    for k in range(16):
        rv.view_rotation = Quaternion((0, 0, 1), math.radians(4 * (k + 1))) @ q0
        with bpy.context.temp_override(window=w, area=a, region=r):
            t0 = time.perf_counter()
            bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
            t.append((time.perf_counter() - t0) * 1000)
    pr = cProfile.Profile()
    with bpy.context.temp_override(window=w, area=a, region=r):
        pr.enable()
        for k in range(4):
            rv.view_rotation = Quaternion((0, 0, 1), math.radians(-4 * (k + 1))) @ q0
            bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        pr.disable()
    st = pstats.Stats(pr)
    RES["orbit_python_ms"] = round(sum(v[2] for v in st.stats.values()) * 1000 / 4, 2)
    s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(8)
    RES["orbit_python_top"] = s.getvalue()[-2500:]
    rv.view_rotation = q0
    try:
        RES["rss_mb"] = round(int([l for l in open("/proc/self/status") if l.startswith("VmRSS")][0].split()[1]) / 1024)
    except Exception:  # noqa
        pass
    t.sort()
    RES["orbit_py_ms"] = round(sum(t[2:-2]) / (len(t) - 4), 1)
    log("orbit step (python)", RES["orbit_py_ms"])


def ph_render(scene):
    """stress.solid exactly: Workbench F12 render 1920 x 1080 + variants."""
    from mathutils import Matrix
    cam = scene.camera
    if cam is None:
        from fresing_render.blender import cameras  # noqa  (the installed package name differs)
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    rows = {}

    def go(label, n=3, res=(1920, 1080), pct=100, aa=None):
        r.resolution_x, r.resolution_y, r.resolution_percentage = res[0], res[1], pct
        if aa:
            scene.display.render_aa = aa
        t = []
        for k in range(n):
            t0 = time.perf_counter()
            bpy.ops.render.render(write_still=False)
            t.append(time.perf_counter() - t0)
        rows[label] = [round(x, 2) for x in t]
        log("render", label, rows[label])

    RES["render_aa_default"] = scene.display.render_aa
    go("stress.solid as is (1920x1080, AA %s)" % scene.display.render_aa)
    go("AA off", aa="OFF")
    go("AA off, 10 % size", pct=10, aa="OFF")
    RES["render_rows_s"] = rows


def ph_loop(w, a, r, kind, secs=float(os.environ.get("LOOP_S", "25"))):
    open(OUT + ".go", "w").write("go")
    t_end = time.time() + secs
    n = 0
    scene = bpy.context.scene
    rv = a.spaces.active.region_3d
    from mathutils import Quaternion
    q0 = rv.view_rotation.copy()
    if kind == "render":
        scene.render.engine = "BLENDER_WORKBENCH"; scene.display.render_aa = "OFF"
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1920, 1080, 10
    while time.time() < t_end:
        if kind == "draw":
            rv.view_rotation = Quaternion((0, 0, 1), math.radians(3 * (n % 40))) @ q0
            with bpy.context.temp_override(window=w, area=a, region=r):
                bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
        else:
            bpy.ops.render.render(write_still=False)
        n += 1
    RES["loop_" + kind] = n
    RES["loop_" + kind + "_ms_each"] = round(secs * 1000 / max(1, n), 1)
    os.remove(OUT + ".go")


# ---- event-simulated orbit (needs --enable-event-simulate): the real interactive loop ----
ORB = {"draws": [], "deps": 0, "k": 0, "phase": 0}


def _post_draw():
    ORB["draws"].append(time.perf_counter())


def _deps(*_a):
    ORB["deps"] += 1


def ph_orbit_events(w, a, r, done):
    h = bpy.types.SpaceView3D.draw_handler_add(_post_draw, (), "WINDOW", "POST_PIXEL")
    bpy.app.handlers.depsgraph_update_post.append(_deps)
    cx, cy = r.x + r.width // 2, r.y + r.height // 2
    STEPS = 40
    # other regions' draws during the orbit
    others = {}

    def _count(key):
        def f():
            others[key] = others.get(key, 0) + 1
        return f
    hs = []
    for rt in ("UI", "TOOLS", "HEADER"):
        try:
            hs.append((bpy.types.SpaceView3D.draw_handler_add(_count(rt), (), rt, "POST_PIXEL"), rt))
        except Exception:  # noqa
            pass

    def step():
        k = ORB["k"]
        if k == 0:
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=cx, y=cy)
        elif k == 1:
            ORB["draws"].clear(); ORB["deps"] = 0; others.clear()
            ORB["t0"] = time.perf_counter()
            w.event_simulate(type="MIDDLEMOUSE", value="PRESS", x=cx, y=cy)
        elif k < STEPS + 2:
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=cx + 12 * (k - 1), y=cy + 2 * (k - 1))
        elif k == STEPS + 2:
            ORB["t1"] = time.perf_counter()
            w.event_simulate(type="MIDDLEMOUSE", value="RELEASE", x=cx + 12 * STEPS, y=cy)
        else:
            d = ORB["draws"]
            gaps = sorted((b - a_) * 1000 for a_, b in zip(d, d[1:]))
            RES["orbit_events"] = {
                "moves": STEPS, "view_draws": len(d), "seconds": round(ORB["t1"] - ORB["t0"], 2),
                "pictures_per_s": round(len(d) / max(1e-6, ORB["t1"] - ORB["t0"]), 2),
                "median_gap_ms": round(gaps[len(gaps) // 2], 1) if gaps else None,
                "depsgraph_updates": ORB["deps"], "other_region_draws": dict(others)}
            log("orbit events", RES["orbit_events"])
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
            for hh, rt in hs:
                bpy.types.SpaceView3D.draw_handler_remove(hh, rt)
            bpy.app.handlers.depsgraph_update_post.remove(_deps)
            done()
            return None
        ORB["k"] += 1
        return 0.0
    bpy.app.timers.register(step, first_interval=0.2)


def ph_dragcount(w, a, r, done):
    """A joint dragged from a timer (as a slider would set it): which regions draw per step, and how long a step takes
    in the running app (scene update + every redraw it causes)."""
    joints = next(m for k, m in sys.modules.items() if k.endswith("fresing_render.blender.joints"))
    stress = next((m for k, m in sys.modules.items() if k.endswith("fresing_render.pccheck.stress")), None)
    if stress is None:
        import importlib
        base = next(k for k in sys.modules if k.endswith("fresing_render.blender.joints"))[:-len(".blender.joints")]
        stress = importlib.import_module(base + ".pccheck.stress")
    scene = bpy.context.scene
    j = stress._joint(scene, ": Slew")
    cnt = {}
    def mk(key):
        def f():
            cnt[key] = cnt.get(key, 0) + 1
        return f
    hs = [(bpy.types.SpaceView3D.draw_handler_add(mk(rt), (), rt, "POST_PIXEL"), rt) for rt in ("WINDOW", "UI", "TOOLS", "HEADER")]
    st = {"k": 0, "t": []}
    def step():
        k = st["k"]
        if k == 0:
            cnt.clear(); st["t0"] = time.perf_counter()
        if k < 20:
            joints.set_value(j, math.radians(3 * (k + 1)))
            st["k"] += 1
            return 0.0
        dt = time.perf_counter() - st["t0"]
        RES["drag_in_app"] = {"steps": 20, "seconds": round(dt, 2), "ms_per_step": round(dt * 50, 1), "draws": dict(cnt)}
        log("drag in app", RES["drag_in_app"])
        for h, rt in hs:
            bpy.types.SpaceView3D.draw_handler_remove(h, rt)
        done()
        return None
    bpy.app.timers.register(step, first_interval=0.5)


def run():
    try:
        return _run()
    except Exception:
        import traceback
        traceback.print_exc()
        RES["error"] = traceback.format_exc()[-2000:]
        save()
        bpy.ops.wm.quit_blender()


def _run():
    scene = bpy.context.scene
    w, a, r = main_view()
    sp = a.spaces.active
    sp.shading.type = "SOLID"
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_all()
    apply_knobs(scene)
    p, u, nm = tri_count(scene)
    RES["triangles_placed"], RES["triangles_unique"], RES["meshes_visible"] = p, u, nm
    log("objects", RES["objects"], "visible meshes", RES["visible_mesh_objects"], "tris", p, u)
    rest = []
    for ph in PHASES:
        t0 = time.perf_counter()
        if ph == "regions":
            ph_regions(w, a, r)
        elif ph == "overlays":
            ph_overlays(w, a, r)
        elif ph == "orbitpy":
            ph_orbit_py(w, a, r)
        elif ph == "render":
            ph_render(scene)
        elif ph == "loop_draw":
            ph_loop(w, a, r, "draw")
        elif ph == "loop_render":
            ph_loop(w, a, r, "render")
        elif ph in ("orbit", "dragcount"):
            rest.append(ph)
            continue
        RES.setdefault("phase_s", {})[ph] = round(time.perf_counter() - t0, 1)
        save()

    def finish():
        save()
        log("done")
        bpy.ops.wm.quit_blender()
    if rest == ["dragcount"]:
        ph_dragcount(w, a, r, finish)
    elif rest:
        ph_orbit_events(w, a, r, finish)
    else:
        finish()
    return None


bpy.app.timers.register(run, first_interval=float(os.environ.get("M_WAIT", "12")))
