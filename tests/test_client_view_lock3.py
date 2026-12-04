"""Task 0421 (bug hunt 10 rows 3, 13, 19's Space, 20): the Client view's lock, round 3.

Here (Blender as a module, no window, no key presses): the key lists – Blender's editor keys (Shift+F1 … F12 but
Shift+F5), Ctrl+G, Ctrl+L, Shift+S and F9 swallowed outside Full access; T, N and Ctrl+Space in the Client view; H /
Shift+H / Alt+H, Space and F11 the app's there –, Show all after a Blender hide (a project saved empty opens with its
parts back at Show all, helpers stay hidden), Space after a lead motion (Back to start, the Build back). The keys
pressed in a window: tools/ui_test_client_keys.py."""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, context_menu, lead_motions, lock, tour,  # noqa: E402
                                    workspaces)
from fresing_render.blender.lessons import crane as crane_lesson  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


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


def _keys(table):
    return {(n, k, tuple(sorted(m.items()))) for n, _sp, k, m, *_rest in table}


def test_blenders_editor_keys_and_menus_are_swallowed_outside_full_access():
    keys = _keys(lock.BLENDER_KEYS)
    for f in ("F1", "F2", "F3", "F4", "F6", "F7", "F8", "F9", "F10", "F11", "F12"):
        assert ("Window", f, (("shift", True),)) in keys, f
    assert ("Window", "F5", (("shift", True),)) not in keys           # Shift+F5 = the 3D view: the way back
    for want in (("Object Mode", "G", (("ctrl", True),)), ("Object Mode", "L", (("ctrl", True),)),
                 ("3D View", "S", (("shift", True),)), ("Screen", "F9", ())):
        assert want in keys, want
    labels = {lock.key_label(k, m) for _n, _sp, k, m, _w in lock.BLENDER_KEYS}
    assert {"Shift+F4", "Shift+F7", "Shift+F11", "Shift+F12", "Ctrl+G", "Ctrl+L", "Shift+S", "F9"} <= labels


def test_t_n_and_ctrl_space_are_swallowed():
    keys = {(n, k, tuple(sorted(m.items()))) for n, _sp, k, m in lock._KEYS}
    assert ("Screen", "SPACE", (("ctrl", True),)) in keys           # the Client view only
    blender = _keys(lock.BLENDER_KEYS)                  # task 0497: T and N outside Full access, the Client view too
    assert {("3D View Generic", "T", ()), ("3D View Generic", "N", ())} <= blender


def test_the_client_views_own_keys_are_added():
    app = {(k, tuple(sorted(m.items()))): (op, p) for _n, _sp, k, m, op, p in lock.CLIENT_APP_KEYS
           if op != "fresing.show_all_key"}               # task 0497: the same Alt+H outside the Client view
    assert app[("H", ())] == ("fresing.cv_hide_key", {"mode": "HIDE"})
    assert app[("H", (("shift", True),))] == ("fresing.cv_hide_key", {"mode": "ONLY"})
    assert app[("H", (("alt", True),))] == ("fresing.cv_hide_key", {"mode": "ALL"})
    assert app[("SPACE", ())][0] == "fresing.space_key"
    assert app[("F11", ())][0] == "fresing.key_last_render"
    wanted = {(w[4], w[2]) for w in lock._wanted()}
    assert {("fresing.cv_hide_key", "H"), ("fresing.space_key", "SPACE"), ("fresing.key_last_render", "F11")} <= wanted
    for op in ("fresing.cv_hide_key", "fresing.space_key", "fresing.key_last_render"):
        assert lock.allowed(op), op


def test_the_h_keys_pass_on_to_blender_outside_the_client_view(crane):
    assert not bpy.ops.fresing.cv_hide_key.poll()       # Blender's H then (no 3D view here either)
    assert not bpy.ops.fresing.space_key.poll()


