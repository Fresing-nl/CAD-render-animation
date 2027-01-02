"""Task 0549b: the app's look – Dark · Fresing Light · Follow Windows.

Pure part (``core/modes.py``): the tables against 0549a's measured grounds and the owner's pick 3, Windows' value
(1 / 0 / missing / a failed read), the choice. Blender part (``blender/modes.py``, Blender as a module): a switch sets
the theme and puts it back exactly, the app colour stays on top, the Follow Windows timer exists only while picked,
the start order, the tab key, the choice kept over a restart (the settings file), and a project never holds it.
"""

import os
import time

import pytest
import steady

from fresing_render.core import colours as C
from fresing_render.core import modes as M
from fresing_render.core import modes_themes as T
from fresing_render.core import ui_colours as U


# ---------------------------------------------------------------------------
# the tables (no Blender)
# ---------------------------------------------------------------------------

def test_every_table_holds_the_same_fields():
    assert set(M.DARK) == set(M.BLENDER_LIGHT) == set(M.FRESING_LIGHT) == set(M.FIELDS)
    assert len(M.FIELDS) >= 300                     # Blender Light changes ~342 fields against Dark (5.2.3)
    assert set(T.DARK) == set(T.LIGHT)


def test_the_tables_give_0549a_s_measured_grounds():
    assert M.ground(M.DARK_KEY) == U.DARK
    assert M.ground("BLENDER_LIGHT") == U.LIGHT


def test_fresing_light_is_blender_light_with_black_text_and_a_c4_side_panel():
    g = M.ground(M.LIGHT_KEY)
    assert g.panel == "#C4C4C4" and g.text == "#000000"
    assert g.light and not M.ground(M.DARK_KEY).light
    t = M.FRESING_LIGHT
    assert M.hex_of(t["user_interface.panel_text"]) == "#000000"
    # the rest of the panel group moved the same way (lighter), the alpha kept
    assert C.luminance(M.hex_of(t["user_interface.panel_back"])) > C.luminance(
        M.hex_of(M.BLENDER_LIGHT["user_interface.panel_back"]))
    assert t["regions.sidebars.back"][3] == M.BLENDER_LIGHT["regions.sidebars.back"][3]
    # only dark texts went darker: a field that is not a text, and the accent, are Blender Light's
    for path in ("user_interface.wcol_regular.inner",
                 "view_3d.space.gradients.high_gradient", "topbar.space.header"):
        assert t[path] == M.BLENDER_LIGHT[path], path
    changed = [p for p in M.FIELDS if M.FRESING_LIGHT[p] != M.BLENDER_LIGHT[p]]
    assert all(p.rsplit(".", 1)[-1] in M.TEXT_ENDS or p in M.PANEL_FIELDS for p in changed)
    for p in changed:
        if p.rsplit(".", 1)[-1] in M.TEXT_ENDS:
            assert C.luminance(M.hex_of(M.FRESING_LIGHT[p])) <= C.luminance(M.hex_of(M.BLENDER_LIGHT[p])), p


def test_fresing_light_reads():
    """The study's checks (0549 ``modes_proto.check``): text on the panel and buttons ≥ 4.5 : 1, grey hints ≥ 3 : 1."""
    t = {p: M.hex_of(v) for p, v in M.FRESING_LIGHT.items() if M._is_colour(v)}
    panel = t["regions.sidebars.back"]
    assert C.contrast(t["user_interface.panel_text"], panel) >= 4.5
    assert C.contrast(t["user_interface.wcol_regular.text"], t["user_interface.wcol_regular.inner"]) >= 4.5
    hint = C.mix(t["user_interface.panel_text"], panel, 0.5)
    assert C.contrast(hint, panel) >= 3.0           # Blender Light's own: 2.7 (the study's red line)
    blender_hint = C.mix(M.hex_of(M.BLENDER_LIGHT["user_interface.panel_text"]),
                         M.hex_of(M.BLENDER_LIGHT["regions.sidebars.back"]), 0.5)
    assert C.contrast(blender_hint, M.hex_of(M.BLENDER_LIGHT["regions.sidebars.back"])) < 3.0


