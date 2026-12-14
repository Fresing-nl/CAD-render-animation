"""Task 0669 (0552's driver, unchanged but for names): every everyday action on a big project, timed in the real app (window on a virtual screen).

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 1800x1200x24" blender <project.blend> \
        --app-template fresing_render --enable-event-simulate --python tasks/0669/everyday.py -- \
        <out dir> <joint sheet.json> [only=name,name] [skip=name,name] [reps=3] [src=<project to add from>]

The project comes from ``prep.py`` (imported at Normal, saved, no joint). The maker's joints are made from its joint
sheet first (``pccheck.stress.make_joints``: the buttons' own ``joints.create``). Then each action runs ``reps`` times
(default 3); each run is timed with the wall clock ("action s") and the window is then drawn once
(``wm.redraw_timer`` DRAW_WIN_SWAP: every region, the 3D view with the app's overlays) and that draw is timed too
("draw s"). Memory: the peak of Blender + its helpers while the action ran (the Stress run's ``MemoryWatch``).
An action over its limit gets one more run under cProfile: ``<out>/prof_<action>.txt``.

Actions are generators: ``yield <seconds>`` hands the window back to Blender (simulated clicks, a window opening) and
comes back in a later timer step. Results: ``<out>/everyday_<parts>.json`` + ``everyday.log``.
Based on 0468's ``joint_click.py`` / ``everyday.py``.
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

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "/tmp/everyday0669")
SHEET = argv[1] if len(argv) > 1 else ""
OPTS = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
ONLY = set(filter(None, OPTS.get("only", "").split(",")))
SKIP = set(filter(None, OPTS.get("skip", "").split(",")))
REPS = int(OPTS.get("reps", "3"))
os.makedirs(OUT, exist_ok=True)
LOGF = open(os.path.join(OUT, "everyday.log"), "a")
R: dict = {"actions": {}, "notes": [], "opts": OPTS}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0669]", msg, flush=True)
    LOGF.write(time.strftime("%H:%M:%S ") + msg + "\n")
    LOGF.flush()


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override(**kw):
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene, **kw)


def draw():
    t0 = time.perf_counter()
    with override():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    return time.perf_counter() - t0


def update():
    bpy.context.view_layer.update()


def scene():
    return bpy.context.scene


def to_window(world_pt):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world_pt))
    if co is None:
        return None
    return int(region.x + co.x), int(region.y + co.y)


def ray_at(x, y):
    win, area, region = ui()
    co = (x - region.x, y - region.y)
    return (view3d_utils.region_2d_to_origin_3d(region, region.data, co),
            view3d_utils.region_2d_to_vector_3d(region, region.data, co))


def click(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def aim_at(target, direction, dist):
    win, area, region = ui()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector(target)
    rv3d.view_distance = dist
    rv3d.view_rotation = Vector(direction).normalized().to_track_quat("Z", "Y")
    region.tag_redraw()


# ---------------------------------------------------------------------------------------------------------------------
# recording
# ---------------------------------------------------------------------------------------------------------------------

class Run:
    """One timed run of an action: ``with Run(name) as r: …`` (the draw after it is timed by ``finish``)."""


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def record(name, runs, note="", limit=None):
    """runs: list of dicts with 's' (action), optional 'draw s', 'peak MB', 'extra'."""
    row = {"runs": runs, "median s": med([r.get("s") for r in runs]),
           "median draw s": med([r.get("draw s") for r in runs]),
           "peak MB": max((r.get("peak MB", 0) for r in runs), default=0), "note": note, "limit s": limit}
    R["actions"][name] = row
    log("ACTION", name, "median", row["median s"], "draw", row["median draw s"], "peak", row["peak MB"], note)
    save()
    return row


def save():
    with open(os.path.join(OUT, f"everyday_{R.get('parts', 'x')}.json"), "w") as fh:
        json.dump(R, fh, indent=1, default=str)


def mem():
    return mod("pccheck.stress").MemoryWatch()


def timed(fn, with_draw=True):
    """Runs fn() once: action seconds, the draw after it, the peak memory. fn's return value is kept as 'extra'."""
    with mem() as w:
        t0 = time.perf_counter()
        extra = fn()
        t = time.perf_counter() - t0
    run = {"s": round(t, 4), "peak MB": round(w.peak_total)}
    if with_draw:
        run["draw s"] = round(draw(), 4)
    if extra is not None:
        run["extra"] = extra
    return run


