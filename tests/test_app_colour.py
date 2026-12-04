"""Task 0477a: the app colour and the highlight colour as settings (``blender/app_colour.py``) – kept per user, the
lesson colour's one-time move, presets, Back to Fresing Green / the company's colour, what reads the colours."""

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import colours as C  # noqa: E402
from fresing_render.core import settings_file as sf  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("app colour")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "config é" / sf.FILE_NAME)
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture()
def store():
    from fresing_render.blender import highlight, prefs, settings_store
    path = settings_store.path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for f in os.listdir(os.path.dirname(path)):
        os.remove(os.path.join(os.path.dirname(path), f))
    _defaults(prefs.get())
    settings_store.forget()
    yield settings_store
    _defaults(prefs.get())
    settings_store.forget()
    highlight.set_colour(None)


def _defaults(p):
    from fresing_render.blender import app_colour, settings_store
    with app_colour.quiet():
        for name, kind in settings_store.spec().items():
            setattr(p, name, kind.default)
    app_colour.apply(p, force=True)


def _file(store, settings, version):
    with open(store.path(), "w", encoding="utf-8") as fh:
        json.dump({"format": sf.FORMAT, "version": version, "settings": settings}, fh)


def _restart(store):
    from fresing_render.blender import prefs
    _defaults(prefs.get())
    store.forget()
    assert store.load()
    return prefs.get()


def test_the_three_settings_with_fresing_green_and_the_highlight_in_the_app_colour(store):
    from fresing_render.blender import app_colour, prefs
    p = prefs.get()
    spec = store.spec()
    assert spec["app_colour"].type == "colour" and spec["highlight_same"].type == "bool"
    assert C.same(spec["app_colour"].default, C.DEFAULT) and spec["highlight_same"].default is True
    assert C.same(spec["lesson_colour"].default, C.DEFAULT)                  # the highlight colour of its own
    assert app_colour.app(p) == "#479B29" and app_colour.highlight_hex(p) == "#479B29"


def test_an_older_users_own_lesson_colour_becomes_the_highlight_colour_once(store):
    from fresing_render.blender import app_colour
    _file(store, {"lesson_colour": [0.8, 0.1, 0.4], "keep_sections": True}, version=1)
    p = _restart(store)
    assert p.highlight_same is False                                          # moved: the user keeps their colour
    assert C.same(app_colour.highlight_hex(p), (0.8, 0.1, 0.4))
    data = json.load(open(store.path(), encoding="utf-8"))
    assert data["version"] == sf.VERSION == 2 and data["settings"]["highlight_same"] is False
    p.highlight_same = True                                                   # the user goes back to the app colour
    store.save()
    p = _restart(store)                                                       # a version-2 file: never moved again
    assert p.highlight_same is True and app_colour.highlight_hex(p) == app_colour.app(p)


def test_no_move_for_fresing_green_or_a_newer_file(store):
    _file(store, {"lesson_colour": list(C.floats(C.DEFAULT))}, version=1)
    assert _restart(store).highlight_same is True
    _file(store, {"lesson_colour": [0.8, 0.1, 0.4]}, version=2)               # 0477a's own file: a choice, not a move
    assert _restart(store).highlight_same is True


def test_the_colours_are_kept_over_a_restart_and_only_what_changed_is_written(store):
    from fresing_render.blender import app_colour, prefs
    store.load()
    p = prefs.get()
    app_colour.set_preset("app", "blue", p)
    app_colour.set_preset("highlight", "violet", p)
    assert store.save()
    data = json.load(open(store.path(), encoding="utf-8"))["settings"]
    assert set(data) == {"app_colour", "highlight_same", "lesson_colour"}
    p = _restart(store)
    assert app_colour.app(p) == "#3D8BEB" and app_colour.highlight_hex(p) == "#8E6FD1"


def test_a_preset_back_and_the_readers_of_the_highlight_colour(store):
    from fresing_render.blender import app_colour, highlight, joint_show, prefs
    store.load()
    p = prefs.get()
    app_colour.set_preset("app", "violet", p)
    assert app_colour.app(p) == "#8E6FD1" and app_colour.highlight_hex(p) == "#8E6FD1"
    base, rider = joint_show.colours()                                        # the joint display, at its next draw
    assert C.same(base, "#8E6FD1") and C.same(rider, C.shades("#8E6FD1").rider)
    assert C.same(highlight.colour(), "#8E6FD1")                              # the lesson highlight
    assert not app_colour.is_back(p)
    assert app_colour.back_title() == "Back to Fresing Green"
    app_colour.back(p)
    assert app_colour.is_back(p) and app_colour.app(p) == "#479B29" and p.highlight_same
    assert C.same(highlight.colour(), "#479B29") and C.same(joint_show.colours()[0], "#479B29")


def test_an_own_colour_from_the_picker_and_one_like_a_marker(store):
    from fresing_render.blender import app_colour, highlight, prefs
    store.load()
    p = prefs.get()
    p.app_colour = (1.0, 0.0, 1.0)                                            # the lesson's button marker, exactly
    assert app_colour.app(p) == "#FF00FF"                                     # the user's choice is kept as it is
    assert C.is_safe(highlight.colour())                                      # what is drawn is nudged off it
    assert all(C.is_safe(getattr(app_colour.shades(p), n)) for n in ("fill", "line", "rider", "icon"))


def test_a_company_set_up_gives_the_start_colour_and_back_returns_to_it(store, monkeypatch):
    from fresing_render.blender import app_colour, locations, prefs
    from fresing_render.core import locations as L
    s = L.Setup(id="acme", name="ACME", label="ACME", settings={"app_colour": "#8E6FD1", "highlight_colour": [0.24, 0.55, 0.92]})
    monkeypatch.setattr(locations, "setups", lambda: [(s, "", "")])
    store.load()
    p = prefs.get()
    assert app_colour.back_title() == "Back to ACME's colour"
    app_colour.set_preset("app", "green", p)
    app_colour.back(p)
    assert app_colour.app(p) == "#8E6FD1" and not p.highlight_same
    assert C.same(app_colour.highlight_hex(p), (0.24, 0.55, 0.92)) and app_colour.is_back(p)


def test_the_colours_tab_draws_after_side_panel(store):
    from fresing_render.blender import app_colour, prefs, ui_settings
    keys = list(ui_settings.KEYS)
    assert keys.index("colours") == keys.index("panel") + 1
    p = prefs.get()
    p.highlight_same = False
    assert "colours" in ui_settings.draw_all(bpy.context)
    app_colour.back(p)


def test_the_hub_cards_main_button_and_bar_take_the_button_shade(store):
    from fresing_render.blender import app_colour, hub_progress, place_popups, prefs
    store.load()
    p = prefs.get()
    app_colour.set_preset("app", "violet", p)
    fill = C.shades("#8E6FD1").fill
    for main, hover in (hub_progress.main_colours(), place_popups.main_colours()):
        assert C.same(main[:3], fill) and main[3] == 1.0
        assert C.luminance(hover[:3]) > C.luminance(main[:3])
    app_colour.back(p)
    assert C.same(hub_progress.main_colours()[0][:3], C.shades(C.DEFAULT).fill)
