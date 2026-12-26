"""Task 0852b (0830b row 4): the film uses the camera you see. A camera picked after the Build is the film's at the next
one; a camera only the film made active is not; films with Camera steps or a start scene stay as they are and say so."""

from __future__ import annotations

import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from test_studio_cameras import CRANE, _scene  # noqa: E402

from fresing_render.blender import animation, cameras, queue, states  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def film(tmp_path):
    """The test crane, "Camera 1" active, a built film of one second without a Camera step."""
    sc = _scene(tmp_path, CRANE)
    cam = cameras.add_camera(sc, "ISO", name="Camera 1")
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Film", "25", 1.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.bake(sc, a)
    assert sc.camera == cam
    return sc, a


def _pick(sc, name="Camera 2"):
    return cameras.add_camera(sc, "FRONT", name=name)         # (makes it active, as the panel's buttons do)


def _step(a, mode, start=0.0, seconds=0.5, cam=None):
    b = a.blocks.add()
    b.kind, b.camera_mode, b.start, b.duration = "CAMERA", mode, start, seconds
    if mode == "ORBIT":
        b.orbit_angle = math.radians(90)
    b.camera = cam
    return b


def _near(ob, m):
    return (ob.matrix_world.translation - m.translation).length < 1e-4


def test_a_camera_picked_after_the_build_is_the_films(film):
    sc, a = film
    two = _pick(sc)
    assert animation.film_camera(sc, a) == (two, "")
    assert animation.camera_words(sc, a) == "Camera: Camera 2"
    for _ in range(2):
        animation.bake(sc, a)
        assert sc.camera == two
    animation.clear_keys(sc, forget=True)
    assert sc.camera == two and animation.LEFT_CAMERA not in sc


def test_picked_and_then_stopped_stays(film):
    sc, _a = film
    two = _pick(sc)
    animation.clear_keys(sc, forget=True)
    assert sc.camera == two


def test_fit_camera_fits_the_one_you_see(film):
    sc, _a = film
    one, two = sc.camera, _pick(sc)
    two.matrix_world.translation *= 9.0
    bpy.context.view_layer.update()
    was_one, was_two = one.matrix_world.copy(), two.matrix_world.copy()
    assert bpy.ops.fresing.anim_fit_camera() == {"FINISHED"}
    assert sc.camera == two and not _near(two, was_two) and _near(one, was_one)


def test_the_films_own_camera_is_no_choice(film):
    """Cut to Camera 2 half way: built three times, the film still starts from Camera 1."""
    sc, a = film
    one, two = sc.camera, _pick(sc)
    sc.camera = one
    _step(a, "CUT", 0.5, 0.0, two)
    for _ in range(3):
        animation.bake(sc, a)
        assert sc.camera.get("fr_anim_camera") and animation.shows_film_camera(sc, a)
        assert _near(sc.camera, one.matrix_world)
    animation.clear_keys(sc)
    assert sc.camera == one


def test_a_film_with_camera_steps_stays_and_says_so(film):
    sc, a = film
    one = sc.camera
    _step(a, "ORBIT")
    animation.bake(sc, a)
    _pick(sc)
    assert animation.camera_words(sc, a) == "The film starts from Camera 1 (Camera steps)"
    assert not animation.shows_film_camera(sc, a)               # (Quick look builds first)
    animation.bake(sc, a)
    assert sc.camera.get("fr_anim_camera") and _near(sc.camera, one.matrix_world)
    assert animation.shows_film_camera(sc, a)


def test_a_film_with_a_start_scene_stays_and_says_so(film):
    sc, a = film
    one = sc.camera
    states.save_shot(sc, "Start")
    a.start_shot = "Start"
    animation.bake(sc, a)
    two = _pick(sc)
    assert animation.camera_words(sc, a) == "The film uses Camera 1 (start scene)"
    assert not animation.shows_film_camera(sc, a)
    animation.bake(sc, a)
    assert sc.camera == one
    animation.clear_keys(sc)
    assert sc.camera == two                                    # his own view comes back


def test_another_film_takes_the_choice(film):
    """Film 1 has Camera steps; Camera 2 picked while it is built; film 2 has none: it uses Camera 2."""
    sc, a = film
    _step(a, "ORBIT")
    animation.bake(sc, a)
    two = _pick(sc)
    b = sc.fresing.animations.add()
    b.name, b.tail = "Second", 1.0
    b = sc.fresing.animations["Second"]
    assert animation.film_camera(sc, b)[0] == two
    animation.bake(sc, b)
    assert sc.camera == two


def test_a_long_name_never_hides_the_reason(film):
    sc, a = film
    sc.camera.name = "Camera 1 – A VERY LONG PART NAME OF THE MACHINE"
    states.save_shot(sc, "Start")
    a.start_shot = "Start"
    _pick(sc)
    words = animation.camera_words(sc, a, 40)
    assert len(words) <= 40 and words.endswith("… (start scene)")


def test_a_deleted_or_renamed_camera(film):
    sc, a = film
    one, two = sc.camera, _pick(sc)
    cameras.remove_camera(one)
    animation.bake(sc, a)
    assert sc.camera == two
    two.name = "Renamed"                                       # in Blender's own list: no choice, the same camera
    assert animation.chosen_camera(sc) is None


def _reopen(sc, tmp_path):
    path = str(tmp_path / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene


def _job(sc):
    return queue._setup_animation(sc, {"animation": "Film", "quality": "draft"}, lambda *_a: None)


def test_the_queues_blender_gives_the_same_camera(film, tmp_path):
    sc, _a = film
    _pick(sc)
    sc = _reopen(sc, tmp_path)                                 # the queue renders a saved copy: built, Camera 2 active
    _job(sc)
    assert sc.camera.name == "Camera 2"


def test_an_older_project_keeps_its_film_until_a_camera_is_picked(film, tmp_path):
    sc, a = film
    _pick(sc)
    del sc[animation.LEFT_CAMERA]                              # as a project built by an older version
    sc = _reopen(sc, tmp_path)
    a = sc.fresing.animations["Film"]
    assert animation.camera_words(sc, a) == "The film uses Camera 1 (last Build)"
    keep = _reopen(sc, tmp_path)
    _job(keep)
    assert keep.camera.name == "Camera 1"


def test_an_older_project_a_click_on_the_active_row_is_a_choice(film, tmp_path):
    sc, a = film
    _pick(sc)
    del sc[animation.LEFT_CAMERA]
    sc = _reopen(sc, tmp_path)
    cameras.use_row(sc, cameras.list_index(sc))
    a = sc.fresing.animations["Film"]
    assert animation.film_camera(sc, a) == (sc.camera, "")
    animation.bake(sc, a)
    assert sc.camera.name == "Camera 2"