def profile(name, fn, top=45):
    """One more run of fn under cProfile: the text by cumulative and by own time."""
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    pr.enable()
    try:
        fn()
    finally:
        pr.disable()
    wall = time.perf_counter() - t0
    out = io.StringIO()
    st = pstats.Stats(pr, stream=out)
    out.write(f"# 0669 profile of '{name}': wall {wall:.3f} s, Python (profiled) {st.total_tt:.3f} s, "
              f"rest = Blender's own (C) work\n\n")
    st.sort_stats("cumulative").print_stats(top)
    out.write("\n\n==== by own time ====\n")
    st.sort_stats("tottime").print_stats(30)
    path = os.path.join(OUT, "prof_" + "".join(c if c.isalnum() else "_" for c in name)[:60] + ".txt")
    with open(path, "w") as fh:
        fh.write(out.getvalue())
    R.setdefault("profiles", {})[name] = {"file": os.path.basename(path), "wall s": round(wall, 3),
                                          "python s": round(st.total_tt, 3)}
    log("PROFILE", name, round(wall, 3), "python", round(st.total_tt, 3))


def simple(name, fn, limit=None, reps=None, with_draw=True, before=None, after=None, note=""):
    """reps runs of fn (before / after around each, untimed); a profile run when the median is over the limit."""
    runs = []
    for _k in range(reps or REPS):
        if before:
            before()
        runs.append(timed(fn, with_draw))
        if after:
            after()
    row = record(name, runs, note, limit)
    if limit is not None and (row["median s"] or 0) > limit:
        if before:
            before()
        profile(name, fn)
        if after:
            after()
    return row


ACTIONS = []


def action(fn):
    ACTIONS.append(fn)
    return fn


# ---------------------------------------------------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------------------------------------------------

S: dict = {}


def st():
    return mod("pccheck.stress")


def joint(ending):
    return st()._joint(scene(), ending)


@action
def a_joints_from_sheet():
    """The maker's joints from the joint sheet (once: the rest needs them)."""
    with open(SHEET, encoding="utf-8") as fh:
        sheet = json.load(fh)
    run = timed(lambda: st().make_joints(scene(), sheet) or update())
    record("make the sheet's joints (once)", [run], f"{len(scene().fresing.joints)} joints")
    with override():
        bpy.ops.ed.undo_push(message="The sheet's joints")      # as the button's own undo step
    yield 0.2


@action
def a_drag():
    """Drag one joint (the crane's slew): value + scene update per step, as the slider (stress.drag); then drawn."""
    joints = mod("blender.joints")
    mod("blender.animation").clear_keys(scene())
    j = joint(": Slew")
    name = j.name
    runs = []
    for rep in range(REPS):
        steps = []
        for k in range(20):
            t0 = time.perf_counter()
            joints.set_value(joints.find(scene(), name), math.radians(3 * (k + 1) + rep))
            update()
            steps.append(time.perf_counter() - t0)
        runs.append({"s": round(statistics.median(steps), 4), "extra": {"slowest": round(max(steps), 4)}})
    record("drag a joint: one step (value + scene update)", runs, "median of 20 steps per run")
    runs = []
    for rep in range(REPS):
        steps = []
        for k in range(5):
            t0 = time.perf_counter()
            joints.set_value(joints.find(scene(), name), math.radians(2 * (k + 1) + rep))
            update()
            d = draw()
            steps.append((time.perf_counter() - t0, d))
        runs.append({"s": round(statistics.median(a for a, _ in steps), 4),
                     "draw s": round(statistics.median(d for _, d in steps), 4)})
    record("drag a joint: one step drawn (the view redraws each step)", runs, "s = value + update + draw")
    joints.set_value(joints.find(scene(), name), 0.0)
    update()
    yield 0.2


