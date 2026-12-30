"""Model for 3D printing in Blender (task 0935): a cable whose ends go with a moving part is left out with its name, and the
app puts a whole new set in the place of the last one (blender/print_model.py)."""

import math
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, ground_cable_example as EX, joints, paths, print_model as P, workspaces  # noqa: E402
from fresing_render.core import print_set  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIVE = [f"Cable {n}" for n in range(1, 6)]


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def opened(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene, build.model_roots(scene)[0]


def slide(scene, root, at=(-2.6, 0.0, 1.0)):
    m = root.matrix_world
    joints.create(scene, "SLIDE", [EX.named(scene, "GUIDE.ASM")], m @ Vector(at), m.to_3x3() @ Vector((0.0, 0.0, -1.0)),
                  name=EX.GUIDE)
    bpy.context.view_layer.update()


def bodies_of(job, name):
    return {p["body"] for p in job["parts"] if p["name"] == name}


def test_cables_whose_ends_go_with_the_guide_are_left_out_by_name():
    scene, root = opened(os.path.join(HERE, "data", EX.MODEL))
    slide(scene, root)
    EX.add_cables(scene)
    bpy.context.view_layer.update()
    job, _m = P.collect(bpy.context)
    assert bodies_of(job, "CABLE GUIDE") == {1} and bodies_of(job, "CABLE WHEEL") == {0}
    assert [n for n, _why in job["left"]] == FIVE and not [p for p in job["parts"] if p["name"] in FIVE]
    assert all(n in why and "left out" in why for n, why in job["left"])
    assert P.Reading(bpy.context).longest < 12.0                   # the machine, not 60 m of loose cable
    joints.find(scene, EX.GUIDE).print_moves = False                # printed stiff: nothing moves, they stay
    assert P.left_out(scene, P.Bodies(scene)) == {}


def test_a_cable_with_all_its_ends_on_one_moving_part_goes_with_it():
    """Its drawn tube hangs under the model's top: it was printed as a part of the chassis."""
    scene, root = opened(os.path.join(HERE, "data", EX.MODEL))
    slide(scene, root)
    guide = EX.named(scene, "CABLE GUIDE")
    me = bpy.data.meshes.new("t")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2)])
    tube, clamp = (bpy.data.objects.new(n, me) for n in ("tube", "clamp"))
    for ob in (tube, clamp):
        scene.collection.objects.link(ob)
        ob.parent = root
    it = paths.add_cable(scene, "On the guide")
    with paths._quiet(it):
        it.part, it.a_part, it.b_part = tube, guide, guide
        it.riders.add().parts.add().part = clamp
    b = P.Bodies(scene)
    assert P.left_out(scene, b) == {} and b.body(tube) == b.body(clamp) == 1
    with paths._quiet(it):
        it.a_part = EX.named(scene, "CHASSIS")
    assert set(P.left_out(scene, P.Bodies(scene))) == {"tube", "clamp"}      # what rides on it does not stay in the air


def made(scene, tmp_path, title):
    """The button at 1 : 100: (what came out, the joints that work)."""
    from fresing_render.blender import ops_print_model as OP
    s = scene.fresing.printing
    s.folder, s.title, s.scale_pick = str(tmp_path / "out"), title, "100"
    assert bpy.ops.fresing.print_model() == {"FINISHED"}, scene.fresing.last_message
    got = OP.STATE["result"]
    assert not got["wrong"] and all(os.path.isfile(os.path.join(OP.STATE["folder"], f)) for f in got["files"])
    return got, {j["name"] for j in got["joints"]}


def test_a_guide_with_five_cables_goes_through_without_a_hand_in_between(tmp_path):
    scene, root = opened(os.path.join(HERE, "data", EX.MODEL))
    slide(scene, root)
    EX.add_cables(scene)
    bpy.context.view_layer.update()
    got, works = made(scene, tmp_path, "Carrier é")
    left = " | ".join(t for k, _n, t in got["notes"] if k == "left")
    assert all(n in left for n in FIVE)
    assert not works and [n for k, n, t in got["notes"] if k == "joint" and "fixed" in t] == [EX.GUIDE]    # (it touches nothing here)
    assert not {p["name"] for p in got["pieces"]} & set(FIVE)


