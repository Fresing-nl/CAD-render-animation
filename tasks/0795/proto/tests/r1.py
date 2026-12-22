import os, sys, time, math, subprocess, traceback
sys.path.insert(0, os.environ.get('PROTO','/tmp/claude-0/s/422581138469/scratchpad/dev'))
import bpy, numpy as np
from mathutils import Quaternion, Vector
import soil_live as SL, demo_scene as D
OUT = os.environ["OUT"]; STRESS = os.environ.get("STRESS", ""); os.makedirs(OUT, exist_ok=True)
S = {}; STEPS = []
def log(*a): print("[R1]", *a, flush=True)
def step(f): STEPS.append(f); return f
def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
def mod(n):
    import importlib; return importlib.import_module(pkg() + "." + n)
def ui():
    w = bpy.context.window_manager.windows[0]
    a = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    return w, a, next(r for r in a.regions if r.type == "WINDOW")
def ov():
    w, a, r = ui(); return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r, scene=w.scene)
def shot(n): subprocess.run(["import", "-window", "root", "-depth", "8", os.path.join(OUT, n + ".png")], check=False)
def redraw():
    for a in ui()[0].screen.areas: a.tag_redraw()
def state():
    lv = S["lv"]; return {k: (v[0].copy(), v[1].copy()) for k, v in lv.field.tiles.items()}
def ident(a, b): return a is not None and a.keys() == b.keys() and all(a[k] is b[k] for k in a)
def eq(a, b): return a.keys() == b.keys() and all(np.abs(a[k][0] - b[k][0]).max() < 1e-6 for k in a)
def med(l): return "median %.1f, worst 5%% %.1f ms (%d)" % (np.median(l), np.percentile(l, 95), len(l)) if l else "-"
def clear():
    for l in SL.LOG.values(): l.clear()
def joint(n): return next(j for j in bpy.context.scene.fresing.joints if j.name == n)
def look(at, dist, turn, tilt):
    a = ui()[1].spaces.active; r = a.region_3d; r.view_perspective = "PERSP"
    r.view_location = at; r.view_distance = dist
    r.view_rotation = Quaternion((0, 0, 1), math.radians(turn)) @ Quaternion((1, 0, 0), math.radians(tilt))

@step
def esc():
    w, a, r = ui()
    for v in ("PRESS", "RELEASE"): w.event_simulate(type="ESC", value=v, x=r.x + 300, y=r.y + 300)
    return 1.0
@step
def imp():
    if STRESS:
        with ov(): log("import", bpy.ops.fresing.import_step(filepath=STRESS, quality="draft"))
    return 1.0
@step
def wait():
    if STRESS and bpy.context.scene.fresing.model_count == 0: return "wait"
    log("objects", len(bpy.context.scene.objects)); return 2.0
@step
def make():
    sc = bpy.context.scene
    off = (0, -30.0) if STRESS else (0, 0)
    d = S["d"] = D.set_up(sc, "trencher", "Dry sand", frames=150, speed=0.75)
    log("mover", d["mover"], "J", bool(d["J"]))
    J = S["J"] = d["J"]
    J.set_value(joint("Lift"), 1.0, use_limits=False); bpy.context.view_layer.update()
    S["lv"] = SL.start(sc, d["tools"], kind="Dry sand", base=D.hills, press=d["press"], rect=(-9, -9, 15, 9), material=SL.sand_material("Dry sand"))
    look((1.6, 0, 0.1), 9.0, 28, 62)
    a = ui()[1].spaces.active; a.shading.type = "SOLID"; a.shading.light = "STUDIO"; a.shading.color_type = "MATERIAL"; a.shading.show_shadows = True; a.shading.show_cavity = True; a.shading.show_object_outline = False
    a.overlay.show_overlays = False
    with ov(): bpy.ops.ed.undo_push(message="Ready")
    S["s0"] = state(); clear(); S["n"] = 0; S["t"] = time.time(); return 1.0
