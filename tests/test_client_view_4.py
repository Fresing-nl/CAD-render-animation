"""Client view round 4 (task 0449): the customer stays in the customer's project.

B2 row 3 – no Learning hub, lesson, test tour or demo in the Client view; B2 row 2 (owner's pick P1) – the Workspace
list there offers no way out, only Fresing > Unlock… leaves it, after a question; B2 row 14 (owner's pick P2) – the File
menu has only Save, which says it opens in the Client view with this pose; B3 row 7 – a list row's right-click menu has
no Insert Keyframe / Add Driver lines and, on the parts tree, the app's own lines on top."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    addon_utils.enable("cycles", default_set=True)
    os.environ["FRESING_WORKSPACES_DIR"] = str(tmp_path_factory.mktemp("lib") / "Workspaces")
    fresing_render.register()
    yield
    fresing_render.unregister()
    os.environ.pop("FRESING_WORKSPACES_DIR", None)


def _client():
    from fresing_render.blender import lock, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    workspaces.switch(sc, "All functions")
    assert not lock.ON[0]
    workspaces.switch(sc, "Client view")
    assert lock.ON[0] and workspaces.locked(sc)
    return sc


def _leave(sc):
    from fresing_render.blender import workspaces
    workspaces.switch(sc, "All functions")


def test_row3_the_client_view_has_no_learning_hub_lesson_tour_or_demo():
    from fresing_render.blender import lock, workspaces
    sc = _client()
    try:
        assert workspaces.panel_hidden(sc, "FRESING_PT_hub")
        assert not bpy.types.FRESING_PT_hub.poll(bpy.context)
        assert not bpy.types.FRESING_PT_lesson.poll(bpy.context)
        for name in ("learn_lessons", "learn_view", "learn_window", "hub_mode", "hub_show", "tour_take", "tour_make",
                     "tour_open", "tour_go", "demo_make", "demo_open"):
            assert not lock.allowed(f"fresing.{name}"), name
            assert not getattr(bpy.ops.fresing, name).poll(), name
        with pytest.raises(RuntimeError, match="Unlock"):
            bpy.ops.fresing.hub_mode(mode="SHOW")
    finally:
        _leave(sc)
    assert not workspaces.panel_hidden(sc, "FRESING_PT_hub")       # elsewhere the hub is there as before
    assert bpy.ops.fresing.learn_lessons.poll()


def test_row2_the_workspace_list_has_no_way_out_and_unlock_asks_then_leaves():
    from fresing_render.blender import lock, ops_workspace, workspaces
    sc = _client()
    try:
        top, rest = ops_workspace.menu_rows(sc)
        names = [r[0] for r in top + rest]
        assert "Client view" in names and "Full access" not in names and "All functions" not in names
        assert ops_workspace.leaves_lock(sc, "Full access") and not ops_workspace.leaves_lock(sc, "Client view")
        # a click on a workspace without the lock (the menu and the buttons press with invoke) is refused, the lock
        # stays (Blender as a module has no window, so its INVOKE_DEFAULT runs execute: invoke is called here)
        said = []
        stub = types.SimpleNamespace(name="Full access", report=lambda kind, text: said.append(text))
        assert ops_workspace.FRESING_OT_workspace_pick.invoke(stub, bpy.context, None) == {"CANCELLED"}
        assert ops_workspace.FRESING_OT_workspace_all.invoke(stub, bpy.context, None) == {"CANCELLED"}
        assert len(said) == 2 and all("Unlock" in t for t in said)
        stub.name = "Client view"                                      # one that keeps the lock still works
        assert ops_workspace.FRESING_OT_workspace_pick.invoke(stub, bpy.context, None) == {"FINISHED"}
        assert lock.ON[0] and workspaces.name_of(sc) == "Client view"
        # Unlock…: allowed in the Client view, asks first (invoke), then leaves to Full access
        assert lock.allowed("fresing.client_unlock") and bpy.ops.fresing.client_unlock.poll()
        assert "Unlock" in lock.MESSAGE and "Full access unlocks" not in lock.MESSAGE
        before = lock.LEFT[0]
        assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"}
        assert lock.LEFT[0] == before + 1
        assert not lock.ON[0] and workspaces.name_of(sc) == "All functions" and lock.marked() == 0   # task 0569
        assert not bpy.ops.fresing.client_unlock.poll()                # only in the Client view
        top, rest = ops_workspace.menu_rows(sc)                        # outside it the list is whole again
        assert "Full access" in [r[0] for r in top + rest]
    finally:
        _leave(sc)


def test_row14_the_file_menu_has_only_save_and_save_says_it_keeps_the_client_view(tmp_path):
    from fresing_render.blender import lock, project_name, quiet
    sc = _client()
    try:
        seen = quiet.lines(lock._file_menu_locked)
        assert "fresing.save" in seen and "fresing.client_unlock" in seen
        assert not set(seen) & set(lock.FILE_LEFT_OUT), seen
        for key in ("N", "O", "Q"):                                    # their keys give the lock's message
            assert ("Window", "EMPTY", key, {"ctrl": True}) in lock._KEYS, key
        assert ("Window", "EMPTY", "O", {"ctrl": True, "shift": True}) in lock._KEYS
        assert "wm.open_mainfile" not in quiet.lines(quiet._file_context)
        # Save: the project keeps the Client view, and says so
        path = str(tmp_path / "customer.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        said = []
        stub = types.SimpleNamespace(report=lambda kind, text: said.append(text))
        assert project_name.FRESING_OT_save.execute(stub, bpy.context) == {"FINISHED"}
        assert said == [lock.SAVED] and "Client view" in lock.SAVED and "pose" in lock.SAVED
    finally:
        _leave(sc)
    said.clear()
    assert project_name.FRESING_OT_save.execute(stub, bpy.context) == {"FINISHED"}
    assert said == []                                                  # outside the Client view: as before


def test_b3_row7_list_rows_have_no_keyframe_lines_and_the_tree_has_the_apps_own():
    from fresing_render.blender import quiet
    rna = bpy.types.Scene.bl_rna.properties["fresing"].fixed_type.properties
    for name in ("tree_index", "groups_index", "found_index"):
        if name in rna:
            assert not rna[name].is_animatable, name                   # no Insert Keyframe / Add Driver lines
    assert "UI_MT_list_item_context_menu" in dir(bpy.types)
    assert quiet._list_item_menu in bpy.types.UI_MT_list_item_context_menu.draw._draw_funcs
    sc = _client()
    try:
        s = sc.fresing
        if not len(s.tree):
            bpy.ops.fresing.tree_refresh()
        assert len(s.tree) > 1
        s.tree_index = 1
        row = s.tree[1].obj
        ctx = types.SimpleNamespace(ui_list=types.SimpleNamespace(bl_idname="FRESING_UL_tree"), scene=sc)
        was = quiet.ON[0]
        quiet.ON[0] = True                                             # outside Full access
        try:
            seen = quiet.list_lines(ctx)
            assert seen[:3] == ["fresing.ctx_zoom", "fresing.ctx_hide", "fresing.ctx_only"], seen
            other = types.SimpleNamespace(ui_list=types.SimpleNamespace(bl_idname="FRESING_UL_groups"), scene=sc)
            assert quiet.list_lines(other) == []                       # another list: Blender's lines only
            quiet.ON[0] = False                                        # Full access: Blender's menu as it is
            assert quiet.list_lines(ctx) == []
        finally:
            quiet.ON[0] = was
        assert bpy.ops.fresing.ctx_hide("EXEC_DEFAULT", part=row.name) == {"FINISHED"}   # works in the Client view
    finally:
        _leave(sc)


def test_0569_unlock_goes_back_to_where_you_came_from():
    from fresing_render.blender import lock, workspaces
    sc = _client()                                   # came from All functions
    try:
        for before in ("Sales", "Animator"):
            workspaces.switch(sc, "Full access")
            workspaces.switch(sc, before)
            workspaces.switch(sc, "Client view")
            assert workspaces.came_from(sc) == before
            assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"}
            assert workspaces.name_of(sc) == before and not lock.ON[0]
        # no "before" (a project opened in the Client view): the default, never Full access
        workspaces.switch(sc, "Client view")
        workspaces.CAME_FROM.clear()
        assert workspaces.came_from(sc) == "All functions"
        assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"}
        assert workspaces.name_of(sc) == "All functions"
        # an own workspace that was deleted meanwhile: the default, and the dialog says so
        workspaces.switch(sc, "Client view")
        workspaces.CAME_FROM[workspaces._came_key(sc)] = "Gone own"
        assert workspaces.came_from_gone(sc) and workspaces.came_from(sc) == "All functions"
    finally:
        _leave(sc)
