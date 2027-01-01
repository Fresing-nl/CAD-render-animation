"""Task 0918: the queue's film, a piece of it, one that is stopped and the Time test – which forms are there at each frame, and
that nothing of them is left."""

SECS = 40      # until a run has recorded it (task 1022)

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import close_up as CU  # noqa: E402
from fresing_render.blender import queue  # noqa: E402


@pytest.fixture
def film(tmp_path, monkeypatch):
    """A 2 s film (24 fps) of a trolley, its camera one that is keyed by hand; frames are not rendered but written down."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import surroundings as sur
    sc = bpy.context.scene
    ob = sur.add_prop(sc, "TOOL_TROLLEY")
    cube = bpy.data.objects.new("part", bpy.data.meshes.new("part"))
    cube.data.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    cube.location = (3, 1, 0)
    sc.collection.objects.link(cube)
    ob.location = (3, 0, 0)
    ob.fresing_detail = "CLOSE"
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    b = a.blocks.add()
    b.kind, b.start, b.duration = "CAMERA", 0.0, 2.0
    a.fps, a.out_resolution, a.quality, a.video = "24", "preview", "draft", "PNG"
    seen = {}

    def render(scene, setup, f, final, say=None):
        setup["close"].at(f)
        seen[f] = sum(len(m.node_group.nodes) > 0 for _o, m in CU._hosts_now(CU._groups()))
        im = bpy.data.images.new("f", setup["size"].width, setup["size"].height)
        im.filepath_raw, im.file_format = final, "PNG"
        im.save()
        bpy.data.images.remove(im)
        return 0.1, 0.0
    monkeypatch.setattr(queue, "_render_frame", render)
    job = {"id": "j1", "kind": "ANIMATION", "shot": "", "camera": "", "animation": a.name, "quality": "draft", "scale": 0.1,
           "out_dir": str(tmp_path / "out"), "label": "", "watermark": False, "piece": [0, 0]}
    os.makedirs(job["out_dir"])
    return sc, job, seen


def nothing_left():
    return not CU._groups() and not CU.forms() and not [m for m in bpy.data.meshes if "close-up" in m.name]


def test_every_frame_of_the_film_and_of_a_piece(film):
    sc, job, seen = film
    queue._film(sc, job, lambda *a: None, lambda: False)
    assert seen and set(seen.values()) == {1} and nothing_left()
    whole = dict(seen)
    seen.clear()
    queue._film(sc, {**job, "id": "j2", "piece": [10, 14]}, lambda *a: None, lambda: False)
    assert seen == {f: whole[f] for f in range(10, 15)} and nothing_left()


def test_a_film_that_is_stopped_half_way(film):
    sc, job, seen = film
    with pytest.raises(queue.Stopped):
        queue._film(sc, job, lambda *a: None, lambda: len(seen) >= 3)
    assert len(seen) == 3 and nothing_left()


def test_a_frame_that_fails(film, monkeypatch):
    sc, job, _seen = film

    def bad(*_a, **_k):
        raise RuntimeError("out of memory")
    monkeypatch.setattr(queue, "_render_frame", bad)
    with pytest.raises(RuntimeError):
        queue._film(sc, job, lambda *a: None, lambda: False)
    assert nothing_left()


def test_the_time_test_measures_with_the_forms(film, monkeypatch):
    sc, job, seen = film
    from fresing_render.blender import estimate
    there = []
    monkeypatch.setattr(estimate, "measure", lambda *a, **k: there.append(len(CU.forms())))
    queue.time_test(sc, {**job, "kind": "TEST"}, lambda *a: None, lambda: False)
    assert there == [1] and set(seen.values()) == {1} and nothing_left()


def test_the_level_hangs_on_the_film_not_on_the_piece(film):
    """Automatic: the eye comes near only at the end of the shot; the frames before show the form too."""
    sc, _job, _seen = film

    ob = next(o for o in sc.objects if o.get("fr_prop"))
    ob.fresing_detail = "AUTO"
    cam = sc.camera
    cam.animation_data_clear()
    cam.constraints.clear()
    for f, y in ((1, -40.0), (48, -2.0)):
        cam.matrix_world = Matrix(((1, 0, 0, 3), (0, 0, -1, y), (0, 1, 0, 0.5), (0, 0, 0, 1)))
        cam.keyframe_insert("location", frame=f)
    a = CU.Film(sc, None, 48, (1920, 1080))
    a.at(1)
    assert len(CU.forms()) == 1 and len(a.plans) == 1
    a.end()


def test_missing_edge_setting_keeps_the_old_stamp_and_light(film):
    from types import SimpleNamespace
    from fresing_render.blender import round_edges

    sc, _, _ = film

    class OlderSettings:
        def __getattr__(self, key):
            if key == "round_edges":
                raise AttributeError(key)
            return getattr(sc.fresing, key)

    sc.fresing.round_edges = False
    old = OlderSettings()
    assert list(queue._scene_settings(old)) == list(queue._scene_settings(sc.fresing))
    assert round_edges.for_quality(SimpleNamespace(fresing=old), "final") == 0
    sc.fresing.round_edges = True
    assert ("round_edges", True) in queue._scene_settings(sc.fresing)
