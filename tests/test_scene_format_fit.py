"""Task 0452 – pictures keep the model in view (AI user tests B2 rows 8, 10, 11; B4 row 19; B6 rows 2, 15), in Blender
as a Python module on the test crane (tests/data/test_crane_a.step).

- B2 row 8: a new Format / Orientation (Social story 9:16) moves the active camera back so the whole crane stays in the
  picture; a camera that showed only part of the crane on purpose, and a saved scene's own camera, are left alone.
- B2 row 10: Sea mist with a camera further away than the air lets one see: the panel says so, "Clear the air" makes
  the camera see the model again; visibility in plain words ("15 km", never "1.5e+04").
- B2 row 11: the box under Saved scenes says what Use sets of the picture and the weather.
- B6 row 2: Build names the background and the light look it puts back, and 'Save into start scene' keeps them.
- B4 row 19 / B6 row 15: one name per weather preset, the picture is a button, overlapping changes are named,
  "1 weather change".
"""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cameras, states, ui_weather, weather  # noqa: E402
from fresing_render.core import weather as wcore  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def crane(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc.fresing.use_gpu = False
    sc.fresing.out_format = "presentation"
    sc.fresing.view_space = "NORMAL"
    return sc


def _reach(sc, cam=None):
    bpy.context.view_layer.update()
    cam = cam or sc.camera
    return cameras.reach(cam, cameras.aspect_of(sc), cameras._points(sc))


# ---------------------------------------------------------------------------
# B2 row 8: format / orientation
# ---------------------------------------------------------------------------

def test_social_story_keeps_the_whole_crane_in_the_picture(crane):
    s = crane.fresing
    assert bpy.ops.fresing.camera_add(view="ISO") == {"FINISHED"}
    cam = crane.camera
    assert _reach(crane) <= 1.0
    direction = (cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, 1.0)))
    s.out_format = "social"                               # 9:16: on today's main the crane was cut off
    assert crane.render.resolution_x < crane.render.resolution_y
    assert _reach(crane) <= 1.0 + 1e-3, "the crane is cut off after Social story 9:16"
    assert _reach(crane) > 0.85                           # … and still fills the picture
    after = (cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, 1.0)))
    assert (direction - after).length < 1e-4       # the same view, only further back
    assert "moved so the whole model fits" in s.last_message
    s.out_orientation = "landscape"                       # and back: the wider picture still holds it
    assert _reach(crane) <= 1.0 + 1e-3


def test_typing_a_custom_size_keeps_the_model_filling_the_picture(crane):
    """Width first, then height: for a moment the picture is 64 x 1080 – the crane must not end up tiny."""
    s = crane.fresing
    assert bpy.ops.fresing.camera_add(view="ISO") == {"FINISHED"}
    s.out_format = "custom"
    s.out_custom_w = 64
    s.out_custom_h = 36
    assert 0.85 < _reach(crane) <= 1.0 + 1e-3
    crane.camera.location.x += 1.0                        # moved by hand: from now on the user's place
    where = crane.camera.location.copy()
    s.out_custom_w = 72
    assert (crane.camera.location - where).length < 1e-6


def test_a_close_up_and_a_saved_scene_keep_their_camera(crane):
    s = crane.fresing
    assert bpy.ops.fresing.camera_add(view="ISO") == {"FINISHED"}
    cam = crane.camera
    cam.data.lens = 120.0                                 # a close-up: only part of the crane, on purpose
    assert _reach(crane) > 1.0
    where = cam.location.copy()
    s.out_format = "social"
    assert (cam.location - where).length < 1e-6

    cam.data.lens = 50.0
    s.out_format = "presentation"
    cameras.fit(cam, crane)
    states.save_shot(crane, "Wide")                       # saved in 16:9 with the whole crane
    s.out_format = "social"                               # (fitted again here)
    moved = cam.location.copy()
    states.apply_shot(crane, "Wide")                      # Use: its own size; the camera is not fitted in between
    assert (cam.location - moved).length < 1e-6
    assert s.out_format == "presentation"


# ---------------------------------------------------------------------------
# B2 row 10: sea mist
# ---------------------------------------------------------------------------

def _far_camera(sc, metres):
    cam_data = bpy.data.cameras.new("Far")
    ob = bpy.data.objects.new("Far", cam_data)
    cameras.collection(sc).objects.link(ob)
    ob["fr_camera"] = True
    mid = cameras._model_middle(sc)
    ob.location = (mid[0] - metres, mid[1], mid[2] + 30.0)
    cameras.look_at(ob, mid)
    sc.camera = ob
    bpy.context.view_layer.update()
    return ob


def test_sea_mist_says_when_it_hides_the_model_and_clears_the_air(crane):
    s = crane.fresing
    s.background = "SKY"
    assert bpy.ops.fresing.weather_preset(name="SEA_MIST") == {"FINISHED"}
    assert s.weather.visibility == pytest.approx(1500.0)
    _far_camera(crane, 3000.0)
    weather._AIR["key"] = None
    info = weather.air_hides(crane)
    assert info is not None and info["all"], "no word that the mist hides the whole model"
    words = weather.air_words(info)
    assert "1.5 km" in words and "'Far'" in words and "grey" in words
    mist = s.weather.mist
    assert bpy.ops.fresing.weather_see_model() == {"FINISHED"}
    assert s.weather.visibility >= info["far"]
    assert 0.0 < s.weather.mist < mist                    # still mist, thinner
    assert s.weather.preset == "CUSTOM"
    weather._AIR["key"] = None
    assert weather.air_hides(crane) is None
    assert bpy.ops.fresing.weather_see_model() == {"CANCELLED"}


