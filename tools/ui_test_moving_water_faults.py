"""Real-app test (task 0862b): what the independent tester broke in "Moves the water", each case in a real Blender WITH a
window, so the water's own timer runs. Each asks: does the view show the water a render would show, and is no river left
with a hole or with two waters on it?

    python tools/ui_test_moving_water_faults.py --gui --blender <blender> --wheels <dir> --out <dir> [--cases a,b]

Locally without an install: ``~/venv/bin/python tools/ui_test_moving_water_faults.py --cases <name>`` (the checkout with the
venv's packages). One Blender a case, three at a time; a case prints "FAULT <name> SHOWN …" (the fault is back) or "gone …"."""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "movingwaterfaults",
    "checks": 19,
    "run": "driver",
    "about": ("Real app: the moving water notices every edit – the film's range, a turn beside the keys, a constraint, a "
              "modifier, a part resized, hidden or deleted, undo / redo, the ground gone (ui_test_moving_water_faults.py)"),
}

import argparse
import concurrent.futures
import glob
import math
import os
import subprocess
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")
FAULTS = {}


def fault(fn):
    FAULTS[fn.__name__] = fn
    return fn


def said(name, bad, text):
    print(f"FAULT {name} {'SHOWN' if bad else 'gone'}: {text}", flush=True)


# ------------------------------------------------------------------------------------------------ helpers (inside Blender)

def sc():
    return bpy.context.scene


def rt():
    return MW.runtime(sc())


def river():
    return len(WA.objects(sc())["river 1"].data.polygons)


def sheet(bid="river 1"):
    ob = MW.objects(sc()).get(bid)
    if ob is None or not len(ob.data.vertices):
        return None
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def ov():
    w = bpy.context.window_manager.windows[0]
    a = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=next(r for r in a.regions if r.type == "WINDOW"))


def thing(name, at, r=0.4, h=5.0, size=None):
    import bmesh
    me, bm = bpy.data.meshes.new(name), bmesh.new()
    if size is None:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=h)
    else:
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = [a * b for a, b in zip(v.co, size)]
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = at
    sc().collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def site(n=24):
    MT.set_up_test(sc())
    WA.set_up_test(sc())
    sc().frame_start, sc().frame_end = 1, n
    return thing("Pile", (-1.0, 22.1, 0.0))


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def tick(*obs):
    select(*obs)
    with ov():
        bpy.ops.fresing.moving_water_tick("EXEC_DEFAULT", True)


def push(text="step"):
    with ov():
        bpy.ops.ed.undo_push(message=text)


def undo():
    with ov():
        bpy.ops.ed.undo()


def redo():
    with ov():
        bpy.ops.ed.redo()


def key(ob, a, b, f0, f1, what="location"):
    setattr(ob, what, a)
    ob.keyframe_insert(what, frame=f0)
    setattr(ob, what, b)
    ob.keyframe_insert(what, frame=f1)


def done():
    got, n = MW.frames(sc())
    return not rt().dirty and n > 0 and got >= n


def shown():
    return bool(rt().areas) and all(a.at == sc().frame_current for a in rt().areas)


def off_from_render() -> float:
    """mm between what the view shows and what a render of the same frame works out (a fresh runtime that reads all
    choices again, as the queue's Blender does); infinite when even the window is another one."""
    a = sheet()
    r = MW._RT[sc().name] = MW.Runtime()
    r.card = False
    MW.plan(sc(), read=True)
    MW._show(sc(), r, math.inf)
    b = sheet()
    if a is None and b is None:
        return 0.0
    return math.inf if a is None or b is None or len(a) != len(b) else float(np.abs(a - b).max()) * 1000


# ------------------------------------------------------------------------------------------------ the faults

@fault
def film_made_longer():
    """1. The timeline's End raised (24 -> 60) for a part with keys to 60: "Ready: 60 pictures", the water stays at 24's
    place."""
    p = site(24)
    key(p, (-1, 22.1, 0), (5, 22.1, 0), 1, 60)
    tick(p)
    yield done
    sc().frame_end = 60
    yield 4.0
    text = MW.state_words(sc())[0]                  # (stands still at 24 of 60: nothing woke the timer)
    sc().frame_set(40)
    MW.sync(sc())                                   # what Render image and Quick look do before their picture
    at, wet = p.matrix_world.translation.x, float(rt().parts[0].at(39)[0, 3])
    d = off_from_render()
    said("film_made_longer", d > 1, f"4 s later '{text}'; Render image at 40: the pile stands at x {at:.2f}, its water at "
         f"{wet:.2f}; {d:.0f} mm off the queue's picture (in the view it is put right in about half the tries, after ~3 s, as if "
         "the pile had been moved by hand)")