def test_the_app_colour_s_fields_are_never_a_mode_s():
    pytest.importorskip("bpy")
    from fresing_render.blender import app_colour
    owned = {f"{p}.{f}" for p, f in app_colour.FIELDS} | {f"{p}.{f}" for p, f, _s in app_colour.EXTRA_FIELDS}
    assert owned == set(M.ACCENT)
    assert not owned & set(M.FIELDS)


def test_changes_are_only_what_differs():
    assert M.changes(dict(M.DARK), M.DARK_KEY) == {}
    diff = M.changes(dict(M.DARK), M.LIGHT_KEY)
    assert set(diff) == {p for p in M.FIELDS if M.DARK[p] != M.FRESING_LIGHT[p]}
    assert M.changes(dict(M.FRESING_LIGHT), M.LIGHT_KEY) == {}
    # rounding noise of a theme read back is no change
    noisy = {p: (tuple(x + 0.0004 for x in v) if M._is_colour(v) else v) for p, v in M.DARK.items()}
    assert M.changes(noisy, M.DARK_KEY) == {}


@pytest.mark.parametrize("value, mode", [(1, M.LIGHT_KEY), (0, M.DARK_KEY), (2, M.LIGHT_KEY), ("x", None), ("1", None),
                                         (b"\x01\x00\x00\x00", None), (None, None)])
def test_windows_value(value, mode):
    assert M.windows_light(lambda: value) == mode


def test_windows_value_missing_is_dark_and_a_failed_read_keeps_the_look():
    def missing():
        raise FileNotFoundError(2, "The system cannot find the file specified")

    def denied():
        raise PermissionError(5, "Access is denied")

    assert M.windows_light(missing) == M.DARK_KEY
    assert M.windows_light(denied) is None
    assert M.resolved(M.FOLLOW_KEY, None, M.LIGHT_KEY) == M.LIGHT_KEY
    assert M.resolved(M.FOLLOW_KEY, None, M.DARK_KEY) == M.DARK_KEY
    assert M.resolved(M.FOLLOW_KEY, M.LIGHT_KEY, M.DARK_KEY) == M.LIGHT_KEY


def test_choices():
    assert [k for k, _t, _d in M.CHOICES] == [M.DARK_KEY, M.LIGHT_KEY, M.FOLLOW_KEY]
    assert M.resolved(M.DARK_KEY) == M.DARK_KEY and M.resolved(M.LIGHT_KEY) == M.LIGHT_KEY
    assert M.resolved("nonsense") == M.DARK_KEY
    assert M.table("nonsense") is M.DARK


def test_notes_speak_of_the_ground_in_use():
    light = M.ground(M.LIGHT_KEY)
    assert M.notes("#479B29", U.DARK) == C.notes("#479B29")
    words = " ".join(M.notes("#F0F040", light))
    assert "dark panel" not in words and "light panel" in words


# ---------------------------------------------------------------------------
# in Blender (as a module)
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    import fresing_render
    from fresing_render.core import settings_file as sf
    d = tmp_path_factory.mktemp("look")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "config é" / sf.FILE_NAME)
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield
    from fresing_render.blender import modes
    modes.use(M.DARK_KEY)
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def _theme(path):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def _hex(path):
    return C.hexc(C.rgb(tuple(_theme(path))[:3]))


def test_switch_both_ways_puts_every_field_back(addon):
    from fresing_render.blender import app_colour, modes, ui_colours
    modes.use(M.DARK_KEY)
    before = modes.read_now()
    assert M.changes(before, M.DARK_KEY) == {}      # Blender's default theme = the Dark table
    accent = app_colour.theme_colour()
    modes.use(M.LIGHT_KEY)
    assert modes.shown() == M.LIGHT_KEY
    assert ui_colours.ground() == M.ground(M.LIGHT_KEY)
    assert _hex("regions.sidebars.back") == "#C4C4C4" and _hex("user_interface.wcol_regular.text") == "#000000"
    # the app colour's fields are not the mode's: the switch left them as they were
    assert app_colour.theme_colour() == accent
    # task 0791: the clock of one switch swung to 237 and 303 ms on a busy runner: its work, best of three (task 0745)
    turn = iter([M.DARK_KEY, M.LIGHT_KEY] * 3)
    work, y = steady.best(lambda: modes.use(next(turn)), 3, clock=time.thread_time)
    assert steady.scaled(work, y) < 0.2
    modes.use(M.DARK_KEY)
    after = modes.read_now()
    assert M.changes(after, M.DARK_KEY) == {}
    assert ui_colours.ground() == U.DARK
    assert app_colour.theme_colour() == accent


