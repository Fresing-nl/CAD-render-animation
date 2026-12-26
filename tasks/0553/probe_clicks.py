"""Study 0553, point 2: what one click in the 3D view picks today – in the real app, with simulated clicks.

Run (web machine, the app installed in a settings folder by tools/web_install_app.py):

    PROBE_MODEL=<model.step> PROBE_OUT=<folder> [PROBE_QUALITY=draft] [PROBE_TARGETS=3] \
    BLENDER_USER_RESOURCES=~/fr_user FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \
        --enable-event-simulate --python tasks/0553/probe_clicks.py

What it does: imports the model, frames it, looks for pixels whose front-most part lies deep in the tree (level 3+)
with other parts behind it (one ray, stepped through), then for each such pixel and each "Click selects" mode
(Subassembly / Part) clicks 3 times at exactly the same pixel, then once 2 px beside it. After each click it
writes one row: what is active, how many objects are selected, which level the selection is, the front-most part
under the pixel, and whether the active part is that front-most part or one BEHIND it (the ray's order).
Also times the app's own selection handler (``handlers._on_active_changed``) per click.
Rows: <out>/clicks.json, a 2560 x 1440 screenshot after each click (<out>/shots/), and the log.
Nothing of the app is changed: the timing wraps the handler in memory only.
"""

import json
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

MODEL = os.environ["PROBE_MODEL"]
OUT = os.environ.get("PROBE_OUT", os.path.expanduser("~/probe0553"))
QUALITY = os.environ.get("PROBE_QUALITY", "normal")
N_TARGETS = int(os.environ.get("PROBE_TARGETS", "3"))
MIN_LEVEL = int(os.environ.get("PROBE_MINLEVEL", "3"))
SHOTS = os.environ.get("PROBE_SHOTS", "1") == "1"
SPLIT = float(os.environ.get("PROBE_SPLIT", "0"))   # > 0: release this many seconds after the press (a hand)
os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)
LOG = open(os.path.join(OUT, "probe.log"), "w")
ROWS = []
TIMES = []
TRACE = []
AFTER = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[PROBE]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    if SHOTS:
        try:
            with override():
                bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        except Exception as e:                 # noqa: BLE001
            log("redraw failed", e)
        subprocess.run(["import", "-window", "root", os.path.join(OUT, "shots", name + ".png")], check=False)


def ev(t, v, x, y, **kw):
    bpy.context.window_manager.windows[0].event_simulate(type=t, value=v, x=x, y=y, **kw)


def click(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


# ---- the CAD chain -------------------------------------------------------------------------------------------------

def chain(ob):
    """part, parent, … root (CAD parents, joints skipped)."""
    build = mod("blender.build")
    out = []
    while ob is not None:
        out.append(ob)
        ob = build.logical_parent(ob)
    return out


def level(ob):
    return len(chain(ob)) - 1          # root = 0


def ray_hits(x, y, n=8):
    """Objects along the ray through window pixel (x, y), front first (one ray, stepped past each hit)."""
    win, area, region = ui()
    co = (x - region.x, y - region.y)
    rv3d = region.data
    org = view3d_utils.region_2d_to_origin_3d(region, rv3d, co)
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, co)
    dg = bpy.context.evaluated_depsgraph_get()
    hits, seen = [], set()
    o = org
    for _ in range(64):
        ok, loc, _nrm, _i, ob, _m = bpy.context.scene.ray_cast(dg, o, d)
        if not ok:
            break
        ob = ob.original if ob is not None else None
        if ob is not None and ob.name not in seen:
            seen.add(ob.name)
            hits.append((ob, (loc - org).length))
            if len(hits) >= n:
                break
        o = loc + d * 1e-4
    return hits


def _thin(tr):
    out = []
    for t in tr:
        if not out or out[-1][1:] != t[1:]:
            out.append(t)
    return out


DG = []


@bpy.app.handlers.persistent
def _dg_probe(scene, depsgraph=None):
    DG.append((len(bpy.context.selected_objects), len(TIMES), sum(1 for o in scene.objects if o.select_get())))
    del DG[:-8]


bpy.app.handlers.depsgraph_update_post.append(_dg_probe)


# ---- steps ---------------------------------------------------------------------------------------------------------

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


STATE = {}


