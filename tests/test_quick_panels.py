"""1006f – compare with the old walks, and count the work done on a redraw or click."""

SECS = 14      # until a run has recorded it (task 1022)
import random
from types import SimpleNamespace

import pytest
import steady
import pickrow

bpy = pytest.importorskip("bpy")
from test_panel_cache import addon, _fresh, _model  # noqa: E402,F401
from test_blender import FakeLayout  # noqa: E402
from fresing_render.blender import (build, hover, logic, machining, materials, paths, pick, tree, ui,
                                    ui_paths, ui_web3d, web3d, web3d_around, web3d_env, world)  # noqa: E402


def _old_mask(rows, word):
    show = [False] * len(rows)
    for i, row in enumerate(rows):
        if not word:
            p = row.parent_index
            show[i] = p < 0 or (show[p] and rows[p].expanded)
        elif word.lower() in row.label.lower():
            while i >= 0 and not show[i]:
                show[i] = True
                i = rows[i].parent_index
    return show


def _reference_rows(root):
    """The original depth-first order, occurrence suffixes and grouping, using Blender parents directly."""
    rows = []

    def walk(node, depth, parent, label):
        index = len(rows)
        rows.append((node, depth, parent, label, False, 1,
                     sum(c.type == "MESH" for c in node.children_recursive), bool(node.children),
                     bool(node.get(tree.OPEN, depth == 0))))
        # The old walk took siblings in scene order before its stable name/UID sort.
        kids = sorted((ob for ob in bpy.context.scene.objects if ob.parent == node),
                      key=lambda ob: (ob[build.PROP_NAME].lower(), ob.get(build.PROP_UID, "")))
        subs = [c for c in kids if c.type == "EMPTY"]
        names = [c[build.PROP_NAME] for c in subs]
        for i, sub in enumerate(subs):
            name = names[i]
            suffix = f" :{names[:i + 1].count(name)}" if names.count(name) > 1 else ""
            walk(sub, depth + 1, index, name + suffix)
        groups = {}
        for c in kids:
            if c.type == "MESH":
                groups.setdefault(c[build.PROP_NAME], []).append(c)
        for name, group in groups.items():
            rows.append((group[0], depth + 1, index, name, True, len(group), 0, False, False))

    walk(root, 0, -1, root.name)
    return rows


def test_random_trees_words_and_clicks():
    rng = random.Random(1006)
    sc = _fresh()
    root, assemblies, parts = _model(24, 4)
    s = sc.fresing
    pickrow.set_level("PART")
    for run in range(200):
        for i, ob in enumerate(assemblies):
            ob.parent = rng.choice([root] + assemblies[:i])
            ob[tree.OPEN] = rng.choice((True, False))
            ob[build.PROP_NAME] = rng.choice(("Case", "Motor", "Årm"))
        for ob in parts:
            ob[build.PROP_UID] = str(rng.randrange(5))
            ob.parent = rng.choice([root] + assemblies)
            ob[build.PROP_NAME] = rng.choice(("Pin", "Pin", "HOSE", "A.01", "Å"))
        bpy.context.view_layer.update()
        logic.drop_tree_cache()
        tree.rebuild(sc)
        rows = list(s.tree)
        assert [(r.obj, r.depth, r.parent_index, r.label, r.is_part, r.same, r.parts, r.has_kids, r.expanded)
                for r in rows] == _reference_rows(root)
        word = rng.choice(("", "P", "A.", "01", "å", "motor", "missing", ":2", "Se"))
        s.tree_search = word
        want = _old_mask(rows, word)
        assert tree.visible_rows(s, word) == want
        flags, order = ui.FRESING_UL_tree.filter_items(SimpleNamespace(bitflag_filter_item=32), bpy.context, s, "tree")
        assert flags == [32 if on else 0 for on in want] and not order
        part = rng.choice(parts)
        expected = [p for p in parts if p.parent == part.parent and p[build.PROP_NAME] == part[build.PROP_NAME]]
        index = next(i for i, row in enumerate(rows) if row.obj in expected)
        assert set(tree.row_objects(sc, rows[index])) == set(expected)
        pick.forget()
        assert pick.click(bpy.context, part, run, 0) == part
        assert s.tree_index == index and set(bpy.context.selected_objects) == {part}
        node = rng.choice([root, part.parent])
        selected = {node, *node.children_recursive}
        pick.select_level(bpy.context, node, part, logic.cached_tree(sc))
        assert set(bpy.context.selected_objects) == selected
        assert rows[s.tree_index].obj == node


