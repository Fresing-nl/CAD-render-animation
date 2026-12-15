"""Task 0469: "what this joint moves" looks no part up by name at a redraw; the merged batch's points, renames, undo.

Uses the luffer test model of tests/test_cylinder_parts.py (revision C)."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import joint_show, joints  # noqa: E402

HERE = os.path.dirname(__file__)
LUFFER_C = os.path.join(HERE, "data", "test_cylinder_c.step")
P0 = Vector((0.3, 0.6, 1.8))
Y = Vector((0, 1, 0))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def shown(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=LUFFER_C, quality="draft") == {"FINISHED"}
    from fresing_render.blender import build
    arm = next(o for o in sc.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    joints.create(sc, "ROTATE", [arm], P0, Y, name="Luff")
    sc.fresing.joints_index = 0
    yield sc
    joint_show.clear()


class _Counting:
    """``bpy`` with ``data.objects.get`` counted."""

    def __init__(self):
        self.gets = 0
        outer = self

        class Objects:
            def __getattr__(self, k):
                return getattr(bpy.data.objects, k)

            def get(self, name, *a):
                outer.gets += 1
                return bpy.data.objects.get(name, *a)

            def __iter__(self):
                return iter(bpy.data.objects)

            def __len__(self):
                return len(bpy.data.objects)

        class Data:
            objects = Objects()

            def __getattr__(self, k):
                return getattr(bpy.data, k)

        self.data = Data()

    def __getattr__(self, k):
        return getattr(bpy, k)


def test_a_redraw_looks_no_part_up_by_name(shown, monkeypatch):
    counting = _Counting()
    monkeypatch.setattr(joint_show, "bpy", counting)
    scans = joint_show.NAME_SCANS[0]
    for _ in range(5):                                           # what a redraw asks for
        assert joint_show._arrow() is not None
        assert joint_show.hidden_count(shown, shown.fresing.joints["Luff"]) == 0
        assert joint_show.active()["main"]
    assert counting.gets == 0 and joint_show.NAME_SCANS[0] == scans


def test_the_arrow_size_is_worked_out_once(shown, monkeypatch):
    calls = []
    real = joint_show.build.world_bounds
    monkeypatch.setattr(joint_show.build, "world_bounds", lambda o: calls.append(1) or real(o))
    for _ in range(4):
        joint_show._arrow()
    assert len(calls) <= 1


def test_a_renamed_part_is_still_shown(shown):
    names = joint_show.active()["main"]
    ob = bpy.data.objects[names[0]]
    ob.name = "Renamed by hand"
    assert "Renamed by hand" in joint_show.active()["main"]
    assert joint_show._lookup("Renamed by hand") is ob
    assert joint_show._lookup(names[0]) is None                  # the old name is gone, nothing wrong shown


def test_undo_frees_the_held_parts_and_they_are_taken_again_by_name(shown):
    before = joint_show.active()["main"]
    joint_show._S["obs"] = None                                  # as after an undo or a load: nothing held
    joint_show._NAMES["n"] = -1
    assert joint_show.active()["main"] == before
    held = joint_show._held()
    held["n"] += 1                                               # the file changed under it
    assert joint_show._held() is not held
    assert joint_show.active()["main"] == before


def test_the_merged_points_follow_the_joint(shown):
    j = shown.fresing.joints["Luff"]
    main = joint_show._held()["main"]
    pos = joint_show.merged_points(j.motion, main)
    assert pos is not None and pos.shape[1] == 3 and len(pos) % 3 == 0
    inv = j.motion.matrix_world.inverted()
    me = main[0].data
    me.calc_loop_triangles()
    first = me.vertices[me.loop_triangles[0].vertices[0]].co
    assert np.allclose(pos[0], np.array(inv @ main[0].matrix_world @ first), atol=1e-4)
    # turning the joint: the same points, drawn with the motion's new matrix, land where the parts now are
    joints.set_value(j, 0.5)
    bpy.context.view_layer.update()
    now = np.array(j.motion.matrix_world @ Vector(pos[0]))
    assert np.allclose(now, np.array(main[0].matrix_world @ first), atol=1e-4)


def test_too_many_triangles_fall_back_to_part_by_part(shown, monkeypatch):
    j = shown.fresing.joints["Luff"]
    monkeypatch.setattr(joint_show, "MAX_TRIS", 1)
    assert joint_show.merged_points(j.motion, joint_show._held()["main"]) is None


def test_hiding_a_part_makes_the_batch_again(shown):
    """Task 0476a: the parts are drawn by part_show; a part hidden makes its arrays again at the next draw."""
    from fresing_render.blender import part_show
    j = shown.fresing.joints["Luff"]
    c = joint_show._held()
    assert part_show.active()["source"] == ("joint", "Luff")
    before = len(part_show._S["geo"]["main"]["tint"])
    part_show._S["check"] = False
    c["main"][0].hide_set(True)
    assert joint_show.hidden_count(shown, j) == 1
    assert part_show._S["check"]                                    # made again at the next draw
    held = part_show.held()
    assert part_show._sig(held) != held["sig"]
    part_show._make(held)
    assert len(part_show._S["geo"]["main"]["tint"]) < before
    assert part_show.active()["hidden"] == 1


def test_joint_rows_make_one_part_map_for_all_their_joints(shown):
    """Task 0719 (G8a): the rows of several joints ask ONE ``tree_maps.Maps``, not one pass over every object each."""
    from fresing_render.blender import part_rows, tree_maps
    from fresing_render.blender import build
    sc = shown
    arm = next(o for o in sc.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    joints.create(sc, "ROTATE", [arm], P0, Y, name="Luff2")
    joints.create(sc, "ROTATE", [arm], P0, Y, name="Luff3")
    names = ["Luff", "Luff2", "Luff3"]
    base = tree_maps.SCANS[0]
    got = part_rows._joints(sc, names)
    assert got["main"] or got["riders"]
    assert tree_maps.SCANS[0] - base <= 1, tree_maps.SCANS[0] - base
    # a map handed down is used as it is
    maps = tree_maps.Maps()
    base = tree_maps.SCANS[0]
    for n in names:
        joint_show.joint_parts(sc, sc.fresing.joints[n], maps)
    assert tree_maps.SCANS[0] - base <= 1


def test_a_group_look_reaches_only_that_groups_parts(shown, monkeypatch):
    """Task 0719 (G8b): ``_looks_to_parts`` assigns a material only to the parts of the groups it was given."""
    from fresing_render.blender import build, materials, props
    sc = shown
    parts = list(build.iter_parts(sc))
    assert len(parts) >= 2
    parts[0][build.PROP_GROUP] = "A"
    for p in parts[1:]:
        p[build.PROP_GROUP] = "B"
    hit = []
    monkeypatch.setattr(materials, "assign", lambda ob, mat: hit.append(ob.name))
    props._looks_to_parts(sc, {"A": None})
    assert hit == [parts[0].name]