def test_the_palette_follows_the_switch(addon):
    from fresing_render.blender import modes, ui_colours
    modes.use(M.LIGHT_KEY)
    light = ui_colours.palette()
    modes.use(M.DARK_KEY)
    dark = ui_colours.palette()
    assert light.app.line != dark.app.line           # 0549a's darker line shade on the light panel
    assert dark.app.line == C.shades(dark.app.base).line


class _Timers:
    def __init__(self):
        self.on = set()

    def register(self, fn, **kw):
        assert kw["first_interval"] == M.FOLLOW_SECONDS
        self.on.add(fn)

    def unregister(self, fn):
        self.on.remove(fn)

    def is_registered(self, fn):
        return fn in self.on


def test_follow_windows_timer_only_while_picked(addon, monkeypatch):
    from fresing_render.blender import modes
    fake = _Timers()
    monkeypatch.setattr(modes, "TIMERS", fake)
    monkeypatch.setattr(modes, "_background", lambda: False)        # as in the app's own window
    modes.use(M.DARK_KEY)
    assert not modes.timer_on()
    modes.use(M.FOLLOW_KEY)
    assert fake.on == {modes._tick}
    modes.use(M.LIGHT_KEY)
    assert not fake.on
    modes.use(M.FOLLOW_KEY)
    modes.use(M.DARK_KEY)
    assert not fake.on
    monkeypatch.setattr(modes, "_background", lambda: True)         # a background run never makes one
    modes.use(M.FOLLOW_KEY)
    assert not fake.on
    modes.use(M.DARK_KEY)


def test_tick_follows_windows_and_ends_when_another_look_is_picked(addon, monkeypatch):
    from fresing_render.blender import modes
    modes.use(M.DARK_KEY)
    monkeypatch.setattr(modes, "choice", lambda p=None: M.FOLLOW_KEY)
    monkeypatch.setattr(modes, "windows_mode", lambda: M.LIGHT_KEY)
    assert modes._tick() == M.FOLLOW_SECONDS
    assert modes.shown() == M.LIGHT_KEY
    monkeypatch.setattr(modes, "windows_mode", lambda: None)            # a failed read: the look stays
    assert modes._tick() == M.FOLLOW_SECONDS and modes.shown() == M.LIGHT_KEY
    monkeypatch.setattr(modes, "windows_mode", lambda: M.DARK_KEY)
    modes._tick()
    assert modes.shown() == M.DARK_KEY
    monkeypatch.setattr(modes, "choice", lambda p=None: M.DARK_KEY)
    assert modes._tick() is None                                         # picked another look: the timer ends


def test_a_tick_that_fails_never_raises(addon, monkeypatch):
    from fresing_render.blender import modes
    monkeypatch.setattr(modes, "choice", lambda p=None: M.FOLLOW_KEY)

    def boom():
        raise RuntimeError("no registry")
    monkeypatch.setattr(modes, "windows_mode", boom)
    assert modes._tick() == M.FOLLOW_SECONDS


def test_a_tick_without_settings_keeps_the_timer(addon, monkeypatch):
    """Independent review: settings out of reach for a moment must not end Follow Windows for good."""
    from fresing_render.blender import modes
    monkeypatch.setattr(modes, "_prefs", lambda: None)
    assert modes._tick() == M.FOLLOW_SECONDS


def test_follow_windows_off_windows_is_dark(addon):
    from fresing_render.blender import modes
    if os.name == "nt":
        pytest.skip("reads the real registry on Windows")
    modes.use(M.LIGHT_KEY)
    modes.use(M.FOLLOW_KEY)
    assert modes.shown() == M.DARK_KEY and modes.now_words() == "now: Dark"
    assert modes.menu_text() == "Look: Follow Windows (now: Dark)"
    assert not modes.timer_on()                     # a background run makes no timer
    modes.use(M.DARK_KEY)