@action
def a_undo_after_drag():
    """A drag as the slider ends it (an undo step), then Undo – as Ctrl+Z."""
    joints = mod("blender.joints")
    name = joint(": Slew").name
    runs = []
    for rep in range(REPS):
        joints.set_value(joints.find(scene(), name), math.radians(10 + rep))
        update()
        t0 = time.perf_counter()
        with override():
            bpy.ops.ed.undo_push(message="Drag")
        push = time.perf_counter() - t0
        yield 0.3
        with override():
            r = timed(lambda: bpy.ops.ed.undo())
        r["extra"] = {"undo push s": round(push, 4)}
        runs.append(r)
        yield 0.3
    record("Undo after a drag", runs, "s = ed.undo; the push in extra")
    joints.set_value(joints.find(scene(), name), 0.0)
    update()
    yield 0.2


def _parts_of(j):
    tm = mod("blender.tree_maps").Maps()
    return [m.obj for m in j.members if m.obj]


@action
def a_joint_create():
    """A new turning joint and a new sliding joint on the crane's boom (its chain: the slew under it), then removed –
    what Add rotate / Add slide joint's last click runs (``joints.create``), as stress.joint_chain."""
    joints = mod("blender.joints")
    boom = joint(": Boom luff")
    objs = _parts_of(boom)
    sc = scene()
    origin = boom.motion.matrix_world.translation.copy() if boom.motion else Vector()
    direction = (boom.motion.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized() if boom.motion else Vector((1, 0, 0))
    for kind in ("ROTATE", "SLIDE"):
        joints.CHAIN_STATS.clear()

        def make(kind=kind):
            joints.create(sc, kind, objs, origin, direction, name="0669 " + kind)
            update()

        def remove(kind=kind):
            j = joints.find(scene(), "0669 " + kind)
            if j is not None:
                joints.remove(scene(), j)
            update()
        row = simple(f"a new {kind.lower()} joint on the crane boom (create)", make, limit=0.3, after=remove)
        row["chain"] = [dict(x) for x in joints.CHAIN_STATS][:3]
        yield 0.2
    # the same joint's edits
    j = joints.create(sc, "ROTATE", objs, origin, direction, name="0669 edits")
    update()
    simple("joint edit: move its axis", lambda: (joints.set_axis(scene(), joints.find(scene(), "0669 edits"), origin,
                                                                  -direction), update()), limit=0.3)
    simple("joint edit: turn <-> slide", lambda: (joints.set_kind(scene(), joints.find(scene(), "0669 edits"),
                                                                   "SLIDE"), joints.set_kind(scene(), joints.find(
                                                                       scene(), "0669 edits"), "ROTATE"), update()),
           limit=0.3)
    joints.remove(scene(), joints.find(scene(), "0669 edits"))
    update()
    yield 0.2


def _anim(name, blocks):
    a = scene().fresing.animations.get(name) or scene().fresing.animations.add()
    a.name, a.fps, a.tail, a.quality, a.video = name, "25", 0.0, "preview", "MP4"
    while len(a.blocks):
        a.blocks.remove(0)
    for jn, start, dur, extra in blocks:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", jn, start, dur, "LINEAR", False
        for k, v in extra.items():
            setattr(b, k, v)
    return a


def _thirty():
    js = [j for j in scene().fresing.joints if not j.name.startswith("0669")]
    blocks = []
    for i in range(30):
        j = js[i % len(js)]
        val = {"to_angle": math.radians(15 + i)} if j.kind == "ROTATE" else {"to_dist": 0.2 + 0.01 * i}
        blocks.append((j.name, 0.4 * i, 0.4, val))
    return blocks


def _set_active(a):
    s = scene().fresing
    for i, x in enumerate(s.animations):
        if x.name == a.name:
            s.animations_index = i


@action
def a_build():
    """Build of a one-step animation and of a 30-step one (``animation.bake``, what Build & play runs), Stop, then
    playing: ms a frame (frame_set) and ms a frame drawn."""
    animation = mod("blender.animation")
    slew = joint(": Slew").name
    one = _anim("0669 one step", [(slew, 0.0, 3.0, {"to_angle": math.radians(90)})])
    simple("Build: one joint step (3 s)", lambda: animation.bake(scene(), scene().fresing.animations["0669 one step"]),
           limit=1.0, after=lambda: animation.clear_keys(scene()))
    yield 0.2
    _anim("0669 thirty", _thirty())
    row = simple("Build: 30 joint steps (12 s)",
                 lambda: animation.bake(scene(), scene().fresing.animations["0669 thirty"])["frames"], limit=1.0,
                 after=lambda: animation.clear_keys(scene()))
    animation.bake(scene(), scene().fresing.animations["0669 thirty"])
    simple("Stop animation (clear the keys)", lambda: animation.clear_keys(scene()), limit=0.5,
           after=lambda: animation.bake(scene(), scene().fresing.animations["0669 thirty"]))
    yield 0.2
    sc = scene()
    runs = []
    for rep in range(REPS):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 52):
            sc.frame_set(f)
        runs.append({"s": round((time.perf_counter() - t0) / 50, 5)})
    record("playing: one frame (frame_set, no draw)", runs, "50 frames per run")
    runs = []
    for rep in range(REPS):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 22):
            sc.frame_set(f)
            draw()
        runs.append({"s": round((time.perf_counter() - t0) / 20, 5)})
    record("playing: one frame drawn", runs, "20 frames per run, frame_set + window draw")
    sc.frame_set(1)
    animation.clear_keys(sc)
    update()
    yield 0.2