def drag(name, a, b, n, tag):
    def f():
        k = S["n"]
        if k <= 1 and name == "Travel": S["began"] = S["lv"].sim.keep()[0]
        if name == "Travel" and k < 4:
            now = S["lv"].sim.keep()[0]; pr = S.get("pr") or now
            log("k", k, "t", round(S["lv"].sim.t, 3), "drag age", round(time.perf_counter() - S["lv"].drag, 2), "awake", len(S["lv"].sim.awake), "hist", len(S["lv"].history), "change mm", max(float(np.abs(now[q][0]-pr[q][0]).max())*1000 for q in pr if q in now)); S["pr"] = now
        v = a + (b - a) * k / n
        S["J"].set_value(joint(name), v, use_limits=False)
        if k % 6 == 0 and tag and not STRESS: shot(f"{tag}{k:03d}")
        redraw(); S["n"] += 1
        if k >= n:
            S["n"] = 0; log("drag", name, "handler", med(SL.LOG["ms"]), "sim", med(SL.LOG["sim"]), "draw", med(SL.LOG["draw"])); clear()
            with ov(): bpy.ops.ed.undo_push(message="Drag " + name)
            return 0.8
        return "again"
    f.__name__ = "drag" + name; return f
STEPS.append(drag("Lift", 1.0, 0.0, 24, "a"))
@step
def keep1(): S["s1"] = state(); S["v1"] = S["J"].get_value(joint("Lift")); return 0.2
STEPS.append(drag("Travel", 0.0, 2.6, 78, "b"))
@step
def undo():
    S["s2"] = state(); shot("dragged"); log("dug tiles", len(S["s2"]), "volume", round(S["lv"].field.volume(), 3))
    S["ended"] = S["lv"].sim.keep()[0]
    with ov(): bpy.ops.ed.undo()
    return 0.5
@step
def undone():
    sc = bpy.context.scene; now = state(); shot("undone"); lv=S["lv"]
    log("Ctrl+Z: travel", round(S["J"].get_value(joint("Travel")), 3), "soil as when the drag began: worst difference mm", None if not lv.put_back else max(float(np.abs(lv.put_back[1][k][0] - S["began"][k][0]).max()) * 1000 for k in S["began"]), "dug tiles", len(now))
    with ov(): bpy.ops.ed.redo()
    return 0.5
@step
def redone():
    log("redo: travel", round(S["J"].get_value(joint("Travel")), 3), "soil as dragged", S["lv"].put_back is not None and ident(S["lv"].put_back[1], S["ended"])); clear(); return 0.2
@step
def anim():
    sc = bpy.context.scene; J = S["J"]
    J.set_value(joint("Lift"), 1.0, use_limits=False); J.set_value(joint("Travel"), 0.0, use_limits=False)
    a = sc.fresing.animations.add(); a.name, a.tail, a.fps = "Dig", 0.0, "25"
    for nm, st, du, to in (("Lift", 0.0, 1.0, 0.0), ("Travel", 1.0, 5.0, 3.5)):
        b = a.blocks.add(); b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", nm, st, du, "SMOOTH"
        for p, v in (("to_dist", to), ("to_mm", to * 1000), ("to_slide", to), ("to_distance", to)):
            if hasattr(b, p): setattr(b, p, v); S["prop"] = p
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    t = time.time(); log("build", mod("blender.animation").bake(sc, a), round(time.time() - t, 2), "s; frames", sc.frame_start, sc.frame_end, S.get("prop"))
    return 0.5
@step
def path():
    sc = bpy.context.scene; lv = S["lv"]; lv.reset(sc); t = time.time(); lv.read_path(sc); sc.frame_set(1); log("read path", round(time.time() - t, 2), "s", len(lv.path)); clear()
    with ov(): bpy.ops.screen.animation_play()
    S["t"] = time.time(); S["f0"] = sc.frame_current; return "play"
@step
def played():
    log("playing: handler", med(SL.LOG["ms"]), "sim", med(SL.LOG["sim"]), "draw", med(SL.LOG["draw"])); clear()
    with ov(): bpy.ops.screen.animation_cancel(restore_frame=False)
    bpy.context.scene.frame_set(110); return 2.5
@step
def scrub():
    if S["lv"].want is not None: return "wait"
    S["f110"] = state(); shot("f110"); bpy.context.scene.frame_set(40); return 1.5
@step
def scrub2():
    if S["lv"].want is not None: return "wait"
    shot("f040"); bpy.context.scene.frame_set(110); return 1.5
