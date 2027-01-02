"""1050b. One drawing per visible address for the whole film."""

SECS = 38      # until a run has recorded it (task 1022)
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


def test_work_tile_is_temporary_and_never_part_of_the_film(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import building_town as town

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.frame_end = 1
    cam.location = (4, 5, 40)
    bs = [G.make("row", 17, "nl_thirties") for _ in range(4)]
    for h, x in zip(bs, [0, 60, 75, 120]):
        h.at = [x, 0]
    film, = town.make(sc, bs)
    coll, = town.towns(sc)
    rv = NS(view_perspective="PERSP", view_distance=40., view_location=(50., 0., 0.))
    area = NS(type="VIEW_3D", width=800, height=400, spaces=NS(active=NS(region_3d=rv)))
    screen = NS(areas=[area], is_animation_playing=True)
    windows = [NS(scene=sc, screen=screen)]
    with monkeypatch.context() as m:
        context = NS(window_manager=NS(windows=windows))
        m.setattr(town, "bpy", NS(context=context, app=bpy.app, data=bpy.data))
        assert town.tick() == .4 and len(coll.objects) == 1
        screen.is_animation_playing = False
        assert town.tick() == .4 and len(coll.objects) == 1  # dwell
        assert town.tick() == .05 and len(coll.objects) == 2
        assert town.tick() == .4 and len(coll.objects) == 3
        assert town._working_plans.cache_info().misses == 1
        assert town.tick() == .4 and len(coll.objects) == 3
    assert sorted(ob[town.ADDRESS] for ob in coll.objects) == [0, 1, 2]
    for ob in coll.objects:
        assert ob.hide_render == ob.is_runtime_data == (ob != film)
    town.work_tile(coll, "1,0")
    assert sorted(ob[town.ADDRESS] for ob in coll.objects) == [0, 3]
    # As after an undo on Blender versions that forget the runtime mark.
    for ob in coll.objects:
        if ob != film:
            ob.is_runtime_data = ob.data.is_runtime_data = False
    town.before_save()
    assert not film.is_runtime_data and not film.data.is_runtime_data
    path = str(tmp_path / "Work.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    coll, = town.towns(bpy.context.scene)
    assert [ob[town.ADDRESS] for ob in coll.objects] == [0]
    town.work_tile(coll, "1,0")
    assert len(coll.objects) == 2
    town.work_tile(coll, None)
    assert len(coll.objects) == 1


def test_keyed_path_matches_evaluated_blender_and_tracks_zoom():
    bpy = pytest.importorskip("bpy")
    import numpy as np
    from fresing_render.blender import building_town as town

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.frame_end = 5
    cam.data.shift_x = .25
    for f in [1, 3, 5]:
        cam.location = (f*f, f, 10)
        cam.rotation_euler.z = f*.3
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)
    simple = list(town._simple(sc, cam))
    actual = list(town._evaluated(sc, cam))
    assert len(simple) == len(actual) == 5
    for (world, projection), (expected, lens) in zip(simple, actual):
        np.testing.assert_allclose(world, expected, atol=.00001)
        np.testing.assert_allclose(projection, lens)
    for f in [1, 5]:
        cam.data.lens = f*10
        cam.data.keyframe_insert(data_path="lens", frame=f)
    sc.frame_set(2)
    for kind in ("PERSP", "ORTHO"):
        cam.data.type = kind
        if kind == "ORTHO":
            for f in [1, 5]:
                cam.data.ortho_scale = f*3
                cam.data.keyframe_insert(data_path="ortho_scale", frame=f)
            sc.frame_set(2)
        simple = list(town._simple(sc, cam))
        actual = list(town._evaluated(sc, cam))
        for (_, projection), (_, lens) in zip(simple, actual):
            np.testing.assert_allclose(projection, lens, atol=.00001)
    cam.parent = bpy.data.objects.new("Camera trolley", None)
    sc.collection.objects.link(cam.parent)
    assert town._simple(sc, cam) is None
    views = town.path(sc)
    assert len(views) == 5 and not np.allclose(views[0][1], views[-1][1])


def test_upright_framing_matches_the_queue():
    bpy = pytest.importorskip("bpy")
    from types import SimpleNamespace
    import numpy as np
    from fresing_render.blender import building_town as town, video
    from fresing_render.core import brand

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    for kind in ("PERSP", "ORTHO"):
        for mode in (brand.FIT_CROP, brand.FIT_EXTEND):
            cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
            sc.collection.objects.link(cam)
            sc.camera = cam
            cam.data.type = kind
            cam.data.shift_x, cam.data.shift_y = .1, -.2
            anim = SimpleNamespace(out_format="social", shape_fit=mode)
            got = town._film_projection(dg, cam, anim)
            video.apply_shape_fit(sc, mode, anim.out_format)
            expected = cam.calc_matrix_camera(dg, x=900, y=1600)
            np.testing.assert_allclose(got, expected, atol=.00001)


def test_distant_look_still_uses_the_same_colour_and_glass():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import building_looks as looks
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for field, choice in [("wall", "brick red"), ("frame", "frame_steel green"), ("roof", "tiles_pan orange")]:
        original = looks.material(field, choice, "new")
        far = looks.distant(field, choice, "new")
        assert far == looks.distant(field, choice, "old")
        assert original["fr_house_key"] == far["fr_house_key"]
        assert tuple(original.diffuse_color) == tuple(far.diffuse_color)
        assert original["fr_porous"] == far["fr_porous"]
    room = looks.material("glass", "glass_home", "lived")
    assert looks.distant("glass", "glass_home", "old") == room
    assert looks.distant("glass", "glass_home", "new") == room


def test_build_sees_the_last_camera_cut(tmp_path):
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    from fresing_render.blender import animation, building_town as town

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        sc = bpy.context.scene
        sc.fresing.out_folder = str(tmp_path)
        sc.frame_end = 1
        for x in (1000., 0.):
            cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
            sc.collection.objects.link(cam)
            cam.location = (x, 5, 90)
            sc.camera = cam
        near = G.make("row", 10, "nl_thirties")
        far = copy.copy(near)
        far.at = [1000, 0]
        first, = town.make(sc, [near, far])
        assert first[town.ADDRESS] == 0
        anim = sc.fresing.animations.add()
        anim.name, anim.tail = "Two views", .1
        sc.fresing.animations_index = 0
        other = next(ob for ob in sc.objects if ob.type == "CAMERA" and ob != sc.camera)
        for t, camera in ((0., sc.camera), (.2, other)):
            block = anim.blocks.add()
            block.kind, block.camera_mode, block.camera = "CAMERA", "CUT", camera
            block.start_rule, block.start = "AT", t
        animation.bake(sc, anim)
        assert sorted(ob[town.ADDRESS] for ob in town.towns(sc)[0].objects) == [0, 1]
        assert sc.frame_current == 1
    finally:
        fresing_render.unregister()


def test_a_second_window_cannot_keep_resetting_the_working_square():
    pytest.importorskip("bpy")
    from types import SimpleNamespace as NS
    from fresing_render.blender import building_town as town

    def window(size, distance, x, mode="PERSP"):
        rv = NS(view_perspective=mode, view_distance=distance, view_location=(x, 7., 4.))
        area = NS(type="VIEW_3D", width=size, height=size, spaces=NS(active=NS(region_3d=rv)))
        return NS(screen=NS(areas=[area]))

    others = [window(1000, 20, 200, "CAMERA"), window(900, 500, 300), NS(screen=NS(areas=[]))]
    assert town._focus(others) is None
    windows = [window(800, 70, -5), window(200, 80, 110)] + others
    assert town._focus(windows) == town._focus(reversed(windows)) == "-1,0"


def test_repeated_rows_only_measure_a_roof_once_but_keep_plot_changes(monkeypatch):
    from fresing_render.core import building as B, building_town as T
    b = G.make("row", 13, "nl_thirties")
    homes = [copy.deepcopy(b) for _ in range(3)]
    for h, x in zip(homes, [0., 9.55, -117.]):
        h.at = [x, 21.]
        h.turn = 25.
    homes[-1].plot["front"] = 20.
    boxes = [T.bounds(h) for h in homes]
    measured = []
    top = B.top

    def count(h):
        measured.append(h)
        return top(h)

    monkeypatch.setattr(B, "top", count)
    _, plans = T.split(homes)
    assert len(measured) == 2
    for packed in plans.values():
        for i, box, plan in T.decode(packed):
            assert plan == B.to_data(homes[i])
            assert box == pytest.approx(boxes[i])