@action
def a_structure_click():
    """A click on a row of 2 Structure (the row index – a get/set since 0498) and the draw after it."""
    s = scene().fresing
    n = len(s.tree)
    rows = [min(3, n - 1), min(7, n - 1), min(11, n - 1), min(5, n - 1)]
    k = [0]

    def pick():
        k[0] += 1
        s.tree_index = rows[k[0] % len(rows)]
        return f"{n} rows"
    simple("click a row in 2 Structure", pick, limit=0.1)
    yield 0.2


def _find_view_on(ob, hover):
    """A screen point where the ray hits ``ob`` (tries a few directions); None when nothing found."""
    sc = scene()
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    c = sum(bb, Vector()) / 8
    size = max((p - c).length for p in bb)
    for d in [(1, -1, 0.7), (-1, -1, 0.7), (1, 1, 0.7), (-1, 1, 0.7), (0, -1, 0.3), (0, 0, 1)]:
        aim_at(c, d, max(3 * size, 4.0))
        draw()
        xy = to_window(c)
        if xy is None:
            continue
        o, dd = ray_at(*xy)
        h = hover.look(sc, bpy.context.evaluated_depsgraph_get(), o, dd)
        if h.part == ob.name:
            return xy, h
    return None, None


@action
def a_click_view():
    """A click on a part in the 3D view (selects its sub-assembly: the selection handler) – real simulated click,
    timed until the next timer step (the window is back)."""
    hover = mod("blender.hover")
    slew = joint(": Slew")
    target = next((o for m in _parts_of(slew) for o in [m, *mod("blender.tree_maps").Maps().children_recursive(m)]
                   if o.type == "MESH"), None)
    if target is None:
        R["notes"].append("click in the view: no mesh under the slew joint")
        return
    xy, h = _find_view_on(target, hover)
    if xy is None:
        R["notes"].append("click in the view: no clean view of the crane part")
        return
    runs = []
    for rep in range(REPS):
        bpy.ops.object.select_all(action="DESELECT")
        draw()
        yield 0.3
        with mem() as w:
            t0 = time.perf_counter()
            click(*xy)
            yield 0.0
            t = time.perf_counter() - t0
        runs.append({"s": round(t, 4), "draw s": round(draw(), 4), "peak MB": round(w.peak_total),
                     "extra": {"selected": len(bpy.context.selected_objects)}})
        yield 0.3
    record("click a part in the 3D view (window back)", runs, f"hover look {h.ms:.0f} ms; {h.text}")
    # the hover itself (one mouse move's look)
    runs = []
    for rep in range(REPS):
        o, d = ray_at(xy[0] + rep, xy[1])
        t0 = time.perf_counter()
        hh = hover.look(scene(), bpy.context.evaluated_depsgraph_get(), o, d)
        runs.append({"s": round(time.perf_counter() - t0, 4), "extra": {"look ms": round(hh.ms, 1)}})
    record("hover: one mouse move's look (ray + face)", runs)
    yield 0.2