@pytest.mark.parametrize("make", ("tilting_sets", "post_with_arms"))
def test_bare_joints_go_through_without_a_hand_in_between(make, tmp_path):
    """Track sets that tilt, an arm with an arm on its back: from their STEP file to the printed files, by the button."""
    import print_jobs
    root, table = getattr(print_jobs, make)()
    path = str(tmp_path / "bare.step")
    print_jobs.geom().write_step(root, path)
    scene, top = opened(path)
    P.set_up_test_model(scene, table)
    if make == "post_with_arms":                                    # a cable from the post to the arm on the arm's back
        me = bpy.data.meshes.new("c")
        me.from_pydata([(0, 0, 0), (9, 0, 0), (0, 1, 0), (0, 0, 9)], [], [(0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2)])
        tube = bpy.data.objects.new("Loose cable", me)
        scene.collection.objects.link(tube)
        tube.parent, tube[build.PROP_KIND], tube[build.PROP_NAME] = top, "part", "Loose cable"
        it = paths.add_cable(scene, "Loose cable")
        with paths._quiet(it):
            it.part, it.a_part, it.b_part = tube, EX.named(scene, "POST"), EX.named(scene, "BACK ARM")
    bpy.context.view_layer.update()
    got, works = made(scene, tmp_path, "Bare é")
    assert works == {j[0] for j in table}
    assert [n for k, n, _t in got["notes"] if k == "left"] == (["Loose cable"] if make == "post_with_arms" else [])
    assert {j["style"] for j in got["joints"]} == ({"LOOSE"} if make == "tilting_sets" else {"HINGE"})


def block(scene, tmp_path):
    """The app's Task on one small block; returns a maker of tasks at a scale."""
    V = np.array([(x, y, z) for x in (0, 10) for y in (0, 5) for z in (0, 2)], float)
    T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4),
                  (1, 5, 7), (1, 7, 3)])
    out = str(tmp_path / "Block for 3D printing")

    def task(ratio):
        part = {"name": "BLOCK", "mesh": 0, "at": np.eye(4), "group": "g", "path": [], "bolt": False, "colour": [0.5] * 3, "body": 0}
        return P.Task({"parts": [part], "joints": [], "settings": {"name": "Block", "ratio": ratio, "strip": False}, "left": []},
                      [(V, T)], out)
    return task, out


def finish(t):
    end = time.time() + 90
    while not t.poll():
        assert time.time() < end
        time.sleep(0.02)
    return t


def test_the_app_puts_the_set_in_place_and_a_stop_leaves_the_last_one(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    task, out = block(bpy.context.scene, tmp_path)
    t = finish(task(100.0))
    assert not t.error and t.out == out and print_set.read(out)["ratio"] == 100
    t = task(200.0)
    while t.share < 0.9:                                           # stopped late, with files in the making
        t.poll()
        assert not t.done
    t.cancel()
    assert t.result is None and t.where == "The last one is as it was"
    assert print_set.read(out)["ratio"] == 100 and os.listdir(tmp_path) == [os.path.basename(out)]
    t = task(200.0)                                                # stopped after its last word, before the app looked
    t.proc.wait(timeout=90)
    for th in t._threads:
        th.join(5)
    t._drain()
    assert t.result is not None
    t.cancel()
    assert print_set.read(out)["ratio"] == 100 and os.listdir(tmp_path) == [os.path.basename(out)]
    t = finish(task(200.0))
    assert print_set.read(t.out)["ratio"] == 200 and t.out == out and os.listdir(tmp_path) == [os.path.basename(out)]


def test_a_change_that_was_cut_is_put_right_before_the_next_make_begins(tmp_path):
    """0959a finding 10: the power went between the two renames, the next Make is cancelled at once."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    task, out = block(bpy.context.scene, tmp_path)
    finish(task(100.0))
    os.rename(out, print_set._aside(out))
    t = task(200.0)
    assert print_set.read(out)["ratio"] == 100                      # while the program still works
    t.cancel()
    assert t.where == "The last one is as it was"
    assert print_set.read(out)["ratio"] == 100 and os.listdir(tmp_path) == [os.path.basename(out)]


def test_a_project_saved_after_its_first_print_finds_its_set_again(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    task, out = block(bpy.context.scene, tmp_path)
    assert finish(task(100.0)).out == out
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"))
    assert finish(task(200.0)).out == out
    bpy.ops.wm.read_homefile(use_empty=True)
    assert finish(task(100.0)).out == out + " (2)"                  # another project of that name: a folder of its own
    assert print_set.read(out)["ratio"] == 200


def test_the_window_says_where_it_goes_before_it_starts(tmp_path):
    from fresing_render.blender import ops_print_model as OP
    scene, _root = opened(os.path.join(HERE, "data", EX.MODEL))
    s = scene.fresing.printing
    s.folder, s.title = str(tmp_path), "Crane"
    name, what = OP.place_words(scene, 100.0)
    assert name == "Crane for 3D printing" and what.startswith("A new folder")
    out = P.folder(scene)
    os.makedirs(out)
    with open(os.path.join(out, print_set.LIST), "w") as fh:
        fh.write('{"files": [], "ratio": 150, "project": ""}')
    OP.STATE.pop("place")
    assert OP.place_words(scene, 100.0) == ("Crane for 3D printing (2)", "“Crane for 3D printing” holds something else and stays")
    print_set.seal(out, {"files": [], "ratio": 150, "project": ""})
    OP.STATE.pop("place")
    assert OP.place_words(scene, 100.0)[1].startswith("Another scale: replaces the 1 : 150")
    assert math.isclose(P.settings(scene, 1.0)["ratio"], 100.0)