def test_parent_column_and_expand_do_not_index_the_linked_list():
    class Rows(list):
        reads = 0

        def __getitem__(self, i):
            self.reads += 1
            return super().__getitem__(i)

        def foreach_get(self, name, dst):
            dst[:] = [getattr(row, name) for row in self]

    rows = Rows(SimpleNamespace(parent_index=i - 1, depth=i, label="Pin", has_kids=True, obj={})
                for i in range(500))
    data = SimpleNamespace(tree=rows)
    work, mask = steady.steps(lambda: tree.visible_rows(data, "p"))
    assert all(mask) and work < 4 * len(rows)
    assert rows.reads == 0
    tree.open_all(data, False)
    assert rows.reads == 0
    assert [it.obj[tree.OPEN] for it in rows] == [True] + [False] * 499


def test_structure_list_uses_the_count_mask_once(monkeypatch):
    sc = _fresh()
    _model()
    tree.rebuild(sc)
    sc.fresing.tree_search = " P "
    calls, orig = [], tree.visible_rows

    def counted(*args):
        calls.append(args[1])
        return orig(*args)

    class Layout(FakeLayout):
        def template_list(self, name, _, data, prop, *args, **kw):
            flags, _ = ui.FRESING_UL_tree.filter_items(SimpleNamespace(bitflag_filter_item=1), bpy.context, data, prop)
            assert sum(flags) == len(data.tree)

    monkeypatch.setattr(tree, "visible_rows", counted)
    ui.FRESING_PT_structure.draw(SimpleNamespace(layout=Layout([])), bpy.context)
    assert calls == ["P"]


def test_rebuild_and_idle_prepare_the_first_click():
    sc = _fresh()
    root, _, parts = _model(600, 100)
    tree.rebuild(sc)
    work, row = steady.steps(lambda: tree.row_of(sc, parts[-1]))
    assert row is not None and work < 30
    logic.drop_tree_cache()
    tree._INDEX.clear()
    step = hover.warm_step()
    while step() is not None:
        pass
    work, hit = steady.steps(lambda: tree.row_of(sc, parts[-1]))
    assert hit == row and work < 30
    pick.forget()
    work, n = steady.steps(lambda: pick.select_level(bpy.context, root, parts[0], logic.cached_tree(sc)))
    assert n == 607 and work < 2 * n


def test_rebuild_keeps_identical_rows_and_refreshes_same_size_edits():
    sc = _fresh()
    _, _, parts = _model()
    tree.rebuild(sc)
    revision = tree._REVISION[0]
    tree.rebuild(sc)
    assert tree._REVISION[0] == revision
    parts[-1][build.PROP_NAME] = "A renamed part"
    tree.rebuild(sc)
    assert sc.fresing.tree[tree.row_of(sc, parts[-1])].label == "A renamed part"


def test_cable_word_matches_keep_the_old_whole_words():
    for name in (*paths._NOT_WORDS, *paths._WORDS, "rope_clamp", "Cables #2", "wire.rope", "new-CABLE",
                 "cableway", "Drahtseil", "Kabel's", "WIRE   ROPE", "reel wire"):
        words = " " + " ".join(name.upper().replace(".", " ").replace("_", " ").replace("-", " ").split()) + " "
        assert paths._cable_words(name) == tuple(any(f" {w} " in words for w in group)
                                                for group in (paths._NOT_WORDS, paths._WORDS))


def test_count_waits_for_an_edit():
    sc = _fresh()
    _, _, parts = _model()
    p, q = parts[:2]
    p[build.PROP_NAME] = "WIRE ROPE"
    ui_paths.forget()
    assert ui_paths.found_count(sc) == 1
    # Force the old five-second cache to expire without a sleep.
    ui_paths._FOUND["at"] = -100
    work, n = steady.steps(lambda: ui_paths.found_count(sc))
    assert n == 1 and work < 40
    p[build.PROP_NAME] = "ROLLER"
    tree.rebuild(sc)
    assert ui_paths.found_count(sc) == 0
    q[build.PROP_GROUP] = "Cables"
    logic.SORT_GEN[0] += 1
    assert ui_paths.found_count(sc) == 1
    logic.exclude([q])
    assert ui_paths.found_count(sc) == 0
    logic.restore_excluded(sc)
    assert ui_paths.found_count(sc) == 1
    cable = sc.fresing.cables.add()
    cable.part = q
    assert ui_paths.found_count(sc) == 0
    cable.part = p
    assert ui_paths.found_count(sc) == len(paths.candidates(sc)) == 1
    sc.fresing.flex.add().part = q
    assert ui_paths.found_count(sc) == 0


