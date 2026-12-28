"""How soon the next thing hangs on the mouse with Keep open (task 0927), beside many objects, in the real app:

    KEEP_OBJECTS=25000 xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/measure_keep_open.py
Prints, for vehicles, parts and props: seconds from the click to the next one on the mouse, and how long the project takes to have them all
once the mouse rests."""
import os
import runpy
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_measure_keep_open"))
_register = bpy.app.timers.register
bpy.app.timers.register = lambda fn, **kw: None if fn.__module__ != __name__ and fn.__name__ == "driver" else _register(fn, **kw)
T = runpy.run_path(os.path.join(HERE, "ui_test_keep_open.py"), run_name="keep_open_test")
bpy.app.timers.register = _register
sys.path.insert(0, HERE)
COUNT = int(os.environ.get("KEEP_OBJECTS", "25000"))
K, mod, view, px, log = T["K"], T["mod"], T["view"], T["px"], T["log"]


def fill(n: int) -> None:
    """``n`` objects of 200 shapes in a field beside the place."""
    import bmesh
    shapes = []
    for i in range(200):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=.2 + .001 * i)
        me = bpy.data.meshes.new(f"m{i}")
        bm.to_mesh(me)
        bm.free()
        shapes.append(me)
    col = bpy.context.scene.collection
    side = int(n ** .5) + 1
    for i in range(n):
        o = bpy.data.objects.new(f"p{i}", shapes[i % 200])
        o.location = (20 + .5 * (i % side), .5 * (i // side), .3)
        col.objects.link(o)


def row(what, hold, things, start):
    """Clicks 0.3 s apart: how soon the next one hangs there; then the mouse rests: how long until all stand in the project."""
    start()
    yield from T["until"](f"a {what}", lambda: hold() is not None, 150.0)
    out, n = [], len(things())
    k = K()
    for i, p in enumerate(T["rows"](6, -20, -10, 5, 8)):
        T["move"](px(p))
        yield .3
        there = len(things()) + len(k.Q)
        t0 = time.perf_counter()
        T["tap"]()
        while not (hold() is not None and len(things()) + len(k.Q) > there) and time.perf_counter() - t0 < 60:
            yield .005
        out.append(time.perf_counter() - t0)
        if os.environ.get("KEEP_SAY"):
            log(what, i, round(out[-1], 2), "waiting", len(k.Q), "there", len(things()) - n, "spot", getattr(hold(), "spot", None), [(q["at"], q["r"]) for q in k.Q], round(time.monotonic() - k.S["moved"], 2))
    t0, waited = time.perf_counter(), len(k.Q)
    while k.Q and time.perf_counter() - t0 < 60:
        yield .05
    log(f"{what} beside {len(bpy.data.objects)} objects: click to next, s: {[round(a, 2) for a in out]}; {waited} waited, all in after {time.perf_counter() - t0:.1f} s; {len(things()) - n} there")
    T["key"]("ESC")
    yield .5


def parts_of_it():
    """Where the time goes, piece by piece."""
    import cProfile
    import io
    import pstats

    def timed(name, fn, top=0):
        pr = cProfile.Profile()
        t = time.perf_counter()
        if top:
            pr.enable()
        r = fn()
        if top:
            pr.disable()
        log(f"{name}: {time.perf_counter() - t:.3f} s")
        if top:
            b = io.StringIO()
            pstats.Stats(pr, stream=b).sort_stats("cumulative").print_stats(top)
            log("\n".join(x[:170] for x in b.getvalue().splitlines()[6:]))
        return r
    from mathutils import Matrix
    sc = view()[0].scene
    VS, PP = mod("blender.vehicle_sets"), mod("blender.ops_parts")
    h = PP.Hold(sc, "bolt")
    for k in range(3):                                                   # nothing changed between them
        timed("part aim", lambda: h.aim(sc, bpy.context.evaluated_depsgraph_get(), (-6 + k, 9, 5), (0, 0, -1)), 22 * (k == 2))
        yield .1
    if os.environ["KEEP_PROFILE"] == "aim":
        return
    for k in range(2):
        timed("vehicle put", lambda: VS.put(sc, dict(mod("blender.ops_vehicles").page().sp), -10.0, 5.0 * k, 0.0, 0.0), 26 * k)
        timed("undo push", T["undo_point"])
        timed("ground", lambda: VS.ground_of(sc), 14 * k)
        yield .1
    item = mod("blender.ops_asset_picker").find_item("fresing:prop:PALLET")
    for k in range(2):
        timed("prop put", lambda: mod("blender.asset_use").use(bpy.context, item, Matrix.Translation((-5, 3 * k, 0))), 26 * k)
        timed("undo push", T["undo_point"])
        yield .1
    for k in range(2):
        timed("part put", lambda: PP.put_down(bpy.context, h), 40 * k)
        timed("undo push", T["undo_point"])
        yield .1


def script():
    mod("blender.prefs").get().keep_placing = True
    mod("blender.workspaces").switch(bpy.context.scene, "All functions")
    fill(COUNT)
    T["look"]((-8, -4, 0), (-0.3, 0.8, -0.75), 45.0)
    yield 2.0
    T["undo_point"]()
    yield .5
    O = mod("blender.ops_vehicles")
    O.open_page()
    bpy.ops.fresing.veh_pick(design="truck_town")
    yield 6.0
    if os.environ.get("KEEP_PROFILE"):
        yield from parts_of_it()
        return
    if not os.environ.get("KEEP_SAY"):
        yield from row("vehicle", T["car_hold"], T["cars"], lambda: K().start("fresing.veh_place"))
    yield from row("part", T["part_hold"], T["parts"], lambda: K().start("fresing.part_add", kind="bolt", file=""))
    yield from row("prop", T["car_hold"], T["props"], lambda: K().start("fresing.prop_put", key="fresing:prop:PALLET"))


_g = script()


def drive():
    try:
        return next(_g)
    except StopIteration:
        pass
    except Exception:
        import traceback
        log(traceback.format_exc())
    mod("blender.prefs").get().keep_placing = False
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(drive, first_interval=3.0)
