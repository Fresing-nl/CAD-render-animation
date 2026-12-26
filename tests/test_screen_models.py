"""Task 0579e: ready-made screens in real Blender (bpy as a module) – made from their choices, rebuilt in place, the
screens on them are ordinary screens, kept through Save / Open and a model update, a click puts one, the sorting
leaves them, removing one takes its screens, the cost on a big file."""

import os
import time

import numpy as np
import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, ops_import, ops_screen_models, screen_models as SM, screens  # noqa: E402
from fresing_render.core import screen_models as core  # noqa: E402
from fresing_render.core import screens as S  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
DECALS_B = os.path.join(HERE, "data", "test_decals_b.step")
TIMES: dict = {}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []
    print("\n0579e times:", {k: round(v * 1000, 1) for k, v in TIMES.items()}, "ms")


def fresh(path=DECALS_A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def faces_of(ob) -> int:
    return len(ob.data.polygons)


def test_each_kind_is_made_with_its_screens_and_names():
    sc = fresh()
    made = {}
    for style in S.KINDS:
        made[style] = SM.add(sc, core.Choices(style=style, diagonal_in=S.default_size(style),
                                              aspect=S.DEFAULT_ASPECT[style]))
    desk = SM.add(sc, core.Choices(what=core.DESK, monitors=3))
    wall = SM.add(sc, core.Choices(what=core.WALL, cols=3, rows=3, diagonal_in=55, mount=core.FLAT))
    for ob in list(made.values()) + [desk, wall]:
        assert SM.is_model(ob) and ob[build.PROP_KIND] == "part" and ob.users_collection[0].name == SM.COLLECTION
        assert ob.data[SM.MESH_KEY] == SM.choices_of(ob).key()
        assert all(not it.lost for it in ob.fresing_screens)
        assert len(screens.objects_of(ob.fresing_screens[0])) == 1         # its picture is shown
    assert [len(o.fresing_screens) for o in made.values()] == [1] * 5
    assert len(desk.fresing_screens) == 4 and len(wall.fresing_screens) == 1
    assert made[S.DESKTOP][build.PROP_NAME] == "Desktop monitor 24″ · 610 mm"
    assert made[S.DESKTOP].name == "Desktop monitor 24″"
    assert wall.name == "Video wall 3×3"
    uids = [o[build.PROP_UID] for o in SM.models(sc)]
    assert len(set(uids)) == 7
    # the sorting leaves them (as the app's other own parts)
    assert not any(SM.is_model(o) for o in logic.sortable_parts(sc))


def test_a_new_size_is_made_again_in_place_and_keeps_the_video():
    sc = fresh()
    M = Matrix.Translation((1.0, 2.0, 0.5))
    ob = SM.add(sc, core.Choices(style=S.HMI, diagonal_in=10, mount=core.FLAT), M)
    it = ob.fresing_screens[0]
    screens.set_video(it, screens.test_video())
    key = it.key
    w0 = ob.dimensions.x
    t = time.perf_counter()
    ob.fresing_screen_model.size = "21"
    TIMES["resize"] = time.perf_counter() - t
    it = ob.fresing_screens[0]
    assert it.key == key and screens.video_path(it)                      # the same screen, its video kept
    assert ob.fresing_screen_model.diagonal == pytest.approx(21.0)
    assert ob[build.PROP_NAME] == "HMI touch panel 21″ · 533 mm" and ob.name == "HMI touch panel 21″"
    bpy.context.view_layer.update()
    assert ob.dimensions.x > 1.8 * w0
    assert tuple(ob.matrix_world.translation) == pytest.approx((1.0, 2.0, 0.5))
    ob.fresing_screen_model.size = "400 mm"
    assert ob.fresing_screen_model.diagonal == pytest.approx(400 / 25.4, abs=1e-4)
    ob.fresing_screen_model.size = "rubbish"                             # refused: nothing changes
    assert ob.fresing_screen_model.diagonal == pytest.approx(400 / 25.4, abs=1e-4)
    # a renamed one keeps the user's name
    ob.name = "Line 3 HMI"
    ob.fresing_screen_model.size = "12"
    assert ob.name == "Line 3 HMI"


def test_turns_aspect_and_the_wall_one_picture_or_one_per_screen():
    sc = fresh()
    ob = SM.add(sc, core.Choices(style=S.PENDANT, diagonal_in=10, mount=core.FLAT))
    SM.turn(ob)
    assert ob.fresing_screen_model.turns == 1
    r = ob.fresing_screens[0].rect
    assert r[3] - r[1] > r[2] - r[0]                                      # portrait, the picture upright
    ob.fresing_screen_model.aspect = "W4_3"
    r = ob.fresing_screens[0].rect
    assert (r[3] - r[1]) / (r[2] - r[0]) == pytest.approx(4 / 3, rel=1e-3)
    stand = SM.add(sc, core.Choices(style=S.DESKTOP), Matrix.Identity(4))
    SM.turn(stand)                                                        # on its stand: it faces another way
    assert tuple(stand.matrix_world.to_3x3() @ Vector((0, -1, 0))) == pytest.approx((1, 0, 0), abs=1e-6)
    wall = SM.add(sc, core.Choices(what=core.WALL, cols=2, rows=2, diagonal_in=32, mount=core.FLAT))
    k0 = wall.fresing_screens[0].key
    wall.fresing_screen_model.one_picture = False
    assert len(wall.fresing_screens) == 4 and wall.fresing_screens[0].key == k0
    wall.fresing_screen_model.cols = 3
    assert len(wall.fresing_screens) == 6
    wall.fresing_screen_model.one_picture = True
    assert len(wall.fresing_screens) == 1 and wall.fresing_screens[0].key == k0


def test_save_open_keeps_them_and_a_stale_mesh_is_made_again(tmp_path):
    sc = fresh()
    ob = SM.add(sc, core.Choices(what=core.DESK, monitors=2))
    screens.set_video(ob.fresing_screens[1], screens.test_video())
    n_faces = faces_of(ob)
    ob.data[SM.MESH_KEY] = "v0|old"                                       # as if an older maker made it
    ob.data.clear_geometry()
    blend = str(tmp_path / "desk.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    (ob,) = SM.models(bpy.context.scene)
    assert faces_of(ob) == n_faces and ob.data[SM.MESH_KEY] == SM.choices_of(ob).key()
    assert len(ob.fresing_screens) == 3 and screens.video_path(ob.fresing_screens[1])
    assert len(screens.objects_of(ob.fresing_screens[1])) == 1


def test_a_model_update_leaves_them_as_they_are():
    sc = fresh()
    ob = SM.add(sc, core.Choices(style=S.TV, diagonal_in=43), Matrix.Translation((2.0, 0, 0)))
    name, key = ob.name, ob.fresing_screens[0].key
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=DECALS_B, quality="draft", update_root=root.name) == {"FINISHED"}
    ob = bpy.data.objects[name]
    assert SM.is_model(ob) and ob.fresing_screens[0].key == key and not ob.fresing_screens[0].lost
    assert tuple(ob.matrix_world.translation) == pytest.approx((2.0, 0, 0))
    assert len(screens.objects_of(ob.fresing_screens[0])) == 1


def test_a_click_puts_one_and_a_second_click_moves_it():
    sc = fresh()
    ctx = bpy.context
    msg = ops_screen_models.click(ctx, ((0.3, 0.2, 0.0), (0, 0, 1), (0, 1, -1)), "MONITOR", S.STATUS)
    (ob,) = SM.models(sc)
    assert msg and ob.fresing_screen_model.mount == "STAND" and ob.fresing_screen_model.style == S.STATUS
    assert tuple(ob.matrix_world.translation) == pytest.approx((0.3, 0.2, 0.0))
    # on a wall (a face looking along -y): flat, its picture looking along the face's normal
    ops_screen_models.click(ctx, ((0.0, -1.0, 1.2), (0, -1, 0), (0, 1, 0)), "MONITOR", S.HMI)
    hmi = next(o for o in SM.models(sc) if o.fresing_screen_model.style == S.HMI)
    assert hmi.fresing_screen_model.mount == "FLAT"
    it = hmi.fresing_screens[0]
    n = hmi.matrix_world.to_3x3() @ Vector(it.normal)
    assert tuple(n) == pytest.approx((0, -1, 0), abs=1e-6)
    ops_screen_models.click(ctx, ((1.0, 1.0, 0.0), (0, 0, 1), (0, 1, -1)), "MONITOR", S.STATUS, name=ob.name)
    assert len(SM.models(sc)) == 2 and tuple(ob.matrix_world.translation) == pytest.approx((1.0, 1.0, 0.0))


def test_removing_its_screen_removes_it_and_nothing_else():
    sc = fresh()
    ob = SM.add(sc, core.Choices(what=core.WALL, cols=2, rows=2, one_picture=False, mount=core.FLAT))
    other = SM.add(sc, core.Choices(style=S.HMI))
    parts = len(list(build.iter_parts(sc)))
    screens.remove(ob.fresing_screens[2])
    assert SM.models(sc) == [other] and len(other.fresing_screens) == 1
    assert len(list(build.iter_parts(sc))) == parts - 1


def test_adding_and_resizing_on_a_big_file_touches_only_its_own():
    """On a file with 20,000 parts: adding and resizing a ready-made screen costs little and changes only its own."""
    sc = fresh()
    box = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "BOX")
    col = box.users_collection[0]
    many = []
    for i in range(20000):
        o = box.copy()
        o.location.x += 0.2 * (i % 150)
        o.location.y += 0.2 * (i // 150)
        col.objects.link(o)
        many.append(o)
    bpy.context.view_layer.update()
    before = {o.name: o.data.name for o in many[::97]}
    t = steady.start(steady.own_cpu)                      # task 0745b: this thread's processor time, on the yardstick (the three that are checked)
    ob = SM.add(sc, core.Choices(style=S.HMI, diagonal_in=15.6, mount=core.FLAT))
    TIMES["add (20000 parts)"] = add = steady.since(t)
    t = steady.start(steady.own_cpu)
    SM.add(sc, core.Choices(what=core.WALL, cols=3, rows=3, mount=core.FLAT))
    TIMES["add a second (20000 parts)"] = second = steady.since(t)      # the standby text's font read once
    t = steady.start(steady.own_cpu)
    ob.fresing_screen_model.size = "21"
    TIMES["resize (20000 parts)"] = size = steady.since(t)
    t = time.perf_counter()
    bpy.context.view_layer.update()
    TIMES["update after (20000 parts)"] = time.perf_counter() - t
    assert {o.name: o.data.name for o in many[::97]} == before
    assert add < 4.0 and second < 2.0 and size < 2.0, (add, second, size)
