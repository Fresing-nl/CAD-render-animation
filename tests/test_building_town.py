"""1050b. One drawing per visible address for the whole film."""
import copy

import pytest

from fresing_render.core import building_gen as G


def test_a_large_street_behind_the_camera_costs_no_mesh():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import buildings
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location.z = -20  # looks down, all gardens above
    scene.frame_end = 3
    b = G.varied(G.make("row", 210, "nl_thirties"))
    houses = []
    for i in range(500):
        h = copy.copy(b)
        h.at = [i*10., 0.]
        houses.append(h)
    assert not buildings.street(houses)
    assert not bpy.data.meshes[:]


def test_tile_boundaries_rotation_and_camera_edges():
    import numpy as np
    from fresing_render.core import building_town as T
    b = G.make("row", 7, "nl_thirties")
    b.at, b.turn, b.level = [-.1, 200], 90, 12
    b.plot["front"] = 20.
    assert T.tile(*b.at) == "-1,2"
    assert T.bounds(b)[3] > 19.
    clip = T.planes(np.eye(4))
    boxes = [[1, 0, 0, 3, 5, 6], [1.01, 0, 0, 3, 5, 6], [-.5, -.5, -2, .5, .5, -1.5]]
    views = [((0, 0, 0), clip)]
    assert list(T.distances(boxes, views)) == [1, np.inf, np.inf]
    assert list(T.distances(boxes, views + [((2, 0, 0), None)]))[:2] == [0, 0]


def test_unseen_tiles_are_not_read_and_edits_survive():
    from fresing_render.core import building as B, building_town as T
    import numpy as np
    b = G.change(G.make("row", 12, "nl_thirties"), "looks/wall", "brick red")
    away = copy.copy(b)
    away.at = [-230, 120]
    index, plans = T.split([b, away])
    plans["-3,1"] = "unreadable"
    ((i, plan, distance),) = T.visible(index, plans, [((0, 0, 0), T.planes(np.eye(4)))])
    assert i == distance == 0
    restored = B.from_data(plan)
    assert restored.edits == b.edits and restored.looks == b.looks


def test_middle_frame_controls_the_whole_street_and_reopens(tmp_path):
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import building_town as town

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.frame_end = 3
    for frame, x in enumerate((-400., 10., 400.), 1):
        cam.location = (x, 4., 25.)
        cam.keyframe_insert(data_path="location", frame=frame)
    sc.frame_set(3, subframe=.25)
    b = G.varied(G.make("row", 7, "nl_thirties"))
    bs = [copy.copy(b) for _ in range(5)]
    for h, x in zip(bs, [0, 7, 14, 21, 1000]):
        h.at = [x, 0]
    for i in [2, 3]:
        bs[i] = G.change(bs[i], "looks/wall", "brick red")
    obs = town.make(sc, bs)
    assert sc.frame_current == 3 and sc.frame_subframe == pytest.approx(.25)
    assert [ob[town.ADDRESS] for ob in obs] == [0, 1, 2, 3]
    assert obs[0].data == obs[1].data
    assert obs[2].data != obs[3].data
    assert obs[1][town.DRAWING].startswith("full/")
    original = [ob.session_uid for ob in obs]
    town.after_build(sc)
    assert [ob.session_uid for ob in town.towns(sc)[0].objects] == original
    path = str(tmp_path / "Town.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    sc.camera.animation_data_clear()
    sc.camera.location.x = 1000
    town.after_build(sc)
    assert [ob[town.ADDRESS] for ob in town.towns(sc)[0].objects] == [4]