@action
def a_joint_row():
    """A click on a joint's row in 4 Motion > Joints (0502: the arrow and the "what it moves" tint), then the draw."""
    s = scene().fresing
    try:
        mod("blender.panels").show_only(["FRESING_PT_joints"])
    except Exception:  # noqa: BLE001
        R["notes"].append("panels.show_only failed: " + traceback.format_exc()[-200:])
    names = [j.name for j in s.joints]
    order = [n for n in names if n.endswith(": Slew") or n.endswith(": Boom luff") or n.endswith(": Davit slew")]
    k = [0]

    def pick():
        k[0] += 1
        s.joints_index = names.index(order[k[0] % len(order)])
    simple("click a joint's row (arrow + what it moves shown)", pick, limit=0.1)
    simple("3D-view redraw while the joint is shown", lambda: None, limit=0.1, note="s = nothing; draw s = the redraw")
    yield 0.2
    try:
        mod("blender.panels").show_only([])
    except Exception:  # noqa: BLE001
        pass


@action
def a_xviews():
    """The Exploded views window (0480c): open, Explode whole, a drag step of one piece, the Shown slider."""
    form_window = mod("blender.form_window")
    xviews = mod("blender.xviews")
    sc = scene()
    with override():
        t0 = time.perf_counter()
        bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    while not form_window.is_open("fresing.xv_window") and time.perf_counter() - t0 < 120:
        yield 0.0
    record("Exploded views: open the window", [{"s": round(time.perf_counter() - t0, 4), "draw s": round(draw(), 4)}])

    def explode():
        with override():
            return sorted(bpy.ops.fresing.xv_explode("EXEC_DEFAULT", True))
    simple("Exploded views: Explode whole", explode, limit=1.0)
    yield 0.2
    plan = xviews.plan(sc)
    uid = next(iter(plan), None)
    if uid is not None:
        ob = next((o for o in sc.objects if o.get("fr_uid") == uid), None)
        way = xviews.way_of(ob)[1] if ob is not None else None
        start = Vector(plan[uid][0])
        if way is None:
            way = start.normalized() if start.length > 1e-9 else Vector((0, 0, 1))
        k = [0]

        def step():
            k[0] += 1
            xviews.move_piece(sc, uid, start + Vector(way) * 0.01 * k[0], store=False)
            update()
        simple("Exploded views: one drag step of a piece", step, limit=0.1,
               note=f"{len(sc.objects)} objects (xviews.BIG {xviews.BIG}: above it the drag moves a stand-in)")
        xviews.move_piece(sc, uid, start, store=True)
    wm = bpy.context.window_manager
    vals = [50.0, 20.0, 80.0]
    k = [0]

    def slide():
        k[0] += 1
        xviews.show(sc, vals[k[0] % 3] / 100.0)
        update()
    simple("Exploded views: the Shown slider, one step (pieces placed)", slide, limit=0.1)

    def slide_prop():
        k[0] += 1
        wm.fresing_xv.shown = vals[k[0] % 3]
    simple("Exploded views: the Shown slider as the window sets it (stand-in)", slide_prop, limit=0.1)
    yield 0.5
    xviews.show(sc, 0.0)
    update()
    try:
        with override():
            form_window.close("fresing.xv_window") if hasattr(form_window, "close") else None
    except Exception:  # noqa: BLE001
        pass
    yield 0.5