def test_the_choice_is_kept_over_a_restart(addon):
    import json
    from fresing_render.blender import modes, prefs, settings_store
    modes.use(M.LIGHT_KEY)
    settings_store.sync()
    with open(settings_store.path(), encoding="utf-8") as fh:
        assert json.load(fh)["settings"]["look_mode"] == M.LIGHT_KEY
    from fresing_render.blender import app_colour
    with app_colour.quiet():
        prefs.get().look_mode = M.DARK_KEY        # what Blender's defaults give at the next start
    settings_store.forget()
    settings_store.load()
    assert prefs.get().look_mode == M.LIGHT_KEY
    modes.use(M.DARK_KEY)
    settings_store.sync()


def test_start_order_look_before_the_app_colour():
    src = open(os.path.join(os.path.dirname(M.__file__), "..", "__init__.py"), encoding="utf-8").read()
    reg = src[src.index("def register"):]
    assert reg.index("_look.register()") < reg.index("app_colour.register()") < reg.index("handlers.register()")
    from fresing_render.blender import modes
    for lst, fn in modes.HANDLERS():
        assert fn is modes._after_load
    assert bpy.app.handlers.load_factory_startup_post in [h for h, _f in modes.HANDLERS()]


def test_the_tab_key_stays_colours():
    from fresing_render.blender import ui_settings
    entry = ui_settings.tab("colours")
    assert entry is not None and entry[1] == "Look"
    assert "look" not in ui_settings.KEYS


def test_the_menu_leaves_units_and_look_to_settings():
    src = open(os.path.join(os.path.dirname(M.__file__), "..", "blender", "ui_topbar.py"), encoding="utf-8").read()
    assert "ui_units.draw_menu_line" not in src and "_look.draw_menu_line" not in src


def test_a_project_never_holds_the_look(addon, tmp_path):
    from fresing_render.blender import modes
    modes.use(M.LIGHT_KEY)
    f = str(tmp_path / "look.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    modes.use(M.DARK_KEY)
    bpy.ops.wm.open_mainfile(filepath=f)
    assert modes.shown() == M.DARK_KEY and modes.choice() == M.DARK_KEY
    assert not any("look" in k for sc in bpy.data.scenes for k in sc.keys())


# ---- task 0709: Light mode contrast (0668 BC 1-4) ----------------------------------------------------------------

def _ratio(a, b):
    from fresing_render.core import colours as C
    return C.contrast(a, b)


def test_a_header_text_reads_on_its_own_header_in_fresing_light():
    """BC 2: the node editor's header text (#EEEEEE) and every 'highlight' text were light on a light header (1.8–2.9:1)."""
    t = M.FRESING_LIGHT
    heads = [p for p in t if p.endswith(".space.header")]
    assert len(heads) > 15
    for p in heads:
        pre = p[:-len("header")]
        g = M.hex_of(t[p])
        if M._lightness(g) < 0.5:
            continue
        for fld in ("header_text", "header_text_hi"):
            if pre + fld in t:
                assert _ratio(M.hex_of(t[pre + fld]), g) >= 4.5, (pre + fld)
    assert "node_editor.space.header_text" in t and "topbar.space.header_text_hi" in t


def test_a_text_on_a_dark_editor_back_is_not_darkened_in_fresing_light():
    """BC 3: the Video editor's text went from #747474 to #5A5A5A on its dark back (2.62 -> 1.78:1)."""
    p = "sequence_editor.space.text"
    assert M.hex_of(M.FRESING_LIGHT[p]) == M.hex_of(M.BLENDER_LIGHT[p])
    assert _ratio(M.hex_of(M.FRESING_LIGHT[p]), M.hex_of(M.FRESING_LIGHT["sequence_editor.space.back"])) >= 2.6
    # a text on a light back still goes black
    assert M.hex_of(M.FRESING_LIGHT["properties.space.text"]) == "#000000"
