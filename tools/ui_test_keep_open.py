"""Real-app test, task 0927: Keep open – ten vehicles, ten parts and ten props with the mouse, one opening of the window each, one undo step
each; another picture in the open window changes what hangs on the mouse; Ctrl+Z takes the last one back and the placing goes on; Esc stops, a
second Esc closes the window; each next vehicle another one; people, ready-made screens and stickers; beside many
objects the clicks wait until the mouse rests; the tick off = as before.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_keep_open.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_keep_open)."""

META = {
    "key": "keepopen",
    "secs": 243,  # estimate from run 52402744710, piece r29 less its other tests
    "checks": 41,
    "run": "app",
    "about": ("Real app: Keep open – ten vehicles, ten parts and ten props with one opening of the window each, one Ctrl+Z each, another "
              "picture while it hangs on the mouse, Esc twice, the tick off (ui_test_keep_open.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_keep_open"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_keep_open.log"), "w", encoding="utf-8")
RESULTS = []
S = {"xy": (0, 0)}
N = 10


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def K():
    return mod("blender.keep_open")


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return view()[0].scene


def ev(t, value, xy, **kw):
    view()[0].event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", **kw):
    ev(t, "PRESS", S["xy"], **({"unicode": char} if char else {}), **kw)
    ev(t, "RELEASE", S["xy"], **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def tap():
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])


def undo(**kw):
    key("Z", "z", ctrl=True, **kw)


def px(p):
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def look(at, direction, distance):
    from mathutils import Vector
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = at
    r3.view_rotation = Vector(direction).to_track_quat("-Z", "Y")
    r3.view_distance = distance


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def undo_point():
    with override():
        bpy.ops.ed.undo_push(message="Ready")


def cars():
    return [o for o in scene().objects if "fr_vehicle" in o]


def parts():
    return mod("blender.parts").roots(scene())


def props():
    return mod("blender.surroundings").props(scene())


def people():
    return mod("blender.people").people(scene())


def car_hold():
    return mod("blender.vehicle_hold").RUNNING["hold"]


def part_hold():
    return mod("blender.ops_parts").RUNNING["hold"]


def until(what, ready, end=ui_wait.END):
    """``yield from until(…)``: wait for the thing itself."""
    while ui_wait.more(what, ready, end=end):
        yield ui_wait.AGAIN


def rows(n, x0, y0, dx, dy):
    """Places in two rows on the floor."""
    return [(x0 + dx * (i % 5), y0 + dy * (i // 5), 0.0) for i in range(n)]


def place_many(what, hold, things, spots, on_spot, end=20.0):
    """A click at every spot: each puts one down and the next hangs on the mouse."""
    took, start = [], len(things())
    for i, p in enumerate(spots):
        yield from until(f"{what} {i + 1} on the mouse", lambda: hold() is not None and K().running() != "", end)
        move(px(p))
        yield from until(f"{what} {i + 1} at its spot", lambda: hold() is not None and on_spot(hold()))
        yield .1
        tap()
        yield from until(f"{what} {i + 1} put down", lambda: len(things()) == start + i + 1 and hold() is not None, end)
        took.append(K().S["took"])
    S["took " + what] = took


def undo_many(what, things, back_to):
    n = len(things())
    steps = 0
    while len(things()) > back_to and steps < n + 3:
        was = len(things())
        undo()
        steps += 1
        yield from until(f"{what}: undo {steps}", lambda: len(things()) < was)
        if len(things()) >= was:
            break
        yield .25
    S["undo " + what] = (n - back_to, steps)


def shut(which, hold):
    """Esc ends the placing, the second closes the window."""
    key("ESC")
    yield from until("the placing over", lambda: hold() is None and K().running() == "")
    yield .3
    check(f"Esc ends the placing, the window stays ({which})", hold() is None and len(K().windows(which)) == 1)
    key("ESC")
    yield from until("the window closed", lambda: not K().windows(which))
    check("a second Esc closes the window", not K().windows(which))
    yield .5


def press_place():
    w = K().windows(K().VEHICLES)[0]
    area = w.screen.areas[0]
    with bpy.context.temp_override(window=w, area=area, region=next(r for r in area.regions if r.type == "TOOLS")):
        bpy.ops.fresing.form_ok(form=K().VEHICLES)


def pick(key_):
    """The Use button of the Assets window, pressed in it."""
    w = K().windows(K().ASSETS)[0]
    area = w.screen.areas[0]
    with bpy.context.temp_override(window=w, area=area, region=next(r for r in area.regions if r.type == "TOOLS")):
        if ":prop:" in key_:
            bpy.ops.fresing.asset_use("INVOKE_DEFAULT", True, key=key_)
        else:
            bpy.ops.fresing.part_use("INVOKE_DEFAULT", key=key_)


def near(p):
    return lambda h: h.at is not None and math.dist(h.at[:2], p[:2]) < .3


def script():
    prefs = mod("blender.prefs").get()
    S["was"] = prefs.keep_placing
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    region = view()[2]
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    yield .4
    ev("ESC", "RELEASE", S["xy"])
    mod("blender.workspaces").switch(scene(), "All functions")
    mod("blender.panels").show_only(["FRESING_PT_road_vehicles"])
    prefs.keep_placing = True
    look((10, 6, 0), (-0.3, 0.8, -0.75), 62.0)
    yield 1.0
    undo_point()

    # ---- vehicles
    with override():
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT")
    yield from until("the vehicles' window", lambda: bool(K().windows(K().VEHICLES)))
    bpy.ops.fresing.veh_pick(design="truck_town")
    yield 2.0
    press_place()
    spots = rows(N, -14, -4, 11, 12)
    yield from until("a vehicle on the mouse", lambda: car_hold() is not None)
    check("the window stays open and the vehicle hangs on the mouse", len(K().windows(K().VEHICLES)) == 1 and car_hold() is not None)
    yield from place_many("vehicle", car_hold, cars, spots, lambda h: h.at is not None, 150.0)
    grab("1_ten_vehicles.png")
    check("ten vehicles with one opening of the window", len(cars()) == N and len(K().windows(K().VEHICLES)) == 1, f"{len(cars())}")
    log("next on the mouse after, s:", [round(t, 2) for t in S["took vehicle"]])
    # another choice in the open window
    was = car_hold().sp["design"]
    other = next(d.id for d in mod("core.vehicles.page").designs(O().page().group) if d.id != was)
    bpy.ops.fresing.veh_pick(design=other)
    yield .3
    check("another picture changes what hangs on the mouse", car_hold() is not None and car_hold().sp["design"] == other, other)
    bpy.ops.fresing.veh_pick(design=was)
    yield .3
    undo()
    yield from until("the last one back", lambda: len(cars()) == N - 1 and car_hold() is not None)
    check("Ctrl+Z takes the last one back and the placing goes on", len(cars()) == N - 1 and car_hold() is not None)
    undo(shift=True)
    yield from until("the last one again", lambda: len(cars()) == N and car_hold() is not None)
    check("Ctrl+Shift+Z brings it back, the placing goes on", len(cars()) == N and car_hold() is not None)
    yield from undo_many("vehicle", cars, 0)
    check("ten vehicles are ten undo steps", S["undo vehicle"] == (N, N), str(S["undo vehicle"]))
    yield from until("still one on the mouse", lambda: car_hold() is not None)
    yield .3
    undo()
    yield from until("the placing over", lambda: car_hold() is None)
    yield .5
    check("one more Ctrl+Z, with none of them left, ends the placing", car_hold() is None and K().running() == "")
    # each next one another one, what is locked stays
    bpy.context.window_manager.fr_v_next_random = True
    bpy.ops.fresing.veh_lock(name="design")
    press_place()
    yield from until("a vehicle on the mouse", lambda: car_hold() is not None)
    seen = [str(sorted(car_hold().sp.items(), key=str))]
    move(px(spots[0]))
    yield .4
    tap()
    yield from until("the next one", lambda: len(cars()) == 1 and car_hold() is not None, 150.0)
    seen.append(str(sorted(car_hold().sp.items(), key=str)))
    check("with the tick each next one is another one, what is locked stays", seen[0] != seen[1] and car_hold().sp["design"] == was)
    bpy.context.window_manager.fr_v_next_random = False
    bpy.ops.fresing.veh_lock(name="design")
    yield from shut(K().VEHICLES, car_hold)
    undo()
    yield from until("no vehicle", lambda: not cars())

    # ---- parts
    look((1.2, .5, 0), (-0.3, 0.8, -0.75), 6.0)
    with override():
        bpy.ops.fresing.materials(tab="PARTS")
    yield from until("the Assets window", lambda: bool(K().windows(K().ASSETS)))
    yield .8
    pick("fresing:part:bolt")
    spots = rows(N, 0, 0, .6, .8)
    yield from until("a part on the mouse", lambda: part_hold() is not None)
    check("the Assets window stays and the part hangs on the mouse", len(K().windows(K().ASSETS)) == 1)
    for c, t in (("M", "M"), ("3", "THREE"), ("0", "ZERO")):
        key(t, c)
    key("RET")
    yield .3
    yield from place_many("part", part_hold, parts, spots, lambda h: h.spot is not None)
    grab("2_ten_parts.png")
    P = mod("blender.parts")
    check("ten parts with one opening of the window", len(parts()) == N and len(K().windows(K().ASSETS)) == 1, f"{len(parts())}")
    check("every one has the size typed for the first", {P.settings(r)["d"] for r in parts()} == {30}, str({P.settings(r)["d"] for r in parts()}))
    log("next on the mouse after, s:", [round(t, 2) for t in S["took part"]])
    pick("fresing:part:wheel")
    yield from until("the wheel on the mouse", lambda: part_hold() is not None and part_hold().kind.id == "wheel")
    check("another part picked in the window hangs on the mouse", part_hold() is not None and part_hold().kind.id == "wheel")
    pick("fresing:part:bolt")
    yield from until("the bolt on the mouse", lambda: part_hold() is not None and part_hold().kind.id == "bolt")
    yield from undo_many("part", parts, 0)
    check("ten parts are ten undo steps", S["undo part"] == (N, N), str(S["undo part"]))

    # ---- props, in the same window
    look((5, 3, 0), (-0.3, 0.8, -0.75), 22.0)
    pick("fresing:prop:PALLET")
    spots = rows(N, 0, 0, 2.4, 4)
    yield from until("a prop on the mouse", lambda: car_hold() is not None)
    yield from place_many("prop", car_hold, props, spots, lambda h: h.at is not None)
    grab("3_ten_props.png")
    at = [tuple(o.matrix_world.translation) for o in props()]
    check("ten props with one opening of the window", len(at) == N and len(K().windows(K().ASSETS)) == 1, f"{len(at)}")
    check("each stands where it was clicked", all(min(math.dist(p[:2], a[:2]) for a in at) < .15 for p in spots), str(at[:3]))
    log("next on the mouse after, s:", [round(t, 2) for t in S["took prop"]])
    pick("fresing:part:bolt")
    yield from until("a part in place of the prop", lambda: part_hold() is not None and car_hold() is None)
    check("a part picked while a prop hangs there takes its place", part_hold() is not None and car_hold() is None)
    pick("fresing:prop:PALLET")
    yield from until("the prop again", lambda: part_hold() is None and car_hold() is not None)
    yield from undo_many("prop", props, 0)
    check("ten props are ten undo steps", S["undo prop"] == (N, N), str(S["undo prop"]))
    yield from until("still a prop on the mouse", lambda: car_hold() is not None)
    yield from shut(K().ASSETS, car_hold)

    # ---- from a panel: people, ready-made screens
    with override():
        bpy.ops.fresing.person_add("INVOKE_DEFAULT")
    for i, p in enumerate(spots[:3]):
        yield from until("a person asked for", lambda: K().running() == "fresing.person_add")
        move(px(p))
        yield .2
        tap()
        yield from until("a person", lambda: len(people()) == i + 1)
    yield from until("the next person", lambda: K().running() == "fresing.person_add")
    check("three people with one press of Add person", len(people()) == 3 and K().running() == "fresing.person_add")
    undo()
    yield from until("one person less", lambda: len(people()) == 2 and K().running() != "")
    check("Ctrl+Z takes one person back, the next one can be clicked", len(people()) == 2 and K().running() == "fresing.person_add")
    key("ESC")
    yield from until("nothing asked for", lambda: K().running() == "")
    models = mod("blender.screen_models")

    def screens():
        return [o for o in scene().objects if models.is_model(o)]
    with override():
        bpy.ops.fresing.screen_ready_add("INVOKE_DEFAULT", what="MONITOR", style="TV")
    for i, p in enumerate(spots[5:7]):
        yield from until("a screen asked for", lambda: K().running() == "fresing.screen_ready_add")
        move(px(p))
        yield .2
        tap()
        yield from until("a screen", lambda: len(screens()) == i + 1)
    yield from until("the next screen", lambda: K().running() == "fresing.screen_ready_add")
    check("two screens with one press", len(screens()) == 2 and K().running() == "fresing.screen_ready_add")
    key("ESC")
    yield from until("nothing asked for", lambda: K().running() == "")
    check("Esc ends it", K().running() == "")

    # ---- beside many objects (here: "many" = any): clicked at once, written when the mouse rests
    k, was_big = K(), K().BIG[0]
    k.BIG[0] = 0
    for name, hold, things, start in (
            ("vehicle", car_hold, cars, lambda: k.start("fresing.veh_place")),
            ("part", part_hold, parts, lambda: k.start("fresing.part_add", kind="bolt", file="")),
            ("prop", car_hold, props, lambda: k.start("fresing.prop_put", key="fresing:prop:PALLET"))):
        n = len(things())
        start()
        yield from until(f"a {name} on the mouse", lambda: hold() is not None)
        for i, p in enumerate(spots[:4]):
            move(px((p[0], p[1] + 8, 0)))
            yield .15
            tap()
            yield .1
        waited, there = len(k.Q), len(things()) - n
        if name == "vehicle":
            grab("4_waiting.png")
        undo()
        yield .15
        left = len(k.Q)
        check(f"many objects, {name}: four clicks wait, Ctrl+Z takes the last one back", (waited, there, left, len(things()) - n) == (4, 0, 3, 0) and hold() is not None,
              str((waited, there, left, len(things()) - n)))
        yield from until("they are written", lambda: not k.Q)
        yield .3
        check(f"many objects, {name}: the mouse rests and they are in the project", len(things()) == n + 3 and hold() is not None, str(len(things()) - n))
        yield from undo_many(name, things, n)
        check(f"many objects, {name}: one undo step each", S["undo " + name] == (3, 3), str(S["undo " + name]))
        yield from until(f"a {name} on the mouse again", lambda: hold() is not None)
        move(px((spots[0][0], spots[0][1] + 8, 0)))
        yield .15
        tap()
        yield .1
        key("ESC")
        yield from until("Esc writes what waits", lambda: not k.Q and hold() is None)
        check(f"many objects, {name}: Esc writes what waits", len(things()) == n + 1 and hold() is None, str(len(things()) - n))
        yield .3
    k.BIG[0] = was_big

    # ---- stickers: on a part of the model
    with override():
        bpy.ops.mesh.primitive_cube_add(size=2, location=(spots[0][0], spots[0][1], 1))
    box, d = bpy.context.object, scene().fresing_decal
    box[mod("blender.build").PROP_KIND] = "part"
    scene().fresing.model_count = 1
    d.kind, d.text = "TEXT", "A1"
    undo_point()

    def stickers():
        return [o for o in scene().objects if mod("blender.decals").is_decal(o)]
    with override():
        bpy.ops.fresing.decal_add("INVOKE_DEFAULT")
    for i, (dx, dy) in enumerate(((-.5, -.5), (.5, .5))):
        yield from until("a sticker asked for", lambda: K().running() == "fresing.decal_add")
        move(px((spots[0][0] + dx, spots[0][1] + dy, 2)))
        yield .3
        tap()
        yield from until("a sticker", lambda: len(stickers()) == i + 1)
    yield from until("the next sticker", lambda: K().running() == "fresing.decal_add")
    check("two stickers with one press of Add decal", len(stickers()) == 2 and K().running() == "fresing.decal_add", str(len(stickers())))
    key("ESC")
    yield from until("nothing asked for", lambda: K().running() == "")

    # ---- the tick off: as before
    prefs.keep_placing = False
    with override():
        bpy.ops.fresing.materials(tab="PARTS")
    yield from until("the Assets window", lambda: bool(K().windows(K().ASSETS)))
    yield .8
    pick("fresing:part:bolt")
    yield from until("the window closed, the part on the mouse", lambda: not K().windows(K().ASSETS) and part_hold() is not None)
    check("the tick off: the window closes, the part hangs on the mouse", not K().windows(K().ASSETS) and part_hold() is not None)
    move(px((1, 1, 0)))
    yield .4
    n = len(parts())
    tap()
    yield from until("the part put down", lambda: len(parts()) == n + 1)
    yield 1.0
    check("… and one click is one part, done", part_hold() is None and K().running() == "" and len(parts()) == n + 1)
    # the Client view
    prefs.keep_placing = True
    mod("blender.lock").ON[0] = True
    check("the Client view: Keep open does not count", not K().on())
    mod("blender.lock").ON[0] = False


def O():
    return mod("blender.ops_vehicles")


_g = [None]


def driver():
    try:
        if _g[0] is None:
            _g[0] = script()
        return next(_g[0])
    except StopIteration:
        pass
    except Exception:
        log("ERROR", traceback.format_exc())
        check("the script ran to its end", False, "exception")
    p = mod("blender.prefs").get()
    p.keep_placing = S.get("was", False)
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
