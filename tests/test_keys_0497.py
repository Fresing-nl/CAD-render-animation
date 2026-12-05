"""Task 0497 (0484 row 9; 0485 rows 6, 13, 16, 19, 25, 26): Alt+H, the stops panel, the tester's entry, T / N, the
Fresing menu's Unlock…, text places, Space in the Client view. Blender as a module: the key lists, the operators' polls
and the menu's row order; the keys pressed in a window are not tested here."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, lock, ops_tour, ui_tour, workspaces  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")
MODES = (("Essentials", True, False), ("All functions", True, False), ("Full access", False, False),
         ("Client view", True, True))      # (workspace, keys quiet, client)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    yield sc
    workspaces.switch(sc, "All functions")


def _switch(sc, name):
    try:
        workspaces.switch(sc, name)
    except Exception:  # noqa: BLE001 - a workspace this build does not have
        pytest.skip(name)


def test_alt_h_is_the_apps_show_all_outside_full_access(crane):
    boom = next(o for o in crane.objects if o.get(build.PROP_NAME) == "BOOM")
    assert ("Object Mode", "EMPTY", "H", {"alt": True}, "fresing.show_all_key", {}) in lock.CLIENT_APP_KEYS
    for name, quiet, client in MODES:
        _switch(crane, name)
        assert bpy.ops.fresing.show_all_key.poll() is (quiet and not client), name
        assert bpy.ops.fresing.cv_hide_key.poll() is False        # no 3D view here: the Client view's keys need one
    _switch(crane, "All functions")
    assert bpy.ops.fresing.ctx_hide("EXEC_DEFAULT", part=boom.name) == {"FINISHED"}
    assert any(o.hide_viewport or o.hide_get() or o.get("fr_hidden") for o in crane.objects)
    assert bpy.ops.fresing.show_all_key() == {"FINISHED"}
    assert not any(o.get("fr_hidden") for o in crane.objects)
    assert not boom.hide_viewport and not boom.get("fr_hidden")


def test_t_and_n_are_swallowed_outside_full_access(crane):
    keys = {(n, k, tuple(sorted(m.items()))) for n, _sp, k, m, _w in lock.BLENDER_KEYS}
    assert {("3D View Generic", "T", ()), ("3D View Generic", "N", ())} <= keys
    wanted = {(w[0], w[2], tuple(sorted(w[3])), w[4]) for w in lock._wanted()}
    for k in ("T", "N"):                       # swallowed once, by the Blender-key operator
        assert [w for w in wanted if w[:2] == ("3D View Generic", k)] == [("3D View Generic", k, (), "fresing.blender_key")]
    for name, quiet, _client in MODES:
        _switch(crane, name)
        assert bpy.ops.fresing.blender_key.poll() is quiet, name
    _switch(crane, "All functions")


def test_the_app_keys_stay(crane):
    own = {(k, tuple(sorted(m.items()))): op for _n, _sp, k, m, op, _p in lock.APP_KEYS}
    assert own[("M", ())] == "fresing.measure_key" and own[("G", ())] == "fresing.move_key"
    assert own[("F12", ())] == "fresing.key_render"


class _Area:
    def __init__(self, kind):
        self.type = kind


class _Ctx:
    def __init__(self, kind=None, screen=None):
        self.area = _Area(kind) if kind else None
        self.window = type("W", (), {"screen": screen})() if screen is not None else None


def test_keys_pass_in_a_file_browser_and_the_apps_own_windows():
    assert not lock.typing_place(_Ctx("VIEW_3D"))
    assert lock.typing_place(_Ctx("FILE_BROWSER"))      # Ctrl+A in the Import STEP window's path field
    assert lock.typing_place(_Ctx("TEXT_EDITOR"))
    from fresing_render.blender import ops_setup
    assert not lock.typing_place(_Ctx("VIEW_3D", {}))
    assert lock.typing_place(_Ctx("VIEW_3D", {ops_setup.FORM_MARK: 1}))      # a function window
    assert lock.typing_place(_Ctx("VIEW_3D", {ops_setup.SETTINGS_MARK: 1}))


def test_the_swallowing_operators_poll_off_in_a_typing_place(crane, monkeypatch):
    for name, quiet, client in MODES:
        _switch(crane, name)
        monkeypatch.setattr(lock, "typing_place", lambda c: False)
        assert bpy.ops.fresing.blender_key.poll() is quiet, name
        assert bpy.ops.fresing.client_locked.poll() is client, name
        monkeypatch.setattr(lock, "typing_place", lambda c: True)
        assert not bpy.ops.fresing.blender_key.poll(), name
        assert not bpy.ops.fresing.client_locked.poll(), name
        assert not bpy.ops.fresing.space_key.poll(), name
    _switch(crane, "All functions")


def test_space_in_the_client_view_does_not_play(crane):
    for name, _quiet, client in MODES:
        _switch(crane, name)
        assert bpy.ops.fresing.space_key.poll() is client, name
    _switch(crane, "Client view")
    try:
        frame = crane.frame_current
        assert bpy.ops.fresing.space_key() == {"FINISHED"}
        assert not bpy.context.screen.is_animation_playing and crane.frame_current == frame
    finally:
        _switch(crane, "All functions")


def test_the_stops_panel_is_not_in_the_client_view(crane, monkeypatch):
    from fresing_render.blender import tour
    monkeypatch.setattr(tour, "is_tour", lambda scene: True)
    ctx = bpy.context
    for name, _quiet, client in MODES:
        _switch(crane, name)
        assert ui_tour.FRESING_PT_tour.poll(ctx) is (not client), name


def test_the_tester_has_a_name_of_its_own():
    assert ops_tour.FRESING_OT_tour_test.bl_label == "Test the app – OK / Problem…"     # task 0521 (P7)
    assert ops_tour.FRESING_OT_tour_take.bl_label == "Open the Learning hub"


def test_the_fresing_menus_rows_never_move(crane):
    """Unlock… is drawn in every mode, at the end; greyed (its poll) outside the Client view."""
    from fresing_render.blender import ui_topbar

    class Layout:
        operator_context = ""

        def __init__(self, rows):
            self.rows = rows

        def operator(self, idname, **kw):
            self.rows.append(idname)
            return type("Op", (), {})()

        def separator(self, **kw):
            pass

        def row(self, **kw):
            return Layout(self.rows)

        def label(self, **kw):
            pass

        def menu(self, name, **kw):
            self.rows.append(name)

    seen = {}
    for name, _q, client in MODES:
        _switch(crane, name)
        rows = []
        menu = type("M", (), {"layout": Layout(rows)})()
        ui_topbar.TOPBAR_MT_fresing.draw(menu, bpy.context)
        seen[client] = rows
        assert rows[-1] == "fresing.client_unlock", name
        assert bpy.ops.fresing.client_unlock.poll() is client, name
    assert seen[True] == seen[False]
    _switch(crane, "All functions")