@step
def s_splash():
    win = bpy.context.window_manager.windows[0]
    ev("MOUSEMOVE", "NOTHING", win.width // 2, win.height // 2)
    ev("ESC", "PRESS", win.width // 2, win.height // 2)
    ev("ESC", "RELEASE", win.width // 2, win.height // 2)
    return 1.0


@step
def s_import():
    STATE["t0"] = time.time()
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality=QUALITY)
    return 1.0


@step
def s_wait():
    s = bpy.context.scene.fresing
    if s.model_count == 0 or getattr(s, "import_running", False):
        return "wait"
    STATE["import_s"] = time.time() - STATE["t0"]
    n = sum(1 for o in bpy.context.scene.objects if o.get("fr_kind") == "part")
    log(f"imported in {STATE['import_s']:.0f} s, {n} parts, {len(bpy.context.scene.objects)} objects")
    STATE["parts"] = n
    hist = {}
    for o in bpy.context.scene.objects:
        if o.get("fr_kind") == "part":
            lv = level(o)
            hist[lv] = hist.get(lv, 0) + 1
    STATE["levels"] = dict(sorted(hist.items()))
    log("parts per level", STATE["levels"])
    return 2.0


@step
def s_view():
    prefs = bpy.context.preferences
    prefs.system.use_region_overlap = False
    if os.environ.get("PROBE_GREY") == "1":      # pictures only: one grey for every part, so the orange shows
        for a in bpy.context.window_manager.windows[0].screen.areas:
            if a.type == "VIEW_3D":
                sh = a.spaces[0].shading
                sh.color_type = "SINGLE"
                sh.single_color = (0.75, 0.75, 0.75)
    with override():
        for o in bpy.context.selected_objects:
            o.select_set(False)
        bpy.ops.view3d.view_axis(type="FRONT")
        bpy.ops.view3d.view_orbit(angle=0.6, type="ORBITRIGHT")
        bpy.ops.view3d.view_orbit(angle=0.35, type="ORBITUP")
        parts = [o for o in bpy.context.scene.objects if o.get("fr_kind") == "part" and o.visible_get()]
        for o in parts:
            o.select_set(True)
        bpy.ops.view3d.view_selected()
        for o in parts:
            o.select_set(False)
    # wrap the app's selection handler to time it (memory only)
    h = mod("blender.handlers")
    orig = h._on_active_changed

    def timed():
        t = time.perf_counter()
        try:
            return orig()
        finally:
            TIMES.append((time.perf_counter() - t) * 1000.0)
            AFTER.append(len(bpy.context.selected_objects))
    h._on_active_changed = timed
    STATE["orig"] = orig
    return 2.0


@step
def s_find_targets():
    win, area, region = ui()
    cands = []
    stats = {"hit": 0, "two": 0}
    for gy in range(6, 30):
        for gx in range(6, 50):
            x = region.x + int(region.width * gx / 56)
            y = region.y + int(region.height * gy / 36)
            hits = ray_hits(x, y, n=4)
            if not hits:
                continue
            stats["hit"] += 1
            if stats["hit"] % 40 == 1:
                log("sample", x, y, [(h[0].name, h[0].get("fr_kind"), round(h[1], 3)) for h in hits])
            parts = [h for h in hits if h[0].get("fr_kind") == "part"]
            if len(parts) < 2 or hits[0][0] != parts[0][0]:
                continue
            stats["two"] += 1
            front = parts[0][0]
            lv = level(front)
            if lv < MIN_LEVEL:
                continue
            # the part behind belongs to another sub-assembly below the top (a real "wrong part" if picked)
            cands.append((lv, -len(parts), x, y, front.name, parts[1][0].name))
    cands.sort(reverse=True)
    picked, used = [], set()
    for c in cands:
        if c[4] in used:
            continue
        used.add(c[4])
        picked.append(c)
        if len(picked) >= N_TARGETS:
            break
    STATE["targets"] = [{"x": c[2], "y": c[3], "front": c[4], "behind": c[5], "level": c[0]} for c in picked]
    log("region", region.x, region.y, region.width, region.height, "stats", stats)
    log("candidates", len(cands), "targets", STATE["targets"])
    # plan the clicks
    plan = []
    for ti, t in enumerate(STATE["targets"]):
        for mode in ("SUBASSEMBLY", "PART"):
            plan.append(("reset", ti, mode, None))
            for k in range(3):
                plan.append(("click", ti, mode, (t["x"], t["y"], f"same {k + 1}")))
            plan.append(("click", ti, mode, (t["x"] + 2, t["y"] + 1, "moved 2 px")))
            plan.append(("click", ti, mode, (t["x"] + 2, t["y"] + 1, "moved, same again")))
    STATE["plan"] = plan
    STATE["pi"] = 0
    return 0.5


def describe(x, y, label, ti, mode):
    # the scene update after Blender's select (on a PC it comes with the next redraw; under xvfb it waits): the app's
    # click handler runs in it, so the selection is read after it, as a user sees it
    bpy.context.evaluated_depsgraph_get()
    bpy.context.view_layer.update()
    vl = bpy.context.view_layer
    act = vl.objects.active
    sel = [o for o in bpy.context.selected_objects]
    STATE["sel_loop"] = sum(1 for o in bpy.context.scene.objects if o.select_get())
    DG.append(("describe", len(sel), STATE["sel_loop"]))
    hits = [h[0] for h in ray_hits(x, y, n=8)]
    front = hits[0] if hits else None
    tree = mod("blender.logic").cached_tree(bpy.context.scene)
    # which node of the chain the selection equals (top sub-assembly, part, …)
    sel_set = {o.name for o in sel}
    lev = None
    if act is not None:
        for node in chain(act):
            objs = [node] + tree.descendants(node)
            members = {o.name for o in objs}
            vis = [o for o in objs if o.visible_get()]
            if len(sel_set) > len(members):
                continue
            if sel_set and sel_set <= members and len(sel_set) >= len(vis) * 0.95:
                lev = level(node)
                break
    behind_rank = None
    if act is not None:
        names = [h.name for h in hits]
        behind_rank = names.index(act.name) if act.name in names else -1
    row = {
        "target": ti, "mode": mode, "click": label, "x": x, "y": y,
        "active": act.get("fr_name", act.name) if act else None,
        "active_obj": act.name if act else None,
        "active_level": level(act) if act else None,
        "selected": len(sel),
        "selection_is_level": lev,
        "front": front.get("fr_name", front.name) if front else None,
        "active_is_front": act is not None and front is not None and act == front,
        "active_rank_on_ray": behind_rank,       # 0 = front-most, 1 = the first behind, -1 = not on the ray (beside)
        "handler_ms": round(TIMES[-1], 2) if TIMES else None,
        "handler_calls": len(TIMES),
        "selected_after_handler": list(AFTER),
        "after_press": STATE.pop("after_press", None),
        "trace": _thin(TRACE),
        "dg_trace": list(DG),
        "sel_loop": STATE.get("sel_loop"),
        "operators": [(o.bl_idname, {k: getattr(o.properties, k) for k in ("deselect_all", "select_passthrough", "toggle")
                                     if hasattr(o.properties, k)})
                      for o in list(bpy.context.window_manager.operators)[-3:]],
        "tool": bpy.context.workspace.tools.from_space_view3d_mode("OBJECT").idname,
        "rule_gives": (lambda sb: sb.get("fr_name", sb.name) if sb is not None else None)(
            mod("blender.logic").subassembly_for_pick(act, tree)) if act is not None and act.get("fr_kind") == "part" else None,
        "rule_size": (lambda sb: 1 + len(tree.descendants(sb)) if sb is not None else 0)(
            mod("blender.logic").subassembly_for_pick(act, tree)) if act is not None and act.get("fr_kind") == "part" else 0,
        "last_key": str(mod("blender.handlers")._LAST["key"]),
        "chain": [o.get("fr_name", o.name) for o in chain(front)] if front else [],
    }
    ROWS.append(row)
    log(json.dumps(row))
    return row


@step
def s_run():
    plan = STATE["plan"]
    if STATE.get("release"):
        x, y = STATE.pop("release")
        STATE["after_press"] = (len(bpy.context.selected_objects), list(AFTER))
        ev("LEFTMOUSE", "RELEASE", x, y)
        TRACE.clear()
        t0 = time.perf_counter()

        def sample():
            TRACE.append((round((time.perf_counter() - t0) * 1000), len(bpy.context.selected_objects), len(TIMES)))
            return 0.01 if time.perf_counter() - t0 < 0.7 else None
        bpy.app.timers.register(sample, first_interval=0.0)
        return 0.8
    if STATE.get("pending"):
        kind, ti, mode, arg = STATE.pop("pending")
        x, y, label = arg
        r = describe(x, y, label, ti, mode)
        shot(f"t{ti}_{mode.lower()}_{label.replace(' ', '_').replace(',', '')}")
        _ = r
    if STATE["pi"] >= len(plan):
        return None
    kind, ti, mode, arg = plan[STATE["pi"]]
    STATE["pi"] += 1
    if kind == "reset":
        bpy.context.scene.fresing.pick_mode = mode
        with override():
            for o in bpy.context.selected_objects:
                o.select_set(False)
            bpy.context.view_layer.objects.active = None
        win, area, region = ui()
        ev("MOUSEMOVE", "NOTHING", region.x + 20, region.y + 20)    # a fresh mouse position: no cycling left over
        TIMES.clear()
        return 0.6
    x, y, label = arg
    TIMES.clear()
    AFTER.clear()
    DG.clear()
    STATE["ops_before"] = len(bpy.context.window_manager.operators)
    if SPLIT > 0:
        ev("MOUSEMOVE", "NOTHING", x, y)
        ev("LEFTMOUSE", "PRESS", x, y)
        STATE["release"] = (x, y)
        STATE["pending"] = (kind, ti, mode, arg)
        return SPLIT
    click(x, y)
    STATE["pending"] = (kind, ti, mode, arg)
    return 0.8


def s_run_loop():
    return s_run()


@step
def s_runner():
    r = s_run()
    if r is None:
        return 0.2
    STATE["_repeat"] = True
    return r


@step
def s_finish():
    json.dump({"model": os.path.basename(MODEL), "parts": STATE.get("parts"), "levels": STATE.get("levels"), "import_s": STATE.get("import_s"),
               "targets": STATE.get("targets"), "rows": ROWS}, open(os.path.join(OUT, "clicks.json"), "w"), indent=1)
    log("done", len(ROWS), "rows")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        r = 0.5
        STATE.pop("_repeat", None)
    if r == "wait":
        return 1.0
    if STATE.pop("_repeat", False):
        return r                       # s_runner again
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
