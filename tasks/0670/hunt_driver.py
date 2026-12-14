"""Task 0670: the crash hunt's driver, run INSIDE the real app (Blender 5.2.3 with a window under xvfb, simulated
events), started by ``hunt_run.py``. Never part of the app.

Reads the cases from $HUNT_CASES (a JSON list) starting at $HUNT_START and works them one by one from a timer, so the
UI loop runs between steps (modals get their events, windows draw). Every step is written to $HUNT_STEPLOG first
(flushed and fsynced) – when Blender dies, the last line says what it was doing.

A case: {"id": "...", "project": "<.blend>", "steps": [step, ...]}. Steps (strings or lists):
    "open"                open the case's project (File > Open, UI loaded)
    ["op", "fresing.x"]   select a part if nothing is, then the operator INVOKE_DEFAULT like a button (undo True)
    ["exec", "fresing.x"] the same with EXEC_DEFAULT
    "undo" / "redo"       Ctrl+Z / Ctrl+Shift+Z as keys over the 3D view
    "esc" / "enter"       Esc / Return as keys over the 3D view, then over every other window
    ["wait", s]           let the app run s seconds
    "revert"              File > Revert (wm.revert_mainfile)
    ["openother", path]   File > Open another project
    "new"                 Fresing's New project (wm.read_homefile with the app template, as File > New)
    "push"                select a part and push an undo step (as a user's click on a part does)
    "walk"                bpy.data.user_map() – follows every ID pointer (the 0565 crash read a freed one) + redraw
    "quitdontsave"        wm.quit_blender with unsaved changes (what "Don't save" does)
    ["click", fx, fy]     a left click at a share of the 3D view (0..1)
    ["fuzz", seed, n, minutes]  random operators + undo / redo / esc from the poll-true list (seeded)
"""

import json
import os
import random
import sys
import time
import traceback

import bpy

TOUR = os.environ.get("HUNT_TOUR", os.path.expanduser("~/crash/tour"))   # "<tour>" in a case = the test tour's folder
CASES = json.loads(open(os.environ["HUNT_CASES"], encoding="utf-8").read().replace("<tour>", TOUR))
START = int(os.environ.get("HUNT_START", "0"))
STEPLOG = open(os.environ["HUNT_STEPLOG"], "a", encoding="utf-8")
DENY = set(os.environ.get("HUNT_DENY", "").split(","))


def mark(*a):
    line = "\t".join(str(x) for x in a)
    STEPLOG.write(f"{time.time():.2f}\t{line}\n")
    STEPLOG.flush()
    os.fsync(STEPLOG.fileno())
    print("[HUNT]", line, flush=True)


def main_view():
    wm = bpy.context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                if region:
                    return win, area, region
    return wm.windows[0], None, None


