"""What the user waits for, timed in the real app (task 0875a): panels drawn, clicks, hide / show, undo, joints, the film,
steps, windows, tabs, the ground – on any project – and which of the app's handlers ran at each change.

    BLENDER_USER_RESOURCES=<settings> xvfb-run -a -s "-screen 0 1800x1200x24" blender <project.blend> \\
        --app-template fresing_render --enable-event-simulate --python tools/measure_interface.py -- <out folder> <group,…>
    … -- <out folder> prepare <joint sheet or -> <built.blend> <outdoor.blend>     (makes the two other projects of a model)
    python3 tools/measure_interface.py --table <out folder> [<out folder of before>]           (the table, no Blender)

1054c on a disposable project, 3840 × 2160: add ``-- <folder> interface,dialogs,counts scale=1.5``.
The interface pass opens every section and its children, then uses selections and the actual properties.
Dialogs measures each window separately (``truck`` runs just that form). Counts runs the Stress probes.
Compare two folders with tools/interface_table.py. Software drawing can take many minutes per project.

Other groups: panels, view, motion, film, windows, outdoor, open (needs ``open=<project>``).
A row = the action done ``n`` times: ``s`` the action with the scene update it causes, ``draw`` the window drawn after it.
A row over ``PROFILE_MS`` is run once more under cProfile (``prof_<row>.txt``). ``handlers`` = per handler of the app: how
often it ran in one action and its time. Without a graphics card the 3D view's drawing is a processor's work: the row "a
window draw, nothing changed" says how much of every ``draw`` that is.
"""
import cProfile
import importlib
import io
import json
import math
import os
import pstats
import statistics
import sys
import time
import traceback

PROFILE_MS = 200.0
FEEL = ((50, "at once"), (200, "fine"), (1000, "noticed"), (1e12, "needs a progress line"))


def feel(ms: float) -> str:
    return next(w for lim, w in FEEL if ms < lim)


def table(folder: str, before: str = "") -> str:
    """The rows of every run in a folder, a column pair per model; with ``before`` its median beside it."""
    def read(d):
        out = {}
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    r = json.load(fh)
                for name, row in r["rows"].items():
                    out.setdefault(name, {})[r["model"]] = row
        return out
    new, old = read(folder), read(before) if before else {}
    models = sorted({m for v in new.values() for m in v})
    lines = ["| what | " + " | ".join(models) + " |", "| --- |" + " --- |" * len(models)]
    for name, by in new.items():
        cells = []
        for m in models:
            row = by.get(m)
            if row is None:
                cells.append("–")
                continue
            was = old.get(name, {}).get(m)
            cells.append((f"{was['median']:.0f} → " if was else "") + f"{row['median']:.0f} ({row['best']:.0f}–"
                         f"{row['worst']:.0f})" + (f" · draw {row['draw']:.0f}" if row.get("draw") else "")
                         + (f" · own {row['draw_own']:.0f}" if row.get("draw_own") else ""))
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if "--table" in sys.argv:
    a = sys.argv[sys.argv.index("--table") + 1:]
    print(table(*a[:2]))
    raise SystemExit(0)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

os.environ.setdefault("FRESING_NO_WELCOME", "1")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["/tmp/measure", "panels"]
OUT, GROUPS = os.path.abspath(argv[0]), argv[1].split(",")
OPTS = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
REPS = int(OPTS.get("reps", "5"))
R = {"rows": {}, "handlers": {}, "notes": []}
OWN = []                    # this thread's processor time of the draws since the last row (ms)
T0 = float(os.environ.get("FR_T0", "0") or 0)


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(name):
    return importlib.import_module(pkg() + ".blender." + name)


