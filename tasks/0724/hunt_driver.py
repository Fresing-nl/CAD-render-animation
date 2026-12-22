"""Task 0724: 0670's driver plus comparing steps, run INSIDE the real app (started by ``hunt2_run.py``). Reads
``tasks/0670/hunt_driver.py`` and adds these steps (a case may also have "setup": python run before its steps):

    ["opk", "fresing.x", {kw}]  the operator like a button (INVOKE) with settings; ["execk", ...] with EXEC
    ["py", "code"]        python with ``scene, s, mod, bpy, C`` in reach; ``note = ...`` is written to the log
    ["pyw", "code", secs] waits until the code's ``ok`` is true (at most secs)
    ["sum", "A"]          remember the project (parts, places, joints, steps, looks: the app's own ``compat.summary``)
    ["same", "A"]         what differs from A now (both ways); "SAME" or "DIFF n: ..."
    ["save", path] ["reopen", path]
    ["key", "SPACE", {ctrl, shift}] ["drag", x0, y0, x1, y1, n] ["dragstart", ...] (no release)
    "winops"              clicks in the middle of every other window; "closewins" closes them
    ["day", seed, n, save_every, path]   a mixed working day (see ``day``)
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "..", "0670", "hunt_driver.py"), encoding="utf-8").read()
_src = _src.replace('                    note = "unknown step"', '                    note = yield from extra(name, args, case, ci)')
_src = _src.rsplit("bpy.app.timers.register(start", 1)[0]
for _k in ('key("Z", ctrl=True)', 'key("Z", ctrl=True, shift=True)', 'key("ESC", everywhere=True)'):
    _src = _src.replace(_k + "\n                    yield 0.5", _k + "\n                    yield 0.25")
exec(compile(_src, "hunt_driver_0670", "exec"), globals())  # noqa: S102 - our own file

_mark0 = mark  # noqa: F821


def mark(*a):                                    # one line per step, also for a step with code of several lines
    _mark0(*(str(x).replace("\n", " ; ").replace("\t", " ") for x in a))


SUMS = {}
TARGET = {"second": False}
_main_view0 = main_view  # noqa: F821


def main_view():
    """The 3D view the keys and clicks go to: the main window's, or – after ["target", "second"] – a second window's."""
    if TARGET["second"]:
        wins = bpy.context.window_manager.windows
        for win in list(wins)[::-1][:-1]:
            for area in win.screen.areas:
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                if area.type in ("VIEW_3D", "NODE_EDITOR", "DOPESHEET_EDITOR") and region:
                    return win, area, region
    return _main_view0()


MEM = {}


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


IGNORE = ("fresing.place.", "setup_kind", "setup_step", "fr_setup_of", "fr_joint_id", "fr_app_version", "fr_saved_by", "fr_format", "import_expanded", "fr_generation", "_index", "active_",
          "fr_id", "expanded", "fr_ws_", "last_", "_tab", "fr_waterline", "fr_pixel_angle", "fresing.queue")


def summary():
    s = mod("blender.compat").summary()
    used = {m.name for m in bpy.data.materials if m.users}     # a look nothing wears goes at a save, as it should
    s["materials"] = {k: v for k, v in s.get("materials", {}).items() if k in used}
    s["counts"] = {"parts": sum(1 for o in bpy.context.scene.objects if o.get("fr_name")),
                   "joints": len(bpy.context.scene.fresing.joints)}
    return s


def differ(a, b):
    core = mod("core.compat")
    rows = ["-" + r for r in core.compare(a, b)] + ["+" + r for r in core.compare(b, a) if r.endswith(": gone")]
    rows = [r for r in rows if not any(k in r.split(":")[0] for k in IGNORE)]
    return rows


def scope(**kw):
    sc = bpy.context.scene
    d = dict(scene=sc, s=sc.fresing, mod=mod, bpy=bpy, C=bpy.context, MEM=MEM, override=override, note="", ok=True, lead_bar=lead_bar, multi_bar=multi_bar, view_spot=view_spot,
             data=lambda n: os.path.join(os.path.dirname(mod("blender.tour").__file__), "..", "data", n))
    d.update(kw)
    return d


def lead_bar(where="end"):
    ls = mod("blender.lead_strip")
    win = ls.window()
    a = ls.strip_area(win)
    reg = next(r for r in a.regions if r.type == "WINDOW")
    lay = ls.layout_of(reg, bpy.context.scene, mod("blender.lead_motions").active(bpy.context.scene))
    p = lay.placed[0]
    x = {"end": p.x1 - 3, "start": p.x0 + 3, "body": (p.x0 + p.x1) / 2}[where]
    return win, reg.x + x, reg.y + (p.y0 + p.y1) / 2


def multi_bar(what="bar"):
    MW, MS = mod("blender.multi_window"), mod("blender.multi_strip")
    win = MW.window()
    a = MW.parts(win)["strip"]
    r = next(q for q in a.regions if q.type == "WINDOW")
    with bpy.context.temp_override(window=win, screen=win.screen, area=a, region=r):
        lay = MS.current(bpy.context)[3]
    if what == "now":
        return win, r.x + lay.x_of(40), r.y + (lay.ruler[0] + lay.ruler[1]) / 2
    p = next(q for q in lay.placed if q.bar.end < 95.0 and q.x1 - q.x0 > 30)
    return win, r.x + p.x1 - 1, r.y + (p.y0 + p.y1) / 2


def view_spot(fx, fy):
    return view_xy(fx, fy)


def dirty_step():
    with override():
        bpy.ops.ed.undo_push(message="Hunt")


def view_xy(fx, fy):
    win, area, region = main_view()
    return win, int(region.x + region.width * fx), int(region.y + region.height * fy)


def drag(x0, y0, x1, y1, n, release=True):
    win, xa, ya = view_xy(x0, y0)
    _w, xb, yb = view_xy(x1, y1)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=xa, y=ya)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=xa, y=ya)
    for i in range(1, n + 1):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=xa + (xb - xa) * i // n, y=ya + (yb - ya) * i // n)
        yield 0.08
    if release:
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=xb, y=yb)
    yield 0.2


def op_kw(idname, how, kw):
    ensure_selection()
    op = op_of(idname)
    with override():
        if not op.poll():
            return "poll-false"
        try:
            return "result " + ",".join(sorted(op(how, True, **kw)))
        except Exception as exc:  # noqa: BLE001
            return f"raised {type(exc).__name__}: {str(exc).strip()[-250:]}"


def _reset(*_a):
    TARGET["second"] = False
    try:                                         # two apps of this hunt on one project: no "In use by someone else" box
        mod("blender.project_lock").other_user = lambda _path: None
    except Exception:  # noqa: BLE001 - the first load, before the app is on
        pass


bpy.app.handlers.load_pre.append(bpy.app.handlers.persistent(_reset))


def extra(name, args, case, ci):
    if name in ("opk", "execk"):
        r = op_kw(args[0], "INVOKE_DEFAULT" if name == "opk" else "EXEC_DEFAULT", args[1] if len(args) > 1 else {})
        yield 0.6
        return r
    if name == "py":
        d = scope()
        exec(args[0], d)  # noqa: S102
        yield 0.15
        return str(d["note"])
    if name == "pyw":
        t0 = time.time()
        while time.time() - t0 < args[1]:
            d = scope(ok=False)
            exec(args[0], d)  # noqa: S102
            if d["ok"]:
                return f"after {time.time() - t0:.1f} s {d['note']}"
            yield 0.4
        return "TIMEOUT"
    if name == "sum":
        SUMS[args[0]] = summary()
        yield 0.02
        return ""
    if name == "same":
        rows = differ(SUMS[args[0]], summary())
        yield 0.02
        return "SAME" if not rows else f"DIFF {len(rows)}: " + " | ".join(r[:170] for r in rows[:7])
    if name in ("undoto", "redoto"):      # Ctrl+Z (Ctrl+Shift+Z) until the project is as it was; how many it took
        best = None
        for n in range(1, 8):
            key("Z", ctrl=True, shift=name == "redoto")
            yield 1.2
            rows = differ(SUMS[args[0]], summary())
            if not rows:
                return f"SAME after {n}"
            best = rows if best is None or len(rows) < len(best) else best
        return f"DIFF {len(best)}: never the same in 7: " + " | ".join(r[:170] for r in best[:7])
    if name == "save":
        with override():
            r = str(bpy.ops.wm.save_as_mainfile(filepath=args[0], check_existing=False))
        yield 0.3
        return r
    if name == "reopen":
        with override():
            bpy.ops.wm.open_mainfile(filepath=args[0], load_ui=True)
        yield 1.5
        return ""
    if name == "key":
        key(args[0], **(args[1] if len(args) > 1 else {}))
        yield 0.4
        return ""
    if name in ("drag", "dragstart"):
        yield from drag(*args[:5], release=name == "drag")
        return ""
    if name == "winops":
        main = main_view()[0]
        for w in list(bpy.context.window_manager.windows):
            if w == main:
                continue
            for f in (0.3, 0.5, 0.7):
                x, y = w.width // 2, int(w.height * f)
                w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
                w.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
                w.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
            yield 0.4
        return f"{len(bpy.context.window_manager.windows)} windows"
    if name == "closewins":
        n = 0
        main = bpy.context.window_manager.windows[0]          # never the app's own window: that one quits the app
        for w in list(bpy.context.window_manager.windows):
            if w != main and w in list(bpy.context.window_manager.windows):
                with bpy.context.temp_override(window=w):
                    bpy.ops.wm.window_close()
                n += 1
                yield 0.4
        return f"closed {n}"
    if name == "hold":            # press at the spot the code gives (win, x, y), drag by dx, dy – no release
        d = scope()
        exec("spot = " + args[0], d)  # noqa: S102
        w, x, y = d["spot"]
        dx, dy = args[1], args[2]
        ptr = w.as_pointer()
        w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))
        yield 0.3
        if ptr not in [q.as_pointer() for q in bpy.context.window_manager.windows]:
            MEM["hold"] = (0, int(x), int(y))
            return "HOLD: the window went"
        w.event_simulate(type="LEFTMOUSE", value="PRESS", x=int(x), y=int(y))
        for i in range(1, 6):
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x + dx * i / 5), y=int(y + dy * i / 5))
            yield 0.1
        MEM["hold"] = (w.as_pointer(), int(x + dx), int(y + dy))
        return " ".join(m.bl_idname for q in bpy.context.window_manager.windows for m in q.modal_operators)
    if name == "holdkey":         # a key over the spot where the mouse is held
        p, x, y = MEM["hold"]
        w = next((q for q in bpy.context.window_manager.windows if q.as_pointer() == p), main_view()[0])
        kw = args[1] if len(args) > 1 else {}
        w.event_simulate(type=args[0], value="PRESS", x=x, y=y, **kw)
        w.event_simulate(type=args[0], value="RELEASE", x=x, y=y, **kw)
        yield 0.5
        w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 9, y=y)
        yield 0.3
        return ""
    if name == "release":
        p, x, y = MEM["hold"]
        w = next((q for q in bpy.context.window_manager.windows if q.as_pointer() == p), main_view()[0])
        try:
            w.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
        except ReferenceError:
            return "window gone"
        yield 0.5
        return ""
    if name == "target":
        TARGET["second"] = args[0] == "second"
        return f"{len(bpy.context.window_manager.windows)} windows"
    if name == "modals":
        yield 0.01
        return " ".join(sorted(m.bl_idname for w in bpy.context.window_manager.windows for m in w.modal_operators))
    if name == "day":
        import importlib.util
        spec = importlib.util.spec_from_file_location("hunt_day", os.path.join(HERE, "day.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        r = yield from m.day(globals(), ci, *args)
        return r
    return "unknown step"


bpy.app.timers.register(start, first_interval=3.0, persistent=True)
