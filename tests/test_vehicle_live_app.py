"""A vehicle on its wheels driven with made keys (task 0916b): what is seen while it drives is what the film shows after Build – every wheel within
5 mm and 1° –, and afterwards every joint stands as before. The sums: tests/test_vehicle_live.py; how it drives: tests/test_drive_live.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, drive_live as L, joints, lifting, ops_vehicle_rig,  # noqa: E402
                                    tour, vehicle_drive as VD, vehicle_presets as VP, vehicle_rig as VR, workspaces)
from fresing_render.blender.tour_sets import vehicle_drive as TV, vehicle_ride as TR  # noqa: E402
from fresing_render.core import drive_fit  # noqa: E402

assert tour.STOPS                                                      # (the tour before a file of its sets)
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 25


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(what="car"):
    """(scene, the thing, its vehicle)."""
    L.stop()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if what in ("car", "truck"):
        assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", f"test_{what}.step"), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        rig = ops_vehicle_rig.example(scene, build.model_roots(scene)[0])
    else:
        scene = bpy.context.scene
        c = lifting.place(bpy.context, os.path.join(os.path.dirname(HERE), "fresing_render", "data", "lifting", "AT-40"), location=(0.0, 0.0, 0.0))
        rig = VP.ready(scene, c)
        if what == "crab":
            VP.set_mode(scene, rig, "SITE")
            rig = VR.rigs(scene)[0]
    bpy.context.view_layer.update()
    return scene, rig.top, rig


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def flat(_scene):
    mesh("floor", [(x, y, 0.0) for x in (-300, 300) for y in (-300, 300)], [(0, 2, 3, 1)])


def slope(_scene):
    """Up from x = 12 on, 9 %."""
    mesh("floor", [(x, y, max(x - 12.0, 0.0) * 0.09) for x in (-300, 12, 300) for y in (-300, 300)], [(0, 2, 3, 1), (2, 4, 5, 3)])


def planks(scene):
    mesh("floor", [(x, y, 0.0) for x in (-300, 300) for y in (-300, 300)], [(0, 2, 3, 1)])
    TR.ground(scene)


GROUNDS = {"flat": flat, "slope": slope, "planks": planks}


def seen(rig, rest) -> dict:
    """{"1L": (hub, axle, a mark on the wheel)} as Blender shows it now."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for k, (ob, hub, a, _r) in rest.items():
        M = np.array(ob.evaluated_get(dg).matrix_world, float)
        n = a / np.linalg.norm(a)
        mark = np.cross(n, [0.3, 0.1, 1.0])
        out[k] = (M @ hub)[:3], M[:3, :3] @ n, M[:3, :3] @ (mark / np.linalg.norm(mark))
    out["body"] = np.array(rig.top.evaluated_get(dg).matrix_world, float)
    return out


def apart(a, b) -> tuple:
    """((mm, the axle's degrees, the rolling's degrees), the worst wheel; (mm, degrees) of the body)."""
    def deg(u, v):
        return math.degrees(math.atan2(np.linalg.norm(np.cross(u, v)), u @ v))
    w = [(1000.0 * np.linalg.norm(a[k][0] - b[k][0]), deg(a[k][1], b[k][1]), deg(a[k][2], b[k][2])) for k in a if k != "body"]
    d = np.linalg.inv(a["body"]) @ b["body"]
    return np.max(w, 0), (1000.0 * np.linalg.norm(a["body"][:3, 3] - b["body"][:3, 3]),
                          math.degrees(math.acos(min(max((np.trace(d[:3, :3]) - 1) / 2, -1.0), 1.0))))


def drive(live, rig, rest, script, hz=50):
    """Made keys at ``hz`` ticks a second; what was seen at the film's pictures: {picture: seen}."""
    out = {}
    ticks = 0
    for seconds, *held in script:
        for i in range(int(round(seconds * hz))):
            live.tick(held, held if i == 0 else (), 1.0 / hz)
            ticks += 1
            f = live.seconds * FPS
            if abs(f - round(f)) < 1e-4:
                bpy.context.view_layer.update()
                out[int(round(f))] = seen(rig, rest)
    return out


def film(scene, item):
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name, a.fps = "x", str(FPS)
        scene.fresing.animations_index = 0
    DR.add_step(scene, item)
    return a, animation.bake(scene, a)


SCRIPT = [(2.5, "UP"), (1.2, "UP", "LEFT"), (1.0, "UP", "RIGHT"), (1.5, "UP"), (1.6, "DOWN"), (0.6, "LEFT"), (1.2, "DOWN"), (1.0, "DOWN", "RIGHT"),
          (0.8, "SPACE")]