@fault
def film_start_moved():
    """1b. The timeline's Start moved (1 -> 20): the view goes on with the film from 1, a render starts at 20."""
    p = site(40)
    key(p, (-1, 22.1, 0), (1.5, 22.3, 0), 1, 40)
    tick(p)
    yield done
    sc().frame_start = 20
    sc().frame_set(25)
    yield 1.0
    yield lambda: done() and shown()
    first, text = rt().first, MW.state_words(sc())[0]
    d = off_from_render()
    said("film_start_moved", d > 1, f"'{text}', the film still starts at {first}; {d:.0f} mm off the render at picture 25")


@fault
def turned_beside_its_keys():
    """2. A wall with keys on its place only is turned by hand (no key on the turn): it stays turned in every picture, the
    film keeps the old direction."""
    w = site(24)
    bpy.data.objects.remove(w)
    w = thing("Wall", (-1.0, 22.1, 0.0), size=(0.3, 2.0, 4.0))
    key(w, (-1, 22.1, 0), (1.5, 22.1, 0), 1, 24)
    push("Ready")
    tick(w)
    yield done
    sc().frame_set(12)
    yield shown
    w.rotation_euler.z = math.pi / 2
    push("Rotate")
    yield 7.0
    sc().frame_set(20)
    yield lambda: done() and shown()
    d = off_from_render()
    said("turned_beside_its_keys", d > 1, f"picture 20 is {d:.0f} mm off the render")


@fault
def constraint_changed():
    """2b. The same through a constraint's own setting (Copy Location, Invert X)."""
    p = site(24)
    e = bpy.data.objects.new("Leader", None)
    sc().collection.objects.link(e)
    key(e, (0, 0, 0), (3, 0, 0), 1, 24)
    c = p.constraints.new("COPY_LOCATION")
    c.target, c.use_offset = e, True
    tick(p)
    yield done
    sc().frame_set(12)
    yield shown
    c.invert_x = True
    yield 1.0
    sc().frame_set(20)
    yield 1.0
    yield lambda: done() and shown()
    at, wet = p.matrix_world.translation.x, float(rt().parts[0].at(19)[0, 3])
    d = off_from_render()
    said("constraint_changed", d > 1, f"the pile is at x {at:.2f}, its water at {wet:.2f}; {d:.0f} mm off the render")


@fault
def library_part_resized():
    """3. A pile of the parts library made thinner (DN 600 -> DN 300): the water goes on round the thick one."""
    from fresing_render.blender import parts
    p = B.set_up(sc())["pile"]
    sc().fresing.moving_water.parts.clear()
    sc().frame_end = 24
    push("Ready")
    tick(p)
    yield done
    parts.change(sc(), p, {"dn": 300})
    push("Smaller")
    yield 5.0
    lo, hi = B.box(p)
    have = float(rt().parts[0].hi[0] - rt().parts[0].lo[0])
    said("library_part_resized", have > 1.5 * (hi.x - lo.x), f"the pile is {hi.x - lo.x:.2f} m thick, its water flows round "
         f"{have:.2f} m, '{MW.state_words(sc())[0]}'")


@fault
def modifier_changed():
    """3b. The same for any mesh: an Array modifier's count 1 -> 3 (or the mesh edited)."""
    p = site(24)
    m = p.modifiers.new("Row", "ARRAY")
    m.use_relative_offset, m.use_constant_offset, m.count = False, True, 1
    m.constant_offset_displace = (2.0, 0, 0)
    tick(p)
    yield done
    m.count = 3
    push("Three")
    yield 5.0
    have = float(rt().parts[0].hi[0])
    said("modifier_changed", have < 4, f"three piles over {p.dimensions.x:.1f} m, the water knows {have + 0.4:.1f} m of them")


@fault
def two_waters_after_redo():
    """4. A ticked pile put on the land, Ctrl+Z, redo: the river is whole AND the moving water lies on it, for good."""
    p = site(24)
    whole = river()
    push("Ready")
    tick(p)
    yield done
    p.location = (-1.0, 0.0, 0.0)
    push("On the land")
    yield 5.0
    first = sheet() is None
    undo()
    yield 1.5
    yield done
    redo()
    yield 5.0
    sc().frame_set(9)
    yield 1.0
    s = sheet()
    said("two_waters_after_redo", first and s is not None and river() == whole,
         f"river {river()} of {whole} faces, moving water {0 if s is None else len(s)} points, '{MW.state_words(sc())[0]}'")