def scene():
    return bpy.context.scene


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    area = max((a for a in win0().screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return area, next(r for r in area.regions if r.type == "WINDOW")


def reg(kind):
    return next(r for r in view()[0].regions if r.type == kind)


def ov(**kw):
    area, region = view()
    w = win0()
    return bpy.context.temp_override(window=w, screen=w.screen, area=area, region=region, scene=w.scene, **kw)


def draw(*regions):
    """The window drawn: with ``regions`` only those (nothing else is tagged), else the main 3D view's all."""
    for r in regions or view()[0].regions:
        r.tag_redraw()
    t, c = time.perf_counter(), time.thread_time()     # (_SWAP: only the tagged regions, laid out and drawn)
    with ov():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    OWN.append((time.thread_time() - c) * 1000)
    return (time.perf_counter() - t) * 1000


def update():
    bpy.context.view_layer.update()


class Meter:
    """The app's handlers of Blender's lists, each timed: ``with Meter() as m`` … ``m.rows`` = {(list, handler): [calls, ms]}"""

    LISTS = ("depsgraph_update_pre", "depsgraph_update_post", "frame_change_pre", "frame_change_post", "undo_pre",
             "undo_post", "redo_pre", "redo_post", "load_pre", "load_post")

    def __enter__(self):
        self.rows, self.put = {}, []
        for name in self.LISTS:
            lst = getattr(bpy.app.handlers, name)
            for i, fn in enumerate(list(lst)):
                if "fresing_render" not in getattr(fn, "__module__", ""):
                    continue
                key = (name, fn.__module__.rsplit(".", 1)[-1] + "." + fn.__name__)

                def run(*a, _fn=fn, _key=key, _one=fn.__code__.co_argcount == 1 and not fn.__code__.co_flags & 4):
                    t = time.perf_counter()
                    try:
                        return _fn(*a[:1]) if _one else _fn(*a)          # (as Blender hands them over)
                    finally:
                        row = self.rows.setdefault(_key, [0, 0.0])
                        row[0] += 1
                        row[1] += (time.perf_counter() - t) * 1000
                run = bpy.app.handlers.persistent(run)
                lst[i] = run
                self.put.append((lst, run, fn))
        return self

    def __exit__(self, *_a):
        for lst, run, fn in self.put:
            for i, x in enumerate(list(lst)):
                if x is run:
                    lst[i] = fn


class PanelMeter:
    """The app's own share of a redraw: every draw, header, poll and list of its classes, the outermost call timed.
    ``with PanelMeter() as p`` … ``p.ms``; ``p.top()`` = the classes that took most."""

    WHAT = ("draw", "draw_header", "draw_header_preset", "filter_items", "draw_item")
    PUT: list = []                             # once per run and never taken off again (Blender may hold a function)

    def __enter__(self):
        self.ms, self.by, self.deep, self.calls = 0.0, {}, 0, {}
        PanelMeter.NOW = self
        if self.PUT:
            return self
        for name in dir(bpy.types):
            c = getattr(bpy.types, name)
            if "fresing_render" not in getattr(c, "__module__", "") or not issubclass(
                    c, (bpy.types.Panel, bpy.types.UIList, bpy.types.Header, bpy.types.Menu)):
                continue                       # (never an operator's poll: Blender keeps the function itself and stops)
            for w in self.WHAT:
                was = c.__dict__.get(w)
                fn = getattr(was, "__func__", was)
                if not callable(fn):
                    continue
                run = self._timed(fn, f"{name}.{w}")
                try:
                    setattr(c, w, classmethod(run) if isinstance(was, classmethod) else run)
                    self.PUT.append((c, w, was, run))
                except (AttributeError, TypeError):
                    pass
        return self

    def _timed(self, fn, key):
        def run(*a, **k):
            self = PanelMeter.NOW
            if self is None or self.deep:
                return fn(*a, **k)
            self.deep = 1
            t = time.perf_counter()
            try:
                return fn(*a, **k)
            finally:
                took = (time.perf_counter() - t) * 1000
                self.deep = 0
                self.ms += took
                self.calls[key] = self.calls.get(key, 0) + 1
                self.by[key] = self.by.get(key, 0.0) + took
        for x in ("_draw_funcs", "_fr_body", "__doc__"):
            if hasattr(fn, x):
                setattr(run, x, getattr(fn, x))
        n = fn.__code__.co_argcount                    # Blender hands over as many arguments as the function names
        args = ", ".join(f"a{i}" for i in range(n))
        same = eval(f"lambda {args}: run({args})", {"run": run})    # noqa: S307
        same.__dict__.update(run.__dict__)
        return same

    def __exit__(self, *_a):
        PanelMeter.NOW = None

    def top(self, n=6):
        return [(k, round(v, 2)) for k, v in sorted(self.by.items(), key=lambda q: -q[1])[:n]]


def panel_row(name, region):
    """The app's own share of one redraw of a region (ms), the classes that took most beside it."""
    ms, swaps = [], []
    draw(region)
    for _ in range(REPS):
        with PanelMeter() as p:
            swaps.append(draw(region))
        ms.append(p.ms)
    OWN.clear()
    d = row(name, ms, swaps, note="; ".join(f"{k} {v}" for k, v in p.top(3)))
    if d["median"] > 30:
        profile(name, lambda: draw(region))
    return d


def save():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{R['model']}-{'_'.join(GROUPS)}.json"), "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1, default=str)


def row(name, ms, draws=(), note=""):
    d = {"best": round(min(ms), 2), "median": round(statistics.median(ms), 2), "worst": round(max(ms), 2), "n": len(ms)}
    if draws:
        d["draw"] = round(statistics.median(draws), 1)
    if OWN:                      # what is left on a PC with a graphics card, about: Blender's and the app's own work
        d["draw_own"] = round(statistics.median(OWN[-(len(draws) or len(ms)):]), 1)
        OWN.clear()
    if note:
        d["note"] = note
    d["feels"] = feel(d["median"])
    R["rows"][name] = d
    print(f"[0875] {name}: {d['median']} ms ({d['best']}–{d['worst']}) draw {d.get('draw', '-')} own {d.get('draw_own', '-')} {note}", flush=True)
    save()
    return d


def profile(name, fn):
    pr = cProfile.Profile()
    t = time.perf_counter()
    pr.enable()
    try:
        fn()
    finally:
        pr.disable()
    keep(name, pr, (time.perf_counter() - t) * 1000)


def keep(name, pr, wall):
    out = io.StringIO()
    st = pstats.Stats(pr, stream=out)
    out.write(f"# {name}: {wall:.0f} ms on the clock\n")
    st.sort_stats("tottime").print_stats(22)
    st.sort_stats("cumulative").print_stats(60)
    os.makedirs(OUT, exist_ok=True)
    f = "prof_" + R["model"] + "_" + "".join(c if c.isalnum() else "_" for c in name)[:70] + ".txt"
    with open(os.path.join(OUT, f), "w", encoding="utf-8") as fh:
        fh.write(out.getvalue())


def do(name, fn, n=0, before=None, after=None, with_draw=True, note="", meter=True, prof=True):
    """``fn`` n times with the update it causes, the draw after each; the handlers of one more, a profile when slow."""
    ms, draws = [], []
    for _ in range(n or REPS):
        if before:
            before()
        t = time.perf_counter()
        fn()
        update()
        ms.append((time.perf_counter() - t) * 1000)
        if with_draw:
            draws.append(draw())
        if after:
            after()
    d = row(name, ms, draws, note)
    if meter:
        if before:
            before()
        with Meter() as m:
            fn()
            update()
        R["handlers"][name] = sorted(([k[0], k[1], v[0], round(v[1], 3)] for k, v in m.rows.items()), key=lambda r: -r[3])
        if after:
            after()
    if prof and d["median"] > PROFILE_MS:
        if before:
            before()
        profile(name, lambda: (fn(), update()))
        if after:
            after()
    save()
    return d


def op(path, **kw):
    """A button: with its undo step."""
    cat, name = path.split(".")
    with ov():
        return getattr(getattr(bpy.ops, cat), name)("EXEC_DEFAULT", True, **kw)


def ev(t, value, x, y, **kw):
    win0().event_simulate(type=t, value=value, x=int(x), y=int(y), **kw)


def waited(name, start, ready, close=None, n=3, limit=30.0):
    """A window or another thing that comes by timers: from the press until ``ready()`` and one more turn of Blender."""
    ms = []
    pr = None
    for k in range(n + 1):
        if k == n:
            if statistics.median(ms) <= PROFILE_MS:
                break
            pr = cProfile.Profile()
            pr.enable()
        t, c = time.perf_counter(), time.thread_time()
        start()
        while not ready() and time.perf_counter() - t < limit:
            yield 0.0
        yield 0.0
        took = (time.perf_counter() - t) * 1000
        if pr:
            pr.disable()
            keep(name, pr, took)
        else:
            ms.append(took)
            OWN.append((time.thread_time() - c) * 1000)
        yield 0.6
        if close:
            close()
            yield 1.0
    row(name, ms)


# -------------------------------------------------------------------------------------------------- groups

def g_interface():
    """1054c, one pass for costly software displays. Use a disposable project."""
    P = mod("panels")
    places = importlib.import_module(pkg() + ".core.places")
    sc = scene()
    ui, left = reg("UI"), reg("TOOLS")
    P.show_only()
    P.fold_sections()
    yield 0.1
    R["view"] = [view()[1].width, view()[1].height]
    R["panels"] = {}
    R["panel_calls"] = {}

    def panel(name, region):
        with PanelMeter() as p:
            swap = draw(region)
        R["panels"][name] = p.top(len(p.by))
        R["panel_calls"][name] = p.calls
        row(name, [p.ms], [swap], note=str(p.top(2)))

    for opened in (False, True):
        for key in P.LEFT:
            (P.OPEN.add if opened else P.OPEN.discard)(key)
        panel("Left " + ("open" if opened else "folded"), left)
    P.fold_sections()
    panel("Right folded", ui)
    for sec, title in places.SECTIONS.items():
        P.fold_sections()
        P.OPEN.add(sec)
        panel(title, ui)
        P.OPEN.update(k for k in P.PARENT if P.section_of(k) == sec)
        panel(title + " expanded", ui)
    P.fold_sections()
    P.show_only(["FRESING_PT_structure"])
    op("fresing.tree_open_all")
    panel("Structure list", ui)
    t = time.perf_counter()
    ev("WHEELDOWNMOUSE", "PRESS", ui.x + ui.width // 2, ui.y + ui.height // 2)
    yield 0.0
    row("Scroll", [(time.perf_counter() - t) * 1000])
    P.show_only()
    P.fold_sections()
    obs = list(mod("build").iter_parts(sc))
    if not obs:
        raise ValueError("This pass needs an imported model")
    part = max(obs, key=lambda ob: max(ob.dimensions))

    def select(group):
        for ob in group:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = part

    def action(name, fn):
        with Meter() as m:
            t = time.perf_counter()
            fn()
            update()
            work = (time.perf_counter() - t) * 1000
        R["handlers"][name] = [[*k, v[0], round(v[1], 4)] for k, v in m.rows.items()]
        with PanelMeter() as p:
            swap = draw()
        R["panels"][name] = p.top(len(p.by))
        R["panel_calls"][name] = p.calls
        row(name, [work], [swap], note=f"panel callbacks {p.ms:.2f} ms")

    with ov():
        bpy.ops.object.select_all(action="DESELECT")
    action("Select one", lambda: select([part]))
    action("Select many", lambda: select(obs[:min(100, len(obs) // 2)]))
    action("Select all parts", lambda: select(obs))
    with ov():
        bpy.ops.object.select_all(action="DESELECT")
    select([part])
    update()
    action("Hide", lambda: op("fresing.hide_selected"))
    action("Show", lambda: op("fresing.show_all"))
    action("Slider, five exposure values", lambda: [setattr(sc.view_settings, "exposure", v / 10) for v in range(1, 6)])
    action("Colour", lambda: setattr(part, "color", (.4, .2, .8, 1)))
    action("Number entered", lambda: setattr(sc.render, "resolution_x", 1920))
    W = mod("workspaces")
    action("Workspace", lambda: W.switch(sc, "Essentials"))
    W.use_all(sc)
    with ov():
        bpy.ops.wm.call_menu(name="FRESING_MT_workspaces")
    yield 0.0
    panel("Workspace menu", ui)
    ev("ESC", "PRESS", 800, 600)
    ev("ESC", "RELEASE", 800, 600)
    yield 0.1
    x, y, _ = spot()
    t = time.perf_counter()
    ev("MOUSEMOVE", "NOTHING", x, y)
    yield 0.0
    row("Hover", [(time.perf_counter() - t) * 1000])
    with ov():
        bpy.ops.ed.undo_push(message="Before hide")
    select([part])
    op("fresing.hide_selected")
    yield 0.1
    for cmd in ("undo", "redo"):
        with ov():
            action(cmd.title(), getattr(bpy.ops.ed, cmd))
        yield 0.1


def g_counts():
    """The background Stress checks, in a real window too."""
    cost = importlib.import_module(pkg() + ".pccheck.interface_cost")
    R["counts"] = {}
    cost.counts(scene(), lambda key, value, unit="": R["counts"].update({key: [value, unit]}))
    yield 0.0


def g_truck():
    yield from g_dialogs(only="Truck")


def g_dialogs(only=""):
    """Report opening and closing separately. The first turn and the ready turn include a window swap."""
    S, M, MW, F = (mod(key) for key in ("ops_settings", "ops_make", "maker_window", "form_window"))

    def press(name, **kw):
        with ov():
            result = getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT", **kw)
        if "CANCELLED" in result:
            raise RuntimeError(name + " cancelled")

    def transition(name, fn, ready):
        start = time.perf_counter()
        fn()
        work = time.perf_counter() - start
        yield 0.0
        first = time.perf_counter() - start
        while not ready():
            if time.perf_counter() - start > 180:
                raise TimeoutError(name)
            yield 0.02
        yield 0.0
        d = row(name, [(time.perf_counter() - start) * 1000], note=f"call {1000 * work:.2f} ms")
        d["first"] = round(first * 1000, 2)
        save()
        yield 0.3

    for name, run, opened, close in (
        ("Settings", lambda: press("settings"), S.settings_windows, lambda: press("settings_close")),
        ("Make", lambda: press("make_window", key="still"), lambda: M.output_windows("still"),
         lambda: press("make_close", key="still")),
        ("Workshop", lambda: press("maker", tab="WORKSHOP"), MW.window, MW.close),
        ("Maker", lambda: press("maker", tab="OUTDOOR"), MW.window, MW.close),
        ("Truck", lambda: press("veh_page", group="truck"), lambda: F.windows("fresing.veh_page"),
         lambda: press("form_close", form="fresing.veh_page")),
    ):
        if only and name != only:
            continue
        yield from transition(name + " open", run, opened)
        if name == "Maker":
            for on in (True, False):
                yield from transition("Real place " + ("open" if on else "close"),
                                      lambda: press("place_page", on=on),
                                      lambda: mod("ops_real_place").state(scene())["open"] == on)
            for tab in ("WORKSHOP", "OUTDOOR"):
                yield from transition(tab.title() + " tab", lambda: setattr(scene().fresing.maker, "tab", tab),
                                      lambda: scene().fresing.maker.tab == tab)
        yield from transition(name + " close", close, lambda: not opened())


def g_panels():
    P, places = mod("panels"), importlib.import_module(pkg() + ".core.places")
    area, _r = view()
    ui_, tools = reg("UI"), reg("TOOLS")
    draw()
    with ov():                                    # nothing tagged: what one turn of the window costs by itself here
        for _ in range(3):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    row("a window draw, nothing changed (3D view, panels)", [draw() for _ in range(REPS)])
    row("the 3D view alone drawn", [draw(reg("WINDOW")) for _ in range(REPS)])
    P.show_only()
    P.fold_sections()
    yield 0.1
    panel_row("left panel: the app's own work in a redraw", tools)
    panel_row("the view's header and the view: the app's own work", reg("WINDOW"))
    panel_row("side panel, all folded: the app's own work", ui_)

    def kids(sec):
        out = [sec]
        for n, (par, _t) in places.PLACES.items():
            if par in out:
                out.append(n)
        return out
    for sec, title in places.SECTIONS.items():
        P.fold_sections()
        P.OPEN.add(sec)
        panel_row(f"side panel: {title} open", ui_)
        for n in kids(sec):
            P.OPEN.add(n)
        panel_row(f"side panel: {title}, everything in it open", ui_)
    P.fold_sections()
    P.show_only(["FRESING_PT_structure"])
    s = scene().fresing
    draw(ui_)
    k = [0]

    panel_row("2 Structure redrawn, everything closed", ui_)

    def click_row():
        k[0] += 1
        s.tree_index = [2, 6, 9, 4][k[0] % 4] % max(1, len(s.tree))
    do("a click on a row of 2 Structure", click_row)
    words = ["b", "bo", "bol", "bolt", ""]

    def type_():
        k[0] += 1
        s.tree_search = words[k[0] % len(words)]
    do("a letter typed in 2 Structure's search", type_, n=10)
    s.tree_search = ""
    op("fresing.tree_open_all")
    panel_row("2 Structure redrawn, all rows open", ui_)
    words2 = [("bolt", 0)]
    s.tree_search = words2[0][0]
    panel_row("2 Structure redrawn while its search finds bolts", ui_)
    s.tree_search = ""
    x, y = ui_.x + ui_.width // 2, ui_.y + ui_.height // 2
    ms = []
    for i in range(8):
        t, c = time.perf_counter(), time.thread_time()
        ev("WHEELDOWNMOUSE", "PRESS", x, y)
        yield 0.0
        ms.append((time.perf_counter() - t) * 1000)
        OWN.append((time.thread_time() - c) * 1000)
    row("the side panel scrolled one wheel step, all rows open", ms[1:], note=f"{len(s.tree)} rows")
    P.show_only()
    P.fold_sections()


def aim(target, dist, direction=(1, -1, 0.7)):
    r3 = view()[1].data
    r3.view_perspective = "PERSP"
    r3.view_location, r3.view_distance = Vector(target), dist
    r3.view_rotation = Vector(direction).normalized().to_track_quat("Z", "Y")


def spot():
    """A screen point over a part, the view turned to it: a part of the crane where there is one."""
    from bpy_extras import view3d_utils as V
    from mathutils import Matrix  # noqa: F401
    sc = scene()
    parts = [o for o in sc.objects if o.get("fr_kind") == "part" and o.visible_get() and o.type == "MESH"]
    parts.sort(key=lambda o: -max(o.dimensions))
    named = [o for o in parts if "BOOM" in o.name.upper() or "JIB" in o.name.upper()]
    for ob in named[:20] + parts[:60]:
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        c = sum(bb, Vector()) / 8
        for d in ((1, -1, 0.7), (-1, -1, 0.7), (0, -1, 0.3), (0, 0, 1)):
            aim(c, max(2.5 * max((p - c).length for p in bb), 1.0), d)
            draw()
            _a, region = view()
            co = (region.width / 2, region.height / 2)
            o = V.region_2d_to_origin_3d(region, region.data, co)
            hit, _l, _n, _i, h, _m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), o,
                                                 V.region_2d_to_vector_3d(region, region.data, co))
            if hit and h is not None and h.get("fr_kind") == "part":
                return region.x + co[0], region.y + co[1], h.name
    raise RuntimeError("no part under the middle of the view")


def g_view():
    x, y, name = spot()
    R["notes"].append(f"the part under the mouse: {name}")
    yield 0.3
    for what, ops in (("mouse moves over the model (one move)", None),):
        ms = []
        for i in range(12):
            t, c = time.perf_counter(), time.thread_time()
            ev("MOUSEMOVE", "NOTHING", x + i % 5, y + i % 3)
            yield 0.0
            ms.append((time.perf_counter() - t) * 1000)
            OWN.append((time.thread_time() - c) * 1000)
        row(what, ms[2:])
    bpy.ops.object.select_all(action="DESELECT")
    yield 0.2
    ms = []
    pr = cProfile.Profile()
    for i in range(REPS + 1):
        with ov():
            bpy.ops.object.select_all(action="DESELECT")
        draw()
        yield 0.2
        if i == REPS:
            pr.enable()
        t, c = time.perf_counter(), time.thread_time()
        ev("MOUSEMOVE", "NOTHING", x, y)
        ev("LEFTMOUSE", "PRESS", x, y)
        ev("LEFTMOUSE", "RELEASE", x, y)
        yield 0.0
        while not bpy.context.selected_objects and time.perf_counter() - t < 5:
            yield 0.0
        took = (time.perf_counter() - t) * 1000
        if i == REPS:
            pr.disable()
            keep("click a part", pr, took)
        else:
            ms.append(took)
            OWN.append((time.thread_time() - c) * 1000)
        yield 0.2
    n = len(bpy.context.selected_objects)
    row("a click on a part (selected and drawn)", ms, note=f"{n} selected")
    names = [o.name for o in bpy.context.selected_objects]

    def pick():
        for o in bpy.context.view_layer.objects.selected[:]:
            o.select_set(False)
        for q in names:
            bpy.data.objects[q].select_set(True)
        if names:
            bpy.context.view_layer.objects.active = bpy.data.objects[names[0]]
        update()

    def rested():
        """The slow half of a hide, as after a second without the mouse (task 0875b; older versions have none)."""
        try:
            mod("hide_later").finish()
        except ImportError:
            pass
    pick()
    do("Hide selected", lambda: op("fresing.hide_selected"), n=3, after=lambda: (op("fresing.show_all"), pick()))
    do("Show all (after one Hide)", lambda: op("fresing.show_all"), n=3, before=lambda: (pick(), op("fresing.hide_selected")))
    do("Show all (the mouse had rested since the Hide)", lambda: op("fresing.show_all"), n=3,
       before=lambda: (pick(), op("fresing.hide_selected"), update(), rested(), update()))
    do("Show only selected", lambda: op("fresing.show_only_selected"), n=3, before=pick,
       after=lambda: op("fresing.show_only_end"))
    do("Back to everything", lambda: op("fresing.show_only_end"), n=3, before=lambda: (pick(),
                                                                                      op("fresing.show_only_selected")))
    pick()
    yield 0.1
    with ov():
        bpy.ops.ed.undo_push(message="0875")
    op("fresing.hide_selected")
    op("fresing.show_all")
    for what, fn, back in (("Undo (Ctrl+Z)", "undo", "redo"), ("Redo", "redo", "undo")):
        if fn == "redo":
            with ov():
                bpy.ops.ed.undo()
        ms, draws = [], []
        for i in range(4):
            yield 0.1
            with ov():
                if i == 3:
                    with Meter() as m:
                        bpy.ops.ed.undo() if fn == "undo" else bpy.ops.ed.redo()
                    R["handlers"][what] = sorted(([k[0], k[1], v[0], round(v[1], 3)] for k, v in m.rows.items()),
                                                 key=lambda r: -r[3])
                else:
                    t = time.perf_counter()
                    bpy.ops.ed.undo() if fn == "undo" else bpy.ops.ed.redo()
                    ms.append((time.perf_counter() - t) * 1000)
            if i < 3:
                draws.append(draw())
            with ov():
                bpy.ops.ed.redo() if back == "redo" else bpy.ops.ed.undo()
        row(what, ms, draws)
        if statistics.median(ms) > PROFILE_MS:
            with ov():
                profile(what, lambda f=fn: bpy.ops.ed.undo() if f == "undo" else bpy.ops.ed.redo())


def g_motion():
    J = mod("joints")
    s = scene().fresing
    names = [j.name for j in s.joints]
    if not names:
        R["notes"].append("motion: no joints")
        return
    name = next((n for n in names if n.endswith(": Slew")), names[0])
    mod("panels").open_to("FRESING_PT_joints")
    s.joints_index = names.index(name)
    draw()
    was = J.get_value(J.find(scene(), name))
    k = [0]

    def step():
        k[0] += 1
        J.set_value(J.find(scene(), name), was + (math.radians(k[0] % 17) if J.find(scene(), name).kind == "ROTATE"
                                                   else 0.005 * (k[0] % 17)))
    do("a joint's slider, one step", step, n=15)
    J.set_value(J.find(scene(), name), was)
    update()
    i = [0]

    def click():
        i[0] += 1
        s.joints_index = i[0] % len(names)
    do("a click on a joint's row", click)
    if s.lead_motions:
        lm = s.lead_motions[0]

        def lead():
            k[0] += 1
            lm.position = 10.0 + k[0] % 80
        do("a lead motion's slider, one step", lead, n=10)
    yield 0.1


def g_film():
    A = mod("animation")
    sc = scene()
    s = sc.fresing
    if not s.animations:
        R["notes"].append("film: no animation")
        return
    a = s.animations[s.animations_index]
    mod("panels").open_to("FRESING_PT_animation")
    draw()
    f = [1]

    def head():
        f[0] = f[0] % (sc.frame_end - 2) + 7
        sc.frame_set(int(f[0]))
    if sc.frame_end > 5:
        do("the playhead dragged, one step", head, n=15)
        seen = []
        sc.frame_set(1)
        bpy.app.handlers.frame_change_post.append(lambda *_a: seen.append(time.perf_counter()))
        with ov():
            bpy.ops.screen.animation_play()
        yield 4.0
        with ov():
            bpy.ops.screen.animation_play()
        bpy.app.handlers.frame_change_post.pop()
        gaps = [(q - p) * 1000 for p, q in zip(seen[2:], seen[3:])]
        if gaps:
            row("the film played: one frame, drawn", gaps, note=f"{len(seen)} frames in 4 s")
    do("Build", lambda: A.bake(sc, a), n=2, with_draw=False)
    do("a step added (Pause)", lambda: op("fresing.block_add", kind="PAUSE" if "PAUSE" in
                                          [k[0] for k in _kinds()] else _kinds()[0][0]),
       n=3, after=lambda: op("fresing.block_remove"))

    def shift():
        f[0] += 1
        b = a.blocks[min(1, len(a.blocks) - 1)]
        b.start = 0.4 + 0.1 * (f[0] % 3)
    do("a step's Start changed", shift, n=3)
    do("a step moved down the list", lambda: op("fresing.block_move", direction="DOWN"), n=3,
       before=lambda: setattr(a, "blocks_index", 0), after=lambda: op("fresing.block_move", direction="UP"))
    do("a step removed", lambda: op("fresing.block_remove"), n=3, before=lambda: op("fresing.block_add", kind=_kinds()[0][0]))
    A.bake(sc, a)
    do("Stop animation (the keys taken off)", lambda: A.clear_keys(sc), n=2, before=lambda: A.bake(sc, a))
    A.bake(sc, a)
    yield 0.1


def _kinds():
    return [(i.identifier,) for i in bpy.ops.fresing.block_add.get_rna_type().properties["kind"].enum_items]


def g_windows():
    S, M, MW = mod("ops_settings"), mod("ops_make"), mod("maker_window")

    def press(path, **kw):
        cat, n = path.split(".")

        def fn():
            with ov():
                getattr(getattr(bpy.ops, cat), n)("INVOKE_DEFAULT", True, **kw)
        return fn
    yield from waited("Fresing Settings opened", press("fresing.settings"), lambda: len(S.settings_windows()) > 0,
                      press("fresing.settings_close"))
    yield from waited("Make: the Still window opened", press("fresing.make_window", key="still"),
                      lambda: len(M.output_windows("still")) > 0, press("fresing.make_close", key="still"))
    mk = scene().fresing.maker
    for tab in ("WORKSHOP", "OUTDOOR"):
        mk.tab = tab
        yield from waited(f"Surroundings maker opened on {tab.title()}", press("fresing.maker"),
                          lambda: MW.window() is not None, lambda: MW.close())
    press("fresing.maker")()
    for _ in range(40):
        yield 0.1
        if MW.window() is not None:
            break
    yield 1.0
    k = [0]
    ms = []
    for i in range(6):
        t, c = time.perf_counter(), time.thread_time()
        mk.tab = ("WORKSHOP", "OUTDOOR")[i % 2]
        for r in MW.area_of(MW.window()).regions:
            r.tag_redraw()
        yield 0.0
        ms.append((time.perf_counter() - t) * 1000)
        OWN.append((time.thread_time() - c) * 1000)
        yield 0.3
    row("the maker's tab switched (drawn)", ms)
    MW.close()
    yield 1.0
    W = mod("workspaces")
    names = [n[0] if isinstance(n, tuple) else n for n in W.names()]
    here = [n for n in names if n not in ("Client view", "Full access")][:4]

    def switch():
        k[0] += 1
        W.switch(scene(), here[k[0] % len(here)])
    do("the workspace switched", switch, n=4, note=" / ".join(here))
    W.use_all(scene())
    update()
    yield 0.2


def middle():
    t = mod("maker_terrain").current(scene())
    x0, y0, x1, y1 = (t.x0, t.y0, t.x0 + t.width, t.y0 + t.depth) if hasattr(t, "x0") else (-60, -60, 60, 60)
    return t, (x0 + x1) / 2, (y0 + y1) / 2


def g_outdoor():
    MT, OT, OR = mod("maker_terrain"), mod("ops_maker_terrain"), mod("ops_maker_roads")
    sc = scene()
    t = MT.current(sc)
    if t is None:
        R["notes"].append("outdoor: no terrain")
        return
    pts = json.loads(sc["fr_0875"])
    draw()
    path = [(pts["edge"][0] + 1.5 * k, pts["edge"][1]) for k in range(20)]
    for brush in ("RAISE", "PAINT"):
        r = OT.timed_stroke(sc, path, brush=brush, radius=5.0, strength=0.4)
        row(f"terrain brush {brush.lower()}: one mouse point", [r.point], note=f"worst {r.worst:.0f}, live {r.live}")
        row(f"terrain brush {brush.lower()}: the end of the stroke", [r.write])
        if r.write > PROFILE_MS:
            profile(f"terrain brush {brush.lower()}", lambda: OT.timed_stroke(sc, path, brush=brush, radius=5.0,
                                                                              strength=0.4))
    rid = pts["road"]
    snap = OR.snapshot(sc)
    p = snap[rid]["points"][1]
    k = [0]

    def shift():
        k[0] += 1
        OR.shift(sc, rid, 1, (p[0] + 0.5 * (k[0] % 7), p[1] + 0.5 * (k[0] % 5)), snap=snap)
    do("a road's point dragged, one step", shift, n=8)
    OR.put_back(sc, snap)
    update()
    DR, V = mod("drive"), mod("drive_view")
    if DR.active(sc) is None:
        return
    from bpy_extras import view3d_utils as VU
    mod("panels").open_to("FRESING_PT_drive")
    d = DR.read(DR.active(sc)).pieces[0].points
    c = [sum(q[i] for q in d) / len(d) for i in range(2)]
    aim((c[0], c[1], float(t.height([c[0]], [c[1]])[0])), 45.0, (0.2, -0.6, 1))
    draw()
    yield 0.5
    ln = next(ln for _s, ln in V.lines(bpy.context) if ln.active)
    dot = next(q for q in ln.dots if q.id == ("point", 0, 1))
    region = view()[1]
    co = VU.location_3d_to_region_2d(region, region.data, Vector(dot.at))
    x, y = int(region.x + co.x), int(region.y + co.y)
    ev("MOUSEMOVE", "NOTHING", x, y)
    yield 0.6
    ev("MOUSEMOVE", "NOTHING", x + 1, y)
    yield 0.3
    ev("LEFTMOUSE", "PRESS", x, y)
    yield 0.2
    ms = []
    pr = cProfile.Profile()
    for i in range(12):
        if i == 11:
            pr.enable()
        t0, c = time.perf_counter(), time.thread_time()
        ev("MOUSEMOVE", "NOTHING", x + 5 * i, y + 3 * i)
        yield 0.0
        ms.append((time.perf_counter() - t0) * 1000)
        OWN.append((time.thread_time() - c) * 1000)
    pr.disable()
    held = V.STATE["hold"] is not None
    row("a drive's point dragged, one mouse move (drawn)", ms[1:-1], note="" if held else "NOT HELD")
    keep("a drive's point dragged", pr, ms[-1])
    t0 = time.perf_counter()
    ev("LEFTMOUSE", "RELEASE", x + 55, y + 33)
    yield 0.0
    yield 0.0
    row("a drive's point let go (drawn)", [(time.perf_counter() - t0) * 1000])


def g_open():
    """The project opened over an empty one, until a click selects."""
    path = OPTS["open"]
    from bpy.app.handlers import persistent
    marks = {}
    ms, first = [], []
    for rep in range(int(OPTS.get("opens", "2"))):
        bpy.ops.wm.read_homefile(app_template="fresing_render")
        yield 2.0
        t = time.perf_counter()
        pr = cProfile.Profile()
        if rep:
            pr.enable()
        with Meter() as m:
            bpy.ops.wm.open_mainfile(filepath=path)
        ms.append((time.perf_counter() - t) * 1000)
        yield 0.0
        drawn = (time.perf_counter() - t) * 1000
        # clicks at the middle of the view until one selects
        while time.perf_counter() - t < 60:
            _a, r = view()
            x, y = r.x + r.width // 2, r.y + r.height // 2
            ev("MOUSEMOVE", "NOTHING", x, y)
            ev("LEFTMOUSE", "PRESS", x, y)
            ev("LEFTMOUSE", "RELEASE", x, y)
            yield 0.0
            if bpy.context.selected_objects:
                break
        first.append((time.perf_counter() - t) * 1000)
        if rep:
            pr.disable()
            keep("a project opened until the first click", pr, first[-1])
        marks[rep] = round(drawn)
        R["handlers"]["a project opened"] = sorted(([k[0], k[1], v[0], round(v[1], 3)] for k, v in m.rows.items()),
                                                   key=lambda q: -q[3])
    # task 0875b: a quiet moment after opening, then the first click: what is made in idle time meanwhile
    quiet, longest = [], 0.0
    hover = mod("hover")
    for rep in range(int(OPTS.get("opens", "2"))):
        bpy.ops.wm.read_homefile(app_template="fresing_render")
        yield 1.0
        bpy.ops.wm.open_mainfile(filepath=path)
        if "piece_s" in hover._B:
            hover._B["piece_s"] = 0.0
        yield 0.0
        yield 3.0
        longest = max(longest, hover._B.get("piece_s", 0.0) * 1000)
        t = time.perf_counter()
        for dx in range(12):
            _a, r = view()
            x, y = r.x + r.width // 2 + dx, r.y + r.height // 2
            ev("MOUSEMOVE", "NOTHING", x, y)
            ev("LEFTMOUSE", "PRESS", x, y)
            ev("LEFTMOUSE", "RELEASE", x, y)
            yield 0.0
            if bpy.context.selected_objects:
                break
        quiet.append((time.perf_counter() - t) * 1000)
    row("the first click 3 s after a project was opened", quiet, note=f"{len(bpy.context.selected_objects)} selected; the "
        f"longest piece of the work in between {longest:.0f} ms")
    row("a project opened (file read, the app's own work)", ms)
    row("a project opened until the first click selects", first, note=f"first drawn {marks}; "
        f"{len(bpy.context.selected_objects)} selected")


def g_start():
    row("the app started until it answers", [(time.time() - T0) * 1000] if T0 else [0.0])
    yield 0.0


def g_prepare():
    sheet, built, outdoor = argv[2], argv[3], argv[4]
    sc = scene()
    s = sc.fresing
    if sheet != "-":
        with open(sheet, encoding="utf-8") as fh:
            importlib.import_module(pkg() + ".pccheck.stress").make_joints(sc, json.load(fh))
    else:
        mod("tour")._boom_joint(sc) if hasattr(mod("tour"), "_boom_joint") else None
    update()
    base = bpy.data.filepath
    bpy.ops.wm.save_mainfile()
    a = s.animations.add()
    a.name, a.fps, a.tail = "0875 film", "25", 0.0
    js = list(s.joints)
    for i in range(30):
        j = js[i % len(js)]
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", j.name, 0.4 * i, 0.4, "LINEAR", False
        if j.kind == "ROTATE":
            b.to_angle = math.radians(5 + i)
        else:
            b.to_dist = 0.1 + 0.005 * i
    s.animations_index = len(s.animations) - 1
    mod("animation").bake(sc, a)
    bpy.ops.wm.save_as_mainfile(filepath=built, copy=True)
    mod("animation").clear_keys(sc)
    MT, OR, DR = mod("maker_terrain"), mod("ops_maker_roads"), mod("drive")
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in sc.objects:
        if o.get("fr_kind") == "part":
            for c in o.bound_box:
                p = o.matrix_world @ Vector(c)
                lo = Vector(map(min, lo, p))
                hi = Vector(map(max, hi, p))
    size = max(200.0, math.ceil(max(hi.x - lo.x, hi.y - lo.y) + 80.0))
    MT.make(sc, size, size, 0.5)
    MT.take_the_floor(sc)
    update()
    cx, y = (lo.x + hi.x) / 2, lo.y - 22.0
    rid = OR.draw(sc, "street", [(cx - 35, y), (cx, y - 3), (cx + 35, y)])
    ob = mod("surroundings").add_prop(sc, "TOOL_TROLLEY")
    ob.location.x, ob.location.y = cx - 20, y + 9
    update()
    mod("ground_drag").drag_to(sc, [ob], cx - 20, y + 9, mod("ground_drag").G.FOLLOW)
    DR.add(sc, ob, [(cx - 20, y + 9), (cx - 8, y + 11), (cx + 6, y + 9), (cx + 20, y + 11)])
    sc["fr_0875"] = json.dumps({"road": rid, "edge": [cx - 14, y - 14]})
    bpy.ops.wm.save_as_mainfile(filepath=outdoor, copy=True)
    print("[0875] prepared", base, len(s.joints), "joints", size, "m", flush=True)
    yield 0.0


def main():
    win = win0()
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type="ESC", value=v, x=900, y=600)
    prefs = bpy.context.preferences
    was = prefs.system.use_region_overlap
    prefs.system.use_region_overlap = False
    R["screen"] = [win.width, win.height, prefs.system.ui_scale]
    R["version"] = importlib.import_module(pkg()).__version__
    R["model"] = OPTS.get("model", os.path.splitext(os.path.basename(bpy.data.filepath))[0] or "empty")
    R["parts"] = sum(1 for o in scene().objects if o.get("fr_kind") == "part")
    R["objects"] = len(bpy.data.objects)
    if "start" not in GROUPS:
        yield 2.0
        mod("workspaces").use_all(scene())
        update()
        yield 0.5
    if "scale" in OPTS:
        prefs.view.ui_scale = float(OPTS["scale"])
        yield 1.0
        R["screen"] = [win.width, win.height, prefs.system.ui_scale]
    for g in GROUPS:
        try:
            yield from globals()["g_" + g]()
        except Exception:  # noqa: BLE001
            R["notes"].append(f"{g} failed: {traceback.format_exc()[-900:]}")
            print("[0875] FAILED", g, traceback.format_exc(), flush=True)
    save()
    prefs.system.use_region_overlap = was
    print("[0875] DONE", flush=True)
    os._exit(0)                                   # (nothing of the project or the settings is written on the way out)


GEN = main()


def tick():
    try:
        return next(GEN)
    except StopIteration:
        return None


bpy.app.timers.register(tick, first_interval=0.0 if "start" in GROUPS else 1.0, persistent=True)