@step
def scrub3():
    if S["lv"].want is not None: return "wait"
    log("back to 110 the same", eq(state(), S["f110"])); 
    sc = bpy.context.scene; a = sc.fresing.animations[sc.fresing.animations_index]
    b = a.blocks[1]; setattr(b, S["prop"], getattr(b, S["prop"]) * 0.5)
    mod("blender.animation").bake(sc, a); sc.frame_set(110); return 4.0
@step
def changed():
    lv = S["lv"]
    if lv.want is not None or lv.path is None: return "wait"
    log("changed path: noticed and read again", lv.path is not None and lv.exact, "soil differs", not eq(state(), S["f110"])); shot("changed110")
    log("handler", med(SL.LOG["ms"])); return 0.3
@step
def speed():
    sc = bpy.context.scene; lv = S["lv"]; lv.reset(sc); t = time.time(); lv.read_path(sc); log("read path", round(time.time() - t, 2), "s"); sc.frame_set(1); clear()
    a = []; J = S["J"]
    for f in range(2, 91):
        t = time.perf_counter(); sc.frame_set(f); a.append((time.perf_counter() - t) * 1000)
    log("frame_set with the sand", med(a[30:]), "| handler", med(SL.LOG["ms"][30:]), "sim", med(SL.LOG["sim"][30:]), "draw", med(SL.LOG["draw"][30:]), lv.summary())
    SL.LIVE.clear(); a = []
    for f in range(91, 150):
        t = time.perf_counter(); sc.frame_set(f); a.append((time.perf_counter() - t) * 1000)
    log("frame_set without the sand", med(a), "objects", len(sc.objects))
    return 0.2
@step
def film():
    n = S.setdefault("fn", 0); J = S["J"]
    if n == 0:
        look((1.5, -0.1, 0.0), 6.0, -52, 60)
        o = ui()[1].spaces.active; o.show_region_ui = False; o.show_region_toolbar = False; o.shading.show_object_outline = False
    if n > 80: return 0.1
    lift = 1.0 - min(n / 18, 1); tr = max(0, n - 14) * 0.045
    if n > 1:
        if tr: J.set_value(joint("Travel"), tr, use_limits=False)
        if n < 20: J.set_value(joint("Lift"), lift, use_limits=False)
        bpy.context.view_layer.update()
    redraw(); bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1); 
    w, a, r = ui()
    subprocess.run(["import", "-window", "root", "-crop", "%dx%d+%d+%d" % (a.width, a.height, a.x, w.height - a.y - a.height), "+repage", "-depth", "8", os.path.join(OUT, "v%03d.png" % n)], check=False)
    S["fn"] = n + 1; return "again"
@step
def bye(): log("END"); bpy.ops.wm.quit_blender(); return None
P = os.environ.get("PART", "")
names = {"V": "esc imp wait make film bye", "A": "esc imp wait make dragLift keep1 dragTravel undo undone redone bye", "S": "esc imp wait make anim speed bye", "B": "esc imp wait make anim path played scrub scrub2 scrub3 changed bye"}.get(P)
if names: STEPS[:] = [f for f in STEPS if f.__name__ in names.split()]
i = [0]; t0 = [0]
def drive():
    if i[0] >= len(STEPS): return None
    f = STEPS[i[0]]
    try: r = f() if not (f.__name__ == "path" and S.get("playing")) else "play"
    except Exception: log("ERROR", f.__name__, traceback.format_exc()); r = 0.5
    if r == "again": return 0.02
    if r == "play":
        S["playing"] = True; sc = bpy.context.scene
        S["shots"] = S.get("shots", 0) + 1
        if time.time() - S["t"] > 4:
            log("played frames", len(SL.LOG["ms"]), "in 4 s, at frame", sc.frame_current); i[0] += 1; return 0.05
        return 0.5
    if r == "wait":
        w, a, rg = ui(); w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=rg.x + 300 + int(time.time()) % 7, y=rg.y + 300)
        t0[0] = t0[0] or time.time()
        if time.time() - t0[0] < 500: return 0.3
    i[0] += 1; return r
bpy.app.timers.register(drive, first_interval=3.0, persistent=True)
