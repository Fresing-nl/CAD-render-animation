"""Task 0556: a click keeps the part tree (``logic.cached_tree``).

A click on a 2 Structure row or a part in the view changes only the selection: the kept tree must survive it (it is
the CAD structure, by name). Everything that changes the structure – a new, removed, renamed or re-parented object, a
model update, an undo – must still drop it, and the tree read afterwards must equal one built fresh.
"""

import pytest
import pickrow  # noqa: E402

bpy = pytest.importorskip("bpy")

from fresing_render.blender import build, handlers, logic, tree  # noqa: E402
from test_joint_batch import CRANE_B  # noqa: E402
from test_joint_own_chain import addon, fresh, ob, update  # noqa: E402,F401


def _kept(sc):
    logic.drop_tree_cache()
    t = logic.cached_tree(sc)
    assert logic.tree_kept()
    return t


def _same_as_fresh(sc):
    """The tree read now has the same children, name for name, as one built from the scene now."""
    t, f = logic.cached_tree(sc), logic.Tree(sc)
    assert set(t.kids) == set(f.kids)
    for k, kids in f.kids.items():
        assert sorted(o.name for o in t.kids[k]) == sorted(o.name for o in kids), k


# ---------------------------------------------------------------------------------------------------------------------
# kept: a selection only
# ---------------------------------------------------------------------------------------------------------------------

def test_select_deselect_active_and_the_eye_keep_the_tree():
    sc = fresh()
    vl = bpy.context.view_layer
    boom, cover = ob(sc, "BOOM"), ob(sc, "COVER")
    update()
    t = _kept(sc)
    gen = logic._TREE["gen"]
    for step in (lambda: boom.select_set(True), lambda: setattr(vl.objects, "active", boom),
                 lambda: cover.select_set(True), lambda: setattr(vl.objects, "active", cover),
                 lambda: boom.select_set(False), lambda: bpy.ops.object.select_all(action="DESELECT"),
                 lambda: cover.hide_set(True), lambda: cover.hide_set(False)):
        step()
        update()
        assert logic.cached_tree(sc) is t, "a selection change keeps the tree"
    assert logic._TREE["gen"] == gen, "a selection changes no kept panel answer"


def test_a_row_click_keeps_the_tree():
    sc = fresh()
    tree.rebuild(sc)
    s = sc.fresing
    update()
    t = _kept(sc)
    rows = [i for i, it in enumerate(s.tree) if it.obj is not None][:6]
    assert len(rows) >= 4
    for r in rows + rows:
        s.tree_index = r
        update()
        assert bpy.context.selected_objects, "the row's parts are selected"
        assert logic.cached_tree(sc) is t, f"a click on row {r} keeps the tree"


def test_a_click_on_a_part_in_the_view_keeps_the_tree():
    """The click's selection handler (pick mode Subassembly selects the whole sub-assembly) runs on the kept tree."""
    sc = fresh()
    tree.rebuild(sc)
    pickrow.set_level("SUBASSEMBLY")
    update()
    t = _kept(sc)
    vl = bpy.context.view_layer
    for name in ("BOOM", "COVER", "BOOM"):
        part = next(o for o in sc.objects if o.get(build.PROP_KIND) == "part" and o.name.startswith(name))
        bpy.ops.object.select_all(action="DESELECT")
        part.select_set(True)
        vl.objects.active = part
        update()
        handlers._on_change()                       # the message bus's call (not run in a background Blender)
        update()
        assert logic.cached_tree(sc) is t, f"a click on {part.name} keeps the tree"
        assert part.select_get()


def test_a_move_still_keeps_the_tree_and_raises_the_counter():
    sc = fresh()
    update()
    t = _kept(sc)
    gen = logic._TREE["gen"]
    ob(sc, "BOOM").location.x += 0.1
    update()
    assert logic.cached_tree(sc) is t and logic._TREE["gen"] > gen


# ---------------------------------------------------------------------------------------------------------------------
# dropped: the structure changed
# ---------------------------------------------------------------------------------------------------------------------

def test_add_delete_rename_and_re_parent_drop_the_tree():
    sc = fresh()
    root, boom = ob(sc, "TEST.CRANE"), ob(sc, "BOOM")
    update()
    _kept(sc)
    o = bpy.data.objects.new("Extra", None)
    o[build.PROP_KIND] = "part"
    o.parent = root
    root.users_collection[0].objects.link(o)
    o.select_set(True)                              # a new object comes selected: still a change of structure
    update()
    assert not logic.tree_kept()
    _same_as_fresh(sc)
    _kept(sc)
    o.name = "Renamed extra"
    update()
    assert not logic.tree_kept()
    _same_as_fresh(sc)
    _kept(sc)
    o.parent = boom
    update()
    assert not logic.tree_kept()
    _same_as_fresh(sc)
    _kept(sc)
    bpy.data.objects.remove(o)
    update()
    assert not logic.tree_kept()
    _same_as_fresh(sc)


def test_a_rename_with_a_selection_in_the_same_update_drops_the_tree():
    sc = fresh()
    cover = ob(sc, "COVER")
    update()
    _kept(sc)
    cover.select_set(True)
    cover.name = "COVER renamed"
    update()
    assert not logic.tree_kept()
    _same_as_fresh(sc)


def test_a_model_update_drops_the_tree():
    sc = fresh()
    root = build.model_roots(sc)[0]
    update()
    _kept(sc)
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    update()
    _same_as_fresh(sc)
    _kept(sc)
    o = bpy.data.objects.new("Extra 2", None)       # an undo / load drops it too (handlers)
    sc.collection.objects.link(o)
    handlers._after_undo()
    assert not logic.tree_kept()
    _same_as_fresh(sc)
