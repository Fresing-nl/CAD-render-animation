"""Real app (xvfb): the test drum built; Grooves changed while the animation plays; Ctrl+Z / redo; Read it again
undone. Each check: the drawn rope's end meets the free cable's start, the status, the drum's turn per metre.
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate --python ra_undo.py"""
import math, os, time, traceback, importlib
import bpy, numpy as np
OUT = os.environ.get("UITEST_OUT", "/tmp/claude-0/s/ra"); os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ra_undo.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "data", "test_spool.step")
def log(*a):
    m = " ".join(str(x) for x in a); print("[RA]", m, flush=True); LOG.write(m + "\n"); LOG.flush()
def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
def mod(n): return importlib.import_module(pkg() + "." + n)
def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region
def ov():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)
def op(idn, **kw):
    g, n = idn.split(".")
    with ov():
        return getattr(getattr(bpy.ops, g), n)("EXEC_DEFAULT", True, **kw)
def sc(): return bpy.context.scene
def state(tag):
    s = sc(); SP, P, J = mod("blender.spool"), mod("blender.paths"), mod("blender.joints")
    S = mod("core.spool")
    out = []
    for f in (1, 60, 120, 200):
        s.frame_set(f); bpy.context.view_layer.update()
        sp = SP.find(s, "Drum"); it = P.find(s, sp.cable)
        Pn = np.asarray(P.shape_now(s, it), float)
        pay = SP.payout(s, sp); Lv = float(sp.wound) - pay
        rp = np.asarray(SP.rope_point(s, sp, np.array([Lv])), float).reshape(-1, 3)[0]
        F = np.asarray(SP.frame_cad(s, sp, {}), float); th = J.get_value(J.find(s, sp.joint))
        g = 1e9
        for sg in (1, -1):
            c, si = math.cos(sg * th), math.sin(sg * th)
            w = F[:3, :3] @ (np.array([[c, -si, 0], [si, c, 0], [0, 0, 1]]) @ rp) + F[:3, 3]
            g = min(g, float(np.linalg.norm(w - Pn[0])))
        out.append((f, round(pay, 3), round(math.degrees(th), 2), round(g * 1000, 2)))
    sp = SP.find(s, "Drum")
    log(f"{tag}: groove {sp.groove}, status '{SP.status(s, sp, write=False)[0]}', (frame, payout m, drum °, gap rope-end→cable mm) {out}")
    return out
STEPS = []
def step(fn): STEPS.append(fn); return fn
@step
def s0():
    win, area, region = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0
@step
def s_import():
    with ov():
        log("import", bpy.ops.fresing.import_step(filepath=MODEL, quality="draft"))
    return 1.0
@step
def s_wait():
    if sc().fresing.model_count == 0:
        return "wait"
    made = mod("blender.spool").set_up_test_model(sc())
    with ov():
        bpy.ops.ed.undo_push(message="Set-up")
    log("build", op("fresing.anim_build"), sc().fresing.last_message[:100])
    state("built")
    return 1.0
@step
def s_play():
    sc().frame_set(1)
    with ov():
        bpy.ops.screen.animation_play()
    return 1.5
@step
def s_change_while_playing():
    log("playing:", bpy.context.screen.is_animation_playing, "frame", sc().frame_current)
    t = time.perf_counter()
    mod("blender.spool").find(sc(), "Drum").groove = "LEBUS"
    log(f"Grooves -> Lebus while playing: {time.perf_counter() - t:.2f} s, frame {sc().frame_current}")
    with ov():
        bpy.ops.ed.undo_push(message="Grooves")
    return 2.0
@step
def s_change_back_while_playing():
    t = time.perf_counter()
    mod("blender.spool").find(sc(), "Drum").groove = "SPIRAL"
    log(f"Grooves -> Spiral while playing: {time.perf_counter() - t:.2f} s, frame {sc().frame_current}")
    with ov():
        bpy.ops.ed.undo_push(message="Grooves back")
    return 2.0
@step
def s_stop():
    with ov():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    log("stopped at frame", sc().frame_current, "message:", sc().fresing.last_message[:120])
    state("after Grooves Lebus -> Spiral while playing")
    return 1.0
@step
def s_undo1():
    with ov():
        bpy.ops.ed.undo()
    return 1.0
@step
def s_undo1b():
    state("Ctrl+Z once (should be Lebus)")
    with ov():
        bpy.ops.ed.undo()
    return 1.0
@step
def s_undo2b():
    state("Ctrl+Z twice (should be Spiral, as built)")
    with ov():
        bpy.ops.ed.redo()
    return 1.0
@step
def s_redo():
    state("redo (Lebus)")
    log("read it again", op("fresing.spool_read"), sc().fresing.last_message[:120])
    state("after Read it again")
    with ov():
        bpy.ops.ed.undo()
    return 1.0
@step
def s_undo_read():
    state("Read it again undone")
    return 0.5
@step
def s_end():
    LOG.close(); bpy.ops.wm.quit_blender(); return None
_i = [0]; _w = [0.0]
def driver():
    if _i[0] >= len(STEPS): return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc()); r = 0.5
    if r == "wait":
        if not _w[0]: _w[0] = time.time()
        if time.time() - _w[0] > 300: _i[0] += 1
        win, area, region = ui()
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 400 + (_i[0] % 7), y=region.y + 300)
        return 1.0
    _w[0] = 0.0; _i[0] += 1; return r
bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