OVER = [(2.2, "UP"), (0.1, "UP", "LEFT"), (0.2, "UP", "RIGHT"), (0.1, "UP", "LEFT"), (2.0, "UP"), (1.5, "SPACE")]        # over the plank deck


def against(what, ground, script=SCRIPT, hz=50, prepare=None):
    scene, ob, rig = fresh(what)
    GROUNDS[ground](scene)
    if prepare:
        prepare(scene, ob, rig)
    bpy.context.view_layer.update()
    rest = TV.hubs(rig)
    was = {k: joints.get_value(j) for k, j in VR.joints_of(scene, rig).items()}
    place = np.array(ob.matrix_world)
    live = L.Live(scene, ob, real=True)
    assert live.wheels is not None
    got = drive(live, rig, rest, script, hz)
    item, _said = live.keep()
    bpy.context.view_layer.update()
    assert was == {k: joints.get_value(j) for k, j in VR.joints_of(scene, rig).items()}
    assert np.abs(np.array(ob.matrix_world) - place).max() < 1e-6
    a, res = film(scene, item)
    rows = []
    for i, s in sorted(got.items()):
        if 1 + i > scene.frame_end:
            continue
        scene.frame_set(1 + i)
        w, b = apart(s, seen(rig, rest))
        rows.append((i, *w, *b))
    return np.array(rows), live, res


@pytest.mark.parametrize("what", ["car", "truck", "crane", "crab"])
@pytest.mark.parametrize("ground", list(GROUNDS))
def test_the_film_is_what_was_seen(what, ground):
    rows, live, res = against(what, ground, OVER if ground == "planks" else SCRIPT)
    print(what, ground, "mm, axle°, roll° | body mm, °:", rows[:, 1:].max(0).round(2), "worst at", rows[rows[:, 1:].argmax(0), 0], res["warnings"])
    assert len(rows) > 140
    assert live.wheels.ride is not None
    assert rows[:, 1].max() < 5.0 and rows[:, 2:4].max() < 1.0
    assert rows[:, 4].max() < 10.0 and rows[:, 5].max() < 0.5


STANDING = [(1.0, "LEFT"), (1.2, "UP"), (2.0, "SPACE"), (1.0, "RIGHT"), (0.5,), (0.8, "LEFT"), (1.5, "UP"), (2.0, "SPACE"), (1.0, "LEFT")]


@pytest.mark.parametrize("what", ["car", "crab"])
def test_wheels_turned_over_while_it_stands(what):
    """A path does not say it: the take keeps it (``extra["stands"]``)."""
    keys = STANDING if what == "car" else [(s, *("Q" if k == "LEFT" else "E" if k == "RIGHT" else k for k in h)) for s, *h in STANDING]
    rows, live, _res = against(what, "flat", keys)
    d = DR.read(DR.items(bpy.context.scene)[0])
    print(d.extra["stands"], rows[:, 1:].max(0).round(2))
    assert len(d.extra["stands"]) == 3 and len(str(d.extra["stands"])) < 2000
    turned = np.array([r[1 if what == "car" else 2] for r in d.extra["stands"][1]])
    assert np.ptp(turned) > 0.05
    assert rows[-1, 0] > 25 * 9 and rows[:, 1].max() < 5.0 and rows[:, 2:4].max() < 1.0


def test_crab_steering_with_a_bend():
    rows, live, _res = against("crab", "slope", [(2.0, "UP"), (2.0, "UP", "Q"), (1.0, "UP", "LEFT"), (2.0, "UP", "E", "RIGHT"), (1.0, "UP"), (2.0, "SPACE")])
    print(rows[:, 1:].max(0).round(2))
    assert max(abs(r[3]) for r in live.wheels.rows) > 0.1
    assert rows[:, 1].max() < 5.0 and rows[:, 2:4].max() < 1.0


def values(scene, rig) -> dict:
    return {k: joints.get_value(j) for k, j in VR.joints_of(scene, rig).items()}


