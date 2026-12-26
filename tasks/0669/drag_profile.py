"""Task 0669: where a drag step's time goes (joint value + scene update), and a bare frame step, in a background
Blender (or the real app's window: run it with --app-template fresing_render under xvfb) on a project from prep.py – the depsgraph / frame handlers timed one by one and a cProfile of 20 steps.

    BLENDER_USER_RESOURCES=~/fr_user blender -b <project.blend> --python tasks/0669/drag_profile.py -- <sheet> <out.txt>
"""
import cProfile, importlib, os, io, json, math, pstats, statistics, sys, time
import addon_utils, bpy

WINDOW = not bpy.app.background
argv = sys.argv[sys.argv.index("--") + 1:]
mod_ = next(m for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
addon_utils.enable(mod_.__name__, default_set=True)
P = mod_.__name__
m = lambda n: importlib.import_module(P + "." + n)  # noqa: E731
def main():
    global T
    sc = bpy.context.scene
    st, joints = m("pccheck.stress"), m("blender.joints")
    st.make_joints(sc, json.load(open(argv[0])))
    bpy.context.view_layer.update()
    out = io.StringIO()
    name = st._joint(sc, ": Slew").name


    def step(k):
        joints.set_value(joints.find(sc, name), math.radians(3 * k))
        bpy.context.view_layer.update()


    for k in range(5):
        step(k)
    ts = []
    for k in range(20):
        t0 = time.perf_counter(); step(k + 5); ts.append(time.perf_counter() - t0)
    out.write(f"drag step median {statistics.median(ts)*1000:.1f} ms\n")
    # handlers one by one
    for kind in ("depsgraph_update_post", "depsgraph_update_pre", "frame_change_pre", "frame_change_post"):
        hs = list(getattr(bpy.app.handlers, kind))
        out.write(f"{kind}: {len(hs)} handlers\n")
        for h in hs:
            def wrap(h=h):
                def w(*a):
                    t0 = time.perf_counter(); r = h(*a); T[h] = T.get(h, 0) + time.perf_counter() - t0; return r
                return w
            T = globals().setdefault("T", {})
            i = getattr(bpy.app.handlers, kind).index(h)
            getattr(bpy.app.handlers, kind)[i] = wrap()
    T = globals()["T"]
    T.clear()
    for k in range(20):
        step(k + 30)
    for h, t in sorted(T.items(), key=lambda x: -x[1]):
        out.write(f"  {getattr(h, '__module__', '')}.{getattr(h, '__name__', h)}: {t / 20 * 1000:.2f} ms a step\n")
    T.clear()
    ts = []
    for f in range(2, 22):
        t0 = time.perf_counter(); sc.frame_set(f); ts.append(time.perf_counter() - t0)
    out.write(f"\nframe_set median {statistics.median(ts)*1000:.1f} ms; handlers per frame:\n")
    for h, t in sorted(T.items(), key=lambda x: -x[1]):
        out.write(f"  {getattr(h, '__module__', '')}.{getattr(h, '__name__', h)}: {t / 20 * 1000:.2f} ms\n")
    pr = cProfile.Profile(); pr.enable()
    for k in range(20):
        step(k + 60)
    pr.disable()
    out.write("\n==== cProfile of 20 drag steps ====\n")
    pstats.Stats(pr, stream=out).sort_stats("cumulative").print_stats(30)
    open(argv[1], "w").write(out.getvalue())
    print(out.getvalue()[:3000])



def _timer():
    try:
        if WINDOW:
            w = bpy.context.window_manager.windows[0]
            w.event_simulate(type="ESC", value="PRESS", x=900, y=600)
            w.event_simulate(type="ESC", value="RELEASE", x=900, y=600)
        if WINDOW and os.environ.get("FR0669_ALL") == "1":     # as everyday.py's start: the All functions workspace
            bpy.context.preferences.system.use_region_overlap = False
            m("blender.workspaces").use_all(bpy.context.scene)
            bpy.app.timers.register(_later, first_interval=3.0)
            return None
        main()
    finally:
        if WINDOW and os.environ.get("FR0669_ALL") != "1":
            bpy.ops.wm.quit_blender()
    return None


def _later():
    try:
        main()
    finally:
        bpy.context.preferences.system.use_region_overlap = True
        bpy.ops.wm.quit_blender()
    return None


if WINDOW:
    bpy.app.timers.register(_timer, first_interval=6.0)
else:
    main()