@action
def a_add_from_project():
    """Add model from project (0523): a second project's model brought in (``copy.bring``, what Add runs), undone."""
    src = OPTS.get("src")
    if not src:
        R["notes"].append("add from project: no src= given")
        return
    copy = mod("blender.copy")
    t0 = time.perf_counter()
    info = copy.read_project(src)
    read = time.perf_counter() - t0
    sc0 = info["scenes"][0]
    uid = sc0["models"][0]["uid"]
    runs = []
    for rep in range(REPS):
        before = set(o.name for o in scene().objects)
        r = timed(lambda: len(copy.bring(scene(), src, uids=[uid], scene_name=sc0["name"], beside=True) or []) and None)
        new = [o for o in scene().objects if o.name not in before]
        r.setdefault("extra", {})["objects added"] = len(new)
        runs.append(r)
        t1 = time.perf_counter()
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        update()
        r["extra"]["remove again s"] = round(time.perf_counter() - t1, 3)
        yield 0.3
    row = record("Add model from project (bring)", runs, f"source {os.path.basename(src)}; read the listing {read:.2f} s",
                 limit=2.0)
    if (row["median s"] or 0) > 2.0:
        before = set(o.name for o in scene().objects)
        profile("Add model from project (bring)",
                lambda: copy.bring(scene(), src, uids=[uid], scene_name=sc0["name"], beside=True))
        for o in [o for o in scene().objects if o.name not in before]:
            bpy.data.objects.remove(o, do_unlink=True)
        update()
        profile("Add model from project: read the listing", lambda: copy.read_project(src))
    yield 0.2


@action
def a_hand_keys():
    """Hand keys (0527): a key with I on the built animation, then Build again keeps it."""
    animation = mod("blender.animation")
    joints = mod("blender.joints")
    sc = scene()
    a = sc.fresing.animations["0669 thirty"]
    _set_active(a)
    animation.bake(sc, a)
    boom = joint(": Boom luff").name
    runs = []
    for rep in range(REPS):
        sc.frame_set(40 + 10 * rep)

        def key():
            j = joints.find(sc, boom)
            j.motion[joints.VALUE] = math.radians(12 + rep)
            animation.set_hand_key(sc, j)
        runs.append(timed(key))
    record("hand key: I on a joint (built animation)", runs)
    simple("Build again keeping the hand keys (30 steps)", lambda: animation.bake(sc, a)["frames"], limit=1.0)
    hk = sc.get("fr_anim_hand", "")
    R["notes"].append(f"hand keys stored: {len(str(hk))} characters")
    win = bpy.context.window_manager.windows[0]

    def show_keys():
        with bpy.context.temp_override(window=win, screen=win.screen):
            return sorted(bpy.ops.fresing.joint_keys(joint=boom))

    def back():
        if not any(a.type == "VIEW_3D" for a in win.screen.areas):
            area = win.screen.areas[0]
            with bpy.context.temp_override(window=win, screen=win.screen, area=area):
                bpy.ops.screen.back_to_previous()
    simple("Show its keys (joint_keys: the Graph Editor maximised)", show_keys, limit=0.3, with_draw=False,
           after=back)
    yield 0.3
    back()
    yield 0.3
    animation.clear_keys(sc)
    update()
    yield 0.2


@action
def a_camera_curve():
    """The camera path as an editable curve (0528): an orbit step, built, then Make curve."""
    animation = mod("blender.animation")
    cameras = mod("blender.cameras")
    sc = scene()
    if sc.camera is None:
        c = cameras.add_camera(sc, "ISO", name="0669 cam")
        sc.camera = c
    a = _anim("0669 camera", [(joint(": Slew").name, 0.0, 4.0, {"to_angle": math.radians(60)})])
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration, b.orbit_angle = "CAMERA", "ORBIT", 0.0, 4.0, math.radians(120)
    a.blocks_index = len(a.blocks) - 1
    _set_active(a)
    simple("Build: one joint + one camera orbit", lambda: animation.bake(sc, a)["frames"], limit=1.0)
    def again():           # Make curve turns the step into a path along the curve: back to the orbit, built
        a2 = scene().fresing.animations["0669 camera"]
        bb = a2.blocks[len(a2.blocks) - 1]
        bb.kind, bb.camera_mode = "CAMERA", "ORBIT"
        a2.blocks_index = len(a2.blocks) - 1
        _set_active(a2)
        animation.bake(scene(), a2)

    def curve():
        with override():
            return sorted(bpy.ops.fresing.path_make_curve())
    simple("camera path: Make curve", curve, limit=0.3, before=again)
    animation.clear_keys(sc)
    update()
    yield 0.2