def test_no_studio_image_for_a_hint(monkeypatch):
    sc = _fresh()
    calls = []
    monkeypatch.setattr(world, "studio_image", lambda: calls.append("studio"))
    assert web3d_env.caps_line(sc, {"sky": False}, 512) == ""
    assert not calls


def test_deferred_estimate_is_current_and_keeps_its_space(monkeypatch):
    sc = _fresh()
    _model()
    web3d._changed()
    timers, calls, labels = [], [], []
    monkeypatch.setattr(bpy.app.timers, "register", lambda fn, **kw: timers.append(fn))
    original = web3d_around.time_of
    expected = original(sc)
    monkeypatch.setattr(web3d_around, "time_of", lambda sc: calls.append(sc.name) or original(sc))
    monkeypatch.setattr(FakeLayout, "label", lambda self, **kw: labels.append(kw.get("text", "")))

    def draw():
        labels.clear()
        ui_web3d.draw_before(FakeLayout([]), bpy.context, sc)
        ui_web3d.draw_light(bpy.context, FakeLayout([]), sc.fresing.web3d)
        return labels.copy()

    waiting = draw()
    assert draw() == waiting and not calls and len(timers) == 1
    timers.pop()()
    got = draw()
    assert len(got) == len(waiting) and got != waiting
    assert any("Estimating bake" in label for label in waiting)
    assert any("Bake " in label and "quality" not in label for label in got)
    assert web3d_around.panel_time(sc) == expected
    assert calls == [sc.name]
    sc.fresing.web3d.texture_size = "1024" if sc.fresing.web3d.texture_size != "1024" else "512"
    assert draw() == waiting
    web3d._changed()
    draw()
    for timer in timers:
        timer()
    assert web3d_around.panel_time(sc) == original(sc)
    assert len(calls) == 2, "the obsolete timer must not recompute or publish anything"


def test_one_scheme_assignment_per_part_and_cut_faces(monkeypatch):
    sc = _fresh()
    _, _, parts = _model()
    s = sc.fresing
    group = logic.ensure_group(s, "Frame")
    for ob in parts:
        ob[build.PROP_GROUP] = group.name
    sch = logic.save_scheme(s, "Blue")
    sch.looks[0].color = "1940CC"
    assigned, cuts = [], []
    original = materials.assign
    monkeypatch.setattr(materials, "assign", lambda ob, mat: assigned.append(ob) or original(ob, mat))
    monkeypatch.setattr(machining, "cut_look_changed", lambda scene: cuts.append(scene))
    assert logic.apply_scheme(sc, "Blue") == 1
    assert group.color == "1940CC" and cuts == [sc]
    assert all(ob.active_material == materials.group_material(group) for ob in parts)
    assert len(assigned) == len(parts) and set(assigned) == set(parts)

    # A caller already batching other looks must not apply the scheme a second time on exit.
    from fresing_render.blender import props
    assigned.clear()
    with props.held_looks():
        logic.apply_scheme(sc, "Blue")
    assert len(assigned) == len(parts) and cuts == [sc, sc]


def test_find_and_draw_share_the_rows_after_a_click():
    sc = _fresh()
    _, _, parts = _model(600, 100)
    tree.rebuild(sc)
    s = sc.fresing
    logic.drop_tree_cache()
    tree.row_of(sc, parts[0])  # the first click after load
    rows = list(s.tree)
    for word in ("P 110", "P", "no match", ""):
        result = tree.visible_rows(s, word)
        assert result == _old_mask(rows, word)
    # A second key press or redraw should not have to read Blender's rows again.
    class Guard:
        def __len__(self):
            return len(rows)

        def __iter__(self):
            raise AssertionError("read all labels again")

        def foreach_get(self, name, dst):
            assert name == "expanded"
            dst[:] = [row.expanded for row in rows]

    proxy = SimpleNamespace(tree=Guard(), id_data=sc, as_pointer=s.as_pointer)
    # A farm's first view update after the pick also flags objects as moved.
    logic._TREE["gen"] += 1
    for word in ("P", "", "P 110"):
        assert tree.visible_rows(proxy, word) == _old_mask(rows, word)
    tree.open_all(s, True)
    assert all(tree.visible_rows(s))
    parts[5][build.PROP_NAME] = "Changed"
    tree.rebuild(sc)
    assert sum(tree.visible_rows(s, "Changed")) == 3
    # Undo can replace the rows in place and keep the count.
    from fresing_render.blender import handlers
    row = next(r for r in s.tree if r.label == "Changed")
    row.label = "Restored"
    handlers._after_undo()
    assert not any(tree.visible_rows(s, "Changed"))
    assert sum(tree.visible_rows(s, "Restored")) == 3
