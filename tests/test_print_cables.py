"""Model for 3D printing in Blender (task 0935): a cable whose ends go with a moving part is left out with its name, and the
app puts a whole new set in the place of the last one (blender/print_model.py)."""

import math
import os
import sys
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


def machine(path):
    """The invented tracked machine (test_print) with the wheels, the guide and the share of test_ground_cables beside it."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools"))
    import make_test_ground_cables as C
    import make_test_print as M

    from fresing_render.demo_model import geom as G
    root, at = M.model(), G.T(0.0, 6500.0, 0.0)
    for child in C.model().children:
        if child.node.name in ("OVERHEAD.ASM", "GUIDE.ASM"):
            root.add(child.node, at)
    y = 6500.0
    fore = G.fuse(G.box(C.SHAFT_X - 300, 1700, 3200, 600, 6500, 300),          # an arm from the chassis, the wheels' shaft in it
                   *[G.box(C.SHAFT_X - 200, y + s * 1500 - 100, 2500, 400, 200, 1000) for s in (-1, 1)])
    aft = G.fuse(G.box(-700, 1700, 3200, 600, 6500, 300), G.box(-700, y - 1000, 1400, 200, 2000, 2000))
    root.add(G.Part("CABLE ARM", fore, C.ORANGE))
    root.add(G.Part("GUIDE ARM", aft, C.ORANGE))
    root.add(G.Part("SHAFT", G.rod((C.SHAFT_X, y - 1600, C.SHAFT_Z), (C.SHAFT_X, y + 1600, C.SHAFT_Z), 90.0), C.STEEL))
    G.write_step(root, path)


def test_the_whole_machine_goes_through_without_a_hand_in_between(tmp_path, monkeypatch):
    """Four track sets that tilt, a digging boom, a crane, a guide and five cables at 1 : 100, by the button."""
    path = str(tmp_path / "machine.step")
    machine(path)
    scene, root = opened(path)
    P.set_up_test_model(scene)
    slide(scene, root, (-2.6, 6.5, 1.0))
    named = EX.named                                               # (the machine has another CABLE GUIDE, on its boom)
    monkeypatch.setattr(EX, "named", lambda sc, name, y=None: named(sc, name, 6.5 if y is None else y))
    monkeypatch.setattr(EX, "LANES", tuple((y + 6.5, t, k) for y, t, k in EX.LANES))
    monkeypatch.setattr(EX, "TOP", (EX.TOP[0], EX.TOP[1] + 6.5, EX.TOP[2]))
    monkeypatch.setattr(EX, "FOOT", (EX.FOOT[0], EX.FOOT[1] + 6.5, EX.FOOT[2]))
    EX.add_cables(scene)
    bpy.context.view_layer.update()
    s = scene.fresing.printing
    s.folder, s.title, s.scale_pick = str(tmp_path / "out"), "Machine é", "100"
    from fresing_render.blender import ops_print_model as OP
    assert bpy.ops.fresing.print_model() == {"FINISHED"}, scene.fresing.last_message
    got = OP.STATE["result"]
    print(got["seconds"], len(got["pieces"]), [j["name"] for j in got["joints"]], [n for n in got["notes"] if n[0] in ("joint", "left")])
    left = " | ".join(t for k, _n, t in got["notes"] if k == "left")
    assert all(n in left for n in FIVE) and not got["wrong"]
    works = {j["name"] for j in got["joints"]}
    assert {f"Track set {n}" for n in range(1, 5)} | {"Digging boom", "Cable guide", "Crane slew", "Crane boom"} <= works
    assert not {p["name"] for p in got["pieces"]} & set(FIVE)
    assert all(os.path.isfile(os.path.join(OP.STATE["folder"], f)) for f in got["files"])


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