@action
def a_queue():
    """The one night queue (0515): 3 jobs added, Start later (22:00), and Start now (a copy saved + the renderer
    started, stopped at once)."""
    os.environ["FRESING_QUEUE_STORE"] = os.path.join(OUT, "queue.json")
    sc = scene()
    names = ["0669 one step", "0669 thirty", "0669 camera"]
    for n in names:
        if n not in sc.fresing.animations:
            R["notes"].append(f"queue: no animation {n}")
            return
    queue = mod("blender.queue")
    runs = []
    for n in names:
        _set_active(sc.fresing.animations[n])
        with override():
            runs.append(timed(lambda n=n: sorted(bpy.ops.fresing.queue_add(kind="ANIMATION", name=n, start=False))))
        yield 1.5          # the copy each add saves about 0.2 s later (_snapshot_soon)
    record("night queue: add a job (3 jobs)", runs, "the copy saved after each add is not in s")
    with override():
        r = timed(lambda: sorted(bpy.ops.fresing.queue_start_later(seconds=3600)))
    record("night queue: Start later (with 3 jobs)", [r])
    if OPTS.get("nostart") == "1":     # 100k: the renderer opens a second copy of the project (out of memory here)
        R["notes"].append("queue: Start now left out (nostart=1)")
        return
    def start_now():
        with override():
            return sorted(bpy.ops.fresing.queue_start())
    r = timed(start_now)
    record("night queue: Start now (copy saved + renderer started)", [r])
    yield 2.0
    try:
        with override():
            bpy.ops.fresing.queue_stop(now=True)
    except Exception:  # noqa: BLE001
        pass
    yield 1.0
    profile("night queue: Start now", start_now)
    yield 2.0
    try:
        with override():
            bpy.ops.fresing.queue_stop(now=True)
    except Exception:  # noqa: BLE001
        R["notes"].append("queue stop: " + traceback.format_exc()[-200:])
    yield 1.0


@action
def a_sea():
    """The sea (0531/0402): North Sea on, then Hs and Tp typed (each rebuilds the sea); playing with it."""
    s = scene().fresing
    was = (s.background,)
    simple("sea: background Sea + North Sea", lambda: (setattr(s, "background", "SEA"),
                                                       setattr(s.sea, "type", "NORTH_SEA"), update()), reps=1,
           limit=1.0)
    hs = [2.5, 3.0, 2.0]
    tp = [8.0, 9.0, 7.5]
    k = [0]

    def set_hs():
        k[0] += 1
        s.sea.hs = hs[k[0] % 3]
        update()

    def set_tp():
        k[0] += 1
        s.sea.tp = tp[k[0] % 3]
        update()
    simple("sea: type Hs (rebuilds the sea)", set_hs, limit=1.0)
    simple("sea: type Tp (rebuilds the sea)", set_tp, limit=1.0)
    s.sea_moving = True
    update()
    sc = scene()
    runs = []
    for rep in range(REPS):
        sc.frame_set(1)
        t0 = time.perf_counter()
        for f in range(2, 32):
            sc.frame_set(f)
        runs.append({"s": round((time.perf_counter() - t0) / 30, 5)})
    record("playing with a moving sea: one frame (no draw)", runs, "nothing animated but the sea")
    sc.frame_set(1)
    s.background = was[0]
    update()
    yield 0.3


