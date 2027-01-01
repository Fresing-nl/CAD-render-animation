"""Task 0855a: the project's colour view, the light a new project starts with and its Exposure in the sun – and that an
older project gives the same picture as before."""

import os
import shutil

import numpy as np
import pytest

from fresing_render.core import view_colours as V

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
OLD = os.path.join(HERE, "data", "old_project_0_2_195.blend")


# ---- without Blender --------------------------------------------------------------

def test_neutral_keeps_paint_and_rolls_the_light_off():
    grey = V.neutral([[g] * 3 for g in np.linspace(0.0, 30.0, 400)])
    assert (np.diff(grey[:, 0]) >= -1e-12).all() and grey.max() < 1.0 and grey[0].max() == 0.0
    red = V.neutral((0.55, 0.05, 0.04))
    assert red[0] == pytest.approx(0.55 - (0.04 - 0.04 ** 2 / 0.16)) and red[0] > 20 * red[2]


def test_light_for_is_neutral_backwards():
    rng = np.random.default_rng(3)
    want = rng.uniform(0.02, 0.85, (2000, 3))
    got = V.encode(V.neutral(V.light_for(want)))
    assert np.abs(got - want).max() < 0.02


def test_delta_e_is_ciede2000():
    """Four pairs of Sharma, Wu, Dalal 2005 (table 1), turned into sRGB and back; same colour = 0."""
    assert V.delta_e((0.4, 0.2, 0.7), (0.4, 0.2, 0.7)) == 0.0
    assert V.delta_e((0, 0, 0), (1, 1, 1)) == pytest.approx(100.0, abs=0.01)
    real = V.lab
    try:
        V.lab = lambda c: np.asarray(c, float)                 # their table gives L*a*b* itself
        for a, b, want in (((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425),
                           ((50, 2.5, 0), (73, 25, -18), 27.1492),
                           ((50, 2.49, -0.001), (50, -2.49, 0.0009), 7.1792),
                           ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, 0.0447), 1.4441)):
            assert V.delta_e(a, b) == pytest.approx(want, abs=1e-4)
    finally:
        V.lab = real


def test_the_exposure_follows_only_while_it_is_the_apps():
    assert V.settle(0.0, 0.0, -1.0) == (-1.0, -1.0)
    assert V.settle(0.3, 0.0, -1.0) == (0.3, V.OWN) == V.settle(0.3, V.OWN, 0.0)       # the user's stays
    assert V.settle(-1.0, V.OWN, -1.0) == (-1.0, -1.0)         # … until it is the app's own number again
    assert V.settle(0.0, V.OLDER, -1.0) == (0.0, V.OLDER)      # an older project is left alone
    assert [V.start_exposure(b, "SUN", False) for b in ("COLOR", "FACTORY", "SKY", "SEA", "DECK", "QUAY")] == [0, 0, -1, -1, -1, -1]
    assert V.start_exposure("SEA", "OVERCAST", False) == 0.0 == V.start_exposure("SEA", "SUN", True)
    assert V.sun_glare(1.0, 45.0) == -1.0 and V.sun_glare(1.0, 0.0) == 0.0 == V.sun_glare(0.0, 45.0)


# ---- in Blender --------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture
def scene(app):
    app.ops.wm.read_factory_settings(use_empty=True)
    return app.context.scene


def _look(scene) -> tuple:
    s, v = scene.fresing, scene.view_settings
    return s.lighting, bool(s.true_colours), round(s.exposure, 3), v.view_transform, v.look, round(v.exposure, 3)


def test_a_new_project_starts_with_the_new_look(app, scene, tmp_path):
    from fresing_render.blender import world
    s = scene.fresing
    world.apply(scene, s)
    assert _look(scene) == ("PRODUCT", True, 0.0, *V.NEUTRAL, 0.0)
    path = str(tmp_path / "new.blend")
    app.ops.wm.save_as_mainfile(filepath=path)
    app.ops.wm.read_factory_settings(use_empty=True)
    app.ops.wm.open_mainfile(filepath=path)
    assert _look(app.context.scene) == ("PRODUCT", True, 0.0, *V.NEUTRAL, 0.0)
    s = app.context.scene.fresing
    s.true_colours = False
    assert app.context.scene.view_settings.view_transform == V.AGX[0]
    s.true_colours = True
    assert app.context.scene.view_settings.view_transform == V.NEUTRAL[0]