@fault
def deleted_part_goes_on():
    """5. Full access, X on a ticked pile: its water goes on round nothing; the tick (and the pile) can never be got rid
    of, also not by a save."""
    p = site(24)
    push("Ready")
    tick(p)
    yield done
    select(p)
    with ov():
        bpy.ops.object.delete("EXEC_DEFAULT", True)
    yield 5.0
    sc().frame_set(12)
    yield 1.0
    high = max((B.moved(a) for a in rt().areas), default=0.0)
    there = sc().objects.get("Pile") is not None
    f = os.path.join(bpy.app.tempdir, "gone.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    yield 2.0
    said("deleted_part_goes_on", not there and (high > 0.05 or MW.count(sc()) > 0),
         f"6 s after the delete the water stands {high * 1000:.0f} mm off round nothing; after a save and an open the panel says "
         f"{MW.count(sc())} part(s), the pile is {'still' if 'Pile' in bpy.data.objects else 'not'} in the file, left: "
         f"{sorted(MW.objects(sc()))}")


@fault
def grown_part_depends_on_the_frame():
    """6. A part that grows from nothing (scale keys 0 -> 1): "too thin" when looked at on its first picture, fine on
    another; what a render shows depends on the frame the project was saved at."""
    p = site(24)
    key(p, (0, 0, 0), (1, 1, 1), 1, 12, "scale")
    sc().frame_set(20)
    yield 0.3
    tick(p)
    yield lambda: done() and shown()
    a = len(rt().areas)
    sc().frame_set(1)
    yield 0.5
    MW.soon(sc())
    yield 2.0
    sc().frame_set(20)
    yield 2.0
    said("grown_part_depends_on_the_frame", a == 1 and not rt().areas,
         f"looked at on picture 20: {a} window; on picture 1: {len(rt().areas)}, {list(rt().why.values())}")


@fault
def animated_modifier_depends_on_the_frame():
    """6b. A keyed modifier (Array 1 -> 3): the water knows the shape of the frame it was looked at, for the whole film."""
    p = site(24)
    m = p.modifiers.new("Row", "ARRAY")
    m.use_relative_offset, m.use_constant_offset = False, True
    m.constant_offset_displace = (2.5, 0, 0)
    for n, f in ((1, 1), (3, 12)):
        m.count = n
        m.keyframe_insert("count", frame=f)
    sc().frame_set(1)
    yield 0.3
    tick(p)
    yield done
    sc().frame_set(20)
    yield shown
    d = off_from_render()
    said("animated_modifier_depends_on_the_frame", d > 1, f"picture 20 with three piles: {d} mm off a render that starts there")


@fault
def another_parts_way():
    """7. In a heavy project (a read takes over 2 s): the tick off one part and on another gives the new one the way of
    the old one, with a green tick."""
    p = site(24)
    q = thing("Q", (20.0, 24.8, 0.0))
    key(p, (-1, 22.1, 0), (3, 22.3, 0), 1, 24)
    key(q, (20, 24.8, 0), (22, 24.8, 0), 1, 24)
    push("Ready")
    tick(p)
    yield done
    rt().ms = 1000.0                                # (as measured on a very large model)
    tick(p)
    yield 0.5
    tick(q)
    yield 3.0
    at, wet = q.matrix_world.translation.x, float(rt().parts[0].at(0)[0, 3])
    said("another_parts_way", abs(at - wet) > 1, f"Q stands at x {at:.1f}, its water moves at x {wet:.1f}; the panel: "
         f"{MW.words_for(sc(), q)[0]!r}")


@fault
def hidden_collection():
    """8. A part whose collection is hidden (in the view and in renders, or taken out of the view layer) goes on moving
    the water."""
    p = site(24)
    c = bpy.data.collections.new("Group")
    sc().collection.children.link(c)
    c.objects.link(p)
    sc().collection.objects.unlink(p)
    tick(p)
    yield done
    c.hide_render = c.hide_viewport = True
    bpy.context.view_layer.layer_collection.children["Group"].exclude = True
    yield 2.0
    MW.soon(sc())
    yield 3.0
    said("hidden_collection", bool(rt().areas), f"{len(rt().areas)} window(s) of water round a part nobody sees")


@fault
def drawn_objects_deleted_by_hand():
    """9. The app's "FR moving water" objects deleted in the Outliner: a hole in the river until another frame is shown,
    and no drops until the next look."""
    p = site(24)
    whole = river()
    push("Ready")
    tick(p)
    yield done
    for o in list(MW.objects(sc()).values()):
        bpy.data.objects.remove(o)
    push("Delete")
    yield 5.0
    said("drawn_objects_deleted_by_hand", river() < whole and sheet() is None,
         f"river {river()} of {whole} faces, no moving water in the hole, '{MW.state_words(sc())[0]}'")


@fault
def terrain_removed():
    """10. The terrain taken away: the panel goes on saying Ready and Moves River 1; the drawn objects stay in the file."""
    p = site(24)
    push("Ready")
    tick(p)
    yield done
    MT.remove(sc())
    push("No terrain")
    yield 4.0
    left = [o.name for o in bpy.data.objects if o.name.startswith(MW.NAME)]
    said("terrain_removed", "Ready" in MW.state_words(sc())[0], f"'{MW.state_words(sc())[0]}', '{MW.words_for(sc(), p)[0]}', {left}")


@fault
def slow_beside_many_children():
    """11. A plain Empty with thousands of objects below it: the panel freezes (one search of the whole file per object)."""
    p = site(8)
    e = bpy.data.objects.new("Frame", None)
    sc().collection.objects.link(e)
    me = thing("bolt", (0, -20, 0), r=0.05, h=0.1).data
    for i in range(3000):
        o = bpy.data.objects.new(f"b{i}", me)
        o.location, o.parent = (i % 100 * 0.2 - 10, -30, 3), e
        sc().collection.objects.link(o)
    bpy.context.view_layer.update()
    select(e)
    t = time.perf_counter()
    MW.words_for(sc(), e)
    s = time.perf_counter() - t
    yield 0.1
    said("slow_beside_many_children", s > 0.3, f"one drawing of the panel's row with 3,000 objects under the Empty: {s:.1f} s")
    del p


@fault
def scene_copied():
    """12. A linked copy of the scene shares the drawn meshes: the tick taken off in the copy leaves the first scene a
    river with a hole and no water in it."""
    p = site(24)
    whole = river()
    tick(p)
    yield done
    one = sc()
    with ov():
        bpy.ops.scene.new(type="LINK_COPY")
    yield 1.0
    p.location.z += 0.001
    bpy.context.view_layer.update()
    yield 2.0
    tick(p)
    yield 1.0
    bpy.context.window_manager.windows[0].scene = one
    yield 3.0
    said("scene_copied", river() < whole and sheet() is None, f"first scene: river {river()} of {whole} faces, moving water "
         f"{None if sheet() is None else 'there'}, {len(one.fresing.moving_water.parts)} tick")


@fault
def removed_while_by_hand():
    """13. A ticked part removed (as the app's own Remove does it) within 3 s of being moved: "By hand" for ever, its water
    stays, the timer runs without a pause (``_live`` asks for a new look, ``_turn`` never gets to it)."""
    p = site(24)
    push("Ready")
    tick(p)
    yield done
    p.location.x += 0.3
    bpy.context.view_layer.update()
    yield lambda: rt().mode == "live"
    bpy.data.objects.remove(p)
    push("Removed")
    yield 5.0
    n, real = [0], MW._live

    def count(*a):
        n[0] += 1
        return real(*a)
    MW._live = count
    yield 5.0
    MW._live = real
    said("removed_while_by_hand", rt().mode == "live", f"10 s later '{MW.state_words(sc())[0]}', moving water "
         f"{None if sheet() is None else 'still drawn'}, the timer ran {n[0]} times in 5 s")


@fault
def terrain_removed_while_by_hand():
    """14. The terrain removed within 3 s of moving a part: a traceback, "The moving water stopped: 'NoneType' …"."""
    p = site(24)
    push("Ready")
    tick(p)
    yield done
    p.location.x += 0.3
    bpy.context.view_layer.update()
    yield lambda: rt().mode == "live"
    MT.remove(sc())
    yield 3.0
    said("terrain_removed_while_by_hand", bool(rt().failed), repr(rt().failed))


@fault
def two_waters_while_working_after_undo():
    """4b. The same as 4 for as long as the first picture takes: Ctrl+Z while (or just after) the water was worked out
    again shows the whole river with the old moving water on it, for seconds (with 2.5 cm cells much longer)."""
    p = site(100)
    whole = river()
    push("Ready")
    tick(p)
    yield done
    push("With its water")
    p.location = (-1.0, 0.0, 0.0)
    push("On the land")
    yield 5.0
    undo()
    t0, both = time.time(), 0.0
    while time.time() - t0 < 12 and not (rt().areas and shown()):
        if river() == whole and sheet() is not None:
            both = time.time() - t0
        yield 0.05
    said("two_waters_while_working_after_undo", both > 0.5, f"both waters for {both:.1f} s after Ctrl+Z")


# ------------------------------------------------------------------------------------------------ running them

def inside(name):
    state = {"wait": None, "end": 0.0, "gen": FAULTS[name]()}

    def turn():
        try:
            while True:
                w = state["wait"]
                if w is not None:
                    if not w():
                        if time.time() < state["end"]:
                            return 0.05
                        print("(waited 40 s in vain)", flush=True)
                    state["wait"] = None
                n = next(state["gen"])
                if not callable(n):
                    return float(n)
                state["wait"], state["end"] = n, time.time() + 40
        except StopIteration:
            pass
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            print(f"FAULT {name} BROKE: see the traceback", flush=True)
        sys.stdout.flush()
        os._exit(0)

    bpy.app.timers.register(turn, first_interval=1.5, persistent=True)


def outside(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", default=BLENDER)
    ap.add_argument("--wheels", default="")
    ap.add_argument("--out", default=tempfile.mkdtemp(prefix="fr_water_faults_"))
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--timeout-min", type=float, default=10)
    ap.add_argument("--cases", default=",".join(FAULTS))
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.wheels:                                        # the packages the extension ships with, unpacked by Blender
        sys.path.insert(0, HERE)
        user = os.environ.get("BLENDER_USER_RESOURCES", "")
        if not os.path.isdir(os.path.join(user, "extensions", ".local")):
            import ci_real_app
            work = tempfile.mkdtemp(prefix="fr_water_")
            user = os.path.join(work, "user")
            ci_real_app.install(a.blender, a.wheels, user, work)
        packages = glob.glob(os.path.join(user, "extensions", ".local", "**", "site-packages"), recursive=True)[0]
    else:
        packages = os.path.expanduser("~/venv/lib/python3.13/site-packages")

    def one(name):
        try:
            r = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1200x900x24", a.blender, "-p", "0", "0", "1200", "900",
                                "--factory-startup", "--python", os.path.abspath(__file__), "--", name, packages],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=150,
                               env=dict(os.environ, FRESING_NO_WELCOME="1", FRESING_NO_USAGE="1"))
            text, code = r.stdout, r.returncode
        except subprocess.TimeoutExpired as exc:
            text, code = str(exc.stdout or ""), "after 150 s"
        with open(os.path.join(a.out, f"{name}.txt"), "w", encoding="utf-8") as fh:
            fh.write(text)
        line = next((x for x in text.splitlines() if x.startswith("FAULT")), f"FAULT {name} no answer (exit {code})")
        ok = line.startswith(f"FAULT {name} gone") and "Traceback" not in text
        print(f"[UITEST] {'PASS' if ok else 'FAIL'} {name}: {line[:500]}", flush=True)
        return ok, name

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        got = list(pool.map(one, [n for n in a.cases.split(",") if n]))
    print(f"[UITEST] RESULT {sum(ok for ok, _n in got)}/{len(got)} passed", flush=True)
    for ok, n in got:
        if not ok:
            print(f"[UITEST] FAIL {n}", flush=True)
    return 0 if got and all(ok for ok, _n in got) else 1


if __name__ == "__main__":
    if "--" in sys.argv:
        k = sys.argv.index("--")
        sys.path.insert(0, REPO)
        sys.path.append(sys.argv[k + 2])
        import bpy
        import numpy as np

        import fresing_render
        fresing_render.register()
        from fresing_render.blender import maker_terrain as MT
        from fresing_render.blender import maker_water as WA
        from fresing_render.blender import moving_water as MW
        from fresing_render.blender import moving_water_bench as B  # noqa: F401 - the cases use it
        inside(sys.argv[k + 1])
    else:
        sys.exit(outside(sys.argv[1:]))