@action
def a_settings():
    """Fresing Settings: open the window (until it is there), close it."""
    ops_settings = mod("blender.ops_settings")
    runs = []
    for rep in range(REPS):
        with override():
            t0 = time.perf_counter()
            bpy.ops.fresing.settings("INVOKE_DEFAULT")
        while len(ops_settings.settings_windows()) < 1 and time.perf_counter() - t0 < 60:
            yield 0.0
        runs.append({"s": round(time.perf_counter() - t0, 4), "draw s": round(draw(), 4)})
        yield 0.5
        with override():
            bpy.ops.fresing.settings_close("EXEC_DEFAULT")
        yield 1.0
    row = record("Settings: open the window (until shown)", runs, limit=1.0)
    if (row["median s"] or 0) > 1.0:         # one more, profiled from the button until the window is there
        pr = cProfile.Profile()
        t0 = time.perf_counter()
        pr.enable()
        with override():
            bpy.ops.fresing.settings("INVOKE_DEFAULT")
        while len(ops_settings.settings_windows()) < 1 and time.perf_counter() - t0 < 60:
            yield 0.0
        pr.disable()
        wall = time.perf_counter() - t0
        out = io.StringIO()
        st_ = pstats.Stats(pr, stream=out)
        out.write(f"# Settings open, profiled across timer steps: wall {wall:.3f} s, profiled {st_.total_tt:.3f} s "
                  "(the rest: Blender making and drawing the window between the steps)\n")
        st_.sort_stats("cumulative").print_stats(40)
        with open(os.path.join(OUT, "prof_Settings_open.txt"), "w") as fh:
            fh.write(out.getvalue())
        yield 0.5
        with override():
            bpy.ops.fresing.settings_close("EXEC_DEFAULT")
        yield 1.0


@action
def a_save():
    """Save a copy in the window (the thumbnail of the 3D view drawn too) – as Ctrl+S writes."""
    path = os.path.join(OUT, "save_copy.blend")
    simple("save (copy, in the window)", lambda: sorted(bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)),
           limit=None, with_draw=False)
    R["notes"].append(f"saved file {os.path.getsize(path) / 1e6:.0f} MB")
    os.remove(path)
    yield 0.2


@action
def a_save_split():
    """Where a save in the window goes: a profile of one save, then the same save without the file's thumbnail
    (Preferences > Save & Load > File Preview Type = None) – the thumbnail is the 3D view drawn once more."""
    path = os.path.join(OUT, "save_split.blend")
    save_it = lambda: sorted(bpy.ops.wm.save_as_mainfile(filepath=path, copy=True))  # noqa: E731
    profile("save (copy, in the window)", save_it)
    fp = bpy.context.preferences.filepaths
    was = fp.file_preview_type
    R["notes"].append(f"file preview type was {was}")
    fp.file_preview_type = "NONE"
    try:
        simple("save (copy, in the window) without its thumbnail", save_it, limit=None, with_draw=False)
    finally:
        fp.file_preview_type = was
    os.remove(path)
    yield 0.2


# ---------------------------------------------------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------------------------------------------------

def start():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=900, y=600)
    win.event_simulate(type="ESC", value="RELEASE", x=900, y=600)
    bpy.context.preferences.system.use_region_overlap = False
    try:
        mod("blender.workspaces").use_all(scene())
    except Exception:  # noqa: BLE001
        pass
    sc = scene()
    R["version"] = importlib.import_module(pkg()).__version__
    R["parts"] = sum(1 for o in sc.objects if o.get("fr_kind") == "part")
    R["objects"] = len(bpy.data.objects)
    R["blend"] = bpy.data.filepath
    log("start", R["version"], R["parts"], "parts", R["objects"], "objects")
    yield 3.0
    for fn in ACTIONS:
        short = fn.__name__[2:]
        if (ONLY and short not in ONLY and short != "joints_from_sheet") or short in SKIP:
            continue
        log("-- action", short)
        try:
            yield from fn()
        except Exception:  # noqa: BLE001
            R["notes"].append(f"{short} failed: {traceback.format_exc()[-700:]}")
            log("FAILED", short, traceback.format_exc())
        save()
        yield 0.2
    log("DONE")
    save()
    bpy.context.preferences.system.use_region_overlap = True
    bpy.ops.wm.quit_blender()


def runner():
    try:
        return next(GEN)
    except StopIteration:
        return None
    except Exception:  # noqa: BLE001
        log("runner failed", traceback.format_exc())
        save()
        bpy.ops.wm.quit_blender()
        return None


if __name__ == "__main__":           # 0669: newfeatures.py loads this file as a library
    GEN = start()
    bpy.app.timers.register(runner, first_interval=4.0)