def key(type_, ctrl=False, shift=False, everywhere=False):
    win, area, region = main_view()
    x, y = (region.x + region.width // 2, region.y + region.height // 2) if region else (400, 400)
    wins = [win] + ([w for w in bpy.context.window_manager.windows if w != win] if everywhere else [])
    for w in wins:
        wx, wy = (x, y) if w == win else (w.width // 2, w.height // 2)
        w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=wx, y=wy)
        w.event_simulate(type=type_, value="PRESS", ctrl=ctrl, shift=shift, x=wx, y=wy)
        w.event_simulate(type=type_, value="RELEASE", ctrl=ctrl, shift=shift, x=wx, y=wy)


def click(fx, fy):
    win, area, region = main_view()
    if not region:
        return
    x, y = int(region.x + region.width * fx), int(region.y + region.height * fy)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def click_part(n):
    """A left click on the middle of the n-th visible part (by name order) as seen in the 3D view."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    win, area, region = main_view()
    if not region:
        return "no view"
    rv3d = area.spaces.active.region_3d
    parts = sorted((o for o in bpy.context.scene.objects if o.type == "MESH" and o.get("fr_name") and o.visible_get()),
                   key=lambda o: o.name)
    for k in range(len(parts)):
        ob = parts[(n + k) % len(parts)]
        c = sum((ob.matrix_world @ Vector(b) for b in ob.bound_box), Vector()) / 8
        p = view3d_utils.location_3d_to_region_2d(region, rv3d, c)
        if p is None or not (5 < p.x < region.width - 5 and 5 < p.y < region.height - 5):
            continue
        x, y = int(region.x + p.x), int(region.y + p.y)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
        return ob.get("fr_name")
    return "no part on screen"


def diag():
    """Pointers that name no datablock of the file (read as numbers only): what a crash after undo would follow."""
    valid = set()
    for attr in dir(bpy.data):
        coll = getattr(bpy.data, attr, None)
        if isinstance(coll, bpy.types.bpy_prop_collection) and attr not in ("window_managers",):
            try:
                valid.update(i.as_pointer() for i in coll)
            except Exception:  # noqa: BLE001
                pass
    bad = []

    def chk(owner, what, idb):
        if idb is not None and idb.as_pointer() not in valid:
            bad.append(f"{owner}.{what}=0x{idb.as_pointer():x}")

    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad:
            chk(ob.name, "action", ad.action)
            for d in ad.drivers:
                for v in d.driver.variables:
                    for t in v.targets:
                        chk(ob.name, "driver", t.id)
        chk(ob.name, "data", ob.data)
        chk(ob.name, "parent", ob.parent)
        for i, sl in enumerate(ob.material_slots):
            chk(ob.name, f"slot{i}", sl.material)
        for c in ob.constraints:
            chk(ob.name, f"con:{c.name}", getattr(c, "target", None))
        for m in ob.modifiers:
            chk(ob.name, f"mod:{m.name}", getattr(m, "object", None))
    for sc in bpy.data.scenes:
        chk(sc.name, "camera", sc.camera)
        if sc.animation_data:
            chk(sc.name, "action", sc.animation_data.action)
    for ca in bpy.data.cameras:
        if ca.animation_data:
            chk(ca.name, "action", ca.animation_data.action)
    return f"{len(bad)} bad: " + " ".join(bad[:12])


def override():
    win, area, region = main_view()
    kw = dict(window=win, screen=win.screen)
    if area:
        kw.update(area=area, region=region)
    return bpy.context.temp_override(**kw)


def ensure_selection():
    vl = bpy.context.view_layer
    if vl.objects.active and vl.objects.active.select_get():
        return
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.get("fr_name") and ob.visible_get():
            try:
                ob.select_set(True)
                vl.objects.active = ob
                return
            except RuntimeError:
                continue


def op_of(idname):
    cat, name = idname.split(".", 1)
    return getattr(getattr(bpy.ops, cat), name)


def run_op(idname, how):
    ensure_selection()
    op = op_of(idname)
    with override():
        if not op.poll():
            return "poll-false"
        try:
            res = op(how, True)
            return "result " + ",".join(sorted(res))
        except Exception as exc:  # noqa: BLE001
            return f"raised {type(exc).__name__}: {str(exc).strip().splitlines()[-1][:200] if str(exc).strip() else ''}"


def poll_true(ops):
    ensure_selection()
    out = []
    with override():
        for idname in ops:
            try:
                if op_of(idname).poll():
                    out.append(idname)
            except Exception:  # noqa: BLE001
                pass
    return out


def all_fresing_ops():
    return sorted("fresing." + n for n in dir(bpy.ops.fresing) if not n.startswith("_"))


def steps():
    for ci in range(START, len(CASES)):
        case = CASES[ci]
        mark("CASE", ci, case["id"])
        for si, st in enumerate(case["steps"]):
            name, args = (st, []) if isinstance(st, str) else (st[0], st[1:])
            mark("STEP", ci, si, name, *args)
            note = ""
            try:
                if name == "open":
                    with override():
                        bpy.ops.wm.open_mainfile(filepath=case["project"], load_ui=True)
                    yield 1.5
                elif name == "openother":
                    with override():
                        bpy.ops.wm.open_mainfile(filepath=args[0], load_ui=True)
                    yield 1.5
                elif name == "revert":
                    with override():
                        note = str(bpy.ops.wm.revert_mainfile())
                    yield 1.5
                elif name == "new":
                    with override():
                        note = str(bpy.ops.wm.read_homefile(app_template="fresing_render"))
                    yield 1.5
                elif name in ("op", "exec"):
                    if args[0] in DENY:
                        note = "denied"
                    else:
                        note = run_op(args[0], "INVOKE_DEFAULT" if name == "op" else "EXEC_DEFAULT")
                    yield 0.7
                elif name == "undo":
                    key("Z", ctrl=True)
                    yield 0.5
                elif name == "redo":
                    key("Z", ctrl=True, shift=True)
                    yield 0.5
                elif name == "esc":
                    key("ESC", everywhere=True)
                    yield 0.5
                elif name == "enter":
                    key("RET", everywhere=True)
                    yield 0.5
                elif name == "click":
                    click(*args)
                    yield 0.5
                elif name == "clickpart":
                    note = click_part(int(args[0]))
                    yield 0.6
                elif name == "wait":
                    yield float(args[0])
                elif name == "walk":
                    um = bpy.data.user_map()
                    note = f"{len(um)} ids"
                    with override():
                        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
                    yield 0.2
                elif name == "push":
                    ensure_selection()
                    with override():
                        note = str(bpy.ops.ed.undo_push(message="Select (hunt)"))
                    yield 0.1
                elif name == "diag":
                    note = diag()
                    yield 0.05
                elif name == "state":
                    d = bpy.data
                    note = (f"ob={len(d.objects)} me={len(d.meshes)} ma={len(d.materials)} co={len(d.collections)} "
                            f"ac={len(d.actions)} cam={len(d.cameras)} sc={len(d.scenes)} win={len(bpy.context.window_manager.windows)} "
                            f"dirty={d.is_dirty}")
                    yield 0.05
                elif name == "quitdontsave":
                    mark("QUIT", ci)
                    bpy.ops.wm.quit_blender()
                    yield 5
                elif name == "fuzz":
                    seed, n, minutes = args
                    rng = random.Random(seed)
                    ops = [o for o in poll_true(all_fresing_ops()) if o not in DENY]
                    mark("FUZZPOOL", ci, len(ops))
                    t_end = time.time() + 60 * minutes
                    k = 0
                    while k < n and time.time() < t_end:
                        r = rng.random()
                        if r < 0.45:
                            pool = poll_true(ops) or ops
                            o = rng.choice(pool)
                            mark("FUZZ", ci, k, "op", o)
                            res = run_op(o, "INVOKE_DEFAULT" if rng.random() < 0.7 else "EXEC_DEFAULT")
                            mark("FUZZRES", ci, k, res)
                            yield 0.4
                        elif r < 0.70:
                            mark("FUZZ", ci, k, "undo")
                            key("Z", ctrl=True)
                            yield 0.3
                        elif r < 0.82:
                            mark("FUZZ", ci, k, "redo")
                            key("Z", ctrl=True, shift=True)
                            yield 0.3
                        elif r < 0.92:
                            mark("FUZZ", ci, k, "esc")
                            key("ESC", everywhere=True)
                            yield 0.3
                        elif r < 0.96:
                            fx, fy = rng.uniform(0.2, 0.8), rng.uniform(0.2, 0.8)
                            mark("FUZZ", ci, k, "click", f"{fx:.3f}", f"{fy:.3f}")
                            click(fx, fy)
                            yield 0.3
                        else:
                            mark("FUZZ", ci, k, "walk")
                            bpy.data.user_map()
                            yield 0.1
                        k += 1
                    note = f"{k} fuzz steps"
                else:
                    note = "unknown step"
            except Exception as exc:  # noqa: BLE001
                note = f"STEPERROR {type(exc).__name__}: {exc}"
                print(traceback.format_exc(), flush=True)
            mark("DONE", ci, si, name, note)
        mark("ENDCASE", ci)
    mark("ALLDONE")
    bpy.ops.wm.quit_blender()
    yield None


GEN = None


def tick():
    try:
        d = next(GEN)
    except StopIteration:
        return None
    except Exception:  # noqa: BLE001
        print(traceback.format_exc(), flush=True)
        mark("DRIVERERROR")
        os._exit(3)
    return d


def start():
    global GEN
    GEN = steps()
    bpy.app.timers.register(tick, first_interval=0.1, persistent=True)
    return None


bpy.app.timers.register(start, first_interval=3.0, persistent=True)