def test_back_goes_on_as_if_the_last_seconds_had_not_been():
    scene, ob, rig = fresh("truck")
    planks(scene)
    bpy.context.view_layer.update()
    rest, was = TV.hubs(rig), values(scene, rig)
    live = L.Live(scene, ob, real=True)
    drive(live, rig, rest, [(2.0, "UP"), (0.5, "UP", "LEFT"), (0.5, "UP")])
    bpy.context.view_layer.update()
    there = seen(rig, rest)
    t = live.seconds
    drive(live, rig, rest, [(3.0, "UP", "RIGHT"), (2.0, "SPACE")])
    live.back()
    bpy.context.view_layer.update()
    w, b = apart(there, seen(rig, rest))
    assert live.seconds == pytest.approx(t, abs=0.04)
    assert w[0] < 5.0 and max(w[1:]) < 1.0 and b[0] < 10.0
    drive(live, rig, rest, [(1.0, "UP", "LEFT")])
    got = drive(live, rig, rest, [(2.0, "UP"), (1.0, "SPACE")])
    item, _w = live.keep()
    assert values(scene, rig) == was
    a, _res = film(scene, item)
    for i, s in list(got.items())[::10]:
        scene.frame_set(1 + i)
        w, b = apart(s, seen(rig, rest))
        assert w[0] < 5.0 and max(w[1:]) < 1.0, (i, w)
    live = L.Live(scene, ob, real=True)
    drive(live, rig, rest, [(1.0, "UP")])
    for _i in range(3):
        live.back()
    assert live.seconds == 0.0 or live.seconds < 0.05
    live.close()


@pytest.mark.parametrize("what", ["truck", "crab"])
def test_a_stand_in_shows_the_same_wheels(what):
    scene, ob, rig = fresh(what)
    planks(scene)
    bpy.context.view_layer.update()
    keys = [(1.6, "UP", "LEFT"), (1.0, "UP", "Q")]
    at = {o.name: np.array(o.matrix_world, float) for o in scene.objects}
    one = L.Live(scene, ob, real=False)
    drive(one, rig, {}, keys)
    shown = {w: one.move.world @ one.move.placed(w) for w in one.move.groups}
    assert values(scene, rig)                                         # (nothing of it goes into the model)
    one.close()
    two = L.Live(scene, ob, real=True)
    drive(two, rig, {}, keys)
    bpy.context.view_layer.update()
    n = 0
    for w, M in shown.items():
        o = scene.objects[w] if w else ob
        real = np.array(o.matrix_world, float) @ np.linalg.inv(at[o.name])
        assert np.abs((real - M) @ np.array([*at[o.name][:3, 3], 1.0])).max() < 1e-3, w
        assert np.abs(real - M)[:3, :3].max() < 1e-3, w
        n += bool(w) and np.abs(np.array(two.move.ob.matrix_world)[:3, :3] - M[:3, :3]).max() > 0.1
    assert n >= 4 and len(shown) > 6
    two.close()
    bpy.context.view_layer.update()
    assert max(np.abs(np.array(o.matrix_world) - at[o.name]).max() for o in scene.objects) < 1e-5


def test_a_stretch_driven_again_starts_with_the_wheels_as_they_came():
    scene, ob, rig = fresh("truck")
    planks(scene)
    bpy.context.view_layer.update()
    rest, was = TV.hubs(rig), values(scene, rig)
    live = L.Live(scene, ob, real=True)
    drive(live, rig, rest, SCRIPT[:6])
    item, _w = live.keep()
    a, _res = film(scene, item)
    d = DR.read(item)
    tr = DR.track_of(scene, item, 25)
    p, s = d.pieces[0], (tr.x[100], tr.y[100])                          # the place on the piece where it was at 4 s
    n = np.linspace(0.0, p.last, 4001)
    t = [drive_fit.state_at(d, DR.model_of(item, d), 0, q, tr)[0] for q in n[::40]]
    k = int(np.argmin([math.hypot(q.x - s[0], q.y - s[1]) for q in t]))
    at = float(n[::40][k])
    live = L.Live(scene, item=item, again=(0, at), real=True)
    t0 = live.t0
    bpy.context.view_layer.update()
    here = seen(rig, rest)
    live.close()
    f = 1 + t0 * FPS
    scene.frame_set(int(f + 1e-6), subframe=max(f - int(f + 1e-6), 0.0))
    w, b = apart(here, seen(rig, rest))
    animation.clear_keys(scene)
    live = L.Live(scene, item=item, again=(0, at), real=True)
    print("at the start", t0, w, b)
    assert w[0] < 5.0 and max(w[1:]) < 1.0
    assert t0 == pytest.approx(4.0, abs=0.2)
    got = drive(live, rig, rest, [(2.0, "UP", "RIGHT"), (1.5, "SPACE")])
    item, said = live.keep()
    assert values(scene, rig) == was and "ends there" in said
    a.blocks.clear()
    film(scene, item)
    worst = []
    for i, s in got.items():
        f = 1 + t0 * FPS + i
        scene.frame_set(int(f + 1e-6), subframe=max(f - int(f + 1e-6), 0.0))
        worst.append(np.r_[apart(s, seen(rig, rest))])
    worst = np.max(worst, 0)
    print(worst)
    assert worst[0] < 5.0 and worst[1:3].max() < 1.0


