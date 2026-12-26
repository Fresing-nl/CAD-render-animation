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
                                    vehicle_drive as VD, vehicle_presets as VP, vehicle_rig as VR, workspaces)
from fresing_render.blender.tour_sets import vehicle_drive as TV, vehicle_ride as TR  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402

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