def test_the_sun_starts_a_stop_darker_unless_the_user_set_one(app, scene):
    s = scene.fresing
    for bg, want in (("SKY", -1.0), ("COLOR", 0.0), ("SEA", -1.0)):
        s.background = bg
        assert (s.exposure, round(scene.view_settings.exposure, 3)) == (want, want), bg
    s.sky_weather = "OVERCAST"
    assert s.exposure == 0.0
    s.sky_weather = "SUN"
    s.exposure = 0.3
    s.background = "COLOR"
    s.background = "SKY"
    assert s.exposure == pytest.approx(0.3)


def test_weather_takes_the_glare_off_and_gives_it_back(app, scene):
    s = scene.fresing
    s.background = "SKY"
    s.weather.hour = 12.0
    s.weather.enabled = True
    app.context.view_layer.update()
    assert s.exposure == 0.0 and scene["fr_wx_exposure"] == pytest.approx(-1.0, abs=0.1)
    s.exposure = 0.4                                          # the slider adds to it, no jump
    assert scene["fr_wx_exposure"] == pytest.approx(-1.0, abs=0.1)
    s.exposure = 0.0
    s.weather.hour = 23.0
    assert scene["fr_wx_exposure"] >= 0.0
    s.weather.enabled = False
    assert (s.exposure, round(scene.view_settings.exposure, 3)) == (-1.0, -1.0)


def test_an_exposure_of_the_users_own_stays_when_the_weather_comes_on(app, scene):
    s = scene.fresing
    s.background = "SKY"
    s.exposure = 0.3
    s.weather.hour, s.weather.enabled = 12.0, True
    assert s.exposure == pytest.approx(0.3) and scene["fr_wx_exposure"] == 0.0
    s.weather.enabled = False
    assert scene.view_settings.exposure == pytest.approx(0.3)


def _render(scene, path) -> np.ndarray:
    from fresing_render.blender import render
    s = scene.fresing
    s.out_format, s.out_custom_w, s.out_custom_h = "custom", 160, 90
    s.use_gpu = False
    render.render_still(scene, s, "draft", filepath=path)
    import bpy
    img = bpy.data.images.load(path)
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px


def test_an_older_project_gives_the_same_picture(app, tmp_path):
    """A project of 0.2.195 with a crane in it: its settings are untouched after opening, under a sky and with the
    weather on and off – and its picture is, bit for bit, the one the code of before made (AgX set by hand)."""
    path = str(tmp_path / "old.blend")
    shutil.copy(OLD, path)
    app.ops.wm.open_mainfile(filepath=path)
    scene = app.context.scene
    s = scene.fresing
    assert (s.lighting, s.true_colours, s.exposure, s.exposure_auto) == ("STUDIO", False, 0.0, V.OLDER)
    app.ops.fresing.import_step(filepath=CRANE, quality="draft")
    a = _render(scene, str(tmp_path / "a.png"))
    assert (scene.view_settings.view_transform, scene.view_settings.look) == V.AGX and scene.view_settings.exposure == 0.0
    from fresing_render.blender import view_colours
    keep = view_colours.apply
    try:
        def before(sc):                                          # render.apply_quality's own lines until 0855a
            sc.view_settings.view_transform = "AgX"
            sc.view_settings.look = "AgX - Medium High Contrast"
        view_colours.apply = before
        b = _render(scene, str(tmp_path / "b.png"))
    finally:
        view_colours.apply = keep
    assert np.array_equal(a, b)
    s.background = "SKY"
    assert s.exposure == 0.0 and scene.view_settings.exposure == 0.0
    s.weather.hour, s.weather.enabled = 12.0, True
    assert scene["fr_wx_exposure"] == 0.0
    s.weather.enabled = False
    assert s.exposure == 0.0 and scene.view_settings.exposure == 0.0
    s.true_colours = True
    c = _render(scene, str(tmp_path / "c.png"))
    s.true_colours = False
    assert not np.array_equal(b, c)