def test_a_near_camera_gets_no_mist_note(crane):
    s = crane.fresing
    s.background = "SKY"
    assert bpy.ops.fresing.weather_preset(name="SEA_MIST") == {"FINISHED"}
    assert bpy.ops.fresing.camera_add(view="ISO") == {"FINISHED"}
    weather._AIR["key"] = None
    assert weather.air_hides(crane) is None


def test_visibility_in_plain_words():
    assert states.distance_words(15000.0) == "15 km"
    assert states.distance_words(1500.0) == "1.5 km"
    assert states.distance_words(200.0) == "200 m"
    assert states._shown_value("weather.visibility", 15000.0) == "15 km"
    assert "e+" not in states._shown_value("water_level", 25000.0)


# ---------------------------------------------------------------------------
# B2 row 11: what Use sets
# ---------------------------------------------------------------------------

def test_saved_scene_says_what_use_sets(crane):
    s = crane.fresing
    s.out_resolution = "hd"
    s.quality = "final"
    s.background = "SKY"
    shot = states.save_shot(crane, "Park overview")
    assert states.shot_picture_words(shot) == "Presentation 16:9, HD (1080p), Final"
    assert states.shot_weather_words(shot) == "Sky · weather off"
    assert bpy.ops.fresing.weather_preset(name="SEA_MIST") == {"FINISHED"}
    s.out_format, s.out_orientation, s.quality = "social", "portrait", "draft"
    shot = states.save_shot(crane, "Story")
    assert states.shot_picture_words(shot) == "Social story 9:16, HD (1080p), portrait, Draft"
    assert states.shot_weather_words(shot) == "Sky · Sea mist, 09:00"


# ---------------------------------------------------------------------------
# B6 row 2: Build keeps the background and the light look, or says so
# ---------------------------------------------------------------------------

def _animation(sc):
    states.save_shot(sc, "Start")
    a = sc.fresing.animations.add()
    a.name = "Show"
    a.start_shot = "Start"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def test_build_names_the_background_and_light_it_puts_back(crane):
    s = crane.fresing
    s.background = "QUAY"
    s.sky_weather = "SUN"
    a = _animation(crane)
    s.background = "DECK"                                 # after the start scene: Vessel deck, light look Overcast
    assert bpy.ops.fresing.light_look(look="OVERCAST") == {"FINISHED"}
    changes = states.start_scene_changes(crane, "Start")
    keys = {c[0] for c in changes}
    assert "background" in keys and "sky_weather" in keys, changes
    words = states.start_scene_words(changes)
    assert "Background Vessel deck → Quayside" in words, words
    warnings = animation.bake(crane, a)["warnings"]
    assert [t for t in warnings if "start scene 'Start'" in t and "Background" in t], warnings
    assert s.background == "QUAY"


def test_save_into_start_scene_keeps_background_and_light(crane):
    s = crane.fresing
    s.background = "QUAY"
    s.sky_weather = "SUN"
    a = _animation(crane)
    s.background = "DECK"
    assert bpy.ops.fresing.light_look(look="OVERCAST") == {"FINISHED"}
    exposure = s.exposure
    assert bpy.ops.fresing.save_into_start_scene(keys="background") == {"FINISHED"}
    assert states.start_scene_changes(crane, "Start") == []
    data = json.loads(s.shots["Start"].world)
    assert data["background"] == "DECK" and data["sky_weather"] == "OVERCAST"
    animation.bake(crane, a)
    assert s.background == "DECK" and s.sky_weather == "OVERCAST" and s.exposure == pytest.approx(exposure)


# ---------------------------------------------------------------------------
# B4 row 19, B6 row 15: weather names, the picture, overlaps, plural
# ---------------------------------------------------------------------------

def test_one_name_per_preset():
    assert not hasattr(ui_weather, "SHORT")               # the grid's word is the list's
    names = [wcore.PRESETS[k][0] for k in wcore.PRESET_ORDER]
    assert len(set(names)) == len(names)
    assert wcore.PRESETS["SEA_MIST"][0] == "Sea mist" and wcore.PRESETS["THUNDERSTORM"][0] == "Thunderstorm"
    assert all(len(n) <= 12 for n in names), names        # fits under its picture at the default width


def test_the_preset_picture_is_a_button(crane):
    wm = bpy.context.window_manager
    assert hasattr(wm, "fresing_weather_pick")
    keys = [it.identifier for it in wm.bl_rna.properties["fresing_weather_pick"].enum_items] or \
        [k for k, *_r in ui_weather._pick_items(wm, bpy.context)]
    assert set(keys) == set(wcore.PRESET_ORDER)
    ui_weather._use_later("STORM")()                     # what a click on the picture runs (from a timer)
    assert crane.fresing.weather.enabled and crane.fresing.weather.preset == "STORM"


class _B:
    def __init__(self, preset, start, duration):
        self.kind, self.enabled, self.wx_preset, self.start, self.duration = "WEATHER", True, preset, start, duration


class _A:
    def __init__(self, *blocks):
        self.blocks = list(blocks)


def test_overlapping_weather_changes_are_named():
    a = _A(_B("THUNDERSTORM", 2.0, 5.0), _B("HAIL", 6.0, 5.0), _B("HOT_CALM", 8.4, 5.0))
    both = weather.overlaps(a)
    assert both[0] == "Thunderstorm 2–7 s and Hail / sleet 6–11 s"
    assert len(both) == 2
    assert weather.overlaps(_A(_B("STORM", 0.0, 2.0), _B("SUNSET", 2.0, 3.0))) == []


def test_one_weather_change_is_singular():
    src = open(ui_weather.__file__, encoding="utf-8").read()
    assert "weather changes)" not in src and "plural(n, 'weather change')" in src