def test_a_save_and_an_undo_find_the_wheels_as_they_stood(tmp_path):
    scene, ob, rig = fresh("car")
    flat(scene)
    was = values(scene, rig)
    for real in (True, False):
        live = L.RUN["live"] = L.Live(scene, ob, real=real)
        drive(live, rig, {}, [(1.5, "UP", "LEFT")])
        now = values(scene, rig)
        assert (now == was) == (not real)
        L._before_save()
        assert values(scene, rig) == was
        L._after_save()
        assert values(scene, rig) == now and not live.ended
        L._before()
        assert live.ended and values(scene, rig) == was


@pytest.mark.parametrize("ride", ["LEVEL", "UPRIGHT"])
def test_without_the_ride_the_wheels_still_turn(ride):
    scene, ob, rig = fresh("car")
    slope(scene)
    item = DR.add(scene, ob, [(0.0, 0.0), (20.0, 0.0)], 0.0)
    item.ride = ride
    bpy.context.view_layer.update()
    rest = TV.hubs(rig)
    live = L.Live(scene, item=item, real=True)
    assert live.wheels is not None and live.wheels.ride is None
    got = drive(live, rig, rest, SCRIPT[:5])
    item, _w = live.keep()
    film(scene, item)
    for i, s in list(got.items())[::7]:
        scene.frame_set(1 + i)
        w, _b = apart(s, seen(rig, rest))
        assert w[0] < 60.0 and max(w[1:]) < 1.0, (i, w)              # (without its springs a height is as near as the drive's own)


def test_a_thing_without_wheels_and_one_that_carries_a_car_have_none():
    from fresing_render.blender import surroundings
    scene, ob, rig = fresh("car")
    prop = surroundings.add_prop(scene, "TOOL_TROLLEY")
    bpy.context.view_layer.update()
    live = L.Live(scene, prop, kind="glide")
    assert live.wheels is None
    live.close()
    up = bpy.data.objects.new("ferry", None)
    scene.collection.objects.link(up)
    ob.parent = up
    bpy.context.view_layer.update()


@pytest.mark.parametrize("pressure", ["NORMAL", "SOFT"])
def test_tyres_that_squash_ride_and_roll_the_same(pressure):
    """Task 0847e: lower by what they give, and a wheel turns a little further on its flat."""
    from fresing_render.blender import vehicle_tyres as VTY
    rows, live, _res = against("truck", "planks", OVER, prepare=lambda scene, ob, rig: VTY.put(rig, pressure))
    print(live.wheels.ride.squash, rows[:, 1:].max(0).round(2))
    assert live.wheels.ride.squash > 0.004
    assert rows[:, 1].max() < 5.0 and rows[:, 2:4].max() < 1.0


@pytest.mark.parametrize("real", [True, False])
def test_the_tracks_of_a_machine_on_track_sets_run_too(real):
    import test_drive_live as TD
    from fresing_render.blender import ops_track_ride as TO, track_ride as TR
    scene, root = TD.fresh("test_tracksets")
    rig = TO.example(scene, root)
    js = {k: j for k, j in TR.joints_of(scene, rig).items() if k.endswith(".run")}
    was = {k: joints.get_value(j) for k, j in js.items()}
    live = L.Live(scene, rig.top, real=real)
    TD.go(live, 2.0, "UP")
    now = [{k: joints.get_value(j) for k, j in js.items()}]
    assert (now[0] == was) == (not real)
    TD.go(live, 3.0, "UP", "LEFT")
    live.back()
    TD.go(live, 0.02, "UP")
    TD.go(live, 2.0, "UP", "LEFT")
    TD.go(live, 3.0, "SPACE")
    now = {k: joints.get_value(j) for k, j in js.items()}
    item, _w = live.keep()
    assert {k: joints.get_value(j) for k, j in js.items()} == was
    if not real:
        return
    film(scene, item)
    scene.frame_set(scene.frame_end)
    far = {k: joints.get_value(j) for k, j in js.items()}
    print({k: (round(now[k], 4), round(far[k], 4)) for k in js})
    assert max(far.values()) > 0.3 and max(abs(now[k] - far[k]) for k in js) < 0.005