def test_show_all_brings_back_parts_blenders_hide_left_hidden_but_never_helpers(crane):
    """Row 3: Shift+H in the Client view (Blender's, before 0421) hid all parts in the view; Show all did nothing and the
    project was saved empty. Show all now brings them back; Alt+H also showed the joint and cylinder helpers."""
    parts = [o for o in crane.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    helper = bpy.data.objects.new("Joint Boom (motion)", None)
    crane.collection.objects.link(helper)
    helper.hide_set(True)
    for o in parts:
        o.hide_set(True)                                # as Blender's Shift+H / H left them
    workspaces.switch(crane, "Client view")
    try:
        assert context_menu.anything_hidden(crane)      # the menu offers Show all
        assert set(context_menu.stray_hidden(crane)) == set(parts)
        assert bpy.ops.fresing.ctx_show_all() == {"FINISHED"}
        assert not any(o.hide_get() for o in parts)
        assert helper.hide_get()                        # helpers never show
        assert not context_menu.anything_hidden(crane)
        boom = next(o for o in parts if o.get("fr_name") == "BOOM")
        assert bpy.ops.fresing.ctx_only(part=boom.name) == {"FINISHED"}
        assert context_menu.show_all_client(crane) > 0  # Alt+H's work: what Show only hid comes back
        assert not any(o.hide_get() for o in parts)
    finally:
        workspaces.switch(crane, "All functions")
    # the project's own hides (renders too) are not "stray": Show all in the Client view leaves Show only / Hide alone
    boom = next(o for o in parts if o.get("fr_name") == "BOOM")
    bpy.ops.fresing.ctx_hide(part=boom.name)
    assert boom.hide_get() and boom.hide_render and boom not in context_menu.stray_hidden(crane)
    bpy.ops.fresing.ctx_show_all()


def test_space_after_a_lead_motion_puts_the_build_back(crane):
    """Row 19's Space: while a lead motion has set the Build aside in the Client view, Space ran the playhead with
    nothing moving. Now it does Back to start (the Build comes back) and plays."""
    sc = crane
    tour._boom_joint(sc)
    crane_lesson._trolley(sc)
    lm = lead_motions.add(sc, "Boom and trolley", [core.Row("Boom", 0.0, math.radians(30), 0, 60),
                                                   core.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")])
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    lead_motions.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=2.0, use_from=True)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    workspaces.switch(sc, "Client view")
    try:
        assert bpy.ops.fresing.space_key.poll()         # task 0497: Space never plays the timeline here (Play does)
        lm.position = 100.0
        assert lead_motions.set_aside(sc) and not animation.has_keys(sc)
        assert bpy.ops.fresing.space_key.poll()
        assert bpy.ops.fresing.space_key() == {"FINISHED"}
        assert animation.has_keys(sc) and not lead_motions.set_aside(sc)
        assert lm.position == pytest.approx(0.0)
    finally:
        workspaces.switch(sc, "All functions")


def test_f11_says_so_before_anything_was_rendered(crane):
    was = lock.RENDERED[0]
    try:
        lock.RENDERED[0] = False
        assert bpy.ops.fresing.key_last_render.poll()        # outside Full access: the app's line, no empty window
        assert bpy.ops.fresing.key_last_render() == {"FINISHED"}
        lock._on_render_done(crane)
        assert not bpy.ops.fresing.key_last_render.poll()    # then Blender's F11 shows the picture
        workspaces.switch(crane, "Full access")
        lock.RENDERED[0] = False
        assert not bpy.ops.fresing.key_last_render.poll()    # Full access keeps Blender's F11
    finally:
        lock.RENDERED[0] = was
        workspaces.switch(crane, "All functions")


def test_measure_size_in_the_client_view_is_the_clicked_part_or_the_whole_model(crane):
    """Row 8: Measure > Size stayed "select a part …" in the Client view, where nothing can be selected."""
    from fresing_render.blender import measure
    ctx = bpy.context
    for o in list(ctx.selected_objects):
        o.select_set(False)
    assert measure.selection_size(ctx) is None           # outside the Client view: still "select a part"
    boom = next(o for o in crane.objects if o.get("fr_name") == "BOOM")
    context_menu.select(ctx, context_menu.target_of(crane, boom), boom)      # as a left click selects it
    boom_size = measure.selection_size(ctx)
    for o in list(ctx.selected_objects):
        o.select_set(False)
    workspaces.switch(crane, "Client view")
    try:
        assert lock.ON[0] and not ctx.selected_objects and lock.LAST_PICK[0] == ""   # the old selection is no click
        whole = measure.selection_size(ctx)
        assert whole is not None and all(w >= b - 1e-6 for w, b in zip(whole, boom_size))
        assert whole[0] > boom_size[0] + 1e-3 or whole[2] > boom_size[2] + 1e-3
        boom.hide_select = False                           # a click: Blender selects it, the lock takes it back
        boom.select_set(True)
        ctx.view_layer.objects.active = boom
        lock.hold()
        assert not ctx.selected_objects and lock.LAST_PICK[0] == boom.name
        assert measure.selection_size(ctx) == pytest.approx(boom_size, abs=1e-6)
        assert "select" not in measure.size_line(ctx)
    finally:
        workspaces.switch(crane, "All functions")
